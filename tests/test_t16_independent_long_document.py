"""Independent synthetic acceptance; references frozen before candidate source existed."""
import importlib
import hashlib
import json
from pathlib import Path
import pytest
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.source_envelope import SourceEnvelope
from src.clinloop_engine.clinical_identity import PatientIdentity, SourceReference, DocumentIdentity, DocumentRevision
from src.clinloop_engine.document_sources import page_record, summary
from src.clinloop_engine.breast_extraction import ReportExtraction

PACKET=json.loads((Path(__file__).parent/'fixtures/t16_independent_long_document.json').read_text())
SOURCE=SourceIdentity('synthetic-t16-independent','text')
PATIENT=PatientIdentity(SOURCE,'p')
ORIGINAL=b'%PDF-synthetic-t16-independent\x00\xff'

def api():
    return importlib.import_module('src.clinloop_engine.long_document')

def make(text, *, native=None, pages=None):
    rows=pages or [page_record(1,text,None)]
    if native is not None:rows=[page_record(1,native,text)]
    data={'kind':'pdf','pages':rows,'page_count':len(rows),'sha256':hashlib.sha256(ORIGINAL).hexdigest(),**summary(rows)}
    env=SourceEnvelope.from_extraction(ORIGINAL,data,SOURCE,synthetic_only=True,patient=PATIENT)
    rev=DocumentRevision(DocumentIdentity(SourceReference(PATIENT,'Report/r')),'1',data['text'])
    return env,rev

@pytest.mark.parametrize('case',PACKET['cases'],ids=lambda c:c['id'])
def test_full_original_late_cross_section_bilingual_facts_and_original_spans(case):
    env,rev=make(case['text']); result=api().process_document(env,rev)
    assert isinstance(result.extraction,ReportExtraction)
    got=result.extraction.to_dict()
    assert got['original_text']==case['text']
    assert len(got['findings'])==len(case['expected_findings'])
    for actual,expected in zip(got['findings'],case['expected_findings']):
        assert {k:actual[k] for k in ('label','laterality','assertion')}=={k:expected[k] for k in ('label','laterality','assertion')}
        assert [(m['value'],m['unit']) for m in actual['measurements']]==[(expected['value'],expected['unit'])]
    assert len(got['actions'])==len(case['expected_actions'])
    label_by_id={f['id']:f['label'] for f in got['findings']}
    for actual,expected in zip(got['actions'],case['expected_actions']):
        assert (actual['action'],actual['assertion'])==(expected['action'],expected['assertion'])
        assert [label_by_id[x] for x in actual['finding_ids']]==expected['finding_labels']
    assert len(got['obligations'])==case['expected_obligations']
    assert got['completeness']=='not_established' and got['authorizes_closure'] is False
    for item in [f['evidence'] for f in got['findings']]+[a['evidence'] for a in got['actions']]:
        assert case['text'][item['start']:item['end']]==item['quote']
        assert item['revision_id']==rev.id
    receipt=result.to_dict()
    assert receipt['status']=='complete'
    assert receipt['clinical_use_authorized'] is False and receipt['authorizes_closure'] is False
    assert receipt['source_document_complete']=='unknown'


def test_exact_unicode_coverage_bounded_budget_immutable_plan_and_source_offsets():
    text='소견:\n'+('가 e\u0301 🩺 기록\n'*700)+'결론:\n좌측 유방 종괴 A 11 mm.'
    env,rev=make(text); plan=api().plan_document(env,rev,budget_bytes=5000)
    doc=plan.to_dict(); chunks=doc['chunks']
    assert len(chunks)>1 and ''.join(c['text'] for c in chunks)==text
    assert doc['coverage']=={'covered_codepoints':len(text),'total_codepoints':len(text),'complete':True}
    previous=0
    for c in chunks:
        assert c['start']==previous and c['end']>c['start'];previous=c['end']
        assert c['text']==text[c['start']:c['end']]
        assert c['utf8_bytes']==len(c['text'].encode('utf8'))<=5000
        assert c['estimated_tokens']>=c['utf8_bytes']
        assert c['section'] is not None and c['source_spans']
        for span in c['source_spans']:
            raw=env.read(next(r['blob_sha256'] for r in env.manifest()['representations'] if r['id']==span['representation_id'])).decode()
            assert raw[span['start']:span['end']]==text[span['document_start']:span['document_end']]
    assert previous==len(text)
    identity=plan.id;doc['chunks'][0]['text']='SYNTHETIC caller mutation'
    assert plan.id==identity and plan.to_dict()['chunks'][0]['text']==text[:chunks[0]['end']]

@pytest.mark.parametrize('kwargs',[{'budget_bytes':True},{'budget_bytes':0},{'budget_bytes':6001},{'context_tokens':2048,'output_tokens':1024},{'output_tokens':True}])
def test_invalid_or_no_capacity_budget_refuses(kwargs):
    env,rev=make('SYNTHETIC source.')
    with pytest.raises(ValueError):api().plan_document(env,rev,**kwargs)

@pytest.mark.parametrize('case',['different_text','different_patient','different_source','known_gap','discrepant','derived_original'])
def test_source_revision_conflicts_known_gaps_and_derived_original_refuse(case):
    env,rev=make('SYNTHETIC left breast mass A 11 mm.')
    if case=='different_text':rev=DocumentRevision(rev.document,'1','SYNTHETIC changed text.')
    elif case in {'different_patient','different_source'}:
        p=PatientIdentity(SOURCE if case=='different_patient' else SourceIdentity('other-synthetic','text'),'q' if case=='different_patient' else 'p')
        rev=DocumentRevision(DocumentIdentity(SourceReference(p,'Report/r')),'1',rev.original_text)
    elif case=='known_gap':env,rev=make('Page 1 of 2\nSYNTHETIC text.')
    elif case=='discrepant':env,rev=make('SYNTHETIC right breast mass 11 cm.',native='SYNTHETIC left breast mass 11 mm.')
    else:
        env=env.derive(env.manifest()['representations'][0]['id'],'SYNTHETIC translated text.',method='translation',language='en')
        rev=DocumentRevision(rev.document,'1','SYNTHETIC translated text.')
    with pytest.raises(ValueError):api().plan_document(env,rev)
    with pytest.raises(ValueError):api().process_document(env,rev)

@pytest.mark.parametrize('failure',['truncated','bad_done','bad_abstain','wrong_quote','timeout','abstained'])
def test_each_failed_or_abstaining_chunk_is_visible_never_clean_completion(failure):
    env,rev=make(PACKET['cases'][0]['text']); calls=[]
    def runner(chunk):
        calls.append(chunk['id'])
        if failure=='timeout':raise TimeoutError('SYNTHETIC private error detail')
        out={'done':True,'done_reason':'stop','items':[],'abstain':False}
        if failure=='truncated':out['done_reason']='length'
        elif failure=='bad_done':out['done']=1
        elif failure=='bad_abstain':out['abstain']='false'
        elif failure=='abstained':out['abstain']=True
        else:out['items']=[{'start':0,'end':1,'quote':'WRONG','action':'core_needle_biopsy','category':'recommendation'}]
        return out
    result=api().process_document(env,rev,runner=runner,max_retries=1)
    doc=result.to_dict();plan=api().plan_document(env,rev).to_dict()
    assert doc['status']!='complete'
    assert len(doc['chunk_receipts'])==len(plan['chunks'])
    assert {c['chunk_id'] for c in doc['chunk_receipts']}=={c['id'] for c in plan['chunks']}
    assert all(c['status']!='complete' for c in doc['chunk_receipts'])
    assert doc['processed_coverage']['rate']==0
    assert all(c['attempts']<=2 for c in doc['chunk_receipts'])
    assert len(calls)<=2*len(plan['chunks'])
    assert 'private error detail' not in json.dumps(doc)
    assert doc['authorizes_closure'] is False

"""Frozen independent S02 acceptance, authored before candidate implementation.

Synthetic transport doubles only. Quote localization proves documentary location;
T11 alone checks assertion semantics and emits unresolved review-only objects.
"""
import importlib
import json
from copy import deepcopy
import pytest
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.clinical_identity import PatientIdentity, SourceReference, DocumentIdentity, DocumentRevision

SOURCE=SourceIdentity('s02-independent-synthetic','local')

def api():return importlib.import_module('src.clinloop_engine.quote_locator')
def revision(text,version='1'):
    return DocumentRevision(DocumentIdentity(SourceReference(PatientIdentity(SOURCE,'p'),'DiagnosticReport/r')),version,text)
def proposal(quote='Recommend MRI'):
    return {'category':'imaging_followup','action':'mri','quote':quote}
def model(items=(),**changes):
    def call(prompt,system):
        return {'done':True,'done_reason':'stop','model':'synthetic','text':json.dumps({'items':list(items),'abstain':False}),**changes}
    return call
def read(text,items=(),**changes):
    return api().read_localized_instances(text,model(items,**changes),source=SOURCE,patient_id='p',report_id='r',version='1')

def test_exact_unicode_original_and_determinism_without_mutation():
    text='소견 🩺 e\u0301. Recommend MRI.';rev=revision(text);p=proposal();before=deepcopy(p)
    got=api().locate_quote_proposal(rev,p)
    assert got=={**p,'start':text.index(p['quote']),'end':text.index(p['quote'])+len(p['quote'])}
    assert got==api().locate_quote_proposal(rev,p)
    assert p==before and rev.original_text==text

@pytest.mark.parametrize('quote',['',' ','recommend MRI','Recommend  MRI','Recommend\nMRI','Recomménd MRI',None,False,5,[]])
def test_no_quote_repair_or_type_coercion(quote):
    with pytest.raises(ValueError):api().locate_quote_proposal(revision('Recommend MRI.'),proposal(quote))

@pytest.mark.parametrize('change',[{'start':0},{'end':13},{'target':'mass-A'},{'episode':'e'},{'deadline':'tomorrow'},{'closed':True},{'reason':'r'},{'action':'ct'},{'category':'biopsy_or_workup'},{'action':[]},{'category':[]}])
def test_invalid_schema_action_and_unsupported_links_refuse(change):
    p=proposal();p.update(change)
    with pytest.raises(ValueError):api().locate_quote_proposal(revision('Recommend MRI.'),p)

@pytest.mark.parametrize('p',[{},None,[],{'action':'mri','quote':'Recommend MRI'}])
def test_missing_contract_refuses(p):
    with pytest.raises(ValueError):api().locate_quote_proposal(revision('Recommend MRI.'),p)

def test_full_original_nonunique_quote_refuses_even_with_offsets():
    rev=revision('Recommend MRI.\nPrior note: Recommend MRI.')
    with pytest.raises(ValueError):api().locate_quote_proposal(rev,proposal())
    with pytest.raises(ValueError):api().locate_quote_proposal(rev,{**proposal(),'start':0,'end':13})

def test_unique_substring_and_cross_line_exact_quote_preserved():
    quote='Recommend\nMRI';text='소견 🩺. '+quote+'.'
    got=api().locate_quote_proposal(revision(text),proposal(quote))
    assert text[got['start']:got['end']]==quote

@pytest.mark.parametrize('rev',[None,{'original_text':'Recommend MRI.'},'Recommend MRI.'])
def test_untrusted_revision_shape_refuses(rev):
    with pytest.raises(ValueError):api().locate_quote_proposal(rev,proposal())

def test_t11_review_only_unresolved_original_evidence():
    text='소견 🩺. Recommend MRI.';out=read(text,[proposal()])
    assert out['available'] is True and out['verification_incomplete'] is False
    assert out['human_review_required'] is True and out['clinical_use_authorized'] is False and out['authorizes_closure'] is False
    assert len(out['items'])==1
    item=out['items'][0];ev=item['evidence'];o=item['obligation']
    assert ev.revision.original_text==text and text[ev.start:ev.end]==ev.quote=='Recommend MRI'
    assert item['review_only'] is True and o.authorizes_closure is False
    assert o.coverage.scope.assignment=='unresolved' and o.coverage.scope.members==()
    assert o.episode.status=='unresolved' and o.episode.references==()
    assert o.deadline.basis=='unresolved' and o.deadline.due_at is None

@pytest.mark.parametrize('text,quote',[
    ('No need to recommend MRI.','recommend MRI'),
    ('Previously recommended MRI.','recommended MRI'),
    ('If needed recommend MRI.','recommend MRI'),
    ('Recommend review of MRI images.','Recommend review of MRI images'),
    ('MRI is normal.','MRI is normal'),
])
def test_located_quote_never_bypasses_t11_assertion_gate(text,quote):
    out=read(text,[proposal(quote)])
    assert out['items']==[] and out['verification_incomplete'] is True
    assert out['authorizes_closure'] is False

@pytest.mark.parametrize('items',[[proposal(),proposal()],[]])
def test_duplicate_proposal_deduplication_and_empty_output(items):
    out=read('Recommend MRI.',items)
    assert len(out['items'])==(1 if items else 0)
    assert out['available'] is True

def test_repeated_source_quote_and_hallucination_not_clean_result():
    for text,p in [('Recommend MRI. Recommend MRI.',proposal()),('Recommend MRI.',proposal('Recommend CT'))]:
        out=read(text,[p]);assert out['items']==[] and out['verification_incomplete'] is True

def test_incomplete_transport_cannot_receive_localization_credit():
    out=read('Recommend MRI.',[proposal()],done=False,done_reason='length')
    assert out['items']==[] and out['available'] is False

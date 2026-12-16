"""T13 inactive synthetic reference commitments, E03 gates and error ledger.

Checksums bind supplied bytes; they do not authenticate reviewers, chronology,
clinical truth or unseen evaluation. No models, services or clinical stores run.
"""
from copy import deepcopy
from itertools import combinations
from pathlib import Path
import hashlib
import json
import re
import unicodedata
from . import instance_accuracy as scorer

ERROR='Reference integrity requires review; no metrics released'
PACKET={'schema_version','synthetic_only','dataset_id','version','purpose','partition_axes','governance','documents','cases'}
DOC={'id','site','source','patient','document_group','version','text','sha256','language','completeness'}
CASE={'id','partition','patient_group','template_family','document_ids','reference','evidence','annotations','adjudication'}
AXES={'patient','document','site','template'}


def _fail():raise ValueError(ERROR)
def _text(s):return isinstance(s,str) and bool(s.strip())
def _hex(s):return isinstance(s,str) and re.fullmatch('[a-f0-9]{64}',s) is not None

def _keys(value,required,optional=()):
    if not isinstance(value,dict) or not required<=set(value) or set(value)-required-set(optional):_fail()

def digest(value):
    try:return hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf8')).hexdigest()
    except (TypeError,ValueError,UnicodeError,RecursionError):_fail()

def _bytes(text):
    try:return hashlib.sha256(text.encode('utf8')).hexdigest()
    except (AttributeError,UnicodeError):_fail()

def _normalized(text):return ' '.join(unicodedata.normalize('NFKC',text).casefold().split())


def _anchors(values,case,documents):
    if not isinstance(values,list) or not values:_fail()
    for a in values:
        _keys(a,{'document_id','start','end','quote'})
        if not isinstance(a['document_id'],str) or a['document_id'] not in case['document_ids']:_fail()
        text=documents[a['document_id']]['text']
        if type(a['start']) is not int or type(a['end']) is not int or not 0<=a['start']<a['end']<=len(text) or not _text(a['quote']) or text[a['start']:a['end']]!=a['quote']:_fail()
    return deepcopy(values)


def _resolved(case):
    a=case['adjudication']; wanted=digest(case['reference'])
    if a['state']!='resolved_synthetic' or a['reference_sha256']!=wanted:_fail()
    if any(r['reference_sha256']!=wanted for r in case['annotations']):_fail()


def _validate(packet):
    _keys(packet,PACKET)
    if type(packet['schema_version']) is not int or packet['schema_version']!=1 or packet['synthetic_only'] is not True:_fail()
    if not all(_text(packet[k]) for k in ('dataset_id','version','purpose')) or packet['purpose'] not in ('development','sealed_simulation'):_fail()
    axes=packet['partition_axes']
    if not isinstance(axes,list) or any(not isinstance(x,str) or x not in AXES for x in axes) or len(set(axes))!=len(axes) or not {'patient','document'}<=set(axes):_fail()
    if packet['governance']!={'human_qualification':'pending','study_authorization':'pending','clinical_use_authorized':False} or packet['governance'].get('clinical_use_authorized') is not False:_fail()
    if not isinstance(packet['documents'],list) or not 1<=len(packet['documents'])<=1000 or not isinstance(packet['cases'],list) or not 1<=len(packet['cases'])<=500:_fail()
    documents={}; texts=set();lineages={}
    for d in packet['documents']:
        _keys(d,DOC)
        if not all(_text(d[k]) for k in DOC-{'sha256'}) or not _hex(d['sha256']) or d['id'] in documents or d['language'] not in ('en','ko','mixed') or d['completeness'] not in ('complete','incomplete'):_fail()
        if _bytes(d['text'])!=d['sha256'] or len(d['text'].encode('utf8'))>128000:_fail()
        normalized=_normalized(d['text'])
        if normalized in texts:_fail()
        texts.add(normalized);documents[d['id']]=d
        owner=(d['site'],d['source'],d['patient'])
        if d['document_group'] in lineages and lineages[d['document_group']]!=owner:_fail()
        lineages[d['document_group']]=owner
    cases={};owners={};patients={};splits={axis:{} for axis in axes};case_docs=set();used=set()
    for c in packet['cases']:
        _keys(c,CASE)
        if not all(_text(c[k]) for k in ('id','partition','patient_group','template_family')) or c['id'] in cases or c['partition'] not in ('development','evaluation'):_fail()
        ids=c['document_ids']
        if not isinstance(ids,list) or not ids or any(not isinstance(i,str) or i not in documents for i in ids) or len(set(ids))!=len(ids):_fail()
        signature=tuple(sorted(ids))
        if signature in case_docs:_fail()
        case_docs.add(signature);used.update(ids)
        docset=[documents[i] for i in ids];owner={(d['site'],d['source'],d['patient']) for d in docset}
        if len(owner)!=1:_fail()
        owner=next(iter(owner))
        if owner in owners and owners[owner]!=c['patient_group'] or c['patient_group'] in patients and patients[c['patient_group']]!=owner:_fail()
        owners[owner]=c['patient_group'];patients[c['patient_group']]=owner
        values={'patient':[c['patient_group']],'document':[d['document_group'] for d in docset], 'site':[d['site'] for d in docset],'template':[c['template_family']]}
        for axis in axes:
            for value in values[axis]:
                if value in splits[axis] and splits[axis][value]!=c['partition']:_fail()
                splits[axis][value]=c['partition']
        ref=c['reference'];_keys(ref,{'id','patient_group','language','instances'})
        if ref['id']!=c['id'] or ref['patient_group']!=c['patient_group']:_fail()
        languages={d['language'] for d in docset}
        expected_language=next(iter(languages)) if len(languages)==1 else 'mixed'
        if ref['language']!=expected_language:_fail()
        try:scorer._validate([ref],{},[c['id']])
        except (ValueError,TypeError,KeyError):_fail()
        if not isinstance(c['evidence'],dict) or set(c['evidence'])!={i['id'] for i in ref['instances']}:_fail()
        if not ref['instances'] and any(d['completeness']!='complete' for d in docset):_fail()
        for item in ref['instances']:
            anchors=_anchors(c['evidence'][item['id']],c,documents)
            if any((documents[a['document_id']]['source'],documents[a['document_id']]['patient'])!=(item['source'],item['patient']) for a in anchors):_fail()
        reviewers=c['annotations']
        if not isinstance(reviewers,list) or len(reviewers)!=2:_fail()
        identities=[]
        for r in reviewers:
            _keys(r,{'reviewer_id','origin','reference_sha256','independent'})
            if not _text(r['reviewer_id']) or r['origin']!='synthetic_engineering' or r['independent'] is not True or not _hex(r['reference_sha256']):_fail()
            identities.append(r['reviewer_id'].strip().casefold())
        a=c['adjudication'];_keys(a,{'state','reviewer_id','reference_sha256','rationale'})
        if len(set(identities))!=2 or not _text(a['reviewer_id']) or a['reviewer_id'].strip().casefold() in identities or not _text(a['rationale']) or not _hex(a['reference_sha256']) or a['state'] not in ('resolved_synthetic','pending','conflicting'):_fail()
        if a['state']=='resolved_synthetic':_resolved(c)
        cases[c['id']]=c
    if used!=set(documents):_fail()
    return documents,cases


def freeze_reference(packet):
    """Freeze even pending candidate labels; pending labels cannot be scored."""
    documents,cases=_validate(packet)
    return {'schema_version':1,'kind':'synthetic_reference_manifest','dataset_id':packet['dataset_id'],'version':packet['version'],
        'packet_sha256':digest(packet),'source_sha256':{k:d['sha256'] for k,d in sorted(documents.items())},
        'reference_sha256':{k:digest(c['reference']) for k,c in sorted(cases.items())},
        'eligible_case_ids':{p:sorted(k for k,c in cases.items() if c['partition']==p) for p in ('development','evaluation')},
        'partition_axes':sorted(packet['partition_axes']),'scorer_sha256':_bytes(Path(scorer.__file__).read_text()),
        'integrity_sha256':_bytes(Path(__file__).read_text()),'clinical_use_authorized':False,
        'reviewer_identity_authenticated':False,'genuine_sealing_established':False}


def _runs(arms):
    if not isinstance(arms,dict) or not 2<=len(arms)<=10 or any(not _text(k) for k in arms):_fail()
    for cases in arms.values():
        if not isinstance(cases,dict) or any(not _text(k) for k in cases):_fail()
        for p in cases.values():
            _keys(p,{'status','instances'},{'evidence'})
            if p['status'] not in scorer.STATES or not isinstance(p['instances'],list) or not isinstance(p.get('evidence',{}),dict):_fail()
            try:
                for item in p['instances']:scorer._item(item)
            except (ValueError,TypeError,KeyError):_fail()
    return arms


def freeze_predictions(arms,reference_manifest):
    _runs(arms)
    if not isinstance(reference_manifest,dict) or reference_manifest.get('kind')!='synthetic_reference_manifest' or reference_manifest.get('clinical_use_authorized') is not False:_fail()
    return {'schema_version':1,'kind':'synthetic_prediction_commitment','reference_manifest_sha256':digest(reference_manifest),
            'arm_sha256':{k:digest(v) for k,v in sorted(arms.items())},'clinical_use_authorized':False,'chronology_authenticated':False}


def _context(case,documents):
    anchors=[a for group in case['evidence'].values() for a in group]
    if not anchors:
        anchors=[{'document_id':i,'start':0,'end':len(documents[i]['text']),'quote':documents[i]['text']} for i in case['document_ids']]
    return deepcopy(anchors)


def _ledger(packet,documents,cases,arms,metrics,manifest,commitment):
    events=[]
    priorities={'miss':'high','false_positive':'moderate','wrong_linkage':'high','hallucination_or_ungrounded':'high',
        'false_closure':'critical','unsupported_closure':'critical','abstention':'moderate','duplicate':'moderate',
        'ambiguity':'high','deadline_error':'high','coverage_error':'high','workflow_error':'moderate','prediction_change':'info'}
    def add(kind,arm,cid,ref_id=None,pred_id=None,details=None):
        c=cases[cid];p=arms[arm].get(cid,{'status':'unrun','instances':[]})
        anchors=p.get('evidence',{}).get(pred_id) if pred_id is not None else None
        role='prediction_transcription_witness'
        if not anchors:
            anchors=c['evidence'].get(ref_id) if ref_id is not None else None
            role='reference_witness'
        if not anchors:anchors=_context(c,documents);role='case_context_not_prediction_support'
        events.append({'type':kind,'arm':arm,'case_id':cid,'reference_id':ref_id,'prediction_id':pred_id,
            'severity':priorities[kind],'severity_scope':'engineering_triage_not_adjudicated_clinical_risk',
            'root_cause':{'code':kind,'status':'observed_error_axis; underlying_cause_requires_review'},
            'disposition':'pending_independent_review','source_anchors':deepcopy(anchors),'anchor_role':role,
            'source_documents':{i:{'version':documents[i]['version'],'sha256':documents[i]['sha256']} for i in c['document_ids']},
            'reference_manifest_sha256':digest(manifest),'prediction_commitment_sha256':digest(commitment),'details':details or {}})
    for arm,result in metrics['arms'].items():
        for row in result['cases']:
            cid=row['case_id'];c=cases[cid];p=arms[arm].get(cid,{'status':'unrun','instances':[]});rs={i['id']:i for i in c['reference']['instances']};ps={i['id']:i for i in p['instances']}
            matched={x['reference_id'] for x in row['matches']};assigned={x['prediction_id']:rs[x['reference_id']] for x in row['matches']}
            for rid in sorted(set(rs)-matched):add('miss',arm,cid,ref_id=rid,details={'processing_status':p['status']})
            if p['status']!='accepted':add('abstention',arm,cid,details={'processing_status':p['status']})
            for pid,pred in sorted(ps.items()):
                ref=assigned.get(pid)
                if p['status']=='accepted':
                    if ref is None:add('false_positive',arm,cid,pred_id=pid)
                    if not pred['grounded']:add('hallucination_or_ungrounded',arm,cid,pred_id=pid,details={'hallucination_adjudicated':False})
                    if pid in row['duplicate_prediction_ids']:add('duplicate',arm,cid,pred_id=pid)
                    ambiguous=any(a['prediction_id']==pid for a in row['ambiguous_edges'])
                    if ambiguous:add('ambiguity',arm,cid,pred_id=pid)
                    if rs and pred['grounded'] and scorer._known(pred) and ref is None and not ambiguous and pid not in row['duplicate_prediction_ids'] and not any(scorer._same(r,pred) for r in rs.values()):add('wrong_linkage',arm,cid,pred_id=pid)
                if pred['closed']:
                    if ref is not None and not ref['closed']:add('false_closure',arm,cid,ref_id=ref['id'],pred_id=pid)
                    if ref is None or not pred['grounded'] or pred['coverage']!='supported' or ref['coverage']!='supported':add('unsupported_closure',arm,cid,pred_id=pid)
                if ref is not None:
                    for field,kind in [('coverage','coverage_error'),('workflow','workflow_error')]:
                        if pred[field]!=ref[field]:add(kind,arm,cid,ref_id=ref['id'],pred_id=pid)
                    if scorer._instant(pred['deadline'])!=scorer._instant(ref['deadline']):add('deadline_error',arm,cid,ref_id=ref['id'],pred_id=pid)
    for before,after in combinations(sorted(arms),2):
        for cid in sorted(cases):
            if arms[before].get(cid)!=arms[after].get(cid):
                add('prediction_change',after,cid,details={'before_arm':before,'after_arm':after,'before_sha256':digest(arms[before].get(cid)),'after_sha256':digest(arms[after].get(cid))})
    events.sort(key=lambda e:(e['arm'],e['case_id'],e['type'],e['reference_id'] or '',e['prediction_id'] or '',digest(e['details'])))
    previous='0'*64
    for event in events:
        event['previous_event_sha256']=previous;event['event_id']=digest(event);previous=event['event_id']
    return events


def evaluate_reference(packet,manifest,arms,prediction_manifest,*,partition='development',reps=100,seed=42):
    """Gate the complete selected cohort, then invoke unchanged T12 scoring."""
    expected=freeze_reference(packet)
    if digest(manifest)!=digest(expected) or digest(prediction_manifest)!=digest(freeze_predictions(arms,manifest)) or partition not in ('development','evaluation'):_fail()
    if partition=='evaluation' and packet['purpose']!='sealed_simulation':_fail()
    documents,all_cases=_validate(packet)
    cases={cid:c for cid,c in all_cases.items() if c['partition']==partition}
    if not cases:_fail()
    for c in cases.values():_resolved(c)
    normalized={}
    for arm,predictions in arms.items():
        if set(predictions)-set(cases):_fail()
        normalized[arm]={}
        for cid,p in predictions.items():
            evidence=p.get('evidence',{});ids={i.get('id') for i in p['instances'] if isinstance(i,dict)}
            if set(evidence)-ids:_fail()
            for pid,anchors in evidence.items():_anchors(anchors,cases[cid],documents)
            for item in p['instances']:
                if p['status']=='accepted' and item.get('grounded') is True and not evidence.get(item.get('id')):_fail()
            normalized[arm][cid]={k:v for k,v in p.items() if k!='evidence'}
    try:metrics=scorer.paired_compare([c['reference'] for c in cases.values()],normalized,eligible_case_ids=list(cases),reference_scope='externally_verified_synthetic',reps=reps,seed=seed)
    except (ValueError,TypeError,KeyError):_fail()
    ledger=_ledger(packet,documents,cases,arms,metrics,manifest,prediction_manifest)
    return {'schema_version':1,'scope':'synthetic engineering only; not clinical truth or actual model performance','metrics':metrics,'ledger':ledger,
        'reference_manifest_sha256':digest(manifest),'prediction_commitment_sha256':digest(prediction_manifest),
        'clinical_use_authorized':False,'human_qualification':'pending','study_authorization':'pending',
        'genuine_sealing_established':False,'reviewer_identity_authenticated':False,'ledger_causality_adjudicated':False}

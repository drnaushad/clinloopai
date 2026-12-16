"""S03 frozen-span projection; no reference-aware repair or model tuning."""
from pathlib import Path
import json,sys,hashlib
R=Path(__file__).resolve().parents[2];Q=Path(__file__).resolve().parent
sys.path.insert(0,str(R));sys.path.insert(0,str(R/'tests/s03_frozen'))
from test_independent_s03 import PACKET,revision
from src.clinloop_engine import target_intelligence as target,breast_extraction as legacy
from src.validation.reference_integrity import freeze_reference,freeze_predictions,evaluate_reference,digest
save=lambda p,x:p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n')

def case_revision(c):return revision(c,patient_id=c['id'].replace('_','-'))

def identity(rev,start):return rev.id+':finding-start:'+str(start) if start is not None else None

def row(rev,id,finding,action,episode,recommendation):
    return dict(id=id,rule='s03-source-relationship',source=rev.patient.namespace,patient=rev.patient.local_id,finding=finding,action=action,episode=episode,milestone='sampling_performed',grounded=True,coverage='unresolved',closed=False,deadline=None,workflow=None,recommendation=str(recommendation),rule_version='frozen-s03-evaluation.v1')

def reference():
    documents=[];cases=[]
    for c in PACKET['cases']:
        rev=case_revision(c);id=c['id'];lang='ko' if '_ko_' in id else 'en';items=[];evidence={}
        for i,o in enumerate(c['obligations']):
            fstart=c['text'].index(c['findings'][o['target']]);a=next(a for a in c['actions'] if o['target'] in a['targets'] and a['assertion']=='recommended');start=c['text'].index(a['quote']);key=id+'-'+str(i)
            items.append(row(rev,key,identity(rev,fstart),o['action'],o['episode'],start));evidence[key]=[dict(document_id=id,start=start,end=start+len(a['quote']),quote=a['quote'])]
        ambiguous=[a for a in c['actions'] if a['assertion']=='recommended' and not a['targets']]
        assert len(ambiguous)==c['unresolved_obligations']
        for a in ambiguous:
            start=c['text'].index(a['quote']);key=id+'-unresolved-'+str(len(items));items.append(row(rev,key,None,a['action'],None,start));evidence[key]=[dict(document_id=id,start=start,end=start+len(a['quote']),quote=a['quote'])]
        ref=dict(id=id,patient_group=id,language=lang,instances=items);h=digest(ref)
        # Declared synthetic protocol identities, not real people or clinician labels.
        annotations=[dict(reviewer_id='synthetic-protocol-'+str(i),origin='synthetic_engineering',reference_sha256=h,independent=True) for i in (1,2)]
        documents.append(dict(id=id,site='synthetic-'+c['split'],source=rev.patient.namespace,patient=rev.patient.local_id,document_group=id,version='1',text=c['text'],sha256=hashlib.sha256(c['text'].encode()).hexdigest(),language=lang,completeness='complete'))
        # Patient qualification follows T04: distinct source partitions per split are needed.
        documents[-1]['patient']=rev.patient.local_id
        for item in items:item['patient']=rev.patient.local_id
        ref['patient_group']=id;h=digest(ref)
        for a in annotations:a['reference_sha256']=h
        cases.append(dict(id=id,partition=c['split'],patient_group=id,template_family=id,document_ids=[id],reference=ref,evidence=evidence,annotations=annotations,adjudication=dict(state='resolved_synthetic',reviewer_id='synthetic-protocol-adjudicator',reference_sha256=h,rationale='Mechanical protocol conversion of independently frozen engineering references; no clinical adjudication.')))
    return dict(schema_version=1,synthetic_only=True,dataset_id='s03-fresh-bilingual',version='1',purpose='sealed_simulation',partition_axes=['patient','document','site'],governance=dict(human_qualification='pending',study_authorization='pending',clinical_use_authorized=False),documents=documents,cases=cases)

def prediction(c,result,status='accepted'):
    rev=result.revision;items=[]
    for o in result.obligations:
        mentions=o.coverage.required_mentions
        f=identity(rev,mentions[0].evidence.start) if len(mentions)==1 and o.coverage.mode=='all_explicit' else None
        ep=o.episode.references[0].reference if o.episode.status=='source_asserted' else None
        item=row(rev,o.id,f,o.action,ep,o.recommendation.start);item['patient']=rev.patient.local_id;items.append(item)
    evidence={o.id:[dict(document_id=c['id'],start=o.recommendation.start,end=o.recommendation.end,quote=o.recommendation.quote)] for o in result.obligations}
    return dict(status=status,instances=items,evidence=evidence)

def freeze():
    p=reference();save(Q/'references.json',p);save(Q/'reference-manifest.json',freeze_reference(p))

def verify_graph(report,destination):
    from datetime import datetime,timezone
    from src.clinloop_engine.breast_fhir import FHIRExtraction
    from src.clinloop_engine.coverage_context import CoverageContext
    from src.clinloop_engine.clinical_coverage import match_obligation
    from src.clinloop_engine.research_graph import _project,validate_graph,read_snapshot
    patient=report.revision.patient
    context=CoverageContext.from_fhir({'resourceType':'Bundle','type':'collection','entry':[{'resource':{'resourceType':'Patient','id':patient.local_id}}]},patient.source)
    now=datetime(2026,12,4,tzinfo=timezone.utc)
    graph=_project(FHIRExtraction((report,),(),(),tuple(context.original_resources)),context,patient,tuple(match_obligation(o,(),context,as_of=now) for o in report.obligations),as_of=now)
    validate_graph(graph);read_snapshot(json.dumps(graph,ensure_ascii=False));assert not graph['authorizes_closure'] and all(row['status']!='supported' for row in graph['detector']['rows'])
    destination.parent.mkdir(exist_ok=True);save(destination,graph)

def evaluate(actual_path=None):
    packet=json.loads((Q/'references.json').read_text());manifest=json.loads((Q/'reference-manifest.json').read_text());assert digest(packet)==manifest['packet_sha256']
    arms={'legacy-deterministic':{},'s03-deterministic':{}};ledger=[]
    actual=json.loads(Path(actual_path).read_text()) if actual_path else None
    if actual:arms.update({'s03-actual-constrained':{},'s03-hybrid':{},'s03-graph-verified':{}})
    for c in PACKET['cases']:
        rev=case_revision(c);catalog=target.build_catalog(rev);candidate=target.reconcile(rev,catalog.id)
        arms['legacy-deterministic'][c['id']]=prediction(c,legacy.extract_report(rev,join_wrapped_actions=True))
        arms['s03-deterministic'][c['id']]=prediction(c,candidate)
        verify_graph(candidate,Q/'graphs'/('rules-'+c['id']+'.json'))
        ledger.append(dict(case_id=c['id'],split=c['split'],findings=len(candidate.findings),actions=len(candidate.actions),obligations=len(candidate.obligations),explicit=sum(o.coverage.mode=='all_explicit' for o in candidate.obligations),source_complete=False,clinical_use_authorized=False))
        if actual:
            rec=actual.get(c['id']);status='unrun';pred={'status':'unrun','instances':[]}
            if rec:
                status=rec['status']
                if status=='accepted':
                    report=target.reconcile(rev,catalog.id,rec['selection']);pred=prediction(c,report);verify_graph(report,Q/'graphs'/('actual-'+c['id']+'.json'))
                else:pred=dict(status=status,instances=[])
            for arm in ['s03-actual-constrained','s03-hybrid','s03-graph-verified']:arms[arm][c['id']]=pred
    commitment=freeze_predictions(arms,manifest);save(Q/'predictions.json',arms);save(Q/'prediction-manifest.json',commitment)
    results={}
    for p in ['development','evaluation']:
        ids={c['id'] for c in PACKET['cases'] if c['split']==p};selected={a:{k:v for k,v in preds.items() if k in ids} for a,preds in arms.items()};pm=freeze_predictions(selected,manifest)
        results[p]=evaluate_reference(packet,manifest,selected,pm,partition=p,reps=100,seed=20261204)
    save(Q/'results.json',dict(scope='Synthetic source-identity completeness, not clinical accuracy; unknown identities cannot earn forced T12 matches. Three of five evaluation references have unknown target/episode. Declared annotation identities simulate engineering protocol only. Hybrid retains independent rules separately but is not complete if model unavailable. No counterfactual recovery.',actual_inference=bool(actual),counterfactual_recovery=False,arm_definitions={'legacy-deterministic':'unchanged T06/T14 documentary obligations, no posthoc identity repair','s03-deterministic':'opt-in explicit evidence grammar; not clinical matching','s03-actual-constrained':'actual model selects deterministic candidates, not unconstrained LLM-only extraction','s03-hybrid':'same selected proposals; independent rules stored separately, not counted as complete hybrid on model failure','s03-graph-verified':'same selected proposals after actual T07/T08 projection validation; no additional recall or completion'},ledger=ledger,results=results))
    for p,r in results.items():print(p,{a:v['metrics'] for a,v in r['metrics']['arms'].items()})
if __name__=='__main__':
    if '--freeze' in sys.argv:freeze()
    else:evaluate(sys.argv[1] if len(sys.argv)>1 else None)

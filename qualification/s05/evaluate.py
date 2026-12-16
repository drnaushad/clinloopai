"""All-eligible T12/T13 diagnostics. No tuning, source repair or clinical claims."""
from pathlib import Path
import sys,json,hashlib,statistics
from datetime import datetime,timezone
from dataclasses import replace
R=Path(__file__).resolve().parents[2];Q=Path(__file__).resolve().parent;sys.path.insert(0,str(Q));sys.path.insert(0,str(R))
from cohort import CASES,revision,item,save
from src.clinloop_engine import target_intelligence as target
from src.clinloop_engine.span_selection import build_manifest
from src.validation.reference_integrity import digest,freeze_predictions,evaluate_reference
from src.clinloop_engine.coverage_context import CoverageContext
from src.clinloop_engine.breast_fhir import FHIRExtraction
from src.clinloop_engine.clinical_coverage import match_obligation
from src.clinloop_engine.research_graph import _project,validate_graph

def rules(c,report,obligations=None):
 items=[];evidence={};labels={f.mention.id:f.label for f in report.findings}
 for o in report.obligations if obligations is None else obligations:
  mentions=o.coverage.required_mentions;l=labels.get(mentions[0].id) if len(mentions)==1 else None
  ep=o.episode.references[0].reference if o.episode.status=='source_asserted' else None
  items.append(item(c,o.id,l,ep,o.action,o.deadline.due_at.isoformat() if o.deadline.due_at else None));e=o.recommendation;evidence[o.id]=[dict(document_id=c['id'],start=e.start,end=e.end,quote=e.quote)]
 return dict(status='accepted',instances=items,evidence=evidence)

def raw_proposals(c,record,profile,catalog):
 rev=revision(c);m=build_manifest(rev,profile=profile);spans={s['id']:s['source_span_id'] for s in m['spans']};original_spans={s['id']:s for s in m['spans']};findings={f.mention.evidence.id:f.label for f in catalog._report.findings};actions={a.evidence.id:a for a in catalog._report.actions};out=[];evidence={}
 for i,proposal in enumerate(record.get('parsed',{}).get('items',[])):
  if type(proposal) is not dict:continue
  action=actions.get(spans.get(proposal.get('action_span_id')))
  ep=target._references(rev,action.evidence,'episode') if action else None;episode=ep.references[0].reference if ep and ep.status=='source_asserted' else None
  for j,t in enumerate(proposal.get('target_span_ids',[]) or [None]):
   id=c['id']+'-raw-'+str(i)+'-'+str(j);value=item(c,id,findings.get(spans.get(t)),episode,proposal.get('action'));value['grounded']=bool(action and action.action==proposal.get('action') and action.assertion=='recommended');out.append(value)
   ev=original_spans[proposal['action_span_id']];evidence[id]=[dict(document_id=c['id'],start=ev['start'],end=ev['end'],quote=ev['quote'])]
 return dict(status='accepted',instances=out,evidence=evidence)

def graph_verify(c,report):
 rev=revision(c);resource={'resourceType':'DiagnosticReport','id':c['documents'][0]['local_id'],'meta':{'versionId':rev.version},'status':'final','subject':{'reference':'Patient/'+rev.patient.local_id},'issued':'2026-12-01T00:00:00Z','conclusion':rev.original_text}
 context=CoverageContext.from_fhir({'resourceType':'Bundle','type':'collection','entry':[{'resource':{'resourceType':'Patient','id':rev.patient.local_id,'meta':{'versionId':'v1'}}},{'resource':resource}]},rev.patient.source)
 now=datetime(2026,12,4,tzinfo=timezone.utc);assessments=tuple(match_obligation(o,(),context,as_of=now) for o in report.obligations)
 data=_project(FHIRExtraction((report,),(),(),tuple(context.original_resources)),context,rev.patient,assessments,as_of=now);validate_graph(data);assert not data['authorizes_closure'] and all(r['status']!='supported' for r in data['detector']['rows'])
 return dict(snapshot_id=data['snapshot_id'],obligations=len(report.obligations),graph_nodes=len(data['graph']['nodes']),graph_edges=len(data['graph']['relationships']),clinical_use_authorized=False)

def preflight(protocol):
 from run import hashes
 from src.clinloop_engine.span_selection import verify_selection
 assert protocol['source_hashes']==hashes(), 'Frozen source changed; no scoring'
 for cell in protocol['cells']:
  id=cell['id'];record=json.loads((Q/'actual'/(id+'-record.json')).read_text())
  assert all(record[k]==cell[k] for k in ['id','model','case_id','profile','repeat']), 'Record binding mismatch'
  assert record['status'] in {'accepted','failed','unrun'} and type(record['actual_inference']) is bool
  c=next(c for c in CASES if c['id']==cell['case_id']);manifest=build_manifest(revision(c),profile=cell['profile'])
  assert manifest['id']==cell['manifest_id'] and manifest['revision_id']==cell['revision_id']
  if record['actual_inference']:
   assert json.loads((Q/'actual'/(id+'-request.json')).read_text())==cell, 'Request differs from frozen cell'
   raw=(Q/'actual'/(id+'-response.bytes')).read_bytes()
   assert hashlib.sha256(raw).hexdigest()==record['response_sha256'] and len(raw)==record['response_bytes'], 'Raw bytes changed'
   if 'response' in record:assert json.loads(raw)==record['response']
  else:assert record['status']=='unrun'
  if record['status']=='accepted':
   assert record['actual_inference'] is True and record['response'].get('model')==cell['model'] and record['response'].get('done') is True and record['response'].get('done_reason')=='stop'
   from src.clinloop_engine.model_json import strict_object
   assert strict_object(record['response']['response'],fenced=True)==record['parsed']
   assert verify_selection(revision(c),manifest['id'],record['parsed'],profile=cell['profile'])==record['verified']

def run():
 protocol=json.loads((Q/'protocol.json').read_text());packet=json.loads((Q/'reference-packet.json').read_text());manifest=json.loads((Q/'reference-manifest.json').read_text());assert digest(packet)==manifest['packet_sha256']
 assert hashlib.sha256((Q/'reference-manifest.json').read_bytes()).hexdigest()==protocol['reference_manifest_sha256']
 preflight(protocol)
 cells={cell['id']:cell for cell in protocol['cells']};records={k:json.loads((Q/'actual'/(k+'-record.json')).read_text()) for k in cells};summary={'scope':'Fresh synthetic documentary target/episode diagnostics, not biological identity proof, unrestricted LLM-only performance or clinical accuracy. Genuine external sealing and clinician labels unavailable. Profiles have identical references/endpoints. No comparison with incompatible S03 headline definitions.','actual_inference':True,'counterfactual_recovery':False,'model_results':{},'clinical_use_authorized':False,'models_qualified':[]};all_graphs=[];error_ledger=[]
 for model in protocol['models']:
  summary['model_results'][model]={}
  for profile in ['opaque','aliases']:
   arms={a:{} for a in ['rules-only','llm-proposal-only','verified-model','hybrid','graph-verified']}
   for c in CASES:
    rev=revision(c);catalog=target.build_catalog(rev,profile='s04');det=target.reconcile(rev,catalog.id,profile='s04');arms['rules-only'][c['id']]=rules(c,det)
    cell=next(x for x in cells.values() if x['model']==model and x['profile']==profile and x['case_id']==c['id'] and not x['repeat']);record=records[cell['id']];status=record['status'];complete=status=='accepted' and not record.get('parsed',{}).get('abstain',False)
    if complete:
     arms['llm-proposal-only'][c['id']]=raw_proposals(c,record,profile,catalog)
     selected=set(record['verified']['selection']['candidate_ids']);report=target.reconcile(rev,catalog.id,record['verified']['selection'],profile='s04');accepted=[]
     for o in report.obligations:
      if o.coverage.mode=='all_explicit' and any(candidate.id in selected and candidate.action_evidence==o.recommendation and candidate.finding_ids==tuple(m.id for m in o.coverage.required_mentions) for candidate in catalog.candidates):accepted.append(o)
     verified=rules(c,report,accepted);arms['verified-model'][c['id']]=verified
     # Canonical obligation IDs alone deduplicate the exact same instance.
     union={x['id']:x for x in arms['rules-only'][c['id']]['instances']};union.update({x['id']:x for x in verified['instances']});witness={**arms['rules-only'][c['id']]['evidence'],**verified['evidence']}
     arms['hybrid'][c['id']]=dict(status='accepted',instances=list(union.values()),evidence=witness)
     all_graphs.append(dict(model=model,profile=profile,case_id=c['id'],**graph_verify(c,replace(report,obligations=tuple(accepted)))))
     arms['graph-verified'][c['id']]=verified
    else:
     rejected=dict(status='review_required' if status=='accepted' else status,instances=[])
     for a in ['llm-proposal-only','verified-model','hybrid','graph-verified']:arms[a][c['id']]=rejected
    error_ledger.append(dict(cell_id=cell['id'],case_id=c['id'],model=model,profile=profile,status=status,explicit_abstention=record.get('parsed',{}).get('abstain'),source_relationship_rejections=record.get('verified',{}).get('rejections',[]),error_type=record.get('error_type'),rules_independently_available=True,hybrid_complete=complete,clinical_use_authorized=False))
   out={}
   for partition in ['development','evaluation']:
    ids={c['id'] for c in CASES if c['split']==partition};sub={a:{id:p for id,p in arm.items() if id in ids} for a,arm in arms.items()};pm=freeze_predictions(sub,manifest);result=evaluate_reference(packet,manifest,sub,pm,partition=partition,reps=100,seed=20261204);path=Q/'derived'/model.replace(':','_')/profile/partition;path.mkdir(parents=True,exist_ok=True);save(path/'predictions.json',sub);save(path/'commitment.json',pm);save(path/'results.json',result)
    out[partition]={a:{k:v[k] for k in ['metrics','counts','denominators','processing_coverage','by_language','macro','intervals']} for a,v in result['metrics']['arms'].items()}
   primary=[r for id,r in records.items() if r['model']==model and r['profile']==profile and not r['repeat']];lat=[r['latency_seconds'] for r in primary if 'latency_seconds' in r]
   out['resources']={'planned_primary':12,'attempted_primary':sum(r['actual_inference'] for r in primary),'accepted_primary':sum(r['status']=='accepted' for r in primary),'latency_seconds_total':sum(lat),'latency_seconds_median':statistics.median(lat) if lat else None,'prompt_tokens_reported':sum(r.get('response',{}).get('prompt_eval_count',0) for r in primary),'output_tokens_reported':sum(r.get('response',{}).get('eval_count',0) for r in primary),'money_spent_on_APIs':0,'memory':'before/after device-wide MiB samples, not process peak'};summary['model_results'][model][profile]=out
  repeats=[]
  for cell in cells.values():
   if cell['model']!=model or not cell['repeat']:continue
   original=next(x for x in cells.values() if x['model']==model and x['profile']==cell['profile'] and x['case_id']==cell['case_id'] and not x['repeat']);a,b=records[original['id']],records[cell['id']];available=a['status']=='accepted' and b['status']=='accepted';repeats.append(dict(case_id=cell['case_id'],profile=cell['profile'],available=available,parsed_equal=a.get('parsed')==b.get('parsed') if available else None,verified_selection_equal=a.get('verified',{}).get('selection')==b.get('verified',{}).get('selection') if available else None))
  summary['model_results'][model]['selected_reproducibility']=repeats
  summary['model_results'][model]['qualification']='not qualified; synthetic documentary evidence cannot establish clinical qualification; inspect predeclared failures and full per-arm metrics'
 save(Q/'scientific-results.json',summary);save(Q/'error-ledger.json',error_ledger);save(Q/'graph-verification.json',all_graphs)
 print(json.dumps({m:{p:v[p]['evaluation']['llm-proposal-only']['metrics'] for p in ['opaque','aliases']} for m,v in summary['model_results'].items()},indent=2))
if __name__=='__main__':run()

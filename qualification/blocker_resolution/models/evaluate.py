"""All-eligible source-bound T12/T13 comparison, frozen cohort; no model tuning."""
from pathlib import Path
import sys,json,hashlib,statistics
from dataclasses import replace
from datetime import datetime,timezone
R=Path(__file__).resolve().parents[3];Q=Path(__file__).resolve().parent;sys.path[:0]=[str(R),str(Q)]
from references import CASES,revision,item,source,save
from src.clinloop_engine import target_intelligence as target
from src.clinloop_engine.span_selection import build_manifest,verify_selection
from src.clinloop_engine.span_alignment import verify_aligned_selection
from src.clinloop_engine.model_json import strict_object
from src.validation.reference_integrity import digest,freeze_predictions,evaluate_reference
from src.clinloop_engine.coverage_context import CoverageContext
from src.clinloop_engine.breast_fhir import FHIRExtraction
from src.clinloop_engine.clinical_coverage import match_obligation
from src.clinloop_engine.research_graph import _project,validate_graph

def rules(c,report,obligations=None):
 labels={f.mention.id:f.label for f in report.findings};out=[];evidence={}
 for o in report.obligations if obligations is None else obligations:
  ms=o.coverage.required_mentions;label=labels.get(ms[0].id) if len(ms)==1 else None;ep=o.episode.references[0].reference if o.episode.status=='source_asserted' else None
  out.append(item(c,o.id,label,ep,o.action,o.deadline.due_at.isoformat() if o.deadline.due_at else None));s=o.recommendation;evidence[o.id]=[dict(document_id=c['id'],start=s.start,end=s.end,quote=s.quote)]
 return dict(status='accepted',instances=out,evidence=evidence)

def selected(c,catalog,checked):
 rev=revision(c);report=target.reconcile(rev,catalog.id,checked['selection'],profile='s04');ids=set(checked['selection']['candidate_ids']);accepted=[o for o in report.obligations if o.coverage.mode=='all_explicit' and any(k.id in ids and k.action_evidence==o.recommendation and k.finding_ids==tuple(t.id for t in o.coverage.required_mentions) for k in catalog.candidates)]
 return replace(report,obligations=tuple(accepted))

def raw_proposals(c,record,catalog):
 rev=revision(c);m=build_manifest(rev);spans={s['id']:s for s in m['spans']};findings={f.mention.evidence.id:f.label for f in catalog._report.findings};actions={a.evidence.id:a for a in catalog._report.actions};out=[];evidence={}
 for i,p in enumerate(record['parsed']['items']):
  action=actions.get(spans[p['action_span_id']]['source_span_id']);ep=target._references(rev,action.evidence,'episode',labelled_episode=True) if action else None;episode=ep.references[0].reference if ep and ep.status=='source_asserted' else None
  for j,t in enumerate(p['target_span_ids'] or [None]):
   id=c['id']+'-raw-'+str(i)+'-'+str(j);x=item(c,id,findings.get(spans[t]['source_span_id']) if t else None,episode,p['action']);x['grounded']=bool(action and action.action==p['action'] and action.assertion=='recommended');out.append(x);s=spans[p['action_span_id']];evidence[id]=[dict(document_id=c['id'],start=s['start'],end=s['end'],quote=s['quote'])]
 return dict(status='accepted',instances=out,evidence=evidence)

def graph(c,report):
 rev=revision(c);resources=[dict(resourceType='Patient',id=rev.patient.local_id,meta={'versionId':'v1'}),dict(resourceType='DiagnosticReport',id=c['documents'][0]['local_id'],meta={'versionId':rev.version},status='final',subject={'reference':'Patient/'+rev.patient.local_id},issued='2026-12-01T00:00:00Z',conclusion=rev.original_text)];ctx=CoverageContext.from_fhir(dict(resourceType='Bundle',type='collection',entry=[dict(resource=r) for r in resources]),source(c));now=datetime(2026,12,5,tzinfo=timezone.utc);assessments=tuple(match_obligation(o,(),ctx,as_of=now) for o in report.obligations);data=_project(FHIRExtraction((report,),(),(),tuple(ctx.original_resources)),ctx,rev.patient,assessments,as_of=now);validate_graph(data);assert not data['authorizes_closure'] and all(x['status']!='supported' for x in data['detector']['rows']);return dict(snapshot_id=data['snapshot_id'],obligations=len(report.obligations),clinical_use_authorized=False)

def preflight(protocol):
 from inference import hashes
 assert protocol['source_hashes']==hashes()
 for cell in protocol['cells']:
  id=cell['id'];r=json.loads((Q/'actual'/(id+'-record.json')).read_text());assert all(r[k]==cell[k] for k in ['id','model','case_id','repeat','profile']);c=next(c for c in CASES if c['id']==cell['case_id']);rev=revision(c);m=build_manifest(rev);assert m['id']==cell['manifest_id'] and m['revision_id']==cell['revision_id'];assert r['status'] in {'accepted','failed','unrun'}
  if (Q/'actual'/(id+'-request.json')).exists():
   assert json.loads((Q/'actual'/(id+'-request.json')).read_text())==cell;raw=(Q/'actual'/(id+'-response.bytes')).read_bytes();assert hashlib.sha256(raw).hexdigest()==r['response_sha256'] and len(raw)==r['response_bytes']
   if 'response' in r:assert json.loads(raw)==r['response']
  else:assert r['status']=='unrun' and not r['actual_inference']
  if r['actual_inference']:assert r['response']['model']==cell['model'] and r['response']['done'] is True
  if r['status']=='accepted':
   assert r['actual_inference'] and r['response']['done_reason']=='stop';assert strict_object(r['response']['response'],fenced=True)==r['parsed'];assert verify_selection(rev,m['id'],r['parsed'])==r['verified_v1'];assert verify_aligned_selection(rev,m['id'],r['parsed'])==r['verified']

def run():
 p=json.loads((Q/'protocol.json').read_text());preflight(p);packet=json.loads((Q/'frozen-reference.json').read_text());manifest=json.loads((Q/'frozen-manifest.json').read_text());assert digest(packet)==manifest['packet_sha256'];results={};errors=[];graphs=[]
 for model in p['models']:
  arms={a:{} for a in ['rules-only','llm-proposal-only','verified-v1','verified-aligned','hybrid','graph-verified']}
  for c in CASES:
   rev=revision(c);catalog=target.build_catalog(rev,profile='s04');det=target.reconcile(rev,catalog.id,profile='s04');arms['rules-only'][c['id']]=rules(c,det);cell=next(x for x in p['cells'] if x['model']==model and x['case_id']==c['id'] and not x['repeat']);record=json.loads((Q/'actual'/(cell['id']+'-record.json')).read_text());complete=record['status']=='accepted' and not record['parsed']['abstain']
   if complete:
    arms['llm-proposal-only'][c['id']]=raw_proposals(c,record,catalog);old=selected(c,catalog,record['verified_v1']);new=selected(c,catalog,record['verified']);arms['verified-v1'][c['id']]=rules(c,old);arms['verified-aligned'][c['id']]=rules(c,new);union={x['id']:x for x in arms['rules-only'][c['id']]['instances']};union.update({x['id']:x for x in arms['verified-aligned'][c['id']]['instances']});arms['hybrid'][c['id']]=dict(status='accepted',instances=list(union.values()),evidence={**arms['rules-only'][c['id']]['evidence'],**arms['verified-aligned'][c['id']]['evidence']});graphs.append(dict(model=model,case_id=c['id'],**graph(c,new)));arms['graph-verified'][c['id']]=arms['verified-aligned'][c['id']]
   else:
    for a in arms:
     if a!='rules-only':arms[a][c['id']]=dict(status=record['status'] if record['status']!='accepted' else 'review_required',instances=[])
   errors.append(dict(model=model,case_id=c['id'],status=record['status'],actual_inference=record['actual_inference'],explicit_abstention=record.get('parsed',{}).get('abstain'),error_type=record.get('error_type'),rejections=record.get('verified',{}).get('rejections',[]),span_alignments=record.get('verified',{}).get('derived_span_resolutions',[]),hybrid_complete=complete,rules_independently_available=True))
  results[model]={}
  for split in sorted({c['split'] for c in CASES}):
   ids={c['id'] for c in CASES if c['split']==split};sub={name:{id:r for id,r in arm.items() if id in ids} for name,arm in arms.items()};comm=freeze_predictions(sub,manifest);score=evaluate_reference(packet,manifest,sub,comm,partition=split,reps=100,seed=20261205);d=Q/'derived'/model.replace(':','_')/split;d.mkdir(parents=True,exist_ok=True);save(d/'predictions.json',sub);save(d/'commitment.json',comm);save(d/'results.json',score);results[model][split]=score['metrics']['arms']
 resources={}
 for model in p['models']:
  records=[json.loads((Q/'actual'/(cell['id']+'-record.json')).read_text()) for cell in p['cells'] if cell['model']==model];lat=[r['latency_seconds'] for r in records if 'latency_seconds' in r];repeats=[]
  for b in records:
   if not b['repeat']:continue
   a=next(r for r in records if r['case_id']==b['case_id'] and not r['repeat']);available=a['status']==b['status']=='accepted';repeats.append(dict(case_id=b['case_id'],available=available,parsed_equal=a.get('parsed')==b.get('parsed') if available else None,verified_selection_equal=a.get('verified',{}).get('selection')==b.get('verified',{}).get('selection') if available else None))
  resources[model]=dict(planned=len(records),submission_attempts=sum(r.get('submission_attempted',False) for r in records),confirmed_actual_generations=sum(r['actual_inference'] for r in records),accepted=sum(r['status']=='accepted' for r in records),failed=sum(r['status']=='failed' for r in records),unrun=sum(r['status']=='unrun' for r in records),latency_median_seconds=statistics.median(lat) if lat else None,latency_total_seconds=sum(lat),prompt_tokens=sum(r['response']['prompt_eval_count'] for r in records) if all('prompt_eval_count' in r.get('response',{}) for r in records) else None,output_tokens=sum(r['response']['eval_count'] for r in records) if all('eval_count' in r.get('response',{}) for r in records) else None,observed_prompt_tokens=sum(r.get('response',{}).get('prompt_eval_count',0) for r in records),observed_output_tokens=sum(r.get('response',{}).get('eval_count',0) for r in records),memory_scope='device-wide before/after samples in raw records, not process peaks',selected_reproducibility=repeats,paid_API_cost=0)
 save(Q/'resource-results.json',resources)
 save(Q/'scientific-results.json',dict(actual_inference=any(v['confirmed_actual_generations'] for v in resources.values()),experiment_mode='actual_local_attempts',counterfactual_recovery=False,clinical_use_authorized=False,models_qualified=[],reference_endpoint='synthetic documentary label/action/episode, not biological identity or unrestricted LLM-only extraction',models=results));save(Q/'error-ledger.json',errors);save(Q/'graph-verification.json',graphs)
 print(json.dumps({m:{a:v['metrics'] for a,v in x['evaluation'].items()} for m,x in results.items()},indent=2))
if __name__=='__main__':run()

"""All-eligible documentary comparison. Raw arm never gated by semantic acceptance."""
from pathlib import Path
import sys,json,hashlib,statistics
from dataclasses import replace
from datetime import datetime,timezone
Q=Path(__file__).resolve().parent;R=Q.parents[2];sys.path[:0]=[str(Q),str(R)]
from support import cases,revision,source,item,save,parsed_schema,REF
from src.clinloop_engine import target_intelligence as target
from src.clinloop_engine.span_selection import build_manifest
from src.clinloop_engine.structured_selection import verify_generated_selection
from src.validation.reference_integrity import digest,freeze_predictions,evaluate_reference
from src.clinloop_engine.coverage_context import CoverageContext
from src.clinloop_engine.breast_fhir import FHIRExtraction
from src.clinloop_engine.clinical_coverage import match_obligation
from src.clinloop_engine.research_graph import _project,validate_graph
ARMS=['rules-only','raw-llm-only','verified-graph','gated-hybrid','rules-with-optional-verified-llm']

def rules(c,report):
 labels={f.mention.id:f.label for f in report.findings};out=[];evidence={}
 for o in report.obligations:
  mentions=o.coverage.required_mentions;label=labels.get(mentions[0].id) if len(mentions)==1 else None
  ep=o.episode.references[0].reference if o.episode.status=='source_asserted' else None
  out.append(item(c,o.id,label,ep,o.action,o.deadline.due_at.isoformat() if o.deadline.due_at else None));s=o.recommendation;evidence[o.id]=[dict(document_id=c['id'],start=s.start,end=s.end,quote=s.quote)]
 return dict(status='accepted',instances=out,evidence=evidence)
def selected(c,catalog,checked):
 rev=revision(c);report=target.reconcile(rev,catalog.id,checked['selection'],profile='s04');ids=set(checked['selection']['candidate_ids'])
 accepted=[o for o in report.obligations if o.coverage.mode=='all_explicit' and any(k.id in ids and k.action_evidence==o.recommendation and k.finding_ids==tuple(t.id for t in o.coverage.required_mentions) for k in catalog.candidates)]
 return replace(report,obligations=tuple(accepted))
def raw_proposals(c,parsed,catalog):
 """Serialize every schema-valid proposal; no semantic rejection filtering."""
 rev=revision(c);m=build_manifest(rev);spans={s['id']:s for s in m['spans']};findings={f.mention.evidence.id:f.label for f in catalog._report.findings};actions={a.evidence.id:a for a in catalog._report.actions};out=[];evidence={}
 for i,p in enumerate(parsed['items']):
  action=actions.get(spans[p['action_span_id']]['source_span_id'])
  ep=target._references(rev,action.evidence,'episode',labelled_episode=True) if action else None;episode=ep.references[0].reference if ep and ep.status=='source_asserted' else None
  deadline=target._deadline(action.evidence).due_at if action else None
  for j,t in enumerate(p['target_span_ids'] or [None]):
   id=f"{c['id']}-raw-{i}-{j}";x=item(c,id,findings.get(spans[t]['source_span_id']) if t else None,episode,p['action'],deadline.isoformat() if deadline else None)
   x['grounded']=bool(action and action.action==p['action'] and action.assertion=='recommended');out.append(x);s=spans[p['action_span_id']];evidence[id]=[dict(document_id=c['id'],start=s['start'],end=s['end'],quote=s['quote'])]
 return dict(status='accepted',instances=out,evidence=evidence)
def graph(c,report):
 rev=revision(c);resources=[dict(resourceType='Patient',id=rev.patient.local_id,meta={'versionId':'v1'}),dict(resourceType='DiagnosticReport',id=c['documents'][0]['local_id'],meta={'versionId':rev.version},status='final',subject={'reference':'Patient/'+rev.patient.local_id},issued='2026-12-01T00:00:00Z',conclusion=rev.original_text)]
 ctx=CoverageContext.from_fhir(dict(resourceType='Bundle',type='collection',entry=[dict(resource=r) for r in resources]),source(c));now=datetime(2026,12,14,tzinfo=timezone.utc)
 assessments=tuple(match_obligation(o,(),ctx,as_of=now) for o in report.obligations);data=_project(FHIRExtraction((report,),(),(),tuple(ctx.original_resources)),ctx,rev.patient,assessments,as_of=now)
 validate_graph(data);assert not data['authorizes_closure'] and all(x['status']!='supported' for x in data['detector']['rows']);return data

def build_case_arms(c,record):
 rev=revision(c);catalog=target.build_catalog(rev,profile='s04');det=target.reconcile(rev,catalog.id,profile='s04');detarm=rules(c,det)
 arms={'rules-only':detarm};incomplete=record['status'] if record['status'] in {'failed','unrun','refused'} else 'review_required'
 raw_complete=record.get('schema_valid') and not record['parsed']['abstain']
 arms['raw-llm-only']=raw_proposals(c,record['parsed'],catalog) if raw_complete else dict(status=incomplete,instances=[])
 graph_available=record.get('semantic_verified') and not record['parsed']['abstain'];complete=graph_available and not record['verified']['rejections'];data=None
 if graph_available:
  report=selected(c,catalog,record['verified']);verified=rules(c,report);data=graph(c,report)
  assert {x['id'] for x in verified['instances']}<={x['id'] for x in detarm['instances']}
  arms['verified-graph']=verified
 else:arms['verified-graph']=dict(status=incomplete,instances=[])
 if complete:
  union={x['id']:x for x in detarm['instances']};union.update({x['id']:x for x in verified['instances']})
  arms['gated-hybrid']=dict(status='accepted',instances=list(union.values()),evidence={**detarm['evidence'],**verified['evidence']})
 else:
  arms['gated-hybrid']=dict(status=incomplete,instances=[])
 # Optional policy explicitly retains only actual rules when LLM is incomplete.
 arms['rules-with-optional-verified-llm']=dict(arms['gated-hybrid'] if complete else detarm)
 meta=dict(rules_complete=True,raw_llm_complete=bool(raw_complete),llm_complete=bool(complete),gated_hybrid_complete=bool(complete),rules_policy_complete=True,combined_inference_complete=bool(complete),optional_fallback_used=not complete,verified_graph_subset_available=bool(graph_available),semantic_rejected_items=record.get('verified',{}).get('rejections',[]),incremental_positive_instances=0)
 return arms,meta,data

def preflight(p):
 from inference import hashes
 assert p['source_hashes']==hashes()
 byid={c['id']:c for c in cases('development')+cases('evaluation')}
 for cell in p['cells']:
  id=cell['id'];r=json.loads((Q/'actual'/(id+'-record.json')).read_text());assert all(r[k]==cell[k] for k in ['id','model','case_id','split','purpose','repeat','structured'])
  assert r['status'] in {'accepted','partially_rejected','semantic_rejected','failed','unrun','refused'}
  if (Q/'actual'/(id+'-request.json')).exists():
   assert json.loads((Q/'actual'/(id+'-request.json')).read_text())==cell
   raw=(Q/'actual'/(id+'-response.bytes')).read_bytes();assert len(raw)==r['response_bytes'] and hashlib.sha256(raw).hexdigest()==r['response_sha256']
   if 'response' in r:assert json.loads(raw)==r['response']
  else:assert r['status'] in {'unrun','refused'} and not r['actual_inference']
  if r['actual_inference']:assert r['response']['model']==cell['model'] and r['response']['done'] is True
  rev=revision(byid[cell['case_id']])
  if r.get('schema_valid'):assert parsed_schema(rev,r['response']['response'])==r['parsed']
  if r.get('semantic_verified'):assert verify_generated_selection(rev,cell['request']['manifest_id'],r['response']['response'])==r['verified']

def run():
 p=json.loads((Q/'protocol.json').read_text());preflight(p);packet=json.loads((REF/'frozen-reference.json').read_text());manifest=json.loads((REF/'frozen-manifest.json').read_text());assert digest(packet)==manifest['packet_sha256'];evaluation=cases('evaluation');results={};errors=[];graphs=[]
 for model in p['models']:
  arms={a:{} for a in ARMS}
  for c in evaluation:
   cell=next(x for x in p['cells'] if x['model']==model and x['case_id']==c['id'] and x['purpose']=='primary');record=json.loads((Q/'actual'/(cell['id']+'-record.json')).read_text());casearms,meta,data=build_case_arms(c,record)
   for a in ARMS:arms[a][c['id']]=casearms[a]
   errors.append(dict(model=model,case_id=c['id'],status=record['status'],actual_inference=record['actual_inference'],schema_valid=record.get('schema_valid'),semantic_verified=record.get('semantic_verified'),error_type=record.get('error_type'),**meta))
   if data is not None:
    d=Q/'graphs'/model.replace(':','_');d.mkdir(parents=True,exist_ok=True);save(d/(c['id']+'.json'),data);graphs.append(dict(model=model,case_id=c['id'],snapshot_id=data['snapshot_id'],obligations=len(casearms['verified-graph']['instances']),clinical_use_authorized=False))
  commitment=freeze_predictions(arms,manifest);score=evaluate_reference(packet,manifest,arms,commitment,partition='evaluation',reps=100,seed=20261214);d=Q/'derived'/model.replace(':','_');d.mkdir(parents=True,exist_ok=True);save(d/'predictions.json',arms);save(d/'commitment.json',commitment);save(d/'results.json',score);results[model]=score['metrics']['arms']
 resources={};ablations=[]
 for model in p['models']:
  records=[json.loads((Q/'actual'/(c['id']+'-record.json')).read_text()) for c in p['cells'] if c['model']==model];lat=[r['latency_seconds'] for r in records if 'latency_seconds' in r];repeats=[]
  for b in records:
   if not b['repeat']:continue
   a=next(r for r in records if r['case_id']==b['case_id'] and r['purpose']=='primary');available=a.get('schema_valid') and b.get('schema_valid');verified=a.get('semantic_verified') and b.get('semantic_verified')
   repeats.append(dict(case_id=b['case_id'],schema_available=bool(available),parsed_equal=a['parsed']==b['parsed'] if available else None,verified_selection_equal=a['verified']['selection']==b['verified']['selection'] if verified else None))
  mem=[int(r[k]) for r in records for k in ['gpu_before_MiB','gpu_after_MiB'] if r.get(k) is not None]
  resources[model]=dict(planned=len(records),submission_attempts=sum(r['submission_attempted'] for r in records),confirmed_actual_generations=sum(r['actual_inference'] for r in records),statuses=dict(__import__('collections').Counter(r['status'] for r in records)),schema_valid=sum(r.get('schema_valid',False) for r in records),semantic_verified=sum(r.get('semantic_verified',False) for r in records),latency_median_seconds=statistics.median(lat) if lat else None,latency_total_seconds=sum(lat),prompt_tokens=sum(r['prompt_tokens'] for r in records) if all(r.get('prompt_tokens') is not None for r in records) else None,output_tokens=sum(r['output_tokens'] for r in records) if all(r.get('output_tokens') is not None for r in records) else None,observed_prompt_tokens=sum(r.get('prompt_tokens') or 0 for r in records),observed_output_tokens=sum(r.get('output_tokens') or 0 for r in records),memory_scope='device-wide before/after samples, not attributed per-model or process peaks',sample_min_MiB=min(mem) if mem else None,sample_max_MiB=max(mem) if mem else None,device_memory_peak_MiB=None,process_memory_peak_MiB=None,selected_reproducibility=repeats,paid_API_cost=0,local_hardware_electricity_cost=None)
  for r in records:
   if r['split']=='development':ablations.append({k:r.get(k) for k in ['id','model','case_id','structured','status','schema_valid','semantic_verified','latency_seconds','prompt_tokens','output_tokens']})
 save(Q/'resource-results.json',resources);save(Q/'development-format-ablation.json',ablations);save(Q/'error-ledger.json',errors);save(Q/'graph-verification.json',graphs);save(Q/'scientific-results.json',dict(actual_inference=any(r['confirmed_actual_generations'] for r in resources.values()),models=results,models_qualified=[],incremental_positive_benefit_ceiling=0,clinical_use_authorized=False,reference_scope='internal prospective synthetic, not externally sealed or human clinically adjudicated'))
 print(json.dumps({m:{a:v['metrics'] for a,v in arms.items()} for m,arms in results.items()},indent=2))
if __name__=='__main__':run()

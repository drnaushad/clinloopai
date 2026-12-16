"""Paired all-eligible scoring; partial proposal sets never erase raw false positives."""
from pathlib import Path
import sys,json,hashlib,importlib.util,statistics
from dataclasses import replace
Q=Path(__file__).resolve().parent;R=Q.parents[1];sys.path[:0]=[str(Q),str(R),str(R/'qualification/integration/models')]
import experiment as ex
spec=importlib.util.spec_from_file_location('prior_evaluation',R/'qualification/integration/models/evaluate.py');old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
from src.clinloop_engine.adaptive_hybrid import extract_rules,merge_verified
from src.clinloop_engine.target_intelligence import build_catalog,reconcile
from src.validation.reference_integrity import freeze_predictions,evaluate_reference,digest
from src.clinloop_engine.span_selection import build_manifest
ARMS=['baseline-rules','rules-only','baseline-llm-only','llm-only','baseline-graph','graph-verified','hybrid']

def selected(report,catalog,ids):
 keys={(c.action_evidence.id,c.finding_ids,c.action) for c in catalog.candidates if c.id in ids}
 return replace(report,obligations=tuple(o for o in report.obligations if o.coverage.mode=='all_explicit' and
      (o.recommendation.id,tuple(m.id for m in o.coverage.required_mentions),o.action) in keys))

def proposals(c,records,catalog,report,*,enrich):
 out=[];evidence={};labels={f.mention.id:f.label for f in report.findings}
 for r in records:
  if not r.get('schema_valid') or r['parsed']['abstain']:continue
  raw=old.raw_proposals(c,r['parsed'],catalog)
  for item in raw['instances']:
   ev=raw['evidence'][item['id']];item=dict(item);oldid=item['id'];item['id']=r['id']+':'+oldid
   if enrich:
    label=item['finding'].rsplit(':authored-label:',1)[1] if item['finding'] else None
    matches=[o for o in report.obligations if o.action==item['action'] and o.recommendation.start==ev[0]['start'] and o.recommendation.end==ev[0]['end']
             and len(o.coverage.required_mentions)==1 and labels.get(o.coverage.required_mentions[0].id)==label]
    if len(matches)==1:
     o=matches[0];item['episode']=o.episode.references[0].reference if o.episode.status=='source_asserted' else None
     item['deadline']=o.deadline.due_at.isoformat() if o.deadline.due_at else None
   out.append(item);evidence[item['id']]=ev
 return {'status':'accepted' if any(r.get('schema_valid') and not r['parsed']['abstain'] for r in records) else 'review_required','instances':out,'evidence':evidence}

def case_arms(c,records,plan):
 rev=ex.refs.revision(c);catalog=build_catalog(rev,profile='s04');baseline=reconcile(rev,catalog.id,profile='s04');primary=extract_rules(rev)
 before=[r for r in records if r['arm']=='baseline'];after=[r for r in records if r['arm']=='candidate']
 ids=lambda rr:set(i for r in rr if r.get('semantic_verified') for i in r['verified']['selection']['candidate_ids'])
 bgraph=selected(baseline,catalog,ids(before));agraph=selected(primary,catalog,ids(after))
 complete=bool(after) and all(r.get('semantic_verified') and not r['parsed']['abstain'] and not r['verified']['rejections'] for r in after)
 merged=merge_verified(primary,agraph,inference_complete=complete)
 arms={'baseline-rules':old.rules(c,baseline),'rules-only':old.rules(c,primary),
       'baseline-llm-only':proposals(c,before,catalog,baseline,enrich=False),'llm-only':proposals(c,after,catalog,primary,enrich=True),
       'baseline-graph':old.rules(c,bgraph),'graph-verified':old.rules(c,agraph),'hybrid':old.rules(c,merged['report'])}
 for name,rr in [('baseline-graph',before),('graph-verified',after)]:
  if not any(r.get('semantic_verified') and not r['parsed']['abstain'] for r in rr):arms[name]['status']='review_required'
 # Scorer accepted means a committed proposal set. It does NOT certify full
 # source processing: explicit independent model coverage below owns that claim.
 covered=verified=0
 if plan:
  byid={r['chunk_id']:r for r in after}
  for chunk in plan['requests']:
   r=byid.get(chunk['id'],{});n=chunk['end']-chunk['start']
   if r.get('actual_inference'):covered+=n
   if r.get('semantic_verified') and not r['parsed']['abstain'] and not r['verified']['rejections']:verified+=n
 meta={k:v for k,v in merged.items() if k!='report'}
 meta.update(case_id=c['id'],model_covered_codepoints=covered,semantically_complete_codepoints=verified,total_codepoints=len(rev.original_text),
             model_coverage_fraction=covered/len(rev.original_text),semantic_coverage_fraction=verified/len(rev.original_text),
             source_document_complete='unknown',incremental_positive_ceiling=0)
 try:
  graph=old.graph(c,agraph);meta['graph_verified']=True
 except (ValueError,AssertionError,TypeError) as error:
  graph=None;meta.update(graph_verified=False,graph_error_type=type(error).__name__,combined_inference_complete=False,requires_review=True)
  arms['graph-verified']={'status':'failed','instances':[]}
 return arms,meta,graph

def preflight(p):
 assert p['source_hashes']==ex.hashes()
 byid={c['id']:c for c in ex.load('development')+ex.load('evaluation')}
 for cell in p['cells']:
  r=json.loads((Q/'actual'/(cell['id']+'-record.json')).read_text())
  assert all(r[k]==cell[k] for k in ['id','model','case_id','split','arm','kind','chunk_id'])
  path=Q/'actual'/(cell['id']+'-request.json')
  if path.exists():
   assert json.loads(path.read_text())==cell;raw=(Q/'actual'/(cell['id']+'-response.bytes')).read_bytes()
   assert len(raw)==r['response_bytes'] and ex.sha(raw)==r['response_sha256']
   if 'response' in r:assert json.loads(raw)==r['response']
  else:assert r['status'] in {'unrun','refused'} and not r['actual_inference']
  if r.get('schema_valid'):
   rev=ex.refs.revision(byid[cell['case_id']]);assert old.parsed_schema(rev,r['response']['response'])==r['parsed']
  if r.get('actual_inference'):
   assert r['response']['model']==ex.MODEL and r['response']['done'] is True
   assert r['prompt_tokens']==r['response'].get('prompt_eval_count') and r['output_tokens']==r['response'].get('eval_count')
  if r.get('semantic_verified'):
   rev=ex.refs.revision(byid[cell['case_id']]);checked=(ex.verify_generated_selection(rev,cell['request']['manifest_id'],r['response']['response']) if cell['kind']=='whole' else ex.verify_chunk(ex.envelope(rev),rev,p['plans'][cell['case_id']],cell['chunk_id'],r['response']['response']))
   assert checked==r['verified']

def run():
 p=json.loads((Q/'protocol.json').read_text());preflight(p)
 packet=json.loads((Q/'reference/frozen-reference-sealed.json').read_text());manifest=json.loads((Q/'reference/frozen-manifest.json').read_text());assert digest(packet)==manifest['packet_sha256']
 arms={a:{} for a in ARMS};metadata=[];graphs=Q/'graphs';graphs.mkdir(exist_ok=True)
 for c in ex.load('evaluation'):
  records=[json.loads((Q/'actual'/(cell['id']+'-record.json')).read_text()) for cell in p['cells'] if cell['case_id']==c['id']]
  try:
   data,meta,graph=case_arms(c,records,p['plans'].get(c['id']))
   if graph is not None:ex.save(graphs/(c['id']+'.json'),graph)
  except ValueError as error:
   data={a:{'status':'refused','instances':[]} for a in ARMS};meta={'case_id':c['id'],'refusal_type':type(error).__name__,'rules_complete':False,'combined_inference_complete':False,'clinical_use_authorized':False}
  for a in ARMS:arms[a][c['id']]=data[a]
  metadata.append(meta)
 commitment=freeze_predictions(arms,manifest);result=evaluate_reference(packet,manifest,arms,commitment,partition='evaluation',reps=100,seed=20261214)
 ex.save(Q/'predictions.json',arms);ex.save(Q/'prediction-commitment.json',commitment);ex.save(Q/'scientific-results.json',result);ex.save(Q/'pipeline-coverage.json',metadata)
 metrics={a:v['metrics'] for a,v in result['metrics']['arms'].items()}
 gain={'strict_metrics':metrics,'hybrid_incremental_tp':metrics['hybrid']['tp']-metrics['rules-only']['tp'],'hybrid_additional_fp':metrics['hybrid']['fp']-metrics['rules-only']['fp'],'rules_before_after_tp_gain':metrics['rules-only']['tp']-metrics['baseline-rules']['tp'],'no_superiority_or_clinical_qualification':True}
 ex.save(Q/'comparison.json',gain);print(json.dumps(gain,indent=2))
if __name__=='__main__':run()

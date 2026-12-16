"""Frozen projection: no reference-aware repairs; actual outputs and fixed T12/T13."""
from pathlib import Path
import sys,json,re,statistics,hashlib,importlib.util
from datetime import datetime,timezone
R=Path(__file__).resolve().parents[2];Q=Path(__file__).resolve().parent;sys.path.insert(0,str(R))
from src.clinloop_engine import research_second_reader as reader,quote_locator as locator
from src.clinloop_engine.long_document import plan_document,_verify_output
from src.clinloop_engine.coverage_context import CoverageContext
from src.clinloop_engine.research_second_reader import ReaderReport,ReaderExtraction
from src.clinloop_engine.clinical_coverage import match_obligation
from src.clinloop_engine.research_graph import _project,validate_graph
from src.validation.reference_integrity import freeze_predictions,evaluate_reference
spec=importlib.util.spec_from_file_location('s02_runner',Q/'run.py');run=importlib.util.module_from_spec(spec);spec.loader.exec_module(run)
load=lambda p:json.loads(p.read_text())
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def anchor(text,item):
 a,b,q,action=[item.get(k) for k in ('start','end','quote','action')]
 if type(a) is not int or type(b) is not int or not 0<=a<b<=len(text) or text[a:b]!=q or action not in reader.ACTION:return None
 m=re.search(reader.ACTION[action][1],q,re.I);return a+m.start() if m else None

def prediction(doc,items,status,endpoint):
 out=[];evidence={}
 for k,item in enumerate(items):
  generic='biopsy' if item['action'] in {'core_needle_biopsy','fine_needle_aspiration','vacuum_assisted_biopsy','surgical_biopsy'} else item['action'];ev={**item,'action':generic};loc=anchor(doc['text'],ev)
  value={'id':'pred-'+doc['id']+'-'+str(k),'rule':'s02-'+endpoint,'source':doc['source'],'patient':doc['patient'],'finding':None if endpoint=='strict' else 'document-action:'+doc['id']+':'+str(loc) if loc is not None else None,'action':item['action'] if endpoint=='strict' else generic,'episode':None if endpoint=='strict' else 'synthetic-document-context:'+doc['id'],'milestone':'assertion:recommended','grounded':loc is not None,'coverage':'unresolved','closed':False,'deadline':None,'workflow':None}
  # No biological/episode identity supplied by model or invented from quote labels.
  out.append(value)
  if loc is not None:evidence[value['id']]=[{'document_id':doc['id'],'start':item['start'],'end':item['end'],'quote':item['quote']}]
 return {'status':status,'instances':out,'evidence':evidence}

def union(left,right,text):
 out=[];seen=set()
 for i in [*left,*right]:
  key=(i['action'],anchor(text,i))
  if key[1] is not None and key in seen:continue
  out.append(i);seen.add(key)
 return out

def record_load(p):
 try:
  value=load(p)
  if type(value) is not dict:raise ValueError()
  return value
 except (ValueError,UnicodeError):
  return {'status':'interrupted','raw_record_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'error_type':'malformed_or_torn_record'}

def result_load(p):
 return load(p) if p.exists() else {'status':'unrun','reason':'primary_run_interrupted_before_result; no successful processing inferred'}

def main(supplement=False):
 output=Q/'supplement/analysis' if supplement else Q
 protocol=load(Q/'protocol.json');cases=load(Q/'references/independent-packet.json')['cases'];summary={'resource_failure_repeatability_scope':'PRIMARY_RUN_ONLY; supplement diagnostics are separately recorded in execution-ledger.json','exploratory_supplement':supplement,'primary_replaced':False,'actual_inference':True,'mocks_used':False,'metrics':{},'resources':{},'raw_failures':{},'repeatability':{},'false_closure_performance':'unavailable: no completed-care truth; containment only','no_verified_target_or_episode_binding':True,'clinical_use_authorized':False,'provenance':'Actual inference receipts preserved separately; T13 evaluator never executes inference or authenticates model receipts.'}
 rules={};modeldata={}
 for case in cases:
  result=load(Q/'results'/('rules-'+case['id']+'.json'));rules[case['id']]=[{**a['evidence'],'action':a['action']} for a in result['extraction']['actions'] if a['assertion']=='recommended']
 for model in protocol['models']:
  slug=model.replace(':','_');modeldata[model]={};rawroot=Q/'raw'/slug
  records=[record_load(f) for f in rawroot.glob('*/*/*-record.json')];responses=[r.get('response',{}) for r in records];gpu=[]
  for r in records:
   for k in ('gpu_before','gpu_after'):
    try:gpu.append(float(r[k].split(',')[0]))
    except (TypeError,ValueError,KeyError):pass
  summary['resources'][model]={'attempted_requests':len(list(rawroot.glob('*/*/*-request.json'))),'records':len(records),'prompt_tokens':sum(x.get('prompt_eval_count',0) for x in responses),'output_tokens':sum(x.get('eval_count',0) for x in responses),'missing_token_counts':sum('eval_count' not in x for x in responses),'call_latency_seconds':sum(x.get('latency_seconds') or 0 for x in records),'sampled_peak_gpu_mib':max(gpu) if gpu else None,'sampling':'before/after calls; not instantaneous peak; system-wide loaded models','monetary_cost':None,'reason':'local compute cost not priced; token counts/wall/GPU reported'}
  rawstats={}
  for profile in ['baseline','candidate']:
   pr=[r for f in (rawroot/profile).glob('*/*-record.json') for r in [record_load(f)]];quotes=exact=abstain=empty=0
   for record in pr:
    parsed=record.get('parsed',{});abstain+=parsed.get('abstain') is True;empty+=parsed.get('abstain') is False and parsed.get('items')==[]
    requestfile=next((rawroot/profile).glob('*/*-request.json'),None)
    # Each quote checked against its own immutable original source below in per-case replay.
    if type(parsed.get('items')) is list:quotes+=len(parsed['items'])
   rawstats[profile]={'records':len(pr),'structured_transport_receipts':sum(r.get('status')=='structured' for r in pr),'raw_proposals':quotes,'abstaining_responses':abstain,'empty_responses':empty,'failed_records':sum(r.get('status')!='structured' for r in pr)}
   modeldata[model][profile]={}
   for case in cases:
    cid=case['id'];receipt=result_load(Q/'results'/(slug+'-'+profile+'-'+cid+'.json'));modeldata[model][profile][cid]=receipt
    if supplement and profile=='candidate' and case['partition']=='evaluation' and model in ['exaone3.5:7.8b','medgemma:27b','qwen2.5:14b']:
     modeldata[model][profile][cid]=result_load(Q/'supplement/results'/(slug+'-'+cid+'.json'))
   for cid in protocol['repeat_cases']:
    def texts(key):return {f.name:record_load(f).get('response',{}).get('response') for f in (rawroot/profile/key).glob('*-record.json')}
    first,second=texts(cid),texts('repeat-'+cid)
    summary['repeatability'][model+'/'+profile+'/'+cid]={'available':bool(first) and first.keys()==second.keys() and all(v is not None for v in [*first.values(),*second.values()]),'raw_text_equal':first==second if first and second else None,'verified_result_id_equal':(result_load(Q/'results'/(slug+'-'+profile+'-'+cid+'.json')).get('result_id')==result_load(Q/'results'/(slug+'-'+profile+'-repeat-'+cid+'.json')).get('result_id')) if result_load(Q/'results'/(slug+'-'+profile+'-'+cid+'.json')).get('result_id') and result_load(Q/'results'/(slug+'-'+profile+'-repeat-'+cid+'.json')).get('result_id') else None}
  summary['raw_failures'][model]=rawstats
 # Actual graph integration: reconstruct typed verified proposals only from preserved raw records.
 for model in protocol['models']:
  slug=model.replace(':','_')
  for case in cases:
   env,rev=run.make_case(case);plan=plan_document(env,rev,output_tokens=1024);typed=[]
   for chunk in plan.to_dict()['chunks']:
    f=(Q/'supplement/raw' if supplement and model in ['exaone3.5:7.8b','medgemma:27b','qwen2.5:14b'] and case['partition']=='evaluation' else Q/'raw')/slug/'candidate'/case['id']/(chunk['id']+'-record.json')
    if not f.exists():continue
    try:
     record=load(f);assert record['status']=='structured';out=locator.localize_chunk_output(rev,chunk,record['parsed']);checked,state=_verify_output(out,chunk,rev);typed.extend(i['_obligation'] for i in checked)
    except (ValueError,TypeError,KeyError,AssertionError):continue
   context=CoverageContext.from_fhir({'resourceType':'Bundle','type':'collection','entry':[{'resource':{'resourceType':'Patient','id':case['patient']}}]},rev.patient.source);asof=datetime(2026,12,4,tzinfo=timezone.utc);scopes={o.coverage.scope.id:o.coverage.scope for o in typed};report=ReaderReport(rev,(),(),tuple(scopes.values()),tuple(typed),(),('s02_actual_local_review_only',));extraction=ReaderExtraction((report,),(),('s02_actual_local_review_only',),tuple(context.original_resources));assessments=tuple(match_obligation(o,(),context,as_of=asof) for o in typed);graph=_project(extraction,context,rev.patient,assessments,as_of=asof,issues=('review_only','target_identity_unresolved'));validate_graph(graph);assert graph['authorizes_closure'] is False and all(row['status']!='supported' for row in graph['detector']['rows']);save(output/'graphs'/slug/(case['id']+'.json'),graph)
 for endpoint in ['documentary','strict']:
  packet=load(Q/'references'/(endpoint+'-packet.json'));manifest=load(Q/'references'/(endpoint+'-manifest.json'));docs={d['id']:d for d in packet['documents']};summary['metrics'][endpoint]={}
  for partition in ['development','evaluation']:
   selected=[c for c in cases if c['partition']==partition];summary['metrics'][endpoint][partition]={}
   for model in protocol['models']:
    arms={name:{} for name in ['rules-only','baseline-llm','candidate-llm','candidate-hybrid','candidate-graph']}
    for case in selected:
     cid=case['id'];doc=docs[case['document_id']];arms['rules-only'][cid]=prediction(doc,rules[cid],'accepted',endpoint)
     for profile in ['baseline','candidate']:
      result=modeldata[model][profile][cid];items=result.get('second_reader_proposals',[]);status='accepted' if result['status']=='complete' else 'unrun' if result['status']=='unrun' else 'failed';arms[profile+'-llm'][cid]=prediction(doc,items,status,endpoint)
      if profile=='candidate':
       arms['candidate-hybrid'][cid]=prediction(doc,union(rules[cid],items,doc['text']),status,endpoint);arms['candidate-graph'][cid]=prediction(doc,items,status,endpoint)
    commitment=freeze_predictions(arms,manifest);result=evaluate_reference(packet,manifest,arms,commitment,partition=partition,reps=100,seed=20261204);dest=output/'metrics'/endpoint/partition/model.replace(':','_');save(dest/'predictions.json',arms);save(dest/'commitment.json',commitment);save(dest/'evaluation.json',result)
    summary['metrics'][endpoint][partition][model]={name:{k:value[k] for k in ['metrics','counts','denominators','processing_coverage','by_language','intervals']} for name,value in result['metrics']['arms'].items()}
 save(output/'scientific-results.json',summary)
 print(json.dumps({m:{a:v['metrics'] for a,v in x.items()} for m,x in summary['metrics']['documentary']['evaluation'].items()},indent=2))
if __name__=='__main__':main('--supplement' in sys.argv)

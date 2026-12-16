"""Read-only raw-output error analysis; no model, reference or prompt changes."""
import json,collections
from pathlib import Path
Q=Path(__file__).resolve().parents[1]/'models';out=[]
for p in sorted((Q/'actual').glob('*-record.json')):
 if '-worker-record' in p.name:continue
 r=json.loads(p.read_text());body=r.get('response',{}).get('response');category='accepted'
 if r['status']!='accepted':
  if not r.get('actual_inference'):category='transport_or_unconfirmed_generation'
  else:
   try:
    d=json.loads(body)
    if not isinstance(d,dict) or set(d)!={'items','abstain'} or type(d.get('items')) is not list or type(d.get('abstain')) is not bool:category='top_level_selection_schema'
    elif any(not isinstance(x,dict) or set(x)!={'action_span_id','target_span_ids','action'} or type(x['action_span_id']) is not str or type(x['target_span_ids']) is not list or any(type(s) is not str for s in x['target_span_ids']) or type(x['action']) is not str for x in d['items']):category='item_selection_schema'
    else:category='evidence_selection_or_link_verifier_refusal'
   except (ValueError,TypeError):category='json_parse_or_structure'
 out.append({'id':r['id'],'model':r['model'],'case_id':r['case_id'],'repeat':r['repeat'],'actual_generation':r['actual_inference'],'status':r['status'],'category':category,'response_sha256':r['response_sha256']})
assert len(out)==48
result={'schema':'clinloop.blocker.raw-output-error-ledger.v1','tuning':False,'network_calls':0,'all_48_cells':dict(collections.Counter(x['category'] for x in out)),'per_model':{m:dict(collections.Counter(x['category'] for x in out if x['model']==m)) for m in sorted({x['model'] for x in out})},'cells':out,'limits':'Structural classification only. Verifier-refused links are not labelled hallucinations without independent clinical adjudication. No counterfactual credit or raw generation modified.'}
Path(__file__).with_name('model-failure-ledger.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k!='cells'},indent=2))

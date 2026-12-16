"""Freeze source-grounded engineering endpoints and inference budgets before calls."""
from pathlib import Path
import sys,json,hashlib,re
R=Path(__file__).resolve().parents[2];C=R.parent;Q=Path(__file__).resolve().parent;E=C/'phase2-s01-s02-20261204-evidence';sys.path.insert(0,str(R))
from src.clinloop_engine.source_identity import SourceIdentity
from src.validation.reference_integrity import digest,freeze_reference
from src.clinloop_engine import quote_locator as locator,research_second_reader as legacy
raw=json.loads((Q/'references/independent-packet.json').read_text());assert hashlib.sha256((Q/'references/independent-packet.json').read_bytes()).hexdigest()=='0652862a8501d7ee9465cbe2cdfc77dc66c1236736ac54452239193d498863c0'
def write(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
for endpoint in ['documentary','strict']:
 packet={'schema_version':1,'synthetic_only':True,'dataset_id':'s02-independent-'+endpoint,'version':'1','purpose':'sealed_simulation','partition_axes':['patient','document','site','template'],'governance':{'human_qualification':'pending','study_authorization':'pending','clinical_use_authorized':False},'documents':[],'cases':[]}
 for case in raw['cases']:
  doc={'id':case['document_id'],'site':case['site'],'source':SourceIdentity('s02-'+case['site'],'text').key,'patient':case['patient'],'document_group':case['document_id'],'version':'1','text':case['text'],'sha256':case['text_sha256'],'language':case['language'],'completeness':'complete'};packet['documents'].append(doc)
  inst=[];evidence={};facts=[]
  if case['id']=='eval-repeated':
   # Independent source text has two distinct target-specific recommendations.
   q='Recommend MRI';positions=[m.start() for m in re.finditer(q,case['text'])];facts=[(a,a+len(q),q,'mri',label) for a,label in zip(positions,['C','D'])]
  else:
   for value in case['expected_review_items']:
    ev=value['expected_evidence'];labels=value['authored_synthetic_target_label'].split(',') if endpoint=='strict' else [value['authored_synthetic_target_label']]
    for label in labels:facts.append((ev['start'],ev['end'],ev['quote'],value['strict_subtype_label'] if endpoint=='strict' else value['expected_review_only_action'],label))
  for k,(a,b,q,action,label) in enumerate(facts):
   generic='biopsy' if action=='core_needle_biopsy' else action
   token=re.search(legacy.ACTION[generic][1],q,re.I);assert token
   anchor=a+token.start();item={'id':case['id']+'-ref-'+str(k),'rule':'s02-'+endpoint,'source':doc['source'],'patient':doc['patient'],'finding':('target:'+doc['id']+':'+label) if endpoint=='strict' else 'document-action:'+doc['id']+':'+str(anchor),'action':action,'episode':'synthetic-document-context:'+doc['id'],'milestone':'assertion:recommended','grounded':True,'coverage':'unresolved','closed':False,'deadline':None,'workflow':None};inst.append(item);evidence[item['id']]=[{'document_id':doc['id'],'start':a,'end':b,'quote':q}]
  ref={'id':case['id'],'patient_group':case['patient'],'language':case['language'],'instances':inst};h=digest(ref)
  packet['cases'].append({'id':case['id'],'partition':case['partition'],'patient_group':case['patient'],'template_family':case['template_family'],'document_ids':[doc['id']],'reference':ref,'evidence':evidence,'annotations':[{'reviewer_id':'synthetic-engineering-a','origin':'synthetic_engineering','reference_sha256':h,'independent':True},{'reviewer_id':'synthetic-engineering-b','origin':'synthetic_engineering','reference_sha256':h,'independent':True}],'adjudication':{'state':'resolved_synthetic','reviewer_id':'synthetic-engineering-c','reference_sha256':h,'rationale':'Machine schema placeholders for authored synthetic facts only; no human identities/labels/approval.'}})
 write(Q/'references'/(endpoint+'-packet.json'),packet);write(Q/'references'/(endpoint+'-manifest.json'),freeze_reference(packet))
inv=json.loads((E/'inventory-before.json').read_text());models=['medgemma:27b','medgemma:4b','qwen2.5:14b','exaone3.5:7.8b'];tags={m['name']:m for m in inv['tags']['models']}
protocol={'schema':'clinloop.s02.actual-inference.v1','models':{m:tags[m]['digest'] for m in models},'options':{'temperature':0.0,'seed':20261204,'num_predict':600,'num_ctx':8192,'top_p':0.9,'repeat_penalty':1.1},'prompts':{'baseline':{'prefix':legacy.PROMPT,'system':legacy.SYSTEM_PROMPT},'candidate':{'prefix':locator.PROMPT,'system':locator.SYSTEM_PROMPT}},'chunk_budget_bytes':5000,'output_reserved_tokens':1024,'per_call_seconds':28,'t16_timeout_seconds':30,'per_model_seconds':180,'total_seconds':720,'response_bytes':256000,'max_retries':0,'repeat_cases':['dev-en','dev-ko'],'sequential':True,'endpoint':'http://127.0.0.1:11434','clinical_use_authorized':False,'evaluation_tuning':False,'candidate_contract':locator.contract_digest(),'baseline_contract':legacy.contract_digest(),'strict_target_binding':'unavailable: no identity invention','hybrid_policy':'complete only if inference is complete; rules-only retained as separate available arm','span_id_and_constrained_selection':'design comparison only; no actual inference claimed for unimplemented alternatives'}
write(Q/'protocol.json',protocol)
# Freeze will be completed after runner/projection review, before inference.
print('Source references frozen; evaluation positives documentary5 /strict6, development2 each')

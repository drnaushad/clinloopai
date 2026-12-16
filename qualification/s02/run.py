"""Sequential bounded synthetic local generation; existing T16 process/verifier."""
from pathlib import Path
import sys,json,time,hashlib,subprocess,requests,os,tempfile
from datetime import datetime,timezone
R=Path(__file__).resolve().parents[2];Q=Path(__file__).resolve().parent;sys.path.insert(0,str(R))
from src.clinloop_engine import quote_locator as locator
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.source_envelope import SourceEnvelope
from src.clinloop_engine.document_sources import page_record,summary
from src.clinloop_engine.clinical_identity import PatientIdentity,SourceReference,DocumentIdentity,DocumentRevision
from src.clinloop_engine.long_document import plan_document,process_document
from src.clinloop_engine.model_json import strict_object

def save(p,x):
 p.parent.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile(mode='w',encoding='utf8',dir=p.parent,prefix='.'+p.name+'.',delete=False) as output:
  output.write(json.dumps(x,ensure_ascii=False,indent=2)+'\n');output.flush();os.fsync(output.fileno());name=output.name
 os.replace(name,p)
def gpu():
 try:return subprocess.check_output(['nvidia-smi','--query-gpu=memory.used,utilization.gpu','--format=csv,noheader,nounits'],timeout=3).decode().strip()
 except Exception:return None

def make_case(case):
 text=case['text'];source=SourceIdentity('s02-'+case['site'],'text');patient=PatientIdentity(source,case['patient']);raw=text.encode();pages=[page_record(1,text,None,method='utf8-text')];data={'kind':'text','pages':pages,'page_count':1,'sha256':hashlib.sha256(raw).hexdigest(),**summary(pages)}
 env=SourceEnvelope.from_extraction(raw,data,source,synthetic_only=True,patient=patient)
 rev=DocumentRevision(DocumentIdentity(SourceReference(patient,'DiagnosticReport/'+case['document_id'])),'1',text)
 return env,rev

def get(path):
 with requests.Session() as s:
  s.trust_env=False;r=s.get('http://127.0.0.1:11434/api/'+path,timeout=5,allow_redirects=False);r.raise_for_status();return r.json()

class Runner:
 def __init__(self,model,digest,profile,rev,directory,deadline,p):self.model=model;self.digest=digest;self.profile=profile;self.rev=rev;self.directory=str(directory);self.deadline=deadline;self.p=p
 def checkpoint_identity(self):
  tags={t['name']:t['digest'] for t in get('tags')['models']}
  return {'model':self.model,'digest':self.digest} if tags.get(self.model)==self.digest else None
 def __call__(self,chunk):
  p=self.p;prefix=p['prompts'][self.profile];payload={'model':self.model,'system':prefix['system'],'prompt':prefix['prefix']+chunk['text'],'stream':False,'format':'json','keep_alive':'30s','options':p['options']};directory=Path(self.directory);stem=chunk['id'];request=directory/(stem+'-request.json');responsefile=directory/(stem+'-response.bytes');recordfile=directory/(stem+'-record.json')
  if request.exists():raise ValueError('Never overwrite inference evidence')
  assert self.checkpoint_identity() is not None
  assert len((payload['system']+payload['prompt']).encode())+p['options']['num_predict']+512<=p['options']['num_ctx']
  started=time.monotonic();remaining=min(p['per_call_seconds'],self.deadline-started)
  if remaining<=0:raise TimeoutError('Frozen inference budget exhausted')
  save(request,{'actual_inference':True,'started_utc':datetime.now(timezone.utc).isoformat(),'profile':self.profile,'checkpoint':{'model':self.model,'digest':self.digest},'revision_id':self.rev.id,'chunk':{k:chunk[k] for k in ['id','start','end']},'payload':payload})
  record={'actual_inference':True,'status':'started'};save(recordfile,record)
  record['gpu_before']=gpu();raw=bytearray()
  try:
   with requests.Session() as s:
    s.trust_env=False
    with s.post('http://127.0.0.1:11434/api/generate',json=payload,timeout=(2,remaining),allow_redirects=False,stream=True) as response:
     record['http_status']=response.status_code
     with responsefile.open('xb') as output:
      for block in response.iter_content(8192):
       raw.extend(block);output.write(block);output.flush()
       if len(raw)>p['response_bytes'] or time.monotonic()-started>remaining:raise ValueError('Frozen response budget exceeded')
     if response.status_code!=200:raise ValueError('Local transport failed')
   data=json.loads(raw);record['response']=data
   if data.get('model')!=self.model or data.get('done') is not True or data.get('done_reason')!='stop' or self.checkpoint_identity() is None:raise ValueError('Incomplete or changed checkpoint')
   parsed=strict_object(data['response'],fenced=True)
   record['parsed']=parsed
   if type(parsed) is not dict or set(parsed)!={'items','abstain'} or type(parsed['items']) is not list or len(parsed['items'])>30 or type(parsed['abstain']) is not bool or parsed['abstain'] and parsed['items']:raise ValueError('Invalid structured contract')
   out=locator.localize_chunk_output(self.rev,chunk,parsed) if self.profile=='candidate' else {'done':True,'done_reason':'stop',**parsed}
   record['status']='structured';return out
  except Exception as error:
   record['status']='failed';record['error_type']=type(error).__name__
   return {'done':False,'done_reason':'qualification_failed','items':[],'abstain':True}
  finally:
   if not responsefile.exists():responsefile.write_bytes(raw)
   record.update(latency_seconds=time.monotonic()-started,gpu_after=gpu(),response_sha256=hashlib.sha256(raw).hexdigest(),response_bytes=len(raw));save(recordfile,record)

def reconcile_interrupted(directory):
 """Parent records interrupted owned worker; raw partial bytes never disappear."""
 for request in Path(directory).glob('*-request.json'):
  stem=request.name.removesuffix('-request.json');recordfile=request.with_name(stem+'-record.json');rawfile=request.with_name(stem+'-response.bytes')
  original_bytes=recordfile.read_bytes() if recordfile.exists() else b''
  try:
   original=json.loads(original_bytes)
   if type(original) is not dict:raise ValueError()
  except (ValueError,UnicodeError):
   original={}
   preserved=request.with_name(stem+'-interrupted-original-record.bytes')
   if not preserved.exists():preserved.write_bytes(original_bytes)
  if original.get('status') in {'structured','failed','interrupted'}:continue
  save(request.with_name(stem+'-interrupted-initial.json'),original)
  raw=rawfile.read_bytes() if rawfile.exists() else b''
  save(recordfile,{'actual_inference':True,'status':'interrupted','reason':'owned_worker_timeout_or_exit','response_sha256':hashlib.sha256(raw).hexdigest(),'response_bytes':len(raw),'latency_seconds':None,'original_record_preserved':True})

def main():
 frozen=json.loads((Q/'pre-inference-freeze.json').read_text())
 for f,h in frozen['files'].items():assert hashlib.sha256((R/f).read_bytes()).hexdigest()==h,f
 assert not list((Q/'raw').glob('**/*-request.json')),'Never rerun over existing outputs'
 p=json.loads((Q/'protocol.json').read_text());cases=json.loads((Q/'references/independent-packet.json').read_text())['cases'];byid={c['id']:c for c in cases}
 start=time.monotonic();progress=[]
 for case in cases:
  env,rev=make_case(case);save(Q/'results'/('rules-'+case['id']+'.json'),process_document(env,rev).to_dict())
 for model,digest in p['models'].items():
  mstart=time.monotonic();deadline=min(mstart+p['per_model_seconds'],start+p['total_seconds'])
  for profile in ['baseline','candidate']:
   for cid in [c['id'] for c in cases]+p['repeat_cases']:
    key=cid if not any(x['model']==model and x['profile']==profile and x['case']==cid for x in progress) else 'repeat-'+cid
    if time.monotonic()>=deadline:result={'status':'unrun','reason':'frozen_budget_exhausted'}
    else:
     env,rev=make_case(byid[cid]);plan=plan_document(env,rev,budget_bytes=p['chunk_budget_bytes'],context_tokens=p['options']['num_ctx'],output_tokens=p['output_reserved_tokens']);runner=Runner(model,digest,profile,rev,Q/'raw'/model.replace(':','_')/profile/key,deadline,p);result=process_document(env,rev,plan=plan,runner=runner,max_retries=0,timeout_seconds=p['t16_timeout_seconds']).to_dict()
    reconcile_interrupted(Q/'raw'/model.replace(':','_')/profile/key)
    save(Q/'results'/(model.replace(':','_')+'-'+profile+'-'+key+'.json'),result);progress.append({'model':model,'profile':profile,'case':cid,'repeat':key!=cid,'status':result['status'],'elapsed_model_seconds':round(time.monotonic()-mstart,3)});save(Q/'progress.json',progress);print(json.dumps(progress[-1]),flush=True)
 save(Q/'inventory-after.json',{'tags':get('tags'),'ps':get('ps'),'gpu':gpu(),'elapsed_seconds':time.monotonic()-start})
if __name__=='__main__':main()

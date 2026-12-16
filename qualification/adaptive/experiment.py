"""One frozen synthetic MedGemma2 experiment; no production entrypoint."""
from pathlib import Path
import sys,json,hashlib,time,subprocess,importlib.util
Q=Path(__file__).resolve().parent;R=Q.parents[1];OLD=R/'qualification/integration/models'
sys.path[:0]=[str(OLD),str(R)]
import requests
from bounded_process import execute
from src.clinloop_engine.adaptive_chunks import plan_requests,verify_chunk
from src.clinloop_engine.structured_selection import selection_request,verify_generated_selection
from src.clinloop_engine.source_envelope import SourceEnvelope
from src.clinloop_engine.document_sources import page_record,summary
from src.clinloop_engine.model_json import strict_object
spec=importlib.util.spec_from_file_location('fresh_references',Q/'reference/references.py');refs=importlib.util.module_from_spec(spec);spec.loader.exec_module(refs)
MODEL='medgemma2:26b';DIGEST='7c9577954411d13ae9d9f489699b5b4fd516c767277222f25a1a57445feea42e'
def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def load(split):
 path=Q/'reference'/('development.json' if split=='development' else 'evaluation-input-sealed.json')
 return json.loads(path.read_text())['cases']
def envelope(rev):
 raw=rev.original_text.encode();pages=[page_record(1,rev.original_text,None,method='utf8-text')]
 return SourceEnvelope.from_extraction(raw,{'kind':'text','text':rev.original_text,'pages':pages,'page_count':1,'sha256':sha(raw),**summary(pages)},rev.patient.source,synthetic_only=True,patient=rev.patient)
def hashes():
 paths=sorted((R/'src').rglob('*.py'))+sorted((Q/'reference').glob('*'))+[Q/n for n in ['experiment.py','score.py','test_experiment.py','acceptance.json']]+[OLD/n for n in ['support.py','evaluate.py','bounded_process.py']]+[R/'requirements.lock']
 return {str(p.relative_to(R)):sha(p.read_bytes()) for p in paths if p.is_file()}
def prepare():
 cells=[];plans={}
 # Development cells precede a single evaluation; no adaptation after execution.
 dev=load('development');selected=[next(c for c in dev if c['language']==lang) for lang in ['en','ko']]
 for split,cases in [('development',selected),('evaluation',load('evaluation'))]:
  for c in cases:
   rev=refs.revision(c)
   if split=='evaluation':
    row=dict(case_id=c['id'],split=split,arm='baseline',kind='whole',chunk_id=None)
    try:row['request']=selection_request(rev,MODEL)
    except ValueError:row['preflight_refused']=True
    cells.append(row)
   try:
    plan=plan_requests(envelope(rev),rev,MODEL);plans[c['id']]=plan
    for chunk in plan['requests']:
     row=dict(case_id=c['id'],split=split,arm='candidate',kind='chunk',chunk_id=chunk['id'])
     if chunk['status']=='planned':row['request']={'payload':chunk['payload'],'manifest_id':plan['manifest_id']}
     else:row['preflight_refused']=True
     cells.append(row)
   except ValueError:
    plans[c['id']]=None;cells.append(dict(case_id=c['id'],split=split,arm='candidate',kind='document_refusal',chunk_id=None,preflight_refused=True))
 for i,c in enumerate(cells):
  c['id']=f'{i:03d}';c['model']=MODEL
  if 'request' in c:c['request_sha256']=sha(json.dumps(c['request'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode())
 return cells,plans

def freeze():
 assert not (Q/'protocol.json').exists();cells,plans=prepare()
 assert len(cells)<=48,'Frozen48-cell total budget exceeded; refuse experiment without dropping cases'
 save(Q/'protocol.json',dict(schema='clinloop.adaptive.experiment.v1',model=MODEL,digest=DIGEST,cells=cells,plans=plans,source_hashes=hashes(),request_max=48,per_call_seconds=120,total_seconds=300,retries=0,response_bytes=128000,reference_scope='fresh independently authored internal synthetic, not clinician-labelled/external sealing',clinical_use_authorized=False))

def gpu():
 try:return subprocess.check_output(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],text=True,timeout=3).strip()
 except (OSError,subprocess.SubprocessError):return None

def worker(id):
 p=json.loads((Q/'protocol.json').read_text());assert p['source_hashes']==hashes();cell=next(c for c in p['cells'] if c['id']==id);d=Q/'actual';raw=bytearray()
 record={k:cell[k] for k in ['id','model','case_id','split','arm','kind','chunk_id']};record.update(status='failed',submission_attempted=False,actual_inference=False,schema_valid=False,semantic_verified=False,prompt_tokens=None,output_tokens=None,gpu_before_MiB=gpu(),gpu_after_MiB=None)
 save(d/(id+'-worker.json'),record);s=requests.Session();s.trust_env=False
 def tags():
  r=s.get('http://127.0.0.1:11434/api/tags',timeout=3,allow_redirects=False);r.raise_for_status();return {m['name']:m['digest'] for m in r.json()['models']}
 try:
  assert tags().get(MODEL)==DIGEST
  record['submission_attempted']=True;save(d/(id+'-worker.json'),record)
  with s.post('http://127.0.0.1:11434/api/generate',json=cell['request']['payload'],stream=True,timeout=(3,115),allow_redirects=False) as response:
   record['http_status']=response.status_code
   with (d/(id+'-response.bytes')).open('xb') as f:
    for block in response.iter_content(4096):
     raw.extend(block);f.write(block);f.flush()
     if len(raw)>p['response_bytes']:raise ValueError('response byte budget exceeded; at most one4096byte chunk excess')
   response.raise_for_status()
  data=json.loads(raw);record['response']=data
  assert data.get('model')==MODEL and data.get('done') is True
  record.update(actual_inference=True,prompt_tokens=data.get('prompt_eval_count'),output_tokens=data.get('eval_count'))
  assert data.get('done_reason')=='stop' and tags().get(MODEL)==DIGEST
  c=next(c for c in load(cell['split']) if c['id']==cell['case_id']);rev=refs.revision(c);parsed=strict_object(data['response'])
  # Reuse the independently reviewed serialization parser; semantic acceptance
  # is deliberately separate so unsupported raw proposals remain scoreable.
  spec=importlib.util.spec_from_file_location('prior_support',OLD/'support.py');support=importlib.util.module_from_spec(spec);spec.loader.exec_module(support)
  record['parsed']=support.parsed_schema(rev,data['response']);record['schema_valid']=True
  try:
   checked=(verify_generated_selection(rev,cell['request']['manifest_id'],data['response']) if cell['kind']=='whole' else verify_chunk(envelope(rev),rev,p['plans'][c['id']],cell['chunk_id'],data['response']))
   record.update(verified=checked,semantic_verified=True,status='partially_rejected' if checked['rejections'] else 'accepted')
  except ValueError as error:record.update(status='semantic_rejected',semantic_error=type(error).__name__)
 except Exception as error:record.update(error_type=type(error).__name__,error_message=str(error)[:500],stop_remaining=isinstance(error,(requests.Timeout,requests.ConnectionError)))
 finally:
  path=d/(id+'-response.bytes')
  if not path.exists():path.write_bytes(raw)
  record.update(response_sha256=sha(raw),response_bytes=len(raw),gpu_after_MiB=gpu());save(d/(id+'-worker.json'),record)

def run():
 p=json.loads((Q/'protocol.json').read_text());assert p['source_hashes']==hashes();d=Q/'actual';d.mkdir(exist_ok=False);records=[];start=time.monotonic();stop=False
 for cell in p['cells']:
  id=cell['id'];rec={k:cell[k] for k in ['id','model','case_id','split','arm','kind','chunk_id']};rec.update(status='unrun',submission_attempted=False,actual_inference=False,schema_valid=False,semantic_verified=False,prompt_tokens=None,output_tokens=None)
  remaining=min(p['per_call_seconds'],p['total_seconds']-(time.monotonic()-start))
  if cell.get('preflight_refused'):rec.update(status='refused',reason='explicit_source_or_request_budget_refusal')
  elif stop or remaining<=0:rec['reason']='budget_or_uncertain_prior_generation'
  else:
   save(d/(id+'-request.json'),cell)
   boundary=execute([sys.executable,'-B',__file__,'--worker',id],timeout=remaining,stdout_path=d/(id+'-stdout.txt'),stderr_path=d/(id+'-stderr.txt'))
   path=d/(id+'-worker.json')
   if path.exists():rec=json.loads(path.read_text())
   else:rec.update(status='failed',error_type='worker_without_receipt')
   rec.update(latency_seconds=boundary['wall_seconds'],process_boundary=boundary)
   if boundary['timed_out']:rec.update(status='failed',error_type='owned_client_wallclock_timeout',server_execution_unknown=True);stop=True
   if rec.get('stop_remaining'):stop=True
   rawpath=d/(id+'-response.bytes')
   if not rawpath.exists():rawpath.write_bytes(b'')
   raw=rawpath.read_bytes();rec.update(response_sha256=sha(raw),response_bytes=len(raw))
  save(d/(id+'-record.json'),rec);records.append({k:v for k,v in rec.items() if k not in {'response','parsed','verified'}});save(Q/'execution-ledger.json',dict(cells=records,total_seconds=time.monotonic()-start,clinical_use_authorized=False));print(id,cell['split'],cell['arm'],rec['status'],round(rec.get('latency_seconds',0),2),flush=True)
if __name__=='__main__':
 if '--freeze' in sys.argv:freeze()
 elif '--worker' in sys.argv:worker(sys.argv[-1])
 else:run()

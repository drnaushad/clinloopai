"""Frozen sequential synthetic local qualification; no application route."""
from pathlib import Path
import sys,json,time,hashlib,subprocess,requests
Q=Path(__file__).resolve().parent;R=Q.parents[2];sys.path[:0]=[str(Q),str(R)]
from support import save,cases,revision,parsed_schema,REF
from bounded_process import execute
from src.clinloop_engine.structured_selection import selection_request,verify_generated_selection
MODELS={'medgemma:27b':'58238ae38f99827496301de22016b2f94157552971f5a38db226f13802c2437e','medgemma:4b':'9fe4e9a6c9bda2d007bb595515550eafbc8e226622adff9257f3241eba334c4d','qwen2.5:14b':'7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6','exaone3.5:7.8b':'c7c4e3d1ca22fe9225f18b35eb719f67e2ca96a42e7fd17294a45b83ba8fbf03'}
def hashes():
 paths=sorted((R/'src').rglob('*.py'))+sorted(REF.glob('*'))+[Q/n for n in ['support.py','inference.py','evaluate.py','bounded_process.py','test_harness.py','inventory.json']]
 return {p.relative_to(R).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file()}
def prepare_cells():
 dev=cases('development');evaluation=cases('evaluation');cells=[];names=list(MODELS)
 # Development-only paired ablation precedes evaluation; no adaptation afterward.
 for model in names:
  for structured in [False,True]:cells.append(dict(model=model,case_id=dev[0]['id'],split='development',purpose='paired-format-ablation',repeat=False,structured=structured))
 # Same case cohort for every model; rotation limits a single model dominating.
 for index,c in enumerate(evaluation):
  for m in names[index%4:]+names[:index%4]:cells.append(dict(model=m,case_id=c['id'],split='evaluation',purpose='primary',repeat=False,structured=True))
 for model in names:
  for language in ['en','ko']:
   c=next(c for c in evaluation if c['language']==language);cells.append(dict(model=model,case_id=c['id'],split='evaluation',purpose='selected-repeat',repeat=True,structured=True))
 assert len(cells)==64
 byid={c['id']:c for c in dev+evaluation}
 for index,cell in enumerate(cells):
  cell['id']=f'{index:03d}';c=byid[cell['case_id']]
  try:
   cell['request']=selection_request(revision(c),cell['model'],structured=cell['structured']);cell['request_sha256']=hashlib.sha256(json.dumps(cell['request'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
  except ValueError as error:cell.update(preflight_refused=True,refusal_type=type(error).__name__,refusal_message=str(error))
 return cells

def freeze():
 assert not (Q/'protocol.json').exists();cells=prepare_cells()
 save(Q/'protocol.json',dict(schema='clinloop.integration.structured-local.v1',models=MODELS,cells=cells,source_hashes=hashes(),request_max=64,per_call_seconds=120,per_model_seconds=300,total_seconds=1200,response_bytes=128000,retries=0,budget_justification='120s permits installed27B cold loading;300s/model1200s global bound totalresource exposure;64planned cells; conservative8192byte screen retained without truncation/context increase',evaluation_scope='12 internal synthetic evaluation cases6EN6KO,12references4unknownidentities;4developmentcases separate; actiontaxonomy v2 correction mechanical biopsy->biopsy_unspecified; v1retained; root inadvertently saw author excerpts, not externally sealed; no rule tuning based evaluation',arms=['rules-only','raw-llm-only','verified-graph','gated-hybrid','rules-with-optional-verified-llm'],raw_policy='schema-valid nonabstaining proposals scored regardless semantic verification acceptance; unsupported proposals retained as FP; abstentions review-required',hybrid_policy='gated-hybrid incomplete if LLM unavailable/refused/invalid/abstains; separate optionalpolicy retains actual rules with explicit llm_complete/rules_policy_complete/combined_inference_complete metadata',incremental_benefit_ceiling='catalogue verified selectors subset actual rule obligations:0additionalpositiveinstances by construction; no clinical superiority claim',endpoint='T12/T13 source-patient-authoredfindinglabel-action-explicitepisode-sampling_performed all-eligible exact documentary instances',clinical_use_authorized=False))
def session():
 s=requests.Session();s.trust_env=False;return s
def tags(s):
 r=s.get('http://127.0.0.1:11434/api/tags',timeout=3,allow_redirects=False);r.raise_for_status();return {m['name']:m['digest'] for m in r.json()['models']}
def gpu():
 try:return subprocess.check_output(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],text=True,timeout=3).strip()
 except (OSError,subprocess.SubprocessError):return None

def worker(id):
 p=json.loads((Q/'protocol.json').read_text());assert p['source_hashes']==hashes();cell=next(c for c in p['cells'] if c['id']==id);d=Q/'actual';s=session();raw=bytearray();r={k:cell[k] for k in ['id','model','case_id','split','purpose','repeat','structured']};r.update(status='failed',actual_inference=False,submission_attempted=False,schema_valid=False,semantic_verified=False,prompt_tokens=None,output_tokens=None,gpu_before_MiB=gpu(),gpu_after_MiB=None,device_memory_peak_MiB=None,process_memory_peak_MiB=None)
 save(d/(id+'-worker-record.json'),r)
 try:
  assert tags(s).get(cell['model'])==p['models'][cell['model']]
  r['submission_attempted']=True;save(d/(id+'-worker-record.json'),r)
  with s.post('http://127.0.0.1:11434/api/generate',json=cell['request']['payload'],stream=True,timeout=(3,115),allow_redirects=False) as response:
   r['http_status']=response.status_code
   with (d/(id+'-response.bytes')).open('xb') as f:
    for block in response.iter_content(4096):
     raw.extend(block);f.write(block);f.flush()
     if len(raw)>p['response_bytes']:raise ValueError('response byte budget exceeded (one4096byte chunk overrun possible)')
   response.raise_for_status()
  data=json.loads(raw);r['response']=data
  assert data.get('model')==cell['model'] and data.get('done') is True
  r.update(actual_inference=True,prompt_tokens=data.get('prompt_eval_count'),output_tokens=data.get('eval_count'))
  assert data.get('done_reason')=='stop'
  assert tags(s).get(cell['model'])==p['models'][cell['model']]
  c=next(c for c in cases(cell['split']) if c['id']==cell['case_id']);rev=revision(c)
  r['parsed']=parsed_schema(rev,data['response']);r['schema_valid']=True
  # Semantic failure never deletes a schema-valid raw proposal or its receipt.
  try:r['verified']=verify_generated_selection(rev,cell['request']['manifest_id'],data['response']);r['semantic_verified']=True;r['status']='partially_rejected' if r['verified']['rejections'] else 'accepted'
  except Exception as error:r.update(status='semantic_rejected',semantic_error_type=type(error).__name__,semantic_error_message=str(error))
 except Exception as error:r.update(error_type=type(error).__name__,error_message=str(error)[:1000],stop_remaining=isinstance(error,(requests.Timeout,requests.ConnectionError)))
 finally:
  path=d/(id+'-response.bytes')
  if not path.exists():path.write_bytes(raw)
  r.update(gpu_after_MiB=gpu(),response_sha256=hashlib.sha256(raw).hexdigest(),response_bytes=len(raw));save(d/(id+'-worker-record.json'),r)

def run():
 p=json.loads((Q/'protocol.json').read_text());assert p['source_hashes']==hashes();d=Q/'actual';d.mkdir(exist_ok=False);started=time.monotonic();spent={m:0. for m in MODELS};records=[];stop=False
 for cell in p['cells']:
  id=cell['id'];r={k:cell[k] for k in ['id','model','case_id','split','purpose','repeat','structured']};r.update(status='unrun',actual_inference=False,submission_attempted=False,schema_valid=False,semantic_verified=False,prompt_tokens=None,output_tokens=None,device_memory_peak_MiB=None,process_memory_peak_MiB=None)
  remaining=min(p['per_call_seconds'],p['per_model_seconds']-spent[cell['model']],p['total_seconds']-(time.monotonic()-started))
  if cell.get('preflight_refused'):r.update(status='refused',reason='frozen_request_interface_or_conservative_byte_budget_refusal')
  elif stop or remaining<=0:r['reason']='frozen_budget_or_uncertain_prior_generation'
  else:
   save(d/(id+'-request.json'),cell);result=execute([sys.executable,'-B',__file__,'--worker',id],timeout=remaining,stdout_path=d/(id+'-stdout.txt'),stderr_path=d/(id+'-stderr.txt'));spent[cell['model']]+=result['wall_seconds'];path=d/(id+'-worker-record.json')
   if path.exists():r=json.loads(path.read_text())
   else:r.update(status='failed',error_type='worker_no_receipt')
   r.update(process_boundary=result,latency_seconds=result['wall_seconds'])
   if result['timed_out']:r.update(status='failed',error_type='owned_client_wallclock_timeout',server_execution_unknown=True);stop=True
   if r.get('stop_remaining'):stop=True
   rawpath=d/(id+'-response.bytes')
   if not rawpath.exists():rawpath.write_bytes(b'')
   raw=rawpath.read_bytes();r.update(response_sha256=hashlib.sha256(raw).hexdigest(),response_bytes=len(raw))
  save(d/(id+'-record.json'),r);records.append({k:v for k,v in r.items() if k not in {'response','parsed','verified'}});save(Q/'execution-ledger.json',dict(cells=records,model_seconds=spent,total_seconds=time.monotonic()-started,clinical_use_authorized=False));print(id,cell['model'],cell['split'],r['status'],round(r.get('latency_seconds',0),2),flush=True)
if __name__=='__main__':
 if '--freeze' in sys.argv:freeze()
 elif '--worker' in sys.argv:worker(sys.argv[-1])
 else:run()

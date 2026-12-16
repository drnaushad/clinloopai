"""Exploratory missing-exposure supplement; never rewrites primary results."""
from pathlib import Path
import sys,json,time,hashlib
from datetime import datetime,timezone,timedelta
R=Path(__file__).resolve().parents[2];Q=Path(__file__).resolve().parent;sys.path.insert(0,str(R))
from qualification.s02.run import Runner,make_case,save,reconcile_interrupted,get
from src.clinloop_engine.long_document import process_document,plan_document

def main():
 s=Q/'supplement';f=json.loads((s/'freeze.json').read_text())
 for n,h in f['files'].items():assert hashlib.sha256((R/n).read_bytes()).hexdigest()==h,n
 assert not list((s/'raw').glob('**/*-request.json'))
 p=json.loads((Q/'protocol.json').read_text());cases={c['id']:c for c in json.loads((Q/'references/independent-packet.json').read_text())['cases']}
 remaining=max(0,(datetime.fromisoformat(f['absolute_end_utc'])-datetime.now(timezone.utc)).total_seconds());deadline=time.monotonic()+min(300,remaining);progress=[]
 for model in f['models']:
  modeldeadline=min(deadline,time.monotonic()+180)
  for cid in f['case_ids']:
   case=cases[cid];directory=s/'raw'/model.replace(':','_')/'candidate'/cid
   if time.monotonic()>=modeldeadline:result={'status':'unrun','reason':'fixed_supplement_budget_exhausted'}
   else:
    env,rev=make_case(case);plan=plan_document(env,rev,output_tokens=1024);runner=Runner(model,p['models'][model],'candidate',rev,directory,modeldeadline,p);result=process_document(env,rev,plan=plan,runner=runner,max_retries=0,timeout_seconds=30).to_dict();reconcile_interrupted(directory)
   save(s/'results'/(model.replace(':','_')+'-'+cid+'.json'),result);progress.append({'model':model,'case':cid,'status':result['status']});save(s/'progress.json',progress);print(json.dumps(progress[-1]),flush=True)
 save(s/'inventory-after.json',{'tags':get('tags'),'ps':get('ps')})
if __name__=='__main__':main()

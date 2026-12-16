from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys,time,resource
E=Path(__file__).resolve().parent;R=E.parent/'clinloopai-phase1b-t18-20261203';sys.path[:0]=[str(R),str(R/'tests')]
from test_t18_independent_policy import env,grant,apply
from src.clinloop_engine.clinical_identity import PatientIdentity
from src.clinloop_engine.authorization import PolicyStore,PolicyError
with TemporaryDirectory(prefix='clinloop-t18-synthetic-') as d:
 fixture=env.__wrapped__(Path(d));e=next(fixture)
 try:
  source=e['patient'].source;patients=[PatientIdentity(source,'synthetic-'+str(i)) for i in range(20)]
  commands=[grant(e,id='g'+str(i),patient=p,actions=['read','graph']) for i,p in enumerate(patients)]
  start=time.perf_counter();apply(e,*commands);write_ms=(time.perf_counter()-start)*1000
  principal=e['principal']();latencies=[];allow=deny=callbacks=0
  for p in patients:
   start=time.perf_counter();a=e['policy'].decide(principal,p,'read');latencies.append((time.perf_counter()-start)*1000);allow+=a.allowed
   deny+=not e['policy'].decide(principal,p,'export').allowed
  start=time.perf_counter()
  for p in patients:
   assert e['policy'].enforce(principal,p,'graph',lambda:{'synthetic_only':True})=={'synthetic_only':True};callbacks+=1
  enforce_ms=(time.perf_counter()-start)*1000
  start=time.perf_counter();reopened=PolicyStore(e['research'],e['config'],clock=e['clock']);ok=reopened.verify_integrity();reopen_ms=(time.perf_counter()-start)*1000
  assert allow==deny==callbacks==20 and ok
  paths=list(Path(d).glob('policy.db*'));size=sum(p.stat().st_size for p in paths)
  result={'synthetic_only':True,'patients':20,'grants':20,'expected_allow_cases':20,'actual_allow_cases':allow,'expected_deny_cases':20,'actual_deny_cases':deny,'false_allow_count':20-deny,'false_deny_count':20-allow,'guarded_callbacks':callbacks,'batch_write_ms':write_ms,'decision_ms':{'min':min(latencies),'median':sorted(latencies)[len(latencies)//2],'max':max(latencies)},'guarded20_total_ms':enforce_ms,'restart_verify_ms':reopen_ms,'sqlite_and_wal_bytes':size,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'integrity':ok,'clinical_use_authorized':False,'limitations':['Synthetic engineering matrix only; not hospital security certification, clinical accuracy, load scalability or latency guarantee.','RSA keys/JWTs generated only in memory; none serialized to evidence.','Restart reopens policy persistence; principal handles require authentication after process restart.']}
  (E/'bounded-security-performance.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
 finally:
  try:next(fixture)
  except StopIteration:pass

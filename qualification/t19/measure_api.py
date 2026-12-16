from pathlib import Path
import importlib.util,sys,tempfile,json,time,statistics,resource
from fastapi.testclient import TestClient
C=Path(__file__).resolve().parent.parent;R=C/'clinloopai-phase1b-t19-20261203';E=Path(__file__).resolve().parent;sys.path.insert(0,str(R))
spec=importlib.util.spec_from_file_location('measure_fixture',R/'tests/test_t19_independent.py');t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
with tempfile.TemporaryDirectory(prefix='t19-measure-') as d:
 g=t.env.__wrapped__(Path(d));e=next(g);t.populate(e);t.permit(e,['list','count']);times=[];sizes=[]
 with TestClient(t.app_for(e)) as c:
  headers=t.auth(e)
  for i in range(10):
   start=time.perf_counter();r=c.get(t.endpoint(e),headers=headers);times.append((time.perf_counter()-start)*1000);assert r.status_code==200;sizes.append(len(r.content))
  assert c.get(t.endpoint(e),headers=t.auth(e,'bob')).status_code>=400
 result={'synthetic_only':True,'authorized_summary_calls':10,'denied_wrong_user':1,'latency_ms':{'median':statistics.median(times),'min':min(times),'max':max(times)},'wire_bytes':{'min':min(sizes),'max':max(sizes)},'sqlite_wal_bytes':sum(p.stat().st_size for p in Path(d).glob('policy.db*')),'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'clinical_use_authorized':False,'limitations':['Single patient, bounded copied synthetic store; no load/scalability or hospital SLA qualification','No model inference or remote provider']}
 try:next(g)
 except StopIteration:pass
(E/'bounded-api-performance.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

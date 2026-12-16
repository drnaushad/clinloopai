from pathlib import Path
import importlib.util,tempfile,time,statistics,json
s=importlib.util.spec_from_file_location('completion_perf_test',Path(__file__).with_name('test_frozen_previous.py'));t=importlib.util.module_from_spec(s);s.loader.exec_module(t)
from src.clinloop_engine.instance_migration import migrate_copy
from src.clinloop_engine.instance_store import ResearchInstanceStore
with tempfile.TemporaryDirectory() as path:
 d=Path(path);original=t.h.legacy(d/'old.db');migrate_copy(original,d/'copy.db',t.h.SOURCE);store=ResearchInstanceStore(str(d/'copy.db'),t.h.SOURCE)
 try:
  t.seed(store,t.many(100));result={}
  for name,klass in [('baseline',t.baseline.ResearchWorklist),('candidate',t.ResearchWorklist)]:
   w=klass(store);times=[]
   for repeat in range(7):
    start=time.perf_counter();out=t.pages(w,limit=10);times.append(time.perf_counter()-start)
   result[name]={'samples':times,'median':statistics.median(times)}
   if name=='baseline':expected=out
   else:assert out==expected
  result['speedup']=result['baseline']['median']/result['candidate']['median'];print(json.dumps(result,indent=2))
 finally:store.close()

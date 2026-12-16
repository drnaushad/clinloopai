from pathlib import Path
from tempfile import TemporaryDirectory
import json,sys,time,resource
C=Path(__file__).resolve().parent.parent;E=Path(__file__).resolve().parent;R=C/'clinloopai-phase1b-t17-20261203'
sys.path[:0]=[str(R),str(R/'tests')]
from test_t09_independent import SOURCE,AS_OF,legacy,two_targets
from src.clinloop_engine.instance_migration import migrate_copy
from src.clinloop_engine.instance_store import ResearchInstanceStore
from src.clinloop_engine.source_lifecycle import reconcile_sources,verify_lifecycle_integrity,LifecycleWorklist
rows=[]
for i in range(20):
 for entry in two_targets()['entry']:
  row=entry['resource'];row['id']=('p' if row['resourceType']=='Patient' else 'report')+str(i)
  row['subject']={'reference':'Patient/p'+str(i)}
  rows.append(row)
with TemporaryDirectory(prefix='clinloop-t17-synthetic-') as folder:
 path=Path(folder)/'copy.db';migrate_copy(legacy(Path(folder)/'old.db'),path,SOURCE)
 s=ResearchInstanceStore(str(path),SOURCE);start=time.perf_counter()
 receipt=reconcile_sources(s,rows,expected_heads={'p'+str(i):None for i in range(20)},as_of=AS_OF,complete=True)
 write=(time.perf_counter()-start)*1000;heads={p:s.head(p) for p in receipt['patients']}
 start=time.perf_counter();replayed=reconcile_sources(s,rows,expected_heads=heads,as_of=AS_OF,complete=True);replay=(time.perf_counter()-start)*1000
 start=time.perf_counter();views=[LifecycleWorklist(s).summary(p) for p in heads];read=(time.perf_counter()-start)*1000
 size=sum(p.stat().st_size for p in Path(folder).glob('copy.db*') if p.is_file());s.close();start=time.perf_counter()
 s=ResearchInstanceStore(str(path),SOURCE);ok=verify_lifecycle_integrity(s);recovery=(time.perf_counter()-start)*1000
 assert ok and replayed['replayed'] and all(s.head(p)==h for p,h in heads.items())
 result={'synthetic_only':True,'patients':20,'resources':len(rows),'obligations':sum(v['total'] for v in views),'write_ms':write,'replay_ms':replay,'read20_ms':read,'restart_integrity_ms':recovery,'sqlite_wal_bytes':size,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'replay_idempotent':True,'restart_integrity':ok,'clinical_use_authorized':False,'limitations':['Single bounded local workload; not hospital scalability or clinical validation.','Temporary copied synthetic databases only; no shared database touched.']}
 s.close();(E/'bounded-performance.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

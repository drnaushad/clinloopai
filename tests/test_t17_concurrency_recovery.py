from copy import deepcopy
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from test_t09_independent import legacy,SOURCE,AS_OF,two_targets
from src.clinloop_engine.instance_migration import migrate_copy
from src.clinloop_engine.instance_store import ResearchInstanceStore
from src.clinloop_engine.source_lifecycle import reconcile_sources,verify_lifecycle_integrity,LifecycleWorklist

def test_concurrent_revisions_one_commit_restart_and_audit(tmp_path):
    path=tmp_path/'copy.db';migrate_copy(legacy(tmp_path/'old.db'),path,SOURCE)
    resources=[e['resource'] for e in two_targets()['entry']]
    store=ResearchInstanceStore(str(path),SOURCE)
    reconcile_sources(store,resources,expected_heads={'p':None},as_of=AS_OF,complete=True)
    initial=store.head('p');store.close();barrier=Barrier(2)
    def writer(n):
        local=ResearchInstanceStore(str(path),SOURCE);new=deepcopy(resources)
        new[-1]['meta']['versionId']=str(n+2);new[-1]['conclusion']+=' Synthetic change '+str(n)
        try:
            barrier.wait(timeout=5)
            try:
                reconcile_sources(local,new,expected_heads={'p':initial},as_of=AS_OF+timedelta(days=1),complete=True)
                return 'committed'
            except ValueError:return 'stale'
        finally:local.close()
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(writer,[0,1]))
    assert sorted(results)==['committed','stale']
    restored=ResearchInstanceStore(str(path),SOURCE)
    try:
        assert restored.head('p')!=initial and restored.verify_integrity()
        assert verify_lifecycle_integrity(restored)
        assert all(r['coverage_status']=='unresolved' for r in LifecycleWorklist(restored).summary('p')['items'])
        assert len(restored.history('p'))==2
    finally:restored.close()

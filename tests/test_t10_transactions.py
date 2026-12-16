"""T10 view-wide action races and response failure atomicity."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import importlib.util
from pathlib import Path
import pytest
from src.clinloop_engine.instance_store import ResearchInstanceStore
from src.clinloop_engine.research_worklist import ResearchWorklist,wire
s=importlib.util.spec_from_file_location('t10tx',Path(__file__).with_name('test_t10_independent.py'));h=importlib.util.module_from_spec(s);s.loader.exec_module(h)
copied=h.copied
store=h.store

def test_t10_two_handles_different_tasks_same_view_only_one_action_wins(copied):
    _,db=copied;a=ResearchInstanceStore(db,h.h.SOURCE);b=ResearchInstanceStore(db,h.h.SOURCE)
    try:
        snap=h.seed(a,h.h.two_targets());oids=h.h.ids(snap);clients=[ResearchWorklist(a),ResearchWorklist(b)];view=clients[0].summary('p')['view_id'];barrier=Barrier(2)
        def attempt(i):
            barrier.wait()
            try:clients[i].action('p',oids[i],view_id=view,expected_version=0,state='acknowledged',actor='synthetic',reason='concurrent review');return True
            except ValueError:return False
        with ThreadPoolExecutor(max_workers=2) as pool:assert sum(pool.map(attempt,[0,1]))==1
        assert sorted(a.workflow('p',oid)['version'] for oid in oids)==[0,1]
        assert a.verify_integrity()
    finally:a.close();b.close()

def test_t10_outer_failure_rolls_back_workflow_view_and_audit(store):
    snap=h.seed(store);oid=h.h.ids(snap)[0];w=ResearchWorklist(store);view=w.summary('p')['view_id'];audit=store._db.execute('SELECT count(*) FROM audit_log').fetchone()[0]
    with pytest.raises(RuntimeError):
        with store._legacy.atomic():
            w.action('p',oid,view_id=view,expected_version=0,state='deferred',actor='synthetic',reason='outer transaction');raise RuntimeError('interrupted')
    assert w.summary('p')['view_id']==view and store.workflow('p',oid)['version']==0
    assert store._db.execute('SELECT count(*) FROM audit_log').fetchone()[0]==audit

def test_t10_escaped_wire_bound_refuses_without_truncation():
    with pytest.raises(ValueError):wire({'source':'한'*90000})
    assert len(wire({'source':'한'*80000}))<512000

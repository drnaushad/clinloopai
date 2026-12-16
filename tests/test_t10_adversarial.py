"""Adversarial T10 projection probes; only exclusively copied synthetic DBs."""
from copy import deepcopy
from datetime import timedelta
import base64
import importlib.util
import json
from pathlib import Path

import pytest
from src.clinloop_engine.research_worklist import ResearchWorklist

_spec=importlib.util.spec_from_file_location('t10_adversarial_helpers',Path(__file__).with_name('test_t10_independent.py'))
h=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(h)
copied=h.copied
store=h.store


@pytest.mark.parametrize('warm_cache',[False,True])
def test_evidence_membership_is_checked_against_exact_validated_snapshot(store,warm_cache):
    """An assessment index cannot confer membership absent from original bytes."""
    old=h.seed(store,h.h.two_targets());old_id=old.to_dict()['snapshot_id']
    old_oid=h.h.ids(old)[0]
    data=h.h.two_targets();data['entry'][1]['resource']['meta']['versionId']='2'
    data['entry'][1]['resource']['conclusion']=data['entry'][1]['resource']['conclusion'].replace('12 mm','14 mm')
    new=h.h.snapshot(data,as_of=h.h.AS_OF+timedelta(days=1));new_id=new.to_dict()['snapshot_id']
    store.ingest(new,expected_head=old_id);new_oid=h.h.ids(new)[0]
    assert new_oid not in h.h.ids(old)
    w=ResearchWorklist(store)
    if warm_cache:w.evidence('p',old_oid,snapshot_id=old_id)
    partition=store._partition('p')
    # Simulate corrupted relational membership on an already-open copied DB.
    # Both snapshots, their CAS bytes, and the new obligation are valid unchanged.
    with store._legacy.atomic():
        store._db.execute('INSERT INTO t09_assessments SELECT partition,?,obligation_id,status,payload FROM t09_assessments WHERE partition=? AND snapshot_id=? AND obligation_id=?',(old_id,partition,new_id,new_oid))
    assert store.load('p',old_id)==old.to_dict()
    with pytest.raises(ValueError):
        w.evidence('p',new_oid,snapshot_id=old_id)


@pytest.mark.parametrize('field,value',[('snapshot_id',[]),('snapshot_id',{}),('obligation_id',[]),('obligation_id',{})])
def test_evidence_malformed_json_types_raise_contract_error(store,field,value):
    snap=h.seed(store);kwargs={'obligation_id':h.h.ids(snap)[0],'snapshot_id':snap.to_dict()['snapshot_id']};kwargs[field]=value
    with pytest.raises(ValueError):ResearchWorklist(store).evidence('p',**kwargs)


@pytest.mark.parametrize('field,value',[('state',[]),('state',{}),('obligation_id',[]),('obligation_id',{})])
def test_action_malformed_json_types_raise_contract_error_and_remain_atomic(store,field,value):
    snap=h.seed(store);oid=h.h.ids(snap)[0];w=ResearchWorklist(store)
    before=deepcopy(store.workflow('p',oid));audit=store._db.execute('SELECT count(*) FROM audit_log').fetchone()[0]
    kwargs={'obligation_id':oid,'view_id':w.summary('p')['view_id'],'expected_version':0,'state':'deferred','actor':'synthetic','reason':'probe'};kwargs[field]=value
    try:
        with pytest.raises(ValueError):w.action('p',**kwargs)
    finally:
        assert store.workflow('p',oid)==before
        assert store._db.execute('SELECT count(*) FROM audit_log').fetchone()[0]==audit

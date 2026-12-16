"""Frozen independent T10 synthetic worklist acceptance, before implementation.

Uses unchanged T09 fixtures and real T06 -> T05 -> T07 -> T08 -> T09 packets.
Browser runtime acceptance families are frozen in the companion reference.
"""
from copy import deepcopy
from datetime import timedelta
import base64
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

from src.clinloop_engine.research_worklist import ResearchWorklist

_spec=importlib.util.spec_from_file_location('t10_t09_helpers',Path(__file__).with_name('test_t09_independent.py'))
h=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(h)
# Reuse, do not alter, the prior independently frozen synthetic migration fixtures.
copied=h.copied
store=h.store
REFERENCE=Path(__file__).parent/'fixtures/t10_worklist_reference.json'
FROZEN_SHA='38b9b582d98620136a828c93370ef7a4a13d9cbc15d7d7cd6999ade69727ab34'
MAX_WIRE=512000


def bounded(value):
    # Default JSON escaping is deliberately included in the wire budget.
    assert len(json.dumps(value).encode('utf8'))<=MAX_WIRE
    assert isinstance(value,dict)
    return value


def worklist(store):return ResearchWorklist(store)


def seed(store,data=None):
    snap=h.snapshot(data);store.ingest(snap,expected_head=None);return snap


def all_items(w,patient='p',limit=1):
    page=bounded(w.summary(patient,limit=limit));first=page;items=[];cursors=set()
    while True:
        assert page['view_id']==first['view_id']
        assert page['patient_identity']==first['patient_identity']
        assert page['source_namespace']==h.SOURCE.key
        assert page['clinical_use_authorized'] is False
        items.extend(page['items']);cursor=page['next_cursor']
        if cursor is None:break
        assert cursor not in cursors;cursors.add(cursor)
        page=bounded(w.summary(patient,cursor=cursor,limit=limit))
    assert len(items)==first['total']==len({r['obligation_id'] for r in items})
    return first,items


def decode_evidence(w,snap,oid,limit=48000):
    expected=snap.dumps().encode('utf8');parts=[];offset=0
    while True:
        out=bounded(w.evidence('p',oid,snapshot_id=snap.to_dict()['snapshot_id'],offset=offset,limit=limit))
        assert out['encoding']=='base64'
        assert out['total_bytes']==len(expected)
        assert out['content_sha256']==hashlib.sha256(expected).hexdigest()
        piece=base64.b64decode(out['data'],validate=True);assert len(piece)<=limit
        assert piece==expected[offset:offset+limit];parts.append(piece)
        if out['next_offset'] is None:break
        assert out['next_offset']==offset+len(piece)>offset;offset=out['next_offset']
    assert b''.join(parts)==expected
    return expected


def test_t10_reference_is_frozen():
    assert hashlib.sha256(REFERENCE.read_bytes()).hexdigest()==FROZEN_SHA
    d=json.loads(REFERENCE.read_text());assert len(d['cases'])==23
    assert d['synthetic_only'] and not d['clinical_use_authorized']


def test_t10_same_rule_exact_instance_summary_and_bounded_pagination(store):
    snap=seed(store,h.two_targets());w=worklist(store);page,items=all_items(w)
    assert isinstance(page['schema'],str) and page['schema']
    expected={r['obligation_id']:r for r in snap.to_dict()['detector']['rows']}
    assert len(items)==2
    for item in items:
        row=expected[item['obligation_id']]
        assert item['rule_id']==row['rule_id']=='R018'
        assert item['target_mention_ids']==row['required_mentions']
        for key in ('required_milestone','deadline','quality_state'):assert item[key]==row[key]
        assert item['coverage_status']==row['status']
        assert item['workflow']==store.workflow('p',item['obligation_id'])
        assert item['latest_snapshot_id']==snap.to_dict()['snapshot_id']
        assert item['history_count']==1 and item['historical_only'] is False
        assert not {'assessment','graph','source_text','original_text'}&item.keys()


@pytest.mark.parametrize('variant',['one_procedure_both','only_a','generic_biopsy','cancelled','amended_conflict','unknown_group','korean'])
def test_t10_coverage_and_original_evidence_are_exact_observations(store,variant):
    snap=seed(store,h.packet(variant));w=worklist(store);_,items=all_items(w)
    row=snap.to_dict()['detector']['rows'][0]
    assert items[0]['coverage_status']==row['status']
    assert items[0]['quality_state']==row['quality_state']
    decode_evidence(w,snap,row['obligation_id'])


def test_t10_report_revisions_keep_all_old_instances_and_independent_workflows(store):
    data=h.two_targets();old=seed(store,data);old_ids=h.ids(old)
    store.set_workflow('p',old_ids[0],'deferred',expected_version=0,actor='synthetic',reason='original target')
    data['entry'][1]['resource']['meta']['versionId']='2'
    data['entry'][1]['resource']['conclusion']=data['entry'][1]['resource']['conclusion'].replace('12 mm','14 mm')
    new=h.snapshot(data,as_of=h.AS_OF+timedelta(days=1));store.ingest(new,expected_head=old.to_dict()['snapshot_id'])
    w=worklist(store);_,items=all_items(w);byid={x['obligation_id']:x for x in items}
    assert set(byid)==set(old_ids+h.ids(new)) and len(items)==4
    for oid in old_ids:
        item=byid[oid];assert item['historical_only'] is True
        assert item['historical_context']
        assert item['latest_snapshot_id']==old.to_dict()['snapshot_id']
        assert item['workflow']==store.workflow('p',oid)
        decode_evidence(w,old,oid)
    assert byid[old_ids[0]]['workflow']['state']=='deferred'
    assert all(byid[oid]['workflow']['state']=='new' for oid in h.ids(new))


def test_t10_c09_assessment_history_is_paginated_exact_and_snapshot_pinned(store):
    old=seed(store);oid=h.ids(old)[0]
    new=h.snapshot(h.revised_packet('cancelled'),as_of=h.AS_OF+timedelta(days=1))
    store.ingest(new,expected_head=old.to_dict()['snapshot_id']);w=worklist(store)
    view=w.summary('p')['view_id'];page=bounded(w.history('p',oid,view_id=view,limit=1));history=[]
    while True:
        assert page['view_id']==view and page['clinical_use_authorized'] is False
        history+=page['items']
        if page['next_cursor'] is None:break
        page=bounded(w.history('p',oid,view_id=view,cursor=page['next_cursor'],limit=1))
    assert len(history)==page['total']==2
    expected={s.to_dict()['snapshot_id']:s.to_dict() for s in (old,new)}
    for item in history:
        data=expected[item['snapshot_id']];row=data['detector']['rows'][0]
        assert item['coverage_status']==row['status']
        assert item['as_of']==data['as_of'] and item['report_revision']==row['report_revision']
    assert {x['coverage_status'] for x in history}=={'supported','rejected'}
    decode_evidence(w,old,oid);decode_evidence(w,new,oid)


def test_t10_actions_require_full_patient_view_and_instance_cas(store):
    snap=seed(store,h.two_targets());a,b=h.ids(snap);w=worklist(store);view=w.summary('p')['view_id']
    out=bounded(w.action('p',a,view_id=view,expected_version=0,state='acknowledged',actor='synthetic',reason='review'))
    assert out['clinical_use_authorized'] is False
    assert store.workflow('p',a)['state']=='acknowledged' and store.workflow('p',b)['state']=='new'
    # B itself is version0, but the whole view changed due to A.
    with pytest.raises(ValueError):w.action('p',b,view_id=view,expected_version=0,state='deferred',actor='synthetic',reason='stale sibling')
    fresh=w.summary('p')['view_id'];assert fresh!=view
    with pytest.raises(ValueError):w.action('p',a,view_id=fresh,expected_version=0,state='deferred',actor='synthetic',reason='stale version')
    assert store.workflow('p',b)['version']==0


@pytest.mark.parametrize('state',['closed','resolved','completed','closed_by_clinician','resolved_by_engine'])
def test_t10_clinical_completion_never_authorized(store,state):
    snap=seed(store);oid=h.ids(snap)[0];w=worklist(store);before=deepcopy(store.workflow('p',oid))
    with pytest.raises(ValueError):w.action('p',oid,view_id=w.summary('p')['view_id'],expected_version=0,state=state,actor='synthetic',reason='forbidden')
    assert store.workflow('p',oid)==before


def test_t10_cursor_tampering_and_changed_workflow_refused(store):
    seed(store,h.two_targets());w=worklist(store);page=w.summary('p',limit=1);cursor=page['next_cursor'];assert cursor
    with pytest.raises(ValueError):w.summary('p',cursor=cursor+'tamper',limit=1)
    oid=page['items'][0]['obligation_id'];store.set_workflow('p',oid,'deferred',expected_version=0,actor='synthetic',reason='external write')
    with pytest.raises(ValueError):w.summary('p',cursor=cursor,limit=1)
    with pytest.raises(ValueError):w.history('p',oid,view_id=page['view_id'])


def test_t10_changed_head_invalidates_view_even_unchanged_workflow(store):
    old=seed(store);oid=h.ids(old)[0];w=worklist(store);view=w.summary('p')['view_id']
    new=h.snapshot(h.revised_packet('cancelled'),as_of=h.AS_OF+timedelta(days=1));store.ingest(new,expected_head=old.to_dict()['snapshot_id'])
    with pytest.raises(ValueError):w.action('p',oid,view_id=view,expected_version=0,state='deferred',actor='synthetic',reason='old head')


def test_t10_wrong_patient_and_snapshot_membership_fail_closed(store):
    old=seed(store,h.two_targets());oid=h.ids(old)[0];w=worklist(store);page=w.summary('p',limit=1)
    data=h.two_targets();data['entry'][0]['resource']['id']='q'
    data['entry'][0]['resource']['subject']['reference']='Patient/q'
    data['entry'][1]['resource']['id']='q-report';data['entry'][1]['resource']['subject']['reference']='Patient/q'
    q=h.snapshot(data,patient='q');store.ingest(q,expected_head=None)
    with pytest.raises(ValueError):w.summary('q',cursor=page['next_cursor'],limit=1)
    with pytest.raises(ValueError):w.evidence('q',oid,snapshot_id=old.to_dict()['snapshot_id'])
    with pytest.raises(ValueError):w.evidence('p',oid,snapshot_id=q.to_dict()['snapshot_id'])
    with pytest.raises(ValueError):w.evidence('p','unknown-obligation',snapshot_id=old.to_dict()['snapshot_id'])
    with pytest.raises(ValueError):w.action('q',oid,view_id=page['view_id'],expected_version=0,state='deferred',actor='synthetic',reason='wrong patient')


@pytest.mark.parametrize('limit',[True,0,-1,101,1.5,'1'])
def test_t10_summary_limits_strict(store,limit):
    seed(store)
    with pytest.raises(ValueError):worklist(store).summary('p',limit=limit)


@pytest.mark.parametrize('offset,limit',[(True,1),(-1,1),(1.5,1),('0',1),(0,True),(0,0),(0,-1),(0,48001),(0,1.5)])
def test_t10_evidence_bounds_strict(store,offset,limit):
    snap=seed(store)
    with pytest.raises(ValueError):worklist(store).evidence('p',h.ids(snap)[0],snapshot_id=snap.to_dict()['snapshot_id'],offset=offset,limit=limit)


def test_t10_large_unicode_snapshot_chunk_round_trip_and_no_summary_text(store):
    data=h.two_targets();marker='원본 Ω synthetic source only '
    data['entry'][0]['resource']['extension']=[{'url':'urn:synthetic:verbatim','valueString':marker*10000}]
    snap=seed(store,data);assert len(snap.dumps().encode('utf8'))>MAX_WIRE
    w=worklist(store);page,items=all_items(w);assert marker not in json.dumps(page,ensure_ascii=False)
    decode_evidence(w,snap,items[0]['obligation_id'])


def test_t10_reads_do_not_recompute_or_write_and_returned_values_are_isolated(store,monkeypatch):
    snap=seed(store);oid=h.ids(snap)[0];before=store._db.total_changes;w=worklist(store)
    def forbidden(*args,**kwargs):raise AssertionError('worklist recomputed clinical evidence')
    import src.clinloop_engine.research_pipeline as pipeline
    monkeypatch.setattr(pipeline,'analyse_snapshot',forbidden)
    page=w.summary('p');page['items'][0]['workflow']['state']='closed'
    w.history('p',oid,view_id=w.summary('p')['view_id']);decode_evidence(w,snap,oid)
    assert store._db.total_changes==before
    assert store.workflow('p',oid)['state']=='new'
    assert store.load('p')==snap.to_dict()

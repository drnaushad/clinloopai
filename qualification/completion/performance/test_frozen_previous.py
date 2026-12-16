"""Independent Dec5 preimplementation acceptance; synthetic source only.
Oracle is exact baseline projection, plus independent cardinality/identity/race checks.
Only projection decode work is bounded: lifecycle/full integrity validation must remain.
"""
import base64
import importlib.util
import json
import os
from pathlib import Path
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import pytest

R=Path(os.environ.get('CONTINUOUS_REPO',Path(__file__).resolve().parents[3]))
def module(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
h=module('continuous_t09',R/'tests/test_t09_independent.py')
baseline=module('src.clinloop_engine.continuous_baseline_worklist',Path(__file__).with_name('baseline_research_worklist.py'))
from src.clinloop_engine.research_worklist import ResearchWorklist,wire
from src.clinloop_engine.source_lifecycle import LifecycleWorklist,reconcile_sources
from src.clinloop_engine.instance_store import ResearchInstanceStore
store=h.store
copied=h.copied

def seed(s,data=None,day=0):
 snap=h.snapshot(data,as_of=h.AS_OF+timedelta(days=day));s.ingest(snap,expected_head=s.head('p'));return snap

def pages(w,method='summary',**kwargs):
 out=[];cursor=None
 while True:
  page=getattr(w,method)('p',cursor=cursor,**kwargs);out.append(page);cursor=page['next_cursor']
  if cursor is None:return out

def many(n=100):
 data=h.two_targets();patient=data['entry'][0];report=data['entry'][1]
 from copy import deepcopy
 reports=[]
 for i in range(n):
  r=deepcopy(report);r['resource']['id']='synthetic-report-'+str(i)
  r['resource']['conclusion']='Left breast mass A 12 mm. Biopsy of mass A is recommended.'
  reports.append(r)
 return {**data,'entry':[patient]+reports}

def test_projection_full_envelopes_cursors_history_and_no_alias(store):
 a=seed(store,h.two_targets());seed(store,h.two_targets(),1)
 actual=ResearchWorklist(store);oracle=baseline.ResearchWorklist(store)
 for limit in (1,2,100):assert pages(actual,limit=limit)==pages(oracle,limit=limit)
 first=actual.summary('p');oid=first['items'][0]['obligation_id']
 for limit in (1,2,100):
  args={'obligation_id':oid,'view_id':first['view_id'],'limit':limit}
  assert pages(actual,'history',**args)==pages(oracle,'history',**args)
 first['items'][0]['workflow']['state']='closed';first['items'][0]['target_mention_ids'].append('forged')
 assert actual.summary('p')==oracle.summary('p')
 assert len(a.to_dict()['detector']['rows'])==2

def test_summary_decodes_only_selected_assessments(store,monkeypatch):
 seed(store,many(20));w=ResearchWorklist(store);original=store._get;called=[]
 def counted(*a,**k):called.append(a[1]);return original(*a,**k)
 monkeypatch.setattr(store,'_get',counted)
 page=w.summary('p',limit=3)
 assert page['total']==20 and len(page['items'])==3
 assert len(called)<=3,'projection decoded unselected assessment payloads'

def test_history_decodes_only_selected_assessments(store,monkeypatch):
 for day in range(6):seed(store,day=day)
 w=ResearchWorklist(store);page=w.summary('p');oid=page['items'][0]['obligation_id'];original=store._get;called=[]
 def counted(*a,**k):called.append(a[1]);return original(*a,**k)
 monkeypatch.setattr(store,'_get',counted)
 out=w.history('p',oid,view_id=page['view_id'],limit=2)
 assert out['total']==6 and len(out['items'])==2
 assert len(called)<=2,'history decoded unselected assessment payloads'

def test_cursor_binding_stale_tampered_wrong_kind_and_limit(store):
 seed(store,h.two_targets());w=ResearchWorklist(store);p=w.summary('p',limit=1);oid=p['items'][0]['obligation_id'];cursor=p['next_cursor']
 for kwargs in ({'cursor':cursor,'limit':2},{'cursor':cursor+'x','limit':1}):
  with pytest.raises(ValueError):w.summary('p',**kwargs)
 with pytest.raises(ValueError):w.history('p',oid,view_id=p['view_id'],cursor=cursor,limit=1)
 store.set_workflow('p',oid,'deferred',expected_version=0,actor='synthetic',reason='stale page')
 with pytest.raises(ValueError):w.summary('p',cursor=cursor,limit=1)
 fresh=w.summary('p',limit=1);seed(store,h.two_targets(),1)
 with pytest.raises(ValueError):w.summary('p',cursor=fresh['next_cursor'],limit=1)

def test_historic_multiplicity_and_reopening_survive_paging(store):
 resources=[e['resource'] for e in h.packet()['entry']]
 reconcile_sources(store,resources,expected_heads={'p':None},as_of=h.AS_OF,complete=True)
 prior=LifecycleWorklist(store).summary('p',limit=100)
 assert any(i['coverage_status']=='supported' for i in prior['items'])
 remaining=[r for r in resources if r['resourceType']=='Patient']
 reconcile_sources(store,remaining,expected_heads={'p':store.head('p')},as_of=h.AS_OF+timedelta(days=1),complete=True)
 w=LifecycleWorklist(store);items=[i for p in pages(w,limit=1) for i in p['items']]
 assert len(items)==len(prior['items']) and {i['obligation_id'] for i in items}=={i['obligation_id'] for i in prior['items']}
 for i in items:
  assert i['historical_only'] and i['coverage_status']=='unresolved' and not i['covered_mentions']
  assert i['missing_mentions']==i['target_mention_ids'] and i['requires_reassessment'] and not i['support_current']
  assert i['reopened_for_review'] is True

def test_warmed_lifecycle_refuses_tampered_objects(store):
 resources=[e['resource'] for e in h.packet()['entry']]
 reconcile_sources(store,resources,expected_heads={'p':None},as_of=h.AS_OF,complete=True)
 w=LifecycleWorklist(store);p=w.summary('p');oid=p['items'][0]['obligation_id']
 w.evidence('p',oid,snapshot_id=p['head_snapshot_id'])
 store._db.execute("UPDATE t17_objects SET payload='{}' WHERE digest=(SELECT digest FROM t17_objects LIMIT 1)")
 with pytest.raises(ValueError):w.summary('p')

def test_selected_payload_hash_and_warmed_evidence_membership_checked(store):
 seed(store,h.two_targets());w=ResearchWorklist(store);p=w.summary('p');oid=p['items'][0]['obligation_id']
 w.evidence('p',oid,snapshot_id=p['head_snapshot_id'])
 with pytest.raises(ValueError):w.evidence('other',oid,snapshot_id=p['head_snapshot_id'])
 store._db.execute('DELETE FROM t09_assessments WHERE obligation_id=?',(oid,))
 with pytest.raises(ValueError):w.evidence('p',oid,snapshot_id=p['head_snapshot_id'])
 key=store._db.execute('SELECT payload FROM t09_assessments LIMIT 1').fetchone()[0]
 store._db.execute("UPDATE t09_objects SET payload='{}' WHERE digest=?",(key,))
 with pytest.raises(ValueError):w.summary('p')

def test_two_handles_stale_view_allows_single_workflow_winner(copied):
 path=str(copied[1]);a=ResearchInstanceStore(path,h.SOURCE);b=ResearchInstanceStore(path,h.SOURCE)
 try:
  seed(a,h.two_targets());clients=[ResearchWorklist(a),ResearchWorklist(b)];p=clients[0].summary('p');barrier=Barrier(2)
  def act(i):
   barrier.wait()
   try:clients[i].action('p',p['items'][i]['obligation_id'],view_id=p['view_id'],expected_version=0,state='deferred',actor='synthetic',reason='race');return 1
   except ValueError:return 0
  with ThreadPoolExecutor(max_workers=2) as pool:assert sum(pool.map(act,range(2)))==1
  assert a.verify_integrity()
 finally:a.close();b.close()

def test_wire_exact_512000_byte_boundary():
 assert len(wire({'x':'a'*511991}))==512000
 with pytest.raises(ValueError):wire({'x':'a'*511992})
 with pytest.raises(ValueError):wire({'x':'한'*90000})

@pytest.mark.parametrize('method',['summary','history'])
def test_offpage_corruption_remains_fail_closed(store,method):
 if method=='summary':
  seed(store,h.two_targets());w=ResearchWorklist(store);p=w.summary('p',limit=1)
  off=store._db.execute('SELECT payload FROM t09_assessments WHERE obligation_id<>?',(p['items'][0]['obligation_id'],)).fetchone()[0]
  call=lambda:w.summary('p',limit=1)
 else:
  seed(store);seed(store,day=1);w=ResearchWorklist(store);p=w.summary('p');oid=p['items'][0]['obligation_id']
  off=store._db.execute('SELECT a.payload FROM t09_assessments a JOIN t09_snapshots s USING(partition,snapshot_id) WHERE a.obligation_id=? ORDER BY s.seq DESC',(oid,)).fetchone()[0]
  call=lambda:w.history('p',oid,view_id=p['view_id'],limit=1)
 store._db.execute("UPDATE t09_objects SET payload='{}' WHERE digest=?",(off,))
 with pytest.raises(ValueError):call()

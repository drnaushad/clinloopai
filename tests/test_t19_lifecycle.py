"""Synthetic end-to-end lifecycle, pagination, restart and concurrent actions."""
from concurrent.futures import ThreadPoolExecutor
import importlib.util
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
_spec=importlib.util.spec_from_file_location('t19_lifecycle_independent',Path(__file__).with_name('test_t19_independent.py'));t=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(t)
env=t.env

def test_page_and_exact_evidence_and_revocation(env):
 e=env;t.populate(e);t.permit(e,['list','count','evidence'])
 with TestClient(t.app_for(e)) as c:
  params={'limit':1};items=[]
  while True:
   r=c.get(t.endpoint(e),params=params,headers=t.auth(e));assert r.status_code==200
   page=r.json();items+=page['items']
   if not page['next_cursor']:break
   params['cursor']=page['next_cursor']
  assert len(items)==page['total'] and len({r['obligation_id'] for r in items})==len(items)
  row=items[0];raw=bytearray();offset=0
  import base64,hashlib
  while True:
   r=c.get(t.endpoint(e,'evidence'),params={'obligation_id':row['obligation_id'],'snapshot_id':page['head_snapshot_id'],'offset':offset,'limit':1000},headers=t.auth(e));assert r.status_code==200
   evidence=r.json();raw.extend(base64.b64decode(evidence['data']));offset=evidence['next_offset']
   if offset is None:break
  assert len(raw)==evidence['total_bytes'] and hashlib.sha256(raw).hexdigest()==evidence['content_sha256']
  t.t18.apply(e,{'op':'revoke','kind':'grant','id':'allow'})
  t.assert_denied(c.get(t.endpoint(e,'evidence'),params={'obligation_id':row['obligation_id'],'snapshot_id':page['head_snapshot_id']},headers=t.auth(e)))

def test_policy_change_between_preaudit_and_callback(env,monkeypatch):
 e=env;t.populate(e);t.permit(e,['list','count']);from src.clinloop_engine.authorized_api import AuthorizationBoundary
 original=AuthorizationBoundary.run;called=[]
 def changed(self,*a,**k):
  t.t18.apply(e,{'op':'revoke','kind':'grant','id':'allow'});return original(self,*a,**k)
 def trap(*a,**k):called.append(True);raise AssertionError()
 monkeypatch.setattr(AuthorizationBoundary,'run',changed);monkeypatch.setattr(t.ResearchWorklist,'summary',trap)
 with TestClient(t.app_for(e)) as c:t.assert_denied(c.get(t.endpoint(e),headers=t.auth(e)))
 assert not called

def test_concurrent_workflow_one_version_wins(env):
 e=env;t.populate(e);t.permit(e,['list','count','workflow'])
 with TestClient(t.app_for(e)) as c:
  p=c.get(t.endpoint(e),headers=t.auth(e)).json();r=p['items'][0]
  body={'obligation_id':r['obligation_id'],'view_id':p['view_id'],'expected_version':r['workflow']['version'],'state':'acknowledged','reason':'synthetic review'}
  headers=t.auth(e)
  with ThreadPoolExecutor(max_workers=2) as pool:
   results=list(pool.map(lambda _:c.post(t.endpoint(e,'workflow'),json=body,headers=headers).status_code,range(2)))
  assert results.count(200)==1 and sum(x>=400 for x in results)==1
  assert e['research'].workflow('p',r['obligation_id'])['version']==r['workflow']['version']+1

def test_reopen_policy_and_no_response_cache(env):
 e=env;t.populate(e);t.permit(e,['list','count']);headers=t.auth(e)
 with TestClient(t.app_for(e)) as c:assert c.get(t.endpoint(e),headers=headers).status_code==200
 from src.clinloop_engine.instance_store import ResearchInstanceStore
 from src.clinloop_engine.authorization import PolicyStore
 from src.clinloop_engine.authorized_api import create_app
 store=ResearchInstanceStore(str(e['path']),e['research'].source)
 try:
  policy=PolicyStore(store,e['config'],clock=e['clock'])
  with TestClient(create_app(policy,e['verifier'])) as c:
   assert c.get(t.endpoint(e),headers={**headers,'If-None-Match':'anything'}).status_code==200
   t.t18.apply(e,{'op':'revoke_session','subject':e['subjects']['alice'].id,'session':'session-alice'})
   t.assert_denied(c.get(t.endpoint(e),headers=headers))
 finally:store.close()

def test_failed_callback_retains_failure_outcome(env,monkeypatch):
 e=env;t.populate(e);t.permit(e,['list','count'])
 def fail(*a,**k):raise ValueError('PRIVATE-REPORT')
 monkeypatch.setattr(t.ResearchWorklist,'summary',fail)
 with TestClient(t.app_for(e)) as c:t.assert_denied(c.get(t.endpoint(e),headers=t.auth(e)))
 assert e['research']._db.execute("SELECT count(*) FROM audit_log WHERE action='t18:operation_failed'").fetchone()[0]>=1

def test_no_secret_errors_or_request_body_logging(env,monkeypatch,caplog):
 e=env;t.populate(e);t.permit(e,['list','count'])
 def fail(*a,**k):raise ValueError('PRIVATE-REPORT-SENTINEL')
 monkeypatch.setattr(t.ResearchWorklist,'summary',fail)
 with TestClient(t.app_for(e),raise_server_exceptions=False) as c:
  r=c.get(t.endpoint(e),headers=t.auth(e));t.assert_denied(r);assert 'SENTINEL' not in r.text
 assert 'PRIVATE-REPORT-SENTINEL' not in caplog.text

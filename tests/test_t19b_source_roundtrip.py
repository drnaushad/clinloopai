"""Actual source grammars and restart round trips, no parser/model mocks."""
import base64,hashlib,importlib.util
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
s=importlib.util.spec_from_file_location('t19b_source_fixture',Path(__file__).with_name('test_t19b_independent.py'));t=importlib.util.module_from_spec(s);s.loader.exec_module(t)
env=t.env

@pytest.mark.parametrize('filename,raw',[('source.html','<p>합성 Ω breast mass &amp; biopsy recommended.</p>'.encode()),('source.rtf',br'{\rtf1\ansi Left breast mass. Biopsy recommended.}')])
def test_actual_bounded_grammar_preserves_original(env,filename,raw):
 e=env;t.permit(e,['ingest']);t.permit(e,['model','evidence'],who='alice',role='clinician',id='reader')
 with TestClient(t.app_for(e)) as c:
  r=c.post(t.endpoint(e,'document-upload'),json={'filename':filename,'content_base64':base64.b64encode(raw).decode()},headers=t.auth(e));assert r.status_code==200,r.text
  doc=r.json()['document_id'];digest=hashlib.sha256(raw).hexdigest()
  r=c.get(t.endpoint(e,'document-evidence'),params={'document_id':doc,'blob_sha256':digest},headers=t.auth(e,'alice'));assert r.status_code==200 and base64.b64decode(r.json()['data'])==raw
  r=c.get(t.endpoint(e,'model-context'),params={'document_id':doc},headers=t.auth(e,'alice'));assert r.status_code==200,r.text
  assert r.json()['inference_executed'] is False and r.json()['original_sha256']==digest

def test_source_and_queue_restart_recovery(env):
 e=env;t.permit(e,['ingest']);t.permit(e,['evidence'],who='alice',role='viewer',id='reader')
 with TestClient(t.app_for(e)) as c:
  doc=t.upload(c,e)
  r=c.post(t.endpoint(e,'job-enqueue'),json={'kind':'document','payload':t.upload_body('Restart synthetic Ω')},headers=t.auth(e));assert r.status_code==200;job=r.json()
 from src.clinloop_engine.instance_store import ResearchInstanceStore
 from src.clinloop_engine.authorization import PolicyStore
 from src.clinloop_engine.authorized_api import create_app
 store=ResearchInstanceStore(str(e['path']),e['research'].source)
 try:
  policy=PolicyStore(store,e['config'],clock=e['clock'])
  with TestClient(create_app(policy,e['verifier'])) as c:
   r=c.get(t.endpoint(e,'document-evidence'),params={'document_id':doc},headers=t.auth(e,'alice'));assert r.status_code==200
   r=c.post(t.endpoint(e,'job-run'),json={'job_id':job['job_id'],'expected_version':job['version']},headers=t.auth(e));assert r.status_code==200 and r.json()['state']=='completed'
 finally:store.close()

"""Failed local work is explicit, never falsely left processing/completed."""
import importlib.util
from pathlib import Path
from fastapi.testclient import TestClient
s=importlib.util.spec_from_file_location('job_fail_fixture',Path(__file__).with_name('test_t19b_independent.py'));t=importlib.util.module_from_spec(s);s.loader.exec_module(t)
env=t.env

def test_failed_queued_document_has_terminal_generic_outcome(env):
 e=env;t.permit(e,['ingest'])
 with TestClient(t.app_for(e)) as c:
  body={'kind':'document','payload':t.upload_body(filename='unsupported.pdf')}
  job=c.post(t.endpoint(e,'job-enqueue'),json=body,headers=t.auth(e)).json()
  r=c.post(t.endpoint(e,'job-run'),json={'job_id':job['job_id'],'expected_version':0},headers=t.auth(e))
  assert r.status_code==200,r.text
  assert r.json()['state']=='failed' and r.json()['result']=={'error':'processing_unavailable'}
  assert e['research']._db.execute("SELECT count(*) FROM t19b_journal WHERE kind='document'").fetchone()[0]==0

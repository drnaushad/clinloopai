"""Real supported entrypoint must not compose/import legacy patient runtime."""
import subprocess,sys,json
from pathlib import Path

def test_minimal_serving_import_no_legacy_jobs_or_credentials():
 script="""import sys,json
from src.clinloop_engine.api import app
print(json.dumps({n:n in sys.modules for n in ['src.clinloop_engine.clinical_api','src.clinloop_engine.fhir_sync','src.clinloop_engine.auth']}))
assert not hasattr(__import__('src.clinloop_engine.api',fromlist=['x']),'_legacy_regression_spec')
"""
 r=subprocess.run([sys.executable,'-B','-c',script],cwd=Path(__file__).resolve().parents[1],capture_output=True,text=True,timeout=45)
 assert r.returncode==0,r.stdout+r.stderr
 assert not any(json.loads(r.stdout.splitlines()[-1]).values())

def test_cross_origin_preflight_and_response_do_not_grant_browser_access():
 from fastapi.testclient import TestClient
 from src.clinloop_engine.authorized_api import create_app
 c=TestClient(create_app());origin={'Origin':'https://untrusted.synthetic.invalid'}
 r=c.get('/health',headers=origin)
 assert r.status_code==200 and 'access-control-allow-origin' not in r.headers
 r=c.options('/api/v2/sources/'+'a'*64+'/patients/p/summary',headers={**origin,'Access-Control-Request-Method':'GET','Access-Control-Request-Headers':'authorization'})
 assert r.status_code>=400 and 'access-control-allow-origin' not in r.headers

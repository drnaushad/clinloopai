"""All baseline route patterns default-deny at the supported serving boundary."""
import ast,json,re
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from src.clinloop_engine.authorized_api import create_app
ROOT=Path(__file__).resolve().parents[1]

def routes():
    rows=[]
    for p in [*(ROOT/'src').rglob('*.py'),ROOT/'tests/legacy_api_handlers.py']:
        if p.name=='authorized_api.py':continue
        for n in ast.walk(ast.parse(p.read_text())):
            if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)):
                for d in n.decorator_list:
                    if isinstance(d,ast.Call) and isinstance(d.func,ast.Attribute) and d.func.attr in {'get','post','put','patch','delete'} and d.args:
                        x=d.args[0]
                        path=x.value if isinstance(x,ast.Constant) else ''.join(v.value if isinstance(v,ast.Constant) else 'sample' for v in x.values) if isinstance(x,ast.JoinedStr) else '/unresolved'
                        path=re.sub(r'\{[^}]+\}','sample',path)
                        if p.name in {'clinical_api.py','imaging_api.py','patient_graph.py'}:path='/api/v1'+path
                        elif p.name=='pilot.py':path='/api/v1/pilot'+path
                        rows.append((d.func.attr.upper(),path,'src/clinloop_engine/api.py' if p.name=='legacy_api_handlers.py' else str(p.relative_to(ROOT)),n.lineno))
    return rows

@pytest.mark.parametrize('method,path,file,line',routes())
def test_every_legacy_path_denied(method,path,file,line):
    # /health is fixed text in both old public gateway and secured boundary.
    if path in {'/health','/research/'} and method=='GET':
        r=TestClient(create_app()).get(path);assert r.status_code==200
        assert 'SECRET' not in r.text;return
    r=TestClient(create_app()).request(method,path,json={'patient_id':'SECRET','role':'admin'})
    assert r.status_code in {403,503},(file,line,r.text)
    assert 'SECRET' not in r.text
    assert r.headers['cache-control']=='no-store'

def test_default_serving_entrypoint_is_closed():
    from src.clinloop_engine.api import app
    c=TestClient(app)
    for path in ['/api/v1/worklist','/data/cases.json','/api/v1/fhir/ingest','/docs','/openapi.json','/config.js']:
        r=c.get(path);assert r.status_code in {403,503}
    assert c.get('/health').json()['clinical_use_authorized'] is False

def test_no_background_jobs_or_static_mounts():
    from starlette.routing import Mount
    app=create_app()
    assert not any(isinstance(r,Mount) for r in app.routes)
    assert not app.router.on_startup
    with TestClient(app) as c:assert c.get('/health').status_code==200

"""Synthetic HTTP boundary acceptance written before preview implementation."""
import json
import pytest
from fastapi.testclient import TestClient
from src.clinloop_engine.research_preview import create_preview

@pytest.fixture
def preview(tmp_path):
    app=create_preview(tmp_path/'exclusive-preview')
    with TestClient(app,base_url='http://127.0.0.1') as client:yield app,client

def test_t10_preview_seed_only_routes_headers_and_access_audit(preview):
    app,c=preview
    roster=c.get('/research/v1/patients');assert roster.status_code==200
    assert roster.json()['clinical_use_authorized'] is False
    p=roster.json()['items'][0]['patient_id']
    before=app.state.store._db.execute('SELECT count(*) FROM access_log').fetchone()[0]
    page=c.get('/research/v1/worklist',params={'patient_id':p}).json()
    assert page['items'] and page['clinical_use_authorized'] is False
    after=app.state.store._db.execute('SELECT count(*) FROM access_log').fetchone()[0];assert after==before+1
    assert app.state.store._legacy.verify_access_chain()
    for url in ['/research/','/research/worklist.js','/research/v1/patients']:
        r=c.get(url);assert r.headers['cache-control']=='no-store'
        assert 'default-src' in r.headers['content-security-policy']
        assert r.headers['x-content-type-options']=='nosniff'
    for url in ['/api/patients','/clinical/worklist','/docs','/openapi.json','/research/../AGENTS.md']:
        assert c.get(url).status_code==404
    assert c.get('/research/v1/worklist',params={'patient_id':'not-in-seed'}).status_code==400

def test_t10_preview_workflow_origin_cas_and_refresh(preview):
    app,c=preview;p=c.get('/research/v1/patients').json()['items'][0]['patient_id'];page=c.get('/research/v1/worklist',params={'patient_id':p}).json();row=page['items'][0]
    body={'patient_id':p,'obligation_id':row['obligation_id'],'view_id':page['view_id'],'expected_version':row['workflow']['version'],'state':'acknowledged','actor':'synthetic-reviewer','reason':'synthetic review'}
    assert c.post('/research/v1/workflow',json=body,headers={'Origin':'https://untrusted.example'}).status_code==403
    assert c.post('/research/v1/workflow',json=body).status_code==403
    first=c.post('/research/v1/workflow',json=body,headers={'Origin':'http://127.0.0.1'});assert first.status_code==200
    assert first.json()['workflow']['version']==body['expected_version']+1
    assert c.post('/research/v1/workflow',json=body,headers={'Origin':'http://127.0.0.1'}).status_code==409
    assert app.state.store.verify_integrity()

def test_t10_preview_rejects_large_duplicate_nonfinite_and_unknown_action_fields(preview):
    _,c=preview
    headers={'Origin':'http://127.0.0.1','Content-Type':'application/json'}
    for text in ['{"patient_id":"a","patient_id":"b"}','{"expected_version":NaN}','{}']:
        assert c.post('/research/v1/workflow',content=text,headers=headers).status_code==400
    assert c.post('/research/v1/workflow',content=' '*512001,headers=headers).status_code==413
    assert c.get('/research/v1/worklist?patient_id=x&limit=1&limit=2').status_code==400

def test_t10_preview_does_not_overwrite_output(tmp_path):
    d=tmp_path/'existing';d.mkdir();(d/'sentinel').write_text('keep')
    with pytest.raises((ValueError,FileExistsError)):create_preview(d)
    assert (d/'sentinel').read_text()=='keep'

def test_t10_preview_fails_closed_when_access_cannot_be_recorded(preview,monkeypatch):
    app,c=preview;p=c.get('/research/v1/patients').json()['items'][0]['patient_id']
    def fail(*a,**kw):raise ValueError('private synthetic failure')
    monkeypatch.setattr(app.state.store._legacy,'record_access',fail)
    r=c.get('/research/v1/worklist',params={'patient_id':p});assert r.status_code==500
    assert r.json()=={'error':{'code':'unavailable','message':'Research request requires review'}}
    assert 'private synthetic' not in r.text

def test_t10_preview_real_seed_exercises_partial_and_supported_milestones(preview):
    _,c=preview
    for patient,status in [('synthetic-b','partial'),('synthetic-c','supported')]:
        data=c.get('/research/v1/worklist',params={'patient_id':patient}).json()
        assert data['items'][0]['coverage_status']==status
        assert data['authorizes_closure'] is False
        assert data['items'][0]['workflow']['state']=='new'

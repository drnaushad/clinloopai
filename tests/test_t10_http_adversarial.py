"""Narrow synthetic preview HTTP boundary regression probes."""
from copy import deepcopy
from pathlib import Path
import importlib.util
import pytest

_spec=importlib.util.spec_from_file_location('t10_http_helpers',Path(__file__).with_name('test_t10_preview.py'))
h=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(h)
preview=h.preview


def action_body(c):
    pid=c.get('/research/v1/patients').json()['items'][0]['patient_id']
    page=c.get('/research/v1/worklist',params={'patient_id':pid}).json();row=page['items'][0]
    return {'patient_id':pid,'obligation_id':row['obligation_id'],'view_id':page['view_id'],'expected_version':row['workflow']['version'],'state':'deferred','actor':'synthetic-reviewer','reason':'synthetic review'}


def test_http_access_record_failure_is_server_unavailable_and_action_rolls_back(preview,monkeypatch):
    app,c=preview;body=action_body(c);store=app.state.store
    before=deepcopy(store.workflow(body['patient_id'],body['obligation_id']))
    audit=store._db.execute('SELECT count(*) FROM audit_log').fetchone()[0]
    def fail(*a,**kw):raise ValueError('private synthetic backend failure')
    monkeypatch.setattr(store._legacy,'record_access',fail)
    r=c.post('/research/v1/workflow',json=body,headers={'Origin':'http://127.0.0.1'})
    assert store.workflow(body['patient_id'],body['obligation_id'])==before
    assert store._db.execute('SELECT count(*) FROM audit_log').fetchone()[0]==audit
    assert r.status_code==500
    assert r.json()=={'error':{'code':'unavailable','message':'Research request requires review'}}
    assert 'private synthetic' not in r.text


@pytest.mark.parametrize('patient_id',[[],{}])
def test_http_malformed_patient_json_type_is_client_error(preview,patient_id):
    _,c=preview;body=action_body(c);body['patient_id']=patient_id
    r=c.post('/research/v1/workflow',json=body,headers={'Origin':'http://127.0.0.1'})
    assert r.status_code==400
    assert r.json()=={'error':{'code':'invalid','message':'Research request requires review'}}


@pytest.mark.parametrize('host',['untrusted.example','127.0.0.1.untrusted.example'])
def test_http_foreign_host_is_denied_without_synthetic_data(preview,host):
    _,c=preview;r=c.get('/research/v1/patients',headers={'Host':host})
    assert r.status_code==403
    assert r.headers['cache-control']=='no-store'
    assert 'items' not in r.json()

"""Independent T19 HTTP disproof cases; frozen contract precedes implementation.

Synthetic T09 data and signed synthetic identities only. Old handler regressions
are intentionally not accepted as enforcement evidence.
"""
import importlib.util
from pathlib import Path
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient
from src.clinloop_engine.research_worklist import ResearchWorklist

_spec=importlib.util.spec_from_file_location('t19_security_t18',Path(__file__).with_name('test_t18_independent_policy.py'))
t18=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(t18)
env=t18.env


def app_for(e):
    from src.clinloop_engine.authorized_api import create_app
    return create_app(policy=e['policy'],verifier=e['verifier'])


def endpoint(e,operation='summary',patient='p',source=None):
    return '/api/v2/sources/'+quote(source or e['research'].source.key,safe='')+'/patients/'+quote(patient,safe='')+'/'+operation


def auth(e,who='alice',**claims):return {'Authorization':'Bearer '+e['token'](who,**claims)}


def permit(e,actions,who='alice',id='allow',role='clinician',**kwargs):
    t18.apply(e,t18.grant(e,id,who=who,role=role,actions=actions,**kwargs))


def populate(e):
    e['research'].ingest(t18.t09.snapshot(),expected_head=None)


def assert_denied(response):
    assert response.status_code>=400,response.text
    assert 'Left breast' not in response.text
    assert 'mass A' not in response.text
    assert response.headers.get('cache-control')=='no-store'


def test_default_serving_object_has_no_legacy_routes_or_jobs(monkeypatch):
    monkeypatch.setenv('CLINLOOP_FHIR_BASE','https://must-not-connect.invalid')
    monkeypatch.setenv('CLINLOOP_IMAGE_SCAN','1')
    from src.clinloop_engine import api
    called=[]
    async def forbidden_job(*a,**k):called.append(1)
    for name in ['safety_clock_loop','escalation_loop','sync_loop','scan_loop']:
        monkeypatch.setattr(api,name,forbidden_job,raising=False)
    with TestClient(api.app) as c:
        for path in ['/api/v1/worklist','/api/v1/cases','/api/v1/pilot/export.csv','/api/v1/access-log','/cds-services','/api/v1/config/api-keys','/api/v1/agent/safety-clock/status','/data/cases.json','/openapi.json']:
            assert_denied(c.get(path,headers={'Authorization':'Bearer demo-admin-token'}))
    assert not called


def test_absent_legacy_manager_and_forged_claims_cannot_trigger_content(env,monkeypatch):
    e=env;populate(e)
    called=[]
    def trap(*a,**k):called.append(1);raise AssertionError('content accessed before authorization')
    monkeypatch.setattr(ResearchWorklist,'summary',trap)
    with TestClient(app_for(e)) as c:
        for headers in [{},{'Authorization':'Bearer viewer-token'},auth(e,'manager'),auth(e,roles=['admin'],team='all')]:
            assert_denied(c.get(endpoint(e),headers=headers))
    assert called==[]


@pytest.mark.parametrize('partial',[['list'],['count']])
def test_summary_requires_both_list_and_count_before_loading(env,monkeypatch,partial):
    e=env;populate(e);permit(e,partial)
    called=[]
    def trap(*a,**k):called.append(1);raise AssertionError('unauthorized aggregate load')
    monkeypatch.setattr(ResearchWorklist,'summary',trap)
    with TestClient(app_for(e)) as c:assert_denied(c.get(endpoint(e),headers=auth(e)))
    assert not called


def test_summary_is_allowed_only_for_exact_patient_source_and_identity(env):
    e=env;populate(e);permit(e,['list','count'])
    with TestClient(app_for(e)) as c:
        response=c.get(endpoint(e),headers=auth(e));assert response.status_code==200,response.text
        data=response.json();assert data['patient_id']=='p' and data['source_namespace']==e['research'].source.key
        assert data['items'] and data['total']==len(data['items'])
        assert response.headers['cache-control']=='no-store'
        for path,headers in [(endpoint(e,patient='other'),auth(e)),(endpoint(e,source='a'*64),auth(e)),(endpoint(e),auth(e,'bob'))]:
            assert_denied(c.get(path,headers=headers))
        for operation in ['history','relations','evidence','export']:
            assert_denied(c.get(endpoint(e,operation),headers=auth(e)))


@pytest.mark.parametrize('operation,action',[('history','read'),('relations','graph'),('evidence','evidence'),('export','export')])
def test_every_enabled_read_family_has_its_own_permission(env,operation,action):
    e=env;populate(e);permit(e,['list','count'])
    with TestClient(app_for(e)) as c:
        page=c.get(endpoint(e),headers=auth(e)).json();row=page['items'][0]
        params={'history':{'view_id':page['view_id'],'obligation_id':row['obligation_id']},'relations':{'view_id':page['view_id']},'evidence':{'obligation_id':row['obligation_id'],'snapshot_id':page['head_snapshot_id']},'export':{}}[operation]
        assert_denied(c.get(endpoint(e,operation),params=params,headers=auth(e)))
        permit(e,[action],id='specific')
        response=c.get(endpoint(e,operation),params=params,headers=auth(e))
        assert response.status_code==200,response.text
        assert_denied(c.get(endpoint(e,operation,patient='other'),params=params,headers=auth(e)))
        assert_denied(c.get(endpoint(e,operation),params=params,headers=auth(e,'bob')))


@pytest.mark.parametrize('kind',['grant','session','disable','membership'])
def test_warmed_response_cannot_survive_revocation(env,kind):
    e=env;populate(e)
    if kind=='membership':
        t18.apply(e,t18.member(e),t18.grant(e,kind='team',who='team-a',role='viewer',actions=['list','count']))
    else:permit(e,['list','count'])
    commands={'grant':{'op':'revoke','kind':'grant','id':'allow'},'membership':{'op':'revoke','kind':'membership','id':'member'},'session':{'op':'revoke_session','subject':e['subjects']['alice'].id,'session':'session-alice'},'disable':{'op':'disable','subject':e['subjects']['alice'].id}}
    with TestClient(app_for(e)) as c:
        headers=auth(e);assert c.get(endpoint(e),headers=headers).status_code==200
        t18.apply(e,commands[kind])
        assert_denied(c.get(endpoint(e),headers=headers))


def test_audit_failure_prevents_content_callback_and_source_errors_are_generic(env,monkeypatch):
    e=env;populate(e);permit(e,['list','count'])
    def fail(*a,**k):raise ValueError('SYNTHETIC-PRIVATE-DETAIL')
    monkeypatch.setattr(e['policy'],'_record',fail)
    called=[]
    def trap(*a,**k):called.append(1);raise AssertionError('content callback before durable audit')
    monkeypatch.setattr(ResearchWorklist,'summary',trap)
    with TestClient(app_for(e),raise_server_exceptions=False) as c:
        r=c.get(endpoint(e),headers=auth(e));assert_denied(r);assert 'SYNTHETIC-PRIVATE-DETAIL' not in r.text
    assert called==[]


def test_unsupported_paths_deny_before_request_body_parsing(env):
    e=env;populate(e);permit(e,['list','count','read','graph','evidence','workflow','export'])
    with TestClient(app_for(e)) as c:
        for path in ['/api/v1/fhir/ingest','/api/v1/imaging/analyze','/api/v1/documents/outside-report','/api/v1/pilot/reviews','/api/v1/local-llm/generate','/api/v1/ehr/call','/api/v1/pacs/call','/cds-services/clinloop-patient-view','/api/v2/anything','/api/v1/watchdog/escalate']:
            response=c.post(path,content='{"private":"SYNTHETIC-PRIVATE-DETAIL",',headers={**auth(e),'Content-Type':'application/json'})
            assert_denied(response);assert response.status_code!=422 and 'SYNTHETIC-PRIVATE-DETAIL' not in response.text


def test_explicit_deny_overrides_authorized_summary(env):
    e=env;populate(e);permit(e,['list','count']);permit(e,['count'],id='deny',effect='deny')
    with TestClient(app_for(e)) as c:assert_denied(c.get(endpoint(e),headers=auth(e)))


def test_expiry_during_summary_withholds_loaded_result(env,monkeypatch):
    e=env;populate(e);permit(e,['list','count'],end=t18.NOW+1)
    original=ResearchWorklist.summary
    def expires(self,*a,**k):
        value=original(self,*a,**k);e['clock'].now=t18.NOW+1;return value
    monkeypatch.setattr(ResearchWorklist,'summary',expires)
    with TestClient(app_for(e)) as c:assert_denied(c.get(endpoint(e),headers=auth(e)))


def test_preaudit_is_committed_before_content_is_loaded(env,monkeypatch):
    import sqlite3
    e=env;populate(e);permit(e,['list','count'])
    with sqlite3.connect(e['path']) as other:before=other.execute('SELECT count(*) FROM audit_log').fetchone()[0]
    original=ResearchWorklist.summary;observed=[]
    def checks(self,*a,**k):
        with sqlite3.connect(e['path']) as other:observed.append(other.execute('SELECT count(*) FROM audit_log').fetchone()[0])
        return original(self,*a,**k)
    monkeypatch.setattr(ResearchWorklist,'summary',checks)
    with TestClient(app_for(e)) as c:
        response=c.get(endpoint(e),headers=auth(e));assert response.status_code==200,response.text
    assert observed and min(observed)>before,'A tentative INSERT inside callback transaction is not durable preaudit'


def test_workflow_requires_permission_and_uses_verified_actor(env):
    e=env;populate(e);permit(e,['list','count'])
    with TestClient(app_for(e)) as c:
        page=c.get(endpoint(e),headers=auth(e)).json();row=page['items'][0]
        body={'obligation_id':row['obligation_id'],'view_id':page['view_id'],'expected_version':row['workflow']['version'],'state':'acknowledged','reason':'synthetic review'}
        before=e['research'].workflow('p',row['obligation_id'])
        assert_denied(c.post(endpoint(e,'workflow'),json=body,headers=auth(e)))
        assert e['research'].workflow('p',row['obligation_id'])==before
        permit(e,['workflow'],id='workflow')
        response=c.post(endpoint(e,'workflow'),json=body,headers=auth(e));assert response.status_code==200,response.text
        assert response.json()['workflow']['version']==before['version']+1
        # A caller cannot attribute a permitted write to an arbitrary colleague.
        body['actor']='forged-colleague';body['expected_version']+=1
        assert_denied(c.post(endpoint(e,'workflow'),json=body,headers=auth(e)))


def test_workflow_expiry_rolls_back_state(env,monkeypatch):
    e=env;populate(e);permit(e,['list','count','workflow'],end=t18.NOW+1)
    with TestClient(app_for(e)) as c:
        page=c.get(endpoint(e),headers=auth(e)).json();row=page['items'][0]
        before=e['research'].workflow('p',row['obligation_id'])
        original=ResearchWorklist.action
        def expires(self,*a,**k):
            value=original(self,*a,**k);e['clock'].now=t18.NOW+1;return value
        monkeypatch.setattr(ResearchWorklist,'action',expires)
        body={'obligation_id':row['obligation_id'],'view_id':page['view_id'],'expected_version':before['version'],'state':'acknowledged','reason':'synthetic review'}
        assert_denied(c.post(endpoint(e,'workflow'),json=body,headers=auth(e)))
        assert e['research'].workflow('p',row['obligation_id'])==before


def test_audit_route_cannot_disclose_other_patients_in_shared_legacy_rows(env):
    e=env;populate(e);permit(e,['audit'],role='auditor')
    e['research']._legacy.record_access('synthetic-staff','viewer','old-list',['p','other-patient-private'],detail={'untrusted_note':'OTHER-PATIENT-PRIVATE-REPORT'})
    with TestClient(app_for(e)) as c:
        response=c.get(endpoint(e,'audit'),headers=auth(e));assert response.status_code==200,response.text
        assert 'other-patient-private' not in response.text
        assert 'OTHER-PATIENT-PRIVATE-REPORT' not in response.text
        assert_denied(c.get(endpoint(e,'audit'),headers=auth(e,'bob')))


def test_tampered_access_chain_denies_before_content(env,monkeypatch):
    e=env;populate(e);permit(e,['list','count'])
    e['research']._legacy.record_access('synthetic-staff','viewer','old-view',['p'])
    e['research']._db.execute("UPDATE access_log SET action='altered' WHERE id=(SELECT max(id) FROM access_log)")
    assert not e['research']._legacy.verify_access_chain()
    called=[]
    def trap(*a,**k):called.append(1);raise AssertionError('content read despite audit tamper')
    monkeypatch.setattr(ResearchWorklist,'summary',trap)
    with TestClient(app_for(e),raise_server_exceptions=False) as c:assert_denied(c.get(endpoint(e),headers=auth(e)))
    assert not called


@pytest.mark.parametrize('extent',['latest','all'])
def test_access_audit_tail_deletion_denies_before_next_content(env,monkeypatch,extent):
    e=env;populate(e);permit(e,['list','count'])
    with TestClient(app_for(e)) as c:
        assert c.get(endpoint(e),headers=auth(e)).status_code==200
        assert e['research']._db.execute('SELECT count(*) FROM access_log').fetchone()[0]>0
        statement='DELETE FROM access_log' if extent=='all' else 'DELETE FROM access_log WHERE id=(SELECT max(id) FROM access_log)'
        e['research']._db.execute(statement)
        called=[]
        def trap(*a,**k):called.append(1);raise AssertionError('content read after anchored access ledger tail deletion')
        monkeypatch.setattr(ResearchWorklist,'summary',trap)
        assert_denied(c.get(endpoint(e),headers=auth(e)))
        assert not called


def test_response_serialization_expiry_is_rechecked_by_disclosure_gate(env,monkeypatch):
    from src.clinloop_engine import authorized_api
    e=env;populate(e);permit(e,['list','count'],end=t18.NOW+1)
    original=authorized_api.wire;count=[]
    def expire_after_local_commit(value):
        encoded=original(value)
        if isinstance(value,dict) and value.get('schema')=='clinloop.t10.worklist.v1':
            count.append(1)
            if len(count)==2:e['clock'].now=t18.NOW+1
        return encoded
    monkeypatch.setattr(authorized_api,'wire',expire_after_local_commit)
    with TestClient(app_for(e)) as c:assert_denied(c.get(endpoint(e),headers=auth(e)))
    assert len(count)==2

"""Independent T19B API security disproof cases, synthetic identities/data only."""
import base64
from copy import deepcopy
import importlib.util
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_spec=importlib.util.spec_from_file_location('t19b_independent_t18',Path(__file__).with_name('test_t18_independent_policy.py'))
t18=importlib.util.module_from_spec(_spec);_spec.loader.exec_module(t18)
env=t18.env


def endpoint(e,operation,patient='p',source=None):
    return '/api/v2/sources/'+(source or e['research'].source.key)+'/patients/'+patient+'/'+operation


def auth(e,who='robot',**claims):return {'Authorization':'Bearer '+e['token'](who,**claims)}


def permit(e,actions,who='robot',role='service',id='allow',**kw):
    t18.apply(e,t18.grant(e,id,who=who,role=role,actions=actions,**kw))


def app_for(e):
    from src.clinloop_engine.authorized_api import create_app
    return create_app(e['policy'],e['verifier'])


def reject(response):
    assert response.status_code>=400,response.text
    assert response.headers.get('cache-control')=='no-store'
    for private in ['PRIVATE-SYNTHETIC-REPORT','foreign-private-patient','exception-private-detail']:
        assert private not in response.text


def upload_body(text='PRIVATE-SYNTHETIC-REPORT 한글 Ω\r\nExact bytes.',filename='report.txt'):
    raw=text.encode('utf8')
    return {'filename':filename,'content_base64':base64.b64encode(raw).decode('ascii')}


def upload(c,e,body=None):
    response=c.post(endpoint(e,'document-upload'),json=body or upload_body(),headers=auth(e))
    assert response.status_code==200,response.text
    return response.json()['document_id']


def test_new_operation_family_default_denies_and_does_not_echo_payload(env):
    e=env
    with TestClient(app_for(e)) as c:
        for operation in ['document-upload','fhir-ingest','job-enqueue','job-run','job-cancel']:
            reject(c.post(endpoint(e,operation),json={'text':'PRIVATE-SYNTHETIC-REPORT'},headers=auth(e)))
        for operation in ['document-evidence','model-context','analytics','job-status']:
            reject(c.get(endpoint(e,operation),params={'document_id':'a'*64},headers=auth(e)))


def test_document_upload_requires_service_ingest_and_exact_source_patient(env):
    e=env;permit(e,['ingest'])
    with TestClient(app_for(e)) as c:
        upload(c,e)
        for who in ['alice','bob','manager']:
            reject(c.post(endpoint(e,'document-upload'),json=upload_body(),headers=auth(e,who)))
        for path in [endpoint(e,'document-upload',patient='other'),endpoint(e,'document-upload',source='a'*64)]:
            reject(c.post(path,json=upload_body(),headers=auth(e)))


def test_immutable_utf8_original_evidence_roundtrip_and_permission_separation(env):
    e=env;permit(e,['ingest']);permit(e,['evidence'],who='alice',role='viewer',id='read-evidence')
    body=upload_body();original=base64.b64decode(body['content_base64'])
    with TestClient(app_for(e)) as c:
        document=upload(c,e,body)
        reject(c.get(endpoint(e,'document-evidence'),params={'document_id':document},headers=auth(e)))
        manifest_response=c.get(endpoint(e,'document-evidence'),params={'document_id':document},headers=auth(e,'alice'))
        assert manifest_response.status_code==200,manifest_response.text
        manifest=manifest_response.json()['manifest']
        assert manifest['patient']==e['patient'].id and manifest['source']==e['research'].source.descriptor()
        digest=manifest['original']['sha256'];parts=[];offset=0
        while offset<len(original):
            response=c.get(endpoint(e,'document-evidence'),params={'document_id':document,'blob_sha256':digest,'offset':offset,'limit':7},headers=auth(e,'alice'))
            assert response.status_code==200,response.text
            chunk=base64.b64decode(response.json()['data']);assert chunk
            parts.append(chunk);offset+=len(chunk)
        assert b''.join(parts)==original
        for path in [endpoint(e,'document-evidence',patient='other'),endpoint(e,'document-evidence',source='a'*64)]:
            reject(c.get(path,params={'document_id':document,'blob_sha256':digest},headers=auth(e,'alice')))
        assert upload(c,e,body)==document,'Identical scoped original extraction must remain immutable/content addressed'


@pytest.mark.parametrize('body',[{'filename':'x.txt','content_base64':'////'}, {'filename':'x.txt','content_base64':'AA=='}, {'filename':'x.txt','content_base64':'not-base64'}, {'filename':'x.exe','content_base64':'WA=='}])
def test_malformed_or_unsupported_upload_fails_generically(env,body):
    e=env;permit(e,['ingest'])
    with TestClient(app_for(e)) as c:reject(c.post(endpoint(e,'document-upload'),json=body,headers=auth(e)))


def test_document_read_rechecks_revoked_evidence_grant(env):
    e=env;permit(e,['ingest']);permit(e,['evidence'],who='alice',role='viewer',id='evidence')
    with TestClient(app_for(e)) as c:
        doc=upload(c,e);query={'document_id':doc}
        assert c.get(endpoint(e,'document-evidence'),params=query,headers=auth(e,'alice')).status_code==200
        t18.apply(e,{'op':'revoke','kind':'grant','id':'evidence'})
        reject(c.get(endpoint(e,'document-evidence'),params=query,headers=auth(e,'alice')))


def test_model_context_is_local_scoped_preparation_and_needs_both_actions(env):
    e=env;permit(e,['ingest','model'])
    permit(e,['model'],who='alice',role='clinician',id='model')
    with TestClient(app_for(e)) as c:
        doc=upload(c,e);query={'document_id':doc}
        reject(c.get(endpoint(e,'model-context'),params=query,headers=auth(e)))
        reject(c.get(endpoint(e,'model-context'),params=query,headers=auth(e,'alice')))
        permit(e,['evidence'],who='alice',role='viewer',id='evidence')
        response=c.get(endpoint(e,'model-context'),params=query,headers=auth(e,'alice'));assert response.status_code==200,response.text
        assert 'PRIVATE-SYNTHETIC-REPORT' in response.text
        reject(c.get(endpoint(e,'model-context',patient='other'),params=query,headers=auth(e,'alice')))


def fhir_body(e):return {'bundle':t18.t09.packet(),'expected_head':e['research'].head('p'),'as_of':t18.t09.AS_OF.isoformat()}


def test_fhir_ingest_uses_real_t09_pipeline_and_cas(env):
    e=env;permit(e,['ingest'])
    with TestClient(app_for(e)) as c:
        body=fhir_body(e);assert e['research'].head('p') is None
        response=c.post(endpoint(e,'fhir-ingest'),json=body,headers=auth(e));assert response.status_code==200,response.text
        head=e['research'].head('p');assert head is not None
        assert e['research'].load('p')['detector']['rows']
        reject(c.post(endpoint(e,'fhir-ingest'),json=body,headers=auth(e)))
        assert e['research'].head('p')==head
        reject(c.post(endpoint(e,'fhir-ingest'),json=fhir_body(e),headers=auth(e,'alice')))


@pytest.mark.parametrize('variant',['patient','resource-owner','absolute-owner'])
def test_fhir_ingest_refuses_whole_crosspatient_bundle_without_filtering(env,variant):
    e=env;permit(e,['ingest']);body=fhir_body(e)
    if variant=='patient':body['bundle']['entry'].append({'resource':{'resourceType':'Patient','id':'foreign-private-patient'}})
    else:
        row=next(x['resource'] for x in body['bundle']['entry'] if x['resource']['resourceType']=='DiagnosticReport')
        row['subject']={'reference':'Patient/foreign-private-patient' if variant=='resource-owner' else 'https://foreign.invalid/fhir/Patient/p'}
    with TestClient(app_for(e)) as c:reject(c.post(endpoint(e,'fhir-ingest'),json=body,headers=auth(e)))
    assert e['research'].head('p') is None


def test_analytics_needs_conjunctive_permission_and_never_other_patient(env):
    e=env;e['research'].ingest(t18.t09.snapshot(),expected_head=None)
    permit(e,['list'],who='alice',role='viewer')
    with TestClient(app_for(e)) as c:
        reject(c.get(endpoint(e,'analytics'),headers=auth(e,'alice')))
        permit(e,['count'],who='alice',role='viewer',id='count')
        response=c.get(endpoint(e,'analytics'),headers=auth(e,'alice'));assert response.status_code==200,response.text
        reject(c.get(endpoint(e,'analytics',patient='other'),headers=auth(e,'alice')))


def enqueue(c,e):
    response=c.post(endpoint(e,'job-enqueue'),json={'kind':'document','payload':upload_body()},headers=auth(e))
    assert response.status_code==200,response.text
    return response.json()


def test_job_revocation_prevents_execution_and_no_legacy_role_bypass(env):
    e=env;permit(e,['ingest'])
    with TestClient(app_for(e)) as c:
        job=enqueue(c,e)
        for headers in [auth(e,'alice'),{'Authorization':'Bearer demo-admin-token'},{}]:
            reject(c.get(endpoint(e,'job-status'),params={'job_id':job['job_id']},headers=headers))
        t18.apply(e,{'op':'revoke','kind':'grant','id':'allow'})
        reject(c.post(endpoint(e,'job-run'),json={'job_id':job['job_id'],'expected_version':job['version']},headers=auth(e)))


def test_job_cancel_cas_and_no_rerun(env):
    e=env;permit(e,['ingest'])
    with TestClient(app_for(e)) as c:
        job=enqueue(c,e);command={'job_id':job['job_id'],'expected_version':job['version']}
        bad={**command,'expected_version':job['version']+1}
        reject(c.post(endpoint(e,'job-cancel'),json=bad,headers=auth(e)))
        response=c.post(endpoint(e,'job-cancel'),json=command,headers=auth(e));assert response.status_code==200,response.text
        reject(c.post(endpoint(e,'job-run'),json=command,headers=auth(e)))
        status=c.get(endpoint(e,'job-status'),params={'job_id':job['job_id']},headers=auth(e));assert status.status_code==200,status.text
        assert status.json()['state']=='cancelled'
        assert 'PRIVATE-SYNTHETIC-REPORT' not in status.text and 'content_base64' not in status.text


def test_job_is_pinned_to_authenticated_session_and_policy_revision(env):
    e=env;permit(e,['ingest'])
    with TestClient(app_for(e)) as c:
        job=enqueue(c,e);command={'job_id':job['job_id'],'expected_version':job['version']}
        reject(c.post(endpoint(e,'job-run'),json=command,headers=auth(e,jti='different-session')))
        # Conservatively stale after any policy revision, even unrelated grants.
        permit(e,['read'],who='bob',role='viewer',id='unrelated')
        reject(c.post(endpoint(e,'job-run'),json=command,headers=auth(e)))


def test_job_named_kind_only_and_unknown_payload_fields_refuse(env):
    e=env;permit(e,['ingest'])
    with TestClient(app_for(e)) as c:
        for body in [{'kind':'shell','payload':{'command':'echo private'}},{'kind':'document','payload':upload_body(),'actor':'manager'},{'kind':'document','payload':{**upload_body(),'callback':'src.clinloop_engine.fhir_sync.sync_once'}}]:
            reject(c.post(endpoint(e,'job-enqueue'),json=body,headers=auth(e)))


def test_own_document_read_never_materializes_foreign_journal_report_text(env):
    """Instrument actual SQLite row values, not only endpoint output filtering."""
    import sqlite3
    from src.clinloop_engine.clinical_identity import PatientIdentity
    e=env;permit(e,['ingest']);permit(e,['ingest'],id='other-ingest',patient=PatientIdentity(e['research'].source,'other'))
    permit(e,['evidence'],who='alice',role='viewer',id='own-evidence')
    observed=[];original=e['research']._db.row_factory
    class GuardedRow:
        def __init__(self,cursor,values):self.row=sqlite3.Row(cursor,values);self.names=[d[0] for d in cursor.description]
        def __getitem__(self,key):
            value=self.row[key];name=self.names[key] if isinstance(key,int) else key
            if name=='payload' and isinstance(value,str) and 'OTHER-PATIENT-REPORT-NEVER-FETCH' in value:
                observed.append(1);raise ValueError('foreign report content materialized')
            return value
        def __len__(self):return len(self.row)
        def __iter__(self):return iter([self[i] for i in range(len(self.row))])
        def keys(self):return self.row.keys()
    with TestClient(app_for(e)) as c:
        own=upload(c,e)
        other=c.post(endpoint(e,'document-upload',patient='other'),json=upload_body('OTHER-PATIENT-REPORT-NEVER-FETCH'),headers=auth(e))
        assert other.status_code==200,other.text
        try:
            e['research']._db.row_factory=GuardedRow
            response=c.get(endpoint(e,'document-evidence'),params={'document_id':own},headers=auth(e,'alice'))
            assert response.status_code==200,response.text
            assert not observed
        finally:e['research']._db.row_factory=original


def test_job_run_completes_once_without_releasing_original_payload(env):
    e=env;permit(e,['ingest'])
    with TestClient(app_for(e)) as c:
        job=enqueue(c,e);command={'job_id':job['job_id'],'expected_version':job['version']}
        response=c.post(endpoint(e,'job-run'),json=command,headers=auth(e));assert response.status_code==200,response.text
        value=response.json();assert value['state']=='completed' and value['version']==job['version']+1
        assert value['result']['document_id']
        assert 'PRIVATE-SYNTHETIC-REPORT' not in response.text and 'content_base64' not in response.text
        reject(c.post(endpoint(e,'job-run'),json=command,headers=auth(e)))


def test_granted_other_patient_cannot_transplant_document_identifier(env):
    from src.clinloop_engine.clinical_identity import PatientIdentity
    e=env;permit(e,['ingest']);permit(e,['evidence'],who='alice',role='viewer',id='own')
    permit(e,['evidence'],who='alice',role='viewer',id='other',patient=PatientIdentity(e['research'].source,'other'))
    with TestClient(app_for(e)) as c:
        doc=upload(c,e)
        reject(c.get(endpoint(e,'document-evidence',patient='other'),params={'document_id':doc},headers=auth(e,'alice')))


def test_expiry_during_upload_rolls_back_immutable_source_publication(env,monkeypatch):
    from src.clinloop_engine.source_envelope import SourceEnvelope
    e=env;permit(e,['ingest'],end=t18.NOW+1)
    original=SourceEnvelope.from_extraction
    def expire(cls,*a,**kw):
        result=original(*a,**kw);e['clock'].now=t18.NOW+1;return result
    monkeypatch.setattr(SourceEnvelope,'from_extraction',classmethod(expire))
    with TestClient(app_for(e)) as c:
        reject(c.post(endpoint(e,'document-upload'),json=upload_body(),headers=auth(e)))
    assert e['research']._db.execute("SELECT count(*) FROM t19b_journal WHERE kind='document'").fetchone()[0]==0
    assert e['research']._db.execute('SELECT count(*) FROM t19b_blobs').fetchone()[0]==0


def test_job_run_completion_audit_failure_rolls_back_document_and_job(env,monkeypatch):
    e=env;permit(e,['ingest'])
    with TestClient(app_for(e)) as c:
        job=enqueue(c,e);command={'job_id':job['job_id'],'expected_version':job['version']}
        before=list(e['research']._db.execute('SELECT seq,digest FROM t19b_journal ORDER BY seq'))
        original=e['policy']._record
        def fail_completed(*args,**kwargs):
            if len(args)>2 and args[2]=='t18:operation_completed':raise ValueError('exception-private-detail')
            return original(*args,**kwargs)
        monkeypatch.setattr(e['policy'],'_record',fail_completed)
        reject(c.post(endpoint(e,'job-run'),json=command,headers=auth(e)))
        assert list(e['research']._db.execute('SELECT seq,digest FROM t19b_journal ORDER BY seq'))==before
        assert e['research']._db.execute("SELECT count(*) FROM t19b_journal WHERE kind='document'").fetchone()[0]==0


@pytest.mark.parametrize('fault',['journal-tail','blob-delete','blob-alter'])
def test_source_integrity_faults_withhold_affected_evidence(env,fault):
    e=env;permit(e,['ingest']);permit(e,['evidence'],who='alice',role='viewer',id='read')
    with TestClient(app_for(e)) as c:
        doc=upload(c,e)
        manifest=c.get(endpoint(e,'document-evidence'),params={'document_id':doc},headers=auth(e,'alice')).json()['manifest']
        blob=manifest['original']['sha256']
        if fault=='journal-tail':
            upload(c,e,upload_body('Second immutable source'))
            e['research']._db.execute('DELETE FROM t19b_journal WHERE seq=(SELECT max(seq) FROM t19b_journal)')
        elif fault=='blob-delete':e['research']._db.execute('DELETE FROM t19b_blobs WHERE partition=? AND digest=?',(e['patient'].id,blob))
        else:
            raw=e['research']._db.execute('SELECT content FROM t19b_blobs WHERE partition=? AND digest=?',(e['patient'].id,blob)).fetchone()[0]
            e['research']._db.execute('UPDATE t19b_blobs SET content=? WHERE partition=? AND digest=?',(b'X'*len(raw),e['patient'].id,blob))
        reject(c.get(endpoint(e,'document-evidence'),params={'document_id':doc,'blob_sha256':blob},headers=auth(e,'alice')))


def test_queued_job_run_cancel_race_has_one_cas_winner(env):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    e=env;permit(e,['ingest']);barrier=Barrier(2)
    with TestClient(app_for(e)) as c:
        job=enqueue(c,e);command={'job_id':job['job_id'],'expected_version':job['version']}
        def submit(operation):
            barrier.wait(timeout=5)
            return c.post(endpoint(e,operation),json=command,headers=auth(e))
        with ThreadPoolExecutor(max_workers=2) as pool:
            run=pool.submit(submit,'job-run');cancel=pool.submit(submit,'job-cancel')
            responses=[run.result(timeout=10),cancel.result(timeout=10)]
        assert sum(r.status_code==200 for r in responses)==1,[r.text for r in responses]
        for response in responses:
            if response.status_code!=200:reject(response)
        status=c.get(endpoint(e,'job-status'),params={'job_id':job['job_id']},headers=auth(e));assert status.status_code==200,status.text
        assert status.json()['version']==job['version']+1
        assert status.json()['state'] in {'completed','cancelled'}


def test_local_job_parser_failure_is_explicit_failed_and_no_source_publication(env):
    e=env;permit(e,['ingest'])
    with TestClient(app_for(e)) as c:
        response=c.post(endpoint(e,'job-enqueue'),json={'kind':'document','payload':upload_body(filename='unsupported.exe')},headers=auth(e))
        assert response.status_code==200,response.text
        job=response.json()
        result=c.post(endpoint(e,'job-run'),json={'job_id':job['job_id'],'expected_version':job['version']},headers=auth(e))
        assert result.status_code==200,result.text
        assert result.json()['state']=='failed'
        assert 'PRIVATE-SYNTHETIC-REPORT' not in result.text
        assert e['research']._db.execute("SELECT count(*) FROM t19b_journal WHERE kind='document'").fetchone()[0]==0

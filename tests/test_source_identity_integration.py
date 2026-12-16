"""Synthetic source binding across API, feed, mirrors and model-cache boundaries."""
from copy import deepcopy
from datetime import datetime
import json
import pytest
from src.clinloop_engine.source_identity import SourceIdentity
from src.clinloop_engine.loop_store import LoopStore
from src.clinloop_engine.fhir_sync import FHIRClient, sync_once, patient_record, client_from_env
from src.clinloop_engine.fhir_ingest import bundle_to_events
from src.clinloop_engine.loop_detector import hospital_detector

A = SourceIdentity('synthetic-a','ehr',('https://a.synthetic.invalid/fhir',))
B = SourceIdentity('synthetic-b','ehr',('https://b.synthetic.invalid/fhir',))
NOW = datetime(2026,2,20)


def rows(completed=False):
    r = [{'resourceType':'Patient','id':'1001'},
         {'resourceType':'Observation','id':'result','status':'final','subject':{'reference':'Patient/1001'},
          'effectiveDateTime':'2026-01-01T00:00:00Z','code':{'text':'FIT'},'valueCodeableConcept':{'text':'positive'}}]
    if completed:
        r.append({'resourceType':'Procedure','id':'procedure','status':'completed',
                  'subject':{'reference':'Patient/1001'},'performedDateTime':'2026-01-10T00:00:00Z','code':{'text':'colonoscopy'}})
    return r


class SyntheticFeed:
    def __init__(self, identity=A, completed=False):
        self.source_identity=identity; self.completed=completed; self.calls=0
    def changed_patients(self,since):
        self.calls+=1; return {'1001'},'2026-02-01T00:00:00Z'
    def patient_history(self,pid):
        self.calls+=1; return rows(self.completed)


def test_incremental_cursor_restart_and_correct_same_source_closure(tmp_path):
    path = str(tmp_path/'feed.db'); store=LoopStore(path,source_identity=A)
    first=sync_once(store,SyntheticFeed(),now=NOW)
    assert first['ok'] and store.worklist()
    again=LoopStore(path,source_identity=A)
    result=sync_once(again,SyntheticFeed(completed=True),now=NOW)
    assert result['ok'] and not again.worklist()
    assert result['since']=='2026-02-01T00:00:00Z'
    assert again.verify_audit_chain()


def test_foreign_feed_refused_before_reads_and_without_clinical_or_cursor_mutation():
    store=LoopStore(source_identity=A); feed=SyntheticFeed(B,completed=True)
    original=store.get_cursor('fhir-sync'); result=sync_once(store,feed,now=NOW)
    assert not result['ok'] and feed.calls==0
    assert store.get_cursor('fhir-sync')==original and not store.worklist(include_inactive=True)
    assert store.mirror_size()==0


def test_patient_read_must_not_fetch_a_different_sources_history():
    store=LoopStore(source_identity=A); feed=SyntheticFeed(B)
    with pytest.raises(ValueError): patient_record('1001',store,feed)
    assert feed.calls==0


def test_foreign_absolute_reference_cannot_enter_bulk_mirror():
    store=LoopStore(source_identity=A); resource=rows()[1]
    resource['subject']['reference']=B.endpoints[0]+'/Patient/1001'
    with pytest.raises(ValueError): store.mirror_upsert([('Observation','1001','result',resource)])
    assert store.mirror_size()==0


def test_source_config_checked_before_smart_auth_or_network(monkeypatch):
    monkeypatch.setenv('CLINLOOP_FHIR_BASE',A.endpoints[0])
    for key in ['CLINLOOP_INSTITUTION_ID','CLINLOOP_SOURCE_ID','CLINLOOP_SOURCE_ENDPOINTS']:
        monkeypatch.delenv(key,raising=False)
    with pytest.raises((ValueError,RuntimeError)):client_from_env()
    monkeypatch.setenv('CLINLOOP_INSTITUTION_ID',A.institution)
    monkeypatch.setenv('CLINLOOP_SOURCE_ID',A.source)
    monkeypatch.setenv('CLINLOOP_SOURCE_ENDPOINTS',B.endpoints[0])
    with pytest.raises((ValueError,RuntimeError)):client_from_env()


def test_second_reader_namespace_in_cache_contract(monkeypatch):
    from src.clinloop_engine import second_reader
    from src.clinloop_engine.second_reader import second_read_patient
    # Isolate cache identity from document parsing/model inference (covered elsewhere).
    monkeypatch.setattr(second_reader, 'read_report', lambda *args: {'available':True, 'items':[], 'model':'synthetic'})
    report={'resourceType':'DiagnosticReport','id':'report','status':'final','subject':{'reference':'Patient/1001'},
            'effectiveDateTime':'2026-02-18T00:00:00Z','category':[{'coding':[{'code':'RAD'}]}],
            'code':{'text':'CT chest'},'conclusion':'Small incidental finding. Recommend specialist review.'}
    class Model:
        def __call__(self,*args):return {'recommendations':[]}
        def checkpoint_identity(self):return {'model':'synthetic','digest':'a'*64,'context_length':'16384'}
    stores=[LoopStore(source_identity=i) for i in [A,B]]
    for store in stores:second_read_patient(store,'1001',[report],model=Model(),now=NOW,silent=True)
    keys=[store._db.execute('SELECT report_key FROM second_reads').fetchone() for store in stores]
    assert all(keys) and keys[0][0]!=keys[1][0]


def test_known_cross_patient_result_link_refused():
    r=rows();r += [{'resourceType':'Patient','id':'1002'},
                  {'resourceType':'DiagnosticReport','id':'report','status':'final',
                   'subject':{'reference':'Patient/1002'},'result':[{'reference':'Observation/result'}]}]
    with pytest.raises(ValueError):bundle_to_events(r,source_identity=A)


def test_bound_folder_unknown_urn_not_assumed_to_be_patient(tmp_path):
    from src.clinloop_engine.fhir_folder import run_folder, FolderError
    path=tmp_path/'folder';path.mkdir()
    bad=rows();bad[1]['subject']['reference']='urn:uuid:unverified-patient'
    (path/'synthetic.ndjson').write_text('\n'.join(json.dumps(r) for r in bad))
    store=LoopStore(source_identity=A)
    with pytest.raises(FolderError):run_folder(str(path),store,now=NOW)
    assert store.mirror_size()==0 and not store.worklist(include_inactive=True)


def test_bound_folder_foreign_resource_rolls_back_even_after_batch(tmp_path):
    from src.clinloop_engine.fhir_folder import run_folder, FolderError
    path=tmp_path/'folder';path.mkdir()
    resources=rows()+[{'resourceType':'Observation','id':f'lab-{i}','status':'final',
        'subject':{'reference':'Patient/1001'},'code':{'text':'FIT'},
        'effectiveDateTime':'2026-01-01T00:00:00Z','valueCodeableConcept':{'text':'positive'}} for i in range(510)]
    bad=deepcopy(resources[-1]);bad['id']='foreign';bad['subject']['reference']=B.endpoints[0]+'/Patient/1001'
    resources.append(bad)
    (path/'synthetic.ndjson').write_text('\n'.join(json.dumps(r) for r in resources))
    store=LoopStore(source_identity=A)
    with pytest.raises(FolderError):run_folder(str(path),store,now=NOW)
    assert store.mirror_size()==0 and not store.source_resources()


def test_configured_api_foreign_upload_never_replaces_snapshot(monkeypatch):
    from fastapi.testclient import TestClient
    from src.clinloop_engine import clinical_api
    from tests.legacy_api_fixture import app
    store=LoopStore(source_identity=A)
    monkeypatch.setattr(clinical_api,'_store',store)
    token='synthetic-source-admin-token-012345'
    from src.clinloop_engine import auth
    monkeypatch.setattr(auth,'_TOKENS',{token:auth.User('source-test','admin')})
    client=TestClient(app);headers={'Authorization':'Bearer '+token}
    data={'resourceType':'Bundle','type':'collection','entry':[{'resource':r} for r in rows()]}
    ok=client.post('/api/v1/fhir/ingest?evaluation_time=2026-02-20',json=data,headers=headers)
    assert ok.status_code==200,ok.text
    before=store.snapshot('1001');worklist=store.worklist(include_inactive=True)
    bad=deepcopy(data);bad['entry'][1]['resource']['subject']['reference']=B.endpoints[0]+'/Patient/1001'
    rejected=client.post('/api/v1/fhir/ingest',json=bad,headers=headers)
    assert rejected.status_code==422 and B.endpoints[0] not in rejected.text
    assert store.snapshot('1001')==before and store.worklist(include_inactive=True)==worklist
    assert store.verify_audit_chain() and store.verify_access_chain()


def test_default_clinical_store_without_source_configuration_is_unavailable(monkeypatch,tmp_path):
    from fastapi import HTTPException
    from src.clinloop_engine import clinical_api
    monkeypatch.setattr(clinical_api,'_store',None)
    monkeypatch.setenv('CLINLOOP_DB',str(tmp_path/'unknown.db'))
    for k in ('CLINLOOP_INSTITUTION_ID','CLINLOOP_SOURCE_ID','CLINLOOP_SOURCE_ENDPOINTS'):
        monkeypatch.delenv(k,raising=False)
    with pytest.raises(HTTPException) as error:clinical_api.get_store()
    assert error.value.status_code==503
    assert not (tmp_path/'unknown.db').exists()


def test_bound_pacs_unverified_identity_never_fetches_or_merges():
    class PACS:
        def __getattr__(self,key):raise AssertionError('Unverified PACS was accessed')
    store=LoopStore(source_identity=A)
    resources,warnings=patient_record('1001',store,pacs=PACS(),resources=rows())
    assert resources==rows() and any('source linkage' in w for w in warnings)


def test_unverified_outside_report_cannot_be_filed_into_bound_clinical_store():
    store=LoopStore(source_identity=A)
    with pytest.raises(ValueError):store.add_external_resource(rows()[1],'outside-report','synthetic','navigator')
    assert not store.external_resources('1001')


def test_corrected_resource_cannot_move_between_patient_snapshots():
    store=LoopStore(source_identity=A)
    store.save_snapshot('1001',rows())
    different=deepcopy(rows());different[0]['id']='1002'
    different[1]['subject']['reference']='Patient/1002'
    different[1]['status']='corrected';different[1]['meta']={'versionId':'2'}
    with pytest.raises(ValueError):store.save_snapshot('1002',different)
    assert store.snapshot('1001')==rows() and store.snapshot('1002')==[]


def test_two_patients_one_source_can_have_independent_valid_histories():
    one=rows();two=deepcopy(rows(completed=True))
    two[0]['id']='1002'
    for r in two[1:]:
        r['id']+='-patient2';r['subject']['reference']='Patient/1002'
    events,_=bundle_to_events(one+two,source_identity=A,evaluation_time=NOW)
    assert set(events)=={'1001','1002'}
    store=LoopStore(source_identity=A)
    for pid,trajectory in events.items():
        store.upsert_detections(hospital_detector(NOW).process_patient('synthetic',pid,trajectory))
    assert {r['patient_id'] for r in store.worklist()}=={'1001'}


def test_bound_scanner_never_matches_bare_dicom_patient_ids():
    from src.clinloop_engine.imaging_scanner import scan_once
    class PACS:
        def __getattr__(self,key):raise AssertionError('Unverified PACS access')
    result=scan_once(LoopStore(source_identity=A),PACS(),now=NOW)
    assert not result['ok'] and result['source_identity_unresolved']


def test_prior_known_result_owner_cannot_be_used_by_another_patients_new_report():
    store=LoopStore(source_identity=A);store.save_snapshot('1001',rows())
    report={'resourceType':'DiagnosticReport','id':'report-patient2','status':'final',
            'subject':{'reference':'Patient/1002'},'result':[{'reference':'Observation/result'}]}
    with pytest.raises(ValueError):store.save_snapshot('1002',[report])
    assert not store.snapshot('1002')


@pytest.mark.parametrize('transport',['search','bulk'])
def test_configured_transport_cannot_read_another_hospital_path_on_same_host(transport):
    from unittest.mock import Mock
    from src.clinloop_engine.fhir_sync import FHIRSyncError
    session=Mock();session.headers={};session.auth=None
    session.get.return_value.status_code=200;session.request.return_value.status_code=200
    target='https://a.synthetic.invalid/another-hospital/fhir/Patient/1001'
    if transport=='search':
        client=FHIRClient(A.endpoints[0],session=session,source_identity=A)
        with pytest.raises((ValueError,FHIRSyncError)):client._get(target)
        session.get.assert_not_called()
    else:
        from src.clinloop_engine.bulk_fhir import BulkFHIRClient
        client=BulkFHIRClient(A.endpoints[0],session=session,source_identity=A)
        with pytest.raises((ValueError,FHIRSyncError)):client._request('GET',target)
        session.request.assert_not_called()


def test_bound_search_sync_with_real_synthetic_http_fixture():
    from tests.test_fhir_sync import StubFHIR,_resources,TOKEN
    stub=StubFHIR(_resources())
    try:
        identity=SourceIdentity('synthetic-http','ehr',(stub.base,))
        client=FHIRClient(stub.base,token=TOKEN,source_identity=identity)
        store=LoopStore(source_identity=identity)
        result=sync_once(store,client,now=datetime(2026,9,1))
        assert result['ok'] and result['patients']>0 and store.verify_audit_chain()
        first=[r['loop_key'] for r in store.worklist(include_inactive=True)]
        replay=sync_once(store,client,now=datetime(2026,9,1))
        assert replay['ok'] and first==[r['loop_key'] for r in store.worklist(include_inactive=True)]
    finally:
        stub.close()


def test_api_patient_reassignment_returns_controlled_reconciliation_refusal(monkeypatch):
    from fastapi import HTTPException
    from src.clinloop_engine import clinical_api, pacs_client
    from src.clinloop_engine.auth import User
    store=LoopStore(source_identity=A)
    monkeypatch.setattr(clinical_api,'_store',store)
    monkeypatch.setattr(pacs_client,'client_from_env',lambda:None)
    bundle={'resourceType':'Bundle','entry':[{'resource':r} for r in rows()]}
    access=lambda *args:None
    user=User('synthetic-admin','admin')
    clinical_api.ingest_fhir(bundle,evaluation_time='2026-02-20',user=user,access=access)
    reassigned=deepcopy(bundle)
    reassigned['entry'][0]['resource']['id']='1002'
    reassigned['entry'][1]['resource']['subject']['reference']='Patient/1002'
    with pytest.raises(HTTPException) as error:
        clinical_api.ingest_fhir(reassigned,evaluation_time='2026-02-20',user=user,access=access)
    assert error.value.status_code==422
    assert not store.snapshot('1002') and store.snapshot('1001')
    assert store.verify_audit_chain()

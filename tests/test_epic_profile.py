"""Frozen synthetic research contracts: no external requests or credentials."""
import json
from unittest.mock import Mock, patch
import pytest
from src.clinloop_engine.epic_profile import EpicProfile, EpicFHIRClient, EpicBulkFHIRClient, BULK_OPERATIONS
from src.clinloop_engine.fhir_sync import FHIRSyncError
from src.clinloop_engine.source_identity import SourceIdentity

BASE = 'https://ehr.invalid/api/FHIR/R4'
JOBS = 'https://ehr.invalid/api/FHIR/BulkRequest'

def profile(types=('Patient', 'Observation'), grants=None, operations=None):
    return EpicProfile.negotiate(types, grants if grants is not None else 'system/Patient.read system/Observation.read',
        {'resourceType': 'CapabilityStatement', 'fhirVersion': '4.0.1', 'rest': [{'mode': 'server', 'resource': [
            {'type': t, 'interaction': [{'code': 'search-type'}]} for t in types]}]},
        operations if operations is not None else {x: True for x in BULK_OPERATIONS})

def client(**kw):
    return EpicBulkFHIRClient(BASE, profile=profile(), group_id='synthetic', bulk_request_base=JOBS,
        source_identity=SourceIdentity('research', 'epic', (BASE, JOBS)), **kw)

def response(status=202, **headers):
    return Mock(status_code=status, headers=headers)

def test_negotiation_never_infers_or_expands_grants():
    p = profile(('Patient', 'Observation', 'ImagingStudy'), grants='system/Patient.read system/Observation.read system/Binary.read')
    assert p.resource_types == ('Patient', 'Observation')
    assert p.unsupported == (('ImagingStudy', 'scope_not_granted'),)
    assert p.granted_scopes == ('system/Patient.read', 'system/Observation.read', 'system/Binary.read')
    assert profile(grants='').resource_types == ()
    assert profile(operations={}).bulk_ready is False

@pytest.mark.parametrize('missing', BULK_OPERATIONS)
def test_four_independent_bulk_permissions_required(missing):
    with pytest.raises(FHIRSyncError):
        EpicBulkFHIRClient(BASE, profile=profile(operations={x: x != missing for x in BULK_OPERATIONS}),
            group_id='synthetic', bulk_request_base=JOBS, source_identity=SourceIdentity('r', 'e', (BASE, JOBS)))

def test_no_since_no_output_format_and_owned_cleanup():
    c = client()
    with patch.object(c.session, 'request', return_value=response(**{'Content-Location': JOBS + '/owned'})) as req:
        job = c.kick_off('2026-01-01T00:00:00Z')
        assert '_since' not in req.call_args.args[1] and '_outputFormat' not in req.call_args.args[1]
        assert 'Group/synthetic/$export' in req.call_args.args[1]
    with patch.object(c.session, 'request', return_value=response(202)) as req:
        c.cancel(JOBS + '/foreign')
        req.assert_not_called()
        c.cancel(job)
        assert req.call_args.args[:2] == ('DELETE', job)

@pytest.mark.parametrize('target', [BASE + '/Patient/else', 'https://ehr.invalid/api/other/job', JOBS, JOBS + '/job?x=1'])
def test_status_requires_exact_bulk_job_path(target):
    c = client()
    with patch.object(c.session, 'request', return_value=response(**{'Content-Location': target})):
        with pytest.raises(FHIRSyncError):
            c.kick_off(None)

@pytest.mark.parametrize('group', [None, '', 'x' * 66])
def test_group_and_strict_ids_required(group):
    with pytest.raises(FHIRSyncError):
        EpicBulkFHIRClient(BASE, profile=profile(), group_id=group, bulk_request_base=JOBS,
            source_identity=SourceIdentity('r', 'e', (BASE, JOBS)))

def test_observation_categories_and_ungranted_types_are_not_queried():
    c = EpicFHIRClient(BASE, profile=profile())
    calls = []
    def search(t, params):
        calls.append((t, params))
        return iter([{'resourceType': 'Patient', 'id': 'p'}] if t == 'Patient' else [])
    with patch.object(c, 'search', side_effect=search):
        assert c.patient_history('p') == [{'resourceType': 'Patient', 'id': 'p'}]
    assert [(t, v.get('category')) for t,v in calls] == [('Patient', None), ('Observation', 'laboratory'), ('Observation', 'vital-signs')]


def test_error_files_are_bounded_inspected_but_never_silently_dropped():
    c = client()
    manifest = {'output': [], 'error': [{'type': 'OperationOutcome', 'url': JOBS + '/owned/errors'}]}
    payload = b'{"resourceType":"OperationOutcome","issue":[{"severity":"warning","code":"not-supported","diagnostics":"synthetic private detail"}]}\n'
    r = response(200); r.iter_content.return_value = iter([payload])
    c._owned_jobs.add(JOBS + '/owned')
    with patch('src.clinloop_engine.bulk_fhir.BulkFHIRClient.wait', return_value=manifest), patch.object(c, '_request', return_value=r):
        with pytest.raises(FHIRSyncError, match='reported incomplete'):
            c.wait(JOBS + '/owned')
    assert c.error_ledger[0]['issues'] == 1
    assert 'synthetic private detail' not in json.dumps(c.error_ledger)

@pytest.mark.parametrize('extra', [{'link': [{'relation': 'next', 'url': JOBS + '/page2'}]}, {'error': [{}]}, {'output': [{}] * 41}])
def test_pagination_malformed_errors_and_file_budget_refuse(extra):
    c = client(); c._owned_jobs.add(JOBS + '/owned')
    with patch('src.clinloop_engine.bulk_fhir.BulkFHIRClient.wait', return_value={'output': [], **extra}), patch.object(c, '_request') as req:
        with pytest.raises(FHIRSyncError): c.wait(JOBS + '/owned')
        req.assert_not_called()


def test_budget_defaults_frozen_before_live():
    c = client()
    assert (c.max_files, c.max_bytes, c.max_resources, c.max_patients, c.max_wait_seconds) == (40, 32*1024*1024, 5000, 20, 180)

@pytest.mark.parametrize('scope,expected', [(None, None), ('system/Patient.read system/Observation.read', ('system/Patient.read', 'system/Observation.read')), ('', ())])
def test_auth_retains_returned_grants_without_inference(scope, expected):
    from src.clinloop_engine.smart_auth import SMARTBackendAuth
    auth = SMARTBackendAuth(BASE, 'synthetic', client_secret='synthetic', token_url='https://ehr.invalid/token')
    body = {'access_token': 'synthetic-token', 'expires_in': 300}
    if scope is not None: body['scope'] = scope
    r = response(200); r.json.return_value = body
    with patch.object(auth.http, 'post', return_value=r): auth.token()
    assert auth.granted_scopes == expected
    auth.invalidate()
    assert auth.granted_scopes is None

def test_elapsed_budget_includes_streaming_after_polling():
    import time
    c = client(); c._run_started = time.monotonic() - 181
    with patch('src.clinloop_engine.bulk_fhir.BulkFHIRClient.download', return_value=iter([{'resourceType':'Patient','id':'p'}])):
        with pytest.raises(FHIRSyncError, match='elapsed'):
            list(c.download({'output': []}))


def test_strict_66_character_identifiers_are_never_rewritten():
    c = client(); c._owned_jobs.add(JOBS + '/owned')
    r = response(200)
    r.iter_content.return_value = iter([(json.dumps({'resourceType':'Observation','id':'x'*66,'subject':{'reference':'Patient/p'}})+'\n').encode()])
    with patch.object(c, '_request', return_value=r):
        with pytest.raises(FHIRSyncError, match='invalid or unexpected'):
            list(c.download({'requiresAccessToken':True, 'output':[{'type':'Observation','url':JOBS+'/owned/file'}]}))


def test_real_local_http_export_33files_owned_cleanup_and_no_since():
    """Exercise real inherited transport, NDJSON staging and cleanup on localhost."""
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from urllib.parse import urlsplit, parse_qs
    from src.clinloop_engine.loop_store import LoopStore
    seen = []
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args): pass
        def send(self, code, body=b'', **headers):
            self.send_response(code)
            for key, value in headers.items(): self.send_header(key, value)
            self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
        def do_DELETE(self):
            seen.append(('DELETE', self.path)); self.send(202)
        def do_GET(self):
            seen.append(('GET', self.path))
            path = urlsplit(self.path).path
            if path.endswith('/$export'):
                assert '_since' not in parse_qs(urlsplit(self.path).query)
                self.send(202, **{'Content-Location': jobs + '/owned'})
            elif path.endswith('/BulkRequest/owned'):
                manifest = {'transactionTime':'2026-12-03T00:00:00Z','requiresAccessToken':True,
                    'output':[{'type':'Patient','url':jobs+'/owned/file'+str(i)} for i in range(33)],'error':[]}
                self.send(200, json.dumps(manifest).encode())
            else:
                self.send(200, b'{"resourceType":"Patient","id":"synthetic"}\n')
    server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
    base = f'http://127.0.0.1:{server.server_port}/api/FHIR/R4'
    jobs = f'http://127.0.0.1:{server.server_port}/api/FHIR/BulkRequest'
    store = LoopStore(source_identity=SourceIdentity('research','epic',(base,jobs)))
    try:
        c = EpicBulkFHIRClient(base, profile=profile(), group_id='synthetic', bulk_request_base=jobs,
            source_identity=SourceIdentity('research','epic',(base,jobs)))
        c.bind(store)
        with c.staged_changes('2026-01-01T00:00:00Z') as staged:
            assert staged.patients == {'synthetic'}
            assert store.mirror_size() == 0
        assert seen[-1] == ('DELETE','/api/FHIR/BulkRequest/owned')
        assert len([url for method,url in seen if '/file' in url]) == 33
        assert store.mirror_size() == 0
    finally:
        server.shutdown(); server.server_close(); thread.join()


def test_direct_download_cannot_bypass_owned_manifest_binding():
    c = client()
    with patch.object(c, '_request') as req:
        with pytest.raises(FHIRSyncError, match='owned'):
            list(c.download({'output':[{'type':'Patient','url':JOBS+'/foreign/file'}]}))
        req.assert_not_called()


def test_direct_download_refuses_unnegotiated_type():
    c=client();c._owned_jobs.add(JOBS+'/owned')
    with patch.object(c,'_request') as req:
        with pytest.raises(FHIRSyncError,match='negotiated'):
            list(c.download({'output':[{'type':'ImagingStudy','url':JOBS+'/owned/file'}]}))
        req.assert_not_called()

@pytest.mark.parametrize('bad',[None,{},'epic'])
def test_search_requires_typed_profile(bad):
    with pytest.raises(FHIRSyncError):EpicFHIRClient(BASE,profile=bad)


def test_search_refuses_empty_negotiated_profile():
    with pytest.raises(FHIRSyncError):EpicFHIRClient(BASE,profile=profile(grants=''))

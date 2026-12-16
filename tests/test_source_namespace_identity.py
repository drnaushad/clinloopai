"""Synthetic trusted-source contract; not demographic matching or authorization."""
from copy import deepcopy
from datetime import datetime
import json
import sqlite3
import pytest
from src.clinloop_engine.source_identity import SourceIdentity, source_from_env
from src.clinloop_engine.fhir_ingest import resolved_resources, bundle_to_events
from src.clinloop_engine.loop_detector import hospital_detector
from src.clinloop_engine.loop_store import LoopStore
from src.clinloop_engine.temporal_hypergraph import DynamicTemporalHypergraph

A = SourceIdentity('synthetic-a', 'ehr', ('https://a.synthetic.invalid/fhir', 'https://alias-a.synthetic.invalid/r4'))
B = SourceIdentity('synthetic-b', 'ehr', ('https://b.synthetic.invalid/fhir',))
NOW = datetime(2026, 2, 20)


def records(base=None, patient='1001', completed=True, version='1'):
    prefix = base + '/' if base else ''
    rows = [{'resourceType': 'Patient', 'id': patient},
            {'resourceType': 'Observation', 'id': 'same-report', 'status': 'final',
             'meta': {'versionId': version}, 'subject': {'reference': prefix + 'Patient/' + patient},
             'effectiveDateTime': '2026-01-01T00:00:00Z', 'code': {'text': 'FIT'},
             'valueCodeableConcept': {'text': 'positive'}}]
    if completed:
        rows.append({'resourceType': 'Procedure', 'id': 'same-procedure', 'status': 'completed',
                     'subject': {'reference': prefix + 'Patient/' + patient},
                     'performedDateTime': '2026-01-10T00:00:00Z', 'code': {'text': 'colonoscopy'}})
    return {'resourceType': 'Bundle', 'type': 'collection', 'entry': [
        {'fullUrl': prefix + r['resourceType'] + '/' + r['id'], 'resource': r} for r in rows]}


def detections(data, identity):
    events, _ = bundle_to_events(data, evaluation_time=NOW, source_identity=identity)
    return hospital_detector(NOW).process_patient('synthetic', '1001', events['1001'])


@pytest.mark.parametrize('endpoint', [None, *A.endpoints])
def test_approved_endpoint_aliases_and_relative_refs_preserve_same_source(endpoint):
    data = records(endpoint); original = deepcopy(data)
    resources = resolved_resources(data, source_identity=A)
    assert data == original
    assert resources[1]['subject']['reference'] == 'Patient/1001'
    rows = detections(data, A)
    assert any(d.rule_id == 'R017' and d.loop_status == 'closed' for d in rows)
    assert all(d.source_namespace == A.key for d in rows)


def test_different_hospitals_same_ids_separate_databases_and_cross_write_refused(tmp_path):
    sa = LoopStore(str(tmp_path/'a.db'), source_identity=A)
    sb = LoopStore(str(tmp_path/'b.db'), source_identity=B)
    da = detections(records(completed=False), A)
    db = detections(records(), B)
    sa.upsert_detections(da); sb.upsert_detections(db)
    before = sa.worklist(include_inactive=True)
    with pytest.raises(ValueError): sa.upsert_detections(db)
    assert sa.worklist(include_inactive=True) == before
    assert sa.worklist() and not sb.worklist()
    assert sa.worklist()[0]['source_namespace'] == A.key
    assert sa.verify_audit_chain() and sb.verify_audit_chain()


def test_rebinding_or_unconfigured_reopening_of_bound_database_refused(tmp_path):
    path = str(tmp_path/'bound.db')
    store = LoopStore(path, source_identity=A)
    store.save_snapshot('1001', resolved_resources(records(), source_identity=A))
    for wrong in (B, None):
        with pytest.raises(ValueError): LoopStore(path, source_identity=wrong)
    recovered = LoopStore(path, source_identity=A)
    assert recovered.snapshot('1001') == store.snapshot('1001')


def test_unknown_legacy_provenance_not_silently_assigned(tmp_path):
    path = str(tmp_path/'legacy.db'); old = LoopStore(path)
    old.save_snapshot('1001', resolved_resources(records()))
    old.record_audit('synthetic', 'system', 'old-event', None, {})
    before = list(old._db.iterdump())
    with pytest.raises(ValueError): LoopStore(path, source_identity=A)
    assert list(old._db.iterdump()) == before
    assert LoopStore(path).snapshot('1001')
    assert old.verify_audit_chain()


@pytest.mark.parametrize('field', ['subject', 'basedOn', 'specimen', 'focus'])
def test_external_reference_cannot_select_another_source(field):
    data = records(); target = {'reference': B.endpoints[0] + '/Patient/1001'}
    data['entry'][1]['resource'][field] = target if field == 'subject' else [target]
    with pytest.raises(ValueError): resolved_resources(data, source_identity=A)


def test_conflicting_subject_fields_not_silently_prioritized():
    data = records(); data['entry'][1]['resource']['patient'] = {'reference':'Patient/1002'}
    with pytest.raises(ValueError): resolved_resources(data, source_identity=A)


def test_graph_refuses_mixed_namespaces_before_mutating():
    a, _ = bundle_to_events(records(completed=False), source_identity=A)
    b, _ = bundle_to_events(records(), source_identity=B)
    graph = DynamicTemporalHypergraph(NOW); graph.build_from_patient_trajectory(a['1001'])
    previous = graph.nodes
    with pytest.raises(ValueError): graph.build_from_patient_trajectory(a['1001'] + b['1001'])
    assert graph.nodes is previous


def test_repeated_and_amended_original_versions_are_retained(tmp_path):
    store = LoopStore(str(tmp_path/'source.db'), source_identity=A)
    data = records(A.endpoints[0]); store.record_source_resources(data)
    store.record_source_resources(deepcopy(data))
    corrected = records(A.endpoints[1], version='2')
    corrected['entry'][1]['resource']['status'] = 'corrected'
    store.record_source_resources(corrected)
    originals = store.source_resources()
    assert len(originals) == 6  # exact envelope retained; 3 resources per endpoint/version import
    assert {row['version_id'] for row in originals if row['resource_type']=='Observation'} == {'1','2'}
    assert any(row['resource']['subject']['reference'].startswith(A.endpoints[0])
               for row in originals if row['resource_type']=='Observation')


def test_snapshot_wrong_patient_and_foreign_source_are_atomic_refusals():
    store = LoopStore(source_identity=A)
    valid = resolved_resources(records(completed=False), source_identity=A)
    store.save_snapshot('1001', valid)
    for bad in (resolved_resources(records(patient='1002'), source_identity=A),
                [e['resource'] for e in records(B.endpoints[0])['entry']]):
        with pytest.raises(ValueError): store.save_snapshot('1001', bad)
        assert store.snapshot('1001') == valid


def test_namespace_not_inferred_from_urls_or_partial_environment(monkeypatch):
    for k in ('CLINLOOP_INSTITUTION_ID','CLINLOOP_SOURCE_ID','CLINLOOP_SOURCE_ENDPOINTS'):
        monkeypatch.delenv(k, raising=False)
    assert source_from_env() is None
    with pytest.raises(ValueError): source_from_env(required=True)
    monkeypatch.setenv('CLINLOOP_SOURCE_ID','synthetic-ehr')
    with pytest.raises(ValueError): source_from_env()


@pytest.mark.parametrize('url', ['http://a.synthetic.invalid/fhir',
                                 'https://a.synthetic.invalid/fhir/../other',
                                 'https://user:password@a.synthetic.invalid/fhir',
                                 'https://a.synthetic.invalid/fhir?x=1'])
def test_unsafe_endpoint_configuration_refused(url):
    with pytest.raises(ValueError): SourceIdentity('a', 'ehr', (url,))


@pytest.mark.parametrize('reference', ['HTTPS://b.synthetic.invalid/fhir/Patient/1001',
                                     'ftp://b.synthetic.invalid/fhir/Patient/1001',
                                     '/other/Patient/1001',
                                     'https://a.synthetic.invalid/fhir-evil/Patient/1001'])
def test_nonlocal_or_disguised_patient_reference_cannot_become_same_local_id(reference):
    data=records();data['entry'][-1]['resource']['subject']['reference']=reference
    try:
        output,_=bundle_to_events(data,source_identity=A,evaluation_time=NOW)
    except ValueError:
        return
    rows=hospital_detector(NOW).process_patient('synthetic','1001',output.get('1001',[]))
    assert rows and all(d.loop_status!='closed' for d in rows if d.rule_id=='R017')


def test_history_reference_keeps_version_and_logical_patient_identity():
    data=records(A.endpoints[0])
    data['entry'][1]['resource']['subject']['reference'] += '/_history/2'
    resources=resolved_resources(data,source_identity=A)
    assert resources[1]['subject']['reference']=='Patient/1001/_history/2'
    assert data['entry'][1]['resource']['subject']['reference'].startswith(A.endpoints[0])
    assert any(d.rule_id=='R017' and d.loop_status=='closed' for d in detections(data,A))


def test_namespace_policy_is_bound_to_clinical_review_and_rule_fingerprints(tmp_path):
    from src.clinloop_engine import governance
    from src.clinloop_engine.clinical_ontology import OBLIGATION_RULES
    from unittest.mock import patch
    rule = next(r for r in OBLIGATION_RULES if r.rule_id == 'R017')
    original = governance._cached
    before = governance.rule_fingerprint(rule)
    def changed(kind, path, load):
        return 'changed-source-identity-policy' if path.endswith('source_identity.py') else original(kind,path,load)
    with patch.object(governance, '_cached', side_effect=changed):
        assert governance.rule_fingerprint(rule) != before


def test_even_empty_legacy_database_cannot_be_bound_under_an_open_unscoped_connection(tmp_path):
    path=str(tmp_path/'legacy-empty.db'); old=LoopStore(path)
    with pytest.raises(ValueError):LoopStore(path,source_identity=A)
    assert not old.worklist()


def test_same_host_different_endpoint_paths_are_not_one_source_without_approval():
    data=records('https://a.synthetic.invalid/fhir')
    data['entry'][-1]['resource']['subject']['reference']='https://a.synthetic.invalid/another-hospital/fhir/Patient/1001'
    with pytest.raises(ValueError):bundle_to_events(data,source_identity=A)


def test_appointment_with_multiple_patient_actors_is_not_bound_to_first_actor():
    appointment={'resourceType':'Appointment','id':'appointment','status':'booked',
                 'participant':[{'actor':{'reference':'Patient/1001'}},
                                {'actor':{'reference':'Patient/1002'}}]}
    with pytest.raises(ValueError):resolved_resources([appointment],source_identity=A)


def test_graph_identity_validation_preserves_existing_list_only_contract():
    events,_=bundle_to_events(records(),source_identity=A)
    graph=DynamicTemporalHypergraph(NOW)
    graph.build_from_patient_trajectory(events['1001'])
    previous=graph.nodes
    with pytest.raises(ValueError):graph.build_from_patient_trajectory(iter(events['1001']))
    assert graph.nodes is previous


def test_single_export_file_resolves_bundle_aliases_before_losing_envelope(tmp_path):
    from src.clinloop_engine.fhir_folder import load_resources
    data=records();data['entry'][0]['fullUrl']='urn:uuid:synthetic-patient'
    for e in data['entry'][1:]:e['resource']['subject']['reference']='urn:uuid:synthetic-patient'
    path=tmp_path/'synthetic.json';path.write_text(json.dumps(data))
    resources=load_resources(str(path))
    assert resources[1]['subject']['reference']=='Patient/1001'

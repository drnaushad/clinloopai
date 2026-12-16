"""Independent synthetic adversarial assertions, frozen before fixes.

Expected clinical statement semantics are authored directly. These tests do not
assert clinical accuracy, biological identity, completeness, or closure authority.
"""
from copy import deepcopy

import pytest

from src.clinloop_engine.breast_extraction import extract_report
from src.clinloop_engine.breast_fhir import extract_fhir
from src.clinloop_engine.clinical_identity import (
    DocumentIdentity, DocumentRevision, PatientIdentity, SourceReference,
)
from src.clinloop_engine.source_identity import SourceIdentity

SOURCE = SourceIdentity('synthetic-adversarial', 'ehr', ('https://synthetic.invalid/fhir',))


def extract(text):
    patient = PatientIdentity(SOURCE, 'p')
    return extract_report(DocumentRevision(DocumentIdentity(SourceReference(patient, 'Report/r')), '1', text))


@pytest.mark.parametrize('text', [
    'Left breast mass A 10 mm. No FNA is recommended for mass A.',
    'Left breast mass A 10 mm. No core needle biopsy is recommended for mass A.',
])
def test_negation_applies_to_each_sampling_procedure(text):
    result = extract(text)
    assert result.actions[0].assertion == 'negated'
    assert not result.obligations


def test_active_recommendation_is_preserved_when_performance_has_not_occurred():
    result = extract('Left breast mass A 10 mm. Biopsy of mass A is recommended but not performed.')
    assert any(action.assertion == 'recommended' for action in result.actions)
    assert len(result.obligations) == 1
    assert not any(action.assertion == 'completed' for action in result.actions)


def test_future_scheduled_year_does_not_imply_historical_procedure():
    result = extract('Left breast mass A 10 mm. Biopsy of mass A is scheduled in 2027.')
    assert result.actions[0].assertion == 'planned'
    assert not result.obligations


def test_report_level_overall_birads_is_not_assigned_to_individual_finding():
    result = extract('Left breast mass A 10 mm, overall BI-RADS 4.')
    assert len(result.findings) == 1
    assert result.findings[0].birads is None
    assert [assessment.value for assessment in result.report_assessments] == ['4']


def test_negated_adenopathy_does_not_negate_present_mass():
    result = extract('Left breast mass A 10 mm, no axillary adenopathy.')
    assert result.findings[0].mention.assertion == 'present'


def test_both_targets_cannot_ignore_contradictory_target_side():
    result = extract('Left breast mass A 10 mm. Left breast mass B 12 mm. '
                     'Biopsy of both masses is recommended for a right breast lesion.')
    assert not result.actions[0].finding_ids
    assert all(group.assignment == 'unresolved' for group in result.groups)


def test_alternative_targets_are_not_converted_into_conjunctive_target_assignment():
    result = extract('Left breast mass A 10 mm. Left breast mass B 12 mm. '
                     'Biopsy of mass A or mass B is recommended.')
    assert not result.actions[0].finding_ids
    assert result.obligations[0].coverage.mode == 'unresolved_group'


def test_explicitly_absent_target_and_recommendation_remain_conflicting():
    result = extract('No left breast mass A is present. Biopsy of mass A is recommended.')
    assert not result.actions[0].finding_ids
    assert result.obligations[0].coverage.mode == 'unresolved_group'


def resource(typ, identifier, **fields):
    return {'resourceType': typ, 'id': identifier, 'subject': {'reference': 'Patient/p'}, **fields}


def test_duplicate_opaque_fullurl_is_rejected_before_reference_resolution():
    bundle = {'resourceType': 'Bundle', 'type': 'collection', 'entry': [
        {'resource': resource('DiagnosticReport', 'r', result=[{'reference': 'urn:uuid:shared'}])},
        {'fullUrl': 'urn:uuid:shared', 'resource': resource('Observation', 'o1', valueString='Left breast mass A 10 mm.')},
        {'fullUrl': 'urn:uuid:shared', 'resource': resource('Observation', 'o2', valueString='Right breast mass B 12 mm.')},
    ]}
    for data in (bundle, {'resourceType': 'Bundle', 'type': 'collection', 'entry': list(reversed(deepcopy(bundle['entry'])))}):
        with pytest.raises(ValueError):
            extract_fhir(data, SOURCE, 'p')


def test_relationship_origin_preserves_resource_revision():
    bundle = {'resourceType': 'Bundle', 'entry': [
        {'resource': resource('DiagnosticReport', 'r', meta={'versionId': version},
                              basedOn=[{'reference': 'ServiceRequest/' + version}])}
        for version in ('1', '2')
    ]}
    result = extract_fhir(bundle, SOURCE, 'p')
    assert {(edge.origin.version, edge.target.reference) for edge in result.relationships} == {
        ('1', 'ServiceRequest/1'), ('2', 'ServiceRequest/2'),
    }

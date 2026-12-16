"""Independent synthetic T06 references, specified before implementation.

These references test bounded document statements, not diagnostic sensitivity,
biological lesion identity, bilingual clinical accuracy, or closure authority.
"""
import json
from pathlib import Path

import pytest

from src.clinloop_engine.breast_extraction import extract_report
from src.clinloop_engine.clinical_identity import (
    DocumentIdentity, DocumentRevision, PatientIdentity, SourceReference,
)
from src.clinloop_engine.source_identity import SourceIdentity


REFERENCE = json.loads((Path(__file__).parent / 'fixtures' / 'r018_target_extraction_v1.json').read_text())
CASES = REFERENCE['cases']
SOURCE = SourceIdentity('synthetic-t06-independent', 'ehr', ('https://t06.synthetic.invalid/fhir',))


def revision(case, *, source=SOURCE, patient_id='synthetic-patient', version=None):
    patient = PatientIdentity(source, patient_id)
    document = DocumentIdentity(SourceReference(patient, 'DiagnosticReport/' + case['id'].replace('_', '-')))
    return DocumentRevision(document, version or case.get('revision', '1'), case['text'], text_status='unknown')


def occurrence_start(text, quote, occurrence=0):
    start = -1
    for _ in range(occurrence + 1):
        start = text.index(quote, start + 1)
    return start


def covers(evidence, text, expected):
    """Allow source context around the annotated literal core, never wrong occurrence."""
    start = occurrence_start(text, expected['quote'], expected.get('occurrence', 0))
    return (evidence.start <= start and evidence.end >= start + len(expected['quote'])
            and expected['quote'] in evidence.quote)


def verify_source(evidence, rev):
    assert evidence.quote == rev.original_text[evidence.start:evidence.end]
    assert evidence.revision.id == rev.id
    assert evidence.patient == rev.patient


@pytest.mark.parametrize('case', CASES, ids=lambda case: case['id'])
def test_independent_finding_assertion_anatomy_size_and_birads_references(case):
    rev = revision(case)
    result = extract_report(rev)
    assert len(result.findings) == len(case['mentions'])
    for expected in case['mentions']:
        matches = [finding for finding in result.findings if covers(finding.mention.evidence, case['text'], expected)]
        assert len(matches) == 1, (case['id'], expected['quote'])
        finding = matches[0]
        verify_source(finding.mention.evidence, rev)
        assert finding.mention.assertion == expected['assertion']
        assert finding.mention.anatomy.laterality == expected['laterality']
        assert sorted((item.value, item.unit) for item in finding.mention.measurements) == sorted(
            (item['value'], item['unit']) for item in expected['measurements'])
        for measurement in finding.mention.measurements:
            verify_source(measurement.evidence, rev)
        if 'birads' in expected:
            assert finding.birads is not None
            assert finding.birads.value == expected['birads']
            verify_source(finding.birads.evidence, rev)
        else:
            assert finding.birads is None, 'Report-level assessment must not be redistributed to findings'


@pytest.mark.parametrize('case', CASES, ids=lambda case: case['id'])
def test_independent_action_assertions_and_target_links(case):
    rev = revision(case)
    result = extract_report(rev)
    assert len(result.actions) == len(case['actions'])
    for expected in case['actions']:
        matches = [action for action in result.actions if covers(action.evidence, case['text'], expected)]
        assert len(matches) == 1, (case['id'], expected['quote'])
        action = matches[0]
        verify_source(action.evidence, rev)
        assert action.action == expected['action']
        assert action.assertion == expected['assertion']
        expected_ids = set()
        for target in expected['finding_quotes']:
            findings = [finding for finding in result.findings if covers(finding.mention.evidence, case['text'], target)]
            assert len(findings) == 1
            expected_ids.add(findings[0].mention.id)
        assert set(action.finding_ids) == expected_ids
        if 'unresolved_group' in expected:
            assert action.group_id is not None or result.issues, 'Ambiguous target must remain explicitly unresolved'
    assert {action.evidence.id for action in result.recommendations} == {
        action.evidence.id for action in result.actions
        if action.assertion in {'recommended', 'conditional', 'uncertain'}
    }


@pytest.mark.parametrize('case', CASES, ids=lambda case: case['id'])
def test_report_assessments_groups_exact_spans_and_inactive_boundary(case):
    rev = revision(case)
    result = extract_report(rev)
    assert result.completeness == 'not_established'
    assert result.authorizes_closure is False
    assert all(item.authorizes_closure is False for item in result.obligations)
    assert sorted(item.value for item in result.report_assessments) == sorted(item['value'] for item in case['report_assessments'])
    for assessment in result.report_assessments:
        verify_source(assessment.evidence, rev)
    for expected in case['groups']:
        groups = [group for group in result.groups if covers(group.evidence, case['text'], expected)]
        assert len(groups) == 1
        group = groups[0]
        assert group.cardinality.exact == expected['exact']
        assert group.cardinality.minimum == expected['minimum']
        assert group.assignment == expected['assignment']
        assert len(group.members) == len(expected['member_quotes'])
        verify_source(group.evidence, rev)
    for finding in result.findings:
        for evidence in (finding.clock, finding.quadrant):
            if evidence is not None:
                verify_source(evidence, rev)
    if case.get('mention_equivalence') == 'unresolved':
        assert len({finding.mention.id for finding in result.findings}) == 2
        assert result.issues, 'Repeated section mentions do not prove biological sameness or distinctness'


def test_repeated_import_is_deterministic_but_revision_patient_and_source_do_not_alias():
    case = CASES[0]
    first = extract_report(revision(case))
    repeated = extract_report(revision(case))
    assert first.to_dict() == repeated.to_dict()
    different_revision = extract_report(revision(case, version='2'))
    different_patient = extract_report(revision(case, patient_id='synthetic-other'))
    other_source = SourceIdentity('synthetic-t06-other', 'ehr', ('https://other.synthetic.invalid/fhir',))
    different_source = extract_report(revision(case, source=other_source))
    original_ids = {finding.mention.id for finding in first.findings}
    for result in (different_revision, different_patient, different_source):
        assert original_ids.isdisjoint(finding.mention.id for finding in result.findings)
        assert result.authorizes_closure is False


def test_bilingual_reference_pairs_are_semantically_matched_without_claiming_clinical_accuracy():
    """Reference integrity only: no extractor-derived labels enter this check."""
    pairs = {}
    for case in CASES:
        pairs.setdefault(case['pair_id'], []).append(case)
    assert len(CASES) == 32
    assert len(set(family for case in CASES for family in case['families'])) >= 22
    for pair in pairs.values():
        assert {case['language'] for case in pair} == {'en', 'ko'}
        en, ko = sorted(pair, key=lambda case: case['language'])
        assert en['physical_target_count'] == ko['physical_target_count']
        assert [(m['assertion'], m['laterality'], m['measurements'], m.get('birads')) for m in en['mentions']] == [
            (m['assertion'], m['laterality'], m['measurements'], m.get('birads')) for m in ko['mentions']]
        assert [(a['action'], a['assertion'], len(a['finding_quotes'])) for a in en['actions']] == [
            (a['action'], a['assertion'], len(a['finding_quotes'])) for a in ko['actions']]
        for case in pair:
            for item in case['mentions'] + case['actions'] + case['groups'] + case['report_assessments']:
                assert item['quote'] in case['text']

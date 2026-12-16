"""Independent T21 acceptance frozen before implementation; synthetic only.

Contract negotiated from T21/T12/T13, not implementation. Algebraic rare-event
oracles use no scipy. References/reviewer labels are simulated declarations.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

import pytest

from src.validation.clinical_study import (
    blinded_packet, validate_design, study_gate, dry_run, rare_event_upper, silent_projection,
)
from src.validation.reference_integrity import freeze_reference, freeze_predictions, evaluate_reference


FIXTURE = Path(__file__).parent / 'fixtures/t13_reference_integrity_reference.json'
ARMS = ('rules-only', 'llm-only', 'hybrid', 'graph-verified')


def inputs():
    original = json.loads(FIXTURE.read_text())
    packet = original['packet']
    documents = {d['id']: d for d in packet['documents']}
    metadata = {}
    for case in packet['cases']:
        month = '01' if case['partition'] == 'development' else '03'
        metadata[case['id']] = {'start': f'2026-{month}-10T00:00:00Z',
            'end': f'2026-{month}-11T00:00:00Z',
            'site': documents[case['document_ids'][0]]['site'], 'patient_group': case['patient_group']}
    design = {'schema_version': 1, 'partition': 'development',
        'partition_axes': ['patient', 'document', 'site', 'temporal'],
        'case_metadata': metadata,
        'windows': {'development': {'start': '2026-01-01T00:00:00Z', 'end': '2026-01-31T23:59:59Z'},
                    'evaluation': {'start': '2026-03-01T00:00:00Z', 'end': '2026-03-31T23:59:59Z'}},
        'arm_labels': {'rules-only': 'rules', 'llm-only': 'mock', 'hybrid': 'mock', 'graph-verified': 'mock'}}
    arms = {name: deepcopy(original['arms']['baseline' if name == 'rules-only' else 'candidate']) for name in ARMS}
    manifest = freeze_reference(packet)
    return packet, manifest, arms, freeze_predictions(arms, manifest), design


def assert_no_authority(result):
    assert result['real_enrollment_authorized'] is False
    assert result['clinical_metrics_authorized'] is False


def test_blinded_packet_has_full_sources_but_no_truth_or_other_reviews():
    packet, *_ = inputs()
    case = packet['cases'][0]
    original = deepcopy(packet)
    reviewer = case['annotations'][0]['reviewer_id']
    result = blinded_packet(packet, case['id'], reviewer)
    serialized = json.dumps(result, ensure_ascii=False)
    for document in packet['documents']:
        if document['id'] in case['document_ids']:
            assert document['text'] in serialized.replace('\\n', '\n')
    def inspect(value):
        if isinstance(value, dict):
            assert not set(value) & {'reference', 'evidence', 'annotations', 'adjudication', 'predictions'}
            for child in value.values(): inspect(child)
        elif isinstance(value, list):
            for child in value: inspect(child)
    inspect(result)
    assert case['annotations'][1]['reviewer_id'] not in serialized
    assert case['adjudication']['reviewer_id'] not in serialized
    assert packet == original


@pytest.mark.parametrize('reviewer', ['', 'unassigned-person', 'synthetic_adjudicator'])
def test_blinding_does_not_invent_reviewer_assignment(reviewer):
    packet, *_ = inputs()
    with pytest.raises(ValueError): blinded_packet(packet, packet['cases'][0]['id'], reviewer)


def test_valid_design_and_dry_run_reuse_exact_t13_estimands():
    packet, manifest, arms, commitment, design = inputs()
    original = deepcopy((packet, manifest, arms, commitment, design))
    validate_design(packet, manifest, design)
    result = dry_run(packet, manifest, arms, commitment, design, reps=20, seed=42)
    expected = evaluate_reference(packet, manifest, arms, commitment, reps=20, seed=42)
    assert result['available'] is True
    assert result['evaluation'] == expected
    assert result['execution'] == design['arm_labels']
    assert_no_authority(result)
    # Seven all-eligible cases, including complete negative/incomplete source.
    assert result['evaluation']['metrics']['arms']['rules-only']['denominators']['eligible_cases'] == 7
    assert result['evaluation']['metrics']['arms']['rules-only']['metrics']['fn'] == 1
    assert result['evaluation']['metrics']['arms']['llm-only']['metrics']['fn'] == 4
    assert (packet, manifest, arms, commitment, design) == original


@pytest.mark.parametrize('field', ['start', 'end', 'site', 'patient_group'])
def test_case_metadata_is_exhaustive_and_matches_each_case(field):
    packet, manifest, _, _, design = inputs()
    del design['case_metadata'][packet['cases'][0]['id']][field]
    with pytest.raises(ValueError): validate_design(packet, manifest, design)


@pytest.mark.parametrize('mutation', ['missing_case', 'extra_case', 'wrong_site', 'wrong_patient',
    'naive_date', 'invalid_calendar', 'backwards_case', 'outside_window', 'overlapping_windows',
    'touching_windows', 'backwards_window', 'missing_temporal', 'missing_site', 'unknown_axis',
    'future_partition', 'truthy_schema_bool', 'manifest_tamper', 'source_tamper'])
def test_design_rejects_temporal_leakage_missing_metadata_and_stale_integrity(mutation):
    packet, manifest, _, _, design = inputs()
    cid = packet['cases'][0]['id']; meta = design['case_metadata'][cid]
    if mutation == 'missing_case': design['case_metadata'].pop(cid)
    elif mutation == 'extra_case': design['case_metadata']['unknown'] = deepcopy(meta)
    elif mutation == 'wrong_site': meta['site'] = 'different-site'
    elif mutation == 'wrong_patient': meta['patient_group'] = 'different-patient'
    elif mutation == 'naive_date': meta['start'] = '2026-01-10T00:00:00'
    elif mutation == 'invalid_calendar': meta['start'] = '2026-02-30T00:00:00Z'
    elif mutation == 'backwards_case': meta['start'], meta['end'] = meta['end'], meta['start']
    elif mutation == 'outside_window': meta['end'] = '2026-02-01T00:00:00Z'
    elif mutation == 'overlapping_windows': design['windows']['evaluation']['start'] = '2026-01-20T00:00:00Z'
    elif mutation == 'touching_windows': design['windows']['evaluation']['start'] = design['windows']['development']['end']
    elif mutation == 'backwards_window': design['windows']['development']['start'] = '2026-02-01T00:00:00Z'
    elif mutation == 'missing_temporal': design['partition_axes'].remove('temporal')
    elif mutation == 'missing_site': design['partition_axes'].remove('site')
    elif mutation == 'unknown_axis': design['partition_axes'].append('invented')
    elif mutation == 'future_partition': design['partition'] = 'clinical'
    elif mutation == 'truthy_schema_bool': design['schema_version'] = True
    elif mutation == 'manifest_tamper': manifest['packet_sha256'] = '0' * 64
    elif mutation == 'source_tamper': packet['documents'][0]['text'] += 'changed'
    with pytest.raises(ValueError): validate_design(packet, manifest, design)


def test_case_dates_are_compared_as_instants_not_lexical_strings():
    packet, manifest, _, _, design = inputs()
    cid = packet['cases'][0]['id']
    # Equivalent UTC range, written in +09:00.
    design['case_metadata'][cid].update(start='2026-01-10T09:00:00+09:00', end='2026-01-11T09:00:00+09:00')
    validate_design(packet, manifest, design)


@pytest.mark.parametrize('mutation', ['pending_reference', 'stale_prediction', 'foreign_case', 'unknown_arm'])
def test_dry_run_does_not_bypass_t13_gates(mutation):
    packet, manifest, arms, commitment, design = inputs()
    if mutation == 'pending_reference':
        packet['cases'][0]['adjudication']['state'] = 'pending'
        manifest = freeze_reference(packet); commitment = freeze_predictions(arms, manifest)
    elif mutation == 'stale_prediction': arms['hybrid'].clear()
    elif mutation == 'foreign_case':
        arms['hybrid']['not-eligible'] = {'status': 'unrun', 'instances': []}
        commitment = freeze_predictions(arms, manifest)
    else:
        arms['invented'] = {}; commitment = freeze_predictions(arms, manifest)
    with pytest.raises(ValueError): dry_run(packet, manifest, arms, commitment, design, reps=20)


def test_missing_arm_and_case_retain_denominators_and_unrun_status():
    packet, manifest, arms, _, design = inputs()
    del arms['llm-only']; del arms['hybrid']['case_ko_positive']
    commitment = freeze_predictions(arms, manifest)
    result = dry_run(packet, manifest, arms, commitment, design, reps=20)
    scored = result['evaluation']['metrics']['arms']
    assert set(scored) == set(ARMS)
    assert all(a['denominators']['eligible_cases'] == 7 for a in scored.values())
    assert scored['llm-only']['processing_coverage']['unrun'] == 7
    assert scored['hybrid']['processing_coverage']['unrun'] >= 1
    assert scored['llm-only']['metrics']['tp'] == 0


def test_actual_execution_label_never_becomes_mock_performance():
    packet, manifest, arms, commitment, design = inputs()
    design['arm_labels']['llm-only'] = 'actual'
    result = dry_run(packet, manifest, arms, commitment, design, reps=20)
    assert result['available'] is False
    assert result['reason'] == 'actual_inference_unqualified'
    assert_no_authority(result)


@pytest.mark.parametrize('evidence', [{}, {'approved': True}, {'qualified_reviewers': ['doctor-a', 'doctor-b'],
    'ethics_approved': True, 'site_approved': True, 'statistician_approved': True,
    'identity_authenticated': True, 'study_authorization': 'approved'}])
def test_caller_asserted_approvals_cannot_enable_real_study(evidence):
    result = study_gate('a' * 64, evidence)
    assert result['available'] is False
    assert result['reason'] == 'external_authority_unverified'
    assert_no_authority(result)


@pytest.mark.parametrize('pin,evidence', [('', {}), ('A' * 64, {}), ('a' * 63, {}), ('a' * 64, [])])
def test_malformed_release_pin_or_evidence_is_refused(pin, evidence):
    with pytest.raises(ValueError): study_gate(pin, evidence)


@pytest.mark.parametrize('events,trials,expected', [(0, 10, 1 - .05 ** .1), (1, 2, math.sqrt(.95)), (2, 2, 1.0)])
def test_exact_one_sided_rare_event_bound_handcomputed(events, trials, expected):
    result = rare_event_upper(events, trials, alpha=.05, independent=True)
    assert result['available'] is True
    assert result['upper'] == pytest.approx(expected, abs=1e-10)


@pytest.mark.parametrize('events,trials,independent', [(0, 0, True), (0, 100, False), (1, 10, False)])
def test_rare_bound_unavailable_without_independent_bernoulli_units(events, trials, independent):
    result = rare_event_upper(events, trials, independent=independent)
    assert result['available'] is False
    assert result['upper'] is None


@pytest.mark.parametrize('events,trials,alpha', [(True, 10, .05), (0, True, .05), (1.0, 10, .05),
    (-1, 10, .05), (11, 10, .05), (0, -1, .05), (0, 10, 0), (0, 10, 1),
    (0, 10, float('nan')), (0, 10, float('inf')), (0, 10, True)])
def test_invalid_rare_event_inputs_never_emit_numeric_safety_bound(events, trials, alpha):
    with pytest.raises(ValueError): rare_event_upper(events, trials, alpha=alpha, independent=True)


def referral():
    return {'recipient': 'synthetic usual-care team', 'contacted_at': '2026-01-10T12:00:00Z',
        'channel': 'documented existing telephone route', 'existing_care_route': 'site-approved synthetic route',
        'human_reviewer': 'synthetic clinician', 'synthetic_only': True}


@pytest.mark.parametrize('surface', ['routes', 'jobs', 'cards', 'actions', 'outreach', 'export', 'graph', 'cache', 'worker'])
@pytest.mark.parametrize('urgent', [False, True])
def test_silent_patient_channels_never_activate_even_with_complete_referral(surface, urgent):
    result = silent_projection(surface, urgent=urgent, referral=referral())
    assert result['allowed'] is False
    assert result['patient_disclosure'] is False
    assert result['send_authorized'] is False


def test_urgent_review_is_documentation_only_and_no_send():
    result = silent_projection('review', urgent=True, referral=referral())
    assert result['allowed'] is True
    assert result['patient_disclosure'] is False
    assert result['send_authorized'] is False


@pytest.mark.parametrize('field', list(referral()))
def test_urgent_review_requires_complete_existing_care_referral(field):
    value = referral(); value.pop(field)
    with pytest.raises(ValueError): silent_projection('review', urgent=True, referral=value)


@pytest.mark.parametrize('mutation', ['naive_date', 'not_synthetic', 'empty_recipient', 'unknown_field'])
def test_urgent_referral_metadata_is_not_a_boolean_bypass(mutation):
    value = referral()
    if mutation == 'naive_date': value['contacted_at'] = '2026-01-10T12:00:00'
    elif mutation == 'not_synthetic': value['synthetic_only'] = False
    elif mutation == 'empty_recipient': value['recipient'] = ' '
    else: value['send_now'] = True
    with pytest.raises(ValueError): silent_projection('review', urgent=True, referral=value)


def test_unknown_disclosure_surface_is_not_silently_allowed():
    with pytest.raises(ValueError): silent_projection('new-patient-alert')

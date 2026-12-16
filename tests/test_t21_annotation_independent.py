"""Independent additive T21 submission and partition counterexamples.

The original preimplementation packet stays byte-for-byte frozen.
"""
from copy import deepcopy
import json

import pytest

from tests.test_t21_independent import inputs
from src.validation.clinical_study import annotation_record, adjudication_form, validate_design
from src.validation.reference_integrity import freeze_reference


def submissions():
    packet, *_ = inputs()
    case = packet['cases'][0]
    one = deepcopy(case['reference'])
    two = deepcopy(one); two['instances'] = []
    records = [annotation_record(packet, case['id'], case['annotations'][0]['reviewer_id'], one, case['evidence']),
               annotation_record(packet, case['id'], case['annotations'][1]['reviewer_id'], two, {})]
    return packet, case, records


def test_divergent_original_submissions_survive_adjudication_without_automatic_decision():
    packet, case, records = submissions()
    original = deepcopy((packet, records))
    form = adjudication_form(packet, case['id'], case['adjudication']['reviewer_id'], records)
    assert form['resolved'] is False and form['decision'] is None
    assert form['clinical_use_authorized'] is False
    assert form['prediction_blinded'] is True
    assert len(form['candidates']) == 2
    assert {len(c['labels']['instances']) for c in form['candidates']} == {0, 1}
    assert {c['submission_sha256'] for c in form['candidates']} == {r['sha256'] for r in records}
    encoded = json.dumps(form)
    assert all(a['reviewer_id'] not in encoded for a in case['annotations'])
    assert (packet, records) == original


def test_agreement_does_not_automatically_resolve_or_supply_adjudicator_decision():
    packet, case, records = submissions()
    records[1] = annotation_record(packet, case['id'], case['annotations'][1]['reviewer_id'],
                                   case['reference'], case['evidence'])
    form = adjudication_form(packet, case['id'], case['adjudication']['reviewer_id'], records)
    assert form['resolved'] is False and form['decision'] is None


@pytest.mark.parametrize('mutation', ['labels', 'anchors', 'record_digest', 'packet_digest', 'reviewer', 'extra_record_key'])
def test_adjudication_refuses_tampered_submission(mutation):
    packet, case, records = submissions()
    if mutation == 'labels': records[0]['labels']['instances'] = []
    elif mutation == 'anchors': records[0]['source_anchors'][next(iter(records[0]['source_anchors']))][0]['quote'] = 'invented'
    elif mutation == 'record_digest': records[0]['sha256'] = '0' * 64
    elif mutation == 'packet_digest': records[0]['packet_sha256'] = '0' * 64
    elif mutation == 'reviewer': records[0]['reviewer_id'] = records[1]['reviewer_id']
    else: records[0]['extra'] = 'not committed'
    with pytest.raises(ValueError):
        adjudication_form(packet, case['id'], case['adjudication']['reviewer_id'], records)


@pytest.mark.parametrize('key', ['predictions', 'reviewer_id', 'adjudication', 'reference', 'unknown'])
def test_unknown_label_fields_cannot_enter_prediction_blinded_adjudication(key):
    packet, *_ = inputs(); case = packet['cases'][0]
    labels = deepcopy(case['reference'])
    labels[key] = 'injected simulated prediction or reviewer identity'
    with pytest.raises(ValueError):
        annotation_record(packet, case['id'], case['annotations'][0]['reviewer_id'], labels, case['evidence'])


def test_declared_template_partition_is_enforced_even_if_packet_omits_that_axis():
    packet, _, _, _, design = inputs()
    packet['partition_axes'].remove('template')
    packet['cases'][-1]['template_family'] = packet['cases'][0]['template_family']
    manifest = freeze_reference(packet)
    design['partition_axes'].append('template')
    with pytest.raises(ValueError): validate_design(packet, manifest, design)


@pytest.mark.parametrize('field', ['partition', 'site'])
def test_malformed_unhashable_design_metadata_has_generic_refusal(field):
    packet, manifest, _, _, design = inputs()
    if field == 'partition': design['partition'] = []
    else: design['case_metadata'][packet['cases'][0]['id']]['site'] = []
    with pytest.raises(ValueError): validate_design(packet, manifest, design)

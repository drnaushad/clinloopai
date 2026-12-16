"""T13 hand-computed challenges; no T12 fixture/oracle or production edits.

Synthetic only. Expectations derive from public forced-exact/all-eligible and
matched-open/unsupported-claim contracts, not scorer helpers or the T12 oracle.
"""
from copy import deepcopy

import pytest

from src.validation.instance_accuracy import evaluate, paired_compare


def instance(identifier, finding='F', patient='P', **changes):
    row = dict(id=identifier, rule='SYN-R', source='SYN-S', patient=patient,
               finding=finding, action='followup', episode='E', milestone='M',
               grounded=True, coverage='supported', closed=False,
               deadline=None, workflow='open')
    return {**row, **changes}


def case(identifier, rows, group=None):
    return dict(id=identifier, language='en', patient_group=group, instances=rows)


def accepted(*rows):
    return dict(status='accepted', instances=list(rows))


def score(refs, preds, **changes):
    options = dict(eligible_case_ids=[r['id'] for r in refs],
                   reference_scope='T13-independent-synthetic-hand-counts',
                   reps=64, seed=301)
    return evaluate(refs, preds, **{**options, **changes})


def counts(out, tp, fp, fn):
    assert {k: out['metrics'][k] for k in ('tp', 'fp', 'fn')} == dict(tp=tp, fp=fp, fn=fn)


def test_hidden_reference_and_extra_prediction_survive_all_eligible_totals():
    # A supplies one TP plus one FP; omitted B supplies two FN. No processed-only denominator.
    refs = [case('A', [instance('r1')]),
            case('B', [instance('r2', 'G'), instance('r3', 'H')])]
    out = score(refs, {'A': accepted(instance('p1'), instance('p2', 'X'))})
    counts(out, 1, 1, 2)
    assert out['metrics']['precision'] == 1 / 2
    assert out['metrics']['recall'] == 1 / 3
    assert out['metrics']['f1'] == 2 / 5
    assert out['denominators']['reference_instances'] == 3
    assert out['denominators']['predicted_instances'] == 2
    assert out['processing_coverage']['unrun'] == 1
    assert out['processing_coverage']['accepted_rate'] == 1 / 2


def test_six_semantic_duplicates_keep_one_tp_and_five_fp():
    refs = [case('A', [instance('r')])]
    preds = {'A': accepted(*(instance('p' + str(i)) for i in range(6)))}
    original = deepcopy((refs, preds))
    out = score(refs, preds)
    counts(out, 1, 5, 0)
    assert out['counts']['duplicates'] == 5
    assert out['counts']['ambiguous_predictions'] == 0
    assert out['metrics']['precision'] == 1 / 6
    assert out['metrics']['f1'] == 2 / 7
    assert (refs, preds) == original


def test_conflicting_outcomes_never_break_identity_tie():
    # One open and one closed proposal for the same obligation form K(1,2).
    refs = [case('A', [instance('r')])]
    out = score(refs, {'A': accepted(instance('p-open'), instance('p-closed', closed=True))})
    counts(out, 0, 2, 1)
    assert out['counts']['duplicates'] == 0
    assert out['counts']['ambiguous_predictions'] == 2
    assert out['counts']['unassessed_reference_states'] == 1
    assert out['counts']['false_closure'] == 0  # No adjudicated forced match exists.
    assert out['counts']['unsupported_closure'] == 1
    assert out['rates']['false_closure_rate_matched_nonclosed_references'] is None
    assert out['rates']['unsupported_closure_rate_claims'] == 1


def test_overlapping_closure_errors_and_rejected_claims_have_separate_denominators():
    refs = [case('A', [instance('r1', coverage='partial')]),
            case('B', [instance('r2', 'G')])]
    # A closes matched open/partial truth. B rejects a closed proposal: no detection credit.
    preds = {'A': accepted(instance('p1', closed=True)),
             'B': dict(status='review_required', instances=[instance('p2', 'G', closed=True)])}
    out = score(refs, preds)
    counts(out, 1, 0, 1)
    assert out['counts']['false_closure'] == 1
    assert out['counts']['unsupported_closure'] == 2
    assert out['counts']['rejected_proposals'] == 1
    assert out['counts']['coverage_errors'] == 1
    assert out['denominators']['closed_claims'] == 2
    assert out['denominators']['nonclosed_reference_instances'] == 2
    assert out['denominators']['matched_nonclosed_reference_instances'] == 1
    assert out['rates']['false_closure_rate_all_nonclosed_references'] == 1 / 2
    assert out['rates']['false_closure_rate_matched_nonclosed_references'] == 1
    assert out['rates']['unsupported_closure_rate_claims'] == 1


def test_deadline_offset_equivalence_extra_deadline_and_unassessed_deadline():
    refs = [case('A', [instance('r1', deadline='2026-12-03T09:00:00+09:00'),
                       instance('r2', 'G'),
                       instance('r3', 'H', deadline='2026-12-04T00:00:00Z')])]
    out = score(refs, {'A': accepted(instance('p1', deadline='2026-12-03T00:00:00Z'),
                                     instance('p2', 'G', deadline='2026-12-04T00:00:00Z'))})
    counts(out, 2, 0, 1)
    assert out['counts']['deadline_errors'] == 1
    assert out['denominators']['reference_deadlines'] == 2
    assert out['denominators']['matched_deadline_pairs'] == 2
    assert out['denominators']['unassessed_reference_deadlines'] == 1
    assert out['rates']['deadline_error_rate_matched'] == 1 / 2


@pytest.mark.parametrize('mode', [None, True, 7, [], {}, 'recorded-inference', 'mocked '])
def test_corrupted_mode_refuses_with_controlled_error(mode):
    with pytest.raises(ValueError, match='^Evaluation packet requires review$'):
        score([case('A', [instance('r')])], {}, mode=mode)


def test_same_source_patient_cannot_be_split_between_declared_clusters():
    refs = [case('A', [instance('r1')], 'g-one'),
            case('B', [instance('r2', 'G')], 'g-two')]
    with pytest.raises(ValueError, match='^Evaluation packet requires review$'):
        score(refs, {})


def test_identical_local_patient_ids_in_different_sources_are_distinct_clusters():
    refs = [case('A', [instance('r1', source='SYN-A')], 'g-one'),
            case('B', [instance('r2', source='SYN-B')], 'g-two')]
    out = score(refs, {'A': accepted(instance('p1', source='SYN-A')),
                       'B': accepted(instance('p2', source='SYN-B'))})
    counts(out, 2, 0, 0)
    assert out['intervals']['patient_groups'] == 2
    assert out['intervals']['metrics']['recall']['low'] == 1
    assert out['intervals']['metrics']['recall']['high'] == 1
    # Grouping is externally declared, not independently authenticated by scoring.
    assert out['intervals']['independence_verified'] is False


def test_missing_group_withholds_intervals_even_when_two_other_groups_exist():
    refs = [case('A', [instance('r1', patient='P1')], 'g-one'),
            case('B', [instance('r2', patient='P2')], 'g-two'),
            case('C', [instance('r3', patient='P3')])]
    out = score(refs, {})
    counts(out, 0, 0, 3)
    assert out['intervals']['status'] == 'unavailable'


def test_paired_precision_refuses_conditioning_but_recall_difference_is_defined():
    refs = [case('A', [instance('r1', patient='P1')], 'g-one'),
            case('B', [instance('r2', patient='P2')], 'g-two')]
    arm_a = {'A': accepted(instance('p1', patient='P1')),
             'B': accepted(instance('p2', patient='P2'))}
    arm_b = {'A': accepted(instance('p1', patient='P1')),
             'B': accepted()}
    out = paired_compare(refs, {'A': arm_a, 'B': arm_b},
                         eligible_case_ids=['A', 'B'],
                         reference_scope='T13-independent-synthetic-paired', reps=64, seed=301)
    comparison = out['comparisons'][0]
    assert comparison['difference_B_minus_A']['precision'] == 0
    assert comparison['difference_B_minus_A']['recall'] == -1 / 2
    assert comparison['difference_B_minus_A']['f1'] == pytest.approx(-1 / 3)
    precision = comparison['intervals']['metrics']['precision']
    assert 0 < precision['undefined_replicates'] < 64
    assert precision['defined_replicates'] + precision['undefined_replicates'] == 64
    assert precision['status'] == 'unavailable'
    assert precision['low'] is None and precision['high'] is None
    recall = comparison['intervals']['metrics']['recall']
    assert recall['defined_replicates'] == 64
    assert (recall['low'], recall['high']) == (-1, 0)
    assert out['arms']['A']['cohort_sha256'] == out['arms']['B']['cohort_sha256']

"""Independent, hand-computed T12 synthetic contract; authored before scorer.

No extraction/model execution and no source implementation imports beyond public API.
Identity fields are assumed verified in the external evaluation packet; this fixture
and reference_scope declaration do not authenticate or establish clinical identity.
"""
import copy
import hashlib
import json
from pathlib import Path
import unittest

from src.validation.instance_accuracy import evaluate, paired_compare

FIXTURE = Path(__file__).parent / 'fixtures' / 't12_instance_accuracy_reference.json'
FIXTURE_SHA256 = '5fae18188e8c1b87c312a1b9ed784411711ebfcbf706335d7819585b16091407'


def load_packet():
    rows = json.loads(FIXTURE.read_text(encoding='utf-8'))['rows']
    refs = [row['reference'] for row in rows]
    predictions = {row['reference']['id']: row['prediction'] for row in rows
                   if row['prediction'] is not None}
    return rows, refs, predictions


def score(refs, predictions, **kwargs):
    options = dict(eligible_case_ids=[case['id'] for case in refs],
                   reference_scope='externally_verified_synthetic', reps=40, seed=42)
    options.update(kwargs)
    return evaluate(refs, predictions, **options)


class T12IndependentInstanceAcceptance(unittest.TestCase):
    def test_frozen_fixture_bytes(self):
        self.assertEqual(hashlib.sha256(FIXTURE.read_bytes()).hexdigest(), FIXTURE_SHA256)

    def test_each_hand_counted_case(self):
        rows, _, _ = load_packet()
        for row in rows:
            ref = row['reference']
            preds = {} if row['prediction'] is None else {ref['id']: row['prediction']}
            with self.subTest(case=ref['id']):
                result = score([ref], preds)
                self.assertEqual(result['schema_version'], 2)
                for key in ('tp', 'fp', 'fn'):
                    self.assertEqual(result['metrics'][key], row['expected'][key], key)
                for key, expected in row['expected'].items():
                    if key in ('tp', 'fp', 'fn'):
                        continue
                    if key == 'ambiguous_edges':
                        self.assertEqual(len(result['cases'][0]['ambiguous_edges']), expected)
                    else:
                        self.assertEqual(result['counts'][key], expected, key)

    def test_full_cohort_micro_counts_and_denominators(self):
        _, refs, preds = load_packet()
        result = score(refs, preds)
        self.assertEqual({k: result['metrics'][k] for k in ('tp', 'fp', 'fn')},
                         dict(tp=8, fp=16, fn=21))
        self.assertAlmostEqual(result['metrics']['precision'], 8 / 24)
        self.assertAlmostEqual(result['metrics']['recall'], 8 / 29)
        self.assertAlmostEqual(result['metrics']['f1'], 16 / 53)
        for key, count in dict(duplicates=1, incorrect_linkage=8, false_closure=3,
                               unsupported_closure=6, partial_coverage=1,
                               deadline_errors=2, grounding_errors=1, abstention=6).items():
            self.assertEqual(result['counts'][key], count, key)
        for key, count in dict(eligible_cases=28, reference_instances=29,
                               predicted_instances=24).items():
            self.assertEqual(result['denominators'][key], count, key)
        for key, count in dict(total=28, accepted=22, review_required=1, refused=1,
                               failed=1, unavailable=1, unrun=2, processed=23).items():
            self.assertEqual(result['processing_coverage'][key], count, key)
        self.assertAlmostEqual(result['processing_coverage']['rate'], 23 / 28)
        self.assertEqual(len(result['cases']), 28)
        self.assertEqual(set(result['by_language']), {'en', 'ko', 'mixed'})
        for key in ('by_rule', 'macro'):
            self.assertIn(key, result)
        self.assertEqual(result['intervals']['status'], 'unavailable')

    def test_order_does_not_change_counts_or_match_pairs(self):
        _, refs, preds = load_packet()
        before = copy.deepcopy((refs, preds))
        original = score(refs, preds)
        refs.reverse()
        for ref in refs:
            ref['instances'].reverse()
        for pred in preds.values():
            pred['instances'].reverse()
        shuffled = score(refs, dict(reversed(list(preds.items()))))
        self.assertEqual(original['metrics'], shuffled['metrics'])
        self.assertEqual(original['counts'], shuffled['counts'])
        # The evaluator must not mutate caller packets.
        pristine_refs, pristine_preds = before
        untouched = copy.deepcopy((pristine_refs, pristine_preds))
        score(pristine_refs, pristine_preds)
        self.assertEqual((pristine_refs, pristine_preds), untouched)

    def test_missing_reference_and_duplicate_case_refuse(self):
        _, refs, preds = load_packet()
        with self.assertRaises(ValueError):
            score(refs[:-1], preds, eligible_case_ids=[c['id'] for c in refs])
        with self.assertRaises(ValueError):
            score(refs + [copy.deepcopy(refs[0])], preds)
        with self.assertRaises(ValueError):
            score(refs, preds, eligible_case_ids=[refs[0]['id'], refs[0]['id']])
        with self.assertRaises(ValueError):
            score(refs, dict(preds, UNKNOWN={'status': 'accepted', 'instances': []}))

    def test_incomplete_identity_never_proves_match_or_duplicate(self):
        _, refs, _ = load_packet()
        ref = copy.deepcopy(refs[0]); ref['instances'] = [ref['instances'][0]]
        for field in ('patient', 'source', 'finding', 'action', 'episode', 'milestone'):
            for missing_side in ('reference', 'prediction'):
                with self.subTest(field=field, missing_side=missing_side):
                    r = copy.deepcopy(ref)
                    p = copy.deepcopy(r['instances'][0]); p['id'] = 'p'
                    (r['instances'][0] if missing_side == 'reference' else p)[field] = None
                    out = score([r], {r['id']: {'status': 'accepted', 'instances': [p]}})
                    self.assertEqual([out['metrics'][k] for k in ('tp', 'fp', 'fn')], [0, 1, 1])

    def test_qualifiers_must_agree_if_declared(self):
        _, refs, _ = load_packet()
        for field in ('recommendation', 'rule_version'):
            for value in (None, 'different'):
                with self.subTest(field=field, value=value):
                    r = copy.deepcopy(refs[0]); r['instances'] = [r['instances'][0]]
                    r['instances'][0][field] = 'verified'
                    p = copy.deepcopy(r['instances'][0]); p['id'] = 'p'
                    if value is None:
                        del p[field]
                    else:
                        p[field] = value
                    out = score([r], {r['id']: {'status': 'accepted', 'instances': [p]}})
                    self.assertEqual([out['metrics'][k] for k in ('tp', 'fp', 'fn')], [0, 1, 1])

    def test_patient_groups_never_invented_and_seed_reproducible(self):
        _, refs, preds = load_packet()
        no_groups = score(refs, preds)
        self.assertEqual(no_groups['intervals']['status'], 'unavailable')
        # Separate explicit source/patient units, not case IDs as fake groups.
        grouped = copy.deepcopy(refs[:3])
        grouped_predictions = {r['id']: copy.deepcopy(preds[r['id']]) for r in grouped}
        for index, ref in enumerate(grouped):
            ref['patient_group'] = 'independent-group-' + str(index)
            for item in ref['instances'] + grouped_predictions[ref['id']]['instances']:
                item['patient'] = 'independent-patient-' + str(index)
                item['source'] = 'independent-source-' + str(index)
        a = score(grouped, grouped_predictions)
        b = score(grouped, grouped_predictions)
        self.assertEqual(a['intervals'], b['intervals'])
        self.assertNotEqual(a['intervals']['status'], 'unavailable')
        grouped[-1]['patient_group'] = None
        self.assertEqual(score(grouped, grouped_predictions)['intervals']['status'], 'unavailable')

    def test_conflicting_patient_group_declarations_refuse(self):
        _, refs, preds = load_packet()
        refs[0]['patient_group'] = 'group-one'
        refs[1]['patient_group'] = 'group-two'
        with self.assertRaises(ValueError):
            score(refs, preds)

    def test_paired_arms_keep_identical_eligible_cohort(self):
        _, refs, preds = load_packet()
        original = copy.deepcopy((refs, preds))
        result = paired_compare(refs, {'A': preds, 'B': {}},
                                eligible_case_ids=[r['id'] for r in refs],
                                reference_scope='externally_verified_synthetic',
                                reps=40, seed=42)
        self.assertEqual(set(result['arms']), {'A', 'B'})
        self.assertEqual(result['arms']['A']['metrics']['tp'], 8)
        self.assertEqual(result['arms']['B']['metrics']['fn'], 29)
        self.assertEqual(result['arms']['B']['processing_coverage']['unrun'], 28)
        self.assertTrue(result['comparisons'])
        self.assertEqual((refs, preds), original)


if __name__ == '__main__':
    unittest.main()

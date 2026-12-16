"""Independent bounded assignment oracle and hand-calculated estimands.

Authored from the agreed public contract and output layout, without reading the
implementation. The oracle enumerates every assignment, not a matching algorithm.
Synthetic identities/grouping are external packet assumptions, not authentication.
"""
import copy
import itertools
import random
import unittest

from src.validation.instance_accuracy import evaluate, paired_compare

IDENTITY = ('rule', 'source', 'patient', 'finding', 'action', 'episode', 'milestone')
QUALIFIERS = ('recommendation', 'rule_version')


def item(identifier, label='A', **changes):
    value = dict(id=identifier, rule='R_SYN', source='synthetic-source',
                 patient='synthetic-patient', finding=label, action='sampling',
                 episode='episode', milestone='performed', grounded=True,
                 coverage='supported', closed=False, deadline=None, workflow='open')
    value.update(changes)
    return value


def packet(case_id, instances, group=None, language='en'):
    return dict(id=case_id, language=language, patient_group=group, instances=instances)


def run(refs, predictions, reps=200):
    return evaluate(refs, predictions, eligible_case_ids=[c['id'] for c in refs],
                    reference_scope='independent_synthetic_oracle', reps=reps, seed=42)


def brute_force_truth(references, predictions):
    # Exact semantic duplicate proposals count FP, leaving one graph vertex.
    representatives = []
    for index, prediction in enumerate(predictions):
        semantic = {key: value for key, value in prediction.items() if key != 'id'}
        full_identity = all(prediction.get(key) is not None for key in IDENTITY)
        duplicate = full_identity and any(
            semantic == {key: value for key, value in predictions[earlier].items() if key != 'id'}
            for earlier in representatives)
        if not duplicate:
            representatives.append(index)
    edges = set()
    for pred_index in representatives:
        pred = predictions[pred_index]
        for ref_index, ref in enumerate(references):
            exact = all(ref.get(key) is not None and pred.get(key) is not None
                        and ref[key] == pred[key] for key in IDENTITY)
            qualifiers = all(ref.get(key) == pred.get(key) for key in QUALIFIERS)
            if exact and qualifiers and pred['grounded'] and ref['grounded']:
                edges.add((ref_index, pred_index))
    # Every prediction chooses no reference (-1) or one reference. Filter invalid
    # choices and reused references. With <=3x3 this includes at most64 choices.
    assignments = []
    for choices in itertools.product(range(-1, len(references)), repeat=len(representatives)):
        chosen = [(r, p) for p, r in zip(representatives, choices) if r != -1]
        if len({r for r, _ in chosen}) != len(chosen):
            continue
        if all(edge in edges for edge in chosen):
            assignments.append(set(chosen))
    size = max(map(len, assignments))
    maxima = [assignment for assignment in assignments if len(assignment) == size]
    forced = set.intersection(*maxima)
    ambiguous = set.union(*maxima) - forced
    pairs = {(references[r]['id'], predictions[p]['id']) for r, p in forced}
    return dict(tp=len(forced), fp=len(predictions) - len(forced),
                fn=len(references) - len(forced), size=size, pairs=pairs,
                ambiguous=len(ambiguous), duplicates=len(predictions) - len(representatives))


class T12IndependentAssignmentOracle(unittest.TestCase):
    def check_oracle(self, references, predictions):
        expected = brute_force_truth(references, predictions)
        original = copy.deepcopy((references, predictions))
        result = run([packet('case', references)],
                     {'case': {'status': 'accepted', 'instances': predictions}})
        self.assertEqual({key: result['metrics'][key] for key in ('tp', 'fp', 'fn')},
                         {key: expected[key] for key in ('tp', 'fp', 'fn')})
        row = result['cases'][0]
        pairs = {(pair['reference_id'], pair['prediction_id']) for pair in row['matches']}
        self.assertEqual(pairs, expected['pairs'])
        self.assertEqual(row['maximum_candidate_matching_size'], expected['size'])
        self.assertEqual(len(row['ambiguous_edges']), expected['ambiguous'])
        self.assertEqual(result['counts']['duplicates'], expected['duplicates'])
        self.assertEqual((references, predictions), original)

    def test_hand_bounded_graphs(self):
        scenarios = [
            ([], []),
            ([item('r')], [item('p')]),
            ([item('r'), item('r2')], [item('p')]),
            ([item('r')], [item('p'), item('p2')]),
            ([item('r')], [item('p'), item('p2', closed=True)]),
            ([item('r1'), item('r2'), item('r3', 'B')],
             [item('p1'), item('p2', closed=True), item('p3', 'B')]),
            ([item('r', finding=None)], [item('p', finding=None), item('p2', finding=None)]),
            ([item('r')], [item('p', grounded=False)]),
            ([item('r', recommendation='one')], [item('p', recommendation='two')]),
        ]
        for index, (references, predictions) in enumerate(scenarios):
            with self.subTest(index=index):
                self.check_oracle(references, predictions)

    def test_twenty_seeded_bounded_graphs(self):
        rng = random.Random(20261202)
        for index in range(20):
            references = [item('r' + str(i), rng.choice(('A', 'B', None)))
                          for i in range(rng.randrange(4))]
            predictions = [item('p' + str(i), rng.choice(('A', 'B', None)),
                                grounded=rng.choice((True, True, False)),
                                closed=rng.choice((True, False)))
                           for i in range(rng.randrange(4))]
            with self.subTest(index=index):
                self.check_oracle(references, predictions)

    def test_hand_macro_unequal_cases_and_undefined_units(self):
        refs = [packet('large', [item('r1', 'A'), item('r2', 'B'), item('r3', 'C')]),
                packet('small', [item('r4', 'D')], language='ko'),
                packet('empty', [], language='ko')]
        preds = {'large': {'status': 'accepted', 'instances': [item('p1', 'A')]},
                 'small': {'status': 'accepted', 'instances': [item('p4', 'D')]},
                 'empty': {'status': 'accepted', 'instances': []}}
        result = run(refs, preds)
        self.assertEqual(result['metrics']['tp'], 2)
        self.assertEqual(result['metrics']['fn'], 2)
        self.assertEqual(result['denominators']['reference_instances'], 4)
        self.assertAlmostEqual(result['metrics']['recall'], 1 / 2)
        self.assertAlmostEqual(result['metrics']['f1'], 2 / 3)
        for metric, expected in [('precision', 1), ('recall', 2 / 3), ('f1', 3 / 4)]:
            macro = result['macro']['case'][metric]
            self.assertAlmostEqual(macro['value'], expected)
            self.assertEqual({key: macro[key] for key in ('defined_units', 'undefined_units', 'total_units')},
                             dict(defined_units=2, undefined_units=1, total_units=3))
        self.assertAlmostEqual(result['macro']['rule']['recall']['value'], 1 / 2)
        self.assertAlmostEqual(result['macro']['language']['recall']['value'], 2 / 3)

    def test_whole_patient_cluster_resampling_keeps_cases_together(self):
        def grouped(identifier, finding, patient):
            return item(identifier, finding, source='source-' + patient, patient=patient)
        refs = [packet('a1', [grouped('r1', 'A', 'one')], 'group-one'),
                packet('a2', [grouped('r2', 'B', 'one')], 'group-one'),
                packet('b1', [grouped('r3', 'C', 'two')], 'group-two')]
        preds = {'a1': {'status': 'accepted', 'instances': [grouped('p1', 'A', 'one')]},
                 'a2': {'status': 'accepted', 'instances': []},
                 'b1': {'status': 'accepted', 'instances': [grouped('p3', 'C', 'two')]}}
        result = run(refs, preds)
        # Cluster recalls are1/2 and1. A draw of two clusters can have recall
        # only1/2,2/3,1; independently resampling cases could incorrectly give0.
        recall = result['intervals']['metrics']['recall']
        self.assertEqual(result['intervals']['patient_groups'], 2)
        self.assertEqual(recall['defined_replicates'], 200)
        self.assertEqual(recall['undefined_replicates'], 0)
        self.assertAlmostEqual(recall['low'], 1 / 2)
        self.assertAlmostEqual(recall['high'], 1)
        self.assertEqual(result['denominators']['eligible_cases'], 3)
        self.assertEqual(result['denominators']['reference_instances'], 3)

    def test_partial_undefined_cluster_draws_refuse_conditional_interval(self):
        refs = [packet('positive', [item('r', patient='one', source='s-one')], 'g-one'),
                packet('empty', [], 'g-two')]
        preds = {'positive': {'status': 'accepted', 'instances': [item('p', patient='one', source='s-one')]},
                 'empty': {'status': 'accepted', 'instances': []}}
        result = run(refs, preds)
        self.assertEqual(result['metrics']['recall'], 1)
        for metric in ('precision', 'recall', 'f1'):
            interval = result['intervals']['metrics'][metric]
            self.assertGreater(interval['defined_replicates'], 0)
            self.assertGreater(interval['undefined_replicates'], 0)
            self.assertEqual(interval['defined_replicates'] + interval['undefined_replicates'], 200)
            self.assertEqual(interval['status'], 'unavailable')
            self.assertIsNone(interval['low'])
            self.assertIsNone(interval['high'])

    def test_paired_perfect_vs_unrun_recall_difference_minus_one(self):
        refs = [packet('case-' + str(i),
                       [item('r' + str(i), patient='patient-' + str(i), source='source-' + str(i))],
                       'group-' + str(i)) for i in range(3)]
        perfect = {ref['id']: {'status': 'accepted', 'instances': copy.deepcopy(ref['instances'])}
                   for ref in refs}
        result = paired_compare(refs, {'A': perfect, 'B': {}},
                                eligible_case_ids=[ref['id'] for ref in refs],
                                reference_scope='independent_synthetic_oracle', reps=200, seed=42)
        comparison = result['comparisons'][0]
        self.assertEqual(comparison['difference_B_minus_A']['recall'], -1)
        recall = comparison['intervals']['metrics']['recall']
        self.assertEqual(recall['defined_replicates'], 200)
        self.assertEqual(recall['undefined_replicates'], 0)
        self.assertEqual((recall['low'], recall['high']), (-1, -1))
        self.assertEqual(result['arms']['A']['denominators']['reference_instances'], 3)
        self.assertEqual(result['arms']['B']['denominators']['reference_instances'], 3)
        self.assertEqual(result['arms']['B']['processing_coverage']['unrun'], 3)
        self.assertIsNone(comparison['difference_B_minus_A']['precision'])
        self.assertEqual(comparison['intervals']['metrics']['precision']['status'], 'unavailable')


if __name__ == '__main__':
    unittest.main()

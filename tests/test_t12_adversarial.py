"""Independent T12 review regressions; synthetic, no frozen fixture edits."""
from copy import deepcopy
import unittest

from src.validation.instance_accuracy import evaluate, paired_compare


def item(identifier='reference'):
    return dict(id=identifier, rule='R018', source='synthetic-source',
                patient='synthetic-patient', finding='finding-A', action='sampling',
                episode='episode-A', milestone='sampling', grounded=True,
                coverage='supported', closed=False, deadline=None, workflow='new')


def packet():
    refs = [dict(id='case-A', language='en', instances=[item()])]
    preds = {'case-A': dict(status='accepted', instances=[item('prediction')])}
    return refs, preds


def score(refs, preds, **overrides):
    options = dict(eligible_case_ids=[r['id'] for r in refs],
                   reference_scope='independent-synthetic-review', reps=10)
    options.update(overrides)
    return evaluate(refs, preds, **options)


class T12Adversarial(unittest.TestCase):
    def test_optional_null_and_omission_are_same_proven_semantic_duplicate(self):
        # _same already treats null and omission identically. Duplication must
        # use that same semantic relation, rather than arbitrary dict shape.
        for qualifier in ('recommendation', 'rule_version'):
            with self.subTest(qualifier=qualifier):
                refs, preds = packet()
                duplicate = item('prediction-copy')
                duplicate[qualifier] = None
                preds['case-A']['instances'].append(duplicate)
                out = score(refs, preds)
                self.assertEqual(out['counts']['duplicates'], 1)
                self.assertEqual(out['metrics']['tp'], 1)
                self.assertEqual(out['metrics']['fp'], 1)
                self.assertEqual(out['counts']['ambiguous_predictions'], 0)

    def test_distinct_qualifier_remains_distinct_not_duplicate(self):
        refs, preds = packet()
        duplicate = item('other-recommendation')
        duplicate['recommendation'] = 'different-recommendation'
        preds['case-A']['instances'].append(duplicate)
        out = score(refs, preds)
        self.assertEqual(out['counts']['duplicates'], 0)
        self.assertEqual(out['metrics']['tp'], 1)
        self.assertEqual(out['metrics']['fp'], 1)

    def test_malformed_coverage_enum_is_controlled_validation_error(self):
        for side in ('reference', 'prediction'):
            for malformed in ([], {}, ['supported']):
                with self.subTest(side=side, malformed=malformed):
                    refs, preds = packet()
                    target = refs[0]['instances'][0] if side == 'reference' else preds['case-A']['instances'][0]
                    target['coverage'] = malformed
                    with self.assertRaisesRegex(ValueError, '^Evaluation packet requires review$'):
                        score(refs, preds)

    def test_malformed_language_enum_is_controlled_validation_error(self):
        refs, preds = packet()
        refs[0]['language'] = ['en']
        with self.assertRaisesRegex(ValueError, '^Evaluation packet requires review$'):
            score(refs, preds)

    def test_malformed_status_enum_is_controlled_validation_error(self):
        refs, preds = packet()
        preds['case-A']['status'] = {'accepted': True}
        with self.assertRaisesRegex(ValueError, '^Evaluation packet requires review$'):
            score(refs, preds)

    def test_malformed_mode_enum_is_controlled_validation_error(self):
        refs, preds = packet()
        with self.assertRaisesRegex(ValueError, '^Evaluation packet requires review$'):
            score(refs, preds, mode=['mocked'])

    def test_paired_arms_reject_invalid_packet_with_same_error_contract(self):
        refs, preds = packet()
        malformed = deepcopy(preds)
        malformed['case-A']['instances'][0]['coverage'] = []
        with self.assertRaisesRegex(ValueError, '^Evaluation packet requires review$'):
            paired_compare(refs, {'A': preds, 'B': malformed},
                           eligible_case_ids=['case-A'],
                           reference_scope='independent-synthetic-review', reps=10)


if __name__ == '__main__':
    unittest.main()

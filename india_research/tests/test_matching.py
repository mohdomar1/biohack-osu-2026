"""Software tests for experimental synthetic candidate ordering only."""
import copy
import unittest
from unittest.mock import patch

from india_research.matching import (
    STRATEGIES, rank_candidates, summarize_matching, validate_strategy,
)
from india_research.policy_engine import PolicyValidationError
from india_research.synthetic_data import generate_donors, generate_recipients


class TestMatching(unittest.TestCase):
    def setUp(self):
        self.donor = generate_donors(1, 42)[0]
        self.donor['blood_group'] = 'A'
        self.recipients = generate_recipients(4, 42)
        for r in self.recipients:
            r.update(age=40, active_waitlist=True, synthetic=True)
        for r, group, waiting, dialysis in zip(
            self.recipients, ['AB', 'A', 'A', 'O'], [100, 60, 60, 120], [20, 90, 80, 120]
        ):
            r.update(blood_group=group, waiting_months=waiting, dialysis_months=dialysis)

    def ranked(self, strategy='waiting_time'):
        return rank_candidates(self.donor, self.recipients, strategy)

    def ids(self, strategy='waiting_time'):
        return [r['recipient_id'] for r in self.ranked(strategy)]

    def test_valid_strategies(self):
        for strategy in STRATEGIES:
            validate_strategy(strategy)

    def test_invalid_strategy(self):
        with self.assertRaises(ValueError):
            self.ranked('official_policy')

    def test_waiting_order(self):
        self.assertEqual([x['waiting_months'] for x in self.ranked()], [100, 60, 60])

    def test_dialysis_order(self):
        self.assertEqual([x['dialysis_months'] for x in self.ranked('dialysis_time')], [90, 80, 20])

    def test_identical_first(self):
        self.assertEqual([x['blood_group_relationship'] for x in self.ranked('identical_abo_first')], ['identical', 'identical', 'compatible'])

    def test_waiting_tie(self):
        self.assertEqual(self.ids()[1:], [self.recipients[1]['recipient_id'], self.recipients[2]['recipient_id']])

    def test_dialysis_tie(self):
        self.recipients[2]['dialysis_months'] = 90
        self.assertEqual(self.ids('dialysis_time')[:2], [self.recipients[1]['recipient_id'], self.recipients[2]['recipient_id']])

    def test_identical_waiting_tie(self):
        self.assertEqual(self.ids('identical_abo_first')[:2], [self.recipients[1]['recipient_id'], self.recipients[2]['recipient_id']])

    def test_abo_excluded(self):
        self.assertNotIn(self.recipients[3]['recipient_id'], self.ids())

    def test_inactive_excluded(self):
        self.recipients[0]['active_waitlist'] = False
        self.assertNotIn(self.recipients[0]['recipient_id'], self.ids())

    def test_same_candidate_set(self):
        expected = set(self.ids())
        for strategy in STRATEGIES:
            self.assertEqual(set(self.ids(strategy)), expected)

    def test_consecutive_ranks(self):
        for strategy in STRATEGIES:
            self.assertEqual([r['experimental_rank'] for r in self.ranked(strategy)], [1, 2, 3])

    def test_unique_recipients(self):
        self.assertEqual(len(self.ids()), len(set(self.ids())))

    def test_reproducible(self):
        for strategy in STRATEGIES:
            self.assertEqual(self.ranked(strategy), self.ranked(strategy))

    def test_input_order_independence(self):
        for strategy in STRATEGIES:
            self.assertEqual(self.ranked(strategy), rank_candidates(self.donor, list(reversed(self.recipients)), strategy))

    def test_inputs_not_mutated(self):
        before = copy.deepcopy((self.donor, self.recipients))
        for strategy in STRATEGIES:
            self.ranked(strategy)
        self.assertEqual((self.donor, self.recipients), before)

    def test_non_synthetic_donor(self):
        self.donor['synthetic'] = False
        with self.assertRaises(ValueError):
            self.ranked()

    def test_non_synthetic_recipient(self):
        self.recipients[0]['synthetic'] = False
        with self.assertRaises(ValueError):
            self.ranked()

    def test_duplicate_recipient(self):
        self.recipients.append(copy.deepcopy(self.recipients[0]))
        with self.assertRaises(ValueError):
            self.ranked()

    def test_duplicate_donor(self):
        with self.assertRaises(ValueError):
            summarize_matching([self.donor, self.donor], self.recipients)

    def test_empty_recipients(self):
        with self.assertRaises(ValueError):
            rank_candidates(self.donor, [])

    def test_no_candidates(self):
        for r in self.recipients:
            r['active_waitlist'] = False
        self.assertEqual(self.ranked(), [])
        summary = summarize_matching([self.donor], self.recipients)
        self.assertEqual(summary['donors_without_candidates'], 1)
        self.assertEqual(summary['ranked_candidate_pairs'], 0)
        self.assertIsNone(summary['average_first_rank_waiting_months'])
        self.assertIsNone(summary['average_first_rank_dialysis_months'])

    def test_candidate_safety_flags(self):
        for r in self.ranked():
            self.assertIs(r['synthetic'], True)
            self.assertIs(r['official_policy_ranking'], False)
            self.assertIs(r['clinical_use_allowed'], False)
            self.assertIs(r['operational_allocation_enabled'], False)
            self.assertEqual(r['clinical_eligibility'], 'not_assessed')

    def test_summary_safety_flags(self):
        s = summarize_matching([self.donor], self.recipients)
        self.assertIs(s['research_only'], True)
        for field in ('official_policy_ranking', 'clinical_use_allowed', 'operational_allocation_enabled', 'allocation_performed'):
            self.assertIs(s[field], False)
        self.assertEqual(s['clinical_eligibility'], 'not_assessed')
        self.assertRegex(s['policy_fingerprint'], r'^[0-9a-f]{64}$')

    def test_policy_failure(self):
        with patch('india_research.matching.load_policy', side_effect=PolicyValidationError('blocked')):
            with self.assertRaises(PolicyValidationError):
                self.ranked()
            with self.assertRaises(PolicyValidationError):
                summarize_matching([self.donor], self.recipients)

    def test_pair_limit(self):
        with patch('india_research.matching.MAX_PAIRS', 3):
            with self.assertRaises(ValueError):
                summarize_matching([self.donor], self.recipients)

    def test_summary_consistency(self):
        s = summarize_matching([self.donor], self.recipients)
        self.assertEqual(s['total_candidate_pairs'], 4)
        self.assertEqual(s['ranked_candidate_pairs'], 3)
        self.assertEqual(s['excluded_candidate_pairs'], 1)
        self.assertEqual(s['donors_with_candidates'], 1)
        self.assertEqual(s['donors_without_candidates'], 0)
        self.assertEqual(s['average_first_rank_waiting_months'], 100)

    def test_seed42_waiting(self):
        self.check_reference('waiting_time', 22, 120, 108)

    def test_seed42_dialysis(self):
        self.check_reference('dialysis_time', 22, 44, 119)

    def test_seed42_identical(self):
        self.check_reference('identical_abo_first', 100, 117.28, 79.98)

    def check_reference(self, strategy, identical, waiting, dialysis):
        s = summarize_matching(generate_donors(100, 42), generate_recipients(200, 42), strategy)
        for field, expected in {'total_candidate_pairs': 20000, 'ranked_candidate_pairs': 9750, 'excluded_candidate_pairs': 10250, 'donors_with_candidates': 100, 'donors_without_candidates': 0, 'first_rank_identical_abo_count': identical, 'average_first_rank_waiting_months': waiting, 'average_first_rank_dialysis_months': dialysis}.items():
            self.assertEqual(s[field], expected, field)


if __name__ == '__main__':
    unittest.main()

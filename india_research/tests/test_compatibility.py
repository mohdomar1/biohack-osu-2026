"""Tests for synthetic screening only; not clinical validation."""
import unittest
from unittest.mock import patch
from india_research.compatibility import (
    abo_compatible, blood_group_relationship, evaluate_pair,
    summarize_compatibility,
)
from india_research.synthetic_data import generate_donors, generate_recipients
from india_research.policy_engine import PolicyValidationError


class TestCompatibility(unittest.TestCase):
    def setUp(self):
        self.d = generate_donors(1, 42)[0]
        self.r = generate_recipients(1, 42)[0]
        self.d.update(blood_group='A', region='SIM_REGION_1')
        self.r.update(blood_group='A', region='SIM_REGION_1', active_waitlist=True)

    def test_abo_matrix(self):
        expected = {'O': 'O A B AB', 'A': 'A AB', 'B': 'B AB', 'AB': 'AB'}
        for donor, allowed in expected.items():
            for recipient in expected:
                with self.subTest(donor=donor, recipient=recipient):
                    self.assertEqual(abo_compatible(donor, recipient), recipient in allowed.split())

    def test_invalid_donor_group(self):
        for value in ('X', '', None, 1, 'a'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                abo_compatible(value, 'A')

    def test_invalid_recipient_group(self):
        with self.assertRaises(ValueError):
            abo_compatible('A', 'X')

    def test_relationship_identical(self):
        for group in ('O', 'A', 'B', 'AB'):
            self.assertEqual(blood_group_relationship(group, group), 'identical')

    def test_relationship_compatible(self):
        self.assertEqual(blood_group_relationship('O', 'A'), 'compatible')

    def test_relationship_excluded(self):
        self.assertEqual(blood_group_relationship('AB', 'O'), 'excluded_by_abo_filter')

    def test_active_compatible_pair(self):
        result = evaluate_pair(self.d, self.r)
        self.assertTrue(result['passes_research_filter'])
        self.assertEqual(result['exclusion_reasons'], [])

    def test_inactive_pair(self):
        self.r['active_waitlist'] = False
        result = evaluate_pair(self.d, self.r)
        self.assertFalse(result['passes_research_filter'])
        self.assertEqual(result['exclusion_reasons'], ['inactive_synthetic_waitlist'])

    def test_abo_exclusion(self):
        self.r['blood_group'] = 'O'
        result = evaluate_pair(self.d, self.r)
        self.assertFalse(result['passes_research_filter'])
        self.assertEqual(result['exclusion_reasons'], ['abo_filter_not_satisfied'])

    def test_multiple_exclusions(self):
        self.r.update(blood_group='O', active_waitlist=False)
        result = evaluate_pair(self.d, self.r)
        self.assertFalse(result['passes_research_filter'])
        self.assertCountEqual(result['exclusion_reasons'], ['abo_filter_not_satisfied', 'inactive_synthetic_waitlist'])

    def test_same_region(self):
        self.assertTrue(evaluate_pair(self.d, self.r)['same_synthetic_region'])

    def test_different_region_not_exclusion(self):
        self.r['region'] = 'SIM_REGION_2'
        result = evaluate_pair(self.d, self.r)
        self.assertFalse(result['same_synthetic_region'])
        self.assertTrue(result['passes_research_filter'])

    def test_pair_identifiers(self):
        result = evaluate_pair(self.d, self.r)
        self.assertEqual(result['donor_id'], self.d['donor_id'])
        self.assertEqual(result['recipient_id'], self.r['recipient_id'])
        self.assertIs(result['synthetic'], True)

    def test_clinical_fields_unassessed(self):
        result = evaluate_pair(self.d, self.r)
        for field in ('clinical_eligibility', 'hla_compatibility', 'crossmatch_status'):
            self.assertEqual(result[field], 'not_assessed')
        self.assertIs(result['clinical_use_allowed'], False)
        self.assertIs(result['operational_allocation_enabled'], False)

    def test_non_synthetic_donor(self):
        self.d['synthetic'] = False
        with self.assertRaises(ValueError):
            evaluate_pair(self.d, self.r)

    def test_non_synthetic_recipient(self):
        self.r['synthetic'] = False
        with self.assertRaises(ValueError):
            evaluate_pair(self.d, self.r)

    def test_invalid_active_status(self):
        self.r['active_waitlist'] = 'True'
        with self.assertRaises(ValueError):
            evaluate_pair(self.d, self.r)

    def test_duplicate_donors(self):
        with self.assertRaises(ValueError):
            summarize_compatibility([self.d, self.d.copy()], [self.r])

    def test_duplicate_recipients(self):
        with self.assertRaises(ValueError):
            summarize_compatibility([self.d], [self.r, self.r.copy()])

    def test_empty_datasets(self):
        for donors, recipients in (([], [self.r]), ([self.d], [])):
            with self.assertRaises(ValueError):
                summarize_compatibility(donors, recipients)

    def test_seed42_reference_summary(self):
        summary = summarize_compatibility(generate_donors(100, 42), generate_recipients(200, 42))
        expected = dict(donor_count=100, recipient_count=200, total_pairs=20000,
                        abo_compatible_pairs=11270, abo_excluded_pairs=8730,
                        active_waitlist_pairs=17000, inactive_waitlist_pairs=3000,
                        identical_blood_group_pairs=5030, same_synthetic_region_pairs=4992,
                        passed_research_filter=9750, excluded_research_filter=10250)
        for key, value in expected.items():
            with self.subTest(key=key):
                self.assertEqual(summary[key], value)

    def test_summary_consistency(self):
        s = summarize_compatibility(generate_donors(10, 43), generate_recipients(20, 43))
        for a, b in (('abo_compatible_pairs', 'abo_excluded_pairs'), ('active_waitlist_pairs', 'inactive_waitlist_pairs'), ('passed_research_filter', 'excluded_research_filter')):
            self.assertEqual(s[a] + s[b], s['total_pairs'])
        self.assertLessEqual(s['passed_research_filter'], min(s['abo_compatible_pairs'], s['active_waitlist_pairs']))

    def test_summary_safety_flags(self):
        s = summarize_compatibility([self.d], [self.r])
        self.assertIs(s['research_only'], True)
        self.assertIs(s['clinical_use_allowed'], False)
        self.assertIs(s['operational_allocation_enabled'], False)
        self.assertEqual(s['clinical_eligibility'], 'not_assessed')

    def test_pair_limit(self):
        with self.assertRaisesRegex(ValueError, '1,000,000'):
            summarize_compatibility(generate_donors(1001, 42), generate_recipients(1000, 42))

    def test_policy_failure_blocks_screening(self):
        with patch('india_research.compatibility.load_policy', side_effect=PolicyValidationError('invalid policy')):
            with self.assertRaises(PolicyValidationError):
                evaluate_pair(self.d, self.r)
            with self.assertRaises(PolicyValidationError):
                summarize_compatibility([self.d], [self.r])


if __name__ == '__main__':
    unittest.main()

"""Software tests for synthetic assignment experiments, not clinical validation."""
import copy
import unittest
from unittest.mock import patch

from india_research.synthetic_data import generate_donors, generate_recipients
from india_research.simulation import simulate_allocation, compare_strategies, average
from india_research.matching import STRATEGIES
from india_research.policy_engine import PolicyValidationError, load_policy, policy_fingerprint


class TestSimulation(unittest.TestCase):
    def setUp(self):
        self.d = generate_donors(3, 42)
        self.r = generate_recipients(4, 42)
        for d in self.d:
            d.update(blood_group='A')
        for i, r in enumerate(self.r):
            r.update(age=40, blood_group='A', active_waitlist=True,
                     waiting_months=100-i*20, dialysis_months=20+i*20)

    def run_sim(self, strategy='waiting_time'):
        return simulate_allocation(self.d, self.r, strategy)

    def test_unique_donors(self):
        ids = [a['donor_id'] for a in self.run_sim()['assignments']]
        self.assertEqual(len(ids), len(set(ids)))

    def test_unique_recipients(self):
        ids = [a['recipient_id'] for a in self.run_sim()['assignments']]
        self.assertEqual(len(ids), len(set(ids)))

    def test_unit_conservation(self):
        x = self.run_sim()
        ids = [a['donor_id'] for a in x['assignments'] + x['unassigned']]
        self.assertCountEqual(ids, [d['donor_id'] for d in self.d])

    def test_waiting_strategy(self):
        self.assertEqual([a['waiting_months'] for a in self.run_sim()['assignments']], [100,80,60])

    def test_dialysis_strategy(self):
        self.assertEqual([a['dialysis_months'] for a in self.run_sim('dialysis_time')['assignments']], [80,60,40])

    def test_identical_strategy(self):
        self.r[0]['blood_group'] = 'AB'
        x = self.run_sim('identical_abo_first')
        self.assertEqual(x['summary']['identical_abo_assignments'], 3)

    def test_abo_exclusion(self):
        self.r[0]['blood_group'] = 'O'
        self.assertNotIn(self.r[0]['recipient_id'], [a['recipient_id'] for a in self.run_sim()['assignments']])

    def test_inactive_exclusion(self):
        self.r[0]['active_waitlist'] = False
        self.assertNotIn(self.r[0]['recipient_id'], [a['recipient_id'] for a in self.run_sim()['assignments']])

    def test_no_candidates(self):
        for r in self.r: r['blood_group'] = 'O'
        x = self.run_sim()
        self.assertEqual(x['assignments'], [])
        self.assertTrue(all(a['reason']=='no_research_candidates' for a in x['unassigned']))

    def test_exhausted_candidates(self):
        self.r = self.r[:1]
        x = self.run_sim()
        self.assertEqual(len(x['assignments']), 1)
        self.assertEqual(len(x['unassigned']), 2)
        self.assertTrue(all(a['reason']=='all_candidates_already_assigned' for a in x['unassigned']))

    def test_no_active_recipients(self):
        for r in self.r: r['active_waitlist'] = False
        s = self.run_sim()['summary']
        self.assertEqual(s['assigned_units'], 0)
        self.assertIsNone(s['active_recipient_coverage_pct'])

    def test_empty_assignment_metrics(self):
        for r in self.r: r['blood_group'] = 'O'
        s = self.run_sim()['summary']
        for key in ('identical_abo_pct','average_waiting_months','average_dialysis_months','average_selected_rank'):
            self.assertIsNone(s[key])

    def test_summary_counts(self):
        s = self.run_sim()['summary']
        self.assertEqual((s['assigned_units'],s['unassigned_units'],s['unique_assigned_recipients'],s['unassigned_active_recipients']), (3,0,3,1))

    def test_summary_percentages(self):
        s = self.run_sim()['summary']
        self.assertEqual((s['simulated_utilization_pct'],s['unassigned_unit_pct'],s['active_recipient_coverage_pct']), (100,0,75))

    def test_summary_averages(self):
        s = self.run_sim()['summary']
        self.assertEqual((s['average_waiting_months'],s['average_dialysis_months'],s['average_selected_rank']), (80,40,2))

    def test_average_empty(self):
        self.assertIsNone(average([]))

    def test_reproducibility(self):
        self.assertEqual(self.run_sim(), self.run_sim())

    def test_input_order_independence(self):
        self.assertEqual(self.run_sim(), simulate_allocation(self.d[::-1],self.r[::-1]))

    def test_inputs_not_mutated(self):
        original = copy.deepcopy((self.d,self.r))
        compare_strategies(self.d,self.r)
        self.assertEqual((self.d,self.r),original)

    def test_invalid_strategy(self):
        with self.assertRaises(ValueError): self.run_sim('official')

    def test_duplicate_donor(self):
        self.d.append(self.d[0].copy())
        with self.assertRaises(ValueError): self.run_sim()

    def test_duplicate_recipient(self):
        self.r.append(self.r[0].copy())
        with self.assertRaises(ValueError): self.run_sim()

    def test_non_synthetic_donor(self):
        self.d[0]['synthetic'] = False
        with self.assertRaises(ValueError): self.run_sim()

    def test_non_synthetic_recipient(self):
        self.r[0]['synthetic'] = False
        with self.assertRaises(ValueError): self.run_sim()

    def test_empty_datasets(self):
        for d,r in (([],self.r),(self.d,[])):
            with self.assertRaises(ValueError): simulate_allocation(d,r)

    def test_pair_limit(self):
        with patch('india_research.simulation.MAX_PAIRS', 11):
            with self.assertRaises(ValueError): self.run_sim()

    def test_policy_failure(self):
        with patch('india_research.simulation.load_policy',side_effect=PolicyValidationError('invalid')):
            with self.assertRaises(PolicyValidationError): self.run_sim()

    def test_policy_fingerprint(self):
        self.assertEqual(self.run_sim()['summary']['policy_fingerprint'],policy_fingerprint(load_policy()))

    def test_summary_safety(self):
        s = self.run_sim()['summary']
        self.assertTrue(s['research_only'] and s['synthetic'])
        for k in ('official_policy_ranking','clinical_use_allowed','operational_allocation_enabled','clinical_outcomes_simulated'):
            self.assertIs(s[k],False)
        self.assertEqual(s['actual_transplants'],0)
        self.assertEqual(s['clinical_eligibility'],'not_assessed')

    def test_assignment_safety(self):
        for a in self.run_sim()['assignments']:
            self.assertTrue(a['synthetic'] and a['active_waitlist'] and a['abo_compatible'])
            self.assertIs(a['actual_transplant_performed'],False)
            self.assertEqual(a['clinical_outcome'],'not_simulated')
            self.assertEqual(a['assignment_type'],'synthetic_simulation')

    def test_compare_strategies(self):
        x = compare_strategies(self.d,self.r)
        self.assertEqual(set(x),set(STRATEGIES))
        for k in STRATEGIES: self.assertEqual(x[k],self.run_sim(k))

    def test_seed42_reference(self):
        x = compare_strategies(generate_donors(100,42),generate_recipients(200,42))
        for k,identical,wait,dial in zip(STRATEGIES,(90,86,100),(80.56,55.04,80.61),(59.65,83.15,58.22)):
            s=x[k]['summary']
            self.assertEqual((s['assigned_units'],s['identical_abo_assignments'],s['average_waiting_months'],s['average_dialysis_months']),(100,identical,wait,dial))

    def test_seed42_shortage(self):
        x = compare_strategies(generate_donors(200,42),generate_recipients(120,42))
        for k,identical in zip(STRATEGIES,(91,90,98)):
            s=x[k]['summary']
            self.assertEqual((s['assigned_units'],s['unassigned_units'],s['simulated_utilization_pct'],s['identical_abo_assignments']),(104,96,52,identical))

    def test_greedy_limitation(self):
        # O unit takes A recipient first; later A unit cannot use O recipient.
        self.d=self.d[:2]; self.r=self.r[:2]
        self.d[0]['blood_group']='O'; self.d[1]['blood_group']='A'
        self.r[0]['blood_group']='A'; self.r[1]['blood_group']='O'
        self.assertEqual(self.run_sim()['summary']['assigned_units'],1)
        self.assertEqual(self.run_sim('identical_abo_first')['summary']['assigned_units'],2)

    def test_region_and_age_metrics(self):
        self.r[0].update(age=17,region=self.d[0]['region'])
        x=self.run_sim(); s=x['summary']
        self.assertEqual(s['paediatric_assignments'],1)
        self.assertEqual(s['same_region_assignments'],sum(a['same_synthetic_region'] for a in x['assignments']))


if __name__ == '__main__':
    unittest.main()

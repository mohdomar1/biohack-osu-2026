"""Tests for synthetic research evaluation; not clinical validation."""
import csv
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from india_research import evaluation as e
from india_research.policy_engine import load_policy, policy_fingerprint
from india_research.synthetic_data import generate_recipients


class TestEvaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = e.run_experiments(100, 200, (42, 43, 44))
        cls.shortage = e.run_experiments(200, 120, (42, 43, 44))
        cls.reference_run = cls.report['runs'][0]

    def test_percentage(self):
        self.assertEqual(e.percentage(1, 4), 25.0)

    def test_undefined_percentage(self):
        self.assertIsNone(e.percentage(0, 0))

    def test_age_boundary(self):
        self.assertEqual(e.age_group({'age': 17}), 'paediatric')
        self.assertEqual(e.age_group({'age': 18}), 'adult')

    def test_statistics(self):
        self.assertEqual(e.descriptive_statistics([1, 3, None]), dict(defined_runs=2, mean=2, minimum=1, maximum=3, population_sd=1))

    def test_undefined_statistics(self):
        self.assertEqual(e.descriptive_statistics([None]), dict(defined_runs=0, mean=None, minimum=None, maximum=None, population_sd=None))

    def test_single_value_statistics(self):
        self.assertEqual(e.descriptive_statistics([5])['population_sd'], 0)

    def test_group_dimensions(self):
        rows = e.group_access(generate_recipients(20, 42), set())['groups']
        self.assertEqual(len(rows), 10)
        self.assertEqual({r['dimension'] for r in rows}, {'blood_group','age_group','region'})

    def test_inactive_denominator(self):
        r = generate_recipients(2, 42)
        for x in r: x['blood_group'] = 'A'
        r[0]['active_waitlist'] = True
        r[1]['active_waitlist'] = False
        rows = e.group_access(r, {x['recipient_id'] for x in r})['groups']
        a = next(x for x in rows if x['dimension']=='blood_group' and x['group']=='A')
        self.assertEqual((a['total_recipients'],a['active_recipients'],a['assigned_recipients'],a['assignment_rate_pct']), (2,1,1,100))

    def test_empty_group(self):
        r = generate_recipients(1, 42)
        r[0]['active_waitlist'] = False
        result = e.group_access(r, set())
        self.assertTrue(all(x['assignment_rate_pct'] is None for x in result['groups']))
        self.assertTrue(all(x is None for x in result['assignment_rate_gaps_pp'].values()))

    def test_gap_single_defined_group(self):
        r = generate_recipients(1,42)
        r[0]['active_waitlist'] = True
        self.assertIsNone(e.group_access(r,set())['assignment_rate_gaps_pp']['blood_group'])

    def test_gap_unrounded(self):
        r = generate_recipients(6,42)
        for i,x in enumerate(r):
            x['blood_group'] = 'A' if i<3 else 'B'
            x['active_waitlist'] = True
        a = {r[0]['recipient_id'],r[3]['recipient_id'],r[4]['recipient_id']}
        self.assertEqual(e.group_access(r,a)['assignment_rate_gaps_pp']['blood_group'],33.33)

    def test_experiment_metadata(self):
        self.assertEqual(self.report['experiment']['simulation_count'],9)
        self.assertEqual(self.report['experiment']['seeds'],[42,43,44])

    def test_strategy_keys(self):
        self.assertEqual(set(self.reference_run['strategies']),set(e.STRATEGIES))

    def test_group_conservation(self):
        for run in self.report['runs']:
            for result in run['strategies'].values():
                s = result['summary']
                for dimension in ('blood_group','age_group','region'):
                    rows = [r for r in result['group_access']['groups'] if r['dimension']==dimension]
                    self.assertEqual(sum(r['total_recipients'] for r in rows),s['recipient_count'])
                    self.assertEqual(sum(r['active_recipients'] for r in rows),s['active_recipient_count'])
                    self.assertEqual(sum(r['assigned_recipients'] for r in rows),s['assigned_units'])

    def test_reason_conservation(self):
        for run in self.shortage['runs']:
            for result in run['strategies'].values():
                self.assertEqual(sum(result['unassigned_reasons'].values()),result['summary']['unassigned_units'])

    def test_reference_utilization(self):
        for result in self.report['aggregate'].values():
            self.assertEqual(result['performance']['simulated_utilization_pct']['mean'],100)

    def test_reference_abo(self):
        self.assertEqual(self.report['aggregate']['identical_abo_first']['performance']['identical_abo_pct']['mean'],100)

    def test_shortage(self):
        for result in self.shortage['aggregate'].values():
            self.assertEqual(result['performance']['assigned_units']['mean'],104)
            self.assertEqual(result['performance']['active_recipient_coverage_pct']['mean'],100)

    def test_safety_flags(self):
        self.assertTrue(self.report['research_only'])
        self.assertEqual(self.report['dataset_type'],'fully_synthetic')
        for key in ('clinical_use_allowed','operational_allocation_enabled','clinical_validation_completed','official_policy_ranking'):
            self.assertIs(self.report[key],False)

    def test_fingerprint(self):
        self.assertEqual(self.report['policy_fingerprint'],policy_fingerprint(load_policy()))
        for run in self.report['runs']:
            self.assertEqual(run['policy_fingerprint'],self.report['policy_fingerprint'])

    def test_reproducibility(self):
        self.assertEqual(e.run_experiments(5,10,(42,)),e.run_experiments(5,10,(42,)))

    def test_invalid_counts(self):
        for args in ((0,10),(10,0),(True,10)):
            with self.subTest(args=args), self.assertRaises(ValueError): e.run_experiments(*args)

    def test_invalid_seed(self):
        with self.assertRaises(ValueError): e.run_experiments(5,10,(True,))

    def test_empty_seeds(self):
        with self.assertRaises(ValueError): e.run_experiments(5,10,())

    def test_duplicate_seeds(self):
        with self.assertRaises(ValueError): e.run_experiments(5,10,(42,42))

    def test_seed_limit(self):
        with self.assertRaises(ValueError): e.run_experiments(5,10,range(21))

    def test_batch_limit(self):
        with self.assertRaises(ValueError): e.run_experiments(1000,1000,(1,2,3))

    def test_policy_failure(self):
        with patch.object(e,'load_policy',side_effect=ValueError('invalid policy')):
            with self.assertRaises(ValueError): e.run_experiments(5,10,(42,))

    def test_policy_change_between_runs(self):
        with patch.object(e,'evaluate_scenario',return_value={'policy_fingerprint':'changed'}):
            with self.assertRaisesRegex(ValueError,'changed between runs'): e.run_experiments(5,10,(42,))

    def test_exports(self):
        with tempfile.TemporaryDirectory() as folder:
            p=e.export_report(self.report,Path(folder)/'report')
            self.assertEqual(json.loads((p/'evaluation.json').read_text(encoding='utf-8')),self.report)
            for name,count in [('strategy_metrics.csv',9),('group_metrics.csv',90),('unassigned_reasons.csv',18)]:
                with (p/name).open(newline='',encoding='utf-8') as f:
                    self.assertEqual(len(list(csv.DictReader(f))),count)

    def test_overwrite_protection(self):
        with tempfile.TemporaryDirectory() as folder:
            p=e.export_report(self.report,Path(folder)/'report')
            before={x.name:x.read_bytes() for x in p.iterdir()}
            with self.assertRaises(FileExistsError): e.export_report(self.shortage,p)
            self.assertEqual(before,{x.name:x.read_bytes() for x in p.iterdir()})


if __name__ == '__main__':
    unittest.main()

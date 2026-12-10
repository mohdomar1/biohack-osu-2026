"""Automated tests for synthetic research scenarios."""

import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path

from india_research.synthetic_data import (
    BLOOD_GROUPS, REGIONS, DONOR_FIELDS, RECIPIENT_FIELDS,
    MAX_RECORDS, generate_donors, generate_recipients,
    validate_dataset, dataset_summary, create_metadata, save_dataset,
)
from india_research.policy_engine import load_policy, policy_fingerprint


class TestSyntheticData(unittest.TestCase):
    def setUp(self):
        self.donors = generate_donors(100, 42)
        self.recipients = generate_recipients(200, 42)

    def reject_record(self, group, field, value):
        donors = copy.deepcopy(self.donors)
        recipients = copy.deepcopy(self.recipients)
        records = donors if group == "donor" else recipients
        records[0][field] = value
        with self.assertRaises(ValueError):
            validate_dataset(donors, recipients)

    def test_donor_count(self):
        self.assertEqual(len(self.donors), 100)

    def test_recipient_count(self):
        self.assertEqual(len(self.recipients), 200)

    def test_donor_reproducibility(self):
        self.assertEqual(self.donors, generate_donors(100, 42))

    def test_recipient_reproducibility(self):
        self.assertEqual(self.recipients, generate_recipients(200, 42))

    def test_different_donor_seed(self):
        self.assertNotEqual(self.donors, generate_donors(100, 43))

    def test_different_recipient_seed(self):
        self.assertNotEqual(self.recipients, generate_recipients(200, 43))

    def test_invalid_counts(self):
        for generator in (generate_donors, generate_recipients):
            for count in (0, -1, MAX_RECORDS + 1, True, 2.5, "10"):
                with self.subTest(generator=generator.__name__, count=count):
                    with self.assertRaises(ValueError):
                        generator(count, 42)

    def test_invalid_seeds(self):
        for generator in (generate_donors, generate_recipients):
            for seed in (True, 1.5, "42", None):
                with self.subTest(generator=generator.__name__, seed=seed):
                    with self.assertRaises(ValueError):
                        generator(1, seed)

    def test_minimum_counts(self):
        self.assertTrue(validate_dataset(generate_donors(1), generate_recipients(1)))

    def test_maximum_counts(self):
        self.assertTrue(validate_dataset(generate_donors(MAX_RECORDS), generate_recipients(MAX_RECORDS)))

    def test_valid_dataset(self):
        self.assertTrue(validate_dataset(self.donors, self.recipients))

    def test_exact_schemas(self):
        self.assertTrue(all(set(d) == set(DONOR_FIELDS) for d in self.donors))
        self.assertTrue(all(set(r) == set(RECIPIENT_FIELDS) for r in self.recipients))

    def test_unique_ids(self):
        self.assertEqual(len({d["donor_id"] for d in self.donors}), 100)
        self.assertEqual(len({r["recipient_id"] for r in self.recipients}), 200)

    def test_duplicate_donor_rejected(self):
        self.reject_record("donor", "donor_id", self.donors[1]["donor_id"])

    def test_duplicate_recipient_rejected(self):
        self.reject_record("recipient", "recipient_id", self.recipients[1]["recipient_id"])

    def test_invalid_id_prefixes(self):
        self.reject_record("donor", "donor_id", "D-001")
        self.reject_record("recipient", "recipient_id", "R-001")

    def test_non_synthetic_records_rejected(self):
        self.reject_record("donor", "synthetic", False)
        self.reject_record("recipient", "synthetic", False)

    def test_invalid_blood_groups(self):
        self.reject_record("donor", "blood_group", "X")
        self.reject_record("recipient", "blood_group", "X")

    def test_invalid_regions(self):
        self.reject_record("donor", "region", "UNKNOWN")
        self.reject_record("recipient", "region", "UNKNOWN")

    def test_invalid_ages(self):
        for age in (17, 76, True, "30"):
            self.reject_record("donor", "age", age)
        for age in (1, 76, False, "30"):
            self.reject_record("recipient", "age", age)

    def test_invalid_donation_type(self):
        self.reject_record("donor", "donation_type", "living")

    def test_invalid_durations(self):
        for field in ("dialysis_months", "waiting_months"):
            for value in (-1, 121, True, "12", 1.5):
                self.reject_record("recipient", field, value)
            self.reject_record("recipient", field, self.recipients[0]["age"] * 12 + 1)

    def test_invalid_boolean_fields(self):
        self.reject_record("recipient", "active_waitlist", 1)
        self.reject_record("recipient", "previous_living_donor", "False")
        self.reject_record("donor", "synthetic", 1)
        self.reject_record("recipient", "synthetic", "True")

    def test_invalid_graft_failure_count(self):
        for value in (-1, 3, True, "1"):
            self.reject_record("recipient", "prior_graft_failures", value)

    def test_missing_and_extra_fields(self):
        for group, field in (("donor", "age"), ("recipient", "age")):
            donors = copy.deepcopy(self.donors)
            recipients = copy.deepcopy(self.recipients)
            records = donors if group == "donor" else recipients
            del records[0][field]
            with self.assertRaises(ValueError):
                validate_dataset(donors, recipients)
        self.reject_record("donor", "unexpected_field", "invalid")
        self.reject_record("recipient", "unexpected_field", "invalid")

    def test_summary_totals(self):
        summary = dataset_summary(self.donors, self.recipients)
        self.assertEqual(summary["donor_count"], 100)
        self.assertEqual(summary["recipient_count"], 200)
        self.assertEqual(summary["active_recipients"] + summary["inactive_recipients"], 200)
        self.assertEqual(summary["paediatric_recipients"], sum(r["age"] < 18 for r in self.recipients))
        for key, total in (("donor_blood_groups", 100), ("recipient_blood_groups", 200),
                           ("donor_regions", 100), ("recipient_regions", 200)):
            self.assertEqual(sum(summary[key].values()), total)
        self.assertEqual(set(summary["donor_blood_groups"]), set(BLOOD_GROUPS))
        self.assertTrue(set(summary["recipient_regions"]).issubset(REGIONS))

    def test_metadata_provenance(self):
        metadata = create_metadata(self.donors, self.recipients, 42)
        self.assertEqual(metadata["dataset_type"], "fully_synthetic")
        self.assertEqual(metadata["random_seed"], 42)
        self.assertIs(metadata["research_only"], True)
        for key in ("clinical_use_allowed", "operational_allocation_enabled", "clinical_validation_completed"):
            self.assertIs(metadata[key], False)
        self.assertEqual(metadata["policy_reference_id"], load_policy()["policy_id"])
        self.assertEqual(metadata["policy_fingerprint"], policy_fingerprint(load_policy()))
        self.assertTrue(metadata["assumptions"])
        self.assertTrue(metadata["limitations"])

    def test_save_dataset_files(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "scenario"
            metadata = save_dataset(self.donors, self.recipients, 42, output)
            self.assertEqual({p.name for p in output.iterdir()}, {"donors.csv", "recipients.csv", "metadata.json"})
            for name, records, fields in (("donors.csv", self.donors, DONOR_FIELDS),
                                          ("recipients.csv", self.recipients, RECIPIENT_FIELDS)):
                with (output / name).open(encoding="utf-8", newline="") as file:
                    reader = csv.DictReader(file)
                    self.assertEqual(tuple(reader.fieldnames), fields)
                    self.assertEqual(list(reader), [{k: str(v) for k, v in r.items()} for r in records])
            self.assertEqual(json.loads((output / "metadata.json").read_text(encoding="utf-8")), metadata)

    def test_overwrite_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "scenario"
            save_dataset(self.donors, self.recipients, 42, output)
            before = {p.name: p.read_bytes() for p in output.iterdir()}
            with self.assertRaises(FileExistsError):
                save_dataset(generate_donors(2, 43), generate_recipients(3, 43), 43, output)
            self.assertEqual(before, {p.name: p.read_bytes() for p in output.iterdir()})

    def test_invalid_dataset_not_written(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "invalid"
            self.donors[0]["synthetic"] = False
            with self.assertRaises(ValueError):
                save_dataset(self.donors, self.recipients, 42, output)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()

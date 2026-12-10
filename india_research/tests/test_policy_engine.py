"""Tests for the Match India research policy engine."""

import copy
import tempfile
import unittest
from pathlib import Path

from india_research.policy_engine import (
    PolicyValidationError,
    load_policy,
    pending_reviews,
    policy_fingerprint,
    policy_summary,
    validate_policy,
)


class TestPolicyEngine(unittest.TestCase):

    def setUp(self):
        self.policy = load_policy()

    def assert_invalid(self, field, value):
        self.policy[field] = value
        with self.assertRaises(PolicyValidationError):
            validate_policy(self.policy)

    def test_valid_default_policy(self):
        self.assertTrue(validate_policy(self.policy))

    def test_policy_id(self):
        self.assertEqual(self.policy["policy_id"], "notto_reference_research_v1")

    def test_missing_required_field(self):
        del self.policy["policy_id"]
        with self.assertRaises(PolicyValidationError):
            validate_policy(self.policy)

    def test_invalid_country(self):
        self.assert_invalid("country", "USA")

    def test_research_mode_required(self):
        self.assert_invalid("research_only", False)

    def test_clinical_use_rejected(self):
        self.assert_invalid("clinical_use_allowed", True)

    def test_operational_allocation_rejected(self):
        self.assert_invalid("allocation_enabled", True)

    def test_false_clinical_validation_claim(self):
        self.assert_invalid("clinical_validation_completed", True)

    def test_unverified_applicability_claim(self):
        self.assert_invalid("current_applicability_verified", True)

    def test_invalid_boolean_type(self):
        self.assert_invalid("research_only", "true")

    def test_integer_boolean_rejected(self):
        self.assert_invalid("research_only", 1)

    def test_invalid_version(self):
        self.assert_invalid("configuration_version", "invalid")

    def test_invalid_effective_date(self):
        self.assert_invalid("official_effective_date", "2026-02-30")

    def test_missing_sources(self):
        self.assert_invalid("sources", [])

    def test_invalid_source_url(self):
        self.policy["sources"][0]["url"] = "invalid-url"
        with self.assertRaises(PolicyValidationError):
            validate_policy(self.policy)

    def test_invalid_verification(self):
        self.assert_invalid("verification", {})

    def test_missing_limitations(self):
        self.assert_invalid("limitations", [])

    def test_pending_reviews(self):
        self.assertEqual(
            pending_reviews(self.policy),
            [
                "clinical_expert_review",
                "complete_policy_review",
                "jurisdiction_specific_review",
            ],
        )

    def test_fingerprint_length(self):
        self.assertEqual(len(policy_fingerprint(self.policy)), 64)

    def test_fingerprint_deterministic(self):
        duplicate = copy.deepcopy(self.policy)
        self.assertEqual(
            policy_fingerprint(self.policy),
            policy_fingerprint(duplicate),
        )

    def test_fingerprint_changes(self):
        original = policy_fingerprint(self.policy)
        self.policy["configuration_version"] = "0.1.1"
        self.assertNotEqual(original, policy_fingerprint(self.policy))

    def test_policy_summary(self):
        summary = policy_summary(self.policy)
        self.assertTrue(summary["research_only"])
        self.assertFalse(summary["clinical_use_allowed"])
        self.assertFalse(summary["allocation_enabled"])
        self.assertEqual(summary["source_count"], 2)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "missing.json"
            with self.assertRaises(PolicyValidationError):
                load_policy(path)

    def test_invalid_json(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "invalid.json"
            path.write_text("{ invalid json", encoding="utf-8")
            with self.assertRaises(PolicyValidationError):
                load_policy(path)

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "duplicate.json"
            path.write_text(
                '{"research_only":true,"research_only":false}',
                encoding="utf-8",
            )
            with self.assertRaises(PolicyValidationError):
                load_policy(path)


if __name__ == "__main__":
    unittest.main()

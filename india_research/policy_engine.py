"""Policy configuration validation for Match India.

Research-only infrastructure.
This module does not authorize or perform clinical organ allocation.
"""

import hashlib
import json
import re

from datetime import date
from pathlib import Path
from urllib.parse import urlparse


DEFAULT_POLICY_PATH = (
    Path(__file__).resolve().parent
    / "policies"
    / "notto_reference.json"
)


class PolicyValidationError(ValueError):
    """Raised when a policy configuration is invalid."""


REQUIRED_FIELDS = {
    "policy_id",
    "name",
    "country",
    "configuration_version",
    "official_policy_version",
    "official_effective_date",
    "jurisdiction",
    "research_only",
    "clinical_use_allowed",
    "clinical_validation_completed",
    "current_applicability_verified",
    "allocation_enabled",
    "sources",
    "verification",
    "limitations",
}


BOOLEAN_FIELDS = {
    "research_only",
    "clinical_use_allowed",
    "clinical_validation_completed",
    "current_applicability_verified",
    "allocation_enabled",
}


VERIFICATION_FIELDS = {
    "published_reference_identified",
    "complete_policy_review",
    "jurisdiction_specific_review",
    "clinical_expert_review",
}


def validate_nonempty_string(value, field):
    """Validate a required nonempty string."""

    if not isinstance(value, str) or not value.strip():
        raise PolicyValidationError(
            f"{field} must be a nonempty string."
        )


def validate_sources(sources):
    """Validate the structure of policy source references."""

    if not isinstance(sources, list) or not sources:
        raise PolicyValidationError(
            "At least one policy source is required."
        )

    for index, source in enumerate(sources):

        if not isinstance(source, dict):
            raise PolicyValidationError(
                f"Source {index + 1} must be an object."
            )

        for field in ("organisation", "title", "url"):
            validate_nonempty_string(
                source.get(field),
                f"sources[{index}].{field}",
            )

        parsed = urlparse(source["url"])

        if parsed.scheme != "https" or not parsed.hostname:
            raise PolicyValidationError(
                f"Source {index + 1} must have a valid HTTPS URL."
            )


def validate_verification(verification):
    """Validate policy review metadata."""

    if not isinstance(verification, dict):
        raise PolicyValidationError(
            "Verification must be an object."
        )

    missing = VERIFICATION_FIELDS - verification.keys()

    if missing:
        raise PolicyValidationError(
            "Missing verification fields: "
            + ", ".join(sorted(missing))
        )

    for field in VERIFICATION_FIELDS:
        if type(verification[field]) is not bool:
            raise PolicyValidationError(
                f"verification.{field} must be a boolean."
            )


def validate_policy(policy):
    """Validate a research-only policy configuration."""

    if not isinstance(policy, dict):
        raise PolicyValidationError(
            "Policy configuration must be a JSON object."
        )

    missing = REQUIRED_FIELDS - policy.keys()

    if missing:
        raise PolicyValidationError(
            "Missing required fields: "
            + ", ".join(sorted(missing))
        )

    for field in (
        "policy_id",
        "name",
        "country",
        "configuration_version",
        "jurisdiction",
    ):
        validate_nonempty_string(policy[field], field)

    if policy["country"] != "India":
        raise PolicyValidationError(
            "This module requires an Indian research configuration."
        )

    version = policy["configuration_version"]

    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise PolicyValidationError(
            "Configuration version must use MAJOR.MINOR.PATCH."
        )

    official_version = policy["official_policy_version"]

    if official_version is not None:
        validate_nonempty_string(
            official_version,
            "official_policy_version",
        )

    effective_date = policy["official_effective_date"]

    if effective_date is not None:

        if (
            not isinstance(effective_date, str)
            or not re.fullmatch(
                r"\d{4}-\d{2}-\d{2}",
                effective_date,
            )
        ):
            raise PolicyValidationError(
                "Official effective date must use YYYY-MM-DD."
            )

        try:
            date.fromisoformat(effective_date)
        except ValueError as exc:
            raise PolicyValidationError(
                "Official effective date is invalid."
            ) from exc

    for field in BOOLEAN_FIELDS:
        if type(policy[field]) is not bool:
            raise PolicyValidationError(
                f"{field} must be a boolean."
            )

    # Research-only safety restrictions.

    if policy["research_only"] is not True:
        raise PolicyValidationError(
            "Research-only mode must remain enabled."
        )

    if policy["clinical_use_allowed"] is not False:
        raise PolicyValidationError(
            "Clinical use is prohibited in this prototype."
        )

    if policy["allocation_enabled"] is not False:
        raise PolicyValidationError(
            "Operational allocation must remain disabled."
        )

    if policy["clinical_validation_completed"] is not False:
        raise PolicyValidationError(
            "Clinical validation has not been established."
        )

    if policy["current_applicability_verified"] is not False:
        raise PolicyValidationError(
            "Current policy applicability has not been established."
        )

    validate_sources(policy["sources"])

    validate_verification(policy["verification"])

    limitations = policy["limitations"]

    if not isinstance(limitations, list) or not limitations:
        raise PolicyValidationError(
            "Policy limitations must be documented."
        )

    for index, limitation in enumerate(limitations):
        validate_nonempty_string(
            limitation,
            f"limitations[{index}]",
        )

    return True


def reject_duplicate_keys(pairs):
    """Reject ambiguous JSON objects with duplicate keys."""

    result = {}

    for key, value in pairs:

        if key in result:
            raise PolicyValidationError(
                f"Duplicate JSON key: {key}"
            )

        result[key] = value

    return result


def load_policy(path=None):
    """Load and validate a policy configuration."""

    policy_path = (
        Path(path)
        if path is not None
        else DEFAULT_POLICY_PATH
    )

    try:
        with policy_path.open(
            "r",
            encoding="utf-8",
        ) as file:

            policy = json.load(
                file,
                object_pairs_hook=reject_duplicate_keys,
            )

    except OSError as exc:
        raise PolicyValidationError(
            f"Cannot read policy file: {policy_path}"
        ) from exc

    except json.JSONDecodeError as exc:
        raise PolicyValidationError(
            f"Invalid policy JSON: {exc}"
        ) from exc

    validate_policy(policy)

    return policy


def policy_fingerprint(policy):
    """Generate a deterministic SHA256 configuration fingerprint."""

    validate_policy(policy)

    canonical = json.dumps(
        policy,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )

    return hashlib.sha256(
        canonical.encode("utf-8")
    ).hexdigest()


def pending_reviews(policy):
    """Return policy reviews not marked as completed."""

    validate_policy(policy)

    return sorted(
        field
        for field in VERIFICATION_FIELDS
        if not policy["verification"][field]
    )


def policy_summary(policy):
    """Return validated research configuration metadata."""

    validate_policy(policy)

    return {
        "policy_id": policy["policy_id"],
        "name": policy["name"],
        "country": policy["country"],
        "configuration_version": (
            policy["configuration_version"]
        ),
        "jurisdiction": policy["jurisdiction"],
        "official_policy_version": (
            policy["official_policy_version"]
        ),
        "official_effective_date": (
            policy["official_effective_date"]
        ),
        "research_only": True,
        "clinical_use_allowed": False,
        "allocation_enabled": False,
        "current_applicability_verified": False,
        "source_count": len(policy["sources"]),
        "pending_reviews": pending_reviews(policy),
        "fingerprint": policy_fingerprint(policy),
    }


def main():
    """Display the current research configuration status."""

    policy = load_policy()

    summary = policy_summary(policy)

    print("=" * 60)
    print("MATCH INDIA - RESEARCH POLICY CONFIGURATION")
    print("=" * 60)

    print(json.dumps(summary, indent=4))

    print()
    print("Configuration validation: PASSED")
    print("Clinical use: DISABLED")
    print("Operational allocation: DISABLED")
    print("Research metadata only")


if __name__ == "__main__":
    main()

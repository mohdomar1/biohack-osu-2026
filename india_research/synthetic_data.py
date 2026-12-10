"""Reproducible synthetic scenarios for Match India.

All generated records are artificial.
Distributions are experimental assumptions, not Indian registry data.
No clinical decisions or actual allocation are performed.
"""

import argparse
import csv
import json
import random

from collections import Counter
from pathlib import Path

from india_research.policy_engine import (
    load_policy,
    policy_fingerprint,
)


GENERATOR_VERSION = "0.1.0"

BLOOD_GROUPS = ("A", "B", "AB", "O")

REGIONS = (
    "SIM_REGION_1",
    "SIM_REGION_2",
    "SIM_REGION_3",
    "SIM_REGION_4",
)

MAX_RECORDS = 10000

DONOR_FIELDS = (
    "donor_id",
    "age",
    "blood_group",
    "region",
    "donation_type",
    "synthetic",
)

RECIPIENT_FIELDS = (
    "recipient_id",
    "age",
    "blood_group",
    "region",
    "dialysis_months",
    "waiting_months",
    "active_waitlist",
    "prior_graft_failures",
    "previous_living_donor",
    "synthetic",
)


def validate_count(value, field):
    """Reject invalid or excessively large dataset sizes."""

    if type(value) is not int:
        raise ValueError(f"{field} must be an integer.")

    if not 1 <= value <= MAX_RECORDS:
        raise ValueError(
            f"{field} must be between 1 and {MAX_RECORDS}."
        )


def validate_seed(seed):
    """Require an integer random seed."""

    if type(seed) is not int:
        raise ValueError("Random seed must be an integer.")


def generate_donors(count=100, seed=42):
    """Generate artificial deceased donor records."""

    validate_count(count, "Donor count")
    validate_seed(seed)

    rng = random.Random(seed)
    donors = []

    for index in range(1, count + 1):
        donors.append({
            "donor_id": f"SYN-D-{index:06d}",
            "age": rng.randint(18, 75),
            "blood_group": rng.choice(BLOOD_GROUPS),
            "region": rng.choice(REGIONS),
            "donation_type": "deceased",
            "synthetic": True,
        })

    return donors


def generate_recipients(count=200, seed=42):
    """Generate artificial recipient research scenarios."""

    validate_count(count, "Recipient count")
    validate_seed(seed)

    rng = random.Random(seed + 1)
    recipients = []

    for index in range(1, count + 1):

        age = rng.randint(2, 75)

        dialysis_months = rng.randint(
            0, min(120, age * 12)
        )

        waiting_months = rng.randint(
            0, min(120, age * 12)
        )

        recipients.append({
            "recipient_id": f"SYN-R-{index:06d}",
            "age": age,
            "blood_group": rng.choice(BLOOD_GROUPS),
            "region": rng.choice(REGIONS),
            "dialysis_months": dialysis_months,
            "waiting_months": waiting_months,
            "active_waitlist": rng.random() < 0.85,
            "prior_graft_failures": (
                rng.choice((1, 2))
                if rng.random() < 0.10
                else 0
            ),
            "previous_living_donor": rng.random() < 0.02,
            "synthetic": True,
        })

    return recipients


def validate_dataset(donors, recipients):
    """Validate generated data structure and basic invariants."""

    validate_count(len(donors), "Donor count")
    validate_count(len(recipients), "Recipient count")

    donor_ids = set()
    recipient_ids = set()

    for donor in donors:

        if set(donor) != set(DONOR_FIELDS):
            raise ValueError("Invalid donor schema.")

        donor_id = donor["donor_id"]

        if (
            not isinstance(donor_id, str)
            or not donor_id.startswith("SYN-D-")
            or donor_id in donor_ids
        ):
            raise ValueError("Invalid or duplicate donor ID.")

        donor_ids.add(donor_id)

        if donor["synthetic"] is not True:
            raise ValueError("Non-synthetic donor rejected.")

        if donor["blood_group"] not in BLOOD_GROUPS:
            raise ValueError("Invalid donor blood group.")

        if donor["region"] not in REGIONS:
            raise ValueError("Invalid donor region.")

        if (
            type(donor["age"]) is not int
            or not 18 <= donor["age"] <= 75
        ):
            raise ValueError("Invalid synthetic donor age.")

        if donor["donation_type"] != "deceased":
            raise ValueError("Unsupported donation type.")

    for recipient in recipients:

        if set(recipient) != set(RECIPIENT_FIELDS):
            raise ValueError("Invalid recipient schema.")

        recipient_id = recipient["recipient_id"]

        if (
            not isinstance(recipient_id, str)
            or not recipient_id.startswith("SYN-R-")
            or recipient_id in recipient_ids
        ):
            raise ValueError("Invalid or duplicate recipient ID.")

        recipient_ids.add(recipient_id)

        if recipient["synthetic"] is not True:
            raise ValueError("Non-synthetic recipient rejected.")

        if recipient["blood_group"] not in BLOOD_GROUPS:
            raise ValueError("Invalid recipient blood group.")

        if recipient["region"] not in REGIONS:
            raise ValueError("Invalid recipient region.")

        age = recipient["age"]

        if type(age) is not int or not 2 <= age <= 75:
            raise ValueError("Invalid synthetic recipient age.")

        for field in ("dialysis_months", "waiting_months"):

            value = recipient[field]

            if (
                type(value) is not int
                or not 0 <= value <= min(120, age * 12)
            ):
                raise ValueError(f"Invalid {field}.")

        for field in (
            "active_waitlist",
            "previous_living_donor",
        ):
            if type(recipient[field]) is not bool:
                raise ValueError(f"Invalid {field}.")

        failures = recipient["prior_graft_failures"]

        if type(failures) is not int or not 0 <= failures <= 2:
            raise ValueError("Invalid graft failure count.")

    return True


def dataset_summary(donors, recipients):
    """Summarize generated synthetic scenarios."""

    validate_dataset(donors, recipients)

    return {
        "donor_count": len(donors),
        "recipient_count": len(recipients),
        "active_recipients": sum(
            r["active_waitlist"] for r in recipients
        ),
        "inactive_recipients": sum(
            not r["active_waitlist"] for r in recipients
        ),
        "paediatric_recipients": sum(
            r["age"] < 18 for r in recipients
        ),
        "donor_blood_groups": {
            group: sum(
                d["blood_group"] == group for d in donors
            )
            for group in BLOOD_GROUPS
        },
        "recipient_blood_groups": {
            group: sum(
                r["blood_group"] == group for r in recipients
            )
            for group in BLOOD_GROUPS
        },
        "donor_regions": dict(
            Counter(d["region"] for d in donors)
        ),
        "recipient_regions": dict(
            Counter(r["region"] for r in recipients)
        ),
    }


def create_metadata(donors, recipients, seed):
    """Document provenance and research assumptions."""

    validate_seed(seed)

    policy = load_policy()

    return {
        "generator_version": GENERATOR_VERSION,
        "dataset_type": "fully_synthetic",
        "country_context": "India",
        "research_only": True,
        "clinical_use_allowed": False,
        "operational_allocation_enabled": False,
        "clinical_validation_completed": False,
        "random_seed": seed,
        "policy_reference_id": policy["policy_id"],
        "policy_fingerprint": policy_fingerprint(policy),
        "summary": dataset_summary(donors, recipients),
        "assumptions": {
            "blood_groups": "Equal sampling probability",
            "regions": "Four fictional regions",
            "donor_age_range": [18, 75],
            "recipient_age_range": [2, 75],
            "maximum_dialysis_months": 120,
            "maximum_waiting_months": 120,
            "active_waitlist_probability": 0.85,
            "prior_graft_failure_probability": 0.10,
            "previous_living_donor_probability": 0.02,
        },
        "limitations": [
            "No real patient or transplant registry records.",
            "Distributions are artificial research assumptions.",
            "Age ranges are not official eligibility limits.",
            "Regions do not represent official jurisdictions.",
            "Previous graft failures are not verified policy qualifiers.",
            "Clinical compatibility has not been established.",
            "No actual graft survival outcomes are generated.",
            "Not representative of Indian clinical populations.",
        ],
    }


def write_csv(path, records, fields):
    """Write records without replacing existing files."""

    with path.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def save_dataset(donors, recipients, seed, output_dir):
    """Save a new synthetic research dataset."""

    metadata = create_metadata(donors, recipients, seed)

    output_path = Path(output_dir)

    # Refuse to overwrite an existing dataset directory.
    output_path.mkdir(parents=True, exist_ok=False)

    write_csv(
        output_path / "donors.csv",
        donors,
        DONOR_FIELDS,
    )

    write_csv(
        output_path / "recipients.csv",
        recipients,
        RECIPIENT_FIELDS,
    )

    with (output_path / "metadata.json").open(
        "x", encoding="utf-8"
    ) as file:
        json.dump(metadata, file, indent=2, allow_nan=False)
        file.write("\n")

    return metadata


def main():
    parser = argparse.ArgumentParser(
        description="Generate Match India synthetic research scenarios."
    )

    parser.add_argument("--n-donors", type=int, default=100)
    parser.add_argument("--n-recipients", type=int, default=200)
    parser.add_argument("--seed", type=int, default=42)

    parser.add_argument(
        "--output-dir",
        default="data/india_research/seed42",
    )

    args = parser.parse_args()

    try:
        donors = generate_donors(args.n_donors, args.seed)

        recipients = generate_recipients(
            args.n_recipients,
            args.seed,
        )

        metadata = save_dataset(
            donors,
            recipients,
            args.seed,
            args.output_dir,
        )

    except (ValueError, OSError) as exc:
        parser.exit(1, f"Generation failed: {exc}\n")

    print("=" * 60)
    print("MATCH INDIA - SYNTHETIC DATA GENERATOR")
    print("=" * 60)

    print(json.dumps(metadata["summary"], indent=2))

    print()
    print("Dataset validation: PASSED")
    print("Data provenance: FULLY SYNTHETIC")
    print("Clinical use: DISABLED")
    print("Operational allocation: DISABLED")
    print(f"Output directory: {args.output_dir}")
    print("SYNTHETIC DATA GENERATION COMPLETE")


if __name__ == "__main__":
    main()

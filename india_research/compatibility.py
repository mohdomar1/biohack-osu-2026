"""Synthetic compatibility screening for Match India.

This is an educational ABO research filter, not a clinical
compatibility test or an official allocation eligibility decision.
"""

from india_research.synthetic_data import (
    BLOOD_GROUPS,
    validate_dataset,
    generate_donors,
    generate_recipients,
)

from india_research.policy_engine import load_policy


ABO_COMPATIBILITY = {
    "O": ("O", "A", "B", "AB"),
    "A": ("A", "AB"),
    "B": ("B", "AB"),
    "AB": ("AB",),
}


def validate_blood_group(group):
    """Reject unsupported blood groups."""

    if group not in BLOOD_GROUPS:
        raise ValueError(f"Invalid blood group: {group}")


def abo_compatible(donor_group, recipient_group):
    """Check the simplified research ABO matrix."""

    validate_blood_group(donor_group)
    validate_blood_group(recipient_group)

    return recipient_group in ABO_COMPATIBILITY[donor_group]


def blood_group_relationship(donor_group, recipient_group):
    """Describe the relationship between two blood groups."""

    validate_blood_group(donor_group)
    validate_blood_group(recipient_group)

    if donor_group == recipient_group:
        return "identical"

    if abo_compatible(donor_group, recipient_group):
        return "compatible"

    return "excluded_by_abo_filter"


def _evaluate_validated_pair(donor, recipient):
    """Evaluate a previously validated synthetic pair."""

    compatible = abo_compatible(
        donor["blood_group"],
        recipient["blood_group"],
    )

    active = recipient["active_waitlist"]

    same_region = donor["region"] == recipient["region"]

    reasons = []

    if not compatible:
        reasons.append("abo_filter_not_satisfied")

    if not active:
        reasons.append("inactive_synthetic_waitlist")

    passes_filter = compatible and active

    return {
        "donor_id": donor["donor_id"],
        "recipient_id": recipient["recipient_id"],
        "synthetic": True,
        "abo_compatible": compatible,
        "blood_group_relationship": blood_group_relationship(
            donor["blood_group"],
            recipient["blood_group"],
        ),
        "active_waitlist": active,
        "same_synthetic_region": same_region,
        "passes_research_filter": passes_filter,
        "exclusion_reasons": reasons,
        "clinical_eligibility": "not_assessed",
        "hla_compatibility": "not_assessed",
        "crossmatch_status": "not_assessed",
        "clinical_use_allowed": False,
        "operational_allocation_enabled": False,
    }


def evaluate_pair(donor, recipient):
    """Validate and evaluate one synthetic donor-recipient pair."""

    load_policy()

    validate_dataset([donor], [recipient])

    return _evaluate_validated_pair(donor, recipient)


def summarize_compatibility(donors, recipients):
    """Summarize research screening without ranking recipients."""

    load_policy()

    validate_dataset(donors, recipients)

    total_pairs = len(donors) * len(recipients)

    if total_pairs > 1000000:
        raise ValueError(
            "Research screening is limited to 1,000,000 pairs."
        )

    summary = {
        "donor_count": len(donors),
        "recipient_count": len(recipients),
        "total_pairs": total_pairs,
        "abo_compatible_pairs": 0,
        "abo_excluded_pairs": 0,
        "active_waitlist_pairs": 0,
        "inactive_waitlist_pairs": 0,
        "identical_blood_group_pairs": 0,
        "same_synthetic_region_pairs": 0,
        "passed_research_filter": 0,
        "excluded_research_filter": 0,
        "research_only": True,
        "clinical_eligibility": "not_assessed",
        "clinical_use_allowed": False,
        "operational_allocation_enabled": False,
    }

    for donor in donors:
        for recipient in recipients:

            result = _evaluate_validated_pair(
                donor,
                recipient,
            )

            if result["abo_compatible"]:
                summary["abo_compatible_pairs"] += 1
            else:
                summary["abo_excluded_pairs"] += 1

            if result["active_waitlist"]:
                summary["active_waitlist_pairs"] += 1
            else:
                summary["inactive_waitlist_pairs"] += 1

            if result["blood_group_relationship"] == "identical":
                summary["identical_blood_group_pairs"] += 1

            if result["same_synthetic_region"]:
                summary["same_synthetic_region_pairs"] += 1

            if result["passes_research_filter"]:
                summary["passed_research_filter"] += 1
            else:
                summary["excluded_research_filter"] += 1

    return summary


def main():
    import json

    donors = generate_donors(100, 42)

    recipients = generate_recipients(200, 42)

    summary = summarize_compatibility(
        donors,
        recipients,
    )

    print("=" * 60)
    print("MATCH INDIA - SYNTHETIC COMPATIBILITY SCREENING")
    print("=" * 60)

    print(json.dumps(summary, indent=2))

    print()
    print("Research compatibility screening: COMPLETE")
    print("Clinical eligibility: NOT ASSESSED")
    print("Clinical use: DISABLED")
    print("Operational allocation: DISABLED")


if __name__ == "__main__":
    main()

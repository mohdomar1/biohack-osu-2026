"""Synthetic assignment simulation for Match India.

This module compares experimental ordering strategies.
Each donor record represents one hypothetical kidney unit.
No clinical decisions or operational allocations are performed.
"""

import argparse
import json

from india_research.policy_engine import (
    load_policy,
    policy_fingerprint,
)

from india_research.synthetic_data import (
    generate_donors,
    generate_recipients,
    validate_dataset,
)

from india_research.matching import (
    STRATEGIES,
    MAX_PAIRS,
    validate_strategy,
    _rank_validated_candidates,
)


SIMULATION_VERSION = "0.1.0"


def average(values):
    """Calculate an average or return None for empty data."""

    return round(sum(values) / len(values), 2) if values else None


def simulate_allocation(
    donors,
    recipients,
    strategy="waiting_time",
):
    """Simulate unique assignments using synthetic records."""

    policy = load_policy()

    validate_strategy(strategy)

    validate_dataset(donors, recipients)

    if len(donors) * len(recipients) > MAX_PAIRS:
        raise ValueError(
            "Simulation exceeds the maximum pair limit."
        )

    assigned_recipient_ids = set()

    assignments = []

    unassigned = []

    ordered_donors = sorted(
        donors,
        key=lambda donor: donor["donor_id"],
    )

    for donor in ordered_donors:

        candidates = _rank_validated_candidates(
            donor,
            recipients,
            strategy,
        )

        selected = next(
            (
                candidate
                for candidate in candidates
                if candidate["recipient_id"]
                not in assigned_recipient_ids
            ),
            None,
        )

        if selected is None:

            reason = (
                "all_candidates_already_assigned"
                if candidates
                else "no_research_candidates"
            )

            unassigned.append({
                "donor_id": donor["donor_id"],
                "reason": reason,
                "synthetic": True,
            })

            continue

        assigned_recipient_ids.add(
            selected["recipient_id"]
        )

        assignments.append({
            **selected,
            "assignment_type": "synthetic_simulation",
            "clinical_outcome": "not_simulated",
            "actual_transplant_performed": False,
        })

    active_count = sum(
        recipient["active_waitlist"]
        for recipient in recipients
    )

    assigned_count = len(assignments)

    identical_count = sum(
        assignment["blood_group_relationship"] == "identical"
        for assignment in assignments
    )

    same_region_count = sum(
        assignment["same_synthetic_region"]
        for assignment in assignments
    )

    summary = {
        "simulation_version": SIMULATION_VERSION,
        "research_strategy": strategy,
        "donor_count": len(donors),
        "recipient_count": len(recipients),
        "active_recipient_count": active_count,
        "assigned_units": assigned_count,
        "unassigned_units": len(unassigned),
        "unique_assigned_recipients": (
            len(assigned_recipient_ids)
        ),
        "unassigned_active_recipients": (
            active_count - assigned_count
        ),
        "simulated_utilization_pct": round(
            assigned_count / len(donors) * 100,
            2,
        ),
        "unassigned_unit_pct": round(
            len(unassigned) / len(donors) * 100,
            2,
        ),
        "active_recipient_coverage_pct": (
            round(assigned_count / active_count * 100, 2)
            if active_count
            else None
        ),
        "identical_abo_assignments": identical_count,
        "identical_abo_pct": (
            round(identical_count / assigned_count * 100, 2)
            if assigned_count
            else None
        ),
        "same_region_assignments": same_region_count,
        "paediatric_assignments": sum(
            assignment["recipient_age"] < 18
            for assignment in assignments
        ),
        "average_waiting_months": average([
            assignment["waiting_months"]
            for assignment in assignments
        ]),
        "average_dialysis_months": average([
            assignment["dialysis_months"]
            for assignment in assignments
        ]),
        "average_selected_rank": average([
            assignment["experimental_rank"]
            for assignment in assignments
        ]),
        "policy_reference_id": policy["policy_id"],
        "policy_fingerprint": policy_fingerprint(policy),
        "research_only": True,
        "synthetic": True,
        "official_policy_ranking": False,
        "clinical_eligibility": "not_assessed",
        "clinical_use_allowed": False,
        "operational_allocation_enabled": False,
        "actual_transplants": 0,
        "clinical_outcomes_simulated": False,
    }

    return {
        "summary": summary,
        "assignments": assignments,
        "unassigned": unassigned,
    }


def compare_strategies(donors, recipients):
    """Compare strategies using the same synthetic inputs."""

    return {
        strategy: simulate_allocation(
            donors,
            recipients,
            strategy,
        )
        for strategy in STRATEGIES
    }


def main():
    parser = argparse.ArgumentParser(
        description="Match India synthetic assignment simulation."
    )

    parser.add_argument(
        "--strategy",
        choices=(*STRATEGIES, "all"),
        default="all",
    )

    parser.add_argument("--n-donors", type=int, default=100)
    parser.add_argument("--n-recipients", type=int, default=200)
    parser.add_argument("--seed", type=int, default=42)

    args = parser.parse_args()

    try:
        donors = generate_donors(
            args.n_donors,
            args.seed,
        )

        recipients = generate_recipients(
            args.n_recipients,
            args.seed,
        )

        if args.strategy == "all":

            results = compare_strategies(
                donors,
                recipients,
            )

            summary = {
                strategy: result["summary"]
                for strategy, result in results.items()
            }

        else:

            result = simulate_allocation(
                donors,
                recipients,
                args.strategy,
            )

            summary = result["summary"]

    except (ValueError, OSError) as exc:
        parser.exit(1, f"Simulation failed: {exc}\n")

    print("=" * 60)
    print("MATCH INDIA - SYNTHETIC ALLOCATION SIMULATION")
    print("=" * 60)

    print(f"Random seed: {args.seed}")
    print(json.dumps(summary, indent=2))

    print()
    print("Synthetic simulation: COMPLETE")
    print("Clinical outcomes: NOT SIMULATED")
    print("Official policy ranking: NOT IMPLEMENTED")
    print("Clinical use: DISABLED")
    print("Operational allocation: DISABLED")


if __name__ == "__main__":
    main()

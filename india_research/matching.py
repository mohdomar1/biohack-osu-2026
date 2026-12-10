"""Experimental candidate ordering for Match India.

Only synthetic research scenarios are supported.
These strategies are not official Indian allocation policies.
No clinical decisions or operational allocation are performed.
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

from india_research.compatibility import (
    _evaluate_validated_pair,
)


STRATEGIES = (
    "waiting_time",
    "dialysis_time",
    "identical_abo_first",
)

MAX_PAIRS = 1000000


def validate_strategy(strategy):
    """Reject unsupported experimental strategies."""

    if strategy not in STRATEGIES:
        raise ValueError(
            f"Unsupported research strategy: {strategy}"
        )


def candidate_sort_key(candidate, strategy):
    """Return a deterministic experimental ordering key."""

    validate_strategy(strategy)

    recipient_id = candidate["recipient_id"]

    waiting = candidate["waiting_months"]

    dialysis = candidate["dialysis_months"]

    if strategy == "waiting_time":
        return (-waiting, recipient_id)

    if strategy == "dialysis_time":
        return (-dialysis, recipient_id)

    identical = (
        candidate["blood_group_relationship"] == "identical"
    )

    return (-int(identical), -waiting, recipient_id)


def _rank_validated_candidates(
    donor,
    recipients,
    strategy,
):
    """Order previously validated synthetic research records."""

    candidates = []

    for recipient in recipients:

        result = _evaluate_validated_pair(
            donor,
            recipient,
        )

        if not result["passes_research_filter"]:
            continue

        candidate = {
            **result,
            "waiting_months": recipient["waiting_months"],
            "dialysis_months": recipient["dialysis_months"],
            "recipient_age": recipient["age"],
            "research_strategy": strategy,
            "official_policy_ranking": False,
        }

        candidates.append(candidate)

    candidates.sort(
        key=lambda candidate: candidate_sort_key(
            candidate,
            strategy,
        )
    )

    for index, candidate in enumerate(candidates, start=1):
        candidate["experimental_rank"] = index

    return candidates


def rank_candidates(
    donor,
    recipients,
    strategy="waiting_time",
):
    """Return an ordered list for one synthetic donor."""

    load_policy()

    validate_strategy(strategy)

    validate_dataset([donor], recipients)

    return _rank_validated_candidates(
        donor,
        recipients,
        strategy,
    )


def summarize_matching(
    donors,
    recipients,
    strategy="waiting_time",
):
    """Summarize experimental candidate ordering."""

    policy = load_policy()

    validate_strategy(strategy)

    validate_dataset(donors, recipients)

    total_pairs = len(donors) * len(recipients)

    if total_pairs > MAX_PAIRS:
        raise ValueError(
            "Matching is limited to 1,000,000 synthetic pairs."
        )

    candidate_count = 0
    donors_with_candidates = 0
    donors_without_candidates = 0
    first_rank_identical = 0

    top_waiting_months = []
    top_dialysis_months = []

    for donor in donors:

        candidates = _rank_validated_candidates(
            donor,
            recipients,
            strategy,
        )

        candidate_count += len(candidates)

        if not candidates:
            donors_without_candidates += 1
            continue

        donors_with_candidates += 1

        first = candidates[0]

        if first["blood_group_relationship"] == "identical":
            first_rank_identical += 1

        top_waiting_months.append(
            first["waiting_months"]
        )

        top_dialysis_months.append(
            first["dialysis_months"]
        )

    average_waiting = (
        round(
            sum(top_waiting_months)
            / len(top_waiting_months),
            2,
        )
        if top_waiting_months
        else None
    )

    average_dialysis = (
        round(
            sum(top_dialysis_months)
            / len(top_dialysis_months),
            2,
        )
        if top_dialysis_months
        else None
    )

    return {
        "research_strategy": strategy,
        "donor_count": len(donors),
        "recipient_count": len(recipients),
        "total_candidate_pairs": total_pairs,
        "ranked_candidate_pairs": candidate_count,
        "excluded_candidate_pairs": (
            total_pairs - candidate_count
        ),
        "donors_with_candidates": donors_with_candidates,
        "donors_without_candidates": donors_without_candidates,
        "first_rank_identical_abo_count": first_rank_identical,
        "average_first_rank_waiting_months": average_waiting,
        "average_first_rank_dialysis_months": average_dialysis,
        "policy_reference_id": policy["policy_id"],
        "policy_fingerprint": policy_fingerprint(policy),
        "research_only": True,
        "official_policy_ranking": False,
        "clinical_eligibility": "not_assessed",
        "clinical_use_allowed": False,
        "operational_allocation_enabled": False,
        "allocation_performed": False,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Experimental synthetic candidate ordering."
    )

    parser.add_argument(
        "--strategy",
        choices=STRATEGIES,
        default="waiting_time",
    )

    parser.add_argument(
        "--n-donors",
        type=int,
        default=100,
    )

    parser.add_argument(
        "--n-recipients",
        type=int,
        default=200,
    )

    parser.add_argument(
        "--seed",
        type=int,
        default=42,
    )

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

        summary = summarize_matching(
            donors,
            recipients,
            args.strategy,
        )

    except (ValueError, OSError) as exc:
        parser.exit(1, f"Matching failed: {exc}\n")

    print("=" * 60)
    print("MATCH INDIA - EXPERIMENTAL MATCHING")
    print("=" * 60)

    print(json.dumps(summary, indent=2))

    print()
    print("Experimental candidate ordering: COMPLETE")
    print("Official policy ranking: NOT IMPLEMENTED")
    print("Clinical use: DISABLED")
    print("Operational allocation: DISABLED")


if __name__ == "__main__":
    main()

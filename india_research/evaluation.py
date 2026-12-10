"""Synthetic evaluation and group-access analysis for Match India.

All metrics describe artificial research scenarios.
Group differences do not establish clinical fairness or discrimination.
"""

import argparse
import csv
import json

from collections import Counter
from pathlib import Path
from statistics import mean, pstdev

from india_research.synthetic_data import (
    BLOOD_GROUPS,
    REGIONS,
    generate_donors,
    generate_recipients,
    validate_count,
    validate_seed,
)

from india_research.policy_engine import (
    load_policy,
    policy_fingerprint,
)

from india_research.matching import STRATEGIES
from india_research.simulation import compare_strategies


EVALUATION_VERSION = "0.1.0"

MAX_SEEDS = 20

MAX_BATCH_PAIRS = 6000000

AGGREGATE_METRICS = (
    "assigned_units",
    "unassigned_units",
    "simulated_utilization_pct",
    "active_recipient_coverage_pct",
    "identical_abo_pct",
    "average_waiting_months",
    "average_dialysis_months",
    "paediatric_assignments",
)


def percentage(numerator, denominator):
    """Return a percentage or None when undefined."""

    if denominator == 0:
        return None

    return round(numerator / denominator * 100, 2)


def age_group(recipient):
    """Return an experimental age category."""

    return (
        "paediatric"
        if recipient["age"] < 18
        else "adult"
    )


def group_access(recipients, assigned_ids):
    """Calculate descriptive synthetic group assignment rates."""

    dimensions = (
        (
            "blood_group",
            BLOOD_GROUPS,
            lambda r: r["blood_group"],
        ),
        (
            "age_group",
            ("paediatric", "adult"),
            age_group,
        ),
        (
            "region",
            REGIONS,
            lambda r: r["region"],
        ),
    )

    rows = []

    gaps = {}

    for dimension, groups, selector in dimensions:

        defined_rates = []

        for group in groups:

            members = [
                r for r in recipients
                if selector(r) == group
            ]

            active = [
                r for r in members
                if r["active_waitlist"]
            ]

            assigned = sum(
                r["recipient_id"] in assigned_ids
                for r in active
            )

            rate = percentage(assigned, len(active))

            rows.append({
                "dimension": dimension,
                "group": group,
                "total_recipients": len(members),
                "active_recipients": len(active),
                "assigned_recipients": assigned,
                "unassigned_active_recipients": (
                    len(active) - assigned
                ),
                "assignment_rate_pct": rate,
            })

            if active:
                defined_rates.append(
                    assigned / len(active) * 100
                )

        gaps[dimension] = (
            round(
                max(defined_rates) - min(defined_rates),
                2,
            )
            if len(defined_rates) >= 2
            else None
        )

    return {
        "groups": rows,
        "assignment_rate_gaps_pp": gaps,
    }


def evaluate_scenario(
    n_donors=100,
    n_recipients=200,
    seed=42,
):
    """Evaluate all strategies on a single synthetic scenario."""

    validate_count(n_donors, "Donor count")

    validate_count(n_recipients, "Recipient count")

    validate_seed(seed)

    policy = load_policy()

    fingerprint = policy_fingerprint(policy)

    donors = generate_donors(n_donors, seed)

    recipients = generate_recipients(
        n_recipients,
        seed,
    )

    results = compare_strategies(
        donors,
        recipients,
    )

    evaluations = {}

    for strategy, result in results.items():

        summary = result["summary"]

        if summary["policy_fingerprint"] != fingerprint:
            raise ValueError(
                "Policy configuration changed during evaluation."
            )

        assigned_ids = {
            assignment["recipient_id"]
            for assignment in result["assignments"]
        }

        if len(assigned_ids) != len(result["assignments"]):
            raise ValueError(
                "Duplicate simulated recipient assignments."
            )

        access = group_access(
            recipients,
            assigned_ids,
        )

        reasons = Counter(
            item["reason"]
            for item in result["unassigned"]
        )

        evaluations[strategy] = {
            "summary": summary,
            "group_access": access,
            "unassigned_reasons": {
                "no_research_candidates": reasons[
                    "no_research_candidates"
                ],
                "all_candidates_already_assigned": reasons[
                    "all_candidates_already_assigned"
                ],
            },
        }

    return {
        "seed": seed,
        "donor_count": n_donors,
        "recipient_count": n_recipients,
        "policy_fingerprint": fingerprint,
        "strategies": evaluations,
    }


def descriptive_statistics(values):
    """Summarize defined numerical values across scenarios."""

    defined = [
        value for value in values
        if value is not None
    ]

    if not defined:
        return {
            "defined_runs": 0,
            "mean": None,
            "minimum": None,
            "maximum": None,
            "population_sd": None,
        }

    return {
        "defined_runs": len(defined),
        "mean": round(mean(defined), 2),
        "minimum": min(defined),
        "maximum": max(defined),
        "population_sd": round(pstdev(defined), 2),
    }


def aggregate_results(runs):
    """Calculate descriptive statistics across random seeds."""

    aggregate = {}

    for strategy in STRATEGIES:

        strategy_runs = [
            run["strategies"][strategy]
            for run in runs
        ]

        aggregate[strategy] = {
            "performance": {
                metric: descriptive_statistics([
                    item["summary"][metric]
                    for item in strategy_runs
                ])
                for metric in AGGREGATE_METRICS
            },
            "group_assignment_gaps_pp": {
                dimension: descriptive_statistics([
                    item["group_access"][
                        "assignment_rate_gaps_pp"
                    ][dimension]
                    for item in strategy_runs
                ])
                for dimension in (
                    "blood_group",
                    "age_group",
                    "region",
                )
            },
        }

    return aggregate


def run_experiments(
    n_donors=100,
    n_recipients=200,
    seeds=(42, 43, 44),
):
    """Run reproducible experiments using multiple seeds."""

    validate_count(n_donors, "Donor count")

    validate_count(n_recipients, "Recipient count")

    seeds = tuple(seeds)

    if not 1 <= len(seeds) <= MAX_SEEDS:
        raise ValueError(
            f"Provide between 1 and {MAX_SEEDS} seeds."
        )

    for seed in seeds:
        validate_seed(seed)

    if len(set(seeds)) != len(seeds):
        raise ValueError("Duplicate random seeds.")

    pair_count = (
        n_donors
        * n_recipients
        * len(seeds)
        * len(STRATEGIES)
    )

    if pair_count > MAX_BATCH_PAIRS:
        raise ValueError(
            "Experiment exceeds the batch pair limit."
        )

    policy = load_policy()

    fingerprint = policy_fingerprint(policy)

    runs = []

    for seed in seeds:

        run = evaluate_scenario(
            n_donors,
            n_recipients,
            seed,
        )

        if run["policy_fingerprint"] != fingerprint:
            raise ValueError(
                "Policy configuration changed between runs."
            )

        runs.append(run)

    return {
        "evaluation_version": EVALUATION_VERSION,
        "dataset_type": "fully_synthetic",
        "research_only": True,
        "clinical_use_allowed": False,
        "operational_allocation_enabled": False,
        "clinical_validation_completed": False,
        "official_policy_ranking": False,
        "policy_reference_id": policy["policy_id"],
        "policy_fingerprint": fingerprint,
        "experiment": {
            "donor_units_per_run": n_donors,
            "recipients_per_run": n_recipients,
            "seeds": list(seeds),
            "seed_count": len(seeds),
            "strategy_count": len(STRATEGIES),
            "simulation_count": (
                len(seeds) * len(STRATEGIES)
            ),
        },
        "runs": runs,
        "aggregate": aggregate_results(runs),
        "limitations": [
            "All records and distributions are artificial.",
            "Each donor record represents one synthetic unit.",
            "Group rates use active recipients as denominators.",
            "Undefined rates are represented by null.",
            "Group gaps are descriptive, not fairness certification.",
            "Strategies are not official Indian allocation policies.",
            "Greedy allocation is not guaranteed to be optimal.",
            "No clinical outcomes or actual transplants are simulated.",
            "Unassigned synthetic units are not clinical organ discard.",
            "Multi-seed statistics describe simulation variability only.",
        ],
    }


def write_csv(path, rows, fields):
    """Write a new CSV without replacing existing files."""

    with path.open(
        "x",
        encoding="utf-8",
        newline="",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fields,
        )

        writer.writeheader()

        writer.writerows(rows)


def export_report(report, output_dir):
    """Export a new aggregate research report directory."""

    output = Path(output_dir)

    output.mkdir(
        parents=True,
        exist_ok=False,
    )

    with (output / "evaluation.json").open(
        "x",
        encoding="utf-8",
    ) as file:

        json.dump(
            report,
            file,
            indent=2,
            allow_nan=False,
        )

        file.write("\n")

    strategy_rows = []

    group_rows = []

    reason_rows = []

    for run in report["runs"]:

        for strategy, result in run["strategies"].items():

            strategy_rows.append({
                "seed": run["seed"],
                **result["summary"],
            })

            for group in result["group_access"]["groups"]:

                group_rows.append({
                    "seed": run["seed"],
                    "strategy": strategy,
                    **group,
                })

            for reason, count in result[
                "unassigned_reasons"
            ].items():

                reason_rows.append({
                    "seed": run["seed"],
                    "strategy": strategy,
                    "reason": reason,
                    "count": count,
                })

    write_csv(
        output / "strategy_metrics.csv",
        strategy_rows,
        list(strategy_rows[0]),
    )

    write_csv(
        output / "group_metrics.csv",
        group_rows,
        list(group_rows[0]),
    )

    write_csv(
        output / "unassigned_reasons.csv",
        reason_rows,
        list(reason_rows[0]),
    )

    return output


def main():
    parser = argparse.ArgumentParser(
        description="Match India synthetic research evaluation."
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
        "--seeds",
        type=int,
        nargs="+",
        default=[42, 43, 44],
    )

    parser.add_argument(
        "--output-dir",
        default="data/india_research/evaluation",
    )

    args = parser.parse_args()

    try:
        report = run_experiments(
            args.n_donors,
            args.n_recipients,
            args.seeds,
        )

        output = export_report(
            report,
            args.output_dir,
        )

    except (ValueError, OSError) as exc:
        parser.exit(1, f"Evaluation failed: {exc}\n")

    print("=" * 60)
    print("MATCH INDIA - SYNTHETIC RESEARCH EVALUATION")
    print("=" * 60)

    print(json.dumps(report["experiment"], indent=2))

    print("\nAGGREGATED STRATEGY RESULTS")

    for strategy, result in report["aggregate"].items():

        performance = result["performance"]

        print(f"\nStrategy: {strategy}")

        for metric, stats in performance.items():
            print(f"  {metric}: {stats['mean']}")

    print("\nEvaluation: COMPLETE")
    print("Data provenance: FULLY SYNTHETIC")
    print("Clinical use: DISABLED")
    print("Fairness certification: NOT ESTABLISHED")
    print(f"Output directory: {output}")


if __name__ == "__main__":
    main()

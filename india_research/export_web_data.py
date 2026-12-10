"""Export verified synthetic research metrics for the Match India website."""

import hashlib
import json

from pathlib import Path

from india_research.policy_engine import load_policy, policy_fingerprint
from india_research.matching import STRATEGIES


ROOT = Path(__file__).resolve().parent.parent

SOURCE = ROOT / "data" / "india_research"

DESTINATION = ROOT / "research_data" / "india-results.json"

EXPORT_VERSION = "0.1.0"

SCENARIOS = (
    (
        "evaluation_100x200",
        100,
        200,
        [42, 43, 44],
        "bab6f9e9cf6a6b15911dd1b7764de3816e078e41a111c5c4be569eb057aac5a6",
    ),
    (
        "evaluation_200x120",
        200,
        120,
        [42, 43, 44],
        "cc5d012f0a17a5160f9a5f2db96cee0f1e9177010a9df8ba658c0836204a0ed3",
    ),
    (
        "stress_500x1000",
        500,
        1000,
        [42, 43, 44],
        "9e5634b6e29413bd8c9057e7d0dd7a1a7417d5f39f73dd6a6a5ab7e2911c0f08",
    ),
    (
        "stress_1000x1000",
        1000,
        1000,
        [42],
        "a0df2fe0fb9e6ed13ef5864e199264bd86c0a1fba8b7db0f39db0411bbc2424a",
    ),
)

METRICS = (
    "assigned_units",
    "unassigned_units",
    "active_recipient_count",
    "simulated_utilization_pct",
    "active_recipient_coverage_pct",
    "identical_abo_pct",
    "same_region_assignments",
    "paediatric_assignments",
    "average_waiting_months",
    "average_dialysis_months",
)

GROUP_FIELDS = (
    "dimension",
    "group",
    "total_recipients",
    "active_recipients",
    "assigned_recipients",
    "unassigned_active_recipients",
    "assignment_rate_pct",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def build_web_data():

    policy = load_policy()
    fingerprint = policy_fingerprint(policy)

    scenarios = []

    total_simulations = 0
    total_pairs = 0

    for folder, donors, recipients, seeds, expected_hash in SCENARIOS:

        path = SOURCE / folder / "evaluation.json"

        raw = path.read_bytes()
        source_hash = hashlib.sha256(raw).hexdigest()

        require(
            source_hash == expected_hash,
            f"Source fingerprint mismatch: {folder}",
        )

        report = json.loads(raw)

        require(
            report["dataset_type"] == "fully_synthetic",
            "Unsupported dataset type.",
        )

        require(report["research_only"] is True, "Research mode required.")

        for field in (
            "clinical_use_allowed",
            "operational_allocation_enabled",
            "clinical_validation_completed",
            "official_policy_ranking",
        ):
            require(report[field] is False, f"Unsafe report flag: {field}")

        require(
            report["policy_fingerprint"] == fingerprint,
            "Policy fingerprint mismatch.",
        )

        experiment = report["experiment"]

        require(
            experiment["donor_units_per_run"] == donors,
            "Donor count mismatch.",
        )

        require(
            experiment["recipients_per_run"] == recipients,
            "Recipient count mismatch.",
        )

        require(experiment["seeds"] == seeds, "Seed mismatch.")

        require(
            [run["seed"] for run in report["runs"]] == seeds,
            "Run seed mismatch.",
        )

        count = len(seeds) * len(STRATEGIES)

        require(
            experiment["simulation_count"] == count,
            "Simulation count mismatch.",
        )

        runs = []

        for run in report["runs"]:

            require(
                run["policy_fingerprint"] == fingerprint,
                "Run policy fingerprint mismatch.",
            )

            require(
                set(run["strategies"]) == set(STRATEGIES),
                "Unexpected strategy set.",
            )

            strategies = {}

            for strategy in STRATEGIES:

                result = run["strategies"][strategy]
                summary = result["summary"]

                require(summary["actual_transplants"] == 0, "Unexpected real transplant count.")

                require(summary["clinical_use_allowed"] is False, "Clinical use prohibited.")

                require(summary["clinical_outcomes_simulated"] is False, "Clinical outcomes prohibited.")

                require(summary["operational_allocation_enabled"] is False, "Operational allocation prohibited.")

                require(
                    summary["assigned_units"] + summary["unassigned_units"] == donors,
                    "Unit conservation failure.",
                )

                groups = [
                    {field: group[field] for field in GROUP_FIELDS}
                    for group in result["group_access"]["groups"]
                ]

                for dimension in ("blood_group", "age_group", "region"):

                    members = [
                        group for group in groups
                        if group["dimension"] == dimension
                    ]

                    require(
                        sum(g["total_recipients"] for g in members) == recipients,
                        "Group total mismatch.",
                    )

                    require(
                        sum(g["active_recipients"] for g in members) == summary["active_recipient_count"],
                        "Active recipient total mismatch.",
                    )

                    require(
                        sum(g["assigned_recipients"] for g in members) == summary["assigned_units"],
                        "Group assignment mismatch.",
                    )

                strategies[strategy] = {
                    "metrics": {
                        metric: summary[metric]
                        for metric in METRICS
                    },
                    "groups": groups,
                    "group_gaps_pp": result["group_access"]["assignment_rate_gaps_pp"],
                    "unassigned_reasons": result["unassigned_reasons"],
                }

            runs.append({
                "seed": run["seed"],
                "strategies": strategies,
            })

        aggregate = {}

        for strategy in STRATEGIES:

            result = report["aggregate"][strategy]

            aggregate[strategy] = {
                "metrics": {
                    metric: stats
                    for metric, stats in result["performance"].items()
                    if metric in METRICS
                },
                "group_gaps_pp": result["group_assignment_gaps_pp"],
            }

        scenarios.append({
            "id": folder,
            "donor_units": donors,
            "recipients": recipients,
            "seeds": seeds,
            "simulation_count": count,
            "source_sha256": source_hash,
            "evaluation_version": report["evaluation_version"],
            "runs": runs,
            "aggregate": aggregate,
        })

        total_simulations += count
        total_pairs += donors * recipients * count

        print(f"{folder}: VERIFIED")

    require(total_simulations == 30, "Unexpected simulation total.")
    require(total_pairs == 7896000, "Unexpected pair total.")

    return {
        "export_version": EXPORT_VERSION,
        "dataset_type": "fully_synthetic",
        "research_only": True,
        "clinical_use_allowed": False,
        "operational_allocation_enabled": False,
        "clinical_validation_completed": False,
        "official_policy_ranking": False,
        "policy_reference_id": policy["policy_id"],
        "policy_fingerprint": fingerprint,
        "strategy_names": {
            "waiting_time": "Waiting time",
            "dialysis_time": "Dialysis time",
            "identical_abo_first": "Identical ABO first",
        },
        "total_simulations": total_simulations,
        "total_pair_evaluations": total_pairs,
        "scenarios": scenarios,
        "limitations": [
            "All datasets and distributions are synthetic.",
            "Each donor record represents one hypothetical kidney unit.",
            "The strategies are not official Indian allocation policies.",
            "No clinical eligibility or graft outcomes are established.",
            "Greedy assignment is not guaranteed to be globally optimal.",
            "Unassigned units do not represent clinical organ discard.",
            "Group access differences do not establish clinical fairness.",
            "The dashboard displays precomputed experiments.",
        ],
    }


def main():

    data = build_web_data()

    serialized = json.dumps(
        data,
        indent=2,
        allow_nan=False,
    ) + "\n"

    DESTINATION.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with DESTINATION.open("x", encoding="utf-8", newline="\n") as file:
        file.write(serialized)

    print("\nWEBSITE DATA EXPORT COMPLETE")
    print("Scenarios:", len(data["scenarios"]))
    print("Simulations:", data["total_simulations"])
    print("Pair evaluations:", data["total_pair_evaluations"])
    print("Clinical use: DISABLED")
    print("Output:", DESTINATION)


if __name__ == "__main__":
    main()

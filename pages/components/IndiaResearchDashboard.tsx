
import React, { useState } from "react";
import data from "../../research_data/india-results.json";
import styles from "./IndiaResearchDashboard.module.css";

const strategies = [
  "waiting_time",
  "dialysis_time",
  "identical_abo_first",
] as const;

const metrics = [
  ["assigned_units", "Assigned units", ""],
  ["unassigned_units", "Unassigned units", ""],
  ["simulated_utilization_pct", "Simulated utilization", "%"],
  ["active_recipient_coverage_pct", "Active recipient coverage", "%"],
  ["identical_abo_pct", "Identical ABO assignments", "%"],
  ["average_waiting_months", "Mean waiting duration", " months"],
  ["average_dialysis_months", "Mean dialysis duration", " months"],
  ["paediatric_assignments", "Paediatric assignments", ""],
];

type Statistics = {
  mean: number | null;
  minimum: number | null;
  maximum: number | null;
  population_sd: number | null;
  defined_runs: number;
};

type Group = {
  dimension: string;
  group: string;
  total_recipients: number;
  active_recipients: number;
  assigned_recipients: number;
  unassigned_active_recipients: number;
  assignment_rate_pct: number | null;
};

type RunResult = {
  metrics: Record<string, number | null>;
  groups: Group[];
  group_gaps_pp: Record<string, number | null>;
  unassigned_reasons: Record<string, number>;
};

type AggregateResult = {
  metrics: Record<string, Statistics>;
  group_gaps_pp: Record<string, Statistics>;
};

type Scenario = {
  id: string;
  donor_units: number;
  recipients: number;
  seeds: number[];
  simulation_count: number;
  source_sha256: string;
  evaluation_version: string;
  runs: {
    seed: number;
    strategies: Record<string, RunResult>;
  }[];
  aggregate: Record<string, AggregateResult>;
};

const scenarios = data.scenarios as Scenario[];

function format(
  value: number | null | undefined,
  suffix = ""
) {
  if (value === null || value === undefined) {
    return "N/A";
  }

  return value.toLocaleString("en-IN", {
    maximumFractionDigits: 2,
  }) + suffix;
}

export default function IndiaResearchDashboard() {
  const [scenarioIndex, setScenarioIndex] = useState(0);
  const [seed, setSeed] = useState("aggregate");
  const [dimension, setDimension] = useState("blood_group");

  const scenario = scenarios[scenarioIndex];

  const aggregateMode = seed === "aggregate";

  const selectedRun = scenario.runs.find(
    (run) => String(run.seed) === seed
  );

  const getMetric = (strategy: string, metric: string) => {
    if (aggregateMode) {
      return scenario.aggregate[strategy].metrics[metric]?.mean;
    }

    return selectedRun?.strategies[strategy].metrics[metric];
  };

  const getGap = (strategy: string, group: string) => {
    if (aggregateMode) {
      return scenario.aggregate[strategy].group_gaps_pp[group]?.mean;
    }

    return selectedRun?.strategies[strategy].group_gaps_pp[group];
  };

  const dimensionNames: Record<string, string> = {
    blood_group: "Blood group",
    age_group: "Age group",
    region: "Fictional region",
  };

  const colours = [
    styles.waiting,
    styles.dialysis,
    styles.identical,
  ];

  const validResearchData =
    data.dataset_type === "fully_synthetic" &&
    data.research_only === true &&
    data.clinical_use_allowed === false &&
    data.operational_allocation_enabled === false &&
    data.clinical_validation_completed === false &&
    data.official_policy_ranking === false;

  if (!validResearchData) {
    return (
      <div role="alert" className={styles.notice}>
        Research dataset unavailable: required safety metadata is invalid.
      </div>
    );
  }

  return (
    <section
      className={styles.dashboard}
      aria-label="Indian synthetic research dashboard"
    >
      <header className={styles.header}>
        <span className={styles.tag}>
          SYNTHETIC RESEARCH
        </span>

        <h2>Indian Research Dashboard</h2>

        <p>
          Explore reproducible kidney-unit assignment experiments
          using three transparent research strategies.
        </p>
      </header>

      <div className={styles.notice}>
        <strong>Research use only.</strong> These are artificial
        experiments, not Indian clinical records or approved
        allocation policies. No clinical recommendations or actual
        transplantation outcomes are generated.
      </div>

      <div className={styles.cards}>
        <div className={styles.card}>
          <span>Research scenarios</span>
          <strong>{scenarios.length}</strong>
        </div>

        <div className={styles.card}>
          <span>Simulation runs</span>
          <strong>{data.total_simulations}</strong>
        </div>

        <div className={styles.card}>
          <span>Pair evaluations</span>
          <strong>
            {data.total_pair_evaluations.toLocaleString("en-IN")}
          </strong>
        </div>

        <div className={styles.card}>
          <span>Actual transplants</span>
          <strong>0</strong>
        </div>
      </div>

      <div className={styles.controls}>
        <label>
          Experimental scenario
          <select
            value={scenarioIndex}
            onChange={(event) => {
              setScenarioIndex(Number(event.target.value));
              setSeed("aggregate");
            }}
          >
            {scenarios.map((item, index) => (
              <option key={item.id} value={index}>
                {item.donor_units.toLocaleString("en-IN")}
                {" donor units × "}
                {item.recipients.toLocaleString("en-IN")}
                {" recipients"}
              </option>
            ))}
          </select>
        </label>

        <label>
          Result view
          <select
            value={seed}
            onChange={(event) => setSeed(event.target.value)}
          >
            <option value="aggregate">
              Aggregate results
            </option>

            {scenario.seeds.map((value) => (
              <option key={value} value={String(value)}>
                Seed {value}
              </option>
            ))}
          </select>
        </label>
      </div>

      <p className={styles.context} aria-live="polite">
        {aggregateMode
          ? `Mean results across ${scenario.seeds.length} seed(s): ${scenario.seeds.join(", ")}.`
          : `Individual experiment using random seed ${seed}.`}
        {" "}
        Each synthetic donor record represents one kidney unit.
      </p>

      <h3>Strategy comparison</h3>

      <div className={styles.tableWrap}>
        <table className={styles.table}>
          <thead>
            <tr>
              <th scope="col">Metric</th>

              {strategies.map((strategy) => (
                <th scope="col" key={strategy}>
                  {data.strategy_names[strategy]}
                </th>
              ))}
            </tr>
          </thead>

          <tbody>
            {metrics.map(([key, label, suffix]) => (
              <tr key={key}>
                <th scope="row">{label}</th>

                {strategies.map((strategy) => (
                  <td key={strategy}>
                    {format(getMetric(strategy, key), suffix)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className={styles.chartGrid}>
        {[
          [
            "simulated_utilization_pct",
            "Simulated utilization",
          ],
          [
            "identical_abo_pct",
            "Identical ABO assignments",
          ],
          [
            "active_recipient_coverage_pct",
            "Active recipient coverage",
          ],
        ].map(([metric, label]) => (
          <div className={styles.chart} key={metric}>
            <h4>{label}</h4>

            {strategies.map((strategy, index) => {
              const value = getMetric(strategy, metric);

              return (
                <div className={styles.barRow} key={strategy}>
                  <div className={styles.barLabel}>
                    <span>{data.strategy_names[strategy]}</span>
                    <strong>{format(value, "%")}</strong>
                  </div>

                  <div className={styles.track} aria-hidden="true">
                    <div
                      className={`${styles.bar} ${colours[index]}`}
                      style={{
                        width: `${Math.max(
                          0,
                          Math.min(100, value ?? 0)
                        )}%`,
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        ))}
      </div>

      <h3>Group-access analysis</h3>

      <label className={styles.groupControl}>
        Analysis dimension
        <select
          value={dimension}
          onChange={(event) => setDimension(event.target.value)}
        >
          {Object.entries(dimensionNames).map(([key, name]) => (
            <option key={key} value={key}>
              {name}
            </option>
          ))}
        </select>
      </label>

      <p className={styles.context}>
        Assignment rates use active synthetic recipients
        as their denominator. Differences do not establish
        clinical fairness or discrimination.
      </p>

      {aggregateMode ? (
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">Strategy</th>
                <th scope="col">Mean group-rate gap</th>
                <th scope="col">Minimum</th>
                <th scope="col">Maximum</th>
                <th scope="col">Population SD</th>
              </tr>
            </thead>

            <tbody>
              {strategies.map((strategy) => {
                const stats =
                  scenario.aggregate[strategy]
                    .group_gaps_pp[dimension];

                return (
                  <tr key={strategy}>
                    <th scope="row">
                      {data.strategy_names[strategy]}
                    </th>
                    <td>{format(stats?.mean, " pp")}</td>
                    <td>{format(stats?.minimum, " pp")}</td>
                    <td>{format(stats?.maximum, " pp")}</td>
                    <td>{format(stats?.population_sd, " pp")}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>

          <p className={styles.context}>
            Select an individual seed to inspect exact group
            counts and assignment rates.
          </p>
        </div>
      ) : (
        <div>
          {strategies.map((strategy, index) => (
            <div className={styles.groupSection} key={strategy}>
              <h4>{data.strategy_names[strategy]}</h4>

              <div className={styles.tableWrap}>
                <table className={styles.table}>
                  <thead>
                    <tr>
                      <th scope="col">Group</th>
                      <th scope="col">Total</th>
                      <th scope="col">Active</th>
                      <th scope="col">Assigned</th>
                      <th scope="col">Unassigned active</th>
                      <th scope="col">Rate</th>
                    </tr>
                  </thead>

                  <tbody>
                    {selectedRun?.strategies[strategy].groups
                      .filter((group) => group.dimension === dimension)
                      .map((group) => (
                        <tr key={group.group}>
                          <th scope="row">{group.group}</th>
                          <td>{group.total_recipients}</td>
                          <td>{group.active_recipients}</td>
                          <td>{group.assigned_recipients}</td>
                          <td>{group.unassigned_active_recipients}</td>
                          <td>
                            {format(group.assignment_rate_pct, "%")}
                          </td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>

              <p>
                Assignment-rate gap:{" "}
                <strong>
                  {format(getGap(strategy, dimension), " pp")}
                </strong>
              </p>

              {selectedRun?.strategies[strategy].groups
                .filter((group) => group.dimension === dimension)
                .map((group) => (
                  <div className={styles.barRow} key={group.group}>
                    <div className={styles.barLabel}>
                      <span>{group.group}</span>
                      <strong>
                        {format(group.assignment_rate_pct, "%")}
                      </strong>
                    </div>

                    <div className={styles.track} aria-hidden="true">
                      <div
                        className={`${styles.bar} ${colours[index]}`}
                        style={{
                          width: `${group.assignment_rate_pct ?? 0}%`,
                        }}
                      />
                    </div>
                  </div>
                ))}
            </div>
          ))}
        </div>
      )}

      {!aggregateMode && selectedRun && (
        <>
          <h3>Unassigned-unit analysis</h3>

          <div className={styles.tableWrap}>
            <table className={styles.table}>
              <thead>
                <tr>
                  <th scope="col">Strategy</th>
                  <th scope="col">No research candidates</th>
                  <th scope="col">Candidates already assigned</th>
                </tr>
              </thead>

              <tbody>
                {strategies.map((strategy) => {
                  const reasons =
                    selectedRun.strategies[strategy]
                      .unassigned_reasons;

                  return (
                    <tr key={strategy}>
                      <th scope="row">
                        {data.strategy_names[strategy]}
                      </th>
                      <td>{reasons.no_research_candidates}</td>
                      <td>{reasons.all_candidates_already_assigned}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </>
      )}

      <details className={styles.details}>
        <summary>Research provenance</summary>

        <dl className={styles.provenance}>
          <dt>Dataset type</dt>
          <dd>Fully synthetic</dd>

          <dt>Exporter version</dt>
          <dd>{data.export_version}</dd>

          <dt>Evaluation version</dt>
          <dd>{scenario.evaluation_version}</dd>

          <dt>Policy reference</dt>
          <dd>{data.policy_reference_id}</dd>

          <dt>Policy SHA256</dt>
          <dd><code>{data.policy_fingerprint}</code></dd>

          <dt>Source report SHA256</dt>
          <dd><code>{scenario.source_sha256}</code></dd>

          <dt>Random seeds</dt>
          <dd>{scenario.seeds.join(", ")}</dd>

          <dt>Clinical validation</dt>
          <dd>Not completed</dd>

          <dt>Operational allocation</dt>
          <dd>Disabled</dd>
        </dl>
      </details>

      <details className={styles.details}>
        <summary>Research limitations</summary>

        <ul>
          {data.limitations.map((limitation) => (
            <li key={limitation}>{limitation}</li>
          ))}
        </ul>

        <p>
          Synthetic recipient histories may contain unrealistic
          combinations. The generated distributions are not
          representative of Indian transplantation populations.
        </p>
      </details>
    </section>
  );
}

# Match India — Kidney Allocation Research

An educational research platform exploring kidney-unit
assignment, compatibility screening and allocation strategies
in the context of India's transplantation ecosystem.

**Research prototype | Fully synthetic data | MIT License**

> Match India is an Indian adaptation of the original
> [BioHack OSU 2026 — Match](https://github.com/KULDUDECS50/biohack-osu-2026)
> open-source project.

## Overview

Match India explores transparent and reproducible approaches
to kidney allocation research while considering the Indian
healthcare and transplantation context.

The project preserves the original Match website,
documentation architecture, Live Demo and machine learning
simulation pipeline. It extends them with India-oriented
documentation, a separate experimental Python research
engine and an interactive research dashboard.

This project is not an approved clinical allocation system.

## Key Features

### Indian Healthcare Documentation

- India-oriented transplantation research context.
- References to NOTTO, ROTTO, SOTTO and MoHFW.
- Discussion of transplantation policy and patient safety.
- Clearly identified unavailable or unverified clinical data.
- Separation of published statistics and synthetic experiments.

### Original Live Demo

The original interactive demonstration is preserved,
including:

- Synthetic donor generation.
- Traditional and Match demonstration modes.
- Original allocation heuristics.
- Original comparison values.
- Simulation animations and styling.

The Live Demo does not represent a validated Indian
clinical allocation algorithm.

### Indian Research Engine

A separate Python package provides:

- Research-only policy configuration.
- Reproducible synthetic data generation.
- Experimental ABO compatibility screening.
- Active waiting-list screening.
- Transparent recipient ranking.
- Unique synthetic kidney-unit assignments.
- Multi-seed evaluation.
- Group-access analysis.
- JSON and CSV report exports.
- Website-ready research data generation.

### Interactive Research Dashboard

The Results page includes an interactive dashboard with:

- Four experimental scenarios.
- Aggregate and individual-seed results.
- Three experimental assignment strategies.
- Simulated utilization comparisons.
- Identical ABO assignment comparisons.
- Blood-group and age-group access analysis.
- Fictional regional analysis.
- Assignment-rate gap statistics.
- Unassigned-unit analysis.
- Research provenance and limitations.
- Responsive light and dark theme styling.

## Experimental Strategies

| Strategy | Research ordering rule |
|---|---|
| Waiting time | Prioritizes longer synthetic waiting duration |
| Dialysis time | Prioritizes longer synthetic dialysis duration |
| Identical ABO first | Prioritizes identical ABO, then waiting duration |

These are experimental research strategies, not official
Indian organ allocation policies.

ABO screening alone does not establish clinical
transplant compatibility.

## Research Results

The designated Indian research experiments comprise:

- 4 experimental scenarios.
- 30 synthetic simulation runs.
- 7,896,000 candidate-pair evaluations.
- 3 experimental strategies.
- 0 actual transplants.

### Simulated Assignment Performance

| Donor units | Recipients | Mean assigned units | Utilization | Active recipient coverage |
|---:|---:|---:|---:|---:|
| 100 | 200 | 100 | 100% | 58.26% |
| 200 | 120 | 104 | 52% | 100% |
| 500 | 1000 | 500 | 100% | 59.25% |
| 1000 | 1000 | 839 | 83.9% | 100% |

All three strategies achieved the same assignment counts
within each of these designated scenarios.

### Identical ABO Assignment Percentage

| Scenario | Waiting time | Dialysis time | Identical ABO first |
|---|---:|---:|---:|
| 100 x 200 | 87.67% | 87.00% | 100% |
| 200 x 120 | 88.16% | 86.89% | 93.29% |
| 500 x 1000 | 95.53% | 93.20% | 100% |
| 1000 x 1000 | 92.85% | 92.61% | 95.59% |

The first three scenarios use random seeds 42, 43 and 44.
The final scenario uses seed 42.

Results describe artificial research experiments only.
Unassigned synthetic kidney units are not equivalent
to clinical organ discard.

The original project's reported ML simulation results
are presented separately on the website.

## Technology Stack

| Layer | Technology |
|---|---|
| Website framework | Next.js |
| Documentation | Nextra |
| Frontend | React |
| Language | TypeScript |
| Styling | CSS Modules |
| Indian research engine | Python standard library |
| Original ML pipeline | scikit-learn |
| Original data processing | pandas, NumPy |
| Original visualizations | matplotlib, seaborn |
| Research data exchange | JSON, CSV |
| Version control | Git and GitHub |

The Indian research engine does not train a clinical
prediction model.

The original ML pipeline uses Logistic Regression,
Random Forest and Gradient Boosting implementations
from scikit-learn.

## Architecture

```text
Original Match Project
    |
    +-- Original Website and Documentation
    |       |
    |       +-- Preserved Live Demo
    |       |
    |       +-- Indian Documentation Adaptation
    |
    +-- Original Python ML Pipeline
    |       |
    |       +-- Synthetic Data
    |       +-- Feature Engineering
    |       +-- Model Training
    |       +-- Allocation Simulation
    |       +-- Evaluation
    |
    +-- Indian Research Engine
            |
            +-- Policy Configuration
            +-- Synthetic Data Generation
            +-- Compatibility Screening
            +-- Experimental Ranking
            +-- Assignment Simulation
            +-- Evaluation Reports
            +-- Website Data Export
                    |
                    +-- Interactive Research Dashboard
```

The website displays precomputed research results.
It does not execute Python simulations in the browser
or require a continuously running Python backend.

## Project Structure

```text
biohack-osu-2026/
|-- pages/
|   |-- components/
|   |   |-- Demo.tsx
|   |   |-- Demo.module.css
|   |   |-- IndiaResearchDashboard.tsx
|   |   `-- IndiaResearchDashboard.module.css
|   |-- docs/
|   |   |-- how-it-works/
|   |   |-- project/
|   |   |-- index.mdx
|   |   |-- problem.mdx
|   |   |-- results.mdx
|   |   |-- ethics.mdx
|   |   `-- future-work.mdx
|   `-- index.tsx
|
|-- india_research/
|   |-- policies/
|   |   `-- notto_reference.json
|   |-- tests/
|   |-- __init__.py
|   |-- policy_engine.py
|   |-- synthetic_data.py
|   |-- compatibility.py
|   |-- matching.py
|   |-- simulation.py
|   |-- evaluation.py
|   `-- export_web_data.py
|
|-- research_data/
|   `-- india-results.json
|
|-- data_generator.py
|-- feature_engineering.py
|-- model_training.py
|-- allocation_simulator.py
|-- evaluation.py
|-- main.py
|-- requirements.txt
|-- package.json
|-- pnpm-lock.yaml
|-- theme.config.tsx
|-- LICENSE
`-- README.md
```

Generated datasets and evaluation reports are stored
under local data directories and are excluded from
version control.

The curated aggregate website JSON is included in
version control.

## Installation

### Clone the Repository

```bash
git clone https://github.com/mohdomar1/biohack-osu-2026.git
cd biohack-osu-2026
```

Select the branch containing the Indian adaptation.

### Website Setup

Install Node.js and pnpm before proceeding.

```bash
pnpm install --frozen-lockfile
pnpm dev
```

Open:

http://localhost:3000/docs

Research dashboard:

http://localhost:3000/docs/results

### Production Build

```bash
pnpm build
pnpm start
```

### Python Setup

Create a virtual environment:

```bash
python -m venv venv
```

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
source venv/bin/activate
```

The Indian research package uses the Python
standard library.

To run the original machine learning pipeline,
install its additional dependencies:

```bash
python -m pip install -r requirements.txt
```

## Usage

Run the following commands from the repository root.

### Inspect Research Policy Configuration

```bash
python -m india_research.policy_engine
```

The policy reference configuration is research-only.
Official applicability and clinical validation
have not been established.

### Generate Synthetic Data

```bash
python -m india_research.synthetic_data --n-donors 100 --n-recipients 200 --seed 42
```

### Experimental Matching

```bash
python -m india_research.matching --strategy waiting_time --n-donors 100 --n-recipients 200 --seed 42
```

### Assignment Simulation

```bash
python -m india_research.simulation --strategy all --n-donors 100 --n-recipients 200 --seed 42
```

### Multi-Seed Evaluation

```bash
python -m india_research.evaluation --n-donors 100 --n-recipients 200 --seeds 42 43 44 --output-dir data/india_research/example_evaluation
```

Evaluation produces:

- evaluation.json
- strategy_metrics.csv
- group_metrics.csv
- unassigned_reasons.csv

Existing output directories are not overwritten.

### Reproduce the Designated Experiments

Use fresh output directories for these commands.

```bash
python -m india_research.evaluation --n-donors 100 --n-recipients 200 --seeds 42 43 44 --output-dir data/india_research/evaluation_100x200

python -m india_research.evaluation --n-donors 200 --n-recipients 120 --seeds 42 43 44 --output-dir data/india_research/evaluation_200x120

python -m india_research.evaluation --n-donors 500 --n-recipients 1000 --seeds 42 43 44 --output-dir data/india_research/stress_500x1000

python -m india_research.evaluation --n-donors 1000 --n-recipients 1000 --seeds 42 --output-dir data/india_research/stress_1000x1000
```

### Website Research Data

The repository includes the curated aggregate JSON:

```text
research_data/india-results.json
```

The exporter reads the four designated reports and
checks their recorded SHA256 fingerprints.

```bash
python -m india_research.export_web_data
```

The exporter requires the original designated report
directories and refuses to overwrite the existing
website JSON.

Review regenerated reports before updating recorded
fingerprints or replacing published data.

### Original Machine Learning Pipeline

The inherited Python pipeline is retained separately
for reproducibility and further research.

Its original full-pipeline command is:

```bash
python main.py --n-donors 5000 --n-recipients 3000
```

Run the original pipeline in an isolated workspace
to avoid overwriting existing datasets, models and
research outputs.

The original pipeline does not implement verified
Indian clinical allocation criteria.

## Testing

### Automated Python Tests

```bash
python -m unittest discover -s india_research/tests -p "test_*.py" -v
```

| Test module | Tests |
|---|---:|
| Policy configuration | 25 |
| Synthetic data generation | 30 |
| Compatibility screening | 25 |
| Experimental matching | 30 |
| Allocation simulation | 35 |
| Evaluation | 31 |
| Total | 176 |

All 176 tests passed during local development.

Additional checks covered integration, reproducibility,
resource limits, report integrity and preservation
of the original Live Demo.

### TypeScript Validation

```bash
pnpm exec tsc --noEmit --incremental false
```

### Research Safeguards

- Research-only configuration.
- Synthetic record validation.
- Duplicate assignment prevention.
- Inactive recipient exclusion.
- Experimental ABO screening.
- Disabled operational allocation.
- Policy and report fingerprint verification.
- No clinical outcomes generated by the Indian engine.

These safeguards are software research controls,
not clinical safety certification.

## Data Sources and Provenance

Indian healthcare documentation references include:

- [NOTTO](https://notto.mohfw.gov.in/)
- [Ministry of Health and Family Welfare](https://mohfw.gov.in/)
- [Indian Council of Medical Research](https://www.icmr.gov.in/)
- [Press Information Bureau](https://www.pib.gov.in/)

Specific publication references and dates are provided
within the website documentation.

The Indian research datasets are artificial.
They are not representative samples of Indian patients
and are not derived from individual clinical records.

No individual donor or recipient identifiers are
included in the curated website dataset.

## Research Limitations

- No clinical validation has been completed.
- Official national and jurisdiction-specific allocation
  policy applicability remains unverified.
- Experimental strategies are not official Indian policies.
- Synthetic distributions are not representative of
  Indian transplantation populations.
- Synthetic histories may contain unrealistic combinations.
- ABO screening does not establish HLA compatibility,
  crossmatch status or clinical eligibility.
- Greedy assignment is not guaranteed to be globally optimal.
- Group assignment-rate differences do not establish
  clinical fairness or discrimination.
- No graft survival or clinical outcomes are generated
  by the Indian research engine.
- The dashboard displays precomputed experiments.
- Report hashes establish integrity, not clinical validity.

## Future Work

- Verify applicable Indian allocation policy versions.
- Obtain appropriate permissions for representative data.
- Incorporate clinically reviewed compatibility constraints.
- Investigate graph-based assignment optimization.
- Evaluate logistics and geographic constraints.
- Perform independent fairness and clinical evaluation.
- Review privacy, security and regulatory requirements.

## Credits and Attribution

### Original Project

[BioHack OSU 2026 — Match](https://github.com/KULDUDECS50/biohack-osu-2026)

Original project repository maintained under
the GitHub account KULDUDECS50.

Credit for the original website, Live Demo,
machine learning pipeline and research concept
belongs to the original project contributors.

### Recorded Contributors

The preserved Git history includes contributions from:

- Shu Ding
- Kuldeep Debnath
- roro2006
- Dennis Sebalemba
- Sean Massa
- Mohammed Omar Sayeed

This list includes inherited Nextra template
contributors and subsequent project contributors.

See the Git commit history for individual
contributions and authorship.

### Indian Adaptation

**Mohammed Omar Sayeed**

Computer Science and Engineering student,
Guru Nanak Dev Engineering College, Bidar, India.

Indian adaptation contributions include documentation
localization, experimental Python research modules,
evaluation reports, website data integration,
interactive dashboard development and testing.

### Repository Links

- [Indian adaptation](https://github.com/mohdomar1/biohack-osu-2026)
- [Original upstream project](https://github.com/KULDUDECS50/biohack-osu-2026)
- [Original Nextra template](https://github.com/shuding/nextra-docs-template)
- [Original website](https://biohack-osu-2026.vercel.app/docs)

No affiliation with or endorsement by NOTTO,
government agencies or clinical institutions is claimed.

## License

This repository retains the original
[MIT License](LICENSE).

Original copyright:

Copyright (c) 2022 Shu Ding

The original copyright and permission notices
are preserved in the LICENSE file.

## Medical Disclaimer

Match India is an educational research prototype
using synthetic data.

It must not be used for clinical decision-making,
patient prioritization or operational organ allocation.

No clinical effectiveness, regulatory approval,
clinical fairness or real-world allocation performance
in India is claimed.

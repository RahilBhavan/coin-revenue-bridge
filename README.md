# Coinbase revenue: 42% of the revenue surge remained three quarters later

[![ci](https://github.com/RahilBhavan/coin-revenue-bridge/actions/workflows/ci.yml/badge.svg)](https://github.com/RahilBhavan/coin-revenue-bridge/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-142e28)](LICENSE)

**Live:** <a href="https://coinbase.rahilbhavan.com">coinbase.rahilbhavan.com</a> · Earlier case study of the Q4 2024 jump: <a href="https://revenue.rahilbhavan.com">revenue.rahilbhavan.com</a>

[![Coinbase consumer transaction revenue drawn as volume times rate. In Q3 2025, $59B traded at 1.43% produced $843.5M. That is $360.2M above Q3 2024, or 42% of the increase at the Q4 2024 peak.](docs/hero.png)](https://coinbase.rahilbhavan.com)

Coinbase's consumer transaction revenue rose $863.8M in Q4 2024, to $1,347.1M. It fell to $649.9M in Q2 2025, then recovered to $843.5M in Q3 2025, which left $360.2M of the increase above the Q3 2024 starting point. This project traces that path from public SEC filings and splits each change into trading volume and revenue per dollar traded. The comparison cannot identify returning customers or establish a sustainable revenue level.

| Read it in | Start here |
|---|---|
| 30 seconds | [The research note](https://coinbase.rahilbhavan.com), with an interactive figure |
| 3 minutes | [The memo (PDF)](https://www.rahilbhavan.com/research/coinbase/memo.pdf) |
| 30 minutes | [The full study](https://www.rahilbhavan.com/research/coinbase/study/index.html), its [workbook](study/revenue-analysis.xlsx) and [offline evidence (ZIP)](study/evidence.zip) |

## Results

Consumer revenue and matched consumer spot volume, from [`study/observations.csv`](study/observations.csv):

| Quarter | Volume | Revenue | Revenue ÷ volume | Above Q3 2024 |
|---|---:|---:|---:|---:|
| Q3 2024 | $34.0B | $483.3M | 1.42% | |
| Q4 2024 | $94.0B | $1,347.1M | 1.43% | $863.8M |
| Q1 2025 | $78.1B | $1,095.5M | 1.40% | $612.2M |
| Q2 2025 | $43.0B | $649.9M | 1.51% | $166.6M |
| Q3 2025 | $59.0B | $843.5M | 1.43% | $360.2M |

- **Volume explains the jump.** Of the $863.8M increase, volume accounts for $852.9M if it moves first and $859.9M if yield moves first. That is over 98% either way ([`study/bridge-attribution.csv`](study/bridge-attribution.csv)).
- **Volume does not always explain it.** In the decline from Q2 to Q3 2024, its share was only 23.5% to 29.7%.
- **Definitions matter.** For Q1 to Q2 2026, pairing the original Q1 volume with the recast Q2 series would overstate the yield offset by $26.4M. On one definition, volume accounts for −$134.2M and yield for +$18.9M, volume first ([`study/latest-bridge.csv`](study/latest-bridge.csv)). This bridge is not comparable with the 2024 one.
- **No forecast.** The project set a minimum of 12 comparable quarters before looking at results. Coinbase redefined trading volume twice, so the two series have nine and five quarters ([`study/forecast-gate.csv`](study/forecast-gate.csv)).

## How it works

- `data/raw/` holds the frozen SEC documents. `artifacts/source-register.csv` records a SHA-256 hash for each of the 17.
- `data/processed/` holds one row per metric, quarter and publication date. Original and recast values stay separate.
- `src/strategic_finance/` and `sql/` compute the splits in Python and SQLite, and refuse to mix volume definitions.
- `research/` builds the study in `study/` and checks its page, memo, workbook and evidence ZIP against the data.

## Run it

Python 3.11. These use the standard library only:

```sh
python3 -m unittest discover -s tests
unzip -q study/evidence.zip -d work/evidence && (cd work/evidence && python3 reproduce.py)
python3 outputs/final-package/reproduce.py
python3 scripts/forecast_gate.py
```

The suite runs 27 tests. To run the evidence checks and the study's release check, install the pinned packages:

```sh
python3.11 -m venv .venv
.venv/bin/pip install -r research/requirements.txt
PATH="$PWD/.venv/bin:$PATH" bash research/validate.sh
```

[`research/README.md`](research/README.md) explains how to rebuild the study and run its browser checks. The older helper scripts for the first case study use [`requirements-dev.txt`](requirements-dev.txt) instead.

## Repository layout

- `study/`: the current study, as published on the site
- `research/`: its source, build scripts and checks
- `dist/`: the earlier case study served at revenue.rahilbhavan.com
- `outputs/`: the first analysis package, with its [memo](outputs/final-package/decision-memo.pdf), [workbook](outputs/final-package/revenue-analysis.xlsx), [reviewer packet](outputs/final-package/reviewer-packet.pdf) and [validation report](outputs/final-package/validation-report.md)
- `data/`, `artifacts/`: SEC documents, processed observations and the source register
- `src/`, `sql/`, `scripts/`, `tests/`: the analysis core, builders, validators and tests
- `reporting/`, `templates/`: the first package's reporting pipeline and templates
- `01-brief/` to `06-execution/`: planning documents
- `docs/`: images

## Documentation

`docs/` holds only images. The project documents are in the numbered folders:

- [Project brief](01-brief/project-brief.md): the decision, the audience and the scope
- [Data feasibility](02-research/data-feasibility.md) and [verdict](02-research/feasibility-verdict.md): why the evidence supports a comparison and not a forecast
- [Architecture](03-design/architecture.md): the data model
- [Adversarial review](05-validation/adversarial-review.md): the strongest objections
- [Decision log](decisions.tsv), [release readiness](RELEASE-READINESS.md) and [AI contribution record](outputs/final-package/ai-contribution.md)

## Sources

`data/raw/` holds 17 public documents from SEC EDGAR: ten Coinbase shareholder letters (Q3 2023 to Q4 2025), the Q1 and Q2 2026 earnings decks, the 2025 Form 10-K, the Q1 and Q2 2026 Forms 10-Q, and two EDGAR submissions indexes. [`artifacts/source-register.csv`](artifacts/source-register.csv) lists each URL, accession number and hash. They are Coinbase's documents, reproduced here for verification. The MIT license covers this project's code and analysis, not these filings.

## Scope and limits

- Independent analysis of public filings. Not affiliated with or endorsed by Coinbase.
- The 42% compares two quarter-ends of a path. It is not customer retention or a normal level of earnings.
- Revenue divided by volume is a ratio, not Coinbase's fee rate. It also reflects product mix and revenue that does not come from spot trading.
- Descriptive only. No causal claim, forecast or investment recommendation.
- AI assisted with the design, code, analysis and writing. No external practitioner has reviewed the work.

## License

MIT. See [LICENSE](LICENSE).

Part of [Rahil Bhavan's projects](https://github.com/RahilBhavan).

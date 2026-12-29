#!/usr/bin/env bash
# From the repository root, with research/requirements.txt available.
set -euo pipefail
python -m unittest discover -s tests
python outputs/final-package/reproduce.py
python scripts/forecast_gate.py
python scripts/prepare_descriptive_reporting.py --input data/processed/analytics-ready-metric-observations.csv --output-dir work/real-reporting-inputs --from-period 2024-09-30 --to-period 2024-12-31
python scripts/build_enhanced_analysis.py
python scripts/validate_final_evidence.py
python research/release.py study

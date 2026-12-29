# Rebuild the Coinbase study

The current study is the entire `study/` directory. `dist/` holds the earlier case study served at revenue.rahilbhavan.com and is not part of this build. It is static and has no runtime network dependency. Source links require connectivity. The historical seven-sheet workbook and two-page PDF in outputs are retained for audit only.

## Reproduce the analysis without installing anything

Extract `study/evidence.zip` in an empty directory and run `python3 reproduce.py` with Python 3.11. The script verifies SHA-256, loads the long-form observations into SQLite, checks both definition families and recomputes both factor orders, their average, the prior-quarter counterexample, the growth sensitivity and the Q1 volume substitution. It fails on missing or changed inputs. The source date is the observation’s period end. The publication timestamp is the first time the selected vintage became available. A checksum proves integrity relative to the supplied manifest, not authorship.

## Rebuild from a clean repository

Use Python 3.11 in a new virtual environment. The authored workbook uses public XlsxWriter. No private spreadsheet runtime is required. Install Node and npm for the accessibility checks.

```sh
python -m pip install -r research/requirements.txt
python -m playwright install chromium firefox
npm install --prefix work/accessibility --no-audit --no-fund axe-core@4.14.1
bash research/validate.sh
python scripts/prepare_site_dist.py work/candidate
python research/release.py work/candidate
python research/verify.py work/candidate work/screens work/accessibility/node_modules/axe-core/axe.min.js
```

On a shared host use the workload gate for heavy runs. The builder requires an empty destination and refuses optimized Python. A system Chromium at /usr/bin/chromium takes precedence over the Playwright build. Use the checks on the exact output you intend to distribute. PDF, ZIP and spreadsheet metadata can vary by runtime. Compare the rendered page, formulas and source values before approving a new manifest. The candidate does not replace `study/` automatically.

## Evidence and model boundaries

The original volume series uses matched consumer spot trades. In Q4 2025 the methodology added half the value routed off-platform. The subsequent deck also excludes stablecoin trading volume. The historical Q1 2026 figure is quarantined in original-volume.csv. It appears only in the deliberate mismatch example. For Q1 2025 the issuer narrative gives $78.1B while the table rounds to $78B. The Q4 2024 narrative gives $94.0B and 176% growth. The half-percentage-point rounding interval is a named assumption. No causal attribution follows from matching the totals.

The forecasting sample test uses complete pairs within one family. A run of 12 can qualify for study design. Actual forecast execution additionally requires explicit eligibility and consecutive history ending at the previous quarter. The rolling test admits a declared 12-quarter panel before fitting four expanding windows of 8, 9, 10 and 11 quarters. Each cutoff is inclusive through the end of its UTC date. Earlier holdout actuals can enter later folds only after disclosure. Never use a later recast as if available in an earlier quarter. Compare the driver model with prior-quarter and prior-year revenue on identical cutoffs. Report absolute errors for each fold and aggregate MAE. Four errors alone cannot establish reliable future performance. Current inputs remain descriptive only.

The workbook locks observations to prevent accidental edits. This is not security protection. The only editable assumptions are on Sensitivity. Values beyond the illustrated ranges are user choices. Stress assumptions do not carry probabilities. The worksheet status distinguishes changed, invalid and default inputs.

The supplied WOFF2 files are Latin subsets of Archivo and IBM Plex Sans. The latter subset is renamed Research Sans under the OFL. License notices travel with the site. Archived source copies are linked rather than embedded in public downloads.

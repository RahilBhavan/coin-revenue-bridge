# Release readiness

Last checked: **2026-12-28**

`study/` is the current study. `dist/` is the earlier case study served at revenue.rahilbhavan.com, and it is unchanged.

## Checked

- 27 unit tests pass.
- All 17 evidence checks pass, including the hashes of the 17 frozen SEC documents.
- `research/release.py` confirms that the study's page, memo, workbook data, source links and evidence ZIP agree.
- CI repeats these checks and tests the page in Chromium and Firefox at six widths.

## Not done

- No forecast was built, because the data has fewer than 12 comparable quarters. The forecast checks are **NOT RUN**.
- No external practitioner has reviewed the work.
- The workbook has not been tested in desktop Excel, and the page has not been tested with a screen reader.

Run `bash research/validate.sh` to repeat the local checks. See [research/README.md](research/README.md).

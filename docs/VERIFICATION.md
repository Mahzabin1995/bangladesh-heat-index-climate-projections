# Verification record

## Executed during preparation
Environment: Windows 11, Python 3.11.9, NumPy 2.4.6, pandas 2.3.3, SciPy 1.17.1, Matplotlib 3.11.2 (pins in `requirements-lock.txt`), fresh virtualenv.

```bash
python -m unittest discover -s tests -v
python -m heatbd.run --synthetic --output runs/demo
python -m coverage run --branch --source=heatbd -m unittest discover -s tests
```
Results on this environment:
- The supplied bundle shipped 15 tests, all passed. One regression test was added (see below), so the repository now has **16 tests, all passing, 0 skipped**.
- Line + branch coverage of `heatbd/`, measured with coverage.py 7.18.0: **88%** (539 statements, 210 branches). Lowest: `prepare.py` 75%, `run.py` 83%.
- The synthetic demo completed; `manifest.json` and `complete.json` carry the label "SYNTHETIC software demonstration (not Bangladesh climate results)" and all three figures carry it in their titles. CSV and GeoJSON files themselves carry no per-row synthetic flag; rely on the manifest.
- No network access is used by the workflow. Linux, macOS, other Python versions and CI have **not** been exercised.

Defect found and fixed during verification: in `station_hi.png` the colorbar was drawn over the right-hand panels and hid the easternmost station point (91.8 E) in the RCP2.6 and RCP8.5 panels; the bar legends in `seasonal_hi.png` could also touch the tallest bars. `heatbd/plots.py` now uses constrained layout and extra y-axis headroom, and `PlotLayoutTests` fails on the old layout and passes on the new one.

Test coverage by behavior (not line-coverage measurement):
- Heat-index numerical reference values, domain bounds, threshold edge cases, NWS adjustment.
- Station coordinates, schema/coverage errors, date calendars, missing future days.
- Calibration-only predictor screening, fitted model pipeline.
- MK/Sen behavior, BH q-values, GIS points and masked boundary support.
- Predictor-file length/shape and conversion.
- Full local synthetic workflow.

## Not verified
- Original BMD daily station files, missing-value treatment, exact original NCEP predictor extracts for 1985–2015, SDSM configurations, and original GIS project.
- Real-data evaluation, an exact publication replication, cross-validation against the original research software, future forecast accuracy, and independent health outcomes.
- Reproduction of the paper's numerical tables, maps, significance values, or raw data.
- Other operating systems, other Python versions, exact dependency resolution on other systems, CI.

## Reproducible next steps
1. Authenticate source files and permissions; establish matching calendars, normalization and exact station identity.
2. Obtain exact SDSM selections and parameters with the authors' help if attempting replication.
3. Run the independent model without using the validation subset to tune claims; reserve an independent period if tuning beyond the documented default.
4. Compare output against clearly extracted paper values using absolute errors and stated units; never copy published results into generated artifacts.
5. Compare MK implementation against reference software and investigate autocorrelation factor sensitivity; consider block bootstrap and multiple climate models.
6. Review figures, rerun tests and coverage on the target machine, and document the actual results only.

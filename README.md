# Bangladesh Heat Index: Historical Analysis and Climate Projections

**Research focus:** Spatial and temporal changes in heat exposure across Bangladesh.

**Research spotlight:** [Mahzabin Binte Rahman](https://scholar.google.com/citations?user=2YdyhAoAAAAJ&hl=en) · First author of the 2021 study · [GitHub: Mahzabin1995](https://github.com/Mahzabin1995)

This research-companion project translates the analytical ideas of a peer-reviewed climate study into a transparent, inspectable Python workflow. It brings together climatological data handling, statistical downscaling, heat-index calculation, trend assessment and GIS-ready outputs. A key strength of the published research is its combination of local station observations and future climate scenarios, helping identify geographically distinct patterns of heat exposure.

> Status: newly developed, independent, AI-assisted companion implementation. The synthetic demonstration is executable offline; the published observational and downscaling inputs have not been obtained. The original SDSM scripts, GIS project, and exact analysis records were not supplied. The code is not asserted to be the original 2021 implementation or an exact reproduction of the article's findings.

## Research publication and leadership

Rahman, M. B., Salam, R., Islam, A. R. M. T., Tasnuva, A., Haque, U., Shahid, S., Hu, Z., & Mallick, J. (2021). Appraising the historical and projected spatiotemporal changes in the heat index in Bangladesh. *Theoretical and Applied Climatology, 146*, 125–138. [DOI: 10.1007/s00704-021-03705-x](https://doi.org/10.1007/s00704-021-03705-x).

The published contribution statement (p. 135) credits **Mahzabin Binte Rahman** with data analysis and GIS-based mapping, and jointly with Anjum Tasnuva with literature search and initial manuscript drafting. These are substantive contributions to transforming multidecadal climate observations into an interpretable spatial and temporal heat-exposure study. The paper credits Abu Reza Md. Towfiqul Islam with study conceptualization and identifies additional coauthor interpretation, review and editing roles. We celebrate Mahzabin's documented leadership in the analytical and geospatial work while respecting all authors' contributions.

The original article lists Mahzabin's 2021 affiliation as the Department of Disaster Management, Begum Rokeya University, Rangpur. The supplied current professional profile identifies her as a Student Researcher, Trine University; confirm this current affiliation before publishing it. The paper's contribution statement does not identify the original programmer or assign sole methodology design. Do not infer these roles or describe this newly generated code as her historical work. See [contribution record](docs/CONTRIBUTIONS.md).

## Scientific objectives

- Characterize annual, hot-summer (March–May) and humid-summer (June–August) heat-index patterns using paired daily temperature and relative humidity.
- Compare historical 1985–2015 with projected 2041–2070 under CanESM2 RCP2.6, RCP4.5 and RCP8.5.
- Estimate local temperature and humidity independently from large-scale climate predictors.
- Assess trend direction and magnitude, accounting for autocorrelation in a sensitivity-aware modified Mann–Kendall test.
- Explore geographic differences with station and named climatic-zone summaries, GIS-ready point layers and optional interpolation.

The study is important because high humidity can compound thermal discomfort and heat exposure even where changes in temperature alone do not fully communicate the hazard. Regional comparisons can support climate research and preparedness planning. This work does not measure health outcomes, validate a warning system, or estimate individual clinical risk.

## Workflow architecture

```mermaid
flowchart TD
    A[Historical BMD daily temperature and RH] --> C[Local CSV / calendar / quality checks]
    B[NCEP matched large-scale predictor series] --> C
    C --> D[Station-wise chronological 70 / 30 split]
    D --> E[Calibration-only correlation screening]
    E --> F[Separate OLS temperature and humidity models]
    F --> G[Held-out T, RH and derived HI evaluation]
    F --> H[Refit on historical observations using locked features]
    I[CanESM2 RCP26 / RCP45 / RCP85 predictors] --> H
    H --> J[Projected daily temperature and bounded RH]
    C --> K[Observed daily heat index]
    J --> L[Projected daily heat index]
    K --> M[Station-year seasonal mean / category counts]
    L --> M
    M --> N[Historical MK / MMK / Sen / OLS]
    M --> O[Station / zone period comparisons]
    N --> P[CSV and GeoJSON]
    O --> P
    O --> Q[Charts; optional boundary-masked IDW]
```

The article uses the Statistical DownScaling Model (SDSM), not a neural network. The companion provides a deterministic multiple-linear-regression analogue inspired by that statistical approach. It does not replicate SDSM stochastic weather generation, exact predictor selection, calibration transformations or model-specific conditioning options. The diagram describes this companion workflow, not a newly invented architecture attributed to the original author.

## Data and provenance

| Source | Role | Coverage / access |
|---|---|---|
| [Bangladesh Meteorological Department (BMD)](https://dataportal.bmd.gov.bd/) | Daily dry-bulb temperature (°C) and mean RH (%) at 20 stations | Paper: 1985–2015; original records available upon request from corresponding authors; BMD portal may require a request/payment/permission |
| [Canadian CanESM2 predictors](https://climate-scenarios.canada.ca/?page=pred-canesm2) | Large-scale predictors under RCP2.6, RCP4.5 and RCP8.5 | Legacy scenario bundle 2006–2100; subset 2041–2070, confirm model member and calendar |
| [Canadian technical notes](https://climate-scenarios.canada.ca/?page=canesm2-predictor-notes) | Predictor definitions, grid and normalization | Legacy matching NCEP 1961–2005; CanESM2 historical 1961–2005; important coverage gap for paper calibration |
| [NOAA PSL NCEP reanalysis](https://psl.noaa.gov/data/reanalysis/) | Source for reanalysis investigation | A reconstruction requires matching grid, variables, transformations, normalization and dates; not a drop-in substitute |
| [ERA5 time series](https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels-timeseries) | Optional independent comparison only | Not the original station dataset and not implemented as a download or preprocessor |

**Critical replication gate:** The paper's 1985–2015 period extends beyond the legacy Canadian NCEP file coverage, which stops at 2005. Obtain the authors' matched predictor files or document and verify a consistent reconstruction for the missing years. The code rejects incomplete predictor coverage rather than quietly extending a series or mixing incompatible normalized datasets. Do not advertise a public BMD download that has not been verified. See [data guide](data/README.md) and [paper evidence](docs/PAPER_EVIDENCE.md).

No restricted climate data, station-coordinate guesses, published figures, or paper PDF are distributed. The synthetic fixture uses fabricated stations and variables; it is not a climate projection for Bangladesh.

## Local installation and offline operation

Tested environment: Windows 11, Python 3.11.9, NumPy 2.4.6, pandas 2.3.3, SciPy 1.17.1, Matplotlib 3.11.2 (exact pins in `requirements-lock.txt`; 16 tests pass, 88% line+branch coverage). Other platforms are untested. Python 3.10+ is the intended range. Acquire dependencies once on a connected system or use an authorized prebuilt wheelhouse for the target OS, architecture and Python version. All model fitting, statistics, plots and exports run locally and require no API key, network request, cloud service or paid compute service.

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell alternative: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m heatbd.run --synthetic --output runs/demo
```

Air-gapped setup, after downloading compatible wheels on a connected machine:

```bash
python -m pip download -r requirements.txt -d wheelhouse
# Transfer repository and wheelhouse securely to the offline workstation.
python -m pip install --no-index --find-links wheelhouse -r requirements.txt
python -m unittest discover -s tests -v
python -m heatbd.run --synthetic --output runs/offline_demo
```

The output destination must be new; results are not overwritten. The default synthetic fixture uses 1985–1992 and 2041–2044, seven invented station IDs, six artificial predictors and a fixed random seed (42). All numbers and figures in this mode are strictly software-test outputs. No historical code-development circumstances are asserted.

### Real-data command (after obtaining and checking local inputs)

```bash
python -m heatbd.run --historical data/historical.csv \
  --future data/future.csv --stations data/stations.csv \
  --historical-years 1985 2015 --future-years 2041 2070 \
  --historical-calendar gregorian --future-calendar noleap \
  --max-features 5 --hi-method paper --min-coverage 0.95 \
  --output runs/independent_real
```

The future-calendar argument above is an illustration; determine it from authoritative source metadata, not from the scenario name. If the source is Gregorian, change it to gregorian. A 360-day model calendar is unsupported and must not be silently converted. The historical coverage threshold is a companion choice, not permission to delete observations from the paper. Each future station/scenario must have all expected days. Use a different new output directory for each sensitivity run.

Optional local spatial interpolation, with an authorized real WGS84 GeoJSON Polygon or MultiPolygon boundary:

```bash
python -m heatbd.run --historical data/historical.csv --future data/future.csv \
  --stations data/stations.csv --future-calendar noleap \
  --boundary data/bangladesh_boundary.geojson --grid-step 0.1 --max-km 100 \
  --output runs/independent_map
```

Station and trend GeoJSON can be displayed in QGIS using supplied authoritative coordinates. The optional inverse-distance-weighted (IDW) grid is an independent visualization choice; the original interpolation settings were not established from the PDF. It is limited by distance to available stations and clipped to the supplied polygon. Do not use an invented boundary, station locations, or raster interpolation as measured values.

## Statistical methodology

The analytical learning task has two continuous dependent variables, daily observed temperature and daily relative humidity, and matched predictor columns, not classifications and not image data. For each station and each target:

1. Sort historical rows by date. Reserve the first 70% as calibration and remaining 30% as validation, using the chronological cutoff. The paper reports a 70:30 division but does not establish the exact ordering; temporal division is a leakage-resistant companion decision.
2. Rank nonconstant predictors by absolute Pearson correlation with the target using calibration rows only; use at most five by default. This selection limit is configurable and is not an original reported hyperparameter.
3. Center and scale selected predictors on calibration rows; fit OLS with intercept using least squares. Reject rank-deficient designs.
4. Evaluate validation temperature and RH separately and derived HI on paired held-out days. Report R², RMSE, MAE, prediction-minus-observation bias, residual standard deviation, and Durbin–Watson.
5. Lock the selected feature set and refit on all available historical observations for future inference. Clip projected RH to 0–100% and report clipping counts; reject implausible temperatures. These are explicitly new companion choices.
6. Compute daily heat index, then annual/MAM/JJA means and heat-index-band day counts. The order matters because the regression formula is nonlinear.
7. Summarize station periods with equal weighting across valid years; use equal-station means for climatic zones. Report paired-station and valid-year counts. Change is projected minus historical in °F or °C increments.
8. Run original Mann–Kendall, Sen slope, OLS and a Yue–Wang-style autocorrelation-adjusted MK test on annual or seasonal station-year series; record invalid/gapped corrections instead of forcing a p-value. BH q-values are included as exploratory multiplicity control.

For the historical Gregorian period, 31 complete years contain 11,322 days per station; the projected 30-year Gregorian period contains 10,957 days per station (10,950 for no-leap). These are expected calendar counts, not the paper's available sample counts.

### Heat-index equation and categories

Convert the temperature T from °C to °F first: T = 1.8 × Celsius + 32. R is relative humidity in percent (not a fraction). The Rothfusz polynomial is

HI = -42.379 + 2.04901523T + 10.14333127R - 0.22475541TR - 0.00683783T² - 0.05481717R² + 0.00122874T²R + 0.00085282TR² - 0.00000199T²R².

The equation uses the standard coefficients from the [US National Weather Service formula](https://www.weather.gov/tbw/heatindex), correcting apparent notation errors in the article's printed equation. The paper-style polynomial is retained for comparison; it can be unreliable outside its intended warm/humid domain. The optional nws method uses the operational screening formula and low/high RH adjustments, but retains paper research categories for comparisons.

| Research band | Companion boundary convention (°F) |
|---|---|
| Below caution | HI < 80 |
| Caution | 80 ≤ HI < 90 |
| Extreme caution | 90 ≤ HI < 105 |
| Danger | 105 ≤ HI ≤ 130 |
| Extreme danger | HI > 130 |

These are the paper's research bands with explicit non-overlap at boundaries, not a current operational alert threshold. For example, NWS operational chart thresholds differ. Heat index assumes shaded, light-wind conditions and is not a substitute for locally issued guidance.

## Reported findings versus independently executed findings

The paper reported generally greater humid-summer than hot-summer HI, increasing patterns across several northern, northeastern and southcentral locations, and generally greater future HI under RCP8.5. It also reported spatial exceptions, including some northwestern decreases. Reported examples include annual northern values of about 81–84°F in 1985–2015 and 85–86°F in future projections, and northeastern humid-summer ranges of approximately 89–92°F historically and 92–94°F in future projections. These are paper-derived summaries, not values calculated by this code. The article's percentage changes on a Fahrenheit scale are not adopted as the companion's primary metric because Fahrenheit has an arbitrary zero.

Only the synthetic software demonstration and tests have been executed during preparation of this package. Real-data metrics, replicated plots and statistical significance remain unverified. See [evidence notes](docs/PAPER_EVIDENCE.md) for article-specific qualifications.

## Output artifacts

| Artifact | Contents |
|---|---|
| manifest.json, complete.json | Data status, configuration, input SHA-256 hashes for local data, versions and completion marker |
| input_coverage.csv | Per-station/scenario expected/input/paired days and coverage |
| validation_metrics.csv | Held-out per-station T, RH and derived HI metrics |
| validation_local.csv | Paired held-out observations and model predictions |
| model_parameters.json | Selected features, coefficients, centering/scaling, dates via metrics, and clipping counts |
| daily_hi_local.csv | Observed and modeled T/RH/HI with scenario, location and research band |
| station_year_season.csv | Coverage-qualified annual/MAM/JJA means and category-day counts |
| station_period.csv, zone_period.csv | Period means, comparisons and coverage counts |
| historical_trends.csv | MK / MMK / Sen / OLS / BH results with validity status |
| station_points.geojson, trend_points.geojson | Station-level period and trend layers |
| seasonal_hi.png, station_hi.png, annual_density.png | Status-labeled summary graphics |
| idw_grid_local.csv | Optional boundary-masked IDW grid; no artificial coverage beyond threshold |

Local results can disclose copyrighted or restricted input-derived data. Keep runs private until distribution rights and output provenance are confirmed.

## Repository structure

- heatbd/ — model, validation, data preparation, heat index, aggregation, trend statistics, spatial tools, visualization and CLI.
- tests/ — reference formula, thresholds, data checks, training leakage, statistical tests, GIS adapter, and end-to-end offline integration.
- data/ — schemas and access instructions, never restricted observations.
- configs/ — research protocol and illustrative predictor converter manifest.
- docs/ — paper evidence, contribution record, verification and limitations.
- CITATION.cff — scholarly citation metadata.

## Quality, limitations and citation

The companion is designed for clarity and reproducibility rather than retrospective claims of authorship. The study's single climate model, finite station network, missing-data treatment, possible nonstationarity and uncertainties in future humidity all constrain interpretation. The companion adds limitations from its simplified MLR, rank-based feature selection, fixed historical relationships, different source calendars, uncertain exact SDSM options and aggregation differences. The published article should be cited for the scientific study, not cited as proof that new code was used in 2021.

Please retain all eight authors in citations and acknowledge the first author's documented analytical and GIS contributions. Review repository licensing and ownership before public release: no software license is granted by this draft, nor is a license to redistribute original climate data or publisher material implied.

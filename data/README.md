# Data acquisition, preparation and local schemas

## 1. Historical targets
The study uses Bangladesh Meteorological Department (BMD) daily dry-bulb temperature and mean relative humidity at 20 stations during 1985–2015. Raw files are not in the attached article. Request the matching observations, station inventory, imputation/quality-control records and redistribution permission via the corresponding authors or BMD portal: https://dataportal.bmd.gov.bd/. Do not use synthetic data or a proxy as the original record.

Station labels shown in the supplied paper include Rangpur, Bogura/Bogra, Rajshahi, Ishurdi, Mymensingh, Sylhet, Srimangal, Dhaka, Faridpur, Jashore/Jessore, Satkhira, Cumilla/Comilla, Chandpur, Feni, Chattogram/Chittagong, Cox's Bazar, Barishal/Barisal, Patuakhali, Bhola and Khepupara. Verify exact station IDs, geographic coordinates, region assignment and names from BMD. The seven named zones accepted by the code are northern, northwestern, western, southwestern, southcentral, northeastern and southeastern. Use named zones rather than unresolved letter mappings.

## 2. Predictors
Canadian government legacy CanESM2 predictor source: https://climate-scenarios.canada.ca/?page=pred-canesm2
Technical notes: https://climate-scenarios.canada.ca/?page=canesm2-predictor-notes

The public legacy bundle's matching NCEP reference spans 1961–2005. CanESM2 historical data likewise cover 1961–2005; future RCP series cover 2006–2100. The source describes the r1i1p1 model realization; the article does not establish that it used this exact member. The source's T42 128×64 (~2.8125°) grid, 1971–2000 normalization reference and wind-direction exception must be respected. Do not substitute the CanESM2 historical run for observed reanalysis during calibration.

Candidate predictor codes in the legacy package (not known selected paper variables):
| Group | Codes |
|---|---|
| Surface | mslp, prcp, shum, temp |
| Near-surface circulation | p1_f, p1_u, p1_v, p1_z, p1th, p1zh |
| 500 hPa circulation | p500, p5_f, p5_u, p5_v, p5_z, p5th, p5zh, s500 |
| 850 hPa circulation | p850, p8_f, p8_u, p8_v, p8_z, p8th, p8zh, s850 |

The documented filename family uses prefixes ncep, cesh, ces2, ces4 and ces8 and suffix gl.dat, but use the file listing and technical notes to establish exact spelling and time axis. Compile grid-cell/station mappings using authoritative station coordinates, matching spatial method and calendar. The companion accepts already harmonized predictor values (with p_ prefix, e.g. p_temp, p_mslp); do not compute a second physically inconsistent normalization between source series. OLS standardization is an additional fitted numerical transformation using the calibration or refit historical rows consistently.

**Gap:** obtain the authors' matched 1985–2015 predictors, or explicitly reconstruct the missing 2006–2015 NCEP features from https://psl.noaa.gov/data/reanalysis/ with validated source/grid/units/normalization. Record source versions and SHA-256. No automatic downloader or reanalysis feature builder is supplied. Exact full-period replication is blocked until these inputs exist.

## 3. Local conversion and join

Optional converter for numeric one-column files on disk: use configs/predictor_manifest.example.json as a schema example, fill one record for each station, scenario and predictor. Each source file must be header-free, have exactly one value per day, and have an independently verified complete start/end year and calendar. Normalize missing-value sentinels such as -9999 to missing and resolve them via a documented appropriate procedure before running the converter; sentinel recognition cannot be inferred generically.

```bash
python -m heatbd.prepare --manifest data/predictor_manifest.json --output runs/converted
```

The converted file is a local wide table with station_id, scenario, date, and p_* columns. For a full input archive, slice dates to 1985-01-01 through 2015-12-31 and 2041-01-01 through 2070-12-31 after checking matching calendars. For historical rows, join to verified BMD observations on station_id and date, enforcing one-to-one keys; retain missing target values only when defensible coverage requirements remain met. Drop the historical scenario column if desired. For future rows retain scenario and all predictors. If the dates, keys, coverage or grids differ, stop and resolve them; do not join by row index.

## 4. Input contract

historical.csv: station_id,date,temp_c,rh_pct,p_temp,p_mslp,... All p_* feature names must also appear in future.csv. Temperature Celsius and RH percent. Historical targets may be empty, but predictors must be finite. At least 95% paired historical day coverage per station required by default, and coverage filtering is also used for each station-year-season. Duplicate dates are rejected.

future.csv: station_id,date,scenario,p_temp,p_mslp,... Scenario strings are rcp26, rcp45, rcp85. Exactly one row per station, date and scenario on the selected calendar. No future actual target labels needed.

stations.csv: station_id,zone,latitude,longitude. Unique verified station IDs and geographic metadata, degrees WGS84. No duplicate or invented actual station coordinates.

All IDs should be treated as strings, and dates as YYYY-MM-DD. Gregorian and no-leap calendars supported; arbitrary model calendars are unsupported. Input template CSVs contain headers only, not fake values.

## 5. Preservation and rights
Save source version, model member, grid, extraction coordinates, date limits, calendar, transformations, permissions and checksums in a private provenance log. The workflow hashes the three input files and optional boundary. Original study results are distinct from a local independent benchmark. Optional reanalysis proxies such as ERA5 require their own provenance, unit conversions and RH derivation, and must be described as a new analysis rather than original data.

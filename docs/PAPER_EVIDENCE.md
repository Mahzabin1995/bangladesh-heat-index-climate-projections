# Paper-to-code evidence ledger

Primary source: supplied 2021 article, 14 pages, journal pages 125–138, DOI 10.1007/s00704-021-03705-x. Published online 23 July 2021. Publisher: https://link.springer.com/article/10.1007/s00704-021-03705-x ; PubMed: https://pubmed.ncbi.nlm.nih.gov/34334853/.

## Source crosswalk
| Location | Published methodology or result (paraphrased) | Companion implementation / gap |
|---|---|---|
| Section 2 and Fig. 1 | 20 BMD stations, seven climate zones | User-authorized metadata CSV; synthetic fixture separate |
| Section 2 | Daily dry-bulb temperature and daily mean RH, 1985–2015 | Explicit units and station/day matching |
| Section 2 | <5% missing values addressed using past same-day or neighboring records in consultation with BMD staff | Coverage validation; no invented imputation. Provider treatment logs needed |
| Section 2 | Homogeneity and autocorrelation checks | MK sensitivity diagnostics; exact original pre-analysis checks not specified in executable detail |
| Section 2 | NCEP predictors, 26 candidates; SDSM based on MLR, CanESM2 | Local matched predictor schema, OLS analogue; exact predictors and model configurations unavailable |
| Section 2 | 70% calibration and 30% validation; R², SE, DW | Chronological split; R², residual SD (not assumed identical to article's SE), DW plus RMSE/MAE/bias |
| Section 2 | RCP2.6/4.5/8.5, 2041–2070 | Scenario/date coverage required, no future truth |
| Eq. 2 / Section 2.4 | HI formula and research categories | Standard polynomial; temperature conversion, RH bounds and explicit edge convention |
| Section 2 trend method | MK autocorrelation adjustment and Sen slope | Tie-corrected MK plus detrended all-lag Yue–Wang-style correction, Sen, OLS and BH |
| Figs 2–3 | Temporal heat-index comparisons | Station/year & zone means, independent charts |
| Fig. 4 | Kernel density comparisons | Independent annual-density charts |
| Figs 5–6 | Historic and future spatial patterns | GeoJSON points and optional IDW grid; no claim of identical interpolation |
| Fig. 7 | Spatial trend patterns | Station trend GeoJSON; Sen °F/decade |
| p. 135 | Author contributions and data availability | Separate role and access records |

## Source-reported observations
- Annual and hot/humid summer differences are not uniform: several northeastern, northern and southcentral locations increase while some northwestern locations decrease.
- Humid summer generally has higher heat index; projected RCP8.5 is generally highest among the modeled scenarios.
- Northern annual: approximately 81–84°F historically and 85–86°F projected; northeastern humid summer: approximately 89–92°F historically and 92–94°F projected. These are descriptive ranges from the article, not independently reproduced.
- The study describes relatively strong increases in Rangpur hot summer; percentages on Fahrenheit are dependent on scale origin. The companion instead exports absolute changes.
- Barishal is discussed as a high humid-summer HI location. The article notes station-level exceptions to widespread changes, including Bogra, Faridpur and Chattogram in hot summer; Bogra, Khepupara, Satkhira and Cox's Bazar in humid summer.
- Figure 7 includes some high positive Z statistics and a Sen slope legend approximately -0.01 to 0.03°F/decade as labeled. Exact original trend aggregation and station-level p-values are not established. Do not reproduce the paper's apparent p-value wording error or claim statistical confirmation from the synthetic run.
- The climatic-zone letter assignments are internally inconsistent between Fig. 1 and prose for A/E. Use named zones verified from source metadata; never infer zone letters from the ranking text.

## Further technical references
- NWS Rothfusz procedure and coefficients: https://www.weather.gov/tbw/heatindex
- Contemporary heat-index chart/conditions: https://www.weather.gov/ama/heatindex
- Anderson, Bell & Peng, 2013, Methods to calculate the heat index as an exposure metric in environmental health research: https://doi.org/10.1289/ehp.1206273
- Yue & Wang, 2004, The Mann–Kendall test modified by effective sample size to detect trend in serially correlated hydrological series: https://doi.org/10.1023/B:WARM.0000043140.61082.60
- R modifiedmk implementation documentation, Yue–Wang method (independent reference, not executed as a cross-validation): https://search.r-project.org/CRAN/refmans/modifiedmk/html/mmky.html
- Sen, 1968, Estimates of the regression coefficient based on Kendall's tau: https://doi.org/10.2307/2285891
- Canadian official predictors and technical notes: https://climate-scenarios.canada.ca/?page=pred-canesm2 ; https://climate-scenarios.canada.ca/?page=canesm2-predictor-notes

The companion's all-lag MMK factor uses autocorrelations of Sen-detrended series estimated with a common sum-of-squares denominator. It explicitly suppresses the adjusted p-value when the series has missing years or the correction is too small/nonpositive. A constant/deterministic detrended series falls back to factor 1 and is tagged. It uses tie-corrected variance and continuity correction. This is an exploratory, short-series-sensitive procedure; report both ordinary and adjusted tests, the effect size and status. Do not claim independent R-package equivalence. BH is across available station/season tests, not an original article feature. 

# Study 32 (S32) — Trade concentration, import dependence and global price shocks

**Status:** local-complete (`measured`, not published). Third-party independent adversarial
verification (TH-Lab rule 5, separate agents, isolated copies) was completed on 2026-12-25:
Round 1 scored **8.0 / 10, conditional hold** (one major finding M1, four minor findings m1-m4);
M1 and m1-m3 were fixed and the locally closable gate gaps in m4 were reinforced
(`audit_response.md`), and the Round 2 re-audit of that revision scored **8.5 / 10, publishable**:
0 critical, 0 major, 0 unresolved prior findings, and 2 new minor wording findings
(R2-m1, R2-m2) closed in this revision. Non-blocking residual gate gaps remain (C4b, C5b, C20b,
R2-P1..P5); no third-round re-audit, no human peer review and no DOI. Three failed or unused
sources are recorded and supply no value. All estimates are observational associations, not
causal effects.

**Question.** Where are the blind spots and reporting lags in global trade statistics, and how are
food and fuel import dependence, trade openness and export product concentration associated with
inflation surges and growth slowdowns across economies and during the 2008--09, 2020 and 2022
global shocks?

## Headline results (associated, not causal)

- **Two-sided data blind spot.** Trade openness current 80.2% of the 217 real economies (174), with
  94.4% of population covered, but Food import shares current 67.3% (146), and fuel import shares
  are the same (146). A 2022 export HHI covers 76.5% of economies (166; 91.3% of population); 51 economies
  are stale or never. Core trade set complete 56.7% (123 of 217). Core complete in low-income
  economies 24.0% (6 of 25), against 61.6% in high-income and 66.1% in upper-middle-income
  economies. Low-income 2022 HHI coverage is 56.0% (14 of 25).
- **2022 cross-section: no uniform import-dependence gradient.** With main controls (log GDP per
  capita, exchange-rate depreciation, current account, reserves, investment), the standardised
  coefficients of food imports, fuel imports, trade openness, primary export share and export HHI
  with inflation and GDP growth are all statistically indistinguishable from zero at the 5% level
  (e.g. food imports and inflation -0.051 SD, 95% CI -0.161 to 0.058, p=0.353, N=124). The
  bivariate trade-openness inflation association is negative (-0.164, p=0.037) but reverses after
  controls (0.008, p=0.915). The fiscal extension (smaller N=91) gives primary export share +0.226
  (p=0.007) and fuel imports -0.131 (p=0.067).
- **2008--09 commodity cycle.** In 2008, primary export share (+0.219, p=0.026) and export HHI
  (+0.275, p=0.011) are positively associated with inflation; food import dependence is negatively
  associated with GDP growth after income controls (-0.229, p=0.002; main -0.130, p=0.074). In
  2009, food imports are negatively associated with inflation (-0.185, p=0.061; fiscal -0.244,
  p=0.045) and primary export share positively (+0.237, p=0.034). The 2020 cross-section is near
  zero throughout; the 2019 pre-shock HHI benchmark is also null.
- **Panel, 2000--2023 (two-way FE, country-clustered CR1).** Trade openness is positively
  associated with inflation (0.055 pp per pp, 95% CI 0.006 to 0.105, p=0.028; 3.16 pp per SD) and
  growth (0.036 pp, CI 0.021 to 0.050, p<0.001; 2.02 pp per SD). Food import dependence has a
  negative bivariate growth association (-0.158, p<0.001), attenuating with controls (-0.068,
  p=0.179) but remaining in the balanced panel (-0.2366, p=0.001) and under extreme exclusion
  (-0.1249, p=0.008). The three-wave export HHI panel is null.
- **Nonlinear thresholds.** 2008 food imports and inflation: inverted U, quadratic turning point
  14.6%, hinge knot 10.6%, slope change -0.688 (p=0.022). 2009 fuel imports and inflation: U shape,
  turning point 14.8%, knot 13.2%, slope change +0.584 (p=0.001). 2020 trade openness and growth:
  negative below the 71.9% knot (-0.132, p<0.001), flatter above (change +0.139, p=0.001). 2022
  quadratic and hinge terms are not significant at 5%.
- **Food versus fuel and typology.** Same-sample food-minus-fuel differences are small and mostly
  imprecise; the closest is 2009 inflation (-0.235, p=0.071; food -0.170, fuel +0.064). In 2022,
  the 11 economies high in both food and fuel imports had mean inflation 7.88% and growth 6.28%,
  against 12.20% and 3.77% in the 93 neither-high economies (difference -4.32 pp inflation, +2.51 pp
  growth); high-fuel-only economies had mean inflation 16.06%.
- **Gap accounting (descriptive).** The 2022 high-income minus low/lower-middle-income inflation
  gap is -11.83 pp (means 7.96% vs 19.80%); observables account for -9.63 pp (81.4%, p=0.004),
  mainly the current account balance (-6.37 pp, 53.9%). The top-quartile food-plus-fuel import
  exposure gap is +7.49 pp (18.80% vs 11.31%); only 37.0% is accounted for (2.77 pp, p=0.446),
  leaving 4.72 pp unexplained.

## Data sources (public, zero-cost)

All raw files are public products fixed by SHA-256 in `data/manifest.json` (26 files, 42.1 MB).
Twenty WDI indicators (1995--2024), indicator metadata, World Bank country metadata, the UN
Comtrade reporter reference list and three Comtrade HS2 export vintages (2008, 2019, 2022) are
used. Probed but unused: the World Bank WITS API returned HTTP 403; the IMF WEO DataMapper
returned HTTP 403 on an initial probe and HTTP 200 on a later probe (not used); the legacy WDI
series `TX.CONC.IND.XQ` returned HTTP 200 but has no observation for any of the 217 real economies
in 1995--2024. No failed or unused source supplies a value and no value is imputed.

## Validation status (as of 2026-12-25)

| Item | Status | Evidence |
|---|---|---|
| Raw public files fixed by SHA-256 | **measured** | `data/manifest.json`: 26 files, 42.1 MB; G2 re-hashes all 26 |
| WDI panel / cross-section / coverage lags | **measured** | `panel.csv` (5,208 rows), `cross_section.csv` (217), `coverage_lag.csv` (4,557), `hhi.csv` (503); G7 re-derives every cell from raw |
| Export HHI from UN Comtrade HS2 exports | **measured** | 503 economy-year rows: 2008 167, 2019 170, 2022 166; G7 recomputes HHI, top share and active chapters from raw rows |
| Cross-sectional associations (38 models) | **measured (observational)** | `cross_section.models[]`; HC1; six specifications; `tests/test_analysis.py` recomputes one model |
| Panel two-way FE (8 + 2 HHI models) | **measured (observational)** | `panel_fe.models[]`, `hhi_panel.models[]`; country-clustered CR1; balanced and extreme-excluded sensitivity |
| Quadratic and hinge nonlinearities (12 pairs) | **measured (descriptive)** | `nonlinear.pairs[]`; turning points are sample-specific |
| Food-versus-fuel horse race (8 models) | **measured (same-economy comparison)** | `food_vs_fuel.models[]`; difference identity tested |
| Oaxaca--Blinder gap accounting | **measured (descriptive)** | `decomposition.*`; explained + unexplained = gap identity tested; not causal |
| "What would happen if..." policy counterfactuals | **not run** | no counterfactual is estimated; all decompositions are descriptive |
| Third-party independent adversarial verification | **Round 2 done (8.5/10, publishable); M1 and m1-m3 fixed; m4 locally reinforced with residual non-blocking gaps remaining (C4b, C5b, C20b, R2-P1..P5); R2-m1, R2-m2 closed** | `independent_verification_report.md` (2026-12-25, separate agents, isolated copies; Round 2: 0 critical, 0 major, 0 unresolved prior findings, 2 new minor wording findings closed); `audit_response.md` records each fix and the re-run gates; no third-round re-audit, no human peer review |
| Publication / journal peer review | **not done** | `status: measured`; no submission |

## Reproduce (from this folder)

```bash
python3 src/build_data.py
python3 src/analysis.py
python3 src/build_tables.py
python3 src/make_figures.py
python3 src/verify_bib.py
python3 src/build_package.py
python3 -m pytest -q tests
python3 src/check_numbers.py --json
```

PDF build: `cd paper && SOURCE_DATE_EPOCH=1798156800 tectonic --keep-logs main.tex`
(`SOURCE_DATE_EPOCH=1798156800` is 2026-12-25 00:00:00 UTC; the same epoch reproduces
`paper/main.pdf` bytes; re-run `python3 src/build_package.py` after any rebuild so the ZIP stays
byte-identical). The manifest and results JSON contain no timestamps.

## Known limitations

- All estimates are observational associations, not causal effects; import shares and export
  concentration are equilibrium outcomes that co-move with income, geography, exchange-rate
  regimes and policy.
- The Comtrade HHI exists only for 2008, 2019 and 2022 and uses HS2 chapters; the 2022 vintage
  has a two-year reporting lag.
- Food and fuel import shares are shares of merchandise imports, not shares of total supply or
  gross output, and do not measure the origin concentration of imports.
- Fiscal data (government expense) are sparse; the fiscal extension has a much smaller sample.
- Low-income economies have the smallest samples and lowest coverage; group contrasts are less
  precise than point estimates suggest.
- Extreme-value thresholds and 75th-percentile typology cut-offs are fixed descriptive rules.
- Thirty-eight cross-sectional models increase the chance of marginal p-values by chance; marginal
  results are reported as such and not as established effects.
- Gap accounting is descriptive and conditions on observed covariate means; it is not causal
  mediation.

## AI use disclosure

This study was carried out under the author's direction with the assistance of an AI agent
(model formulation, implementation, execution, analysis, figures, tables, drafting and number
verification). The author reviewed the results and limitations and takes full responsibility for
the content.

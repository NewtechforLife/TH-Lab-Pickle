English | [한국어](README.ko.md)

# Study 33 (S33) — Global R&D and innovation concentration: blind spots, associations and gaps across economies

**Status:** local-complete (`measured`, not published). Author-side gates pass: **1,241 macros**
bound to `results/analysis_results.json`, 16 tables, 6 figures, 17-page PDF, 22 verified
references. Third-party independent adversarial verification (TH-Lab rule 5, a separate agent in
an isolated copy) was completed on 2026-12-26: round 1 scored **8.0/10 — conditional hold** (one
major finding M1, a duplicated and misstated Korean conclusion sentence; four minor findings
m1-m4: two figure labels, the ZIP hash in `RESEARCH_INDEX.json`, gate coverage gaps), all five
were fixed and the gates strengthened (`audit_response.md`), and the round 2 re-audit of the
corrected package scored **8.5/10 — publishable**: 0 critical, 0 major, 0 unresolved prior
findings (M1, m1, m2 and m3 closed; m4 partially reinforced — 6 of the 7 sealed tampers missed in
round 1 are now detected, C14b remains undetected, and 7 of 13 new bypass probes (P3, P5, P6,
P8, P9, P11, P12) still pass as non-blocking residual gate gaps). The one new minor finding
R2-m1 (the L-235 defence rule claimed negation rejection and conclusion-sentence pins that the
gate does not implement) was closed by stating those parts as manual follow-up tasks. The report
is `independent_verification_report.md` (SHA-256 `533e3ddd76c6…`); no third-round re-audit and no
human peer review exist. All estimates are observational associations, not causal effects.

**Question.** Where are the blind spots and concentration in global R&D and innovation statistics,
and how are R&D investment, researcher density, patents and scientific output associated with
high-technology exports, manufacturing share and long-run growth across economies?

## Headline results (associative, not causal)

- **Coverage and the 2024 vintage.** R&D expenditure is current (lag 0) for 32 economies (14.7%)
  in 2024 against 85 in 2023 and 86 in 2022, so the cross-section uses 2022; researchers are
  current for 30 (13.8%), high-technology exports for 144 (66.4%) while journal articles 197
  (lag 1-2), 20 never. That R&D sample covers 89.9% of world GDP but only 67.9% of world
  population. All core innovation variables are complete in 2022 for 60 economies (27.6%) —
  43.0% of high-income economies (37 of 86) and 0.0% of low-income economies (25 economies, 0
  complete).
- **Concentration.** Estimated R&D spending totals 2.02 trillion (2015 US$); the largest economy
  holds 36.9%, the top five hold 75.2%, the top ten 86.6%, HHI
  1939, Gini 0.895. Patent applications are the most concentrated quantity (top five 86.8%),
  followed by researchers (top five 64.8%), IP charge receipts (top five 67.8%), journal articles
  (top five 54.9%) and world GDP as the benchmark (top five 55.0%).
- **Cross-section, 2022.** A one-SD higher R&D/GDP ratio is associated with a 0.277 SD (95% CI
  0.063 to 0.490, p=0.012, N=70) higher high-technology export share after the five main controls,
  against 0.320 SD bivariate (p<0.001). Resident patents per million (0.183 SD, p<0.001, N=87)
  and articles per million (0.253 SD, p=0.061) point the same way. Ten-year real GDP per capita
  growth is null: bivariate 0.062 (p=0.425), main -0.014 (p=0.937).
- **Panel two-way FE, 2000-2023.** A one percentage point higher R&D/GDP ratio is associated with
  +3.191 pp (95% CI +0.797 to +5.585, p=0.009) higher high-technology export share
  (3.41 pp per SD); growth with R&D is null (-0.021, p=0.973) and resident patents per million carry a small
  negative growth association (-0.003, p=0.037; -1.21 pp per SD).
- **Nonlinearity, 2022.** Manufacturing value added has an inverted-U association with R&D
  intensity: quadratic turning point 3.42% (95% CI 2.24 to 4.61, p<0.001), hinge knot 1.02%,
  slope below 7.604, slope change -7.583 (p=0.008), slope above 0.021 (p=0.985). The medium- and
  high-technology manufacturing share flattens later: turning point 4.85%, quadratic b2 -2.579
  (p=0.001), slope change -12.223 (p=0.034). No threshold appears for high-technology exports,
  growth or researchers per million.
- **Gap accounting, 2022.** The leader-laggard high-technology export gap (top-quartile versus
  bottom-half R&D) is 11.71 pp (23.20% against 11.49%); covariates explain 8.54 pp (95% CI 2.13 to
  14.94, p=0.010), so 72.9% accounted for by observables (p=0.010), leaving 3.17 pp unexplained.
  The manufacturing gap is 4.76 pp (explained 2.47, 51.9%, p=0.083) and the ten-year growth gap
  0.26 pp (explained 0.07, 25.6%, p=0.889). The high-income minus low/lower-middle-income gap in
  high-technology exports is 14.60 pp (18.08% against 3.47%), explained 15.93 (109.1%), residual
  -1.32 pp.
- **Data provenance.** Raw manifest: 25 raw files, 37.6 MB fixed by SHA-256 — 20 WDI indicators
  (1995-2024), indicator metadata, country metadata, three OWID grapher CSV mirrors used only as a
  secondary cross-check, and WDI `ST.INT.ARVL` fetched but unused (tourism arrivals, not an
  innovation indicator). Bound rules set 30 records in 5 series to missing (12 of them R&D/GDP)
  and keep 188 genuine zeros. OWID mirror check: for R&D 2467 overlaps (2457 with a bounded WDI
  value), 1991 within tolerance, 198 differ by more than 1%; journal articles agree for 5488
  overlaps. Three probed endpoints failed (UNESCO UIS API 404, OECD SDMX 404, an OWID patent CSV
  slug 404) and the WIPO statistics entry page returned HTML, not data; none supplies a value and
  no value is imputed.

## Data sources (public, zero-cost)

World Bank World Development Indicators via the indicator API (20 used series: R&D expenditure
`GB.XPD.RSDV.GD.ZS`, researchers `SP.POP.SCIE.RD.P6`, technicians `SP.POP.TECH.RD.P6`, patent
applications `IP.PAT.RESD` and `IP.PAT.NRES`, scientific journal articles `IP.JRN.ARTC.SC`,
high-technology exports `TX.VAL.TECH.MF.ZS`, IP charge receipts and payments `BX.GSR.ROYL.CD` and
`BM.GSR.ROYL.CD`, tertiary enrolment `SE.TER.ENRR`, internet users `IT.NET.USER.ZS`, gross capital
formation `NE.GDI.TOTL.ZS`, GDP per capita `NY.GDP.PCAP.KD`, GDP growth `NY.GDP.MKTP.KD.ZG`,
manufacturing and industry value added `NV.IND.MANF.ZS` and `NV.IND.TOTL.ZS`, medium- and
high-technology manufacturing value added `NV.MNF.TECH.ZS.UN`, education expenditure
`SE.XPD.TOTL.GD.ZS`, trade openness `NE.TRD.GNFS.ZS`, population `SP.POP.TOTL`), indicator
metadata and country/income metadata; three OWID grapher CSV mirrors (research-spending-gdp,
researchers-in-rd-per-million-people, scientific-and-technical-journal-articles) for a secondary
vintage cross-check only. See `data/manifest.json` and `data/data_inventory.json`.

## Validation status (as of 2026-12-26)

| Item | Status | Evidence |
|---|---|---|
| Raw public files fixed by SHA-256 | **measured** | `data/manifest.json`: 25 files, 37.6 MB; G2 re-hashes all 25 |
| WDI panel / cross-section / coverage lags / coverage by year | **measured** | `panel.csv` (5,208 rows), `cross_section.csv` (217), `coverage_lag.csv` (4,340), `coverage_by_year.csv` (600); G7 re-derives every cell from raw |
| Derived variables (logs, totals, per-million rates, IP shares, 10y/20y growth) | **measured** | `panel.csv` columns; G7 recomputes all 15 derived columns row by row from raw |
| OWID secondary cross-check | **measured** | `owid_crosscheck.csv` (3 series); G7 re-derives overlap counts from raw CSVs |
| Cross-sectional associations (12 models x 6 specifications) | **measured (observational)** | `cross_section.models[]`; HC1; `tests/test_analysis.py` recomputes one model |
| Joint innovation model (3 outcomes) | **measured (observational)** | `joint_innovation.models[]`; 60-61 economies |
| Panel two-way FE (16 models, balanced and extreme-excluded) | **measured (observational)** | `panel_fe.models[]`; country-clustered CR1 |
| Quadratic, hinge and quartile nonlinearities (7 pairs) | **measured (descriptive)** | `nonlinear.pairs[]`; turning points sample-specific; back-transform checked |
| Oaxaca-Blinder and three-fold gap accounting | **measured (descriptive)** | `decomposition.*`; explained + unexplained = gap and three-fold sum tested; not causal |
| "What would happen if..." policy counterfactuals | **not run** | no counterfactual is estimated; all decompositions are descriptive |
| Third-party independent adversarial verification | **round 2 done — 8.5/10, publishable** | `independent_verification_report.md` (2026-12-26, SHA-256 `533e3ddd76c6…`): round 1 8.0/10 conditional hold (1 major M1, 4 minor m1-m4) → round 2 8.5/10 publishable; 0 critical, 0 major, 0 unresolved prior findings (M1, m1-m3 closed; m4 partially reinforced: 6/7 round-1 tampers now detected, C14b remains, 7 of 13 new probes pass as non-blocking residual gaps); new minor R2-m1 closed (L-235 states the unimplemented negation-rejection and conclusion-pin parts as manual follow-up); fixes in `audit_response.md`; no third-round re-audit, no human peer review |
| Human peer review / publication | **not done** | `status: measured`; no submission |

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

- All estimates are observational associations, not causal effects; R&D, patents, researcher
  density, export composition and income are jointly determined and co-move with industrial policy,
  geography and statistical capacity.
- The 2022 cross-section covers 86 economies with a bounded R&D value, and the panel is unbalanced
  with country coverage that differs by series; low-income economies have the lowest coverage.
- Innovation statistics arrive with long and unequal lags; the OWID vintage cross-check shows that
  "latest value" depends on the data vintage as much as on the country.
- R&D is expenditure as percent of GDP regardless of performing sector; patent counts depend on
  filing incentives; journal articles come from one bibliographic database; high-technology
  exports are a product-classification concept.
- Extreme thresholds and the median hinge knot are fixed descriptive rules, not estimated break
  points; quadratic turning points are sample-dependent.
- Twenty-eight models (12 cross-sectional pairs and 16 panel pairs) raise the chance of marginal
  p-values; marginal results are reported as such.
- Gap accounting is descriptive and conditions on observed covariate means; it is not causal
  mediation. The three-fold split uses separate small-group regressions and is imprecise.
- No value is imputed and no missing economy is replaced by a proxy.

## AI use disclosure

This study was carried out under the author's direction with the assistance of an AI agent
(formulation, implementation, execution, analysis, figures, tables, drafting and number
verification). The author reviewed the results and limitations and takes full responsibility for
the content.

English | [한국어](README.ko.md)

# 2026-12 — Ageing, dependency and the public purse: demographic transition speed, fiscal and health-spending associations, and observational cushion scenarios across 217 economies (Study 29, S29)

**Research question (one sentence)**: How fast are economies moving through the 65+ thresholds of 7%, 14% and 20%, where are the fiscal, health and labour data blind spots, how strongly is old-age dependency associated with health spending, growth, tax revenue, government revenue and debt across countries and within countries over time, and how large are the observational associations implied by three cushion levers (female labour force participation, fertility, life expectancy)?

- Author: TechforHuman (@NewtechforLife) · Independent Researcher
- Study folder: `studies/2026-12-global-aging-fiscal-sustainability/`
- Study type: **empirical** analysis of public primary data (World Bank WDI, IMF WEO DataMapper, Our World in Data mirror of UN World Population Prospects 2024)
- Status: **Round 1 independent adversarial verification (7.5/10, conditional hold: 4 major M1–M4 and 14 minor m1–m14; all fixed and the five undetected adversarial tampering classes closed, `audit_response.md` §1–5) → Round 2 independent re-audit: 8.5/10, publishable** (0 critical, 0 major; 14/14 earlier minor defects resolved; 5/5 previously undetected tampers now detected; 3 new minor n-m1–n-m3 closed in this closing revision, `audit_response.md` §7); a third-round re-audit of the closing revision, human peer review and the blocked pension/long-term-care sources (OECD SDMX HTTP 404, UN API HTTP 401) are not done

## What is inside

| Path | Role |
|---|---|
| `src/fetch_data.py` | downloads the 32 raw public files (World Bank API, IMF DataMapper, OWID CSV) and writes `data/manifest.json` (URL, HTTP status, bytes, SHA-256) |
| `src/build_data.py` | merges raw data into `data/processed/cross_section.csv`, `panel.csv`, `country_coverage.csv`, `un_wpp_country.csv`, `un_wpp_aggregates.csv`, `un_wpp_series.csv` and `data/data_inventory.json`; no imputation |
| `src/stats_utils.py` | OLS/WLS, HC1/HC3 robust covariance, VIF, cluster-robust covariance, two-way demeaning, restricted cubic splines |
| `src/analysis.py` | all analyses → `results/analysis_results.json` (deterministic, ~3 s) |
| `src/build_tables.py` | `paper/macros.tex`, 15 generated tables, `results/macro_claims.json` |
| `src/make_figures.py` | 6 figures in `figures/` and byte-identical copies in `paper/figures/` |
| `src/verify_bib.py` | live Crossref verification of all 21 references → `results/bib_verification.json` |
| `src/check_numbers.py` | number audit, claim resolution, PDF checks, data provenance, static pre-gates G1–G4, Korean summary decimal gate, causal-language lint, ZIP identity |
| `paper/main.tex`, `macros.tex`, `tables/`, `refs.bib`, `main.pdf` | the 20-page manuscript |
| `tests/` | pytest suite (independent recomputation of stored numbers, table cell checks, semantic pins) |
| `data/` | raw downloads, manifest, inventory, processed cross-section / panel / coverage / UN WPP tables |
| `manuscript_kr.md` | Korean summary (plain-language conclusion) |
| `AUDIT_CHECKLIST.md` | release checklist |
| `audit_response.md` | point-by-point response to the Round 1 independent verification and the Round 2 outcome with the n-m1–n-m3 closure (§7) (evidence, files, lines, verification; excluded from the ZIP) |
| `aging_fiscal_package.zip` | public package (byte-identical to the folder) |

## Data (public primary sources, zero cost)

- **World Bank WDI** (2000–2024, 217 economies): 8 demographic indicators (65+ share, 15–64 share, old-age and total dependency ratios, fertility, life expectancy, population, urbanisation) and 13 macro, health-spending, labour and tax indicators (GDP per capita PPP, GDP growth, current and government health expenditure % GDP, health spending per capita, out-of-pocket share, female/total/male labour force participation, employment ratio, unemployment, tax revenue, central government debt).
- **IMF WEO DataMapper**: general government gross debt (191 economies in 2023), revenue and expenditure (151 economies each), 2000–2023 only (WEO projections are not used).
- **Our World in Data mirror of UN WPP 2024**: population by age group with projections, median age and fertility for 1950–2100 (estimates to 2023, medium-variant projection from 2024); 215 ISO3 countries in the World Bank set.
- **Not collected (recorded in the inventory)**: UN Population Division Data Portal API (HTTP 401), OECD social-expenditure SDMX endpoint (HTTP 404), OWID charts of old-age dependency ratio and life expectancy at age 65 (HTTP 404). Public pension spending is therefore not analysed. Two numerically impossible World Bank records (Somalia tax revenue 54,485.7% of GDP; central government debt 1,152,868.4% of GDP) were set to missing and listed in the inventory.

## Key findings (all from the stored results; grades in brackets)

1. **Transition speed [A: measured, projections labelled]**: In 2023, 30 of 215 UN WPP countries had a 65+ share of at least 20% (6.51% of world population) and 118 were at or above 7% (52.41% of world population). Korea's 65+ share rose from 7.09% (2000) to 18.32% (2023), crossed 14% in 2018 and is projected to cross 20% in 2025; the 7%→14% transition took 18 years against a median of 42.0 years (IQR 27.2–54.0) among the 66 economies completed by 2023 — joint 5th fastest, 2nd fastest among the 49 economies of at least one million people. The 14%→20% leg is shorter: median 21.0 years among the 30 completed; Korea 7 years projected. By 2050, 94 countries are projected at or above 20%.
2. **Blind spots [A: measured coverage]**: health spending, IMF debt, IMF revenue and female labour force participation are all present for only 139 of 217 economies (64.06%); the 78 economies (35.94%) missing at least one hold 623.4 million people (7.75% of world population). Revenue is missing for Egypt (114.5m), Iraq (45.1m) and Afghanistan (41.5m); 31.04% of the population of low-income economies lives in an economy missing a headline series; all four are present for 45.95% of East Asia and Pacific economies.
3. **Cross-country associations (per 1 SD of old-age dependency, 10.67 points) [A: measured associations, observational]**: adjusted for log GDP per capita, urbanisation and log population: health spending +1.88 pp [1.43, 2.32] (n=186), government health spending +1.32 pp [0.96, 1.69], real GDP growth −1.63 pp [−3.05, −0.21] (n=199), tax revenue +3.46 pp [2.08, 4.85] (n=154), IMF government revenue +6.34 pp [3.42, 9.27] (n=149), gross debt +8.91 pp [−1.24, 19.06] (n=188; region FE 20.03, population-weighted 30.14). The bivariate public-share gradient (+11.98) shrinks to +1.64 after controls.
4. **Panel (2000–2023, 5,208 country-years, 217 economies) [A: measured associations]**: two-way fixed effects confirm debt (+17.70 pp [4.08, 31.32]) and a negative tax association (−2.21 pp [−4.02, −0.40]); health spending is near zero (+0.12 pp [−0.64, 0.88]) while country-only FE give +1.37 pp, because common year effects absorb the within-country gradient. Female participation +3.31 pp [0.43, 6.19].
5. **Cushion levers [A: measured associations; estimate: scenarios]**: standardised adjusted association with old-age dependency is largest for life expectancy (0.42 SD), next for fertility (−0.31) and smallest for female labour force participation (+0.08, p=0.049). Observational scenarios (not causal): moving the top quartile of life expectancy to the median is associated with −4.88 points [−6.70, −3.06] of old-age dependency; the lowest fertility quartile to the median with −1.79 [−2.67, −0.91]; the lowest female participation quartile to the median with +1.32 [0.004, 2.65].
6. **Nonlinearity [A: measured]**: health spending is close to linear (quartile slopes +0.16 to +0.18 pp per point); GDP growth turns negative only above a dependency knot of 11.4 (hinge above −0.20 [−0.36, −0.05]); government revenue rises above a knot of 11.6 (+0.78 [0.52, 1.04]).

## Validation status (as of 2026-12-24)

| Item | Status | Evidence |
|---|---|---|
| Data retrieval and manifest | **measured** | 32 raw files, SHA-256 verified (`src/check_numbers.py`), 4 blocked sources recorded |
| Analysis pipeline | **measured** (deterministic) | `python3 src/analysis.py` reproduces `results/analysis_results.json` byte for byte (SHA-256 `20b528b7ae1140320976d0d842c9b15111abec5a33615c83d14fea06c55e2610`) |
| Unit tests | **measured** | `python3 -m pytest -q tests` → see `tests/` (all passing) |
| Number audit | **measured** | `python3 src/check_numbers.py --json` → PASS (0 mismatches): 403 macros, 15 tables, 6 figures, 20-page PDF text, prose numbers, Korean summary decimal gate, causal-language lint, raw→processed re-derivation, projection-qualifier / macro-context / prose-literal pins, ZIP identity |
| Bibliography | **measured** | 21/21 entries matched against Crossref live (`results/bib_verification.json`, no checked-date field) |
| Static pre-audit gates G1–G4 | **measured** | 0 findings |
| Independent adversarial verification | **Round 1 and Round 2 done** | Round 1 (2026-12-24, separate independent agent, isolated copy): 7.5/10, conditional hold, 4 major + 14 minor defects, 5 undetected tampering classes; all fixed. Round 2 (2026-12-24, separate independent verification agent that took no part in the fixes): **8.5/10, publishable** (0 critical, 0 major, 14/14 minor defects resolved, 5/5 previously undetected tampers now detected, 3 new minor n-m1–n-m3 closed in the closing revision); new adversarial probes detected 0/5 (non-blocking); third-round re-audit of the closing revision not run |
| Causal effects | **not identified** by design | all estimates are associations; scenarios are observational |
| Public pension / long-term-care spending | **not run** (blocked, HTTP 404/401) | not used in any regression |

Evidence labels: [A] verified in a primary source or stored result; [estimate] model-based interpretation; [해석] interpretation; 미확인 unverified.

## Reproduce (from this folder)

```bash
python3 src/fetch_data.py --force        # re-download raw data (network, 0 cost)
python3 src/build_data.py                # rebuild processed tables + inventory
python3 src/analysis.py                  # results/analysis_results.json
python3 src/build_tables.py              # macros + 15 tables
python3 src/make_figures.py              # 6 figures (+ paper/figures copies)
cd paper && tectonic -X compile main.tex && cd ..
python3 src/verify_bib.py                # live bibliography check (network)
python3 src/build_package.py             # aging_fiscal_package.zip
python3 -m pytest -q tests               # unit + semantic-pin tests
python3 src/check_numbers.py --json      # PASS (0 mismatches)
```

## Known limitations

- Observational design: reverse causality and omitted variables (health-system design, tax structure, pension generosity, private saving, migration, the business cycle) cannot be excluded.
- Single reference year (2023) with latest-on-or-before values; tax revenue lags exceed two years for 26 economies (44 economies have any lag above zero; up to 16 years).
- Outcome definitions differ across sources (WHO GHED, national accounts, ILO modelled estimates, IMF general government data vs World Bank central government debt).
- Panel coefficients are per pooled SD; median within-country SD is about 1.0–1.10 points, so small within-country moves are imprecisely estimated.
- Multiple outcomes and sensitivity models were not corrected for multiple testing; borderline intervals are weak evidence.
- Pension and long-term-care spending could not be collected (HTTP 404/401) and are not modelled; UN WPP values after 2023 are medium-variant projections.
- A few micro-state and very-low-fertility observations shape the spline edges; those ranges are flagged in the text.

## AI use disclosure

This study was carried out under the author's direction with the assistance of an AI agent (data retrieval, implementation, analysis, figures, tables, drafting and number verification). The author reviewed the results and limitations and takes full responsibility for the content.

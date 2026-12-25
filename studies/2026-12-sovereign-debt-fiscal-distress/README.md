English | [한국어](README.ko.md)

# 2026-12 — Debt overhang or data blind spots? Public and external debt burdens, fiscal and social spending associations, and early-warning signals across 217 economies (Study 30, S30)

**Research question (one sentence)**: Where are the blind spots and reporting lags in public and external debt data, how strongly are debt levels, debt service and the interest burden associated with government health and education spending across countries (2023) and within countries (2000–2023), and how well do simple rules and logistic models predict debt surges, fiscal deterioration and external debt-service stress out of sample?

- Author: TechforHuman (@NewtechforLife) · Independent Researcher
- Study folder: `studies/2026-12-sovereign-debt-fiscal-distress/`
- Study type: **empirical** analysis of public primary data (World Bank WDI / International Debt Statistics API, IMF WEO DataMapper API)
- Status: **measured** — deterministic pipeline, number audit PASS (G1–G13), pytest PASS (69 tests). Round 1 independent adversarial verification (2026-12-25, 6.5/10 conditional hold) found 5 major (M1–M5) and 14 minor (m1–m14) defects, all fixed with the tamper-detection gates strengthened. Round 2 independent re-audit by a separate third-party agent (2026-12-25): **8.0/10, publishable** — 0 critical, 0 major, Round 1 findings 19/19 resolved. Remaining limits: R2-N4 non-blocking gate gaps (bypass probes P1–P5), no third-round re-audit or human peer review, 4 failed sources recorded and unused

## What is inside

| Path | Role |
|---|---|
| `src/fetch_data.py` | downloads the 40 raw public files (World Bank indicators, IMF DataMapper indicators, metadata) and writes `data/manifest.json` (URL, HTTP status, bytes, SHA-256; no timestamp) |
| `src/build_data.py` | merges raw data into `data/processed/cross_section.csv`, `panel.csv`, `coverage.csv` and `data/data_inventory.json`; no imputation |
| `src/stats_utils.py` | OLS/WLS, HC1/HC3 covariance, VIF, two-way demeaning, cluster-robust CR1 covariance, L2 logistic (Newton), AUROC, bootstrap CI, Youden threshold, Brier |
| `src/analysis.py` | all analyses → `results/analysis_results.json` (deterministic, fixed-seed bootstrap only) |
| `src/build_tables.py` | `paper/macros.tex` (usage-filtered), 10 generated tables, `results/macro_claims.json` |
| `src/make_figures.py` | 6 figures in `figures/` and byte-identical copies in `paper/figures/`; pixel-space CI alignment, axis-clipping and legend-outside checks |
| `src/verify_bib.py` | live verification of 16 references (13 Crossref DOIs, 3 live URL dataset endpoints) → `results/bib_verification.json` |
| `src/check_numbers.py` | gates G1–G13: manifest, macro binding, tables, prose numbers, Korean summary + causal lint, raw→processed re-derivation, PDF, ZIP, static gates, bibliography hash binding, figure regeneration bytes, README/inventory binding, analysis reproduction, table-row/sentence/direction/prose-literal pins |
| `src/build_package.py` | builds `sovereign_debt_package.zip` (byte identity, `testzip()` None) |
| `paper/main.tex`, `macros.tex`, `tables/`, `refs.bib`, `main.pdf` | the 18-page manuscript |
| `tests/` | pytest suite (stats, data/rederivation, analysis recomputation, tables, semantic pins and negative controls) |
| `data/` | raw downloads, manifest, inventory, processed cross-section / panel / coverage |
| `manuscript_kr.md` | Korean summary (plain-language conclusion) |
| `AUDIT_CHECKLIST.md` | release checklist |
| `sovereign_debt_package.zip` | public package (byte-identical to the folder) |

## Data (public primary sources, zero cost)

- **World Bank WDI / International Debt Statistics API** (2000–2024; analysis 2000–2023): 26 indicators — external debt, debt service, short-term debt, reserves, interest payments (% of revenue), government health and education spending, tax revenue, GDP per capita, growth, inflation, trade openness, population growth, urbanisation, 65+ share, population; country and income-group metadata; indicator definitions.
- **IMF WEO DataMapper API**: 11 series — general government gross debt, net lending/borrowing, revenue, expenditure, interest paid on public debt, primary balance, real GDP growth, inflation, GDP, population, real long-term bond yield.
- **Reference year 2023**, 217 economies, panel 2000–2023 (5,208 country-years), no imputation; 2024 raw values are retained but excluded (sparse in WDI and WEO estimate year).
- **Probed endpoints that failed (recorded, not used)**: IMF SDMX WEO dataflow (HTTP 204, no content); World Bank indicators `DT.INT.DECT.CD`, `DT.INT.DECT.EX.ZS`, `DT.DOD.DECT.EX.ZS` (HTTP 200, "indicator not found / archived" error body).
- **Quality rules**: impossible values only set to missing — negative non-negative ratios (0), shares bounded by 100 (0), tax revenue > 200% of GDP (7 Somali records 2017–2023); extreme but possible values kept with one exclusive flag (none 5154; short-term debt > 1000% of reserves 30; |growth| > 50% 11; inflation > 1000% 7; debt > 400% 5; education > 30% 1).

## Key findings (all from the stored results; grades in brackets)

1. **Blind spots [A: measured coverage]**: the headline four (external debt, IMF gross debt, IMF interest paid, government health spending) are all present for 91 of 217 economies (41.9%), covering 76.7% of the population of the 217 economies; the 126 incomplete economies hold 1,872 million people (23.3%). Coverage is income-polarised: only 3 of 86 high-income economies (3.5%) are complete because external debt is not reported for most of them, against 13 of 25 low-income economies (52.0%). Reporting lags are most widespread for interest relative to revenue (46 economies lag > 0 years, 27 lag > 2; maximum 16 years), while the longest lags are in debt service relative to exports (maximum 23 years), education (maximum 21 years) and interest relative to revenue (16 years).
2. **Cross-section 2023 [A: measured associations, observational]**: the interest burden relative to revenue is the most consistent correlate — per 1 SD: government health spending −0.430 pp [−0.654, −0.207] (N=145), education −0.492 [−0.760, −0.223] (N=142), combined −0.957 [−1.390, −0.523] (N=142). Gross debt level is near zero for health (−0.026 [−0.275, 0.222]); its negative education association is imprecise (−0.232 [−0.577, 0.114]) and, on the same per-SD scale, strengthens when the single extreme observation is excluded (−0.329 [−0.581, −0.078]; per unit −0.009 [−0.015, −0.002]). Debt service relative to exports is positive for health (+0.270 [0.033, 0.506], N=111).
3. **Two-way FE panel 2000–2023 (5,208 country-years, 217 economies) [A: measured associations]**: most coefficients are close to zero; interest relative to revenue on combined social spending −0.040 pp [−0.075, −0.005] (N=2015, 135 countries); lagged gross debt −0.005 [−0.010, −0.001] for education and −0.008 [−0.015, −0.001] for the combined ratio.
4. **Nonlinearity [A: measured]**: no robust threshold in the debt–spending relation (health–debt quadratic p=0.817; hinge at 35.2% slope above 0.0018 [−0.0044, 0.0080]); one exploratory hinge for health on debt service (knot 31.8% of exports, slope above 0.0445 [0.0155, 0.0735]).
5. **Early warning [A: measured predictive performance]**: out-of-sample (train ≤2012, test 2013–2020) debt surge is near-unpredictable (core AUROC 0.551 [0.516, 0.588]; extended 0.472 [0.424, 0.521]); fiscal deterioration reaches 0.703 [0.671, 0.737]; external debt-service stress reaches 0.876 [0.847, 0.906] with external features (pooled rolling OOS 0.887), and a simple rule (debt service > 20% of exports) achieves AUROC 0.879, sensitivity 0.644, specificity 0.893, false-alarm rate 0.107. The high-debt ≥90% benchmark is highly persistent (AUROC 0.940).
6. **Observational stress arithmetic (2023 medians, 149 economies) [estimate: scenarios]**: median debt 56.5% of GDP, r−g −5.68 pp (r > g for only 8.1%), five-year baseline 48.4%; +2 pp effective-rate shock +4.59 pp above baseline, −1 pp growth shock +2.28 pp, both +7.10 pp, +1 pp primary balance −4.53 pp. High-debt group (≥90%, N=25): baseline 100.0%, +9.55 / +4.76 / +14.79 pp.

## Validation status (as of 2026-12-25)

| Item | Status | Evidence |
|---|---|---|
| Data retrieval and manifest | **measured** | 40 raw files, 42.2 MB, SHA-256 verified (`check_numbers.py` G1), 4 probed failures recorded |
| Analysis pipeline | **measured** (deterministic) | `python3 src/analysis.py` reproduces `results/analysis_results.json`; SHA-256 `6e44e22eeab45bfbb0259b358835c20e99512d5daac51d3dc929680d89065a37` |
| Unit tests | **measured** | `python3 -m pytest -q tests` → see `tests/` (all passing; includes data 0-value, semantic-pin, negative-control and analysis-reproduction tests) |
| Number audit | **measured** | `python3 src/check_numbers.py --json` → PASS (0 findings): 1,121 macros bound, 10 tables, 6 figures, 18-page PDF, Korean decimal gate + record bindings, causal-language lint (EN prefix-scoped, KR clause-scoped), raw→processed re-derivation (2,821 cross-section cells, 3,500 panel cells, coverage status, derived variables, zero-value cells), plus tamper-hardening gates (row/sentence macro pins, direction pins, prose-literal context pins, figure regeneration bytes, README/inventory binding, analysis reproduction) |
| Bibliography | **measured** | 16/16 live (13 Crossref DOIs + 3 dataset URLs), no checked-date field; `inputs.main_tex_sha256` bound to current `paper/main.tex` |
| Tectonic PDF | **measured** | 18 pages, 10 pt dominant, zero engine warnings, minimum long-line font 7.97 pt (gate threshold 7.5 pt) |
| Independent adversarial verification | **Round 1 (2026-12-25, 6.5/10 conditional hold; M1–M5, m1–m14 fixed) → Round 2 re-audit by a separate third-party agent (2026-12-25): 8.0/10, publishable — 0 critical, 0 major, 19/19 resolved** | `independent_verification_report.md` (Round 1 text unchanged, Round 2 section appended); fixes recorded in `audit_response.md`; non-blocking residual limits: R2-N4 gate gaps (probes P1–P5), no third-round re-audit or human peer review, 4 failed sources recorded and unused |
| Causal effects | **not identified** by design | all estimates are associations; scenarios are accounting arithmetic |

Evidence labels: [A] verified in a primary source or stored result; [estimate] model-based interpretation; [해석] interpretation; 미확인 unverified.

## Reproduce (from this folder)

```bash
python3 src/fetch_data.py --force        # re-download raw data (network, 0 cost)
python3 src/build_data.py                # rebuild processed tables + inventory
python3 src/analysis.py                  # results/analysis_results.json
python3 src/build_tables.py              # macros + 10 tables + macro_claims.json
python3 src/make_figures.py              # 6 figures (+ paper/figures copies)
cd paper && tectonic -X compile main.tex && cd ..
python3 src/verify_bib.py                # live bibliography check (network)
python3 src/build_package.py             # sovereign_debt_package.zip
python3 -m pytest -q tests               # unit + semantic-pin tests
python3 src/check_numbers.py --json      # PASS (0 findings)
```

## Known limitations

- Observational associations only; no causal identification.
- External debt is reported for low- and middle-income borrowers only (most high-income economies have no external-debt series), so external-debt models describe borrowing economies.
- Some models have small samples (e.g. health–debt-service N=111) and the education–debt slope is sensitive in magnitude to one extreme observation (it strengthens when that observation is dropped).
- Early-warning windows overlap across three years (serially correlated), use a single data vintage, and the trained threshold did not transport for debt surges.
- Stress scenarios are accounting arithmetic holding behaviour fixed; contingent liabilities, currency composition and maturity structure are not modelled.

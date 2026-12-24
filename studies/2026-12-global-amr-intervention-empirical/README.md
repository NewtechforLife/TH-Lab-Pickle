English | [한국어](README.ko.md)

# 2026-12 — Where surveillance is blind and what moves resistance: a cross-country and panel analysis of WHO GLASS, water and sanitation, vaccination and antibiotic use (Study 28, S28)

**Research question (one sentence)**: Across countries, how strongly are water and sanitation coverage, childhood vaccination, health spending and antibiotic use associated with measured bloodstream antimicrobial resistance, where are the surveillance blind spots, and what resistance change would be implied by closing coverage gaps under an observational association scenario?

- Author: TechforHuman (@NewtechforLife) · Independent Researcher
- Study folder: `studies/2026-12-global-amr-intervention-empirical/`
- Study type: **empirical** analysis of public primary data (WHO GLASS, World Bank WDI, Our World in Data mirrors)
- Status: **Round 1 independent adversarial verification** (7.0/10, conditional hold: 4 major M1–M4 and 14 minor m1–m14 defects; all 18 fixed and the 3 undetected reconciled tampers A02, A03, A05 closed in `audit_response.md`) → **Round 2 independent re-audit: 8.6/10, publishable** (0 critical, 0 major; 18/18 earlier defects resolved; 5 new minor R2-N1–R2-N5, closed in this closing revision, `audit_response.md` §6); a third-round re-audit of the closing revision, human peer review and the blocked IHME mortality source (HTTP 403) are not done

## What is inside

| Path | Role |
|---|---|
| `src/fetch_data.py` | downloads the 26 raw public files (WHO GHO OData, World Bank API, OWID CSV) and writes `data/manifest.json` (URL, HTTP status, bytes, SHA-256) |
| `src/build_data.py` | merges raw data into `data/processed/cross_section.csv`, `panel.csv`, `country_coverage.csv` and `data/data_inventory.json`; no imputation |
| `src/stats_utils.py` | OLS/WLS, HC1/HC3 robust covariance, VIF, cluster-robust covariance, two-way demeaning, restricted cubic splines |
| `src/analysis.py` | all analyses → `results/analysis_results.json` (deterministic, ~2 s) |
| `src/build_tables.py` | `paper/macros.tex`, 12 generated tables, `results/macro_claims.json` |
| `src/make_figures.py` | 5 figures in `figures/` and byte-identical copies in `paper/figures/` |
| `src/verify_bib.py` | live Crossref / Europe PMC verification of all 20 references → `results/bib_verification.json` |
| `src/check_numbers.py` | number audit, claim resolution, PDF checks, data provenance, static pre-gates G1–G4, ZIP identity |
| `paper/main.tex`, `macros.tex`, `tables/`, `refs.bib`, `main.pdf` | the 18-page manuscript |
| `tests/` | pytest suite (independent recomputation of stored numbers, table cell checks, semantic pins) |
| `data/` | raw downloads, manifest, inventory, processed cross-section / panel / coverage tables |
| `manuscript_kr.md` | Korean summary (plain-language conclusion) |
| `AUDIT_CHECKLIST.md` | release checklist |
| `audit_response.md` | Audit response: Round 1 1:1 map of M1–M4, m1–m14, A02/A03/A05 to fixes and gates, and Round 2 outcome with the R2-N1–R2-N5 closure (§6) (excluded from the public package) |
| `independent_verification_report.md` | Round 1 and Round 2 independent adversarial verification report, reproduced unmodified (excluded from the public package) |
| `amr_empirical_package.zip` | public package (byte-identical to the folder) |

## Data (public primary sources, zero cost)

- **WHO Global Health Observatory** (GLASS): `AMR_INFECT_ECOLI` (617 country-years, 105 countries, 2016–2024), `AMR_INFECT_MRSA` (614, 107), `GLASSAMC_TC` (600, 98), `GLASSAMC_AWARE` (2,400 rows, 98 countries) — measured national surveillance reports and reported consumption.
- **World Bank Indicators API** (2000–2024, 217 economies): basic drinking water, basic sanitation, basic handwashing, DTP3 and measles immunisation, health expenditure per capita, GDP per capita PPP, urban share, population, plus region/income metadata — JMP / WUENIC / GHED / national estimates.
- **Our World in Data** grapher CSV: GLASS enrolment 2024 (197 economies) and national AMR surveillance system status (186 economies).
- **Not collected (recorded in the inventory)**: IHME GHDx GBD 2019 AMR burden country CSV (HTTP 403) and OWID charts of IHME/Oxford global AMR deaths (HTTP 403, non-redistributable). No country-level mortality estimate is used in any model; the published global model-based estimates are cited and labelled as models.

## Key findings (all from the stored results; grades in brackets)

1. **Surveillance gap [A: measured coverage]**: 110 of 217 economies (50.69%) report any GLASS AMR observation in 2016–2024, and **30.62%** of the world population (2.49 billion people, including China, the United States and Mexico) lives in an economy that does not. Only 11.90% of Latin American and Caribbean economies report; GLASS-AMC consumption reporting is concentrated in Europe and Central Asia (74.1% of economies). Enrolment in GLASS is broader (58.99% of economies) than actual reporting.
2. **Unadjusted gradients are steep; adjusted associations with WASH and vaccination are not** [A: measured associations, observational]: in the 102-country cross-section (analysis sample of 100 countries complete on the four controls; 73 with consumption data) and the 588 country-year panel, for *E. coli* 3GC resistance, one SD of the WASH composite is associated with **-12.70** pp in the bivariate model, but **+2.22** pp after adjustment for GDP per capita, health spending, urbanisation and population; DTP3 moves from -6.18 to +3.93 pp. The conditional coefficient is near zero (or positive) in every sensitivity model and has no low-coverage threshold in the adjusted spline. The marginal gradient is largely the income gradient.
3. **Antibiotic volume and composition keep their association** [A: measured associations]: one SD of total antibiotic consumption is associated with +4.42 pp and one SD of the AWaRe Access share with **-4.44** pp of *E. coli* 3GC resistance (adjusted); the panel with country and year fixed effects confirms the Access-share association for MRSA (-7.22 pp [−13.55, −0.90]).
4. **Observational scenarios (not causal)** [estimate]: raising the lowest quartile of AWaRe Access to the median is associated with -6.32 pp [−11.14, −1.50] of *E. coli* resistance; cutting the top quartile of consumption to the median with -6.25 pp [−10.88, −1.61]; the adjusted WASH scenario is near zero (+4.68 [−6.87, 16.23]) while the unadjusted scenario is -26.68 [−35.17, −18.19].
5. **Panel (2016–2024, 588 country-years, 102 countries)**: no predictor is distinguishable from zero for *E. coli*; for MRSA the Access-share association is negative (-7.22 pp) while the WASH coefficient is positive but fragile (within-country SD of drinking water is 0.16 pp).

## Validation status (as of 2026-12-24)

| Item | Status | Evidence |
|---|---|---|
| Data retrieval and manifest | **measured** | 26 raw files, SHA-256 verified (`src/check_numbers.py`) |
| Analysis pipeline | **measured** (deterministic) | `python3 src/analysis.py` reproduces `results/analysis_results.json` byte for byte (SHA-256 `e2b88a5c…94b1`) |
| Unit tests | **measured** | `python3 -m pytest -q tests` → 78 passed |
| Number audit | **measured** | `python3 src/check_numbers.py --json` → PASS (0 mismatches): 534 macros, 12 tables, 5 figures, PDF text, prose numbers, Korean summary decimal gate and record-level §4.2/§4.3/§4.5 bindings, causal-language lint, direction pins, ZIP identity |
| Bibliography | **measured** | 20/20 entries matched against Crossref / Europe PMC live (`results/bib_verification.json`, no checked-date field) |
| Static pre-audit gates G1–G4 | **measured** | 0 findings |
| Independent adversarial verification | **Round 1 and Round 2 done** | Round 1 by a separate independent agent on an isolated copy: 7.0/10, conditional hold, 4 major + 14 minor defects, 17/20 tamper detection; all 18 fixed. Round 2 by a separate independent verification agent that took no part in the fixes: **8.6/10, publishable** (0 critical, 0 major, 18/18 defects resolved, 5 new minor R2-N1–R2-N5 closed in the closing revision); tamper detection 8/12 reconciled; third-round re-audit of the closing revision not run |
| Mortality outcome (IHME/GRAM country estimates) | **not run** (source blocked, HTTP 403) | not used in any regression |
| Causal effects | **not identified** by design | all estimates are associations; scenarios are observational |

Evidence labels: [A] verified in a primary source or stored result; [estimate] model-based interpretation; [해석] interpretation; 미확인 unverified.

## Reproduce (from this folder)

```bash
python3 src/fetch_data.py --force        # re-download raw data (network, 0 cost)
python3 src/build_data.py                # rebuild processed tables + inventory
python3 src/analysis.py                  # results/analysis_results.json
python3 src/build_tables.py              # macros + 12 tables
python3 src/make_figures.py              # 5 figures (+ paper/figures copies)
cd paper && tectonic -X compile main.tex && cd ..
python3 src/verify_bib.py                # live bibliography check (network)
python3 src/build_package.py             # amr_empirical_package.zip
python3 -m pytest -q tests               # 78 tests
python3 src/check_numbers.py --json      # PASS (0 mismatches)
```

## Known limitations

- Observational design: reverse causality and omitted variables (hospital infection control, diagnostic capacity, private antibiotic sales, livestock use, within-country inequality) cannot be excluded.
- Outcomes are routine surveillance reports; testing and reporting intensity differ by country and correlate with income and region; the cross-section is a selected sample of reporting countries.
- GDP per capita and health spending are strongly collinear (r = 0.93; VIF 9.78 and 8.13); the control coefficients are not individually interpretable.
- The GLASS-AMC subsample is dominated by Europe and Central Asia (29 of 73 countries).
- Within-country variation in WASH coverage is tiny, so the panel cannot test WASH credibly.
- No country-level AMR mortality outcome is analysed (provider access blocked, HTTP 403).
- Scenarios assume the association would hold for a within-country change and that the linear/spline form is correct; they are not policy forecasts.
- Multiple testing across nine predictors and several outcomes was not corrected; borderline intervals are weak evidence.

## AI use disclosure

This study was carried out under the author's direction with the assistance of an AI agent (data retrieval, implementation, analysis, figures, tables, drafting and number verification). The author reviewed the results and limitations and takes full responsibility for the content.

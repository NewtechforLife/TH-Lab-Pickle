# AUDIT_CHECKLIST.md — release checklist for Study 28 (S28, empirical)

Tick every item or write the reason for the waiver. The only items left open are marked
`PENDING (independent agent)`; the author agent does not self-audit (AGENTS.md rule 5).

## Before starting
- [x] Read `knowledge/RESEARCH_INDEX.json`, `knowledge/LESSONS_LEARNED.md`, `knowledge/METHODS_AND_TOOLS.md`
- [x] Empirical study of real public primary data (not a simulation); evidence type of every variable labelled in `data/data_inventory.json`
- [x] Value & impact rationale in README / manuscript (who benefits: national AMR programmes, WHO GLASS expansion, antibiotic stewardship)

## Data
- [x] 26 raw files from WHO GHO, World Bank WDI and OWID downloaded by `src/fetch_data.py` (zero cost, no authentication)
- [x] `data/manifest.json` records URL, HTTP status, bytes and SHA-256 of every file; hashes re-checked by `src/check_numbers.py`
- [x] No imputation, interpolation or fabricated rows; missing stays missing; missingness table (Table 2) reported
- [x] Blocked sources (IHME GHDx HTTP 403; OWID global AMR-death charts HTTP 403) recorded in `data/data_inventory.json` and Table 1
- [x] Measured surveillance observations vs modelled/administrative country estimates vs cited global model estimates clearly separated
- [x] OWID mirror cross-check against the WHO GHO series recorded in the inventory

## Execution and statistics
- [x] Deterministic pipeline: `src/analysis.py` rerun produces byte-identical `results/analysis_results.json` (SHA-256 `e2b88a5c…94b1`)
- [x] OLS/WLS, HC1/HC3, VIF, cluster-robust covariance, two-way demeaning and restricted cubic splines implemented explicitly in `src/stats_utils.py` and unit-tested (`tests/test_stats.py`)
- [x] Main associations re-derived independently from the processed CSV in `tests/test_analysis.py` (HC1 sandwich by hand, VIF via inverse correlation, spline slope by hand formula, panel TWFE by dummy regression)
- [x] Sensitivity: region FE, without health spending, population weights, 2024 only, outliers removed, income strata, missing-indicator model
- [x] VIF reported; GDP–health spending collinearity (r = 0.93) disclosed
- [x] Nonlinearity: restricted cubic spline (3 knots) quartile slopes + median-knot hinge
- [x] Observational scenarios labelled as associations, not causal effects, with delta-method CIs and fixed-seed simulation intervals
- [x] Panel two-way FE with country-cluster-robust SE and within-country SD reported

## Numbers, tables, figures
- [x] `python3 src/check_numbers.py --json` → PASS (0 mismatches): 534 macros, 12 tables, 5 figures, PDF text, prose numbers, page count, font sizes, braces, Korean summary decimal gate and §4.2/§4.3/§4.5 record bindings, causal-language lint, direction pins, ZIP identity (78 tests passed)
- [x] Every macro in `paper/macros.tex` is used in `main.tex` and has a resolvable claim in `results/macro_claims.json`
- [x] Every generated table is included via `\input` and every included file exists; table rows re-checked cell by cell (`tests/test_tables.py`)
- [x] Every generated figure is included via `\includegraphics`; `figures/` and `paper/figures/` byte-identical
- [x] All 5 figures opened and inspected visually; legends placed outside axes (no overlap)
- [x] `tectonic -X compile main.tex` zero warnings (no Overfull/Underfull boxes, no undefined references, no BibTeX errors)
- [x] Braces balanced in main.tex, macros.tex and all tables; body font 10 pt dominant, no page dominated below 9 pt, no line below 7.9 pt (sub/superscripts excluded)

## Bibliography
- [x] 20 references verified live against Crossref (title, year, complete author list, DOI); 2 collaboration-author entries verified via Europe PMC collective author name (`src/verify_bib.py`, no checked-date field)
- [x] All entries cited; no cited key missing from refs.bib
- [x] Stored `results/bib_verification.json` bound to current refs.bib and main.tex by SHA-256

## Package and privacy
- [x] `amr_empirical_package.zip` built after the last edit; every entry byte-equal to the folder file; `zipfile.testzip() is None`
- [x] Static pre-audit gates G1–G4: 0 findings (vacuous tests; manuscript status vs `RESEARCH_INDEX.json`; figures vs `make_figures.py`/`paper/figures`; owner name, personal data, absolute path)
- [x] Author credit `TechforHuman (@NewtechforLife)` · `Independent Researcher`
- [x] No `__pycache__`, `.pytest_cache`, LaTeX logs or third-party full texts in the package

## Write-back (the loop)
- [x] `knowledge/RESEARCH_INDEX.json` gains S28 (`status: measured`, empirical study type)
- [x] `knowledge/LESSONS_LEARNED.md` gains only cross-study reusable lessons for empirical studies (L-201…)
- [x] `python3 platform/audit_repo.py --skip-tests` → AUDIT PASS (docs/ untouched)

## Independent verification (not performed by the author agent)
- [x] Round 1 (2026-12-24): separate independent agent on an isolated copy → 7.0/10, conditional hold; 4 major (M1–M4) and 14 minor (m1–m14) defects; tamper detection 17/20 (A02/A03/A05 undetected). Report: `independent_verification_report.md` (unmodified)
- [x] Round 1 response: all 18 defects fixed and A02/A03/A05 closed with new gates and tests; tables, figures, PDF and ZIP rebuilt; every gate re-run (`audit_response.md`)
- [x] Round 2 (2026-12-24): separate independent verification agent (no part in the fixes) on a fresh isolated copy → 8.6/10, **publishable**; 0 critical, 0 major; 18/18 Round 1 defects resolved; 5 new minor R2-N1–R2-N5; 78 tests, 534 macros, 20/20 live references, 18-page PDF, 83-entry ZIP byte-identical; reconciled-tamper detection 8/12. Report appended to `independent_verification_report.md` (unmodified)
- [x] Round 2 response (closing revision): R2-N1–R2-N5 closed (`audit_response.md` §6) — fig3 legend "rug at axis bottom" regenerated and PDF/ZIP rebuilt; Korean §4.4 sign-flip pin; §4.2/§4.3/§4.5 record-level bindings; expanded causal lint; Abstract/§4.3/Conclusion direction pins; 74 → 78 tests
- [ ] PENDING (independent agent): third-round re-audit of this closing revision (not run)

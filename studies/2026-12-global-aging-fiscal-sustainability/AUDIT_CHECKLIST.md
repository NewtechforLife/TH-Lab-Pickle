# AUDIT_CHECKLIST.md — release checklist for Study 29 (S29, empirical)

Tick every item or write the reason for the waiver. The only items left open are marked
`PENDING (independent agent)`; the author agent does not self-audit (AGENTS.md rule 5).

## Before starting
- [x] Read `knowledge/RESEARCH_INDEX.json`, `knowledge/LESSONS_LEARNED.md`, `knowledge/METHODS_AND_TOOLS.md`
- [x] Empirical study of real public primary data (not a simulation); evidence type of every variable labelled in `data/data_inventory.json`
- [x] Value & impact rationale in README / manuscript (who benefits: finance and health ministries, pension and labour planners, statistics offices in the fiscal-data blind spot, Korea's super-aged transition)

## Data
- [x] 32 raw files from World Bank WDI, IMF DataMapper and OWID/UN WPP downloaded by `src/fetch_data.py` (zero cost, no authentication)
- [x] `data/manifest.json` records URL, HTTP status, bytes and SHA-256 of every file; hashes re-checked by `src/check_numbers.py`
- [x] No imputation, interpolation or fabricated rows; missing stays missing; missingness table (Table 2) reported
- [x] Blocked sources (UN Population Division Data Portal API HTTP 401; OECD social-expenditure SDMX HTTP 404; two OWID charts HTTP 404) recorded in `data/data_inventory.json` and Table 1
- [x] Two numerically impossible World Bank cross-section records (Somalia tax revenue 54,485.7% of GDP, 2023; central debt 1,152,868.4% of GDP, 2022 source value carried into the 2023 cross-section) set to missing; the inventory lists 12 unique source records (cross-section 2, panel 12) with source year and scope
- [x] Reference year 2023 chosen because the 2024 health-spending vintage covered only 22 economies; UN WPP mirror cross-checked against World Bank 65+ share (mean absolute difference 0.0139 pp, 215 countries)

## Execution and statistics
- [x] Deterministic pipeline: `src/analysis.py` rerun produces byte-identical `results/analysis_results.json` (SHA-256 `20b528b7…2610`)
- [x] OLS/WLS, HC1/HC3, VIF, cluster-robust covariance, two-way demeaning and restricted cubic splines implemented explicitly in `src/stats_utils.py` and unit-tested (`tests/test_stats.py`)
- [x] Main associations re-derived independently from the processed CSV in `tests/test_analysis.py` (HC1 sandwich by hand, VIF via inverse correlation, spline slope by hand formula, hinge slopes by hand, panel TWFE by dummy regression)
- [x] Sensitivity: region FE, population weights, outliers removed, income strata, 65+ share alternative; missing-indicator models for the three levers
- [x] VIF reported (old-age dependency 1.95; log GDP 2.91; correlation 0.587)
- [x] Nonlinearity: restricted cubic spline (3 knots) quartile slopes + median-knot hinge with above-knot slope as total (b1 + b2) and its delta-method CI
- [x] Observational scenarios labelled as associations, not causal effects, with delta-method CIs and fixed-seed simulation intervals
- [x] Panel two-way FE with country-cluster-robust SE and within-country SD reported

## Numbers, tables, figures
- [x] `python3 src/check_numbers.py --json` → PASS (0 mismatches): 403 macros, 15 tables, 6 figures, 20-page PDF text, prose numbers, page count, font sizes, braces, Korean summary decimal gate and record-level bindings, causal-language lint, CI-partition pins, raw→processed re-derivation, projection-qualifier / macro-context / prose-literal pins, ZIP identity
- [x] Every macro in `paper/macros.tex` is used in `main.tex` and has a resolvable claim in `results/macro_claims.json`
- [x] Every generated table is included via `\input` and every included file exists; table rows re-checked cell by cell (`tests/test_tables.py`)
- [x] Every generated figure is included via `\includegraphics`; `figures/` and `paper/figures/` byte-identical
- [x] All 6 figures opened and inspected visually; legends placed outside axes (no overlap); axes include every observed point (no clipping; test with band-only negative control)
- [x] `tectonic -X compile main.tex` zero warnings (no Overfull/Underfull boxes, no undefined references, no BibTeX errors)
- [x] Braces balanced in main.tex, macros.tex and all tables; body font 10 pt dominant, no page dominated below 9 pt, no line below 7.9 pt (sub/superscripts excluded)

## Bibliography
- [x] 21 references verified live against Crossref (title, year, complete author list, DOI) (`src/verify_bib.py`, no checked-date field)
- [x] All entries cited; no cited key missing from refs.bib
- [x] Stored `results/bib_verification.json` bound to current refs.bib and main.tex by SHA-256

## Package and privacy
- [x] `aging_fiscal_package.zip` built after the last edit; every entry byte-equal to the folder file; `zipfile.testzip() is None`
- [x] Static pre-audit gates G1–G4: 0 findings (vacuous tests; manuscript status vs `RESEARCH_INDEX.json`; figures vs `make_figures.py`/`paper/figures`; owner name, personal data, absolute path)
- [x] Author credit `TechforHuman (@NewtechforLife)` · `Independent Researcher`
- [x] No `__pycache__`, `.pytest_cache`, LaTeX logs or third-party full texts in the package
- [x] `docs/` untouched; no commit or push performed

## Write-back (the loop)
- [x] `knowledge/RESEARCH_INDEX.json` gains S29 (`status: measured`, empirical study type)
- [x] `knowledge/LESSONS_LEARNED.md` gains cross-study reusable lessons only: L-214 (hinge above-knot slope is b1 + b2), L-215 (choose the cross-section reference year from the populated vintage), L-216–L-221 (Round 1: figure units, raw→processed re-derivation, macro-context pins, threshold counts, projection qualifiers, causal-lint scope) and L-222 (Round 2: English causal-lint negation is scoped to the clause prefix before the verb phrase)
- [x] `python3 platform/audit_repo.py --skip-tests` → AUDIT PASS (privacy/path scan 0 hits; docs untouched)

## Independent verification (not performed by the author agent)
- [x] Round 1 independent adversarial verification received (2026-12-24; 7.5/10, conditional hold; `independent_verification_report.md`, unchanged)
- [x] Author response to Round 1 written item by item in `audit_response.md` (M1–M4, m1–m14, five undetected tampering classes, re-build and gates)
- [x] Round 2 independent re-audit (2026-12-24; separate independent verification agent that took no part in the fixes, isolated copy) → **8.5/10, publishable**; 0 critical, 0 major; Round 1 m1–m14 all 14 resolved; 5/5 previously undetected tampers now detected (19/19); 3 new minor n-m1–n-m3; new probes detected 0/5; 81 tests, 403 macros, 21/21 live references, 20-page PDF, 96-entry ZIP byte-identical. Report appended to `independent_verification_report.md` (unchanged, SHA-256 e5f004bb…07a)
- [x] Round 2 response (closing revision): n-m1–n-m3 closed (`audit_response.md` §7) — Korean "총 4개국" wording; main.tex sentence rephrased without the causal verb and English causal-lint negation scoped to the clause prefix before the verb phrase (regression test); Table 1 rows relabelled "Outcome availability … (adjusted model N=…)" with note and caption; 80 → 81 tests; tables/PDF/bibliography record/ZIP rebuilt
- [ ] PENDING (independent agent): third-round re-audit of this closing revision (not run)
- [ ] PENDING (human): human peer review (not run)

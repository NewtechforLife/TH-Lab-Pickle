# Study 30 (S30) — release checklist

Study folder: `studies/2026-12-sovereign-debt-fiscal-distress/`
Status at release: **measured** — Round 1 independent adversarial verification (2026-12-25, 6.5/10 conditional hold); M1–M5 and m1–m14 fixed, tamper-detection gates strengthened, all gates re-run; Round 2 independent re-audit by a separate third-party agent (2026-12-25): **8.0/10, publishable** — 0 critical, 0 major, Round 1 findings 19/19 resolved; residual non-blocking limits: R2-N4 gate gaps (probes P1–P5), no third-round re-audit or human peer review, 4 failed sources recorded and unused

## Boundary

- [x] Work confined to `studies/2026-12-sovereign-debt-fiscal-distress/` (plus the `S30` entry in `knowledge/RESEARCH_INDEX.json` and reusable lessons in `knowledge/LESSONS_LEARNED.md`)
- [x] No change to `TH-Lab/docs/`
- [x] No `git commit` / `git push`
- [x] `independent_verification_report.md` kept byte-identical (SHA-256 `60074d56a1d16e47ec5d74c376e3017b4fadbfd01411610d029c67a988492c70`)
- [x] Fixes recorded in `audit_response.md` (excluded from the public package ZIP)
- [x] Zero-cost, public primary data, CPU only; no personal data or absolute paths

## Data

- [x] `data/manifest.json`: 40 raw files, URL, HTTP status, bytes, SHA-256; no timestamp
- [x] 4 probed failures recorded verbatim (IMF SDMX HTTP 204; 3 World Bank indicators not found) — not used, not imputed
- [x] `data/processed/`: panel 5,208 rows (217 economies × 2000–2023), cross-section 217, coverage 217
- [x] Quality rules explicit: negative non-negative ratios (0), bounded shares > 100 (0), tax > 200% of GDP (7 Somali records)
- [x] World Bank legitimate zero values kept (`build_data.py`: `r.get("value") is None`; 299 zero records restored — short-term share 105, short-term USD 91, short-term/reserves 63, education share 22, trade 12, growth 5, education/GDP 1)
- [x] Extreme flags mutually exclusive and exhaustive (none 5,154 + 54 flagged = 5,208)
- [x] Coverage status categories mutually exclusive and exhaustive for 8 series (sum 217 each)
- [x] Reference year 2023 chosen from per-year coverage; 2024 excluded from analysis (raw retained)

## Analysis (`src/analysis.py` → `results/analysis_results.json`)

- [x] Coverage / reporting-lag audit (counts, population shares, income-group and region breakdowns including North America, missing patterns, top-10 largest missing economies)
- [x] Cross-section: bivariate + adjusted (HC1), per 1 SD of predictor, VIF, outcome availability vs model N reported separately, extreme-excluded sensitivity (per-unit and per-SD)
- [x] Two-way FE panel (country + year FE, country-clustered CR1), lagged-1y and country-FE-only sensitivity, extreme-excluded sensitivity
- [x] Nonlinear: quadratic turning point, grid-searched single-knot hinge (slope below, change, above with delta CI), quartile slopes
- [x] Early warning: 4 event definitions, 5 simple rules (full and test period), L2 logistic core/extended, primary time split (train ≤2012, test 2013–2020), 3 rolling-origin folds, bootstrap AUROC CI, non-overlap sensitivity, penalty sensitivity
- [x] Observational stress arithmetic: 149 economies, group medians, +2pp rate / −1pp growth / both / +1pp primary balance, extra interest, stabilising primary balance
- [x] Deterministic rerun: `results/analysis_results.json` SHA-256 `6e44e22eeab45bfbb0259b358835c20e99512d5daac51d3dc929680d89065a37` (184,401 B), rerun byte-identical (G12 re-runs `analysis.py` inside the gate)
- [x] No causal claims anywhere; associations and predictive performance only

## Files and gates

- [x] `paper/macros.tex` (1,121 macros) + `results/macro_claims.json`: every macro bound to a results path; every macro used; every used macro defined; extended-model coefficients bound to `extended.primary_split.beta_std.*` only
- [x] `paper/tables/` 10 tables, each referenced, caption/qualifier phrases present, all numeric cells macros, row-family pins (G13)
- [x] `paper/main.tex` 18-page PDF via Tectonic, zero engine warnings, 10 pt dominant, minimum long-line font 7.97 pt (gate threshold 7.5 pt)
- [x] `manuscript_kr.md`: every decimal in results pool, 11 record-level bindings, 221 decimals, causal lint 0
- [x] `src/verify_bib.py`: 16/16 live (13 Crossref DOIs, 3 dataset URLs), no checked-date field; `inputs.main_tex_sha256` / `refs_bib_sha256` match current files (G9)
- [x] `tests/`: pytest all passing (stats, data re-derivation + zero-value/tamper controls, analysis recomputation, tables + same-pool swap control, semantic pins incl. causal lint synonym controls, figure pixel/clipping, ZIP, tamper-hardening negative controls)
- [x] `src/check_numbers.py --json`: verdict PASS, 0 findings (G1–G13)
- [x] `figures/` 6 PNGs byte-identical to `paper/figures/`, byte-identical to `make_figures.py` regeneration (G10); legends outside axes; error-bar pixel alignment verified at draw time
- [x] `sovereign_debt_package.zip`: `testzip()` None, sorted, byte-identical to folder (94 entries)
- [x] `python3 platform/audit_repo.py --skip-tests`: PASS (0 privacy hits)

## Round 1 audit fixes (2026-12-25)

- [x] M1 `build_data.py` falsy check fixed; full pipeline rebuilt (cross-section, coverage, panel, early warning, tables, figures, PDF, ZIP)
- [x] M2 extended-model coefficient paragraph rewritten with `extended.primary_split.beta_std` macros only
- [x] M3 education–debt extreme-excluded comparison restored to one unit (per SD −0.232 → −0.329; per unit −0.005 → −0.009), abstract/§4/READMEs/Korean summary synced
- [x] M4 largest incomplete economies corrected to USA, Japan, Egypt, Germany (stored rank pinned)
- [x] M5 reporting-lag wording separates breadth (interest relative to revenue, 46/27 economies) from longest lag (debt service 23 years, education 21, interest 16)
- [x] m1–m14 fixed (see `audit_response.md`)
- [x] Coherent-tamper hardening: causal verb synonyms, table row pins, sentence macro pins, direction pins, prose-literal context pins, figure regeneration bytes, README/inventory binding, analysis reproduction gate, bib hash binding — each with a negative control test

## Round 2 re-audit (2026-12-25)

- [x] Round 2 independent re-audit by a separate third-party agent (isolated copy, no part in the fixes): **8.0/10, publishable** (Round 1 6.5 → +1.5); 0 critical, 0 major; Round 1 M1–M5 5/5 and m1–m14 14/14 resolved; 9/9 previously undetected tampers now detected; new bypass probes 5/5 undetected (non-blocking, R2-N4); report appended to `independent_verification_report.md` (Round 1 text unchanged, SHA-256 `60074d56…92c70`)
- [x] R2-N1: README.md / README.ko.md gate range corrected to G1–G13
- [x] R2-N2: unrelated leftover sentence removed from the open gaps (`Exposure in the assumed linkage …`)
- [x] R2-N3: Korean summary editorial note rewritten as a plain public summary sentence; table row 30 typo `2 |2` → `2 | 2`
- [x] R2-N4 (non-blocking residual limit, no code change in this release): gate gaps that let 5 bypass probes through — README unbound numbers, un-pinned sentence macro swap, causal-lint synonym outside the list, direction prose outside the pinned pattern, Korean integers. Recorded as a residual limit, not a defect in current values
- [x] `sovereign_debt_package.zip` rebuilt after these edits (94 entries, sorted, `testzip()` None, 94/94 byte-identical to the folder)
- [x] Gates re-run after the closing edits: pytest 69 passed, `check_numbers.py --json` PASS (0 findings, G1–G13), `verify_bib.py` live 16/16 with stored record hash bound to current `main.tex`, `audit_repo.py --skip-tests` AUDIT PASS (0 privacy hits)

## Open gaps (after Round 2 re-audit)

- External-debt series cover borrowing economies only (by reporting design), so external-debt models are not global.
- Overlapping three-year event windows induce serial correlation not removed by point-in-time validation.
- The training-period threshold did not transport for debt surges (specificity 0.224, FAR 0.776 on the test period); reported as measured.
- Non-blocking gate gaps (R2-N4, bypass probes P1–P5): some README numbers, un-pinned sentences, causal-lint synonyms, direction wording outside the pinned pattern and Korean integers are not bound by the gates.
- A third-round re-audit of this closing revision and human peer review have not been performed.
- 4 probed sources failed (IMF SDMX WEO HTTP 204; 3 World Bank indicators not found) — recorded, not used in any model.

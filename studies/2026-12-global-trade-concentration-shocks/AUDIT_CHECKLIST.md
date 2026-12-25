# AUDIT_CHECKLIST.md — Study 32 (S32)

Study: `TH-Lab/studies/2026-12-global-trade-concentration-shocks/`
Status: local-complete, `measured`, not published.
Third-party independent adversarial verification (TH-Lab rule 5, separate independent agents,
isolated copies) was completed on 2026-12-25: Round 1 scored 8.0/10, conditional hold
(M1 and m1-m3 fixed; m4 locally reinforced), and Round 2 on the corrected revision scored
**8.5/10, publishable** (0 critical, 0 major, 0 unresolved prior findings; 2 new minor wording
findings R2-m1–R2-m2 closed in this revision; non-blocking residual gate gaps C4b, C5b, C20b,
R2-P1..P5 remain; no third-round re-audit, no human peer review). This file
is the author's checklist, not an independent-verification report.

## 1. Measured / not run / estimate separation

| Item | Status | Evidence |
|---|---|---|
| Raw public files fixed by SHA-256 | **measured** | `data/manifest.json`: 26 files, 42.1 MB; G2 re-hashes all 26 |
| WDI raw cells (20 series, 1995–2024) and bounds | **measured** | `panel.csv` 5,208 rows; G7 re-derives all WDI, log, FX and composite cells from raw |
| 2022 cross-section, re-derived independently | **measured** | `cross_section.csv` 217 rows; G7 re-derives from raw and matches `panel.csv` |
| Export HHI from UN Comtrade HS2 exports | **measured** | `hhi.csv` 503 rows (2008: 167, 2019: 170, 2022: 166); G7 recomputes HHI, top share, active chapters |
| Coverage-lag rows | **measured** | `coverage_lag.csv` 4,557 rows (217 × 21 series); G7 re-derives latest year and status |
| Trade current 80.2% (174/217), lag 0; 94.4% population-weighted | **measured** | `coverage.series_lag[]`; Table 2 |
| Food current 67.3% (146/217); fuel current also 146/217 | **measured** | `series_lag[]`; Table 2 |
| HHI 2022 76.5% (166/217), 91.3% population-weighted | **measured** | `coverage.hhi_coverage`; Table 3 and Figure 1 |
| Core complete 56.7% (123/217) | **measured** | `coverage.blind_spot_summary`; Table 3 |
| Low-income core complete 24.0% (6/25); high-income 61.6% | **measured** | `core_complete_by_income`; Table 3 |
| Cross-sectional associations (38 models) | **measured (observational)** | `cross_section.models[]`; HC1; six specifications |
| Panel two-way FE (8 annual + 2 HHI models) | **measured (observational)** | `panel_fe.models[]`, `hhi_panel.models[]`; country-clustered CR1 |
| Quadratic and hinge nonlinearities (12 pairs) | **measured (descriptive)** | `nonlinear.pairs[]`; turning points sample-specific |
| Food versus fuel horse race (8 models) | **measured (same-sample)** | `food_vs_fuel.models[]`; difference identity tested |
| Oaxaca–Blinder gap accounting | **measured (descriptive)** | `decomposition.*`; identities tested; not causal |
| Policy counterfactual | **not run** | no counterfactual is estimated |
| Third-party independent verification | **Round 2 done (8.5/10, publishable)**; M1 and m1-m3 fixed; m4 locally reinforced with residual non-blocking gaps remaining (C4b, C5b, C20b, R2-P1..P5); R2-m1, R2-m2 closed | TH-Lab rule 5; `independent_verification_report.md` (2026-12-25, Round 1 and Round 2) and `audit_response.md`; no third-round re-audit, no human peer review |
| Journal peer review / DOI | **not done** | not published |

## 2. Gate results

| Gate | What it checks | Result |
|---|---|---|
| G1 static pre-gate | vacuous tests, manuscript ↔ RESEARCH_INDEX binding, 6 figures byte-identical, privacy patterns, falsy-zero AST (G5), English causal lint (G6), Korean decimal pool (G7) | PASS |
| G2 manifest | 26 raw files, sizes, SHA-256, 1 probed failure (WITS 403), 2 probed-not-used endpoints, no timestamps | PASS |
| G3 macro binding | every used macro ↔ claim ↔ result path; all used; none undefined; a bound p macro (value <0.001) is never printed after '=' (no '=<' typesetting) | PASS |
| G4 tables | 14 table files, all referenced; no literal decimal outside macros; required caveat phrases; macros in one table row belong to the family its label names (172 rows checked) | PASS |
| G5 prose | English causal lint 0; prose decimals in results pool; required direction/caveat phrases | PASS |
| G6 Korean | decimal pool 0 outside; Korean causal lint 0; required record phrases | PASS |
| G7 raw → processed | WDI panel cells (5,208 × 20), derived fields, cross-section (217), HHI (503), coverage lags (4,557), economy coverage flags (217) including has_core_complete_2022 re-derived from raw | PASS |
| G8 compiled PDF | 16 pages, 10 pt dominant, minimum long line ≥ 7.5 pt, table-dominated pages ≤ 6, no unresolved refs, all claim values found, bound p printed as 'p < 0.001' (10/10 uses, no '=<'), 0 TeX warnings | PASS |
| G9 package ZIP | testzip None, sorted entries, byte identity with folder, no forbidden files | PASS |
| G10 consistency | coverage partition sums, computed rankings, macro family routing, figure references, analysis rerun byte-identical, figure regeneration byte-identical, bib verification bound by SHA-256 | PASS |
| G11 docs binding | required headline tokens in README.md, README.ko.md, manuscript_kr.md and this checklist; every token occurrence covered by a pinned claim phrase; every decimal token of the four summary documents in the results pool; results-derived record sequences (estimate, CI, p, N in stored order; 43 records) bound in README.md, README.ko.md, manuscript_kr.md and the RESEARCH_INDEX S32 entry; stated macro counts equal the 1,278 macro total; direction words (positively/negatively, 양의/음의) bound to stored signs in main.tex and manuscript_kr.md | PASS |

## 3. Reproducibility notes

- Deterministic pipeline: `src/build_data.py` → `src/analysis.py` → `src/build_tables.py` →
  `src/make_figures.py` → `src/verify_bib.py` → `src/build_package.py` → `pytest -q tests` →
  `src/check_numbers.py --json`. No RNG seed is used.
- Tectonic: `cd paper && tectonic --keep-logs main.tex` — PASS (16 pages, 0 TeX warnings). The
  container Fontconfig notice is not a document warning.
- `SOURCE_DATE_EPOCH=1798156800` (2026-12-25 00:00:00 UTC) reproduces `paper/main.pdf` bytes;
  re-run `python3 src/build_package.py` afterwards so G9 (ZIP byte identity) passes.
- `results/bib_verification.json` is bound to current `paper/refs.bib` and `paper/main.tex` by
  SHA-256; `src/verify_bib.py` live-verifies 25 entries (20 DOI via Crossref, 5 URL).
- G7 re-derives `cross_section.csv` directly from raw (not only from `panel.csv`) and compares it
  with the 2022 slice of `panel.csv`.

## 4. Known limitations carried to the report

- All estimates are observational associations, not causal effects.
- Comtrade HHI covers 2008, 2019 and 2022 only, at HS2 chapter level; the 2022 vintage has a
  two-year reporting lag.
- Food and fuel import shares are merchandise-import shares, not total-supply shares.
- Government expense is sparse; the fiscal extension has a smaller sample.
- Low-income economies have the smallest samples and lowest coverage.
- Fixed extreme-value thresholds and 75th-percentile typology cut-offs are descriptive rules.
- Thirty-eight cross-sectional models imply multiple-testing risk; marginal p-values are flagged.
- Gap accounting is descriptive, conditional on observed covariate means, and not causal mediation.
- Round 2 independent verification is complete (8.5/10, publishable, 2 new minor wording findings closed); no third-round re-audit and no human peer review have been performed. Failed or unused sources are recorded (3) and supply no value.

## 5. Independent verification closure (2026-12-25)

- Round 1 (separate agent, isolated copy): **8.0/10, conditional hold** — 1 major (M1) and 4 minor (m1–m4); M1 and m1–m3 fixed, locally closable m4 gate gaps reinforced (`audit_response.md`).
- Round 2 (separate agent, isolated copy): **8.5/10, publishable** — 0 critical, 0 major, 0 unresolved prior findings, 2 new minor wording findings.
  - R2-m1: status wording "M1, m1-m4 fixed" corrected to "M1 and m1-m3 fixed; m4 locally reinforced with residual non-blocking gaps remaining (C4b, C5b, C20b, R2-P1..P5)" in `README.md`, `README.ko.md` and this checklist.
  - R2-m2: `audit_response.md` hash table row label corrected to `tests/test_semantic_pins.py` 5 → 11 tests (whole suite 36 → 42).
- Residual non-blocking gate gaps (m4 extension): C4b, C5b, C20b and bypass probes R2-P1–P5, plus a fully consistent data rewrite (D1) detectable only against live primary sources.
- Not performed: third-round re-audit of this closing revision, human peer review, journal submission.
- Failed or unused sources recorded and unused: World Bank WITS API (HTTP 403), IMF WEO DataMapper (HTTP 403 then 200, not used), legacy WDI `TX.CONC.IND.XQ` (HTTP 200, no real-economy observation).

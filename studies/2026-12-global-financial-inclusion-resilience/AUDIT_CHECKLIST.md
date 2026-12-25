# AUDIT_CHECKLIST.md — Study 31 (S31)

Study: `TH-Lab/studies/2026-12-global-financial-inclusion-resilience/`
Status: local-complete, `measured`, not published.
First-round independent adversarial verification (TH-Lab rule 5) was completed on 2026-12-25 by a
separate independent agent and its report is `independent_verification_report.md` (8.5/10,
publishable; 0 critical, 0 major, 10 minor m1–m10 closed). A second-round re-audit, human peer
review and the remaining sealed-tamper gate reinforcement (15 kinds) have not been performed.
This file is the author's checklist, not an independent-verification report.

## 1. Measured / not run / estimate separation

| Item | Status | Evidence |
|---|---|---|
| Raw public files fixed by SHA-256 | **measured** | `data/manifest.json`: 21 files, 33.4 MB; G2 re-hashes all 21 |
| Findex 2025 real economies 162; 2024 cross-section 141; detailed module 98; mobile money 81 | **measured** | `data/processed/panel.csv`, `cross_section.csv`; G7 re-derives all Findex cells from raw CSV |
| Q1 sentinel-zero removal 43; legitimate zero cells kept 4 (mobile-money AFG 2021, PER 2014, TJK 2014; plus AFG 2021 `digital_merchant_payment`) | **measured** | `tests/test_data.py`; G7; `data_inventory.json` |
| Account ownership 78.0% pop-weighted, 1269.0m unbanked adults | **measured** | `results/analysis_results.json` `coverage.account_ownership`; cross-checked against Little Data Book 2025 published 78.7% (coverage caveat) |
| Reporting lags (Findex and WDI) | **measured** | `coverage_lag.csv` 2,754 rows; G7 re-derives latest year/status for every economy-series |
| Cross-sectional associations (24 models) | **measured (observational)** | `cross_section.models[]`; HC1; adjusted and sensitivity specs; `tests/test_analysis.py` recomputes one model |
| Panel two-way FE associations (28 models) | **measured (observational)** | `panel_fe.models[]`; country-clustered CR1; balanced-panel sensitivity; `tests/test_analysis.py` recomputes one model with dummies |
| Quadratic and hinge nonlinearities (10 pairs) | **measured (descriptive)** | `nonlinear.pairs[]`; turning point = mean − b1/(2b2), slope above = below + change; turning points are sample-specific |
| Mobile-money vs bank horse race (76 economies) | **measured (same-economy comparison)** | `mobile_vs_bank.models[]`; difference identity tested |
| Oaxaca and gender-gap accounting | **measured (descriptive)** | `decomposition.*`; explained + unexplained = gap identity tested; not causal |
| 1269.0m unbanked and regional shares | **measured** | `coverage.account_ownership.by_region`; population weights from Findex `pop_adult` |
| "What would happen if..." policy counterfactuals | **estimate only** | no counterfactual is estimated in this study; all decompositions are described as descriptive |
| Third-party independent verification | **done (Round 1)** | 2026-12-25 separate agent, isolated copy: 8.5/10 publishable; 0 critical, 0 major; 10 minor m1–m10 closed; `independent_verification_report.md`; no second-round re-audit |
| Publication / journal peer review | **not done** | `status: measured`; no submission |

## 2. Gate results

| Gate | What it checks | Result |
|---|---|---|
| G1 static pre-gate | vacuous tests, manuscript ↔ RESEARCH_INDEX binding, 6 figures byte-identical, privacy patterns, falsy-zero AST (G5), English causal lint (G6), Korean decimal pool (G7) | PASS |
| G2 manifest | 21 raw files, sizes, SHA-256, 3 failed probes recorded, no timestamps | PASS |
| G3 macro binding | 1,180 macros ↔ 1,180 claims; every path re-resolves; all used; none undefined | PASS |
| G4 tables | 14 table files, all referenced; no literal decimal outside macros; required caveat phrases | PASS |
| G5 prose | English causal lint 0; prose decimals in results pool; required direction/caveat phrases | PASS |
| G6 Korean | decimal pool 0 outside; Korean causal lint 0; required record phrases | PASS |
| G7 raw→processed | Findex panel cells (712 × 21 fields), WDI merge cells (712 × 15), coverage-lag rows (162 × 17), 2024 group cells (1,685 × 5) re-derived independently | PASS |
| G8 PDF | 21 pages; 10 pt dominant; min long-line ≥ 7.5 pt; table-dominated pages ≤ 6; no `??`/undefined; all claim values found in PDF text; TeX log zero warnings | PASS |
| G9 ZIP | `testzip()` clean; sorted entries; every entry byte-identical to folder; no forbidden files | PASS |
| G10 consistency/reproduction | coverage partitions, macro family routing, figure references, analysis rerun byte-identical, figure regeneration byte-identical, bib verification bound to current `refs.bib` + `main.tex` | PASS |
| G11 docs binding | required headline tokens in README.md and manuscript_kr.md, each pinned in its claim context with every occurrence covered (m9 hardening: a one-of-many edit fails) | PASS |
| pytest | `python3 -m pytest -q tests` | PASS (41 passed) |
| verify_bib live | 17 Crossref DOIs + 6 World Bank/API URLs; exact key set cited | PASS (23/23) |
| Tectonic | `tectonic --keep-logs main.tex` | PASS (21 pages, 0 TeX warnings; container Fontconfig notice is not a document warning) |
| platform audit | `python3 platform/audit_repo.py --skip-tests` | PASS (RESEARCH_INDEX schema OK, docs validate OK, 0 privacy/path hits) |

## 3. Determinism and hashes

- `results/analysis_results.json` SHA-256: `ecc7ce4f0917266e92e223c6223357c962d23c363a6d6acf62bf413f14bd4b29` (unchanged after the m8 dead-code removal)
- `paper/main.pdf` SHA-256: `0ff8ac005d348d8ddc188ff54b1c59306af7347ed97731c222293af2548c9863`
- `global_financial_inclusion_package.zip`: ZIP entries byte-identical to folder; ZIP hash recorded in RESEARCH_INDEX.json.
- `paper/main.tex` SHA-256: `543bb28df260fb0a200b2d8a523dfb10897dcaf00a220186d60dbdbe871af7a2`
- `paper/refs.bib` SHA-256: `be82360bbc70c0c35441e9e212db83c1d5fd43e4fde050cddb3cd78e109d248d`
- `results/bib_verification.json` SHA-256: `8e5655ad4f0fa20a83db1e604a08610fd219f90ac2e51bda28a2bdef06286ab3` (bound to main.tex `543bb28d…` / refs.bib `be82360b…`; live PASS 23/23)
- Tectonic reproducible build: `SOURCE_DATE_EPOCH=1798174391` (2026-12-25 04:53:11 UTC) reproduces `paper/main.pdf` bytes. Without it only the PDF `creationDate` differs; re-run `python3 src/build_package.py` afterwards so G9 (ZIP byte identity) passes.
- Analysis rerun byte-identical; figure regeneration byte-identical; ZIP entries byte-identical.

## 4. Key claim binding (examples)

| Claim in paper | Macro | Result path |
|---|---|---|
| Population-weighted account 78.0% | `SfAccPopW` | `coverage.account_ownership.pop_weighted` |
| Unbanked adults 1269.0m | `SfUnbankedM` | `coverage.account_ownership.unbanked_adults` |
| 2024 detail 98 of 141 | `SfModDetail` / `SfModTotal` | `coverage.module_2024.n_detail` / `n_total` |
| Mobile money ↔ saving any 0.670 SD | `SfXSavedMobAdj` | `cross_section.models[model].adjusted.std.estimate` |
| Digital merchant payment ↔ emergency ease 0.303 SD | `SfXEasyMerchantAdj` | `cross_section.models[model].adjusted.std.estimate` |
| Panel digital payment → emergency possible 0.214 pp | `SfPEmPosDigPayMain` | `panel_fe.models[model].main.estimate` |
| Formal borrow × digital account hinge slope change 0.3161 | `SfNlFbDigChange` | `nonlinear.pairs[model].hinge.slope_change.estimate` |
| Mobile vs bank saving-any difference 0.502 SD | `SfMbSavedDiff` | `mobile_vs_bank.models[model].difference_mobile_minus_bank.estimate` |
| High–low account gap 46.11 pp | `SfDecHLGap` | `decomposition.vulnerable_country_oaxaca.gap` |
| Gender account gap explained 33.7% (controls) / 62.6% (covariates only) | `SfGenAccMainShare` / `SfGenAccSimpleShare` | `decomposition.gender_account.*.share_explained` |

## 5. Failed probes and honest exclusions

- World Bank API `FX.SAV.TOTL.ZS`, `FX.BOR.TOTL.ZS`, `FX.EMER.TOTL.ZS`: HTTP 200 with
  `"Invalid value"` body. Not used; official Findex 2025 CSV used instead. Recorded in
  `data/data_inventory.json` and `data/manifest.json`.
- No paid API, no private data, no personal data, no imputation.

## 6. Known limitations and open gaps

- Observational associations only; no causal identification, no policy counterfactual.
- 2024 detailed module excludes 42 of 48 high-income economies; mobile money undefined for 60
  economies; 21 of 162 economies lack a 2024 account observation.
- Findex sampling error and survey-mode differences are not modelled.
- WDI poverty/Gini median lag 2 years; poverty+Gini models are sensitivities.
- Extreme thresholds are explicit but judgemental; main and extreme-excluded results are both
  reported.
- Gap accounting is descriptive and covariate contributions are correlated.
- First-round third-party independent verification was completed on 2026-12-25 (8.5/10, publishable; 0 critical, 0 major; 10 minor m1–m10 closed). No second-round re-audit, no human peer review, and the remaining sealed-tamper gate reinforcement (15 kinds, report §7.3) has not been performed.
- Some README/summary narrative numbers outside the bound macro claims are not individually
  macro-bound; headline tokens in all four documents are context-pinned by G11 (every occurrence
  covered) and all decimal tokens in `manuscript_kr.md` by G7.

## 7. First-round independent verification closure (2026-12-25)

The separate independent agent's report (`independent_verification_report.md`) scored **8.5/10,
publishable** (0 critical, 0 major, 10 minor m1–m10) and reproduced the raw manifests, independent
recomputation (2,702 checks, 0 mismatches), gates and package in an isolated copy. The ten minor
findings are closed here:

| # | Closure |
|---|---|
| m1 | `manuscript_kr.md` §5.3 digital-payment formal-save CI low 0.294 → **0.293** |
| m2 | `manuscript_kr.md` §5.5 mobile-vs-bank borrowed-any CI high 0.600 → **0.602** |
| m3 | this checklist G7 Findex panel cells 712 × 23 → **712 × 21 fields** (14,952 cells) |
| m4 | this checklist legitimate zero cells kept 3 → **4** (3 mobile-money + AFG 2021 `digital_merchant_payment`) |
| m5 | `paper/main.tex` "between one-third and three-fifths" → "roughly one-third to nearly two-thirds" with bound macros (`SfGenAccMainShare` 33.7%, `SfGenAccSimpleShare` 62.6%) |
| m6 | `paper/main.tex` conclusion "every number … bound" → "every reported estimate and headline number is bound to a stored result; a few prose integers (such as sample counts) are narrative" |
| m7 | `SOURCE_DATE_EPOCH` reproducibility note added to README.md, README.ko.md and this checklist |
| m8 | dead code removed from `src/analysis.py` (`panel_waves_for`, unused `wsd_x`); `results/analysis_results.json` SHA-256 unchanged (`ecc7ce4f…`) |
| m9 | G11 docs binding hardened: headline tokens in README.md, README.ko.md, manuscript_kr.md and AUDIT_CHECKLIST.md must sit in pinned claim contexts and every occurrence must be covered (tests added) |
| m10 | `manuscript_kr.md` §3 and §5.6 gender-gap sentence now state the same-country-control sample (138 economies, 6.32 pp) separately from the descriptive 6.24 pp gap |

Residual, not performed: a second-round re-audit of this closing revision, human peer review, and
the sealed-tamper gate reinforcement for the remaining 15 tamper types (report §7.3:
`cross_section.csv` re-derivation, sentence/table-row semantic pins, Korean direction and
causal-lint vocabulary, prose integers and non-headline document numbers).

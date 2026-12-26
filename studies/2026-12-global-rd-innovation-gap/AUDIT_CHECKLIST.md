# AUDIT_CHECKLIST.md — release checklist for Study 33 (S33)

Tick every item or write the reason for the waiver. Rules are in `AGENTS.md` (§1) and the
evidence behind each one is in `knowledge/LESSONS_LEARNED.md` (L-203 to L-236).

## Before starting
- [x] Read `knowledge/RESEARCH_INDEX.json`, `knowledge/LESSONS_LEARNED.md` and the previous trade-concentration study README
- [x] Question extends the empirical series (global R&D/innovation gap) and is not an answered question
- [x] `README.md` and `README.ko.md` filled: question, artefacts, validation table, reproduce, limitations

## Execution
- [x] Bibliography verified live against Crossref (16 DOI entries) and dataset URLs (6 URL entries):
  `results/bib_verification.json` verdict PASS, 22/22 matched and cited
- [x] No arXiv `@misc` entry; every DOI entry carries the Crossref record (title, year, author order)
- [x] Deterministic pipeline: no RNG, no timestamps; `analysis.py` rerun is byte-identical
- [x] `src/empirical_checks.py` shipped in-folder (G5 falsy-zero AST scan, G6 English causal lint
  with prefix-scoped negation, G7 Korean decimal pool); positive/negative controls in
  `tests/test_empirical_checks.py`
- [x] Unit tests for every identity, index definition and boundary case: `python3 -m pytest -q tests`
- [x] Prose definitions match the implementation (bounds, derived variables, concentration, turning
  point back-transform, three-fold sum)
- [x] Semantic pins: derived-only macros independently recomputed (turning point back-transform,
  slope above = below + change, explained + unexplained = gap, three-fold = gap, top-5 share =
  sum of top-5 list, HHI/Gini recomputed from the processed CSV); direction phrases and Korean
  direction words bound to stored signs; required document tokens pinned (each with a negative
  control)
- [x] L-203 digit-free LaTeX macro names (escape_name); L-209 per-cell sign checks; L-214 hinge
  slope-above identity; L-224 `is None` semantics (zero values kept); L-228 z-scored quadratic;
  L-229 whitespace-normalised PDF claim matching; L-230 no '=' before a bound p macro;
  L-231 results-derived record sequences in summary docs and index; L-232 per-row boolean flags
  re-derived from raw

## Number audit and build
- [x] `python3 src/check_numbers.py --json` → PASS, 0 mismatches
- [x] Static pre-gates G1-G7 report 0 findings (vacuous tests, manuscript status vs
  `RESEARCH_INDEX.json`, figures vs `make_figures.py`/`paper/figures`, privacy and absolute paths,
  falsy-zero AST scan, English causal lint, Korean decimal pool)
- [x] `SOURCE_DATE_EPOCH=1798156800 tectonic --keep-logs main.tex` with 0 Overfull/Underfull boxes,
  0 LaTeX warnings and no undefined references; 17-page PDF, 10 pt body dominance
- [x] No generated log/aux files committed inside the ZIP (folder keeps `main.log` for the gate)

## Independent verification
- [x] **Round 1 done (2026-12-26)** — third-party independent adversarial verification (TH-Lab
  rule 5) by a separate agent in an isolated copy: 8.0/10, conditional hold, 1 major (M1) and
  4 minor (m1-m4) defects; see `independent_verification_report.md`
- [x] Defects M1, m1-m4 fixed, gates strengthened (G4 cell pin for 173 rows / 1,232 cells with
  canonical row order, README.md·README.ko.md direction binding, causal-lint outcomes
  exports/patents/articles and 수출/특허/논문, 17 main.tex prose sentence context pins) and
  recorded in `audit_response.md` and `knowledge/LESSONS_LEARNED.md` (L-235, L-236)
- [x] **Round 2 done (2026-12-26)** — separate agent, isolated copy, same report
  (`independent_verification_report.md`, SHA-256 `533e3ddd76c6…`; the round 1 body, first
  44,870 bytes, is unchanged at `60a25b21…`): **8.5/10, publishable** — 0 critical, 0 major,
  0 unresolved prior findings (M1, m1, m2, m3 closed; m4 partially reinforced: 6/7 round-1
  sealed tampers now detected, C14b remains undetected, 7 of 13 new bypass probes (P3, P5, P6,
  P8, P9, P11, P12) still pass as non-blocking residual gate gaps); new minor R2-m1 closed
  (L-235 now states that negation rejection and conclusion-sentence pin are not implemented in
  the gate and remain manual follow-up tasks); no third-round re-audit, no human peer review
- [x] Report line 310 absolute local tool path (a hidden `.tools` folder path) replaced by the
  relative `tectonic` (R2-m1 cleanup; round 1/round 2 text, numbers and verdicts untouched)

## Privacy and package hygiene
- [x] Personal-data / internal-path scan 0 hits in text, PDF text and ZIP entries
- [x] Author credit `TechforHuman (@NewtechforLife)` · `Independent Researcher`
- [x] ZIP rebuilt after final fixes; entry bytes equal folder files; `zipfile.testzip() is None`
- [x] No `__pycache__`, `.pytest_cache`, LaTeX logs or third-party full texts in the ZIP

## Publishing and write-back (the loop)
- [x] `knowledge/RESEARCH_INDEX.json` entry `S33` added (key numbers, limitations, validation,
  open gaps, artefacts, updated 2026-12-25)
- [x] At least one generalisable lesson added to `knowledge/LESSONS_LEARNED.md` (L-233, L-234)
- [x] `python3 platform/audit_repo.py --skip-tests` → PASS (and full run with tests)
- [x] `docs/` cards/pages and `git commit`/`push` done: 34th study page
  `docs/papers/global-rd-innovation-gap.html`, assets, sitemap, hub card/stat/prose, nav dropdown
  badge 34 on every HTML page; `validate_site.py --strict` PASS; pushed to
  `NewtechforLife/TH-Lab-Pickle` `main` (2026-12-26)

## Evidence summary (pinned headline numbers)

- Coverage: R&D current 32 (14.7%) in 2024 vs 85 in 2023 and 86 in 2022; Researchers current 30
  (13.8%); High-tech exports current 144 (66.4%); Articles lag 1-2 197 (20 never).
- Weighted coverage: R&D 2022 sample covers 89.9% of world GDP and 67.9% of world population;
  Core complete 60 (27.6%).
- Concentration: Estimated R&D spending 2.02 trillion constant 2015 US$; largest economy 36.9%;
  Top-5 R&D share 75.2%; top ten 86.6%; HHI 1939; Gini 0.895. Patent top-5 share 86.8%.
- Cross-section: Cross-section main 0.277 SD (95% CI 0.063 to 0.490, p=0.012, N=70).
- Panel: Panel FE +3.191 pp (95% CI +0.797 to +5.585, p=0.009; 3.41 pp per SD).
- Nonlinear: Manufacturing VA vs R&D turning point 3.42% (95% CI 2.24 to 4.61, p<0.001), knot
  1.02%, slope below 7.604, change -7.583 (p=0.008), above 0.021 (p=0.985).
- Gap accounting: Leader-laggard high-tech gap 11.71 pp (23.20% vs 11.49%), explained 8.54 pp
  (95% CI 2.13 to 14.94, p=0.010); Leader-laggard high-tech explained 72.9% (p=0.010);
  unexplained 3.17 pp.
- Raw manifest: 25 raw files, 37.6 MB. Bound rules: 30 records set to missing (12 R&D/GDP), 188
  genuine zeros kept. OWID check: R&D 2467 overlaps (2457 bounded), 1991 within tolerance, 198
  differ >1%.

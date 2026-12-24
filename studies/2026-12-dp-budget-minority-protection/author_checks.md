# author_checks.md — Study 27 author-side check log (NOT an independent audit)

This file records the checks the authoring agent ran and the defects it found and fixed
while building the package. It is not a third-party verification report: the third-party
report is `independent_verification_report.md` (Round 1: 7.0/10, conditional hold; Round 2:
8.7/10, publishable), and the fixes made in response are recorded in `audit_response.md`.
The Round 2 minor items R2-N1–R2-N6 were closed in the 2026-12-24 closing revision
(`audit_response.md` §7); R2-N7 is a documented residual limit, and a third-round re-audit
of the closing revision has not been run.

## Gate results (after the Round 2 closure, 2026-12-24)

| Gate | Result |
|---|---|
| `src/verify_theory.py` | PASS: 312 checks (15 definitional identities, 297 independent), 0 failures, worst residual 2.51e-07; record `3159f7d1…` unchanged |
| `src/experiments.py --check` | provenance 0 problems; AST `code_sha256` `81958061…` and merged JSON `60c42003…` unchanged (closing revision touched layout, figure, tests, docs only) |
| `src/verify_bib.py` (live) | PASS: 27 entries, 27 matched (19 arXiv, 8 DOI), 27 cited, no checked-date field |
| `tectonic -X compile paper/main.tex` | 0 warnings, 18 pages (R2-N1: 17→18 after closing the `{\small` group and the parenthesis; body text 9.96 pt on pp. 12–18) |
| `src/check_numbers.py --json` | PASS, 0 mismatches; G1–G4 0 findings; 25 formula claims; semantic pins clean; PDF 18 pages |
| `pytest -q tests` | 74 passed (Round 1 closure 68 + 6 Round 2 tests) |
| `dp_budget_package.zip` | 153 entries (152 + `tests/pins/table_rows.json`), byte-identical rebuild, `testzip()` clean |
| `platform/audit_repo.py --skip-tests` | PASS |

## Defects found and fixed during authoring

| # | Defect | Fix |
|---|---|---|
| A1 | `p3_envelope_conditions` dropped the lower bound `r01` of the global-DP instrument (used 0), so a dominated global-DP instrument was reported as on the envelope | lower bound set to `max(r01, 0)`; random-ladder check (2000 ladders) against a brute-force grid now 0 mismatches; boundary test both sides |
| A2 | `p4_waterfill_capped` enumeration accepted a capped-only candidate that violated the capped KKT condition (`x_i e^{−γ c_i} ≥ μ`) | capped condition checked; the enumeration now finds `A∪C` with interior and capped classes correctly |
| A3 | The equal-split benchmark ignored the per-class ceilings, so water-filling looked worse than an infeasible equal split when caps bound | benchmark redefined as the feasible equal-level split `min(cap_i, τ)` with `Σ = B`; linked by named bases |
| A4 | `ratio_leader_last` was computed against the last class, which is also the leader at baseline (ratio 1.0); a role-named field must be computed from the identified indices | renamed `ratio_leader_min` / `e_leader_min` computed from the identified leader and smallest-index classes; tested for all conditions |
| A5 | P5 simulation for a declined audit still charged `k` and reported a geometric delay with θ = 0 | `alpha = 0` returns the no-audit cost `pL`; frequency policy simulated separately at `alpha_freq` |
| A6 | A per-condition tag collision (`MixA`, `MixB` used by both P3 and P4) overwrote derived keys | P3 tags renamed `LadMixA`, `LadMixB`; macro inventory rechecked (all 462 used, none undefined) |
| A7 | A few printed direction/measure labels were ambiguous (`q*` at baseline vs at `h_col`) | `QStarCol` recomputed at `h_col` (`y = κ(1−p)W/h_col`), distinguished from the baseline `QStar` |
| A8 | Table row labels with `_` broke the LaTeX compile in text mode | row ids escaped (`\_`) |
| A9 | One display line overfull (61 pt) | broken into two display lines; compile now warning-free |
| A10 | `tex_sources()` returned only the tables, so every macro looked unused to the number audit | `tex_sources()` now includes `main.tex` and the tables |

## Round 2 closure (author-side, 2026-12-24)

| # | Round 2 finding | Fix and check |
|---|---|---|
| R2-N1 | Unclosed `{\small` group and missing `(` in `main.tex` 803–806 shrank pp. 12–17 to 8.97 pt | group closed after `\DpResShaFull`, `)` added after "no problem"; recompiled: 18 pages, 0 warnings, body 9.96 pt; `test_r2n1_…` pins the sentence, brace balance, page count and span size; page citations updated |
| R2-N2 | fig2(a) legend still overlapped two minority curves; m9 record overstated | legend moved below the axes (`fig2_panel_a`, `fig2_legend_clearance`: 0 curve points inside, outside axes); PNG regenerated and inspected; m9 row corrected |
| R2-N3 | non-base table cells unpinned | all 104 rows of the five P tables recomputed from `dp_results.json` in `test_r2n3_…` + row digest pin `tests/pins/table_rows.json`; 5 negative controls |
| R2-N4 | P4 caption limiting sentence unpinned | `test_r2n4_…` literal pin + negative control |
| R2-N5 | P4 row `$^\ast$` marks only checked on base/nocap | `test_r2n5_…` checks all 17 rows × 2 columns against the JSON violation sets + negative control |
| R2-N6 | P1–P4 example literals unbound (C29 residual) | `test_r2n6_…` binds 48 P1–P4 example phrases to condition id, hyper field, macro and theory field + C29 negative control |
| R2-N7 | residual limit: replay sample is 5/104 conditions | documented as a limitation in `audit_response.md` §6; `--force` byte-compare and the replay test remain the defence |

## Known residual limits

- A third-round independent re-audit of this closing revision and human peer review have not been run (rule 5: a separate independent agent).
- R2-N7: the part-replay test samples one condition per proposition (5/104); the full `--force` byte comparison is the integrity gate.
- No real medical or population data, no language model and no human subject were used.
- All parameters are illustrative.

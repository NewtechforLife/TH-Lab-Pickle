# AUDIT_CHECKLIST.md — release checklist for Study 27

Tick every item or write the reason for the waiver. The same rules are in `AGENTS.md`
(§1) and the evidence behind each one is in `knowledge/LESSONS_LEARNED.md`.

## Before starting
- [x] Read `knowledge/RESEARCH_INDEX.json` and `knowledge/LESSONS_LEARNED.md`
- [x] Read `knowledge/METHODS_AND_TOOLS.md`; question is an open gap or extends a limitation
- [x] `README.md` and `README.ko.md` filled: one-sentence question, artefacts, validation table, reproduce, limitations

## Execution
- [x] Bibliography checked against arXiv API / Crossref (all authors, title, year, DOI/arXiv) — 27/27 matched live
- [x] Every `@misc` arXiv entry backed by the arXiv API record; no partial author list
- [x] Deterministic seeds; one resumable JSON per condition; `--merge` reproducible byte for byte (two forced runs, identical SHA-256)
- [x] `code_sha256` uses the AST-normalized hash in `src/code_hash.py`
- [x] Unit tests for every theoretical identity, update rule, index definition and boundary case (`python3 -m pytest -q tests`)
- [x] Benchmark values evaluated at both ends to catch index-direction mistakes
- [x] Prose definitions match the implementation (metrics, exception cell lists, counts)
- [x] Comparative statics: every parameter named in a printed comparative-statics sentence has a finite-difference sign check (`check_param_signs` in `src/verify_theory.py`): P1 `eps*`(u,w) + conditional alpha, `n_cont`(eps_tot,rho,delta); P2 `epsV*`(pi), ratio(pi), `eps_safe`(NV,R*), `eps_min`(N,pi,tau), gap_common(pi,eps_tot), `eps_tot_crit`(N,pi,R*; its zero derivative in eps_tot is checked), `NV_crit`(eps_tot,R*,pi); P3 r01,r12,r23; P4 R(gamma), R(B), R(scale); P5 delta_max, f*, delta_sw, J_min, q*(h,W) + conditional kappa (sign of 1−ln y). Printed sentences are parsed back in `tests/test_dp_budget.py` (P2(f), P3(d), P5(e)) with mutation controls
- [x] Interior optimum: BOTH sides of every boundary sampled (EPS_LIST = 1e-6, 1e-4, 1e-2)
- [x] Water-filling benchmark is the feasible equal-level split under the same ceilings (so a capped rule is compared on a feasible base); the proportional and risk-first rules are labelled uncapped and infeasible where a ceiling binds (13/17 and 16/17 conditions; 4 conditions where the uncapped proportional residual is below the feasible water-filling residual)
- [x] No pseudonymous "leader_last" field: the ratio is computed from the identified leader and smallest-index classes
- [x] No wall-clock or "checked" date field in `results/theory_verification.json` or `results/bib_verification.json`

## Number audit and build
- [x] `python3 src/check_numbers.py --json` → PASS, 0 mismatches
- [x] Static pre-gates G1–G4 report 0 findings
- [x] `tectonic -X compile paper/main.tex` with zero warnings, 18 pages (R2-N1: 17→18 after closing the `{\small` group and the parenthesis; body text 9.96 pt)
- [x] No generated log/aux files committed; engine named correctly (Tectonic)
- [x] Semantic pins present: math-literal multiset (50 literals, 266 uses), macro→source bindings (465 = 79 condition-field + 356 derived + 30 param), document numbers and labeled label=value phrases, 14 sentence pins (abstract headline macro wiring, P1(b)/P2(c)/P2(d)/P4(b) condition words and inequalities, P1 example macro wiring), plus direction/inequality text pins with mutation controls
- [x] Round 2 pins (audit_response.md §7): all rows of the five P tables recomputed from `dp_results.json` (104 rows; row digest pin `tests/pins/table_rows.json`), P4 caption limiting sentence pinned, all 17 P4 rows' `$^\ast$` marks matched to the JSON violation sets, 48 P1–P4 example literals bound to (condition id, hyper field, macro, theory field) — each with a negative control
- [x] LaTeX layout gate: balanced braces in `main.tex` and the rendered body size/page count checked from the compiled PDF (R2-N1)
- [x] Figure legend placement measured: `fig2_legend_clearance` — 0 curve points inside the legend box, legend outside the axes (R2-N2)
- [x] Derived-only macros independently recomputed in tests with plain arithmetic (RedEq/RedProp/RedPrio/GainEq, EpsTotCrit, EpsVStar, DSw, QStar, HCol, BiasWidth, QStarCol)
- [x] Figure marker coordinates pinned: fig1(a) n_max marker at (n_max, eps(n_max)) (audit M2)

## Independent verification
- [x] Third-party independent adversarial verification (Round 1) — **completed by a separate independent verification agent in an isolated copy, 2026-12-24: 7.0/10, conditional hold (0 critical, M1–M4 major, m1–m14 minor, 10 undetected reconciled-tamper layers); all 18 defects fixed and recorded in `audit_response.md`** (`independent_verification_report.md` left unmodified)
- [x] Round 2 independent re-audit — **completed by a separate independent verification agent (rule 5, no part in the fixes), isolated copies, 2026-12-24: 8.7/10, publishable — 0 critical, 0 major, 6 minor R2-N1–R2-N6 and residual limit R2-N7; all six minor items closed in this closing revision (`audit_response.md` §7); R2-N7 documented as a residual limit** (`independent_verification_report.md` Round 2 section appended, original text unmodified)
- [ ] Third-round re-audit of this closing revision — **not run (rule 5: to be performed by a separate independent agent; self-re-audit is forbidden)**
- [x] Adversarial review of maths, code, bibliography, index definitions (Rounds 1–2 in the report); closing revision awaits a third-round re-audit
- [x] Author-side defect log kept in `author_checks.md` (not an independent report)

## Privacy and package hygiene
- [x] Personal-data / internal-path scan 0 hits in text, PDF text and ZIP entries
- [x] Author credit `TechforHuman (@NewtechforLife)` · `Independent Researcher`
- [x] ZIP rebuilt after final fixes; entry bytes equal folder files; `zipfile.testzip() is None`
- [x] No `__pycache__`, `.pytest_cache`, LaTeX logs or third-party full texts in the package

## Publishing and write-back (the loop)
- [x] Site: card and paper page published (`docs/papers/dp-budget-minority-protection.html`, `platform/publish_study.py --id S27`), `docs/validate_site.py --strict` 0 errors / 0 warnings
- [x] `knowledge/LESSONS_LEARNED.md` gains new lessons (L-185–L-194 from Round 1, L-195–L-200 from the Round 2 closure; see `audit_response.md`)
- [x] `knowledge/RESEARCH_INDEX.json` updated (S27 entry: status `measured`, Round 2 8.7/10 publishable, R2-N1–R2-N6 closed, R2-N7 residual limit)
- [x] `python3 platform/audit_repo.py --skip-tests` → PASS
- [x] Commit and push to `NewtechforLife/TH-Lab-Pickle` `main` (study 27 commit; the 2026-12-24 platform efficiency changes are in their own commit)

# AUDIT_CHECKLIST.md — release checklist for this study (Study 26, S26)

Tick every item or write the reason for the waiver. The same rules are in `AGENTS.md` (§1)
and the evidence behind each one is in `knowledge/LESSONS_LEARNED.md`.

Status (2026-12-23): **Round 2 independent re-audit 9.0/10 — publishable (0 critical, 0 major);
minor items R2-N1 to R2-N3 closed in this closing revision** (Round 2 독립 재감사 9.0/10 공개
가능(치명 0·중대 0), 경미 R2-N1~R2-N3 마감). Round 1 was 7.0/10 (M1–M4, m1–m11), all fixed.
Fix and re-audit record: `audit_response.md`. Verification reports:
`independent_verification_report.md` (read-only; Round 1 and appended Round 2).

## Before starting
- [x] Read `knowledge/RESEARCH_INDEX.json` and `knowledge/LESSONS_LEARNED.md` (L-143..L-171)
- [x] Read `knowledge/METHODS_AND_TOOLS.md`; the question extends the S11/S21 line with
      patient survival losses, equity cost, clinical alert fatigue and group prevalence /
      signal-to-noise gaps inside the objective
- [x] `README.md` and `README.ko.md` filled: one-sentence question, rule 11 value,
      artefacts, validation table (measured / not run / estimate), reproduce, limitations

## Execution
- [x] Bibliography checked against primary records (arXiv API / Crossref, all authors,
      title, year, DOI/arXiv): 42 entries (arXiv 18, DOI 24), 42/42 matched live, 42 cited,
      0 uncited (`python3 src/verify_bib.py` → PASS); the record carries input hashes
      only and no hard-coded checked date (audit m10)
- [x] Every `@misc`/arXiv entry built from the arXiv API record; no partial author list
- [x] Deterministic seeds; one resumable JSON per condition; `--merge` reproducible byte for
      byte: `python3 src/experiments.py --force --workers 4` twice (after the Round-1 fix)
      → merged JSON SHA-256
      `82841fbe00e1ace9c943e4e9ea6e693f0afb505ca3031f7f3e0f2cc75e9ddd72` identical;
      `--check` → 0 provenance problems; 108 part files match the registry
- [x] `code_sha256` uses the AST-normalized hash in `src/code_hash.py` (docstring/comment
      edits do not change it; semantic edits do):
      `b7559e74c0341da21bdeb57afdab5d41b82496e207ccf8fe825cef90679d5a09` (theory.py and
      experiments.py changed in the M2/m7 fix; env_triage.py, env_clinic.py unchanged)
- [x] Unit tests for every theoretical identity, update rule, index definition and boundary
      case: `python3 -m pytest -q tests` → 62 passed (56 study tests, 4 code-hash tests,
      2 skeleton tests)
- [x] Both sides of every boundary sampled at $\varepsilon=10^{-6},10^{-4},10^{-2}$:
      P1 $z=1$, $\kappa=\kappa_s$, $t=0$, $\phi=\mathrm{NB}$; P2 $t_M=\Delta$ floor, the
      participation boundary $t_{{\rm be},V}$, $\Delta=0$; P3 $\rho_1=\rho_2$,
      $\rho_2=\rho_3$, the exact envelope conditions $\max\{r_{01},0\}<\min\{r_{12},r_{13},1\}$
      and $\max\{r_{12},r_{02},0\}<\min\{r_{23},1\}$ with outer-instrument boundaries
      $c_d=\rho_1$ and $c_d=c_p/s_p$, two counterexamples to the old ICER-only claim
      (audit M2: active $[0,3]$ in both), a deterministic 2000-ladder random cross-check,
      $r_{01}=1$, $r_{23}=1$; P4 active-set boundary $x_k=\mu$ for every
      class (class 5 entry $B=41.55$), single-active and all-active corners, envelope
      $\partial R_{\rm wf}/\partial B=-\mu$; P5 $\delta=\delta_{\max}$, $h=h_{\rm col}$
      (continuous at the boundary, logarithmic divergence as $h\to0$), ROC cap
      $\alpha=\delta$, $\delta_{\max}^b$, overconfident escalation witness
- [x] Comparative statics: EVERY parameter in every printed comparative-statics claim has a
      central finite-difference sign check in `src/verify_theory.py` (P1: 4 parameters,
      conditional $\beta$ sign checked on both sides of $t^{\star}=1/\beta$; P2: 7
      parameters for $\bar t^{\star}$ and 5 for $t_V^{\star}$/$t_{{\rm be},V}$; P3: 4
      parameters per threshold and 6 for $C_{\rm pop}$; P4: homogeneity and two
      derivatives; P5: 4 parameters for $\delta_{\max}$, 4 for $q^{\star}$, 4 for
      $h_{\rm col}$, $\partial\delta_{\max}^b/\partial\rho>0$); the printed P3(d)
      sentence is parsed back and compared with the finite-difference sign table
      (audit M1 regression test, mutation negative control)
- [x] Interior optimum sampled on BOTH sides (never only the baseline side)
- [x] `platform/normalized_hash.py`-style AST normalized hash; no wall-clock fields in any
      stored record (`seconds`/`timestamp`/`time` absent from `theory_verification.json`
      and results JSON; test enforces it); no hard-coded date (m10)
- [x] `SEED_STRIDE = 1000 > N_SEEDS = 30`; registry test asserts pairwise disjoint replicate
      windows AND the P2 auxiliary stream `seed+100000+s` is disjoint from every base
      window and from itself (audit m9)
- [x] Printed proposition comparative-statics lists, boundary operators and inequality pins
      asserted by regression tests that read `main.tex` with mutation negative controls
      (L-150, L-161, L-166, L-173): the P1(d), P2(e), P3(d) and P5(d) direction sentences
      are parsed back and compared with central finite differences (R2-N1), and the
      inequality / equivalence phrases listed in
      `test_inequality_pins_with_negative_controls` (including the P3(b) equivalence
      brackets, the abstract ICER order and the abstract/limitations audit-status
      sentences) are pinned as unique literals. The pinned set is exactly those literals
      plus the math-literal, macro-binding and document-number gates; it is not a claim
      that every phrase in the paper is pinned (R2-N1 honest scope)
- [x] Macros bound to exact result fields and cross-checked against generated table rows
      (L-151, L-178): 419 macros, 419 claims, 0 unresolved, 0 mismatches; pinned
      macro→source binding `tests/pins/macro_bindings.json` (419 entries: 318 condition
      fields, 45 derived, 47 params, 5 bib, 4 verif = 419) and 183 table-row bindings
      checked (audit M3, m11 layers 13r/14r). Derived-only values with no condition field
      behind them are recomputed independently in
      `test_derived_only_macros_independently_pinned` (R2-N3); the remaining honest limit
      is recorded in `audit_response.md` §6
- [x] Math-mode numeric literals pinned as a multiset (`tests/pins/math_literals.json`,
      54 literals / 281 occurrences, incl. the audit scores $7.0/10$ and $9.0/10$; audit
      m11 layer 11r; negative control `\phi=1.10→0.4386`)
- [x] README.md, README.ko.md and manuscript_kr.md numbers audited: every numeric token
      against the results/derived/macro pool plus required headline tokens (audit m11
      layers 31r/32r; negative controls 1.5152→2.5152 and 7.56%→9.99%), extended with
      the required `0.1684` (δ_max) and `1.2737` (h_col) tokens against value-pool
      substitution (R2-N3, negative control 0.1684→1.2737)
- [x] `verify_theory.py` contains no self-cancelling check or placeholder comparison
      (L-152, L-158); the G1 scan covers `src/*.py` as well as `tests/*.py` → 0 findings;
      cyclic flags renamed (`icer_order_nurse`/`icer_order_phys` vs
      `nurse_on_envelope`/`phys_on_envelope`, audit m7) and definitional identities counted
      separately (`n_identities = 424`, `n_independent = 3316`, `n_checks = 3740`;
      audit m8)
- [x] `ratio_leader_last` recomputed from the identified leader index for all 23 P4
      conditions (L-167): baseline leader is class 3 (index 2), not position 1 or 5
- [x] Two relative measures have named, different bases (L-146): $(R_{\rm eq}-R_{\rm wf})/R_{\rm eq}$
      and $(R_{\rm eq}-R_{\rm wf})/H_{\rm tot}$; test checks both and their link
- [x] Status-block regression test slices `manuscript_kr.md` before the first `## ` heading
      and adds a mutation negative control (L-170)
- [x] `BOUNDARY_TOL = 1e-12` defined in `build_tables.py`; table column counts verified
      against row lengths and header lengths at generation time
- [x] P5 table carries the regime's own `surv.` column beside the fixed-$\delta$ `eff.`
      column, so collapsed endogenous rows (`h13`, `gam05`) show eff. Y / surv. N and cost
      5.0000 (audit m6)

## Number audit and build
- [x] `python3 src/check_numbers.py --json` → PASS, 0 mismatches (419 macros, 9 tables,
      4 figures, 23 formula claims, 18-page PDF; regeneration, claims, PDF text,
      macro-digit typos, prose numbers; semantic pins math literals / macro bindings /
      document numbers 0 findings)
- [x] Static pre-gates G1–G4 report 0 findings (vacuous tests, manuscript status vs
      `RESEARCH_INDEX.json`, figures vs `make_figures.py`/`paper/figures`, privacy and
      absolute paths)
- [x] `tectonic -X compile main.tex --keep-logs` → `paper/main.pdf`, 18 pages, zero
      warnings, zero overfull/underfull boxes, zero undefined references; `main.log` removed
- [x] No generated log/aux files kept in the folder (build keeps only `main.pdf`)
- [x] Figures visually inspected (`figures/fig1_fatigue.png`, `fig2_equity.png`,
      `fig3_ladder.png`, `fig4_review.png`): labels inside the axes, legend moved off the
      curves (fig3), no clipped or colliding annotations

## Independent verification
- [x] Third-party independent adversarial verification (rule 5), **Round 1**: performed by
      a separate verification agent in an isolated copy — **7.0/10, conditional hold**;
      4 major (M1–M4), 11 minor (m1–m11) and 7 undetected reconciled-tamper layers (m11);
      `independent_verification_report.md` (not modified)
- [x] Every M1–M4 and m1–m11 defect fixed and recorded in `audit_response.md`; cross-study
      lessons L-172..L-178 added to `knowledge/LESSONS_LEARNED.md` (Round 2 lessons
      L-179..L-181 added in the closing pass)
- [x] Deterministic replay after the Round-1 fix: two forced runs of
      `experiments.py --force` → merged JSON SHA-256
      `82841fbe00e1ace9c943e4e9ea6e693f0afb505ca3031f7f3e0f2cc75e9ddd72` identical;
      `--check` 0 provenance problems; two runs of `verify_theory.py` give the identical
      SHA-256 `0371f865ba0f773b5650dabc7ff8d167542b4f7d81aa8167bf53c0e7baeada49`
      (3740 checks, 424 identities, 3316 independent, 0 failures, worst residual 1.556e-07)
- [ ] **Round 2 re-audit** of the fixes by a separate independent agent that took no part
      in them (rule 5)
- [x] Third-party independent adversarial verification (rule 5), **Round 2 re-audit**:
      separate independent verification agent (no part in the fixes), isolated copy —
      **9.0/10, publishable**: 0 critical, 0 major; minor R2-N1, R2-N2, R2-N3; 108
      conditions independently re-derived (2,737 fields, 0 mismatches); all gates PASS;
      appended to `independent_verification_report.md` (unmodified)
- [x] Round 2 minor items closed in this closing revision (`audit_response.md` §6):
      R2-N1 P1(d)/P2(e)/P5(d) direction sentences parsed against finite differences,
      P3(b) equivalence brackets + abstract ICER order + abstract/limitations status
      phrase pins, `audit_response.md`/`AUDIT_CHECKLIST.md` scope wording and macro-source
      counts corrected to 318/45/47/5/4; R2-N2 `theory.py` docstrings unified (AST-normalized
      `code_sha256` unchanged b7559e74…, 108 conditions not re-run); R2-N3 derived-only
      macros recomputed independently, document required tokens `0.1684`/`1.2737` added,
      remaining limits recorded; README/README.ko P1 row L=300 marked `t_o` (observation)
- [ ] Third-round re-audit of the closing revision — **not run**

## Privacy and package hygiene
- [x] Personal-data / internal-path scan 0 hits in text, PDF text and ZIP entries (G4)
- [x] Author credit `TechforHuman (@NewtechforLife)` · `Independent Researcher`
- [x] ZIP rebuilt after final edits; entry bytes equal folder files; `zipfile.testzip()`
      `None` (ZIP byte-identity gate 0 issues); 100% byte identity; 156 files
- [x] No `__pycache__`, `.pytest_cache`, LaTeX logs or third-party full texts in the ZIP
      (`src/build_package.py` excludes them; gate reopens the ZIP and checks;
      `independent_verification_report.md` is excluded by design)

## Publishing and write-back (the loop)
- [x] Site page `docs/papers/clinical-triage-fairness.html`, hub card/stat/summary row, assets,
      sitemap and the `Studies 27 ▾` dropdown published via `platform/publish_study.py --id S26`;
      `python3 docs/validate_site.py --strict` → 0 errors, 0 warnings; nav count 27 on every page
- [x] `knowledge/LESSONS_LEARNED.md`: seven cross-study lessons added as **L-172..L-178** in
      the Round 1 fix and three closing lessons added as **L-179..L-181** (pin-coverage claims
      checked against the test inventory; terminology search across src docstrings with the AST
      hash interlock; non-self-referential pins for derived-only values and required tokens)
- [x] `knowledge/RESEARCH_INDEX.json` updated with the `S26` entry ("Round 2 독립 재감사
      9.0/10 공개 가능, 경미 R2-N1~R2-N3 마감": merged SHA `82841fbe…`, theory SHA
      `0371f865…`, code_sha256 `b7559e74…`, 3740 checks = 424 identities + 3316
      independent, 62 tests, 419 macros, 9 tables, 4 figures, 42 references, ZIP 156 files;
      Round 1 and Round 2 measured, third-round re-audit not run)
- [x] Commit and push `main` in the closing release commit (with the published `docs/` site)

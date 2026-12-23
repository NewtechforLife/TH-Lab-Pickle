# AUDIT_CHECKLIST.md — release checklist for Study 25 (`S25`)

Status: **Round 1 third-party independent adversarial verification completed
2026-12-23: 6.0/10, conditional hold (1 fatal C-1, 6 major M-1..M-6, 5 minor
m-1..m-5). All 12 defects fixed and recorded in `audit_response.md`. A Round 2
independent re-audit by a separate verification agent (rule 5) scored the revised
package 9.2/10, publishable (0 critical, 0 major, 0 unresolved; new minor items
R2-N1, R2-N2); both minor items are closed in this closing revision
(`audit_response.md` §6). A third-round re-audit of this closing revision, human peer
review, real payment data and language-model experiments have not been run.** The
Round 1 report is kept unmodified in `independent_verification_report.md`.

Tick = done and evidenced; `[waived]` = deliberately not done in this run with the
reason written out. The same rules are in `AGENTS.md` (§1) and in
`knowledge/LESSONS_LEARNED.md`.

## Before starting
- [x] Read `knowledge/RESEARCH_INDEX.json`, `knowledge/LESSONS_LEARNED.md` and
      `knowledge/METHODS_AND_TOOLS.md`; the question is the open gap "AI agent
      payment disputes, escrow delays and liability allocation" (rule 11 value check in
      `README.md`).
- [x] `README.md` and `README.ko.md` filled: one-sentence question, artefacts, validation
      table, reproduce, limitations; real-world value and impact (rule 11) stated.
- [x] `manuscript_kr.md` in the user's report format: 1. 연구주제 / 2. 연구목적 /
      3. 결론 (plain language, no formulas in the conclusion); status states the Round 1
      result (6.0/10, conditional hold), the 12 fixes, the Round 2 re-audit (9.2/10,
      publishable), the closed R2-N1/R2-N2 minor items and the third-round re-audit
      not run.

## Round 1 independent verification and fixes
- [x] Round 1 report read in full (`independent_verification_report.md`, kept
      unmodified); C-1, M-1..M-6, m-1..m-5 fixed as itemised in `audit_response.md`.
- [x] C-1: Proposition 2(c) restated with three participation regimes (both active iff
      $H_p>H_{\rm col}$; single-party entry for $2\theta<H_p\le H_{\rm col}$; zero care
      for $H_p\le 2\theta$), proof, abstract, contributions, Discussion and Korean
      summary aligned; `src/theory.py` `p2_equilibrium` added; `verify_theory.py`
      checks the single-entry threshold $H_p=2\theta$ and $H_p=H_{\rm col}$ on both sides.
- [x] M-1..M-6 fixed: γ=0.2 example (H_p=48, single entry, a^eq=0.2400, J^eq=48.48),
      P1 delay direction sentence, θ<k domain with `formula_claims.py` SNIP synced,
      P4(a) gap 0.36→0.52, P5 q* rises continuously from zero at V_b (peak 0.1964 at
      V=38.4), Korean conclusion negation.
- [x] m-1..m-5 fixed: `ratio_leader_last` = a^N_leader/a^N_last (1.50 at p4a_base),
      fig4 "class 5" label and caption (classes 1 and 2 share x_i=36), fig3 switch
      labels horizontal 8.5 pt without collisions, P2 table reports equilibrium care by
      participation regime (no participation-violating interior values printed), and 15
      audit regression tests (direction/inequality/qualitative phrases, C-1, M-1..M-6,
      m-1..m-4) added with negative controls.
- [x] P2 simulation evaluates the equilibrium care (a^eq, u^eq); theory block carries
      `regime`, `a_eq`, `u_eq`, `J_eq` and the participation margins.

## Execution
- [x] Bibliography checked against the arXiv API (16 eprint entries) and the Crossref API
      (27 DOI entries); all authors, title, year, DOI/arXiv ID matched (43 entries,
      `results/bib_verification.json` verdict PASS, all cited).
- [x] Deterministic seeds; one resumable JSON per condition; `--merge` reproducible byte
      for byte (two `--force` runs after the final code change, merged SHA-256 identical:
      `855612c32e36a32e9c411102f842c664e7c2878d81562453e6c3303dbac0256e`).
- [x] `code_sha256` uses the AST-normalized hash in `src/code_hash.py`; all parts carry
      code, condition and payload hashes (`--check` 0 problems).
- [x] Unit tests for theoretical identities, update rules and boundary cases:
      `python3 -m pytest -q tests` → 48 passed (4 code-hash, 43 study tests, 1 skeleton;
      including 15 Round 1 audit regression tests and 2 Round 2 regression tests).
- [x] Both sides of every boundary sampled: escrow switch $z=1$, cap $V_{\rm cap}$,
      break-even $V_E$, single-entry threshold $H_p=2\theta$, participation threshold
      $H_p=H_{\rm col}$, domain edge $sH_p=k_A$, branch switches
      $V_S, V_{\rm cap}, V_{ES}, V_{SB}$, audit caps $H/k=1$ and $1/\beta$, active-set
      boundary $x_i=\mu$, zero-review boundary $\theta_{\rm req}=\alpha_F$, and
      separation in $q$ around $q^{\star}$; saturation witnesses included.
- [x] Comparative statics: EVERY parameter appearing in a printed comparative-statics
      claim has a central finite-difference sign check (`check_param_signs`); the
      conditional sign in $\lambda$ is checked on both sides of $z=e$; conditional
      statements carry their domain in the proposition.
- [x] SEED_STRIDE = 1000 > N_SEEDS = 30; registry test asserts pairwise disjoint replicate
      windows (L-149).
- [x] Printed proposition comparative-statics lists, boundary operators and domains
      asserted by regression tests that read `main.tex` (L-150); macros bound to the exact
      field and cross-checked against the generated tables (L-151); `verify_theory.py`
      contains no self-cancelling check or placeholder comparison (L-152, L-158); the G1
      scan covers `src/*.py` as well as `tests/*.py`.
- [x] Pinned literals with negative controls (L-161): the P1 FOC tolerance literal
      `1e-10`, the fig4 legend call, the P2 display inequality (`H_p>H_{\rm col}`,
      $\theta<k$) and the qualitative phrase "single hump at the centre" are pinned at a
      unique site with a mutation test; `BOUNDARY_TOL = 1e-12` is pinned in
      `build_tables.py`.
- [x] Verification record has no wall-clock timing fields (L-145).

## Number audit and build
- [x] `python3 src/check_numbers.py --json` → PASS, 0 mismatches (241 macros, 10 tables,
      4 figures, 23 formula claims, 18-page PDF; regeneration, claims, PDF text,
      macro-digit typos, prose numbers).
- [x] Static pre-gates G1–G4 report 0 findings (vacuous tests, manuscript status vs
      `RESEARCH_INDEX.json`, figures vs `make_figures.py`/`paper/figures`, privacy and
      absolute paths).
- [x] `tectonic -X compile main.tex` → `paper/main.pdf`, 18 pages, zero warnings, zero
      overfull boxes, zero undefined references.
- [x] No generated log/aux files kept in the folder (build keeps only `main.pdf`).
- [x] Public-site paper page `docs/papers/agent-payment-escrow.html`, hub card/stat and
      `docs/` publication: `python3 platform/publish_study.py --id S25` → published,
      `docs/validate_site.py --strict` 0 errors / 0 warnings, nav dropdown synced to 26
      entries on every page.

## Independent verification
- [x] First-round third-party independent adversarial verification (rule 5): completed
      2026-12-23 by a separate agent in an isolated copy — **6.0/10, conditional hold**
      (C-1 fatal; M-1..M-6 major; m-1..m-5 minor); all gates PASS; tamper detection
      17/20 (misses T05, T06, T20 closed by the new regression tests).
- [x] Second-round independent re-audit of the revised package (rule 5): completed
      2026-12-23 by a separate independent verification agent in an isolated copy —
      **9.2/10, publishable** (0 critical, 0 major, 0 unresolved Round 1 defects; all 12
      Round 1 defects confirmed resolved; gates PASS; tamper detection 19/21, 20/21
      with the ZIP gate; independent re-derivation 100%); new minor items R2-N1 and
      R2-N2 recorded in `independent_verification_report.md` (Round 2 append).
- [x] R2-N1 closed: Proposition 2(c)(ii) prints $a=\min\{1,H_p/(2k)\}$ and
      $J=\frac{k}{2}a^2+H(1-a)$ (with the $H_p\le 2k$ and $2k<H_p\le H_{\rm col}$
      branches), appendix proof summary, Korean summary, README and RESEARCH_INDEX P2
      synced; `verify_theory.py` corner checks ($\theta>k/2$, $H_p=250,300$, care 1,
      $J=50$; 1536 → 1540 checks) and regression test added.
- [x] R2-N2 closed: the status-block regression test slices `manuscript_kr.md` before
      the first `## ` heading, asserts the Round 2 phrases (9.2/10, publishable,
      R2-N1, R2-N2) and adds the A15-style top-block mutation control; G2 status regex
      also recognises a score token (9.2/10).
- [ ] Third-round independent re-audit of this closing revision (rule 5): **not run** —
      a further independent re-audit of the R2-N1/R2-N2 closing revision has not been
      performed.
- [x] Deterministic replay before handover: two forced runs, merged JSON SHA-256
      identical, `--check` 0 provenance problems.

## Privacy and package hygiene
- [x] Personal-data / internal-path scan 0 hits in text, PDF text and ZIP entries (G4).
- [x] Author credit `TechforHuman (@NewtechforLife)` · `Independent Researcher`.
- [x] ZIP rebuilt after final edits; entry bytes equal folder files; `zipfile.testzip()`
      `None` (ZIP byte-identity gate 0 issues).
- [x] No `__pycache__`, `.pytest_cache`, LaTeX logs or third-party full texts in the ZIP
      (`src/build_package.py` excludes them; gate reopens the ZIP and checks).

## Write-back (the loop)
- [x] `knowledge/LESSONS_LEARNED.md`: cross-study lessons selected (asymmetric
      single-entry participation; direction/inequality prose regression pins; table rows
      that mix an invalid interior solution with an "active" flag; interior-formula vs
      equilibrium care in simulation/figures); one-off typos and numbers fixed only here.
- [x] `knowledge/RESEARCH_INDEX.json` updated with the `S25` entry: Round 1 result
      (6.0/10, conditional hold), the 12 fixes, Round 2 re-audit (9.2/10, publishable,
      R2-N1/R2-N2 closed), new merged SHA and gate counts (1540 verification checks,
      48 tests), third-round re-audit not run.
- [x] Closing revision published to `docs/` (`publish_study.py --id S25`, site
      validator strict 0 errors / 0 warnings) and committed to `main`.

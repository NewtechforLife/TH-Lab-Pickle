# AUDIT_CHECKLIST.md — release checklist for Study 24 (`S24`)

Status: **Round 1 independent verification completed (8.0/10, conditional hold: 1 major M-1, 12 minor m-1..m-12); all 13 defects fixed (see `audit_response.md`). Round 2 independent re-audit of the revised package completed (9.2/10, publishable: 0 fatal, 0 major, 0 unresolved; 4 new minor items N-1, N-2, N-3, N-4 closed in this closing revision). A third-round re-audit, human peer review and real firm data are not run.**
Tick = done and evidenced; `[waived]` = deliberately not done in this local-complete run with
the reason written out. The same rules are in `AGENTS.md` (§1) and in
`knowledge/LESSONS_LEARNED.md`.

## Before starting
- [x] Read `knowledge/RESEARCH_INDEX.json`, `knowledge/LESSONS_LEARNED.md` (L-01..L-152) and
      `knowledge/METHODS_AND_TOOLS.md`; the question is the open gap "AI deployment race and
      shared safety standards" and extends the alignment/game-theory line (Studies 2, 12, 18).
- [x] `README.md` and `README.ko.md` filled: one-sentence question, artefacts, validation
      table, reproduce, limitations; real-world value and impact (rule 11) stated.
- [x] `manuscript_kr.md` in the user's report format: 1. 연구주제 / 2. 연구목적 / 3. 결론
      (plain language, no formulas); status honestly states Round 1 independent verification
      8.0/10 · 13 defects fixed · Round 2 re-audit 9.2/10 publishable · N-1, N-2, N-3, N-4 closed ·
      third-round re-audit not run.

## Execution
- [x] Bibliography checked against the arXiv API (10 eprint entries) and the Crossref API
      (21 DOI entries); all authors, title, year, DOI/arXiv ID matched (31 entries,
      `results/bib_verification.json` verdict PASS, all cited).
- [x] No `@misc` arXiv entry without the arXiv API record; all 10 arXiv entries fetched from
      the API with the full author list.
- [x] Deterministic seeds; one resumable JSON per condition; `--merge` reproducible byte for
      byte (two `--force` runs, merged SHA-256 identical:
      `782c004df6b3dabfb6b86ce41ed0874f03a9473dfac13e02399def0c02d6a5e6`).
- [x] `code_sha256` uses the AST-normalized hash in `src/code_hash.py` (docstring/comment edits
      do not change it; semantic edits do); all parts carry code, condition and part hashes.
- [x] Unit tests for theoretical identities, update rules and boundary cases:
      `python3 -m pytest -q tests` → 54 passed (32 original + 4 code-hash tests + 14 Round 1
      audit regression tests + 4 Round 2 regression tests).
- [x] Benchmark values evaluated at both ends (gaps at both sides of every boundary; index
      normalisation checked at both benchmarks).
- [x] Prose definitions match the implementation (metrics, counts, domains).
- [x] Comparative statics: EVERY parameter appearing in a printed comparative-statics claim
      has a central finite-difference sign check (`check_param_signs` in
      `src/verify_theory.py`; an omitted parameter is a FAIL); conditional signs located and
      sampled on both sides.
- [x] Interior optima: both sides of every boundary sampled (`both_sides`): collapse
      $R=4\beta H$, $\delta^{\star}$, $c=pL$, $c=p(L+F)$, $H_{NS},H_{ST},H_{TM},H_{MI}$,
      $H=k\bar m$, $x_i=\mu$, $G=0$, $T=0$, $q^{\star}=1$, $\theta\Delta D=A$, enforcement
      boundary.
- [x] SEED_STRIDE = 1000 > N_SEEDS = 30; registry test asserts pairwise disjoint replicate
      windows (L-149).
- [x] Printed proposition comparative-statics lists, boundary operators and domains asserted
      by regression tests that read `main.tex` (L-150); macros bound to the exact field and
      cross-checked against the generated tables (L-151); `verify_theory.py` contains no
      self-cancelling check or placeholder comparison (L-152, L-158); the G1 scan covers
      `src/*.py` as well as `tests/*.py` (audit m-11).
- [x] Round 2 minor items N-1, N-2, N-3, N-4 closed: N-1 enforcement-boundary tolerance literal
      `1e-10` pinned with an off-boundary negative control (relaxing to `1e9` fails the test);
      N-2 the fig3(a)-unique legend call `ax.legend(fontsize=7.0, loc="lower right")` is
      asserted (fig2 shares the plain `loc="lower right"` substring); N-3 P4(a) corner gap
      written as $1-\min\{1,\beta H_i/k_i\}$ (zero for $H_i/k_i\ge1/\beta$); N-4 appendix P3
      interior bound refined to each instrument's own $a_z<1$ (insurance $H<k/(1+\lambda)=86.96$).

## Number audit and build
- [x] `python3 src/check_numbers.py --json` → PASS, 0 mismatches (227 macros, 10 tables,
      4 figures, 18 formula claims, 17-page PDF; regeneration, claims, PDF text, macro-digit
      typos, prose numbers).
- [x] Static pre-gates G1–G4 report 0 findings (vacuous tests, manuscript status vs
      `RESEARCH_INDEX.json`, figures vs `make_figures.py`/`paper/figures`, privacy and
      absolute paths).
- [x] `tectonic -X compile main.tex` → `paper/main.pdf`, 17 pages, zero warnings, zero
      overfull boxes, zero undefined references.
- [x] No generated log/aux files kept in the folder (build keeps only `main.pdf`).
- [x] Public-site card/paper page/sitemap and `docs/validate_site.py`: bilingual paper page
      `docs/papers/ai-race-safety-standards.html`, PDF/ZIP/figures in `docs/assets/`,
      `validate_site.py` PAPERS registry + spot-check tokens, published with
      `python3 platform/publish_study.py --id S24`; `docs/validate_site.py --strict` passes.

## Independent verification
- [x] Round 1 (2026-12-23): third-party independent verification agent, isolated copy —
      **8.0/10, conditional hold**; 0 fatal, 1 major (M-1), 12 minor (m-1..m-12). Report kept
      unmodified in `independent_verification_report.md`; item-by-item response in
      `audit_response.md`.
- [x] All 13 defects (M-1, m-1..m-12) fixed and re-verified; 14 audit regression
      tests added (`tests/test_race_safety.py`); generalizable items recorded as L-157..L-160.
- [x] Round 2 (2026-12-23): separate independent verification agent, isolated copy —
      **9.2/10, publishable**; 0 fatal, 0 major, 0 unresolved Round 1 defects; all 13 Round 1
      defects confirmed resolved; all gates PASS in the isolated copy; 22 tampering trials,
      20 detected; 4 new minor items N-1, N-2, N-3, N-4 (non-blocking). Report appended to
      `independent_verification_report.md` without touching the Round 1 text.
- [x] N-1, N-2, N-3, N-4 closed in this revision (`audit_response.md` §6); 4 Round 2 regression tests
      added (`tests/test_race_safety.py`).
- [waived] Third-round independent re-audit of the closing revision, human peer review and
      real firm data / field experiment: **not run** (rule 5 continuation and study scope).
- [x] Deterministic replay before handover: two forced runs, max abs difference 0.0,
      merged JSON SHA-256 identical.

## Privacy and package hygiene
- [x] Personal-data / internal-path scan 0 hits in text, PDF text and ZIP entries (G4).
- [x] Author credit `TechforHuman (@NewtechforLife)` · `Independent Researcher`.
- [x] ZIP rebuilt after final edits; entry bytes equal folder files; `zipfile.testzip()`
      `None` (ZIP byte-identity gate 0 issues).
- [x] No `__pycache__`, `.pytest_cache`, LaTeX logs or third-party full texts in the ZIP
      (`src/build_package.py` excludes them; gate reopens the ZIP and checks).

## Write-back (the loop)
- [x] `knowledge/LESSONS_LEARNED.md` extended with generalizable lessons found in this
      study (L-153..L-156 from the build; L-157..L-160 from the Round 1 audit response;
      L-161..L-162 from the Round 2 re-audit; one-off typos fixed only in this study's files).
- [x] `knowledge/RESEARCH_INDEX.json` updated with the `S24` entry (question, key numbers,
      limitations, validation, open gaps, artefacts, updated 2026-12-23, status "1차
      독립검증 8.0/10 · 결함 13건 수정 · Round 2 재감사 9.2/10 공개 가능 · N-1, N-2, N-3, N-4 마감").
- [x] `python3 platform/audit_repo.py` → **AUDIT PASS** (all study tests, index schema,
      static gates G1–G4, site validator, privacy/absolute-path scan 0 hits).
- [x] Commit `study(2026-12-ai-race-safety-standards): ...` and push `main`; GitHub Pages
      built; live home and Study 24 page checked (HTTP 200, HTML hygiene, screenshots in
      `evidence/th-lab-live/`).
- [x] `knowledge/RESEARCH_INDEX.json` "status" remains truthful (`measured`; Round 1 8.0/10
      and Round 2 9.2/10 publishable, N-1, N-2, N-3, N-4 closed, third-round re-audit not run).

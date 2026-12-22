# AUDIT_CHECKLIST.md — release checklist for Study 21 (published as Study 21 in TH-Lab-Pickle)

Tick every item or write the reason for the waiver. The same rules are in `AGENTS.md`
(§1) and the evidence behind each one is in `knowledge/LESSONS_LEARNED.md`.

## Before starting
- [x] Read `knowledge/RESEARCH_INDEX.json` and `knowledge/LESSONS_LEARNED.md`
- [x] Read `knowledge/METHODS_AND_TOOLS.md`; question is an open gap or extends a limitation
  (extends S11 hitl-fatigue-automation-bias from short-run approval fatigue to long-run
  deskilling, restoration and the error-transfer reversal threshold)
- [x] `README.md` and `README.ko.md` filled: one-sentence question, artefacts, validation
  table, reproduce, limitations, real-world value and beneficiaries (rule 11)

## Execution
- [x] Bibliography checked against publisher pages / arXiv API (all authors, title, year,
  DOI/arXiv) — `src/verify_bib.py` live run: 33/33 matched (27 arXiv, 6 Crossref/DOI)
- [x] Back up every `@misc` arXiv entry with the arXiv API record; no `@misc` with a
  partial author list (entries generated from the API record)
- [x] Deterministic seeds; one resumable JSON per condition; `--merge` reproducible byte
  for byte (two `--force` re-runs, merged JSON SHA-256
  `5061f6b39ec9a3cb92e1d7addd3d0ba7718cd931988bc6535bb7899073c1506f` identical)
- [x] Unit tests for every theoretical identity, update rule, index definition and boundary
  case (`python3 -m pytest -q tests` → 35 passed)
- [x] Benchmark values evaluated at both ends to catch index-direction mistakes
  (uniform vs flat-harm allocation equality, tiered ≤ uniform, a_c both sides, e_low /
  e_high both sides)
- [x] Prose definitions match the implementation (metrics, exception lists, counts derived
  from the results JSON by `src/build_tables.py`)
- [x] Comparative statics: EVERY parameter appearing in a proposition has a
  finite-difference sign check (`check_param_signs` in `src/verify_theory.py`: P1 four
  parameters, P2 seven, P3 five + five + nine, P4 via dR/dB and dR/dh_i and dx_i/dB,
  P5 two + six + nine; an omitted parameter fails the group)
- [x] Interior optimum: BOTH sides of every boundary sampled (`both_sides` in
  `src/verify_theory.py`: a_c, s0, e_low, e_high, the feasibility boundaries
  τ = e(1−v1)^k and τ = e(1−v(s0))^k, the activation budgets B1–B3, the dual-review cost
  switch, the cap r = 1 − q_safe(k))

## Number audit and build
- [x] `python3 src/check_numbers.py --json` → PASS, 0 mismatches (regeneration, claims,
  PDF text, prose numbers, macro-digit typos, formula claims 18/18, table/figure coverage
  10/10 and 4/4, bibliography gate, part provenance)
- [x] `python3 src/check_numbers.py --json` static pre-gates G1–G4 report 0 findings
- [x] `tectonic -X compile paper/main.tex` with zero Overfull boxes and no undefined
  references (18-page PDF, only the environment's Fontconfig note)
- [x] No generated log/aux files committed; engine named correctly (Tectonic)
- [x] Numbers on the public site spot-checked in `docs/validate_site.py` — PASS (0 errors, 0 warnings); published to the site as Study 21 (`docs/papers/ai-deskilling-error-transfer.html`) with `platform/publish_study.py --id S21`

## Independent verification
- [x] Third-party adversarial verification report received (`independent_verification_report.md`,
  2026-12-22): 1 fatal (C1), 2 major (M1, M2), 7 minor (m1–m7) defects — all fixed and
  recorded item by item in `audit_response.md`; the report itself is preserved unchanged
- [x] Independent re-verification (Round 2) of the revised release by a separate agent —
  **run 2026-12-22**: 9.1/10, 0 fatal, 0 major, existing m1–m7 all resolved, 2 new minor
  documentation items (N1 increase count, N2 stale Korean conclusion sentence) — both
  closed and the Round 2 status (N5) synced across all documents and the index
- [ ] Third re-audit of the N1–N2–N5 closing revision by a separate agent — **not run**
- [ ] Human peer review and field experiment — **not run** (stated in README, manuscript
  and index)
- [x] Every fatal/major/minor defect fixed and recorded; generalisable lessons appended to
  `knowledge/LESSONS_LEARNED.md` (L-137 onwards); one-off wording typos not recorded
- [x] Deterministic replay diff recorded (two `--force` re-runs, max abs difference 0,
  merged JSON hash unchanged)
- [x] Regression checks added to `src/verify_theory.py`: finite-difference check of the
  intermediate partials of K (M1) and the τ counterexample with
  e(1−v1)^k ≤ τ < e(1−v(s0))^k (M2)

## Privacy and package hygiene
- [x] Personal-data / internal-path scan 0 hits in text, PDF text and ZIP entries
  (`python3 platform/audit_repo.py`)
- [x] Author credit `TechforHuman (@NewtechforLife)` · `Independent Researcher`
- [x] ZIP rebuilt after final fixes; entry bytes equal folder files; `zipfile.testzip() is None`
- [x] No `__pycache__`, `.pytest_cache`, LaTeX logs or third-party full texts committed

## Publishing and write-back (the loop)
- [x] Site: card, paper page (Scholar meta, bilingual parity), assets, sitemap — **published**:
  `docs/papers/ai-deskilling-error-transfer.html`, hub card, stat, summary sentence,
  verification-status rows, nav, cite button, footer links and sitemap entry added;
  `docs/validate_site.py --strict` 0 errors and 0 warnings
- [x] `knowledge/LESSONS_LEARNED.md` gains generated reusable lessons (next `L-` ids
  L-130, L-131 from the build; L-137 onwards from the independent-verification fix round;
  generalizable only)
- [x] `knowledge/RESEARCH_INDEX.json` updated (entry S21 with key numbers, limitations,
  validation measured/not_run/estimate, open gaps, artefacts, updated)
- [x] `python3 platform/audit_repo.py` → PASS (root pytest included)
- [x] Commit with prefix `study(<slug>): ...` and push `main` — done; GitHub Pages
  `built` confirmed and live home and Study 21 page checked (HTTP 200, no raw `$`)

# AUDIT_CHECKLIST.md — release checklist for this study (Study 22, S22)

Tick every item or write the reason for the waiver. The same rules are in `AGENTS.md`
(§1) and the evidence behind each one is in `knowledge/LESSONS_LEARNED.md`.

## Before starting
- [x] Read `knowledge/RESEARCH_INDEX.json` and `knowledge/LESSONS_LEARNED.md`
- [x] Read `knowledge/METHODS_AND_TOOLS.md`; question is an open gap or extends a limitation
- [x] `README.md` and `README.ko.md` filled: one-sentence question, artefacts, validation table, reproduce, limitations

## Execution
- [x] Bibliography checked against publisher pages / arXiv API (all authors, title, year, DOI/arXiv)
- [x] Back up every `@misc` arXiv entry with the arXiv API record; no `@misc` with a partial author list
- [x] Deterministic seeds; one resumable JSON per condition; `--merge` reproducible byte for byte
- [x] Unit tests for every theoretical identity, update rule, index definition and boundary case (`python3 -m pytest -q tests` → 49 passed)
- [x] Benchmark values evaluated at both ends to catch index-direction mistakes
- [x] Prose definitions match the implementation (metrics, exception cell lists, counts)
- [x] Comparative statics: EVERY parameter appearing in a proposition has a finite-difference sign check (`check_param_signs` in `src/verify_theory.py`; an omitted parameter is a FAIL)
- [x] Interior optimum: sample BOTH sides of the boundary condition (`both_sides` in `src/verify_theory.py`) — never only the baseline side

## Number audit and build
- [x] `python3 src/check_numbers.py --json` → PASS, 0 mismatches (regeneration, claims, PDF text, macro-digit typos)
- [x] `python3 src/check_numbers.py --json` static pre-gates G1–G4 report 0 findings (vacuous tests, manuscript status vs `RESEARCH_INDEX.json`, figures vs `make_figures.py`/`paper/figures`, privacy and absolute paths)
- [x] `tectonic -X compile paper/main.tex` with zero Overfull boxes and no undefined references, zero warnings (17-page PDF)
- [x] No generated log/aux files committed; engine named correctly (Tectonic)
- [x] Numbers on the public site spot-checked in `docs/validate_site.py` — Study 22 registered in `PAPERS` with a spot-check list (key numbers, audit scores, SHA prefix, 125 ZIP entries) and `python3 docs/validate_site.py --strict` reports 0 errors, 0 warnings

## Independent verification
- [x] Third-party agent re-runs the package in an isolated copy — Round 1 completed 2026-12-22 by a separate independent agent (`independent_verification_report.md`, kept unmodified): 8.0/10, conditional hold, 1 major (M-1) and 5 minor (m-1..m-5), all six fixed and re-verified (`audit_response.md`). Round 2 re-audit by a separate independent agent (2026-12-23): **9.4/10, publicly releasable** — 0 critical, 0 major, 0 unresolved, all previous minor items resolved, new minor items N-1 and N-2 closed in the closing revision (`audit_response.md` §8). A third re-audit of the N-1–N-2 closing revision was not run
- [x] Adversarial review of maths, code, bibliography, index definitions, prose vs code — rounds 1 and 2 completed; author-side independent-route checks in `src/verify_theory.py` and `src/formula_claims.py` recorded
- [x] Every fatal/major/minor defect fixed and recorded in `knowledge/LESSONS_LEARNED.md` — M-1, m-1..m-5, N-1 and N-2 fixed and recorded in `audit_response.md`; generalizable lessons L-145–L-147 added
- [x] Deterministic replay diff recorded: `--force` twice → merged JSON byte-identical (SHA-256 `b71a92e2d62ce580796a6911e7f4c88cf9f6c2f98db4e4ed54287c5b5e3fe9e9`; code hash after the N-1 docstring fix `bfcff001…ba1a98f`)

## Privacy and package hygiene
- [x] Personal-data / internal-path scan 0 hits in text, PDF text and ZIP entries (`python3 platform/audit_repo.py`)
- [x] Author credit `TechforHuman (@NewtechforLife)` · `Independent Researcher`
- [x] ZIP rebuilt after final fixes; entry bytes equal folder files; `zipfile.testzip() is None`; `src/check_numbers.py` ZIP gate 0 issues
- [x] No `__pycache__`, `.pytest_cache`, LaTeX logs or third-party full texts committed (also excluded from ZIP)

## Publishing and write-back (the loop)
- [x] Site: card, paper page (Scholar meta, bilingual parity), assets, sitemap; `python3 docs/validate_site.py --strict` — published via `platform/publish_study.py --id S22 --nav-ko "피싱 냉각" --nav-en "Phishing" --footer-label "Phishing"`; hub card/summary/status rows and `docs/papers/ai-phishing-cooling-defense.html` written; 0 errors, 0 warnings
- [x] `knowledge/LESSONS_LEARNED.md` gains at least one new lesson (round-1 audit response added L-145–L-146; round-2 closure added L-147; next `L-` id: L-148)
- [x] `knowledge/RESEARCH_INDEX.json` updated (entry S22, key numbers, limitations, validation, open gaps, artefacts, updated)
- [x] `python3 platform/audit_repo.py` → PASS (run before commit; see final report)
- [x] Commit with prefix `study(<slug>): ...` and push `main` — Study 22 closing commit pushed to NewtechforLife/TH-Lab-Pickle `main` and GitHub Pages verified live

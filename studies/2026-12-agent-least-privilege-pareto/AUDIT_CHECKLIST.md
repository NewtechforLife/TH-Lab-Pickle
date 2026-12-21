# AUDIT_CHECKLIST.md — release checklist for Study 19 (agent-least-privilege-pareto)

Tick every item or write the reason for the waiver. The same rules are in `AGENTS.md`
(§1) and the evidence behind each one is in `knowledge/LESSONS_LEARNED.md`.

## Before starting
- [x] Read `knowledge/RESEARCH_INDEX.json` and `knowledge/LESSONS_LEARNED.md`
- [x] Read `knowledge/METHODS_AND_TOOLS.md`; question is an open gap (least-privilege permission allocation for agents was not studied in S1–S18)
- [x] `README.md` and `README.ko.md` filled: one-sentence question, artefacts, validation table, reproduce, limitations
- [x] Rule 11 value and impact rationale stated in the proposal, README and manuscript introduction/decisions section

## Execution
- [x] Bibliography checked against publisher pages / arXiv and Crossref APIs (all authors, title, year, DOI/arXiv): 27 entries, 27 matched, 27 cited
- [x] No `@misc` arXiv entry with a partial author list (all authors from the API)
- [x] Deterministic seeds; one resumable JSON per condition; `--merge` reproduces the merged JSON byte for byte (SHA-256 `423b0b9d496bfdb3395d837c41b5a3d7381e2a27256a24d15924531cbd692b5a`)
- [x] Unit tests for every theoretical identity, boundary case and index definition (`python3 -m pytest -q tests`: 35 passed, including provenance tamper checks)
- [x] Benchmarks evaluated at both ends (blanket vs tiered at both endpoints; zero/interior/capped KKT states; subcritical/supercritical branching; R=1 threshold both sides)
- [x] Prose definitions match the implementation (metrics, exception cells, counts) — read against generated tables

## Number audit and build
- [x] `python3 src/check_numbers.py --json` → PASS, 0 mismatches (108 macros, 9 tables, 22 formula claims, 0 prose-number mismatches)
- [x] `python3 src/check_numbers.py --json` static pre-gates G1–G4 report 0 findings (vacuous tests, manuscript status vs `RESEARCH_INDEX.json`, figures vs `make_figures.py`/`paper/figures`, privacy and absolute paths)
- [x] `tectonic -X compile paper/main.tex` with zero warnings, no Overfull boxes, no undefined references (14 pages)
- [x] No generated log/aux files kept; engine named correctly (Tectonic)
- [x] Numbers on the public site spot-checked in `docs/validate_site.py` — 2026-12-22: `docs/validate_site.py --strict` 0 errors / 0 warnings after `platform/publish_study.py --id S19`; Study 19 spot-check numbers added to `docs/validate_site.py`

## Independent verification
- [x] Third-party agent re-runs the package in an isolated copy — **Round 1 done 2026-12-21**: 8.5/10 (0 fatal, 2 major, 5 minor); **Round 2 independent re-audit of the revision by a separate agent (2026-12-21)**: 9.5/10 (0 fatal, 0 major, 1 new minor n1, public release possible); report `independent_verification_report.md`
- [x] Adversarial review of maths, code, bibliography, index definitions, prose vs code — done by the independent agents (49 conditions replayed byte-identically, tampering probes, 0 falsification; Round 2 isolation re-run without the private pattern file, G2/G4 tampering all detected)
- [x] Every fatal/major/minor defect from the third-party audit fixed and recorded — Round 1: M1, M2, m1–m5 fixed (evidence in `audit_response.md`); Round 2: n1 (Table 5 caption thresholds qualified by the baseline α = 0.05) fixed after the re-audit; **a third-round re-audit of the n1 fix has not been run and human peer review is still absent**
- [x] Deterministic replay diff recorded (two forced runs byte-identical; merged JSON SHA-256 `423b0b9d496bfdb3395d837c41b5a3d7381e2a27256a24d15924531cbd692b5a`)

## Privacy and package hygiene
- [x] Personal-data / internal-path scan 0 hits in text, PDF text and ZIP entries (owner-specific literals were removed from public scripts in M1; the gate reads them from the gitignored `.thlab_private_patterns.txt` only on the author's machine)
- [x] Author credit `TechforHuman (@NewtechforLife)` · `Independent Researcher`
- [x] ZIP rebuilt after final fixes; entry bytes equal folder files; `zipfile.testzip() is None`
- [x] No `__pycache__`, `.pytest_cache`, LaTeX logs committed in the package

## Publishing and write-back (the loop)
- [x] Site: card, paper page, assets, sitemap — published 2026-12-22 with `platform/publish_study.py --id S19` (bilingual `docs/papers/agent-least-privilege-pareto.html`, hub card and counts, sitemap entry, PDF, 94-entry ZIP, four figures); `docs/validate_site.py --strict` 0 errors / 0 warnings
- [x] `knowledge/LESSONS_LEARNED.md` gains new lessons (L-127, L-128, L-129, L-130)
- [x] `knowledge/RESEARCH_INDEX.json` updated (S19 entry: key numbers, limitations, validation — Round 1 8.5/10 and Round 2 re-audit 9.5/10 with n1 fixed — open gaps, artefacts, updated)
- [x] `python3 platform/audit_repo.py` → PASS (root pytest including `test_publish_study_all_entries_up_to_date`; privacy scan 0 hits)
- [x] Commit with prefix `study(<slug>): ...` and push `main` — 2026-12-22 after user approval (card option 1)

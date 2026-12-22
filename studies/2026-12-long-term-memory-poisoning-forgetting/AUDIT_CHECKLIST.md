# AUDIT_CHECKLIST.md — release checklist for Study 20

Tick every item or write the reason for the waiver. The same rules are in `AGENTS.md`
(§1) and the evidence behind each one is in `knowledge/LESSONS_LEARNED.md`.

**Status (2026-12-22)**: first independent verification (7.8/10: 0 fatal, 2 major M1–M2,
7 minor m1–m7) — all defects fixed (`audit_response.md`); second independent re-audit by a
separate independent agent (2026-12-22) — **9.0/10, 0 fatal, 0 major, 0 unresolved,
public release possible**, with one new minor item (N1: stale sentence in
`manuscript_kr.md` §3) now fixed. Third re-audit of the N1 fix, human peer review and a
real-assistant experiment not run. Published as Study 20 in TH-Lab-Pickle.

## Before starting
- [x] Read `knowledge/RESEARCH_INDEX.json` and `knowledge/LESSONS_LEARNED.md`
- [x] Read `knowledge/METHODS_AND_TOOLS.md`; question is an open gap or extends a limitation
- [x] `README.md` and `README.ko.md` filled: one-sentence question, artefacts, validation table, reproduce, limitations

## Execution
- [x] Bibliography checked against publisher pages / arXiv API (all authors, title, year, DOI/arXiv)
- [x] Back up every `@misc` arXiv entry with the arXiv API record; no `@misc` with a partial author list
- [x] Deterministic seeds; one resumable JSON per condition; `--merge` reproducible byte for byte
- [x] Unit tests for every theoretical identity, update rule, index definition and boundary case (`python3 -m pytest -q tests`: 34 passed)
- [x] Benchmark values evaluated at both ends to catch index-direction mistakes
- [x] Prose definitions match the implementation (metrics, exception cell lists, counts)

## Number audit and build
- [x] `python3 src/check_numbers.py --json` → PASS, 0 mismatches (regeneration, claims, PDF text, macro-digit typos)
- [x] `python3 src/check_numbers.py --json` static pre-gates G1–G4 report 0 findings (vacuous tests, manuscript status vs `RESEARCH_INDEX.json`, figures vs `make_figures.py`/`paper/figures`, privacy and absolute paths) — static pre-gates run before in-place regeneration so G3 sees tampered figures (m6); figures are mirrored to `paper/figures/`, which the self-contained gate also compares
- [x] `tectonic -X compile paper/main.tex` with zero Overfull boxes and no undefined references (BibTeX warnings 0 after adding the two missing publisher fields)
- [x] No generated log/aux files committed; engine named correctly (Tectonic)
- [x] Numbers on the public site spot-checked in `docs/validate_site.py` — DONE: paper page `papers/long-term-memory-poisoning-forgetting.html` published with Study 20; `python3 docs/validate_site.py --strict` → 0 errors / 0 warnings (including the HTML syntax-hygiene checks: no literal `\"`, no nested `<sub>`/`<sup>`, no raw `$`)

## Independent verification
- [x] Third-party agent re-runs the package in an isolated copy (tests, audit, compile, saved-seed replay) — DONE: first independent verification, 2026-12-22, 7.8/10 (0 fatal, 2 major M1–M2, 7 minor m1–m7); see `independent_verification_report.md` and `audit_response.md`
- [x] Adversarial review of maths, code, bibliography, index definitions, prose vs code — DONE for the pre-fix release in the same report (defects M1–M2, m1–m7)
- [x] Every fatal/major/minor defect fixed and recorded in `knowledge/LESSONS_LEARNED.md` — M1–M2, m1–m7 fixed and recorded in `audit_response.md`; generalizable lessons L-133 and L-134 added and L-130 extended
- [x] Second independent re-audit of the fixed release — DONE: Round 2 by a separate independent agent, 2026-12-22, **9.0/10** (0 fatal, 0 major, 0 unresolved, public release possible; all M1–M2, m1–m7 confirmed fixed; one new minor N1). N1 fixed in `manuscript_kr.md` §3 and the Round 2 status synced across the study documents, `paper/main.tex` and `RESEARCH_INDEX.json` S20. A third re-audit of the N1 fix was not run (reserved for another independent agent)
- [x] Deterministic replay diff recorded (`--force` re-run twice, merged JSON byte-identical, SHA-256 `1e4c1898908409225f000d9168b058f82b66c11570c2791ef605e5327c22f416`, max abs difference 0.0 by construction)

## Privacy and package hygiene
- [x] Personal-data / internal-path scan 0 hits in text, PDF text and ZIP entries
- [x] Author credit `TechforHuman (@NewtechforLife)` · `Independent Researcher`
- [x] ZIP rebuilt after final fixes; entry bytes equal folder files; `zipfile.testzip() is None`; includes `independent_verification_report.md` and `audit_response.md`
- [x] No `__pycache__`, `.pytest_cache`, LaTeX logs or third-party full texts committed

## Publishing and write-back (the loop)
- [x] Site: card, paper page (Scholar meta, bilingual parity), assets, sitemap; `python3 docs/validate_site.py --strict` 0 errors / 0 warnings — DONE: `platform/publish_study.py --id S20` published `papers/long-term-memory-poisoning-forgetting.html`, hub card, headline stat, verification rows, nav, cite button and footer links
- [x] `knowledge/LESSONS_LEARNED.md` gains at least one new lesson (L-131, L-132 from author-side work; L-133, L-134 and the L-130 extension from the first independent verification)
- [x] `knowledge/RESEARCH_INDEX.json` updated (entry, key numbers, limitations, validation, open gaps, artefacts, updated)
- [x] `python3 platform/audit_repo.py` → PASS (root pytest 25 passed, study tests 34 passed, INDEX schema and docs strict validator OK, G1–G4 0 findings, privacy/path scan 0 hits)
- [x] Commit with prefix `study(<slug>): ...` and push `main` — DONE in the Study 20 release commit; GitHub Pages build confirmed `built`

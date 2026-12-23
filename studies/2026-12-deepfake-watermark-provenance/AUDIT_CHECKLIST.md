# AUDIT_CHECKLIST.md — release checklist for this study (Study 23, S23)

Tick every item or write the reason for the waiver. The same rules are in `AGENTS.md`
(§1) and the evidence behind each one is in `knowledge/LESSONS_LEARNED.md`.

## Before starting
- [x] Read `knowledge/RESEARCH_INDEX.json` and `knowledge/LESSONS_LEARNED.md`
- [x] Read `knowledge/METHODS_AND_TOOLS.md`; question is an open gap or extends a limitation (no prior study on watermarking / provenance thresholds)
- [x] `README.md` and `README.ko.md` filled: one-sentence question, artefacts, validation table, reproduce, limitations

## Execution
- [x] Bibliography checked against publisher pages / arXiv API (all authors, title, year, DOI/arXiv) — 45 entries (40 arXiv, 5 DOI), all matched live, all cited
- [x] Back up every `@misc` arXiv entry with the arXiv API record; no `@misc` with a partial author list (all 40 generated from the arXiv API metadata)
- [x] Deterministic seeds; one resumable JSON per condition; `--merge` reproducible byte for byte (`--force` twice → SHA-256 `7a2ad6b045f7e73861ea5dbf21c77d4919858e40f2e833345f076658782334da`); condition seeds spaced by `SEED_STRIDE = 1000` so replicate streams do not overlap (audit m-8)
- [x] Unit tests for every theoretical identity, update rule, index definition and boundary case (`python3 -m pytest -q tests` → 53 passed, incl. 16 audit regression tests and 4 Round 2 regression tests)
- [x] Benchmark values evaluated at both ends to catch index-direction mistakes (boundary both-sides checks in `src/verify_theory.py`)
- [x] Prose definitions match the implementation (metrics, exception cell lists, counts)
- [x] Comparative statics: EVERY parameter appearing in a proposition has a finite-difference sign check (`check_param_signs` in `src/verify_theory.py`; an omitted parameter is a FAIL) — including the conditional signs in $s$ (P1), $\rho$ and $p$ (P3), and $b$ (P4(b))
- [x] Interior optimum: sample BOTH sides of the boundary condition (`both_sides` in `src/verify_theory.py`) — $t^{\star}=s$, $\pi_c$, $\sigma_c$, $\pi_u$, $\pi_c^{\rm cred}$, adoption boundary $C(\beta^{\star})=H$, quality cap $\beta_q=\beta^{\star}$ and $\beta_q=\beta_{\min}$, rho and p sign boundaries, consistency boundary, $d+\phi=1$, cap boundary $S_0=A_{\rm cap}$, $a_{\min}$, $a_{\rm bad}$, $a_{\rm switch}$

## Number audit and build
- [x] `python3 src/check_numbers.py --json` → PASS, 0 mismatches (regeneration, claims, PDF text, macro-digit typos, prose numbers, formula claims)
- [x] `python3 src/check_numbers.py --json` static pre-gates G1–G4 report 0 findings (vacuous tests, manuscript status vs `RESEARCH_INDEX.json`, figures vs `make_figures.py`/`paper/figures`, privacy and absolute paths)
- [x] `tectonic -X compile paper/main.tex` with zero Overfull boxes and no undefined references, zero warnings (17-page PDF) — `main.log`/`main.blg` removed afterwards
- [x] No generated log/aux files committed; engine named correctly (Tectonic)
- [x] Numbers on the public site spot-checked in `docs/validate_site.py` — published 2026-12-23 via `platform/publish_study.py --id S23`; `docs/validate_site.py --strict` reports 0 errors / 0 warnings

## Independent verification
- [x] First-round third-party independent adversarial verification (2026-12-23, separate independent verification agent, isolated copy): score **7.0/10**, **conditional hold** (0 fatal, 4 major M-1..M-4, 12 minor m-1..m-12); report preserved unmodified as `independent_verification_report.md` (Round 1 body follows; the Round 2 section was appended below it by the Round 2 verifier)
- [x] Every fatal/major/minor defect fixed and recorded: all 16 defects fixed (`paper/main.tex`, `manuscript_kr.md`, `src/theory.py`, `src/build_tables.py`, `src/verify_theory.py`, `src/make_figures.py`, `src/experiments.py`, `knowledge/RESEARCH_INDEX.json`) and logged in `audit_response.md` with 16 regression tests (33 → 49)
- [x] Second-round independent re-audit (2026-12-23, separate independent verification agent, isolated copy): score **9.4/10**, **publishable** (0 fatal, 0 major, 0 unresolved Round 1 defects; new minor N-1, N-2 and residual minor R-1); 18/18 tamper tests detected; appended to `independent_verification_report.md`
- [x] Round 2 closing and status sync (O-1): N-1 lesson range → `L-149–L-152` with the macro-wiring topic added; N-2 Proposition 2 boundary point `π=1/(1+d)` (derivative 0, `σ_c=1`) printed in `paper/main.tex`, `manuscript_kr.md` and `src/theory.py`; R-1 docstring `≤` / "at or below" unified with Proposition 2; Round 2 9.4/10 status synced in `paper/main.tex`, `README.md`, `README.ko.md`, `manuscript_kr.md`, `AUDIT_CHECKLIST.md`, `audit_response.md` and `knowledge/RESEARCH_INDEX.json` S23; 4 Round 2 regression tests added (49 → 53); `src/theory.py` docstring change altered `code_sha256` so all 108 parts were re-run (`--force` twice → merged JSON SHA-256 `7a2ad6b045f7e73861ea5dbf21c77d4919858e40f2e833345f076658782334da`, updated because `code_sha256` is part of the results JSON; measured values and max deviations unchanged; `--check` 0 problems)
- [ ] Third-round independent re-audit of this wording-only closing revision — NOT RUN (rule 5 recommendation; the second-round re-audit covered the revised package before this closing)
- [x] Deterministic replay diff recorded: `--force` twice → merged JSON byte-identical (SHA-256 `7a2ad6b045f7e73861ea5dbf21c77d4919858e40f2e833345f076658782334da`)

## Privacy and package hygiene
- [x] Personal-data / internal-path scan 0 hits in text, PDF text and ZIP entries (`python3 platform/audit_repo.py`)
- [x] Author credit `TechforHuman (@NewtechforLife)` · `Independent Researcher`
- [x] ZIP rebuilt after final fixes; entry bytes equal folder files; `zipfile.testzip() is None`; `src/check_numbers.py` ZIP gate 0 issues
- [x] No `__pycache__`, `.pytest_cache`, LaTeX logs or third-party full texts committed (also excluded from ZIP)

## Publishing and write-back (the loop)
- [x] Site publication (`docs/`) — 2026-12-23 via `python3 platform/publish_study.py --id S23 --hub-topic-ko "딥페이크 워터마크·출처 인증 임계" --hub-topic-en "deepfake watermark provenance thresholds"` (paper page `docs/papers/deepfake-watermark-provenance.html`, hub card and prose sync); `docs/validate_site.py --strict` 0 errors / 0 warnings
- [x] `knowledge/LESSONS_LEARNED.md` — added L-148 (platform workflow trap: an index entry that runs ahead of `docs/` makes the root hub-sync tests fail until publication) and, after the first-round audit, L-149–L-152 (non-overlapping replicate seed windows; printed proposition signs/boundary words and vacuous verifier identities; macro field wiring). The author-side modelling defects found during construction (mis-signed KKT multiplier, a $Z$ formula with the wrong power of $(1-\pi)$, a cross-tier sign, and the conditional sign boundary in $\rho$) were caught by the author's own verification before release and were one-off, so they were fixed in the study only
- [x] `knowledge/RESEARCH_INDEX.json` updated (entry S23: key numbers, limitations, validation incl. Round 1 audit 7.0/10 and Round 2 re-audit 9.4/10 publishable with N-1, N-2, R-1 closed, open gaps, artefacts incl. `independent_verification_report.md` and `audit_response.md`, updated)
- [x] `python3 platform/audit_repo.py` → AUDIT PASS (study tests 53/53, index schema, G1–G5 0 findings, site validator, privacy 0 hits); root `tests/test_platform.py` hub-sync tests pass after publication
- [x] Commit with prefix `study(deepfake-watermark-provenance): ...` and push to `main` (2026-12-23)

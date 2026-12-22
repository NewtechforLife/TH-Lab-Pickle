English | [한국어](README.ko.md)

# 2026-12 — The helper that erodes the checker: human deskilling, restoration and the error-transfer reversal threshold under high-risk AI assistance

**Research question (one sentence)**: When does long-run reliance on high-accuracy AI
assistance erode the human skill needed to catch rare severe AI errors far enough that
the assisted team is worse than an unassisted human, and what minimum review-and-practice
protocol and risk-tiered allocation keep skill and error inside a safety floor?

- Author: TechforHuman (@NewtechforLife) · Independent Researcher
- Study ID: `S21` · Study folder: `studies/2026-12-ai-deskilling-error-transfer/`
- Status: published as Study 21 in TH-Lab-Pickle (`docs/papers/ai-deskilling-error-transfer.html`);
  a first independent third-party adversarial verification (Round 1: 6.5/10, one fatal, two
  major and seven minor findings) was answered in `audit_response.md`, and a separate
  independent agent's Round 2 re-audit of the revision scored 9.1/10 (0 fatal, 0 major;
  new minor items N1 and N2 closed). A third re-audit of the N1–N2–N5 closing revision,
  human peer review and a real-workflow or LLM experiment have not been run — see the
  validation table

## What is inside

| Path | Role |
|---|---|
| `paper/main.tex`, `paper/main.pdf` | 18-page English manuscript (5 propositions, 4 figures, 10 generated tables) |
| `paper/macros.tex`, `paper/tables/*.tex` | generated macros (134) and tables (10) |
| `paper/refs.bib` | 33 references (27 arXiv eprints, 6 DOI), all verified live against arXiv/Crossref |
| `src/theory.py` | closed-form theory: P1 skill dynamics, P2 error-transfer reversal, P3 restoration protocol, P4 KKT tier allocation, P5 transient and reliance ceiling |
| `src/env_deskill.py` | environment A (PCG64): skill-lifecycle simulator (P1, P3a, P5a) |
| `src/env_team.py` | environment B (MT19937): discrete team-decision and tier-harm simulator (P2, P3b, P4, P5b) |
| `src/experiments.py` | 96-condition registry, per-condition part JSON, provenance hashes, `--merge` / `--force` / `--check` |
| `src/verify_theory.py` | 12 independent-route verification groups, 3867 checks (incl. full finite-difference comparative statics and both-sides boundary checks) |
| `src/formula_claims.py` | 18 statement-level checks of the printed display formulas |
| `src/verify_bib.py` | live arXiv/Crossref bibliography verification |
| `src/build_tables.py` | results JSON → macros, tables, `results/macro_claims.json` |
| `src/make_figures.py` | 4 deterministic figures (PNG + paper copies) |
| `src/check_numbers.py` | number audit + static pre-audit gates G1–G4 (exit 0 only on PASS) |
| `src/build_package.py` | builds `ai_deskilling_package.zip` |
| `tests/` | 35 pytest tests |
| `manuscript_kr.md` | Korean summary (research question / purpose / plain-language conclusion) |
| `independent_verification_report.md` | third-party adversarial independent verification report (2026-12-22): Round 1 6.5/10 (1 fatal, 2 major, 7 minor defects) and Round 2 re-audit 9.1/10 (0 fatal, 0 major; new minor items N1, N2) (kept unedited; not in the ZIP) |
| `audit_response.md` | item-by-item response to the report: C1, M1, M2 and m1–m7 resolved; Round 2 re-audit (9.1/10) reflected and N1–N2 closed, with gates and regression checks |
| `AUDIT_CHECKLIST.md` | release checklist with every box ticked or waived in writing |
| `results/` | merged results JSON, per-condition parts, verification records |

## Key results (baseline parameters, illustrative)

- **P1 skill dynamics**: s*(a) = 1 − (d+γa)/[λ(1−a)]; collapse threshold a_c = 0.6364;
  s0 = 0.8750; s*(0.40) = 0.5417, s*(0.50) = 0.3750, s*(0.60) = 0.1250; ρ = 0.76.
- **P2 error-transfer reversal**: e_low = 0.0222, e_high = 0.0696; at e = 0.03 the
  reversal threshold is a_rev = 0.520; E_T(0.40) = 0.015625 (0.78×q0),
  E_T(0.60) = 0.024375 (1.22×q0), E_T max = 0.0270; a_rev(e = 0.04) = 0.3778,
  a_rev(e = 0.05) = 0.2432, a_rev(e = 0.025) = 0.5942.
- **P3 restoration protocol**: q_max(0.60) = 0.3548, r_min(0.60) = 0.1129
  (r_min(0.70) = 0.3519, r_min(0.80) = 0.6739); v_req(1) = 0.6667, s_req(1) = 0.8095,
  r_req(1) = 0.7105; v_req(2) = 0.4226, s_req(2) = 0.4609, r_req(2) = 0.00;
  dual-review switching price c_k* = 0.7105; a 0.5% ceiling is infeasible with one review
  (e(1−v1) = 0.0060 > 0.005) and needs s_req(2) = 0.7025 with two.
- **P4 tiered allocation**: h = (100, 60, 30, 10), κ = 1.0, B = 4 → h_cut = 14.8833,
  x* = (1.9049, 1.3941, 0.7010, 0.0); R* = 54.6498 vs R_unif = 73.5759 (reduction ratio
  1.1497; baseline harm 200.0); shadow price κ h_cut = 14.8833; activation budgets
  B1 = 0.5108, B2 = 1.8971, B3 = 5.1930.
- **P5 transient and ceiling**: t_1/2 = 2.5257 rounds at a = 0.40; floor 0.50 reached in
  9 rounds from s_init = 0.10; a_max(0,1) = 0.1158, a_max(0,2) = 0.4530,
  a_max(0.2,2) = 0.5662, a_max(0.2,3) = 0.6712, a_max(0.2,4) = 0.7180; cap binds from
  r = 1 − q_safe(2) = 0.5470.
- **Verification**: 12 groups, 3867 checks, 0 failures, worst residual 1.6e-09.
- **Simulation**: 96 conditions × 30 seeds (16 P1, 20 P2, 13 P3a, 12 P3b, 12 P4, 11 P5a,
  12 P5b), 2000 bootstrap repetitions; maximum deviations: P1 0.00022, P2 0.00026
  (human-alone 0.00026), P3a 0.00020, P3b 0.00025, P4 0.0401 absolute / 0.00073 relative
  (uniform 0.0573), P5a 0.00009 with 0 crossing-round difference, P5b 0.00019.
- **Reproducibility**: merged JSON SHA-256
  `5061f6b39ec9a3cb92e1d7addd3d0ba7718cd931988bc6535bb7899073c1506f`, byte-identical on
  two consecutive `--force` re-runs; all 96 parts carry `code_sha256`,
  `condition_sha256` and `part_sha256`.
- **Audit**: 134 macros, 10 tables, 4 figures, 18 formula claims, 33/33 references matched
  and cited, 35 tests passed, 18-page PDF with zero Tectonic warnings, static pre-gates
  G1–G4 with 0 findings.

## Real-world value and who benefits (AGENTS.md rule 11)

The concrete mechanism is the skill lifecycle of a high-risk human–AI decision workflow:
reliance rate a, practice restoration λ, depreciation d, reliance erosion γ, catch
probability v(s) = v0 + (v1−v0)s, human-alone error q0, AI severe-error rate e, and
tier harms h_i. All of these can in principle be logged in a clinical, emergency-dispatch,
aviation or credit workflow. The closed forms turn them into actionable design numbers:
the maximum reliance before the assisted team is worse than a person alone (a_rev), the
minimum blind-practice fraction for a skill floor (r_min), the review count and skill a
team-error ceiling needs (s_req(k), r_req(k), switching price c_k*), the harm-optimal
allocation of scarce review capacity across risk tiers (x*, R*), and the recovery
half-life and reliance ceiling of a protocol (t_1/2, a_max(r,k)). The beneficiaries are
patient-safety and aviation safety officers, emergency-operations and financial-risk
managers, and the teams that set defaults for AI assistants in those settings, together
with the people who bear a rare severe error. The limits are stated next: the parameters
are illustrative, no real log or human rater was used, so the numbers are arithmetic of
the model, not estimates for a particular service.

## Validation status (as of 2026-12-22)

| Item | Status | Evidence |
|---|---|---|
| Closed-form theory (Propositions 1–5) | measured (author-side) | appendix proofs + `src/verify_theory.py`: 12 groups, 3867 checks, 0 failures, worst residual 1.6e-09 |
| Comparative statics for every proposition parameter | measured | `check_param_signs` finite-difference checks for 4/7/5+5+9/9 parameters; an omitted parameter fails |
| Boundary both-sides checks (a_c, s0, e_low, e_high, activation budgets, cost switch, cap, feasibility) | measured | `both_sides` in `verify_theory.py` |
| CPU simulation, environment A (PCG64) | measured | P1 (16), P3a (13), P5a (11) conditions × 30 seeds |
| CPU simulation, environment B (MT19937) | measured | P2 (20), P3b (12), P4 (12), P5b (12) conditions × 30 seeds |
| Deterministic replay | measured | two `--force` re-runs, merged JSON SHA-256 `5061f6b3…c1506f` identical |
| Number audit + static pre-gates G1–G4 | measured | `python3 src/check_numbers.py --json` → PASS (0 mismatches, 0 findings) |
| Bibliography (live arXiv/Crossref) | measured | `src/verify_bib.py` → PASS, 33/33 matched and cited |
| Unit tests | measured | `python3 -m pytest -q tests` → 35 passed |
| Tectonic PDF build | measured | `tectonic -X compile paper/main.tex` → 18 pages, zero warnings |
| Independent third-party adversarial verification | run twice (Round 1 and Round 2) | `independent_verification_report.md` (2026-12-22): Round 1 6.5/10 (1 fatal, 2 major, 7 minor defects), all addressed in `audit_response.md`; Round 2 re-audit 9.1/10 (0 fatal, 0 major; new minor items N1 and N2 closed; a third re-audit of the closing revision not run) |
| Human peer review | not run | — |
| Field experiment on a real clinical / emergency / aviation / credit workflow | not run (design only) | parameters are illustrative, not estimated |
| LLM assistant or human-subject experiment | not run | none used |

The rule behind the table: **measured** (author-side, reproducible from this folder),
**not run** (design only) and **estimate** (never stated as a measurement) are kept apart.

## Reproduce (from this folder)

```bash
python3 -m pytest -q tests
python3 src/experiments.py --force --workers 4
python3 src/experiments.py --merge
python3 src/verify_theory.py
python3 src/verify_bib.py
python3 src/build_tables.py
python3 src/make_figures.py
tectonic -X compile paper/main.tex
python3 src/check_numbers.py --json
python3 src/build_package.py
```

## Known limitations

- All five models are stylised: a scalar skill with an affine mean-field recursion, an
  exogenous reliance rate, a linear catch probability with the same slope at every skill
  level, independent reviews and linear costs, a single common allocation curvature κ.
- The skill process has a small Gaussian micro-step diffusion; near the collapse
  threshold finite-noise smearing makes the simulated mean slightly positive just above
  a_c (a = 0.64 gives about 0.01), which is why the simulation grid uses a = 0.68, 0.75
  and 0.85 for collapse.
- Parameters and ceilings are illustrative and are not estimated from any real
  deployment; no language model, clinical or operations log, or human rater was used.
- The two CPU environments implement the same mathematical model via independent code
  paths and random streams; their agreement is not independent evidence for the model
  assumptions.
- A first independent third-party adversarial verification (Round 1: 6.5/10, one fatal,
  two major and seven minor findings, all fixed) and a separate independent agent's Round 2
  re-audit of the revision (9.1/10, zero fatal and zero major findings; the two new minor
  items N1 and N2 closed) are recorded in this folder; a third re-audit of the closing
  revision, human peer review and a field experiment have not been performed; all numerical
  checks are author-side.

## AI use disclosure

This study was carried out under the author's direction with the assistance of an AI
agent (model formulation, implementation, experiments, analysis, figures, tables,
drafting and number verification). The author reviewed the results and limitations and
takes full responsibility for the content.

English | [한국어](README.ko.md)

# 2026-12 — Cooling the Hook: Game Theory of AI-Personalized Phishing, Persuasion Decay and Friction-Minimal Delay Defences

**Research question (one sentence)**: When does the collapse of AI personalization cost trigger a phishing market, how long should a cooling delay be under urgency decay, when do warning, delay-plus-confirmation and two-person approval switch by amount, risk and vulnerability, and how should friction be allocated across risk and age tiers?

- Author: TechforHuman (@NewtechforLife) · Independent Researcher
- Study folder: `studies/2026-12-ai-phishing-cooling-defense/` (Study 22, `S22`)
- Status: closed 2026-12-23 and published as Study 22 on the TH-Lab-Pickle public site (`docs/papers/ai-phishing-cooling-defense.html`). First third-party adversarial verification (2026-12-22) scored 8.0/10 (conditional hold: one major M-1 and five minor m-1..m-5 findings), all six fixed and recorded in `audit_response.md`; a separate independent agent's Round 2 re-audit (2026-12-23) scored **9.4/10, publicly releasable** (0 critical, 0 major, 0 unresolved; new minor items N-1 and N-2 closed). A third re-audit of the N-1–N-2 closing revision, human peer review and a real field-log or LLM experiment have not been performed.
- Title (ko): 미끼를 식히기: AI 맞춤형 피싱·사기 설득 공격과 냉각(지연) 방어의 게임이론

## Real-world value and impact (rule 11)

Generative AI collapses the cost of writing a personalized phishing message, a cloned voice
call or a tailored investment pitch. A warning sentence competes poorly with an urgency
script written for one person at one moment. The model returns closed-form thresholds a
payment system can check against its own intake statistics: the attacker cost scale
$c_a^{\rm crit}$ below which the attack market switches on; the optimal cooling delay
$\tau^{\star}$ and the adoption amount $A_{\rm cool}$ below which delay is not worth its
friction; the amounts $A_{WD}$ and $A_{DP}$ at which warning gives way to delay plus
confirmation and then to two-person approval, scaled by fraud risk and vulnerability; the
KKT water-filling allocation of a friction budget across risk/age tiers; and the floor
$P_{\rm floor}=\mu/(\alpha+\mu)$ that attacker re-engagement puts under cooling.
Everyday account holders (especially older and vulnerable people) benefit from fewer
successful scams at lower friction on ordinary payments; banks and payment providers get
a rule for when adding friction pays; regulators get a transparent benchmark for why a
cooling period, an independent confirmation and a trusted-person check are complements.
All parameters are illustrative settings, not estimates of any real system.

## What is inside

| Path | Role |
|---|---|
| `src/theory.py` | closed forms for Propositions P1–P5 |
| `src/env_markov.py` | environment A (two-state Markov victim, numpy PCG64) |
| `src/env_market.py` | environment B (attacker, protocol menu, tier harm, MT19937) |
| `src/experiments.py` | condition registry, per-condition parts, deterministic merge |
| `src/verify_theory.py` | 14 independent-route verification groups (1293 checks) |
| `src/formula_claims.py` | 23 statement-level checks of printed display formulas |
| `src/build_tables.py` | macros, 10 generated tables, macro claims |
| `src/check_numbers.py` | number audit + static pre-gates G1–G4 + ZIP byte-identity gate |
| `src/verify_bib.py` | live arXiv/Crossref bibliography verification |
| `src/make_figures.py` | 4 deterministic figures (copied to `paper/figures/`) |
| `src/build_package.py` | public package `phishing_cooling_package.zip` |
| `tests/` | pytest unit/integrity tests (49 tests) |
| `results/` | merged JSON + 80 resumable part files + verification records |
| `paper/` | `main.tex`, `macros.tex`, `tables/`, `refs.bib`, `main.pdf` (17 pages) |
| `manuscript_kr.md` | Korean summary (1. 연구주제 / 2. 연구목적 / 3. 결론 in plain language) |
| `AUDIT_CHECKLIST.md` | release checklist with ticked items and written waivers |
| `independent_verification_report.md` | third-party independent verification report, kept unedited: Round 1 (2026-12-22, 8.0/10) and Round 2 re-audit (2026-12-23, 9.4/10) (not in the ZIP) |
| `audit_response.md` | item-by-item response to M-1 and m-1..m-5 with fixes and regression tests; Round 2 result, N-1/N-2 closure, rebuild and publication record (§8) |

## Key numbers (all illustrative model values)

| Proposition | Baseline result |
|---|---|
| P1 attacker entry | $c_a^{\rm crit}=100.0$, $z^{\star}=0.6667$, $p^{\star}=0.0733$, profit $5.3333$; cap kink at $c_f=30.0$; capped threshold $20.0$ at $c_f=40$ |
| P2 cooling delay | $\tau^{\star}=2.6484$ h, survival $0.0417$, harm $4.1667$, cost $17.4086$, $A_{\rm cool}=208.3$, sign boundary $\kappa=0.1359$ |
| P3 protocol menu | $\sigma_W=0.6500$, $\sigma_D=0.0635$, $\sigma_P=0.0200$; $A_{WD}=1568.6$, $A_{DP}=4597.4$, $A_{WP}=1777.8$; vulnerable group $980.4$ / $2873.4$ |
| P4 tier allocation | $h_{\rm cut}=17.5276$, $x^{\star}=(1.9237,1.3847,0.6916,0.0)$, $R^{\star}=64.5829$ vs $R_{\rm unif}=87.1874$: residual harm $25.9\%$ lower than uniform; harm saved relative to baseline 237.0 is 172.4171 vs 149.8126 (saving ratio $1.1509$, i.e. $15.1\%$ more saved) |
| P5 re-engagement | $\tau^{\star}=2.7726$ h, $P_{\rm hot}=0.2500$, $P_{\rm floor}=0.2000$, cost $38.8629$, $\alpha$ sign boundary $0.2786$ |

Simulation: 80 conditions × 30 seeds (18 P1, 18 P2, 16 P3, 13 P4, 15 P5), 2000 bootstrap
resamples; merged JSON SHA-256 `b71a92e2d62ce580796a6911e7f4c88cf9f6c2f98db4e4ed54287c5b5e3fe9e9`
(first 8 `b71a92e2`), byte-identical on two forced re-runs. Maximum deviations: P1
success-rate 0.00030 (profit 0.151), P2 hot-fraction 0.00124 (cost 0.1240), P3 compliance
0.00025 (chosen cost 0.0455), P4 harm 0.0292 (relative 0.00060, uniform 0.0644), P5 hot
0.00115 (floor 0.00103, cost 0.1150).

## Validation status (as of 2026-12-23)

| Item | Status | Evidence |
|---|---|---|
| Closed-form theory (Propositions P1–P5) | measured (author-side) | proofs in Appendix A; `src/verify_theory.py` 14 groups, 1293 checks, 0 failures, worst residual 8.3e-07 |
| Comparative statics and boundaries | measured (author-side) | every proposition parameter has a central finite-difference sign check; every boundary sampled on both sides |
| Two CPU environments | measured | 80 conditions × 30 seeds; environment A PCG64, environment B MT19937 |
| Deterministic merge and provenance | measured | `--force` twice → merged JSON byte-identical (SHA-256 above); `--check` 0 problems |
| Formula claims | measured | 23 display formulas matched to `main.tex` and theory at 3 parameter points |
| Number audit | PASS | `python3 src/check_numbers.py --json` → PASS (0 mismatches, 173 macros, 10 tables, 4 figures, 17-page PDF) |
| Static pre-audit gates G1–G4 | PASS | 0 findings (vacuous tests, manuscript status vs `RESEARCH_INDEX.json`, figures vs `make_figures.py`/`paper/figures`, privacy/paths) |
| Unit tests | PASS | `python3 -m pytest -q tests` → 49 passed |
| Bibliography | PASS | 36 entries (28 arXiv, 8 DOI), all matched live to arXiv/Crossref and all cited |
| ZIP byte-identity | PASS | `src/check_numbers.py` reopens the ZIP and compares every entry with the folder |
| Tectonic build | PASS | `paper/main.pdf`, 17 pages, zero warnings, zero overfull boxes |
| Third-party independent adversarial verification | run twice (Round 1 and Round 2) | Round 1 (2026-12-22, separate independent agent): 8.0/10, conditional hold — 1 major (M-1: P4 percentage wording) and 5 minor (m-1..m-5), all fixed (`audit_response.md`). Round 2 re-audit (2026-12-23, separate independent agent, isolated copy): **9.4/10, publicly releasable** — 0 critical, 0 major, 0 unresolved; new minor items N-1 and N-2 closed. A third re-audit of the closing revision was not run |
| Human peer review | not run | — |
| Real financial/phishing field log, LLM or human-subject experiment | not run | out of scope; all parameters illustrative |
| Public site publication (`docs/`) | done | `docs/papers/ai-phishing-cooling-defense.html` (Study 22); `docs/validate_site.py --strict` 0 errors, 0 warnings; `platform/audit_repo.py` AUDIT PASS |

Grade convention: all numbers are exact functions of the illustrative baseline parameters
[해석] / illustrative model values, not empirical estimates.

## Reproduce (from this folder)

```bash
python3 -m pytest -q tests
python3 src/verify_theory.py                     # 14 groups, 1293 checks, 0 failures (no wall-clock field written)
python3 src/experiments.py --workers 4 && python3 src/experiments.py --merge
python3 src/verify_bib.py                        # live arXiv/Crossref check
python3 src/build_tables.py && python3 src/make_figures.py
cd paper && ../../../../.tools/tectonic -X compile main.tex && cd ..   # use the installed tectonic
python3 src/build_package.py                     # rebuild ZIP (final mutating step)
python3 src/check_numbers.py --json              # PASS (0 mismatches) incl. ZIP identity gate
```

## Known limitations

- All five models are stylised: linear success in personalization intensity with convex
  quadratic cost, a constant-rate two-state Markov victim, independent reviewers, one
  common curvature $\kappa$, and illustrative parameters only.
- Real attackers adapt to defences (including to the delay itself) and real victims are
  more heterogeneous than a single vulnerability multiplier.
- The two CPU environments use independent code paths and generators but implement the
  same mathematical model, so their agreement is an implementation check, not independent
  evidence for the model assumptions.
- Third-party independent adversarial verification was performed twice: Round 1 (2026-12-22, 8.0/10, conditional hold: one major M-1 and five minor m-1..m-5 findings, all fixed) and a separate independent agent's Round 2 re-audit (2026-12-23, 9.4/10, publicly releasable: 0 critical, 0 major, 0 unresolved; new minor items N-1 and N-2 closed). A third re-audit of the N-1–N-2 closing revision, human peer review, a real field-log experiment and LLM or human-subject experiments have not been performed.
- The model does not estimate the base rates needed in practice; it says what to measure
  and how the thresholds move with them.

## AI use disclosure

This study was carried out under the author's direction with the assistance of an AI agent
(model formulation, implementation, experiments, analysis, figures, tables, drafting and
number verification). The author reviewed the results and limitations and takes full
responsibility for the content.

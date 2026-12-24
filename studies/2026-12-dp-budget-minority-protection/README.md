English | [한국어](README.ko.md)

# 2026-12 — Differential privacy budget depletion and minority-group protection boundaries

**Research question (one sentence)**: When does a differential-privacy budget that looks
safe in aggregate exhaust or expose a minority group first, and what closed-form thresholds
govern composition, group-adaptive allocation, protection ladders, water-filling and noisy
audit?

- Author: TechforHuman (@NewtechforLife) · Independent Researcher
- Study folder: `studies/2026-12-dp-budget-minority-protection/` (id: `S27`)
- Status: **closing revision after Round 1 (7.0/10, conditional hold) and Round 2 independent
  re-audit (8.7/10, publishable) · published as Study 27** — a separate independent verification
  agent audited an isolated copy in Round 1 (7.0/10, conditional hold: 0 critical, 4 major
  M1–M4, 14 minor m1–m14, 10 undetected reconciled-tamper layers) and again in Round 2
  (8.7/10, publishable: 0 critical, 0 major, 6 minor R2-N1–R2-N6, residual limit R2-N7).
  All 18 Round 1 defects and all six Round 2 minor items are closed in this closing revision
  (`audit_response.md`); R2-N7 is documented as a residual limit. Not run: a third-round
  re-audit of this closing revision, human peer review, real medical/population data, a
  language-model experiment and human subjects.
- Artefacts: `paper/main.pdf` (18 pages), `paper/main.tex`, `manuscript_kr.md`, `audit_response.md`,
  `dp_budget_package.zip`, `src/`, `tests/`, `results/`, `figures/`

## Headline numbers (baseline, illustrative parameters)

| Proposition | Closed form | Baseline value |
|---|---|---|
| P1 composition and depletion | $\varepsilon(n)=n\rho+2\sqrt{n\rho c}$, $n_{\max}=(\sqrt{\varepsilon_{\rm tot}+c}-\sqrt c)^2/\rho$ | $n_{\max}=454$ (per-query composition 23), $\varepsilon^{\star}=1.0730$, $n^{\star}=38$ |
| P2 minority ceiling | $\varepsilon_V^{\star}=\varepsilon_{\rm tot}/(1+(\pi/(1-\pi))^{2/3})$, $\varepsilon_{\rm tot}^{\rm crit}=\varepsilon_V^{\rm safe}(1+(\pi/(1-\pi))^{2/3})$ | $\varepsilon_V^{\star}=3.8860$, $\varepsilon_V^{\rm safe}=1.6175$, $\varepsilon_{\rm tot}^{\rm crit}=1.6649$, $N_V^{\rm crit}=4823.8$ |
| P3 protection ladder | $\max\{r_{01},0\}<\min\{r_{12},r_{13},1\}$, $\max\{r_{12},r_{02},0\}<\min\{r_{23},1\}$ | $r_{01}=0.2667$, $r_{12}=0.4000$, $r_{23}=0.7200$, $C_{\rm pop}=34.6533$ |
| P4 capped water-filling | $\varepsilon_i^{\star}=\min\{\bar c_i,\max\{0,(1/\gamma)\ln(x_i/\mu)\}\}$ | $\mu=804.40$, $R_{\rm wf}=8964.77$, $R_{\rm eq}=9554.67$, reduction $0.0617$ |
| P5 noisy audit | $\delta<\delta_{\max}=(pL-k)/((1-p)W)$, $f^{\star}=\sqrt{p\ell/(k+(1-p)W\delta)}$, $q^{\star}=\ln(\kappa(1-p)W/h)/\kappa$ | $\delta_{\max}=0.2174$, $\delta_{\rm sw}=0.6522$, $q^{\star}=3.4168$, $h_{\rm col}=8.0754$ |

In P4, the proportional and risk-first rules are uncapped reference rules: they ignore
the per-class ceilings and exceed at least one ceiling in 13 of 17 (proportional) and
16 of 17 (risk-first) conditions; in 4 conditions the uncapped proportional residual is
below the feasible water-filling residual because that rule is infeasible there. The
feasible comparator is the capped equal-level split.

Merged results SHA-256: `60c420030911b6279d3e6d94b682284893efd0a2cdb3287fa071f76b09d28af4`
(first eight hex digits `60c42003`). Theory-verification record SHA-256:
`3159f7d1ef1c04d874e9e323ce5c199bee192f8f8a1e454675dba41fcd51f490` (`3159f7d1`).
Emitting macros: 465. Verification checks: 312 (15 definitional identities, 297
independent-route checks, 0 failures, worst residual 2.51e-07).

## What is inside

| Path | Role |
|---|---|
| `src/theory.py` | closed forms of P1–P5 and the baseline `Params` |
| `src/env_dp.py`, `src/env_audit.py` | two CPU environments (PCG64 and MT19937) |
| `src/experiments.py` | condition registry (104 conditions × 30 seeds), part files, deterministic merge |
| `src/verify_theory.py` | independent-route numerical verification (312 checks) |
| `src/build_tables.py` | emits `paper/macros.tex`, 9 tables and `results/macro_claims.json` |
| `src/formula_claims.py` | display-formula claims (25) checked against theory at three points |
| `src/make_figures.py` | four figures (`figures/` and `paper/figures/`) |
| `src/check_numbers.py` | number audit + static pre-gates G1–G4 + semantic pins |
| `src/verify_bib.py` | live bibliography verification against arXiv / Crossref |
| `src/build_package.py` | builds `dp_budget_package.zip` |
| `tests/` | pytest suite, including the pin and negative-control tests |
| `results/` | merged JSON, one part per condition, verification and bibliography records |
| `paper/` | LaTeX source, generated macros/tables, figures, compiled `main.pdf` |
| `manuscript_kr.md` | Korean summary (plain-language conclusion first) |

## Validation status (as of 2026-12-24)

| Item | Status | Evidence |
|---|---|---|
| Closed-form verification | measured: 312 checks (15 identities, 297 independent), 0 failures, worst residual 2.51e-07 | `python3 src/verify_theory.py` |
| CPU simulation | measured: 104 conditions × 30 seeds, 2000 bootstrap resamples, two forced re-runs byte-identical | `python3 src/experiments.py --force`; `python3 src/experiments.py --merge` |
| Number audit and static pre-gates | measured: 0 mismatches, G1–G4 0 findings | `python3 src/check_numbers.py --json` |
| Unit tests | measured: all PASS | `python3 -m pytest -q tests` |
| Bibliography | measured: 27 entries, 27 matched live (19 arXiv, 8 DOI), 27 cited | `python3 src/verify_bib.py` |
| Third-party independent verification (Round 1) | measured: 7.0/10, conditional hold (0 critical, M1–M4 major, m1–m14 minor, 10 undetected reconciled tampers); all 18 fixed | `independent_verification_report.md`, `audit_response.md` |
| Round 2 independent re-audit | measured: 8.7/10, publishable (0 critical, 0 major, 6 minor R2-N1–R2-N6, residual limit R2-N7); R2-N1–R2-N6 closed in this closing revision | `independent_verification_report.md` (Round 2 section), `audit_response.md` §7 |
| Third-round re-audit of this closing revision | **not run** | a separate independent agent (rule 5); self re-audit is forbidden |
| Human peer review | **not run** | — |
| Real medical/population data, LLM experiment, human subjects | **not run** | synthetic CPU simulation only |

## Reproduce (from this folder)

```bash
python3 src/verify_theory.py
python3 src/experiments.py --force --workers 8 && python3 src/experiments.py --merge
python3 src/verify_bib.py
python3 src/build_tables.py && python3 src/make_figures.py
cd paper && tectonic -X compile main.tex && cd ..
python3 src/check_numbers.py --json
python3 -m pytest -q tests
python3 src/build_package.py
```

## Known limitations

- The five models are deliberate reductions: a sensitivity-one Gaussian mechanism for
  composition; a two-group Laplace release with a membership posterior bound for equity;
  four affine-cost protection instruments with a uniform exposure mix; five release classes
  with exponential residual harm and per-class ceilings; and a capped linear ROC audit with
  geometric detection delay.
- The CPU environments check the implementation, not the assumptions.
- All parameters are illustrative and are not estimates of any real system.
- A first round of third-party independent verification (7.0/10, conditional hold) and a
  second-round independent re-audit (8.7/10, publishable; minor R2-N1–R2-N6 closed in this
  closing revision, residual limit R2-N7 documented) were completed; a third-round re-audit
  of this closing revision, human peer review and real-world data remain outstanding.

## AI use disclosure

This study was carried out under the author's direction with the assistance of an AI agent
(model formulation, implementation, experiments, analysis, figures, tables, drafting and
number verification). The author reviewed the results and limitations and takes full
responsibility for the content.

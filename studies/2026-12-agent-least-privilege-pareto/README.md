English | [한국어](README.ko.md)

# 2026-12 — Least privilege for AI agents: tiered, just-in-time and chained permissions on the safety–utility Pareto frontier (Study 19)

**Research question (one sentence)**: When an AI agent holds many tools, how should permissions be tiered, leased just-in-time, separated along tool-call chains and allocated under approval fatigue to sit on the safety–utility Pareto frontier, and where are the closed-form thresholds?

- Author: TechforHuman (@NewtechforLife) · Independent Researcher
- Manuscript: `paper/main.pdf` (14 pages) · Korean summary: `manuscript_kr.md`
- Package: `agent_least_privilege_package.zip`
- Status (2026-12-22): author-side release after two independent third-party verification
  rounds. Closed-form theory (Propositions 1–4), two CPU environments (49 conditions ×
  30 seeds), 12 independent-route numerical verification groups (16,097 checks, 0
  failures), 22 statement-level formula claims, 108 generated macros, 9 generated tables,
  4 figures, 27 references verified against arXiv/Crossref. Deterministic replay: two
  forced runs merge byte-identically, merged-JSON SHA-256
  `423b0b9d496bfdb3395d837c41b5a3d7381e2a27256a24d15924531cbd692b5a`.
  A separate independent third-party adversarial audit scored the first release
  **8.5/10** (2026-12-21: 0 fatal, 2 major, 5 minor); every defect (M1, M2, m1–m5) was
  fixed and recorded in `audit_response.md`. A second, separate independent adversarial
  re-audit of the revision (2026-12-21, Round 2) scored **9.5/10** (0 fatal, 0 major,
  1 new minor caption item n1: the three Table 5 thresholds were not qualified by the
  baseline α = 0.05; public release possible); n1 is fixed here. **A third-round re-audit
  of the n1 fix, human peer review and any experiment with a real agent log or
  deployment have NOT been performed.** All numerical checks reported here remain
  author-side (independent code routes, brute force and high precision).

## 1. What the study is about

An agent that can read mail and files, write, send external messages and pay is useful
because its permissions are broad, and dangerous for the same reason. We model
least-privilege delegation as four linked decisions and solve each in closed form:

- **Static tiering (Prop. 1).** Tools are split into risk tiers with utility $U_t$ and
  harm $H_t$; a policy grants a fraction $x_t$ of each tier. The Pareto frontier is the
  fractional-knapsack boundary ordered by $\kappa_t=H_t/U_t$; a blanket single switch is
  the straight chord and is dominated at every interior harm budget when tiers differ.
  Baseline: at harm budget $B=12$, tiered utility **60.00** vs blanket **16.67** (3.60×);
  maximum utility ratio **14.4** at the first vertex.
- **Just-in-time leases (Prop. 2).** With justified-use probability $p$, attack arrival
  $\lambda_a$, context-check false-accept $\alpha$, per-approval cost $c_a$ and quadratic
  fatigue $c_f$, a lease of $L$ steps has active fraction $x(L)=1-q^L$ and approval rate
  $r(L)=p q^{L-1}$. The cost is convex in $y=q^{L-1}$ with a clipped optimum $y^\star$.
  Baseline: $L^\star=3$, cost **1.5648** vs static **2.000** (−21.8 %) and harm **1.0272**
  vs **2.000** (−48.6 %); thresholds $\lambda_a^{\rm any}=0.00263$,
  $\lambda_a^{\rm per-use}=0.01579$.
- **Chained tool calls (Prop. 3).** A compromised call branches as a Poisson
  Galton–Watson process with reproduction number $R=\tau b(1-s)(1-gd)$. Propagation is
  supercritical above $R=1$. Baseline $R=1.548$, critical gate coverage $g_c=0.6349$,
  critical scope separation $s_c=0.4186$, extinction probability $0.3874$, outbreak
  probability $0.6126$; below the threshold (e.g. $R=0.918$) the expected total number of
  compromised calls is 12.20. On a linear chain, $k$ equal-cost gates are best placed on
  the $k$ calls with the largest detection probability.
- **Approval fatigue and KKT allocation (Prop. 4).** With coverage
  $g_t=\min(1,\lambda_t/f_t)$ and detection $d_t=d_{t,0}/(1+\lambda_t/\lambda_0)$, the
  optimal allocation of an approval capacity $A$ across tiers is square-root
  water-filling with three states (zero / interior / capped). Baseline $A=20$:
  $\mu=0.1017$, $\lambda=(11.03, 6.83, 2.14)$, residual harm **46.2066** vs uniform
  **46.4480** (no gate: 50). At $A=5$ the rarest tier is dropped entirely; it enters the
  active set only above $A=11.18$.

## 2. What the study delivers

| Result | Statement | Baseline value |
|---|---|---|
| Static frontier (Prop. 1) | piecewise-linear knapsack frontier; dual threshold $\kappa_t<1/\lambda$; blanket chord dominated strictly | 60.00 vs 16.67 at $B=12$; ratio 3.60; max ratio 14.4 |
| JIT lease (Prop. 2) | $x(L)=1-q^L$, $r(L)=pq^{L-1}$, convex cost in $y=q^{L-1}$, clipped optimum | $L^\star=3$, 1.5648 vs 2.000; harm −48.6 % |
| Chained calls (Prop. 3) | Poisson thinning $R=\tau b(1-s)(1-gd)$, critical $g_c,s_c$, extinction, placement | $R=1.548$, $g_c=0.6349$, $s_c=0.4186$, outbreak 0.6126 |
| KKT fatigue (Prop. 4) | convex water-filling, 3-state active set, closed-form $\mu$ | $\mu=0.1017$, $\lambda=(11.03,6.83,2.14)$, 46.2066 vs 46.4480 |
| Verification | 12 independent-route groups, 16,097 checks, 0 failures | Largest residual 1.8e-06 (finite-difference FOC); mpmath 60-digit cross-check |
| Simulation | 49 conditions × 30 seeds (9 static, 14 lease, 16 branching, 10 allocation) | Max deviations: 0.106 (P1), 0.0171 (P2), 0.0109 outbreak / 1.13 mean total (P3), 0.00419 (P4) |

## 3. What decision this changes (rule 11)

- **Mechanism.** The permission screen of an agent deployment (which tiers are granted,
  how long a grant survives, which calls on a chain are gated or scope-separated, how
  approval attention is shared) is four allocative choices with measurable parameters:
  use frequency, attack arrival, harm, branch factor, transmission, detection, call
  frequency and fatigue scale.
- **Who benefits.** Security and platform engineers who configure agent tool
  permissions, agent-framework authors who choose defaults, and safety teams who set
  how much human review a deployment can afford.
- **Decisions that change.**
  1. Replace a single on/off switch by risk-tiered grants ordered by harm per unit
     utility; at the same harm budget the tiered rule completes far more tasks.
  2. Size a lease from the measured parameters; below the "any lease" threshold do not
     add approval friction, above the per-use threshold approve every use.
  3. Design chained calls for $R<1$ (gate coverage above $g_c$ or scope separation above
     $s_c$), and place gates on the highest-detection calls.
  4. Allocate approval capacity by marginal harm (square-root water-filling); do not
     gate a tier whose marginal harm reduction is below the multiplier.
- **Limits of the claim.** Stylised Bernoulli/Poisson models with illustrative
  parameters; no real agent log, LLM agent, production trace or human rater was used;
  numerical verification is author-side, a third-party independent audit (8.5/10) and a
  Round 2 independent re-audit (9.5/10) are complete with all defects fixed (the n1
  caption fix made after the re-audit has not been re-audited), and there is no human
  peer review.

## 4. Artefacts

| Path | Role |
|---|---|
| `paper/main.pdf`, `paper/main.tex`, `paper/macros.tex`, `paper/tables/` | manuscript (14 pages, 9 generated tables, 4 figures) |
| `paper/refs.bib` | 27 references (17 arXiv eprints, 10 DOI records), all matched to the primary record and all cited |
| `src/theory.py` | closed forms: Propositions 1–4 |
| `src/env_stream.py` | environment A: task-stream simulator (PCG64) for Parts 1–2 |
| `src/env_branch.py` | environment B: branching and gate simulator (MT19937) for Parts 3–4 |
| `src/experiments.py` | 49-condition registry, runner, `--check`, `--merge`, `--force`, per-part provenance |
| `src/verify_theory.py` | 12 independent-route verification groups → `results/theory_verification.json` |
| `src/formula_claims.py` | 22 statement-level checks of the printed display formulas |
| `src/build_tables.py`, `src/check_numbers.py` | macro/table generation and number audit (including static pre-gates G1–G4) |
| `src/verify_bib.py` | bibliography verifier against arXiv and Crossref |
| `src/make_figures.py`, `figures/`, `paper/figures/` | 4 figures (PNG) |
| `results/lpp_results.json`, `results/parts/` | merged results (49 parts with code, condition and payload SHA-256) |
| `tests/` | 35 test functions (`pytest -q tests`: 35 passed; includes provenance tamper checks) |
| `independent_verification_report.md` | independent third-party adversarial audit (2026-12-21, Round 1: 8.5/10, 0 fatal, 2 major, 5 minor) and Round 2 independent re-audit (2026-12-21: 9.5/10, 0 fatal, 0 major, 1 new minor n1) |
| `audit_response.md` | point-by-point response: Round 1 fixes M1, M2, m1–m5, Round 2 re-audit, n1 caption fix and re-verification evidence (n1 fix not yet re-audited) |
| `AUDIT_CHECKLIST.md` | release checklist with un-run items recorded explicitly |

## 5. Validation status (as of 2026-12-22)

| Item | Status | Evidence |
|---|---|---|
| Core experiments | **measured** (CPU) | 49 conditions × 30 seeds (`results/lpp_results.json`); 2000 bootstrap repetitions |
| Theory verification | **measured** | `python3 src/verify_theory.py` → 12/12 groups, 16,097 checks, 0 failures |
| Unit tests | **measured** | `python3 -m pytest -q tests` → 35 passed (including provenance tamper checks) |
| Number audit | **measured** | `python3 src/check_numbers.py --json` → PASS, 0 mismatches (108 macros, 9 tables, 22 formula claims, bibliography and provenance gates, static pre-gates G1–G4 with 0 findings) |
| Deterministic replay | **measured** | `--force` re-run and merge byte-identical; merged JSON SHA-256 `423b0b9d496bfdb3395d837c41b5a3d7381e2a27256a24d15924531cbd692b5a` |
| Part provenance gate | **measured** | every part records code, condition and payload SHA-256; `--check` PASS; tamper checks in the unit tests (content hash mismatch, cross-condition swap, code hash) |
| Bibliography | **measured** | 27 entries (17 arXiv, 10 DOI), 27 matched to the primary record, 27 cited |
| Tectonic build | **measured** | `tectonic -X compile paper/main.tex` → `paper/main.pdf` (14 pages), zero warnings |
| Third-party independent verification | **measured (two rounds: audit + re-audit) · n1 fix not re-audited** | separate independent agent report `independent_verification_report.md`: Round 1 (2026-12-21) 8.5/10, 0 fatal, 2 major, 5 minor; Round 2 re-audit (2026-12-21) 9.5/10, 0 fatal, 0 major, 1 new minor n1; all fixed in `audit_response.md`; the n1 fix has not yet been re-audited in a third round |
| Human peer review | **not run** | — |
| Real agent log / deployment / LLM agents | **not run** | out of scope; parameters are illustrative |

## 6. Reproduce (from this folder)

```bash
python3 -m pytest -q tests
python3 src/verify_theory.py
python3 src/verify_bib.py
python3 src/experiments.py --check
python3 src/build_tables.py
python3 src/make_figures.py
tectonic -X compile paper/main.tex
python3 src/check_numbers.py --json
python3 src/build_package.py
```

A full re-run of the conditions:

```bash
python3 src/experiments.py --force --workers 4
python3 src/experiments.py --merge
```

## 7. Known limitations

- Synthetic CPU models with illustrative parameters; no real agent log, production
  trace, LLM agent or human rater.
- The two environments share the mathematical model (independent code paths and random
  streams, not independent assumptions).
- Near the branching threshold the outbreak probability is smeared by the finite
  outbreak cutoff and generation cap; in the subcritical cell closest to $R=1$ the
  mean-total deviation reaches about 1.13 on a predicted 13.89 (heavy-tailed total
  progeny).
- The fatigue law $d_t=d_{t,0}/(1+\lambda_t/\lambda_0)$ and the quadratic approval cost
  are surrogates; other shapes shift the interior window of the lease and the KKT loads.
- A third-party independent audit (8.5/10) and a Round 2 independent re-audit (9.5/10)
  were completed and all their defects (M1, M2, m1–m5, n1) were fixed, but the n1 fix
  has not been re-audited in a third round; there is no human peer review, and all
  numerical checks are author-side.

## 8. AI use disclosure

This study was carried out under the author's direction with the assistance of an AI agent
(model formulation, implementation, experiments, analysis, figures, tables, drafting and
number verification). The author reviewed the results and limitations and takes full
responsibility for the content.

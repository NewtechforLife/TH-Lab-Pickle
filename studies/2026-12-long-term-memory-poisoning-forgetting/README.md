English | [한국어](README.ko.md)

# 2026-12 — Long-term memory for AI assistants: poisoning fixation, cascade erasure failure and the privacy–utility frontier (Study 20)

**Research question (one sentence)**: In a single user's long-term memory assistant, when does a poisoned memory fixate, how much sensitive content survives a cascade deletion request, and where is the context-gate privacy–utility frontier?

- Author: TechforHuman (@NewtechforLife) · Independent Researcher
- Manuscript: `paper/main.pdf` (18 pages) · Korean summary: `manuscript_kr.md`
- Package: `long_term_memory_package.zip`
- Status (2026-12-22): public release (Study 20 in TH-Lab-Pickle). **First independent
  verification (separate independent agent, 2026-12-22) scored 7.8/10 (0 fatal, 2 major
  M1–M2, 7 minor m1–m7); all defects fixed. A second, separate independent agent's
  Round 2 re-audit scored 9.0/10 (0 fatal, 0 major, 0 unresolved, public release
  possible) and its one new minor item (N1, a stale sentence in the Korean summary) is
  fixed.** Closed-form theory (Propositions 1–5), two CPU
  environments (67 conditions × 30 seeds), 12 independent-route numerical verification
  groups (10,753 checks, 0 failures, worst residual 1.1e-08), 24 statement-level formula
  claims, 95 generated macros, 9 generated tables, 4 figures, 44 references verified
  against arXiv/Crossref. Deterministic replay: two forced runs merge byte-identically,
  merged-JSON SHA-256
  `1e4c1898908409225f000d9168b058f82b66c11570c2791ef605e5327c22f416`.
  **A third re-audit of the N1 fix, human peer review and any
  experiment with a real assistant, LLM or user log have NOT been performed.** All
  numerical checks reported here are author-side (independent code routes, enumeration,
  quadrature, high precision).

## 1. What the study is about

A single user's long-term memory assistant (memory graph, derived summaries, retrieval
store) fails in three linked ways: a false memory reinforces itself into permanence
(poisoning fixation), deleting a source record leaves its content alive in derived
summaries (erasure failure), and a memory crosses a context or recipient boundary
(cross-context leakage). We model the memory lifecycle and derive closed forms for all
three and for their trade-off:

- **Salience dynamics and two poisoning thresholds (Prop. 1).** A memory whose salience
  decays by ρ per step and is reinforced by (1+βα) when retrieved with probability p has
  E[x_t] = x0 [ρ(1+βαp)]^t, so expected salience grows iff p > p_c = (1−ρ)/(ραβ)
  (constant at p_c); the typical path grows iff p > p_c^typ = −lnρ/ln(1+βα). At the baseline ρ=0.90, α=0.50,
  β=1.0, p=0.24: p_c = 0.2222, p_c^typ = 0.2599, G = 1.0080 and log rate −0.00805 — the
  baseline sits in the Jensen gap where the mean grows and the typical path decays.
  A provenance quarantine weight below β_c = 0.9259 blocks mean fixation (at β_c the
  expectation is constant); the half-life at
  p=0.10 is 12.25 steps; discounted exposure over T=60 is 10.7475 against 10.7759 infinite.
- **Saturating attention: the separatrix (Prop. 2).** With retrieval probability
  p x/(x+c) the mean-field map has one positive fixed point x_sep = c(1−ρ)/(ρβαp−(1−ρ))
  for p > p_c; seeds above it grow without bound, seeds below die. At p=0.40, c=1:
  x_sep = 1.25 and the persistence fraction for log-uniform x0 on [0.1c, 10c] is 0.4515;
  at p=0.24 x_sep = 12.50 > 10c, so persistence is 0.00 although the mean grows.
- **Cascade erasure on a provenance tree (Prop. 3).** With Pois(b) children per summary,
  content retention σ, and provenance edges recorded with probability c, the depth-d mass
  is x^d with x = bσ; deleting the root and every reachable descendant up to depth D
  leaves R_H(D,c) = x(1−x^H)/(1−x) − y(1−y^{min(D,H)})/(1−y), y = xc. At the baseline
  x = 0.42, total derived mass 0.7241, R_H(2, 0.50) = 0.4700, infinite-depth residual
  floor 0.4583; residual ≤ ε = 0.05 needs completeness c_min = 0.9588, or with perfect
  provenance depth D_min = 4.
- **Context gate (Prop. 4).** Exponentially distributed similarity scores with rates
  λ_A < λ_F (κ = λ_F/λ_A > 1) give recall u = e^{−λ_A τ}, leakage ℓ = e^{−λ_F τ} and the
  frontier ℓ = u^κ. With recall value v and leak harm h the optimal threshold is
  τ* = max{0, ln(hκ/v)/(λ_A(κ−1))}; baseline λ_A=1, λ_F=3, v=1, h=10: τ* = 1.7006,
  u* = 0.1826, ℓ* = 0.00609, cost 0.8783 (below hard isolation 1.0 and open sharing 10).
  For κ=2 τ* = 2.9957; κ=4 τ* = 1.2296; h=1 τ* = 0.5493.
- **Sensitivity-tiered frontier (Prop. 5).** Maximising Σ V_t u_t subject to
  Σ H_t u_t^{κ_t} ≤ B is convex with KKT solution u_t* = min{1, (V_t/(η H_t κ_t))^{1/(κ_t−1)}}
  and, for a common κ, a closed-form multiplier. Baseline V=(50,30,20), H=(100,20,5),
  κ=2, B=10: η = 1.8708, u = (0.1336, 0.4009, 1.0) with tier 3 capped, utility 38.71
  against 28.28 for the tier-blind uniform allocation (ratio 1.369).

## 2. What the study delivers

| Result | Statement | Baseline value |
|---|---|---|
| Linear salience (Prop. 1) | mean threshold p_c, typical threshold p_c^typ, Jensen gap, quarantine β_c, discounted exposure, half-life | G=1.0080, p_c=0.2222, p_c^typ=0.2599, β_c=0.9259; t½=12.25 at p=0.10 |
| Saturating attention (Prop. 2) | ratio F(x)/x monotone; separatrix x_sep; homogeneity; comparative statics | x_sep=1.25 at p=0.40; P_fix=0.4515; x_sep=12.50 at p=0.24 |
| Cascade erasure (Prop. 3) | R_H(D,c), infinite-depth floor, c_min(ε), D_min | x=0.42, R(2,0.50)=0.4700, floor 0.4583, c_min=0.9588, D_min=4 |
| Context gate (Prop. 4) | ROC ℓ=u^κ; τ*, u*, ℓ*, C*; dominance over isolation and open sharing | τ*=1.7006, u*=0.1826, ℓ*=0.00609, C*=0.8783 |
| Tiered frontier (Prop. 5) | convex programme, clipped power-law KKT, common-κ η, uniform domination | η=1.8708, u=(0.1336,0.4009,1.0), 38.71 vs 28.28 (1.369×) |
| Verification | 12 independent-route groups, 10,753 checks, 0 failures | worst residual 1.1e-08; mpmath 60-digit cross-check |
| Simulation | 67 conditions × 30 seeds (12 salience, 10 separatrix, 21 erasure, 12 gate, 12 tiered) | max deviations: P1 0.0183 (relative), P2 0.0029, P3 0.0293, P4 0.0008, P5 0.0239 |

## 3. What decision this changes (rule 11)

- **Mechanism.** The memory lifecycle of a personal AI assistant or LLM agent: what is
  stored, what is reinforced each time it is retrieved, what happens to derived summaries
  after a deletion request, and which memories a context-similarity gate admits.
- **Who benefits.** Assistant and agent-framework developers choosing memory defaults,
  privacy and safety engineers sizing deletion and context-gating mechanisms, and users
  who want a memory that forgets when asked.
- **Decisions that change.**
  1. Count retrieval as reinforcement: keep unverified memories' provenance weight below
     β_c = 0.9259 (baseline) or their initial salience below x_sep; watch retrieval
     frequency p against p_c = 0.2222 and remember that typical and mean thresholds differ.
  2. Audit provenance completeness before promising deletion: residual ≤ 0.05 needs
     c ≥ 0.9588 at infinite depth, or D ≥ 4 with perfect provenance; an unlogged summary
     leaves a floor (0.4583 at the baseline) that no cascade depth removes.
  3. Set the context-gate threshold from measured rates and costs (τ* = 1.7006 at the
     baseline); as the context distributions become indistinguishable (κ→1) τ* diverges
     and the memory must not cross the boundary at all.
  4. Allocate a leakage budget across sensitivity tiers by marginal harm (the KKT rule):
     the tier-blind uniform allocation loses 27% utility (38.71 vs 28.28 at B=10).
- **Limits of the claim.** Stylised models with illustrative parameters; no real
  assistant log, LLM assistant, production trace or human rater was used; all numerical
  verification is author-side; a first independent third-party audit (7.8/10) and a
  Round 2 independent re-audit (9.0/10: 0 fatal, 0 major, 0 unresolved) of the revised
  release were performed and their defects fixed (including N1), while a third re-audit
  of the N1 fix, human peer review and any real-assistant experiment have not been
  performed.

## 4. Artefacts

| Path | Role |
|---|---|
| `paper/main.pdf`, `paper/main.tex`, `paper/macros.tex`, `paper/tables/` | manuscript (18 pages, 9 generated tables, 4 figures) |
| `paper/refs.bib` | 44 references (37 arXiv eprints, 7 DOI records), all matched to the primary record and all cited |
| `src/theory.py` | closed forms: Propositions 1–5 |
| `src/env_memory.py` | environment A: memory lifecycle (PCG64), Parts 1–3 |
| `src/env_context.py` | environment B: context gate (MT19937), Parts 4–5 |
| `src/experiments.py` | 67-condition registry, runner, `--check`, `--merge`, `--force`, per-part provenance |
| `src/verify_theory.py` | 12 independent-route verification groups → `results/theory_verification.json` |
| `src/formula_claims.py` | 24 statement-level checks of the printed display formulas |
| `src/build_tables.py`, `src/check_numbers.py` | macro/table generation and number audit (including static pre-gates G1–G4) |
| `src/verify_bib.py` | bibliography verifier against arXiv and Crossref |
| `src/make_figures.py`, `figures/`, `paper/figures/` | 4 figures (PNG) |
| `results/ltm_results.json`, `results/parts/` | merged results (67 parts with code, condition and payload SHA-256) |
| `tests/` | 34 test functions (`pytest -q tests`: 34 passed; includes provenance tamper checks) |
| `AUDIT_CHECKLIST.md` | release checklist with un-run items recorded explicitly |
| `independent_verification_report.md` | two-round independent verification report (2026-12-22: Round 1 7.8/10, 0 fatal, 2 major M1–M2, 7 minor m1–m7; Round 2 re-audit 9.0/10, 0 fatal, 0 major, 0 unresolved, one new minor N1) |
| `audit_response.md` | defect-by-defect fix record and re-verification results (M1–M2, m1–m7 and N1) |

## 5. Validation status (as of 2026-12-22)

| Item | Status | Evidence |
|---|---|---|
| Core experiments | **measured** (CPU) | 67 conditions × 30 seeds (`results/ltm_results.json`); 2000 bootstrap repetitions |
| Theory verification | **measured** | `python3 src/verify_theory.py` → 12/12 groups, 10,753 checks, 0 failures, worst residual 1.1e-08 |
| Unit tests | **measured** | `python3 -m pytest -q tests` → 34 passed (including provenance tamper checks) |
| Number audit | **measured** | `python3 src/check_numbers.py --json` → PASS, 0 mismatches (95 macros, 9 tables, 24 formula claims, bibliography and provenance gates, static pre-gates G1–G4 with 0 findings) |
| Deterministic replay | **measured** | `--force` re-run and merge byte-identical; merged JSON SHA-256 `1e4c1898908409225f000d9168b058f82b66c11570c2791ef605e5327c22f416` |
| Part provenance gate | **measured** | every part records code, condition and payload SHA-256; `--check` PASS; tamper checks in the unit tests |
| Bibliography | **measured** | 44 entries (37 arXiv, 7 DOI), 44 matched to the primary record, 44 cited |
| Tectonic build | **measured** | `tectonic -X compile paper/main.tex` → `paper/main.pdf` (18 pages), zero warnings, no overfull boxes |
| Third-party independent verification | **two rounds done** — Round 1 (separate independent agent, 2026-12-22): 7.8/10, 0 fatal, 2 major (M1–M2), 7 minor (m1–m7), all fixed. Round 2 re-audit (another separate independent agent, 2026-12-22): **9.0/10, 0 fatal, 0 major, 0 unresolved, public release possible**; one new minor item (N1, stale sentence in `manuscript_kr.md`) fixed. **Third re-audit of the N1 fix not run** | `independent_verification_report.md`, `audit_response.md` |
| Human peer review | **not run** | — |
| Real assistant log / deployment / LLM agents | **not run** | out of scope; parameters are illustrative |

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

- Synthetic CPU models with illustrative parameters; no real assistant log, production
  trace, LLM assistant or human rater.
- The two environments share the mathematical model (independent code paths and random
  streams, not independent assumptions).
- The salience model is a one-dimensional Bernoulli-retrieval process; the saturating map
  of Proposition 2 is a deterministic mean field whose separatrix noise can cross.
- The provenance model is a tree; mixed-source summaries make it a DAG in which residual
  content is at least as large as the tree formula.
- Exponential score laws and a common exponent κ are convenient closures; heterogeneous
  exponents are solved numerically, not in closed form.
- A first independent third-party verification (7.8/10) and a Round 2 independent
  re-audit of the revised release (9.0/10: 0 fatal, 0 major, 0 unresolved) were performed
  and their defects fixed (including N1); a third re-audit of the N1 fix, human peer
  review and any real-assistant experiment have not been performed; all numerical checks
  are author-side.

## 8. AI use disclosure

This study was carried out under the author's direction with the assistance of an AI agent
(model formulation, implementation, experiments, analysis, figures, tables, drafting and
number verification). The author reviewed the results and limitations and takes full
responsibility for the content.

English | [한국어](README.ko.md)

# 2026-12 — Race to the bottom or shared standard: early deployment competition, audit collapse and the thresholds for shared AI safety standards

**Research question (one sentence)**: In a deployment-speed race between frontier AI firms, when does safety auditing collapse to zero, when can a shared safety standard be sustained by repetition, which regulatory instrument achieves the social optimum at least cost, how should a limited audit budget be allocated across asymmetric firms, and when does a noisy audit separate real compliance from safety-washing?

- Author: TechforHuman (@NewtechforLife) · Independent Researcher
- Study folder: `studies/2026-12-ai-race-safety-standards/` (Study 24, `S24`)
- Status: first-round third-party independent adversarial verification completed 2026-12-23 (8.0/10, conditional hold: 1 major M-1, 12 minor m-1..m-12); all 13 defects fixed and recorded in `audit_response.md`. A second-round independent re-audit of the revised manuscript was completed 2026-12-23: **9.2/10, publishable** (0 fatal, 0 major, 0 unresolved Round 1 defects; 4 new minor items N-1, N-2, N-3, N-4 closed in this closing revision). A third-round re-audit of this closing revision, human peer review, and a real firm-data or field experiment have not been performed. See `AUDIT_CHECKLIST.md`.
- Title (ko): 바닥으로의 경쟁인가 공동 기준인가: AI 조기 배포 경쟁, 감사 붕괴와 공동 안전 기준의 임계

## Real-world value and impact (rule 11)

Frontier AI firms compete on release speed while safety audits, evaluations and third-party
checks take time; the worry that this race funds a "race to the bottom" is central to
current AI governance. This study turns that worry into five closed-form thresholds that a
regulator, a standards body or a firm can recompute with its own numbers: the collapse
condition $R\ge 4\beta H$ for auditing (and the size of the Nash–optimum gap, divided into
a liability part and a race part); the discount threshold $\delta^{\star}=(c-pL)/(pF)$ and
the equivalent detection / reputation / sanction thresholds that let a shared standard be
sustained by repetition; the instrument switch harms $H_{NS}, H_{ST}, H_{TM}, H_{MI}$ that
order ex-post sanction, third-party public audit, mandatory delay and liability insurance
by social cost; the leader–follower audit gap $(1-\beta)H_i/k_i$ and the KKT water-filling
rule $\mu$ for a limited audit budget across asymmetric firms; and the separating threshold
$q^{\star}$ and mixed-equilibrium compliance share $x^{\star}$ under a noisy audit with
false positives and misses. A regulator can plug its harm level, sanction cap or budget
into these formulas and read off the decision; a standards body can see which combination
of detection probability and reputation loss makes a standard self-enforcing; a firm can
tell whether its release race has crossed the collapse boundary. All parameters are
illustrative settings, not estimates of any real firm.

## What is inside

| Path | Role |
|---|---|
| `src/theory.py` | closed forms for Propositions P1–P5 |
| `src/env_continuous.py` | environment A (contest, asymmetric firms, inspection draws, numpy PCG64) |
| `src/env_market.py` | environment B (repeated-game paths, instrument costs, noisy audit, MT19937) |
| `src/experiments.py` | condition registry (104 conditions), per-condition parts, deterministic merge |
| `src/code_hash.py` | AST-normalized code hash (docstrings/comments ignored) for `code_sha256` provenance |
| `src/verify_theory.py` | 13 independent-route verification groups (1103 checks) |
| `src/formula_claims.py` | 18 statement-level checks of printed display formulas |
| `src/build_tables.py` | macros (227), 10 generated tables, macro claims |
| `src/check_numbers.py` | number audit + static pre-gates G1–G4 + ZIP byte-identity gate |
| `src/verify_bib.py` | live arXiv/Crossref bibliography verification (31 entries) |
| `src/make_figures.py` | 4 deterministic figures (copied to `paper/figures/`) |
| `src/build_package.py` | public package `race_safety_package.zip` |
| `tests/` | pytest unit/integrity tests (54 tests incl. 4 code-hash tests, printed-statement regressions, 14 Round 1 audit regression tests and 4 Round 2 regression tests) |
| `results/` | merged JSON + 104 resumable part files + verification records |
| `paper/` | `main.tex`, `macros.tex`, `tables/`, `refs.bib`, `main.pdf` (17 pages) |
| `manuscript_kr.md` | Korean summary (1. 연구주제 / 2. 연구목적 / 3. 결론 in plain language) |
| `AUDIT_CHECKLIST.md` | release checklist with ticked items and written waivers |
| `independent_verification_report.md` | third-party independent verification report (Round 1 and Round 2, kept unmodified) |
| `audit_response.md` | item-by-item response to M-1 and m-1..m-12 and to the Round 2 items N-1, N-2, N-3, N-4 with re-verification evidence |

## Key numbers (all illustrative model values)

| Proposition | Baseline result |
|---|---|
| P1 deployment race | $H=30$, $B=15$; $a^{\star}=0.2347$, $a^{o}=0.60$, gap $0.3653$, welfare loss $6.67$; collapse boundary $R_{\rm col}=60$ (harm boundary $H_{\rm col}=5$); $a^{\star}$ at $R=5,20,40,58$: $0.2659, 0.1783, 0.0821, 0.0077$, zero at $R=60$ |
| P2 shared standard | $\delta^{\star}=0.70$ at $c=6,p=0.25,L=10,F=20$; discounted surplus $2.5$ at $\delta=0.8$; policy thresholds $p_{\min}=0.2308$, $F_{\min}=17.5$, $L_{\min}=8.0$, $c_{\max}=6.5$; autonomous at $c=2$, no discount sustains at $c=7.5$ |
| P3 instrument ladder | $J^{o}=42.00$; $J_N=48.48$, $J_S=46.12$, $J_T=45.78$, $J_M=44.00$, $J_I=45.70$ (mandate optimal at $H=60$); switch harms $H_{NS}=10.83$, $H_{ST}=31.67$, $H_{TM}=46.48$, $H_{MI}=81.52$ |
| P4(a) asymmetric firms | leader $a_1^N=0.1000$ vs $a_1^{o}=0.2500$ (gap $0.1500$), last firm $0.0160$ vs $0.0400$ (gap $0.0240$); ratio $6.25$; weighted total gap $0.0917$; harm $46.94$ vs $42.35$ |
| P4(b) KKT water-filling | $x=(7.5,3.75,2.25,1.8,1.2)$; $\mu=1.5432$, $\psi=0.0514$, 4 active firms; $p=(0.7942,0.5885,0.3141,0.1427,0)$; $e=(1.5811,0.8879,0.3771,0.1539,0)$; prevented harm $9.1273$ |
| P5 noisy audit | $G=5.0$, $T=29.50$, $\Delta D=50$; $q^{\star}=0.1695$, $x^{\star}=0.6579$; cost at threshold $37.34$ each; $J=27.11$; commitment margin $47.80$; at $\theta=0.5$: $q^{\star}=0.2439$, $x^{\star}=0.5357$ |

Simulation: 104 conditions × 30 seeds (20 P1, 18 P2, 24 P3, 12 P4(a), 12 P4(b), 18 P5),
2000 bootstrap resamples, SEED_STRIDE = 1000 (non-overlapping replicate windows);
merged JSON SHA-256
`782c004df6b3dabfb6b86ce41ed0874f03a9473dfac13e02399def0c02d6a5e6` (first 8 `782c004d`),
byte-identical on two forced re-runs. Maximum deviations between simulated mean and closed
form: P1 0.15527, P2 0.02236, P3 0.37567, P4(a) 0.26333, P4(b) 0.00054, P5 0.14985.

## Validation status (as of 2026-12-23)

| Item | Status | Evidence |
|---|---|---|
| Closed-form theory (Propositions P1–P5) | measured (author-side) | proofs in Appendix A; `src/verify_theory.py` 13 groups, 1103 checks, 0 failures, worst residual 1.3e-08 |
| Comparative statics and boundaries | measured (author-side) | central finite-difference sign check for every parameter of every printed comparative-statics claim; both sides of every boundary sampled (collapse $R=4\beta H$, $\delta^{\star}$, $c=pL$, $c=p(L+F)$, $H_{NS}, H_{ST}, H_{TM}, H_{MI}$, $H=k\bar m$, $x_i=\mu$, $G=0$, $T=0$, $q^{\star}=1$, $\theta\Delta D=A$, enforcement boundary) |
| Two CPU environments | measured | 104 conditions × 30 seeds; environment A PCG64, environment B MT19937; max deviation 0.00054 (P4b) to 0.37567 (P3) |
| Deterministic merge and provenance | measured | `--force` twice → merged JSON byte-identical (SHA-256 above); `--check` 0 problems; AST-normalized `code_sha256` |
| Formula claims | measured | 18 display formulas matched to `main.tex` and theory at 3 parameter points |
| Number audit | PASS | `python3 src/check_numbers.py --json` → PASS (0 mismatches, 227 macros, 10 tables, 4 figures, 17-page PDF) |
| Static pre-audit gates G1–G4 | PASS | 0 findings (vacuous tests, manuscript status vs `RESEARCH_INDEX.json`, figures vs `make_figures.py`/`paper/figures`, privacy/paths) |
| Unit tests | PASS | `python3 -m pytest -q tests` → 54 passed |
| Bibliography | PASS | 31 entries (10 arXiv, 21 DOI), all matched live to arXiv/Crossref and all cited |
| ZIP byte-identity | PASS | `src/check_numbers.py` reopens the ZIP and compares every entry with the folder |
| Tectonic build | PASS | `paper/main.pdf`, 17 pages, zero warnings, zero overfull boxes |
| Third-party independent adversarial verification (Round 1) | completed 2026-12-23 — **8.0/10, conditional hold** | separate independent verification agent, isolated copy: 0 fatal, 1 major (M-1), 12 minor (m-1..m-12); all 13 fixed and recorded in `audit_response.md` |
| Second-round independent re-audit of the revised package (Round 2) | completed 2026-12-23 — **9.2/10, publishable** | separate independent verification agent, isolated copy: 0 fatal, 0 major, 0 unresolved Round 1 defects; all 13 Round 1 defects confirmed resolved; 4 new minor items (N-1, N-2, N-3, N-4) closed in this revision (`audit_response.md` §6) |
| Third-round re-audit of the closing revision, human peer review, real firm data, field experiments | not run | rule 5: a separate independent verification agent would re-audit the closing revision; peer review and firm data are out of scope for this study |
| Estimate | none | all numbers are exact model outputs, not estimates |

The rule behind the table: never put what was run and what was only designed in the same
sentence. Separate **measured** / **not run** / **estimate**.

## Reproduce (from this folder)

```bash
python3 -m pytest -q tests
python3 src/verify_theory.py                      # -> results/theory_verification.json
python3 src/experiments.py --force --workers 4    # ~70 s, 104 conditions x 30 seeds
python3 src/experiments.py --merge
python3 src/build_tables.py
python3 src/make_figures.py
cd paper && tectonic -X compile main.tex && cd ..
python3 src/verify_bib.py                         # live arXiv/Crossref check
python3 src/build_package.py
python3 src/check_numbers.py --json               # PASS, 0 mismatches
```

## Known limitations

- The models are deliberate reductions: two symmetric firms in P1 and P2, quadratic audit
  costs, linear accident probabilities, a single scalar harm and a single liability share.
  The contest in P1 is a probabilistic Tullock contest, not a timing game; the repeated
  game in P2 uses a grim trigger.
- P3 compares four stylised instruments with constant administrative costs and interior
  audit levels; real institutions combine the instruments and have non-constant costs.
- P4 assumes that firm choices decouple and that inspection effort maps to detection
  through $p_i=1-e^{-\gamma e_i}$; P5 is a one-shot simultaneous game, so the mixed
  equilibrium is the only equilibrium when enforcement is worthwhile.
- All parameters are illustrative and not estimates of any real system; the two CPU
  environments check the implementation, not the assumptions.
- A first-round third-party independent adversarial audit has been completed (8.0/10,
  conditional hold) and its 13 defects fixed; a second-round independent re-audit of the
  revised manuscript scored 9.2/10 (publishable) with every Round 1 defect confirmed
  resolved, and its four new minor items (N-1, N-2, N-3, N-4) are closed in this revision. A
  third-round re-audit of the closing revision, human peer review and field data have not
  been performed.

## AI use disclosure

This study was carried out under the author's direction with the assistance of an AI agent
(model formulation, implementation, experiments, analysis, figures, tables, drafting and
number verification). The author reviewed the results and limitations and takes full
responsibility for the content.

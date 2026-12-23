English | [한국어](README.ko.md)

# 2026-12 — Who pays when the agent gets it wrong: escrow delays, liability splits and the thresholds for AI agent payment protection

**Research question (one sentence)**: When an AI agent buys, books or pays on a user's behalf, what makes escrow delay, liability-sharing rules, seller bonds or staged payment limits, a limited dispute-mediation budget and noisy dispute mediation efficient, and where are the collapse thresholds?

- Author: TechforHuman (@NewtechforLife) · Independent Researcher
- Study folder: `studies/2026-12-agent-payment-escrow/` (Study 25, `S25`)
- Status: first-round third-party independent adversarial verification completed
  2026-12-23 (6.0/10, conditional hold: 1 fatal C-1, 6 major M-1..M-6, 5 minor
  m-1..m-5); all 12 defects fixed and recorded in `audit_response.md`. A second-round
  independent re-audit by a separate agent scored the revised package **9.2/10,
  publishable** (0 critical, 0 major, 0 unresolved; two new minor items R2-N1, R2-N2),
  and both minor items are closed in this closing revision (`audit_response.md` §6). A
  third-round re-audit of this closing revision, human peer review, real payment data
  and language-model experiments have not been run. The Round 1 report is kept
  unmodified in `independent_verification_report.md`.
- Title (ko): 에이전트가 결제를 틀렸을 때 누가 내는가: 에스크로 지연·책임 분담과 AI 에이전트 결제 보호의 임계

## Real-world value and impact (rule 11)

AI agents now initiate payments on a user's behalf, and the 2026 literature is
documenting the security and identity surface of "agentic commerce". The economic design
question behind it is old but unanswered in closed form: how long should an escrow delay
be, at what transaction value does it pay off, who should carry the loss when an agent
transaction goes wrong, in which order should escrow, staged limits and seller bonds be
used as the value rises, how should a limited dispute-mediation budget be split across
agent classes, and how much review does a noisy mediator need to tell malicious sellers
from friendly fraud? This study answers each with a closed-form threshold that a
platform, an agent provider or a regulator can recompute with its own numbers: the
escrow switch value $V^{*}$ and delay $\tau^{\star}$, the liability-split care wedge and
the participation thresholds $2\theta$ and $H_{\rm col}$ (symmetric care, single-party
entry, zero care), the instrument ladder thresholds $V_{ES}$ and
$V_{SB}$, the KKT water level $\mu$ for a mediation budget and the separating review
threshold $q^{\star}$ for noisy mediation. All parameters are illustrative settings,
not estimates of any real system.

## What is inside

| Path | Role |
|---|---|
| `src/theory.py` | closed forms for Propositions P1–P5 |
| `src/env_continuous.py` | environment A (escrow draws, asymmetric classes, mediation draws, numpy PCG64) |
| `src/env_market.py` | environment B (liability split, instrument ladder, noisy mediation, MT19937) |
| `src/experiments.py` | condition registry (108 conditions), per-condition parts, deterministic merge |
| `src/code_hash.py` | AST-normalized code hash (docstrings/comments ignored) for `code_sha256` provenance |
| `src/verify_theory.py` | 13 independent-route verification groups (1540 checks) |
| `src/formula_claims.py` | 23 statement-level checks of printed display formulas |
| `src/build_tables.py` | macros (241), 10 generated tables, macro claims |
| `src/check_numbers.py` | number audit + static pre-gates G1–G4 + ZIP byte-identity gate |
| `src/verify_bib.py` | live arXiv/Crossref bibliography verification (43 entries) |
| `src/make_figures.py` | 4 deterministic figures (copied to `paper/figures/`) |
| `src/build_package.py` | public package `agent_payment_package.zip` |
| `tests/` | pytest unit/integrity tests (48 tests incl. 4 code-hash tests, printed-statement regressions, macro-wiring tests, pinned-literal negative controls, 15 Round 1 audit regression tests and 2 Round 2 regression tests) |
| `results/` | merged JSON + 108 resumable part files + verification records |
| `paper/` | `main.tex`, `macros.tex`, `tables/`, `refs.bib`, `main.pdf` (18 pages) |
| `manuscript_kr.md` | Korean summary (1. 연구주제 / 2. 연구목적 / 3. 결론 in plain language) |
| `AUDIT_CHECKLIST.md` | release checklist with ticked items and written waivers |
| `independent_verification_report.md` | Round 1 independent verification report (kept unmodified) |
| `audit_response.md` | item-by-item response to C-1, M-1..M-6, m-1..m-5 with fixes, evidence and tests |

## Key numbers (all illustrative model values)

| Proposition | Baseline result |
|---|---|
| P1 escrow delay | $z=7.60$, $\tau^{\star}=2.5352$, $C(\tau_o)=8.5704$ vs $C(0)=20.00$ (saving $11.4296$), $V^{*}=70$, $V_{\rm cap}=1246.6$, $V_E=186.8$; $\tau^{*}$ at $V=50,200$: $0, 1.6012$; capped $\tau_{\max}=1.5$: $\tau_o=1.50$, cost $9.7227$ |
| P2 liability split | $a^N=u^N=0.2308$, $a^{o}=u^{o}=0.3750$, $J=40.8284$ vs $J^{o}=37.5000$ (wedge $3.3284$), $\theta=20.0$, $2\theta=40.0$, $H_{\rm col}=50.0$; three participation regimes: both active iff $H_p>H_{\rm col}$, single-party entry for $2\theta<H_p\le H_{\rm col}$ ($a=\min\{1,H_p/(2k)\}$, $J=\frac{k}{2}a^2+H(1-a)$: that is $a=H_p/(2k)$, $J=H_p^2/(8k)+H(1-H_p/(2k))$ for $H_p\le 2k$, and $a=1$, $J=k/2$ for $2k<H_p\le H_{\rm col}$), zero care for $H_p\le 2\theta$; $\gamma=0.2$ gives $H_p=48$ (single entry: $a^{\rm eq}=0.2400$, $u^{\rm eq}=0$, $J^{\rm eq}=48.4800$; the interior formula $0.1935$ violates participation since $ka^N=19.35<\theta=20$); $\gamma=0.1$: $a=0.2126$; $s=0.3$: $u^{\rm eq}=0.42$; $k_A=80,k_U=140$: $a^{\rm eq}=0.3750$; $H=40$: zero care, $J=40.00$; $H=50$: boundary both; $H=55,70,90$: $0.2157,0.2593,0.3103$; split threshold $H/k=2/3$ ($0.6667$), corner crossover $\sqrt{3}-1=0.7321$ |
| P3 instrument ladder | $V^{*}=70.0$, $V_{\rm cap}=267.65$, $V_{ES}=1872.66$, $V_S=2083.33$, $V_{SB}=3125.00$; $m_E=0.010095$, $c_0=4.7981$; slopes $a/L_{\max}=0.0060$, $r/\theta=0.0020$; baseline (V=1000): $C_0=50.00$, $C_E=14.8929$, $C_S=17.3205$, $C_B=27.00$ |
| P4(a) asymmetric classes | $H=(720,720,450,300,240)$, leader class 2 ($H/k=0.600$), $a^N=0.2400$, $a^{o}=0.6000$, gap $0.3600$; last class $0.1600/0.4000/0.2400$; leader-to-last ratio $1.50$ ($a^N_{\rm leader}/a^N_{\rm last}$, all 12 conditions fixed); sum of gaps $1.3830$; harm $1954.56$ vs $1241.40$; at $D=200$ the capped-social regime gives $H/k=1.20$ and the gap rises to $0.5200$ |
| P4(b) mediation water-filling | $x=(36.00,36.00,22.50,15.00,12.00)$, $\mu=12.1478$, 4 active classes, $e=(21.7274,21.7274,12.3273,4.2180,0)$, prevented $1218.1733$, residual $1211.8267$ (share $0.5013$); $B=30$: $\mu=18.6688$, 3 active; $B=120$: $\mu=6.6506$, 5 active |
| P5 noisy mediation | $\alpha_F=0.0800$, $\theta_{\rm req}=0.1957$, $\delta^{\star}=0.1258$, $q^{\star}=0.1344$, $t^{\star}=0.8043$; $q^{\star}$ at $V=50,200$: $0.1887, 0.0804$; $V_b=16.49$ (zero-review boundary; $q^{\star}$ rises continuously from zero there, peak $0.1964$ near $V=38.4$); $q^{\star}$ at $S=80$: $0.0818$ |

Simulation: 108 conditions × 30 seeds (20 P1, 18 P2, 28 P3, 12 P4a, 12 P4b, 18 P5),
2000 bootstrap resamples, SEED_STRIDE = 1000 (non-overlapping replicate windows); the P2
simulation evaluates the equilibrium care $(a^{\rm eq},u^{\rm eq})$; merged
JSON SHA-256
`855612c32e36a32e9c411102f842c664e7c2878d81562453e6c3303dbac0256e` (first 8 `855612c3`),
byte-identical on two forced re-runs. Maximum deviations between simulated mean and
closed form: P1 0.11547, P2 0.15191, P3 1.6630, P4(a) 5.685, P4(b) 0.00054, P5 0.03793.

## Validation status (as of 2026-12-23)

| Item | Status | Evidence |
|---|---|---|
| Closed-form theory (Propositions P1–P5) | measured (author-side) | proofs in Appendix A; `src/verify_theory.py` 13 groups, 1540 checks, 0 failures, worst residual 3.7e-07 (incl. the corner witness $\theta>k/2$, $H_p>2k$ where the entrant's care is capped at one) |
| Comparative statics and boundaries | measured (author-side) | central finite-difference sign check for every parameter of every printed comparative-statics claim; both sides of every boundary sampled (escrow switch $z=1$, cap $V_{\rm cap}$, break-even $V_E$, single-entry threshold $H_p=2\theta$, participation threshold $H_p=H_{\rm col}$, domain edge $sH_p=k_A$, branch switches $V_S, V_{\rm cap}, V_{ES}, V_{SB}$, audit caps $H/k=1$ and $1/\beta$, active-set boundary $x_i=\mu$, zero-review boundary $\theta_{\rm req}=\alpha_F$) |
| Two CPU environments | measured | 108 conditions × 30 seeds; environment A PCG64, environment B MT19937; the P2 simulation runs at the equilibrium care; max deviation 0.00054 (P4b) to 5.685 (P4a) |
| Deterministic merge and provenance | measured | `--force` twice → merged JSON byte-identical (SHA-256 above); `--check` 0 problems; AST-normalized `code_sha256` |
| Formula claims | measured | 23 display formulas matched to `main.tex` and theory at 3 parameter points |
| Number audit | PASS | `python3 src/check_numbers.py --json` → PASS (0 mismatches, 241 macros, 10 tables, 4 figures, 18-page PDF) |
| Static pre-audit gates G1–G4 | PASS | 0 findings (vacuous tests, manuscript status vs `RESEARCH_INDEX.json`, figures vs `make_figures.py`/`paper/figures`, privacy/paths) |
| Unit tests | PASS | `python3 -m pytest -q tests` → 48 passed (31 original + 15 Round 1 audit regression tests + 2 Round 2 regression tests) |
| Bibliography | PASS | 43 entries (16 arXiv, 27 DOI), all matched live to arXiv/Crossref and all cited |
| ZIP byte-identity | PASS | `src/check_numbers.py` reopens the ZIP and compares every entry with the folder |
| Tectonic build | PASS | `paper/main.pdf`, 18 pages, zero warnings, zero overfull boxes |
| First-round third-party independent adversarial verification | completed 2026-12-23 | separate independent verification agent, isolated copy: **6.0/10, conditional hold**, 1 fatal (C-1), 6 major (M-1..M-6), 5 minor (m-1..m-5); gates PASS; tamper detection 17/20; report kept unmodified in `independent_verification_report.md` |
| Round 1 defect fixes (12/12) | fixed and locally re-verified | `audit_response.md`; every defect has a code/manuscript fix, a regression test where applicable, and gate evidence |
| Second-round independent re-audit (Round 2) | completed 2026-12-23: **9.2/10, publishable** | separate independent verification agent, isolated copy: 0 critical, 0 major, 0 unresolved Round 1 defects; all 12 Round 1 defects confirmed resolved; gates PASS; tamper detection 19/21 (20/21 with the ZIP gate); two new minor items R2-N1 (Proposition 2(c)(ii) care cap) and R2-N2 (status-block test scope); report appended to `independent_verification_report.md` |
| Round 2 minor items R2-N1, R2-N2 (2/2) | fixed and locally re-verified | `audit_response.md` §6: Proposition 2(c)(ii) printed with $a=\min\{1,H_p/(2k)\}$ and $J=\frac{k}{2}a^2+H(1-a)$ (corner §4 added to the verifier and a regression test), status-block test sliced to the top block with an A15-style negative control; 1536 → 1540 checks, 46 → 48 tests |
| Third-round re-audit of this closing revision | not run | a further independent re-audit of the R2-N1/R2-N2 closing revision has not been performed |
| Human peer review, field data, LLM experiment | not run | out of scope for this study |
| Estimate | none | all numbers are exact model outputs, not estimates |

The rule behind the table: never put what was run and what was only designed in the same
sentence. Separate **measured** / **not run** / **estimate**.

## Reproduce (from this folder)

```bash
python3 -m pytest -q tests
python3 src/verify_theory.py                      # -> results/theory_verification.json
python3 src/experiments.py --force --workers 4    # 108 conditions x 30 seeds
python3 src/experiments.py --merge
python3 src/build_tables.py
python3 src/make_figures.py
cd paper && tectonic -X compile main.tex && cd ..
python3 src/verify_bib.py                         # live arXiv/Crossref check
python3 src/build_package.py
python3 src/check_numbers.py --json               # PASS, 0 mismatches
```

## Known limitations

- The models are deliberate reductions: one hazard rate and deterministic friction in the
  escrow model; two caring parties with quadratic costs and a single platform share in
  the liability model; constant administrative costs, a deterministic seller bond and
  four stylised instruments in the ladder; five agent classes with exponential residual
  losses in the mediation problem; a linear ROC from uniform evidence in the noisy
  mediation model.
- Platform care, a seller's choice between honest and fraudulent trade beyond the bond,
  repeated transactions, reputation and the agent's own misbehaviour (unauthorised
  purchases) are not modelled; the seller side enters only through the bond and the
  penalty.
- All parameters are illustrative and not estimates of any real system; the two CPU
  environments check the implementation, not the assumptions.
- A first-round third-party independent adversarial audit (rule 5) was performed on the
  earlier version (6.0/10, conditional hold) and its twelve defects were fixed; a
  second-round independent re-audit of the revised package scored 9.2/10 (publishable)
  and its two new minor items are closed in this revision. A third-round re-audit of
  this closing revision, human peer review, field data and language-model experiments
  have not been performed.

## AI use disclosure

This study was carried out under the author's direction with the assistance of an AI agent
(model formulation, implementation, experiments, analysis, figures, tables, drafting and
number verification). The author reviewed the results and limitations and takes full
responsibility for the content.

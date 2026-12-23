English | [한국어](README.ko.md)

# 2026-12 — False-alarm fatigue, equity gaps and human-review thresholds in AI clinical triage

**Research question (one sentence)**: When AI diagnostic and triage tools alert under
clinician fatigue, how do false-alarm fatigue and group differences in prevalence and
signal separation create missed-case and equity gaps, and what alert thresholds,
group-specific cuts, triage ladders, review budgets and separation levels make human
re-review effective?

- Author: TechforHuman (@NewtechforLife) · Independent Researcher
- Study folder: `studies/2026-12-clinical-triage-fairness/` (Study 26, `S26`)
- Title (ko): AI 임상 진단·트리아지 보조의 오경보 피로·형평성 격차와 인간 재검토 임계
- Status (2026-12-23): **Round 2 independent re-audit 9.0/10 — publishable (0 critical, 0 major); minor items R2-N1 to R2-N3 closed in this closing revision**
  (Round 2 독립 재감사 9.0/10 공개 가능(치명 0·중대 0), 경미 R2-N1~R2-N3 마감). Round 1 of the
  third-party independent adversarial verification (rule 5) was performed by a separate
  agent in an isolated copy: 7.0/10, conditional hold, 4 major defects (M1–M4) and 11
  minor defects (m1–m11) plus 7 undetected reconciled-tamper layers (m11). All 15 defects
  and the tamper layers were fixed and recorded in `audit_response.md`. A separate
  independent verification agent that took no part in the fixes then re-audited the
  revised package: **9.0/10, publishable** (0 critical, 0 major; minor R2-N1, R2-N2,
  R2-N3), and the three minor items are closed in this closing revision
  (`audit_response.md` §6). All local gates pass on the closing package: 108 conditions
  × 30 seeds, byte-identical merged JSON on two forced re-runs, 3740 verification
  checks (424 definitional identities counted separately, 3316 independent-route
  checks) with 0 failures, live bibliography verification (42 entries), number audit
  PASS, zero LaTeX warnings, 62 tests. A third-round re-audit of this closing revision,
  human peer review, real clinical/patient data and LLM-agent experiments have **not**
  been performed.

## Real-world value and impact (rule 11)

AI diagnostic and triage tools now flag patients in emergency departments and clinics,
and their warnings can bury clinicians under false alarms while missing the patients
who most need review. This study turns five clinical design decisions into closed-form
thresholds a hospital, a triage vendor or a regulator can recompute with its own
numbers: (1) the optimal alert threshold under fatigue cost and a fatigue capacity, and
the fixed-cost boundary at which the alert programme collapses; (2) the FNR gap left by
a common threshold when the vulnerable group's case signal is noisier, the
group-specific thresholds, the FNR-equalising offset, and the threshold below which the
vulnerable group's screening benefit turns negative; (3) the risk-stratified triage
ladder of auto-pass, nurse review, physician review and direct work-up with its switch
risks and skip conditions; (4) KKT water-filling of a limited physician review budget
across five patient classes against equal, volume-proportional and volume-first
benchmarks on named bases; (5) the largest admissible evidence spread for effective
noisy re-review ($\delta<\delta_{\max}$), its collapse boundary in delay cost
(continuous, with a finite effort there), and the under-review band caused by
overconfidence. All parameters are illustrative settings,
not estimates of any real system.

## What is inside

| Path | Role |
|---|---|
| `src/theory.py` | closed forms for Propositions P1–P5 (`Params`, `P` baseline) |
| `src/env_triage.py` | environment A (score draws for P1, ladder P3, review P4; numpy PCG64) |
| `src/env_clinic.py` | environment B (two-group P2 and noisy re-review P5; MT19937) |
| `src/experiments.py` | condition registry (108 conditions), per-condition parts, deterministic merge |
| `src/code_hash.py` | AST-normalized code hash (docstrings/comments ignored) for `code_sha256` provenance |
| `src/verify_theory.py` | 11 independent-route verification groups (3740 checks, of which 424 are definitional identities and 3316 are independent-route checks) |
| `src/formula_claims.py` | 23 statement-level checks of printed display formulas |
| `src/build_tables.py` | macros (419), 9 generated tables, macro claims |
| `src/check_numbers.py` | number audit + static pre-gates G1–G4 + ZIP byte-identity gate |
| `src/verify_bib.py` | live arXiv/Crossref bibliography verification (42 entries) |
| `src/make_figures.py` | 4 deterministic figures (copied to `paper/figures/`) |
| `src/build_package.py` | public package `clinical_triage_package.zip` |
| `tests/` | pytest unit/integrity tests (62 tests: 56 study tests, 4 code-hash tests, 2 skeleton tests; pinned macro bindings, math-literal inventory, document-number and direction-phrase pins in `tests/pins/`; derived-only value pins recomputed independently) |
| `results/` | merged JSON + 108 resumable part files + verification records |
| `paper/` | `main.tex`, `macros.tex`, `tables/`, `refs.bib`, `figures/`, `main.pdf` (18 pages) |
| `manuscript_kr.md` | Korean summary (1. 연구주제 / 2. 연구목적 / 3. 결론 in plain language) |
| `AUDIT_CHECKLIST.md` | release checklist with ticked items and written waivers |

## Key numbers (all illustrative model values)

| Proposition | Baseline result |
|---|---|
| P1 alert fatigue | $z=0.4386$, $t^{\star}=1.6484$, $C(t^{\star})=3.9035$ (saving $Lp-C(t^{\star})=1.0965$; constrained NB $1.0570$), $t_{\rm cap}=2.0690$ binds ($\kappa_s=0.1827$), $t_o=2.0690$, $C(t_o)=3.9430$, $\mathrm{NB}=1.0570>\phi=0.9$; $p=0.02,0.10,0.20$: $t^{\star}=3.5431,0.1539,0$; $L=50,200$: $t^{\star}=3.0346,0.2621$; $L=300$: $t^{\star}=0$, $t_o=2.0690$; $c=3,12$: $0.2621,3.0346$; $\beta=0.3,0.7,0.85$: $1.9071,1.6257,1.9570$; $\kappa=0.05,0.25,0.60$: $t_o=2.9444,1.6484,1.6484$; $\phi=1.10$: collapse |
| P2 two-group equity | $\kappa_V=0.4724$, $t_M^{\star}=1.2625$, $t_V^{\star}=2.7625$, $\bar t^{\star}=1.4856$, $G(\bar t^{\star})=0.2510$ ($0.5276$ at $t=0$), $\Delta C=0.0711$, $t_{{\rm be},V}=1.3762$, $NB_V(\bar t^{\star})=0.0717$; $t_M^{\star}-\Delta=-0.2375<0$, floor $t_V=\max\{0,t_M^{\star}-\Delta\}=0$ binds, residual gap $0.0595$; $\Delta=2$: $\bar t=1.5329<t_{\rm be}=1.8762$, NB $-0.1921$; $\Delta=2.5$: gap $0.3254$, $\Delta C=0.1300$; $p_M=0.10$: NB $-1.2581$; $\pi_V=0.1$: NB $-0.0038$; $\beta=0.7$: $t_V^{\star}=4.4827$, NB $-0.5645$ |
| P3 triage ladder | $\rho_1=26.67$, $\rho_2=80.00$, $\rho_3=160.00$, $r_{01}=0.1333$, $r_{12}=0.4000$, $r_{23}=0.8000$, all four active, $C_{\rm pop}=43.7333$; exact envelope condition (P3(b)): nurse $\max\{r_{01},0\}<\min\{r_{12},r_{13},1\}$, physician $\max\{r_{12},r_{02},0\}<\min\{r_{23},1\}$ (ICER order alone is not sufficient); $c_p=48$ skips physician ($r_{12}=0.5333>r_{23}=0.4000$, $C_{\rm pop}=44.9333$); $L=100$ leaves work-up unreachable ($r_{23}=1.6$, $C_{\rm pop}=33.2667$); boundaries $c_p=24$ (nurse) and $c_p=46$ (physician); $L=600$: $C_{\rm pop}=51.9111$ |
| P4 review budget | $H=(150,300,750,480,495)$, $x=(1.50,3.00,7.50,4.80,4.95)$, leader class 3, $x_{\rm leader}/x_{\rm last}=1.5152$; $\mu=3.7721$, active classes 3–5, $e=(0,0,68.73,24.10,27.18)$, $R_{\rm wf}=1581.63$ (prevented $593.37$, share $0.2728$); $R_{\rm eq}=1710.92$, $R_{\rm prio}=2070.18$, $R_{\rm prop}=1909.37$; $7.56\%$ lower residual harm than equal split, extra prevented share $0.0594$ of $H_{\rm tot}=2175$; $B=470$: all five active ($\mu=1.4879$, share $0.6579$, $12.43\%$); entry of class 5 at $B=41.55$; $v=1$: $e_5=0.00$, ratio $3.788$ |
| P5 noisy re-review | $\delta_{\max}=0.1684$, $\delta=0.12$ effective ($B=1.1500$, cost $3.8500$ vs $5.00$); $q^{\star}=3.1676$, $G^{\star}=0.8324$, $\delta(q^{\star})=0.0421$, $h_{\rm col}=1.2737$ ($y_2=18.6470$; at the boundary $q^{\star}=\ln y_2/\kappa=2.9257$); $h=1.2$: $G^{\star}=0.2177$; $h=1.3$: $G^{\star}=-0.0768$; $\kappa=0.5$: $h_{\rm col}=0.6368$; $\rho=0.5$: $\delta_{\max}^b=0.0615$ (band $0.1069$); $\rho=0.8$: $0.1250$; overclaim $\delta_c=0.10<\delta_{\max}\le\delta_t=0.25$: cost $6.375$, benefit $-1.375$ |

Simulation: 108 conditions × 30 seeds (22 P1, 20 P2, 22 P3, 23 P4, 21 P5; environment
A PCG64 for P1/P3/P4 and environment B MT19937 for P2/P5; 200,000 patients per seed;
2000 bootstrap resamples; SEED_STRIDE = 1000, non-overlapping replicate windows; SEED_BASE
2026122601). Merged JSON SHA-256
`82841fbe00e1ace9c943e4e9ea6e693f0afb505ca3031f7f3e0f2cc75e9ddd72` (first 8 `82841fbe`),
byte-identical on two forced re-runs; `--check` 0 provenance problems; AST-normalized
code_sha256 `b7559e74c0341da21bdeb57afdab5d41b82496e207ccf8fe825cef90679d5a09`.
Maximum deviations between simulated mean and closed form: P1 0.02686, P2 0.01518,
P3 0.02373, P4 8.75921, P5 0.01015. Theory verification record SHA-256
`0371f865ba0f773b5650dabc7ff8d167542b4f7d81aa8167bf53c0e7baeada49`
(11 groups, 3740 checks, 0 failures, worst residual 1.6e-07).

## Validation status (as of 2026-12-23)

The rule behind the table: never put what was run and what was only designed in the same
sentence. Separate **measured** / **not run (design only)** / **estimate**.

| Item | Status | Evidence |
|---|---|---|
| Closed-form theory P1–P5 | measured | `src/theory.py`; `src/verify_theory.py` → 11 groups, 3740 checks (424 definitional identities, 3316 independent-route checks), 0 failures, worst residual 1.6e-07 (two identical runs) |
| Two CPU simulation environments | measured | `src/env_triage.py`, `src/env_clinic.py`, `src/experiments.py` → 108 conditions × 30 seeds, merged JSON SHA-256 `82841fbe…`, `--check` 0 provenance problems |
| Unit / integrity / regression tests | measured | `python3 -m pytest -q tests` → 62 passed |
| Number audit | measured | `python3 src/check_numbers.py --json` → PASS, 0 mismatches (419 macros, 9 tables, 4 figures, 23 formula claims, 18-page PDF), G1–G4 0 findings |
| Bibliography | measured | `python3 src/verify_bib.py` → PASS 42/42 matched live (arXiv 18, DOI 24), 42 cited |
| LaTeX build | measured | `tectonic -X compile main.tex` → `paper/main.pdf`, 18 pages, 0 warnings |
| Package ZIP | measured | `python3 src/build_package.py` → entry bytes equal folder files, `testzip()` None |
| Third-party independent adversarial verification (rule 5), Round 1 | measured — 7.0/10, conditional hold | separate verification agent, isolated copy: `independent_verification_report.md`; 4 major (M1–M4) and 11 minor (m1–m11) defects plus 7 undetected reconciled-tamper layers; all fixed in `audit_response.md` |
| Round 2 independent re-audit of the fixes (rule 5) | measured — 9.0/10, publishable | separate independent verification agent (no part in the fixes), isolated copy: 0 critical, 0 major; minor R2-N1, R2-N2, R2-N3; 2,737 independent re-derivation fields with 0 mismatches; all gates PASS; minor items closed in `audit_response.md` §6 |
| Third-round re-audit of this closing revision | not run (design only) | no further independent re-audit of the closing revision has been performed |
| Human peer review, real clinical / patient data, LLM experiments | not run (design only) | out of scope of this local-complete draft |
| Empirical calibration of $p,\beta,L,c,\kappa,\Delta$ | estimate (none) | illustrative parameters only; no data fitted |

## Reproduce (from this folder)

```bash
python3 -m pytest -q tests
python3 src/verify_theory.py
python3 src/experiments.py --force --workers 4
python3 src/experiments.py --merge && python3 src/experiments.py --check
python3 src/build_tables.py
python3 src/make_figures.py
(cd paper && tectonic -X compile main.tex --keep-logs && rm -f main.log main.blg)   # Tectonic 0.17.0 on PATH
python3 src/verify_bib.py
python3 src/build_package.py
python3 src/check_numbers.py --json
```

`build_package.py` is the last step that changes files; if any source, table, figure,
manuscript or result file changes afterwards, rebuild the ZIP and re-run the number
audit.

## Known limitations

- The models are deliberate reductions: a power ROC for the alert score (P1); a
  two-group model with a single noise shift $\Delta$, common $\beta$, $L$ and $c$ (P2);
  four linear-cost triage instruments with a uniform case mix (P3); five patient classes
  with exponential residual harm and a single review budget (P4); a capped linear ROC
  from uniform evidence and one review time (P5).
- Alert fatigue is modelled as a cost per false alert and a capacity on the false-alert
  rate, not as a dynamic habit or learning process; clinician override behaviour and
  automation bias are not modelled.
- All parameters are illustrative settings, not estimates of any real clinical system;
  the two CPU environments check the implementation, not the assumptions, and their
  agreement is not independent evidence about the assumptions.
- This closing revision has received a first and a second round of independent adversarial
  verification (Round 1 7.0/10, conditional hold: M1–M4 and m1–m11, all fixed; Round 2
  9.0/10, publishable: 0 critical, 0 major; minor R2-N1 to R2-N3 closed); a third-round
  re-audit of the closing revision, human peer review, real clinical data and LLM
  experiments have not been performed.
- The study page is published at `docs/papers/clinical-triage-fairness.html` (18-page PDF and
  156-entry package under `docs/assets/`); all parameters remain illustrative model values.

## AI use disclosure

This study was carried out under the author's direction with the assistance of an AI
agent (model formulation, implementation, experiments, analysis, figures, tables,
drafting and number verification). The author reviewed the results and limitations and
takes full responsibility for the content.

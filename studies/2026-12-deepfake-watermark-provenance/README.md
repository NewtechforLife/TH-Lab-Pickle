English | [한국어](README.ko.md)

# 2026-12 — What survives the editor: removal attacks, spoofing and the provenance threshold for synthetic media

**Research question (one sentence)**: When is a watermark flag or a signature still evidence for synthetic media — where should the detection threshold sit against false accusations, how costly must removal be before a watermark protects, when does spoofing collapse a positive flag, what embedding strength balances survival against quality, which platform policy and tier thresholds are optimal, and what adoption rate lets "unsigned" mean "synthetic"?

- Author: TechforHuman (@NewtechforLife) · Independent Researcher
- Study folder: `studies/2026-12-deepfake-watermark-provenance/` (Study 23, `S23`)
- Status: first-round third-party independent adversarial verification completed 2026-12-23 (7.0/10, conditional hold: 4 major, 12 minor defects); all 16 defects fixed and recorded in `audit_response.md`; second-round independent re-audit of the revised manuscript completed 2026-12-23 (**9.4/10, publishable**: 0 fatal, 0 major, 0 unresolved Round 1 defects; 2 new minor N-1, N-2 and 1 residual minor R-1), and N-1, N-2, R-1 closed with the Round 2 status synced (`2차 재감사 9.4/10 공개 가능·경미 3건 마감`). A third-round re-audit of this closing revision, human peer review and a real incident-log or field experiment have not been performed. The full report is kept unmodified in `independent_verification_report.md` (Round 1 body plus the appended Round 2 re-audit section).
- Title (ko): 편집을 살아남는 것: 딥페이크 워터마크 제거 공격·스푸핑과 출처 인증 임계

## Real-world value and impact (rule 11)

Watermarking and cryptographic provenance (C2PA-style content credentials) are the two
technical pillars of trust for synthetic media, yet both hinge on thresholds that nobody
has written down in closed form. This study supplies them. A platform that knows its
deepfake prevalence $\pi$, detector power $1-\beta$ and false-positive rate $\alpha$ can
check whether a positive flag is more informative than the prior ($\pi>\pi_c$) and how
much spoofing it can absorb ($\sigma_c$); a platform choosing a policy can read off the
harm $L$ at which ex-post detection and then signature provenance become optimal
($L_{NW}$, $L_{WC}$) and how a false-accusation cap moves its tier thresholds; a standards
body can compare the collapse prior of a statistical watermark ($\pi_c$) with that of a
signed credential ($\pi_c^{\rm cred}$); and a regulator or court learns that "unsigned"
can be treated as "synthetic" only after a much higher adoption rate ($a_{\min}$) than
the one that makes a verified badge trustworthy ($a_{\rm bad}$), with a separate adoption
threshold ($a_{\rm switch}$) at which a strict signature presumption pays. Authentic
creators gain from thresholds that limit false accusations; victims of deepfakes gain
from thresholds that catch enough fakes; courts and election officials gain a
transparent condition under which a flag or a missing signature is evidence at all.
All parameters are illustrative settings, not estimates of any real system.

## What is inside

| Path | Role |
|---|---|
| `src/theory.py` | closed forms for Propositions P1–P5 |
| `src/env_noise.py` | environment A (Gaussian/exp continuous scores, numpy PCG64) |
| `src/env_market.py` | environment B (policy menu, Laplace tiers, ecosystem, MT19937) |
| `src/experiments.py` | condition registry (108 conditions), per-condition parts, deterministic merge |
| `src/verify_theory.py` | 14 independent-route verification groups (4598 checks) |
| `src/formula_claims.py` | 26 statement-level checks of printed display formulas |
| `src/build_tables.py` | macros (220), 10 generated tables, macro claims |
| `src/check_numbers.py` | number audit + static pre-gates G1–G4 + ZIP byte-identity gate |
| `src/verify_bib.py` | live arXiv/Crossref bibliography verification (45 entries) |
| `src/make_figures.py` | 4 deterministic figures (copied to `paper/figures/`) |
| `src/build_package.py` | public package `deepfake_watermark_package.zip` |
| `tests/` | pytest unit/integrity tests (53 tests, incl. 16 audit regression tests and 4 Round 2 regression tests) |
| `results/` | merged JSON + 108 resumable part files + verification records |
| `paper/` | `main.tex`, `macros.tex`, `tables/`, `refs.bib`, `main.pdf` (17 pages) |
| `manuscript_kr.md` | Korean summary (1. 연구주제 / 2. 연구목적 / 3. 결론 in plain language) |
| `AUDIT_CHECKLIST.md` | release checklist with ticked items and written waivers |
| `independent_verification_report.md` | independent verification report: Round 1 body (kept unmodified) + Round 2 re-audit section |
| `audit_response.md` | item-by-item response for Round 1 M-1..M-4, m-1..m-12 and Round 2 N-1, N-2, R-1 with re-verification evidence |

## Key numbers (all illustrative model values)

| Proposition | Baseline result |
|---|---|
| P1 threshold and removal | $t^{\star}=1.6675$, $\alpha^{\star}=0.0477$, power $0.6302$, miss $0.3698$; $x_{\min}=0.3636$, $c_a^{\rm crit}=275.0$, attacker profit $27.27$; signal boundary $s_b=1.634$, prior boundary $\pi_b=0.0264$ |
| P2 spoofing and collapse | $f=0.0298$, $q=0.5856$, $\pi_c=0.0359$, $\sigma_c=0.0324$, $r=0.9893$, $\pi_u=0.8291$; credential branch $q_{\rm cred}=0.0029$, $\pi_c^{\rm cred}=0.9474$ |
| P3 embedding strength | $\beta_{\min}=0.8$, $\beta^{\star}=1.4736$, $M^{\star}=0.5429$, survival $0.4571$, $C^{\star}=1628.65$, $\beta_q=1.5492$; $H_{\rm adopt}=1080.0$, $c_q^{\rm crit}=463.0$; at $D_{\max}=400$: $\beta_{\rm opt}=1.2649$, survival $0.3675$ |
| P4(a) policy menu | $k_W=2.4$, $k_C=25.75$; consistency $2.28<20.60$; $L_{NW}=60.0$, $L_{NC}=542.1$, $L_{WC}=3113.3$; at $L=1000$: $J_N=50.0$, $J_W=12.4$, $J_C=28.25$ (W optimal); at $L=10000$: C optimal |
| P4(b) tier thresholds | $Z=0.6429$, $S_0=0.1183$, cap binds, shift $0.3908$; $t^0=(0.8628,0.9473,1.2402,1.5207)$ to $t^{\star}=(1.2536,1.3381,1.6310,1.9115)$; total cost $50.9608$; volume $0.08=A_{\rm cap}$ |
| P5 partial adoption | $q_u=0.0909$, $q_s=0.9948$; $a_{\min}=0.95$, $a_{\rm bad}=0.05$, $a_{\rm switch}=0.5105$; strict cost $51.0$ vs open $50.0$ at $a=0.50$ |

Simulation: 108 conditions × 30 seeds (21 P1, 20 P2, 18 P3, 20 P4(a), 10 P4(b), 19 P5),
2000 bootstrap resamples; merged JSON SHA-256
`7a2ad6b045f7e73861ea5dbf21c77d4919858e40f2e833345f076658782334da` (first 8 `7a2ad6b0`),
byte-identical on two forced re-runs. Maximum deviations between simulated mean and closed
form: P1 rates 0.00051, P2 posteriors 0.00135, P3 survival 0.00048, P4(a) costs 1.278,
P4(b) tier costs 0.085, P5 posteriors and costs 0.242.

## Validation status (as of 2026-12-23)

| Item | Status | Evidence |
|---|---|---|
| Closed-form theory (Propositions P1–P5) | measured (author-side) | proofs in Appendix A; `src/verify_theory.py` 14 groups, 4598 checks, 0 failures, worst residual 1.5e-07 |
| Comparative statics and boundaries | measured (author-side) | every proposition parameter has a central finite-difference sign check; every boundary sampled on both sides (including the $t^{\star}=s$, $d+\phi=1$, menu consistency, cap and sign boundaries) |
| Two CPU environments | measured | 108 conditions × 30 seeds; environment A PCG64, environment B MT19937; max deviation 0.00135 (posterior) / 1.278 (cost); condition seeds spaced by 1000 so replicate streams do not overlap |
| Deterministic merge and provenance | measured | `--force` twice → merged JSON byte-identical (SHA-256 above); `--check` 0 problems |
| Formula claims | measured | 26 display formulas matched to `main.tex` and theory at 3 parameter points |
| Number audit | PASS | `python3 src/check_numbers.py --json` → PASS (0 mismatches, 220 macros, 10 tables, 4 figures, 17-page PDF) |
| Static pre-audit gates G1–G4 | PASS | 0 findings (vacuous tests, manuscript status vs `RESEARCH_INDEX.json`, figures vs `make_figures.py`/`paper/figures`, privacy/paths) |
| Unit tests | PASS | `python3 -m pytest -q tests` → 53 passed (33 + 16 audit + 4 Round 2 regression tests) |
| Bibliography | PASS | 45 entries (40 arXiv, 5 DOI), all matched live to arXiv/Crossref and all cited |
| ZIP byte-identity | PASS | `src/check_numbers.py` reopens the ZIP and compares every entry with the folder |
| Tectonic build | PASS | `paper/main.pdf`, 17 pages, zero warnings, zero overfull boxes |
| First-round third-party independent adversarial verification | completed 2026-12-23 | separate independent verification agent, isolated copy: 7.0/10, conditional hold, 0 fatal, 4 major (M-1..M-4), 12 minor (m-1..m-12); report preserved in `independent_verification_report.md` |
| Audit response (M-1..M-4, m-1..m-12) | fixed and locally re-verified | all 16 defects fixed in `paper/main.tex`, `manuscript_kr.md`, `src/theory.py`, `src/build_tables.py`, `src/verify_theory.py`, `src/make_figures.py`, `src/experiments.py`, `knowledge/RESEARCH_INDEX.json`; item table and evidence in `audit_response.md` |
| Second-round independent re-audit | completed 2026-12-23 — 9.4/10, publishable | separate independent verification agent, isolated copy: 0 fatal, 0 major, 0 unresolved Round 1 defects, Round 1 m-1..m-12 all resolved; new minor N-1 (lesson range in `AUDIT_CHECKLIST.md`), N-2 (Proposition 2 boundary point `pi=1/(1+d)`), residual minor R-1 (`theory.py` docstring `≤`); tamper tests 18/18 detected |
| Round 2 closing (N-1, N-2, R-1) and status sync (O-1) | fixed and locally re-verified | N-1 `L-149–L-152` + macro-wiring topic; N-2 `σ_c` constant at the boundary `π=1/(1+d)` in `paper/main.tex`, `manuscript_kr.md`, `src/theory.py`; R-1 docstring `≤` / "at or below" unified with Proposition 2; Round 2 9.4/10 status synced across manuscript, READMEs, checklist, audit response and index |
| Third-round independent re-audit of this closing revision | not run | rule 5 recommendation; the Round 2 re-audit covered the revised package before this wording-only closing |
| Platform audit (`platform/audit_repo.py`) | PASS | study tests 53/53, index schema, G1–G5 gates 0 findings, site validator (`--strict`) 0 errors / 0 warnings, privacy scan 0 hits; S23 published to `docs/` |
| Human peer review | not run | — |
| Real deepfake incident log, LLM or human-subject experiment | not run | out of scope; all parameters illustrative |

Grade convention: all numbers are exact functions of the illustrative baseline parameters
[해석] / illustrative model values, not empirical estimates.

## Reproduce (from this folder)

```bash
python3 -m pytest -q tests
python3 src/verify_theory.py                     # 14 groups, 4598 checks, 0 failures (no wall-clock field written)
python3 src/experiments.py --workers 4 --force && python3 src/experiments.py --merge
python3 src/verify_bib.py                        # live arXiv/Crossref check (45 entries)
python3 src/build_tables.py && python3 src/make_figures.py
cd paper && tectonic -X compile main.tex && cd ..   # point to whichever Tectonic binary is installed
python3 src/build_package.py                     # rebuild ZIP (final mutating step)
python3 src/check_numbers.py --json              # PASS (0 mismatches) incl. ZIP identity gate
```

## Known limitations

- All five models are stylised: Gaussian or Laplace scores, a single scalar signal-to-noise
  ratio, exponential erosion of the watermark, linear harm and one false-accusation cost per
  item; all parameters are illustrative and not estimates of any real system.
- Real attackers adapt to the detector and the policy, real transformations are
  heterogeneous across platforms, and real behaviour responds to the policy itself.
- The two CPU environments use independent code paths and generators but implement the same
  mathematical model, so their agreement is an implementation check, not independent
  evidence for the model assumptions.
- A first-round third-party independent adversarial verification was performed (rule 5;
  2026-12-23, 7.0/10, conditional hold) and all 16 defects it found (M-1..M-4, m-1..m-12)
  were fixed and recorded in `audit_response.md`; a second-round independent re-audit of
  the revised manuscript followed (2026-12-23, 9.4/10, publishable) with every defect
  resolved and the three remaining minor items (N-1, N-2, R-1) closed in this revision;
  a third-round re-audit of this closing revision, human peer review and a real
  incident-log or field experiment have not been performed.
- The model does not estimate the base rates or cost parameters needed in practice; it says
  what to measure and how the thresholds move with them.

## AI use disclosure

This study was carried out under the author's direction with the assistance of an AI agent
(model formulation, implementation, experiments, analysis, figures, tables, drafting and
number verification). The author reviewed the results and limitations and takes full
responsibility for the content.

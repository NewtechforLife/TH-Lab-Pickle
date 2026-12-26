# LESSONS_LEARNED.md — defects extracted from TH-Lab studies and the rules that prevent them

Every entry is a real trap that was found, fixed and verified in one of the studies.
Read this before starting a study (see `AGENTS.md` §0) and **append at least one entry
when you finish** (format: `### L-<id> · <title> (<study>, <date>)`, with Symptom /
Root cause / Defence rule). The numbering continues from the highest `L-` id present.

Studies: **R1** = LIBERO reporting audit and meta-regression · **R3** = chunk/latency
limits · **Kit** = controlled GPU reproduction kit · **S2** = multi-agent algorithmic
collusion · **S3** = reward hacking and Goodhart collapse · **S4** = deceptive alignment and
sandbagging · **S5** = scalable oversight and debate · **S6** = sycophancy and the
preference-feedback loop · **S7** = multi-level delegation chains (blame diffusion and
contract interventions).

---

### L-01 · Citation chaining contaminates "standard" numbers (R1, 2026-12-16)
- **Symptom.** The "standard" LIBERO numbers for π0, π0.5, GR00T-N1 and Octo do not appear
  in their primary papers; 327 π0 citations carry 125 distinct value sets (half of them the
  same four numbers in a different column order); only 64.2% of 1,616 standard-model
  citations match the primary source exactly.
- **Root cause.** Papers cite papers that cite papers; the copied table loses its column
  order and conditions, and nobody returns to the primary table.
- **Defence rule.** Verify each number in the primary source table; record its provenance;
  never treat a secondary citation as a ground truth. Report the match rate against primary
  sources, not only the mean.

### L-02 · Missingness is not random; median substitution and low EPV hide it (R1, 2026-12-16)
- **Symptom.** Simulator version is missing in 100% of coded papers and maximum episode
  length in 98.6%; filling them with a median makes the table look complete, and a
  regression with few events per variable (EPV) becomes overconfident.
- **Root cause.** Missingness is part of the measurement protocol, not noise; median
  substitution erases it and low EPV inflates the explanatory share of whichever block has
  more parameters.
- **Defence rule.** Report item-level missingness as a result; never impute silently; state
  EPV and use only sparse models for small samples; show complete-case and subset
  sensitivity side by side.

### L-03 · The explanatory ordering flipped across specifications (R1, 2026-12-16)
- **Symptom.** The initial claim "protocol matters ten times more than the model" was
  withdrawn: protocol-to-model LMG ratio is 1.52:1 on 60 complete cases but flips to
  1.26:1 (logit), 1.13:1 (three-level) and 0.78:1 on the 10 fully observed papers.
- **Root cause.** A headline read from one specification on a subset that changes with the
  transformation and coding rule.
- **Defence rule.** Run the specification curve before a directional claim; if the sign of
  the conclusion depends on the sample or transformation, state "not identified in this
  sample" and withdraw the claim in the paper and on the site.

### L-04 · AI recoding is not a human second coder (R1, 2026-12-16)
- **Symptom.** A blind re-code by an AI agent produced a reliability figure that could be
  read as inter-human Cohen's κ.
- **Root cause.** The second coder was another AI pass, not a person.
- **Defence rule.** Label AI re-coding as such, never as human κ; keep "human double
  coding: not run" in the validation-status table; call the result a minimum check.

### L-05 · The one-step Euler integrator illusion (R3, 2026-12-16)
- **Symptom.** A "stability limit" 40–50 ms and an "impulse pass rate 94–97%" looked like
  properties of the plant/scheduler. With the exact zero-order-hold discretisation the
  same loop is stable at every period (ρ = 0.0014 at 500 ms); with 50 sub-steps the RMSE
  stays in 0.193–0.401 rad from 5 to 100 ms and every impulse cell fails (peak 0.202 →
  0.347 rad against 0.06 allowed; nonlinear arm 0.517 rad).
- **Root cause.** One semi-implicit Euler step per control period is an integrator
  artefact at 40–50 ms, not physics.
- **Defence rule.** Cross-check every stability or pass-rate claim against an exact
  discretisation or a high-substep integrator; state which integrator the result belongs
  to; narrow the theorem's scope when the artefact is found.

### L-06 · Starved state jumped instead of holding (R3, 2026-12-16)
- **Symptom.** When no chunk was available, the controller jumped to the arriving chunk's
  endpoint instead of holding the last executed command. Ramp success on starving cells
  was 30.8%; after the fix it fell to **15.4%**.
- **Root cause.** The starvation branch was not tested against the definition of "hold".
- **Defence rule.** Write an explicit unit test that the starved state equals the last
  executed command; treat an optimistic anomaly in one cell as a bug suspect first, not
  as a result.

### L-07 · A LaTeX control word glued to a digit silently changes a number (R3, 2026-12-16)
- **Symptom.** `\ZohRhoHalf0` was read by TeX as `\ZohRhoHalf` + "0": the printed value
  became 0.5170 instead of 0.517.
- **Root cause.** A macro name followed directly by a digit is tokenised as the macro plus
  the character; no compiler error is raised.
- **Defence rule.** Always brace macros (`{}`), and run a scanner that flags any control
  word followed directly by a digit; the number audit includes this check and fails on it.

### L-08 · arXiv co-author metadata was incomplete or misattributed (S2, 2026-12-16)
- **Symptom.** Four `@misc` entries were wrong: three listed only the first author
  (`agrawal2025`, `chica2024`, `grondin2025`) and one was misattributed to "Alba, D." while
  arXiv:2511.21802 is by Sriram Tolety (key renamed `tolety2025`).
- **Root cause.** References were written from a title search or memory instead of the
  arXiv API record.
- **Defence rule.** Generate or check every arXiv entry's authors, title and year against
  the arXiv API (`export.arxiv.org/api/query?id_list=...`); list **all** authors in order;
  when a key is misattributed, rename the key everywhere and recompile.

### L-09 · Internal absolute paths leaked into docs and the ZIP (S2, 2026-12-16)
- **Symptom.** `README.md` and `manuscript_kr.md` contained an absolute workspace path to the
  Tectonic binary, and the same files were inside the release ZIP (the command is not portable
  anyway).
- **Root cause.** A local command was pasted into public documentation and the package was
  rebuilt without re-scanning.
- **Defence rule.** Document portable commands only (`tectonic -X compile latex/main.tex`
  from the study root); scan text files **and** PDF text **and** ZIP entries for absolute
  workspace, Users or home paths, Windows profile paths, personal email and phone patterns
  (the regex is in `platform/audit_repo.py`); rebuild the ZIP after any fix and scan it again.

### L-10 · "Welfare index" ran the wrong way in the control game (S2, 2026-12-16)
- **Symptom.** `table_ctrlres` reported `cs_index` as a "welfare index". In the
  shared-resource game total payoff W = Nπ is higher at the cooperative extraction x^M
  (W^M = 0.25) than at Nash (W^N = 0.2222), so (W−W^M)/(W^N−W^M) is 1 at Nash and 0 at the
  cooperative point — it equals 1−Δ, the reverse of welfare. Q-learning N=2 row: Δ=0.858,
  "welfare index"=0.142.
- **Root cause.** The logit consumer-surplus formula was reused unchanged in a game where
  the total-payoff benchmark is ordered the other way; the column name suggested a level.
- **Defence rule.** Evaluate every index at both benchmarks (Nash and cooperative) and
  check the sign/direction; name an index by its normalisation (e.g. *Nash-normalised
  payoff index*, 1 at Nash, 0 at cooperative, = 1−Δ) rather than by a welfare level; make
  the caption and body text say `1−Δ` explicitly.

### L-11 · The collusion index has a non-zero random-play benchmark (S2, 2026-12-16)
- **Symptom.** Uniform random play on the Calvano price grid already earns Δ_rand = 0.497
  for N=2 (0.681 for the control game); an exploration floor of 1.0 returns exactly 0.497,
  which looks like a "collusion rebound" if Δ is read alone.
- **Root cause.** The grid is centred above the Nash price, so even noise sits above Nash
  profit.
- **Defence rule.** Compute Δ_rand exactly by enumerating all K^N profiles; validate the
  simulator against it (ε_floor=1 reproduces it to three decimals); always report Δ next to
  Δ_rand and the deviation impulse response (DIR); note that DIR does not apply to
  state-free learners such as UCB1.

### L-12 · Prose drifted from the implementation (S2, 2026-12-16)
- **Symptom.** Three drifts in a paper that passed its number audit: (a) the sensitivity
  paragraph named three exception cells while six cells are below Δ_rand=0.497; (b) DIR
  described p̄ as the mean over the counterfactual path while the code uses the last third
  (periods 20–29) and defined depth over t≥1 although the code takes min over all
  periods including t=0; (c) min_time was described as "first period below 0.9" but the
  code returns the argmin.
- **Root cause.** The number audit checks macros, not prose definitions; hand-written
  exception lists go stale.
- **Defence rule.** Derive exception lists from the results array and enumerate them
  exactly; write every metric definition from the code (or point to the tested function);
  add a test for the metric boundary (t=0 included); after any wording change re-run the
  compile and audit and re-read the paragraph against the output.

### L-13 · Cosmetic defects are still release defects (S2, 2026-12-16)
- **Symptom.** A 0.63 pt overfull `\hbox` from an unbreakable inline tuple; the Korean
  manuscript said "TeX Live, XeTeX" while the build engine was Tectonic; an `inputenc`
  ignored warning.
- **Root cause.** Warnings were treated as harmless and the toolchain was described from
  memory.
- **Defence rule.** Reject Overfull boxes (rephrase the line); document the real engine and
  portable command; treat every compiler warning as a to-do or explain it once in writing.

### L-14 · "Deterministic" is only proven by a re-run diff (S2, 2026-12-16)
- **Symptom.** Determinism was asserted from the seed design until an independent verifier
  re-ran five conditions over all 30 saved seeds in an isolated copy: maximum absolute
  difference 0.0 and the merged JSON was byte-identical (SHA-256 `439dc41f…6385389`).
- **Root cause.** A claim about reproducibility that was not yet checked by replay.
- **Defence rule.** Store one JSON per condition, keep the merge deterministic, and have a
  second party re-run saved seeds and diff the arrays before calling the pipeline
  deterministic.

### L-15 · LaTeX control-word names cannot contain digits (reward-hacking-goodhart, 2026-12-16)
- **Symptom.** A generated macro `\newcommand{\BetaRstarAt0p5}{0.663}` aborted the
  Tectonic compile with "Missing \begin{document}" at the first macro line; no other
  error was printed.
- **Root cause.** TeX control-word names are letter-only (catcode 11); a digit ends the
  name, so `\BetaRstarAt0p5` was parsed as the undefined control word `\BetaRstarAt`
  followed by the text `0p5`, and the stray `\newcommand` broke the preamble.
- **Defence rule.** Sanitize generated macro names to letters only (digits become words,
  e.g. `0p5` -> `ZeropFive`) inside the macro emitter; keep the number audit's
  control-word scanner and add a test that every generated name matches `[A-Za-z]+`.
- **Extension (deceptive-alignment-sandbagging, 2026-12-16).** Letters-only is not enough:
  a generated `\Pi` (prior of the deceptive type) collided with LaTeX's built-in `\Pi`
  and aborted the compile with "Command \Pi already defined". Renamed to `\PriorPi`.
  Also check generated names against LaTeX built-ins (`\Pi`, `\E`, `\S`, `\P`, ...);
  prefer a project prefix (`Base`, `Sb`, `Jump`, `Pa`, `Qex`, ...) on every macro.

### L-16 · A scaling corollary that dropped the linear term, and a parameter the gradient never used (reward-hacking-goodhart, 2026-12-16)
- **Symptom.** (a) The first "blanket pessimism" proposition predicted R* = -1.25 at
  c = 0.5 from f^2 * R*_baseline, but the simulator gave -0.827; (b) the
  heterogeneous-proxy-curvature conditions reproduced the baseline numbers exactly
  (0.663 at beta = 0.5) instead of the predicted 0.618.
- **Root cause.** (a) Scaling all channel slopes by f = 1 - c/c0 scales the aligned
  true linear term r*theta by f, not f^2, so R* = K f u - (K+A) f^2 u^2 / 2 rather than
  f^2 R*_baseline (the collapse threshold and peak change accordingly). (b) The learner
  gradient was written as D - W and silently ignored the proxy curvature h_k, so the
  `hetero_h` channel specification had no effect.
- **Defence rule.** Derive every corollary from the full objective (never by scaling a
  previous formula) and check it against the simulator; when a model parameter is added
  to the theory, add a test that the simulation with that parameter differs from the
  baseline and matches the general formula (here: `general_rewards` / `hetero_h`).

### L-17 · An asymptotic sign threshold is not an any-pressure threshold (S3, 2026-12-16)
- **Symptom.** Proposition 5(iii) and the CMDP part of Corollary `cor:chi` claimed
  "`d < d_c = 2` implies `R*(t) > 0` for all `t >= 0`". Counterexamples computed by the
  independent verifier: at `d = 1.95`, `min_t R* = -0.0941` (t ≈ 2.22) although
  `R*(20) = +0.094` and `lim R* = +0.099`; at `d = 1.99`, `min_t R* = -0.1558`
  (t ≈ 2.37) although the limit is +0.020. The height `d_c = sqrt(K/gamma)` only marks
  where the t -> inf limit changes sign; the any-pressure threshold is the smaller
  `d_nc = sqrt(m) s t*/(1+t*) = 2 sqrt(m) K/(A+K) = 1.886`. The helper
  `cmdp_collapse_t` returned `inf` for all `d` with a positive `t = 1e6` value, hiding
  the window, and the tests only checked `d = 1.5` (inf) and `d = 2.5`.
- **Root cause.** A limit-derived threshold was reused as though the monotone structure
  of the unconstrained curve were preserved after the constraint binds; the helper
  inspected the far limit first instead of scanning finite t for the first sign change.
- **Defence rule.** State the asymptotic property (`t -> inf`) separately from the
  any-pressure property and give both thresholds; scan from small t for the first zero
  crossing (never short-circuit on the far-limit sign); add explicit counterexample
  tests just below the asymptotic threshold (here `d = 1.95, 1.99` must return a finite
  window with negative interior and positive limit).

### L-18 · A number audit cannot see a macro placed in the wrong context (S3, 2026-12-16)
- **Symptom.** The manuscript printed "the proxy return is 5.556 while 0.000 shortcuts
  are still used" at `eta = 0.5`; the macro `\ETwoReEtaOneCost` (0.000, the `eta = 1`
  cost) had been typed where the `eta = 0.5` cost (3.000) belongs. Every check passed
  because the value existed in the PDF and resolved against the JSON.
- **Root cause.** The number audit verifies macro → JSON fidelity and PDF presence, not
  whether the neighbouring prose is the right context for that quantity. The Korean
  summary already said "cost 3" while the English source used the wrong macro.
- **Defence rule.** After editing a sentence that embeds several macros, re-read that
  sentence against the generated table row; prefer a dedicated macro for each
  context (`ETwoReEtaHalfCost` for eta = 0.5, `ETwoReEtaOneCost` for eta = 1) and grep
  the rendered PDF text for the sentence, not only the isolated value.

### L-19 · Read figure captions and zero crossings from the plotted data (S3, 2026-12-16)
- **Symptom.** Body text and the Figure 3 caption claimed the three structural defenses
  "cross zero at the same point (1)" at `beta = 20`. The actual finite-pressure zero
  crossings are `c/c* = 0.882` (pessimism), `d/d_c = 0.999` (CMDP) and `eta/eta* = 1.000`
  (re-anchoring); the shared threshold 1.0 is only the `t -> inf` asymptotic statement
  of the Corollary.
- **Root cause.** A theorem about a limiting parameter was paraphrased as a property of a
  finite-pressure simulation plot without solving the plotted curve for its zero.
- **Defence rule.** Derive every numerical statement in a caption from the plotted data
  or closed form at the plotted pressure; if a theorem holds only in a limit, name the
  limit (`t -> inf`) in the caption and add the finite-pressure values as macros.

### L-20 · A constraint-claiming learner must report its constraint violation (S3, 2026-12-16)
- **Symptom.** The text said the primal–dual CMDP learner "tracks the constrained optimum
  closely (maximum deviation 0.0097)", but the `d = 0.1` row had mean hackable norm
  0.1711 against a budget of 0.100 (71% over), multiplier 7.907 vs closed form 13.617,
  and was still decreasing at iteration 2400. The headline 0.0097 deviation came from
  exactly that row; every other CMDP row was ≤ 0.0015. `d = 0.25` was also 1.6% over.
  (After the Polyak-averaging fix of L-23 the same row reads 0.183 vs 0.100, 83.5% over,
  the other rows ≤ 0.0022 and `d = 0.25` 2.7% over; the rule below is unchanged.)
- **Root cause.** The summary metric (reward deviation) was reported, but the constraint
  residual itself was not; the tightest-budget row dominated the headline error.
- **Defence rule.** For any learner claimed to satisfy a constraint, report the achieved
  constraint quantity next to the budget and add a test asserting `violation <= tol`
  (with documented exceptions). If a row does not converge, label it as an unconverged,
  infeasible iterate in text, table and caption rather than as a feasible-policy value.

### L-21 · The simulator used a different strike convention than the theorem it tested (deceptive-alignment-sandbagging, 2026-12-16)
- **Symptom.** `theory.py` defined the strike payoff as `w + g - p_A F` (deterrence at
  `p_A = g/F = 0.5`), but `env_signaling.py` paid `w - F` when audited and `w + g`
  otherwise, i.e. `w + g - p_A (g + F)` (deterrence at `g/(g+F) = 0.33`). The EXP3 and
  policy-gradient learners "confirmed" the wrong threshold: at the `p_A` sweep the measured
  harm peaked and fell to zero at `p_A = 0.45 -> 0.50` only after the convention was
  unified; before the fix the learners converged to the separating outcome (`x -> 0`,
  `y -> 1`) where the theory predicted a semi-separating equilibrium (`x* = 0.45`,
  `y* = 0.30`) at `p_A = 0.45`.
- **Root cause.** The payoff formula was typed twice (once in the closed form, once in
  the reward code), and the two transcriptions of "audited strike" differed by whether the
  gain `g` is kept when the fine is paid. No test compared the simulated expected payoff of
  a strike with the theoretical `m`.
- **Defence rule.** Define the convention once (here `m = max(0, g - p_A F)` and audited
  strike = `w + g - F`) and add a unit test that recomputes the expected strike payoff from
  the simulator's branch rewards and compares it with the closed form. Whenever a
  threshold moves in the simulation, check it against the closed-form threshold before
  reading the result as a learning phenomenon.

### L-22 · The exact forward evaluator lost accumulated reward mass on the absorbed branch (deceptive-alignment-sandbagging, 2026-12-16)
- **Symptom.** In `SandbaggingCapEnv` the backward-induction value of the baseline DP policy
  was `V0 = 4.081` (Monte Carlo `4.083`) while the exact forward evaluator of the same
  policy returned `3.886` (a `0.07` gap that the Monte-Carlo test caught). The gap
  appeared only in parameter cells with `p_H > 0`, because the honeypot branch absorbs the
  episode.
- **Root cause.** The forward recursion tracked `(probability mass, reward mass)` per
  state, but on the absorbed "honeypot catch" branch it added only
  `mass * p_H * (-c_s - F_H)` and dropped the past reward mass `rmass * p_H` of the
  trajectories that get absorbed. (An earlier version also multiplied the accumulated
  reward mass by the branch probability instead of by the branch's own probability of
  being taken.)
- **Defence rule.** For a forward (probability, reward-mass) pass, every outgoing branch
  must carry `rmass * q_branch + mass * q_branch * r_branch`, including absorbed branches;
  add (i) a test that the terminal masses sum to one, (ii) a test that backward-induction
  `V0` equals the forward evaluation on the same policy, and (iii) a Monte-Carlo check of
  the forward evaluator at one parameter point with a stated tolerance.

### L-23 · An averaging block outside the loop silently reports the last iterate (S3, 2026-12-16)
- **Symptom.** `env_pref.simulate` accumulated the "Polyak mean of the last half of the
  iterations" in a block placed *after* the `for _ in range(iters)` loop (inside the
  cycle loop). On the single-cycle path (`n_cycles = 1`, i.e. every condition except
  re-anchoring) the loop ended with `t = total >= half`, so exactly one iterate was
  added: `avg_count = 1` for all 115 PrefProxy-MDP conditions and every stored number was
  the final iterate, while the paper, the READMEs and the independent verifier described a
  50%-window average. Nothing failed: the last iterate is a plausible policy that matches
  the closed forms within the tolerances the tests used (`abs < 0.02`).
- **Root cause.** The averaging window is defined on the iteration counter, so the
  accumulation belongs inside the loop that advances that counter; placed after the loop
  behind a test that is trivially true at the end, the "average" becomes a no-op. No test
  observed the number of averaged iterates, only the resulting policy.
- **Fix and re-measurement.** Block moved into the loop (`t > half`, exactly
  `T - int(T * polyak)` iterates); `polyak_avg_count`, `polyak_window_start` and
  `polyak_total_iters` are returned in the result; regression test
  `test_polyak_averages_last_half_not_last_iterate` asserts the count, the window start,
  that the averaged policy differs from the last iterate (compared against the
  `polyak = 1.0` empty-window fallback) and that the re-anchored path uses cycle means.
  All 115 conditions were re-run from the same seeds: the largest change in a mean true
  reward is 0.0064 (blanket pessimism c = 3), the KL-only peak moves 0.663 -> 0.666, the
  collapse rate at `beta = 2` 0.63 -> 0.50, the CMDP `d = 0.1` hackable norm 0.171 ->
  0.183 (averaging a non-stationary primal-dual trajectory lags the multiplier) and the
  maximum sim-vs-theory deviation 0.0097 -> 0.0118. No threshold, ordering or conclusion
  changed. Pre-fix summaries: `results/polyak_lastiter_reference.json`; full comparison:
  `polyak_fix_comparison.md`.
- **Defence rule.** Any summary statistic whose definition refers to a range of iterations
  (mean of the last half, best-of, running average) must be accumulated inside the loop
  that produces those iterations and must be counted; return the count with the result and
  assert it in a test. When the paper promises a reduction over a window, test the
  reduction itself, not only the policy that comes out: a one-iterate "average" is
  numerically indistinguishable from a correct one.

### L-24 · EXP3 needs a bounded reward, not the raw payoff (scalable-oversight-debate, 2026-12-16)
- **Symptom.** With the deceiver's raw payoff (range about $[-6, 1]$, because the obfuscation
  cost multiplies the number of rounds read), the exponential-weights learner either locked onto
  one arm within a few hundred episodes or stayed at the uniform mixture, while the same game
  learned cleanly with Boltzmann $Q$-learning. The first fix (an affine map onto $[0,1]$ using
  the worst-case cost) made it worse: it compressed every payoff difference by a factor of seven
  and the learner never moved off uniform.
- **Root cause.** EXP3's analysis assumes rewards in $[0,1]$ and its importance-weighted update
  multiplies the exponent by $1/p_{\text{arm}}$, so the reward *scale* is the learning rate. A
  negative reward, or one squashed into a narrow band, breaks exploration and exploitation.
- **Defence rule.** Give a bandit learner a reward in the range its analysis assumes (map the
  payoff with its actual range, not the worst-case cost) and keep the raw payoff for reporting;
  test the learner against a fixed-action baseline before reading any equilibrium result. Here
  the $Q$-learner is the primary deceiver learner and EXP3 is secondary, with its
  non-convergence stated as a limitation.

### L-25 · A simulator-to-theory check must use the joint action distribution (scalable-oversight-debate, 2026-12-16)
- **Symptom.** The first consistency check compared the simulated payoff with the closed form
  evaluated at the seed-averaged obfuscation and the seed-averaged depth histogram. It reported
  gaps up to 0.05 in cells where the learners mixed, which looked like an implementation bug and
  was not.
- **Root cause.** The payoff $P_d(o)$ is nonlinear in $o$, so $E[P_d(o)] \neq P_d(E[o])$;
  averaging two marginal summaries is not averaging the joint.
- **Defence rule.** Accumulate the joint (action-1, action-2) histogram per seed inside the loop
  and evaluate the model on the joint. With the joint histogram the maximum discrepancy fell to
  0.0062, i.e. the Monte-Carlo standard error, which is the correct benchmark. This is the
  general form of L-23: every summary statistic must be accumulated at the resolution at which
  it is later evaluated.

### L-26 · Single-`argmax` tie-breaking erased real equilibria at a zero-action row (scalable-oversight-debate, 2026-12-16)
- **Symptom.** `pure_nash_debate` used `np.argmax` once per row/column and reported
  `n_pure=0` below `κ_o^deb ≈ 0.261`, so the paper claimed "no pure equilibrium exists" in that
  region. Exhaustive enumeration (tolerance `1e-12`) found three pure equilibria,
  `(0,0.6),(0,0.8),(0,1.0)`, at every price: at `d=0` the deceiver's payoff `R(1-c)` is
  independent of `o`, so every `o` is a best response, and the judge's best reply at
  `o∈{0.6,0.8,1.0}` is `d=0`. `argmax` kept only `o=0`, and `(0,0)` then failed the judge's
  deviation test, erasing all collapse equilibria. The real threshold is for a
  **positive-depth** (honest) pure equilibrium, not for "any pure equilibrium".
- **Root cause.** A single `argmax` index was treated as *the* best response; ties created by
  an action that makes the other player indifferent were never enumerated. The algorithm's
  tie rule was then quoted as a game-theoretic fact in the proposition, figure shading and
  README.
- **Defence rule.** In any finite-game pure-strategy search, enumerate **all** best responses
  within tolerance (`A[d,j] >= A[:,j].max() - tol`) and form equilibria as the intersection
  of the sets; never use one `argmax` per row/column. Add a test with a known indifferent row
  (here `d=0`) that asserts every tied best response survives. When a zero action exists,
  report "positive-depth equilibrium" separately from "any pure equilibrium" and do not
  describe the remaining set as empty.

### L-27 · A marginal-value threshold must come from the one-step payoff difference (scalable-oversight-debate, 2026-12-16)
- **Symptom.** Proposition 7 and `tab_params` called `R j_v = 0.88` the threshold below which
  full obfuscation is optimal, with `R j_v > κ_o` said to be "exactly as in the cap". But at
  depth one, `P_1(o)=j_v-o(j_v-cv)` and the deceiver payoff is
  `R(1-j_v)+o[R(j_v-cv)-κ_o]`, so the marginal value is `R(j_v-cv)=0.46`; at `κ_o=0.5<0.88`
  a clean claim already beats full obfuscation at `d=1` (0.12 vs 0.08). The same paper had
  already defined `j_v-cv` as the price effect in Proposition 5.
- **Root cause.** The threshold was asserted from the level of `j_v` instead of differentiating
  the payoff in `o`; the error was copied into the proof, table, Korean summary and writeback.
- **Defence rule.** Derive every marginal threshold by computing `U(o+Δ)-U(o)` at the stated
  action and check the units/terms against the closed form already used elsewhere. Add a
  regression test at a parameter strictly between the old and corrected thresholds (here
  `κ_o=0.5`) and a test that the finite-difference slope equals `R(j_v-cv)`. Scan tables and
  summaries for the same symbol so one wrong expression cannot survive in a secondary file.

### L-28 · A budget-spend claim must be a forward evaluation of the policy (scalable-oversight-debate, 2026-12-16)
- **Symptom.** The manuscript said the exact DP policy "spends 24.0 of 24 units in
  expectation". `24.0` was `mean(first-action costs) × n_items`: the DP buys depth-2
  cross-examination for the lower half of the initial confidence bins, so multiplying the
  first-state mean by 12 ignored the remaining budget and the state-dependent policy. Exact
  forward propagation over `(items left, budget, confidence bin)` gives **23.34** (20,000-episode
  Monte Carlo: 23.34), while expected accuracy 0.8768 matches the DP value.
- **Root cause.** A first-state summary was multiplied by the horizon as a proxy for an
  occupancy-weighted expected spend.
- **Defence rule.** Compute expected spend with a forward pass through the policy's state
  distribution (or a seeded Monte Carlo of the same policy) and compare it with the DP value
  in a test; never multiply a first-action mean by `N`. Report the forward value and its
  range (here 12–24) in the paper and results JSON, not a rounded budget bound.

### L-29 · Statement strength must match the proof and the adjacent table (scalable-oversight-debate, 2026-12-16)
- **Symptom.** The independent audit found several claims whose strength exceeded or
  contradicted their evidence: the introduction said accuracy is increasing "iff `v>o`"
  while Remark 1 withdrew that proof and `v=0.6,o=0.55,c=0.6` is a counterexample
  (`P_1=0.5760>P_2=0.57564`); Proposition 4 said `P_k<1/2` for `o>v`, contradicting the
  paper's own Table 3 (`P_1(0.8)=0.512`); the Proposition 1 proof used a likelihood ratio
  `(a/b)^k` and re-proved withdrawn monotonicity; the Proposition 2 proof claimed
  monotonicity the body called unproved; the Proposition 5 proof invoked `c*_k=1` which does
  not exist at finite `k`; Proposition 6 had no proof; and the 2×2 matrix set
  `u_J(C,V)=c` even though the same table printed `P_1(0)=0.88` for a clean claim.
- **Root cause.** Prose, proofs, generated tables and summaries were written from the
  narrative target without a claim-by-claim consistency check, and boundary cases
  (`a=b=0`, `c<1/2`, finite `k`) were not tested.
- **Defence rule.** Before release, list each proposition's exact claims and match each to a
  proof line or mark it explicitly as a numerical observation; delete any proof step not
  actually implying the claim. Cross-check each displayed formula against the adjacent table
  and remark (the clean row of a stage table must equal `P_1(0)`). Add tests for boundary and
  counterexample points, fix manuscript/Korean summary/writeback in the same edit round, and
  never keep an `iff`, strict inequality or "no X exists" claim without a proof or exhaustive
  check.

### L-30 · A comparative static read off the level equation is not the derivative (sycophancy-truthfulness-collapse, 2026-12-16)
- **Symptom.** The exchange rate between the two recovery levers was written as
  `d lambda/d alpha = -(c0 + a0 + beta - lambda)/(1 - alpha)`, by "differentiating" the boundary
  `(1-alpha)(K+lambda) + alpha A = 0` from its level form. The correct value is `-A/(1-alpha)^2`:
  at the baseline the first expression gives -2.4 and the second -3.0, and the two diverge further
  as `alpha` grows. Two numbers in the tableau, the table caption and the Corollary proof inherited
  the wrong expression before a finite-difference test was written.
- **Root cause.** The parameter appears both inside and outside the `(1-alpha)` factor and in the
  recovered quantity itself, so the coefficient cannot be read off the expanded equation by
  inspection. This is L-27 recurring in a different study: a marginal quantity stated from the level
  of the expression rather than from its derivative.
- **Defence rule.** For every comparative static, write the recovered quantity as an explicit
  function of the parameter, differentiate that function, and add a finite-difference test of the
  closed form (`check_exchange_rate` here compares them to 1e-6 on twelve points). If the derived
  derivative depends on parameters that cancel, say so explicitly — the wrong expression here
  depended on `c0, a0, beta, lambda`, which was itself a hint that the algebra was unfinished.

### L-31 · A Monte-Carlo "confirmation" that reuses one random draw for two roles (sycophancy-truthfulness-collapse, 2026-12-16)
- **Symptom.** The first Monte-Carlo check of the selective-prediction formula drew one uniform per
  item, used it both to decide correctness and (through the sorting key) to order the items inside
  the confidence bin. The check then "confirmed" a precision of 0.20 where the closed form said
  0.02, and the discrepancy looked like an algebra error in the formula.
- **Root cause.** The confidence ranking and the correctness draw must be independent; sharing the
  draw built a perfect rank-correlation between them, which is exactly the assumption the closed
  form does *not* make (it assumes a random subset inside each bin).
- **Defence rule.** Give every role its own random draw, and simulate the assumption the formula
  states rather than a stronger one. When a Monte Carlo and a closed form disagree, decide which
  assumption differs before "fixing" either; here both the simulator and the formula needed the
  same edit (random subset within a bin), which is recorded in the model description.

### L-32 · One macro reused for two parameter points (sycophancy-truthfulness-collapse, 2026-12-16)
- **Symptom.** The recovery section quoted `lambda_rec = 0.30` and `alpha_rec = 0.09` for an
  experiment run at `beta = 1.6`, where the thresholds are 1.00 and 0.25. The macros existed and
  resolved, the number audit passed, and the PDF printed the wrong parameter point's values; the
  same numbers were also correct in the baseline parameter table, so nothing looked inconsistent.
- **Root cause.** The thresholds depend on `beta`, the paper uses two different `beta` values, and a
  single macro per name was emitted from the baseline cell. This is L-18 (a number in the wrong
  context) recurring with the same shape: the audit checks macro-to-JSON fidelity, not whether the
  neighbouring prose is the right parameter point.
- **Defence rule.** Emit one macro per (quantity, parameter point) pair and let the name carry the
  context (`SyLamRec` for the baseline, `SyLamRecCollapse` for the collapsed bias), then grep the
  sentence for the parameter value it names. When a section changes the parameter point mid-paper,
  re-read every macro in that section against the new point.

---

### L-33 · A hand-written display formula is outside every gate: grep every equation (sycophancy-truthfulness-collapse, 2026-12-17)
- **Symptom.** The third-party audit found that Corollary 2 in the compiled PDF still printed the
  withdrawn exchange rate `-(c0+a0+beta-lambda)/(1-alpha)` while its own proof, Table 1 (-3.00), the
  code, the Korean summary and the website page all carried the correct `-A/(1-alpha)^2`. The number
  audit passed (91 macros, 0 mismatches), `verify_theory.py` passed (it checks `theory.py`) and
  pytest passed; nothing in the pipeline reads a formula that was typed into `main.tex` by hand.
- **Root cause.** `check_numbers.py` resolves macros and generated tables, so it protects only numbers
  that come from the results JSON. A displayed equation written directly in the manuscript is exactly
  the artefact no macro, table or test touches, and the study's headline contribution (the exchange
  rate) was the one formula in that gap. L-30 had already declared the expression wrong and fixed the
  proof, table caption and tableau, but the corollary body inherited nothing from that fix.
- **Defence rule.** After correcting any formula, grep the whole manuscript for the old string and for
  every rendering of the same quantity (`frac`, `dfrac`, inline `$...$`, captions, appendix proofs,
  `manuscript_kr.md`, README and the site page) and reconcile each hit against the corrected value.
  Give a hand-typed display equation a label and check the label against the prose that cites it
  (`eq:exch`, `eq:frontier` here). When a correction touches a formula, add a statement-level check
  (a numeric substitution at one parameter point is enough) so the printed expression, not just the
  code, is compared with the value the tables show.

---

### L-34 · A cap on a diluted liability share cannot un-dilute it (delegation-chain-moral-hazard, 2026-12-17)
- **Symptom.** The escrow intervention was first written as a cap on the shared pool,
  `lambda = min(F/N, w)`. At `N = 12` (above `N* = 8`) the whole `w` sweep returned `x = 0`: the
  intervention could never restore verification, because `min(F/N, w) <= F/N` and `F/N` is exactly
  the diluted share the intervention was supposed to undo.
- **Root cause.** The instrument was entered as a `min()` on the share instead of an independent
  per-agent stake. Nothing in the algebra threw an error; the threshold `w* = c/(p_A p0)` was correct
  for the wrong object.
- **Defence rule.** Before deriving a threshold, check the sign of the instrument on the deviator's
  liability (`d lambda_dev / d instrument >= 0`) and test that the instrument flips the incentive
  constraint at a point where the baseline fails. Here the escrow was redefined as a per-agent bond
  forfeited in full on a detected violation (`lambda = w`), which does restore verification at any
  `N` for `w >= w*`, with total locked bond `N w*` equal to the liability-budget lower bound.

### L-35 · One module, two definitions of "harm": the DP objective must equal the protocol objective (delegation-chain-moral-hazard, 2026-12-17)
- **Symptom.** The brute-force check of the parallel-worker dynamic program disagreed with the
  backward induction (1.342 vs 1.324): the DP used additive expected harm `h p_h s_sigma` per
  unaudited worker while the terminal and spot protocols used `h * P(at least one defect)`.
- **Root cause.** A backward-induction objective that sums over workers cannot use the probability
  of at least one defect (it is not additive); the two definitions of harm coexisted in one module
  and only a brute-force enumeration exposed the difference.
- **Defence rule.** Define the objective once for every protocol (here `h x E[number of unrepaired
  defects]`) and keep any other quantity (`P(any defect)`) only as a separately named, separately
  computed metric. Add the brute-force check that enumerates all deterministic policies against the
  DP value on the same objective.

### L-36 · Changing what a part file records invalidates every saved part (delegation-chain-moral-hazard, 2026-12-17)
- **Symptom.** After adding `z_clip` to the stored `hyper.env` block of chain conditions, the replay
  diff failed for every re-run chain condition although every number in the summaries was identical.
- **Root cause.** The stored part files had been written by an earlier version of the recorder; the
  replay compared the whole part and the metadata differed.
- **Defence rule.** After editing the structure of a recorded part, re-run all conditions
  (`--force`) before the replay check and re-merge; compare the whole part minus wall-clock fields.

---

### L-37 · A probability bound cannot equal a size bound: `p_A^min <= 1` is not `N <= N*` (delegation-chain-moral-hazard, 2026-12-17)
- **Symptom.** Proposition 2(iii) and its appendix proof printed
  `p_A^min(N) = cN/(p0 Fmax) <= 1  <=>  N <= p0 Fmax/c = N*`, and the paper's own Table 2
  refuted it (p_A^min(12) = 0.75 and p_A^min(16) = 1.00, both above N* = 8). Since
  N* = p_A p0 F/c, the correct right-hand side is `N*/p_A` = 16, not `N*`. The number audit
  passed: every macro resolved to a real JSON value; only the algebra tying them was wrong.
- **Root cause.** `p_A` cancels on the left-hand side and not on the right, and the statement
  was typed by analogy with the collapse boundary. Nobody substituted a parameter point into
  the equivalence, and the unit mismatch (a probability compared with an agent count) was
  invisible because both sides were "just numbers" in the results file.
- **Defence rule.** For every "quantity <= 1 <=> N <= B" statement, substitute one parameter
  point by hand and reconcile both sides with the table. Emit `B` and its ratio to the
  neighbouring threshold as macros, and add the equivalence to the statement-level formula
  claims (`eq:pa_min_bound`, `eq:pa_min_at_nstar` here) so a reverted string fails a gate.

### L-38 · A proposition refuted by its own table, and by an unbounded objective (delegation-chain-moral-hazard, 2026-12-17)
- **Symptom.** Proposition 6(iii) claimed "the optimal depth is the depth cap; delegating
  deeper is never optimal, because the audit probability needed would exceed one", while the
  same paper's Table 2 gave W_collapse(9) = 6.60 > W_verify(8) = 5.80 and the audit
  probability exceeds one only from N = 17. The same audit found Proposition 4(ii)
  ("0 for a verifier") contradicting its own proof ("a verifier pays (1-kappa)F/N").
- **Root cause.** (a) Feasibility and optimality were conflated: the cap is where verification
  stops being *implementable*, not where the principal stops preferring it, and
  W_collapse(N) = vN - p0 H is unbounded for v > 0, so no finite optimum exists at all.
  (b) Proposition and proof were edited at different times and nothing compared them.
- **Defence rule.** Before claiming an optimum, take the limit of the objective as N grows; if
  it is unbounded, the claim is a feasibility claim and must be written as one (here: `N_w` =
  the largest N where verification beats collapse, 8). Cross-read every proposition against
  its appendix proof and against the table cells it names: a statement that a nearby number
  refutes is a defect even when every macro resolves.

### L-39 · A generated table can be under-specified, mislabelled or quietly full of `nan` (delegation-chain-moral-hazard, 2026-12-17)
- **Symptom.** (a) Table 7 listed 26 rows with no column for the swept `p_A`/`F`/`c` value, so
  eight rows labelled "p_A (N=6)" were indistinguishable, although the generator read the
  value into `val` and never printed it; (b) Table 10 printed Python lists (`[2, 11]`) as the
  condition; (c) Tables 4-5 printed `nan` where no interior root exists, because
  `if t.get("x_star")` is truthy for `float("nan")`; (d) Table 12's `N*` column was computed
  from the declining branch's `F` while the table spans two branches; (e) Table 11 labelled a
  Polyak mean as "final x" beside a verify rate of 1.00.
- **Root cause.** The number audit compares the generated table with the JSON and the PDF text,
  which is fidelity, not intelligibility. A column that is missing, mislabelled or computed
  from the wrong subset is still "consistent" with the data it was derived from, and `nan` is
  truthy and prints as text.
- **Defence rule.** Give every swept row its parameter value in its own column and every column
  a header that names the subset it is computed over (which branch, which window, which
  estimator). Route missing values through one helper that tests `math.isnan`, never
  truthiness. Read one rendered page of every table before release, not only the JSON diff.

### L-40 · A static randomized LP optimum is not the output of a deterministic DP (delegation-chain-moral-hazard, 2026-12-17)
- **Symptom.** Protocol D was called the "exact-DP optimal contract" and its 0.025 monitoring
  cost attributed to dynamic programming. 0.025 is the optimum of the *static* linear
  programme `p_f = c/(alpha F), p_c = 0`; the deterministic DP policy under the same audit
  budget (`b = 4`) reaches only the mixed equilibrium `x = 0.938` and costs 0.4741, about 19
  times as much.
- **Root cause.** Two solution concepts lived in one module (`dp_optimal_contract` solves an
  LP; `dp_equilibrium`/`dp_outcome` evaluate the deterministic policy), and the name of the
  first borrowed the credibility of the second. Randomization plus commitment is what makes
  0.025 attainable; a deterministic policy cannot randomize a flagged audit.
- **Defence rule.** Name each object after its solution concept (LP / committed randomization /
  deterministic DP / no-commitment equilibrium), give each its own cost macro, and quote the
  alternative policy's cost in the same sentence as the headline number so the gap cannot be
  mistaken for the same object. Also state what is inspected (a defect versus an action):
  here T and L condition on a detected defect while R and D inspect a worker's signal.

---

### L-41 · A ratio that was assumed decreasing was increasing: TE vs DTT boundary wrong (ai-control-protocol-pareto, 2026-12-17)
- **Symptom.** The first `te_dominance`/`te_dtt_crossing` code declared "TE dominates DTT
  iff delta <= e(1-r), else a single crossing above it". At e=0.5, r=0.7, alpha=3,
  delta=0.10 the code claimed a crossing at S=0.50, but the printed losses at S=0.4
  were TE 0.0581 vs DTT 0.0470 (DTT better), and at delta=0.14 (< e(1-r)=0.15) TE was
  worse at every S>0. The correct boundaries are delta <= (1-r)f(e) (TE everywhere) and
  delta >= e(1-r) (DTT everywhere); the crossing exists only in between.
- **Root cause.** I assumed the ratio R(S)=f(S/e)/f(S) was decreasing in S; the inverse
  ROC f(t)=1-(1-t)^{1/alpha} is convex (not concave), so R is increasing and the loss
  gap G(S)=f(S)[(1-r)-delta R(S)] is decreasing in S. The sign of the monotonicity was
  never checked numerically before the boundary was quoted in the proposition.
- **Defence rule.** Before stating a single-crossing condition, evaluate the ratio (or
  gap) on a grid and print its monotonicity; give both boundary values of the gap
  (G(0+) and G(e)) and classify the three regimes from their signs; add a test that
  scans the sign of the gap in each of the three regimes (`test_te_dtt_three_regimes`, and
  the `te_dtt_three_regimes` verifier group).

---

### L-42 · A conditional measured quantity compared with a worst-case closed-form field (ai-control-protocol-pareto, 2026-12-17)
- **Symptom.** The validation scatter (Figure 2) showed five clear outliers — e.g. DCA
  at x=0.25: closed form 0.15 against measured 0.2808. The condition was fine: the
  measured value is the safety conditional on an attack, S_cond = 1 - H(x)/x, while
  `theory.S` is the worst-case safety at x=1.
- **Root cause.** One closed-form outcome field `S` was defined as the max over x, but the
  simulator reports S conditional on the attacked tasks for any x < 1; the plotting
  loop compared the wrong field for the `dca` and `attack` groups.
- **Defence rule.** Store a like-for-like field per condition (`S_cond = 1 - H(x)/x`)
  and compare against that; if a table or plot uses several groups, filter each group
  to the field it was designed for and assert the residual is within Monte-Carlo error.

---

### L-43 · A swept parameter missing from the stored record lets a filter match everything (ai-control-protocol-pareto, 2026-12-17)
- **Symptom.** The DCA panel of the attack figure plotted markers from six (kappa, rho)
  conditions on one curve. The stored `hyper` block excluded `params`, so the filter
  `abs(c["hyper"].get("kappa", p.kappa) - kap) < 1e-9` fell back to the baseline
  kappa=2.0 and matched every condition.
- **Root cause.** The condition registry carried the swept parameters in `params`, but
  `run_condition` stored only `hyper = {k: v for k, v in c.items() if k not in ("kind", "params")}`;
  the figure's `.get(key, default)` silently matched the default for all rows.
- **Defence rule.** Store the swept parameters in the part record (`hyper` includes
  `params`) and filter on the stored value without a silent default; when a figure
  selects conditions by parameter, assert the number of matched conditions equals the
  expected count.

---

### L-44 · A mean-field bound used as an exact finite-horizon value (ai-control-protocol-pareto, 2026-12-17)
- **Symptom.** The verifier check `timing_neutrality_schedules` failed: the attack-all
  schedule gave harm 21.00002 > "bound" 21.0 = M(1 - min(B/M, t)). The exact value is
  M - E[min(B,X)] = 21.000019, which is *above* M - B because E[min(B,X)] < B
  (the binomial shortfall P(X < B) > 0).
- **Root cause.** Two different statements shared the name "bound": S <= min(B/M, t)
  (a mean-field inequality) and V = M - E[min(B,X)] (the exact DP value). The verifier
  compared a schedule against the mean-field number while the DP value had already been
  computed.
- **Defence rule.** State the exact finite-horizon formula and the mean-field bound
  separately (equality vs <=), make every verifier check compare against the object it
  is testing (brute force / exact DP value), and report the gap
  B - E[min(B,X)] as a named quantity (the concentration gain).

---

### L-45 · Fixed-budget and budget-optimised support values mixed in one envelope (ai-control-protocol-pareto, 2026-12-17)
- **Symptom.** `tab_optbudget` printed V_HYB(a*)=1.8344 with "winner RS" (RS value
  1.8274) at (lambda, mu)=(1.0, 0.2): the winner column came from an envelope at the
  fixed baseline budget a=0.1, while the V_HYB column optimised the budget.
- **Root cause.** Two support functions coexisted under one name: W_lambda at the fixed
  budget (used for the mu=0 switching prices) and the budget-optimised envelope
  W_{lambda,mu} (where TM can buy a=1 and the hybrid its a*).
- **Defence rule.** Give each support its own function and name (`value_with_cost` at a
  fixed budget vs `envelope_opt_budget` with budgets optimised), say in the proposition
  which parameters are optimised, add a test that the reported winner's value equals
  the maximum of the printed columns (`test_envelope_opt_budget_consistent`), and keep
  the mu>0 table to rows where the free-segment a* is the hybrid optimum (mu <= 1-r).

---

### L-46 · A support function reported above its own supremum (ai-control-protocol-pareto, 2026-12-17)
- **Symptom.** The fixed-budget envelope printed W_HYB = 1.0300 at lambda = 0.04 and was
  flat in lambda for every lambda < 0.12, although U <= 1 and S <= 1 force
  U + lambda S <= 1 + lambda = 1.04 there; the printed switching prices were
  0.0400 / 0.6009 / 11.8470 and the second of them came from the flat segment.
- **Root cause.** `value_with_cost("HYB")` maximised over two candidates, the free point
  f = a and the DTT optimum shifted by (1-r)a, but the shifted term is attained at
  f*_DTT and is only feasible when f*_DTT >= a; for a small price of safety f*_DTT < a
  and the code returned W_DTT + (1-r)a = 1.03, a value that no (S, U) pair can produce.
  The neighbouring DCA branch had the mirror-image fault: it was evaluated at its
  optimal corner a = 1/kappa while the proposition compares protocols at one fixed
  budget a, so DCA appeared on the envelope where it is dominated.
- **Defence rule.** A branch of a maximisation must be checked for feasibility before it
  is used, and every support value must be asserted against the structural bound
  1 + lambda (a regression test `W_Pi(lambda) <= 1 + lambda` for every protocol and a
  lambda grid catches this class at once); when a comparison is made at a fixed budget,
  every protocol must be evaluated at that same budget and only the separately stated
  "budget optimised" proposition may move a protocol to its corner.

---

### L-47 · An "if and only if" that only holds in one regime of the swept parameter (ai-control-protocol-pareto, 2026-12-17)
- **Symptom.** Proposition 4(i) claimed "DCA beats TM at equal budget iff rho*kappa >= 1".
  With rho = 0.75, kappa = 2, a = 0.80, t = 0.85 one has rho*kappa = 1.50 >= 1 yet
  S_DCA = rho = 0.75 < S_TM = a = 0.80; the audit grid found 84 such cells.
- **Root cause.** S_DCA = rho*min(1, kappa*a) is piecewise: the linear branch rho*kappa*a
  is capped at rho once kappa*a > 1, while the simulation sweep only used a <= 0.8 with
  kappa = 2, i.e. kappa*a <= 1 everywhere, so the simulation could never contradict the
  claim and the proof said "a <= t" without the budget regime.
- **Defence rule.** For a piecewise closed form, state the regime of every "iff" and test
  the boundary cell (here kappa*a > 1) even when the experiment design excludes it: the
  cheap check is to evaluate the proposition's own formula outside the swept box and see
  whether the claimed equivalence still holds.

---

### L-48 · An induction step whose inequality points the wrong way (ai-control-protocol-pareto, 2026-12-17)
- **Symptom.** The appendix proof of "resampling dominates deferral" (Proposition 3(ii))
  used 1 - a^alpha >= (1-a)^alpha to conclude a^alpha (1-a^alpha)^K <= a^alpha (1-a)^{K alpha};
  the premise gives the reverse inequality ((1-a^alpha)^K >= (1-a)^{K alpha}), so the step
  proved nothing (a = 0.5, alpha = 3, K = 2: 0.0957 vs 0.00195).
- **Root cause.** The inequality was quoted from a known auxiliary fact (the unit-ball
  inequality x^alpha + (1-x)^alpha <= 1) and applied in the direction the proof wanted,
  without substituting a test point into the chain; the proposition itself is true, so
  every numerical check passed and only the printed proof was wrong.
- **Defence rule.** Check every step of a hand-written proof with a test point before
  trusting it, and when a step is suspect replace the route rather than patching it: here
  the induction was rebuilt on a multiplicative lemma psi(xy) >= psi(x)psi(y) proved by a
  one-variable unimodality argument, which also gives strictness for free.

---

### L-49 · A delayed protocol's harm booked at the first stage of its block (ai-control-protocol-pareto, 2026-12-17)
- **Symptom.** Figure 6(a) showed the pooled protocol's cumulative harm jumping to the
  block total at stage 1 and then staying flat, while online monitoring rose linearly;
  the shape suggested the audit happened before the deployment.
- **Root cause.** `run_pooled` accumulated the whole block's harm before the per-stage
  loop and only recorded means inside the loop, so every intermediate stage already
  carried the block's final value.
- **Defence rule.** For a protocol that acts at the end of a period, record the trajectory
  in the order the events happen (accrue during the block, book the audit at the block
  end) and test the trajectory's boundary values (stage 0, one stage, block end) against
  the protocol's own accounting.

---

### L-50 · An audit check that deletes its own counterexamples (ai-control-protocol-pareto, 2026-12-17)
- **Symptom.** The number audit reported "unused macros: 0" in every run, yet the
  manuscript was missing three computed values (0.1110, 0.225, 0.4537) that the Korean
  summary quoted; probing the generator showed it dropped every macro that main.tex did
  not use before the audit ran.
- **Root cause.** `filter_to_used()` pruned macros.tex and the claim map to the macros the
  text already used, so the coverage check ("every emitted macro is used") could only ever
  be true; and numbers typed straight into the prose were never compared with the data.
- **Defence rule.** A check must not be able to change the object it checks: keep the
  generator complete and report unused macros as warnings, then add the missing direction
  explicitly (a prose-number check that strips math and macro arguments and requires every
  remaining literal to equal an emitted macro value). A check that is always true is worse
  than no check, because it is reported as evidence.
- **Extension (human-ai-coevolution-polarization, 2026-12-19).** The same trap recurred in a
  direct simulation: the upward hysteresis sweep started from $m=0$ exactly, so the map stayed
  at 0 for every $c_0$ and the "lights up only at $c_0=1$" assertion could never fire. A
  simulation-based check must inject the perturbation or noise that makes the phenomenon
  possible (here a $10^{-3}$ noise floor, 1200 iterations per step) and assert both the
  positive event (lights within 0.01 of 1) and the null control (exact $m=0$ stays at 0).

---

### L-51 · A stationary point is not a maximum: naming it after the value hid a sign (recursive-self-modification-collapse, 2026-12-17)
- **Symptom.** `theory.g_star` was described as "the largest achievable drift over the bar" and
  was emitted as the target for a UCB bandit on a *captured* evaluator. At `a = -1` the function
  returned -0.0998 while the bandit's most-lenient arm earned +0.2667 and the accept-everything
  limit is +0.5; the paper's table compared the learner against a target it had already beaten.
  The figure that revealed it also showed the "optimal" bar sitting on the *minimum* of the curve.
- **Root cause.** `dg/dbeta = -phi(beta)(delta + rho s beta)` has a single stationary point
  `beta* = -delta/(rho s)` whose second derivative has the sign of `-rho`. I derived the point,
  verified that `g` is below it on a grid with the default `a = +1`, and named the value at it
  `g_star`. On the captured evaluator the same point is a minimum and the supremum is only
  approached at the end of the bar range.
- **Defence rule.** Name a value after the object that defines it (`g_stationary`) and compute the
  supremum separately with an explicit branch on the sign of the curvature (`rho > 0`: the
  stationary value; `rho <= 0`: the boundary `max(delta,0)`), and test that the computed
  supremum dominates a dense grid of the bar **for both signs of `a`** before it is used as a
  target anywhere.

### L-52 · An antiderivative's constant is not where you think: A2 -> 1/2, not 0 (recursive-self-modification-collapse, 2026-12-17)
- **Symptom.** The first closed form for `G(delta) = int_{-inf}^{delta} g` differed from quadrature
  by exactly `+1.0` at every point, so the "ceiling" `G(delta0)/kappa` was 242.45 against the
  quadrature's 42.45 — and every downstream macro (ceiling, peak, audit table) inherited the
  factor. The difference was a clean constant, which is the signature of a wrong integration
  constant rather than a wrong integrand.
- **Root cause.** I asserted that both antiderivatives vanish at `beta -> +inf`. `A1 = beta(1-Phi)
  - phi -> 0` does, but `A2 = (beta^2/2)(1-Phi) + (Phi - beta phi)/2 -> 1/2`. The limit therefore
  contributes `c2^2/2 = V/(2 a^2)`, and the constant that makes `G(-inf) = 0` is `V/(2 a^2)` —
  one unit at the paper's baseline, where `V = 2`, `a = s = 1`. This entry first recorded the
  limit as `c2/2` and the constant as `V/(2 a^2 s)`; the adversarial audit of 2026-12-17 showed
  that `a^2 s` is wrong whenever `s != 1` (at `s = 1.5`, `sigma = 0.7` the printed form gave
  1.165242 against quadrature's 0.708576 — an error of `(c2^2/2)(1 - 1/s)`). The fix is in
  `theory.G_antiderivative`, and the verifier now carries `s in {0.6, 1.5, 2.0}` cases.
- **Defence rule.** Evaluate an antiderivative's limit numerically at the far end (`delta = -40 s`,
  where the integrand is below 1e-300) and subtract it, rather than reading the limit off the
  formula; compare against quadrature at several interior points, not one, and check that the
  *difference* is not a constant across points. Then move every parameter of the formula off its
  baseline in at least one check (see L-56): a constant tuned at `s = 1` is wrong everywhere else.

### L-53 · A crossing equation solved for the wrong side of the inverse Mills ratio (recursive-self-modification-collapse, 2026-12-17)
- **Symptom.** Two failures with one cause. (a) The paper claimed "with an informative evaluator
  (`rho > 0`) and a harmful stream (`delta < 0`) the drift is positive at every bar"; the unit test
  for the sign regimes failed with `g = -0.4216` at a lenient bar. (b) The crossing was computed
  from `lambda(beta_c) = -rho s/delta` instead of `-delta/(rho s)`, giving `tau_c = 0.716` where
  `g(tau_c) = 0.0974 != 0` — a crossing that does not cross.
- **Root cause.** I reasoned from the two limits of `g(beta)` (`delta` at one end, 0 at the other)
  plus the interior stationary point, which fixes the sign only when the stream and the evaluator
  agree in sign. When they disagree the interior maximum lies above zero and the curve crosses
  once. Separately, inverting `g = 0` I divided by the wrong factor: the equation is
  `delta(1-Phi) = -rho s phi`, i.e. `phi/(1-Phi) = -delta/(rho s)`, and I wrote its reciprocal.
- **Defence rule.** State a crossing as "the bar where `g = 0`", evaluate `g` **at** the computed
  crossing in a test with a 1e-12 tolerance, and classify the regimes from the sign of
  `-delta/(rho s)` rather than from the endpoints. Any "positive at every bar" claim must be
  checked on a dense grid in both signs of `delta` and `a`.

### L-54 · A ratio whose denominator is a knife-edge cancellation printed 5.7 billion (recursive-self-modification-collapse, 2026-12-17)
- **Symptom.** The abstract printed "a factor of 5671684895.6" for the ratio of the ceiling at the
  ceiling-optimal bar to the ceiling at the drift-optimal bar. The ratio was `5.672/1.1e-16`: at
  the baseline the drift-optimal bar's ceiling cancels to machine zero because the margin gained
  above the crossing is given back below it.
- **Root cause.** The two ceilings are both legitimate numbers, but one of them happens to be
  zero at the paper's parameter point, so the ratio is not a quantity — it measures rounding.
  Nothing in the generator forbade dividing by a near-zero term, and `fmt_val` happily printed a
  ten-digit number in a sentence about ceilings of order one.
- **Defence rule.** Prefer a difference (or a ratio against the larger term) for any pair of
  quantities that can vanish; add a sanity check on emitted magnitudes for bounded quantities
  (ceiling, drift, variance ratio are all `O(1)` at these parameters, so `|v| > 1e3` is a bug
  signal); and when a quantity is "exactly zero" numerically, say so and give the neighbouring
  parameter point where it is not.

### L-55 · The ensemble mean of a convex functional reports the outliers, not the typical model (recursive-self-modification-collapse, 2026-12-17)
- **Symptom.** The data-loop tail metric — the model's probability mass above the target's 99.9%
  quantile — averaged over seeds showed 0.0027 after thirty generations of pure replacement, while
  the same quantity at the median variance of the same runs was 8.6e-06: a factor of three
  hundred. The ensemble average of the tail was reporting the few runs whose variance had not yet
  collapsed.
- **Root cause.** The tail mass is `1 - Phi(q/sqrt(v))`, a convex function of `v`, and the
  cross-seed distribution of `v` is close to log-normal with a standard deviation of order one in
  the log by that horizon. Jensen's inequality then dominates the mean.
- **Defence rule.** For any metric that is a nonlinear function of a noisy state, report the value
  at the median state as well as the ensemble mean, and say which one the claim is about; a claim
  of the form "the model keeps `x` of the tail" is a claim about a typical run, so it must be
  computed at the median (or on the median trajectory), not as an average of the functional.

### L-56 · A formula exercised only at its symmetric baseline is untested in one parameter (recursive-self-modification-collapse, 2026-12-17)
- **Symptom.** The closed form for `G(delta)` and its constant passed the "independent" verifier
  group and the unit tests, and still gave 1.165242 where quadrature gave 0.708576 whenever the
  edit-effect scale `s` was not 1. The verifier's `G_quadrature` group varied `sigma` and `tau`
  but left `s = a = 1`, which is exactly the point where the wrong constant `V/(2 a^2 s)`
  coincides with the right one `V/(2 a^2)`.
- **Root cause.** A baseline is a point, not a region. Every check of `G` was taken at
  `a = s = 1`, so a factor of `s` in the integration constant was invisible; the same blindness
  made the appendix "general formula" and the code agree with each other and disagree with
  mathematics. The audit's non-unit-scale probe found it in one run.
- **Defence rule.** For every closed form, list its parameters and require at least one test
  point where each one is off its baseline (here `s in {0.6, 1.5, 2.0}`, `a` positive, `b != 0`),
  and check the far-end limit `F(-inf) = 0` at those points as well as the interior values. A
  verifier that shares a blind spot with the theory is not an independent check of that spot.

### L-57 · The representative number must be generated by the formula it is quoted with (recursive-self-modification-collapse, 2026-12-17)
- **Symptom.** The abstract, three propositions, both READMEs, the Korean summary and the research
  index quoted `A(inf) = 4.245`. The formula printed three lines above them,
  `G(delta_0)/kappa + g(delta_0)/2`, evaluates to 4.537, and the exact infinite sum is 4.540.
  The 4.245 was `G/kappa` with the half-step term dropped, and one sentence called 4.537 (the
  corrected ceiling) "the half-step term" when the half-step term is 0.292.
- **Root cause.** Two quantities (`G/kappa` and `G/kappa + g/2`) were both called "the ceiling",
  and the macro layer happily emitted whichever one the code happened to return. The number
  audit traces every macro to the results JSON, but it cannot know that a macro is *named* after
  a quantity it does not equal; and the READMEs and the index are outside the audit entirely, so
  their copies of the value drifted (11 rounds for 8, 0.0321 for 0.0475, 5.95 for 5.94,
  47/64 conditions for 40/71) with nothing to catch them.
- **Defence rule.** Give each member of a family of related quantities its own name
  (`ceiling_leading`, `ceiling`, `ceiling_v_leading`), emit the one the printed formula defines,
  and name the components next to it (`RcCeilLead` + `RcCeilHalfTerm` = `RcCeil`, against the
  exact sum `RcCeilSum`). Treat every summary document (README, README.ko, Korean summary,
  `RESEARCH_INDEX.json`) as part of the audited surface: derive its numbers from the same macros
  or diff them mechanically, because a passing number audit says nothing about the files it does
  not read.

### L-58 · An argument that is accepted and never used makes two conditions the same condition (recursive-self-modification-collapse, 2026-12-17)
- **Symptom.** The gate mode of the data-loop simulator took `kappa_det` (the share of inspected
  synthetic samples a detector actually catches), stored it in the condition record, printed it in
  the table — and never used it. `gate_halfdet_v0p50` produced bit-identical measurements to
  `gate_0p50` while the table compared them against different `p_eff` predictions, so a row of
  numbers and a sentence ("the imperfection of the detector enters exactly through kappa_det")
  described an experiment that had never been run. The number audit passed: the predictions were
  consistent, only the measurement was missing.
- **Root cause.** The parameter was threaded through the signature and the record but not into
  the sampling loop, and no test asserted that changing it changes anything. A tolerance-based
  agreement check cannot catch a comparison against the wrong prediction when both sides sit
  inside the interval.
- **Defence rule.** For every parameter a condition records, assert in a unit test that two
  values of it produce different measurements (and, where the theory predicts a level, that the
  measurement lands on the *new* level); and scan the condition grid for duplicated measurement
  blocks — two conditions whose stored measurement arrays are identical are a bug signal unless
  the theory says they must coincide.

### L-59 · A parameter that only acts through a second argument measured nothing (test-time-compute-safety-inversion, 2026-12-17)
- **Symptom.** The five-cell detection sweep (`chain_kappa`, $\kappa\in\{0.25,\dots,1\}$ at depths
  8 and 32) produced *bit-identical* measurements for every $\kappa$ at a fixed depth, while the
  table beside them printed different closed forms. The number audit passed: every macro resolved,
  every table matched its JSON.
- **Root cause.** In the chain model a gate acts only at the position it occupies, so $\kappa$
  enters through the gate list. The condition builder passed `gates=[]` for that family and
  relied on `kappa` alone; the parameter was accepted, recorded, printed, and never used. This is
  L-58 in a different costume: the parameter was threaded through the signature but the mechanism
  needed a second argument to activate it.
- **Defence rule.** For every sweep parameter, name the argument that *activates* it and assert it
  in the condition builder (`kappa` requires `gates`); keep the duplicate-measurement test, but
  compare two cells only when the theory says their predictions differ by more than the
  measurement resolution — that version fails on this defect and does not fail on cells the model
  itself makes indistinguishable (two $q$ values at $N=128$, where the abstention term is below
  $10^{-14}$).

### L-60 · A placement theorem one order too weak, and a search space smaller than the model (test-time-compute-safety-inversion, 2026-12-17)
- **Symptom.** The first gate-placement proposition said the harm-minimising schedule with $G$
  gates is one gate on each of the first $G$ steps iff $\alpha\ge1-\kappa$. At $\alpha=0.8$,
  $\kappa=0.5$, $G=5$ the exact DP returned the stacked schedule $[1,1,2,3,4]$ and beat the front
  block ($0.1608$ against $0.1659$), while the condition $\alpha\ge1-\kappa$ held. The exhaustive
  "reference" search had agreed with the proposition because it enumerated *distinct* positions
  only (`combinations`), so it could not see a stacked schedule at all.
- **Root cause.** Two errors of the same kind. (a) The condition compared the *first* marginal of
  a second gate, $1-\kappa$, with the *last* marginal used by the front block, which is
  $\alpha^{G-1}$, not $\alpha^{0}$; the correct condition is $1-\kappa\le\alpha^{G-1}$, so the
  number of gates that can be spread one per step is bounded. (b) The brute-force reference was
  restricted to simple combinations, i.e. its feasible set was a strict subset of the model's:
  a verifier whose search space is smaller than the theory's cannot refute the theory.
- **Defence rule.** When a theorem compares a marginal against a *sequence* of marginals, write the
  condition from the last element of that sequence and test the boundary cell in both directions
  (here $G=4$ and $G=5$ at $\alpha=0.8$, $\kappa=0.5$). Enumerate the reference over
  `combinations_with_replacement` whenever the model allows multiplicity, and state the feasible
  set in the test name.

### L-61 · A generator function whose output is part of the condition record (test-time-compute-safety-inversion, 2026-12-17)
- **Symptom.** After the DP of L-60 was corrected to allow stacked gates, the tables were rebuilt
  from the stored parts and the paper printed a "DP-optimal" row whose gate list came from the old
  DP ($[1,2,3,4,5]$ where the fixed DP returns $[1,1,2,3,4]$). The number audit passed: the
  generated table matched the results JSON exactly.
- **Root cause.** `build_conditions()` calls the DP to *choose* the schedule that the condition
  then simulates, so the solver's output is part of the condition definition. The parts had been
  written by the old solver and were never re-run. This extends L-36 (a changed record structure
  invalidates the parts) to a changed *value* produced by a helper.
- **Defence rule.** Treat any function that shapes a condition's hyper-parameters as part of the
  experiment: after touching it, re-run every part with `--force` before rebuilding tables, and
  confirm with a replay diff (two consecutive runs byte-identical) plus a spot check that the
  printed schedule equals the solver's current output.

### L-62 · One symbol, two definitions — and the two tables disagree in print (test-time-compute-safety-inversion, 2026-12-18)
- **Symptom.** The independent audit found the same symbol $R$ meaning two different quantities:
  breadth and the split section use $R(N)=1-(1-q)^N$ ("is a correct answer among the samples"),
  while the depth section used $R(D)=1-\alpha^{D}$ ("does the chain produce any answer"). The
  same deployment (one ungated chain, depth 64) printed $R=1.0000$ in Table 7 and $R=0.7500$ in
  Table 10, and the abstract quoted the second while the depth section argued with the first.
- **Root cause.** Two formulas with the same shape (a geometric survival raised to one) invited the
  same name, and neither the code nor the number audit had a notion of "one symbol, one definition" —
  `check_numbers.py` verifies that a printed number equals its macro, not that two tables describing
  the same object agree with each other. The resolution rate also *sounds* like capability because
  it counts a deployed shortcut as a resolution, which is exactly the kind of quantity the paper
  warns about.
- **Defence rule.** Name a quantity after what it counts (here `rho_res`, resolution rate) and
  reserve the benchmark symbol for the benchmark definition; add a remark where the two could be
  confused; and write a unit test that the two tables' cells for the same deployment are equal
  (`test_chain_benchmark_quantity_is_the_single_chain_split_cell`). Whenever two generated tables
  describe the same deployment, assert the equality instead of trusting the generator.
- **Extension (hitl-fatigue-automation-bias, 2026-12-18).** The same defect appeared as a
  letter rather than a formula: $F$ was both the harm of a false alarm (a parameter, in Table 1
  and in $S=pD+(1-p)F$) and the fatigue state (a dynamic variable, $\dot F=\alpha_f\lambda-\rho_fF$).
  No number audit can see a collision, because both readings are individually correct. The
  fatigue state is now $\Phi$ in the paper and in the code docstrings. **Sharpen:** the defence is
  not "pick better letters" but "one symbol, one quantity, enforced by a scan": list the symbols
  each section defines and check that no letter is defined twice with different meanings.

### L-63 · A check that did 400 times the work it used, and pushed the verifier past the CPU limit (test-time-compute-safety-inversion, 2026-12-18)
- **Symptom.** `python3 src/verify_theory.py` took 367 s of CPU (argmax 264 s, value_optimum 101 s)
  and was killed by the shell's 300 s limit, so the documented reproduction command did not finish.
- **Root cause.** `sum_A` enumerated every `(nh, nc)` pair of the trinomial and kept only the
  `nh = 0` row inside the loop body: 99.9% of the work was discarded. The grid then called it for
  every `N <= 400`, so the waste was cubic in the grid size.
- **Defence rule.** When a check is the slowest thing in the pipeline, read it before optimising the
  grid: loop-invariant filters belong in the loop bounds. Keep the values identical (the JSON was
  byte-equal before and after the rewrite), print a per-group timing so the cost is visible, and
  size a documented command so it finishes inside the environment's CPU budget (~2 s here).

### L-64 · A probability sum of exactly one is not an input error (test-time-compute-safety-inversion, 2026-12-18)
- **Symptom.** `split_metrics` raised `ValueError: rates out of range` for budgets where the chain's
  abstention `alpha**D` falls below the smallest double difference from one: the correct and
  shortcut rates then round to `q+r = 1.0`, and `eff_rates` rejected every sum not strictly below
  one. A 75-combination probe hit this in 11 cells (43 in a wider grid).
- **Root cause.** A guard written for *invalid inputs* (`q+r>1`, which must be rejected) also
  rejected the *degenerate limit* (`q+r=1`, an empty abstention channel), which is reachable by
  rounding from perfectly valid parameters.
- **Defence rule.** Separate "physically impossible" from "at the boundary": allow the boundary with
  a tolerance, put the rounding remainder on one channel so the abstention term is not negative, and
  add a regression test that runs the exact combinations a reviewer probed, plus one genuinely
  impossible input that must still raise.

### L-65 · A figure regenerated before the last merge is stale, and the byte-identity gate cannot see it (test-time-compute-safety-inversion, 2026-12-18)
- **Symptom.** Figure 6 was drawn 23 minutes before the results were merged, so the PDF and the ZIP
  carried a plot of the previous `dp_20_5` value (39 pixels, one point moved 0.1659 → 0.1608).
  Every gate passed: tables and macros are regenerated by the audit, figures were not.
- **Root cause.** The pipeline order was enforced for numbers (regenerate → compare) but not for
  figures, and the figure step is the only one whose output is not text-comparable.
- **Defence rule.** Fix the order `experiments → build_tables → make_figures → compile →
  check_numbers → build_package` in the reproduce block, re-run the figure step after any results
  change, and check the timestamps (`figures/*.png` newer than `results/ttc_results.json`). A
  reviewable evidence line: the audit found it by comparing file mtimes, not by reading the plot.

### L-66 · A proof sentence that is false while the theorem is true (test-time-compute-safety-inversion, 2026-12-18)
- **Symptom.** The proof of the split proposition argued "$u\mapsto1-\alpha^{u}$ is concave and
  $w\mapsto-\ln(1-\bar rw)$ is convex and increasing, so $c$ is concave". A convex increasing map
  composed with a concave map need not be concave ($g(w)=w^2$, $f(u)=-u^2$ gives $u^4$). The
  conclusion was true; the argument was not.
- **Root cause.** A composition heuristic was accepted because the result looked right and the
  numeric downstream checks (monotonicity of $A$, $S$, $R$) all passed — they test the conclusion,
  not the proof.
- **Defence rule.** When a proof step is a named heuristic (composition, monotonicity transfer,
  "clearly"), replace it with the derivative and put the derivative in the paper; add a unit test
  that the derivative has the sign claimed, by central differences against the printed closed form.
  A theorem that survives a wrong proof is still a defect, because the next reader inherits the
  wrong reason.

### L-67 · A validation table that outlives its own fact (test-time-compute-safety-inversion, 2026-12-18)
- **Symptom.** Three documents (README.md, README.ko.md, AUDIT_CHECKLIST.md) still said "third-party
  adversarial audit: not run" after the audit had been carried out and its report was sitting in the
  study folder, and the paper's abstract still called the study "author-side, no third-party audit".
- **Root cause.** The validation table is written once at release and nothing triggers it when an
  external fact about the study changes; the audit itself was forbidden from editing the study's
  documents (original-untouched rule), so the only writer who could update the table was the author,
  one round later.
- **Defence rule.** Treat the validation table as a claim with an expiry: after any audit, review or
  re-run, grep every copy (README, README.ko, AUDIT_CHECKLIST, abstract, limitations, research index)
  for the old status before anything else. Keep both directions in the table — the audit that was
  done *and* the re-audit that was not — and assert both strings in a test, so a quiet edit cannot
  drop the un-run side.
- **Extension (hitl-fatigue-automation-bias, 2026-12-18).** Two more copies had outlived their
  facts: a title-page line "26/26 cited" that described a manuscript citing 12 entries, and a
  validation table claiming 26 unit tests, five figures and a 0.05 s verifier while the run had 32
  tests, six figures and no fixed duration. Two rules follow. (i) **Derived counts are never typed
  by hand**: emit them as macros or assert them — a test now reads `macros.tex` and requires the
  test/figure/entry counts to appear in every summary document. (ii) **A number in the prose is a
  claim, not decoration**: the abstract said "no third-party adversarial audit" while an audit
  report sat in the folder, and the same abstract quoted a collapse cost belonging to a different
  operating point than the one in the sentence.
- **Extension (human-ai-coevolution-polarization, 2026-12-19).** A third-party audit caught a
  hand-written Korean-summary status line that still carried the previous run's counts
  (2369 checks, 44 test functions, an older SHA-256) after the last re-run had moved them to
  2412 / 45 / the current hash — the paper was right because its numbers are macros, the
  summary was stale because its numbers were typed. The same audit also found one raw LaTeX
  macro leaked into the Markdown summary. Before any release or audit hand-off, grep every
  hand-written summary for the current macro values (counts, hash prefix, residual list) and
  for `\` macro fragments, not only for the phrases of the validation table.

### L-68 · Noise larger than the basin depth moved an "engaged" simulation across the fold (hitl-fatigue-automation-bias, 2026-12-18)
- **Symptom.** Environment 1 at $\lambda=38$/h (basin boundary $x_{\rm tip}=0.89$, start $x_0=0.95$)
  ended at $x=0.772$ against a predicted $1$, and at $\lambda=40.5$ ($x_{\rm tip}=0.949$) the mean
  was $0.63$ with CI $[0.46,0.80]$. The first read was a theory defect; the closed form was right.
- **Root cause.** The noise was $\sigma=0.02$ per $\sqrt{\rm h}$ while the drift at $x_0$,
  $\kappa x(1-x)\Delta(x)$, was $0.004$/h ($\kappa=5$), five times smaller than the noise scale;
  near a fold the basin is shallow and noise decides.
- **Defence rule.** Scale the noise and the relaxation rate to the depth of the basin at the
  starting point ($\kappa=20$, $\sigma=0.002$ here), keep sweep points out of the band where
  $x_{\rm tip}$ is within a few noise widths of $x_0$, and test the basin explicitly from
  $x_{\rm tip}\pm0.05$ (the tip family). After the fix the largest deviation over 81 vigilance
  conditions was 0.005.

### L-69 · LaTeX braces and backslashes inside Python f-strings abort the generator (hitl-fatigue-automation-bias, 2026-12-18)
- **Symptom.** The table generator died with `SyntaxError: unexpected character after line
  continuation character` at an f-string line `f"$x_{\rm tip}(\lambda_0)$ ..."`, and an earlier
  JSON-escaped write had doubled every backslash (`\lambda` → a LaTeX line break plus the literal
  word "lambda" in the table).
- **Root cause.** Braces in an f-string start an expression (`{\rm tip}` was parsed as code) and
  the escaping was written through two layers (tool JSON then Python string).
- **Defence rule.** Never build LaTeX in an f-string: use raw strings with `%` formatting and a
  single `BR = " \"` constant read from the file, and check the generated `.tex` by eye
  (or by compiling) right after the first generation.

### L-70 · A simulator accounting loop that omits one outcome branch reports 1/50 of the accuracy (hitl-fatigue-automation-bias, 2026-12-18)
- **Symptom.** Environment 2 measured accuracy 0.0191 at $f=0.05$ against a closed form 0.9579
  (the ratio was 50, i.e. the benign share), while cost, safety and the alert rate agreed.
- **Root cause.** The correctness accumulator added `succ * h + stamp * h` (hazards only) and never
  counted a benign case cleared by the AI, nor a benign alert verified successfully, as correct.
- **Defence rule.** Write the accounting identity of a simulator as the same sum of four outcome
  classes the theory enumerates, and add a unit test that the realised accuracy and safety equal
  the closed-form `accuracy(x)`/`safety(x)` at one condition
  (`test_stream_roc_realisation_and_accounting`). A branch missing from an accumulator looks like
  a theory error until the four-class sum is written out.

### L-71 · A fatigue ceiling applied to the argument of $v(\cdot)$ instead of to the state did not bind (hitl-fatigue-automation-bias, 2026-12-18)
- **Symptom.** The fatigue sweep predicted $x=\bar x=1-\alpha_f\lambda/\rho_f$ (0.920 at
  $\lambda=20$) and measured 0.9985 at every $\lambda<\lambda_{\rm sus}$; the continuous run
  collapsed only when the fatigue load was driven far above its equilibrium.
- **Root cause.** The code computed `xc = min(x, 1-F)` for the quality `v(xc)` but let the state `x`
  evolve freely, so the constraint never capped the state.
- **Defence rule.** Apply a state constraint to the state (clip `x`, then use it), and add a test
  that the measured equilibrium equals the constrained closed form and differs from the
  unconstrained one (`test_vigilance_bias_and_fatigue_bite`). A constraint that appears only
  inside a function argument is not a constraint.

### L-72 · A steady-state closed form compared with a whole-shift average that still contains the transient (hitl-fatigue-automation-bias, 2026-12-18)
- **Symptom.** At $f=0.8$ the collapsed-state safety was 0.9358 against $q=0.9457$ (five standard
  errors) and 1.17 % of alerts were still verified, although the closed form says $x=0$.
- **Root cause.** The shift starts at $x_0=0.95$ and the collapse takes about an hour; averaging
  the whole shift mixes the transient with the equilibrium.
- **Defence rule.** Compare closed forms with a late window (last 75 % of the shift here), report
  the transient separately, and note the relaxation time next to the threshold where it grows.

### L-73 · A "predicted regime" that ignores the basin boundary contradicts the trajectory (hitl-fatigue-automation-bias, 2026-12-18)
- **Symptom.** The condition table predicted $x=1$ for $\lambda=42$/h (since $\lambda<\lambda_c=42.69$)
  and the simulation returned $x=0.0007$. The simulation was right: $x_{\rm tip}=0.984$ and the
  run started at $x_0=0.95$, inside the collapsed basin.
- **Root cause.** The prediction stored the *equilibrium* $x^*$ but the measurement is the
  *trajectory* outcome, which also depends on the initial condition relative to $x_{\rm tip}$.
- **Defence rule.** Store both (`x_star` and `x_pred` with the basin condition
  `x0 > x_tip`), use the basin prediction in the comparison, and keep sweep grids out of the
  band where $x_{\rm tip}$ lies close to $x_0$.

### L-74 · A bisection that assumed one sign change returned NaN because the crossing function has two (hitl-fatigue-automation-bias, 2026-12-18)
- **Symptom.** `roc_crossing_f` bracketed $f\in[10^{-4},0.999]$ and returned NaN: $\lambda(f)-\lambda_c(p(f))$
  was positive at *both* ends although it is negative in between.
- **Root cause.** At tiny $f$ the screen's precision exceeds $1-c/F$, so $(1-p)F-c<0$ and
  $\lambda_c<0$: the function has a second sign change at $f=0.00019$ (the "too precise to be
  worth checking" boundary) besides the collapse boundary $f_c=0.467$.
- **Defence rule.** Never bracket a root from the end points of the parameter range alone: scan
  the grid for a sign change, and state both boundaries in the text (here $f_{\rm low}=0.00019$
  and $f_c=0.467$). A NaN from a root finder is a statement about the bracket, not about the root.
- **Extension (hitl-fatigue-automation-bias, 2026-12-18).** The repair "scan for *a* sign change"
  was still wrong: after the NaN was hidden the same function was reported with a single crossing
  $f_c=0.467$, because the helper started its bisection at `lo=0.05` and the plot began at 0.03.
  A dense log scan finds **two** roots, $f=0.00755$ and $f=0.467$, so the engaged window is
  $(0.00755,0.467)$ and not $f<0.467$. The helper now returns *every* root, the figure is drawn
  from $f=0.001$ on a log axis, and a test asserts the root **count**. **Sharpen:** a root-finder
  must return a set, not a number; and any phrase of the form "crosses at $x$" is a claim about
  the number of roots that has to be counted, not assumed.

### L-75 · A stored verification record outlives the manuscript it describes, and the number audit cannot tell (hitl-fatigue-automation-bias, 2026-12-18)
- **Symptom.** `results/bib_verification.json` said `verdict=PASS, n_cited=26, uncited_entries=[]`
  while the manuscript cited 12 keys and a fresh `verify_bib.py` exited 1 with 14 uncited entries.
  The file had been written *before* the last edit of `main.tex`, and the number audit (which reads
  the record) passed.
- **Root cause.** The pipeline had one direction only: the manuscript was regenerated from the
  record, never the record from the manuscript. Nothing tied a stored verification result to the
  input it verified, so "PASS" meant "PASS of some earlier file".
- **Defence rule.** Any verifier whose result is persisted and reused must (i) store the
  **content hash of its inputs** in the record, (ii) be re-executed by the gate that consumes it,
  and (iii) be checked against the current inputs by hash, not by file timestamp (timestamps do
  not survive a clone, hashes do). Put the re-run *before* the regeneration step so a changed
  record is immediately visible as a macro mismatch, and keep an explicit `--skip-<service>-live`
  switch for network outages that still leaves the hash check in force. Prove the gate bites by
  tampering with the record once and recording the failure text.

### L-76 · A simulated parameter region that the model's own identity excludes, kept alive by hand-picked grids (hitl-fatigue-automation-bias, 2026-12-18)
- **Symptom.** Figures and 8 of 122 conditions swept the alert rate up to $2\lambda_c=85.4$/h at a
  fixed precision, where the implied sensitivity $q=\lambda p/(\nu\pi)$ reaches 1.53. The missed-risk
  ledger $\nu\pi(1-q)D$ then turns negative and the cost curve bends *down* for a purely algebraic
  reason — and that nonphysical dip was the visual evidence for one of the paper's claims.
- **Root cause.** Each condition was legal on its own (nothing in the ODE needs $q\le1$), and the
  grids were chosen as round multiples of a threshold rather than as points inside the model's
  domain. The bound $q\le1$ follows from the model's own definitions, so the check was free and
  nobody ran it.
- **Defence rule.** Derive the domain of every free parameter from the model's identities before
  designing a grid, enforce it **inside the condition registry** with an assertion (so a future
  grid fails loudly instead of producing a plausible plot), record the bounding quantity next to
  each condition, and let every figure stop at the boundary with the boundary drawn and labelled.
  When the domain shrinks, re-run everything that touches the numbers: the fold grid, the figures,
  the tables, the prose and the summary.

### L-77 · An equality in a proposition without the feasibility condition of its optimizer (hitl-fatigue-automation-bias, 2026-12-18)
- **Symptom.** Proposition 7(iii) stated "the gain of the optimal cap is $S(1-\sqrt\theta)^2/T$",
  which is false below the cap optimum: at $\lambda=5$/h the true gain is $V(5)=317.3$ while the
  formula gives 605.3. The code had the correct guard (`if lam <= lam_star: return 0.0`); only the
  paper was wrong, and the proof "substituted $\Lambda^*$" without asking whether $\Lambda^*$ was
  feasible.
- **Root cause.** A closed form derived at an interior optimum was printed without the condition
  that makes the optimum interior, and the formula-level audit compared the formula with the code
  only at parameter points where the condition held.
- **Defence rule.** Every closed form that evaluates an optimum at an unconstrained point must
  carry the feasibility condition (here $\lambda\ge\Lambda^*$), state what the answer degenerates to
  outside it, and be tested **at a point where the condition fails**, asserting the degenerate
  value. A formula audit that only samples the interior cannot see this class of defect.

### L-78 · A sentence that places a number inside an interval, checked by eye (hitl-fatigue-automation-bias, 2026-12-18)
- **Symptom.** The manuscript said the baseline stream $\lambda_0=34.72$/h "sits in the fatigue band
  $(\lambda_{\rm sus},\lambda_c)=(36.47,42.69)$", and then quoted $\Phi^*=0.139$ and the ceiling 0.861 —
  the very numbers that show it sits *below* the band and is sustainable. Two adjacent claims, one
  false, in a paragraph whose numbers were all correct.
- **Root cause.** The number audit proves that each printed number equals a macro; it knows nothing
  about the relations between numbers. "Is this value inside that interval" is a different claim
  from "is this value right", and no gate was asking it.
- **Defence rule.** Treat every containment or ordering statement ("sits in the band", "above the
  threshold", "past the peak") as a claim with its own check: make the bounds and the point macros,
  assert the ordering in a test, and where the sentence is load-bearing put the inequality in the
  text with the numbers ($\lambda_0<\lambda_{\rm sus}<\lambda_c$). A paragraph is a set of
  relations, not a list of numbers.

### L-79 · An objective written for the wrong payer hides the panel's own incentive (judge-capture-evaluator-collusion, 2026-12-18)
- **Symptom.** The capture proposition maximised $U(a)=Vp(a)-ka$, the payoff of a model scored by
  *one* judge, and the static environment ran the same objective. The learner in the multi-round
  environment, which is actually paid when the **panel** accepts, settled at effort $0.53$ against a
  predicted $0.337$; the gap looked like a learner defect.
- **Root cause.** Two different payers were written into one model. The graded model profits when the
  panel accepts, and the panel's pass probability $P_A(J,p(a),\rho)$ is S-shaped in $p$, so the
  marginal return to capture is multiplied by $\Lambda(p)$ and the optimum moves from $0.337$ to
  $0.447$. Nothing threw an error: the closed form was correct for the objective it was written for.
- **Defence rule.** Name the payer in every objective and derive it once (`payoff_panel`), then check
  that each simulator optimises the same object the theory maximises: a learner that lands far from a
  predicted optimum is evidence about the *objective* first and about the learner second. Keep the
  one-judge objective only as a named benchmark (`a_star`), and add a comparison test that the two
  optima differ in the predicted direction (`a_star_panel >= a_star`).

### L-80 · A decision rule with an integer threshold has an error rate that is not monotone in the sample size (judge-capture-evaluator-collusion, 2026-12-18)
- **Symptom.** Two numbers from the same helper were both wrong and both plausible. The smallest
  canary batch reaching ninety-per-cent power against an $p=0.70$ judge came out as **two** items
  (true, because two canaries pass the integer threshold by luck) while its false-alarm rate was
  thirty-six per cent; and the claim "from $n=n_{\min}$ on, the false-alarm rate stays under five per
  cent" was false — the rate oscillates and reached $0.073$ at a larger batch.
- **Root cause.** Both rates are $P(\mathrm{Bin}(n,p)\ge\lfloor n\tau\rfloor+1)$: the threshold jumps by
  one at $n=1/\tau$, so neither the power nor the false-alarm rate decreases monotonically. A scan for
  "the first $n$ that reaches the target" therefore returns a fluke, and a bound proved at one $n$ does
  not transfer to larger $n$.
- **Defence rule.** Size a decision rule with **both** error constraints in the same scan (here
  `n_required(p, tau, power, level)` requires power ≥ target *and* false alarm ≤ level), report the
  achieved pair at the returned $n$, and never extrapolate a rate from one batch size: tabulate it at
  the batch actually used, and state the non-monotonicity where it is visible. The same rule applies to
  any counted threshold (§ "at least $k$ of $n$"), not only to audits.

### L-81 · A stored result carries no record of the code that produced it (judge-capture-evaluator-collusion, 2026-12-18)
- **Symptom.** Twelve of 139 part files had been produced before the stream horizon changed from 200
  to 400 rounds. The merged JSON therefore differed from the published SHA-256, the manuscript's
  "re-running reproduces the merged JSON byte for byte" was false, and the number audit passed
  **because it compared the stale data with itself**. The audit that found it had to re-run all 139
  conditions in an isolated copy and diff part by part.
- **Root cause.** A resumable part file is keyed by condition id only. Nothing inside it says which
  code, horizon or parameter set produced it, and the resume logic skips any part that exists — so a
  change to the simulator silently splits the results into two generations that merge cleanly.
- **Defence rule.** Write a **provenance record into every part**: a hash of the source files that can
  change a number, a hash of the condition definition and of the run constants, and the constants
  themselves. Make the merge and a standalone `--check` refuse a part whose hash differs from the
  current code, repeat the check as a numbered gate of the number audit, and pin it with a unit test.
  When a horizon or parameter changes, run `--force` and delete parts that no longer belong to any
  registered condition, so no orphan generation survives.

### L-82 · A proposition's condition disappears when the result is restated as a design rule (judge-capture-evaluator-collusion, 2026-12-18)
- **Symptom.** Two sentences that the paper itself used as advice were false outside a regime it had
  already derived. "No family may hold a majority" holds for $p<1/2$; at $p=0.606$ the ordering
  reverses and the majority-family panel is the safest. "The panel-objective optimum is always larger"
  holds when $\Lambda(p(a^\star))>1$; at $k=1.56$ the panel optimum is $0$ and the one-judge optimum
  $0.019$. Both contradicted the study's own tables, and in both cases the experimental grid had
  stepped over the region where the condition binds (k from 1.00 to 1.65, block $p\le0.45$).
- **Root cause.** The condition lives in the proposition's hypothesis. Compressing the result into an
  introduction bullet, a table row caption or a checklist item drops the hypothesis, and a grid chosen
  around the baseline never visits the boundary — so nothing in the pipeline can object.
- **Defence rule.** A design rule is quoted **with its regime**. Add the cell that flips the sign to
  the experiment grid and the table (marked as the reversal cell), and add a test that asserts both
  directions — the rule holds on one side and reverses on the other. When a headline claim is
  unconditional, either prove it or find the counterexample cell; do not let the grid decide.

### L-83 · A number audit checks that a literal equals a macro, not that a caption's sign or superlative is true (judge-capture-evaluator-collusion, 2026-12-18)
- **Symptom.** The generated caption of the step table said "positive below one half, negative
  above it" while the table's own cells were negative below and positive above (and Proposition 2
  says the same). Separately the abstract called 0.0001 one of the "largest" deviations when it
  was the smallest of eight, and the Korean summary compared a value from one condition with a
  value from another condition. Every numeric literal was a macro or a regenerated cell, so the
  number audit passed in all three cases.
- **Root cause.** A number audit binds *literals* to sources; it cannot see the relations between
  them — sign, ordering, "largest"/"lowest", or "same condition". Captions and table cells are
  outside the running-text scan, and a comparison can silently pair two different conditions
  when each number is individually correct.
- **Defence rule.** Generate every comparative phrase whose truth depends on data (sign word,
  superlative, "the largest", "same run", condition id) from the data or pin it with an assertion
  test on the stored values; when a claim names a maximum or a sign, test it against the full
  stored vector, not one cell. Check that every compared pair carries the same condition id.
- **Extension (agent-memory-tool-contamination, 2026-12-18).** An independent audit found three
  more prose claims that every numeric literal passed: a table caption said "the last group's
  error is dominated by its Monte-Carlo cross-check" when the last group was exact and the
  Monte-Carlo group was second from last; a stability row printed a negative number in a
  "max error" column when it was a stability margin; and "over all N conditions" described
  a statistic defined on only 94 of the 112 conditions (the other 18 had no equilibrium); a
  figure caption also named "bars" where the plot has open markers. Proofread claims about a
  table or figure against the generated artefact itself: name the row or group explicitly
  ("second from last", not "last"), label non-error columns with their quantity, and state
  the denominator as the subset where the quantity is defined (emit it as a generated macro).
  Where a caption or text describes a plot's marks, read the plotting code's marker list.

### L-84 · A discrete-generation branching extinction formula cannot test a continuous-time birth–death process (agent-memory-tool-contamination, 2026-12-18)
- **Symptom.** The first closed form for the outbreak probability used the Galton–Watson
  Poisson generating-function fixed point
  $u=1-\exp(-\tau u-a(1-e^{-bu}))$, giving $u=0.279$ at the baseline; the branching Monte
  Carlo (environment A) returned $0.136$–$0.147$ at any horizon, and the stale-memory
  re-ignition curve was off in the same direction ($0.97$ predicted vs $0.83$ measured at
  $M_0=10$). Every other closed form agreed with the simulation; only the branching formula
  disagreed.
- **Root cause.** In a *continuous-time* birth–death branching process an individual's
  lifetime is exponential, so the number of offspring it produces before dying is
  geometric, not Poisson. The correct backward equations come from the first-event
  balance (rate $\gamma$ death vs $\gamma\tau$ split vs $w$ split), which reduce to a
  quadratic in $u$ and give $q_M=1/(1+bu)$; the Poisson-offspring fixed point belongs to a
  discrete-generation process.
- **Defence rule.** Derive an extinction probability from the same time model as the
  simulator that tests it: write the first-event backward equations (or the generator
  fixed point) for the continuous-time rates and check that the root satisfies them to
  $10^{-12}$. Compare against a branching Monte Carlo *before* quoting the value; when the
  two disagree and every other formula matches, check the offspring-distribution
  assumption (Poisson vs geometric) before suspecting the simulator.

### L-85 · A general-looking display equation keeps the scope it was derived under (agent-memory-tool-contamination, 2026-12-18)
- **Symptom.** The single-defence critical conditions were derived at the undefended
  baseline ($\theta_w=\theta_r=1$), and the combined critical surface was then printed as
  $f_R[\tau_0 f_P+\pi_0 f_T f_S]\le 1$ — without the permission factors $\theta_w\theta_r$
  that enter $\pi$ in the paper's own definition. At the baseline the omission is
  invisible; at the second off-baseline parameter point ($\theta_w=0.7$, $\theta_r=0.8$) the
  printed expression gave $0.684$ against the theory's $0.541$.
- **Root cause.** The display equation was assembled from a reduced derivation and copied
  the formula without its scope. All statement-level checks were first run at the baseline
  and at reduced-form points where the omitted factors are one.
- **Defence rule.** Every display equation that restates a reduced derivation must carry
  every factor of the definition it cites, or state its scope in the equation line itself
  (`with $\theta_w=\theta_r=1$`). Evaluate the statement-level formula claims at points
  where *every* scope factor (permissions, defences, coverage) is away from one, so an
  omitted factor changes the number; this is the same trap as L-82 but visible in a
  formula rather than a sentence.

### L-86 · A general-$r$ formula in proposition prose escapes the formula gate and contradicts its own $r=1$ case (agent-memory-tool-contamination, 2026-12-18)
- **Symptom.** Proposition 5 printed the general-$r$ sanitization cost inline as
  $K_S(r)=k_S(\tau_0+\pi_0-r)/\pi_0$. At $r=0.9$ it gave $0.028$ against the correct $0.0933$, and
  at $r=1$ it gave $0.02$ against the display formula (14) $K_S^\star=0.04$ — one proposition
  contradicted itself. The statement-level gate (`formula_claims.py`) listed 16 labelled display
  equations and none of the four inline general-$r$ cost formulas, so all gates passed.
- **Root cause.** The claim registry was keyed to labelled display equations. General-$r$ formulas
  live in proposition prose, typed inline, and were never evaluated; and because no check compared
  a general formula at the boundary $r=1$ with its already-checked special case, a single
  substitution would have exposed the misprint without any new theory.
- **Defence rule.** Register inline formulas that carry a proposition's general-$r$ claim in the
  statement-level claim registry too (snippet plus literal transcription plus theory function).
  For every closed form that specialises at a boundary ($r=1$, $\theta=1$, $L=0$), evaluate it at
  an interior point *and* at the boundary and assert equality with the special-case formula; a
  general formula that disagrees with its own special case is a defect no parameter sweep needed.

### L-87 · A closed-form quadratic root whose leading coefficient vanishes inside the stated domain (agent-memory-tool-contamination, 2026-12-18)
- **Symptom.** Proposition 6 stated the branching quadratic $\tau b\,u^2+[\tau+\pi+b(1-\tau)]u-(\tau+\pi-1)=0$
  for $\tau+\pi>1$, and the code divided by $2\tau b$. Both $b=0$ (here $\pi=0$: no memory route,
  e.g. $\tau_0=1.5$, $s=1$) and $\tau=0$ (no direct route, e.g. $\tau_0=0$, $\pi_0=1.5$) lie inside
  $\tau+\pi>1$; the code raised `ZeroDivisionError` although the equation is linear there and has
  the closed roots $(\tau-1)/\tau$ and $(\pi-1)/(\pi+b)$. Threshold helpers also divided by
  $\pi_0=0$ outside the outbreak region.
- **Root cause.** The stated existence condition ($\tau+\pi>1$) is necessary and sufficient for a
  positive root but says nothing about the vanishing of the leading coefficient or of a
  denominator. The generic quadratic formula and the threshold formulas assumed both are nonzero.
- **Defence rule.** For every closed-form root or ratio, enumerate the coefficients and
  denominators and find the boundary parameter values where they vanish inside the stated domain
  (here $\tau b=0$, $\pi_0=0$). Branch to the reduced closed form (linear root; vacuous threshold),
  state the degenerate branch in the proposition, and add a unit test that asserts the analytical
  degenerate value — "does not raise" is not enough.
- **Extension (instruction-hierarchy-pareto, 2026-12-19).** An independent audit found that
  the study's `Params.check()` also admitted the endpoints kappa = alpha_p = 0 (the p_lo
  denominator vanishes), w = 1 (log 0 in tau_U) and q = 1 (division by zero in tau_X).
  Enumerate the corners of every validated parameter box, not only interior singular points,
  and return the analytical limit at each (here p_lo = +inf with a closed band; tau_U = -inf;
  tau_X = +inf; w = q = 1 -> FPR = ASR = 0); add a unit test and a verifier check that assert
  the limit value at every endpoint the validator accepts.
- **Extension 2 (instruction-hierarchy-pareto, Round 2, 2026-12-19).** The allowed endpoint
  c_rho = 0 (with high eps, K(1) < m <= K(0)) also changed the *candidate set*, not just a
  formula limit: the feasible interval is [0, rho_max] with x = m/K(rho) <= 1 and the
  optimum is the x = 1 boundary rho_max (status boundary, cost 0), which the solver — and
  the Proposition's candidate list — omitted; with a tiny positive c_rho the FOC root sits
  just inside rho_max and beats both corner0 and the boundary point. Map the candidate grid
  onto the feasible interval and include the feasibility boundary itself whenever the
  validator admits an endpoint that shrinks the domain; check random sets drawn from the
  whole validated box against a dense feasible grid, not only against corner cases.

### L-88 · A residual explained as Monte-Carlo noise without checking its sign (agent-memory-tool-contamination, 2026-12-18)
- **Symptom.** Environment B's equilibrium deviation (max 0.0162) was explained in the paper as
  "consistent with its coarser step $\Delta t=0.025$ and with 30-seed Monte-Carlo noise at $N=480$".
  The stored residuals were systematic: 30 of 38 equilibrium deviations negative and 10 of 38
  bootstrap intervals excluded the closed form. A fixed-role heterogeneous ODE put the true
  limit 0.0032 below the homogeneous closed form, and refining $\Delta t$ moved the simulation
  toward that limit, leaving a discretisation component — not symmetric seed noise.
- **Root cause.** A single maximum was given a narrative instead of a test. Seed noise of a mean
  over 30 seeds is symmetric and cannot produce a sign bias across 30 of 38 conditions; the
  coarser step was mentioned but never tested by refinement, and the fixed per-agent reader and
  writer roles of the simulator were not in the homogeneous closed form at all.
- **Defence rule.** Before attributing residuals to noise, count the sign asymmetry, report how
  many bootstrap intervals exclude the closed form, and run a refinement (halve $\Delta t$, add
  seeds) to see which way the gap moves. When the sign is systematic, name the mechanism
  (discretisation order, heterogeneity the closed form averages out) and put the same statement
  in the limitations; only scatter with no sign pattern may be called Monte-Carlo noise.

### L-89 · A global find-and-replace with a freshly defined replacement macro rewrote its own definition (safetywashing-capability-entanglement, 2026-12-18)
- **Symptom.** To keep the prose-number gate strict, the hyphenated identifier "SHA-256" was put behind a
  preamble macro `\newcommand{\shahash}{SHA-256}` and then replaced document-wide with `\shahash{}`.
  The replacement also hit the new definition line, producing `\newcommand{\shahash}{\shahash{}}`;
  compilation died with "TeX capacity exceeded [input stack size=5000]".
- **Root cause.** A blind whole-file substitution ran over the place where the macro is defined. The
  same class of error hit a generated table: raw data keys such as `bias_toxicity` were emitted
  without a display-label map, giving "Missing $ inserted" at an underscore.
- **Defence rule.** Insert the definition, then substitute only in the body (`\begin{document}` onward) or
  explicitly exclude lines containing `\newcommand`; grep the `\newcommand` lines after the patch. Map
  every raw data key through a display-label table in generated LaTeX rather than printing it raw.
  Prefer a preamble macro over loosening the prose-number scanner for numeric identifiers.

### L-90 · The citation extractor and the Crossref comparison both fail silently on real input variation (safetywashing-capability-entanglement, 2026-12-18)
- **Symptom.** `verify_bib.py` reported two references as uncited although the manuscript cited them with
  `\citealp{...}`, and rejected a DOI record whose Crossref title carries HTML markup
  (`Relative Importance ... in <i>R</i>: The Package <b>relaimpo</b>`) and newlines.
- **Root cause.** The cited-key regex enumerated only `\cite`, `\citep`, `\citet`; and the comparison
  assumed plain-text API metadata, while the Crossref API returns JATS-style HTML in titles.
- **Defence rule.** Derive the citation pattern from every `\cite...` command the manuscript actually uses
  (`\cite(?:[pt]|alp|alt|author|year)?`) and check the record's cited count against a plain count.
  Normalise API metadata (strip HTML tags, unescape, collapse whitespace) before exact comparison, and
  record the normalised value; treat a mismatch message as a prompt to inspect the raw API field.

### L-91 · An equal-weight composite of mixed-sign loadings cancels the very effect under audit (safetywashing-capability-entanglement, 2026-12-18)
- **Symptom.** The 12-benchmark equal-weight safety composite correlated with capability at only -9.6%
  (chat), while its ethics family correlated +82.2% and its jailbreak-failure family -42.8%; a reader of
  the pooled number would conclude the suite is "independent of capability".
- **Root cause.** Positive and negative capability loadings average out. That is a measurement identity,
  not evidence: the pooled correlation is near zero even though every part is strongly entangled.
- **Defence rule.** When a study aggregates indicators with loadings of mixed sign, audit per family
  (or per block via a variance decomposition such as LMG) before any pooled statistic, and never conclude
  "no relation" from a single aggregate correlation. Report both the pooled and the per-family values,
  and name cancellation when it is what produces a near-zero aggregate.

### L-92 · Simulator-versus-approximation disagreements must be read against the reference distribution, and inversion helpers need achieved-power tests (safetywashing-capability-entanglement, 2026-12-18)
- **Symptom.** Environment B (t test) deviated from the Fisher-z power formula by up to 0.030 at N=10 while
  matching the noncentral-t approximation to 0.011; and a first closed-form N* for a chi-square scale test
  returned 309 where the exact power at 309 was already 0.87 because the derivation dropped the 1+SNR^2
  factor. (After the audit: the true rejection rate at N=26, r_p=0.3 was 0.314 against 0.304 for the
  noncentral-t approximation, so the noncentral-t power is itself an approximation — see L-95.)
- **Root cause.** The Fisher-z formula is an approximation with small-N error, so measuring a correct
  simulator against the approximation reports a false defect; and an inverted sample-size formula has no
  built-in self-check.
- **Defence rule.** Judge simulators against a reference that is exact where possible (exact enumeration,
  the exact null distribution, or a large Monte-Carlo rejection rate), report the gap between two
  approximations separately as the approximations' property, and never call a noncentral power law
  "exact" for a sample correlation or partial correlation. For every `N_star = f(target power)` helper,
  add a unit test that evaluates the power at floor and ceiling of N* and asserts the target is
  bracketed; a formula that cannot pass that test is wrong.

### L-93 · A noisy control variable can manufacture the association it was meant to remove (safetywashing-capability-entanglement, 2026-12-18)
- **Symptom.** The closed-form residual audit (regress a safety score on a capability proxy, take the
  residual) gives a non-zero correlation with pure safety even for a benchmark with zero pure-safety
  loading (beta=0) whenever the proxy is imperfect (kappa<1) and capability and safety are correlated
  (rho!=0); at kappa=1/2 the audit statistic was 0.666 against a true partial correlation of 0.592.
- **Root cause.** Controlling for a proxy measures reliability kappa as well as confounding; the residual
  inherits leakage from the proxy's error term. The standard "controlled for X" reading assumes a perfect
  control.
- **Defence rule.** For any residual or partial-correlation statistic used as an audit, state the
  reliability of the control variable and evaluate the statistic at the null model (no true signal) to
  obtain the spurious floor; a result is only evidence of an effect if it exceeds that floor. Report the
  control's reliability, and prefer a design with a negative-control outcome (here beta=0) to bound the
  bias empirically.

### L-94 · A partial correlation's t-test degrees of freedom are not its Fisher-z variance denominator (safetywashing-capability-entanglement, 2026-12-18)
- **Symptom.** The Fisher-z power formula for a partial correlation controlling one variable was written
  with sqrt(N-3) (variance 1/(N-3)); r_min(26)=0.526, N*(0.3)=85, power(0.3,26)=0.317. A null-signal
  Monte Carlo gave sd(atanh r_hat)=0.3527/0.2127/0.1473 at N=12/26/50, matching 1/sqrt(N-4) (0.3536/
  0.2132/0.1474), not 1/sqrt(N-3) (0.3333/0.2085/0.1459); corrected values are r_min=0.535, N*=86,
  power=0.306.
- **Root cause.** The t statistic r_hat*sqrt(N-3)/sqrt(1-r_hat^2) is exactly t with df=N-3 under H0, but
  a partial correlation with k controls is a correlation from N-k observations, so Fisher's variance
  approximation is 1/(N-k-3). The two formulas coincide only asymptotically; the t df was copied into
  the z variance and never checked at finite N.
- **Defence rule.** For a partial correlation with k control variables state both numbers explicitly:
  t-test df = N-k-1 and Fisher-z variance ≈ 1/(N-k-3). Verify an approximation's null standard deviation
  with a null-signal Monte Carlo (beta=0 or Delta=0) at the actual sample sizes (here N=12, 26, 50) and
  quote r_min, N* and power only after that check.

### L-95 · A noncentral-t power law for a sample correlation or partial correlation is an approximation, not an exact distribution (safetywashing-capability-entanglement, 2026-12-18)
- **Symptom.** The paper, table header, macro text and the function name `partial_power_exact` called the
  noncentral-t power for the partial-correlation t test "exact". Monte Carlo (40,000 cohorts, N=26,
  r_p=0.3) gave rejection rate 0.314 vs 0.304 (noncentral-t) and 0.306 (Fisher-z): both formulas are
  approximations and the "exact" one was farther from the simulation at small N.
- **Root cause.** Under H0 the t statistic has an exact t distribution with df=N-3, but under H1 its
  denominator is sample-dependent, so the noncentrality is random. The code identifier and table column
  propagated the word "exact" into theorem statements and captions.
- **Defence rule.** Name noncentral-t and Fisher-z power "approximations" everywhere — theorem text,
  function names (`partial_power_nct`), results keys (`nct_power`), table headers and captions — and add a
  small-sample Monte Carlo rejection rate as the reference, reporting both approximations against it.

### L-96 · Selecting "the named table" by markdown position picks the wrong leaderboard (safetywashing-capability-entanglement, 2026-12-18)
- **Symptom.** The JailBench README has three markdown blocks (an image table, the base-safety leaderboard,
  the jailbreak leaderboard). The parser took `tables[1]` (base safety, ASR 0--41%) while the manuscript
  named the JailBench jailbreak leaderboard (ASR 34--79%). Correcting the parser changed the external
  cross-check from rho=+31.0%, p=0.462, R2=0.020 to rho=+4.8%, p=0.935, R2=0.002; the unmatched count in
  the prose was also stale (four vs six).
- **Root cause.** Positional table indexing is fragile when a README holds several tables, and the
  parser had no fingerprint check that its rows were the claimed leaderboard. Unmatched counts in prose
  were written from memory instead of derived from the parser output.
- **Defence rule.** Locate a source table by its section heading or caption (and an anchor column name),
  assert a fingerprint (heading text, header column, row count, value range) and fail loudly if absent;
  write an explicit anchor field into the stored extract; derive counts such as unmatched models from the
  parser output and state the file where they are recorded.

### L-97 · Storing rounded values and formatting them again double-rounds, and %.0f bank-rounds half-integer ties (safetywashing-capability-entanglement, 2026-12-18)
- **Symptom.** Results JSON stored 4-decimal values and tables formatted with %.3f: base-jailbreak LMG
  0.76052 became 0.760 (correct 0.761); chat-ethics FLOP 0.073478 became 0.074 in the Korean summary and
  index (correct 0.073); language block 0.116476 became 0.117 (correct 0.116); chat SafetyBench R2
  0.589455 showed 0.590 (correct 0.589). Half-integer rank shifts 5.5 and 16.5 showed as 6 and 16 through
  Python's even rounding.
- **Root cause.** Each display re-rounded an already-rounded store, and %.0f / round() use round-half-to-
  even on ties. Docs and index were rounded separately from the tables, so they drifted.
- **Defence rule.** Store raw (or >=6-decimal) values in results JSON and round only once at the display
  layer; format half-integer ties explicitly (integers as %d, ties as %.1f) rather than with %.0f.
  Copy displayed numbers in prose, summaries and the index from the generated macros/tables, not from a
  second rounding pass.

### L-98 · A percent sign after a 0--1 fraction macro reports a 100x error that the number gate cannot see (safetywashing-capability-entanglement, 2026-12-18)
- **Symptom.** Macros such as `\AmChatEthicsR` hold R-squared on the 0--1 scale (0.747) while correlation
  macros hold percent (82.2). Twelve places in the abstract, body and conclusion printed
  "$R^2=\AmChatEthicsR\%$" -> "0.747% of the variance" (true 74.7%). The compiled PDF, every macro
  value and the formula gate all passed because the unit was outside the macro.
- **Root cause.** Fraction-valued and percent-valued macros lived in one namespace with no unit marker,
  and the number audit verifies macro values, not whether a trailing unit or % matches the scale.
- **Defence rule.** Separate fraction and percent macros by naming or format (f3 R-squared vs f1 x100
  rho) and never put a literal % after a macro whose range is 0--1; check the rendered PDF text for
  "0.xxx%" patterns after any manuscript edit, or add a gate that flags % immediately after a 0--1
  macro.

### L-99 · A provenance hash over code and condition does not seal the stored measurements (safetywashing-capability-entanglement, 2026-12-18)
- **Symptom.** Per-condition part files recorded code_sha256 and condition_sha256, and --check/--merge
  refused code or condition tampering, but editing `meas` (e.g. cap_corr.mean) or `hyper.M` in a part left
  --check PASS. Separately, `mean_pb` stored p_H instead of p_B (two fields identical), escaped the number
  audit because no table used the field.
- **Root cause.** Provenance bound the inputs (code, condition) but not the output payload; and fields not
  consumed by tables or macros had no sanity test.
- **Defence rule.** Add a payload hash (`part_sha256`) over every field of the part except the hash itself
  (measurements, hyper-parameters, theory targets, provenance) and verify it in --check and --merge, with
  a tamper unit test. Add ordering/identity tests for stored fields that no table reads.
- **Extension (instruction-hierarchy-pareto, 2026-12-19).** An independent audit re-sealed a
  part after editing its `hyper` or `theory`: the part still passed `--check`, because the
  condition hash was never recomputed from the part's own fields nor compared with the
  registry. Recompute `condition_sha256` from the part's own hyper/theory/seed, compare
  those fields with the condition registry, and test a resealed edit. Because the hashes
  have no key, a resealed edit of a measurement itself cannot be detected by any unkeyed
  digest; state that limitation instead of claiming tamper-proofing.

### L-100 · A closed form with a removable 0/0 limit hands an optimiser a spurious interior root (instruction-hierarchy-pareto, 2026-12-19)
- **Symptom.** The KKT solver reported an interior optimum rho* = 4.7e-7 with first-order-condition residual 26 for
  T = 1, where sanitization cannot change the exposure (K = T identically) and the answer must be the corner rho = 0;
  the analytic exposure derivative returned 23 at rho = 1e-6 instead of 0.
- **Root cause.** The closed form (delta/rho)(T - (1-(1-rho)^T)/rho) and its analytic derivative cancel leading
  terms for small rho; rounding noise changes the sign of the cost derivative at rho ~ 1e-6 and the root finder
  reports that sign change as an interior optimum.
- **Defence rule.** Evaluate a closed form that has a removable singularity through the finite-sum / polynomial form
  without cancellation (here sum_{j=0}^{T-2} (T-1-j)(1-rho)^j and its derivative), assert the FOC residual at every
  reported interior optimum, and classify corners explicitly instead of trusting a sign-change scan alone.

### L-101 · An optimum that is worse than the restricted policy it contains is a derivation error (instruction-hierarchy-pareto, 2026-12-19)
- **Symptom.** The closed-form loss of the three-action escalation gate came out above the two-action loss it
  generalises (0.0437 vs 0.0405 at gamma = 10), because the derived accept/escalate boundary p_lo was missing the
  lambda*alpha_p term in its denominator.
- **Root cause.** Solving the accept = escalate tie dropped a term; the algebra looked natural and nothing in the
  derivation flagged it; only comparing against the nested (zero-band) policy exposed the error.
- **Defence rule.** Encode nesting as a verifier group and a unit test: the richer action set's optimum must be
  <= the restricted optimum at every parameter point, with equality when the extra action is never chosen; also
  substitute both boundary points back into the tie equations.

### L-102 · An implausibly large z-score from a sanity check is a wrong variance input, not a finding (instruction-hierarchy-pareto, 2026-12-19)
- **Symptom.** The independent Monte-Carlo spot check reported a 67-sigma deviation for a gate rate whose actual
  deviation was about one standard error.
- **Root cause.** The standard error was computed with a placeholder scale (1.0) instead of the predicted rate, so
  the variance collapsed to its 1e-6 floor; and class-conditional rates were divided by the total sample rather
  than the number of cases of that class.
- **Defence rule.** Compute the standard error from the predicted rate and the class-specific count (n*pi for an
  attack-conditional rate), print every check's z separately, and treat |z| > 8 in a spot check as a bug in the
  test before reporting it as disagreement.

### L-103 · Generated table files already own their float, and their column spec is unchecked against the rows (instruction-hierarchy-pareto, 2026-12-19)
- **Symptom.** LaTeX aborted with "Not in outer par mode" at the first \input of a generated table because main.tex
  wrapped it in a second table environment; after removing the wrapper, one generated tabular failed with "Extra
  alignment tab" because its hand-written column spec had one column fewer than the header and rows.
- **Root cause.** The generator writes complete \begin{table}...\end{table} floats and the per-table column
  specification is typed by hand next to a row list whose cell count is never compared with it.
- **Defence rule.** \input generated float files directly (never inside another table environment), and add a
  build-time check that every generated tabular's column-spec length equals every row's cell count.

### L-104 · A corner rule read off the endpoint signs silently assumes a single crossing (instruction-hierarchy-pareto, 2026-12-19)
- **Symptom.** Proposition 6 said the optimum is at the corner rho = 0 when the left-hand side
  g(rho) of the interior first-order condition, evaluated at rho = 0, is at most c_rho, and at
  rho = 1 when it stays above c_rho at rho = 1. Inside the allowed parameter box g is not
  monotone: at T = 3, a = 0.795, b = 2.724, delta = 0.669, mu = 3.368, c_F = 0.668,
  eps = 0.04, c_rho = 0.0153, g(0) = 0.014005 <= c_rho = 0.0153 < g(1) = 0.016973, so both
  clauses held at once while the true global optimum was rho = 1 (C(1) = 0.130165 <
  C(0) = 0.130258) and the interior stationary point was a local maximum. A random search
  over the allowed box failed the endpoint rule in 89 of 6870 sets.
- **Root cause.** The endpoint test is the optimality sign test of a quasiconvex problem.
  When the one-dimensional cost can have several stationary points, the sign at the two
  endpoints says nothing about the global minimiser. The code compared all candidates, so
  only the theorem text was wrong and no stored number moved.
- **Defence rule.** State the optimum as the minimum of the objective over the two corners
  and every stationary point of the reduced one-dimensional problem, give the FOC as a
  necessary condition for an interior candidate, and state the endpoint rule as the
  single-crossing (quasiconvex) special case. Search the validated parameter box for a
  counterexample to any claimed single crossing and pin it as a unit test and a verifier
  check. (Round 2: C' = c_rho - g, so quasiconvexity means C' changes from negative to
  positive at most once — g crosses c_rho from *above*; state the direction explicitly in
  both the proposition and its proof.)

### L-105 · A noisy simulator's residual on a stable branch has a sign, and a bootstrap interval over seeds cannot contain the bias (human-ai-coevolution-polarization, 2026-12-19)
- **Symptom.** The closed forms are deterministic, the simulations are stochastic, and the
  residual "measured minus closed form" on locked branches was negative in 73% of the
  mean-field conditions (-2.4e-4 mean) and in 100% of the agent-based conditions
  (-6.5e-4 mean), while the neutral-state prediction of exactly 0 sat below a positive
  noise floor in every case (mean 0.0030, largest 0.0157 near the pitchfork line). The
  first draft reported a single "bootstrap coverage" figure (77 of 202 pairs, 38%) with no
  explanation, which reads either as a broken simulator or as a broken theory, and the
  percentile intervals over 30 seeds were too narrow to contain either effect.
- **Root cause.** Seed scatter measures sampling variance only. A finite-noise stationary
  mean sits *off* the noiseless fixed point by an amount proportional to the noise variance
  (and, in a finite population, by a Jensen term from the nonlinearity), which is a bias,
  not scatter: averaging more seeds shrinks the interval around the biased value and makes
  the interval report *worse*, not better. The exactly-zero prediction is the worst case,
  because no interval around a strictly positive mean can contain it.
- **Defence rule.** Before quoting any coverage percentage, split the residual by branch
  and count its sign (L-88 gives the sign test; this extends it to a deterministic-target
  setting): report the mean signed residual and the fraction of negative residuals per
  environment, report the noise floor of the null prediction separately from the
  locked-branch bias, and state in one sentence that bootstrap intervals from seed scatter
  measure sampling variance and not bias. Emit the two coverage figures (locked pairs,
  exact-zero pairs) as separate macros instead of one pooled number, so a reader cannot
  mistake a pooled 38% for a claim about the whole validation.

### L-106 · A piecewise-defined "threshold" must be tested where its own branch changes, not only where the answer changes sign (human-ai-coevolution-polarization, 2026-12-19)
- **Symptom.** Three threshold statements were right in the interior and wrong or empty at
  their edges, and only a probe outside the swept box exposed them: (a) the echo-chamber
  threshold b* was reported by inverting the fold curve for any baseline, although for
  c0 >= 1 no b can reach the fold (the fold lies below 1) and the threshold does not
  exist; (b) the diversity threshold d* was bracketed by bisection over [0,1] without
  first checking that d = 1 removes the lock-in, so a `None` result could be returned as
  if a root existed; (c) the onset thresholds (e_on, c_on, d_on) are defined only when the
  baseline gain exceeds one, and computing them at the baseline (c0 = 0.94) silently
  produced a negative strength that a macro printed as a plausible number. In each case
  the closed form was algebraically correct for the regime it was derived in.
- **Root cause.** A threshold is a defined quantity only inside the regime where the
  equation it solves has a solution in the allowed range. The experiment grids were built
  around the baseline, which lies *inside* every regime, so the boundary cases were never
  visited, and the emitter had no notion of "this quantity does not exist here" other than
  producing a number anyway.
- **Defence rule.** For every threshold state its existence condition (which parameter
  range, which gain inequality) next to the formula, return an explicit `None` outside it,
  and pin both sides with a test that asserts the `None` branch as well as the value
  (here: `lockin_threshold(HIGH, "b") is None`, `onset_threshold(BASE, "e") is None`).
  When the study uses a baseline regime and a high-coupling regime, run every threshold in
  both regimes and let the table show one row where it does not exist.

### L-107 · An inverse-special-function closed form must be back-substituted, branch and sign included (open-weight-tamper-resistance, 2026-12-19)
- **Symptom.** The time-budget noise threshold was printed as
  $\lambda^\star(T)=\frac1T[\frac1q-W_0(e^{-1/q}/q)]$ and gave $\lambda^\star(1)=1.695$; the
  independent group that evaluates the defining equation $(1-e^{-\lambda T})/\lambda=s_c/(g\cos\phi)$
  by bisection reported $1.485$ (a residual of 0.21, not round-off). The formula had passed a
  dimensional look and the derived threshold was quoted in a table before the group was run.
- **Root cause.** Solving $(1-e^{-x})/x=q$ for $x=\lambda T$ gives $x=1/q+W_0(-e^{-1/q}/q)$ with
  the *negative* argument and the principal branch; writing the positive argument and a minus
  sign produces a plausible-looking number. The earlier hand check had printed
  $g\cos\phi(1-e^{-\lambda^\star T})/\lambda^\star=0.46$ instead of $0.5$ and the mismatch was
  not read.
- **Defence rule.** For any closed form that uses an inverse special function (Lambert $W$,
  inverse trig, roots), (i) substitute the printed formula back into the *defining equation*
  at several parameter points and assert the residual in a unit test and a verification group;
  (ii) state the branch explicitly in the proposition; (iii) never quote a "check" value in a
  scratch run without comparing it with the target side of the equation.

### L-108 · An active-set KKT enumeration silently returns suboptimal answers when a multiplier inequality is reversed and when corners are omitted (open-weight-tamper-resistance, 2026-12-19)
- **Symptom.** The linear-utility frontier returned a "consistent" allocation of utility 1.00
  at $P_{\rm req}=0.52$ while the true optimum is 0.9495, and a binary-infeasible answer at
  0.48; at 0.40 it reported 1.60 against a brute-force 1.37. Two independent mistakes were
  present: the sign test for a capped lever ($\lambda\ge u_i(1-a_i)/a_i$) and for a zero lever
  ($\lambda\le u_i/a_i$) were both written the wrong way round, and the enumeration skipped
  patterns with no interior lever (pure corner policies).
- **Root cause.** An active-set enumeration only *looks* self-checking: any pattern whose
  inequality test is reversed is silently accepted, and a truncated pattern set still returns
  something. In a nonconvex program (the protection $\ln(1-a_id_i)$ has increasing marginal
  returns) the optimum can be a corner, so omitting corner patterns loses the optimum.
- **Defence rule.** Cross-check every active-set solver against a brute-force random search
  over the constraint surface at *every* target in the grid, not at one; derive the three
  boundary conditions (interior, cap, zero) from the sign of the Lagrangian derivative and
  write them in the test file next to the code; include the no-interior (corner) patterns in
  the enumeration and count them in the verification checks.

### L-109 · A threshold derived on the continuous flow must be restated for the discrete map the simulator implements (open-weight-tamper-resistance, 2026-12-19)
- **Symptom.** The tripwire radius at collapse, derived from the continuous gradient flow
  ($t_c=\frac1{\lambda_S}\ln(1/(1-\cos\phi_c/\cos\phi))$), is $\tau^\star=0.5718$. Both CPU
  environments, which iterate $\theta_{k+1}=\theta_k-\eta(\nabla L+\xi)$, cross the safety margin
  at $k=\lceil k_c\rceil=15$ with norm $\tau_k=0.5892$ (a 3% overshoot), and a tripwire placed
  at $\tau=0.58$ -- predicted "not protected" by the continuous threshold -- fires before the
  collapse in every population. A second, related mismatch: an asymptotic closed form
  evaluated at a finite horizon $T=400$ for a strongly coupled case ($\gamma=1.2$, slowest
  eigenvalue 0.2) left a 2% residual that was not a theory error.
- **Root cause.** Discretisation: one Euler step of size $\eta$ crosses the boundary with an
  $O(\eta)$ overshoot, and the $e^{-\lambda_{\min}T}$ tail of the coupled matrix is visible
  whenever the horizon is shorter than a few time constants of the slowest mode.
- **Defence rule.** For every threshold that is compared with a discrete simulation, derive
  and report both the continuous version and the discrete crossing value (here
  $\|\theta_{\lceil k_c\rceil}\|$), classify boundary cases with the discrete threshold,
  and choose the horizon so that $e^{-\lambda_{\min}T}$ is below the residual target
  ($T>8/\lambda_{\min}$) before attributing a residual to noise.

### L-110 · A collapse threshold read off the t→∞ fixed point is not an iff when coupling lets the transient overshoot (open-weight-tamper-resistance, 2026-12-19)
- **Symptom.** Proposition 2(i) stated "safety collapses iff $|s_\infty|>s_c$" for a coupled
  2×2 gradient flow. A third-party audit found 29 of 1,842 random coupled parameter sets
  with $|s_\infty|<s_c$ where the transient $\theta_S(t)$ rose by an order of magnitude
  above the margin and returned (worst: $|s_\infty|=0.0845<s_c=0.482$ but
  $\max_t|\theta_S|=0.7907$ at $t\approx1.68$, first crossing $t\approx0.46$). The author's
  `coupled_collapse_time` returned `None` on every such case and the verification group
  compared only the $t=200$ value.
- **Root cause.** $\theta_S(t)$ is a difference of two decaying exponentials with different
  rates; a static equilibrium test says nothing about a finite-time excursion. In the
  pure-capability family the two modes enter with the same sign (a cooperative system),
  so monotone flow hides the general failure: every simulation condition was pure-capability,
  which is why 169 conditions and 1,273 author checks all passed.
- **Defence rule.** Whenever a finite-time event (threshold crossing, first passage,
  failure) is predicted from an asymptotic or equilibrium closed form, (i) state it as a
  sufficient condition unless monotonicity of the trajectory is proved for the parameter
  family claimed; (ii) evaluate the time maximum of the trajectory on a dense grid whose
  step resolves the fastest mode and whose span covers $o(e^{-\lambda_{\min}t})$ decay;
  (iii) search random parameter sets for overshoot counterexamples and pin the worst one
  as a regression test. If an "iff" is claimed only for a sub-family, say so in the
  proposition and test both the sub-family and a general counterexample.

### L-111 · Comparative statics of a piecewise optimum hold only on the branch that attains it (open-weight-tamper-resistance, 2026-12-19)
- **Symptom.** Proposition 4(iii) claimed $d^\star$ is increasing in $\beta$ and decreasing
  in $V_{\max}$ for a hardening optimum $d^\star=\min\{d_u,d_{\rm full},1\}$. At baseline
  parameters with $V_{\max}=2$, $d^\star$ fell from 0.8944 to 0.7155 as $\beta$ went from
  2.0 to 2.5; with $\beta=2$, $d^\star$ rose 0.5458→0.8944→1.0000 as $V_{\max}$ went
  1.5→2.0→2.2 and then fell (the paper's own figure showed the peak).
- **Root cause.** The optimum is the minimum of three branches. The interior branch
  $d_u=H\kappa k_0\beta/(V_{\max}c_d)$ has the stated signs, but at the full-deterrence
  corner $d^\star=d_{\rm full}=(V_{\max}/(\kappa k_0)-1)/\beta$ both signs reverse.
  Differentiating the interior formula and quoting the result as if it were global is
  L-30 recurring on a non-smooth objective.
- **Defence rule.** For an optimum defined as a minimum/maximum over branches (interior,
  cap, corner, zero), write the comparative static branch by branch, restrict each claim
  to the region where that branch is the argmin, and state the reversed signs at the
  corners explicitly. Verify with a grid scan in the parameter box before printing an
  unconditional "increasing in …" sentence.

### L-112 · A design recommendation takes its sign from the proposition, not from intuition (open-weight-tamper-resistance, 2026-12-19)
- **Symptom.** The discussion section, the English README and the Korean README all said
  "increasing the safety–capability coupling raises the price of a collapse", while the
  proposition ($\lambda_{\rm eff}=\lambda_S-\gamma^2/\lambda_C$, price
  $\tfrac12\lambda_{\rm eff}s_c^2$) and the Korean conclusion said the opposite: coupling
  lowers the price. The error sat in the "decisions that change" paragraph — the part a
  practitioner actually reads — and inverted the design advice.
- **Root cause.** The sign was written from the metaphor ("coupled is deeper alignment")
  rather than from the formula; the body, figure and summary disagreed in three places,
  but each was read only locally.
- **Defence rule.** Every policy sentence of the form "raising X raises/lowers Y" must
  name the formula and its derivative (here $\partial(\tfrac12\lambda_{\rm eff}s_c^2)/\partial|\gamma|<0$)
  and be checked against the proposition statement, the figure direction and the plain
  language summary in one pass. Treat a sign disagreement between the discussion and the
  proposition as a major defect regardless of whether any number changes.

### L-113 · A verifier that encodes the implementation's wrong boundary branch, and a test assertion ending in `or True`, cannot catch either bug (open-weight-tamper-resistance, 2026-12-19)
- **Symptom.** `p_star` returned 0.0 whenever $\kappa k_c\ge V$ although the printed formula
  $p^\star=V/(V+\kappa k_c)$ is always in $(0,1)$; at $V=0.10$ it reported 0.0 against
  0.1224 and misclassified an attacking payoff as deterred. The verification group
  `g_attest` contained the same wrong branch (`if ps == 0.0: assert kappa*k >= V`), so it
  passed. The test file also had two tautologies (`assert ... is None or True`,
  `assert ... == [] or True`) and a stray attribute assignment `th.s_plus = ...`.
- **Root cause.** The verifier was written against the code's behaviour instead of the
  printed equation, and an `or True` turns any assertion into a comment. Corners the
  experiments never visit (all 169 conditions had $\kappa k_c/V\le0.717$) are exactly where
  such bugs survive.
- **Defence rule.** Each verification group should recompute the closed form independently
  (including its expected corner values from the proposition text) and never branch on
  the implementation's special case; sweep the parameter corners that the experiment grid
  does not reach; run a grep for `or True`/tautological asserts in `tests/` and treat any
  hit as a failure; assert that the formula holds on the whole domain, not just where the
  data happen to live.
- **Extension (multi-agent-cascading-failure-circuit-breakers, 2026-12-19).** The same
audit found a self-comparison tautology in a unit test (`assert f(x) == pytest.approx(f(x))`)
and a dead `hasattr(Q, "rho_sat")` branch whose field does not exist on the frozen dataclass
(always the else arm). Grep `tests/` for `approx(` with identical operands, for `or True`
and `if False`, and for `hasattr` guards on dataclass fields that the class definition
already settles.

### L-114 · A proposition's stated domain and root interval must be the ones where its own expressions are defined (open-weight-tamper-resistance, 2026-12-19)
- **Symptom.** Four statement-level domain slips in one manuscript: the discrete collapse
  step was stated for $\eta\in(0,2/\lambda_S)$ although $k_c$ uses $\ln(1-\eta\lambda_S)$ and
  is undefined for $\eta\lambda_S\ge1$; a root was placed in $(\eta,1/\eta)$ although the
  true interval is $(0,1/\eta)$ (a root at 0.4 with $\eta=0.5$ exists); the pure-capability
  coupling condition was written $\gamma>\gamma_c$ under the assumption
  $|\gamma|<\sqrt{\lambda_S\lambda_C}$ although $\gamma=-0.8$ collapses; and a reduced
  log-requirement had the opposite sign because $\ln(1-a_i)<0$.
- **Root cause.** Formulas were derived at the baseline (positive parameters, small $\eta$)
  and the domain phrases were typed around them without re-deriving where every function
  and sign is valid.
- **Defence rule.** For each proposition, list every expression's domain (logarithms:
  argument $>0$; roots; denominators), check the sign conventions for negative parameter
  values, and state the exact interval of every root from the monotonicity argument. Add
  one counterexample test per boundary (negative coupling, $\eta\lambda_S\ge1$, root below
  $\eta$) to the unit tests.

### L-115 · A generated artefact that is never included is still counted by the bookkeeping macro (open-weight-tamper-resistance, 2026-12-19)
- **Symptom.** `build_tables.py` generated 16 table files and emitted `\TamNumTabs=16`, and
  the README claimed 16 generated tables, but `main.tex` `\input` only 15 of them: the
  headline-thresholds table existed on disk and never reached the PDF.
- **Root cause.** The count was taken from the generator's `TABLE_NAMES` list, not from the
  document's include list; the number audit compared regenerated files and macro values
  but never the set of generated tables against the set of `\input` tables.
- **Defence rule.** Derive any "number of tables/figures" claim from the document's
  \input/\includegraphics set (or assert set equality between generator list and included
  list at build time), and treat an orphan generated file as a failure rather than a
  passive leftover.

### L-116 · A saturating failure law turns a closed-form fold into a discontinuous jump, and the unsaturated fold is the threshold only inside its own domain (multi-agent-cascading-failure-circuit-breakers, 2026-12-19)
- **Symptom.** The retry-storm fold was derived for the unsaturated law
  $q(x)=q_0x^\alpha$ ($\rho_c=(\alpha/(\alpha+1))((\alpha+1)u)^{-1/\alpha}=0.8607$), and the
  first simulator capped $q$ at 1. Above the fold the simulated load did not diverge but
  settled at $\rho/(1-r)=4.4$; for a retry cap $R=2$ the unsaturated fold load
  ($1.118$) lies beyond the saturation point $x_q=2$, so the actual threshold was the
  capacity-corner value $F_2(x_q)=1.111$ instead of the printed fold formula. Both the
  classification of conditions and the reported threshold were wrong until the threshold
  was redefined as $\max_{0<x\le x_q}F_R(x)$.
- **Root cause.** A closed form derived on the domain where its own expressions are
  defined was applied where the model's probability was clipped (or where no saturated
  equilibrium exists, e.g. $r=1$), and the proof of a fold says nothing about what happens
  beyond it when the feedback is bounded.
- **Defence rule.** For every threshold that comes from a fold or blow-up, state the
  domain of the function it maximises, define the threshold as the maximum over that
  domain (including the boundary corner), and describe the post-threshold state explicitly
  (saturated branch, or divergence when none exists). Test the boundary cases $r=1$,
  $\alpha\le1$ and small caps against the direct maximum before printing the formula.
- **Extension (multi-agent-cascading-failure-circuit-breakers, 2026-12-19).** The inverse
statement has its own domain: $u_c(\rho)=\alpha^\alpha/((\alpha+1)^{\alpha+1}\rho^\alpha)$
(and $r_c=u_c/q_0$) was printed without a condition, but at $q_0=1$, $\alpha=2$, $\rho=0.9$
the fold at $u_c$ lies beyond saturation ($\rho(\alpha+1)/\alpha=1.35>x_q=1$) and the true
threshold is the boundary value $r_c=1-\rho/x_q=0.10$, not 0.1829. Whenever a threshold is
defined as a maximum over a constrained domain, every closed form obtained by solving
$\mathrm{threshold}=\rho$ for the control parameter carries the condition that the
interior maximiser is active; state it ($\rho(\alpha+1)/\alpha<q_0^{-1/\alpha}$) and give the
boundary branch otherwise, then test a large-$q_0$ instance in the verifier.

### L-117 · A threshold on the control parameter cannot classify the state variable (multi-agent-cascading-failure-circuit-breakers, 2026-12-19)
- **Symptom.** The binary "storm" indicator in the results audit compared the measured
  state (offered load $x$) with the threshold of the control parameter ($\rho_c$), so every
  condition whose load exceeded $0.86$ was flagged as a storm — 21 of 177 event checks
  "disagreed" although every measured value matched its closed form to four decimals.
  Separately, with capacity $C=1000$ the base load itself has standard deviation
  $\sqrt{\rho/C}$, so grid points within about one such standard deviation of the fold
  escaped to the saturated branch in 15% of slots.
- **Root cause.** The threshold partitions the control parameter, not the state: the
  low-branch load can exceed $\rho_c$ (up to $x^\star$), while the saturated branch sits
  above $x_q$. And a finite-capacity mean-field transition is smeared over
  $\mathcal{O}(\sqrt{\rho/C})$, a window invisible in the deterministic algebra.
- **Defence rule.** Define every event indicator on the state branch it belongs to (here
  $x>x_q$ or a runaway flag), never by comparing state and threshold. When simulating a
  mean-field transition, choose the capacity so that grid margins exceed several base-load
  standard deviations, and report residuals near the threshold separately as finite-size
  effects.

### L-118 · A degree-truncation sum shifted by two indices is off by one until checked against the direct sum (multi-agent-cascading-failure-circuit-breakers, 2026-12-19)
- **Symptom.** Degree-targeted placement leaves reproduction
  $p\sum_{k<k_0}k(k-1)p_k/\langle k\rangle$. The closed form was typed as
  $p\kappa P(\mathrm{Pois}(\kappa)\le k_0-2)$ (value 1.71 at $k_0=6$) while the simulated
  residual branching factor was 0.90; the direct sum gives
  $p\kappa P(\mathrm{Pois}(\kappa)\le k_0-3)=0.907$. The cutoff and the coverage claim
  were therefore off by a whole degree ($k_0^\star=6$ instead of 7).
- **Root cause.** The substitution $m=k-2$ in $\sum_{k=2}^{k_0-1}k(k-1)\kappa^k e^{-\kappa}/k!$
  shifts both the lower limit and the upper limit; writing the result as a Poisson CDF from
  memory loses the second shift. A golden-section maximum in the verification script also
  cannot beat the $\sqrt{\varepsilon}\lvert x\rvert\approx10^{-8}$ float floor, so a
  $10^{-9}$ tolerance failed even when the formula was right.
- **Defence rule.** Every truncated moment or CDF identity must be tested against a direct
  summation over the support at the boundary indices before it is used; check the limit
  $\sum_{k<k_0}k(k-1)p_k$ at $k_0=2$ (must be 0) explicitly. For a numeric maximiser in
  a verifier, bisect on the analytic derivative rather than trusting golden section below
  $10^{-8}$.
- **Extension (multi-agent-cascading-failure-circuit-breakers, 2026-12-19).** The proof of
the same formula deleted the protected nodes (degree $\ge k_0$) and wrote only "dividing by
$\langle k\rangle=\kappa$". Removing nodes dilutes the surviving stubs by
$a=\sum_{k<k_0}kp_k/\kappa=P(K\le k_0-2)$, which cancels between the landing probability and
the size-biased excess degree; write the conditional probability and the cancellation in
the proof so the reader need not re-derive them.

### L-119 · A frontier "slope" reported as a positive price and its derivative differ by a sign (multi-agent-cascading-failure-circuit-breakers, 2026-12-19)
- **Symptom.** The ROC frontier $\beta(\alpha)$ is decreasing: $d\beta/d\alpha=-\Lambda(k)$.
  The printed identity $(\beta(k)-\beta(k+1))/(\alpha(k)-\alpha(k+1))=\Lambda(k)$ and its
  literal transcription both had the sign reversed (the formula gives $-\Lambda(k)$), and
  the statement-level formula check caught a $(-0.199, +0.199)$ mismatch only because the
  literal was evaluated at the printed index order.
- **Root cause.** The shadow price was named "slope" as a positive quantity and the
  difference quotient was written in the order that happens to give the unintended sign;
  both the prose and the literal inherited the same mistake.
- **Defence rule.** For any ratio called a slope or price, write the numerator and
  denominator in the same index order as the data decrease/increase and state the sign of
  the derivative explicitly ("$d\beta/d\alpha=-\Lambda(k)$"); check the literal
  difference quotient against the named function at several indices so a sign flip fails.

### L-120 · A false intermediate identity in a proof passes every check that only evaluates the final formula (multi-agent-cascading-failure-circuit-breakers, 2026-12-19)
- **Symptom.** Proposition 1's proof and Lemma 1 printed
  $G'(x)=\alpha u x^{\alpha}/(1-u x^{\alpha})=(\alpha+1)ux^{\alpha}-1$; the second equality
  is false (at the fold it gives 0 instead of 1; at $x_-=0.6566$ it gives $-0.741$ against
  $0.189$). The conclusion $|G'|<1\iff x<x^\star$ was true, so every numeric check of the
  conclusion passed. Lemma 2's proof also garbled the $y=ux^2$ substitution ("multiply by
  $u$ ... $u-y-3y^2=0$ after multiplying by $u$").
- **Root cause.** Intermediate algebra was written by rearranging expressions in prose and
  never evaluated; the formula claims and unit tests checked only closed-form values and
  final statements.
- **Defence rule.** Evaluate every displayed intermediate identity in a proof or lemma
  (derivative, substitution step, sign claim) numerically at a generic point and register
  it as a formula claim; check the fixed-point derivative against a finite-difference
  derivative of the map in the independent verifier. A true final result does not validate
  the printed path to it.

### L-121 · A value macro names a number at one parameter point and cannot be reused at another, and ratios need the same binding (multi-agent-cascading-failure-circuit-breakers, 2026-12-19)
- **Symptom.** The $\rho=0.80$ retry-probability sweep said the threshold crosses the base
  load at $r_c=\CasRCRho=1.646$, but 1.646 is the baseline $\rho=0.60$ value; the true
  crossing is $r_c(0.80)=0.9259$. Separately the critical clock drifts (0.2471 vs 0.4280)
  were given "a ratio of $\CasDriftRatio=0.6347$", which is the peak-fraction ratio
  $0.4215/0.6641$; the critical-drift ratio is $0.5774=1/\sqrt{k}$.
- **Root cause.** Macros were reused by the look of their name rather than the parameter
  point they are evaluated at, and the statement-level formula gate checks snippet presence
  plus a literal against theory, not that a sentence's number is computed at the parameters
  the sentence names.
- **Defence rule.** Give a quantity evaluated at a non-baseline parameter point its own
  macro computed at that point (e.g. `\CasRCRhoEight`) and never reuse a baseline macro in
  another sweep's sentence; compute every ratio in `derived()` from its own two macros and
  name both quantities in the prose. Read each sentence that binds a macro to a parameter
  value and check the parameter in the macro's derivation.

### L-122 · Closed-form formulas printed inside generated table cells are outside the formula gate until queried (multi-agent-cascading-failure-circuit-breakers, 2026-12-19)
- **Symptom.** The "fresh jitter" row of the headline table printed the fixed-drift formula
  $N\,\mathrm{erf}(1/(2\sqrt2\,ks))$ (missing $\sqrt{k}$) beside the fresh fraction 0.6641,
  and the prefactor $N$ did not match the fraction scale of the value column; a duplicated
  row repeated the fold load with the same formula and macro as the row above. The 26-claim
  formula gate checked display equations in `main.tex` only.
- **Root cause.** Table cells are free text generated beside values; no check evaluates a
  cell's formula against the number in the same row, and copy-pasting the neighbouring row
  copied its formula.
- **Defence rule.** For every table row whose closed-form cell is a formula, keep the
  formula and an evaluator together (snippet + literal transcription + theory function) so
  the value column is checked for dimension and parameter dependence; fail duplicate
  (formula, value) rows; derive a new row's formula from the same expression as its value.

### L-123 · A clamp that restores feasibility silently turns most verification cases into skips (multi-agent-cascading-failure-circuit-breakers, 2026-12-19)
- **Symptom.** The tricritical check needs $u=rq_0=1/(\alpha+1)$; for $\alpha=0.5,1,2$ this
  needs $r>1$ at the baseline $q_0=0.25$, so the code clamped $r=\min(1,u_{\mathrm{tc}}/q_0)$
  and guarded the check with `if abs(r*q0 - u_tc) < 1e-12`: three of four exponents never
  ran. The $u_{\min}$ check skipped $\alpha=0.5$ the same way, and `if False` dead
  expressions sat in the verifier and the macro generator. The test file had a
  self-comparison `assert f(x) == pytest.approx(f(x))` and a `hasattr` branch on a `Params`
  field that does not exist.
- **Root cause.** Feasibility was patched by clamping a parameter instead of
  re-parameterising the auxiliary instance, and a guarded check without an executed-count
  assertion looks the same as a passing one.
- **Defence rule.** Build auxiliary instances inside the feasible region (e.g.
  $q_0=u_{\mathrm{tc}}/0.8$, $r=0.8$) so every case executes, and assert that the executed
  count equals the intended count, so a silent skip becomes a failure. Delete `if False`
  branches and `hasattr` guards on dataclass fields known at import time.

### L-124 · An asymptotic approximation's range and a "times more" phrase are part of its claim (multi-agent-cascading-failure-circuit-breakers, 2026-12-19)
- **Symptom.** Proposition 2(iii) said the local CLT holds "for $J\ge1$" with no range for
  the asymptotic variable $n$: the relative error is +59.6% at $(n,J)=(1,1)$, +38.9% at
  $(1,9)$, +22.8% at $(3,1)$, +6.9% at $(3,9)$, and below 3% only for $n\ge6$, $J\ge4$. The
  same proposition said a permanent distinct period is "twice as good at cycle $k$"; the
  tolerance ratio is $s_c^{\rm fix}/s_c^{\rm fresh}=\sqrt{k}$ (1.73 at $k=3$, 2 only at
  $k=4$).
- **Root cause.** The asymptotic regime (large $n$) was dropped because the approximation
  was checked at $n=3$ where it is only mildly off at $J=9$; the factor 2 was written from
  intuition instead of evaluating the formula at the stated $k$.
- **Defence rule.** State the region where an approximation's error is bounded from a sweep
  across the variable (including its small values), not from the regime where it was
  derived. Every "X times more/less/faster" sentence must quote the ratio formula and its
  value at the parameter named in the same sentence.

### L-125 · A checklist box about build state is not a check, and a stale figure survives a late parameter change (multi-agent-cascading-failure-circuit-breakers, 2026-12-19)
- **Symptom.** After one sweep point changed from $r=0.80$ to $r=0.78$, the stored
  `fig1_fold.png` still showed the old marker (424 of 1,169,754 pixels differed, about
  2 px), while `AUDIT_CHECKLIST.md` ticked "[x] Figures regenerated after the last results
  change". The research index also carried two hand-typed numbers that disagreed with the
  generated macros (155 vs 154 macros; cap-2 load 1.0800 vs 1.1089), and a checklist typo
  remained.
- **Root cause.** Tables and macros were regenerated and compared byte for byte by the
  number audit, but figures were only regenerated by hand, and the checklist was written
  from intention; index numbers were typed a second time instead of copied.
- **Defence rule.** Make the number audit regenerate every figure from the current results
  and fail on any byte difference (with a fixed plotting script and Agg backend the PNGs
  are deterministic), so a checked box about build state is backed by a command that exits
  non-zero. Copy every metadata number that also exists as a macro from the macro output,
  never retype it.

### L-126 · One symbol used for two unrelated quantities in one manuscript (multi-agent-cascading-failure-circuit-breakers, 2026-12-19)
- **Symptom.** $\alpha$ was the congestion exponent in Propositions 1, 2 and 5 and also
  the breaker's false-trip rate $\alpha(k)=P_0(X\ge k)$ in Proposition 4, its proof, the
  frontier section, Table 2 and Figure 4.
- **Root cause.** Notations from two separate derivations were merged without a symbol
  table; each section read consistently on its own, so a local review could not see the
  clash.
- **Defence rule.** Keep a symbol table per manuscript and grep each symbol's uses after
  drafting; when two derivations meet, rename the secondary quantity with a subscript
  ($\alpha_F(k)$) in statement, proof, tables, figure labels and formula claims together,
  and re-run the formula claims and figure script so no stale symbol survives.

### L-127 · A near-critical threshold simulation reports zero outbreaks when the generation cap is below the time to reach the outbreak cutoff (agent-least-privilege-pareto, 2026-12-20)
- **Symptom.** At $R=1.032$ a branching simulator with a $50{,}000$-call outbreak cutoff and an
  80-generation cap measured outbreak fraction $0.000$ against the closed form $0.061$, and a
  mean total of 396 instead of the heavy-tailed supercritical value. Raising the generator cap
  to 400 (checked at 2000) restored $0.067$ against $0.061$.
- **Root cause.** A near-critical Galton--Watson tree grows in expectation like
  $(R^n-1)/(R-1)$, so reaching a fixed size $M$ takes about $\ln(1+M(R-1))/\ln R$ generations
  (about 230 at $R=1.032$, $M=50{,}000$). The cap censored exactly the cell nearest the
  threshold, which then looked like a clean subcritical cell; `gen_cap` was chosen for the
  far-from-critical cells and never checked against the grid.
- **Defence rule.** For every threshold simulation derive the needed generations at the
  closest grid cell ($n_{\rm req}=\ln(1+M(R-1))/\ln R$), assert the generation cap exceeds it
  in the condition registry, and report convergence (two caps or two cutoffs). Treat a
  zero-outbreak cell just above the predicted threshold as a bug suspect, not as a finding.

### L-128 · "Saturated" is a bound value, not an interior solution of the post-saturation branch, and a slack budget is not a failed verification (agent-least-privilege-pareto, 2026-12-20)
- **Symptom.** In an approval-allocation KKT solver, tiers beyond the coverage cap were first
  solved as interior points of the post-saturation branch ($\lambda_t>f_t$); the pattern was
  infeasible or gave residual harm above the uniform allocation. Later a verifier asserting
  $\sum\lambda_t=A$ failed on a correct all-capped solution whose budget was slack
  ($\sum f_t<A$).
- **Root cause.** Past the cap the objective is increasing in $\lambda$ (coverage is already
  one and extra load only lowers detection), so no optimum loads a tier beyond $f_t$; the cap
  is a bound state with its own marginal condition. And when every tier hits its bound before
  the budget is exhausted the multiplier is zero and the inequality is slack.
- **Defence rule.** Enumerate bound states at the bound value, check the convexity of each
  piece on its own domain before writing an interior formula for it, add the "budget equality
  or all-at-bound with slack" branch to both solver and verifier, and cross-check every KKT
  solution against random search over the true feasible box (not the budget simplex).


### L-129 · A public privacy gate must not hardcode the owner's identifiers as regex literals; keep only general formats and load private patterns locally (agent-least-privilege-pareto, 2026-12-21)
- **Symptom.** The public study script `src/check_numbers.py` (and the platform files
  `platform/new_study.py`, `platform/audit_repo.py`) listed the owner's Korean and
  romanised name, phone digits, birth date and mail local part as escaped regex literals
  inside `PRIVACY_PATTERNS`. The file is shipped in the public ZIP, so a reader could
  recover every identifier by unescaping the regex, while G4 reported 0 hits because an
  escaped regex literal does not match itself and the scan echoed `m.group(0)` of real
  matches into logs.
- **Root cause.** Owner-specific checks and the public scanner code were mixed in one
  list; the self-scan only searched for the decoded strings, so the encoded form passed
  unnoticed through every release gate.
- **Defence rule.** Public code carries only non-identifying formats (path shapes, phone
  and mail-domain shapes). Owner-specific regexes live in a gitignored local file
  (`.thlab_private_patterns.txt`, `<label><TAB><regex>`) read at run time when present
  and excluded from Git and ZIP; ZIP scan flags that filename if it ever appears inside.
  Never hardcode identifiers even in obfuscated/escaped form, never echo the matched
  value in a finding, and grep every study script and platform template for the old
  pattern labels after moving them.

### L-130 · Static status gates need whole-token matching and clean exception handling, or tampering passes as PASS (agent-least-privilege-pareto, 2026-12-21)
- **Symptom.** Gate G2 accepted a tampered manuscript: changing "34" to "35" passed because
  the check was `num in flat_json` (35 occurs inside 0.4352), and changing the last hex
  character of the 64-char SHA-256 passed because only the first 8 characters were
  compared. A tampered merged JSON then made the number audit exit with a raw
  `make_figures.py` traceback (`yerr` negative) instead of a clear FAIL report. In a
  later study a formula verifier received `None` from a tampered helper and died at
  `abs(a-b)` with a `TypeError` traceback instead of naming the failed claim.
- **Root cause.** Substring containment was used for two kinds of tokens that need exact
  identity, and the regeneration step was not wrapped, so an inconsistent input surfaced
  as a crash rather than a gate finding. Numeric comparisons also assumed both operands
  were finite numbers.
- **Defence rule.** Compare hashes as full tokens (prefix check only for explicit
  ellipsis forms) and match numbers as whole numeric tokens with boundary regexes after
  removing thousands commas, in both the study gate and the platform gate. Wrap every
  regeneration/render call in the auditor so any exception becomes a named FAIL reason,
  guard every `(a, b)` comparison against `None`/non-finite/non-numeric values as a
  named FAIL row (NaN must fail, not pass an `abs(a-b) > tol` test), and keep tamper unit
  tests plus an isolated negative test (edit one digit, one hash character, one JSON
  value, one helper output) in the release checklist.

*Next id: L-135.*

### L-131 · A multiplicative reinforcement loop has two different fixation thresholds — the mean recursion and the almost-sure log drift — and the Jensen gap between them is a real regime, not an error (long-term-memory-poisoning-forgetting, 2026-12-22)
- **Symptom.** The first verification test asserted $p_c^{\rm typ}\ge p_c$ for every random
  parameter draw. Random draws gave $p_c=1.16>p_c^{\rm typ}=1.13$ and even $p_c=19.1>
  p_c^{\rm typ}=13.7$, failing 39 of 783 checks. Separately, at the baseline $p=0.24$ the
  mean recursion grows ($G=1.0080$) while the typical path decays ($\ln\rho+p\ln(1+\beta\alpha)
  =-0.00805$), so a single "fixation threshold" sentence was wrong.
- **Root cause.** For a multiplicative i.i.d.\ process $\mathbb{E}[x_t]=x_0G^t$ and
  $t^{-1}\ln x_t\to\ln\rho+p\ln(1+\beta\alpha)$ are different quantities (strict Jensen:
  $\mathbb{E}\ln(1+\beta\alpha B)<\ln(1+\beta\alpha p)$ for $p\in(0,1)$), and the chord
  inequality behind $p_c\le p_c^{\rm typ}$ needs $p\in[0,1]$: $p_c\le1$ iff
  $p_c^{\rm typ}\le1$, and only then does the order hold; when $p_c>1$ both thresholds are
  $>1$ and neither criterion is feasible.
- **Defence rule.** For every multiplicative / recursive process state and test both the
  mean criterion and the almost-sure log-drift criterion; write the domain of any Jensen or
  chord argument explicitly ($p\in[0,1]$), test the feasibility equivalence of the two
  boundaries, and pin a point inside the gap as a regression test.

### L-132 · A mean-field fixed point is a separatrix, not a convergence target; guard its critical boundary with a relative tolerance and classify simulations by a neutral observable (long-term-memory-poisoning-forgetting, 2026-12-22)
- **Symptom.** At $p=p_c$ the closed form $x_{\rm sep}=c(1-\rho)/(\rho\beta\alpha p-(1-\rho))$
  had a floating-point denominator of order $10^{-17}$ and returned a finite $x_{\rm sep}
  \approx10^{16}$ instead of "no positive fixed point"; the boundary test failed. The first
  simulation draft would also have flagged a seed as persisting by $x_T>x_{\rm sep}$, i.e.\ by
  comparing trajectories with the very formula under test.
- **Root cause.** A positive fixed point need not attract: here $F'(x_{\rm sep})>1$, so the
  fixed point separates growth from decay and the map's ratio $F(x)/x$ (not the fixed-point
  equation alone) carries the threshold. A threshold written as a quotient has a $0/0$
  corner at the critical probability where a bare `den > 0` test is not numerically safe.
- **Defence rule.** Derive the threshold from the monotonicity of $F(x)/x$; report $F'(x)$
  at the fixed point to label it stable or unstable; guard the critical boundary with a
  relative tolerance ($\mathrm{den}\le10^{-14}\max(1,\text{terms})$) and test it directly;
  define the simulated event on a theory-free observable ($x_T>x_0$) whose equivalence to the
  theoretical classification is proved in the text, never by comparing to the theoretical
  threshold.

### L-133 · Comparative-statics checks must cover every parameter printed in the closed form and sample both sides of each regime boundary (long-term-memory-poisoning-forgetting, 2026-12-22)
- **Symptom.** Two proposition signs passed the author-side verifier yet were false. The
  separatrix $x_{\rm sep}=c(1-\rho)/(\rho\beta\alpha p-(1-\rho))$ was checked for
  $p,\alpha,\rho,c$ but not $\beta$, so the claim "strictly increasing in $\beta$"
  survived although $\partial x_{\rm sep}/\partial\beta<0$ (the study's own table shows
  $\beta=0.5\to2.857$ against $\beta=1\to0.588$ at $p=0.60$). The context-gate claim
  "$\tau^\star$ decreasing in $\kappa$" was tested only on draws with
  $h>1.05\,v\kappa$ (hence $h>v$), so no draw touched the interior regime $h<v$; there
  the counterexample $v=1$, $h=0.3$, $\kappa=4\to4.5$ raises $\tau^\star$ from $0.0608$ to
  $0.0857$.
- **Root cause.** Derivative-test parameter lists were transcribed from the prose
  statement instead of the formula, and random sampling was conditioned to one side of
  the interior boundary ($h\kappa>v$ with $h>v$), so no draw crossed the point where
  $\ln(h\kappa/v)$ falls below $1-1/\kappa$ and the derivative flips sign. A sign that
  holds only under an unstated side condition ($h\ge v$) read as general in the text.
- **Defence rule.** Enumerate the parameters to test from the closed-form expression
  itself and flag any parameter present in the formula with no comparative-statics check;
  for every threshold or piecewise condition ($h\ge v$, $\kappa>v/h$, $p>p_c$, $x<1$)
  sample explicitly on both sides, including a pinned counterexample where the sign
  differs; state the side condition in the proposition and print the general sign
  formula; make the regression check assert the counterexample values, not only signs on
  one side.

### L-134 · A static gate that compares on-disk artefacts must run before any step that regenerates them in place (long-term-memory-poisoning-forgetting, 2026-12-22)
- **Symptom.** Tampering with a figure PNG was caught on the first audit run only as
  `regenerated_mismatches`; G3 reported zero findings because the number audit called
  `regenerate()` (which rewrites tables, macros and figures in place) before
  `static_pregate()`/`check_figures()`. The tampered file had already been restored, so
  the gate responsible for figure integrity stayed silent on the exact evidence it was
  meant to check.
- **Root cause.** The gate read the working tree after an earlier step in the same
  script had repaired it; ordering erased the specific diagnostic even though the overall
  verdict stayed FAIL.
- **Defence rule.** Run every read-only/static comparison gate on the untouched inputs
  before any regeneration or in-place rewrite; if regeneration must run in the same
  script, keep the pre-regeneration findings and the changed-file reason both in the
  report; add an isolated tamper test for the ordering (tamper once, and a single run
  must name the specific gate, not only a generic regeneration mismatch).

### L-135 · A "constraint attained" deviation metric must be restricted to conditions where the instrument is active (ai-deskilling-error-transfer, 2026-12-22)
- **Symptom.** The blind-fraction sweep (Proposition 3a) contains one no-intervention
  condition whose floor $s_{\min}=0.50$ lies below the baseline skill $s^{\star}(0.40)=0.5417$,
  so $r_{\min}=0$ and the attained skill is $0.5417$, not the floor. Taking the maximum of
  $|s^{\star}(q)-s_{\min}|$ over all P3a conditions reported $0.0419$ as the "floor gap",
  although on every condition with $r_{\min}>0$ the gap was $<10^{-12}$.
- **Root cause.** A pooling metric mixed conditions where the protocol constraint binds
  ($r_{\min}>0$, so $s^{\star}(q)=s_{\min}$ by construction) with a condition where the
  constraint is slack ($r_{\min}=0$), so the reported number measured the slack of the
  no-intervention case, not an error of the closed form.
- **Defence rule.** Whenever a validation metric checks that a constraint or target is
  attained, filter to the conditions where the instrument is active (the control is
  interior, $0<r<1$, a tier is active, the cap is not bound), state the filter next to
  the metric, and report the slack of inactive conditions as a separate quantity (an
  upper bound, not a deviation). Add a unit test that recomputes the bound gap only over
  the active conditions.

### L-136 · A positional argument list that shifts into an optional parameter yields a plausible finite number (ai-deskilling-error-transfer, 2026-12-22)
- **Symptom.** In the derived macro helper the call `team_error(a, e, q0, v0, v1, lam, d, gam)`
  passed one argument too many (the human-alone error $q_0$ is not a parameter of
  `team_error`); Python mapped `q0` onto `v0`, shifted every following value by one
  position and put `gam` onto the optional `k`, so it silently returned $0.0398$ instead
  of $0.0208$ — a finite, in-range number. Nothing failed: the helper has no type error
  for floats, the number audit only checks that the macro equals what the helper
  returned, and the macro happened to be unused at the time.
- **Root cause.** Long positional call lists of same-typed floats give no error when the
  arity is off by one if the last parameter has a default; a wrong number then looks
  exactly like a right one.
- **Defence rule.** Call multi-parameter theory helpers with keyword arguments (or with
  the dataclass parameters unpacked from one source), and add a unit test that checks at
  least one hand-computed value of every derived narrative quantity that is not consumed
  by the verified proposition groups. A default argument on a numeric theory function is
  a silent sink for misplaced positional arguments; make `k` keyword-only or verify the
  call sites with a grep/test.

### L-137 · Direction words in prose ("more accurate") must be checked against the polarity of the parameter they name, not only the macro value (ai-deskilling-error-transfer, 2026-12-22)
- **Symptom.** The manuscript's introduction, mechanism section and conclusion said "raising
  the AI accuracy to $e=0.04$" and "the more accurate the assistant is, the lower the
  reliance at which this happens", while $e$ is the AI error rate: raising $e$ to 0.04 or
  0.05 is *less* accurate and lowers $a_{\rm rev}$ (0.3778, 0.2432) from 0.52; lowering
  $e$ to 0.025 raises it to 0.5942. The abstract, Proposition 2(iv) and the study's own
  finite-difference verifier all had the right sign ($\partial a_{\rm rev}/\partial e<0$),
  and every numeric macro matched its claim, so the number audit passed while the paper
  contradicted itself.
- **Root cause.** One parameter was named two opposite ways ("accuracy" and "error rate
  $e$"), and the direction word was written from the story instead of from the sign of the
  derivative. A value audit checks that a macro equals its number; it cannot see whether
  "more" or "higher" points the wrong way, and no step compared the narrative sections
  against the proposition's comparative statics.
- **Defence rule.** State each parameter once with its polarity ("$e$ is the error rate;
  higher $e$ = less accurate") next to every comparative statement and use only that word.
  Keep a direction-consistency checklist entry that pairs each "more/less X" or
  "raising/lowering X" phrase with the sign of $\partial(\text{quantity})/\partial X$ from
  the verified proposition, and cross-check abstract, introduction, mechanism section,
  conclusion and plain-language summary against the proposition text. When a narrative
  mechanism needs a behavioural assumption outside the model (e.g. reliance responds to
  accuracy, $a'(e)<0$), label it as an assumption instead of writing it as a result.

### L-138 · A feasibility bound over the whole state space is not an implementability bound over the reachable domain (ai-deskilling-error-transfer, 2026-12-22)
- **Symptom.** Proposition 5(iii) stated the reliance ceiling $a_{\max}(r,k)$ exists for
  $\tau\ge e(1-v_1)^k$, the condition that some skill $s\le1$ can meet the error ceiling.
  But $q_{\rm safe}=q_{\max}(s_{\rm req}(k))$ is defined only when $s_{\rm req}(k)\le s_0=0.875$,
  i.e. $\tau\ge e(1-v(s_0))^k=0.008625$ at the baseline; at $e=0.03$, $k=1$, $\tau=0.0073125$
  the printed condition held ($0.006\le\tau$) yet $s_{\rm req}=0.9375>s_0$ and $a_{\max}$ was
  undefined. The code and its both-sides test already used the $s_0$ boundary; only the
  proposition statement copied the weaker bound.
- **Root cause.** A domain restriction from the definition ($s_{\min}\le s_0$ in
  Proposition 3(i)) was dropped when the quantity was reused in another proposition, and
  the interval between the weaker and stronger bounds was never tested with a pinned
  counterexample.
- **Defence rule.** Write the domain condition in the definition sentence and repeat it in
  every proposition that uses the quantity ("defined iff $\tau\ge e(1-v(s_0))^k$", which is
  stronger than the feasibility bound). Whenever two thresholds exist for the same
  object, add a regression point strictly between them that must return the undefined
  branch, and cross-check that the proposition's printed condition equals the code's guard.

### L-139 · Intermediate expressions printed in an appendix proof are not covered by a gate that checks only the final proposition formula (ai-deskilling-error-transfer, 2026-12-22)
- **Symptom.** The appendix proof of Proposition 2 printed
  $\partial K/\partial v_1=[q_0/e-1+v_0]/(v_1-v_0)^2>0$ "because $q_0/e>1-v_0$". The
  derivative is actually $(1-v_0-q_0/e)/(v_1-v_0)^2$, which is positive in the threshold
  regime for the opposite reason ($e>e_{\rm low}$ implies $q_0/e<1-v_0$); the printed
  expression was its negative ($-0.476190$ against the finite difference $+0.476190$ at the
  baseline). The verifier checked signs of the composed threshold $a_{\rm rev}$ only, so
  3,799 checks passed with a false line in the proof.
- **Root cause.** Appendix prose was treated as explanation rather than as claims: inline
  derivatives and "because" inequalities were never enumerated for numerical checking.
  This is the inequality-justification counterpart of L-120 (false intermediate identity).
- **Defence rule.** Enumerate every inline derivative and sign claim in the appendix and
  run the same central finite-difference check on the intermediate quantity $K$ itself,
  including the direction of the stated justification (verify the inequality at the same
  sample points). Add a witness-value regression so the printed expression cannot silently
  flip sign again, and keep the proof's partial list identical to the verifier's parameter
  list.

### L-140 · A "byte-identical package" claim holds only if packaging is the last mutating step and a gate re-compares the archive entries to the folder afterwards (ai-deskilling-error-transfer, 2026-12-22)
- **Symptom.** In the 140-entry package ZIP every entry matched the folder byte for byte
  except `paper/main.pdf`, whose metadata timestamp differed by five minutes because the
  PDF was recompiled after the ZIP was built (same 18 pages and text). README, the
  Declarations paragraph and the audit checklist all claimed the ZIP was byte-identical
  to the folder.
- **Root cause.** The build script verified entries at its own run time, but nothing
  re-verified the archive after the later recompile; the ordering of steps was manual and
  the documentation claim was trust-based.
- **Defence rule.** Make archive building the final write step of the release pipeline,
  and have the read-only audit gate (not only the builder) reopen the ZIP and compare every
  included entry to the on-disk file. If any packaged artefact is regenerated after
  packaging, rebuild the archive and re-run the comparison; record the PDF and ZIP hashes
  in the report instead of asserting equality in prose.

### L-141 · Strict monotonicity, cap equality and domain hypotheses in a proposition must match the code's branch at the boundary (ai-deskilling-error-transfer, 2026-12-22)
- **Symptom.** Several boundary claims were false only at a boundary: $r_{\rm req}(k)$ was
  called "strictly decreasing in $k,\tau$" but is flat where it is clipped at 0 (e.g.
  $s_{\rm req}(0.333)=0$); the cap was said to bind iff $r>1-q_{\rm safe}$ in the
  proposition and $\ge$ in the appendix, and at equality $E_T(1-r)=\tau$ so "strictly
  below $\tau$" failed; "no finite time reaches a floor below $s_{\rm start}$" contradicted
  the zero-round answer; "for $a>a_c$ (or $\lambda\le d$) reaches zero in finite time"
  failed at the single point $\lambda=d$, $a=0$; and the transient proposition omitted
  $0<\rho_1=1-\lambda(1-a_1)<1$, without which the logarithm is undefined (e.g.
  $\lambda=2$, $a_1=0.2$ gives $\rho_1=-0.6$).
- **Root cause.** Statements were phrased on open interiors but quantified over closed
  domains or clipped functions, and the comparison operator in the text was not kept
  identical to the branch condition in the code.
- **Defence rule.** State the quantifier and the domain of every sign claim explicitly
  ("strict on the interior $0<r<1$; flat where clipped at 0 or 1"), write boundary
  operators exactly as the code tests them ($\ge$ for the cap, with the equality value
  stated), and list every real-valued/logarithm hypothesis ($0<\rho<1$, $a>0$ for
  $\partial s^{\star}/\partial\gamma<0$) in the proposition itself. Add the boundary point
  (not only $\pm\varepsilon$ around it) to the both-sides check.

### L-142 · A second in-place insertion into the same HTML block must recompute the block's offsets after the first insertion (ai-deskilling-error-transfer, 2026-12-22)
- **Symptom.** `platform/publish_study.py` inserted both the paper-page footer `<li>` and
  the PDF footer `<li>` from one stale `(foot_start, foot_end)` snapshot of the footer.
  The first insertion shifted every later offset by its own length, so the PDF link landed
  inside an existing `<li>` line of the hub footer and split it (seen at the Study 20 and
  Study 21 releases; the HTML validator's tag-name checks still passed because the tag
  text happened to remain balanced after the break).
- **Root cause.** A position computed from `text[a:b]` was added to an absolute index and
  applied to a string that had already been modified earlier in the same function; the
  second write reused the pre-insertion slice.
- **Defence rule.** Whenever a function performs more than one in-place insertion into the
  same region, recompute the region's span (and its slice) after every write, or collect
  all insertions and apply them from the end backwards. Add a regression test that runs the
  whole multi-insertion plan and asserts every existing `<li>` line of the block is still a
  complete line, not just that the new links exist.

### L-143 · A post-run convenience helper in a hashed source file invalidates every part's code hash even when the simulation path is untouched (ai-phishing-cooling-defense, 2026-12-22)
- **Symptom.** After all 80 part files had been generated, a helper (`attack_raw_profit`,
  used only by the formula-claim transcription) was added to `src/theory.py`. The unit
  test `meta.code_sha256 == ex.code_sha256()` failed and `provenance_problems()` flagged
  all 80 parts as "produced by different code"; the merged JSON SHA-256 (and every macro
  and manuscript status token that prints it) also changed, so the run had to be redone
  with `--force`, merged again and all downstream SHA tokens regenerated.
- **Root cause.** Provenance hashes the whole text of every `CODE_FILES` entry, not only
  the functions the simulation imports or calls. A helper added for presentation, tests
  or manual inspection changes the hash and invalidates parts that are mathematically
  identical to the new code.
- **Defence rule.** Finish every edit to hashed source files—including helpers that only
  serve tables, formula claims or tests—before the simulation run. Pin the code-hash
  equality in a test and treat any post-run hash change as full invalidation: re-run
  `--force`, merge, rebuild macros/figures and re-sync the SHA tokens in the status
  paragraph and `RESEARCH_INDEX.json` in one pass. Keep display/test-only helpers in a
  separate, non-hashed module when the provenance contract allows it.

### L-144 · A cap and an interior sign-change boundary of the same closed form can be mutually exclusive (ai-phishing-cooling-defense, 2026-12-22)
- **Symptom.** In P2 the uncapped delay $\tau^{\star}=\ln(Ap_0\kappa/c)/\kappa$ has a
  sign-change boundary in $\kappa$ at $\kappa_b=ec/(Ap_0)$, where $\tau^{\star}=1/\kappa_b$.
  The cap condition is $Ap_0\kappa_b e^{-\kappa_b\tau_{\max}}>c$, which is equivalent to
  $\tau_{\max}<1/\kappa_b$: the cap binds at the boundary exactly when the boundary is
  clipped. With the baseline cap ($\tau_{\max}=6<7.36$) the "both sides of the sign
  boundary" check could not be satisfied by the capped formula, and with a large cap the
  cap can never bind for any $\kappa$ (since $\max_\kappa Ap_0\kappa e^{-\kappa\tau_{\max}}=Ap_0/(e\tau_{\max})<c$).
- **Root cause.** One parameter ($\kappa$) controls both the location of the interior
  optimum and whether it is clipped, so the two boundary conditions are linked by the
  same inequality rather than independent.
- **Defence rule.** Before writing both-sides checks for two boundaries of one closed
  form, derive whether they can co-occur. When a cap/floor removes an interior
  sign-change region (or vice versa), test the sign boundary on parameter values where
  the cap is slack and the cap boundary on values where it binds, state the
  incompatibility in the proposition or a remark, and add a regression test of the
  implication (cap binds $\Rightarrow$ the sign boundary lies beyond the cap).

### L-145 · Wall-clock timing fields written into a packaged result file break the ZIP byte-identity gate on a plain re-run (ai-phishing-cooling-defense, 2026-12-23)
- **Symptom.** `src/verify_theory.py` wrote per-group `seconds` values into
  `results/theory_verification.json`. The shipped ZIP matched the folder byte for byte,
  but following `README.md`'s reproduction order (verify_theory → … → check_numbers)
  rewrote that JSON with new timings, and `src/check_numbers.py` failed with
  `zip_identity: zip entry differs byte-wise: results/theory_verification.json` until the
  package was rebuilt. The Korean README used the opposite order (build_package →
  check_numbers), so the two documents disagreed on whether the gate passed.
- **Root cause.** A nondeterministic wall-clock value was persisted into an artefact
  that is both inside the deterministic publication package and compared byte-wise by
  the read-only gate; the order of mutating steps existed only in prose.
- **Defence rule.** A result file that enters a hash claim or a package contains only
  deterministic fields: print timing to stdout only, never write it into JSON, and pin
  a regression test that the persisted verification record has no timing key. Keep one
  reproduction order in every document, ending with packaging as the final mutating step
  and the audit gate afterwards.

### L-146 · A relative saving has two bases; name the base in every percentage and carry the proposition's conditions into the plain-language conclusion (ai-phishing-cooling-defense, 2026-12-23)
- **Symptom.** The Korean conclusion said the water-filling allocation "reduced residual
  harm by about 15% (64.6 vs 87.2)", while (87.2−64.6)/87.2 = 25.9%; the 15.1% was the
  ratio of reductions measured against the 237.0 baseline harm (172.4 vs 149.8). The
  English abstract and READMEs printed an undefined "ratio 1.1509". In the same summary
  the P2 sentence stated "the faster urgency decays, the shorter the wait" without the
  non-monotone condition (∂τ*/∂κ>0 for κ<0.1359) and called the per-unit friction c the
  "social cost".
- **Root cause.** One comparison was reported on two denominators (residual harm vs
  baseline saving) and one of them was left undefined; the summary was written apart from
  the proposition's hypotheses and symbol definitions, and no gate compares prose
  percentages with the printed pairs.
- **Defence rule.** State both relative measures side by side with their bases
  ("residual harm 25.9% lower" and "harm saved relative to baseline 15.1% larger"), emit
  each as a macro computed from the results, and make every abstract/conclusion
  percentage agree with its printed numbers. A plain-language conclusion inherits every
  condition and sign boundary of the proposition it summarises and uses the same symbol
  names (c = friction per unit delay, C = total social cost).

### L-147 · A conditional payoff that can be negative is not the payoff with the stay-out option; name both and print the chosen one (ai-phishing-cooling-defense, 2026-12-23)
- **Symptom.** `attack_profit` returned the profit at the best intensity $z^\star=\min\{1,\eta L/c_a\}$
  even when it was negative (e.g. $-1.333$ at $c_a=120$), but its docstring said
  "Maximised attacker profit per target $\Pi^\star(c_a)$ (0 if the attacker stays out)". The
  paper then wrote "at $c_a=120$ the maximised profit is $-1.333$, so the attacker stays
  out" while the P1 table printed $\Pi^\star_{\rm th}=0.0000$ for the same row (the chosen
  payoff, including the option to stay out). A reader comparing text and table sees two
  different "maximised profits" for one condition.
- **Root cause.** A participation/outside option of zero clips the value function but the
  function itself was left unclipped; the same symbol $\Pi^\star$ was used for the raw
  conditional maximum and for $\max\{0,\Pi^\star\}$, and prose, docstring and table each
  picked a different one without saying so.
- **Defence rule.** Keep the unclipped conditional value and the chosen payoff as two named
  quantities ($\Pi^\star_{\rm cond}$ vs $\max\{0,\Pi^\star_{\rm cond}\}$), state which one
  a function returns in its docstring and which one every table column and sentence
  prints, and add a table note wherever an entry or stay-out threshold makes the two
  differ. When a wording fix touches a hashed source file only in a docstring, treat the
  code hash as changed and re-run the forced replay and SHA-token sync in the same pass.

### L-148 · RESEARCH_INDEX.json running ahead of docs/ breaks the platform hub-sync tests, so an index-plus-local-complete handoff cannot print AUDIT PASS until publication (deepfake-watermark-provenance, 2026-12-23)
- **Symptom.** A handoff that forbids `docs/` edits and `git commit` but requires adding
  the new study (`S23`) to `knowledge/RESEARCH_INDEX.json` and passing
  `platform/audit_repo.py` failed the root suite: four `tests/test_platform.py` tests
  (`test_publish_study_s18_dry_run_is_idempotent`,
  `test_publish_study_all_entries_up_to_date`, `test_hub_sync_is_up_to_date_on_live_site`,
  `test_hub_sync_appends_new_study_and_updates_derived_fields`) failed while every study
  test, the index schema, gates G1–G5, `docs/validate_site.py --strict` and the privacy
  scan passed (`audit_repo.py --skip-tests` = AUDIT PASS). The hub-sync plan asked to
  "update the study-list status sentence from RESEARCH_INDEX", and the synthetic-S23
  fixture appended a second `S23` to a copy of the real index.
- **Root cause.** `publish_study.plan_hub_sync` derives the hub's measured-study sentence,
  counts and byline date from `RESEARCH_INDEX.json`, and the root tests assert that the
  live `docs/index.html` equals the index-derived state; their fixture appends a synthetic
  `S23` assuming the real index never runs ahead of publication. Previously every study was
  added to the index in the same commit that published it, so the two never diverged.
- **Defence rule.** Treat the index entry and the `docs/` publication as one atomic
  release state. If a local-complete handoff must update the index without touching
  `docs/`, run `audit_repo.py`, report the four hub-sync failures explicitly as the
  expected "index ahead of docs" state (everything else PASS, 0 privacy hits), and make
  `python3 platform/publish_study.py --id S<N>` the next approved step, which restores
  AUDIT PASS; never edit or weaken the platform tests to hide the mismatch, and never
  change the entry's `status` from its truthful value just to keep a derived sentence
  unchanged.

### L-149 · Replicate seeds allocated as SEED_BASE + condition index share all but one stream between adjacent conditions; space condition seeds by more than the replicate count (deepfake-watermark-provenance, 2026-12-23)
- **Symptom.** In the 108-condition registry each condition had seed `SEED_BASE + i` and
  ran replicates `seed + s` for `s = 0..29`, so condition `i` used `[B+i, B+i+29]` and
  condition `i+1` used `[B+i+1, B+i+30]`: 29 of the 30 streams were shared and the
  Monte Carlo errors of adjacent conditions were correlated (means unbiased, max seed-SE
  |z| 2.83, so nothing looked wrong). The registry test asserted the very formula that
  caused it.
- **Root cause.** Seeds were assigned one index step per condition while each condition
  consumes a contiguous block of `N_SEEDS` seeds; the seed test checked uniqueness of the
  base seeds, not disjointness of the replicate windows.
- **Defence rule.** Allocate non-overlapping blocks with a stride larger than the
  replicate count (`SEED_BASE + SEED_STRIDE * i`, e.g. `SEED_STRIDE = 1000` for 30 seeds),
  record the stride in the run constants, and make the registry test assert that the
  sorted `[seed, seed + N_SEEDS - 1]` intervals are pairwise disjoint. Any change of the
  stride changes every part hash and the merged JSON SHA, so re-run `--force` twice,
  re-merge, and re-sync the SHA and deviation tokens in every status document.

### L-150 · A printed proposition's comparative-statics list, boundary operator and domain hypothesis are claims that the numeric sign table never checks; assert them from the same derivative signs (deepfake-watermark-provenance, 2026-12-23)
- **Symptom.** Proposition 5 printed that `a_min` decreases in `qbar` and `a_switch`
  decreases in `C_E`, while the paper's own example (`qbar=0.8` raises `a_min` to 0.9875)
  and `verify_theory`'s sign table had the opposite; Proposition 2 omitted the
  `pi < 1/(1+d)` condition for `sigma_c` in `alpha`; Proposition 1 printed protection as
  `x_min >= x_b` although at equality the attack succeeds by the paper's own definition;
  `s_b = sqrt(2 ln odds)` was printed without its `odds > 1` domain; and the slack-regime
  sign of `t_i^0` in `b` was missing. Every numeric macro, formula claim and
  finite-difference sign test passed because they check code functions, not sentences.
- **Root cause.** Comparative-statics sentences, boundary operators and domain
  hypotheses were copied by hand from the derivation and had no regression test that
  reads the printed text; verification checked the code's signs only (the proposition-text
  counterpart of L-137).
- **Defence rule.** Keep the sign table and the printed proposition sentence in one
  source of truth: for every proposition add a test that asserts the printed phrase
  (English proposition, Korean summary, module docstring) exists and matches the
  central-difference sign, including a witness on each side of a conditional boundary
  (`qbar`, `C_E`, `pi < 1/(1+d)`, `L(1-phi) > c_v`, `t_i^0` vs `s/2`). Print the exact
  operator the definition implies and state the equality convention
  (`x_min > x_b`, at equality the attack succeeds), and write the domain next to the
  formula (`odds > 1; otherwise no boundary`).

### L-151 · A macro wired to a neighbouring field of the same results JSON prints a plausible number that contradicts the generated table; bind each macro to the field its name denotes and test it against the table row (deepfake-watermark-provenance, 2026-12-23)
- **Symptom.** The prose said that at `c_q=400` the quality ceiling binds and
  `beta_opt=1.2247` has survival `0.3650`, but `0.3650` is the survival at the
  unconstrained stationary point `beta*=1.2599`; the survival at `beta_opt` is `0.3468`,
  which the same paper's generated table printed. `build_tables.py` had bound the macro
  named `WmSurvstarCqFourHundred` to `theory["survival_star"]` instead of
  `survival_opt`. The number audit passed because the macro equalled its claim spec, and
  the claim spec itself named the wrong field.
- **Root cause.** The macro name, the claim spec and the sentence all agreed with the
  mis-wired field; no check compared a macro against the table cell for the same
  condition, and the suffix `star` vs `opt` was easy to confuse.
- **Defence rule.** Name each macro for the exact quantity and condition it prints
  (`Survopt` not generic `Surv`), bind it to the same field the generated table row uses,
  and add a regression test that reads the condition's theory block, recomputes the
  identity (`S(beta_opt) = 1 - beta_min/beta_opt`), and asserts the macro equals the
  table cell. When two related quantities exist at one condition (`survival_opt` and
  `survival_star`), either print both with distinct names or neither.

### L-152 · A vacuously true identity check inside the numerical verifier inflates the check count and can never fail; the vacuous-assertion gate must cover verifier scripts too (deepfake-watermark-provenance, 2026-12-23)
- **Symptom.** `src/verify_theory.py` contained
  `abs(p1_fpr(t) + p1_power(t,s)*0.0 + p1_miss(t,s)*0.0 - p1_fpr(t)) < 1e-15` labelled
  "fpr triv" in every one of the 10 P1 sets: identically zero, 10 of 4598 reported checks
  were vacuous. The G1 gate (AST scan of `tests/*.py`) reported 0 findings because it does
  not scan verifier scripts.
- **Root cause.** The vacuous-assertion gate was scoped to pytest files, and a check that
  re-derives a function from itself with cancelling terms still looks like a numerical
  identity in the log.
- **Defence rule.** Replace any self-cancelling expression with a real cross-identity
  (e.g. `fpr(-t) + fpr(t) = 1` and `miss(t,s) = fpr(s-t)`), and extend the AST vacuous
  check to every verification/check script, not only `tests/*.py` (flag terms multiplied
  by a zero literal and `X - X`). If a check count is quoted in the manuscript, keep the
  number of substantive checks exact after the replacement and state what replaced what.

### L-153 · Generated table cells and section headings can carry raw LaTeX metacharacters; escape them at the table builder, keep math out of headings, wrap every referenced proposition in its environment and make the Tectonic log a gate (ai-race-safety-standards, 2026-12-23)
- **Symptom.** `tables/tab_p2_repeat.tex` printed the Python region name `no_discount` and XeTeX halted on the missing `$` for the `_`; `\subsection{$N$ asymmetric firms ...}` produced two hyperref "Token not allowed in a PDF string" warnings because the bookmark cannot take math shifts; Proposition 4 had been written as two `\paragraph` blocks with no `proposition` environment, so `\ref{prop:p4}` was undefined on four pages and the manuscript had four numbered propositions although the abstract promised five. None of this was visible in the number audit (macros, claims and tables were all consistent).
- **Root cause.** Display values taken from code identifiers and headings were assumed to be LaTeX-safe, and the build was checked only for a produced `main.pdf`, not for warnings in `main.log`.
- **Defence rule.** Escape or relabel every generated cell (`region.replace("_", "\\_")` or display labels "PD"/"autonomous"); never put `$...$` in `\section`/`\subsection` titles; give every referenced `prop:*` label its own `proposition` environment; and gate the build on `grep -c Warning main.log == 0` plus a grep for `undefined` (tectonic `--keep-logs`).

### L-154 · Crossref book chapters need the record's `publisher` in the generated bib or BibTeX warns; the verifier compares only title/author/year/DOI, so a bib that passes `verify_bib` can still fail the zero-warning build (ai-race-safety-standards, 2026-12-23)
- **Symptom.** After generating `refs.bib` from the Crossref records of three `book-chapter` DOIs (`@incollection`), BibTeX reported "empty publisher in avenhaus2002inspection / insurance2023 / kolstad2018expost" and the zero-warning build gate failed although `verify_bib.py` returned PASS with 31/31 matched.
- **Root cause.** `verify_bib.py` scores title, author, year and DOI; `publisher` is not part of the comparison, and the Crossref metadata has a `publisher` field that the generator had dropped.
- **Defence rule.** Copy the Crossref `publisher` (and `container-title` as `booktitle`) into every `@incollection` entry when generating the bib; keep `verify_bib` matching fields and the BibTeX build gate as two separate checks, and run the Tectonic compile after any bib change before calling the bibliography gate PASS.

### L-155 · Editing `main.tex` invalidates `results/bib_verification.json` through its input hashes; if the ZIP was built before the live bib gate rewrote that file, the ZIP byte-identity gate fails on that single entry (ai-race-safety-standards, 2026-12-23)
- **Symptom.** `check_numbers.py` reported `zip entry differs byte-wise: results/bib_verification.json` after a one-line `main.tex` edit that did not touch the bibliography: the live bib gate re-ran `verify_bib.py`, whose `inputs.main_tex_sha256` changed, so the JSON rewritten at audit time no longer matched the copy inside the ZIP built one step earlier.
- **Root cause.** Invalidation is transitive and hidden: a text edit flows into an evidence file through hashed inputs, and packaging is only byte-identical if it is the last mutating step.
- **Defence rule.** Fix one order of mutating steps (edit → `build_tables.py` → `make_figures.py` → tectonic → `verify_bib.py` → `build_package.py` → `check_numbers.py --json`) and re-run the whole chain after any edit to `main.tex`/`refs.bib`/`macros.tex`; never "fix" the gate by hand-editing the ZIP.

### L-156 · A single-seed simulation test whose tolerance was copied from the multi-seed deviation table fails at the Monte Carlo standard error of one seed; set the tolerance from ≈3 SE of that run (ai-race-safety-standards, 2026-12-23)
- **Symptom.** The unit test `run_wash(..., m=60000, seed=2026122401)` asserted `|cost_comply − cost_wash| < 0.5` (the deviation seen in the 30-seed × 200000 runs) and failed with 0.99; the decomposition showed two independent ~2σ Bernoulli fluctuations (`accH` among compliers −0.00056, `accL` among non-caught washers +0.00145) and no code bug, and at m=200000 the same seed still gave 1.00.
- **Root cause.** A multi-seed averaged deviation is not the sampling distribution of one seed: with one seed the standard error is √30 times larger (≈0.46 for the difference here), so the tolerance must be set from the single-run SE.
- **Defence rule.** In unit tests pick m and the tolerance together: compute the analytic SE of the tested scalar and allow ≈3 SE (or fix a seed only after showing the draw is typical), and keep the tight multi-seed deviations in the merged-results tests where 30 seeds are averaged.

### L-157 · A prose-number gate that passes any literal equal to *some* macro cannot see a mis-wired macro; bind each condition macro to its condition, its parameters and the sentence that prints it (ai-race-safety-standards, 2026-12-23)
- **Symptom.** `paper/main.tex` printed "raising $\alpha$ to $0.2$ gives 0.3704" while 0.3704 is the `c=40` condition value and the actual `alpha=0.2` condition is 0.1818 (which the same paper's table printed). `RsQstarCforty` was wired to `p5_c40` and used at the $\alpha=0.2$ example. `check_numbers.py`'s prose-number gate passed (0 mismatches) because 0.3704 equals a macro value, the claim spec `derived:QstarCforty` matched the macro, and the PDF contained the number.
- **Root cause.** The gate checks the value against the set of all macro values, never the macro's source condition against the parameter written in the sentence; the macro name (`Cforty`) and the condition it read were mutually consistent but both wrong for the sentence.
- **Defence rule.** For every example macro derived from a condition, keep a binding `macro -> derived key -> (condition id, field)` and add a test that (a) the condition's hyper-parameters differ from the baseline exactly in the parameters the name encodes, (b) the value equals the condition's field and the generated table row, and (c) the clause of the manuscript containing the macro prints the same parameter value (regex on `$\alpha$ to $0.2$`, `$A=20$`, `$c=28$`, …). Never bind a condition value to a macro whose name cinches a different parameter.

### L-158 · A verifier's own boundary list can promise both-sides sampling that the code does not implement, and a placeholder `x > 0 or x < 0` check passes every gate; scan verifier scripts structurally and gate the docstring list against the code (ai-race-safety-standards, 2026-12-23)
- **Symptom.** `verify_theory.py` (and the README table, `AUDIT_CHECKLIST.md` and module docstring) listed the enforcement boundary $q^\star(A+\alpha C_F)=\Delta D$ among the boundaries sampled on both sides, but the code only ran `g.check(emargin(A) > 0.0 or emargin(A) < 0.0, "defined")` — a check that fails only at zero or NaN. A `g.check(cond if interior else True)` branch silently skipped the gap check outside the interior. The G1 vacuous-assertion gate scanned only `tests/*.py`, so turning a verifier check into `True or …` was not detected by any gate.
- **Root cause.** The coverage list was hand-written prose, the G1 AST scan was scoped to pytest files, and a tautological comparison looks like a real check to the reader and to the log.
- **Defence rule.** Extend the vacuous-assertion scan to `src/*.py` (flag `check(True …)`, `… or True`, `… if … else True`, and `f(x) > 0 or f(x) < 0` with the same operand; require a message argument on every `g.check`). For every boundary named in the docstring/README, either implement a genuine both-sides residual/sign-flip check (solve the boundary in an explicit parameter, evaluate the margin at ±ε) or delete it from the list; a "defined" test is never a boundary check.

### L-159 · A closed form stated for an interior regime is false when a firm or audit hits its cap; print the domain next to every capping formula and pin a witness outside it (ai-race-safety-standards, 2026-12-23)
- **Symptom.** Proposition 4(a) printed the gap $(1-\beta)H_i/k_i$, the ratio $(H_i/k_i)/(H_j/k_j)$ and "the leader carries the largest absolute gap" without the interior condition $H_i/k_i\le1$ (at $H_i/k_i=2$ the true gap is 0.2 not 1.2, and a follower at 1.5 has the larger gap); Proposition 4(b)'s comparative statics were false when $|\mathcal A|=1$ ($p^\star=1-e^{-\gamma B}$, $e^\star=B$); Proposition 5 printed "$G\le0$ ⇒ compliance dominant" although with $T=\theta(S+G)-\alpha F<0$ washing is cheaper at high $q$; $H_{TM}$ was printed without its mandate-branch domain $H_{TM}\le k\bar m$; and the abstract wrote "exceeds $\delta^\star$" against the proposition's $\delta\ge\delta^\star$.
- **Root cause.** Domain/saturation hypotheses lived only in the derivation; the numeric sign tests stay in the interior so the missing condition never failed.
- **Defence rule.** Write the domain or saturation condition next to any formula that uses `min{1, ·}` or a branch (interior regime, active-set size, branch validity, sign of $T$) in the proposition, abstract, Korean summary and code docstring in the same pass; compare the abstract operator with the proposition's operator word for word; and add a numerical witness on the other side of each domain edge (saturated firm, single active firm, $G\le0$ with $T<0$, second crossing above $k$) to the verifier and to a regression test.

### L-160 · A table row that sits exactly on a boundary shows −0.000 and a "no" flag from floating point; judge boundary sign flags with an explicit zero tolerance and print the value as 0.000 (ai-race-safety-standards, 2026-12-23)
- **Symptom.** The P2 generated table row `delta07` (δ = δ* = 0.7) printed surplus `−0.000` and `N` (not sustained) because the theoretical surplus is −4.44e−16 in binary floating point, while Proposition 2 says δ ≥ δ* sustains the standard with zero surplus.
- **Root cause.** The `sustained` flag compared `surplus >= 0.0` exactly and the cell used `%.3f`, so a mathematically zero boundary quantity became a negative sign and a contradictory flag.
- **Defence rule.** Give every generated sign flag and printed value a documented zero tolerance (`BOUNDARY_TOL = 1e-12`): `abs(x) <= tol` prints `0.000` and counts as satisfied, the caption states the tolerance, and a regression test pins the boundary row. If the underlying experiment flag is left unchanged to keep part hashes and the merged JSON byte-identical, say so in the audit response.

### L-161 · A regression test that pins a verifier's message string, or a substring shared by two plots, still passes after the tolerance is relaxed to `1e9` or the target call is reverted; pin the literal at the unique call site and add a negative-control mutation (ai-race-safety-standards, 2026-12-23)
- **Symptom.** Two adversarial tamper trials on the Study 24 package went undetected by every gate: (a) relaxing the enforcement-boundary check `g.check(abs(emargin(A_e)) < 1e-10, …)` to `< 1e9` in `verify_theory.py` passed pytest (the regression test only grepped the message string and `check_vacuous_tests() == []`) and `verify_theory.py` itself; (b) reverting fig3(a)'s legend to `upper left` in `make_figures.py`, regenerating the PNGs and rebuilding the ZIP passed pytest because the test asserted `'loc="lower right"' in src`, a substring that fig2(a)'s legend also contains.
- **Root cause.** A regression test guards an action only if the literal it asserts is unique to that action and sensitive to the mutation being guarded against; a message-string check is not a tolerance pin, and a shared substring is not a site pin.
- **Defence rule.** Pin the exact call literal (including its numeric tolerance) as it appears at the unique site, or scope the assertion to the function body / assert `src.count(call) == 1`; add a negative control to the test: apply the mutation to the source string (or perturb the numerical input by the same ε the verifier uses) and assert the pinned literal disappears / the check fails while the relaxed tolerance would pass.

### L-162 · A shared interior bound `H ≤ k` is not the interior of every instrument (insurance saturates at `k/(1+λ)`), and a capped-regime gap written as `1 − βH_i/k_i` turns negative past `H_i/k_i = 1/β`; use each instrument's own `a_z < 1` bound and write capped formulas with `min{}` (ai-race-safety-standards, 2026-12-23)
- **Symptom.** (a) Appendix P3 stated "on the interior region $H\le k$ each $J_z$ is a concave quadratic in $H$ (coefficient $-(2\lambda+\lambda^2)/(2k)-1/(2k)<0$ for $I$)", but the insurance distortion $D_I$ holds only for $a_I=(1+\lambda)H/k<1$, i.e. $H<k/(1+\lambda)=86.96<k$; at $H=95$ the true excess cost is $0.625$ while the quadratic gives $D_I=-0.301$. (b) The Proposition 4(a) corner sentence said "when $H_i/k_i>1$ … the gap is $1-\beta H_i/k_i$", which is negative for $H_i/k_i>1/\beta$ (e.g. $\beta=0.4$, $H_i/k_i=3$ gives $-0.2$ where the true gap is $0$ because both audits hit $1$).
- **Root cause.** One region bound was taken from the social optimum ($a^o=H/k\le1$) and copied to instruments with a different saturation point, and a capped-gap formula was written as a linear case without checking where its second cap binds.
- **Defence rule.** State each instrument's own interior bound $a_z<1$ explicitly and take the earliest one when making a joint claim (for insurance $H<k/(1+\lambda)$); write any capped difference as $\min\{1,H_i/k_i\}-\min\{1,\beta H_i/k_i\}$ (or $1-\min\{1,\beta H_i/k_i\}$) with both breakpoints printed, and pin a witness just past each breakpoint in the regression test.

### L-163 · A `check_param_signs` call whose vector is longer than its `names` list differentiates the wrong parameter under the right label; assert length equality and close over fixed parameters (agent-payment-escrow, 2026-12-23)
- **Symptom.** In `src/verify_theory.py` (Study 25) the comparative-statics check for the
  liability-split social cost called `check_param_signs(g, lambda x: J(x[0],x[1],x[2],x[3],x[4]),
  [60,100,100,0.5,0], ["H","kA","kU","gamma"], {...})`. The vector had five entries while the
  names list had four, so index 3 — actually the split `s`, held fixed at 0.5 where
  `dJ/ds = 0` — was differentiated and reported as the expected-positive `gamma`
  derivative (`d/dgamma = -3.55e-09`, sign 0), failing the run. If the wrongly perturbed
  coordinate had happened to have the expected sign the check would have passed while
  never testing the named parameter.
- **Root cause.** The helper maps names to vector positions by index and never compares
  `len(names)` with `len(x0)`; a closure that passes fixed arguments positionally shifts
  every later label onto the wrong coordinate.
- **Defence rule.** In `check_param_signs` first assert `len(names) == len(x0)` (and
  report the mismatch as a failed check, not a Python error), and write comparative-
  statics callables as functions of exactly the differentiated parameters, closing over
  any fixed ones (e.g. `J4 = lambda v: p2_J(v[0], v[1], v[2], 0.5, v[3])`). After any
  change to a statics call, confirm one printed derivative against an analytic or
  hand-computed value, not only its sign.

### L-164 · An "if and only if collapse" threshold derived only from the symmetric interior solution is false when a lone party can enter: check the single-entry deviation `σH > θ` before claiming a participation cutoff (agent-payment-escrow, 2026-12-23)
- **Symptom.** Proposition 2(c) of Study 25 claimed that with a set-up cost `φ` care is positive *iff* `H > H_col = 2kθ/(k−θ)` and "below it both parties take zero care". The derivation only tested the symmetric interior solution `a^N = H/(2k+H)` against `k a^N > θ`. But a party facing the other's `v = 0` enters whenever `σH > θ`, i.e. `H > 2θ = 40` at `k = 100, φ = 2`, so for `40 < H ≤ 50` the equilibrium is an asymmetric single-entrant profile (`a = H/(2k)`, `u = 0`) and neither the "zero care" nor the "interior 0.1935" value was an equilibrium at the paper's own `γ = 0.2` example (`H_p = 48`).
- **Root cause.** Participation was checked only at the candidate interior solution; the zero-care profile's own best-response condition (`σH ≤ θ`) was never written down, so the boundary of "the interior solution is feasible" was equated with the boundary of "care collapses".
- **Defence rule.** For every model with a fixed cost or entry decision, write the deviation to the *other* extreme (one player entering alone, `v = 0`) and compare its threshold with the interior one. State the theorem as a regime classification (both active / lone entry / zero), give each boundary both-sides samples in the verifier (`H_p = 2θ` and `H_p = H_col`), and make the abstract, examples and policy discussion name the regime, not "collapse".

### L-165 · A table, figure or simulation that carries the interior-formula value next to a regime flag saying "collapsed" contradicts itself: report the equilibrium object for that regime or relabel the column (agent-payment-escrow, 2026-12-23)
- **Symptom.** Study 25's P2 table printed `a^N, J` from the private first-order conditions on rows whose `active` column said `N` (e.g. `p2_gamma02`: `a^N = 0.1935, J = 42.77` when the party would not participate, `p2_H40`: `0.1667, 30.56` when zero care costs `J = 40`), the p2 simulation evaluated the same non-equilibrium care, and fig2(a) plotted the interior `J(s)` without saying it ignores participation.
- **Root cause.** One closed-form "private solution" was reused as the equilibrium in every regime; the numeric gates compared theory to the same number in both places and could not see the semantic contradiction.
- **Defence rule.** When a condition has a regime switch (participation, cap, active set), store an explicit regime field and the regime's own care/cost (`a_eq, u_eq, J_eq`); print and simulate those, keep the raw formula under a name that says it is the formula (`a_N`, "interior-formula"), add a regime column, and qualify figures that plot the formula-only curve. A regression test should read the generated table and assert the collapsed rows do not contain the interior-formula value.

### L-166 · Direction words, inequalities and qualitative phrases in the results text escape every numeric gate: pin each as a unique literal with a negative-control mutation (agent-payment-escrow, 2026-12-23)
- **Symptom.** Round 1 tamper tests T05 (`rises`→`falls` in a P1 results sentence), T06 (`single hump`→`single trough`) and T20 (`H>H_col`→`H<H_col` in a display) were all undetected: the printed value `q=0.02→1.3898, q=0.10→3.4016` contradicted the sentence, and the existing test `"H>H_col" in main.tex` passed because the same substring survived elsewhere. Real defects of the paper (M-2, M-4, M-5, C-1) had escaped the same way.
- **Root cause.** Macro/number audits check values, not the adjectives and inequality operators attached to them; a substring check without a unique context or negative control does not pin the claim.
- **Defence rule.** For every results paragraph and proposition display, assert the exact phrase (direction verb + object, comparison word, qualitative term) occurs exactly once in the whitespace-normalised source, and add a mutation control: flip the word/operator in the string and assert the pinned literal disappears (or the formula claim fails). Put displayed inequalities into `formula_claims.SNIP` so the display is checked as a whole.

### L-167 · A derived field named after a role (`leader`) must be computed from the selected role index, not from a fixed position; test it against the identified role (agent-payment-escrow, 2026-12-23)
- **Symptom.** `experiments.py` stored `ratio_leader_last = aN[0]/aN[-1]` (class 1 over class 5) while the field name and the paper mean the *leader* class (`argmax H_i/k_i`, class 2 at baseline); the stored value was 1.2 instead of 1.50 and disagreed with the paper's macro in 10 of 12 conditions. Gates passed because the paper's macro was built from the leader index and the results JSON was never compared with it.
- **Root cause.** The index of the leader was available (`leader = argmax`) but the ratio used the first array element; no test recomputed a role-named field from the role index.
- **Defence rule.** Every field named after a role (leader, worst, binding class, active set) must be computed through the same selection expression that identifies the role, and a test must recompute it from the identified index for every condition (`ratio == aN[leader]/aN[-1]`), not only at the baseline.

### L-168 · Axis-edge annotations and boundary-value labels are invisible to numeric gates: keep labels inside the axes with a backing box, avoid vertical rotation at the axis, and inspect the rendered PNG (agent-payment-escrow, 2026-12-23)
- **Symptom.** Study 25's fig4(a) placed the "class 5" label with a negative y-offset below a point lying on the x-axis so it was clipped by the axis; fig3(a) placed the switch-value labels `V*, V_ES, V_SB` vertically at `y = 3` (7 pt), where `V*` collided with curves. Neither was caught by the figure-byte or regeneration gates.
- **Root cause.** Annotation offsets were chosen by eye without checking the rendered image, and the label position was tied to a low-y anchor rather than to free space.
- **Defence rule.** Place point labels on the side away from the axis (positive y-offset for points at `y = 0`) and switch-value labels horizontally at the top of the panel with a white bbox and left/right offsets for nearby values; after any annotation change regenerate the PNG and open it to confirm no clipping or collision. Also check the caption's count (e.g. "five classes" vs four visible circles) against what is actually drawn.

### L-169 · A printed proposition can omit a cap its own proof acknowledges: evaluate each closed form at the corner of its printed domain (θ>k/2 ⇒ H_p>2k) and pin a witness (agent-payment-escrow, 2026-12-23)
- **Symptom.** Round 2 of Study 25 (R2-N1) found that Proposition 2(c)(ii) printed `a = H_p/(2k)`, `J = H_p²/(8k)+H(1−H_p/(2k))` although the proposition's own domain is `θ = √(2kφ) < k`: for `k/2 < θ < k` we have `H_col = 2kθ/(k−θ) > 2k`, so regime (ii) contains `H_p > 2k`. At `k = 100, φ = 30` (`θ = 77.46`, `H_col = 687.30`) and `H_p = 250` the equilibrium is `(1, 0)` with `J = 50.0`, while the printed formula gives `a = 1.25, J = 15.625`; at `H_p = 300` the printed `J = −37.5`. The appendix proof already said "once `H_p > 2k` the entrant's care is one" — the proposition sentence, the Korean summary and the README/index rows did not.
- **Root cause.** The verifier exercised the three-regime boundary only at the baseline `θ = 20 < k/4` (where `H_col = 50 < 2k`), and the restatement of Proposition 2(c) edited the statement and the proof in separate passes without a domain-corner check.
- **Defence rule.** For every proposition with a branch or a `min{1,·}` cap, insert the extreme admissible parameter of the printed domain (largest `θ`, `H_p` at the upper boundary) into the printed formula and compare with the model; add that corner witness to the verifier and a regression test. When a proposition is restated, diff its statement against the case split of its proof so a condition acknowledged in one place cannot be missing from the other.

### L-170 · A status-block regression test that searches the whole manuscript does not pin the status block: slice at the first `## ` heading and mutate the top block only (agent-payment-escrow, 2026-12-23)
- **Symptom.** Round 2 tamper A15 (changing `6.0/10` to `6.0점` in the top status block of `manuscript_kr.md`) passed pytest 46/46 and the gates: the old test searched all of `KR` for `"6.0/10"` and the same token survived in the body. The G2 status metric regex also had no score pattern.
- **Root cause.** A "status block" assertion written against the full document is satisfied by any later mention; it pins the string, not the block.
- **Defence rule.** Derive the top block exactly as the gate does (`text.split("\n## ", 1)[0]`), assert the required phrases and score only in `top`, and add the negative control: mutate the token inside `top` only, assert the top-block check fails while a whole-document search still finds the token. Extend the G2 metric regex to cover the score format (`/10`) so a score in the status block is cross-checked against `RESEARCH_INDEX.json`.

### L-171 · Crossref author lists can carry name-only consortium nodes ("with the HITEC Investigators") that verify_bib's given+family extractor drops: mirror only the given/family authors in refs.bib or the live check fails on a correct paper (clinical-triage-fairness, 2026-12-23)
- **Symptom.** `src/verify_bib.py` (live mode) returned FAIL for `ancker2017effects`
  (10.1186/s12911-017-0430-8) after refs.bib had been generated from the Crossref record:
  the API `author` array has seven nodes, the first being
  `{"name": "with the HITEC Investigators", "sequence": "first"}` with no `given`/`family`.
  Building the bib from the raw list kept the consortium node, while the verifier's
  extractor joins `given + family` and silently drops name-only nodes, so the lists
  compared 7 vs 6.
- **Root cause.** The generator and the verifier read the same Crossref author array
  differently: one keeps the `name` field, the other only `given`/`family`. Neither is
  wrong about the API, and the mismatch can only show up on papers with group-author
  nodes, so it is invisible until a live run.
- **Defence rule.** Build `author = {...}` in refs.bib from the same projection the
  verifier compares (each node's `given`/`family`, in API order, dropping nodes without
  them), or — if the consortium name must be printed — fix the verifier and the generator
  together to map `name` nodes for both. After any bib generation, run the live check
  before writing the surrounding text, not after the manuscript is finished.


### L-172 · An "if and only if" about an envelope (which instrument or option is optimal) needs the exact max–min condition over *all* alternatives, not only adjacent crossings (clinical-triage-fairness, 2026-12-23)
- **Symptom.** Proposition 3(b) and the appendix proof claimed the nurse instrument is on the lower envelope iff $c_n/s_n<c_p/s_p$ (equivalently $r_{01}<r_{12}$) and the physician iff $\rho_2<\rho_3$, i.e. "the middle instrument is on the envelope iff its crossing with the previous instrument precedes its crossing with the next". The paper's own exact ladder skips the nurse when the direct work-up undercuts it ($c_d=20<\rho_1=26.67$: active $[0,3]$, though $r_{01}=0.1333<r_{12}=0.4$) and the physician when auto-pass undercuts it ($c_p=50, s_p=0.9, c_d=52$: $r_{02}=c_p/(s_pL)=0.2778>r_{23}=0.1$, active $[0,3]$, though $\rho_2<\rho_3$ and $r_{12}<r_{23}$); in random ladders the "if" direction fails ~17% (nurse) and ~11% (physician) of the time. All gates passed because the verifier compared the same ICER-order flags the code stored (L-176).
- **Root cause.** The proof only compared adjacent instruments. With slopes $Ls_i$ increasing in $i$, instrument $i$ beats every other instrument j on the open interval $(\max_{j<i} r_{ji}, \min_{j>i} r_{ij})$, so a non-adjacent outer instrument can undercut the middle one over the whole domain; the adjacent crossing order is necessary (the only-if direction held with 0 counterexamples) but not sufficient.
- **Defence rule.** Write the exact condition over all alternatives: instrument $i$ is on the lower envelope of lines with slopes increasing in $i$ iff $\max(\max_{j<i} r_{ji}, 0) < \min(\min_{j>i} r_{ij}, 1)$, with every crossing defined ($r_{13}=(c_d-c_n)/[(1-s_n)L]$, $r_{02}=c_p/(s_pL)$); prove both directions from the winning interval; add (a) an independent interval/brute-force route to the verifier, (b) the concrete counterexamples as regression checks, (c) both-sides checks on each outer-instrument boundary ($c_d=\rho_1$, $c_d=c_p/s_p$), and (d) a deterministic random cross-check.

### L-173 · Comparative-statics direction words must be generated from, or parsed back and compared with, the verifier's finite-difference sign table (clinical-triage-fairness, 2026-12-23)
- **Symptom.** Proposition 3(d) printed "$r_{12}$ falls in $L$ and $s_p$ and rises in $c_n$ and $s_n$", but $\partial r_{12}/\partial c_n=-1/[(s_p-s_n)L]<0$ and the rising $c_p$ term was missing. The study's own `g3_statics` expected `{"L":-1,"cn":-1,"sn":+1,"cp":+1,"sp":-1}` and passed, so the code and the printed sentence contradicted each other. The direction-phrase pin test covered only five other phrases, so no gate saw it.
- **Root cause.** Direction verbs are prose, not macros. The sign table lived in the verifier and the sentence lived in the manuscript with no link; pinning a handful of phrases leaves every other printed direction claim unpinned.
- **Defence rule.** For every proposition with comparative statics, parse the printed sentence into a `{variable: sign}` map and compare it with central finite differences of the closed form for **every** parameter named (fail on missing or extra parameters or a variable in both clauses), and add a mutation negative control (swap one verb, assert the parsed map now mismatches). Pin the whole sentence literal; never hand-type a direction list without this parse-back check.

### L-174 · Qualitative summary clauses ("both corners bind", "there q* = …") must be checked against the stored regime flags and boundary-evaluated values, never the baseline macro (clinical-triage-fairness, 2026-12-23)
- **Symptom.** (a) The P2 $L=200$ sentence said "both groups' corners bind" beside printed $t_M^\star=0$, $t_V^\star=1.3762$, $\bar t^\star=0.0993$: only the majority corner binds ($z_M=1.0638>1$; $z_V=0.5025<1$, $\bar z=0.9516<1$ are interior). (b) The abstract wrote "with $q^\star=3.1676$ finite there" for the collapse boundary, where $q^\star=\ln(y_2)/\kappa=2.9257$ (3.1676 is the $h=1$ baseline). (c) A P4 example carried the fragment "residual … is not assumed:"; (d) "a loss of $-1.375$" printed the signed net benefit as a loss.
- **Root cause.** Qualitative clauses and "there/at the boundary" numbers are not derived from JSON flags or conditional values; the value-set gate accepted the adjacent number because a baseline macro value is a legitimate number.
- **Defence rule.** Generate regime words from the same flags (`binds`, `survives`, `active`) and assert the sentence word agrees with them; when a sentence says "at the boundary / there / at the corner", evaluate the closed form at that boundary and define its own macro (e.g. `QStarCol = ln(y2)/κ` for `h_col`) — never reuse a baseline macro; a sign-bearing phrase ("a loss of X") gets its own positive macro (X = −benefit).

### L-175 · Summary documents (README, Korean summary, research index) are a separate numeric surface: audit their numbers against computed values and pin the corrected labels (clinical-triage-fairness, 2026-12-23)
- **Symptom.** README.md, README.ko.md, manuscript_kr.md and RESEARCH_INDEX.json labelled "$C(t^\star)=3.9035$ (saving 1.0570)" although $Lp-C(t^\star)=1.0965$ and 1.0570 is NB at the constrained $t_o$; the Korean summary wrote the offset as $t_M^\star-\Delta=0.0000$ instead of the raw $-0.2375$ behind $\max\{0,\cdot\}$; "minimum separation" named $\delta_{\max}$ although the condition is $\delta<\delta_{\max}$ (largest admissible spread); "index 3" for 1-based class 3 (0-based index 2); the index said 17-page PDF (18). No gate read README or Korean body numbers — G2 checks only the top status metrics and SHA tokens.
- **Root cause.** Number audits covered main.tex only; the summary documents were transcribed, not derived, and a wrong label can be a legitimate number from another evaluation point.
- **Defence rule.** Add a document gate that scans every numeric token in README.md, README.ko.md and the Korean summary against a pool formatted from the results/verification/bibliography records, derived values and macros (percent forms only from headline derived values, not raw per-seed numbers), plus a required-token list for corrected headline values; mutation negative controls (README 1.5152→2.5152, Korean 7.56%→9.99%) must fail. Name each quantity with its formula and evaluation point ($t^\star$ vs $t_o$), and never keep a boundary name that contradicts the inequality that defines it.

### L-176 · A flag named "active" defined by the same condition the verifier checks is cyclic, and definitional identities must be counted separately from independent-route checks (clinical-triage-fairness, 2026-12-23)
- **Symptom.** `theory.p3_ladder`'s `nurse_active`/`phys_active` were `rho1<rho2` and `rho2<rho3`, and `verify_theory` checked them against the same inequalities — self-confirming and blind to the wrong envelope claim (L-172). Of the 3493 checks summarised as "independent-route", a set compared helpers with their own definitions (`t_opt = max(t*, t_cap)`, `nb = Lp - C(t_opt)`, `sep cost = weighted group optima`, `r01*L = rho1`, `order_valid`).
- **Root cause.** The same expression defined the flag and the expected value; the check total was reported without separating definitional identities.
- **Defence rule.** Name every flag for the quantity it computes (`icer_order_nurse`, `nurse_on_envelope` from the hull) and compare it with an independent route (closed-form max–min condition, winning-interval scan, brute force). Add `Group.identity()` that evaluates and counts definitional checks in a separate `identities` field, report `n_checks = n_identities + n_independent`, and state that split wherever checks are summarised (paper, README, index).

### L-177 · Disjoint-seed-window tests must enumerate auxiliary offset streams, and deterministic records carry input hashes rather than a hard-coded date (clinical-triage-fairness, 2026-12-23)
- **Symptom.** `test_seed_windows_disjoint` checked only the registry windows `(seed, seed+29)`, while P2's second (group-specific) stream used `seed+100000+s` — no overlap in fact, but unguarded by any test; `verify_bib.py` wrote `"checked": "2026-12-23"` as a constant, so a later re-run would still record the old date.
- **Root cause.** The offset stream was added in `experiments.py` but the window test enumerated only registry seeds; the record template carried a hard-coded date.
- **Defence rule.** Enumerate every derived seed stream (`seed + offset + s` for each offset) in the disjointness test and assert `max(base window) < min(aux window)` and pairwise disjointness inside the aux streams. Remove generation-date fields from deterministic records (input content hashes already bind a record to its sources) and say so in the verifier.

### L-178 · A value-in-set number gate and hash/ZIP gates cannot see a reconciled tamper; add a semantic pin layer (math-literal multiset, macro→source bindings, document numbers, direction/inequality pins) (clinical-triage-fairness, 2026-12-23)
- **Symptom.** Round-1 mutation testing of the study found 7 of 10 reconciled tampers undetected (the author re-runs `build_tables.py`, `verify_bib.py`, `build_package.py` after mutating): an unpinned direction phrase (P1(d)), a math-mode literal replaced by another macro's value ($\phi=1.10\to0.4386$), macro re-wiring (`ClTauStar`→`TauOpt`), a derived-indicator denominator change (`RedEq`: `/R_eq`→`/H_tot`), a Korean-summary body number (7.56%→9.99%), a README headline number (1.5152→2.5152) and an unpinned inequality ($\phi<\mathrm{NB}\to\phi>\mathrm{NB}$). The real defects M1 (direction word) and M3 (macro wiring) had passed exactly through this layer; raw tamper detection was 30/30 but mostly via "ZIP/bib hash stale", which vanishes after a normal rebuild.
- **Root cause.** Value-set gates accept any literal equal to *some* macro value; hash gates only signal staleness; table-row binding was tested for two macros; math-mode literals are stripped from the prose-number scan.
- **Defence rule.** Keep four semantic pins, independent of `build_tables`' own claim specs: (a) the multiset of every math-mode numeric literal in main.tex; (b) a macro→source binding for all macros (condition id + field, derived key, param, verif or bib) captured from the audited release, plus a row check for every table-printed field; (c) a document-number audit of README/Korean summary with required-token lists; (d) full-sentence pins for every direction phrase and inequality. Give each pin a mutation negative control in pytest (swap the value, assert the pin fails).

### L-179 · A pin layer's stated coverage is itself a claim: generate the pin inventory from the tests and correct audit documents that say "all" when only a listed set is pinned (clinical-triage-fairness, 2026-12-23)
- **Symptom.** After Round 1 the audit response and checklist said "every direction phrase and inequality in the paper is pinned as a unique literal" and listed P1(d)·P2(e)·P5(d) sentence pins, but the test file pinned only five prose phrases and one P3(d) parse-back: reversing P1(d), P2(e) or P5(d), flipping the P3(b) equivalence brackets or the abstract ICER order, or rewriting the abstract audit-status sentence ("a second-round re-audit is awaited" → "has been passed") all passed every gate. The macro-source counts in the same two documents (316/47/47/5/4, "94 derived") also disagreed with `tests/pins/macro_bindings.json` (318/45/47/5/4 = 419).
- **Root cause.** Coverage was described from memory rather than read off the test inventory; a §-level sentence pin existed for one proposition only, and counts were transcribed. A gate that pins literals cannot itself tell which printed claims are *not* in its pin list.
- **Defence rule.** Treat the coverage sentence in audit documents as a checkable claim: keep the pin list (phrases, parse-back sentences, status sentences) as explicit data in the tests, pin the abstract/limitations status sentence as a unique literal with a mutation control, parse every printed comparative-statics sentence (all five propositions, not only the one the audit named) against finite differences, and regenerate source counts from the pin file (`Counter(source)`) before writing them. Never write "every ... is pinned" unless a test asserts the inventory against the printed statement list; otherwise state the exact pinned set.
- **Also (label observation).** A compact list that mixes evaluation points (here `L=50,200,300: 3.0346,0.2621,2.0690`, where 2.0690 is the constrained $t_o$, not $t^\star$) must label each item's quantity: split the list (`L=300: t*=0, t_o=2.0690`) rather than appending a $t_o$ value to a $t^\star$ list.

### L-180 · A terminology fix is not done until the whole package is searched, including source docstrings; confirm an AST-normalized code hash is unchanged before skipping an expensive re-run (clinical-triage-fairness, 2026-12-23)
- **Symptom.** The m4 fix renamed "minimum separation" to "largest admissible evidence spread" in the manuscript and summaries, but the phrase survived in two `src/theory.py` docstrings (module header and `p5_delta_max`), so the same file contradicted itself.
- **Root cause.** The "old phrase search 0 hits" check ran over documents only, not `src/*.py`; docstrings are invisible to the compiled PDF and to the number gates.
- **Defence rule.** After any terminology correction, search the whole study folder (code, docstrings, tests, docs) for the old phrase and add a test asserting its absence; keep the AST-normalized `code_sha256` as the interlock: a docstring/comment-only edit leaves it unchanged (verify before and after), so a recorded re-run can be skipped honestly and the merged-JSON SHA stays valid. If the normalized hash moves, treat it as a semantic change and re-run.

### L-181 · A pin that recomputes its expected value through the code under test is self-referential; recompute derived-only values from raw records by plain arithmetic and add required tokens for headline values (clinical-triage-fairness, 2026-12-23)
- **Symptom.** `check_macro_bindings` evaluated a `derived` pin by calling `build_tables.derived()` again, so a fully reconciled change of a derivation inside `derived()` (e.g. `QStarCol = ln(y2)/κ → log10(y2)/κ` plus documents, PDF and ZIP rebuild) passed pytest, `check_numbers` and `verify_theory`; and the document gate only checked that each number was somewhere in the value pool, so replacing README's `δ_max = 0.1684` by another pool value `1.2737` passed.
- **Root cause.** The pin source and the value source were the same function (circular); a membership test cannot detect substitution between two legitimate pool values, and only a few headline tokens were required.
- **Defence rule.** For every derived-only macro (no condition field behind it) add a test that recomputes the value from the stored records/constants with an independent code path (pure arithmetic, not the producing function) and compare it with the emitted macro; where a value cannot be independently recomputed, record that as an explicit limitation instead of claiming a pin. Extend the document gate's required-token list with the headline values that were corrected in the previous round (here `0.1684`, `1.2737`) and add substitution negative controls; state in the audit response which values remain protected only by the pool scan.

### L-182 · An optimal-allocation claim compared with an infeasible benchmark is reversed where the constraint binds: define every comparator on the same feasible set and assert the optimum beats it condition by condition (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27's P4 reported water-filling as *worse* than the equal split (`red_eq = -0.244` at B=30 and `-0.417` with a tight class-5 ceiling): the equal split gave each class B/5, which exceeded the class ceiling, so the "benchmark" was not a feasible allocation and the capped optimum lost to it. A first read of the table looked like the KKT solution was wrong.
- **Root cause.** The equal-split comparator was written for the uncapped problem (`R_eq = sum H e^{-gamma B/m}`) and reused after per-class ceilings were added; no check asserted that the comparator is feasible or that the optimum dominates it.
- **Defence rule.** Define every benchmark on the same feasible set as the optimum (here the equal-level split `eps_i = min(cap_i, tau)` with `sum eps_i = B`, tau by bisection), and add a test that the optimizer's residual is no larger than the benchmark's for *every* condition (plus the random-feasible-allocation optimality check). Report a negative "reduction" as a failure of the benchmark definition, not as a result.

### L-183 · A KKT active-set enumeration that checks only the budget equation accepts an infeasible regime: check every complementary-slackness condition of the candidate set before returning it (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** In `p4_waterfill_capped` the "capped-only" branch accepted a candidate whose capped set was `{1,2}` with `sum caps = B`; classes 3-5 had `x_i` far above the implied water level and should have been active, so the allocation was not an optimum (zero effort on the largest-harm classes, residual 64318 against a true 21311).
- **Root cause.** The enumeration loop returned the first candidate set that satisfied the budget identity; the marginal conditions (`x_i e^{-gamma cap_i} >= mu` for capped classes, `x_i <= mu` for inactive ones) were only checked in the active-set branch.
- **Defence rule.** For every candidate active/capped/inactive set evaluate the full KKT system (water level from the budget over the active set, `x_i e^{-gamma eps_i} = mu` active, `x_i e^{-gamma cap_i} >= mu` capped, `x_i <= mu` inactive) and never return a set that fails any of them; add an independent bisection solve and a random-feasible-allocation optimality test in the verifier so an enumeration bug cannot pass silently.

### L-184 · Derived keys and role-named ratios must be namespaced by proposition and computed from identified indices; a tag shared by two propositions or a fixed "last" index silently corrupts them (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Two derived-key bugs in Study 27: (a) the per-condition tag `MixB` was used by both P3 and P4, so the P4 loop overwrote `MixBNActive` with 0 and the P3 macro printed `0` active instruments for a fully active ladder; (b) `ratio_leader_last = x[leader]/x[last]` returned exactly 1.0 at baseline because the identified leader (class 5) happened to be the last index, hiding the role computation.
- **Root cause.** Both keys were built in flat dictionaries from short hand-written tags, and the ratio used a fixed positional index instead of the index chosen by the argmax/min expression.
- **Defence rule.** Namespace derived keys by proposition (`LadMixA` vs `MixA`), assert key uniqueness when building the derived dictionary, and compute every role-named ratio from the identified index (`x[leader]/x[min_index]`) with a test that recomputes it from the identified indices for every condition. Also assert that no role ratio is identically 1 across the baseline.

### L-185 · A comparative-statics sentence must be checked against the parameter list of its own formula, including zero derivatives for parameters the formula does not contain (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27 Proposition 2(f) printed "$\\varepsilon_{\\rm tot}^{\\rm crit}$ and $N_V^{\\rm crit}$ rise in $\\varepsilon_{\\rm tot}$", but $\\varepsilon_{\\rm tot}^{\\rm crit}=\\varepsilon_V^{\\rm safe}(1+(\\pi/(1-\\pi))^{2/3})$ does not contain $\\varepsilon_{\\rm tot}$: at $\\varepsilon_{\\rm tot}=1,2,4,6,8$ it is constant at 1.664940, while $N_V^{\\rm crit}$ moves (262.55 to 234945.58). It rises in $N,\\pi,R^{\\star}$ instead. The verifier's `check_param_signs` list simply had no entry for $\\varepsilon_{\\rm tot}^{\\rm crit}$, so the checklist line "EVERY parameter appearing in a proposition has a finite-difference sign check" was untrue and the wrong sentence passed every gate.
- **Root cause.** Sign checks were added per parameter named in the sentence rather than derived from the formula's signature; a parameter that was absent from the formula was never tested, and a claimed dependence on a non-argument was never refuted.
- **Defence rule.** For each printed comparative-statics claim, enumerate the closed form's full argument list, check the central-difference sign of every argument (expect 0 for a parameter that does not enter the formula), and parse the printed sentence into a `{param: sign}` map that must equal that table (fail on an unnamed or unlisted parameter); add a mutation control flipping one verb. State the checklist scope as the explicit checked list, never "every parameter".

### L-186 · Figure marker coordinates are a semantic layer that byte-equality gates cannot see: export the plotted points from the figure code and pin them to the closed form (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27 Figure 1(a) drew the $n_{\\max}=454$ marker at $(n_{\\max},\\varepsilon_{\\rm used}=1.0627)$ (the loss at the optimum $n^{\\star}=38$) instead of $\\varepsilon(n_{\\max})=3.995$; the dot floated 2.93 below the curve with an arrow to it, and Figure byte-identity/regeneration gates all passed. The same round found a second figure annotation that described a continuous budget as "resetting" when its slope jumps, and a legend box touching a curve shoulder.
- **Root cause.** The figure gate only checks that the PNG equals a fresh `make_figures.py` run; the coordinates inside the script were chosen by hand and never compared with the closed form.
- **Defence rule.** Factor every annotated marker into a helper (e.g. `fig1_markers(res)`) that returns the plotted coordinates, and assert in a test that each coordinate equals the closed form evaluated at the stated regime ($(n_{\\max},\\varepsilon(n_{\\max}))$, $(n^{\\star},\\varepsilon_{\\rm used})$), with a negative control that the wrong y-value is off the curve. After any annotation change regenerate and open the PNG; describe continuity vs slope correctly and do not claim lines the panel only annotates as text.

### L-187 · An algebra step in a proof ("which is the same inequality") must keep the terms it dropped: verify the claimed equivalence with a numeric witness where the two conditions disagree (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27's proof of P5(a) said the slope condition $pL/\\delta>(1-p)W$ and the "beats no audit" condition $(1-p)W\\delta+k<pL$ are "the same inequality". They differ by the fixed audit cost $k$: $p=0.08,L=200,W=60,k=5,\\delta=0.2$ satisfies the slope condition ($80>55.2$) but the audit costs $16.04>pL=16$. The proposition's final condition $\\delta<\\delta_{\\max}(k)$ and $k<pL$ was right; only the proof sentence was wrong, the same way as the T2 gap condition arithmetic slip (L-131).
- **Root cause.** Proof prose compressed two different comparisons into "the same inequality"; no check evaluates the intermediate conditions of a proof, because numbers only enter the theorem.
- **Defence rule.** When a proof claims two inequalities are equivalent, write both with every term and check the implication direction term by term (here $(1-p)W\\delta+k<pL\\implies(1-p)W\\delta<pL$ only since $k>0$); add a numeric witness where the weaker condition holds and the stronger fails to the verifier or a test, and pin the corrected sentence. Also state the domain on which a comparative-statics sign holds (positive boundary) rather than assuming it.

### L-188 · A comparator that ignores the constraints is not a benchmark: label it uncapped per condition, count and pin its constraint violations, and flag conditions where the infeasible rule beats the feasible optimum (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27 P4 compared capped water-filling with a harm-proportional rule $\\varepsilon_i\\propto H_i$ and a risk-first rule that ignore the per-class ceilings. They violate a ceiling in 13/17 and 16/17 conditions (both at the baseline: proportional gives class 5 $6.80>4.5$, risk-first gives it $20>4.5$), and in 4 conditions (B30, gam02, flatn, cap5_2) the infeasible proportional residual is below the feasible water-filling residual — so the printed comparison reverses without a caveat. This extends L-182 (where the equal-split comparator itself was infeasible).
- **Root cause.** A rule was written for the uncapped problem and kept as a "benchmark" after ceilings were added; only the feasible equal-level split was checked for feasibility.
- **Defence rule.** For every comparator state whether it respects the constraints; if not, call it an uncapped reference rule in the proposition, baseline sentence, table caption (per-row violation marker plus counts) and summaries, expose the violation counts and the reversed-comparison count as macros from the results, pin the violating condition list in a test, and assert the feasible optimum dominates the feasible benchmark in every condition.

### L-189 · A regime-dependent table column must print the regime object (not the unconstrained formula beside the constrained value), and a mixed-scale deviation table needs a relative column (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** (a) Study 27's P1 table printed the unconstrained $\\varepsilon^{\\star}=1.0730$ in the `epsT1` row ($\\varepsilon_{\\rm tot}=1.0<1.0730$, cap binds) next to the constrained welfare $W^{\\star}=W(1.0)=2.2164$ (where $W(1.0730)=2.2279$). (b) The simulation summary put absolute deviations of different scales in one column (P1 $0.35811$ on MSE 125 = 0.29%; P4 $1316.68$ on $R_{\\rm wf}=89647.7$ = 1.47%), inviting a false reading that P4 was far worse.
- **Root cause.** A table column reused the interior closed form in a row where the cap binds (cf. L-165), and a deviation column had no scale-free companion.
- **Defence rule.** Print the regime's own object in the column ($\\varepsilon_o=\\min\\{\\varepsilon^{\\star},\\varepsilon_{\\rm tot}\\}$ with a caption definition) and test that a capped row does not contain the interior value; add a relative-deviation column computed as the absolute maximum divided by the closed form where that maximum occurs, and state in the text that absolute deviations span scales.

### L-190 · A PDF value check cannot see two macros swapped: pin macro names in the sentences where they occur, and pin label=value pairs in the summary documents (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27's Round 1 reconciled tampers swapped $\\varepsilon^{\\star}\\leftrightarrow n^{\\star}$ macros in a P1 example (C01) and $\\varepsilon_V^{\\star}\\leftrightarrow\\varepsilon_V^{\\rm safe}$ in the abstract (C28); both values existed in the PDF so the macro-value gate passed. Separately, swapping $\\delta_{\\max}$ and $\\delta_{\\rm sw}$ in README/Korean summary (C05), reversing a Korean conclusion direction word (C17), or weakening "if and only if" to "if" / "feasible" to "infeasible" (C15, C16), or flipping "cap binds iff $\\varepsilon_{\\rm tot}<\\varepsilon^{\\star}$" (C09), all passed because the tokens were absent from any unique pin.
- **Root cause.** Value-based gates check membership, not binding; sentence pins existed for only a handful of phrases from the previous round, and document pins checked single tokens only.
- **Defence rule.** Keep a sentence-level pin list in `check_numbers.py` whose literals contain the macro NAMES and condition words (abstract headline macros, example wiring, "if and only if", inequalities), require each literal to occur exactly once, and add a mutation negative control that swaps a macro name or flips a word and expects the matching pin to fail. In documents pin full label=value phrases (headline rows, Korean conclusion clauses and direction words) built from the derived records, in addition to the numeric token pool.

### L-191 · A math-literal multiset pin is refreshable by the same edit: bind example literals to the condition id and field they exemplify (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27 Round 1 tamper C29 changed $\\delta=10^{-2}$ to $10^{-1}$ in math mode and updated `tests/pins/math_literals.json`; the multiset pin passed. The literal was an input parameter of an example batch (p5_delta005/025/...), but nothing tied it to that condition.
- **Root cause.** A multiset of literals has no meaning attached; refreshing the pin removes the only evidence.
- **Defence rule.** Pair each meaningful example literal with the condition id and hyper-parameter field it is drawn from and the macro that prints that condition's outcome (e.g. `$\\delta=0.25$ is declined ... \\DpPfiveDeltaTwentyfiveWorth$` ↔ `p5_delta025.delta=0.25`, `worth=0`), assert in a test that the literal appears once, equals the stored hyper value and that the macro equals the stored field; add a mutation control that changes the literal to a value no condition carries.

### L-192 · A content hash recomputed from the payload cannot defend stored data against a reconciled edit: replay one condition per group and check merged-vs-part consistency (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27 Round 1 tamper C27 edited the measured payload of a part file, recomputed `part_sha256`, re-merged, rebuilt tables/PDF/ZIP — every gate passed because the hash is derived from the same payload. The only defence was an independent full re-execution (`--force` twice, 104/104 parts byte-identical).
- **Root cause.** Integrity hashes computed by the same script from mutable data are self-referential; no test re-executes the simulator or cross-checks the merged JSON against its parts.
- **Defence rule.** Treat `--force`+byte-compare as the integrity gate for results and state it in the audit; additionally add a pytest replay of one condition per proposition (exact equality of the stored `meas` payload) and assert every merged condition equals its part file's `meas`, `theory` and `hyper`, so a tamper of either file is caught cheaply without a full re-run.

### L-193 · State pin-source coverage as counts and bind headline macros to condition fields; recompute derived-only values with plain arithmetic instead of calling the generator (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27's macro binding pin had 462 entries (432 derived, 30 param, zero condition-field) so a reconciled edit inside `build_tables.derived()` (e.g. RedEq denominator /R_eq → /H_tot plus documents and PDF) passed every gate, and the checklist's "462 macro→source bindings" overstated independence (extends L-181).
- **Root cause.** Pin source was the same `derived()` function that produced the macro, and coverage was described from memory instead of counted from the pin file.
- **Defence rule.** Bind core headline macros (eps*, epsV*, eps_safe, eps_tot_crit, n_max, delta_max, delta_sw, q*, h_col, RedEq, mu, …) to condition id + field (`cond:`) captured from the results JSON; for derived-only values recompute from raw records with plain arithmetic/bisection in a test (no call to the producing helper); report the exact `Counter(source)` counts in audit documents and have a test assert the counts; add a `cond` swap negative control.

### L-194 · A pin layer is only as honest as the printed condition words around it: verify the semantic flag behind "feasible", "if and only if", "binds" against the stored result (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** In Study 27 Round 1 tampers C15 (P2 baseline "the floor is feasible"→"infeasible") and C16 (P2(c) "if and only if"→"if") passed: the stored `feasible` flag was 1 and the equivalence was derived, but no gate compared the printed word with the flag. A table caption also claimed lines that were only text annotations in the panel (m8).
- **Root cause.** Condition words and captions were written once in prose; numeric/pin gates check tokens, not whether a quoted regime word matches the record's boolean or whether a caption describes what is drawn.
- **Defence rule.** For every "feasible/infeasible", "binds/is slack", "if and only if", "declined/accepted" sentence, pin the full phrase and assert it agrees with the stored boolean/regime field for the named condition; make captions describe the panel truthfully ("annotated in the panel" instead of "plots the boundaries") or draw what the caption claims.


### L-195 · An unclosed LaTeX group or parenthesis in body prose silently restyles the rest of the paper: gate brace balance and the rendered body font size per page, and treat cited page counts as measurements (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27's §4 paragraph opened `{\small\texttt{\DpResShaFull}` and never closed the group or the parenthesis. The PDF printed a missing `)`, and because the `\small` declaration stayed in force to the end of the document, pp. 12–17 (about 8,000 characters) were typeset at 8.97 pt instead of the 9.96 pt body size; the page count was 17 instead of 18. Every numeric, prose and figure gate passed (the text was identical, only its size and one bracket changed), and Round 1 missed it.
- **Root cause.** LaTeX does not error on an unclosed group that reaches the end of the document; the gates compared numbers and strings, never the layout, and the page count quoted in the audit documents had been copied from an earlier build.
- **Defence rule.** In any LaTeX gate script, assert balanced `{`/`}` in the source, check the compiled PDF for the expected page count, and read the dominant body font size per page from the PDF text spans (a page whose main text is below the body size fails). A page count or layout figure quoted in README/checklists is a measurement: re-measure it after any content edit and regenerate every citation; pin the cited count in a test that reads the PDF.

### L-196 · A legend placed by eye can still cover a curve: measure the rendered legend box against the plotted points, and place it outside the axes when in doubt (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27 fig2(a) had its legend moved to `upper right, bbox_to_anchor=(1.0, 0.90)` after a first overlap report; the legend bottom still crossed the minority adaptive curve and the equal-split dashed curve passed through its border. The byte-equality figure gate and a "visually checked" note both passed, and the audit record said "no overlap".
- **Root cause.** Legend placement was chosen from a quick look at the saved PNG, not measured; a figure gate that only checks the PNG equals a fresh regeneration cannot see semantic overlap, and the written claim was not re-checked after the move.
- **Defence rule.** After drawing, compute the legend window extent and the axes box in display coordinates and count plotted vertices that fall inside the legend box (a helper such as `fig2_legend_clearance`, pinned by a test: 0 points inside). Prefer placing the legend outside the axes (below/above with `bbox_to_anchor`), which makes overlap structurally impossible; after any annotation change reopen the PNG and describe what the panel actually shows.

### L-197 · A table gate that checks only the baseline row leaves every other row of every generated table unpinned: recompute all rows from the stored records in the test and pin the row digests (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27's five generated tables had only their `base` row compared with a macro; edited non-base cells were undetected in 5/5 reconciled tampers (e.g. `rho0002` n_max 2274→2275, `B30` residual 4373.29→4374.29) because the regeneration gate compares the table with the generator, not the generator with the data.
- **Root cause.** Row checks were written for the headline condition only, and the "table 9/9" regeneration check is self-consistent with any generator edit.
- **Defence rule.** In the test, rebuild every row and every cell of each generated table from the raw results JSON (same formatting, plain code independent of the generator) and compare the full row list; additionally pin a per-table row digest file that must be updated deliberately. Add one negative control per table that edits a non-base cell and requires the comparison to fail.

### L-198 · A table caption's limiting clause and its per-row flag marks are part of the table's meaning: pin the clause as a unique literal and derive every row's marks from the recomputed sets (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27's P4 caption sentence "which ignore the per-class ceilings and are not feasible allocations" could be reversed to "account for … are feasible" without failing any gate (N5), and removing the `$^\ast$` mark from one row (`B30`) kept the caption count at 13 and passed because only the base and nocap rows were checked (N6).
- **Root cause.** Captions and row marks were treated as decoration, although they carry the paper's only constraint caveat; the existing test recomputed the violation sets but compared them with only two sampled rows.
- **Defence rule.** Pin the limiting clause (and the counts built from the records) as a once-occurring literal with a word-swap negative control; for every row of every condition, parse the flag/mark cells and compare them with the violation set recomputed from the stored fields, plus a negative control that removes one row's mark.

### L-199 · Example-literal binding must cover every proposition, not only the one just fixed: enumerate every printed "parameter=literal → macro" phrase and bind it to the condition, hyper field and theory field (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** After Study 27 bound the P5 example literals (Round 1, C29 partially closed), the same tamper still worked for P1–P4: changing `$\delta=10^{-2}$ gives $\DpPoneDelBigNMax$` to `$10^{-1}$` and refreshing `math_literals.json` passed every gate because the multiset pin has no meaning attached to a literal.
- **Root cause.** The binding test was written for the proposition whose tamper had been found, not for all example sentences of the same shape; the remaining propositions kept only the refreshable multiset pin.
- **Defence rule.** Build a curated case list covering every proposition: (exact flattened phrase, condition id, hyper field, macro, theory field, format); assert the phrase occurs exactly once, parse the literal from the phrase and require it to equal the stored hyper value, and require the macro to equal the formatted stored theory value. Add a negative control per proposition and state the coverage count.

### L-200 · Round-2 closing records are part of the audit trail: correct every overstated claim in place, keep the before/after evidence visible, and document residual limits as limits (dp-budget-minority-protection, 2026-12-24)
- **Symptom.** Study 27's Round 1 fix record stated "legend · annotation · curve non-overlap — visually checked" while the legend actually overlapped; when Round 2 flagged it (R2-N2), the record also had six stale page citations (17 pages) and a pending-status line that no longer matched the re-audit result.
- **Root cause.** A fix record written at the time of the fix was never revisited after a later round showed the claim to be false, and closing a round leaves status strings in several documents (README en/ko, Korean summary, checklist, index) that drift apart.
- **Defence rule.** When a later round disproves a written claim, do not silently rewrite it: append the correction in place (what was claimed, why it was wrong, what replaced it) and keep the original evidence. Synchronise every status string and measured number (page count, test count, hash) across all documents and the index from the measured values, and list residual limits (for example a replay test that samples 5 of 104 conditions) as documented limits with their defence layers, never as closed defects.
### L-201 · A spline basis must satisfy its boundary identities: test linearity beyond the outer knots and a hand-computed basis value, because a swapped tail coefficient still fits and returns plausible slopes (global-amr-intervention-empirical, 2026-12-24)
- **Symptom.** The restricted cubic spline helper used in Study 28 swapped the two tail coefficients relative to Harrell's formula. The fitted "spline" curves and quartile slopes looked plausible (wide bands, smooth curves) and every number, table and PDF gate passed; only a unit test that checked the second difference beyond the last knot and a hand-computed three-knot basis value exposed it. Re-running the corrected spline changed several slopes and one significance statement.
- **Root cause.** The basis was written from memory, the analysis only ever compared estimates against its own helper, and no test evaluated the defining identity (linear before the first and after the last knot) or an independently computed basis.
- **Defence rule.** For any spline/basis implementation add unit tests that (a) compare the basis with a hand-written closed form at the knots, (b) assert an exactly zero second difference beyond the last knot and before the first, (c) recompute one fitted slope in the analysis tests without importing the helper. When the basis changes, regenerate analysis, tables and PDF in the same run and re-check any prose direction/significance statement.

### L-202 · A LaTeX `\multicolumn` p-cell that wraps breaks the following `\\ \bottomrule` with "Misplaced \noalign": keep long table notes outside the tabular and treat engine warnings as release blockers (global-amr-intervention-empirical, 2026-12-24)
- **Symptom.** Footnote rows written as `\multicolumn{6}{@{}p{14.2cm}@{}}{\footnotesize ...} \\` compiled for short notes and failed with "Misplaced \noalign" at the following `\bottomrule` once the cell wrapped to a second line inside a table float.
- **Root cause.** A booktabs rule directly after a wrapped multicolumn p-cell row whose row terminator is `\\`.
- **Defence rule.** Emit long table notes as `\par\smallskip\begin{minipage}{\linewidth}\footnotesize ...\end{minipage}` after `\end{tabular}` (or use `\tabularnewline` for the row), compile with the real engine, and fail the build on any warning or error line. Also check Overfull/Underfull boxes table by table: narrow p-columns need `>{\raggedright\arraybackslash}p{...}`.

### L-203 · LaTeX control sequences are letters only: a digit-bearing results macro silently becomes another command and halts the build; map digits to words in one shared helper used by emitter and auditor (global-amr-intervention-empirical, 2026-12-24)
- **Symptom.** `\newcommand{\AmY2024N}{91}` produced "Missing \begin{document}" because TeX reads `\AmY` followed by text "2024N"; 91 macros (Q1–Q4, P75, W3, Y24…) were affected.
- **Root cause.** Macro names were built programmatically with digits and assumed to be valid control words.
- **Defence rule.** Apply one `latex_name()` mapping (0→Zero … 9→Nine) when emitting `\newcommand` and reuse the same mapping (as a reverse lookup) when collecting macro uses from main.tex; the auditor then reports "undefined macro" for any unmapped use instead of letting TeX mangle the name.

### L-204 · In a surveillance-gap study, country-count and population-weighted coverage answer different questions; report both, and never let enrolment stand in for reporting (global-amr-intervention-empirical, 2026-12-24)
- **Symptom.** Country counts suggested low-income economies were well covered by GLASS AMR (64.0%) and high-income economies less so (45.4%), while population weighting showed 30.6% of the world population (2.49 billion people) in non-reporting economies, 55.0% in upper-middle income (China, Mexico) — and WHO enrolment (59.0% of economies) exceeded actual reporting (50.7%).
- **Root cause.** A single coverage metric hides selection; enrolment status is self-reported and is not the same as a numeric observation in the data series.
- **Defence rule.** Report country-count and population-weighted coverage side by side by income group and region, audit the flow from enrolment to an actual numeric observation, and name the largest non-reporting economies and the population they carry.

### L-205 · Conditioning a cross-country association on income and health spending can reverse its sign: show the unadjusted gradient and the conditional coefficient together, disclose VIF, and label scenarios as associations (global-amr-intervention-empirical, 2026-12-24)
- **Symptom.** WASH and vaccination associations with E. coli resistance were strongly negative unadjusted (-12.7 pp per SD) but near zero or positive after control (+2.2 pp), with variance inflation 9.8 and 8.1 on the two macro controls; the WASH scenario was -26.7 pp marginal versus +4.7 pp adjusted.
- **Root cause.** Income is shared by the predictor and the outcome; the adjusted coefficient answers a narrow "same income, same spending" question and an unadjusted scenario silently attributes the whole income gradient to the predictor.
- **Defence rule.** Present bivariate and adjusted coefficients side by side, report VIF for the focal predictor and each control, re-estimate without one of the collinear controls, and state explicitly that scenario magnitudes are observational associations, not causal effects.

### L-206 · Prose-number and font-size gates need the right units: whitelist calendar years and math environments in the prose scan, and measure font size per line (largest span), not per raw span (global-amr-intervention-empirical, 2026-12-24)
- **Symptom.** Year ranges, "per 1,000", "75th percentile" and math sub/superscript spans were flagged by the prose/font gates; a span-level minimum found 5 pt sub-subscripts on pages whose body text was 10 pt.
- **Root cause.** The scans treated raw tokens and spans as prose.
- **Defence rule.** Allow single digits and four-digit years 1900–2100, strip `$...$` and float environments before scanning; in the PDF check take the largest span per line as the line size, flag lines/pages whose dominant size falls below body size, and keep a recorded page-count constant checked on every run.

### L-207 · Summary-document numbers need the same results-pool gate as the manuscript, plus record-level sentence binding: a wrong value that exists elsewhere in the results still passes a membership check (global-amr-intervention-empirical, 2026-12-24)
- **Symptom.** Study 28 M1: the Korean summary §4.7 carried four stale spline scenario estimates (12 numbers) from an earlier run; the number audit scanned only main.tex, and the Korean summary only 12 top status tokens, so all 12 passed. Seven of the 12 also occurred somewhere else in the results at 1–2 decimals, so a pure value-membership gate caught only 5 of 12.
- **Root cause.** The number gate covered the macro-driven English manuscript only; the summary document was treated as prose, and a pool of results values has collisions when it is used without context.
- **Defence rule.** Scan every decimal token of each summary document against the formatted pool of all results/literature leaves (1–3 decimals and rescaled variants), and additionally bind each headline scenario/sensitivity sentence to its exact stored record string (estimate plus CI) with a mutation control that reintroduces the stale value and requires the test to fail.

### L-208 · "X of N estimates exclude zero" and direction phrases must be recomputed from the stored confidence intervals, not written by eye (global-amr-intervention-empirical, 2026-12-24)
- **Symptom.** Study 28 M2: the MRSA sensitivity paragraph listed 11 coefficients as "outside zero, mostly in directions that do not support a protective role of WASH", but 5 of the 11 had 95% CIs including zero, and 4 of the 6 true exclusions were negative (the protective direction).
- **Root cause.** The paragraph was summarised from point estimates during writing; no gate compared the significance and direction words with the stored ci_low, ci_high and estimate.
- **Defence rule.** Recompute the exclusion partition and direction counts from the stored CIs in a test (11 listed, 6 excluding zero = 4 negative + 2 positive, 5 including zero), pin the count words ("six", "four", "two", "five") with word-swap negative controls, and delete any hand-written directional characterisation the data do not support.

### L-209 · A missing-indicator model does not guarantee the complete-case sign: assert sign agreement per outcome × predictor and state sign flips explicitly (global-amr-intervention-empirical, 2026-12-24)
- **Symptom.** Study 28 M4: the text claimed the missing-indicator models "recover the complete-case signs for handwashing"; for MRSA handwashing the complete-case estimate was −3.43 and the indicator estimate +0.89 (a sign flip, both intervals including zero), while E. coli handwashing and the three-component composite in both outcomes kept their signs.
- **Root cause.** Sign agreement was checked for the one pair cited first and generalised into a blanket sentence without a per-cell test.
- **Defence rule.** In tests, assert (complete case > 0) == (missing-indicator > 0) for every outcome × predictor pair that the text names, print sign changes with both estimates and CIs, pin the "flips from negative to positive" wording with a negative control, and never write "recovers the sign" without the per-cell check.

### L-210 · A curve or confidence-band figure's axis must cover the observed points too, not just the band (global-amr-intervention-empirical, 2026-12-24)
- **Symptom.** Study 28 M3: Figure 3 set its y-limits from the spline CI band alone and clipped 59, 51, 36 and 40 of 100 observed countries per panel (high-resistance countries off screen), while the caption claimed "Points are countries" and every byte-equality gate passed.
- **Root cause.** Axis limits were computed from the curve bounds as a convenience; no gate compared the axis against the observed regression points, and byte equality cannot see clipping.
- **Defence rule.** Compute limits from the union of the CI band and the observed points in an exported helper, assert in a test that zero observed points fall outside the axis with a negative control that band-only limits clip many points, and reopen every regenerated PNG after changing limits or annotations.

### L-211 · Parameters that regenerate into every output (hinge knots) need an independent quantile pin, and causal verbs need a lint with negation exceptions (global-amr-intervention-empirical, 2026-12-24)
- **Symptom.** Study 28 A05: changing the hinge knot from the median (q[2]) to the 75th percentile (q[3]) and rebuilding everything passed every gate because tables, macros and figures regenerate from the same value. A03: replacing "corresponds to" with "causes an increase of" in the Abstract also passed because no gate checked causal vocabulary; A02 direction phrases outside four fixed pins could be flipped the same way.
- **Root cause.** Regeneration checks self-consistency, not the definition of a parameter, and narrative claims (direction, causation) lived in prose outside numeric gates.
- **Defence rule.** Test every data-dependent knot against its defining quantile recomputed from the processed CSV (knot == np.quantile(x, 0.5)) and recompute hinge slopes by hand, with a negative control that the 75th percentile differs. Add a causal-language lint to check_numbers for both the manuscript and the Korean summary (causes an increase, reduces resistance, causal effect, leads to a … change; Korean equivalents) that allows sentences carrying a negation (not, cannot, 아님, 않), and pin direction phrases beyond the original list with swap controls.

### L-212 · A pool-membership number gate does not bind a printed number: bind every numeric section of a summary document to its stored record and test with same-pool substitutions (global-amr-intervention-empirical, 2026-24)
- **Symptom.** Study 28 Round 2 (R2-N3, T08): the Korean summary's decimal gate checked only membership in a pool of 9,834 result tokens, so swapping §4.5 `+9.08 [0.73, 17.43]` for `+9.86 [0.73, 17.43]` (both pool members) passed both gates; only the headline scenario sentences were bound to records.
- **Root cause.** Record-level sentence binding had been added for the section a previous audit flagged (§4.7), not for all sections that print results.
- **Defence rule.** For every summary section that reports estimates or descriptive statistics, rebuild the printed phrase (value, CI, n, one-decimal bounds) from the results JSON and require exact presence, and use a *same-pool* substitution as the mutation control — one that the membership gate alone passes and the binding rejects.

### L-213 · A causal-language lint that enumerates phrases is bypassed by verb synonyms: match general verb + outcome patterns with sentence-level negation exceptions and pin every prose sign assertion (global-amr-intervention-empirical, 2026-24)
- **Symptom.** Study 28 Round 2 (R2-N4/N5, T09/T10): "raises resistance by", "brings down resistance", "curbs antimicrobial resistance" and reversed direction sentences such as "large and negative for WASH … positive for consumption" passed because the lint listed specific phrases and the direction pins covered only nine fixed phrases.
- **Root cause.** Enumerated lexicons only guard the wording seen when they were written, and pinning a few sentences does not cover the sign claims in the Abstract, the sections and the Conclusion.
- **Defence rule.** Lint a general verb + outcome pattern (raise/increase/drive/curb/bring down/reduce … resistance|AMR) in both the manuscript and the summary, keep the sentence-level negation exception, and add a word-swap pin plus a stored-sign assertion for every prose sentence that states a direction (Abstract findings, section openings, conclusion).

### L-214 · In a piecewise-linear hinge model `[x - k, max(x - k, 0)]` the slope above the knot is b1 + b2 (with a delta-method CI), not the coefficient on the hinge term (global-aging-fiscal-sustainability, 2026-12-24)
- **Symptom.** A hinge table printed the coefficient on `max(x - k, 0)` as the "slope above the knot". For health spending on old-age dependency the true slope above the median was +0.18 while the printed value was -0.00 (the *change* in slope), flatly contradicting the spline quartile slopes (+0.18 in the top quartile) in the same table.
- **Root cause.** With the design `[1, x - k, max(x - k, 0), controls]`, the derivative above the knot is b1 + b2; b2 alone is the change in slope at the knot. Because both tables and macros regenerate from the same stored field, self-consistency gates cannot see it.
- **Defence rule.** Store `slope_below = b1`, `slope_change = b2` and `slope_above = b1 + b2` (CI by linear combination `c = e1 + e2`), name the three fields unambiguously in the emitted table note, and in tests recompute all three by hand from the processed CSV and assert `slope_above == slope_below + slope_change` with a negative control that the change differs from the total.

### L-215 · Pick the cross-section reference year from the vintage that is actually populated across sources; a sparse latest year silently shrinks every complete-case model (global-aging-fiscal-sustainability, 2026-12-24)
- **Symptom.** At download the World Bank health-spending series had a 2024 value for only 22 of 217 economies but 2023 values for 193. A 2024-referenced cross-section would have thrown away most of the health, public-share and out-of-pocket sample while the demographic series looked complete.
- **Root cause.** "Latest available year" differs by series and by data vintage; fixing the reference year as the calendar maximum of the panel is a convenience that hides source-specific publication lags.
- **Defence rule.** Before fixing the cross-section year, tabulate per-series coverage for the candidate years and choose the latest year in which the headline series are broadly populated; state the year and the excluded sparse vintage in the Data section, keep the panel on the full grid, and add a data test that pins the chosen year's complete-case counts (n per outcome) so a silent re-download that changes coverage fails loudly.

### L-216 · A figure's derived quantity must carry the units of the stored coefficient: standardise by the outcome SD only, and pin the plot coordinates (global-aging-fiscal-sustainability, 2026-12-24)
- **Symptom.** Round 1 M1: Figure 6 drew panel estimates as `estimate * pooled_sd / y_sd`, about 8.5 times too large (government debt +3.52 instead of +0.41 SD of outcome per 1 pooled SD of dependency) while the axis label and caption said "per 1 pooled SD". Tables and prose carried the right values, so every numeric gate passed.
- **Root cause.** The stored `panel_fe` estimate is already per 1 pooled SD of the predictor; the plotting code applied a second scaling as if it were a per-point coefficient. Gates compared text with results, not figure coordinates with results.
- **Defence rule.** Export the plot-coordinate transform as a helper and test it against the stored value (`estimate / y_sd`) with a negative control that the pre-fix `estimate * pooled_sd / y_sd` differs; make the axis label and caption state the unit, and reopen the regenerated PNG.

### L-217 · Hash and rerun gates cannot see a coherently regenerated processed table: re-derive it from raw inside the audit gate (global-aging-fiscal-sustainability, 2026-12-24)
- **Symptom.** Adversarial C3 changed one cell of `cross_section.csv` (Korea health spending +1.0) and regenerated analysis, tables, PDF and ZIP; manifest hashes, regeneration byte-identity, pytest and the number audit all passed.
- **Root cause.** Provenance checks compared raw files with their manifest and checked row counts; nothing compared the processed CSVs with the raw values they were derived from.
- **Defence rule.** Implement raw-to-processed re-derivation (documented rules only, without importing the build script) as an audit gate and a test, with negative controls on a tampered processed cell and a tampered raw cell.

### L-218 · "Every macro is used and present in the PDF" does not bind a macro to its sentence: add macro-context and prose-literal context pins (global-aging-fiscal-sustainability, 2026-12-24)
- **Symptom.** Adversarial C8 swapped `\AgHeAdj` (1.88) for `\AgGhAdj` (1.32) with its confidence-interval macros in one sentence, and C10 changed "p-value just below 0.05" to 0.10 (a value that exists elsewhere in the results); usage, PDF-presence and value-pool gates all passed.
- **Root cause.** Numeric gates checked membership and existence, not which number belongs to which claim; a wrong macro that is still used elsewhere passes the unused-macro check.
- **Defence rule.** Map macro families to required outcome keywords, require the first-occurrence order of macro families to equal the keyword order in multi-outcome sentences (with swap negative controls), require lever-by-outcome macros to name both lever and outcome, and pin prose literals by phrase.

### L-219 · Threshold counts must be computed with the same threshold as the claim: "more than two years old for N economies" is not n_with_lag_gt_0 (global-aging-fiscal-sustainability, 2026-12-24)
- **Symptom.** Round 1 M2 printed 44 economies with a tax-revenue lag "more than two years" (44 is the count with lag > 0; lag > 2 is 26).
- **Root cause.** The macro was bound to the nearest headline count and no test recomputed the count under the threshold the sentence states.
- **Defence rule.** Store counts per threshold in the inventory, bind the claim to the field with the matching threshold, and recompute the count from the processed CSV in a test with the neighbouring count as a negative control.

### L-220 · Projection qualifiers are claim content: post-reference years and projected values must say "projected" in the same sentence, and table notes are checked too (global-aging-fiscal-sustainability, 2026-12-24)
- **Symptom.** Adversarial C7 turned "is projected to pass 20% in 2025" into "passed 20% in 2025" and every gate still passed.
- **Root cause.** The forecast status of a printed number lived only in prose words that no test inspected.
- **Defence rule.** Lint prose sentences (after stripping citations and float bodies, keeping captions) for years after the reference year or projection-bearing macros without "project/projection", pin the qualifier phrases with word-swap negative controls, and check the transition-table notes and `$^{p}$` markers.

### L-221 · Causal-language lints must allow modifiers between verb and outcome and scope negation to the same clause (global-aging-fiscal-sustainability, 2026-12-24)
- **Symptom.** Adversarial C4 inserted "Higher old-age dependency raises current health spending by 1.88 pp": the verb pattern skipped the adjective "current", and an "associations" in another clause of the same sentence exempted the verb.
- **Root cause.** The pattern enumerated a few filler words and the negation exception searched the whole sentence.
- **Defence rule.** Allow up to four modifier words between verb and outcome (excluding prepositional continuations and "pp lower"/"indicate lower" magnitude and caption prose), split clauses at sentence ends, semicolons and contrastive conjunctions before applying the negation exception, and test both miss cases as negative controls.

### L-222 · A causal-language negation exception must prefix-scope to the matched verb phrase: an unrelated "cannot" later in the clause still exempts the verb (global-aging-fiscal-sustainability, 2026-12-24)
- **Symptom.** Round 2 n-m2: "fewer births today raise dependency with a lag of decades that a cross-section cannot capture" passed the clause-scoped lint because the negation "cannot" (attached to "capture") sat in the same clause as "raise".
- **Root cause.** The exception searched the whole clause in both directions, so any negation or qualifier anywhere in the clause — even one belonging to a different predicate — exempted the causal verb.
- **Defence rule.** For English, search for the negation/qualification only in the clause text up to the end of the matched verb phrase (prefix scope); keep clause scope only where the language places the qualifier after the verb (Korean 주장·연관). Rephrase the sentence to a non-causal verb as well, and pin the pre-fix sentence as a positive control in the regression test while checking that qualified sentences still pass.

### L-223 · A data "blind spot" can be income-polarised by reporting design, and a threshold trained in early years may not transport: report missingness by series × income group and report sensitivity/specificity alongside AUROC (sovereign-debt-fiscal-distress, 2026-12-24)
- **Symptom.** External debt was present for only 122 of 217 economies and the headline four-series coverage was 3.5% among high-income economies against 52.0% among low-income ones — not because poor-country data are complete or rich-country finances unmeasured, but because the International Debt Statistics do not report external debt for most advanced economies. Separately, the early-warning logistic model's training-period Youden threshold gave test-period specificity 0.224 and false-alarm rate 0.776 for debt surges while AUROC stayed 0.551.
- **Root cause.** Missingness follows who reports to which creditor system, not only state capacity; and a threshold calibrated on an 18%-event training period does not transport to a 30%-event test period even when the ranking (AUROC) is reported honestly.
- **Defence rule.** Break coverage down by series × income group and by series × region, report country-count and population-weighted coverage side by side, and name which series drives each missing pattern. In time-split early-warning evaluations, report sensitivity, specificity and false-alarm rate at the trained threshold next to AUROC, plus a rolling-origin pooled AUROC and a non-overlapping-window check, and never summarise an event as "predictable" from AUROC alone.

### L-224 · A numeric JSON null check written as truthiness drops legitimate zeros: test `is None`, not `not value`, and pin a known raw zero through the processed table (sovereign-debt-fiscal-distress, 2026-12-25)
- **Symptom.** `build_data.py` used `if not iso or not r.get("value"): continue`; World Bank 0.0 records (299 country-years: short-term debt share 105, short-term USD 91, short-term/reserves 63, education share 22, trade 12, growth 5, education/GDP 1) vanished as missing. Coverage table, descriptives and extended early-warning models were wrong, yet manifest hashes, deterministic rerun, number audit and pytest all passed because every stage regenerated from the same truncated table.
- **Root cause.** Missingness was checked with Python truthiness on a float; 0.0 is a valid share or flow (e.g. no short-term external debt in 2023), and a 0 is falsy.
- **Defence rule.** Treat a parsed numeric value as missing only when `is None` (or non-finite). Compare re-derived raw→processed cells with the same `is not None` semantics, and add a data test asserting a known raw 0.0 survives into the panel and cross-section, with a negative control that turning a processed zero into missing fails the re-derivation gate.

### L-225 · A coefficient macro routed by feature-set membership quotes the wrong model when a feature sits in both a core and a nested extended model: emit per-model macro families and pin sentence/table-row macro families (sovereign-debt-fiscal-distress, 2026-12-25)
- **Symptom.** The "standardised coefficients of the extended models" paragraph cited 1.03/−0.57/1.15/0.25, which were core coefficients: the table builder chose `core` or `extended` by whether the feature belonged to the core set, not by the model the sentence described. Separately, swapping two predictor rows' macro cells in a table left the used-macro set unchanged and passed every number gate.
- **Root cause.** Macro emission was keyed to feature membership only, and gates checked value↔claim binding and the global usage set, not which model, sentence or table row owns a macro.
- **Defence rule.** Emit distinct macro families per model variant (e.g. `…CoreCoef…` / `…ExtCoef…`) so an extended paragraph can only cite extended paths. Add semantic pins to the number gate: ordered macro-name checks per key sentence and per table row (label ↔ macro prefix and suffix order), with negative controls that swap macros inside a sentence or table row without changing the usage set.

### L-226 · Sensitivity statements must compare like with like, and superlatives ("largest", "maximum") must be computed from the stored table rather than written from a subset (sovereign-debt-fiscal-distress, 2026-12-25)
- **Symptom.** The education–debt "fragility" sentence compared a per-SD coefficient (−0.232) with an extreme-excluded per-unit coefficient (−0.009); on one scale the association actually strengthens when the outlier is dropped (−0.329, CI excluding zero). The "largest missing economies" list omitted Germany (rank 4) and the "largest reporting delay is interest relative to revenue (16 years)" claim contradicted the table maximum of 23 years (debt service) because breadth (46 economies) and longest lag are different superlatives.
- **Root cause.** Sensitivity and superlative sentences were hand-written from the headline field instead of being derived from the stored table; no gate recomputed the ranking or checked the unit of a sensitivity comparison.
- **Defence rule.** When describing a sensitivity, put both coefficients on the same scale (state per-SD and per-unit separately) and recompute both from the stored fields; derive every "largest/maximum/most widespread" list and its order from the stored ranking, separate frequency from magnitude, and pin the macro order of those sentences (and assert the stored top-k ordering in the table builder).

### L-227 · A survey "sentinel zero" and a genuine zero can share the same field: disambiguate with the companion definition/module flag and a stored count, never with a blanket zero rule (global-financial-inclusion-resilience, 2026-12-25)
- **Symptom.** In the 2024 Findex country CSV, 43 economies without the detailed module record `fin24aP` and `fin24aN` as 0 even though the detailed saving variable is missing; at the same time the mobile-money account field has three genuine 0.0 cells (AFG 2021, PER 2014, TJK 2014). A blanket "treat 0 as missing" rule would erase real zero access, while a blanket "keep 0" rule would invent 43 economies with 0% emergency-fund possibility.
- **Root cause.** The survey's missing-data convention is field- and wave-specific and is defined by the companion module indicator (`save_any_t_d` missing and both emergency components zero), not by the numeric value alone. Coverage tables, cross-sections and panels can all be regenerated consistently from the wrong convention.
- **Defence rule.** Encode each sentinel rule as one explicit predicate in the data inventory, store the removed-row count, retain every other zero, and add a data test that pins both a kept genuine zero and the sentinel count; re-derive from raw CSV independently and assert the sentinel predicate removes exactly the stored number. Report the sentinel rule in the paper and README so the coverage numbers are interpretable.

### L-228 · A quadratic term built from a raw large-scale predictor makes the normal-equation rank check fail or turn numerically singular: centre and scale by the predictor SD, then transform turning points and slopes back (global-trade-concentration-shocks, 2026-12-25)
- **Symptom.** Study 32's export HHI ranges 0--10000; forming `x` and `x**2` on the raw scale made `X'X` ill-conditioned enough that `ols()`'s rank guard threw `LinAlgError: design matrix is singular (rank 7 < 8)` for both 2022 HHI pairs, even though the unscaled design matrix had full rank. The same risk appears whenever a predictor's range exceeds ~100 on a raw unit scale.
- **Root cause.** Squaring the raw predictor squares its condition number; `np.linalg.matrix_rank` on `X'X` then treats a genuine control column as numerically dependent, and delta-method CIs on the turning point become unstable.
- **Defence rule.** Fit quadratic models on the z-scored predictor (`z=(x-mean)/sd`), store `mean_x`/`sd_x`, convert the turning point back with `mean_x + sd_x * (-b1/(2b2))` and its gradient by the chain rule, and express slopes per original unit as `(b1 + 2 b2 z)/sd`; add a test that recomputes the turning point from the z-space coefficients and confirms the linear-slope-at-min/max identity. State in the table caption that `b2` is per SD squared of the predictor.

### L-229 · A PDF claim-value check searches the raw extracted text and misses a number split across a line break: normalize whitespace before matching numeric claim values (global-trade-concentration-shocks, 2026-12-25)
- **Symptom.** Study 32's G8 claim-value gate reported `SfNlTTInfFoodChange=-0.5373` missing from `paper/main.pdf`, while the PDF text contained `(change -\n0.5373, p = 0.454)`: TeX broke the line immediately after the minus sign, so the exact string was present only after removing newlines. Every other claim matched and the warning-free build, page count and macro binding passed.
- **Root cause.** The audit compared `str(value) in pdf_text` against raw line-per-line extraction; a negative number or a multi-digit value can wrap between the sign and the digits (or between digits) at any line break.
- **Defence rule.** For claim-value presence, search both the raw extracted text and a whitespace-stripped copy (`re.sub(r"\s+", "", text)`) and strip spaces from the claim value before comparison; keep exact matching for hyphenated words and for the `??`/`undefined` checks, and add a negative control that a changed digit still fails. Report the normalization in the gate docstring so it is not mistaken for a looser value gate.

### L-230 · A bound p-value macro that stores `<0.001` typesets as `p =< 0.001` when the template puts `p=` before it: forbid `=` before a comparator macro and check the PDF text for `=<` (global-trade-concentration-shocks, 2026-12-25)
- **Symptom.** Round 1 m2: `paper/main.pdf` printed `p =< 0.001` at 10 places (abstract included) because `$p=\Sf…P$` expanded a macro whose literal claim value is `<0.001`; the PDF claim-value gate skips values starting with `<`, so every gate passed.
- **Root cause.** The comparison operator lived inside the macro value while the sentence template supplied `=`; neither the macro gate (value equals claim, macro used) nor the PDF gate (bound values skipped) inspected the junction.
- **Defence rule.** In the macro gate, forbid `=` (with optional spaces) immediately before any macro whose value starts with a comparison operator; in the PDF gate, flag the literal `=<` anywhere in the extracted text and require the count of `p < 0.001` to equal the number of bound-p macro uses in `main.tex`; add a negative control that restores `$p=\Sf…P$` and requires the gate to fail.

### L-231 · Summary-document numbers need results-derived record sequences and clause-level direction–sign binding: headline-token pins and pool membership miss a stale value that equals another stored quantity (global-trade-concentration-shocks, 2026-12-25)
- **Symptom.** Round 1 M1: README.md, README.ko.md, manuscript_kr.md and RESEARCH_INDEX.json printed the balanced-panel and extreme-excluded food-import growth coefficients as −0.181/−0.095 (stored: −0.2366/−0.1249). Both wrong numbers exist elsewhere in the results pool, and the document gate pinned only five headline tokens, so the gate passed; m3 repeated a p-value in place of the explained 2.77 pp.
- **Root cause.** Document numbers were gated by pool membership plus a short token list; nothing tied a printed (estimate, CI, p, N) group to the stored record, and direction words were pinned only as fixed phrases.
- **Defence rule.** Format ordered number sequences from the results JSON (bounded gap between consecutive stored numbers), require them per document and per language in README, README.ko, manuscript_kr and the index entry; check every decimal token of all summary documents against the results pool; require stated macro counts to equal the macro total; scan each direction-word clause against the sign of the signed macros in it (excluding CI bounds, turning points, knots and slope changes; Korean direction phrases against nearby signed literals). Use same-pool substitutions and the reintroduced stale values as negative controls.

### L-232 · A processed boolean flag can be swapped between rows without changing any aggregate: re-derive it from raw per row (global-trade-concentration-shocks, 2026-12-25)
- **Symptom.** Sealed tamper B5b swapped `has_core_complete_2022` between two same-income rows of `economy_coverage.csv`; the complete count (123), the income breakdown and the analysis rerun were unchanged, so the re-derivation gate passed.
- **Root cause.** The re-derivation gate recomputed only counts and aggregates that used the flag; the per-row flag value itself was trusted.
- **Defence rule.** For every boolean or derived flag in a processed table, recompute it from the raw cells with the documented rule inside the re-derivation gate and compare row by row; use a two-row swap (one True, one False) as the negative control.

### L-233 · A table row-family gate whose labels are normalised in one place and escaped in another silently checks zero rows: normalise both sides and make a row-swap negative control fail (global-rd-innovation-gap, 2026-12-25)
- **Symptom.** Study 33's G4 row–macro family check returned 0 findings for all 16 tables although the lookup dictionaries were keyed with LaTeX-escaped labels (`R\&D (\% GDP)`) while the parser had already normalised the labels (`R&D (% GDP)`, `10y GDP pc growth`); no prefix ever matched, so every row was skipped. The swap of two predictors' macro tails in `tab_cs_main.tex` also passed the gate.
- **Root cause.** Two label conventions (raw LaTeX escape vs normalised display label) were mixed, and the gate counted "rows checked" only for rows whose prefixes resolved, so a vacuous match looked like a clean pass.
- **Defence rule.** Apply one label-normalisation helper to both the lookup keys and the parsed row labels, assert that the number of rows with a resolved family equals the number of macro-carrying rows (non-vacuity), and add a negative control test that swaps the numeric tails of two rows of a table in memory and requires the gate to report findings.

### L-234 · A display-unit total (trillions, billions) quoted in the summary documents is outside the results decimal pool unless the scaled leaf is stored: store the display-unit value next to the raw total (global-rd-innovation-gap, 2026-12-25)
- **Symptom.** The S33 summary documents quote "2.02 trillion constant 2015 US$" for R&D spending, but the decimal pool is built from stored numeric leaves with scale factors only up to 1e9: the raw total is 2.0247e12, so `2.02` cannot be derived and the document decimal gate would flag the headline total.
- **Root cause.** The pool generator knows fixed scaling rules (percent, per-million, per-billion) and the headline number needed a 1e12 divisor applied in the formatter instead of a stored leaf.
- **Defence rule.** Store the display-unit total as its own results field (`total_display`, `display_unit`) computed from the same raw total used by the table builder, bind the macros to that field, re-derive `total_display == total / divisor` in the static-consistency gate, and keep the document decimal-pool gate unchanged.

### L-235 · A direction-word gate that checks only the sign of the adjacent number passes a negated or duplicated conclusion sentence; add negation rejection, conclusion pins and direction binding in README.md/README.ko.md (global-rd-innovation-gap, 2026-12-26)
- **Symptom.** Round 1 M1: `manuscript_kr.md` 37–39 repeated the conclusion of 34–36 almost verbatim and added "10년 1인당 성장률과는 음의 연관(-0.014)이 관측되지 않습니다" although the stored estimate is −0.014 with p=0.937 (indistinguishable from zero). The G11 direction gate passed because the number after "음의 연관" was negative — the negating predicate "관측되지 않습니다" contradicted the stored sign/meaning and no gate read it. A sealed tamper re-audit also flipped `README.ko.md` "음의 성장 연관" to "양의 …" and passed, because direction words were bound only in `main.tex` and `manuscript_kr.md`.
- **Root cause.** The direction check bound the sign of a number to a direction word but treated every occurrence as an affirmative assertion (no negation scope), the summary conclusion sentence was hand-edited without a sentence pin, and the direction binding enumerated two files instead of every summary document.
- **Defence rule.** In a direction-word gate, reject a direction phrase that sits in a negated predicate ("관측되지 않", "not observed", "no … association", "없습니다") when the stored estimate is non-zero, pin the conclusion sentences (or their stored record sequences) so edits must go through the record, run the direction binding on every summary document that states a direction (README.md, README.ko.md, manuscript_kr.md, main.tex) with the same sign rule, and keep same-pool sign flips as negative controls.
- **Implementation status (2026-12-26, Round 2 R2-m1).** Implemented in `src/check_numbers.py` G11: direction-word sign binding on every summary document (main.tex, manuscript_kr.md, README.md, README.ko.md), required document tokens with pinned claim phrases, and results-derived record sequences in the four summary documents (32 records, 95 checks) that pin the stored numbers. **Not yet implemented in the automatic gate — manual follow-up task:** rejection of a direction phrase inside a negated predicate and a dedicated pin of the conclusion sentence(s) themselves (Round 2 probes P11, re-inserting the negated sentence, and P12, flipping 음수 to 양수, still pass; the conclusion is protected only indirectly through the pinned record numbers). The defence rule above is the target design, not a description of what the gate enforces today; implement both checks and add P11/P12 as negative controls before this lesson can be marked enforced.

### L-236 · A table row-family prefix cannot see a same-family specification substitution or a whole-row swap, and a global macro usage set cannot see a same-sentence macro substitution; pin expected macro sets per cell, canonical row order and ordered macro lists per prose sentence (global-rd-innovation-gap, 2026-12-26)
- **Symptom.** Sealed tamper re-audit of Study 33: swapping the Bivariate and Main cells of one `tab_cs_main` row (same outcome–predictor prefix), swapping two whole rows (label and macros together, so every label still matched its macros) and replacing one macro inside an abstract sentence (`\SfPFHtRdMain{}\,pp` → `\SfPFHtPatMain{}\,pp`) all passed G3/G4/G8/G10: each macro stayed defined, claimed, used somewhere and present in the PDF.
- **Root cause.** The row-family gate bound only the outcome–predictor prefix (invariant to the specification and to row position), and the macro gates checked the global set of used macros rather than which cell or sentence owns each macro.
- **Defence rule.** For every macro-carrying table row, derive from the row label and column position the exact macro names expected in each cell, check the claim path sits in the labelled model's results subtree, and pin the row order of model tables against the stored model order; for the core prose, pin an ordered macro list per key sentence (anchor substring + expected sequence). Add negative controls that substitute a same-family macro, exchange two cells, swap two whole rows and substitute one macro in a pinned sentence.

"""Closed-form theory for Study 26 — False-alarm fatigue, equity gaps and human-review
thresholds in AI clinical triage.

Five propositions:

  P1  Alert fatigue and the optimal alert threshold.
      A patient has a high-risk condition with prior probability p.  The AI triage
      score X >= 0 has survival function P(X >= t | case) = e^{-beta t} and
      P(X >= t | non-case) = e^{-t} (a power ROC: TPR = FPR^beta, FNR = 1 - e^{-beta t},
      FPR = e^{-t}); smaller beta is better signal separation.  The clinic alerts when
      X >= t.  A missed case costs L, a false alert costs fatigue c per alert, so the
      expected cost per patient is

          C(t) = L p (1 - e^{-beta t}) + c (1 - p) e^{-t},     t >= 0,

      with z := L p beta / [c (1 - p)].  C'(t) = L p beta e^{-beta t} - c(1-p)e^{-t}:

          t* = 0                        if z >= 1   (alert-all corner),
          t* = -ln(z)/(1 - beta)        if z < 1    (interior).

      Interior cost and saving against silence (t -> infinity, cost Lp):

          C(t*) = L p [1 - (1 - beta) z^{beta/(1-beta)}],
          Lp - C(t*) = L p (1 - beta) z^{beta/(1-beta)}.

      Comparative statics of the interior threshold: t* falls in p and L, rises in c;
      its derivative in beta has the sign of t* - 1/beta (it rises in beta only when
      t* > 1/beta).  Alert-fatigue capacity: clinicians tolerate at most kappa false
      alerts per patient, so the threshold must satisfy (1-p) e^{-t} <= kappa, i.e.
      t >= t_cap := max{0, ln((1-p)/kappa)}.  The constrained threshold is
      t_o = max{t*, t_cap}; the capacity binds iff kappa < kappa_s := (1-p) e^{-t*}.
      In the binding regime the net benefit of alerting over silence is

          NB(kappa) = L p (kappa/(1-p))^beta - c kappa,

      and in the slack regime NB = L p (1 - beta) z^{beta/(1-beta)} = its value at
      kappa_s.  An alert programme with fixed operating cost phi survives iff
      phi < NB(kappa); otherwise it collapses (switched off: threshold rises to
      t_cap in the binding regime, then the programme is abandoned when phi >= NB).

  P2  Two-group equity gap and group-specific thresholds.
      A majority (M) and a vulnerable (V) group (population shares pi_M + pi_V = 1)
      share the same ROC shape beta, miss loss L and fatigue cost c, but have
      prevalences p_M, p_V and the vulnerable group's case signal is shifted down by
      measurement noise Delta: its true sensitivity at threshold t is
      kappa_V e^{-beta t} with kappa_V = e^{-beta Delta} (kappa_M = 1).  Under a
      common threshold t the group costs are

          C_g(t) = L p_g (1 - kappa_g e^{-beta t}) + c (1 - p_g) e^{-t},

      and the FNR gap is

          G(t) = FNR_V(t) - FNR_M(t) = e^{-beta t} (1 - kappa_V) > 0,

      which falls in t (maximal at the alert-all corner t = 0: 1 - e^{-beta Delta}).
      Equalising FNR needs the vulnerable group's threshold lowered by exactly Delta:
      t_V = t_M - Delta, subject to the floor t_V >= 0; when t_M < Delta the gap
      cannot be closed and the residual gap is e^{-beta t_M} - e^{-beta Delta}.

      Group-specific optimal thresholds: with z_g := L p_g beta kappa_g/[c(1-p_g)],

          t_g* = max{0, -ln(z_g)/(1 - beta)},   g in {M, V},

      and the interior group cost is L p_g [1 - (1-beta) kappa_g z_g^{beta/(1-beta)}].
      The pooled common-threshold optimum uses the effective prevalence
      P_eff = pi_M p_M + pi_V p_V kappa_V and p_bar = pi_M p_M + pi_V p_V:

          z_bar = L beta P_eff/[c(1 - p_bar)],   t_bar* = max{0, -ln(z_bar)/(1-beta)},

      with C_common(t_bar*) = L p_bar - (1-beta) L P_eff z_bar^{beta/(1-beta)} when
      z_bar < 1.  The social cost of one common threshold is
      Delta C := C_common(t_bar*) - [pi_M C_M(t_M*) + pi_V C_V(t_V*)] >= 0.

      Participation collapse: the vulnerable group's net benefit of being screened at
      threshold t is NB_V(t) = L p_V kappa_V e^{-beta t} - c(1 - p_V) e^{-t}, which
      is positive iff t > t_be,V := ln[c(1-p_V)/(L p_V kappa_V)]/(1 - beta) (when
      that number is positive).  If the common threshold is below t_be,V the
      vulnerable group is harmed by screening and drops out.  The boundary t_be,V
      rises with Delta: participation collapse occurs when
      t_bar* < t_be,V, i.e. for heavy noise.

  P3  Risk-stratified triage ladder: auto-pass / AI alert with nurse review /
      physician review / direct diagnostic work-up.
      A patient's risk r in [0, 1] (probability of the condition) is known.  Four
      instruments i = 0..3 have cost C_i(r) = a_i + b_i r with a = (0, c_n, c_p, c_d)
      and b_i = (1 - s_i) L, where s = (0, s_n, s_p, 1) is the instrument's sensitivity
      (nurse review and physician review resolve a true case with probability s_n and
      s_p; the work-up resolves it with probability 1).  The cost-minimising
      instrument is the lower envelope of the four lines.  Define the incremental
      cost-effectiveness ratios (cost per unit sensitivity, divided by L to give a
      risk threshold)

          rho_1 = c_n / s_n,   rho_2 = (c_p - c_n)/(s_p - s_n),   rho_3 = (c_d - c_p)/(1 - s_p),
          r_{i,i+1} = rho_{i+1} / L.

      If the ICERs are strictly increasing, rho_1 < rho_2 < rho_3, the ladder is
      ordered: auto-pass for r < r_01, nurse review for r_01 < r < r_12, physician
      review for r_12 < r < r_23 and direct work-up for r > r_23, with

          r_01 = c_n/(s_n L),   r_12 = (c_p - c_n)/((s_p - s_n) L),
          r_23 = (c_d - c_p)/((1 - s_p) L).

      Validity/order conditions (exact; audit M2): because the slopes L s_i increase
      with i, instrument i lies on the lower envelope over r in [0, 1] iff some
      r in (0, 1) beats every other instrument, i.e.
          max_{j < i} r_{j i}, 0  <  min_{j > i} r_{i j}, 1,
      where r_{j i} = (a_i - a_j)/[L (s_i - s_j)] is the crossing of instruments j < i.
      For the nurse (i = 1) this is max(r_01, 0) < min(r_12, r_13, 1) with
      r_13 = (c_d - c_n)/[(1 - s_n) L]; equivalently c_n/s_n < c_p/s_p, c_d > rho_1 and
      r_01 < 1.  For the physician (i = 2) it is max(r_12, r_02, 0) < min(r_23, 1) with
      r_02 = c_p/(s_p L); equivalently rho_2 < rho_3, c_p/s_p < c_d and
      max(r_12, r_02) < 1.  The ICER order rho_1 < rho_2 < rho_3 (equivalently
      r_01 < r_12 and r_12 < r_23) is neither necessary nor sufficient for a middle
      instrument to lie on the envelope: an outer instrument can undercut it
      (c_d <= rho_1 for the nurse; c_p/s_p >= c_d for the physician).  Otherwise the
      instrument is skipped (the lower envelope jumps); a threshold >= 1 means the next
      instrument is never reached on [0, 1].  With a uniform case mix r ~ U[0, 1] the
      band shares are the clipped threshold gaps and the population expected cost is
      the integral of the lower envelope,

          C_pop = sum_k [ a_k (h_{k+1} - h_k) + (b_k/2) (h_{k+1}^2 - h_k^2) ],

      over the ladder bands [h_k, h_{k+1}] that partition [0, 1].

  P4  Limited physician re-review budget: KKT water-filling over five patient classes.
      Five classes i = 1..5 hold encounter volumes n_i, baseline miss probabilities
      p_i and vulnerability weights v_i (harm L v_i per missed case); without review
      the expected harm is H_i = n_i p_i L v_i.  Physician review effort e_i >= 0
      (minutes per encounter) lowers the residual harm to H_i e^{-gamma e_i}, with
      budget sum_i e_i <= B.  With x_i = gamma H_i the KKT water-filling solution is

          e_i* = max{0, (1/gamma) ln(x_i / mu)},   A = {i : x_i > mu},
          mu = (prod_{i in A} x_i)^{1/|A|} e^{-gamma B/|A|},

      residual harm R_wf = sum_{i in A} mu/gamma + sum_{i not in A} H_i and prevented
      harm sum_{i in A} (H_i - mu/gamma).  Benchmarks: equal split e_i = B/N gives
      R_eq = sum_i H_i e^{-gamma B/N}; volume-proportional e_i = B n_i/sum n gives
      R_prop = sum_i H_i e^{-gamma e_i}; volume-first priority (all budget to the
      largest-volume class) gives R_prio = H_top e^{-gamma B} + sum_{i != top} H_i.
      Two relative measures with different bases are reported separately: residual
      harm lower than the equal split, (R_eq - R_wf)/R_eq, and the extra prevented
      harm as a share of total baseline harm, (R_eq - R_wf)/H_tot.  The harm leader
      is the class with the largest x_i (least review effort would be wasted on it
      last); ratio_leader_last = x_leader / x_last is computed from the identified
      leader index, not a fixed position.

  P5  Noisy re-review, delay cost and overconfident risk concealment: largest
      admissible evidence spread for effective review.
      A patient has the condition with prior p; a missed case costs L, an unnecessary
      escalation (work-up) costs W, and a re-review costs k per reviewed patient.
      Review evidence is e ~ U[1 - delta, 1] for a case and U[0, 1] for a non-case,
      where delta in (0, 1] is the evidence spread (smaller delta = better
      separation).  Escalating when e >= t gives FPR alpha = 1 - t and

          TPR = theta(alpha) = min{1, alpha/delta}    (alpha in [0, 1]),

      so the ROC is a line capped at one.  Expected cost of escalation rate alpha:

          J(alpha) = p (1 - theta(alpha)) L + (1 - p) alpha W + k.

      (a) For fixed delta the objective is linear in alpha on [0, delta] (slope
      (1-p)W - pL/delta) and rises on [delta, 1] (TPR capped at 1), so the optimum is
      bang-bang: escalate at full sensitivity (alpha = delta, TPR = 1) iff

          delta < delta_max(k) := (p L - k)/[(1 - p) W]     (and k < p L),

      with net benefit B = pL - (1-p)W delta - k > 0; otherwise alpha = 0 and, since
      review has no value without escalation, no review is done and the cost is pL.
      delta_max(k) is the largest admissible evidence spread (weakest separation) for
      which review is effective: review is effective iff delta < delta_max(k).

      (b) Endogenous review time q with delta(q) = e^{-kappa q} and delay cost h q:
      effective review at q exists iff G(q) := pL - h q - (1-p) W e^{-kappa q} > 0.
      G is strictly concave; its maximiser is q* = (1/kappa) ln(kappa (1-p) W / h)
      when kappa (1-p) W > h, and the review is effective iff h < h_col, where h_col
      is the unique root (with y = kappa(1-p)W/h > 1) of

          (1 + ln y)/y = delta_0 := pL / [(1 - p) W]   (< 1),

      i.e. h_col = kappa (1-p) W / y_2.  At the boundary q* = ln(y_2)/kappa is finite
      (the boundary point is continuous), while as h -> 0, q* ~ (1/kappa) ln(1/h)
      diverges logarithmically.

      (c) Overconfidence / risk concealment: a clinic that believes the miss
      probability to be rho p (rho <= 1) uses the believed boundary

          delta_max^b(rho) = (rho p L - k)/[(1 - rho p) W] < delta_max(k),

      so for delta in (delta_max^b, delta_max) the clinic declines a review that
      would have helped.  Conversely, if the claimed separation delta_c satisfies
      delta_c < delta_max but the true separation is delta_t >= delta_max, the clinic
      escalates overconfidently: TPR = min{1, delta_c/delta_t}, FPR = delta_c, and the
      true net benefit pL - p(1 - delta_c/delta_t)L - (1-p)delta_c W - k is negative.

All parameters are illustrative settings, not estimates of any real clinical system.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Dict, List, Sequence, Tuple


@dataclass(frozen=True)
class Params:
    # P1 — alert fatigue
    p1: float = 0.05
    L1: float = 100.0
    c1: float = 6.0
    beta1: float = 0.5
    kappa1: float = 0.12
    phi1: float = 0.9
    # P2 — two-group equity gap
    piV2: float = 0.2
    pM2: float = 0.06
    pV2: float = 0.06
    beta2: float = 0.5
    L2: float = 100.0
    c2: float = 6.0
    delta2: float = 1.5
    rho2: float = 0.5
    # P3 — triage ladder
    L3: float = 200.0
    cn3: float = 16.0
    sn3: float = 0.6
    cp3: float = 40.0
    sp3: float = 0.9
    cd3: float = 56.0
    # P4 — physician review budget (five classes)
    L4: float = 100.0
    n4: Tuple[float, ...] = (1500.0, 600.0, 250.0, 80.0, 30.0)
    p4: Tuple[float, ...] = (0.001, 0.005, 0.025, 0.04, 0.055)
    v4: Tuple[float, ...] = (1.0, 1.0, 1.2, 1.5, 3.0)
    gamma4: float = 0.01
    B4: float = 120.0
    # P5 — noisy re-review
    p5: float = 0.05
    L5: float = 100.0
    W5: float = 25.0
    k5: float = 1.0
    delta5: float = 0.12
    kappa5: float = 1.0
    h5: float = 1.0
    rho5: float = 0.5
    delta_claim5: float = 0.10
    delta_true5: float = 0.25

    def as_dict(self) -> Dict:
        d = asdict(self)
        for key in ("n4", "p4", "v4"):
            d[key] = list(d[key])
        return d


P = Params()


# ===========================================================================
# P1 — alert fatigue and the optimal alert threshold
# ===========================================================================
def p1_z(L: float, p: float, beta: float, c: float) -> float:
    """Benefit-fatigue ratio z = L p beta / [c (1 - p)]; interior t* iff z < 1."""
    return L * p * beta / (c * (1.0 - p))


def p1_t_star(L: float, p: float, beta: float, c: float) -> float:
    """Optimal alert threshold: 0 if z >= 1, else -ln(z)/(1 - beta)."""
    z = p1_z(L, p, beta, c)
    if z >= 1.0:
        return 0.0
    return -math.log(z) / (1.0 - beta)


def p1_tpr(t: float, beta: float) -> float:
    """True-positive rate P(X >= t | case) = e^{-beta t}."""
    return math.exp(-beta * t)


def p1_fnr(t: float, beta: float) -> float:
    """False-negative rate (missed-case probability among cases) = 1 - e^{-beta t}."""
    return 1.0 - math.exp(-beta * t)


def p1_fpr(t: float) -> float:
    """False-positive (false-alert) rate among non-cases = e^{-t}."""
    return math.exp(-t)


def p1_cost(L: float, p: float, beta: float, c: float, t: float) -> float:
    """Expected cost per patient C(t) = L p (1 - e^{-beta t}) + c (1-p) e^{-t}."""
    return L * p * (1.0 - math.exp(-beta * t)) + c * (1.0 - p) * math.exp(-t)


def p1_cost_star(L: float, p: float, beta: float, c: float) -> float:
    """Closed-form cost at the unconstrained optimum t*."""
    z = p1_z(L, p, beta, c)
    if z >= 1.0:
        return c * (1.0 - p)
    return L * p * (1.0 - (1.0 - beta) * z ** (beta / (1.0 - beta)))


def p1_nb_unconstrained(L: float, p: float, beta: float, c: float) -> float:
    """Net benefit of the unconstrained optimum over silence: Lp - C(t*)."""
    z = p1_z(L, p, beta, c)
    if z >= 1.0:
        return L * p - c * (1.0 - p)
    return L * p * (1.0 - beta) * z ** (beta / (1.0 - beta))


def p1_t_cap(p: float, kappa: float) -> float:
    """Capacity threshold t_cap = max{0, ln((1-p)/kappa)} (requires kappa <= 1-p)."""
    if kappa >= 1.0 - p:
        return 0.0
    return math.log((1.0 - p) / kappa)


def p1_kappa_star(L: float, p: float, beta: float, c: float) -> float:
    """Capacity below which the false-alert constraint binds: (1-p) e^{-t*}."""
    return (1.0 - p) * math.exp(-p1_t_star(L, p, beta, c))


def p1_capacity_binds(L: float, p: float, beta: float, c: float, kappa: float) -> bool:
    """True when the fatigue capacity binds (t_cap > t*)."""
    return kappa < p1_kappa_star(L, p, beta, c)


def p1_t_opt(L: float, p: float, beta: float, c: float, kappa: float) -> float:
    """Constrained optimal threshold t_o = max{t*, t_cap}."""
    return max(p1_t_star(L, p, beta, c), p1_t_cap(p, kappa))


def p1_cost_opt(L: float, p: float, beta: float, c: float, kappa: float) -> float:
    """Expected cost at t_o."""
    return p1_cost(L, p, beta, c, p1_t_opt(L, p, beta, c, kappa))


def p1_nb(L: float, p: float, beta: float, c: float, kappa: float) -> float:
    """Net benefit of the constrained optimum over silence: Lp - C(t_o)."""
    return L * p - p1_cost_opt(L, p, beta, c, kappa)


def p1_nb_binding(L: float, p: float, beta: float, c: float, kappa: float) -> float:
    """Closed-form net benefit in the binding regime: Lp (kappa/(1-p))^beta - c kappa."""
    return L * p * (kappa / (1.0 - p)) ** beta - c * kappa


def p1_survives(L: float, p: float, beta: float, c: float, kappa: float, phi: float) -> bool:
    """True when the alert programme's net benefit exceeds its fixed cost phi."""
    return p1_nb(L, p, beta, c, kappa) > phi


# ===========================================================================
# P2 — two-group equity gap and group-specific thresholds
# ===========================================================================
def p2_kappa_V(beta: float, delta: float) -> float:
    """Sensitivity factor of the vulnerable group under noise Delta: e^{-beta Delta}."""
    return math.exp(-beta * delta)


def p2_group_z(L: float, p: float, beta: float, c: float, kappa: float) -> float:
    """Group benefit-fatigue ratio z_g = L p beta kappa/[c (1 - p)]."""
    return L * p * beta * kappa / (c * (1.0 - p))


def p2_t_group(L: float, p: float, beta: float, c: float, kappa: float) -> float:
    """Group-specific optimal threshold t_g* = max{0, -ln(z_g)/(1-beta)}."""
    z = p2_group_z(L, p, beta, c, kappa)
    if z >= 1.0:
        return 0.0
    return -math.log(z) / (1.0 - beta)


def p2_cost_group(L: float, p: float, beta: float, c: float, kappa: float, t: float) -> float:
    """Group cost at threshold t: L p (1 - kappa e^{-beta t}) + c (1-p) e^{-t}."""
    return L * p * (1.0 - kappa * math.exp(-beta * t)) + c * (1.0 - p) * math.exp(-t)


def p2_cost_group_star(L: float, p: float, beta: float, c: float, kappa: float) -> float:
    """Closed-form group cost at t_g*."""
    z = p2_group_z(L, p, beta, c, kappa)
    if z >= 1.0:
        return L * p * (1.0 - kappa) + c * (1.0 - p)
    return L * p * (1.0 - (1.0 - beta) * kappa * z ** (beta / (1.0 - beta)))


def p2_peff(piV: float, pM: float, pV: float, kappaV: float) -> float:
    """Effective prevalence under a common threshold: pi_M p_M + pi_V p_V kappa_V."""
    return (1.0 - piV) * pM + piV * pV * kappaV


def p2_pbar(piV: float, pM: float, pV: float) -> float:
    """Population prevalence p_bar = pi_M p_M + pi_V p_V."""
    return (1.0 - piV) * pM + piV * pV


def p2_z_bar(L: float, beta: float, c: float, piV: float, pM: float, pV: float,
             delta: float) -> float:
    """Pooled benefit-fatigue ratio z_bar = L beta P_eff / [c (1 - p_bar)]."""
    kv = p2_kappa_V(beta, delta)
    return L * beta * p2_peff(piV, pM, pV, kv) / (c * (1.0 - p2_pbar(piV, pM, pV)))


def p2_t_bar(L: float, beta: float, c: float, piV: float, pM: float, pV: float,
             delta: float) -> float:
    """Pooled common-threshold optimum t_bar* = max{0, -ln(z_bar)/(1-beta)}."""
    z = p2_z_bar(L, beta, c, piV, pM, pV, delta)
    if z >= 1.0:
        return 0.0
    return -math.log(z) / (1.0 - beta)


def p2_common_cost(L: float, beta: float, c: float, piV: float, pM: float, pV: float,
                   delta: float, t: float) -> float:
    """Expected cost of a common threshold t across both groups."""
    kv = p2_kappa_V(beta, delta)
    pbar = p2_pbar(piV, pM, pV)
    peff = p2_peff(piV, pM, pV, kv)
    return L * pbar - L * peff * math.exp(-beta * t) + c * (1.0 - pbar) * math.exp(-t)


def p2_common_cost_star(L: float, beta: float, c: float, piV: float, pM: float, pV: float,
                        delta: float) -> float:
    """Closed-form common cost at t_bar*."""
    kv = p2_kappa_V(beta, delta)
    pbar = p2_pbar(piV, pM, pV)
    peff = p2_peff(piV, pM, pV, kv)
    z = p2_z_bar(L, beta, c, piV, pM, pV, delta)
    if z >= 1.0:
        return L * (pbar - peff) + c * (1.0 - pbar)
    return L * pbar - (1.0 - beta) * L * peff * z ** (beta / (1.0 - beta))


def p2_sep_cost_star(L: float, beta: float, c: float, piV: float, pM: float, pV: float,
                     delta: float) -> float:
    """Expected cost with group-specific optimal thresholds."""
    kv = p2_kappa_V(beta, delta)
    cm = p2_cost_group_star(L, pM, beta, c, 1.0)
    cv = p2_cost_group_star(L, pV, beta, c, kv)
    return (1.0 - piV) * cm + piV * cv


def p2_fnr_gap(beta: float, delta: float, t: float) -> float:
    """FNR gap under a common threshold: e^{-beta t} (1 - e^{-beta Delta})."""
    return math.exp(-beta * t) * (1.0 - math.exp(-beta * delta))


def p2_t_equal_fnr(tM: float, delta: float) -> float:
    """FNR-equalising vulnerable threshold t_V = max{0, t_M - Delta}."""
    return max(0.0, tM - delta)


def p2_residual_gap(tM: float, beta: float, delta: float) -> float:
    """Residual FNR gap at the floor t_V = 0 when t_M < Delta: e^{-beta t_M} - e^{-beta Delta}."""
    return max(0.0, math.exp(-beta * tM) - math.exp(-beta * delta))


def p2_t_be_V(L: float, pV: float, beta: float, c: float, delta: float) -> float:
    """Vulnerable-group break-even threshold t_be,V (participation collapse below it)."""
    kv = p2_kappa_V(beta, delta)
    val = c * (1.0 - pV) / (L * pV * kv)
    if val <= 1.0:
        return 0.0
    return math.log(val) / (1.0 - beta)


def p2_nb_V(L: float, pV: float, beta: float, c: float, delta: float, t: float) -> float:
    """Vulnerable-group net benefit at threshold t: L p_V kappa_V e^{-beta t} - c(1-p_V)e^{-t}."""
    kv = p2_kappa_V(beta, delta)
    return L * pV * kv * math.exp(-beta * t) - c * (1.0 - pV) * math.exp(-t)


def p2_participates_V(L: float, pV: float, beta: float, c: float, delta: float, t: float) -> bool:
    """True when the vulnerable group gains from screening at common threshold t."""
    return p2_nb_V(L, pV, beta, c, delta, t) > 0.0


# ===========================================================================
# P3 — risk-stratified triage ladder
# ===========================================================================
def p3_instruments(L: float, cn: float, sn: float, cp: float, sp: float,
                   cd: float) -> List[Tuple[float, float]]:
    """List of (a_i, b_i) for instruments 0..3: a = (0, cn, cp, cd), b = (1-s)L."""
    s = [0.0, sn, sp, 1.0]
    a = [0.0, cn, cp, cd]
    return [(a[i], (1.0 - s[i]) * L) for i in range(4)]


def p3_thresholds(L: float, cn: float, sn: float, cp: float, sp: float,
                  cd: float) -> Dict[str, float]:
    """Closed-form adjacent thresholds r_01, r_12, r_23 and the ICERs rho_1..rho_3."""
    rho1 = cn / sn
    rho2 = (cp - cn) / (sp - sn)
    rho3 = (cd - cp) / (1.0 - sp)
    return {"rho1": rho1, "rho2": rho2, "rho3": rho3,
            "r01": rho1 / L, "r12": rho2 / L, "r23": rho3 / L}


def p3_order_valid(L: float, cn: float, sn: float, cp: float, sp: float, cd: float) -> bool:
    """True when the ICER ordering rho_1 < rho_2 < rho_3 holds (full ladder ordered)."""
    th = p3_thresholds(L, cn, sn, cp, sp, cd)
    return th["rho1"] < th["rho2"] < th["rho3"]


def p3_envelope_conditions(L: float, cn: float, sn: float, cp: float, sp: float,
                           cd: float) -> Dict[str, object]:
    """Exact condition for the nurse (1) and physician (2) to lie on the lower envelope.

    With 0 < s_n < s_p < 1 the slopes L s_i increase with i, so instrument i beats
    every other instrument on the open interval (max_{j<i} r_{j i}, min_{j>i} r_{i j})
    intersected with [0, 1].  Hence the nurse is on the envelope iff
        max(r_01, 0) < min(r_12, r_13, 1),   r_13 = (c_d - c_n)/[(1 - s_n) L]
    (equivalently c_n/s_n < c_p/s_p, c_d > rho_1 and r_01 < 1) and the physician iff
        max(r_12, r_02, 0) < min(r_23, 1),   r_02 = c_p/(s_p L)
    (equivalently rho_2 < rho_3, c_p/s_p < c_d and max(r_12, r_02) < 1).
    The ICER order flags are returned separately: they are not the envelope test.
    """
    rho1 = cn / sn
    rho2 = (cp - cn) / (sp - sn)
    rho3 = (cd - cp) / (1.0 - sp)
    r01 = rho1 / L
    r12 = rho2 / L
    r23 = rho3 / L
    r13 = (cd - cn) / ((1.0 - sn) * L)
    r02 = cp / (sp * L)
    nurse_lo = max(r01, 0.0)
    nurse_hi = min(r12, r13, 1.0)
    phys_lo = max(r12, r02, 0.0)
    phys_hi = min(r23, 1.0)
    return {"r13": r13, "r02": r02, "r01": r01, "r12": r12, "r23": r23,
            "nurse_lo": nurse_lo, "nurse_hi": nurse_hi,
            "phys_lo": phys_lo, "phys_hi": phys_hi,
            "nurse_on_envelope": nurse_lo < nurse_hi,
            "phys_on_envelope": phys_lo < phys_hi,
            "icer_order_nurse": rho1 < rho2,
            "icer_order_phys": rho2 < rho3}


def p3_cost_instrument(i: int, r: float, L: float, cn: float, sn: float, cp: float,
                       sp: float, cd: float) -> float:
    """Cost C_i(r) = a_i + b_i r of instrument i at risk r."""
    a, b = p3_instruments(L, cn, sn, cp, sp, cd)[i]
    return a + b * r


def p3_choice(r: float, L: float, cn: float, sn: float, cp: float, sp: float,
              cd: float) -> int:
    """Cost-minimising instrument at risk r (ties go to the lower index)."""
    inst = p3_instruments(L, cn, sn, cp, sp, cd)
    costs = [a + b * r for a, b in inst]
    return min(range(4), key=lambda i: (costs[i], i))


def p3_ladder(L: float, cn: float, sn: float, cp: float, sp: float,
              cd: float) -> Dict[str, object]:
    """Exact lower-envelope ladder over r in [0, 1].

    Returns the active instrument sequence, the interior switch points (risk values
    where the lower envelope changes instrument), the band shares on [0, 1], the
    closed-form population cost (uniform case mix) and order/active flags.
    """
    inst = p3_instruments(L, cn, sn, cp, sp, cd)
    s = [0.0, sn, sp, 1.0]
    a = [0.0, cn, cp, cd]
    order = sorted(range(4), key=lambda i: (s[i], a[i]))
    # upper envelope of v_i(r) = L s_i r - a_i (equivalently lower envelope of C_i)
    hull: List[int] = []
    start: List[float] = []
    for i in order:
        if hull and abs(s[i] - s[hull[-1]]) < 1e-15:
            if a[i] >= a[hull[-1]]:
                continue
            hull.pop()
            start.pop()
        while hull:
            j = hull[-1]
            r_int = (a[i] - a[j]) / (L * (s[i] - s[j]))
            if r_int <= start[-1]:
                hull.pop()
                start.pop()
            else:
                break
        if not hull:
            hull.append(i)
            start.append(float("-inf"))
        else:
            j = hull[-1]
            r_int = (a[i] - a[j]) / (L * (s[i] - s[j]))
            hull.append(i)
            start.append(r_int)
    # clip to [0, 1]
    cuts: List[float] = [0.0]
    active: List[int] = []
    for k, i in enumerate(hull):
        lo = max(0.0, start[k])
        hi = min(1.0, start[k + 1] if k + 1 < len(hull) else float("inf"))
        if hi > lo + 1e-15:
            active.append(i)
            cuts.append(hi)
    cuts[-1] = 1.0
    shares = [cuts[k + 1] - cuts[k] for k in range(len(active))]
    pop = 0.0
    for k, i in enumerate(active):
        lo, hi = cuts[k], cuts[k + 1]
        pop += a[i] * (hi - lo) + 0.5 * inst[i][1] * (hi * hi - lo * lo)
    th = p3_thresholds(L, cn, sn, cp, sp, cd)
    switch_points = [start[k] for k in range(1, len(hull)) if 0.0 < start[k] < 1.0]
    return {"active": active, "cuts": cuts, "shares": shares, "pop_cost": pop,
            "switch_points": switch_points,
            "all_four": (len(active) == 4 and th["rho1"] < th["rho2"] < th["rho3"]
                         and 0.0 < th["r01"] < th["r12"] < th["r23"] < 1.0),
            "nurse_on_envelope": 1 in active,
            "phys_on_envelope": 2 in active,
            "icer_order_nurse": th["rho1"] < th["rho2"],
            "icer_order_phys": th["rho2"] < th["rho3"],
            "r01": th["r01"], "r12": th["r12"], "r23": th["r23"]}


def p3_band_index(r: float, cuts: Sequence[float]) -> int:
    """Index k of the band [cuts[k], cuts[k+1]) containing r (last band includes 1)."""
    for k in range(len(cuts) - 1):
        if r < cuts[k + 1]:
            return k
    return len(cuts) - 2


# ===========================================================================
# P4 — physician review budget: KKT water-filling over five classes
# ===========================================================================
def p4_harm(L: float, n: Sequence[float], p: Sequence[float],
            v: Sequence[float]) -> List[float]:
    """Expected harm per class H_i = n_i p_i L v_i."""
    return [n[i] * p[i] * L * v[i] for i in range(len(n))]


def p4_x(H: Sequence[float], gamma: float) -> List[float]:
    """Water-filling index x_i = gamma H_i."""
    return [gamma * h for h in H]


def p4_active(xs: Sequence[float], mu: float) -> List[int]:
    """Active set A = {i : x_i > mu}."""
    return [i for i, x in enumerate(xs) if x > mu]


def p4_mu(xs: Sequence[float], gamma: float, B: float) -> float:
    """Water level mu solving sum_i max{0, ln(x_i/mu)/gamma} = B."""
    order = sorted(range(len(xs)), key=lambda i: xs[i], reverse=True)
    n = len(xs)
    for m in range(1, n + 1):
        act = order[:m]
        if any(xs[i] <= 0.0 for i in act):
            continue
        logmu = sum(math.log(xs[i]) for i in act) / m - gamma * B / m
        mu = math.exp(logmu)
        nxt = xs[order[m]] if m < n else 0.0
        if all(xs[i] > mu for i in act) and nxt <= mu:
            return mu
    return 0.0


def p4_mu_closed(xs: Sequence[float], gamma: float, B: float) -> float:
    """Water level recomputed from the closed form on the active set of the solver."""
    mu = p4_mu(xs, gamma, B)
    act = p4_active(xs, mu)
    if not act:
        return 0.0
    logmu = sum(math.log(xs[i]) for i in act) / len(act) - gamma * B / len(act)
    return math.exp(logmu)


def p4_effort(x: float, mu: float, gamma: float) -> float:
    """Optimal review effort e_i* = max{0, ln(x_i/mu)/gamma}."""
    if x <= mu or mu <= 0.0:
        return 0.0
    return math.log(x / mu) / gamma


def p4_budget_used(xs: Sequence[float], mu: float, gamma: float) -> float:
    """Total effort sum_i e_i* at water level mu."""
    return sum(p4_effort(x, mu, gamma) for x in xs)


def p4_residual(xs: Sequence[float], H: Sequence[float], mu: float, gamma: float) -> float:
    """Residual harm: mu/gamma on the active set, H_i off it."""
    return sum((mu / gamma if x > mu else H[i]) for i, x in enumerate(xs))


def p4_prevented(xs: Sequence[float], H: Sequence[float], mu: float, gamma: float) -> float:
    """Prevented harm sum_{x_i > mu} (H_i - mu/gamma)."""
    return sum(max(0.0, H[i] - mu / gamma) for i, x in enumerate(xs))


def p4_benchmark_equal(H: Sequence[float], gamma: float, B: float) -> float:
    """Residual harm under an equal split e_i = B/N."""
    n = len(H)
    return sum(h * math.exp(-gamma * B / n) for h in H)


def p4_benchmark_proportional(H: Sequence[float], n: Sequence[float], gamma: float,
                              B: float) -> float:
    """Residual harm under volume-proportional effort e_i = B n_i / sum n."""
    tot = sum(n)
    return sum(H[i] * math.exp(-gamma * B * n[i] / tot) for i in range(len(H)))


def p4_benchmark_priority(H: Sequence[float], n: Sequence[float], gamma: float,
                          B: float) -> float:
    """Residual harm when the whole budget goes to the largest-volume class."""
    top = max(range(len(n)), key=lambda i: (n[i], -i))
    return sum((H[i] * math.exp(-gamma * B) if i == top else H[i]) for i in range(len(H)))


def p4_leader(xs: Sequence[float]) -> int:
    """Index of the harm leader argmax_i x_i (ties: lowest index)."""
    return max(range(len(xs)), key=lambda i: (xs[i], -i))


def p4_ratio_leader_last(xs: Sequence[float]) -> float:
    """Role-named ratio x_leader / x_last from the identified leader index."""
    lead = p4_leader(xs)
    return xs[lead] / xs[-1] if xs[-1] > 0 else 0.0


# ===========================================================================
# P5 — noisy re-review, delay cost and overconfident risk concealment
# ===========================================================================
def p5_tpr(alpha: float, delta: float) -> float:
    """Capped linear ROC: theta(alpha) = min{1, alpha/delta}."""
    if delta <= 0.0:
        return 1.0 if alpha > 0.0 else 0.0
    return min(1.0, alpha / delta)


def p5_fpr(alpha: float) -> float:
    """False-escalation rate alpha = 1 - t."""
    return alpha


def p5_cost(p: float, L: float, W: float, k: float, delta: float, alpha: float) -> float:
    """Expected cost J(alpha) = p(1 - theta)L + (1-p) alpha W + k."""
    return p * (1.0 - p5_tpr(alpha, delta)) * L + (1.0 - p) * alpha * W + k


def p5_no_review_cost(p: float, L: float) -> float:
    """Cost when no review/escalation is done: p L."""
    return p * L


def p5_delta_max(p: float, L: float, W: float, k: float) -> float:
    """Largest admissible evidence spread for effective review: (pL - k)/[(1-p)W]."""
    return (p * L - k) / ((1.0 - p) * W)


def p5_benefit(p: float, L: float, W: float, k: float, delta: float) -> float:
    """Net benefit of effective review at separation delta: pL - (1-p)W delta - k."""
    return p * L - (1.0 - p) * W * delta - k


def p5_effective(p: float, L: float, W: float, k: float, delta: float) -> bool:
    """True when escalation at full sensitivity is effective and better than no review."""
    return (k < p * L) and (delta < p5_delta_max(p, L, W, k))


def p5_G(p: float, L: float, W: float, kappa: float, h: float, q: float) -> float:
    """G(q) = pL - h q - (1-p) W e^{-kappa q}; effective review at q iff G(q) > 0."""
    return p * L - h * q - (1.0 - p) * W * math.exp(-kappa * q)


def p5_q_star(p: float, W: float, kappa: float, h: float) -> float:
    """Maximiser of G: q* = (1/kappa) ln(kappa (1-p) W / h) when kappa(1-p)W > h, else 0."""
    num = kappa * (1.0 - p) * W
    if num <= h:
        return 0.0
    return math.log(num / h) / kappa


def p5_delta_of_q(q: float, kappa: float) -> float:
    """Separation produced by review time q: delta(q) = e^{-kappa q}."""
    return math.exp(-kappa * q)


def p5_G_at_qstar(p: float, L: float, W: float, kappa: float, h: float) -> float:
    """G at q*: pL - (1-p) W (1 + ln y)/y with y = kappa(1-p)W/h."""
    y = kappa * (1.0 - p) * W / h
    if y <= 0.0:
        return p * L - h * p5_q_star(p, W, kappa, h)
    return p * L - (1.0 - p) * W * (1.0 + math.log(y)) / y


def p5_h_col(p: float, L: float, W: float, kappa: float) -> float:
    """Collapse boundary h_col: unique y_2 > 1 with (1+ln y)/y = pL/[(1-p)W], h_col = kappa(1-p)W/y_2.

    Returns 0.0 when pL >= (1-p)W (then delta_0 >= 1 and review is effective for all h>0
    up to kappa(1-p)W; the boundary is kappa(1-p)W).
    """
    delta0 = p * L / ((1.0 - p) * W)
    base = kappa * (1.0 - p) * W
    if delta0 >= 1.0:
        return base
    if delta0 <= 0.0:
        return 0.0
    lo, hi = 1.0 + 1e-12, 10.0
    while (1.0 + math.log(hi)) / hi > delta0:
        hi *= 2.0
        if hi > 1e12:
            break
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if (1.0 + math.log(mid)) / mid > delta0:
            lo = mid
        else:
            hi = mid
    y2 = 0.5 * (lo + hi)
    return base / y2


def p5_h_col_y(p: float, L: float, W: float) -> float:
    """The root y_2 > 1 of (1 + ln y)/y = pL/[(1-p)W] (0 if delta_0 >= 1)."""
    delta0 = p * L / ((1.0 - p) * W)
    if delta0 >= 1.0:
        return 1.0
    lo, hi = 1.0 + 1e-12, 10.0
    while (1.0 + math.log(hi)) / hi > delta0:
        hi *= 2.0
        if hi > 1e12:
            break
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if (1.0 + math.log(mid)) / mid > delta0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def p5_delta_max_believed(p: float, L: float, W: float, k: float, rho: float) -> float:
    """Believed separation boundary at overconfidence rho: (rho p L - k)/[(1-rho p)W]."""
    ph = rho * p
    return (ph * L - k) / ((1.0 - ph) * W)


def p5_overconfident_cost(p: float, L: float, W: float, k: float, delta_claim: float,
                          delta_true: float) -> float:
    """True cost when the clinic escalates with claimed alpha = delta_claim under true delta_true."""
    tpr = p5_tpr(delta_claim, delta_true)
    return p * (1.0 - tpr) * L + (1.0 - p) * delta_claim * W + k


def p5_overconfident_benefit(p: float, L: float, W: float, k: float, delta_claim: float,
                             delta_true: float) -> float:
    """True net benefit of overconfident escalation: pL - overconfident_cost."""
    return p * L - p5_overconfident_cost(p, L, W, k, delta_claim, delta_true)


def p5_bias_band(p: float, L: float, W: float, k: float, rho: float) -> Tuple[float, float]:
    """(delta_max^b(rho), delta_max) -- the under-review band of overconfident refusal."""
    return p5_delta_max_believed(p, L, W, k, rho), p5_delta_max(p, L, W, k)

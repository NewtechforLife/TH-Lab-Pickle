"""Closed-form theory for Study 23 — deepfake watermarking, spoofing and provenance
authentication thresholds ("What survives the editor: watermark removal, spoofing and
the provenance threshold for synthetic media").

Five propositions:

  P1  Detection threshold, false-accusation cost and the removal-attack threshold.
      A watermark detector scores content with a Gaussian statistic: authentic content
      X ~ N(0, 1) and watermarked synthetic content X ~ N(s, 1), where s > 0 is the
      watermark signal-to-noise ratio.  A flag is issued when X > t.  The false-positive
      (false-accusation) rate is alpha(t) = Phi(-t) and the miss rate is beta(t) =
      Phi(t - s).  With authentic-content prior 1 - pi, false-accusation cost C_A per
      authentic item flagged and missed-fake cost C_M per synthetic item missed, the
      expected cost (1 - pi) C_A Phi(-t) + pi C_M Phi(t - s) is minimised at

          t* = s/2 + (1/s) ln( ((1 - pi) C_A) / (pi C_M) ),

      which is below the signal mean s exactly when ((1 - pi) C_A)/(pi C_M) < e^{s^2/2}
      (equivalently s > sqrt(2 ln odds)).  t* increases in C_A and decreases in C_M and
      pi; its derivative in s is positive iff t* < s and negative iff t* > s.

      A removal attack of intensity x attenuates the signal to s(x) = s e^{-theta x} at
      cost c_a x.  The attack succeeds (the detector's power on the attacked item falls
      to one half or below) once s(x) <= t*, so the cheapest evasion intensity is

          x_min = ln(s / t*) / theta        (s > t*;  x_min = 0 if s <= t*).

      With value V per evaded item the attacker enters iff c_a < c_crit with

          c_crit = V theta / ln(s / t*)     (c_crit = infinity when t* >= s),

      and under a quality (edit) ceiling x_b the watermark protects an item iff
      x_min > x_b (at equality the attack succeeds, since s(x_b) <= t* is reached), i.e.
      ln(s / t*) > theta x_b.  c_crit increases in V, theta and t* and
      decreases in s; x_min increases in s and decreases in t* and theta.

  P2  Spoofing, forgery and the collapse of a positive flag (Bayes).
      Synthetic content has prior pi, is detected (flagged) with probability d, and
      authentic content is flagged with probability alpha.  An attacker can also stamp
      the mark on authentic content (spoofing) at rate sigma, so the effective false-flag
      rate on authentic content is f = alpha + (1 - alpha) sigma.  The posterior that a
      flagged item is synthetic is

          q = pi d / (pi d + (1 - pi) f),

      and the flag is more likely right than wrong (q >= 1/2) iff pi >= pi_c = f/(d + f),
      equivalently sigma <= sigma_c = (pi d/(1 - pi) - alpha)/(1 - alpha).
      The dual "unmarked is authentic" posterior is
      r = (1 - pi)(1 - f) / [(1 - pi)(1 - f) + pi (1 - d)], certifiable iff
      pi <= pi_u = (1 - f)/(2 - d - f).  A cryptographic credential branch has forgery
      rate phi on synthetic content and verification coverage v on authentic content:
      q_cred = pi phi / (pi phi + (1 - pi) v), credible iff pi <= pi_c^cred = v/(v + phi)
      (at equality q_cred = 1/2).
      Comparative statics: q increases in pi and d and decreases in alpha and sigma;
      sigma_c increases in pi and d, and in alpha it decreases when pi < 1/(1 + d),
      is constant at pi = 1/(1 + d) (there sigma_c = 1), and increases when
      pi > 1/(1 + d).

  P3  Embedding strength under normal transformations: survival versus quality.
      Watermark strength beta >= 0 gives signal s_0 beta against threshold t, so the
      minimum strength that survives any transformation is beta_min = t/s_0.  A normal
      transformation (re-encoding, crop, rescale) of intensity y erodes the signal as
      s_0 beta e^{-gamma y}; with transformation intensity Y ~ Exp(rate mu) the survival
      probability for beta >= beta_min is

          S(beta) = P(Y <= ln(beta/beta_min)/gamma) = 1 - (beta_min/beta)^rho,
          rho = mu/gamma.

      Per-item quality distortion costs c_q beta^p (p > 0) and a missed watermark costs
      H, so the social cost is C(beta) = H (beta_min/beta)^rho + c_q beta^p on
      [beta_min, infinity), and C(0) = H for "no watermark".  The stationary point is

          beta* = [ rho H beta_min^rho / (p c_q) ]^{1/(p + rho)},

      with miss probability M* = (beta_min/beta*)^rho = [p c_q beta_min^p/(rho H)]^{rho/(p+rho)}.
      Watermarking is adopted (beta* chosen over 0) iff C(beta*) < H, i.e.

          c_q beta_min^p < H [rho/(p + rho)] [p/(p + rho)]^{p/rho}
          (equivalently M* < p/(p + rho));

      otherwise the optimal strength is 0.  A quality ceiling D_max caps beta at
      beta_q = (D_max/c_q)^{1/p}, so beta_opt = min{beta*, beta_q} when adopted.  In the
      adopted interior beta* increases in H and beta_min and decreases in c_q; its
      derivative in rho is positive iff beta* < beta_min e^{1/rho} and its derivative in
      p is negative iff beta* > e^{-1/p}.  A robustness requirement (attack intensity at
      least x_req) needs beta >= beta_min e^{theta x_req}.

  P4  Platform policy menu (no label / ex-post watermark detection / mandatory
      cryptographic provenance) and tiered detector thresholds.
      (a) Per posted item in a context with deepfake prevalence pi and harm L per
      undetected deepfake:
          J_N = pi L,
          J_W = pi L (1 - d) + (1 - pi) alpha C_F + c_W,
          J_C = pi L phi + (1 - pi)(1 - v) C_E + c_C,
      where d and alpha are the detector's detection and false-positive rates, C_F the
      false-accusation cost of a removed authentic item, c_W the detection running cost,
      phi the forgery rate of a credential, v the signing coverage of authentic content,
      C_E the exclusion cost of blocking an unsigned authentic item and c_C the
      provenance running cost.  With k_W = (1 - pi) alpha C_F + c_W and
      k_C = (1 - pi)(1 - v) C_E + c_C and d + phi < 1, the switch harms are

          L_NW = k_W/(pi d),   L_NC = k_C/[pi (1 - phi)],
          L_WC = (k_C - k_W)/[pi (1 - d - phi)].

      The menu N -> W -> C is consistent (W occupies a non-empty band, L_NW < L_WC) iff
      k_W (1 - phi) < d k_C; otherwise W is never optimal and the switch is N -> C at
      L_NC.  When d + phi >= 1 the credential option's harm slope pi phi is at least the
      detector's pi (1 - d), so C cannot overtake W at high harm unless k_C < k_W.
      (b) In a context where the false-positive rate is (1/2) e^{-t/b} and the miss rate
      is (1/2) e^{-(s - t)/b} (Laplace score, scale b), a regulator sets a detector
      threshold t_i per tier i (share w_i, prevalence pi_i, harm H_i, false-accusation
      cost C_A).  The unconstrained optimum is

          t_i^0 = s/2 + (b/2) ln[ C_A (1 - pi_i) / (H_i pi_i) ],

      and under a total false-accusation cap sum_i w_i (1 - pi_i) (1/2) e^{-t_i/b} <= A_cap
      the KKT solution is

          t_i* = t_i^0 + (b/2) ln(1 + lambda),
          S_0 = (1/2) e^{-s/(2b)} Z,   Z = sum_i w_i sqrt((1 - pi_i) H_i pi_i / C_A),
          binds iff S_0 > A_cap,   (1 + lambda) = (S_0/A_cap)^2.

      When the cap binds the threshold simplifies to
      t_i* = b ln[ (K/(2 A_cap)) sqrt((1 - pi_i)/(H_i pi_i)) ],
      K = sum_j w_j sqrt((1 - pi_j) H_j pi_j), independent of s and C_A; otherwise
      t_i* = t_i^0.  The binding-cap threshold increases in b (if t_i* > 0) and in every
      weight share that raises K, and decreases in A_cap, H_i and pi_i; in the slack
      regime t_i^0 increases in s and C_A, decreases in pi_i and H_i, and increases in
      b when t_i^0 > s/2 (decreases when t_i^0 < s/2).

  P5  Partial adoption: when can "unsigned" be read as "synthetic"?
      A fraction a of authentic content is signed (adoption rate); synthetic content is
      signed only by forgery at rate phi.  The posterior that an unsigned item is
      synthetic is

          q_u(a) = pi (1 - phi) / [pi (1 - phi) + (1 - pi)(1 - a)],

      and the posterior that a signed item is authentic is

          q_s(a) = (1 - pi) a / [(1 - pi) a + pi phi].

      "Unsigned is synthetic" holds with confidence qbar (q_u >= qbar) iff

          a >= a_min(qbar) = 1 - [(1 - qbar)/qbar] * pi(1 - phi)/(1 - pi),

      and the verified badge is trustworthy at tolerance eps (q_s >= 1 - eps) iff

          a >= a_bad(eps) = [pi phi/(1 - pi)] * [(1 - eps)/eps].

      Comparing a mandatory-signature policy (cost pi phi L + (1 - a)(1 - pi) C_E + c_v)
      with no presumption (cost pi L), the strict policy is better iff a > a_switch with

          a_switch = 1 - [pi L (1 - phi) - c_v] / [(1 - pi) C_E].

      q_u increases in a and pi and decreases in phi; q_s increases in a and decreases in
      pi and phi; a_min increases in phi and qbar and decreases in pi; a_bad increases in
      pi and phi and decreases in eps; a_switch increases in c_v and phi and decreases in
      L and pi (for pi when L (1 - phi) > c_v) and increases in C_E (when
      pi L (1 - phi) > c_v).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Dict, List, Optional, Sequence, Tuple


# ---------------------------------------------------------------------------
# parameters (illustrative; not estimates of any real system)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Params:
    # P1 — detection threshold and removal attack
    s: float = 2.0             # watermark signal-to-noise ratio (Gaussian)
    pi: float = 0.05           # prior share of synthetic (deepfake) content
    C_A: float = 200.0         # cost of falsely accusing one authentic item
    C_M: float = 1000.0        # cost of missing one synthetic item
    theta: float = 0.5         # attenuation rate of the signal per unit attack intensity
    V: float = 100.0           # attacker value per evaded item
    c_a: float = 200.0         # attacker cost per unit attack intensity
    x_b: float = 0.5           # attacker edit-intensity ceiling (quality limit)
    # P2 — spoofing, forgery and posterior collapse
    d: float = 0.80            # detection rate on watermarked synthetic content
    alpha: float = 0.01        # false-positive rate on authentic content
    sigma: float = 0.02        # spoofing rate: authentic content stamped with the mark
    phi: float = 0.05          # forgery rate: synthetic content with a valid forged credential
    v: float = 0.90            # verification coverage: authentic content with a valid credential
    # P3 — embedding strength under normal transformations
    s0: float = 1.25           # signal per unit embedding strength
    t: float = 1.0             # detector threshold
    rho: float = 1.0           # erosion exponent rho = mu/gamma
    p: float = 2.0             # quality-damage curvature
    c_q: float = 250.0         # quality cost coefficient
    H: float = 2000.0          # harm of a missed watermark per item
    D_max: float = 600.0       # quality ceiling (maximum tolerated distortion)
    # P4(a) — policy menu
    d4: float = 0.80
    alpha4: float = 0.01
    C_F: float = 200.0         # false-accusation cost of removing an authentic item
    c_W: float = 0.5           # per-item running cost of ex-post detection
    v4: float = 0.75           # signing coverage of authentic content
    C_E: float = 100.0         # exclusion cost of blocking an unsigned authentic item
    c_C: float = 2.0           # per-item running cost of provenance checking
    phi4: float = 0.05         # credential forgery rate
    L: float = 1000.0          # harm per undetected deepfake (baseline context)
    # P4(b) — tiered thresholds
    b: float = 1.0             # Laplace score scale
    s4: float = 2.0            # Laplace signal location shift of watermarked content
    C_A4: float = 200.0        # false-accusation cost in the tier problem
    w: Tuple[float, ...] = (0.10, 0.15, 0.05, 0.70)
    pi4: Tuple[float, ...] = (0.05, 0.10, 0.03, 0.15)
    H4: Tuple[float, ...] = (5000.0, 2000.0, 4000.0, 400.0)
    A_cap: float = 0.08        # total false-accusation cap (weighted rate)
    # P5 — partial adoption
    pi5: float = 0.05
    phi5: float = 0.05
    a: float = 0.50            # adoption rate of signing among authentic content
    L5: float = 1000.0
    C_E5: float = 100.0
    c_v: float = 1.0           # per-item verification running cost
    qbar: float = 0.5          # confidence target for "unsigned = synthetic"
    eps: float = 0.05          # tolerated share of synthetic content in the verified badge

    def as_dict(self) -> Dict:
        return asdict(self)


P = Params()

SQRT2 = math.sqrt(2.0)
PI_TOL = 1e-12
ENTRY_TOL = 1e-9


def normal_cdf(x: float) -> float:
    """Standard normal CDF Phi(x)."""
    return 0.5 * math.erfc(-x / SQRT2)


def normal_pdf(x: float) -> float:
    """Standard normal density phi(x)."""
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


# ===========================================================================
# P1 — detection threshold and removal-attack threshold
# ===========================================================================
def p1_odds(pi: float, C_A: float, C_M: float) -> float:
    """Prior odds (1 - pi) C_A / (pi C_M) of the cost-minimising threshold."""
    return (1.0 - pi) * C_A / (pi * C_M)


def p1_threshold(s: float, pi: float, C_A: float, C_M: float) -> float:
    """Cost-minimising detector threshold t* = s/2 + ln(odds)/s."""
    return 0.5 * s + math.log(p1_odds(pi, C_A, C_M)) / s


def p1_signal_boundary(pi: float, C_A: float, C_M: float) -> float:
    """Signal-to-noise ratio s_b at which t* = s: sqrt(2 ln odds), 0 if odds <= 1."""
    odds = p1_odds(pi, C_A, C_M)
    return math.sqrt(2.0 * math.log(odds)) if odds > 1.0 else 0.0


def p1_fpr(t: float) -> float:
    """False-accusation rate alpha(t) = Phi(-t)."""
    return normal_cdf(-t)


def p1_miss(t: float, s: float) -> float:
    """Miss rate beta(t) = Phi(t - s)."""
    return normal_cdf(t - s)


def p1_power(t: float, s: float) -> float:
    """Detection power 1 - beta(t) = Phi(s - t)."""
    return normal_cdf(s - t)


def p1_residual(s: float, theta: float, x: float) -> float:
    """Signal-to-noise ratio after a removal attack of intensity x: s e^{-theta x}."""
    return s * math.exp(-theta * x)


def p1_x_min(s: float, t: float, theta: float) -> float:
    """Cheapest evasion intensity x_min = max{0, ln(s/t)/theta}."""
    if s <= t or theta <= 0.0:
        return 0.0
    return math.log(s / t) / theta


def p1_crit_cost(s: float, t: float, theta: float, V: float) -> float:
    """Critical attack cost c_crit = V theta / ln(s/t); infinite when t >= s."""
    if t >= s:
        return float("inf")
    return V * theta / math.log(s / t)


def p1_attack_profit(s: float, t: float, theta: float, V: float, c_a: float) -> float:
    """Conditional attacker profit V - c_a x_min (before the option to stay out)."""
    return V - c_a * p1_x_min(s, t, theta)


def p1_attack_chosen(s: float, t: float, theta: float, V: float, c_a: float) -> float:
    """Chosen attacker payoff max{0, V - c_a x_min}."""
    return max(0.0, p1_attack_profit(s, t, theta, V, c_a))


def p1_attacker_enters(s: float, t: float, theta: float, V: float, c_a: float) -> bool:
    """True iff the attacker gains strictly by evading (c_a < c_crit and V > 0)."""
    return p1_attack_profit(s, t, theta, V, c_a) > ENTRY_TOL


def p1_protected(s: float, t: float, theta: float, x_b: float) -> bool:
    """True iff an attacker capped at intensity x_b cannot bring the signal to t:
    x_min > x_b (at equality the attack succeeds)."""
    if s <= t:
        return False
    return math.log(s / t) > theta * x_b


# ===========================================================================
# P2 — spoofing, forgery and posterior collapse
# ===========================================================================
def p2_eff_false(alpha: float, sigma: float) -> float:
    """Effective false-flag rate on authentic content: f = alpha + (1 - alpha) sigma."""
    return alpha + (1.0 - alpha) * sigma


def p2_posterior_wm(pi: float, d: float, alpha: float, sigma: float) -> float:
    """Posterior that a flagged item is synthetic: q = pi d / (pi d + (1 - pi) f)."""
    f = p2_eff_false(alpha, sigma)
    return pi * d / (pi * d + (1.0 - pi) * f)


def p2_collapse_prior(d: float, alpha: float, sigma: float) -> float:
    """Prior pi_c = f/(d + f) below which a flag is more likely wrong than right."""
    f = p2_eff_false(alpha, sigma)
    return f / (d + f)


def p2_spoof_threshold(pi: float, d: float, alpha: float) -> float:
    """Spoofing rate sigma_c at which q falls to 1/2 (may be <= 0 if already collapsed)."""
    if alpha >= 1.0:
        return 0.0
    return (pi * d / (1.0 - pi) - alpha) / (1.0 - alpha)


def p2_posterior_unmarked(pi: float, d: float, alpha: float, sigma: float) -> float:
    """Posterior that an unmarked item is authentic."""
    f = p2_eff_false(alpha, sigma)
    return (1.0 - pi) * (1.0 - f) / ((1.0 - pi) * (1.0 - f) + pi * (1.0 - d))


def p2_unmarked_prior_bound(d: float, alpha: float, sigma: float) -> float:
    """Largest prior pi_u for which an unmarked item is more likely authentic."""
    f = p2_eff_false(alpha, sigma)
    return (1.0 - f) / (2.0 - d - f)


def p2_posterior_cred(pi: float, phi: float, v: float) -> float:
    """Posterior that a credential-verified item is synthetic: pi phi/(pi phi+(1-pi) v)."""
    return pi * phi / (pi * phi + (1.0 - pi) * v)


def p2_cred_prior_bound(phi: float, v: float) -> float:
    """Prior pi_c^cred = v/(v + phi) at or below which a verified credential is credible."""
    return v / (v + phi)


# ===========================================================================
# P3 — embedding strength: survival versus quality
# ===========================================================================
def p3_beta_min(s0: float, t: float) -> float:
    """Minimum embedding strength beta_min = t/s0 that survives zero transformation."""
    return t / s0


def p3_survival(beta: float, beta_min: float, rho: float) -> float:
    """Survival probability S(beta) = 1 - (beta_min/beta)^rho for beta >= beta_min."""
    if beta < beta_min or beta <= 0.0:
        return 0.0
    return 1.0 - (beta_min / beta) ** rho


def p3_cost(beta: float, H: float, c_q: float, p: float, beta_min: float,
            rho: float) -> float:
    """Social cost C(beta) = H(1 - S(beta)) + c_q beta^p; C(0) = H."""
    if beta <= 0.0:
        return H
    miss = 1.0 if beta < beta_min else (beta_min / beta) ** rho
    return H * miss + c_q * beta ** p


def p3_beta_star(H: float, c_q: float, p: float, beta_min: float, rho: float) -> float:
    """Stationary point beta* = [rho H beta_min^rho / (p c_q)]^{1/(p+rho)}."""
    return (rho * H * beta_min ** rho / (p * c_q)) ** (1.0 / (p + rho))


def p3_miss_star(H: float, c_q: float, p: float, beta_min: float, rho: float) -> float:
    """Miss probability at the stationary point: (beta_min/beta*)^rho."""
    return (p * c_q * beta_min ** p / (rho * H)) ** (rho / (p + rho))


def p3_worth(H: float, c_q: float, p: float, rho: float, beta_min: float) -> bool:
    """True iff C(beta*) < H: watermarking is adopted over no watermark."""
    lhs = c_q * beta_min ** p
    rhs = H * (rho / (p + rho)) * (p / (p + rho)) ** (p / rho)
    return lhs < rhs


def p3_quality_ceiling(D_max: float, c_q: float, p: float) -> float:
    """Largest strength allowed by the quality ceiling: beta_q = (D_max/c_q)^{1/p}."""
    return (D_max / c_q) ** (1.0 / p)


def p3_beta_opt(H: float, c_q: float, p: float, beta_min: float, rho: float,
                D_max: Optional[float] = None) -> float:
    """Optimal strength: 0 if not worth watermarking, else min{beta*, beta_q}."""
    if not p3_worth(H, c_q, p, rho, beta_min):
        return 0.0
    bs = p3_beta_star(H, c_q, p, beta_min, rho)
    if bs <= beta_min:
        return 0.0
    if D_max is not None:
        bq = p3_quality_ceiling(D_max, c_q, p)
        if bq < beta_min:
            return 0.0
        return min(bs, bq)
    return bs


def p3_robust_min_strength(beta_min: float, theta: float, x_req: float) -> float:
    """Strength needed so that the attacker must spend at least x_req: beta_min e^{theta x_req}."""
    return beta_min * math.exp(theta * x_req)


# ===========================================================================
# P4(a) — policy menu: none / ex-post watermark detection / provenance
# ===========================================================================
def p4_cost_none(L: float, pi: float) -> float:
    return pi * L


def p4_kW(pi: float, alpha: float, C_F: float, c_W: float) -> float:
    """Intercept of the detection line: (1 - pi) alpha C_F + c_W."""
    return (1.0 - pi) * alpha * C_F + c_W


def p4_kC(pi: float, v: float, C_E: float, c_C: float) -> float:
    """Intercept of the provenance line: (1 - pi)(1 - v) C_E + c_C."""
    return (1.0 - pi) * (1.0 - v) * C_E + c_C


def p4_cost_w(L: float, pi: float, d: float, alpha: float, C_F: float, c_W: float) -> float:
    return pi * L * (1.0 - d) + p4_kW(pi, alpha, C_F, c_W)


def p4_cost_c(L: float, pi: float, phi: float, v: float, C_E: float, c_C: float) -> float:
    return pi * L * phi + p4_kC(pi, v, C_E, c_C)


def p4_costs(L: float, pi: float, d: float, alpha: float, C_F: float, c_W: float,
             v: float, C_E: float, c_C: float, phi: float) -> Dict[str, float]:
    return {"N": p4_cost_none(L, pi),
            "W": p4_cost_w(L, pi, d, alpha, C_F, c_W),
            "C": p4_cost_c(L, pi, phi, v, C_E, c_C)}


def p4_L_NW(pi: float, d: float, alpha: float, C_F: float, c_W: float) -> float:
    """Harm at which detection overtakes doing nothing: k_W/(pi d)."""
    return p4_kW(pi, alpha, C_F, c_W) / (pi * d)


def p4_L_NC(pi: float, phi: float, v: float, C_E: float, c_C: float) -> float:
    """Harm at which provenance overtakes doing nothing: k_C/[pi (1 - phi)]."""
    return p4_kC(pi, v, C_E, c_C) / (pi * (1.0 - phi))


def p4_L_WC(pi: float, d: float, phi: float, alpha: float, C_F: float, c_W: float,
            v: float, C_E: float, c_C: float) -> float:
    """Harm at which provenance overtakes detection: (k_C - k_W)/[pi(1 - d - phi)]."""
    kw = p4_kW(pi, alpha, C_F, c_W)
    kc = p4_kC(pi, v, C_E, c_C)
    return (kc - kw) / (pi * (1.0 - d - phi))


def p4_consistent(pi: float, d: float, phi: float, alpha: float, C_F: float, c_W: float,
                  v: float, C_E: float, c_C: float) -> bool:
    """True iff the menu N -> W -> C has a non-empty detection band: k_W(1-phi) < d k_C."""
    if d + phi >= 1.0:
        return False
    kw = p4_kW(pi, alpha, C_F, c_W)
    kc = p4_kC(pi, v, C_E, c_C)
    return kw * (1.0 - phi) < d * kc


def p4_choice(L: float, pi: float, d: float, alpha: float, C_F: float, c_W: float,
              v: float, C_E: float, c_C: float, phi: float) -> str:
    """Optimal policy at harm L: argmin of the three expected costs (tie: N, then W, C)."""
    costs = p4_costs(L, pi, d, alpha, C_F, c_W, v, C_E, c_C, phi)
    order = ("N", "W", "C")
    return min(order, key=lambda k: (costs[k], order.index(k)))


# ===========================================================================
# P4(b) — tiered detection thresholds under a false-accusation cap (Laplace)
# ===========================================================================
def p4b_alpha(t: float, b: float) -> float:
    """Laplace false-positive rate alpha(t) = (1/2) e^{-t/b} for t >= 0."""
    return 0.5 * math.exp(-t / b)


def p4b_beta(t: float, s: float, b: float) -> float:
    """Laplace miss rate beta(t) = (1/2) e^{-(s - t)/b} for 0 <= t <= s."""
    return 0.5 * math.exp(-(s - t) / b)


def p4b_t0(s: float, b: float, C_A: float, pi: float, H: float) -> float:
    """Unconstrained tier threshold: s/2 + (b/2) ln[C_A(1 - pi)/(H pi)]."""
    return 0.5 * s + 0.5 * b * math.log(C_A * (1.0 - pi) / (H * pi))


def p4b_Z(w: Sequence[float], pi: Sequence[float], H: Sequence[float],
          C_A: float) -> float:
    """Z = sum_i w_i sqrt((1 - pi_i) H_i pi_i / C_A)."""
    return sum(wi * math.sqrt((1.0 - pii) * Hi * pii / C_A)
               for wi, pii, Hi in zip(w, pi, H))


def p4b_S0(s: float, b: float, Z: float) -> float:
    """Unconstrained total false-accusation volume S_0 = (1/2) e^{-s/(2b)} Z."""
    return 0.5 * math.exp(-s / (2.0 * b)) * Z


def p4b_shift(s: float, b: float, Z: float, A_cap: float) -> float:
    """Threshold shift (b/2) ln(1 + lambda) = b ln(S_0/A_cap) if the cap binds, else 0."""
    S0 = p4b_S0(s, b, Z)
    if S0 <= A_cap:
        return 0.0
    return b * math.log(S0 / A_cap)


def p4b_binds(s: float, b: float, Z: float, A_cap: float) -> bool:
    return p4b_S0(s, b, Z) > A_cap


def p4b_thresholds(s: float, b: float, C_A: float, w: Sequence[float],
                   pi: Sequence[float], H: Sequence[float],
                   A_cap: float) -> Tuple[float, ...]:
    """Tier thresholds: t_i^0 + shift (unconstrained when the cap is slack)."""
    Z = p4b_Z(w, pi, H, C_A)
    sh = p4b_shift(s, b, Z, A_cap)
    return tuple(p4b_t0(s, b, C_A, pii, Hi) + sh for pii, Hi in zip(pi, H))


def p4b_tier_cost(t: float, s: float, b: float, C_A: float, pi: float, H: float) -> float:
    """Expected per-item cost of tier i at threshold t (0 <= t <= s)."""
    return C_A * (1.0 - pi) * p4b_alpha(t, b) + H * pi * p4b_beta(t, s, b)


def p4b_total_cost(s: float, b: float, C_A: float, w: Sequence[float],
                   pi: Sequence[float], H: Sequence[float], A_cap: float) -> float:
    """Weighted total expected cost at the optimal thresholds."""
    ts = p4b_thresholds(s, b, C_A, w, pi, H, A_cap)
    return sum(wi * p4b_tier_cost(ti, s, b, C_A, pii, Hi)
               for wi, ti, pii, Hi in zip(w, ts, pi, H))


def p4b_cap_volume(s: float, b: float, C_A: float, w: Sequence[float],
                   pi: Sequence[float], H: Sequence[float], A_cap: float) -> float:
    """Realised total false-accusation volume at the optimal thresholds."""
    ts = p4b_thresholds(s, b, C_A, w, pi, H, A_cap)
    return sum(wi * (1.0 - pii) * p4b_alpha(ti, b) for wi, ti, pii in zip(w, ts, pi))


def p4b_thresholds_closed(s: float, b: float, C_A: float, w: Sequence[float],
                          pi: Sequence[float], H: Sequence[float],
                          A_cap: float) -> Tuple[float, ...]:
    """Binding-cap closed form t_i* = b ln[(Z/(2 A_cap)) sqrt(C_A(1 - pi_i)/(H_i pi_i))]."""
    Z = p4b_Z(w, pi, H, C_A)
    return tuple(b * math.log((Z / (2.0 * A_cap)) * math.sqrt(C_A * (1.0 - pii) / (Hi * pii)))
                 for pii, Hi in zip(pi, H))


# ===========================================================================
# P5 — partial adoption: "unsigned = synthetic" threshold
# ===========================================================================
def p5_q_unsigned(a: float, pi: float, phi: float) -> float:
    """Posterior that an unsigned item is synthetic."""
    return pi * (1.0 - phi) / (pi * (1.0 - phi) + (1.0 - pi) * (1.0 - a))


def p5_q_signed(a: float, pi: float, phi: float) -> float:
    """Posterior that a signed item is authentic."""
    return (1.0 - pi) * a / ((1.0 - pi) * a + pi * phi)


def p5_a_min(qbar: float, pi: float, phi: float) -> float:
    """Adoption rate at which an unsigned item is synthetic with probability >= qbar."""
    raw = 1.0 - ((1.0 - qbar) / qbar) * pi * (1.0 - phi) / (1.0 - pi)
    return min(1.0, max(0.0, raw))


def p5_a_bad(eps: float, pi: float, phi: float) -> float:
    """Adoption rate at which the verified badge carries at most eps synthetic share."""
    return pi * phi * (1.0 - eps) / (eps * (1.0 - pi))


def p5_cost_open(pi: float, L: float) -> float:
    """Social cost per item with no signature presumption."""
    return pi * L


def p5_cost_strict(a: float, pi: float, phi: float, L: float, C_E: float,
                   c_v: float) -> float:
    """Social cost per item when unsigned items are blocked."""
    return pi * phi * L + (1.0 - a) * (1.0 - pi) * C_E + c_v


def p5_a_switch(pi: float, phi: float, L: float, C_E: float, c_v: float) -> float:
    """Adoption rate above which the strict presumption beats no presumption."""
    return 1.0 - (pi * L * (1.0 - phi) - c_v) / ((1.0 - pi) * C_E)

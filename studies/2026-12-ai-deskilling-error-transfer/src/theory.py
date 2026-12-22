"""Closed-form theory for Study 21 — high-risk AI assistance, human deskilling and
the error-transfer reversal threshold.

Five propositions:

  P1  Skill dynamics under AI assistance.  A human decision-maker's skill s_t in
      [0, 1] satisfies the deterministic mean-field recursion
          s_{t+1} = s_t + lam (1 - a) (1 - s_t) - d - gam a,
      where a is the reliance rate on the AI assistant (a fraction of decisions made
      with the assistant), lam is the restoration rate of independent practice,
      d is the per-step depreciation of skill and gam is the erosion per unit of
      reliance.  In the interior the steady state is
          s*(a) = 1 - (d + gam a) / (lam (1 - a)),
      reached monotonically at geometric factor rho(a) = 1 - lam (1 - a) whenever
      0 < lam (1 - a) < 1.  Skill collapses (s* <= 0) iff a >= a_c, where
          a_c = (lam - d) / (lam + gam)
      (and for every a >= 0 if lam <= d).  Comparative statics: s* is decreasing in
      a, d and gam and increasing in lam.

  P2  Error-transfer reversal.  The AI errs on a rare severe event with probability
      e; a human of skill s catches an AI error with probability
      v(s) = v0 + (v1 - v0) s.  The assisted team's error probability is
          E_T(a) = e [1 - v(s(a))] = e [(1 - v1) + (v1 - v0) (d + gam a)/(lam (1 - a))]
      for a < a_c and E_T(a) = e (1 - v0) for a >= a_c.  With a human-alone baseline
      error q0, let e_low = q0/(1 - v0) and e_high = q0/(1 - v(s0)) with
      s0 = 1 - d/lam.  Then the assisted team is strictly WORSE than the unassisted
      human (E_T(a) > q0) iff a > a_rev with
          a_rev = (K lam - d)/(gam + K lam),   K = [q0/e - (1 - v1)]/(v1 - v0),
      when e_low < e < e_high; for e >= e_high it is worse at every a > 0; for
      e <= e_low it is never strictly worse.  The more accurate the AI (smaller e),
      the closer a_rev moves to the collapse threshold a_c: universal safety of the
      assisted team is lost at a_rev = a_c when e = e_low.

  P3  Restoration protocol.  A blind-practice fraction r removes reliance to the
      effective rate q = a (1 - r).  To hold skill at a floor s_floor the minimum
      blind fraction is
          r_min = max{0, 1 - q_max(s_floor)/a},
          q_max(s_floor) = [lam (1 - s_floor) - d]/[gam + lam (1 - s_floor)],
      defined only for s_floor <= s0 = 1 - d/lam.  To hold the team error below a
      ceiling tau with k independent reviews, each catching an AI error with
      probability v(s), the required per-review catch probability and skill are
          v_req(k) = 1 - (tau/e)^{1/k},   s_req(k) = max{0, (v_req(k) - v0)/(v1 - v0)},
      feasible iff tau >= e (1 - v1)^k; the required blind fraction is
      r_req(k) = r_min(s_req(k)).  With blind practice cost c_B per unit fraction and
      per-reviewer cost c_k, dual review (k = 2) is cheaper than single review
      (k = 1) iff c_k < c_B [r_req(1) - r_req(2)].

  P4  Risk-tiered allocation (KKT).  n decision tiers carry baseline expected harms
      h_1, ..., h_n.  Allocating review/training budget x_i >= 0 (sum x_i <= B)
      reduces tier i harm to h_i exp(-kappa x_i).  The minimum residual harm is the
      water-filling solution
          x_i* = (1/kappa) ln(h_i / h_cut)  for h_i > h_cut,  else 0,
          h_cut = exp( (sum_{i in A} ln h_i - kappa B) / |A| ),
      with active set A = {i : h_i > h_cut}; the residual is R* = sum_i min{h_i, h_cut}
      and the tier-blind uniform allocation x_i = B/n leaves
      R_unif = sum_i h_i exp(-kappa B/n) >= R*.  The shadow price of budget is
      -dR*/dB = kappa h_cut, and dR*/dh_i = h_cut/h_i for an active tier (< 1) and 1
      for an inactive one.

  P5  Recovery transient and safe reliance ceiling.  From an initial skill s_start
      under effective reliance a1 < a_c the skill follows
          s_t = s*(a1) + rho_1^t (s_start - s*(a1)),   rho_1 = 1 - lam (1 - a1),
      with half-life t_half = ln(1/2)/ln rho_1 and first time to a floor s_floor
      t_reach = ln[(s_floor - s*(a1))/(s_start - s*(a1))] / ln rho_1.  Restoring
      skill with blind fraction r and k reviews raises the largest reliance at which
      the error ceiling tau still holds to
          a_max(r, k) = min{1, q_safe(k)/(1 - r)},   q_safe(k) = q_max(s_req(k)),
      where q_safe(k) = 1 when s_req(k) = 0 (no ceiling restriction) and a_max
      increases in r and k, decreases in e and increases in tau.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Sequence, Tuple


# ---------------------------------------------------------------------------
# parameters
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Params:
    # P1 — skill dynamics
    lam: float = 0.40          # restoration rate of independent practice
    d: float = 0.05            # per-step depreciation of skill
    gam: float = 0.15          # erosion per unit of AI reliance
    a: float = 0.40            # baseline reliance rate
    # P2 — error transfer
    v0: float = 0.10           # catch probability at zero skill
    v1: float = 0.80           # catch probability at full skill
    q0: float = 0.02           # human-alone error probability (baseline)
    e: float = 0.03            # AI severe-error probability
    # P3 — restoration protocol
    s_floor: float = 0.60      # skill floor
    target: float = 0.01       # team error ceiling tau
    c_blind: float = 1.0       # cost per unit of blind-practice fraction
    c_rev: float = 0.5         # cost per extra independent reviewer
    # P4 — tiered allocation
    H4: Tuple[float, float, float, float] = (100.0, 60.0, 30.0, 10.0)
    kappa: float = 1.0         # curvature of the allocation benefit
    B: float = 4.0             # budget of review/training units
    # P5 — transient and ceiling
    s_init: float = 0.10       # deskilled starting skill
    T_trans: int = 30          # transient horizon (steps)
    r_prot: float = 0.20       # baseline blind fraction of the protocol
    k_prot: int = 2            # baseline number of independent reviews

    def as_dict(self) -> Dict:
        return asdict(self)


P = Params()


# ===========================================================================
# P1 — skill dynamics
# ===========================================================================
def skill_star(a: float, lam: float, d: float, gam: float) -> float:
    """Interior steady state s*(a) = 1 - (d + gam a)/(lam (1 - a)); a < 1."""
    if a >= 1.0:
        return float("-inf")
    return 1.0 - (d + gam * a) / (lam * (1.0 - a))


def a_crit(lam: float, d: float, gam: float) -> float:
    """Reliance threshold a_c = (lam - d)/(lam + gam) (<= 0 when lam <= d)."""
    return (lam - d) / (lam + gam)


def s_unassisted(lam: float, d: float) -> float:
    """Unassisted steady state s0 = max(0, 1 - d/lam)."""
    if lam <= 0.0:
        return 0.0
    return max(0.0, 1.0 - d / lam)


def is_collapsed(a: float, lam: float, d: float, gam: float) -> bool:
    """True iff the mean-field steady state is zero (a >= a_c, or lam <= d)."""
    if lam <= d:
        return True
    return a >= a_crit(lam, d, gam)


def skill_steady(a: float, lam: float, d: float, gam: float) -> float:
    """Clamped steady-state skill max(0, s*(a)); 0 for a >= a_c or a >= 1."""
    if a >= 1.0 or is_collapsed(a, lam, d, gam):
        return 0.0
    return skill_star(a, lam, d, gam)


def skill_drift(s: float, a: float, lam: float, d: float, gam: float) -> float:
    """One-step deterministic drift Delta s = lam(1-a)(1-s) - d - gam a."""
    return lam * (1.0 - a) * (1.0 - s) - d - gam * a


def skill_step(s: float, a: float, lam: float, d: float, gam: float) -> float:
    """One deterministic mean-field step (clamped at zero)."""
    return max(0.0, s + skill_drift(s, a, lam, d, gam))


def conv_factor(a: float, lam: float, d: float = 0.0, gam: float = 0.0) -> float:
    """Geometric convergence factor rho(a) = 1 - lam (1 - a) of the affine map."""
    return 1.0 - lam * (1.0 - a)


def skill_transient(s_start: float, t: float, a: float, lam: float, d: float,
                    gam: float) -> float:
    """Interior transient s_t = s*(a) + rho(a)^t (s_start - s*(a)); requires a < a_c."""
    if is_collapsed(a, lam, d, gam):
        raise ValueError("transient formula requires a < a_c (interior)")
    ss = skill_star(a, lam, d, gam)
    return ss + conv_factor(a, lam, d, gam) ** t * (s_start - ss)


def recovery_halflife(a: float, lam: float) -> float:
    """Continuous half-life t_{1/2} = ln(1/2)/ln rho(a) for 0 < rho < 1."""
    rho = conv_factor(a, lam)
    if not (0.0 < rho < 1.0):
        raise ValueError("half-life needs 0 < rho(a) < 1")
    return math.log(0.5) / math.log(rho)


def recovery_time_cont(s_start: float, s_floor: float, a: float, lam: float, d: float,
                       gam: float) -> Optional[float]:
    """Continuous time to reach s_floor from s_start under reliance a (< a_c)."""
    if s_floor <= s_start:
        return 0.0
    if is_collapsed(a, lam, d, gam):
        return None
    ss = skill_star(a, lam, d, gam)
    if s_floor >= ss:
        return None
    rho = conv_factor(a, lam, d, gam)
    if not (0.0 < rho < 1.0):
        return None
    return math.log((s_floor - ss) / (s_start - ss)) / math.log(rho)


def recovery_time_steps(s_start: float, s_floor: float, a: float, lam: float, d: float,
                        gam: float) -> Optional[int]:
    """Smallest integer t with s_t >= s_floor; None when unreachable."""
    tc = recovery_time_cont(s_start, s_floor, a, lam, d, gam)
    if tc is None:
        return None
    if tc <= 0.0:
        return 0
    return int(math.ceil(tc - 1e-12))


# ===========================================================================
# P2 — error-transfer reversal
# ===========================================================================
def catch_prob(s: float, v0: float, v1: float) -> float:
    """Catch probability v(s) = v0 + (v1 - v0) s (clamped to [0, 1])."""
    return min(1.0, max(0.0, v0 + (v1 - v0) * s))


def team_error(a: float, e: float, v0: float, v1: float, lam: float, d: float,
               gam: float, k: float = 1.0) -> float:
    """Team error probability E_T(a) = e [1 - v(s(a))]^k with effective reliance a."""
    s = skill_steady(a, lam, d, gam)
    v = catch_prob(s, v0, v1)
    return e * max(0.0, 1.0 - v) ** k


def e_low(q0: float, v0: float) -> float:
    """AI error rate below which the assisted team is never strictly worse: q0/(1-v0)."""
    return q0 / (1.0 - v0)


def e_high(q0: float, v0: float, v1: float, lam: float, d: float) -> float:
    """AI error rate above which the assisted team is worse at every a > 0."""
    s0 = s_unassisted(lam, d)
    return q0 / (1.0 - catch_prob(s0, v0, v1))


def reversal_K(e: float, q0: float, v0: float, v1: float) -> float:
    """K = [q0/e - (1 - v1)]/(v1 - v0)."""
    return (q0 / e - (1.0 - v1)) / (v1 - v0)


def reversal_threshold(e: float, q0: float, v0: float, v1: float, lam: float,
                       d: float, gam: float) -> Optional[float]:
    """Reversal reliance threshold a_rev.

    None  -> the assisted team is never strictly worse than the unassisted human
             (e <= e_low);
    0.0   -> reversal holds at every a > 0 (e >= e_high);
    other -> reversal iff a > a_rev (e_low < e < e_high), with a_rev in (0, a_c).
    """
    if e <= e_low(q0, v0):
        return None
    if e >= e_high(q0, v0, v1, lam, d):
        return 0.0
    K = reversal_K(e, q0, v0, v1)
    return (K * lam - d) / (gam + K * lam)


def reversal_regime(e: float, q0: float, v0: float, v1: float, lam: float,
                    d: float) -> str:
    """'none' | 'threshold' | 'all' regime of the error-transfer reversal."""
    if e <= e_low(q0, v0):
        return "none"
    if e >= e_high(q0, v0, v1, lam, d):
        return "all"
    return "threshold"


# ===========================================================================
# P3 — restoration protocol
# ===========================================================================
def q_max(s_floor: float, lam: float, d: float, gam: float) -> float:
    """Largest effective reliance keeping skill >= s_floor:
    [lam (1 - s_floor) - d]/[gam + lam (1 - s_floor)]."""
    z = lam * (1.0 - s_floor)
    return (z - d) / (gam + z)


def blind_fraction(s_floor: float, a: float, lam: float, d: float,
                   gam: float) -> Optional[float]:
    """Minimum blind-practice fraction r = max{0, 1 - q_max(s_floor)/a}.

    None when s_floor > s0 = 1 - d/lam (unreachable even with no AI).
    """
    if s_floor <= 0.0:
        return 0.0
    s0 = s_unassisted(lam, d)
    if lam <= d or s_floor > s0:
        return None
    if a <= 0.0:
        return 0.0
    qm = q_max(s_floor, lam, d, gam)
    return max(0.0, min(1.0, 1.0 - qm / a))


def v_req(target: float, e: float, k: float) -> float:
    """Required per-review catch probability 1 - (tau/e)^{1/k} (0 if tau >= e)."""
    if target >= e:
        return 0.0
    return 1.0 - (target / e) ** (1.0 / k)


def s_req(target: float, e: float, k: float, v0: float, v1: float) -> Optional[float]:
    """Skill needed for v(s) >= v_req(k); None when infeasible (v_req > v1).

    Returns 0.0 when v_req <= v0 (no skill required by the ceiling).
    """
    vr = v_req(target, e, k)
    if vr > v1 + 1e-15:
        return None
    return max(0.0, (vr - v0) / (v1 - v0))


def r_req(target: float, e: float, k: float, a: float, v0: float, v1: float,
          lam: float, d: float, gam: float) -> Optional[float]:
    """Blind fraction r_req(k) = r_min(s_req(k)); None when no protocol exists."""
    sr = s_req(target, e, k, v0, v1)
    if sr is None:
        return None
    return blind_fraction(sr, a, lam, d, gam)


def c_rev_switch(target: float, e: float, a: float, v0: float, v1: float,
                 lam: float, d: float, gam: float, c_blind: float) -> Optional[float]:
    """Per-reviewer cost c_k* = c_B [r_req(1) - r_req(2)] at which dual review ties
    single review."""
    r1 = r_req(target, e, 1.0, a, v0, v1, lam, d, gam)
    r2 = r_req(target, e, 2.0, a, v0, v1, lam, d, gam)
    if r1 is None or r2 is None:
        return None
    return c_blind * (r1 - r2)


# ===========================================================================
# P4 — risk-tiered allocation (KKT water-filling)
# ===========================================================================
def tiered_allocate(B: float, harms: Sequence[float], kappa: float) -> Dict:
    """Water-filling allocation: x_i = ln(h_i/h_cut)/kappa for h_i > h_cut, else 0."""
    hs = [float(h) for h in harms]
    n = len(hs)
    if any(h <= 0.0 for h in hs):
        raise ValueError("harms must be positive")
    if B < 0.0:
        raise ValueError("budget must be non-negative")
    order = sorted(range(n), key=lambda i: -hs[i])
    chosen = None
    for m in range(1, n + 1):
        idx = order[:m]
        S = sum(math.log(hs[i]) for i in idx)
        h_cut = math.exp((S - kappa * B) / m)
        if h_cut <= hs[idx[-1]] + 1e-12 and (m == n or h_cut >= hs[order[m]] - 1e-12):
            chosen = (m, idx, h_cut)
            break
    if chosen is None:                                   # pragma: no cover - defensive
        raise ValueError("no consistent active set")
    m, idx, h_cut = chosen
    active = set(idx)
    x = [(math.log(hs[i] / h_cut) / kappa if i in active else 0.0) for i in range(n)]
    x = [max(0.0, xi) for xi in x]
    residual = sum(min(hs[i], h_cut) for i in range(n))
    baseline = sum(hs)
    return {"x": x, "h_cut": h_cut, "active": sorted(active), "residual": residual,
            "baseline": baseline, "reduction": baseline - residual,
            "eta": kappa * h_cut}


def uniform_allocate(B: float, harms: Sequence[float], kappa: float) -> Dict:
    """Tier-blind uniform allocation x_i = B/n."""
    hs = [float(h) for h in harms]
    n = len(hs)
    x = B / n
    residual = sum(h * math.exp(-kappa * x) for h in hs)
    baseline = sum(hs)
    return {"x": [x] * n, "residual": residual, "baseline": baseline,
            "reduction": baseline - residual}


# ===========================================================================
# P5 — recovery transient and safe reliance ceiling
# ===========================================================================
def q_safe(k: float, target: float, e: float, v0: float, v1: float, lam: float,
           d: float, gam: float) -> Optional[float]:
    """Largest effective reliance meeting the error ceiling with k reviews.

    None when the ceiling is infeasible (target < e (1 - v1)^k) or when the skill
    it needs exceeds the unassisted steady state s0; 1.0 when no skill is needed
    (s_req = 0).  Otherwise q_max(s_req(k)).
    """
    sr = s_req(target, e, k, v0, v1)
    if sr is None:
        return None
    if sr <= 0.0:
        return 1.0
    s0 = s_unassisted(lam, d)
    if lam <= d or sr > s0:
        return None
    return max(0.0, q_max(sr, lam, d, gam))


def reliance_ceiling(r: float, k: float, target: float, e: float, v0: float, v1: float,
                     lam: float, d: float, gam: float) -> Optional[float]:
    """a_max(r, k) = min{1, q_safe(k)/(1 - r)}; None when infeasible."""
    q = q_safe(k, target, e, v0, v1, lam, d, gam)
    if q is None:
        return None
    if r >= 1.0:
        return 1.0
    return min(1.0, q / (1.0 - r))

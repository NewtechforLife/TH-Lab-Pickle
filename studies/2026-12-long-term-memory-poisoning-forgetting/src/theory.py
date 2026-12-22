"""Closed-form theory for Study 20 — long-term memory of a single-user AI assistant.

Five propositions:

  P1  Memory salience in the linear regime.  A memory item's salience x_t decays
      by rho per step and is reinforced by a factor (1 + beta*alpha) whenever it
      is retrieved (probability p).  Then E[x_t] = x0 [rho (1 + beta*alpha*p)]^t,
      so salience grows in expectation iff p > p_c = (1-rho)/(rho*alpha*beta).
      Almost surely (1/t) ln x_t -> ln rho + p ln(1 + beta*alpha), so the typical
      item grows iff p > p_c^typ = -ln(rho)/ln(1 + beta*alpha).  Since
      ln(1+beta*alpha*p) is concave with value 0 at p=0 and ln(1+beta*alpha) at
      p=1, p_c <= 1 iff p_c^typ <= 1, and whenever p_c <= 1 the chord inequality
      gives p_c^typ >= p_c (strict for alpha>0); if p_c > 1 then p_c^typ > 1 and
      no probability meets either criterion.  A provenance quarantine with
      reinforcement factor beta blocks fixation iff beta <= beta_c = (1-rho)/(rho alpha p)
      (mean) or beta <= beta_c^typ = (rho^{-1/p} - 1)/alpha (typical).  The
      discounted expected exposure is closed form, and the half-life is
      ln 2 / (-ln G) for G = rho(1 + beta*alpha*p) < 1.

  P2  Saturating attention: the separatrix.  If the retrieval probability is
      p*x/(x+c) (attention share x/(x+c)), the mean-field map
          x_{t+1} = rho x_t (1 + beta*alpha*p x_t/(x_t+c))
      has F(x)/x increasing from rho to rho(1+beta*alpha*p).  Hence for
      p <= p_c every x0 decays to zero; for p > p_c the positive fixed point
      x_sep = c(1-rho)/(rho*beta*alpha*p - (1-rho)) separates seeds that decay
      (x0 < x_sep) from seeds that grow without bound (x0 > x_sep).

  P3  Cascade erasure on a provenance tree.  Each summary has Pois(b) children
      and keeps a fraction sigma of its parent's content, so the expected content
      mass at depth d is x^d with x = b*sigma; provenance edges are recorded with
      probability c.  Deleting the root and every descendant reachable through
      recorded edges up to depth D leaves expected residual
          R_H(D,c) = x(1-x^H)/(1-x) - y(1-y^{min(D,H)})/(1-y),  y = xc,
      which in the infinite-depth limit is x/(1-x) - y(1-y^D)/(1-y); it vanishes
      iff c=1 and D -> infinity.  The completeness needed for residual <= eps is
      c_min(eps) = [x - eps(1-x)]/[x(1 - eps(1-x))], and with c=1 the depth
      needed is D_min = ceil( ln[eps(1-x)]/ln x - 1 ).

  P4  Context gate.  A retrieval gate passes a memory when its context-similarity
      score S >= tau, with S ~ Exp(lambda_A) in an authorised context and
      S ~ Exp(lambda_F) in a foreign one (kappa = lambda_F/lambda_A > 1).  Then
      recall u(tau) = e^{-lambda_A tau}, leakage l(tau) = e^{-lambda_F tau}, and
      the leakage-recall frontier is l = u^kappa.  For value v of a correct
      recall and harm h of a leak, the expected cost v(1-u) + h l is minimised at
      tau* = max{0, ln(h kappa/v)/(lambda_A (kappa-1))}; the interior optimum has
      u* = (v/(h kappa))^{1/(kappa-1)}, l* = (v/(h kappa))^{kappa/(kappa-1)} and
      C* = v - v u* (1 - 1/kappa).

  P5  Sensitivity-tiered privacy-utility frontier.  With T tiers of value V_t,
      leak harm H_t and exponent kappa_t > 1, choosing per-tier recall
      u_t in [0,1] to maximise sum_t V_t u_t subject to sum_t H_t u_t^{kappa_t} <= B
      is a convex programme.  Its KKT point is
          u_t* = min{1, (V_t/(eta H_t kappa_t))^{1/(kappa_t-1)}},
      with multiplier eta solving the leak budget; when all kappa_t = kappa the
      closed form is eta = (sum_{t in I} a_t / (B - sum_{t in C} H_t))^{(kappa-1)/kappa}
      with a_t = H_t (V_t/(kappa H_t))^{kappa/(kappa-1)}, and the tier-blind
      uniform allocation u_t = (B/sum_t H_t)^{1/kappa} is weakly dominated.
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
    # Part 1 & 2 — memory salience (poisoning)
    rho: float = 0.90                    # per-step retention (decay) factor
    alpha: float = 0.50                  # salience boost fraction on retrieval
    p_ret: float = 0.24                  # per-step retrieval probability (baseline)
    beta: float = 1.0                    # provenance quarantine multiplier
    c_att: float = 1.0                   # attention saturation scale
    x0: float = 1.0                      # initial salience of the seeded memory
    gamma: float = 0.90                  # discount factor for cumulative exposure
    # Part 3 — cascade erasure
    b_br: float = 1.2                    # mean derived-summary children per round
    sigma: float = 0.35                  # content retention per summarisation level
    c_prov: float = 0.5                  # provenance completeness (edge recorded)
    D_cas: int = 2                       # cascade deletion depth (baseline)
    H_gen: int = 40                      # maximum summary generation depth
    eps_res: float = 0.05                # residual target for c_min / D_min
    # Part 4 — context gate (single type)
    lam_ok: float = 1.0                  # authorised-context score rate lambda_A
    lam_bad: float = 3.0                 # foreign-context score rate lambda_F
    v_val: float = 1.0                   # value of a correct recall
    h_harm: float = 10.0                 # harm of a leak
    tau_gate: float = 1.7006             # baseline threshold (= tau* of P4)
    # Part 5 — sensitivity-tiered frontier
    V5: Tuple[float, float, float] = (50.0, 30.0, 20.0)
    H5: Tuple[float, float, float] = (100.0, 20.0, 5.0)
    kappa5: float = 2.0                  # common leakage exponent (baseline)
    B_leak: float = 10.0                 # leakage budget (baseline)

    def as_dict(self) -> Dict:
        return asdict(self)


P = Params()


# ===========================================================================
# Part 1 — linear salience dynamics (Proposition 1)
# ===========================================================================
def mean_growth(rho: float, alpha: float, p: float, beta: float = 1.0) -> float:
    """Expected salience multiplier per step G = rho (1 + beta alpha p)."""
    return rho * (1.0 + beta * alpha * p)


def p_crit_mean(rho: float, alpha: float, beta: float = 1.0) -> float:
    """Retrieval probability above which E[x_t] grows: (1-rho)/(rho alpha beta)."""
    return (1.0 - rho) / (rho * alpha * beta)


def log_growth_rate(rho: float, alpha: float, p: float, beta: float = 1.0) -> float:
    """Almost-sure log-growth rate ln rho + p ln(1 + beta alpha)."""
    return math.log(rho) + p * math.log(1.0 + beta * alpha)


def p_crit_typ(rho: float, alpha: float, beta: float = 1.0) -> float:
    """Retrieval probability above which the typical path grows: -ln rho / ln(1+beta alpha)."""
    return -math.log(rho) / math.log(1.0 + beta * alpha)


def salience_mean(x0: float, t: int, rho: float, alpha: float, p: float,
                  beta: float = 1.0) -> float:
    return x0 * mean_growth(rho, alpha, p, beta) ** t


def half_life(rho: float, alpha: float, p: float, beta: float = 1.0) -> Optional[float]:
    """Steps for E[x_t] to halve; None when G >= 1."""
    g = mean_growth(rho, alpha, p, beta)
    if g >= 1.0:
        return None
    return math.log(2.0) / (-math.log(g))


def discounted_exposure(x0: float, rho: float, alpha: float, p: float,
                        gamma: float, beta: float = 1.0, T: Optional[int] = None) -> float:
    """sum_{t=0}^{T} gamma^t E[x_t] (T = None -> infinite horizon)."""
    q = gamma * mean_growth(rho, alpha, p, beta)
    if T is None:
        if q >= 1.0:
            return float("inf")
        return x0 / (1.0 - q)
    if abs(1.0 - q) < 1e-15:
        return x0 * (T + 1)
    return x0 * (1.0 - q ** (T + 1)) / (1.0 - q)


def beta_crit_mean(rho: float, alpha: float, p: float) -> float:
    """Quarantine multiplier below which mean fixation is blocked."""
    return (1.0 - rho) / (rho * alpha * p)


def beta_crit_typ(rho: float, alpha: float, p: float) -> float:
    """Quarantine multiplier below which typical fixation is blocked."""
    return (rho ** (-1.0 / p) - 1.0) / alpha


# ===========================================================================
# Part 2 — saturating attention: the separatrix (Proposition 2)
# ===========================================================================
def att_map(x: float, rho: float, alpha: float, p: float, c: float,
            beta: float = 1.0) -> float:
    """Mean-field map x_{t+1} = rho x (1 + beta alpha p x/(x+c))."""
    return rho * x * (1.0 + beta * alpha * p * x / (x + c))


def x_separatrix(rho: float, alpha: float, p: float, c: float,
                 beta: float = 1.0) -> Optional[float]:
    """Positive fixed point when p > p_crit_mean; None otherwise."""
    den = rho * beta * alpha * p - (1.0 - rho)
    # tolerance absorbs floating round-off at p = p_c (den ~ 1e-17)
    if den <= 1e-14 * max(1.0, rho * beta * alpha * p):
        return None
    return c * (1.0 - rho) / den


def att_fixates(x0: float, rho: float, alpha: float, p: float, c: float,
                beta: float = 1.0) -> bool:
    """Deterministic classification: x0 > x_separatrix (p > p_crit) fixates."""
    xs = x_separatrix(rho, alpha, p, c, beta)
    return xs is not None and x0 > xs


def log_uniform_tail(thresh: float, lo: float, hi: float) -> float:
    """P(X > thresh) for X log-uniform on [lo, hi]."""
    if thresh <= lo:
        return 1.0
    if thresh >= hi:
        return 0.0
    return (math.log(hi) - math.log(thresh)) / (math.log(hi) - math.log(lo))


# ===========================================================================
# Part 3 — cascade erasure on a provenance tree (Proposition 3)
# ===========================================================================
def cascade_total(x: float, H: int) -> float:
    """Expected derived content mass sum_{d=1}^{H} x^d (root excluded)."""
    if H <= 0:
        return 0.0
    if abs(1.0 - x) < 1e-15:
        return float(H)
    return x * (1.0 - x ** H) / (1.0 - x)


def cascade_residual(x: float, c: float, D: int, H: int) -> float:
    """Expected residual content after cascade deletion (depth D, completeness c).

    R_H(D,c) = x(1-x^H)/(1-x) - y(1-y^{min(D,H)})/(1-y),  y = x c.
    """
    if H <= 0:
        return 0.0
    total = cascade_total(x, H)
    Dp = max(0, min(int(D), int(H)))
    if Dp == 0:
        return total
    y = x * c
    if abs(1.0 - y) < 1e-15:
        sub = float(Dp)
    else:
        sub = y * (1.0 - y ** Dp) / (1.0 - y)
    return total - sub


def cascade_residual_inf(x: float, c: float, D: int) -> float:
    """Infinite-depth residual R_inf(D,c) = x/(1-x) - y(1-y^D)/(1-y) (x<1)."""
    if x >= 1.0:
        return float("inf")
    total = x / (1.0 - x)
    if D <= 0:
        return total
    y = x * c
    if abs(1.0 - y) < 1e-15:
        sub = float(D)
    else:
        sub = y * (1.0 - y ** D) / (1.0 - y)
    return total - sub


def c_min_for_eps(x: float, eps: float) -> float:
    """Provenance completeness so that R_inf(inf, c) <= eps (x < 1).

    c_min = [x - eps(1-x)] / [x (1 - eps(1-x))]; 0 if eps >= x/(1-x).
    """
    if x >= 1.0:
        return 1.0
    total = x / (1.0 - x)
    if eps >= total:
        return 0.0
    num = x - eps * (1.0 - x)
    den = x * (1.0 - eps * (1.0 - x))
    return num / den


def D_min_for_eps(x: float, eps: float) -> int:
    """Minimum cascade depth with perfect provenance (c=1) for residual <= eps."""
    if x >= 1.0:
        raise ValueError("D_min needs x < 1")
    if eps >= float("inf"):
        return 0
    val = math.log(eps * (1.0 - x)) / math.log(x) - 1.0
    d = math.ceil(val - 1e-12)
    return max(0, int(d))


# ===========================================================================
# Part 4 — context gate: leakage-recall frontier (Proposition 4)
# ===========================================================================
def gate_recall(tau: float, lam_ok: float) -> float:
    return math.exp(-lam_ok * tau)


def gate_leak(tau: float, lam_bad: float) -> float:
    return math.exp(-lam_bad * tau)


def roc_kappa(lam_ok: float, lam_bad: float) -> float:
    return lam_bad / lam_ok


def leak_from_recall(u: float, kappa: float) -> float:
    """Frontier l = u^kappa."""
    return u ** kappa


def gate_cost(tau: float, v: float, h: float, lam_ok: float, lam_bad: float) -> float:
    """Expected cost v (1 - u(tau)) + h l(tau)."""
    return v * (1.0 - gate_recall(tau, lam_ok)) + h * gate_leak(tau, lam_bad)


def gate_tau_opt(v: float, h: float, lam_ok: float, lam_bad: float) -> float:
    """Optimal threshold tau* = max{0, ln(h kappa / v) / (lam_bad - lam_ok)}."""
    kappa = roc_kappa(lam_ok, lam_bad)
    if kappa <= 1.0:
        return 0.0
    z = h * kappa / v
    if z <= 1.0:
        return 0.0
    return math.log(z) / (lam_bad - lam_ok)


def gate_opt(v: float, h: float, lam_ok: float, lam_bad: float) -> Dict:
    """Closed-form optimum of the single-context gate."""
    kappa = roc_kappa(lam_ok, lam_bad)
    tau = gate_tau_opt(v, h, lam_ok, lam_bad)
    interior = (kappa > 1.0 and h * kappa > v)
    if interior:
        u = (v / (h * kappa)) ** (1.0 / (kappa - 1.0))
        ell = u ** kappa
        cost = v - v * u * (1.0 - 1.0 / kappa)
    else:
        u, ell, cost = 1.0, 1.0, h
    return {"tau": tau, "u": u, "leak": ell, "cost": cost, "interior": interior,
            "cost_isolate": v, "cost_share": h}


# ===========================================================================
# Part 5 — sensitivity-tiered privacy-utility frontier (Proposition 5)
# ===========================================================================
def kappas_of(P: Params) -> Tuple[float, ...]:
    """Per-tier leakage exponents (scalar kappa5 is broadcast to every tier)."""
    k = P.kappa5
    if isinstance(k, (tuple, list)):
        return tuple(float(x) for x in k)
    return tuple([float(k)] * len(P.V5))


def _tier_u_closed(V: float, H: float, k: float, eta: float) -> float:
    """u_t = min{1, (V/(eta H k))^{1/(k-1)}}."""
    z = V / (eta * H * k)
    if z >= 1.0:
        return 1.0
    return z ** (1.0 / (k - 1.0))


def frontier_leak_at_eta(eta: float, P: Params = P) -> float:
    tot = 0.0
    for V, H, k in zip(P.V5, P.H5, kappas_of(P)):
        u = _tier_u_closed(V, H, k, eta)
        tot += H * u ** k
    return tot


def frontier_eta_bisect(B: float, P: Params = P,
                        lo: float = 1e-12, hi: float = 1e12) -> float:
    """Unique multiplier eta (decreasing in B) solving leak(eta) = B."""
    if B >= sum(P.H5):
        return 0.0
    if B <= 0.0:
        return float("inf")
    for _ in range(300):
        mid = math.sqrt(lo * hi)
        if frontier_leak_at_eta(mid, P) > B:
            lo = mid
        else:
            hi = mid
    return math.sqrt(lo * hi)


def frontier_solve(B: float, P: Params = P) -> Dict:
    """Solve the tiered frontier for a common exponent (closed form) or general kappa."""
    kappas = kappas_of(P)
    common = max(kappas) - min(kappas) < 1e-12
    T = len(P.V5)
    if B <= 0.0:
        u = [0.0] * T
        return {"eta": float("inf"), "u": u, "utility": 0.0, "leak": 0.0,
                "capped": [], "interior": list(range(T)), "closed": False,
                "common": common}
    if B >= sum(P.H5):
        u = [1.0] * T
        return {"eta": 0.0, "u": u, "utility": float(sum(P.V5)),
                "leak": float(sum(P.H5)), "capped": list(range(T)), "interior": [],
                "closed": True, "common": common}
    if not common:
        eta = frontier_eta_bisect(B, P)
        u = [_tier_u_closed(V, H, k, eta) for V, H, k in zip(P.V5, P.H5, kappas)]
        util = sum(V * ui for V, ui in zip(P.V5, u))
        leak = sum(H * ui ** k for H, ui, k in zip(P.H5, u, kappas))
        return {"eta": eta, "u": u, "utility": util, "leak": leak,
                "capped": [t for t in range(T) if u[t] >= 1.0 - 1e-14],
                "interior": [t for t in range(T) if u[t] < 1.0 - 1e-14],
                "closed": False, "common": False}
    # common kappa: closed form over the active set (capped tiers C, interior I)
    k = kappas[0]
    T = len(P.V5)
    a = [H * (V / (k * H)) ** (k / (k - 1.0)) for V, H in zip(P.V5, P.H5)]
    best = None
    for mask in range(1 << T):
        C = [t for t in range(T) if mask >> t & 1]
        I = [t for t in range(T) if not (mask >> t & 1)]
        B_res = B - sum(P.H5[t] for t in C)
        if not I:
            if B_res >= -1e-12:   # all tiers capped (only possible if B = sum H)
                cand = {"eta": 0.0, "u": [1.0] * T, "capped": list(range(T)),
                        "interior": [], "closed": True, "common": True}
                cand["utility"] = float(sum(P.V5))
                cand["leak"] = float(sum(P.H5))
                if best is None:
                    best = cand
            continue
        if B_res <= 0.0:
            continue
        eta = (sum(a[t] for t in I) / B_res) ** ((k - 1.0) / k)
        u = [1.0] * T
        ok = True
        for t in I:
            ut = (P.V5[t] / (k * eta * P.H5[t])) ** (1.0 / (k - 1.0))
            if not (0.0 < ut < 1.0 + 1e-12):
                ok = False
                break
            u[t] = ut
        if not ok:
            continue
        for t in C:
            # capped tier must want u >= 1 at this eta: V/(eta H k) >= 1
            if P.V5[t] / (k * eta * P.H5[t]) < 1.0 - 1e-10:
                ok = False
                break
        if not ok:
            continue
        cand = {"eta": eta, "u": u, "capped": C, "interior": I,
                "closed": True, "common": True,
                "utility": float(sum(V * ui for V, ui in zip(P.V5, u))),
                "leak": float(sum(H * ui ** k for H, ui in zip(P.H5, u)))}
        if best is None or cand["utility"] > best["utility"] + 1e-12:
            best = cand
    if best is None:
        raise RuntimeError("no active-set solution for B=%r" % (B,))
    return best


def uniform_recall(B: float, P: Params = P) -> float:
    """Tier-blind recall solving sum_t H_t u^kappa_t = B (common kappa: (B/sum H)^(1/k))."""
    kappas = kappas_of(P)
    if max(kappas) - min(kappas) < 1e-12:
        if B <= 0.0:
            return 0.0
        if B >= sum(P.H5):
            return 1.0
        return (B / sum(P.H5)) ** (1.0 / kappas[0])
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        leak = sum(H * mid ** k for H, k in zip(P.H5, kappas))
        if leak > B:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def uniform_solution(B: float, P: Params = P) -> Dict:
    u = uniform_recall(B, P)
    return {"u": u, "utility": u * float(sum(P.V5)),
            "leak": sum(H * u ** k for H, k in zip(P.H5, kappas_of(P)))}

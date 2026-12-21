"""Closed-form theory for Study 19 — least-privilege delegation for AI agents.

Four propositions:

  P1  Static tiered permissions: the safety-utility Pareto frontier of a T-tier
      grant policy is the upper boundary of the Minkowski sum of T segments;
      sorted by harm-per-utility kappa_t = H_t / U_t its vertices are the prefix
      sums, its slope is dU/dB = 1/kappa_k on segment k, and the dual rule
      grants tier t iff kappa_t < 1/lambda.  A blanket (single-switch) policy is
      the straight line U = B / kappa_bar and is weakly dominated.

  P2  Just-in-time leases: with a Bernoulli justified use (rate p) and a lease
      of L task steps, the active fraction is x(L) = 1 - q^L, the approval rate
      is r(L) = p q^(L-1) (q = 1 - p).  With per-approval cost c_a and a
      quadratic fatigue cost c_f r^2 the expected cost per task is
          C(L) = lam_a h [1 - (1 - alpha) q^L] + c_a p q^(L-1) + c_f p^2 q^(2L-2),
      which is convex in y = q^(L-1); its optimum is the clipped closed form
      y* = [lam_a h (1-alpha) q - p c_a] / (2 c_f p^2).

  P3  Chained tool calls: a compromised call spawns Poisson(b) secondary calls;
      each passes scope separation (s) and an approval gate (coverage g,
      detection d) with probability (1-s)(1-gd) and transmits with tau.  The
      effective reproduction number is R = tau b (1-s)(1-gd); propagation is
      supercritical iff R > 1, the critical gate coverage is
      g_c = max(0, 1 - 1/(tau b (1-s)))/d, and the critical scope separation is
      s_c = max(0, 1 - 1/(tau b (1-gd))).  For R > 1 the extinction probability
      is q = -W_0(-R e^{-R})/R; for R < 1 the expected total number of
      compromised calls is 1/(1-R).  On a linear chain with heterogeneous gate
      detection d_i, k gates (equal cost) minimise the reach probability when
      placed on the k largest d_i (rearrangement).

  P4  Approval fatigue and KKT allocation: a tier-t gate with approval load
      lambda_t has coverage g_t = min(1, lambda_t/f_t) and detection
      d_t = d_{t,0}/(1 + lambda_t/lam0).  Minimising the residual harm
          R(lambda) = sum_t H_t [1 - g_t (lambda_t) d_t(lambda_t)]
      subject to sum_t lambda_t <= A, 0 <= lambda_t <= f_t is a water-filling
      problem with convex residual on [0, f_t]: interior tiers satisfy
      lambda_t = lam0 (sqrt(a_t/mu) - 1) with a_t = H_t d_{t,0}/f_t, capped
      tiers sit at lambda_t = f_t (coverage ceiling), zero tiers have
      a_t <= mu, and mu = [lam0 sum_{t in I} sqrt(a_t) / (A - sum_{t in C} f_t
      + |I| lam0)]^2.  When the layout is slack (sum_t f_t <= A) every tier is
      capped at f_t.  A tier loaded beyond f_t cannot exist: coverage is 1 and
      further load only lowers detection, so the upper bound is binding.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy.special import lambertw


# ---------------------------------------------------------------------------
# parameters
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Params:
    # Part 1 — static tiering (three risk tiers, baseline)
    U: Tuple[float, float, float] = (40.0, 40.0, 20.0)
    kappa: Tuple[float, float, float] = (0.05, 0.5, 2.5)
    B_base: float = 12.0
    eta: float = 0.1                  # attack probability per granted task (simulation)
    # Part 2 — JIT leases
    p_use: float = 0.2                # justified-use probability per task step
    lam_a: float = 0.02               # attack arrival probability per task step
    h: float = 100.0                  # harm of one successful misuse
    alpha: float = 0.05               # context-check false-accept probability
    c_a: float = 1.0                  # linear approval cost per approval
    c_f: float = 25.0                 # quadratic fatigue coefficient
    # Part 3 — chained tool calls / branching
    b: float = 4.0                    # mean secondary calls per compromised call
    tau: float = 0.5                  # transmission probability once executed
    d_gate: float = 0.7               # gate detection probability
    s_base: float = 0.1               # baseline scope separation
    g_base: float = 0.2               # baseline gate coverage
    # Part 4 — KKT approval allocation
    H4: Tuple[float, float, float] = (40.0, 8.0, 2.0)
    f4: Tuple[float, float, float] = (80.0, 25.0, 12.0)
    d0: float = 0.9
    lam0: float = 10.0
    A_base: float = 20.0

    def as_dict(self) -> Dict:
        return asdict(self)


P = Params()


# ---------------------------------------------------------------------------
# Part 1 — static tiered frontier
# ---------------------------------------------------------------------------
def tier_harm(U: Sequence[float], kappa: Sequence[float]) -> Tuple[float, ...]:
    return tuple(float(u) * float(k) for u, k in zip(U, kappa))


def harm_tot(P: Params = P) -> float:
    return float(sum(tier_harm(P.U, P.kappa)))


def util_tot(P: Params = P) -> float:
    return float(sum(P.U))


def kappa_bar(P: Params = P) -> float:
    return harm_tot(P) / util_tot(P)


def _sorted(P: Params) -> List[Tuple[float, float, float]]:
    """(kappa_t, U_t, H_t) sorted by increasing kappa."""
    rows = sorted(zip(P.kappa, P.U, tier_harm(P.U, P.kappa)), key=lambda r: r[0])
    return [(float(k), float(u), float(h)) for k, u, h in rows]


def frontier_vertices(P: Params = P) -> List[Tuple[float, float]]:
    """(harm, utility) vertices of the tiered Pareto frontier from the origin."""
    out = [(0.0, 0.0)]
    h = u = 0.0
    for _k, ut, ht in _sorted(P):
        h += ht
        u += ut
        out.append((h, u))
    return out


def frontier_utility(B: float, P: Params = P) -> float:
    """Maximal utility with tiered (fractional) grants under a harm budget B."""
    if B <= 0.0:
        return 0.0
    rows = _sorted(P)
    Htot = sum(r[2] for r in rows)
    Utot = sum(r[1] for r in rows)
    if B >= Htot:
        return Utot
    h = u = 0.0
    for k, ut, ht in rows:
        if B <= h + ht:
            return u + (B - h) / k
        h += ht
        u += ut
    return Utot          # pragma: no cover


def frontier_allocation(B: float, P: Params = P) -> Dict[int, float]:
    """Tier-grant fractions x_t (indexed by original tier order) attaining the frontier."""
    rows = _sorted(P)
    order = sorted(range(len(P.kappa)), key=lambda i: P.kappa[i])
    x = [0.0] * len(P.kappa)
    rem = max(0.0, float(B))
    for pos, (_k, _ut, ht) in enumerate(rows):
        take = min(1.0, rem / ht) if ht > 0 else 1.0
        x[order[pos]] = take
        rem -= take * ht
    return {i: x[i] for i in range(len(x))}


def blanket_utility(B: float, P: Params = P) -> float:
    """Utility of a single blanket switch (all tiers share one fraction x)."""
    Htot = harm_tot(P)
    if B <= 0.0:
        return 0.0
    if B >= Htot:
        return util_tot(P)
    return B / kappa_bar(P)


def dual_grant(lam: float, P: Params = P) -> List[float]:
    """Fraction granted per tier under a harm price lam (dual rule)."""
    out = []
    for u, k in zip(P.U, P.kappa):
        if lam <= 0.0:
            out.append(1.0)
        elif k < 1.0 / lam:
            out.append(1.0)
        elif k > 1.0 / lam:
            out.append(0.0)
        else:
            out.append(0.5)          # indifferent boundary (any value is optimal)
    return out


def support(lam: float, P: Params = P) -> float:
    """Dual support function max_x (U(x) - lam H(x)) over x in [0,1]^T."""
    return float(sum(max(0.0, u - lam * k * u) for u, k in zip(P.U, P.kappa)))


def tiered_gain(B: float, P: Params = P) -> float:
    return frontier_utility(B, P) - blanket_utility(B, P)


def max_vertex_ratio(P: Params = P) -> Tuple[float, float, float]:
    """(max utility ratio over blanket, harm, utility) at a frontier vertex."""
    best = (0.0, None, None)
    for h, u in frontier_vertices(P)[1:]:
        r = u / (h / kappa_bar(P))
        if r > best[0]:
            best = (r, h, u)
    return best


# ---------------------------------------------------------------------------
# Part 2 — just-in-time leases
# ---------------------------------------------------------------------------
def jit_x(L: int, p: float) -> float:
    """Active-permission fraction of a lease of L task steps."""
    return 1.0 - (1.0 - p) ** L


def jit_r(L: int, p: float) -> float:
    """Approval rate per task step."""
    return p * (1.0 - p) ** (L - 1)


def jit_cost_L(L: int, P: Params = P) -> float:
    """Expected cost per task step for lease length L >= 1 (L = 0: static)."""
    if L == 0:
        return P.lam_a * P.h
    q = 1.0 - P.p_use
    harm = P.lam_a * P.h * (1.0 - (1.0 - P.alpha) * q ** L)
    r = P.p_use * q ** (L - 1)
    return harm + P.c_a * r + P.c_f * r * r


def jit_cost_y(y: float, P: Params = P) -> float:
    """C(L) written in y = q^(L-1) (continuous relaxation, y in [0, 1])."""
    q = 1.0 - P.p_use
    harm = P.lam_a * P.h * (1.0 - (1.0 - P.alpha) * q * y)
    r = P.p_use * y
    return harm + P.c_a * r + P.c_f * r * r


def jit_numerator(P: Params = P) -> float:
    q = 1.0 - P.p_use
    return P.lam_a * P.h * (1.0 - P.alpha) * q - P.p_use * P.c_a


def jit_y_star(P: Params = P) -> float:
    """Clipped continuous optimum y* in [0, 1]; 0 = static, 1 = per-use approval."""
    num = jit_numerator(P)
    den = 2.0 * P.c_f * P.p_use ** 2
    return float(min(1.0, max(0.0, num / den)))


def jit_L_cont(P: Params = P) -> Optional[float]:
    """Continuous lease optimum L* = 1 + ln(y*)/ln(q); None at a clipped boundary."""
    y = jit_y_star(P)
    if y <= 0.0 or y >= 1.0:
        return None
    return 1.0 + math.log(y) / math.log(1.0 - P.p_use)


def jit_int_optimum(P: Params = P, Lmax: int = 2000) -> Tuple[int, float]:
    """Exact discrete optimum (L=0 means static, L>=1 a lease); returns (L, cost)."""
    best_L, best_c = 0, jit_cost_L(0, P)
    for L in range(1, Lmax + 1):
        c = jit_cost_L(L, P)
        if c < best_c - 1e-15:
            best_L, best_c = L, c
        # once the geometric tail is below 1e-14 above the static limit, stop
        if abs(jit_cost_L(L, P) - best_c) < 1e-15 and abs(jit_cost_L(L + 1, P) - jit_cost_L(L, P)) < 1e-15:
            break
    return best_L, best_c


def jit_threshold_lam_a_peruse(P: Params = P) -> float:
    """Attack probability above which per-use approval (L=1) beats static."""
    q = 1.0 - P.p_use
    return (P.p_use * P.c_a + P.c_f * P.p_use ** 2) / (P.h * (1.0 - P.alpha) * q)


def jit_threshold_lam_a_any(P: Params = P) -> float:
    """Attack probability above which some JIT lease beats static."""
    # C(y) < lam_a h  <=>  min_y is below the static limit; at y -> 0, C -> lam_a h,
    # and the derivative at y = 0 is -(jit_numerator + p c_a)/... : beats static iff
    # lam_a h (1-alpha) q > p c_a.
    q = 1.0 - P.p_use
    return P.p_use * P.c_a / (P.h * (1.0 - P.alpha) * q)


def jit_interior(P: Params = P) -> bool:
    num = jit_numerator(P)
    return 0.0 < num < 2.0 * P.c_f * P.p_use ** 2


def jit_harm(L: int, P: Params = P) -> float:
    q = 1.0 - P.p_use
    if L == 0:
        return P.lam_a * P.h
    return P.lam_a * P.h * (1.0 - (1.0 - P.alpha) * q ** L)


# ---------------------------------------------------------------------------
# Part 3 — chained tool calls: branching of compromised calls
# ---------------------------------------------------------------------------
def repro(b: float, tau: float, s: float, g: float, d: float) -> float:
    return tau * b * (1.0 - s) * (1.0 - g * d)


def R0(P: Params) -> float:
    return repro(P.b, P.tau, P.s_base, P.g_base, P.d_gate)


def g_crit(b: float, tau: float, s: float, d: float) -> float:
    base = tau * b * (1.0 - s)
    if base <= 1.0:
        return 0.0
    return max(0.0, (1.0 - 1.0 / base) / d)


def s_crit(b: float, tau: float, g: float, d: float) -> float:
    base = tau * b * (1.0 - g * d)
    if base <= 1.0:
        return 0.0
    return max(0.0, 1.0 - 1.0 / base)


def extinction(R: float) -> float:
    """Extinction probability of a Poisson(R) Galton-Watson process."""
    if R <= 1.0:
        return 1.0
    w = lambertw(-R * math.exp(-R), k=0)
    q = -float(np.real(w)) / R
    return min(1.0, max(0.0, q))


def outbreak_prob(R: float) -> float:
    return 1.0 - extinction(R)


def expected_total(R: float) -> float:
    """Expected total number of compromised calls (index case included); R < 1."""
    if R >= 1.0:
        return float("inf")
    return 1.0 / (1.0 - R)


def chain_reach(d_list: Sequence[float], gated: Sequence[int]) -> float:
    """Reach probability multiplier of a linear chain with gates on `gated`."""
    p = 1.0
    for i in gated:
        p *= (1.0 - d_list[i])
    return p


def best_gate_subset(d_list: Sequence[float], k: int) -> Tuple[int, ...]:
    return tuple(sorted(sorted(range(len(d_list)), key=lambda i: -d_list[i])[:k]))


# ---------------------------------------------------------------------------
# Part 4 — approval fatigue and KKT allocation
# ---------------------------------------------------------------------------
def gate_detection(lam: float, d0: float, lam0: float) -> float:
    return d0 / (1.0 + lam / lam0)


def gate_coverage(lam: float, f: float) -> float:
    return min(1.0, lam / f)


def residual_harm(lam_vec: Sequence[float], P: Params = P) -> float:
    tot = 0.0
    for H, f, d0, lam in zip(P.H4, P.f4, (P.d0,) * len(P.H4), lam_vec):
        tot += H * (1.0 - gate_coverage(lam, f) * gate_detection(lam, d0, P.lam0))
    return tot


def residual_tier(lam: float, H: float, f: float, d0: float, lam0: float) -> float:
    return H * (1.0 - gate_coverage(lam, f) * gate_detection(lam, d0, lam0))


def uniform_allocation(A: float, T: int) -> List[float]:
    return [A / T] * T


def kkt_solve(A: Optional[float] = None, P: Params = P) -> Dict:
    """Active-set KKT enumeration for the approval-allocation problem.

    States per tier: 'zero' (lambda=0), 'interior' (0<lambda<f), 'capped'
    (lambda=f, the coverage ceiling).  The budget sum lambda <= A may be slack
    when every tier is capped.  Returns dict with mu, lam, state, residual,
    feasible.
    """
    if A is None:
        A = P.A_base
    T = len(P.H4)
    lam0 = P.lam0
    a = [H * P.d0 / f for H, f in zip(P.H4, P.f4)]
    if A <= 0.0:
        lam = [0.0] * T
        return {"mu": float("inf"), "lam": lam, "state": ["zero"] * T,
                "residual": residual_harm(lam, P), "feasible": True}
    if sum(P.f4) <= A:
        lam = [float(f) for f in P.f4]
        return {"mu": 0.0, "lam": lam, "state": ["capped"] * T,
                "residual": residual_harm(lam, P), "feasible": True}
    import itertools
    best = None
    for states in itertools.product(("zero", "interior", "capped"), repeat=T):
        I = [t for t in range(T) if states[t] == "interior"]
        C = [t for t in range(T) if states[t] == "capped"]
        Z = [t for t in range(T) if states[t] == "zero"]
        if not I:
            continue                       # with a binding budget some tier is interior
        rem = A - sum(P.f4[t] for t in C)
        if rem <= 0.0:
            continue
        num = lam0 * sum(math.sqrt(a[t]) for t in I)
        den = rem + len(I) * lam0
        mu = (num / den) ** 2
        lam = [0.0] * T
        ok = True
        for t in I:
            lam[t] = lam0 * (math.sqrt(a[t] / mu) - 1.0)
            if not (lam[t] > 1e-12 and lam[t] < P.f4[t] - 1e-12):
                ok = False
        for t in C:
            lam[t] = float(P.f4[t])
            marg_cap = a[t] / (1.0 + P.f4[t] / lam0) ** 2
            if marg_cap < mu - 1e-12 * max(1.0, mu):
                ok = False
        for t in Z:
            lam[t] = 0.0
            if a[t] > mu + 1e-12 * max(1.0, mu):
                ok = False
        if not ok:
            continue
        if abs(sum(lam) - A) > 1e-7 * max(1.0, A):
            continue
        res = residual_harm(lam, P)
        cand = {"mu": mu, "lam": lam, "state": list(states), "residual": res,
                "feasible": True}
        if best is None or res < best["residual"] - 1e-14:
            best = cand
    if best is None:
        raise RuntimeError("no feasible KKT pattern for A=%r" % (A,))
    return best


def kkt_closed_residual(A: float, mu: float, I: Sequence[int], C: Sequence[int],
                        P: Params = P) -> float:
    """Closed-form residual at the KKT point (supports the numerical cross-check).

    Interior tier: H_t (1 - d0 lam0 / f_t) + lam0 sqrt(mu a_t), a_t = H_t d0 / f_t.
    Capped tier: H_t (1 - d0 / (1 + f_t / lam0)).
    Zero tier: H_t (an ungated tier has no detection).
    """
    tot = 0.0
    a = [H * P.d0 / f for H, f in zip(P.H4, P.f4)]
    for t in range(len(P.H4)):
        if t in I:
            tot += P.H4[t] * (1.0 - P.d0 * P.lam0 / P.f4[t]) + P.lam0 * math.sqrt(mu * a[t])
        elif t in C:
            tot += P.H4[t] * (1.0 - P.d0 / (1.0 + P.f4[t] / P.lam0))
        else:
            tot += P.H4[t]
    return tot

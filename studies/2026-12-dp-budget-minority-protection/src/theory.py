"""Closed-form theory for Study 27: differential-privacy budget depletion and
minority-group protection boundaries.

Five propositions, one shared frame: a data-release service spends a privacy budget
across repeated queries (P1), across a majority and a minority group (P2), through a
ladder of protection instruments (P3), across five release classes under a limited
budget (P4), and is policed by a noisy audit that runs at a chosen frequency (P5).

All parameters are illustrative settings, not estimates of any real system.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Dict, Sequence, Tuple

# ---------------------------------------------------------------------------
# baseline parameters (illustrative)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Params:
    # P1: zCDP composition and utility-risk balance
    rho1: float = 0.001
    delta1: float = 1e-3
    epsTot1: float = 4.0
    u1: float = 10.0
    alpha1: float = 0.5
    w1: float = 1.0
    # P2: majority vs minority group
    N2: int = 100000
    piV2: float = 0.005
    epsTot2: float = 4.0
    Rstar2: float = 0.01
    tau2: float = 0.02
    # P3: protection ladder (raw, global DP, group-adaptive DP, stop/synthetic gate)
    L3: float = 100.0
    a1_3: float = 8.0
    s1_3: float = 0.30
    a2_3: float = 22.0
    s2_3: float = 0.65
    a3_3: float = 40.0
    s3_3: float = 0.90
    # P4: water-filling across five release classes
    L4: float = 1000.0
    gamma4: float = 0.5
    B4: float = 20.0
    n: Tuple[float, ...] = (500.0, 300.0, 120.0, 60.0, 20.0)
    p: Tuple[float, ...] = (0.02, 0.05, 0.04, 0.12, 0.30)
    v: Tuple[float, ...] = (1.0, 1.0, 1.5, 2.0, 4.0)
    cap: Tuple[float, ...] = (8.0, 8.0, 8.0, 8.0, 4.5)
    # P5: noisy privacy audit
    p5: float = 0.08
    L5: float = 200.0
    W5: float = 60.0
    k5: float = 4.0
    ell5: float = 20.0
    delta5: float = 0.15
    kappa5: float = 0.5
    h5: float = 5.0
    rho5: float = 0.5
    delta_claim5: float = 0.12
    delta_true5: float = 0.30

    def as_dict(self) -> Dict[str, object]:
        d = {}
        for k in self.__dataclass_fields__:
            v = getattr(self, k)
            d[k] = list(v) if isinstance(v, tuple) else v
        return d


P = Params()

# ---------------------------------------------------------------------------
# P1 — zCDP composition, budget depletion and the utility-risk balance
# ---------------------------------------------------------------------------


def p1_c(delta: float) -> float:
    """c = ln(1/delta) in the zCDP -> (eps, delta)-DP conversion."""
    return math.log(1.0 / delta)


def p1_eps_query(rho: float, delta: float) -> float:
    """Per-query (eps, delta) cost of a rho-zCDP mechanism: rho + 2 sqrt(rho c)."""
    return rho + 2.0 * math.sqrt(rho * p1_c(delta))


def p1_eps_n(rho: float, delta: float, n: float) -> float:
    """Accumulated (eps, delta) privacy loss after n composed rho-zCDP queries."""
    return n * rho + 2.0 * math.sqrt(n * rho * p1_c(delta))


def p1_n_cont(eps_tot: float, rho: float, delta: float) -> float:
    """Continuous inverse of p1_eps_n: (sqrt(eps_tot + c) - sqrt(c))^2 / rho."""
    c = p1_c(delta)
    r = math.sqrt(max(0.0, eps_tot + c)) - math.sqrt(c)
    return r * r / rho


def p1_n_max(eps_tot: float, rho: float, delta: float) -> int:
    """Maximum whole number of rho-zCDP queries within a total budget eps_tot."""
    return int(math.floor(p1_n_cont(eps_tot, rho, delta) + 1e-12))


def p1_n_simple(eps_tot: float, rho: float, delta: float) -> int:
    """Naive composition: whole number of per-query (eps, delta) guarantees."""
    return int(math.floor(eps_tot / p1_eps_query(rho, delta) + 1e-12))


def p1_marginal(rho: float, delta: float, n: float) -> float:
    """Marginal privacy loss of the n-th query, eps(n) - eps(n-1)."""
    return p1_eps_n(rho, delta, n) - p1_eps_n(rho, delta, n - 1.0)


def p1_tail(n: float, rho: float, delta_unused: float, eps: float) -> float:
    """Exact Gaussian tail P(L_n > eps) for composed privacy loss L_n ~ N(-n rho, 2 n rho)."""
    if n <= 0:
        return 0.0
    z = (eps + n * rho) / math.sqrt(2.0 * n * rho)
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def p1_quantile(n: float, rho: float, q: float) -> float:
    """q-quantile of the composed privacy loss L_n ~ N(-n rho, 2 n rho)."""
    # inverse normal CDF via erfc inversion (bisection, deterministic)
    lo, hi = -40.0, 40.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if 0.5 * math.erfc(-mid / math.sqrt(2.0)) < q:
            lo = mid
        else:
            hi = mid
    z = 0.5 * (lo + hi)
    return -n * rho + math.sqrt(2.0 * n * rho) * z


def p1_eps_star(u: float, alpha: float, w: float) -> float:
    """Utility-risk optimal budget: ln(u alpha / w)/(1 + alpha), floored at 0."""
    r = u * alpha / w
    if r <= 1.0:
        return 0.0
    return math.log(r) / (1.0 + alpha)


def p1_net(eps: float, u: float, alpha: float, w: float) -> float:
    """Net welfare W(eps) = u (1 - e^{-alpha eps}) - w (e^{eps} - 1)."""
    return u * (1.0 - math.exp(-alpha * eps)) - w * (math.exp(eps) - 1.0)


def p1_eps_opt(eps_tot: float, u: float, alpha: float, w: float) -> float:
    """Budget actually spent under the cap eps <= eps_tot."""
    return min(p1_eps_star(u, alpha, w), eps_tot)


def p1_cap_binds(eps_tot: float, u: float, alpha: float, w: float) -> bool:
    return eps_tot < p1_eps_star(u, alpha, w)


def p1_n_star(eps_tot: float, rho: float, delta: float, u: float, alpha: float,
              w: float) -> int:
    """Queries funded by the utility-risk optimal budget (capped at eps_tot)."""
    return p1_n_max(p1_eps_opt(eps_tot, u, alpha, w), rho, delta)


def p1_mse(rho: float, n: float) -> float:
    """Mean squared error of the averaged Gaussian answer over n queries (Delta=1)."""
    if n <= 0:
        return float("inf")
    return 1.0 / (2.0 * rho * n)


# ---------------------------------------------------------------------------
# P2 — majority vs minority: equity gap, risk ceiling, floor and adaptive split
# ---------------------------------------------------------------------------


def p2_share_ratio(pi: float) -> float:
    """(pi/(1-pi))^(2/3): the minority's exponent-weighted share driver."""
    return (pi / (1.0 - pi)) ** (2.0 / 3.0)


def p2_eps_star_V(pi: float, eps_tot: float) -> float:
    """Error-minimising budget of the minority group."""
    return eps_tot / (1.0 + p2_share_ratio(pi))


def p2_eps_star_M(pi: float, eps_tot: float) -> float:
    return eps_tot - p2_eps_star_V(pi, eps_tot)


def p2_err(N_g: float, eps: float) -> float:
    """Mean absolute error of a group-mean Laplace release (range 1): 1/(N_g eps)."""
    return 1.0 / (N_g * eps)


def p2_tail(N_g: float, eps: float, tau: float) -> float:
    """P(|error| > tau) = exp(-tau N_g eps) under Laplace noise."""
    return math.exp(-tau * N_g * eps)


def p2_gap_common(N: float, pi: float, eps_tot: float) -> float:
    """Error gap E_V - E_M when the total budget is split equally (eps_tot/2 each)."""
    return 2.0 / (N * pi * eps_tot) - 2.0 / (N * (1.0 - pi) * eps_tot)


def p2_ratio_common(pi: float) -> float:
    """E_V / E_M under an equal budget split: (1 - pi)/pi."""
    return (1.0 - pi) / pi


def p2_risk(N_g: float, eps: float) -> float:
    """Worst-case membership posterior bound e^eps/(N_g - 1 + e^eps)."""
    e = math.exp(eps)
    return e / (N_g - 1.0 + e)


def p2_eps_safe(N_g: float, Rstar: float) -> float:
    """Largest budget keeping the membership bound at R*: ln(R*(N_g-1)/(1-R*))."""
    return math.log(Rstar * (N_g - 1.0) / (1.0 - Rstar))


def p2_eps_tot_crit(pi: float, N: float, Rstar: float) -> float:
    """Total budget at which the error-optimal split breaches the minority ceiling."""
    return p2_eps_safe(pi * N, Rstar) * (1.0 + p2_share_ratio(pi))


def p2_NV_crit(pi: float, N: float, eps_tot: float, Rstar: float) -> float:
    """Largest minority size that breaches the ceiling under the error-optimal split."""
    eV = p2_eps_star_V(pi, eps_tot)
    return 1.0 + (1.0 - Rstar) / Rstar * math.exp(eV)


def p2_eps_floor(N_g: float, tau: float) -> float:
    """Smallest budget meeting the accuracy floor error <= tau: 1/(N_g tau)."""
    return 1.0 / (N_g * tau)


def p2_eps_min(N: float, pi: float, tau: float) -> float:
    """Smallest total budget meeting the accuracy floor for both groups."""
    return 1.0 / (N * tau) * (1.0 / (1.0 - pi) + 1.0 / pi)


def p2_rho_min(pi: float) -> float:
    """Minority share of the minimal total budget: 1 - pi."""
    return 1.0 - pi


def p2_eps_V_adaptive(N: float, pi: float, eps_tot: float, Rstar: float,
                      tau: float) -> float:
    """Minority budget: error-optimal, floored by accuracy and capped by the ceiling."""
    NV = pi * N
    e_star = p2_eps_star_V(pi, eps_tot)
    e_floor = p2_eps_floor(NV, tau)
    e_safe = p2_eps_safe(NV, Rstar)
    return min(e_safe, max(e_star, e_floor))


def p2_feasible(N: float, pi: float, Rstar: float, tau: float) -> bool:
    """Both floors can be met inside both ceilings."""
    return (p2_eps_floor(pi * N, tau) <= p2_eps_safe(pi * N, Rstar)
            and p2_eps_floor((1.0 - pi) * N, tau) <= p2_eps_safe((1.0 - pi) * N, Rstar))


def p2_breach(N_g: float, eps: float, Rstar: float) -> bool:
    return p2_risk(N_g, eps) > Rstar


# ---------------------------------------------------------------------------
# P3 — protection ladder (lower envelope of four affine cost lines)
# ---------------------------------------------------------------------------


def p3_costs(L: float, a: Sequence[float], s: Sequence[float],
             r: float) -> Tuple[float, ...]:
    return tuple(a[i] + (1.0 - s[i]) * L * r for i in range(4))


def p3_thresholds(L: float, a1: float, s1: float, a2: float, s2: float,
                  a3: float, s3: float) -> Dict[str, float]:
    rho1 = a1 / s1
    rho2 = (a2 - a1) / (s2 - s1)
    rho3 = (a3 - a2) / (s3 - s2)
    r01 = a1 / (s1 * L)
    r12 = (a2 - a1) / ((s2 - s1) * L)
    r23 = (a3 - a2) / ((s3 - s2) * L)
    r02 = a2 / (s2 * L)
    r13 = (a3 - a1) / ((s3 - s1) * L)
    r03 = a3 / (s3 * L)
    return {"rho1": rho1, "rho2": rho2, "rho3": rho3, "r01": r01, "r12": r12,
            "r23": r23, "r02": r02, "r13": r13, "r03": r03}


def p3_envelope_conditions(L: float, a1: float, s1: float, a2: float, s2: float,
                           a3: float, s3: float) -> Dict[str, object]:
    """Exact max-min envelope condition for each of the four instruments."""
    t = p3_thresholds(L, a1, s1, a2, s2, a3, s3)
    r01, r12, r23 = t["r01"], t["r12"], t["r23"]
    r02, r13, r03 = t["r02"], t["r13"], t["r03"]
    lo1, hi1 = max(r01, 0.0), min(r12, r13, 1.0)
    lo2, hi2 = max(r12, r02, 0.0), min(r23, 1.0)
    lo3 = max(r03, r13, r23, 0.0)
    return {
        "instrument1_on_envelope": bool(lo1 < hi1),
        "instrument2_on_envelope": bool(lo2 < hi2),
        "instrument3_on_envelope": bool(lo3 < 1.0),
        "lo1": lo1, "hi1": hi1, "lo2": lo2, "hi2": hi2, "lo3": lo3, "hi3": 1.0,
        "adjacent_order_12": bool(r01 < r12),
        "adjacent_order_23": bool(r12 < r23),
        "icer_order": bool(t["rho1"] < t["rho2"] < t["rho3"]),
        "r01": r01, "r12": r12, "r23": r23, "r02": r02, "r13": r13,
        "r03": r03,
    }


def p3_ladder(L: float, a1: float, s1: float, a2: float, s2: float,
              a3: float, s3: float) -> Dict[str, object]:
    """Exact lower envelope on r in [0,1]: active set, band boundaries, shares, cost."""
    a = (0.0, a1, a2, a3)
    s = (0.0, s1, s2, s3)
    small = 1e-12
    # pairwise crossings
    cross = []
    for i in range(4):
        for j in range(i + 1, 4):
            r = (a[j] - a[i]) / ((s[j] - s[i]) * L)
            cross.append(r)
    pts = sorted({0.0, 1.0} | {x for x in cross if 0.0 < x < 1.0})
    bounds = []
    for k in range(len(pts) - 1):
        mid = 0.5 * (pts[k] + pts[k + 1])
        c = p3_costs(L, a, s, mid)
        best = min(range(4), key=lambda i: c[i])
        if bounds and bounds[-1][2] == best:
            bounds[-1][1] = pts[k + 1]
        else:
            bounds.append([pts[k], pts[k + 1], best])
    shares = [0.0, 0.0, 0.0, 0.0]
    pop = 0.0
    for lo, hi, k in bounds:
        shares[k] += hi - lo
        b = (1.0 - s[k]) * L
        pop += a[k] * (hi - lo) + 0.5 * b * (hi * hi - lo * lo)
    active = sorted({k for _, _, k in bounds})
    return {"bounds": bounds, "shares": shares, "pop_cost": pop, "active": active,
            "band_share_0": shares[0], "band_share_1": shares[1],
            "band_share_2": shares[2], "band_share_3": shares[3]}


def p3_pop_cost_quad(L: float, a1: float, s1: float, a2: float, s2: float,
                     a3: float, s3: float) -> float:
    """Closed-form integral of the envelope over [0,1] from the band boundaries."""
    lad = p3_ladder(L, a1, s1, a2, s2, a3, s3)
    a = (0.0, a1, a2, a3)
    s = (0.0, s1, s2, s3)
    total = 0.0
    for lo, hi, k in lad["bounds"]:
        b = (1.0 - s[k]) * L
        total += a[k] * (hi - lo) + 0.5 * b * (hi * hi - lo * lo)
    return total


def p3_bruteforce_active(L: float, a1: float, s1: float, a2: float, s2: float,
                         a3: float, s3: float, grid: int = 20001) -> Tuple[int, ...]:
    """Numerical argmin over a dense grid of r in [0,1]."""
    a = (0.0, a1, a2, a3)
    s = (0.0, s1, s2, s3)
    on = set()
    for k in range(1, grid - 1):
        r = k / (grid - 1.0)
        c = p3_costs(L, a, s, r)
        best = min(range(4), key=lambda i: c[i])
        on.add(best)
    return tuple(sorted(on))


# ---------------------------------------------------------------------------
# P4 — capped KKT water-filling across five release classes
# ---------------------------------------------------------------------------


def p4_harm(L: float, n: Sequence[float], p: Sequence[float],
            v: Sequence[float]) -> Tuple[float, ...]:
    return tuple(L * n[i] * p[i] * v[i] for i in range(len(n)))


def p4_x(xi: Sequence[float], gamma: float) -> Tuple[float, ...]:
    return tuple(gamma * h for h in xi)


def p4_waterfill_capped(x: Sequence[float], gamma: float, B: float,
                        caps: Sequence[float] | None = None) -> Dict[str, object]:
    """Solve the capped water-filling problem by active-set enumeration.

    eps_i = clip( (1/gamma) ln(x_i/mu), 0, cap_i ), sum eps_i = B.
    The active set A and the capped set C are found by testing all 3^m assignments
    (m = len(x) <= 6) and keeping the one whose KKT inequalities hold.
    """
    m = len(x)
    caps = tuple(float("inf") for _ in range(m)) if caps is None else tuple(caps)
    best = None
    for mask in range(3 ** m):
        state = []
        z = mask
        for i in range(m):
            state.append(z % 3)  # 0 inactive, 1 active, 2 capped
            z //= 3
        A = [i for i in range(m) if state[i] == 1]
        C = [i for i in range(m) if state[i] == 2]
        if C and any(not math.isfinite(caps[i]) for i in C):
            continue
        if A:
            budget_A = B - sum(caps[i] for i in C)
            if budget_A <= 0.0:
                continue
            logmu = (sum(math.log(x[i]) for i in A) - gamma * budget_A) / len(A)
            mu = math.exp(logmu)
            eps = [0.0] * m
            ok = budget_A >= -1e-12
            for i in C:
                eps[i] = caps[i]
            for i in A:
                eps[i] = math.log(x[i] / mu) / gamma
                if eps[i] < -1e-12:
                    ok = False
                if eps[i] > caps[i] + 1e-12:
                    ok = False
            for i in range(m):
                if state[i] == 0 and x[i] > mu + 1e-12:
                    ok = False
                if state[i] == 2 and x[i] * math.exp(-gamma * caps[i]) < mu - 1e-12:
                    ok = False
            if ok:
                best = (mu, eps, A, C)
                break
        elif C:
            if abs(sum(caps[i] for i in C) - B) < 1e-9:
                rest = [i for i in range(m) if i not in C]
                mu = max((x[i] for i in rest), default=0.0)
                ok_c = all(x[i] * math.exp(-gamma * caps[i]) >= mu - 1e-12 for i in C)
                if ok_c:
                    best = (mu, [caps[i] if i in C else 0.0 for i in range(m)], A, C)
                    break
    if best is None:
        # fall back: plain bisection on mu (robust, no active set)
        def eps_given(mu):
            return [min(caps[i], max(0.0, math.log(x[i] / mu) / gamma))
                    for i in range(m)]
        lo, hi = 1e-300, max(x) * 1e12
        for _ in range(300):
            mid = math.sqrt(lo * hi) if lo > 0 else 0.5 * hi
            if sum(eps_given(mid)) > B:
                lo = mid
            else:
                hi = mid
        mu = math.sqrt(lo * hi) if lo > 0 else hi
        eps = eps_given(mu)
        A = [i for i in range(m) if 1e-12 < eps[i] < caps[i] - 1e-12]
        C = [i for i in range(m) if eps[i] >= caps[i] - 1e-12]
        best = (mu, eps, A, C)
    mu, eps, A, C = best
    return {"mu": mu, "eps": eps, "active": A, "capped": C}


def p4_residual(xi: Sequence[float], gamma: float,
                eps: Sequence[float]) -> Tuple[float, ...]:
    return tuple(xi[i] * math.exp(-gamma * eps[i]) for i in range(len(xi)))


def p4_residual_total(xi: Sequence[float], gamma: float, eps: Sequence[float]) -> float:
    return sum(p4_residual(xi, gamma, eps))


def p4_req_equal(xi: Sequence[float], gamma: float, B: float,
                 caps: Sequence[float] | None = None) -> float:
    """Feasible equal-level split: eps_i = min(cap_i, tau) with sum eps_i = B."""
    m = len(xi)
    if caps is None:
        return sum(h * math.exp(-gamma * B / m) for h in xi)
    lo, hi = 0.0, max(caps) + B
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if sum(min(caps[i], mid) for i in range(m)) < B:
            lo = mid
        else:
            hi = mid
    tau = 0.5 * (lo + hi)
    return sum(xi[i] * math.exp(-gamma * min(caps[i], tau)) for i in range(m))


def p4_rprop(xi: Sequence[float], gamma: float, B: float) -> float:
    H = sum(xi)
    return sum(xi[i] * math.exp(-gamma * B * xi[i] / H) for i in range(len(xi)))


def p4_rprio(xi: Sequence[float], gamma: float, B: float) -> float:
    top = max(range(len(xi)), key=lambda i: xi[i])
    return xi[top] * math.exp(-gamma * B) + sum(xi[i] for i in range(len(xi)) if i != top)


# ---------------------------------------------------------------------------
# P5 — noisy privacy audit: shutdown threshold, frequency, effort, overconfidence
# ---------------------------------------------------------------------------


def p5_theta(alpha: float, delta: float) -> float:
    return min(1.0, alpha / delta)


def p5_cost(alpha: float, p: float, L: float, W: float, k: float, delta: float) -> float:
    """Expected cost of one audit round with shutdown rate alpha."""
    th = p5_theta(alpha, delta)
    return p * (1.0 - th) * L + (1.0 - p) * alpha * W + k


def p5_delta_max(p: float, L: float, W: float, k: float) -> float:
    """Separation boundary: full shutdown (alpha = delta) is worth it iff delta < delta_max."""
    return (p * L - k) / ((1.0 - p) * W)


def p5_audit_worth(p: float, L: float, W: float, k: float, delta: float) -> bool:
    return delta < p5_delta_max(p, L, W, k) and k < p * L


def p5_f_star(p: float, ell: float, k: float, W: float, delta: float) -> float:
    """Optimal audit frequency (rounds per period): sqrt(p ell / (k + (1-p) W delta))."""
    return math.sqrt(p * ell / (k + (1.0 - p) * W * delta))


def p5_cost_freq(f: float, p: float, ell: float, k: float, W: float,
                 delta: float) -> float:
    return k * f + (1.0 - p) * f * delta * W + p * ell / f


def p5_J_min(p: float, ell: float, k: float, W: float, delta: float) -> float:
    """Optimal-frequency cost: 2 sqrt(p ell (k + (1-p) W delta))."""
    return 2.0 * math.sqrt(p * ell * (k + (1.0 - p) * W * delta))


def p5_delta_sw(p: float, L: float, ell: float, W: float, k: float) -> float:
    """Frequency-based boundary: J_min(delta) < p L  iff  delta < delta_sw."""
    return (p * L * L / (4.0 * ell) - k) / ((1.0 - p) * W)


def p5_delta_q(q: float, kappa: float) -> float:
    """Evidence spread of an audit of effort q: exp(-kappa q)."""
    return math.exp(-kappa * q)


def p5_H(q: float, k: float, h: float, W: float, p: float, kappa: float) -> float:
    """Per-round effective cost k + h q + (1-p) W exp(-kappa q)."""
    return k + h * q + (1.0 - p) * W * math.exp(-kappa * q)


def p5_q_star(h: float, kappa: float, W: float, p: float) -> float:
    """Optimal audit effort: ln(kappa (1-p) W / h) / kappa, floored at 0."""
    y = kappa * (1.0 - p) * W / h
    if y <= 1.0:
        return 0.0
    return math.log(y) / kappa


def p5_H_min(k: float, h: float, W: float, p: float, kappa: float) -> float:
    """Minimised per-round effective cost."""
    y = kappa * (1.0 - p) * W / h
    if y <= 1.0:
        return k + (1.0 - p) * W
    return k + (h / kappa) * (1.0 + math.log(y))


def p5_delta_max_bel(p: float, L: float, W: float, k: float, rho: float) -> float:
    """Believed separation boundary when the violation prior is believed to be rho p."""
    return (rho * p * L - k) / ((1.0 - rho * p) * W)


def p5_overconf(p: float, L: float, W: float, k: float, delta_c: float,
                delta_t: float) -> Dict[str, float]:
    """Overconfident audit: policy set at claimed delta_c, true separation delta_t."""
    th = p5_theta(delta_c, delta_t)
    cost = p * (1.0 - th) * L + (1.0 - p) * delta_c * W + k
    return {"theta": th, "cost": cost, "benefit": p * L - cost,
            "loss": cost - p * L}


def p5_h_col(p: float, L: float, ell: float, k: float, W: float, kappa: float) -> float:
    """Effort-cost boundary h at which the optimal-frequency, optimal-effort audit
    breaks even: 2 sqrt(p ell H_min(h)) = p L.  Monotone in h -> bisection."""
    target = p * L

    def gap(h):
        return 2.0 * math.sqrt(p * ell * p5_H_min(k, h, W, p, kappa)) - target

    lo, hi = 1e-9, kappa * (1.0 - p) * W
    if gap(lo) >= 0:
        return 0.0
    if gap(hi) < 0:
        return float("inf")
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if gap(mid) < 0:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)

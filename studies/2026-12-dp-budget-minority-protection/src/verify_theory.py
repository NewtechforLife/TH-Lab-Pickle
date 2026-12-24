#!/usr/bin/env python3
"""Independent-route numerical verification of every closed form in Study 27.

Each group recomputes a claim from its definition (bounded numerical optimisation,
bisection roots, central finite-difference derivatives, scipy quadrature, brute-force
envelope scans, mpmath with 60 digits) instead of trusting the helper it checks.

Rules enforced for every proposition:
  1. comparative statics — EVERY parameter that appears in a printed comparative-statics
     claim gets a central finite-difference sign check (`check_param_signs`); an omitted
     parameter is a FAIL; a conditional sign is stated with the condition and both
     sides are sampled;
  2. boundaries — both sides of every boundary condition are sampled
     (eps = 1e-6, 1e-4, 1e-2):
     P1  utility-optimal corner u alpha = w, budget cap eps* = eps_tot, composition
         inverse n_max (eps(n_max) <= eps_tot < eps(n_max+1));
     P2  risk ceiling breach eps_tot = eps_tot_crit, group size N_V = N_V_crit,
         accuracy floor tau = 1/(N_V eps_safe_V), adaptive split ceiling boundary;
     P3  outer-instrument boundaries r02 = r23 and r01 = r12 and r12 = r23, the
         threshold corners r01 = 1 and r23 = 1, two counterexamples to the
         adjacent-ICER-only claim, a deterministic 2000-ladder random cross-check
         against a brute-force grid;
     P4  uncapped and capped water-filling against an independent dual bisection,
         active-set entry boundaries, KKT conditions for every class, optimality
         against random feasible allocations, envelope theorem dR/dB = -mu;
     P5  shutdown boundary delta = delta_max, frequency boundary delta = delta_sw,
         the ordering boundary ell = L/4, effort corner h = kappa (1-p) W, the
         effort-cost boundary h = h_col, believed boundary delta_max^b and the
         overconfident-audit witness.
Checks that compare a helper with its own definition are counted separately as
`identities`, so `n_independent = n_checks - n_identities` is reported next to the
total.

Usage: python3 src/verify_theory.py
Writes results/theory_verification.json (deterministic fields only; no wall-clock time)
and exits 1 on any failure.
"""

from __future__ import annotations

import json
import math
import os
import sys
from typing import Callable, Dict, List

import numpy as np
from scipy import integrate, optimize, stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import theory as th            # noqa: E402

OUT = os.path.join(ROOT, "results", "theory_verification.json")
EPS_LIST = (1e-6, 1e-4, 1e-2)
P = th.P


class Group:
    def __init__(self, name: str):
        self.name = name
        self.checks = 0
        self.identities = 0
        self.fails: List[str] = []
        self.res: List[float] = []

    def check(self, cond: bool, msg: str, residual: float | None = None) -> None:
        self.checks += 1
        if residual is not None and math.isfinite(residual):
            self.res.append(abs(float(residual)))
        if not cond:
            self.fails.append(msg)

    def identity(self, cond: bool, msg: str, residual: float | None = None) -> None:
        self.identities += 1
        self.check(cond, msg, residual)

    def done(self) -> Dict:
        return {"name": self.name, "checks": self.checks, "identities": self.identities,
                "independent": self.checks - self.identities,
                "fails": self.fails[:40], "n_fail": len(self.fails),
                "max_residual": max(self.res) if self.res else 0.0}


def central_diff(f, x, i, rel: float = 1e-6) -> float:
    step = rel * max(1.0, abs(x[i]))
    xp = list(x)
    xp[i] += step
    xm = list(x)
    xm[i] -= step
    return (f(xp) - f(xm)) / (2.0 * step)


def sign(v: float, tol: float = 1e-8) -> int:
    return 1 if v > tol else (-1 if v < -tol else 0)


def check_param_signs(g: Group, f, x0, names: List[str], expected: Dict[str, int],
                      rel: float = 1e-6, tag: str = "") -> None:
    g.check(len(names) == len(x0),
            "comparative statics vector/name length mismatch %d vs %d (%s)"
            % (len(x0), len(names), tag))
    if len(names) != len(x0):
        return
    missing = [n for n in names if n not in expected]
    g.check(not missing, "comparative statics missing parameters: %s (%s)" % (missing, tag))
    for i, name in enumerate(names):
        if name not in expected:
            continue
        d = central_diff(f, x0, i, rel=rel)
        got = sign(d)
        g.check(got == expected[name],
                "d f / d %s = %+.6g (sign %+d), expected %+d (%s)"
                % (name, d, got, expected[name], tag), residual=abs(d) * 0 + 0.0)


def _mp(v: float):
    import mpmath as mp
    mp.mp.dps = 60
    return mp.mpf(repr(float(v)))


# ===========================================================================
# P1 — zCDP composition, depletion and the utility-risk balance
# ===========================================================================
def check_p1(g: Group) -> None:
    rho, delta, eps_tot, u, alpha, w = (P.rho1, P.delta1, P.epsTot1, P.u1, P.alpha1, P.w1)
    c = math.log(1.0 / delta)

    # 1. accumulated loss is a valid (eps, delta) guarantee: exact Gaussian tail <= delta
    for n in (1, 2, 10, 38, 100, 454):
        en = th.p1_eps_n(rho, delta, n)
        # independent route: exact Gaussian-mechanism tail via scipy.stats.norm.sf
        tail = stats.norm.sf((en + n * rho) / math.sqrt(2.0 * n * rho))
        g.check(tail <= delta + 1e-15,
                "P1 tail at eps(n=%d)=%.4f is %.3e > delta %.3e" % (n, en, tail, delta))
        g.check(abs(tail - th.p1_tail(n, rho, delta, en)) < 1e-15,
                "P1 tail helper disagrees with scipy norm.sf at n=%d" % n)

    # 2. composition inverse n_max: eps(n_max) <= eps_tot < eps(n_max+1)
    root = optimize.brentq(lambda n: th.p1_eps_n(rho, delta, n) - eps_tot, 1e-9, 1e6,
                           xtol=1e-12)
    n_cont = th.p1_n_cont(eps_tot, rho, delta)
    g.check(abs(n_cont - root) < 1e-8, "P1 n_cont %.10f vs brentq %.10f" % (n_cont, root),
            residual=abs(n_cont - root))
    nmax = th.p1_n_max(eps_tot, rho, delta)
    g.check(th.p1_eps_n(rho, delta, nmax) <= eps_tot + 1e-12,
            "P1 eps(n_max) exceeds the budget")
    g.check(th.p1_eps_n(rho, delta, nmax + 1) > eps_tot,
            "P1 eps(n_max+1) still inside the budget")
    g.check(th.p1_n_max(eps_tot, rho, delta) == int(math.floor(root + 1e-12)),
            "P1 n_max is not floor of the continuous root")
    g.check(th.p1_n_simple(eps_tot, rho, delta) <= nmax,
            "P1 simple-composition count exceeds the zCDP count")
    # identity: eps(n) formula equals n rho + 2 sqrt(n rho c) evaluated directly
    g.identity(abs(th.p1_eps_n(rho, delta, 38) - (38 * rho + 2 * math.sqrt(38 * rho * c))) < 1e-15,
               "P1 eps_n identity")
    g.identity(th.p1_n_max(eps_tot, rho, delta) == int(math.floor(th.p1_n_cont(eps_tot, rho, delta) + 1e-12)),
               "P1 n_max identity")

    # 3. marginal privacy loss falls in n (strict concavity of eps(n))
    margs = [th.p1_marginal(rho, delta, n) for n in range(2, 40)]
    g.check(all(margs[i + 1] < margs[i] for i in range(len(margs) - 1)),
            "P1 marginal privacy loss is not strictly decreasing")

    # 4. utility-risk optimum eps*: independent bounded maximisation of W on [0, eps_tot]
    res = optimize.minimize_scalar(lambda e: -th.p1_net(e, u, alpha, w),
                                   bounds=(0.0, eps_tot), method="bounded",
                                   options={"xatol": 1e-12})
    g.check(abs(res.x - th.p1_eps_star(u, alpha, w)) < 1e-6,
            "P1 eps* = %.8f vs bounded max %.8f" % (th.p1_eps_star(u, alpha, w), res.x),
            residual=abs(res.x - th.p1_eps_star(u, alpha, w)))
    g.check(th.p1_net(res.x, u, alpha, w) >= th.p1_net(0.0, u, alpha, w),
            "P1 optimum is worse than spending nothing")
    # first-order condition at the interior optimum
    d1 = central_diff(lambda v: th.p1_net(v[0], u, alpha, w), [th.p1_eps_star(u, alpha, w)], 0)
    g.check(abs(d1) < 1e-6, "P1 W'(eps*) = %.3e not zero" % d1, residual=abs(d1))

    # 5. corner boundary u alpha = w, both sides
    for eps in EPS_LIST:
        u_lo = (1.0 - eps) * w / alpha
        u_hi = (1.0 + eps) * w / alpha
        g.check(th.p1_eps_star(u_lo, alpha, w) == 0.0, "P1 corner: eps*=%.3e at u alpha<w" % th.p1_eps_star(u_lo, alpha, w))
        g.check(th.p1_eps_star(u_hi, alpha, w) > 0.0, "P1 corner: eps* must be positive at u alpha>w")
    # cap boundary eps_tot = eps* +/- eps, both sides
    es = th.p1_eps_star(u, alpha, w)
    for eps in EPS_LIST:
        g.check(th.p1_cap_binds(es * (1 - eps), u, alpha, w) is True, "P1 cap must bind below eps*")
        g.check(th.p1_cap_binds(es * (1 + eps), u, alpha, w) is False, "P1 cap must be slack above eps*")
        g.check(abs(th.p1_eps_opt(es * (1 - eps), u, alpha, w) - es * (1 - eps)) < 1e-15,
                "P1 capped optimum must equal eps_tot")

    # 6. comparative statics of eps* (u, w positive/negative; alpha conditional on 1/alpha - eps*)
    x0 = [u, alpha, w]
    d_alpha = central_diff(lambda v: th.p1_eps_star(v[0], v[1], v[2]), x0, 1)
    cond_sign = 1 if (1.0 / alpha - es) > 0 else -1
    g.check(sign(d_alpha) == cond_sign,
            "P1 d eps*/d alpha sign %+d, conditional expected %+d" % (sign(d_alpha), cond_sign))
    check_param_signs(g, lambda v: th.p1_eps_star(v[0], alpha, v[1]),
                      [u, w], ["u", "w"], {"u": 1, "w": -1}, tag="P1 eps*(u,w)")
    # n_cont comparative statics: rises in eps_tot and delta, falls in rho
    check_param_signs(g, lambda v: th.p1_n_cont(v[0], v[1], v[2]),
                      [eps_tot, rho, delta], ["eps_tot", "rho", "delta"],
                      {"eps_tot": 1, "rho": -1, "delta": 1}, tag="P1 n_cont")

    # 7. 60-digit mpmath cross-check
    import mpmath as mp
    with mp.workdps(60):
        mu, ma, mw = _mp(u), _mp(alpha), _mp(w)
        es_mp = mp.log(mu * ma / mw) / (1 + ma)
        g.check(abs(float(es_mp) - es) < 1e-14, "P1 mpmath eps* differs")
        mc, me = _mp(c), _mp(eps_tot)
        n_mp = (mp.sqrt(me + mc) - mp.sqrt(mc)) ** 2 / _mp(rho)
        g.check(abs(float(n_mp) - n_cont) < 1e-9 * max(1.0, n_cont),
                "P1 mpmath n_cont differs", residual=abs(float(n_mp) - n_cont))

    # 8. identities
    g.identity(th.p1_eps_opt(eps_tot, u, alpha, w) == min(th.p1_eps_star(u, alpha, w), eps_tot),
               "P1 eps_opt identity")
    g.identity(th.p1_n_star(eps_tot, rho, delta, u, alpha, w)
               == th.p1_n_max(th.p1_eps_opt(eps_tot, u, alpha, w), rho, delta),
               "P1 n_star identity")
    g.identity(abs(th.p1_marginal(rho, delta, 5) - (th.p1_eps_n(rho, delta, 5) - th.p1_eps_n(rho, delta, 4))) < 1e-15,
               "P1 marginal identity")


# ===========================================================================
# P2 — majority vs minority
# ===========================================================================
def check_p2(g: Group) -> None:
    N, pi, eps_tot, Rstar, tau = P.N2, P.piV2, P.epsTot2, P.Rstar2, P.tau2
    NV, NM = pi * N, (1.0 - pi) * N

    # 1. error-minimising split by bounded minimisation of the total squared error
    def total_sq(eV):
        return 2.0 / (NM ** 2 * (eps_tot - eV) ** 2) + 2.0 / (NV ** 2 * eV ** 2)
    res = optimize.minimize_scalar(total_sq, bounds=(1e-6, eps_tot - 1e-6), method="bounded",
                                   options={"xatol": 1e-12})
    eV_star = th.p2_eps_star_V(pi, eps_tot)
    g.check(abs(res.x - eV_star) < 1e-6,
            "P2 epsV* %.8f vs bounded min %.8f" % (eV_star, res.x), residual=abs(res.x - eV_star))
    g.check(eV_star > 0.5 * eps_tot, "P2 error-optimal split must favour the minority")
    g.identity(abs(th.p2_eps_star_M(pi, eps_tot) - (eps_tot - eV_star)) < 1e-15,
               "P2 epsM* complement identity")

    # 2. common-split ratio and gap
    g.identity(abs(th.p2_ratio_common(pi) - th.p2_err(NV, eps_tot / 2) / th.p2_err(NM, eps_tot / 2)) < 1e-9,
               "P2 common ratio identity")
    gap = th.p2_err(NV, eps_tot / 2) - th.p2_err(NM, eps_tot / 2)
    g.check(abs(gap - th.p2_gap_common(N, pi, eps_tot)) < 1e-15,
            "P2 gap identity", residual=abs(gap - th.p2_gap_common(N, pi, eps_tot)))

    # 3. risk ceiling: root of R(eps) = R*, both sides of the breach
    e_safe_V = th.p2_eps_safe(NV, Rstar)
    root = optimize.brentq(lambda e: th.p2_risk(NV, e) - Rstar, -5.0, 50.0, xtol=1e-14)
    g.check(abs(root - e_safe_V) < 1e-8, "P2 eps_safe_V %.10f vs brentq %.10f" % (e_safe_V, root),
            residual=abs(root - e_safe_V))
    for eps in EPS_LIST:
        g.check(th.p2_breach(NV, e_safe_V * (1 + eps) + eps, Rstar) is True,
                "P2 breach must hold above eps_safe_V")
        g.check(th.p2_breach(NV, e_safe_V * (1 - eps), Rstar) is False,
                "P2 breach must not hold below eps_safe_V")
    # monotonicity in the budget
    g.check(th.p2_risk(NV, e_safe_V + 1.0) > th.p2_risk(NV, e_safe_V),
            "P2 risk must increase in the budget")
    g.check(abs(th.p2_risk(NV, 0.0) - 1.0 / NV) < 1e-15, "P2 risk at zero budget must be 1/N_V")

    # 4. critical total budget: root of risk(NV, eps_star_V(eps_tot)) = R*
    fcrit = lambda e: th.p2_risk(NV, th.p2_eps_star_V(pi, e)) - Rstar
    root_t = optimize.brentq(fcrit, 0.01, 100.0, xtol=1e-14)
    ec = th.p2_eps_tot_crit(pi, N, Rstar)
    g.check(abs(root_t - ec) < 1e-8, "P2 eps_tot_crit %.10f vs brentq %.10f" % (ec, root_t),
            residual=abs(root_t - ec))
    for eps in EPS_LIST:
        g.check(th.p2_breach(NV, th.p2_eps_star_V(pi, ec * (1 + eps)), Rstar) is True,
                "P2 error-optimal split must breach above eps_tot_crit")
        g.check(th.p2_breach(NV, th.p2_eps_star_V(pi, ec * (1 - eps)), Rstar) is False,
                "P2 error-optimal split must not breach below eps_tot_crit")
    g.check(ec < th.p2_eps_safe(N, Rstar),
            "P2 the minority critical budget must lie below the population-level ceiling")
    g.check(th.p2_risk(N, eps_tot) <= Rstar,
            "P2 baseline aggregate budget must pass the population-level ceiling")

    # 5. critical group size: root of risk(N_V, epsV*) = R*
    root_n = optimize.brentq(lambda nv: th.p2_risk(nv, eV_star) - Rstar, 2.0, 1e9, xtol=1e-10)
    ncrit = th.p2_NV_crit(pi, N, eps_tot, Rstar)
    g.check(abs(root_n - ncrit) / ncrit < 1e-9,
            "P2 NV_crit %.6f vs brentq %.6f" % (ncrit, root_n), residual=abs(root_n - ncrit))
    for eps in EPS_LIST:
        g.check(th.p2_breach(ncrit * (1 - eps), eV_star, Rstar) is True,
                "P2 breach must hold below N_V^crit")
        g.check(th.p2_breach(ncrit * (1 + eps), eV_star, Rstar) is False,
                "P2 breach must not hold above N_V^crit")

    # 6. accuracy floor and minimal total budget
    e_floor_V = th.p2_eps_floor(NV, tau)
    g.check(abs(th.p2_err(NV, e_floor_V) - tau) < 1e-15,
            "P2 floor must achieve the error target")
    emin = th.p2_eps_min(N, pi, tau)
    g.check(abs(th.p2_err(NV, e_floor_V) - tau) < 1e-15 and
            abs(th.p2_err(NM, emin - e_floor_V) - tau) < 1e-15,
            "P2 minimal budget must meet the floor for both groups")
    g.check(abs(th.p2_rho_min(pi) - e_floor_V / emin) < 1e-12,
            "P2 floor share identity", residual=abs(th.p2_rho_min(pi) - e_floor_V / emin))

    # 7. feasibility boundary tau = 1/(N_V eps_safe_V), both sides
    tau_star = 1.0 / (NV * e_safe_V)
    for eps in EPS_LIST:
        g.check(th.p2_feasible(N, pi, Rstar, tau_star * (1 + eps)) is True,
                "P2 feasibility must hold for tau above the boundary")
        g.check(th.p2_feasible(N, pi, Rstar, tau_star * (1 - eps)) is False,
                "P2 feasibility must fail for tau below the boundary")

    # 8. adaptive split regime: ceiling binds at baseline, both sides of the ceiling boundary
    eV_ad = th.p2_eps_V_adaptive(N, pi, eps_tot, Rstar, tau)
    g.check(abs(eV_ad - e_safe_V) < 1e-12, "P2 baseline adaptive split must hit the ceiling")
    g.check(abs(th.p2_risk(NV, eV_ad) - Rstar) < 1e-12, "P2 adaptive risk must equal R* at the ceiling")
    for eps in EPS_LIST:
        # ceiling boundary: eps_tot where eps_star_V = eps_safe_V
        e_b = e_safe_V * (1.0 + th.p2_share_ratio(pi))
        hi = th.p2_eps_V_adaptive(N, pi, e_b * (1 + eps), Rstar, tau)
        lo = th.p2_eps_V_adaptive(N, pi, e_b * (1 - eps), Rstar, tau)
        g.check(abs(hi - e_safe_V) < 1e-12 and lo < e_safe_V,
                "P2 adaptive split must leave the ceiling below its boundary")

    # 9. comparative statics
    check_param_signs(g, lambda v: th.p2_eps_star_V(v[0], eps_tot), [pi], ["pi"], {"pi": -1},
                      tag="P2 epsV*(pi)")
    check_param_signs(g, lambda v: th.p2_ratio_common(v[0]), [pi], ["pi"], {"pi": -1},
                      tag="P2 ratio(pi)")
    check_param_signs(g, lambda v: th.p2_eps_safe(v[0], v[1]), [NV, Rstar], ["NV", "Rstar"],
                      {"NV": 1, "Rstar": 1}, tag="P2 eps_safe")
    check_param_signs(g, lambda v: th.p2_eps_min(v[0], v[1], v[2]), [N, pi, tau],
                      ["N", "pi", "tau"], {"N": -1, "pi": -1, "tau": -1}, tag="P2 eps_min")
    check_param_signs(g, lambda v: th.p2_gap_common(N, v[0], v[1]), [pi, eps_tot],
                      ["pi", "eps_tot"], {"pi": -1, "eps_tot": -1}, tag="P2 gap_common")
    check_param_signs(g, lambda v: th.p2_NV_crit(pi, N, v[0], v[1]), [eps_tot, Rstar],
                      ["eps_tot", "Rstar"], {"eps_tot": 1, "Rstar": -1}, tag="P2 NV_crit")
    # audit M1: P2(f) prints eps_tot_crit rising in N, pi and R* and independent of
    # eps_tot, and N_V_crit falling in R* and pi.  All of these are now checked.
    check_param_signs(g, lambda v: th.p2_eps_tot_crit(v[0], v[1], v[2]), [pi, N, Rstar],
                      ["pi", "N", "Rstar"], {"pi": 1, "N": 1, "Rstar": 1},
                      tag="P2 eps_tot_crit(N,pi,Rstar)")
    check_param_signs(g, lambda v: th.p2_eps_tot_crit(pi, N, Rstar), [eps_tot],
                      ["eps_tot"], {"eps_tot": 0}, tag="P2 eps_tot_crit(eps_tot)")
    check_param_signs(g, lambda v: th.p2_NV_crit(v[0], N, eps_tot, Rstar), [pi],
                      ["pi"], {"pi": -1}, tag="P2 NV_crit(pi)")

    # 10. mpmath 60-digit cross-check
    import mpmath as mp
    with mp.workdps(60):
        r = (_mp(pi) / (1 - _mp(pi))) ** (mp.mpf(2) / 3)
        eV_mp = _mp(eps_tot) / (1 + r)
        g.check(abs(float(eV_mp) - eV_star) < 1e-13, "P2 mpmath epsV* differs")
        esafe_mp = mp.log(_mp(Rstar) * (_mp(NV) - 1) / (1 - _mp(Rstar)))
        g.check(abs(float(esafe_mp) - e_safe_V) < 1e-12, "P2 mpmath eps_safe differs")

    # identities
    g.identity(abs(th.p2_tail(NV, eV_star, tau) - math.exp(-tau / th.p2_err(NV, eV_star))) < 1e-15,
               "P2 tail identity")
    g.identity(abs(th.p2_gap_common(N, pi, eps_tot) - (th.p2_err(NV, eps_tot / 2) - th.p2_err(NM, eps_tot / 2))) < 1e-15,
               "P2 gap definition identity")


# ===========================================================================
# P3 — protection ladder
# ===========================================================================
def check_p3(g: Group) -> None:
    b3 = (P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, P.a3_3, P.s3_3)

    # 1. random ladders: exact max-min condition vs brute-force grid over r in [0,1]
    rng = np.random.default_rng(20261227)
    n_rand = 2000
    mismatch = 0
    for _ in range(n_rand):
        L = float(rng.uniform(30.0, 300.0))
        s1, s2 = sorted(rng.uniform(0.05, 0.9, size=2))
        s3 = float(rng.uniform(s2 + 0.02, 1.0))
        a1, a2, a3 = sorted(rng.uniform(1.0, 60.0, size=3))
        ec = th.p3_envelope_conditions(L, a1, s1, a2, s2, a3, s3)
        grid = 4001
        r = np.linspace(0.0, 1.0, grid)
        a = np.array([0.0, a1, a2, a3])
        s = np.array([0.0, s1, s2, s3])
        C = a[None, :] + (1.0 - s)[None, :] * L * r[:, None]
        best = C.argmin(axis=1)
        seen = set(int(x) for x in np.unique(best))
        for k in (1, 2, 3):
            from_cond = bool(ec["instrument%d_on_envelope" % k])
            from_grid = k in seen
            # grid may miss a band narrower than 1/grid; tolerate only that
            if from_cond != from_grid:
                if from_cond:
                    # check the band exists analytically (width of [lo, hi])
                    lo = ec["lo%d" % k]
                    hi = ec["hi%d" % k]
                    if hi - lo > 4.0 / (grid - 1):
                        mismatch += 1
                elif k in seen:
                    # the grid found k inside a band the condition denies: a real mismatch
                    mismatch += 1
    g.check(mismatch == 0, "P3 random ladders: %d envelope condition vs grid mismatches" % mismatch,
            residual=float(mismatch))

    # 2. each of the four instruments sits on its band: active set equals the condition flags
    for L, a1, s1, a2, s2, a3, s3, tag in [
            (*b3, "base"),
            (100.0, 8.0, 0.10, 22.0, 0.65, 30.0, 0.90, "cex1"),
            (100.0, 20.0, 0.40, 34.0, 0.60, 35.0, 0.80, "cex2")]:
        ec = th.p3_envelope_conditions(L, a1, s1, a2, s2, a3, s3)
        lad = th.p3_ladder(L, a1, s1, a2, s2, a3, s3)
        act = set(lad["active"])
        g.check((1 in act) == bool(ec["instrument1_on_envelope"])
                and (2 in act) == bool(ec["instrument2_on_envelope"])
                and (3 in act) == bool(ec["instrument3_on_envelope"]),
                "P3 %s: active set %s disagrees with the envelope conditions" % (tag, act))
        g.check(abs(sum(lad["shares"]) - 1.0) < 1e-12, "P3 %s: shares do not sum to one" % tag)

    # 3. counterexample 1: rho2 < rho3 (adjacent order for instrument 2) but instrument 2 skipped
    t1 = th.p3_thresholds(100.0, 8.0, 0.10, 22.0, 0.65, 30.0, 0.90)
    ec1 = th.p3_envelope_conditions(100.0, 8.0, 0.10, 22.0, 0.65, 30.0, 0.90)
    g.check(t1["rho2"] < t1["rho3"], "P3 cex1: the adjacent order rho2<rho3 must hold")
    g.check(ec1["instrument2_on_envelope"] is False, "P3 cex1: instrument 2 must be skipped")
    g.check(not ec1["icer_order"], "P3 cex1: the full ICER order does not hold (three-way order is sufficient)")
    g.check(ec1["r02"] > ec1["r23"], "P3 cex1: the binding obstruction is r02 > r23")
    # counterexample 2: rho1 < rho2 but instrument 1 skipped by the gate (r13 < r01)
    t2 = th.p3_thresholds(100.0, 20.0, 0.40, 34.0, 0.60, 35.0, 0.80)
    ec2 = th.p3_envelope_conditions(100.0, 20.0, 0.40, 34.0, 0.60, 35.0, 0.80)
    g.check(t2["rho1"] < t2["rho2"], "P3 cex2: rho1<rho2 must hold")
    g.check(ec2["instrument1_on_envelope"] is False, "P3 cex2: instrument 1 must be skipped")
    g.check(ec2["r13"] < ec2["r01"], "P3 cex2: the binding obstruction is r13 < r01")

    # 4. boundaries both sides
    for eps in EPS_LIST:
        # instrument 1 boundary r01 = r12: a1 = s1 a2 / s2 at baseline (10.1538...)
        a1_star = P.s1_3 * P.a2_3 / P.s2_3
        lo = th.p3_ladder(P.L3, a1_star * (1 - eps), P.s1_3, P.a2_3, P.s2_3, P.a3_3, P.s3_3)
        hi = th.p3_ladder(P.L3, a1_star * (1 + eps), P.s1_3, P.a2_3, P.s2_3, P.a3_3, P.s3_3)
        g.check(1 in lo["active"] and 1 not in hi["active"],
                "P3 a1 boundary: instrument 1 must be active below a1*=s1 a2/s2 and skipped above")
        # instrument 2 boundary r12 = r23: a3 = a2 + (s3-s2) L r12 = 32 at baseline
        lo = th.p3_ladder(P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, 32.0 * (1 - eps), P.s3_3)
        hi = th.p3_ladder(P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, 32.0 * (1 + eps), P.s3_3)
        g.check(2 not in lo["active"] and 2 in hi["active"],
                "P3 a3 boundary: instrument 2 must enter above a3=32")
        # gate unreachable corner r23 = 1: a3 = 47 at baseline
        lo = th.p3_ladder(P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, 47.0 * (1 - eps), P.s3_3)
        hi = th.p3_ladder(P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, 47.0 * (1 + eps), P.s3_3)
        g.check(3 in lo["active"] and 3 not in hi["active"],
                "P3 a3=47 corner: the gate must be reached below and unreachable above")
        # r01 = 1 corner: L = a1/s1 = 26.666..., instrument 1 unreachable below
        Lb = P.a1_3 / P.s1_3
        lo = th.p3_ladder(Lb * (1 - eps), P.a1_3, P.s1_3, P.a2_3, P.s2_3, P.a3_3, P.s3_3)
        hi = th.p3_ladder(Lb * (1 + eps), P.a1_3, P.s1_3, P.a2_3, P.s2_3, P.a3_3, P.s3_3)
        g.check(1 not in lo["active"] and 1 in hi["active"],
                "P3 L corner: instrument 1 must enter for L above a1/s1")

    # 5. population cost and band shares by scipy quadrature against the closed form
    L0, a1, s1, a2, s2, a3, s3 = b3
    a = (0.0, a1, a2, a3)
    s = (0.0, s1, s2, s3)
    lad = th.p3_ladder(*b3)

    def envelope(r):
        return min(th.p3_costs(L0, a, s, r))

    cuts = sorted({0.0, 1.0} | {x for x in [lad["bounds"][i][1] for i in range(len(lad["bounds"]))]})
    q = integrate.quad(envelope, 0.0, 1.0, points=cuts[1:-1], limit=200,
                       epsabs=1e-12, epsrel=1e-12)[0]
    g.check(abs(q - lad["pop_cost"]) < 1e-8,
            "P3 quadrature %.10f vs closed form %.10f" % (q, lad["pop_cost"]),
            residual=abs(q - lad["pop_cost"]))
    for k in range(4):
        def ind(r, k=k):
            c = th.p3_costs(L0, a, s, r)
            return 1.0 if min(range(4), key=lambda i: c[i]) == k else 0.0
        sh = integrate.quad(ind, 0.0, 1.0, points=cuts[1:-1], limit=400,
                            epsabs=1e-10, epsrel=1e-10)[0]
        g.check(abs(sh - lad["shares"][k]) < 1e-6,
                "P3 share %d: quadrature %.8f vs closed form %.8f" % (k, sh, lad["shares"][k]),
                residual=abs(sh - lad["shares"][k]))

    # 6. switch thresholds are the crossings of adjacent instruments (brentq)
    def cross(i, j):
        return optimize.brentq(lambda r: th.p3_costs(L0, a, s, r)[i] - th.p3_costs(L0, a, s, r)[j],
                               0.0, 5.0, xtol=1e-14)
    t3 = th.p3_thresholds(*b3)
    for name, i, j in (("r01", 0, 1), ("r12", 1, 2), ("r23", 2, 3)):
        g.check(abs(cross(i, j) - t3[name]) < 1e-10, "P3 %s root mismatch" % name,
                residual=abs(cross(i, j) - t3[name]))

    # 7. comparative statics of the three switch thresholds
    r01 = lambda v: th.p3_thresholds(v[0], v[1], v[2], a2, s2, a3, s3)["r01"]
    check_param_signs(g, r01, [L0, a1, s1], ["L", "a1", "s1"], {"L": -1, "a1": 1, "s1": -1},
                      tag="P3 r01")
    r12 = lambda v: th.p3_thresholds(v[0], v[1], v[2], v[3], v[4], a3, s3)["r12"]
    check_param_signs(g, r12, [L0, a1, s1, a2, s2], ["L", "a1", "s1", "a2", "s2"],
                      {"L": -1, "a1": -1, "s1": 1, "a2": 1, "s2": -1}, tag="P3 r12")
    r23 = lambda v: th.p3_thresholds(v[0], a1, s1, v[1], v[2], v[3], v[4])["r23"]
    check_param_signs(g, r23, [L0, a2, s2, a3, s3], ["L", "a2", "s2", "a3", "s3"],
                      {"L": -1, "a2": -1, "s2": 1, "a3": 1, "s3": -1}, tag="P3 r23")

    # 8. mpmath check
    import mpmath as mp
    with mp.workdps(60):
        r12m = (_mp(a2) - _mp(a1)) / ((_mp(s2) - _mp(s1)) * _mp(L0))
        g.check(abs(float(r12m) - t3["r12"]) < 1e-15, "P3 mpmath r12 differs")

    # identities
    g.identity(abs(sum(lad["shares"]) - 1.0) < 1e-12, "P3 shares sum identity")
    g.identity(abs(th.p3_pop_cost_quad(*b3) - lad["pop_cost"]) < 1e-12, "P3 pop cost helper identity")


# ===========================================================================
# P4 — capped water-filling
# ===========================================================================
def _bisect_mu(x, gamma, B, caps):
    def used(mu):
        return sum(min(caps[i], max(0.0, math.log(x[i] / mu) / gamma)) for i in range(len(x)))
    lo, hi = 1e-300, max(x) * 1e6
    for _ in range(400):
        mid = math.sqrt(lo * hi)
        if used(mid) > B:
            lo = mid
        else:
            hi = mid
    mu = math.sqrt(lo * hi)
    eps = [min(caps[i], max(0.0, math.log(x[i] / mu) / gamma)) for i in range(len(x))]
    return mu, eps


def check_p4(g: Group) -> None:
    H = th.p4_harm(P.L4, P.n, P.p, P.v)
    x = th.p4_x(H, P.gamma4)
    gamma, B, caps = P.gamma4, P.B4, P.cap

    # 1. baseline (capped) against an independent bisection on mu
    wf = th.p4_waterfill_capped(x, gamma, B, caps)
    mu_b, eps_b = _bisect_mu(x, gamma, B, caps)
    g.check(abs(wf["mu"] - mu_b) / mu_b < 1e-9, "P4 capped mu %.8f vs bisection %.8f" % (wf["mu"], mu_b),
            residual=abs(wf["mu"] - mu_b))
    g.check(all(abs(wf["eps"][i] - eps_b[i]) < 1e-8 for i in range(5)),
            "P4 capped eps disagree with bisection")
    g.check(abs(sum(wf["eps"]) - B) < 1e-9, "P4 budget not exhausted")

    # 2. KKT conditions for every class
    for i in range(5):
        e = wf["eps"][i]
        if i in wf["capped"]:
            g.check(abs(e - caps[i]) < 1e-12 and x[i] * math.exp(-gamma * e) >= wf["mu"] - 1e-9,
                    "P4 capped class %d KKT" % i)
        elif i in wf["active"]:
            margin = gamma * H[i] * math.exp(-gamma * e)
            g.check(abs(margin - wf["mu"]) < 1e-8, "P4 active class %d FOC margin %.8f vs mu %.8f" % (i, margin, wf["mu"]),
                    residual=abs(margin - wf["mu"]))
        else:
            g.check(x[i] <= wf["mu"] + 1e-9 and e == 0.0, "P4 inactive class %d KKT" % i)

    # 3. uncapped: product formula verified against bisection; all classes active?
    wf0 = th.p4_waterfill_capped(x, gamma, B, (100.0,) * 5)
    mu0, eps0 = _bisect_mu(x, gamma, B, (100.0,) * 5)
    g.check(abs(wf0["mu"] - mu0) / mu0 < 1e-9, "P4 uncapped mu differs from bisection")
    prod = math.exp(sum(math.log(x[i]) for i in range(5)) / 5.0 - gamma * B / 5.0)
    g.check(abs(prod - mu0) / mu0 < 1e-9, "P4 product formula %.6f vs bisection %.6f" % (prod, mu0))

    # 4. optimality against 400 random feasible allocations
    rng = np.random.default_rng(424242)
    Rwf = th.p4_residual_total(H, gamma, wf["eps"])
    worse = 0
    for _ in range(400):
        w = rng.dirichlet(np.ones(5))
        e = np.minimum(np.array(caps), w * B)
        # renormalise to exhaust the budget without exceeding caps
        for _ in range(60):
            slack = B - e.sum()
            if slack <= 1e-10:
                break
            room = np.array(caps) - e
            room_sum = room.sum()
            if room_sum <= 0:
                break
            e = e + slack * room / room_sum
        Rr = th.p4_residual_total(H, gamma, e)
        if Rr < Rwf - 1e-9:
            worse += 1
    g.check(worse == 0, "P4 %d random feasible allocations beat the water-filling" % worse)

    # 5. envelope theorem dR/dB = -mu, both capped and uncapped
    for tag, cp in (("capped", caps), ("uncapped", (100.0,) * 5)):
        wfc = th.p4_waterfill_capped(x, gamma, B, cp)
        dB = 1e-5
        Rp = th.p4_residual_total(H, gamma, th.p4_waterfill_capped(x, gamma, B + dB, cp)["eps"])
        Rm = th.p4_residual_total(H, gamma, th.p4_waterfill_capped(x, gamma, B - dB, cp)["eps"])
        dR = (Rp - Rm) / (2 * dB)
        g.check(abs(dR + wfc["mu"]) < 1e-3 * max(1.0, wfc["mu"]),
                "P4 %s envelope theorem dR/dB %.6f vs -mu %.6f" % (tag, dR, -wfc["mu"]),
                residual=abs(dR + wfc["mu"]))

    # 6. homogeneity of degree one in L
    wfL = th.p4_waterfill_capped(th.p4_x(th.p4_harm(2 * P.L4, P.n, P.p, P.v), gamma), gamma, B, caps)
    R2 = th.p4_residual_total(th.p4_harm(2 * P.L4, P.n, P.p, P.v), gamma, wfL["eps"])
    g.check(abs(R2 - 2 * Rwf) < 1e-6 * Rwf, "P4 homogeneity in L", residual=abs(R2 - 2 * Rwf))
    g.check(all(abs(wfL["eps"][i] - wf["eps"][i]) < 1e-9 for i in range(5)),
            "P4 allocation must be invariant to scaling L")

    # 7. active-set entry boundaries (uncapped): class 5 enters when B crosses the threshold
    x_sorted = sorted(x, reverse=True)
    # with class 5 only active: mu = x5 e^{-gamma B}; class 2 enters when x2 = mu -> B = ln(x5/x2)/gamma
    B_entry5 = math.log(max(x) / x_sorted[1]) / gamma
    for eps in EPS_LIST:
        lo = th.p4_waterfill_capped(x, gamma, B_entry5 * (1 - eps), (100.0,) * 5)
        hi = th.p4_waterfill_capped(x, gamma, B_entry5 * (1 + eps), (100.0,) * 5)
        g.check(len(lo["active"]) == 1 and len(hi["active"]) >= 2,
                "P4 entry boundary for the second class at B=%.6f" % B_entry5)

    # 8. comparative statics
    check_param_signs(g, lambda v: th.p4_residual_total(H, v[0], th.p4_waterfill_capped(th.p4_x(H, v[0]), v[0], B, caps)["eps"]),
                      [gamma], ["gamma"], {"gamma": -1}, tag="P4 R(gamma)")
    check_param_signs(g, lambda v: th.p4_residual_total(H, gamma, th.p4_waterfill_capped(x, gamma, v[0], caps)["eps"]),
                      [B], ["B"], {"B": -1}, tag="P4 R(B)")
    check_param_signs(g, lambda v: th.p4_residual_total(v[0] * np.array(H), gamma,
                                                       th.p4_waterfill_capped(v[0] * np.array(x), gamma, B, caps)["eps"]),
                      [1.0], ["scale"], {"scale": 1}, tag="P4 R(scale)")

    # 9. mpmath check of the uncapped mu
    import mpmath as mp
    with mp.workdps(60):
        prod_mp = mp.e ** (sum(mp.log(_mp(v)) for v in x) / 5 - _mp(gamma) * _mp(B) / 5)
        g.check(abs(float(prod_mp) - mu0) / mu0 < 1e-12, "P4 mpmath mu differs")

    # identities
    g.identity(abs(sum(wf["eps"]) - B) < 1e-9, "P4 budget identity")
    g.identity(abs(sum(wf["residual_i"]) - Rwf) < 1e-9 if False else abs(sum(th.p4_residual(H, gamma, wf["eps"])) - Rwf) < 1e-9,
               "P4 residual sum identity")


# ===========================================================================
# P5 — noisy privacy audit
# ===========================================================================
def check_p5(g: Group) -> None:
    p, L, W, k, ell, delta, kappa, h, rho = (P.p5, P.L5, P.W5, P.k5, P.ell5, P.delta5,
                                            P.kappa5, P.h5, P.rho5)

    # 1. bang-bang shutdown threshold: dense grid minimisation of the policy cost
    #    (alpha = 0 is "no audit", cost p L; alpha > 0 is an audit at shutdown rate alpha,
    #    cost J(alpha))
    grid = np.linspace(0.0, 1.0, 20001)

    def policy_cost(a, dlt):
        return p * L if a == 0.0 else th.p5_cost(a, p, L, W, k, dlt)

    Js = np.array([policy_cost(a, delta) for a in grid])
    a_best = float(grid[int(Js.argmin())])
    g.check(abs(a_best - delta) <= 1e-3, "P5 baseline optimal alpha %.4f must equal delta %.4f" % (a_best, delta))
    # when not worth: optimum alpha = 0
    dmax = th.p5_delta_max(p, L, W, k)
    delta_hi = dmax * 1.05
    a_hi = float(grid[int(np.array([policy_cost(a, delta_hi) for a in grid]).argmin())])
    g.check(a_hi == 0.0, "P5 alpha must be 0 above delta_max (got %.4f)" % a_hi)
    # both sides of delta = delta_max
    for eps in EPS_LIST:
        g.check(th.p5_audit_worth(p, L, W, k, dmax * (1 - eps)) is True, "P5 audit worthwhile below delta_max")
        g.check(th.p5_audit_worth(p, L, W, k, dmax * (1 + eps)) is False, "P5 audit not worthwhile above delta_max")
    # both sides of k = p L
    for eps in EPS_LIST:
        k_hi = p * L * (1 + eps)
        g.check(th.p5_audit_worth(p, L, W, k_hi, 1e-6) is False, "P5 k=pL corner: never worthwhile above k=pL")
        k_lo = p * L * (1 - eps)
        dl = 0.5 * th.p5_delta_max(p, L, W, k_lo)
        g.check(th.p5_audit_worth(p, L, W, k_lo, dl) is True, "P5 k=pL corner: worthwhile below k=pL")
    g.check(th.p5_delta_max(p, L, W, p * L) == 0.0, "P5 delta_max must vanish at k = p L")

    # 2. frequency optimum by bounded minimisation
    res = optimize.minimize_scalar(lambda f: th.p5_cost_freq(f, p, ell, k, W, delta),
                                   bounds=(1e-4, 50.0), method="bounded", options={"xatol": 1e-12})
    fstar = th.p5_f_star(p, ell, k, W, delta)
    g.check(abs(res.x - fstar) < 1e-6, "P5 f* %.8f vs bounded min %.8f" % (fstar, res.x),
            residual=abs(res.x - fstar))
    g.check(abs(th.p5_cost_freq(fstar, p, ell, k, W, delta) - th.p5_J_min(p, ell, k, W, delta)) < 1e-12,
            "P5 J(f*) must equal J_min")
    # frequency boundary delta_sw by root finding
    root = optimize.brentq(lambda d: th.p5_J_min(p, ell, k, W, d) - p * L, 1e-9, 100.0, xtol=1e-14)
    dsw = th.p5_delta_sw(p, L, ell, W, k)
    g.check(abs(root - dsw) < 1e-8, "P5 delta_sw %.8f vs root %.8f" % (dsw, root), residual=abs(root - dsw))
    for eps in EPS_LIST:
        g.check(th.p5_J_min(p, ell, k, W, dsw * (1 - eps)) < p * L, "P5 frequency audit worthwhile below delta_sw")
        g.check(th.p5_J_min(p, ell, k, W, dsw * (1 + eps)) > p * L, "P5 frequency audit not worthwhile above delta_sw")
    # ordering boundary ell = L/4: delta_sw < delta_max iff ell > L/4
    for eps in EPS_LIST:
        d_lo = th.p5_delta_sw(p, L, L * 0.25 * (1 - eps), W, k)
        d_hi = th.p5_delta_sw(p, L, L * 0.25 * (1 + eps), W, k)
        g.check(d_lo > dmax and d_hi < dmax,
                "P5 ell=L/4 boundary: delta_sw > delta_max below and < above")

    # 3. effort optimum and corner
    res_q = optimize.minimize_scalar(lambda q: th.p5_H(q, k, h, W, p, kappa),
                                     bounds=(0.0, 50.0), method="bounded", options={"xatol": 1e-12})
    qstar = th.p5_q_star(h, kappa, W, p)
    g.check(abs(res_q.x - qstar) < 1e-6, "P5 q* %.8f vs bounded min %.8f" % (qstar, res_q.x),
            residual=abs(res_q.x - qstar))
    g.check(abs(th.p5_H(qstar, k, h, W, p, kappa) - th.p5_H_min(k, h, W, p, kappa)) < 1e-10,
            "P5 H(q*) must equal H_min")
    h_corner = kappa * (1.0 - p) * W
    for eps in EPS_LIST:
        g.check(th.p5_q_star(h_corner * (1 + eps), kappa, W, p) == 0.0, "P5 q*=0 above the effort corner")
        g.check(th.p5_q_star(h_corner * (1 - eps), kappa, W, p) > 0.0, "P5 q*>0 below the effort corner")

    # 4. effort-cost boundary h_col by bisection, continuity
    hcol = th.p5_h_col(p, L, ell, k, W, kappa)
    root_h = optimize.brentq(lambda hh: 2.0 * math.sqrt(p * ell * th.p5_H_min(k, hh, W, p, kappa)) - p * L,
                             1e-8, h_corner, xtol=1e-14)
    g.check(abs(root_h - hcol) < 1e-8, "P5 h_col %.8f vs root %.8f" % (hcol, root_h), residual=abs(root_h - hcol))
    for eps in EPS_LIST:
        g.check(2.0 * math.sqrt(p * ell * th.p5_H_min(k, hcol * (1 - eps), W, p, kappa)) < p * L,
                "P5 audit worthwhile below h_col")
        g.check(2.0 * math.sqrt(p * ell * th.p5_H_min(k, hcol * (1 + eps), W, p, kappa)) > p * L,
                "P5 audit not worthwhile above h_col")
    # q* is finite at h_col (no jump)
    g.check(math.isfinite(th.p5_q_star(hcol, kappa, W, p)) and th.p5_q_star(hcol, kappa, W, p) > 0,
            "P5 q* must be finite and positive at h_col")
    # audit m5: at h_col the break-even equation is 1 + ln y = delta_sw * y with y > 1,
    # and delta_sw < 1 holds whenever h_col is interior
    y_col = kappa * (1.0 - p) * W / hcol
    dsw_col = th.p5_delta_sw(p, L, ell, W, k)
    g.check(y_col > 1.0, "P5 y = kappa(1-p)W/h_col must exceed 1 at h_col")
    g.check(0.0 < dsw_col < 1.0, "P5 delta_sw at h_col must lie in (0,1)")
    g.check(abs((1.0 + math.log(y_col)) / y_col - dsw_col) < 1e-9,
            "P5 1+ln y = delta_sw y must hold at h_col",
            residual=abs((1.0 + math.log(y_col)) / y_col - dsw_col))

    # 5. overconfidence: believed boundary, band width and the overconfident-audit witness
    dbel = th.p5_delta_max_bel(p, L, W, k, rho)
    g.check(th.p5_audit_worth(p, L, W, k, delta) is True and delta > dbel,
            "P5 baseline lies in the under-audit band (delta_max^b < delta < delta_max)")
    g.check(0.0 < dbel < dmax, "P5 believed boundary must sit below the true boundary")
    for eps in EPS_LIST:
        g.check(th.p5_delta_max_bel(p, L, W, k, 1.0 - eps) > dbel, "P5 believed boundary rises in rho")
    g.check(abs(th.p5_delta_max_bel(p, L, W, k, 1.0) - dmax) < 1e-15, "P5 believed boundary equals delta_max at rho=1")
    over = th.p5_overconf(p, L, W, k, P.delta_claim5, P.delta_true5)
    g.check(over["loss"] > 0.0 and abs(over["benefit"] + over["loss"]) < 1e-15,
            "P5 overconfident audit must lose against no audit")
    g.check(abs(over["theta"] - min(1.0, P.delta_claim5 / P.delta_true5)) < 1e-15,
            "P5 overconfident detection probability identity")
    g.check(over["cost"] > p * L, "P5 overconfident audit cost must exceed p L")

    # 6. comparative statics
    check_param_signs(g, lambda v: th.p5_delta_max(v[0], v[1], v[2], v[3]),
                      [p, L, W, k], ["p", "L", "W", "k"], {"p": 1, "L": 1, "W": -1, "k": -1},
                      tag="P5 delta_max")
    check_param_signs(g, lambda v: th.p5_f_star(v[0], v[1], v[2], v[3], v[4]),
                      [p, ell, k, W, delta], ["p", "ell", "k", "W", "delta"],
                      {"p": 1, "ell": 1, "k": -1, "W": -1, "delta": -1}, tag="P5 f*")
    check_param_signs(g, lambda v: th.p5_delta_sw(v[0], v[1], v[2], v[3], v[4]),
                      [p, L, ell, W, k], ["p", "L", "ell", "W", "k"],
                      {"p": 1, "L": 1, "ell": -1, "W": -1, "k": -1}, tag="P5 delta_sw")
    check_param_signs(g, lambda v: th.p5_J_min(v[0], v[1], v[2], v[3], v[4]),
                      [p, ell, k, W, delta], ["p", "ell", "k", "W", "delta"],
                      {"p": 1, "ell": 1, "k": 1, "W": 1, "delta": 1}, tag="P5 J_min")
    check_param_signs(g, lambda v: th.p5_q_star(v[0], kappa, v[1], p),
                      [h, W], ["h", "W"], {"h": -1, "W": 1}, tag="P5 q*")
    # q* in kappa has the sign of (1 - ln y)
    y = kappa * (1 - p) * W / h
    dq = central_diff(lambda v: th.p5_q_star(h, v[0], W, p), [kappa], 0)
    g.check(sign(dq) == (1 if (1.0 - math.log(y)) > 0 else -1),
            "P5 dq*/dkappa conditional sign")

    # 7. mpmath check
    import mpmath as mp
    with mp.workdps(60):
        f_mp = mp.sqrt(_mp(p) * _mp(ell) / (_mp(k) + (1 - _mp(p)) * _mp(W) * _mp(delta)))
        g.check(abs(float(f_mp) - fstar) < 1e-13, "P5 mpmath f* differs")
        d_mp = (_mp(p) * _mp(L) - _mp(k)) / ((1 - _mp(p)) * _mp(W))
        g.check(abs(float(d_mp) - dmax) < 1e-14, "P5 mpmath delta_max differs")

    # identities
    g.identity(th.p5_theta(delta, delta) == 1.0 and abs(th.p5_theta(delta / 2, delta) - 0.5) < 1e-15,
               "P5 theta identity")
    g.identity(abs(th.p5_cost(delta, p, L, W, k, delta)
                   - ((1 - p) * delta * W + k)) < 1e-15, "P5 cost identity at alpha=delta")


def main() -> int:
    groups: Dict[str, Group] = {"p1": Group("p1"), "p2": Group("p2"), "p3": Group("p3"),
                                "p4": Group("p4"), "p5": Group("p5")}
    check_p1(groups["p1"])
    check_p2(groups["p2"])
    check_p3(groups["p3"])
    check_p4(groups["p4"])
    check_p5(groups["p5"])
    out_groups = {k: g.done() for k, g in groups.items()}
    n_checks = sum(v["checks"] for v in out_groups.values())
    n_ident = sum(v["identities"] for v in out_groups.values())
    n_fail = sum(v["n_fail"] for v in out_groups.values())
    worst = max((v["max_residual"] for v in out_groups.values()), default=0.0)
    fails = {k: v["fails"] for k, v in out_groups.items() if v["n_fail"]}
    record = {"groups": out_groups, "n_checks": n_checks, "n_identities": n_ident,
              "n_independent": n_checks - n_ident, "n_fail": n_fail,
              "worst_residual": worst, "fails": fails,
              "verdict": "PASS" if n_fail == 0 else "FAIL"}
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(record, fh, indent=1, ensure_ascii=False, sort_keys=True)
    print(json.dumps({"verdict": record["verdict"], "n_checks": n_checks,
                      "n_identities": n_ident, "n_independent": n_checks - n_ident,
                      "n_fail": n_fail, "worst_residual": worst,
                      "groups": {k: {"checks": v["checks"], "fails": v["n_fail"]}
                                 for k, v in out_groups.items()}}, indent=1))
    if n_fail:
        for k, fl in fails.items():
            for f in fl[:20]:
                print("  [%s] %s" % (k, f))
    return 0 if n_fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Independent-route numerical verification of every closed form in Study 26.

Each group recomputes a claim from its definition (bounded numerical optimisation,
bisection roots, finite-difference derivatives, an independent dual bisection for the
water-filling level, scipy quadrature, mpmath with 60 digits) instead of trusting the
helper it checks.  Two release-blocking rules are enforced for every proposition:

  1. comparative statics — EVERY parameter that appears in a printed comparative-statics
     claim gets a central finite-difference sign check (`check_param_signs`); an omitted
     parameter is a FAIL.  When a sign is conditional the condition is stated and both
     sides of the boundary are sampled;
  2. boundaries — both sides of every boundary condition are sampled (`both_sides`, at
     eps = 1e-6, 1e-4 and 1e-2):
     P1  z = 1 (interior vs alert-all corner), capacity boundary kappa = kappa_s,
         alert-all corner t = 0, programme survival boundary phi = NB, t_cap = 0;
     P2  FNR-equalising floor t_M = Delta, participation boundary t_bar = t_be,V,
         group corner z_g = 1, noise boundary Delta = 0 (no gap);
     P3  ICER boundaries rho_1 = rho_2 (nurse skipped) and rho_2 = rho_3 (physician
         skipped), the outer-instrument boundaries c_d = rho_1 and c_d = c_p/s_p of the
         exact envelope conditions max(r_01,0)<min(r_12,r_13,1) and
         max(r_12,r_02,0)<min(r_23,1), their two counterexamples to the old ICER-only
         claim, a deterministic 2000-ladder random cross-check against the
         winning-interval route, and the threshold corners r_01 = 1, r_23 = 1;
     P4  active-set boundaries x_k = mu (entry of classes 5, 4, 2 and 1), single-active
         and all-active corners, dual feasibility on inactive classes;
     P5  separation boundary delta = delta_max(k), review-time boundary h = h_col
         (q* finite at the boundary, q* diverges as h -> 0), cap TPR = min{1, alpha/delta}
         at alpha = delta and alpha > delta, believed boundary delta_max^b (rho < 1),
         overconfident-escalation witness, and the delta_0 >= 1 corner.
     No check is a placeholder `x > 0 or x < 0` test.  Checks that compare a helper
     with its own definition are counted separately as `identities` (audit m8), so
     `n_independent = n_checks - n_identities` is reported next to the total.

Usage: python3 src/verify_theory.py
Writes results/theory_verification.json (deterministic fields only; no wall-clock time)
and exits 1 on any failure.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from typing import Callable, Dict, List

import numpy as np
from scipy import integrate, optimize

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import theory as th            # noqa: E402

OUT = os.path.join(ROOT, "results", "theory_verification.json")
EPS_LIST = (1e-6, 1e-4, 1e-2)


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
        """A check that compares a helper with its own definition (audit m8).

        It is still evaluated and counted in `checks`, but also counted in
        `identities` so the independent-route total is reported honestly.
        """
        self.identities += 1
        self.check(cond, msg, residual)

    def done(self) -> Dict:
        return {"name": self.name, "checks": self.checks, "identities": self.identities,
                "independent": self.checks - self.identities,
                "fails": self.fails[:40], "n_fail": len(self.fails),
                "max_residual": max(self.res) if self.res else 0.0}


def central_diff(f, x, i, rel: float = 1e-6) -> float:
    """Central finite-difference partial of f w.r.t. x[i]."""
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
    """Rule 1: finite-difference sign for EVERY named parameter (no omission)."""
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
                "%s d/d%s = %+.6g (sign %+d) expected %+d" % (tag, name, d, got, expected[name]))


def both_sides(boundary_side, eps: float = 1e-3):
    """Rule 2: cross-sample a boundary on both sides (+eps and -eps)."""
    return [(+eps, boundary_side(+eps)), (-eps, boundary_side(-eps))]


def bisect(f: Callable[[float], float], lo: float, hi: float, n: int = 200) -> float:
    flo = f(lo)
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        fm = f(mid)
        if (fm > 0.0) == (flo > 0.0):
            lo, flo = mid, fm
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ===========================================================================
# P1 — alert fatigue and the optimal alert threshold
# ===========================================================================
# (L, p, beta, c, kappa, phi)
P1_SETS = [
    (100.0, 0.05, 0.5, 6.0, 0.12, 0.9),    # baseline, binding, survives
    (100.0, 0.05, 0.5, 6.0, 0.05, 0.9),    # binding strongly
    (100.0, 0.05, 0.5, 6.0, 0.25, 0.9),    # slack
    (100.0, 0.02, 0.5, 6.0, 0.12, 0.9),
    (100.0, 0.10, 0.5, 6.0, 0.12, 0.9),
    (200.0, 0.05, 0.5, 6.0, 0.12, 0.9),
    (50.0, 0.05, 0.5, 6.0, 0.12, 0.9),
    (100.0, 0.05, 0.5, 3.0, 0.12, 0.9),
    (100.0, 0.05, 0.5, 12.0, 0.12, 0.9),
    (100.0, 0.05, 0.3, 6.0, 0.12, 0.9),
    (100.0, 0.05, 0.7, 6.0, 0.12, 0.9),
    (100.0, 0.05, 0.85, 6.0, 0.12, 0.9),
    (100.0, 0.20, 0.5, 6.0, 0.12, 0.9),    # z >= 1: alert-all corner
    (150.0, 0.08, 0.4, 5.0, 0.10, 0.5),
    (100.0, 0.05, 0.5, 6.0, 0.12, 1.10),   # collapse (phi > NB)
    (100.0, 0.05, 0.5, 6.0, 0.01, 0.9),
]


def g1_alert_routes() -> Group:
    g = Group("g1_alert_routes")
    for (L, p, beta, c, kappa, phi) in P1_SETS:
        tag = "P1 %s" % ((L, p, beta, c, kappa, phi),)
        z = th.p1_z(L, p, beta, c)
        ts = th.p1_t_star(L, p, beta, c)
        tcap = th.p1_t_cap(p, kappa)
        topt = th.p1_t_opt(L, p, beta, c, kappa)
        C = lambda t: th.p1_cost(L, p, beta, c, t)
        Cp = lambda t: L * p * beta * math.exp(-beta * t) - c * (1.0 - p) * math.exp(-t)
        Linf = L * p
        # FNR/TPR identity and FPR
        g.identity(abs(th.p1_tpr(ts, beta) + th.p1_fnr(ts, beta) - 1.0) < 1e-12,
                "P1 TPR + FNR = 1 %s" % tag)
        g.identity(abs(th.p1_fpr(ts) - math.exp(-ts)) < 1e-12, "P1 FPR = e^{-t} %s" % tag)
        if z < 1.0:
            g.check(abs(Cp(ts)) < 1e-10, "P1 FOC at t* %s" % tag, Cp(ts))
            h = 1e-5
            second = (C(ts + h) - 2.0 * C(ts) + C(ts - h)) / (h * h)
            g.check(second > 0.0, "P1 C strictly convex at t* %s" % tag)
            res = optimize.minimize_scalar(C, bounds=(0.0, 60.0), method="bounded",
                                           options={"xatol": 1e-11})
            g.check(abs(res.x - ts) < 1e-5, "P1 numeric argmin %.9g vs t* %.9g %s"
                    % (res.x, ts, tag), res.x - ts)
            g.check(abs(res.fun - th.p1_cost_star(L, p, beta, c)) < 1e-6,
                    "P1 cost_star closed form %s" % tag,
                    res.fun - th.p1_cost_star(L, p, beta, c))
            root = bisect(Cp, 0.0, max(10.0, ts * 2.0))
            g.check(abs(root - ts) < 1e-8, "P1 bisection t* %.10g vs %.10g %s"
                    % (root, ts, tag), root - ts)
            g.check(abs(th.p1_cost_star(L, p, beta, c) - C(ts)) < 1e-10,
                    "P1 C(t*) = cost_star %s" % tag)
            g.check(abs(th.p1_nb_unconstrained(L, p, beta, c)
                        - (Linf - C(ts))) < 1e-10,
                    "P1 NB closed form = Lp - C(t*) %s" % tag)
            g.check(th.p1_nb_unconstrained(L, p, beta, c) > 0.0,
                    "P1 NB positive in interior %s" % tag)
        else:
            g.check(ts == 0.0, "P1 t* = 0 when z >= 1 %s" % tag)
            g.check(Cp(0.0) >= -1e-12, "P1 C'(0) >= 0 when z >= 1 %s" % tag)
            g.check(abs(th.p1_cost_star(L, p, beta, c) - c * (1.0 - p)) < 1e-12,
                    "P1 corner cost = c(1-p) %s" % tag)
            g.identity(abs(th.p1_nb_unconstrained(L, p, beta, c) - (Linf - c * (1.0 - p)))
                    < 1e-12, "P1 corner NB = Lp - c(1-p) %s" % tag)
        # constrained optimum
        g.identity(abs(topt - max(ts, tcap)) < 1e-15, "P1 t_opt = max(t*, t_cap) %s" % tag)
        binds = th.p1_capacity_binds(L, p, beta, c, kappa)
        nb = th.p1_nb(L, p, beta, c, kappa)
        g.identity(abs(nb - (Linf - th.p1_cost_opt(L, p, beta, c, kappa))) < 1e-12,
                "P1 NB = Lp - C(t_opt) %s" % tag)
        if binds:
            g.check(tcap > ts + 1e-15, "P1 binding implies t_cap > t* %s" % tag)
            g.check(abs((1.0 - p) * math.exp(-tcap) - kappa) < 1e-12,
                    "P1 capacity binds with equality (1-p)e^{-t_cap} = kappa %s" % tag)
            g.check(abs(nb - th.p1_nb_binding(L, p, beta, c, kappa)) < 1e-10,
                    "P1 NB equals the binding closed form %s" % tag,
                    nb - th.p1_nb_binding(L, p, beta, c, kappa))
        else:
            g.check(abs(topt - ts) < 1e-15, "P1 slack: t_opt = t* %s" % tag)
            g.check(abs(nb - th.p1_nb_unconstrained(L, p, beta, c)) < 1e-10,
                    "P1 slack NB = unconstrained NB %s" % tag)
        # optimality against a dense grid on the feasible set [t_cap, 60]
        grid = [tcap + (60.0 - tcap) * k / 400.0 for k in range(401)]
        worst = min(C(t) for t in grid)
        g.check(th.p1_cost_opt(L, p, beta, c, kappa) <= worst + 1e-9,
                "P1 t_opt is the constrained minimum on the grid %s" % tag)
        # survival boundary in phi around NB
        g.check(th.p1_survives(L, p, beta, c, kappa, nb * (1.0 - 1e-6)),
                "P1 survives below the phi boundary %s" % tag)
        g.check(not th.p1_survives(L, p, beta, c, kappa, nb * (1.0 + 1e-6) + 1e-12),
                "P1 collapses above the phi boundary %s" % tag)
        g.identity(th.p1_survives(L, p, beta, c, kappa, phi) == (phi < nb),
                "P1 survives flag matches phi < NB %s" % tag)
    # capacity boundary kappa = kappa_s on both sides (eps 1e-6, 1e-4, 1e-2)
    L, p, beta, c = 100.0, 0.05, 0.5, 6.0
    ks = th.p1_kappa_star(L, p, beta, c)
    ts = th.p1_t_star(L, p, beta, c)
    g.identity(abs(ks - (1.0 - p) * math.exp(-ts)) < 1e-14,
            "P1 kappa_s = (1-p)e^{-t*}")
    g.check(abs(th.p1_t_cap(p, ks) - ts) < 1e-10,
            "P1 t_cap(kappa_s) = t* (continuity at the capacity boundary)")
    for eps in EPS_LIST:
        g.check(th.p1_capacity_binds(L, p, beta, c, ks * (1.0 + eps)) is False,
                "P1 slack just above kappa_s (eps %g)" % eps)
        g.check(th.p1_capacity_binds(L, p, beta, c, ks * (1.0 - eps)) is True,
                "P1 binds just below kappa_s (eps %g)" % eps)
        g.check(abs(th.p1_t_opt(L, p, beta, c, ks * (1.0 + eps)) - ts) < 1e-12,
                "P1 t_opt = t* above kappa_s (eps %g)" % eps)
        g.check(th.p1_t_opt(L, p, beta, c, ks * (1.0 - eps)) > ts,
                "P1 t_opt rises above t* below kappa_s (eps %g)" % eps)
    # alert-all corner z = 1: sample both sides in p
    z1 = th.p1_z(L, p, beta, c)
    # solve z(p) = 1: L p beta = c(1-p)  ->  p = c/(L beta + c)
    p_corner = c / (L * beta + c)
    g.check(abs(th.p1_z(L, p_corner, beta, c) - 1.0) < 1e-12, "P1 z(p_corner) = 1")
    for eps in EPS_LIST:
        g.check(th.p1_t_star(L, p_corner * (1.0 + eps), beta, c) == 0.0,
                "P1 t* = 0 just above p_corner (eps %g)" % eps)
        g.check(th.p1_t_star(L, p_corner * (1.0 - eps), beta, c) > 0.0,
                "P1 t* > 0 just below p_corner (eps %g)" % eps)
    # at the alert-all corner the cost is C(0) = c(1-p) and FNR = 0
    g.check(abs(th.p1_fnr(0.0, beta)) < 1e-15, "P1 FNR(0) = 0 (cap TPR = 1 at t = 0)")
    g.check(abs(th.p1_tpr(0.0, beta) - 1.0) < 1e-15, "P1 TPR(0) = 1")
    # small capacity forces t_cap well above t*, NB still positive for kappa > 0
    g.check(th.p1_nb(L, p, beta, c, 0.005) > 0.0, "P1 NB positive at tiny kappa")
    g.check(z1 < 1.0, "P1 baseline z < 1 (interior)")
    return g


def g1_statics() -> Group:
    g = Group("g1_statics")
    names = ["L", "p", "beta", "c"]
    # interior baseline: t* = 1.6484 < 1/beta = 2 -> d t*/d beta < 0
    check_param_signs(g, lambda x: th.p1_t_star(x[0], x[1], x[2], x[3]),
                      [100.0, 0.05, 0.5, 6.0], names,
                      {"L": -1, "p": -1, "beta": -1, "c": 1}, tag="P1 t* base")
    # the other side of the beta condition: t* > 1/beta -> d t*/d beta > 0
    t_alt = th.p1_t_star(100.0, 0.002, 0.2, 6.0)
    g.check(t_alt > 1.0 / 0.2, "P1 alt point has t* > 1/beta (t*=%.4f)" % t_alt)
    check_param_signs(g, lambda x: th.p1_t_star(x[0], x[1], x[2], x[3]),
                      [100.0, 0.002, 0.2, 6.0], names,
                      {"L": -1, "p": -1, "beta": 1, "c": 1}, tag="P1 t* alt")
    for beta in (0.2, 0.4, 0.5, 0.7, 0.85):
        ts = th.p1_t_star(100.0, 0.05, beta, 6.0)
        d = central_diff(lambda x: th.p1_t_star(x[0], x[1], x[2], x[3]),
                         [100.0, 0.05, beta, 6.0], 2)
        g.check(sign(d) == sign(ts - 1.0 / beta),
                "P1 d t*/d beta sign = sign(t* - 1/beta) at beta=%g" % beta)
    check_param_signs(g, lambda x: th.p1_t_cap(x[0], x[1]), [0.05, 0.12],
                      ["p", "kappa"], {"p": -1, "kappa": -1}, tag="P1 t_cap")
    check_param_signs(g, lambda x: th.p1_nb_binding(x[0], x[1], x[2], x[3], x[4]),
                      [100.0, 0.05, 0.5, 6.0, 0.12],
                      ["L", "p", "beta", "c", "kappa"],
                      {"L": 1, "p": 1, "beta": -1, "c": -1, "kappa": 1},
                      tag="P1 NB binding")
    # the collapse boundary kappa_s equals (1-p) e^{-t*} at every sampled p
    for p in (0.02, 0.05, 0.1, 0.2):
        ks = th.p1_kappa_star(100.0, p, 0.5, 6.0)
        g.identity(abs(ks - (1.0 - p) * math.exp(-th.p1_t_star(100.0, p, 0.5, 6.0))) < 1e-14,
                "P1 kappa_s identity at p=%g" % p)
        g.check(0.0 < ks < 1.0 - p + 1e-15,
                "P1 kappa_s lies in (0, 1-p] at p=%g" % p)
    return g


# ===========================================================================
# P2 — two-group equity gap
# ===========================================================================
# (piV, pM, pV, beta, L, c, delta)
P2_SETS = [
    (0.2, 0.06, 0.06, 0.5, 100.0, 6.0, 1.5),   # baseline
    (0.2, 0.06, 0.06, 0.5, 100.0, 6.0, 0.0),   # no noise: no gap
    (0.2, 0.06, 0.06, 0.5, 100.0, 6.0, 0.5),
    (0.2, 0.06, 0.06, 0.5, 100.0, 6.0, 2.0),
    (0.2, 0.06, 0.06, 0.5, 100.0, 6.0, 2.5),   # participation collapse
    (0.2, 0.10, 0.06, 0.5, 100.0, 6.0, 1.5),
    (0.2, 0.03, 0.06, 0.5, 100.0, 6.0, 1.5),
    (0.2, 0.06, 0.10, 0.5, 100.0, 6.0, 1.5),
    (0.2, 0.06, 0.03, 0.5, 100.0, 6.0, 1.5),
    (0.5, 0.06, 0.06, 0.5, 100.0, 6.0, 1.5),
    (0.2, 0.06, 0.06, 0.3, 100.0, 6.0, 1.5),
    (0.2, 0.06, 0.06, 0.7, 100.0, 6.0, 1.5),
    (0.2, 0.06, 0.06, 0.5, 50.0, 6.0, 1.5),
    (0.2, 0.06, 0.06, 0.5, 200.0, 6.0, 1.5),
    (0.2, 0.06, 0.06, 0.5, 100.0, 3.0, 1.5),
    (0.2, 0.06, 0.06, 0.5, 100.0, 12.0, 1.5),
    (0.2, 0.10, 0.10, 0.5, 200.0, 3.0, 0.0),   # both corners z >= 1
    (0.1, 0.04, 0.09, 0.4, 120.0, 5.0, 1.0),
    (0.3, 0.08, 0.05, 0.6, 80.0, 4.0, 2.0),
]


def g2_equity_routes() -> Group:
    g = Group("g2_equity_routes")
    for (piV, pM, pV, beta, L, c, delta) in P2_SETS:
        tag = "P2 %s" % ((piV, pM, pV, beta, L, c, delta),)
        kv = th.p2_kappa_V(beta, delta)
        g.identity(abs(kv - math.exp(-beta * delta)) < 1e-14, "P2 kappa_V = e^{-beta Delta} %s" % tag)
        g.check(0.0 < kv <= 1.0 + 1e-15, "P2 kappa_V in (0,1] %s" % tag)
        for (p_g, kg, nm) in ((pM, 1.0, "M"), (pV, kv, "V")):
            z_g = th.p2_group_z(L, p_g, beta, c, kg)
            t_g = th.p2_t_group(L, p_g, beta, c, kg)
            Cg = lambda t: th.p2_cost_group(L, p_g, beta, c, kg, t)
            Cgp = lambda t: L * p_g * beta * kg * math.exp(-beta * t) - c * (1.0 - p_g) * math.exp(-t)
            if z_g < 1.0:
                g.check(t_g > 0.0, "P2 %s t_g* > 0 in interior %s" % (nm, tag))
                g.check(abs(Cgp(t_g)) < 1e-10, "P2 %s FOC at t_g* %s" % (nm, tag), Cgp(t_g))
                res = optimize.minimize_scalar(Cg, bounds=(0.0, 60.0), method="bounded",
                                               options={"xatol": 1e-11})
                g.check(abs(res.x - t_g) < 1e-5, "P2 %s numeric argmin vs t_g* %s" % (nm, tag),
                        res.x - t_g)
                g.check(abs(th.p2_cost_group_star(L, p_g, beta, c, kg) - Cg(t_g)) < 1e-10,
                        "P2 %s cost_star = C_g(t_g*) %s" % (nm, tag))
            else:
                g.check(t_g == 0.0, "P2 %s corner t_g* = 0 when z_g >= 1 %s" % (nm, tag))
                g.check(Cgp(0.0) >= -1e-12, "P2 %s C_g'(0) >= 0 at corner %s" % (nm, tag))
                g.check(abs(th.p2_cost_group_star(L, p_g, beta, c, kg)
                            - Cg(0.0)) < 1e-12, "P2 %s corner cost %s" % (nm, tag))
        tM = th.p2_t_group(L, pM, beta, c, 1.0)
        tV = th.p2_t_group(L, pV, beta, c, kv)
        tbar = th.p2_t_bar(L, beta, c, piV, pM, pV, delta)
        Cbar = lambda t: th.p2_common_cost(L, beta, c, piV, pM, pV, delta, t)
        zbar = th.p2_z_bar(L, beta, c, piV, pM, pV, delta)
        if zbar < 1.0:
            resb = optimize.minimize_scalar(Cbar, bounds=(0.0, 60.0), method="bounded",
                                            options={"xatol": 1e-11})
            g.check(abs(resb.x - tbar) < 1e-5, "P2 pooled numeric argmin vs t_bar* %s" % tag,
                    resb.x - tbar)
            g.check(abs(Cbar(tbar) - th.p2_common_cost_star(L, beta, c, piV, pM, pV, delta))
                    < 1e-10, "P2 pooled closed form at t_bar* %s" % tag)
            h = 1e-5
            cpp = (Cbar(tbar + h) - 2.0 * Cbar(tbar) + Cbar(tbar - h)) / (h * h)
            g.check(cpp > 0.0, "P2 pooled cost locally convex at t_bar* %s" % tag)
        else:
            g.check(tbar == 0.0, "P2 pooled corner t_bar* = 0 when z_bar >= 1 %s" % tag)
            g.check(abs(th.p2_common_cost_star(L, beta, c, piV, pM, pV, delta)
                        - Cbar(0.0)) < 1e-12, "P2 pooled corner cost %s" % tag)
        sep = th.p2_sep_cost_star(L, beta, c, piV, pM, pV, delta)
        cm = th.p2_cost_group_star(L, pM, beta, c, 1.0)
        cv = th.p2_cost_group_star(L, pV, beta, c, kv)
        g.identity(abs(sep - ((1.0 - piV) * cm + piV * cv)) < 1e-12,
                "P2 sep cost = weighted group optima %s" % tag)
        common = th.p2_common_cost_star(L, beta, c, piV, pM, pV, delta)
        g.check(common - sep >= -1e-10, "P2 social cost of a common threshold >= sep %s" % tag)
        # FNR gap identity at several thresholds
        for t in (0.0, 0.5, 1.0, 2.0, 4.0):
            fnrM = 1.0 - math.exp(-beta * t)
            fnrV = 1.0 - kv * math.exp(-beta * t)
            gap = th.p2_fnr_gap(beta, delta, t)
            g.check(abs(gap - (fnrV - fnrM)) < 1e-13, "P2 gap = FNR_V - FNR_M at t=%g %s" % (t, tag))
            g.check(gap >= -1e-15, "P2 gap non-negative at t=%g %s" % (t, tag))
        g.check(abs(th.p2_fnr_gap(beta, delta, 0.0) - (1.0 - kv)) < 1e-14,
                "P2 gap at t = 0 is 1 - kappa_V %s" % tag)
        # gap is decreasing in t whenever there is noise (Delta > 0)
        if delta > 0.0:
            for t in (0.3, 1.0, 2.0):
                g.check(th.p2_fnr_gap(beta, delta, t + 1e-4) < th.p2_fnr_gap(beta, delta, t),
                        "P2 gap decreases in t at t=%g %s" % (t, tag))
        else:
            g.check(abs(th.p2_fnr_gap(beta, delta, 1.0)) < 1e-15,
                    "P2 no noise: gap identically zero at t=1 %s" % tag)
        # equal-FNR offset and the floor t_M = Delta on both sides
        tV_eq = th.p2_t_equal_fnr(tM, delta)
        if tM > delta + 1e-12:
            g.identity(abs(tV_eq - (tM - delta)) < 1e-15, "P2 equal-FNR offset t_V = t_M - Delta %s" % tag)
            g.check(abs((1.0 - kv * math.exp(-beta * tV_eq)) - (1.0 - math.exp(-beta * tM))) < 1e-12,
                    "P2 equal-FNR thresholds equalise FNR %s" % tag)
            g.check(th.p2_residual_gap(tM, beta, delta) == 0.0,
                    "P2 residual gap zero above the floor %s" % tag)
        else:
            g.identity(tV_eq == 0.0, "P2 equal-FNR floor binds (t_V = 0) %s" % tag)
            g.check(abs(th.p2_residual_gap(tM, beta, delta)
                        - (math.exp(-beta * tM) - math.exp(-beta * delta))) < 1e-14,
                    "P2 residual gap closed form below the floor %s" % tag)
        # floor boundary t_M = Delta, both sides (eps 1e-6, 1e-4, 1e-2)
        if delta > 0.0:
            for eps in EPS_LIST:
                hi = th.p2_t_equal_fnr(delta * (1.0 + eps), delta)
                lo = th.p2_t_equal_fnr(delta * (1.0 - eps), delta)
                g.check(hi > 0.0 and abs(th.p2_residual_gap(delta * (1.0 + eps), beta, delta)) < 1e-14,
                        "P2 equal-FNR exact above t_M = Delta (eps %g) %s" % (eps, tag))
                g.check(lo == 0.0 and th.p2_residual_gap(delta * (1.0 - eps), beta, delta) > 0.0,
                        "P2 residual gap positive below t_M = Delta (eps %g) %s" % (eps, tag))
        # participation boundary t_be,V on both sides
        tbe = th.p2_t_be_V(L, pV, beta, c, delta)
        nbv = lambda t: th.p2_nb_V(L, pV, beta, c, delta, t)
        if tbe > 0.0:
            g.check(abs(nbv(tbe)) < 1e-10, "P2 NB_V(t_be,V) = 0 %s" % tag, nbv(tbe))
            for eps in EPS_LIST:
                g.check(nbv(tbe * (1.0 + eps)) > 0.0,
                        "P2 V participates just above t_be,V (eps %g) %s" % (eps, tag))
                g.check(nbv(tbe * (1.0 - eps)) < 0.0,
                        "P2 V harmed just below t_be,V (eps %g) %s" % (eps, tag))
                g.identity(th.p2_participates_V(L, pV, beta, c, delta, tbe * (1.0 + eps)) is True,
                        "P2 participates_V True above t_be,V (eps %g) %s" % (eps, tag))
                g.identity(th.p2_participates_V(L, pV, beta, c, delta, tbe * (1.0 - eps)) is False,
                        "P2 participates_V False below t_be,V (eps %g) %s" % (eps, tag))
        else:
            g.check(nbv(0.5) > 0.0, "P2 NB_V positive for all t > 0 when t_be,V = 0 %s" % tag)
        # participation flag at the pooled optimum matches the sign
        g.check((th.p2_nb_V(L, pV, beta, c, delta, tbar) > 0.0) == (tbar >= tbe - 1e-12),
                "P2 pooled participation flag matches t_bar vs t_be,V %s" % tag)
        # noise corner Delta = 0: gap vanishes and tV = tM
        if delta == 0.0:
            g.check(abs(kv - 1.0) < 1e-15 and th.p2_fnr_gap(beta, 0.0, 1.0) == 0.0,
                    "P2 no noise: gap zero %s" % tag)
            g.check(abs(tV - tM) < 1e-14, "P2 no noise: t_V = t_M %s" % tag)
        # TPR cap: at t = 0 the majority sensitivity is exactly 1 (not above)
        g.check(abs(th.p1_tpr(0.0, beta) - 1.0) < 1e-15, "P2 TPR_M(0) = 1 (cap) %s" % tag)
        g.check(1.0 - kv < 1.0 + 1e-15, "P2 FNR_V(0) = 1 - kappa_V <= 1 %s" % tag)
    return g


def g2_statics() -> Group:
    g = Group("g2_statics")
    # group M: t_M wrt [L, pM, beta, c]; baseline tM = 1.2625 < 1/beta = 2 -> beta < 0
    tM = th.p2_t_group(100.0, 0.06, 0.5, 6.0, 1.0)
    g.check(tM < 2.0, "P2 baseline t_M < 1/beta (t_M=%.4f)" % tM)
    check_param_signs(g, lambda x: th.p2_t_group(x[0], x[1], x[2], x[3], 1.0),
                      [100.0, 0.06, 0.5, 6.0], ["L", "pM", "beta", "c"],
                      {"L": -1, "pM": -1, "beta": -1, "c": 1}, tag="P2 t_M")
    # group V: t_V wrt [L, pV, beta, delta, c]; at baseline d/dbeta > 0 (noise dominates)
    tV = th.p2_t_group(100.0, 0.06, 0.5, 6.0, th.p2_kappa_V(0.5, 1.5))
    g.check(tV + 1.5 - 2.0 > 0.0, "P2 baseline t_V + Delta > 1/beta (t_V=%.4f)" % tV)
    check_param_signs(g, lambda x: th.p2_t_group(x[0], x[1], x[2], x[4], th.p2_kappa_V(x[2], x[3])),
                      [100.0, 0.06, 0.5, 1.5, 6.0], ["L", "pV", "beta", "delta", "c"],
                      {"L": -1, "pV": -1, "beta": 1, "delta": 1, "c": 1}, tag="P2 t_V")
    for (beta, delta) in ((0.5, 1.5), (0.3, 1.0), (0.7, 2.0)):
        t = th.p2_t_group(100.0, 0.06, beta, 6.0, th.p2_kappa_V(beta, delta))
        d = central_diff(lambda x: th.p2_t_group(x[0], x[1], x[2], x[4], th.p2_kappa_V(x[2], x[3])),
                         [100.0, 0.06, beta, delta, 6.0], 2)
        g.check(sign(d) == sign(t + delta - 1.0 / beta),
                "P2 d t_V*/d beta sign = sign(t_V + Delta - 1/beta) at beta=%g Delta=%g" % (beta, delta))
    # t_be,V has the same formula as t_V and the same signs
    check_param_signs(g, lambda x: th.p2_t_be_V(x[0], x[1], x[2], x[3], x[4]),
                      [100.0, 0.06, 0.5, 6.0, 1.5], ["L", "pV", "beta", "c", "delta"],
                      {"L": -1, "pV": -1, "beta": 1, "c": 1, "delta": 1}, tag="P2 t_be,V")
    # pooled threshold statics: [L, beta, c, piV, pM, pV, delta]
    check_param_signs(g, lambda x: th.p2_t_bar(x[0], x[1], x[2], x[3], x[4], x[5], x[6]),
                      [100.0, 0.5, 6.0, 0.2, 0.06, 0.06, 1.5],
                      ["L", "beta", "c", "piV", "pM", "pV", "delta"],
                      {"L": -1, "beta": -1, "c": 1, "piV": 1, "pM": -1, "pV": -1, "delta": 1},
                      tag="P2 t_bar")
    # gap G(t) in t and Delta
    d_t = central_diff(lambda x: th.p2_fnr_gap(0.5, 1.5, x[0]), [1.0], 0)
    g.check(d_t < 0.0, "P2 d G/d t < 0")
    d_D = central_diff(lambda x: th.p2_fnr_gap(0.5, x[0], 1.0), [1.5], 0)
    g.check(d_D > 0.0, "P2 d G/d Delta > 0")
    # NB_V statics: [L, pV, beta, c, delta] at a point with positive NB
    check_param_signs(g, lambda x: th.p2_nb_V(x[0], x[1], x[2], x[3], x[4], 1.4856),
                      [100.0, 0.06, 0.5, 6.0, 1.5],
                      ["L", "pV", "beta", "c", "delta"],
                      {"L": 1, "pV": 1, "beta": -1, "c": -1, "delta": -1}, tag="P2 NB_V")
    return g


# ===========================================================================
# P3 — risk-stratified triage ladder
# ===========================================================================
# (L, cn, sn, cp, sp, cd)
P3_SETS = [
    (200.0, 16.0, 0.6, 40.0, 0.9, 56.0),
    (100.0, 16.0, 0.6, 40.0, 0.9, 56.0),
    (400.0, 16.0, 0.6, 40.0, 0.9, 56.0),
    (200.0, 8.0, 0.6, 40.0, 0.9, 56.0),
    (200.0, 24.0, 0.6, 40.0, 0.9, 56.0),
    (200.0, 16.0, 0.5, 40.0, 0.9, 56.0),
    (200.0, 16.0, 0.7, 40.0, 0.9, 56.0),
    (200.0, 16.0, 0.6, 30.0, 0.9, 56.0),
    (200.0, 16.0, 0.6, 48.0, 0.9, 56.0),     # physician skipped
    (200.0, 16.0, 0.6, 40.0, 0.95, 56.0),
    (200.0, 16.0, 0.6, 40.0, 0.80, 56.0),
    (200.0, 16.0, 0.6, 40.0, 0.9, 40.0),     # work-up dominates physician
    (200.0, 16.0, 0.6, 40.0, 0.9, 80.0),
    (200.0, 8.0, 0.6, 40.0, 0.95, 56.0),
    (200.0, 8.0, 0.8, 50.0, 0.9, 56.0),
    (300.0, 20.0, 0.65, 55.0, 0.92, 80.0),
    (150.0, 10.0, 0.55, 30.0, 0.85, 42.0),
    (250.0, 18.0, 0.6, 36.0, 0.9, 50.0),
    (50.0, 16.0, 0.6, 40.0, 0.9, 56.0),
    (600.0, 16.0, 0.6, 40.0, 0.9, 56.0),
    (200.0, 20.0, 0.65, 40.0, 0.9, 56.0),
    (200.0, 16.0, 0.6, 35.0, 0.85, 56.0),
]


def _p3_cost(th3_args, i, r):
    return th.p3_cost_instrument(i, r, *th3_args)


def _p3_interval_envelope(args):
    """Independent route for the envelope membership of each instrument.

    Instrument i beats every other instrument j on the open interval
    (max_{j<i} r_{ji}, min_{j>i} r_{ij}) with r_{ji} = (a_i - a_j)/[L (s_i - s_j)] for
    j < i and r_{ij} = (a_j - a_i)/[L (s_j - s_i)] for j > i, so it is on the lower
    envelope over r in [0, 1] iff that interval meets (0, 1).  Returns the set of i.
    """
    L, cn, sn, cp, sp, cd = args
    a = [0.0, cn, cp, cd]
    s = [0.0, sn, sp, 1.0]
    on = set()
    for i in range(4):
        lo = 0.0
        for j in range(i):
            lo = max(lo, (a[i] - a[j]) / (L * (s[i] - s[j])))
        hi = 1.0
        for j in range(i + 1, 4):
            hi = min(hi, (a[j] - a[i]) / (L * (s[j] - s[i])))
        if lo < hi:
            on.add(i)
    return on


def g3_ladder_routes() -> Group:
    g = Group("g3_ladder_routes")
    grid = [k / 4000.0 for k in range(4001)]
    for args in P3_SETS:
        (L, cn, sn, cp, sp, cd) = args
        tag = "P3 %s" % (args,)
        t3 = th.p3_thresholds(L, cn, sn, cp, sp, cd)
        lad = th.p3_ladder(L, cn, sn, cp, sp, cd)
        g.identity(abs(t3["r01"] - cn / (sn * L)) < 1e-14, "P3 r01 identity %s" % tag)
        g.identity(abs(t3["r12"] - (cp - cn) / ((sp - sn) * L)) < 1e-14, "P3 r12 identity %s" % tag)
        g.identity(abs(t3["r23"] - (cd - cp) / ((1.0 - sp) * L)) < 1e-14, "P3 r23 identity %s" % tag)
        g.identity(abs(t3["r01"] * L - t3["rho1"]) < 1e-12, "P3 r01 L = rho1 %s" % tag)
        g.identity(abs(t3["r12"] * L - t3["rho2"]) < 1e-12, "P3 r12 L = rho2 %s" % tag)
        g.identity(abs(t3["r23"] * L - t3["rho3"]) < 1e-12, "P3 r23 L = rho3 %s" % tag)
        g.identity(th.p3_order_valid(L, cn, sn, cp, sp, cd) == (t3["rho1"] < t3["rho2"] < t3["rho3"]),
                   "P3 order_valid = (rho1 < rho2 < rho3) %s" % tag)
        # ICER order flags (renamed from nurse_active/phys_active, audit m7): they measure
        # the ICER ordering rho_1 < rho_2 < rho_3, NOT envelope membership (audit M2).
        g.check(lad["icer_order_nurse"] == (t3["rho1"] < t3["rho2"]),
                "P3 icer_order_nurse = (rho1 < rho2) %s" % tag)
        g.check(lad["icer_order_nurse"] == (cn / sn < cp / sp),
                "P3 icer_order_nurse = (c_n/s_n < c_p/s_p) %s" % tag)
        g.check(lad["icer_order_phys"] == (t3["rho2"] < t3["rho3"]),
                "P3 icer_order_phys = (rho2 < rho3) %s" % tag)
        # exact envelope conditions (audit M2): closed form vs the hull algorithm vs the
        # independent winning-interval route, plus the stated equivalences.
        ec = th.p3_envelope_conditions(L, cn, sn, cp, sp, cd)
        g.check(ec["nurse_on_envelope"] == (1 in lad["active"]),
                "P3 nurse on envelope: max-min condition = hull %s" % tag)
        g.check(ec["phys_on_envelope"] == (2 in lad["active"]),
                "P3 physician on envelope: max-min condition = hull %s" % tag)
        g.check(ec["nurse_on_envelope"] == (ec["nurse_lo"] < ec["nurse_hi"]),
                "P3 nurse max(r01,0) < min(r12,r13,1) %s" % tag)
        g.check(ec["phys_on_envelope"] == (ec["phys_lo"] < ec["phys_hi"]),
                "P3 physician max(r12,r02,0) < min(r23,1) %s" % tag)
        g.check(ec["nurse_on_envelope"] == ((cn / sn < cp / sp) and (cd > t3["rho1"])
                                            and (t3["r01"] < 1.0)),
                "P3 nurse equivalence c_n/s_n<c_p/s_p, c_d>rho1, r01<1 %s" % tag)
        g.check(ec["phys_on_envelope"] == ((t3["rho2"] < t3["rho3"]) and (cp / sp < cd)
                                           and (max(t3["r12"], ec["r02"]) < 1.0)),
                "P3 physician equivalence rho2<rho3, c_p/s_p<c_d, max(r12,r02)<1 %s" % tag)
        g.check(ec["nurse_on_envelope"] == (1 in _p3_interval_envelope(args)),
                "P3 nurse envelope = winning-interval route %s" % tag)
        g.check(ec["phys_on_envelope"] == (2 in _p3_interval_envelope(args)),
                "P3 physician envelope = winning-interval route %s" % tag)
        g.check((1 not in lad["active"]) or (t3["rho1"] < t3["rho2"]),
                "P3 nurse on envelope implies rho1 < rho2 %s" % tag)
        g.check((2 not in lad["active"]) or (t3["rho2"] < t3["rho3"]),
                "P3 physician on envelope implies rho2 < rho3 %s" % tag)
        # brute-force lower envelope on a dense grid: ladder must choose the argmin
        cuts = lad["cuts"]
        active = lad["active"]
        mism = 0
        for r in grid:
            best = min(range(4), key=lambda i: (_p3_cost(args, i, r), i))
            band = th.p3_band_index(r, cuts)
            chosen = active[band]
            # ignore tie-sized differences (within 1e-9) and points next to a switch
            if abs(_p3_cost(args, chosen, r) - _p3_cost(args, best, r)) > 1e-9:
                mism += 1
        g.check(mism == 0, "P3 ladder equals brute-force lower envelope on grid (%d mism) %s"
                % (mism, tag))
        # population cost closed form vs independent quadrature
        sw = [c for c in cuts[1:-1]]
        q = integrate.quad(lambda r: min(_p3_cost(args, i, r) for i in range(4)),
                           0.0, 1.0, points=sw if sw else None, limit=200)[0]
        g.check(abs(q - lad["pop_cost"]) < 1e-8,
                "P3 pop_cost closed form vs quadrature %.10g vs %.10g %s"
                % (q, lad["pop_cost"], tag), q - lad["pop_cost"])
        g.check(abs(sum(lad["shares"]) - 1.0) < 1e-12, "P3 band shares sum to one %s" % tag)
        g.check(all(s >= 0.0 for s in lad["shares"]), "P3 band shares non-negative %s" % tag)
        g.identity(lad["all_four"] == (len(active) == 4 and 0.0 < t3["r01"] < t3["r12"] < t3["r23"] < 1.0),
                   "P3 all_four flag definition %s" % tag)
        # adjacent switch equality where the switch is on the envelope
        g.check(abs(_p3_cost(args, 0, t3["r01"]) - _p3_cost(args, 1, t3["r01"])) < 1e-10,
                "P3 C0(r01) = C1(r01) %s" % tag)
        g.check(abs(_p3_cost(args, 1, t3["r12"]) - _p3_cost(args, 2, t3["r12"])) < 1e-10,
                "P3 C1(r12) = C2(r12) %s" % tag)
        g.check(abs(_p3_cost(args, 2, t3["r23"]) - _p3_cost(args, 3, t3["r23"])) < 1e-10,
                "P3 C2(r23) = C3(r23) %s" % tag)
        if lad["nurse_on_envelope"] and 0.0 < t3["r01"] < 1.0:
            for eps in EPS_LIST:
                lo = t3["r01"] * (1.0 - eps)
                hi = t3["r01"] * (1.0 + eps)
                if lo > 0.0 and hi < 1.0:
                    g.check(th.p3_choice(lo, *args) == 0,
                            "P3 auto-pass wins just below r01 (eps %g) %s" % (eps, tag))
                    g.check(th.p3_choice(hi, *args) == 1,
                            "P3 nurse wins just above r01 (eps %g) %s" % (eps, tag))
        if lad["nurse_on_envelope"] and lad["phys_on_envelope"] and 0.0 < t3["r12"] < 1.0:
            for eps in EPS_LIST:
                lo = t3["r12"] * (1.0 - eps)
                hi = t3["r12"] * (1.0 + eps)
                if lo > 0.0 and hi < 1.0:
                    g.check(th.p3_choice(lo, *args) == 1,
                            "P3 nurse wins just below r12 (eps %g) %s" % (eps, tag))
                    g.check(th.p3_choice(hi, *args) == 2,
                            "P3 physician wins just above r12 (eps %g) %s" % (eps, tag))
        if lad["phys_on_envelope"] and 0.0 < t3["r23"] < 1.0:
            for eps in EPS_LIST:
                lo = t3["r23"] * (1.0 - eps)
                hi = t3["r23"] * (1.0 + eps)
                if lo > 0.0 and hi < 1.0:
                    g.check(th.p3_choice(lo, *args) == 2,
                            "P3 physician wins just below r23 (eps %g) %s" % (eps, tag))
                    g.check(th.p3_choice(hi, *args) == 3,
                            "P3 work-up wins just above r23 (eps %g) %s" % (eps, tag))
        # skipped instrument must not be on the envelope when the exact condition fails
        if not lad["nurse_on_envelope"]:
            for r in (0.1, 0.3, 0.5, 0.8):
                g.check(min(_p3_cost(args, 0, r), _p3_cost(args, 2, r), _p3_cost(args, 3, r))
                        < _p3_cost(args, 1, r) + 1e-12,
                        "P3 skipped nurse never strictly wins at r=%g %s" % (r, tag))
        if not lad["phys_on_envelope"]:
            for r in (0.1, 0.3, 0.5, 0.8):
                g.check(min(_p3_cost(args, 0, r), _p3_cost(args, 1, r), _p3_cost(args, 3, r))
                        < _p3_cost(args, 2, r) + 1e-12,
                        "P3 skipped physician never strictly wins at r=%g %s" % (r, tag))
        # threshold >= 1 means the next instrument is unreachable
        if t3["r23"] >= 1.0:
            g.check(3 not in active, "P3 work-up unreachable when r23 >= 1 %s" % tag)
        if t3["r12"] >= 1.0:
            g.check(2 not in active, "P3 physician unreachable when r12 >= 1 %s" % tag)
        if t3["r01"] >= 1.0:
            g.check(0 not in active, "P3 auto-pass unreachable when r01 >= 1 %s" % tag)
    # ICER boundary c_p = c_n s_p / s_n: nurse active above, skipped below (both sides)
    L, cn, sn, sp, cd = 200.0, 16.0, 0.6, 0.9, 56.0
    cp_n = cn * sp / sn          # = 24
    g.check(abs(th.p3_thresholds(L, cn, sn, cp_n, sp, cd)["rho1"]
                - th.p3_thresholds(L, cn, sn, cp_n, sp, cd)["rho2"]) < 1e-12,
            "P3 ICER boundary rho1 = rho2 at c_p = c_n s_p/s_n")
    for eps in EPS_LIST:
        g.check(th.p3_ladder(L, cn, sn, cp_n * (1.0 + eps), sp, cd)["nurse_on_envelope"],
                "P3 nurse on envelope just above the c_p boundary (eps %g)" % eps)
        g.check(not th.p3_ladder(L, cn, sn, cp_n * (1.0 - eps), sp, cd)["nurse_on_envelope"],
                "P3 nurse skipped just below the c_p boundary (eps %g)" % eps)
    # ICER boundary rho2 = rho3: c_p = [c_d (s_p - s_n) + c_n (1 - s_p)]/(1 - s_n) = 46
    cp_p = (cd * (sp - sn) + cn * (1.0 - sp)) / (1.0 - sn)
    g.check(abs(th.p3_thresholds(L, cn, sn, cp_p, sp, cd)["rho2"]
                - th.p3_thresholds(L, cn, sn, cp_p, sp, cd)["rho3"]) < 1e-12,
            "P3 ICER boundary rho2 = rho3 at c_p = %.10g" % cp_p)
    for eps in EPS_LIST:
        g.check(th.p3_ladder(L, cn, sn, cp_p * (1.0 - eps), sp, cd)["phys_on_envelope"],
                "P3 physician on envelope just below the rho2=rho3 boundary (eps %g)" % eps)
        g.check(not th.p3_ladder(L, cn, sn, cp_p * (1.0 + eps), sp, cd)["phys_on_envelope"],
                "P3 physician skipped just above the rho2=rho3 boundary (eps %g)" % eps)
    # threshold corner r01 = 1: L = c_n/s_n = 26.6667 with the ICER order intact
    L_c = cn / sn
    g.check(abs(th.p3_thresholds(L_c, cn, sn, 40.0, sp, cd)["r01"] - 1.0) < 1e-14,
            "P3 r01 = 1 at L = c_n/s_n")
    g.check(th.p3_ladder(L_c, cn, sn, 40.0, sp, cd)["active"] == [0],
            "P3 r01 = 1 corner: auto-pass covers the whole domain")
    for eps in EPS_LIST:
        g.check(0 in th.p3_ladder(L_c * (1.0 + eps), cn, sn, 40.0, sp, cd)["active"]
                and len(th.p3_ladder(L_c * (1.0 + eps), cn, sn, 40.0, sp, cd)["active"]) >= 2,
                "P3 nurse reached just above the r01 = 1 corner (eps %g)" % eps)
        g.check(th.p3_ladder(L_c * (1.0 - eps), cn, sn, 40.0, sp, cd)["active"] == [0],
                "P3 auto-pass only just below the r01 = 1 corner (eps %g)" % eps)
    # --- audit M2: counterexamples to the old "if and only if ICER order" claim ---------
    # (a) nurse in ICER order yet skipped by direct work-up (c_d = 20 < rho_1 = 26.67)
    ce = (200.0, 16.0, 0.6, 40.0, 0.9, 20.0)
    t3, lad, ec = th.p3_thresholds(*ce), th.p3_ladder(*ce), th.p3_envelope_conditions(*ce)
    g.check(t3["rho1"] < t3["rho2"] and t3["r01"] < t3["r12"],
            "P3 M2 counterexample nurse: old ICER condition holds (rho1<rho2, r01<r12)")
    g.check(abs(ec["r13"] - 0.05) < 1e-12 and ec["r13"] < ec["r01"],
            "P3 M2 counterexample nurse: r13 = 0.05 is the binding min (r13 < r01)")
    g.check((not ec["nurse_on_envelope"]) and (1 not in lad["active"]),
            "P3 M2 counterexample nurse: not on the envelope")
    g.check(lad["active"] == [0, 3], "P3 M2 counterexample nurse: active = [0, 3]")
    cd_b = ce[1] / ce[2]                      # c_d = rho_1 = 26.6667
    for eps in EPS_LIST:
        up = ce[:5] + (cd_b * (1.0 + eps),)
        dn = ce[:5] + (cd_b * (1.0 - eps),)
        g.check(th.p3_envelope_conditions(*up)["nurse_on_envelope"]
                and 1 in th.p3_ladder(*up)["active"],
                "P3 nurse enters just above c_d = rho_1 (eps %g)" % eps)
        g.check((not th.p3_envelope_conditions(*dn)["nurse_on_envelope"])
                and 1 not in th.p3_ladder(*dn)["active"],
                "P3 nurse skipped just below c_d = rho_1 (eps %g)" % eps)
    # (b) physician in ICER order yet skipped by auto-pass (r_02 = 0.2778 > r_23 = 0.1)
    ce2 = (200.0, 60.0, 0.6, 50.0, 0.9, 52.0)
    t3b, ladb, ecb = th.p3_thresholds(*ce2), th.p3_ladder(*ce2), th.p3_envelope_conditions(*ce2)
    g.check(t3b["rho2"] < t3b["rho3"] and t3b["r12"] < t3b["r23"],
            "P3 M2 counterexample physician: old ICER condition holds")
    g.check(abs(ecb["r02"] - 50.0 / (0.9 * 200.0)) < 1e-12 and ecb["r02"] > ecb["r23"],
            "P3 M2 counterexample physician: r02 = c_p/(s_p L) exceeds r23")
    g.check((not ecb["phys_on_envelope"]) and (2 not in ladb["active"]),
            "P3 M2 counterexample physician: not on the envelope")
    g.check(ladb["active"] == [0, 3], "P3 M2 counterexample physician: active = [0, 3]")
    cd_b2 = ce2[3] / ce2[4]                   # c_d = c_p/s_p = 55.5556
    for eps in EPS_LIST:
        up = ce2[:5] + (cd_b2 * (1.0 + eps),)
        dn = ce2[:5] + (cd_b2 * (1.0 - eps),)
        g.check(2 in th.p3_ladder(*up)["active"],
                "P3 physician enters just above c_d = c_p/s_p (eps %g)" % eps)
        g.check((not th.p3_envelope_conditions(*dn)["phys_on_envelope"])
                and 2 not in th.p3_ladder(*dn)["active"],
                "P3 physician skipped just below c_d = c_p/s_p (eps %g)" % eps)
    # deterministic random ladders: exact max-min condition = hull = interval route
    rng = np.random.RandomState(20261226)
    n_rand, mism_n, mism_p, old_only = 2000, 0, 0, 0
    for _ in range(n_rand):
        L_r = float(rng.uniform(40.0, 400.0))
        cn_r = float(rng.uniform(2.0, 40.0))
        sn_r = float(rng.uniform(0.1, 0.6))
        cp_r = float(rng.uniform(cn_r + 1.0, 90.0))
        sp_r = float(rng.uniform(sn_r + 0.05, 0.98))
        cd_r = float(rng.uniform(0.3 * cp_r, 2.5 * cp_r))
        ar = (L_r, cn_r, sn_r, cp_r, sp_r, cd_r)
        la = th.p3_ladder(*ar)
        ea = th.p3_envelope_conditions(*ar)
        ia = _p3_interval_envelope(ar)
        if ea["nurse_on_envelope"] != (1 in la["active"]) or (1 in ia) != (1 in la["active"]):
            mism_n += 1
        if ea["phys_on_envelope"] != (2 in la["active"]) or (2 in ia) != (2 in la["active"]):
            mism_p += 1
        if la["icer_order_nurse"] and not ea["nurse_on_envelope"]:
            old_only += 1
    g.check(mism_n == 0,
            "P3 random %d ladders: nurse exact condition = hull = interval (mism %d)"
            % (n_rand, mism_n))
    g.check(mism_p == 0,
            "P3 random %d ladders: physician exact condition = hull = interval (mism %d)"
            % (n_rand, mism_p))
    g.check(old_only > 0,
            "P3 random %d ladders: ICER order alone misses the nurse on %d ladders"
            % (n_rand, old_only))
    return g


def g3_statics() -> Group:
    g = Group("g3_statics")
    f01 = lambda x: th.p3_thresholds(x[0], x[1], x[2], x[3], x[4], x[5])["r01"]
    f12 = lambda x: th.p3_thresholds(x[0], x[1], x[2], x[3], x[4], x[5])["r12"]
    f23 = lambda x: th.p3_thresholds(x[0], x[1], x[2], x[3], x[4], x[5])["r23"]
    x0 = [200.0, 16.0, 0.6, 40.0, 0.9, 56.0]
    check_param_signs(g, lambda x: th.p3_thresholds(x[0], x[1], x[2], 40.0, 0.9, 56.0)["r01"],
                      [200.0, 16.0, 0.6], ["L", "cn", "sn"], {"L": -1, "cn": 1, "sn": -1},
                      tag="P3 r01")
    check_param_signs(g, lambda x: th.p3_thresholds(x[0], x[1], x[2], x[3], x[4], 56.0)["r12"],
                      [200.0, 16.0, 0.6, 40.0, 0.9], ["L", "cn", "sn", "cp", "sp"],
                      {"L": -1, "cn": -1, "sn": 1, "cp": 1, "sp": -1}, tag="P3 r12")
    check_param_signs(g, lambda x: th.p3_thresholds(x[0], 16.0, 0.6, x[1], x[2], x[3])["r23"],
                      [200.0, 40.0, 0.9, 56.0], ["L", "cp", "sp", "cd"],
                      {"L": -1, "cp": -1, "sp": 1, "cd": 1}, tag="P3 r23")
    # vocabulary: rho_i = r_i * L, same signs
    check_param_signs(g, lambda x: th.p3_thresholds(200.0, x[0], x[1], 40.0, 0.9, 56.0)["rho1"],
                      [16.0, 0.6], ["cn", "sn"], {"cn": 1, "sn": -1}, tag="P3 rho1")
    check_param_signs(g, lambda x: th.p3_thresholds(200.0, x[0], x[1], x[2], x[3], 56.0)["rho2"],
                      [16.0, 0.6, 40.0, 0.9], ["cn", "sn", "cp", "sp"],
                      {"cn": -1, "sn": 1, "cp": 1, "sp": -1}, tag="P3 rho2")
    check_param_signs(g, lambda x: th.p3_thresholds(200.0, 16.0, 0.6, x[0], x[1], x[2])["rho3"],
                      [40.0, 0.9, 56.0], ["cp", "sp", "cd"],
                      {"cp": -1, "sp": 1, "cd": 1}, tag="P3 rho3")
    # population cost is increasing in every cost and L, decreasing in every sensitivity
    fpop = lambda x: th.p3_ladder(x[0], x[1], x[2], x[3], x[4], x[5])["pop_cost"]
    check_param_signs(g, fpop, x0, ["L", "cn", "sn", "cp", "sp", "cd"],
                      {"L": 1, "cn": 1, "sn": -1, "cp": 1, "sp": -1, "cd": 1},
                      tag="P3 pop_cost")
    return g


# ===========================================================================
# P4 — physician review budget: KKT water-filling
# ===========================================================================
P4_SETS = [
    (100.0, (1500.0, 600.0, 250.0, 80.0, 30.0), (0.001, 0.005, 0.025, 0.04, 0.055),
     (1.0, 1.0, 1.2, 1.5, 3.0), 0.01, 120.0),        # baseline: 3 active
    (100.0, (1500.0, 600.0, 250.0, 80.0, 30.0), (0.001, 0.005, 0.025, 0.04, 0.055),
     (1.0, 1.0, 1.2, 1.5, 3.0), 0.01, 20.0),         # single active
    (100.0, (1500.0, 600.0, 250.0, 80.0, 30.0), (0.001, 0.005, 0.025, 0.04, 0.055),
     (1.0, 1.0, 1.2, 1.5, 3.0), 0.01, 48.0),         # 3 active after class 4 entry
    (100.0, (1500.0, 600.0, 250.0, 80.0, 30.0), (0.001, 0.005, 0.025, 0.04, 0.055),
     (1.0, 1.0, 1.2, 1.5, 3.0), 0.01, 190.0),        # 4 active
    (100.0, (1500.0, 600.0, 250.0, 80.0, 30.0), (0.001, 0.005, 0.025, 0.04, 0.055),
     (1.0, 1.0, 1.2, 1.5, 3.0), 0.01, 470.0),        # all 5 active
    (100.0, (1500.0, 600.0, 250.0, 80.0, 30.0), (0.001, 0.005, 0.025, 0.04, 0.055),
     (1.0, 1.0, 1.0, 1.0, 1.0), 0.01, 120.0),        # equity-blind weights
    (100.0, (1500.0, 600.0, 250.0, 80.0, 30.0), (0.001, 0.005, 0.025, 0.04, 0.055),
     (1.0, 1.0, 1.2, 1.5, 3.0), 0.02, 120.0),        # other gamma
    (100.0, (1500.0, 600.0, 250.0, 80.0, 30.0), (0.001, 0.005, 0.025, 0.04, 0.055),
     (1.0, 1.0, 1.2, 1.5, 3.0), 0.005, 120.0),
    (200.0, (1500.0, 600.0, 250.0, 80.0, 30.0), (0.001, 0.005, 0.025, 0.04, 0.055),
     (1.0, 1.0, 1.2, 1.5, 3.0), 0.01, 120.0),
    (100.0, (500.0, 500.0, 500.0, 500.0, 500.0), (0.001, 0.005, 0.025, 0.04, 0.055),
     (1.0, 1.0, 1.2, 1.5, 3.0), 0.01, 120.0),
    (120.0, (900.0, 500.0, 300.0, 100.0, 40.0), (0.002, 0.006, 0.03, 0.05, 0.08),
     (1.0, 1.1, 1.3, 1.8, 2.5), 0.012, 150.0),
    (80.0, (1200.0, 400.0, 200.0, 100.0, 20.0), (0.003, 0.010, 0.02, 0.045, 0.09),
     (1.0, 1.0, 1.5, 1.5, 2.0), 0.008, 90.0),
]


def _p4_eval(args, e_vec=None):
    L, n, p, v, gamma, B = args
    H = th.p4_harm(L, n, p, v)
    xs = th.p4_x(H, gamma)
    if e_vec is None:
        mu = th.p4_mu(xs, gamma, B)
        e_vec = [th.p4_effort(x, mu, gamma) for x in xs]
        return H, xs, mu, e_vec
    return H, xs, None, list(e_vec)


def g4_review_routes() -> Group:
    g = Group("g4_review_routes")
    for args in P4_SETS:
        L, n, p, v, gamma, B = args
        tag = "P4 B=%g gam=%g L=%g" % (B, gamma, L)
        H = th.p4_harm(L, n, p, v)
        xs = th.p4_x(H, gamma)
        mu = th.p4_mu(xs, gamma, B)
        muc = th.p4_mu_closed(xs, gamma, B)
        e = [th.p4_effort(x, mu, gamma) for x in xs]
        act = th.p4_active(xs, mu)
        g.check(abs(mu - muc) < 1e-12, "P4 mu = mu_closed %s" % tag)
        g.check(abs(sum(e) - B) < 1e-8, "P4 budget exhausted sum e = B %s (sum=%.10f)" % (tag, sum(e)))
        g.check(all(x >= -1e-15 for x in e), "P4 e_i >= 0 %s" % tag)
        # independent dual route: bisect the water level so that sum_i e_i(mu) = B
        def total(m):
            return sum(max(0.0, math.log(x / m) / gamma) if x > m else 0.0 for x in xs)
        lo, hi = 1e-12, max(xs) * (1.0 + 1e-9)
        if total(lo) > B:
            m_bis = bisect(lambda m: total(m) - B, lo, hi)
            g.check(abs(m_bis - mu) < 1e-9, "P4 dual bisection mu %.10g vs %.10g %s"
                    % (m_bis, mu, tag), m_bis - mu)
        # KKT: active FOC equality gamma H_i e^{-gamma e_i} = mu; inactive inequality
        for i in range(len(xs)):
            if i in act:
                g.check(e[i] > 0.0, "P4 active class %d has e_i > 0 %s" % (i, tag))
                lhs = gamma * H[i] * math.exp(-gamma * e[i])
                g.check(abs(lhs - mu) < 1e-9, "P4 active FOC gamma H_i e^{-gamma e_i} = mu %s"
                        % tag, lhs - mu)
                g.check(xs[i] > mu, "P4 active x_i > mu %s" % tag)
            else:
                g.check(abs(e[i]) < 1e-15, "P4 inactive class %d has e_i = 0 %s" % (i, tag))
                g.check(xs[i] <= mu + 1e-12, "P4 inactive dual feasibility x_i <= mu %s" % tag)
                g.check(gamma * H[i] * math.exp(-gamma * e[i]) <= mu + 1e-9,
                        "P4 inactive marginal benefit <= mu %s" % tag)
        # residual / prevented identities
        res_i = [H[i] * math.exp(-gamma * e[i]) for i in range(len(H))]
        r_wf = th.p4_residual(xs, H, mu, gamma)
        g.check(abs(r_wf - sum(res_i)) < 1e-9, "P4 residual = sum H_i e^{-gamma e_i} %s" % tag)
        for i in act:
            g.check(abs(res_i[i] - mu / gamma) < 1e-9, "P4 active residual = mu/gamma %s" % tag)
        g.check(abs(th.p4_prevented(xs, H, mu, gamma) - (sum(H) - r_wf)) < 1e-9,
                "P4 prevented = H_total - residual %s" % tag)
        g.check(th.p4_prevented(xs, H, mu, gamma) >= -1e-12, "P4 prevented non-negative %s" % tag)
        # direct numeric check: perturbing effort away from e cannot lower residual
        rng = np.random.default_rng(12345)
        for _ in range(5):
            d = rng.normal(0.0, 0.5, size=len(xs))
            d = d - d.mean()
            e2 = [max(0.0, e[i] + d[i]) for i in range(len(xs))]
            # rescale to keep the budget exactly
            s2 = sum(e2)
            if s2 > 0:
                e2 = [x * B / s2 for x in e2]
            r2 = sum(H[i] * math.exp(-gamma * e2[i]) for i in range(len(H)))
            g.check(r2 >= r_wf - 1e-9, "P4 water-filling beats a feasible perturbation %s" % tag)
        # benchmarks
        r_eq = th.p4_benchmark_equal(H, gamma, B)
        r_prop = th.p4_benchmark_proportional(H, n, gamma, B)
        r_prio = th.p4_benchmark_priority(H, n, gamma, B)
        g.check(abs(r_eq - sum(h * math.exp(-gamma * B / len(H)) for h in H)) < 1e-10,
                "P4 equal benchmark closed form %s" % tag)
        top = max(range(len(n)), key=lambda i: (n[i], -i))
        r_prio_direct = sum((H[i] * math.exp(-gamma * B) if i == top else H[i])
                            for i in range(len(H)))
        g.check(abs(r_prio - r_prio_direct) < 1e-10, "P4 priority benchmark (all to max volume) %s" % tag)
        tot_n = sum(n)
        g.check(abs(r_prop - sum(H[i] * math.exp(-gamma * B * n[i] / tot_n)
                                 for i in range(len(H)))) < 1e-10,
                "P4 proportional benchmark %s" % tag)
        g.check(r_wf <= r_eq + 1e-9 and r_wf <= r_prio + 1e-9 and r_wf <= r_prop + 1e-9,
                "P4 water-filling dominates every benchmark %s" % tag)
        # water-filling beats the equal-split benchmark on the reported measure
        g.check(r_wf <= r_eq + 1e-9, "P4 residual no larger than the equal split %s" % tag)
        # leader index and the role-named ratio
        lead = th.p4_leader(xs)
        g.check(lead == max(range(len(xs)), key=lambda i: xs[i]),
                "P4 leader = argmax x_i %s" % tag)
        g.check(abs(th.p4_ratio_leader_last(xs) - xs[lead] / xs[-1]) < 1e-12,
                "P4 ratio_leader_last = x_leader / x_last %s" % tag)
        if lead != 0:
            g.check(abs(th.p4_ratio_leader_last(xs) - xs[0] / xs[-1]) > 1e-9,
                    "P4 ratio_leader_last is not a fixed-position ratio %s" % tag)
        # scaling: doubling L doubles residual and leaves effort unchanged
        H2 = [2.0 * x for x in H]
        x2 = th.p4_x(H2, gamma)
        mu2 = th.p4_mu(x2, gamma, B)
        e2 = [th.p4_effort(x, mu2, gamma) for x in x2]
        g.check(all(abs(e2[i] - e[i]) < 1e-9 for i in range(len(e))),
                "P4 effort invariant to a common harm scaling %s" % tag)
        g.check(abs(th.p4_residual(x2, H2, mu2, gamma) - 2.0 * r_wf) < 1e-9,
                "P4 residual homogeneous of degree one in harm %s" % tag)
    # active-set boundaries for the baseline: class 5, 4, 2, 1 enter at B = 41.55, 47.71, 188.71, 465.97
    base = P4_SETS[0]
    L, n, p, v, gamma, B = base
    H = th.p4_harm(L, n, p, v)
    xs = th.p4_x(H, gamma)
    for k, B_exp in ((4, 41.5515443961), (3, 47.7058761295), (1, 188.7069649032),
                     (0, 465.9658371272)):
        Bb = bisect(lambda b: th.p4_mu(xs, gamma, b) - xs[k], 1.0, 1000.0)
        g.check(abs(Bb - B_exp) < 1e-6, "P4 class %d entry B %.8f vs %.8f" % (k + 1, Bb, B_exp))
        g.check(abs(th.p4_mu(xs, gamma, Bb) - xs[k]) < 1e-9,
                "P4 active boundary x_k = mu at B = %.4f" % Bb)
        for eps in EPS_LIST:
            lo = th.p4_mu(xs, gamma, Bb * (1.0 - eps))
            hi = th.p4_mu(xs, gamma, Bb * (1.0 + eps))
            g.check(xs[k] <= lo + 1e-12, "P4 class %d inactive just below its entry B (eps %g)"
                    % (k + 1, eps))
            g.check(xs[k] > hi, "P4 class %d active just above its entry B (eps %g)"
                    % (k + 1, eps))
    # single-active corner and all-active corner
    mu20 = th.p4_mu(xs, gamma, 20.0)
    e20 = [th.p4_effort(x, mu20, gamma) for x in xs]
    g.check(sum(1 for x in e20 if x > 0.0) == 1, "P4 single-active corner at B = 20")
    mu470 = th.p4_mu(xs, gamma, 470.0)
    e470 = [th.p4_effort(x, mu470, gamma) for x in xs]
    g.check(sum(1 for x in e470 if x > 0.0) == 5, "P4 all-active corner at B = 470")
    # envelope theorem: d residual / d B = -mu (central difference on both sides of B)
    for (Bs) in (60.0, 120.0, 300.0):
        h = 1e-4
        def R_of_B(b):
            m = th.p4_mu(xs, gamma, b)
            return th.p4_residual(xs, H, m, gamma)
        dR = (R_of_B(Bs + h) - R_of_B(Bs - h)) / (2.0 * h)
        mu_b = th.p4_mu(xs, gamma, Bs)
        g.check(abs(dR + mu_b) < 1e-4, "P4 dR/dB = -mu at B=%g (%.6f vs %.6f)" % (Bs, dR, -mu_b))
    return g


def g4_statics() -> Group:
    g = Group("g4_statics")
    P = th.P
    # water-filling index x_i = gamma H_i increases in gamma, L, n_i, p_i, v_i
    H = th.p4_harm(P.L4, P.n4, P.p4, P.v4)
    g.check(all(abs(H[i] - P.n4[i] * P.p4[i] * P.L4 * P.v4[i]) < 1e-12 for i in range(5)),
            "P4 H_i = n_i p_i L v_i")
    xs = th.p4_x(H, P.gamma4)
    dgamma = central_diff(lambda x: th.p4_x(H, x[0])[0], [P.gamma4], 0)
    g.check(dgamma > 0.0, "P4 x_i increases in gamma")
    # residual is homogeneous of degree one in L and decreasing in B (sign check)
    def R_of_LB(x):
        Lv, Bv = x[0], x[1]
        Hv = th.p4_harm(Lv, P.n4, P.p4, P.v4)
        xv = th.p4_x(Hv, P.gamma4)
        mv = th.p4_mu(xv, P.gamma4, Bv)
        return th.p4_residual(xv, Hv, mv, P.gamma4)
    check_param_signs(g, R_of_LB, [P.L4, P.B4], ["L", "B"], {"L": 1, "B": -1}, tag="P4 residual")
    # dR/dL = R/L exactly (homogeneity)
    R0 = R_of_LB([P.L4, P.B4])
    g.check(abs(central_diff(R_of_LB, [P.L4, P.B4], 0) - R0 / P.L4) < 1e-5,
            "P4 dR/dL = R/L (homogeneity)")
    # mu increases in gamma at the baseline active set (sign 1/gamma - B/|A| > 0)
    mu0 = th.p4_mu(xs, P.gamma4, P.B4)
    n_act = len(th.p4_active(xs, mu0))
    dmu = central_diff(lambda x: th.p4_mu(th.p4_x(H, x[0]), x[0], P.B4), [P.gamma4], 0)
    g.check(sign(dmu) == sign(1.0 / P.gamma4 - P.B4 / n_act),
            "P4 d mu/d gamma sign = sign(1/gamma - B/|A|)")
    g.check(abs(dmu - mu0 * (1.0 / P.gamma4 - P.B4 / n_act)) < 1e-3,
            "P4 d mu/d gamma = mu (1/gamma - B/|A|)")
    # prevented harm increases in B and equals mu at the margin
    h = 1e-4
    def Pv_of_B(b):
        m = th.p4_mu(xs, P.gamma4, b)
        return th.p4_prevented(xs, H, m, P.gamma4)
    dprev = (Pv_of_B(P.B4 + h) - Pv_of_B(P.B4 - h)) / (2.0 * h)
    g.check(abs(dprev - mu0) < 1e-4, "P4 d prevented/dB = mu")
    # residual share decreases in B
    g.check(Pv_of_B(P.B4 + 10.0) - Pv_of_B(P.B4 - 10.0) > 0.0, "P4 prevented increases in B")
    return g


# ===========================================================================
# P5 — noisy re-review, delay cost and overconfident risk concealment
# ===========================================================================
# (p, L, W, k, delta, kappa, h, rho)
P5_SETS = [
    (0.05, 100.0, 25.0, 1.0, 0.12, 1.0, 1.0, 1.0),   # baseline
    (0.05, 100.0, 25.0, 1.0, 0.05, 1.0, 1.0, 1.0),
    (0.05, 100.0, 25.0, 1.0, 0.16, 1.0, 1.0, 1.0),
    (0.05, 100.0, 25.0, 1.0, 0.20, 1.0, 1.0, 1.0),   # above delta_max
    (0.02, 100.0, 25.0, 1.0, 0.12, 1.0, 1.0, 1.0),
    (0.10, 100.0, 25.0, 1.0, 0.12, 1.0, 1.0, 1.0),
    (0.05, 50.0, 25.0, 1.0, 0.12, 1.0, 1.0, 1.0),
    (0.05, 200.0, 25.0, 1.0, 0.12, 1.0, 1.0, 1.0),
    (0.05, 100.0, 15.0, 1.0, 0.12, 1.0, 1.0, 1.0),
    (0.05, 100.0, 40.0, 1.0, 0.12, 1.0, 1.0, 1.0),
    (0.05, 100.0, 25.0, 0.5, 0.12, 1.0, 1.0, 1.0),
    (0.05, 100.0, 25.0, 2.0, 0.12, 1.0, 1.0, 1.0),
    (0.05, 100.0, 25.0, 1.0, 0.12, 1.0, 0.5, 1.0),
    (0.05, 100.0, 25.0, 1.0, 0.12, 1.0, 1.2, 1.0),
    (0.05, 100.0, 25.0, 1.0, 0.12, 1.0, 1.3, 1.0),   # h > h_col: collapse
    (0.05, 100.0, 25.0, 1.0, 0.12, 0.5, 1.0, 1.0),   # kappa = 0.5: collapse
    (0.05, 100.0, 25.0, 1.0, 0.12, 2.0, 1.0, 1.0),   # kappa = 2: survives
    (0.05, 100.0, 25.0, 1.0, 0.12, 1.0, 1.0, 0.5),   # believed boundary rho = 0.5
    (0.05, 100.0, 25.0, 1.0, 0.12, 1.0, 1.0, 0.8),   # rho = 0.8
    (0.10, 100.0, 10.0, 1.0, 0.12, 1.0, 1.0, 1.0),   # delta_0 > 1 corner
    (0.05, 100.0, 25.0, 1.0, 0.12, 1.0, 10.0, 1.0),  # y < e: q* falls in kappa
]


def g5_review_routes() -> Group:
    g = Group("g5_review_routes")
    for (p, L, W, k, delta, kappa, h, rho) in P5_SETS:
        tag = "P5 %s" % ((p, L, W, k, delta, kappa, h, rho),)
        pl = p * L
        dmax = th.p5_delta_max(p, L, W, k)
        # ROC linear and capped at one
        for (alpha, d) in ((0.0, 0.2), (0.1, 0.2), (0.2, 0.2), (0.5, 0.2), (0.3, 1.0)):
            g.check(abs(th.p5_tpr(alpha, d) - min(1.0, alpha / d)) < 1e-15,
                    "P5 TPR = min{1, alpha/delta} at alpha=%g delta=%g %s" % (alpha, d, tag))
        g.check(abs(th.p5_tpr(0.2, 0.2) - 1.0) < 1e-15, "P5 TPR(alpha = delta) = 1 (cap) %s" % tag)
        g.check(th.p5_tpr(0.5, 0.2) == 1.0, "P5 TPR capped at one above alpha = delta %s" % tag)
        if k < pl:
            g.check(abs(th.p5_benefit(p, L, W, k, dmax)) < 1e-12,
                    "P5 benefit = 0 at delta = delta_max(k) %s" % tag, th.p5_benefit(p, L, W, k, dmax))
            for eps in EPS_LIST:
                g.check(th.p5_effective(p, L, W, k, dmax * (1.0 - eps)) is True,
                        "P5 effective just below delta_max (eps %g) %s" % (eps, tag))
                g.check(th.p5_effective(p, L, W, k, dmax * (1.0 + eps)) is False,
                        "P5 ineffective just above delta_max (eps %g) %s" % (eps, tag))
            # bang-bang: J(alpha) linear on [0, delta] and rising on [delta, 1]
            J = lambda a: th.p5_cost(p, L, W, k, delta, a)
            g.check(abs(J(delta) - ((1.0 - p) * W * delta + k)) < 1e-12,
                    "P5 J(delta) = (1-p)W delta + k %s" % tag)
            g.check(abs(J(0.0) - (pl + k)) < 1e-12, "P5 J(0) = pL + k %s" % tag)
            if delta < dmax:
                g.check(J(delta) < pl, "P5 escalation beats no review when delta < delta_max %s" % tag)
                grid = [i / 200.0 for i in range(201)]
                best = min(grid, key=lambda a: (J(a), a))
                g.check(abs(best - delta) < 1e-12, "P5 grid argmin of J is alpha = delta %s" % tag)
            else:
                g.check(J(delta) >= pl - 1e-12, "P5 escalation worse than no review above delta_max %s" % tag)
                g.check(all(J(a) >= pl - 1e-12 for a in (0.0, 0.05, 0.1, 0.2, 0.5, 1.0)),
                        "P5 every alpha in J is at least the no-review cost pL %s" % tag)
        else:
            g.check(th.p5_effective(p, L, W, k, 0.01) is False,
                    "P5 no effective review when k >= pL %s" % tag)
        # endogenous effort: q* maximises G, G concave
        qs = th.p5_q_star(p, W, kappa, h)
        if kappa * (1.0 - p) * W > h:
            g.check(qs > 0.0, "P5 q* > 0 when kappa(1-p)W > h %s" % tag)
            hh = 1e-5
            d1 = (th.p5_G(p, L, W, kappa, h, qs + hh) - th.p5_G(p, L, W, kappa, h, qs - hh)) / (2 * hh)
            g.check(abs(d1) < 1e-5, "P5 G'(q*) = 0 %s" % tag, d1)
            d2 = (th.p5_G(p, L, W, kappa, h, qs + hh) - 2.0 * th.p5_G(p, L, W, kappa, h, qs)
                  + th.p5_G(p, L, W, kappa, h, qs - hh)) / (hh * hh)
            g.check(d2 < 0.0, "P5 G strictly concave at q* %s" % tag)
            res = optimize.minimize_scalar(lambda q: -th.p5_G(p, L, W, kappa, h, q),
                                           bounds=(0.0, 60.0), method="bounded",
                                           options={"xatol": 1e-11})
            g.check(abs(res.x - qs) < 1e-5, "P5 numeric argmax of G %.9g vs q* %.9g %s"
                    % (res.x, qs, tag), res.x - qs)
            g.check(abs(th.p5_G_at_qstar(p, L, W, kappa, h) - th.p5_G(p, L, W, kappa, h, qs)) < 1e-10,
                    "P5 G(q*) closed form %s" % tag)
        else:
            g.identity(qs == 0.0, "P5 q* = 0 when kappa(1-p)W <= h %s" % tag)
        # collapse boundary h = h_col: G(q*) = 0, both sides, continuity and divergence
        delta0 = pl / ((1.0 - p) * W)
        hcol = th.p5_h_col(p, L, W, kappa)
        if delta0 < 1.0:
            y2 = th.p5_h_col_y(p, L, W)
            g.check(y2 > 1.0, "P5 y2 > 1 %s" % tag)
            g.check(abs((1.0 + math.log(y2)) / y2 - delta0) < 1e-12,
                    "P5 (1 + ln y2)/y2 = delta_0 %s" % tag)
            g.identity(abs(hcol - kappa * (1.0 - p) * W / y2) < 1e-12, "P5 h_col = kappa(1-p)W/y2 %s" % tag)
            g.check(abs(th.p5_G_at_qstar(p, L, W, kappa, hcol)) < 1e-9,
                    "P5 G(q*) = 0 at h = h_col %s" % tag, th.p5_G_at_qstar(p, L, W, kappa, hcol))
            for eps in EPS_LIST:
                g.check(th.p5_G_at_qstar(p, L, W, kappa, hcol * (1.0 - eps)) > 0.0,
                        "P5 effective just below h_col (eps %g) %s" % (eps, tag))
                g.check(th.p5_G_at_qstar(p, L, W, kappa, hcol * (1.0 + eps)) < 0.0,
                        "P5 collapsed just above h_col (eps %g) %s" % (eps, tag))
            # continuity: q*(h) at h_col is finite and continuous from below
            q_col = th.p5_q_star(p, W, kappa, hcol)
            g.check(q_col < 30.0, "P5 q*(h_col) finite %s" % tag)
            q_near = th.p5_q_star(p, W, kappa, hcol * (1.0 - 1e-9))
            g.check(abs(q_near - q_col) < 1e-4, "P5 q* continuous at h_col %s" % tag,
                    q_near - q_col)
            # divergence as h -> 0: q* ~ (1/kappa) ln(1/h)
            q_small = th.p5_q_star(p, W, kappa, 1e-6)
            q_med = th.p5_q_star(p, W, kappa, 1e-3)
            g.check(abs((q_small - q_med) - math.log(1000.0) / kappa) < 1e-6,
                    "P5 q* diverges logarithmically as h -> 0 %s" % tag)
            g.check(q_small > q_col + 5.0, "P5 q*(small h) far above q*(h_col) %s" % tag)
        else:
            g.check(abs(hcol - kappa * (1.0 - p) * W) < 1e-12,
                    "P5 corner delta_0 >= 1: h_col = kappa(1-p)W %s" % tag)
            g.check(th.p5_G_at_qstar(p, L, W, kappa, hcol * 0.99) > 0.0,
                    "P5 corner delta_0 >= 1: effective below kappa(1-p)W %s" % tag)
        # overconfidence boundary rho < 1: believed boundary below the true one
        dmax_b = th.p5_delta_max_believed(p, L, W, k, rho)
        if rho < 1.0:
            g.check(dmax_b < dmax, "P5 believed delta_max^b < delta_max for rho < 1 %s" % tag)
            if k < pl and dmax_b > 0.0:
                for eps in EPS_LIST:
                    g.check(dmax_b * (1.0 - eps) < dmax_b and dmax_b * (1.0 + eps) < dmax,
                            "P5 believed boundary brackets the under-review band (eps %g) %s"
                            % (eps, tag))
                delta_mid = 0.5 * (max(dmax_b, 0.0) + dmax)
                if delta_mid < dmax:
                    g.check(th.p5_benefit(p, L, W, k, delta_mid) > 0.0,
                            "P5 under-review band: true benefit positive %s" % tag)
                    bel = ((rho * p) * L - (1.0 - rho * p) * W * delta_mid - k)
                    g.check(bel < 0.0, "P5 under-review band: believed benefit negative %s" % tag)
        # corner: at delta = delta_max, benefit zero and cost equals no review
        if k < pl:
            g.check(abs(th.p5_cost(p, L, W, k, dmax, dmax) - pl) < 1e-12,
                    "P5 cost at delta_max equals pL %s" % tag)
    # overconfident escalation witness: delta_c = 0.10 < delta_max = 0.1684 <= delta_t = 0.25
    p, L, W, k = 0.05, 100.0, 25.0, 1.0
    dc, dt = 0.10, 0.25
    g.check(th.p5_tpr(dc, dt) < 1.0, "P5 overconfident escalation does not hit the TPR cap")
    g.check(abs(th.p5_tpr(dc, dt) - dc / dt) < 1e-15, "P5 overconfident TPR = delta_c/delta_t")
    b_over = th.p5_overconfident_benefit(p, L, W, k, dc, dt)
    g.check(b_over < 0.0, "P5 overconfident escalation loses (benefit %.4f < 0)" % b_over)
    g.check(dc < th.p5_delta_max(p, L, W, k) <= dt,
            "P5 overconfidence witness satisfies delta_c < delta_max <= delta_t")
    g.check(abs(th.p5_overconfident_cost(p, L, W, k, dc, dt)
                - (p * (1.0 - dc / dt) * L + (1.0 - p) * dc * W + k)) < 1e-12,
            "P5 overconfident cost formula")
    # delta_max_believed identity at rho -> 1
    g.check(abs(th.p5_delta_max_believed(p, L, W, k, 1.0) - th.p5_delta_max(p, L, W, k)) < 1e-15,
            "P5 delta_max^b(rho=1) = delta_max")
    return g


def g5_statics() -> Group:
    g = Group("g5_statics")
    # delta_max wrt [p, L, W, k]
    check_param_signs(g, lambda x: th.p5_delta_max(x[0], x[1], x[2], x[3]),
                      [0.05, 100.0, 25.0, 1.0], ["p", "L", "W", "k"],
                      {"p": 1, "L": 1, "W": -1, "k": -1}, tag="P5 delta_max")
    # delta_max_believed increases in rho
    d = central_diff(lambda x: th.p5_delta_max_believed(0.05, 100.0, 25.0, 1.0, x[0]),
                     [0.5], 0)
    g.check(d > 0.0, "P5 d delta_max^b / d rho > 0")
    # benefit statics: [p, L, W, k, delta]
    check_param_signs(g, lambda x: th.p5_benefit(x[0], x[1], x[2], x[3], x[4]),
                      [0.05, 100.0, 25.0, 1.0, 0.12], ["p", "L", "W", "k", "delta"],
                      {"p": 1, "L": 1, "W": -1, "k": -1, "delta": -1}, tag="P5 benefit")
    # q* wrt [p, W, h]: negative in p, positive in W, negative in h
    check_param_signs(g, lambda x: th.p5_q_star(x[0], x[1], 1.0, x[2]),
                      [0.05, 25.0, 1.0], ["p", "W", "h"], {"p": -1, "W": 1, "h": -1},
                      tag="P5 q*")
    # q* in kappa: sign(1 - ln y); both sides of y = e
    for h in (0.5, 1.0, 10.0, 20.0):
        y = 1.0 * (1.0 - 0.05) * 25.0 / h
        dk = central_diff(lambda x: th.p5_q_star(0.05, 25.0, x[0], h), [1.0], 0)
        g.check(sign(dk) == sign(1.0 - math.log(y)),
                "P5 d q*/d kappa sign = sign(1 - ln y) at h=%g" % h)
    # h_col statics: [p, L, W, kappa]
    check_param_signs(g, lambda x: th.p5_h_col(x[0], x[1], x[2], x[3]),
                      [0.05, 100.0, 25.0, 1.0], ["p", "L", "W", "kappa"],
                      {"p": 1, "L": 1, "W": -1, "kappa": 1}, tag="P5 h_col")
    # envelope: dG*(h)/dh = -q*
    dG = central_diff(lambda x: th.p5_G_at_qstar(0.05, 100.0, 25.0, 1.0, x[0]), [1.0], 0)
    g.check(abs(dG + th.p5_q_star(0.05, 25.0, 1.0, 1.0)) < 1e-5,
            "P5 d G*(h)/dh = -q* (envelope)")
    # G wrt q and h
    dq = central_diff(lambda x: th.p5_G(0.05, 100.0, 25.0, 1.0, 1.0, x[0]), [0.5], 0)
    g.check(sign(dq) > 0.0, "P5 G increases in q below q*")
    dh = central_diff(lambda x: th.p5_G(0.05, 100.0, 25.0, 1.0, x[0], 1.0), [1.0], 0)
    g.check(dh < 0.0, "P5 G decreases in h")
    return g


def g_high_precision() -> Group:
    import mpmath as mp
    g = Group("g_high_precision")
    mp.mp.dps = 60
    # P1 baseline
    L, p, beta, c = mp.mpf(100), mp.mpf("0.05"), mp.mpf("0.5"), mp.mpf(6)
    z = L * p * beta / (c * (1 - p))
    ts = -mp.log(z) / (1 - beta)
    g.check(abs(ts - mp.mpf(th.p1_t_star(100.0, 0.05, 0.5, 6.0))) < mp.mpf("1e-14"),
            "hp P1 t*")
    cstar = L * p * (1 - (1 - beta) * z ** (beta / (1 - beta)))
    g.check(abs(cstar - mp.mpf(th.p1_cost_star(100.0, 0.05, 0.5, 6.0))) < mp.mpf("1e-14"),
            "hp P1 cost_star")
    nb = L * p * (1 - beta) * z ** (beta / (1 - beta))
    g.check(abs(nb - mp.mpf(th.p1_nb_unconstrained(100.0, 0.05, 0.5, 6.0))) < mp.mpf("1e-14"),
            "hp P1 NB")
    nbb = L * p * (mp.mpf("0.12") / (1 - p)) ** beta - c * mp.mpf("0.12")
    g.check(abs(nbb - mp.mpf(th.p1_nb_binding(100.0, 0.05, 0.5, 6.0, 0.12))) < mp.mpf("1e-14"),
            "hp P1 NB binding")
    # P2 baseline
    kv = mp.e ** (-beta * mp.mpf("1.5"))
    zV = L * mp.mpf("0.06") * beta * kv / (c * (1 - mp.mpf("0.06")))
    tV = -mp.log(zV) / (1 - beta)
    g.check(abs(tV - mp.mpf(th.p2_t_group(100.0, 0.06, 0.5, 6.0, float(kv)))) < mp.mpf("1e-14"),
            "hp P2 t_V")
    zb = L * beta * ((1 - mp.mpf("0.2")) * mp.mpf("0.06") + mp.mpf("0.2") * mp.mpf("0.06") * kv) \
        / (c * (1 - (1 - mp.mpf("0.2")) * mp.mpf("0.06") - mp.mpf("0.2") * mp.mpf("0.06")))
    tb = -mp.log(zb) / (1 - beta)
    g.check(abs(tb - mp.mpf(th.p2_t_bar(100.0, 0.5, 6.0, 0.2, 0.06, 0.06, 1.5))) < mp.mpf("1e-14"),
            "hp P2 t_bar")
    # P3 thresholds
    r12 = (mp.mpf(40) - mp.mpf(16)) / ((mp.mpf("0.9") - mp.mpf("0.6")) * mp.mpf(200))
    g.check(abs(r12 - mp.mpf(th.p3_thresholds(200.0, 16.0, 0.6, 40.0, 0.9, 56.0)["r12"]))
            < mp.mpf("1e-15"), "hp P3 r12")
    # P4 all-active mu (B = 470) in 60 digits
    H = [mp.mpf(150), mp.mpf(300), mp.mpf(750), mp.mpf(480), mp.mpf(495)]
    xs = [mp.mpf("0.01") * h for h in H]
    mu = mp.e ** (sum(mp.log(x) for x in xs) / 5 - mp.mpf("0.01") * 470 / 5)
    g.check(abs(mu - mp.mpf(th.p4_mu_closed([1.5, 3.0, 7.5, 4.8, 4.95], 0.01, 470.0)))
            < mp.mpf("1e-13"), "hp P4 mu all-active")
    # P5 delta_max, q*, h_col equation
    dmax = (mp.mpf(5) - 1) / (mp.mpf("0.95") * 25)
    g.check(abs(dmax - mp.mpf(th.p5_delta_max(0.05, 100.0, 25.0, 1.0))) < mp.mpf("1e-15"),
            "hp P5 delta_max")
    qs = mp.log(mp.mpf("0.95") * 25 / 1)
    g.check(abs(qs - mp.mpf(th.p5_q_star(0.05, 25.0, 1.0, 1.0))) < mp.mpf("1e-15"),
            "hp P5 q*")
    y2 = mp.mpf(th.p5_h_col_y(0.05, 100.0, 25.0))
    delta0 = mp.mpf(5) / (mp.mpf("0.95") * 25)
    g.check(abs((1 + mp.log(y2)) / y2 - delta0) < mp.mpf("1e-15"),
            "hp P5 h_col root equation")
    g.check(abs(mp.mpf(1) / y2 - mp.mpf(th.p5_h_col(0.05, 100.0, 25.0, 1.0)) / (mp.mpf("0.95") * 25))
            < mp.mpf("1e-15"), "hp P5 h_col")
    return g


GROUPS: List[Callable[[], Group]] = [
    g1_alert_routes, g1_statics,
    g2_equity_routes, g2_statics,
    g3_ladder_routes, g3_statics,
    g4_review_routes, g4_statics,
    g5_review_routes, g5_statics,
    g_high_precision,
]


def main() -> int:
    # Deterministic fields only (L-145): wall-clock seconds are printed, never written.
    out = {"groups": {}, "n_checks": 0, "n_identities": 0, "n_independent": 0,
           "n_fail": 0, "worst_residual": 0.0, "verdict": "PASS"}
    for fn in GROUPS:
        t0 = time.time()
        grp = fn()
        d = grp.done()
        out["groups"][grp.name] = d
        out["n_checks"] += d["checks"]
        out["n_identities"] += d["identities"]
        out["n_independent"] += d["independent"]
        out["n_fail"] += d["n_fail"]
        out["worst_residual"] = max(out["worst_residual"], d["max_residual"])
        print("%-24s checks=%5d identities=%4d fails=%3d max_res=%.3e (%.2fs)" % (
            grp.name, d["checks"], d["identities"], d["n_fail"], d["max_residual"],
            time.time() - t0))
        for f in d["fails"][:12]:
            print("   FAIL:", f)
    out["verdict"] = "PASS" if out["n_fail"] == 0 else "FAIL"
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print("TOTAL checks=%d identities=%d independent=%d fails=%d worst_residual=%.3e verdict=%s" % (
        out["n_checks"], out["n_identities"], out["n_independent"], out["n_fail"],
        out["worst_residual"], out["verdict"]))
    return 0 if out["n_fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

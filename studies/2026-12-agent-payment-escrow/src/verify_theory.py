#!/usr/bin/env python3
"""Independent-route numerical verification of every closed form in Study 25.

Each group recomputes a claim from its definition (bounded numerical optimisation,
bisection roots, finite-difference derivatives, SLSQP constrained optimisation, mpmath
with 60 digits) instead of trusting the helper it checks.  Two release-blocking rules
from Study 20 (L-133, L-134) are enforced for every proposition:

  1. comparative statics — EVERY parameter that appears in a printed comparative-
     statics claim gets a central finite-difference sign check (`check_param_signs`);
     an omitted parameter is a FAIL.  When a sign is conditional the condition is
     stated and both sides of the boundary are sampled;
  2. boundaries — both sides of every boundary condition are sampled (`both_sides`):
     the escrow switch z = 1 (V = V*), the delay cap V = V_cap and the break-even
     value V = V_breakeven (P1); the single-entry threshold H_p = 2 theta, the
     participation threshold H_p = H_col and the interior domain edge s H_p = k_A
     (P2); the branch switches V_S, V_cap, V_ES,
     V_SB (P3); the audit cap H/k = 1 and the full-cap boundary H/k = 1/beta (P4a);
     the active-set boundary x_i = mu (P4b); and the zero-review boundary
     theta_req = alpha_F together with the separating condition in q around q*
     (P5).  Saturation corners are also exercised (P1 capped, P2 corner care at
     theta>k/2 and H_p>2k where a=min{1,H_p/(2k)}=1,
     P4a capped and fully capped classes, P4b single-active and all-active budgets),
     and no check is a placeholder `x > 0 or x < 0` test.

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
from scipy import optimize

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import theory as th            # noqa: E402

OUT = os.path.join(ROOT, "results", "theory_verification.json")


class Group:
    def __init__(self, name: str):
        self.name = name
        self.checks = 0
        self.fails: List[str] = []
        self.res: List[float] = []

    def check(self, cond: bool, msg: str, residual: float | None = None) -> None:
        self.checks += 1
        if residual is not None and math.isfinite(residual):
            self.res.append(abs(float(residual)))
        if not cond:
            self.fails.append(msg)

    def done(self) -> Dict:
        return {"name": self.name, "checks": self.checks, "fails": self.fails[:40],
                "n_fail": len(self.fails),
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
    """Rule 1: finite-difference sign for EVERY named parameter (no omission).

    The names list must have exactly the length of the vector x0: otherwise a closure
    that passes fixed arguments positionally would differentiate the wrong coordinate
    under the right label (lesson L-163).
    """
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
# P1 — immediate payment versus escrow delay
# ===========================================================================
P1_SETS = [
    (400.0, 0.05, 0.8, 2.0, 20.0, 4.0),
    (400.0, 0.05, 0.8, 2.0, 20.0, 1.5),   # capped
    (400.0, 0.05, 0.8, 2.0, 20.0, 2.5),   # capped very close to tau*
    (800.0, 0.05, 0.8, 2.0, 20.0, 4.0),
    (400.0, 0.02, 0.8, 2.0, 20.0, 4.0),
    (400.0, 0.10, 0.8, 2.0, 20.0, 4.0),
    (400.0, 0.05, 0.4, 2.0, 20.0, 4.0),
    (400.0, 0.05, 1.2, 2.0, 20.0, 4.0),
    (400.0, 0.05, 1.2, 1.0, 20.0, 4.0),
    (400.0, 0.05, 0.8, 4.0, 20.0, 4.0),
    (400.0, 0.05, 0.8, 2.0, 0.0, 4.0),
    (250.0, 0.08, 1.2, 1.5, 10.0, 2.0),
    (50.0, 0.05, 0.8, 2.0, 20.0, 4.0),    # z < 1: immediate
    (70.0, 0.05, 0.8, 2.0, 20.0, 4.0),    # z = 1: boundary
]


def g1_escrow_routes() -> Group:
    g = Group("g1_escrow_routes")
    for (V, q, lam, f, d, taumax) in P1_SETS:
        tag = "P1 %s" % ((V, q, lam, f, d, taumax),)
        z = th.p1_z(V, q, lam, f, d)
        ts = th.p1_tau_star(V, q, lam, f, d)
        to = th.p1_tau_opt(V, q, lam, f, d, taumax)
        if z > 1.0:
            g.check(abs(th.p1_foc(V, q, lam, f, d, ts)) < 1e-10,
                    "P1 FOC residual at tau* %s" % tag,
                    th.p1_foc(V, q, lam, f, d, ts))
            # second derivative positive (strict convexity)
            h = 1e-5
            second = (th.p1_cost(V, q, lam, f, d, ts + h)
                      - 2.0 * th.p1_cost(V, q, lam, f, d, ts)
                      + th.p1_cost(V, q, lam, f, d, ts - h)) / (h * h)
            g.check(second > 0.0, "P1 C(tau) strictly convex at tau* %s" % tag)
            # bounded numerical minimisation over the allowed interval
            res = optimize.minimize_scalar(
                lambda t: th.p1_cost(V, q, lam, f, d, t),
                bounds=(0.0, taumax), method="bounded", options={"xatol": 1e-11})
            g.check(abs(res.x - to) < 1e-5 or (to == taumax and res.x > taumax - 1e-4),
                    "P1 numeric argmin %.9g vs tau_o %.9g (%s)" % (res.x, to, tag),
                    res.x - to)
            g.check(res.fun >= th.p1_cost(V, q, lam, f, d, to) - 1e-9
                    and res.fun <= th.p1_cost(V, q, lam, f, d, to) + 1e-5,
                    "P1 numeric minimum cost %s" % tag,
                    res.fun - th.p1_cost(V, q, lam, f, d, to))
            if to < taumax:   # uncapped branch
                root = bisect(lambda t: th.p1_foc(V, q, lam, f, d, t), 0.0, taumax)
                g.check(abs(root - ts) < 1e-8,
                        "P1 bisection tau* %.10g vs %.10g (%s)" % (root, ts, tag),
                        root - ts)
                g.check(abs(th.p1_cost_star(V, q, lam, f, d)
                            - th.p1_cost(V, q, lam, f, d, ts)) < 1e-10,
                        "P1 cost_star closed form %s" % tag)
                g.check(abs(th.p1_saving_interior(V, q, lam, f, d)
                            - (th.p1_cost_immediate(V, q)
                               - th.p1_cost(V, q, lam, f, d, ts))) < 1e-10,
                        "P1 saving identity (f/lam)(z-1-ln z) %s" % tag)
            else:
                g.check(th.p1_foc(V, q, lam, f, d, taumax) <= 1e-12,
                        "P1 derivative at the cap non-positive %s" % tag)
                g.check(to <= ts + 1e-12, "P1 capped tau_o = tau_max <= tau* %s" % tag)
        else:
            g.check(ts == 0.0, "P1 tau*=0 when z<=1 %s" % tag)
            g.check(th.p1_foc(V, q, lam, f, d, 0.0) >= -1e-12,
                    "P1 C'(0)>=0 when z<=1 %s" % tag)
            g.check(abs(th.p1_saving(V, q, lam, f, d, taumax)) < 1e-12,
                    "P1 saving zero when tau*=0 %s" % tag)
        g.check(th.p1_saving(V, q, lam, f, d, taumax) >= -1e-12,
                "P1 saving non-negative %s" % tag)
        g.check(abs(th.p1_cost_opt(V, q, lam, f, d, taumax)
                    - th.p1_cost(V, q, lam, f, d, to)) < 1e-12,
                "P1 cost_opt is C(tau_o) %s" % tag)
    # escrow switch boundary z = 1 at V = V*
    for (q, lam, f, d) in ((0.05, 0.8, 2.0, 20.0), (0.02, 0.6, 1.0, 5.0)):
        Vs = th.p1_V_star(d, f, lam, q)
        g.check(th.p1_tau_star(Vs, q, lam, f, d) < 1e-10, "P1 tau*=0 at V*")
        g.check(th.p1_tau_star(Vs * 1.001 + 1e-9, q, lam, f, d) > 0.0,
                "P1 tau*>0 just above V*")
        g.check(th.p1_tau_star(Vs * 0.999 - 1e-9, q, lam, f, d) == 0.0,
                "P1 tau*=0 just below V*")
        g.check(abs(th.p1_z(Vs, q, lam, f, d) - 1.0) < 1e-12, "P1 z(V*)=1")
    # cap boundary at V = V_cap: tau* == taumax, capped above, uncapped below
    Vc = th.p1_V_cap(20.0, 2.0, 0.8, 0.05, 4.0)
    g.check(abs(th.p1_tau_star(Vc, 0.05, 0.8, 2.0, 20.0) - 4.0) < 1e-10,
            "P1 tau*(V_cap) = tau_max")
    g.check(th.p1_tau_star(Vc * 1.001, 0.05, 0.8, 2.0, 20.0) > 4.0,
            "P1 uncapped tau* exceeds tau_max above V_cap")
    g.check(th.p1_tau_star(Vc * 0.999, 0.05, 0.8, 2.0, 20.0) < 4.0,
            "P1 tau* below tau_max under V_cap")
    g.check(th.p1_capped(Vc * 1.001, 0.05, 0.8, 2.0, 20.0, 4.0),
            "P1 cap flag binds above V_cap")
    g.check(not th.p1_capped(Vc * 0.999, 0.05, 0.8, 2.0, 20.0, 4.0),
            "P1 cap flag slack below V_cap")
    # break-even value of a fixed delay: C(tau_max) = C(0) at V_E
    for (q, lam, f, d, tmax) in ((0.05, 0.8, 2.0, 20.0, 4.0), (0.05, 0.8, 2.0, 20.0, 1.5)):
        VE = th.p1_V_breakeven(d, f, lam, q, tmax)
        g.check(abs(th.p1_cost(VE, q, lam, f, d, tmax) - th.p1_cost_immediate(VE, q))
                < 1e-10, "P1 break-even C(tau_max)=C(0) at V_E")
        g.check(th.p1_cost((VE + 1.0), q, lam, f, d, tmax)
                < th.p1_cost_immediate(VE + 1.0, q), "P1 escrow cheaper above V_E")
        g.check(th.p1_cost((VE - 1.0), q, lam, f, d, tmax)
                > th.p1_cost_immediate(VE - 1.0, q), "P1 escrow dearer below V_E")
        g.check(VE >= th.p1_V_star(d, f, lam, q) - 1e-9, "P1 V_E >= V*")
    return g


def g1_statics() -> Group:
    g = Group("g1_statics")
    names = ["V", "q", "lam", "f", "d"]
    check_param_signs(g, lambda x: th.p1_tau_star(*x), [400.0, 0.05, 0.8, 2.0, 20.0],
                      names, {"V": 1, "q": 1, "lam": -1, "f": -1, "d": -1}, tag="tau*")
    # conditional sign in lam: positive when 1 < z < e (lam = 0.2 gives z = 1.9)
    check_param_signs(g, lambda x: th.p1_tau_star(*x), [400.0, 0.05, 0.2, 2.0, 20.0],
                      names, {"V": 1, "q": 1, "lam": 1, "f": -1, "d": -1},
                      tag="tau* small lam")
    for lam in (0.2, 0.8, 1.2):
        z = th.p1_z(400.0, 0.05, lam, 2.0, 20.0)
        d = central_diff(lambda x: th.p1_tau_star(*x), [400.0, 0.05, lam, 2.0, 20.0], 2)
        g.check(sign(d) == sign(1.0 - math.log(z)),
                "P1 d tau*/d lam sign = sign(1 - ln z) at lam=%g" % lam)
    check_param_signs(g, lambda x: th.p1_V_star(*x), [20.0, 2.0, 0.8, 0.05],
                      ["d", "f", "lam", "q"], {"d": 1, "f": 1, "lam": -1, "q": -1},
                      tag="V*")
    check_param_signs(g, lambda x: th.p1_V_cap(*x), [20.0, 2.0, 0.8, 0.05, 4.0],
                      ["d", "f", "lam", "q", "taumax"],
                      {"d": 1, "f": 1, "lam": 1, "q": -1, "taumax": 1}, tag="V_cap")
    return g


# ===========================================================================
# P2 — liability split and moral-hazard collapse
# ===========================================================================
P2_SETS = [
    (60.0, 100.0, 100.0, 0.5, 0.0, 2.0),
    (60.0, 100.0, 100.0, 0.3, 0.0, 2.0),
    (60.0, 100.0, 100.0, 0.7, 0.0, 2.0),
    (60.0, 80.0, 140.0, 0.5, 0.0, 2.0),
    (60.0, 140.0, 80.0, 0.4, 0.0, 2.0),
    (90.0, 100.0, 100.0, 0.5, 0.0, 2.0),
    (60.0, 100.0, 100.0, 0.5, 0.2, 2.0),
    (60.0, 100.0, 100.0, 0.5, 0.1, 2.0),
    (55.0, 80.0, 120.0, 0.4, 0.0, 2.0),
    (45.0, 80.0, 120.0, 0.4, 0.0, 1.0),
]


def g2_split_routes() -> Group:
    g = Group("g2_split_routes")
    for (H, kA, kU, s, gamma, phi) in P2_SETS:
        tag = "P2 %s" % ((H, kA, kU, s, gamma, phi),)
        g.check(th.p2_interior(H, kA, kU, s, gamma), "P2 set inside interior %s" % tag)
        g.check(th.p2_opt_interior(H, kA, kU), "P2 set inside first-best domain %s" % tag)
        a, u = th.p2_care(H, kA, kU, s, gamma)
        ao, uo = th.p2_opt(H, kA, kU)
        g.check(0.0 < a < 1.0 and 0.0 < u < 1.0, "P2 care interior %s" % tag)
        g.check(abs(th.p2_foc_provider(H, kA, kU, s, gamma, a, u)) < 1e-10,
                "P2 provider FOC %s" % tag,
                th.p2_foc_provider(H, kA, kU, s, gamma, a, u))
        g.check(abs(th.p2_foc_user(H, kA, kU, s, gamma, a, u)) < 1e-10,
                "P2 user FOC %s" % tag,
                th.p2_foc_user(H, kA, kU, s, gamma, a, u))
        # independent route: solve the 2x2 linear system with numpy
        Hp = (1.0 - gamma) * H
        mat = np.array([[kA, s * Hp], [(1.0 - s) * Hp, kU]], dtype=float)
        rhs = np.array([s * Hp, (1.0 - s) * Hp], dtype=float)
        sol = np.linalg.solve(mat, rhs)
        g.check(abs(sol[0] - a) < 1e-12 and abs(sol[1] - u) < 1e-12,
                "P2 linear solve matches closed form %s" % tag)
        # numerical best responses
        br_a = optimize.minimize_scalar(
            lambda x: 0.5 * kA * x * x + s * Hp * (1.0 - u) * (1.0 - x),
            bounds=(0.0, 1.0), method="bounded", options={"xatol": 1e-11})
        br_u = optimize.minimize_scalar(
            lambda x: 0.5 * kU * x * x + (1.0 - s) * Hp * (1.0 - a) * (1.0 - x),
            bounds=(0.0, 1.0), method="bounded", options={"xatol": 1e-11})
        g.check(abs(br_a.x - a) < 1e-6, "P2 numeric provider best response %s" % tag,
                br_a.x - a)
        g.check(abs(br_u.x - u) < 1e-6, "P2 numeric user best response %s" % tag,
                br_u.x - u)
        # first best from the joint numerical minimisation
        res = optimize.minimize(
            lambda x: th.p2_cost(H, kA, kU, x[0], x[1]), [ao, uo],
            bounds=[(0.0, 1.0), (0.0, 1.0)], method="SLSQP",
            options={"ftol": 1e-14, "maxiter": 500})
        g.check(abs(res.x[0] - ao) < 1e-5 and abs(res.x[1] - uo) < 1e-5,
                "P2 numeric first best %s" % tag, float(res.x[0] - ao))
        g.check(abs(kA * ao - H * (1.0 - uo)) < 1e-10
                and abs(kU * uo - H * (1.0 - ao)) < 1e-10, "P2 first-best FOC %s" % tag)
        J = th.p2_J(H, kA, kU, s, gamma)
        Jo = th.p2_J_opt(H, kA, kU)
        g.check(J > Jo + 1e-9, "P2 private cost strictly above first best %s" % tag)
        # no split implements the first best
        s_req_prov = kA * ao / ((1.0 - gamma) * H * (1.0 - uo))
        s_req_user = 1.0 - kU * uo / ((1.0 - gamma) * H * (1.0 - ao))
        g.check(abs(s_req_prov - 1.0 / (1.0 - gamma)) < 1e-10,
                "P2 provider-required share = 1/(1-gamma) %s" % tag)
        g.check(s_req_prov - s_req_user > 1e-9,
                "P2 required shares differ: no split implements first best %s" % tag)
        # the private-exposure internalisation coefficients sum to 1 - gamma < 2
        g.check(abs(s * (1.0 - gamma) + (1.0 - s) * (1.0 - gamma) - (1.0 - gamma)) < 1e-12
                and (1.0 - gamma) < 1.0 + 1e-12, "P2 internalisation sum = 1 - gamma %s" % tag)
        eq = th.p2_equilibrium(H, kA, kU, s, gamma, phi, phi)
        g.check(eq["regime"] in ("both", "asym", "zero"),
                "P2 equilibrium regime defined %s" % tag)
        g.check(abs(eq["J_eq"] - th.p2_cost(H, kA, kU, eq["a_eq"], eq["u_eq"])) < 1e-12,
                "P2 equilibrium J_eq is the cost of (a_eq, u_eq) %s" % tag)
        if eq["regime"] == "asym":
            g.check(eq["a_eq"] == 0.0 or eq["u_eq"] == 0.0,
                    "P2 asymmetric equilibrium has exactly one active party %s" % tag)
        if eq["regime"] == "zero":
            g.check(eq["a_eq"] == 0.0 and eq["u_eq"] == 0.0 and abs(eq["J_eq"] - H) < 1e-12,
                    "P2 zero-care equilibrium has J_eq = H %s" % tag)
    # interior domain edge s H_p = k_A gives a = 1 exactly and a > 1 beyond it
    for (H, kU, gamma) in ((60.0, 100.0, 0.0), (60.0, 140.0, 0.0)):
        Hp = (1.0 - gamma) * H
        s_edge = 100.0 / Hp
        a_edge, _ = th.p2_care(H, 100.0, kU, s_edge, gamma)
        g.check(abs(a_edge - 1.0) < 1e-10, "P2 a=1 at the domain edge s H_p = k_A")
        a_over, _ = th.p2_care(H, 100.0, kU, s_edge * 1.05, gamma)
        g.check(a_over > 1.0, "P2 closed form exceeds 1 beyond the domain edge")
        g.check(not th.p2_interior(H, 100.0, kU, s_edge * 1.05, gamma),
                "P2 interior predicate false beyond the edge")
    # symmetric participation: three regimes (both active / single entry / zero care)
    k, phi = 100.0, 2.0
    theta = th.p2_theta(k, phi)
    Hc = th.p2_H_col(k, phi)
    TwoTh = 2.0 * theta
    g.check(abs(Hc - 50.0) < 1e-12, "P2 H_col = 2k theta/(k - theta)")
    g.check(abs(TwoTh - 40.0) < 1e-12 and TwoTh < Hc,
            "P2 single-entry threshold 2 theta = 40 below H_col (theta < k)")
    for eps in (1e-6, 1e-4, 1e-2):
        below = Hc * (1.0 - eps)
        above = Hc * (1.0 + eps)
        a_b, _ = th.p2_care(below, k, k, 0.5, 0.0)
        a_a, _ = th.p2_care(above, k, k, 0.5, 0.0)
        g.check(k * a_b < theta, "P2 interior participation fails below H_col (eps %g)" % eps)
        g.check(k * a_a > theta, "P2 interior participation holds above H_col (eps %g)" % eps)
    g.check(th.p2_active(Hc * 0.999, k, k, 0.5, 0.0, phi, phi) == (False, False),
            "P2 interior participation holds for neither party below H_col")
    g.check(th.p2_active(Hc * 1.001, k, k, 0.5, 0.0, phi, phi) == (True, True),
            "P2 interior participation holds for both parties above H_col")
    # single-entry benefit sigma H > theta on both sides of H_p = 2 theta
    for eps in (1e-6, 1e-4, 1e-2):
        up_lo = TwoTh * (1.0 - eps)
        up_hi = TwoTh * (1.0 + eps)
        e_lo = th.p2_equilibrium(up_lo, k, k, 0.5, 0.0, phi, phi)
        e_hi = th.p2_equilibrium(up_hi, k, k, 0.5, 0.0, phi, phi)
        sigH_lo = e_lo["entry_A"] + theta
        sigH_hi = e_hi["entry_A"] + theta
        g.check(e_lo["regime"] == "zero" and e_lo["entry_A"] < 0.0,
                "P2 zero-care equilibrium below 2 theta (eps %g)" % eps)
        g.check(e_hi["regime"] == "asym" and e_hi["entry_A"] > 0.0,
                "P2 single-entry equilibrium above 2 theta (eps %g)" % eps)
        g.check(sigH_lo * sigH_lo / (2.0 * k) - phi < 0.0,
                "P2 lone entrant's gain below set-up cost below 2 theta (eps %g)" % eps)
        g.check(sigH_hi * sigH_hi / (2.0 * k) - phi > 0.0,
                "P2 lone entrant's gain above set-up cost above 2 theta (eps %g)" % eps)
    # H_col both sides in the equilibrium regime
    for eps in (1e-6, 1e-4, 1e-2):
        lo = th.p2_equilibrium(Hc * (1.0 - eps), k, k, 0.5, 0.0, phi, phi)
        hi = th.p2_equilibrium(Hc * (1.0 + eps), k, k, 0.5, 0.0, phi, phi)
        g.check(lo["regime"] == "asym" and hi["regime"] == "both",
                "P2 equilibrium is single-entry below H_col and both-active above (eps %g)" % eps)
        g.check(abs(lo["a_eq"] - lo["a_alone"]) < 1e-12 and lo["u_eq"] == 0.0,
                "P2 single entrant takes H_p/(2k) and the other takes zero (eps %g)" % eps)
        g.check(abs(hi["a_eq"] - th.p2_care(Hc * (1.0 + eps), k, k, 0.5, 0.0)[0]) < 1e-12,
                "P2 both-active care is the interior solution (eps %g)" % eps)
    # asymmetric equilibrium: entrant's gain exceeds phi and the inactive party stays out
    # gamma = 0.2 at H = 60 -> H_p = 48, 2 theta < H_p <= H_col
    eq48 = th.p2_equilibrium(60.0, k, k, 0.5, 0.2, phi, phi)
    sig48 = (1.0 - 0.2) * 60.0 / 2.0
    g.check(eq48["regime"] == "asym" and abs(eq48["a_eq"] - 0.24) < 1e-12
            and eq48["u_eq"] == 0.0, "P2 asymmetric equilibrium at gamma=0.2: (a,u)=(0.24,0)")
    g.check(sig48 * sig48 / (2.0 * k) > phi,
            "P2 gamma=0.2 single entrant's gain exceeds the set-up cost")
    g.check(sig48 * (1.0 - 0.24) < theta,
            "P2 gamma=0.2 inactive party's gain stays below theta")
    g.check(abs(eq48["J_eq"] - (48.0 ** 2) / (8.0 * k) - 60.0 * (1.0 - 0.24)) < 1e-10,
            "P2 gamma=0.2 asymmetric cost J = H_p^2/(8k) + H(1 - H_p/(2k))")
    g.check(th.p2_equilibrium(Hc * 0.999, k, k, 0.5, 0.0, phi, phi)["entry_A"] > 0.0,
            "P2 single-entry gain is positive just below H_col (zero care is not forced)")
    # platform share gamma: interior participation fails at gamma=0.2, holds at gamma=0.1
    g.check(not th.p2_active(60.0, 100.0, 100.0, 0.5, 0.2, 2.0, 2.0)[0],
            "P2 gamma=0.2 violates the symmetric interior participation at H=60")
    g.check(th.p2_active(60.0, 100.0, 100.0, 0.5, 0.1, 2.0, 2.0)[0],
            "P2 gamma=0.1 keeps the symmetric interior participation at H=60")
    g.check(th.p2_equilibrium(60.0, 100.0, 100.0, 0.5, 0.2, 2.0, 2.0)["regime"] == "asym",
            "P2 gamma=0.2 equilibrium at H=60 is single-entry (H_p=48 between 2 theta and H_col)")
    g.check(abs((1.0 - 0.2) * 60.0 - 48.0) < 1e-12 and 40.0 < 48.0 <= Hc,
            "P2 gamma=0.2 exposure H_p=48 lies in 2 theta < H_p <= H_col")
    # domain corner theta > k/2 (R2-N1): H_col > 2k, so the single entrant's care is
    # capped at one; the printed (ii) formula uses a = min{1, H_p/(2k)}
    kc, phic = 100.0, 30.0
    thc = th.p2_theta(kc, phic)
    Hcc = th.p2_H_col(kc, phic)
    g.check(abs(thc - math.sqrt(6000.0)) < 1e-12 and thc < kc and Hcc > 2.0 * kc,
            "P2 corner theta>k/2: theta<k and H_col>2k")
    eqc = th.p2_equilibrium(250.0, kc, kc, 0.5, 0.0, phic, phic)
    g.check(eqc["regime"] == "asym" and abs(eqc["a_eq"] - 1.0) < 1e-12 and eqc["u_eq"] == 0.0,
            "P2 corner theta>k/2, H_p=250>2k: single entrant care is capped at 1")
    g.check(abs(eqc["J_eq"] - 0.5 * kc) < 1e-9,
            "P2 corner H_p=250>2k: J = (k/2)a^2 + H(1-a) = k/2 at a=1")
    eqc2 = th.p2_equilibrium(300.0, kc, kc, 0.5, 0.0, phic, phic)
    g.check(eqc2["regime"] == "asym" and eqc2["a_eq"] == 1.0
            and abs(eqc2["J_eq"] - 50.0) < 1e-9,
            "P2 corner H_p=300: capped care 1 keeps J = 50 (not negative)")
    # symmetric split: s = 1/2 is the global minimiser iff H/k <= 2/3
    for H in (60.0, 66.0):
        r = H / 100.0
        g.check(r < 2.0 / 3.0, "P2 below-threshold witness H/k < 2/3")
        Js = [th.p2_J(H, 100.0, 100.0, float(s), 0.0) for s in np.linspace(0.0, 1.0, 401)]
        g.check(abs(min(Js) - th.p2_J(H, 100.0, 100.0, 0.5, 0.0)) < 1e-12,
                "P2 s=1/2 is the grid minimiser of J below H/k=2/3 (H=%g)" % H)
    for H in (68.0, 90.0):
        Js = [th.p2_J(H, 100.0, 100.0, float(s), 0.0) for s in np.linspace(0.0, 1.0, 401)]
        g.check(min(Js) < th.p2_J(H, 100.0, 100.0, 0.5, 0.0) - 1e-9,
                "P2 s=1/2 is not the minimiser above H/k=2/3 (H=%g)" % H)
    # second derivative at s = 1/2 switches sign exactly at H/k = 2/3
    for (H, expected) in ((66.0, 1), (68.0, -1)):
        h = 1e-4
        d2 = (th.p2_J(H, 100.0, 100.0, 0.5 + h, 0.0)
              - 2.0 * th.p2_J(H, 100.0, 100.0, 0.5, 0.0)
              + th.p2_J(H, 100.0, 100.0, 0.5 - h, 0.0)) / (h * h)
        g.check(sign(d2) == expected,
                "P2 J''(1/2) sign %+d expected %+d at H=%g" % (sign(d2), expected, H))
    # balanced split versus the corner crosses at H/k = sqrt(3) - 1
    r_x = math.sqrt(3.0) - 1.0
    for (H, balanced_better) in ((72.0, True), (74.0, False)):
        j_mid = th.p2_J(H, 100.0, 100.0, 0.5, 0.0)
        j_cor = th.p2_J(H, 100.0, 100.0, 0.0, 0.0)
        g.check((j_mid < j_cor) == balanced_better,
                "P2 balanced-vs-corner ranking at H/k=%g (boundary sqrt(3)-1=%.4f)"
                % (H / 100.0, r_x))
    g.check(abs(th.p2_J(r_x * 100.0, 100.0, 100.0, 0.5, 0.0)
                - th.p2_J(r_x * 100.0, 100.0, 100.0, 0.0, 0.0)) < 1e-10,
            "P2 J(1/2) = J(0) at H/k = sqrt(3)-1")
    return g


def g2_statics() -> Group:
    g = Group("g2_statics")
    check_param_signs(g, lambda x: th.p2_care(x[0], x[1], x[2], x[3], x[4])[0],
                      [60.0, 100.0, 100.0, 0.5, 0.0],
                      ["H", "kA", "kU", "s", "gamma"],
                      {"H": 1, "kA": -1, "kU": 1, "s": 1, "gamma": -1}, tag="a_N")
    check_param_signs(g, lambda x: th.p2_care(x[0], x[1], x[2], x[3], x[4])[1],
                      [60.0, 100.0, 100.0, 0.5, 0.0],
                      ["H", "kA", "kU", "s", "gamma"],
                      {"H": 1, "kA": 1, "kU": -1, "s": -1, "gamma": -1}, tag="u_N")
    def J4(v):
        return th.p2_J(v[0], v[1], v[2], 0.5, v[3])
    check_param_signs(g, J4, [60.0, 100.0, 100.0, 0.0],
                      ["H", "kA", "kU", "gamma"],
                      {"H": 1, "kA": 1, "kU": 1, "gamma": 1}, tag="J(H,kA,kU,gamma)")
    d_low = central_diff(lambda x: th.p2_J(x[0], x[1], x[2], x[3], x[4]),
                         [60.0, 100.0, 100.0, 0.3, 0.0], 3)
    d_high = central_diff(lambda x: th.p2_J(x[0], x[1], x[2], x[3], x[4]),
                          [60.0, 100.0, 100.0, 0.7, 0.0], 3)
    d_mid = central_diff(lambda x: th.p2_J(x[0], x[1], x[2], x[3], x[4]),
                         [60.0, 100.0, 100.0, 0.5, 0.0], 3)
    g.check(d_low < 0.0 and d_high > 0.0 and abs(d_mid) < 1e-6,
            "P2 J falls to s=1/2 and rises after it (symmetric case)")
    return g


# ===========================================================================
# P3 — seller bond, escrow and the staged payment-limit ladder
# ===========================================================================
B3 = (0.05, 0.8, 2.0, 20.0, 2.0, 1.5, 250.0, 0.001, 0.5, 25.0)   # q,lam,f,d,taumax,a,Lmax,r,th,AB


def _p3_at(V, b=B3):
    return (V,) + tuple(b)


P3_SETS = [
    _p3_at(50.0), _p3_at(70.0), _p3_at(100.0), _p3_at(300.0), _p3_at(1000.0),
    _p3_at(1800.0), _p3_at(2000.0), _p3_at(2200.0), _p3_at(3000.0), _p3_at(3500.0),
    _p3_at(6000.0),
    (1000.0, 0.02, 0.8, 2.0, 20.0, 2.0, 1.5, 250.0, 0.001, 0.5, 25.0),
    (1000.0, 0.05, 0.5, 2.0, 20.0, 2.0, 1.5, 250.0, 0.001, 0.5, 25.0),
    (1000.0, 0.05, 0.8, 4.0, 20.0, 2.0, 1.5, 250.0, 0.001, 0.5, 25.0),
    (1000.0, 0.05, 0.8, 2.0, 20.0, 1.0, 1.5, 250.0, 0.001, 0.5, 25.0),
    (1000.0, 0.05, 0.8, 2.0, 20.0, 2.0, 1.0, 250.0, 0.001, 0.5, 25.0),
    (1000.0, 0.05, 0.8, 2.0, 20.0, 2.0, 1.5, 150.0, 0.001, 0.5, 25.0),
    (1000.0, 0.05, 0.8, 2.0, 20.0, 2.0, 1.5, 250.0, 0.001, 0.5, 15.0),
    (500.0, 0.04, 1.0, 1.5, 15.0, 1.5, 1.2, 200.0, 0.001, 0.6, 20.0),
    (2500.0, *B3),
]


def g3_ladder_routes() -> Group:
    g = Group("g3_ladder_routes")
    for row in P3_SETS:
        (V, q, lam, f, d, taumax, a, Lmax, r, th_, AB) = row
        tag = "P3 V=%g" % V
        c = th.p3_costs(V, q, lam, f, d, taumax, a, Lmax, r, th_, AB)
        g.check(abs(c["S"] - th.p3_cost_staged_closed(V, q, a, Lmax)) < 1e-10,
                "P3 staged closed form %s" % tag)
        g.check(abs(c["E"] - th.p1_cost_opt(V, q, lam, f, d, taumax)) < 1e-12,
                "P3 escrow == P1 optimal escrow %s" % tag)
        choice = th.p3_choice(V, q, lam, f, d, taumax, a, Lmax, r, th_, AB)
        g.check(c[choice] <= min(c.values()) + 1e-12,
                "P3 choice is a minimiser %s" % tag)
        # staged cost is minimised by L* among L in (0, L_max]
        Ls = th.p3_stage_limit(V, q, a, Lmax)
        g.check(0.0 < Ls <= Lmax + 1e-12, "P3 stage limit within (0, L_max] %s" % tag)
        res = optimize.minimize_scalar(lambda L: q * L + a * V / L,
                                       bounds=(1e-6, Lmax), method="bounded",
                                       options={"xatol": 1e-10})
        g.check(res.fun >= c["S"] - 1e-9 and res.fun <= c["S"] + 1e-5,
                "P3 staged cost numerically minimised %s" % tag,
                res.fun - c["S"])
        g.check(abs(th.p3_cost_staged(V, q, a, Lmax) - c["S"]) < 1e-12,
                "P3 optimal L* attains C_S %s" % tag)
    # baseline ladder: thresholds, ordering and envelope
    (q, lam, f, d, taumax, a, Lmax, r, th_, AB) = B3
    Vstar = th.p3_V_esc(d, f, lam, q)
    Vcap = th.p3_V_cap(d, f, lam, q, taumax)
    VS = th.p3_V_S(q, a, Lmax)
    VES = th.p3_V_ES(q, f, d, lam, taumax, a)
    VSB = th.p3_V_SB(q, a, Lmax, r, th_, AB)
    g.check(Vstar < Vcap < VES < VS < VSB,
            "P3 baseline threshold ordering V* < V_cap < V_ES < V_S < V_SB")
    g.check(abs(th.p3_cost_escrow(Vstar, q, lam, f, d, taumax)
                - th.p3_cost_immediate(Vstar, q)) < 1e-10, "P3 C_E(V*) = C_0(V*)")
    g.check(abs(th.p3_cost_escrow(VES, q, lam, f, d, taumax)
                - th.p3_cost_staged(VES, q, a, Lmax)) < 1e-8, "P3 C_E(V_ES) = C_S(V_ES)")
    g.check(abs(th.p3_cost_staged(VSB, q, a, Lmax)
                - th.p3_cost_bond(VSB, r, th_, AB)) < 1e-8, "P3 C_S(V_SB) = C_B(V_SB)")
    g.check(abs(th.p3_cost_staged_closed(VS, q, a, Lmax)
                - th.p3_cost_staged(VS, q, a, Lmax)) < 1e-8, "P3 staged branches meet at V_S")
    # capped escrow linear form and both sides of V_cap
    c0 = th.p3_escrow_capped_intercept(q, f, d, lam, taumax)
    mE = th.p3_escrow_capped_slope(q, lam, taumax)
    for Vx in (Vcap * 1.01, Vcap * 2.0):
        g.check(abs(th.p3_cost_escrow(Vx, q, lam, f, d, taumax) - (c0 + mE * Vx)) < 1e-9,
                "P3 capped escrow linear form at V=%g" % Vx)
    g.check(th.p1_tau_star(Vcap * 0.999, q, lam, f, d) < taumax,
            "P3 tau* < cap just below V_cap")
    g.check(th.p1_tau_star(Vcap * 1.001, q, lam, f, d) > taumax,
            "P3 tau* > cap just above V_cap")
    # envelope sequence on a grid: 0, E, S, B with single crossings
    grid = np.geomspace(20.0, 20000.0, 600)
    seq: List[str] = []
    for Vx in grid:
        ch = th.p3_choice(float(Vx), q, lam, f, d, taumax, a, Lmax, r, th_, AB)
        if not seq or seq[-1] != ch:
            seq.append(ch)
    g.check(seq == ["0", "E", "S", "B"], "P3 baseline envelope order is 0,E,S,B: %s" % seq)
    for (Vx, left, right) in ((VES, "E", "S"), (VSB, "S", "B")):
        lo = th.p3_costs(Vx * 0.999, q, lam, f, d, taumax, a, Lmax, r, th_, AB)
        hi = th.p3_costs(Vx * 1.001, q, lam, f, d, taumax, a, Lmax, r, th_, AB)
        g.check(lo[left] < lo[right] and hi[right] < hi[left],
                "P3 single crossing %s->%s at V=%g" % (left, right, Vx))
    # ordering conditions printed with the ladder
    g.check(a > q * Vstar / 4.0, "P3 escrow-precedes-staged condition a > q V*/4")
    g.check(a / Lmax < mE, "P3 staged slope below capped-escrow slope")
    g.check(r / th_ < a / Lmax, "P3 bond slope below staged slope")
    g.check(VES <= VS and VES >= Vcap, "P3 V_ES lies on the capped/interior branch")
    g.check(VSB >= VS, "P3 V_SB lies above V_S")
    # witnesses outside the baseline ordering: the staged rung disappears (AB=15)
    b_ab = (0.05, 0.8, 2.0, 20.0, 2.0, 1.5, 250.0, 0.001, 0.5, 15.0)
    g.check(th.p3_V_SB(b_ab[0], b_ab[5], b_ab[6], b_ab[7], b_ab[8], b_ab[9]) < VES,
            "P3 witness: cheap bond V_SB falls below V_ES (staged rung skipped)")
    seq_ab = []
    for Vx in np.geomspace(20.0, 20000.0, 400):
        ch = th.p3_choice(float(Vx), *b_ab)
        if not seq_ab or seq_ab[-1] != ch:
            seq_ab.append(ch)
    g.check("S" not in seq_ab, "P3 witness envelope with cheap bond skips S: %s" % seq_ab)
    return g


def g3_statics() -> Group:
    g = Group("g3_statics")
    # V_ES(q, f, d, lam, taumax, a)
    check_param_signs(g, lambda x: th.p3_V_ES(*x), [0.05, 2.0, 20.0, 0.8, 2.0, 1.5],
                      ["q", "f", "d", "lam", "taumax", "a"],
                      {"q": -1, "f": -1, "d": -1, "lam": 1, "taumax": 1, "a": 1},
                      rel=1e-6, tag="V_ES")
    # V_SB(q, a, Lmax, r, theta, AB)
    check_param_signs(g, lambda x: th.p3_V_SB(*x), [0.05, 1.5, 250.0, 0.001, 0.5, 25.0],
                      ["q", "a", "Lmax", "r", "theta", "AB"],
                      {"q": -1, "a": -1, "Lmax": 1, "r": 1, "theta": -1, "AB": 1},
                      tag="V_SB")
    check_param_signs(g, lambda x: th.p3_V_S(*x), [0.05, 1.5, 250.0],
                      ["q", "a", "Lmax"], {"q": 1, "a": -1, "Lmax": 1}, tag="V_S")
    check_param_signs(g, lambda x: th.p3_V_esc(*x), [20.0, 2.0, 0.8, 0.05],
                      ["d", "f", "lam", "q"], {"d": 1, "f": 1, "lam": -1, "q": -1},
                      tag="V*")
    check_param_signs(g, lambda x: th.p3_V_cap(*x), [20.0, 2.0, 0.8, 0.05, 2.0],
                      ["d", "f", "lam", "q", "taumax"],
                      {"d": 1, "f": 1, "lam": 1, "q": -1, "taumax": 1}, tag="V_cap")
    check_param_signs(g, lambda x: math.sqrt(x[0] * x[1] / x[2]), [1000.0, 1.5, 0.05],
                      ["V", "a", "q"], {"V": 1, "a": 1, "q": -1}, tag="L* interior")
    check_param_signs(g, lambda x: th.p3_escrow_capped_slope(*x), [0.05, 0.8, 2.0],
                      ["q", "lam", "taumax"], {"q": 1, "lam": -1, "taumax": -1},
                      tag="m_E")
    return g


# ===========================================================================
# P4(a) — asymmetric agent classes
# ===========================================================================
P4A_SETS = [
    (100.0, (900.0, 600.0, 300.0, 120.0, 60.0),
     (0.008, 0.012, 0.015, 0.025, 0.04), (1500.0, 1200.0, 1000.0, 800.0, 600.0), 0.4),
    (100.0, (300.0, 300.0, 300.0, 300.0, 300.0),
     (0.008, 0.012, 0.015, 0.025, 0.04), (1500.0, 1200.0, 1000.0, 800.0, 600.0), 0.4),
    (200.0, (900.0, 600.0, 300.0, 120.0, 60.0),
     (0.008, 0.012, 0.015, 0.025, 0.04), (1500.0, 1200.0, 1000.0, 800.0, 600.0), 0.4),
    (400.0, (900.0, 600.0, 300.0, 120.0, 60.0),
     (0.008, 0.012, 0.015, 0.025, 0.04), (1500.0, 1200.0, 1000.0, 800.0, 600.0), 0.4),
    (100.0, (900.0, 600.0, 300.0, 120.0, 60.0),
     (0.008, 0.012, 0.015, 0.025, 0.04), (1000.0, 1000.0, 1000.0, 1000.0, 1000.0), 0.4),
    (100.0, (900.0, 600.0, 300.0, 120.0, 60.0),
     (0.008, 0.012, 0.015, 0.025, 0.04), (1500.0, 1200.0, 1000.0, 800.0, 600.0), 0.2),
    (100.0, (900.0, 600.0, 300.0, 120.0, 60.0),
     (0.008, 0.012, 0.015, 0.025, 0.04), (1500.0, 1200.0, 1000.0, 800.0, 600.0), 0.8),
    (100.0, (400.0, 300.0, 200.0, 100.0, 50.0),
     (0.01, 0.012, 0.02, 0.03, 0.04), (800.0, 600.0, 800.0, 500.0, 250.0), 0.4),
]


def g4a_asym_routes() -> Group:
    g = Group("g4a_asym_routes")
    for (D, vols, qs, ks, beta) in P4A_SETS:
        H = [th.p4_harm(D, n, q) for n, q in zip(vols, qs)]
        for i in range(len(H)):
            h, k = H[i], ks[i]
            aN = th.p4_audit_N(h, k, beta)
            ao = th.p4_audit_opt(h, k)
            # private best response: minimise (k/2) a^2 + beta H (1 - a) on [0, 1]
            res = optimize.minimize_scalar(
                lambda x: 0.5 * k * x * x + beta * h * (1.0 - x),
                bounds=(0.0, 1.0), method="bounded", options={"xatol": 1e-12})
            g.check(abs(res.x - aN) < 1e-6, "P4a numeric a_N class %d" % i, res.x - aN)
            reso = optimize.minimize_scalar(
                lambda x: 0.5 * k * x * x + h * (1.0 - x),
                bounds=(0.0, 1.0), method="bounded", options={"xatol": 1e-12})
            g.check(abs(reso.x - ao) < 1e-6, "P4a numeric a_opt class %d" % i, reso.x - ao)
            if h / k <= 1.0:
                g.check(abs(aN - beta * h / k) < 1e-12, "P4a interior a_N = beta H/k")
                g.check(abs(th.p4_gap(h, k, beta) - (1.0 - beta) * h / k) < 1e-12,
                        "P4a interior gap = (1-beta) H/k")
            if aN < 1.0:
                g.check(abs(k * aN - beta * h) < 1e-10, "P4a private FOC k a_N = beta H")
            else:
                g.check(k <= beta * h + 1e-12, "P4a private cap binds only if k <= beta H")
            if ao < 1.0:
                g.check(abs(k * ao - h) < 1e-10, "P4a social FOC k a_opt = H")
            else:
                g.check(k <= h + 1e-12, "P4a social cap binds only if k <= H")
            g.check(abs(th.p4_gap(h, k, beta) - th.p4_gap_piecewise(h, k, beta)) < 1e-12,
                    "P4a piecewise gap equals min{1,H/k} - min{1,beta H/k}")
            g.check(th.p4_gap(h, k, beta) >= -1e-12, "P4a gap non-negative")
        # leader is argmax H/k and the ratio uses H_i/k_i in the interior
        lead = max(range(len(H)), key=lambda i: H[i] / ks[i])
        g.check(lead == int(np.argmax(np.array(H) / np.array(ks))),
                "P4a leader is argmax H_i/k_i")
        if all(H[i] / ks[i] <= 1.0 for i in range(len(H))):
            g.check(abs(th.p4_ratio(0, 4, H, ks, beta) - (H[0] / ks[0]) / (H[4] / ks[4]))
                    < 1e-10, "P4a interior front-to-last audit ratio")
    # boundary H/k = 1 (social cap) both sides
    for beta in (0.4, 0.8):
        for eps in (1e-4, 1e-2):
            h_lo, h_hi = 100.0 * (1.0 - eps), 100.0 * (1.0 + eps)
            g.check(abs(th.p4_gap(h_lo, 100.0, beta) - (1.0 - beta) * (1.0 - eps)) < 1e-10,
                    "P4a interior gap formula below H/k=1")
            g.check(abs(th.p4_gap(h_hi, 100.0, beta) - (1.0 - beta * (1.0 + eps))) < 1e-10,
                    "P4a capped-social gap formula above H/k=1")
            g.check(th.p4_audit_opt(h_lo, 100.0) < 1.0 and th.p4_audit_opt(h_hi, 100.0) == 1.0,
                    "P4a social audit caps at H/k=1 (eps %g)" % eps)
    # boundary H/k = 1/beta (both audits capped, gap 0) both sides
    for beta in (0.4, 0.5):
        kb = 100.0 / beta
        for eps in (1e-4, 1e-2):
            below = 100.0 * (1.0 / beta - eps)
            above = 100.0 * (1.0 / beta + eps)
            g.check(th.p4_gap(above, 100.0, beta) == 0.0, "P4a gap 0 above H/k=1/beta")
            g.check(abs(th.p4_gap(below, 100.0, beta) - (1.0 - beta * (1.0 / beta - eps)))
                    < 1e-10, "P4a gap 1-beta H/k below H/k=1/beta")
            g.check(abs(th.p4_audit_N(above, 100.0, beta) - 1.0) < 1e-12,
                    "P4a private audit capped above H/k=1/beta")
    return g


def g4a_statics() -> Group:
    g = Group("g4a_statics")
    check_param_signs(g, lambda x: th.p4_audit_N(x[0], x[1], x[2]),
                      [300.0, 1000.0, 0.4], ["H", "k", "beta"],
                      {"H": 1, "k": -1, "beta": 1}, tag="a_N")
    check_param_signs(g, lambda x: th.p4_audit_opt(x[0], x[1]),
                      [300.0, 1000.0], ["H", "k"], {"H": 1, "k": -1}, tag="a_opt")
    return g


# ===========================================================================
# P4(b) — KKT water-filling of the dispute-mediation budget
# ===========================================================================
H0 = [720.0, 720.0, 450.0, 300.0, 240.0]
P4B_SETS = [
    (H0, 0.05, 60.0), (H0, 0.05, 5.0), (H0, 0.05, 15.0), (H0, 0.05, 30.0),
    (H0, 0.05, 120.0), (H0, 0.05, 200.0), (H0, 0.02, 60.0), (H0, 0.10, 60.0),
    ([2.0 * x for x in H0], 0.05, 60.0), ([300.0] * 5, 0.05, 60.0),
    ([282.0, 282.0, 202.5, 135.0, 108.0], 0.08, 40.0),
    ([144.0, 144.0, 90.0, 60.0, 48.0], 0.03, 25.0),
]


def g4b_kkt_routes() -> Group:
    g = Group("g4b_kkt_routes")
    for (H, gamma, B) in P4B_SETS:
        tag = "P4b B=%g gamma=%g" % (B, gamma)
        xs = [th.p4b_x(h, gamma) for h in H]
        mu = th.p4b_mu(xs, gamma, B)
        g.check(abs(th.p4b_budget(xs, mu, gamma) - B) < 1e-7, "P4b budget exhausted %s" % tag)
        act = th.p4b_active(xs, mu)
        g.check(all(xs[i] > mu for i in act), "P4b active iff x_i > mu %s" % tag)
        g.check(all(xs[i] <= mu + 1e-12 for i in range(len(xs)) if i not in act),
                "P4b inactive iff x_i <= mu %s" % tag)
        for i in range(len(H)):
            e = th.p4b_effort(xs[i], mu, gamma)
            if i in act:
                g.check(abs(gamma * H[i] * math.exp(-gamma * e) - mu) < 1e-10,
                        "P4b KKT stationarity class %d %s" % (i, tag))
            else:
                g.check(gamma * H[i] <= mu + 1e-12,
                        "P4b inactive KKT inequality class %d %s" % (i, tag))
        g.check(abs(th.p4b_mu_closed(xs, gamma, B) - mu) < 1e-12,
                "P4b closed-form mu matches solver %s" % tag)
        # independent route 1: bisection on the budget identity in mu
        fmu = lambda m: sum(max(0.0, math.log(x / m) / gamma) for x in xs) - B
        root = bisect(fmu, 1e-12, max(xs) * (1.0 - 1e-12))
        g.check(abs(root - mu) < 1e-8, "P4b bisection mu %.10g vs %.10g (%s)"
                % (root, mu, tag), root - mu)
        # independent route 2: constrained numerical minimisation (SLSQP)
        res = optimize.minimize(
            lambda e: sum(H[i] * math.exp(-gamma * e[i]) for i in range(len(H))),
            np.full(len(H), B / len(H)),
            bounds=[(0.0, None)] * len(H),
            constraints=[{"type": "ineq",
                          "fun": lambda e: B - float(np.sum(e))}],
            method="SLSQP", options={"ftol": 1e-12, "maxiter": 500})
        g.check(abs(res.fun - th.p4b_residual(xs, mu, gamma)) < 1e-4,
                "P4b SLSQP residual %.8g vs %.8g (%s)"
                % (res.fun, th.p4b_residual(xs, mu, gamma), tag),
                res.fun - th.p4b_residual(xs, mu, gamma))
        g.check(abs(th.p4b_residual(xs, mu, gamma)
                    + th.p4b_prevented(xs, mu, gamma) - sum(H)) < 1e-8,
                "P4b residual + prevented = total loss %s" % tag)
        g.check(abs(th.p4b_prevented(xs, mu, gamma)
                    - sum(x / gamma - mu / gamma for x in xs if x > mu)) < 1e-10,
                "P4b prevented closed form %s" % tag)
    # boundary x_i = mu: locate the budget where class 3 turns active and cross it
    xs = [th.p4b_x(h, 0.05) for h in H0]           # (36, 36, 22.5, 15, 12)
    B_star = bisect(lambda B: th.p4b_mu(xs, 0.05, B) - xs[2], 1e-6, 400.0, n=200)
    mu_lo = th.p4b_mu(xs, 0.05, B_star * 0.999)
    mu_hi = th.p4b_mu(xs, 0.05, B_star * 1.001)
    g.check(xs[2] <= mu_lo and 2 not in th.p4b_active(xs, mu_lo),
            "P4b class 3 inactive just below its activation budget")
    g.check(xs[2] > mu_hi and 2 in th.p4b_active(xs, mu_hi),
            "P4b class 3 active just above its activation budget")
    g.check(abs(th.p4b_effort(xs[2], mu_hi, 0.05)) > 0.0
            and th.p4b_effort(xs[2], mu_lo, 0.05) == 0.0,
            "P4b effort turns positive across x_i = mu")
    # witnesses: single active class (tiny budget) and all active (large budget)
    xw = [36.0, 30.0, 22.5, 15.0, 12.0]          # distinct: x_1 > x_2 > ...
    mu1 = th.p4b_mu(xw, 0.05, 1e-4)
    g.check(len(th.p4b_active(xw, mu1)) == 1,
            "P4b witness: single active class at tiny budget with distinct x")
    mu5 = th.p4b_mu(xs, 0.05, 400.0)
    g.check(len(th.p4b_active(xs, mu5)) == 5, "P4b witness: all five active at large budget")
    # equal exposures give equal effort B/N
    xf = [th.p4b_x(300.0, 0.05)] * 5
    muf = th.p4b_mu(xf, 0.05, 60.0)
    g.check(all(abs(th.p4b_effort(x, muf, 0.05) - 12.0) < 1e-8 for x in xf),
            "P4b equal exposures give equal effort B/N")
    g.check(abs(muf - xf[0] * math.exp(-0.05 * 12.0)) < 1e-10,
            "P4b equal-exposure water level x e^{-gamma B/N}")
    return g


def g4b_statics() -> Group:
    g = Group("g4b_statics")
    H = H0
    def mu_f(v):
        xs = [v[0] * h for h in H]
        return th.p4b_mu(xs, v[0], v[1])
    check_param_signs(g, mu_f, [0.05, 60.0], ["gamma", "B"],
                      {"gamma": 1, "B": -1}, tag="mu")
    def prev_f(v):
        xs = [v[0] * h for h in H]
        return th.p4b_prevented(xs, th.p4b_mu(xs, v[0], v[1]), v[0])
    check_param_signs(g, prev_f, [0.05, 60.0], ["gamma", "B"],
                      {"gamma": 1, "B": 1}, tag="prevented")
    def e1_f(v):
        xs = [v[0] * h for h in H]
        return th.p4b_effort(xs[0], th.p4b_mu(xs, v[0], v[1]), v[0])
    check_param_signs(g, e1_f, [0.05, 60.0], ["gamma", "B"],
                      {"gamma": -1, "B": 1}, tag="e_1")
    check_param_signs(g, lambda v: th.p4b_x(v[0], v[1]), [240.0, 0.05],
                      ["H", "gamma"], {"H": 1, "gamma": 1}, tag="x_i")
    return g


# ===========================================================================
# P5 — noisy mediation, malicious sellers and friendly fraud
# ===========================================================================
P5_SETS = [
    (100.0, 40.0, 30.0, 5.0, 8.0, 0.30, 1.0),
    (50.0, 40.0, 30.0, 5.0, 8.0, 0.30, 1.0),
    (200.0, 40.0, 30.0, 5.0, 8.0, 0.30, 1.0),
    (100.0, 80.0, 30.0, 5.0, 8.0, 0.30, 1.0),
    (100.0, 20.0, 30.0, 5.0, 8.0, 0.30, 1.0),
    (100.0, 40.0, 35.0, 5.0, 8.0, 0.30, 1.0),
    (100.0, 40.0, 30.0, 2.0, 8.0, 0.30, 1.0),
    (100.0, 40.0, 30.0, 5.0, 12.0, 0.30, 1.0),
    (100.0, 40.0, 30.0, 5.0, 4.0, 0.30, 1.0),
    (100.0, 40.0, 30.0, 5.0, 8.0, 0.50, 1.0),
    (100.0, 40.0, 30.0, 5.0, 8.0, 0.10, 1.0),
    (100.0, 40.0, 30.0, 5.0, 8.0, 0.30, 0.5),
    (100.0, 40.0, 30.0, 5.0, 8.0, 0.30, 2.0),
    (120.0, 60.0, 40.0, 5.0, 10.0, 0.40, 1.2),
    (80.0, 30.0, 25.0, 5.0, 6.0, 0.25, 0.8),
    (150.0, 50.0, 45.0, 10.0, 12.0, 0.20, 1.5),
]


def g5_mediation_routes() -> Group:
    g = Group("g5_mediation_routes")
    for (V, S, c, cw, cF, zeta, kappa) in P5_SETS:
        tag = "P5 %s" % ((V, S, c, cw, cF, zeta, kappa),)
        dc = c - cw
        aF = th.p5_alpha_F(cF, V)
        tr = th.p5_theta_req(dc, zeta, cF, V, S)
        ds = th.p5_delta_star(dc, zeta, cF, V, S)
        qs = th.p5_q_star(dc, zeta, cF, V, S, kappa)
        g.check(0.0 < aF < 1.0, "P5 alpha_F in (0,1) %s" % tag)
        g.check(0.0 < tr < 1.0, "P5 theta_req in (0,1) %s" % tag)
        if tr > aF:
            g.check(qs > 0.0 and math.isfinite(qs), "P5 q* positive %s" % tag)
            dq = th.p5_delta_of_q(qs, kappa)
            g.check(abs(dq - ds) < 1e-12, "P5 delta(q*) = delta* %s" % tag)
            g.check(abs(ds - (tr - aF) / (1.0 - aF)) < 1e-12,
                    "P5 delta* = (theta_req - alpha_F)/(1 - alpha_F) %s" % tag)
            t_star = th.p5_cutoff(ds, aF)
            g.check(abs(th.p5_theta_of_t(t_star) - tr) < 1e-12,
                    "P5 theta(t*) = theta_req %s" % tag)
            g.check(abs(th.p5_alpha_of_t(t_star, ds) - aF) < 1e-12,
                    "P5 alpha(t*) = alpha_F %s" % tag)
            g.check(abs(th.p5_roc_theta(ds, aF) - tr) < 1e-12,
                    "P5 ROC identity theta = delta + (1-delta) alpha %s" % tag)
            g.check(abs(th.p5_deterrence_margin(tr, aF, dc, zeta, V, S)) < 1e-10,
                    "P5 deterrence margin zero at (theta_req, alpha_F) %s" % tag)
            g.check(abs(th.p5_friendly_margin(aF, cF, V)) < 1e-10,
                    "P5 friendly-fraud margin zero at alpha_F %s" % tag)
            # both sides in q: above q* the cutoff t* deters; below q* it cannot
            for eps in (1e-4, 1e-2):
                dq_hi = th.p5_delta_of_q(qs * (1.0 + eps), kappa)
                t_hi = th.p5_cutoff(dq_hi, aF)
                g.check(th.p5_theta_of_t(t_hi) > tr - 1e-12,
                        "P5 separation holds above q* (eps %g) %s" % (eps, tag))
                dq_lo = th.p5_delta_of_q(qs * (1.0 - eps), kappa)
                t_lo = th.p5_cutoff(dq_lo, aF)
                g.check(th.p5_theta_of_t(t_lo) < tr,
                        "P5 separation fails below q* (eps %g) %s" % (eps, tag))
                g.check(th.p5_alpha_of_t(t_lo, dq_lo) == aF or
                        abs(th.p5_alpha_of_t(t_lo, dq_lo) - aF) < 1e-12,
                        "P5 cutoff keeps alpha at alpha_F (eps %g) %s" % (eps, tag))
            # the friendly-fraud ceiling pins the highest cutoff; the highest deterrence
            # achievable under alpha <= alpha_F is delta + (1 - delta) alpha_F
            t_ceiling = (1.0 - ds) * (1.0 - aF)
            g.check(abs(th.p5_theta_of_t(t_ceiling) - th.p5_roc_theta(ds, aF)) < 1e-12,
                    "P5 highest deterrence under alpha<=alpha_F is ROC(delta, alpha_F) %s" % tag)
            g.check(abs(t_ceiling - t_star) < 1e-12,
                    "P5 separating cutoff equals the alpha_F ceiling %s" % tag)
            g.check(th.p5_alpha_of_t(t_ceiling * 0.99, ds) > aF,
                    "P5 cutoff below the ceiling violates alpha <= alpha_F %s" % tag)
            g.check(0.0 < t_ceiling <= 1.0, "P5 separating cutoff inside (0,1] %s" % tag)
        else:
            g.check(qs == 0.0, "P5 q*=0 when theta_req <= alpha_F %s" % tag)
            g.check(ds == 0.0, "P5 delta*=0 when theta_req <= alpha_F %s" % tag)
            g.check(th.p5_theta_of_t(th.p5_cutoff(0.0, aF)) >= tr,
                    "P5 zero review separates when theta_req <= alpha_F %s" % tag)
            g.check(th.p5_deterrence_margin(tr, aF, dc, zeta, V, S) >= 0.0,
                    "P5 deterrence margin non-negative in the zero-review regime %s" % tag)
        # ROC line identity at several cutoffs
        for t in (0.05, 0.3, 0.55):
            if t <= 1.0 - ds:
                g.check(abs(th.p5_theta_of_t(t) - th.p5_roc_theta(ds, th.p5_alpha_of_t(t, ds)))
                        < 1e-12, "P5 ROC at t=%g %s" % (t, tag))
    # zero-review boundary theta_req = alpha_F solved in V for the baseline
    dc, zeta, cF, S, kappa = 25.0, 0.30, 8.0, 40.0, 1.0
    Vb = cF * S / (dc + zeta * cF - cF)
    g.check(abs(th.p5_theta_req(dc, zeta, cF, Vb, S) - th.p5_alpha_F(cF, Vb)) < 1e-12,
            "P5 boundary theta_req = alpha_F at V_b")
    g.check(th.p5_q_star(dc, zeta, cF, Vb * 0.999, S, kappa) == 0.0,
            "P5 q*=0 just below the boundary V_b")
    g.check(th.p5_q_star(dc, zeta, cF, Vb * 1.001, S, kappa) > 0.0,
            "P5 q*>0 just above the boundary V_b")
    # the theta_req >= 1 case is impossible (q* = inf)
    g.check(th.p5_q_star(200.0, 0.3, 8.0, 100.0, 40.0, 1.0) == float("inf"),
            "P5 q* = inf when theta_req >= 1")
    return g


def g5_statics() -> Group:
    g = Group("g5_statics")
    check_param_signs(g, lambda x: th.p5_q_star(*x), [25.0, 0.30, 8.0, 100.0, 40.0, 1.0],
                      ["dc", "zeta", "cF", "V", "S", "kappa"],
                      {"dc": 1, "zeta": 1, "cF": -1, "V": -1, "S": -1, "kappa": -1},
                      tag="q*")
    check_param_signs(g, lambda x: th.p5_delta_star(*x), [25.0, 0.30, 8.0, 100.0, 40.0],
                      ["dc", "zeta", "cF", "V", "S"],
                      {"dc": 1, "zeta": 1, "cF": -1, "V": -1, "S": -1}, tag="delta*")
    check_param_signs(g, lambda x: th.p5_theta_req(*x), [25.0, 0.30, 8.0, 100.0, 40.0],
                      ["dc", "zeta", "cF", "V", "S"],
                      {"dc": 1, "zeta": 1, "cF": 1, "V": -1, "S": -1}, tag="theta_req")
    check_param_signs(g, lambda x: th.p5_alpha_F(*x), [8.0, 100.0],
                      ["cF", "V"], {"cF": 1, "V": -1}, tag="alpha_F")
    return g


# ===========================================================================
# high-precision cross-check (mpmath, 60 digits)
# ===========================================================================
def g_high_precision() -> Group:
    import mpmath as mp
    g = Group("g_high_precision")
    mp.mp.dps = 60
    # P1 baseline
    V, q, lam, f, d = mp.mpf(400), mp.mpf("0.05"), mp.mpf("0.8"), mp.mpf(2), mp.mpf(20)
    z = lam * q * (V - d) / f
    ts = mp.log(z) / lam
    g.check(abs(ts - mp.mpf(th.p1_tau_star(400.0, 0.05, 0.8, 2.0, 20.0))) < mp.mpf("1e-14"),
            "hp P1 tau*")
    cstar = q * d + (f / lam) * (1 + mp.log(z))
    g.check(abs(cstar - mp.mpf(th.p1_cost_star(400.0, 0.05, 0.8, 2.0, 20.0))) < mp.mpf("1e-14"),
            "hp P1 cost_star")
    # P2 symmetric and asymmetric
    H, kA, kU, s = mp.mpf(60), mp.mpf(100), mp.mpf(100), mp.mpf("0.5")
    a = s * H * (kU - (1 - s) * H) / (kA * kU - s * (1 - s) * H * H)
    g.check(abs(a - mp.mpf(th.p2_care(60.0, 100.0, 100.0, 0.5, 0.0)[0])) < mp.mpf("1e-15"),
            "hp P2 a_N symmetric")
    kA2, kU2, s2 = mp.mpf(80), mp.mpf(140), mp.mpf("0.4")
    a2 = s2 * H * (kU2 - (1 - s2) * H) / (kA2 * kU2 - s2 * (1 - s2) * H * H)
    g.check(abs(a2 - mp.mpf(th.p2_care(60.0, 80.0, 140.0, 0.4, 0.0)[0])) < mp.mpf("1e-15"),
            "hp P2 a_N asymmetric")
    ao = H * (kU - H) / (kA * kU - H * H)
    g.check(abs(ao - mp.mpf(th.p2_opt(60.0, 100.0, 100.0)[0])) < mp.mpf("1e-15"),
            "hp P2 a_opt")
    # P3 V_ES and V_SB
    q3, f3, d3, lam3, tmax3, a3 = (mp.mpf("0.05"), mp.mpf(2), mp.mpf(20), mp.mpf("0.8"),
                                   mp.mpf(2), mp.mpf("1.5"))
    mE = q3 * mp.exp(-lam3 * tmax3)
    c0 = f3 * tmax3 + q3 * d3 * (1 - mp.exp(-lam3 * tmax3))
    u = (mp.sqrt(a3 * q3) + mp.sqrt(a3 * q3 - mE * c0)) / mE
    g.check(abs(u * u - mp.mpf(th.p3_V_ES(0.05, 2.0, 20.0, 0.8, 2.0, 1.5))) < mp.mpf("1e-9"),
            "hp P3 V_ES")
    vsb = (25 - q3 * 250) / (a3 / 250 - mp.mpf("0.001") / mp.mpf("0.5"))
    g.check(abs(vsb - mp.mpf(th.p3_V_SB(0.05, 1.5, 250.0, 0.001, 0.5, 25.0))) < mp.mpf("1e-12"),
            "hp P3 V_SB")
    # P4(b) baseline water level (four active classes)
    xs = [mp.mpf(36), mp.mpf(36), mp.mpf("22.5"), mp.mpf(15)]
    mu = (xs[0] * xs[1] * xs[2] * xs[3]) ** (mp.mpf(1) / 4) * mp.exp(-mp.mpf("0.05") * 60 / 4)
    g.check(abs(mu - mp.mpf(th.p4b_mu_closed([36.0, 36.0, 22.5, 15.0, 12.0], 0.05, 60.0)))
            < mp.mpf("1e-13"), "hp P4b mu")
    # P5 baseline q* and delta*
    aF = mp.mpf(8) / mp.mpf(100)
    tr = (mp.mpf(25) + mp.mpf("0.30") * 8) / mp.mpf(140)
    qs = mp.log((1 - aF) / (1 - tr))
    g.check(abs(qs - mp.mpf(th.p5_q_star(25.0, 0.30, 8.0, 100.0, 40.0, 1.0))) < mp.mpf("1e-15"),
            "hp P5 q*")
    ds = (tr - aF) / (1 - aF)
    g.check(abs(ds - mp.mpf(th.p5_delta_star(25.0, 0.30, 8.0, 100.0, 40.0))) < mp.mpf("1e-15"),
            "hp P5 delta*")
    return g


GROUPS: List[Callable[[], Group]] = [
    g1_escrow_routes, g1_statics,
    g2_split_routes, g2_statics,
    g3_ladder_routes, g3_statics,
    g4a_asym_routes, g4a_statics,
    g4b_kkt_routes, g4b_statics,
    g5_mediation_routes, g5_statics,
    g_high_precision,
]


def main() -> int:
    # Only deterministic fields are persisted (L-145): wall-clock seconds are printed to
    # the console, never written, so re-running verify_theory.py rewrites
    # results/theory_verification.json byte-for-byte and cannot break the ZIP gate.
    out = {"groups": {}, "n_checks": 0, "n_fail": 0, "worst_residual": 0.0,
           "verdict": "PASS"}
    for fn in GROUPS:
        t0 = time.time()
        grp = fn()
        d = grp.done()
        out["groups"][grp.name] = d
        out["n_checks"] += d["checks"]
        out["n_fail"] += d["n_fail"]
        out["worst_residual"] = max(out["worst_residual"], d["max_residual"])
        print("%-30s checks=%5d fails=%3d max_res=%.3e (%.2fs)" % (
            grp.name, d["checks"], d["n_fail"], d["max_residual"], time.time() - t0))
        for f in d["fails"][:12]:
            print("   FAIL:", f)
    out["verdict"] = "PASS" if out["n_fail"] == 0 else "FAIL"
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print("TOTAL checks=%d fails=%d worst_residual=%.3e verdict=%s" % (
        out["n_checks"], out["n_fail"], out["worst_residual"], out["verdict"]))
    return 0 if out["n_fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

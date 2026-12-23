#!/usr/bin/env python3
"""Independent-route numerical verification of every closed form in Study 24.

Each group recomputes a claim from its definition (bounded numerical optimisation,
bisection roots, finite-difference derivatives, SLSQP constrained optimisation, mpmath
with 60 digits) instead of trusting the helper it checks.  Two release-blocking rules
from Study 20 (L-133, L-134) are enforced for every proposition:

  1. comparative statics — EVERY parameter that appears in a printed comparative-
     statics claim gets a central finite-difference sign check (`check_param_signs`);
     an omitted parameter is a FAIL.  When a sign is conditional the condition is
     stated and both sides of the boundary are sampled;
  2. boundaries — both sides of every boundary condition are sampled (`both_sides`):
     the collapse boundary R = 4 beta H (P1), delta = delta* and the PD boundaries
     c = p L and c = p (L + F) (P2), the instrument switches H_NS, H_ST, H_TM, H_MI
     and the mandate ceiling H = k m_bar (P3), the active-set boundary x_i = mu (P4b),
     and G = 0, T = 0, q* = 1, theta Delta D = A and the enforcement boundary
     q*(A + alpha C_F) = Delta D solved in A (P5).  The saturation corners are also
     exercised (P4a with H_i/k_i > 1, P4b with a single active firm, the P5 overlap
     G <= 0 with T < 0), and no check is a placeholder `x > 0 or x < 0` test (audit m-11).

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
    """Rule 1: finite-difference sign for EVERY named parameter (no omission)."""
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
# P1 — two-firm deployment race
# ===========================================================================
P1_SETS = [(50.0, 0.5, 3000.0, 0.01, 10.0), (50.0, 0.5, 3000.0, 0.01, 40.0),
           (50.0, 0.5, 3000.0, 0.01, 58.0), (100.0, 0.5, 3000.0, 0.01, 10.0),
           (50.0, 0.2, 3000.0, 0.01, 10.0), (50.0, 0.9, 3000.0, 0.01, 10.0),
           (50.0, 0.5, 4500.0, 0.01, 10.0), (80.0, 0.3, 4000.0, 0.01, 25.0),
           (32.0, 0.5, 3000.0, 0.01, 10.0)]


def g1_race_routes() -> Group:
    g = Group("g1_race_routes")
    for (k, beta, D, q0, R) in P1_SETS:
        H = D * q0
        B = beta * H
        a = th.p1_audit_star(k, beta, D, q0, R)
        if B > R / 4.0:
            g.check(abs(th.p1_foc_sym(a, k, beta, D, q0, R)) < 1e-10,
                    "P1 FOC residual at a* %s" % ((k, beta, D, q0, R),),
                    th.p1_foc_sym(a, k, beta, D, q0, R))
            res = optimize.minimize_scalar(
                lambda ai: -th.p1_payoff(ai, a, k, beta, D, q0, R),
                bounds=(0.0, 0.999999), method="bounded", options={"xatol": 1e-11})
            g.check(abs(res.x - a) < 1e-6, "P1 numeric best response %.9g vs %.9g"
                    % (res.x, a), res.x - a)
            # second derivative of the payoff in a_i is negative (strict concavity)
            h = 1e-5
            second = (th.p1_payoff(a + h, a, k, beta, D, q0, R)
                      - 2.0 * th.p1_payoff(a, a, k, beta, D, q0, R)
                      + th.p1_payoff(a - h, a, k, beta, D, q0, R)) / (h * h)
            g.check(second < 0.0, "P1 payoff concave in a_i at a*")
            # FOC solved by bisection on the analytic residual, both sides
            root = bisect(lambda x: th.p1_foc_sym(x, k, beta, D, q0, R), 0.0, 1.0 - 1e-9)
            g.check(abs(root - a) < 1e-8, "P1 bisection a* %.10g vs %.10g" % (root, a),
                    root - a)
            # deviation gain is non-positive away from a*
            g.check(th.p1_payoff(min(0.99, a + 0.1), a, k, beta, D, q0, R)
                    <= th.p1_payoff(a, a, k, beta, D, q0, R) + 1e-12, "P1 deviation gain <= 0")
        else:
            g.check(a == 0.0, "P1 collapse a*=0 when B <= R/4")
            g.check(th.p1_foc_sym(0.0, k, beta, D, q0, R) <= 1e-12,
                    "P1 derivative at 0 non-positive when collapsed")
        ao = th.p1_audit_soc(k, D, q0)
        res_w = optimize.minimize_scalar(
            lambda x: -th.p1_welfare(x, x, k, D, q0, R), bounds=(0.0, 1.0),
            method="bounded", options={"xatol": 1e-11})
        g.check(abs(res_w.x - ao) < 1e-4 or (ao == 1.0 and res_w.x > 0.999),
                "P1 numeric social optimum %.6g vs %.6g" % (res_w.x, ao))
        if H <= k:
            wl = k * (ao - a) ** 2
            g.check(abs(wl - (th.p1_welfare(ao, ao, k, D, q0, R)
                              - th.p1_welfare(a, a, k, D, q0, R))) < 1e-8,
                    "P1 welfare loss identity %s" % ((k, beta, D, q0, R),))
            g.check(abs(th.p1_welfare_loss(k, beta, D, q0, R) - wl) < 1e-12,
                    "P1 p1_welfare_loss formula")
            g.check(wl >= -1e-12, "P1 welfare loss non-negative")
            if B > R / 4.0:
                gp = ((2.0 - beta) * H - k + math.sqrt((k - beta * H) ** 2 + k * R)) / (2.0 * k)
                g.check(abs(gp - (ao - a)) < 1e-10, "P1 gap closed form")
    # collapse boundary both sides (R) and the H boundary
    for (k, beta, D, q0) in ((50.0, 0.5, 3000.0, 0.01), (80.0, 0.3, 4000.0, 0.01)):
        Rc = th.p1_collapse_R(beta, D, q0)
        g.check(th.p1_audit_star(k, beta, D, q0, Rc) == 0.0, "P1 a*=0 at R_c")
        g.check(th.p1_audit_star(k, beta, D, q0, Rc * (1.0 - 1e-6)) > 0.0,
                "P1 a*>0 just below R_c")
        g.check(th.p1_audit_star(k, beta, D, q0, Rc * 1.001) == 0.0, "P1 a*=0 above R_c")
        Hc = th.p1_collapse_H(k, beta, Rc)
        g.check(abs(Hc - D * q0) < 1e-12, "P1 H_col = R/(4 beta)")
        Dc = Rc / (4.0 * beta * q0)
        g.check(th.p1_audit_star(k, beta, Dc * 0.999, q0, Rc) == 0.0,
                "P1 collapsed just below H_col")
        g.check(th.p1_audit_star(k, beta, Dc * 1.001, q0, Rc) > 0.0,
                "P1 interior just above H_col")
    return g


def g1_statics() -> Group:
    g = Group("g1_statics")
    check_param_signs(g, lambda x: th.p1_audit_star(*x), [50.0, 0.5, 3000.0, 0.01, 10.0],
                      ["k", "beta", "D", "q0", "R"],
                      {"k": -1, "beta": 1, "D": 1, "q0": 1, "R": -1}, tag="a_star")
    check_param_signs(g, lambda x: th.p1_audit_soc(*x), [50.0, 3000.0, 0.01],
                      ["k", "D", "q0"], {"k": -1, "D": 1, "q0": 1}, tag="a_opt")
    check_param_signs(g, lambda x: th.p1_gap(50.0, x[0], x[1], x[2], x[3]),
                      [0.5, 3000.0, 0.01, 10.0], ["beta", "D", "q0", "R"],
                      {"beta": -1, "D": 1, "q0": 1, "R": 1}, tag="gap")
    return g


# ===========================================================================
# P2 — repeated competition and the shared-standard threshold
# ===========================================================================
P2_SETS = [(100.0, 6.0, 0.25, 10.0, 20.0, 0.8), (100.0, 4.0, 0.25, 10.0, 20.0, 0.5),
           (100.0, 7.0, 0.25, 10.0, 20.0, 0.95), (100.0, 3.0, 0.15, 10.0, 20.0, 0.7),
           (100.0, 6.0, 0.35, 10.0, 20.0, 0.8), (100.0, 6.0, 0.25, 15.0, 20.0, 0.8),
           (100.0, 5.5, 0.4, 6.0, 12.0, 0.9)]


def g2_repeat_routes() -> Group:
    g = Group("g2_repeat_routes")
    for (V, c, p, L, F, delta) in P2_SETS:
        g.check(p * L < c < p * (L + F), "P2 set inside the PD region")
        ds = th.p2_delta_star(c, p, L, F)
        g.check(0.0 < ds < 1.0, "P2 delta* in (0,1)")
        g.check(abs(th.p2_surplus(ds, c, p, L, F)) < 1e-12, "P2 surplus zero at delta*")
        root = bisect(lambda d: th.p2_surplus(d, c, p, L, F), 1e-12, 1.0 - 1e-12)
        g.check(abs(root - ds) < 1e-8, "P2 bisection delta* %.12g vs %.12g" % (root, ds),
                root - ds)
        for de, d in both_sides(lambda e: ds + e, eps=1e-4):
            s = th.p2_surplus(d, c, p, L, F)
            g.check((s > 0.0) == (de > 0), "P2 surplus sign flips across delta* de=%g" % de)
        g.check(abs(th.p2_dev_gain(c, p, L) + th.p2_coop_gain(c, p, L, F) - p * F) < 1e-12,
                "P2 dev_gain + coop_gain = p F")
        u = th.p2_payoffs(V, c, p, L, F)
        g.check(abs((u["CA"] - u["AA"]) - th.p2_dev_gain(c, p, L)) < 1e-12, "P2 u_CA - u_AA")
        g.check(abs((u["AA"] - u["CC"]) - th.p2_coop_gain(c, p, L, F)) < 1e-12,
                "P2 u_AA - u_CC")
        g.check(abs(u["AC"] - (V - c - p * F)) < 1e-12, "P2 u_AC")
        # stage-game NE: both-cut is a NE iff p L <= c; both-audit iff p L >= c
        g.check(u["CA"] > u["AA"], "P2 cutting beats auditing in the PD region")
        g.check(u["AA"] > u["CC"], "P2 both-audit Pareto dominates both-cut")
        # policy thresholds at delta: both sides
        for name, val, f in (
                ("p_min", th.p2_p_min(c, L, F, delta),
                 lambda v: th.p2_surplus(delta, c, v, L, F)),
                ("F_min", th.p2_F_min(c, p, L, delta),
                 lambda v: th.p2_surplus(delta, c, p, L, v)),
                ("L_min", th.p2_L_min(c, p, F, delta),
                 lambda v: th.p2_surplus(delta, c, p, v, F)),
                ("c_max", th.p2_c_max(p, L, F, delta),
                 lambda v: th.p2_surplus(delta, v, p, L, F))):
            g.check(abs(f(val)) < 1e-12, "P2 %s gives zero surplus" % name)
            for de, v in both_sides(lambda e: val * (1.0 + e), eps=1e-5):
                s_ = f(v)
                exp_positive = de > 0 if name != "c_max" else de < 0
                g.check((s_ > 0) == exp_positive, "P2 %s sign flip de=%g" % (name, de))
    # boundaries c = p L and c = p (L + F)
    p, L, F = 0.25, 10.0, 20.0
    for de, c in both_sides(lambda e: p * L + e, eps=1e-4):
        g.check((th.p2_delta_star(c, p, L, F) > 0) == (de > 0), "P2 delta* sign at c = p L")
    for de, c in both_sides(lambda e: p * (L + F) + e, eps=1e-4):
        g.check((th.p2_delta_star(c, p, L, F) < 1) == (de < 0), "P2 delta* = 1 boundary")
    g.check(th.p2_region(2.0, p, L, F) == "autonomous", "P2 autonomous region")
    g.check(th.p2_region(6.0, p, L, F) == "pd", "P2 PD region")
    g.check(th.p2_region(9.0, p, L, F) == "no_discount", "P2 no-discount region")
    return g


def g2_statics() -> Group:
    g = Group("g2_statics")
    base = [6.0, 0.25, 10.0, 20.0]
    check_param_signs(g, lambda x: th.p2_delta_star(*x), base, ["c", "p", "L", "F"],
                      {"c": 1, "p": -1, "L": -1, "F": -1}, tag="delta_star")
    check_param_signs(g, lambda x: th.p2_p_min(*x), [6.0, 10.0, 20.0, 0.8],
                      ["c", "L", "F", "delta"], {"c": 1, "L": -1, "F": -1, "delta": -1},
                      tag="p_min")
    check_param_signs(g, lambda x: th.p2_F_min(*x), [6.0, 0.25, 10.0, 0.8],
                      ["c", "p", "L", "delta"], {"c": 1, "p": -1, "L": -1, "delta": -1},
                      tag="F_min")
    check_param_signs(g, lambda x: th.p2_c_max(*x), [0.25, 10.0, 20.0, 0.8],
                      ["p", "L", "F", "delta"], {"p": 1, "L": 1, "F": 1, "delta": 1},
                      tag="c_max")
    check_param_signs(g, lambda x: th.p2_L_min(*x), [6.0, 0.25, 20.0, 0.8],
                      ["c", "p", "F", "delta"], {"c": 1, "p": -1, "F": -1, "delta": -1},
                      tag="L_min")
    return g


# ===========================================================================
# P3 — regulatory instruments
# ===========================================================================
P3_SETS = [(60.0, 100.0, 0.4, 0.8, 2.0, 8.0, 0.2, 0.15, 0.5, 10.0, 0.4),
           (35.0, 100.0, 0.4, 0.8, 2.0, 8.0, 0.2, 0.15, 0.5, 10.0, 0.4),
           (85.0, 100.0, 0.4, 0.8, 2.0, 8.0, 0.2, 0.15, 0.5, 10.0, 0.4),
           (20.0, 100.0, 0.4, 0.8, 2.0, 8.0, 0.2, 0.15, 0.5, 10.0, 0.4),
           (40.0, 80.0, 0.5, 0.6, 1.5, 12.0, 0.3, 0.2, 0.6, 14.0, 0.5)]


def _p3_private_audit(z: str, H, k, beta, mbar, c_s, lam, c_T) -> float:
    """Numeric audit level of instrument z by bounded minimisation of the private cost."""
    if z == "N":
        f = lambda a: beta * H * (1.0 - a) + 0.5 * k * a * a
    elif z == "S":
        f = lambda a: (beta * H + c_s) * (1.0 - a) + 0.5 * k * a * a
    elif z == "I":
        f = lambda a: (1.0 + lam) * H * (1.0 - a) + 0.5 * k * a * a
    elif z == "T":
        f = lambda a: (beta * H + c_T) * (1.0 - a) + 0.5 * k * a * a
    else:
        f = lambda a: H * (1.0 - a) + 0.5 * k * a * a
    res = optimize.minimize_scalar(f, bounds=(0.0, 1.0), method="bounded",
                                   options={"xatol": 1e-11})
    return float(res.x)


def g3_instrument_routes() -> Group:
    g = Group("g3_instrument_routes")
    for (H, k, beta, mbar, A_M, c_s, A_S, lam, A_I, c_T, A_T) in P3_SETS:
        g.check(H <= k, "P3 set has interior social optimum H <= k")
        ao = th.p3_a_opt(H, k)
        g.check(abs(ao - H / k) < 1e-15, "P3 a_opt = H/k")
        # numeric audits
        g.check(abs(_p3_private_audit("N", H, k, beta, mbar, c_s, lam, c_T)
                    - th.p3_a_none(H, k, beta)) < 1e-6, "P3 numeric a_N")
        g.check(abs(_p3_private_audit("S", H, k, beta, mbar, c_s, lam, c_T)
                    - th.p3_a_sanction(H, k, beta, c_s)) < 1e-6, "P3 numeric a_S")
        g.check(abs(_p3_private_audit("I", H, k, beta, mbar, c_s, lam, c_T)
                    - th.p3_a_insurance(H, k, lam)) < 1e-6, "P3 numeric a_I")
        g.check(abs(_p3_private_audit("T", H, k, beta, mbar, c_s, lam, c_T)
                    - th.p3_a_public_audit(H, k, beta, c_T)) < 1e-6, "P3 numeric a_T")
        # mandate: a_M = max(a_N, min(a_opt, mbar))
        exp_aM = max(th.p3_a_none(H, k, beta), min(ao, mbar))
        g.check(abs(th.p3_a_mandate(H, k, beta, mbar) - exp_aM) < 1e-15, "P3 a_M rule")
        costs = th.p3_costs(H, k, beta, mbar, A_M, c_s, A_S, lam, A_I, c_T, A_T)
        Jopt = th.p3_J_opt(H, k)
        # definition of J^o
        g.check(abs(Jopt - (H * (1.0 - ao) + 0.5 * k * ao * ao)) < 1e-12, "P3 J_opt def")
        # distortion identities (interior regimes)
        g.check(abs((costs["N"] - Jopt) - th.p3_dist_none(H, k, beta)) < 1e-10,
                "P3 no-instrument distortion")
        g.check(abs((costs["M"] - Jopt) - (th.p3_dist_mandate(H, k, mbar) + A_M)) < 1e-10,
                "P3 mandate distortion")
        if th.p3_a_sanction(H, k, beta, c_s) < 1.0:
            g.check(abs((costs["S"] - Jopt) - (th.p3_dist_sanction(H, k, beta, c_s) + A_S))
                    < 1e-10, "P3 sanction distortion")
        if th.p3_a_insurance(H, k, lam) < 1.0:
            g.check(abs((costs["I"] - Jopt) - (th.p3_dist_insurance(H, k, lam) + A_I))
                    < 1e-10, "P3 insurance distortion")
        if th.p3_a_public_audit(H, k, beta, c_T) < 1.0:
            g.check(abs((costs["T"] - Jopt) - (th.p3_dist_public_audit(H, k, beta, c_T)
                                                + A_T)) < 1e-10, "P3 public-audit distortion")
        # choice = argmin
        order = ("N", "S", "T", "M", "I")
        best = min(order, key=lambda z: (costs[z], order.index(z)))
        g.check(th.p3_choice(H, k, beta, mbar, A_M, c_s, A_S, lam, A_I, c_T, A_T) == best,
                "P3 choice argmin")
    # instrument switch thresholds at the baseline P3 parameter set
    H, k, beta, mbar, A_M, c_s, A_S, lam, A_I, c_T, A_T = P3_SETS[0]
    J = lambda h: th.p3_costs(h, k, beta, mbar, A_M, c_s, A_S, lam, A_I, c_T, A_T)
    HN = th.p3_H_NS(k, beta, c_s, A_S)
    HS = th.p3_H_ST(k, beta, c_s, c_T, A_S, A_T)
    HT = th.p3_H_TM(k, beta, c_T, A_M, A_T)
    HM = th.p3_H_MI(k, mbar, lam, A_M, A_I)
    g.check(abs(J(HN)["N"] - J(HN)["S"]) < 1e-9, "P3 H_NS equality")
    g.check(abs(J(HS)["S"] - J(HS)["T"]) < 1e-9, "P3 H_ST equality")
    g.check(abs(J(HT)["T"] - J(HT)["M"]) < 1e-9, "P3 H_TM equality")
    g.check(abs(J(HM)["M"] - J(HM)["I"]) < 1e-9, "P3 H_MI equality")
    g.check(HN < HS < HT < HM, "P3 threshold order NS < ST < TM < MI")
    for nm, thr, z1, z2 in (("NS", HN, "N", "S"), ("ST", HS, "S", "T"),
                            ("TM", HT, "T", "M"), ("MI", HM, "M", "I")):
        for de, h in both_sides(lambda e: thr * (1.0 + e), eps=1e-4):
            diff = J(h)[z1] - J(h)[z2]
            g.check((diff < 0) == (de < 0), "P3 switch %s sign flip de=%g" % (nm, de))
    # bisection roots of J_z1 = J_z2 equal the closed forms
    for nm, thr, z1, z2, lo, hi in (("NS", HN, "N", "S", 5.0, 20.0),
                                    ("ST", HS, "S", "T", 20.0, 45.0),
                                    ("TM", HT, "T", "M", 35.0, 60.0),
                                    ("MI", HM, "M", "I", 80.5, 95.0)):
        root = bisect(lambda h: J(h)[z1] - J(h)[z2], lo, hi)
        g.check(abs(root - thr) < 1e-7, "P3 bisection %s %.10g vs %.10g" % (nm, root, thr),
                root - thr)
    # mandate ceiling boundary H = k mbar both sides
    for de, h in both_sides(lambda e: k * mbar + e, eps=1e-3):
        dm = th.p3_dist_mandate(h, k, mbar)
        g.check((dm > 0) == (de > 0), "P3 mandate ceiling boundary de=%g" % de)
    # mandate branch: H_TM is the root on D_M = 0 and is valid only when H_TM <= k mbar
    g.check(HT <= k * mbar, "P3 H_TM lies on the mandate branch D_M = 0")
    g.check(th.p3_dist_mandate(HT, k, mbar) == 0.0, "P3 D_M = 0 at H_TM")
    # the ceiling-branch crossing of J_T and J_M lies above k where a_I = 1 and I is cheapest
    def f_tm_ceiling(h):
        c = J(h)
        return c["T"] - c["M"]
    g.check(f_tm_ceiling(k * mbar) > 0.0, "P3 J_T > J_M just above the mandate ceiling")
    g.check(f_tm_ceiling(2.6 * k) < 0.0, "P3 J_T < J_M well above k")
    root2 = bisect(f_tm_ceiling, k * mbar, 2.6 * k)
    g.check(abs(J(root2)["T"] - J(root2)["M"]) < 1e-6, "P3 second T/M crossing")
    g.check(root2 > k, "P3 second T/M crossing lies above k (H = 170.7 at the baseline)")
    g.check(J(root2)["I"] < J(root2)["T"], "P3 insurance cheapest at the second T/M crossing")
    # sanction distortion V-shape minimum at H = c_s/(1 - beta)
    hmin = c_s / (1.0 - beta)
    g.check(abs(th.p3_dist_sanction(hmin, k, beta, c_s)) < 1e-15, "P3 D_S min at c_s/(1-beta)")
    for de, h in both_sides(lambda e: hmin + e, eps=1e-3):
        d1 = th.p3_dist_sanction(h, k, beta, c_s)
        g.check(d1 > 0.0, "P3 D_S positive around its zero")
    return g


def g3_statics() -> Group:
    g = Group("g3_statics")
    # H_TM(k, beta, c_T, A_M, A_T)
    check_param_signs(g, lambda x: th.p3_H_TM(*x), [100.0, 0.4, 10.0, 2.0, 0.4],
                      ["k", "beta", "c_T", "A_M", "A_T"],
                      {"k": 1, "beta": 1, "c_T": 1, "A_M": 1, "A_T": -1}, tag="H_TM")
    check_param_signs(g, lambda x: th.p3_H_NS(*x), [100.0, 0.4, 8.0, 0.2],
                      ["k", "beta", "c_s", "A_S"], {"k": 1, "beta": 1, "c_s": 1, "A_S": 1},
                      tag="H_NS")
    check_param_signs(g, lambda x: th.p3_H_ST(*x),
                      [100.0, 0.4, 8.0, 10.0, 0.2, 0.4],
                      ["k", "beta", "c_s", "c_T", "A_S", "A_T"],
                      {"k": 1, "beta": 1, "c_s": 1, "c_T": -1, "A_S": -1, "A_T": 1},
                      tag="H_ST")
    check_param_signs(g, lambda x: th.p3_H_MI(*x), [100.0, 0.8, 0.15, 2.0, 0.5],
                      ["k", "mbar", "lam", "A_M", "A_I"],
                      {"k": 1, "mbar": 1, "lam": 1, "A_M": -1, "A_I": 1}, tag="H_MI")
    check_param_signs(g, lambda x: th.p3_dist_sanction(x[0], x[3], x[1], x[2]),
                      [60.0, 0.4, 8.0, 100.0], ["H", "beta", "c_s", "k"],
                      {"H": 1, "beta": -1, "c_s": -1, "k": -1}, tag="D_S")
    check_param_signs(g, lambda x: th.p3_H_MI(x[0], x[1], x[2], x[3], x[4]),
                      [100.0, 0.8, 0.15, 2.0, 0.5],
                      ["k", "mbar", "lam", "A_M", "A_I"],
                      {"k": 1, "mbar": 1, "lam": 1, "A_M": -1, "A_I": 1}, tag="H_MI_2")
    return g


# ===========================================================================
# P4(a) — N asymmetric firms
# ===========================================================================
P4A_SETS = [((0.40, 0.25, 0.15, 0.12, 0.08), (80.0, 100.0, 100.0, 100.0, 100.0), 0.4,
             5000.0, 0.01),
            ((0.6, 0.1, 0.1, 0.1, 0.1), (80.0, 100.0, 100.0, 100.0, 100.0), 0.4,
             5000.0, 0.01),
            ((0.2, 0.2, 0.2, 0.2, 0.2), (80.0, 100.0, 100.0, 100.0, 100.0), 0.8,
             5000.0, 0.01),
            ((0.30, 0.25, 0.20, 0.15, 0.10), (100.0, 100.0, 100.0, 100.0, 100.0), 0.4,
             5000.0, 0.02),
            # saturation corner (audit m-2): H_1/k_1 = 1.1 > 1, firm 2 interior at 0.9462
            ((0.55, 0.44, 0.004, 0.003, 0.003), (50.0, 46.5, 100.0, 100.0, 100.0), 0.4,
             5000.0, 0.02)]


def g4a_asym_routes() -> Group:
    g = Group("g4a_asym_routes")
    for shares, kfleet, beta, D, q0 in P4A_SETS:
        g.check(abs(sum(shares) - 1.0) < 1e-12, "P4a shares sum to one")
        interior_all = True
        for i, (s_i, k_i) in enumerate(zip(shares, kfleet)):
            H_i = th.p4_harm(D, q0, s_i)
            g.check(abs(H_i - D * q0 * s_i) < 1e-15, "P4a H_i def")
            # numeric private optimum of beta H_i (1 - a) + (k_i/2) a^2 on [0,1]
            res = optimize.minimize_scalar(
                lambda a: beta * H_i * (1.0 - a) + 0.5 * k_i * a * a,
                bounds=(0.0, 1.0), method="bounded", options={"xatol": 1e-11})
            aN = th.p4_audit_N(s_i, k_i, beta, D, q0)
            g.check(abs(res.x - aN) < 1e-6, "P4a numeric a_N firm %d" % i)
            g.check(abs(k_i * aN - beta * H_i) < 1e-9 if aN < 1.0 else aN == 1.0,
                    "P4a FOC k_i a_i = beta H_i")
            ao = th.p4_audit_opt(s_i, k_i, D, q0)
            g.check(abs(ao - min(1.0, H_i / k_i)) < 1e-15, "P4a a_opt def")
            gap = th.p4_gap(s_i, k_i, beta, D, q0)
            g.check(abs(gap - (ao - aN)) < 1e-15, "P4a gap = a_opt - a_N firm %d" % i)
            closed = (1.0 - beta) * H_i / k_i
            if ao < 1.0 and aN < 1.0:
                g.check(abs(gap - closed) < 1e-12, "P4a interior gap formula firm %d" % i)
            else:
                # outside the interior regime the closed form overstates the gap strictly
                interior_all = False
                g.check(gap < closed - 1e-12,
                        "P4a saturated gap below the closed form firm %d" % i)
                exp_corner = 1.0 - min(1.0, beta * H_i / k_i)
                g.check(abs(gap - exp_corner) < 1e-12,
                        "P4a corner gap identity firm %d" % i)
            g.check(ao >= aN - 1e-15, "P4a gap non-negative")
        gaps = [th.p4_gap(s, kf, beta, D, q0) for s, kf in zip(shares, kfleet)]
        g.check(abs(th.p4_total_gap(shares, kfleet, beta, D, q0)
                    - sum(s * gp for s, gp in zip(shares, gaps))) < 1e-15,
                "P4a total gap identity")
        g.check(th.p4_audit_N(shares[0], kfleet[0], beta, D, q0)
                >= max(th.p4_audit_N(s, kf, beta, D, q0)
                       for s, kf in zip(shares, kfleet)) - 1e-15,
                "P4a leader audits most at baseline shares and costs")
        if interior_all:
            # ratio identity and leader statement hold in the interior regime only
            r = th.p4_ratio(0, 4, shares, kfleet, beta, D, q0)
            g.check(abs(r - th.p4_audit_N(shares[0], kfleet[0], beta, D, q0)
                        / th.p4_audit_N(shares[4], kfleet[4], beta, D, q0)) < 1e-9,
                    "P4a ratio identity (interior)")
            g.check(gaps[0] >= max(gaps) - 1e-15,
                    "P4a leader carries the largest absolute gap (interior)")
        else:
            # witness: outside the interior regime a follower can have the larger gap
            g.check(any(gaps[j] > gaps[0] + 1e-12 for j in range(1, len(gaps))),
                    "P4a outside the interior the leader gap need not be the largest")
    return g


def g4a_statics() -> Group:
    g = Group("g4a_statics")
    check_param_signs(g, lambda x: th.p4_audit_N(*x), [0.4, 80.0, 0.4, 5000.0, 0.01],
                      ["s", "k", "beta", "D", "q0"],
                      {"s": 1, "k": -1, "beta": 1, "D": 1, "q0": 1}, tag="a_N")
    check_param_signs(g, lambda x: th.p4_audit_opt(*x), [0.4, 80.0, 5000.0, 0.01],
                      ["s", "k", "D", "q0"], {"s": 1, "k": -1, "D": 1, "q0": 1},
                      tag="a_opt")
    return g


# ===========================================================================
# P4(b) — KKT water-filling
# ===========================================================================
H0 = [20.0, 12.5, 7.5, 6.0, 4.0]
KF0 = [80.0, 100.0, 100.0, 100.0, 100.0]
P4B_SETS = [(H0, KF0, 0.4, 30.0, 1.0, 3.0), (H0, KF0, 0.4, 30.0, 1.0, 1.0),
            (H0, KF0, 0.4, 30.0, 1.0, 2.0), (H0, KF0, 0.4, 30.0, 1.0, 5.0),
            (H0, KF0, 0.4, 15.0, 1.0, 3.0), (H0, KF0, 0.4, 30.0, 0.5, 3.0),
            (H0, KF0, 0.4, 30.0, 2.0, 3.0),
            ([20.0, 12.5, 7.5, 6.0, 4.0], [50.0, 100.0, 100.0, 100.0, 100.0], 0.4,
             30.0, 1.0, 3.0)]


def g4b_kkt_routes() -> Group:
    g = Group("g4b_kkt_routes")
    for H, kfleet, beta, S, gamma, B in P4B_SETS:
        xs = [th.p4b_x(h, k, S, gamma) for h, k in zip(H, kfleet)]
        mu = th.p4b_mu(xs, gamma, B)
        muc = th.p4b_mu_closed(xs, gamma, B)
        g.check(abs(mu - muc) < 1e-8 * max(1.0, mu), "P4b mu closed form %.10g vs %.10g"
                % (muc, mu), mu - muc)
        e = [th.p4b_effort(x, mu, gamma) for x in xs]
        p = [th.p4b_p(x, mu) for x in xs]
        g.check(abs(sum(e) - B) < 1e-8, "P4b budget exhausted", sum(e) - B)
        for i in range(len(H)):
            g.check(e[i] >= -1e-15 and p[i] >= -1e-15, "P4b e, p non-negative")
            g.check(abs(p[i] - (1.0 - math.exp(-gamma * e[i]))) < 1e-12,
                    "P4b p = 1 - e^{-gamma e}")
            # KKT stationarity for the active firms, inequality for the inactive
            if xs[i] > mu:
                grad = gamma * S * H[i] * math.exp(-gamma * e[i]) / kfleet[i]
                g.check(abs(grad - mu) < 1e-8 * max(1.0, mu), "P4b KKT stationarity firm %d" % i,
                        grad - mu)
                g.check(p[i] > 0.0, "P4b active firm has p > 0")
            else:
                g.check(xs[i] <= mu * (1.0 + 1e-12), "P4b inactive firm x <= mu")
                g.check(p[i] == 0.0 and e[i] == 0.0, "P4b inactive firm p = e = 0")
        # independent numerical KKT solve (SLSQP): max sum H_i S p_i(e)/k_i s.t. sum e <= B
        def neg_benefit(ev):
            return -sum(H[i] * S * (1.0 - math.exp(-gamma * ev[i])) / kfleet[i]
                        for i in range(len(H)))
        def jac(ev):
            return np.array([-gamma * S * H[i] * math.exp(-gamma * ev[i]) / kfleet[i]
                             for i in range(len(H))])
        res = optimize.minimize(neg_benefit, np.full(len(H), B / len(H)), jac=jac,
                                bounds=[(0.0, None)] * len(H),
                                constraints=[{"type": "ineq",
                                              "fun": lambda ev: B - np.sum(ev)}],
                                method="SLSQP", options={"ftol": 1e-12, "maxiter": 500})
        g.check(res.success, "P4b SLSQP success")
        g.check(max(abs(res.x[i] - e[i]) for i in range(len(H))) < 1e-5,
                "P4b SLSQP effort matches closed form")
        # compliance and prevented harm definitions
        for i in range(len(H)):
            a_i = th.p4b_compliance(H[i], kfleet[i], beta, S, p[i])
            g.check(a_i <= 1.0 and a_i >= 0.0, "P4b compliance in [0,1]")
        g.check(abs(th.p4b_prevented(xs, mu, gamma, H, kfleet, S)
                    - sum(H[i] * S * p[i] / kfleet[i] for i in range(len(H)))) < 1e-10,
                "P4b prevented harm definition")
    # active-set boundary both sides: scale firm 5's harm around x_5 = mu(baseline)
    H, kfleet, beta, S, gamma, B = P4B_SETS[0]
    xs = [th.p4b_x(h, k, S, gamma) for h, k in zip(H, kfleet)]
    mu0 = th.p4b_mu(xs, gamma, B)
    k5 = kfleet[4]
    x5_eq = mu0
    H5_eq = x5_eq * k5 / (gamma * S)
    for de, h5 in both_sides(lambda e: H5_eq * (1.0 + e), eps=1e-3):
        H2 = H[:4] + [h5]
        x2 = [th.p4b_x(h, k, S, gamma) for h, k in zip(H2, kfleet)]
        mu2 = th.p4b_mu(x2, gamma, B)
        p5 = th.p4b_p(x2[4], mu2)
        g.check((p5 > 0.0) == (de > 0), "P4b active-set boundary de=%g" % de)
    # single active firm (|A| = 1, audit m-5): p = 1 - e^{-gamma B} and e = B regardless of H_i, k_i
    xs1 = [7.5, 3.75, 2.25, 1.8, 1.2]
    mu1 = th.p4b_mu(xs1, 1.0, 0.05)
    g.check(th.p4b_active(xs1, mu1) == [0], "P4b |A| = 1 single active firm")
    p_one = th.p4b_p(xs1[0], mu1)
    g.check(abs(p_one - (1.0 - math.exp(-0.05))) < 1e-10, "P4b |A| = 1 p = 1 - e^{-gamma B}")
    g.check(abs(th.p4b_effort(xs1[0], mu1, 1.0) - 0.05) < 1e-10, "P4b |A| = 1 e = B")
    xs1_double = [2.0 * x for x in xs1]
    mu1b = th.p4b_mu(xs1_double, 1.0, 0.05)
    g.check(abs(th.p4b_p(xs1_double[0], mu1b) - p_one) < 1e-10,
            "P4b |A| = 1 p independent of H_i")
    return g


def g4b_statics() -> Group:
    g = Group("g4b_statics")

    def p(top: int):
        def f(x):
            H = [x[0], 12.5, 7.5, 6.0, 4.0]
            kf = [x[2], 100.0, 100.0, 100.0, 100.0]
            xs = [th.p4b_x(h, k, x[1], x[3]) for h, k in zip(H, kf)]
            mu = th.p4b_mu(xs, x[1], x[4])
            return th.p4b_p(xs[top], mu)
        return f

    # firm 0 (top) p in (H_0, S, gamma, B, k_0): note the ordering used below
    x0 = [20.0, 1.0, 80.0, 30.0, 3.0]
    names = ["H0", "gamma", "k0", "S", "B"]
    check_param_signs(g, p(0), x0, names,
                      {"H0": 1, "gamma": 1, "k0": -1, "S": 0, "B": 1}, tag="p_top")
    # firm 3 (bottom active at baseline): another firm's H_0 raises the water level,
    # so its p falls; gamma and B still raise it; S is irrelevant in the interior.
    check_param_signs(g, p(3), x0, names,
                      {"H0": -1, "gamma": 1, "k0": 1, "S": 0, "B": 1}, tag="p_bottom")

    def e_top(x):
        H = [x[0], 12.5, 7.5, 6.0, 4.0]
        kf = [x[2], 100.0, 100.0, 100.0, 100.0]
        xs = [th.p4b_x(h, k, x[1], x[3]) for h, k in zip(H, kf)]
        mu = th.p4b_mu(xs, x[1], x[4])
        return th.p4b_effort(xs[0], mu, x[1])

    check_param_signs(g, e_top, x0, names,
                      {"H0": 1, "gamma": -1, "k0": -1, "S": 0, "B": 1}, tag="e_top")
    return g


# ===========================================================================
# P5 — noisy audits and safety-washing
# ===========================================================================
P5_BASE = [32.0, 2.0, 0.5, 1000.0, 0.01, 0.06, 0.7, 0.1, 40.0, 20.0, 10.0, 30.0]
P5_NAMES = ["c", "cw", "beta", "D", "qH", "qL", "theta", "alpha", "S", "F", "A", "CF"]
P5_SETS = [P5_BASE,
           [40.0, 2.0, 0.5, 1000.0, 0.01, 0.06, 0.7, 0.1, 40.0, 20.0, 10.0, 30.0],
           [28.0, 2.0, 0.5, 1000.0, 0.01, 0.06, 0.7, 0.1, 40.0, 20.0, 10.0, 30.0],
           [36.0, 2.0, 0.6, 1200.0, 0.01, 0.05, 0.5, 0.15, 50.0, 25.0, 8.0, 25.0],
           [30.0, 2.0, 0.5, 1500.0, 0.01, 0.03, 0.8, 0.1, 35.0, 30.0, 7.0, 20.0]]


def g5_wash_routes() -> Group:
    g = Group("g5_wash_routes")
    for x in P5_SETS:
        c, cw, beta, D, qH, qL, theta, alpha, S, F, A, CF = x
        G = th.p5_G(c, cw, beta, D, qH, qL)
        T = th.p5_T(theta, S, G, alpha, F)
        qs = th.p5_qstar(c, cw, beta, D, qH, qL, theta, alpha, S, F)
        xs = th.p5_xstar(theta, D, qH, qL, A, alpha, CF)
        g.check(G > 0.0 and T > 0.0 and qs < 1.0, "P5 set in the interior separating regime")
        g.check(abs(th.p5_gap(qs, c, cw, beta, D, qH, qL, theta, alpha, S, F)) < 1e-12,
                "P5 indifference at q*")
        root = bisect(lambda q: th.p5_gap(q, c, cw, beta, D, qH, qL, theta, alpha, S, F),
                      0.0, 1.0)
        g.check(abs(root - qs) < 1e-8, "P5 bisection q* %.12g vs %.12g" % (root, qs),
                root - qs)
        g.check(abs(th.p5_cost_comply(qs, c, beta, D, qH, alpha, F)
                    - th.p5_cost_wash(qs, c, cw, beta, D, qH, qL, theta, S)) < 1e-10,
                "P5 cost_comply = cost_wash at q*")
        for de, q in both_sides(lambda e: qs + e, eps=1e-4):
            g.check((th.p5_gap(q, c, cw, beta, D, qH, qL, theta, alpha, S, F) > 0) == (de > 0),
                     "P5 compliance best response flips across q*")
        # x*: dJ/dq = 0
        dJ = (th.p5_J_mixed(1e-6, xs, A, D, qH, qL, theta, alpha, CF)
              - th.p5_J_mixed(0.0, xs, A, D, qH, qL, theta, alpha, CF)) / 1e-6
        g.check(abs(dJ) < 1e-6, "P5 regulator indifference dJ/dq = 0 at x*", dJ)
        dJb = (th.p5_J_mixed(0.5 + 1e-6, xs, A, D, qH, qL, theta, alpha, CF)
               - th.p5_J_mixed(0.5, xs, A, D, qH, qL, theta, alpha, CF)) / 1e-6
        g.check(abs(dJb) < 2e-6, "P5 dJ/dq independent of q at x*")
        g.check(abs(dJb - dJ) < 2e-6, "P5 dJ/dq constant in q")
        # both sides of the mixed-equilibrium boundary theta Delta D = A
        dD = th.p5_DeltaD(D, qH, qL)
        A_star = theta * dD
        for de, a_val in both_sides(lambda e: A_star * (1.0 + e), eps=1e-4):
            v = th.p5_xstar(theta, D, qH, qL, a_val, alpha, CF)
            g.check((v > 0.0) == (de < 0), "P5 x* activation boundary de=%g" % de)
        # enforcement boundary: q*(A + alpha C_F) = Delta D, solved in A and sampled both sides
        def emargin(a_val):
            return th.p5_enforce_margin(c, cw, beta, D, qH, qL, theta, alpha, S, F,
                                        a_val, CF)
        A_e = dD / qs - alpha * CF
        g.check(abs(emargin(A_e)) < 1e-10, "P5 enforcement boundary emargin(A_e) = 0",
                emargin(A_e))
        for de, a_val in both_sides(lambda e: A_e * (1.0 + e), eps=1e-4):
            em = emargin(a_val)
            g.check((em > 0.0) == (de < 0), "P5 enforcement boundary sign flip de=%g" % de)
        lhs_commit = (th.p5_J_mixed(qs, 1.0, A, D, qH, qL, theta, alpha, CF)
                      - th.p5_J_mixed(0.0, 0.0, A, D, qH, qL, theta, alpha, CF))
        g.check(abs(lhs_commit - (qs * (A + alpha * CF) - dD)) < 1e-9,
                "P5 commitment comparison identity")
        g.check(abs(lhs_commit + emargin(A)) < 1e-9,
                "P5 enforcement margin = -(J(q*,1) - J(0,0))")
        # G = 0 boundary in c: c = cw + B
        c_star = cw + th.p5_B(beta, D, qH, qL)
        # G <= 0 and T >= 0: compliance weakly dominant for every q (audit m-3)
        G0 = th.p5_G(c_star, cw, beta, D, qH, qL)
        T0 = th.p5_T(theta, S, G0, alpha, F)
        g.check(abs(G0) < 1e-12 and T0 > 0.0, "P5 G = 0 point has T > 0")
        for qv in (0.0, 0.25, 0.5, 1.0):
            g.check(th.p5_gap(qv, c_star, cw, beta, D, qH, qL, theta, alpha, S, F) >= -1e-12,
                    "P5 G <= 0, T >= 0 compliance dominant q=%g" % qv)
        for de, c_val in both_sides(lambda e: c_star + e, eps=1e-4):
            qv = th.p5_qstar(c_val, cw, beta, D, qH, qL, theta, alpha, S, F)
            g.check((qv > 0.0) == (de > 0), "P5 G = 0 boundary de=%g" % de)
        # T = 0 boundary in theta: theta(S + G) = alpha F
        th_star = alpha * F / (S + th.p5_G(c_star + 5.0, cw, beta, D, qH, qL))
        for de, th_val in both_sides(lambda e: th_star + e, eps=1e-4):
            qv = th.p5_qstar(c_star + 5.0, cw, beta, D, qH, qL, th_val, alpha, S, F)
            g.check(math.isinf(qv) == (de < 0), "P5 T = 0 boundary de=%g" % de)
        # q* = 1 boundary: G = T in c (bisect)
        f1 = lambda c_val: th.p5_qstar(c_val, cw, beta, D, qH, qL, theta, alpha, S,
                                       F) - 1.0
        lo, hi = c_star + 1e-3, c_star + 200.0
        g.check(f1(lo) < 0.0, "P5 q* < 1 near G=0")
        if f1(hi) > 0.0:
            c_one = bisect(f1, lo, hi)
            for de, c_val in both_sides(lambda e: c_one + e, eps=1e-4):
                qv = th.p5_qstar(c_val, cw, beta, D, qH, qL, theta, alpha, S, F)
                g.check((qv < 1.0) == (de < 0), "P5 q* = 1 boundary de=%g" % de)
    # overlap G <= 0 with T < 0 (audit m-3): compliance only for q <= G/T = G/[theta(S+G)-alpha F]
    c, cw, beta, D, qH, qL, theta, alpha, S, F, A, CF = P5_BASE
    c_ov, th_ov, al_ov, F_ov = 26.9, 0.7, 0.5, 60.0
    G_ov = th.p5_G(c_ov, cw, beta, D, qH, qL)
    T_ov = th.p5_T(th_ov, S, G_ov, al_ov, F_ov)
    g.check(G_ov < 0.0 and T_ov < 0.0, "P5 overlap G <= 0 and T < 0 reached")
    g.check(th.p5_qstar(c_ov, cw, beta, D, qH, qL, th_ov, al_ov, S, F_ov) == 0.0,
            "P5 overlap q* is outside the p5_qstar scope (returns 0)")
    q_cross = G_ov / T_ov
    g.check(0.0 < q_cross < 1.0, "P5 overlap crossing inside (0,1)")
    g.check(th.p5_gap(0.0, c_ov, cw, beta, D, qH, qL, th_ov, al_ov, S, F_ov) > 0.0,
            "P5 overlap compliance cheaper at q = 0")
    g.check(th.p5_gap(1.0, c_ov, cw, beta, D, qH, qL, th_ov, al_ov, S, F_ov) < 0.0,
            "P5 overlap washing cheaper at q = 1")
    g.check(abs(th.p5_gap(q_cross, c_ov, cw, beta, D, qH, qL, th_ov, al_ov, S, F_ov))
            < 1e-12, "P5 overlap indifference at q = G/T")
    for de, qv in both_sides(lambda e: q_cross + e, eps=1e-4):
        gv = th.p5_gap(qv, c_ov, cw, beta, D, qH, qL, th_ov, al_ov, S, F_ov)
        g.check((gv > 0.0) == (de < 0), "P5 overlap boundary sign flip de=%g" % de)
    return g


def g5_statics() -> Group:
    g = Group("g5_statics")
    x0 = P5_BASE
    # q* = qstar(c, cw, beta, D, qH, qL, theta, alpha, S, F)
    check_param_signs(g, lambda x: th.p5_qstar(*x), x0[:10], P5_NAMES[:10],
                      {"c": 1, "cw": -1, "beta": -1, "D": -1, "qH": 1, "qL": -1,
                       "theta": -1, "alpha": 1, "S": -1, "F": 1}, tag="q_star")
    # x* = xstar(theta, D, qH, qL, A, alpha, CF)
    xx = [x0[6], x0[3], x0[4], x0[5], x0[10], x0[7], x0[11]]
    check_param_signs(g, lambda x: th.p5_xstar(*x), xx,
                      ["theta", "D", "qH", "qL", "A", "alpha", "CF"],
                      {"theta": 1, "D": 1, "qH": -1, "qL": 1, "A": -1, "alpha": -1,
                       "CF": -1}, tag="x_star")
    # also the interior regime of x* is where theta Delta D > A
    g.check(th.p5_xstar(x0[6], x0[3], x0[4], x0[5], x0[10], x0[7], x0[11]) > 0.0,
            "P5 baseline x* interior")
    return g


# ===========================================================================
# high-precision cross-check (mpmath, 60 digits)
# ===========================================================================
def g_high_precision() -> Group:
    import mpmath as mp
    g = Group("g_high_precision")
    mp.mp.dps = 60
    # P1 baseline k=50, beta=0.5, D=3000, q0=0.01, R=10
    k = mp.mpf(50); B = mp.mpf("0.5") * mp.mpf(3000) * mp.mpf("0.01"); R = mp.mpf(10)
    a = ((k + B) - mp.sqrt((k - B) ** 2 + k * R)) / (2 * k)
    g.check(abs(a - mp.mpf(th.p1_audit_star(50.0, 0.5, 3000.0, 0.01, 10.0))) < mp.mpf("1e-15"),
            "hp P1 a*")
    ao = mp.mpf(30) / mp.mpf(50)
    g.check(abs(ao - mp.mpf(th.p1_audit_soc(50.0, 3000.0, 0.01))) < mp.mpf("1e-15"), "hp a_opt")
    # P2 baseline delta* = (c - pL)/(pF)
    ds = (mp.mpf(6) - mp.mpf("0.25") * 10) / (mp.mpf("0.25") * 20)
    g.check(abs(ds - mp.mpf(th.p2_delta_star(6.0, 0.25, 10.0, 20.0))) < mp.mpf("1e-15"),
            "hp delta*")
    # P3 baseline thresholds
    hns = (2 * 100 * mp.mpf("0.2") + 64) / (2 * mp.mpf("0.6") * 8)
    g.check(abs(hns - mp.mpf(th.p3_H_NS(100.0, 0.4, 8.0, 0.2))) < mp.mpf("1e-15"), "hp H_NS")
    hst = (8 + 10 + 2 * 100 * mp.mpf("0.2") / 2) / (2 * mp.mpf("0.6"))
    g.check(abs(hst - mp.mpf(th.p3_H_ST(100.0, 0.4, 8.0, 10.0, 0.2, 0.4))) < mp.mpf("1e-14"),
            "hp H_ST")
    htm = (10 + mp.sqrt(2 * 100 * mp.mpf("1.6"))) / mp.mpf("0.6")
    g.check(abs(htm - mp.mpf(th.p3_H_TM(100.0, 0.4, 10.0, 2.0, 0.4))) < mp.mpf("1e-14"),
            "hp H_TM")
    # P4b baseline water level closed form
    xsv = [mp.mpf("7.5"), mp.mpf("3.75"), mp.mpf("2.25"), mp.mpf("1.8")]
    mu = (xsv[0] * xsv[1] * xsv[2] * xsv[3]) ** (mp.mpf(1) / 4) * mp.exp(-mp.mpf(3) / 4)
    g.check(abs(mu - mp.mpf(th.p4b_mu_closed([7.5, 3.75, 2.25, 1.8, 1.2], 1.0, 3.0)))
            < mp.mpf("1e-14"), "hp mu")
    # P5 baseline q* and x*
    G = mp.mpf(32) - 2 - mp.mpf("0.5") * 1000 * mp.mpf("0.05")
    T = mp.mpf("0.7") * (40 + G) - mp.mpf("0.1") * 20
    qs = G / T
    g.check(abs(qs - mp.mpf(th.p5_qstar(32.0, 2.0, 0.5, 1000.0, 0.01, 0.06, 0.7, 0.1,
                                        40.0, 20.0))) < mp.mpf("1e-15"), "hp q*")
    dD = 1000 * mp.mpf("0.05")
    xs5 = (mp.mpf("0.7") * dD - 10) / (mp.mpf("0.7") * dD + mp.mpf("0.1") * 30)
    g.check(abs(xs5 - mp.mpf(th.p5_xstar(0.7, 1000.0, 0.01, 0.06, 10.0, 0.1, 30.0)))
            < mp.mpf("1e-15"), "hp x*")
    return g


GROUPS: List[Callable[[], Group]] = [
    g1_race_routes, g1_statics,
    g2_repeat_routes, g2_statics,
    g3_instrument_routes, g3_statics,
    g4a_asym_routes, g4a_statics,
    g4b_kkt_routes, g4b_statics,
    g5_wash_routes, g5_statics,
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

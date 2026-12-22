"""Independent-route numerical verification of every closed form in Study 21.

Each group recomputes a claim from its definition (fixed-point iteration, bisection
roots, direct recursion, exhaustive grid search, scipy minimisation, mpmath with 60
digits) instead of trusting the helper it checks.  Two release-blocking rules from
Study 20 are enforced for every proposition:

  1. comparative statics — EVERY parameter that appears in a proposition gets a
     central finite-difference sign check (`check_param_signs`); an omitted
     parameter is a FAIL;
  2. interior-optimum boundaries — both sides of a boundary condition are sampled
     (`both_sides`): a_c, s0, e_low, e_high, activation boundaries B_m, the cap
     boundary r = 1 - q_safe, the infeasibility boundary target = e (1 - v1)^k and the
     implementability boundary target = e (1 - v(s0))^k.

Usage: python3 src/verify_theory.py
Writes results/theory_verification.json and exits 1 on any failure.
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
RNG = np.random.default_rng(20261221)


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


# ---------------------------------------------------------------------------
# required comparative-statics / boundary helpers (Study 20 M1/M2)
# ---------------------------------------------------------------------------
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
    """Rule 1: finite-difference sign for EVERY proposition parameter (no omission)."""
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
    """Rule 2: cross-sample an interior boundary on both sides (+eps and -eps)."""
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
# P1 — skill dynamics
# ===========================================================================
P1_SETS = [(0.40, 0.40, 0.05, 0.15), (0.20, 0.40, 0.05, 0.15), (0.50, 0.40, 0.05, 0.15),
           (0.30, 0.60, 0.05, 0.15), (0.40, 0.30, 0.05, 0.15), (0.40, 0.40, 0.08, 0.15),
           (0.30, 0.40, 0.05, 0.25), (0.10, 0.50, 0.10, 0.10), (0.55, 0.40, 0.05, 0.15),
           (0.35, 0.45, 0.06, 0.20), (0.05, 0.40, 0.05, 0.15), (0.25, 0.50, 0.08, 0.30)]


def g1_steady_state_routes() -> Group:
    g = Group("g1_steady_state")
    for (a, lam, d, gam) in P1_SETS:
        ss = th.skill_star(a, lam, d, gam)
        # (i) fixed-point residual of the defining mean-field map
        fp = abs(th.skill_drift(ss, a, lam, d, gam))
        g.check(fp < 1e-14, "fixed point %s residual %.3g" % ((a, lam, d, gam), fp), fp)
        # (ii) direct iteration from 0.5
        s = 0.5
        for _ in range(700):
            s = th.skill_step(s, a, lam, d, gam)
        g.check(abs(s - ss) < 1e-10, "iteration %s %.12g vs %.12g" % ((a, lam, d, gam), s, ss),
                s - ss)
        # (iii) bisection root of the drift on [-1.5, 1.5]
        root = bisect(lambda z: th.skill_drift(z, a, lam, d, gam), -1.5, 1.5)
        g.check(abs(root - ss) < 1e-12, "bisection root %.12g vs %.12g" % (root, ss), root - ss)
        # (iv) geometric one-step identity s_{t+1} - s* = rho (s_t - s*)
        delta = 0.2 if ss > 0.25 else 0.05
        s_t = ss + delta
        s_next = th.skill_step(s_t, a, lam, d, gam)
        rho = th.conv_factor(a, lam)
        g.check(abs((s_next - ss) - rho * (s_t - ss)) < 1e-14,
                "geometric step %s" % ((a, lam, d, gam),), (s_next - ss) - rho * (s_t - ss))
        if a == 0.0:
            g.check(abs(ss - (1.0 - d / lam)) < 1e-14, "unassisted state", ss - (1.0 - d / lam))
    return g


def g1_collapse_boundary() -> Group:
    g = Group("g1_collapse_boundary")
    for (lam, d, gam) in [(0.40, 0.05, 0.15), (0.30, 0.05, 0.15), (0.60, 0.10, 0.20),
                          (0.50, 0.05, 0.05), (0.45, 0.20, 0.30), (0.80, 0.12, 0.40)]:
        ac = th.a_crit(lam, d, gam)
        g0 = lambda a: th.skill_drift(0.0, a, lam, d, gam)
        g.check(g0(0.0) > 0.0 > g0(1.0), "drift at boundary must change sign")
        root = bisect(g0, 0.0, 1.0)
        g.check(abs(root - ac) < 1e-12, "a_c %s %.12g vs %.12g" % ((lam, d, gam), root, ac),
                root - ac)
        # both sides of a_c
        for de, a_pt in both_sides(lambda dd: ac + dd, eps=1e-5):
            ss = th.skill_star(a_pt, lam, d, gam)
            if de > 0:
                g.check(th.is_collapsed(a_pt, lam, d, gam) and th.skill_steady(a_pt, lam, d, gam) == 0.0
                        and ss < 0.0, "just above a_c must collapse")
            else:
                g.check((not th.is_collapsed(a_pt, lam, d, gam)) and ss > 0.0
                        and abs(th.skill_steady(a_pt, lam, d, gam) - ss) < 1e-15,
                        "just below a_c must have positive s*")
        # iteration from 0.5 collapses above, converges above zero below
        s_hi = 0.5
        for _ in range(2000):
            s_hi = th.skill_step(s_hi, min(0.99, ac + 0.03), lam, d, gam)
        g.check(s_hi == 0.0, "iteration above a_c must reach exactly zero", s_hi)
        s_lo = 0.5
        for _ in range(2000):
            s_lo = th.skill_step(s_lo, max(0.0, ac - 0.03), lam, d, gam)
        g.check(abs(s_lo - th.skill_star(max(0.0, ac - 0.03), lam, d, gam)) < 1e-10,
                "iteration below a_c must reach s*", s_lo - th.skill_star(max(0.0, ac - 0.03), lam, d, gam))
    # lam <= d: every reliance collapses, a_c <= 0
    for (lam, d, gam) in [(0.05, 0.05, 0.15), (0.04, 0.06, 0.15), (0.30, 0.31, 0.20)]:
        ac = th.a_crit(lam, d, gam)
        g.check(ac <= 0.0, "a_c must be <= 0 when lam <= d")
        for a in (0.0, 0.2, 0.5, 0.9):
            g.check(th.is_collapsed(a, lam, d, gam) and th.skill_steady(a, lam, d, gam) == 0.0,
                    "collapse for all a when lam <= d")
            g.check(th.skill_drift(0.0, a, lam, d, gam) <= 0.0, "drift at zero <= 0")
    # a -> 1 edge
    g.check(th.skill_star(1.0, 0.4, 0.05, 0.15) == float("-inf"), "s*(1) is -inf")
    g.check(th.skill_steady(1.0, 0.4, 0.05, 0.15) == 0.0, "steady at a=1 is 0")
    g.check(th.skill_star(0.999, 0.4, 0.05, 0.15) < 0.0, "s* negative close to a=1")
    return g


def g1_comparative_statics() -> Group:
    g = Group("g1_comparative_statics")
    names = ["a", "lam", "d", "gam"]
    expected = {"a": -1, "lam": 1, "d": -1, "gam": -1}
    f = lambda x: th.skill_star(x[0], x[1], x[2], x[3])
    for p in P1_SETS:
        check_param_signs(g, f, list(p), names, expected, tag="s*%s" % (p,))
        a, lam, d, gam = p
        der = [-(d + gam) / (lam * (1.0 - a) ** 2),
               (d + gam * a) / (lam ** 2 * (1.0 - a)),
               -1.0 / (lam * (1.0 - a)),
               -a / (lam * (1.0 - a))]
        for i in range(4):
            num = central_diff(f, list(p), i)
            rel = abs(num - der[i]) / max(1.0, abs(der[i]))
            g.check(rel < 1e-6, "derivative %s i=%d %.8g vs %.8g" % (p, i, num, der[i]), rel)
    return g


# ===========================================================================
# P2 — error-transfer reversal
# ===========================================================================
def g2_reversal_routes() -> Group:
    g = Group("g2_reversal_routes")
    # (a) algebraic identity for E_T in the interior
    for _ in range(16):
        lam = float(RNG.uniform(0.25, 0.7))
        d = float(RNG.uniform(0.01, 0.5 * lam))
        gam = float(RNG.uniform(0.05, 0.4))
        v0 = float(RNG.uniform(0.0, 0.3))
        v1 = float(RNG.uniform(v0 + 0.2, 0.95))
        e = float(RNG.uniform(0.005, 0.08))
        a = float(RNG.uniform(0.0, 0.9 * th.a_crit(lam, d, gam)))
        s = th.skill_star(a, lam, d, gam)
        direct = e * (1.0 - (v0 + (v1 - v0) * s))
        formula = e * ((1.0 - v1) + (v1 - v0) * (d + gam * a) / (lam * (1.0 - a)))
        res = abs(direct - formula)
        g.check(res < 1e-14, "E_T identity %.3g" % res, res)
    # (b)-(d) regimes across a grid
    cases = [(0.03, 0.02, 0.10, 0.80, 0.40, 0.05, 0.15),
             (0.04, 0.02, 0.10, 0.80, 0.40, 0.05, 0.15),
             (0.05, 0.02, 0.10, 0.80, 0.40, 0.05, 0.15),
             (0.025, 0.02, 0.10, 0.80, 0.40, 0.05, 0.15),
             (0.03, 0.02, 0.10, 0.80, 0.50, 0.05, 0.15),
             (0.03, 0.015, 0.05, 0.75, 0.40, 0.04, 0.10),
             (0.06, 0.02, 0.10, 0.90, 0.40, 0.05, 0.15),
             (0.03, 0.03, 0.15, 0.85, 0.45, 0.06, 0.20),
             (0.015, 0.02, 0.10, 0.80, 0.40, 0.05, 0.15),     # e < e_low
             (0.02, 0.02, 0.10, 0.80, 0.40, 0.05, 0.15),      # e < e_low
             (0.08, 0.02, 0.10, 0.80, 0.40, 0.05, 0.15),      # e > e_high
             (0.10, 0.02, 0.10, 0.80, 0.40, 0.05, 0.15)]      # e > e_high
    for (e, q0, v0, v1, lam, d, gam) in cases:
        ac = th.a_crit(lam, d, gam)
        el = th.e_low(q0, v0)
        eh = th.e_high(q0, v0, v1, lam, d)
        regime = th.reversal_regime(e, q0, v0, v1, lam, d)
        thr = th.reversal_threshold(e, q0, v0, v1, lam, d, gam)
        grid = [ac * k / 20.0 for k in range(20)] + [ac + (1.0 - ac) * k / 10.0 for k in range(10)]
        if e <= el:
            g.check(regime == "none" and thr is None, "regime none %s" % ((e, q0),))
            for a in grid:
                g.check(th.team_error(a, e, v0, v1, lam, d, gam) <= q0 + 1e-15,
                        "e<=e_low must never reverse (e=%g a=%g)" % (e, a))
        elif e >= eh:
            g.check(regime == "all" and thr == 0.0, "regime all %s" % ((e, q0),))
            for a in grid:
                if a > 0.0:
                    g.check(th.team_error(a, e, v0, v1, lam, d, gam) >= q0 - 1e-15,
                            "e>=e_high must reverse at a=%g" % a)
            if e > eh + 1e-12:
                g.check(th.team_error(0.0, e, v0, v1, lam, d, gam) > q0, "strict at a=0")
        else:
            g.check(regime == "threshold" and thr is not None and 0.0 < thr < ac,
                    "threshold in (0,a_c) %s thr=%r" % ((e, q0), thr))
            root = bisect(lambda a: th.team_error(a, e, v0, v1, lam, d, gam) - q0, 0.0, ac)
            g.check(abs(root - thr) < 1e-11, "bisection a_rev %.12g vs %.12g" % (root, thr),
                    root - thr)
            for de, a_pt in both_sides(lambda dd: thr + dd, eps=1e-5):
                et = th.team_error(a_pt, e, v0, v1, lam, d, gam)
                if de > 0:
                    g.check(et > q0, "just above a_rev must reverse")
                else:
                    g.check(et < q0, "just below a_rev must not reverse")
        # E_T is non-decreasing in a on the grid
        vals = [th.team_error(a, e, v0, v1, lam, d, gam) for a in grid]
        g.check(all(vals[i + 1] >= vals[i] - 1e-14 for i in range(len(vals) - 1)),
                "E_T non-decreasing in a")
    # (e) both sides of e_low and e_high
    e, q0, v0, v1, lam, d, gam = 0.03, 0.02, 0.10, 0.80, 0.40, 0.05, 0.15
    el = th.e_low(q0, v0)
    eh = th.e_high(q0, v0, v1, lam, d)
    for de, e_pt in both_sides(lambda dd: el + dd, eps=1e-5):
        if de > 0:
            g.check(th.reversal_regime(e_pt, q0, v0, v1, lam, d) == "threshold", "e just above e_low")
            g.check(abs(th.reversal_threshold(e_pt, q0, v0, v1, lam, d, gam)
                        - th.a_crit(lam, d, gam)) < 1e-3, "a_rev near a_c just above e_low")
        else:
            g.check(th.reversal_regime(e_pt, q0, v0, v1, lam, d) == "none", "e just below e_low")
            g.check(th.reversal_threshold(e_pt, q0, v0, v1, lam, d, gam) is None, "None below e_low")
    for de, e_pt in both_sides(lambda dd: eh + dd, eps=1e-4):
        if de < 0:
            g.check(th.reversal_regime(e_pt, q0, v0, v1, lam, d) == "threshold", "e just below e_high")
            g.check(th.reversal_threshold(e_pt, q0, v0, v1, lam, d, gam) < 1e-2,
                    "a_rev near 0 just below e_high")
        else:
            g.check(th.reversal_regime(e_pt, q0, v0, v1, lam, d) == "all", "e just above e_high")
            g.check(th.reversal_threshold(e_pt, q0, v0, v1, lam, d, gam) == 0.0, "0 above e_high")
    # exact boundary values
    g.check(th.reversal_regime(el, q0, v0, v1, lam, d) == "none", "e=e_low is none")
    g.check(abs(th.team_error(th.a_crit(lam, d, gam), el, v0, v1, lam, d, gam) - q0) < 1e-15,
            "at e_low, E_T(a_c)=q0")
    g.check(th.reversal_regime(eh, q0, v0, v1, lam, d) == "all", "e=e_high is all")
    g.check(abs(th.team_error(0.0, eh, v0, v1, lam, d, gam) - q0) < 1e-15,
            "at e_high, E_T(0)=q0")
    return g


def g2_comparative_statics() -> Group:
    g = Group("g2_comparative_statics")
    names = ["e", "q0", "v0", "v1", "lam", "d", "gam"]
    expected = {"e": -1, "q0": 1, "v0": 1, "v1": 1, "lam": 1, "d": -1, "gam": -1}
    f = lambda x: th.reversal_threshold(x[0], x[1], x[2], x[3], x[4], x[5], x[6])
    pts = [(0.03, 0.02, 0.10, 0.80, 0.40, 0.05, 0.15),
           (0.04, 0.02, 0.10, 0.80, 0.40, 0.05, 0.15),
           (0.05, 0.03, 0.08, 0.85, 0.45, 0.06, 0.20),
           (0.025, 0.02, 0.10, 0.80, 0.50, 0.05, 0.15),
           (0.03, 0.015, 0.05, 0.75, 0.40, 0.04, 0.10),
           (0.035, 0.025, 0.12, 0.82, 0.55, 0.07, 0.18)]
    for p in pts:
        g.check(th.reversal_regime(p[0], p[1], p[2], p[3], p[4], p[5]) == "threshold",
                "comparative point must be in the threshold regime")
        check_param_signs(g, f, list(p), names, expected, tag="a_rev%s" % (p,))
        # analytic derivative w.r.t. e: a_rev = (K lam - d)/(gam + K lam);
        # dK/de = -q0/(e^2 (v1 - v0)); da/dK = lam (gam + d)/(gam + K lam)^2
        e, q0, v0, v1, lam, d, gam = p
        K = th.reversal_K(e, q0, v0, v1)
        dKde = -q0 / (e ** 2 * (v1 - v0))
        der = lam * (gam + d) / (gam + K * lam) ** 2 * dKde
        num = central_diff(f, list(p), 0)
        res = abs(num - der) / max(1.0, abs(der))
        g.check(res < 1e-5, "da_rev/de %.8g vs %.8g" % (num, der), res)
    # M1 regression: the intermediate partial derivatives of K printed in the
    # Appendix proof of Proposition 2 must themselves pass a finite-difference check,
    # not only the composed threshold a_rev.  In the threshold regime e > e_low, so
    # q0/e < 1 - v0 and dK/dv1 = (1 - v0 - q0/e)/(v1 - v0)^2 > 0 (the earlier printed
    # numerator [q0/e - 1 + v0] had the opposite sign).
    kname = ["e", "q0", "v0", "v1"]
    kexp = {"e": -1, "q0": 1, "v0": 1, "v1": 1}
    kf = lambda x: th.reversal_K(x[0], x[1], x[2], x[3])
    for p in pts:
        e, q0, v0, v1 = p[0], p[1], p[2], p[3]
        check_param_signs(g, kf, [e, q0, v0, v1], kname, kexp,
                          tag="K%s" % ((e, q0, v0, v1),))
        ana = [-q0 / (e ** 2 * (v1 - v0)),
               1.0 / (e * (v1 - v0)),
               (q0 / e - 1.0 + v1) / (v1 - v0) ** 2,
               (1.0 - v0 - q0 / e) / (v1 - v0) ** 2]
        for i, want in enumerate(ana):
            num_k = central_diff(kf, [e, q0, v0, v1], i)
            res_k = abs(num_k - want) / max(1.0, abs(want))
            g.check(res_k < 1e-5, "dK/d%s %.8g vs %.8g" % (kname[i], num_k, want), res_k)
    # pinned baseline witness for the printed dK/dv1 expression
    e, q0, v0, v1 = 0.03, 0.02, 0.10, 0.80
    dKdv1_num = central_diff(kf, [e, q0, v0, v1], 3)
    dKdv1_print = (1.0 - v0 - q0 / e) / (v1 - v0) ** 2
    g.check(dKdv1_print > 0.0 and abs(dKdv1_num - dKdv1_print) < 1e-5,
            "baseline dK/dv1 finite-difference %.8g vs printed %.8g" % (dKdv1_num, dKdv1_print),
            dKdv1_num - dKdv1_print)
    return g


# ===========================================================================
# P3 — restoration protocol
# ===========================================================================
def g3_protocol_routes() -> Group:
    g = Group("g3_protocol_routes")
    # (a)-(b) blind fraction: bisection root of s*(a(1-r)) = s_floor, no-intervention
    cases = [(0.40, 0.50, 0.40, 0.05, 0.15), (0.40, 0.55, 0.40, 0.05, 0.15),
             (0.40, 0.60, 0.40, 0.05, 0.15), (0.40, 0.65, 0.40, 0.05, 0.15),
             (0.40, 0.70, 0.40, 0.05, 0.15), (0.40, 0.80, 0.40, 0.05, 0.15),
             (0.60, 0.60, 0.40, 0.05, 0.15), (0.70, 0.60, 0.40, 0.05, 0.15),
             (0.55, 0.80, 0.40, 0.05, 0.15), (0.50, 0.60, 0.50, 0.05, 0.15),
             (0.40, 0.60, 0.40, 0.05, 0.30), (0.40, 0.40, 0.40, 0.05, 0.15),
             (0.40, 0.60, 0.50, 0.05, 0.15), (0.30, 0.70, 0.40, 0.08, 0.20)]
    for (a, s_floor, lam, d, gam) in cases:
        r = th.blind_fraction(s_floor, a, lam, d, gam)
        ss = th.skill_steady(a, lam, d, gam)
        if ss >= s_floor:
            g.check(r == 0.0, "no intervention when s*(a)>=floor %s r=%r" % (s_floor, r))
        else:
            g.check(r is not None and 0.0 < r < 1.0, "interior r %s %r" % (s_floor, r))
            root = bisect(lambda rr: th.skill_star(a * (1.0 - rr), lam, d, gam) - s_floor, 0.0, 1.0)
            g.check(abs(root - r) < 1e-11, "bisection r_min %.12g vs %.12g" % (root, r), root - r)
            s_eff = th.skill_steady(a * (1.0 - r), lam, d, gam)
            g.check(abs(s_eff - s_floor) < 1e-12, "s*(a(1-r)) = floor", s_eff - s_floor)
    # (c)-(e) boundary and edges
    lam, d, gam, a = 0.40, 0.05, 0.15, 0.40
    s0 = th.s_unassisted(lam, d)
    for de, fl in both_sides(lambda dd: s0 + dd, eps=1e-4):
        r = th.blind_fraction(fl, a, lam, d, gam)
        if de < 0:
            g.check(r is not None and r < 1.0 and r > 0.99, "just below s0: r close to 1 (%r)" % r)
        else:
            g.check(r is None, "just above s0: None")
    g.check(th.blind_fraction(s0, a, lam, d, gam) == 1.0, "at s0: r=1 (all blind)")
    g.check(th.blind_fraction(0.0, a, lam, d, gam) == 0.0, "floor 0: r=0")
    g.check(th.blind_fraction(-0.1, a, lam, d, gam) == 0.0, "floor < 0: r=0")
    g.check(th.blind_fraction(0.60, 0.0, lam, d, gam) == 0.0,
            "a=0, floor below s0: no reliance, r=0")
    g.check(th.blind_fraction(0.95, 0.0, lam, d, gam) is None,
            "a=0, floor above s0: unreachable, None")
    # lam <= d: even unassisted collapse, positive floor infeasible
    g.check(th.blind_fraction(0.10, 0.2, 0.04, 0.05, 0.15) is None, "lam<=d positive floor None")

    # (f) error ceiling: bisection of e(1-v)^k = target
    ceil_cases = [(0.01, 0.03, 1, 0.10, 0.80), (0.01, 0.03, 2, 0.10, 0.80),
                  (0.01, 0.03, 3, 0.10, 0.80), (0.01, 0.03, 4, 0.10, 0.80),
                  (0.005, 0.03, 2, 0.10, 0.80), (0.01, 0.05, 2, 0.10, 0.80),
                  (0.02, 0.03, 1, 0.10, 0.80), (0.01, 0.03, 1, 0.10, 0.90),
                  (0.01, 0.04, 1, 0.10, 0.80), (0.009, 0.03, 2, 0.05, 0.85)]
    for (target, e, k, v0, v1) in ceil_cases:
        vr = th.v_req(target, e, k)
        if target < e:
            root = bisect(lambda v: e * (1.0 - v) ** k - target, 0.0, 1.0)
            g.check(abs(root - vr) < 1e-11, "bisection v_req %.12g vs %.12g" % (root, vr), root - vr)
        g.check(vr <= v1 + 1e-12, "ceil case feasible v_req<=v1")
        sr = th.s_req(target, e, k, v0, v1)
        g.check(sr is not None and abs(th.catch_prob(sr, v0, v1) - vr) < 1e-12,
                "catch_prob(s_req)=v_req", th.catch_prob(sr, v0, v1) - vr)
        g.check(abs(e * (1.0 - th.catch_prob(sr, v0, v1)) ** k - target) < 1e-12,
                "e(1-v(s_req))^k = target")
    # boundary: target = e (1-v1)^k
    e, k, v0, v1 = 0.03, 1, 0.10, 0.80
    tb = e * (1.0 - v1) ** k
    for de, t_pt in both_sides(lambda dd: tb + dd, eps=1e-5):
        sr = th.s_req(t_pt, e, k, v0, v1)
        if de < 0:
            g.check(sr is None, "below e(1-v1)^k infeasible: None")
        else:
            g.check(sr is not None and sr > 0.999, "above boundary s_req near 1 (%r)" % sr)
    g.check(th.s_req(tb, e, k, v0, v1) == 1.0, "at boundary s_req=1")
    # target >= e and target >= e(1-v0)^k -> s_req = 0
    g.check(th.s_req(0.03, 0.03, 1, 0.10, 0.80) == 0.0, "target=e: no skill needed")
    g.check(th.s_req(0.028, 0.03, 1, 0.10, 0.80) == 0.0, "target >= e(1-v0)^k: 0")
    # r_req consistency: s*(a(1-r_req)) = s_req
    for (target, e, k, a, v0, v1, lam, d, gam) in [
            (0.01, 0.03, 1, 0.40, 0.10, 0.80, 0.40, 0.05, 0.15),
            (0.01, 0.03, 1, 0.60, 0.10, 0.80, 0.40, 0.05, 0.15),
            (0.01, 0.03, 2, 0.40, 0.10, 0.80, 0.40, 0.05, 0.15),
            (0.02, 0.03, 2, 0.40, 0.10, 0.80, 0.40, 0.05, 0.15)]:
        rr = th.r_req(target, e, k, a, v0, v1, lam, d, gam)
        sr = th.s_req(target, e, k, v0, v1)
        g.check(rr is not None, "r_req defined")
        if rr > 0.0:
            s_at = th.skill_steady(a * (1.0 - rr), lam, d, gam)
            g.check(abs(s_at - sr) < 1e-12, "s*(a(1-r_req)) = s_req", s_at - sr)
        else:
            g.check(th.skill_steady(a, lam, d, gam) >= sr - 1e-14, "r_req=0: baseline skill suffices")
    g.check(th.r_req(0.005, 0.03, 1, 0.40, 0.10, 0.80, 0.40, 0.05, 0.15) is None,
            "infeasible ceiling: r_req None")
    g.check(th.r_req(0.002, 0.03, 1, 0.40, 0.10, 0.80, 0.40, 0.05, 0.15) is None,
            "infeasible (v_req>v1): r_req None")
    # unreachable skill: e=0.04,k=1 s_req=0.9286 > s0=0.875 -> None
    g.check(th.r_req(0.01, 0.04, 1, 0.40, 0.10, 0.80, 0.40, 0.05, 0.15) is None,
            "s_req > s0: r_req None")
    # (g) dual-review cost switching threshold: equality and both sides
    cs = th.c_rev_switch(0.01, 0.03, 0.40, 0.10, 0.80, 0.40, 0.05, 0.15, 1.0)
    r1 = th.r_req(0.01, 0.03, 1, 0.40, 0.10, 0.80, 0.40, 0.05, 0.15)
    r2 = th.r_req(0.01, 0.03, 2, 0.40, 0.10, 0.80, 0.40, 0.05, 0.15)
    g.check(cs is not None and abs(cs - (r1 - r2)) < 1e-15, "c_k* = c_B (r1-r2)", cs - (r1 - r2))
    for de, c_pt in both_sides(lambda dd: cs + dd, eps=1e-3):
        cost_single = 1.0 * r1
        cost_dual = c_pt * 1.0 + 1.0 * r2
        if de < 0:
            g.check(cost_dual < cost_single, "below c_k*: dual cheaper")
        else:
            g.check(cost_dual > cost_single, "above c_k*: single cheaper")
    return g


def g3_comparative_statics() -> Group:
    g = Group("g3_comparative_statics")
    # r_min(s_floor, a, lam, d, gam)
    f = lambda x: th.blind_fraction(x[0], x[1], x[2], x[3], x[4])
    sign_exp = {"s_floor": 1, "a": 1, "lam": -1, "d": 1, "gam": 1}
    for x in ([0.65, 0.40, 0.40, 0.05, 0.15], [0.60, 0.40, 0.40, 0.05, 0.15],
              [0.70, 0.60, 0.40, 0.05, 0.15], [0.65, 0.50, 0.50, 0.05, 0.15],
              [0.55, 0.45, 0.40, 0.05, 0.25]):
        check_param_signs(g, f, list(x), ["s_floor", "a", "lam", "d", "gam"], sign_exp,
                          tag="r_min%s" % (x,))
    # s_req(target, e, k, v0, v1)
    f = lambda x: th.s_req(x[0], x[1], x[2], x[3], x[4])
    exp = {"target": -1, "e": 1, "k": -1, "v0": -1, "v1": -1}
    for x in ([0.01, 0.03, 1.0, 0.10, 0.80], [0.01, 0.03, 2.0, 0.10, 0.80],
              [0.015, 0.04, 1.5, 0.12, 0.85], [0.008, 0.03, 2.0, 0.08, 0.75]):
        check_param_signs(g, f, list(x), ["target", "e", "k", "v0", "v1"], exp,
                          tag="s_req%s" % (x,))
    # r_req(target, e, k, a, v0, v1, lam, d, gam)
    f = lambda x: th.r_req(x[0], x[1], x[2], x[3], x[4], x[5], x[6], x[7], x[8])
    exp = {"target": -1, "e": 1, "k": -1, "a": 1, "v0": -1, "v1": -1,
           "lam": -1, "d": 1, "gam": 1}
    names = ["target", "e", "k", "a", "v0", "v1", "lam", "d", "gam"]
    for x in ([0.01, 0.03, 1.0, 0.40, 0.10, 0.80, 0.40, 0.05, 0.15],
              [0.01, 0.03, 1.0, 0.60, 0.10, 0.80, 0.40, 0.05, 0.15],
              [0.012, 0.03, 1.0, 0.40, 0.10, 0.80, 0.45, 0.05, 0.20]):
        check_param_signs(g, f, list(x), names, exp, tag="r_req%s" % (x,))
    return g


# ===========================================================================
# P4 — risk-tiered allocation
# ===========================================================================
def _psi(h_cut: float, harms, kappa: float, B: float) -> float:
    return sum(max(0.0, math.log(h / h_cut)) for h in harms) - kappa * B


def g4_waterfilling_routes() -> Group:
    g = Group("g4_waterfilling")
    profiles = [(100.0, 60.0, 30.0, 10.0), (80.0, 50.0, 50.0, 20.0), (25.0, 25.0, 25.0, 25.0),
                (120.0, 40.0, 20.0, 5.0), (60.0, 60.0, 10.0, 10.0)]
    Bs = [0.0, 0.5, 1.0, 2.0, 4.0, 5.0, 6.0, 8.0, 12.0, 20.0]
    for harms in profiles:
        hmax = max(harms)
        for kappa in (0.5, 1.0, 2.0):
            for B in Bs:
                sol = th.tiered_allocate(B, harms, kappa)
                uni = th.uniform_allocate(B, harms, kappa)
                # independent bisection on h_cut
                lo, hi = 1e-12, hmax
                g.check(_psi(lo, harms, kappa, B) > 0.0 and _psi(hi, harms, kappa, B) <= 1e-12,
                        "bracket for h_cut")
                h_ind = bisect(lambda h: _psi(h, harms, kappa, B), lo, hi)
                res = abs(h_ind - sol["h_cut"])
                g.check(res < 1e-9, "h_cut bisection %s k=%g B=%g %.12g vs %.12g" % (
                    harms, kappa, B, h_ind, sol["h_cut"]), res)
                x_ind = [max(0.0, math.log(h / h_ind) / kappa) for h in harms]
                for i in range(len(harms)):
                    dx = abs(x_ind[i] - sol["x"][i])
                    g.check(dx < 1e-9, "x_%d B=%g" % (i, B), dx)
                g.check(abs(sum(sol["x"]) - B) < 1e-10, "budget binding", sum(sol["x"]) - B)
                # KKT residuals
                eta = kappa * sol["h_cut"]
                for i, (h, x) in enumerate(zip(harms, sol["x"])):
                    if x > 1e-12:
                        r = abs(h * kappa * math.exp(-kappa * x) - eta)
                        g.check(r < 1e-9 * max(1.0, eta), "active FOC i=%d" % i, r)
                    else:
                        g.check(h * kappa <= eta + 1e-9, "inactive inequality i=%d" % i,
                                max(0.0, h * kappa - eta))
                # residual direct evaluation vs closed form
                R_direct = sum(h * math.exp(-kappa * x) for h, x in zip(harms, sol["x"]))
                g.check(abs(R_direct - sol["residual"]) < 1e-9, "residual closed form",
                        R_direct - sol["residual"])
                R_closed = sum(min(h, sol["h_cut"]) for h in harms)
                g.check(abs(R_closed - sol["residual"]) < 1e-9, "sum min(h,hcut)",
                        R_closed - sol["residual"])
                # independent numerical optimisation (SLSQP)
                if B > 0.0:
                    cons = ({"type": "eq", "fun": lambda x: sum(x) - B},)
                    x0 = [B / len(harms)] * len(harms)
                    opt = optimize.minimize(
                        lambda x: sum(h * math.exp(-kappa * xi) for h, xi in zip(harms, x)),
                        x0, method="SLSQP", bounds=[(0.0, None)] * len(harms),
                        constraints=cons, options={"ftol": 1e-14, "maxiter": 500})
                    gap = (opt.fun - sol["residual"]) / max(1.0, sol["residual"])
                    g.check(gap < 1e-6 and gap > -1e-8, "SLSQP gap %s k=%g B=%g: %.3g" % (
                        harms, kappa, B, gap), gap)
                # uniform residual and domination
                R_unif = sum(h * math.exp(-kappa * B / len(harms)) for h in harms)
                g.check(abs(R_unif - uni["residual"]) < 1e-12, "uniform residual", R_unif - uni["residual"])
                g.check(sol["residual"] <= uni["residual"] + 1e-12, "tiered <= uniform",
                        max(0.0, sol["residual"] - uni["residual"]))
    return g


def g4_boundaries_and_statics() -> Group:
    g = Group("g4_boundaries_statics")
    harms = (100.0, 60.0, 30.0, 10.0)
    kappa = 1.0
    srt = sorted(harms, reverse=True)
    S = [0.0]
    for h in srt:
        S.append(S[-1] + math.log(h))
    # activation boundary of tier m+1: B_m = S_m - m ln h_{m+1}
    for m in (1, 2, 3):
        Bm = (S[m] - m * math.log(srt[m])) / kappa
        for de, B_pt in both_sides(lambda dd: Bm + dd, eps=1e-3):
            sol = th.tiered_allocate(B_pt, harms, kappa)
            n_act = sum(1 for x in sol["x"] if x > 1e-12)
            if de < 0:
                g.check(n_act == m, "below B_%d active=%d" % (m, n_act))
                g.check(sol["h_cut"] > srt[m] - 1e-9, "below B_%d h_cut above next h" % m)
            else:
                g.check(n_act == m + 1, "above B_%d active=%d" % (m, n_act))
                g.check(sol["h_cut"] < srt[m] + 1e-9, "above B_%d h_cut below next h" % m)
    # kappa=2, alternative profile: activation boundary of the last tier
    harms2 = (80.0, 50.0, 50.0, 20.0)
    kappa2 = 2.0
    srt2 = sorted(harms2, reverse=True)
    S2 = sum(math.log(h) for h in srt2[:3])
    Bm = (S2 - 3 * math.log(srt2[3])) / kappa2
    for de, B_pt in both_sides(lambda dd: Bm + dd, eps=1e-3):
        sol = th.tiered_allocate(B_pt, harms2, kappa2)
        n_act = sum(1 for x in sol["x"] if x > 1e-12)
        g.check(n_act == (3 if de < 0 else 4), "alt profile activation at B4")
    # derivatives: dR*/dB = -kappa h_cut; dR*/dh_i = h_cut/h_i (active) or 1 (inactive)
    for B in (2.0, 4.0, 8.0):
        sol = th.tiered_allocate(B, harms, kappa)
        h_cut = sol["h_cut"]
        dRdB = central_diff(lambda x: th.tiered_allocate(x[0], harms, kappa)["residual"], [B], 0)
        res = abs(dRdB - (-kappa * h_cut)) / max(1.0, kappa * h_cut)
        g.check(res < 1e-5, "dR/dB at B=%g %.8g vs %.8g" % (B, dRdB, -kappa * h_cut), res)
        for i in range(4):
            def R_of_h(v):
                hh = list(harms)
                hh[i] = v[0]
                return th.tiered_allocate(B, hh, kappa)["residual"]
            dRdh = central_diff(R_of_h, [harms[i]], 0)
            want = h_cut / harms[i] if sol["x"][i] > 0 else 1.0
            res = abs(dRdh - want) / max(1.0, want)
            g.check(res < 1e-5, "dR/dh_%d at B=%g %.8g vs %.8g" % (i, B, dRdh, want), res)
        # dx_i/dB > 0 for active tiers
        for i in range(4):
            def x_of_B(v):
                return th.tiered_allocate(v[0], harms, kappa)["x"][i]
            d = central_diff(x_of_B, [B], 0)
            if sol["x"][i] > 0:
                g.check(d > 1e-8, "dx_%d/dB>0" % i)
            else:
                g.check(abs(d) < 1e-8, "inactive dx/dB=0")
    return g


# ===========================================================================
# P5 — recovery transient and safe reliance ceiling
# ===========================================================================
def g5_transient_routes() -> Group:
    g = Group("g5_transient")
    pts = [(0.00, 0.40, 0.05, 0.15), (0.10, 0.40, 0.05, 0.15), (0.20, 0.40, 0.05, 0.15),
           (0.30, 0.40, 0.05, 0.15), (0.40, 0.40, 0.05, 0.15), (0.50, 0.40, 0.05, 0.15),
           (0.30, 0.50, 0.05, 0.15), (0.30, 0.30, 0.05, 0.15), (0.20, 0.40, 0.08, 0.20),
           (0.55, 0.40, 0.05, 0.15)]
    s_start = 0.10
    for (a, lam, d, gam) in pts:
        ss = th.skill_star(a, lam, d, gam)
        rho = th.conv_factor(a, lam)
        g.check(0.0 < rho < 1.0, "rho in (0,1)")
        # direct recursion vs closed form
        s = s_start
        for t in range(1, 41):
            s = th.skill_step(s, a, lam, d, gam)
            form = th.skill_transient(s_start, t, a, lam, d, gam)
            res = abs(s - form)
            g.check(res < 1e-12, "transient t=%d %s" % (t, (a, lam)), res)
        # half-life identity
        thalf = th.recovery_halflife(a, lam)
        mid = 0.5 * (s_start + ss)
        g.check(abs(th.skill_transient(s_start, thalf, a, lam, d, gam) - mid) < 1e-12,
                "half-life midpoint", th.skill_transient(s_start, thalf, a, lam, d, gam) - mid)
        # recovery time bracket
        for floor in (0.2, 0.4, 0.5, 0.6):
            if floor <= s_start or floor >= ss:
                continue
            tc = th.recovery_time_cont(s_start, floor, a, lam, d, gam)
            steps = th.recovery_time_steps(s_start, floor, a, lam, d, gam)
            g.check(tc is not None and abs(th.skill_transient(s_start, tc, a, lam, d, gam) - floor) < 1e-12,
                    "t_reach lands on floor", th.skill_transient(s_start, tc, a, lam, d, gam) - floor)
            g.check(steps == int(math.ceil(tc - 1e-12)) and
                    th.skill_transient(s_start, steps, a, lam, d, gam) >= floor - 1e-15 and
                    th.skill_transient(s_start, steps - 1, a, lam, d, gam) < floor + 1e-15,
                    "integer recovery step bracket")
    # comparative statics: half-life(a, lam)
    f = lambda x: th.recovery_halflife(x[0], x[1])
    for x in ([0.20, 0.40], [0.30, 0.40], [0.40, 0.50], [0.10, 0.60]):
        check_param_signs(g, f, list(x), ["a", "lam"], {"a": 1, "lam": -1}, tag="t_half%s" % (x,))
    # recovery_time_cont(s_start, s_floor, a, lam, d, gam)
    f = lambda x: th.recovery_time_cont(x[0], x[1], x[2], x[3], x[4], x[5])
    exp = {"s_start": -1, "s_floor": 1, "a": 1, "lam": -1, "d": 1, "gam": 1}
    for x in ([0.10, 0.50, 0.30, 0.40, 0.05, 0.15], [0.05, 0.45, 0.40, 0.40, 0.05, 0.15],
              [0.20, 0.55, 0.30, 0.40, 0.05, 0.15], [0.10, 0.40, 0.20, 0.50, 0.05, 0.20]):
        check_param_signs(g, f, list(x), ["s_start", "s_floor", "a", "lam", "d", "gam"],
                          exp, tag="t_reach%s" % (x,))
    # edges
    g.check(th.recovery_time_cont(0.5, 0.4, 0.3, 0.4, 0.05, 0.15) == 0.0, "floor <= start: 0")
    g.check(th.recovery_time_cont(0.1, 0.99, 0.3, 0.4, 0.05, 0.15) is None, "floor >= s*: None")
    g.check(th.recovery_time_cont(0.1, 0.5, 0.7, 0.4, 0.05, 0.15) is None, "collapsed reliance: None")
    return g


def g5_ceiling_routes() -> Group:
    g = Group("g5_ceiling")
    base = dict(target=0.01, e=0.03, v0=0.10, v1=0.80, lam=0.40, d=0.05, gam=0.15)
    grid = [(0.0, 1, base), (0.2, 1, base), (0.5, 1, base), (0.0, 2, base),
            (0.2, 2, base), (0.4, 2, base), (0.6, 2, base), (0.2, 3, base),
            (0.2, 4, base), (0.2, 2, dict(base, target=0.02)),
            (0.2, 2, dict(base, e=0.05)), (0.2, 2, dict(base, v1=0.90)),
            (0.5, 2, dict(base, e=0.02)), (0.3, 1, dict(base, target=0.015))]
    for (r, k, p) in grid:
        tgt, e, v0, v1, lam, d, gam = p["target"], p["e"], p["v0"], p["v1"], p["lam"], p["d"], p["gam"]
        amax = th.reliance_ceiling(r, k, tgt, e, v0, v1, lam, d, gam)
        qs = th.q_safe(k, tgt, e, v0, v1, lam, d, gam)
        sr = th.s_req(tgt, e, k, v0, v1)
        g.check(amax is not None and qs is not None, "ceiling defined for grid point")
        # direct formula from q_safe and cap
        want = 1.0 if r >= 1.0 else min(1.0, qs / (1.0 - r))
        g.check(abs(amax - want) < 1e-15, "a_max formula", amax - want)
        if sr is not None and sr > 0.0 and lam > d and sr <= th.s_unassisted(lam, d):
            ac = th.a_crit(lam, d, gam)
            # independent bisection: team_error(q,k) = target on [0, a_c]
            q_root = bisect(lambda q: th.team_error(q, e, v0, v1, lam, d, gam, k) - tgt, 0.0, ac)
            g.check(abs(q_root - qs) < 1e-10, "q_safe bisection %.12g vs %.12g" % (q_root, qs),
                    q_root - qs)
            if amax < 1.0 - 1e-15:
                err = th.team_error(amax * (1.0 - r), e, v0, v1, lam, d, gam, k)
                g.check(abs(err - tgt) < 1e-11, "uncapped ceiling attains target", err - tgt)
            else:
                err = th.team_error(1.0 * (1.0 - r), e, v0, v1, lam, d, gam, k)
                g.check(err <= tgt + 1e-12, "capped ceiling is below target")
        if qs is not None and qs < 1.0 and r < 1.0:
            # both sides of the cap boundary r = 1 - q_safe
            rb = 1.0 - qs
            for de, r_pt in both_sides(lambda dd: rb + dd, eps=1e-4):
                a_pt = th.reliance_ceiling(r_pt, k, tgt, e, v0, v1, lam, d, gam)
                if de < 0:
                    g.check(a_pt < 1.0, "just below cap boundary: uncapped")
                    g.check(abs(a_pt - qs / (1.0 - r_pt)) < 1e-12, "uncapped branch value")
                else:
                    g.check(a_pt == 1.0, "just above cap boundary: capped at 1")
    # k=1 with target = q0 reduces to a_rev / (1 - r)
    for r in (0.0, 0.2, 0.5):
        e, q0, v0, v1, lam, d, gam = 0.03, 0.02, 0.10, 0.80, 0.40, 0.05, 0.15
        amax = th.reliance_ceiling(r, 1, q0, e, v0, v1, lam, d, gam)
        arev = th.reversal_threshold(e, q0, v0, v1, lam, d, gam)
        want = min(1.0, arev / (1.0 - r))
        g.check(abs(amax - want) < 1e-12, "k=1 ceiling equals a_rev/(1-r) r=%g" % r, amax - want)
    # infeasibility boundary for q_safe: target = e (1 - v(s0))^k, both sides (k=1)
    e, k, v0, v1, lam, d, gam = 0.03, 1, 0.10, 0.80, 0.40, 0.05, 0.15
    v_s0 = th.catch_prob(th.s_unassisted(lam, d), v0, v1)
    tb = e * (1.0 - v_s0) ** k
    for de, t_pt in both_sides(lambda dd: tb + dd, eps=1e-5):
        qs = th.q_safe(k, t_pt, e, v0, v1, lam, d, gam)
        amax = th.reliance_ceiling(0.2, k, t_pt, e, v0, v1, lam, d, gam)
        if de < 0:
            g.check(qs is None and amax is None, "below feasibility boundary: None")
        else:
            g.check(qs is not None and 0.0 < qs < 0.05 and amax is not None,
                    "just above feasibility boundary: small positive q_safe")
    g.check(abs(tb - _q0_boundary(th.s_unassisted(lam, d), v0, v1, e)) < 1e-15,
            "feasibility boundary equals E_T(0) with target=q0")
    # s_req = 0 branch: q_safe = 1, a_max = 1
    g.check(th.q_safe(1, 0.03, 0.03, 0.10, 0.80, 0.40, 0.05, 0.15) == 1.0, "no skill needed: q_safe 1")
    g.check(th.reliance_ceiling(0.2, 1, 0.03, 0.03, 0.10, 0.80, 0.40, 0.05, 0.15) == 1.0,
            "no skill needed: a_max 1")
    g.check(th.s_req(0.027, 0.03, 1, 0.10, 0.80) == 0.0 and
            th.q_safe(1, 0.027, 0.03, 0.10, 0.80, 0.40, 0.05, 0.15) == 1.0,
            "target = e(1-v0)^k: q_safe 1")
    # M2 regression: a ceiling between e(1-v1)^k and e(1-v(s0))^k is feasible at some
    # s <= 1 but needs skill above the unassisted steady state s0, so it cannot be met
    # by any reliance protocol and q_safe / a_max are undefined (Proposition 5(iii)).
    e_m2, v0_m2, v1_m2, lam_m2, d_m2, gam_m2 = 0.03, 0.10, 0.80, 0.40, 0.05, 0.15
    s0_m2 = th.s_unassisted(lam_m2, d_m2)
    tb_s0 = e_m2 * (1.0 - th.catch_prob(s0_m2, v0_m2, v1_m2)) ** 2
    for k_m2, tau_m2 in ((1, 0.0073125), (2, 0.00183984)):
        tb_s1 = e_m2 * (1.0 - v1_m2) ** k_m2
        g.check(tau_m2 >= tb_s1, "M2 counterexample above the s<=1 bound k=%d" % k_m2)
        g.check(tau_m2 < e_m2 * (1.0 - th.catch_prob(s0_m2, v0_m2, v1_m2)) ** k_m2,
                "M2 counterexample below the s<=s0 bound k=%d" % k_m2)
        sr_m2 = th.s_req(tau_m2, e_m2, k_m2, v0_m2, v1_m2)
        g.check(sr_m2 is not None and sr_m2 > s0_m2, "M2 counterexample s_req above s0 k=%d" % k_m2)
        g.check(th.q_safe(k_m2, tau_m2, e_m2, v0_m2, v1_m2, lam_m2, d_m2, gam_m2) is None,
                "M2 counterexample: q_safe undefined k=%d" % k_m2)
        g.check(th.reliance_ceiling(0.2, k_m2, tau_m2, e_m2, v0_m2, v1_m2, lam_m2, d_m2,
                                    gam_m2) is None,
                "M2 counterexample: a_max undefined k=%d" % k_m2)
    g.check(tb_s0 > e_m2 * (1.0 - v1_m2) ** 2, "s0 bound is stronger than the v1 bound")
    # just above the implementability bound tau = e(1-v(s0))^k, a_max is defined again
    for k_m2 in (1, 2):
        tb = e_m2 * (1.0 - th.catch_prob(s0_m2, v0_m2, v1_m2)) ** k_m2
        g.check(th.reliance_ceiling(0.2, k_m2, tb + 1e-5, e_m2, v0_m2, v1_m2, lam_m2,
                                    d_m2, gam_m2) is not None,
                "just above the s0 implementability bound a_max defined k=%d" % k_m2)
    # comparative statics: reliance_ceiling(r, k, target, e, v0, v1, lam, d, gam)
    f = lambda x: th.reliance_ceiling(x[0], x[1], x[2], x[3], x[4], x[5], x[6], x[7], x[8])
    exp = {"r": 1, "k": 1, "target": 1, "e": -1, "v0": 1, "v1": 1, "lam": 1, "d": -1, "gam": -1}
    names = ["r", "k", "target", "e", "v0", "v1", "lam", "d", "gam"]
    for x in ([0.20, 2.0, 0.01, 0.03, 0.10, 0.80, 0.40, 0.05, 0.15],
              [0.10, 2.0, 0.01, 0.03, 0.10, 0.80, 0.40, 0.05, 0.15],
              [0.20, 3.0, 0.012, 0.03, 0.10, 0.80, 0.45, 0.05, 0.18]):
        g.check(th.reliance_ceiling(*x) < 1.0 - 1e-9, "statics point must be uncapped")
        check_param_signs(g, f, list(x), names, exp, tag="a_max%s" % (x,))
    return g


def _q0_boundary(s0: float, v0: float, v1: float, e: float) -> float:
    return e * (1.0 - th.catch_prob(s0, v0, v1))


def g_high_precision() -> Group:
    import mpmath as mp
    g = Group("g_high_precision")
    mp.mp.dps = 60
    P = th.P
    lam = mp.mpf("0.4"); d = mp.mpf("0.05"); gam = mp.mpf("0.15"); a = mp.mpf("0.4")
    sstar = 1 - (d + gam * a) / (lam * (1 - a))
    g.check(abs(sstar - mp.mpf(th.skill_star(0.4, 0.4, 0.05, 0.15))) < mp.mpf("1e-15"),
            "hp s*")
    ac = (lam - d) / (lam + gam)
    g.check(abs(ac - mp.mpf(th.a_crit(0.4, 0.05, 0.15))) < mp.mpf("1e-15"), "hp a_c")
    # a_rev baseline
    e = mp.mpf("0.03"); q0 = mp.mpf("0.02"); v0 = mp.mpf("0.1"); v1 = mp.mpf("0.8")
    K = (q0 / e - (1 - v1)) / (v1 - v0)
    arev = (K * lam - d) / (gam + K * lam)
    g.check(abs(arev - mp.mpf(th.reversal_threshold(0.03, 0.02, 0.1, 0.8, 0.4, 0.05, 0.15)))
            < mp.mpf("1e-15"), "hp a_rev")
    # q_max and r_min for floor 0.60
    sf = mp.mpf("0.6")
    qm = (lam * (1 - sf) - d) / (gam + lam * (1 - sf))
    rmin = 1 - qm / a
    g.check(abs(qm - mp.mpf(th.q_max(0.6, 0.4, 0.05, 0.15))) < mp.mpf("1e-15"), "hp q_max")
    g.check(abs(rmin - mp.mpf(th.blind_fraction(0.6, 0.4, 0.4, 0.05, 0.15))) < mp.mpf("1e-15"),
            "hp r_min")
    # error ceiling k=1
    tgt = mp.mpf("0.01")
    vr = 1 - (tgt / e)
    sr = (vr - v0) / (v1 - v0)
    r1 = 1 - (lam * (1 - sr) - d) / (gam + lam * (1 - sr)) / a
    g.check(abs(vr - mp.mpf(th.v_req(0.01, 0.03, 1))) < mp.mpf("1e-15"), "hp v_req")
    g.check(abs(sr - mp.mpf(th.s_req(0.01, 0.03, 1, 0.1, 0.8))) < mp.mpf("1e-15"), "hp s_req")
    g.check(abs(r1 - mp.mpf(th.r_req(0.01, 0.03, 1, 0.4, 0.1, 0.8, 0.4, 0.05, 0.15))) < mp.mpf("1e-15"),
            "hp r_req k=1")
    # allocation baseline: h_cut = (100*60*30)^(1/3) e^{-4/3}; R* = 3 h_cut + 10
    h_cut = (mp.mpf(100) * mp.mpf(60) * mp.mpf(30)) ** (mp.mpf(1) / 3) * mp.e ** (-mp.mpf(4) / 3)
    Rstar = 3 * h_cut + 10
    sol = th.tiered_allocate(4.0, P.H4, P.kappa)
    g.check(abs(h_cut - mp.mpf(sol["h_cut"])) < mp.mpf("1e-13"), "hp h_cut")
    g.check(abs(Rstar - mp.mpf(sol["residual"])) < mp.mpf("1e-12"), "hp residual")
    Runif = mp.mpf(200) * mp.e ** (-1)
    g.check(abs(Runif - mp.mpf(th.uniform_allocate(4.0, P.H4, 1.0)["residual"])) < mp.mpf("1e-13"),
            "hp uniform residual")
    # transient
    rho = 1 - lam * (1 - mp.mpf("0.4"))
    thalf = mp.log(mp.mpf("0.5")) / mp.log(rho)
    ss = mp.mpf(th.skill_star(0.4, 0.4, 0.05, 0.15))
    s0 = mp.mpf("0.1")
    treach = mp.log((mp.mpf("0.5") - ss) / (s0 - ss)) / mp.log(rho)
    g.check(abs(thalf - mp.mpf(th.recovery_halflife(0.4, 0.4))) < mp.mpf("1e-15"), "hp t_half")
    g.check(abs(treach - mp.mpf(th.recovery_time_cont(0.1, 0.5, 0.4, 0.4, 0.05, 0.15)))
            < mp.mpf("1e-14"), "hp t_reach")
    # ceiling r=0.2, k=2: v_req=1-sqrt(1/3), s_req, q_max, a_max
    vr2 = 1 - mp.sqrt(tgt / e)
    sr2 = (vr2 - v0) / (v1 - v0)
    q2 = (lam * (1 - sr2) - d) / (gam + lam * (1 - sr2))
    amax2 = q2 / (1 - mp.mpf("0.2"))
    g.check(abs(amax2 - mp.mpf(th.reliance_ceiling(0.2, 2, 0.01, 0.03, 0.1, 0.8, 0.4, 0.05, 0.15)))
            < mp.mpf("1e-15"), "hp a_max k=2")
    return g


GROUPS: List[Callable[[], Group]] = [
    g1_steady_state_routes, g1_collapse_boundary, g1_comparative_statics,
    g2_reversal_routes, g2_comparative_statics,
    g3_protocol_routes, g3_comparative_statics,
    g4_waterfilling_routes, g4_boundaries_and_statics,
    g5_transient_routes, g5_ceiling_routes, g_high_precision,
]


def main() -> int:
    out = {"groups": {}, "n_checks": 0, "n_fail": 0, "worst_residual": 0.0,
           "seconds": {}, "verdict": "PASS"}
    for fn in GROUPS:
        t0 = time.time()
        grp = fn()
        d = grp.done()
        d["seconds"] = round(time.time() - t0, 2)
        out["groups"][grp.name] = d
        out["n_checks"] += d["checks"]
        out["n_fail"] += d["n_fail"]
        out["worst_residual"] = max(out["worst_residual"], d["max_residual"])
        print("%-28s checks=%5d fails=%3d max_res=%.3e (%.2fs)" % (
            grp.name, d["checks"], d["n_fail"], d["max_residual"], time.time() - t0))
        for f in d["fails"][:8]:
            print("   FAIL:", f)
    out["verdict"] = "PASS" if out["n_fail"] == 0 else "FAIL"
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print("TOTAL checks=%d fails=%d worst_residual=%.3e verdict=%s" % (
        out["n_checks"], out["n_fail"], out["worst_residual"], out["verdict"]))
    return 0 if out["n_fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

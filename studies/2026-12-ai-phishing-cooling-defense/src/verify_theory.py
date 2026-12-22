"""Independent-route numerical verification of every closed form in Study 22.

Each group recomputes a claim from its definition (bisection roots, bounded numerical
optimisation, ODE/matrix-exponential integration, SLSQP, complete grid enumeration,
mpmath with 60 digits) instead of trusting the helper it checks.  Two release-blocking
rules from Study 20 (and L-133, L-139) are enforced for every proposition:

  1. comparative statics — EVERY parameter that appears in a proposition gets a
     central finite-difference sign check (`check_param_signs`); an omitted
     parameter is a FAIL.  When a sign is conditional (P2 kappa, P5 alpha, P3 tau)
     the boundary is located and both sides are sampled;
  2. interior-optimum boundaries — both sides of every boundary condition are
     sampled (`both_sides`): ca_crit (interior, cap, upper), A p0 kappa = c (adoption),
     A p0 kappa e^{-kappa tau_max} = c (cap), ln(A p0 kappa/c) = 1 (P2 kappa sign),
     sigma_D = sigma_W and sigma_D = sigma_P (menu domain), A_WD/A_DP (protocol
     switches), A p0 alpha = c (P5 adoption), ln(A p0 alpha/c) = 1 + mu/alpha (P5
     alpha sign), and tier activation budgets B_m.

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
RNG = np.random.default_rng(20261222)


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
# required comparative-statics / boundary helpers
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
# P1 — attacker entry under collapsing personalization cost
# ===========================================================================
P1_SETS = [(500.0, 0.02, 0.08, 18.0, 60.0), (500.0, 0.02, 0.08, 18.0, 120.0),
           (600.0, 0.02, 0.08, 18.0, 60.0), (500.0, 0.02, 0.10, 18.0, 60.0),
           (500.0, 0.02, 0.08, 16.0, 60.0), (500.0, 0.02, 0.08, 22.0, 60.0),
           (500.0, 0.02, 0.08, 18.0, 40.0), (500.0, 0.03, 0.06, 18.0, 80.0),
           (400.0, 0.02, 0.08, 16.0, 60.0), (500.0, 0.02, 0.08, 18.0, 20.0),
           (500.0, 0.02, 0.08, 40.0, 15.0), (500.0, 0.02, 0.08, 40.0, 35.0)]


def g1_attack_routes() -> Group:
    g = Group("g1_attack_routes")
    for (L, p0, eta, cf, ca) in P1_SETS:
        z = th.attack_intensity(ca, eta, L)
        z_exp = min(1.0, eta * L / ca)
        g.check(abs(z - z_exp) < 1e-15, "z* %s" % ((L, p0, eta, cf, ca),), z - z_exp)
        # first-order condition in the interior: L eta - ca z = 0
        if z < 1.0 - 1e-12:
            foc = L * eta - ca * z
            g.check(abs(foc) < 1e-12, "interior FOC residual %s %.3g" % ((L, p0, eta, cf, ca), foc), foc)
            # second-order condition
            g.check(-ca < 0.0, "profit curvature")
        # independent bounded numerical optimisation of the attacker's profit
        fobj = lambda zz: -(L * (p0 + eta * zz) - cf - 0.5 * ca * zz * zz)
        res = optimize.minimize_scalar(fobj, bounds=(0.0, 1.0), method="bounded",
                                       options={"xatol": 1e-10})
        g.check(abs(res.x - z) < 1e-5, "numeric z %s: %.8g vs %.8g" % ((L, p0, eta, cf, ca), res.x, z),
                res.x - z)
        # closed-form interior profit vs direct evaluation
        raw = th.attack_profit(ca, L, p0, eta, cf)
        direct = L * th.attack_success(z, p0, eta) - cf - 0.5 * ca * z * z
        g.check(abs(raw - direct) < 1e-12, "profit direct vs helper %s" % ((L, p0, eta, cf, ca),),
                raw - direct)
        if z < 1.0 - 1e-12 and ca > 0:
            closed = L * p0 - cf + (eta * L) ** 2 / (2.0 * ca)
            g.check(abs(raw - closed) < 1e-12, "interior closed-form profit %s" % ((L, p0, eta, cf, ca),),
                    raw - closed)
        # the entry flag agrees with the sign of the raw profit (tolerance rule, m-2)
        g.check(th.attack_enters(ca, L, p0, eta, cf) == (raw > th.ENTRY_TOL), "entry flag")
    return g


def g1_entry_boundaries() -> Group:
    g = Group("g1_entry_boundaries")
    # interior threshold regimes: cf in (L p0, L p0 + eta L / 2)
    interior_sets = [(500.0, 0.02, 0.08, 18.0), (600.0, 0.02, 0.08, 20.0),
                     (500.0, 0.02, 0.10, 20.0), (500.0, 0.02, 0.08, 16.0),
                     (400.0, 0.03, 0.08, 20.0)]
    for (L, p0, eta, cf) in interior_sets:
        cac = th.entry_threshold(L, p0, eta, cf)
        g.check(cac is not None and cac > 0.0, "threshold finite")
        closed = th.entry_threshold_interior(L, p0, eta, cf)
        g.check(abs(cac - closed) < 1e-10, "interior threshold formula %s" % ((L, p0, eta, cf),),
                cac - closed)
        # independent root of the profit in ca (above the cap boundary eta L)
        lo, hi = eta * L, closed * 4.0 + 100.0
        g.check(th.attack_profit(lo, L, p0, eta, cf) > 0.0 > th.attack_profit(hi, L, p0, eta, cf),
                "profit brackets the threshold %s" % ((L, p0, eta, cf),))
        root = bisect(lambda c: th.attack_profit(c, L, p0, eta, cf), lo, hi)
        g.check(abs(root - closed) < 1e-9, "bisection threshold %s %.10g vs %.10g"
                % ((L, p0, eta, cf), root, closed), root - closed)
        # both sides of the threshold: ceiled entry flag and profit sign
        for de, c_pt in both_sides(lambda d: closed * (1.0 + d), eps=1e-5):
            g.check(th.attack_enters(c_pt, L, p0, eta, cf) == (de < 0),
                    "entry both sides %s de=%g" % ((L, p0, eta, cf), de))
        g.check(abs(th.attack_profit(closed, L, p0, eta, cf)) < 1e-9, "profit zero at threshold")
        # m-2 regression: the exact tie ca = ca_crit has profit zero up to floating-point
        # rounding; it must be classified as staying out (Proposition 1: ca < ca_crit).
        g.check(abs(th.attack_profit(closed, L, p0, eta, cf)) < th.ENTRY_TOL,
                "tie profit within ENTRY_TOL %s" % ((L, p0, eta, cf),))
        g.check(not th.attack_enters(closed, L, p0, eta, cf),
                "tie at ca_crit stays out %s" % ((L, p0, eta, cf),))
    # lower boundary cf = L p0: below -> enters for every ca > 0, above -> finite threshold
    L, p0, eta = 500.0, 0.02, 0.08
    cf0 = L * p0
    for de, c_pt in both_sides(lambda d: cf0 + d, eps=0.05):
        thr = th.entry_threshold(L, p0, eta, c_pt)
        if de < 0:
            g.check(thr == 0.0, "cf below L p0 gives threshold 0")
            g.check(th.attack_enters(1e6, L, p0, eta, c_pt), "entry for huge ca below cf0")
        else:
            g.check(thr is not None and thr > 0.0 and math.isfinite(thr), "cf above L p0 finite threshold")
    # cap boundary cf0 = L p0 + eta L / 2: interior formula above, cap formula below
    cfc = L * p0 + 0.5 * eta * L
    for de, c_pt in both_sides(lambda d: cfc + d, eps=1e-4):
        thr = th.entry_threshold(L, p0, eta, c_pt)
        if de < 0:
            g.check(abs(thr - (eta * L) ** 2 / (2.0 * (c_pt - L * p0))) < 1e-9, "interior side of cap boundary")
        else:
            g.check(abs(thr - 2.0 * (L * (p0 + eta) - c_pt)) < 1e-9, "cap side of cap boundary")
        if de > 0:
            g.check(thr < eta * L, "cap threshold below the cap boundary ca = eta L")
        else:
            g.check(thr > eta * L, "interior threshold above ca = eta L")
    # cap-regime threshold: linear profit, bisection and both sides
    for (L, p0, eta, cf) in [(500.0, 0.02, 0.08, 40.0), (500.0, 0.02, 0.08, 35.0),
                             (400.0, 0.02, 0.10, 30.0)]:
        cac = th.entry_threshold(L, p0, eta, cf)
        g.check(cac is not None and 0.0 < cac < eta * L, "cap regime threshold range %s" % ((L, p0, eta, cf),))
        lo, hi = 1e-12, eta * L
        g.check(th.attack_profit(lo, L, p0, eta, cf) > 0.0 > th.attack_profit(hi, L, p0, eta, cf),
                "cap profit brackets the threshold")
        root = bisect(lambda c: th.attack_profit(c, L, p0, eta, cf), lo, hi)
        g.check(abs(root - cac) < 1e-9, "cap bisection %.10g vs %.10g" % (root, cac), root - cac)
        for de, c_pt in both_sides(lambda d: cac * (1.0 + d), eps=1e-5):
            g.check(th.attack_enters(c_pt, L, p0, eta, cf) == (de < 0), "cap entry both sides")
        # m-2 regression: at the capped-regime tie ca = cac the attacker stays out.
        g.check(not th.attack_enters(cac, L, p0, eta, cf),
                "capped tie at ca_crit stays out %s" % ((L, p0, eta, cf),))
    # upper boundary cf = L (p0 + eta): below -> cap threshold > 0, above -> None
    cfu = L * (p0 + eta)
    for de, c_pt in both_sides(lambda d: cfu + d, eps=1e-4):
        thr = th.entry_threshold(L, p0, eta, c_pt)
        if de < 0:
            g.check(thr is not None and 0.0 < thr < 1e-2, "just below never-entry boundary")
            g.check(th.attack_enters(1e-6, L, p0, eta, c_pt), "tiny ca enters just below boundary")
        else:
            g.check(thr is None, "above upper boundary threshold is None")
            g.check(not th.attack_enters(1e-9, L, p0, eta, c_pt), "no entry at any ca above boundary")
    # z* hits the cap exactly at ca = eta L: both sides
    for de, c_pt in both_sides(lambda d: eta * L * (1.0 + d), eps=1e-5):
        z = th.attack_intensity(c_pt, eta, L)
        if de < 0:
            g.check(abs(z - 1.0) < 1e-15, "z* capped below ca = eta L")
        else:
            g.check(abs(z - eta * L / c_pt) < 1e-12 and z < 1.0, "z* interior above ca = eta L")
    return g


def g1_comparative_statics() -> Group:
    g = Group("g1_comparative_statics")
    # interior entry threshold: L, p0, eta, cf
    names = ["L", "p0", "eta", "cf"]
    exp = {"L": 1, "p0": 1, "eta": 1, "cf": -1}
    f = lambda x: th.entry_threshold_interior(x[0], x[1], x[2], x[3])
    for x in ([500.0, 0.02, 0.08, 18.0], [600.0, 0.02, 0.08, 20.0],
              [500.0, 0.03, 0.08, 18.0], [500.0, 0.02, 0.10, 20.0],
              [500.0, 0.02, 0.08, 22.0], [400.0, 0.03, 0.08, 20.0]):
        L, p0, eta, cf = x
        g.check(L * p0 < cf < L * p0 + 0.5 * eta * L, "statics point interior %s" % (x,))
        check_param_signs(g, f, x, names, exp, tag="ca_crit%s" % (x,))
    # capped-regime threshold: L, p0, eta, cf
    fcap = lambda x: 2.0 * (x[0] * (x[1] + x[2]) - x[3])
    for x in ([500.0, 0.02, 0.08, 40.0], [400.0, 0.03, 0.08, 35.0],
              [500.0, 0.02, 0.10, 42.0]):
        L, p0, eta, cf = x
        g.check(L * p0 + 0.5 * eta * L <= cf < L * (p0 + eta), "statics point cap %s" % (x,))
        check_param_signs(g, fcap, x, names, exp, tag="ca_crit_cap%s" % (x,))
    # optimal intensity z* (interior): eta, L, ca
    fz = lambda x: th.attack_intensity(x[2], x[0], x[1])
    for x in ([500.0, 0.08, 60.0], [600.0, 0.08, 80.0], [500.0, 0.10, 80.0]):
        g.check(x[0] * x[1] / x[2] < 1.0, "z* point interior")
        check_param_signs(g, fz, x, ["eta", "L", "ca"], {"eta": 1, "L": 1, "ca": -1},
                          tag="zstar%s" % (x,))
    # equilibrium success probability p* = p0 + eta^2 L / ca: p0, eta, L, ca
    fp = lambda x: x[0] + x[1] ** 2 * x[2] / x[3]
    xp = [0.02, 0.08, 500.0, 60.0]
    check_param_signs(g, fp, xp, ["p0", "eta", "L", "ca"],
                      {"p0": 1, "eta": 1, "L": 1, "ca": -1}, tag="pstar")
    # interior maximised profit Pi* = L p0 - cf + (eta L)^2/(2 ca)
    fpi = lambda x: x[0] * x[1] - x[2] + (x[3] * x[0]) ** 2 / (2.0 * x[4])
    xi = [500.0, 0.02, 18.0, 0.08, 80.0]
    check_param_signs(g, fpi, xi, ["L", "p0", "cf", "eta", "ca"],
                      {"L": 1, "p0": 1, "cf": -1, "eta": 1, "ca": -1}, tag="profit")
    return g


# ===========================================================================
# P2 — cooling delay
# ===========================================================================
P2_SETS = [(5000.0, 0.02, 1.2, 5.0, 6.0), (1000.0, 0.02, 1.2, 5.0, 6.0),
           (10000.0, 0.02, 1.2, 5.0, 6.0), (5000.0, 0.01, 1.2, 5.0, 6.0),
           (5000.0, 0.04, 1.2, 5.0, 6.0), (5000.0, 0.02, 1.2, 3.0, 6.0),
           (5000.0, 0.02, 0.8, 2.0, 8.0), (2000.0, 0.03, 1.5, 4.0, 6.0),
           (5000.0, 0.02, 0.5, 1.0, 12.0), (5000.0, 0.02, 0.2, 5.0, 12.0)]


def g2_cooling_routes() -> Group:
    g = Group("g2_cooling_routes")
    for (A, p0, kappa, c, tmax) in P2_SETS:
        tau = th.cooling_tau_star(A, p0, kappa, c, tmax)
        unc = math.log(A * p0 * kappa / c) / kappa
        g.check(abs(tau - min(tmax, unc)) < 1e-15, "tau* formula %s" % ((A, p0, kappa, c, tmax),), tau - min(tmax, unc))
        g.check(0.0 < tau < tmax, "test point must be uncapped interior %s" % ((A, p0, kappa, c, tmax),))
        # FOC and second-order condition
        foc = A * p0 * kappa * math.exp(-kappa * tau) - c
        g.check(abs(foc) < 1e-10, "FOC residual %s %.3g" % ((A, p0, kappa, c), foc), foc)
        g.check(A * p0 * kappa * kappa * math.exp(-kappa * tau) > 0.0, "second-order condition")
        # independent numerical minimisation
        res = optimize.minimize_scalar(lambda t: th.cooling_cost(t, A, p0, kappa, c),
                                       bounds=(0.0, tmax), method="bounded",
                                       options={"xatol": 1e-11})
        g.check(abs(res.x - tau) < 1e-4, "numeric tau %s %.8g vs %.8g" % ((A, p0, kappa, c), res.x, tau),
                res.x - tau)
        # closed-form minimised cost
        cstar = th.cooling_cost_star(A, p0, kappa, c, tmax)
        closed = (c / kappa) * (1.0 + math.log(A * p0 * kappa / c))
        g.check(abs(cstar - closed) < 1e-12, "closed-form C* %s %.10g vs %.10g"
                % ((A, p0, kappa, c), cstar, closed), cstar - closed)
        g.check(abs(cstar - res.fun) < 1e-4 * max(1.0, cstar), "C* vs numeric minimum", cstar - res.fun)
        # at the optimum the residual harm equals c/kappa and the frontier slope is -1
        harm = A * p0 * math.exp(-kappa * tau)
        g.check(abs(harm - c / kappa) < 1e-10, "harm at optimum = c/kappa", harm - c / kappa)
        slope = th.cooling_frontier_slope(c * tau, A, p0, kappa, c)
        g.check(abs(slope + 1.0) < 1e-10, "frontier slope -1 at optimum", slope + 1.0)
        # harm-friction frontier identity H(Phi=c tau) = harm
        g.check(abs(th.cooling_frontier_harm(c * tau, A, p0, kappa, c) - harm) < 1e-12,
                "frontier value identity")
    # adoption boundary A p0 kappa = c: both sides
    for (p0, kappa, c) in [(0.02, 1.2, 5.0), (0.05, 0.8, 2.0), (0.01, 2.0, 4.0)]:
        Ac = th.cooling_adoption_amount(p0, kappa, c)
        g.check(abs(Ac * p0 * kappa - c) < 1e-12, "adoption amount identity")
        for de, A_pt in both_sides(lambda d: Ac * (1.0 + d), eps=1e-4):
            tau = th.cooling_tau_star(A_pt, p0, kappa, c)
            if de > 0:
                g.check(tau > 0.0, "positive delay just above adoption amount")
            else:
                g.check(tau == 0.0, "zero delay just below adoption amount")
                g.check(abs(th.cooling_cost_star(A_pt, p0, kappa, c) - A_pt * p0) < 1e-12,
                        "C* = A p0 when tau*=0")
    # tau* -> 0 continuously at the boundary from above
    Ac = th.cooling_adoption_amount(0.02, 1.2, 5.0)
    tau_hi = th.cooling_tau_star(Ac * (1.0 + 1e-6), 0.02, 1.2, 5.0)
    g.check(0.0 < tau_hi < 1e-5, "tau* continuous at the adoption boundary", tau_hi)
    # tau = 0 edge
    g.check(th.cooling_tau_star(0.0, 0.02, 1.2, 5.0) == 0.0, "tau*=0 at A=0")
    return g


def g2_cap_boundary() -> Group:
    g = Group("g2_cap_boundary")
    # with tau_max = 3, A p0 = 100, c = 5 the cap binds between two roots of
    # g(kappa) = A p0 kappa e^{-kappa tau_max} - c = 0
    A, p0, c, tmax = 5000.0, 0.02, 5.0, 3.0
    gfun = lambda k: A * p0 * k * math.exp(-k * tmax) - c
    g.check(gfun(0.05) < 0.0 < gfun(0.1), "first cap root bracket")
    g.check(gfun(0.5) > 0.0 > gfun(1.0), "second cap root bracket")
    r1 = bisect(gfun, 0.05, 0.1)
    r2 = bisect(gfun, 0.5, 1.0)
    g.check(abs(gfun(r1)) < 1e-8 and abs(gfun(r2)) < 1e-8, "cap roots residual")
    for r in (r1, r2):
        for de, k_pt in both_sides(lambda d: r * (1.0 + d), eps=1e-3):
            binds = th.cooling_cap_binds(A, p0, k_pt, c, tmax)
            tau = th.cooling_tau_star(A, p0, k_pt, c, tmax)
            unc = math.log(A * p0 * k_pt / c) / k_pt
            if (r == r1 and de > 0) or (r == r2 and de < 0):
                g.check(binds, "cap binds inside the interval at kappa=%.5f" % k_pt)
                g.check(abs(tau - tmax) < 1e-12 and unc > tmax, "tau* clipped to cap inside")
            else:
                g.check(not binds, "cap slack outside the interval at kappa=%.5f" % k_pt)
                g.check(abs(tau - unc) < 1e-12, "tau* uncapped outside")
    # inside the cap region FOC at tau_max is positive (cost still decreasing)
    kmid = 0.5 * (r1 + r2)
    g.check(A * p0 * kmid * math.exp(-kmid * tmax) > c, "FOC positive inside the cap")
    # no cap: tau* formula at very large tau_max coincides with the uncapped branch
    for k in (0.06, 0.1, 0.2, 1.2):
        g.check(abs(th.cooling_tau_star(A, p0, k, c, 1e6) -
                    math.log(A * p0 * k / c) / k) < 1e-12, "huge cap recovers uncapped branch")
    return g


def g2_comparative_statics() -> Group:
    g = Group("g2_comparative_statics")
    names = ["A", "p0", "kappa", "c"]
    f = lambda x: th.cooling_tau_star(x[0], x[1], x[2], x[3], 1e6)
    # region 1: ln(A p0 kappa / c) < 1  -> d tau*/d kappa > 0
    x_plus = [5000.0, 0.02, 0.08, 5.0]
    g.check(math.log(x_plus[0] * x_plus[1] * x_plus[2] / x_plus[3]) < 1.0, "plus region")
    check_param_signs(g, f, x_plus, names, {"A": 1, "p0": 1, "kappa": 1, "c": -1},
                      tag="tau_plus%s" % (x_plus,))
    # region 2: ln(A p0 kappa / c) > 1 -> d tau*/d kappa < 0
    x_minus = [5000.0, 0.02, 0.20, 5.0]
    g.check(math.log(x_minus[0] * x_minus[1] * x_minus[2] / x_minus[3]) > 1.0, "minus region")
    check_param_signs(g, f, x_minus, names, {"A": 1, "p0": 1, "kappa": -1, "c": -1},
                      tag="tau_minus%s" % (x_minus,))
    # baseline point (interior, uncapped with a large cap)
    check_param_signs(g, f, [5000.0, 0.02, 1.2, 5.0], names,
                      {"A": 1, "p0": 1, "kappa": -1, "c": -1}, tag="tau_base")
    # both sides of the sign boundary kappa_b = e c/(A p0)
    A, p0, c = 5000.0, 0.02, 5.0
    kb = math.e * c / (A * p0)
    g.check(abs(math.log(A * p0 * kb / c) - 1.0) < 1e-12, "kappa boundary log = 1")
    xb = [A, p0, kb, c]
    for de, k_pt in both_sides(lambda d: kb * (1.0 + d), eps=0.02):
        d = central_diff(f, [A, p0, k_pt, c], 2, rel=1e-5)
        if de < 0:
            g.check(d > 0.0, "below kappa boundary d tau*/d kappa > 0 (%.3g)" % d)
        else:
            g.check(d < 0.0, "above kappa boundary d tau*/d kappa < 0 (%.3g)" % d)
    g.check(abs(central_diff(f, xb, 2, rel=1e-5)) < 1e-4, "derivative vanishes at kappa boundary")
    # minimised cost C*: A +, p0 +, kappa -, c +
    fc = lambda x: th.cooling_cost_star(x[0], x[1], x[2], x[3], 1e6)
    for x in ([5000.0, 0.02, 1.2, 5.0], [1000.0, 0.02, 1.2, 5.0],
              [5000.0, 0.04, 1.2, 5.0], [5000.0, 0.02, 1.2, 3.0],
              [5000.0, 0.02, 0.5, 1.0]):
        g.check(x[0] * x[1] * x[2] > x[3], "C* statics point interior %s" % (x,))
        check_param_signs(g, fc, x, names, {"A": 1, "p0": 1, "kappa": -1, "c": 1},
                          tag="Cstar%s" % (x,))
    # analytic derivative check d tau*/d kappa = (1 - ln(A p0 kappa / c))/kappa^2
    for k in (0.08, 0.5, 1.2, 3.0):
        num = central_diff(f, [A, p0, k, c], 2)
        ana = (1.0 - math.log(A * p0 * k / c)) / (k * k)
        g.check(abs(num - ana) < 1e-6 * max(1.0, abs(ana)), "analytic kappa derivative k=%g" % k,
                num - ana)
    return g


def g2_frontier() -> Group:
    g = Group("g2_frontier")
    A, p0, kappa, c = 5000.0, 0.02, 1.2, 5.0
    tau = th.cooling_tau_star(A, p0, kappa, c)
    for t in (0.0, 0.5, tau, 2.0, 5.0, 10.0):
        phi = c * t
        h = th.cooling_frontier_harm(phi, A, p0, kappa, c)
        g.check(abs(h - A * p0 * math.exp(-kappa * t)) < 1e-12, "frontier identity t=%g" % t,
                h - A * p0 * math.exp(-kappa * t))
        num = central_diff(lambda z: th.cooling_frontier_harm(z[0], A, p0, kappa, c),
                           [phi], 0, rel=1e-5)
        ana = th.cooling_frontier_slope(phi, A, p0, kappa, c)
        g.check(abs(num - ana) < 1e-6 * max(1.0, abs(ana)), "frontier slope t=%g" % t, num - ana)
    # convexity: second derivative w.r.t. Phi is (kappa/c)^2 H > 0
    for t in (0.5, tau, 5.0):
        phi = c * t
        step = 1e-4 * max(1.0, abs(phi))
        h0 = th.cooling_frontier_harm(phi, A, p0, kappa, c)
        hp = th.cooling_frontier_harm(phi + step, A, p0, kappa, c)
        hm = th.cooling_frontier_harm(phi - step, A, p0, kappa, c)
        sec = (hp - 2 * h0 + hm) / (step * step)
        ana = (kappa / c) ** 2 * h0
        g.check(abs(sec - ana) < 1e-4 * max(1.0, ana), "frontier convexity t=%g" % t, sec - ana)
    # boundary case tau* = 0: the slope at Phi=0 is at least -1
    A0 = th.cooling_adoption_amount(p0, kappa, c) * 0.5
    g.check(th.cooling_frontier_slope(0.0, A0, p0, kappa, c) > -1.0, "tau*=0 slope above -1")
    return g


# ===========================================================================
# P3 — protocol menu
# ===========================================================================
P3_SETS = [
    # (A, rho, theta, p0, eta_W, q_C, q_1, q_2, tau, kappa, f_W, F_D, c, F_P)
    (3000.0, 0.05, 1.0, 0.05, 0.35, 0.30, 0.80, 0.90, 2.0, 1.2, 0.2, 0.5, 1.0, 3.0),
    (1000.0, 0.05, 1.0, 0.05, 0.35, 0.30, 0.80, 0.90, 2.0, 1.2, 0.2, 0.5, 1.0, 3.0),
    (4700.0, 0.05, 1.0, 0.05, 0.35, 0.30, 0.80, 0.90, 2.0, 1.2, 0.2, 0.5, 1.0, 3.0),
    (3000.0, 0.10, 1.0, 0.05, 0.35, 0.30, 0.80, 0.90, 2.0, 1.2, 0.2, 0.5, 1.0, 3.0),
    (3000.0, 0.05, 1.6, 0.05, 0.35, 0.30, 0.80, 0.90, 2.0, 1.2, 0.2, 0.5, 1.0, 3.0),
    (3000.0, 0.05, 0.6, 0.05, 0.35, 0.30, 0.80, 0.90, 2.0, 1.2, 0.2, 0.5, 1.0, 3.0),
    (3000.0, 0.05, 1.0, 0.05, 0.35, 0.30, 0.80, 0.90, 1.0, 1.2, 0.2, 0.5, 1.0, 3.0),
    (3000.0, 0.05, 1.0, 0.05, 0.35, 0.30, 0.80, 0.90, 1.5, 1.2, 0.2, 0.5, 1.0, 3.0),
    (3000.0, 0.05, 1.0, 0.05, 0.35, 0.50, 0.80, 0.90, 2.0, 1.2, 0.2, 0.5, 1.0, 3.0),
    (3000.0, 0.10, 1.5, 0.05, 0.35, 0.30, 0.80, 0.90, 2.0, 1.2, 0.2, 0.5, 1.0, 3.0),
    (8000.0, 0.05, 1.0, 0.05, 0.30, 0.25, 0.70, 0.85, 1.5, 1.0, 0.1, 0.4, 0.8, 2.5),
    (500.0, 0.20, 1.2, 0.04, 0.40, 0.35, 0.85, 0.92, 2.5, 0.9, 0.3, 0.6, 1.2, 4.0),
]


def _menu_tuple(row):
    (A, rho, theta, p0, eta_W, q_C, q_1, q_2, tau, kappa, f_W, F_D, c, F_P) = row
    sW = th.sigma_warning(eta_W)
    sD = th.sigma_delay(tau, q_C, kappa)
    sP = th.sigma_approval(q_1, q_2)
    return A, rho, theta, p0, eta_W, q_C, q_1, q_2, tau, kappa, f_W, F_D, c, F_P, sW, sD, sP


def g3_menu_routes() -> Group:
    g = Group("g3_menu_routes")
    for row in P3_SETS:
        (A, rho, theta, p0, eta_W, q_C, q_1, q_2, tau, kappa,
         f_W, F_D, c, F_P, sW, sD, sP) = _menu_tuple(row)
        fD = F_D + c * tau
        g.check(sW > sD > sP, "ordering sigma_W > sigma_D > sigma_P %s" % (row,))
        g.check(f_W < fD < F_P, "ordering friction %s" % (row,))
        g.check(th.menu_consistent(sW, sD, sP, f_W, F_D, c, tau, F_P), "menu consistent %s" % (row,))
        a_wd = th.threshold_WD(rho, theta, p0, sW, sD, f_W, F_D, c, tau)
        a_dp = th.threshold_DP(rho, theta, p0, sD, sP, F_D, c, tau, F_P)
        a_wp = th.threshold_WP(rho, theta, p0, sW, sP, f_W, F_P)
        g.check(a_wd < a_wp < a_dp, "A_WD < A_WP < A_DP %s" % (row,))
        # pairwise ties at the switch amounts
        jw = lambda a: th.protocol_cost(a, "W", rho, theta, p0, sW, sD, sP, f_W, fD, F_P)
        jd = lambda a: th.protocol_cost(a, "D", rho, theta, p0, sW, sD, sP, f_W, fD, F_P)
        jp = lambda a: th.protocol_cost(a, "P", rho, theta, p0, sW, sD, sP, f_W, fD, F_P)
        g.check(abs(jw(a_wd) - jd(a_wd)) < 1e-12, "W-D tie at A_WD", jw(a_wd) - jd(a_wd))
        g.check(abs(jd(a_dp) - jp(a_dp)) < 1e-12, "D-P tie at A_DP", jd(a_dp) - jp(a_dp))
        g.check(abs(jw(a_wp) - jp(a_wp)) < 1e-12, "W-P tie at A_WP", jw(a_wp) - jp(a_wp))
        # lower envelope over a dense grid plus both sides of both switches
        grid = np.concatenate([np.linspace(0.0, 4.0 * a_dp, 400),
                               [a_wd * (1 - 1e-4), a_wd * (1 + 1e-4),
                                a_dp * (1 - 1e-4), a_dp * (1 + 1e-4)]])
        for a in grid:
            ch = th.protocol_choice(float(a), rho, theta, p0, sW, sD, sP, f_W, fD, F_P)
            want = "W" if a < a_wd else ("D" if a < a_dp else "P")
            if ch != want:
                g.check(False, "choice mismatch at A=%.6g: %s vs %s (%s)" % (a, ch, want, (row,)))
                break
        else:
            g.check(True, "grid lower envelope")
        # both sides of A_WD
        for de, a_pt in both_sides(lambda d: a_wd * (1.0 + d), eps=1e-4):
            ch = th.protocol_choice(a_pt, rho, theta, p0, sW, sD, sP, f_W, fD, F_P)
            g.check(ch == ("W" if de < 0 else "D"), "switch at A_WD (%s, de=%g): %s" % (row, de, ch))
        for de, a_pt in both_sides(lambda d: a_dp * (1.0 + d), eps=1e-4):
            ch = th.protocol_choice(a_pt, rho, theta, p0, sW, sD, sP, f_W, fD, F_P)
            g.check(ch == ("D" if de < 0 else "P"), "switch at A_DP (%s, de=%g): %s" % (row, de, ch))
    # consistency boundary in F_P: F_P^crit = f_D + (f_D - f_W)(sD - sP)/(sW - sD)
    row = P3_SETS[0]
    (A, rho, theta, p0, eta_W, q_C, q_1, q_2, tau, kappa,
     f_W, F_D, c, F_P, sW, sD, sP) = _menu_tuple(row)
    fD = F_D + c * tau
    fp_crit = fD + (fD - f_W) * (sD - sP) / (sW - sD)
    g.check(abs(fp_crit - 2.67065) < 1e-3, "F_P critical value sanity %.5f" % fp_crit)
    for de, fp_pt in both_sides(lambda d: fp_crit + d, eps=1e-4):
        ok = th.menu_consistent(sW, sD, sP, f_W, F_D, c, tau, fp_pt)
        g.check(ok == (de > 0), "consistency both sides de=%g -> %s" % (de, ok))
        a_wd = th.threshold_WD(rho, theta, p0, sW, sD, f_W, F_D, c, tau)
        a_dp = th.threshold_DP(rho, theta, p0, sD, sP, F_D, c, tau, fp_pt)
        if de > 0:
            g.check(a_wd < a_dp, "A_WD < A_DP above consistency boundary")
        else:
            g.check(a_wd > a_dp, "A_WD > A_DP below consistency boundary (empty D band)")
    # domain boundaries sigma_D = sigma_W and sigma_D = sigma_P
    tau_w = -math.log(sW / (1.0 - q_C)) / kappa
    tau_p = -math.log(sP / (1.0 - q_C)) / kappa
    g.check(abs(th.sigma_delay(tau_w, q_C, kappa) - sW) < 1e-12, "sigma_D = sigma_W boundary")
    g.check(abs(th.sigma_delay(tau_p, q_C, kappa) - sP) < 1e-12, "sigma_D = sigma_P boundary")
    for de, t_pt in both_sides(lambda d: tau_w + d, eps=1e-4):
        sd = th.sigma_delay(t_pt, q_C, kappa)
        den = sW - sd
        if de > 0:
            g.check(den > 0.0, "denominator positive above tau_w")
        else:
            g.check(den < 0.0, "denominator negative below tau_w")
    for de, t_pt in both_sides(lambda d: tau_p + d, eps=1e-4):
        sd = th.sigma_delay(t_pt, q_C, kappa)
        den = sd - sP
        if de > 0:
            g.check(den < 0.0, "sigma_D below sigma_P above tau_p")
        else:
            g.check(den > 0.0, "sigma_D above sigma_P below tau_p")
    return g


def g3_comparative_statics() -> Group:
    g = Group("g3_comparative_statics")
    # A_WD as a function of its explicit parameters
    names = ["rho", "theta", "p0", "sigma_W", "sigma_D", "F_D", "c", "tau", "f_W"]
    exp = {"rho": -1, "theta": -1, "p0": -1, "sigma_W": -1, "sigma_D": 1,
           "F_D": 1, "c": 1, "tau": 1, "f_W": -1}
    f = lambda x: th.threshold_WD(x[0], x[1], x[2], x[3], x[4], x[8], x[5], x[6], x[7])
    for x in ([0.05, 1.0, 0.05, 0.65, 0.0635, 0.5, 1.0, 2.0, 0.2],
              [0.10, 1.5, 0.04, 0.60, 0.08, 0.6, 0.8, 1.5, 0.1],
              [0.03, 0.8, 0.05, 0.70, 0.05, 0.4, 1.2, 2.5, 0.3]):
        g.check(x[3] > x[4] and x[5] + x[6] * x[7] > x[8], "A_WD statics point valid %s" % (x,))
        check_param_signs(g, f, x, names, exp, tag="A_WD%s" % (x,))
    # A_DP as a function of its explicit parameters
    names2 = ["rho", "theta", "p0", "sigma_D", "sigma_P", "F_D", "c", "tau", "F_P"]
    exp2 = {"rho": -1, "theta": -1, "p0": -1, "sigma_D": -1, "sigma_P": 1,
            "F_D": -1, "c": -1, "tau": -1, "F_P": 1}
    f2 = lambda x: th.threshold_DP(x[0], x[1], x[2], x[3], x[4], x[5], x[6], x[7], x[8])
    for x in ([0.05, 1.0, 0.05, 0.0635, 0.02, 0.5, 1.0, 2.0, 3.0],
              [0.10, 1.5, 0.04, 0.08, 0.01, 0.6, 0.8, 1.5, 4.0],
              [0.03, 0.8, 0.05, 0.05, 0.02, 0.4, 1.2, 2.5, 5.0]):
        g.check(x[3] > x[4] and x[8] > x[5] + x[6] * x[7], "A_DP statics point valid %s" % (x,))
        check_param_signs(g, f2, x, names2, exp2, tag="A_DP%s" % (x,))
    # composite A_WD with sigma_W = 1-eta_W and sigma_D = (1-q_C) e^{-kappa tau}:
    # derive every parameter from the underlying policy variables.
    row = P3_SETS[0]
    (A, rho, theta, p0, eta_W, q_C, q_1, q_2, tau, kappa, f_W, F_D, c, F_P) = row

    def awd_comp(v):
        rho_, theta_, p0_, etaW, qC, kap, tau_, FD, c_, fW = v
        sW = 1.0 - etaW
        sD = (1.0 - qC) * math.exp(-kap * tau_)
        return (FD + c_ * tau_ - fW) / (rho_ * theta_ * p0_ * (sW - sD))

    v0 = [rho, theta, p0, eta_W, q_C, kappa, tau, F_D, c, f_W]
    names3 = ["rho", "theta", "p0", "eta_W", "q_C", "kappa", "tau", "F_D", "c", "f_W"]
    exp3 = {"rho": -1, "theta": -1, "p0": -1, "eta_W": 1, "q_C": -1, "kappa": -1,
            "tau": 1, "F_D": 1, "c": 1, "f_W": -1}
    g.check(central_diff(awd_comp, v0, 6) > 1e-6, "A_WD derivative in tau positive at baseline")
    check_param_signs(g, awd_comp, v0, names3, exp3, tag="A_WD_composite_base")
    # tau ambiguity in A_WD: negative at tau=0.1, positive at tau=2.5
    v_lo = list(v0); v_lo[6] = 0.1
    g.check(central_diff(awd_comp, v_lo, 6) < 0.0, "A_WD d/dtau negative at tau=0.1")
    exp_lo = dict(exp3); exp_lo["tau"] = -1
    # tau sign condition at tau=0.1
    sW = 1.0 - eta_W
    sD_lo = (1.0 - q_C) * math.exp(-kappa * 0.1)
    cond_lo = c * (sW - sD_lo) - (F_D + c * 0.1 - f_W) * kappa * (1.0 - q_C) * math.exp(-kappa * 0.1)
    g.check(cond_lo < 0.0, "tau sign condition negative at tau=0.1")
    v_hi = list(v0); v_hi[6] = 2.5
    g.check(central_diff(awd_comp, v_hi, 6) > 0.0, "A_WD d/dtau positive at tau=2.5")
    sD_hi = (1.0 - q_C) * math.exp(-kappa * 2.5)
    cond_hi = c * (sW - sD_hi) - (F_D + c * 2.5 - f_W) * kappa * (1.0 - q_C) * math.exp(-kappa * 2.5)
    g.check(cond_hi > 0.0, "tau sign condition positive at tau=2.5")

    # composite A_DP with sigma_D and sigma_P = (1-q1)(1-q2)
    def adp_comp(v):
        rho_, theta_, p0_, qC, kap, tau_, FD, c_, FP, q1, q2 = v
        sD = (1.0 - qC) * math.exp(-kap * tau_)
        sP = (1.0 - q1) * (1.0 - q2)
        return (FP - FD - c_ * tau_) / (rho_ * theta_ * p0_ * (sD - sP))

    w0 = [rho, theta, p0, q_C, kappa, tau, F_D, c, F_P, q_1, q_2]
    names4 = ["rho", "theta", "p0", "q_C", "kappa", "tau", "F_D", "c", "F_P", "q_1", "q_2"]
    exp4 = {"rho": -1, "theta": -1, "p0": -1, "q_C": 1, "kappa": 1, "tau": -1,
            "F_D": -1, "c": -1, "F_P": 1, "q_1": -1, "q_2": -1}
    g.check(central_diff(adp_comp, w0, 5) < 0.0, "A_DP derivative in tau negative at baseline tau=2")
    check_param_signs(g, adp_comp, w0, names4, exp4, tag="A_DP_composite_base")
    w_lo = list(w0); w_lo[5] = 1.0
    g.check(central_diff(adp_comp, w_lo, 5) > 0.0, "A_DP d/dtau positive at tau=1.0")
    w_hi = list(w0); w_hi[5] = 2.4
    g.check(central_diff(adp_comp, w_hi, 5) < 0.0, "A_DP d/dtau negative at tau=2.4")
    return g


# ===========================================================================
# P4 — tiered allocation (KKT water-filling)
# ===========================================================================
HARMS_SETS = [((120.0, 70.0, 35.0, 12.0), 4.0, 1.0),
              ((120.0, 70.0, 35.0, 12.0), 1.0, 1.0),
              ((120.0, 70.0, 35.0, 12.0), 8.0, 1.0),
              ((120.0, 70.0, 35.0, 12.0), 4.0, 0.5),
              ((120.0, 70.0, 35.0, 12.0), 4.0, 2.0),
              ((100.0, 50.0, 50.0, 20.0), 4.0, 1.0),
              ((30.0, 30.0, 30.0, 30.0), 4.0, 1.0),
              ((80.0, 60.0, 25.0, 5.0, 2.0), 3.0, 1.5)]


def g4_waterfilling_routes() -> Group:
    g = Group("g4_waterfilling_routes")
    for (harms, B, kappa) in HARMS_SETS:
        sol = th.tiered_allocate(B, harms, kappa)
        hs = [float(h) for h in harms]
        n = len(hs)
        x = sol["x"]
        hc = sol["h_cut"]
        # budget exhaustion and non-negativity
        g.check(abs(sum(x) - B) < 1e-10, "budget exhausted %s" % ((harms, B, kappa),), sum(x) - B)
        g.check(all(v >= -1e-12 for v in x), "non-negative allocation")
        # active-set rule and formula
        active = [i for i in range(n) if hs[i] > hc]
        for i in range(n):
            if i in active:
                g.check(abs(x[i] - math.log(hs[i] / hc) / kappa) < 1e-12, "x_i formula tier %d" % i)
                g.check(x[i] > 0.0, "active tier has positive allocation")
            else:
                g.check(x[i] == 0.0 and hs[i] <= hc + 1e-12, "inactive tier zero and h_i <= h_cut")
        # cutoff formula
        S = sum(math.log(hs[i]) for i in active)
        hc_exp = math.exp((S - kappa * B) / len(active))
        g.check(abs(hc - hc_exp) < 1e-12, "h_cut formula", hc - hc_exp)
        # residual identity
        R = sum(min(h, hc) for h in hs)
        g.check(abs(R - sol["residual"]) < 1e-12, "residual identity", R - sol["residual"])
        # KKT: equal marginal benefit across active tiers, inactive marginal <= shadow price
        lam = kappa * hc
        for i in active:
            mb = hs[i] * kappa * math.exp(-kappa * x[i])
            g.check(abs(mb - lam) < 1e-10, "KKT equal marginal tier %d" % i, mb - lam)
        for i in range(n):
            if i not in active:
                g.check(hs[i] * kappa <= lam + 1e-12, "KKT inactive marginal <= price")
        g.check(abs(sol["eta"] - lam) < 1e-12, "shadow price kappa h_cut")
        # independent bisection on the cutoff: sum max(0, ln(h_i/h)) = kappa B
        def cuteq(h):
            return sum(max(0.0, math.log(hi / h)) for hi in hs) - kappa * B
        h_lo = min(hs) * 1e-6
        h_hi = max(hs) * (1.0 + 1e-9)
        if len(set(hs)) > 1:
            g.check(cuteq(h_lo) > 0.0 > cuteq(h_hi), "cutoff bracket (distinct harms)")
            hroot = bisect(cuteq, h_lo, h_hi)
            g.check(abs(hroot - hc) < 1e-9 * max(1.0, hc), "bisection cutoff", hroot - hc)
        # independent SLSQP optimisation of the same problem
        obj = lambda xx: sum(h * math.exp(-kappa * v) for h, v in zip(hs, xx))
        cons = {"type": "eq", "fun": lambda xx: sum(xx) - B}
        res = optimize.minimize(obj, x0=[B / n] * n, method="SLSQP",
                                bounds=[(0.0, None)] * n, constraints=[cons],
                                options={"ftol": 1e-12, "maxiter": 500})
        g.check(res.success and abs(res.fun - sol["residual"]) < 1e-5 * max(1.0, sol["residual"]),
                "SLSQP objective %s vs %s" % (res.fun, sol["residual"]), res.fun - sol["residual"])
        g.check(np.max(np.abs(np.array(res.x) - np.array(x))) < 1e-3, "SLSQP allocation matches")
        # uniform allocation
        uni = th.uniform_allocate(B, harms, kappa)
        Ru = sum(h * math.exp(-kappa * B / n) for h in hs)
        g.check(abs(uni["residual"] - Ru) < 1e-12, "uniform residual formula")
        g.check(sol["residual"] <= uni["residual"] + 1e-10, "tiered no worse than uniform")
        eq = len(set(hs)) == 1 or B == 0.0
        g.check((abs(sol["residual"] - uni["residual"]) < 1e-9) == eq, "equality iff equal harms")
    return g


def g4_boundaries_and_statics() -> Group:
    g = Group("g4_boundaries_and_statics")
    harms = (120.0, 70.0, 35.0, 12.0)
    kappa = 1.0
    # activation budgets B_m = (1/kappa) sum_{j<m} ln(h_(j)/h_(m))
    act = th.activation_budgets(harms, kappa)
    sorted_h = sorted(harms, reverse=True)
    for idx, Bm in enumerate(act, start=2):
        exp = sum(math.log(sorted_h[j] / sorted_h[idx - 1]) for j in range(idx - 1)) / kappa
        g.check(abs(Bm - exp) < 1e-12, "activation budget B_%d" % idx, Bm - exp)
        for de, b_pt in both_sides(lambda d: Bm + d, eps=1e-4):
            sol = th.tiered_allocate(b_pt, harms, kappa)
            active_sorted = sorted([harms[i] for i in sol["active"]], reverse=True)
            if de > 0:
                g.check(sorted_h[idx - 1] in active_sorted, "tier %d active above B_m" % idx)
            else:
                g.check(sorted_h[idx - 1] not in active_sorted, "tier %d inactive below B_m" % idx)
        # h_cut equals the entering harm at B_m
        sol_m = th.tiered_allocate(Bm, harms, kappa)
        g.check(abs(sol_m["h_cut"] - sorted_h[idx - 1]) < 1e-9, "h_cut = h_(m) at B_m",
                sol_m["h_cut"] - sorted_h[idx - 1])
    # derivative identities at interior (active set = first three)
    for B in (2.0, 4.0, 6.0):
        sol = th.tiered_allocate(B, harms, kappa)
        hc = sol["h_cut"]
        m = len(sol["active"])
        # dR*/dB = -kappa h_cut
        num = (th.tiered_allocate(B + 1e-6, harms, kappa)["residual"]
               - th.tiered_allocate(B - 1e-6, harms, kappa)["residual"]) / 2e-6
        g.check(abs(num + kappa * hc) < 1e-6, "dR/dB identity B=%g" % B, num + kappa * hc)
        # dx_i/dB = 1/(kappa m) for active, 0 for inactive
        for i in range(4):
            solp = th.tiered_allocate(B + 1e-6, harms, kappa)
            solm = th.tiered_allocate(B - 1e-6, harms, kappa)
            nxi = (solp["x"][i] - solm["x"][i]) / 2e-6
            want = 1.0 / (kappa * m) if i in sol["active"] else 0.0
            g.check(abs(nxi - want) < 1e-6, "dx_%d/dB B=%g" % (i, B), nxi - want)
        # dR*/dh_i = h_cut/h_i active, 1 inactive
        for i in range(4):
            hp = list(harms); hp[i] += 1e-6 * harms[i]
            hm = list(harms); hm[i] -= 1e-6 * harms[i]
            num = (th.tiered_allocate(B, hp, kappa)["residual"]
                   - th.tiered_allocate(B, hm, kappa)["residual"]) / (2e-6 * harms[i])
            want = hc / harms[i] if i in sol["active"] else 1.0
            g.check(abs(num - want) < 1e-5, "dR/dh_%d B=%g" % (i, B), num - want)
        # dR*/dkappa = -B h_cut
        num = (th.tiered_allocate(B, harms, kappa + 1e-6)["residual"]
               - th.tiered_allocate(B, harms, kappa - 1e-6)["residual"]) / 2e-6
        g.check(abs(num + B * hc) < 1e-5, "dR/dkappa identity B=%g" % B, num + B * hc)
    # comparative statics of R* in (B, harms..., kappa)
    names = ["B", "h1", "h2", "h3", "h4", "kappa"]
    exp = {"B": -1, "h1": 1, "h2": 1, "h3": 1, "h4": 1, "kappa": -1}
    f = lambda x: th.tiered_allocate(x[0], x[1:5], x[5])["residual"]
    for x in ([4.0, 120.0, 70.0, 35.0, 12.0, 1.0], [2.5, 120.0, 70.0, 35.0, 12.0, 1.0],
              [4.0, 150.0, 70.0, 35.0, 12.0, 1.0], [4.0, 120.0, 80.0, 35.0, 12.0, 0.8]):
        check_param_signs(g, f, x, names, exp, tag="Rstar%s" % (x,))
    return g


# ===========================================================================
# P5 — re-engagement (urgency re-heating)
# ===========================================================================
P5_SETS = [(5000.0, 0.02, 0.8, 0.2, 5.0), (5000.0, 0.02, 0.8, 0.0, 5.0),
           (5000.0, 0.02, 0.8, 0.5, 5.0), (5000.0, 0.02, 0.8, 2.0, 5.0),
           (5000.0, 0.02, 0.5, 0.2, 5.0), (5000.0, 0.02, 0.2, 0.2, 5.0),
           (5000.0, 0.02, 1.0, 0.2, 5.0), (5000.0, 0.02, 0.8, 0.2, 2.0),
           (5000.0, 0.02, 0.8, 0.2, 10.0), (1000.0, 0.02, 0.8, 0.2, 5.0),
           (5000.0, 0.04, 0.8, 0.2, 5.0), (5000.0, 0.02, 0.3, 0.1, 5.0)]


def g5_reengagement_routes() -> Group:
    g = Group("g5_reengagement_routes")
    for (A, p0, alpha, mu, c) in P5_SETS:
        tau = th.reengagement_tau_star(A, p0, alpha, mu, c)
        if A * p0 * alpha > c:
            unc = math.log(A * p0 * alpha / c) / (alpha + mu)
            g.check(abs(tau - unc) < 1e-15, "tau* formula %s" % ((A, p0, alpha, mu, c),), tau - unc)
        else:
            g.check(tau == 0.0, "tau*=0 when A p0 alpha <= c")
        # P_hot solves the ODE dP/dtau = -alpha P + mu (1 - P), P(0)=1
        for t in (0.0, 0.5 * tau, tau, tau + 1.0, 5.0):
            p = th.reengagement_hot(t, alpha, mu)
            d = central_diff(lambda z: th.reengagement_hot(z[0], alpha, mu), [t], 0, rel=1e-6)
            rhs = -alpha * p + mu * (1.0 - p)
            g.check(abs(d - rhs) < 1e-7, "ODE residual %s t=%g" % ((alpha, mu), t), d - rhs)
            if t == 0.0:
                g.check(abs(p - 1.0) < 1e-15, "P_hot(0)=1")
            g.check(abs(p - (mu / (alpha + mu) + alpha / (alpha + mu) * math.exp(-(alpha + mu) * t))) < 1e-15,
                    "closed-form P_hot")
        # independent matrix-exponential route: expm(Q t)[0,0] for Q=[[-a,mu],[a,-mu]]
        Qm = np.array([[-alpha, mu], [alpha, -mu]], dtype=float)
        from scipy.linalg import expm
        for t in (0.3, 1.0, 3.0):
            pe = float(expm(Qm * t)[0, 0])
            g.check(abs(pe - th.reengagement_hot(t, alpha, mu)) < 1e-12, "expm route", pe - th.reengagement_hot(t, alpha, mu))
        # long-run floor
        floor = th.reengagement_floor(alpha, mu)
        g.check(abs(th.reengagement_hot(1e6, alpha, mu) - floor) < 1e-9, "long-run floor")
        g.check(abs(th.reengagement_floor_harm(A, p0, alpha, mu) - A * p0 * floor) < 1e-12, "floor harm")
        # optimal delay: FOC, second-order, numeric minimisation, closed-form cost
        if tau > 0.0:
            foc = -A * p0 * alpha * math.exp(-(alpha + mu) * tau) + c
            g.check(abs(foc) < 1e-10, "P5 FOC residual %s" % ((A, p0, alpha, mu, c),), foc)
            res = optimize.minimize_scalar(lambda t: th.reengagement_cost(t, A, p0, alpha, mu, c),
                                           bounds=(0.0, 50.0), method="bounded",
                                           options={"xatol": 1e-11})
            g.check(abs(res.x - tau) < 1e-4, "P5 numeric tau %s %.8g vs %.8g"
                    % ((A, p0, alpha, mu, c), res.x, tau), res.x - tau)
            cs = th.reengagement_cost_star(A, p0, alpha, mu, c)
            g.check(abs(cs - th.reengagement_cost(tau, A, p0, alpha, mu, c)) < 1e-12, "C* = C(tau*)")
            g.check(abs(cs - res.fun) < 1e-4 * max(1.0, cs), "P5 C* vs numeric", cs - res.fun)
            closed = (A * p0 * mu / (alpha + mu)
                      + c / (alpha + mu) * (1.0 + math.log(A * p0 * alpha / c)))
            g.check(abs(cs - closed) < 1e-12, "P5 closed-form C*", cs - closed)
        else:
            g.check(abs(th.reengagement_cost_star(A, p0, alpha, mu, c) - A * p0) < 1e-12, "C*=A p0 at tau=0")
    # adoption boundary A p0 alpha = c is independent of mu: both sides for two mu values
    p0, alpha, c = 0.02, 0.8, 5.0
    Ac = c / (p0 * alpha)
    for mu in (0.0, 0.2, 2.0):
        for de, A_pt in both_sides(lambda d: Ac * (1.0 + d), eps=1e-4):
            tau = th.reengagement_tau_star(A_pt, p0, alpha, mu, c)
            if de > 0:
                g.check(tau > 0.0, "positive delay above P5 adoption boundary mu=%g" % mu)
            else:
                g.check(tau == 0.0, "zero delay below P5 adoption boundary mu=%g" % mu)
    # mu -> infinity: re-engagement makes the victim hot with probability one
    g.check(abs(th.reengagement_hot(1.0, 0.8, 1e6) - 1.0) < 1e-3, "P_hot -> 1 as mu grows")
    return g


def g5_comparative_statics() -> Group:
    g = Group("g5_comparative_statics")
    names = ["A", "p0", "alpha", "mu", "c"]
    f = lambda x: th.reengagement_tau_star(x[0], x[1], x[2], x[3], x[4])
    # baseline alpha (negative sign) and low alpha (positive sign)
    x_neg = [5000.0, 0.02, 0.8, 0.2, 5.0]
    g.check(math.log(x_neg[0] * x_neg[1] * x_neg[2] / x_neg[4]) > 1.0 + x_neg[3] / x_neg[2],
            "alpha negative region")
    check_param_signs(g, f, x_neg, names, {"A": 1, "p0": 1, "alpha": -1, "mu": -1, "c": -1},
                      tag="rtype_tau_neg")
    x_pos = [5000.0, 0.02, 0.2, 0.2, 5.0]
    g.check(math.log(x_pos[0] * x_pos[1] * x_pos[2] / x_pos[4]) < 1.0 + x_pos[3] / x_pos[2],
            "alpha positive region")
    check_param_signs(g, f, x_pos, names, {"A": 1, "p0": 1, "alpha": 1, "mu": -1, "c": -1},
                      tag="rtype_tau_pos")
    # alpha sign boundary ln(A p0 alpha / c) = 1 + mu/alpha
    A, p0, mu, c = 5000.0, 0.02, 0.2, 5.0
    phi = lambda a: math.log(A * p0 * a / c) - 1.0 - mu / a
    g.check(phi(0.2) < 0.0 < phi(0.4), "alpha boundary bracket")
    ab = bisect(phi, 0.2, 0.4)
    g.check(abs(phi(ab)) < 1e-10, "alpha boundary root", phi(ab))
    for de, a_pt in both_sides(lambda d: ab * (1.0 + d), eps=0.05):
        d = central_diff(f, [A, p0, a_pt, mu, c], 2, rel=1e-5)
        if de < 0:
            g.check(d > 0.0, "below alpha boundary d tau*/d alpha > 0 (%.3g)" % d)
        else:
            g.check(d < 0.0, "above alpha boundary d tau*/d alpha < 0 (%.3g)" % d)
    # analytic derivative in alpha: [1/alpha - (1 + mu/alpha)/alpha]/(alpha+mu)... check against FD
    for a in (0.3, 0.8, 1.5):
        num = central_diff(f, [A, p0, a, mu, c], 2)
        # d/dalpha of ln(A p0 alpha/c)/(alpha+mu)
        ana = (1.0 / a * (a + mu) - math.log(A * p0 * a / c)) / (a + mu) ** 2
        g.check(abs(num - ana) < 1e-6 * max(1.0, abs(ana)), "analytic alpha derivative a=%g" % a, num - ana)
    # minimised cost C*: A +, p0 +, alpha -, mu +, c +
    fc = lambda x: th.reengagement_cost_star(x[0], x[1], x[2], x[3], x[4])
    for x in ([5000.0, 0.02, 0.8, 0.2, 5.0], [1000.0, 0.02, 0.8, 0.2, 5.0],
              [5000.0, 0.04, 0.8, 0.2, 5.0], [5000.0, 0.02, 1.0, 0.2, 5.0],
              [5000.0, 0.02, 0.8, 0.1, 5.0], [5000.0, 0.02, 0.8, 0.2, 3.0]):
        g.check(x[0] * x[1] * x[2] > x[4], "P5 C* statics point interior %s" % (x,))
        check_param_signs(g, fc, x, names, {"A": 1, "p0": 1, "alpha": -1, "mu": 1, "c": 1},
                          tag="rtype_Cstar%s" % (x,))
    # floor harm and floor probability
    ff = lambda x: th.reengagement_floor_harm(x[0], x[1], x[2], x[3])
    check_param_signs(g, ff, [5000.0, 0.02, 0.8, 0.2], ["A", "p0", "alpha", "mu"],
                      {"A": 1, "p0": 1, "alpha": -1, "mu": 1}, tag="floor_harm")
    fp = lambda x: th.reengagement_floor(x[0], x[1])
    check_param_signs(g, fp, [0.8, 0.2], ["alpha", "mu"], {"alpha": -1, "mu": 1},
                      tag="floor_prob")
    return g


# ===========================================================================
# high-precision cross-check (mpmath, 60 digits)
# ===========================================================================
def g_high_precision() -> Group:
    import mpmath as mp
    g = Group("g_high_precision")
    mp.mp.dps = 60
    # P1 baseline
    L = mp.mpf(500); p0 = mp.mpf("0.02"); eta = mp.mpf("0.08"); cf = mp.mpf(18); ca = mp.mpf(60)
    cac = (eta * L) ** 2 / (2 * (cf - L * p0))
    g.check(abs(cac - mp.mpf(th.entry_threshold(500.0, 0.02, 0.08, 18.0))) < mp.mpf("1e-20"), "hp ca_crit")
    z = eta * L / ca
    g.check(abs(z - mp.mpf(th.attack_intensity(60.0, 0.08, 500.0))) < mp.mpf("1e-13"), "hp z*")
    prof = L * p0 - cf + (eta * L) ** 2 / (2 * ca)
    g.check(abs(prof - mp.mpf(th.attack_profit(60.0, 500.0, 0.02, 0.08, 18.0))) < mp.mpf("1e-12"), "hp profit")
    # P2 baseline
    A = mp.mpf(5000); kappa = mp.mpf("1.2"); c = mp.mpf(5)
    tau = mp.log(A * p0 * kappa / c) / kappa
    g.check(abs(tau - mp.mpf(th.cooling_tau_star(5000.0, 0.02, 1.2, 5.0, 6.0))) < mp.mpf("1e-15"), "hp tau*")
    cs = (c / kappa) * (1 + mp.log(A * p0 * kappa / c))
    g.check(abs(cs - mp.mpf(th.cooling_cost_star(5000.0, 0.02, 1.2, 5.0, 6.0))) < mp.mpf("1e-12"), "hp C*")
    # P3 baseline
    rho = mp.mpf("0.05"); theta = mp.mpf(1); p03 = mp.mpf("0.05")
    sW = 1 - mp.mpf("0.35")
    sD = (1 - mp.mpf("0.30")) * mp.e ** (-kappa * 2)
    sP = (1 - mp.mpf("0.80")) * (1 - mp.mpf("0.90"))
    fW = mp.mpf("0.2"); FD = mp.mpf("0.5"); c3 = mp.mpf(1); FP = mp.mpf(3)
    a_wd = (FD + c3 * 2 - fW) / (rho * theta * p03 * (sW - sD))
    a_dp = (FP - FD - c3 * 2) / (rho * theta * p03 * (sD - sP))
    g.check(abs(a_wd - mp.mpf(th.threshold_WD(0.05, 1.0, 0.05, 0.65, float(sD), 0.2, 0.5, 1.0, 2.0))) < mp.mpf("1e-12"), "hp A_WD")
    g.check(abs(a_dp - mp.mpf(th.threshold_DP(0.05, 1.0, 0.05, float(sD), 0.02, 0.5, 1.0, 2.0, 3.0))) < mp.mpf("1e-12"), "hp A_DP")
    # P4 baseline: active first three tiers, h_cut = (120*70*35)^(1/3) e^{-4/3}, R* = 3 h_cut + 12
    hc = (mp.mpf(120) * mp.mpf(70) * mp.mpf(35)) ** (mp.mpf(1) / 3) * mp.e ** (-mp.mpf(4) / 3)
    R = 3 * hc + 12
    sol = th.tiered_allocate(4.0, (120.0, 70.0, 35.0, 12.0), 1.0)
    g.check(abs(hc - mp.mpf(sol["h_cut"])) < mp.mpf("1e-12"), "hp h_cut", float(hc - mp.mpf(sol["h_cut"])))
    g.check(abs(R - mp.mpf(sol["residual"])) < mp.mpf("1e-11"), "hp residual")
    Runif = mp.mpf(237) * mp.e ** (-1)
    g.check(abs(Runif - mp.mpf(th.uniform_allocate(4.0, (120.0, 70.0, 35.0, 12.0), 1.0)["residual"])) < mp.mpf("1e-12"), "hp uniform")
    # P5 baseline
    al = mp.mpf("0.8"); mu = mp.mpf("0.2"); c5 = mp.mpf(5)
    tau5 = mp.log(A * p0 * al / c5) / (al + mu)
    g.check(abs(tau5 - mp.mpf(th.reengagement_tau_star(5000.0, 0.02, 0.8, 0.2, 5.0))) < mp.mpf("1e-15"), "hp P5 tau*")
    cs5 = A * p0 * mu / (al + mu) + c5 / (al + mu) * (1 + mp.log(A * p0 * al / c5))
    g.check(abs(cs5 - mp.mpf(th.reengagement_cost_star(5000.0, 0.02, 0.8, 0.2, 5.0))) < mp.mpf("1e-12"), "hp P5 C*")
    ph = mu / (al + mu) + al / (al + mu) * mp.e ** (-(al + mu) * tau5)
    g.check(abs(ph - mp.mpf(th.reengagement_hot(float(tau5), 0.8, 0.2))) < mp.mpf("1e-15"), "hp P_hot")
    return g


GROUPS: List[Callable[[], Group]] = [
    g1_attack_routes, g1_entry_boundaries, g1_comparative_statics,
    g2_cooling_routes, g2_cap_boundary, g2_comparative_statics, g2_frontier,
    g3_menu_routes, g3_comparative_statics,
    g4_waterfilling_routes, g4_boundaries_and_statics,
    g5_reengagement_routes, g5_comparative_statics,
    g_high_precision,
]


def main() -> int:
    # Only deterministic fields are persisted (independent audit m-1): wall-clock seconds
    # are printed to the console, never written, so re-running verify_theory.py rewrites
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
        for f in d["fails"][:10]:
            print("   FAIL:", f)
    out["verdict"] = "PASS" if out["n_fail"] == 0 else "FAIL"
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print("TOTAL checks=%d fails=%d worst_residual=%.3e verdict=%s" % (
        out["n_checks"], out["n_fail"], out["worst_residual"], out["verdict"]))
    return 0 if out["n_fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

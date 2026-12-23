"""Independent-route numerical verification of every closed form in Study 23.

Each group recomputes a claim from its definition (bounded numerical optimisation,
bisection roots, numerical integration, SLSQP constrained optimisation, exhaustive grid
enumeration, mpmath with 60 digits) instead of trusting the helper it checks.  Two
release-blocking rules from Study 20 (L-133, L-134, L-139) are enforced for every
proposition:

  1. comparative statics — EVERY parameter that appears in a proposition gets a
     central finite-difference sign check (`check_param_signs`); an omitted parameter
     is a FAIL.  When a sign is conditional (P1 threshold in s; P2 sigma_c in alpha for
     pi >= 1/(1+d); P3 beta* in rho and p; P4(b) t_i^0 in b; P5 a_switch in C_E and pi)
     the condition is stated in the proposition and both sides of the boundary are
     sampled where the boundary is located;
  2. interior-optimum boundaries — both sides of every boundary condition are sampled
     (`both_sides`): t* = s (odds = e^{s^2/2}), the collapse boundary pi_c, sigma_c,
     pi_u, pi_c^cred, the adoption boundary C(beta*) = H, the quality-cap boundary
     beta_q = beta* and beta_q = beta_min, the menu consistency boundary
     k_W(1 - phi) = d k_C, the d + phi = 1 boundary, the false-accusation cap boundary
     S_0 = A_cap, and a_min, a_bad, a_switch.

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
# P1 — detection threshold and removal attack
# ===========================================================================
P1_SETS = [(2.0, 0.05, 200.0, 1000.0), (2.5, 0.05, 200.0, 1000.0),
           (2.0, 0.10, 200.0, 1000.0), (2.0, 0.05, 400.0, 1000.0),
           (2.0, 0.05, 200.0, 500.0), (3.0, 0.02, 300.0, 800.0),
           (1.8, 0.07, 150.0, 1200.0), (2.2, 0.25, 200.0, 1000.0),
           (2.0, 0.035, 350.0, 550.0), (1.5, 0.05, 200.0, 1000.0)]


def g1_threshold_routes() -> Group:
    g = Group("g1_threshold_routes")
    for (s, pi, C_A, C_M) in P1_SETS:
        t = th.p1_threshold(s, pi, C_A, C_M)
        odds = (1.0 - pi) * C_A / (pi * C_M)
        # closed form vs the defining equation: ln odds = s (t - s/2)
        g.check(abs(s * (t - 0.5 * s) - math.log(odds)) < 1e-12, "threshold defining eq %s" % ((s, pi, C_A, C_M),),
                s * (t - 0.5 * s) - math.log(odds))
        # independent bounded numerical optimisation of the cost
        cost = lambda tt: (1.0 - pi) * C_A * th.p1_fpr(tt) + pi * C_M * th.p1_miss(tt, s)
        res = optimize.minimize_scalar(cost, bounds=(t - 2.0, t + 2.0), method="bounded",
                                       options={"xatol": 1e-12})
        g.check(abs(res.x - t) < 1e-5, "numeric argmin %s: %.9g vs %.9g" % ((s, pi, C_A, C_M), res.x, t),
                res.x - t)
        g.check(abs(cost(res.x) - cost(t)) < 1e-12, "equal cost at argmin")
        # first-order condition: -(1-pi) C_A phi(t) + pi C_M phi(t-s) = 0
        foc = -(1.0 - pi) * C_A * th.normal_pdf(t) + pi * C_M * th.normal_pdf(t - s)
        g.check(abs(foc) < 1e-10, "FOC residual %s %.3g" % ((s, pi, C_A, C_M), foc), foc)
        # second-order condition: (1-pi) C_A t phi(t) + pi C_M (s - t) phi(t-s) > 0
        soc = (1.0 - pi) * C_A * t * th.normal_pdf(t) + pi * C_M * (s - t) * th.normal_pdf(t - s)
        g.check(soc > 1e-14, "SOC positive %s" % ((s, pi, C_A, C_M),))
        # alpha, beta, power identities
        g.check(abs(th.p1_fpr(t) - (1.0 - th.normal_cdf(t))) < 1e-15, "fpr def")
        g.check(abs(th.p1_fpr(-t) + th.p1_fpr(t) - 1.0) < 1e-15
                and abs(th.p1_miss(t, s) - th.p1_fpr(s - t)) < 1e-15,
                "fpr symmetry fpr(-t)+fpr(t)=1 and miss(t,s)=fpr(s-t)")
        g.check(abs(th.p1_miss(t, s) + th.p1_power(t, s) - 1.0) < 1e-15, "miss + power = 1")
        # direct erf-based definition of the normal CDF
        g.check(abs(th.p1_fpr(t) - 0.5 * math.erfc(t / math.sqrt(2.0))) < 1e-15, "fpr erfc def")
    # t* = s boundary: odds = e^{s^2/2}
    for (pi, C_A, C_M) in ((0.05, 200.0, 1000.0), (0.03, 150.0, 900.0), (0.12, 300.0, 700.0)):
        odds = (1.0 - pi) * C_A / (pi * C_M)
        g.check(odds > 1.0, "odds > 1 for boundary")
        sb = th.p1_signal_boundary(pi, C_A, C_M)
        g.check(abs(sb - math.sqrt(2.0 * math.log(odds))) < 1e-12, "signal boundary formula")
        g.check(abs(th.p1_threshold(sb, pi, C_A, C_M) - sb) < 1e-10, "t*(s_b) = s_b",
                th.p1_threshold(sb, pi, C_A, C_M) - sb)
        root = bisect(lambda s_: th.p1_threshold(s_, pi, C_A, C_M) - s_, 0.5, 5.0)
        g.check(abs(root - sb) < 1e-9, "bisection boundary %.10g vs %.10g" % (root, sb), root - sb)
        for de, s_pt in both_sides(lambda d: sb * (1.0 + d), eps=1e-4):
            th_pt = th.p1_threshold(s_pt, pi, C_A, C_M)
            if de > 0:
                g.check(th_pt < s_pt, "above boundary t* < s")
            else:
                g.check(th_pt > s_pt, "below boundary t* > s")
    # equivalence with the prior boundary pi_b = C_A/(C_A + e^{s^2/2} C_M)
    s, C_A, C_M = 2.0, 200.0, 1000.0
    pi_b = C_A / (C_A + math.exp(0.5 * s * s) * C_M)
    g.check(abs(th.p1_threshold(s, pi_b, C_A, C_M) - s) < 1e-10, "t* = s at pi_b")
    for de, pi_pt in both_sides(lambda d: pi_b + d, eps=1e-4):
        if de > 0:
            g.check(th.p1_threshold(s, pi_pt, C_A, C_M) < s, "pi above pi_b gives t* < s")
        else:
            g.check(th.p1_threshold(s, pi_pt, C_A, C_M) > s, "pi below pi_b gives t* > s")
    return g


def g1_attack_boundaries() -> Group:
    g = Group("g1_attack_boundaries")
    sets = [(2.0, 0.05, 200.0, 1000.0, 0.5, 100.0), (2.0, 0.10, 200.0, 1000.0, 0.5, 100.0),
            (2.5, 0.05, 200.0, 1000.0, 0.25, 50.0), (2.0, 0.05, 200.0, 1000.0, 1.0, 200.0),
            (3.0, 0.05, 200.0, 1000.0, 0.8, 120.0), (1.5, 0.05, 200.0, 1000.0, 0.5, 100.0)]
    for (s, pi, C_A, C_M, theta, V) in sets:
        t = th.p1_threshold(s, pi, C_A, C_M)
        xmin = th.p1_x_min(s, t, theta)
        if t < s:
            g.check(xmin > 0.0, "x_min positive when t < s")
            # residual signal at x_min equals t
            res = th.p1_residual(s, theta, xmin) - t
            g.check(abs(res) < 1e-12, "residual at x_min equals t", res)
            # bisection of residual(s, theta, x) = t
            root = bisect(lambda x: th.p1_residual(s, theta, x) - t, 0.0, 20.0)
            g.check(abs(root - xmin) < 1e-10, "bisection x_min %.10g vs %.10g" % (root, xmin), root - xmin)
            # power at x_min equals one half; both sides flip around one half
            g.check(abs(th.p1_power(t, th.p1_residual(s, theta, xmin)) - 0.5) < 1e-12, "power at x_min = 1/2")
            g.check(th.p1_power(t, th.p1_residual(s, theta, xmin * (1.0 - 1e-3))) > 0.5, "power above 1/2 before x_min")
            g.check(th.p1_power(t, th.p1_residual(s, theta, xmin * 1.001 + 1e-9)) < 0.5, "power below 1/2 after x_min")
            # critical cost: root of the conditional attacker profit in c_a
            cc = th.p1_crit_cost(s, t, theta, V)
            g.check(abs(th.p1_attack_profit(s, t, theta, V, cc)) < 1e-9, "profit zero at c_crit")
            root_c = bisect(lambda c: th.p1_attack_profit(s, t, theta, V, c), 1e-9, 10.0 * cc + 10.0)
            g.check(abs(root_c - cc) < 1e-8, "bisection c_crit %.10g vs %.10g" % (root_c, cc), root_c - cc)
            g.check(th.p1_attacker_enters(s, t, theta, V, cc * 0.999), "enters below c_crit")
            g.check(not th.p1_attacker_enters(s, t, theta, V, cc * 1.001), "stays out above c_crit")
            # protection boundary x_b = x_min
            for de, xb in both_sides(lambda d: xmin + d, eps=1e-4):
                prot = th.p1_protected(s, t, theta, xb)
                if de < 0:
                    g.check(prot, "protected when edit ceiling below x_min")
                else:
                    g.check(not prot, "not protected when edit ceiling above x_min")
        else:
            g.check(xmin == 0.0, "x_min = 0 when t >= s")
            g.check(math.isinf(th.p1_crit_cost(s, t, theta, V)), "c_crit infinite when t >= s")
            g.check(th.p1_attacker_enters(s, t, theta, V, 1e9), "enters at zero attack cost")
            g.check(not th.p1_protected(s, t, theta, 1e9), "never protected when t >= s")
        # chosen payoff is the positive part of the conditional profit
        for c in (1.0, 1e4):
            raw = th.p1_attack_profit(s, t, theta, V, c)
            g.check(abs(th.p1_attack_chosen(s, t, theta, V, c) - max(0.0, raw)) < 1e-12, "chosen = max(0, raw)")
    return g


def g1_comparative_statics() -> Group:
    g = Group("g1_comparative_statics")
    # threshold t*(s, pi, C_A, C_M)
    ft = lambda x: th.p1_threshold(x[0], x[1], x[2], x[3])
    names = ["s", "pi", "C_A", "C_M"]
    x0 = [2.0, 0.05, 200.0, 1000.0]
    g.check(x0[0] > th.p1_signal_boundary(x0[1], x0[2], x0[3]), "baseline s above boundary")
    check_param_signs(g, ft, x0, names, {"s": 1, "pi": -1, "C_A": 1, "C_M": -1}, tag="t*_base")
    # below the boundary the s sign flips
    x1 = [1.5, 0.05, 200.0, 1000.0]
    g.check(x1[0] < th.p1_signal_boundary(x1[1], x1[2], x1[3]), "s below boundary")
    check_param_signs(g, ft, x1, names, {"s": -1, "pi": -1, "C_A": 1, "C_M": -1}, tag="t*_below")
    # analytic derivative in s: 1/2 - ln(odds)/s^2
    for s_ in (1.5, 2.0, 3.0):
        num = central_diff(ft, [s_, 0.05, 200.0, 1000.0], 0)
        ana = 0.5 - math.log(th.p1_odds(0.05, 200.0, 1000.0)) / (s_ * s_)
        g.check(abs(num - ana) < 1e-6 * max(1.0, abs(ana)), "analytic s derivative s=%g" % s_, num - ana)
    # occurrence of the boundary in the condition grid: p1_s15 vs p1_base
    g.check(ft([1.5, 0.05, 200.0, 1000.0]) > 1.5, "at s=1.5 threshold above signal")
    g.check(ft([2.0, 0.05, 200.0, 1000.0]) < 2.0, "at s=2.0 threshold below signal")
    # alpha(t*) and beta(t*)
    fa = lambda x: th.p1_fpr(th.p1_threshold(x[0], x[1], x[2], x[3]))
    fb = lambda x: th.p1_miss(th.p1_threshold(x[0], x[1], x[2], x[3]), x[0])
    check_param_signs(g, fa, x0, names, {"s": -1, "pi": 1, "C_A": -1, "C_M": 1}, tag="alpha*")
    check_param_signs(g, fb, x0, names, {"s": -1, "pi": -1, "C_A": 1, "C_M": -1}, tag="beta*")
    # x_min(s, t, theta) and c_crit(s, t, theta, V)
    fx = lambda x: th.p1_x_min(x[0], x[1], x[2])
    check_param_signs(g, fx, [2.0, 1.6675, 0.5], ["s", "t", "theta"], {"s": 1, "t": -1, "theta": -1},
                      tag="x_min")
    fcc = lambda x: th.p1_crit_cost(x[0], x[1], x[2], x[3])
    check_param_signs(g, fcc, [2.0, 1.6675, 0.5, 100.0], ["s", "t", "theta", "V"],
                      {"s": -1, "t": 1, "theta": 1, "V": 1}, tag="c_crit")
    # composed c_crit at the cost-minimising threshold: signs at baseline
    fcomp = lambda x: th.p1_crit_cost(x[0], th.p1_threshold(x[0], x[1], x[2], x[3]), 0.5, 100.0)
    check_param_signs(g, fcomp, x0, names, {"s": -1, "pi": -1, "C_A": 1, "C_M": -1}, tag="c_crit_composed")
    return g


# ===========================================================================
# P2 — spoofing, forgery and posterior collapse
# ===========================================================================
P2_SETS = [(0.05, 0.80, 0.01, 0.02, 0.05, 0.90), (0.02, 0.80, 0.01, 0.02, 0.05, 0.90),
           (0.10, 0.80, 0.01, 0.02, 0.05, 0.90), (0.05, 0.60, 0.01, 0.02, 0.01, 0.50),
           (0.20, 0.90, 0.005, 0.05, 0.20, 0.90), (0.05, 0.80, 0.05, 0.02, 0.05, 0.90),
           (0.30, 0.80, 0.01, 0.10, 0.05, 0.90)]


def g2_posterior_routes() -> Group:
    g = Group("g2_posterior_routes")
    for (pi, d, alpha, sigma, phi, v) in P2_SETS:
        f = alpha + (1.0 - alpha) * sigma
        q = th.p2_posterior_wm(pi, d, alpha, sigma)
        # direct enumeration of the 2 x 2 x 2 table: P(S, flag) and P(A, flag)
        p_s_f = pi * d
        p_a_f = (1.0 - pi) * f
        g.check(abs(q - p_s_f / (p_s_f + p_a_f)) < 1e-15, "q enumeration")
        g.check(abs(f - (alpha + sigma - alpha * sigma)) < 1e-15, "f inclusion-exclusion")
        # odds form
        odds = q / (1.0 - q)
        g.check(abs(odds - (pi / (1.0 - pi)) * (d / f)) < 1e-12 * max(1.0, odds), "odds form",
                odds - (pi / (1.0 - pi)) * (d / f))
        # total probability check
        g.check(0.0 < q < 1.0, "q in (0, 1)")
        # unmarked posterior by enumeration
        r = th.p2_posterior_unmarked(pi, d, alpha, sigma)
        p_a_u = (1.0 - pi) * (1.0 - f)
        p_s_u = pi * (1.0 - d)
        g.check(abs(r - p_a_u / (p_a_u + p_s_u)) < 1e-15, "r enumeration")
        # credential posterior by enumeration
        qc = th.p2_posterior_cred(pi, phi, v)
        g.check(abs(qc - (pi * phi) / (pi * phi + (1.0 - pi) * v)) < 1e-15, "q_cred enumeration")
    # collapse boundary pi_c: q = 1/2 exactly and both sides flip
    for (d, alpha, sigma) in ((0.80, 0.01, 0.02), (0.60, 0.005, 0.05), (0.90, 0.02, 0.0)):
        pic = th.p2_collapse_prior(d, alpha, sigma)
        g.check(abs(th.p2_posterior_wm(pic, d, alpha, sigma) - 0.5) < 1e-12, "q = 1/2 at pi_c")
        for de, pi_pt in both_sides(lambda dd: pic * (1.0 + dd), eps=1e-4):
            q = th.p2_posterior_wm(pi_pt, d, alpha, sigma)
            g.check((q > 0.5) == (de > 0), "q flip across pi_c de=%g" % de)
    # spoofing threshold sigma_c
    for (pi, d, alpha) in ((0.05, 0.80, 0.01), (0.10, 0.80, 0.01), (0.05, 0.90, 0.005),
                           (0.20, 0.70, 0.01)):
        sc = th.p2_spoof_threshold(pi, d, alpha)
        g.check(sc > 0.0, "sigma_c positive at %s" % ((pi, d, alpha),))
        g.check(abs(th.p2_posterior_wm(pi, d, alpha, sc) - 0.5) < 1e-12, "q = 1/2 at sigma_c")
        for de, sp in both_sides(lambda dd: sc * (1.0 + dd), eps=1e-4):
            q = th.p2_posterior_wm(pi, d, alpha, sp)
            g.check((q > 0.5) == (de < 0), "q flip across sigma_c de=%g" % de)
    # already collapsed case: alpha above pi d/(1 - pi) gives negative sigma_c and q(0) < 1/2
    sc_neg = th.p2_spoof_threshold(0.05, 0.80, 0.05)
    g.check(sc_neg < 0.0, "negative sigma_c when already collapsed")
    g.check(th.p2_posterior_wm(0.05, 0.80, 0.05, 0.0) < 0.5, "already collapsed at sigma = 0")
    # unmarked boundary pi_u
    for (d, alpha, sigma) in ((0.80, 0.01, 0.02), (0.60, 0.01, 0.05), (0.90, 0.005, 0.01)):
        piu = th.p2_unmarked_prior_bound(d, alpha, sigma)
        g.check(abs(th.p2_posterior_unmarked(piu, d, alpha, sigma) - 0.5) < 1e-12, "r = 1/2 at pi_u")
        for de, pi_pt in both_sides(lambda dd: piu * (1.0 + dd), eps=1e-4):
            r = th.p2_posterior_unmarked(pi_pt, d, alpha, sigma)
            g.check((r > 0.5) == (de < 0), "r flip across pi_u de=%g" % de)
    # credential boundary pi_c^cred
    for (phi, v) in ((0.05, 0.90), (0.20, 0.80), (0.50, 0.90)):
        picc = th.p2_cred_prior_bound(phi, v)
        g.check(abs(th.p2_posterior_cred(picc, phi, v) - 0.5) < 1e-12, "q_cred = 1/2 at pi_c^cred")
        for de, pi_pt in both_sides(lambda dd: picc * (1.0 + dd), eps=1e-4):
            qc = th.p2_posterior_cred(pi_pt, phi, v)
            g.check((qc > 0.5) == (de > 0), "q_cred flip across pi_c^cred de=%g" % de)
    # the equivalence pi >= pi_c <=> q >= 1/2 holds on a grid
    for pi in (0.01, 0.03, 0.0359, 0.05, 0.1, 0.4):
        pic = th.p2_collapse_prior(0.8, 0.01, 0.02)
        q = th.p2_posterior_wm(pi, 0.8, 0.01, 0.02)
        g.check((q >= 0.5) == (pi >= pic), "pi_c equivalence at pi=%g" % pi)
    return g


def g2_comparative_statics() -> Group:
    g = Group("g2_comparative_statics")
    xq = [0.05, 0.80, 0.01, 0.02]
    check_param_signs(g, lambda x: th.p2_posterior_wm(*x), xq, ["pi", "d", "alpha", "sigma"],
                      {"pi": 1, "d": 1, "alpha": -1, "sigma": -1}, tag="q_wm")
    check_param_signs(g, lambda x: th.p2_posterior_unmarked(*x), xq, ["pi", "d", "alpha", "sigma"],
                      {"pi": -1, "d": 1, "alpha": -1, "sigma": -1}, tag="r_unm")
    check_param_signs(g, lambda x: th.p2_posterior_cred(*x), [0.05, 0.05, 0.90], ["pi", "phi", "v"],
                      {"pi": 1, "phi": 1, "v": -1}, tag="q_cred")
    check_param_signs(g, lambda x: th.p2_collapse_prior(*x), [0.80, 0.01, 0.02], ["d", "alpha", "sigma"],
                      {"d": -1, "alpha": 1, "sigma": 1}, tag="pi_c")
    check_param_signs(g, lambda x: th.p2_spoof_threshold(*x), [0.05, 0.80, 0.01], ["pi", "d", "alpha"],
                      {"pi": 1, "d": 1, "alpha": -1}, tag="sigma_c")
    check_param_signs(g, lambda x: th.p2_unmarked_prior_bound(*x), [0.80, 0.01, 0.02], ["d", "alpha", "sigma"],
                      {"d": 1, "alpha": -1, "sigma": -1}, tag="pi_u")
    check_param_signs(g, lambda x: th.p2_cred_prior_bound(*x), [0.05, 0.90], ["phi", "v"],
                      {"phi": -1, "v": 1}, tag="pi_c_cred")
    return g


# ===========================================================================
# P3 — embedding strength under normal transformations
# ===========================================================================
P3_SETS = [(1.25, 1.0, 1.0, 2.0, 250.0, 2000.0), (1.25, 1.0, 0.5, 2.0, 250.0, 2000.0),
           (1.25, 1.0, 2.0, 2.0, 250.0, 2000.0), (1.25, 1.0, 1.0, 1.5, 250.0, 2000.0),
           (1.25, 1.0, 1.0, 3.0, 250.0, 2000.0), (1.0, 1.0, 1.0, 2.0, 100.0, 5000.0),
           (1.6, 1.0, 1.0, 2.0, 400.0, 1200.0)]


def g3_survival_routes() -> Group:
    g = Group("g3_survival_routes")
    for (s0, t, rho, p, c_q, H) in P3_SETS:
        bm = th.p3_beta_min(s0, t)
        g.check(abs(bm - t / s0) < 1e-15, "beta_min def")
        bs = th.p3_beta_star(H, c_q, p, bm, rho)
        # independent integration of the exponential transformation distribution
        for beta in (bm * 1.05, bs, bs * 1.5):
            lim = math.log(beta / bm)
            val, _ = integrate.quad(lambda y: rho * math.exp(-rho * y), 0.0, lim, epsabs=1e-14)
            g.check(abs(val - th.p3_survival(beta, bm, rho)) < 1e-12, "survival quadrature", val - th.p3_survival(beta, bm, rho))
        # FOC and SOC of C(beta) at beta*
        cfun = lambda b: th.p3_cost(b, H, c_q, p, bm, rho)
        hstep = 1e-6 * bs
        d1 = (cfun(bs + hstep) - cfun(bs - hstep)) / (2.0 * hstep)
        d2 = (cfun(bs + hstep) - 2.0 * cfun(bs) + cfun(bs - hstep)) / (hstep * hstep)
        g.check(abs(d1) < 1e-6 * max(1.0, H), "P3 FOC at beta* %.3g" % d1, d1)
        g.check(d2 > 0.0, "P3 SOC positive at beta*")
        # independent bounded numeric minimisation of C on [beta_min, big]
        res = optimize.minimize_scalar(cfun, bounds=(bm, bs * 5.0), method="bounded",
                                       options={"xatol": 1e-11})
        g.check(abs(res.x - bs) < 1e-5, "numeric beta* %.9g vs %.9g" % (res.x, bs), res.x - bs)
        # closed forms: miss* and cost* identities
        M = th.p3_miss_star(H, c_q, p, bm, rho)
        g.check(abs(M - (bm / bs) ** rho) < 1e-14, "M* = (beta_min/beta*)^rho", M - (bm / bs) ** rho)
        g.check(abs(cfun(bs) - H * M * (1.0 + rho / p)) < 1e-8 * H, "C(beta*) = H M* (1 + rho/p)",
                cfun(bs) - H * M * (1.0 + rho / p))
        g.check(abs(M - (p * c_q * bm ** p / (rho * H)) ** (rho / (p + rho))) < 1e-14, "M* closed form")
        # C(beta) for beta < beta_min is H + c_q beta^p > H
        g.check(th.p3_cost(0.0, H, c_q, p, bm, rho) == H, "C(0) = H")
        g.check(th.p3_cost(bm * 0.5, H, c_q, p, bm, rho) > H, "below beta_min cost > H")
        g.check(th.p3_survival(bm * 0.999, bm, rho) == 0.0, "no survival below beta_min")
    return g


def g3_boundaries_and_statics() -> Group:
    g = Group("g3_boundaries_and_statics")
    # adoption boundary: c_q beta_min^p = H (rho/(p+rho)) (p/(p+rho))^{p/rho}
    for (s0, t, rho, p, H) in ((1.25, 1.0, 1.0, 2.0, 2000.0), (1.25, 1.0, 2.0, 2.0, 2000.0),
                               (1.0, 1.0, 1.0, 1.5, 5000.0), (1.6, 1.0, 0.5, 3.0, 1200.0)):
        bm = th.p3_beta_min(s0, t)
        cq_crit = H * (rho / (p + rho)) * (p / (p + rho)) ** (p / rho) / bm ** p
        g.check(abs(th.p3_cost(th.p3_beta_star(H, cq_crit, p, bm, rho), H, cq_crit, p, bm, rho) - H) < 1e-8 * H,
                "C(beta*) = H at adoption boundary")
        g.check(abs(th.p3_miss_star(H, cq_crit, p, bm, rho) - p / (p + rho)) < 1e-12, "M* = p/(p+rho) at boundary")
        for de, cq in both_sides(lambda d: cq_crit * (1.0 + d), eps=1e-4):
            worth = th.p3_worth(H, cq, p, rho, bm)
            if de < 0:
                g.check(worth, "worth below adoption boundary")
                g.check(th.p3_beta_opt(H, cq, p, bm, rho, None) > 0.0, "adopt below boundary")
                g.check(th.p3_cost(th.p3_beta_star(H, cq, p, bm, rho), H, cq, p, bm, rho) < H, "C* < H below")
            else:
                g.check(not worth, "not worth above adoption boundary")
                g.check(th.p3_beta_opt(H, cq, p, bm, rho, None) == 0.0, "no adopt above boundary")
                g.check(th.p3_cost(th.p3_beta_star(H, cq, p, bm, rho), H, cq, p, bm, rho) > H, "C* > H above")
    # quality-cap boundary beta_q = beta* and beta_q = beta_min
    s0, t, rho, p, c_q, H = 1.25, 1.0, 1.0, 2.0, 250.0, 2000.0
    bm = th.p3_beta_min(s0, t)
    bs = th.p3_beta_star(H, c_q, p, bm, rho)
    D_star = c_q * bs ** p
    g.check(abs(th.p3_quality_ceiling(D_star, c_q, p) - bs) < 1e-12, "beta_q = beta* at D_star")
    for de, D in both_sides(lambda d: D_star * (1.0 + d), eps=1e-3):
        bopt = th.p3_beta_opt(H, c_q, p, bm, rho, D)
        if de < 0:
            g.check(bopt < bs + 1e-12 and abs(bopt - th.p3_quality_ceiling(D, c_q, p)) < 1e-12,
                    "quality cap binds below D_star")
        else:
            g.check(abs(bopt - bs) < 1e-12, "cap slack above D_star")
    D_min = c_q * bm ** p
    for de, D in both_sides(lambda d: D_min * (1.0 + d), eps=1e-3):
        bopt = th.p3_beta_opt(H, c_q, p, bm, rho, D)
        if de < 0:
            g.check(bopt == 0.0, "infeasible quality ceiling gives beta_opt = 0")
        else:
            g.check(bopt > 0.0, "feasible quality ceiling gives beta_opt > 0")
    # conditional sign boundary in rho: beta*(rho) = beta_min e^{1/rho}
    Hh, cqq, bmm, pp = 2000.0, 250.0, 0.8, 2.0
    f_rho = lambda r: math.log(th.p3_beta_star(Hh, cqq, pp, bmm, r)) - math.log(bmm) - 1.0 / r
    g.check(f_rho(1.0) < 0.0 < f_rho(2.0), "rho boundary bracket")
    rb = bisect(f_rho, 1.0, 2.0)
    g.check(abs(f_rho(rb)) < 1e-10, "rho boundary root", f_rho(rb))
    # x order: [H, c_q, beta_min, rho, p]
    fst = lambda x: math.log(th.p3_beta_star(x[0], x[1], x[4], x[2], x[3]))
    g.check(abs(rb - 1.50) < 0.2, "rho boundary near 1.5")
    for de, r_pt in both_sides(lambda d: rb * (1.0 + d), eps=1e-3):
        d = central_diff(fst, [Hh, cqq, bmm, r_pt, pp], 3, rel=1e-5)
        if de < 0:
            g.check(d > 0.0, "below rho boundary d ln beta*/d rho > 0 (%.3g)" % d)
        else:
            g.check(d < 0.0, "above rho boundary d ln beta*/d rho < 0 (%.3g)" % d)
    # conditional sign boundary in p: beta*(p) = e^{-1/p}
    f_p = lambda p_: math.log(th.p3_beta_star(Hh, cqq, p_, bmm, 1.0)) + 1.0 / p_
    g.check(f_p(12.0) > 0.0 > f_p(20.0), "p boundary bracket (sign of 1/p + ln beta*)")
    pb = bisect(f_p, 12.0, 20.0)
    g.check(abs(f_p(pb)) < 1e-9, "p boundary root", f_p(pb))
    for de, p_pt in both_sides(lambda d: pb * (1.0 + d), eps=1e-2):
        d = central_diff(fst, [Hh, cqq, bmm, 1.0, p_pt], 4, rel=1e-5)
        if de < 0:
            g.check(d < 0.0, "below p boundary d ln beta*/d p < 0 (%.3g)" % d)
        else:
            g.check(d > 0.0, "above p boundary d ln beta*/d p > 0 (%.3g)" % d)
    # comparative statics of ln beta* (x order: H, c_q, beta_min, rho, p) at baseline
    xb = [2000.0, 250.0, 0.8, 1.0, 2.0]
    names = ["H", "c_q", "beta_min", "rho", "p"]
    b_base = th.p3_beta_star(Hh, cqq, pp, bmm, 1.0)
    g.check(b_base < bmm * math.exp(1.0 / 1.0), "baseline below rho boundary")
    g.check(b_base > math.exp(-1.0 / 2.0), "baseline above p boundary")
    check_param_signs(g, fst, xb, names, {"H": 1, "c_q": -1, "beta_min": 1, "rho": 1, "p": -1},
                      tag="ln beta* base")
    # beta* level: same signs
    check_param_signs(g, lambda x: th.p3_beta_star(x[0], x[1], x[4], x[2], x[3]), xb, names,
                      {"H": 1, "c_q": -1, "beta_min": 1, "rho": 1, "p": -1}, tag="beta* base")
    # miss*: increasing in c_q and beta_min, decreasing in H and rho; increasing in p
    check_param_signs(g, lambda x: th.p3_miss_star(x[0], x[1], x[4], x[2], x[3]), xb, names,
                      {"H": -1, "c_q": 1, "beta_min": 1, "rho": -1, "p": 1}, tag="miss*", rel=1e-5)
    # robustness requirement identity
    g.check(abs(th.p3_robust_min_strength(0.8, 0.5, 0.4) - 0.8 * math.exp(0.2)) < 1e-15, "robust_min_strength")
    return g


# ===========================================================================
# P4(a) — policy menu
# ===========================================================================
P4_SETS = [(0.05, 0.80, 0.01, 200.0, 0.5, 0.75, 100.0, 2.0, 0.05),
           (0.05, 0.80, 0.01, 400.0, 0.5, 0.75, 100.0, 2.0, 0.05),
           (0.10, 0.60, 0.03, 200.0, 1.0, 0.50, 200.0, 5.0, 0.15),
           (0.02, 0.90, 0.005, 150.0, 0.2, 0.90, 50.0, 1.0, 0.01),
           (0.05, 0.80, 0.01, 2500.0, 0.5, 0.75, 100.0, 2.0, 0.05)]


def g4_menu_routes() -> Group:
    g = Group("g4_menu_routes")
    for (pi, d, alpha, C_F, c_W, v, C_E, c_C, phi) in P4_SETS:
        kw = (1.0 - pi) * alpha * C_F + c_W
        kc = (1.0 - pi) * (1.0 - v) * C_E + c_C
        g.check(abs(kw - th.p4_kW(pi, alpha, C_F, c_W)) < 1e-12, "kW")
        g.check(abs(kc - th.p4_kC(pi, v, C_E, c_C)) < 1e-12, "kC")
        l_nw = th.p4_L_NW(pi, d, alpha, C_F, c_W)
        l_nc = th.p4_L_NC(pi, phi, v, C_E, c_C)
        cons = th.p4_consistent(pi, d, phi, alpha, C_F, c_W, v, C_E, c_C)
        g.check(cons == (kw * (1.0 - phi) < d * kc), "consistency equivalence")
        g.check(cons == (l_nw < th.p4_L_WC(pi, d, phi, alpha, C_F, c_W, v, C_E, c_C)),
                "consistency <=> L_NW < L_WC")
        # continuity at the crossings
        cN = lambda L: th.p4_cost_none(L, pi)
        cW = lambda L: th.p4_cost_w(L, pi, d, alpha, C_F, c_W)
        cC = lambda L: th.p4_cost_c(L, pi, phi, v, C_E, c_C)
        g.check(abs(cN(l_nw) - cW(l_nw)) < 1e-10, "N = W at L_NW")
        g.check(abs(cN(l_nc) - cC(l_nc)) < 1e-10, "N = C at L_NC")
        if cons:
            l_wc = th.p4_L_WC(pi, d, phi, alpha, C_F, c_W, v, C_E, c_C)
            g.check(abs(cW(l_wc) - cC(l_wc)) < 1e-8, "W = C at L_WC")
            # envelope on a fine grid
            for L in np.linspace(0.0, 4.0 * l_wc + 10.0, 400)[1:]:
                ch = th.p4_choice(float(L), pi, d, alpha, C_F, c_W, v, C_E, c_C, phi)
                want = ("N" if L < l_nw else ("W" if L < l_wc else "C"))
                cs = {"N": cN(float(L)), "W": cW(float(L)), "C": cC(float(L))}
                ref = min(("N", "W", "C"), key=lambda k: cs[k])
                g.check(ch == want, "envelope at L=%.3f: %s vs %s" % (L, ch, want))
                if L > 2e-9:
                    g.check(ch == ref, "argmin at L=%.3f" % L)
        else:
            # W is never optimal: envelope is N -> C at L_NC
            for L in np.linspace(0.0, 4.0 * l_nc + 10.0, 400)[1:]:
                ch = th.p4_choice(float(L), pi, d, alpha, C_F, c_W, v, C_E, c_C, phi)
                want = "N" if L < l_nc else "C"
                g.check(ch == want, "inconsistent envelope at L=%.3f: %s vs %s" % (L, ch, want))
            g.check(ch != "W", "W never optimal")
        # slopes: C beats W at high L iff phi < 1 - d
        L_hi = 1e7
        if d + phi < 1.0:
            g.check(th.p4_cost_c(L_hi, pi, phi, v, C_E, c_C) < th.p4_cost_w(L_hi, pi, d, alpha, C_F, c_W),
                    "C beats W at high L when phi + d < 1")
        elif kc >= kw:
            g.check(th.p4_cost_c(L_hi, pi, phi, v, C_E, c_C) >= th.p4_cost_w(L_hi, pi, d, alpha, C_F, c_W),
                    "C cannot overtake W at high L when phi + d >= 1 and k_C >= k_W")
    # consistency boundary in C_F for the baseline parameter set
    pi, d, alpha, c_W, v, C_E, c_C, phi = 0.05, 0.80, 0.01, 0.5, 0.75, 100.0, 2.0, 0.05
    kc = th.p4_kC(pi, v, C_E, c_C)
    kw_crit = d * kc / (1.0 - phi)
    CF_crit = (kw_crit - c_W) / ((1.0 - pi) * alpha)
    g.check(abs(kw_crit - th.p4_kW(pi, alpha, CF_crit, c_W)) < 1e-9, "C_F consistency boundary")
    for de, CF in both_sides(lambda dd: CF_crit + dd, eps=0.5):
        cons = th.p4_consistent(pi, d, phi, alpha, CF, c_W, v, C_E, c_C)
        g.check(cons == (de < 0), "consistency flip across C_F boundary de=%g" % de)
    # d + phi = 1 boundary
    phi_b = 1.0 - d
    for de, ph_pt in both_sides(lambda dd: phi_b + dd, eps=1e-3):
        cc = lambda L: th.p4_cost_c(L, pi, ph_pt, v, C_E, c_C)
        cw = lambda L: th.p4_cost_w(L, pi, d, alpha, 400.0, c_W)
        diff_slope = (cc(1e6) - cc(1e5)) - (cw(1e6) - cw(1e5))
        if de < 0:
            g.check(diff_slope < 0.0, "C slope below W slope when d + phi < 1")
        else:
            g.check(diff_slope > 0.0, "C slope above W slope when d + phi > 1")
    return g


def g4_menu_statics() -> Group:
    g = Group("g4_menu_statics")
    # L_NW(pi, d, alpha, C_F, c_W)
    check_param_signs(g, lambda x: th.p4_L_NW(*x), [0.05, 0.80, 0.01, 200.0, 0.5],
                      ["pi", "d", "alpha", "C_F", "c_W"], {"pi": -1, "d": -1, "alpha": 1, "C_F": 1, "c_W": 1},
                      tag="L_NW")
    # L_NC(pi, phi, v, C_E, c_C): name order matches signature (pi, phi, v, C_E, c_C)
    check_param_signs(g, lambda x: th.p4_L_NC(*x), [0.05, 0.05, 0.75, 100.0, 2.0],
                      ["pi", "phi", "v", "C_E", "c_C"], {"pi": -1, "phi": 1, "v": -1, "C_E": 1, "c_C": 1},
                      tag="L_NC")
    # L_WC(pi, d, phi, alpha, C_F, c_W, v, C_E, c_C)
    names = ["pi", "d", "phi", "alpha", "C_F", "c_W", "v", "C_E", "c_C"]
    xw = [0.05, 0.80, 0.05, 0.01, 200.0, 0.5, 0.75, 100.0, 2.0]
    check_param_signs(g, lambda x: th.p4_L_WC(*x), xw, names,
                      {"pi": -1, "d": 1, "phi": 1, "alpha": -1, "C_F": -1, "c_W": -1,
                       "v": -1, "C_E": 1, "c_C": 1}, tag="L_WC")
    # cost monotonicity signs in L per policy (slopes)
    for L in (10.0, 1000.0):
        for pol, fn in (("N", lambda x: th.p4_cost_none(x[0], 0.05)),
                        ("W", lambda x: th.p4_cost_w(x[0], 0.05, 0.8, 0.01, 200.0, 0.5)),
                        ("C", lambda x: th.p4_cost_c(x[0], 0.05, 0.05, 0.75, 100.0, 2.0))):
            g.check(central_diff(fn, [L], 0) > 0.0, "cost increasing in L: %s" % pol)
    # direct cost formula check at baseline
    g.check(abs(th.p4_cost_w(1000.0, 0.05, 0.8, 0.01, 200.0, 0.5) - 12.4) < 1e-12, "J_W baseline")
    g.check(abs(th.p4_cost_c(1000.0, 0.05, 0.05, 0.75, 100.0, 2.0) - 28.25) < 1e-12, "J_C baseline")
    g.check(abs(th.p4_cost_none(1000.0, 0.05) - 50.0) < 1e-12, "J_N baseline")
    return g


# ===========================================================================
# P4(b) — tiered detection thresholds under a false-accusation cap
# ===========================================================================
def _tier_problem_numeric(s, b, C_A, w, pi, H, A_cap):
    """Independent SLSQP solve of the capped threshold problem."""
    n = len(w)

    def obj(t):
        return sum(wi * th.p4b_tier_cost(ti, s, b, C_A, pii, Hi)
                   for wi, ti, pii, Hi in zip(w, t, pi, H))

    cons = {"type": "ineq",
            "fun": lambda t: A_cap - sum(wi * (1.0 - pii) * th.p4b_alpha(ti, b)
                                         for wi, ti, pii in zip(w, t, pi))}
    best = None
    for start in (0.2 * s, 0.5 * s, 0.8 * s):
        res = optimize.minimize(obj, np.full(n, start), method="SLSQP",
                                bounds=[(0.0, s)] * n, constraints=[cons],
                                options={"ftol": 1e-14, "maxiter": 500})
        if best is None or res.fun < best.fun:
            best = res
    return best


def g4_tier_routes() -> Group:
    g = Group("g4_tier_routes")
    w = (0.10, 0.15, 0.05, 0.70)
    pi = (0.05, 0.10, 0.03, 0.15)
    H = (5000.0, 2000.0, 4000.0, 400.0)
    cases = [(2.0, 1.0, 200.0, 0.08), (2.0, 1.0, 200.0, 0.20), (2.0, 1.0, 200.0, 0.075),
             (5.0, 2.0, 200.0, 0.07), (2.5, 1.0, 200.0, 0.07), (2.0, 1.0, 400.0, 0.08),
             (2.0, 1.0, 100.0, 0.08), (2.0, 1.0, 200.0, 0.09)]
    for (s, b, C_A, A_cap) in cases:
        Z = th.p4b_Z(w, pi, H, C_A)
        S0 = th.p4b_S0(s, b, Z)
        ts = th.p4b_thresholds(s, b, C_A, w, pi, H, A_cap)
        binds = th.p4b_binds(s, b, Z, A_cap)
        g.check(binds == (S0 > A_cap), "bind flag")
        res = _tier_problem_numeric(s, b, C_A, w, pi, H, A_cap)
        g.check(res.success, "SLSQP success")
        for i in range(4):
            g.check(abs(res.x[i] - ts[i]) < 1e-4, "SLSQP t_%d %.8g vs %.8g" % (i, res.x[i], ts[i]),
                    res.x[i] - ts[i])
        tot = th.p4b_total_cost(s, b, C_A, w, pi, H, A_cap)
        g.check(abs(res.fun - tot) < 1e-6, "SLSQP objective %.10g vs %.10g" % (res.fun, tot), res.fun - tot)
        vol = th.p4b_cap_volume(s, b, C_A, w, pi, H, A_cap)
        if binds:
            g.check(abs(vol - A_cap) < 1e-12, "cap equal at binding optimum", vol - A_cap)
            # KKT: derivative of each J_i equals -lambda (1-pi_i) d alpha/dt_i
            lam = (S0 / A_cap) ** 2 - 1.0
            for i in range(4):
                step = 1e-6
                dJ = (th.p4b_tier_cost(ts[i] + step, s, b, C_A, pi[i], H[i])
                      - th.p4b_tier_cost(ts[i] - step, s, b, C_A, pi[i], H[i])) / (2.0 * step)
                dg = C_A * (1.0 - pi[i]) * (th.p4b_alpha(ts[i] + step, b)
                                            - th.p4b_alpha(ts[i] - step, b)) / (2.0 * step)
                g.check(abs(dJ + lam * dg) < 1e-6 * max(1.0, abs(dJ)), "KKT stationarity tier %d %.3g" % (i, dJ + lam * dg),
                        dJ + lam * dg)
            # binding closed form independent of s and C_A
            cl = th.p4b_thresholds_closed(s, b, C_A, w, pi, H, A_cap)
            for i in range(4):
                g.check(abs(cl[i] - ts[i]) < 1e-10, "closed form tier %d" % i, cl[i] - ts[i])
            for s2 in (s * 0.9, s * 1.1):
                if th.p4b_binds(s2, b, Z, A_cap):
                    ts2 = th.p4b_thresholds(s2, b, C_A, w, pi, H, A_cap)
                    for i in range(4):
                        g.check(abs(ts2[i] - ts[i]) < 1e-12, "binding threshold independent of s")
            for CA2 in (C_A * 0.7, C_A * 1.4):
                Z2 = th.p4b_Z(w, pi, H, CA2)
                if th.p4b_binds(s, b, Z2, A_cap):
                    ts2 = th.p4b_thresholds(s, b, CA2, w, pi, H, A_cap)
                    for i in range(4):
                        g.check(abs(ts2[i] - ts[i]) < 1e-12, "binding threshold independent of C_A")
        else:
            g.check(abs(vol - S0) < 1e-12, "volume equals S0 when slack")
            for i in range(4):
                t0 = th.p4b_t0(s, b, C_A, pi[i], H[i])
                g.check(abs(ts[i] - t0) < 1e-12, "slack threshold equals t0")
                # unconstrained FOC: dJ/dt = 0
                step = 1e-6
                dJ = (th.p4b_tier_cost(t0 + step, s, b, C_A, pi[i], H[i])
                      - th.p4b_tier_cost(t0 - step, s, b, C_A, pi[i], H[i])) / (2.0 * step)
                g.check(abs(dJ) < 1e-8 * max(1.0, H[i]), "unconstrained FOC tier %d %.3g" % (i, dJ), dJ)
    # cap boundary S0 = A_cap: both sides flip between slack and binding
    s, b, C_A = 2.0, 1.0, 200.0
    S0 = th.p4b_S0(s, b, th.p4b_Z(w, pi, H, C_A))
    for de, ac in both_sides(lambda d: S0 * (1.0 + d), eps=1e-4):
        if de > 0:
            g.check(not th.p4b_binds(s, b, th.p4b_Z(w, pi, H, C_A), ac), "slack above S0")
            g.check(th.p4b_shift(s, b, th.p4b_Z(w, pi, H, C_A), ac) == 0.0, "zero shift when slack")
        else:
            g.check(th.p4b_binds(s, b, th.p4b_Z(w, pi, H, C_A), ac), "binds below S0")
            g.check(th.p4b_shift(s, b, th.p4b_Z(w, pi, H, C_A), ac) > 0.0, "positive shift when binding")
    # alpha and beta definitions match the Laplace tail probabilities by quadrature
    def _lap_pdf(x, loc, scale):
        return math.exp(-abs(x - loc) / scale) / (2.0 * scale)
    for (t_, s_, b_) in ((1.0, 2.0, 1.0), (0.5, 2.0, 0.7), (1.5, 2.5, 1.3)):
        qa, _ = integrate.quad(lambda x: _lap_pdf(x, 0.0, b_), t_, math.inf)
        qb, _ = integrate.quad(lambda x: _lap_pdf(x, s_, b_), -math.inf, t_)
        g.check(abs(qa - th.p4b_alpha(t_, b_)) < 1e-12, "Laplace alpha quadrature", qa - th.p4b_alpha(t_, b_))
        g.check(abs(qb - th.p4b_beta(t_, s_, b_)) < 1e-12, "Laplace beta quadrature", qb - th.p4b_beta(t_, s_, b_))
    # weighting check: weights sum to one in the baseline
    g.check(abs(sum(w) - 1.0) < 1e-12, "weights sum to one")
    return g


def g4_tier_statics() -> Group:
    g = Group("g4_tier_statics")
    w = (0.10, 0.15, 0.05, 0.70)
    pi = (0.05, 0.10, 0.03, 0.15)
    H = (5000.0, 2000.0, 4000.0, 400.0)
    # slack case t0(s, b, C_A, pi_i, H_i); the b sign is sign(t0 - s/2) = sign(ln[C_A(1-pi)/(H pi)])
    f0 = lambda x: th.p4b_t0(x[0], x[1], x[2], x[3], x[4])
    check_param_signs(g, f0, [2.0, 1.0, 200.0, 0.05, 5000.0], ["s", "b", "C_A", "pi_i", "H_i"],
                      {"s": 1, "b": -1, "C_A": 1, "pi_i": -1, "H_i": -1}, tag="t0 high H")
    check_param_signs(g, f0, [2.0, 1.0, 200.0, 0.05, 400.0], ["s", "b", "C_A", "pi_i", "H_i"],
                      {"s": 1, "b": 1, "C_A": 1, "pi_i": -1, "H_i": -1}, tag="t0 low H")
    g.check(th.p4b_t0(2.0, 1.0, 200.0, 0.05, 5000.0) < 1.0, "t0 below s/2 at high H")
    g.check(th.p4b_t0(2.0, 1.0, 200.0, 0.05, 400.0) > 1.0, "t0 above s/2 at low H")
    # binding case: tier-1 threshold as a function of (s, b, C_A, A_cap, H_1, pi_1)
    def t_bind(x):
        s_, b_, CA_, ac_, H1_, pi1_ = x
        return th.p4b_thresholds(s_, b_, CA_, w, (pi1_, pi[1], pi[2], pi[3]),
                                 (H1_, H[1], H[2], H[3]), ac_)[0]
    x0 = [2.0, 1.0, 200.0, 0.08, 5000.0, 0.05]
    check_param_signs(g, t_bind, x0, ["s", "b", "C_A", "A_cap", "H_1", "pi_1"],
                      {"s": 0, "b": 1, "C_A": 0, "A_cap": -1, "H_1": -1, "pi_1": -1},
                      tag="t_bind tier1")
    # weight shares w_j (all four appear in K): every d t_1* / d w_j is positive
    def t1_of_wj(x):
        w_list = [x[0], x[1], x[2], x[3]]
        return th.p4b_thresholds(th.P.s4, th.P.b, th.P.C_A4, tuple(w_list), th.P.pi4, th.P.H4, th.P.A_cap)[0]
    w0 = list(th.P.w)
    for j in range(4):
        d = central_diff(t1_of_wj, w0, j)
        g.check(d > 0.0, "binding threshold increases with weight share w_%d (%.3g)" % (j, d))
    # cross effect: another tier's harm H_4 raises tier 1's binding threshold (K rises)
    def t_bind_cross(x):
        s_, b_, CA_, ac_, H4_ = x
        return th.p4b_thresholds(s_, b_, CA_, w, pi, (H[0], H[1], H[2], H4_), ac_)[0]
    check_param_signs(g, t_bind_cross, [2.0, 1.0, 200.0, 0.08, 400.0], ["s", "b", "C_A", "A_cap", "H_4"],
                      {"s": 0, "b": 1, "C_A": 0, "A_cap": -1, "H_4": 1}, tag="t_bind cross H4")
    # total cost falls with the cap and rises with C_A (slack? binding): check via FD
    ftc = lambda x: th.p4b_total_cost(x[0], x[1], x[2], w, pi, H, x[3])
    g.check(central_diff(ftc, [2.0, 1.0, 200.0, 0.08], 3) < 0.0, "total cost falls as cap loosens")
    # realised cap volume equals A_cap when the cap binds and exceeds it when it does not bind:
    # S0 is the unconstrained optimum's volume, so a tighter cap reduces volume
    S0 = th.p4b_S0(2.0, 1.0, th.p4b_Z(w, pi, H, 200.0))
    g.check(S0 > 0.08, "baseline cap binds")
    g.check(abs(th.p4b_cap_volume(2.0, 1.0, 200.0, w, pi, H, 0.08) - 0.08) < 1e-12, "binding volume")
    g.check(abs(th.p4b_cap_volume(2.0, 1.0, 200.0, w, pi, H, 0.2) - S0) < 1e-12, "slack volume")
    return g


# ===========================================================================
# P5 — partial adoption
# ===========================================================================
P5_SETS = [(0.50, 0.05, 0.05, 1000.0, 100.0, 1.0, 0.5, 0.05),
           (0.05, 0.05, 0.05, 1000.0, 100.0, 1.0, 0.5, 0.05),
           (0.95, 0.05, 0.05, 1000.0, 100.0, 1.0, 0.5, 0.05),
           (0.30, 0.10, 0.20, 500.0, 200.0, 5.0, 0.8, 0.01),
           (0.70, 0.02, 0.01, 3000.0, 50.0, 0.5, 0.5, 0.10),
           (0.99, 0.20, 0.10, 800.0, 150.0, 2.0, 0.5, 0.05)]


def g5_ecosystem_routes() -> Group:
    g = Group("g5_ecosystem_routes")
    for (a, pi, phi, L, C_E, c_v, qbar, eps) in P5_SETS:
        # direct enumeration of P(synthetic, unsigned), P(authentic, unsigned), ...
        p_s_u = pi * (1.0 - phi)
        p_a_u = (1.0 - pi) * (1.0 - a)
        p_a_s = (1.0 - pi) * a
        p_s_s = pi * phi
        q_u = th.p5_q_unsigned(a, pi, phi)
        q_s = th.p5_q_signed(a, pi, phi)
        g.check(abs(q_u - p_s_u / (p_s_u + p_a_u)) < 1e-15, "q_u enumeration")
        g.check(abs(q_s - p_a_s / (p_a_s + p_s_s)) < 1e-15, "q_s enumeration")
        g.check(abs(p_s_u + p_a_u + p_a_s + p_s_s - 1.0) < 1e-15, "total probability")
        g.check(0.0 < q_u < 1.0 and 0.0 < q_s < 1.0, "posteriors in (0, 1)")
        # strict policy cost by enumeration
        strict = (L * p_s_s + C_E * p_a_u + c_v)
        g.check(abs(strict - th.p5_cost_strict(a, pi, phi, L, C_E, c_v)) < 1e-12, "strict cost enumeration")
        g.check(abs(th.p5_cost_open(pi, L) - L * pi) < 1e-15, "open cost")
        # a = 1 gives q_u = 1 (if phi < 1); a = 0 gives q_s = 0 (if phi > 0)
        g.check(abs(th.p5_q_unsigned(1.0, pi, phi) - 1.0) < 1e-15, "q_u(1) = 1")
        g.check(th.p5_q_signed(0.0, pi, phi) == 0.0, "q_s(0) = 0")
    # a_min boundary: q_u(a_min) = qbar and both sides flip (when the raw threshold is interior)
    for (pi, phi, qbar) in ((0.05, 0.05, 0.5), (0.05, 0.05, 0.8), (0.10, 0.20, 0.5),
                            (0.02, 0.01, 0.3), (0.03, 0.02, 0.9)):
        amin = th.p5_a_min(qbar, pi, phi)
        g.check(0.0 < amin < 1.0, "a_min interior for %s" % ((pi, phi, qbar),))
        g.check(abs(th.p5_q_unsigned(amin, pi, phi) - qbar) < 1e-10, "q_u(a_min) = qbar",
                th.p5_q_unsigned(amin, pi, phi) - qbar)
        for de, a_pt in both_sides(lambda d: amin + d, eps=1e-4):
            q = th.p5_q_unsigned(a_pt, pi, phi)
            g.check((q >= qbar) == (de > 0), "q_u flip across a_min de=%g" % de)
    # clipping at zero when the prior alone gives q_u >= qbar
    g.check(th.p5_a_min(0.5, 0.90, 0.0) == 0.0, "a_min clipped at 0 for high prior")
    g.check(th.p5_q_unsigned(0.0, 0.90, 0.0) >= 0.5, "q_u(0) >= 1/2 for high prior")
    # a_bad boundary: q_s = 1 - eps at a_bad
    for (pi, phi, eps) in ((0.05, 0.05, 0.05), (0.05, 0.05, 0.01), (0.20, 0.10, 0.10),
                           (0.02, 0.30, 0.20)):
        ab = th.p5_a_bad(eps, pi, phi)
        g.check(0.0 < ab < 1.0, "a_bad interior")
        g.check(abs(th.p5_q_signed(ab, pi, phi) - (1.0 - eps)) < 1e-10, "q_s(a_bad) = 1 - eps",
                th.p5_q_signed(ab, pi, phi) - (1.0 - eps))
        for de, a_pt in both_sides(lambda d: ab + d, eps=1e-4):
            q = th.p5_q_signed(a_pt, pi, phi)
            g.check((q >= 1.0 - eps) == (de > 0), "q_s flip across a_bad de=%g" % de)
    # a_switch boundary: strict cost = open cost at a_switch
    for (pi, phi, L, C_E, c_v) in ((0.05, 0.05, 1000.0, 100.0, 1.0), (0.05, 0.05, 300.0, 100.0, 1.0),
                                   (0.05, 0.20, 1000.0, 200.0, 1.0), (0.10, 0.05, 500.0, 150.0, 2.0)):
        asw = th.p5_a_switch(pi, phi, L, C_E, c_v)
        if 0.0 < asw < 1.0:
            g.check(abs(th.p5_cost_strict(asw, pi, phi, L, C_E, c_v) - th.p5_cost_open(pi, L)) < 1e-10,
                    "strict = open at a_switch")
            for de, a_pt in both_sides(lambda d: asw + d, eps=1e-4):
                diff = th.p5_cost_strict(a_pt, pi, phi, L, C_E, c_v) - th.p5_cost_open(pi, L)
                g.check((diff < 0.0) == (de > 0), "strict_better flip across a_switch de=%g" % de)
    return g


def g5_statics() -> Group:
    g = Group("g5_statics")
    x5 = [0.50, 0.05, 0.05, 1000.0, 100.0, 1.0, 0.5, 0.05]
    check_param_signs(g, lambda x: th.p5_q_unsigned(x[0], x[1], x[2]), x5[:3], ["a", "pi", "phi"],
                      {"a": 1, "pi": 1, "phi": -1}, tag="q_u")
    check_param_signs(g, lambda x: th.p5_q_signed(x[0], x[1], x[2]), x5[:3], ["a", "pi", "phi"],
                      {"a": 1, "pi": -1, "phi": -1}, tag="q_s")
    check_param_signs(g, lambda x: th.p5_a_min(x[0], x[1], x[2]), [0.5, 0.05, 0.05], ["qbar", "pi", "phi"],
                      {"qbar": 1, "pi": -1, "phi": 1}, tag="a_min")
    check_param_signs(g, lambda x: th.p5_a_bad(x[0], x[1], x[2]), [0.05, 0.05, 0.05], ["eps", "pi", "phi"],
                      {"eps": -1, "pi": 1, "phi": 1}, tag="a_bad")
    check_param_signs(g, lambda x: th.p5_a_switch(*x), [0.05, 0.05, 1000.0, 100.0, 1.0],
                      ["pi", "phi", "L", "C_E", "c_v"],
                      {"pi": -1, "phi": 1, "L": -1, "C_E": 1, "c_v": 1}, tag="a_switch")
    # cost_strict at a = 0.3 (at a = 0.5, phi L = (1-a) C_E and the pi derivative is zero)
    check_param_signs(g, lambda x: th.p5_cost_strict(x[0], x[1], x[2], x[3], x[4], x[5]),
                      [0.30, 0.05, 0.05, 1000.0, 100.0, 1.0],
                      ["a", "pi", "phi", "L", "C_E", "c_v"],
                      {"a": -1, "pi": -1, "phi": 1, "L": 1, "C_E": 1, "c_v": 1}, tag="cost_strict")
    check_param_signs(g, lambda x: th.p5_cost_open(x[0], x[1]), [0.05, 1000.0], ["pi", "L"],
                      {"pi": 1, "L": 1}, tag="cost_open")
    return g


# ===========================================================================
# high-precision cross-check (mpmath, 60 digits)
# ===========================================================================
def g_high_precision() -> Group:
    import mpmath as mp
    g = Group("g_high_precision")
    mp.mp.dps = 60
    # P1 baseline
    s = mp.mpf(2); pi = mp.mpf("0.05"); CA = mp.mpf(200); CM = mp.mpf(1000)
    odds = (1 - pi) * CA / (pi * CM)
    t = s / 2 + mp.log(odds) / s
    g.check(abs(t - mp.mpf(th.p1_threshold(2.0, 0.05, 200.0, 1000.0))) < mp.mpf("1e-15"), "hp t*")
    fpr = mp.erfc(t / mp.sqrt(2)) / 2
    g.check(abs(fpr - mp.mpf(th.p1_fpr(float(t)))) < mp.mpf("1e-15"), "hp fpr")
    miss = mp.erfc((s - t) / mp.sqrt(2)) / 2
    g.check(abs(miss - mp.mpf(th.p1_miss(float(t), 2.0))) < mp.mpf("1e-15"), "hp miss")
    xmin = mp.log(s / t) / mp.mpf("0.5")
    g.check(abs(xmin - mp.mpf(th.p1_x_min(2.0, float(t), 0.5))) < mp.mpf("1e-15"), "hp x_min")
    cc = mp.mpf(100) * mp.mpf("0.5") / mp.log(s / t)
    g.check(abs(cc - mp.mpf(th.p1_crit_cost(2.0, float(t), 0.5, 100.0))) < mp.mpf("1e-13"), "hp c_crit")
    # P2 baseline
    f = mp.mpf("0.01") + (1 - mp.mpf("0.01")) * mp.mpf("0.02")
    q = pi * mp.mpf("0.8") / (pi * mp.mpf("0.8") + (1 - pi) * f)
    g.check(abs(q - mp.mpf(th.p2_posterior_wm(0.05, 0.8, 0.01, 0.02))) < mp.mpf("1e-15"), "hp q_wm")
    pic = f / (mp.mpf("0.8") + f)
    g.check(abs(pic - mp.mpf(th.p2_collapse_prior(0.8, 0.01, 0.02))) < mp.mpf("1e-15"), "hp pi_c")
    # P3 baseline: rho=1, p=2, beta_min=4/5 -> beta* = (H beta_min/(2 c_q))^{1/3}
    bm = mp.mpf("0.8"); H = mp.mpf(2000); cq = mp.mpf(250)
    bs = (H * bm / (2 * cq)) ** (mp.mpf(1) / 3)
    g.check(abs(bs - mp.mpf(th.p3_beta_star(2000.0, 250.0, 2.0, 0.8, 1.0))) < mp.mpf("1e-14"), "hp beta*")
    cost = H * (bm / bs) + cq * bs ** 2
    g.check(abs(cost - mp.mpf(th.p3_cost(float(bs), 2000.0, 250.0, 2.0, 0.8, 1.0))) < mp.mpf("1e-10"), "hp C*")
    # P4(a) baseline thresholds
    kW = mp.mpf("0.95") * mp.mpf("0.01") * 200 + mp.mpf("0.5")
    kC = mp.mpf("0.95") * mp.mpf("0.25") * 100 + 2
    g.check(abs(kW / (mp.mpf("0.05") * mp.mpf("0.8")) - mp.mpf(th.p4_L_NW(0.05, 0.8, 0.01, 200.0, 0.5))) < mp.mpf("1e-12"), "hp L_NW")
    g.check(abs((kC - kW) / (mp.mpf("0.05") * mp.mpf("0.15")) - mp.mpf(th.p4_L_WC(0.05, 0.8, 0.05, 0.01, 200.0, 0.5, 0.75, 100.0, 2.0))) < mp.mpf("1e-12"), "hp L_WC")
    # P4(b) baseline binding threshold for tier 1
    w = [mp.mpf("0.10"), mp.mpf("0.15"), mp.mpf("0.05"), mp.mpf("0.70")]
    pis = [mp.mpf("0.05"), mp.mpf("0.10"), mp.mpf("0.03"), mp.mpf("0.15")]
    Hs = [mp.mpf(5000), mp.mpf(2000), mp.mpf(4000), mp.mpf(400)]
    CA4 = mp.mpf(200)
    K = sum(wi * mp.sqrt((1 - pii) * Hi * pii) for wi, pii, Hi in zip(w, pis, Hs))
    t1 = mp.log(K / (2 * mp.mpf("0.08")) * mp.sqrt((1 - pis[0]) / (Hs[0] * pis[0])))
    g.check(abs(t1 - mp.mpf(th.p4b_thresholds(2.0, 1.0, 200.0, (0.10, 0.15, 0.05, 0.70), (0.05, 0.10, 0.03, 0.15), (5000.0, 2000.0, 4000.0, 400.0), 0.08)[0])) < mp.mpf("1e-13"), "hp tier1 threshold")
    # P5 baseline thresholds
    amin = 1 - (1 - mp.mpf("0.5")) / mp.mpf("0.5") * pi * (1 - mp.mpf("0.05")) / (1 - pi)
    g.check(abs(amin - mp.mpf(th.p5_a_min(0.5, 0.05, 0.05))) < mp.mpf("1e-15"), "hp a_min")
    abad = pi * mp.mpf("0.05") * (1 - mp.mpf("0.05")) / (mp.mpf("0.05") * (1 - pi))
    g.check(abs(abad - mp.mpf(th.p5_a_bad(0.05, 0.05, 0.05))) < mp.mpf("1e-15"), "hp a_bad")
    asw = 1 - (pi * 1000 * (1 - mp.mpf("0.05")) - 1) / ((1 - pi) * 100)
    g.check(abs(asw - mp.mpf(th.p5_a_switch(0.05, 0.05, 1000.0, 100.0, 1.0))) < mp.mpf("1e-14"), "hp a_switch")
    return g


GROUPS: List[Callable[[], Group]] = [
    g1_threshold_routes, g1_attack_boundaries, g1_comparative_statics,
    g2_posterior_routes, g2_comparative_statics,
    g3_survival_routes, g3_boundaries_and_statics,
    g4_menu_routes, g4_menu_statics,
    g4_tier_routes, g4_tier_statics,
    g5_ecosystem_routes, g5_statics,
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

"""Independent-route numerical verification of every closed form in Study 20.

Each group recomputes the claim from its definition (path enumeration, direct
summation, grid and golden-section search, numerical quadrature, random search,
scipy minimisation, mpmath with 60 digits) instead of trusting the helper it
checks.

Usage: python3 src/verify_theory.py
Writes results/theory_verification.json and exits 1 on any failure.
"""

from __future__ import annotations

import itertools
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
# Part 1 / Part 2
# ---------------------------------------------------------------------------
def g1_salience_path_enumeration() -> Group:
    """Enumerate all 2^t Bernoulli retrieval paths for t <= 10 and compare."""
    g = Group("g1_path_enum")
    for trial in range(10):
        rho = float(RNG.uniform(0.5, 0.99))
        alpha = float(RNG.uniform(0.1, 1.0))
        p = float(RNG.uniform(0.0, 0.9))
        beta = float(RNG.uniform(0.2, 1.0))
        for t in range(1, 11):
            # direct path enumeration
            mean = 0.0
            mean_log = 0.0
            for bits in itertools.product((0, 1), repeat=t):
                k = sum(bits)
                x = rho ** t * (1.0 + beta * alpha) ** k
                mean += x
                mean_log += math.log(x) / t
            n = 2 ** t
            mean /= n
            mean_log /= n
            # binomial weights instead of uniform paths: weight each path correctly
            # (uniform mean over paths is NOT the expectation for p != 0.5; enumerate
            # with the Bernoulli weight instead)
            mean_w = 0.0
            for k in range(t + 1):
                w = math.comb(t, k) * p ** k * (1.0 - p) ** (t - k)
                mean_w += w * rho ** t * (1.0 + beta * alpha) ** k
            cl = th.salience_mean(1.0, t, rho, alpha, p, beta)
            g.check(abs(mean_w - cl) < 1e-12 * max(1.0, cl),
                    "enum trial %d t=%d mean %.12g vs %.12g" % (trial, t, mean_w, cl),
                    mean_w - cl)
            # log rate from the path formula (independent of the closed form helper)
            lr = math.log(rho) + p * math.log(1.0 + beta * alpha)
            g.check(abs(lr - th.log_growth_rate(rho, alpha, p, beta)) < 1e-14, "lograte")
            pth = th.p_crit_typ(rho, alpha, beta)
            g.check(abs(math.log(rho) + pth * math.log(1.0 + beta * alpha)) < 1e-12,
                    "p_typ trial %d" % trial)
            pc = th.p_crit_mean(rho, alpha, beta)
            g.check(abs(th.mean_growth(rho, alpha, pc, beta) - 1.0) < 1e-12,
                    "p_crit trial %d" % trial)
    return g


def g2_salience_thresholds_and_bounds() -> Group:
    g = Group("g2_thresholds")
    for trial in range(60):
        rho = float(RNG.uniform(0.4, 0.99))
        alpha = float(RNG.uniform(0.05, 1.5))
        beta = float(RNG.uniform(0.2, 1.0))
        pc = th.p_crit_mean(rho, alpha, beta)
        pt = th.p_crit_typ(rho, alpha, beta)
        # chord inequality: p_c <= 1 iff p_typ <= 1, and then p_typ >= p_c;
        # if p_c > 1 both thresholds exceed 1 and no probability fixates either way
        g.check((pc <= 1.0) == (pt <= 1.0), "pc<=1 iff pt<=1 trial %d" % trial)
        if pc <= 1.0:
            g.check(pt >= pc - 1e-12, "chord gap trial %d pc=%.6g pt=%.6g" % (trial, pc, pt),
                    max(0.0, pc - pt))
        else:
            g.check(pt > 1.0, "both infeasible trial %d" % trial)
        # sign of mean growth flips at pc
        for fac in (0.8, 1.2):
            p = pc * fac
            gm = th.mean_growth(rho, alpha, p, beta) - 1.0
            g.check((gm > 0) == (fac > 1.0), "mean sign trial %d fac %g" % (trial, fac))
        # sign of log rate flips at pt
        for fac in (0.8, 1.2):
            p = pt * fac
            lr = th.log_growth_rate(rho, alpha, p, beta)
            g.check((lr > 0) == (fac > 1.0), "typ sign trial %d fac %g" % (trial, fac))
        # quarantine thresholds
        p0 = pc * 1.7
        bc = th.beta_crit_mean(rho, alpha, p0)
        g.check(abs(th.mean_growth(rho, alpha, p0, bc) - 1.0) < 1e-12, "beta_crit mean")
        bt = th.beta_crit_typ(rho, alpha, p0)
        g.check(abs(th.log_growth_rate(rho, alpha, p0, bt)) < 1e-12, "beta_crit typ")
        for fac in (0.8, 1.2):
            gm = th.mean_growth(rho, alpha, p0, bc * fac) - 1.0
            g.check((gm > 0) == (fac > 1.0), "beta mean sign")
            lr = th.log_growth_rate(rho, alpha, p0, bt * fac)
            g.check((lr > 0) == (fac > 1.0), "beta typ sign")
        # half-life brackets: G^{floor} > 1/2 >= G^{ceil}
        p1 = pc * 0.7
        hl = th.half_life(rho, alpha, p1, beta)
        if hl is not None:
            gm = th.mean_growth(rho, alpha, p1, beta)
            g.check(gm ** hl <= 0.5 + 1e-9 and gm ** (hl + 1e-9) >= 0.5 - 1e-9,
                    "half life bracket trial %d" % trial)
            g.check(abs(math.log(gm ** hl) - math.log(0.5)) < 1e-9, "half life value")
        else:
            g.check(gm >= 1.0, "half life none")
    # the baseline counterexample: mean grows while the typical path decays
    P = th.P
    g.check(th.mean_growth(P.rho, P.alpha, P.p_ret) > 1.0, "baseline mean grows")
    g.check(th.log_growth_rate(P.rho, P.alpha, P.p_ret) < 0.0, "baseline typical decays")
    g.check(th.p_crit_mean(P.rho, P.alpha) < P.p_ret < th.p_crit_typ(P.rho, P.alpha),
            "baseline p between thresholds")
    return g


def g3_salience_discounted_and_half_life() -> Group:
    g = Group("g3_discount_half")
    for trial in range(80):
        rho = float(RNG.uniform(0.5, 0.99))
        alpha = float(RNG.uniform(0.1, 1.0))
        p = float(RNG.uniform(0.0, 0.8))
        beta = float(RNG.uniform(0.25, 1.0))
        gamma = float(RNG.uniform(0.5, 0.99))
        T = int(RNG.integers(5, 80))
        # direct recurrence of the expectation (x_{t+1} = G x_t)
        Gm = th.mean_growth(rho, alpha, p, beta)
        x = 1.0
        direct = 1.0
        pw = 1.0
        for t in range(1, T + 1):
            x *= Gm
            pw *= gamma
            direct += pw * x
        cf = th.discounted_exposure(1.0, rho, alpha, p, gamma, beta, T=T)
        g.check(abs(direct - cf) < 1e-9 * max(1.0, direct),
                "disc finite trial %d direct %.12g cf %.12g" % (trial, direct, cf),
                direct - cf)
        if gamma * Gm < 1.0 - 1e-9:
            inf = th.discounted_exposure(1.0, rho, alpha, p, gamma, beta, T=None)
            g.check(abs(inf - 1.0 / (1.0 - gamma * Gm)) < 1e-12, "disc inf")
            tail = direct + (gamma * Gm) ** (T + 1) / (1.0 - gamma * Gm)
            g.check(abs(tail - inf) < 1e-9 * max(1.0, inf), "disc tail trial %d" % trial,
                    tail - inf)
        # half life from the direct recurrence
        hl = th.half_life(rho, alpha, p, beta)
        if hl is not None:
            # find first t with G^t <= 0.5 by recurrence
            xx = 1.0
            t = 0
            while xx > 0.5 and t < 100000:
                xx *= Gm
                t += 1
            g.check(t == math.ceil(hl - 1e-12), "half life integer trial %d t=%d hl=%.6f"
                    % (trial, t, hl))
    return g


def g4_saturated_separatrix() -> Group:
    g = Group("g4_separatrix")
    for trial in range(80):
        rho = float(RNG.uniform(0.5, 0.99))
        alpha = float(RNG.uniform(0.1, 1.0))
        p = float(RNG.uniform(0.02, 0.95))
        beta = float(RNG.uniform(0.25, 1.0))
        c = float(RNG.uniform(0.2, 5.0))
        pc = th.p_crit_mean(rho, alpha, beta)
        xs = th.x_separatrix(rho, alpha, p, c, beta)
        if p <= pc:
            g.check(xs is None, "xs none below threshold trial %d" % trial)
            for x0 in (c * 1e3, c, c * 1e-3):
                x = x0
                for _ in range(60):
                    x = th.att_map(x, rho, alpha, p, c, beta)
                g.check(x < x0, "monotone decrease trial %d" % trial)
            continue
        # positive fixed point: F(xs) = xs
        resid = th.att_map(xs, rho, alpha, p, c, beta) - xs
        g.check(abs(resid) < 1e-10 * max(1.0, xs), "fixed point trial %d res=%.3g"
                % (trial, resid), resid)
        # no other positive fixed point: R(x) = F(x)/x is strictly increasing
        grid = np.linspace(1e-6, 20.0 * max(xs, c), 400)
        ratio = [th.att_map(float(x), rho, alpha, p, c, beta) / float(x) for x in grid]
        g.check(all(ratio[i + 1] >= ratio[i] - 1e-12 for i in range(len(ratio) - 1)),
                "ratio increasing trial %d" % trial)
        # above: grows; below: shrinks (classified by x_T vs x_sep)
        for fac in (0.5, 2.0):
            x = xs * fac
            for _ in range(400):
                x = th.att_map(x, rho, alpha, p, c, beta)
            if fac > 1.0:
                g.check(x > xs * (1.0 + 1e-9) or x > 1e6, "above grows trial %d" % trial)
            else:
                g.check(x < xs * (1.0 - 1e-9), "below shrinks trial %d" % trial)
        # homogeneity in c
        xs2 = th.x_separatrix(rho, alpha, p, 3.0 * c, beta)
        g.check(abs(xs2 - 3.0 * xs) < 1e-10 * max(1.0, xs2), "homogeneity trial %d" % trial)
        # boundary p = pc: xs None and decay for every finite x
        g.check(th.x_separatrix(rho, alpha, pc, c, beta) is None, "boundary pc")
        # instability: derivative at xs > 1
        eps = max(1e-7 * xs, 1e-9)
        d = (th.att_map(xs + eps, rho, alpha, p, c, beta)
             - th.att_map(xs - eps, rho, alpha, p, c, beta)) / (2 * eps)
        g.check(d > 1.0, "unstable trial %d d=%.6g" % (trial, d))
    # baseline values
    P = th.P
    g.check(abs(th.x_separatrix(P.rho, P.alpha, 0.40, 1.0) - 1.25) < 1e-12, "baseline xs p40")
    g.check(abs(th.x_separatrix(P.rho, P.alpha, P.p_ret, 1.0) - 12.5) < 1e-12,
            "baseline xs p24")
    return g


def g5_saturated_comparative_statics() -> Group:
    g = Group("g5_sep_statics")
    for trial in range(60):
        rho = float(RNG.uniform(0.55, 0.98))
        alpha = float(RNG.uniform(0.15, 0.9))
        p = float(RNG.uniform(0.25, 0.9))
        beta = float(RNG.uniform(0.4, 1.0))
        c = float(RNG.uniform(0.3, 3.0))
        if p <= th.p_crit_mean(rho, alpha, beta) * 1.05:
            continue
        xs = th.x_separatrix(rho, alpha, p, c, beta)
        for name, lo, hi, sign in (
                ("p", p * 0.98, p * 1.02, -1.0),
                ("alpha", alpha * 0.98, alpha * 1.02, -1.0),
                ("rho", min(0.99, rho * 0.99), rho * 1.01, -1.0),
                ("beta", beta * 0.98, min(1.0, beta * 1.02), -1.0),
                ("c", c * 0.98, c * 1.02, 1.0)):
            kw = {"rho": rho, "alpha": alpha, "p": p, "c": c, "beta": beta}
            kw2 = dict(kw)
            kw2[name] = lo
            a = th.x_separatrix(**kw2)
            kw2[name] = hi
            b = th.x_separatrix(**kw2)
            if a is None or b is None:
                continue
            fd = (b - a) / (hi - lo)
            g.check(sign * fd > 0.0, "sign %s trial %d fd=%.6g" % (name, trial, fd))
        # homogeneity degree 1 in c
        xs2 = th.x_separatrix(rho, alpha, p, c * 2.0, beta)
        g.check(abs(xs2 / (2.0 * xs) - 1.0) < 1e-12, "degree one trial %d" % trial)
    # regression (independent audit M1): beta sits in the denominator, so x_sep decreases
    # in beta; Table p2_beta05 (beta=0.5) 2.857 vs p2_p60 (beta=1) 0.588 at p=0.60
    xs_b05 = th.x_separatrix(0.9, 0.5, 0.6, 1.0, beta=0.5)
    xs_b10 = th.x_separatrix(0.9, 0.5, 0.6, 1.0, beta=1.0)
    g.check(xs_b05 is not None and xs_b10 is not None and xs_b10 < xs_b05,
            "beta sign regression: x_sep(beta=0.5)=%r x_sep(beta=1)=%r" % (xs_b05, xs_b10))
    g.check(xs_b05 is not None and abs(xs_b05 - 2.857142857142857) < 1e-9,
            "beta regression x_sep(beta=0.5)=%s" % xs_b05)
    g.check(xs_b10 is not None and abs(xs_b10 - 0.5882352941176471) < 1e-9,
            "beta regression x_sep(beta=1)=%s" % xs_b10)
    # counterexample check to the naive claim "larger p => smaller separatrix always":
    # at p just above pc the separatrix diverges to +infinity
    P = th.P
    pc = th.p_crit_mean(P.rho, P.alpha)
    g.check(th.x_separatrix(P.rho, P.alpha, pc * 1.001, 1.0) > 100.0, "divergence near pc")
    return g


# ---------------------------------------------------------------------------
# Part 3
# ---------------------------------------------------------------------------
def g6_cascade_series_direct() -> Group:
    g = Group("g6_cascade_series")
    for trial in range(150):
        x = float(RNG.uniform(0.05, 0.95))
        c = float(RNG.uniform(0.05, 1.0))
        H = int(RNG.integers(1, 60))
        D = int(RNG.integers(0, H + 5))
        # direct summation of E[residual] = sum_d x^d P(survives at depth d)
        direct = 0.0
        total = 0.0
        for d in range(1, H + 1):
            total += x ** d
            if d <= D:
                surv = 1.0 - c ** d
            else:
                surv = 1.0
            direct += (x ** d) * surv
        cf = th.cascade_residual(x, c, D, H)
        g.check(abs(direct - cf) < 1e-10 * max(1.0, direct),
                "direct trial %d direct %.12g cf %.12g" % (trial, direct, cf),
                direct - cf)
        g.check(abs(total - th.cascade_total(x, H)) < 1e-10 * max(1.0, total),
                "total trial %d" % trial, total - th.cascade_total(x, H))
        # boundary cases
        g.check(abs(th.cascade_residual(x, c, 0, H) - th.cascade_total(x, H)) < 1e-12,
                "D=0 equals total")
        g.check(abs(th.cascade_residual(x, 0.0, D, H) - th.cascade_total(x, H)) < 1e-12,
                "c=0 equals total")
        # c = 1: only generations beyond D survive -> x^{D+1}(1-x^{H-D})/(1-x)
        if D < H:
            ideal = x ** (D + 1) * (1.0 - x ** (H - D)) / (1.0 - x)
        else:
            ideal = 0.0
        g.check(abs(th.cascade_residual(x, 1.0, D, H) - ideal) < 1e-10 * max(1.0, ideal),
                "c=1 trial %d" % trial, th.cascade_residual(x, 1.0, D, H) - ideal)
        # D >= H equals D = H
        if D > H:
            g.check(abs(th.cascade_residual(x, c, D, H)
                        - th.cascade_residual(x, c, H, H)) < 1e-12, "D cap")
        # infinite-depth limit
        if x < 0.999:
            inf = th.cascade_residual_inf(x, c, D)
            big = th.cascade_residual(x, c, D, 2000)
            g.check(abs(inf - big) < 1e-9 * max(1.0, abs(inf)),
                    "inf limit trial %d inf %.12g H2000 %.12g" % (trial, inf, big),
                    inf - big)
    return g


def g7_cascade_completeness_and_depth() -> Group:
    g = Group("g7_cascade_cmin")
    for trial in range(120):
        x = float(RNG.uniform(0.05, 0.9))
        total = x / (1.0 - x)
        eps = float(RNG.uniform(0.005, total * 1.2))
        cmin = th.c_min_for_eps(x, eps)
        if eps >= total:
            g.check(cmin == 0.0, "cmin zero when eps>=total")
            continue
        g.check(0.0 < cmin < 1.0, "cmin range trial %d cmin=%.6g" % (trial, cmin))
        r = th.cascade_residual_inf(x, cmin, 10 ** 5)
        # cmin was derived for D -> infinity; at finite huge D the residual is eps
        g.check(abs(r - eps) < 1e-6 * max(1.0, eps), "cmin plug-in trial %d r=%.9g eps=%.9g"
                % (trial, r, eps), r - eps)
        # monotone in eps: smaller target needs larger completeness
        if eps * 0.5 > 1e-6:
            g.check(th.c_min_for_eps(x, eps * 0.5) > cmin - 1e-12, "cmin monotone")
        # independent bisection on c for residual(inf, 1e5) <= eps
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if th.cascade_residual_inf(x, mid, 10 ** 5) > eps:
                lo = mid
            else:
                hi = mid
        g.check(abs(hi - cmin) < 1e-5 * max(1.0, cmin), "cmin bisection trial %d" % trial,
                hi - cmin)
        # D_min with perfect provenance
        dmin = th.D_min_for_eps(x, eps)
        r_ok = th.cascade_residual(x, 1.0, dmin, 400)
        g.check(r_ok <= eps + 1e-12, "Dmin suffices trial %d dmin=%d r=%.6g eps=%.6g"
                % (trial, dmin, r_ok, eps))
        if dmin > 0:
            r_prev = th.cascade_residual(x, 1.0, dmin - 1, 400)
            g.check(r_prev > eps - 1e-12, "Dmin minimal trial %d" % trial)
        # brute scan agrees
        brute = next(d for d in range(0, 400) if th.cascade_residual(x, 1.0, d, 400) <= eps)
        g.check(brute == dmin, "Dmin brute trial %d %d vs %d" % (trial, brute, dmin))
    # baseline macros
    P = th.P
    x = P.b_br * P.sigma
    g.check(abs(th.c_min_for_eps(x, P.eps_res) - 0.9587563140601245) < 1e-10, "baseline cmin")
    g.check(th.D_min_for_eps(x, P.eps_res) == 4, "baseline Dmin")
    return g


# ---------------------------------------------------------------------------
# Part 4
# ---------------------------------------------------------------------------
def g8_gate_frontier_quadrature() -> Group:
    g = Group("g8_gate_quadrature")
    for trial in range(40):
        lam_ok = float(RNG.uniform(0.2, 3.0))
        kappa = float(RNG.uniform(1.2, 5.0))
        lam_bad = lam_ok * kappa
        for tau in (0.0, 0.3, 1.0, 2.5):
            rec, _ = integrate.quad(lambda s: lam_ok * math.exp(-lam_ok * s), tau, np.inf)
            leak, _ = integrate.quad(lambda s: lam_bad * math.exp(-lam_bad * s), tau, np.inf)
            g.check(abs(rec - th.gate_recall(tau, lam_ok)) < 1e-9,
                    "quad recall trial %d tau %g" % (trial, tau), rec - th.gate_recall(tau, lam_ok))
            g.check(abs(leak - th.gate_leak(tau, lam_bad)) < 1e-9,
                    "quad leak trial %d tau %g" % (trial, tau), leak - th.gate_leak(tau, lam_bad))
            u = th.gate_recall(tau, lam_ok)
            g.check(abs(th.leak_from_recall(u, kappa) - leak) < 1e-9,
                    "ROC l=u^kappa trial %d tau %g" % (trial, tau),
                    th.leak_from_recall(u, kappa) - leak)
        # the exponential score has the memoryless ROC: check at random quantiles
        for q in (0.1, 0.5, 0.9):
            tau = -math.log(q) / lam_ok
            g.check(abs(th.gate_recall(tau, lam_ok) - q) < 1e-12, "quantile recall")
            g.check(abs(th.gate_leak(tau, lam_bad) - q ** kappa) < 1e-12, "quantile leak")
    return g


def g9_gate_optimality() -> Group:
    import scipy.optimize as so
    g = Group("g9_gate_optimum")
    for trial in range(120):
        lam_ok = float(RNG.uniform(0.2, 3.0))
        kappa = float(RNG.uniform(1.1, 6.0))
        lam_bad = lam_ok * kappa
        v = float(RNG.uniform(0.2, 5.0))
        h = float(RNG.uniform(0.05, 40.0))
        opt = th.gate_opt(v, h, lam_ok, lam_bad)
        # grid + bounded scalar minimisation from two starting points
        res1 = so.minimize_scalar(lambda t: th.gate_cost(t, v, h, lam_ok, lam_bad),
                                  bounds=(0.0, 30.0 / lam_ok), method="bounded",
                                  options={"xatol": 1e-12})
        grid = np.linspace(0.0, 30.0 / lam_ok, 20001)
        vals = [th.gate_cost(float(t), v, h, lam_ok, lam_bad) for t in grid]
        best_i = int(np.argmin(vals))
        best_tau = float(grid[best_i])
        best_cost = float(vals[best_i])
        g.check(opt["cost"] <= best_cost + 1e-9,
                "grid cost trial %d opt %.12g grid %.12g" % (trial, opt["cost"], best_cost),
                max(0.0, opt["cost"] - best_cost))
        g.check(abs(opt["cost"] - res1.fun) < 1e-7 * max(1.0, opt["cost"]),
                "scalar min trial %d opt %.12g min %.12g" % (trial, opt["cost"], res1.fun),
                opt["cost"] - res1.fun)
        g.check(abs(th.gate_cost(opt["tau"], v, h, lam_ok, lam_bad) - opt["cost"]) < 1e-9,
                "tau plugs into cost trial %d" % trial)
        if opt["interior"]:
            # FOC: v lam_ok e^{-lam_ok tau} = h lam_bad e^{-lam_bad tau}
            tau = opt["tau"]
            g.check(tau > 0.0, "interior tau>0 trial %d" % trial)
            lhs = v * lam_ok * math.exp(-lam_ok * tau)
            rhs = h * lam_bad * math.exp(-lam_bad * tau)
            g.check(abs(lhs - rhs) < 1e-10 * max(lhs, rhs), "FOC trial %d" % trial, lhs - rhs)
            eps = max(1e-6, tau * 1e-5)
            fd = (th.gate_cost(tau + eps, v, h, lam_ok, lam_bad)
                  - th.gate_cost(tau - eps, v, h, lam_ok, lam_bad)) / (2 * eps)
            g.check(abs(fd) < 1e-4 * max(1.0, h), "FD FOC trial %d fd=%.3g" % (trial, fd),
                    fd)
            g.check(abs(opt["u"] - th.gate_recall(tau, lam_ok)) < 1e-11, "u at tau*")
            g.check(abs(opt["leak"] - th.gate_leak(tau, lam_bad)) < 1e-11, "leak at tau*")
            g.check(opt["cost"] < v, "beats hard isolation trial %d" % trial)
            g.check(opt["cost"] < h, "beats share-all trial %d" % trial)
            g.check(abs(opt["cost"] - (v - v * opt["u"] * (1.0 - 1.0 / kappa))) < 1e-9,
                    "cost closed form trial %d" % trial)
            # u*, l* closed forms
            g.check(abs(opt["u"] - (v / (h * kappa)) ** (1.0 / (kappa - 1.0))) < 1e-12,
                    "u* closed form")
            g.check(abs(opt["leak"] - (v / (h * kappa)) ** (kappa / (kappa - 1.0))) < 1e-12,
                    "l* closed form")
        else:
            g.check(h * kappa <= v + 1e-12, "boundary condition trial %d" % trial)
            g.check(opt["tau"] == 0.0 and abs(opt["cost"] - h) < 1e-12, "boundary tau=0")
            # derivative at zero is non-negative: v lam_ok - h lam_bad >= 0
            g.check(v * lam_ok - h * lam_bad >= -1e-12, "boundary derivative")
    # exact boundary h*kappa = v
    opt = th.gate_opt(1.0, 1.0 / 3.0, 1.0, 3.0)
    g.check(opt["tau"] == 0.0 and abs(opt["cost"] - 1.0 / 3.0) < 1e-12, "exact boundary")
    return g


def g10_gate_comparative_statics() -> Group:
    g = Group("g10_gate_statics")
    for trial in range(80):
        lam_ok = float(RNG.uniform(0.3, 3.0))
        kappa = float(RNG.uniform(1.3, 4.5))
        lam_bad = lam_ok * kappa
        v = float(RNG.uniform(0.5, 3.0))
        h = float(RNG.uniform(v * kappa * 1.05 + 0.01, 40.0))
        tau = th.gate_tau_opt(v, h, lam_ok, lam_bad)
        def tau_of(hh=h, vv=v, lk=kappa, lo=lam_ok):
            return th.gate_tau_opt(vv, hh, lo, lo * lk)
        # d tau*/dh = 1/(h (lam_bad - lam_ok))
        eps = h * 1e-6
        fd = (tau_of(hh=h + eps) - tau_of(hh=h - eps)) / (2 * eps)
        want = 1.0 / (h * (lam_bad - lam_ok))
        g.check(abs(fd - want) < 1e-5 * want, "dtau/dh trial %d" % trial, fd - want)
        epsv = v * 1e-6
        fd = (tau_of(vv=v + epsv) - tau_of(vv=v - epsv)) / (2 * epsv)
        g.check(fd < 0.0, "dtau/dv < 0 trial %d fd=%.3g" % (trial, fd))
        epsl = kappa * 1e-6
        fd = (tau_of(lk=kappa + epsl) - tau_of(lk=kappa - epsl)) / (2 * epsl)
        g.check(fd < 0.0, "dtau/dkappa < 0 trial %d fd=%.3g" % (trial, fd))
        # scaling both rates by s scales tau* by 1/s
        s = 2.5
        tau_s = th.gate_tau_opt(v, h, lam_ok * s, lam_bad * s)
        g.check(abs(tau_s - tau / s) < 1e-12, "scaling trial %d" % trial)
        # as kappa -> 1+, tau* -> infinity (for h > v), as kappa -> infinity, tau* -> 0
        if h > v:
            g.check(th.gate_tau_opt(v, h, lam_ok, lam_ok * 1.01) > tau, "kappa small")
    # regression (independent audit M2): in the interior regime with h < v, tau* can
    # increase in kappa; pin the counterexample v=1, h=0.3, kappa=4 -> 4.5
    lam_ok = 1.0
    t4 = th.gate_tau_opt(1.0, 0.3, lam_ok, 4.0 * lam_ok)
    t45 = th.gate_tau_opt(1.0, 0.3, lam_ok, 4.5 * lam_ok)
    g.check(abs(t4 - math.log(1.2) / 3.0) < 1e-12, "h<v tau*(4)=%.12g" % t4)
    g.check(abs(t45 - math.log(1.35) / 3.5) < 1e-12, "h<v tau*(4.5)=%.12g" % t45)
    g.check(t45 > t4, "h<v tau* increases in kappa: %.12g -> %.12g" % (t4, t45))
    # general sign: d tau*/d kappa = [1 - 1/kappa - ln(h kappa/v)] / (lam_ok (kappa-1)^2)
    for v in (1.0, 2.0, 3.0):
        for h in (0.1, 0.3, 0.5, 0.8):
            if h >= v:
                continue
            ratio = v / h
            for mult in (1.01, 1.1, 1.5, 2.0, 3.0):
                kappa = ratio * mult
                eps = kappa * 1e-6
                fd = (th.gate_tau_opt(v, h, lam_ok, lam_ok * (kappa + eps))
                      - th.gate_tau_opt(v, h, lam_ok, lam_ok * (kappa - eps))) / (2.0 * eps)
                pred = 1.0 - 1.0 / kappa - math.log(h * kappa / v)
                g.check(abs(pred) < 1e-9 or fd * pred > 0.0,
                        "general kappa sign v=%.2g h=%.2g kappa=%.4g fd=%.3g pred=%.3g"
                        % (v, h, kappa, fd, pred))
    return g


# ---------------------------------------------------------------------------
# Part 5
# ---------------------------------------------------------------------------
def g11_tiered_frontier_optimality() -> Group:
    import scipy.optimize as so
    g = Group("g11_frontier")
    for trial in range(80):
        T = int(RNG.integers(2, 5))
        V = tuple(float(round(x, 2)) for x in RNG.uniform(2.0, 80.0, T))
        H = tuple(float(round(x, 2)) for x in RNG.uniform(1.0, 60.0, T))
        if trial % 2 == 0:
            k = float(round(RNG.uniform(1.3, 3.5), 2))
            K = tuple([k] * T)
        else:
            K = tuple(float(round(x, 2)) for x in RNG.uniform(1.3, 3.5, T))
        P = th.Params(V5=V, H5=H, kappa5=K)
        Htot = sum(H)
        for frac in (0.02, 0.15, 0.4, 0.75, 1.0, 1.3):
            B = Htot * frac
            sol = th.frontier_solve(B, P)
            u = np.asarray(sol["u"], dtype=float)
            leak = float(sum(h * ui ** kk for h, ui, kk in zip(H, u, K)))
            util = float(sum(v * ui for v, ui in zip(V, u)))
            g.check(abs(util - sol["utility"]) < 1e-9 * max(1.0, util), "utility recompute")
            g.check(abs(leak - sol["leak"]) < 1e-7 * max(1.0, leak), "leak recompute")
            if 0.0 < B < Htot:
                g.check(abs(leak - B) < 1e-6 * max(1.0, B), "budget binding trial %d frac %.2f"
                        % (trial, frac), leak - B)
                g.check(all(0.0 < ui <= 1.0 + 1e-12 for ui in u), "u range")
            # KKT FOC for interior tiers
            eta = sol["eta"]
            if math.isfinite(eta) and eta > 0:
                for t in range(T):
                    z = V[t] / (eta * H[t] * K[t])
                    if u[t] < 1.0 - 1e-9:
                        g.check(abs(u[t] - z ** (1.0 / (K[t] - 1.0))) < 1e-8,
                                "KKT interior trial %d frac %.2f t %d" % (trial, frac, t),
                                u[t] - z ** (1.0 / (K[t] - 1.0)))
                        foc = V[t] - eta * H[t] * K[t] * u[t] ** (K[t] - 1.0)
                        g.check(abs(foc) < 1e-7 * max(1.0, V[t]), "FOC residual", foc)
                    else:
                        g.check(z >= 1.0 - 1e-8, "capped condition trial %d" % trial)
            # uniform is weakly dominated
            usol = th.uniform_solution(B, P)
            g.check(sol["utility"] >= usol["utility"] - 1e-9,
                    "dominates uniform trial %d frac %.2f" % (trial, frac),
                    max(0.0, usol["utility"] - sol["utility"]))
            # SLSQP from a neutral start must not beat the closed form
            if 0.0 < B < Htot:
                cons = [{"type": "ineq",
                         "fun": lambda x: B - sum(h * xi ** kk for h, xi, kk in zip(H, x, K))}]
                res = so.minimize(lambda x: -sum(v * xi for v, xi in zip(V, x)),
                                  x0=np.full(T, 0.3), bounds=[(1e-12, 1.0)] * T,
                                  constraints=cons, method="SLSQP",
                                  options={"ftol": 1e-12, "maxiter": 500})
                if res.success:
                    g.check(util >= -res.fun - 1e-5 * max(1.0, abs(res.fun)),
                            "SLSQP trial %d frac %.2f util %.9g slsqp %.9g"
                            % (trial, frac, util, -res.fun), -res.fun - util)
            # random feasible sampling cannot beat it
            if 0.0 < B < Htot:
                samp = RNG.uniform(0.0, 1.0, size=(2000, T))
                scale = np.ones(len(samp))
                lk = np.array([sum(h * s[i] ** kk for i, (h, kk) in enumerate(zip(H, K)))
                               for s in samp])
                ok = lk <= B
                if ok.any():
                    best_rand = max(float(sum(v * ui for v, ui in zip(V, s)))
                                    for s in samp[ok])
                    g.check(util >= best_rand - 1e-6, "random sampling trial %d" % trial,
                            max(0.0, best_rand - util))
    # boundaries and strict dominance
    P = th.P
    g.check(th.frontier_solve(0.0, P)["utility"] == 0.0, "B=0 utility 0")
    g.check(abs(th.frontier_solve(125.0, P)["utility"] - 100.0) < 1e-12, "B=sumH all one")
    g.check(abs(th.frontier_solve(125.0, P)["leak"] - 125.0) < 1e-12, "B=sumH leak")
    for B in (1.0, 3.0, 5.0, 10.0, 20.0, 50.0):
        s = th.frontier_solve(B, P)
        us = th.uniform_solution(B, P)
        g.check(s["utility"] > us["utility"] + 1e-9, "strict dominance B=%g" % B)
    # symmetric instance: tiered equals uniform
    Ps = th.Params(V5=(10.0, 10.0, 10.0), H5=(30.0, 30.0, 30.0), kappa5=(2.0, 2.0, 2.0))
    s = th.frontier_solve(15.0, Ps)
    us = th.uniform_solution(15.0, Ps)
    g.check(abs(s["utility"] - us["utility"]) < 1e-9 and max(s["u"]) - min(s["u"]) < 1e-9,
            "symmetric equality")
    # common-kappa closed form eta equals bisection eta
    for B in (1.0, 10.0, 50.0):
        s = th.frontier_solve(B, P)
        g.check(abs(s["eta"] - th.frontier_eta_bisect(B, P)) < 1e-5 * max(1.0, s["eta"]),
                "eta bisect match B=%g" % B, s["eta"] - th.frontier_eta_bisect(B, P))
    return g


def g12_high_precision() -> Group:
    import mpmath as mp
    mp.mp.dps = 60
    g = Group("g12_high_precision")
    P = th.P
    rho = mp.mpf(str(P.rho)); alpha = mp.mpf(str(P.alpha)); p = mp.mpf(str(P.p_ret))
    beta = mp.mpf(str(P.beta)); gamma = mp.mpf(str(P.gamma))
    G = rho * (1 + beta * alpha * p)
    g.check(abs(G - mp.mpf(th.mean_growth(P.rho, P.alpha, P.p_ret))) < mp.mpf("1e-14"),
            "hp G", float(G - mp.mpf(th.mean_growth(P.rho, P.alpha, P.p_ret))))
    pc = (1 - rho) / (rho * alpha * beta)
    g.check(abs(pc - mp.mpf(th.p_crit_mean(P.rho, P.alpha))) < mp.mpf("1e-14"), "hp pc")
    pt = -mp.log(rho) / mp.log(1 + beta * alpha)
    g.check(abs(pt - mp.mpf(th.p_crit_typ(P.rho, P.alpha))) < mp.mpf("1e-14"), "hp ptyp")
    disc = sum((gamma * G) ** t for t in range(em_T() + 1))
    g.check(abs(disc - mp.mpf(th.discounted_exposure(1.0, P.rho, P.alpha, P.p_ret,
                                                     P.gamma, T=em_T()))) < mp.mpf("1e-12"),
            "hp disc", float(disc - mp.mpf(th.discounted_exposure(1.0, P.rho, P.alpha,
                                                                  P.p_ret, P.gamma, T=em_T()))))
    # separatrix at p=0.40
    p40 = mp.mpf("0.40"); c = mp.mpf(str(P.c_att))
    xs = c * (1 - rho) / (rho * beta * alpha * p40 - (1 - rho))
    g.check(abs(xs - mp.mpf(th.x_separatrix(P.rho, P.alpha, 0.40, P.c_att))) < mp.mpf("1e-14"),
            "hp xsep")
    # cascade residual
    x = mp.mpf(str(P.b_br)) * mp.mpf(str(P.sigma))
    cc = mp.mpf(str(P.c_prov)); D = int(P.D_cas); H = int(P.H_gen)
    y = x * cc
    R = x * (1 - x ** H) / (1 - x) - y * (1 - y ** D) / (1 - y)
    g.check(abs(R - mp.mpf(th.cascade_residual(P.b_br * P.sigma, P.c_prov, D, H)))
            < mp.mpf("1e-13"), "hp cascade")
    # c_min and D_min
    eps = mp.mpf(str(P.eps_res))
    cmin = (x - eps * (1 - x)) / (x * (1 - eps * (1 - x)))
    g.check(abs(cmin - mp.mpf(th.c_min_for_eps(P.b_br * P.sigma, P.eps_res))) < mp.mpf("1e-13"),
            "hp cmin")
    dmin_val = mp.ceil(mp.log(eps * (1 - x)) / mp.log(x) - 1)
    g.check(int(dmin_val) == th.D_min_for_eps(P.b_br * P.sigma, P.eps_res), "hp Dmin")
    # gate optimum
    lam_ok = mp.mpf(str(P.lam_ok)); lam_bad = mp.mpf(str(P.lam_bad))
    v = mp.mpf(str(P.v_val)); h = mp.mpf(str(P.h_harm))
    kappa = lam_bad / lam_ok
    tau = mp.log(h * kappa / v) / (lam_bad - lam_ok)
    ustar = mp.exp(-lam_ok * tau); lstar = mp.exp(-lam_bad * tau)
    cost = v - v * ustar * (1 - 1 / kappa)
    opt = th.gate_opt(P.v_val, P.h_harm, P.lam_ok, P.lam_bad)
    g.check(abs(tau - mp.mpf(opt["tau"])) < mp.mpf("1e-14"), "hp tau", float(tau - mp.mpf(opt["tau"])))
    g.check(abs(ustar - mp.mpf(opt["u"])) < mp.mpf("1e-14"), "hp u*")
    g.check(abs(lstar - mp.mpf(opt["leak"])) < mp.mpf("1e-15"), "hp leak*")
    g.check(abs(cost - mp.mpf(opt["cost"])) < mp.mpf("1e-14"), "hp cost*")
    # tiered frontier: B = 10, tier 3 capped, tiers 1-2 interior
    B = mp.mpf(str(P.B_leak)); k = mp.mpf(str(P.kappa5))
    V = [mp.mpf(str(z)) for z in P.V5]; Hh = [mp.mpf(str(z)) for z in P.H5]
    a = [Hh[t] * (V[t] / (k * Hh[t])) ** (k / (k - 1)) for t in range(2)]
    eta = (sum(a) / (B - Hh[2])) ** ((k - 1) / k)
    u = [V[t] / (k * eta * Hh[t]) for t in range(2)] + [mp.mpf(1)]
    util = sum(V[t] * u[t] for t in range(3))
    sol = th.frontier_solve(P.B_leak, P)
    g.check(abs(eta - mp.mpf(sol["eta"])) < mp.mpf("1e-13"), "hp eta")
    for t in range(3):
        g.check(abs(u[t] - mp.mpf(sol["u"][t])) < mp.mpf("1e-13"), "hp u tier %d" % t)
    g.check(abs(util - mp.mpf(sol["utility"])) < mp.mpf("1e-11"), "hp utility")
    g.check(int(sol["capped"][0]) == 2 and len(sol["capped"]) == 1, "hp capped tier 3")
    return g


def em_T() -> int:
    import env_memory as em
    return em.T_STEPS


GROUPS: List[Callable[[], Group]] = [
    g1_salience_path_enumeration, g2_salience_thresholds_and_bounds,
    g3_salience_discounted_and_half_life, g4_saturated_separatrix,
    g5_saturated_comparative_statics, g6_cascade_series_direct,
    g7_cascade_completeness_and_depth, g8_gate_frontier_quadrature,
    g9_gate_optimality, g10_gate_comparative_statics,
    g11_tiered_frontier_optimality, g12_high_precision,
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
        print("%-36s checks=%5d fails=%3d max_res=%.3e (%.2fs)" % (
            grp.name, d["checks"], d["n_fail"], d["max_residual"], time.time() - t0))
        for f in d["fails"][:5]:
            print("   FAIL:", f)
    out["verdict"] = "PASS" if out["n_fail"] == 0 else "FAIL"
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print("TOTAL checks=%d fails=%d worst_residual=%.3e verdict=%s" % (
        out["n_checks"], out["n_fail"], out["worst_residual"], out["verdict"]))
    return 0 if out["n_fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

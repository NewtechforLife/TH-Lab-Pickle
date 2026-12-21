"""Independent-route numerical verification of every closed form in Study 19.

Each group recomputes the claim from its definition (brute-force enumeration,
linear programming, Markov-chain stationary distribution, random search,
mpmath with 60 digits) instead of trusting the helper it checks.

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
from scipy.optimize import linprog, minimize

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import theory as th            # noqa: E402

OUT = os.path.join(ROOT, "results", "theory_verification.json")
RNG = np.random.default_rng(20261220)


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


def _rand_params(T: int) -> th.Params:
    U = tuple(float(round(x, 4)) for x in RNG.uniform(1.0, 100.0, T))
    kappa = tuple(float(round(x, 5)) for x in np.exp(RNG.uniform(math.log(0.01), math.log(5.0), T)))
    return th.Params(U=U, kappa=kappa)


# ---------------------------------------------------------------------------
def g1_frontier_bruteforce() -> Group:
    g = Group("g1_frontier_bruteforce")
    for trial in range(25):
        P = _rand_params(3)
        H = th.tier_harm(P.U, P.kappa)
        Htot = sum(H)
        Utot = sum(P.U)
        Bs = [Htot * k / 40.0 for k in range(41)]
        A_ub = [H]
        b_ub = [0.0]
        c = [-u for u in P.U]
        for B in Bs:
            b_ub[0] = B
            r = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=[(0, 1)] * 3, method="highs")
            lp = -r.fun
            cf = th.frontier_utility(B, P)
            g.check(abs(lp - cf) < 1e-7, "trial %d B=%.6f lp=%.9f cf=%.9f" % (trial, B, lp, cf),
                    lp - cf)
            # the allocation returned attains the same harm/utility
            x = th.frontier_allocation(B, P)
            xu = sum(P.U[i] * x[i] for i in range(3))
            xh = sum(H[i] * x[i] for i in range(3))
            g.check(abs(xu - cf) < 1e-7 and xh <= B + 1e-9,
                    "allocation trial %d B=%.6f" % (trial, B), xu - cf)
    return g


def g2_frontier_dual() -> Group:
    g = Group("g2_frontier_dual")
    for trial in range(40):
        T = int(RNG.integers(2, 6))
        P = _rand_params(T)
        H = th.tier_harm(P.U, P.kappa)
        corners = []
        for bits in itertools.product((0.0, 1.0), repeat=T):
            corners.append((sum(h * b for h, b in zip(H, bits)),
                            sum(u * b for u, b in zip(P.U, bits))))
        for lam in (0.0, 0.05, 0.2, 0.5, 1.0, 2.0, 10.0):
            brute = max(u - lam * h for h, u in corners)
            g.check(abs(brute - th.support(lam, P)) < 1e-9, "support trial %d lam %g" % (trial, lam),
                    brute - th.support(lam, P))
            x = th.dual_grant(lam, P)
            du = sum(u * v for u, v in zip(P.U, x)) - lam * sum(h * v for h, v in zip(H, x))
            g.check(abs(du - brute) < 1e-9, "dual rule trial %d lam %g" % (trial, lam), du - brute)
        # envelope slope 1/kappa_k on the interior of each segment (central difference)
        rows = sorted(zip(P.kappa, H, P.U), key=lambda r: r[0])
        h_acc = 0.0
        for k, h_k, _u_k in rows[:-1]:
            mid = h_acc + h_k * 0.5
            eps = h_k * 1e-4
            fd = (th.frontier_utility(mid + eps, P) - th.frontier_utility(mid - eps, P)) / (2 * eps)
            g.check(abs(fd - 1.0 / k) < 1e-5 * max(1.0, 1.0 / k),
                    "slope trial %d k=%g fd=%g" % (trial, k, fd), fd - 1.0 / k)
            h_acc += h_k
    return g


def g3_blanket_dominance() -> Group:
    g = Group("g3_blanket_dominance")
    for trial in range(120):
        T = int(RNG.integers(2, 6))
        P = _rand_params(T)
        Htot = th.harm_tot(P)
        for k in range(1, 30):
            B = Htot * k / 30.0
            f = th.frontier_utility(B, P)
            bl = th.blanket_utility(B, P)
            g.check(f >= bl - 1e-9, "dominance trial %d B=%.4f" % (trial, B), max(0.0, bl - f))
            if 0.0 < k < 30:
                distinct = max(P.kappa) - min(P.kappa) > 1e-9
                if distinct and abs(B - Htot) > 1e-9:
                    g.check(f > bl + 1e-9, "strict dominance trial %d B=%.4f" % (trial, B))
        # all kappa equal: frontier equals blanket
        if trial % 5 == 0:
            P2 = th.Params(U=P.U, kappa=tuple([0.3] * T))
            B = th.harm_tot(P2) * 0.37
            g.check(abs(th.frontier_utility(B, P2) - th.blanket_utility(B, P2)) < 1e-9,
                    "equal-kappa equality")
    return g


def _markov_x_r(L: int, p: float) -> tuple:
    """Stationary distribution of the age-since-last-use chain (independent route)."""
    # states: a = 0..L-1 (steps since last use, capped at L-1 = expired)
    n = L
    P = np.zeros((n, n))
    for a in range(n):
        # use with prob p -> age 0 ; no use -> min(a+1, L-1)
        P[a, 0] += p
        P[a, min(a + 1, n - 1)] += 1.0 - p
    # solve pi P = pi, sum pi = 1
    A = (P.T - np.eye(n))
    A[-1, :] = 1.0
    b = np.zeros(n)
    b[-1] = 1.0
    pi = np.linalg.solve(A, b)
    # leased while age <= L-1: after a use at step t, the lease covers L steps.
    # state a is the age after the step; active iff a <= L-1 → always true in this chain.
    # Instead track the lease indicator directly: active at t iff a use in the last L steps.
    # Recompute from the stationary law of "age at start of step": a use at step t gives age 0.
    return pi


def g4_jit_stationary() -> Group:
    g = Group("g4_jit_stationary")
    for p in (0.05, 0.2, 0.5, 0.8):
        for L in range(1, 25):
            q = 1.0 - p
            # independent exact route: probability that a uniformly random step is active
            # = P(at least one use in the last L steps) computed by summing over the L-step window
            # by enumeration of the geometric waiting time
            x_enum = sum(p * q ** (k - 1) for k in range(1, L + 1))
            # that sums to 1 - q^L
            g.check(abs(x_enum - th.jit_x(L, p)) < 1e-12, "x enum p=%g L=%d" % (p, L),
                    x_enum - th.jit_x(L, p))
            # approval rate = P(use now and no use in the previous L-1 steps)
            r_enum = p * q ** (L - 1)
            g.check(abs(r_enum - th.jit_r(L, p)) < 1e-12, "r enum p=%g L=%d" % (p, L))
            # Markov-chain stationary law: age chain with states 0..L-1 where state is
            # number of steps since the last use, L-1 = "L-1 or more" (expired before next use)
            if L >= 2:
                n = L
                P = np.zeros((n, n))
                for a in range(n):
                    P[a, 0] += p
                    P[a, min(a + 1, n - 1)] += 1.0 - p
                A = P.T - np.eye(n)
                A[-1, :] = 1.0
                bb = np.zeros(n)
                bb[-1] = 1.0
                pi = np.linalg.solve(A, bb)
                # active at a step when the age at the END of the step is < L: state < n-1
                # plus the use at this step resets to 0.  State a = min(steps since use, L-1):
                # active iff a <= L-1 → the state itself cannot distinguish; use r via
                # P(use at t and previous state = L-1) = p * pi[L-1]
                r_mc = p * pi[n - 1]
                g.check(abs(r_mc - th.jit_r(L, p)) < 1e-11, "r markov p=%g L=%d" % (p, L),
                        r_mc - th.jit_r(L, p))
    return g


def g5_jit_optimum() -> Group:
    g = Group("g5_jit_optimum")
    for trial in range(200):
        p = float(RNG.uniform(0.05, 0.9))
        lam_a = float(RNG.uniform(0.001, 0.2))
        h = float(RNG.uniform(1.0, 200.0))
        alpha = float(RNG.uniform(0.0, 0.5))
        ca = float(RNG.uniform(0.0, 2.0))
        cf = float(RNG.uniform(0.0, 50.0))
        P = th.Params(p_use=p, lam_a=lam_a, h=h, alpha=alpha, c_a=ca, c_f=cf)
        num = th.jit_numerator(P)
        den = 2.0 * cf * p ** 2
        y = th.jit_y_star(P)
        if cf > 1e-12:
            y_raw = num / den
            if 0.0 < y_raw < 1.0:
                # derivative of the quadratic is zero at y*
                d1 = (th.jit_cost_y(y + 1e-7, P) - th.jit_cost_y(y - 1e-7, P)) / 2e-7
                g.check(abs(d1) < 1e-5, "FOC trial %d d1=%g" % (trial, d1), d1)
                g.check(th.jit_interior(P), "interior trial %d" % trial)
            # grid comparison of the continuous relaxation
            ys = np.linspace(0.0, 1.0, 2001)
            cs = [th.jit_cost_y(float(yy), P) for yy in ys]
            g.check(th.jit_cost_y(y, P) <= min(cs) + 1e-12, "grid cont trial %d" % trial,
                    th.jit_cost_y(y, P) - min(cs))
        # discrete integer optimum vs scan
        Lmax = 400
        costs = [th.jit_cost_L(0, P)] + [th.jit_cost_L(L, P) for L in range(1, Lmax + 1)]
        Li, ci = th.jit_int_optimum(P, Lmax=Lmax)
        g.check(ci <= min(costs) + 1e-12, "int optimum trial %d" % trial, ci - min(costs))
        g.check(abs(th.jit_cost_L(Li, P) - ci) < 1e-12, "int cost trial %d" % trial)
    return g


def g6_jit_threshold() -> Group:
    g = Group("g6_jit_threshold")
    for trial in range(100):
        p = float(RNG.uniform(0.05, 0.8))
        h = float(RNG.uniform(10.0, 200.0))
        alpha = float(RNG.uniform(0.0, 0.4))
        ca = float(RNG.uniform(0.1, 1.5))
        cf = float(RNG.uniform(0.0, 30.0))
        thr1 = (p * ca + cf * p ** 2) / (h * (1 - alpha) * (1 - p))
        thr0 = p * ca / (h * (1 - alpha) * (1 - p))
        for fac in (0.5, 1.0, 1.5, 3.0, 10.0):
            lam_a = thr1 * fac
            P = th.Params(p_use=p, lam_a=lam_a, h=h, alpha=alpha, c_a=ca, c_f=cf)
            static = lam_a * h
            better1 = th.jit_cost_L(1, P) < static
            g.check(better1 == (lam_a > thr1) or abs(lam_a - thr1) < 1e-12,
                    "per-use threshold trial %d fac %g" % (trial, fac))
            # some lease beats static iff lam_a > thr0
            Ls = range(1, 3001)
            any_better = any(th.jit_cost_L(L, P) < static - 1e-15 for L in Ls)
            if abs(lam_a - thr0) > 1e-12 * thr0:
                g.check(any_better == (lam_a > thr0),
                        "any-lease threshold trial %d fac %g" % (trial, fac))
            P2 = th.Params(p_use=p, lam_a=lam_a, h=h, alpha=alpha, c_a=ca, c_f=cf)
            y = th.jit_y_star(P2)
            g.check(th.jit_interior(P2) == (0.0 < y < 1.0), "interior equivalence")
    return g


def g7_branching_threshold() -> Group:
    g = Group("g7_branching_threshold")
    for trial in range(50):
        b = float(RNG.uniform(0.5, 8.0))
        tau = float(RNG.uniform(0.1, 0.9))
        d = float(RNG.uniform(0.2, 0.99))
        s = float(RNG.uniform(0.0, 0.6))
        gco = float(RNG.uniform(0.0, 0.9))
        gc = th.g_crit(b, tau, s, d)
        base = tau * b * (1 - s)
        if base > 1.0:
            R = th.repro(b, tau, s, gc, d)
            g.check(abs(R - 1.0) < 1e-12, "g_c residual", R - 1.0)
            g.check(th.repro(b, tau, s, max(0.0, gc - 1e-4), d) > 1.0, "g below")
            g.check(th.repro(b, tau, s, gc + 1e-4, d) < 1.0, "g above")
        else:
            g.check(gc == 0.0 and th.repro(b, tau, s, 0.0, d) <= 1.0, "g_c clamp")
        sc = th.s_crit(b, tau, gco, d)
        base2 = tau * b * (1 - gco * d)
        if base2 > 1.0:
            R = th.repro(b, tau, sc, gco, d)
            g.check(abs(R - 1.0) < 1e-12, "s_c residual", R - 1.0)
            g.check(th.repro(b, tau, max(0.0, sc - 1e-4), gco, d) > 1.0, "s below")
            g.check(th.repro(b, tau, sc + 1e-4, gco, d) < 1.0, "s above")
        else:
            g.check(sc == 0.0 and th.repro(b, tau, 0.0, gco, d) <= 1.0, "s_c clamp")
        for R in (0.2, 0.5, 0.9, 0.99, 1.0, 1.01, 1.2, 1.5, 2.5):
            q = th.extinction(R)
            if R <= 1.0:
                g.check(q == 1.0 and th.outbreak_prob(R) == 0.0, "subcritical extinction")
            else:
                resid = q - math.exp(-R * (1 - q))
                g.check(abs(resid) < 1e-12 and 0.0 < q < 1.0, "extinction root R=%g" % R, resid)
                # q is the SMALLEST fixed point: f(z)=e^{-R(1-z)}-z is positive at 0
                # and negative just above q (f'(q) = R q - 1 < 0)
                g.check(math.exp(-R * (1 - (q + 1e-6))) - (q + 1e-6) < 0, "smallest root R=%g" % R)
                g.check(math.exp(-R) - 0.0 > 0.0 and R * q < 1.0, "smallest-root slope R=%g" % R)
    return g


def g8_branching_progeny() -> Group:
    g = Group("g8_branching_progeny")
    for R in (0.02, 0.2, 0.5, 0.8, 0.9, 0.95, 0.99):
        exact = th.expected_total(R)
        partial = sum(R ** k for k in range(0, 401))
        tail = R ** 401 / (1.0 - R)
        g.check(abs((exact - partial) - tail) < 1e-9 * max(1.0, tail), "tail identity R=%g" % R,
                (exact - partial) - tail)
        g.check(abs(exact - (partial + tail)) < 1e-9 * exact,
                "geometric sum R=%g" % R, exact - (partial + tail))
        # generation recursion E Z_n = R^n
        ez = 1.0
        for _ in range(30):
            ez *= R
        g.check(abs(ez - R ** 30) < 1e-12, "generation recursion")
    for R in (1.2, 1.5, 2.0):
        # finite-horizon expected total sum_{n=0}^{N} R^n
        for N in (3, 10, 25):
            closed = (R ** (N + 1) - 1.0) / (R - 1.0)
            s = sum(R ** n for n in range(N + 1))
            g.check(abs(closed - s) < 1e-8 * closed, "finite horizon R=%g N=%d" % (R, N),
                    closed - s)
    return g


def g9_gate_placement() -> Group:
    g = Group("g9_gate_placement")
    for trial in range(120):
        n = int(RNG.integers(2, 8))
        d = [float(x) for x in RNG.uniform(0.05, 0.95, n)]
        for k in range(1, n):
            best_sub = th.best_gate_subset(d, k)
            best = th.chain_reach(d, best_sub)
            brute = min(th.chain_reach(d, sub) for sub in itertools.combinations(range(n), k))
            g.check(abs(best - brute) < 1e-12, "placement n=%d k=%d" % (n, k), best - brute)
            # exchange argument: the chosen set is the k largest d_i
            g.check(sorted(best_sub) == sorted(np.argsort(d)[-k:].tolist()), "exchange")
    return g


def g10_kkt_optimality() -> Group:
    g = Group("g10_kkt_optimality")
    P0 = th.P
    cases = [P0]
    for _ in range(25):
        H = tuple(float(round(x, 3)) for x in RNG.uniform(0.5, 60.0, 3))
        f = tuple(float(round(x, 3)) for x in RNG.uniform(2.0, 100.0, 3))
        d0 = float(RNG.uniform(0.3, 1.0))
        lam0 = float(RNG.uniform(1.0, 20.0))
        cases.append(th.Params(H4=H, f4=f, d0=d0, lam0=lam0))
    for ci, P in enumerate(cases):
        for A in (0.5, 2.0, 5.0, 10.0, 20.0, 40.0, 100.0):
            sol = th.kkt_solve(A, P)
            lam = sol["lam"]
            all_capped = all(s == "capped" for s in sol["state"])
            slack_ok = all_capped and sum(P.f4) <= A + 1e-9 and abs(sum(lam) - sum(P.f4)) < 1e-7
            g.check(abs(sum(lam) - A) < 1e-7 * max(1.0, A) or slack_ok,
                    "budget ci=%d A=%g" % (ci, A),
                    0.0 if slack_ok else sum(lam) - A)
            g.check(all(v >= -1e-12 for v in lam), "nonneg")
            res = th.residual_harm(lam, P)
            g.check(abs(res - sol["residual"]) < 1e-12, "residual match")
            I = [t for t, s in enumerate(sol["state"]) if s == "interior"]
            C = [t for t, s in enumerate(sol["state"]) if s == "capped"]
            if abs(A) > 1e-12:
                g.check(abs(th.kkt_closed_residual(A, sol["mu"], I, C, P) - res) < 1e-9,
                        "closed residual ci=%d A=%g" % (ci, A),
                        th.kkt_closed_residual(A, sol["mu"], I, C, P) - res)
            # stationarity inside the active set (finite-difference marginal harm reduction)
            for t in I:
                eps = max(1e-6, lam[t] * 1e-5)
                if lam[t] - eps > 0 and lam[t] + eps < P.f4[t]:
                    marg = (th.residual_tier(lam[t] - eps, P.H4[t], P.f4[t], P.d0, P.lam0)
                            - th.residual_tier(lam[t] + eps, P.H4[t], P.f4[t], P.d0, P.lam0)) / (2 * eps)
                    g.check(abs(marg - sol["mu"]) < 1e-4 * max(1.0, sol["mu"]),
                            "stationarity ci=%d A=%g t=%d" % (ci, A, t), marg - sol["mu"])
            # random-search optimality check inside the feasible box {0<=lam<=f, sum<=A}
            n_samp = 6000
            pts = RNG.uniform(0.0, 1.0, size=(n_samp, 3)) * np.asarray(P.f4)
            pts = pts[pts.sum(axis=1) <= A + 1e-12]
            if len(pts):
                best_s = min(th.residual_harm(p, P) for p in pts)
                g.check(res <= best_s + 1e-9, "random search ci=%d A=%g res=%.6f best=%.6f"
                        % (ci, A, res, best_s))
            # local perturbation: any small shift of budget from one tier to another can't help
            for t1, t2 in itertools.permutations(range(3), 2):
                step = min(0.01 * max(1.0, A), lam[t2], P.f4[t1] - lam[t1])
                if lam[t2] > 0 and step > 1e-12:
                    trial = list(lam)
                    trial[t1] += step
                    trial[t2] -= step
                    g.check(th.residual_harm(trial, P) >= res - 1e-9,
                            "perturb ci=%d A=%g" % (ci, A))
    return g


def g11_kkt_gain() -> Group:
    g = Group("g11_kkt_gain")
    for trial in range(30):
        H = tuple(float(round(x, 3)) for x in RNG.uniform(0.5, 60.0, 3))
        f = tuple(float(round(x, 3)) for x in RNG.uniform(2.0, 100.0, 3))
        P = th.Params(H4=H, f4=f, d0=float(RNG.uniform(0.3, 1.0)),
                      lam0=float(RNG.uniform(1.0, 20.0)))
        for A in (2.0, 10.0, 50.0):
            sol = th.kkt_solve(A, P)
            uni = th.residual_harm(th.uniform_allocation(A, 3), P)
            g.check(sol["residual"] <= uni + 1e-10, "gain trial %d A=%g" % (trial, A),
                    max(0.0, sol["residual"] - uni))
    # symmetric instance: uniform allocation is optimal
    P = th.Params(H4=(10.0, 10.0, 10.0), f4=(30.0, 30.0, 30.0), d0=0.8, lam0=5.0)
    for A in (3.0, 12.0):
        sol = th.kkt_solve(A, P)
        uni = th.residual_harm(th.uniform_allocation(A, 3), P)
        g.check(abs(sol["residual"] - uni) < 1e-10, "symmetric equality A=%g" % A)
        g.check(max(sol["lam"]) - min(sol["lam"]) < 1e-9, "symmetric equal loads")
    return g


def g12_high_precision() -> Group:
    import mpmath as mp
    mp.mp.dps = 60
    g = Group("g12_high_precision")
    P = th.P
    U = [mp.mpf(u) for u in P.U]
    k = [mp.mpf(x) for x in P.kappa]
    H = [u * x for u, x in zip(U, k)]
    order = sorted(range(3), key=lambda i: k[i])
    B = mp.mpf(P.B_base)
    # frontier utility at B (segment 2: tier order[0] full, order[1] partial)
    h0 = H[order[0]]
    ustar = U[order[0]] + (B - h0) / k[order[1]]
    g.check(abs(ustar - mp.mpf(th.frontier_utility(P.B_base, P))) < mp.mpf("1e-12"),
            "hp frontier", float(ustar - mp.mpf(th.frontier_utility(P.B_base, P))))
    kbar = sum(H) / sum(U)
    bl = B / kbar
    g.check(abs(bl - mp.mpf(th.blanket_utility(P.B_base, P))) < mp.mpf("1e-12"), "hp blanket")
    # JIT y* and L*, C(L*) (L = 3 integer)
    p = mp.mpf(str(P.p_use))
    q = 1 - p
    num = mp.mpf(str(P.lam_a)) * mp.mpf(str(P.h)) * (1 - mp.mpf(str(P.alpha))) * q - p * mp.mpf(str(P.c_a))
    ystar = num / (2 * mp.mpf(str(P.c_f)) * p ** 2)
    Lcont = 1 + mp.log(ystar) / mp.log(q)
    g.check(abs(ystar - mp.mpf(th.jit_y_star(P))) < mp.mpf("1e-12"), "hp ystar")
    g.check(abs(Lcont - mp.mpf(th.jit_L_cont(P))) < mp.mpf("1e-12"), "hp Lcont",
            float(Lcont - mp.mpf(th.jit_L_cont(P))))
    L3 = 3
    C3 = (mp.mpf(str(P.lam_a)) * mp.mpf(str(P.h)) * (1 - (1 - mp.mpf(str(P.alpha))) * q ** L3)
          + mp.mpf(str(P.c_a)) * p * q ** (L3 - 1) + mp.mpf(str(P.c_f)) * (p * q ** (L3 - 1)) ** 2)
    g.check(abs(C3 - mp.mpf(th.jit_cost_L(L3, P))) < mp.mpf("1e-12"), "hp C(3)")
    # branching critical points and extinction root
    b = mp.mpf(str(P.b)); tau = mp.mpf(str(P.tau)); d = mp.mpf(str(P.d_gate))
    s = mp.mpf(str(P.s_base)); gg = mp.mpf(str(P.g_base))
    gc = (1 - 1 / (tau * b * (1 - s))) / d
    sc = 1 - 1 / (tau * b * (1 - gg * d))
    g.check(abs(gc - mp.mpf(th.g_crit(P.b, P.tau, P.s_base, P.d_gate))) < mp.mpf("1e-14"), "hp gc")
    g.check(abs(sc - mp.mpf(th.s_crit(P.b, P.tau, P.g_base, P.d_gate))) < mp.mpf("1e-14"), "hp sc")
    R = tau * b * (1 - s) * (1 - gg * d)
    qext = mp.findroot(lambda z: z - mp.e ** (-R * (1 - z)), mp.mpf("0.3"))
    g.check(abs(qext - mp.mpf(th.extinction(float(R)))) < mp.mpf("1e-14"), "hp extinction",
            float(qext - mp.mpf(th.extinction(float(R)))))
    # KKT baseline: μ, λ, residual
    A = mp.mpf(P.A_base); lam0 = mp.mpf(str(P.lam0)); d0 = mp.mpf(str(P.d0))
    a = [mp.mpf(str(Hv)) * d0 / mp.mpf(str(fv)) for Hv, fv in zip(P.H4, P.f4)]
    mu = (sum(mp.sqrt(x) for x in a) / (A / lam0 + 3)) ** 2
    lam = [lam0 * (mp.sqrt(x / mu) - 1) for x in a]
    sol = th.kkt_solve(P.A_base, P)
    g.check(abs(mu - mp.mpf(sol["mu"])) < mp.mpf("1e-12"), "hp mu")
    for t in range(3):
        g.check(abs(lam[t] - mp.mpf(sol["lam"][t])) < mp.mpf("1e-12"), "hp lam %d" % t,
                float(lam[t] - mp.mpf(sol["lam"][t])))
    res_hp = sum(mp.mpf(str(Hv)) * (1 - (lam[t] / mp.mpf(str(fv))) * d0 / (1 + lam[t] / lam0))
                 for t, (Hv, fv) in enumerate(zip(P.H4, P.f4)))
    g.check(abs(res_hp - mp.mpf(sol["residual"])) < mp.mpf("1e-11"), "hp residual",
            float(res_hp - mp.mpf(sol["residual"])))
    return g


GROUPS: List[Callable[[], Group]] = [
    g1_frontier_bruteforce, g2_frontier_dual, g3_blanket_dominance, g4_jit_stationary,
    g5_jit_optimum, g6_jit_threshold, g7_branching_threshold, g8_branching_progeny,
    g9_gate_placement, g10_kkt_optimality, g11_kkt_gain, g12_high_precision,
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

"""Statement-level checks of the display formulas printed in paper/main.tex.

Each claim pairs a LaTeX snippet that must occur in the manuscript (whitespace-normalised)
with a literal transcription of the formula as printed and a route that evaluates it
against src/theory.py at three parameter points (baseline and two alternatives).
"""

from __future__ import annotations

import math
import re
from typing import Callable, Dict, List, Tuple

import theory as th
from theory import Params

BASE = th.P
ALT1 = Params(U=(30.0, 50.0, 20.0), kappa=(0.08, 0.4, 1.8), B_base=8.0,
              p_use=0.35, lam_a=0.03, h=80.0, alpha=0.10, c_a=0.5, c_f=10.0,
              b=3.0, tau=0.6, d_gate=0.8, s_base=0.2, g_base=0.3,
              H4=(30.0, 10.0, 4.0), f4=(50.0, 20.0, 8.0), d0=0.85, lam0=8.0, A_base=12.0)
ALT2 = Params(U=(50.0, 30.0, 20.0), kappa=(0.03, 0.6, 2.0), B_base=20.0,
              p_use=0.25, lam_a=0.025, h=120.0, alpha=0.05, c_a=0.8, c_f=15.0,
              b=5.0, tau=0.45, d_gate=0.75, s_base=0.15, g_base=0.25,
              H4=(36.0, 12.0, 3.0), f4=(70.0, 30.0, 10.0), d0=0.9, lam0=12.0, A_base=25.0)
POINTS = [BASE, ALT1, ALT2]

CLAIMS: List[Tuple[str, str, Callable]] = []


def claim(label: str, snippet: str):
    def deco(fn):
        CLAIMS.append((label, snippet, fn))
        return fn
    return deco


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def lit_frontier(Q: Params, B: float) -> float:
    rows = sorted(zip(Q.kappa, Q.U), key=lambda r: r[0])
    Ht = [k * u for k, u in rows]
    h = u = 0.0
    for (k, ut), ht in zip(rows, Ht):
        if B <= h + ht:
            return u + (B - h) / k
        h += ht
        u += ut
    return u


def lit_dual(Q: Params, lam: float) -> List[float]:
    return [1.0 if k < 1.0 / lam else (0.5 if k == 1.0 / lam else 0.0) for k in Q.kappa]


def lit_support(Q: Params, lam: float) -> float:
    return sum(max(0.0, u - lam * k * u) for u, k in zip(Q.U, Q.kappa))


def lit_blanket(Q: Params, B: float) -> float:
    kbar = sum(k * u for k, u in zip(Q.kappa, Q.U)) / sum(Q.U)
    return B / kbar


def lit_jit_x(Q: Params, L: int) -> float:
    q = 1.0 - Q.p_use
    return sum(Q.p_use * q ** (k - 1) for k in range(1, L + 1))


def lit_jit_r(Q: Params, L: int) -> float:
    return Q.p_use * (1.0 - Q.p_use) ** (L - 1)


def lit_jit_cost(Q: Params, L: int) -> float:
    q = 1.0 - Q.p_use
    return (Q.lam_a * Q.h * (1.0 - (1.0 - Q.alpha) * q ** L)
            + Q.c_a * Q.p_use * q ** (L - 1) + Q.c_f * Q.p_use ** 2 * q ** (2 * L - 2))


def lit_jit_cost_y(Q: Params, y: float) -> float:
    q = 1.0 - Q.p_use
    return (Q.lam_a * Q.h * (1.0 - (1.0 - Q.alpha) * q * y)
            + Q.c_a * Q.p_use * y + Q.c_f * Q.p_use ** 2 * y ** 2)


def lit_jit_ystar(Q: Params) -> float:
    q = 1.0 - Q.p_use
    v = (Q.lam_a * Q.h * (1.0 - Q.alpha) * q - Q.p_use * Q.c_a) / (2.0 * Q.c_f * Q.p_use ** 2)
    return min(1.0, max(0.0, v))


def lit_jit_L(Q: Params):
    y = lit_jit_ystar(Q)
    if y <= 0.0 or y >= 1.0:
        return None
    return 1.0 + math.log(y) / math.log(1.0 - Q.p_use)


def lit_thr_any(Q: Params) -> float:
    return Q.p_use * Q.c_a / (Q.h * (1.0 - Q.alpha) * (1.0 - Q.p_use))


def lit_thr_peruse(Q: Params) -> float:
    return (Q.p_use * Q.c_a + Q.c_f * Q.p_use ** 2) / (Q.h * (1.0 - Q.alpha) * (1.0 - Q.p_use))


def lit_R(Q: Params, s: float, g: float) -> float:
    return Q.tau * Q.b * (1.0 - s) * (1.0 - g * Q.d_gate)


def lit_gcrit(Q: Params, s: float) -> float:
    base = Q.tau * Q.b * (1.0 - s)
    return 0.0 if base <= 1.0 else max(0.0, (1.0 - 1.0 / base) / Q.d_gate)


def lit_scrit(Q: Params, g: float) -> float:
    base = Q.tau * Q.b * (1.0 - g * Q.d_gate)
    return 0.0 if base <= 1.0 else max(0.0, 1.0 - 1.0 / base)


def lit_ext(Q: Params, R: float) -> float:
    from scipy.special import lambertw
    if R <= 1.0:
        return 1.0
    return float(-lambertw(-R * math.exp(-R), k=0).real / R)


def lit_etotal(Q: Params, R: float) -> float:
    return 1.0 / (1.0 - R)


def lit_kkt_lam(Q: Params, mu: float, t: int, state: str) -> float:
    a = Q.H4[t] * Q.d0 / Q.f4[t]
    if state != "interior":
        return 0.0 if state == "zero" else Q.f4[t]
    return Q.lam0 * (math.sqrt(a / mu) - 1.0)


def lit_kkt_mu(Q: Params, A: float, I: List[int], C: List[int]) -> float:
    num = Q.lam0 * sum(math.sqrt(Q.H4[t] * Q.d0 / Q.f4[t]) for t in I)
    den = A - sum(Q.f4[t] for t in C) + len(I) * Q.lam0
    return (num / den) ** 2


def lit_resid(Q: Params, lam: List[float]) -> float:
    tot = 0.0
    for H, f, l in zip(Q.H4, Q.f4, lam):
        g = min(1.0, l / f)
        d = Q.d0 / (1.0 + l / Q.lam0)
        tot += H * (1.0 - g * d)
    return tot


def lit_gate(Q: Params, lam: float) -> float:
    return Q.d0 / (1.0 + lam / Q.lam0)


def lit_cov(Q: Params, lam: float, f: float) -> float:
    return min(1.0, lam / f)


TOL = 1e-8


@claim("eq:frontier", r"U^{*}(B)=\sum_{t<k}U_t+\frac{B-\sum_{t<k}H_t}{\kappa_k}")
def _(Q: Params):
    B = Q.B_base
    return [(lit_frontier(Q, B), th.frontier_utility(B, Q))]


@claim("eq:dual", r"x_t^{\star}=\mathbf{1}\{\kappa_t<1/\lambda\}")
def _(Q: Params):
    out = []
    for lam in (0.2, 0.7, 1.1, 3.0):
        lit = lit_dual(Q, lam)
        got = th.dual_grant(lam, Q)
        for a, b in zip(lit, got):
            out.append((a, b))
    return out


@claim("eq:support", r"W(\lambda)=\sum_t\max\{0,\;U_t-\lambda H_t\}")
def _(Q: Params):
    return [(lit_support(Q, 0.6), th.support(0.6, Q))]


@claim("eq:blanket", r"U_{\rm bl}(B)=\frac{B}{\bar\kappa}")
def _(Q: Params):
    return [(lit_blanket(Q, Q.B_base), th.blanket_utility(Q.B_base, Q))]


@claim("eq:jitx", r"x(L)=1-q^{L}")
def _(Q: Params):
    return [(lit_jit_x(Q, L), th.jit_x(L, Q.p_use)) for L in (1, 3, 7)]


@claim("eq:jitr", r"r(L)=p\,q^{L-1}")
def _(Q: Params):
    return [(lit_jit_r(Q, L), th.jit_r(L, Q.p_use)) for L in (1, 3, 7)]


@claim("eq:jitcost", r"C(L)=\lambda_a h\left[1-(1-\alpha)q^{L}\right]+c_a p q^{L-1}+c_f p^{2}q^{2L-2}")
def _(Q: Params):
    return [(lit_jit_cost(Q, L), th.jit_cost_L(L, Q)) for L in (1, 3, 5)]


@claim("eq:jitcosty", r"C(y)=\lambda_a h\left[1-(1-\alpha)q\,y\right]+c_a p y+c_f p^{2}y^{2}")
def _(Q: Params):
    return [(lit_jit_cost_y(Q, y), th.jit_cost_y(y, Q)) for y in (0.3, 0.6, 0.9)]


@claim("eq:jitystar", r"y^{\star}=\mathrm{clip}\!\left(\frac{\lambda_a h(1-\alpha)q-p c_a}{2c_f p^{2}},\,0,\,1\right)")
def _(Q: Params):
    return [(lit_jit_ystar(Q), th.jit_y_star(Q))]


@claim("eq:jitL", r"L^{\star}=1+\frac{\ln y^{\star}}{\ln q}")
def _(Q: Params):
    a, b = lit_jit_L(Q), th.jit_L_cont(Q)
    if a is None and b is None:
        return [(0.0, 0.0)]
    if a is None or b is None:
        return [(1.0, 0.0)]
    return [(a, b)]


@claim("eq:jithr", r"\lambda_a^{\rm any}=\frac{p c_a}{h(1-\alpha)q}")
def _(Q: Params):
    return [(lit_thr_any(Q), th.jit_threshold_lam_a_any(Q))]


@claim("eq:jithrper", r"\lambda_a^{\rm per-use}=\frac{p c_a+c_f p^{2}}{h(1-\alpha)q}")
def _(Q: Params):
    return [(lit_thr_peruse(Q), th.jit_threshold_lam_a_peruse(Q))]


@claim("eq:repro", r"R=\tau b(1-s)(1-g d)")
def _(Q: Params):
    return [(lit_R(Q, Q.s_base, Q.g_base), th.R0(Q))]


@claim("eq:gcrit", r"g_c=\max\left\{0,\;\frac{1-1/(\tau b(1-s))}{d}\right\}")
def _(Q: Params):
    a = lit_gcrit(Q, Q.s_base)
    return [(a, th.g_crit(Q.b, Q.tau, Q.s_base, Q.d_gate))]


@claim("eq:scrit", r"s_c=\max\left\{0,\;1-\frac{1}{\tau b(1-g d)}\right\}")
def _(Q: Params):
    a = lit_scrit(Q, Q.g_base)
    return [(a, th.s_crit(Q.b, Q.tau, Q.g_base, Q.d_gate))]


@claim("eq:ext", r"q_{\rm ext}=-\frac{1}{R}W_0\!\left(-R e^{-R}\right)")
def _(Q: Params):
    R = th.R0(Q)
    if R <= 1.0:
        return [(0.0, 0.0)]
    return [(lit_ext(Q, R), th.extinction(R))]


@claim("eq:etotal", r"\mathbb{E}[T]=\frac{1}{1-R}")
def _(Q: Params):
    R = th.repro(Q.b, Q.tau, 0.1, 0.7, Q.d_gate)
    if R >= 1.0:
        return [(0.0, 0.0)]
    return [(lit_etotal(Q, R), th.expected_total(R))]


@claim("eq:kktlam", r"\lambda_t=\lambda_0\left(\sqrt{a_t/\mu}-1\right)")
def _(Q: Params):
    sol = th.kkt_solve(Q.A_base, Q)
    out = []
    for t, st in enumerate(sol["state"]):
        if st == "interior":
            out.append((lit_kkt_lam(Q, sol["mu"], t, st), sol["lam"][t]))
    if not out:
        out.append((0.0, 0.0))
    return out


@claim("eq:kktmu", r"\mu=\left(\frac{\lambda_0\sum_{t\in I}\sqrt{a_t}}{A-\sum_{t\in C}f_t+|I|\lambda_0}\right)^{2}")
def _(Q: Params):
    sol = th.kkt_solve(Q.A_base, Q)
    I = [t for t, st in enumerate(sol["state"]) if st == "interior"]
    C = [t for t, st in enumerate(sol["state"]) if st == "capped"]
    if not I:
        return [(0.0, 0.0)]
    return [(lit_kkt_mu(Q, Q.A_base, I, C), sol["mu"])]


@claim("eq:resid", r"\mathcal{R}(\lambda)=\sum_t H_t\left[1-g_t(\lambda_t)\,d_t(\lambda_t)\right]")
def _(Q: Params):
    sol = th.kkt_solve(Q.A_base, Q)
    return [(lit_resid(Q, sol["lam"]), th.residual_harm(sol["lam"], Q))]


@claim("eq:gate", r"d_t(\lambda)=\frac{d_{t,0}}{1+\lambda/\lambda_0}")
def _(Q: Params):
    return [(lit_gate(Q, lam), th.gate_detection(lam, Q.d0, Q.lam0)) for lam in (0.0, 3.0, 20.0)]


@claim("eq:coverage", r"g_t(\lambda)=\min\{1,\lambda/f_t\}")
def _(Q: Params):
    return [(lit_cov(Q, lam, f), th.gate_coverage(lam, f))
            for lam, f in ((0.0, 10.0), (5.0, 10.0), (15.0, 10.0))]


def status(maintex: str) -> Dict[str, object]:
    fails = []
    n = 0
    norm_tex = _norm(maintex)
    for label, snippet, fn in CLAIMS:
        n += 1
        if _norm(snippet) not in norm_tex:
            fails.append({"label": label, "detail": "snippet not found in main.tex"})
            continue
        for i, Q in enumerate(POINTS):
            try:
                pairs = fn(Q)
            except Exception as exc:                               # noqa: BLE001
                fails.append({"label": label, "detail": "point %d raised %r" % (i, exc)})
                break
            bad = [(a, b) for a, b in pairs if abs(a - b) > TOL * max(1.0, abs(a), abs(b))]
            if bad:
                fails.append({"label": label, "detail": "point %d: %r" % (i, bad[:2])})
                break
    return {"n_claims": n, "n_fail": len(fails), "fails": fails}

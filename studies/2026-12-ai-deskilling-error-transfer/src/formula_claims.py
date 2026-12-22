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
ALT1 = Params(lam=0.5, d=0.04, gam=0.20, a=0.30, v0=0.08, v1=0.90, q0=0.025, e=0.04,
              s_floor=0.70, target=0.012, c_blind=1.2, c_rev=0.4,
              H4=(120.0, 50.0, 20.0, 8.0), kappa=1.2, B=3.5, s_init=0.15, T_trans=25,
              r_prot=0.3, k_prot=3)
ALT2 = Params(lam=0.35, d=0.05, gam=0.12, a=0.45, v0=0.12, v1=0.78, q0=0.018, e=0.026,
              s_floor=0.55, target=0.009, c_blind=0.8, c_rev=0.6,
              H4=(90.0, 50.0, 40.0, 15.0), kappa=0.8, B=5.0, s_init=0.08, T_trans=35,
              r_prot=0.15, k_prot=2)
POINTS = [BASE, ALT1, ALT2]

CLAIMS: List[Tuple[str, str, Callable]] = []


def claim(label: str, snippet: str):
    def deco(fn):
        CLAIMS.append((label, snippet, fn))
        return fn
    return deco


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------------------
# literal transcriptions of the printed formulas
# ---------------------------------------------------------------------------
def lit_map(Q: Params, s: float) -> float:
    return s + Q.lam * (1.0 - Q.a) * (1.0 - s) - Q.d - Q.gam * Q.a


def lit_sstar(Q: Params, a: float) -> float:
    return 1.0 - (Q.d + Q.gam * a) / (Q.lam * (1.0 - a))


def lit_acrit(Q: Params) -> float:
    return (Q.lam - Q.d) / (Q.lam + Q.gam)


def lit_dsda(Q: Params) -> float:
    return -(Q.d + Q.gam) / (Q.lam * (1.0 - Q.a) ** 2)


def lit_szero(Q: Params) -> float:
    return 1.0 - Q.d / Q.lam


def lit_et(Q: Params, a: float) -> float:
    return Q.e * ((1.0 - Q.v1) + (Q.v1 - Q.v0) * (Q.d + Q.gam * a) / (Q.lam * (1.0 - a)))


def lit_arev(Q: Params) -> float:
    K = (Q.q0 / Q.e - (1.0 - Q.v1)) / (Q.v1 - Q.v0)
    return (K * Q.lam - Q.d) / (Q.gam + K * Q.lam)


def lit_elow(Q: Params) -> float:
    return Q.q0 / (1.0 - Q.v0)


def lit_ehigh(Q: Params) -> float:
    s0 = lit_szero(Q)
    v0s = Q.v0 + (Q.v1 - Q.v0) * s0
    return Q.q0 / (1.0 - v0s)


def lit_qmax(Q: Params, sf: float) -> float:
    return (Q.lam * (1.0 - sf) - Q.d) / (Q.gam + Q.lam * (1.0 - sf))


def lit_rmin(Q: Params, sf: float) -> float:
    return max(0.0, 1.0 - lit_qmax(Q, sf) / Q.a)


def lit_vreq(Q: Params, k: float) -> float:
    return 1.0 - (Q.target / Q.e) ** (1.0 / k)


def lit_sreq(Q: Params, k: float) -> float:
    return (lit_vreq(Q, k) - Q.v0) / (Q.v1 - Q.v0)


def lit_ckswitch(Q: Params) -> float:
    r1 = max(0.0, 1.0 - lit_qmax(Q, lit_sreq(Q, 1.0)) / Q.a)
    r2 = max(0.0, 1.0 - lit_qmax(Q, lit_sreq(Q, 2.0)) / Q.a)
    return Q.c_blind * (r1 - r2)


def lit_waterfill(Q: Params):
    hs = list(Q.H4)
    n = len(hs)
    order = sorted(range(n), key=lambda i: -hs[i])
    for m in range(1, n + 1):
        idx = order[:m]
        S = sum(math.log(hs[i]) for i in idx)
        h_cut = math.exp((S - Q.kappa * Q.B) / m)
        if h_cut <= hs[idx[-1]] + 1e-12 and (m == n or h_cut >= hs[order[m]] - 1e-12):
            x = [math.log(hs[i] / h_cut) / Q.kappa if i in set(idx) else 0.0 for i in range(n)]
            return h_cut, x
    raise RuntimeError("no active set")


def lit_resopt(Q: Params) -> float:
    h_cut, _ = lit_waterfill(Q)
    return sum(min(h, h_cut) for h in Q.H4)


def lit_runif(Q: Params) -> float:
    n = len(Q.H4)
    return sum(h * math.exp(-Q.kappa * Q.B / n) for h in Q.H4)


def lit_drdh(Q: Params) -> float:
    h_cut, x = lit_waterfill(Q)
    i = x.index(max(x))
    return h_cut / Q.H4[i]


def lit_sstar_a1(Q: Params, a1: float) -> float:
    return 1.0 - (Q.d + Q.gam * a1) / (Q.lam * (1.0 - a1))


def lit_transient(Q: Params, a1: float, t: float) -> float:
    rho1 = 1.0 - Q.lam * (1.0 - a1)
    return lit_sstar_a1(Q, a1) + rho1 ** t * (Q.s_init - lit_sstar_a1(Q, a1))


def lit_thalf(Q: Params, a1: float) -> float:
    rho1 = 1.0 - Q.lam * (1.0 - a1)
    return math.log(0.5) / math.log(rho1)


def lit_treach(Q: Params, a1: float, floor: float) -> float:
    rho1 = 1.0 - Q.lam * (1.0 - a1)
    ss = lit_sstar_a1(Q, a1)
    return math.log((floor - ss) / (Q.s_init - ss)) / math.log(rho1)


def lit_amax(Q: Params, r: float, k: float) -> float:
    q = lit_qmax(Q, lit_sreq(Q, k))
    return min(1.0, q / (1.0 - r))


def _valid_floor(Q: Params, a1: float) -> float:
    ss = lit_sstar_a1(Q, a1)
    if Q.s_init < Q.s_floor < ss:
        return Q.s_floor
    return 0.5 * (Q.s_init + ss)


TOL = 1e-8


@claim("eq:skillmap", r"s_{t+1}=s_t+\lambda(1-a)(1-s_t)-d-\gamma a")
def _(Q: Params):
    return [(lit_map(Q, s), th.skill_step(s, Q.a, Q.lam, Q.d, Q.gam)) for s in (0.0, 0.2, 0.5)]


@claim("eq:skillstar", r"s^{\star}(a)=1-\frac{d+\gamma a}{\lambda(1-a)}")
def _(Q: Params):
    return [(lit_sstar(Q, a), th.skill_star(a, Q.lam, Q.d, Q.gam))
            for a in (Q.a, 0.2, 0.7 * th.a_crit(Q.lam, Q.d, Q.gam))]


@claim("eq:acrit", r"a_c=\frac{\lambda-d}{\lambda+\gamma}")
def _(Q: Params):
    return [(lit_acrit(Q), th.a_crit(Q.lam, Q.d, Q.gam))]


@claim("eq:s0", r"s_0=1-\frac{d}{\lambda}")
def _(Q: Params):
    return [(lit_szero(Q), th.s_unassisted(Q.lam, Q.d))]


@claim("eq:skillderiv", r"\frac{\partial s^{\star}}{\partial a}=-\frac{d+\gamma}{\lambda(1-a)^2}")
def _(Q: Params):
    return [(lit_dsda(Q), (th.skill_star(Q.a + 1e-6, Q.lam, Q.d, Q.gam)
                           - th.skill_star(Q.a - 1e-6, Q.lam, Q.d, Q.gam)) / 2e-6)]


@claim("eq:etraised", r"E_T(a)=e\left[(1-v_1)+(v_1-v_0)\frac{d+\gamma a}{\lambda(1-a)}\right]")
def _(Q: Params):
    a = 0.8 * th.a_crit(Q.lam, Q.d, Q.gam)
    return [(lit_et(Q, a), th.team_error(a, Q.e, Q.v0, Q.v1, Q.lam, Q.d, Q.gam)),
            (lit_et(Q, Q.a), th.team_error(Q.a, Q.e, Q.v0, Q.v1, Q.lam, Q.d, Q.gam))]


@claim("eq:arev", r"a_{\rm rev}=\frac{K\lambda-d}{\gamma+K\lambda},\qquad K=\frac{q_0/e-(1-v_1)}{v_1-v_0}")
def _(Q: Params):
    return [(lit_arev(Q), th.reversal_threshold(Q.e, Q.q0, Q.v0, Q.v1, Q.lam, Q.d, Q.gam))]


@claim("eq:ereversal", r"e_{\rm low}=\frac{q_0}{1-v_0},\qquad e_{\rm high}=\frac{q_0}{1-v(s_0)}")
def _(Q: Params):
    return [(lit_elow(Q), th.e_low(Q.q0, Q.v0)),
            (lit_ehigh(Q), th.e_high(Q.q0, Q.v0, Q.v1, Q.lam, Q.d))]


@claim("eq:qmax", r"q_{\max}(s_{\min})=\frac{\lambda(1-s_{\min})-d}{\gamma+\lambda(1-s_{\min})}")
def _(Q: Params):
    return [(lit_qmax(Q, sf), th.q_max(sf, Q.lam, Q.d, Q.gam)) for sf in (Q.s_floor, 0.3, 0.8)]


@claim("eq:rmin", r"r_{\min}=\max\left\{0,\,1-\frac{q_{\max}(s_{\min})}{a}\right\}")
def _(Q: Params):
    return [(lit_rmin(Q, sf), th.blind_fraction(sf, Q.a, Q.lam, Q.d, Q.gam))
            for sf in (Q.s_floor, 0.4, 0.75)]


@claim("eq:vreq", r"v_{\rm req}(k)=1-\left(\frac{\tau}{e}\right)^{1/k},\qquad s_{\rm req}(k)=\frac{v_{\rm req}(k)-v_0}{v_1-v_0}")
def _(Q: Params):
    out = []
    for k in (1.0, 2.0):
        out.append((lit_vreq(Q, k), th.v_req(Q.target, Q.e, k)))
        out.append((lit_sreq(Q, k), th.s_req(Q.target, Q.e, k, Q.v0, Q.v1)))
    return out


@claim("eq:ckswitch", r"c_k^{\star}=c_B\left[r_{\rm req}(1)-r_{\rm req}(2)\right]")
def _(Q: Params):
    return [(lit_ckswitch(Q),
             th.c_rev_switch(Q.target, Q.e, Q.a, Q.v0, Q.v1, Q.lam, Q.d, Q.gam, Q.c_blind))]


@claim("eq:waterfill", r"x_i^{\star}=\frac{1}{\kappa}\ln\frac{h_i}{h_{\rm cut}},\qquad h_{\rm cut}=\exp\left(\frac{\sum_{i\in A}\ln h_i-\kappa B}{|A|}\right)")
def _(Q: Params):
    h_cut, x = lit_waterfill(Q)
    sol = th.tiered_allocate(Q.B, Q.H4, Q.kappa)
    return [(h_cut, sol["h_cut"])] + [(x[i], sol["x"][i]) for i in range(len(Q.H4))]


@claim("eq:resopt", r"R^{\star}=\sum_{i}\min\{h_i,h_{\rm cut}\},\qquad R_{\rm unif}=\sum_i h_i e^{-\kappa B/n}")
def _(Q: Params):
    return [(lit_resopt(Q), th.tiered_allocate(Q.B, Q.H4, Q.kappa)["residual"]),
            (lit_runif(Q), th.uniform_allocate(Q.B, Q.H4, Q.kappa)["residual"])]


@claim("eq:drdh", r"\frac{\partial R^{\star}}{\partial h_i}=\frac{h_{\rm cut}}{h_i}")
def _(Q: Params):
    h_cut, x = lit_waterfill(Q)
    i = x.index(max(x))
    hh = list(Q.H4)
    hh[i] = hh[i] + 1e-6
    rp = th.tiered_allocate(Q.B, hh, Q.kappa)["residual"]
    hh[i] = Q.H4[i] - 1e-6
    rm = th.tiered_allocate(Q.B, hh, Q.kappa)["residual"]
    return [(lit_drdh(Q), (rp - rm) / 2e-6)]


@claim("eq:transient", r"s_t=s^{\star}(a_1)+\rho_1^{t}\left(s_{\rm start}-s^{\star}(a_1)\right),\qquad \rho_1=1-\lambda(1-a_1)")
def _(Q: Params):
    a1 = 0.5 * th.a_crit(Q.lam, Q.d, Q.gam)
    return [(lit_transient(Q, a1, t), th.skill_transient(Q.s_init, t, a1, Q.lam, Q.d, Q.gam))
            for t in (1, 4, 10)]


@claim("eq:thalf", r"t_{1/2}=\frac{\ln(1/2)}{\ln\rho_1},\qquad t_{\rm reach}=\frac{\ln\left[(s_{\rm floor}-s^{\star}(a_1))/(s_{\rm start}-s^{\star}(a_1))\right]}{\ln\rho_1}")
def _(Q: Params):
    a1 = 0.5 * th.a_crit(Q.lam, Q.d, Q.gam)
    fl = _valid_floor(Q, a1)
    return [(lit_thalf(Q, a1), th.recovery_halflife(a1, Q.lam)),
            (lit_treach(Q, a1, fl), th.recovery_time_cont(Q.s_init, fl, a1, Q.lam, Q.d, Q.gam))]


@claim("eq:amax", r"a_{\max}(r,k)=\min\left\{1,\frac{q_{\rm safe}(k)}{1-r}\right\},\qquad q_{\rm safe}(k)=q_{\max}\left(s_{\rm req}(k)\right)")
def _(Q: Params):
    k = float(Q.k_prot)
    return [(lit_amax(Q, Q.r_prot, k),
             th.reliance_ceiling(Q.r_prot, k, Q.target, Q.e, Q.v0, Q.v1, Q.lam, Q.d, Q.gam))]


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
            bad = []
            try:
                for a, b in pairs:
                    if a is None or b is None:
                        bad.append((a, b))
                        continue
                    if not (math.isfinite(float(a)) and math.isfinite(float(b))):
                        bad.append((a, b))
                        continue
                    if abs(a - b) > TOL * max(1.0, abs(a), abs(b)):
                        bad.append((a, b))
            except (TypeError, ValueError) as exc:
                fails.append({"label": label,
                              "detail": "point %d: comparison failed (%s: %s)"
                                        % (i, type(exc).__name__, exc)})
                break
            if bad:
                fails.append({"label": label, "detail": "point %d: %r" % (i, bad[:2])})
                break
    return {"n_claims": n, "n_fail": len(fails), "fails": fails}

"""Statement-level checks of the display formulas printed in paper/main.tex (Study 26).

Each claim pairs a LaTeX snippet that must occur in the manuscript (whitespace-normalised)
with a literal transcription of the formula as printed and a route that evaluates it
against src/theory.py at three parameter points (baseline and two alternatives).
"""

from __future__ import annotations

import math
import re
from dataclasses import replace
from typing import Callable, Dict, List, Tuple

import theory as th
from theory import Params

BASE = th.P
ALT1 = replace(
    BASE, L1=150.0, p1=0.06, beta1=0.4, c1=5.0, kappa1=0.10, phi1=0.6,
    piV2=0.25, pM2=0.05, pV2=0.07, beta2=0.45, L2=90.0, c2=5.0, delta2=1.2,
    L3=250.0, cn3=14.0, sn3=0.62, cp3=42.0, sp3=0.88, cd3=60.0,
    L4=120.0, n4=(1200.0, 500.0, 300.0, 100.0, 40.0),
    p4=(0.001, 0.004, 0.02, 0.035, 0.05), v4=(1.0, 1.0, 1.3, 1.6, 2.5),
    gamma4=0.012, B4=150.0,
    p5=0.06, L5=120.0, W5=30.0, k5=0.8, delta5=0.10, kappa5=1.2, h5=0.8)
ALT2 = replace(
    BASE, L1=120.0, p1=0.04, beta1=0.6, c1=7.0, kappa1=0.08, phi1=0.5,
    piV2=0.15, pM2=0.07, pV2=0.05, beta2=0.55, L2=110.0, c2=7.0, delta2=0.8,
    L3=180.0, cn3=18.0, sn3=0.58, cp3=38.0, sp3=0.86, cd3=52.0,
    L4=80.0, n4=(1000.0, 700.0, 200.0, 100.0, 50.0),
    p4=(0.002, 0.005, 0.015, 0.03, 0.06), v4=(1.0, 1.0, 1.1, 1.4, 2.2),
    gamma4=0.009, B4=100.0,
    p5=0.04, L5=90.0, W5=22.0, k5=1.2, delta5=0.15, kappa5=0.9, h5=1.0)
POINTS = [BASE, ALT1, ALT2]

TOL = 1e-8

SNIP: Dict[str, str] = {
    'eq:alertcost': 'C(t)=Lp\\big(1-e^{-\\beta t}\\big)+c(1-p)e^{-t}.',
    'eq:p1tstar': 't^{\\star}=0\\ \\ (z\\ge 1),\\qquad t^{\\star}=-\\frac{\\ln z}{1-\\beta}\\ \\ (z<1),\\qquad z=\\frac{Lp\\beta}{c(1-p)}.',
    'eq:p1coststar': 'C(t^{\\star})=Lp\\big[1-(1-\\beta)z^{\\beta/(1-\\beta)}\\big],\\qquad Lp-C(t^{\\star})=Lp(1-\\beta)z^{\\beta/(1-\\beta)}.',
    'eq:p1capacity': 't_{\\rm cap}=\\max\\{0,\\ln((1-p)/\\kappa)\\},\\qquad t_o=\\max\\{t^{\\star},t_{\\rm cap}\\},\\qquad \\kappa_s=(1-p)e^{-t^{\\star}},',
    'eq:p1nb': '\\mathrm{NB}(\\kappa)=Lp\\Big(\\frac{\\kappa}{1-p}\\Big)^{\\beta}-c\\kappa.',
    'eq:p2groupcost': 'C_g(t)=Lp_g\\big(1-\\kappa_g e^{-\\beta t}\\big)+c(1-p_g)e^{-t},\\qquad \\kappa_M=1,\\ \\ \\kappa_V=e^{-\\beta\\Delta}.',
    'eq:p2gap': 'G(t)=\\mathrm{FNR}_V(t)-\\mathrm{FNR}_M(t)=e^{-\\beta t}\\big(1-e^{-\\beta\\Delta}\\big).',
    'eq:p2tgroup': 't_g^{\\star}=\\max\\Big\\{0,-\\frac{\\ln z_g}{1-\\beta}\\Big\\},\\qquad z_g=\\frac{Lp_g\\beta\\kappa_g}{c(1-p_g)},',
    'eq:p2coststar': 'C_g(t_g^{\\star})=Lp_g\\big[1-(1-\\beta)\\kappa_g z_g^{\\beta/(1-\\beta)}\\big].',
    'eq:p2pooled': 'z_{\\rm bar}=\\frac{L\\beta P_{\\rm eff}}{c(1-\\bar p)},\\qquad P_{\\rm eff}=\\pi_M p_M+\\pi_V p_V\\kappa_V,\\qquad \\bar t^{\\star}=\\max\\{0,-\\ln z_{\\rm bar}/(1-\\beta)\\}.',
    'eq:p2tbe': 't_{{\\rm be},V}=\\max\\Big\\{0,\\frac{\\ln[c(1-p_V)/(Lp_V\\kappa_V)]}{1-\\beta}\\Big\\},\\qquad NB_V(t)=Lp_V\\kappa_V e^{-\\beta t}-c(1-p_V)e^{-t}.',
    'eq:p3costs': 'C_i(r)=a_i+b_ir,\\qquad (a_0,a_1,a_2,a_3)=(0,c_n,c_p,c_d),\\qquad (s_0,s_1,s_2,s_3)=(0,s_n,s_p,1),\\qquad b_i=(1-s_i)L.',
    'eq:p3thr': '\\rho_1=\\frac{c_n}{s_n},\\quad \\rho_2=\\frac{c_p-c_n}{s_p-s_n},\\quad \\rho_3=\\frac{c_d-c_p}{1-s_p},\\quad r_{01}=\\frac{c_n}{s_nL},\\quad r_{12}=\\frac{c_p-c_n}{(s_p-s_n)L},\\quad r_{23}=\\frac{c_d-c_p}{(1-s_p)L}.',
    'eq:p3pop': 'C_{\\rm pop}=\\sum_k\\Big[a_k(h_{k+1}-h_k)+\\frac{b_k}{2}\\big(h_{k+1}^2-h_k^2\\big)\\Big].',
    'eq:p4harm': 'H_i=n_ip_iLv_i,\\qquad x_i=\\gamma H_i.',
    'eq:p4kkt': 'e_i^{\\star}=\\max\\Big\\{0,\\frac{1}{\\gamma}\\ln\\frac{x_i}{\\mu}\\Big\\},\\qquad \\mathcal A=\\{i:x_i>\\mu\\},\\qquad \\mu=\\Big(\\prod_{i\\in\\mathcal A}x_i\\Big)^{1/|\\mathcal A|}e^{-\\gamma B/|\\mathcal A|},',
    'eq:p4res': 'R_{\\rm wf}=\\sum_{i\\in\\mathcal A}\\frac{\\mu}{\\gamma}+\\sum_{i\\notin\\mathcal A}H_i.',
    'eq:p5roc': '\\theta(\\alpha)=\\min\\{1,\\alpha/\\delta\\},\\qquad J(\\alpha)=p\\big(1-\\theta(\\alpha)\\big)L+(1-p)\\alpha W+k.',
    'eq:p5dmax': '\\delta_{\\max}(k)=\\frac{pL-k}{(1-p)W},\\qquad B=pL-(1-p)W\\delta-k.',
    'eq:p5G': 'G(q)=pL-hq-(1-p)We^{-\\kappa q},\\qquad q^{\\star}=\\frac{1}{\\kappa}\\ln\\frac{\\kappa(1-p)W}{h},\\qquad \\delta(q)=e^{-\\kappa q}.',
    'eq:p5hcol': '\\frac{1+\\ln y}{y}=\\delta_0:=\\frac{pL}{(1-p)W},\\qquad h_{\\rm col}=\\frac{\\kappa(1-p)W}{y_2}.',
    'eq:p5bel': '\\delta_{\\max}^b(\\rho)=\\frac{\\rho pL-k}{(1-\\rho p)W}.',
    'eq:p5over': 'J_{\\rm over}=p\\Big(1-\\min\\Big\\{1,\\frac{\\delta_c}{\\delta_t}\\Big\\}\\Big)L+(1-p)\\delta_c W+k.',
}

CLAIMS: List[Tuple[str, Callable]] = []


def claim(label: str):
    def deco(fn):
        CLAIMS.append((label, fn))
        return fn
    return deco


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------------------
# literal transcriptions of the printed formulas
# ---------------------------------------------------------------------------
def lit_C(t: float, Q: Params) -> float:
    return Q.L1 * Q.p1 * (1.0 - math.exp(-Q.beta1 * t)) + Q.c1 * (1.0 - Q.p1) * math.exp(-t)


def lit_z1(Q: Params) -> float:
    return Q.L1 * Q.p1 * Q.beta1 / (Q.c1 * (1.0 - Q.p1))


def lit_tstar1(Q: Params) -> float:
    z = lit_z1(Q)
    return 0.0 if z >= 1.0 else -math.log(z) / (1.0 - Q.beta1)


def lit_coststar1(Q: Params) -> float:
    z = lit_z1(Q)
    return Q.L1 * Q.p1 * (1.0 - (1.0 - Q.beta1) * z ** (Q.beta1 / (1.0 - Q.beta1)))


def lit_nbuncon1(Q: Params) -> float:
    z = lit_z1(Q)
    return Q.L1 * Q.p1 * (1.0 - Q.beta1) * z ** (Q.beta1 / (1.0 - Q.beta1))


def lit_kappa_s(Q: Params) -> float:
    return (1.0 - Q.p1) * math.exp(-lit_tstar1(Q))


def lit_tcap(Q: Params, kappa: float) -> float:
    return max(0.0, math.log((1.0 - Q.p1) / kappa))


def lit_topt(Q: Params, kappa: float) -> float:
    return max(lit_tstar1(Q), lit_tcap(Q, kappa))


def lit_nb_bind(Q: Params, kappa: float) -> float:
    return Q.L1 * Q.p1 * (kappa / (1.0 - Q.p1)) ** Q.beta1 - Q.c1 * kappa


def lit_p2_kv(Q: Params) -> float:
    return math.exp(-Q.beta2 * Q.delta2)


def lit_p2_cost_g(Q: Params, p_g: float, kg: float, t: float) -> float:
    return Q.L2 * p_g * (1.0 - kg * math.exp(-Q.beta2 * t)) + Q.c2 * (1.0 - p_g) * math.exp(-t)


def lit_p2_gap(Q: Params, t: float) -> float:
    kv = lit_p2_kv(Q)
    fnr_v = 1.0 - kv * math.exp(-Q.beta2 * t)
    fnr_m = 1.0 - math.exp(-Q.beta2 * t)
    return fnr_v - fnr_m


def lit_p2_zg(Q: Params, p_g: float, kg: float) -> float:
    return Q.L2 * p_g * Q.beta2 * kg / (Q.c2 * (1.0 - p_g))


def lit_p2_tg(Q: Params, p_g: float, kg: float) -> float:
    z = lit_p2_zg(Q, p_g, kg)
    return 0.0 if z >= 1.0 else -math.log(z) / (1.0 - Q.beta2)


def lit_p2_coststar(Q: Params, p_g: float, kg: float) -> float:
    z = lit_p2_zg(Q, p_g, kg)
    return Q.L2 * p_g * (1.0 - (1.0 - Q.beta2) * kg * z ** (Q.beta2 / (1.0 - Q.beta2)))


def lit_p2_peff(Q: Params) -> float:
    kv = lit_p2_kv(Q)
    return (1.0 - Q.piV2) * Q.pM2 + Q.piV2 * Q.pV2 * kv


def lit_p2_pbar(Q: Params) -> float:
    return (1.0 - Q.piV2) * Q.pM2 + Q.piV2 * Q.pV2


def lit_p2_zbar(Q: Params) -> float:
    return Q.L2 * Q.beta2 * lit_p2_peff(Q) / (Q.c2 * (1.0 - lit_p2_pbar(Q)))


def lit_p2_tbar(Q: Params) -> float:
    z = lit_p2_zbar(Q)
    return 0.0 if z >= 1.0 else -math.log(z) / (1.0 - Q.beta2)


def lit_p2_tbe(Q: Params) -> float:
    kv = lit_p2_kv(Q)
    val = Q.c2 * (1.0 - Q.pV2) / (Q.L2 * Q.pV2 * kv)
    return 0.0 if val <= 1.0 else math.log(val) / (1.0 - Q.beta2)


def lit_p2_nbv(Q: Params, t: float) -> float:
    kv = lit_p2_kv(Q)
    return Q.L2 * Q.pV2 * kv * math.exp(-Q.beta2 * t) - Q.c2 * (1.0 - Q.pV2) * math.exp(-t)


def lit_p3_inst(Q: Params):
    a = [0.0, Q.cn3, Q.cp3, Q.cd3]
    s = [0.0, Q.sn3, Q.sp3, 1.0]
    b = [(1.0 - s[i]) * Q.L3 for i in range(4)]
    return a, b


def lit_p3_rho(Q: Params):
    r1 = Q.cn3 / Q.sn3
    r2 = (Q.cp3 - Q.cn3) / (Q.sp3 - Q.sn3)
    r3 = (Q.cd3 - Q.cp3) / (1.0 - Q.sp3)
    return r1, r2, r3


def lit_p3_pop(Q: Params) -> float:
    a, b = lit_p3_inst(Q)
    lad = th.p3_ladder(Q.L3, Q.cn3, Q.sn3, Q.cp3, Q.sp3, Q.cd3)
    active = lad["active"]
    cuts = lad["cuts"]
    tot = 0.0
    for k, i in enumerate(active):
        lo, hi = cuts[k], cuts[k + 1]
        tot += a[i] * (hi - lo) + 0.5 * b[i] * (hi * hi - lo * lo)
    return tot


def lit_p4_H(Q: Params):
    return [Q.n4[i] * Q.p4[i] * Q.L4 * Q.v4[i] for i in range(5)]


def lit_p4_x(Q: Params):
    return [Q.gamma4 * h for h in lit_p4_H(Q)]


def lit_p4_sol(Q: Params):
    xs = lit_p4_x(Q)
    # independent active-set enumeration of the printed water level
    order = sorted(range(5), key=lambda i: xs[i], reverse=True)
    for m in range(1, 6):
        act = order[:m]
        mu = 1.0
        for i in act:
            mu *= xs[i]
        mu = mu ** (1.0 / m) * math.exp(-Q.gamma4 * Q.B4 / m)
        nxt = xs[order[m]] if m < 5 else 0.0
        if all(xs[i] > mu for i in act) and nxt <= mu:
            e = [max(0.0, math.log(x / mu) / Q.gamma4) if x > mu else 0.0 for x in xs]
            res = sum((mu / Q.gamma4 if x > mu else lit_p4_H(Q)[i])
                      for i, x in enumerate(xs))
            return act, mu, e, res
    return [], 0.0, [0.0] * 5, 0.0


def lit_p5_cost(Q: Params, alpha: float) -> float:
    theta = min(1.0, alpha / Q.delta5) if Q.delta5 > 0 else 1.0
    return Q.p5 * (1.0 - theta) * Q.L5 + (1.0 - Q.p5) * alpha * Q.W5 + Q.k5


def lit_p5_dmax(Q: Params) -> float:
    return (Q.p5 * Q.L5 - Q.k5) / ((1.0 - Q.p5) * Q.W5)


def lit_p5_benefit(Q: Params, delta: float) -> float:
    return Q.p5 * Q.L5 - (1.0 - Q.p5) * Q.W5 * delta - Q.k5


def lit_p5_G(Q: Params, q: float) -> float:
    return Q.p5 * Q.L5 - Q.h5 * q - (1.0 - Q.p5) * Q.W5 * math.exp(-Q.kappa5 * q)


def lit_p5_qstar(Q: Params) -> float:
    return math.log(Q.kappa5 * (1.0 - Q.p5) * Q.W5 / Q.h5) / Q.kappa5


def lit_p5_delta(Q: Params, q: float) -> float:
    return math.exp(-Q.kappa5 * q)


def lit_p5_dmax_b(Q: Params, rho: float) -> float:
    return (rho * Q.p5 * Q.L5 - Q.k5) / ((1.0 - rho * Q.p5) * Q.W5)


def lit_p5_over(Q: Params) -> float:
    theta = min(1.0, Q.delta_claim5 / Q.delta_true5)
    return Q.p5 * (1.0 - theta) * Q.L5 + (1.0 - Q.p5) * Q.delta_claim5 * Q.W5 + Q.k5


def _p2_cfg(Q: Params):
    return [(Q.pM2, 1.0), (Q.pV2, lit_p2_kv(Q))]


# ---------------------------------------------------------------------------
# claims
# ---------------------------------------------------------------------------
@claim("eq:alertcost")
def _(Q: Params):
    return [(lit_C(0.7, Q), th.p1_cost(Q.L1, Q.p1, Q.beta1, Q.c1, 0.7)),
            (lit_C(2.1, Q), th.p1_cost(Q.L1, Q.p1, Q.beta1, Q.c1, 2.1))]


@claim("eq:p1tstar")
def _(Q: Params):
    return [(lit_z1(Q), th.p1_z(Q.L1, Q.p1, Q.beta1, Q.c1)),
            (lit_tstar1(Q), th.p1_t_star(Q.L1, Q.p1, Q.beta1, Q.c1))]


@claim("eq:p1coststar")
def _(Q: Params):
    return [(lit_coststar1(Q), th.p1_cost_star(Q.L1, Q.p1, Q.beta1, Q.c1)),
            (lit_nbuncon1(Q), th.p1_nb_unconstrained(Q.L1, Q.p1, Q.beta1, Q.c1)),
            (lit_nbuncon1(Q), Q.L1 * Q.p1 - th.p1_cost_star(Q.L1, Q.p1, Q.beta1, Q.c1))]


@claim("eq:p1capacity")
def _(Q: Params):
    kappa = 0.6 * lit_kappa_s(Q)
    return [(lit_tcap(Q, kappa), th.p1_t_cap(Q.p1, kappa)),
            (lit_topt(Q, kappa), th.p1_t_opt(Q.L1, Q.p1, Q.beta1, Q.c1, kappa)),
            (lit_kappa_s(Q), th.p1_kappa_star(Q.L1, Q.p1, Q.beta1, Q.c1))]


@claim("eq:p1nb")
def _(Q: Params):
    kappa = 0.4 * lit_kappa_s(Q)
    return [(lit_nb_bind(Q, kappa), th.p1_nb(Q.L1, Q.p1, Q.beta1, Q.c1, kappa)),
            (lit_nb_bind(Q, kappa), th.p1_nb_binding(Q.L1, Q.p1, Q.beta1, Q.c1, kappa))]


@claim("eq:p2groupcost")
def _(Q: Params):
    kv = lit_p2_kv(Q)
    out = [(kv, th.p2_kappa_V(Q.beta2, Q.delta2))]
    for (p_g, kg) in _p2_cfg(Q):
        out.append((lit_p2_cost_g(Q, p_g, kg, 1.1),
                    th.p2_cost_group(Q.L2, p_g, Q.beta2, Q.c2, kg, 1.1)))
    return out


@claim("eq:p2gap")
def _(Q: Params):
    return [(lit_p2_gap(Q, 1.0), th.p2_fnr_gap(Q.beta2, Q.delta2, 1.0)),
            (lit_p2_gap(Q, 0.0), 1.0 - lit_p2_kv(Q))]


@claim("eq:p2tgroup")
def _(Q: Params):
    out = []
    for (p_g, kg) in _p2_cfg(Q):
        out.append((lit_p2_zg(Q, p_g, kg), th.p2_group_z(Q.L2, p_g, Q.beta2, Q.c2, kg)))
        out.append((lit_p2_tg(Q, p_g, kg), th.p2_t_group(Q.L2, p_g, Q.beta2, Q.c2, kg)))
    return out


@claim("eq:p2coststar")
def _(Q: Params):
    out = []
    for (p_g, kg) in _p2_cfg(Q):
        out.append((lit_p2_coststar(Q, p_g, kg),
                    th.p2_cost_group_star(Q.L2, p_g, Q.beta2, Q.c2, kg)))
    return out


@claim("eq:p2pooled")
def _(Q: Params):
    return [(lit_p2_peff(Q), th.p2_peff(Q.piV2, Q.pM2, Q.pV2, lit_p2_kv(Q))),
            (lit_p2_zbar(Q), th.p2_z_bar(Q.L2, Q.beta2, Q.c2, Q.piV2, Q.pM2, Q.pV2, Q.delta2)),
            (lit_p2_tbar(Q), th.p2_t_bar(Q.L2, Q.beta2, Q.c2, Q.piV2, Q.pM2, Q.pV2, Q.delta2))]


@claim("eq:p2tbe")
def _(Q: Params):
    return [(lit_p2_tbe(Q), th.p2_t_be_V(Q.L2, Q.pV2, Q.beta2, Q.c2, Q.delta2)),
            (lit_p2_nbv(Q, 1.3), th.p2_nb_V(Q.L2, Q.pV2, Q.beta2, Q.c2, Q.delta2, 1.3))]


@claim("eq:p3costs")
def _(Q: Params):
    a, b = lit_p3_inst(Q)
    out = []
    for i in range(4):
        out.append((a[i] + b[i] * 0.3,
                    th.p3_cost_instrument(i, 0.3, Q.L3, Q.cn3, Q.sn3, Q.cp3, Q.sp3, Q.cd3)))
    return out


@claim("eq:p3thr")
def _(Q: Params):
    r1, r2, r3 = lit_p3_rho(Q)
    t3 = th.p3_thresholds(Q.L3, Q.cn3, Q.sn3, Q.cp3, Q.sp3, Q.cd3)
    return [(r1, t3["rho1"]), (r2, t3["rho2"]), (r3, t3["rho3"]),
            (Q.cn3 / (Q.sn3 * Q.L3), t3["r01"]),
            ((Q.cp3 - Q.cn3) / ((Q.sp3 - Q.sn3) * Q.L3), t3["r12"]),
            ((Q.cd3 - Q.cp3) / ((1.0 - Q.sp3) * Q.L3), t3["r23"])]


@claim("eq:p3pop")
def _(Q: Params):
    return [(lit_p3_pop(Q),
             th.p3_ladder(Q.L3, Q.cn3, Q.sn3, Q.cp3, Q.sp3, Q.cd3)["pop_cost"])]


@claim("eq:p4harm")
def _(Q: Params):
    H = lit_p4_H(Q)
    out = []
    for i in range(5):
        out.append((H[i], th.p4_harm(Q.L4, Q.n4, Q.p4, Q.v4)[i]))
        out.append((Q.gamma4 * H[i], th.p4_x(th.p4_harm(Q.L4, Q.n4, Q.p4, Q.v4), Q.gamma4)[i]))
    return out


@claim("eq:p4kkt")
def _(Q: Params):
    act, mu, e, res = lit_p4_sol(Q)
    H = th.p4_harm(Q.L4, Q.n4, Q.p4, Q.v4)
    xs = th.p4_x(H, Q.gamma4)
    mu_t = th.p4_mu(xs, Q.gamma4, Q.B4)
    out = [(mu, mu_t)]
    for i in range(5):
        out.append((e[i], th.p4_effort(xs[i], mu_t, Q.gamma4)))
    return out


@claim("eq:p4res")
def _(Q: Params):
    act, mu, e, res = lit_p4_sol(Q)
    H = th.p4_harm(Q.L4, Q.n4, Q.p4, Q.v4)
    xs = th.p4_x(H, Q.gamma4)
    mu_t = th.p4_mu(xs, Q.gamma4, Q.B4)
    return [(res, th.p4_residual(xs, H, mu_t, Q.gamma4))]


@claim("eq:p5roc")
def _(Q: Params):
    out = []
    for alpha in (0.05, 0.12, 0.2):
        out.append((min(1.0, alpha / Q.delta5), th.p5_tpr(alpha, Q.delta5)))
        out.append((lit_p5_cost(Q, alpha), th.p5_cost(Q.p5, Q.L5, Q.W5, Q.k5, Q.delta5, alpha)))
    return out


@claim("eq:p5dmax")
def _(Q: Params):
    return [(lit_p5_dmax(Q), th.p5_delta_max(Q.p5, Q.L5, Q.W5, Q.k5)),
            (lit_p5_benefit(Q, 0.12), th.p5_benefit(Q.p5, Q.L5, Q.W5, Q.k5, 0.12))]


@claim("eq:p5G")
def _(Q: Params):
    return [(lit_p5_G(Q, 1.0), th.p5_G(Q.p5, Q.L5, Q.W5, Q.kappa5, Q.h5, 1.0)),
            (lit_p5_qstar(Q), th.p5_q_star(Q.p5, Q.W5, Q.kappa5, Q.h5)),
            (lit_p5_delta(Q, 0.7), th.p5_delta_of_q(0.7, Q.kappa5))]


@claim("eq:p5hcol")
def _(Q: Params):
    delta0 = Q.p5 * Q.L5 / ((1.0 - Q.p5) * Q.W5)
    y2 = th.p5_h_col_y(Q.p5, Q.L5, Q.W5)
    hcol_lit = Q.kappa5 * (1.0 - Q.p5) * Q.W5 / y2
    return [(delta0, (1.0 + math.log(y2)) / y2),
            (hcol_lit, th.p5_h_col(Q.p5, Q.L5, Q.W5, Q.kappa5))]


@claim("eq:p5bel")
def _(Q: Params):
    return [(lit_p5_dmax_b(Q, 0.5),
             th.p5_delta_max_believed(Q.p5, Q.L5, Q.W5, Q.k5, 0.5))]


@claim("eq:p5over")
def _(Q: Params):
    return [(lit_p5_over(Q),
             th.p5_overconfident_cost(Q.p5, Q.L5, Q.W5, Q.k5, Q.delta_claim5, Q.delta_true5))]


def status(maintex: str) -> Dict[str, object]:
    fails = []
    n = 0
    norm_tex = _norm(maintex)
    for label, fn in CLAIMS:
        n += 1
        snippet = SNIP.get(label)
        if snippet is None or _norm(snippet) not in norm_tex:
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

"""Statement-level checks of the display formulas printed in paper/main.tex (Study 25).

Each claim pairs a LaTeX snippet that must occur in the manuscript (whitespace-normalised)
with a literal transcription of the formula as printed and a route that evaluates it
against src/theory.py at three parameter points (baseline and two alternatives).  The
alternative points are chosen so that every displayed closed form is in its interior
regime (P1: z > 1; P2: s H_p < k_A, (1-s) H_p < k_U and H < min{k_A, k_U};
P3: a q > m_E c0 and a/L_max > r/theta; P5: theta_req > alpha_F).
"""

from __future__ import annotations

import math
import re
from dataclasses import replace
from typing import Callable, Dict, List, Tuple

import theory as th
from theory import Params

BASE = th.P
ALT1 = replace(BASE, V=800.0, q=0.06, lam=0.6, f=2.5, d=15.0, taumax=5.0,
               H2=55.0, kA2=80.0, kU2=140.0, s2=0.45, gamma2=0.05,
               q3=0.04, lam3=0.7, f3=1.5, d3=15.0, taumax3=2.5, a3=1.2, Lmax3=200.0,
               r3=0.001, th3=0.6, AB3=20.0, V3=700.0,
               V5=120.0, S5=60.0, c5=40.0, cw5=8.0, cF5=10.0, zeta5=0.40, kappa5=1.2)
ALT2 = replace(BASE, V=250.0, q=0.04, lam=1.0, f=1.5, d=10.0, taumax=3.0,
               H2=65.0, kA2=90.0, kU2=120.0, s2=0.55, gamma2=0.10,
               q3=0.06, lam3=1.0, f3=1.8, d3=12.0, taumax3=1.8, a3=1.8, Lmax3=300.0,
               r3=0.002, th3=0.5, AB3=30.0, V3=1500.0,
               V5=150.0, S5=50.0, c5=45.0, cw5=10.0, cF5=12.0, zeta5=0.20, kappa5=1.5)
POINTS = [BASE, ALT1, ALT2]

TOL = 1e-8

SNIP: Dict[str, str] = {
    'eq:escrowcost': 'C(\\tau)=f\\tau+q\\big[d+(V-d)e^{-\\lambda\\tau}\\big].',
    'eq:taustar': '\\tau^{\\star}=\\frac{1}{\\lambda}\\ln z,\\qquad z=\\frac{\\lambda q(V-d)}{f}',
    'eq:p1caps': 'V_{\\rm cap}=d+\\frac{f e^{\\lambda\\tau_{\\max}}}{\\lambda q},\\qquad V_E=d+\\frac{f\\tau_{\\max}}{q\\big(1-e^{-\\lambda\\tau_{\\max}}\\big)},',
    'eq:p1coststar': 'C(\\tau^{\\star})=qd+\\frac{f}{\\lambda}\\big(1+\\ln z\\big),',
    'eq:p1saving': 'C(0)-C(\\tau^{\\star})=\\frac{f}{\\lambda}\\big(z-1-\\ln z\\big)>0.',
    'eq:p2hp': 'H_p=(1-\\gamma)H.',
    'eq:p2care': 'a^N(s)=\\frac{sH_p\\big[k_U-(1-s)H_p\\big]}{k_Ak_U-s(1-s)H_p^2},\\qquad u^N(s)=\\frac{(1-s)H_p\\big[k_A-sH_p\\big]}{k_Ak_U-s(1-s)H_p^2},',
    'eq:p2opt': 'a^{o}=\\frac{H(k_U-H)}{k_Ak_U-H^2},\\qquad u^{o}=\\frac{H(k_A-H)}{k_Ak_U-H^2},',
    'eq:p2cost': 'J(s)=\\frac{k_A}{2}a^2+\\frac{k_U}{2}u^2+H(1-a)(1-u)',
    'eq:hcol': 'H_p>H_{\\rm col}=\\frac{2k\\theta}{k-\\theta},\\qquad \\theta=\\sqrt{2k\\phi}<k,',
    'eq:p3costs': 'C_0(V)=qV,\\quad C_E(V)=\\min_{0\\le\\tau\\le\\tau_{\\max}}C(\\tau),\\quad C_S(V)=qL+\\frac{aV}{L},\\quad C_B(V)=\\frac{r}{\\theta}V+A_B,',
    'eq:p3staged': 'C_S(V)=2\\sqrt{aqV}\\ \\ (V\\le V_S),\\qquad C_S(V)=qL_{\\max}+\\frac{a}{L_{\\max}}V\\ \\ (V>V_S),\\qquad V_S=\\frac{qL_{\\max}^2}{a}.',
    'eq:c0me': 'm_E=qe^{-\\lambda\\tau_{\\max}},\\qquad c_0=f\\tau_{\\max}+qd\\big(1-e^{-\\lambda\\tau_{\\max}}\\big).',
    'eq:ves': 'V_{ES}=\\Big(\\frac{\\sqrt{aq}+\\sqrt{aq-m_Ec_0}}{m_E}\\Big)^2',
    'eq:vsb': 'V_{SB}=\\frac{A_B-qL_{\\max}}{a/L_{\\max}-r/\\theta}',
    'eq:p4asym': 'a_i^N=\\min\\{1,\\beta H_i/k_i\\},\\qquad a_i^{o}=\\min\\{1,H_i/k_i\\},\\qquad a_i^{o}-a_i^N=\\min\\{1,H_i/k_i\\}-\\min\\{1,\\beta H_i/k_i\\}.',
    'eq:p4kkt': 'e_i^{\\star}=\\max\\Big\\{0,\\frac{1}{\\gamma}\\ln\\frac{x_i}{\\mu}\\Big\\},\\qquad x_i=\\gamma H_i,',
    'eq:mu': '\\mu=\\Big(\\prod_{i\\in\\mathcal A}x_i\\Big)^{1/|\\mathcal A|}e^{-\\gamma B/|\\mathcal A|},',
    'eq:prev': '\\text{prevented}=\\sum_{i\\in\\mathcal A}\\Big(H_i-\\frac{\\mu}{\\gamma}\\Big).',
    'eq:p5roc': '\\theta=\\delta+(1-\\delta)\\alpha,\\qquad \\delta(q)=1-e^{-\\kappa q},',
    'eq:p5req': '\\theta_{\\rm req}=\\frac{\\Delta c+\\zeta c_F}{V+S},\\qquad \\alpha_F=\\frac{c_F}{V}.',
    'eq:p5qstar': 'q^{\\star}=\\frac{1}{\\kappa}\\ln\\frac{1-\\alpha_F}{1-\\theta_{\\rm req}},\\qquad \\delta^{\\star}=\\frac{\\theta_{\\rm req}-\\alpha_F}{1-\\alpha_F},',
    'eq:p5cut': 't^{\\star}=(1-\\delta^{\\star})(1-\\alpha_F),',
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
def lit_C(tau, Q: Params) -> float:
    return Q.f * tau + Q.q * (Q.d + (Q.V - Q.d) * math.exp(-Q.lam * tau))


def lit_z(Q: Params) -> float:
    return Q.lam * Q.q * (Q.V - Q.d) / Q.f


def lit_taustar(Q: Params) -> float:
    return math.log(lit_z(Q)) / Q.lam


def lit_coststar(Q: Params) -> float:
    z = lit_z(Q)
    return Q.q * Q.d + (Q.f / Q.lam) * (1.0 + math.log(z))


def lit_saving(Q: Params) -> float:
    z = lit_z(Q)
    return (Q.f / Q.lam) * (z - 1.0 - math.log(z))


def lit_Vstar(Q: Params) -> float:
    return Q.d + Q.f / (Q.lam * Q.q)


def lit_Vcap(Q: Params) -> float:
    return Q.d + Q.f * math.exp(Q.lam * Q.taumax) / (Q.lam * Q.q)


def lit_VE(Q: Params) -> float:
    return Q.d + Q.f * Q.taumax / (Q.q * (1.0 - math.exp(-Q.lam * Q.taumax)))


def lit_Hp(Q: Params) -> float:
    return (1.0 - Q.gamma2) * Q.H2


def lit_aN(Q: Params) -> float:
    Hp, kA, kU, s = lit_Hp(Q), Q.kA2, Q.kU2, Q.s2
    return s * Hp * (kU - (1.0 - s) * Hp) / (kA * kU - s * (1.0 - s) * Hp * Hp)


def lit_uN(Q: Params) -> float:
    Hp, kA, kU, s = lit_Hp(Q), Q.kA2, Q.kU2, Q.s2
    return (1.0 - s) * Hp * (kA - s * Hp) / (kA * kU - s * (1.0 - s) * Hp * Hp)


def lit_aopt(Q: Params) -> float:
    return Q.H2 * (Q.kU2 - Q.H2) / (Q.kA2 * Q.kU2 - Q.H2 * Q.H2)


def lit_uopt(Q: Params) -> float:
    return Q.H2 * (Q.kA2 - Q.H2) / (Q.kA2 * Q.kU2 - Q.H2 * Q.H2)


def lit_J(Q: Params) -> float:
    a, u = lit_aN(Q), lit_uN(Q)
    return 0.5 * Q.kA2 * a * a + 0.5 * Q.kU2 * u * u + Q.H2 * (1.0 - a) * (1.0 - u)


def lit_Hcol(Q: Params) -> float:
    theta = math.sqrt(2.0 * Q.kA2 * Q.phi2)
    return 2.0 * Q.kA2 * theta / (Q.kA2 - theta)


def lit_p3(Q: Params):
    V = Q.V3
    C0 = Q.q3 * V
    tau = min(th.p1_tau_star(V, Q.q3, Q.lam3, Q.f3, Q.d3), Q.taumax3)
    CE = Q.f3 * tau + Q.q3 * (Q.d3 + (V - Q.d3) * math.exp(-Q.lam3 * tau))
    L = min(Q.Lmax3, math.sqrt(Q.a3 * V / Q.q3))
    CS = Q.q3 * L + Q.a3 * V / L
    CB = (Q.r3 / Q.th3) * V + Q.AB3
    return C0, CE, CS, CB


def lit_CS_piece(V: float, Q: Params) -> float:
    VS = Q.q3 * Q.Lmax3 ** 2 / Q.a3
    if V <= VS:
        return 2.0 * math.sqrt(Q.a3 * Q.q3 * V)
    return Q.q3 * Q.Lmax3 + (Q.a3 / Q.Lmax3) * V


def lit_mE(Q: Params) -> float:
    return Q.q3 * math.exp(-Q.lam3 * Q.taumax3)


def lit_c0(Q: Params) -> float:
    return Q.f3 * Q.taumax3 + Q.q3 * Q.d3 * (1.0 - math.exp(-Q.lam3 * Q.taumax3))


def lit_VES(Q: Params) -> float:
    mE, c0 = lit_mE(Q), lit_c0(Q)
    return ((math.sqrt(Q.a3 * Q.q3) + math.sqrt(Q.a3 * Q.q3 - mE * c0)) / mE) ** 2


def lit_VSB(Q: Params) -> float:
    return (Q.AB3 - Q.q3 * Q.Lmax3) / (Q.a3 / Q.Lmax3 - Q.r3 / Q.th3)


def lit_asym(i: int, Q: Params):
    H_i = Q.D4 * Q.n4[i] * Q.q4[i]
    k_i = Q.k4[i]
    return min(1.0, Q.beta4 * H_i / k_i), min(1.0, H_i / k_i), \
        min(1.0, H_i / k_i) - min(1.0, Q.beta4 * H_i / k_i)


def lit_kkt(x: float, mu: float, Q: Params) -> float:
    return max(0.0, math.log(x / mu) / Q.gamma4)


def lit_prev(Q: Params) -> float:
    xs = [th.p4b_x(th.p4_harm(Q.D4, n, q), Q.gamma4) for n, q in zip(Q.n4, Q.q4)]
    mu = th.p4b_mu(xs, Q.gamma4, Q.B4)
    return sum(max(0.0, x / Q.gamma4 - mu / Q.gamma4) for x in xs)


def lit_roc(delta: float, alpha: float) -> float:
    return delta + (1.0 - delta) * alpha


def lit_delta(q: float, Q: Params) -> float:
    return 1.0 - math.exp(-Q.kappa5 * q)


def lit_theta_req(Q: Params) -> float:
    return ((Q.c5 - Q.cw5) + Q.zeta5 * Q.cF5) / (Q.V5 + Q.S5)


def lit_alpha_F(Q: Params) -> float:
    return Q.cF5 / Q.V5


def lit_qstar(Q: Params) -> float:
    return (1.0 / Q.kappa5) * math.log((1.0 - lit_alpha_F(Q)) / (1.0 - lit_theta_req(Q)))


def lit_deltastar(Q: Params) -> float:
    return (lit_theta_req(Q) - lit_alpha_F(Q)) / (1.0 - lit_alpha_F(Q))


def lit_tstar(Q: Params) -> float:
    return (1.0 - lit_deltastar(Q)) * (1.0 - lit_alpha_F(Q))


# ---------------------------------------------------------------------------
# claims
# ---------------------------------------------------------------------------
@claim("eq:escrowcost")
def _(Q: Params):
    return [(lit_C(0.7, Q), th.p1_cost(Q.V, Q.q, Q.lam, Q.f, Q.d, 0.7)),
            (lit_C(2.1, Q), th.p1_cost(Q.V, Q.q, Q.lam, Q.f, Q.d, 2.1))]


@claim("eq:taustar")
def _(Q: Params):
    return [(lit_taustar(Q), th.p1_tau_star(Q.V, Q.q, Q.lam, Q.f, Q.d)),
            (lit_z(Q), th.p1_z(Q.V, Q.q, Q.lam, Q.f, Q.d))]


@claim("eq:p1caps")
def _(Q: Params):
    return [(lit_Vcap(Q), th.p1_V_cap(Q.d, Q.f, Q.lam, Q.q, Q.taumax)),
            (lit_VE(Q), th.p1_V_breakeven(Q.d, Q.f, Q.lam, Q.q, Q.taumax))]


@claim("eq:p1coststar")
def _(Q: Params):
    return [(lit_coststar(Q), th.p1_cost_star(Q.V, Q.q, Q.lam, Q.f, Q.d)),
            (lit_coststar(Q), th.p1_cost(Q.V, Q.q, Q.lam, Q.f, Q.d,
                                         th.p1_tau_star(Q.V, Q.q, Q.lam, Q.f, Q.d)))]


@claim("eq:p1saving")
def _(Q: Params):
    return [(lit_saving(Q), th.p1_saving_interior(Q.V, Q.q, Q.lam, Q.f, Q.d)),
            (lit_saving(Q), th.p1_saving(Q.V, Q.q, Q.lam, Q.f, Q.d, Q.taumax)
             if th.p1_tau_star(Q.V, Q.q, Q.lam, Q.f, Q.d) <= Q.taumax else None)]


@claim("eq:p2hp")
def _(Q: Params):
    return [(lit_Hp(Q), (1.0 - Q.gamma2) * Q.H2),
            (lit_aN(Q), th.p2_care(Q.H2, Q.kA2, Q.kU2, Q.s2, Q.gamma2)[0])]


@claim("eq:p2care")
def _(Q: Params):
    a, u = th.p2_care(Q.H2, Q.kA2, Q.kU2, Q.s2, Q.gamma2)
    return [(lit_aN(Q), a), (lit_uN(Q), u)]


@claim("eq:p2opt")
def _(Q: Params):
    ao, uo = th.p2_opt(Q.H2, Q.kA2, Q.kU2)
    return [(lit_aopt(Q), ao), (lit_uopt(Q), uo)]


@claim("eq:p2cost")
def _(Q: Params):
    return [(lit_J(Q), th.p2_J(Q.H2, Q.kA2, Q.kU2, Q.s2, Q.gamma2))]


@claim("eq:hcol")
def _(Q: Params):
    theta = math.sqrt(2.0 * Q.kA2 * Q.phi2)
    Hcol = th.p2_H_col(Q.kA2, Q.phi2)
    return [(lit_Hcol(Q), Hcol),
            (theta, th.p2_theta(Q.kA2, Q.phi2)),
            # printed domain theta < k and the single-entry threshold 2 theta < H_col
            (theta < Q.kA2, th.p2_theta(Q.kA2, Q.phi2) < Q.kA2),
            (2.0 * theta < Hcol, 2.0 * th.p2_theta(Q.kA2, Q.phi2) < Hcol)]


@claim("eq:p3costs")
def _(Q: Params):
    C0, CE, CS, CB = lit_p3(Q)
    c = th.p3_costs(Q.V3, Q.q3, Q.lam3, Q.f3, Q.d3, Q.taumax3, Q.a3, Q.Lmax3,
                    Q.r3, Q.th3, Q.AB3)
    return [(C0, c["0"]), (CE, c["E"]), (CS, c["S"]), (CB, c["B"])]


@claim("eq:p3staged")
def _(Q: Params):
    VS = Q.q3 * Q.Lmax3 ** 2 / Q.a3
    return [(lit_CS_piece(0.5 * VS, Q), th.p3_cost_staged_closed(0.5 * VS, Q.q3, Q.a3, Q.Lmax3)),
            (lit_CS_piece(2.0 * VS, Q), th.p3_cost_staged_closed(2.0 * VS, Q.q3, Q.a3, Q.Lmax3)),
            (VS, th.p3_V_S(Q.q3, Q.a3, Q.Lmax3))]


@claim("eq:c0me")
def _(Q: Params):
    return [(lit_mE(Q), th.p3_escrow_capped_slope(Q.q3, Q.lam3, Q.taumax3)),
            (lit_c0(Q), th.p3_escrow_capped_intercept(Q.q3, Q.f3, Q.d3, Q.lam3, Q.taumax3))]


@claim("eq:ves")
def _(Q: Params):
    return [(lit_VES(Q), th.p3_V_ES(Q.q3, Q.f3, Q.d3, Q.lam3, Q.taumax3, Q.a3))]


@claim("eq:vsb")
def _(Q: Params):
    return [(lit_VSB(Q), th.p3_V_SB(Q.q3, Q.a3, Q.Lmax3, Q.r3, Q.th3, Q.AB3))]


@claim("eq:p4asym")
def _(Q: Params):
    out = []
    for i in range(5):
        an, ao, g = lit_asym(i, Q)
        H_i = Q.D4 * Q.n4[i] * Q.q4[i]
        out.append((an, th.p4_audit_N(H_i, Q.k4[i], Q.beta4)))
        out.append((ao, th.p4_audit_opt(H_i, Q.k4[i])))
        out.append((g, th.p4_gap(H_i, Q.k4[i], Q.beta4)))
    return out


@claim("eq:p4kkt")
def _(Q: Params):
    xs = [th.p4b_x(th.p4_harm(Q.D4, n, q), Q.gamma4) for n, q in zip(Q.n4, Q.q4)]
    mu = th.p4b_mu(xs, Q.gamma4, Q.B4)
    out = []
    for i, x in enumerate(xs):
        out.append((lit_kkt(x, mu, Q), th.p4b_effort(x, mu, Q.gamma4)))
        out.append((x, th.p4b_x(th.p4_harm(Q.D4, Q.n4[i], Q.q4[i]), Q.gamma4)))
    return out


@claim("eq:mu")
def _(Q: Params):
    xs = [th.p4b_x(th.p4_harm(Q.D4, n, q), Q.gamma4) for n, q in zip(Q.n4, Q.q4)]
    mu = th.p4b_mu(xs, Q.gamma4, Q.B4)
    active = [x for x in xs if x > mu]
    n = len(active)
    prod = 1.0
    for x in active:
        prod *= x
    lit_mu = prod ** (1.0 / n) * math.exp(-Q.gamma4 * Q.B4 / n)
    return [(lit_mu, mu)]


@claim("eq:prev")
def _(Q: Params):
    xs = [th.p4b_x(th.p4_harm(Q.D4, n, q), Q.gamma4) for n, q in zip(Q.n4, Q.q4)]
    mu = th.p4b_mu(xs, Q.gamma4, Q.B4)
    return [(lit_prev(Q), th.p4b_prevented(xs, mu, Q.gamma4))]


@claim("eq:p5roc")
def _(Q: Params):
    return [(lit_roc(0.2, 0.3), th.p5_roc_theta(0.2, 0.3)),
            (lit_roc(0.15, th.p5_alpha_of_t(0.4, 0.15)), th.p5_theta_of_t(0.4)),
            (lit_delta(0.7, Q), th.p5_delta_of_q(0.7, Q.kappa5))]


@claim("eq:p5req")
def _(Q: Params):
    return [(lit_theta_req(Q), th.p5_theta_req(Q.c5 - Q.cw5, Q.zeta5, Q.cF5, Q.V5, Q.S5)),
            (lit_alpha_F(Q), th.p5_alpha_F(Q.cF5, Q.V5))]


@claim("eq:p5qstar")
def _(Q: Params):
    return [(lit_qstar(Q), th.p5_q_star(Q.c5 - Q.cw5, Q.zeta5, Q.cF5, Q.V5, Q.S5, Q.kappa5)),
            (lit_deltastar(Q), th.p5_delta_star(Q.c5 - Q.cw5, Q.zeta5, Q.cF5, Q.V5, Q.S5))]


@claim("eq:p5cut")
def _(Q: Params):
    ds = th.p5_delta_star(Q.c5 - Q.cw5, Q.zeta5, Q.cF5, Q.V5, Q.S5)
    return [(lit_tstar(Q), th.p5_cutoff(ds, th.p5_alpha_F(Q.cF5, Q.V5)))]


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

"""Statement-level checks of the display formulas printed in paper/main.tex (Study 24).

Each claim pairs a LaTeX snippet that must occur in the manuscript (whitespace-normalised)
with a literal transcription of the formula as printed and a route that evaluates it
against src/theory.py at three parameter points (baseline and two alternatives).  The
alternative points are chosen so that every displayed closed form is in its interior
regime (P1: H <= k and B > R/4; P2: pL < c < p(L+F); P3: a_S, a_I, a_T < 1, H <= k and
positive discriminants; P5: G > 0, theta (S + G) > alpha F and theta Delta D > A).
"""

from __future__ import annotations

import math
import re
from dataclasses import replace
from typing import Callable, Dict, List, Tuple

import theory as th
from theory import Params

BASE = th.P
ALT1 = replace(BASE, k=80.0, beta=0.3, D=4000.0, q0=0.01, R=25.0,
               V=120.0, c2=5.0, p2=0.3, L2=8.0, F2=25.0, delta=0.75,
               H3=45.0, k3=120.0, beta3=0.5, mbar=0.7, A_M=1.5, c_s=12.0, A_S=0.3,
               lam=0.2, A_I=0.6, c_T=14.0, A_T=0.5,
               beta4=0.5, D4=4000.0, q04=0.02, S4=25.0, gamma=1.5, B4=2.5,
               c5=36.0, cw=2.0, beta5=0.6, D5=1200.0, qH=0.01, qL=0.05, theta=0.5,
               alpha=0.15, S5=50.0, F5=25.0, A5=8.0, CF=25.0)
ALT2 = replace(BASE, k=120.0, beta=0.6, D=6000.0, q0=0.01, R=12.0,
               V=80.0, c2=8.0, p2=0.2, L2=12.0, F2=30.0, delta=0.9,
               H3=86.0, k3=100.0, beta3=0.3, mbar=0.75, A_M=2.0, c_s=6.0, A_S=0.15,
               lam=0.1, A_I=0.5, c_T=9.0, A_T=0.3,
               beta4=0.35, D4=6000.0, q04=0.01, S4=40.0, gamma=0.8, B4=4.0,
               c5=35.0, cw=3.0, beta5=0.4, D5=800.0, qH=0.02, qL=0.08, theta=0.6,
               alpha=0.05, S5=30.0, F5=15.0, A5=12.0, CF=40.0)
POINTS = [BASE, ALT1, ALT2]

CLAIMS: List[Tuple[str, str, Callable]] = []


def claim(label: str, snippet: str):
    def deco(fn):
        CLAIMS.append((label, snippet, fn))
        return fn
    return deco


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


TOL = 1e-8


# ---------------------------------------------------------------------------
# literal transcriptions of the printed formulas
# ---------------------------------------------------------------------------
def lit_p1payoff(ai: float, aj: float, Q: Params) -> float:
    return (Q.R * (1.0 - ai) / (2.0 - ai - aj) - 0.5 * Q.k * ai ** 2
            - Q.beta * Q.D * Q.q0 * ((1.0 - ai) + (1.0 - aj)))


def lit_B(Q: Params) -> float:
    return Q.beta * Q.D * Q.q0


def lit_astar(Q: Params) -> float:
    B = lit_B(Q)
    return ((Q.k + B) - math.sqrt((Q.k - B) ** 2 + Q.k * Q.R)) / (2.0 * Q.k)


def lit_gap(Q: Params) -> float:
    H = Q.D * Q.q0
    return ((2.0 - Q.beta) * H - Q.k + math.sqrt((Q.k - Q.beta * H) ** 2 + Q.k * Q.R)) / (2.0 * Q.k)


def lit_deltastar(Q: Params) -> float:
    return (Q.c2 - Q.p2 * Q.L2) / (Q.p2 * Q.F2)


def lit_u(Q: Params) -> List[float]:
    return [Q.V - Q.c2, Q.V - Q.p2 * Q.L2, Q.V - Q.c2 - Q.p2 * Q.F2,
            Q.V - Q.p2 * (Q.L2 + Q.F2)]


def lit_DM(H: float, Q: Params) -> float:
    if H <= Q.k3 * Q.mbar:
        return 0.0
    return (H - Q.k3 * Q.mbar) ** 2 / (2.0 * Q.k3)


def lit_DS(H: float, Q: Params) -> float:
    return ((1.0 - Q.beta3) * H - Q.c_s) ** 2 / (2.0 * Q.k3)


def lit_DI(H: float, Q: Params) -> float:
    return Q.lam * H - (2.0 * Q.lam + Q.lam ** 2) * H ** 2 / (2.0 * Q.k3)


def lit_DT(H: float, Q: Params) -> float:
    return ((1.0 - Q.beta3) * H - Q.c_T) ** 2 / (2.0 * Q.k3)


def lit_HNS(Q: Params) -> float:
    return (2.0 * Q.k3 * Q.A_S + Q.c_s ** 2) / (2.0 * (1.0 - Q.beta3) * Q.c_s)


def lit_HST(Q: Params) -> float:
    return (Q.c_s + Q.c_T + 2.0 * Q.k3 * (Q.A_T - Q.A_S) / (Q.c_T - Q.c_s)) / (
        2.0 * (1.0 - Q.beta3))


def lit_HTM(Q: Params) -> float:
    return (Q.c_T + math.sqrt(2.0 * Q.k3 * (Q.A_M - Q.A_T))) / (1.0 - Q.beta3)


def lit_HMI(Q: Params) -> float:
    k, mb, lm = Q.k3, Q.mbar, Q.lam
    return ((k * (mb + lm) + math.sqrt(k * k * (mb + lm) ** 2
                                         - (1.0 + lm) ** 2 * (k * k * mb * mb
                                                                + 2.0 * k * (Q.A_M - Q.A_I))))
            / (1.0 + lm) ** 2)


def lit_asym(i: int, Q: Params) -> Tuple[float, float, float]:
    s_i, k_i = Q.shares[i], Q.kfleet[i]
    H_i = Q.D4 * Q.q04 * s_i
    return min(1.0, Q.beta4 * H_i / k_i), min(1.0, H_i / k_i), (1.0 - Q.beta4) * H_i / k_i


def lit_kkt(x: float, mu: float, Q: Params) -> Tuple[float, float]:
    return (max(0.0, math.log(x / mu) / Q.gamma), max(0.0, 1.0 - mu / x))


def lit_mu(xs: List[float], Q: Params) -> float:
    n = len(xs)
    prod = 1.0
    for x in xs:
        prod *= x
    return prod ** (1.0 / n) * math.exp(-Q.gamma * Q.B4 / n)


def lit_gap5(Q: Params) -> float:
    G = (Q.c5 - Q.cw) - Q.beta5 * Q.D5 * (Q.qL - Q.qH)
    return -G + 0.0 * (Q.theta * (Q.S5 + G) - Q.alpha * Q.F5)


def lit_qstar(Q: Params) -> float:
    G = (Q.c5 - Q.cw) - Q.beta5 * Q.D5 * (Q.qL - Q.qH)
    return G / (Q.theta * (Q.S5 + G) - Q.alpha * Q.F5)


def lit_J5(q: float, x: float, Q: Params) -> float:
    dD = Q.D5 * (Q.qL - Q.qH)
    return (q * Q.A5 + Q.D5 * Q.qL - x * dD - q * (1.0 - x) * Q.theta * dD
            + x * q * Q.alpha * Q.CF)


def lit_xstar(Q: Params) -> float:
    dD = Q.D5 * (Q.qL - Q.qH)
    return (Q.theta * dD - Q.A5) / (Q.theta * dD + Q.alpha * Q.CF)


# ---------------------------------------------------------------------------
# claims (snippet must match main.tex after whitespace normalisation)
# ---------------------------------------------------------------------------
@claim("eq:p1payoff",
       r"\pi_i(a_i;a_j)=R\frac{1-a_i}{2-a_i-a_j}-\frac{k}{2}a_i^2-\beta D q_0\big[(1-a_i)+(1-a_j)\big]")
def _(Q: Params):
    return [(lit_p1payoff(0.3, 0.2, Q),
             th.p1_payoff(0.3, 0.2, Q.k, Q.beta, Q.D, Q.q0, Q.R)),
            (lit_p1payoff(0.1, 0.4, Q),
             th.p1_payoff(0.1, 0.4, Q.k, Q.beta, Q.D, Q.q0, Q.R))]


@claim("eq:astar",
       r"a^{\star}=\frac{(k+B)-\sqrt{(k-B)^2+kR}}{2k},\qquad B=\beta Dq_0")
def _(Q: Params):
    return [(lit_astar(Q), th.p1_audit_star(Q.k, Q.beta, Q.D, Q.q0, Q.R)),
            (lit_B(Q), th.p1_B(Q.beta, Q.D, Q.q0))]


@claim("eq:gap",
       r"a^{o}-a^{\star}=\frac{(2-\beta)H-k+\sqrt{(k-\beta H)^2+kR}}{2k}")
def _(Q: Params):
    return [(lit_gap(Q), th.p1_gap(Q.k, Q.beta, Q.D, Q.q0, Q.R))]


@claim("eq:deltastar", r"\delta\ge\delta^{\star}=\frac{c-pL}{pF}")
def _(Q: Params):
    return [(lit_deltastar(Q), th.p2_delta_star(Q.c2, Q.p2, Q.L2, Q.F2))]


@claim("eq:p2payoffs",
       r"u_{AA}=V-c,\qquad u_{CA}=V-pL,\qquad u_{AC}=V-c-pF,\qquad u_{CC}=V-p(L+F)")
def _(Q: Params):
    u = th.p2_payoffs(Q.V, Q.c2, Q.p2, Q.L2, Q.F2)
    lv = lit_u(Q)
    return [(lv[0], u["AA"]), (lv[1], u["CA"]), (lv[2], u["AC"]), (lv[3], u["CC"])]


@claim("eq:Jcosts", r"J_z=J^{o}+D_z+A_z,\qquad z\in\{N,M,S,I,T\}")
def _(Q: Params):
    c3 = th.p3_costs(Q.H3, Q.k3, Q.beta3, Q.mbar, Q.A_M, Q.c_s, Q.A_S, Q.lam, Q.A_I,
                     Q.c_T, Q.A_T)
    Jo = th.p3_J_opt(Q.H3, Q.k3)
    return [(Jo + th.p3_dist_none(Q.H3, Q.k3, Q.beta3), c3["N"]),
            (Jo + th.p3_dist_mandate(Q.H3, Q.k3, Q.mbar) + Q.A_M, c3["M"]),
            (Jo + th.p3_dist_sanction(Q.H3, Q.k3, Q.beta3, Q.c_s) + Q.A_S, c3["S"]),
            (Jo + th.p3_dist_insurance(Q.H3, Q.k3, Q.lam) + Q.A_I, c3["I"]),
            (Jo + th.p3_dist_public_audit(Q.H3, Q.k3, Q.beta3, Q.c_T) + Q.A_T, c3["T"])]


@claim("eq:dist",
       r"D_M=\begin{cases}0,&H\le k\bar m,\\[2pt]\dfrac{(H-k\bar m)^2}{2k},&H>k\bar m,\end{cases} \qquad D_S=\frac{((1-\beta)H-c_s)^2}{2k}")
def _(Q: Params):
    return [(lit_DM(0.5 * Q.k3 * Q.mbar, Q), th.p3_dist_mandate(0.5 * Q.k3 * Q.mbar, Q.k3, Q.mbar)),
            (lit_DM(1.05 * Q.k3 * Q.mbar, Q), th.p3_dist_mandate(1.05 * Q.k3 * Q.mbar, Q.k3, Q.mbar)),
            (lit_DS(Q.H3, Q), th.p3_dist_sanction(Q.H3, Q.k3, Q.beta3, Q.c_s))]


@claim("eq:distII",
       r"D_I=\lambda H-\frac{(2\lambda+\lambda^2)H^2}{2k},\qquad D_T=\frac{((1-\beta)H-c_T)^2}{2k}")
def _(Q: Params):
    return [(lit_DI(Q.H3, Q), th.p3_dist_insurance(Q.H3, Q.k3, Q.lam)),
            (lit_DT(Q.H3, Q), th.p3_dist_public_audit(Q.H3, Q.k3, Q.beta3, Q.c_T))]


@claim("eq:switchNS",
       r"H_{NS}=\frac{2kA_S+c_s^2}{2(1-\beta)c_s},\qquad H_{ST}=\frac{c_s+c_T+\dfrac{2k(A_T-A_S)}{c_T-c_s}}{2(1-\beta)}")
def _(Q: Params):
    return [(lit_HNS(Q), th.p3_H_NS(Q.k3, Q.beta3, Q.c_s, Q.A_S)),
            (lit_HST(Q), th.p3_H_ST(Q.k3, Q.beta3, Q.c_s, Q.c_T, Q.A_S, Q.A_T))]


@claim("eq:switchTM", r"H_{TM}=\frac{c_T+\sqrt{2k(A_M-A_T)}}{1-\beta}")
def _(Q: Params):
    return [(lit_HTM(Q), th.p3_H_TM(Q.k3, Q.beta3, Q.c_T, Q.A_M, Q.A_T))]


@claim("eq:switchMI",
       r"H_{MI}=\frac{k(\bar m+\lambda)+\sqrt{k^2(\bar m+\lambda)^2-(1+\lambda)^2\big(k^2\bar m^2+2k(A_M-A_I)\big)}}{(1+\lambda)^2}")
def _(Q: Params):
    return [(lit_HMI(Q), th.p3_H_MI(Q.k3, Q.mbar, Q.lam, Q.A_M, Q.A_I))]


@claim("eq:asym",
       r"a_i^N=\min\{1,\beta H_i/k_i\},\qquad a_i^{o}=\min\{1,H_i/k_i\},\qquad a_i^{o}-a_i^N=\frac{(1-\beta)H_i}{k_i}")
def _(Q: Params):
    out = []
    for i in range(5):
        an, ao, g = lit_asym(i, Q)
        out.append((an, th.p4_audit_N(Q.shares[i], Q.kfleet[i], Q.beta4, Q.D4, Q.q04)))
        out.append((ao, th.p4_audit_opt(Q.shares[i], Q.kfleet[i], Q.D4, Q.q04)))
        if th.p4_audit_opt(Q.shares[i], Q.kfleet[i], Q.D4, Q.q04) < 1.0:
            out.append((g, th.p4_gap(Q.shares[i], Q.kfleet[i], Q.beta4, Q.D4, Q.q04)))
    return out


@claim("eq:kkt",
       r"e_i^{\star}=\max\Big\{0,\frac{1}{\gamma}\ln\frac{x_i}{\mu}\Big\},\qquad p_i^{\star}=\max\Big\{0,1-\frac{\mu}{x_i}\Big\}")
def _(Q: Params):
    H = [Q.D4 * Q.q04 * s for s in Q.shares]
    xs = [th.p4b_x(h, k, Q.S4, Q.gamma) for h, k in zip(H, Q.kfleet)]
    mu = th.p4b_mu(xs, Q.gamma, Q.B4)
    out = []
    for x in xs:
        e, p = lit_kkt(x, mu, Q)
        out.append((e, th.p4b_effort(x, mu, Q.gamma)))
        out.append((p, th.p4b_p(x, mu)))
    return out


@claim("eq:mu",
       r"\mu=\Big(\prod_{i\in\mathcal A}x_i\Big)^{1/|\mathcal A|}e^{-\gamma B/|\mathcal A|}")
def _(Q: Params):
    H = [Q.D4 * Q.q04 * s for s in Q.shares]
    xs = [th.p4b_x(h, k, Q.S4, Q.gamma) for h, k in zip(H, Q.kfleet)]
    mu = th.p4b_mu(xs, Q.gamma, Q.B4)
    active = [x for x in xs if x > mu]
    return [(lit_mu(active, Q), mu)]


@claim("eq:gapfive", r"W-C=-G+q\big[\theta(S+G)-\alpha F\big]")
def _(Q: Params):
    G = (Q.c5 - Q.cw) - Q.beta5 * Q.D5 * (Q.qL - Q.qH)
    return [(lit_gap5(Q), th.p5_gap(0.0, Q.c5, Q.cw, Q.beta5, Q.D5, Q.qH, Q.qL,
                                     Q.theta, Q.alpha, Q.S5, Q.F5)),
            (lit_gap5(Q) + 0.3 * (Q.theta * (Q.S5 + G) - Q.alpha * Q.F5),
             th.p5_gap(0.3, Q.c5, Q.cw, Q.beta5, Q.D5, Q.qH, Q.qL, Q.theta, Q.alpha,
                       Q.S5, Q.F5))]


@claim("eq:qstar", r"q\ge q^{\star}=\frac{G}{\theta(S+G)-\alpha F}")
def _(Q: Params):
    return [(lit_qstar(Q), th.p5_qstar(Q.c5, Q.cw, Q.beta5, Q.D5, Q.qH, Q.qL, Q.theta,
                                       Q.alpha, Q.S5, Q.F5))]


@claim("eq:Jfive",
       r"J(q,x)=qA+Dq_L-x\Delta D-q(1-x)\theta\Delta D+xq\alpha C_F")
def _(Q: Params):
    return [(lit_J5(0.2, 0.6, Q), th.p5_J_mixed(0.2, 0.6, Q.A5, Q.D5, Q.qH, Q.qL,
                                                Q.theta, Q.alpha, Q.CF)),
            (lit_J5(0.5, 0.3, Q), th.p5_J_mixed(0.5, 0.3, Q.A5, Q.D5, Q.qH, Q.qL,
                                                Q.theta, Q.alpha, Q.CF))]


@claim("eq:xstar", r"x^{\star}=\frac{\theta\Delta D-A}{\theta\Delta D+\alpha C_F}")
def _(Q: Params):
    return [(lit_xstar(Q), th.p5_xstar(Q.theta, Q.D5, Q.qH, Q.qL, Q.A5, Q.alpha, Q.CF))]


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

"""Statement-level checks of the display formulas printed in paper/main.tex (Study 27).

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
    BASE, rho1=0.002, delta1=1e-4, epsTot1=2.0, u1=15.0, alpha1=0.4, w1=0.8,
    N2=50000, piV2=0.01, epsTot2=2.5, Rstar2=0.02, tau2=0.01,
    L3=150.0, a1_3=6.0, s1_3=0.25, a2_3=18.0, s2_3=0.55, a3_3=32.0, s3_3=0.85,
    L4=1200.0, gamma4=0.4, B4=25.0,
    p5=0.12, L5=300.0, W5=80.0, k5=6.0, ell5=30.0, delta5=0.1, kappa5=0.8, h5=3.0)
ALT2 = replace(
    BASE, rho1=0.0005, delta1=5e-3, epsTot1=6.0, u1=8.0, alpha1=0.8, w1=2.0,
    N2=200000, piV2=0.002, epsTot2=3.0, Rstar2=0.005, tau2=0.005,
    L3=80.0, a1_3=10.0, s1_3=0.35, a2_3=26.0, s2_3=0.70, a3_3=46.0, s3_3=0.92,
    L4=800.0, gamma4=0.6, B4=15.0,
    p5=0.05, L5=150.0, W5=45.0, k5=3.0, ell5=12.0, delta5=0.12, kappa5=0.4, h5=6.0)
POINTS = [BASE, ALT1, ALT2]
TOL = 1e-8

SNIP: Dict[str, str] = {
    'eq:p1epsn': r'\varepsilon(n)=n\rho+2\sqrt{n\rho c},\qquad c=\ln(1/\delta),',
    'eq:p1nmax': r'n_{\max}=\Big\lfloor\frac{\big(\sqrt{\varepsilon_{\rm tot}+c}-\sqrt{c}\big)^2}{\rho}\Big\rfloor'
                 r'\quad\text{queries, against}\quad'
                 r'n_{\rm simple}=\Big\lfloor\frac{\varepsilon_{\rm tot}}{\rho+2\sqrt{\rho c}}\Big\rfloor',
    'eq:p1w': r'W(\varepsilon)=u\big(1-e^{-\alpha\varepsilon}\big)-w\big(e^{\varepsilon}-1\big)',
    'eq:p1epsstar': r'\varepsilon^{\star}=\max\Big\{0,\frac{\ln(u\alpha/w)}{1+\alpha}\Big\},\qquad'
                    r'\varepsilon_o=\min\{\varepsilon^{\star},\varepsilon_{\rm tot}\},\qquad'
                    r'n^{\star}=n_{\max}(\varepsilon_o),',
    'eq:p1tail': r'\Pr(L_n>\varepsilon(n))=\bar\Phi\!\Big(\frac{\varepsilon(n)+n\rho}{\sqrt{2n\rho}}\Big)\le\delta,',
    'eq:p2err': r'E_g(\varepsilon_g)=\frac{1}{N_g\varepsilon_g},\qquad N_V=\pi N,\ N_M=(1-\pi)N,\qquad'
                r'\varepsilon_M+\varepsilon_V\le\varepsilon_{\rm tot}.',
    'eq:p2risk': r'R_g(\varepsilon)=\frac{e^{\varepsilon}}{N_g-1+e^{\varepsilon}},\qquad'
                 r'\varepsilon_g^{\rm safe}=\ln\frac{R^{\star}(N_g-1)}{1-R^{\star}}.',
    'eq:p2ratio': r'\frac{E_V}{E_M}=\frac{1-\pi}{\pi},\qquad'
                  r'E_V-E_M=\frac{2(1-2\pi)}{N\pi(1-\pi)\varepsilon_{\rm tot}}>0\quad(\pi<1/2).',
    'eq:p2split': r'\varepsilon_V^{\star}=\frac{\varepsilon_{\rm tot}}{1+\big(\frac{\pi}{1-\pi}\big)^{2/3}},'
                  r'\qquad \varepsilon_M^{\star}=\varepsilon_{\rm tot}-\varepsilon_V^{\star},',
    'eq:p2crit': r'\varepsilon_{\rm tot}>\varepsilon_{\rm tot}^{\rm crit}:=\varepsilon_V^{\rm safe}\Big(1+\big(\tfrac{\pi}{1-\pi}\big)^{2/3}\Big),'
                 r'\qquad\text{equivalently}\qquad'
                 r'N_V<N_V^{\rm crit}:=1+\frac{1-R^{\star}}{R^{\star}}e^{\varepsilon_V^{\star}},',
    'eq:p2floor': r'\varepsilon_{\rm min}=\frac{1}{N\tau}\Big(\frac{1}{1-\pi}+\frac{1}{\pi}\Big),\qquad'
                  r'\frac{\varepsilon_V^{\rm floor}}{\varepsilon_{\rm min}}=1-\pi,',
    'eq:p2adapt': r'\varepsilon_V^{\rm ad}=\min\{\varepsilon_V^{\rm safe},\ \max(\varepsilon_V^{\star},\varepsilon_V^{\rm floor})\},\qquad'
                  r'\varepsilon_M^{\rm ad}=\varepsilon_{\rm tot}-\varepsilon_V^{\rm ad}.',
    'eq:p3cost': r'C_i(r)=a_i+(1-s_i)Lr,\qquad (a_0,s_0)=(0,0),\qquad 0<s_1<s_2<s_3\le1,',
    'eq:p3thr': r'\rho_1=\frac{a_1}{s_1},\quad \rho_2=\frac{a_2-a_1}{s_2-s_1},\quad'
                r'\rho_3=\frac{a_3-a_2}{s_3-s_2},\qquad r_{ij}=\frac{a_j-a_i}{(s_j-s_i)L}\ (i<j).',
    'eq:p3env': r'&\text{global DP:} && \max\{r_{01},0\}<\min\{r_{12},r_{13},1\},\\' 
                 r'&\text{group-adaptive:} && \max\{r_{12},r_{02},0\}<\min\{r_{23},1\},\\' 
                 r'&\text{gate:} && \max\{r_{03},r_{13},r_{23},0\}<1,',
    'eq:p3pop': r'C_{\rm pop}=\sum_k\Big[a_k(h_{k+1}-h_k)+\frac{b_k}{2}\big(h_{k+1}^2-h_k^2\big)\Big],\qquad'
                r'b_k=(1-s_k)L.',
    'eq:p4kkt': r'\varepsilon_i^{\star}=\min\Big\{\bar c_i,\ \max\Big\{0,\ \frac{1}{\gamma}\ln\frac{x_i}{\mu}\Big\}\Big\},\qquad'
                r'\sum_i\varepsilon_i^{\star}=B,',
    'eq:p4mu': r'\mu=\Big(\prod_{i\in\mathcal A}x_i\Big)^{1/|\mathcal A|}e^{-\gamma B/|\mathcal A|},\qquad'
               r'R_{\rm wf}=\sum_{i\in\mathcal A}\frac{\mu}{\gamma}+\sum_{i\notin\mathcal A}H_i.',
    'eq:p5cost': r'J(\alpha)=p\big(1-\theta(\alpha)\big)L+(1-p)\alpha W+k,\qquad\theta(\alpha)=\min\{1,\alpha/\delta\},',
    'eq:p5dmax': r'\delta<\delta_{\max}(k):=\frac{pL-k}{(1-p)W}\qquad\text{and}\qquad k<pL,',
    'eq:p5freq': r'J(f)=kf+(1-p)f\delta W+\frac{p\ell}{f},\qquad'
                 r'f^{\star}=\sqrt{\frac{p\ell}{k+(1-p)W\delta}},',
    'eq:p5dsw': r'\delta<\delta_{\rm sw}:=\frac{pL^2/(4\ell)-k}{(1-p)W}.',
    'eq:p5q': r'q^{\star}=\frac{1}{\kappa}\ln\frac{\kappa(1-p)W}{h}\quad\big(\kappa(1-p)W>h\big),\qquad'
              r'H_{\min}=k+\frac{h}{\kappa}\big(1+\ln y\big),\ y:=\frac{\kappa(1-p)W}{h}.',
    'eq:p5bel': r'\delta_{\max}^b(\rho)=\frac{\rho pL-k}{(1-\rho p)W}.',
    'eq:p5over': r'J_{\rm over}=p\Big(1-\min\Big\{1,\frac{\delta_c}{\delta_t}\Big\}\Big)L+(1-p)\delta_c W+k.',
}

CLAIMS: List[Tuple[str, Callable]] = []


def claim(label: str):
    def deco(fn):
        CLAIMS.append((label, fn))
        return fn
    return deco


def _norm(s: str) -> str:
    return re.sub(r"\s+", "", s)


@claim("eq:p1epsn")
def _(Q: Params):
    c = math.log(1.0 / Q.delta1)
    n = 12.0
    return [(n * Q.rho1 + 2.0 * math.sqrt(n * Q.rho1 * c), th.p1_eps_n(Q.rho1, Q.delta1, n))]


@claim("eq:p1nmax")
def _(Q: Params):
    c = math.log(1.0 / Q.delta1)
    n1 = (math.sqrt(Q.epsTot1 + c) - math.sqrt(c)) ** 2 / Q.rho1
    n2 = Q.epsTot1 / (Q.rho1 + 2.0 * math.sqrt(Q.rho1 * c))
    return [(n1, th.p1_n_cont(Q.epsTot1, Q.rho1, Q.delta1)),
            (n2, Q.epsTot1 / th.p1_eps_query(Q.rho1, Q.delta1))]


@claim("eq:p1w")
def _(Q: Params):
    e = 0.6
    return [(Q.u1 * (1.0 - math.exp(-Q.alpha1 * e)) - Q.w1 * (math.exp(e) - 1.0),
             th.p1_net(e, Q.u1, Q.alpha1, Q.w1))]


@claim("eq:p1epsstar")
def _(Q: Params):
    lit = max(0.0, math.log(Q.u1 * Q.alpha1 / Q.w1) / (1.0 + Q.alpha1))
    return [(lit, th.p1_eps_star(Q.u1, Q.alpha1, Q.w1)),
            (min(lit, Q.epsTot1), th.p1_eps_opt(Q.epsTot1, Q.u1, Q.alpha1, Q.w1))]


@claim("eq:p1tail")
def _(Q: Params):
    n = 30.0
    en = th.p1_eps_n(Q.rho1, Q.delta1, n)
    z = (en + n * Q.rho1) / math.sqrt(2.0 * n * Q.rho1)
    lit = 0.5 * math.erfc(z / math.sqrt(2.0))
    return [(lit, th.p1_tail(n, Q.rho1, Q.delta1, en))]


@claim("eq:p2err")
def _(Q: Params):
    NV, NM = Q.piV2 * Q.N2, (1.0 - Q.piV2) * Q.N2
    e = 1.3
    return [(1.0 / (NV * e), th.p2_err(NV, e)), (1.0 / (NM * e), th.p2_err(NM, e))]


@claim("eq:p2risk")
def _(Q: Params):
    NV = Q.piV2 * Q.N2
    e = 1.2
    lit = math.exp(e) / (NV - 1.0 + math.exp(e))
    lit_s = math.log(Q.Rstar2 * (NV - 1.0) / (1.0 - Q.Rstar2))
    return [(lit, th.p2_risk(NV, e)), (lit_s, th.p2_eps_safe(NV, Q.Rstar2))]


@claim("eq:p2ratio")
def _(Q: Params):
    ratio = (1.0 - Q.piV2) / Q.piV2
    gap = 2.0 * (1.0 - 2.0 * Q.piV2) / (Q.N2 * Q.piV2 * (1.0 - Q.piV2) * Q.epsTot2)
    NV, NM = Q.piV2 * Q.N2, (1.0 - Q.piV2) * Q.N2
    return [(ratio, th.p2_err(NV, Q.epsTot2 / 2) / th.p2_err(NM, Q.epsTot2 / 2)),
            (gap, th.p2_gap_common(Q.N2, Q.piV2, Q.epsTot2))]


@claim("eq:p2split")
def _(Q: Params):
    r = (Q.piV2 / (1.0 - Q.piV2)) ** (2.0 / 3.0)
    lit = Q.epsTot2 / (1.0 + r)
    return [(lit, th.p2_eps_star_V(Q.piV2, Q.epsTot2)),
            (Q.epsTot2 - lit, th.p2_eps_star_M(Q.piV2, Q.epsTot2))]


@claim("eq:p2crit")
def _(Q: Params):
    NV = Q.piV2 * Q.N2
    e_safe = math.log(Q.Rstar2 * (NV - 1.0) / (1.0 - Q.Rstar2))
    r = (Q.piV2 / (1.0 - Q.piV2)) ** (2.0 / 3.0)
    lit_c = e_safe * (1.0 + r)
    eV = Q.epsTot2 / (1.0 + r)
    lit_n = 1.0 + (1.0 - Q.Rstar2) / Q.Rstar2 * math.exp(eV)
    return [(lit_c, th.p2_eps_tot_crit(Q.piV2, Q.N2, Q.Rstar2)),
            (lit_n, th.p2_NV_crit(Q.piV2, Q.N2, Q.epsTot2, Q.Rstar2))]


@claim("eq:p2floor")
def _(Q: Params):
    lit = 1.0 / (Q.N2 * Q.tau2) * (1.0 / (1.0 - Q.piV2) + 1.0 / Q.piV2)
    NV = Q.piV2 * Q.N2
    return [(lit, th.p2_eps_min(Q.N2, Q.piV2, Q.tau2)),
            ((1.0 / (NV * Q.tau2)) / lit, th.p2_rho_min(Q.piV2))]


@claim("eq:p2adapt")
def _(Q: Params):
    NV = Q.piV2 * Q.N2
    e_safe = math.log(Q.Rstar2 * (NV - 1.0) / (1.0 - Q.Rstar2))
    e_star = Q.epsTot2 / (1.0 + (Q.piV2 / (1.0 - Q.piV2)) ** (2.0 / 3.0))
    e_floor = 1.0 / (NV * Q.tau2)
    lit = min(e_safe, max(e_star, e_floor))
    return [(lit, th.p2_eps_V_adaptive(Q.N2, Q.piV2, Q.epsTot2, Q.Rstar2, Q.tau2)),
            (Q.epsTot2 - lit, Q.epsTot2 - th.p2_eps_V_adaptive(Q.N2, Q.piV2, Q.epsTot2, Q.Rstar2, Q.tau2))]


@claim("eq:p3cost")
def _(Q: Params):
    r = 0.5
    lit = Q.a2_3 + (1.0 - Q.s2_3) * Q.L3 * r
    return [(lit, th.p3_costs(Q.L3, (0.0, Q.a1_3, Q.a2_3, Q.a3_3), (0.0, Q.s1_3, Q.s2_3, Q.s3_3), r)[2])]


@claim("eq:p3thr")
def _(Q: Params):
    t = th.p3_thresholds(Q.L3, Q.a1_3, Q.s1_3, Q.a2_3, Q.s2_3, Q.a3_3, Q.s3_3)
    return [(Q.a1_3 / Q.s1_3, t["rho1"]),
            ((Q.a2_3 - Q.a1_3) / (Q.s2_3 - Q.s1_3), t["rho2"]),
            ((Q.a3_3 - Q.a2_3) / (Q.s3_3 - Q.s2_3), t["rho3"]),
            ((Q.a2_3 - Q.a1_3) / ((Q.s2_3 - Q.s1_3) * Q.L3), t["r12"])]


@claim("eq:p3env")
def _(Q: Params):
    # audit m1: the three max--min envelope inequalities re-evaluated at three points.
    # Left sides transcribe the printed equation; right sides are the interval widths
    # and flags stored by p3_envelope_conditions.
    ec = th.p3_envelope_conditions(Q.L3, Q.a1_3, Q.s1_3, Q.a2_3, Q.s2_3, Q.a3_3, Q.s3_3)
    r01, r12, r23 = ec["r01"], ec["r12"], ec["r23"]
    r02, r13, r03 = ec["r02"], ec["r13"], ec["r03"]
    lo1, hi1 = max(r01, 0.0), min(r12, r13, 1.0)
    lo2, hi2 = max(r12, r02, 0.0), min(r23, 1.0)
    lo3, hi3 = max(r03, r13, r23, 0.0), 1.0
    return [(hi1 - lo1, ec["hi1"] - ec["lo1"]),
            (hi2 - lo2, ec["hi2"] - ec["lo2"]),
            (hi3 - lo3, ec["hi3"] - ec["lo3"]),
            (float(lo1 < hi1), float(ec["instrument1_on_envelope"])),
            (float(lo2 < hi2), float(ec["instrument2_on_envelope"])),
            (float(lo3 < hi3), float(ec["instrument3_on_envelope"]))]


@claim("eq:p3pop")
def _(Q: Params):
    lad = th.p3_ladder(Q.L3, Q.a1_3, Q.s1_3, Q.a2_3, Q.s2_3, Q.a3_3, Q.s3_3)
    a = (0.0, Q.a1_3, Q.a2_3, Q.a3_3)
    s = (0.0, Q.s1_3, Q.s2_3, Q.s3_3)
    tot = 0.0
    for lo, hi, k in lad["bounds"]:
        b = (1.0 - s[k]) * Q.L3
        tot += a[k] * (hi - lo) + 0.5 * b * (hi * hi - lo * lo)
    return [(tot, lad["pop_cost"])]


@claim("eq:p4kkt")
def _(Q: Params):
    H = th.p4_harm(Q.L4, Q.n, Q.p, Q.v)
    x = th.p4_x(H, Q.gamma4)
    wf = th.p4_waterfill_capped(x, Q.gamma4, Q.B4, Q.cap)
    lit = sum(min(Q.cap[i], max(0.0, math.log(x[i] / wf["mu"]) / Q.gamma4)) for i in range(5))
    return [(lit, sum(wf["eps"])), (sum(wf["eps"]), Q.B4)]


@claim("eq:p4mu")
def _(Q: Params):
    H = th.p4_harm(Q.L4, Q.n, Q.p, Q.v)
    x = th.p4_x(H, Q.gamma4)
    wf = th.p4_waterfill_capped(x, Q.gamma4, Q.B4, (100.0,) * 5)
    A = wf["active"]
    mu = math.exp(sum(math.log(x[i]) for i in A) / len(A) - Q.gamma4 * Q.B4 / len(A))
    R = sum(mu / Q.gamma4 for _ in A) + sum(H[i] for i in range(5) if i not in A)
    return [(mu, wf["mu"]), (R, th.p4_residual_total(H, Q.gamma4, wf["eps"]))]


@claim("eq:p5cost")
def _(Q: Params):
    a = 0.5 * Q.delta5
    th_ = min(1.0, a / Q.delta5)
    lit = Q.p5 * (1.0 - th_) * Q.L5 + (1.0 - Q.p5) * a * Q.W5 + Q.k5
    return [(lit, th.p5_cost(a, Q.p5, Q.L5, Q.W5, Q.k5, Q.delta5))]


@claim("eq:p5dmax")
def _(Q: Params):
    return [((Q.p5 * Q.L5 - Q.k5) / ((1.0 - Q.p5) * Q.W5),
             th.p5_delta_max(Q.p5, Q.L5, Q.W5, Q.k5))]


@claim("eq:p5freq")
def _(Q: Params):
    f = 0.7
    lit = Q.k5 * f + (1.0 - Q.p5) * f * Q.delta5 * Q.W5 + Q.p5 * Q.ell5 / f
    litf = math.sqrt(Q.p5 * Q.ell5 / (Q.k5 + (1.0 - Q.p5) * Q.W5 * Q.delta5))
    return [(lit, th.p5_cost_freq(f, Q.p5, Q.ell5, Q.k5, Q.W5, Q.delta5)),
            (litf, th.p5_f_star(Q.p5, Q.ell5, Q.k5, Q.W5, Q.delta5))]


@claim("eq:p5dsw")
def _(Q: Params):
    return [((Q.p5 * Q.L5 ** 2 / (4.0 * Q.ell5) - Q.k5) / ((1.0 - Q.p5) * Q.W5),
             th.p5_delta_sw(Q.p5, Q.L5, Q.ell5, Q.W5, Q.k5))]


@claim("eq:p5q")
def _(Q: Params):
    y = Q.kappa5 * (1.0 - Q.p5) * Q.W5 / Q.h5
    if y <= 1.0:
        return [(0.0, th.p5_q_star(Q.h5, Q.kappa5, Q.W5, Q.p5)),
                (Q.k5 + (1.0 - Q.p5) * Q.W5, th.p5_H_min(Q.k5, Q.h5, Q.W5, Q.p5, Q.kappa5))]
    litq = math.log(y) / Q.kappa5
    litH = Q.k5 + Q.h5 / Q.kappa5 * (1.0 + math.log(y))
    return [(litq, th.p5_q_star(Q.h5, Q.kappa5, Q.W5, Q.p5)),
            (litH, th.p5_H_min(Q.k5, Q.h5, Q.W5, Q.p5, Q.kappa5))]


@claim("eq:p5bel")
def _(Q: Params):
    rho = 0.6
    return [((rho * Q.p5 * Q.L5 - Q.k5) / ((1.0 - rho * Q.p5) * Q.W5),
             th.p5_delta_max_bel(Q.p5, Q.L5, Q.W5, Q.k5, rho))]


@claim("eq:p5over")
def _(Q: Params):
    dc, dt = Q.delta_claim5, Q.delta_true5
    lit = Q.p5 * (1.0 - min(1.0, dc / dt)) * Q.L5 + (1.0 - Q.p5) * dc * Q.W5 + Q.k5
    return [(lit, th.p5_overconf(Q.p5, Q.L5, Q.W5, Q.k5, dc, dt)["cost"])]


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

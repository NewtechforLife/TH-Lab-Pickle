"""Statement-level checks of the display formulas printed in paper/main.tex (Study 23).

Each claim pairs a LaTeX snippet that must occur in the manuscript (whitespace-normalised)
with a literal transcription of the formula as printed and a route that evaluates it
against src/theory.py at three parameter points (baseline and two alternatives).  The two
alternative points are chosen so that every displayed closed form is in its interior
regime (t* < s so the attack intensity is positive; d + phi < 1 so the menu threshold
L_WC exists; the false-accusation cap binds and all tier thresholds lie in (0, s) for
the binding-cap closed form).
"""

from __future__ import annotations

import math
import re
from dataclasses import replace
from typing import Callable, Dict, List, Tuple

import theory as th
from theory import Params

BASE = th.P
ALT1 = replace(BASE, s=2.6, pi=0.08, C_A=250.0, C_M=900.0, theta=0.6, V=120.0, c_a=150.0,
               d=0.70, alpha=0.02, sigma=0.03, phi=0.08, v=0.85,
               s0=1.5, t=1.0, rho=0.8, p=1.5, c_q=180.0, H=2500.0, D_max=600.0,
               d4=0.70, alpha4=0.02, C_F=250.0, c_W=0.4, v4=0.80, C_E=120.0, c_C=1.5, phi4=0.08,
               L=1200.0, s4=2.8, b=1.2, C_A4=260.0, A_cap=0.07,
               a=0.40, pi5=0.08, phi5=0.08, L5=1200.0, C_E5=120.0, c_v=1.5, qbar=0.4, eps=0.04)
ALT2 = replace(BASE, s=2.2, pi=0.12, C_A=180.0, C_M=1200.0, theta=0.4, V=80.0, c_a=100.0,
               d=0.85, alpha=0.005, sigma=0.01, phi=0.03, v=0.92,
               s0=1.3, t=1.0, rho=1.2, p=2.5, c_q=300.0, H=1800.0, D_max=600.0,
               d4=0.85, alpha4=0.005, C_F=150.0, c_W=0.6, v4=0.70, C_E=80.0, c_C=2.5, phi4=0.05,
               L=800.0, s4=2.4, b=0.9, C_A4=150.0, A_cap=0.07,
               a=0.60, pi5=0.03, phi5=0.03, L5=800.0, C_E5=80.0, c_v=0.8, qbar=0.6, eps=0.06)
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
def lit_fpr(t: float) -> float:
    return 0.5 * math.erfc(t / math.sqrt(2.0))


def lit_miss(t: float, s: float) -> float:
    return 0.5 * math.erfc((s - t) / math.sqrt(2.0))


def lit_threshold(Q: Params) -> float:
    return Q.s / 2.0 + (1.0 / Q.s) * math.log((1.0 - Q.pi) * Q.C_A / (Q.pi * Q.C_M))


def lit_xmin(Q: Params) -> float:
    return (1.0 / Q.theta) * math.log(Q.s / lit_threshold(Q))


def lit_ccrit(Q: Params) -> float:
    return Q.V * Q.theta / math.log(Q.s / lit_threshold(Q))


def lit_f(Q: Params) -> float:
    return Q.alpha + (1.0 - Q.alpha) * Q.sigma


def lit_q(Q: Params) -> float:
    return Q.pi * Q.d / (Q.pi * Q.d + (1.0 - Q.pi) * lit_f(Q))


def lit_pic(Q: Params) -> float:
    return lit_f(Q) / (Q.d + lit_f(Q))


def lit_sigmac(Q: Params) -> float:
    return (Q.pi * Q.d / (1.0 - Q.pi) - Q.alpha) / (1.0 - Q.alpha)


def lit_r(Q: Params) -> float:
    return (1.0 - Q.pi) * (1.0 - lit_f(Q)) / ((1.0 - Q.pi) * (1.0 - lit_f(Q)) + Q.pi * (1.0 - Q.d))


def lit_qcred(Q: Params) -> float:
    return Q.pi * Q.phi / (Q.pi * Q.phi + (1.0 - Q.pi) * Q.v)


def lit_piccred(Q: Params) -> float:
    return Q.v / (Q.v + Q.phi)


def lit_survival(beta: float, Q: Params) -> float:
    bm = Q.t / Q.s0
    return 1.0 - (bm / beta) ** Q.rho


def lit_cost3(beta: float, Q: Params) -> float:
    bm = Q.t / Q.s0
    return Q.H * (bm / beta) ** Q.rho + Q.c_q * beta ** Q.p


def lit_betastar(Q: Params) -> float:
    bm = Q.t / Q.s0
    return (Q.rho * Q.H * bm ** Q.rho / (Q.p * Q.c_q)) ** (1.0 / (Q.p + Q.rho))


def lit_missstar(Q: Params) -> float:
    bm = Q.t / Q.s0
    return (Q.p * Q.c_q * bm ** Q.p / (Q.rho * Q.H)) ** (Q.rho / (Q.p + Q.rho))


def lit_betaq(Q: Params) -> float:
    return (Q.D_max / Q.c_q) ** (1.0 / Q.p)


def lit_kW(Q: Params) -> float:
    return (1.0 - Q.pi) * Q.alpha4 * Q.C_F + Q.c_W


def lit_kC(Q: Params) -> float:
    return (1.0 - Q.pi) * (1.0 - Q.v4) * Q.C_E + Q.c_C


def lit_J(Q: Params, pol: str) -> float:
    if pol == "N":
        return Q.pi * Q.L
    if pol == "W":
        return Q.pi * Q.L * (1.0 - Q.d4) + (1.0 - Q.pi) * Q.alpha4 * Q.C_F + Q.c_W
    return Q.pi * Q.L * Q.phi4 + (1.0 - Q.pi) * (1.0 - Q.v4) * Q.C_E + Q.c_C


def lit_LNW(Q: Params) -> float:
    return lit_kW(Q) / (Q.pi * Q.d4)


def lit_LNC(Q: Params) -> float:
    return lit_kC(Q) / (Q.pi * (1.0 - Q.phi4))


def lit_LWC(Q: Params) -> float:
    return (lit_kC(Q) - lit_kW(Q)) / (Q.pi * (1.0 - Q.d4 - Q.phi4))


def lit_consistent(Q: Params) -> float:
    return 1.0 if lit_kW(Q) * (1.0 - Q.phi4) < Q.d4 * lit_kC(Q) else 0.0


def lit_t0(i: int, Q: Params) -> float:
    return Q.s4 / 2.0 + (Q.b / 2.0) * math.log(Q.C_A4 * (1.0 - Q.pi4[i]) / (Q.H4[i] * Q.pi4[i]))


def lit_Z(Q: Params) -> float:
    return sum(w * math.sqrt((1.0 - p) * h * p / Q.C_A4)
               for w, p, h in zip(Q.w, Q.pi4, Q.H4))


def lit_S0(Q: Params) -> float:
    return 0.5 * math.exp(-Q.s4 / (2.0 * Q.b)) * lit_Z(Q)


def lit_shift(Q: Params) -> float:
    return max(0.0, Q.b * math.log(lit_S0(Q) / Q.A_cap))


def lit_K(Q: Params) -> float:
    return sum(w * math.sqrt((1.0 - p) * h * p) for w, p, h in zip(Q.w, Q.pi4, Q.H4))


def lit_tbind(i: int, Q: Params) -> float:
    return Q.b * math.log((lit_K(Q) / (2.0 * Q.A_cap))
                          * math.sqrt((1.0 - Q.pi4[i]) / (Q.H4[i] * Q.pi4[i])))


def lit_lap_alpha(t: float, Q: Params) -> float:
    return 0.5 * math.exp(-t / Q.b)


def lit_lap_beta(t: float, Q: Params) -> float:
    return 0.5 * math.exp(-(Q.s4 - t) / Q.b)


def lit_qu(Q: Params) -> float:
    return Q.pi5 * (1.0 - Q.phi5) / (Q.pi5 * (1.0 - Q.phi5) + (1.0 - Q.pi5) * (1.0 - Q.a))


def lit_qs(Q: Params) -> float:
    return (1.0 - Q.pi5) * Q.a / ((1.0 - Q.pi5) * Q.a + Q.pi5 * Q.phi5)


def lit_amin(Q: Params) -> float:
    return 1.0 - ((1.0 - Q.qbar) / Q.qbar) * Q.pi5 * (1.0 - Q.phi5) / (1.0 - Q.pi5)


def lit_abad(Q: Params) -> float:
    return (Q.pi5 * Q.phi5 / (1.0 - Q.pi5)) * ((1.0 - Q.eps) / Q.eps)


def lit_aswitch(Q: Params) -> float:
    return 1.0 - (Q.pi5 * Q.L5 * (1.0 - Q.phi5) - Q.c_v) / ((1.0 - Q.pi5) * Q.C_E5)


TOL = 1e-8


# ---------------------------------------------------------------------------
# claims (snippet must match main.tex after whitespace normalisation)
# ---------------------------------------------------------------------------
@claim("eq:roccurve",
       r"\alpha(t)=\Phi(-t),\qquad \beta(t)=\Phi(t-s)")
def _(Q: Params):
    t = lit_threshold(Q)
    return [(lit_fpr(t), th.p1_fpr(t)), (lit_miss(t, Q.s), th.p1_miss(t, Q.s))]


@claim("eq:threshold",
       r"t^{\star}=\frac{s}{2}+\frac{1}{s}\ln\frac{(1-\pi)C_A}{\pi C_M}")
def _(Q: Params):
    return [(lit_threshold(Q), th.p1_threshold(Q.s, Q.pi, Q.C_A, Q.C_M))]


@claim("eq:xmin", r"x_{\min}=\frac{1}{\theta}\ln\frac{s}{t^{\star}}")
def _(Q: Params):
    return [(lit_xmin(Q), th.p1_x_min(Q.s, lit_threshold(Q), Q.theta))]


@claim("eq:ccrit", r"c_a^{\rm crit}=\frac{V\theta}{\ln(s/t^{\star})}")
def _(Q: Params):
    return [(lit_ccrit(Q), th.p1_crit_cost(Q.s, lit_threshold(Q), Q.theta, Q.V))]


@claim("eq:fq",
       r"f=\alpha+(1-\alpha)\sigma,\qquad q=\frac{\pi d}{\pi d+(1-\pi)f}")
def _(Q: Params):
    return [(lit_f(Q), th.p2_eff_false(Q.alpha, Q.sigma)), (lit_q(Q), th.p2_posterior_wm(Q.pi, Q.d, Q.alpha, Q.sigma))]


@claim("eq:pic", r"\pi_c=\frac{f}{d+f}")
def _(Q: Params):
    return [(lit_pic(Q), th.p2_collapse_prior(Q.d, Q.alpha, Q.sigma))]


@claim("eq:sigmac", r"\sigma_c=\frac{\pi d/(1-\pi)-\alpha}{1-\alpha}")
def _(Q: Params):
    return [(lit_sigmac(Q), th.p2_spoof_threshold(Q.pi, Q.d, Q.alpha))]


@claim("eq:runmarked",
       r"r=\frac{(1-\pi)(1-f)}{(1-\pi)(1-f)+\pi(1-d)}")
def _(Q: Params):
    return [(lit_r(Q), th.p2_posterior_unmarked(Q.pi, Q.d, Q.alpha, Q.sigma))]


@claim("eq:qcred",
       r"q_{\rm cred}=\frac{\pi\phi}{\pi\phi+(1-\pi)v},\qquad \pi_c^{\rm cred}=\frac{v}{v+\phi}")
def _(Q: Params):
    return [(lit_qcred(Q), th.p2_posterior_cred(Q.pi, Q.phi, Q.v)),
            (lit_piccred(Q), th.p2_cred_prior_bound(Q.phi, Q.v))]


@claim("eq:survival",
       r"S(\beta)=1-\left(\frac{\beta_{\min}}{\beta}\right)^{\rho},\qquad \beta_{\min}=\frac{t}{s_0}")
def _(Q: Params):
    bm = Q.t / Q.s0
    bs = lit_betastar(Q)
    return [(bm, th.p3_beta_min(Q.s0, Q.t)),
            (lit_survival(bs * 1.1, Q), th.p3_survival(bs * 1.1, bm, Q.rho))]


@claim("eq:scost",
       r"C(\beta)=H\left(\frac{\beta_{\min}}{\beta}\right)^{\rho}+c_q\beta^{p}")
def _(Q: Params):
    bs = lit_betastar(Q)
    return [(lit_cost3(bs, Q), th.p3_cost(bs, Q.H, Q.c_q, Q.p, Q.t / Q.s0, Q.rho))]


@claim("eq:betastar",
       r"\beta^{\star}=\left[\frac{\rho H\beta_{\min}^{\rho}}{p c_q}\right]^{1/(p+\rho)}")
def _(Q: Params):
    return [(lit_betastar(Q), th.p3_beta_star(Q.H, Q.c_q, Q.p, Q.t / Q.s0, Q.rho))]


@claim("eq:missstar",
       r"M^{\star}=\left(\frac{\beta_{\min}}{\beta^{\star}}\right)^{\rho}=\left[\frac{p c_q\beta_{\min}^{p}}{\rho H}\right]^{\rho/(p+\rho)}")
def _(Q: Params):
    return [(lit_missstar(Q), th.p3_miss_star(Q.H, Q.c_q, Q.p, Q.t / Q.s0, Q.rho))]


@claim("eq:betaq", r"\beta_q=\left(\frac{D_{\max}}{c_q}\right)^{1/p}")
def _(Q: Params):
    return [(lit_betaq(Q), th.p3_quality_ceiling(Q.D_max, Q.c_q, Q.p))]


@claim("eq:menucosts",
       r"J_N=\pi L,\qquad J_W=\pi L(1-d)+(1-\pi)\alpha C_F+c_W,\qquad J_C=\pi L\phi+(1-\pi)(1-v)C_E+c_C")
def _(Q: Params):
    return [(lit_J(Q, "N"), th.p4_cost_none(Q.L, Q.pi)),
            (lit_J(Q, "W"), th.p4_cost_w(Q.L, Q.pi, Q.d4, Q.alpha4, Q.C_F, Q.c_W)),
            (lit_J(Q, "C"), th.p4_cost_c(Q.L, Q.pi, Q.phi4, Q.v4, Q.C_E, Q.c_C))]


@claim("eq:menuthresholds",
       r"L_{NW}=\frac{k_W}{\pi d},\qquad L_{NC}=\frac{k_C}{\pi(1-\phi)},\qquad L_{WC}=\frac{k_C-k_W}{\pi(1-d-\phi)}")
def _(Q: Params):
    return [(lit_LNW(Q), th.p4_L_NW(Q.pi, Q.d4, Q.alpha4, Q.C_F, Q.c_W)),
            (lit_LNC(Q), th.p4_L_NC(Q.pi, Q.phi4, Q.v4, Q.C_E, Q.c_C)),
            (lit_LWC(Q), th.p4_L_WC(Q.pi, Q.d4, Q.phi4, Q.alpha4, Q.C_F, Q.c_W, Q.v4, Q.C_E, Q.c_C))]


@claim("eq:menuconsistency", r"k_W(1-\phi)<dk_C")
def _(Q: Params):
    ok = 1.0 if th.p4_consistent(Q.pi, Q.d4, Q.phi4, Q.alpha4, Q.C_F, Q.c_W, Q.v4, Q.C_E, Q.c_C) else 0.0
    return [(lit_consistent(Q), ok)]


@claim("eq:tierlaplace",
       r"\alpha(t)=\frac{1}{2}e^{-t/b},\qquad \beta(t)=\frac{1}{2}e^{-(s-t)/b}")
def _(Q: Params):
    t0 = lit_t0(0, Q)
    return [(lit_lap_alpha(t0, Q), th.p4b_alpha(t0, Q.b)),
            (lit_lap_beta(t0, Q), th.p4b_beta(t0, Q.s4, Q.b))]


@claim("eq:tiertzero", r"t_i^{0}=\frac{s}{2}+\frac{b}{2}\ln\frac{C_A(1-\pi_i)}{H_i\pi_i}")
def _(Q: Params):
    return [(lit_t0(i, Q), th.p4b_t0(Q.s4, Q.b, Q.C_A4, Q.pi4[i], Q.H4[i])) for i in range(4)]


@claim("eq:tiershift",
       r"t_i^{\star}=t_i^{0}+\frac{b}{2}\ln(1+\lambda),\qquad S_0=\frac{1}{2}e^{-s/(2b)}Z,\qquad Z=\sum_i w_i\sqrt{\frac{(1-\pi_i)H_i\pi_i}{C_A}}")
def _(Q: Params):
    ts = th.p4b_thresholds(Q.s4, Q.b, Q.C_A4, Q.w, Q.pi4, Q.H4, Q.A_cap)
    return [(lit_t0(i, Q) + lit_shift(Q), ts[i]) for i in range(4)] + \
           [(lit_S0(Q), th.p4b_S0(Q.s4, Q.b, th.p4b_Z(Q.w, Q.pi4, Q.H4, Q.C_A4)))]


@claim("eq:tierbind",
       r"t_i^{\star}=b\ln\left[\frac{K}{2A_{\rm cap}}\sqrt{\frac{1-\pi_i}{H_i\pi_i}}\right],\qquad K=\sum_j w_j\sqrt{(1-\pi_j)H_j\pi_j}")
def _(Q: Params):
    ts = th.p4b_thresholds(Q.s4, Q.b, Q.C_A4, Q.w, Q.pi4, Q.H4, Q.A_cap)
    ok = 1.0 if th.p4b_binds(Q.s4, Q.b, th.p4b_Z(Q.w, Q.pi4, Q.H4, Q.C_A4), Q.A_cap) else 0.0
    return [(lit_tbind(i, Q), ts[i]) for i in range(4)] + [(ok, 1.0)]


@claim("eq:qu", r"q_u(a)=\frac{\pi(1-\phi)}{\pi(1-\phi)+(1-\pi)(1-a)}")
def _(Q: Params):
    return [(lit_qu(Q), th.p5_q_unsigned(Q.a, Q.pi5, Q.phi5))]


@claim("eq:qs", r"q_s(a)=\frac{(1-\pi)a}{(1-\pi)a+\pi\phi}")
def _(Q: Params):
    return [(lit_qs(Q), th.p5_q_signed(Q.a, Q.pi5, Q.phi5))]


@claim("eq:amin", r"a_{\min}(\bar q)=1-\frac{1-\bar q}{\bar q}\frac{\pi(1-\phi)}{1-\pi}")
def _(Q: Params):
    return [(lit_amin(Q), th.p5_a_min(Q.qbar, Q.pi5, Q.phi5))]


@claim("eq:abad", r"a_{\rm bad}(\varepsilon)=\frac{\pi\phi}{1-\pi}\frac{1-\varepsilon}{\varepsilon}")
def _(Q: Params):
    return [(lit_abad(Q), th.p5_a_bad(Q.eps, Q.pi5, Q.phi5))]


@claim("eq:aswitch", r"a_{\rm switch}=1-\frac{\pi L(1-\phi)-c_v}{(1-\pi)C_E}")
def _(Q: Params):
    return [(lit_aswitch(Q), th.p5_a_switch(Q.pi5, Q.phi5, Q.L5, Q.C_E5, Q.c_v))]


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

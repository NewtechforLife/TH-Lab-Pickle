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
ALT1 = Params(rho=0.85, alpha=0.50, p_ret=0.55, beta=0.70, c_att=2.0, x0=1.0, gamma=0.85,
              b_br=0.9, sigma=0.45, c_prov=0.8, D_cas=1, H_gen=20, eps_res=0.03,
              lam_ok=2.0, lam_bad=6.0, v_val=2.0, h_harm=8.0, tau_gate=1.0,
              V5=(30.0, 20.0, 10.0), H5=(40.0, 20.0, 10.0), kappa5=1.6, B_leak=5.0)
ALT2 = Params(rho=0.95, alpha=0.60, p_ret=0.45, beta=1.0, c_att=1.5, x0=1.0, gamma=0.70,
              b_br=1.0, sigma=0.30, c_prov=0.3, D_cas=3, H_gen=30, eps_res=0.02,
              lam_ok=1.5, lam_bad=3.0, v_val=1.5, h_harm=4.0, tau_gate=1.0,
              V5=(60.0, 15.0, 25.0), H5=(120.0, 10.0, 8.0), kappa5=2.5, B_leak=20.0)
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
# literal transcriptions
# ---------------------------------------------------------------------------
def lit_salmap_mean(Q: Params, x: float = 1.0) -> float:
    """E[x_{t+1}]/x_t from the printed map for B_t in {0, 1}."""
    one = (1.0 - Q.p_ret) * Q.rho * 1.0 * (1.0 + 0.0) * x
    two = Q.p_ret * Q.rho * (1.0 + Q.beta * Q.alpha) * x
    return one + two


def lit_salmean(Q: Params, t: int) -> float:
    return Q.x0 * (Q.rho * (1.0 + Q.beta * Q.alpha * Q.p_ret)) ** t


def lit_pcrit(Q: Params) -> float:
    return (1.0 - Q.rho) / (Q.rho * Q.alpha * Q.beta)


def lit_ptyp(Q: Params) -> float:
    return -math.log(Q.rho) / math.log(1.0 + Q.beta * Q.alpha)


def lit_lograte(Q: Params) -> float:
    return math.log(Q.rho) + Q.p_ret * math.log(1.0 + Q.beta * Q.alpha)


def lit_disc(Q: Params) -> float:
    g = Q.rho * (1.0 + Q.beta * Q.alpha * Q.p_ret)
    return Q.x0 / (1.0 - Q.gamma * g)


def lit_halflife(Q: Params) -> float:
    g = Q.rho * (1.0 + Q.beta * Q.alpha * Q.p_ret)
    if g >= 1.0:
        return 0.0
    return math.log(2.0) / (-math.log(g))


def lit_betacrit(Q: Params) -> float:
    return (1.0 - Q.rho) / (Q.rho * Q.alpha * Q.p_ret)


def lit_attmap(Q: Params, x: float) -> float:
    return Q.rho * x * (1.0 + Q.beta * Q.alpha * Q.p_ret * x / (x + Q.c_att))


def lit_xsep(Q: Params) -> float:
    return Q.c_att * (1.0 - Q.rho) / (Q.rho * Q.beta * Q.alpha * Q.p_ret - (1.0 - Q.rho))


def lit_casctotal(Q: Params, H: int) -> float:
    x = Q.b_br * Q.sigma
    return sum(x ** d for d in range(1, H + 1))


def lit_cascres(Q: Params, D: int, H: int) -> float:
    x = Q.b_br * Q.sigma
    y = x * Q.c_prov
    s1 = sum(x ** d for d in range(1, H + 1))
    s2 = sum(y ** d for d in range(1, min(D, H) + 1))
    return s1 - s2


def lit_cascresinf(Q: Params, D: int) -> float:
    x = Q.b_br * Q.sigma
    y = x * Q.c_prov
    s1 = x / (1.0 - x)
    s2 = sum(y ** d for d in range(1, D + 1))
    return s1 - s2


def lit_cmin(Q: Params, eps: float) -> float:
    x = Q.b_br * Q.sigma
    return (x - eps * (1.0 - x)) / (x * (1.0 - eps * (1.0 - x)))


def lit_dmin(Q: Params, eps: float) -> int:
    x = Q.b_br * Q.sigma
    return math.ceil(math.log(eps * (1.0 - x)) / math.log(x) - 1.0)


def lit_gate_u(Q: Params, tau: float) -> float:
    return math.exp(-Q.lam_ok * tau)


def lit_gate_l(Q: Params, tau: float) -> float:
    return math.exp(-Q.lam_bad * tau)


def lit_roc_l(Q: Params, u: float) -> float:
    kappa = Q.lam_bad / Q.lam_ok
    return u ** kappa


def lit_tau_opt(Q: Params) -> float:
    kappa = Q.lam_bad / Q.lam_ok
    return max(0.0, math.log(Q.h_harm * kappa / Q.v_val) / (Q.lam_ok * (kappa - 1.0)))


def lit_u_opt(Q: Params) -> float:
    kappa = Q.lam_bad / Q.lam_ok
    if Q.h_harm * kappa > Q.v_val:
        return (Q.v_val / (Q.h_harm * kappa)) ** (1.0 / (kappa - 1.0))
    return 1.0


def lit_l_opt(Q: Params) -> float:
    kappa = Q.lam_bad / Q.lam_ok
    if Q.h_harm * kappa > Q.v_val:
        return (Q.v_val / (Q.h_harm * kappa)) ** (kappa / (kappa - 1.0))
    return 1.0


def lit_cost_opt(Q: Params) -> float:
    kappa = Q.lam_bad / Q.lam_ok
    if Q.h_harm * kappa > Q.v_val:
        u = lit_u_opt(Q)
        return Q.v_val - Q.v_val * u * (1.0 - 1.0 / kappa)
    return Q.h_harm


def lit_front_kkt(Q: Params, eta: float) -> List[float]:
    out = []
    for V, H, k in zip(Q.V5, Q.H5, th.kappas_of(Q)):
        z = V / (eta * H * k)
        out.append(1.0 if z >= 1.0 else z ** (1.0 / (k - 1.0)))
    return out


def lit_front_eta(Q: Params, B: float, I: List[int], C: List[int]) -> float:
    k = th.kappas_of(Q)[0]
    a = [Q.H5[t] * (Q.V5[t] / (k * Q.H5[t])) ** (k / (k - 1.0)) for t in I]
    B_res = B - sum(Q.H5[t] for t in C)
    return (sum(a) / B_res) ** ((k - 1.0) / k)


def lit_front_u_common(Q: Params, eta: float, t: int) -> float:
    k = th.kappas_of(Q)[t]
    return (Q.V5[t] / (k * eta * Q.H5[t])) ** (1.0 / (k - 1.0))


def lit_uniform(Q: Params, B: float) -> float:
    k = th.kappas_of(Q)[0]
    return (B / sum(Q.H5)) ** (1.0 / k) * sum(Q.V5)


TOL = 1e-8


@claim("eq:salmap", r"x_{t+1}=\rho\left(1+\beta\alpha B_t\right)x_t")
def _(Q: Params):
    return [(lit_salmap_mean(Q, x), th.mean_growth(Q.rho, Q.alpha, Q.p_ret, Q.beta) * x)
            for x in (0.5, 1.0, 3.0)]


@claim("eq:salmean", r"\mathbb{E}[x_t]=x_0\left[\rho(1+\beta\alpha p)\right]^{t}")
def _(Q: Params):
    return [(lit_salmean(Q, t), th.salience_mean(Q.x0, t, Q.rho, Q.alpha, Q.p_ret, Q.beta))
            for t in (1, 5, 12)]


@claim("eq:pcrit", r"p_c=\frac{1-\rho}{\rho\alpha\beta}")
def _(Q: Params):
    return [(lit_pcrit(Q), th.p_crit_mean(Q.rho, Q.alpha, Q.beta))]


@claim("eq:ptyp", r"p_c^{\rm typ}=\frac{-\ln\rho}{\ln(1+\beta\alpha)}")
def _(Q: Params):
    return [(lit_ptyp(Q), th.p_crit_typ(Q.rho, Q.alpha, Q.beta))]


@claim("eq:lograte", r"\frac{1}{t}\ln x_t\to\ln\rho+p\ln(1+\beta\alpha)")
def _(Q: Params):
    return [(lit_lograte(Q), th.log_growth_rate(Q.rho, Q.alpha, Q.p_ret, Q.beta))]


@claim("eq:disc", r"\sum_{t=0}^{\infty}\gamma^{t}\mathbb{E}[x_t]=\frac{x_0}{1-\gamma\rho(1+\beta\alpha p)}")
def _(Q: Params):
    return [(lit_disc(Q), th.discounted_exposure(Q.x0, Q.rho, Q.alpha, Q.p_ret, Q.gamma,
                                                  Q.beta, T=None))]


@claim("eq:halflife", r"t_{1/2}=\frac{\ln 2}{-\ln\left[\rho(1+\beta\alpha p)\right]}")
def _(Q: Params):
    # evaluate at p = p_c/2 so that G < 1 at every parameter point
    p = 0.5 * th.p_crit_mean(Q.rho, Q.alpha, Q.beta)
    g = Q.rho * (1.0 + Q.beta * Q.alpha * p)
    a = math.log(2.0) / (-math.log(g))
    return [(a, th.half_life(Q.rho, Q.alpha, p, Q.beta))]


@claim("eq:betacrit", r"\beta_c=\frac{1-\rho}{\rho\alpha p}")
def _(Q: Params):
    return [(lit_betacrit(Q), th.beta_crit_mean(Q.rho, Q.alpha, Q.p_ret))]


@claim("eq:attmap", r"x_{t+1}=\rho x_t\left(1+\beta\alpha p\,\frac{x_t}{x_t+c}\right)")
def _(Q: Params):
    return [(lit_attmap(Q, x), th.att_map(x, Q.rho, Q.alpha, Q.p_ret, Q.c_att, Q.beta))
            for x in (0.2, 1.0, 5.0)]


@claim("eq:xsep", r"x_{\rm sep}=\frac{c(1-\rho)}{\rho\beta\alpha p-(1-\rho)}")
def _(Q: Params):
    return [(lit_xsep(Q), th.x_separatrix(Q.rho, Q.alpha, Q.p_ret, Q.c_att, Q.beta))]


@claim("eq:casctotal", r"T_H(x)=\sum_{d=1}^{H}x^{d}=\frac{x(1-x^{H})}{1-x}")
def _(Q: Params):
    x = Q.b_br * Q.sigma
    return [(lit_casctotal(Q, H), th.cascade_total(x, H)) for H in (5, 12, Q.H_gen)]


@claim("eq:cascres", r"R_H(D,c)=\frac{x(1-x^{H})}{1-x}-\frac{y(1-y^{\min\{D,H\}})}{1-y}")
def _(Q: Params):
    x = Q.b_br * Q.sigma
    out = []
    for D in (0, 1, Q.D_cas):
        out.append((lit_cascres(Q, D, Q.H_gen),
                    th.cascade_residual(x, Q.c_prov, D, Q.H_gen)))
    return out


@claim("eq:cascresinf", r"R_\infty(D,c)=\frac{x}{1-x}-\frac{y(1-y^{D})}{1-y}")
def _(Q: Params):
    x = Q.b_br * Q.sigma
    return [(lit_cascresinf(Q, D), th.cascade_residual_inf(x, Q.c_prov, D))
            for D in (1, 2, 4)]


@claim("eq:cmin", r"c_{\min}(\varepsilon)=\frac{x-\varepsilon(1-x)}{x\left[1-\varepsilon(1-x)\right]}")
def _(Q: Params):
    x = Q.b_br * Q.sigma
    eps = Q.eps_res
    if eps >= x / (1.0 - x):
        return [(0.0, th.c_min_for_eps(x, eps))]
    return [(lit_cmin(Q, eps), th.c_min_for_eps(x, eps))]


@claim("eq:dmin", r"D_{\min}=\left\lceil\frac{\ln[\varepsilon(1-x)]}{\ln x}-1\right\rceil")
def _(Q: Params):
    x = Q.b_br * Q.sigma
    return [(float(lit_dmin(Q, Q.eps_res)), float(th.D_min_for_eps(x, Q.eps_res)))]


@claim("eq:gate", r"u(\tau)=e^{-\lambda_A\tau},\qquad\ell(\tau)=e^{-\lambda_F\tau}")
def _(Q: Params):
    out = []
    for tau in (0.0, 0.4, 1.2):
        out.append((lit_gate_u(Q, tau), th.gate_recall(tau, Q.lam_ok)))
        out.append((lit_gate_l(Q, tau), th.gate_leak(tau, Q.lam_bad)))
    return out


@claim("eq:roc", r"\ell=u^{\kappa},\qquad \kappa=\lambda_F/\lambda_A")
def _(Q: Params):
    out = []
    for tau in (0.2, 0.9, 1.7):
        u = lit_gate_u(Q, tau)
        out.append((lit_roc_l(Q, u),
                    th.leak_from_recall(u, th.roc_kappa(Q.lam_ok, Q.lam_bad))))
        out.append((lit_roc_l(Q, u), lit_gate_l(Q, tau)))
    return out


@claim("eq:tauopt", r"\tau^{\star}=\max\left\{0,\;\frac{\ln(h\kappa/v)}{\lambda_A(\kappa-1)}\right\}")
def _(Q: Params):
    return [(lit_tau_opt(Q), th.gate_tau_opt(Q.v_val, Q.h_harm, Q.lam_ok, Q.lam_bad))]


@claim("eq:uopt", r"u^{\star}=\left(\frac{v}{h\kappa}\right)^{1/(\kappa-1)},\qquad \ell^{\star}=\left(\frac{v}{h\kappa}\right)^{\kappa/(\kappa-1)}")
def _(Q: Params):
    opt = th.gate_opt(Q.v_val, Q.h_harm, Q.lam_ok, Q.lam_bad)
    return [(lit_u_opt(Q), opt["u"]), (lit_l_opt(Q), opt["leak"])]


@claim("eq:costopt", r"C^{\star}=v-vu^{\star}\left(1-\frac{1}{\kappa}\right)")
def _(Q: Params):
    opt = th.gate_opt(Q.v_val, Q.h_harm, Q.lam_ok, Q.lam_bad)
    return [(lit_cost_opt(Q), opt["cost"])]


@claim("eq:frontkkt", r"u_t^{\star}=\min\left\{1,\;\left(\frac{V_t}{\eta H_t\kappa_t}\right)^{1/(\kappa_t-1)}\right\}")
def _(Q: Params):
    sol = th.frontier_solve(Q.B_leak, Q)
    eta = sol["eta"]
    if not math.isfinite(eta) or eta <= 0.0:
        return [(1.0, 1.0)]
    u = lit_front_kkt(Q, eta)
    return [(a, b) for a, b in zip(u, sol["u"])]


@claim("eq:fronteta", r"\eta=\left(\frac{\sum_{t\in I}a_t}{B-\sum_{t\in C}H_t}\right)^{(\kappa-1)/\kappa},\qquad a_t=H_t\left(\frac{V_t}{\kappa H_t}\right)^{\kappa/(\kappa-1)}")
def _(Q: Params):
    sol = th.frontier_solve(Q.B_leak, Q)
    kappas = th.kappas_of(Q)
    if max(kappas) - min(kappas) > 1e-12 or not sol["interior"]:
        return [(0.0, 0.0)]
    return [(lit_front_eta(Q, Q.B_leak, sol["interior"], sol["capped"]), sol["eta"])]


@claim("eq:frontucommon", r"u_t^{\star}=\left(\frac{V_t}{\kappa\eta H_t}\right)^{1/(\kappa-1)}")
def _(Q: Params):
    sol = th.frontier_solve(Q.B_leak, Q)
    out = []
    for t in sol["interior"]:
        out.append((lit_front_u_common(Q, sol["eta"], t), sol["u"][t]))
    if not out:
        out.append((1.0, 1.0))
    return out


@claim("eq:uniform", r"U_{\rm unif}(B)=\left(\frac{B}{\sum_t H_t}\right)^{1/\kappa}\sum_t V_t")
def _(Q: Params):
    return [(lit_uniform(Q, Q.B_leak), th.uniform_solution(Q.B_leak, Q)["utility"])]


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
            # A None or non-numeric pair (e.g. a tampered theory helper) must end as a named
            # FAIL finding, never as a TypeError traceback (independent audit m5).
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
                missing = [(a, b) for a, b in bad if a is None or b is None]
                if missing:
                    fails.append({"label": label,
                                  "detail": "point %d: None value from claim or theory %r"
                                            % (i, missing[:2])})
                else:
                    fails.append({"label": label, "detail": "point %d: %r" % (i, bad[:2])})
                break
    return {"n_claims": n, "n_fail": len(fails), "fails": fails}

"""Statement-level checks of the display formulas printed in paper/main.tex.

Each claim pairs a LaTeX snippet that must occur in the manuscript (whitespace-normalised)
with a literal transcription of the formula as printed and a route that evaluates it
against src/theory.py at three parameter points (baseline and two alternatives).  The two
alternative points are chosen so that every displayed closed form is in its interior
regime (interior personalization, positive uncapped delay, ordered and consistent menu,
positive P5 interior) and the vulnerability multiplier stays inside its stated domain
theta > 0 (indeed theta >= 1 at every point; independent audit m-3).
"""

from __future__ import annotations

import math
import re
from dataclasses import replace
from typing import Callable, Dict, List, Tuple

import theory as th
from theory import Params

BASE = th.P
ALT1 = replace(BASE, L=600.0, p0=0.025, eta=0.06, cf=22.0, ca=70.0,
               A2=4000.0, kappa=0.9, c2=3.0, tau_max=8.0,
               rho=0.08, theta=1.2, p03=0.04, eta_W=0.40, q_C=0.25, q_1=0.75, q_2=0.85,
               tau3=1.5, f_W=0.15, F_D=0.4, c3=0.8, F_P=2.5, A3=2000.0,
               H4=(100.0, 60.0, 30.0, 10.0), kappa4=1.2, B4=3.0,
               A5=4000.0, p05=0.025, alpha5=0.9, mu=0.1, c5=3.0)
ALT2 = replace(BASE, L=450.0, p0=0.015, eta=0.10, cf=20.0, ca=50.0,
               A2=6000.0, kappa=1.5, c2=6.0, tau_max=5.0,
               rho=0.03, theta=1.1, p03=0.06, eta_W=0.30, q_C=0.35, q_1=0.82, q_2=0.88,
               tau3=2.2, f_W=0.25, F_D=0.6, c3=1.2, F_P=4.0, A3=5000.0,
               H4=(140.0, 80.0, 40.0, 15.0), kappa4=0.8, B4=5.0,
               A5=6000.0, p05=0.015, alpha5=0.7, mu=0.3, c5=4.0)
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
def lit_p(z: float, Q: Params) -> float:
    return Q.p0 + Q.eta * z


def lit_profit(z: float, Q: Params) -> float:
    return Q.L * (Q.p0 + Q.eta * z) - Q.cf - 0.5 * Q.ca * z * z


def lit_zstar(Q: Params) -> float:
    return min(1.0, Q.eta * Q.L / Q.ca)


def lit_profitstar(Q: Params) -> float:
    return Q.L * Q.p0 - Q.cf + (Q.eta * Q.L) ** 2 / (2.0 * Q.ca)


def lit_cacrit(Q: Params) -> float:
    return (Q.eta * Q.L) ** 2 / (2.0 * (Q.cf - Q.L * Q.p0))


def lit_coolcost(tau: float, Q: Params) -> float:
    return Q.A2 * Q.p0 * math.exp(-Q.kappa * tau) + Q.c2 * tau


def lit_taustar(Q: Params) -> float:
    return math.log(Q.A2 * Q.p0 * Q.kappa / Q.c2) / Q.kappa


def lit_coststar(Q: Params) -> float:
    return (Q.c2 / Q.kappa) * (1.0 + math.log(Q.A2 * Q.p0 * Q.kappa / Q.c2))


def lit_acool(Q: Params) -> float:
    return Q.c2 / (Q.p0 * Q.kappa)


def lit_frontier(phi: float, Q: Params) -> float:
    return Q.A2 * Q.p0 * math.exp(-(Q.kappa / Q.c2) * phi)


def lit_frontier_slope(phi: float, Q: Params) -> float:
    return -(Q.kappa / Q.c2) * lit_frontier(phi, Q)


def lit_sigmas(Q: Params):
    sW = 1.0 - Q.eta_W
    sD = (1.0 - Q.q_C) * math.exp(-Q.kappa * Q.tau3)
    sP = (1.0 - Q.q_1) * (1.0 - Q.q_2)
    return sW, sD, sP


def lit_frictions(Q: Params):
    fD = Q.F_D + Q.c3 * Q.tau3
    return Q.f_W, fD, Q.F_P


def lit_J(A: float, i: int, Q: Params) -> float:
    sW, sD, sP = lit_sigmas(Q)
    fW, fD, fP = lit_frictions(Q)
    s = (sW, sD, sP)[i]
    f = (fW, fD, fP)[i]
    return Q.rho * Q.theta * Q.p03 * A * s + f


def lit_awd(Q: Params) -> float:
    sW, sD, _ = lit_sigmas(Q)
    fW, fD, _ = lit_frictions(Q)
    return (fD - fW) / (Q.rho * Q.theta * Q.p03 * (sW - sD))


def lit_adp(Q: Params) -> float:
    _, sD, sP = lit_sigmas(Q)
    _, fD, fP = lit_frictions(Q)
    return (fP - fD) / (Q.rho * Q.theta * Q.p03 * (sD - sP))


def lit_awp(Q: Params) -> float:
    sW, _, sP = lit_sigmas(Q)
    fW, _, fP = lit_frictions(Q)
    return (fP - fW) / (Q.rho * Q.theta * Q.p03 * (sW - sP))


def lit_consistent(Q: Params) -> float:
    sW, sD, sP = lit_sigmas(Q)
    fW, fD, fP = lit_frictions(Q)
    return 1.0 if (fD - fW) / (sW - sD) < (fP - fD) / (sD - sP) else 0.0


def lit_waterfill(Q: Params):
    hs = list(Q.H4)
    n = len(hs)
    order = sorted(range(n), key=lambda i: -hs[i])
    for m in range(1, n + 1):
        idx = order[:m]
        S = sum(math.log(hs[i]) for i in idx)
        h_cut = math.exp((S - Q.kappa4 * Q.B4) / m)
        if h_cut <= hs[idx[-1]] + 1e-12 and (m == n or h_cut >= hs[order[m]] - 1e-12):
            x = [math.log(hs[i] / h_cut) / Q.kappa4 if i in set(idx) else 0.0
                 for i in range(n)]
            return h_cut, x
    raise RuntimeError("no active set")


def lit_tierres(Q: Params) -> float:
    h_cut, _ = lit_waterfill(Q)
    return sum(min(h, h_cut) for h in Q.H4)


def lit_runif(Q: Params) -> float:
    n = len(Q.H4)
    return sum(h * math.exp(-Q.kappa4 * Q.B4 / n) for h in Q.H4)


def lit_tierkkt(Q: Params) -> float:
    h_cut, _ = lit_waterfill(Q)
    return -Q.kappa4 * h_cut


def lit_activation(Q: Params):
    hs = sorted(Q.H4, reverse=True)
    out = []
    for m in range(2, len(hs) + 1):
        out.append(sum(math.log(hs[j] / hs[m - 1]) for j in range(m - 1)) / Q.kappa4)
    return out


def lit_hot(tau: float, Q: Params) -> float:
    return Q.mu / (Q.alpha5 + Q.mu) + (Q.alpha5 / (Q.alpha5 + Q.mu)) * math.exp(
        -(Q.alpha5 + Q.mu) * tau)


def lit_retaustar(Q: Params) -> float:
    return math.log(Q.A5 * Q.p05 * Q.alpha5 / Q.c5) / (Q.alpha5 + Q.mu)


def lit_recost(Q: Params) -> float:
    return (Q.A5 * Q.p05 * Q.mu / (Q.alpha5 + Q.mu)
            + Q.c5 / (Q.alpha5 + Q.mu) * (1.0 + math.log(Q.A5 * Q.p05 * Q.alpha5 / Q.c5)))


def lit_rfloor(Q: Params) -> float:
    return Q.mu / (Q.alpha5 + Q.mu)


TOL = 1e-8


# ---------------------------------------------------------------------------
# claims (snippet must match main.tex after whitespace normalisation)
# ---------------------------------------------------------------------------
@claim("eq:attackpay",
       r"p(z)=p_0+\eta z,\qquad \Pi(z)=L\left(p_0+\eta z\right)-c_f-\frac{c_a}{2}z^2")
def _(Q: Params):
    return [(lit_p(z, Q), th.attack_success(z, Q.p0, Q.eta)) for z in (0.0, 0.4, 1.0)] + \
           [(lit_profit(z, Q), th.attack_raw_profit(z, Q.ca, Q.L, Q.p0, Q.eta, Q.cf))
            for z in (0.0, 0.5, 1.0)]


@claim("eq:zstar", r"z^{\star}(c_a)=\min\left\{1,\frac{\eta L}{c_a}\right\}")
def _(Q: Params):
    return [(lit_zstar(Q), th.attack_intensity(Q.ca, Q.eta, Q.L))]


@claim("eq:profitstar", r"\Pi^{\star}(c_a)=Lp_0-c_f+\frac{(\eta L)^2}{2c_a}")
def _(Q: Params):
    return [(lit_profitstar(Q), th.attack_profit(Q.ca, Q.L, Q.p0, Q.eta, Q.cf))]


@claim("eq:cacrit", r"c_a^{\rm crit}=\frac{(\eta L)^2}{2\left(c_f-Lp_0\right)}")
def _(Q: Params):
    return [(lit_cacrit(Q), th.entry_threshold(Q.L, Q.p0, Q.eta, Q.cf))]


@claim("eq:coolcost", r"C(\tau)=Ap_0e^{-\kappa\tau}+c\tau")
def _(Q: Params):
    return [(lit_coolcost(t, Q), th.cooling_cost(t, Q.A2, Q.p0, Q.kappa, Q.c2))
            for t in (0.0, 0.5, 2.0)]


@claim("eq:taustar", r"\tau^{\star}=\frac{1}{\kappa}\ln\frac{Ap_0\kappa}{c}")
def _(Q: Params):
    return [(lit_taustar(Q), th.cooling_tau_star(Q.A2, Q.p0, Q.kappa, Q.c2, Q.tau_max))]


@claim("eq:coststar", r"C^{\star}=\frac{c}{\kappa}\left[1+\ln\frac{Ap_0\kappa}{c}\right]")
def _(Q: Params):
    return [(lit_coststar(Q), th.cooling_cost_star(Q.A2, Q.p0, Q.kappa, Q.c2, Q.tau_max))]


@claim("eq:acool", r"A_{\rm cool}=\frac{c}{p_0\kappa}")
def _(Q: Params):
    return [(lit_acool(Q), th.cooling_adoption_amount(Q.p0, Q.kappa, Q.c2))]


@claim("eq:frontier",
       r"H(\Phi)=Ap_0\exp\left[-\frac{\kappa}{c}\Phi\right],\qquad \frac{dH}{d\Phi}=-\frac{\kappa}{c}H")
def _(Q: Params):
    phi = Q.c2 * 1.5
    return [(lit_frontier(phi, Q), th.cooling_frontier_harm(phi, Q.A2, Q.p0, Q.kappa, Q.c2)),
            (lit_frontier_slope(phi, Q), th.cooling_frontier_slope(phi, Q.A2, Q.p0, Q.kappa, Q.c2))]


@claim("eq:sigmas",
       r"\sigma_W=1-\eta_W,\qquad \sigma_D=(1-q_C)e^{-\kappa\tau},\qquad \sigma_P=(1-q_1)(1-q_2)")
def _(Q: Params):
    sW, sD, sP = lit_sigmas(Q)
    return [(sW, th.sigma_warning(Q.eta_W)),
            (sD, th.sigma_delay(Q.tau3, Q.q_C, Q.kappa)),
            (sP, th.sigma_approval(Q.q_1, Q.q_2))]


@claim("eq:menucost",
       r"J_i(A)=\rho\theta p_0A\sigma_i+f_i,\qquad f_D=F_D+c\tau,\qquad f_P=F_P")
def _(Q: Params):
    sW, sD, sP = th.sigma_warning(Q.eta_W), th.sigma_delay(Q.tau3, Q.q_C, Q.kappa), th.sigma_approval(Q.q_1, Q.q_2)
    fW, fD, fP = Q.f_W, Q.F_D + Q.c3 * Q.tau3, Q.F_P
    out = []
    for i, name in enumerate(("W", "D", "P")):
        out.append((lit_J(Q.A3, i, Q),
                    th.protocol_cost(Q.A3, name, Q.rho, Q.theta, Q.p03, sW, sD, sP, fW, fD, fP)))
    out.append((lit_frictions(Q)[1], Q.F_D + Q.c3 * Q.tau3))
    return out


@claim("eq:awd", r"A_{WD}=\frac{f_D-f_W}{\rho\theta p_0\left(\sigma_W-\sigma_D\right)}")
def _(Q: Params):
    sW, sD, _ = th.sigma_warning(Q.eta_W), th.sigma_delay(Q.tau3, Q.q_C, Q.kappa), th.sigma_approval(Q.q_1, Q.q_2)
    return [(lit_awd(Q), th.threshold_WD(Q.rho, Q.theta, Q.p03, sW, sD, Q.f_W, Q.F_D, Q.c3, Q.tau3))]


@claim("eq:adp", r"A_{DP}=\frac{f_P-f_D}{\rho\theta p_0\left(\sigma_D-\sigma_P\right)}")
def _(Q: Params):
    _, sD, sP = th.sigma_warning(Q.eta_W), th.sigma_delay(Q.tau3, Q.q_C, Q.kappa), th.sigma_approval(Q.q_1, Q.q_2)
    return [(lit_adp(Q), th.threshold_DP(Q.rho, Q.theta, Q.p03, sD, sP, Q.F_D, Q.c3, Q.tau3, Q.F_P))]


@claim("eq:awp", r"A_{WP}=\frac{f_P-f_W}{\rho\theta p_0\left(\sigma_W-\sigma_P\right)}")
def _(Q: Params):
    sW, _, sP = th.sigma_warning(Q.eta_W), th.sigma_delay(Q.tau3, Q.q_C, Q.kappa), th.sigma_approval(Q.q_1, Q.q_2)
    return [(lit_awp(Q), th.threshold_WP(Q.rho, Q.theta, Q.p03, sW, sP, Q.f_W, Q.F_P))]


@claim("eq:consistency",
       r"A_{WD}<A_{DP}\iff\frac{f_D-f_W}{\sigma_W-\sigma_D}<\frac{f_P-f_D}{\sigma_D-\sigma_P}")
def _(Q: Params):
    sW, sD, sP = th.sigma_warning(Q.eta_W), th.sigma_delay(Q.tau3, Q.q_C, Q.kappa), th.sigma_approval(Q.q_1, Q.q_2)
    ok = 1.0 if th.menu_consistent(sW, sD, sP, Q.f_W, Q.F_D, Q.c3, Q.tau3, Q.F_P) else 0.0
    return [(lit_consistent(Q), ok)]


@claim("eq:tieropt",
       r"x_i^{\star}=\frac{1}{\kappa}\ln\frac{h_i}{h_{\rm cut}},\qquad h_{\rm cut}=\exp\left[\frac{\sum_{i\in A}\ln h_i-\kappa B}{|A|}\right]")
def _(Q: Params):
    h_cut, x = lit_waterfill(Q)
    sol = th.tiered_allocate(Q.B4, Q.H4, Q.kappa4)
    return [(h_cut, sol["h_cut"])] + [(x[i], sol["x"][i]) for i in range(len(Q.H4))]


@claim("eq:tierres",
       r"R^{\star}=\sum_i\min\{h_i,h_{\rm cut}\},\qquad R_{\rm unif}=\sum_i h_i e^{-\kappa B/n}")
def _(Q: Params):
    return [(lit_tierres(Q), th.tiered_allocate(Q.B4, Q.H4, Q.kappa4)["residual"]),
            (lit_runif(Q), th.uniform_allocate(Q.B4, Q.H4, Q.kappa4)["residual"])]


@claim("eq:tierkkt", r"\frac{\partial R^{\star}}{\partial B}=-\kappa h_{\rm cut}")
def _(Q: Params):
    eps = 1e-6
    num = (th.tiered_allocate(Q.B4 + eps, Q.H4, Q.kappa4)["residual"]
           - th.tiered_allocate(Q.B4 - eps, Q.H4, Q.kappa4)["residual"]) / (2.0 * eps)
    return [(lit_tierkkt(Q), num)]


@claim("eq:tieract", r"B_m=\frac{1}{\kappa}\sum_{j<m}\ln\frac{h_{(j)}}{h_{(m)}}")
def _(Q: Params):
    lit = lit_activation(Q)
    thv = th.activation_budgets(Q.H4, Q.kappa4)
    return list(zip(lit, thv))


@claim("eq:hot",
       r"P_{\rm hot}(\tau)=\frac{\mu}{\alpha+\mu}+\frac{\alpha}{\alpha+\mu}e^{-(\alpha+\mu)\tau}")
def _(Q: Params):
    return [(lit_hot(t, Q), th.reengagement_hot(t, Q.alpha5, Q.mu)) for t in (0.0, 1.0, 3.0)]


@claim("eq:retaustar", r"\tau^{\star}=\frac{1}{\alpha+\mu}\ln\frac{Ap_0\alpha}{c}")
def _(Q: Params):
    return [(lit_retaustar(Q), th.reengagement_tau_star(Q.A5, Q.p05, Q.alpha5, Q.mu, Q.c5))]


@claim("eq:recost",
       r"C^{\star}=\frac{Ap_0\mu}{\alpha+\mu}+\frac{c}{\alpha+\mu}\left[1+\ln\frac{Ap_0\alpha}{c}\right]")
def _(Q: Params):
    return [(lit_recost(Q), th.reengagement_cost_star(Q.A5, Q.p05, Q.alpha5, Q.mu, Q.c5))]


@claim("eq:rfloor", r"P_{\rm floor}=\frac{\mu}{\alpha+\mu}")
def _(Q: Params):
    return [(lit_rfloor(Q), th.reengagement_floor(Q.alpha5, Q.mu))]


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

"""Environment B (numpy RandomState / MT19937): discrete-event simulation for Study 27.

  * P2 — Laplace group-mean releases of the majority and the minority under the
    common split and the floor/ceiling adaptive split;
  * P5 — noisy audit evidence draws (uniform ROC) for the policy at shutdown rate
    alpha, and geometric detection delays at audit frequency f.
"""

from __future__ import annotations

import math

import numpy as np

M_P2 = 6000    # Laplace error draws per group per seed
M_P5 = 6000    # audited systems per seed


def _laplace(rs: np.random.RandomState, b: float, size: int) -> np.ndarray:
    u = rs.random_sample(size) - 0.5
    return -b * np.sign(u) * np.log1p(-2.0 * np.abs(u))


def sim_p2(rs: np.random.RandomState, N: float, pi: float, eps_tot: float,
           Rstar: float, tau: float) -> dict:
    """Common split (eps_tot/2 each) and adaptive split (floor + ceiling)."""
    NV = pi * N
    NM = (1.0 - pi) * N
    e_common = 0.5 * eps_tot
    bM_c = 1.0 / (NM * e_common)
    bV_c = 1.0 / (NV * e_common)
    errM_c = np.abs(_laplace(rs, bM_c, M_P2))
    errV_c = np.abs(_laplace(rs, bV_c, M_P2))
    # adaptive: error-optimal floored by accuracy and capped by the risk ceiling
    e_safe_V = math.log(Rstar * (NV - 1.0) / (1.0 - Rstar)) if NV > 1 else 0.0
    e_star_V = eps_tot / (1.0 + (pi / (1.0 - pi)) ** (2.0 / 3.0))
    e_floor_V = 1.0 / (NV * tau)
    eV = min(e_safe_V, max(e_star_V, e_floor_V))
    eM = eps_tot - eV
    bV_a = 1.0 / (NV * eV) if eV > 0 else float("inf")
    bM_a = 1.0 / (NM * eM) if eM > 0 else float("inf")
    errV_a = np.abs(_laplace(rs, bV_a, M_P2)) if math.isfinite(bV_a) else np.full(M_P2, 1e9)
    errM_a = np.abs(_laplace(rs, bM_a, M_P2)) if math.isfinite(bM_a) else np.full(M_P2, 1e9)
    return {
        "common_mae_M": float(errM_c.mean()),
        "common_mae_V": float(errV_c.mean()),
        "common_q90_M": float(np.quantile(errM_c, 0.90)),
        "common_q90_V": float(np.quantile(errV_c, 0.90)),
        "adap_mae_M": float(errM_a.mean()),
        "adap_mae_V": float(errV_a.mean()),
        "adap_q90_M": float(np.quantile(errM_a, 0.90)),
        "adap_q90_V": float(np.quantile(errV_a, 0.90)),
    }


def sim_p5(rs: np.random.RandomState, p: float, L: float, W: float, k: float,
           delta: float, alpha: float, ell: float, f: float) -> dict:
    """Audit evidence draws and geometric detection delay at frequency f."""
    if alpha <= 0.0:
        # the audit is declined: the pipeline runs unaudited at cost p L
        return {"detect": 0.0, "false_rate": 0.0, "cost": float(p * L),
                "delay_rounds": 0.0, "cost_freq": float(p * L)}
    viol = rs.random_sample(M_P5) < p
    # evidence: violation -> U[1-delta, 1]; compliant -> U[0, 1]
    e_viol = 1.0 - delta + delta * rs.random_sample(M_P5)
    e_comp = rs.random_sample(M_P5)
    e = np.where(viol, e_viol, e_comp)
    shut = e >= (1.0 - alpha)
    detect = float((shut & viol).sum() / max(1, viol.sum()))
    false_rate = float((shut & ~viol).sum() / max(1, (~viol).sum()))
    theta = min(1.0, alpha / delta) if delta > 0 else 1.0
    cost = p * (1.0 - detect) * L + (1.0 - p) * false_rate * W + k
    # geometric delay: rounds until a violation is flagged at per-round detection theta
    if theta > 0:
        delay_rounds = rs.geometric(theta, size=M_P5).mean()
    else:
        delay_rounds = float(M_P5)
    delay_time = delay_rounds / f if f > 0 else float("inf")
    cost_freq = k * f + (1.0 - p) * f * false_rate * W + p * ell * delay_time
    return {
        "detect": detect,
        "false_rate": false_rate,
        "cost": float(cost),
        "delay_rounds": float(delay_rounds),
        "cost_freq": float(cost_freq),
    }

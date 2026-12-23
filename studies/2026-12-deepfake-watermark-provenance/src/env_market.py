"""Environment B (numpy RandomState / MT19937) — the discrete market simulator of Study 23.

Covers the discrete-draw propositions:

  * P4(a) policy menu: each of m posted items is synthetic with probability pi.  A
    synthetic item reaches the audience unless the detector catches it (probability d)
    under policy W and unless its forged credential passes (probability phi) under
    policy C.  An authentic item is removed wrongly with probability alpha under W
    (cost C_F) and blocked wrongly with probability 1 - v under C (cost C_E).
  * P4(b) tier thresholds: authentic scores ~ Laplace(0, b) and watermarked synthetic
    scores ~ Laplace(s, b) for each tier; the empirical false-positive and miss rates at
    the tier threshold t_i give the tier's expected cost.
  * P5 partial adoption: each item is synthetic with probability pi; synthetic items are
    signed only by forgery (probability phi) and authentic items are signed with the
    adoption rate a; the empirical posteriors q_u, q_s and policy costs follow.

All randomness uses numpy's RandomState (MT19937), a different generator and code path
from Environment A (numpy PCG64).
"""

from __future__ import annotations

import numpy as np

M_POST = 200000
M_TIER = 200000
M_ECO = 200000


def run_menu(L: float, pi: float, d: float, alpha: float, C_F: float, c_W: float,
             v: float, C_E: float, c_C: float, phi: float, seed: int,
             m: int = M_POST) -> dict:
    """P4(a): simulated expected per-item cost of the three policies."""
    rs = np.random.RandomState(seed)
    syn = rs.random_sample(m) < pi
    u_catch = rs.random_sample(m)
    u_fp = rs.random_sample(m)
    u_forge = rs.random_sample(m)
    u_unsigned = rs.random_sample(m)
    caught = syn & (u_catch < d)
    flagged_auth = (~syn) & (u_fp < alpha)
    forged = syn & (u_forge < phi)
    unsigned_auth = (~syn) & (u_unsigned < (1.0 - v))
    cost_n = float(L * syn.sum()) / m
    cost_w = float(L * (syn & ~caught).sum()) / m + C_F * float(flagged_auth.sum()) / m + c_W
    cost_c = float(L * forged.sum()) / m + C_E * float(unsigned_auth.sum()) / m + c_C
    return {"cost_N": cost_n, "cost_W": cost_w, "cost_C": cost_c}


def run_tier(ts, s: float, b: float, C_A: float, pi, H, seed: int,
             m: int = M_TIER) -> dict:
    """P4(b): simulated per-tier cost at the thresholds ts (one Laplace draw per tier)."""
    rs = np.random.RandomState(seed)
    costs = []
    alphas = []
    betas = []
    for i, (ti, pii, Hi) in enumerate(zip(ts, pi, H)):
        score_auth = rs.laplace(0.0, b, size=m)
        score_syn = s + rs.laplace(0.0, b, size=m)
        a_hat = float(np.mean(score_auth > ti))
        b_hat = float(np.mean(score_syn <= ti))
        alphas.append(a_hat)
        betas.append(b_hat)
        costs.append(C_A * (1.0 - pii) * a_hat + Hi * pii * b_hat)
    return {"alpha": alphas, "beta": betas, "cost": costs}


def run_ecosystem(a: float, pi: float, phi: float, L: float, C_E: float, c_v: float,
                  seed: int, m: int = M_ECO) -> dict:
    """P5: empirical posteriors and policy costs under partial signing adoption."""
    rs = np.random.RandomState(seed)
    syn = rs.random_sample(m) < pi
    u_forge = rs.random_sample(m)
    u_sign = rs.random_sample(m)
    signed_syn = syn & (u_forge < phi)
    signed_auth = (~syn) & (u_sign < a)
    signed = signed_syn | signed_auth
    unsigned = ~signed
    n_unsigned = int(unsigned.sum())
    n_signed = int(signed.sum())
    q_u = float((unsigned & syn).sum()) / max(n_unsigned, 1)
    q_s = float((signed & ~syn).sum()) / max(n_signed, 1)
    cost_strict = (float(L * signed_syn.sum()) / m
                   + C_E * float((unsigned & ~syn).sum()) / m + c_v)
    cost_open = float(L * syn.sum()) / m
    return {"q_u": q_u, "q_s": q_s, "cost_strict": cost_strict, "cost_open": cost_open}

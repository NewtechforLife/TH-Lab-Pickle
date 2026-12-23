"""Environment A (numpy PCG64) — the continuous-score simulator of Study 23.

Covers the propositions whose randomness is a continuous score or draw:

  * P1 detection: authentic scores ~ N(0, 1), watermarked synthetic scores ~ N(s, 1),
    and attacked watermarked scores ~ N(s e^{-theta x}, 1); the simulated rates are the
    fraction of scores above the threshold t.
  * P2 posterior collapse: each of m items is synthetic with probability pi; synthetic
    items are flagged with probability d and carry a valid (forged) credential with
    probability phi; authentic items are flagged through the two-stage channel (natural
    false positive alpha, else spoofing sigma) and carry a valid credential with
    probability v.  The measured posteriors are the empirical shares among flagged,
    unmarked and credential-verified items.
  * P3 survival: a transformation intensity Y ~ Exp(rate 1) is drawn and the watermark
    survives when Y <= rho * ln(beta/beta_min) (equivalently Y' = gamma Y ~ Exp(mu)
    survives when Y' <= ln(beta/beta_min), with rho = mu/gamma).

The generator is numpy's PCG64 (default_rng), a different random stream and code path
from Environment B (numpy RandomState / MT19937, discrete policy and ecosystem draws).
"""

from __future__ import annotations

import math

import numpy as np

M_SCORE = 200000
M_ITEM = 200000
M_TRANSFORM = 200000


def run_detect(s: float, t: float, theta: float, x: float, seed: int,
               m: int = M_SCORE) -> dict:
    """P1: false-positive rate at t, detection power at t, power after attack intensity x."""
    rng = np.random.default_rng(seed)
    z_auth = rng.standard_normal(m)
    z_wm = s + rng.standard_normal(m)
    s_att = s * math.exp(-theta * x)
    z_att = s_att + rng.standard_normal(m)
    return {"fpr": float(np.mean(z_auth > t)),
            "power": float(np.mean(z_wm > t)),
            "power_attacked": float(np.mean(z_att > t))}


def run_posterior(pi: float, d: float, alpha: float, sigma: float, phi: float,
                  v: float, seed: int, m: int = M_ITEM) -> dict:
    """P2: empirical posteriors for flagged, unmarked and credential-verified items."""
    rng = np.random.default_rng(seed)
    syn = rng.random(m) < pi
    u_det = rng.random(m)
    u_alpha = rng.random(m)
    u_sig = rng.random(m)
    u_cred = rng.random(m)
    flagged_syn = syn & (u_det < d)
    flagged_auth = (~syn) & ((u_alpha < alpha) | ((u_alpha >= alpha) & (u_sig < sigma)))
    flagged = flagged_syn | flagged_auth
    unmarked = ~flagged
    cred_syn = syn & (u_cred < phi)
    cred_auth = (~syn) & (rng.random(m) < v)
    cred = cred_syn | cred_auth
    n_flag = int(flagged.sum())
    n_unm = int(unmarked.sum())
    n_cred = int(cred.sum())
    return {"q_wm": float(flagged_syn.sum()) / max(n_flag, 1),
            "r_unm": float((unmarked & ~syn).sum()) / max(n_unm, 1),
            "q_cred": float(cred_syn.sum()) / max(n_cred, 1)}


def run_survival(beta: float, beta_min: float, rho: float, seed: int,
                 m: int = M_TRANSFORM) -> dict:
    """P3: empirical survival probability of embedding strength beta."""
    rng = np.random.default_rng(seed)
    y = rng.exponential(1.0, m)
    if beta <= 0.0 or beta < beta_min:
        surv = 0.0
    else:
        surv = float(np.mean(y <= rho * math.log(beta / beta_min)))
    return {"survival": surv}

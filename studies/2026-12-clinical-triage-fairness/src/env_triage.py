"""Environment A (numpy PCG64) — the continuous-score simulator of Study 26.

Covers the propositions whose randomness is a continuous score draw on a simulated
patient population:

  * P1 alert fatigue: m simulated patients; a case (probability p) scores
    X ~ Exp(rate beta) (tail e^{-beta t}), a non-case scores X ~ Exp(rate 1)
    (tail e^{-t}); the clinic alerts iff X >= t.  The simulator measures the cost per
    patient, the empirical false-negative rate (missed cases) and the empirical
    false-alert rate, compared with C(t), FNR = 1 - e^{-beta t} and FPR = e^{-t}.
  * P3 triage ladder: m simulated patients with uniform risk r ~ U[0, 1]; the case
    occurs with probability r and the assigned instrument (from the exact lower
    envelope) resolves it with probability s_i; the cost is a_i + L * 1{case and not
    resolved}, compared with the closed-form population cost.
  * P4 physician review budget: m simulated encounters per class with miss probability
    p_i e^{-gamma e_i}; the empirical residual harm n_i L v_i * mean(miss) is
    compared with H_i e^{-gamma e_i}.

The generator is numpy's PCG64 (default_rng), a different random stream and code path
from Environment B (numpy RandomState / MT19937).
"""

from __future__ import annotations

import math

import numpy as np

M_ALERT = 200000
M_LADDER = 200000
M_REVIEW = 200000


def run_alert(L: float, p: float, beta: float, c: float, t: float, seed: int,
              m: int = M_ALERT) -> dict:
    """P1: simulated cost, FNR, FPR and TPR of alert threshold t."""
    rng = np.random.default_rng(seed)
    case = rng.random(m) < p
    u = rng.random(m)
    thr_case = math.exp(-beta * t)
    thr_nonc = math.exp(-t)
    alert = u < np.where(case, thr_case, thr_nonc)
    miss = case & (~alert)
    false_alert = (~case) & alert
    cost = L * miss.astype(float) + c * false_alert.astype(float)
    n_case = int(case.sum())
    n_nonc = int((~case).sum())
    return {"cost": float(cost.mean()),
            "fnr": float(miss.sum() / n_case) if n_case > 0 else 0.0,
            "fpr": float(false_alert.sum() / n_nonc) if n_nonc > 0 else 0.0,
            "tpr": float((case & alert).sum() / n_case) if n_case > 0 else 0.0,
            "alert_rate": float(alert.mean())}


def run_ladder(L: float, cn: float, sn: float, cp: float, sp: float, cd: float,
               active, cuts, seed: int, m: int = M_LADDER) -> dict:
    """P3: simulated population cost of the exact triage ladder."""
    rng = np.random.default_rng(seed)
    r = rng.random(m)
    case = rng.random(m) < r
    ucaught = rng.random(m)
    s_arr = np.array([0.0, sn, sp, 1.0], dtype=float)
    a_arr = np.array([0.0, cn, cp, cd], dtype=float)
    inner = np.array([float(c) for c in cuts[1:-1]], dtype=float)
    band = np.searchsorted(inner, r, side="right")
    instr = np.array(list(active), dtype=int)[band]
    s = s_arr[instr]
    a = a_arr[instr]
    caught = ucaught < s
    cost = a + L * (case & (~caught)).astype(float)
    counts = np.bincount(band, minlength=len(active)).astype(float) / m
    return {"pop_cost": float(cost.mean()),
            "share_0": float(counts[0]) if len(counts) > 0 else 0.0,
            "share_1": float(counts[1]) if len(counts) > 1 else 0.0,
            "share_2": float(counts[2]) if len(counts) > 2 else 0.0,
            "share_3": float(counts[3]) if len(counts) > 3 else 0.0,
            "miss_rate": float((case & (~caught)).sum() / m)}


def run_review(volumes, ps, vs, L: float, gamma: float, e_vec, seed: int,
               m: int = M_REVIEW) -> dict:
    """P4: simulated residual harm per class at review efforts e_vec."""
    rng = np.random.default_rng(seed)
    out = {}
    total = 0.0
    for i, (n_i, p_i, v_i, e_i) in enumerate(zip(volumes, ps, vs, e_vec)):
        prob = p_i * math.exp(-gamma * e_i)
        miss = rng.random(m) < prob
        rate = float(miss.mean())
        harm = n_i * L * v_i * rate
        out["harm_%d" % i] = harm
        out["miss_%d" % i] = rate
        out["prob_%d" % i] = prob
        total += harm
    out["harm_total"] = total
    return out

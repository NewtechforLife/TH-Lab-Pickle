"""Environment B (numpy RandomState / MT19937) — the discrete-evidence simulator of
Study 26.

Covers the discrete-draw propositions:

  * P2 two-group equity gap: m simulated patients drawn from the two groups; a case
    (probability p_g) scores X ~ Exp(rate beta) and the vulnerable group's case score
    is shifted down by Delta (alert iff X >= t + Delta for V, X >= t for M); a
    non-case alerts with probability e^{-t} in both groups.  The simulator measures
    per-group FNR, FPR and cost under the common threshold t.
  * P5 noisy re-review: m simulated patients; a case (probability p) draws evidence
    e ~ U[1 - delta, 1] and a non-case draws e ~ U[0, 1]; the reviewer escalates iff
    e >= 1 - alpha.  The simulator measures empirical TPR, FPR and the cost
    p(1 - TPR)L + (1-p) FPR W + k (with k = 0 when no review is done, alpha = 0).

All randomness uses numpy's RandomState (MT19937), a different generator and code
path from Environment A (numpy PCG64).
"""

from __future__ import annotations

import math

import numpy as np

M_PAT = 200000
M_EVID = 200000


def run_two_group(pM: float, pV: float, piV: float, beta: float, L: float, c: float,
                  delta: float, t: float, seed: int, m: int = M_PAT,
                  t_V: float | None = None) -> dict:
    """P2: simulated per-group FNR, FPR and cost at a common threshold t.

    When t_V is given the vulnerable group uses its own threshold t_V
    (group-specific thresholds) while the majority uses t.
    """
    rs = np.random.RandomState(seed)
    vuln = rs.random_sample(m) < piV
    p_vec = np.where(vuln, pV, pM)
    case = rs.random_sample(m) < p_vec
    u = rs.random_sample(m)
    tv = t if t_V is None else t_V
    thr_case = np.where(vuln, math.exp(-beta * (tv + delta)), math.exp(-beta * t))
    thr = np.where(case, thr_case, np.exp(-t) if t_V is None else np.where(vuln, np.exp(-tv), np.exp(-t)))
    alert = u < thr
    miss = case & (~alert)
    false_alert = (~case) & alert
    cost = L * miss.astype(float) + c * false_alert.astype(float)
    is_m = ~vuln
    is_v = vuln
    out = {"cost_total": float(cost.mean())}
    for tag, mask in (("M", is_m), ("V", is_v)):
        n_g = int(mask.sum())
        cg = mask & case
        ng = int(cg.sum())
        out["fnr_%s" % tag] = float((miss & cg).sum() / ng) if ng > 0 else 0.0
        out["fpr_%s" % tag] = (float((false_alert & mask & (~case)).sum()
                                     / max(1, int((mask & (~case)).sum()))))
        out["cost_%s" % tag] = float(cost[mask].mean()) if n_g > 0 else 0.0
        out["alert_%s" % tag] = float(alert[mask].mean()) if n_g > 0 else 0.0
    return out


def run_noisy_review(p: float, L: float, W: float, delta: float, alpha: float,
                     k: float, seed: int, m: int = M_EVID) -> dict:
    """P5: simulated TPR, FPR and cost of escalating at threshold 1 - alpha."""
    rs = np.random.RandomState(seed)
    case = rs.random_sample(m) < p
    u = rs.random_sample(m)
    e = np.where(case, 1.0 - delta + delta * u, u)
    escalate = e >= (1.0 - alpha)
    miss = case & (~escalate)
    fa = (~case) & escalate
    cost = L * miss.astype(float) + W * fa.astype(float) + k
    n_case = int(case.sum())
    n_nonc = int((~case).sum())
    return {"tpr": float((case & escalate).sum() / n_case) if n_case > 0 else 0.0,
            "fpr": float(fa.sum() / n_nonc) if n_nonc > 0 else 0.0,
            "cost": float(cost.mean()),
            "escalate_rate": float(escalate.mean())}

"""Environment A (numpy PCG64) — the continuous-draw simulator of Study 24.

Covers the propositions whose randomness is a continuous draw or a Bernoulli event on
a large population:

  * P1 deployment race: m simulated two-firm contests at the symmetric equilibrium
    audit (a, a).  Firm i wins the prize R with probability p_i = (1-a)/((2-2a)) = 1/2
    (the contest lottery), and each firm has an accident with probability q0 (1 - a);
    firm i's realised payoff is R * 1{win} - (k/2) a^2 - beta D (A_i + A_j).  A second
    draw evaluates a deviation a_d to measure the empirical deviation gain.
  * P4(a) asymmetric firms: m simulated deployments per firm i with accident
    probability q0 s_i (1 - a_i^N), giving the empirical expected harm D * rate.
  * P4(b) KKT water-filling: m inspection draws per firm i with probability p_i*; the
    empirical inspection rate is compared with p_i* = 1 - mu / x_i.

The generator is numpy's PCG64 (default_rng), a different random stream and code path
from Environment B (numpy RandomState / MT19937).
"""

from __future__ import annotations

import numpy as np

M_CONTEST = 200000
M_FIRM = 200000
M_INSPECT = 200000


def run_race(k: float, beta: float, D: float, q0: float, R: float, a: float, ad: float,
             seed: int, m: int = M_CONTEST) -> dict:
    """P1: simulated contest share, accident rate, payoff and deviation gain at (a, a)."""
    rng = np.random.default_rng(seed)
    p_i = (1.0 - a) / ((1.0 - a) + (1.0 - a))
    win = rng.random(m) < p_i
    acc_i = rng.random(m) < q0 * (1.0 - a)
    acc_j = rng.random(m) < q0 * (1.0 - a)
    payoff = R * win - 0.5 * k * a * a - beta * D * (acc_i.astype(float) + acc_j)
    p_d = (1.0 - ad) / ((1.0 - ad) + (1.0 - a))
    win_d = rng.random(m) < p_d
    acc_d = rng.random(m) < q0 * (1.0 - ad)
    payoff_d = R * win_d - 0.5 * k * ad * ad - beta * D * (acc_d.astype(float) + acc_j)
    return {"share": float(win.mean()),
            "accident": float(acc_i.mean()),
            "accident_dev": float(acc_d.mean()),
            "payoff": float(payoff.mean()),
            "dev_gain": float((payoff_d - payoff).mean())}


def run_asym(shares, kfleet, beta: float, D: float, q0: float, seed: int,
             m: int = M_FIRM) -> dict:
    """P4(a): empirical accident rate and expected harm of each firm at a_i^N."""
    rng = np.random.default_rng(seed)
    out = {}
    for i, (s_i, k_i) in enumerate(zip(shares, kfleet)):
        a_i = min(1.0, beta * D * q0 * s_i / k_i)
        acc = rng.random(m) < q0 * s_i * (1.0 - a_i)
        out["acc_%d" % i] = float(acc.mean())
        out["harm_%d" % i] = float(D * acc.mean())
    return out


def run_inspect(xs, mu: float, seed: int, m: int = M_INSPECT) -> dict:
    """P4(b): empirical inspection rate of each firm at water level mu."""
    rng = np.random.default_rng(seed)
    out = {}
    for i, x_i in enumerate(xs):
        p_i = 0.0 if x_i <= mu else 1.0 - mu / x_i
        insp = rng.random(m) < p_i
        out["p_%d" % i] = float(insp.mean())
    return out

"""Environment A (numpy PCG64) — the continuous-draw simulator of Study 25.

Covers the propositions whose randomness is a continuous or Bernoulli draw on a large
population:

  * P1 escrow delay: m simulated transactions at escrow delay tau.  Each transaction
    is bad with probability q; a bad transaction is caught before release with
    probability 1 - e^{-lam tau} (cost d) and otherwise lost in full (cost V); the
    friction cost f tau is always paid.
  * P4(a) asymmetric agents: m simulated transactions per agent class i with loss
    probability q_i (1 - a_i^N) and harm D, giving the empirical expected harm.
  * P4(b) KKT water-filling of the dispute-mediation budget: m simulated dispute
    events per class i with unresolved probability e^{-gamma e_i} (mu / x_i on the
    active set, 1 off it), compared with the closed form.

The generator is numpy's PCG64 (default_rng), a different random stream and code path
from Environment B (numpy RandomState / MT19937).
"""

from __future__ import annotations

import math

import numpy as np

M_ESCROW = 200000
M_FIRM = 200000
M_MEDIATE = 200000


def run_escrow(V: float, q: float, lam: float, f: float, d: float, tau: float,
               seed: int, m: int = M_ESCROW) -> dict:
    """P1: simulated expected cost of escrow delay tau."""
    rng = np.random.default_rng(seed)
    bad = rng.random(m) < q
    caught = rng.random(m) < (1.0 - math.exp(-lam * tau))
    cost = f * tau + bad * (caught * d + (~caught) * V)
    n_bad = int(bad.sum())
    return {"cost": float(cost.mean()),
            "bad": float(bad.mean()),
            "caught": float(caught[bad].mean()) if n_bad > 0 else 0.0}


def run_asym(D: float, volumes, qs, ks, beta: float, seed: int,
             m: int = M_FIRM) -> dict:
    """P4(a): empirical loss rate and expected harm of each class at a_i^N.

    Each of the m draws is one full volume bundle of class i: it is lost with
    probability q_i (1 - a_i^N), and a lost bundle costs D n_i.
    """
    rng = np.random.default_rng(seed)
    out = {}
    for i, (n_i, q_i, k_i) in enumerate(zip(volumes, qs, ks)):
        H_i = D * n_i * q_i
        a_i = min(1.0, beta * H_i / k_i)
        loss = rng.random(m) < q_i * (1.0 - a_i)
        out["acc_%d" % i] = float(loss.mean())
        out["harm_%d" % i] = float(D * n_i * loss.mean())
    return out


def run_mediate(xs, mu: float, gamma: float, seed: int, m: int = M_MEDIATE) -> dict:
    """P4(b): empirical unresolved-dispute rate of each class at water level mu."""
    rng = np.random.default_rng(seed)
    out = {}
    for i, x_i in enumerate(xs):
        r = (mu / x_i) if x_i > mu else 1.0
        unresolved = rng.random(m) < r
        out["r_%d" % i] = float(unresolved.mean())
    return out

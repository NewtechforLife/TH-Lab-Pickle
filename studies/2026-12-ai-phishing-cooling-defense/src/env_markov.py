"""Environment A (numpy PCG64) — the continuous-time two-state victim simulator of
Study 22 (P2 cooling and P5 re-engagement).

Each simulated victim is either hot (urgently persuaded, can comply) or cool.  Hot
turns cool at rate alpha and a persistent attacker turns cool back to hot at rate mu.
Over a small step dt the exact two-state transition probabilities are

    P(hot -> hot) = mu/(alpha+mu) + alpha/(alpha+mu) exp(-(alpha+mu) dt),
    P(cool -> hot) = mu/(alpha+mu) [1 - exp(-(alpha+mu) dt)].

Starting hot, the probability of being hot after tau is the closed form
P_hot(tau) = mu/(alpha+mu) + alpha/(alpha+mu) exp(-(alpha+mu) tau); for P2 (mu=0,
alpha = kappa = urgency decay + verification rate) it reduces to exp(-kappa tau).

The generator is numpy's PCG64, a different random stream and code path from
environment B (numpy RandomState / MT19937, discrete attacker, menu and tier draws).
"""

from __future__ import annotations

import math

import numpy as np

M_AGENTS = 20000
N_MICRO = 250
T_LONG = 24.0


def _simulate(alpha: float, mu: float, tau: float, seed: int,
              m_agents: int = M_AGENTS, n_micro: int = N_MICRO) -> float:
    """Fraction still hot after time tau (exact CTMC step transitions)."""
    if tau <= 0.0:
        return 1.0
    rng = np.random.default_rng(seed)
    hot = np.ones(m_agents, dtype=bool)
    dt = tau / n_micro
    rate = alpha + mu
    e = math.exp(-rate * dt)
    p_hh = mu / rate + (alpha / rate) * e
    p_ch = (mu / rate) * (1.0 - e)
    for _ in range(n_micro):
        u = rng.random(m_agents)
        hot = np.where(hot, u < p_hh, u < p_ch)
    return float(hot.mean())


def run_cooling(kappa: float, tau: float, seed: int) -> dict:
    """P2: fraction still hot after delay tau when hot->cool at rate kappa (mu=0)."""
    return {"hot_frac": _simulate(kappa, 0.0, tau, seed)}


def run_reengage(alpha: float, mu: float, tau: float, seed: int,
                 t_long: float = T_LONG) -> dict:
    """P5: hot fraction at delay tau and at a long horizon (floor check)."""
    hot_tau = _simulate(alpha, mu, tau, seed)
    hot_long = _simulate(alpha, mu, t_long, seed + 7919)
    return {"hot_frac": hot_tau, "hot_floor": hot_long}

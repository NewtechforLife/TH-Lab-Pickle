"""Environment A (numpy PCG64) — the skill-lifecycle simulator of Study 21.

A population of M_AGENTS decision-makers holds a continuous skill s in [0, 1].
One round is a block of N_MICRO practice-or-reliance micro-steps.  In each
micro-step a person practises independently with probability (1 - a) and gains
lam (1 - s) / N_MICRO (minus the round's depreciation d / N_MICRO); otherwise
the person relies on the assistant and loses gam / N_MICRO (plus d / N_MICRO).
Skill is floored at zero.  The conditional mean drift is exactly the mean-field
recursion of Proposition 1,

    E[Delta s | s] = lam (1 - a)(1 - s) - d - gam a,

and the conditional variance per round is the micro-step diffusion
[(lam (1 - s) + gam)]^2 a (1 - a) / N_MICRO.  Environment A draws the round
noise from that Gaussian diffusion (one standard-normal draw per person and
round) and uses numpy's PCG64 generator, a different random stream and code path
from environment B (numpy RandomState / MT19937, discrete decision events).
"""

from __future__ import annotations

import numpy as np

T_STEPS = 100
T_TRANS = 30
M_AGENTS = 400
N_MICRO = 400
INIT_SKILL = 0.5


def run_skill(a: float, lam: float, d: float, gam: float, seed: int,
              t_steps: int = T_STEPS, s_init: float = INIT_SKILL,
              m_agents: int = M_AGENTS, n_micro: int = N_MICRO) -> dict:
    """Simulate the skill population for t_steps rounds; return final statistics."""
    rng = np.random.default_rng(seed)
    s = np.full(m_agents, s_init, dtype=float)
    noise_scale = np.sqrt(a * (1.0 - a) / n_micro) if 0.0 < a < 1.0 else 0.0
    for _ in range(t_steps):
        drift = lam * (1.0 - a) * (1.0 - s) - d - gam * a
        if noise_scale > 0.0:
            sig = (lam * (1.0 - s) + gam) * noise_scale
            s = np.maximum(0.0, s + drift + sig * rng.standard_normal(m_agents))
        else:
            s = np.maximum(0.0, s + drift)
    return {"s_final": float(s.mean()),
            "collapse_frac": float(np.mean(s <= 1e-12))}


def run_transient(a: float, lam: float, d: float, gam: float, s_init: float,
                  mid: float, s_floor: float, seed: int, t_steps: int = T_TRANS,
                  m_agents: int = M_AGENTS, n_micro: int = N_MICRO) -> dict:
    """Simulate a recovery transient from s_init; record crossing times.

    `mid` is the midpoint between s_init and the steady state: t_half_cross is the
    first round (1-based) in which the population mean reaches it.  t_floor_cross
    is the first round in which the mean reaches s_floor.  If a threshold is never
    reached the recorded value is t_steps + 1.
    """
    rng = np.random.default_rng(seed)
    s = np.full(m_agents, s_init, dtype=float)
    noise_scale = np.sqrt(a * (1.0 - a) / n_micro) if 0.0 < a < 1.0 else 0.0
    t_half = t_steps + 1
    t_floor = t_steps + 1
    for t in range(1, t_steps + 1):
        drift = lam * (1.0 - a) * (1.0 - s) - d - gam * a
        if noise_scale > 0.0:
            sig = (lam * (1.0 - s) + gam) * noise_scale
            s = np.maximum(0.0, s + drift + sig * rng.standard_normal(m_agents))
        else:
            s = np.maximum(0.0, s + drift)
        mean = float(s.mean())
        if t_half == t_steps + 1 and mean >= mid:
            t_half = t
        if t_floor == t_steps + 1 and mean >= s_floor:
            t_floor = t
    return {"s_final": float(s.mean()),
            "t_half_cross": float(t_half),
            "t_floor_cross": float(t_floor)}

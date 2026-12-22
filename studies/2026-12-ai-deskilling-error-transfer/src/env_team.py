"""Environment B (numpy RandomState / MT19937) — the discrete-event team-decision
and risk-allocation simulator of Study 21.

Decisions are simulated one by one over m decisions per seed.  In a decision the
assistant errs with probability e; when it errs the error is caught only if at
least one of k independent human reviews catches it, each with probability v (a
miss on every review).  A human-alone decision errs with probability q_human.
Tier harms are simulated as Bernoulli harm events with probability exp(-kappa x_i)
and loss h_i per event, so that the expected harm of tier i is h_i exp(-kappa x_i).
"""

from __future__ import annotations

import numpy as np

M_DEC = 20000
M_HARM = 100000


def run_decisions(e: float, v: float, k: int, q_human: float, seed: int,
                  m: int = M_DEC) -> dict:
    """Simulate m decisions of the assisted team and of a human alone."""
    rs = np.random.RandomState(seed)
    ai_err = rs.random_sample(m) < e
    miss = np.ones(m, dtype=bool)
    for _ in range(int(k)):
        miss &= rs.random_sample(m) >= v
    team_error = float(np.mean(ai_err & miss))
    human_error = float(np.mean(rs.random_sample(m) < q_human))
    return {"team_error": team_error, "human_error": human_error}


def run_harm(harms, x, kappa: float, seed: int, m: int = M_HARM) -> dict:
    """Simulate the expected harm sum_i h_i * P(harm event in tier i), where a
    decision in tier i suffers a harm event with probability exp(-kappa x_i)."""
    rs = np.random.RandomState(seed)
    total = 0.0
    for hi, xi in zip(harms, x):
        p = float(np.exp(-kappa * xi))
        if p >= 1.0:
            total += float(hi)
        elif p > 0.0:
            total += float(hi) * float(np.mean(rs.random_sample(m) < p))
    return {"harm": float(total)}

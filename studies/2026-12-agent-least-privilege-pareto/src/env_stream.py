"""Environment A — task-stream simulator (numpy PCG64).

Part 1 (static tiering): each task slot draws a tier with probability U_t/U_tot,
is granted with probability x_t, yields one utility unit if granted, and carries
an attack with probability eta that costs h_t = kappa_t / eta when granted.
Expected values per 100 tasks are sum_t U_t x_t (utility) and sum_t H_t x_t
(harm), exactly the points of Proposition 1.

Part 2 (just-in-time lease): each task step draws a justified use with
probability p_use and an attack with probability lam_a.  A lease of L steps
after the last justified use makes the permission active; an approval is needed
when a justified use arrives with no active lease.  An attack succeeds surely
while active and with the context-check false-accept probability alpha while
inactive.
"""

from __future__ import annotations

import numpy as np

# Part 1 stream constants
M_TASKS = 200_000          # task slots per seed
CHUNK = 50_000

# Part 2 stream constants
T_STEPS = 100_000          # task steps per seed


def run_part1(x, P, seed: int, m_tasks: int = M_TASKS) -> dict:
    """Simulate the tiered (or blanket) grant policy x = (x_1, ..., x_T)."""
    rng = np.random.default_rng(seed)
    U = np.asarray(P.U, dtype=float)
    kappa = np.asarray(P.kappa, dtype=float)
    probs = U / U.sum()
    cum = np.cumsum(probs)
    x_arr = np.asarray(x, dtype=float)
    h_arr = kappa / P.eta
    util = 0.0
    harm = 0.0
    done = 0
    while done < m_tasks:
        n = min(CHUNK, m_tasks - done)
        tier = np.searchsorted(cum, rng.random(n), side="right")
        tier = np.minimum(tier, len(U) - 1)
        granted = rng.random(n) < x_arr[tier]
        util += float(granted.sum())
        attack = (rng.random(n) < P.eta) & granted
        harm += float(h_arr[tier][attack].sum())
        done += n
    scale = 100.0 / m_tasks
    return {"utility": util * scale, "harm": harm * scale}


def run_part2(L: int, P, seed: int, t_steps: int = T_STEPS) -> dict:
    """Simulate a lease of L steps (L = 0: static always-on permission)."""
    rng = np.random.default_rng(seed)
    T = int(t_steps)
    idx = np.arange(T)
    use = rng.random(T) < P.p_use
    last = np.maximum.accumulate(np.where(use, idx, -10 ** 9))
    if L == 0:
        active = np.ones(T, dtype=bool)
        approval = np.zeros(T, dtype=bool)
    else:
        active = (idx - last) <= (L - 1)
        prev_last = np.concatenate((np.array([-10 ** 9]), last[:-1]))
        approval = use & ((idx - prev_last) > (L - 1))
    attack = rng.random(T) < P.lam_a
    blind = rng.random(T) < P.alpha
    success = attack & (active | blind)
    harm_rate = float(success.sum()) * P.h / T
    approval_rate = float(approval.sum()) / T
    cost = harm_rate + P.c_a * approval_rate + P.c_f * approval_rate ** 2
    return {"harm_rate": harm_rate, "approval_rate": approval_rate, "cost": cost}

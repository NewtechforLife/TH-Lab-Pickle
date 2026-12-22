"""Environment B — context-gate simulator (numpy RandomState, MT19937).

Part 4 (single-type context gate, Proposition 4): a memory's context-similarity
score is drawn from Exp(lambda_A) in an authorised context and Exp(lambda_F) in
a foreign context.  A gate with threshold tau recalls it in the authorised
context with probability P(S_A >= tau) and lets it leak in the foreign context
with probability P(S_F >= tau).  The simulator measures recall, leakage and
expected cost v(1 - recall) + h * leak, and the empirical cost-minimising
threshold on a two-stage grid.

Part 5 (sensitivity-tiered frontier, Proposition 5): the same gate is applied
independently to each sensitivity tier with its own rate pair and threshold;
the simulator measures the tier utility sum_t V_t recall_t and the leakage
sum_t H_t leak_t.
"""

from __future__ import annotations

import numpy as np

M_GATE = 100_000            # score pairs per seed for Part 4
M_TIER = 50_000             # score pairs per tier per seed for Part 5


def _empirical_tau_min(s_ok: np.ndarray, s_bad: np.ndarray, v: float, h: float,
                       lo: float = 0.0, hi: float = 8.0) -> float:
    """Two-stage grid search for the empirical cost-minimising threshold."""
    a = np.sort(s_ok)
    b = np.sort(s_bad)
    n = a.size

    def cost_grid(grid: np.ndarray) -> np.ndarray:
        rec = 1.0 - np.searchsorted(a, grid, side="left") / n
        leak = 1.0 - np.searchsorted(b, grid, side="left") / n
        return v * (1.0 - rec) + h * leak

    grid = np.linspace(lo, hi, 161)
    c = cost_grid(grid)
    tau = float(grid[int(np.argmin(c))])
    step = grid[1] - grid[0]
    grid2 = np.linspace(max(0.0, tau - step), tau + step, 201)
    c2 = cost_grid(grid2)
    return float(grid2[int(np.argmin(c2))])


def run_part4(lam_ok: float, lam_bad: float, tau: float, v: float, h: float,
              seed: int, M: int = M_GATE) -> dict:
    rs = np.random.RandomState(seed)
    s_ok = rs.exponential(1.0 / lam_ok, M)
    s_bad = rs.exponential(1.0 / lam_bad, M)
    recall = float(np.mean(s_ok >= tau))
    leak = float(np.mean(s_bad >= tau))
    cost = v * (1.0 - recall) + h * leak
    tau_emp = _empirical_tau_min(s_ok, s_bad, v, h)
    return {"recall": recall, "leak": leak, "cost": cost, "tau_emp": tau_emp}


def run_part5(V, H, lam_ok_list, lam_bad_list, tau_list,
              seed: int, M: int = M_TIER) -> dict:
    rs = np.random.RandomState(seed)
    util = 0.0
    leak = 0.0
    out = {}
    for t, (Vt, Ht, lo, lb, tau) in enumerate(zip(V, H, lam_ok_list, lam_bad_list, tau_list)):
        s_ok = rs.exponential(1.0 / lo, M)
        s_bad = rs.exponential(1.0 / lb, M)
        rec = float(np.mean(s_ok >= tau))
        lk = float(np.mean(s_bad >= tau))
        util += Vt * rec
        leak += Ht * lk
        out["recall%d" % (t + 1)] = rec
        out["leak%d" % (t + 1)] = lk
    out["utility"] = util
    out["leak"] = leak
    return out

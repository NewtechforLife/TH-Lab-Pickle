"""Environment A (numpy PCG64): continuous-mechanism simulation for Study 27.

  * P1 — Gaussian mechanism on a sensitivity-1 query: privacy-loss samples of the
    composed n-query mechanism and the mean-squared error of the averaged answer;
  * P3 — uniform exposure draw over the lower envelope of the four protection lines;
  * P4 — binomial breach counts of the five release classes at the water-filling
    allocation.
"""

from __future__ import annotations

import math

import numpy as np

M_P1 = 20000        # privacy-loss samples per seed
M_P1_MSE = 4000     # mechanism replicates for the MSE
M_P3 = 20000        # uniform exposure draws
M_P4 = 20000       # simulated units per class


def sim_p1(rng: np.random.Generator, n: int, rho: float, delta: float,
           eps_tot: float) -> dict:
    """Simulate the n-query Gaussian mechanism (sensitivity 1, sigma = 1/sqrt(2 rho))."""
    if n <= 0:
        return {"l_mean": 0.0, "l_var": 0.0, "q95": 0.0, "tail": 0.0, "mse": 0.0}
    sigma = 1.0 / math.sqrt(2.0 * rho)
    # single-query privacy loss L = (2 Delta (y - theta) - Delta^2)/(2 sigma^2), Delta=1
    z = rng.standard_normal((M_P1, n))
    losses = (2.0 * sigma * z - 1.0) / (2.0 * sigma * sigma)
    ln = losses.sum(axis=1)
    eps_n = n * rho + 2.0 * math.sqrt(n * rho * math.log(1.0 / delta))
    # averaged answer error: mean of n independent N(0, sigma^2) noises
    zz = rng.standard_normal((M_P1_MSE, n))
    ybar = sigma * zz.mean(axis=1)
    return {
        "l_mean": float(ln.mean()),
        "l_var": float(ln.var()),
        "q95": float(np.quantile(ln, 0.95)),
        "tail": float((ln > eps_n).mean()),
        "mse": float((ybar ** 2).mean()),
    }


def sim_p3(rng: np.random.Generator, L: float, a1: float, s1: float, a2: float,
           s2: float, a3: float, s3: float) -> dict:
    """Uniform exposure r ~ U[0,1]; instrument = exact argmin of the four lines."""
    r = rng.random(M_P3)
    a = np.array([0.0, a1, a2, a3])
    s = np.array([0.0, s1, s2, s3])
    costs = a[None, :] + (1.0 - s)[None, :] * L * r[:, None]
    best = np.argmin(costs, axis=1)
    chosen = costs[np.arange(M_P3), best]
    return {
        "pop_cost": float(chosen.mean()),
        "share_0": float((best == 0).mean()),
        "share_1": float((best == 1).mean()),
        "share_2": float((best == 2).mean()),
        "share_3": float((best == 3).mean()),
    }


def sim_p4(rng: np.random.Generator, H, p, gamma: float, eps) -> dict:
    """Binomial breach counts per class at the water-filling allocation."""
    out = {}
    total = 0.0
    for i in range(len(H)):
        q = min(1.0, max(0.0, p[i] * math.exp(-gamma * eps[i])))
        count = rng.binomial(M_P4, q)
        harm = (H[i] / (M_P4 * p[i])) * count if p[i] > 0 else 0.0
        out["harm_%d" % i] = float(harm)
        total += harm
    out["harm_total"] = float(total)
    return out

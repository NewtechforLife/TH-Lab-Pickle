"""Environment A — memory-lifecycle simulator (numpy PCG64, default_rng).

Part 1 (linear salience, Proposition 1): each of M paths is a memory item whose
salience is multiplied by rho and, on an independent Bernoulli(p) retrieval,
by an extra factor (1 + beta*alpha).  The simulator measures mean final
salience, mean log-growth rate and the discounted cumulative salience.

Part 2 (saturating attention, Proposition 2): M initial saliences are drawn
log-uniformly on [c*lo_scale, c*hi_scale] and iterated under the deterministic
map x <- rho x (1 + beta*alpha*p*x/(x+c)); a path "persists" if x_T > x_0.

Part 3 (cascade erasure, Proposition 3): Galton-Watson provenance trees with
Pois(b) children per node, content fraction sigma per generation and an
independently recorded provenance edge with probability c.  Deleting the root
and every node reachable through recorded edges up to depth D leaves residual
content (sum of masses of non-reachable nodes at depths 1..H).
"""

from __future__ import annotations

import numpy as np

# Part 1 constants
T_STEPS = 60               # salience steps per path
M_PATHS = 2000             # paths per seed

# Part 2 constants
T_STEPS_P2 = 200           # map iterations
M_P2 = 400                 # initial saliences per seed
LO_SCALE = 0.1             # log-uniform initial salience range [0.1c, 10c]
HI_SCALE = 10.0

# Part 3 constants
TREES_PER_SEED = 12
H_GEN = 40


def run_part1(p: float, rho: float, alpha: float, beta: float, gamma: float,
              seed: int, T: int = T_STEPS, M: int = M_PATHS, x0: float = 1.0) -> dict:
    rng = np.random.default_rng(seed)
    x = np.full(M, float(x0), dtype=float)
    acc = x.copy()                      # t = 0 term
    pw = 1.0
    for _ in range(T):
        b = rng.random(M) < p
        x *= rho * (1.0 + beta * alpha * b)
        pw *= gamma
        acc += pw * x
    return {
        "mean_final": float(x.mean()),
        "mean_lograte": float(np.mean(np.log(x / x0)) / T),
        "mean_disc": float(acc.mean()),
        "frac_grown": float(np.mean(x > x0)),
    }


def run_part2(p: float, rho: float, alpha: float, c: float, beta: float, seed: int,
              T: int = T_STEPS_P2, M: int = M_P2,
              lo_scale: float = LO_SCALE, hi_scale: float = HI_SCALE) -> dict:
    rng = np.random.default_rng(seed)
    u = rng.random(M)
    x = c * lo_scale * (hi_scale / lo_scale) ** u
    x0 = x.copy()
    for _ in range(T):
        x = rho * x * (1.0 + beta * alpha * p * x / (x + c))
    return {
        "fix_frac": float(np.mean(x > x0)),
        "mean_logchange": float(np.mean(np.log(x / x0))),
    }


def _one_tree(rng: np.random.Generator, b: float, sigma: float, c: float,
              D: int, H: int) -> tuple:
    masses = np.array([1.0], dtype=float)
    reach = np.array([True], dtype=bool)
    residual = 0.0
    total = 0.0
    for d in range(1, H + 1):
        counts = rng.poisson(b, size=masses.size)
        n = int(counts.sum())
        if n == 0:
            break
        idx = np.repeat(np.arange(masses.size), counts)
        child = masses[idx] * sigma
        total += float(child.sum())
        edge_ok = rng.random(n) < c
        if d <= D:
            child_reach = reach[idx] & edge_ok
        else:
            child_reach = np.zeros(n, dtype=bool)
        residual += float(child[~child_reach].sum())
        masses = child
        reach = child_reach
    return residual, total


def run_part3(b: float, sigma: float, c: float, D: int, H: int, seed: int,
              n_trees: int = TREES_PER_SEED) -> dict:
    rng = np.random.default_rng(seed)
    res = []
    tot = []
    for _ in range(n_trees):
        r, t = _one_tree(rng, b, sigma, c, D, H)
        res.append(r)
        tot.append(t)
    return {"residual": float(np.mean(res)), "total": float(np.mean(tot))}

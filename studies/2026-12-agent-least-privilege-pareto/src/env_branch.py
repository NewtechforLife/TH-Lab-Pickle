"""Environment B — explicit branching and gate simulator (numpy RandomState MT19937).

Part 3 (chained tool calls): one prompt injection compromises a call; every
compromised call spawns Poisson(b) secondary calls.  Each secondary call is
blocked by scope separation with probability s; a gated call (coverage g) is
caught by the human gate with probability d; a call that passes is executed and
transmits the compromise with probability tau.  R_REPS independent index cases
are simulated in parallel per seed.

Part 4 (approval fatigue): per tier, N_t = round(H_t) harm units are drawn as
independent Bernoulli(gate catches with probability g_t d_t) to confirm the
residual-harm closed form.
"""

from __future__ import annotations

import numpy as np

R_REPS = 200               # index cases per seed (part 3)
GEN_CAP = 400              # generation cap (part 3)
TOTAL_CAP = 50_000         # total compromised calls that flags an outbreak
SESSIONS = 4000            # simulated sessions per seed (part 4)


def run_part3(b: float, tau: float, s: float, g: float, d: float, seed: int,
              reps: int = R_REPS) -> dict:
    rng = np.random.RandomState(seed)
    cur = np.ones(reps, dtype=np.int64)
    total = np.ones(reps, dtype=np.int64)
    alive = np.ones(reps, dtype=bool)
    gen = 0
    while gen < GEN_CAP and alive.any():
        idx = np.where(alive)[0]
        c = cur[idx]
        n_off = rng.poisson(b * c)
        pass_scope = rng.binomial(n_off, 1.0 - s)
        pass_gate = rng.binomial(pass_scope, 1.0 - g * d)
        nxt = rng.binomial(pass_gate, tau)
        total[idx] += nxt
        cur = np.zeros_like(cur)
        cur[idx] = nxt
        alive = (cur > 0) & (total < TOTAL_CAP)
        gen += 1
    outbreak = total >= TOTAL_CAP
    capped_total = np.minimum(total, TOTAL_CAP)
    return {
        "mean_total": float(capped_total.mean()),
        "outbreak_frac": float(outbreak.mean()),
        "extinct_frac": float((~outbreak).mean()),
    }


def run_part4(lam, H, f, d0: float, lam0: float, seed: int,
              sessions: int = SESSIONS) -> dict:
    rng = np.random.RandomState(seed)
    lam = np.asarray(lam, dtype=float)
    H = np.asarray(H, dtype=float)
    f = np.asarray(f, dtype=float)
    g = np.minimum(1.0, lam / f)
    det = d0 / (1.0 + lam / lam0)
    p = g * det
    N = np.maximum(1, np.rint(H).astype(int))
    loss = np.zeros(sessions, dtype=float)
    for t in range(len(H)):
        caught = rng.binomial(int(N[t]), float(p[t]), size=sessions)
        loss += (N[t] - caught) * (H[t] / N[t])
    return {"residual": float(loss.mean())}

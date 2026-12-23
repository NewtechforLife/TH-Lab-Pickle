"""Environment B (numpy RandomState / MT19937) — the discrete-event simulator of
Study 25.

Covers the discrete-draw propositions:

  * P2 liability split: m simulated transactions with loss probability
    q0 (1 - a)(1 - u) and harm D; the measured social cost adds the care costs.
  * P3 instrument ladder: m simulated transactions per instrument at value V —
    immediate payment (bad with probability q, loss V), escrow (caught with
    probability 1 - e^{-lam tau}), staged payment (per-stage admin a V / L plus
    loss L when bad), seller bond (forfeiture draw caught ~ Bern(theta) against
    the stake B = V/theta), giving the empirical social cost of each instrument.
  * P5 noisy mediation: m simulated legitimate claims (evidence U[0,1]) and m
    simulated false claims (evidence U[0,1 - delta]) reviewed at cutoff t, giving
    the empirical true-approval rate theta, false-approval rate alpha and the
    deterrence margins.

All randomness uses numpy's RandomState (MT19937), a different generator and code
path from Environment A (numpy PCG64).
"""

from __future__ import annotations

import math

import numpy as np

M_TX = 200000
M_CLAIM = 200000


def run_split(D: float, q0: float, a: float, u: float, kA: float, kU: float,
              seed: int, m: int = M_TX) -> dict:
    """P2: simulated social cost of care (a, u) under loss probability q0(1-a)(1-u)."""
    rs = np.random.RandomState(seed)
    loss = rs.random_sample(m) < q0 * (1.0 - a) * (1.0 - u)
    rate = float(loss.mean())
    return {"acc_rate": rate,
            "J": float(0.5 * kA * a * a + 0.5 * kU * u * u + D * rate)}


def run_ladder(V: float, q: float, lam: float, f: float, d: float, tau: float,
               a_adm: float, L: float, r: float, theta: float, AB: float,
               seed: int, m: int = M_TX) -> dict:
    """P3: simulated social cost of the four instruments at value V."""
    rs = np.random.RandomState(seed)
    bad = rs.random_sample(m) < q
    # (0) immediate payment: the whole value is lost on a bad transaction
    cost_0 = float((bad * V).mean())
    # (E) escrow: friction plus caught (d) or lost (V)
    caught = rs.random_sample(m) < (1.0 - math.exp(-lam * tau))
    cost_E = float((f * tau + bad * (caught * d + (~caught) * V)).mean())
    # (S) staged payment: administration a V / L plus loss L on a bad transaction
    cost_S = float(a_adm * V / L + (bad * L).mean())
    # (B) seller bond: no fraud in equilibrium; the stake B = V / theta is held,
    # the forfeiture draw (probability theta) confirms expected forfeiture theta B = V
    forfeit_flag = rs.random_sample(m) < theta
    stake = V / theta
    cost_B = float((r / theta) * V + AB)
    return {"cost_0": cost_0, "cost_E": cost_E, "cost_S": cost_S, "cost_B": cost_B,
            "forfeit": float((forfeit_flag * stake).mean())}


def run_mediation(delta: float, t: float, V: float, S: float, c: float, cw: float,
                  zeta: float, cF: float, seed: int, m: int = M_CLAIM) -> dict:
    """P5: simulated mediation at evidence separation delta and cutoff t."""
    rs = np.random.RandomState(seed)
    legit = rs.random_sample(m)                            # U[0,1] evidence
    false = rs.random_sample(m) * max(1.0 - delta, 1e-12)  # U[0, 1-delta] evidence
    theta_hat = float((legit >= t).mean())
    alpha_hat = float((false >= t).mean())
    dc = c - cw
    return {"theta": theta_hat, "alpha": alpha_hat,
            "margin": float(theta_hat * (V + S) - zeta * alpha_hat * V - dc),
            "fmargin": float(cF - alpha_hat * V),
            "cheat_gain": float(c + alpha_hat * zeta * V
                                - (cw + theta_hat * (V + S)))}

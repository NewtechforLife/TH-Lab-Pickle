"""Environment B (numpy RandomState / MT19937) — the discrete agent-based attacker,
protocol-menu and tier-harm simulator of Study 22 (P1, P3, P4).

* Attack (P1): each of m targets is attacked at the optimal personalization
  intensity z* (or not attacked when the attacker stays out); success is Bernoulli
  with probability p(z*) and the realised profit is L (successes) minus the fixed
  and quadratic personalization cost.
* Menu (P3): each of m requests is fraudulent with probability rho.  Conditional on
  fraud, the victim complies with probability theta p0 sigma_protocol; the protocol
  friction is paid on every request.  Common random numbers (one uniform per
  fraudulent request) make compliance nested across the three protocols.
* Harm (P4): tier i suffers a harm event with probability exp(-kappa x_i) and loss
  h_i per event, so its expected harm is h_i exp(-kappa x_i).

All randomness uses numpy's RandomState (MT19937), a different generator and code
path from environment A (numpy PCG64).
"""

from __future__ import annotations

import numpy as np

M_ATTACK = 200000
M_REQ = 200000
M_HARM = 200000


def run_attack(L: float, p0: float, eta: float, z: float, cf: float, ca: float,
               enters: bool, seed: int, m: int = M_ATTACK) -> dict:
    """Simulate m targets of an attacker who enters with intensity z (else stays out)."""
    rs = np.random.RandomState(seed)
    if not enters:
        return {"success_rate": 0.0, "profit": 0.0, "attack_mass": 0.0}
    p = min(1.0, max(0.0, p0 + eta * z))
    successes = int(np.sum(rs.random_sample(m) < p))
    profit = L * successes - m * (cf + 0.5 * ca * z * z)
    return {"success_rate": successes / float(m),
            "profit": profit / float(m),
            "attack_mass": 1.0}


def run_menu(A: float, rho: float, theta: float, p0: float, sigmas, frictions,
             chosen: str, seed: int, m: int = M_REQ) -> dict:
    """Simulate m requests once and evaluate all three protocols on the same draws.

    sigmas = [sigma_W, sigma_D, sigma_P]; frictions = [f_W, f_D, f_P].
    Returns the simulated expected cost of each protocol and the chosen one's
    conditional compliance rate.
    """
    rs = np.random.RandomState(seed)
    n_fraud = int(rs.binomial(m, rho))
    u = rs.random_sample(n_fraud)
    p_base = theta * p0
    costs = {}
    comp = {}
    for name, s, f in zip(("W", "D", "P"), sigmas, frictions):
        compliant = int(np.sum(u < p_base * s))
        comp[name] = compliant / float(n_fraud) if n_fraud > 0 else 0.0
        costs[name] = A * (compliant / float(m)) + f
    return {"cost_chosen": costs[chosen], "cost_W": costs["W"], "cost_D": costs["D"],
            "cost_P": costs["P"], "compliance_chosen": comp[chosen],
            "n_fraud_rate": n_fraud / float(m)}


def run_harm(harms, x, kappa: float, seed: int, m: int = M_HARM) -> dict:
    """Simulated residual harm sum_i h_i * P(harm event in tier i)."""
    rs = np.random.RandomState(seed)
    total = 0.0
    for hi, xi in zip(harms, x):
        p = float(np.exp(-kappa * xi))
        if p >= 1.0:
            total += float(hi)
        elif p > 0.0:
            total += float(hi) * float(np.mean(rs.random_sample(m) < p))
    return {"harm": float(total)}

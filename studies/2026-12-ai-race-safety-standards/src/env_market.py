"""Environment B (numpy RandomState / MT19937) — the discrete-event simulator of Study 24.

Covers the discrete-draw propositions:

  * P2 repeated competition: m simulated paths of the infinite repeated game.  In
    period 0 the deviating firm cuts corners (accident with probability p, loss L);
    from period 1 onward both firms cut and accidents on either side arrive as
    Bernoulli(p) each period.  The discounted accident sums are sampled exactly
    through geometric inter-arrival times, so the simulated surplus of always
    auditing over deviating is unbiased for the closed form.
  * P3 regulatory instruments: m simulated firms under the instrument's equilibrium
    audit level a_z with accident probability q0 (1 - a_z); the measured social cost
    is load_mult * D * accident rate + (k/2) a_z^2 + admin.
  * P5 noisy audit and safety-washing: m simulated firms in the mixed equilibrium
    (comply with probability x*, audited with probability q*); a signal is drawn
    (false flag alpha on compliant firms, detection theta on washers) and the realised
    firm cost, compliance share, audit rate, audit net benefit and regulator cost are
    recorded.

All randomness uses numpy's RandomState (MT19937), a different generator and code
path from Environment A (numpy PCG64).
"""

from __future__ import annotations

import numpy as np

M_PATH = 200000
M_ITEM = 200000
M_FIRM = 200000


def run_repeat(V: float, c: float, p: float, L: float, F: float, delta: float, seed: int,
               m: int = M_PATH) -> dict:
    """P2: simulated discounted surplus of always auditing over deviate-then-punish."""
    rs = np.random.RandomState(seed)
    i0 = rs.random_sample(m) < p
    u_ca = V - L * i0.astype(float)
    tmax = int(np.floor(np.log(1e-12) / np.log(delta))) if delta < 1.0 else 10
    t = np.zeros(m, dtype=np.int64)
    s_own = np.zeros(m)
    s_riv = np.zeros(m)
    alive = np.ones(m, dtype=bool)
    while alive.any():
        idx = np.nonzero(alive)[0]
        gaps = rs.geometric(p, size=idx.size)
        tn = t[idx] + gaps
        s_own[idx] += delta ** tn.astype(float)
        t[idx] = tn
        alive[idx] = tn < tmax
    t = np.zeros(m, dtype=np.int64)
    alive = np.ones(m, dtype=bool)
    while alive.any():
        idx = np.nonzero(alive)[0]
        gaps = rs.geometric(p, size=idx.size)
        tn = t[idx] + gaps
        s_riv[idx] += delta ** tn.astype(float)
        t[idx] = tn
        alive[idx] = tn < tmax
    v_coop = (V - c) / (1.0 - delta)
    v_dev = u_ca + V * delta / (1.0 - delta) - L * s_own - F * s_riv
    surplus = v_coop - v_dev
    return {"surplus": float(surplus.mean()), "v_coop": float(v_coop),
            "v_dev": float(v_dev.mean())}


def run_instrument(D: float, q0: float, a: float, k: float, admin: float,
                   load_mult: float, seed: int, m: int = M_FIRM) -> dict:
    """P3: simulated social cost of one instrument at its equilibrium audit level."""
    rs = np.random.RandomState(seed)
    acc = rs.random_sample(m) < q0 * (1.0 - a)
    rate = float(acc.mean())
    return {"cost": float(load_mult * D * rate + 0.5 * k * a * a + admin),
            "acc_rate": rate}


def run_wash(qstar: float, xstar: float, c: float, cw: float, D: float, qH: float,
             qL: float, beta: float, theta: float, alpha: float, S: float, F: float,
             A: float, CF: float, seed: int, m: int = M_ITEM) -> dict:
    """P5: simulated cross-section of firms in the mixed equilibrium (q*, x*)."""
    rs = np.random.RandomState(seed)
    comp = rs.random_sample(m) < xstar
    audit = rs.random_sample(m) < qstar
    u = rs.random_sample(m)
    sig = np.where(comp, u < alpha, u < theta)
    flag = audit & sig
    accH = rs.random_sample(m) < qH
    accL = rs.random_sample(m) < qL
    cost = np.empty(m)
    cost[comp] = c + beta * D * accH[comp] + F * flag[comp]
    caught = (~comp) & flag
    cost[~comp] = cw + beta * D * accL[~comp]
    cost[caught] = cw + S + (c - cw) + beta * D * accH[caught]
    harm = np.where(comp, D * accH, np.where(caught, D * accH, D * accL))
    J = float(audit.mean() * A + harm.mean() + (flag & comp).mean() * CF)
    n_aud = int(audit.sum())
    dD = D * (qL - qH)
    audit_net = ((flag & ~comp).sum() * dD - (flag & comp).sum() * CF) / max(n_aud, 1) - A
    return {"x": float(comp.mean()), "q": float(audit.mean()),
            "cost_comply": float(cost[comp].mean()), "cost_wash": float(cost[~comp].mean()),
            "audit_net": float(audit_net), "J": J}

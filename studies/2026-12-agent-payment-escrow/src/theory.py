"""Closed-form theory for Study 25 — AI agent payments, escrow delays, liability
splits and the thresholds for buyer protection ("Who pays when the agent gets it
wrong").

Five propositions:

  P1  Immediate payment versus escrow delay: expected loss, friction and the
      optimal delay threshold.
      A transaction has value V; with probability q it is bad (fraud, wrong item
      or an unauthorised purchase made by the agent); a dispute cost d < V is paid
      whenever a bad transaction is caught before the money is released; an escrow
      delay tau >= 0 keeps the payment back, catches a bad transaction with
      probability 1 - exp(-lam tau), and costs friction f per unit of delay (for
      every transaction).  The expected cost of delay tau is

          C(tau) = f tau + q [ d (1 - e^{-lam tau}) + V e^{-lam tau} ]
                 = f tau + q d + q (V - d) e^{-lam tau},

      which is strictly convex: C'(tau) = f - lam q (V - d) e^{-lam tau} and
      C''(tau) = lam^2 q (V - d) e^{-lam tau} > 0.  With z = lam q (V - d) / f,

          tau* = 0                       if z <= 1  (immediate payment),
          tau* = (1/lam) ln z            if z > 1.

      The escrow switch value is V* = d + f/(lam q): escrow is worth a positive
      delay iff V > V*.  With a statutory cap tau_max the optimal delay is
      tau_o = min{tau*, tau_max}; the cap binds iff z >= e^{lam tau_max}, i.e.
      V >= V_cap = d + f e^{lam tau_max}/(lam q).  On the uncapped branch

          C(tau*) = q d + (f/lam) (1 + ln z),
          C(0) - C(tau*) = (f/lam) (z - 1 - ln z) > 0   for z > 1.

      For a fixed delay cap tau_max the break-even value is
      V_E = d + f tau_max / [q (1 - e^{-lam tau_max})].  Comparative statics of
      tau* (uncapped interior, z > 1): increases in V and q; decreases in d and f;
      its sign in lam is that of (1 - ln z) (negative for z > e, positive for
      1 < z < e).

  P2  Liability split among platform, agent provider and user: the care wedge and
      the moral-hazard collapse threshold.
      A bad transaction causes expected loss H = q0 D if no one acts.  The agent
      provider chooses verification care a in [0,1] at cost (k_A/2) a^2; the user
      chooses confirmation care u in [0,1] at cost (k_U/2) u^2.  The residual loss
      probability is q0 (1 - a)(1 - u).  The platform sets the split: it carries
      the share gamma of the loss itself and splits the remaining 1 - gamma
      between the provider (share s) and the user (share 1 - s), so the private
      exposure is (1 - gamma) H.  Put H_p = (1 - gamma) H; the private first-order
      conditions k_A a = s H_p (1 - u), k_U u = (1 - s) H_p (1 - a) give

          a^N(s) = s H_p [k_U - (1 - s) H_p] / [k_A k_U - s (1 - s) H_p^2],
          u^N(s) = (1 - s) H_p [k_A - s H_p] / [k_A k_U - s (1 - s) H_p^2],

      interior when s H_p < k_A and (1 - s) H_p < k_U (then both are in (0,1)).
      The social first best solves k_A a = H (1 - u), k_U u = H (1 - a):

          a^o = H (k_U - H) / (k_A k_U - H^2),  u^o = H (k_A - H) / (k_A k_U - H^2),

      interior when H < min{k_A, k_U}.  No split implements the first best: the
      two private internalisation coefficients sum to (1 - gamma) s + (1 - gamma)
      (1 - s) = 1 - gamma, while efficiency needs both coefficients equal to 1.
      Social cost J(s) = (k_A/2) a^2 + (k_U/2) u^2 + H (1 - a)(1 - u) satisfies
      J(s) > J^o for every s in [0,1] when 0 < H < min{k_A, k_U}: no split reaches
      the first best.  With k_A = k_U = k and gamma = 0 the balanced split s = 1/2 is
      the global minimiser of J(s) if and only if H/k <= 2/3 (the second derivative
      at s = 1/2 is 32 H^2 k^3 (2k - 3H) / [(2k - H)^2 (2k + H)^3], positive iff
      H < 2k/3); above H/k = 2/3 the minimising split becomes asymmetric and moves
      toward the corner s = 0 or s = 1, and J(1/2) exceeds the corner cost J(0)
      once H/k > sqrt(3) - 1.

      Participation with a set-up cost (three regimes).  Investing at all costs a
      fixed set-up cost phi_i (a confirmation flow for the user, a verification
      pipeline for the provider) and party i takes positive care only if its gain
      max_a { sigma_i H (1 - v) a - (k_i/2) a^2 } - phi_i
      = (sigma_i H (1 - v))^2 / (2 k_i) - phi_i exceeds zero, i.e. only if
      sigma_i H (1 - v) > theta_i := sqrt(2 k_i phi_i), where sigma_i is the
      party's effective share (sigma_A = s (1 - gamma), sigma_U = (1 - s)(1 - gamma))
      and v the other party's care; its best-response care is sigma_i H (1 - v)/k_i.
      In the symmetric case k_A = k_U = k, phi_A = phi_U = phi, s = 1/2, with
      platform share gamma, write H_p = (1 - gamma) H, sigma = (1 - gamma)/2 and
      theta = sqrt(2 k phi) < k.  The three regimes are:

        (i) both parties active: the symmetric interior solution of the
            first-order conditions is a^N = u^N = sigma H/(k + sigma H)
            = H_p/(2k + H_p), and it satisfies the participation constraint
            k a^N > theta if and only if

                H_p > H_col := 2 k theta / (k - theta),   theta = sqrt(2 k phi) < k;

        (ii) single-party entry: a party facing v = 0 enters iff sigma H > theta,
            i.e. H_p > 2 theta (and 2 theta < H_col whenever 0 < theta < k).  For
            2 theta < H_p <= H_col the symmetric interior solution violates
            participation (k a^N <= theta) and the equilibrium is asymmetric: one
            party alone takes care a = sigma H/k = H_p/(2k) (<= 1 for H_p <= 2k)
            and the other takes none, with

                J = H_p^2/(8k) + H (1 - H_p/(2k))

            (two mirror-image equilibria);

        (iii) zero care: for H_p <= 2 theta neither party gains strictly from
            entering alone and a = u = 0 (loss probability q0, J = H) is an
            equilibrium (unique for H_p < 2 theta; at H_p = 2 theta the lone
            entrant is indifferent).

      Above H_col the symmetric interior equilibrium exists.  A single-entrant
      equilibrium can also coexist when h(H_p) := (H_p/2)(1 - H_p/(2k)) <= theta,
      i.e. for H_p <= k - sqrt(k^2 - 4k theta) and H_p >= k + sqrt(k^2 - 4k theta)
      when theta < k/4 (for every H_p > 2 theta when theta >= k/4; for H_p > 2k the
      entrant's care is one and the other party's gain is zero), a coordination
      multiplicity that does not move the two thresholds.

  P3  Seller bond, escrow and the staged payment-limit ladder: switch thresholds in
      the transaction value V.
      The platform protects a transaction of value V (bad probability q) with one
      of four instruments, whose expected social costs are

          (0) immediate payment:            C_0(V) = q V;
          (E) escrow with cap tau_max:      C_E(V) = min_{0 <= tau <= tau_max} C(tau),
                                             with C(tau) from P1;
          (S) staged payment, per-stage cap L <= L_max:  C_S(V) = q L + a V / L,
              minimised at L* = min{L_max, sqrt(a V / q)}, so
              C_S(V) = 2 sqrt(a q V)                    if V <= V_S := q L_max^2 / a,
              C_S(V) = q L_max + (a / L_max) V          if V > V_S;
          (B) seller bond B = V / theta (forfeited on a detected fraud with
              probability theta):   C_B(V) = (r / theta) V + A_B.

      Where the escrow cap binds (V >= V_cap = d + f e^{lam tau_max}/(lam q)) the
      escrow cost is linear, C_E(V) = c0 + m_E V with
      m_E = q e^{-lam tau_max} and c0 = f tau_max + q d (1 - e^{-lam tau_max}).
      Under the ordering V* < V_cap and the constraints printed with each
      threshold, the lower envelope is a ladder in V:

          V < V*          immediate payment
          V* < V < V_ES   escrow
          V_ES < V < V_SB staged payment
          V > V_SB        seller bond

      with closed-form thresholds

          V*  = d + f / (lam q),
          V_ES = ( [sqrt(a q) + sqrt(a q - m_E c0)] / m_E )^2
                 (the larger root of C_E(V) = 2 sqrt(a q V) on the capped-escrow,
                  interior-staged branch; needs a q > m_E c0 and V_ES >= V_cap),
          V_SB = (A_B - q L_max) / (a / L_max - r / theta)
                 (needs a/L_max > r/theta, A_B > q L_max and V_SB >= V_S).

      The condition ensuring escrow precedes staged payment is
      C_S(V*) > q V*  <=>  a > q V*/4; ensuring staged has the smaller asymptotic
      slope than capped escrow is a/L_max < q e^{-lam tau_max}; and the bond must
      have the smallest slope, r/theta < a/L_max.

  P4  Asymmetric agents, transaction volume and risk, and KKT water-filling of the
      dispute-mediation budget.
      (a) N agent classes hold volumes n_i and bad-transaction probabilities q_i
      with common harm D per bad transaction: exposure H_i = D n_i q_i, care cost
      (k_i/2) a_i^2 and private liability share beta.  Choices decouple:
      a_i^N = min{1, beta H_i / k_i} against a_i^o = min{1, H_i / k_i}.  In the
      interior regime H_i/k_i <= 1 the gap is a_i^o - a_i^N = (1 - beta) H_i/k_i;
      for 1 < H_i/k_i <= 1/beta the social audit is capped at 1 and the gap is
      1 - beta H_i/k_i; for H_i/k_i >= 1/beta both are 1 and the gap is 0; in
      general a_i^o - a_i^N = min{1, H_i/k_i} - min{1, beta H_i/k_i}.  The audit
      leader is the class with the largest risk-to-cost ratio H_i/k_i, not
      necessarily the largest volume; in the interior regime the audit ratio is
      (H_i/k_i)/(H_j/k_j) and a_i^N increases in beta, D, n_i and q_i and
      decreases in k_i.
      (b) A dispute-mediation budget B is split over effort e_i >= 0 across the
      same N classes; residual dispute loss is W_i e^{-gamma e_i} (W_i = H_i), so
      the mediator minimises sum_i W_i e^{-gamma e_i} subject to sum_i e_i <= B.
      With x_i = gamma H_i the KKT water-filling solution is

          e_i* = max{0, (1/gamma) ln(x_i / mu)},   residuals mu/gamma on the active set,
          A = {i : x_i > mu},   mu = (prod_{i in A} x_i)^{1/|A|} e^{-gamma B/|A|},

      with mu chosen so that sum_i e_i* = B; prevented loss is
      sum_{i in A} (H_i - mu/gamma).  x_i is increasing in gamma, D, n_i, q_i.

  P5  Noisy dispute mediation, malicious sellers and friendly fraud: the separating
      equilibrium threshold.
      A seller is honest (cost c) or malicious (saves Delta c = c - c_w by taking
      the payment and delivering nothing).  A cheated buyer files a legitimate
      claim; with the ex-ante rate zeta an opportunistic buyer of an honest
      seller files a false claim (friendly fraud) at cost c_F.  The mediator
      reviews at intensity q which produces evidence separation
      delta(q) = 1 - e^{-kappa q}; the evidence e is U[0,1] under a legitimate
      claim and U[0, 1 - delta] under a false claim, and the mediator approves
      when e >= t.  Hence

          theta(t, delta) = 1 - t,   alpha(t, delta) = 1 - t/(1 - delta)  (t <= 1 - delta),

      i.e. the ROC line theta = delta + (1 - delta) alpha.  Cheating is deterred
      iff theta (V + S) >= Delta c + zeta alpha V, where S is the penalty and V
      the refund restored to the buyer; friendly fraud is deterred iff alpha <=
      alpha_F := c_F / V.  Setting alpha = alpha_F gives the highest deterrence
      theta = delta + (1 - delta) alpha_F, so separation (all sellers honest, no
      friendly fraud) exists iff

          theta_req := (Delta c + zeta c_F) / (V + S) <= delta + (1 - delta) alpha_F
          <=>   q >= q* := (1/kappa) ln[ (1 - alpha_F) / (1 - theta_req) ]
                (when theta_req > alpha_F; q* = 0 otherwise),

      and the separating cutoff is t* = (1 - delta*) (1 - alpha_F) with
      delta* = (theta_req - alpha_F)/(1 - alpha_F) = delta(q*).  At q >= q* a
      seller is honest iff q >= q* and the buyer files no false claim; at q < q*
      the mediator cannot reach both conditions at once.  q* increases in
      Delta c, zeta and kappa^{-1}, and decreases in S, c_F and V (evaluated at
      the baseline, where theta_req > alpha_F).

All parameters are illustrative settings, not estimates of any real system.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Sequence, Tuple


# ---------------------------------------------------------------------------
# parameters
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Params:
    # P1 — escrow delay (immediate payment vs escrow)
    V: float = 400.0
    q: float = 0.05
    lam: float = 0.8
    f: float = 2.0
    d: float = 20.0
    taumax: float = 4.0
    # P2 — liability split
    H2: float = 60.0
    kA2: float = 100.0
    kU2: float = 100.0
    s2: float = 0.5
    gamma2: float = 0.0
    phi2: float = 2.0
    # P3 — instrument ladder (escrow shares q, lam, f, d)
    q3: float = 0.05
    lam3: float = 0.8
    f3: float = 2.0
    d3: float = 20.0
    taumax3: float = 2.0
    a3: float = 1.5
    Lmax3: float = 250.0
    r3: float = 0.001
    th3: float = 0.5
    AB3: float = 25.0
    V3: float = 1000.0
    # P4 — asymmetric agents and mediation budget
    D4: float = 100.0
    n4: Tuple[float, ...] = (900.0, 600.0, 300.0, 120.0, 60.0)
    q4: Tuple[float, ...] = (0.008, 0.012, 0.015, 0.025, 0.04)
    k4: Tuple[float, ...] = (1500.0, 1200.0, 1000.0, 800.0, 600.0)
    beta4: float = 0.4
    gamma4: float = 0.05
    B4: float = 60.0
    # P5 — noisy mediation, malicious sellers, friendly fraud
    V5: float = 100.0
    S5: float = 40.0
    c5: float = 30.0
    cw5: float = 5.0
    cF5: float = 8.0
    zeta5: float = 0.30
    kappa5: float = 1.0

    def as_dict(self) -> Dict:
        d = asdict(self)
        for key in ("n4", "q4", "k4"):
            d[key] = list(d[key])
        return d


P = Params()


# ===========================================================================
# P1 — immediate payment versus escrow delay
# ===========================================================================
def p1_z(V: float, q: float, lam: float, f: float, d: float) -> float:
    """Interaction ratio z = lam q (V - d) / f; tau* > 0 iff z > 1."""
    return lam * q * (V - d) / f


def p1_tau_star(V: float, q: float, lam: float, f: float, d: float) -> float:
    """Optimal escrow delay without a cap: 0 if z <= 1, else ln(z)/lam."""
    z = p1_z(V, q, lam, f, d)
    if z <= 1.0:
        return 0.0
    return math.log(z) / lam


def p1_tau_opt(V: float, q: float, lam: float, f: float, d: float,
               taumax: float) -> float:
    """Optimal escrow delay with statutory cap tau_max: min{tau*, tau_max}."""
    return min(p1_tau_star(V, q, lam, f, d), taumax)


def p1_cost(V: float, q: float, lam: float, f: float, d: float, tau: float) -> float:
    """Expected cost C(tau) of an escrow delay tau."""
    return f * tau + q * (d + (V - d) * math.exp(-lam * tau))


def p1_cost_opt(V: float, q: float, lam: float, f: float, d: float,
                taumax: float) -> float:
    """Expected cost at the optimal capped delay tau_o = min{tau*, tau_max}."""
    return p1_cost(V, q, lam, f, d, p1_tau_opt(V, q, lam, f, d, taumax))


def p1_cost_immediate(V: float, q: float) -> float:
    """Expected cost of immediate payment C(0) = q V."""
    return q * V


def p1_saving(V: float, q: float, lam: float, f: float, d: float,
              taumax: float) -> float:
    """Cost saved by optimal escrow: C(0) - C(tau_o); zero when tau_o = 0."""
    return p1_cost_immediate(V, q) - p1_cost_opt(V, q, lam, f, d, taumax)


def p1_saving_interior(V: float, q: float, lam: float, f: float, d: float) -> float:
    """Uncapped saving (f/lam)(z - 1 - ln z) for z > 1, else 0."""
    z = p1_z(V, q, lam, f, d)
    if z <= 1.0:
        return 0.0
    return (f / lam) * (z - 1.0 - math.log(z))


def p1_cost_star(V: float, q: float, lam: float, f: float, d: float) -> float:
    """Uncapped optimal cost qd + (f/lam)(1 + ln z) for z > 1, else qV."""
    z = p1_z(V, q, lam, f, d)
    if z <= 1.0:
        return q * V
    return q * d + (f / lam) * (1.0 + math.log(z))


def p1_V_star(d: float, f: float, lam: float, q: float) -> float:
    """Escrow switch value: positive delay iff V > d + f/(lam q)."""
    return d + f / (lam * q)


def p1_V_cap(d: float, f: float, lam: float, q: float, taumax: float) -> float:
    """Value above which the delay cap binds: d + f e^{lam taumax}/(lam q)."""
    return d + f * math.exp(lam * taumax) / (lam * q)


def p1_V_breakeven(d: float, f: float, lam: float, q: float, taumax: float) -> float:
    """Break-even value of a fixed delay taumax: d + f taumax/[q(1 - e^{-lam taumax})]."""
    return d + f * taumax / (q * (1.0 - math.exp(-lam * taumax)))


def p1_foc(V: float, q: float, lam: float, f: float, d: float, tau: float) -> float:
    """First-order residual C'(tau) = f - lam q (V - d) e^{-lam tau}."""
    return f - lam * q * (V - d) * math.exp(-lam * tau)


def p1_capped(V: float, q: float, lam: float, f: float, d: float,
              taumax: float) -> bool:
    """True when the cap binds (tau* >= tau_max)."""
    return p1_tau_star(V, q, lam, f, d) >= taumax


# ===========================================================================
# P2 — liability split and moral-hazard collapse
# ===========================================================================
def p2_theta(k: float, phi: float) -> float:
    """Participation threshold theta = sqrt(2 k phi)."""
    return math.sqrt(2.0 * k * phi)


def p2_H_col(k: float, phi: float) -> float:
    """Symmetric participation threshold H_col = 2 k theta / (k - theta), theta < k.

    Finite and positive only when theta = sqrt(2 k phi) < k; the single-entry
    threshold is 2 theta and 2 theta < H_col whenever 0 < theta < k.
    """
    th = p2_theta(k, phi)
    if th >= k:
        return float("inf")
    return 2.0 * k * th / (k - th)


def p2_interior(H: float, kA: float, kU: float, s: float, gamma: float) -> bool:
    """Interior domain of the private closed form: s H_p < k_A, (1-s) H_p < k_U."""
    Hp = (1.0 - gamma) * H
    return (s * Hp < kA) and ((1.0 - s) * Hp < kU)


def p2_opt_interior(H: float, kA: float, kU: float) -> bool:
    """Interior domain of the first best: H < min{k_A, k_U}."""
    return H < min(kA, kU)


def p2_care(H: float, kA: float, kU: float, s: float,
            gamma: float) -> Tuple[float, float]:
    """Private equilibrium care (a^N, u^N); valid in the interior domain."""
    Hp = (1.0 - gamma) * H
    det = kA * kU - s * (1.0 - s) * Hp * Hp
    a = s * Hp * (kU - (1.0 - s) * Hp) / det
    u = (1.0 - s) * Hp * (kA - s * Hp) / det
    return a, u


def p2_opt(H: float, kA: float, kU: float) -> Tuple[float, float]:
    """First-best care (a^o, u^o); valid when H < min{k_A, k_U}."""
    det = kA * kU - H * H
    a = H * (kU - H) / det
    u = H * (kA - H) / det
    return a, u


def p2_cost(H: float, kA: float, kU: float, a: float, u: float) -> float:
    """Social cost J = (k_A/2) a^2 + (k_U/2) u^2 + H (1 - a)(1 - u)."""
    return 0.5 * kA * a * a + 0.5 * kU * u * u + H * (1.0 - a) * (1.0 - u)


def p2_J(H: float, kA: float, kU: float, s: float, gamma: float) -> float:
    """Social cost at the private equilibrium of split s."""
    a, u = p2_care(H, kA, kU, s, gamma)
    return p2_cost(H, kA, kU, a, u)


def p2_J_opt(H: float, kA: float, kU: float) -> float:
    """First-best social cost."""
    a, u = p2_opt(H, kA, kU)
    return p2_cost(H, kA, kU, a, u)


def p2_foc_provider(H: float, kA: float, kU: float, s: float, gamma: float,
                    a: float, u: float) -> float:
    """Provider FOC residual k_A a - s (1 - gamma) H (1 - u)."""
    return kA * a - s * (1.0 - gamma) * H * (1.0 - u)


def p2_foc_user(H: float, kA: float, kU: float, s: float, gamma: float,
                a: float, u: float) -> float:
    """User FOC residual k_U u - (1 - s)(1 - gamma) H (1 - a)."""
    return kU * u - (1.0 - s) * (1.0 - gamma) * H * (1.0 - a)


def p2_active(H: float, kA: float, kU: float, s: float, gamma: float,
              phiA: float, phiU: float) -> Tuple[bool, bool]:
    """Interior-formula participation: k_A a^N > theta_A and k_U u^N > theta_U.

    These booleans say whether the symmetric interior solution (a^N, u^N) satisfies
    each party's participation constraint; they are NOT the equilibrium regime.  When
    the interior formula fails, the equilibrium is the single-entrant profile or zero
    care (see p2_equilibrium).
    """
    a, u = p2_care(H, kA, kU, s, gamma)
    ok_a = kA * a > p2_theta(kA, phiA)
    ok_u = kU * u > p2_theta(kU, phiU)
    return ok_a, ok_u


def p2_single_entry(H: float, kA: float, kU: float, s: float, gamma: float,
                    phiA: float, phiU: float) -> Dict[str, float]:
    """Single-entrant margins sigma_i H - theta_i and the care each party takes alone."""
    sigA = s * (1.0 - gamma)
    sigU = (1.0 - s) * (1.0 - gamma)
    return {"entry_A": sigA * H - p2_theta(kA, phiA),
            "entry_U": sigU * H - p2_theta(kU, phiU),
            "a_alone": min(1.0, sigA * H / kA) if kA > 0.0 else 0.0,
            "u_alone": min(1.0, sigU * H / kU) if kU > 0.0 else 0.0,
            "sigma_A": sigA, "sigma_U": sigU}


def p2_equilibrium(H: float, kA: float, kU: float, s: float, gamma: float,
                   phiA: float, phiU: float, tol: float = 1e-9) -> Dict[str, object]:
    """Participation-consistent equilibrium of the P2 set-up-cost game.

    Candidates: the both-active symmetric interior profile (a^N, u^N), valid when
    k_A a^N - theta_A >= -tol and k_U u^N - theta_U >= -tol; zero care (0, 0),
    valid when neither single-entry margin sigma_i H - theta_i exceeds tol; and the
    single-entrant profiles (a_alone, 0) and (0, u_alone), valid when the entrant's
    margin is >= -tol and the other party's gain given the entrant's care does not
    exceed theta.  Selection: 'both' if valid, else 'zero' if valid, else 'asym'
    (party A if valid, otherwise U), else 'interior_only'.  boundary=1 marks a weak
    (indifferent-participation) case.  a_eq, u_eq, J_eq are the equilibrium care and
    social cost; the set-up cost phi is not included in J (as in J(s)).
    """
    a, u = p2_care(H, kA, kU, s, gamma)
    thA, thU = p2_theta(kA, phiA), p2_theta(kU, phiU)
    se = p2_single_entry(H, kA, kU, s, gamma, phiA, phiU)
    sigA, sigU = se["sigma_A"], se["sigma_U"]
    part_A, part_U = kA * a - thA, kU * u - thU
    entry_A, entry_U = se["entry_A"], se["entry_U"]
    a_alone, u_alone = se["a_alone"], se["u_alone"]
    both = (part_A >= -tol) and (part_U >= -tol) and (0.0 <= a <= 1.0) and (0.0 <= u <= 1.0)
    zero = (entry_A <= tol) and (entry_U <= tol)
    other_A = sigU * H * (1.0 - a_alone) - thU       # U's gain given A alone
    other_U = sigA * H * (1.0 - u_alone) - thA       # A's gain given U alone
    asym_A = (entry_A >= -tol) and (other_A <= tol)
    asym_U = (entry_U >= -tol) and (other_U <= tol)
    if both:
        regime, a_eq, u_eq = "both", a, u
        boundary = (abs(part_A) <= tol) or (abs(part_U) <= tol)
    elif zero:
        regime, a_eq, u_eq = "zero", 0.0, 0.0
        boundary = (abs(entry_A) <= tol) or (abs(entry_U) <= tol)
    elif asym_A:
        regime, a_eq, u_eq = "asym", a_alone, 0.0
        boundary = (abs(entry_A) <= tol) or (abs(other_A) <= tol)
    elif asym_U:
        regime, a_eq, u_eq = "asym", 0.0, u_alone
        boundary = (abs(entry_U) <= tol) or (abs(other_U) <= tol)
    else:
        regime, a_eq, u_eq, boundary = "interior_only", a, u, False
    return {"regime": regime, "boundary": 1 if boundary else 0,
            "a_eq": float(a_eq), "u_eq": float(u_eq),
            "J_eq": float(p2_cost(H, kA, kU, a_eq, u_eq)),
            "part_A": float(part_A), "part_U": float(part_U),
            "entry_A": float(entry_A), "entry_U": float(entry_U),
            "a_alone": float(a_alone), "u_alone": float(u_alone),
            "both": bool(both), "zero": bool(zero),
            "asym_A": bool(asym_A), "asym_U": bool(asym_U)}


def p2_opt_split(H: float, kA: float, kU: float, gamma: float = 0.0) -> float:
    """Split s in (0,1) minimising J(s) for interior parameters (golden section)."""
    lo, hi = 1e-6, 1.0 - 1e-6
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    c = hi - gr * (hi - lo)
    d = lo + gr * (hi - lo)
    fc, fd = p2_J(H, kA, kU, c, gamma), p2_J(H, kA, kU, d, gamma)
    for _ in range(200):
        if fc < fd:
            hi, d, fd = d, c, fc
            c = hi - gr * (hi - lo)
            fc = p2_J(H, kA, kU, c, gamma)
        else:
            lo, c, fc = c, d, fd
            d = lo + gr * (hi - lo)
            fd = p2_J(H, kA, kU, d, gamma)
    return 0.5 * (lo + hi)


# ===========================================================================
# P3 — seller bond, escrow and the staged payment-limit ladder
# ===========================================================================
def p3_cost_immediate(V: float, q: float) -> float:
    """Instrument (0): immediate payment, C_0(V) = q V."""
    return q * V


def p3_cost_escrow(V: float, q: float, lam: float, f: float, d: float,
                   taumax: float) -> float:
    """Instrument (E): escrow with cap taumax, C_E(V) = min_{tau<=taumax} C(tau)."""
    return p1_cost_opt(V, q, lam, f, d, taumax)


def p3_stage_limit(V: float, q: float, a: float, Lmax: float) -> float:
    """Optimal per-stage cap L* = min{L_max, sqrt(a V / q)} (V > 0, q > 0)."""
    if V <= 0.0 or q <= 0.0:
        return Lmax
    return min(Lmax, math.sqrt(a * V / q))


def p3_cost_staged(V: float, q: float, a: float, Lmax: float) -> float:
    """Instrument (S): staged payment, C_S(V) = q L* + a V / L*."""
    L = p3_stage_limit(V, q, a, Lmax)
    return q * L + a * V / L


def p3_cost_staged_closed(V: float, q: float, a: float, Lmax: float) -> float:
    """Closed form C_S = 2 sqrt(a q V) below V_S and linear above."""
    V_S = p3_V_S(q, a, Lmax)
    if V <= V_S:
        return 2.0 * math.sqrt(a * q * V)
    return q * Lmax + (a / Lmax) * V


def p3_cost_bond(V: float, r: float, theta: float, AB: float) -> float:
    """Instrument (B): seller bond, C_B(V) = (r/theta) V + A_B."""
    return (r / theta) * V + AB


def p3_costs(V: float, q: float, lam: float, f: float, d: float, taumax: float,
             a: float, Lmax: float, r: float, theta: float, AB: float) -> Dict[str, float]:
    """Costs of the four instruments at value V."""
    return {"0": p3_cost_immediate(V, q),
            "E": p3_cost_escrow(V, q, lam, f, d, taumax),
            "S": p3_cost_staged(V, q, a, Lmax),
            "B": p3_cost_bond(V, r, theta, AB)}


def p3_choice(V: float, q: float, lam: float, f: float, d: float, taumax: float,
              a: float, Lmax: float, r: float, theta: float, AB: float) -> str:
    """Cost-minimising instrument ('0', 'E', 'S' or 'B')."""
    c = p3_costs(V, q, lam, f, d, taumax, a, Lmax, r, theta, AB)
    return min(c, key=lambda z: (c[z], "0ESB".index(z)))


def p3_V_esc(d: float, f: float, lam: float, q: float) -> float:
    """Escrow switch value V* = d + f/(lam q) (same as p1_V_star)."""
    return d + f / (lam * q)


def p3_V_cap(d: float, f: float, lam: float, q: float, taumax: float) -> float:
    """Value above which the escrow cap binds (same as p1_V_cap)."""
    return d + f * math.exp(lam * taumax) / (lam * q)


def p3_V_S(q: float, a: float, Lmax: float) -> float:
    """Value above which the per-stage cap L_max binds: q L_max^2 / a."""
    return q * Lmax * Lmax / a


def p3_escrow_capped_slope(q: float, lam: float, taumax: float) -> float:
    """Slope m_E = q e^{-lam taumax} of the capped escrow cost."""
    return q * math.exp(-lam * taumax)


def p3_escrow_capped_intercept(q: float, f: float, d: float, lam: float,
                               taumax: float) -> float:
    """Intercept c0 = f taumax + q d (1 - e^{-lam taumax}) of the capped escrow cost."""
    return f * taumax + q * d * (1.0 - math.exp(-lam * taumax))


def p3_V_ES(q: float, f: float, d: float, lam: float, taumax: float, a: float) -> float:
    """Escrow-to-staged switch: larger root of c0 + m_E V = 2 sqrt(a q V).

    Valid when a q > m_E c0 and the root lies in the capped-escrow and
    interior-staged branches (V_ES >= V_cap and V_ES <= V_S).
    """
    mE = p3_escrow_capped_slope(q, lam, taumax)
    c0 = p3_escrow_capped_intercept(q, f, d, lam, taumax)
    disc = a * q - mE * c0
    if disc <= 0.0 or mE <= 0.0:
        return float("nan")
    u = (math.sqrt(a * q) + math.sqrt(disc)) / mE
    return u * u


def p3_V_SB(q: float, a: float, Lmax: float, r: float, theta: float,
            AB: float) -> float:
    """Staged-to-bond switch: (A_B - q L_max) / (a/L_max - r/theta)."""
    denom = a / Lmax - r / theta
    if denom <= 0.0:
        return float("nan")
    return (AB - q * Lmax) / denom


# ===========================================================================
# P4 — asymmetric agents and KKT water-filling
# ===========================================================================
def p4_harm(D: float, n: float, q: float) -> float:
    """Exposure of one agent class: H = D n q."""
    return D * n * q


def p4_audit_N(H: float, k: float, beta: float) -> float:
    """Agent's own audit care a^N = min{1, beta H/k}."""
    return min(1.0, beta * H / k)


def p4_audit_opt(H: float, k: float) -> float:
    """Socially optimal audit care a^o = min{1, H/k}."""
    return min(1.0, H / k)


def p4_gap(H: float, k: float, beta: float) -> float:
    """Gap a^o - a^N = min{1, H/k} - min{1, beta H/k}."""
    return p4_audit_opt(H, k) - p4_audit_N(H, k, beta)


def p4_gap_piecewise(H: float, k: float, beta: float) -> float:
    """Gap written as (1-beta) H/k (interior), 1 - beta H/k (capped), 0 above 1/beta."""
    r = H / k
    if r <= 1.0:
        return (1.0 - beta) * r
    if r <= 1.0 / beta:
        return 1.0 - beta * r
    return 0.0


def p4_ratio(i: int, j: int, H: Sequence[float], k: Sequence[float],
             beta: float) -> float:
    """Audit ratio a_i^N / a_j^N (interior)."""
    return p4_audit_N(H[i], k[i], beta) / p4_audit_N(H[j], k[j], beta)


def p4b_x(H: float, gamma: float) -> float:
    """Water-filling index x_i = gamma H_i."""
    return gamma * H


def p4b_active(xs: Sequence[float], mu: float) -> List[int]:
    """Active set A = {i : x_i > mu}."""
    return [i for i, x in enumerate(xs) if x > mu]


def p4b_mu(xs: Sequence[float], gamma: float, B: float) -> float:
    """Water level mu solving sum_i max{0, ln(x_i/mu)/gamma} = B."""
    order = sorted(range(len(xs)), key=lambda i: xs[i], reverse=True)
    n = len(xs)
    for m in range(1, n + 1):
        act = order[:m]
        if any(xs[i] <= 0.0 for i in act):
            continue
        logmu = sum(math.log(xs[i]) for i in act) / m - gamma * B / m
        mu = math.exp(logmu)
        nxt = xs[order[m]] if m < n else 0.0
        if all(xs[i] > mu for i in act) and nxt <= mu:
            return mu
    return 0.0


def p4b_mu_closed(xs: Sequence[float], gamma: float, B: float) -> float:
    """Same water level from the closed form on the active set of the solver."""
    mu = p4b_mu(xs, gamma, B)
    act = p4b_active(xs, mu)
    if not act:
        return 0.0
    logmu = sum(math.log(xs[i]) for i in act) / len(act) - gamma * B / len(act)
    return math.exp(logmu)


def p4b_effort(x: float, mu: float, gamma: float) -> float:
    """Mediation effort e_i* = max{0, ln(x_i/mu)/gamma}."""
    if x <= mu or mu <= 0.0:
        return 0.0
    return math.log(x / mu) / gamma


def p4b_budget(xs: Sequence[float], mu: float, gamma: float) -> float:
    """Total effort sum_i e_i* at water level mu."""
    return sum(p4b_effort(x, mu, gamma) for x in xs)


def p4b_residual(xs: Sequence[float], mu: float, gamma: float) -> float:
    """Residual dispute loss: mu/gamma on the active set, x_i/gamma off it."""
    return sum((mu / gamma if x > mu else x / gamma) for x in xs)


def p4b_prevented(xs: Sequence[float], mu: float, gamma: float) -> float:
    """Prevented dispute loss sum_{x_i > mu} (H_i - mu/gamma)."""
    return sum(max(0.0, x / gamma - mu / gamma) for x in xs)


# ===========================================================================
# P5 — noisy mediation, malicious sellers and friendly fraud
# ===========================================================================
def p5_alpha_F(cF: float, V: float) -> float:
    """Highest false-approval rate that deters friendly fraud: c_F / V."""
    return cF / V


def p5_theta_req(dc: float, zeta: float, cF: float, V: float, S: float) -> float:
    """Deterrence required at alpha = alpha_F: (Delta c + zeta c_F)/(V + S)."""
    return (dc + zeta * cF) / (V + S)


def p5_delta_star(dc: float, zeta: float, cF: float, V: float, S: float) -> float:
    """Evidence separation needed for a separating equilibrium (>= 0)."""
    aF = p5_alpha_F(cF, V)
    tr = p5_theta_req(dc, zeta, cF, V, S)
    if aF >= 1.0:
        return float("nan")
    return max(0.0, (tr - aF) / (1.0 - aF))


def p5_q_star(dc: float, zeta: float, cF: float, V: float, S: float,
              kappa: float) -> float:
    """Minimum review intensity q* = (1/kappa) ln[(1-alpha_F)/(1-theta_req)]."""
    aF = p5_alpha_F(cF, V)
    tr = p5_theta_req(dc, zeta, cF, V, S)
    if aF >= 1.0:
        return float("nan")
    if tr <= aF:
        return 0.0
    if tr >= 1.0:
        return float("inf")
    return math.log((1.0 - aF) / (1.0 - tr)) / kappa


def p5_delta_of_q(q: float, kappa: float) -> float:
    """Evidence separation produced by review intensity q: 1 - e^{-kappa q}."""
    return 1.0 - math.exp(-kappa * q)


def p5_roc_theta(delta: float, alpha: float) -> float:
    """ROC line: theta = delta + (1 - delta) alpha."""
    return delta + (1.0 - delta) * alpha


def p5_theta_of_t(t: float) -> float:
    """True-approval probability at cutoff t: P(e >= t | legit) = 1 - t."""
    return 1.0 - t


def p5_alpha_of_t(t: float, delta: float) -> float:
    """False-approval probability at cutoff t: P(e >= t | false)."""
    if t >= 1.0 - delta:
        return 0.0
    return 1.0 - t / (1.0 - delta)


def p5_cutoff(delta: float, alpha_F: float) -> float:
    """Separating cutoff t* = (1 - delta)(1 - alpha_F)."""
    return (1.0 - delta) * (1.0 - alpha_F)


def p5_deterrence_margin(theta: float, alpha: float, dc: float, zeta: float,
                         V: float, S: float) -> float:
    """theta (V + S) - zeta alpha V - Delta c; honest sellers are sustained iff >= 0."""
    return theta * (V + S) - zeta * alpha * V - dc


def p5_friendly_margin(alpha: float, cF: float, V: float) -> float:
    """c_F - alpha V; no friendly fraud iff >= 0."""
    return cF - alpha * V


def p5_cheat_cost(theta: float, cw: float, V: float, S: float) -> float:
    """Expected cost of a malicious seller: c_w + theta (V + S)."""
    return cw + theta * (V + S)


def p5_honest_cost(c: float, alpha: float, zeta: float, V: float) -> float:
    """Expected cost of an honest seller facing friendly fraud: c + zeta alpha V."""
    return c + alpha * zeta * V


def p5_cheat_gain(theta: float, alpha: float, c: float, cw: float, zeta: float,
                  V: float, S: float) -> float:
    """Honest cost minus malicious cost: positive means cheating pays."""
    return p5_honest_cost(c, alpha, zeta, V) - p5_cheat_cost(theta, cw, V, S)

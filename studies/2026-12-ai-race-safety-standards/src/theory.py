"""Closed-form theory for Study 24 — the deployment-speed race, audit collapse and
the thresholds for shared AI safety standards ("Race to the bottom or shared standard:
early deployment competition, audit collapse and the shared safety-standard thresholds").

Five propositions:

  P1  Two-firm deployment-speed race, the audit-collapse threshold and the
      Nash-versus-social-optimum gap.
      Two firms i = 1, 2 choose safety-audit level a_i in [0, 1).  Speed is
      w_i = 1 - a_i and the market prize R is shared through the contest
      p_i = (1 - a_i) / ((1 - a_i) + (1 - a_j)).  Audit costs (k/2) a_i^2, the
      accident probability is q0 (1 - a_i), harm per accident is D, and firm i bears
      a share beta of the industry-wide expected harm beta D q0 [(1 - a_i) + (1 - a_j)].
      With H = D q0 and B = beta H, the firm's expected payoff is

          pi_i(a_i; a_j) = R (1 - a_i)/(2 - a_i - a_j) - (k/2) a_i^2
                           - beta D q0 [(1 - a_i) + (1 - a_j)],

      which is strictly concave in a_i.  The symmetric equilibrium satisfies
      -R/[4 (1 - a)] - k a + B = 0, so

          a* = 0                                   if B <= R/4   (collapse),
          a* = [(k + B) - sqrt((k - B)^2 + k R)] / (2 k)   if B > R/4.

      Audit collapses to zero when the first-mover prize covers the private expected
      harm at zero audit: R >= 4 B = 4 beta H.  The collapse boundary is independent
      of k.  Maximising total welfare W = R - (k/2)(a_1^2 + a_2^2) - H(2 - a_1 - a_2)
      gives the social optimum a^o = min{1, H/k}.  For H <= k and beta H > R/4 the gap is

          a^o - a* = [(2 - beta) H - k + sqrt((k - beta H)^2 + k R)] / (2 k) > 0,

      with welfare loss W(a^o) - W(a*) = k (a^o - a*)^2.  At R = 0 the gap is
      (1 - beta) H / k; it has a liability part (beta < 1) and a race part (R > 0).
      Comparative statics: a* decreases in R and k and increases in beta, D and q0;
      a^o increases in D and q0 and decreases in k; the gap increases in R, D and q0
      and decreases in beta.

  P2  Repeated competition, reputation and the shared-standard threshold (a
      folk-theorem threshold).
      In each period two symmetric firms choose Audit (A) or Cut corners (C).
      Both audit: u_AA = V - c.  A firm that cuts while its rival audits earns
      u_CA = V - p L and its rival gets u_AC = V - c - p F: with probability p an
      accident is detected, costing the cutter L and the rival a reputation
      spillover F.  Both cut: u_CC = V - p (L + F).  When p L < c < p (L + F) the
      stage game is a prisoner's dilemma (both cut is the unique stage equilibrium;
      audit is dominated because p L < c) and cooperation (A, A) is Pareto better.
      With a grim trigger the deviation gain is c - p L and the cooperation
      advantage is p (L + F) - c, and (A, A) is a subgame-perfect equilibrium if and
      only if

          delta >= delta* = (c - p L) / (p F).

      Equivalently the standard is sustained iff p >= p_min = c / (L + delta F),
      F >= F_min = (c - p L) / (p delta), L >= L_min = c/p - delta F, or
      c <= c_max = p (L + delta F).  delta* increases in c and decreases in p, L
      and F.  If c <= p L audit is dominant (delta* <= 0) and if
      c >= p (L + F) then delta* >= 1 and no discount factor sustains the standard.

  P3  Regulatory instruments: mandatory delay, ex-post sanction, liability
      insurance and third-party public audit.
      A firm chooses audit a in [0, 1] at cost (k/2) a^2; expected harm is H (1 - a)
      and the firm privately bears the share beta of the harm.  The social optimum is
      a^o = min{1, H/k} and its cost is J^o = H (1 - a^o) + (k/2) a^o^2.  With no
      instrument a_N = min{1, beta H/k} and the shortfall from the optimum is
      D_N = (1 - beta)^2 H^2 / (2 k)  (for H <= k).  The four instruments add their
      administrative cost A_z to the instrument distortion D_z and the social cost is
      J_z = J^o + D_z + A_z:
        (M) mandatory delay: the regulator mandates a >= m_bar with statutory ceiling
            m_bar, so a_M = min{a^o, m_bar} when m_bar exceeds a_N; then
            D_M = 0 for H <= k m_bar and D_M = (H - k m_bar)^2 / (2 k) otherwise;
        (S) ex-post sanction: an expected penalty c_s = p_s S_bar per accident
            (detection p_s, capped fine S_bar) gives a_S = min{1, (beta H + c_s)/k}
            and D_S = ((1 - beta) H - c_s)^2 / (2 k)  (interior a_S < 1);
        (I) liability insurance: a premium (1 + lambda) H (1 - a) with loading
            lambda >= 0 gives a_I = min{1, (1 + lambda) H / k} and
            D_I = lambda H - (2 lambda + lambda^2) H^2 / (2 k)  (interior a_I < 1);
        (T) third-party public audit: an independent inspection with detection
            probability theta and public loss F, c_T = theta F, gives
            a_T = min{1, (beta H + c_T)/k} and D_T = ((1 - beta) H - c_T)^2 / (2 k)
            (interior a_T < 1).
      Effective instrument selection minimises J_z over z in {N, M, S, I, T}.  The
      pairwise switch thresholds are
          H_NS = (2 k A_S + c_s^2) / (2 (1 - beta) c_s),
          H_ST = [c_s + c_T + 2 k (A_T - A_S)/(c_T - c_s)] / (2 (1 - beta)),
          H_TM = [c_T + sqrt(2 k (A_M - A_T))] / (1 - beta),
          H_MI = [k (m_bar + lambda) + sqrt(k^2 (m_bar + lambda)^2
                   - (1 + lambda)^2 (k^2 m_bar^2 + 2 k (A_M - A_I)))] / (1 + lambda)^2,
      with the interior and ordering conditions stated with each formula (H_TM is the root
      on the mandate branch D_M = 0 and is valid when H_TM <= k m_bar; c_T > c_s,
      A_M > A_T, and H_MI above the mandate ceiling k m_bar).  The distortion identities
      hold on H <= k (interior social optimum) and each instrument's own interior audit
      level a_z < 1 (for insurance H < k/(1 + lambda)); pairwise
      differences among N, S and T are linear in H and cross at most once, and J_M is
      piecewise with its crossing with T on the D_M = 0 branch given by H_TM.  At the baseline
      calibration H_TM increases in k, beta, c_T and A_M and decreases in A_T; H_NS
      increases in k, beta, c_s and A_S; H_ST increases in k, beta, c_s and A_T and
      decreases in c_T and A_S; H_MI increases in k, m_bar, lambda and A_I and
      decreases in A_M; and D_S increases in H and decreases in beta, c_s and k on the
      shortfall side (1 - beta) H > c_s.

  P4  N asymmetric firms and the KKT water-filling of a limited audit budget.
      (a) N firms hold exposure shares s_i > 0 with sum_i s_i = 1; firm i's expected
      harm is H_i = D q0 s_i, its audit cost is (k_i/2) a_i^2 and its private
      liability share is beta.  Firm choices decouple: a_i^N = min{1, beta H_i/k_i}
      against the social optimum a_i^o = min{1, H_i/k_i}, so in the interior regime
      H_i/k_i <= 1 the absolute gap is a_i^o - a_i^N = (1 - beta) H_i / k_i.  For
      1 < H_i/k_i <= 1/beta the social audit is capped at 1 and the gap is
      1 - beta H_i/k_i; for H_i/k_i >= 1/beta both audits are capped at 1 and the gap is
      0 (in general the gap is 1 - min{1, beta H_i/k_i}).  In
      the interior regime the ratio of two firms' audit levels is
      (H_i / k_i) / (H_j / k_j); the leader (largest H_i / k_i) audits most and
      carries the largest absolute gap.  a_i^N increases in beta, D, q0 and s_i and
      decreases in k_i; a_i^o increases in D, q0 and s_i and decreases in k_i.
      (b) A regulator with audit budget B allocates inspection effort e_i >= 0
      (sum_i e_i <= B).  Detection is p_i = 1 - e^{-gamma e_i}; the firm responds
      with a_i = min{1, (beta H_i + S p_i)/k_i}.  Maximising prevented harm
      sum_i H_i S p_i / k_i over sum_i e_i <= B gives the KKT water-filling solution
      with x_i = gamma S H_i / k_i:

          e_i* = max{0, (1/gamma) ln(x_i / mu)},   p_i* = max{0, 1 - mu / x_i},

      where the water level mu satisfies sum_i e_i* = B; on the active set A it has
      the closed form mu = (prod_{i in A} x_i)^{1/|A|} exp(-gamma B / |A|).  Firm i is
      inspected if and only if x_i > mu, i.e. H_i / k_i > mu/(gamma S) = psi.
      On a fixed active set with |A| >= 2, p_i* increases in B, gamma and its own H_i
      and decreases in k_i; an equiproportional change in S leaves p_i* and e_i*
      unchanged, and a larger H_j of another firm raises the water level and lowers
      p_i* for i != j; on the same active set e_i* increases in B and its own H_i and
      decreases in k_i and (for a firm above the geometric mean x) in gamma.  When
      |A| = 1 the single active firm has p_i* = 1 - exp(-gamma B) and e_i* = B,
      independent of H_i and k_i.

  P5  Noisy audits and the safety-washing threshold: separating and mixed equilibria.
      A firm chooses real compliance (C: cost c, accident probability q_H) or
      safety-washing (W: cost c_w < c, accident probability q_L > q_H); harm per
      accident is D and the firm bears the share beta.  The regulator audits with
      probability q; the audit falsely flags a compliant firm with probability alpha
      (the firm then bears loss F) and detects a washer with probability theta (the
      washer pays sanction S and is forced to comply at extra cost c - c_w).  Let
      Delta c = c - c_w, B = beta D (q_L - q_H), G = Delta c - B and
      Delta D = D (q_L - q_H).  Washing minus compliance costs

          W - C = -G + q [theta (S + G) - alpha F].

      Compliance is a best response (separating compliance) iff
          q >= q* = G / [theta (S + G) - alpha F]
      (when G > 0 and theta (S + G) > alpha F; a separating compliance equilibrium at
      q >= 1 needs G < theta (S + G) - alpha F).  If G <= 0 and theta (S + G) >= alpha F
      compliance is weakly dominant (autonomous compliance); if G > 0 and
      theta (S + G) <= alpha F auditing cannot deter; in the remaining case G <= 0 and
      theta (S + G) < alpha F washing is cheaper above q = G/[theta (S + G) - alpha F].
      With social cost of a false accusation C_F and audit cost A, the regulator's
      social cost is

          J(q, x) = q A + D q_L - x Delta D - q (1 - x) theta Delta D + x q alpha C_F,

      where x is the compliance probability; the regulator is indifferent over q at
      x* = (theta Delta D - A) / (theta Delta D + alpha C_F) when theta Delta D > A.
      The mixed-strategy equilibrium is (q*, x*).  With commitment the regulator
      enforces (sets q = q*) iff q* (A + alpha C_F) < Delta D.
      Comparative statics: q* decreases in theta and S and increases in alpha and F;
      x* increases in theta and Delta D and decreases in A, alpha and C_F.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple


# ---------------------------------------------------------------------------
# baseline parameters (illustrative; not estimates of any real system)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Params:
    # P1 — two-firm deployment race
    k: float = 50.0            # audit-cost coefficient, cost (k/2) a^2
    beta: float = 0.5          # private liability share
    D: float = 3000.0          # harm per accident
    q0: float = 0.01           # accident probability at zero audit
    R: float = 10.0            # market / first-mover prize
    # P2 — repeated competition
    V: float = 100.0           # per-period revenue
    c2: float = 6.0            # per-period audit cost
    p2: float = 0.25           # accident detection probability
    L2: float = 10.0           # liability loss of a detected accident
    F2: float = 20.0           # reputation spillover loss to the rival
    delta: float = 0.8         # discount factor
    # P3 — regulatory instruments
    H3: float = 60.0           # expected harm at zero audit (D q0)
    k3: float = 100.0          # audit-cost coefficient
    beta3: float = 0.4         # private liability share
    mbar: float = 0.8          # statutory mandate ceiling on the audit level
    A_M: float = 2.0           # administrative cost of the mandate
    c_s: float = 8.0           # expected sanction p_s S_bar per accident
    A_S: float = 0.2           # administrative cost of the sanction regime
    lam: float = 0.15          # insurance loading factor
    A_I: float = 0.5           # administrative cost of compulsory insurance
    c_T: float = 10.0          # expected public-audit penalty theta F
    A_T: float = 0.4           # administrative cost of third-party public audit
    # P4(a) — N asymmetric firms
    shares: Tuple[float, ...] = (0.40, 0.25, 0.15, 0.12, 0.08)
    kfleet: Tuple[float, ...] = (80.0, 100.0, 100.0, 100.0, 100.0)
    beta4: float = 0.4
    D4: float = 5000.0
    q04: float = 0.01
    # P4(b) — KKT water-filling
    S4: float = 30.0           # sanction behind an inspection
    gamma: float = 1.0         # detection efficiency of inspection effort
    B4: float = 3.0            # audit budget
    # P5 — noisy audit and safety-washing
    c5: float = 32.0           # real compliance cost
    cw: float = 2.0            # cosmetic (washing) cost
    D5: float = 1000.0         # harm per accident
    qH: float = 0.01           # accident probability under compliance
    qL: float = 0.06           # accident probability under washing
    beta5: float = 0.5
    theta: float = 0.7         # probability an audit detects a washer
    alpha: float = 0.1         # probability an audit falsely flags a compliant firm
    S5: float = 40.0           # sanction for a detected washer
    F5: float = 20.0           # loss of a falsely flagged compliant firm
    A5: float = 10.0           # cost per audit
    CF: float = 30.0           # social cost of a false accusation

    def as_dict(self) -> Dict:
        d = asdict(self)
        for k_, v in list(d.items()):
            if isinstance(v, tuple):
                d[k_] = list(v)
        return d


P = Params()

ENTRY_TOL = 1e-12


# ===========================================================================
# P1 — two-firm deployment-speed race and the audit-collapse threshold
# ===========================================================================
def p1_H(D: float, q0: float) -> float:
    """Expected harm at zero audit: H = D q0."""
    return D * q0


def p1_B(beta: float, D: float, q0: float) -> float:
    """Private marginal benefit of audit: B = beta H = beta D q0."""
    return beta * D * q0


def p1_share(a_i: float, a_j: float) -> float:
    """Contest share p_i = (1 - a_i) / ((1 - a_i) + (1 - a_j))."""
    wi = 1.0 - a_i
    wj = 1.0 - a_j
    return wi / (wi + wj)


def p1_payoff(a_i: float, a_j: float, k: float, beta: float, D: float, q0: float,
              R: float) -> float:
    """Firm i's expected payoff at audit levels (a_i, a_j)."""
    share = p1_share(a_i, a_j)
    return R * share - 0.5 * k * a_i * a_i - beta * D * q0 * ((1.0 - a_i) + (1.0 - a_j))


def p1_audit_star(k: float, beta: float, D: float, q0: float, R: float) -> float:
    """Symmetric equilibrium audit a*; zero when B <= R/4 (collapse)."""
    B = beta * D * q0
    if B <= R / 4.0:
        return 0.0
    return ((k + B) - math.sqrt((k - B) ** 2 + k * R)) / (2.0 * k)


def p1_collapse_R(beta: float, D: float, q0: float) -> float:
    """Collapse threshold in the prize: R_col = 4 beta D q0."""
    return 4.0 * beta * D * q0


def p1_collapse_H(k: float, beta: float, R: float) -> float:
    """Collapse threshold in the harm: H_col = R / (4 beta) (independent of k)."""
    return R / (4.0 * beta)


def p1_audit_soc(k: float, D: float, q0: float) -> float:
    """Social optimum audit level a^o = min{1, H/k}."""
    return min(1.0, D * q0 / k)


def p1_gap(k: float, beta: float, D: float, q0: float, R: float) -> float:
    """Nash-versus-social-optimum audit gap a^o - a* (interior optimum H <= k)."""
    return p1_audit_soc(k, D, q0) - p1_audit_star(k, beta, D, q0, R)


def p1_welfare_loss(k: float, beta: float, D: float, q0: float, R: float) -> float:
    """Welfare loss W(a^o) - W(a*) = k (a^o - a*)^2 (H <= k)."""
    g = p1_gap(k, beta, D, q0, R)
    return k * g * g


def p1_welfare(a1: float, a2: float, k: float, D: float, q0: float, R: float) -> float:
    """Total welfare W = R - (k/2)(a_1^2 + a_2^2) - H (2 - a_1 - a_2)."""
    H = D * q0
    return R - 0.5 * k * (a1 * a1 + a2 * a2) - H * (2.0 - a1 - a2)


def p1_foc_sym(a: float, k: float, beta: float, D: float, q0: float, R: float) -> float:
    """Symmetric first-order residual -R/[4(1-a)] - k a + B at audit level a."""
    return -R / (4.0 * (1.0 - a)) - k * a + beta * D * q0


# ===========================================================================
# P2 — repeated game and the shared-standard threshold
# ===========================================================================
def p2_payoffs(V: float, c: float, p: float, L: float, F: float) -> Dict[str, float]:
    """Stage-game payoffs u_AA, u_CA (cutter), u_AC (auditor), u_CC."""
    return {"AA": V - c, "CA": V - p * L, "AC": V - c - p * F, "CC": V - p * (L + F)}


def p2_dev_gain(c: float, p: float, L: float) -> float:
    """One-shot deviation gain u_CA - u_AA = c - p L."""
    return c - p * L


def p2_coop_gain(c: float, p: float, L: float, F: float) -> float:
    """Stage cooperation advantage u_AA - u_CC = p (L + F) - c."""
    return p * (L + F) - c


def p2_delta_star(c: float, p: float, L: float, F: float) -> float:
    """Folk-theorem discount threshold delta* = (c - p L)/(p F)."""
    return (c - p * L) / (p * F)


def p2_surplus(delta: float, c: float, p: float, L: float, F: float) -> float:
    """Discounted surplus of always auditing over deviating then grim trigger:
    (u_AA - u_CA) + delta/(1 - delta) (u_AA - u_CC)."""
    return -(c - p * L) + (delta / (1.0 - delta)) * (p * (L + F) - c)


def p2_p_min(c: float, L: float, F: float, delta: float) -> float:
    """Minimum detection probability sustaining the standard: c/(L + delta F)."""
    return c / (L + delta * F)


def p2_F_min(c: float, p: float, L: float, delta: float) -> float:
    """Minimum reputation spillover: (c - p L)/(p delta)."""
    return (c - p * L) / (p * delta)


def p2_L_min(c: float, p: float, F: float, delta: float) -> float:
    """Minimum liability loss: c/p - delta F."""
    return c / p - delta * F


def p2_c_max(p: float, L: float, F: float, delta: float) -> float:
    """Maximum audit cost consistent with the standard: p (L + delta F)."""
    return p * (L + delta * F)


def p2_region(c: float, p: float, L: float, F: float) -> str:
    """'autonomous' if c <= p L (audit dominant); 'no_discount' if c >= p (L+F);
    otherwise 'pd' (prisoner's dilemma with delta* in (0, 1))."""
    if c <= p * L:
        return "autonomous"
    if c >= p * (L + F):
        return "no_discount"
    return "pd"


# ===========================================================================
# P3 — regulatory instruments
# ===========================================================================
def p3_a_opt(H: float, k: float) -> float:
    """Social optimum audit a^o = min{1, H/k}."""
    return min(1.0, H / k)


def p3_J_opt(H: float, k: float) -> float:
    """Social cost at the optimum J^o = H (1 - a^o) + (k/2) a^o^2."""
    a = p3_a_opt(H, k)
    return H * (1.0 - a) + 0.5 * k * a * a


def p3_a_none(H: float, k: float, beta: float) -> float:
    """Audit with no instrument: a_N = min{1, beta H / k}."""
    return min(1.0, beta * H / k)


def p3_a_mandate(H: float, k: float, beta: float, mbar: float) -> float:
    """Audit under a mandate floor capped at mbar: a_opt if <= mbar, else max(a_N, mbar)."""
    a_opt = p3_a_opt(H, k)
    if a_opt <= mbar:
        return a_opt
    return max(p3_a_none(H, k, beta), mbar)


def p3_a_sanction(H: float, k: float, beta: float, c_s: float) -> float:
    """Audit under an ex-post sanction: a_S = min{1, (beta H + c_s)/k}."""
    return min(1.0, (beta * H + c_s) / k)


def p3_a_insurance(H: float, k: float, lam: float) -> float:
    """Audit under liability insurance with loading lam: a_I = min{1, (1+lam) H/k}."""
    return min(1.0, (1.0 + lam) * H / k)


def p3_a_public_audit(H: float, k: float, beta: float, c_T: float) -> float:
    """Audit under third-party public audit: a_T = min{1, (beta H + c_T)/k}."""
    return min(1.0, (beta * H + c_T) / k)


def p3_costs(H: float, k: float, beta: float, mbar: float, A_M: float, c_s: float,
             A_S: float, lam: float, A_I: float, c_T: float,
             A_T: float) -> Dict[str, float]:
    """Social cost J_z of each instrument z in {N, M, S, I, T}."""
    aN = p3_a_none(H, k, beta)
    JN = H * (1.0 - aN) + 0.5 * k * aN * aN
    aM = p3_a_mandate(H, k, beta, mbar)
    JM = H * (1.0 - aM) + 0.5 * k * aM * aM + A_M
    aS = p3_a_sanction(H, k, beta, c_s)
    JS = H * (1.0 - aS) + 0.5 * k * aS * aS + A_S
    aI = p3_a_insurance(H, k, lam)
    JI = (1.0 + lam) * H * (1.0 - aI) + 0.5 * k * aI * aI + A_I
    aT = p3_a_public_audit(H, k, beta, c_T)
    JT = H * (1.0 - aT) + 0.5 * k * aT * aT + A_T
    return {"N": JN, "M": JM, "S": JS, "I": JI, "T": JT}


def p3_choice(H: float, k: float, beta: float, mbar: float, A_M: float, c_s: float,
              A_S: float, lam: float, A_I: float, c_T: float, A_T: float) -> str:
    """Instrument minimising social cost; ties break in the order N, S, T, M, I."""
    costs = p3_costs(H, k, beta, mbar, A_M, c_s, A_S, lam, A_I, c_T, A_T)
    order = ("N", "S", "T", "M", "I")
    return min(order, key=lambda z: (costs[z], order.index(z)))


def p3_dist_none(H: float, k: float, beta: float) -> float:
    """No-instrument shortfall D_N = (1 - beta)^2 H^2/(2 k) (H <= k)."""
    return (1.0 - beta) ** 2 * H * H / (2.0 * k)


def p3_dist_mandate(H: float, k: float, mbar: float) -> float:
    """Mandate distortion D_M = 0 if H <= k mbar, else (H - k mbar)^2/(2 k)."""
    if H <= k * mbar:
        return 0.0
    return (H - k * mbar) ** 2 / (2.0 * k)


def p3_dist_sanction(H: float, k: float, beta: float, c_s: float) -> float:
    """Sanction distortion D_S = ((1 - beta) H - c_s)^2/(2 k) (interior a_S < 1)."""
    return ((1.0 - beta) * H - c_s) ** 2 / (2.0 * k)


def p3_dist_insurance(H: float, k: float, lam: float) -> float:
    """Insurance distortion D_I = lam H - (2 lam + lam^2) H^2/(2 k) (interior a_I < 1)."""
    return lam * H - (2.0 * lam + lam * lam) * H * H / (2.0 * k)


def p3_dist_public_audit(H: float, k: float, beta: float, c_T: float) -> float:
    """Public-audit distortion D_T = ((1 - beta) H - c_T)^2/(2 k) (interior a_T < 1)."""
    return ((1.0 - beta) * H - c_T) ** 2 / (2.0 * k)


def p3_H_NS(k: float, beta: float, c_s: float, A_S: float) -> float:
    """No-instrument / sanction switch: H_NS = (2 k A_S + c_s^2)/(2 (1-beta) c_s)."""
    return (2.0 * k * A_S + c_s * c_s) / (2.0 * (1.0 - beta) * c_s)


def p3_H_ST(k: float, beta: float, c_s: float, c_T: float, A_S: float, A_T: float) -> float:
    """Sanction / public-audit switch (c_T != c_s):
    H_ST = [c_s + c_T + 2 k (A_T - A_S)/(c_T - c_s)]/(2 (1 - beta))."""
    return (c_s + c_T + 2.0 * k * (A_T - A_S) / (c_T - c_s)) / (2.0 * (1.0 - beta))


def p3_H_TM(k: float, beta: float, c_T: float, A_M: float, A_T: float) -> float:
    """Public-audit / mandate switch (A_M > A_T):
    H_TM = [c_T + sqrt(2 k (A_M - A_T))]/(1 - beta)."""
    return (c_T + math.sqrt(2.0 * k * (A_M - A_T))) / (1.0 - beta)


def p3_H_MI(k: float, mbar: float, lam: float, A_M: float, A_I: float) -> float:
    """Mandate / insurance switch above the ceiling k mbar:
    H_MI = [k(mbar+lam) + sqrt(k^2(mbar+lam)^2 - (1+lam)^2(k^2 mbar^2 + 2k(A_M-A_I)))]
           /(1+lam)^2."""
    b = k * (mbar + lam)
    c = (1.0 + lam) ** 2 * (k * k * mbar * mbar + 2.0 * k * (A_M - A_I))
    disc = b * b - c
    if disc < 0.0:
        return float("nan")
    return (b + math.sqrt(disc)) / (1.0 + lam) ** 2


# ===========================================================================
# P4(a) — N asymmetric firms
# ===========================================================================
def p4_harm(D: float, q0: float, s_i: float) -> float:
    """Firm i's expected harm at zero audit: H_i = D q0 s_i."""
    return D * q0 * s_i


def p4_audit_N(s_i: float, k_i: float, beta: float, D: float, q0: float) -> float:
    """Firm i's private audit level a_i^N = min{1, beta H_i / k_i}."""
    return min(1.0, beta * D * q0 * s_i / k_i)


def p4_audit_opt(s_i: float, k_i: float, D: float, q0: float) -> float:
    """Firm i's social audit level a_i^o = min{1, H_i / k_i}."""
    return min(1.0, D * q0 * s_i / k_i)


def p4_gap(s_i: float, k_i: float, beta: float, D: float, q0: float) -> float:
    """Absolute gap a_i^o - a_i^N = 1 - min{1, beta H_i / k_i} (= (1 - beta) H_i / k_i interior)."""
    return p4_audit_opt(s_i, k_i, D, q0) - p4_audit_N(s_i, k_i, beta, D, q0)


def p4_ratio(i: int, j: int, shares: Sequence[float], kfleet: Sequence[float],
             beta: float, D: float, q0: float) -> float:
    """Audit ratio a_i^N / a_j^N = (H_i/k_i)/(H_j/k_j) (interior)."""
    return (shares[i] / kfleet[i]) / (shares[j] / kfleet[j])


def p4_total_gap(shares: Sequence[float], kfleet: Sequence[float], beta: float,
                 D: float, q0: float) -> float:
    """Share-weighted mean audit gap sum_i s_i (a_i^o - a_i^N)."""
    return sum(s * p4_gap(s, kf, beta, D, q0) for s, kf in zip(shares, kfleet))


# ===========================================================================
# P4(b) — KKT water-filling of the regulatory audit budget
# ===========================================================================
def p4b_x(H_i: float, k_i: float, S: float, gamma: float) -> float:
    """Benefit-to-cost ratio x_i = gamma S H_i / k_i."""
    return gamma * S * H_i / k_i


def p4b_effort(x: float, mu: float, gamma: float) -> float:
    """Optimal effort e_i* = max{0, (1/gamma) ln(x_i / mu)}."""
    if x <= mu:
        return 0.0
    return math.log(x / mu) / gamma


def p4b_p(x: float, mu: float) -> float:
    """Optimal detection probability p_i* = max{0, 1 - mu / x_i}."""
    if x <= mu:
        return 0.0
    return 1.0 - mu / x


def p4b_budget(xs: Sequence[float], mu: float, gamma: float) -> float:
    """Budget used at water level mu: sum_i max{0, (1/gamma) ln(x_i/mu)}."""
    return sum(p4b_effort(x, mu, gamma) for x in xs)


def p4b_mu(xs: Sequence[float], gamma: float, B: float) -> float:
    """Water level mu solving sum_i max{0, (1/gamma) ln(x_i/mu)} = B (bisection)."""
    xs = list(xs)
    lo, hi = 1e-12, max(xs)
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if p4b_budget(xs, mid, gamma) > B:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def p4b_mu_closed(xs: Sequence[float], gamma: float, B: float) -> float:
    """Active-set closed form: mu = (prod_{i in A} x_i)^{1/|A|} exp(-gamma B/|A|)."""
    xs = sorted(xs, reverse=True)
    # grow the active set from the largest x until the fixed point of the active set
    for k in range(1, len(xs) + 1):
        active = xs[:k]
        logprod = sum(math.log(x) for x in active)
        logmu = (logprod - gamma * B) / k
        mu = math.exp(logmu)
        if k == len(xs) or xs[k] <= mu:
            return mu
    return math.exp((sum(math.log(x) for x in xs) - gamma * B) / len(xs))


def p4b_active(xs: Sequence[float], mu: float) -> List[int]:
    """Indices (into xs) of firms with x_i > mu (inspected with positive effort)."""
    return [i for i, x in enumerate(xs) if x > mu]


def p4b_compliance(H_i: float, k_i: float, beta: float, S: float, p_i: float) -> float:
    """Firm i's compliance a_i = min{1, (beta H_i + S p_i)/k_i}."""
    return min(1.0, (beta * H_i + S * p_i) / k_i)


def p4b_prevented(xs: Sequence[float], mu: float, gamma: float, H: Sequence[float],
                  kfleet: Sequence[float], S: float) -> float:
    """Total prevented harm sum_i H_i S p_i / k_i at water level mu."""
    return sum(H[i] * S * p4b_p(xs[i], mu) / kfleet[i] for i in range(len(xs)))


# ===========================================================================
# P5 — noisy audits and safety-washing
# ===========================================================================
def p5_B(beta: float, D: float, qH: float, qL: float) -> float:
    """Private accident-cost saving from washing: B = beta D (q_L - q_H)."""
    return beta * D * (qL - qH)


def p5_G(c: float, cw: float, beta: float, D: float, qH: float, qL: float) -> float:
    """Washing temptation G = Delta c - B."""
    return (c - cw) - p5_B(beta, D, qH, qL)


def p5_DeltaD(D: float, qH: float, qL: float) -> float:
    """Social harm difference Delta D = D (q_L - q_H)."""
    return D * (qL - qH)


def p5_T(theta: float, S: float, G: float, alpha: float, F: float) -> float:
    """Audit deterrence T = theta (S + G) - alpha F."""
    return theta * (S + G) - alpha * F


def p5_qstar(c: float, cw: float, beta: float, D: float, qH: float, qL: float,
             theta: float, alpha: float, S: float, F: float) -> float:
    """Separating compliance threshold q* = G/[theta (S + G) - alpha F].

    0 when G <= 0 and T = theta (S + G) - alpha F >= 0 (autonomous compliance), +inf
    when T <= 0 and G > 0 (auditing cannot deter).  The overlap G <= 0, T < 0 (compliance
    only for q <= G/T) is outside this function's scope and is reported by p5_gap."""
    G = p5_G(c, cw, beta, D, qH, qL)
    if G <= 0.0:
        return 0.0
    T = p5_T(theta, S, G, alpha, F)
    if T <= 0.0:
        return float("inf")
    return G / T


def p5_xstar(theta: float, D: float, qH: float, qL: float, A: float, alpha: float,
             CF: float) -> float:
    """Mixed-equilibrium compliance share x* = (theta Delta D - A)/(theta Delta D + alpha C_F);
    0 when theta Delta D <= A."""
    td = theta * p5_DeltaD(D, qH, qL)
    if td <= A:
        return 0.0
    return (td - A) / (td + alpha * CF)


def p5_cost_comply(q: float, c: float, beta: float, D: float, qH: float, alpha: float,
                   F: float) -> float:
    """Expected cost of real compliance at audit probability q."""
    return c + beta * D * qH + q * alpha * F


def p5_cost_wash(q: float, c: float, cw: float, beta: float, D: float, qH: float,
                 qL: float, theta: float, S: float) -> float:
    """Expected cost of safety-washing at audit probability q."""
    caught = q * theta
    return (cw + caught * (S + c - cw)
            + beta * D * (qL * (1.0 - caught) + qH * caught))


def p5_gap(q: float, c: float, cw: float, beta: float, D: float, qH: float, qL: float,
           theta: float, alpha: float, S: float, F: float) -> float:
    """Washing minus compliance cost: -G + q [theta (S + G) - alpha F]."""
    G = p5_G(c, cw, beta, D, qH, qL)
    return -G + q * (theta * (S + G) - alpha * F)


def p5_J_mixed(q: float, x: float, A: float, D: float, qH: float, qL: float,
               theta: float, alpha: float, CF: float) -> float:
    """Regulator social cost J(q, x) = q A + D q_L - x Delta D - q(1-x) theta Delta D + x q alpha C_F."""
    dD = p5_DeltaD(D, qH, qL)
    return (q * A + D * qL - x * dD - q * (1.0 - x) * theta * dD
            + x * q * alpha * CF)


def p5_enforce_margin(c: float, cw: float, beta: float, D: float, qH: float, qL: float,
                      theta: float, alpha: float, S: float, F: float, A: float,
                      CF: float) -> float:
    """Commitment margin Delta D - q* (A + alpha C_F); enforcement pays iff > 0."""
    qs = p5_qstar(c, cw, beta, D, qH, qL, theta, alpha, S, F)
    if not math.isfinite(qs):
        return float("-inf")
    return p5_DeltaD(D, qH, qL) - qs * (A + alpha * CF)


def p5_mixed_exists(c: float, cw: float, beta: float, D: float, qH: float, qL: float,
                    theta: float, alpha: float, S: float, F: float, A: float,
                    CF: float) -> bool:
    """True iff the mixed equilibrium (q*, x*) lies in (0,1)^2."""
    qs = p5_qstar(c, cw, beta, D, qH, qL, theta, alpha, S, F)
    xs = p5_xstar(theta, D, qH, qL, A, alpha, CF)
    return 0.0 < qs < 1.0 and 0.0 < xs < 1.0

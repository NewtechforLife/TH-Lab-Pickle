"""Closed-form theory for Study 22 — AI-personalized phishing, persuasion decay and
friction-minimal delay defences ("Cooling the Hook").

Five propositions:

  P1  Attacker entry under collapsing personalization cost.  An attacker chooses a
      personalization intensity z in [0, 1] for one target.  Success probability is
      p(z) = p0 + eta z (baseline compliance p0, personalization gain eta) and the
      cost of an attempt is cf + (ca/2) z^2, where cf is the fixed cost and ca the
      AI cost scale.  With loss L per success the optimal intensity is
          z* = min{1, eta L / ca},
      and in the interior (ca >= eta L, i.e. z* <= 1) the maximised profit is
          Pi*(ca) = L p0 - cf + (eta L)^2 / (2 ca).
      If cf <= L p0 the attacker enters for every ca > 0.  Otherwise the attack
      exists iff ca < ca_crit with
          ca_crit = (eta L)^2 / (2 (cf - L p0))          (interior regime,
                      cf < L p0 + eta L / 2),   or
          ca_crit = 2 (L (p0 + eta) - cf)                (capped regime,
                      L p0 + eta L / 2 <= cf < L (p0 + eta));
      no entry for any ca if cf >= L (p0 + eta).  The threshold is strictly increasing
      in L, eta and p0 and strictly decreasing in cf.  As $c_a$ falls through it the
      attack switches on discontinuously; z* = eta L / ca rises as 1/ca.

  P2  Cooling delay with urgency decay.  A request carrying amount A has baseline
      success probability p0.  A mandatory cooling delay tau lets urgency decay at
      rate alpha and independent verification accumulate at rate beta; the effective
      rate is kappa = alpha + beta and the success probability is p0 exp(-kappa tau).
      Delay costs c per unit time per request.  The social cost is
          C(tau) = A p0 exp(-kappa tau) + c tau.
      The optimal delay is
          tau* = 0                                      if A p0 kappa <= c,
          tau* = (1/kappa) ln(A p0 kappa / c)          if c < A p0 kappa <= c e^{kappa tau_max},
          tau* = tau_max                                if A p0 kappa e^{-kappa tau_max} > c,
      with minimised cost C* = (c/kappa)[1 + ln(A p0 kappa / c)] in the interior.
      Cooling is worthwhile only above the adoption amount A_cool = c/(p0 kappa).
      The harm-friction frontier is the curve (H, Phi) = (A p0 e^{-kappa tau}, c tau),
      equivalently H(Phi) = A p0 exp(-(kappa/c) Phi), with slope dH/dPhi = -kappa H/c;
      the optimum sits where the slope is -1, i.e. H* = c/kappa.  Comparative statics:
      tau* increases in A and p0, decreases in c, and increases in kappa iff
      ln(A p0 kappa / c) < 1 (so it falls in kappa once the delay exceeds 1/kappa).

  P3  Protocol menu by amount, risk and vulnerability.  Every request has fraud prior
      rho, a vulnerability multiplier theta > 0 on baseline compliance p0 (theta = 1 is
      the baseline group, theta > 1 more vulnerable, 0 < theta < 1 less vulnerable),
      and amount A.  Three protocols are available:
          W  warning alone            sigma_W = 1 - eta_W,        friction f_W;
          D  delay tau + confirmation sigma_D = (1-q_C) e^{-kappa tau},
                                      friction f_D = F_D + c tau;
          P  two-person approval      sigma_P = (1-q_1)(1-q_2),   friction f_P = F_P,
      where q_C is the catch probability of the independent confirmation channel and
      q_1, q_2 are the catch probabilities of the account holder and the trusted
      second approver (family member or agency).  The expected cost of protocol i is
          J_i(A) = rho theta p0 A sigma_i + f_i.
      For sigma_W > sigma_D > sigma_P and f_W < f_D < f_P the lower envelope is
      W below A_WD, D between A_WD and A_DP, and P above A_DP when the menu is
      consistent (A_WD < A_DP), with
          A_WD = (f_D - f_W) / [rho theta p0 (sigma_W - sigma_D)],
          A_DP = (f_P - f_D) / [rho theta p0 (sigma_D - sigma_P)],
          A_WP = (f_P - f_W) / [rho theta p0 (sigma_W - sigma_P)].
      Both thresholds scale as 1/(rho theta p0): higher fraud risk rho and higher
      vulnerability theta lower every switch amount.  Consistency A_WD < A_DP holds
      iff (f_D - f_W)/(sigma_W - sigma_D) < (f_P - f_D)/(sigma_D - sigma_P).  The
      derivative of a switch amount in the delay tau is sign-ambiguous: for A_WD it
      is positive iff c [sigma_W - sigma_D] > (f_D - f_W) kappa (1-q_C) e^{-kappa tau},
      and for A_DP positive iff (f_P - f_D) kappa (1-q_C) e^{-kappa tau} >
      c [sigma_D - sigma_P].

  P4  Risk- and age-tier friction allocation (KKT water-filling).  n tiers carry
      baseline expected harms h_1, ..., h_n.  Allocating friction/verification budget
      x_i >= 0 with sum_i x_i <= B reduces tier i harm to h_i exp(-kappa x_i).  The
      minimum residual harm is the water-filling solution
          x_i* = (1/kappa) ln(h_i / h_cut)   for h_i > h_cut, else 0;
          h_cut = exp[(sum_{i in A} ln h_i - kappa B) / |A|];
          R* = sum_i min{h_i, h_cut};   R_unif = sum_i h_i e^{-kappa B/n} >= R*;
      the shadow price is -dR*/dB = kappa h_cut; the sensitivity is
      dR*/dh_i = h_cut/h_i for an active tier and 1 for an inactive tier; tier m
      (sorted h_(1) >= ... >= h_(n)) joins the active set once
      B > B_m = (1/kappa) sum_{j < m} ln(h_(j)/h_(m)).

  P5  Re-engagement (urgency re-heating) and when cooling fails.  A victim is hot
      (urgently persuaded) or cool.  Hot turns cool at rate alpha; a persistent
      attacker re-contacts and turns cool back to hot at rate mu.  Starting hot, the
      probability of being hot after delay tau is
          P_hot(tau) = mu/(alpha+mu) + [alpha/(alpha+mu)] e^{-(alpha+mu) tau},
      with the long-run floor P_floor = mu/(alpha+mu).  With cost
          C(tau) = A p0 P_hot(tau) + c tau,
      the optimal delay is
          tau* = 0                                    if A p0 alpha <= c,
          tau* = (1/(alpha+mu)) ln(A p0 alpha / c)    otherwise,
      independent of mu at the adoption boundary (the initial decay rate is alpha).
      In the interior
          C* = A p0 mu/(alpha+mu) + c/(alpha+mu) [1 + ln(A p0 alpha / c)].
      tau* decreases in mu and c, increases in A and p0, and its derivative in alpha
      is positive iff ln(A p0 alpha / c) < 1 + mu/alpha (negative above that
      boundary).  C* increases in mu, c, A and p0 and decreases in alpha.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Sequence, Tuple


# ---------------------------------------------------------------------------
# parameters
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Params:
    # P1 — attacker economics
    L: float = 500.0           # loss per successful scam
    p0: float = 0.02           # baseline compliance probability
    eta: float = 0.08          # personalization gain in success probability
    cf: float = 18.0           # fixed cost per target
    ca: float = 60.0           # AI personalization cost scale
    # P2 — cooling delay
    A2: float = 5000.0         # amount at stake (P2 baseline)
    kappa: float = 1.2         # urgency decay + verification rate (1/hour)
    c2: float = 5.0            # friction per unit delay per request
    tau_max: float = 6.0       # maximum mandatory delay (hours)
    alpha2: float = 0.8        # urgency decay component (for kappa = alpha + beta)
    beta2: float = 0.4         # verification component
    # P3 — protocol menu
    rho: float = 0.05          # fraud prior
    theta: float = 1.0         # vulnerability multiplier (> 0; 1 baseline, >1 vulnerable, <1 low)
    p03: float = 0.05          # baseline compliance for the payment channel
    eta_W: float = 0.35        # warning heed probability
    q_C: float = 0.30          # catch probability of the confirmation channel
    q_1: float = 0.80          # catch probability of the account holder (approval)
    q_2: float = 0.90          # catch probability of the trusted approver
    tau3: float = 2.0          # policy delay of protocol D (hours)
    f_W: float = 0.2           # warning friction per request
    F_D: float = 0.5           # fixed friction of protocol D
    c3: float = 1.0            # delay friction per hour in protocol D
    F_P: float = 3.0           # friction of two-person approval per request
    A3: float = 3000.0         # baseline amount in the menu
    # P4 — tiered allocation
    H4: Tuple[float, float, float, float] = (120.0, 70.0, 35.0, 12.0)
    kappa4: float = 1.0
    B4: float = 4.0
    # P5 — re-engagement
    A5: float = 5000.0
    p05: float = 0.02
    alpha5: float = 0.8
    mu: float = 0.2
    c5: float = 5.0

    def as_dict(self) -> Dict:
        return asdict(self)


P = Params()

# Profit tolerance for the entry decision: an exact tie (profit zero up to floating-point
# rounding, e.g. ca = ca_crit = 100 at the baseline) is treated as staying out, matching
# Proposition P1 ("exists iff ca < ca_crit").
ENTRY_TOL = 1e-9


# ===========================================================================
# P1 — attacker entry under collapsing personalization cost
# ===========================================================================
def attack_success(z: float, p0: float, eta: float) -> float:
    """Success probability p(z) = p0 + eta z (clamped to [0, 1])."""
    return min(1.0, max(0.0, p0 + eta * z))


def attack_intensity(ca: float, eta: float, L: float, zbar: float = 1.0) -> float:
    """Optimal personalization intensity z* = min{zbar, eta L / ca}."""
    if ca <= 0.0:
        return zbar
    if eta * L <= 0.0:
        return 0.0
    return min(zbar, eta * L / ca)


def attack_raw_profit(z: float, ca: float, L: float, p0: float, eta: float,
                      cf: float) -> float:
    """Profit Pi(z) = L(p0 + eta z) - cf - (ca/2) z^2 at intensity z (not maximised)."""
    return L * attack_success(z, p0, eta) - cf - 0.5 * ca * z * z


def attack_profit(ca: float, L: float, p0: float, eta: float, cf: float,
                  zbar: float = 1.0) -> float:
    """Conditional maximised attacker profit per target Pi*(ca) before the option to
    stay out: the value at the best intensity z* = min{1, eta L/ca}, which can be
    negative. The chosen payoff is max(0, Pi*(ca)) (0 if the attacker stays out)."""
    if ca <= 0.0:
        z = zbar
    else:
        z = attack_intensity(ca, eta, L, zbar)
    return attack_raw_profit(z, ca, L, p0, eta, cf)


def attack_enters(ca: float, L: float, p0: float, eta: float, cf: float,
                  zbar: float = 1.0) -> bool:
    """True iff the conditional maximised profit exceeds ENTRY_TOL (a tie stays out)."""
    return attack_profit(ca, L, p0, eta, cf, zbar) > ENTRY_TOL


def entry_threshold(L: float, p0: float, eta: float, cf: float,
                    zbar: float = 1.0) -> Optional[float]:
    """Critical AI cost scale ca_crit (None if entry is never profitable, 0.0 if
    entry holds for every ca > 0).

    Three regimes of the fixed cost cf:
      cf <= L p0                         -> 0.0  (entry for every ca > 0)
      L p0 < cf < L p0 + eta L zbar / 2  -> interior ca_crit
      L p0 + eta L zbar/2 <= cf < L(p0 + eta zbar) -> capped ca_crit
      cf >= L(p0 + eta zbar)             -> None (never enters)
    """
    if cf >= L * (p0 + eta * zbar):
        return None
    if cf <= L * p0:
        return 0.0
    if cf < L * p0 + 0.5 * eta * L * zbar:
        return (eta * L) ** 2 / (2.0 * (cf - L * p0))
    return 2.0 * (L * (p0 + eta * zbar) - cf) / (zbar * zbar)


def entry_threshold_interior(L: float, p0: float, eta: float, cf: float) -> float:
    """Interior formula ca_crit = (eta L)^2 / [2 (cf - L p0)] (requires cf > L p0)."""
    return (eta * L) ** 2 / (2.0 * (cf - L * p0))


# ===========================================================================
# P2 — cooling delay
# ===========================================================================
def cooling_survival(tau: float, kappa: float) -> float:
    """Success-probability multiplier exp(-kappa tau)."""
    return math.exp(-kappa * tau)


def cooling_cost(tau: float, A: float, p0: float, kappa: float, c: float) -> float:
    """Social cost C(tau) = A p0 exp(-kappa tau) + c tau."""
    return A * p0 * math.exp(-kappa * tau) + c * tau


def cooling_adoption_amount(p0: float, kappa: float, c: float) -> float:
    """Amount A_cool = c/(p0 kappa) above which a positive delay is optimal."""
    return c / (p0 * kappa)


def cooling_tau_star(A: float, p0: float, kappa: float, c: float,
                     tau_max: float = float("inf")) -> float:
    """Optimal cooling delay tau* = min{tau_max, max{0, ln(A p0 kappa/c)/kappa}}."""
    if A * p0 * kappa <= c:
        return 0.0
    tau = math.log(A * p0 * kappa / c) / kappa
    return min(tau_max, tau)


def cooling_cost_star(A: float, p0: float, kappa: float, c: float,
                      tau_max: float = float("inf")) -> float:
    """Minimised social cost C* = C(tau*)."""
    return cooling_cost(cooling_tau_star(A, p0, kappa, c, tau_max), A, p0, kappa, c)


def cooling_cap_binds(A: float, p0: float, kappa: float, c: float,
                      tau_max: float) -> bool:
    """True iff the delay cap binds: A p0 kappa e^{-kappa tau_max} > c."""
    return A * p0 * kappa * math.exp(-kappa * tau_max) > c


def cooling_frontier_harm(phi: float, A: float, p0: float, kappa: float,
                          c: float) -> float:
    """Harm-friction frontier H(Phi) = A p0 exp(-(kappa/c) Phi)."""
    return A * p0 * math.exp(-(kappa / c) * phi)


def cooling_frontier_slope(phi: float, A: float, p0: float, kappa: float,
                           c: float) -> float:
    """dH/dPhi = -(kappa/c) H(Phi)."""
    return -(kappa / c) * cooling_frontier_harm(phi, A, p0, kappa, c)


# ===========================================================================
# P3 — protocol menu
# ===========================================================================
def sigma_warning(eta_W: float) -> float:
    """Warning multiplier sigma_W = 1 - eta_W."""
    return 1.0 - eta_W


def sigma_delay(tau: float, q_C: float, kappa: float) -> float:
    """Delay-plus-confirmation multiplier sigma_D = (1-q_C) exp(-kappa tau)."""
    return (1.0 - q_C) * math.exp(-kappa * tau)


def sigma_approval(q_1: float, q_2: float) -> float:
    """Two-person approval multiplier sigma_P = (1-q_1)(1-q_2)."""
    return (1.0 - q_1) * (1.0 - q_2)


def threshold_WD(rho: float, theta: float, p0: float, sigma_W: float, sigma_D: float,
                 f_W: float, F_D: float, c: float, tau: float) -> float:
    """Switch amount A_WD = (F_D + c tau - f_W) / [rho theta p0 (sigma_W - sigma_D)]."""
    return (F_D + c * tau - f_W) / (rho * theta * p0 * (sigma_W - sigma_D))


def threshold_DP(rho: float, theta: float, p0: float, sigma_D: float, sigma_P: float,
                 F_D: float, c: float, tau: float, F_P: float) -> float:
    """Switch amount A_DP = (F_P - F_D - c tau) / [rho theta p0 (sigma_D - sigma_P)]."""
    return (F_P - F_D - c * tau) / (rho * theta * p0 * (sigma_D - sigma_P))


def threshold_WP(rho: float, theta: float, p0: float, sigma_W: float, sigma_P: float,
                 f_W: float, F_P: float) -> float:
    """Direct W-P switch amount A_WP = (F_P - f_W) / [rho theta p0 (sigma_W - sigma_P)]."""
    return (F_P - f_W) / (rho * theta * p0 * (sigma_W - sigma_P))


def menu_consistent(sigma_W: float, sigma_D: float, sigma_P: float, f_W: float,
                    F_D: float, c: float, tau: float, F_P: float) -> bool:
    """True iff A_WD < A_DP (D occupies a non-empty band of the menu)."""
    if not (sigma_W > sigma_D > sigma_P):
        return False
    lhs = (F_D + c * tau - f_W) / (sigma_W - sigma_D)
    rhs = (F_P - F_D - c * tau) / (sigma_D - sigma_P)
    return lhs < rhs


def protocol_cost(A: float, protocol: str, rho: float, theta: float, p0: float,
                  sigma_W: float, sigma_D: float, sigma_P: float, f_W: float,
                  f_D: float, f_P: float) -> float:
    """Expected cost J_i(A) = rho theta p0 A sigma_i + f_i."""
    s = {"W": sigma_W, "D": sigma_D, "P": sigma_P}[protocol]
    f = {"W": f_W, "D": f_D, "P": f_P}[protocol]
    return rho * theta * p0 * A * s + f


def protocol_choice(A: float, rho: float, theta: float, p0: float, sigma_W: float,
                    sigma_D: float, sigma_P: float, f_W: float, f_D: float,
                    f_P: float) -> str:
    """Lower-envelope protocol at amount A (assumes sigma_W > sigma_D > sigma_P)."""
    costs = {p: protocol_cost(A, p, rho, theta, p0, sigma_W, sigma_D, sigma_P,
                              f_W, f_D, f_P) for p in ("W", "D", "P")}
    return min(costs, key=lambda k: (costs[k], {"W": 0, "D": 1, "P": 2}[k]))


# ===========================================================================
# P4 — tiered allocation (KKT water-filling)
# ===========================================================================
def tiered_allocate(B: float, harms: Sequence[float], kappa: float) -> Dict:
    """Water-filling allocation: x_i = ln(h_i/h_cut)/kappa for h_i > h_cut, else 0."""
    hs = [float(h) for h in harms]
    n = len(hs)
    if any(h <= 0.0 for h in hs):
        raise ValueError("harms must be positive")
    if B < 0.0:
        raise ValueError("budget must be non-negative")
    order = sorted(range(n), key=lambda i: -hs[i])
    chosen = None
    for m in range(1, n + 1):
        idx = order[:m]
        S = sum(math.log(hs[i]) for i in idx)
        h_cut = math.exp((S - kappa * B) / m)
        if h_cut <= hs[idx[-1]] + 1e-12 and (m == n or h_cut >= hs[order[m]] - 1e-12):
            chosen = (m, idx, h_cut)
            break
    if chosen is None:                                   # pragma: no cover - defensive
        raise ValueError("no consistent active set")
    m, idx, h_cut = chosen
    active = set(idx)
    x = [(math.log(hs[i] / h_cut) / kappa if i in active else 0.0) for i in range(n)]
    x = [max(0.0, xi) for xi in x]
    residual = sum(min(hs[i], h_cut) for i in range(n))
    baseline = sum(hs)
    return {"x": x, "h_cut": h_cut, "active": sorted(active), "residual": residual,
            "baseline": baseline, "reduction": baseline - residual,
            "eta": kappa * h_cut}


def uniform_allocate(B: float, harms: Sequence[float], kappa: float) -> Dict:
    """Tier-blind uniform allocation x_i = B/n."""
    hs = [float(h) for h in harms]
    n = len(hs)
    x = B / n
    residual = sum(h * math.exp(-kappa * x) for h in hs)
    baseline = sum(hs)
    return {"x": [x] * n, "residual": residual, "baseline": baseline,
            "reduction": baseline - residual}


def activation_budgets(harms: Sequence[float], kappa: float) -> List[float]:
    """Budgets B_m at which tier m (sorted descending) joins the active set.

    B_m = (1/kappa) sum_{j < m} ln(h_(j)/h_(m)), returned for m = 2..n.
    """
    hs = sorted([float(h) for h in harms], reverse=True)
    out: List[float] = []
    for m in range(2, len(hs) + 1):
        out.append(sum(math.log(hs[j] / hs[m - 1]) for j in range(m - 1)) / kappa)
    return out


# ===========================================================================
# P5 — re-engagement (urgency re-heating)
# ===========================================================================
def reengagement_hot(tau: float, alpha: float, mu: float) -> float:
    """P_hot(tau) = mu/(alpha+mu) + alpha/(alpha+mu) exp(-(alpha+mu) tau)."""
    return mu / (alpha + mu) + (alpha / (alpha + mu)) * math.exp(-(alpha + mu) * tau)


def reengagement_floor(alpha: float, mu: float) -> float:
    """Long-run hot floor mu/(alpha+mu)."""
    return mu / (alpha + mu)


def reengagement_cost(tau: float, A: float, p0: float, alpha: float, mu: float,
                      c: float) -> float:
    """Social cost C(tau) = A p0 P_hot(tau) + c tau."""
    return A * p0 * reengagement_hot(tau, alpha, mu) + c * tau


def reengagement_floor_harm(A: float, p0: float, alpha: float, mu: float) -> float:
    """Harm floor A p0 mu/(alpha+mu)."""
    return A * p0 * reengagement_floor(alpha, mu)


def reengagement_tau_star(A: float, p0: float, alpha: float, mu: float,
                          c: float) -> float:
    """Optimal delay tau* = max{0, ln(A p0 alpha/c)/(alpha+mu)}."""
    if A * p0 * alpha <= c:
        return 0.0
    return math.log(A * p0 * alpha / c) / (alpha + mu)


def reengagement_cost_star(A: float, p0: float, alpha: float, mu: float,
                           c: float) -> float:
    """Minimised cost C* (interior formula, or C(0)=A p0 when tau*=0)."""
    if A * p0 * alpha <= c:
        return A * p0
    x = A * p0 * alpha / c
    return A * p0 * mu / (alpha + mu) + (c / (alpha + mu)) * (1.0 + math.log(x))

"""Unit tests for Study 24 — closed forms, boundaries, determinism, provenance."""

from __future__ import annotations

import copy
import hashlib
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pytest

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
sys.path.insert(0, str(SRC))

import theory as th            # noqa: E402
import experiments as ex       # noqa: E402
import env_continuous as en     # noqa: E402
import env_market as ek        # noqa: E402
import formula_claims as fc    # noqa: E402

P = th.P


# ---------------------------------------------------------------------------
# P1 — deployment race and the audit-collapse threshold
# ---------------------------------------------------------------------------
def test_p1_hand_computed():
    k, beta, D, q0, R = 50.0, 0.5, 3000.0, 0.01, 10.0
    B = beta * D * q0
    a = th.p1_audit_star(k, beta, D, q0, R)
    assert abs(a - ((k + B) - math.sqrt((k - B) ** 2 + k * R)) / (2.0 * k)) < 1e-15
    assert abs(a - 0.23466880685409627) < 1e-12
    assert abs(th.p1_audit_soc(k, D, q0) - 0.6) < 1e-15
    assert abs(th.p1_gap(k, beta, D, q0, R) - (0.6 - a)) < 1e-15


def test_p1_foc_soc_and_collapse_boundary():
    k, beta, D, q0, R = 50.0, 0.5, 3000.0, 0.01, 10.0
    a = th.p1_audit_star(k, beta, D, q0, R)
    assert abs(th.p1_foc_sym(a, k, beta, D, q0, R)) < 1e-12
    # second derivative of the payoff in a_i is negative
    h = 1e-4
    second = (th.p1_payoff(a + h, a, k, beta, D, q0, R)
              - 2.0 * th.p1_payoff(a, a, k, beta, D, q0, R)
              + th.p1_payoff(a - h, a, k, beta, D, q0, R)) / (h * h)
    assert second < 0.0
    Rc = th.p1_collapse_R(beta, D, q0)
    assert abs(Rc - 60.0) < 1e-12
    assert th.p1_audit_star(k, beta, D, q0, Rc) == 0.0
    assert th.p1_audit_star(k, beta, D, q0, Rc * 0.999) > 0.0
    assert th.p1_audit_star(k, beta, D, q0, Rc * 1.001) == 0.0
    # collapse boundary independent of k
    for kk in (25.0, 50.0, 200.0):
        assert th.p1_audit_star(kk, beta, D, q0, Rc) == 0.0
    # H boundary
    assert abs(th.p1_collapse_H(k, beta, Rc) - D * q0) < 1e-12


def test_p1_gap_and_welfare_loss():
    k, beta, D, q0, R = 50.0, 0.5, 3000.0, 0.01, 10.0
    a = th.p1_audit_star(k, beta, D, q0, R)
    ao = th.p1_audit_soc(k, D, q0)
    wl = th.p1_welfare_loss(k, beta, D, q0, R)
    assert abs(wl - k * (ao - a) ** 2) < 1e-12
    assert abs(wl - (th.p1_welfare(ao, ao, k, D, q0, R)
                     - th.p1_welfare(a, a, k, D, q0, R))) < 1e-9
    gp = ((2.0 - beta) * D * q0 - k + math.sqrt((k - beta * D * q0) ** 2 + k * R)) / (2.0 * k)
    assert abs(gp - (ao - a)) < 1e-12
    # at R = 0 the gap is the liability gap (1 - beta) H / k
    assert abs(th.p1_gap(k, beta, D, q0, 0.0) - (1.0 - beta) * D * q0 / k) < 1e-12
    # full liability still leaves a race gap when R > 0
    assert th.p1_gap(k, 1.0, D, q0, R) > 0.0


def test_p1_statics_signs():
    k, beta, D, q0, R = 50.0, 0.5, 3000.0, 0.01, 10.0
    assert th.p1_audit_star(k, beta, D, q0, R + 1.0) < th.p1_audit_star(k, beta, D, q0, R)
    assert th.p1_audit_star(k + 1.0, beta, D, q0, R) < th.p1_audit_star(k, beta, D, q0, R)
    assert th.p1_audit_star(k, beta + 0.01, D, q0, R) > th.p1_audit_star(k, beta, D, q0, R)
    assert th.p1_audit_star(k, beta, D + 100.0, q0, R) > th.p1_audit_star(k, beta, D, q0, R)
    assert th.p1_audit_star(k, beta, D, q0 + 0.001, R) > th.p1_audit_star(k, beta, D, q0, R)
    assert th.p1_gap(k, beta - 0.05, D, q0, R) > th.p1_gap(k, beta, D, q0, R)
    assert th.p1_gap(k, beta, D, q0, R + 1.0) > th.p1_gap(k, beta, D, q0, R)


# ---------------------------------------------------------------------------
# P2 — repeated game and shared-standard threshold
# ---------------------------------------------------------------------------
def test_p2_payoffs_and_delta_star():
    V, c, p, L, F = 100.0, 6.0, 0.25, 10.0, 20.0
    u = th.p2_payoffs(V, c, p, L, F)
    assert u["AA"] == 94.0 and abs(u["CA"] - 97.5) < 1e-12
    assert abs(u["AC"] - 89.0) < 1e-12 and abs(u["CC"] - 92.5) < 1e-12
    assert abs(th.p2_dev_gain(c, p, L) - 3.5) < 1e-12
    assert abs(th.p2_coop_gain(c, p, L, F) - 1.5) < 1e-12
    assert abs(th.p2_delta_star(c, p, L, F) - 0.7) < 1e-12
    assert th.p2_region(c, p, L, F) == "pd"
    assert abs(th.p2_surplus(0.7, c, p, L, F)) < 1e-12
    assert th.p2_surplus(0.8, c, p, L, F) > 0.0
    assert th.p2_surplus(0.6, c, p, L, F) < 0.0


def test_p2_boundaries_and_policy_thresholds():
    V, c, p, L, F, delta = 100.0, 6.0, 0.25, 10.0, 20.0, 0.8
    pm = th.p2_p_min(c, L, F, delta)
    Fm = th.p2_F_min(c, p, L, delta)
    Lm = th.p2_L_min(c, p, F, delta)
    cm = th.p2_c_max(p, L, F, delta)
    assert abs(th.p2_surplus(delta, c, pm, L, F)) < 1e-12
    assert abs(th.p2_surplus(delta, c, p, L, Fm)) < 1e-12
    assert abs(th.p2_surplus(delta, c, p, Lm, F)) < 1e-12
    assert abs(th.p2_surplus(delta, cm, p, L, F)) < 1e-12
    # regions
    assert th.p2_region(2.0, p, L, F) == "autonomous"
    assert th.p2_delta_star(2.0, p, L, F) < 0.0
    assert th.p2_region(9.0, p, L, F) == "no_discount"
    assert th.p2_delta_star(9.0, p, L, F) > 1.0
    assert th.p2_region(7.5, p, L, F) == "no_discount"
    assert abs(th.p2_delta_star(7.5, p, L, F) - 1.0) < 1e-12


def test_p2_statics_signs():
    c, p, L, F = 6.0, 0.25, 10.0, 20.0
    d0 = th.p2_delta_star(c, p, L, F)
    assert th.p2_delta_star(c + 0.1, p, L, F) > d0
    assert th.p2_delta_star(c, p + 0.01, L, F) < d0
    assert th.p2_delta_star(c, p, L + 1.0, F) < d0
    assert th.p2_delta_star(c, p, L, F + 1.0) < d0


# ---------------------------------------------------------------------------
# P3 — regulatory instruments
# ---------------------------------------------------------------------------
def test_p3_costs_and_distortions():
    H, k, beta, mbar = P.H3, P.k3, P.beta3, P.mbar
    assert abs(th.p3_a_opt(H, k) - 0.6) < 1e-15
    assert abs(th.p3_J_opt(H, k) - 42.0) < 1e-12
    c = th.p3_costs(H, k, beta, mbar, P.A_M, P.c_s, P.A_S, P.lam, P.A_I, P.c_T, P.A_T)
    Jopt = th.p3_J_opt(H, k)
    assert abs(c["N"] - (Jopt + th.p3_dist_none(H, k, beta))) < 1e-12
    assert abs(c["M"] - (Jopt + P.A_M)) < 1e-12          # H <= k mbar here
    assert abs(c["S"] - (Jopt + th.p3_dist_sanction(H, k, beta, P.c_s) + P.A_S)) < 1e-12
    assert abs(c["I"] - (Jopt + th.p3_dist_insurance(H, k, P.lam) + P.A_I)) < 1e-12
    assert abs(c["T"] - (Jopt + th.p3_dist_public_audit(H, k, beta, P.c_T) + P.A_T)) < 1e-12
    assert th.p3_choice(H, k, beta, mbar, P.A_M, P.c_s, P.A_S, P.lam, P.A_I, P.c_T,
                        P.A_T) == "M"
    # mandate ceiling kink: distortion zero below k mbar, positive above
    assert th.p3_dist_mandate(k * mbar, k, mbar) == 0.0
    assert th.p3_dist_mandate(k * mbar * 1.05, k, mbar) > 0.0
    # sanction distortion zero at H = c_s/(1-beta)
    assert abs(th.p3_dist_sanction(P.c_s / (1.0 - beta), k, beta, P.c_s)) < 1e-14


def test_p3_switch_thresholds():
    k, beta = P.k3, P.beta3
    HN = th.p3_H_NS(k, beta, P.c_s, P.A_S)
    HS = th.p3_H_ST(k, beta, P.c_s, P.c_T, P.A_S, P.A_T)
    HT = th.p3_H_TM(k, beta, P.c_T, P.A_M, P.A_T)
    HM = th.p3_H_MI(k, P.mbar, P.lam, P.A_M, P.A_I)
    assert HN < HS < HT < HM
    J = lambda h: th.p3_costs(h, k, beta, P.mbar, P.A_M, P.c_s, P.A_S, P.lam, P.A_I,
                              P.c_T, P.A_T)
    assert abs(J(HN)["N"] - J(HN)["S"]) < 1e-9
    assert abs(J(HS)["S"] - J(HS)["T"]) < 1e-9
    assert abs(J(HT)["T"] - J(HT)["M"]) < 1e-9
    assert abs(J(HM)["M"] - J(HM)["I"]) < 1e-9
    assert abs(HN - 10.833333333333334) < 1e-10
    assert abs(HT - 46.480906366663866) < 1e-9
    assert abs(HM - 81.5243898812676) < 1e-8
    # choice ladder at representative harms
    assert th.p3_choice(8.0, k, beta, P.mbar, P.A_M, P.c_s, P.A_S, P.lam, P.A_I, P.c_T,
                        P.A_T) == "N"
    assert th.p3_choice(20.0, k, beta, P.mbar, P.A_M, P.c_s, P.A_S, P.lam, P.A_I, P.c_T,
                        P.A_T) == "S"
    assert th.p3_choice(35.0, k, beta, P.mbar, P.A_M, P.c_s, P.A_S, P.lam, P.A_I, P.c_T,
                        P.A_T) == "T"
    assert th.p3_choice(60.0, k, beta, P.mbar, P.A_M, P.c_s, P.A_S, P.lam, P.A_I, P.c_T,
                        P.A_T) == "M"
    assert th.p3_choice(86.0, k, beta, P.mbar, P.A_M, P.c_s, P.A_S, P.lam, P.A_I, P.c_T,
                        P.A_T) == "I"


def test_p3_statics_signs():
    k, beta = 100.0, 0.4
    assert th.p3_H_TM(k + 1.0, beta, 10.0, 2.0, 0.4) > th.p3_H_TM(k, beta, 10.0, 2.0, 0.4)
    assert th.p3_H_TM(k, beta, 10.0, 2.0, 0.4 + 0.01) < th.p3_H_TM(k, beta, 10.0, 2.0, 0.4)
    assert th.p3_H_TM(k, beta, 11.0, 2.0, 0.4) > th.p3_H_TM(k, beta, 10.0, 2.0, 0.4)
    assert th.p3_H_MI(k, 0.8, 0.15, 2.0, 0.5) > th.p3_H_MI(k, 0.8, 0.15, 2.0 + 0.01, 0.5)
    assert th.p3_H_MI(k, 0.81, 0.15, 2.0, 0.5) > th.p3_H_MI(k, 0.8, 0.15, 2.0, 0.5)


# ---------------------------------------------------------------------------
# P4 — asymmetric firms and KKT water-filling
# ---------------------------------------------------------------------------
def test_p4a_asymmetry():
    sh, kf = P.shares, P.kfleet
    assert abs(sum(sh) - 1.0) < 1e-12
    aN = th.p4_audit_N(sh[0], kf[0], P.beta4, P.D4, P.q04)
    ao = th.p4_audit_opt(sh[0], kf[0], P.D4, P.q04)
    assert abs(aN - 0.1) < 1e-12 and abs(ao - 0.25) < 1e-12
    assert abs(th.p4_gap(sh[0], kf[0], P.beta4, P.D4, P.q04) - 0.15) < 1e-12
    assert abs(th.p4_ratio(0, 4, sh, kf, P.beta4, P.D4, P.q04) - 6.25) < 1e-12
    gaps = [th.p4_gap(s, k, P.beta4, P.D4, P.q04) for s, k in zip(sh, kf)]
    assert gaps[0] == max(gaps)
    assert abs(th.p4_total_gap(sh, kf, P.beta4, P.D4, P.q04)
               - sum(s * g for s, g in zip(sh, gaps))) < 1e-15


def test_p4b_water_filling():
    H = [th.p4_harm(P.D4, P.q04, s) for s in P.shares]
    xs = [th.p4b_x(h, k, P.S4, P.gamma) for h, k in zip(H, P.kfleet)]
    assert xs[0] == pytest.approx(7.5)
    mu = th.p4b_mu(xs, P.gamma, P.B4)
    assert abs(mu - th.p4b_mu_closed(xs, P.gamma, P.B4)) < 1e-10
    assert abs(sum(th.p4b_effort(x, mu, P.gamma) for x in xs) - P.B4) < 1e-8
    p = [th.p4b_p(x, mu) for x in xs]
    assert th.p4b_active(xs, mu) == [0, 1, 2, 3]
    assert p[4] == 0.0 and p[0] > 0.0
    for i in range(4):
        grad = P.gamma * P.S4 * H[i] * math.exp(-P.gamma * th.p4b_effort(xs[i], mu, P.gamma)) / P.kfleet[i]
        assert abs(grad - mu) < 1e-9
    assert abs(p[0] - (1.0 - mu / xs[0])) < 1e-14
    # water level falls with budget; active set grows
    mu1 = th.p4b_mu(xs, P.gamma, 1.0)
    mu5 = th.p4b_mu(xs, P.gamma, 5.0)
    assert mu1 > mu > mu5
    assert len(th.p4b_active(xs, mu1)) == 2
    assert len(th.p4b_active(xs, mu5)) == 5


# ---------------------------------------------------------------------------
# P5 — noisy audit and safety-washing
# ---------------------------------------------------------------------------
def test_p5_thresholds_and_mixed():
    qs = th.p5_qstar(P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL, P.theta, P.alpha, P.S5, P.F5)
    xs = th.p5_xstar(P.theta, P.D5, P.qH, P.qL, P.A5, P.alpha, P.CF)
    assert abs(qs - 0.16949152542372894) < 1e-12
    assert abs(xs - 0.6578947368421052) < 1e-12
    assert abs(th.p5_gap(qs, P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL, P.theta, P.alpha,
                         P.S5, P.F5)) < 1e-12
    assert abs(th.p5_cost_comply(qs, P.c5, P.beta5, P.D5, P.qH, P.alpha, P.F5)
               - th.p5_cost_wash(qs, P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL, P.theta,
                                 P.S5)) < 1e-10
    # regulator indifference dJ/dq = 0 at x*
    dJ = (th.p5_J_mixed(1e-6, xs, P.A5, P.D5, P.qH, P.qL, P.theta, P.alpha, P.CF)
          - th.p5_J_mixed(0.0, xs, P.A5, P.D5, P.qH, P.qL, P.theta, P.alpha, P.CF)) / 1e-6
    assert abs(dJ) < 1e-6
    assert th.p5_mixed_exists(P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL, P.theta, P.alpha,
                              P.S5, P.F5, P.A5, P.CF)
    # autonomous compliance when G <= 0; no deterrence when T <= 0
    assert th.p5_qstar(25.0, P.cw, P.beta5, P.D5, P.qH, P.qL, P.theta, P.alpha, P.S5,
                       P.F5) == 0.0
    assert math.isinf(th.p5_qstar(P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL, 0.02, P.alpha,
                                  P.S5, P.F5))
    # x* = 0 when theta Delta D <= A
    assert th.p5_xstar(P.theta, P.D5, P.qH, P.qL, 40.0, P.alpha, P.CF) == 0.0
    assert th.p5_enforce_margin(P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL, P.theta, P.alpha,
                                P.S5, P.F5, P.A5, P.CF) == pytest.approx(
        th.p5_DeltaD(P.D5, P.qH, P.qL) - qs * (P.A5 + P.alpha * P.CF))


def test_p5_statics_signs():
    kw = dict(c=P.c5, cw=P.cw, beta=P.beta5, D=P.D5, qH=P.qH, qL=P.qL, theta=P.theta,
              alpha=P.alpha, S=P.S5, F=P.F5)
    q0 = th.p5_qstar(**kw)
    for name, delta, up in (("theta", 0.01, False), ("S", 1.0, False), ("alpha", 0.01, True),
                            ("F", 1.0, True)):
        k2 = dict(kw)
        k2[name] += delta
        q1 = th.p5_qstar(**k2)
        assert (q1 > q0) == up, name
    x0 = th.p5_xstar(P.theta, P.D5, P.qH, P.qL, P.A5, P.alpha, P.CF)
    assert th.p5_xstar(P.theta + 0.01, P.D5, P.qH, P.qL, P.A5, P.alpha, P.CF) > x0
    assert th.p5_xstar(P.theta, P.D5, P.qH, P.qL, P.A5 + 1.0, P.alpha, P.CF) < x0
    assert th.p5_xstar(P.theta, P.D5, P.qH, P.qL, P.A5, P.alpha + 0.01, P.CF) < x0
    assert th.p5_xstar(P.theta, P.D5, P.qH, P.qL, P.A5, P.alpha, P.CF + 1.0) < x0
    assert th.p5_xstar(P.theta, P.D5, P.qH, P.qL - 0.005, P.A5, P.alpha, P.CF) < x0


# ---------------------------------------------------------------------------
# environments and determinism
# ---------------------------------------------------------------------------
def test_env_continuous_deterministic_and_seed_sensitive():
    a = en.run_race(50.0, 0.5, 3000.0, 0.01, 10.0, 0.2347, 0.3347, 12345, m=5000)
    b = en.run_race(50.0, 0.5, 3000.0, 0.01, 10.0, 0.2347, 0.3347, 12345, m=5000)
    c = en.run_race(50.0, 0.5, 3000.0, 0.01, 10.0, 0.2347, 0.3347, 54321, m=5000)
    assert a == b and a != c
    assert abs(a["share"] - 0.5) < 0.05
    r = en.run_asym([0.4, 0.3, 0.3], [80.0, 100.0, 100.0], 0.4, 5000.0, 0.01, 777, m=2000)
    assert set(r) == {"acc_0", "harm_0", "acc_1", "harm_1", "acc_2", "harm_2"}
    ins = en.run_inspect([7.5, 3.75], 1.5, 999, m=2000)
    assert set(ins) == {"p_0", "p_1"}


def test_env_market_deterministic():
    a = ek.run_repeat(100.0, 6.0, 0.25, 10.0, 20.0, 0.8, 777, m=4000)
    b = ek.run_repeat(100.0, 6.0, 0.25, 10.0, 20.0, 0.8, 777, m=4000)
    c = ek.run_repeat(100.0, 6.0, 0.25, 10.0, 20.0, 0.8, 888, m=4000)
    assert a == b and a != c
    w = ek.run_wash(0.1695, 0.6579, 32.0, 2.0, 1000.0, 0.01, 0.06, 0.5, 0.7, 0.1, 40.0,
                    20.0, 10.0, 30.0, 555, m=4000)
    assert 0.0 <= w["x"] <= 1.0 and 0.0 <= w["q"] <= 1.0


def test_env_repeat_close_to_theory():
    r = ek.run_repeat(100.0, 6.0, 0.25, 10.0, 20.0, 0.8, 2026122401, m=60000)
    th_surplus = th.p2_surplus(0.8, 6.0, 0.25, 10.0, 20.0)
    assert abs(r["surplus"] - th_surplus) < 0.6


def test_env_wash_close_to_theory():
    qs = th.p5_qstar(P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL, P.theta, P.alpha, P.S5, P.F5)
    xs = th.p5_xstar(P.theta, P.D5, P.qH, P.qL, P.A5, P.alpha, P.CF)
    r = ek.run_wash(qs, xs, P.c5, P.cw, P.D5, P.qH, P.qL, P.beta5, P.theta, P.alpha,
                    P.S5, P.F5, P.A5, P.CF, 2026122401, m=200000)
    assert abs(r["x"] - xs) < 0.01
    assert abs(r["q"] - qs) < 0.01
    assert abs(r["cost_comply"] - r["cost_wash"]) < 1.5
    assert abs(r["cost_comply"] - th.p5_cost_comply(qs, P.c5, P.beta5, P.D5, P.qH, P.alpha,
                                                    P.F5)) < 1.5


# ---------------------------------------------------------------------------
# registry, provenance and merged results
# ---------------------------------------------------------------------------
def test_registry_unique_ids_and_seeds():
    conds = ex.build_conditions()
    ids = [c["id"] for c in conds]
    assert len(ids) == len(set(ids))
    assert len(conds) == 104
    assert len({c["seed"] for c in conds}) == len(conds)
    assert all(c["seed"] == ex.SEED_BASE + ex.SEED_STRIDE * i for i, c in enumerate(conds))
    assert ex.SEED_STRIDE > ex.N_SEEDS
    spans = sorted((c["seed"], c["seed"] + ex.N_SEEDS - 1) for c in conds)
    assert all(spans[i][1] < spans[i + 1][0] for i in range(len(spans) - 1))


def test_part_hash_tamper_detection():
    c = ex.build_conditions()[0]
    part = ex._run_condition(c)
    assert ex.part_problems(part, c) == []
    bad = copy.deepcopy(part)
    bad["meas"]["share"]["mean"] += 1e-9
    assert any("content hash mismatch" in p for p in ex.part_problems(bad, c))
    bad2 = copy.deepcopy(part)
    bad2["provenance"]["code_sha256"] = "0" * 64
    assert any("different code" in p for p in ex.part_problems(bad2, c))
    bad3 = copy.deepcopy(part)
    bad3["provenance"]["condition_sha256"] = "0" * 64
    assert any("different condition" in p for p in ex.part_problems(bad3, c))


def test_merged_results_integrity():
    res = json.loads((STUDY / "results" / "race_results.json").read_text(encoding="utf-8"))
    conds = ex.build_conditions()
    assert res["meta"]["n_conditions"] == len(conds) == 104
    assert res["meta"]["n_seeds"] == 30
    assert set(res["conditions"]) == {c["id"] for c in conds}
    for cid, c in res["conditions"].items():
        assert len(c["meas"][next(iter(c["meas"]))]["seed"]) == 30
    assert res["meta"]["code_sha256"] == ex.code_sha256()
    assert ex.provenance_problems() == []


def test_merged_json_sha_matches_manuscript_token():
    sha = hashlib.sha256((STUDY / "results" / "race_results.json").read_bytes()).hexdigest()
    macros = (STUDY / "paper" / "macros.tex").read_text(encoding="utf-8")
    assert ("\\newcommand{\\RsResShaFull}{%s}" % sha) in macros


def test_result_close_to_theory_per_group():
    res = json.loads((STUDY / "results" / "race_results.json").read_text(encoding="utf-8"))
    for cid, c in res["conditions"].items():
        g = c["group"]
        t, m = c["theory"], c["meas"]
        if g == "P1":
            assert abs(m["share"]["mean"] - t["share"]) < 0.005, cid
            assert abs(m["accident"]["mean"] - t["accident"]) < 0.005, cid
            assert abs(m["payoff"]["mean"] - t["payoff"]) < 0.6, cid
            assert abs(m["dev_gain"]["mean"] - t["dev_gain"]) < 0.6, cid
        elif g == "P2":
            assert abs(m["surplus"]["mean"] - t["surplus"]) < 0.2, cid
            assert abs(m["v_coop"]["mean"] - t["v_coop"]) < 1e-9, cid
            assert abs(m["v_dev"]["mean"] - t["v_dev"]) < 0.2, cid
        elif g == "P3":
            for z in ("N", "M", "S", "I", "T"):
                assert abs(m["cost_" + z]["mean"] - t["cost_" + z]) < 1.0, (cid, z)
        elif g == "P4a":
            for i in range(5):
                assert abs(m["harm_%d" % i]["mean"] - t["harm_N"][i]) < 1.0, cid
                assert abs(m["acc_%d" % i]["mean"] - t["acc_N"][i]) < 0.002, cid
        elif g == "P4b":
            for i in range(5):
                assert abs(m["p_%d" % i]["mean"] - t["p"][i]) < 0.005, cid
        elif g == "P5":
            assert abs(m["x"]["mean"] - t["x_star"]) < 0.01, cid
            assert abs(m["q"]["mean"] - t["q_star"]) < 0.01, cid
            assert abs(m["cost_comply"]["mean"] - t["cost_comply"]) < 0.6, cid
            assert abs(m["cost_wash"]["mean"] - t["cost_wash"]) < 0.6, cid
            assert abs(m["audit_net"]["mean"] - t["audit_net_theory"]) < 0.6, cid
            assert abs(m["J"]["mean"] - t["J_mixed"]) < 0.8, cid


def test_formula_claims_match_main_tex():
    maintex = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    st = fc.status(maintex)
    assert st["n_fail"] == 0, st["fails"][:3]
    assert st["n_claims"] == len(fc.CLAIMS) == 18


def test_theory_verification_record_has_no_timing_field():
    verif = json.loads((STUDY / "results" / "theory_verification.json").read_text(encoding="utf-8"))
    assert verif["n_fail"] == 0
    assert verif["verdict"] == "PASS"
    assert verif["n_checks"] > 500
    for grp in verif["groups"].values():
        assert "seconds" not in grp
        assert "time" not in grp


def test_verify_theory_has_no_self_cancelling_check():
    import check_numbers as cn
    src = (STUDY / "src" / "verify_theory.py").read_text(encoding="utf-8")
    assert "* 0.0" not in src
    assert "0.0 *" not in src
    # audit m-11: G1 now scans src/*.py too (g.check vacuous conditions, tautologies)
    assert cn.check_vacuous_tests() == []


def test_study_files_exist():
    for name in ("README.md", "README.ko.md", "AUDIT_CHECKLIST.md", "manuscript_kr.md",
                 "src/check_numbers.py", "src/theory.py", "src/code_hash.py",
                 "paper/main.tex", "paper/main.pdf", "paper/refs.bib",
                 "race_safety_package.zip"):
        assert (STUDY / name).is_file(), name


def test_readme_status_and_limitations_sections():
    en = (STUDY / "README.md").read_text(encoding="utf-8")
    ko = (STUDY / "README.ko.md").read_text(encoding="utf-8")
    assert "Validation status" in en and "Known limitations" in en
    assert "검증 상태" in ko and "알려진 한계" in ko


# ---------------------------------------------------------------------------
# regression checks for printed proposition statements (L-150)
# ---------------------------------------------------------------------------
def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _maintex() -> str:
    return _norm((STUDY / "paper" / "main.tex").read_text(encoding="utf-8"))


def test_printed_collapse_operator_is_strict():
    s = _maintex()
    assert ("Audit collapses to zero exactly when the first-mover prize covers the "
            "private expected harm at zero audit, $R\\ge 4B=4\\beta H$") in s
    # at equality the audit is zero; just below it is positive
    Rc = th.p1_collapse_R(P.beta, P.D, P.q0)
    assert th.p1_audit_star(P.k, P.beta, P.D, P.q0, Rc) == 0.0
    assert th.p1_audit_star(P.k, P.beta, P.D, P.q0, Rc * 0.999) > 0.0


def test_printed_p3_statements_match_code():
    s = _maintex()
    assert "$H_{TM}$ increases in $k$, $\\beta$, $c_T$ and $A_M$ and decreases in $A_T$" in s
    k, b = P.k3, P.beta3
    assert th.p3_H_TM(k + 1, b, P.c_T, P.A_M, P.A_T) > th.p3_H_TM(k, b, P.c_T, P.A_M, P.A_T)
    assert th.p3_H_TM(k, b, P.c_T, P.A_M, P.A_T + 0.01) < th.p3_H_TM(k, b, P.c_T, P.A_M, P.A_T)
    assert "$H_{MI}$ increases in $k$, $\\bar m$, $\\lambda$ and $A_I$ and decreases in $A_M$" in s
    assert th.p3_H_MI(k, P.mbar + 0.01, P.lam, P.A_M, P.A_I) > th.p3_H_MI(
        k, P.mbar, P.lam, P.A_M, P.A_I)
    assert th.p3_H_MI(k, P.mbar, P.lam, P.A_M + 0.01, P.A_I) < th.p3_H_MI(
        k, P.mbar, P.lam, P.A_M, P.A_I)


def test_printed_p4b_statements_match_code():
    s = _maintex()
    assert "an equiproportional change in $S$ leaves $p_i^{\\star}$ and $e_i^{\\star}$ unchanged" in s
    H = [th.p4_harm(P.D4, P.q04, x) for x in P.shares]
    def alloc(Sv):
        xs = [th.p4b_x(h, k, Sv, P.gamma) for h, k in zip(H, P.kfleet)]
        mu = th.p4b_mu(xs, P.gamma, P.B4)
        return [th.p4b_p(x, mu) for x in xs], [th.p4b_effort(x, mu, P.gamma) for x in xs]
    p0, e0 = alloc(P.S4)
    p1, e1 = alloc(P.S4 * 1.5)
    assert max(abs(a - b) for a, b in zip(p0, p1)) < 1e-12
    assert max(abs(a - b) for a, b in zip(e0, e1)) < 1e-12


def test_printed_p5_boundary_and_indifference():
    s = _maintex()
    assert "$G<\\theta(S+G)-\\alpha F$" in s
    G = th.p5_G(P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL)
    T = th.p5_T(P.theta, P.S5, G, P.alpha, P.F5)
    assert 0.0 < G < T
    qs = th.p5_qstar(P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL, P.theta, P.alpha, P.S5, P.F5)
    assert th.p5_gap(qs, P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL, P.theta, P.alpha,
                     P.S5, P.F5) == pytest.approx(0.0, abs=1e-12)


# ---------------------------------------------------------------------------
# audit Round 1 regression tests (M-1, m-1..m-12) — 2026-12-23
# ---------------------------------------------------------------------------
def _norm_tex(path: Path) -> str:
    return _norm(path.read_text(encoding="utf-8"))


def _macros() -> dict:
    txt = (STUDY / "paper" / "macros.tex").read_text(encoding="utf-8")
    return {m.group(1): m.group(2)
            for m in re.finditer(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}", txt)}


def _claims() -> dict:
    rows = json.loads((STUDY / "results" / "macro_claims.json").read_text(encoding="utf-8"))
    return {r[0]: r[1] for r in rows}


def _results() -> dict:
    return json.loads((STUDY / "results" / "race_results.json").read_text(encoding="utf-8"))


def test_audit_M1_alpha02_example_uses_p5_alpha02_macro():
    res = _results()
    c = res["conditions"]["p5_alpha02"]
    assert abs(c["hyper"]["alpha"] - 0.2) < 1e-12 and abs(c["hyper"]["c"] - 32.0) < 1e-12
    qs, xs = c["theory"]["q_star"], c["theory"]["x_star"]
    assert abs(qs - 0.18181818181818196) < 1e-12
    assert abs(xs - 0.6097560975609756) < 1e-12
    # the c = 40 condition is a different number (0.3704) and must not be printed at alpha = 0.2
    assert abs(res["conditions"]["p5_c40"]["theory"]["q_star"] - 0.3703703703703705) < 1e-12
    mac = _macros()
    assert mac["RsQstarAlphaZeroTwo"] == "0.1818"
    assert mac["RsXstarAlphaZeroTwo"] == "0.6098"
    assert "QstarCforty" not in mac and "RsQstarCforty" not in mac
    claims = _claims()
    assert claims["RsQstarAlphaZeroTwo"] == "derived:QstarAlphaZeroTwo"
    assert claims["RsXstarAlphaZeroTwo"] == "derived:XstarAlphaZeroTwo"
    s = _norm_tex(STUDY / "paper" / "main.tex")
    assert "raising $\\alpha$ to $0.2$ gives $q^{\\star}=\\RsQstarAlphaZeroTwo$ and lowers $x^{\\star}$ to $\\RsXstarAlphaZeroTwo$" in s
    assert "to $\\RsQstarAlphaZeroTwo$ at $\\alpha=0.2$) and lowers $x^{\\star}$ (to $\\RsXstarAlphaZeroTwo$)" in s
    assert "RsQstarCforty" not in s
    # the generated table row for alpha02 carries the same value
    tab = (STUDY / "paper" / "tables" / "tab_p5_wash.tex").read_text(encoding="utf-8")
    row = [ln for ln in tab.splitlines() if ln.startswith("alpha02 &")][0]
    assert "0.1818" in row and "0.6098" in row


# macro -> (derived key, condition, field, allowed overridden parameters, printed token)
_P5_WIRING = [
    ("RsQstarTheta", "QstarTheta", "p5_theta05", "q_star", ["theta"], "$\\theta=0.5$"),
    ("RsXstarTheta", "XstarTheta", "p5_theta05", "x_star", ["theta"], "$\\theta=0.5$"),
    ("RsQstarThetaNine", "QstarThetaNine", "p5_theta09", "q_star", ["theta"], "$\\theta=0.9$"),
    ("RsXstarThetaNine", "XstarThetaNine", "p5_theta09", "x_star", ["theta"], "$\\theta=0.9$"),
    ("RsQstarAlphaZeroTwo", "QstarAlphaZeroTwo", "p5_alpha02", "q_star", ["alpha"],
     "raising $\\alpha$ to $0.2$"),
    ("RsXstarAlphaZeroTwo", "XstarAlphaZeroTwo", "p5_alpha02", "x_star", ["alpha"],
     "raising $\\alpha$ to $0.2$"),
    ("RsXstarAtwenty", "XstarAtwenty", "p5_A20", "x_star", ["A"], "$A=20$"),
    ("RsXstarAfive", "XstarAfive", "p5_A5", "x_star", ["A"], "$A=5$"),
    ("RsQstarQLfour", "QstarQLfour", "p5_qL04", "q_star", ["qL"], "$q_L=0.04$"),
    ("RsXstarQLfour", "XstarQLfour", "p5_qL04", "x_star", ["qL"], "$q_L=0.04$"),
    ("RsQstarBetaTw", "QstarBetaTw", "p5_beta02", "q_star", ["beta"], "$\\beta=0.2$"),
    ("RsQstarFforty", "QstarFforty", "p5_F40", "q_star", ["F"], "$F=40$"),
    ("RsQstarSsixty", "QstarSsixty", "p5_S60", "q_star", ["S"], "$S=60$"),
    ("RsQstarCtwentyeight", "QstarCtwentyeight", "p5_c28", "q_star", ["c"], "$c=28$"),
    ("RsQstarMixb", "QstarMixb", "p5_mixB", "q_star", ["c", "cw", "beta", "D", "qH", "qL",
                                                         "theta", "alpha", "S", "F", "A", "CF"], ""),
    ("RsXstarMixb", "XstarMixb", "p5_mixB", "x_star", ["c", "cw", "beta", "D", "qH", "qL",
                                                        "theta", "alpha", "S", "F", "A", "CF"], ""),
]


def test_audit_m12_condition_macros_are_bound_to_the_matching_condition_and_sentence():
    """M-1-type wiring guard: each condition-derived macro must come from the condition whose
    parameters match the name and the sentence it is printed in (audit M-1, m-12)."""
    res = _results()
    base = res["conditions"]["p5_base"]["hyper"]
    keys = ("c", "cw", "beta", "D", "qH", "qL", "theta", "alpha", "S", "F", "A", "CF")
    mac, claims = _macros(), _claims()
    tex = _norm_tex(STUDY / "paper" / "main.tex")
    for macro, key, cid, field, changed, token in _P5_WIRING:
        assert claims[macro] == "derived:" + key, (macro, claims.get(macro))
        hyper = res["conditions"][cid]["hyper"]
        diff = sorted(k for k in keys if abs(hyper[k] - base[k]) > 1e-12)
        assert sorted(changed) == diff, (macro, cid, diff)
        val = res["conditions"][cid]["theory"][field]
        assert mac[macro] == ("%.4f" % val), (macro, mac[macro], val)
        if token:
            # the clause containing the macro must print the parameter value of its condition
            clauses = [c.strip() for c in re.split(r";", tex) if ("\\" + macro) in c]
            assert clauses and any(token in c for c in clauses), (macro, token, clauses)


def test_audit_m2_p4a_interior_condition_printed_and_witness():
    s = _norm_tex(STUDY / "paper" / "main.tex")
    assert "The last expression is the interior-regime form and requires $H_i/k_i\\le 1$" in s
    assert "In the interior regime the leader (largest $H_i/k_i$) audits most and carries the largest absolute gap" in s
    assert ("for $1<H_i/k_i\\le1/\\beta$ the social audit is capped at $1$ and the gap is "
            "$1-\\beta H_i/k_i<(1-\\beta)H_i/k_i$, while for $H_i/k_i\\ge1/\\beta$ both audits "
            "are capped at $1$ and the gap is $0$ (in general "
            "$a_i^{o}-a_i^{N}=1-\\min\\{1,\\beta H_i/k_i\\}$)") in s
    # witness from the audit: beta = 0.4, leader H/k = 2 gives gap 0.2 not 1.2, and a follower
    # with H/k = 1.5 has the larger gap 0.4
    beta, D, q0, k = 0.4, 5000.0, 0.01, 50.0
    sh_lead, sh_fol = 1.0, 0.375  # H_lead = 100 -> H/k = 2 ; H_fol = 37.5/k=50 -> 0.75
    # construct directly on H/k via shares scaled so H_lead/k = 2 and H_fol/100 = 1.5
    H_lead, H_fol = beta * 0 + 2.0 * 50.0, 1.5 * 100.0
    a_o = min(1.0, H_lead / 50.0)
    a_N = min(1.0, beta * H_lead / 50.0)
    assert abs(a_o - 1.0) < 1e-15 and abs(a_N - 0.8) < 1e-15
    assert abs((a_o - a_N) - 0.2) < 1e-12 and abs((1 - beta) * H_lead / 50.0 - 1.2) < 1e-12
    gap_lead = a_o - a_N
    gap_fol = (1 - beta) * H_fol / 100.0
    assert abs(gap_fol - 0.6 * 1.5) < 1e-12
    # baseline P4a conditions are all interior
    res = _results()
    for cid, c in res["conditions"].items():
        if c["group"] == "P4a":
            for h, kk in zip(c["theory"]["H"], c["hyper"]["kfleet"]):
                assert h / kk <= 1.0, cid
    # the printed definition of the gap uses min operators; p4_gap handles the corner
    assert abs(th.p4_gap(1.0, 50.0, beta, 5000.0, 0.02) - 0.2) < 1e-12
    # audit N-3: for H_i/k_i >= 1/beta both audits are capped and the gap is 0
    # witness: beta = 0.4, H_i/k_i = 2 (corner) -> 0.2 ; H_i/k_i = 3 (> 1/beta = 2.5) -> 0
    assert abs(th.p4_gap(2.0, 50.0, beta, 5000.0, 0.01) - (1.0 - beta * 2.0)) < 1e-12
    assert th.p4_audit_opt(3.0, 50.0, 5000.0, 0.01) == 1.0
    assert th.p4_audit_N(3.0, 50.0, beta, 5000.0, 0.01) == 1.0
    assert th.p4_gap(3.0, 50.0, beta, 5000.0, 0.01) == 0.0
    assert abs((1.0 - beta * 3.0)) > 0.0 and (1.0 - beta * 3.0) < 0.0


def test_audit_m2_follower_gap_can_exceed_leader_gap_outside_interior():
    # H_i/k_i = 2 (leader, gap 0.2) versus H_j/k_j = 1.5 (follower, gap 0.4): the printed
    # "largest absolute gap" claim needs the interior condition
    beta = 0.4
    gap_leader = th.p4_audit_opt(0.55, 50.0, 5000.0, 0.02) - th.p4_audit_N(0.55, 50.0, beta,
                                                                          5000.0, 0.02)
    gap_follower = th.p4_gap(0.44, 46.5, beta, 5000.0, 0.02)
    assert gap_follower > gap_leader + 1e-6


def test_audit_m3_p5_compliance_dominance_condition():
    s = _norm_tex(STUDY / "paper" / "main.tex")
    assert "If $G\\le 0$ and $\\theta(S+G)\\ge\\alpha F$ compliance is weakly dominant (autonomous compliance)" in s
    assert "if $G>0$ and $\\theta(S+G)\\le\\alpha F$ auditing cannot deter" in s
    assert "in the remaining case $G\\le 0$ and $\\theta(S+G)<\\alpha F$ washing is cheaper above $q=G/[\\theta(S+G)-\\alpha F]$" in s
    ko = re.sub(r"\s+", " ", (STUDY / "manuscript_kr.md").read_text(encoding="utf-8"))
    assert "$G\\le0$이고 $\\theta(S+G)\\ge\\alpha F$일 때만 준수가 (약하게) 우세" in ko
    # witness (audit): G = -0.1 with T = -2.07 makes washing cheaper at q = 1
    kw = dict(cw=2.0, beta=0.5, D=1000.0, qH=0.01, qL=0.06)
    G = th.p5_G(26.9, **kw)
    T = th.p5_T(0.7, 40.0, G, 0.5, 60.0)
    assert abs(G + 0.1) < 1e-12 and abs(T + 2.07) < 1e-12
    assert th.p5_gap(0.0, 26.9, **kw, theta=0.7, alpha=0.5, S=40.0, F=60.0) > 0.0
    assert th.p5_gap(1.0, 26.9, **kw, theta=0.7, alpha=0.5, S=40.0, F=60.0) < 0.0
    # with T >= 0 (baseline alpha, F) and G <= 0 compliance holds for every q
    for c in (26.0, 26.9, 27.0):
        for q in (0.0, 0.1, 0.5, 1.0):
            assert th.p5_gap(q, c, **kw, theta=0.7, alpha=0.1, S=40.0, F=20.0) >= -1e-12


def test_audit_m4_htm_domain_and_appendix_correction():
    s = _norm_tex(STUDY / "paper" / "main.tex")
    assert "where $H_{TM}$ is the root on the mandate branch $D_M=0$ and is valid when $H_{TM}\\le k\\bar m$" in s
    assert "Equating $J_T=J_M$ on the mandate branch $D_M=0$ gives the quadratic whose positive root is \\eqref{eq:switchTM}, used when $H_{TM}\\le k\\bar m$" in s
    assert "sum of convex quadratics" not in s
    HT = th.p3_H_TM(P.k3, P.beta3, P.c_T, P.A_M, P.A_T)
    assert HT <= P.k3 * P.mbar
    assert th.p3_dist_mandate(HT, P.k3, P.mbar) == 0.0
    assert th.p3_dist_mandate(P.k3 * P.mbar * 1.01, P.k3, P.mbar) > 0.0
    # the second J_T = J_M crossing is above k, where insurance is cheapest
    J = lambda h: th.p3_costs(h, P.k3, P.beta3, P.mbar, P.A_M, P.c_s, P.A_S, P.lam, P.A_I,
                              P.c_T, P.A_T)
    lo, hi = P.k3 * P.mbar, 2.6 * P.k3
    assert J(lo)["T"] - J(lo)["M"] > 0.0 and J(hi)["T"] - J(hi)["M"] < 0.0
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if (J(mid)["T"] - J(mid)["M"]) > 0.0:
            lo = mid
        else:
            hi = mid
    root = 0.5 * (lo + hi)
    assert abs(root - 170.7) < 0.1 and root > P.k3
    assert J(root)["I"] < J(root)["T"]
    # J_N, J_S, J_T are concave quadratics on H <= k (H^2 coefficient negative)
    for z, fn in (("N", lambda h: th.p3_dist_none(h, P.k3, P.beta3)),
                  ("S", lambda h: th.p3_dist_sanction(h, P.k3, P.beta3, P.c_s)),
                  ("T", lambda h: th.p3_dist_public_audit(h, P.k3, P.beta3, P.c_T)),
                  ("I", lambda h: th.p3_dist_insurance(h, P.k3, P.lam))):
        a, b, c = 40.0, 45.0, 50.0
        second = (J(c)[z] - 2.0 * J(b)[z] + J(a)[z])
        assert second < 0.0, z


def test_audit_m5_p4b_active_set_condition_printed_and_single_firm_witness():
    s = _norm_tex(STUDY / "paper" / "main.tex")
    assert "On a fixed active set with $|\\mathcal A|\\ge2$" in s
    assert "when $|\\mathcal A|=1$ the single active firm has $p_i^{\\star}=1-e^{-\\gamma B}$ and $e_i^{\\star}=B$, independent of $H_i$ and $k_i$" in s
    xs = [7.5, 3.75, 2.25, 1.8, 1.2]
    mu1 = th.p4b_mu(xs, 1.0, 0.05)
    assert th.p4b_active(xs, mu1) == [0]
    p1 = th.p4b_p(xs[0], mu1)
    assert abs(p1 - (1.0 - math.exp(-0.05))) < 1e-10
    assert abs(th.p4b_effort(xs[0], mu1, 1.0) - 0.05) < 1e-10
    xs2 = [2.0 * x for x in xs]
    mu2 = th.p4b_mu(xs2, 1.0, 0.05)
    assert abs(th.p4b_p(xs2[0], mu2) - p1) < 1e-10


def test_audit_m6_p2_boundary_row_uses_tolerance():
    tab = (STUDY / "paper" / "tables" / "tab_p2_repeat.tex").read_text(encoding="utf-8")
    rows = {ln.split(" & ")[0]: ln for ln in tab.splitlines() if " & " in ln}
    assert "0.000 & Y" in rows["delta07"], rows["delta07"]
    assert "-0.000" not in rows["delta07"]
    assert rows["delta06"].rstrip().endswith("N \\\\") and rows["delta09"].rstrip().endswith("Y \\\\")
    sur = th.p2_surplus(0.7, 6.0, 0.25, 10.0, 20.0)
    assert abs(sur) < 1e-12 and sur < 0.0
    assert "10^{-12}" in tab  # caption documents the tolerance


def test_audit_m7_figures_labels_legend_and_interior_range():
    src = (STUDY / "src" / "make_figures.py").read_text(encoding="utf-8")
    # fig3(a): legend moved off the switch labels; fig3(b) grid stops at a_I = 1
    # audit N-2: 'loc="lower right"' also matches fig2(a); pin the fig3(a)-unique call
    call = 'ax.legend(fontsize=7.0, loc="lower right")'
    assert 'ax.legend(fontsize=7.2, loc="lower right")' in src   # fig2(a) shares the same loc
    assert call in src and src.count(call) == 1
    fig3_body = src[src.index("def fig3("):src.index("def fig4(")]
    assert call in fig3_body
    reverted = src.replace(call, 'ax.legend(fontsize=7.0, loc="upper left")')
    assert reverted != src and call not in reverted
    assert "Hs_int = np.linspace(2.0, P.k3 / (1.0 + P.lam), 500)" in src
    assert "firm $p_i^{\\\\star}$ (closed form)" in src
    assert "firm $e_i^{\\\\star}$ (closed form)" in src
    assert "firm_offsets" in src
    assert "P5 condition $x^{\\\\star}$ (closed form)" in src
    # witness: at H = 92 the insurance formula is outside its interior regime (a_I > 1)
    assert abs(th.p3_a_insurance(P.k3 / (1.0 + P.lam), P.k3, P.lam) - 1.0) < 1e-12
    assert th.p3_a_insurance(92.0, P.k3, P.lam) == 1.0
    assert (1.0 + P.lam) * 92.0 / P.k3 > 1.0
    # captions in main.tex say the interior range
    s = _norm_tex(STUDY / "paper" / "main.tex")
    assert "(b) Distortions $D_z$ against $H$ in the interior regimes $a_z<1$" in s


def test_audit_m8_abstract_operator_matches_proposition():
    s = _norm_tex(STUDY / "paper" / "main.tex")
    assert "if and only if the discount factor is at least $\\delta^{\\star}=\\RsDeltastar$" in s
    assert "exceeds $\\delta^{\\star}" not in s
    assert "only at or above a discount threshold" in s
    # the proposition itself is delta >= delta*
    assert "\\delta\\ge\\delta^{\\star}=\\frac{c-pL}{pF}" in s


def test_audit_m9_beta_share_wording_and_m10_deviation_gains():
    s = _norm_tex(STUDY / "paper" / "main.tex")
    assert "a lower liability share gives $a^{\\star}=\\RsAstarBetatwenty$ at $\\beta=0.2$ and $\\RsAstarBetaten$ at $\\beta=0.1$, while a higher share gives $\\RsAstarBetaninety$ at $\\beta=0.9$" in s
    assert "The best deviation is a downward one" not in s
    assert "the deviation gain from raising $a$ by $0.1$ is $\\RsDevgain<0$ and the gain from lowering it by $0.1$ is $\\RsDevgainDown<0$" in s
    mac = _macros()
    up, down = float(mac["RsDevgain"]), float(mac["RsDevgainDown"])
    assert up < 0.0 and down < 0.0 and down > up
    a = th.p1_audit_star(P.k, P.beta, P.D, P.q0, P.R)
    p0 = th.p1_payoff(a, a, P.k, P.beta, P.D, P.q0, P.R)
    up_true = th.p1_payoff(a + 0.1, a, P.k, P.beta, P.D, P.q0, P.R) - p0
    down_true = th.p1_payoff(a - 0.1, a, P.k, P.beta, P.D, P.q0, P.R) - p0
    assert abs(up - up_true) < 5e-4 and abs(down - down_true) < 5e-4
    assert abs(down_true - up_true - 0.0028) < 1e-4


def test_audit_m11_verify_theory_has_no_placeholder_and_samples_enforcement_boundary():
    import ast
    import check_numbers as cn
    src = (STUDY / "src" / "verify_theory.py").read_text(encoding="utf-8")
    assert "emargin(A) > 0.0 or emargin(A) < 0.0" not in src
    assert "else True" not in src
    assert "P5 enforcement boundary emargin(A_e) = 0" in src
    assert "P5 enforcement boundary sign flip" in src
    assert "P4a saturated gap below the closed form" in src
    # audit N-1: pin the tolerance literal and show the check fails off the boundary
    pinned = 'g.check(abs(emargin(A_e)) < 1e-10, "P5 enforcement boundary emargin(A_e) = 0",'
    assert pinned in src
    relaxed = src.replace('g.check(abs(emargin(A_e)) < 1e-10,',
                          'g.check(abs(emargin(A_e)) < 1e9,')
    assert relaxed != src and pinned not in relaxed
    hyper = _results()["conditions"]["p5_base"]["hyper"]
    p5_args = (hyper["c"], hyper["cw"], hyper["beta"], hyper["D"], hyper["qH"], hyper["qL"],
               hyper["theta"], hyper["alpha"], hyper["S"], hyper["F"])
    qs = th.p5_qstar(*p5_args)
    dD = th.p5_DeltaD(hyper["D"], hyper["qH"], hyper["qL"])
    A_e = dD / qs - hyper["alpha"] * hyper["CF"]
    em = lambda a_val: th.p5_enforce_margin(*p5_args, a_val, hyper["CF"])
    assert abs(em(A_e)) < 1e-10
    off = A_e * (1.0 + 1e-4)   # same +/-1e-4 step as the verifier's sign-flip check
    assert abs(em(off)) > 1e-10        # the 1e-10 check really fails off the boundary
    assert abs(em(off)) < 1e9          # relaxing the tolerance to 1e9 would swallow it
    assert cn.check_vacuous_tests() == []
    # the tightened G1 helpers really flag the old placeholder forms
    assert cn._vacuous_expr_reason(ast.parse("True or x > 0", mode="eval").body) is not None
    assert cn._vacuous_expr_reason(ast.parse("cond if x else True", mode="eval").body) is not None
    assert cn._vacuous_expr_reason(ast.parse("x > 0", mode="eval").body) is None
    assert cn._is_tautological_placeholder(
        ast.parse("emargin(A) > 0.0 or emargin(A) < 0.0", mode="eval").body)
    assert not cn._is_tautological_placeholder(
        ast.parse("emargin(A) > 0.0 or emargin(B) < 0.0", mode="eval").body)
    verif = json.loads((STUDY / "results" / "theory_verification.json").read_text(encoding="utf-8"))
    assert verif["verdict"] == "PASS" and verif["n_fail"] == 0
    assert len(verif["groups"]) == 13 and verif["n_checks"] >= 1103


def test_audit_m1_readme_and_index_deviations_match_results():
    import build_tables as bt
    res = _results()
    verif = json.loads((STUDY / "results" / "theory_verification.json").read_text(encoding="utf-8"))
    bib = json.loads((STUDY / "results" / "bib_verification.json").read_text(encoding="utf-8"))
    d = bt.derived(res, verif, bib)
    assert abs(d["PfourADev"] - 0.2633333333333333) < 1e-9
    assert abs(d["PfiveDev"] - 0.14985497007071302) < 1e-9
    en = (STUDY / "README.md").read_text(encoding="utf-8")
    ko = (STUDY / "README.ko.md").read_text(encoding="utf-8")
    idx = json.loads((STUDY.parent.parent / "knowledge" / "RESEARCH_INDEX.json").read_text(encoding="utf-8"))
    entry = [st for st in idx["studies"] if st["id"] == "S24"][0]
    idx_text = json.dumps(entry, ensure_ascii=False)
    for txt in (en, ko, idx_text):
        assert "0.26333" in txt and "0.14985" in txt
        assert "0.26330" not in txt and "0.14393" not in txt


def test_audit_r2_status_sync_round2_publishable():
    en = (STUDY / "README.md").read_text(encoding="utf-8")
    ko = (STUDY / "README.ko.md").read_text(encoding="utf-8")
    ms = (STUDY / "manuscript_kr.md").read_text(encoding="utf-8")
    ck = (STUDY / "AUDIT_CHECKLIST.md").read_text(encoding="utf-8")
    resp = (STUDY / "audit_response.md").read_text(encoding="utf-8")
    assert (STUDY / "audit_response.md").is_file()
    for name, txt in (("README.md", en), ("README.ko.md", ko), ("manuscript_kr.md", ms),
                      ("AUDIT_CHECKLIST.md", ck), ("audit_response.md", resp)):
        assert "8.0" in txt and "9.2" in txt, name
        for item in ("N-1", "N-2", "N-3", "N-4"):
            assert item in txt, (name, item)
        assert "M-1" in txt and "m-1" in txt and "m-12" in txt, name
    mt = _norm_tex(STUDY / "paper" / "main.tex")
    assert "score $8.0/10$, conditional hold" in mt
    assert "score $9.2/10$, publishable" in mt
    raw = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    assert "third-party independent adversarial audit has not yet been performed" not in raw
    idx = json.loads((STUDY.parent.parent / "knowledge" / "RESEARCH_INDEX.json").read_text(encoding="utf-8"))
    entry = [st for st in idx["studies"] if st["id"] == "S24"][0]
    flat = json.dumps(entry, ensure_ascii=False).lower()
    assert "9.2/10" in flat and "publishable" in flat
    for item in ("n-1", "n-2", "n-3", "n-4"):
        assert item in flat, item
    assert "second-round re-audit pending" not in flat
    assert "not yet run: rule-5 independent re-audit" not in flat
    assert "awaiting the second-round re-audit" not in flat
    assert "public site publication" not in flat


def test_audit_r2_n4_appendix_interior_bound_for_insurance():
    s = _norm_tex(STUDY / "paper" / "main.tex")
    assert ("On the range where every instrument is in its own interior regime $a_z<1$ — "
            "$H\\le k$ for $N$, $S$, $T$ and the social optimum, and $H<k/(1+\\lambda)$ "
            "($=86.96$ at the baseline) for insurance $I$ — each $J_z$ is a concave quadratic in $H$") in s
    assert "On the interior region $H\\le k$ (where $a^{o}=H/k\\le1$) each $J_z$ is a concave quadratic" not in s
    # witness (audit N-4): at H = 95 the insurance instrument is past a_I = 1 (boundary 86.96)
    assert abs(P.k3 / (1.0 + P.lam) - 86.95652173913044) < 1e-9
    assert th.p3_a_insurance(95.0, P.k3, P.lam) == 1.0
    J = th.p3_costs(95.0, P.k3, P.beta3, P.mbar, P.A_M, P.c_s, P.A_S, P.lam, P.A_I, P.c_T, P.A_T)
    Jopt = th.p3_J_opt(95.0, P.k3)
    D_I_formula = P.lam * 95.0 - (2.0 * P.lam + P.lam * P.lam) * 95.0 ** 2 / (2.0 * P.k3)
    assert abs(D_I_formula + 0.3028125) < 1e-6 and D_I_formula < 0.0
    assert abs((J["I"] - Jopt) - 0.625) < 1e-9   # true excess cost incl. A_I, constant k/2 + A_I - J^o
    th_src = (STUDY / "src" / "theory.py").read_text(encoding="utf-8")
    assert "for insurance H < k/(1 + lambda)" in th_src


def test_audit_r2_n1_tolerance_literal_pinned_and_negative_control():
    """N-1: a relaxed enforcement-boundary tolerance (1e-10 -> 1e9) fails this test."""
    src = (STUDY / "src" / "verify_theory.py").read_text(encoding="utf-8")
    pinned = 'g.check(abs(emargin(A_e)) < 1e-10, "P5 enforcement boundary emargin(A_e) = 0",'
    assert pinned in src
    relaxed = src.replace('g.check(abs(emargin(A_e)) < 1e-10,',
                          'g.check(abs(emargin(A_e)) < 1e9,')
    assert relaxed != src and pinned not in relaxed
    hyper = _results()["conditions"]["p5_base"]["hyper"]
    p5_args = (hyper["c"], hyper["cw"], hyper["beta"], hyper["D"], hyper["qH"], hyper["qL"],
               hyper["theta"], hyper["alpha"], hyper["S"], hyper["F"])
    qs = th.p5_qstar(*p5_args)
    dD = th.p5_DeltaD(hyper["D"], hyper["qH"], hyper["qL"])
    A_e = dD / qs - hyper["alpha"] * hyper["CF"]
    em = lambda a_val: th.p5_enforce_margin(*p5_args, a_val, hyper["CF"])
    assert abs(em(A_e)) < 1e-10
    off = A_e * (1.0 + 1e-4)
    assert abs(em(off)) > 1e-10
    assert abs(em(off)) < 1e9


def test_audit_r2_n2_fig3_legend_call_is_unique_in_make_figures():
    """N-2: a plain 'loc="lower right"' substring also matches fig2; pin the fig3(a) call."""
    src = (STUDY / "src" / "make_figures.py").read_text(encoding="utf-8")
    call = 'ax.legend(fontsize=7.0, loc="lower right")'
    assert 'ax.legend(fontsize=7.2, loc="lower right")' in src
    assert call in src and src.count(call) == 1
    assert call in src[src.index("def fig3("):src.index("def fig4(")]
    reverted = src.replace(call, 'ax.legend(fontsize=7.0, loc="upper left")')
    assert reverted != src and call not in reverted


def test_audit_r2_n3_p4a_capped_gap_statement_and_zero_gap_witness():
    s = _norm_tex(STUDY / "paper" / "main.tex")
    assert "both audits are capped at $1$ and the gap is $0$" in s
    assert "$a_i^{o}-a_i^{N}=1-\\min\\{1,\\beta H_i/k_i\\}$" in s
    ko = re.sub(r"\s+", " ", (STUDY / "manuscript_kr.md").read_text(encoding="utf-8"))
    assert "1<H_i/k_i\\le1/\\beta$" in ko and "H_i/k_i\\ge1/\\beta$" in ko
    assert "1-\\min\\{1,\\beta H_i/k_i\\}" in ko
    th_src = (STUDY / "src" / "theory.py").read_text(encoding="utf-8")
    assert "1 - min{1, beta H_i/k_i}" in th_src and "1/beta" in th_src
    idx = json.loads((STUDY.parent.parent / "knowledge" / "RESEARCH_INDEX.json").read_text(encoding="utf-8"))
    entry = [st for st in idx["studies"] if st["id"] == "S24"][0]
    assert "1 - min{1, beta H_i/k_i}" in json.dumps(entry, ensure_ascii=False)
    # witness (audit N-3): beta = 0.4, H_i/k_i = 3 > 1/beta = 2.5 -> both audits capped, gap 0
    beta, D, q0, k = 0.4, 5000.0, 0.01, 50.0
    assert abs(th.p4_harm(D, q0, 2.0) / k - 2.0) < 1e-12
    assert abs(th.p4_harm(D, q0, 3.0) / k - 3.0) < 1e-12
    assert abs(th.p4_gap(2.0, k, beta, D, q0) - (1.0 - beta * 2.0)) < 1e-12
    assert th.p4_audit_opt(3.0, k, D, q0) == 1.0 and th.p4_audit_N(3.0, k, beta, D, q0) == 1.0
    assert th.p4_gap(3.0, k, beta, D, q0) == 0.0
    assert (1.0 - beta * 3.0) < 0.0

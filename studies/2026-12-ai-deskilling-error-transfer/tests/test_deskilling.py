"""Unit tests for Study 21 — deskilling closed forms, simulations and provenance."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

import experiments as ex            # noqa: E402
import theory as th                 # noqa: E402
import env_deskill as ed            # noqa: E402
import env_team as et               # noqa: E402

P = th.P
EPS = 1e-5


def central_diff(f, x, i, rel=1e-6):
    h = rel * max(1.0, abs(x[i]))
    xp = list(x)
    xm = list(x)
    xp[i] += h
    xm[i] -= h
    return (f(xp) - f(xm)) / (2.0 * h)


def sgn(v, tol=1e-8):
    return 1 if v > tol else (-1 if v < -tol else 0)


# --------------------------------------------------------------------- P1
def test_skill_star_is_fixed_point():
    for (a, lam, d, gam) in [(0.2, 0.4, 0.05, 0.15), (0.5, 0.5, 0.05, 0.2), (0.4, 0.3, 0.08, 0.1)]:
        ss = th.skill_star(a, lam, d, gam)
        assert abs(th.skill_drift(ss, a, lam, d, gam)) < 1e-14


def test_skill_map_geometric_step():
    a, lam, d, gam = 0.4, 0.4, 0.05, 0.15
    ss = th.skill_star(a, lam, d, gam)
    rho = th.conv_factor(a, lam)
    s_t = ss + 0.2
    s_next = th.skill_step(s_t, a, lam, d, gam)
    assert abs((s_next - ss) - rho * (s_t - ss)) < 1e-14


def test_collapse_threshold_both_sides():
    lam, d, gam = 0.4, 0.05, 0.15
    ac = th.a_crit(lam, d, gam)
    assert abs(th.skill_star(ac, lam, d, gam)) < 1e-14
    assert th.skill_star(ac - EPS, lam, d, gam) > 0.0
    assert th.skill_star(ac + EPS, lam, d, gam) < 0.0
    assert not th.is_collapsed(ac - EPS, lam, d, gam)
    assert th.is_collapsed(ac + EPS, lam, d, gam)
    assert th.skill_steady(ac + EPS, lam, d, gam) == 0.0
    # lam <= d collapses everywhere
    assert th.a_crit(0.04, 0.05, 0.15) < 0.0
    assert th.is_collapsed(0.0, 0.04, 0.05, 0.15)
    assert th.skill_steady(0.0, 0.04, 0.05, 0.15) == 0.0


def test_unassisted_state():
    assert abs(th.skill_star(0.0, P.lam, P.d, P.gam) - (1.0 - P.d / P.lam)) < 1e-15
    assert abs(th.s_unassisted(P.lam, P.d) - 0.875) < 1e-15


def test_skill_comparative_statics_all_four():
    f = lambda x: th.skill_star(x[0], x[1], x[2], x[3])
    for p in ([0.4, 0.4, 0.05, 0.15], [0.2, 0.5, 0.05, 0.2], [0.5, 0.6, 0.08, 0.1]):
        assert [sgn(central_diff(f, p, i)) for i in range(4)] == [-1, 1, -1, -1]
    a, lam, d, gam = 0.4, 0.4, 0.05, 0.15
    assert abs(central_diff(f, [a, lam, d, gam], 0) - (-(d + gam) / (lam * (1 - a) ** 2))) < 1e-6


# --------------------------------------------------------------------- P2
def test_team_error_formula_and_continuity():
    e, v0, v1, lam, d, gam = 0.03, 0.1, 0.8, 0.4, 0.05, 0.15
    a = 0.3
    direct = e * (1.0 - (v0 + (v1 - v0) * th.skill_star(a, lam, d, gam)))
    formula = e * ((1 - v1) + (v1 - v0) * (d + gam * a) / (lam * (1 - a)))
    assert abs(direct - formula) < 1e-14
    ac = th.a_crit(lam, d, gam)
    assert abs(th.team_error(ac, e, v0, v1, lam, d, gam) - e * (1 - v0)) < 1e-14
    assert abs(th.team_error(ac + 0.2, e, v0, v1, lam, d, gam) - e * (1 - v0)) < 1e-15


def test_reversal_three_regimes_and_root():
    e, q0, v0, v1, lam, d, gam = 0.03, 0.02, 0.1, 0.8, 0.4, 0.05, 0.15
    thr = th.reversal_threshold(e, q0, v0, v1, lam, d, gam)
    assert abs(th.team_error(thr, e, v0, v1, lam, d, gam) - q0) < 1e-14
    assert th.team_error(thr - EPS, e, v0, v1, lam, d, gam) < q0
    assert th.team_error(thr + EPS, e, v0, v1, lam, d, gam) > q0
    assert 0.0 < thr < th.a_crit(lam, d, gam)
    assert th.reversal_regime(0.02, q0, v0, v1, lam, d) == "none"
    assert th.reversal_threshold(0.02, q0, v0, v1, lam, d, gam) is None
    assert th.reversal_regime(0.08, q0, v0, v1, lam, d) == "all"
    assert th.reversal_threshold(0.08, q0, v0, v1, lam, d, gam) == 0.0
    assert th.team_error(0.0, 0.08, v0, v1, lam, d, gam) > q0


def test_reversal_boundaries_both_sides():
    q0, v0, v1, lam, d, gam = 0.02, 0.1, 0.8, 0.4, 0.05, 0.15
    el = th.e_low(q0, v0)
    eh = th.e_high(q0, v0, v1, lam, d)
    assert el < eh
    assert th.reversal_regime(el - 1e-6, q0, v0, v1, lam, d) == "none"
    assert th.reversal_regime(el + 1e-6, q0, v0, v1, lam, d) == "threshold"
    assert abs(th.reversal_threshold(el + 1e-6, q0, v0, v1, lam, d, gam)
               - th.a_crit(lam, d, gam)) < 1e-4
    assert th.reversal_regime(eh - 1e-6, q0, v0, v1, lam, d) == "threshold"
    assert th.reversal_regime(eh + 1e-6, q0, v0, v1, lam, d) == "all"
    assert abs(th.team_error(0.0, eh, v0, v1, lam, d, gam) - q0) < 1e-15
    assert abs(th.team_error(th.a_crit(lam, d, gam), el, v0, v1, lam, d, gam) - q0) < 1e-15


def test_reversal_comparative_statics_all_seven():
    f = lambda x: th.reversal_threshold(x[0], x[1], x[2], x[3], x[4], x[5], x[6])
    p = [0.03, 0.02, 0.1, 0.8, 0.4, 0.05, 0.15]
    assert [sgn(central_diff(f, p, i)) for i in range(7)] == [-1, 1, 1, 1, 1, -1, -1]


# --------------------------------------------------------------------- P3
def test_blind_fraction_root_and_edges():
    lam, d, gam, a = 0.4, 0.05, 0.15, 0.4
    r = th.blind_fraction(0.6, a, lam, d, gam)
    assert 0.0 < r < 1.0
    assert abs(th.skill_steady(a * (1 - r), lam, d, gam) - 0.6) < 1e-12
    assert th.blind_fraction(0.5, a, lam, d, gam) == 0.0
    s0 = th.s_unassisted(lam, d)
    assert th.blind_fraction(s0 + EPS, a, lam, d, gam) is None
    assert th.blind_fraction(s0, a, lam, d, gam) == 1.0
    assert th.blind_fraction(0.0, a, lam, d, gam) == 0.0
    assert th.blind_fraction(0.6, 0.0, lam, d, gam) == 0.0
    assert abs(th.q_max(0.0, lam, d, gam) - th.a_crit(lam, d, gam)) < 1e-14


def test_blind_fraction_comparative_statics():
    f = lambda x: th.blind_fraction(x[0], x[1], x[2], x[3], x[4])
    p = [0.65, 0.4, 0.4, 0.05, 0.15]
    assert [sgn(central_diff(f, p, i)) for i in range(5)] == [1, 1, -1, 1, 1]


def test_error_ceiling_v_req_s_req_and_feasibility():
    target, e, v0, v1 = 0.01, 0.03, 0.1, 0.8
    for k in (1, 2, 3):
        vr = th.v_req(target, e, k)
        sr = th.s_req(target, e, k, v0, v1)
        assert abs(e * (1 - (v0 + (v1 - v0) * sr)) ** k - target) < 1e-12
        assert abs(vr - 1 + (target / e) ** (1.0 / k)) < 1e-15
    tb = e * (1 - v1) ** 1
    assert th.s_req(tb - 1e-5, e, 1, v0, v1) is None
    assert th.s_req(tb + 1e-5, e, 1, v0, v1) is not None
    assert th.s_req(tb, e, 1, v0, v1) == 1.0
    assert th.s_req(0.03, 0.03, 1, v0, v1) == 0.0
    assert th.s_req(0.028, 0.03, 1, v0, v1) == 0.0


def test_r_req_consistency_and_dual_review_switch():
    r1 = th.r_req(0.01, 0.03, 1, 0.4, 0.1, 0.8, 0.4, 0.05, 0.15)
    r2 = th.r_req(0.01, 0.03, 2, 0.4, 0.1, 0.8, 0.4, 0.05, 0.15)
    sr1 = th.s_req(0.01, 0.03, 1, 0.1, 0.8)
    assert abs(th.skill_steady(0.4 * (1 - r1), 0.4, 0.05, 0.15) - sr1) < 1e-12
    assert r2 == 0.0
    cs = th.c_rev_switch(0.01, 0.03, 0.4, 0.1, 0.8, 0.4, 0.05, 0.15, 1.0)
    assert abs(cs - (r1 - r2)) < 1e-15
    single = 1.0 * r1
    assert cs - 1e-3 + r2 < single
    assert cs + 1e-3 + r2 > single
    assert th.r_req(0.005, 0.03, 1, 0.4, 0.1, 0.8, 0.4, 0.05, 0.15) is None
    assert th.r_req(0.01, 0.04, 1, 0.4, 0.1, 0.8, 0.4, 0.05, 0.15) is None


def test_r_req_comparative_statics_all_nine():
    f = lambda x: th.r_req(x[0], x[1], x[2], x[3], x[4], x[5], x[6], x[7], x[8])
    p = [0.01, 0.03, 1.0, 0.4, 0.1, 0.8, 0.4, 0.05, 0.15]
    assert [sgn(central_diff(f, p, i)) for i in range(9)] == [-1, 1, -1, 1, -1, -1, -1, 1, 1]


# --------------------------------------------------------------------- P4
def test_tiered_allocation_kkt():
    sol = th.tiered_allocate(P.B, P.H4, P.kappa)
    assert abs(sum(sol["x"]) - P.B) < 1e-12
    eta = P.kappa * sol["h_cut"]
    for h, x in zip(P.H4, sol["x"]):
        if x > 0:
            assert abs(h * P.kappa * math.exp(-P.kappa * x) - eta) < 1e-10
        else:
            assert h * P.kappa <= eta + 1e-12
    assert abs(sol["residual"] - sum(min(h, sol["h_cut"]) for h in P.H4)) < 1e-12
    assert abs(sol["residual"] - sum(h * math.exp(-P.kappa * x) for h, x in zip(P.H4, sol["x"]))) < 1e-12


def test_tiered_vs_uniform_and_flat():
    sol = th.tiered_allocate(P.B, P.H4, P.kappa)
    uni = th.uniform_allocate(P.B, P.H4, P.kappa)
    assert sol["residual"] < uni["residual"]
    flat = th.tiered_allocate(P.B, (25.0, 25.0, 25.0, 25.0), P.kappa)
    uflat = th.uniform_allocate(P.B, (25.0, 25.0, 25.0, 25.0), P.kappa)
    assert abs(flat["residual"] - uflat["residual"]) < 1e-12
    assert all(abs(x - P.B / 4) < 1e-12 for x in flat["x"])
    zero = th.tiered_allocate(0.0, P.H4, P.kappa)
    assert all(x == 0.0 for x in zero["x"]) and zero["residual"] == sum(P.H4)


def test_allocation_activation_boundary_both_sides():
    harms, kappa = (100.0, 60.0, 30.0, 10.0), 1.0
    b4 = (math.log(100) + math.log(60) + math.log(30) - 3 * math.log(10)) / kappa
    below = th.tiered_allocate(b4 - 1e-3, harms, kappa)
    above = th.tiered_allocate(b4 + 1e-3, harms, kappa)
    assert below["x"][3] == 0.0 and 3 not in below["active"]
    assert above["x"][3] > 0.0 and 3 in above["active"]
    b2 = math.log(100.0 / 60.0) / kappa
    assert th.tiered_allocate(b2 - 1e-3, harms, kappa)["x"][1] == 0.0
    assert th.tiered_allocate(b2 + 1e-3, harms, kappa)["x"][1] > 0.0


def test_allocation_derivatives():
    h = P.H4
    B = P.B
    sol = th.tiered_allocate(B, h, P.kappa)
    dRdB = central_diff(lambda x: th.tiered_allocate(x[0], h, P.kappa)["residual"], [B], 0)
    assert abs(dRdB + P.kappa * sol["h_cut"]) < 1e-5
    for i in range(4):
        def R_of_hv(v, i=i):
            hh = list(h)
            hh[i] = v[0]
            return th.tiered_allocate(B, hh, P.kappa)["residual"]
        d = central_diff(R_of_hv, [h[i]], 0)
        want = sol["h_cut"] / h[i] if sol["x"][i] > 0 else 1.0
        assert abs(d - want) < 1e-5
    for i in range(3):
        d = central_diff(lambda x, i=i: th.tiered_allocate(x[0], h, P.kappa)["x"][i], [B], 0)
        assert d > 1e-8
    assert abs(th.uniform_allocate(B, h, P.kappa)["residual"]
               - sum(hi * math.exp(-P.kappa * B / 4) for hi in h)) < 1e-12


# --------------------------------------------------------------------- P5
def test_transient_recursion_and_halflife():
    a, lam, d, gam = 0.3, 0.4, 0.05, 0.15
    s = 0.1
    for t in range(1, 15):
        s = th.skill_step(s, a, lam, d, gam)
        assert abs(s - th.skill_transient(0.1, t, a, lam, d, gam)) < 1e-12
    thalf = th.recovery_halflife(a, lam)
    ss = th.skill_star(a, lam, d, gam)
    assert abs(th.skill_transient(0.1, thalf, a, lam, d, gam) - 0.5 * (0.1 + ss)) < 1e-12


def test_recovery_time_bracket_and_infeasible():
    a, lam, d, gam = 0.3, 0.4, 0.05, 0.15
    steps = th.recovery_time_steps(0.1, 0.5, a, lam, d, gam)
    assert th.skill_transient(0.1, steps, a, lam, d, gam) >= 0.5 - 1e-15
    assert th.skill_transient(0.1, steps - 1, a, lam, d, gam) < 0.5
    assert th.recovery_time_cont(0.5, 0.4, a, lam, d, gam) == 0.0
    assert th.recovery_time_cont(0.1, 0.99, a, lam, d, gam) is None
    assert th.recovery_time_cont(0.1, 0.5, 0.7, lam, d, gam) is None


def test_transient_comparative_statics():
    f = lambda x: th.recovery_halflife(x[0], x[1])
    assert [sgn(central_diff(f, [0.3, 0.4], i)) for i in range(2)] == [1, -1]
    g = lambda x: th.recovery_time_cont(x[0], x[1], x[2], x[3], x[4], x[5])
    p = [0.1, 0.5, 0.3, 0.4, 0.05, 0.15]
    assert [sgn(central_diff(g, p, i)) for i in range(6)] == [-1, 1, 1, -1, 1, 1]


def test_ceiling_formula_cap_and_reduces_to_arev():
    q2 = th.q_safe(2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    assert abs(q2 - th.q_max(th.s_req(P.target, P.e, 2, P.v0, P.v1), P.lam, P.d, P.gam)) < 1e-14
    amax = th.reliance_ceiling(0.2, 2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    assert abs(amax - min(1.0, q2 / 0.8)) < 1e-15
    err = th.team_error(amax * 0.8, P.e, P.v0, P.v1, P.lam, P.d, P.gam, 2)
    assert abs(err - P.target) < 1e-12
    cap = th.reliance_ceiling(0.6, 2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    assert cap == 1.0
    assert th.team_error(1.0 * 0.4, P.e, P.v0, P.v1, P.lam, P.d, P.gam, 2) < P.target
    arev = th.reversal_threshold(P.e, P.q0, P.v0, P.v1, P.lam, P.d, P.gam)
    for r in (0.0, 0.2, 0.5):
        am = th.reliance_ceiling(r, 1, P.q0, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
        assert abs(am - min(1.0, arev / (1 - r))) < 1e-12
    assert th.q_safe(1, 0.03, 0.03, P.v0, P.v1, P.lam, P.d, P.gam) == 1.0
    assert th.reliance_ceiling(0.2, 1, 0.03, 0.03, P.v0, P.v1, P.lam, P.d, P.gam) == 1.0


def test_ceiling_infeasibility_and_cap_boundary_both_sides():
    v_s0 = th.catch_prob(th.s_unassisted(P.lam, P.d), P.v0, P.v1)
    tb = P.e * (1 - v_s0)
    assert th.q_safe(1, tb - 1e-6, P.e, P.v0, P.v1, P.lam, P.d, P.gam) is None
    assert th.q_safe(1, tb + 1e-6, P.e, P.v0, P.v1, P.lam, P.d, P.gam) is not None
    q2 = th.q_safe(2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    rcap = 1.0 - q2
    assert th.reliance_ceiling(rcap - 1e-4, 2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam) < 1.0
    assert th.reliance_ceiling(rcap + 1e-4, 2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam) == 1.0


def test_ceiling_comparative_statics_all_nine():
    f = lambda x: th.reliance_ceiling(x[0], x[1], x[2], x[3], x[4], x[5], x[6], x[7], x[8])
    p = [0.2, 2.0, 0.01, 0.03, 0.1, 0.8, 0.4, 0.05, 0.15]
    assert [sgn(central_diff(f, p, i)) for i in range(9)] == [1, 1, 1, -1, 1, 1, 1, -1, -1]


# ------------------------------------------------------- results / provenance
def _load_results():
    return json.loads(open(ex.RESULTS, encoding="utf-8").read())


def test_results_schema_and_seed_counts():
    res = _load_results()
    conds = ex.build_conditions()
    assert len(res["conditions"]) == len(conds) == res["meta"]["n_conditions"]
    assert res["meta"]["n_seeds"] == ex.N_SEEDS
    for c in res["conditions"].values():
        for field in c["meas"].values():
            assert len(field["seed"]) == ex.N_SEEDS
            assert field["lo"] <= field["mean"] + 1e-15 and field["mean"] <= field["hi"] + 1e-15
    assert res["meta"]["code_sha256"] == ex.code_sha256()


def test_part_provenance_all_conditions_and_tamper_detected():
    probs = ex.provenance_problems()
    assert probs == []
    conds = {c["id"]: c for c in ex.build_conditions()}
    cid = "p1_a040"
    part = json.loads(open(os.path.join(ex.PARTS, cid + ".json")).read())
    # an edited measurement must be rejected by the payload hash
    edited = json.loads(json.dumps(part))
    edited["meas"]["s_final"]["mean"] = 0.99
    assert ex.part_problems(edited, conds[cid]) != []
    # a resealed part with edited hyper must be rejected by the condition hash
    edited2 = json.loads(json.dumps(part))
    edited2["hyper"]["a"] = 0.99
    edited2["provenance"]["part_sha256"] = ex.part_content_sha256(edited2)
    assert ex.part_problems(edited2, conds[cid]) != []


def test_simulated_means_match_theory():
    res = _load_results()
    c = res["conditions"]
    dev = {}
    for cid, cc in c.items():
        t, m, g = cc["theory"], cc["meas"], cc["group"]
        if g == "P1":
            dev[cid] = abs(m["s_final"]["mean"] - t["s_star"])
        elif g == "P2":
            dev[cid] = abs(m["team_error"]["mean"] - t["E_T"])
        elif g == "P3a":
            dev[cid] = abs(m["s_final"]["mean"] - t["s_star_eff"])
        elif g == "P3b":
            dev[cid] = abs(m["team_error"]["mean"] - t["error"])
        elif g == "P4":
            dev[cid] = abs(m["harm"]["mean"] - t["residual"]) / t["residual"]
        elif g == "P5a":
            dev[cid] = abs(m["s_final"]["mean"] - t["s_T"])
            assert abs(m["t_half_cross"]["mean"] - t["t_half_ceil"]) <= 1
            assert abs(m["t_floor_cross"]["mean"] - t["t_reach_ceil"]) <= 1
        elif g == "P5b":
            dev[cid] = abs(m["team_error"]["mean"] - t["error"])
    assert max(dev.values()) < 0.01
    # every P3a condition with r > 0 lands on the floor
    for cid, cc in c.items():
        if cc["group"] == "P3a" and cc["theory"]["r_min"] > 0:
            assert abs(cc["theory"]["s_star_eff"] - cc["theory"]["s_floor"]) < 1e-12


def test_deterministic_same_seed_both_environments():
    a = ed.run_skill(0.4, 0.4, 0.05, 0.15, 123, t_steps=20, m_agents=100)
    b = ed.run_skill(0.4, 0.4, 0.05, 0.15, 123, t_steps=20, m_agents=100)
    assert a == b
    t1 = et.run_decisions(0.03, 0.5, 2, 0.02, 77, m=2000)
    t2 = et.run_decisions(0.03, 0.5, 2, 0.02, 77, m=2000)
    assert t1 == t2
    h1 = et.run_harm(P.H4, [1.0, 1.0, 1.0, 0.0], 1.0, 5, m=1000)
    h2 = et.run_harm(P.H4, [1.0, 1.0, 1.0, 0.0], 1.0, 5, m=1000)
    assert h1 == h2


def test_theory_verification_record_passed():
    v = json.loads(open(os.path.join(ROOT, "results", "theory_verification.json")).read())
    assert v["verdict"] == "PASS" and v["n_fail"] == 0
    assert v["n_checks"] > 1000 and len(v["groups"]) >= 10
    # every proposition group and the comparative-statics groups are present
    for g in ("g1_steady_state", "g1_collapse_boundary", "g1_comparative_statics",
              "g2_reversal_routes", "g2_comparative_statics", "g3_protocol_routes",
              "g3_comparative_statics", "g4_waterfilling", "g4_boundaries_statics",
              "g5_transient", "g5_ceiling", "g_high_precision"):
        assert g in v["groups"] and v["groups"][g]["n_fail"] == 0


def test_macros_are_alpha_and_claims_match():
    text = open(os.path.join(ROOT, "paper", "macros.tex"), encoding="utf-8").read()
    names = re.findall(r"\\newcommand\{\\([A-Za-z0-9]+)\}", text)
    assert len(names) == len(set(names)) and all(n.isalpha() for n in names)
    claims = json.loads(open(os.path.join(ROOT, "results", "macro_claims.json")).read())
    assert sorted(c[0] for c in claims) == sorted(names)


def test_bib_record_is_current_and_passed():
    import verify_bib as vb
    rec = json.loads(open(os.path.join(ROOT, "results", "bib_verification.json")).read())
    assert rec["verdict"] == "PASS" and rec["n_matched"] == rec["n_entries"]
    assert rec["inputs"]["refs_bib_sha256"] == hashlib.sha256(open(vb.BIB, "rb").read()).hexdigest()
    assert rec["inputs"]["main_tex_sha256"] == hashlib.sha256(open(vb.MAINTEX, "rb").read()).hexdigest()


def test_derived_narrative_numbers_are_consistent():
    import build_tables as bt
    res = json.loads(open(bt.RESULTS, encoding="utf-8").read())
    verif = json.loads(open(bt.VERIF, encoding="utf-8").read())
    bib = json.loads(open(bt.BIBV, encoding="utf-8").read())
    dd = bt.derived(res, verif, bib)
    # E_T at a=0.40 for e=0.04 and e=0.025, from the definition (a stale positional call
    # used to shift q0 into v0 here; L-136)
    assert abs(dd["ETe040"] - 0.04 * (1.0 - 0.4791666666666667)) < 1e-12
    assert abs(dd["ETe025"] - 0.025 * (1.0 - 0.4791666666666667)) < 1e-12
    assert abs(dd["ETBase"] - th.team_error(P.a, P.e, P.v0, P.v1, P.lam, P.d, P.gam)) < 1e-15
    assert abs(dd["Hcut"] - 14.883264244609652) < 1e-9
    assert abs(dd["Rstar"] - 54.64979273382896) < 1e-9
    assert abs(dd["AmaxRtwentyKtwo"] - 0.5662462828153588) < 1e-9
    assert dd["PthreeADev"] < 1e-3 and dd["PthreeAFloorGap"] < 1e-9


def test_generated_tables_figures_present():
    for name in ("tab_params", "tab_p1_skill", "tab_p2_transfer", "tab_p3_blind",
                 "tab_p3_review", "tab_p4_alloc", "tab_p5_transient", "tab_p5_ceiling",
                 "tab_verify", "tab_sim_summary"):
        assert os.path.isfile(os.path.join(ROOT, "paper", "tables", name + ".tex"))
    for name in ("fig1_skill.png", "fig2_transfer.png", "fig3_protocol.png", "fig4_allocation.png"):
        a = os.path.join(ROOT, "figures", name)
        b = os.path.join(ROOT, "paper", "figures", name)
        assert os.path.isfile(a) and os.path.isfile(b)
        assert open(a, "rb").read() == open(b, "rb").read()
    assert os.path.getsize(os.path.join(ROOT, "paper", "main.pdf")) > 50000

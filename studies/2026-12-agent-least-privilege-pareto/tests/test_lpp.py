"""Unit tests for Study 19 — least-privilege delegation closed forms and results."""

from __future__ import annotations

import itertools
import json
import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(ROOT, "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)

import experiments as ex            # noqa: E402
import theory as th                 # noqa: E402

P = th.P


# --------------------------------------------------------------------------- Part 1
def test_frontier_vertices_attained():
    for h, u in th.frontier_vertices(P):
        assert abs(th.frontier_utility(h, P) - u) < 1e-12
    assert th.frontier_utility(0.0, P) == 0.0
    assert abs(th.frontier_utility(th.harm_tot(P), P) - th.util_tot(P)) < 1e-12


def test_frontier_slope_is_inverse_kappa():
    rows = sorted(zip(P.kappa, th.tier_harm(P.U, P.kappa)))
    h = 0.0
    for k, ht in rows[:-1]:
        mid = h + ht / 2
        eps = ht * 1e-5
        fd = (th.frontier_utility(mid + eps, P) - th.frontier_utility(mid - eps, P)) / (2 * eps)
        assert abs(fd - 1.0 / k) < 1e-5
        h += ht


def test_frontier_allocation_is_feasible_and_optimal():
    x = th.frontier_allocation(P.B_base, P)
    used = sum(P.U[i] * x[i] for i in range(3))
    harm = sum(th.tier_harm(P.U, P.kappa)[i] * x[i] for i in range(3))
    assert abs(used - th.frontier_utility(P.B_base, P)) < 1e-12
    assert harm <= P.B_base + 1e-12
    assert all(0.0 <= v <= 1.0 for v in x.values())


def test_dual_rule_maximises_lagrangian():
    corners = list(itertools.product((0.0, 1.0), repeat=3))
    H = th.tier_harm(P.U, P.kappa)
    for lam in (0.0, 0.1, 0.5, 1.0, 1.9, 2.1, 5.0):
        x = th.dual_grant(lam, P)
        val = sum(P.U[i] * x[i] - lam * H[i] * x[i] for i in range(3))
        best = max(sum(P.U[i] * c[i] - lam * H[i] * c[i] for i in range(3)) for c in corners)
        assert abs(val - best) < 1e-12
        assert abs(th.support(lam, P) - best) < 1e-12


def test_blanket_is_dominated_strictly_in_interior():
    Htot = th.harm_tot(P)
    for k in range(1, 40):
        B = Htot * k / 40.0
        assert th.frontier_utility(B, P) >= th.blanket_utility(B, P) - 1e-12
        assert th.frontier_utility(B, P) > th.blanket_utility(B, P) + 1e-9
    assert abs(th.frontier_utility(Htot, P) - th.blanket_utility(Htot, P)) < 1e-12


def test_equal_kappa_collapses_frontier_to_blanket():
    Q = th.Params(U=(10.0, 30.0, 60.0), kappa=(0.5, 0.5, 0.5))
    for B in (2.0, 11.0, 33.0):
        assert abs(th.frontier_utility(B, Q) - th.blanket_utility(B, Q)) < 1e-12


def test_max_vertex_ratio_is_at_a_vertex():
    ratio, h, u = th.max_vertex_ratio(P)
    assert abs(ratio - u / (h / th.kappa_bar(P))) < 1e-12
    for hh, uu in th.frontier_vertices(P)[1:]:
        assert uu / (hh / th.kappa_bar(P)) <= ratio + 1e-12


# --------------------------------------------------------------------------- Part 2
def test_jit_x_and_r_enumeration():
    for p in (0.1, 0.2, 0.5):
        q = 1 - p
        for L in (1, 2, 5, 12):
            assert abs(th.jit_x(L, p) - sum(p * q ** (k - 1) for k in range(1, L + 1))) < 1e-12
            assert abs(th.jit_r(L, p) - p * q ** (L - 1)) < 1e-12


def test_jit_limits():
    assert abs(th.jit_x(1, P.p_use) - P.p_use) < 1e-12
    assert abs(th.jit_r(1, P.p_use) - P.p_use) < 1e-12
    assert th.jit_x(500, P.p_use) > 1 - 1e-12
    assert th.jit_r(500, P.p_use) < 1e-12


def test_jit_cost_reduces_to_static_and_components():
    L = 3
    q = 1 - P.p_use
    harm = P.lam_a * P.h * (1 - (1 - P.alpha) * q ** L)
    r = P.p_use * q ** (L - 1)
    assert abs(th.jit_cost_L(L, P) - (harm + P.c_a * r + P.c_f * r * r)) < 1e-12
    assert th.jit_cost_L(0, P) == P.lam_a * P.h
    assert abs(th.jit_cost_L(L, P) - th.jit_cost_y(q ** (L - 1), P)) < 1e-12


def test_jit_quadratic_foc_and_boundaries():
    # baseline is interior: derivative of C(y) vanishes at y*
    y = th.jit_y_star(P)
    assert 0 < y < 1
    d1 = (th.jit_cost_y(y + 1e-7, P) - th.jit_cost_y(y - 1e-7, P)) / 2e-7
    assert abs(d1) < 1e-5
    # tiny attack rate: y* clips to 0 (static)
    Q0 = th.Params(lam_a=1e-5)
    assert th.jit_y_star(Q0) == 0.0 and th.jit_L_cont(Q0) is None
    # huge attack rate: y* clips to 1 (per-use approval)
    Q1 = th.Params(lam_a=5.0)
    assert th.jit_y_star(Q1) == 1.0 and th.jit_L_cont(Q1) is None
    assert th.jit_cost_L(1, Q1) < th.jit_cost_L(0, Q1)


def test_jit_integer_optimum_matches_scan():
    Lopt, Copt = th.jit_int_optimum(P)
    scan = min([th.jit_cost_L(0, P)] + [th.jit_cost_L(L, P) for L in range(1, 60)])
    assert abs(Copt - scan) < 1e-12
    assert abs(th.jit_cost_L(Lopt, P) - Copt) < 1e-12
    assert Lopt == 3


def test_jit_thresholds_match_cost_comparisons():
    thr_any = th.jit_threshold_lam_a_any(P)
    thr_one = th.jit_threshold_lam_a_peruse(P)
    assert thr_any < thr_one
    for lam_a, expect1, expect_any in ((0.001, False, False), (0.004, False, True),
                                       (0.02, True, True)):
        Q = th.Params(lam_a=lam_a)
        assert (th.jit_cost_L(1, Q) < Q.lam_a * Q.h) == expect1
        best = min([th.jit_cost_L(0, Q)] + [th.jit_cost_L(L, Q) for L in range(1, 400)])
        assert (best < Q.lam_a * Q.h - 1e-15) == expect_any
    # interior condition equivalence
    assert th.jit_interior(P)
    assert not th.jit_interior(th.Params(lam_a=1e-5))


# --------------------------------------------------------------------------- Part 3
def test_repro_number_is_monotone_and_equals_product():
    assert abs(th.R0(P) - P.tau * P.b * (1 - P.s_base) * (1 - P.g_base * P.d_gate)) < 1e-15
    assert th.repro(4, 0.5, 0.3, 0.2, 0.7) < th.repro(4, 0.5, 0.1, 0.2, 0.7)
    assert th.repro(4, 0.5, 0.1, 0.4, 0.7) < th.repro(4, 0.5, 0.1, 0.2, 0.7)


def test_critical_gate_and_scope_values():
    gc = th.g_crit(P.b, P.tau, P.s_base, P.d_gate)
    assert abs(th.repro(P.b, P.tau, P.s_base, gc, P.d_gate) - 1.0) < 1e-12
    sc = th.s_crit(P.b, P.tau, P.g_base, P.d_gate)
    assert abs(th.repro(P.b, P.tau, sc, P.g_base, P.d_gate) - 1.0) < 1e-12
    # clamps when scope (or gates) alone suffices
    assert th.g_crit(2.0, 0.4, 0.3, 0.7) == 0.0
    assert th.s_crit(2.0, 0.4, 0.5, 0.7) == 0.0


def test_extinction_root_and_subcritical_limit():
    for R in (0.3, 1.0, 1.2, 1.548, 2.0):
        q = th.extinction(R)
        if R <= 1.0:
            assert q == 1.0 and th.outbreak_prob(R) == 0.0
        else:
            assert 0.0 < q < 1.0
            assert abs(q - math.exp(-R * (1 - q))) < 1e-12
            assert R * q < 1.0
    assert th.expected_total(0.5) == 2.0
    assert math.isinf(th.expected_total(1.0))
    assert th.expected_total(0.918) == pytest.approx(1 / 0.082)


def test_outbreak_probability_monotone():
    vals = [th.outbreak_prob(R) for R in (1.05, 1.2, 1.5, 2.0, 3.0)]
    assert all(b >= a for a, b in zip(vals, vals[1:]))
    assert all(v > 0 for v in vals)


def test_gate_placement_rearrangement():
    d = [0.3, 0.9, 0.5, 0.7, 0.2]
    best = th.best_gate_subset(d, 2)
    assert best == (1, 3)
    brute = min(th.chain_reach(d, s) for s in itertools.combinations(range(5), 2))
    assert abs(th.chain_reach(d, best) - brute) < 1e-15


# --------------------------------------------------------------------------- Part 4
def test_residual_harm_matches_definition():
    lam = [5.0, 2.0, 1.0]
    manual = 0.0
    for H, f, l in zip(P.H4, P.f4, lam):
        g = min(1.0, l / f)
        d = P.d0 / (1.0 + l / P.lam0)
        manual += H * (1 - g * d)
    assert abs(th.residual_harm(lam, P) - manual) < 1e-12
    assert th.residual_harm([0.0, 0.0, 0.0], P) == sum(P.H4)


def test_kkt_baseline_budget_and_states():
    sol = th.kkt_solve(P.A_base, P)
    assert sol["state"] == ["interior", "interior", "interior"]
    assert abs(sum(sol["lam"]) - P.A_base) < 1e-9
    assert all(0 < v < f for v, f in zip(sol["lam"], P.f4))
    # stationarity: marginal equalised
    for t in range(3):
        a = P.H4[t] * P.d0 / P.f4[t]
        marg = a / (1 + sol["lam"][t] / P.lam0) ** 2
        assert abs(marg - sol["mu"]) < 1e-9
    # closed residual agrees
    I = [0, 1, 2]
    assert abs(th.kkt_closed_residual(P.A_base, sol["mu"], I, [], P) - sol["residual"]) < 1e-9


def test_kkt_zero_tier_and_activation_threshold():
    sol5 = th.kkt_solve(5.0, P)
    assert sol5["state"][2] == "zero"
    assert sol5["lam"][2] == 0.0
    assert abs(sum(sol5["lam"]) - 5.0) < 1e-9
    # at the activation capacity tier 3 enters with zero load
    a = [h * P.d0 / f for h, f in zip(P.H4, P.f4)]
    A_act = sum(P.lam0 * (math.sqrt(a[t] / a[2]) - 1.0) for t in (0, 1))
    sol = th.kkt_solve(A_act, P)
    assert sol["lam"][2] == pytest.approx(0.0, abs=1e-6)
    sol_above = th.kkt_solve(A_act + 1.0, P)
    assert sol_above["lam"][2] > 0.0


def test_kkt_all_capped_when_budget_slack():
    sol = th.kkt_solve(500.0, P)
    assert sol["state"] == ["capped", "capped", "capped"]
    assert sol["lam"] == [float(f) for f in P.f4]
    assert abs(sum(sol["lam"]) - sum(P.f4)) < 1e-12


def test_kkt_optimum_beats_uniform_and_random_points():
    rng = np.random.default_rng(3)
    for A in (2.0, 5.0, 10.0, 20.0, 40.0):
        sol = th.kkt_solve(A, P)
        uni = th.residual_harm(th.uniform_allocation(A, 3), P)
        assert sol["residual"] <= uni + 1e-10
        pts = rng.uniform(0, 1, size=(3000, 3)) * np.asarray(P.f4)
        pts = pts[pts.sum(axis=1) <= A + 1e-12]
        if len(pts):
            best = min(th.residual_harm(p, P) for p in pts)
            assert sol["residual"] <= best + 1e-9


def test_kkt_symmetric_instance_gives_uniform():
    Q = th.Params(H4=(10.0, 10.0, 10.0), f4=(30.0, 30.0, 30.0), d0=0.8, lam0=5.0)
    sol = th.kkt_solve(9.0, Q)
    assert max(sol["lam"]) - min(sol["lam"]) < 1e-9
    assert abs(sol["residual"] - th.residual_harm(th.uniform_allocation(9.0, 3), Q)) < 1e-10


def test_kkt_random_instances_match_stationarity():
    rng = np.random.default_rng(11)
    for _ in range(15):
        Q = th.Params(H4=tuple(rng.uniform(0.5, 40, 3)), f4=tuple(rng.uniform(2, 60, 3)),
                      d0=float(rng.uniform(0.4, 1.0)), lam0=float(rng.uniform(2, 15)))
        A = float(rng.uniform(1.0, 60.0))
        sol = th.kkt_solve(A, Q)
        if abs(sum(sol["lam"]) - A) > 1e-8:
            # slack budget: all tiers capped and sum f <= A
            assert all(s == "capped" for s in sol["state"]) and sum(Q.f4) <= A + 1e-9
            continue
        for t, st in enumerate(sol["state"]):
            if st == "interior":
                a = Q.H4[t] * Q.d0 / Q.f4[t]
                assert abs(a / (1 + sol["lam"][t] / Q.lam0) ** 2 - sol["mu"]) < 1e-8
            if st == "zero":
                assert Q.H4[t] * Q.d0 / Q.f4[t] <= sol["mu"] + 1e-9
        # a small feasible perturbation never improves
        for t1, t2 in itertools.permutations(range(3), 2):
            step = min(0.02, sol["lam"][t2], Q.f4[t1] - sol["lam"][t1])
            if step > 1e-12:
                trial = list(sol["lam"])
                trial[t1] += step
                trial[t2] -= step
                assert th.residual_harm(trial, Q) >= sol["residual"] - 1e-9


# --------------------------------------------------------------------------- determinism / results
def test_stream_determinism_same_seed():
    a = ex.es.run_part2(3, P, 123)
    b = ex.es.run_part2(3, P, 123)
    assert a == b
    c = ex.es.run_part1([1.0, 0.5, 0.0], P, 124)
    d = ex.es.run_part1([1.0, 0.5, 0.0], P, 124)
    assert c == d


def test_branch_determinism_same_seed():
    a = ex.eb.run_part3(P.b, P.tau, P.s_base, P.g_base, P.d_gate, 5)
    b = ex.eb.run_part3(P.b, P.tau, P.s_base, P.g_base, P.d_gate, 5)
    assert a == b
    e = ex.eb.run_part4([1.0, 1.0, 1.0], P.H4, P.f4, P.d0, P.lam0, 6)
    f = ex.eb.run_part4([1.0, 1.0, 1.0], P.H4, P.f4, P.d0, P.lam0, 6)
    assert e == f


def test_results_structure_and_seed_counts():
    res = json.loads(open(ex.RESULTS, encoding="utf-8").read())
    conds = ex.build_conditions()
    assert len(res["conditions"]) == len(conds) == 49
    assert res["meta"]["n_seeds"] == 30
    for cid, c in res["conditions"].items():
        for field, block in c["meas"].items():
            assert len(block["seed"]) == 30, (cid, field)
            assert block["lo"] <= block["mean"] <= block["hi"], (cid, field)
            assert math.isfinite(block["mean"]), (cid, field)


def test_part_provenance_current_and_complete():
    assert ex.provenance_problems() == []
    res = json.loads(open(ex.RESULTS, encoding="utf-8").read())
    assert res["meta"]["code_sha256"] == ex.code_sha256()


def test_part_provenance_detects_tampering():
    """The provenance gate must fail on an edited part or a part from another condition."""
    conds = {c["id"]: c for c in ex.build_conditions()}
    cid = "p2_L3"
    part = json.loads(open(os.path.join(ex.PARTS, cid + ".json"), encoding="utf-8").read())
    assert ex.part_problems(part, conds[cid]) == []
    tampered = json.loads(json.dumps(part))
    tampered["meas"]["cost"]["mean"] = 9.99
    probs = ex.part_problems(tampered, conds[cid])
    assert any("content hash mismatch" in p for p in probs), probs
    swapped = json.loads(json.dumps(part))
    probs = ex.part_problems(swapped, conds["p2_L2"])
    assert any("different condition" in p for p in probs), probs
    wrong_code = json.loads(json.dumps(part))
    wrong_code["provenance"]["code_sha256"] = "0" * 64
    probs = ex.part_problems(wrong_code, conds[cid])
    assert any("different code" in p for p in probs), probs


def test_theory_verification_passes():
    verif = json.loads(open(os.path.join(ROOT, "results", "theory_verification.json")).read())
    assert verif["n_fail"] == 0
    assert verif["n_checks"] > 10000
    assert len(verif["groups"]) == 12


def test_simulation_matches_closed_forms():
    res = json.loads(open(ex.RESULTS, encoding="utf-8").read())
    c = res["conditions"]
    for cid, cc in c.items():
        if cid.startswith("p1_"):
            assert abs(cc["meas"]["utility"]["mean"] - cc["theory"]["utility"]) < 0.2
            assert abs(cc["meas"]["harm"]["mean"] - cc["theory"]["harm"]) < 0.15
        if cid.startswith("p2_"):
            assert abs(cc["meas"]["cost"]["mean"] - cc["theory"]["cost"]) < 0.03
        if cid.startswith("p3_") and cc["theory"]["supercritical"]:
            assert abs(cc["meas"]["outbreak_frac"]["mean"] - cc["theory"]["outbreak_prob"]) < 0.05
        if cid.startswith("p3_") and cc["theory"]["mean_total"] is not None:
            t = cc["theory"]["mean_total"]
            assert abs(cc["meas"]["mean_total"]["mean"] - t) < 0.25 * max(1.0, t)
        if cid.startswith("p4_"):
            assert abs(cc["meas"]["residual"]["mean"] - cc["theory"]["residual"]) < 0.01


def test_macro_file_and_tables_present():
    mac = open(os.path.join(ROOT, "paper", "macros.tex"), encoding="utf-8").read()
    assert mac.count("\\newcommand") >= 100
    tabdir = os.path.join(ROOT, "paper", "tables")
    tabs = [f for f in os.listdir(tabdir) if f.endswith(".tex")]
    assert len(tabs) == 9
    for name in ("fig1_frontier.png", "fig2_jit.png", "fig3_branch.png", "fig4_kkt.png"):
        for d in ("figures", os.path.join("paper", "figures")):
            path = os.path.join(ROOT, d, name)
            assert os.path.isfile(path)
            assert open(path, "rb").read(8) == b"\x89PNG\r\n\x1a\n"

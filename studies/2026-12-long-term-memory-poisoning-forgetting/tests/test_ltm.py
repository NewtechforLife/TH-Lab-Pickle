"""Unit tests for Study 20 — long-term memory closed forms, simulations and provenance."""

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
def test_salience_mean_matches_path_enumeration():
    for p in (0.1, 0.24, 0.5):
        for t in (1, 3, 6):
            total = 0.0
            for k in range(t + 1):
                w = math.comb(t, k) * p ** k * (1 - p) ** (t - k)
                total += w * P.rho ** t * (1 + P.alpha) ** k
            assert abs(total - th.salience_mean(1.0, t, P.rho, P.alpha, p)) < 1e-12


def test_thresholds_zero_out_their_own_growth():
    pc = th.p_crit_mean(P.rho, P.alpha)
    pt = th.p_crit_typ(P.rho, P.alpha)
    assert abs(th.mean_growth(P.rho, P.alpha, pc) - 1.0) < 1e-12
    assert abs(th.log_growth_rate(P.rho, P.alpha, pt)) < 1e-12
    assert pc < P.p_ret < pt


def test_mean_grows_and_typical_decays_in_the_gap():
    assert th.mean_growth(P.rho, P.alpha, P.p_ret) > 1.0
    assert th.log_growth_rate(P.rho, P.alpha, P.p_ret) < 0.0
    assert th.half_life(P.rho, P.alpha, P.p_ret) is None


def test_threshold_infeasibility_equivalence():
    for rho, alpha in ((0.9, 0.5), (0.4, 0.05), (0.95, 0.6), (0.6, 0.2)):
        pc = th.p_crit_mean(rho, alpha)
        pt = th.p_crit_typ(rho, alpha)
        assert (pc <= 1.0) == (pt <= 1.0)
        if pc <= 1.0:
            assert pt >= pc - 1e-12


def test_half_life_definition():
    hl = th.half_life(P.rho, P.alpha, 0.10)
    g = th.mean_growth(P.rho, P.alpha, 0.10)
    assert abs(g ** hl - 0.5) < 1e-12
    assert hl > 0


def test_discounted_exposure_matches_direct_sum():
    T = 30
    g = th.mean_growth(P.rho, P.alpha, P.p_ret)
    direct = sum((P.gamma * g) ** t for t in range(T + 1))
    cf = th.discounted_exposure(1.0, P.rho, P.alpha, P.p_ret, P.gamma, T=T)
    assert abs(direct - cf) < 1e-12
    inf = th.discounted_exposure(1.0, P.rho, P.alpha, P.p_ret, P.gamma, T=None)
    assert abs(inf - 1.0 / (1.0 - P.gamma * g)) < 1e-12
    assert inf > cf


def test_quarantine_thresholds():
    bc = th.beta_crit_mean(P.rho, P.alpha, P.p_ret)
    assert abs(th.mean_growth(P.rho, P.alpha, P.p_ret, bc) - 1.0) < 1e-12
    assert th.mean_growth(P.rho, P.alpha, P.p_ret, bc * 0.9) < 1.0
    assert th.mean_growth(P.rho, P.alpha, P.p_ret, bc * 1.1) > 1.0
    bt = th.beta_crit_typ(P.rho, P.alpha, P.p_ret)
    assert abs(th.log_growth_rate(P.rho, P.alpha, P.p_ret, bt)) < 1e-12


# --------------------------------------------------------------------------- Part 2
def test_separatrix_is_a_fixed_point_and_unstable():
    xs = th.x_separatrix(P.rho, P.alpha, 0.40, P.c_att)
    assert xs is not None and xs > 0
    assert abs(th.att_map(xs, P.rho, P.alpha, 0.40, P.c_att) - xs) < 1e-12
    eps = 1e-7
    deriv = (th.att_map(xs + eps, P.rho, P.alpha, 0.40, P.c_att)
             - th.att_map(xs - eps, P.rho, P.alpha, 0.40, P.c_att)) / (2 * eps)
    assert deriv > 1.0


def test_separatrix_classifies_growth():
    xs = th.x_separatrix(P.rho, P.alpha, 0.40, P.c_att)
    x = xs * 2.0
    for _ in range(200):
        x = th.att_map(x, P.rho, P.alpha, 0.40, P.c_att)
    assert x > 100.0 * xs
    y = xs * 0.5
    for _ in range(200):
        y = th.att_map(y, P.rho, P.alpha, 0.40, P.c_att)
    assert y < 1e-4 * xs


def test_separatrix_boundary_and_homogeneity():
    pc = th.p_crit_mean(P.rho, P.alpha)
    assert th.x_separatrix(P.rho, P.alpha, pc, P.c_att) is None
    assert th.x_separatrix(P.rho, P.alpha, 0.15, P.c_att) is None
    xs1 = th.x_separatrix(P.rho, P.alpha, 0.40, 1.0)
    xs3 = th.x_separatrix(P.rho, P.alpha, 0.40, 3.0)
    assert abs(xs3 - 3.0 * xs1) < 1e-12
    assert th.att_fixates(xs1 * 1.01, P.rho, P.alpha, 0.40, 1.0)
    assert not th.att_fixates(xs1 * 0.99, P.rho, P.alpha, 0.40, 1.0)


def test_separatrix_decreases_in_p():
    a = th.x_separatrix(P.rho, P.alpha, 0.40, 1.0)
    b = th.x_separatrix(P.rho, P.alpha, 0.50, 1.0)
    assert b < a
    assert abs(th.x_separatrix(P.rho, P.alpha, P.p_ret, 1.0) - 12.5) < 1e-10


def test_log_uniform_tail():
    assert th.log_uniform_tail(0.05, 0.1, 10.0) == 1.0
    assert th.log_uniform_tail(20.0, 0.1, 10.0) == 0.0
    assert abs(th.log_uniform_tail(1.0, 0.1, 10.0) - 0.5) < 1e-12
    assert abs(th.log_uniform_tail(1.25, 0.1, 10.0) - 0.451544993495972) < 1e-12


# --------------------------------------------------------------------------- Part 3
def test_cascade_total_direct_sum():
    x = 0.42
    assert abs(th.cascade_total(x, 10) - sum(x ** d for d in range(1, 11))) < 1e-14
    assert th.cascade_total(1.0, 7) == 7.0
    assert th.cascade_total(x, 0) == 0.0


def test_cascade_residual_direct_sum_and_corners():
    x = 0.42
    for c in (0.0, 0.25, 0.5, 1.0):
        for D in (0, 1, 2, 5, 40):
            direct = sum(x ** d * (1.0 if d > D else (1.0 - c ** d))
                         for d in range(1, 41))
            assert abs(direct - th.cascade_residual(x, c, D, 40)) < 1e-12
    total = th.cascade_total(x, 40)
    assert abs(th.cascade_residual(x, 0.5, 0, 40) - total) < 1e-14
    assert abs(th.cascade_residual(x, 1.0, 40, 40)) < 1e-14
    assert th.cascade_residual(x, 0.5, 3, 40) < th.cascade_residual(x, 0.5, 2, 40)
    assert th.cascade_residual(x, 0.75, 2, 40) < th.cascade_residual(x, 0.5, 2, 40)


def test_cascade_residual_infinity_limit():
    x = 0.42
    inf = th.cascade_residual_inf(x, 0.5, 2)
    big = th.cascade_residual(x, 0.5, 2, 400)
    assert abs(inf - big) < 1e-9
    floor = x / (1 - x) - (x * 0.5) / (1 - x * 0.5)
    assert abs(th.cascade_residual_inf(x, 0.5, 10 ** 6) - floor) < 1e-9


def test_completeness_and_depth_inverses():
    x = P.b_br * P.sigma
    eps = P.eps_res
    cmin = th.c_min_for_eps(x, eps)
    assert 0.0 < cmin < 1.0
    assert abs(th.cascade_residual_inf(x, cmin, 10 ** 5) - eps) < 1e-6
    assert th.c_min_for_eps(x, x / (1 - x) * 2.0) == 0.0
    dmin = th.D_min_for_eps(x, eps)
    assert th.cascade_residual(x, 1.0, dmin, 400) <= eps + 1e-12
    assert th.cascade_residual(x, 1.0, dmin - 1, 400) > eps - 1e-12
    assert dmin == 4


# --------------------------------------------------------------------------- Part 4
def test_gate_recall_leak_and_roc():
    for tau in (0.0, 0.5, 1.7):
        u = th.gate_recall(tau, P.lam_ok)
        ell = th.gate_leak(tau, P.lam_bad)
        assert abs(u - math.exp(-P.lam_ok * tau)) < 1e-14
        assert abs(ell - th.leak_from_recall(u, th.roc_kappa(P.lam_ok, P.lam_bad))) < 1e-14
    assert th.gate_recall(0.0, 1.0) == 1.0
    assert th.gate_recall(50.0, 1.0) < 1e-20


def test_gate_optimum_meets_foc_and_beats_endpoints():
    opt = th.gate_opt(P.v_val, P.h_harm, P.lam_ok, P.lam_bad)
    assert opt["interior"]
    tau = opt["tau"]
    lhs = P.v_val * P.lam_ok * math.exp(-P.lam_ok * tau)
    rhs = P.h_harm * P.lam_bad * math.exp(-P.lam_bad * tau)
    assert abs(lhs - rhs) < 1e-10
    assert abs(th.gate_cost(tau, P.v_val, P.h_harm, P.lam_ok, P.lam_bad) - opt["cost"]) < 1e-12
    assert opt["cost"] < P.v_val and opt["cost"] < P.h_harm
    assert abs(opt["u"] - th.gate_recall(tau, P.lam_ok)) < 1e-12
    assert abs(opt["leak"] - th.gate_leak(tau, P.lam_bad)) < 1e-12
    assert abs(opt["tau"] - 1.7005986908310777) < 1e-10


def test_gate_boundary_and_comparative_statics():
    opt = th.gate_opt(1.0, 0.3, 1.0, 3.0)
    assert opt["tau"] == 0.0 and not opt["interior"]
    assert abs(opt["cost"] - 0.3) < 1e-12
    a = th.gate_tau_opt(1.0, 10.0, 1.0, 2.0)
    b = th.gate_tau_opt(1.0, 10.0, 1.0, 3.0)
    c = th.gate_tau_opt(1.0, 10.0, 1.0, 4.0)
    assert a > b > c
    assert th.gate_tau_opt(1.0, 20.0, 1.0, 3.0) > th.gate_tau_opt(1.0, 10.0, 1.0, 3.0)
    assert abs(th.gate_tau_opt(1.0, 10.0, 2.0, 6.0) - 0.5 * th.gate_tau_opt(1.0, 10.0, 1.0, 3.0)) < 1e-12


# --------------------------------------------------------------------------- Part 5
def test_frontier_kkt_at_baseline():
    sol = th.frontier_solve(P.B_leak, P)
    assert abs(sol["leak"] - P.B_leak) < 1e-9
    assert abs(sol["utility"] - 38.70828693386971) < 1e-6
    assert sol["capped"] == [2]
    eta = sol["eta"]
    assert abs(eta - 1.8708286933869707) < 1e-8
    for t in sol["interior"]:
        k = th.kappas_of(P)[t]
        assert abs(P.V5[t] - eta * P.H5[t] * k * sol["u"][t] ** (k - 1)) < 1e-9
    assert sol["u"][2] == 1.0
    assert P.V5[2] / (eta * P.H5[2] * th.kappas_of(P)[2]) >= 1.0 - 1e-12


def test_frontier_dominates_uniform():
    for B in (1.0, 3.0, 5.0, 10.0, 20.0, 50.0):
        sol = th.frontier_solve(B, P)
        uni = th.uniform_solution(B, P)
        assert sol["utility"] > uni["utility"] + 1e-9
    Q = th.Params(V5=(10.0, 10.0, 10.0), H5=(30.0, 30.0, 30.0), kappa5=(2.0, 2.0, 2.0))
    sol = th.frontier_solve(15.0, Q)
    uni = th.uniform_solution(15.0, Q)
    assert abs(sol["utility"] - uni["utility"]) < 1e-9
    assert max(sol["u"]) - min(sol["u"]) < 1e-9


def test_frontier_boundaries_and_heterogeneous_kappa():
    assert th.frontier_solve(0.0, P)["utility"] == 0.0
    sol = th.frontier_solve(125.0, P)
    assert abs(sol["utility"] - 100.0) < 1e-12 and abs(sol["leak"] - 125.0) < 1e-12
    Q = th.Params(V5=(40.0, 30.0, 30.0), H5=(80.0, 15.0, 5.0), kappa5=(2.0, 3.0, 2.5))
    sol = th.frontier_solve(10.0, Q)
    assert abs(sol["leak"] - 10.0) < 1e-6
    assert abs(sol["eta"] - th.frontier_eta_bisect(10.0, Q)) < 1e-6
    for t in sol["interior"]:
        k = th.kappas_of(Q)[t]
        assert abs(Q.V5[t] - sol["eta"] * Q.H5[t] * k * sol["u"][t] ** (k - 1)) < 1e-6


def test_frontier_insensitive_to_solver_start():
    # feasible perturbation cannot improve the closed-form optimum
    sol = th.frontier_solve(P.B_leak, P)
    rng = np.random.default_rng(5)
    for _ in range(200):
        u = np.asarray(sol["u"]) + rng.normal(0.0, 0.02, size=3)
        u = np.clip(u, 0.0, 1.0)
        leak = sum(H * ui ** 2 for H, ui in zip(P.H5, u))
        if leak <= P.B_leak + 1e-12:
            utility = sum(V * ui for V, ui in zip(P.V5, u))
            assert utility <= sol["utility"] + 1e-9


# --------------------------------------------------------------------------- simulations
def test_env_memory_determinism_and_means():
    a = ex.em.run_part1(0.24, P.rho, P.alpha, 1.0, P.gamma, 11, T=20, M=800)
    b = ex.em.run_part1(0.24, P.rho, P.alpha, 1.0, P.gamma, 11, T=20, M=800)
    assert a == b
    assert abs(a["mean_final"] - th.salience_mean(1.0, 20, P.rho, P.alpha, 0.24)) / a["mean_final"] < 0.08
    c = ex.em.run_part2(0.40, P.rho, P.alpha, 1.0, 1.0, 12, T=120, M=500)
    d = ex.em.run_part2(0.40, P.rho, P.alpha, 1.0, 1.0, 12, T=120, M=500)
    assert c == d
    assert abs(c["fix_frac"] - th.log_uniform_tail(1.25, 0.1, 10.0)) < 0.06
    e = ex.em.run_part3(1.2, 0.35, 0.5, 2, 25, 13, n_trees=10)
    f = ex.em.run_part3(1.2, 0.35, 0.5, 2, 25, 13, n_trees=10)
    assert e == f
    assert e["residual"] <= e["total"] + 1e-12
    assert abs(e["residual"] - th.cascade_residual(0.42, 0.5, 2, 25)) < 0.25


def test_env_context_determinism_and_limits():
    a = ex.ec.run_part4(1.0, 3.0, 0.0, 1.0, 10.0, 21, M=20000)
    b = ex.ec.run_part4(1.0, 3.0, 0.0, 1.0, 10.0, 21, M=20000)
    assert a == b
    assert a["recall"] == 1.0 and a["leak"] == 1.0
    c = ex.ec.run_part4(1.0, 3.0, 1.7, 1.0, 10.0, 22, M=40000)
    assert abs(c["recall"] - th.gate_recall(1.7, 1.0)) < 0.01
    assert abs(c["leak"] - th.gate_leak(1.7, 3.0)) < 0.004
    d = ex.ec.run_part5([50.0, 30.0, 20.0], [100.0, 20.0, 5.0], [1.0] * 3, [2.0] * 3,
                        [2.0, 0.9, 0.0], 23, M=15000)
    e = ex.ec.run_part5([50.0, 30.0, 20.0], [100.0, 20.0, 5.0], [1.0] * 3, [2.0] * 3,
                        [2.0, 0.9, 0.0], 23, M=15000)
    assert d == e
    u = [math.exp(-2.0), math.exp(-0.9), 1.0]
    assert abs(d["utility"] - (50 * u[0] + 30 * u[1] + 20 * u[2])) < 1.5


# --------------------------------------------------------------------------- results
def test_results_structure_and_seed_counts():
    res = json.loads(open(ex.RESULTS, encoding="utf-8").read())
    conds = ex.build_conditions()
    assert len(res["conditions"]) == len(conds) == 67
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
    conds = {c["id"]: c for c in ex.build_conditions()}
    cid = "p4_base"
    part = json.loads(open(os.path.join(ex.PARTS, cid + ".json"), encoding="utf-8").read())
    assert ex.part_problems(part, conds[cid]) == []
    tampered = json.loads(json.dumps(part))
    tampered["meas"]["cost"]["mean"] = 9.99
    assert any("content hash mismatch" in p for p in ex.part_problems(tampered, conds[cid]))
    swapped = json.loads(json.dumps(part))
    assert any("different condition" in p for p in ex.part_problems(swapped, conds["p4_tau00"]))
    wrong_code = json.loads(json.dumps(part))
    wrong_code["provenance"]["code_sha256"] = "0" * 64
    assert any("different code" in p for p in ex.part_problems(wrong_code, conds[cid]))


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
            assert abs(cc["meas"]["mean_final"]["mean"] - cc["theory"]["mean_final"]) / cc["theory"]["mean_final"] < 0.03
            assert abs(cc["meas"]["mean_lograte"]["mean"] - cc["theory"]["lograte"]) < 5e-4
        if cid.startswith("p2_"):
            assert abs(cc["meas"]["fix_frac"]["mean"] - cc["theory"]["p_fix"]) < 0.008
        if cid.startswith("p3_"):
            assert abs(cc["meas"]["residual"]["mean"] - cc["theory"]["residual"]) < 0.05
            assert abs(cc["meas"]["total"]["mean"] - cc["theory"]["total"]) < 0.05
        if cid.startswith("p4_"):
            assert abs(cc["meas"]["cost"]["mean"] - cc["theory"]["cost"]) < 0.005
            assert abs(cc["meas"]["tau_emp"]["mean"] - cc["theory"]["tau_opt"]) < 0.06
        if cid.startswith("p5_"):
            assert abs(cc["meas"]["utility"]["mean"] - cc["theory"]["utility"]) < 0.05
            assert abs(cc["meas"]["leak"]["mean"] - cc["theory"]["leak"]) < 0.06


def test_macro_file_tables_and_figures():
    mac = open(os.path.join(ROOT, "paper", "macros.tex"), encoding="utf-8").read()
    assert mac.count("\\newcommand") == 95
    tabdir = os.path.join(ROOT, "paper", "tables")
    tabs = [f for f in os.listdir(tabdir) if f.endswith(".tex")]
    assert len(tabs) == 9
    for name in ("fig1_salience.png", "fig2_erasure.png", "fig3_gate.png", "fig4_frontier.png"):
        paths = [os.path.join(ROOT, d, name) for d in ("figures", os.path.join("paper", "figures"))]
        for path in paths:
            assert os.path.isfile(path)
            assert open(path, "rb").read(8) == b"\x89PNG\r\n\x1a\n"
        assert open(paths[0], "rb").read() == open(paths[1], "rb").read()


def test_manuscript_and_readme_sections():
    en = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    ko = open(os.path.join(ROOT, "README.ko.md"), encoding="utf-8").read()
    tex = open(os.path.join(ROOT, "paper", "main.tex"), encoding="utf-8").read()
    assert "Validation status" in en and "Known limitations" in en
    assert "검증 상태" in ko and "알려진 한계" in ko
    assert "AI use disclosure" in tex and "\\bibliography{refs}" in tex
    assert tex.count("\\begin{proposition}") == 5

"""Unit tests for Study 22 — closed forms, boundaries, determinism, provenance."""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import sys
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
sys.path.insert(0, str(SRC))

import theory as th          # noqa: E402
import experiments as ex     # noqa: E402
import env_markov as em      # noqa: E402
import env_market as ek      # noqa: E402
import formula_claims as fc  # noqa: E402

P = th.P


# ---------------------------------------------------------------------------
# P1 — attacker entry
# ---------------------------------------------------------------------------
def test_p1_zstar_interior_and_cap():
    assert abs(th.attack_intensity(60.0, 0.08, 500.0) - 40.0 / 60.0) < 1e-15
    assert th.attack_intensity(20.0, 0.08, 500.0) == 1.0
    assert th.attack_intensity(40.0, 0.08, 500.0) == 1.0


def test_p1_profit_and_foc():
    ca, L, p0, eta, cf = 60.0, 500.0, 0.02, 0.08, 18.0
    z = th.attack_intensity(ca, eta, L)
    assert abs(L * eta - ca * z) < 1e-12
    assert abs(th.attack_profit(ca, L, p0, eta, cf) -
               (L * p0 - cf + (eta * L) ** 2 / (2 * ca))) < 1e-12
    assert abs(th.attack_profit(ca, L, p0, eta, cf) - 16.0 / 3.0) < 1e-12


def test_p1_entry_threshold_three_regimes():
    assert abs(th.entry_threshold(500.0, 0.02, 0.08, 18.0) - 100.0) < 1e-12
    assert abs(th.entry_threshold(500.0, 0.02, 0.08, 40.0) - 20.0) < 1e-12
    assert th.entry_threshold(500.0, 0.02, 0.08, 50.0) is None
    assert th.entry_threshold(500.0, 0.02, 0.08, 55.0) is None
    assert th.entry_threshold(500.0, 0.02, 0.08, 10.0) == 0.0


def test_p1_entry_switch_both_sides():
    assert not th.attack_enters(100.01, 500.0, 0.02, 0.08, 18.0)
    assert th.attack_enters(99.99, 500.0, 0.02, 0.08, 18.0)


def test_p1_cap_boundary_hand_computed():
    cfc = 500.0 * 0.02 + 0.5 * 0.08 * 500.0  # 30
    assert abs(th.entry_threshold(500.0, 0.02, 0.08, cfc - 1e-6) - 40.0) < 1e-3
    assert abs(th.entry_threshold(500.0, 0.02, 0.08, cfc + 1e-6) - 40.0) < 1e-3


def test_p1_never_entry_upper_boundary():
    assert th.attack_enters(1e-6, 500.0, 0.02, 0.08, 49.999)
    assert not th.attack_enters(1e-9, 500.0, 0.02, 0.08, 50.001)


# ---------------------------------------------------------------------------
# P2 — cooling delay
# ---------------------------------------------------------------------------
def test_p2_tau_star_and_cost():
    tau = th.cooling_tau_star(5000.0, 0.02, 1.2, 5.0, 6.0)
    assert abs(tau - math.log(24.0) / 1.2) < 1e-15
    assert abs(th.cooling_cost(tau, 5000.0, 0.02, 1.2, 5.0) - 17.40855762644977) < 1e-10
    assert abs(5000.0 * 0.02 * math.exp(-1.2 * tau) - 5.0 / 1.2) < 1e-10


def test_p2_adoption_amount_boundary():
    a_cool = th.cooling_adoption_amount(0.02, 1.2, 5.0)
    assert abs(a_cool - 5.0 / 0.024) < 1e-12
    assert th.cooling_tau_star(a_cool * 1.0001, 0.02, 1.2, 5.0) > 0.0
    assert th.cooling_tau_star(a_cool * 0.9999, 0.02, 1.2, 5.0) == 0.0


def test_p2_cap_clipping():
    assert th.cooling_cap_binds(5000.0, 0.02, 0.10, 5.0, 6.0)
    assert th.cooling_tau_star(5000.0, 0.02, 0.10, 5.0, 6.0) == 6.0
    assert not th.cooling_cap_binds(5000.0, 0.02, 0.08, 5.0, 6.0)
    assert abs(th.cooling_tau_star(5000.0, 0.02, 0.08, 5.0, 6.0) -
               math.log(8.0 / 5.0) / 0.08) < 1e-12


def test_p2_frontier_identity_and_slope():
    phi = 5.0 * 2.0
    h = th.cooling_frontier_harm(phi, 5000.0, 0.02, 1.2, 5.0)
    assert abs(h - 100.0 * math.exp(-2.4)) < 1e-12
    assert abs(th.cooling_frontier_slope(phi, 5000.0, 0.02, 1.2, 5.0) + (1.2 / 5.0) * h) < 1e-12
    tau = th.cooling_tau_star(5000.0, 0.02, 1.2, 5.0)
    assert abs(th.cooling_frontier_slope(5.0 * tau, 5000.0, 0.02, 1.2, 5.0) + 1.0) < 1e-10


def test_p2_kappa_sign_boundary_hand():
    kb = math.e * 5.0 / 100.0
    assert abs(kb - 0.13591409) < 1e-6
    f = lambda k: th.cooling_tau_star(5000.0, 0.02, k, 5.0, 1e6)
    h = 1e-6 * kb
    assert (f(kb * 0.99 + h) - f(kb * 0.99 - h)) > 0.0
    assert (f(kb * 1.01 + h) - f(kb * 1.01 - h)) < 0.0


def test_p2_cap_and_sign_boundary_exclusive():
    # L-144 regression: a binding cap implies the kappa sign boundary tau=1/kappa_b
    # lies beyond the cap, and if the cap never binds the boundary is reachable.
    A, p0, c = 5000.0, 0.02, 5.0
    kb = math.e * c / (A * p0)
    for tmax in (3.0, 6.0, 12.0):
        binds = any(th.cooling_cap_binds(A, p0, k / 1000.0, c, tmax)
                    for k in range(1, 2500))
        if binds:
            assert 1.0 / kb > tmax - 1e-9
        else:
            assert 1.0 / kb <= tmax + 1e-9


# ---------------------------------------------------------------------------
# P3 — protocol menu
# ---------------------------------------------------------------------------
def test_p3_sigmas_and_thresholds_hand():
    sW = th.sigma_warning(0.35)
    sD = th.sigma_delay(2.0, 0.30, 1.2)
    sP = th.sigma_approval(0.80, 0.90)
    assert abs(sW - 0.65) < 1e-15
    assert abs(sD - 0.7 * math.exp(-2.4)) < 1e-15
    assert abs(sP - 0.02) < 1e-15
    awd = th.threshold_WD(0.05, 1.0, 0.05, sW, sD, 0.2, 0.5, 1.0, 2.0)
    adp = th.threshold_DP(0.05, 1.0, 0.05, sD, sP, 0.5, 1.0, 2.0, 3.0)
    assert abs(awd - 1568.6343) < 1e-3
    assert abs(adp - 4597.4298) < 1e-3
    assert awd < adp
    assert abs(th.threshold_WP(0.05, 1.0, 0.05, sW, sP, 0.2, 3.0) - 1777.7778) < 1e-3


def test_p3_menu_switch_choice():
    sW, sD, sP = 0.65, 0.7 * math.exp(-2.4), 0.02
    fW, fD, fP = 0.2, 2.5, 3.0
    awd = th.threshold_WD(0.05, 1.0, 0.05, sW, sD, fW, 0.5, 1.0, 2.0)
    adp = th.threshold_DP(0.05, 1.0, 0.05, sD, sP, 0.5, 1.0, 2.0, fP)
    ch = lambda a: th.protocol_choice(a, 0.05, 1.0, 0.05, sW, sD, sP, fW, fD, fP)
    assert ch(awd * 0.99) == "W"
    assert ch(awd * 1.01) == "D"
    assert ch(adp * 0.99) == "D"
    assert ch(adp * 1.01) == "P"


def test_p3_risk_vulnerability_scaling():
    sW, sD, sP = 0.65, 0.7 * math.exp(-2.4), 0.02
    a1 = th.threshold_WD(0.05, 1.0, 0.05, sW, sD, 0.2, 0.5, 1.0, 2.0)
    a2 = th.threshold_WD(0.10, 1.0, 0.05, sW, sD, 0.2, 0.5, 1.0, 2.0)
    a3 = th.threshold_WD(0.05, 2.0, 0.05, sW, sD, 0.2, 0.5, 1.0, 2.0)
    assert abs(a2 * 2.0 - a1) < 1e-9
    assert abs(a3 * 2.0 - a1) < 1e-9


def test_p3_consistency_boundary_hand():
    sW, sD, sP = 0.65, 0.7 * math.exp(-2.4), 0.02
    fD = 2.5
    fp_crit = fD + (fD - 0.2) * (sD - sP) / (sW - sD)
    assert abs(fp_crit - 2.67065) < 1e-4
    assert th.menu_consistent(sW, sD, sP, 0.2, 0.5, 1.0, 2.0, fp_crit + 1e-4)
    assert not th.menu_consistent(sW, sD, sP, 0.2, 0.5, 1.0, 2.0, fp_crit - 1e-4)


def test_p3_sigma_order_boundary():
    sW = 0.65
    tau_w = -math.log(sW / 0.7) / 1.2
    assert abs(th.sigma_delay(tau_w, 0.30, 1.2) - sW) < 1e-12
    assert th.sigma_delay(tau_w * 1.01, 0.30, 1.2) < sW
    assert th.sigma_delay(tau_w * 0.99, 0.30, 1.2) > sW


# ---------------------------------------------------------------------------
# P4 — water-filling
# ---------------------------------------------------------------------------
def test_p4_waterfilling_hand():
    sol = th.tiered_allocate(4.0, (120.0, 70.0, 35.0, 12.0), 1.0)
    assert sol["active"] == [0, 1, 2]
    assert abs(sol["h_cut"] - (120 * 70 * 35) ** (1 / 3) * math.exp(-4 / 3)) < 1e-10
    assert abs(sol["residual"] - (3 * sol["h_cut"] + 12.0)) < 1e-10
    assert abs(sum(sol["x"]) - 4.0) < 1e-12
    assert abs(sol["x"][3]) == 0.0
    assert abs(sol["eta"] - sol["h_cut"]) < 1e-12
    uni = th.uniform_allocate(4.0, (120.0, 70.0, 35.0, 12.0), 1.0)
    assert abs(uni["residual"] - 237.0 * math.exp(-1.0)) < 1e-12


def test_p4_kkt_equal_marginals():
    sol = th.tiered_allocate(4.0, (120.0, 70.0, 35.0, 12.0), 1.0)
    lam = sol["eta"]
    for i in sol["active"]:
        assert abs(120.0 * 0 + [120.0, 70.0, 35.0, 12.0][i] * math.exp(-sol["x"][i]) - lam) < 1e-10
    assert 12.0 <= lam + 1e-12


def test_p4_activation_budgets_hand():
    act = th.activation_budgets((120.0, 70.0, 35.0, 12.0), 1.0)
    assert abs(act[0] - math.log(120.0 / 70.0)) < 1e-12
    assert abs(act[1] - (math.log(120.0 / 35.0) + math.log(70.0 / 35.0))) < 1e-12
    assert abs(act[2] - (math.log(120.0 / 12.0) + math.log(70.0 / 12.0) + math.log(35.0 / 12.0))) < 1e-12


def test_p4_uniform_equality_iff_equal_harms():
    a = th.tiered_allocate(4.0, (30.0, 30.0, 30.0, 30.0), 1.0)
    b = th.uniform_allocate(4.0, (30.0, 30.0, 30.0, 30.0), 1.0)
    assert abs(a["residual"] - b["residual"]) < 1e-12
    c = th.tiered_allocate(4.0, (120.0, 70.0, 35.0, 12.0), 1.0)
    d = th.uniform_allocate(4.0, (120.0, 70.0, 35.0, 12.0), 1.0)
    assert c["residual"] < d["residual"] - 1e-6


def test_p4_shadow_price_finite_difference():
    eps = 1e-6
    sol = th.tiered_allocate(4.0, (120.0, 70.0, 35.0, 12.0), 1.0)
    num = (th.tiered_allocate(4.0 + eps, (120.0, 70.0, 35.0, 12.0), 1.0)["residual"]
           - th.tiered_allocate(4.0 - eps, (120.0, 70.0, 35.0, 12.0), 1.0)["residual"]) / (2 * eps)
    assert abs(num - (-sol["eta"])) < 1e-6


# ---------------------------------------------------------------------------
# P5 — re-engagement
# ---------------------------------------------------------------------------
def test_p5_hot_probability_and_floor():
    assert th.reengagement_hot(0.0, 0.8, 0.2) == 1.0
    assert abs(th.reengagement_hot(2.772588722239781, 0.8, 0.2) - 0.25) < 1e-12
    assert abs(th.reengagement_floor(0.8, 0.2) - 0.2) < 1e-15
    assert abs(th.reengagement_floor(0.8, 0.0) - 0.0) < 1e-15


def test_p5_tau_and_cost_hand():
    tau = th.reengagement_tau_star(5000.0, 0.02, 0.8, 0.2, 5.0)
    assert abs(tau - math.log(16.0)) < 1e-15
    assert abs(th.reengagement_cost_star(5000.0, 0.02, 0.8, 0.2, 5.0) -
               (20.0 + 5.0 * (1.0 + math.log(16.0)))) < 1e-12
    assert th.reengagement_tau_star(300.0, 0.02, 0.8, 0.2, 5.0) == 0.0


def test_p5_adoption_boundary_independent_of_mu():
    Ac = 5.0 / (0.02 * 0.8)
    for mu in (0.0, 0.2, 2.0):
        assert th.reengagement_tau_star(Ac * 0.999, 0.02, 0.8, mu, 5.0) == 0.0
        assert th.reengagement_tau_star(Ac * 1.001, 0.02, 0.8, mu, 5.0) > 0.0


def test_p5_alpha_sign_boundary_hand():
    ab = 0.27862
    f = lambda a: th.reengagement_tau_star(5000.0, 0.02, a, 0.2, 5.0)
    h = 1e-6 * ab
    assert f(0.25 + h) - f(0.25 - h) > 0.0
    assert f(0.32 + h) - f(0.32 - h) < 0.0


# ---------------------------------------------------------------------------
# simulation environments and determinism
# ---------------------------------------------------------------------------
def test_env_markov_deterministic():
    a = em.run_cooling(1.2, 2.0, 12345)
    b = em.run_cooling(1.2, 2.0, 12345)
    assert a == b
    assert em.run_cooling(1.2, 0.0, 12345)["hot_frac"] == 1.0


def test_env_markov_zero_mu_matches_closed_form_roughly():
    r = em.run_cooling(1.2, 2.0, 777)
    assert abs(r["hot_frac"] - math.exp(-2.4)) < 0.02


def test_env_market_attack_deterministic_and_zero_when_out():
    a = ek.run_attack(500.0, 0.02, 0.08, 0.6667, 18.0, 60.0, True, 99)
    b = ek.run_attack(500.0, 0.02, 0.08, 0.6667, 18.0, 60.0, True, 99)
    assert a == b
    z = ek.run_attack(500.0, 0.02, 0.08, 0.6667, 18.0, 60.0, False, 99)
    assert z["success_rate"] == 0.0 and z["profit"] == 0.0 and z["attack_mass"] == 0.0


def test_env_market_menu_nested_and_roughly_matches():
    sig = [0.65, 0.7 * math.exp(-2.4), 0.02]
    fric = [0.2, 2.5, 3.0]
    r = ek.run_menu(3000.0, 0.05, 1.0, 0.05, sig, fric, "D", 2024)
    assert r["cost_W"] > r["cost_D"]
    assert abs(r["compliance_chosen"] - 0.05 * sig[1]) < 0.005


def test_env_market_harm_roughly_matches():
    sol = th.tiered_allocate(4.0, (120.0, 70.0, 35.0, 12.0), 1.0)
    r = ek.run_harm((120.0, 70.0, 35.0, 12.0), sol["x"], 1.0, 55)
    assert abs(r["harm"] - sol["residual"]) < 0.5


# ---------------------------------------------------------------------------
# registry, provenance, results integrity
# ---------------------------------------------------------------------------
def test_registry_ids_unique_and_seed_base():
    conds = ex.build_conditions()
    ids = [c["id"] for c in conds]
    assert len(ids) == len(set(ids))
    assert len(conds) >= 50
    assert conds[0]["seed"] == ex.SEED_BASE
    groups = {g: sum(1 for c in conds if c["group"] == g) for g in ("P1", "P2", "P3", "P4", "P5")}
    assert groups == {"P1": 18, "P2": 18, "P3": 16, "P4": 13, "P5": 15}


def test_part_tamper_detected():
    c = ex.build_conditions()[0]
    part = ex._run_condition(c)
    assert ex.part_problems(part, c) == []
    tampered = copy.deepcopy(part)
    tampered["meas"]["success_rate"]["mean"] = 0.5
    assert ex.part_problems(tampered, c)


def test_condition_tamper_detected():
    c = ex.build_conditions()[0]
    part = ex._run_condition(c)
    other = copy.deepcopy(c)
    other["hyper"]["ca"] = 999.0
    assert ex.part_problems(part, other)


def test_results_file_integrity():
    res = json.loads((STUDY / "results" / "cooling_results.json").read_text(encoding="utf-8"))
    assert res["meta"]["study"] == "S22"
    assert res["meta"]["n_seeds"] == 30
    assert res["meta"]["n_conditions"] == len(res["conditions"])
    assert res["meta"]["code_sha256"] == ex.code_sha256()
    for cid, c in res["conditions"].items():
        for field, blob in c["meas"].items():
            assert len(blob["seed"]) == 30, (cid, field)


def test_provenance_check_clean():
    assert ex.provenance_problems() == []


def test_verify_theory_result_pass():
    v = json.loads((STUDY / "results" / "theory_verification.json").read_text(encoding="utf-8"))
    assert v["verdict"] == "PASS"
    assert v["n_fail"] == 0
    assert v["n_checks"] > 1000
    assert len(v["groups"]) == 14


def test_bib_verification_pass():
    b = json.loads((STUDY / "results" / "bib_verification.json").read_text(encoding="utf-8"))
    assert b["verdict"] == "PASS"
    assert b["n_matched"] == b["n_entries"]
    assert b["n_entries"] == b["n_cited"]
    assert not b["uncited_entries"]


def test_formula_claims_all_pass():
    tex = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    st = fc.status(tex)
    assert st["n_claims"] == 23
    assert st["n_fail"] == 0, st["fails"]


def test_static_gates_g1_g3_g4_clean():
    import check_numbers as cn
    assert cn.check_vacuous_tests() == []
    assert cn.check_figures() == []
    assert cn.check_privacy() == []


# ---------------------------------------------------------------------------
# round-1 independent verification regressions (2026-12-22: M-1, m-1..m-5)
# ---------------------------------------------------------------------------
def test_m2_tie_at_entry_threshold_stays_out():
    # ca = ca_crit exactly: profit is zero up to floating-point rounding (3.55e-15);
    # Proposition 1 says the attacker enters only for ca < ca_crit.
    assert abs(th.attack_profit(100.0, 500.0, 0.02, 0.08, 18.0)) < th.ENTRY_TOL
    assert not th.attack_enters(100.0, 500.0, 0.02, 0.08, 18.0)
    assert th.attack_enters(99.99, 500.0, 0.02, 0.08, 18.0)
    t = ex._attack_theory(500.0, 0.02, 0.08, 18.0, 100.0)
    assert t["enters"] == 0.0 and t["z_star"] == 0.0 and t["profit"] == 0.0
    assert abs(t["z_cond"] - 0.4) < 1e-12


def test_m2_nonentry_rows_show_zero_intensity():
    for ca in (105.0, 120.0, 160.0, 240.0):
        t = ex._attack_theory(500.0, 0.02, 0.08, 18.0, ca)
        assert t["enters"] == 0.0
        assert t["z_star"] == 0.0
    res = json.loads((STUDY / "results" / "cooling_results.json").read_text(encoding="utf-8"))
    c = res["conditions"]["p1_ca100"]
    assert c["theory"]["enters"] == 0.0 and c["theory"]["z_star"] == 0.0
    assert c["hyper"]["enters"] == 0
    assert c["meas"]["attack_mass"]["mean"] == 0.0
    tab = (STUDY / "paper" / "tables" / "tab_p1_attack.tex").read_text(encoding="utf-8")
    row = [ln for ln in tab.splitlines() if ln.startswith("p1\\_ca100")][0]
    assert "0.0000 & no" in row


def test_m3_theta_domain_declaration_matches_evaluation_points():
    assert P.theta >= 1.0
    assert all(Q.theta >= 1.0 for Q in fc.POINTS)   # evaluation points inside theta > 0
    # theta > 0 is the stated domain; 0 < theta < 1 scales every switch amount by 1/theta
    sW, sD = 0.65, 0.7 * math.exp(-2.4)
    a1 = th.threshold_WD(0.05, 1.0, 0.05, sW, sD, 0.2, 0.5, 1.0, 2.0)
    a06 = th.threshold_WD(0.05, 0.6, 0.05, sW, sD, 0.2, 0.5, 1.0, 2.0)
    assert abs(a06 * 0.6 - a1) < 1e-9


def test_m1_theory_verification_json_has_no_wall_clock_field():
    v = json.loads((STUDY / "results" / "theory_verification.json").read_text(encoding="utf-8"))
    assert "seconds" not in v
    assert all("seconds" not in g for g in v["groups"].values())


def test_m1_relative_reduction_measures_are_distinct():
    sol = th.tiered_allocate(4.0, (120.0, 70.0, 35.0, 12.0), 1.0)
    uni = th.uniform_allocate(4.0, (120.0, 70.0, 35.0, 12.0), 1.0)
    resid_pct = 100.0 * (1.0 - sol["residual"] / uni["residual"])
    ratio_pct = 100.0 * (sol["reduction"] / uni["reduction"] - 1.0)
    assert abs(resid_pct - 25.926) < 0.01
    assert abs(ratio_pct - 15.089) < 0.01
    text = (STUDY / "manuscript_kr.md").read_text(encoding="utf-8")
    assert "25.9" in text and "15.1" in text
    macros = (STUDY / "paper" / "macros.tex").read_text(encoding="utf-8")
    assert "\\newcommand{\\CoolRedResidPct}{25.9}" in macros
    assert "\\newcommand{\\CoolRedRatioPct}{15.1}" in macros


def test_m4_korean_conclusion_carries_the_p2_condition_and_c_definition():
    text = (STUDY / "manuscript_kr.md").read_text(encoding="utf-8")
    assert "0.1359" in text
    assert "단위 시간당 마찰 비용" in text
    assert "기다림의 사회적" not in text
    assert "남는 피해를 약 15%" not in text


def test_m5_profit_high_is_stated_at_ca_120_with_four_decimals():
    macros = (STUDY / "paper" / "macros.tex").read_text(encoding="utf-8")
    assert "\\newcommand{\\CoolZstarHigh}{0.3333}" in macros
    tex = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    assert "at $c_a=120$ (just above $c_a^{\\rm crit}=\\CoolCacrit$)" in tex
    assert "just above $c_a^{\\rm crit}$ profit is" not in tex

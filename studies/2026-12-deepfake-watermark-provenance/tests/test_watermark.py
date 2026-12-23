"""Unit tests for Study 23 — closed forms, boundaries, determinism, provenance."""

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
import env_noise as en         # noqa: E402
import env_market as ek        # noqa: E402
import formula_claims as fc    # noqa: E402

P = th.P


# ---------------------------------------------------------------------------
# P1 — threshold and removal attack
# ---------------------------------------------------------------------------
def test_p1_threshold_hand_computed():
    t = th.p1_threshold(2.0, 0.05, 200.0, 1000.0)
    odds = 0.95 * 200.0 / (0.05 * 1000.0)
    assert abs(t - (1.0 + 0.5 * math.log(odds))) < 1e-14


def test_p1_threshold_foc_and_soc():
    s, pi, CA, CM = 2.0, 0.05, 200.0, 1000.0
    t = th.p1_threshold(s, pi, CA, CM)
    foc = -(1.0 - pi) * CA * th.normal_pdf(t) + pi * CM * th.normal_pdf(t - s)
    assert abs(foc) < 1e-12
    soc = (1.0 - pi) * CA * t * th.normal_pdf(t) + pi * CM * (s - t) * th.normal_pdf(t - s)
    assert soc > 0.0


def test_p1_rates_and_boundary():
    t = th.p1_threshold(2.0, 0.05, 200.0, 1000.0)
    assert abs(th.p1_power(t, 2.0) + th.p1_miss(t, 2.0) - 1.0) < 1e-15
    assert 0.0 < th.p1_fpr(t) < 1.0
    sb = th.p1_signal_boundary(0.05, 200.0, 1000.0)
    assert abs(sb - math.sqrt(2.0 * math.log(3.8))) < 1e-12
    assert abs(th.p1_threshold(sb, 0.05, 200.0, 1000.0) - sb) < 1e-10
    assert th.p1_threshold(2.0, 0.05, 200.0, 1000.0) < 2.0
    assert th.p1_threshold(1.5, 0.05, 200.0, 1000.0) > 1.5


def test_p1_attack_identities():
    t = th.p1_threshold(2.0, 0.05, 200.0, 1000.0)
    xm = th.p1_x_min(2.0, t, 0.5)
    assert abs(th.p1_residual(2.0, 0.5, xm) - t) < 1e-12
    assert abs(th.p1_power(t, th.p1_residual(2.0, 0.5, xm)) - 0.5) < 1e-12
    cc = th.p1_crit_cost(2.0, t, 0.5, 100.0)
    assert abs(cc - 100.0 * 0.5 / math.log(2.0 / t)) < 1e-12
    assert abs(th.p1_attack_profit(2.0, t, 0.5, 100.0, cc)) < 1e-9
    assert th.p1_attacker_enters(2.0, t, 0.5, 100.0, cc * 0.99)
    assert not th.p1_attacker_enters(2.0, t, 0.5, 100.0, cc * 1.01)


def test_p1_vacuous_and_protected():
    t = th.p1_threshold(1.5, 0.05, 200.0, 1000.0)
    assert t > 1.5
    assert th.p1_x_min(1.5, t, 0.5) == 0.0
    assert math.isinf(th.p1_crit_cost(1.5, t, 0.5, 100.0))
    t2 = th.p1_threshold(2.0, 0.05, 200.0, 1000.0)
    xm = th.p1_x_min(2.0, t2, 0.5)
    assert th.p1_protected(2.0, t2, 0.5, xm * 0.99)
    assert not th.p1_protected(2.0, t2, 0.5, xm * 1.01)


def test_p1_chosen_payoff_is_positive_part():
    t = th.p1_threshold(2.0, 0.05, 200.0, 1000.0)
    for c in (1.0, 200.0, 1e6):
        raw = th.p1_attack_profit(2.0, t, 0.5, 100.0, c)
        assert abs(th.p1_attack_chosen(2.0, t, 0.5, 100.0, c) - max(0.0, raw)) < 1e-12


# ---------------------------------------------------------------------------
# P2 — spoofing and posterior collapse
# ---------------------------------------------------------------------------
def test_p2_posterior_and_odds():
    q = th.p2_posterior_wm(0.05, 0.80, 0.01, 0.02)
    f = 0.01 + 0.99 * 0.02
    assert abs(q - 0.04 / (0.04 + 0.95 * f)) < 1e-15
    assert abs(q / (1.0 - q) - (0.05 / 0.95) * (0.80 / f)) < 1e-12


def test_p2_collapse_boundaries():
    d, alpha, sigma = 0.80, 0.01, 0.02
    pic = th.p2_collapse_prior(d, alpha, sigma)
    assert abs(th.p2_posterior_wm(pic, d, alpha, sigma) - 0.5) < 1e-12
    sc = th.p2_spoof_threshold(0.05, d, alpha)
    assert abs(th.p2_posterior_wm(0.05, d, alpha, sc) - 0.5) < 1e-12
    assert th.p2_posterior_wm(pic * 1.001, d, alpha, sigma) > 0.5
    assert th.p2_posterior_wm(pic * 0.999, d, alpha, sigma) < 0.5
    assert th.p2_spoof_threshold(0.05, 0.80, 0.05) < 0.0
    assert th.p2_posterior_wm(0.05, 0.80, 0.05, 0.0) < 0.5


def test_p2_unmarked_and_credential():
    r = th.p2_posterior_unmarked(0.05, 0.80, 0.01, 0.02)
    piu = th.p2_unmarked_prior_bound(0.80, 0.01, 0.02)
    assert abs(th.p2_posterior_unmarked(piu, 0.80, 0.01, 0.02) - 0.5) < 1e-12
    picc = th.p2_cred_prior_bound(0.05, 0.90)
    assert abs(th.p2_posterior_cred(picc, 0.05, 0.90) - 0.5) < 1e-12
    assert abs(picc - 0.9 / 0.95) < 1e-15
    assert 0.0 < r < 1.0 and 0.0 < piu < 1.0


def test_p2_credential_collapse_high_prior():
    q = th.p2_posterior_cred(0.55, 0.90, 0.90)
    assert q > 0.5


# ---------------------------------------------------------------------------
# P3 — embedding strength
# ---------------------------------------------------------------------------
def test_p3_survival_and_cost():
    bm = th.p3_beta_min(1.25, 1.0)
    assert abs(bm - 0.8) < 1e-15
    assert th.p3_survival(bm * 0.999, bm, 1.0) == 0.0
    assert abs(th.p3_survival(1.6, bm, 1.0) - 0.5) < 1e-15
    assert abs(th.p3_cost(0.0, 2000.0, 250.0, 2.0, bm, 1.0) - 2000.0) < 1e-15
    assert th.p3_cost(bm * 0.5, 2000.0, 250.0, 2.0, bm, 1.0) > 2000.0


def test_p3_star_foc_and_identities():
    s0, t, rho, p, c_q, H = 1.25, 1.0, 1.0, 2.0, 250.0, 2000.0
    bm = th.p3_beta_min(s0, t)
    bs = th.p3_beta_star(H, c_q, p, bm, rho)
    assert abs(bs - (H * bm / (2.0 * c_q)) ** (1.0 / 3.0)) < 1e-14
    h = 1e-7
    d1 = (th.p3_cost(bs + h, H, c_q, p, bm, rho) - th.p3_cost(bs - h, H, c_q, p, bm, rho)) / (2 * h)
    assert abs(d1) < 1e-6
    M = th.p3_miss_star(H, c_q, p, bm, rho)
    assert abs(M - (bm / bs) ** rho) < 1e-14
    assert abs(th.p3_cost(bs, H, c_q, p, bm, rho) - H * M * (1.0 + rho / p)) < 1e-8


def test_p3_adoption_boundary_and_quality_ceiling():
    bm = 0.8
    cq_crit = 2000.0 * (1.0 / 3.0) * (2.0 / 3.0) ** 2 / bm ** 2
    assert abs(cq_crit - 463.0) < 0.1
    assert th.p3_worth(2000.0, 250.0, 2.0, 1.0, bm)
    assert not th.p3_worth(2000.0, 500.0, 2.0, 1.0, bm)
    assert th.p3_beta_opt(2000.0, 500.0, 2.0, bm, 1.0, None) == 0.0
    assert abs(th.p3_quality_ceiling(600.0, 250.0, 2.0) - math.sqrt(2.4)) < 1e-14
    assert abs(th.p3_beta_opt(2000.0, 250.0, 2.0, bm, 1.0, 500.0) - math.sqrt(2.0)) < 1e-12
    assert abs(th.p3_beta_opt(2000.0, 250.0, 2.0, bm, 1.0, 800.0)
               - th.p3_beta_star(2000.0, 250.0, 2.0, bm, 1.0)) < 1e-12
    assert th.p3_beta_opt(2000.0, 250.0, 2.0, bm, 1.0, 100.0) == 0.0


def test_p3_robust_min_strength():
    assert abs(th.p3_robust_min_strength(0.8, 0.5, 0.4) - 0.8 * math.exp(0.2)) < 1e-15


# ---------------------------------------------------------------------------
# P4(a) — policy menu
# ---------------------------------------------------------------------------
def test_p4_menu_costs_and_thresholds():
    kw = th.p4_kW(0.05, 0.01, 200.0, 0.5)
    kc = th.p4_kC(0.05, 0.75, 100.0, 2.0)
    assert abs(kw - 2.4) < 1e-12 and abs(kc - 25.75) < 1e-12
    assert abs(th.p4_L_NW(0.05, 0.80, 0.01, 200.0, 0.5) - 60.0) < 1e-12
    lwc = th.p4_L_WC(0.05, 0.80, 0.05, 0.01, 200.0, 0.5, 0.75, 100.0, 2.0)
    assert abs(lwc - 3113.3333333333335) < 1e-6
    lwc_w = th.p4_L_WC(0.05, 0.80, 0.05, 0.01, 200.0, 0.5, 0.75, 100.0, 2.0)
    for L, want in ((30.0, "N"), (300.0, "W"), (1000.0, "W"), (5000.0, "C")):
        assert th.p4_choice(L, 0.05, 0.80, 0.01, 200.0, 0.5, 0.75, 100.0, 2.0, 0.05) == want
    assert th.p4_choice(lwc_w * 1.001, 0.05, 0.80, 0.01, 200.0, 0.5, 0.75, 100.0, 2.0, 0.05) == "C"
    assert th.p4_choice(lwc_w * 0.999, 0.05, 0.80, 0.01, 200.0, 0.5, 0.75, 100.0, 2.0, 0.05) == "W"


def test_p4_menu_consistency_boundary():
    pi, d, alpha, c_W, v, C_E, c_C, phi = 0.05, 0.80, 0.01, 0.5, 0.75, 100.0, 2.0, 0.05
    kc = th.p4_kC(pi, v, C_E, c_C)
    CF_crit = (d * kc / (1.0 - phi) - c_W) / ((1.0 - pi) * alpha)
    assert th.p4_consistent(pi, d, phi, alpha, CF_crit * 0.999, c_W, v, C_E, c_C)
    assert not th.p4_consistent(pi, d, phi, alpha, CF_crit * 1.001, c_W, v, C_E, c_C)
    # inconsistent: W is never chosen and the switch is N -> C at L_NC
    CF = 2500.0
    l_nc = th.p4_L_NC(pi, phi, v, C_E, c_C)
    assert not th.p4_consistent(pi, d, phi, alpha, CF, c_W, v, C_E, c_C)
    for L in (10.0, l_nc * 0.99, l_nc * 1.01, 5000.0):
        ch = th.p4_choice(L, pi, d, alpha, CF, c_W, v, C_E, c_C, phi)
        assert ch == ("N" if L < l_nc else "C")


def test_p4_menu_d_plus_phi_boundary():
    # when d + phi >= 1 the credential cannot beat detection at high harm
    assert th.p4_cost_c(1e7, 0.05, 0.25, 0.75, 100.0, 2.0) > th.p4_cost_w(
        1e7, 0.05, 0.80, 0.01, 200.0, 0.5)
    assert th.p4_cost_c(1e7, 0.05, 0.05, 0.75, 100.0, 2.0) < th.p4_cost_w(
        1e7, 0.05, 0.80, 0.01, 200.0, 0.5)


# ---------------------------------------------------------------------------
# P4(b) — tier thresholds
# ---------------------------------------------------------------------------
def test_p4b_thresholds_and_cap():
    w, pi, H, C_A = P.w, P.pi4, P.H4, P.C_A4
    Z = th.p4b_Z(w, pi, H, C_A)
    S0 = th.p4b_S0(P.s4, P.b, Z)
    assert abs(S0 - 0.11825523326047833) < 1e-12
    assert th.p4b_binds(P.s4, P.b, Z, P.A_cap)
    ts = th.p4b_thresholds(P.s4, P.b, C_A, w, pi, H, P.A_cap)
    t0 = th.p4b_thresholds(P.s4, P.b, C_A, w, pi, H, 10.0)
    assert all(abs(ts[i] - (t0[i] + th.p4b_shift(P.s4, P.b, Z, P.A_cap))) < 1e-12 for i in range(4))
    cl = th.p4b_thresholds_closed(P.s4, P.b, C_A, w, pi, H, P.A_cap)
    assert all(abs(cl[i] - ts[i]) < 1e-12 for i in range(4))
    vol = th.p4b_cap_volume(P.s4, P.b, C_A, w, pi, H, P.A_cap)
    assert abs(vol - P.A_cap) < 1e-12
    assert th.p4b_shift(P.s4, P.b, Z, 0.20) == 0.0


def test_p4b_binding_threshold_independent_of_s_and_CA():
    w, pi, H, C_A = P.w, P.pi4, P.H4, P.C_A4
    ts = th.p4b_thresholds(P.s4, P.b, C_A, w, pi, H, P.A_cap)
    for s2 in (1.9, 2.1):
        assert all(abs(a - b) < 1e-12 for a, b in zip(ts, th.p4b_thresholds(s2, P.b, C_A, w, pi, H, P.A_cap)))
    for CA2 in (140.0, 280.0):
        assert all(abs(a - b) < 1e-12 for a, b in zip(ts, th.p4b_thresholds(P.s4, P.b, CA2, w, pi, H, P.A_cap)))


def test_p4b_top_threshold_ordering_and_statistics():
    w, pi, H, C_A = P.w, P.pi4, P.H4, P.C_A4
    ts = th.p4b_thresholds(P.s4, P.b, C_A, w, pi, H, P.A_cap)
    assert all(0.0 < x < P.s4 for x in ts)
    products = [h * p for h, p in zip(P.H4, P.pi4)]
    assert all((ts[i] < ts[j]) == (products[i] > products[j]) for i in range(4) for j in range(4))


# ---------------------------------------------------------------------------
# P5 — partial adoption
# ---------------------------------------------------------------------------
def test_p5_posteriors_and_thresholds():
    qu = th.p5_q_unsigned(0.5, 0.05, 0.05)
    assert abs(qu - 0.0475 / (0.0475 + 0.475)) < 1e-15
    assert abs(th.p5_q_signed(0.5, 0.05, 0.05) - 0.475 / 0.4775) < 1e-15
    amin = th.p5_a_min(0.5, 0.05, 0.05)
    assert abs(amin - 0.95) < 1e-15
    assert abs(th.p5_q_unsigned(amin, 0.05, 0.05) - 0.5) < 1e-12
    abad = th.p5_a_bad(0.05, 0.05, 0.05)
    assert abs(abad - 0.05) < 1e-15
    assert abs(th.p5_q_signed(abad, 0.05, 0.05) - 0.95) < 1e-12
    asw = th.p5_a_switch(0.05, 0.05, 1000.0, 100.0, 1.0)
    assert abs(asw - 0.5105263157894737) < 1e-12
    assert abs(th.p5_cost_strict(asw, 0.05, 0.05, 1000.0, 100.0, 1.0)
               - th.p5_cost_open(0.05, 1000.0)) < 1e-12


def test_p5_edges_and_clipping():
    assert abs(th.p5_q_unsigned(1.0, 0.05, 0.05) - 1.0) < 1e-15
    assert th.p5_q_signed(0.0, 0.05, 0.05) == 0.0
    assert th.p5_a_min(0.5, 0.90, 0.0) == 0.0
    assert th.p5_cost_strict(0.60, 0.05, 0.05, 1000.0, 100.0, 1.0) < th.p5_cost_open(0.05, 1000.0)
    assert th.p5_cost_strict(0.50, 0.05, 0.05, 1000.0, 100.0, 1.0) > th.p5_cost_open(0.05, 1000.0)


# ---------------------------------------------------------------------------
# environments and determinism
# ---------------------------------------------------------------------------
def test_env_noise_deterministic_and_seed_sensitive():
    a = en.run_detect(2.0, 1.6675, 0.5, 0.36, 12345)
    b = en.run_detect(2.0, 1.6675, 0.5, 0.36, 12345)
    c = en.run_detect(2.0, 1.6675, 0.5, 0.36, 54321)
    assert a == b
    assert a != c
    assert 0.0 <= a["fpr"] <= 1.0 and 0.0 <= a["power"] <= 1.0


def test_env_market_deterministic():
    a = ek.run_menu(1000.0, 0.05, 0.8, 0.01, 200.0, 0.5, 0.75, 100.0, 2.0, 0.05, 777)
    b = ek.run_menu(1000.0, 0.05, 0.8, 0.01, 200.0, 0.5, 0.75, 100.0, 2.0, 0.05, 777)
    assert a == b
    assert abs(a["cost_N"] - 50.0) < 1.0


def test_env_posterior_close_to_theory():
    r = en.run_posterior(0.05, 0.80, 0.01, 0.02, 0.05, 0.90, 2026122301, m=400000)
    assert abs(r["q_wm"] - th.p2_posterior_wm(0.05, 0.80, 0.01, 0.02)) < 0.004
    assert abs(r["r_unm"] - th.p2_posterior_unmarked(0.05, 0.80, 0.01, 0.02)) < 0.004


# ---------------------------------------------------------------------------
# registry, provenance and merged results
# ---------------------------------------------------------------------------
def test_registry_unique_ids_and_seeds():
    conds = ex.build_conditions()
    ids = [c["id"] for c in conds]
    assert len(ids) == len(set(ids))
    assert len(conds) == 108
    assert len({c["seed"] for c in conds}) == len(conds)
    assert all(c["seed"] == ex.SEED_BASE + ex.SEED_STRIDE * i for i, c in enumerate(conds))
    # audit m-8: replicate windows [seed, seed + N_SEEDS - 1] must not overlap
    assert ex.SEED_STRIDE > ex.N_SEEDS
    spans = sorted((c["seed"], c["seed"] + ex.N_SEEDS - 1) for c in conds)
    assert all(spans[i][1] < spans[i + 1][0] for i in range(len(spans) - 1))


def test_part_hash_tamper_detection(tmp_path=None):
    c = ex.build_conditions()[0]
    part = ex._run_condition(c)
    assert ex.part_problems(part, c) == []
    bad = copy.deepcopy(part)
    bad["meas"]["fpr"]["mean"] += 1e-9
    assert any("content hash mismatch" in p for p in ex.part_problems(bad, c))
    bad2 = copy.deepcopy(part)
    bad2["provenance"]["code_sha256"] = "0" * 64
    assert any("different code" in p for p in ex.part_problems(bad2, c))


def test_merged_results_integrity():
    res = json.loads((STUDY / "results" / "watermark_results.json").read_text(encoding="utf-8"))
    conds = ex.build_conditions()
    assert res["meta"]["n_conditions"] == len(conds)
    assert res["meta"]["n_seeds"] == 30
    assert set(res["conditions"]) == {c["id"] for c in conds}
    for cid, c in res["conditions"].items():
        assert len(c["meas"][next(iter(c["meas"]))]["seed"]) == 30
    assert res["meta"]["code_sha256"] == ex.code_sha256()
    assert ex.provenance_problems() == []


def test_merged_json_sha_matches_manuscript_token():
    sha = hashlib.sha256((STUDY / "results" / "watermark_results.json").read_bytes()).hexdigest()
    macros = (STUDY / "paper" / "macros.tex").read_text(encoding="utf-8")
    assert ("\\newcommand{\\WmResShaFull}{%s}" % sha) in macros


def test_result_close_to_theory_per_group():
    res = json.loads((STUDY / "results" / "watermark_results.json").read_text(encoding="utf-8"))
    for cid, c in res["conditions"].items():
        if c["group"] == "P1":
            assert abs(c["meas"]["fpr"]["mean"] - c["theory"]["fpr"]) < 0.005, cid
            assert abs(c["meas"]["power"]["mean"] - c["theory"]["power"]) < 0.005, cid
        elif c["group"] == "P2":
            assert abs(c["meas"]["q_wm"]["mean"] - c["theory"]["q_wm"]) < 0.005, cid
        elif c["group"] == "P3":
            assert abs(c["meas"]["survival"]["mean"] - c["theory"]["survival_opt"]) < 0.005, cid
        elif c["group"] == "P4a":
            assert abs(c["meas"]["cost_W"]["mean"] - c["theory"]["cost_W"]) < 2.0, cid
        elif c["group"] == "P5":
            assert abs(c["meas"]["cost_strict"]["mean"] - c["theory"]["cost_strict"]) < 0.5, cid


def test_formula_claims_match_main_tex():
    maintex = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    st = fc.status(maintex)
    assert st["n_fail"] == 0, st["fails"][:3]
    assert st["n_claims"] == len(fc.CLAIMS) == 26


def test_theory_verification_record_has_no_timing_field():
    verif = json.loads((STUDY / "results" / "theory_verification.json").read_text(encoding="utf-8"))
    assert verif["n_fail"] == 0
    assert verif["verdict"] == "PASS"
    for grp in verif["groups"].values():
        assert "seconds" not in grp
        assert "time" not in grp


def test_study_files_exist():
    for name in ("README.md", "README.ko.md", "AUDIT_CHECKLIST.md", "audit_response.md",
                 "manuscript_kr.md", "src/check_numbers.py", "src/theory.py",
                 "paper/main.tex", "paper/main.pdf", "deepfake_watermark_package.zip"):
        assert (STUDY / name).is_file(), name


# ---------------------------------------------------------------------------
# regression tests for the first-round independent audit defects
# (M-1..M-4, m-1..m-12; see audit_response.md)
def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _maintex() -> str:
    return _norm((STUDY / "paper" / "main.tex").read_text(encoding="utf-8"))


def _manuscript() -> str:
    return _norm((STUDY / "manuscript_kr.md").read_text(encoding="utf-8"))


def test_audit_m1_p5_signs_match_printed_proposition_and_code():
    # a_min increases in qbar (0.95 -> 0.9875), decreases in pi; a_switch increases in C_E
    assert th.p5_a_min(0.8, 0.05, 0.05) > th.p5_a_min(0.5, 0.05, 0.05)
    assert th.p5_a_min(0.5, 0.10, 0.05) < th.p5_a_min(0.5, 0.05, 0.05)
    base = th.p5_a_switch(0.05, 0.05, 1000.0, 100.0, 1.0)
    assert th.p5_a_switch(0.05, 0.05, 1000.0, 200.0, 1.0) > base
    assert th.p5_a_switch(0.10, 0.05, 1000.0, 100.0, 1.0) < base
    # conditional signs: C_E increases a_switch only when pi L (1 - phi) > c_v; pi decreases it
    # only when L (1 - phi) > c_v
    assert th.p5_a_switch(0.05, 0.05, 10.0, 110.0, 20.0) < th.p5_a_switch(0.05, 0.05, 10.0, 100.0, 20.0)
    assert th.p5_a_switch(0.06, 0.05, 10.0, 100.0, 20.0) > th.p5_a_switch(0.05, 0.05, 10.0, 100.0, 20.0)
    mt = _maintex()
    assert "$a_{\\min}$ increases in $\\phi$ and $\\bar q$ and decreases in $\\pi$" in mt
    assert "$a_{\\rm switch}$ increases in $c_v$ and $\\phi$ and decreases in $L$ and $\\pi$ (for $\\pi$ when $L(1-\\phi)>c_v$) and increases in $C_E$ (when $\\pi L(1-\\phi)>c_v$)" in mt
    assert "decreases in $\\pi$ and $\\bar q$" not in mt
    doc = (STUDY / "src" / "theory.py").read_text(encoding="utf-8")
    assert "a_min increases in phi and qbar and decreases in pi" in _norm(doc)
    assert "a_switch increases in c_v and phi and decreases in L and pi (for pi when L (1 - phi) > c_v) and increases in C_E" in _norm(doc)
    assert "$a_{\\min}$은 $\\phi,\\bar q$에 대해 증가하고 $\\pi$에 대해 감소하며" in _manuscript()


def test_audit_m2_survival_macro_is_survival_opt_at_cq400():
    res = json.loads((STUDY / "results" / "watermark_results.json").read_text(encoding="utf-8"))
    t = res["conditions"]["p3_cq400"]["theory"]
    assert abs(t["survival_opt"] - 0.3468) < 1e-4
    assert abs(t["survival_star"] - 0.3650) < 1e-4
    assert abs(t["survival_opt"] - (1.0 - t["beta_min"] / t["beta_opt"])) < 1e-12
    macros = (STUDY / "paper" / "macros.tex").read_text(encoding="utf-8")
    assert "\\newcommand{\\WmSurvoptCqFourHundred}{0.3468}" in macros
    assert "WmSurvstarCqFourHundred" not in macros
    mt = _maintex()
    assert "$\\beta_{\\rm opt}=\\WmBetaoptCqFourHundred$ with survival $\\WmSurvoptCqFourHundred$" in mt


def test_audit_m3_weaker_detector_raises_collapse_prior():
    res = json.loads((STUDY / "results" / "watermark_results.json").read_text(encoding="utf-8"))
    base = res["conditions"]["p2_base"]["theory"]
    weak = res["conditions"]["p2_d06"]["theory"]
    assert weak["pi_c"] > base["pi_c"] and abs(weak["pi_c"] - 0.0473) < 1e-4
    assert weak["sigma_c"] < base["sigma_c"] and abs(weak["sigma_c"] - 0.0218) < 1e-4
    mt = _maintex()
    assert "raises the collapse prior to $\\WmPicDzeroSix$ and lowers the critical spoofing rate to $\\WmSigmacDzeroSix$" in mt
    assert "lowers the collapse prior" not in mt


def test_audit_m4_critical_cost_lies_below_baseline_ca():
    t = th.p1_threshold(2.5, 0.05, 200.0, 1000.0)
    cc = th.p1_crit_cost(2.5, t, 0.5, 100.0)
    assert abs(cc - 148.2) < 0.1 and cc < 200.0
    assert th.p1_x_min(2.5, t, 0.5) > th.p1_x_min(2.0, th.p1_threshold(2.0, 0.05, 200.0, 1000.0), 0.5)
    mt = _maintex()
    assert "which lies below the baseline $c_a=\\WmCa$, so the baseline attacker stays out ($c_a>c_a^{\\rm crit}$)" in mt
    assert "which exceeds the baseline $c_a" not in mt
    assert "raises the evasion intensity required to strip the mark (the critical per-unit cost falls)" in mt


def test_audit_m1_korean_conclusion_s_direction_is_corrected():
    ms = _manuscript()
    assert "워터마크가 더 강할수록($s$가 클수록) 지우는 데 더 많은 강도($x_{\\min}$)가 필요해" in ms
    assert "단위 비용 문턱($c_a^{\\rm crit}$)은 오히려 낮아집니다" in ms
    assert "공격 비용이 비쌀수록 이 문턱은 높아집니다" not in ms


def test_audit_m2_sigma_c_alpha_condition():
    h = 1e-6
    def dalpha(pi, d, alpha=0.01):
        return (th.p2_spoof_threshold(pi, d, alpha + h) - th.p2_spoof_threshold(pi, d, alpha - h)) / (2 * h)
    assert dalpha(0.05, 0.80) < 0.0
    assert dalpha(0.70, 0.80) > 0.0  # pi > 1/(1+d) = 0.5556 flips the sign
    assert "is constant at $\\pi=1/(1+d)$ (where $\\sigma_c=1$)" in _maintex()
    assert "increases in $\\alpha$ for $\\pi>1/(1+d)$" in _maintex()


def test_audit_m3_p1_protected_is_strict_at_equality():
    t = th.p1_threshold(2.0, 0.05, 200.0, 1000.0)
    xm = th.p1_x_min(2.0, t, 0.5)
    assert not th.p1_protected(2.0, t, 0.5, xm)          # at equality the attack succeeds
    assert th.p1_protected(2.0, t, 0.5, xm * 0.999)
    assert not th.p1_protected(2.0, t, 0.5, xm * 1.001)
    assert "$x_{\\min}>x_b$ (at equality the attack succeeds)" in _maintex()


def test_audit_m4_sb_domain_requires_odds_above_one():
    assert th.p1_signal_boundary(0.5, 100.0, 1000.0) == 0.0  # odds = 0.1 <= 1
    for s in (0.1, 0.5, 1.0, 2.0, 3.0):
        assert th.p1_threshold(s, 0.5, 100.0, 1000.0) < s
    assert "when $(1-\\pi)C_A/(\\pi C_M)>1$ (otherwise there is no boundary" in _maintex()


def test_audit_m5_p4b_weight_share_sign_in_docstring():
    doc = _norm((STUDY / "src" / "theory.py").read_text(encoding="utf-8"))
    assert "increases in b (if t_i* > 0) and in every weight share that raises K" in doc
    assert "decreases in A_cap, H_i, pi_i and every weight share" not in doc
    # the binding threshold really increases with a weight share that raises K
    w = list(P.w)
    t1 = lambda ww: th.p4b_thresholds(P.s4, P.b, P.C_A4, tuple(ww), P.pi4, P.H4, P.A_cap)[0]
    assert t1([w[0] + 1e-4, w[1], w[2], w[3]]) > t1(w)


def test_audit_m6_rounding_pi035_and_LNW():
    tab = (STUDY / "paper" / "tables" / "tab_p1_threshold.tex").read_text(encoding="utf-8")
    row = next(line for line in tab.splitlines() if line.startswith("pi035 " ))
    assert " 0.035 " in row
    ms = _manuscript()
    assert "$L_{NW}=606.2>L_{NC}=542.1$" in ms
    assert "606.3" not in ms


def test_audit_m7_index_p1_pi10_numbers_match_manuscript():
    idx_path = STUDY.parent.parent / "knowledge" / "RESEARCH_INDEX.json"
    data = json.loads(idx_path.read_text(encoding="utf-8"))
    entry = next(s for s in data["studies"] if s.get("id") == "S23")
    p1 = entry["key_numbers"][0]["value"]
    assert "x_min=0.8710" in p1 and "c_a^crit=114.8" in p1
    assert "x_min=0.830" not in p1
    assert "L_NW=606.2" in entry["key_numbers"][3]["value"]


def test_audit_m7_p4b_slack_b_condition_printed():
    mt = _maintex()
    assert "increases in $b$ when $t_i^{0}>s/2$ (decreases when $t_i^{0}<s/2$)" in mt
    # numeric check: slack t0 increases in b above s/2 and decreases below
    assert th.p4b_t0(2.0, 1.0001, 200.0, 0.05, 400.0) > th.p4b_t0(2.0, 1.0, 200.0, 0.05, 400.0)
    assert th.p4b_t0(2.0, 1.0001, 200.0, 0.05, 5000.0) < th.p4b_t0(2.0, 1.0, 200.0, 0.05, 5000.0)


def test_audit_m9_figures_do_not_label_theory_points_as_simulated():
    src = (STUDY / "src" / "make_figures.py").read_text(encoding="utf-8")
    assert "simulated threshold point" not in src
    assert "grid condition optimum" in src


def test_audit_m10_credential_wording():
    mt = _maintex()
    assert "turn more likely wrong than right" in mt
    assert "lose to the prior" not in mt


def test_audit_m11_verify_theory_has_no_vacuous_identity_check():
    src = (STUDY / "src" / "verify_theory.py").read_text(encoding="utf-8")
    assert "fpr triv" not in src
    assert "fpr symmetry fpr(-t)+fpr(t)=1" in src


def test_audit_m12_status_sync_first_round_and_reaudit_pending():
    for name in ("README.md", "README.ko.md", "manuscript_kr.md", "AUDIT_CHECKLIST.md"):
        text = (STUDY / name).read_text(encoding="utf-8")
        assert "7.0/10" in text, name
    idx_path = STUDY.parent.parent / "knowledge" / "RESEARCH_INDEX.json"
    entry = next(s for s in json.loads(idx_path.read_text(encoding="utf-8"))["studies"]
                 if s.get("id") == "S23")
    flat = json.dumps(entry, ensure_ascii=False).lower()
    assert "7.0/10" in flat
    assert "second-round" in flat or "re-verification" in flat or "재감사" in flat


# ---------------------------------------------------------------------------
# regression tests for the Round 2 re-audit residual items (N-1, N-2, R-1) and
# the Round 2 status sync (O-1)
def test_audit_r2_n1_checklist_lesson_range():
    checklist = (STUDY / "AUDIT_CHECKLIST.md").read_text(encoding="utf-8")
    assert "L-149–L-152" in checklist
    assert "macro field wiring" in checklist
    assert "L-149–L-150" not in checklist


def test_audit_r2_n2_sigma_c_boundary_constant():
    d, alpha = 0.80, 0.01
    pi_b = 1.0 / (1.0 + d)
    h = 1e-6
    assert abs(th.p2_spoof_threshold(pi_b, d, alpha) - 1.0) < 1e-12  # sigma_c = 1 at the boundary
    der = (th.p2_spoof_threshold(pi_b + 1e-7, d, alpha + h)
           - th.p2_spoof_threshold(pi_b + 1e-7, d, alpha - h)) / (2 * h)
    assert abs(der) < 1e-6  # derivative in alpha is zero at pi = 1/(1+d)
    assert "is constant at $\\pi=1/(1+d)$ (where $\\sigma_c=1$)" in _maintex()
    assert "경계점 $\\pi=1/(1+d)$에서는 미분이 $0$($\\sigma_c=1$)이며" in _manuscript()
    doc = _norm((STUDY / "src" / "theory.py").read_text(encoding="utf-8"))
    assert "is constant at pi = 1/(1 + d) (there sigma_c = 1)" in doc
    assert "otherwise sigma_c increases in alpha" not in doc


def test_audit_r2_r1_cred_docstring_nonstrict():
    doc = _norm((STUDY / "src" / "theory.py").read_text(encoding="utf-8"))
    assert "credible iff pi <= pi_c^cred = v/(v + phi)" in doc
    assert "pi < pi_c^cred" not in doc
    assert "at or below which a verified credential is credible" in doc
    assert "below which a verified credential is credible" not in doc.replace("at or below which a verified credential is credible", "")
    # at the boundary the credential posterior is exactly one half
    phi, v = 0.05, 0.90
    picc = th.p2_cred_prior_bound(phi, v)
    assert abs(th.p2_posterior_cred(picc, phi, v) - 0.5) < 1e-12


def test_audit_r2_status_sync_round2_publishable():
    for name in ("README.md", "README.ko.md", "manuscript_kr.md", "AUDIT_CHECKLIST.md",
                 "audit_response.md"):
        text = (STUDY / name).read_text(encoding="utf-8")
        assert "9.4/10" in text, name
    mt = _maintex()
    assert "9.4/10" in mt and "publishable" in mt
    assert "second-round independent\nre-audit has not yet been performed" not in (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
    idx_path = STUDY.parent.parent / "knowledge" / "RESEARCH_INDEX.json"
    entry = next(s for s in json.loads(idx_path.read_text(encoding="utf-8"))["studies"]
                 if s.get("id") == "S23")
    flat = json.dumps(entry, ensure_ascii=False).lower()
    assert "9.4/10" in flat and "publicly releasable" in flat
    assert "n-1" in flat and "n-2" in flat and "r-1" in flat
    assert "second-round re-audit pending" not in flat
    assert "publication to docs/" not in flat

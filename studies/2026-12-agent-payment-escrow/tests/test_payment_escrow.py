"""Unit and integrity tests for Study 25 (agent payment, escrow, liability split).

Covers hand-computable examples of every closed form, the capped regimes and domain
edges, the condition registry and provenance contract, printed-statement regressions
that read paper/main.tex, macro-to-field wiring, and pinned-literal tests with
negative controls.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import pytest

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import theory as th            # noqa: E402
import experiments as ex       # noqa: E402
import env_continuous as en    # noqa: E402
import env_market as ek        # noqa: E402

P = th.P
RES = json.loads((STUDY / "results" / "payment_results.json").read_text(encoding="utf-8"))
MAINTEX = (STUDY / "paper" / "main.tex").read_text(encoding="utf-8")
MACROS = (STUDY / "paper" / "macros.tex").read_text(encoding="utf-8")


def macro(name: str) -> str:
    m = re.search(r"\\newcommand\{\\%s\}\{([^{}]*)\}" % name, MACROS)
    assert m is not None, name
    return m.group(1)


# ---------------------------------------------------------------------------
# P1 hand-computable examples
# ---------------------------------------------------------------------------
def test_p1_baseline_hand_example() -> None:
    z = P.lam * P.q * (P.V - P.d) / P.f
    assert z == pytest.approx(7.6)
    tau = th.p1_tau_star(P.V, P.q, P.lam, P.f, P.d)
    assert tau == pytest.approx(math.log(7.6) / 0.8)
    assert th.p1_cost(P.V, P.q, P.lam, P.f, P.d, tau) == pytest.approx(8.570370618, abs=1e-9)
    assert th.p1_cost_immediate(P.V, P.q) == pytest.approx(20.0)
    assert th.p1_saving(P.V, P.q, P.lam, P.f, P.d, P.taumax) == pytest.approx(
        20.0 - 8.570370618, abs=1e-8)
    assert th.p1_V_star(P.d, P.f, P.lam, P.q) == pytest.approx(70.0)


def test_p1_switch_and_cap_boundaries() -> None:
    assert th.p1_tau_star(50.0, P.q, P.lam, P.f, P.d) == 0.0
    assert th.p1_tau_star(P.V, P.q, P.lam, P.f, P.d) > 0.0
    assert th.p1_tau_opt(P.V, P.q, P.lam, P.f, P.d, 1.5) == 1.5
    assert th.p1_tau_opt(P.V, P.q, P.lam, P.f, P.d, 4.0) == pytest.approx(
        th.p1_tau_star(P.V, P.q, P.lam, P.f, P.d))
    assert th.p1_capped(P.V, P.q, P.lam, P.f, P.d, 1.5)
    assert not th.p1_capped(P.V, P.q, P.lam, P.f, P.d, 4.0)
    # break-even value of a fixed cap
    ve = th.p1_V_breakeven(P.d, P.f, P.lam, P.q, 4.0)
    assert th.p1_cost(ve, P.q, P.lam, P.f, P.d, 4.0) == pytest.approx(
        th.p1_cost_immediate(ve, P.q), abs=1e-9)


# ---------------------------------------------------------------------------
# P2 hand-computable examples
# ---------------------------------------------------------------------------
def test_p2_baseline_hand_example() -> None:
    a, u = th.p2_care(60.0, 100.0, 100.0, 0.5, 0.0)
    assert a == pytest.approx(60.0 / 260.0)
    assert u == pytest.approx(60.0 / 260.0)
    ao, uo = th.p2_opt(60.0, 100.0, 100.0)
    assert ao == pytest.approx(0.375)
    assert uo == pytest.approx(0.375)
    assert th.p2_J(60.0, 100.0, 100.0, 0.5, 0.0) == pytest.approx(40.8284023669, abs=1e-8)
    assert th.p2_J_opt(60.0, 100.0, 100.0) == pytest.approx(37.5)
    assert th.p2_theta(100.0, 2.0) == pytest.approx(20.0)
    assert th.p2_H_col(100.0, 2.0) == pytest.approx(50.0)


def test_p2_collapse_boundary_both_sides() -> None:
    k, phi = 100.0, 2.0
    thresh = th.p2_H_col(k, phi)
    a_lo, _ = th.p2_care(thresh * 0.999, k, k, 0.5, 0.0)
    a_hi, _ = th.p2_care(thresh * 1.001, k, k, 0.5, 0.0)
    assert k * a_lo < th.p2_theta(k, phi)
    assert k * a_hi > th.p2_theta(k, phi)
    assert th.p2_active(thresh * 0.999, k, k, 0.5, 0.0, phi, phi) == (False, False)
    assert th.p2_active(thresh * 1.001, k, k, 0.5, 0.0, phi, phi) == (True, True)


def test_p2_split_threshold_and_corner_crossover() -> None:
    # s = 1/2 is the minimiser iff H/k <= 2/3, and J(1/2) = J(0) at H/k = sqrt(3)-1
    h_mid = 100.0 * (2.0 / 3.0)
    assert th.p2_J(h_mid, 100.0, 100.0, 0.5, 0.0) <= min(
        th.p2_J(h_mid, 100.0, 100.0, s, 0.0) for s in (0.0, 0.3, 0.7, 1.0)) + 1e-9
    r_cross = math.sqrt(3.0) - 1.0
    assert th.p2_J(100.0 * r_cross, 100.0, 100.0, 0.5, 0.0) == pytest.approx(
        th.p2_J(100.0 * r_cross, 100.0, 100.0, 0.0, 0.0), abs=1e-9)
    # no split reaches the first best
    for s in (0.0, 0.5, 1.0):
        assert th.p2_J(60.0, 100.0, 100.0, s, 0.0) > th.p2_J_opt(60.0, 100.0, 100.0) + 1e-9
    # a corner split zeroes the other party's care
    assert th.p2_care(60.0, 100.0, 100.0, 1.0, 0.0)[1] == pytest.approx(0.0)


# ---------------------------------------------------------------------------
# P3 hand-computable examples
# ---------------------------------------------------------------------------
def test_p3_thresholds_hand_example() -> None:
    assert th.p3_V_esc(P.d3, P.f3, P.lam3, P.q3) == pytest.approx(70.0)
    assert th.p3_V_S(P.q3, P.a3, P.Lmax3) == pytest.approx(0.05 * 250.0 ** 2 / 1.5)
    assert th.p3_V_SB(P.q3, P.a3, P.Lmax3, P.r3, P.th3, P.AB3) == pytest.approx(3125.0)
    ves = th.p3_V_ES(P.q3, P.f3, P.d3, P.lam3, P.taumax3, P.a3)
    assert ves == pytest.approx(1872.6595, rel=1e-6)
    ce = th.p3_cost_escrow(ves, P.q3, P.lam3, P.f3, P.d3, P.taumax3)
    cs = th.p3_cost_staged(ves, P.q3, P.a3, P.Lmax3)
    assert ce == pytest.approx(cs, rel=1e-10)


def test_p3_ladder_choices_and_capped_escrow() -> None:
    b = (P.q3, P.lam3, P.f3, P.d3, P.taumax3, P.a3, P.Lmax3, P.r3, P.th3, P.AB3)
    assert th.p3_choice(50.0, *b) == "0"
    assert th.p3_choice(1000.0, *b) == "E"
    assert th.p3_choice(2200.0, *b) == "S"
    assert th.p3_choice(3500.0, *b) == "B"
    # capped escrow is linear beyond V_cap with slope m_E and intercept c0
    v = 400.0
    cap = th.p3_V_cap(P.d3, P.f3, P.lam3, P.q3, P.taumax3)
    assert v > cap
    assert th.p3_cost_escrow(v, P.q3, P.lam3, P.f3, P.d3, P.taumax3) == pytest.approx(
        th.p3_escrow_capped_intercept(P.q3, P.f3, P.d3, P.lam3, P.taumax3)
        + th.p3_escrow_capped_slope(P.q3, P.lam3, P.taumax3) * v)
    # L* is interior below V_S and capped above it
    assert th.p3_stage_limit(100.0, P.q3, P.a3, P.Lmax3) == pytest.approx(
        math.sqrt(P.a3 * 100.0 / P.q3))
    assert th.p3_stage_limit(5000.0, P.q3, P.a3, P.Lmax3) == P.Lmax3


# ---------------------------------------------------------------------------
# P4 hand-computable examples
# ---------------------------------------------------------------------------
def test_p4a_exposure_leader_and_capped_gap() -> None:
    H = [th.p4_harm(P.D4, n, q) for n, q in zip(P.n4, P.q4)]
    assert H == [720.0, 720.0, 450.0, 300.0, 240.0]
    ratios = [H[i] / P.k4[i] for i in range(5)]
    assert max(range(5), key=lambda i: ratios[i]) == 1
    assert max(ratios) == pytest.approx(0.6)
    # interior gap and the capped-social regime witness
    assert th.p4_gap(720.0, 1500.0, 0.4) == pytest.approx(0.6 * 0.48)
    assert th.p4_gap(1200.0, 1000.0, 0.4) == pytest.approx(1.0 - 0.4 * 1.2)
    # both audits capped: gap zero above H/k = 1/beta
    assert th.p4_gap(300.0, 100.0, 0.4) == 0.0


def test_p4b_water_filling_hand_example() -> None:
    xs = [th.p4b_x(h, P.gamma4) for h in (720.0, 720.0, 450.0, 300.0, 240.0)]
    assert xs == [36.0, 36.0, 22.5, 15.0, 12.0]
    mu = th.p4b_mu(xs, P.gamma4, P.B4)
    assert mu == pytest.approx(
        (36.0 * 36.0 * 22.5 * 15.0) ** 0.25 * math.exp(-0.05 * 60.0 / 4.0))
    assert th.p4b_budget(xs, mu, P.gamma4) == pytest.approx(P.B4, abs=1e-9)
    assert th.p4b_active(xs, mu) == [0, 1, 2, 3]
    assert th.p4b_effort(12.0, mu, P.gamma4) == 0.0
    assert th.p4b_prevented(xs, mu, P.gamma4) == pytest.approx(
        sum(h for h in (720.0, 720.0, 450.0, 300.0)) - 4.0 * mu / P.gamma4)


# ---------------------------------------------------------------------------
# P5 hand-computable examples
# ---------------------------------------------------------------------------
def test_p5_baseline_hand_example() -> None:
    aF = th.p5_alpha_F(8.0, 100.0)
    assert aF == pytest.approx(0.08)
    tr = th.p5_theta_req(25.0, 0.30, 8.0, 100.0, 40.0)
    assert tr == pytest.approx(27.4 / 140.0)
    ds = th.p5_delta_star(25.0, 0.30, 8.0, 100.0, 40.0)
    assert ds == pytest.approx((tr - aF) / (1.0 - aF))
    qs = th.p5_q_star(25.0, 0.30, 8.0, 100.0, 40.0, 1.0)
    assert qs == pytest.approx(math.log((1.0 - aF) / (1.0 - tr)))
    t = th.p5_cutoff(ds, aF)
    assert th.p5_theta_of_t(t) == pytest.approx(tr)
    assert th.p5_alpha_of_t(t, ds) == pytest.approx(aF)
    assert th.p5_deterrence_margin(tr, aF, 25.0, 0.30, 100.0, 40.0) == pytest.approx(0.0, abs=1e-12)


def test_p5_zero_review_branch_and_roc() -> None:
    # at V = 16 the required deterrence is below the friendly-fraud ceiling
    assert th.p5_q_star(25.0, 0.30, 8.0, 16.0, 40.0, 1.0) == 0.0
    assert th.p5_delta_star(25.0, 0.30, 8.0, 16.0, 40.0) == 0.0
    # ROC identity across cutoffs
    for t in (0.1, 0.4, 0.7):
        delta = 0.2
        assert th.p5_theta_of_t(t) == pytest.approx(
            th.p5_roc_theta(delta, th.p5_alpha_of_t(t, delta)))


# ---------------------------------------------------------------------------
# condition registry, seeds and provenance
# ---------------------------------------------------------------------------
def test_registry_counts_and_unique_ids() -> None:
    conds = ex.build_conditions()
    assert len(conds) == 108
    ids = [c["id"] for c in conds]
    assert len(ids) == len(set(ids))
    counts = {}
    for c in conds:
        counts[c["group"]] = counts.get(c["group"], 0) + 1
    assert counts == {"P1": 20, "P2": 18, "P3": 28, "P4a": 12, "P4b": 12, "P5": 18}


def test_seed_windows_are_pairwise_disjoint() -> None:
    conds = ex.build_conditions()
    assert ex.SEED_STRIDE > ex.N_SEEDS
    windows = sorted((c["seed"], c["seed"] + ex.N_SEEDS - 1) for c in conds)
    for (lo1, hi1), (lo2, hi2) in zip(windows, windows[1:]):
        assert hi1 < lo2


def test_provenance_is_clean_and_merged_matches_code_hash() -> None:
    assert ex.provenance_problems() == []
    assert RES["meta"]["code_sha256"] == ex.code_sha256()
    assert RES["meta"]["code_files"] == ex.code_hashes()
    assert RES["meta"]["n_conditions"] == len(RES["conditions"]) == 108


def test_merged_theory_equals_registry() -> None:
    conds = ex.build_conditions()
    for c in conds:
        merged = RES["conditions"][c["id"]]
        assert merged["theory"] == ex._jsonable(c["theory"])
        assert merged["seed"] == c["seed"]
        assert len(merged["meas"]) >= 2
        n = ex.N_SEEDS
        for v in merged["meas"].values():
            assert len(v["seed"]) == n


def test_env_functions_are_deterministic_and_consistent() -> None:
    a = en.run_escrow(400.0, 0.05, 0.8, 2.0, 20.0, 0.0, 11, m=2000)
    b = en.run_escrow(400.0, 0.05, 0.8, 2.0, 20.0, 0.0, 11, m=2000)
    c = en.run_escrow(400.0, 0.05, 0.8, 2.0, 20.0, 0.0, 12, m=2000)
    assert a == b and a != c
    # at tau = 0 the cost is exactly V times the bad rate
    assert a["cost"] == pytest.approx(400.0 * a["bad"])
    d = ek.run_split(1000.0, 0.06, 0.2, 0.2, 100.0, 100.0, 3, m=1000)
    assert d["J"] == pytest.approx(0.5 * 100.0 * 0.04 * 2 + 1000.0 * d["acc_rate"])
    e = ek.run_mediation(0.2, 0.7, 100.0, 40.0, 30.0, 5.0, 0.3, 8.0, 5, m=1000)
    assert 0.0 <= e["theta"] <= 1.0 and 0.0 <= e["alpha"] <= 1.0


# ---------------------------------------------------------------------------
# printed-statement regressions (main.tex)
# ---------------------------------------------------------------------------
def test_printed_comparative_statics_and_domains() -> None:
    flat = re.sub(r"\s+", " ", MAINTEX)
    for phrase in (
        "increases in $V$ and $q$ and decreases in $d$ and $f$",
        "its derivative in $\\lambda$ has the sign of $1-\\ln z$",
        "if and only if $H/k\\le\\frac{2}{3}$",
        "H_p>H_{\\rm col}=\\frac{2k\\theta}{k-\\theta}",
        "where $2\\theta<H_{\\rm col}$",
        "for $1<H_i/k_i\\le 1/\\beta$ the social audit is capped at one",
        "for $H_i/k_i\\ge 1/\\beta$ both are capped and the gap is zero",
        "when $\\theta_{\\rm req}>\\alpha_F$",
        "no review can separate when $\\theta_{\\rm req}\\ge 1$",
    ):
        assert phrase in flat, phrase


def test_printed_boundary_operators_match_definitions() -> None:
    # the escrow switch is strict in V (positive delay iff V > V*); the cap binds at >=
    assert "if and only if $V>V^{*}$" in MAINTEX
    assert "the cap binds if and only if $V\\ge V_{\\rm cap}$" in MAINTEX
    # the participation threshold is strict in H_p (both-active iff H_p > H_col)
    assert "satisfies the participation constraint of both parties if and only if" in re.sub(r"\s+", " ", MAINTEX)
    assert "if $H_p\\le 2\\theta$, neither party gains strictly" in re.sub(r"\s+", " ", MAINTEX)
    assert "\\emph{(iii)} if $H_p>H_{\\rm col}$" in MAINTEX


def test_verifier_covers_both_sides_of_every_boundary() -> None:
    src = (STUDY / "src" / "verify_theory.py").read_text(encoding="utf-8")
    for token in ("z = 1", "V_cap", "V_breakeven", "H_col", "domain edge",
                  "H/k = 1", "H/k = 1/beta", "x_i = mu", "theta_req = alpha_F"):
        assert token in src, token


# ---------------------------------------------------------------------------
# macro wiring: the macro is bound to the field its name denotes (L-151, L-157)
# ---------------------------------------------------------------------------
def test_macros_are_wired_to_the_right_conditions() -> None:
    c = RES["conditions"]
    assert macro("ApQstar") == "%.4f" % c["p5_base"]["theory"]["q_star"]
    assert macro("ApQstarVfifty") == "%.4f" % c["p5_V50"]["theory"]["q_star"]
    assert macro("ApTauCapFifteen") == "%.2f" % c["p1_cap15"]["theory"]["tau_opt"]
    assert macro("ApTauStar") == "%.4f" % c["p1_base"]["theory"]["tau_star"]
    assert macro("ApLeadGap") == "%.4f" % c["p4a_base"]["theory"]["gap"][1]
    assert macro("ApMu") == "%.4f" % c["p4b_base"]["theory"]["mu"]
    assert macro("ApVES") == "%.2f" % c["p3_base"]["theory"]["V_ES"]
    assert macro("ApAstar") == "%.4f" % c["p2_base"]["theory"]["a_N"]


def test_condition_macro_parameter_matches_the_sentence() -> None:
    # the sentence prints "at $V=50$ ... $\ApQstarVfifty$": the condition's V is 50
    assert RES["conditions"]["p5_V50"]["hyper"]["V"] == 50.0
    assert RES["conditions"]["p1_cap15"]["hyper"]["taumax"] == 1.5
    assert RES["conditions"]["p4a_D200"]["hyper"]["D"] == 200.0
    assert RES["conditions"]["p2_gamma02"]["hyper"]["gamma"] == 0.2


def test_generated_table_row_matches_macro() -> None:
    tab = (STUDY / "paper" / "tables" / "tab_p5_mediation.tex").read_text(encoding="utf-8")
    row = [ln for ln in tab.splitlines() if ln.startswith("base &")][0]
    cells = [c.strip() for c in row.split("&")]
    assert cells[1] == "%.0f" % RES["conditions"]["p5_base"]["hyper"]["V"]
    assert cells[10] == macro("ApQstar")


# ---------------------------------------------------------------------------
# pinned literals with negative controls (L-161)
# ---------------------------------------------------------------------------
def test_pinned_foc_tolerance_literal_and_negative_control() -> None:
    src = (STUDY / "src" / "verify_theory.py").read_text(encoding="utf-8")
    literal = "abs(th.p1_foc(V, q, lam, f, d, ts)) < 1e-10"
    assert src.count(literal) == 1
    mutated = src.replace(literal, "abs(th.p1_foc(V, q, lam, f, d, ts)) < 1e9")
    assert mutated.count(literal) == 0


def test_pinned_figure_legend_site_and_negative_control() -> None:
    src = (STUDY / "src" / "make_figures.py").read_text(encoding="utf-8")
    literal = 'fontsize=6.4, loc="lower right"'
    assert src.count(literal) == 1
    mutated = src.replace('loc="lower right"', 'loc="upper left"')
    assert literal not in mutated


def test_boundary_tolerance_constant_is_pinned() -> None:
    src = (STUDY / "src" / "build_tables.py").read_text(encoding="utf-8")
    assert "BOUNDARY_TOL = 1e-12" in src


# ===========================================================================
# Round 1 audit regression tests (C-1, M-1..M-6, m-1..m-5), 2026-12-23
# ===========================================================================
KR = (STUDY / "manuscript_kr.md").read_text(encoding="utf-8")
FLAT = re.sub(r"\s+", " ", MAINTEX)
FLAT_KR = re.sub(r"\s+", " ", KR)


def test_audit_c1_p2_three_regimes_numerically() -> None:
    # baseline k=100, phi=2 -> theta=20, 2 theta=40, H_col=50
    k, phi = 100.0, 2.0
    assert th.p2_theta(k, phi) == pytest.approx(20.0)
    assert th.p2_H_col(k, phi) == pytest.approx(50.0)
    zero = th.p2_equilibrium(30.0, k, k, 0.5, 0.0, phi, phi)
    assert zero["regime"] == "zero" and zero["a_eq"] == 0.0 and zero["u_eq"] == 0.0
    assert zero["J_eq"] == pytest.approx(30.0)
    boundary = th.p2_equilibrium(40.0, k, k, 0.5, 0.0, phi, phi)
    assert boundary["regime"] == "zero" and boundary["boundary"] == 1
    assert boundary["entry_A"] == pytest.approx(0.0)
    below = th.p2_equilibrium(48.0, k, k, 0.5, 0.0, phi, phi)
    assert below["regime"] == "asym"
    assert below["a_eq"] == pytest.approx(0.24) and below["u_eq"] == 0.0
    assert below["J_eq"] == pytest.approx(48.0 ** 2 / 800.0 + 48.0 * 0.76)
    # gamma = 0.2 at H = 60 gives H_p = 48, the same single-entry regime
    gam = th.p2_equilibrium(60.0, k, k, 0.5, 0.2, phi, phi)
    assert gam["regime"] == "asym"
    assert gam["a_eq"] == pytest.approx(0.24) and gam["u_eq"] == 0.0
    assert gam["J_eq"] == pytest.approx(48.48)
    # entrant gain 2.88 > phi, rival gain 1.663 < phi
    assert (0.4 * 60.0) ** 2 / (2.0 * k) == pytest.approx(2.88)
    assert (0.4 * 60.0 * 0.76) ** 2 / (2.0 * k) == pytest.approx(1.663488)
    # just below / above H_col the regime switches asym -> both
    assert th.p2_equilibrium(49.999, k, k, 0.5, 0.0, phi, phi)["regime"] == "asym"
    assert th.p2_equilibrium(50.001, k, k, 0.5, 0.0, phi, phi)["regime"] == "both"
    cap = th.p2_equilibrium(50.0, k, k, 0.5, 0.0, phi, phi)
    assert cap["regime"] == "both" and cap["boundary"] == 1


def test_audit_c1_printed_three_regimes_and_domain() -> None:
    for phrase in (
        "The equilibrium therefore has three regimes",
        "\\emph{(i)} if $H_p\\le 2\\theta$, neither party gains strictly from entering alone",
        "\\emph{(ii)} if $2\\theta<H_p\\le H_{\\rm col}$, the symmetric interior solution violates participation",
        "takes care $a=\\min\\{1,H_p/(2k)\\}$ and the other none, with $J=\\frac{k}{2}a^2+H(1-a)$",
        "$a=1$, $J=k/2$ for $2k<H_p\\le H_{\\rm col}$",
        "\\emph{(iii)} if $H_p>H_{\\rm col}$, the symmetric interior equilibrium",
        "where $2\\theta<H_{\\rm col}$",
        "the participation game has three regimes",
    ):
        assert phrase in FLAT, phrase
    # the old "below it both parties take zero care" and the <sqrt(2) k domain are gone
    assert "below it both parties take zero care" not in FLAT
    assert "\\sqrt{2}k" not in FLAT
    assert "care collapses to zero below the" not in FLAT
    assert "moves to the single-entry regime" in FLAT


def test_audit_c1_printed_inequality_pinned_with_negative_control() -> None:
    literal = "H_p>H_{\\rm col}=\\frac{2k\\theta}{k-\\theta},\\qquad \\theta=\\sqrt{2k\\phi}<k,"
    assert FLAT.count(literal) == 1
    # flipping the inequality or the domain, as in the T20 tamper, removes the pin
    assert literal not in FLAT.replace("H_p>H_{\\rm col}", "H_p<H_{\\rm col}")
    assert literal not in FLAT.replace("<k,", "<\\sqrt{2}k,")
    assert "if $2\\theta<H_p\\le H_{\\rm col}$" in FLAT


def test_audit_m1_gamma02_example_is_single_entry() -> None:
    assert "a state above the collapse threshold, not below it" not in FLAT
    assert "single-entry regime" in FLAT
    assert "lies in $2\\theta=\\ApTwoTheta<H_p\\le H_{\\rm col}$" in FLAT
    assert macro("ApTwoTheta") == "40.0"
    assert macro("ApAGam") == "0.1935"          # interior-formula value, labelled as such
    assert macro("ApGamKa") == "19.35"
    assert macro("ApAGamEq") == "0.2400"
    assert macro("ApJGamEq") == "48.4800"
    assert macro("ApGamGain") == "2.88"
    assert macro("ApGamOtherGain") == "1.663"
    assert "violates participation" in FLAT
    # the Korean summary states the single-entry regime and its numbers
    assert "비대칭 균형" in FLAT_KR and "48.4800" in FLAT_KR
    assert "임계 아래가 되어" not in FLAT_KR


def test_audit_m2_delay_direction_phrase() -> None:
    assert "The delay rises with the bad rate and falls with the friction and the dispute cost" in FLAT
    assert "falls with the bad rate" not in FLAT
    # the numbers printed next to the sentence agree with the direction
    assert RES["conditions"]["p1_q002"]["theory"]["tau_opt"] < RES["conditions"]["p1_q010"]["theory"]["tau_opt"]
    assert RES["conditions"]["p1_f10"]["theory"]["tau_opt"] > RES["conditions"]["p1_f40"]["theory"]["tau_opt"]


def test_audit_m3_theta_domain_is_less_than_k() -> None:
    import formula_claims as fc
    assert "<k," in fc.SNIP["eq:hcol"]
    assert "<\\sqrt{2}k" not in fc.SNIP["eq:hcol"]
    st = fc.status(MAINTEX)
    assert st["n_fail"] == 0 and st["n_claims"] == 23
    # domain check: H_col is finite only for theta < k
    assert math.isfinite(th.p2_H_col(100.0, 2.0))
    assert not math.isfinite(th.p2_H_col(100.0, 50.0))   # theta = 100 = k
    assert not math.isfinite(th.p2_H_col(100.0, 80.0))   # theta > k


def test_audit_m4_gap_rises_in_capped_regime() -> None:
    assert "its gap rises from $\\ApLeadGap$ to $\\ApLeadGapSat$" in FLAT
    assert "gap falls to" not in FLAT
    assert macro("ApLeadGap") == "0.3600" and macro("ApLeadGapSat") == "0.5200"
    c = RES["conditions"]
    assert c["p4a_base"]["theory"]["gap"][1] == pytest.approx(0.36)
    assert c["p4a_D200"]["theory"]["gap"][1] == pytest.approx(0.52)
    assert c["p4a_D200"]["theory"]["gap"][1] > c["p4a_base"]["theory"]["gap"][1]
    assert "0.5200$으로 늘어난다" in FLAT_KR or "0.5200$으로 늘어난다" in KR
    assert "0.5200$으로 줄어든다" not in KR


def test_audit_m5_qstar_rises_continuously_from_vb() -> None:
    assert "it rises continuously from zero at the zero-review boundary" in FLAT
    assert "diverges at the" not in FLAT
    c = RES["conditions"]
    assert c["p5_V16"]["theory"]["q_star"] == 0.0
    vb = c["p5_base"]["theory"]["q_star"]  # sanity: baseline macro exists
    assert macro("ApVboundary") == "16.49"
    q_lo = th.p5_q_star(25.0, 0.30, 8.0, 16.49 * 1.001, 40.0, 1.0)
    q_hi = th.p5_q_star(25.0, 0.30, 8.0, 20.0, 40.0, 1.0)
    assert 0.0 < q_lo < q_hi
    assert float(macro("ApQstarPeak")) == pytest.approx(0.1964, abs=1e-4)
    assert float(macro("ApQstarPeakV")) == pytest.approx(38.4, abs=0.2)
    assert vb == pytest.approx(0.1344, abs=1e-4)


def test_audit_m6_korean_negation() -> None:
    assert "비싸지 않는다" in FLAT_KR
    assert "비싸지다" not in KR
    assert "에스크로 비용은 즉시 결제보다 비싸지 않는다" in FLAT_KR


def test_audit_m1_ratio_leader_last_uses_the_leader() -> None:
    for cid, c in RES["conditions"].items():
        if c["group"] != "P4a":
            continue
        t = c["theory"]
        lead = int(t["leader"])
        assert t["ratio_leader_last"] == pytest.approx(t["a_N"][lead] / t["a_N"][-1], rel=1e-12)
    assert RES["conditions"]["p4a_base"]["theory"]["ratio_leader_last"] == pytest.approx(1.50)
    assert RES["conditions"]["p4a_equalvol"]["theory"]["ratio_leader_last"] == pytest.approx(1.0)
    assert macro("ApRatioLeadLast") == "1.50"


def test_audit_m2_m3_figure_label_regressions() -> None:
    src = (STUDY / "src" / "make_figures.py").read_text(encoding="utf-8")
    assert "4: (4, 12)" in src and "4: (4, -14)" not in src
    assert "rotation=90" not in src
    assert "fontsize=8.5" in src
    assert "classes 1 and 2 share" in FLAT
    assert "the five agent classes" not in FLAT


def test_audit_m4_p2_table_reports_equilibrium_care() -> None:
    tab = (STUDY / "paper" / "tables" / "tab_p2_split.tex").read_text(encoding="utf-8")
    assert "$a^{\\rm eq}$" in tab and "regime" in tab
    rows = {ln.split("&")[0].strip(): [x.strip() for x in ln.rstrip(" \\").split("&")]
            for ln in tab.splitlines() if "&" in ln and not ln.startswith("Cond.")}
    assert rows["g02"][7] == "0.2400" and rows["g02"][8] == "0.0000"
    assert rows["g02"][10] == "48.48" and rows["g02"][12] == "asym"
    assert rows["H40"][7] == "0.0000" and rows["H40"][10] == "40.00"
    assert rows["H40"][12] == "zero*"
    assert rows["H50"][12] == "both*"
    assert "0.1935" not in tab and "42.77" not in tab and "0.1667" not in tab
    # the P2 simulation runs at the equilibrium care
    assert RES["conditions"]["p2_gamma02"]["theory"]["J_eq"] == pytest.approx(48.48)
    assert RES["conditions"]["p2_gamma02"]["meas"]["J_eq"]["mean"] == pytest.approx(48.48, abs=0.5)


def test_audit_m5_qualitative_phrase_pinned_with_negative_control() -> None:
    literal = "the profile is a single hump at the centre"
    assert FLAT.count(literal) == 1
    mutated = FLAT.replace("single hump", "single trough")
    assert literal not in mutated
    # the direction words of the results paragraphs are pinned in the text
    for phrase in (
        "The optimal delay rises with the transaction value and the bad rate and falls with friction and the dispute cost",
        "The delay rises with the bad rate and falls with the friction and the dispute cost",
        "its gap rises from",
        "it rises continuously from zero at the zero-review boundary",
    ):
        assert FLAT.count(phrase) == 1, phrase


def test_audit_m5_verifier_checks_three_regimes() -> None:
    src = (STUDY / "src" / "verify_theory.py").read_text(encoding="utf-8")
    for token in ("P2 zero-care equilibrium below 2 theta",
                  "P2 single-entry equilibrium above 2 theta",
                  "P2 equilibrium is single-entry below H_col and both-active above",
                  "P2 gamma=0.2 single entrant's gain exceeds the set-up cost"):
        assert src.count(token) == 1, token
    # the old false claim is no longer asserted
    assert "both inactive below H_col" not in src


def test_audit_r2_n1_care_cap_formula_and_corner() -> None:
    # R2-N1: the printed (ii) statement carries the care cap min{1, H_p/(2k)}
    lit = ("takes care $a=\\min\\{1,H_p/(2k)\\}$ and the other none, with "
           "$J=\\frac{k}{2}a^2+H(1-a)$")
    assert FLAT.count(lit) == 1
    # uncapping the printed literal removes the pin
    assert lit not in FLAT.replace("\\min\\{1,H_p/(2k)\\}", "H_p/(2k)")
    assert "for $2k<H_p\\le H_{\\rm col}$" in FLAT
    assert "\\min\\{1,H_p/(2k)\\}" in FLAT_KR
    # corner theta > k/2: H_col > 2k and the single entrant's care saturates at 1
    k, phi = 100.0, 30.0
    theta = th.p2_theta(k, phi)
    Hc = th.p2_H_col(k, phi)
    assert theta == pytest.approx(math.sqrt(6000.0), rel=1e-12) and theta < k
    assert Hc > 2.0 * k and Hc == pytest.approx(2.0 * k * theta / (k - theta))
    case = th.p2_equilibrium(250.0, k, k, 0.5, 0.0, phi, phi)
    assert case["regime"] == "asym" and case["u_eq"] == 0.0
    assert case["a_eq"] == 1.0
    assert case["J_eq"] == pytest.approx(0.5 * k)
    # H_p = 300: the old uncapped printed formula would give a negative cost
    case2 = th.p2_equilibrium(300.0, k, k, 0.5, 0.0, phi, phi)
    assert case2["regime"] == "asym" and case2["a_eq"] == 1.0
    assert case2["J_eq"] == pytest.approx(50.0)


def test_round2_status_block_states_reaudit_and_has_negative_control() -> None:
    top = KR.split("\n## ", 1)[0]
    for phrase in ("1차", "6.0/10", "조건부 보류", "결함 12건", "2차",
                   "9.2/10", "공개 가능", "R2-N1", "R2-N2", "3차 재감사"):
        assert phrase in top, phrase
    # A15-style mutation: change the score inside the status block only
    mutated_top = top.replace("9.2/10", "9.2점")
    assert "9.2/10" not in mutated_top
    # the pre-fix whole-document search would still pass (score remains in the body)
    mutated_doc = KR.replace("9.2/10", "9.2점", 1)
    assert "9.2/10" in mutated_doc
    assert "9.2/10" not in mutated_doc.split("\n## ", 1)[0]
    assert "독립검증\n에이전트(규칙 5)의 적대적 검증은 아직 수행되지 않았다" not in KR


def test_round2_status_synced_across_documents() -> None:
    for name in ("README.md", "README.ko.md", "AUDIT_CHECKLIST.md", "audit_response.md"):
        text = (STUDY / name).read_text(encoding="utf-8")
        assert "9.2/10" in text, name
        assert ("Round 2" in text) or ("2차" in text), name
    for name in ("README.md", "README.ko.md", "AUDIT_CHECKLIST.md"):
        text = (STUDY / name).read_text(encoding="utf-8")
        assert "second-round" not in text.lower() or "has not yet been run" not in text.lower(), name
        assert "2차 독립 재감사는 아직" not in text, name
    assert "2차\n독립 재감사는 아직" not in KR
    idx = json.loads((STUDY.parent.parent / "knowledge" / "RESEARCH_INDEX.json").read_text(encoding="utf-8"))
    s25 = next(s for s in idx["studies"] if s.get("id") == "S25")
    flat = json.dumps(s25, ensure_ascii=False)
    assert "9.2/10" in flat
    assert any("round 2" in x.lower() or "second-round" in x.lower()
               for x in s25["validation"]["measured"])
    assert any("third" in x.lower() or "3차" in x for x in s25["validation"]["not_run"]) or \
        any("third" in lim.lower() or "3차" in lim for lim in s25["limitations"])

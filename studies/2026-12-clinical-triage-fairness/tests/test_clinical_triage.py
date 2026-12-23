"""Unit, integrity and regression tests for Study 26 (clinical triage thresholds).

Covers the closed-form identities and boundary cases of all five propositions, the
condition registry and seed windows, provenance, the number pipeline (macro wiring,
table rows, formula claims) and pinned-literal regressions with negative controls.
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
sys.path.insert(0, str(SRC))

import theory as th            # noqa: E402
import experiments as ex       # noqa: E402
import env_triage as en        # noqa: E402
import env_clinic as ek        # noqa: E402
import build_tables as bt      # noqa: E402
import formula_claims as fc    # noqa: E402
import check_numbers as cn     # noqa: E402
import verify_bib as vb        # noqa: E402

P = th.P


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def _results() -> dict:
    return json.loads(_read(STUDY / "results" / "triage_results.json"))


def _verif() -> dict:
    return json.loads(_read(STUDY / "results" / "theory_verification.json"))


def _maintex() -> str:
    return _read(STUDY / "paper" / "main.tex")


def _macros() -> dict:
    txt = _read(STUDY / "paper" / "macros.tex")
    return {m.group(1): m.group(2)
            for m in re.finditer(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}", txt)}


# ---------------------------------------------------------------------------
# P1
# ---------------------------------------------------------------------------
def test_p1_identities_and_corner() -> None:
    L, p, beta, c = 100.0, 0.05, 0.5, 6.0
    z = th.p1_z(L, p, beta, c)
    assert z < 1.0
    ts = th.p1_t_star(L, p, beta, c)
    assert ts > 0.0
    # FOC residual zero and cost_star matches C(t*)
    cp = L * p * beta * math.exp(-beta * ts) - c * (1.0 - p) * math.exp(-ts)
    assert abs(cp) < 1e-10
    assert abs(th.p1_cost_star(L, p, beta, c) - th.p1_cost(L, p, beta, c, ts)) < 1e-10
    assert abs(th.p1_nb_unconstrained(L, p, beta, c)
               - (L * p - th.p1_cost(L, p, beta, c, ts))) < 1e-10
    # corner z >= 1
    assert th.p1_t_star(100.0, 0.20, 0.5, 6.0) == 0.0
    assert abs(th.p1_cost_star(100.0, 0.20, 0.5, 6.0) - 6.0 * 0.8) < 1e-12
    # TPR + FNR = 1 and FPR = e^{-t}
    for t in (0.0, 0.5, 2.0):
        assert abs(th.p1_tpr(t, beta) + th.p1_fnr(t, beta) - 1.0) < 1e-15
        assert abs(th.p1_fpr(t) - math.exp(-t)) < 1e-15


def test_p1_hand_example() -> None:
    assert round(th.p1_z(P.L1, P.p1, P.beta1, P.c1), 4) == 0.4386
    assert round(th.p1_t_star(P.L1, P.p1, P.beta1, P.c1), 4) == 1.6484
    assert round(th.p1_t_cap(P.p1, P.kappa1), 4) == 2.0690
    assert round(th.p1_t_opt(P.L1, P.p1, P.beta1, P.c1, P.kappa1), 4) == 2.0690
    assert round(th.p1_cost_star(P.L1, P.p1, P.beta1, P.c1), 4) == 3.9035
    assert round(th.p1_nb(P.L1, P.p1, P.beta1, P.c1, P.kappa1), 4) == 1.0570
    assert round(th.p1_nb_binding(P.L1, P.p1, P.beta1, P.c1, P.kappa1), 4) == 1.0570
    assert round(th.p1_kappa_star(P.L1, P.p1, P.beta1, P.c1), 4) == 0.1827


def test_p1_capacity_boundary_both_sides() -> None:
    L, p, beta, c = 100.0, 0.05, 0.5, 6.0
    ks = th.p1_kappa_star(L, p, beta, c)
    ts = th.p1_t_star(L, p, beta, c)
    assert abs(th.p1_t_cap(p, ks) - ts) < 1e-10
    for eps in (1e-6, 1e-4, 1e-2):
        assert not th.p1_capacity_binds(L, p, beta, c, ks * (1.0 + eps))
        assert th.p1_capacity_binds(L, p, beta, c, ks * (1.0 - eps))
        assert abs(th.p1_t_opt(L, p, beta, c, ks * (1.0 + eps)) - ts) < 1e-12
        assert th.p1_t_opt(L, p, beta, c, ks * (1.0 - eps)) > ts


def test_p1_collapse_boundary_and_nb_continuity() -> None:
    L, p, beta, c = 100.0, 0.05, 0.5, 6.0
    ks = th.p1_kappa_star(L, p, beta, c)
    # binding closed form equals the numeric NB and meets the slack value at kappa_s
    assert abs(th.p1_nb(L, p, beta, c, ks) - th.p1_nb_unconstrained(L, p, beta, c)) < 1e-10
    assert abs(th.p1_nb_binding(L, p, beta, c, 0.5 * ks)
               - th.p1_nb(L, p, beta, c, 0.5 * ks)) < 1e-10
    nb = th.p1_nb(L, p, beta, c, P.kappa1)
    assert th.p1_survives(L, p, beta, c, P.kappa1, nb * 0.999)
    assert not th.p1_survives(L, p, beta, c, P.kappa1, nb * 1.001)


def test_p1_comparative_statics() -> None:
    x0 = [100.0, 0.05, 0.5, 6.0]
    # d t* / dL < 0, dp < 0, dc > 0, d beta < 0 at a point with t* < 1/beta
    def cd(i):
        h = 1e-6 * max(1.0, abs(x0[i]))
        xp, xm = list(x0), list(x0)
        xp[i] += h
        xm[i] -= h
        fp = th.p1_t_star(xp[0], xp[1], xp[2], xp[3])
        fm = th.p1_t_star(xm[0], xm[1], xm[2], xm[3])
        return (fp - fm) / (2 * h)
    assert cd(0) < 0 and cd(1) < 0 and cd(3) > 0 and cd(2) < 0
    # the other side of the beta condition: t* > 1/beta gives d t*/d beta > 0
    xs = [100.0, 0.002, 0.2, 6.0]
    ts = th.p1_t_star(*xs)
    assert ts > 1.0 / 0.2
    h = 1e-6 * 0.2
    d = (th.p1_t_star(100.0, 0.002, 0.2 + h, 6.0)
         - th.p1_t_star(100.0, 0.002, 0.2 - h, 6.0)) / (2 * h)
    assert d > 0.0


# ---------------------------------------------------------------------------
# P2
# ---------------------------------------------------------------------------
def test_p2_gap_and_equal_fnr() -> None:
    beta, delta = P.beta2, P.delta2
    kv = th.p2_kappa_V(beta, delta)
    for t in (0.0, 0.5, 2.0):
        fnr_m = 1.0 - math.exp(-beta * t)
        fnr_v = 1.0 - kv * math.exp(-beta * t)
        assert abs(th.p2_fnr_gap(beta, delta, t) - (fnr_v - fnr_m)) < 1e-14
    assert abs(th.p2_fnr_gap(beta, delta, 0.0) - (1.0 - kv)) < 1e-15
    # equal-FNR offset and floor both sides
    assert abs(th.p2_t_equal_fnr(2.0, 1.5) - 0.5) < 1e-15
    for eps in (1e-6, 1e-4, 1e-2):
        assert th.p2_residual_gap(delta * (1.0 + eps), beta, delta) < 1e-14
        assert th.p2_residual_gap(delta * (1.0 - eps), beta, delta) > 0.0
        assert th.p2_t_equal_fnr(delta * (1.0 - eps), delta) == 0.0


def test_p2_participation_boundary_both_sides() -> None:
    L, pV, beta, c, delta = P.L2, P.pV2, P.beta2, P.c2, P.delta2
    tbe = th.p2_t_be_V(L, pV, beta, c, delta)
    assert tbe > 0.0
    assert abs(th.p2_nb_V(L, pV, beta, c, delta, tbe)) < 1e-10
    for eps in (1e-6, 1e-4, 1e-2):
        assert th.p2_nb_V(L, pV, beta, c, delta, tbe * (1.0 + eps)) > 0.0
        assert th.p2_nb_V(L, pV, beta, c, delta, tbe * (1.0 - eps)) < 0.0
        assert th.p2_participates_V(L, pV, beta, c, delta, tbe * (1.0 + eps))
        assert not th.p2_participates_V(L, pV, beta, c, delta, tbe * (1.0 - eps))


def test_p2_hand_example_and_pooled_optimum() -> None:
    args = (P.L2, P.beta2, P.c2, P.piV2, P.pM2, P.pV2, P.delta2)
    assert round(th.p2_kappa_V(P.beta2, P.delta2), 4) == 0.4724
    assert round(th.p2_t_group(P.L2, P.pM2, P.beta2, P.c2, 1.0), 4) == 1.2625
    assert round(th.p2_t_group(P.L2, P.pV2, P.beta2, P.c2, th.p2_kappa_V(P.beta2, P.delta2)), 4) == 2.7625
    tbar = th.p2_t_bar(*args)
    assert round(tbar, 4) == 1.4856
    assert round(th.p2_fnr_gap(P.beta2, P.delta2, tbar), 4) == 0.2510
    assert round(th.p2_t_be_V(P.L2, P.pV2, P.beta2, P.c2, P.delta2), 4) == 1.3762
    assert round(th.p2_common_cost_star(*args) - th.p2_sep_cost_star(*args), 4) == 0.0711
    # the pooled threshold is a local minimiser of the common cost
    h = 1e-4
    C = lambda t: th.p2_common_cost(P.L2, P.beta2, P.c2, P.piV2, P.pM2, P.pV2, P.delta2, t)
    assert C(tbar) < C(tbar + h) and C(tbar) < C(tbar - h)
    assert abs(C(tbar) - th.p2_common_cost_star(*args)) < 1e-10


def test_p2_participation_collapse_example() -> None:
    # noise 2.5: pooled threshold below break-even -> vulnerable group drops out
    beta, delta = P.beta2, 2.5
    tbar = th.p2_t_bar(P.L2, beta, P.c2, P.piV2, P.pM2, P.pV2, delta)
    tbe = th.p2_t_be_V(P.L2, P.pV2, beta, P.c2, delta)
    assert tbar < tbe
    assert th.p2_nb_V(P.L2, P.pV2, beta, P.c2, delta, tbar) < 0.0
    assert round(tbe, 4) == 2.3762


# ---------------------------------------------------------------------------
# P3
# ---------------------------------------------------------------------------
def test_p3_thresholds_and_examples() -> None:
    th3 = th.p3_thresholds(P.L3, P.cn3, P.sn3, P.cp3, P.sp3, P.cd3)
    assert abs(th3["rho1"] - 26.6666666667) < 1e-8
    assert abs(th3["rho2"] - 80.0) < 1e-9
    assert abs(th3["rho3"] - 160.0) < 1e-9
    assert round(th3["r01"], 4) == 0.1333
    assert round(th3["r12"], 4) == 0.4
    assert round(th3["r23"], 4) == 0.8
    lad = th.p3_ladder(P.L3, P.cn3, P.sn3, P.cp3, P.sp3, P.cd3)
    assert lad["active"] == [0, 1, 2, 3]
    assert round(lad["pop_cost"], 4) == 43.7333
    assert [round(x, 4) for x in lad["shares"]] == [0.1333, 0.2667, 0.4, 0.2]
    assert lad["all_four"]


def test_p3_skip_and_unreachable() -> None:
    # c_p = 48: rho2 > rho3 -> physician skipped
    lad = th.p3_ladder(200.0, 16.0, 0.6, 48.0, 0.9, 56.0)
    assert lad["active"] == [0, 1, 3]
    assert lad["phys_on_envelope"] is False and lad["icer_order_phys"] is False
    # c_d = 40: work-up dominates physician
    lad2 = th.p3_ladder(200.0, 16.0, 0.6, 40.0, 0.9, 40.0)
    assert lad2["active"] == [0, 1, 3]
    # L = 100: r23 > 1, work-up unreachable
    lad3 = th.p3_ladder(100.0, 16.0, 0.6, 40.0, 0.9, 56.0)
    assert 3 not in lad3["active"] and lad3["active"] == [0, 1, 2]
    # L = 50: only auto-pass and nurse review
    lad4 = th.p3_ladder(50.0, 16.0, 0.6, 40.0, 0.9, 56.0)
    assert lad4["active"] == [0, 1]


def test_p3_lower_envelope_matches_bruteforce() -> None:
    for args in ((200.0, 16.0, 0.6, 40.0, 0.9, 56.0),
                 (200.0, 16.0, 0.6, 48.0, 0.9, 56.0),
                 (150.0, 10.0, 0.55, 30.0, 0.85, 42.0)):
        lad = th.p3_ladder(*args)
        cuts, active = lad["cuts"], lad["active"]
        for i in range(1, 200):
            r = i / 200.0
            k = th.p3_band_index(r, cuts)
            chosen = active[k]
            best = min(range(4), key=lambda j: (th.p3_cost_instrument(j, r, *args), j))
            assert (th.p3_cost_instrument(chosen, r, *args)
                    <= th.p3_cost_instrument(best, r, *args) + 1e-9)


def test_p3_icer_boundary_both_sides() -> None:
    # nurse boundary at c_p = c_n s_p / s_n = 24
    L, cn, sn, sp, cd = 200.0, 16.0, 0.6, 0.9, 56.0
    cp_b = cn * sp / sn
    assert abs(cp_b - 24.0) < 1e-12
    for eps in (1e-6, 1e-4, 1e-2):
        assert th.p3_ladder(L, cn, sn, cp_b * (1.0 + eps), sp, cd)["nurse_on_envelope"]
        assert not th.p3_ladder(L, cn, sn, cp_b * (1.0 - eps), sp, cd)["nurse_on_envelope"]
    # physician boundary
    cp_p = (cd * (sp - sn) + cn * (1.0 - sp)) / (1.0 - sn)
    assert abs(cp_p - 46.0) < 1e-9
    for eps in (1e-6, 1e-4, 1e-2):
        assert th.p3_ladder(L, cn, sn, cp_p * (1.0 - eps), sp, cd)["phys_on_envelope"]
        assert not th.p3_ladder(L, cn, sn, cp_p * (1.0 + eps), sp, cd)["phys_on_envelope"]


# ---------------------------------------------------------------------------
# P4
# ---------------------------------------------------------------------------
def test_p4_kkt_conditions_on_results() -> None:
    res = _results()
    for cid, c in res["conditions"].items():
        if c["group"] != "P4":
            continue
        t = c["theory"]
        H = t["H"]
        xs = t["x"]
        mu = t["mu"]
        e = t["e"]
        B = c["hyper"]["B"]
        gamma = c["hyper"]["gamma"]
        assert abs(sum(e) - B) < 1e-8, cid
        act = t["active"]
        for i in range(5):
            if i in act:
                assert e[i] > 0.0 and xs[i] > mu
                assert abs(gamma * H[i] * math.exp(-gamma * e[i]) - mu) < 1e-8
            else:
                assert e[i] == 0.0 and xs[i] <= mu + 1e-12
        assert abs(sum(t["residual_i"]) - t["residual"]) < 1e-8


def test_p4_hand_example_and_benchmarks() -> None:
    args = (P.L4, P.n4, P.p4, P.v4, P.gamma4, P.B4)
    H = th.p4_harm(P.L4, P.n4, P.p4, P.v4)
    assert H == [150.0, 300.0, 750.0, 480.0, 495.0]
    xs = th.p4_x(H, P.gamma4)
    mu = th.p4_mu(xs, P.gamma4, P.B4)
    assert round(mu, 4) == 3.7721
    assert th.p4_active(xs, mu) == [2, 3, 4]
    e = [th.p4_effort(x, mu, P.gamma4) for x in xs]
    assert [round(v, 2) for v in e] == [0.0, 0.0, 68.73, 24.1, 27.18]
    assert round(th.p4_residual(xs, H, mu, P.gamma4), 2) == 1581.63
    req = th.p4_benchmark_equal(H, P.gamma4, P.B4)
    rprio = th.p4_benchmark_priority(H, P.n4, P.gamma4, P.B4)
    rprop = th.p4_benchmark_proportional(H, P.n4, P.gamma4, P.B4)
    assert round(req, 2) == 1710.92 and round(rprio, 2) == 2070.18 and round(rprop, 2) == 1909.37
    rwf = th.p4_residual(xs, H, mu, P.gamma4)
    assert rwf <= req and rwf <= rprio and rwf <= rprop
    # the two relative measures have different bases
    assert abs((req - rwf) / req - 0.0756) < 1e-4
    assert abs((req - rwf) / sum(H) - 0.0594) < 1e-4
    assert abs((req - rwf) / req - (req - rwf) / sum(H)) > 1e-3


def test_p4_homogeneity_and_envelope() -> None:
    H = th.p4_harm(P.L4, P.n4, P.p4, P.v4)
    xs = th.p4_x(H, P.gamma4)
    mu = th.p4_mu(xs, P.gamma4, P.B4)
    H2 = [2.0 * h for h in H]
    x2 = th.p4_x(H2, P.gamma4)
    mu2 = th.p4_mu(x2, P.gamma4, P.B4)
    e1 = [th.p4_effort(x, mu, P.gamma4) for x in xs]
    e2 = [th.p4_effort(x, mu2, P.gamma4) for x in x2]
    assert all(abs(a - b) < 1e-9 for a, b in zip(e1, e2))
    assert abs(th.p4_residual(x2, H2, mu2, P.gamma4)
               - 2.0 * th.p4_residual(xs, H, mu, P.gamma4)) < 1e-9
    h = 1e-4
    def R(b):
        m = th.p4_mu(xs, P.gamma4, b)
        return th.p4_residual(xs, H, m, P.gamma4)
    assert abs((R(P.B4 + h) - R(P.B4 - h)) / (2 * h) + mu) < 1e-4


def test_p4_ratio_leader_last_from_identified_leader() -> None:
    res = _results()
    for cid, c in res["conditions"].items():
        if c["group"] != "P4":
            continue
        t = c["theory"]
        xs = t["x"]
        lead = t["leader"]
        assert lead == max(range(5), key=lambda i: xs[i]), cid
        assert abs(t["ratio_leader_last"] - xs[lead] / xs[-1]) < 1e-12, cid
    # the baseline leader is class 3, not the first position and not the last
    base = res["conditions"]["p4_base"]["theory"]
    assert base["leader"] == 2
    assert abs(base["ratio_leader_last"] - base["x"][0] / base["x"][-1]) > 0.1


def test_p4_active_set_boundary_both_sides() -> None:
    H = th.p4_harm(P.L4, P.n4, P.p4, P.v4)
    xs = th.p4_x(H, P.gamma4)
    # class 5 enters when mu = x_5 = 4.95
    lo, hi = 1.0, 200.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if th.p4_mu(xs, P.gamma4, mid) > xs[4]:
            lo = mid
        else:
            hi = mid
    Bb = 0.5 * (lo + hi)
    assert abs(Bb - 41.5515) < 1e-3
    for eps in (1e-6, 1e-4, 1e-2):
        assert 4 not in th.p4_active(xs, th.p4_mu(xs, P.gamma4, Bb * (1.0 - eps)))
        assert 4 in th.p4_active(xs, th.p4_mu(xs, P.gamma4, Bb * (1.0 + eps)))


# ---------------------------------------------------------------------------
# P5
# ---------------------------------------------------------------------------
def test_p5_bangbang_and_boundary() -> None:
    p, L, W, k = P.p5, P.L5, P.W5, P.k5
    dmax = th.p5_delta_max(p, L, W, k)
    assert round(dmax, 4) == 0.1684
    assert abs(th.p5_benefit(p, L, W, k, dmax)) < 1e-12
    for eps in (1e-6, 1e-4, 1e-2):
        assert th.p5_effective(p, L, W, k, dmax * (1.0 - eps))
        assert not th.p5_effective(p, L, W, k, dmax * (1.0 + eps))
    # full-sensitivity escalation costs (1-p)W delta + k and beats no review below dmax
    delta = 0.12
    J = lambda a: th.p5_cost(p, L, W, k, delta, a)
    assert abs(J(delta) - ((1.0 - p) * W * delta + k)) < 1e-12
    assert J(delta) < p * L
    grid = [i / 200.0 for i in range(201)]
    best = min(grid, key=lambda a: (J(a), a))
    assert abs(best - delta) < 1e-12
    # ROC cap
    assert th.p5_tpr(0.5, 0.2) == 1.0 and abs(th.p5_tpr(0.2, 0.2) - 1.0) < 1e-15


def test_p5_endogenous_q_and_h_col() -> None:
    p, L, W, kappa, h = P.p5, P.L5, P.W5, P.kappa5, P.h5
    qs = th.p5_q_star(p, W, kappa, h)
    assert round(qs, 4) == 3.1676
    assert round(th.p5_h_col(p, L, W, kappa), 4) == 1.2737
    assert round(th.p5_G_at_qstar(p, L, W, kappa, h), 4) == 0.8324
    # q* maximises G
    hh = 1e-5
    d1 = (th.p5_G(p, L, W, kappa, h, qs + hh) - th.p5_G(p, L, W, kappa, h, qs - hh)) / (2 * hh)
    assert abs(d1) < 1e-5
    # G(q*) = 0 at h_col and changes sign across it
    hcol = th.p5_h_col(p, L, W, kappa)
    assert abs(th.p5_G_at_qstar(p, L, W, kappa, hcol)) < 1e-9
    for eps in (1e-6, 1e-4, 1e-2):
        assert th.p5_G_at_qstar(p, L, W, kappa, hcol * (1.0 - eps)) > 0.0
        assert th.p5_G_at_qstar(p, L, W, kappa, hcol * (1.0 + eps)) < 0.0
    # continuity at the boundary and logarithmic divergence as h -> 0
    q_col = th.p5_q_star(p, W, kappa, hcol)
    q_near = th.p5_q_star(p, W, kappa, hcol * (1.0 - 1e-9))
    assert q_col < 30.0 and abs(q_near - q_col) < 1e-4
    assert abs((th.p5_q_star(p, W, kappa, 1e-6) - th.p5_q_star(p, W, kappa, 1e-3))
               - math.log(1000.0) / kappa) < 1e-6


def test_p5_overconfidence_witness() -> None:
    p, L, W, k = P.p5, P.L5, P.W5, P.k5
    dmax_b = th.p5_delta_max_believed(p, L, W, k, P.rho5)
    dmax = th.p5_delta_max(p, L, W, k)
    assert round(dmax_b, 4) == 0.0615 and dmax_b < dmax
    # in the under-review band the true benefit is positive and the believed one negative
    delta_mid = 0.12
    assert th.p5_benefit(p, L, W, k, delta_mid) > 0.0
    believed = P.rho5 * p * L - (1.0 - P.rho5 * p) * W * delta_mid - k
    assert believed < 0.0
    # overconfident escalation: claim 0.10 < dmax <= true 0.25
    b_over = th.p5_overconfident_benefit(p, L, W, k, P.delta_claim5, P.delta_true5)
    assert round(b_over, 4) == -1.375
    assert abs(th.p5_overconfident_cost(p, L, W, k, P.delta_claim5, P.delta_true5)
               - 6.375) < 1e-12
    assert abs(th.p5_tpr(P.delta_claim5, P.delta_true5) - 0.4) < 1e-15


# ---------------------------------------------------------------------------
# registry, seeds, parts, provenance
# ---------------------------------------------------------------------------
def test_registry_condition_counts() -> None:
    conds = ex.build_conditions()
    assert len(conds) == 108
    groups = [c["group"] for c in conds]
    assert groups.count("P1") == 22 and groups.count("P2") == 20
    assert groups.count("P3") == 22 and groups.count("P4") == 23
    assert groups.count("P5") == 21
    assert len({c["id"] for c in conds}) == 108
    assert ex.N_SEEDS == 30 and ex.SEED_STRIDE == 1000


def test_seed_windows_disjoint() -> None:
    conds = ex.build_conditions()
    windows = sorted((c["seed"], c["seed"] + ex.N_SEEDS - 1) for c in conds)
    for (a0, a1), (b0, b1) in zip(windows, windows[1:]):
        assert a1 < b0
    assert all(c["seed"] % ex.SEED_STRIDE == ex.SEED_BASE % ex.SEED_STRIDE
               for c in conds)
    assert ex.SEED_STRIDE > ex.N_SEEDS


def test_results_schema_and_seed_counts() -> None:
    res = _results()
    assert res["meta"]["study"] == "S26"
    assert res["meta"]["n_conditions"] == 108
    assert res["meta"]["n_seeds"] == 30
    assert res["meta"]["seed_stride"] == 1000
    for cid, c in res["conditions"].items():
        for key, block in c["meas"].items():
            assert len(block["seed"]) == 30, (cid, key)
            assert block["lo"] <= block["mean"] + 1e-12 or abs(block["lo"] - block["mean"]) < 1e-9


def test_parts_match_registry_and_provenance() -> None:
    conds = ex.build_conditions()
    ids = {c["id"] for c in conds}
    part_files = {p.stem for p in (STUDY / "results" / "parts").glob("*.json")}
    assert part_files == ids
    assert ex.provenance_problems() == []


def test_code_hash_matches_results_and_parts() -> None:
    res = _results()
    assert res["meta"]["code_sha256"] == ex.code_sha256()
    c = ex.build_conditions()[0]
    part = json.loads(_read(STUDY / "results" / "parts" / (c["id"] + ".json")))
    assert part["provenance"]["code_sha256"] == ex.code_sha256()
    assert part["provenance"]["code_sha256"] == res["meta"]["code_sha256"]


def test_simulation_determinism_and_agreement() -> None:
    # same seed -> identical simulator output
    a = en.run_alert(100.0, 0.05, 0.5, 6.0, 2.069, 12345, m=50000)
    b = en.run_alert(100.0, 0.05, 0.5, 6.0, 2.069, 12345, m=50000)
    assert a == b
    g1 = ek.run_two_group(0.06, 0.06, 0.2, 0.5, 100.0, 6.0, 1.5, 1.4856, 77, m=50000)
    g2 = ek.run_two_group(0.06, 0.06, 0.2, 0.5, 100.0, 6.0, 1.5, 1.4856, 77, m=50000)
    assert g1 == g2
    # one seed of the baseline alert simulation is within 3 SE of the closed form
    th_c = th.p1_cost_opt(P.L1, P.p1, P.beta1, P.c1, P.kappa1)
    assert abs(a["cost"] - th_c) < 0.05


def test_verification_record_has_no_wall_clock_fields() -> None:
    rec = _verif()
    assert rec["verdict"] == "PASS" and rec["n_fail"] == 0
    assert rec["n_checks"] == sum(g["checks"] for g in rec["groups"].values())
    assert len(rec["groups"]) == 11

    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                assert "second" not in k.lower() and "time" not in k.lower(), k
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(rec)


# ---------------------------------------------------------------------------
# number pipeline
# ---------------------------------------------------------------------------
def test_macro_claims_resolve_to_macros_tex() -> None:
    res = _results()
    verif = _verif()
    bib = json.loads(_read(STUDY / "results" / "bib_verification.json"))
    claims = json.loads(_read(STUDY / "results" / "macro_claims.json"))
    mac = _macros()
    assert len(claims) == len(mac)
    for name, spec, fmt in claims:
        val = bt.resolve_key(res, verif, bib, spec)
        assert mac[name] == bt.fmt_val(val, fmt), name


def test_macros_all_used_and_no_undefined() -> None:
    mac = _macros()
    tex = bt.tex_sources()
    used = set(re.findall(r"\\([A-Za-z]+)", tex))
    unused = sorted(k for k in mac if k not in used)
    assert unused == []
    assert sorted(k for k in used if k.startswith("Cl") and k not in mac) == []


def test_macro_bound_to_table_row() -> None:
    # ClMu equals the baseline row of the generated P4 table and the results JSON
    res = _results()
    row = res["conditions"]["p4_base"]["theory"]
    assert _macros()["ClMu"] == "%.4f" % row["mu"]
    tab = _read(STUDY / "paper" / "tables" / "tab_p4_review.tex")
    base_line = [ln for ln in tab.splitlines() if ln.startswith("base &")][0]
    assert ("%.4f" % row["mu"]) in base_line
    # ClTauOpt equals the p1_base row of the P1 table
    t1 = res["conditions"]["p1_base"]["theory"]
    assert _macros()["ClTauOpt"] == "%.4f" % t1["t_opt"]
    tab1 = _read(STUDY / "paper" / "tables" / "tab_p1_alert.tex")
    assert ("%.4f" % t1["t_opt"]) in [ln for ln in tab1.splitlines() if ln.startswith("base &")][0]


def test_formula_claims_pass() -> None:
    st = fc.status(_maintex())
    assert st["n_claims"] == 23
    assert st["n_fail"] == 0, st["fails"]


def test_prose_pins_with_negative_controls() -> None:
    tex = _maintex()
    norm = _norm_ws(tex)
    pins = [
        ("The threshold falls as prevalence or harm rises", "falls", "rises"),
        ("and the physician instrument is skipped", "skipped", "kept"),
        ("the alert is switched off", "switched off", "kept on"),
        ("participation collapses", "collapses", "survives"),
        ("$t_M<\\Delta$, leaving", "<", ">"),
    ]
    for phrase, old, new in pins:
        assert norm.count(phrase) == 1, phrase
        mutated = norm.replace(phrase, phrase.replace(old, new))
        assert mutated.count(phrase) == 0
        assert mutated.count(phrase.replace(old, new)) == 1


def test_inequality_pins_with_negative_controls() -> None:
    tex = _maintex()
    norm = _norm_ws(tex)
    pins = [
        ("if and only if $\\delta<\\delta_{\\max}(k)$", "<", ">"),
        ("$r_{01}<r_{12}$", "<", ">"),
        ("the physician instrument if and only if $\\max\\{r_{12},r_{02},0\\}<\\min\\{r_{23},1\\}$",
         "<", ">"),
        ("the nurse instrument is on the lower envelope if and only if $\\max\\{r_{01},0\\}<\\min\\{r_{12},r_{13},1\\}$",
         "<", ">"),
        ("$\\delta<\\delta_{\\max}=\\ClDMax$", "<", ">"),
        ("survives if and only if $\\phi<\\mathrm{NB}(\\kappa)$", "<", ">"),
        # Round 2 R2-N1: the equivalence brackets of P3(b), the abstract ICER order and
        # the sentence that ICER order alone is not sufficient.
        ("(equivalently $c_n/s_n<c_p/s_p$, $c_d>\\rho_1$ and $r_{01}<1$)", ">", "<"),
        ("(equivalently $\\rho_2<\\rho_3$, $c_p/s_p<c_d$ and $\\max\\{r_{12},r_{02}\\}<1$)", "<", ">"),
        ("$\\rho_1<\\rho_2<\\rho_3$ are ordered and the outer instruments", "<", ">"),
        ("the ICER order $\\rho_1<\\rho_2<\\rho_3$ alone is not sufficient", "<", ">"),
    ]
    for phrase, old, new in pins:
        assert norm.count(phrase) == 1, phrase
        mutated = norm.replace(phrase, phrase.replace(old, new))
        assert mutated.count(phrase) == 0
        assert mutated.count(phrase.replace(old, new)) == 1


def test_derived_role_index_and_measure_bases() -> None:
    res = _results()
    base = res["conditions"]["p4_base"]["theory"]
    assert base["red_vs_equal"] != base["gain_vs_equal_base"]
    assert base["red_vs_equal"] > base["gain_vs_equal_base"]
    # red_vs_equal and gain_vs_equal_base are linked by the two bases
    assert abs(base["red_vs_equal"] * base["R_eq"]
               - base["gain_vs_equal_base"] * base["H_total"]) < 1e-9


def test_static_pregate_G1_G2_G3_G4_clean() -> None:
    gates = cn.static_pregate()
    assert gates["G1_vacuous_tests"] == []
    assert gates["G2_manuscript_vs_index"] == []
    assert gates["G3_figures"] == []
    assert gates["G4_privacy_paths"] == []


def test_zip_identity_if_present() -> None:
    zpath = STUDY / "clinical_triage_package.zip"
    if zpath.exists():
        assert cn.check_zip() == []


def test_status_block_is_sliced_and_pinned() -> None:
    kr = _read(STUDY / "manuscript_kr.md")
    top = kr.split("\n## ", 1)[0]
    required = ["Round 2", "9.0/10", "공개 가능", "치명 0", "중대 0", "7.0/10", "R2-N1",
                "3차 재감사", "인간 동료심사", "실제 임상", "LLM"]
    for phrase in required:
        assert phrase in top, phrase
    token = "7.0/10"
    mutated_top = top.replace(token, "8.0/10", 1)
    assert token not in mutated_top
    # negative control: the whole-document search still finds the phrase elsewhere
    assert token in (mutated_top + kr[len(top):])
    assert mutated_top != top


# ---------------------------------------------------------------------------
# Round-1 audit fixes: M1-M4, m1-m11 regression and pin tests
# ---------------------------------------------------------------------------
def _bibjson() -> dict:
    return json.loads(_read(STUDY / "results" / "bib_verification.json"))


def test_p3_envelope_counterexamples_and_boundaries() -> None:
    # Audit M2: the old "if and only if ICER order" claim has two counterexamples.
    ce_nurse = (200.0, 16.0, 0.6, 40.0, 0.9, 20.0)
    t3, lad, ec = th.p3_thresholds(*ce_nurse), th.p3_ladder(*ce_nurse), th.p3_envelope_conditions(*ce_nurse)
    # the old hypothesis holds: c_n/s_n < c_p/s_p and r01 < r12 (rho1 < rho2)
    assert t3["rho1"] < t3["rho2"] and t3["r01"] < t3["r12"]
    assert ec["nurse_on_envelope"] is False and 1 not in lad["active"]
    assert lad["active"] == [0, 3]
    assert abs(ec["r13"] - 0.05) < 1e-12 and ec["r13"] < ec["r01"]
    assert lad["icer_order_nurse"] is True and lad["nurse_on_envelope"] is False
    # both sides of the binding outer condition c_d = rho_1
    cd_b = ce_nurse[1] / ce_nurse[2]
    for eps in (1e-6, 1e-4, 1e-2):
        up = ce_nurse[:5] + (cd_b * (1.0 + eps),)
        dn = ce_nurse[:5] + (cd_b * (1.0 - eps),)
        assert th.p3_ladder(*up)["nurse_on_envelope"] and 1 in th.p3_ladder(*up)["active"]
        assert not th.p3_ladder(*dn)["nurse_on_envelope"] and 1 not in th.p3_ladder(*dn)["active"]
    ce2 = (200.0, 60.0, 0.6, 50.0, 0.9, 52.0)
    t3b, ladb, ecb = th.p3_thresholds(*ce2), th.p3_ladder(*ce2), th.p3_envelope_conditions(*ce2)
    assert t3b["rho2"] < t3b["rho3"] and t3b["r12"] < t3b["r23"]
    assert ecb["phys_on_envelope"] is False and 2 not in ladb["active"]
    assert ladb["active"] == [0, 3]
    assert ecb["r02"] > ecb["r23"] and abs(ecb["r02"] - 50.0 / (0.9 * 200.0)) < 1e-12
    cd_b2 = ce2[3] / ce2[4]
    for eps in (1e-6, 1e-4, 1e-2):
        up = ce2[:5] + (cd_b2 * (1.0 + eps),)
        dn = ce2[:5] + (cd_b2 * (1.0 - eps),)
        assert 2 in th.p3_ladder(*up)["active"]
        assert not th.p3_envelope_conditions(*dn)["phys_on_envelope"]
        assert 2 not in th.p3_ladder(*dn)["active"]


def test_p3_envelope_conditions_match_all_results() -> None:
    res = _results()
    seen = 0
    for cid, c in res["conditions"].items():
        if c["group"] != "P3":
            continue
        seen += 1
        t = c["theory"]
        # the cyclic old flags are gone; ICER order and envelope membership are separate
        assert "nurse_active" not in t and "phys_active" not in t
        for key in ("nurse_on_envelope", "phys_on_envelope", "icer_order_nurse",
                    "icer_order_phys", "r02", "r13"):
            assert key in t, (cid, key)
        active = t["active"]
        assert (t["nurse_on_envelope"] >= 0.5) == (1 in active), cid
        assert (t["phys_on_envelope"] >= 0.5) == (2 in active), cid
        # max-min condition recomputed from the stored thresholds
        nurse_cond = max(t["r01"], 0.0) < min(t["r12"], t["r13"], 1.0)
        phys_cond = max(t["r12"], t["r02"], 0.0) < min(t["r23"], 1.0)
        assert (t["nurse_on_envelope"] >= 0.5) == nurse_cond, cid
        assert (t["phys_on_envelope"] >= 0.5) == phys_cond, cid
        # ICER-order flags follow the ordering only
        assert (t["icer_order_nurse"] >= 0.5) == (t["rho1"] < t["rho2"]), cid
        assert (t["icer_order_phys"] >= 0.5) == (t["rho2"] < t["rho3"]), cid
    assert seen == 22


def _parse_p3d_signs(text: str) -> dict:
    norm = _norm_ws(text)
    pat = (r"\$r_\{01\}\$ falls in (.*?) and rises in (.*?); "
           r"\$r_\{12\}\$ falls in (.*?) and rises in (.*?); "
           r"\$r_\{23\}\$ falls in (.*?) and rises in (.*?)\.")
    m = re.search(pat, norm)
    assert m, "P3(d) sentence not found"
    names = {"L": "L", "c_n": "cn", "s_n": "sn", "c_p": "cp", "s_p": "sp", "c_d": "cd"}

    def syms(clause: str):
        out = []
        for part in re.split(r",| and ", clause):
            part = part.strip().strip("$")
            assert part in names, part
            out.append(names[part])
        return out

    out = {}
    for i, key in enumerate(("r01", "r12", "r23")):
        falls = syms(m.group(1 + 2 * i))
        rises = syms(m.group(2 + 2 * i))
        assert not set(falls) & set(rises), key
        out[key] = {v: -1 for v in falls}
        out[key].update({v: 1 for v in rises})
    return out


def test_p3d_printed_signs_match_finite_differences() -> None:
    # Audit M1: parse the proposition P3(d) sentence and compare every sign with a
    # central finite difference of theory.p3_thresholds.
    tex = _maintex()
    printed = _parse_p3d_signs(tex)
    x0 = [200.0, 16.0, 0.6, 40.0, 0.9, 56.0]

    def fd(fn, vec, i):
        h = 1e-6 * max(1.0, abs(vec[i]))
        vp, vm = list(vec), list(vec)
        vp[i] += h
        vm[i] -= h
        return (fn(vp) - fn(vm)) / (2.0 * h)

    specs = {
        "r01": (lambda x: th.p3_thresholds(x[0], x[1], x[2], 40.0, 0.9, 56.0)["r01"],
                [200.0, 16.0, 0.6], {"L": 0, "cn": 1, "sn": 2}),
        "r12": (lambda x: th.p3_thresholds(x[0], x[1], x[2], x[3], x[4], 56.0)["r12"],
                [200.0, 16.0, 0.6, 40.0, 0.9],
                {"L": 0, "cn": 1, "sn": 2, "cp": 3, "sp": 4}),
        "r23": (lambda x: th.p3_thresholds(x[0], 16.0, 0.6, x[1], x[2], x[3])["r23"],
                [200.0, 40.0, 0.9, 56.0], {"L": 0, "cp": 1, "sp": 2, "cd": 3}),
    }
    for key, (fn, vec, idx) in specs.items():
        assert set(printed[key]) == set(idx), (key, printed[key])
        for name, i in idx.items():
            d = fd(fn, vec, i)
            assert (1 if d > 0 else -1) == printed[key][name], (key, name, d, printed[key][name])
    # negative control: the Round-1 mis-statement (c_n listed as rising in r12) fails
    old_phrase = "$r_{12}$ falls in $L$ and $s_p$ and rises in $c_n$ and $s_n$"
    new_phrase = "$r_{12}$ falls in $L$, $c_n$ and $s_p$ and rises in $c_p$ and $s_n$"
    assert _norm_ws(tex).count(new_phrase) == 1
    assert old_phrase not in _norm_ws(tex)
    mutated = _norm_ws(tex).replace(new_phrase, old_phrase)
    bad = _parse_p3d_signs(mutated)
    assert bad["r12"].get("cn") == 1 and bad["r12"].get("cp") is None
    assert bad["r12"]["cn"] != printed["r12"]["cn"]


def _parse_symbol_clause(clause: str, names: dict) -> list:
    out = []
    for part in re.split(r",| and ", clause):
        part = part.strip().strip("$")
        assert part in names, part
        out.append(names[part])
    return out


def _sgn(x: float) -> int:
    return 1 if x > 0 else -1


def _fd(fn, vec: list, i: int) -> float:
    h = 1e-6 * max(1.0, abs(vec[i]))
    vp, vm = list(vec), list(vec)
    vp[i] += h
    vm[i] -= h
    return (fn(vp) - fn(vm)) / (2.0 * h)


def _parse_p1d_signs(text: str) -> dict:
    norm = _norm_ws(text)
    pat = (r"In the interior regime \$t\^\{\\star\}\$ decreases in (.*?), increases in (.*?), "
           r"and its derivative in \$\\beta\$ has the sign of \$t\^\{\\star\}-1/\\beta\$")
    m = re.search(pat, norm)
    assert m, "P1(d) sentence not found"
    names = {"p": "p", "L": "L", "c": "c"}
    falls = _parse_symbol_clause(m.group(1), names)
    rises = _parse_symbol_clause(m.group(2), names)
    assert not set(falls) & set(rises)
    out = {v: -1 for v in falls}
    out.update({v: 1 for v in rises})
    return out


def _parse_p2e_signs(text: str) -> dict:
    norm = _norm_ws(text)
    pat = (r"\$t_g\^\{\\star\}\$ falls in (.*?), rises in (.*?), and its derivative in \$\\beta\$ "
           r"has the sign of \$t_g\^\{\\star\}-1/\\beta\$ for the majority and of "
           r"\$t_V\^\{\\star\}\+\\Delta-1/\\beta\$ for the vulnerable group; "
           r"\$t_V\^\{\\star\}\$ and \$t_\{\{\\rm be\},V\}\$ rise in \$\\Delta\$\.")
    m = re.search(pat, norm)
    assert m, "P2(e) sentence not found"
    names = {"L": "L", "p_g": "p_g", "c": "c"}
    falls = _parse_symbol_clause(m.group(1), names)
    rises = _parse_symbol_clause(m.group(2), names)
    assert not set(falls) & set(rises)
    out = {v: -1 for v in falls}
    out.update({v: 1 for v in rises})
    return out


def _parse_p5d_signs(text: str) -> dict:
    norm = _norm_ws(text)
    pat = (r"\$\\delta_\{\\max\}\$ rises in (.*?) and falls in (.*?); \$q\^\{\\star\}\$ falls in (.*?) "
           r"and rises in (.*?); its derivative in \$\\kappa\$ has the sign of \$1-\\ln y\$; "
           r"\$h_\{\\rm col\}\$ rises in (.*?) and falls in (.*?)\.")
    m = re.search(pat, norm)
    assert m, "P5(d) sentence not found"
    names = {"p": "p", "L": "L", "W": "W", "k": "k", "h": "h", "\\kappa": "kappa"}
    dmax = {v: 1 for v in _parse_symbol_clause(m.group(1), names)}
    dmax.update({v: -1 for v in _parse_symbol_clause(m.group(2), names)})
    qstar = {v: -1 for v in _parse_symbol_clause(m.group(3), names)}
    qstar.update({v: 1 for v in _parse_symbol_clause(m.group(4), names)})
    hcol = {v: 1 for v in _parse_symbol_clause(m.group(5), names)}
    hcol.update({v: -1 for v in _parse_symbol_clause(m.group(6), names)})
    return {"delta_max": dmax, "q_star": qstar, "h_col": hcol}


def test_p1_p2_p5_direction_sentences_match_finite_differences() -> None:
    # Audit R2-N1: the direction phrases of P1(d), P2(e) and P5(d) are parsed back and
    # compared with central finite differences of the closed forms, as for P3(d).
    tex = _maintex()
    norm = _norm_ws(tex)
    # --- P1(d): t* decreases in p and L, increases in c; beta sign = t* - 1/beta
    p1 = _parse_p1d_signs(tex)
    x1 = [P.L1, P.p1, P.beta1, P.c1]
    f1 = lambda v: th.p1_t_star(*v)                                  # noqa: E731
    for name, i in {"L": 0, "p": 1, "c": 3}.items():
        assert _sgn(_fd(f1, x1, i)) == p1[name], name
    for beta, want in ((0.5, -1), (0.85, 1)):
        xx = [P.L1, P.p1, beta, P.c1]
        ts = th.p1_t_star(*xx)
        assert _sgn(_fd(f1, xx, 2)) == _sgn(ts - 1.0 / beta) == want, beta
    phrase = "decreases in $p$ and $L$, increases in $c$"
    assert norm.count(phrase) == 1
    bad = _parse_p1d_signs(norm.replace(phrase, "decreases in $c$, increases in $p$ and $L$", 1))
    assert bad["p"] == 1 and bad["L"] == 1 and bad["c"] == -1
    # --- P2(e): t_g* falls in L and p_g, rises in c; beta signs; tV and t_be rise in Delta
    p2 = _parse_p2e_signs(tex)
    L2, pM, pV, beta2, c2, delta2 = P.L2, P.pM2, P.pV2, P.beta2, P.c2, P.delta2
    tM = lambda v: th.p2_t_group(v[0], v[1], v[2], v[3], 1.0)                       # noqa: E731
    tV = lambda v: th.p2_t_group(v[0], v[1], v[2], v[3], th.p2_kappa_V(v[2], delta2))  # noqa: E731
    for name, i in {"L": 0, "c": 3}.items():
        assert _sgn(_fd(tM, [L2, pM, beta2, c2], i)) == p2[name], name
        assert _sgn(_fd(tV, [L2, pV, beta2, c2], i)) == p2[name], name
    assert _sgn(_fd(tM, [L2, pM, beta2, c2], 1)) == p2["p_g"]
    assert _sgn(_fd(tV, [L2, pV, beta2, c2], 1)) == p2["p_g"]
    tM0 = th.p2_t_group(L2, pM, beta2, c2, 1.0)
    tV0 = th.p2_t_group(L2, pV, beta2, c2, th.p2_kappa_V(beta2, delta2))
    assert _sgn(_fd(tM, [L2, pM, beta2, c2], 2)) == _sgn(tM0 - 1.0 / beta2) == -1
    assert _sgn(_fd(tV, [L2, pV, beta2, c2], 2)) == _sgn(tV0 + delta2 - 1.0 / beta2) == 1
    assert _sgn(_fd(lambda v: th.p2_t_group(L2, pV, beta2, c2, th.p2_kappa_V(beta2, v[0])),
                    [delta2], 0)) == 1
    assert _sgn(_fd(lambda v: th.p2_t_be_V(L2, pV, beta2, c2, v[0]), [delta2], 0)) == 1
    phrase2 = "falls in $L$ and $p_g$, rises in $c$"
    assert norm.count(phrase2) == 1
    bad2 = _parse_p2e_signs(norm.replace(phrase2, "falls in $c$, rises in $L$ and $p_g$", 1))
    assert bad2["L"] == 1 and bad2["p_g"] == 1 and bad2["c"] == -1
    # --- P5(d): delta_max, q*, h_col signs; kappa sign = sign(1 - ln y)
    p5 = _parse_p5d_signs(tex)
    dmax = lambda v: th.p5_delta_max(*v)                             # noqa: E731
    for name, i in {"p": 0, "L": 1, "W": 2, "k": 3}.items():
        assert _sgn(_fd(dmax, [P.p5, P.L5, P.W5, P.k5], i)) == p5["delta_max"][name], name
    qstar = lambda v: th.p5_q_star(*v)                               # noqa: E731
    for name, i in {"p": 0, "W": 1, "h": 3}.items():
        assert _sgn(_fd(qstar, [P.p5, P.W5, P.kappa5, P.h5], i)) == p5["q_star"][name], name
    for h, want in ((P.h5, -1), (20.0, 1)):
        xx = [P.p5, P.W5, P.kappa5, h]
        y = P.kappa5 * (1.0 - P.p5) * P.W5 / h
        assert _sgn(_fd(qstar, xx, 2)) == _sgn(1.0 - math.log(y)) == want, h
    hcol = lambda v: th.p5_h_col(*v)                                 # noqa: E731
    for name, i in {"p": 0, "L": 1, "W": 2, "kappa": 3}.items():
        assert _sgn(_fd(hcol, [P.p5, P.L5, P.W5, P.kappa5], i)) == p5["h_col"][name], name
    phrase5 = "$q^{\\star}$ falls in $p$ and $h$ and rises in $W$"
    assert norm.count(phrase5) == 1
    bad5 = _parse_p5d_signs(norm.replace(phrase5, "$q^{\\star}$ falls in $W$ and rises in $p$ and $h$", 1))
    assert bad5["q_star"]["p"] == 1 and bad5["q_star"]["h"] == 1 and bad5["q_star"]["W"] == -1


def test_abstract_audit_status_phrase_pinned() -> None:
    # Audit R2-N1/R2-N3: the abstract and limitations audit-status sentences are pinned
    # as unique literals, with a mutation negative control (R2-N3 N13: "has been passed").
    norm = _norm_ws(_maintex())
    abstract_phrase = ("a second-round independent re-audit scored the revised package $9.0/10$ "
                       "(publishable; no critical or major defects); the three minor items of the "
                       "re-audit (R2-N1 to R2-N3) are closed in this closing revision.")
    assert norm.count(abstract_phrase) == 1
    assert "a second-round re-audit is awaited" not in norm
    assert "awaits a second-round re-audit" not in norm
    mut = norm.replace("scored the revised package $9.0/10$ (publishable; no critical or major defects)",
                       "has been passed", 1)
    assert mut.count(abstract_phrase) == 0 and "has been passed" in mut
    lim = ("a second-round independent re-audit ($9.0/10$, publishable); the three minor items of "
           "the re-audit are closed in this closing revision.")
    assert norm.count(lim) == 1
    assert norm.count("A third-round re-audit of the closing revision, human peer review and real clinical validation have not been performed.") == 1


def test_theory_docstring_spread_terminology() -> None:
    # Audit R2-N2: m4 terminology fix also in the two theory.py docstings; the AST
    # normalized code hash stays unchanged (docstrings are stripped).
    src = _read(SRC / "theory.py")
    assert "minimum separation" not in src.lower()
    assert src.lower().count("largest admissible evidence spread") >= 2
    meta = _results()["meta"]
    assert ex.code_sha256() == meta["code_sha256"]


def test_p1_p020_corner_sentence_and_example_bindings() -> None:
    # Audit M3: t* = 0 at p = 0.20 (the old sentence wired ClTauPtwenty into t*).
    res = _results()
    t = res["conditions"]["p1_p020"]["theory"]
    assert t["z"] > 1.0 and t["t_star"] == 0.0 and round(t["t_opt"], 4) == 1.8971
    mac = _macros()
    assert mac["ClZedPtwenty"] == "%.4f" % t["z"]
    assert mac["ClTauPtwenty"] == "%.4f" % t["t_opt"]
    norm = _norm_ws(_maintex())
    good = "at $p=0.20$ we have $z=\\ClZedPtwenty>1$ and the corner $t^{\\star}=0$ (alert all)"
    assert norm.count(good) == 1
    assert "the corner $t^{\\star}=\\ClTauPtwenty$ (alert all)" not in norm
    # example macros are bound to t_star / t_opt of their own condition
    for mname, cid, field in (("ClTauPtwo", "p1_p002", "t_star"),
                              ("ClTauPten", "p1_p010", "t_star"),
                              ("ClTauPtwenty", "p1_p020", "t_opt"),
                              ("ClTauLthreehundred", "p1_L300", "t_opt"),
                              ("ClTauPhiOneOneZero", "p1_phi110", "t_opt")):
        assert mac[mname] == "%.4f" % res["conditions"][cid]["theory"][field], mname
    # negative control: wiring ClTauPtwenty to t_star would give 0.0000, not 1.8971
    assert "%.4f" % t["t_star"] != mac["ClTauPtwenty"]


def test_p2_L200_corner_sentence_matches_results() -> None:
    # Audit M4: at L = 200 only the majority corner binds.
    res = _results()
    c = res["conditions"]["p2_L200"]
    t = c["theory"]
    assert t["zM"] > 1.0 and t["zV"] < 1.0 and t["z_bar"] < 1.0
    assert t["tM"] == 0.0 and t["tV"] > 0.0 and t["t_bar"] > 0.0
    assert round(t["tV"], 4) == 1.3762 and round(t["t_bar"], 4) == 0.0993
    mac = _macros()
    assert mac["ClTMLtwohundred"] == "%.4f" % t["tM"]
    assert mac["ClTVLtwohundred"] == "%.4f" % t["tV"]
    assert mac["ClTBarLtwohundred"] == "%.4f" % t["t_bar"]
    norm = _norm_ws(_maintex())
    assert "both groups' corners bind" not in norm
    assert norm.count("only the majority corner") == 1


def test_macro_binding_pin_and_negative_control() -> None:
    # Audit m11 layer 13r: every macro is pinned to its condition field / derived source.
    res, verif, bib = _results(), _verif(), _bibjson()
    bc = json.loads(_read(STUDY / "results" / "bib_verification.json"))
    claims = json.loads(_read(STUDY / "results" / "macro_claims.json"))
    mac = _macros()
    assert cn.check_macro_bindings(res, verif, bib, mac, claims) == []
    pin = json.loads(_read(STUDY / "tests" / "pins" / "macro_bindings.json"))
    assert set(pin) == set(mac) and len(pin) == len(mac)
    assert pin["ClTauStar"] == {"source": "cond", "cond": "p1_base", "field": "t_star", "fmt": "f4"}
    assert pin["ClTauOpt"] == {"source": "cond", "cond": "p1_base", "field": "t_opt", "fmt": "f4"}
    assert pin["ClRedEq"] == {"source": "cond", "cond": "p4_base", "field": "red_vs_equal", "fmt": "f4"}
    assert pin["ClGainEqBase"] == {"source": "cond", "cond": "p4_base",
                                   "field": "gain_vs_equal_base", "fmt": "f4"}
    # negative control (re-wiring ClTauStar -> TauOpt, the undetected 13r mutation)
    bad = dict(mac)
    bad["ClTauStar"] = mac["ClTauOpt"]
    assert cn.check_macro_bindings(res, verif, bib, bad, claims) != []
    # negative control (RedEq denominator R_eq -> H_tot, the undetected 14r mutation)
    bad2 = dict(mac)
    bad2["ClRedEq"] = mac["ClGainEqBase"]
    assert cn.check_macro_bindings(res, verif, bib, bad2, claims) != []


def test_macro_pinned_to_table_rows() -> None:
    res = _results()
    mac = _macros()
    pin = json.loads(_read(STUDY / "tests" / "pins" / "macro_bindings.json"))
    tabfields = {
        "P1": {"z", "t_star", "t_opt", "cost_opt", "nb", "binds", "survives"},
        "P2": {"tM", "tV", "t_bar", "gap_bar", "sep_cost", "common_cost", "t_be_V",
               "participates_bar"},
        "P3": {"r01", "r12", "r23", "pop_cost"},
        "P4": {"mu", "n_active", "residual", "red_vs_equal"},
        "P5": {"delta_max", "effective_true", "survives", "q_star", "G_star", "h_col",
               "cost_policy"},
    }
    files = {"P1": "tab_p1_alert.tex", "P2": "tab_p2_equity.tex", "P3": "tab_p3_ladder.tex",
             "P4": "tab_p4_review.tex", "P5": "tab_p5_rereview.tex"}
    tabs = {k: _read(STUDY / "paper" / "tables" / f).splitlines() for k, f in files.items()}
    n_checked = 0
    for name, e in pin.items():
        if e["source"] != "cond":
            continue
        grp = res["conditions"][e["cond"]]["group"]
        if e["field"] not in tabfields[grp]:
            continue
        n_checked += 1
        label = re.sub(r"[^A-Za-z0-9 ]", " ", e["cond"].split("_", 1)[1].replace("_", " "))
        rows = [ln for ln in tabs[grp] if ln.startswith(label + " &")]
        assert rows and mac[name] in rows[0], (name, e)
    assert n_checked >= 180


def test_derived_only_macros_independently_pinned() -> None:
    # Audit R2-N3(a): derived-only macros (no condition field behind them) used to be
    # checked only against build_tables.derived() itself (a self-referential pin).
    # Each is recomputed here from the results records with plain arithmetic.
    res = _results()
    verif = _verif()
    mac = _macros()
    c = res["conditions"]
    # P2: t_M* - Delta
    t2 = c["p2_base"]
    assert mac["ClTMDiffDelta"] == "%.4f" % (t2["theory"]["tM"] - t2["hyper"]["delta"])
    # P5: boundary q* = ln(y2)/kappa and overconfidence loss
    t5 = c["p5_base"]
    assert mac["ClQStarCol"] == "%.4f" % (math.log(t5["theory"]["y2"]) / t5["hyper"]["kappa"])
    assert mac["ClOverconfLoss"] == "%.4f" % (-c["p5_overclaim"]["theory"]["overconf_benefit"])
    # P3: outer-instrument boundaries from the baseline parameters
    h3 = c["p3_base"]["hyper"]
    assert mac["ClCpNurseBound"] == "%d" % round(h3["cn"] * h3["sp"] / h3["sn"])
    assert mac["ClCpPhysBound"] == "%d" % round(
        (h3["cd"] * (h3["sp"] - h3["sn"]) + h3["cn"] * (1.0 - h3["sp"])) / (1.0 - h3["sn"]))
    # P4: harm components and the 1-based leader of three conditions
    h4 = c["p4_base"]["hyper"]
    for idx, name in enumerate(("One", "Two", "Three", "Four", "Five")):
        want = h4["L"] * h4["n"][idx] * h4["p"][idx] * h4["v"][idx]
        assert mac["ClHarm" + name] == "%d" % round(want), name
    assert mac["ClLeader"] == "%d" % (c["p4_base"]["theory"]["leader"] + 1)
    assert mac["ClLeaderFlatn"] == "%d" % (c["p4_flatn"]["theory"]["leader"] + 1)
    assert mac["ClLeaderMixB"] == "%d" % (c["p4_mixB"]["theory"]["leader"] + 1)
    # P1: rates at the unconstrained threshold from t* and beta
    t1, h1 = c["p1_base"]["theory"], c["p1_base"]["hyper"]
    tpr = math.exp(-h1["beta"] * t1["t_star"])
    assert mac["ClTPRStar"] == "%.4f" % tpr
    assert mac["ClFNRStar"] == "%.4f" % (1.0 - tpr)
    assert mac["ClFPRStar"] == "%.4f" % math.exp(-t1["t_star"])
    # simulation deviations recomputed from means and closed forms
    dev = {"P1": [], "P2": [], "P3": [], "P4": [], "P5": []}
    for cc in c.values():
        g, tt, mm = cc["group"], cc["theory"], cc["meas"]
        if g == "P1":
            dev[g] += [abs(mm["cost"]["mean"] - tt["cost_selected"]),
                       abs(mm["fnr"]["mean"] - tt["fnr_sel"]),
                       abs(mm["fpr"]["mean"] - tt["fpr_sel"])]
        elif g == "P2":
            dev[g] += [abs(mm["c_cost_total"]["mean"] - tt["common_cost"]),
                       abs(mm["s_cost_total"]["mean"] - tt["sep_cost"]),
                       abs(mm["c_fnr_M"]["mean"] - tt["fnrM_bar"]),
                       abs(mm["c_fnr_V"]["mean"] - tt["fnrV_bar"]),
                       abs(mm["s_fnr_M"]["mean"] - tt["fnrM_sep"]),
                       abs(mm["s_fnr_V"]["mean"] - tt["fnrV_sep"])]
        elif g == "P3":
            dev[g].append(abs(mm["pop_cost"]["mean"] - tt["pop_cost"]))
            for k in range(4):
                dev[g].append(abs(mm["share_%d" % k]["mean"] - tt["band_share_%d" % k]))
        elif g == "P4":
            dev[g].append(abs(mm["harm_total"]["mean"] - tt["residual"]))
            for k in range(5):
                dev[g].append(abs(mm["harm_%d" % k]["mean"] - tt["residual_i"][k]))
        elif g == "P5":
            dev[g] += [abs(mm["cost"]["mean"] - tt["cost_policy"]),
                       abs(mm["tpr"]["mean"] - tt["tpr_policy"]),
                       abs(mm["fpr"]["mean"] - tt["fpr_policy"])]
    for g, name in (("P1", "ClPoneDev"), ("P2", "ClPtwoDev"), ("P3", "ClPthreeDev"),
                    ("P4", "ClPfourDev"), ("P5", "ClPfiveDev")):
        assert mac[name] == "%.5f" % max(dev[g]), (name, max(dev[g]))
    # group counts, constants and hashes recomputed from the records
    groups = [cc["group"] for cc in c.values()]
    for g, name in (("P1", "ClNcondPone"), ("P2", "ClNcondPtwo"), ("P3", "ClNcondPthree"),
                    ("P4", "ClNcondPfour"), ("P5", "ClNcondPfive")):
        assert mac[name] == "%d" % groups.count(g), name
    assert mac["ClNCond"] == "%d" % len(c)
    assert mac["ClNSeeds"] == "%d" % res["meta"]["n_seeds"]
    assert mac["ClSeedStride"] == "%d" % res["meta"]["seed_stride"]
    assert mac["ClBboot"] == "{:,}".format(res["meta"]["constants"]["B_BOOT"])
    assert mac["ClShabits"] == "256"
    assert mac["ClNTables"] == "%d" % len(list((STUDY / "paper" / "tables").glob("tab_*.tex")))
    assert mac["ClNFigs"] == "%d" % len(list((STUDY / "paper" / "figures").glob("*.png")))
    assert mac["ClVerifIdentities"] == "%d" % verif["n_identities"]
    assert mac["ClVerifIndependent"] == "%d" % verif["n_independent"]
    # file digests and the test-function count are the remaining derived-only values;
    # ClNTests in particular is recomputed from the test files here.
    import hashlib
    res_sha = hashlib.sha256((STUDY / "results" / "triage_results.json").read_bytes()).hexdigest()
    tv_sha = hashlib.sha256((STUDY / "results" / "theory_verification.json").read_bytes()).hexdigest()
    assert mac["ClResShaFull"] == res_sha and mac["ClResSha"] == res_sha[:8]
    assert mac["ClTShaFull"] == tv_sha and mac["ClTSha"] == tv_sha[:8]
    nt = sum(len(re.findall(r"^def (test_\w+)", _read(p), re.M))
             for p in sorted((STUDY / "tests").glob("test_*.py")))
    assert mac["ClNTests"] == "%d" % nt


def test_math_literal_pin_and_negative_control() -> None:
    # Audit m11 layer 11r: a hand-typed math literal replaced by another macro's value.
    tex = _maintex()
    inv = cn.math_literal_inventory(tex)
    pin = json.loads(_read(STUDY / "tests" / "pins" / "math_literals.json"))
    assert inv == pin
    assert cn.check_math_literals(tex) == []
    assert inv["1.10"] == 2 and inv.get("0.4386", 0) == 0
    mutated = tex.replace("\\phi=1.10", "\\phi=0.4386")
    inv2 = cn.math_literal_inventory(mutated)
    assert inv2["1.10"] == 1 and inv2["0.4386"] == 1
    assert inv2 != pin


def test_document_numbers_and_negative_controls() -> None:
    # Audit m11 layers 31r/32r: manuscript_kr body and README numbers.
    res, verif, bib = _results(), _verif(), _bibjson()
    mac = _macros()
    import pymupdf
    doc = pymupdf.open(STUDY / "paper" / "main.pdf")
    pages = doc.page_count
    doc.close()
    assert cn.check_documents(res, verif, bib, mac, pages) == []
    texts = {n: _read(STUDY / n) for n in ("README.md", "README.ko.md", "manuscript_kr.md")}
    # negative control 1: README core number 1.5152 -> 2.5152
    bad = dict(texts)
    bad["README.md"] = texts["README.md"].replace("1.5152", "2.5152", 1)
    hits = cn.check_documents(res, verif, bib, mac, pages, texts=bad)
    assert any("README.md" in h and "2.5152" in h for h in hits), hits
    # negative control 2: Korean summary 7.56% -> 9.99%
    bad2 = dict(texts)
    bad2["manuscript_kr.md"] = texts["manuscript_kr.md"].replace("7.56\\%", "9.99\\%", 1)
    hits2 = cn.check_documents(res, verif, bib, mac, pages, texts=bad2)
    assert any("manuscript_kr.md" in h and "9.99%" in h for h in hits2), hits2
    # negative control 3: deleting the corrected saving value 1.0965 fails a key token
    bad3 = dict(texts)
    bad3["README.md"] = texts["README.md"].replace("1.0965", "1.0570")
    hits3 = cn.check_documents(res, verif, bib, mac, pages, texts=bad3)
    assert any("key token 1.0965 missing" in h for h in hits3), hits3
    # negative control 4: README delta_max value swapped for another pool value (R2-N3 N8)
    bad4 = dict(texts)
    bad4["README.md"] = texts["README.md"].replace("0.1684", "1.2737", 1)
    hits4 = cn.check_documents(res, verif, bib, mac, pages, texts=bad4)
    assert any("key token 0.1684 missing" in h for h in hits4), hits4
    # negative control 5: Korean summary h_col swapped for a pool value (and back)
    bad5 = dict(texts)
    bad5["manuscript_kr.md"] = texts["manuscript_kr.md"].replace("1.2737", "0.1684", 1)
    hits5 = cn.check_documents(res, verif, bib, mac, pages, texts=bad5)
    assert any("manuscript_kr.md" in h and "1.2737" in h or "key token 1.2737" in h for h in hits5), hits5
    # the mislabelled saving text is gone from all three documents
    for name, txt in texts.items():
        assert "saving 1.0570" not in txt and "절감 1.0570" not in txt and "절감 $1.0570$" not in txt


def test_seed_windows_include_p2_auxiliary_stream() -> None:
    # Audit m9: P2's second stream seed + 100000 + s must also be disjoint.
    conds = ex.build_conditions()
    base = sorted((c["seed"], c["seed"] + ex.N_SEEDS - 1) for c in conds)
    for (a0, a1), (b0, b1) in zip(base, base[1:]):
        assert a1 < b0
    aux = sorted((c["seed"] + 100000, c["seed"] + 100000 + ex.N_SEEDS - 1)
                 for c in conds if c["group"] == "P2")
    assert len(aux) == 20
    for (x0, x1) in aux:
        for (b0, b1) in base:
            assert x1 < b0 or x0 > b1, (x0, x1, b0, b1)
    for (a0, a1), (b0, b1) in zip(aux, aux[1:]):
        assert a1 < b0
    assert max(b1 for _, b1 in base) < min(x0 for x0, _ in aux)


def test_verification_record_counts_identities_separately() -> None:
    # Audit m8: definitional identities are counted separately from independent checks.
    rec = _verif()
    assert rec["n_checks"] == rec["n_identities"] + rec["n_independent"]
    assert rec["n_identities"] > 0 and rec["n_independent"] > 0
    assert sum(g["identities"] for g in rec["groups"].values()) == rec["n_identities"]
    assert sum(g["independent"] for g in rec["groups"].values()) == rec["n_independent"]
    assert all(g["checks"] == g["identities"] + g["independent"] for g in rec["groups"].values())
    assert rec["n_checks"] == sum(g["checks"] for g in rec["groups"].values())


def test_p5_table_survives_column_marks_collapsed_rows() -> None:
    # Audit m6: the eff. column alone showed Y on collapsed endogenous rows.
    tab = _read(STUDY / "paper" / "tables" / "tab_p5_rereview.tex")
    header = [ln for ln in tab.splitlines() if ln.startswith("Cond. &")][0]
    assert "eff. & surv." in header
    rows = {ln.split(" & ")[0]: ln for ln in tab.splitlines() if " & " in ln}
    assert " & Y & N & " in rows["h13"] and rows["h13"].rstrip(" \\").endswith("5.0000")
    assert " & Y & N & " in rows["gam05"] and rows["gam05"].rstrip(" \\").endswith("5.0000")
    assert " & Y & Y & " in rows["base"]
    res = _results()
    for cid, c in res["conditions"].items():
        if c["group"] != "P5":
            continue
        t = c["theory"]
        label = cid.split("_", 1)[1].replace("_", " ")
        row = rows[label]
        cell = row.split(" & ")
        assert len(cell) == 15, cid
        assert cell[9] == ("Y" if t["effective_true"] >= 0.5 else "N"), cid
        assert cell[10] == ("Y" if t["survives"] >= 0.5 else "N"), cid


def test_bibliography_record_has_no_checked_date() -> None:
    # Audit m10: no hard-coded date field in the bibliography record.
    rec = _bibjson()
    assert "checked" not in rec
    assert rec["verdict"] == "PASS" and rec["n_matched"] == rec["n_entries"] == 42
    import hashlib
    for key, path in (("refs_bib_sha256", STUDY / "paper" / "refs.bib"),
                      ("main_tex_sha256", STUDY / "paper" / "main.tex")):
        assert rec["inputs"][key] == hashlib.sha256(path.read_bytes()).hexdigest()


def test_status_sync_across_docs_and_index() -> None:
    readme_en = _read(STUDY / "README.md")
    readme_ko = _read(STUDY / "README.ko.md")
    top = _read(STUDY / "manuscript_kr.md").split("\n## ", 1)[0]
    for txt in (readme_en, readme_ko, top):
        assert "9.0/10" in txt and "R2-N1" in txt and "R2-N3" in txt and "7.0/10" in txt
    assert "awaiting Round 2 re-audit" not in readme_en
    assert "2차 재감사 대기" not in readme_ko and "2차 재감사 대기" not in top.replace("\n", " ")
    assert "third-round re-audit" in readme_en
    idx = json.loads(_read(STUDY.parent.parent / "knowledge" / "RESEARCH_INDEX.json"))
    entry = [s for s in idx["studies"] if s.get("id") == "S26"][0]
    assert "9.0/10" in entry["status_note"] and "공개 가능" in entry["status_note"]
    assert any("Round 2" in x for x in entry["validation"]["measured"])
    assert not any("awaited" in x for x in entry["validation"]["not_run"])

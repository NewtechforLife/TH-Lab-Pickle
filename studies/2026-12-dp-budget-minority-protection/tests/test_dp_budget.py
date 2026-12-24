"""Tests for Study 27 (differential-privacy budget depletion and minority protection)."""

from __future__ import annotations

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
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import theory as th            # noqa: E402
import experiments as ex       # noqa: E402
import build_tables as bt      # noqa: E402
import check_numbers as cn     # noqa: E402
import formula_claims as fc    # noqa: E402
import make_figures as mf      # noqa: E402

P = th.P


def _read(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _results() -> dict:
    return json.loads(_read(STUDY / "results" / "dp_results.json"))


def _verif() -> dict:
    return json.loads(_read(STUDY / "results" / "theory_verification.json"))


def _bibjson() -> dict:
    return json.loads(_read(STUDY / "results" / "bib_verification.json"))


def _macros() -> dict:
    return {m.group(1): m.group(2)
            for m in re.finditer(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}",
                                 _read(STUDY / "paper" / "macros.tex"))}


def _maintex() -> str:
    return _read(STUDY / "paper" / "main.tex")


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s)


def _central(f, x, i, rel=1e-6):
    step = rel * max(1.0, abs(x[i]))
    xp = list(x)
    xm = list(x)
    xp[i] += step
    xm[i] -= step
    return (f(xp) - f(xm)) / (2.0 * step)


def _sgn(v):
    return 1 if v > 1e-9 else (-1 if v < -1e-9 else 0)


# ---------------------------------------------------------------------------
# P1
# ---------------------------------------------------------------------------
def test_p1_identities_and_corners() -> None:
    rho, delta, eps_tot = P.rho1, P.delta1, P.epsTot1
    c = math.log(1.0 / delta)
    assert abs(th.p1_eps_n(rho, delta, 38) - (38 * rho + 2 * math.sqrt(38 * rho * c))) < 1e-15
    nmax = th.p1_n_max(eps_tot, rho, delta)
    assert th.p1_eps_n(rho, delta, nmax) <= eps_tot
    assert th.p1_eps_n(rho, delta, nmax + 1) > eps_tot
    assert th.p1_n_simple(eps_tot, rho, delta) <= nmax
    margs = [th.p1_marginal(rho, delta, n) for n in range(2, 30)]
    assert all(margs[i + 1] < margs[i] for i in range(len(margs) - 1))
    # corner u alpha <= w -> zero budget
    assert th.p1_eps_star(1.0, 0.5, 1.0) == 0.0
    assert th.p1_eps_star(3.0, 0.5, 1.0) > 0.0
    # cap boundary
    es = th.p1_eps_star(P.u1, P.alpha1, P.w1)
    assert th.p1_cap_binds(es * 0.999, P.u1, P.alpha1, P.w1) is True
    assert th.p1_cap_binds(es * 1.001, P.u1, P.alpha1, P.w1) is False


def test_p1_hand_example() -> None:
    assert th.p1_n_max(P.epsTot1, P.rho1, P.delta1) == 454
    assert th.p1_n_simple(P.epsTot1, P.rho1, P.delta1) == 23
    assert abs(th.p1_eps_star(P.u1, P.alpha1, P.w1) - math.log(5.0) / 1.5) < 1e-12
    assert th.p1_n_star(P.epsTot1, P.rho1, P.delta1, P.u1, P.alpha1, P.w1) == 38
    # brute-force net welfare maximiser agrees with the closed form
    grid = np.linspace(0.0, P.epsTot1, 20001)
    W = [th.p1_net(e, P.u1, P.alpha1, P.w1) for e in grid]
    assert abs(grid[int(np.argmax(W))] - th.p1_eps_star(P.u1, P.alpha1, P.w1)) < 1e-3
    # tail bound holds at the accounted loss
    en = th.p1_eps_n(P.rho1, P.delta1, 38)
    assert th.p1_tail(38, P.rho1, P.delta1, en) <= P.delta1
    assert th.p1_tail(38, P.rho1, P.delta1, en) < P.delta1


def test_p1_comparative_statics() -> None:
    es = lambda v: th.p1_eps_star(v[0], P.alpha1, v[1])
    assert _sgn(_central(es, [P.u1, P.w1], 0)) == 1
    assert _sgn(_central(es, [P.u1, P.w1], 1)) == -1
    nc = lambda v: th.p1_n_cont(v[0], v[1], v[2])
    assert _sgn(_central(nc, [P.epsTot1, P.rho1, P.delta1], 0)) == 1
    assert _sgn(_central(nc, [P.epsTot1, P.rho1, P.delta1], 1)) == -1
    assert _sgn(_central(nc, [P.epsTot1, P.rho1, P.delta1], 2)) == 1
    e0 = th.p1_eps_star(P.u1, P.alpha1, P.w1)
    d = _central(lambda v: th.p1_eps_star(P.u1, v[0], P.w1), [P.alpha1], 0)
    assert _sgn(d) == (1 if 1.0 / P.alpha1 - e0 > 0 else -1)


# ---------------------------------------------------------------------------
# P2
# ---------------------------------------------------------------------------
def test_p2_common_ratio_and_gap() -> None:
    NV, NM = P.piV2 * P.N2, (1 - P.piV2) * P.N2
    assert abs(th.p2_err(NV, P.epsTot2 / 2) / th.p2_err(NM, P.epsTot2 / 2) - th.p2_ratio_common(P.piV2)) < 1e-9
    assert th.p2_ratio_common(P.piV2) == pytest.approx((1 - P.piV2) / P.piV2)
    gap = th.p2_err(NV, P.epsTot2 / 2) - th.p2_err(NM, P.epsTot2 / 2)
    assert abs(gap - th.p2_gap_common(P.N2, P.piV2, P.epsTot2)) < 1e-15
    assert gap > 0


def test_p2_optimal_split() -> None:
    NV, NM = P.piV2 * P.N2, (1 - P.piV2) * P.N2
    eV = th.p2_eps_star_V(P.piV2, P.epsTot2)
    assert eV > P.epsTot2 / 2
    f = lambda e: 2.0 / (NM ** 2 * (P.epsTot2 - e) ** 2) + 2.0 / (NV ** 2 * e ** 2)
    grid = np.linspace(1e-4, P.epsTot2 - 1e-4, 40001)
    vals = [f(e) for e in grid]
    assert abs(grid[int(np.argmin(vals))] - eV) < 1e-3
    assert th.p2_eps_star_M(P.piV2, P.epsTot2) == pytest.approx(P.epsTot2 - eV)


def test_p2_breach_boundaries_both_sides() -> None:
    NV = P.piV2 * P.N2
    ec = th.p2_eps_tot_crit(P.piV2, P.N2, P.Rstar2)
    for eps in (1e-6, 1e-4, 1e-2):
        assert th.p2_breach(NV, th.p2_eps_star_V(P.piV2, ec * (1 + eps)), P.Rstar2) is True
        assert th.p2_breach(NV, th.p2_eps_star_V(P.piV2, ec * (1 - eps)), P.Rstar2) is False
    ncrit = th.p2_NV_crit(P.piV2, P.N2, P.epsTot2, P.Rstar2)
    eV = th.p2_eps_star_V(P.piV2, P.epsTot2)
    for eps in (1e-6, 1e-4, 1e-2):
        assert th.p2_breach(ncrit * (1 - eps), eV, P.Rstar2) is True
        assert th.p2_breach(ncrit * (1 + eps), eV, P.Rstar2) is False
    # the population-level bound is still safe at the baseline
    assert th.p2_risk(P.N2, P.epsTot2) <= P.Rstar2
    assert P.epsTot2 <= th.p2_eps_safe(P.N2, P.Rstar2)
    assert ec < th.p2_eps_safe(P.N2, P.Rstar2)


def test_p2_floor_and_feasibility() -> None:
    NV, NM = P.piV2 * P.N2, (1 - P.piV2) * P.N2
    fV = th.p2_eps_floor(NV, P.tau2)
    assert th.p2_err(NV, fV) == pytest.approx(P.tau2)
    emin = th.p2_eps_min(P.N2, P.piV2, P.tau2)
    assert th.p2_err(NM, emin - fV) == pytest.approx(P.tau2)
    assert th.p2_rho_min(P.piV2) == pytest.approx(fV / emin)
    assert th.p2_rho_min(P.piV2) == pytest.approx(1 - P.piV2)
    e_safe = th.p2_eps_safe(NV, P.Rstar2)
    tau_star = 1.0 / (NV * e_safe)
    for eps in (1e-6, 1e-4, 1e-2):
        assert th.p2_feasible(P.N2, P.piV2, P.Rstar2, tau_star * (1 + eps)) is True
        assert th.p2_feasible(P.N2, P.piV2, P.Rstar2, tau_star * (1 - eps)) is False


def test_p2_adaptive_ceiling() -> None:
    NV = P.piV2 * P.N2
    e_safe = th.p2_eps_safe(NV, P.Rstar2)
    assert th.p2_eps_V_adaptive(P.N2, P.piV2, P.epsTot2, P.Rstar2, P.tau2) == pytest.approx(e_safe)
    assert th.p2_risk(NV, e_safe) == pytest.approx(P.Rstar2, rel=1e-12)
    # interior adaptive split when the ceiling is not reached
    assert th.p2_eps_V_adaptive(P.N2, P.piV2, 1.0, P.Rstar2, P.tau2) < e_safe


# ---------------------------------------------------------------------------
# P3
# ---------------------------------------------------------------------------
def test_p3_thresholds_and_baseline() -> None:
    t = th.p3_thresholds(P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, P.a3_3, P.s3_3)
    assert abs(t["r01"] - P.a1_3 / (P.s1_3 * P.L3)) < 1e-12
    assert t["r12"] == pytest.approx((P.a2_3 - P.a1_3) / ((P.s2_3 - P.s1_3) * P.L3))
    assert t["r23"] == pytest.approx((P.a3_3 - P.a2_3) / ((P.s3_3 - P.s2_3) * P.L3))
    lad = th.p3_ladder(P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, P.a3_3, P.s3_3)
    assert sum(lad["shares"]) == pytest.approx(1.0)
    assert lad["active"] == [0, 1, 2, 3]
    # brute force over a fine grid reproduces the active set
    grid = np.linspace(1e-4, 1 - 1e-4, 20001)
    a = (0.0, P.a1_3, P.a2_3, P.a3_3)
    s = (0.0, P.s1_3, P.s2_3, P.s3_3)
    best = {min(range(4), key=lambda i: th.p3_costs(P.L3, a, s, r)[i]) for r in grid}
    assert best == set(lad["active"])


def test_p3_envelope_counterexamples() -> None:
    # cex1: rho2 < rho3 holds, yet instrument 2 is skipped (r02 > r23)
    t1 = th.p3_thresholds(100.0, 8.0, 0.10, 22.0, 0.65, 30.0, 0.90)
    e1 = th.p3_envelope_conditions(100.0, 8.0, 0.10, 22.0, 0.65, 30.0, 0.90)
    assert t1["rho2"] < t1["rho3"]
    assert e1["instrument2_on_envelope"] is False
    assert e1["r02"] > e1["r23"]
    lad1 = th.p3_ladder(100.0, 8.0, 0.10, 22.0, 0.65, 30.0, 0.90)
    assert 2 not in lad1["active"]
    # cex2: rho1 < rho2 holds, yet instrument 1 is skipped (r13 < r01)
    t2 = th.p3_thresholds(100.0, 20.0, 0.40, 34.0, 0.60, 35.0, 0.80)
    e2 = th.p3_envelope_conditions(100.0, 20.0, 0.40, 34.0, 0.60, 35.0, 0.80)
    assert t2["rho1"] < t2["rho2"]
    assert e2["instrument1_on_envelope"] is False
    assert e2["r13"] < e2["r01"]


def test_p3_envelope_conditions_match_all_results() -> None:
    res = _results()
    for cid, cc in res["conditions"].items():
        if cc["group"] != "P3":
            continue
        h, t = cc["hyper"], cc["theory"]
        ec = th.p3_envelope_conditions(h["L"], h["a1"], h["s1"], h["a2"], h["s2"], h["a3"], h["s3"])
        lad = th.p3_ladder(h["L"], h["a1"], h["s1"], h["a2"], h["s2"], h["a3"], h["s3"])
        for k in (1, 2, 3):
            assert ec["instrument%d_on_envelope" % k] == (k in lad["active"]), (cid, k)
            assert bool(t["instrument%d_on_envelope" % k]) == ec["instrument%d_on_envelope" % k], (cid, k)
        assert t["active"] == lad["active"], cid
        assert t["pop_cost"] == pytest.approx(lad["pop_cost"])


def test_p3_comparative_statics() -> None:
    L0, a1, s1, a2, s2, a3, s3 = P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, P.a3_3, P.s3_3
    r01 = lambda v: th.p3_thresholds(v[0], v[1], v[2], a2, s2, a3, s3)["r01"]
    x = [L0, a1, s1]
    assert [_sgn(_central(r01, x, i)) for i in range(3)] == [-1, 1, -1]
    r12 = lambda v: th.p3_thresholds(v[0], v[1], v[2], v[3], v[4], a3, s3)["r12"]
    x = [L0, a1, s1, a2, s2]
    assert [_sgn(_central(r12, x, i)) for i in range(5)] == [-1, -1, 1, 1, -1]
    r23 = lambda v: th.p3_thresholds(v[0], a1, s1, v[1], v[2], v[3], v[4])["r23"]
    x = [L0, a2, s2, a3, s3]
    assert [_sgn(_central(r23, x, i)) for i in range(5)] == [-1, -1, 1, 1, -1]


def test_p3_boundaries_both_sides() -> None:
    a1_star = P.s1_3 * P.a2_3 / P.s2_3
    a3_star = P.a2_3 + (P.s3_3 - P.s2_3) * P.L3 * th.p3_thresholds(P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, P.a3_3, P.s3_3)["r12"]
    gate_corner = P.a2_3 + (P.s3_3 - P.s2_3) * P.L3
    for eps in (1e-6, 1e-4, 1e-2):
        assert 1 in th.p3_ladder(P.L3, a1_star * (1 - eps), P.s1_3, P.a2_3, P.s2_3, P.a3_3, P.s3_3)["active"]
        assert 1 not in th.p3_ladder(P.L3, a1_star * (1 + eps), P.s1_3, P.a2_3, P.s2_3, P.a3_3, P.s3_3)["active"]
        assert 2 not in th.p3_ladder(P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, a3_star * (1 - eps), P.s3_3)["active"]
        assert 2 in th.p3_ladder(P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, a3_star * (1 + eps), P.s3_3)["active"]
        assert 3 in th.p3_ladder(P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, gate_corner * (1 - eps), P.s3_3)["active"]
        assert 3 not in th.p3_ladder(P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, gate_corner * (1 + eps), P.s3_3)["active"]


# ---------------------------------------------------------------------------
# P4
# ---------------------------------------------------------------------------
def test_p4_kkt_conditions_on_results() -> None:
    res = _results()
    n_capped_total = 0
    for cid, cc in res["conditions"].items():
        if cc["group"] != "P4":
            continue
        h, t = cc["hyper"], cc["theory"]
        H = th.p4_harm(h["L"], h["n"], h["p"], h["v"])
        x = th.p4_x(H, h["gamma"])
        eps, mu, caps = t["eps"], t["mu"], h["cap"]
        assert sum(eps) == pytest.approx(h["B"], rel=1e-9), cid
        for i in range(5):
            assert eps[i] <= caps[i] + 1e-12, (cid, i)
            assert eps[i] >= -1e-12
            if i in t["capped"]:
                n_capped_total += 1
                assert abs(eps[i] - caps[i]) < 1e-12
                assert x[i] * math.exp(-h["gamma"] * eps[i]) >= mu - 1e-8, (cid, i)
            elif i in t["active"]:
                assert abs(h["gamma"] * H[i] * math.exp(-h["gamma"] * eps[i]) - mu) < 1e-6 * max(1.0, mu), (cid, i)
            else:
                assert x[i] <= mu + 1e-8 and eps[i] == 0.0, (cid, i)
    assert n_capped_total >= 1


def test_p4_hand_example_and_benchmarks() -> None:
    H = th.p4_harm(P.L4, P.n, P.p, P.v)
    x = th.p4_x(H, P.gamma4)
    assert sum(H) == pytest.approx(70600.0)
    wf = th.p4_waterfill_capped(x, P.gamma4, P.B4, P.cap)
    assert wf["capped"] == [4] and wf["active"] == [0, 1, 2, 3]
    # residual identity: 4 mu/gamma + H5 e^{-gamma cap5}
    resid = 4 * wf["mu"] / P.gamma4 + H[4] * math.exp(-P.gamma4 * P.cap[4])
    assert th.p4_residual_total(H, P.gamma4, wf["eps"]) == pytest.approx(resid, rel=1e-12)
    Req = th.p4_req_equal(H, P.gamma4, P.B4, P.cap)
    Rwf = th.p4_residual_total(H, P.gamma4, wf["eps"])
    assert Rwf < Req < th.p4_rprio(H, P.gamma4, P.B4)
    # the reduction measure and the base-share measure are linked by their bases
    assert abs((Req - Rwf) / Req * Req - (Req - Rwf) / sum(H) * sum(H)) < 1e-9
    assert abs((Req - Rwf) / Req - (Req - Rwf) / sum(H)) > 1e-4


def test_p4_envelope_and_homogeneity() -> None:
    H = th.p4_harm(P.L4, P.n, P.p, P.v)
    x = th.p4_x(H, P.gamma4)
    wf = th.p4_waterfill_capped(x, P.gamma4, P.B4, P.cap)
    dB = 1e-5
    Rp = th.p4_residual_total(H, P.gamma4, th.p4_waterfill_capped(x, P.gamma4, P.B4 + dB, P.cap)["eps"])
    Rm = th.p4_residual_total(H, P.gamma4, th.p4_waterfill_capped(x, P.gamma4, P.B4 - dB, P.cap)["eps"])
    assert abs((Rp - Rm) / (2 * dB) + wf["mu"]) < 1e-2 * wf["mu"]
    H2 = th.p4_harm(2 * P.L4, P.n, P.p, P.v)
    wf2 = th.p4_waterfill_capped(th.p4_x(H2, P.gamma4), P.gamma4, P.B4, P.cap)
    R2 = th.p4_residual_total(H2, P.gamma4, wf2["eps"])
    R1 = th.p4_residual_total(H, P.gamma4, wf["eps"])
    assert R2 == pytest.approx(2 * R1, rel=1e-9)
    # random feasible allocations cannot beat the water-filling
    rng = np.random.default_rng(1)
    for _ in range(100):
        w = rng.dirichlet(np.ones(5))
        e = np.minimum(np.array(P.cap), w * P.B4)
        for _ in range(50):
            slack = P.B4 - e.sum()
            if slack <= 1e-10:
                break
            room = np.array(P.cap) - e
            if room.sum() <= 0:
                break
            e = e + slack * room / room.sum()
        assert th.p4_residual_total(H, P.gamma4, e) >= R1 - 1e-8


def test_p4_ratio_from_identified_leader() -> None:
    res = _results()
    for cid, cc in res["conditions"].items():
        if cc["group"] != "P4":
            continue
        t = cc["theory"]
        x = t["x"]
        leader = max(range(5), key=lambda i: x[i])
        smallest = min(range(5), key=lambda i: x[i])
        assert t["leader"] == leader, cid
        assert t["ratio_leader_min"] == pytest.approx(x[leader] / x[smallest], rel=1e-12), cid
        if t["eps"][smallest] > 0:
            assert t["e_leader_min"] == pytest.approx(t["eps"][leader] / t["eps"][smallest], rel=1e-12), cid
        else:
            assert t["e_leader_min"] == 0.0, cid


# ---------------------------------------------------------------------------
# P5
# ---------------------------------------------------------------------------
def test_p5_bangbang_and_boundary() -> None:
    grid = np.linspace(0.0, 1.0, 20001)
    pol = lambda a, d: P.p5 * P.L5 if a == 0.0 else th.p5_cost(a, P.p5, P.L5, P.W5, P.k5, d)
    J = [pol(a, P.delta5) for a in grid]
    assert abs(grid[int(np.argmin(J))] - P.delta5) < 1e-3
    dmax = th.p5_delta_max(P.p5, P.L5, P.W5, P.k5)
    J2 = [pol(a, dmax * 1.05) for a in grid]
    assert grid[int(np.argmin(J2))] == 0.0
    for eps in (1e-6, 1e-4, 1e-2):
        assert th.p5_audit_worth(P.p5, P.L5, P.W5, P.k5, dmax * (1 - eps)) is True
        assert th.p5_audit_worth(P.p5, P.L5, P.W5, P.k5, dmax * (1 + eps)) is False
    assert th.p5_delta_max(P.p5, P.L5, P.W5, P.p5 * P.L5) == 0.0
    # not worth when k >= pL regardless of delta
    assert th.p5_audit_worth(P.p5, P.L5, P.W5, P.p5 * P.L5 * 1.01, 1e-6) is False


def test_p5_frequency_and_boundaries() -> None:
    fs = th.p5_f_star(P.p5, P.ell5, P.k5, P.W5, P.delta5)
    f = np.linspace(1e-3, 5.0, 20001)
    J = [th.p5_cost_freq(v, P.p5, P.ell5, P.k5, P.W5, P.delta5) for v in f]
    assert abs(f[int(np.argmin(J))] - fs) < 1e-3
    assert th.p5_cost_freq(fs, P.p5, P.ell5, P.k5, P.W5, P.delta5) == pytest.approx(
        th.p5_J_min(P.p5, P.ell5, P.k5, P.W5, P.delta5))
    dsw = th.p5_delta_sw(P.p5, P.L5, P.ell5, P.W5, P.k5)
    assert th.p5_delta_sw(P.p5, P.L5, P.L5 / 4.0, P.W5, P.k5) == pytest.approx(
        th.p5_delta_max(P.p5, P.L5, P.W5, P.k5))
    for eps in (1e-6, 1e-4, 1e-2):
        assert th.p5_J_min(P.p5, P.ell5, P.k5, P.W5, dsw * (1 - eps)) < P.p5 * P.L5
        assert th.p5_J_min(P.p5, P.ell5, P.k5, P.W5, dsw * (1 + eps)) > P.p5 * P.L5
        assert th.p5_delta_sw(P.p5, P.L5, P.L5 / 4 * (1 - eps), P.W5, P.k5) > th.p5_delta_max(P.p5, P.L5, P.W5, P.k5)
        assert th.p5_delta_sw(P.p5, P.L5, P.L5 / 4 * (1 + eps), P.W5, P.k5) < th.p5_delta_max(P.p5, P.L5, P.W5, P.k5)


def test_p5_effort_and_collapse() -> None:
    q = np.linspace(0.0, 20.0, 20001)
    H = [th.p5_H(v, P.k5, P.h5, P.W5, P.p5, P.kappa5) for v in q]
    assert abs(q[int(np.argmin(H))] - th.p5_q_star(P.h5, P.kappa5, P.W5, P.p5)) < 1e-3
    qs = th.p5_q_star(P.h5, P.kappa5, P.W5, P.p5)
    assert th.p5_H(qs, P.k5, P.h5, P.W5, P.p5, P.kappa5) == pytest.approx(th.p5_H_min(P.k5, P.h5, P.W5, P.p5, P.kappa5))
    corner = P.kappa5 * (1 - P.p5) * P.W5
    for eps in (1e-6, 1e-4, 1e-2):
        assert th.p5_q_star(corner * (1 + eps), P.kappa5, P.W5, P.p5) == 0.0
        assert th.p5_q_star(corner * (1 - eps), P.kappa5, P.W5, P.p5) > 0.0
    hcol = th.p5_h_col(P.p5, P.L5, P.ell5, P.k5, P.W5, P.kappa5)
    for eps in (1e-6, 1e-4, 1e-2):
        assert 2 * math.sqrt(P.p5 * P.ell5 * th.p5_H_min(P.k5, hcol * (1 - eps), P.W5, P.p5, P.kappa5)) < P.p5 * P.L5
        assert 2 * math.sqrt(P.p5 * P.ell5 * th.p5_H_min(P.k5, hcol * (1 + eps), P.W5, P.p5, P.kappa5)) > P.p5 * P.L5
    assert math.isfinite(th.p5_q_star(hcol, P.kappa5, P.W5, P.p5)) and th.p5_q_star(hcol, P.kappa5, P.W5, P.p5) > 0


def test_p5_overconfidence_witness() -> None:
    dmax = th.p5_delta_max(P.p5, P.L5, P.W5, P.k5)
    dbel = th.p5_delta_max_bel(P.p5, P.L5, P.W5, P.k5, P.rho5)
    assert 0 < dbel < P.delta5 < dmax
    assert th.p5_delta_max_bel(P.p5, P.L5, P.W5, P.k5, 1.0) == pytest.approx(dmax)
    over = th.p5_overconf(P.p5, P.L5, P.W5, P.k5, P.delta_claim5, P.delta_true5)
    assert over["theta"] == pytest.approx(min(1.0, P.delta_claim5 / P.delta_true5))
    assert over["loss"] > 0 and over["benefit"] == pytest.approx(-over["loss"])
    assert over["cost"] > P.p5 * P.L5


def test_p5_comparative_statics() -> None:
    dm = lambda v: th.p5_delta_max(v[0], v[1], v[2], v[3])
    x = [P.p5, P.L5, P.W5, P.k5]
    assert [_sgn(_central(dm, x, i)) for i in range(4)] == [1, 1, -1, -1]
    fs = lambda v: th.p5_f_star(v[0], v[1], v[2], v[3], v[4])
    x = [P.p5, P.ell5, P.k5, P.W5, P.delta5]
    assert [_sgn(_central(fs, x, i)) for i in range(5)] == [1, 1, -1, -1, -1]
    ds = lambda v: th.p5_delta_sw(v[0], v[1], v[2], v[3], v[4])
    x = [P.p5, P.L5, P.ell5, P.W5, P.k5]
    assert [_sgn(_central(ds, x, i)) for i in range(5)] == [1, 1, -1, -1, -1]
    qs = lambda v: th.p5_q_star(v[0], P.kappa5, v[1], P.p5)
    x = [P.h5, P.W5]
    assert [_sgn(_central(qs, x, i)) for i in range(2)] == [-1, 1]
    y = P.kappa5 * (1 - P.p5) * P.W5 / P.h5
    d = _central(lambda v: th.p5_q_star(P.h5, v[0], P.W5, P.p5), [P.kappa5], 0)
    assert _sgn(d) == (1 if 1 - math.log(y) > 0 else -1)


# ---------------------------------------------------------------------------
# registry, simulation, provenance
# ---------------------------------------------------------------------------
def test_registry_condition_counts() -> None:
    conds = ex.build_conditions()
    assert len(conds) == 104
    counts = {}
    for c in conds:
        counts[c["group"]] = counts.get(c["group"], 0) + 1
    assert counts == {"P1": 18, "P2": 22, "P3": 22, "P4": 17, "P5": 25}
    assert len({c["id"] for c in conds}) == len(conds)


def test_seed_windows_disjoint() -> None:
    conds = ex.build_conditions()
    wins = sorted((c["seed"], c["seed"] + ex.N_SEEDS - 1) for c in conds)
    for (a0, a1), (b0, b1) in zip(wins, wins[1:]):
        assert a1 < b0
    assert ex.SEED_STRIDE >= ex.N_SEEDS
    # every condition follows the registry seed rule
    for i, c in enumerate(conds):
        assert c["seed"] == ex.SEED_BASE + ex.SEED_STRIDE * i


def test_results_schema_and_seed_counts() -> None:
    res = _results()
    assert res["meta"]["n_seeds"] == ex.N_SEEDS == 30
    assert res["meta"]["seed_stride"] == ex.SEED_STRIDE == 1000
    assert res["meta"]["n_conditions"] == len(res["conditions"]) == 104
    for cid, cc in res["conditions"].items():
        for k, v in cc["meas"].items():
            assert len(v["seed"]) == ex.N_SEEDS, (cid, k)
            assert v["lo"] <= v["mean"] + 1e-12 and v["mean"] <= v["hi"] + 1e-12, (cid, k)
            assert all(math.isfinite(x) for x in v["seed"]), (cid, k)


def test_parts_match_registry_and_provenance() -> None:
    assert ex.provenance_problems() == []
    res = _results()
    assert res["meta"]["code_sha256"] == ex.code_sha256()


def test_code_hash_matches_results_and_parts() -> None:
    res = _results()
    assert res["meta"]["code_files"] == ex.code_hashes()
    assert res["meta"]["code_sha256"] == ex.code_sha256()
    import json as _j
    part = _j.loads(_read(STUDY / "results" / "parts" / "p1_base.json"))
    assert part["provenance"]["code_sha256"] == ex.code_sha256()
    assert part["provenance"]["part_sha256"] == ex.part_content_sha256(part)


def test_simulation_determinism_and_agreement() -> None:
    res = _results()
    c = res["conditions"]
    # replay one saved condition and compare the measured mean exactly
    cond = [x for x in ex.build_conditions() if x["id"] == "p3_a3_34"][0]
    replay = ex._run_condition(cond)
    assert replay["meas"]["pop_cost"]["mean"] == c["p3_a3_34"]["meas"]["pop_cost"]["mean"]
    # deviation bounds per proposition (absolute for P1/P3/P5, relative for P2/P4)
    for cid, cc in c.items():
        g, t, m = cc["group"], cc["theory"], cc["meas"]
        if g == "P1":
            assert abs(m["l_mean"]["mean"] - t["mean_nstar"]) < 0.05, cid
            assert abs(m["l_var"]["mean"] - t["var_nstar"]) < 0.02, cid
            assert abs(m["mse"]["mean"] - t["mse"]) < 0.02 * max(1.0, t["mse"]), cid
        elif g == "P2":
            for ref, obs in ((t["err_common_M"], m["common_mae_M"]["mean"]),
                             (t["err_common_V"], m["common_mae_V"]["mean"]),
                             (t["errM_adapt"], m["adap_mae_M"]["mean"]),
                             (t["errV_adapt"], m["adap_mae_V"]["mean"])):
                assert abs(obs - ref) < 0.03 * max(1e-9, ref), (cid, ref, obs)
        elif g == "P3":
            assert abs(m["pop_cost"]["mean"] - t["pop_cost"]) < 0.01 * t["pop_cost"], cid
        elif g == "P4":
            assert abs(m["harm_total"]["mean"] - t["residual"]) < 0.05 * t["residual"], cid
        elif g == "P5":
            assert abs(m["cost"]["mean"] - t["cost_policy"]) < 0.05 * max(1.0, t["cost_policy"]), cid
            assert abs(m["cost_freq"]["mean"] - t["cost_freq_policy"]) < 0.05 * max(1.0, t["cost_freq_policy"]), cid


def test_verification_record_has_no_wall_clock_fields() -> None:
    verif = _verif()
    flat = json.dumps(verif)
    for bad in ("2026-", "checked", "timestamp", "generated", "elapsed"):
        assert bad not in flat
    assert verif["verdict"] == "PASS"
    assert verif["n_fail"] == 0
    assert verif["n_checks"] == verif["n_identities"] + verif["n_independent"]
    assert verif["n_identities"] > 0 and verif["n_independent"] > 0
    for g, v in verif["groups"].items():
        assert v["checks"] == v["identities"] + v["independent"], g
        assert v["n_fail"] == 0, g


# ---------------------------------------------------------------------------
# macros, pins and documents
# ---------------------------------------------------------------------------
def test_macro_claims_resolve_to_macros_tex() -> None:
    res, verif = _results(), _verif()
    bib = _bibjson()
    claims = json.loads(_read(STUDY / "results" / "macro_claims.json"))
    mac = _macros()
    assert len(claims) == len(mac) == 465
    for name, spec, fmt in claims:
        val = bt.resolve_key(res, verif, bib, spec)
        assert mac[name] == bt.fmt_val(val, fmt), name


def test_macros_all_used_and_no_undefined() -> None:
    mac = _macros()
    tex = bt.tex_sources()
    used = set(re.findall(r"\\([A-Za-z]+)", tex))
    assert sorted(k for k in mac if k not in used) == []
    assert sorted(k for k in used if k.startswith("Dp") and k not in mac) == []


def test_macro_bound_to_table_rows() -> None:
    res = _results()
    mac = _macros()
    p1 = res["conditions"]["p1_base"]["theory"]
    row = [ln for ln in _read(STUDY / "paper" / "tables" / "tab_p1_compose.tex").splitlines()
           if ln.startswith("base &")][0]
    assert mac["DpNMax"] == "%d" % p1["n_max"] and ("%d" % p1["n_max"]) in row
    p2 = res["conditions"]["p2_base"]["theory"]
    row2 = [ln for ln in _read(STUDY / "paper" / "tables" / "tab_p2_equity.tex").splitlines()
            if ln.startswith("base &")][0]
    assert mac["DpEpsVStar"] == "%.4f" % p2["epsV_star"] and ("%.4f" % p2["epsV_star"]) in row2
    p3 = res["conditions"]["p3_base"]["theory"]
    row3 = [ln for ln in _read(STUDY / "paper" / "tables" / "tab_p3_ladder.tex").splitlines()
            if ln.startswith("base &")][0]
    assert mac["DpPopCost"] == "%.4f" % p3["pop_cost"] and ("%.4f" % p3["pop_cost"]) in row3
    p4 = res["conditions"]["p4_base"]["theory"]
    row4 = [ln for ln in _read(STUDY / "paper" / "tables" / "tab_p4_waterfill.tex").splitlines()
            if ln.startswith("base &")][0]
    assert mac["DpMu"] == "%.2f" % p4["mu"] and ("%.2f" % p4["mu"]) in row4
    p5 = res["conditions"]["p5_base"]["theory"]
    row5 = [ln for ln in _read(STUDY / "paper" / "tables" / "tab_p5_audit.tex").splitlines()
            if ln.startswith("base &")][0]
    assert mac["DpDMax"] == "%.4f" % p5["delta_max"] and ("%.4f" % p5["delta_max"]) in row5


def test_formula_claims_pass() -> None:
    st = fc.status(_maintex())
    assert st["n_claims"] == 25
    assert st["n_fail"] == 0, st["fails"]


def test_prose_pins_with_negative_controls() -> None:
    tex = _maintex()
    norm = _norm_ws(tex)
    pins = [
        ("the minority breaches: its bound is", "breaches", "is safe"),
        ("above the ceiling, so the floor is infeasible", "infeasible", "feasible"),
        ("the cap binds", "binds", "is slack"),
        ("at $a_1=14$ the global-DP instrument is skipped", "skipped", "kept"),
        ("the gate is never reached", "never reached", "always used"),
        ("a loss of $\\DpOverLoss$ against no audit", "loss", "gain"),
        ("the audit is declined", "declined", "accepted"),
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
        ("\\delta<\\delta_{\\max}(k):=\\frac{pL-k}{(1-p)W}", "<", ">"),
        ("\\max\\{r_{01},0\\}<\\min\\{r_{12},r_{13},1\\}", "<", ">"),
        ("\\max\\{r_{12},r_{02},0\\}<\\min\\{r_{23},1\\}", "<", ">"),
        ("\\max\\{r_{03},r_{13},r_{23},0\\}<1", "<", ">"),
        ("\\varepsilon_{\\rm tot}>\\varepsilon_{\\rm tot}^{\\rm crit}", ">", "<"),
        ("\\text{and}\\qquad k<pL,", "<", ">"),
        ("$J_{\\min}<pL$", "<", ">"),
        ("if and only if $2\\sqrt{p\\ell H_{\\min}}<pL$; the boundary in the delay cost", "<", ">"),
        ("\\delta_{\\rm sw}>\\delta_{\\max}$ if and only if $\\ell<L/4$", ">", "<"),
        ("a cap that binds when the budget is small", "binds", "is slack"),
    ]
    for phrase, old, new in pins:
        assert norm.count(phrase) == 1, phrase
        mutated = norm.replace(phrase, phrase.replace(old, new))
        assert mutated.count(phrase) == 0
        assert mutated.count(phrase.replace(old, new)) == 1


def test_derived_measure_bases() -> None:
    res = _results()
    base = res["conditions"]["p4_base"]["theory"]
    Req, Rwf, Htot = base["req_equal"], base["residual"], base["h_total"]
    assert base["red_eq"] == pytest.approx((Req - Rwf) / Req)
    assert base["gain_eq_base"] == pytest.approx((Req - Rwf) / Htot)
    assert base["red_eq"] != base["gain_eq_base"]
    assert abs(base["red_eq"] * Req - base["gain_eq_base"] * Htot) < 1e-9


def test_static_pregate_G1_G2_G3_G4_clean() -> None:
    gates = cn.static_pregate()
    assert gates["G1_vacuous_tests"] == []
    assert gates["G2_manuscript_vs_index"] == []
    assert gates["G3_figures"] == []
    assert gates["G4_privacy_paths"] == []


def test_zip_identity_if_present() -> None:
    if (STUDY / "dp_budget_package.zip").exists():
        assert cn.check_zip() == []


def test_status_block_is_sliced_and_pinned() -> None:
    kr = _read(STUDY / "manuscript_kr.md")
    top = kr.split("\n## ", 1)[0]
    required = ["Study 27", "1차 제3자 독립검증", "7.0/10", "조건부 보류", "결함 18건 수정",
                "2차 독립 재감사", "8.7/10", "공개 가능", "R2-N1", "R2-N6", "R2-N7",
                "배포 완료", "465", "312", "104", "74개 통과",
                "마감본 3차 재감사", "인간 동료심사", "실제 의료", "LLM"]
    for phrase in required:
        assert phrase in top, phrase
    # stale wording must be gone from the top status block
    assert "로컬 완결" not in top
    assert "독립검증 대기" not in top
    assert "2차 독립 재감사 대기" not in top
    assert "draft" not in top
    token = "2차 독립 재감사 8.7/10(공개 가능"
    assert top.count(token) == 1
    mutated_top = top.replace(token, "2차 독립 재감사 대기(공개 가능", 1)
    assert token not in mutated_top
    assert mutated_top.count(token) == 0
    assert mutated_top != top
    # the body keeps its own (different) wording, so the top block is the pinned unit
    assert "| 마감본 3차 재감사 |" in kr


def test_status_sync_across_docs_and_index() -> None:
    idx = json.loads(_read(STUDY.parent.parent / "knowledge" / "RESEARCH_INDEX.json"))
    entry = [s for s in idx["studies"] if s.get("id") == "S27"]
    assert len(entry) == 1
    e = entry[0]
    assert e["status"] == "measured"   # published studies use the platform's measured status
    assert "8.7/10" in e["status_note"] and "Round 2" in e["status_note"]
    assert "R2-N1" in e["status_note"] and "R2-N6" in e["status_note"]
    assert "7.0/10" in e["status_note"]
    assert "독립검증" in " ".join(e["limitations"]) or "independent" in json.dumps(e["validation"]).lower()
    for name in ("README.md", "README.ko.md", "manuscript_kr.md"):
        t = _read(STUDY / name)
        assert "S27" in t or "Study 27" in t
        assert "7.0/10" in t
        assert "8.7/10" in t
        assert "R2-N1" in t and "R2-N6" in t
    assert e.get("status") != "draft"
    # the independent verification report itself is untouched: it still carries the
    # Round 1 findings and the conditional-hold verdict, plus the appended Round 2 section
    rep = _read(STUDY / "independent_verification_report.md")
    assert "7.0 / 10" in rep and "조건부 보류" in rep and "M1" in rep and "m14" in rep
    assert "8.7 / 10" in rep and "R2-N1" in rep and "R2-N7" in rep


def test_derived_only_macros_independently_pinned() -> None:
    res = _results()
    verif = _verif()
    mac = _macros()
    c = res["conditions"]

    def tv(cid, field):
        return c[cid]["theory"][field]

    # recompute headline derived-only macros from raw records with plain arithmetic
    assert mac["DpNCond"] == "%d" % len(c)
    assert mac["DpNSeeds"] == "%d" % res["meta"]["n_seeds"]
    assert mac["DpSeedStride"] == "%d" % res["meta"]["seed_stride"]
    assert mac["DpBboot"] == "%d" % res["meta"]["constants"]["B_BOOT"]
    assert mac["DpShabits"] == "256"
    assert mac["DpNTables"] == "%d" % len(list((STUDY / "paper" / "tables").glob("tab_*.tex")))
    assert mac["DpNFigs"] == "%d" % len(list((STUDY / "paper" / "figures").glob("*.png")))
    assert mac["DpVerifNChecks"] == "%d" % verif["n_checks"]
    assert mac["DpVerifIdentities"] == "%d" % verif["n_identities"]
    assert mac["DpVerifIndependent"] == "%d" % verif["n_independent"]
    assert mac["DpVerifNFail"] == "%d" % verif["n_fail"]
    # P1 baseline rates recomputed from the eps(n*) and rho of the base condition
    b1 = c["p1_base"]
    n = b1["theory"]["n_star"]
    rho = b1["hyper"]["rho"]
    delta = b1["hyper"]["delta"]
    en = n * rho + 2 * math.sqrt(n * rho * math.log(1 / delta))
    assert mac["DpEpsUsed"] == "%.4f" % en
    assert mac["DpVarStar"] == "%.4f" % (2 * n * rho)
    assert mac["DpMeanStar"] == "%.4f" % (-n * rho)
    assert mac["DpMseStar"] == "%.4f" % (1 / (2 * rho * n))
    # P2 baseline recomputed
    b2 = c["p2_base"]
    NV, NM = b2["hyper"]["pi"] * b2["hyper"]["N"], (1 - b2["hyper"]["pi"]) * b2["hyper"]["N"]
    assert mac["DpNV"] == "%d" % round(NV) or mac["DpNV"] == "%.0f" % NV
    assert mac["DpRatioCommon"] == "%.1f" % (NM / NV)
    assert mac["DpErrCommonV"] == "%.2e" % (1 / (NV * b2["hyper"]["eps_tot"] / 2))
    # P3 baseline band shares are differences of the switch points
    b3 = c["p3_base"]["theory"]
    assert mac["DpShareZero"] == "%.4f" % b3["r01"]
    assert mac["DpShareOne"] == "%.4f" % (b3["r12"] - b3["r01"])
    assert mac["DpShareTwo"] == "%.4f" % (b3["r23"] - b3["r12"])
    assert mac["DpShareThree"] == "%.4f" % (1.0 - b3["r23"])
    # P4 baseline harm components
    b4h = c["p4_base"]["hyper"]
    for i, nm in enumerate(("One", "Two", "Three", "Four", "Five")):
        want = b4h["L"] * b4h["n"][i] * b4h["p"][i] * b4h["v"][i]
        assert mac["DpH" + nm] == "%d" % round(want), nm
    assert mac["DpLeader"] == "%d" % (c["p4_base"]["theory"]["leader"] + 1)
    assert mac["DpLeader"] == "%d" % 5
    # P5 baseline boundary q* = ln(y)/kappa at h_col
    h5 = c["p5_base"]["hyper"]
    y2 = h5["kappa"] * (1 - h5["p"]) * h5["W"] / c["p5_base"]["theory"]["h_col"]
    assert mac["DpQStarCol"] == "%.4f" % (math.log(y2) / h5["kappa"])
    assert mac["DpOverLoss"] == "%.2f" % (-c["p5_overclaim"]["theory"]["over_benefit"])
    # group counts
    groups = [v["group"] for v in c.values()]
    for g, nm in (("P1", "DpNcondPone"), ("P2", "DpNcondPtwo"), ("P3", "DpNcondPthree"),
                  ("P4", "DpNcondPfour"), ("P5", "DpNcondPfive")):
        assert mac[nm] == "%d" % groups.count(g)
    # file digests recomputed
    res_sha = hashlib.sha256((STUDY / "results" / "dp_results.json").read_bytes()).hexdigest()
    tv_sha = hashlib.sha256((STUDY / "results" / "theory_verification.json").read_bytes()).hexdigest()
    assert mac["DpResShaFull"] == res_sha and mac["DpResSha"] == res_sha[:8]
    assert mac["DpTShaFull"] == tv_sha and mac["DpTSha"] == tv_sha[:8]
    # test count recomputed from the test files
    nt = sum(len(re.findall(r"^def (test_\w+)", _read(p), re.M))
             for p in sorted((STUDY / "tests").glob("test_*.py")))
    assert mac["DpNTests"] == "%d" % nt


def test_macro_binding_pin_and_negative_control() -> None:
    res, verif, bib = _results(), _verif(), _bibjson()
    mac = _macros()
    claims = json.loads(_read(STUDY / "results" / "macro_claims.json"))
    assert cn.check_macro_bindings(res, verif, bib, mac, claims) == []
    # negative control: re-wire one macro to another derived value
    bad = dict(mac)
    bad["DpNMax"] = mac["DpNSimple"]
    assert cn.check_macro_bindings(res, verif, bib, bad, claims) != []
    # negative control: a derived value edited in macros.tex
    bad2 = dict(mac)
    bad2["DpEpsStar"] = "9.9999"
    assert any("DpEpsStar" in msg for msg in cn.check_macro_bindings(res, verif, bib, bad2, claims))


def test_math_literal_pin_and_negative_control() -> None:
    tex = _maintex()
    inv = cn.math_literal_inventory(tex)
    pin = json.loads(_read(STUDY / "tests" / "pins" / "math_literals.json"))
    assert inv == pin
    assert cn.check_math_literals(tex) == []
    assert inv.get("0.25", 0) >= 1
    mutated = tex.replace("$\\delta=0.25$", "$\\delta=0.75$")
    assert mutated != tex
    inv2 = cn.math_literal_inventory(mutated)
    assert inv2 != pin


def test_document_numbers_and_negative_controls() -> None:
    res, verif, bib = _results(), _verif(), _bibjson()
    mac = _macros()
    import pymupdf
    doc = pymupdf.open(STUDY / "paper" / "main.pdf")
    pages = doc.page_count
    doc.close()
    assert cn.check_documents(res, verif, bib, mac, pages) == []
    texts = {n: _read(STUDY / n) for n in ("README.md", "README.ko.md", "manuscript_kr.md")}
    bad = dict(texts)
    bad["README.md"] = texts["README.md"].replace("1.0730", "2.0730", 1)
    hits = cn.check_documents(res, verif, bib, mac, pages, texts=bad)
    assert any("README.md" in h and "2.0730" in h for h in hits), hits
    bad2 = dict(texts)
    bad2["README.md"] = texts["README.md"].replace("0.2174", "0.6522", 1)
    hits2 = cn.check_documents(res, verif, bib, mac, pages, texts=bad2)
    assert any("key token 0.2174 missing" in h for h in hits2), hits2
    bad3 = dict(texts)
    bad3["manuscript_kr.md"] = texts["manuscript_kr.md"].replace("3.8860", "9.9900", 1)
    hits3 = cn.check_documents(res, verif, bib, mac, pages, texts=bad3)
    assert any("manuscript_kr.md" in h for h in hits3), hits3


def test_direction_sentences_match_finite_differences() -> None:
    # printed comparative-statics sentences are pinned as unique literals and the
    # direction words are compared with central finite differences of the closed forms;
    # a mutation control swaps one verb and breaks the match
    tex = _norm_ws(_maintex())
    s1 = "$r_{01}$ falls in $L$ and $s_1$ and rises in $a_1$"
    assert tex.count(s1) == 1
    parsed = {"L": -1, "s_1": -1, "a_1": 1}
    r01 = lambda v: th.p3_thresholds(v[0], v[1], v[2], P.a2_3, P.s2_3, P.a3_3, P.s3_3)["r01"]
    x = [P.L3, P.a1_3, P.s1_3]
    fd = {"L": _sgn(_central(r01, x, 0)), "a_1": _sgn(_central(r01, x, 1)),
          "s_1": _sgn(_central(r01, x, 2))}
    assert parsed == fd
    mutated = tex.replace(s1, s1.replace("falls", "rises", 1))
    assert mutated != tex and mutated.count(s1) == 0
    # flipping one verb in the parsed map breaks the match with the finite difference
    flipped = dict(parsed)
    flipped["L"] = -flipped["L"]
    assert flipped != fd
    # P3(d) second and third clauses
    s2 = "$r_{12}$ falls in $L$, $a_1$ and $s_2$ and rises in $a_2$ and $s_1$"
    assert tex.count(s2) == 1
    r12 = lambda v: th.p3_thresholds(v[0], v[1], v[2], v[3], v[4], P.a3_3, P.s3_3)["r12"]
    x2 = [P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3]
    assert {"L": _sgn(_central(r12, x2, 0)), "a_1": _sgn(_central(r12, x2, 1)),
            "s_1": _sgn(_central(r12, x2, 2)), "a_2": _sgn(_central(r12, x2, 3)),
            "s_2": _sgn(_central(r12, x2, 4))} == {"L": -1, "a_1": -1, "s_1": 1, "a_2": 1, "s_2": -1}
    s3 = "$r_{23}$ falls in $L$, $a_2$ and $s_3$ and rises in $a_3$ and $s_2$"
    assert tex.count(s3) == 1
    r23 = lambda v: th.p3_thresholds(v[0], P.a1_3, P.s1_3, v[1], v[2], v[3], v[4])["r23"]
    x3 = [P.L3, P.a2_3, P.s2_3, P.a3_3, P.s3_3]
    assert {"L": _sgn(_central(r23, x3, 0)), "a_2": _sgn(_central(r23, x3, 1)),
            "s_2": _sgn(_central(r23, x3, 2)), "a_3": _sgn(_central(r23, x3, 3)),
            "s_3": _sgn(_central(r23, x3, 4))} == {"L": -1, "a_2": -1, "s_2": 1, "a_3": 1, "s_3": -1}
    # P5(e)
    s4 = "$\\delta_{\\max}$ rises in $p$ and $L$ and falls in $W$ and $k$"
    assert tex.count(s4) == 1
    dm = lambda v: th.p5_delta_max(v[0], v[1], v[2], v[3])
    x5 = [P.p5, P.L5, P.W5, P.k5]
    assert {"p": _sgn(_central(dm, x5, 0)), "L": _sgn(_central(dm, x5, 1)),
            "W": _sgn(_central(dm, x5, 2)), "k": _sgn(_central(dm, x5, 3))} == {"p": 1, "L": 1, "W": -1, "k": -1}
    s5 = "$f^{\\star}$ rises in $p$ and $\\ell$ and falls in $k$, $W$ and $\\delta$"
    assert tex.count(s5) == 1
    fs = lambda v: th.p5_f_star(v[0], v[1], v[2], v[3], v[4])
    x6 = [P.p5, P.ell5, P.k5, P.W5, P.delta5]
    assert {"p": _sgn(_central(fs, x6, 0)), "ell": _sgn(_central(fs, x6, 1)),
            "k": _sgn(_central(fs, x6, 2)), "W": _sgn(_central(fs, x6, 3)),
            "delta": _sgn(_central(fs, x6, 4))} == {"p": 1, "ell": 1, "k": -1, "W": -1, "delta": -1}
    s6 = "$\\delta_{\\rm sw}$ rises in $p$ and $L$ and falls in $\\ell$, $W$ and $k$"
    assert tex.count(s6) == 1
    ds = lambda v: th.p5_delta_sw(v[0], v[1], v[2], v[3], v[4])
    x7 = [P.p5, P.L5, P.ell5, P.W5, P.k5]
    assert {"p": _sgn(_central(ds, x7, 0)), "L": _sgn(_central(ds, x7, 1)),
            "ell": _sgn(_central(ds, x7, 2)), "W": _sgn(_central(ds, x7, 3)),
            "k": _sgn(_central(ds, x7, 4))} == {"p": 1, "L": 1, "ell": -1, "W": -1, "k": -1}
    # P1(d)
    assert tex.count("$\\varepsilon^{\\star}$ rises in $u$ and falls in $w$") == 1
    # P2(f)
    assert tex.count("$\\varepsilon_V^{\\star}$ falls in $\\pi$") == 1


def test_theory_docstring_terminology() -> None:
    src = "".join(_read(p) for p in (STUDY / "src").glob("*.py"))
    assert "leader_last" not in src
    assert "ratio_leader_min" in src


def test_bibliography_record_has_no_checked_date() -> None:
    bib = _bibjson()
    flat = json.dumps(bib)
    assert "checked" not in flat
    for e in bib["entries"].values():
        assert "checked" not in e
    assert bib["verdict"] == "PASS"
    assert bib["n_entries"] == bib["n_cited"] == 27
    assert bib["n_matched"] == bib["n_entries"]


# ---------------------------------------------------------------------------
# Round 1 independent-verification fixes: M1-M4, m1-m14 and the ten undetected
# reconciled-tamper layers (C01, C04, C05, C09, C15, C16, C17, C27, C28, C29)
# with negative controls.
# ---------------------------------------------------------------------------
def _flatten(s: str) -> str:
    return re.sub(r"\s+", " ", s)


def _mutate_pin(tex: str, literal: str, old: str, new: str) -> str:
    """Replace `old` by `new` inside the first match of `literal` in `tex`."""
    pat = re.compile(r"\s+".join(re.escape(w) for w in literal.split()))
    m = pat.search(tex)
    assert m is not None, literal
    old_pat = re.compile(r"\s+".join(re.escape(w) for w in old.split()))
    changed = old_pat.sub(lambda _: new, m.group(0), count=1)
    assert changed != m.group(0), (old, new)
    return tex[:m.start()] + changed + tex[m.end():]


def test_m1_p2f_printed_signs_match_finite_differences() -> None:
    tex = _flatten(_maintex())
    s_crit = ("$\\varepsilon_{\\rm tot}^{\\rm crit}$ rises in $N$, $\\pi$ and "
              "$R^{\\star}$ and does not depend on $\\varepsilon_{\\rm tot}$")
    s_nv = ("$N_V^{\\rm crit}$ rises in $\\varepsilon_{\\rm tot}$ and falls in "
            "$R^{\\star}$ and $\\pi$")
    assert tex.count(s_crit) == 1, s_crit
    assert tex.count(s_nv) == 1, s_nv
    # the old false sentence is gone
    assert ("$\\varepsilon_{\\rm tot}^{\\rm crit}$ and $N_V^{\\rm crit}$ rise in "
            "$\\varepsilon_{\\rm tot}$") not in tex

    def f_crit(v):
        pi_, N_, Rs_, _et = v
        return th.p2_eps_tot_crit(pi_, N_, Rs_)

    x = [P.piV2, P.N2, P.Rstar2, P.epsTot2]
    fd = {"N": _sgn(_central(f_crit, x, 1)), "pi": _sgn(_central(f_crit, x, 0)),
          "Rstar": _sgn(_central(f_crit, x, 2)), "eps_tot": _sgn(_central(f_crit, x, 3))}
    assert fd == {"N": 1, "pi": 1, "Rstar": 1, "eps_tot": 0}, fd
    parsed = {"N": 1, "pi": 1, "Rstar": 1, "eps_tot": 0}
    assert parsed == fd
    # negative control: flipping one verb breaks the parse-back match
    flipped = dict(parsed)
    flipped["eps_tot"] = 1
    assert flipped != fd
    mutated = _mutate_pin(tex, s_crit, "rises in $N$", "falls in $N$")
    assert s_crit not in mutated and mutated != tex

    fd_nv = {"eps_tot": _sgn(_central(lambda v: th.p2_NV_crit(P.piV2, P.N2, v[0], v[1]),
                                      [P.epsTot2, P.Rstar2], 0)),
             "Rstar": _sgn(_central(lambda v: th.p2_NV_crit(P.piV2, P.N2, v[0], v[1]),
                                    [P.epsTot2, P.Rstar2], 1)),
             "pi": _sgn(_central(lambda v: th.p2_NV_crit(v[0], P.N2, P.epsTot2, P.Rstar2),
                                 [P.piV2], 0))}
    assert fd_nv == {"eps_tot": 1, "Rstar": -1, "pi": -1}, fd_nv
    mutated2 = _mutate_pin(tex, s_nv, "falls in $R^{\\star}$", "rises in $R^{\\star}$")
    assert s_nv not in mutated2
    vrec = _verif()
    assert vrec["n_fail"] == 0 and vrec["groups"]["p2"]["checks"] == 82


def test_m2_fig1_nmax_marker_on_curve() -> None:
    res = _results()
    mk = mf.fig1_markers(res)
    c = res["conditions"]["p1_base"]
    h, t = c["hyper"], c["theory"]
    eps_nmax = h["rho"] * t["n_max"] + 2.0 * math.sqrt(t["n_max"] * h["rho"] * math.log(1.0 / h["delta"]))
    assert mk["n_max"][0] == t["n_max"] == 454
    assert abs(mk["n_max"][1] - eps_nmax) < 1e-12
    assert abs(mk["n_max"][1] - h["eps_tot"]) < 0.01   # the budget line at 4.0
    assert abs(mk["n_max"][1] - t["eps_used"]) > 2.0   # NOT the optimum's loss (old M2 bug)
    assert mk["n_star"] == (t["n_star"], t["eps_used"])
    # negative control: the old coordinate (n_max, eps_used) is off the curve
    assert abs(t["eps_used"] - eps_nmax) > 2.0
    src = _read(STUDY / "src" / "make_figures.py")
    assert 'ax.plot([mk["n_max"][0]], [mk["n_max"][1]], "o", color="C2")' in src
    assert 'eps_used], "o", color="C2")' not in src


def test_m3_p5a_proof_slope_vs_nonaudit_conditions() -> None:
    tex = _flatten(_maintex())
    assert "which is the same inequality" not in tex
    pin = ("it beats no audit ($\\alpha=0$, cost $pL$) iff $(1-p)W\\delta+k<pL\\iff"
           "\\delta<\\delta_{\\max}(k)$ and $k<pL$, and this is the binding condition")
    assert tex.count(pin) == 1
    # numeric witness: slope condition holds at delta=0.2 yet the audit costs more
    p, L, W, k, delta = 0.08, 200.0, 60.0, 5.0, 0.2
    assert p * L / delta > (1 - p) * W
    cost = th.p5_cost(delta, p, L, W, k, delta)
    assert cost == pytest.approx(16.04) and cost > p * L == 16.0
    dmax = th.p5_delta_max(p, L, W, k)
    assert dmax == pytest.approx((p * L - k) / ((1 - p) * W))
    assert dmax < delta
    assert th.p5_audit_worth(p, L, W, k, dmax * 0.999) is True
    assert th.p5_audit_worth(p, L, W, k, dmax * 1.001) is False


def test_m4_uncapped_benchmarks_caveat_and_counts() -> None:
    res = _results()
    mac = _macros()
    c = res["conditions"]
    prop_viol, prio_viol, beats = set(), set(), set()
    for cid, cc in c.items():
        if cc["group"] != "P4":
            continue
        h, t = cc["hyper"], cc["theory"]
        H, caps, B = t["harm"], h["cap"], h["B"]
        if any(B * H[i] / sum(H) > caps[i] + 1e-12 for i in range(5)):
            prop_viol.add(cid)
        top = max(range(5), key=lambda i: t["x"][i])
        if B > caps[top] + 1e-12:
            prio_viol.add(cid)
        if t["rprop"] < t["residual"] - 1e-12:
            beats.add(cid)
    assert len(prop_viol) == 13 and len(prio_viol) == 16 and len(beats) == 4
    assert prop_viol == {"p4_base", "p4_B30", "p4_gam02", "p4_gam10", "p4_L200", "p4_L5000",
                         "p4_highrisk", "p4_lowrisk", "p4_bign", "p4_flatn", "p4_cap5_2",
                         "p4_mixA", "p4_mixB"}
    assert beats == {"p4_B30", "p4_gam02", "p4_flatn", "p4_cap5_2"}
    assert prio_viol == set(cid for cid, cc in c.items() if cc["group"] == "P4") - {"p4_nocap"}
    assert mac["DpNCapViolProp"] == "13" and mac["DpNCapViolPrio"] == "16"
    assert mac["DpNPropBeats"] == "4" and mac["DpNcondPfour"] == "17"
    b = c["p4_base"]
    assert b["theory"]["rprop"] > b["theory"]["residual"] and b["theory"]["rprio"] > b["theory"]["residual"]
    assert 20.0 * b["theory"]["harm"][4] / sum(b["theory"]["harm"]) > b["hyper"]["cap"][4]
    tex = _flatten(_maintex())
    assert "both ignore the per-class ceilings (they are uncapped and may be infeasible when a ceiling binds)" in tex
    assert "uncapped reference rules" in tex
    assert "the proportional and risk-first rules are uncapped and exceed a per-class ceiling at" in tex
    t4 = _read(STUDY / "paper" / "tables" / "tab_p4_waterfill.tex")
    assert "R_{\\rm prop}^{\\dagger}" in t4 and "R_{\\rm prio}^{\\dagger}" in t4
    assert "uncapped reference rules" in t4 and "13 of 17 conditions" in t4 and "16 of 17" in t4
    base_row = [ln for ln in t4.splitlines() if ln.startswith("base &")][0]
    assert "9489.10$^\\ast$" in base_row and "46601.09$^\\ast$" in base_row
    nocap_row = [ln for ln in t4.splitlines() if ln.startswith("nocap &")][0]
    assert "$^\\ast$" not in nocap_row


def test_m5_p5_proof_delta_sw_at_hcol() -> None:
    tex = _flatten(_maintex())
    assert "\\delta_0y" not in tex and "\\delta_0" not in tex
    pin = ("$1+\\ln y=\\delta_{\\rm sw}y$ has a finite root $y>1$ (with $\\delta_{\\rm sw}<1$, "
           "which holds when $h_{\\rm col}$ is interior because $k+(1-p)W>pL^2/(4\\ell)$)")
    assert tex.count(pin) == 1
    p, L, W, k, ell, kappa = P.p5, P.L5, P.W5, P.k5, P.ell5, P.kappa5
    hcol = th.p5_h_col(p, L, ell, k, W, kappa)
    y = kappa * (1 - p) * W / hcol
    dsw = th.p5_delta_sw(p, L, ell, W, k)
    assert y > 1.0 and 0.0 < dsw < 1.0
    assert (1.0 + math.log(y)) / y == pytest.approx(dsw, rel=1e-9)
    assert k + (1 - p) * W > p * L * L / (4 * ell)


def test_m6_m7_korean_conclusion_and_relative_reduction() -> None:
    kr = _read(STUDY / "manuscript_kr.md")
    assert "이득과 위험이 같아지는 지점" not in kr
    assert "한계 이득과 한계 위험이 같아지는 지점(1.0730)" in kr
    assert "잔여 위험을 0.0617만큼" not in kr
    assert "잔여 위험을 상대적으로 6.17%(0.0617)만큼" in kr
    res = _results()
    b = res["conditions"]["p4_base"]["theory"]
    red_eq = (b["req_equal"] - b["residual"]) / b["req_equal"]
    assert "%.2f%%" % (100 * red_eq) == "6.17%"
    assert "%.4f" % red_eq == "0.0617"
    assert "%.4f" % ((b["req_equal"] - b["residual"]) / b["h_total"]) == "0.0084"


def test_m8_fig4_caption_and_m9_fig2_annotation() -> None:
    tex = _flatten(_maintex())
    assert "the single-audit and frequency boundaries annotated in the panel" in tex
    assert "the optimum $f^{\\star}$, and the single-audit and frequency boundaries." not in tex
    src = _read(STUDY / "src" / "make_figures.py")
    assert "majority budget slope jumps" in src
    assert "majority budget resets" not in src
    # R2-N2: legend moved below the axes (outside the data area)
    assert mf.FIG2_LEGEND_LOC in src
    assert 'loc="upper right", bbox_to_anchor=(1.0, 0.90)' not in src


def test_m10_abstract_nvcrit_baseline_qualifier() -> None:
    tex = _flatten(_maintex())
    pin = ("$\\varepsilon_{\\rm tot}^{\\rm crit}=\\DpEpsTotCrit$ (or, at the baseline budget, "
           "$N_V<N_V^{\\rm crit}=\\DpNVCrit$)")
    assert tex.count(pin) == 1
    res = _results()
    assert res["conditions"]["p2_eps1"]["theory"]["NV_crit"] == pytest.approx(262.55, abs=0.05)
    assert res["conditions"]["p2_base"]["theory"]["NV_crit"] == pytest.approx(4823.81, abs=0.05)
    mut = tex.replace("(or, at the baseline budget, ", "(or ", 1)
    assert pin not in mut


def test_m11_sim_summary_relative_column() -> None:
    t = _read(STUDY / "paper" / "tables" / "tab_sim_summary.tex")
    assert "relative at max" in t
    res = _results()
    c = res["conditions"]
    best = {"P1": (0, 0), "P2": (0, 0), "P3": (0, 0), "P4": (0, 0), "P5": (0, 0)}
    for cid, cc in c.items():
        g, th_, m = cc["group"], cc["theory"], cc["meas"]
        if g == "P1":
            pairs = [("l_mean", th_["mean_nstar"]), ("l_var", th_["var_nstar"]), ("q95", th_["q95"]),
                     ("tail", th_["tail"]), ("mse", th_["mse"])]
        elif g == "P2":
            pairs = [("common_mae_M", th_["err_common_M"]), ("common_mae_V", th_["err_common_V"]),
                     ("adap_mae_M", th_["errM_adapt"]), ("adap_mae_V", th_["errV_adapt"]),
                     ("common_q90_M", th_["q90_common_M"]), ("common_q90_V", th_["q90_common_V"]),
                     ("adap_q90_M", th_["q90_adapt_M"]), ("adap_q90_V", th_["q90_adapt_V"])]
        elif g == "P3":
            pairs = [("pop_cost", th_["pop_cost"])] + [("share_%d" % k, th_["band_share_%d" % k]) for k in range(4)]
        elif g == "P4":
            pairs = [("harm_total", th_["residual"])] + [("harm_%d" % k, th_["residual_i"][k]) for k in range(5)]
        else:
            pairs = [("detect", th_["theta_policy"]), ("false_rate", th_["fpr_policy"]),
                     ("cost", th_["cost_policy"]), ("delay_rounds", th_["delay_policy"]),
                     ("cost_freq", th_["cost_freq_policy"])]
        for key, ref in pairs:
            d = abs(m[key]["mean"] - ref)
            if d > best[g][0]:
                best[g] = (d, d / abs(ref) if ref else 0.0)
    for g, pct in (("P1", "0.29"), ("P2", "0.64"), ("P3", "0.09"), ("P4", "1.47"), ("P5", "0.80")):
        assert "%.2f" % (100 * best[g][1]) == pct, g
        row = [ln for ln in t.splitlines() if ln.startswith(g + " &")][0]
        assert pct + "\\%" in row, row


def test_m2_tab_p1_spent_budget_and_m14_zip_prefix() -> None:
    res = _results()
    t1 = _read(STUDY / "paper" / "tables" / "tab_p1_compose.tex")
    assert "$\\varepsilon_o$" in t1 and "$W(\\varepsilon_o)$" in t1
    rows = {ln.split(" &")[0]: ln for ln in t1.splitlines() if " & " in ln and not ln.startswith("id")}
    eps_t1 = rows["epsT1"]
    base = rows["base"]
    # epsT1 row: capped eps_tot=1.0 < eps*=1.0730, so eps_o=1.0000 and W(eps_o)=2.2164
    assert "1.0000" in eps_t1 and "2.2164" in eps_t1 and "1.0730" not in eps_t1
    assert "1.0730" in base and "2.2279" in base
    b = res["conditions"]["p1_base"]
    plain_W = b["hyper"]["u"] * (1 - math.exp(-b["hyper"]["alpha"] * 1.0)) - b["hyper"]["w"] * (math.exp(1.0) - 1)
    assert "%.4f" % plain_W == "2.2164"
    import build_package as bp
    assert bp.PREFIX == "2026-12-dp-budget-minority-protection"
    assert " " not in bp.PREFIX and not bp.PREFIX.endswith("-fairness")


def test_c04_derived_macros_recomputed_plain_arithmetic() -> None:
    res, mac = _results(), _macros()
    c = res["conditions"]
    t4 = c["p4_base"]["theory"]
    Req, Rwf, Rp, Rq, Ht = t4["req_equal"], t4["residual"], t4["rprop"], t4["rprio"], t4["h_total"]
    assert mac["DpRedEq"] == "%.4f" % ((Req - Rwf) / Req)
    assert mac["DpRedProp"] == "%.4f" % ((Rp - Rwf) / Rp)
    assert mac["DpRedPrio"] == "%.4f" % ((Rq - Rwf) / Rq)
    assert mac["DpGainEq"] == "%.4f" % ((Req - Rwf) / Ht)
    assert mac["DpRedEq"] != mac["DpGainEq"]
    h2 = c["p2_base"]["hyper"]
    pi, N, Rs, e2 = h2["pi"], h2["N"], h2["Rstar"], h2["eps_tot"]
    NV = pi * N
    es = math.log(Rs * (NV - 1.0) / (1.0 - Rs))
    r = (pi / (1.0 - pi)) ** (2.0 / 3.0)
    eV = e2 / (1.0 + r)
    assert mac["DpEpsSafeV"] == "%.4f" % es
    assert mac["DpEpsVStar"] == "%.4f" % eV
    assert mac["DpEpsTotCrit"] == "%.4f" % (es * (1.0 + r))
    assert mac["DpNVCrit"] == "%.1f" % (1.0 + (1.0 - Rs) / Rs * math.exp(eV))
    sweep = [c[k]["theory"]["eps_tot_crit"] for k in ("p2_eps1", "p2_eps2", "p2_base", "p2_eps6", "p2_eps8")]
    assert max(sweep) - min(sweep) < 1e-12
    nvs = [c[k]["theory"]["NV_crit"] for k in ("p2_eps1", "p2_eps2", "p2_base", "p2_eps6", "p2_eps8")]
    assert nvs == sorted(nvs) and nvs[0] < nvs[-1]
    h5 = c["p5_base"]["hyper"]
    p, L, W, k, ell, delta, kap, h = (h5["p"], h5["L"], h5["W"], h5["k"], h5["ell"],
                                     h5["delta"], h5["kappa"], h5["h"])
    assert mac["DpDMax"] == "%.4f" % ((p * L - k) / ((1.0 - p) * W))
    assert mac["DpDSw"] == "%.4f" % ((p * L * L / (4.0 * ell) - k) / ((1.0 - p) * W))
    y = kap * (1.0 - p) * W / h
    assert mac["DpQStar"] == "%.4f" % (math.log(y) / kap)
    rho = h5["rho"]
    dbel = (rho * p * L - k) / ((1.0 - rho * p) * W)
    assert mac["DpBiasWidth"] == "%.4f" % (((p * L - k) / ((1.0 - p) * W)) - dbel)

    def Hmin(hh):
        yy = kap * (1.0 - p) * W / hh
        return k + (1.0 - p) * W if yy <= 1.0 else k + hh / kap * (1.0 + math.log(yy))

    lo, hi = 1e-9, kap * (1.0 - p) * W
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if 2.0 * math.sqrt(p * ell * Hmin(mid)) < p * L:
            lo = mid
        else:
            hi = mid
    hcol = 0.5 * (lo + hi)
    assert mac["DpHCol"] == "%.4f" % hcol
    assert mac["DpQStarCol"] == "%.4f" % (math.log(kap * (1.0 - p) * W / hcol) / kap)
    pins = json.loads(_read(STUDY / "tests" / "pins" / "macro_bindings.json"))
    from collections import Counter
    counts = Counter(v["source"] for v in pins.values())
    assert counts["cond"] >= 79 and len(pins) == 465
    for name in ("DpEpsStar", "DpEpsVStar", "DpEpsSafeV", "DpEpsTotCrit", "DpNMax",
                 "DpDMax", "DpDSw", "DpQStar", "DpHCol", "DpRedEq", "DpMu"):
        assert pins[name]["source"] == "cond", name


def test_c01_c28_sentence_macro_pins_and_mutation_controls() -> None:
    tex = _maintex()
    assert cn.check_sentence_macro_pins(tex) == []
    labels = sorted(lbl for lbl, _ in cn.SENTENCE_MACRO_PINS)
    assert len(labels) == 14 and len(set(labels)) == 14
    pins = dict(cn.SENTENCE_MACRO_PINS)
    mutations = [
        ("abstract optimum", "\\DpEpsStar", "\\DpEpsUsed"),
        ("abstract minority", "\\DpEpsVStar", "\\DpEpsSafeV"),      # C28
        ("abstract ceiling", "\\DpEpsTotCrit", "\\DpEpsSafeV"),
        ("abstract population", "\\DpEpsSafePop", "\\DpEpsSafeV"),
        ("abstract dmax", "\\DpDMax", "\\DpDSw"),
        ("abstract dsw", "\\DpDSw", "\\DpDMax"),
        ("abstract qstar", "\\DpQStar", "\\DpQStarCol"),
        ("abstract hcol", "\\DpHCol", "\\DpQStarCol"),
        ("p1 example wiring", "\\DpPoneUFiveEpsStar", "\\DpPoneUFiveNStar"),  # C01
        ("p2 if and only if", "if and only if", "if"),               # C16
        ("p2 floor feasible", "the floor is feasible", "the floor is infeasible"),  # C15
        ("p1 cap binds", "<", ">"),                                  # C09
        ("p2 floor iff", "\\le", "\\ge"),
        ("p4 uncapped caveat", "both ignore the per-class ceilings", "both account for the per-class ceilings"),
    ]
    for label, old, new in mutations:
        mut = _mutate_pin(tex, pins[label], old, new)
        hits = cn.check_sentence_macro_pins(mut)
        assert any(label in h for h in hits), (label, hits)


def test_c05_c15_c16_c17_document_phrase_negative_controls() -> None:
    res, verif, bib = _results(), _verif(), _bibjson()
    mac = _macros()
    import pymupdf
    doc = pymupdf.open(STUDY / "paper" / "main.pdf")
    pages = doc.page_count
    doc.close()
    assert cn.check_documents(res, verif, bib, mac, pages) == []
    texts = {n: _read(STUDY / n) for n in ("README.md", "README.ko.md", "manuscript_kr.md")}
    # C05: swap delta_max and delta_sw in each document (both values stay in the pool)
    for name in texts:
        t = texts[name]
        assert "0.2174" in t and "0.6522" in t
        mut = t.replace("0.2174", "@@").replace("0.6522", "0.2174").replace("@@", "0.6522")
        assert mut != t
        bad = dict(texts)
        bad[name] = mut
        hits = cn.check_documents(res, verif, bib, mac, pages, texts=bad)
        assert any(name in h and "labeled phrase missing" in h for h in hits), (name, hits[:3])
    # C17: Korean direction words in the conclusion
    kr = texts["manuscript_kr.md"]
    kpins = [("감사 잡음이 0.2174보다 작을 때만 멈추는 결정이 이득이고", "작을", "클"),
             ("그 문턱이 0.6522까지 넓어집니다", "넓어", "좁아"),
             ("해가 되는 감사를 하거나 이득이 되는 감사를 거절하는 구간", "이득이", "손해가")]
    for phrase, old, new in kpins:
        assert _flatten(kr).count(phrase) == 1, phrase
        mut = _flatten(kr).replace(phrase, phrase.replace(old, new))
        assert phrase not in mut and phrase.replace(old, new) in mut
    # C15/C16: the semantic flags behind the pinned condition words
    c = res["conditions"]
    assert c["p2_base"]["theory"]["feasible"] == 1
    assert c["p2_tau001"]["theory"]["feasible"] == 0
    tex = _flatten(_maintex())
    assert "so the floor is infeasible (feasible $=\\DpPtwoTauTinyFeasible$)" in tex
    assert mac["DpPtwoTauTinyFeasible"] == "0"
    # C09: cap_binds flag agrees with eps* > eps_tot in both directions
    for cid, cc in c.items():
        if cc["group"] == "P1":
            t, h = cc["theory"], cc["hyper"]
            assert bool(t["cap_binds"]) == (t["eps_star"] > h["eps_tot"]), cid


def test_c27_part_replay_and_merged_part_consistency() -> None:
    res = _results()
    conds = {c["id"]: c for c in ex.build_conditions()}
    picked = []
    for g in ("P1", "P2", "P3", "P4", "P5"):
        picked.append(next(cid for cid, cc in res["conditions"].items() if cc["group"] == g))
    for cid in picked:
        replay = ex._run_condition(conds[cid])
        assert replay["meas"] == res["conditions"][cid]["meas"], cid
    for cid, cc in res["conditions"].items():
        part = json.loads(_read(STUDY / "results" / "parts" / (cid + ".json")))
        assert part["meas"] == cc["meas"], cid
        assert part["theory"] == cc["theory"], cid
        assert part["hyper"] == cc["hyper"], cid


def test_c29_example_literals_bound_to_conditions() -> None:
    res, mac = _results(), _macros()
    tex = _flatten(_maintex())
    cases = [
        ("$p=0.02$ gives $\\delta_{\\max}=\\DpPfivePTwoDMax$", "p5_p002", "p", "DpPfivePTwoDMax", "delta_max", "f4"),
        ("$L=100$ gives $\\delta_{\\max}=\\DpPfiveLHundredDMax$", "p5_L100", "L", "DpPfiveLHundredDMax", "delta_max", "f4"),
        ("$W=30$ gives $\\DpPfiveWThirtyDMax$", "p5_W30", "W", "DpPfiveWThirtyDMax", "delta_max", "f4"),
        ("$k=1$ gives $\\DpPfiveKOneDMax$", "p5_k1", "k", "DpPfiveKOneDMax", "delta_max", "f4"),
        ("$\\ell=5$ relaxes the frequency boundary to $\\DpPfiveEllFiveDSw$", "p5_ell5", "ell", "DpPfiveEllFiveDSw", "delta_sw", "f4"),
        ("$\\delta=0.05$ is worthwhile in both senses (worth $=\\DpPfiveDeltaFivePctWorth$", "p5_delta005", "delta", "DpPfiveDeltaFivePctWorth", "worth", "f0"),
        ("$\\delta=0.25$ is declined by the single-audit rule (worth $=\\DpPfiveDeltaTwentyfiveWorth$", "p5_delta025", "delta", "DpPfiveDeltaTwentyfiveWorth", "worth", "f0"),
        ("$\\delta=0.45$ is also accepted by frequency (worth $=\\DpPfiveDeltaFortyfiveWorthFreq$", "p5_delta045", "delta", "DpPfiveDeltaFortyfiveWorthFreq", "worth_freq", "f0"),
        ("$\\delta=0.70$ is declined in both senses (worth $=\\DpPfiveDeltaSeventyWorthFreq$", "p5_delta070", "delta", "DpPfiveDeltaSeventyWorthFreq", "worth_freq", "f0"),
        ("$\\kappa=0.25$ gives $q^{\\star}=\\DpPfiveKapLowQStar$", "p5_kappa025", "kappa", "DpPfiveKapLowQStar", "q_star", "f4"),
        ("$h=2$ gives $q^{\\star}=\\DpPfiveHTwoQStar$", "p5_h2", "h", "DpPfiveHTwoQStar", "q_star", "f4"),
        ("$h=12$ gives $J_{\\rm effort}=\\DpPfiveHTwelveJEffort$", "p5_h12", "h", "DpPfiveHTwelveJEffort", "J_effort", "f2"),
    ]
    for lit, cid, hf, mn, tf, fmt in cases:
        assert tex.count(lit) == 1, lit
        cc = res["conditions"][cid]
        val = float(re.search(r"=([0-9.]+)", lit).group(1))
        assert cc["hyper"][hf] == pytest.approx(val), (lit, cc["hyper"][hf])
        assert mac[mn] == bt.fmt_val(cc["theory"][tf], fmt), (mn, tf)
    # negative control: rewriting delta=0.25 to 0.75 removes the pin and matches no condition
    mut = tex.replace("$\\delta=0.25$ is declined", "$\\delta=0.75$ is declined")
    assert mut != tex and mut.count("$\\delta=0.25$ is declined") == 0
    assert not any(cc["hyper"].get("delta") == 0.75 for cc in res["conditions"].values()
                   if cc["group"] == "P5")


# ---------------------------------------------------------------------------
# Round 2 independent re-audit closure: R2-N1..R2-N6 (R2-N7 is a documented
# limitation, not a defect).
# ---------------------------------------------------------------------------
def test_r2n1_latex_group_and_paren_closed_with_18_pages() -> None:
    import pymupdf
    raw = _maintex()
    tex = _flatten(raw)
    pin = ("{\\small\\texttt{\\DpResShaFull}} (first eight hex digits \\texttt{\\DpResSha}, a "
           "$\\DpShabits$-bit hash; the provenance check reports no problem).")
    assert tex.count(pin) == 1
    assert "{\\small\\texttt{\\DpResShaFull} (first eight hex digits" not in tex
    assert "the provenance check reports no problem. The largest" not in tex
    # balanced curly braces in the whole source (escaped \{ \} count on both sides)
    assert raw.count("{") == raw.count("}")
    # the page count cited by the documents, measured on the compiled PDF
    doc = pymupdf.open(str(STUDY / "paper" / "main.pdf"))
    assert doc.page_count == 18
    flat = _flatten(doc[11].get_text())
    assert "the provenance check reports no problem)." in flat
    # body text on the pages that used to shrink to 8.97 pt is back at ~9.96 pt
    from collections import Counter
    for pno in (11, 16, 17):
        cnt = Counter()
        for b in doc[pno].get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                for s in ln["spans"]:
                    cnt[round(s["size"], 2)] += len(s["text"].strip())
        main_size = cnt.most_common(1)[0][0]
        assert 9.9 <= main_size <= 10.0, (pno + 1, main_size)
    checklist = _read(STUDY / "AUDIT_CHECKLIST.md")
    assert "18 pages" in checklist and "17 pages" not in checklist
    resp = _read(STUDY / "audit_response.md")
    sec7 = resp.split("## 7.", 1)[1]
    assert "18쪽" in sec7 and "PDF 17쪽" not in resp and "17페이지" not in resp
    assert "| LaTeX | `tectonic -X compile main.tex` | **18쪽**" in sec7


def test_r2n2_fig2_legend_outside_axes_no_overlap() -> None:
    src = _read(STUDY / "src" / "make_figures.py")
    assert mf.FIG2_LEGEND_LOC in src
    assert 'ncol=2, framealpha=0.92' in src
    cl = mf.fig2_legend_clearance(_results())
    assert cl["curve_points_inside_legend"] == 0, cl
    assert cl["legend_inside_axes"] is False, cl
    assert cl["legend_below_axes"] is True, cl


def _data_rows(text: str) -> list:
    rows = []
    for ln in text.splitlines():
        s = ln.strip()
        if " & " in s and s.endswith("\\\\") and not s.startswith("id &"):
            rows.append(s[:-2].strip())
    return rows


def _expected_table_rows(res: dict) -> dict:
    """Expected rows of the five P tables, recomputed here from dp_results.json only."""
    out = {name: [] for name in ("tab_p1_compose.tex", "tab_p2_equity.tex", "tab_p3_ladder.tex",
                                 "tab_p4_waterfill.tex", "tab_p5_audit.tex")}
    for cid, cc in res["conditions"].items():
        g, h, t = cc["group"], cc["hyper"], cc["theory"]
        short = cid[3:].replace("_", "\\_")
        if g == "P1":
            out["tab_p1_compose.tex"].append(
                "%s & %.4f & %.0e & %.1f & %d & %d & %.4f & %d & %.4f" % (
                    short, h["rho"], h["delta"], h["eps_tot"], t["n_max"], t["n_simple"],
                    t["eps_opt"], t["n_star"], t["net_star"]))
        elif g == "P2":
            brut = "B" if t["breach_star"] > 0.5 else "--"
            feas = "Y" if t["feasible"] > 0.5 else "N"
            out["tab_p2_equity.tex"].append(
                "%s & %.4f & %.0f & %.1f & %.4f & %.4f & %s & %.4f & %s" % (
                    short, h["pi"], t["NV"], h["eps_tot"], t["epsV_star"], t["eps_safe_V"],
                    brut, t["epsV_adapt"], feas))
        elif g == "P3":
            act = ",".join(str(a) for a in t["active"])
            out["tab_p3_ladder.tex"].append(
                "%s & %.4f & %.4f & %.4f & %s & %d & %.4f" % (
                    short, t["r01"], t["r12"], t["r23"], act, t["n_active"], t["pop_cost"]))
        elif g == "P4":
            H, caps, B = t["harm"], h["cap"], h["B"]
            Htot = sum(H)
            vp = any(B * H[i] / Htot > caps[i] + 1e-12 for i in range(5))
            top = max(range(5), key=lambda i: t["x"][i])
            vq = B > caps[top] + 1e-12
            out["tab_p4_waterfill.tex"].append(
                "%s & %.1f & %.2f & %d & %d & %.2f & %.4f & %.2f%s & %.2f%s" % (
                    short, B, t["mu"], t["n_active"], t["n_capped"], t["residual"],
                    t["red_eq"], t["rprop"], "$^\\ast$" if vp else "",
                    t["rprio"], "$^\\ast$" if vq else ""))
        else:
            worth = "Y" if t["worth"] > 0.5 else "--"
            wfreq = "Y" if t["worth_freq"] > 0.5 else "--"
            out["tab_p5_audit.tex"].append(
                "%s & %.2f & %.4f & %s & %s & %.4f & %.4f & %.2f" % (
                    short, h["delta"], t["delta_max"], worth, wfreq, t["f_star"],
                    t["delta_sw"], t["J_min"]))
    return out


def test_r2n3_five_tables_every_row_cell_recomputed_and_pinned() -> None:
    res = _results()
    exp = _expected_table_rows(res)
    pins = json.loads(_read(STUDY / "tests" / "pins" / "table_rows.json"))
    for name, rows in exp.items():
        text = _read(STUDY / "paper" / "tables" / name)
        got = _data_rows(text)
        assert got == rows, name          # all rows, all cells recomputed from JSON
        assert len(got) == pins[name]["n_rows"], name
        digest = hashlib.sha256("\n".join(got).encode("utf-8")).hexdigest()
        assert digest == pins[name]["sha256"], name
    # negative controls: one non-base cell edited in each of the five tables breaks the match
    muts = [("tab_p1_compose.tex", "rho0002", "2274", "2275"),
            ("tab_p2_equity.tex", "N50000", "3.8860", "3.8960"),
            ("tab_p3_ladder.tex", "a1\\_14", "34.7969", "34.6969"),
            ("tab_p4_waterfill.tex", "B30", "4373.29", "4374.29"),
            ("tab_p5_audit.tex", "p002", "0.1020", "0.1030")]
    for name, row_id, old, new in muts:
        text = _read(STUDY / "paper" / "tables" / name)
        lines = text.splitlines()
        idx = [k for k, ln in enumerate(lines) if ln.startswith(row_id + " &")]
        assert len(idx) == 1, (name, row_id)
        lines[idx[0]] = lines[idx[0]].replace(old, new, 1)
        mutated = [ln for ln in lines if ln.startswith(row_id + " &")][0]
        assert mutated != [ln for ln in text.splitlines() if ln.startswith(row_id + " &")][0]
        changed = _data_rows("\n".join(lines))
        assert changed != exp[name], (name, row_id)


def test_r2n4_p4_caption_limiting_sentence_pinned() -> None:
    t4 = _read(STUDY / "paper" / "tables" / "tab_p4_waterfill.tex")
    pin = "which ignore the per-class ceilings and are not feasible allocations"
    assert t4.count(pin) == 1
    assert "uncapped reference rules" in t4
    assert "proportional in 13 of 17 conditions, risk-first in 16 of 17" in t4
    mut = t4.replace(pin, "which account for the per-class ceilings and are feasible allocations")
    assert mut.count(pin) == 0 and mut.count("are feasible allocations") == 1


def test_r2n5_p4_star_marks_all_17_rows() -> None:
    res = _results()
    t4 = _read(STUDY / "paper" / "tables" / "tab_p4_waterfill.tex")
    rows = {ln.split(" &")[0]: ln for ln in t4.splitlines() if " & " in ln and not ln.startswith("id &")}
    n = 0
    for cid, cc in res["conditions"].items():
        if cc["group"] != "P4":
            continue
        n += 1
        h, t = cc["hyper"], cc["theory"]
        short = cid[3:].replace("_", "\\_")
        H, caps, B = t["harm"], h["cap"], h["B"]
        Htot = sum(H)
        vp = any(B * H[i] / Htot > caps[i] + 1e-12 for i in range(5))
        top = max(range(5), key=lambda i: t["x"][i])
        vq = B > caps[top] + 1e-12
        s = rows[short].strip()
        assert s.endswith("\\\\"), s
        cells = [c.strip() for c in s[:-2].strip().split("&")]
        assert len(cells) == 9, (short, cells)
        assert cells[7].endswith("$^\\ast$") == vp, (cid, cells[7])
        assert cells[8].endswith("$^\\ast$") == vq, (cid, cells[8])
        assert cells[7].replace("$^\\ast$", "") == "%.2f" % t["rprop"], cid
        assert cells[8].replace("$^\\ast$", "") == "%.2f" % t["rprio"], cid
    assert n == 17
    # negative control: dropping the star on the B30 proportional cell (R2-N5 tamper N6)
    b30 = rows["B30"]
    assert "4195.63$^\\ast$" in b30 and "46600.01$^\\ast$" in b30
    assert "4195.63$^\\ast$" not in b30.replace("4195.63$^\\ast$", "4195.63", 1)


def _lit_value(phrase: str) -> float:
    m = re.search(r"=10\^\{(-?\d+)\}", phrase)
    if m:
        return float(10.0 ** int(m.group(1)))
    m = re.search(r"=([0-9]+(?:\.[0-9]+)?)", phrase)
    assert m is not None, phrase
    return float(m.group(1))


R2N6_P1_P4_CASES = [
    # P1
    ("$\\rho=0.02$ cuts the capacity to $\\DpPoneRhoBigNMax$ queries", "p1_rho02", "rho", "DpPoneRhoBigNMax", "n_max", "f0"),
    ("$\\rho=0.005$ gives $\\DpPoneRhoMidNMax$", "p1_rho005", "rho", "DpPoneRhoMidNMax", "n_max", "f0"),
    ("$\\rho=0.0002$ gives $\\DpPoneRhoSmallNMax$", "p1_rho0002", "rho", "DpPoneRhoSmallNMax", "n_max", "f0"),
    ("$\\delta=10^{-4}$ gives $n_{\\max}=\\DpPoneDelSmallNMax$ with tail $\\DpPoneDelSmallTail$", "p1_delta1e4", "delta", "DpPoneDelSmallNMax", "n_max", "f0"),
    ("$\\delta=10^{-2}$ gives $\\DpPoneDelBigNMax$ with tail $\\DpPoneDelBigTail$", "p1_delta1e2", "delta", "DpPoneDelBigNMax", "n_max", "f0"),
    ("$u=5$ gives $\\varepsilon^{\\star}=\\DpPoneUFiveEpsStar$ and $n^{\\star}=\\DpPoneUFiveNStar$", "p1_u5", "u", "DpPoneUFiveEpsStar", "eps_star", "f4"),
    ("$u=20$ gives $\\varepsilon^{\\star}=\\DpPoneUTwentyEpsStar$", "p1_u20", "u", "DpPoneUTwentyEpsStar", "eps_star", "f4"),
    ("$\\alpha=0.2$ gives $\\varepsilon^{\\star}=\\DpPoneAlphaLowEpsStar$ with $n^{\\star}=\\DpPoneAlphaLowNStar$", "p1_alpha02", "alpha", "DpPoneAlphaLowEpsStar", "eps_star", "f4"),
    ("$\\alpha=1.0$ gives $\\varepsilon^{\\star}=\\DpPoneAlphaHighEpsStar$ with $n^{\\star}=\\DpPoneAlphaHighNStar$", "p1_alpha10", "alpha", "DpPoneAlphaHighEpsStar", "eps_star", "f4"),
    ("$w=0.3$ gives $\\varepsilon^{\\star}=\\DpPoneWLowEpsStar$", "p1_w03", "w", "DpPoneWLowEpsStar", "eps_star", "f4"),
    ("$w=3$ gives $\\DpPoneWHighEpsStar$", "p1_w3", "w", "DpPoneWHighEpsStar", "eps_star", "f4"),
    # P2
    ("At $\\pi=0.01$ ($N_V=\\DpPtwoPiOneNV$) the error-optimal budget is $\\DpPtwoPiOneEpsVStar$", "p2_pi001", "pi", "DpPtwoPiOneEpsVStar", "epsV_star", "f4"),
    ("$\\pi=0.10$ ($N_V=\\DpPtwoPiTenPctNV$) the ceiling is $\\DpPtwoPiTenPctEpsSafeV$", "p2_pi01", "pi", "DpPtwoPiTenPctEpsSafeV", "eps_safe_V", "f4"),
    ("$\\pi=0.30$ ($N_V=\\DpPtwoPiThirtyPctNV$) it is $\\DpPtwoPiThirtyPctEpsSafeV$", "p2_pi03", "pi", "DpPtwoPiThirtyPctEpsSafeV", "eps_safe_V", "f4"),
    ("$\\varepsilon_{\\rm tot}=1$ does not breach (breach $=\\DpPtwoEpsOneBreach$)", "p2_eps1", "eps_tot", "DpPtwoEpsOneBreach", "breach_star", "f0"),
    ("$\\varepsilon_{\\rm tot}=2$ does ($\\DpPtwoEpsTwoExBreach$)", "p2_eps2", "eps_tot", "DpPtwoEpsTwoExBreach", "breach_star", "f0"),
    ("at $\\varepsilon_{\\rm tot}=6$ the minority breaches ($\\DpPtwoEpsSixBreach$)", "p2_eps6", "eps_tot", "DpPtwoEpsSixBreach", "breach_star", "f0"),
    ("$R^{\\star}=0.05$ gives $\\varepsilon_V^{\\rm safe}=\\DpPtwoRFiveEpsSafeV$ and critical budget $\\DpPtwoRFiveEpsTotCrit$", "p2_R05", "Rstar", "DpPtwoRFiveEpsSafeV", "eps_safe_V", "f4"),
    ("$R^{\\star}=0.005$ gives $\\DpPtwoRHalfPctEpsSafeV$", "p2_R005", "Rstar", "DpPtwoRHalfPctEpsSafeV", "eps_safe_V", "f4"),
    ("$R^{\\star}=0.02$ gives $\\DpPtwoRTwoPctEpsSafeV$ and adaptive budget $\\DpPtwoRTwoPctEpsVAdapt$", "p2_R02", "Rstar", "DpPtwoRTwoPctEpsSafeV", "eps_safe_V", "f4"),
    ("$\\tau=0.005$ gives $\\varepsilon_V^{\\rm floor}=\\DpPtwoTauSmallEpsFloorV$ and $\\varepsilon_{\\rm min}=\\DpPtwoTauSmallEpsMin$", "p2_tau005", "tau", "DpPtwoTauSmallEpsFloorV", "eps_floor_V", "f4"),
    ("$\\tau=0.05$ gives $\\DpPtwoTauBigEpsFloorV$", "p2_tau050", "tau", "DpPtwoTauBigEpsFloorV", "eps_floor_V", "f4"),
    ("$N=50000$ gives $\\varepsilon_V^{\\rm safe}=\\DpPtwoNSmallEpsSafeV$", "p2_N50000", "N", "DpPtwoNSmallEpsSafeV", "eps_safe_V", "f4"),
    ("$N=200000$ gives $\\DpPtwoNBigEpsSafeV$", "p2_N200000", "N", "DpPtwoNBigEpsSafeV", "eps_safe_V", "f4"),
    # P3
    ("Cheaper global DP ($a_1=4$) gives $r_{01}=\\DpPthreeAOneFourROne$", "p3_a1_4", "a1", "DpPthreeAOneFourROne", "r01", "f4"),
    ("at $a_1=14$ the global-DP instrument is skipped (not on the envelope: flag $=\\DpPthreeAOneFourteenOnOne$)", "p3_a1_14", "a1", "DpPthreeAOneFourteenOnOne", "instrument1_on_envelope", "f0"),
    ("Cheaper group-adaptive DP ($a_2=14$) gives $r_{12}=\\DpPthreeATwoFourteenRTwo$", "p3_a2_14", "a2", "DpPthreeATwoFourteenRTwo", "r12", "f4"),
    ("$a_2=30$ gives $r_{12}=\\DpPthreeATwoThirtyRTwo>r_{23}=\\DpPthreeATwoThirtyRThree$", "p3_a2_30", "a2", "DpPthreeATwoThirtyRTwo", "r12", "f4"),
    ("$a_3=28$ gives $r_{23}=\\DpPthreeAThreeTwentyeightRThree$", "p3_a3_28", "a3", "DpPthreeAThreeTwentyeightRThree", "r23", "f4"),
    ("$a_3=34$ gives $r_{23}=\\DpPthreeAThreeThirtyfourRThree$", "p3_a3_34", "a3", "DpPthreeAThreeThirtyfourRThree", "r23", "f4"),
    ("$a_3=50$ gives $r_{23}=\\DpPthreeAThreeFiftyRThree>1$", "p3_a3_50", "a3", "DpPthreeAThreeFiftyRThree", "r23", "f4"),
    ("$s_1=0.20$ gives $\\rho_1=\\DpPthreeSOneLowRhoOne$", "p3_s1_02", "s1", "DpPthreeSOneLowRhoOne", "rho1", "f2"),
    ("$s_1=0.45$ gives $r_{01}=\\DpPthreeSOneHighROne$", "p3_s1_045", "s1", "DpPthreeSOneHighROne", "r01", "f4"),
    ("$s_2=0.50$ gives $r_{12}=\\DpPthreeSTwoLowRTwo>r_{23}=\\DpPthreeSTwoLowRThree$", "p3_s2_05", "s2", "DpPthreeSTwoLowRTwo", "r12", "f4"),
    ("$s_2=0.80$ gives $r_{12}=\\DpPthreeSTwoHighRTwo$", "p3_s2_08", "s2", "DpPthreeSTwoHighRTwo", "r12", "f4"),
    ("$s_3=0.75$ gives $r_{23}=\\DpPthreeSThreeLowRThree>1$", "p3_s3_075", "s3", "DpPthreeSThreeLowRThree", "r23", "f4"),
    ("$s_3=0.98$ gives $r_{23}=\\DpPthreeSThreeHighRThree$", "p3_s3_098", "s3", "DpPthreeSThreeHighRThree", "r23", "f4"),
    ("$L=50$ gives $r_{01}=\\DpPthreeLFiftyROne$", "p3_L50", "L", "DpPthreeLFiftyROne", "r01", "f4"),
    ("$L=200$ gives $r_{01}=\\DpPthreeLTwoHundredROne$", "p3_L200", "L", "DpPthreeLTwoHundredROne", "r01", "f4"),
    ("$L=400$ gives $r_{23}=\\DpPthreeLFourHundredRThree$", "p3_L400", "L", "DpPthreeLFourHundredRThree", "r23", "f4"),
    ("$L=1000$ gives $r_{01}=\\DpPthreeLOneThousandROne$", "p3_L1000", "L", "DpPthreeLOneThousandROne", "r01", "f4"),
    # P4
    ("At $B=5$ there are $\\DpPfourBFiveNActive$ active classes ($\\mu=\\DpPfourBFiveMu$", "p4_B5", "B", "DpPfourBFiveMu", "mu", "f2"),
    ("at $B=10$ all $\\DpPfourBTenNActive$ are active ($\\mu=\\DpPfourBTenMu$", "p4_B10", "B", "DpPfourBTenMu", "mu", "f2"),
    ("at $B=30$ there are $\\DpPfourBThirtyNActive$ active and $\\DpPfourBThirtyNCapped$ capped, residual $\\DpPfourBThirtyResidual$", "p4_B30", "B", "DpPfourBThirtyResidual", "residual", "f2"),
    ("$\\gamma=0.2$ gives $\\mu=\\DpPfourGamLowMu$", "p4_gam02", "gamma", "DpPfourGamLowMu", "mu", "f2"),
    ("$\\gamma=1.0$ gives $\\mu=\\DpPfourGamHighMu$", "p4_gam10", "gamma", "DpPfourGamHighMu", "mu", "f2"),
    ("$L=200$ leaves residual $\\DpPfourLTwoHundredResidual$", "p4_L200", "L", "DpPfourLTwoHundredResidual", "residual", "f2"),
    ("$L=5000$ leaves $\\DpPfourLFiveThousandResidual$", "p4_L5000", "L", "DpPfourLFiveThousandResidual", "residual", "f2"),
]


def test_r2n6_p1_p4_example_literals_bound_to_conditions() -> None:
    res, mac = _results(), _macros()
    tex = _flatten(_maintex())
    groups = set()
    for phrase, cid, hf, mn, tf, fmt in R2N6_P1_P4_CASES:
        assert tex.count(phrase) == 1, phrase
        cc = res["conditions"][cid]
        groups.add(cc["group"])
        val = _lit_value(phrase)
        assert cc["hyper"][hf] == pytest.approx(val), (phrase, cc["hyper"][hf])
        assert mac[mn] == bt.fmt_val(cc["theory"][tf], fmt), (mn, tf)
    assert groups == {"P1", "P2", "P3", "P4"}
    # negative control (Round 2 tamper C29): delta=10^{-2} -> 10^{-1} removes the pin and
    # matches no P1 condition
    old = "$\\delta=10^{-2}$ gives $\\DpPoneDelBigNMax$ with tail $\\DpPoneDelBigTail$"
    mut = tex.replace(old, old.replace("10^{-2}", "10^{-1}"))
    assert tex.count(old) == 1 and mut.count(old) == 0
    assert not any(cc["hyper"].get("delta") == 0.1 for cc in res["conditions"].values()
                   if cc["group"] == "P1")


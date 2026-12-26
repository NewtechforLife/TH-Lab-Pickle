"""Tests for the study-local statistics toolkit (src/stats_utils.py) and concentration helpers."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import analysis as an  # noqa: E402
import stats_utils as su  # noqa: E402


def test_ols_matches_lstsq_and_beta() -> None:
    rng = np.random.default_rng(7)  # test-only RNG; the study pipeline itself uses no RNG
    n = 40
    X = np.column_stack([np.ones(n), rng.normal(size=n), rng.normal(size=n)])
    beta_true = np.array([1.5, -0.8, 0.4])
    y = X @ beta_true + rng.normal(scale=0.5, size=n)
    fit = su.ols(y, X)
    beta_ls, *_ = np.linalg.lstsq(X, y, rcond=None)
    assert np.allclose(fit["beta"], beta_ls, atol=1e-10)
    # HC1 covariance equals the sandwich with n/(n-k)
    resid = y - X @ fit["beta"]
    bread = np.linalg.inv(X.T @ X)
    meat = (X * (resid ** 2)[:, None]).T @ X
    hc1 = (n / (n - 3)) * bread @ meat @ bread
    assert np.allclose(fit["cov_hc1"], hc1, atol=1e-10)


def test_ols_rejects_singular_design() -> None:
    X = np.column_stack([np.ones(10), np.arange(10.0), np.arange(10.0)])
    with pytest.raises(np.linalg.LinAlgError):
        su.ols(np.arange(10.0), X)


def test_coef_inference_uses_t_distribution() -> None:
    inf = su.coef_inference(1.0, 0.5, 20)
    assert inf["t"] == pytest.approx(2.0)
    assert inf["ci_low"] < inf["estimate"] < inf["ci_high"]
    assert 0.04 < inf["p"] < 0.07


def test_twoway_demean_annihilates_both_fixed_effects() -> None:
    g1 = np.array(["a", "a", "b", "b", "c", "c"])
    g2 = np.array([1, 2, 1, 2, 1, 2])
    v = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 9.0])
    out = su.twoway_demean(v[:, None], g1, g2)
    # residual has zero mean within every group of each dimension
    for g in ("a", "b", "c"):
        assert abs(out[g1 == g].mean()) < 1e-10
    for y in (1, 2):
        assert abs(out[g2 == y].mean()) < 1e-10
    # the transformation is a projection: applying it twice changes nothing
    out2 = su.twoway_demean(out, g1, g2)
    assert np.allclose(out, out2, atol=1e-10)


def test_cluster_ols_matches_manual_cr1() -> None:
    y = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
    x = np.array([0.5, 0.2, 1.0, 0.8, 1.5, 1.2, 2.0, 1.9])
    cl = np.array(["a", "a", "b", "b", "c", "c", "d", "d"])
    fit = su.cluster_ols(y, x[:, None], cl, absorbed_k=2)
    b = float(np.sum(x * y) / np.sum(x * x))
    assert fit["beta"][0] == pytest.approx(b)
    resid = y - b * x
    meat = sum((np.sum(x[cl == g] * resid[cl == g])) ** 2 for g in ("a", "b", "c", "d"))
    G, n, k = 4, 8, 3
    var = (G / (G - 1)) * ((n - 1) / (n - k)) * meat / (np.sum(x * x) ** 2)
    assert fit["cov_cluster"][0, 0] == pytest.approx(var)


def test_vif_basic() -> None:
    rng = np.random.default_rng(11)
    a = rng.normal(size=100)
    b = 0.9 * a + 0.1 * rng.normal(size=100)
    v = su.vif(np.column_stack([a, b]), ["a", "b"])
    assert v["a"] > 5 and v["b"] > 5
    single = su.vif(a[:, None], ["a"])
    assert single["a"] == 1.0


def test_gini_known_cases() -> None:
    assert an.gini([1.0, 1.0, 1.0, 1.0]) == pytest.approx(0.0, abs=1e-12)
    assert an.gini([0.0, 0.0, 0.0, 1.0]) == pytest.approx(0.75, abs=1e-12)
    # scale invariance
    assert an.gini([1.0, 2.0, 5.0]) == pytest.approx(an.gini([10.0, 20.0, 50.0]), abs=1e-12)
    assert an.gini([]) is None


def test_concentration_hhi_and_shares() -> None:
    rows = [{"iso3": "A", "country": "A", "v": 50.0}, {"iso3": "B", "country": "B", "v": 30.0},
            {"iso3": "C", "country": "C", "v": 20.0}, {"iso3": "D", "country": "D", "v": 0.0},
            {"iso3": "E", "country": "E", "v": None}]
    c = an.concentration(rows, "v")
    assert c["n"] == 3
    assert c["top1_share"] == pytest.approx(0.5)
    assert c["top5_share"] == pytest.approx(1.0)
    assert c["hhi"] == pytest.approx(10000 * (0.25 + 0.09 + 0.04))
    assert c["top5"][0]["iso3"] == "A"


def test_weighted_coverage() -> None:
    rows = [{"w": 60.0, "x": 1.0}, {"w": 40.0, "x": None}]
    wc = an.weighted_coverage(rows, "x", "w")
    assert wc["n"] == 1
    assert wc["share"] == pytest.approx(0.6)

"""Unit tests for src/stats_utils.py against independent hand computations."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import stats

SRC = Path(__file__).resolve().parent.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import stats_utils as su  # noqa: E402


def test_ols_slope_and_intercept_by_hand() -> None:
    x = np.array([0.0, 1.0, 2.0, 3.0])
    y = np.array([1.0, 3.0, 5.0, 7.0])
    fit = su.ols(y, su.add_constant(x.reshape(-1, 1)))
    assert abs(fit["beta"][0] - 1.0) < 1e-12
    assert abs(fit["beta"][1] - 2.0) < 1e-12
    assert abs(fit["r2"] - 1.0) < 1e-12
    assert float(fit["rss"]) < 1e-24


def test_ols_matches_lstsq_on_random_design() -> None:
    rng = np.random.default_rng(7)
    X = su.add_constant(rng.normal(size=(40, 4)))
    y = rng.normal(size=40)
    fit = su.ols(y, X)
    beta_ref = np.linalg.lstsq(X, y, rcond=None)[0]
    assert np.max(np.abs(fit["beta"] - beta_ref)) < 1e-10
    resid_ref = y - X @ beta_ref
    assert abs(fit["rss"] - float(resid_ref @ resid_ref)) < 1e-9


def test_hc1_matches_manual_sandwich() -> None:
    rng = np.random.default_rng(11)
    X = su.add_constant(rng.normal(size=(25, 3)))
    y = X @ np.array([1.0, 0.5, -0.2, 0.3]) + rng.normal(size=25)
    fit = su.ols(y, X)
    n, k = X.shape
    bread = np.linalg.inv(X.T @ X)
    resid = y - X @ fit["beta"]
    meat = sum(np.outer(X[i], X[i]) * resid[i] ** 2 for i in range(n))
    cov_hc1 = (n / (n - k)) * bread @ meat @ bread
    assert np.max(np.abs(cov_hc1 - fit["cov_hc1"])) < 1e-10


def test_hc3_is_larger_than_hc1_for_high_leverage_point() -> None:
    x = np.array([0.0, 1.0, 2.0, 3.0, 10.0])
    y = np.array([1.0, 2.0, 2.5, 4.0, 9.0])
    fit = su.ols(y, su.add_constant(x.reshape(-1, 1)))
    assert fit["cov_hc3"][1, 1] > fit["cov_hc1"][1, 1] > 0


def test_constant_weights_reproduce_ols() -> None:
    rng = np.random.default_rng(3)
    X = su.add_constant(rng.normal(size=(30, 2)))
    y = rng.normal(size=30)
    a = su.ols(y, X)
    b = su.ols(y, X, weights=np.full(30, 2.5))
    assert np.max(np.abs(a["beta"] - b["beta"])) < 1e-12
    assert np.max(np.abs(a["cov_hc1"] - b["cov_hc1"])) < 1e-12


def test_coef_inference_uses_t_distribution() -> None:
    ci = su.coef_inference(2.0, 0.5, df=20)
    tcrit = stats.t.ppf(0.975, 20)
    assert abs(ci["ci_low"] - (2.0 - tcrit * 0.5)) < 1e-12
    assert abs(ci["ci_high"] - (2.0 + tcrit * 0.5)) < 1e-12
    assert abs(ci["p"] - 2 * stats.t.sf(4.0, 20)) < 1e-12


def test_vif_two_variables_closed_form() -> None:
    rng = np.random.default_rng(5)
    x1 = rng.normal(size=200)
    x2 = 0.6 * x1 + np.sqrt(1 - 0.36) * rng.normal(size=200)
    r = np.corrcoef(x1, x2)[0, 1]
    v = su.vif(np.column_stack([x1, x2]), ["x1", "x2"])
    assert abs(v["x1"] - 1.0 / (1.0 - r ** 2)) < 1e-8
    assert abs(v["x1"] - v["x2"]) < 1e-8


def test_vif_orthogonal_columns_equal_one() -> None:
    rng = np.random.default_rng(9)
    X = rng.normal(size=(5000, 3))
    X = X - X.mean(axis=0)
    # Gram-Schmidt to make columns orthogonal
    Q, _ = np.linalg.qr(X)
    v = su.vif(Q, ["a", "b", "c"])
    for k in v:
        assert abs(v[k] - 1.0) < 0.05


def test_standardize_mean_zero_unit_sd() -> None:
    x = np.array([2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0])
    z, mu, sd = su.standardize(x)
    assert abs(z.mean()) < 1e-12
    assert abs(z.std(ddof=1) - 1.0) < 1e-12
    assert abs(mu - 5.0) < 1e-12 and abs(sd - np.sqrt(32.0 / 7.0)) < 1e-12


def test_rcs_basis_matches_hand_formula_for_three_knots() -> None:
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    knots = [2.0, 3.0, 4.0]
    B = su.rcs_basis(x, knots)
    assert B.shape == (5, 2)
    # Harrell: ((x-t1)_+^3 - (x-t2)_+^3 (t3-t1)/(t3-t2) + (x-t3)_+^3 (t2-t1)/(t3-t2)) / (t3-t1)^2
    hand = ((np.maximum(x - 2.0, 0) ** 3 - np.maximum(x - 3.0, 0) ** 3 * (4 - 2) / (4 - 3)
             + np.maximum(x - 4.0, 0) ** 3 * (3 - 2) / (4 - 3)) / (4 - 2) ** 2)
    assert np.max(np.abs(B[:, 1] - hand)) < 1e-12
    assert np.allclose(B[:, 0], x)


def test_rcs_basis_is_linear_beyond_last_knot() -> None:
    knots = [1.0, 2.0, 4.0]
    x = np.array([5.0, 6.0, 7.0])
    B = su.rcs_basis(x, knots)
    first_diff = B[1:] - B[:-1]
    assert np.max(np.abs(first_diff[1] - first_diff[0])) < 1e-12
    # linear before the first knot too
    xb = np.array([-3.0, -2.0, -1.0])
    Bb = su.rcs_basis(xb, knots)
    assert np.max(np.abs(Bb[:, 1])) < 1e-12


def test_rcs_requires_three_knots() -> None:
    with pytest.raises(ValueError):
        su.rcs_basis(np.array([1.0, 2.0]), [1.0, 2.0])


def test_draw_coefficients_same_seed_identical_and_different_seed_differs() -> None:
    beta = np.array([1.0, 2.0])
    cov = np.array([[0.1, 0.02], [0.02, 0.2]])
    a = su.draw_coefficients(beta, cov, 50, seed=20261224)
    b = su.draw_coefficients(beta, cov, 50, seed=20261224)
    c = su.draw_coefficients(beta, cov, 50, seed=99)
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)
    assert np.max(np.abs(a.mean(axis=0) - beta)) < 0.25


def test_twoway_demean_removes_both_sets_of_means() -> None:
    rng = np.random.default_rng(1)
    g1 = np.array([0, 0, 1, 1, 2, 2, 0, 1, 2, 0])
    g2 = np.array([0, 1, 0, 1, 0, 1, 0, 1, 0, 1])
    v = rng.normal(size=(10, 2))
    d = su.twoway_demean(v, g1, g2)
    for g in np.unique(g1):
        assert np.max(np.abs(d[g1 == g].mean(axis=0))) < 1e-9
    for g in np.unique(g2):
        assert np.max(np.abs(d[g2 == g].mean(axis=0))) < 1e-9


def test_cluster_ols_with_singleton_clusters_equals_hc1() -> None:
    rng = np.random.default_rng(21)
    X = rng.normal(size=(20, 2))
    y = X @ np.array([0.4, -0.7]) + rng.normal(size=20)
    cl = np.arange(20)
    m = su.cluster_ols(y, X, cl, absorbed_k=0)
    # reference: HC1 of the no-intercept regression computed by hand
    n, k = X.shape
    bread = np.linalg.inv(X.T @ X)
    beta = bread @ X.T @ y
    r = y - X @ beta
    meat = (X * (r ** 2)[:, None]).T @ X
    cov_ref = (n / (n - k)) * bread @ meat @ bread
    assert np.max(np.abs(m["cov_cluster"] - cov_ref)) < 1e-9


def test_cooks_distance_and_studentized_residual() -> None:
    x = np.array([0.0, 1.0, 2.0, 3.0, 4.0, 20.0])
    y = np.array([0.1, 0.9, 2.1, 3.0, 4.05, 30.0])
    fit = su.ols(y, su.add_constant(x.reshape(-1, 1)))
    cd = su.cooks_distance(fit)
    assert int(np.argmax(cd)) == 5
    sr = su.studentized_residuals(fit)
    assert abs(sr[5]) > 1.5

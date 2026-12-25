"""Unit tests for src/stats_utils.py against independent brute-force references."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

SRC = Path(__file__).resolve().parent.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import stats_utils as su  # noqa: E402


def _design(rng, n=80, k=3):
    X = rng.normal(size=(n, k))
    X[:, 1] = 0.4 * X[:, 0] + rng.normal(scale=0.7, size=n)
    y = 1.0 + X @ np.array([0.5, -0.3, 0.2][:k]) + rng.normal(size=n)
    return X, y


def test_ols_matches_normal_equations_and_hc1() -> None:
    rng = np.random.default_rng(31)
    X, y = _design(rng, n=120, k=3)
    Xc = su.add_constant(X)
    fit = su.ols(y, Xc)
    beta_ref = np.linalg.solve(Xc.T @ Xc, Xc.T @ y)
    resid = y - Xc @ beta_ref
    n, k = Xc.shape
    XtX_inv = np.linalg.inv(Xc.T @ Xc)
    meat = (Xc * resid[:, None]).T @ (Xc * resid[:, None])
    cov_hc1_ref = (n / (n - k)) * XtX_inv @ meat @ XtX_inv
    assert np.allclose(fit["beta"], beta_ref, atol=1e-10)
    assert np.allclose(fit["cov_hc1"], cov_hc1_ref, atol=1e-10)
    assert abs(fit["r2"] - (1 - (resid @ resid) / ((y - y.mean()) @ (y - y.mean())))) < 1e-12


def test_wls_weights_and_positive_weight_guard() -> None:
    rng = np.random.default_rng(7)
    X, y = _design(rng, n=50, k=2)
    Xc = su.add_constant(X)
    w = np.linspace(0.5, 2.0, len(y))
    fit = su.ols(y, Xc, weights=w)
    W = np.diag(w)
    beta_ref = np.linalg.solve(Xc.T @ W @ Xc, Xc.T @ W @ y)
    assert np.allclose(fit["beta"], beta_ref, atol=1e-10)
    try:
        su.ols(y, Xc, weights=np.r_[0.0, w[1:]])
    except ValueError:
        pass
    else:
        raise AssertionError("zero weight must be rejected")


def test_linear_combination_and_vif() -> None:
    c = np.array([0.0, 1.0, 1.0])
    beta = np.array([1.0, 0.2, 0.3])
    cov = np.diag([0.04, 0.01, 0.01])
    out = su.linear_combination_ci(c, beta, cov, df=100)
    assert abs(out["estimate"] - 0.5) < 1e-12
    assert abs(out["se"] - np.sqrt(0.02)) < 1e-12
    assert out["ci_low"] < out["estimate"] < out["ci_high"]
    rng = np.random.default_rng(3)
    X = rng.normal(size=(500, 3))
    v = su.vif(X, ["a", "b", "c"])
    assert all(val < 2.0 for val in v.values()) and min(v.values()) > 1.0
    X2 = np.column_stack([X[:, 0], X[:, 0] + 0.01 * rng.normal(size=500)])
    v2 = su.vif(X2, ["a", "b"])
    assert v2["a"] > 500.0


def test_standardize_and_twoway_demean() -> None:
    rng = np.random.default_rng(11)
    g1 = np.repeat(np.arange(10), 8)
    g2 = np.tile(np.arange(4), 20)
    x = rng.normal(size=80) + g1 * 0.5 + g2 * 0.3
    z, mu, sd = su.standardize(x)
    assert abs(z.mean()) < 1e-12 and abs(z.std(ddof=1) - 1.0) < 1e-12
    assert abs(mu - x.mean()) < 1e-12 and abs(sd - x.std(ddof=1)) < 1e-12
    dm = su.twoway_demean(x, g1, g2)
    for a in range(10):
        assert abs(dm[g1 == a].mean()) < 1e-9
    for b in range(4):
        assert abs(dm[g2 == b].mean()) < 1e-9
    assert abs(dm.mean()) < 1e-9


def test_cluster_ols_matches_manual_cr1() -> None:
    rng = np.random.default_rng(23)
    G, m = 20, 6
    clusters = np.repeat(np.arange(G), m)
    X, y = _design(rng, n=G * m, k=2)
    X = X[:, :2]
    fit = su.cluster_ols(y, X, clusters, absorbed_k=2)
    bread = np.linalg.inv(X.T @ X)
    beta = bread @ X.T @ y
    resid = y - X @ beta
    meat = np.zeros((2, 2))
    for g in range(G):
        idx = clusters == g
        s = X[idx].T @ resid[idx]
        meat += np.outer(s, s)
    scale = (G / (G - 1)) * ((len(y) - 1) / (len(y) - 2 - 2))
    cov_ref = scale * bread @ meat @ bread
    assert np.allclose(fit["beta"], beta, atol=1e-10)
    assert np.allclose(fit["cov_cluster"], cov_ref, atol=1e-10)
    assert fit["G"] == G and fit["df_cluster"] == G - 1

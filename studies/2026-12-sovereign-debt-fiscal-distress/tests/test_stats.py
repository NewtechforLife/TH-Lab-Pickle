import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from stats_utils import (add_constant, auroc, binary_metrics, bootstrap_auroc_ci, brier,
                         cluster_ols, coef_inference, demean_within, fit_logistic,
                         linear_combination_ci, ols, standardize, twoway_demean, vif,
                         youden_threshold)


def test_ols_matches_lstsq_and_hc1_definition():
    rng = np.random.default_rng(1)
    n, k = 80, 3
    X = np.column_stack([np.ones(n), rng.normal(size=(n, k - 1))])
    y = X @ np.array([1.0, 0.5, -0.3]) + rng.normal(size=n)
    fit = ols(y, X)
    beta_ref, *_ = np.linalg.lstsq(X, y, rcond=None)
    assert np.allclose(fit["beta"], beta_ref)
    resid = y - X @ beta_ref
    bread = np.linalg.inv(X.T @ X)
    meat = (X * resid[:, None] ** 2).T @ X
    hc1 = (n / (n - k)) * bread @ meat @ bread
    assert np.allclose(fit["cov_hc1"], hc1)
    # negative control: HC1 differs from classical covariance in general
    assert not np.allclose(fit["cov_hc1"], fit["cov"])


def test_twoway_demean_removes_both_effects():
    rng = np.random.default_rng(2)
    iso = np.repeat(np.arange(10), 5)
    yr = np.tile(np.arange(5), 10)
    x = rng.normal(size=(50, 2)) + iso[:, None] * 0.7 + yr[:, None] * 0.3
    out = twoway_demean(x, iso, yr)
    for g in np.unique(iso):
        assert np.allclose(out[iso == g].mean(axis=0), 0.0, atol=1e-9)
    for t in np.unique(yr):
        assert np.allclose(out[yr == t].mean(axis=0), 0.0, atol=1e-9)


def test_cluster_ols_recovers_coefficient_and_scales_covariance():
    rng = np.random.default_rng(3)
    G, per = 30, 8
    iso = np.repeat(np.arange(G), per)
    x = rng.normal(size=G * per)
    y = 0.4 * x + rng.normal(size=G * per) + iso * 0.01
    fit = cluster_ols(y, x[:, None], iso)
    assert abs(fit["beta"][0] - 0.4) < 0.1
    assert fit["G"] == G and fit["df_cluster"] == G - 1
    assert fit["cov_cluster"][0, 0] > 0


def test_logistic_recovers_sign_and_auroc_matches_rank_formula():
    rng = np.random.default_rng(4)
    n = 400
    x = rng.normal(size=(n, 2))
    z = -1.0 + 1.5 * x[:, 0] - 0.8 * x[:, 1]
    y = (rng.uniform(size=n) < 1 / (1 + np.exp(-z))).astype(int)
    fit = fit_logistic(add_constant(x), y, l2=0.5)
    assert fit["beta"][1] > 0 and fit["beta"][2] < 0
    auc = auroc(y, fit["p"])
    # independent rank-sum computation
    pos, neg = fit["p"][y == 1], fit["p"][y == 0]
    auc_manual = np.mean([(p > q) + 0.5 * (p == q) for p in pos for q in neg])
    assert abs(auc - auc_manual) < 1e-9
    assert 0.6 < auc < 1.0


def test_auroc_with_ties_and_binary_metrics():
    y = np.array([0, 0, 1, 1])
    s = np.array([0.1, 0.5, 0.5, 0.9])
    # pairs: 2*2=4; positive ranks (2.5 + 4) - 2*3/2 = 6.5-3=3.5 -> 0.875
    assert abs(auroc(y, s) - 0.875) < 1e-12
    m = binary_metrics(np.array([1, 1, 0, 0]), np.array([1, 0, 1, 0]))
    assert m["sensitivity"] == 0.5 and m["specificity"] == 0.5
    assert m["false_alarm_rate"] == 0.5 and m["precision"] == 0.5
    assert abs(brier(np.array([1, 0]), np.array([0.8, 0.2])) - 0.04) < 1e-12


def test_youden_threshold_and_bootstrap_reproducibility():
    y = np.array([0, 0, 0, 1, 1, 1])
    s = np.array([0.1, 0.2, 0.4, 0.6, 0.7, 0.9])
    t = youden_threshold(y, s)
    assert 0.4 < t <= 0.6
    ci1 = bootstrap_auroc_ci(y, s, n_boot=50, seed=7)
    ci2 = bootstrap_auroc_ci(y, s, n_boot=50, seed=7)
    assert ci1 == ci2
    assert ci1["ci_low"] <= 1.0 and ci1["n_boot_valid"] > 0


def test_linear_combination_and_vif():
    beta = np.array([1.0, 0.5, 0.2])
    cov = np.array([[0.04, 0, 0], [0, 0.09, 0.01], [0, 0.01, 0.04]])
    c = np.array([0.0, 1.0, 1.0])
    lc = linear_combination_ci(c, beta, cov, df=50)
    assert abs(lc["estimate"] - 0.7) < 1e-12
    assert abs(lc["se"] - np.sqrt(0.09 + 0.04 + 2 * 0.01)) < 1e-12
    rng = np.random.default_rng(5)
    x1 = rng.normal(size=200)
    x2 = x1 + 0.1 * rng.normal(size=200)
    v = vif(np.column_stack([x1, x2]), ["x1", "x2"])
    assert v["x1"] > 5 and v["x1"] == pytest.approx(v["x2"], rel=1e-6)


def test_standardize_and_demean_helpers():
    z, mu, sd = standardize(np.array([1.0, 2.0, 3.0]))
    assert abs(mu - 2.0) < 1e-12 and abs(sd - 1.0) < 1e-12
    assert abs(z[0] + 1.0) < 1e-12
    d = demean_within(np.array([[1.0], [3.0], [5.0]]), np.array([0, 0, 1]))
    assert d[0, 0] == -1.0 and d[1, 0] == 1.0 and d[2, 0] == 0.0
    inf = coef_inference(1.0, 0.5, 40)
    assert inf["ci_low"] < 1.0 < inf["ci_high"]

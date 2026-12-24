#!/usr/bin/env python3
"""Small, dependency-light statistics toolkit for Study 28 (numpy + scipy only).

Everything the empirical analysis needs is implemented explicitly so that each
formula can be unit-tested against an independent route:

  * OLS and weighted least squares (normal equations)
  * classical, HC1 and HC3 heteroskedasticity-robust covariance matrices
  * t inference, 95% confidence intervals
  * variance inflation factor (VIF)
  * studentised residuals and Cook's distance
  * restricted cubic spline basis (Harrell's parameterisation)
  * delta-method and fixed-seed multivariate-normal simulation CIs

No RNG is used except in `draw_coefficients`, which takes an explicit seed.
"""
from __future__ import annotations

import numpy as np
from scipy import stats


def add_constant(X: np.ndarray) -> np.ndarray:
    X = np.asarray(X, dtype=float)
    if X.ndim != 2:
        raise ValueError("X must be 2-D")
    return np.column_stack([np.ones(X.shape[0]), X])


def ols(y, X, weights=None) -> dict:
    """OLS (or WLS when `weights` is given) with classical and robust covariances.

    X must already include an intercept column. Returns a dict with beta, residuals,
    fitted, cov, cov_hc1, cov_hc3, hat, n, k, df, rank, r2, adj_r2, rss, tss.
    """
    y = np.asarray(y, dtype=float).ravel()
    X = np.asarray(X, dtype=float)
    n, k = X.shape
    if len(y) != n:
        raise ValueError("y and X length mismatch")
    w = np.ones(n) if weights is None else np.asarray(weights, dtype=float).ravel()
    if np.any(w <= 0):
        raise ValueError("weights must be positive")
    XtWX = (X * w[:, None]).T @ X
    rank = int(np.linalg.matrix_rank(XtWX))
    if rank < k:
        raise np.linalg.LinAlgError(f"design matrix is singular (rank {rank} < {k})")
    XtWX_inv = np.linalg.inv(XtWX)
    beta = XtWX_inv @ ((X * w[:, None]).T @ y)
    fitted = X @ beta
    resid = y - fitted
    df = n - k
    rss = float(w @ resid ** 2)
    ybar_w = float(w @ y / w.sum())
    tss = float(w @ (y - ybar_w) ** 2)
    r2 = 1.0 - rss / tss if tss > 0 else float("nan")
    adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / df if df > 0 else float("nan")
    cov = (rss / df) * XtWX_inv if df > 0 else np.full((k, k), np.nan)
    # hat matrix diagonal for WLS: h_i = w_i x_i' (X'WX)^-1 x_i
    hat = w * np.einsum("ij,jk,ik->i", X, XtWX_inv, X)
    # HC1 sandwich: (n/df) (X'WX)^-1 [sum_i w_i^2 e_i^2 x_i x_i'] (X'WX)^-1
    w2e2 = (w ** 2) * resid ** 2
    meat1 = (X * w2e2[:, None]).T @ X
    cov_hc1 = (n / df) * (XtWX_inv @ meat1 @ XtWX_inv) if df > 0 else np.full((k, k), np.nan)
    # HC3 sandwich: weights w_i^2 e_i^2 / (1 - h_i)^2
    denom = (1.0 - hat) ** 2
    if np.any(denom <= 1e-12):
        cov_hc3 = np.full((k, k), np.nan, dtype=float)
    else:
        w2e2_3 = w2e2 / denom
        meat3 = (X * w2e2_3[:, None]).T @ X
        cov_hc3 = XtWX_inv @ meat3 @ XtWX_inv
    return {
        "beta": beta, "resid": resid, "fitted": fitted,
        "cov": cov, "cov_hc1": cov_hc1, "cov_hc3": cov_hc3, "hat": hat,
        "n": n, "k": k, "df": df, "rank": rank, "r2": r2, "adj_r2": adj_r2,
        "rss": rss, "tss": tss,
    }


def coef_inference(beta_j: float, se_j: float, df: int, alpha: float = 0.05) -> dict:
    """Two-sided t test and (1-alpha) CI for one coefficient."""
    t = beta_j / se_j if se_j > 0 else float("nan")
    p = float(2.0 * stats.t.sf(abs(t), df)) if np.isfinite(t) else float("nan")
    crit = float(stats.t.ppf(1.0 - alpha / 2.0, df))
    return {"estimate": float(beta_j), "se": float(se_j), "t": float(t), "p": p,
            "ci_low": float(beta_j - crit * se_j), "ci_high": float(beta_j + crit * se_j),
            "df": int(df)}


def ci_from_cov(beta: np.ndarray, cov: np.ndarray, idx: int, df: int,
                alpha: float = 0.05) -> dict:
    se = float(np.sqrt(cov[idx, idx]))
    return coef_inference(float(beta[idx]), se, df, alpha)


def linear_combination_ci(c: np.ndarray, beta: np.ndarray, cov: np.ndarray, df: int,
                          alpha: float = 0.05) -> dict:
    """Estimate, SE, CI for c'beta (delta method)."""
    est = float(c @ beta)
    var = float(c @ cov @ c)
    se = float(np.sqrt(max(var, 0.0)))
    return coef_inference(est, se, df, alpha)


def vif(X_no_const: np.ndarray, names: list[str]) -> dict:
    """Variance inflation factor of each column of X_no_const (regressed on the rest)."""
    X = np.asarray(X_no_const, dtype=float)
    n, p = X.shape
    out = {}
    for j in range(p):
        if p == 1:
            out[names[j]] = 1.0
            continue
        y = X[:, j]
        others = np.delete(X, j, axis=1)
        fit = ols(y, add_constant(others))
        r2 = fit["r2"]
        out[names[j]] = float(1.0 / (1.0 - r2)) if r2 < 1.0 else float("inf")
    return out


def studentized_residuals(fit: dict) -> np.ndarray:
    """Internally studentised residuals r / sqrt(sigma^2 (1 - h)) from the residual variance estimate."""
    resid = fit["resid"]
    hat = fit["hat"]
    df = fit["df"]
    sigma2 = fit["rss"] / df
    denom = np.sqrt(np.maximum(sigma2 * (1.0 - hat), 1e-300))
    return resid / denom


def cooks_distance(fit: dict) -> np.ndarray:
    """Cook's distance of every observation."""
    r = studentized_residuals(fit)
    hat = fit["hat"]
    k = fit["k"]
    return (r ** 2 / k) * (hat / np.maximum(1.0 - hat, 1e-12))


def standardize(x: np.ndarray) -> tuple[np.ndarray, float, float]:
    """Z-score using the sample mean and sample SD (ddof=1)."""
    x = np.asarray(x, dtype=float)
    mu = float(x.mean())
    sd = float(x.std(ddof=1))
    if sd == 0:
        raise ValueError("cannot standardize a constant")
    return (x - mu) / sd, mu, sd


def rcs_basis(x: np.ndarray, knots: list[float] | np.ndarray) -> np.ndarray:
    """Restricted (natural) cubic spline basis with K knots (Harrell's parameterisation).

    Returns an (n, K) matrix: column 0 is x and columns 1..K-2 are the nonlinear
    terms; the function is linear before the first knot and after the last knot.
    K must be >= 3.
    """
    x = np.asarray(x, dtype=float)
    k = np.asarray(knots, dtype=float)
    if k.size < 3:
        raise ValueError("restricted cubic spline needs at least 3 knots")
    if np.any(np.diff(k) <= 0):
        raise ValueError("knots must be strictly increasing")
    scale = (k[-1] - k[0]) ** 2
    cols = [x]
    kl, k1 = k[-1], k[-2]
    for j in range(k.size - 2):
        kj = k[j]
        a = np.maximum(x - kj, 0.0) ** 3
        b = np.maximum(x - k1, 0.0) ** 3 * (kl - kj) / (kl - k1)
        c = np.maximum(x - kl, 0.0) ** 3 * (k1 - kj) / (kl - k1)
        cols.append((a - b + c) / scale)
    return np.column_stack(cols)


def spline_quantile_knots(x: np.ndarray, probs=(0.10, 0.50, 0.90)) -> list[float]:
    return [float(np.quantile(x, p)) for p in probs]


def draw_coefficients(beta: np.ndarray, cov: np.ndarray, n_draws: int, seed: int) -> np.ndarray:
    """Fixed-seed multivariate-normal draws of the coefficient vector."""
    rng = np.random.default_rng(seed)
    return rng.multivariate_normal(beta, cov, size=n_draws)


def spline_predict_ci(X_new: np.ndarray, beta: np.ndarray, cov: np.ndarray, df: int,
                      alpha: float = 0.05) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Point prediction and delta-method CI for rows of X_new."""
    X_new = np.asarray(X_new, dtype=float)
    pred = X_new @ beta
    se = np.sqrt(np.maximum(np.einsum("ij,jk,ik->i", X_new, cov, X_new), 0.0))
    crit = float(stats.t.ppf(1.0 - alpha / 2.0, df))
    return pred, pred - crit * se, pred + crit * se


def bootstrap_indices(n: int, n_boot: int, seed: int) -> np.ndarray:
    """(n_boot, n) resampled row indices, fixed seed."""
    rng = np.random.default_rng(seed)
    return rng.integers(0, n, size=(n_boot, n))


def demean_within(values: np.ndarray, groups: np.ndarray) -> np.ndarray:
    """Subtract group means (column-wise for a 2-D array)."""
    out = np.array(values, dtype=float, copy=True)
    for g in np.unique(groups):
        m = groups == g
        out[m] -= out[m].mean(axis=0)
    return out


def twoway_demean(values: np.ndarray, g1: np.ndarray, g2: np.ndarray,
                  tol: float = 1e-12, max_iter: int = 200) -> np.ndarray:
    """Alternating-projection two-way within transformation (absorbs both FE sets)."""
    out = np.array(values, dtype=float, copy=True)
    for _ in range(max_iter):
        prev = out.copy()
        out = demean_within(out, g1)
        out = demean_within(out, g2)
        if np.max(np.abs(out - prev)) < tol:
            break
    return out


def cluster_ols(y, X, clusters, absorbed_k: int = 0) -> dict:
    """OLS on already-transformed data with cluster-robust (CR1) covariance.

    X must NOT contain an intercept (fixed effects are absorbed by the caller).
    Variance: (X'X)^-1 [sum_g X_g'u_g u_g'X_g] (X'X)^-1 * G/(G-1) * (n-1)/(n-k_eff).
    Inference uses t with G-1 degrees of freedom (cluster level).
    """
    y = np.asarray(y, dtype=float).ravel()
    X = np.asarray(X, dtype=float)
    clusters = np.asarray(clusters)
    n, k = X.shape
    bread = np.linalg.inv(X.T @ X)
    beta = bread @ (X.T @ y)
    resid = y - X @ beta
    groups = np.unique(clusters)
    G = len(groups)
    meat = np.zeros((k, k))
    for g in groups:
        m = clusters == g
        s = X[m].T @ resid[m]
        meat += np.outer(s, s)
    k_eff = k + absorbed_k
    scale = (G / (G - 1.0)) * ((n - 1.0) / max(n - k_eff, 1.0))
    cov = scale * bread @ meat @ bread
    rss = float(resid @ resid)
    return {"beta": beta, "resid": resid, "cov_cluster": cov, "n": n, "k": k,
            "G": int(G), "df_cluster": int(G - 1), "rss": rss}

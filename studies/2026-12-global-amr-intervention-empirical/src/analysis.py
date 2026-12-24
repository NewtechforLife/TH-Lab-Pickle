#!/usr/bin/env python3
"""Empirical analysis pipeline for Study 28 (deterministic, CPU-only, numpy/scipy).

Reads data/processed/*.csv + data/data_inventory.json and writes
results/analysis_results.json (the single source of every number in the paper).

Analyses
  A. data summary / descriptives
  B. surveillance gap (coverage by income group and region, population-weighted)
  C. cross-country associations: bivariate and adjusted OLS with HC1 robust SE,
     region fixed effects, population weights, 2024-only, outlier-trimmed,
     income-group strata, missing-indicator model; VIF diagnostics
  D. nonlinearity: restricted cubic spline (10/50/90th percentile knots),
     quartile-average slopes and a median-knot piecewise-linear hinge
  E. observational association scenarios (low quartile -> median / 75th pct),
     linear and spline, adjusted and marginal, with 95% CIs -- explicitly NOT causal
  F. antibiotic consumption / AWaRe Access models

Usage: python3 src/analysis.py
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

import stats_utils as su

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
OUT = ROOT / "results" / "analysis_results.json"
INVENTORY = ROOT / "data" / "data_inventory.json"

SEED = 20261224
CTRL_FULL = ["log_gdp", "log_health", "urban_pct", "log_pop"]
CTRL_GDP = ["log_gdp", "urban_pct", "log_pop"]
CTRL_NAMES = {"log_gdp": "log GDP per capita (PPP)",
              "log_health": "log health expenditure per capita",
              "urban_pct": "urban population share",
              "log_pop": "log population"}
PREDICTORS = ["wash_ws", "water_basic", "sanitation_basic", "handwashing", "wash_all3",
              "dtp3", "measles", "amc_ddd", "aware_access", "aware_watch"]
OUTCOMES = ["ecoli_3gc", "mrsa", "amr_mean"]
INCOME_ORDER = ["High income", "Upper middle income", "Lower middle income", "Low income"]
INCOME_SHORT = {"High income": "High", "Upper middle income": "Upper-middle",
                "Lower middle income": "Lower-middle", "Low income": "Low"}


def read_csv(name: str) -> list[dict]:
    return list(csv.DictReader((PROC / name).open(encoding="utf-8")))


def fl(row: dict, key: str):
    v = row.get(key)
    if v is None or v == "":
        return None
    return float(v)


def complete(rows: list[dict], cols: list[str]) -> list[dict]:
    return [r for r in rows if all(fl(r, c) is not None for c in cols)]


def infer(model: dict) -> dict:
    """Inference block for coefficient index 1 (the standardised predictor)."""
    ci = su.ci_from_cov(model["beta"], model["cov_hc1"], 1, model["df"])
    out = {"estimate": round(ci["estimate"], 4), "se": round(ci["se"], 4),
           "t": round(ci["t"], 4), "p": round(ci["p"], 6),
           "ci_low": round(ci["ci_low"], 4), "ci_high": round(ci["ci_high"], 4),
           "df": int(ci["df"])}
    return out


def design_matrix(data: list[dict], xcol: str, ctrls: list[str], region: bool = False,
                  missing_indicator: bool = False):
    """Standardised predictor + standardised controls (+ region dummies).

    Returns (X, names, meta) where meta carries the mean/SD used to standardise the
    predictor (so a 1-SD coefficient can be converted back to the raw scale).
    """
    x_raw = np.array([fl(r, xcol) for r in data], dtype=float)
    if missing_indicator and np.any(np.isnan(x_raw)):
        miss = np.isnan(x_raw).astype(float)
        mu = float(np.nanmean(x_raw))
        sd = float(np.nanstd(x_raw, ddof=1))
        z = np.where(np.isnan(x_raw), 0.0, (x_raw - mu) / sd)
        cols = [z, miss]
        names = [xcol + "_z", xcol + "_missing"]
        meta = {"x_mean": mu, "x_sd": sd, "n_missing": int(miss.sum())}
    else:
        if np.any(np.isnan(x_raw)):
            raise ValueError(f"missing values in {xcol} after complete-case filter")
        z, mu, sd = su.standardize(x_raw)
        cols = [z]
        names = [xcol + "_z"]
        meta = {"x_mean": float(mu), "x_sd": float(sd), "n_missing": 0}
    for c in ctrls:
        v = np.array([fl(r, c) for r in data], dtype=float)
        vv, cmu, csd = su.standardize(v)
        cols.append(vv)
        names.append(c + "_z")
        meta[f"{c}_mean"] = float(cmu)
        meta[f"{c}_sd"] = float(csd)
    if region:
        regs = sorted({r["region"] for r in data})
        for rg in regs[1:]:
            d = np.array([1.0 if r["region"] == rg else 0.0 for r in data])
            if d.sum() > 0:
                cols.append(d)
                names.append("region_" + rg)
    X = su.add_constant(np.column_stack(cols))
    return X, names, meta


def fit(data: list[dict], ycol: str, xcol: str, ctrls: list[str], region: bool = False,
        weights: str | None = None, drop_outliers: bool = False,
        missing_indicator: bool = False) -> dict:
    y = np.array([fl(r, ycol) for r in data], dtype=float)
    X, names, meta = design_matrix(data, xcol, ctrls, region=region,
                                   missing_indicator=missing_indicator)
    w = None
    if weights == "population":
        w = np.array([fl(r, "population") for r in data], dtype=float)
    m = su.ols(y, X, weights=w)
    kept = len(data)
    if drop_outliers:
        sr = su.studentized_residuals(m)
        cd = su.cooks_distance(m)
        n = len(y)
        keep = (np.abs(sr) <= 3.0) & (cd <= 4.0 / n)
        kept = int(keep.sum())
        m = su.ols(y[keep], X[keep])
    res = infer(m)
    res.update({"n": int(kept), "r2": round(float(m["r2"]), 4),
                "adj_r2": round(float(m["adj_r2"]), 4)})
    if region:
        res["controls"] = ctrls + ["region FE"]
    else:
        res["controls"] = list(ctrls)
    if weights:
        res["weights"] = weights
    res["x_mean"] = round(meta["x_mean"], 4)
    res["x_sd"] = round(meta["x_sd"], 4)
    return res


def model_specs() -> dict:
    return {
        "bivar": dict(ctrls=[], label="Bivariate (no controls)"),
        "adj": dict(ctrls=CTRL_FULL, label="Adjusted (GDP, health spending, urbanisation, population)"),
        "adj_region": dict(ctrls=CTRL_FULL, region=True, label="Adjusted + region fixed effects"),
        "adj_gdp_only": dict(ctrls=CTRL_GDP, label="Adjusted without health spending (GDP, urbanisation, population)"),
        "adj_popw": dict(ctrls=CTRL_FULL, weights="population", label="Adjusted, population-weighted"),
        "adj_2024": dict(ctrls=CTRL_FULL, subset="y2024", label="Adjusted, outcome year 2024 only"),
        "adj_noout": dict(ctrls=CTRL_FULL, drop_outliers=True, label="Adjusted, outliers removed (|studentised|>3 or Cook's D>4/n)"),
        "low_mid": dict(ctrls=CTRL_FULL, subset="low_mid", label="Adjusted, low + lower-middle income"),
        "up_high": dict(ctrls=CTRL_FULL, subset="up_high", label="Adjusted, upper-middle + high income"),
    }


def subset_rows(rows: list[dict], kind: str | None) -> list[dict]:
    if kind is None:
        return rows
    if kind == "y2024":
        return [r for r in rows if r["outcome_year"] == "2024"]
    if kind == "low_mid":
        return [r for r in rows if r["income_group"] in ("Low income", "Lower middle income")]
    if kind == "up_high":
        return [r for r in rows if r["income_group"] in ("Upper middle income", "High income")]
    raise ValueError(kind)


def run_model(cs: list[dict], ycol: str, xcol: str, spec: dict) -> dict:
    need = [ycol, xcol] + spec["ctrls"]
    if spec.get("weights"):
        need = need + [spec["weights"]]
    data = complete(subset_rows(cs, spec.get("subset")), need)
    return fit(data, ycol, xcol, spec["ctrls"], region=spec.get("region", False),
               weights=spec.get("weights"), drop_outliers=spec.get("drop_outliers", False))


# ------------------------------------------------------------------------------
# B. surveillance gap
# ------------------------------------------------------------------------------
def surveillance_gap(cov: list[dict]) -> dict:
    def agg(rows: list[dict]) -> dict:
        n = len(rows)
        pop = sum(fl(r, "population_2024") or 0.0 for r in rows)
        pop_no = sum(fl(r, "population_2024") or 0.0 for r in rows if r["has_amr"] == "0")
        pop_no_amc = sum(fl(r, "population_2024") or 0.0 for r in rows if r["has_amc"] == "0")
        n_amr = sum(int(r["has_amr"]) for r in rows)
        n_ecoli = sum(int(r["has_ecoli"]) for r in rows)
        n_mrsa = sum(int(r["has_mrsa"]) for r in rows)
        n_amc = sum(int(r["has_amc"]) for r in rows)
        n_aware = sum(int(r["has_aware"]) for r in rows)
        n_both_enrol = sum(1 for r in rows if r["glass_enrolment_2024"] == "Both")
        n_enrolled_amr = sum(1 for r in rows if r["glass_enrolment_2024"] in ("Both", "AMR only"))
        n_std = sum(1 for r in rows if r["national_amr_system_2024"] == "Standardized national AMR surveillance system")
        n_nocap = sum(1 for r in rows if r["national_amr_system_2024"] == "No capacity for generating data on antibiotic resistance")
        n_notlisted = sum(1 for r in rows if r["national_amr_system_2024"] == "Not listed")
        n_water = sum(int(r["has_water"]) for r in rows)
        return {
            "n_countries": n,
            "n_amr": n_amr, "pct_amr": round(100.0 * n_amr / n, 2),
            "n_ecoli": n_ecoli, "n_mrsa": n_mrsa,
            "n_amc": n_amc, "pct_amc": round(100.0 * n_amc / n, 2),
            "n_aware": n_aware, "pct_aware": round(100.0 * n_aware / n, 2),
            "n_enrolled_both": n_both_enrol, "pct_enrolled_both": round(100.0 * n_both_enrol / n, 2),
            "n_enrolled_amr": n_enrolled_amr, "pct_enrolled_amr": round(100.0 * n_enrolled_amr / n, 2),
            "n_standardized_system": n_std, "pct_standardized_system": round(100.0 * n_std / n, 2),
            "n_no_capacity": n_nocap, "pct_no_capacity": round(100.0 * n_nocap / n, 2),
            "n_not_listed": n_notlisted,
            "n_water": n_water, "pct_water": round(100.0 * n_water / n, 2),
            "population": int(round(pop)),
            "population_no_amr": int(round(pop_no)),
            "pct_population_no_amr": round(100.0 * pop_no / pop, 2) if pop else None,
            "pct_population_no_amc": round(100.0 * pop_no_amc / pop, 2) if pop else None,
        }

    by_income = [dict({"group": g}, **agg([r for r in cov if r["income_group"] == g]))
                 for g in INCOME_ORDER]
    regions = sorted({r["region"] for r in cov})
    by_region = [dict({"group": g}, **agg([r for r in cov if r["region"] == g])) for g in regions]
    uncovered = sorted([r for r in cov if r["has_amr"] == "0" and fl(r, "population_2024")],
                       key=lambda r: -fl(r, "population_2024"))
    top_uncovered = [{"iso3": r["iso3"], "country": r["country"], "income_group": r["income_group"],
                      "population_millions": round(fl(r, "population_2024") / 1e6, 1),
                      "glass_enrolment_2024": r["glass_enrolment_2024"]} for r in uncovered[:8]]
    # population share living in countries with a GLASS AMR observation
    g = agg(cov)
    return {"global": g, "by_income": by_income, "by_region": by_region,
            "top_uncovered_countries": top_uncovered}


# ------------------------------------------------------------------------------
# D. nonlinearity
# ------------------------------------------------------------------------------
def nonlinear(cs: list[dict], ycol: str, xcol: str) -> dict:
    data = complete(cs, [ycol, xcol] + CTRL_FULL)
    y = np.array([fl(r, ycol) for r in data], dtype=float)
    x = np.array([fl(r, xcol) for r in data], dtype=float)
    q = np.quantile(x, [0.0, 0.25, 0.50, 0.75, 1.0])
    knots = su.spline_quantile_knots(x, (0.10, 0.50, 0.90))
    B = su.rcs_basis(x, knots)
    C = np.column_stack([su.standardize(np.array([fl(r, c) for r in data], dtype=float))[0]
                         for c in CTRL_FULL])
    X = su.add_constant(np.column_stack([B, C]))
    m = su.ols(y, X)
    beta, cov, df = m["beta"], m["cov_hc1"], m["df"]

    def row(v):
        return np.concatenate([[1.0], su.rcs_basis(np.array([v]), knots)[0], np.zeros(len(CTRL_FULL))])

    quartile_slopes = []
    for j in range(4):
        a, b = float(q[j]), float(q[j + 1])
        c = (row(b) - row(a)) / (b - a)
        ci = su.linear_combination_ci(c, beta, cov, df)
        quartile_slopes.append({
            "quartile": j + 1, "lo": round(a, 2), "hi": round(b, 2),
            "slope_per10": round(10.0 * ci["estimate"], 4),
            "ci_low": round(10.0 * ci["ci_low"], 4), "ci_high": round(10.0 * ci["ci_high"], 4),
            "p": round(ci["p"], 6),
        })
    # slope difference Q4 - Q1
    c4 = (row(float(q[4])) - row(float(q[3]))) / (q[4] - q[3])
    c1 = (row(float(q[1])) - row(float(q[0]))) / (q[1] - q[0])
    diff = su.linear_combination_ci(10.0 * (c4 - c1), beta, cov, df)

    # median-knot piecewise linear hinge
    med = float(q[2])
    Xh = su.add_constant(np.column_stack([x - med, np.maximum(x - med, 0.0), C]))
    mh = su.ols(y, Xh)
    b1 = su.ci_from_cov(mh["beta"], mh["cov_hc1"], 1, mh["df"])
    b2 = su.ci_from_cov(mh["beta"], mh["cov_hc1"], 2, mh["df"])
    hinge = {
        "knot": round(med, 2),
        "slope_below_per10": round(10.0 * b1["estimate"], 4),
        "slope_below_ci_low": round(10.0 * b1["ci_low"], 4),
        "slope_below_ci_high": round(10.0 * b1["ci_high"], 4),
        "slope_below_p": round(b1["p"], 6),
        "slope_above_per10": round(10.0 * b2["estimate"], 4),
        "slope_above_ci_low": round(10.0 * b2["ci_low"], 4),
        "slope_above_ci_high": round(10.0 * b2["ci_high"], 4),
        "slope_above_p": round(b2["p"], 6),
        "n": len(data),
    }
    # grid curve for the figure: knots fixed, covariates at their sample mean (zero z)
    grid = np.linspace(float(q[0]), float(q[4]), 60)
    Bg = su.rcs_basis(grid, knots)
    Xg = su.add_constant(np.column_stack([Bg, np.zeros((len(grid), len(CTRL_FULL)))]))
    pred, lo, hi = su.spline_predict_ci(Xg, beta, cov, df)
    curve = [{"x": round(float(gx), 3), "y": round(float(py), 3),
              "lo": round(float(ly), 3), "hi": round(float(hy), 3)}
             for gx, py, ly, hy in zip(grid, pred, lo, hi)]
    return {
        "n": len(data), "knots": [round(float(k), 3) for k in knots],
        "quartile_bounds": [round(float(v), 3) for v in q],
        "quartile_slopes": quartile_slopes,
        "slope_diff_q4_minus_q1_per10": {
            "estimate": round(float(diff["estimate"]), 4),
            "ci_low": round(float(diff["ci_low"]), 4), "ci_high": round(float(diff["ci_high"]), 4),
            "p": round(float(diff["p"]), 6)},
        "hinge": hinge,
        "curve": curve,
        "observed": [{"iso3": r["iso3"], "x": round(float(xx), 3), "y": round(float(yy), 3)}
                     for r, xx, yy in zip(data, x, y)],
    }


# ------------------------------------------------------------------------------
# E. observational scenarios
# ------------------------------------------------------------------------------
def scenario(cs: list[dict], ycol: str, xcol: str, targets=("median", "p75")) -> dict:
    data = complete(cs, [ycol, xcol] + CTRL_FULL)
    y = np.array([fl(r, ycol) for r in data], dtype=float)
    x = np.array([fl(r, xcol) for r in data], dtype=float)
    pop = np.array([fl(r, "population") for r in data], dtype=float)
    x_sd = float(x.std(ddof=1))  # linear coefficients are per 1 SD; contrast uses dx / SD
    q = np.quantile(x, [0.0, 0.25, 0.50, 0.75, 1.0])
    low = x <= q[1]
    targets_val = {"median": float(q[2]), "p75": float(q[3])}
    # adjusted linear model
    Xa, _, _ = design_matrix(data, xcol, CTRL_FULL)
    ma = su.ols(y, Xa)
    b_adj = float(ma["beta"][1])
    se_adj = float(np.sqrt(ma["cov_hc1"][1, 1]))
    df_adj = ma["df"]
    # marginal (unadjusted) linear model
    Xb = su.add_constant(np.column_stack([su.standardize(x)[0]]))
    mb = su.ols(y, Xb)
    b_biv = float(mb["beta"][1])
    se_biv = float(np.sqrt(mb["cov_hc1"][1, 1]))
    df_biv = mb["df"]
    # adjusted spline
    knots = su.spline_quantile_knots(x, (0.10, 0.50, 0.90))
    B = su.rcs_basis(x, knots)
    C = np.column_stack([su.standardize(np.array([fl(r, c) for r in data], dtype=float))[0]
                         for c in CTRL_FULL])
    Xs = su.add_constant(np.column_stack([B, C]))
    ms = su.ols(y, Xs)
    beta_s, cov_s, df_s = ms["beta"], ms["cov_hc1"], ms["df"]

    out = {"predictor": xcol, "outcome": ycol, "n_total": len(data),
           "quartiles": [round(float(v), 3) for v in q],
           "low_group_n": int(low.sum()),
           "low_group_population": int(round(float(pop[low].sum()))),
           "low_group_x_mean": round(float(x[low].mean()), 3),
           "targets": {}}
    for tname in targets:
        t = targets_val[tname]
        dx = t - x[low]
        # unweighted mean change
        c = np.zeros(len(ma["beta"]))
        c[1] = float(dx.mean()) / x_sd
        ci_adj = su.linear_combination_ci(c, ma["beta"], ma["cov_hc1"], df_adj)
        cw = np.zeros(len(ma["beta"]))
        cw[1] = float((dx * pop[low]).sum() / pop[low].sum()) / x_sd
        ci_adj_w = su.linear_combination_ci(cw, ma["beta"], ma["cov_hc1"], df_adj)
        cb = np.zeros(2)
        cb[1] = float(dx.mean()) / x_sd
        ci_biv = su.linear_combination_ci(cb, mb["beta"], mb["cov_hc1"], df_biv)
        # spline: mean over low group of f(t) - f(x_i)
        diff_rows = np.array([su.rcs_basis(np.array([t]), knots)[0] - B[i] for i in np.where(low)[0]])
        cs = np.zeros(len(beta_s))
        cs[1:1 + B.shape[1]] = diff_rows.mean(axis=0)
        ci_spl = su.linear_combination_ci(cs, beta_s, cov_s, df_s)
        # fixed-seed simulation interval for the spline scenario (multivariate normal draws)
        draws = su.draw_coefficients(beta_s, cov_s, 4000, SEED)
        sims = draws[:, 1:1 + B.shape[1]] @ diff_rows.mean(axis=0)
        out["targets"][tname] = {
            "target_value": round(t, 3),
            "mean_delta_x": round(float(dx.mean()), 3),
            "linear_adjusted": {"estimate": round(ci_adj["estimate"], 3),
                                "ci_low": round(ci_adj["ci_low"], 3),
                                "ci_high": round(ci_adj["ci_high"], 3), "p": round(ci_adj["p"], 6)},
            "linear_adjusted_pop_weighted": {"estimate": round(ci_adj_w["estimate"], 3),
                                             "ci_low": round(ci_adj_w["ci_low"], 3),
                                             "ci_high": round(ci_adj_w["ci_high"], 3),
                                             "p": round(ci_adj_w["p"], 6)},
            "linear_marginal": {"estimate": round(ci_biv["estimate"], 3),
                                "ci_low": round(ci_biv["ci_low"], 3),
                                "ci_high": round(ci_biv["ci_high"], 3), "p": round(ci_biv["p"], 6)},
            "spline_adjusted": {"estimate": round(ci_spl["estimate"], 3),
                                "ci_low": round(ci_spl["ci_low"], 3),
                                "ci_high": round(ci_spl["ci_high"], 3), "p": round(ci_spl["p"], 6)},
            "spline_sim_ci": [round(float(np.quantile(sims, 0.025)), 3),
                              round(float(np.quantile(sims, 0.975)), 3)],
        }
    # top-quartile -> median scenario (for consumption: cutting high use to the median)
    top = x >= q[3]
    t = float(q[2])
    dx_top = t - x[top]
    c = np.zeros(len(ma["beta"]))
    c[1] = float(dx_top.mean()) / x_sd
    ci_top = su.linear_combination_ci(c, ma["beta"], ma["cov_hc1"], df_adj)
    cwt = np.zeros(len(ma["beta"]))
    cwt[1] = float((dx_top * pop[top]).sum() / pop[top].sum()) / x_sd
    ci_top_w = su.linear_combination_ci(cwt, ma["beta"], ma["cov_hc1"], df_adj)
    out["top_group_to_median"] = {
        "n": int(top.sum()), "population": int(round(float(pop[top].sum()))),
        "x_mean": round(float(x[top].mean()), 3), "target_value": round(t, 3),
        "mean_delta_x": round(float(dx_top.mean()), 3),
        "linear_adjusted": {"estimate": round(ci_top["estimate"], 3),
                            "ci_low": round(ci_top["ci_low"], 3),
                            "ci_high": round(ci_top["ci_high"], 3), "p": round(ci_top["p"], 6)},
        "linear_adjusted_pop_weighted": {"estimate": round(ci_top_w["estimate"], 3),
                                         "ci_low": round(ci_top_w["ci_low"], 3),
                                         "ci_high": round(ci_top_w["ci_high"], 3),
                                         "p": round(ci_top_w["p"], 6)},
    }
    return out


def descriptives(rows: list[dict], keys: list[str]) -> dict:
    out = {}
    for k in keys:
        v = np.array([fl(r, k) for r in rows if fl(r, k) is not None], dtype=float)
        out[k] = {"n": int(v.size), "mean": round(float(v.mean()), 3),
                  "sd": round(float(v.std(ddof=1)), 3), "min": round(float(v.min()), 3),
                  "median": round(float(np.median(v)), 3), "max": round(float(v.max()), 3)}
    return out


def panel_models(panel: list[dict]) -> dict:
    """Two-way (country + year) and country-only fixed-effects models on the 2016-2024 panel.

    Within-country variation in WASH coverage is tiny, so the panel is reported together
    with its within-country SD and cluster-robust (country) standard errors.
    """
    out = {}
    for ycol in ["ecoli_3gc", "mrsa"]:
        out[ycol] = {}
        for xcol in ["wash_ws", "water_basic", "sanitation_basic", "dtp3", "measles",
                     "amc_ddd", "aware_access"]:
            data = complete(panel, [ycol, xcol] + CTRL_FULL)
            y = np.array([fl(r, ycol) for r in data], dtype=float)
            x_raw = np.array([fl(r, xcol) for r in data], dtype=float)
            z, _mu, sd = su.standardize(x_raw)
            cols = [z]
            for c in CTRL_FULL:
                v = np.array([fl(r, c) for r in data], dtype=float)
                cols.append(su.standardize(v)[0])
            X = np.column_stack(cols)
            c1 = np.array([r["iso3"] for r in data])
            c2 = np.array([r["year"] for r in data])
            within = []
            for iso in sorted(set(c1)):
                xs = x_raw[c1 == iso]
                if xs.size > 1:
                    within.append(float(xs.std(ddof=1)))
            rec = {"n": int(len(y)), "n_countries": int(len(set(c1))),
                   "pooled_sd": round(float(sd), 3),
                   "within_sd_median": round(float(np.median(within)), 3) if within else None,
                   "within_sd_max": round(float(np.max(within)), 3) if within else None,
                   "controls": list(CTRL_FULL)}
            for label, twoway in (("twfe", True), ("country_fe", False)):
                if twoway:
                    Yd = su.twoway_demean(y.reshape(-1, 1), c1, c2)[:, 0]
                    Xd = su.twoway_demean(X, c1, c2)
                    absk = len(set(c1)) + len(set(c2)) - 1
                else:
                    Yd = su.demean_within(y.reshape(-1, 1), c1)[:, 0]
                    Xd = su.demean_within(X, c1)
                    absk = len(set(c1))
                m = su.cluster_ols(Yd, Xd, c1, absorbed_k=absk)
                se = float(np.sqrt(m["cov_cluster"][0, 0]))
                ci = su.coef_inference(float(m["beta"][0]), se, m["df_cluster"])
                rec[label] = {"estimate": round(ci["estimate"], 4), "se": round(ci["se"], 4),
                              "p": round(ci["p"], 6), "ci_low": round(ci["ci_low"], 4),
                              "ci_high": round(ci["ci_high"], 4), "df": int(ci["df"])}
            out[ycol][xcol] = rec
    return out


def main() -> int:
    cs = read_csv("cross_section.csv")
    cov = read_csv("country_coverage.csv")
    inv = json.loads(INVENTORY.read_text(encoding="utf-8"))

    base = complete(cs, ["ecoli_3gc", "mrsa"] + CTRL_FULL)
    specs = model_specs()

    # ---- A. descriptives
    desc_keys = ["ecoli_3gc", "mrsa", "amr_mean", "wash_ws", "water_basic", "sanitation_basic",
                 "handwashing", "wash_all3", "dtp3", "measles", "health_exp_pc", "gdp_pc_ppp",
                 "urban_pct", "population", "amc_ddd", "aware_access"]
    desc = descriptives(cs, desc_keys)
    desc_base = descriptives(base, desc_keys)
    sample_composition = {
        "n_cross_section": len(cs),
        "n_analysis_base": len(base),
        "outcome_year_counts": {str(k): int(v) for k, v in sorted(
            __import__("collections").Counter(r["outcome_year"] for r in cs).items())},
        "income_groups_cross_section": {g: sum(1 for r in cs if r["income_group"] == g) for g in INCOME_ORDER},
        "income_groups_analysis": {g: sum(1 for r in base if r["income_group"] == g) for g in INCOME_ORDER},
        "regions_analysis": {reg: sum(1 for r in base if r["region"] == reg)
                             for reg in sorted({r["region"] for r in base})},
        "n_amc_subsample": len(complete(base, ["amc_ddd"])),
        "n_amc_regions": {reg: sum(1 for r in complete(base, ["amc_ddd"]) if r["region"] == reg)
                          for reg in sorted({r["region"] for r in base})},
    }

    # ---- C. associations
    associations = {}
    for ycol in OUTCOMES:
        associations[ycol] = {}
        for xcol in PREDICTORS:
            associations[ycol][xcol] = {}
            for mname, spec in specs.items():
                try:
                    associations[ycol][xcol][mname] = run_model(cs, ycol, xcol, spec)
                except (np.linalg.LinAlgError, ValueError) as exc:
                    associations[ycol][xcol][mname] = {"error": f"{type(exc).__name__}: {exc}"}

    # missing-indicator sensitivity for the two predictors with structural missingness
    missing_sens = {}
    for ycol in ["ecoli_3gc", "mrsa"]:
        for xcol in ["handwashing", "wash_all3"]:
            data = complete(cs, [ycol] + CTRL_FULL)
            missing_sens.setdefault(ycol, {})[xcol] = fit(
                data, ycol, xcol, CTRL_FULL, missing_indicator=True)

    # ---- VIF (adjusted model with each headline predictor)
    vif = {}
    for xcol in ["wash_ws", "sanitation_basic", "dtp3", "amc_ddd", "aware_access"]:
        data = complete(base, [xcol])
        cols = [xcol] + CTRL_FULL
        M = np.column_stack([su.standardize(np.array([fl(r, c) for r in data], dtype=float))[0]
                             for c in cols])
        vif[xcol] = {k: round(float(v), 2) for k, v in su.vif(M, cols).items()}
        vif[xcol]["n"] = len(data)

    # ---- D. nonlinearity
    nonlinearity = {}
    for ycol in ["ecoli_3gc", "mrsa"]:
        nonlinearity[ycol] = {}
        for xcol in ["wash_ws", "sanitation_basic", "dtp3"]:
            nonlinearity[ycol][xcol] = nonlinear(cs, ycol, xcol)

    # ---- E. scenarios
    scenarios = {}
    for ycol in ["ecoli_3gc", "mrsa"]:
        for xcol in ["wash_ws", "dtp3"]:
            scenarios.setdefault(xcol, {})[ycol] = scenario(cs, ycol, xcol)
    for ycol in ["ecoli_3gc", "mrsa"]:
        scenarios.setdefault("aware_access", {})[ycol] = scenario(cs, ycol, "aware_access")
    scenarios["amc_ddd"] = {"ecoli_3gc": scenario(cs, "ecoli_3gc", "amc_ddd")}

    # ---- F. consumption models (AMC + AWaRe)
    consumption = {}
    for ycol in OUTCOMES:
        consumption[ycol] = {}
        for xcol in ["amc_ddd", "aware_access", "aware_watch"]:
            consumption[ycol][xcol] = {
                m: associations[ycol][xcol][m] for m in
                ("bivar", "adj", "adj_region", "adj_gdp_only", "adj_popw", "adj_2024",
                 "adj_noout", "low_mid", "up_high")
            }

    # ---- G. panel fixed-effects models (2016-2024)
    panel = read_csv("panel.csv")
    panel_fe = panel_models(panel)

    results = {
        "meta": {
            "study": "S28 global-amr-intervention-empirical",
            "seed": SEED,
            "n_economies": len(cov),
            "n_cross_section": len(cs),
            "n_analysis_base": len(base),
            "n_amc_subsample": sample_composition["n_amc_subsample"],
            "outcomes": OUTCOMES,
            "predictors": PREDICTORS,
            "model_labels": {k: v["label"] for k, v in specs.items()},
            "control_names": CTRL_NAMES,
            "evidence_labels": {
                "outcome": "measured national surveillance observations reported to WHO GLASS",
                "amc": "reported national antibiotic consumption (GLASS-AMC)",
                "wash_vaccine": "WHO/UNICEF modelled national estimates (JMP, WUENIC)",
                "scenario": "observational association scenario (not a causal estimate)",
            },
        },
        "data_inventory_summary": {
            "manifest_verified": inv["manifest_verified"],
            "coverage": inv["coverage"],
            "cross_checks": inv["cross_checks"],
            "blocked_sources": [{"id": b["id"], "http_status": b["http_status"]}
                                for b in inv["blocked_sources"]],
        },
        "surveillance": surveillance_gap(cov),
        "sample": sample_composition,
        "descriptives": {"cross_section": desc, "analysis_sample": desc_base},
        "associations": associations,
        "missing_indicator_sensitivity": missing_sens,
        "vif": vif,
        "nonlinear": nonlinearity,
        "scenario": scenarios,
        "consumption": consumption,
        "panel_fe": panel_fe,
        "panel_summary": {"n_country_years": len(panel),
                          "n_countries": len({r["iso3"] for r in panel}),
                          "years": sorted({int(r["year"]) for r in panel})},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)} ({OUT.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

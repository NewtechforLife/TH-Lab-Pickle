#!/usr/bin/env python3
"""Analysis for Study 32 (S32): global trade concentration, import dependence and shocks.

Reads data/processed/*.csv and writes results/analysis_results.json (deterministic;
no timestamps, no RNG). All estimates are observational associations; no causal
effect is identified.

Sections of the output:
  meta, coverage (blind spots, reporting lags, levels and rankings), descriptives,
  cross_section (shock-year OLS with HC1), panel_fe (two-way FE, CR1),
  hhi_panel (three-wave HHI panel), nonlinear (quadratic + hinge + quartile means),
  food_vs_fuel (same-sample horse race), typology (high food / high fuel groups),
  decomposition (descriptive Oaxaca-Blinder gaps).
"""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np

from stats_utils import (add_constant, cluster_ols, coef_inference, linear_combination_ci,
                         ols, standardize, twoway_demean, vif)

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
OUT = ROOT / "results" / "analysis_results.json"
INVENTORY = ROOT / "data" / "data_inventory.json"

REF_YEAR = 2022
LAG_REF_YEAR = 2024
PANEL_YEARS = list(range(2000, 2024))
SHOCK_YEARS = [2008, 2009, 2020, 2022]
HHI_YEARS = [2008, 2019, 2022]
XS_OUTCOMES = ["inflation", "gdp_growth"]
XS_PREDICTORS = ["food_imports", "fuel_imports", "trade_openness", "primary_export_share"]
CONTROLS_INCOME = ["log_gdp_pc"]
CONTROLS_EXCHANGE = ["log_gdp_pc", "xr_depr"]
CONTROLS_MAIN = ["log_gdp_pc", "xr_depr", "current_account", "reserves_months", "investment"]
CONTROLS_FISCAL = CONTROLS_MAIN + ["gov_expense"]

PANEL_OUTCOMES = ["inflation", "gdp_growth"]
PANEL_PREDICTORS = ["food_imports", "fuel_imports", "trade_openness", "primary_export_share"]

NL_PAIRS = [
    (2008, "inflation", "food_imports"),
    (2008, "inflation", "trade_openness"),
    (2008, "inflation", "export_hhi"),
    (2008, "gdp_growth", "food_imports"),
    (2009, "inflation", "fuel_imports"),
    (2009, "gdp_growth", "food_imports"),
    (2020, "inflation", "fuel_imports"),
    (2020, "gdp_growth", "food_imports"),
    (2020, "gdp_growth", "trade_openness"),
    (2022, "inflation", "food_imports"),
    (2022, "inflation", "export_hhi"),
    (2022, "gdp_growth", "food_imports"),
]

DESC_VARS = ["inflation", "gdp_growth", "food_imports", "fuel_imports",
             "food_fuel_imports", "trade_openness", "merch_trade_gdp", "food_exports",
             "fuel_exports", "manuf_exports", "primary_export_share", "export_hhi",
             "export_top1_share", "export_n_products", "log_gdp_pc", "log_pop", "xr_depr",
             "current_account", "reserves_months", "investment", "gov_expense", "urban_share"]

STR_KEYS = {"iso3", "country", "region", "income_group", "series", "status",
            "export_top_chapter"}
INT_KEYS = {"year", "latest_year", "export_n_products"}

# Explicit extreme-but-valid thresholds (identical to data_inventory.json).
EXTREME_THRESHOLDS = {
    "inflation": [("abs>", 100.0)],
    "gdp_growth": [("abs>", 30.0)],
    "food_imports": [(">", 60.0)],
    "fuel_imports": [(">", 60.0)],
    "export_hhi": [(">", 6000.0)],
    "trade_openness": [(">", 300.0)],
    "primary_export_share": [(">", 80.0)],
    "gdp_pc_ppp": [(">", 100000.0)],
    "xr_depr": [("abs>", 100.0)],
    "current_account": [("abs>", 30.0)],
    "reserves_months": [(">", 24.0)],
    "investment": [(">", 50.0)],
    "gov_expense": [(">", 60.0)],
}


def _norm_thresholds(inv_th: dict) -> dict:
    """data_inventory thresholds: {var: [[op, value], ...]} -> {var: [(op, float), ...]}."""
    return {k: [(str(op), float(val)) for op, val in rules] for k, rules in inv_th.items()}


def fnum(x):
    if x is None:
        return None
    if isinstance(x, bool):
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def read_rows(name: str) -> list[dict]:
    path = PROC / name
    with path.open(newline="", encoding="utf-8") as f:
        raw = list(csv.DictReader(f))
    out = []
    for r in raw:
        d = {}
        for k, v in r.items():
            if k in STR_KEYS:
                d[k] = v
            elif k in INT_KEYS:
                d[k] = int(float(v)) if v not in ("", None) else None
            elif v in ("True", "False"):
                d[k] = (v == "True")
            elif v == "" or v is None:
                d[k] = None
            else:
                fv = fnum(v)
                d[k] = fv if fv is not None else v
        out.append(d)
    return out


def col(rows, k):
    return np.array([fnum(r.get(k)) if not isinstance(r.get(k), bool) else np.nan
                     for r in rows], dtype=float)


def complete_rows(rows, cols):
    return [r for r in rows
            if all((fnum(r.get(c)) is not None) if c not in ("export_top_chapter",)
                   else (r.get(c) is not None) for c in cols)]


def summarize_vec(v) -> dict:
    v = np.asarray(v, dtype=float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return {"n": 0}
    return {"n": int(len(v)), "mean": float(np.mean(v)),
            "sd": float(np.std(v, ddof=1)) if len(v) > 1 else 0.0,
            "median": float(np.median(v)), "p25": float(np.quantile(v, 0.25)),
            "p75": float(np.quantile(v, 0.75)), "p90": float(np.quantile(v, 0.90)),
            "min": float(np.min(v)), "max": float(np.max(v))}


def safe(v):
    if v is None:
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return v
    return f if math.isfinite(f) else None


def weighted_mean(values, weights):
    v = np.asarray(values, dtype=float)
    w = np.asarray(weights, dtype=float)
    m = np.isfinite(v) & np.isfinite(w) & (w > 0)
    if not m.any():
        return None
    return float(np.sum(v[m] * w[m]) / np.sum(w[m]))


def extreme_mask(sub, cols, thresholds=None):
    """Explicit extreme-but-valid flag. thresholds: {var: [(op, value), ...]}."""
    th = EXTREME_THRESHOLDS if thresholds is None else thresholds
    mask = np.zeros(len(sub), dtype=bool)
    for c in cols:
        rules = th.get(c)
        if not rules:
            continue
        v = col(sub, c)
        for op, val in rules:
            if op == ">":
                mask |= np.isfinite(v) & (v > float(val))
            elif op == "<":
                mask |= np.isfinite(v) & (v < float(val))
            elif op == "abs>":
                mask |= np.isfinite(v) & (np.abs(v) > float(val))
    return mask


def extreme_z_info(sub, cols, mask):
    zmax = 0.0
    for c in cols:
        v = col(sub, c)
        sd = float(np.std(v, ddof=1))
        if sd > 0:
            zmax = max(zmax, float(np.max(np.abs((v - float(np.mean(v))) / sd))))
    return {"max_abs_z": safe(zmax), "n_excluded": int(np.sum(mask))}


def ols_std(rows, outcome, predictor, controls):
    """OLS on z-scored y and all regressors; HC1 inference; raw pp scale stored too."""
    need = [outcome, predictor] + list(controls)
    sub = complete_rows(rows, need)
    if len(sub) < 12:
        return None
    y = col(sub, outcome)
    Xraw = np.column_stack([col(sub, c) for c in [predictor] + list(controls)])
    ys, mu_y, sd_y = standardize(y)
    Xs = np.zeros_like(Xraw)
    sds = []
    for j in range(Xraw.shape[1]):
        xj, _mu, sd = standardize(Xraw[:, j])
        Xs[:, j] = xj
        sds.append(sd)
    fit = ols(ys, add_constant(Xs))
    cov = fit["cov_hc1"]
    df = fit["df"]
    inf_std = coef_inference(float(fit["beta"][1]), float(np.sqrt(cov[1, 1])), df)
    scale = sd_y / sds[0]
    inf_raw = coef_inference(float(fit["beta"][1]) * scale, float(np.sqrt(cov[1, 1])) * scale, df)
    all_names = [predictor] + list(controls)
    coefs = {}
    for j, name in enumerate(all_names):
        b = float(fit["beta"][j + 1])
        se = float(np.sqrt(cov[j + 1, j + 1]))
        coefs[name] = {"std": coef_inference(b, se, df), "raw_scale": safe(b * sd_y / sds[j])}
    try:
        vifs = vif(Xraw, all_names)
    except Exception:                                    # noqa: BLE001
        vifs = {n: None for n in all_names}
    return {
        "n": int(len(sub)), "df": int(df), "r2": safe(fit["r2"]), "adj_r2": safe(fit["adj_r2"]),
        "sd_y": safe(sd_y), "sd_x": safe(sds[0]),
        "std": inf_std, "raw": inf_raw,
        "pp_per_10pp": safe(inf_raw["estimate"] * 10.0),
        "pp_per_10pp_ci_low": safe(inf_raw["ci_low"] * 10.0),
        "pp_per_10pp_ci_high": safe(inf_raw["ci_high"] * 10.0),
        "vif_predictor": safe(vifs.get(predictor)),
        "vif": {k: safe(v) for k, v in vifs.items()},
        "coefs": coefs,
    }


def ols_fit_std_with_extreme(rows, outcome, predictor, controls, thresholds=None):
    base = ols_std(rows, outcome, predictor, controls)
    if base is None:
        return None, None
    need = [outcome, predictor] + list(controls)
    sub = complete_rows(rows, need)
    mask = extreme_mask(sub, need, thresholds)
    sub2 = [r for r, m in zip(sub, mask) if not m]
    excl = ols_std(sub2, outcome, predictor, controls) if len(sub2) >= 12 else None
    info = {"n_base": len(sub), "n_excluded": int(mask.sum()), "n_after": len(sub2),
            "flagged_iso3": [r["iso3"] for r, m in zip(sub, mask) if m],
            "max_abs_z": extreme_z_info(sub, need, mask)["max_abs_z"]}
    return excl, info


def cross_section_models(panel):
    out = {"shock_years": SHOCK_YEARS, "hhi_years": HHI_YEARS,
           "outcomes": XS_OUTCOMES, "predictors": XS_PREDICTORS,
           "controls_income": CONTROLS_INCOME, "controls_exchange": CONTROLS_EXCHANGE,
           "controls_main": CONTROLS_MAIN, "controls_fiscal": CONTROLS_FISCAL,
           "models": []}
    for year in SHOCK_YEARS:
        rows = [r for r in panel if int(r["year"]) == year]
        for o in XS_OUTCOMES:
            for p in XS_PREDICTORS:
                out["models"].append(_xs_model(rows, year, o, p))
            # HHI concentration model where Comtrade HHI exists for that year
            if year in HHI_YEARS:
                out["models"].append(_xs_model(rows, year, o, "export_hhi"))
    # 2019 HHI pre-shock cross-section is useful too (HHI year not in SHOCK_YEARS)
    rows19 = [r for r in panel if int(r["year"]) == 2019]
    for o in XS_OUTCOMES:
        out["models"].append(_xs_model(rows19, 2019, o, "export_hhi"))
    return out


def _xs_model(rows, year, outcome, predictor):
    row = {"year": year, "outcome": outcome, "predictor": predictor,
           "n_outcome": int(np.isfinite(col(rows, outcome)).sum()),
           "n_predictor": int(np.isfinite(col(rows, predictor)).sum())}
    row["bivariate"] = ols_std(rows, outcome, predictor, [])
    row["income"] = ols_std(rows, outcome, predictor, CONTROLS_INCOME)
    row["exchange"] = ols_std(rows, outcome, predictor, CONTROLS_EXCHANGE)
    row["main"] = ols_std(rows, outcome, predictor, CONTROLS_MAIN)
    excl, info = ols_fit_std_with_extreme(rows, outcome, predictor, CONTROLS_MAIN)
    row["main_excl_extreme"] = excl
    row["extreme_info"] = info
    row["fiscal"] = ols_std(rows, outcome, predictor, CONTROLS_FISCAL)
    return row


# ------------------------------------------------------------------ panel FE
def fe_fit(rows, outcome, predictor, controls):
    need = [outcome, predictor] + list(controls)
    sub = complete_rows(rows, need)
    if len(sub) < 30:
        return None
    iso = np.array([r["iso3"] for r in sub])
    year = np.array([int(r["year"]) for r in sub])
    if len(np.unique(year)) < 2 or len(np.unique(iso)) < 2:
        return None
    y = col(sub, outcome)
    X = np.column_stack([col(sub, c) for c in [predictor] + list(controls)])
    M = twoway_demean(np.column_stack([y, X]), iso, year)
    yt, Xt = M[:, 0], M[:, 1:]
    absorbed = len(np.unique(iso)) + len(np.unique(year)) - 1
    try:
        fit = cluster_ols(yt, Xt, iso, absorbed_k=absorbed)
    except np.linalg.LinAlgError:
        return None
    inf = coef_inference(float(fit["beta"][0]), float(np.sqrt(fit["cov_cluster"][0, 0])),
                         int(fit["df_cluster"]))
    tss = float(np.sum(yt ** 2))
    sd_x = float(np.std(X[:, 0], ddof=1))
    sd_y = float(np.std(y, ddof=1))
    within_sd_x = float(np.std(Xt[:, 0], ddof=1))
    within_sd_y = float(np.std(yt, ddof=1))
    return {
        "n": int(fit["n"]), "n_countries": int(fit["G"]), "n_years": int(len(np.unique(year))),
        "years": [int(w) for w in sorted(np.unique(year))],
        "df_cluster": int(fit["df_cluster"]), "absorbed_fe": int(absorbed),
        "estimate": inf["estimate"], "se": inf["se"], "t": inf["t"], "p": inf["p"],
        "ci_low": inf["ci_low"], "ci_high": inf["ci_high"],
        "r2_within": safe(1.0 - fit["rss"] / tss) if tss > 0 else None,
        "sd_x": safe(sd_x), "sd_y": safe(sd_y),
        "per_sd_x": safe(inf["estimate"] * sd_x),
        "per_sd_x_ci_low": safe(inf["ci_low"] * sd_x),
        "per_sd_x_ci_high": safe(inf["ci_high"] * sd_x),
        "sd_y_per_sd_x": safe(inf["estimate"] * sd_x / sd_y),
        "within_sd_x": safe(within_sd_x), "within_sd_y": safe(within_sd_y),
        "within_sd_beta": safe(inf["estimate"] * within_sd_x / within_sd_y) if within_sd_y > 0 else None,
        "pp_per_10pp": safe(inf["estimate"] * 10.0),
        "pp_per_10pp_ci_low": safe(inf["ci_low"] * 10.0),
        "pp_per_10pp_ci_high": safe(inf["ci_high"] * 10.0),
    }


def fe_bundle(rows, outcome, predictor, controls, thresholds=None):
    need = [outcome, predictor] + list(controls)
    base = fe_fit(rows, outcome, predictor, controls)
    if base is None:
        return None
    sub = complete_rows(rows, need)
    # balanced: countries observed in every year available for this outcome/predictor
    avail = sorted({int(r["year"]) for r in sub})
    by = defaultdict(set)
    for r in sub:
        by[r["iso3"]].add(int(r["year"]))
    keep = {iso for iso, ws in by.items() if ws >= set(avail)}
    balanced_rows = [r for r in sub if r["iso3"] in keep]
    balanced = fe_fit(balanced_rows, outcome, predictor, controls) if len(keep) >= 8 else None
    mask = extreme_mask(sub, need, thresholds)
    sub2 = [r for r, m in zip(sub, mask) if not m]
    excl = fe_fit(sub2, outcome, predictor, controls) if len(sub2) >= 30 else None
    biv = fe_fit(rows, outcome, predictor, [])
    return {"outcome": outcome, "predictor": predictor,
            "n": base["n"], "n_countries": base["n_countries"], "years": base["years"],
            "main": base, "bivariate": biv, "balanced": balanced,
            "excl_extreme": excl,
            "extreme_info": {"n_base": len(sub), "n_excluded": int(mask.sum()),
                             "n_after": len(sub2),
                             "flagged_iso3": [r["iso3"] for r, m in zip(sub, mask) if m],
                             "max_abs_z": extreme_z_info(sub, need, mask)["max_abs_z"]},
            "balanced_countries": int(len(keep))}


def panel_models(panel):
    rows = [r for r in panel if int(r["year"]) in PANEL_YEARS]
    models = []
    for o in PANEL_OUTCOMES:
        for p in PANEL_PREDICTORS:
            m = fe_bundle(rows, o, p, CONTROLS_MAIN)
            if m is not None:
                models.append(m)
    return {"years": PANEL_YEARS, "controls_main": CONTROLS_MAIN, "models": models}


def hhi_panel_models(panel):
    rows = [r for r in panel if int(r["year"]) in HHI_YEARS]
    models = []
    for o in PANEL_OUTCOMES:
        m = fe_bundle(rows, o, "export_hhi", CONTROLS_MAIN)
        if m is not None:
            models.append(m)
    return {"years": HHI_YEARS, "controls_main": CONTROLS_MAIN, "models": models}


# ------------------------------------------------------------------ nonlinear
def quad_fit(rows, outcome, predictor, controls):
    need = [outcome, predictor] + list(controls)
    sub = complete_rows(rows, need)
    if len(sub) < 30:
        return None
    y = col(sub, outcome)
    x = col(sub, predictor)
    mu = float(np.mean(x))
    sd = float(np.std(x, ddof=1))
    if sd <= 0:
        return None
    z = (x - mu) / sd
    X = np.column_stack([z, z ** 2] + [col(sub, c) for c in controls])
    fit = ols(y, add_constant(X))
    cov = fit["cov_hc1"]
    df = fit["df"]
    b1, b2 = float(fit["beta"][1]), float(fit["beta"][2])
    inf1 = coef_inference(b1, float(np.sqrt(cov[1, 1])), df)
    inf2 = coef_inference(b2, float(np.sqrt(cov[2, 2])), df)
    out = {"n": int(len(sub)), "df": int(df), "mean_x": safe(mu), "sd_x": safe(sd),
           "b_linear": inf1, "b_quad": inf2, "r2": safe(fit["r2"]),
           "x_min": safe(np.min(x)), "x_max": safe(np.max(x))}
    if abs(b2) > 1e-12:
        z_tp = -b1 / (2.0 * b2)
        tp = mu + sd * z_tp
        # d tp / d b1 = -sd/(2 b2); d tp / d b2 = sd * b1 / (2 b2^2)
        grad = np.array([-sd / (2.0 * b2), sd * b1 / (2.0 * b2 ** 2)])
        cov2 = cov[1:3, 1:3]
        var = float(grad @ cov2 @ grad)
        se = float(np.sqrt(max(var, 0.0)))
        inf_tp = coef_inference(tp, se, df)
        out["turning_point_z"] = safe(z_tp)
        out["turning_point"] = inf_tp
        out["turning_point_in_range"] = bool(np.min(x) <= tp <= np.max(x))
    else:
        out["turning_point_z"] = None
        out["turning_point"] = None
        out["turning_point_in_range"] = None
    # slopes in outcome units per original predictor unit at observed min/max: (b1 + 2 b2 z)/sd
    for label, xv in (("min", float(np.min(x))), ("max", float(np.max(x)))):
        zv = (xv - mu) / sd
        c = np.array([1.0, 2.0 * zv]) / sd
        out[f"slope_at_{label}"] = linear_combination_ci(c, fit["beta"][1:3], cov[1:3, 1:3], df)
    deriv = (b1 + 2.0 * b2 * z) / sd
    out["share_x_derivative_positive"] = safe(float(np.mean(deriv > 0)))
    xg = np.linspace(float(np.min(x)), float(np.max(x)), 41)
    zg = (xg - mu) / sd
    Cmean = np.array([float(np.mean(col(sub, c))) for c in controls])
    yg = (float(fit["beta"][0]) + b1 * zg + b2 * zg ** 2
          + float(np.dot(fit["beta"][3:], Cmean)))
    out["grid_x"] = [safe(float(v)) for v in xg]
    out["grid_y"] = [safe(float(v)) for v in yg]
    return out


def hinge_fit(rows, outcome, predictor, controls, knot=None):
    need = [outcome, predictor] + list(controls)
    sub = complete_rows(rows, need)
    if len(sub) < 30:
        return None
    y = col(sub, outcome)
    x = col(sub, predictor)
    k = float(np.median(x)) if knot is None else float(knot)
    X = np.column_stack([x - k, np.maximum(x - k, 0.0)] + [col(sub, c) for c in controls])
    fit = ols(y, add_constant(X))
    cov = fit["cov_hc1"]
    df = fit["df"]
    b1, b2 = float(fit["beta"][1]), float(fit["beta"][2])
    inf_below = coef_inference(b1, float(np.sqrt(cov[1, 1])), df)
    inf_change = coef_inference(b2, float(np.sqrt(cov[2, 2])), df)
    inf_above = linear_combination_ci(np.array([1.0, 1.0]), fit["beta"][1:3], cov[1:3, 1:3], df)
    xg = np.linspace(float(np.min(x)), float(np.max(x)), 41)
    Cmean = np.array([float(np.mean(col(sub, c))) for c in controls])
    yg = (float(fit["beta"][0]) + b1 * (xg - k) + b2 * np.maximum(xg - k, 0.0)
          + float(np.dot(fit["beta"][3:], Cmean)))
    return {"n": int(len(sub)), "df": int(df), "knot": safe(k),
            "knot_median": safe(float(np.median(x))),
            "knot_q75": safe(float(np.quantile(x, 0.75))),
            "slope_below": inf_below, "slope_change": inf_change,
            "slope_above": inf_above, "r2": safe(fit["r2"]),
            "x_min": safe(np.min(x)), "x_max": safe(np.max(x)),
            "grid_x": [safe(float(v)) for v in xg],
            "grid_y": [safe(float(v)) for v in yg]}


def quartile_means(rows, outcome, predictor):
    need = [outcome, predictor]
    sub = complete_rows(rows, need)
    if len(sub) < 16:
        return []
    x = col(sub, predictor)
    cuts = [float(np.quantile(x, q)) for q in (0.25, 0.5, 0.75)]
    edges = [-np.inf] + cuts + [np.inf]
    out = []
    for i in range(4):
        lo, hi = edges[i], edges[i + 1]
        mask = (x > lo) & (x <= hi)
        rowsq = [r for r, m in zip(sub, mask) if m]
        if not rowsq:
            out.append({"quartile": i + 1, "n": 0, "x_mean": None, "y_mean": None})
            continue
        out.append({"quartile": i + 1, "n": len(rowsq),
                    "x_mean": safe(float(np.mean(col(rowsq, predictor)))),
                    "y_mean": safe(float(np.mean(col(rowsq, outcome))))})
    return out


def nonlinear_models(panel):
    pairs = []
    for year, o, p in NL_PAIRS:
        rows = [r for r in panel if int(r["year"]) == year]
        rec = {"year": year, "outcome": o, "predictor": p,
               "quadratic": quad_fit(rows, o, p, CONTROLS_MAIN),
               "hinge": hinge_fit(rows, o, p, CONTROLS_MAIN),
               "quartile_means": quartile_means(rows, o, p)}
        if rec["quadratic"] is None or rec["hinge"] is None:
            continue
        pairs.append(rec)
    return {"years": sorted({y for y, _, _ in NL_PAIRS}),
            "controls_main": CONTROLS_MAIN, "pairs": pairs}


# ------------------------------------------------------------------ food vs fuel
def food_vs_fuel(panel):
    out = {"years": SHOCK_YEARS, "outcomes": XS_OUTCOMES, "models": []}
    for year in SHOCK_YEARS:
        rows = [r for r in panel if int(r["year"]) == year]
        for o in XS_OUTCOMES:
            need = [o, "food_imports", "fuel_imports"] + CONTROLS_MAIN
            sub = complete_rows(rows, need)
            if len(sub) < 20:
                continue
            y = col(sub, o)
            ys, mu_y, sd_y = standardize(y)
            vars_ = ["food_imports", "fuel_imports"] + CONTROLS_MAIN
            Xraw = np.column_stack([col(sub, c) for c in vars_])
            Xs = np.zeros_like(Xraw)
            for j in range(Xraw.shape[1]):
                Xs[:, j], _, _ = standardize(Xraw[:, j])
            fit = ols(ys, add_constant(Xs))
            cov = fit["cov_hc1"]
            df = fit["df"]
            inf_food = coef_inference(float(fit["beta"][1]), float(np.sqrt(cov[1, 1])), df)
            inf_fuel = coef_inference(float(fit["beta"][2]), float(np.sqrt(cov[2, 2])), df)
            c_diff = np.zeros(fit["beta"].shape[0])
            c_diff[1], c_diff[2] = 1.0, -1.0
            diff = linear_combination_ci(c_diff, fit["beta"], cov, df)
            food_only = ols_std(sub, o, "food_imports", CONTROLS_MAIN)
            fuel_only = ols_std(sub, o, "fuel_imports", CONTROLS_MAIN)
            out["models"].append({
                "year": year, "outcome": o, "n": int(len(sub)), "df": int(df),
                "food": inf_food, "fuel": inf_fuel,
                "difference_food_minus_fuel": diff,
                "food_only_adjusted": food_only, "fuel_only_adjusted": fuel_only,
                "r2": safe(fit["r2"]),
            })
    out["n_max"] = max((m["n"] for m in out["models"]), default=0)
    return out


# ------------------------------------------------------------------ typology
def typology_section(panel):
    rows = [r for r in panel if int(r["year"]) == REF_YEAR]
    need = ["food_imports", "fuel_imports"]
    sub = complete_rows(rows, need)
    if len(sub) < 20:
        return {}
    food = col(sub, "food_imports")
    fuel = col(sub, "fuel_imports")
    tf = float(np.quantile(food, 0.75))
    tu = float(np.quantile(fuel, 0.75))
    groups = {"both": [], "food_only": [], "fuel_only": [], "neither": []}
    for r, f, u in zip(sub, food, fuel):
        hf, hu = f >= tf, u >= tu
        key = "both" if hf and hu else ("food_only" if hf else ("fuel_only" if hu else "neither"))
        groups[key].append(r)
    out_groups = []
    for key in ("both", "food_only", "fuel_only", "neither"):
        rs = groups[key]
        rec = {"group": key, "n": len(rs),
               "inflation": summarize_vec(col(rs, "inflation")),
               "gdp_growth": summarize_vec(col(rs, "gdp_growth")),
               "food_imports": summarize_vec(col(rs, "food_imports")),
               "fuel_imports": summarize_vec(col(rs, "fuel_imports")),
               "export_hhi": summarize_vec(col(rs, "export_hhi")),
               "share_high_income": safe(np.mean([r["income_group"] == "High income" for r in rs]))
               if rs else None}
        out_groups.append(rec)
    # composite top-quartile ("vulnerable") definition used by the decomposition
    comp = np.array([f + u for f, u in zip(food, fuel)], dtype=float)
    t_comp = float(np.quantile(comp, 0.75))
    out = {
        "year": REF_YEAR, "n": len(sub),
        "thresholds": {"food_imports_p75": safe(tf), "fuel_imports_p75": safe(tu),
                       "food_fuel_imports_p75": safe(t_comp)},
        "wording": "High food = food import share at or above the sample 75th percentile; "
                   "high fuel = fuel import share at or above its sample 75th percentile.",
        "groups": out_groups,
    }
    # comparison of means (both high vs neither) with difference summaries
    def grp_mean(key, var):
        rs = groups[key]
        v = col(rs, var)
        v = v[np.isfinite(v)]
        return float(np.mean(v)) if len(v) else None
    out["contrast_both_minus_neither"] = {
        "inflation": safe(grp_mean("both", "inflation") - grp_mean("neither", "inflation"))
        if grp_mean("both", "inflation") is not None and grp_mean("neither", "inflation") is not None else None,
        "gdp_growth": safe(grp_mean("both", "gdp_growth") - grp_mean("neither", "gdp_growth"))
        if grp_mean("both", "gdp_growth") is not None and grp_mean("neither", "gdp_growth") is not None else None,
    }
    return out


# ------------------------------------------------------------------ coverage / blind spots
def coverage_section(xs, ec, lag, hhi_rows, panel, inventory):
    out = {}
    pop24 = {r["iso3"]: fnum(r.get("pop_2024")) or 0.0 for r in ec}
    total_pop = sum(pop24.values())
    # series lag summary
    by_series = []
    for s in sorted({r["series"] for r in lag}):
        rs = [r for r in lag if r["series"] == s]
        st_counts = defaultdict(int)
        lags = []
        for r in rs:
            st_counts[r["status"]] += 1
            if int(r["lag_years"]) >= 0:
                lags.append(int(r["lag_years"]))
        cur_pop = sum(pop24.get(r["iso3"], 0.0) for r in rs if r["status"] == "current")
        by_series.append({
            "series": s, "n_economies": len(rs), "counts": dict(sorted(st_counts.items())),
            "share_current": safe(st_counts.get("current", 0) / len(rs)) if rs else None,
            "share_lag1_2": safe(st_counts.get("lag1_2", 0) / len(rs)) if rs else None,
            "share_stale_gt2": safe(st_counts.get("stale_gt2", 0) / len(rs)) if rs else None,
            "share_never": safe(st_counts.get("never", 0) / len(rs)) if rs else None,
            "share_stale_or_never": safe((st_counts.get("stale_gt2", 0) + st_counts.get("never", 0))
                                         / len(rs)) if rs else None,
            "pop_share_current": safe(cur_pop / total_pop) if total_pop > 0 else None,
            "median_lag_observed": safe(float(np.median(lags))) if lags else None,
            "max_lag": max(lags) if lags else None,
        })
    out["series_lag"] = by_series
    # core series by income group and region
    core = ["WDI:NE.TRD.GNFS.ZS", "WDI:TG.VAL.TOTL.GD.ZS", "WDI:TM.VAL.FOOD.ZS.UN",
            "WDI:TM.VAL.FUEL.ZS.UN", "WDI:TX.VAL.MANF.ZS.UN", "COMTRADE:export_hhi"]
    by_inc = []
    for s in core:
        for g in sorted({r["income_group"] for r in lag}):
            rs = [r for r in lag if r["series"] == s and r["income_group"] == g]
            if not rs:
                continue
            c = defaultdict(int)
            for r in rs:
                c[r["status"]] += 1
            pop_g = sum(pop24.get(r["iso3"], 0.0) for r in rs)
            cur_pop = sum(pop24.get(r["iso3"], 0.0) for r in rs if r["status"] == "current")
            by_inc.append({
                "series": s, "income_group": g, "n": len(rs),
                "counts": dict(sorted(c.items())),
                "share_current": safe(c.get("current", 0) / len(rs)),
                "share_stale_or_never": safe((c.get("stale_gt2", 0) + c.get("never", 0)) / len(rs)),
                "n_never": c.get("never", 0),
                "pop_share_current": safe(cur_pop / pop_g) if pop_g > 0 else None,
            })
    out["series_lag_by_income"] = by_inc
    by_reg = []
    for s in ["WDI:NE.TRD.GNFS.ZS", "WDI:TM.VAL.FOOD.ZS.UN", "COMTRADE:export_hhi"]:
        for g in sorted({r["region"] for r in lag}):
            rs = [r for r in lag if r["series"] == s and r["region"] == g]
            if not rs:
                continue
            c = defaultdict(int)
            for r in rs:
                c[r["status"]] += 1
            by_reg.append({"series": s, "region": g, "n": len(rs),
                           "counts": dict(sorted(c.items())),
                           "share_current": safe(c.get("current", 0) / len(rs)),
                           "share_stale_or_never": safe((c.get("stale_gt2", 0) + c.get("never", 0))
                                                        / len(rs))})
    out["series_lag_by_region"] = by_reg

    # Comtrade HHI coverage
    hhi_by_year = defaultdict(int)
    for r in hhi_rows:
        hhi_by_year[str(int(r["year"]))] += 1
    hhi_2022 = {r["iso3"] for r in hhi_rows if int(r["year"]) == REF_YEAR}
    hhi_2008 = {r["iso3"] for r in hhi_rows if int(r["year"]) == 2008}
    hhi_2019 = {r["iso3"] for r in hhi_rows if int(r["year"]) == 2019}
    pop_hhi = sum(pop24.get(i, 0.0) for i in hhi_2022)
    hhi_cov = {
        "counts_by_year": dict(sorted(hhi_by_year.items())),
        "n_2022": len(hhi_2022), "share_2022": safe(len(hhi_2022) / len(ec)) if ec else None,
        "pop_share_2022": safe(pop_hhi / total_pop) if total_pop > 0 else None,
        "n_2008": len(hhi_2008), "n_2019": len(hhi_2019),
        "n_any": len(hhi_2008 | hhi_2019 | hhi_2022),
        "by_income": [], "by_region": [],
    }
    for g in sorted({r["income_group"] for r in ec}):
        rs = [r for r in ec if r["income_group"] == g]
        n22 = sum(1 for r in rs if r["iso3"] in hhi_2022)
        n08 = sum(1 for r in rs if r["iso3"] in hhi_2008)
        n19 = sum(1 for r in rs if r["iso3"] in hhi_2019)
        pop_g = sum(pop24.get(r["iso3"], 0.0) for r in rs)
        pop_h = sum(pop24.get(r["iso3"], 0.0) for r in rs if r["iso3"] in hhi_2022)
        hhi_cov["by_income"].append({
            "income_group": g, "n": len(rs), "n_2022": n22, "share_2022": safe(n22 / len(rs)),
            "n_2008": n08, "n_2019": n19,
            "pop_share_2022": safe(pop_h / pop_g) if pop_g > 0 else None,
        })
    for g in sorted({r["region"] for r in ec}):
        rs = [r for r in ec if r["region"] == g]
        n22 = sum(1 for r in rs if r["iso3"] in hhi_2022)
        hhi_cov["by_region"].append({
            "region": g, "n": len(rs), "n_2022": n22,
            "share_2022": safe(n22 / len(rs)),
        })
    out["hhi_coverage"] = hhi_cov

    # world levels 2022 and by income / region
    def level_block(rows):
        return {v: summarize_vec(col(rows, v)) for v in DESC_VARS}

    out["world_2022"] = level_block(xs)
    out["world_2022"]["pop_weighted"] = {}
    for v in ["inflation", "gdp_growth", "food_imports", "fuel_imports", "trade_openness",
              "export_hhi", "primary_export_share"]:
        rr = complete_rows(xs, [v, "pop_total"])
        out["world_2022"]["pop_weighted"][v] = safe(weighted_mean(col(rr, v), col(rr, "pop_total")))

    out["by_income_2022"] = []
    for g in sorted({r["income_group"] for r in xs}):
        rs = [r for r in xs if r["income_group"] == g]
        rec = {"income_group": g, "n": len(rs)}
        for v in ["inflation", "gdp_growth", "food_imports", "fuel_imports", "trade_openness",
                  "primary_export_share", "export_hhi"]:
            rec[v] = summarize_vec(col(rs, v))
        out["by_income_2022"].append(rec)
    out["by_region_2022"] = []
    for g in sorted({r["region"] for r in xs}):
        rs = [r for r in xs if r["region"] == g]
        rec = {"region": g, "n": len(rs)}
        for v in ["inflation", "gdp_growth", "food_imports", "fuel_imports", "trade_openness",
                  "export_hhi"]:
            rec[v] = summarize_vec(col(rs, v))
        out["by_region_2022"].append(rec)

    # blind spot summary
    sl = {x["series"]: x for x in by_series}
    core_complete = sum(1 for r in ec if r["has_core_complete_2022"])
    cc_inc = {}
    for g in sorted({r["income_group"] for r in ec}):
        rs = [r for r in ec if r["income_group"] == g]
        cc_inc[g] = {"n": len(rs),
                     "n_complete": sum(1 for r in rs if r["has_core_complete_2022"]),
                     "share": safe(sum(1 for r in rs if r["has_core_complete_2022"]) / len(rs))}
    out["blind_spot_summary"] = {
        "n_economies": len(ec),
        "trade_current_n": sl["WDI:NE.TRD.GNFS.ZS"]["counts"].get("current", 0),
        "trade_current_share": sl["WDI:NE.TRD.GNFS.ZS"]["share_current"],
        "trade_stale_or_never_n": (sl["WDI:NE.TRD.GNFS.ZS"]["counts"].get("stale_gt2", 0)
                                   + sl["WDI:NE.TRD.GNFS.ZS"]["counts"].get("never", 0)),
        "trade_stale_or_never_share": sl["WDI:NE.TRD.GNFS.ZS"]["share_stale_or_never"],
        "food_current_n": sl["WDI:TM.VAL.FOOD.ZS.UN"]["counts"].get("current", 0),
        "food_current_share": sl["WDI:TM.VAL.FOOD.ZS.UN"]["share_current"],
        "food_stale_or_never_n": (sl["WDI:TM.VAL.FOOD.ZS.UN"]["counts"].get("stale_gt2", 0)
                                  + sl["WDI:TM.VAL.FOOD.ZS.UN"]["counts"].get("never", 0)),
        "food_stale_or_never_share": sl["WDI:TM.VAL.FOOD.ZS.UN"]["share_stale_or_never"],
        "fuel_current_n": sl["WDI:TM.VAL.FUEL.ZS.UN"]["counts"].get("current", 0),
        "fuel_current_share": sl["WDI:TM.VAL.FUEL.ZS.UN"]["share_current"],
        "fuel_stale_or_never_n": (sl["WDI:TM.VAL.FUEL.ZS.UN"]["counts"].get("stale_gt2", 0)
                                  + sl["WDI:TM.VAL.FUEL.ZS.UN"]["counts"].get("never", 0)),
        "fuel_stale_or_never_share": sl["WDI:TM.VAL.FUEL.ZS.UN"]["share_stale_or_never"],
        "hhi_2022_n": len(hhi_2022), "hhi_2022_share": safe(len(hhi_2022) / len(ec)),
        "hhi_2022_pop_share": safe(pop_hhi / total_pop) if total_pop > 0 else None,
        "hhi_stale_or_never_n": (sl["COMTRADE:export_hhi"]["counts"].get("stale_gt2", 0)
                                 + sl["COMTRADE:export_hhi"]["counts"].get("never", 0)),
        "core_complete_n": core_complete,
        "core_complete_share": safe(core_complete / len(ec)) if ec else None,
        "core_complete_by_income": cc_inc,
        "inflation_2022_n": int(np.isfinite(col(xs, "inflation")).sum()),
        "growth_2022_n": int(np.isfinite(col(xs, "gdp_growth")).sum()),
    }

    # computed rankings for superlative prose (L-226)
    rank = {}
    # income group with largest share of stale-or-never food import data
    food_inc = {r["income_group"]: r for r in by_inc if r["series"] == "WDI:TM.VAL.FOOD.ZS.UN"}
    top_food = max(food_inc.items(), key=lambda kv: kv[1]["share_stale_or_never"])
    rank["food_stale_top_income"] = {"group": top_food[0],
                                     "share": top_food[1]["share_stale_or_never"]}
    hhi_inc = {r["income_group"]: r for r in hhi_cov["by_income"]}
    low_hhi = min(hhi_inc.items(), key=lambda kv: kv[1]["share_2022"])
    rank["hhi_lowest_income"] = {"group": low_hhi[0], "share": low_hhi[1]["share_2022"]}
    inc22 = {r["income_group"]: r for r in out["by_income_2022"]}
    hi_food = max(inc22.items(), key=lambda kv: kv[1]["food_imports"].get("median", -1))
    rank["food_median_top_income"] = {"group": hi_food[0],
                                      "value": hi_food[1]["food_imports"].get("median")}
    hi_fuel = max(inc22.items(), key=lambda kv: kv[1]["fuel_imports"].get("median", -1))
    rank["fuel_median_top_income"] = {"group": hi_fuel[0],
                                      "value": hi_fuel[1]["fuel_imports"].get("median")}
    hi_hhi = max(inc22.items(), key=lambda kv: kv[1]["export_hhi"].get("median", -1))
    rank["hhi_median_top_income"] = {"group": hi_hhi[0],
                                     "value": hi_hhi[1]["export_hhi"].get("median")}
    hi_infl = max(inc22.items(), key=lambda kv: kv[1]["inflation"].get("median", -1))
    rank["inflation_median_top_income"] = {"group": hi_infl[0],
                                           "value": hi_infl[1]["inflation"].get("median")}
    lo_infl = min(inc22.items(), key=lambda kv: kv[1]["inflation"].get("median", 1e9))
    rank["inflation_median_low_income"] = {"group": lo_infl[0],
                                           "value": lo_infl[1]["inflation"].get("median")}
    out["rankings"] = rank

    # zero-value cells kept (L-224 evidence)
    zeros = []
    for r in panel:
        for c in ("food_imports", "fuel_imports", "food_exports", "fuel_exports",
                  "manuf_exports", "trade_openness"):
            v = fnum(r.get(c))
            if v is not None and v == 0.0:
                zeros.append({"iso3": r["iso3"], "year": int(r["year"]), "variable": c, "value": 0.0})
    out["zero_value_cells"] = {"n": len(zeros), "examples": zeros[:12]}
    out["bounds_removed"] = inventory.get("rules", {}).get("R1_wdi_bounds", {}).get(
        "records_set_missing", {})
    return out


def descriptives_section(panel):
    xs = [r for r in panel if int(r["year"]) == REF_YEAR]
    pn = [r for r in panel if int(r["year"]) in PANEL_YEARS]
    return {"cross_section_2022": {v: summarize_vec(col(xs, v)) for v in DESC_VARS},
            "panel_2000_2023": {v: summarize_vec(col(pn, v)) for v in
                                ["inflation", "gdp_growth", "food_imports", "fuel_imports",
                                 "trade_openness", "primary_export_share", "export_hhi",
                                 "log_gdp_pc", "xr_depr", "current_account", "reserves_months",
                                 "investment", "gov_expense"]}}


# ------------------------------------------------------------------ decomposition
def oaxaca(rows, outcome, group_col, high_values, low_values, covariates):
    need = [outcome] + list(covariates)
    high = complete_rows([r for r in rows if r.get(group_col) in high_values], need)
    low = complete_rows([r for r in rows if r.get(group_col) in low_values], need)
    sub = high + low
    if len(high) < 8 or len(low) < 8 or len(sub) < 20:
        return None
    y = col(sub, outcome)
    Xc = np.column_stack([col(sub, c) for c in covariates])
    fit = ols(y, add_constant(Xc))
    cov = fit["cov_hc1"]
    df = fit["df"]
    beta = fit["beta"][1:]
    mh = np.array([float(np.mean(col(high, c))) for c in covariates])
    ml = np.array([float(np.mean(col(low, c))) for c in covariates])
    dx = mh - ml
    yh, yl = float(np.mean(col(high, outcome))), float(np.mean(col(low, outcome)))
    gap = yh - yl
    contrib = beta * dx
    explained = float(np.sum(contrib))
    unexplained = gap - explained
    cov_b = cov[1:, 1:]
    se_expl = float(np.sqrt(max(dx @ cov_b @ dx, 0.0)))
    inf_expl = coef_inference(explained, se_expl, df)
    inf_un = coef_inference(unexplained, se_expl, df)
    comps = []
    for j, c in enumerate(covariates):
        se = float(np.sqrt(dx[j] ** 2 * cov[j + 1, j + 1]))
        comps.append({"variable": c, "mean_high": safe(mh[j]), "mean_low": safe(ml[j]),
                      "diff": safe(dx[j]), "beta": safe(beta[j]),
                      "contribution": safe(contrib[j]), "se": safe(se),
                      "share_of_gap": safe(contrib[j] / gap) if gap != 0 else None})
    return {"outcome": outcome, "group_col": group_col,
            "high_values": list(high_values), "low_values": list(low_values),
            "n_high": len(high), "n_low": len(low), "n": len(sub), "df": int(df),
            "mean_high": safe(yh), "mean_low": safe(yl), "gap": safe(gap),
            "explained": inf_expl, "unexplained": inf_un,
            "share_explained": safe(explained / gap) if gap != 0 else None,
            "components": comps, "r2": safe(fit["r2"]), "controls": list(covariates)}


def decomposition_section(panel):
    xs = [r for r in panel if int(r["year"]) == REF_YEAR]
    # Add the composite and a vulnerable flag to cross-section rows
    comp_rows = complete_rows(xs, ["food_imports", "fuel_imports"])
    comps = np.array([r["food_imports"] + r["fuel_imports"] for r in comp_rows], dtype=float)
    t_comp = float(np.quantile(comps, 0.75)) if len(comps) else None
    vuln = set()
    if t_comp is not None:
        for r in comp_rows:
            if (r["food_imports"] + r["fuel_imports"]) >= t_comp:
                vuln.add(r["iso3"])
    ctrl_covs = ["food_imports", "fuel_imports", "log_gdp_pc", "xr_depr",
                 "current_account", "reserves_months", "investment"]
    rows_v = [dict(r, vuln_group=("vulnerable" if r["iso3"] in vuln else "other"))
              for r in comp_rows]
    out = {
        "vulnerable_definition": "Top quartile of food_imports + fuel_imports in the 2022 "
                                 "cross-section where both components exist.",
        "vulnerable_threshold": safe(t_comp),
        "vulnerable_n": len(vuln),
        "vulnerable_inflation": oaxaca(rows_v, "inflation", "vuln_group", ["vulnerable"],
                                       ["other"], ctrl_covs),
        "vulnerable_growth": oaxaca(rows_v, "gdp_growth", "vuln_group", ["vulnerable"],
                                    ["other"], ctrl_covs),
        "income_inflation": oaxaca(xs, "inflation", "income_group", ["High income"],
                                   ["Low income", "Lower middle income"], ctrl_covs),
        "income_growth": oaxaca(xs, "gdp_growth", "income_group", ["High income"],
                                ["Low income", "Lower middle income"], ctrl_covs),
    }
    out["income_definition"] = "High income versus low-income plus lower-middle-income " \
                               "economies (2022 World Bank classification)."
    return out


# ------------------------------------------------------------------ main
def main() -> int:
    panel = read_rows("panel.csv")
    xs = read_rows("cross_section.csv")
    ec = read_rows("economy_coverage.csv")
    lag = read_rows("coverage_lag.csv")
    hhi_rows = read_rows("hhi.csv")
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    n_inv = _norm_thresholds(inventory.get("extreme_thresholds", {}))
    if n_inv != EXTREME_THRESHOLDS:
        raise RuntimeError("analysis EXTREME_THRESHOLDS differ from data_inventory.json")

    cov = coverage_section(xs, ec, lag, hhi_rows, panel, inventory)
    typ = typology_section(panel)
    results = {
        "meta": {
            "study": "S32 global-trade-concentration-shocks",
            "reference_year": REF_YEAR,
            "lag_reference_year": LAG_REF_YEAR,
            "shock_years": SHOCK_YEARS,
            "hhi_years": HHI_YEARS,
            "panel_years": PANEL_YEARS,
            "economies": len(ec),
            "cross_section_rows": len(xs),
            "panel_rows": len(panel),
            "hhi_rows": len(hhi_rows),
            "coverage_lag_rows": len(lag),
            "raw_files": inventory["raw_files"],
            "raw_bytes": inventory["raw_bytes"],
        },
        "coverage": cov,
        "descriptives": descriptives_section(panel),
        "cross_section": cross_section_models(panel),
        "panel_fe": panel_models(panel),
        "hhi_panel": hhi_panel_models(panel),
        "nonlinear": nonlinear_models(panel),
        "food_vs_fuel": food_vs_fuel(panel),
        "typology": typ,
        "decomposition": decomposition_section(panel),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "written": str(OUT.relative_to(ROOT)), "bytes": OUT.stat().st_size,
        "cross_section_models": len(results["cross_section"]["models"]),
        "panel_models": len(results["panel_fe"]["models"]),
        "hhi_panel_models": len(results["hhi_panel"]["models"]),
        "nonlinear_pairs": len(results["nonlinear"]["pairs"]),
        "food_vs_fuel": len(results["food_vs_fuel"]["models"]),
        "decomposition": {k: (v is not None) for k, v in results["decomposition"].items()
                          if isinstance(v, dict) and k.endswith(("inflation", "growth"))},
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

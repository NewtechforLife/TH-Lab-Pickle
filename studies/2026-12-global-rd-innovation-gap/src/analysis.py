#!/usr/bin/env python3
"""Analysis for Study 33 (S33): global R&D and innovation concentration, gaps and associations.

Reads data/processed/*.csv and writes results/analysis_results.json (deterministic;
no timestamps, no RNG). All estimates are observational associations; no causal
effect is identified.

Sections of the output:
  meta, coverage (blind spots, reporting lags, levels, concentration, rankings),
  descriptives, cross_section (2022 OLS with HC1), joint_innovation,
  panel_fe (two-way FE, CR1), nonlinear (quadratic + hinge + quartile means),
  decomposition (pooled Oaxaca-Blinder and Kitagawa-Oaxaca-Blinder three-fold).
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
COVERAGE_YEARS = list(range(1995, 2025))
COV_HEADLINE = ["rd_gdp", "researchers_pm", "patents_res", "journal_articles",
                "high_tech_exports"]
XS_OUTCOMES = ["high_tech_exports", "manuf_va", "growth10"]
XS_PREDICTORS = ["rd_gdp", "researchers_pm", "patents_pm", "articles_pm"]
CONTROLS_INCOME = ["log_gdp_pc"]
CONTROLS_HUMAN = ["log_gdp_pc", "tertiary_enroll"]
CONTROLS_MAIN = ["log_gdp_pc", "tertiary_enroll", "investment", "internet_users",
                 "trade_openness"]
CONTROLS_EXTENDED = CONTROLS_MAIN + ["edu_expense"]

PANEL_OUTCOMES = ["gdp_growth", "high_tech_exports", "ip_payments_gdp", "manuf_va"]
PANEL_PREDICTORS = ["rd_gdp", "researchers_pm", "patents_pm", "articles_pm"]

NL_PAIRS = [
    (2022, "high_tech_exports", "rd_gdp"),
    (2022, "manuf_va", "rd_gdp"),
    (2022, "growth10", "rd_gdp"),
    (2022, "med_high_tech_va", "rd_gdp"),
    (2022, "high_tech_exports", "researchers_pm"),
    (2022, "manuf_va", "researchers_pm"),
    (2022, "growth10", "researchers_pm"),
]

DESC_VARS = ["rd_gdp", "researchers_pm", "technicians_pm", "patents_res", "patents_nonres",
             "journal_articles", "high_tech_exports", "ip_receipts_gdp", "ip_payments_gdp",
             "rd_usd", "researchers_n", "patents_pm", "patents_total_pm", "articles_pm",
             "med_high_tech_va", "manuf_va", "industry_va", "tertiary_enroll", "internet_users",
             "investment", "edu_expense", "trade_openness", "gdp_pc", "gdp_growth",
             "growth10", "growth20", "log_gdp_pc", "log_pop"]

CONC_VARS = ["rd_usd", "researchers_n", "patents_total", "journal_articles", "ip_receipts",
             "gdp_total"]
# display unit for the concentration total (stored as total_display = total / divisor)
CONC_DISPLAY = {"rd_usd": ("trillion", 1e12), "researchers_n": ("million", 1e6),
                "patents_total": ("thousand", 1e3), "journal_articles": ("thousand", 1e3),
                "ip_receipts": ("billion", 1e9), "gdp_total": ("trillion", 1e12)}

STR_KEYS = {"iso3", "country", "region", "income_group", "series", "variable",
            "wdi_code", "owid_slug", "worst_overlap_iso3", "worst_overlap_year"}
INT_KEYS = {"year", "n_present", "n_owid_records", "n_wdi_records", "n_overlap",
            "n_overlap_wdi_bounded_present", "n_exact", "n_within_tol", "n_rel_gt_1pct",
            "worst_overlap_year", "owid_only", "wdi_only"}

# Explicit extreme-but-valid thresholds (identical to data_inventory.json).
EXTREME_THRESHOLDS = {
    "gdp_growth": [("abs>", 30.0)],
    "growth10": [("abs>", 15.0)],
    "growth20": [("abs>", 10.0)],
    "rd_gdp": [(">", 10.0)],
    "researchers_pm": [(">", 10000.0)],
    "patents_pm": [(">", 5000.0)],
    "articles_pm": [(">", 5000.0)],
    "high_tech_exports": [(">", 80.0)],
    "ip_payments_gdp": [(">", 5.0)],
    "ip_receipts_gdp": [(">", 5.0)],
    "investment": [(">", 50.0)],
    "trade_openness": [(">", 300.0)],
    "tertiary_enroll": [(">", 120.0)],
    "manuf_va": [(">", 45.0)],
    "med_high_tech_va": [(">", 90.0)],
    "gdp_pc": [(">", 100000.0)],
    "edu_expense": [(">", 15.0)],
    "industry_va": [(">", 70.0)],
}


def _norm_thresholds(inv_th: dict) -> dict:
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
    return [r for r in rows if all(fnum(r.get(c)) is not None for c in cols)]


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


def gini(values) -> float | None:
    """Sample Gini coefficient of a non-negative vector (unweighted, sorted ascending)."""
    x = np.sort(np.asarray([v for v in values if v is not None and math.isfinite(v) and v >= 0],
                           dtype=float))
    n = len(x)
    total = float(x.sum())
    if n == 0 or total <= 0:
        return None
    idx = np.arange(1, n + 1, dtype=float)
    return float(2.0 * np.sum(idx * x) / (n * total) - (n + 1.0) / n)


def concentration(rows, var) -> dict:
    """Top-share, HHI (0-10000) and Gini of a quantity across economies with positive values."""
    rr = []
    for r in rows:
        v = fnum(r.get(var))
        if v is not None and v > 0:
            rr.append((r["iso3"], r.get("country", ""), v))
    if not rr:
        return {"n": 0}
    rr.sort(key=lambda t: (-t[2], t[0]))
    total = float(sum(t[2] for t in rr))
    shares = [t[2] / total for t in rr]
    hhi = 10000.0 * float(sum(s * s for s in shares))
    return {
        "n": len(rr), "total": total,
        "total_display": total / CONC_DISPLAY.get(var, ("unit", 1.0))[1],
        "display_unit": CONC_DISPLAY.get(var, ("unit", 1.0))[0],
        "top1_share": shares[0], "top5_share": float(sum(shares[:5])),
        "top10_share": float(sum(shares[:10])),
        "hhi": hhi, "gini": gini([t[2] for t in rr]),
        "top5": [{"iso3": t[0], "country": t[1], "share": shares[i]} for i, t in enumerate(rr[:5])],
        "top10": [{"iso3": t[0], "country": t[1], "share": shares[i]} for i, t in enumerate(rr[:10])],
    }


def weighted_coverage(rows, var, weight) -> dict:
    """Share of total `weight` carried by economies with a non-missing `var`."""
    tot = sum(fnum(r.get(weight)) for r in rows if fnum(r.get(weight)) is not None)
    have = sum(fnum(r.get(weight)) for r in rows
               if fnum(r.get(weight)) is not None and fnum(r.get(var)) is not None)
    n_have = sum(1 for r in rows if fnum(r.get(var)) is not None)
    return {"n": n_have, "share": (have / tot) if tot > 0 else None}


def extreme_mask(sub, cols, thresholds=None):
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
    """OLS on z-scored y and all regressors; HC1 inference; raw scale stored too."""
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


def cross_section_models(xs):
    out = {"year": REF_YEAR, "outcomes": XS_OUTCOMES, "predictors": XS_PREDICTORS,
           "controls_income": CONTROLS_INCOME, "controls_human": CONTROLS_HUMAN,
           "controls_main": CONTROLS_MAIN, "controls_extended": CONTROLS_EXTENDED,
           "models": []}
    for o in XS_OUTCOMES:
        for p in XS_PREDICTORS:
            row = {"year": REF_YEAR, "outcome": o, "predictor": p,
                   "n_outcome": int(np.isfinite(col(xs, o)).sum()),
                   "n_predictor": int(np.isfinite(col(xs, p)).sum())}
            row["bivariate"] = ols_std(xs, o, p, [])
            row["income"] = ols_std(xs, o, p, CONTROLS_INCOME)
            row["human"] = ols_std(xs, o, p, CONTROLS_HUMAN)
            row["main"] = ols_std(xs, o, p, CONTROLS_MAIN)
            excl, info = ols_fit_std_with_extreme(xs, o, p, CONTROLS_MAIN)
            row["main_excl_extreme"] = excl
            row["extreme_info"] = info
            row["extended"] = ols_std(xs, o, p, CONTROLS_EXTENDED)
            out["models"].append(row)
    return out


def joint_innovation_model(xs):
    """All four innovation predictors (z-scored) and main controls in one same-sample OLS."""
    out = {"year": REF_YEAR, "outcomes": XS_OUTCOMES, "predictors": XS_PREDICTORS,
           "controls_main": CONTROLS_MAIN, "models": []}
    for o in XS_OUTCOMES:
        need = [o] + XS_PREDICTORS + CONTROLS_MAIN
        sub = complete_rows(xs, need)
        if len(sub) < 20:
            continue
        y = col(sub, o)
        ys, _mu_y, sd_y = standardize(y)
        vars_ = list(XS_PREDICTORS) + CONTROLS_MAIN
        Xraw = np.column_stack([col(sub, c) for c in vars_])
        Xs = np.zeros_like(Xraw)
        sds = []
        for j in range(Xraw.shape[1]):
            Xs[:, j], _mu, sd = standardize(Xraw[:, j])
            sds.append(sd)
        fit = ols(ys, add_constant(Xs))
        cov = fit["cov_hc1"]
        df = fit["df"]
        coefs = {}
        for j, name in enumerate(vars_):
            b = float(fit["beta"][j + 1])
            se = float(np.sqrt(cov[j + 1, j + 1]))
            coefs[name] = {"std": coef_inference(b, se, df),
                           "raw_scale": safe(b * sd_y / sds[j])}
        out["models"].append({"outcome": o, "n": int(len(sub)), "df": int(df),
                              "r2": safe(fit["r2"]), "adj_r2": safe(fit["adj_r2"]),
                              "coefs": coefs})
    return out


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
    return {"years": PANEL_YEARS, "outcomes": PANEL_OUTCOMES, "predictors": PANEL_PREDICTORS,
            "controls_main": CONTROLS_MAIN, "models": models}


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
        grad = np.array([-sd / (2.0 * b2), sd * b1 / (2.0 * b2 ** 2)])
        cov2 = cov[1:3, 1:3]
        var = float(grad @ cov2 @ grad)
        se = float(np.sqrt(max(var, 0.0)))
        inf_tp = coef_inference(tp, se, df)
        out["turning_point_z"] = safe(z_tp)
        out["turning_point"] = inf_tp
        # independent back-transform check: mean + sd * z_tp equals the stored estimate
        out["turning_point_backtransform"] = safe(mu + sd * z_tp)
        out["turning_point_in_range"] = bool(np.min(x) <= tp <= np.max(x))
    else:
        out["turning_point_z"] = None
        out["turning_point"] = None
        out["turning_point_backtransform"] = None
        out["turning_point_in_range"] = None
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
            "knot_q25": safe(float(np.quantile(x, 0.25))),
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
                    "y_mean": safe(float(np.mean(col(rowsq, outcome)))),
                    "x_min": safe(float(np.min(col(rowsq, predictor)))),
                    "x_max": safe(float(np.max(col(rowsq, predictor))))})
    return out


def nonlinear_models(xs):
    pairs = []
    for year, o, p in NL_PAIRS:
        rows = [r for r in xs if int(r["year"]) == year]
        rec = {"year": year, "outcome": o, "predictor": p,
               "quadratic": quad_fit(rows, o, p, CONTROLS_MAIN),
               "hinge": hinge_fit(rows, o, p, CONTROLS_MAIN),
               "quartile_means": quartile_means(rows, o, p)}
        if rec["quadratic"] is None or rec["hinge"] is None:
            continue
        x = col(complete_rows(rows, [o, p] + CONTROLS_MAIN), p)
        rec["hinge_q25"] = hinge_fit(rows, o, p, CONTROLS_MAIN,
                                     knot=float(np.quantile(x, 0.25)))
        rec["hinge_q75"] = hinge_fit(rows, o, p, CONTROLS_MAIN,
                                     knot=float(np.quantile(x, 0.75)))
        pairs.append(rec)
    return {"year": REF_YEAR, "controls_main": CONTROLS_MAIN, "pairs": pairs}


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


def oaxaca_threefold(rows, outcome, group_col, high_values, low_values, covariates):
    """Kitagawa-Oaxaca-Blinder three-fold decomposition (separate group regressions)."""
    need = [outcome] + list(covariates)
    high = complete_rows([r for r in rows if r.get(group_col) in high_values], need)
    low = complete_rows([r for r in rows if r.get(group_col) in low_values], need)
    if len(high) < 8 or len(low) < 8:
        return None
    yh = col(high, outcome)
    yl = col(low, outcome)
    Xh = np.column_stack([col(high, c) for c in covariates])
    Xl = np.column_stack([col(low, c) for c in covariates])
    fit_h = ols(yh, add_constant(Xh))
    fit_l = ols(yl, add_constant(Xl))
    bh, al_h = fit_h["beta"][1:], float(fit_h["beta"][0])
    bl, al_l = fit_l["beta"][1:], float(fit_l["beta"][0])
    mh = np.array([float(np.mean(col(high, c))) for c in covariates])
    ml = np.array([float(np.mean(col(low, c))) for c in covariates])
    dx = mh - ml
    gap = float(np.mean(yh) - np.mean(yl))
    endowment = float(dx @ bl)
    coefficient = float(ml @ (bh - bl) + (al_h - al_l))
    interaction = float(dx @ (bh - bl))
    return {"outcome": outcome, "n_high": len(high), "n_low": len(low),
            "mean_high": safe(float(np.mean(yh))), "mean_low": safe(float(np.mean(yl))),
            "gap": safe(gap),
            "endowment": safe(endowment), "coefficient": safe(coefficient),
            "interaction": safe(interaction),
            "endowment_share": safe(endowment / gap) if gap != 0 else None,
            "coefficient_share": safe(coefficient / gap) if gap != 0 else None,
            "interaction_share": safe(interaction / gap) if gap != 0 else None,
            "sum_minus_gap": safe(endowment + coefficient + interaction - gap),
            "controls": list(covariates)}


def decomposition_section(xs):
    rd_rows = complete_rows(xs, ["rd_gdp"])
    vals = sorted(fnum(r["rd_gdp"]) for r in rd_rows if fnum(r["rd_gdp"]) is not None)
    q75 = float(np.quantile(vals, 0.75)) if vals else None
    med = float(np.median(vals)) if vals else None
    if q75 is None:
        return {}
    leader = {r["iso3"] for r in rd_rows if fnum(r["rd_gdp"]) >= q75}
    laggard = {r["iso3"] for r in rd_rows if fnum(r["rd_gdp"]) <= med}
    rows_l = []
    for r in xs:
        grp = "leader" if r["iso3"] in leader else ("laggard" if r["iso3"] in laggard else "middle")
        rows_l.append(dict(r, rd_group=grp))
    covs = list(CONTROLS_MAIN)
    out = {
        "leader_definition": "Top quartile of R&D expenditure (% of GDP) in the 2022 "
                             "cross-section among economies with a bounded rd_gdp value.",
        "laggard_definition": "Bottom half (at or below the sample median) of rd_gdp.",
        "leader_threshold": safe(q75), "laggard_threshold": safe(med),
        "n_leader": len(leader), "n_laggard": len(laggard),
        "controls": covs,
        "leader_laggard": {},
        "income_gap": {},
    }
    for o in ["high_tech_exports", "manuf_va", "growth10"]:
        out["leader_laggard"][o] = {
            "oaxaca": oaxaca(rows_l, o, "rd_group", ["leader"], ["laggard"], covs),
            "threefold": oaxaca_threefold(rows_l, o, "rd_group", ["leader"], ["laggard"], covs),
        }
    for o in ["high_tech_exports", "growth10"]:
        out["income_gap"][o] = {
            "oaxaca": oaxaca(xs, o, "income_group", ["High income"],
                             ["Low income", "Lower middle income"], covs),
            "threefold": oaxaca_threefold(xs, o, "income_group", ["High income"],
                                          ["Low income", "Lower middle income"], covs),
        }
    out["income_definition"] = ("High income versus low-income plus lower-middle-income "
                                "economies (2022 World Bank classification).")
    return out


# ------------------------------------------------------------------ coverage / blind spots
def coverage_section(xs, ec, lag, cov_year, owid_rows, panel, inventory):
    out = {}
    pop24 = {r["iso3"]: (fnum(r.get("pop_2024")) if fnum(r.get("pop_2024")) is not None else 0.0)
             for r in ec}
    total_pop = sum(pop24.values())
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

    core = ["WDI:GB.XPD.RSDV.GD.ZS", "WDI:SP.POP.SCIE.RD.P6", "WDI:IP.PAT.RESD",
            "WDI:IP.JRN.ARTC.SC", "WDI:TX.VAL.TECH.MF.ZS", "WDI:NV.IND.MANF.ZS"]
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
    for s in ["WDI:GB.XPD.RSDV.GD.ZS", "WDI:SP.POP.SCIE.RD.P6", "WDI:IP.JRN.ARTC.SC"]:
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

    # coverage by year for the five headline innovation series (bounded presence)
    cov_by_year = {}
    for var in COV_HEADLINE:
        series = next(r["series"] for r in cov_year if r["variable"] == var)
        cov_by_year[var] = {str(r["year"]): int(r["n_present"])
                            for r in cov_year if r["series"] == series}
    out["coverage_by_year"] = cov_by_year
    out["coverage_by_year_years"] = [2020, 2021, 2022, 2023, 2024]

    # world levels 2022
    out["world_2022"] = {v: summarize_vec(col(xs, v)) for v in DESC_VARS}
    out["world_2022"]["pop_weighted"] = {}
    for v in ["rd_gdp", "researchers_pm", "high_tech_exports", "manuf_va", "growth10",
              "gdp_growth"]:
        rr = complete_rows(xs, [v, "pop_total"])
        out["world_2022"]["pop_weighted"][v] = safe(weighted_mean(col(rr, v), col(rr, "pop_total")))
    out["by_income_2022"] = []
    for g in sorted({r["income_group"] for r in xs}):
        rs = [r for r in xs if r["income_group"] == g]
        rec = {"income_group": g, "n": len(rs)}
        for v in ["rd_gdp", "researchers_pm", "patents_pm", "articles_pm", "high_tech_exports",
                  "manuf_va", "med_high_tech_va", "growth10", "gdp_growth", "internet_users",
                  "tertiary_enroll"]:
            rec[v] = summarize_vec(col(rs, v))
        out["by_income_2022"].append(rec)
    out["by_region_2022"] = []
    for g in sorted({r["region"] for r in xs}):
        rs = [r for r in xs if r["region"] == g]
        rec = {"region": g, "n": len(rs)}
        for v in ["rd_gdp", "researchers_pm", "high_tech_exports", "manuf_va", "growth10"]:
            rec[v] = summarize_vec(col(rs, v))
        out["by_region_2022"].append(rec)

    # concentration of innovation quantities (2022 cross-section, positive values)
    conc = {}
    for v in CONC_VARS:
        conc[v] = concentration(xs, v)
    out["concentration"] = conc

    # share of world GDP / population covered by each headline series (2022)
    wc = {}
    for v in COV_HEADLINE:
        wc[v] = {"gdp": weighted_coverage(xs, v, "gdp_total"),
                 "pop": weighted_coverage(xs, v, "pop_total")}
    out["weighted_coverage_2022"] = wc
    out["world_totals_2022"] = {
        "gdp_total": safe(sum(fnum(r["gdp_total"]) for r in xs if fnum(r["gdp_total"]) is not None)),
        "pop_total": safe(sum(fnum(r["pop_total"]) for r in xs if fnum(r["pop_total"]) is not None)),
    }

    # blind spot summary
    sl = {x["series"]: x for x in by_series}
    core_complete = sum(1 for r in ec if r["has_core_innovation_2022"])
    cc_inc = {}
    for g in sorted({r["income_group"] for r in ec}):
        rs = [r for r in ec if r["income_group"] == g]
        n_cc = sum(1 for r in rs if r["has_core_innovation_2022"])
        cc_inc[g] = {"n": len(rs), "n_complete": n_cc, "share": safe(n_cc / len(rs))}
    rd = sl["WDI:GB.XPD.RSDV.GD.ZS"]
    res = sl["WDI:SP.POP.SCIE.RD.P6"]
    pat = sl["WDI:IP.PAT.RESD"]
    art = sl["WDI:IP.JRN.ARTC.SC"]
    ht = sl["WDI:TX.VAL.TECH.MF.ZS"]
    out["blind_spot_summary"] = {
        "n_economies": len(ec),
        "rd_current_n": rd["counts"].get("current", 0),
        "rd_current_share": rd["share_current"],
        "rd_lag1_2_n": rd["counts"].get("lag1_2", 0),
        "rd_stale_or_never_n": (rd["counts"].get("stale_gt2", 0) + rd["counts"].get("never", 0)),
        "rd_stale_or_never_share": rd["share_stale_or_never"],
        "rd_never_n": rd["counts"].get("never", 0),
        "rd_2023_n": cov_by_year["rd_gdp"]["2023"],
        "rd_2022_n": cov_by_year["rd_gdp"]["2022"],
        "rd_2024_n": cov_by_year["rd_gdp"]["2024"],
        "researchers_current_n": res["counts"].get("current", 0),
        "researchers_current_share": res["share_current"],
        "researchers_2023_n": cov_by_year["researchers_pm"]["2023"],
        "researchers_2022_n": cov_by_year["researchers_pm"]["2022"],
        "patents_current_n": pat["counts"].get("current", 0),
        "patents_current_share": pat["share_current"],
        "patents_never_n": pat["counts"].get("never", 0),
        "articles_lag1_2_n": art["counts"].get("lag1_2", 0),
        "articles_2023_n": cov_by_year["journal_articles"]["2023"],
        "articles_never_n": art["counts"].get("never", 0),
        "hightech_current_n": ht["counts"].get("current", 0),
        "hightech_current_share": ht["share_current"],
        "hightech_never_n": ht["counts"].get("never", 0),
        "core_complete_n": core_complete,
        "core_complete_share": safe(core_complete / len(ec)) if ec else None,
        "core_complete_by_income": cc_inc,
        "rd_2022_weighted_gdp_share": wc["rd_gdp"]["gdp"]["share"],
        "rd_2022_weighted_pop_share": wc["rd_gdp"]["pop"]["share"],
    }

    # computed rankings for superlative prose (L-226)
    rank = {}
    rd_inc = {r["income_group"]: r for r in by_inc if r["series"] == "WDI:GB.XPD.RSDV.GD.ZS"}
    low_rd = min(rd_inc.items(), key=lambda kv: kv[1]["share_current"])
    rank["rd_current_lowest_income"] = {"group": low_rd[0], "share": low_rd[1]["share_current"]}
    art_inc = {r["income_group"]: r for r in by_inc if r["series"] == "WDI:IP.JRN.ARTC.SC"}
    low_art = min(art_inc.items(), key=lambda kv: kv[1]["share_current"])
    rank["articles_current_lowest_income"] = {"group": low_art[0],
                                              "share": low_art[1]["share_current"]}
    low_cc = min(cc_inc.items(), key=lambda kv: kv[1]["share"])
    rank["core_complete_lowest_income"] = {"group": low_cc[0], "share": low_cc[1]["share"]}
    hi_cc = max(cc_inc.items(), key=lambda kv: kv[1]["share"])
    rank["core_complete_highest_income"] = {"group": hi_cc[0], "share": hi_cc[1]["share"]}
    inc22 = {r["income_group"]: r for r in out["by_income_2022"]}
    for key, field in (("rd_median_top_income", "rd_gdp"),
                       ("researchers_median_top_income", "researchers_pm"),
                       ("hightech_median_top_income", "high_tech_exports"),
                       ("growth_median_top_income", "growth10")):
        g = max(inc22, key=lambda k: inc22[k][field].get("median", -1e18))
        rank[key] = {"group": g, "value": inc22[g][field].get("median")}
    out["rankings"] = rank

    # OWID cross-check rows as read from the processed csv
    out["owid_crosscheck"] = [
        {"series": r["series"], "n_overlap": int(r["n_overlap"]),
         "n_overlap_wdi_bounded_present": int(r["n_overlap_wdi_bounded_present"]),
         "n_exact": int(r["n_exact"]), "n_within_tol": int(r["n_within_tol"]),
         "n_rel_gt_1pct": int(r["n_rel_gt_1pct"]), "max_abs_diff": fnum(r["max_abs_diff"])}
        for r in owid_rows
    ]

    zeros = []
    for r in panel:
        for c in ("journal_articles", "high_tech_exports", "internet_users", "investment",
                  "manuf_va", "trade_openness", "gdp_growth", "edu_expense", "industry_va"):
            v = fnum(r.get(c))
            if v is not None and v == 0.0:
                zeros.append({"iso3": r["iso3"], "year": int(r["year"]), "variable": c,
                              "value": 0.0})
    out["zero_value_cells"] = {"n": len(zeros), "examples": zeros[:12]}
    out["bounds_removed"] = inventory.get("rules", {}).get("R1_wdi_bounds", {}).get(
        "records_set_missing", {})
    return out


def descriptives_section(panel, xs):
    pn = [r for r in panel if int(r["year"]) in PANEL_YEARS]
    return {"cross_section_2022": {v: summarize_vec(col(xs, v)) for v in DESC_VARS},
            "panel_2000_2023": {v: summarize_vec(col(pn, v)) for v in
                                ["gdp_growth", "high_tech_exports", "ip_payments_gdp",
                                 "manuf_va", "rd_gdp", "researchers_pm", "patents_pm",
                                 "articles_pm", "log_gdp_pc", "tertiary_enroll",
                                 "internet_users", "investment", "trade_openness",
                                 "gdp_pc", "edu_expense", "growth10"]}}


def correlations_2022(xs):
    """Pairwise Pearson correlations among the four innovation predictors (2022)."""
    vars_ = XS_PREDICTORS + ["high_tech_exports", "manuf_va", "growth10"]
    out = []
    for i, a in enumerate(XS_PREDICTORS):
        for b in XS_PREDICTORS[i + 1:]:
            sub = complete_rows(xs, [a, b])
            if len(sub) < 10:
                continue
            xa, xb = col(sub, a), col(sub, b)
            ra = float(np.corrcoef(xa, xb)[0, 1])
            out.append({"var_a": a, "var_b": b, "n": len(sub), "r": safe(ra)})
    return {"pairs": out}


def main() -> int:
    panel = read_rows("panel.csv")
    xs = read_rows("cross_section.csv")
    ec = read_rows("economy_coverage.csv")
    lag = read_rows("coverage_lag.csv")
    cov_year = read_rows("coverage_by_year.csv")
    owid_rows = read_rows("owid_crosscheck.csv")
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    n_inv = _norm_thresholds(inventory.get("extreme_thresholds", {}))
    if n_inv != EXTREME_THRESHOLDS:
        raise RuntimeError("analysis EXTREME_THRESHOLDS differ from data_inventory.json")

    cov = coverage_section(xs, ec, lag, cov_year, owid_rows, panel, inventory)
    results = {
        "meta": {
            "study": "S33 global-rd-innovation-gap",
            "reference_year": REF_YEAR,
            "lag_reference_year": LAG_REF_YEAR,
            "panel_years": PANEL_YEARS,
            "coverage_years": COVERAGE_YEARS,
            "outcomes": XS_OUTCOMES,
            "predictors": XS_PREDICTORS,
            "economies": len(ec),
            "cross_section_rows": len(xs),
            "panel_rows": len(panel),
            "coverage_lag_rows": len(lag),
            "raw_files": inventory["raw_files"],
            "raw_bytes": inventory["raw_bytes"],
        },
        "coverage": cov,
        "descriptives": descriptives_section(panel, xs),
        "correlations_2022": correlations_2022(xs),
        "cross_section": cross_section_models(xs),
        "joint_innovation": joint_innovation_model(xs),
        "panel_fe": panel_models(panel),
        "nonlinear": nonlinear_models(xs),
        "decomposition": decomposition_section(xs),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps({
        "written": str(OUT.relative_to(ROOT)), "bytes": OUT.stat().st_size,
        "cross_section_models": len(results["cross_section"]["models"]),
        "joint_models": len(results["joint_innovation"]["models"]),
        "panel_models": len(results["panel_fe"]["models"]),
        "nonlinear_pairs": len(results["nonlinear"]["pairs"]),
        "decomposition_keys": sorted(k for k, v in results["decomposition"].items()
                                     if isinstance(v, dict) and v),
    }, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

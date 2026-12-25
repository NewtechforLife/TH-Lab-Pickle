#!/usr/bin/env python3
"""Analysis for Study 31 (S31): global financial inclusion, digital gaps and resilience.

Reads data/processed/*.csv and writes results/analysis_results.json (deterministic;
no timestamps, no RNG). All estimates are observational associations; no causal
effect is identified.

Sections of the output:
  meta, literature, data (coverage & reporting lag), coverage (levels & gaps),
  descriptives, cross_section (OLS with HC1), panel_fe (two-way FE, cluster CR1),
  nonlinear (quadratic + hinge + quartile slopes), mobile_vs_bank (horse race),
  decomposition (Oaxaca-Blinder high/low income gap; gender resilience accounting).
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

REF_YEAR = 2024
WAVES = [2011, 2014, 2017, 2021, 2024]
PANEL_WAVES = [2014, 2017, 2021, 2024]
STR_KEYS = {"iso3", "country", "region", "income_group", "dimension", "group", "series", "status"}
INT_KEYS = {"wave", "year_actual"}

# ------------------------------------------------------------------ variable lists
OUTCOMES_XS = ["emergency_easy", "emergency_very_difficult", "saved_any",
               "formal_save", "borrowed_any", "formal_borrow"]
PREDICTORS_XS = ["mobile_money", "digital_account", "bank_account",
                 "digital_merchant_payment"]
CONTROLS_INCOME = ["log_gdp_pc"]
CONTROLS_MAIN = ["log_gdp_pc", "internet_users", "mobile_subs"]
CONTROLS_EXT = ["log_gdp_pc", "internet_users", "mobile_subs", "urban_share",
                "electricity", "female_lfp"]
CONTROLS_POV = ["log_gdp_pc", "internet_users", "mobile_subs", "poverty_3usd", "gini"]

PANEL_OUTCOMES = ["emergency_possible", "emergency_easy", "emergency_very_difficult",
                  "saved_any", "formal_save", "borrowed_any", "formal_borrow"]
PANEL_PREDICTORS = ["mobile_money", "digital_payment", "bank_account", "account"]

NL_PAIRS = [
    ("emergency_easy", "digital_account"),
    ("emergency_very_difficult", "digital_account"),
    ("saved_any", "digital_account"),
    ("formal_save", "digital_account"),
    ("formal_borrow", "digital_account"),
    ("borrowed_any", "digital_account"),
    ("emergency_easy", "mobile_money"),
    ("saved_any", "mobile_money"),
    ("emergency_easy", "bank_account"),
    ("saved_any", "bank_account"),
]

GAP_DIMS = [("gender", "men", "women"), ("income", "richest 60%", "poorest 40%"),
            ("education", "secondary edu or more", "prim edu or less"),
            ("urbanicity", "urban", "rural"), ("age", "age 25+", "ages 15-24"),
            ("laborforce", "in laborforce", "out of laborforce")]

DESC_VARS = ["account", "bank_account", "mobile_money", "digital_account",
             "saved_any", "borrowed_any", "formal_save", "formal_borrow",
             "emergency_possible", "emergency_not_possible", "emergency_easy",
             "emergency_very_difficult", "emergency_source_savings",
             "emergency_source_family", "emergency_source_borrow",
             "digital_payment", "digital_merchant_payment", "internet_findex",
             "mobile_phone", "gdp_pc_ppp", "log_gdp_pc", "internet_users", "mobile_subs",
             "urban_share", "pop_total", "log_pop", "female_lfp", "secondary_enroll",
             "poverty_3usd", "gini", "electricity", "credit_private", "gdp_growth",
             "inflation", "broadband", "pop_1564"]

# Explicit extreme-but-valid thresholds (identical to data_inventory.json).
EXTREME_THRESHOLDS = {
    "mobile_subs": (">", 200.0), "mobile_money": (">", 80.0),
    "digital_account": (">", 90.0), "digital_merchant_payment": (">", 90.0),
    "emergency_easy": (">", 80.0), "emergency_very_difficult": (">", 70.0),
    "saved_any": (">", 80.0), "formal_save": (">", 60.0), "formal_borrow": (">", 40.0),
    "borrowed_any": (">", 85.0), "internet_users": (">", 98.0), "urban_share": (">", 95.0),
    "gdp_pc_ppp": (">", 100000.0), "poverty_3usd": (">", 75.0), "gini": (">", 50.0),
    "inflation": (">", 100.0), "secondary_enroll": (">", 115.0),
    "credit_private": (">", 150.0),
}


def fnum(x):
    if x is None:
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
                d[k] = int(v) if v not in ("", None) else None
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
    return [r for r in rows if all(fnum(r.get(c)) is not None if not isinstance(r.get(c), bool)
                                   else r.get(c) is not None for c in cols)]


def summarize_vec(v) -> dict:
    v = np.asarray(v, dtype=float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return {"n": 0}
    return {"n": int(len(v)), "mean": float(np.mean(v)), "sd": float(np.std(v, ddof=1)) if len(v) > 1 else 0.0,
            "median": float(np.median(v)), "p25": float(np.quantile(v, 0.25)),
            "p75": float(np.quantile(v, 0.75)), "min": float(np.min(v)), "max": float(np.max(v))}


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


def extreme_mask(sub, cols, thresh=None):
    """Explicit extreme-but-valid flag: any named variable exceeds its fixed threshold."""
    thresholds = EXTREME_THRESHOLDS if thresh is None else thresh
    mask = np.zeros(len(sub), dtype=bool)
    for c in cols:
        rule = thresholds.get(c)
        if not rule:
            continue
        op, val = rule
        v = col(sub, c)
        if op == ">":
            mask |= np.isfinite(v) & (v > float(val))
        elif op == "<":
            mask |= np.isfinite(v) & (v < float(val))
    return mask


def extreme_z_info(sub, cols, mask):
    """Descriptive max |z| on the model variables alongside the threshold flags."""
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
        ci = coef_inference(b, se, df)
        coefs[name] = {"std": ci,
                       "raw_scale": safe(b * sd_y / sds[j])}
    try:
        vifs = vif(Xraw, all_names)
    except Exception:                                    # noqa: BLE001
        vifs = {n: None for n in all_names}
    return {
        "n": int(len(sub)), "df": int(df), "r2": safe(fit["r2"]), "adj_r2": safe(fit["adj_r2"]),
        "sd_y": safe(sd_y), "sd_x": safe(sds[0]),
        "std": inf_std,
        "raw": inf_raw,
        "pp_per_10pp": safe(inf_raw["estimate"] * 10.0),
        "pp_per_10pp_ci_low": safe(inf_raw["ci_low"] * 10.0),
        "pp_per_10pp_ci_high": safe(inf_raw["ci_high"] * 10.0),
        "vif_predictor": safe(vifs.get(predictor)),
        "vif": {k: safe(v) for k, v in vifs.items()},
        "coefs": coefs,
    }


def ols_fit_std_with_extreme(rows, outcome, predictor, controls):
    base = ols_std(rows, outcome, predictor, controls)
    if base is None:
        return None, None
    need = [outcome, predictor] + list(controls)
    sub = complete_rows(rows, need)
    mask = extreme_mask(sub, need)
    sub2 = [r for r, m in zip(sub, mask) if not m]
    excl = ols_std(sub2, outcome, predictor, controls) if len(sub2) >= 12 else None
    info = {"n_base": len(sub), "n_excluded": int(mask.sum()), "n_after": len(sub2),
            "flagged_iso3": [r["iso3"] for r, m in zip(sub, mask) if m],
            "max_abs_z": extreme_z_info(sub, need, mask)["max_abs_z"]}
    return excl, info


# ------------------------------------------------------------------ cross-section
def cross_section_models(xs):
    out = {"outcomes": OUTCOMES_XS, "predictors": PREDICTORS_XS,
           "controls_income": CONTROLS_INCOME, "controls_main": CONTROLS_MAIN,
           "controls_extended": CONTROLS_EXT, "controls_poverty_gini": CONTROLS_POV,
           "models": []}
    for o in OUTCOMES_XS:
        for p in PREDICTORS_XS:
            row = {"outcome": o, "predictor": p,
                   "n_outcome": int(np.isfinite(col(xs, o)).sum()),
                   "n_predictor": int(np.isfinite(col(xs, p)).sum())}
            row["bivariate"] = ols_std(xs, o, p, [])
            row["income"] = ols_std(xs, o, p, CONTROLS_INCOME)
            row["adjusted"] = ols_std(xs, o, p, CONTROLS_MAIN)
            excl, info = ols_fit_std_with_extreme(xs, o, p, CONTROLS_MAIN)
            row["adjusted_excl_extreme"] = excl
            row["extreme_info"] = info
            row["extended"] = ols_std(xs, o, p, CONTROLS_EXT)
            row["poverty_gini"] = ols_std(xs, o, p, CONTROLS_POV)
            out["models"].append(row)
    return out


# ------------------------------------------------------------------ panel FE
def fe_fit(rows, outcome, predictor, controls):
    need = [outcome, predictor] + list(controls)
    sub = complete_rows(rows, need)
    if len(sub) < 30:
        return None
    iso = np.array([r["iso3"] for r in sub])
    wave = np.array([int(r["wave"]) for r in sub])
    y = col(sub, outcome)
    X = np.column_stack([col(sub, c) for c in [predictor] + list(controls)])
    M = twoway_demean(np.column_stack([y, X]), iso, wave)
    yt, Xt = M[:, 0], M[:, 1:]
    absorbed = len(np.unique(iso)) + len(np.unique(wave)) - 1
    try:
        fit = cluster_ols(yt, Xt, iso, absorbed_k=absorbed)
    except np.linalg.LinAlgError:
        return None
    inf = coef_inference(float(fit["beta"][0]), float(np.sqrt(fit["cov_cluster"][0, 0])),
                         int(fit["df_cluster"]))
    tss = float(np.sum(yt ** 2))
    sd_x = float(np.std(X[:, 0], ddof=1))
    sd_y = float(np.std(y, ddof=1))
    # within SDs (after two-way demeaning, the x SD is the within variation used in FE)
    within_sd_x = float(np.std(Xt[:, 0], ddof=1))
    within_sd_y = float(np.std(yt, ddof=1))
    out = {
        "n": int(fit["n"]), "n_countries": int(fit["G"]), "n_waves": int(len(np.unique(wave))),
        "waves": [int(w) for w in sorted(np.unique(wave))],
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
        "within_sd_beta": safe(inf["estimate"] * within_sd_x / within_sd_y),
        "pp_per_10pp": safe(inf["estimate"] * 10.0),
        "pp_per_10pp_ci_low": safe(inf["ci_low"] * 10.0),
        "pp_per_10pp_ci_high": safe(inf["ci_high"] * 10.0),
    }
    return out


def fe_bundle(panel, outcome, predictor, controls):
    rows = [r for r in panel if int(r["wave"]) in PANEL_WAVES]
    need = [outcome, predictor] + list(controls)
    base = fe_fit(rows, outcome, predictor, controls)
    if base is None:
        return None
    sub = complete_rows(rows, need)
    # balanced: countries observed in every wave available for this outcome
    avail = sorted({int(r["wave"]) for r in sub})
    by = defaultdict(set)
    for r in sub:
        by[r["iso3"]].add(int(r["wave"]))
    keep = {iso for iso, ws in by.items() if ws >= set(avail)}
    balanced_rows = [r for r in sub if r["iso3"] in keep]
    balanced = fe_fit(balanced_rows, outcome, predictor, controls)
    # extreme-excluded sensitivity
    mask = extreme_mask(sub, need)
    sub2 = [r for r, m in zip(sub, mask) if not m]
    excl = fe_fit(sub2, outcome, predictor, controls) if len(sub2) >= 30 else None
    biv = fe_fit(rows, outcome, predictor, [])
    return {"outcome": outcome, "predictor": predictor,
            "n": base["n"], "n_countries": base["n_countries"], "waves": base["waves"],
            "two_wave_only": len(avail) <= 2,
            "main": base, "bivariate": biv, "balanced": balanced,
            "excl_extreme": excl,
            "extreme_info": {"n_base": len(sub), "n_excluded": int(mask.sum()),
                             "n_after": len(sub2),
                             "flagged_iso3": [r["iso3"] for r, m in zip(sub, mask) if m],
                             "max_abs_z": extreme_z_info(sub, need, mask)["max_abs_z"]},
            "balanced_countries": int(len(keep))}


def panel_models(panel):
    return {"controls_main": CONTROLS_MAIN, "waves": PANEL_WAVES,
            "models": [m for o in PANEL_OUTCOMES for p in PANEL_PREDICTORS
                       for m in [fe_bundle(panel, o, p, CONTROLS_MAIN)] if m is not None]}


# ------------------------------------------------------------------ nonlinear
def quad_fit(rows, outcome, predictor, controls):
    need = [outcome, predictor] + list(controls)
    sub = complete_rows(rows, need)
    if len(sub) < 30:
        return None
    y = col(sub, outcome)
    x = col(sub, predictor)
    mu = float(np.mean(x))
    xc = x - mu
    X = np.column_stack([xc, xc ** 2] + [col(sub, c) for c in controls])
    fit = ols(y, add_constant(X))
    cov = fit["cov_hc1"]
    df = fit["df"]
    b1, b2 = float(fit["beta"][1]), float(fit["beta"][2])
    inf1 = coef_inference(b1, float(np.sqrt(cov[1, 1])), df)
    inf2 = coef_inference(b2, float(np.sqrt(cov[2, 2])), df)
    out = {"n": int(len(sub)), "df": int(df), "mean_x": safe(mu),
           "b_linear": inf1, "b_quad": inf2, "r2": safe(fit["r2"]),
           "x_min": safe(np.min(x)), "x_max": safe(np.max(x))}
    if abs(b2) > 1e-12:
        tp = mu - b1 / (2.0 * b2)
        grad = np.array([-1.0 / (2.0 * b2), b1 / (2.0 * b2 ** 2)])
        cov2 = cov[1:3, 1:3]
        var = float(grad @ cov2 @ grad)
        se = float(np.sqrt(max(var, 0.0)))
        inf_tp = coef_inference(tp, se, df)
        out["turning_point"] = inf_tp
        out["turning_point_in_range"] = bool(np.min(x) <= tp <= np.max(x))
    else:
        out["turning_point"] = None
        out["turning_point_in_range"] = None
    # slopes at observed min/max: b1 + 2 b2 (x - mean)
    for label, xv in (("min", float(np.min(x))), ("max", float(np.max(x)))):
        c = np.array([1.0, 2.0 * (xv - mu)])
        inf = linear_combination_ci(c, fit["beta"][1:3], cov[1:3, 1:3], df)
        out[f"slope_at_{label}"] = inf
    # share of observed x values where derivative b1 + 2 b2 (x-mean) > 0
    deriv = b1 + 2.0 * b2 * (x - mu)
    out["share_x_derivative_positive"] = safe(float(np.mean(deriv > 0)))
    xg = np.linspace(float(np.min(x)), float(np.max(x)), 41)
    Cmean = np.array([float(np.mean(col(sub, c))) for c in controls])
    yg = float(fit["beta"][0]) + b1 * (xg - mu) + b2 * (xg - mu) ** 2 \
        + float(np.dot(fit["beta"][3:], Cmean))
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
    yg = float(fit["beta"][0]) + b1 * (xg - k) + b2 * np.maximum(xg - k, 0.0) \
        + float(np.dot(fit["beta"][3:], Cmean))
    return {"n": int(len(sub)), "df": int(df), "knot": safe(k),
            "knot_median": safe(float(np.median(x))),
            "knot_q75": safe(float(np.quantile(x, 0.75))),
            "slope_below": inf_below, "slope_change": inf_change,
            "slope_above": inf_above, "r2": safe(fit["r2"]),
            "x_min": safe(np.min(x)), "x_max": safe(np.max(x)),
            "grid_x": [safe(float(v)) for v in xg],
            "grid_y": [safe(float(v)) for v in yg]}


def quartile_means(rows, outcome, predictor):
    """Descriptive binned means by quartile of the predictor (stable nonlinearity display)."""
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


def nonlinear_models(xs):
    pairs = []
    for o, p in NL_PAIRS:
        rec = {"outcome": o, "predictor": p,
               "quadratic": quad_fit(xs, o, p, CONTROLS_MAIN),
               "hinge": hinge_fit(xs, o, p, CONTROLS_MAIN),
               "quartile_means": quartile_means(xs, o, p)}
        if rec["quadratic"] is None or rec["hinge"] is None:
            continue
        pairs.append(rec)
    return {"controls_main": CONTROLS_MAIN, "pairs": pairs}


# ------------------------------------------------------------------ mobile vs bank
def mobile_vs_bank(xs):
    out = {"outcomes": OUTCOMES_XS, "models": []}
    for o in OUTCOMES_XS:
        need = [o, "mobile_money", "bank_account"] + CONTROLS_MAIN
        sub = complete_rows(xs, need)
        if len(sub) < 20:
            continue
        y = col(sub, o)
        ys, mu_y, sd_y = standardize(y)
        vars_ = ["mobile_money", "bank_account"] + CONTROLS_MAIN
        Xraw = np.column_stack([col(sub, c) for c in vars_])
        Xs = np.zeros_like(Xraw)
        for j in range(Xraw.shape[1]):
            Xs[:, j], _, _ = standardize(Xraw[:, j])
        fit = ols(ys, add_constant(Xs))
        cov = fit["cov_hc1"]
        df = fit["df"]
        inf_m = coef_inference(float(fit["beta"][1]), float(np.sqrt(cov[1, 1])), df)
        inf_b = coef_inference(float(fit["beta"][2]), float(np.sqrt(cov[2, 2])), df)
        c_diff = np.zeros(fit["beta"].shape[0])
        c_diff[1], c_diff[2] = 1.0, -1.0
        diff = linear_combination_ci(c_diff, fit["beta"], cov, df)
        # same sample, separate single-predictor adjusted models
        mob = ols_std(sub, o, "mobile_money", CONTROLS_MAIN)
        bank = ols_std(sub, o, "bank_account", CONTROLS_MAIN)
        out["models"].append({
            "outcome": o, "n": int(len(sub)), "df": int(df),
            "mobile": inf_m, "bank": inf_b, "difference_mobile_minus_bank": diff,
            "mobile_only_adjusted": mob, "bank_only_adjusted": bank,
            "r2": safe(fit["r2"]),
        })
    out["n_max"] = max((m["n"] for m in out["models"]), default=0)
    return out


# ------------------------------------------------------------------ coverage / gaps
def coverage_section(xs, ec, lag, panel, inventory):
    out = {}
    # ---- 2024 account ownership levels ----
    acc_rows = complete_rows(xs, ["account", "pop_adult"])
    acc_vals = col(acc_rows, "account")
    pops = col(acc_rows, "pop_adult")
    adult_pop = float(np.sum(pops))
    pop_w = weighted_mean(acc_vals, pops)
    unbanked = float(np.sum(pops * (1.0 - acc_vals / 100.0)))
    out["account_ownership"] = {
        "n_economies": len(acc_rows),
        "country_mean": safe(float(np.mean(acc_vals))),
        "country_sd": safe(float(np.std(acc_vals, ddof=1))),
        "pop_weighted": safe(pop_w),
        "adult_pop": safe(adult_pop),
        "unbanked_adults": safe(unbanked),
        "unbanked_share_popw": safe(100.0 - pop_w) if pop_w is not None else None,
    }
    # by income and region
    def breakdown(key):
        groups = sorted({r[key] for r in acc_rows})
        rows = []
        for g in groups:
            rs = [r for r in acc_rows if r[key] == g]
            if not rs:
                continue
            v = col(rs, "account")
            w = col(rs, "pop_adult")
            unb = float(np.sum(w * (1.0 - v / 100.0)))
            rows.append({
                "group": g, "n": len(rs),
                "country_mean": safe(float(np.mean(v))),
                "pop_weighted": safe(weighted_mean(v, w)),
                "adult_pop": safe(float(np.sum(w))),
                "unbanked_adults": safe(unb),
                "share_of_unbanked": safe(unb / unbanked) if unbanked > 0 else None,
                "share_of_adult_pop": safe(float(np.sum(w)) / adult_pop) if adult_pop > 0 else None,
            })
        rows.sort(key=lambda r: -r["unbanked_adults"] if r["unbanked_adults"] is not None else 0)
        return rows

    out["account_ownership"]["by_income"] = breakdown("income_group")
    out["account_ownership"]["by_region"] = breakdown("region")

    # by wave (panel)
    wave_rows = []
    for w in WAVES:
        rs = [r for r in panel if int(r["wave"]) == w and fnum(r.get("account")) is not None
              and fnum(r.get("pop_adult")) is not None]
        if not rs:
            continue
        v = col(rs, "account")
        p = col(rs, "pop_adult")
        det = [r for r in rs if r.get("detail_module")]
        wave_rows.append({
            "wave": w, "n": len(rs),
            "country_mean": safe(float(np.mean(v))),
            "pop_weighted": safe(weighted_mean(v, p)),
            "n_detail": len(det),
            "detail_mean_saved_any": safe(float(np.mean(col(det, "saved_any")))) if det else None,
            "detail_mean_emergency_possible": safe(float(np.mean(col(det, "emergency_possible")))) if det else None,
        })
    out["account_ownership"]["by_wave"] = wave_rows

    # computed rankings (L-226): every superlative in the paper is derived from these fields
    inc_rows = out["account_ownership"]["by_income"]
    reg_rows = out["account_ownership"]["by_region"]
    rank = {
        "unbanked_income_top": {"group": inc_rows[0]["group"], "share": inc_rows[0]["share_of_unbanked"],
                                "unbanked_adults": inc_rows[0]["unbanked_adults"]},
        "unbanked_region_top": {"group": reg_rows[0]["group"], "share": reg_rows[0]["share_of_unbanked"],
                                "unbanked_adults": reg_rows[0]["unbanked_adults"]},
    }
    for label, rows in (("region", reg_rows), ("income", inc_rows)):
        lo = min(rows, key=lambda r: r["pop_weighted"])
        hi = max(rows, key=lambda r: r["pop_weighted"])
        rank[f"acc_pop_wt_{label}_low"] = {"group": lo["group"], "value": lo["pop_weighted"]}
        rank[f"acc_pop_wt_{label}_high"] = {"group": hi["group"], "value": hi["pop_weighted"]}
    out["rankings"] = rank

    # mobile-only proxy = account - bank_account
    mo_rows = complete_rows(xs, ["account", "bank_account", "pop_adult"])
    mo = col(mo_rows, "account") - col(mo_rows, "bank_account")
    out["mobile_only_proxy"] = {
        "n": len(mo_rows), "mean": safe(float(np.mean(mo))),
        "median": safe(float(np.median(mo))),
        "min": safe(float(np.min(mo))), "max": safe(float(np.max(mo))),
        "pop_weighted": safe(weighted_mean(mo, col(mo_rows, "pop_adult"))),
        "n_negative": int(np.sum(mo < 0)),
    }
    for key in ("income_group", "region"):
        rows = []
        for g in sorted({r[key] for r in mo_rows}):
            rs = [r for r in mo_rows if r[key] == g]
            vals = col(rs, "account") - col(rs, "bank_account")
            rows.append({"group": g, "n": len(rs), "mean": safe(float(np.mean(vals))),
                         "pop_weighted": safe(weighted_mean(vals, col(rs, "pop_adult")))})
        out["mobile_only_proxy"][f"by_{key}"] = rows

    # ---- 2024 detail module coverage ----
    inc_groups = sorted({r["income_group"] for r in xs})
    mod = []
    for g in inc_groups:
        rs = [r for r in xs if r["income_group"] == g]
        mod.append({"income_group": g, "n": len(rs),
                    "n_detail": sum(1 for r in rs if r.get("detail_module")),
                    "n_mobile": sum(1 for r in rs if fnum(r.get("mobile_money")) is not None),
                    "n_detail_share": safe(sum(1 for r in rs if r.get("detail_module")) / len(rs)) if rs else None})
    out["module_2024"] = {
        "n_total": len(xs), "n_detail": sum(1 for r in xs if r.get("detail_module")),
        "n_missing_detail": sum(1 for r in xs if not r.get("detail_module")),
        "n_high_income": sum(1 for r in xs if r["income_group"] == "High income"),
        "n_high_income_detail": sum(1 for r in xs if r["income_group"] == "High income" and r.get("detail_module")),
        "n_mobile": sum(1 for r in xs if fnum(r.get("mobile_money")) is not None),
        "n_mobile_missing": sum(1 for r in xs if fnum(r.get("mobile_money")) is None),
        "by_income": mod,
    }

    # ---- Findex reporting lag ----
    ec_rows = ec
    n_ec = len(ec_rows)
    latest_counts = defaultdict(int)
    for r in ec_rows:
        latest_counts[int(r["latest_findex_year"])] += 1
    has24 = sum(1 for r in ec_rows if r.get("has_2024"))
    detail24 = sum(1 for r in ec_rows if r.get("has_detail_2024"))
    lag_gt2 = sum(1 for r in ec_rows if int(r["findex_lag_years"]) > 2)
    pop_all = sum(fnum(r.get("adult_pop")) or 0.0 for r in ec_rows)
    pop_24 = sum((fnum(r.get("adult_pop")) or 0.0) for r in ec_rows if r.get("has_2024"))
    fl = {"n_economies": n_ec, "latest_year_counts": dict(sorted(latest_counts.items())),
          "n_has_2024": has24, "share_has_2024": safe(has24 / n_ec),
          "n_no_2024": n_ec - has24, "n_lag_gt2": lag_gt2,
          "share_lag_gt2": safe(lag_gt2 / n_ec),
          "n_detail_2024": detail24, "share_detail_2024": safe(detail24 / n_ec),
          "adult_pop_share_has_2024": safe(pop_24 / pop_all) if pop_all > 0 else None}
    for key in ("income_group", "region"):
        rows = []
        for g in sorted({r[key] for r in ec_rows}):
            rs = [r for r in ec_rows if r[key] == g]
            h = sum(1 for r in rs if r.get("has_2024"))
            d = sum(1 for r in rs if r.get("has_detail_2024"))
            lg = sum(1 for r in rs if int(r["findex_lag_years"]) > 2)
            p_all = sum(fnum(r.get("adult_pop")) or 0.0 for r in rs)
            p_h = sum((fnum(r.get("adult_pop")) or 0.0) for r in rs if r.get("has_2024"))
            rows.append({"group": g, "n": len(rs), "n_has_2024": h,
                         "share_has_2024": safe(h / len(rs)) if rs else None,
                         "n_detail_2024": d,
                         "share_detail_2024": safe(d / len(rs)) if rs else None,
                         "n_lag_gt2": lg,
                         "adult_pop_share_has_2024": safe(p_h / p_all) if p_all > 0 else None})
        fl[f"by_{key}"] = rows
    latest_by_inc = {}
    for g in sorted({r["income_group"] for r in ec_rows}):
        rs = [r for r in ec_rows if r["income_group"] == g]
        counts = defaultdict(int)
        for r in rs:
            counts[int(r["latest_findex_year"])] += 1
        latest_by_inc[g] = dict(sorted(counts.items()))
    fl["latest_year_by_income"] = latest_by_inc
    out["findex_lag"] = fl

    # ---- WDI reporting lag ----
    by_series = []
    series_list = sorted({r["series"] for r in lag})
    for s in series_list:
        rs = [r for r in lag if r["series"] == s]
        st_counts = defaultdict(int)
        lags = []
        for r in rs:
            st_counts[r["status"]] += 1
            if int(r["lag_years"]) >= 0:
                lags.append(int(r["lag_years"]))
        by_series.append({"series": s, "n_economies": len(rs),
                          "counts": dict(sorted(st_counts.items())),
                          "share_current": safe(st_counts.get("current", 0) / len(rs)) if rs else None,
                          "share_lag1_2": safe(st_counts.get("lag1_2", 0) / len(rs)) if rs else None,
                          "share_stale_gt2": safe(st_counts.get("stale_gt2", 0) / len(rs)) if rs else None,
                          "share_never": safe(st_counts.get("never", 0) / len(rs)) if rs else None,
                          "median_lag_observed": safe(float(np.median(lags))) if lags else None,
                          "max_lag": max(lags) if lags else None})
    out["wdi_lag"] = {"series": by_series}
    # by income for the core WDI series
    core_codes = ["WDI:NY.GDP.PCAP.PP.KD", "WDI:IT.NET.USER.ZS", "WDI:IT.CEL.SETS.P2",
                  "WDI:SI.POV.DDAY", "WDI:SI.POV.GINI"]
    by_inc = []
    for s in core_codes:
        for g in sorted({r["income_group"] for r in lag}):
            rs = [r for r in lag if r["series"] == s and r["income_group"] == g]
            if not rs:
                continue
            cur = sum(1 for r in rs if r["status"] == "current")
            stale = sum(1 for r in rs if r["status"] == "stale_gt2")
            never = sum(1 for r in rs if r["status"] == "never")
            by_inc.append({"series": s, "income_group": g, "n": len(rs),
                           "share_current": safe(cur / len(rs)),
                           "share_stale_gt2": safe(stale / len(rs)),
                           "n_never": never})
    out["wdi_lag"]["by_series_income"] = by_inc

    # ---- real zeros kept (L-224 evidence) ----
    zero_cells = []
    for r in panel:
        for c in ("mobile_money", "account", "saved_any", "formal_save", "borrowed_any"):
            v = fnum(r.get(c))
            if v is not None and v == 0.0:
                zero_cells.append({"iso3": r["iso3"], "wave": int(r["wave"]),
                                   "variable": c, "value": 0.0})
    out["zero_value_cells"] = {"n": len(zero_cells), "examples": zero_cells[:12]}
    out["sentinel_zero_removed"] = inventory.get("rules", {}).get(
        "Q1_sentinel_zero_emergency_2024", {}).get("records_set_missing")
    return out


def gaps_section(group_rows, xs):
    out = {"group_levels": {}, "within_country_gaps": {}, "by_income": {}, "by_region": {}}
    # build index (iso3, group)
    idx = {}
    for r in group_rows:
        idx[(r["iso3"], r["group"])] = r
    isos = sorted({r["iso3"] for r in group_rows})
    meta = {r["iso3"]: r for r in xs}
    # group levels (mean across economies)
    for var in ["account", "bank_account", "mobile_money", "saved_any", "emergency_easy",
                "emergency_possible"]:
        levels = {}
        for g in ["all", "women", "men", "poorest 40%", "richest 60%",
                  "prim edu or less", "secondary edu or more", "rural", "urban",
                  "ages 15-24", "age 25+", "in laborforce", "out of laborforce"]:
            if g == "all":
                rs = xs
            else:
                rs = [idx[(iso, g)] for iso in isos if (iso, g) in idx]
            vals = [fnum(r.get(var)) for r in rs if fnum(r.get(var)) is not None]
            if vals:
                levels[g] = {"n": len(vals), "mean": safe(float(np.mean(vals)))}
        out["group_levels"][var] = levels
    # within-country gaps
    for var in ["account", "bank_account", "mobile_money", "saved_any", "emergency_easy",
                "emergency_possible"]:
        out["within_country_gaps"][var] = {}
        for dim, hi, lo in GAP_DIMS:
            gaps, weights = [], []
            for iso in isos:
                rh, rl = idx.get((iso, hi)), idx.get((iso, lo))
                if not rh or not rl:
                    continue
                a, b = fnum(rh.get(var)), fnum(rl.get(var))
                if a is None or b is None:
                    continue
                gaps.append(a - b)
                weights.append(fnum((meta.get(iso) or {}).get("pop_adult")) or 0.0)
            if gaps:
                out["within_country_gaps"][var][dim] = {
                    "n": len(gaps), "mean": safe(float(np.mean(gaps))),
                    "median": safe(float(np.median(gaps))),
                    "sd": safe(float(np.std(gaps, ddof=1))) if len(gaps) > 1 else 0.0,
                    "min": safe(float(np.min(gaps))), "max": safe(float(np.max(gaps))),
                    "pop_weighted": safe(weighted_mean(gaps, weights)),
                }
    # gaps by income / region for account and emergency_easy
    for var in ["account", "emergency_easy"]:
        out["by_income"][var] = []
        out["by_region"][var] = []
        for key in ("income_group", "region"):
            groups = sorted({r[key] for r in xs})
            for g in groups:
                gaps = []
                for iso in isos:
                    m = meta.get(iso)
                    if not m or m[key] != g:
                        continue
                    for dim, hi, lo in GAP_DIMS:
                        rh, rl = idx.get((iso, hi)), idx.get((iso, lo))
                        if not rh or not rl:
                            continue
                        a, b = fnum(rh.get(var)), fnum(rl.get(var))
                        if a is not None and b is not None:
                            gaps.append((dim, a - b))
                if not gaps:
                    continue
                rec = {"group": g, "n_countries": len({iso for iso in isos
                                                       if (meta.get(iso) or {}).get(key) == g})}
                for dim, _hi, _lo in GAP_DIMS:
                    vals = [x for d, x in gaps if d == dim]
                    if vals:
                        rec[dim] = {"n": len(vals), "mean": safe(float(np.mean(vals)))}
                out["by_income" if key == "income_group" else "by_region"][var].append(rec)
    # computed gap rankings (L-226)
    grank = {}
    for var in ("account", "emergency_easy", "mobile_money"):
        rows = sorted(out["within_country_gaps"][var].items(), key=lambda kv: -kv[1]["mean"])
        grank[f"{var}_gap_top"] = [{"dimension": d, "mean": v["mean"]} for d, v in rows[:3]]
    out["rankings"] = grank
    return out


def descriptives_section(xs):
    detail = [r for r in xs if r.get("detail_module")]
    out = {"all_2024": {}, "detail_2024": {}}
    for label, rows in (("all_2024", xs), ("detail_2024", detail)):
        for v in DESC_VARS:
            vals = [fnum(r.get(v)) for r in rows if fnum(r.get(v)) is not None]
            if vals:
                out[label][v] = summarize_vec(vals)
    return out


# ------------------------------------------------------------------ decomposition
def oaxaca_high_low(xs):
    need = ["account", "log_gdp_pc", "internet_users", "mobile_subs", "urban_share"]
    high = complete_rows([r for r in xs if r["income_group"] == "High income"], need)
    low = complete_rows([r for r in xs if r["income_group"] == "Low income"], need)
    sub = high + low
    if len(high) < 8 or len(low) < 8 or len(sub) < 20:
        return None
    y = col(sub, "account")
    Xc = np.column_stack([col(sub, c) for c in need[1:]])
    fit = ols(y, add_constant(Xc))
    cov = fit["cov_hc1"]
    df = fit["df"]
    beta = fit["beta"][1:]
    mh = np.array([float(np.mean(col(high, c))) for c in need[1:]])
    ml = np.array([float(np.mean(col(low, c))) for c in need[1:]])
    dx = mh - ml
    yh, yl = float(np.mean(col(high, "account"))), float(np.mean(col(low, "account")))
    gap = yh - yl
    contrib = beta * dx
    explained = float(np.sum(contrib))
    unexplained = gap - explained
    cov_b = cov[1:, 1:]
    inf_expl = coef_inference(explained, float(np.sqrt(max(dx @ cov_b @ dx, 0.0))), df)
    c_un = np.zeros(len(beta))
    # unexplained = gap - dx'beta; inference conditional on observed means: var = dx'cov dx
    inf_un = coef_inference(unexplained, float(np.sqrt(max(dx @ cov_b @ dx, 0.0))), df)
    comps = []
    for j, c in enumerate(need[1:]):
        se = float(np.sqrt(dx[j] ** 2 * cov[j + 1, j + 1]))
        comps.append({"variable": c, "mean_high": safe(mh[j]), "mean_low": safe(ml[j]),
                      "diff": safe(dx[j]), "beta": safe(beta[j]),
                      "contribution": safe(contrib[j]), "se": safe(se),
                      "share_of_gap": safe(contrib[j] / gap) if gap != 0 else None})
    return {"n_high": len(high), "n_low": len(low), "n": len(sub), "df": int(df),
            "mean_high": safe(yh), "mean_low": safe(yl), "gap": safe(gap),
            "explained": inf_expl, "unexplained": inf_un,
            "share_explained": safe(explained / gap) if gap != 0 else None,
            "components": comps, "r2": safe(fit["r2"]),
            "controls": need[1:]}


def gender_decomposition(group_rows, xs, outcome, group_covs, country_covs):
    """Stack women/men group rows and account for the gender gap in `outcome`.

    Contributions = pooled beta * (men mean - women mean) for each covariate. Two
    specifications are returned: `main` (group covariates + same-country controls) and
    `simple` (group covariates only). Country-level controls have a zero mean difference
    between women and men within the same country, so their contributions are zero by
    construction but they change the slopes of the group covariates. This is descriptive
    gap accounting, not a causal decomposition.
    """
    ctrl = {r["iso3"]: r for r in xs}
    idx = {(r["iso3"], r["group"]): r for r in group_rows}
    isos = sorted({r["iso3"] for r in group_rows})
    base = []
    for iso in isos:
        w, m = idx.get((iso, "women")), idx.get((iso, "men"))
        c = ctrl.get(iso)
        if not w or not m or not c:
            continue
        for g, r in (("women", w), ("men", m)):
            d = {"iso3": iso, "group": g, "y": fnum(r.get(outcome))}
            for v in group_covs:
                d[v] = fnum(r.get(v))
            for v in country_covs:
                d[v] = fnum(c.get(v))
            base.append(d)

    def fit_spec(covs):
        recs = complete_rows(base, ["y"] + covs)
        if len(recs) < 40:
            return None
        y = col(recs, "y")
        X = np.column_stack([np.ones(len(recs))] + [col(recs, v) for v in covs])
        iso = np.array([r["iso3"] for r in recs])
        fit = cluster_ols(y, X, iso, absorbed_k=0)
        beta = fit["beta"]
        cov = fit["cov_cluster"]
        df = fit["df_cluster"]
        women = [r for r in recs if r["group"] == "women"]
        men = [r for r in recs if r["group"] == "men"]
        mw = np.array([float(np.mean(col(women, v))) for v in covs])
        mm = np.array([float(np.mean(col(men, v))) for v in covs])
        yw = float(np.mean(col(women, "y")))
        ym = float(np.mean(col(men, "y")))
        gap = ym - yw
        contrib = beta[1:] * (mm - mw)
        explained = float(np.sum(contrib))
        unexplained = gap - explained
        cov_b = cov[1:, 1:]
        se_expl = float(np.sqrt(max((mm - mw) @ cov_b @ (mm - mw), 0.0)))
        inf_expl = coef_inference(explained, se_expl, df)
        inf_un = coef_inference(unexplained, se_expl, df)
        comps = []
        for j, v in enumerate(covs):
            se = float(np.sqrt((mm[j] - mw[j]) ** 2 * cov[j + 1, j + 1]))
            comps.append({"variable": v, "mean_women": safe(mw[j]), "mean_men": safe(mm[j]),
                          "diff_men_minus_women": safe(mm[j] - mw[j]), "beta": safe(beta[j + 1]),
                          "contribution": safe(contrib[j]), "se": safe(se),
                          "share_of_gap": safe(contrib[j] / gap) if gap != 0 else None})
        return {"n_records": len(recs), "n_countries": int(fit["G"]),
                "n_women": len(women), "n_men": len(men), "df_cluster": int(df),
                "mean_women": safe(yw), "mean_men": safe(ym), "gap": safe(gap),
                "explained": inf_expl, "unexplained": inf_un,
                "share_explained": safe(explained / gap) if gap != 0 else None,
                "components": comps, "covariates": covs,
                "pseudo_r2": safe(1.0 - float(np.sum(fit["resid"] ** 2)) /
                                  float(np.sum((y - y.mean()) ** 2)))}

    return {"outcome": outcome, "group_covariates": group_covs,
            "country_covariates": country_covs,
            "main": fit_spec(group_covs + country_covs),
            "simple": fit_spec(group_covs)}


# ------------------------------------------------------------------ main
def main() -> int:
    panel = read_rows("panel.csv")
    xs = read_rows("cross_section.csv")
    group_rows = read_rows("group_gaps.csv")
    ec = read_rows("economy_coverage.csv")
    lag = read_rows("coverage_lag.csv")
    inventory = json.loads(INVENTORY.read_text(encoding="utf-8"))
    inv_th = inventory.get("extreme_thresholds", {})
    norm_inv = {k: (v["op"], float(v["value"])) for k, v in inv_th.items()}
    if norm_inv != EXTREME_THRESHOLDS:
        raise RuntimeError("analysis EXTREME_THRESHOLDS differ from data_inventory.json")

    results = {
        "meta": {
            "study": "S31 global-financial-inclusion-resilience",
            "reference_year": REF_YEAR,
            "waves": WAVES,
            "panel_waves": PANEL_WAVES,
            "findex_real_economies": len(ec),
            "findex_2024_economies": len(xs),
            "findex_detail_2024_economies": sum(1 for r in xs if r.get("detail_module")),
            "raw_files": inventory["raw_files"],
            "raw_bytes": inventory["raw_bytes"],
            "panel_rows": len(panel),
            "group_rows_2024": len(group_rows),
            "economy_coverage_rows": len(ec),
            "coverage_lag_rows": len(lag),
        },
        "literature": {
            "little_data_book_2025_world_account_2024": 78.7,
            "little_data_book_2025_world_account_2021": 73.8,
            "little_data_book_2025_world_account_2011": 50.6,
            "little_data_book_2025_world_population_15plus_millions": 6042.7,
            "source": "The Little Data Book on Financial Inclusion 2025, World table (p. 2), "
                      "official World aggregate; not recomputed from the country-level CSV.",
        },
        "coverage": coverage_section(xs, ec, lag, panel, inventory),
        "gaps": gaps_section(group_rows, xs),
        "descriptives": descriptives_section(xs),
        "cross_section": cross_section_models(xs),
        "panel_fe": panel_models(panel),
        "nonlinear": nonlinear_models(xs),
        "mobile_vs_bank": mobile_vs_bank(xs),
        "decomposition": {
            "vulnerable_country_oaxaca": oaxaca_high_low(xs),
            "gender_account": gender_decomposition(
                group_rows, xs, "account", ["internet_findex", "mobile_phone"],
                ["log_gdp_pc", "internet_users", "mobile_subs", "urban_share"]),
            "gender_resilience": gender_decomposition(
                group_rows, xs, "emergency_easy",
                ["account", "internet_findex", "mobile_phone"],
                ["log_gdp_pc", "internet_users", "mobile_subs", "urban_share"]),
        },
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                   encoding="utf-8")
    print(json.dumps({"written": str(OUT.relative_to(ROOT)),
                      "bytes": OUT.stat().st_size,
                      "cross_section_models": len(results["cross_section"]["models"]),
                      "panel_models": len(results["panel_fe"]["models"]),
                      "nonlinear_pairs": len(results["nonlinear"]["pairs"]),
                      "mobile_vs_bank": len(results["mobile_vs_bank"]["models"])},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Study 30 (S30) empirical analysis: global public/external debt and fiscal distress.

Reads data/processed/{panel,cross_section,coverage}.csv and data/data_inventory.json,
writes results/analysis_results.json (deterministic, no timestamp, no RNG except
fixed-seed bootstrap).

Sections
  1. coverage      blind-spot / reporting-lag audit (from the inventory)
  2. descriptives  2023 cross-section descriptive statistics
  3. cross_section bivariate and adjusted associations (HC1), 2023 reference year
  4. panel_fe      two-way fixed-effects panel (2000-2023), country-clustered CR1
  5. nonlinear     quadratic and single-knot hinge (slope below / change / above), quartile slopes
  6. early_warning simple rules + L2 logistic, time-split out-of-sample, rolling-origin folds
  7. stress        observational (accounting-arithmetic) interest/growth/consolidation scenarios

All estimates are observational associations or predictive performance. No causal claim.
Usage: python3 src/analysis.py
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

from stats_utils import (add_constant, auroc, binary_metrics, bootstrap_auroc_ci, brier,
                         cluster_ols, coef_inference, fit_logistic, linear_combination_ci,
                         ols, standardize, twoway_demean, vif, youden_threshold)

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
OUT = ROOT / "results" / "analysis_results.json"

REF_YEAR = 2023
CONTROLS = ["log_gdp_pc", "pop_65plus", "trade_gdp", "log_pop"]
OUTCOMES = ["gov_health_gdp", "edu_gdp", "social_spend_gdp"]
PREDICTORS = ["gov_debt_gdp", "interest_gdp", "debt_service_exports", "interest_rev_pct", "ext_debt_gni"]
PANEL_OUTCOMES = ["gov_health_gdp", "edu_gdp", "social_spend_gdp"]
PANEL_PREDICTORS = ["gov_debt_gdp", "interest_gdp", "debt_service_exports", "interest_rev_pct"]

EVENTS = {
    "debt_surge": {
        "label": "Debt surge",
        "definition": "general government gross debt rises by >= 10 percentage points of GDP over the following 3 years (t to t+3)",
        "kind": "delta_ge", "var": "gov_debt_gdp", "threshold": 10.0,
    },
    "fiscal_deterioration": {
        "label": "Fiscal deterioration",
        "definition": "general government net lending/borrowing worsens by >= 3 percentage points of GDP over the following 3 years (t to t+3)",
        "kind": "delta_le", "var": "fiscal_balance_gdp", "threshold": -3.0,
    },
    "external_service_stress": {
        "label": "External debt-service stress",
        "definition": "total external debt service reaches >= 20% of exports of goods, services and primary income at t+3",
        "kind": "level_ge", "var": "debt_service_exports", "threshold": 20.0,
    },
    "high_debt_90": {
        "label": "High debt (>= 90% of GDP)",
        "definition": "general government gross debt reaches >= 90% of GDP at t+3",
        "kind": "level_ge", "var": "gov_debt_gdp", "threshold": 90.0,
    },
}
PRIMARY_EVENTS = ["debt_surge", "fiscal_deterioration", "external_service_stress"]

CORE_FEATURES = ["debt_level", "debt_change_3y", "fiscal_balance_gdp", "interest_gdp",
                 "gdp_growth_imf", "inflation_imf"]
EXTENDED_FEATURES = CORE_FEATURES + ["debt_service_exports", "ext_debt_gni",
                                     "reserves_to_debt_pct", "short_term_share"]
FEATURE_LABELS = {
    "debt_level": "Gross debt (% of GDP)",
    "debt_change_3y": "3-year change in gross debt (pp)",
    "fiscal_balance_gdp": "Fiscal balance (% of GDP)",
    "interest_gdp": "Interest paid on public debt (% of GDP)",
    "gdp_growth_imf": "Real GDP growth (%)",
    "inflation_imf": "Inflation (%)",
    "debt_service_exports": "External debt service (% of exports)",
    "ext_debt_gni": "External debt (% of GNI)",
    "reserves_to_debt_pct": "Reserves (% of external debt)",
    "short_term_share": "Short-term debt (% of external debt)",
}
RULES = [
    ("debt_gt_90", "Gross debt > 90% of GDP", "debt_level", ">", 90.0),
    ("debt_surge_gt_10", "3-year debt increase > 10 pp", "debt_change_3y", ">", 10.0),
    ("debt_service_gt_20", "External debt service > 20% of exports", "debt_service_exports", ">", 20.0),
    ("interest_rev_gt_10", "Interest payments > 10% of revenue", "interest_rev_pct", ">", 10.0),
    ("ext_debt_gt_60", "External debt > 60% of GNI", "ext_debt_gni", ">", 60.0),
]


def fnum(x):
    if x is None:
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def load_csv(name: str) -> list[dict]:
    with (PROC / name).open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        d = {}
        for k, v in r.items():
            if k in ("iso3", "country", "region", "income_group", "extreme_flag") or k.endswith("_status"):
                d[k] = v
            else:
                fv = fnum(v)
                d[k] = fv if fv is not None else (v if v != "" else None)
        out.append(d)
    return out


def load_panel() -> list[dict]:
    rows = load_csv("panel.csv")
    for r in rows:
        r["year"] = int(r["year"])
    return rows


def complete_mask(rows: list[dict], cols: list[str]) -> np.ndarray:
    return np.array([all(r.get(c) is not None for c in cols) for r in rows], dtype=bool)


def col(rows: list[dict], k: str) -> np.ndarray:
    return np.array([r[k] if r.get(k) is not None else np.nan for r in rows], dtype=float)


def summarize_vec(v: np.ndarray) -> dict:
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return {"n": 0}
    return {"n": int(len(v)), "mean": float(np.mean(v)), "sd": float(np.std(v, ddof=1)),
            "median": float(np.median(v)), "p25": float(np.quantile(v, 0.25)),
            "p75": float(np.quantile(v, 0.75)), "min": float(np.min(v)), "max": float(np.max(v))}


# ---------------------------------------------------------------- cross-section
def cross_section(xs: list[dict]) -> dict:
    out = {"outcome_availability": {}, "results": []}
    for o in OUTCOMES:
        v = col(xs, o)
        out["outcome_availability"][o] = {"n_available": int(np.isfinite(v).sum()),
                                          "mean": float(np.nanmean(v)) if np.isfinite(v).any() else None}
    for o in OUTCOMES:
        for p in PREDICTORS:
            need = [o, p]
            m0 = complete_mask(xs, need)
            need_adj = [o, p] + CONTROLS
            m1 = complete_mask(xs, need_adj)
            row = {"outcome": o, "predictor": p,
                   "n_outcome_available": int(np.isfinite(col(xs, o)).sum()),
                   "n_bivariate": int(m0.sum()), "n_model": int(m1.sum())}
            if m0.sum() > 5:
                sub = [r for r, ok in zip(xs, m0) if ok]
                y = col(sub, o)
                x = col(sub, p)
                fit = ols(y, add_constant(x[:, None]))
                inf = coef_inference(float(fit["beta"][1]), float(np.sqrt(fit["cov_hc1"][1, 1])), fit["df"])
                sd_x = float(np.std(x, ddof=1))
                inf["standardized_per_sd_x"] = inf["estimate"] * sd_x
                inf["standardized_ci_low"] = inf["ci_low"] * sd_x
                inf["standardized_ci_high"] = inf["ci_high"] * sd_x
                inf["r2"] = float(fit["r2"])
                inf["sd_x"] = sd_x
                row["bivariate"] = inf
            if m1.sum() > 10:
                sub = [r for r, ok in zip(xs, m1) if ok]
                y = col(sub, o)
                X = np.column_stack([col(sub, p)] + [col(sub, c) for c in CONTROLS])
                fit = ols(y, add_constant(X))
                cov = fit["cov_hc1"]
                inf = coef_inference(float(fit["beta"][1]), float(np.sqrt(cov[1, 1])), fit["df"])
                x = X[:, 0]
                sd_x = float(np.std(x, ddof=1))
                sd_y = float(np.std(y, ddof=1))
                inf["standardized_per_sd_x"] = inf["estimate"] * sd_x
                inf["standardized_ci_low"] = inf["ci_low"] * sd_x
                inf["standardized_ci_high"] = inf["ci_high"] * sd_x
                inf["standardized_sd_y"] = inf["estimate"] * sd_x / sd_y
                inf["sd_x"] = sd_x
                inf["sd_y"] = sd_y
                inf["r2"] = float(fit["r2"])
                inf["adj_r2"] = float(fit["adj_r2"])
                vifs = vif(X, [p] + CONTROLS)
                inf["vif_predictor"] = float(vifs[p])
                inf["vif"] = {k: float(val) for k, val in vifs.items()}
                row["adjusted"] = inf
                # sensitivity excluding extreme-flagged observations
                sub2 = [r for r in sub if r.get("extreme_flag") == "none"]
                if len(sub2) > 10:
                    y2 = col(sub2, o)
                    X2 = np.column_stack([col(sub2, p)] + [col(sub2, c) for c in CONTROLS])
                    fit2 = ols(y2, add_constant(X2))
                    inf2 = coef_inference(float(fit2["beta"][1]), float(np.sqrt(fit2["cov_hc1"][1, 1])), fit2["df"])
                    sd2 = float(np.std(X2[:, 0], ddof=1))
                    inf2["standardized_per_sd_x"] = inf2["estimate"] * sd2
                    inf2["standardized_ci_low"] = inf2["ci_low"] * sd2
                    inf2["standardized_ci_high"] = inf2["ci_high"] * sd2
                    inf2["n"] = int(fit2["n"])
                    row["adjusted_excl_extreme"] = inf2
            out["results"].append(row)
    return out


# ---------------------------------------------------------------- panel FE
def fe_model(rows: list[dict], outcome: str, predictor: str, controls: list[str],
             lag: int = 0, country_only: bool = False) -> dict | None:
    """Two-way (country + year) FE with country-clustered CR1 covariance.

    With lag>0 the predictor is the value in year t-lag (same row, earlier year).
    """
    by = {(r["iso3"], r["year"]): r for r in rows}
    recs = []
    for r in rows:
        pv = r.get(predictor)
        if lag > 0:
            prev = by.get((r["iso3"], r["year"] - lag))
            pv = prev.get(predictor) if prev else None
        if r.get(outcome) is None or pv is None or any(r.get(c) is None for c in controls):
            continue
        recs.append((r["iso3"], r["year"], r[outcome], pv, [r[c] for c in controls]))
    if len(recs) < 50:
        return None
    iso = np.array([x[0] for x in recs])
    yr = np.array([x[1] for x in recs])
    y = np.array([x[2] for x in recs], dtype=float)
    xpred = np.array([x[3] for x in recs], dtype=float)
    Xc = np.array([x[4] for x in recs], dtype=float)
    X = np.column_stack([xpred, Xc])
    if country_only:
        yt = y - np.array([y[iso == g].mean() for g in iso])
        Xt = np.column_stack([X[:, j] - np.array([X[iso == g, j].mean() for g in iso])
                              for j in range(X.shape[1])])
        absorbed = len(np.unique(iso))
    else:
        M = twoway_demean(np.column_stack([y, X]), iso, yr)
        yt, Xt = M[:, 0], M[:, 1:]
        absorbed = len(np.unique(iso)) + len(np.unique(yr)) - 1
    fit = cluster_ols(yt, Xt, iso, absorbed_k=absorbed)
    inf = coef_inference(float(fit["beta"][0]), float(np.sqrt(fit["cov_cluster"][0, 0])), fit["df_cluster"])
    tss = float(np.sum(yt ** 2))
    inf["r2_within"] = 1.0 - fit["rss"] / tss if tss > 0 else float("nan")
    sd_x = float(np.std(xpred, ddof=1))
    sd_y = float(np.std(y, ddof=1))
    inf["sd_x"] = sd_x
    inf["sd_y"] = sd_y
    inf["per_sd_x"] = inf["estimate"] * sd_x
    inf["per_sd_x_ci_low"] = inf["ci_low"] * sd_x
    inf["per_sd_x_ci_high"] = inf["ci_high"] * sd_x
    inf["sd_y_per_sd_x"] = inf["estimate"] * sd_x / sd_y
    inf["n"] = int(fit["n"])
    inf["n_countries"] = int(fit["G"])
    inf["df_cluster"] = int(fit["df_cluster"])
    inf["absorbed_fe"] = int(absorbed)
    inf["controls"] = controls
    inf["lag"] = lag
    inf["fe"] = "country" if country_only else "country+year"
    return inf


def panel_fe(panel: list[dict]) -> dict:
    out = {"results": [], "summary": {"n_rows_total": len(panel),
                                       "n_countries": len({r["iso3"] for r in panel}),
                                       "years": [min(r["year"] for r in panel), max(r["year"] for r in panel)]}}
    for o in PANEL_OUTCOMES:
        for p in PANEL_PREDICTORS:
            base = fe_model(panel, o, p, CONTROLS)
            if base is None:
                continue
            row = {"outcome": o, "predictor": p, "main": base}
            row["country_fe_only"] = fe_model(panel, o, p, CONTROLS, country_only=True)
            row["lagged_1y"] = fe_model(panel, o, p, CONTROLS, lag=1)
            # sensitivity excluding extreme-flagged country-years
            trimmed = [r for r in panel if r.get("extreme_flag") == "none"]
            row["excl_extreme"] = fe_model(trimmed, o, p, CONTROLS)
            out["results"].append(row)
    return out


# ---------------------------------------------------------------- nonlinear
def quadratic_fit(y, x, C):
    X = np.column_stack([x, x ** 2, C])
    fit = ols(y, add_constant(X))
    cov = fit["cov_hc1"]
    b1, b2 = float(fit["beta"][1]), float(fit["beta"][2])
    inf1 = coef_inference(b1, float(np.sqrt(cov[1, 1])), fit["df"])
    inf2 = coef_inference(b2, float(np.sqrt(cov[2, 2])), fit["df"])
    tp = -b1 / (2.0 * b2) if b2 != 0 else float("nan")
    # joint Wald test b1 = b2 = 0
    V = cov[1:3, 1:3]
    b = np.array([b1, b2])
    try:
        W = float(b @ np.linalg.inv(V) @ b)
        from scipy import stats as st
        p_joint = float(st.chi2.sf(W, 2))
    except np.linalg.LinAlgError:
        W, p_joint = float("nan"), float("nan")
    return {"linear": inf1, "quadratic": inf2, "turning_point": float(tp),
            "turning_point_in_range": bool(np.min(x) <= tp <= np.max(x)),
            "wald_joint": W, "p_joint": p_joint, "r2": float(fit["r2"]),
            "n": int(fit["n"]), "x_min": float(np.min(x)), "x_max": float(np.max(x))}


def hinge_fit(y, x, C, knots):
    """Single-knot continuous hinge: y = a + b1*x + b2*max(x-k,0) + C + e.

    Reports slope below (b1), slope change (b2) and slope above (b1+b2) with
    HC1 delta-method CIs (L-214). Knot chosen to minimise RSS.
    """
    best = None
    for k in knots:
        X = np.column_stack([x, np.maximum(x - k, 0.0), C])
        fit = ols(y, add_constant(X))
        if best is None or fit["rss"] < best[1]["rss"]:
            best = (float(k), fit)
    k, fit = best
    cov = fit["cov_hc1"]
    df = fit["df"]
    below = coef_inference(float(fit["beta"][1]), float(np.sqrt(cov[1, 1])), df)
    change = coef_inference(float(fit["beta"][2]), float(np.sqrt(cov[2, 2])), df)
    c = np.zeros(fit["beta"].size)
    c[1] = 1.0
    c[2] = 1.0
    above = linear_combination_ci(c, fit["beta"], cov, df)
    lin = ols(y, add_constant(np.column_stack([x, C])))
    return {"knot": k, "slope_below": below, "slope_change": change, "slope_above": above,
            "rss_linear": float(lin["rss"]), "rss_hinge": float(fit["rss"]),
            "r2_linear": float(lin["r2"]), "r2_hinge": float(fit["r2"]),
            "delta_r2": float(fit["r2"] - lin["r2"]), "n": int(fit["n"]),
            "knot_pct_rank": float(np.mean(x <= k) * 100.0)}


def quartile_slopes(y, x, C) -> list[dict]:
    qs = np.quantile(x, [0.25, 0.5, 0.75])
    out = []
    for qi in range(4):
        if qi == 0:
            m = x <= qs[0]
        elif qi == 3:
            m = x > qs[2]
        else:
            m = (x > qs[qi - 1]) & (x <= qs[qi])
        if m.sum() < 12:
            out.append({"quartile": qi + 1, "n": int(m.sum())})
            continue
        X = np.column_stack([x[m], C[m]])
        fit = ols(y[m], add_constant(X))
        inf = coef_inference(float(fit["beta"][1]), float(np.sqrt(fit["cov_hc1"][1, 1])), fit["df"])
        inf["quartile"] = qi + 1
        inf["n"] = int(m.sum())
        inf["x_range"] = [float(x[m].min()), float(x[m].max())]
        inf["mean_x"] = float(x[m].mean())
        out.append(inf)
    return out


def nonlinear(xs: list[dict]) -> dict:
    pairs = [("gov_health_gdp", "gov_debt_gdp"), ("edu_gdp", "gov_debt_gdp"),
             ("gov_health_gdp", "interest_gdp"), ("gov_health_gdp", "debt_service_exports"),
             ("social_spend_gdp", "gov_debt_gdp")]
    out = {"pairs": []}
    for o, p in pairs:
        rows = [r for r in xs if r.get(o) is not None and r.get(p) is not None
                and all(r.get(c) is not None for c in CONTROLS)]
        y = col(rows, o)
        x = col(rows, p)
        C = np.column_stack([col(rows, c) for c in CONTROLS])
        knots = np.quantile(x, np.linspace(0.10, 0.90, 33))
        knots = np.unique(np.round(knots, 6))
        res = {"outcome": o, "predictor": p, "n": len(rows), "x_sd": float(np.std(x, ddof=1)),
               "x_mean": float(np.mean(x)),
               "quadratic": quadratic_fit(y, x, C),
               "hinge": hinge_fit(y, x, C, knots),
               "quartile_slopes": quartile_slopes(y, x, C)}
        out["pairs"].append(res)
    return out


# ---------------------------------------------------------------- early warning
def build_event_rows(panel: list[dict]) -> dict:
    """One record per (iso, t) with t in 2000..2020, features at t and event labels at t+3."""
    by = {(r["iso3"], r["year"]): r for r in panel}
    isos = sorted({r["iso3"] for r in panel})
    recs = {e: [] for e in EVENTS}
    for iso in isos:
        for t in range(2000, 2021):
            cur = by.get((iso, t))
            fut = by.get((iso, t + 3))
            if cur is None or fut is None:
                continue
            prev3 = by.get((iso, t - 3))
            feat = {
                "year": t,
                "debt_level": cur.get("gov_debt_gdp"),
                "debt_change_3y": (cur.get("gov_debt_gdp") - prev3.get("gov_debt_gdp"))
                if (cur.get("gov_debt_gdp") is not None and prev3 is not None
                    and prev3.get("gov_debt_gdp") is not None) else None,
                "fiscal_balance_gdp": cur.get("fiscal_balance_gdp"),
                "interest_gdp": cur.get("interest_gdp"),
                "gdp_growth_imf": cur.get("gdp_growth_imf"),
                "inflation_imf": cur.get("inflation_imf"),
                "debt_service_exports": cur.get("debt_service_exports"),
                "ext_debt_gni": cur.get("ext_debt_gni"),
                "reserves_to_debt_pct": cur.get("reserves_to_debt_pct"),
                "short_term_share": cur.get("short_term_share"),
                "interest_rev_pct": cur.get("interest_rev_pct"),
            }
            for e, spec in EVENTS.items():
                var = spec["var"]
                v0, v3 = cur.get(var), fut.get(var)
                if v0 is None or v3 is None:
                    continue
                if spec["kind"] == "delta_ge":
                    label = int((v3 - v0) >= spec["threshold"])
                elif spec["kind"] == "delta_le":
                    label = int((v3 - v0) <= spec["threshold"])
                else:
                    label = int(v3 >= spec["threshold"])
                rec = dict(feat)
                rec["iso3"] = iso
                rec["y"] = label
                recs[e].append(rec)
    # extra features valid only for specific events
    return recs


def eval_rule(rows: list[dict], var: str, op: str, thr: float) -> dict:
    sub = [r for r in rows if r.get(var) is not None]
    if not sub:
        return {"n": 0}
    y = np.array([r["y"] for r in sub], dtype=int)
    s = np.array([r[var] for r in sub], dtype=float)
    pred = (s > thr).astype(int) if op == ">" else (s >= thr).astype(int)
    m = binary_metrics(y, pred)
    m["auroc"] = auroc(y, s)
    return m


def _standardize_fit(train, test, features):
    Xtr = np.array([[r[f] for f in features] for r in train], dtype=float)
    Xte = np.array([[r[f] for f in features] for r in test], dtype=float)
    mu = Xtr.mean(axis=0)
    sd = Xtr.std(axis=0, ddof=1)
    sd[sd == 0] = 1.0
    return (Xtr - mu) / sd, (Xte - mu) / sd


def roc_points(y, score, max_points: int = 61) -> dict:
    """ROC curve (FPR, TPR) points, thinned deterministically to <= max_points."""
    y = np.asarray(y, dtype=int).ravel()
    score = np.asarray(score, dtype=float).ravel()
    order = np.argsort(-score, kind="mergesort")
    ys = y[order]
    ss = score[order]
    tps = np.cumsum(ys)
    fps = np.cumsum(1 - ys)
    # keep only the last point of each tie group
    keep = np.r_[ss[1:] != ss[:-1], True]
    tpr = np.r_[0.0, tps[keep] / max(tps[-1], 1)]
    fpr = np.r_[0.0, fps[keep] / max(fps[-1], 1)]
    if len(fpr) > max_points:
        idx = np.unique(np.round(np.linspace(0, len(fpr) - 1, max_points)).astype(int))
        fpr, tpr = fpr[idx], tpr[idx]
    return {"fpr": [float(v) for v in fpr], "tpr": [float(v) for v in tpr]}


def _logistic_eval(train, test, features, l2: float) -> dict:
    ytr = np.array([r["y"] for r in train], dtype=int)
    yte = np.array([r["y"] for r in test], dtype=int)
    Ztr, Zte = _standardize_fit(train, test, features)
    fit = fit_logistic(add_constant(Ztr), ytr, l2=l2)
    pte = fit["p"] if False else 1.0 / (1.0 + np.exp(-np.clip(
        np.column_stack([np.ones(len(Zte)), Zte]) @ fit["beta"], -35, 35)))
    ptr = 1.0 / (1.0 + np.exp(-np.clip(
        np.column_stack([np.ones(len(Ztr)), Ztr]) @ fit["beta"], -35, 35)))
    thr = youden_threshold(ytr, ptr)
    met = binary_metrics(yte, (pte >= thr).astype(int))
    met["auroc"] = auroc(yte, pte)
    met["threshold"] = float(thr)
    met["brier"] = brier(yte, pte)
    met["n_train"] = int(len(ytr))
    met["n_events_train"] = int(ytr.sum())
    met["beta"] = {f: float(b) for f, b in zip(features, fit["beta"][1:])}
    return {"metrics": met, "pte": pte, "yte": yte, "ptr": ptr, "ytr": ytr}


def logistic_pipeline(rows: list[dict], features: list[str], l2: float = 1.0) -> dict:
    sub = [r for r in rows if all(r.get(f) is not None for f in features)]
    out = {"features": features, "l2": l2, "n_complete": len(sub)}
    if len(sub) < 100 or len({r["y"] for r in sub}) < 2:
        return out
    # primary time split: train t <= 2012, test t >= 2013
    train = [r for r in sub if r["year"] <= 2012]
    test = [r for r in sub if r["year"] >= 2013]
    ytr = np.array([r["y"] for r in train], dtype=int)
    yte = np.array([r["y"] for r in test], dtype=int)
    prim = _logistic_eval(train, test, features, l2)
    mp = prim["metrics"]
    ci = bootstrap_auroc_ci(prim["yte"], prim["pte"])
    out["primary_split"] = {
        "train_years": [2000, 2012], "test_years": [2013, 2020],
        "n_train": int(len(train)), "n_events_train": int(ytr.sum()),
        "n_test": int(len(test)), "n_events_test": int(yte.sum()),
        "auroc": mp["auroc"], "auroc_ci_low": ci["ci_low"], "auroc_ci_high": ci["ci_high"],
        "threshold": mp["threshold"], "sensitivity": mp["sensitivity"],
        "specificity": mp["specificity"], "false_alarm_rate": mp["false_alarm_rate"],
        "precision": mp["precision"], "brier": mp["brier"], "tp": mp["tp"], "fp": mp["fp"],
        "fn": mp["fn"], "tn": mp["tn"],
        "beta_std": prim["metrics"]["beta"],
        "roc": roc_points(prim["yte"], prim["pte"]),
    }
    # in-sample (apparent) fit on all data
    Zall = np.array([[r[f] for f in features] for r in sub], dtype=float)
    mu, sd = Zall.mean(axis=0), Zall.std(axis=0, ddof=1)
    sd[sd == 0] = 1.0
    fit_all = fit_logistic(add_constant((Zall - mu) / sd), np.array([r["y"] for r in sub]))
    out["in_sample"] = {"auroc": auroc(np.array([r["y"] for r in sub]), fit_all["p"])}
    # rolling-origin folds
    folds = []
    oos_p, oos_y, oos_year = [], [], []
    for cut, te_lo, te_hi in [(2008, 2009, 2012), (2012, 2013, 2016), (2016, 2017, 2020)]:
        tr = [r for r in sub if r["year"] <= cut]
        te = [r for r in sub if te_lo <= r["year"] <= te_hi]
        if len(tr) < 50 or len(te) < 20 or len({r["y"] for r in tr}) < 2 or len({r["y"] for r in te}) < 2:
            folds.append({"train_end": cut, "test_years": [te_lo, te_hi], "skipped": True})
            continue
        ev = _logistic_eval(tr, te, features, l2)
        mm = ev["metrics"]
        folds.append({"train_end": cut, "test_years": [te_lo, te_hi], "n_test": mm["n"],
                      "n_events_test": mm["n_events"], "auroc": mm["auroc"],
                      "sensitivity": mm["sensitivity"], "specificity": mm["specificity"],
                      "false_alarm_rate": mm["false_alarm_rate"], "brier": mm["brier"]})
        oos_p.extend(ev["pte"].tolist())
        oos_y.extend(ev["yte"].tolist())
        oos_year.extend([r["year"] for r in te])
    oos_p, oos_y = np.array(oos_p), np.array(oos_y)
    out["folds"] = folds
    if len(oos_y) > 0 and len(set(oos_y.tolist())) == 2:
        ci_o = bootstrap_auroc_ci(oos_y, oos_p)
        out["pooled_oos"] = {"n": int(len(oos_y)), "n_events": int(oos_y.sum()),
                             "auroc": auroc(oos_y, oos_p),
                             "auroc_ci_low": ci_o["ci_low"], "auroc_ci_high": ci_o["ci_high"],
                             "brier": brier(oos_y, oos_p)}
        # non-overlapping test years (every third year) as an overlap sensitivity
        nonov = np.array([(y - 2009) % 3 == 0 for y in oos_year], dtype=bool)
        if nonov.sum() > 10 and len(set(oos_y[nonov].tolist())) == 2:
            out["nonoverlap_oos"] = {"n": int(nonov.sum()), "n_events": int(oos_y[nonov].sum()),
                                     "auroc": auroc(oos_y[nonov], oos_p[nonov])}
    # penalty sensitivity on the primary split
    sens = {}
    for lam in (0.1, 10.0):
        try:
            ev = _logistic_eval(train, test, features, lam)
            sens[str(lam)] = {"auroc": ev["metrics"]["auroc"], "brier": ev["metrics"]["brier"]}
        except Exception:  # noqa: BLE001
            pass
    out["penalty_sensitivity"] = sens
    return out


def early_warning(panel: list[dict]) -> dict:
    recs = build_event_rows(panel)
    out = {"events": {}, "rules": {}, "logistic": {}, "features_labels": FEATURE_LABELS,
           "core_features": CORE_FEATURES, "extended_features": EXTENDED_FEATURES}
    for e, spec in EVENTS.items():
        rows = recs[e]
        y = np.array([r["y"] for r in rows], dtype=int) if rows else np.array([])
        out["events"][e] = {"label": spec["label"], "definition": spec["definition"],
                            "n_obs": int(len(rows)), "n_events": int(y.sum()) if len(y) else 0,
                            "event_rate_pct": float(100.0 * y.mean()) if len(y) else None,
                            "years": [int(min(r["year"] for r in rows)), int(max(r["year"] for r in rows))] if rows else None}
        # rules: full period and test period (t >= 2013)
        rules_all, rules_test = [], []
        for rid, desc, var, op, thr in RULES:
            m_all = eval_rule(rows, var, op, thr)
            if m_all.get("n", 0) > 0:
                m_all.update({"rule": rid, "description": desc, "var": var, "threshold": thr})
                rules_all.append(m_all)
            m_te = eval_rule([r for r in rows if r["year"] >= 2013], var, op, thr)
            if m_te.get("n", 0) > 0:
                m_te.update({"rule": rid, "description": desc, "var": var, "threshold": thr})
                rules_test.append(m_te)
        out["rules"][e] = {"full": rules_all, "test_2013_2020": rules_test}
        # logistic core and extended
        out["logistic"][e] = {
            "core": logistic_pipeline(rows, CORE_FEATURES),
            "extended": logistic_pipeline(rows, EXTENDED_FEATURES),
        }
    return out


# ---------------------------------------------------------------- stress scenarios
def debt_path(d0: float, i: float, real_g: float, infl: float, pb: float, years: int = 5) -> float:
    """Mechanical debt arithmetic: d_{t+1} = d_t*(1+i)/(1+g_nom) - pb (all in percent)."""
    d = d0
    for _ in range(years):
        g_nom = 100.0 * ((1.0 + real_g / 100.0) * (1.0 + infl / 100.0) - 1.0)
        d = d * (1.0 + i / 100.0) / (1.0 + g_nom / 100.0) - pb
    return d


def stress(xs: list[dict]) -> dict:
    need = ["gov_debt_gdp", "interest_gdp", "gdp_growth_imf", "inflation_imf", "primary_balance_gdp"]
    rows = [r for r in xs if all(r.get(k) is not None for k in need)]
    out = {"n_available": len(rows), "need": need}
    if not rows:
        return out
    d = col(rows, "gov_debt_gdp")
    i = col(rows, "effective_rate_pct")
    g = col(rows, "gdp_growth_imf")
    pi = col(rows, "inflation_imf")
    pb = col(rows, "primary_balance_gdp")
    rg = col(rows, "r_minus_g")
    out["distributions"] = {
        "debt": summarize_vec(d), "effective_rate": summarize_vec(i),
        "real_growth": summarize_vec(g), "inflation": summarize_vec(pi),
        "primary_balance": summarize_vec(pb), "r_minus_g": summarize_vec(rg),
        "share_r_minus_g_positive_pct": float(100.0 * np.mean(rg > 0)),
    }

    def group_stats(mask, label):
        if mask.sum() < 5:
            return None
        d0, ii, gg, pp, bb, rr = float(np.median(d[mask])), float(np.median(i[mask])), \
            float(np.median(g[mask])), float(np.median(pi[mask])), float(np.median(pb[mask])), \
            float(np.median(rg[mask]))
        base = debt_path(d0, ii, gg, pp, bb, 5)
        scen = {
            "baseline": {"d5": base, "change_pp": base - d0},
            "rate_plus_2pp": {"d5": debt_path(d0, ii + 2.0, gg, pp, bb), "change_pp": debt_path(d0, ii + 2.0, gg, pp, bb) - base,
                              "vs_baseline_pp": debt_path(d0, ii + 2.0, gg, pp, bb) - base},
            "growth_minus_1pp": {"d5": debt_path(d0, ii, gg - 1.0, pp, bb), "change_pp": debt_path(d0, ii, gg - 1.0, pp, bb) - d0,
                                 "vs_baseline_pp": debt_path(d0, ii, gg - 1.0, pp, bb) - base},
            "both": {"d5": debt_path(d0, ii + 2.0, gg - 1.0, pp, bb),
                     "change_pp": debt_path(d0, ii + 2.0, gg - 1.0, pp, bb) - d0,
                     "vs_baseline_pp": debt_path(d0, ii + 2.0, gg - 1.0, pp, bb) - base},
            "consolidation_plus_1pp": {"d5": debt_path(d0, ii, gg, pp, bb + 1.0),
                                       "change_pp": debt_path(d0, ii, gg, pp, bb + 1.0) - d0,
                                       "vs_baseline_pp": debt_path(d0, ii, gg, pp, bb + 1.0) - base},
        }
        # extra annual interest bill of a +2pp rate shock on the 2023 debt stock
        extra_interest_pp = 0.02 * d0
        gnom = 100.0 * ((1.0 + gg / 100.0) * (1.0 + pp / 100.0) - 1.0)
        stab_pb = d0 * (ii - gnom) / (100.0 + gnom)
        return {"label": label, "n": int(mask.sum()), "debt_2023": d0, "effective_rate": ii,
                "real_growth": gg, "inflation": pp, "nominal_growth": gnom,
                "r_minus_g": rr, "primary_balance": bb, "scenarios": scen,
                "extra_interest_2pp_pp_gdp": extra_interest_pp,
                "stabilizing_primary_balance": stab_pb}

    groups = {}
    groups["all"] = group_stats(np.ones(len(rows), dtype=bool), "All economies with complete stress inputs")
    groups["high_debt_ge_90"] = group_stats(d >= 90.0, "Economies with gross debt >= 90% of GDP")
    groups["moderate_debt_60_90"] = group_stats((d >= 60.0) & (d < 90.0), "Gross debt 60-90% of GDP")
    groups["low_debt_lt_60"] = group_stats(d < 60.0, "Gross debt < 60% of GDP")
    out["groups"] = groups
    # observed distribution of the 2023 debt ratio for context
    out["debt_2023_open_economies"] = summarize_vec(col(xs, "gov_debt_gdp"))
    return out


# ---------------------------------------------------------------- descriptives
def descriptives(xs: list[dict]) -> dict:
    keys = ["gov_debt_gdp", "ext_debt_gni", "interest_gdp", "debt_service_exports",
            "interest_rev_pct", "short_term_share", "reserves_to_debt_pct", "gov_health_gdp",
            "edu_gdp", "social_spend_gdp", "health_exp_gdp", "effective_rate_pct",
            "r_minus_g", "gdp_pc_usd", "gdp_growth_imf", "inflation_imf", "fiscal_balance_gdp",
            "primary_balance_gdp", "gov_rev_gdp", "gov_exp_gdp", "tax_gdp", "trade_gdp",
            "pop_65plus", "population", "debt_service_gni", "reserves_months"]
    out = {}
    for k in keys:
        out[k] = summarize_vec(col(xs, k))
    out["_n_economies"] = len(xs)
    return out


def main() -> None:
    inv = json.loads((ROOT / "data" / "data_inventory.json").read_text(encoding="utf-8"))
    panel = load_panel()
    xs = load_csv("cross_section.csv")
    results = {
        "study": "S30 sovereign-debt-fiscal-distress",
        "ref_year": REF_YEAR,
        "data": {
            "n_economies": inv["analysis_population"]["n_economies"],
            "n_panel_rows": inv["panel"]["n_rows"],
            "panel_years": inv["panel"]["years"],
            "n_raw_sources": inv["raw_sources"],
            "raw_bytes": inv["raw_bytes"],
            "raw_manifest_sha256": inv["raw_manifest_sha256"],
            "coverage": inv["coverage"],
            "quality_rules": inv["quality_rules"],
            "extreme_flag_rule": inv["extreme_flag_rule"],
            "probed_failures": inv["probed_failures"],
            "cross_section_n": {k: v for k, v in inv["cross_section_n"].items()
                                if k in ("gov_debt_gdp", "ext_debt_gni", "interest_gdp", "debt_service_exports",
                                         "interest_rev_pct", "gov_health_gdp", "edu_gdp", "social_spend_gdp",
                                         "reserves_to_debt_pct", "effective_rate_pct", "r_minus_g")},
        },
        "descriptives": descriptives(xs),
        "cross_section": cross_section(xs),
        "panel_fe": panel_fe(panel),
        "nonlinear": nonlinear(xs),
        "early_warning": early_warning(panel),
        "stress": stress(xs),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
                   encoding="utf-8")
    print("wrote", OUT.relative_to(ROOT))
    # console summary
    cs = results["cross_section"]["results"]
    for r in cs:
        if "adjusted" in r:
            a = r["adjusted"]
            print(f"XS {r['outcome']:18s} ~ {r['predictor']:22s} adj b={a['estimate']:7.3f} "
                  f"[{a['ci_low']:7.3f},{a['ci_high']:7.3f}] n={r['n_model']} std={a['standardized_per_sd_x']:7.3f}")
    for r in results["panel_fe"]["results"]:
        m = r["main"]
        print(f"FE {r['outcome']:18s} ~ {r['predictor']:22s} b={m['estimate']:7.3f} "
              f"[{m['ci_low']:7.3f},{m['ci_high']:7.3f}] n={m['n']} G={m['n_countries']}")
    for e in PRIMARY_EVENTS:
        ev = results["early_warning"]["events"][e]
        lc = results["early_warning"]["logistic"][e]["core"]
        le = results["early_warning"]["logistic"][e]["extended"]
        print(f"EW {e:24s} n={ev['n_obs']} events={ev['n_events']} ({ev['event_rate_pct']:.1f}%) "
              f"coreOOS={lc.get('primary_split',{}).get('auroc',float('nan')):.3f} "
              f"extOOS={le.get('primary_split',{}).get('auroc',float('nan')):.3f}")
    print("stress n:", results["stress"]["n_available"])
    print("done")


if __name__ == "__main__":
    main()

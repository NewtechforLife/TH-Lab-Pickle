#!/usr/bin/env python3
"""Empirical analysis pipeline for Study 29 (deterministic, CPU-only, numpy/scipy).

Reads data/processed/*.csv + data/data_inventory.json and writes
results/analysis_results.json (the single source of every number in the paper).

Analyses
  A. descriptives / sample composition (2023 cross-section, 217 economies)
  B. RQ1 demographic transition speed (UN WPP 2024 via OWID, 1950-2100):
     7% -> 14% -> 20% crossings, Korea's position, income aggregates
  C. RQ1 data blind spots: coverage of fiscal, health and labour series by income
     group and region (country count and population weighted)
  D. RQ2 cross-country associations (2023 cross-section, OLS HC1):
     old-age dependency / 65+ share -> health spending, public share, growth, tax,
     IMF debt and revenue, female labour force participation, with region FE,
     population weights, outlier trimming and income strata; VIF
  E. RQ2 nonlinearity: restricted cubic spline (10/50/90 knots), quartile slopes,
     median-knot piecewise hinge
  F. RQ3 cushion levers: female labour force participation, fertility and life
     expectancy -> dependency and fiscal outcomes; observational association
     scenarios (lowest quartile -> median for FLFP/fertility, top quartile -> median
     for life expectancy), linear and spline, adjusted, marginal and population
     weighted; missing-indicator sensitivity
  G. RQ2/RQ3 panel: two-way (country + year) and country fixed-effects models,
     2000-2023, cluster-robust (country) standard errors

Usage: python3 src/analysis.py
"""
from __future__ import annotations

import collections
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
CTRL_FULL = ["log_gdp", "urban_pct", "log_pop"]
CTRL_NAMES = {"log_gdp": "log GDP per capita (PPP, constant 2021 int. $)",
              "urban_pct": "urban population share",
              "log_pop": "log population"}

OUTCOMES = ["health_exp_gdp", "gov_health_gdp", "pub_health_share", "oop_health_pct",
            "gdp_growth", "tax_gdp", "gov_debt_gdp", "gov_rev_gdp", "gov_exp_gdp",
            "flfp", "lfp_total", "emp_ratio"]
PREDICTORS = ["old_dep", "pop_65plus"]
LEVERS = ["flfp", "fertility", "life_exp"]
LEVER_OUTCOMES = ["old_dep", "total_dep", "health_exp_gdp", "gdp_growth", "tax_gdp",
                  "gov_debt_gdp"]
INCOME_ORDER = ["High income", "Upper middle income", "Lower middle income", "Low income"]
INCOME_SHORT = {"High income": "High", "Upper middle income": "Upper-middle",
                "Lower middle income": "Lower-middle", "Low income": "Low"}
THRESHOLDS = (7, 14, 20)


def read_csv(name: str) -> list[dict]:
    return list(csv.DictReader((PROC / name).open(encoding="utf-8")))


def fl(row: dict, key: str):
    v = row.get(key)
    if v is None or v == "":
        return None
    return float(v)


def complete(rows: list[dict], cols: list[str]) -> list[dict]:
    return [r for r in rows if all(fl(r, c) is not None for c in cols)]


def infer(model: dict, y_sd: float | None = None) -> dict:
    """Inference block for coefficient index 1 (the standardised predictor)."""
    ci = su.ci_from_cov(model["beta"], model["cov_hc1"], 1, model["df"])
    out = {"estimate": round(ci["estimate"], 4), "se": round(ci["se"], 4),
           "t": round(ci["t"], 4), "p": round(ci["p"], 6),
           "ci_low": round(ci["ci_low"], 4), "ci_high": round(ci["ci_high"], 4),
           "df": int(ci["df"])}
    if y_sd and y_sd > 0:
        out["std_estimate"] = round(ci["estimate"] / y_sd, 4)
        out["std_ci_low"] = round(ci["ci_low"] / y_sd, 4)
        out["std_ci_high"] = round(ci["ci_high"] / y_sd, 4)
    return out


def design_matrix(data: list[dict], xcol: str, ctrls: list[str], region: bool = False,
                  missing_indicator: bool = False):
    """Standardised predictor + standardised controls (+ region dummies)."""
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
    y_raw = np.array([fl(r, ycol) for r in data], dtype=float)
    y_sd = float(y_raw.std(ddof=1)) if y_raw.size > 1 else None
    X, names, meta = design_matrix(data, xcol, ctrls, region=region,
                                   missing_indicator=missing_indicator)
    w = None
    if weights == "population":
        w = np.array([fl(r, "population") for r in data], dtype=float)
    m = su.ols(y_raw, X, weights=w)
    kept = len(data)
    if drop_outliers:
        sr = su.studentized_residuals(m)
        cd = su.cooks_distance(m)
        n = len(y_raw)
        keep = (np.abs(sr) <= 3.0) & (cd <= 4.0 / n)
        kept = int(keep.sum())
        m = su.ols(y_raw[keep], X[keep])
    res = infer(m, y_sd)
    res.update({"n": int(kept), "r2": round(float(m["r2"]), 4),
                "adj_r2": round(float(m["adj_r2"]), 4)})
    res["controls"] = ctrls + (["region FE"] if region else [])
    if weights:
        res["weights"] = weights
    res["x_mean"] = round(meta["x_mean"], 4)
    res["x_sd"] = round(meta["x_sd"], 4)
    res["y_sd"] = round(y_sd, 4) if y_sd is not None else None
    if missing_indicator:
        res["n_missing_indicator"] = int(meta.get("n_missing", 0))
    return res


def model_specs() -> dict:
    return {
        "bivar": dict(ctrls=[], label="Bivariate (no controls)"),
        "adj": dict(ctrls=CTRL_FULL, label="Adjusted (log GDP pc, urbanisation, log population)"),
        "adj_region": dict(ctrls=CTRL_FULL, region=True, label="Adjusted + region fixed effects"),
        "adj_popw": dict(ctrls=CTRL_FULL, weights="population", label="Adjusted, population-weighted"),
        "adj_noout": dict(ctrls=CTRL_FULL, drop_outliers=True,
                          label="Adjusted, outliers removed (|studentised|>3 or Cook's D>4/n)"),
        "low_mid": dict(ctrls=CTRL_FULL, subset="low_mid", label="Adjusted, low + lower-middle income"),
        "up_high": dict(ctrls=CTRL_FULL, subset="up_high", label="Adjusted, upper-middle + high income"),
    }


def subset_rows(rows: list[dict], kind: str | None) -> list[dict]:
    if kind is None:
        return rows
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
# B. RQ1 demographic transition speed
# ------------------------------------------------------------------------------
def _fnum(v):
    return None if v in (None, "") else float(v)


def _inm(v):
    return None if v in (None, "") else int(float(v))


def transition(cs: list[dict], un: list[dict], agg: list[dict], inv: dict) -> dict:
    countries = []
    for r in un:
        countries.append({
            "iso3": r["iso3"], "country": r["country"], "income_group": r["income_group"],
            "region": r["region"],
            "share65_2000": _fnum(r["share65_2000"]), "share65_2023": _fnum(r["share65_2023"]),
            "share65_2050_proj": _fnum(r["share65_2050_proj"]),
            "median_age_2023": _fnum(r["median_age_2023"]),
            "year7": _inm(r["year7"]), "year14": _inm(r["year14"]), "year20": _inm(r["year20"]),
            "year7_projected": _inm(r["year7_projected"]),
            "year14_projected": _inm(r["year14_projected"]),
            "year20_projected": _inm(r["year20_projected"]),
            "speed_7_14": _inm(r["speed_7_14"]), "speed_14_20": _inm(r["speed_14_20"]),
        })
    by_iso = {c["iso3"]: c for c in countries}

    obs714 = sorted([c for c in countries if c["speed_7_14"] is not None
                     and c["year14_projected"] == 0], key=lambda c: (c["speed_7_14"], c["iso3"]))
    speeds = [c["speed_7_14"] for c in obs714]
    pop23 = {r["iso3"]: _fnum(r["population"]) for r in cs}
    big = [c for c in obs714 if (pop23.get(c["iso3"]) or 0) >= 1e6]
    kor_rank = 1 + sum(1 for c in obs714 if c["speed_7_14"] < by_iso["KOR"]["speed_7_14"])
    kor_rank_big = 1 + sum(1 for c in big if c["speed_7_14"] < by_iso["KOR"]["speed_7_14"])
    fastest = [{"iso3": c["iso3"], "country": c["country"], "speed_7_14": c["speed_7_14"],
                "year7": c["year7"], "year14": c["year14"],
                "population_2023": pop23.get(c["iso3"])} for c in obs714[:8]]
    fastest_big = [{"iso3": c["iso3"], "country": c["country"], "speed_7_14": c["speed_7_14"]}
                   for c in big[:8]]
    obs1420 = sorted([c for c in countries if c["speed_14_20"] is not None
                      and c["year20_projected"] == 0], key=lambda c: (c["speed_14_20"], c["iso3"]))

    def _q(v):
        return {"n": len(v), "median": float(np.median(v)), "q25": float(np.quantile(v, 0.25)),
                "q75": float(np.quantile(v, 0.75)), "min": int(min(v)), "max": int(max(v))}

    headline = {}
    for iso in ("KOR", "JPN", "DEU", "CHN", "IND", "USA"):
        c = by_iso[iso]
        headline[iso] = {k: c[k] for k in ("iso3", "country", "income_group", "share65_2000",
                                           "share65_2023", "share65_2050_proj",
                                           "median_age_2023", "year7", "year14", "year20",
                                           "speed_7_14", "speed_14_20")}
    world = next(a for a in agg if a["aggregate"] == "World")
    headline["WORLD"] = {"iso3": "WORLD", "country": "World",
                         "share65_2000": _fnum(world["share65_2000"]),
                         "share65_2023": _fnum(world["share65_2023"]),
                         "share65_2050_proj": _fnum(world["share65_2050_proj"]),
                         "year7": _inm(world["year7"]), "year14": _inm(world["year14"]),
                         "year20": _inm(world["year20"]),
                         "speed_7_14": (_inm(world["year14"]) - _inm(world["year7"])
                                        if world["year14"] and world["year7"] else None),
                         "speed_14_20": (_inm(world["year20"]) - _inm(world["year14"])
                                         if world["year20"] and world["year14"] else None)}

    aggregates = [{"aggregate": a["aggregate"], "share65_2000": _fnum(a["share65_2000"]),
                   "share65_2023": _fnum(a["share65_2023"]),
                   "share65_2050_proj": _fnum(a["share65_2050_proj"]),
                   "year7": _inm(a["year7"]), "year14": _inm(a["year14"]),
                   "year20": _inm(a["year20"]),
                   "speed_7_14": (_inm(a["year14"]) - _inm(a["year7"])
                                  if a["year14"] and a["year7"] else None)}
                  for a in agg]

    # income groups in the 2023 cross-section (population-weighted and unweighted)
    by_income = []
    for g in INCOME_ORDER:
        rows = [r for r in cs if r["income_group"] == g]
        pop = np.array([fl(r, "population") for r in rows], dtype=float)
        s65 = np.array([fl(r, "pop_65plus") for r in rows], dtype=float)
        od = np.array([fl(r, "old_dep") for r in rows], dtype=float)
        un_rows = [by_iso[r["iso3"]] for r in rows if r["iso3"] in by_iso]
        sp = [c["speed_7_14"] for c in un_rows if c["speed_7_14"] is not None
              and c["year14_projected"] == 0]
        by_income.append({
            "group": g, "n_countries": len(rows),
            "share65_mean_unweighted": round(float(s65.mean()), 2),
            "share65_pop_weighted": round(float((s65 * pop).sum() / pop.sum()), 2),
            "old_dep_mean": round(float(od.mean()), 2),
            "old_dep_pop_weighted": round(float((od * pop).sum() / pop.sum()), 2),
            "n_ge20_2023": int((s65 >= 20).sum()),
            "pct_ge20_2023": round(100.0 * float((s65 >= 20).mean()), 1),
            "n_ge20_2050_proj": int(sum(1 for c in un_rows if c["share65_2050_proj"] is not None
                                        and c["share65_2050_proj"] >= 20)),
            "n_speed_observed": len(sp),
            "median_speed_7_14": round(float(np.median(sp)), 1) if sp else None,
            "population_2023": int(round(float(pop.sum()))),
        })

    # threshold counts (UN WPP series, 215 countries)
    def _ge(th, key="share65_2023"):
        return sum(1 for c in countries if c[key] is not None and c[key] >= th)

    threshold_counts = {
        "n_countries": len(countries),
        "ge7_2023": _ge(7), "ge14_2023": _ge(14), "ge20_2023": _ge(20),
        "ge20_2050_proj": _ge(20, "share65_2050_proj"),
        "ge14_2050_proj": _ge(14, "share65_2050_proj"),
        "crossed7_by_2023": sum(1 for c in countries if c["year7"] is not None and c["year7"] <= 2023),
        "crossed14_by_2023": sum(1 for c in countries if c["year14"] is not None and c["year14"] <= 2023),
        "crossed20_by_2023": sum(1 for c in countries if c["year20"] is not None and c["year20"] <= 2023),
        "never_reach14_by_2100": sum(1 for c in countries if c["year14"] is None),
        "never_reach20_by_2100": sum(1 for c in countries if c["year20"] is None),
    }
    # share of world population living in a country already at >= 20% in 2023 (UN WPP)
    tot_pop = sum(pop23.get(c["iso3"]) or 0.0 for c in countries)
    pop20 = sum(pop23.get(c["iso3"]) or 0.0 for c in countries
                if c["share65_2023"] is not None and c["share65_2023"] >= 20)
    pop7 = sum(pop23.get(c["iso3"]) or 0.0 for c in countries
               if c["share65_2023"] is not None and c["share65_2023"] >= 7)
    threshold_counts["population_share_ge20_2023"] = round(100.0 * pop20 / tot_pop, 2)
    threshold_counts["population_share_ge7_2023"] = round(100.0 * pop7 / tot_pop, 2)

    # WB 2023 cross-check for Korea and top countries
    cs_sorted = sorted(cs, key=lambda r: -(fl(r, "pop_65plus") or 0))
    top_65 = [{"iso3": r["iso3"], "country": r["country"], "income_group": r["income_group"],
               "pop_65plus": round(fl(r, "pop_65plus"), 2), "old_dep": round(fl(r, "old_dep"), 2)}
              for r in cs_sorted[:8]]
    latest_wb = next(r for r in cs if r["iso3"] == "KOR")

    return {
        "headline_countries": headline,
        "aggregates": aggregates,
        "by_income_2023": by_income,
        "threshold_counts": threshold_counts,
        "speed_7_14": {"n_observed": len(speeds), **(_q(speeds) if speeds else {}),
                       "fastest": fastest, "fastest_pop_ge_1m": fastest_big,
                       "n_pop_ge_1m": len(big),
                       "korea_speed": by_iso["KOR"]["speed_7_14"],
                       "korea_rank": kor_rank, "korea_rank_pop_ge_1m": kor_rank_big},
        "speed_14_20": {"n_observed": len(obs1420),
                        **(_q([c["speed_14_20"] for c in obs1420]) if obs1420 else {}),
                        "n_shorter_than_first_leg": sum(
                            1 for c in obs1420
                            if c["speed_7_14"] is not None and c["speed_14_20"] < c["speed_7_14"]),
                        "fastest": [{"iso3": c["iso3"], "speed_14_20": c["speed_14_20"]}
                                    for c in obs1420[:5]]},
        "korea_wb_2023": {"pop_65plus": round(fl(latest_wb, "pop_65plus"), 2),
                          "old_dep": round(fl(latest_wb, "old_dep"), 2),
                          "total_dep": round(fl(latest_wb, "total_dep"), 2),
                          "fertility": round(fl(latest_wb, "fertility"), 2),
                          "life_exp": round(fl(latest_wb, "life_exp"), 2)},
        "top_pop65_2023": top_65,
        "cross_check_share65": inv["cross_checks"]["un_wpp_vs_wb_share65_2023"],
    }


# ------------------------------------------------------------------------------
# C. RQ1 blind spots
# ------------------------------------------------------------------------------
def blind_spots(cov: list[dict]) -> dict:
    flag_keys = ["has_health", "has_gov_health", "has_pub_share", "has_gdp", "has_growth",
                 "has_tax", "has_debt_wb", "has_debt_imf", "has_rev_imf", "has_flfp",
                 "has_emp", "has_life_exp", "has_fertility",
                 "has_any_fiscal_health_labour", "has_full_fiscal"]

    def agg(rows: list[dict]) -> dict:
        n = len(rows)
        pop = sum(fl(r, "population_2023") or 0.0 for r in rows)
        out = {"n_countries": n, "population": int(round(pop))}
        for k in flag_keys:
            c = sum(int(r[k]) for r in rows)
            out["n_" + k] = c
            out["pct_" + k] = round(100.0 * c / n, 2) if n else None
        pop_gap = sum(fl(r, "population_2023") or 0.0 for r in rows
                      if r["missing_any_fiscal_health_labour"] == "1")
        out["population_missing_any"] = int(round(pop_gap))
        out["pct_population_missing_any"] = round(100.0 * pop_gap / pop, 2) if pop else None
        pop_gap_full = sum(fl(r, "population_2023") or 0.0 for r in rows
                           if r["has_full_fiscal"] == "0")
        out["pct_population_missing_full_fiscal"] = (round(100.0 * pop_gap_full / pop, 2)
                                                     if pop else None)
        return out

    g = agg(cov)
    by_income = [dict({"group": inc}, **agg([r for r in cov if r["income_group"] == inc]))
                 for inc in INCOME_ORDER]
    regions = sorted({r["region"] for r in cov})
    by_region = [dict({"group": rg}, **agg([r for r in cov if r["region"] == rg]))
                 for rg in regions]
    miss = sorted([r for r in cov if r["missing_any_fiscal_health_labour"] == "1"
                   and fl(r, "population_2023")],
                  key=lambda r: -fl(r, "population_2023"))
    top_missing = []
    for r in miss[:10]:
        gaps = [k for k in ("has_health", "has_debt_imf", "has_rev_imf", "has_flfp") if r[k] == "0"]
        top_missing.append({"iso3": r["iso3"], "country": r["country"],
                            "income_group": r["income_group"],
                            "population_millions": round(fl(r, "population_2023") / 1e6, 1),
                            "missing": gaps})
    return {"global": g, "by_income": by_income, "by_region": by_region,
            "top_missing_countries": top_missing}


# ------------------------------------------------------------------------------
# E. nonlinearity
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
            "quartile": j + 1, "lo": round(a, 3), "hi": round(b, 3),
            "slope": round(ci["estimate"], 4),
            "slope_ci_low": round(ci["ci_low"], 4), "slope_ci_high": round(ci["ci_high"], 4),
            "slope_per10": round(10.0 * ci["estimate"], 4),
            "ci_low": round(10.0 * ci["ci_low"], 4), "ci_high": round(10.0 * ci["ci_high"], 4),
            "p": round(ci["p"], 6),
        })
    c4 = (row(float(q[4])) - row(float(q[3]))) / (q[4] - q[3])
    c1 = (row(float(q[1])) - row(float(q[0]))) / (q[1] - q[0])
    diff = su.linear_combination_ci(10.0 * (c4 - c1), beta, cov, df)

    med = float(q[2])
    Xh = su.add_constant(np.column_stack([x - med, np.maximum(x - med, 0.0), C]))
    mh = su.ols(y, Xh)
    b1 = su.ci_from_cov(mh["beta"], mh["cov_hc1"], 1, mh["df"])
    b2 = su.ci_from_cov(mh["beta"], mh["cov_hc1"], 2, mh["df"])
    # slope above the knot is b1 + b2 (b2 is the CHANGE in slope at the knot)
    c_above = np.zeros(len(mh["beta"]))
    c_above[1] = 1.0
    c_above[2] = 1.0
    b_above = su.linear_combination_ci(c_above, mh["beta"], mh["cov_hc1"], mh["df"])
    hinge = {
        "knot": round(med, 3),
        "slope_below": round(b1["estimate"], 4),
        "slope_below_ci_low": round(b1["ci_low"], 4),
        "slope_below_ci_high": round(b1["ci_high"], 4),
        "slope_below_p": round(b1["p"], 6),
        "slope_change": round(b2["estimate"], 4),
        "slope_change_ci_low": round(b2["ci_low"], 4),
        "slope_change_ci_high": round(b2["ci_high"], 4),
        "slope_change_p": round(b2["p"], 6),
        "slope_above": round(b_above["estimate"], 4),
        "slope_above_ci_low": round(b_above["ci_low"], 4),
        "slope_above_ci_high": round(b_above["ci_high"], 4),
        "slope_above_p": round(b_above["p"], 6),
        "slope_below_per10": round(10.0 * b1["estimate"], 4),
        "slope_above_per10": round(10.0 * b_above["estimate"], 4),
        "slope_change_per10": round(10.0 * b2["estimate"], 4),
        "n": len(data),
    }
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
        "slope_diff_q4_minus_q1": {
            "estimate": round(float(diff["estimate"]) / 10.0, 4),
            "ci_low": round(float(diff["ci_low"]) / 10.0, 4),
            "ci_high": round(float(diff["ci_high"]) / 10.0, 4),
            "p": round(float(diff["p"]), 6)},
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
# F. observational association scenarios
# ------------------------------------------------------------------------------
def scenario(cs: list[dict], ycol: str, xcol: str, group: str = "low") -> dict:
    """Observational association scenario: move one quartile group to the median.

    group='low': predictor <= 25th percentile; group='top': predictor >= 75th percentile.
    NOT a causal effect.
    """
    data = complete(cs, [ycol, xcol] + CTRL_FULL)
    y = np.array([fl(r, ycol) for r in data], dtype=float)
    x = np.array([fl(r, xcol) for r in data], dtype=float)
    pop = np.array([fl(r, "population") for r in data], dtype=float)
    x_sd = float(x.std(ddof=1))
    q = np.quantile(x, [0.0, 0.25, 0.50, 0.75, 1.0])
    sel = x <= q[1] if group == "low" else x >= q[3]
    t = float(q[2])
    dx = t - x[sel]

    Xa, _, _ = design_matrix(data, xcol, CTRL_FULL)
    ma = su.ols(y, Xa)
    df_adj = ma["df"]
    Xb = su.add_constant(np.column_stack([su.standardize(x)[0]]))
    mb = su.ols(y, Xb)
    df_biv = mb["df"]

    knots = su.spline_quantile_knots(x, (0.10, 0.50, 0.90))
    B = su.rcs_basis(x, knots)
    C = np.column_stack([su.standardize(np.array([fl(r, c) for r in data], dtype=float))[0]
                         for c in CTRL_FULL])
    Xs = su.add_constant(np.column_stack([B, C]))
    ms = su.ols(y, Xs)
    beta_s, cov_s, df_s = ms["beta"], ms["cov_hc1"], ms["df"]

    c = np.zeros(len(ma["beta"]))
    c[1] = float(dx.mean()) / x_sd
    ci_adj = su.linear_combination_ci(c, ma["beta"], ma["cov_hc1"], df_adj)
    cw = np.zeros(len(ma["beta"]))
    cw[1] = float((dx * pop[sel]).sum() / pop[sel].sum()) / x_sd
    ci_adj_w = su.linear_combination_ci(cw, ma["beta"], ma["cov_hc1"], df_adj)
    cb = np.zeros(2)
    cb[1] = float(dx.mean()) / x_sd
    ci_biv = su.linear_combination_ci(cb, mb["beta"], mb["cov_hc1"], df_biv)

    diff_rows = np.array([su.rcs_basis(np.array([t]), knots)[0] - B[i] for i in np.where(sel)[0]])
    cs = np.zeros(len(beta_s))
    cs[1:1 + B.shape[1]] = diff_rows.mean(axis=0)
    ci_spl = su.linear_combination_ci(cs, beta_s, cov_s, df_s)
    draws = su.draw_coefficients(beta_s, cov_s, 4000, SEED)
    sims = draws[:, 1:1 + B.shape[1]] @ diff_rows.mean(axis=0)

    return {
        "predictor": xcol, "outcome": ycol, "group": group, "n": len(data),
        "quartiles": [round(float(v), 3) for v in q],
        "group_n": int(sel.sum()),
        "group_population": int(round(float(pop[sel].sum()))),
        "group_x_mean": round(float(x[sel].mean()), 3),
        "target_value": round(t, 3),
        "mean_delta_x": round(float(dx.mean()), 3),
        "delta_x_sd_units": round(float(dx.mean()) / x_sd, 3),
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
        # the same move in the opposite direction (median -> group mean), for a lever
        # whose natural policy direction is an increase (e.g. life expectancy extension)
        "reverse": {"estimate": round(-ci_adj["estimate"], 3),
                    "ci_low": round(-ci_adj["ci_high"], 3),
                    "ci_high": round(-ci_adj["ci_low"], 3)},
    }


def descriptives(rows: list[dict], keys: list[str]) -> dict:
    out = {}
    for k in keys:
        v = np.array([fl(r, k) for r in rows if fl(r, k) is not None], dtype=float)
        out[k] = {"n": int(v.size), "mean": round(float(v.mean()), 3),
                  "sd": round(float(v.std(ddof=1)), 3), "min": round(float(v.min()), 3),
                  "median": round(float(np.median(v)), 3), "max": round(float(v.max()), 3)}
    return out


def panel_models(panel: list[dict], outcomes: list[str], predictors: list[str]) -> dict:
    """Two-way (country + year) and country-only fixed-effects models, 2000-2023."""
    out = {}
    for ycol in outcomes:
        out[ycol] = {}
        for xcol in predictors:
            data = complete(panel, [ycol, xcol] + CTRL_FULL)
            if len(data) < 50:
                out[ycol][xcol] = {"error": f"insufficient complete observations ({len(data)})"}
                continue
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
                   "y_sd": round(float(y.std(ddof=1)), 3),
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
    un = read_csv("un_wpp_country.csv")
    agg = read_csv("un_wpp_aggregates.csv")
    panel = read_csv("panel.csv")
    inv = json.loads(INVENTORY.read_text(encoding="utf-8"))

    base = complete(cs, ["old_dep"] + CTRL_FULL)
    specs = model_specs()

    # ---- A. descriptives
    desc_keys = ["pop_65plus", "old_dep", "total_dep", "fertility", "life_exp", "gdp_pc",
                 "gdp_growth", "health_exp_gdp", "gov_health_gdp", "pub_health_share",
                 "oop_health_pct", "flfp", "lfp_total", "emp_ratio", "unemployment",
                 "tax_gdp", "gov_debt_gdp", "gov_rev_gdp", "gov_exp_gdp"]
    desc = descriptives(cs, desc_keys)
    desc_base = descriptives(base, desc_keys)
    sample_composition = {
        "n_cross_section": len(cs),
        "n_analysis_base": len(base),
        "reference_year": 2023,
        "income_groups_cross_section": {g: sum(1 for r in cs if r["income_group"] == g)
                                        for g in INCOME_ORDER},
        "income_groups_analysis": {g: sum(1 for r in base if r["income_group"] == g)
                                   for g in INCOME_ORDER},
        "regions_analysis": {rg: sum(1 for r in base if r["region"] == rg)
                             for rg in sorted({r["region"] for r in base})},
        "outcome_complete_n": {k: desc[k]["n"] for k in desc_keys},
        "n_health_models": desc["health_exp_gdp"]["n"],
        "n_imf_debt": desc["gov_debt_gdp"]["n"],
        "n_imf_revenue": desc["gov_rev_gdp"]["n"],
        "n_tax": desc["tax_gdp"]["n"],
    }

    # ---- B. RQ1 transition
    trans = transition(cs, un, agg, inv)

    # ---- C. RQ1 blind spots
    blind = blind_spots(cov)

    # ---- D. RQ2 associations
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

    # VIF of old-age dependency with the controls (2023 cross-section, health sample)
    vif = {}
    for xcol, ycol in (("old_dep", "health_exp_gdp"), ("pop_65plus", "health_exp_gdp")):
        data = complete(base, [xcol, ycol])
        cols = [xcol] + CTRL_FULL
        M = np.column_stack([su.standardize(np.array([fl(r, c) for r in data], dtype=float))[0]
                             for c in cols])
        vif[xcol] = {k: round(float(v), 2) for k, v in su.vif(M, cols).items()}
        vif[xcol]["n"] = len(data)
        R = np.corrcoef(M.T)
        vif[xcol]["corr_with_controls"] = {c: round(float(R[0, j + 1]), 3)
                                           for j, c in enumerate(CTRL_FULL)}
    # correlations highlighted in the text
    corr_pairs = {}
    for a, b in (("old_dep", "gdp_pc"), ("old_dep", "urban_pct"), ("old_dep", "fertility"),
                 ("old_dep", "life_exp"), ("old_dep", "flfp"), ("flfp", "gdp_pc"),
                 ("health_exp_gdp", "gdp_pc")):
        d = complete(cs, [a, b])
        v1 = np.array([fl(r, a) for r in d], dtype=float)
        v2 = np.array([fl(r, b) for r in d], dtype=float)
        corr_pairs[f"{a}__{b}"] = {"r": round(float(np.corrcoef(v1, v2)[0, 1]), 3), "n": len(d)}

    # ---- E. RQ2 nonlinearity (old-age dependency -> fiscal outcomes)
    nonlinearity = {}
    for ycol in ["health_exp_gdp", "gov_health_gdp", "gdp_growth", "gov_debt_gdp",
                 "gov_rev_gdp", "flfp"]:
        nonlinearity[ycol] = nonlinear(cs, ycol, "old_dep")

    # ---- F. RQ3 levers
    levers = {}
    for xcol in LEVERS:
        levers[xcol] = {"associations": {}, "scenario": {}, "missing_indicator": {}}
        for ycol in LEVER_OUTCOMES:
            levers[xcol]["associations"][ycol] = {}
            for mname, spec in specs.items():
                try:
                    levers[xcol]["associations"][ycol][mname] = run_model(cs, ycol, xcol, spec)
                except (np.linalg.LinAlgError, ValueError) as exc:
                    levers[xcol]["associations"][ycol][mname] = {"error": f"{type(exc).__name__}: {exc}"}
            group = "top" if xcol == "life_exp" else "low"
            levers[xcol]["scenario"][ycol] = scenario(cs, ycol, xcol, group=group)
            data = complete(cs, [ycol] + CTRL_FULL)
            try:
                levers[xcol]["missing_indicator"][ycol] = fit(
                    data, ycol, xcol, CTRL_FULL, missing_indicator=True)
            except (np.linalg.LinAlgError, ValueError) as exc:
                levers[xcol]["missing_indicator"][ycol] = {"error": f"{type(exc).__name__}: {exc}"}

    # nonlinear lever -> old-age dependency (spline and hinge)
    nonlinear_levers = {xcol: nonlinear(cs, "old_dep", xcol) for xcol in LEVERS}

    # lever comparison: standardized adjusted association with old-age dependency and
    # scenario magnitude in old-age dependency points
    lever_compare = []
    for xcol in LEVERS:
        a = levers[xcol]["associations"]["old_dep"]["adj"]
        sc = levers[xcol]["scenario"]["old_dep"]
        lever_compare.append({
            "lever": xcol,
            "adj_estimate_old_dep": a["estimate"], "adj_ci_low": a["ci_low"],
            "adj_ci_high": a["ci_high"], "adj_p": a["p"],
            "std_estimate_old_dep": a.get("std_estimate"),
            "scenario_adjusted": sc["linear_adjusted"]["estimate"],
            "scenario_adjusted_ci": [sc["linear_adjusted"]["ci_low"],
                                     sc["linear_adjusted"]["ci_high"]],
            "scenario_spline": sc["spline_adjusted"]["estimate"],
            "scenario_marginal": sc["linear_marginal"]["estimate"],
            "group": sc["group"], "group_n": sc["group_n"],
        })
    lever_compare.sort(key=lambda r: -abs(r["std_estimate_old_dep"] or 0.0))

    # ---- G. panel FE
    panel_fe = panel_models(panel, OUTCOMES, ["old_dep", "pop_65plus"])

    results = {
        "meta": {
            "study": "S29 global-aging-fiscal-sustainability",
            "seed": SEED,
            "n_economies": len(cov),
            "n_cross_section": len(cs),
            "n_analysis_base": len(base),
            "reference_year": 2023,
            "outcomes": OUTCOMES,
            "predictors": PREDICTORS,
            "levers": LEVERS,
            "lever_outcomes": LEVER_OUTCOMES,
            "model_labels": {k: v["label"] for k, v in specs.items()},
            "control_names": CTRL_NAMES,
            "evidence_labels": {
                "demography": "UN Population Division WPP 2024 national estimates (via World Bank "
                              "WDI and OWID), 2000-2024; projections 2024-2100 are medium-variant "
                              "projections, not observations",
                "health_spending": "WHO GHED national health accounts estimates (World Bank WDI)",
                "fiscal": "IMF World Economic Outlook general government debt/revenue/expenditure "
                          "(historical and estimate years 2000-2023 only)",
                "labour": "ILO modelled estimates (World Bank WDI)",
                "scenario": "observational association scenario (not a causal estimate)",
            },
        },
        "data_inventory_summary": {
            "manifest_verified": inv["manifest_verified"],
            "coverage": inv["coverage"],
            "cross_checks": inv["cross_checks"],
            "blocked_sources": [{"id": b["id"], "http_status": b["http_status"]}
                                for b in inv["blocked_sources"]],
            "data_quality_flags": inv["data_quality_flags"],
        },
        "transition": trans,
        "blind_spots": blind,
        "sample": sample_composition,
        "descriptives": {"cross_section": desc, "analysis_sample": desc_base},
        "associations": associations,
        "vif": vif,
        "correlations": corr_pairs,
        "nonlinear": nonlinearity,
        "levers": levers,
        "nonlinear_levers": nonlinear_levers,
        "lever_compare": lever_compare,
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

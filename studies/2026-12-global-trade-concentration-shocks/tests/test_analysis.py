"""Independent recomputation of key Study 32 results from processed CSV files."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np

STUDY = Path(__file__).resolve().parent.parent
RES = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))


def _rows(name: str):
    with (STUDY / "data" / "processed" / name).open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _f(x):
    if x is None:
        return None
    s = str(x).strip()
    return None if s == "" else float(s)


def _ols(y, X):
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    n, k = X.shape
    XtX_inv = np.linalg.inv(X.T @ X)
    meat = (X * resid[:, None]).T @ (X * resid[:, None])
    cov_hc1 = (n / (n - k)) * XtX_inv @ meat @ XtX_inv
    return beta, cov_hc1


def test_cross_section_2022_main_coefficient_recomputed() -> None:
    xs = _rows("cross_section.csv")
    controls = ["log_gdp_pc", "xr_depr", "current_account", "reserves_months", "investment"]
    yv, xv = "inflation", "food_imports"
    rows = [r for r in xs if all(_f(r[c]) is not None for c in [yv, xv] + controls)]
    y = np.array([_f(r[yv]) for r in rows])
    Xraw = np.array([[_f(r[c]) for c in [xv] + controls] for r in rows])
    yz = (y - y.mean()) / y.std(ddof=0)
    Xz = (Xraw - Xraw.mean(axis=0)) / Xraw.std(axis=0, ddof=0)
    X = np.column_stack([np.ones(len(y)), Xz])
    beta, cov = _ols(yz, X)
    model = next(m for m in RES["cross_section"]["models"]
                 if m["year"] == 2022 and m["outcome"] == yv and m["predictor"] == xv)
    main = model["main"]
    assert len(rows) == main["n"] == 124
    assert abs(beta[1] - main["std"]["estimate"]) < 1e-8
    assert abs(math.sqrt(cov[1, 1]) - main["std"]["se"]) < 1e-8


def test_panel_fe_coefficient_recomputed_with_dummies() -> None:
    panel = _rows("panel.csv")
    controls = ["log_gdp_pc", "xr_depr", "current_account", "reserves_months", "investment"]
    yv, xv = "inflation", "trade_openness"
    rows = [r for r in panel if all(_f(r[c]) is not None for c in [yv, xv] + controls)]
    y = np.array([_f(r[yv]) for r in rows])
    Xc = np.array([[_f(r[c]) for c in [xv] + controls] for r in rows])
    countries = sorted({r["iso3"] for r in rows})
    years = sorted({r["year"] for r in rows})
    dummies = []
    for c in countries[1:]:
        dummies.append([1.0 if r["iso3"] == c else 0.0 for r in rows])
    for w in years[1:]:
        dummies.append([1.0 if r["year"] == w else 0.0 for r in rows])
    D = np.array(dummies).T if dummies else np.zeros((len(rows), 0))
    X = np.column_stack([np.ones(len(rows)), Xc, D])
    beta, _ = _ols(y, X)
    model = next(m for m in RES["panel_fe"]["models"]
                 if m["outcome"] == yv and m["predictor"] == xv)
    main = model["main"]
    assert len(rows) == main["n"]
    assert abs(beta[1] - main["estimate"]) < 1e-7


def test_nonlinear_identities_and_grid() -> None:
    pairs = {(int(p["year"]), p["outcome"], p["predictor"]): p for p in RES["nonlinear"]["pairs"]}
    p = pairs[(2008, "inflation", "food_imports")]
    q, h = p["quadratic"], p["hinge"]
    # turning point in original units from z-space coefficients
    z_tp = -q["b_linear"]["estimate"] / (2.0 * q["b_quad"]["estimate"])
    tp = q["mean_x"] + q["sd_x"] * z_tp
    assert abs(tp - q["turning_point"]["estimate"]) < 1e-7
    assert abs((h["slope_below"]["estimate"] + h["slope_change"]["estimate"])
               - h["slope_above"]["estimate"]) < 1e-7
    assert len(q["grid_x"]) == len(q["grid_y"]) == 41
    assert q["grid_x"][0] >= q["x_min"] - 1e-8 and q["grid_x"][-1] <= q["x_max"] + 1e-8
    # negative control: flipping the slope change sign must break the identity
    assert abs((h["slope_below"]["estimate"] - h["slope_change"]["estimate"])
               - h["slope_above"]["estimate"]) > 0.1


def test_decomposition_accounting_identities() -> None:
    d = RES["decomposition"]
    for key in ("vulnerable_inflation", "vulnerable_growth", "income_inflation", "income_growth"):
        hl = d[key]
        assert abs(hl["explained"]["estimate"] + hl["unexplained"]["estimate"] - hl["gap"]) < 1e-6
        assert abs(sum(c["contribution"] for c in hl["components"]) - hl["explained"]["estimate"]) < 1e-6
        assert abs(hl["share_explained"] - hl["explained"]["estimate"] / hl["gap"]) < 1e-6
    g = d["income_inflation"]
    # negative control: the explained share is not the unexplained share
    assert abs(g["share_explained"] - g["unexplained"]["estimate"] / g["gap"]) > 0.1


def test_food_vs_fuel_difference_identity() -> None:
    for m in RES["food_vs_fuel"]["models"]:
        diff = m["food"]["estimate"] - m["fuel"]["estimate"]
        assert abs(diff - m["difference_food_minus_fuel"]["estimate"]) < 1e-8
        assert m["food"]["ci_low"] <= m["food"]["estimate"] <= m["food"]["ci_high"]
        assert m["fuel"]["ci_low"] <= m["fuel"]["estimate"] <= m["fuel"]["ci_high"]
        assert abs(-diff - m["difference_food_minus_fuel"]["estimate"]) > 1e-6


def test_typology_partition_and_rankings() -> None:
    typ = RES["typology"]
    assert sum(g["n"] for g in typ["groups"]) == typ["n"] == 164
    assert {g["group"] for g in typ["groups"]} == {"both", "food_only", "fuel_only", "neither"}
    assert typ["thresholds"]["food_imports_p75"] < typ["thresholds"]["fuel_imports_p75"]
    cov = RES["coverage"]
    rank = cov["rankings"]
    inc22 = {r["income_group"]: r for r in cov["by_income_2022"]}
    assert rank["inflation_median_top_income"]["group"] == max(
        inc22, key=lambda k: inc22[k]["inflation"]["median"])
    assert rank["inflation_median_low_income"]["group"] == min(
        inc22, key=lambda k: inc22[k]["inflation"]["median"])
    hhi = {r["income_group"]: r for r in cov["hhi_coverage"]["by_income"]}
    assert rank["hhi_lowest_income"]["group"] == min(hhi, key=lambda k: hhi[k]["share_2022"])
    # negative control: low income is not the highest-median trade-openness group
    assert rank["inflation_median_top_income"]["group"] != "High income"

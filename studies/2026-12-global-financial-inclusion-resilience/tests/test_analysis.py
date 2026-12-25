"""Independent recomputation of key Study 31 results from processed CSV files."""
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


def test_population_weighted_account_and_unbanked() -> None:
    cs = _rows("cross_section.csv")
    acc = np.array([_f(r["account"]) for r in cs])
    pop = np.array([_f(r["pop_adult"]) for r in cs])
    pw = float((acc * pop).sum() / pop.sum())
    unbanked_m = float(((100.0 - acc) * pop / 100.0).sum() / 1e6)
    cov = RES["coverage"]["account_ownership"]
    assert abs(pw - cov["pop_weighted"]) < 1e-6
    assert abs(unbanked_m - cov["unbanked_adults"] / 1e6) < 1e-6
    assert abs(cov["unbanked_share_popw"] - (100.0 - cov["pop_weighted"])) < 1e-6


def test_cross_section_adjusted_coefficient_recomputed() -> None:
    cs = _rows("cross_section.csv")
    controls = ["log_gdp_pc", "internet_users", "mobile_subs"]
    yv, xv = "emergency_easy", "digital_merchant_payment"
    rows = [r for r in cs if all(_f(r[c]) is not None for c in [yv, xv] + controls)]
    y = np.array([_f(r[yv]) for r in rows])
    Xraw = np.array([[_f(r[c]) for c in [xv] + controls] for r in rows])
    yz = (y - y.mean()) / y.std(ddof=0)
    Xz = (Xraw - Xraw.mean(axis=0)) / Xraw.std(axis=0, ddof=0)
    X = np.column_stack([np.ones(len(y)), Xz])
    beta, cov = _ols(yz, X)
    model = next(m for m in RES["cross_section"]["models"]
                 if m["outcome"] == yv and m["predictor"] == xv)
    adj = model["adjusted"]
    assert len(rows) == adj["n"]
    assert abs(beta[1] - adj["std"]["estimate"]) < 1e-8
    assert abs(math.sqrt(cov[1, 1]) - adj["std"]["se"]) < 1e-8


def test_panel_fe_coefficient_recomputed_with_dummies() -> None:
    panel = _rows("panel.csv")
    controls = ["log_gdp_pc", "internet_users", "mobile_subs"]
    yv, xv = "saved_any", "digital_payment"
    rows = [r for r in panel if int(r["wave"]) >= 2014
            and all(_f(r[c]) is not None for c in [yv, xv] + controls)]
    y = np.array([_f(r[yv]) for r in rows])
    Xc = np.array([[_f(r[c]) for c in [xv] + controls] for r in rows])
    countries = sorted({r["iso3"] for r in rows})
    waves = sorted({r["wave"] for r in rows})
    dummies = []
    for c in countries[1:]:
        dummies.append([1.0 if r["iso3"] == c else 0.0 for r in rows])
    for w in waves[1:]:
        dummies.append([1.0 if r["wave"] == w else 0.0 for r in rows])
    D = np.array(dummies).T if dummies else np.zeros((len(rows), 0))
    X = np.column_stack([np.ones(len(rows)), Xc, D])
    beta, _ = _ols(y, X)
    model = next(m for m in RES["panel_fe"]["models"]
                 if m["outcome"] == yv and m["predictor"] == xv)
    main = model["main"]
    assert len(rows) == main["n"]
    assert abs(beta[1] - main["estimate"]) < 1e-8


def test_nonlinear_identities_and_grid() -> None:
    pairs = {(p["outcome"], p["predictor"]): p for p in RES["nonlinear"]["pairs"]}
    p = pairs[("formal_borrow", "digital_account")]
    q, h = p["quadratic"], p["hinge"]
    tp = q["mean_x"] - q["b_linear"]["estimate"] / (2.0 * q["b_quad"]["estimate"])
    assert abs(tp - q["turning_point"]["estimate"]) < 1e-7
    assert abs((h["slope_below"]["estimate"] + h["slope_change"]["estimate"])
               - h["slope_above"]["estimate"]) < 1e-7
    assert len(q["grid_x"]) == len(q["grid_y"]) == 41
    assert q["grid_x"][0] >= q["x_min"] - 1e-8 and q["grid_x"][-1] <= q["x_max"] + 1e-8
    # negative control: the slope-above sum must fail if the change sign is flipped
    assert abs((h["slope_below"]["estimate"] - h["slope_change"]["estimate"])
               - h["slope_above"]["estimate"]) > 0.1


def test_decomposition_accounting_identities() -> None:
    d = RES["decomposition"]
    hl = d["vulnerable_country_oaxaca"]
    assert abs(hl["explained"]["estimate"] + hl["unexplained"]["estimate"] - hl["gap"]) < 1e-6
    assert abs(sum(c["contribution"] for c in hl["components"]) - hl["explained"]["estimate"]) < 1e-6
    assert abs(hl["share_explained"] - hl["explained"]["estimate"] / hl["gap"]) < 1e-6
    for key in ("gender_account", "gender_resilience"):
        for spec in ("main", "simple"):
            g = d[key][spec]
            assert abs(g["explained"]["estimate"] + g["unexplained"]["estimate"] - g["gap"]) < 1e-6
            assert abs(sum(c["contribution"] for c in g["components"]) - g["explained"]["estimate"]) < 1e-6
            assert abs(g["share_explained"] - g["explained"]["estimate"] / g["gap"]) < 1e-6
    # negative control: the explained share must not be the unexplained share
    g = d["gender_account"]["main"]
    assert abs(g["share_explained"] - g["unexplained"]["estimate"] / g["gap"]) > 0.1


def test_mobile_vs_bank_difference_identity() -> None:
    for m in RES["mobile_vs_bank"]["models"]:
        diff = m["mobile"]["estimate"] - m["bank"]["estimate"]
        assert abs(diff - m["difference_mobile_minus_bank"]["estimate"]) < 1e-8
        assert m["mobile"]["ci_low"] <= m["mobile"]["estimate"] <= m["mobile"]["ci_high"]
        assert m["bank"]["ci_low"] <= m["bank"]["estimate"] <= m["bank"]["ci_high"]
        # negative control: the reverse difference is not the reported one
        assert abs(-diff - m["difference_mobile_minus_bank"]["estimate"]) > 1e-6


def test_computed_rankings_match_sorted_tables() -> None:
    acc = RES["coverage"]["account_ownership"]
    rank = RES["coverage"]["rankings"]
    assert rank["unbanked_income_top"]["group"] == max(acc["by_income"], key=lambda r: r["share_of_unbanked"])["group"]
    assert rank["unbanked_region_top"]["group"] == max(acc["by_region"], key=lambda r: r["share_of_unbanked"])["group"]
    assert rank["acc_pop_wt_region_low"]["group"] == min(acc["by_region"], key=lambda r: r["pop_weighted"])["group"]
    assert rank["acc_pop_wt_region_high"]["group"] == max(acc["by_region"], key=lambda r: r["pop_weighted"])["group"]
    for var in ("account", "emergency_easy", "mobile_money"):
        top = RES["gaps"]["rankings"][f"{var}_gap_top"]
        sorted_rows = sorted(RES["gaps"]["within_country_gaps"][var].items(), key=lambda kv: -kv[1]["mean"])[:3]
        assert [x["dimension"] for x in top] == [d for d, _ in sorted_rows]
        assert [x["mean"] for x in top] == [v["mean"] for _, v in sorted_rows]
    # negative control: the hand-written "education and income" rank was wrong for account gaps
    assert [x["dimension"] for x in RES["gaps"]["rankings"]["account_gap_top"][:2]] == ["education", "laborforce"]
    assert RES["gaps"]["rankings"]["account_gap_top"][1]["dimension"] != "income"

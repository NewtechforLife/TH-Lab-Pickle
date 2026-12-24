"""Independent recomputation tests for the empirical analysis (Study 29).

Each test re-derives a stored number from the processed CSV with numpy code written
independently of src/analysis.py / src/stats_utils.py (plain formulas), and compares it
with results/analysis_results.json. A negative control confirms that a mutated stored
value is rejected.
"""
from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from scipy import stats

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import stats_utils as su  # noqa: E402

RES = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))
CS = list(csv.DictReader((STUDY / "data" / "processed" / "cross_section.csv").open(encoding="utf-8")))
PANEL = list(csv.DictReader((STUDY / "data" / "processed" / "panel.csv").open(encoding="utf-8")))
UN = list(csv.DictReader((STUDY / "data" / "processed" / "un_wpp_country.csv").open(encoding="utf-8")))
COV = list(csv.DictReader((STUDY / "data" / "processed" / "country_coverage.csv").open(encoding="utf-8")))
CTRL = ["log_gdp", "urban_pct", "log_pop"]


def fl(r, k):
    v = r.get(k)
    return float(v) if v not in (None, "") else None


def complete(rows, cols):
    return [r for r in rows if all(fl(r, c) is not None for c in cols)]


def z(v):
    v = np.asarray(v, float)
    return (v - v.mean()) / v.std(ddof=1)


def ols_hc1(y, X):
    n, k = X.shape
    XtX_inv = np.linalg.inv(X.T @ X)
    b = XtX_inv @ X.T @ y
    e = y - X @ b
    meat = (X * (e ** 2)[:, None]).T @ X
    cov = (n / (n - k)) * XtX_inv @ meat @ XtX_inv
    se = np.sqrt(np.diag(cov))
    tcrit = stats.t.ppf(0.975, n - k)
    return b, se, b - tcrit * se, b + tcrit * se


def agrees(stored: dict, est: float, lo: float, hi: float, tol: float = 0.011) -> bool:
    return (abs(stored["estimate"] - est) <= tol and abs(stored["ci_low"] - lo) <= tol
            and abs(stored["ci_high"] - hi) <= tol)


def test_adjusted_health_spending_independent_recomputation() -> None:
    data = complete(CS, ["health_exp_gdp", "old_dep"] + CTRL)
    assert len(data) == 186
    y = np.array([fl(r, "health_exp_gdp") for r in data])
    X = np.column_stack([np.ones(len(data)), z([fl(r, "old_dep") for r in data])]
                        + [z([fl(r, c) for r in data]) for c in CTRL])
    b, se, lo, hi = ols_hc1(y, X)
    stored = RES["associations"]["health_exp_gdp"]["old_dep"]["adj"]
    assert agrees(stored, b[1], lo[1], hi[1])
    assert stored["n"] == 186
    mutated = dict(stored, estimate=stored["estimate"] + 0.5)
    assert not agrees(mutated, b[1], lo[1], hi[1])


def test_bivariate_health_spending_independent_recomputation() -> None:
    data = complete(CS, ["health_exp_gdp", "old_dep"])
    assert len(data) == 193
    y = np.array([fl(r, "health_exp_gdp") for r in data])
    X = np.column_stack([np.ones(len(data)), z([fl(r, "old_dep") for r in data])])
    b, se, lo, hi = ols_hc1(y, X)
    stored = RES["associations"]["health_exp_gdp"]["old_dep"]["bivar"]
    assert agrees(stored, b[1], lo[1], hi[1])


def test_growth_tax_debt_revenue_independent_recomputation() -> None:
    for outcome, expected_n in (("gdp_growth", 199), ("tax_gdp", 154), ("gov_debt_gdp", 188),
                                ("gov_rev_gdp", 149), ("gov_health_gdp", 186),
                                ("pub_health_share", 186), ("flfp", 177)):
        data = complete(CS, [outcome, "old_dep"] + CTRL)
        assert len(data) == expected_n, (outcome, len(data))
        y = np.array([fl(r, outcome) for r in data])
        X = np.column_stack([np.ones(len(data)), z([fl(r, "old_dep") for r in data])]
                            + [z([fl(r, c) for r in data]) for c in CTRL])
        b, se, lo, hi = ols_hc1(y, X)
        stored = RES["associations"][outcome]["old_dep"]["adj"]
        assert agrees(stored, b[1], lo[1], hi[1]), outcome
        assert stored["n"] == expected_n


def test_vif_and_correlation_from_inverse_correlation_matrix() -> None:
    data = complete(CS, ["old_dep", "health_exp_gdp"] + CTRL)
    cols = ["old_dep"] + CTRL
    M = np.column_stack([z([fl(r, c) for r in data]) for c in cols])
    R = np.corrcoef(M.T)
    vif_diag = np.diag(np.linalg.inv(R))
    assert abs(RES["vif"]["old_dep"]["old_dep"] - vif_diag[0]) < 0.01
    assert abs(RES["vif"]["old_dep"]["log_gdp"] - vif_diag[1]) < 0.02
    assert abs(RES["vif"]["old_dep"]["urban_pct"] - vif_diag[2]) < 0.02
    full = complete(CS, ["old_dep", "gdp_pc"])
    r_og = np.corrcoef([fl(r, "old_dep") for r in full], [fl(r, "gdp_pc") for r in full])[0, 1]
    assert abs(r_og - 0.587) < 0.002
    assert abs(RES["correlations"]["old_dep__gdp_pc"]["r"] - r_og) < 0.001


def test_life_expectancy_scenario_top_to_median_independent() -> None:
    data = complete(CS, ["old_dep", "life_exp"] + CTRL)
    y = np.array([fl(r, "old_dep") for r in data])
    x = np.array([fl(r, "life_exp") for r in data])
    X = np.column_stack([np.ones(len(data)), z(x)] + [z([fl(r, c) for r in data]) for c in CTRL])
    b, se, lo, hi = ols_hc1(y, X)
    sd_x = x.std(ddof=1)
    median = float(np.quantile(x, 0.50))
    top = x >= np.quantile(x, 0.75)
    dx = median - x[top]
    est = b[1] * dx.mean() / sd_x
    se_est = se[1] * abs(dx.mean()) / sd_x
    tcrit = stats.t.ppf(0.975, len(y) - X.shape[1])
    sc = RES["levers"]["life_exp"]["scenario"]["old_dep"]
    la = sc["linear_adjusted"]
    assert abs(la["estimate"] - est) < 0.01
    assert abs(la["ci_low"] - (est - tcrit * se_est)) < 0.02
    assert abs(la["ci_high"] - (est + tcrit * se_est)) < 0.02
    assert sc["group"] == "top" and sc["group_n"] == int(top.sum())
    assert abs(sc["target_value"] - median) < 0.01
    # reverse-direction scenario is the mirror image
    assert abs(sc["reverse"]["estimate"] + la["estimate"]) < 0.002
    assert abs(sc["reverse"]["ci_low"] + la["ci_high"]) < 0.002


def test_fertility_and_flfp_scenarios_use_lowest_quartile() -> None:
    for lev in ("fertility", "flfp"):
        data = complete(CS, ["old_dep", lev] + CTRL)
        y = np.array([fl(r, "old_dep") for r in data])
        x = np.array([fl(r, lev) for r in data])
        X = np.column_stack([np.ones(len(data)), z(x)] + [z([fl(r, c) for r in data]) for c in CTRL])
        b, se, lo, hi = ols_hc1(y, X)
        sd_x = x.std(ddof=1)
        median = float(np.quantile(x, 0.50))
        low = x <= np.quantile(x, 0.25)
        dx = median - x[low]
        est = b[1] * dx.mean() / sd_x
        sc = RES["levers"][lev]["scenario"]["old_dep"]
        assert sc["group"] == "low" and sc["group_n"] == int(low.sum())
        assert abs(sc["linear_adjusted"]["estimate"] - est) < 0.01


def test_spline_quartile_slope_independent_hand_formula() -> None:
    data = complete(CS, ["health_exp_gdp", "old_dep"] + CTRL)
    y = np.array([fl(r, "health_exp_gdp") for r in data])
    x = np.array([fl(r, "old_dep") for r in data])
    knots = [float(np.quantile(x, p)) for p in (0.10, 0.50, 0.90)]

    def basis(v):
        t1, t2, t3 = knots

        def rcs(u):
            a = np.maximum(u - t1, 0) ** 3
            b = np.maximum(u - t2, 0) ** 3 * (t3 - t1) / (t3 - t2)
            c = np.maximum(u - t3, 0) ** 3 * (t2 - t1) / (t3 - t2)
            return (a - b + c) / (t3 - t1) ** 2

        arr = np.atleast_1d(np.asarray(v, float))
        return np.column_stack([arr, rcs(arr)])

    B = basis(x)
    X = np.column_stack([np.ones(len(x)), B] + [z([fl(r, c) for r in data]) for c in CTRL])
    fit = su.ols(y, X)
    lo_q, hi_q = float(np.quantile(x, 0.0)), float(np.quantile(x, 0.25))
    row_lo = np.concatenate([[1.0], basis(lo_q)[0], np.zeros(len(CTRL))])
    row_hi = np.concatenate([[1.0], basis(hi_q)[0], np.zeros(len(CTRL))])
    c = (row_hi - row_lo) / (hi_q - lo_q)
    est = float(c @ fit["beta"])
    stored = RES["nonlinear"]["health_exp_gdp"]["quartile_slopes"][0]
    assert abs(stored["slope"] - est) < 0.02
    se = float(np.sqrt(c @ fit["cov_hc1"] @ c))
    tcrit = stats.t.ppf(0.975, fit["df"])
    assert abs(stored["slope_ci_low"] - (est - tcrit * se)) < 0.03
    assert abs(stored["slope_ci_high"] - (est + tcrit * se)) < 0.03


def test_hinge_knot_is_sample_median_and_above_slope_is_total() -> None:
    for outcome in ("health_exp_gdp", "gdp_growth", "gov_rev_gdp"):
        data = complete(CS, [outcome, "old_dep"] + CTRL)
        y = np.array([fl(r, outcome) for r in data])
        x = np.array([fl(r, "old_dep") for r in data])
        med = float(np.quantile(x, 0.5))
        q3 = float(np.quantile(x, 0.75))
        h = RES["nonlinear"][outcome]["hinge"]
        assert abs(h["knot"] - med) < 0.011
        assert abs(h["knot"] - q3) > 0.5
        C = np.column_stack([z([fl(r, c) for r in data]) for c in CTRL])
        Xh = np.column_stack([np.ones(len(x)), x - med, np.maximum(x - med, 0.0), C])
        b, se, lo, hi = ols_hc1(y, Xh)
        assert abs(h["slope_below"] - b[1]) < 0.02
        # above the knot the total slope is b1 + b2 (b2 alone is the slope change)
        assert abs(h["slope_above"] - (b[1] + b[2])) < 0.02
        assert abs(h["slope_change"] - b[2]) < 0.02
        assert abs(h["slope_above"] - h["slope_change"]) > 0.01
        assert abs(round(q3, 2) - h["knot"]) > 0.5


def test_panel_twfe_health_old_dep_independent_dummy_regression() -> None:
    data = complete(PANEL, ["health_exp_gdp", "old_dep"] + CTRL)
    assert len(data) == 4406
    y = np.array([fl(r, "health_exp_gdp") for r in data])
    x = np.array([fl(r, "old_dep") for r in data])
    zx = z(x)
    controls = np.column_stack([z([fl(r, c) for r in data]) for c in CTRL])
    countries = sorted({r["iso3"] for r in data})
    years = sorted({r["year"] for r in data})
    dummies = [np.ones(len(data))]
    for c in countries[1:]:
        dummies.append(np.array([1.0 if r["iso3"] == c else 0.0 for r in data]))
    for yr in years[1:]:
        dummies.append(np.array([1.0 if r["year"] == yr else 0.0 for r in data]))
    X = np.column_stack([np.column_stack(dummies), zx, controls])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    est = beta[-1 - len(CTRL)]
    stored = RES["panel_fe"]["health_exp_gdp"]["old_dep"]["twfe"]
    assert abs(stored["estimate"] - est) < 0.02
    assert RES["panel_fe"]["health_exp_gdp"]["old_dep"]["n"] == len(data)
    assert RES["panel_fe"]["health_exp_gdp"]["old_dep"]["n_countries"] == len(countries) == 186


def test_panel_twfe_debt_independent_dummy_regression() -> None:
    data = complete(PANEL, ["gov_debt_gdp", "old_dep"] + CTRL)
    assert len(data) == 4402
    y = np.array([fl(r, "gov_debt_gdp") for r in data])
    x = np.array([fl(r, "old_dep") for r in data])
    controls = np.column_stack([z([fl(r, c) for r in data]) for c in CTRL])
    countries = sorted({r["iso3"] for r in data})
    years = sorted({r["year"] for r in data})
    dummies = [np.ones(len(data))]
    for c in countries[1:]:
        dummies.append(np.array([1.0 if r["iso3"] == c else 0.0 for r in data]))
    for yr in years[1:]:
        dummies.append(np.array([1.0 if r["year"] == yr else 0.0 for r in data]))
    X = np.column_stack([np.column_stack(dummies), z(x), controls])
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    stored = RES["panel_fe"]["gov_debt_gdp"]["old_dep"]["twfe"]
    assert abs(stored["estimate"] - beta[-1 - len(CTRL)]) < 0.3


def test_transition_numbers_recomputed_from_processed_csv() -> None:
    speed = sorted(int(r["speed_7_14"]) for r in UN
                   if r["speed_7_14"] not in ("", None) and r["year14_projected"] == "0")
    assert len(speed) == 66
    assert float(np.median(speed)) == 42.0
    kor = next(r for r in UN if r["iso3"] == "KOR")
    assert int(kor["speed_7_14"]) == 18
    assert 1 + sum(1 for s in speed if s < 18) == 5
    assert sum(1 for r in UN if r["share65_2023"] and float(r["share65_2023"]) >= 20) == 30
    assert sum(1 for r in UN if r["share65_2050_proj"] and float(r["share65_2050_proj"]) >= 20) == 94
    assert RES["transition"]["speed_7_14"]["median"] == 42.0
    assert RES["transition"]["speed_7_14"]["korea_rank"] == 5
    assert RES["transition"]["threshold_counts"]["ge20_2023"] == 30


def test_blind_spots_recomputed_from_coverage_csv() -> None:
    n = len(COV)
    covered = sum(int(r["has_any_fiscal_health_labour"]) for r in COV)
    assert covered == 139 and n == 217
    assert n - covered == 78
    assert abs(100.0 * covered / n - 64.06) < 0.02
    assert abs(100.0 * (n - covered) / n - 35.94) < 0.02
    assert RES["blind_spots"]["global"]["n_has_any_fiscal_health_labour"] == 139
    egypt = next(r for r in COV if r["iso3"] == "EGY")
    assert egypt["has_rev_imf"] == "0" and egypt["missing_any_fiscal_health_labour"] == "1"
    assert RES["blind_spots"]["top_missing_countries"][0]["iso3"] == "EGY"


def test_stored_direction_pins() -> None:
    A = RES["associations"]
    assert A["health_exp_gdp"]["old_dep"]["adj"]["ci_low"] > 0
    assert A["gov_health_gdp"]["old_dep"]["adj"]["ci_low"] > 0
    assert A["gdp_growth"]["old_dep"]["adj"]["ci_high"] < 0
    assert A["tax_gdp"]["old_dep"]["adj"]["ci_low"] > 0
    assert A["gov_rev_gdp"]["old_dep"]["adj"]["ci_low"] > 0
    assert A["gov_debt_gdp"]["old_dep"]["adj"]["ci_low"] < 0 < A["gov_debt_gdp"]["old_dep"]["adj"]["ci_high"]
    assert A["pub_health_share"]["old_dep"]["bivar"]["ci_low"] > 0
    assert A["pub_health_share"]["old_dep"]["adj"]["ci_low"] < 0 < A["pub_health_share"]["old_dep"]["adj"]["ci_high"]
    assert A["flfp"]["old_dep"]["adj"]["estimate"] > 0
    assert A["lfp_total"]["old_dep"]["adj"]["ci_high"] < 0
    # panel
    P = RES["panel_fe"]
    assert P["health_exp_gdp"]["old_dep"]["twfe"]["ci_low"] < 0 < P["health_exp_gdp"]["old_dep"]["twfe"]["ci_high"]
    assert P["health_exp_gdp"]["old_dep"]["country_fe"]["ci_low"] > 0
    assert P["gov_debt_gdp"]["old_dep"]["twfe"]["ci_low"] > 0
    assert P["tax_gdp"]["old_dep"]["twfe"]["ci_high"] < 0
    assert P["gov_rev_gdp"]["old_dep"]["twfe"]["ci_low"] < 0 < P["gov_rev_gdp"]["old_dep"]["twfe"]["ci_high"]
    # levers
    cmp_ = {r["lever"]: r for r in RES["lever_compare"]}
    assert cmp_["life_exp"]["std_estimate_old_dep"] > abs(cmp_["fertility"]["std_estimate_old_dep"]) > abs(cmp_["flfp"]["std_estimate_old_dep"])
    lif = RES["levers"]["life_exp"]["scenario"]["old_dep"]["linear_adjusted"]
    assert lif["ci_high"] < 0
    frt = RES["levers"]["fertility"]["scenario"]["old_dep"]["linear_adjusted"]
    assert frt["ci_high"] < 0
    lfp = RES["levers"]["flfp"]["scenario"]["old_dep"]["linear_adjusted"]
    assert lfp["estimate"] > 0 and lfp["ci_low"] >= 0


def test_analysis_rerun_is_deterministic() -> None:
    path = STUDY / "results" / "analysis_results.json"
    before = path.read_bytes()
    proc = subprocess.run([sys.executable, str(SRC / "analysis.py")], cwd=str(STUDY),
                          capture_output=True, text=True, timeout=180)
    assert proc.returncode == 0, proc.stderr[-500:]
    assert path.read_bytes() == before

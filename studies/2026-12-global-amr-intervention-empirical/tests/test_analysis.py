"""Independent recomputation tests for the empirical analysis (Study 28).

Each test re-derives a stored number from the processed CSV with numpy code written
independently of src/analysis.py / src/stats_utils.py (plain formulas), and compares it
with results/analysis_results.json.  A negative control confirms that a mutated stored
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
CTRL = ["log_gdp", "log_health", "urban_pct", "log_pop"]


def fl(r, k):
    v = r.get(k)
    return float(v) if v not in (None, "") else None


def complete(rows, cols):
    return [r for r in rows if all(fl(r, c) is not None for c in cols)]


def z(v):
    v = np.asarray(v, float)
    return (v - v.mean()) / v.std(ddof=1)


def ols_hc1(y, X):
    """Independent OLS + HC1 by matrix algebra."""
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


def test_adjusted_wash_ecoli_independent_recomputation() -> None:
    data = complete(CS, ["ecoli_3gc", "wash_ws"] + CTRL)
    assert len(data) == 100
    y = np.array([fl(r, "ecoli_3gc") for r in data])
    X = np.column_stack([np.ones(len(data)), z([fl(r, "wash_ws") for r in data])]
                        + [z([fl(r, c) for r in data]) for c in CTRL])
    b, se, lo, hi = ols_hc1(y, X)
    stored = RES["associations"]["ecoli_3gc"]["wash_ws"]["adj"]
    assert agrees(stored, b[1], lo[1], hi[1])
    assert stored["n"] == 100
    mutated = dict(stored, estimate=stored["estimate"] + 0.5)
    assert not agrees(mutated, b[1], lo[1], hi[1])


def test_bivariate_wash_ecoli_independent_recomputation() -> None:
    data = complete(CS, ["ecoli_3gc", "wash_ws"])
    assert len(data) == 101
    y = np.array([fl(r, "ecoli_3gc") for r in data])
    x = np.array([fl(r, "wash_ws") for r in data])
    X = np.column_stack([np.ones(len(data)), z(x)])
    b, se, lo, hi = ols_hc1(y, X)
    stored = RES["associations"]["ecoli_3gc"]["wash_ws"]["bivar"]
    assert agrees(stored, b[1], lo[1], hi[1])


def test_adjusted_amc_and_aware_ecoli_independent() -> None:
    for pred in ("amc_ddd", "aware_access"):
        data = complete(CS, ["ecoli_3gc", pred] + CTRL)
        assert len(data) == 73
        y = np.array([fl(r, "ecoli_3gc") for r in data])
        X = np.column_stack([np.ones(len(data)), z([fl(r, pred) for r in data])]
                            + [z([fl(r, c) for r in data]) for c in CTRL])
        b, se, lo, hi = ols_hc1(y, X)
        stored = RES["associations"]["ecoli_3gc"][pred]["adj"]
        assert agrees(stored, b[1], lo[1], hi[1], tol=0.011)


def test_mrsa_adjusted_dtp3_independent() -> None:
    data = complete(CS, ["mrsa", "dtp3"] + CTRL)
    y = np.array([fl(r, "mrsa") for r in data])
    X = np.column_stack([np.ones(len(data)), z([fl(r, "dtp3") for r in data])]
                        + [z([fl(r, c) for r in data]) for c in CTRL])
    b, se, lo, hi = ols_hc1(y, X)
    stored = RES["associations"]["mrsa"]["dtp3"]["adj"]
    assert agrees(stored, b[1], lo[1], hi[1])


def test_vif_wash_equals_inverse_correlation_diagonal() -> None:
    data = complete(CS, ["wash_ws"] + CTRL)
    cols = ["wash_ws"] + CTRL
    M = np.column_stack([z([fl(r, c) for r in data]) for c in cols])
    R = np.corrcoef(M.T)
    vif_diag = np.diag(np.linalg.inv(R))
    assert abs(RES["vif"]["wash_ws"]["wash_ws"] - vif_diag[0]) < 0.01
    assert abs(RES["vif"]["wash_ws"]["log_gdp"] - vif_diag[1]) < 0.02
    # correlation between GDP and health spending
    r_gh = np.corrcoef(M[:, 1], M[:, 2])[0, 1]
    assert abs(r_gh - 0.93) < 0.01


def test_linear_scenario_wash_low_to_median_independent() -> None:
    data = complete(CS, ["ecoli_3gc", "wash_ws"] + CTRL)
    y = np.array([fl(r, "ecoli_3gc") for r in data])
    x = np.array([fl(r, "wash_ws") for r in data])
    X = np.column_stack([np.ones(len(data)), z(x)] + [z([fl(r, c) for r in data]) for c in CTRL])
    b, se, lo, hi = ols_hc1(y, X)
    sd_x = x.std(ddof=1)
    median = float(np.quantile(x, 0.50))
    low = x <= np.quantile(x, 0.25)
    dx = median - x[low]
    est = b[1] * dx.mean() / sd_x
    se_est = se[1] * dx.mean() / sd_x
    tcrit = stats.t.ppf(0.975, len(y) - X.shape[1])
    sc = RES["scenario"]["wash_ws"]["ecoli_3gc"]["targets"]["median"]
    assert sc["linear_adjusted"]["estimate"] == pytest_approx(est, 0.01)
    assert sc["linear_adjusted"]["ci_low"] == pytest_approx(est - tcrit * se_est, 0.02)
    assert sc["linear_adjusted"]["ci_high"] == pytest_approx(est + tcrit * se_est, 0.02)
    assert sc["mean_delta_x"] == pytest_approx(dx.mean(), 0.05)
    assert RES["scenario"]["wash_ws"]["ecoli_3gc"]["low_group_n"] == int(low.sum())


def pytest_approx(value: float, tol: float):
    class _A:
        def __eq__(self, other):
            return abs(float(other) - value) <= tol

        def __repr__(self):
            return f"approx({value:.4f}±{tol})"
    return _A()


def test_spline_quartile_slope_independent_hand_formula() -> None:
    data = complete(CS, ["ecoli_3gc", "wash_ws"] + CTRL)
    y = np.array([fl(r, "ecoli_3gc") for r in data])
    x = np.array([fl(r, "wash_ws") for r in data])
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
    q0, q1 = float(np.quantile(x, 0.25)), float(np.quantile(x, 0.0))
    # quartile 1 runs from the minimum to the 25th percentile
    lo_q, hi_q = q1, q0
    row_lo = np.concatenate([[1.0], basis(lo_q)[0], np.zeros(len(CTRL))])
    row_hi = np.concatenate([[1.0], basis(hi_q)[0], np.zeros(len(CTRL))])
    c = (row_hi - row_lo) / (hi_q - lo_q) * 10.0
    est = float(c @ fit["beta"])
    stored = RES["nonlinear"]["ecoli_3gc"]["wash_ws"]["quartile_slopes"][0]
    assert abs(stored["slope_per10"] - est) < 0.02
    se = float(np.sqrt(c @ fit["cov_hc1"] @ c))
    tcrit = stats.t.ppf(0.975, fit["df"])
    assert abs(stored["ci_low"] - (est - tcrit * se)) < 0.03
    assert abs(stored["ci_high"] - (est + tcrit * se)) < 0.03


def test_hinge_knot_is_sample_median_and_slopes_recomputed() -> None:
    """A05: the median-knot hinge knot must equal the sample median of the predictor.

    The knot is regenerated into every table and figure, so a swapped quantile (q[2] ->
    q[3]) stays self-consistent; only an independent recomputation from the CSV catches it.
    """
    for outcome in ("ecoli_3gc", "mrsa"):
        for pred in ("wash_ws", "dtp3"):
            data = complete(CS, [outcome, pred] + CTRL)
            y = np.array([fl(r, outcome) for r in data])
            x = np.array([fl(r, pred) for r in data])
            med = float(np.quantile(x, 0.5))
            q3 = float(np.quantile(x, 0.75))
            h = RES["nonlinear"][outcome][pred]["hinge"]
            assert abs(h["knot"] - med) < 0.011, (outcome, pred, h["knot"], med)
            assert abs(h["knot"] - q3) > 0.5, (outcome, pred, "knot is not the 75th percentile")
            C = np.column_stack([z([fl(r, c) for r in data]) for c in CTRL])
            Xh = np.column_stack([np.ones(len(x)), x - med, np.maximum(x - med, 0.0), C])
            b, se, lo, hi = ols_hc1(y, Xh)
            assert abs(h["slope_below_per10"] - 10.0 * b[1]) < 0.02
            assert abs(h["slope_above_per10"] - 10.0 * b[2]) < 0.02
            # negative control: the 75th-percentile knot gives a different stored knot
            assert abs(round(q3, 2) - h["knot"]) > 0.5


def test_panel_twfe_ecoli_wash_independent_dummy_regression() -> None:
    data = complete(PANEL, ["ecoli_3gc", "wash_ws"] + CTRL)
    assert len(data) == 482
    y = np.array([fl(r, "ecoli_3gc") for r in data])
    x = np.array([fl(r, "wash_ws") for r in data])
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
    stored = RES["panel_fe"]["ecoli_3gc"]["wash_ws"]["twfe"]
    assert abs(stored["estimate"] - est) < 0.02
    assert RES["panel_fe"]["ecoli_3gc"]["wash_ws"]["n"] == len(data)
    assert RES["panel_fe"]["ecoli_3gc"]["wash_ws"]["n_countries"] == len(countries)


def test_surveillance_income_tables_sum_to_global() -> None:
    inc = RES["surveillance"]["by_income"]
    g = RES["surveillance"]["global"]
    assert sum(r["n_countries"] for r in inc) == g["n_countries"] == 217
    assert sum(r["n_amr"] for r in inc) == g["n_amr"] == 110
    assert sum(r["population_no_amr"] for r in inc) == g["population_no_amr"]
    region = RES["surveillance"]["by_region"]
    assert sum(r["n_countries"] for r in region) == 217


def test_stored_direction_pins() -> None:
    A = RES["associations"]
    # bivariate WASH gradient negative and excludes zero; adjusted interval includes zero
    assert A["ecoli_3gc"]["wash_ws"]["bivar"]["ci_high"] < 0
    assert A["ecoli_3gc"]["wash_ws"]["adj"]["ci_low"] < 0 < A["ecoli_3gc"]["wash_ws"]["adj"]["ci_high"]
    # adjusted DTP3 positive for E. coli (sign reversal)
    assert A["ecoli_3gc"]["dtp3"]["adj"]["estimate"] > 0
    assert A["ecoli_3gc"]["dtp3"]["bivar"]["estimate"] < 0
    # consumption positive, Access share negative, both excluding zero (E. coli, adjusted)
    assert A["ecoli_3gc"]["amc_ddd"]["adj"]["ci_low"] > 0
    assert A["ecoli_3gc"]["aware_access"]["adj"]["ci_high"] < 0
    # MRSA panel: Access share negative and excludes zero
    assert RES["panel_fe"]["mrsa"]["aware_access"]["twfe"]["ci_high"] < 0
    # E. coli panel: WASH null (interval includes zero)
    assert RES["panel_fe"]["ecoli_3gc"]["wash_ws"]["twfe"]["ci_low"] < 0 < RES["panel_fe"]["ecoli_3gc"]["wash_ws"]["twfe"]["ci_high"]
    # scenario: AWaRe Access low quartile -> median negative and excludes zero; WASH marginal large negative
    sc = RES["scenario"]["aware_access"]["ecoli_3gc"]["targets"]["median"]["linear_adjusted"]
    assert sc["ci_high"] < 0
    assert RES["scenario"]["wash_ws"]["ecoli_3gc"]["targets"]["median"]["linear_marginal"]["ci_high"] < 0
    # AMC top quartile -> median negative and excludes zero
    assert RES["scenario"]["amc_ddd"]["ecoli_3gc"]["top_group_to_median"]["linear_adjusted"]["ci_high"] < 0
    # missing-indicator model: complete-case n=57 for handwashing vs n=100 with the indicator
    mi = RES["missing_indicator_sensitivity"]["ecoli_3gc"]["handwashing"]
    assert RES["associations"]["ecoli_3gc"]["handwashing"]["adj"]["n"] == 57
    assert mi["n"] == 100
    assert mi["estimate"] > 0 and RES["associations"]["ecoli_3gc"]["handwashing"]["adj"]["estimate"] > 0
    # M4: the MRSA handwashing sign flips (complete case negative -> indicator positive)
    mr_cc = RES["associations"]["mrsa"]["handwashing"]["adj"]
    mr_mi = RES["missing_indicator_sensitivity"]["mrsa"]["handwashing"]
    assert mr_cc["estimate"] < 0 < mr_mi["estimate"]
    assert mr_cc["ci_low"] < 0 < mr_cc["ci_high"] and mr_mi["ci_low"] < 0 < mr_mi["ci_high"]
    for out in ("ecoli_3gc", "mrsa"):
        cc = RES["associations"][out]["wash_all3"]["adj"]["estimate"]
        miv = RES["missing_indicator_sensitivity"][out]["wash_all3"]
        assert (cc > 0) == (miv["estimate"] > 0), out
        assert miv["n"] == 100


def test_analysis_rerun_is_deterministic() -> None:
    path = STUDY / "results" / "analysis_results.json"
    before = path.read_bytes()
    proc = subprocess.run([sys.executable, str(SRC / "analysis.py")], cwd=str(STUDY),
                          capture_output=True, text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr[-500:]
    assert path.read_bytes() == before

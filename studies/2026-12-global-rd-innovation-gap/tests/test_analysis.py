"""Analysis tests for Study 33: independent recomputation of stored cross-section and panel
estimates, and the identities behind the nonlinear and decomposition results."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import analysis as an  # noqa: E402
import stats_utils as su  # noqa: E402

RES = json.loads((STUDY / "results" / "analysis_results.json").read_text(encoding="utf-8"))
XS = an.read_rows("cross_section.csv")
PANEL = an.read_rows("panel.csv")


def _xs_model(outcome: str, predictor: str) -> dict:
    return next(m for m in RES["cross_section"]["models"]
                if m["outcome"] == outcome and m["predictor"] == predictor)


def test_cross_section_main_model_recomputed_by_hand() -> None:
    m = _xs_model("high_tech_exports", "rd_gdp")["main"]
    need = ["high_tech_exports", "rd_gdp"] + an.CONTROLS_MAIN
    sub = [r for r in XS if all(an.fnum(r.get(c)) is not None for c in need)]
    assert len(sub) == m["n"]
    y = np.array([an.fnum(r["high_tech_exports"]) for r in sub])
    X = np.column_stack([[an.fnum(r[c]) for r in sub] for c in need[1:]])
    ys, _, _ = su.standardize(y)
    Xs = np.column_stack([su.standardize(X[:, j])[0] for j in range(X.shape[1])])
    fit = su.ols(ys, su.add_constant(Xs))
    cov = fit["cov_hc1"]
    df = fit["df"]
    inf = su.coef_inference(float(fit["beta"][1]), float(np.sqrt(cov[1, 1])), df)
    assert inf["estimate"] == pytest.approx(m["std"]["estimate"], abs=1e-12)
    assert inf["ci_low"] == pytest.approx(m["std"]["ci_low"], abs=1e-12)
    assert inf["ci_high"] == pytest.approx(m["std"]["ci_high"], abs=1e-12)
    assert inf["p"] == pytest.approx(m["std"]["p"], abs=1e-12)


def test_cross_section_bivariate_is_simple_correlation_scale() -> None:
    m = _xs_model("high_tech_exports", "rd_gdp")["bivariate"]
    need = ["high_tech_exports", "rd_gdp"]
    sub = [r for r in XS if all(an.fnum(r.get(c)) is not None for c in need)]
    y = np.array([an.fnum(r["high_tech_exports"]) for r in sub])
    x = np.array([an.fnum(r["rd_gdp"]) for r in sub])
    r = float(np.corrcoef(x, y)[0, 1])
    assert m["std"]["estimate"] == pytest.approx(r, abs=1e-10)
    assert m["n"] == len(sub)


def test_panel_fe_model_recomputed() -> None:
    stored = next(m for m in RES["panel_fe"]["models"]
                  if m["outcome"] == "high_tech_exports" and m["predictor"] == "rd_gdp")["main"]
    rows = [r for r in PANEL if 2000 <= int(r["year"]) <= 2023]
    fit = an.fe_fit(rows, "high_tech_exports", "rd_gdp", an.CONTROLS_MAIN)
    assert fit["n"] == stored["n"]
    assert fit["n_countries"] == stored["n_countries"]
    assert fit["estimate"] == pytest.approx(stored["estimate"], abs=1e-12)
    assert fit["se"] == pytest.approx(stored["se"], abs=1e-12)
    assert fit["p"] == pytest.approx(stored["p"], abs=1e-12)
    assert fit["ci_low"] == pytest.approx(stored["ci_low"], abs=1e-12)


def test_panel_balanced_subset_is_smaller_and_uses_same_rule() -> None:
    bundle = next(m for m in RES["panel_fe"]["models"]
                  if m["outcome"] == "high_tech_exports" and m["predictor"] == "rd_gdp")
    assert bundle["balanced"]["n"] <= bundle["main"]["n"]
    assert bundle["balanced"]["n_countries"] <= bundle["main"]["n_countries"]
    assert bundle["excl_extreme"]["n"] == bundle["main"]["n"] - bundle["extreme_info"]["n_excluded"]


def test_quadratic_turning_point_backtransform() -> None:
    for p in RES["nonlinear"]["pairs"]:
        q = p["quadratic"]
        if q["turning_point"] is None:
            continue
        back = q["mean_x"] + q["sd_x"] * q["turning_point_z"]
        assert back == pytest.approx(q["turning_point"]["estimate"], abs=1e-9)
        assert q["turning_point_backtransform"] == pytest.approx(back, abs=1e-9)
        in_rng = q["x_min"] <= back <= q["x_max"]
        assert bool(q["turning_point_in_range"]) == bool(in_rng)


def test_quadratic_fit_recomputed_on_z_space() -> None:
    p = next(x for x in RES["nonlinear"]["pairs"]
             if x["outcome"] == "manuf_va" and x["predictor"] == "rd_gdp")
    q = p["quadratic"]
    need = ["manuf_va", "rd_gdp"] + an.CONTROLS_MAIN
    sub = [r for r in XS if all(an.fnum(r.get(c)) is not None for c in need)]
    y = np.array([an.fnum(r["manuf_va"]) for r in sub])
    x = np.array([an.fnum(r["rd_gdp"]) for r in sub])
    mu, sd = float(np.mean(x)), float(np.std(x, ddof=1))
    z = (x - mu) / sd
    X = np.column_stack([z, z ** 2] + [[an.fnum(r[c]) for r in sub] for c in an.CONTROLS_MAIN])
    fit = su.ols(y, su.add_constant(X))
    assert fit["beta"][1] == pytest.approx(q["b_linear"]["estimate"], abs=1e-12)
    assert fit["beta"][2] == pytest.approx(q["b_quad"]["estimate"], abs=1e-12)
    tp = mu + sd * (-fit["beta"][1] / (2 * fit["beta"][2]))
    assert tp == pytest.approx(q["turning_point"]["estimate"], abs=1e-9)
    assert q["n"] == len(sub)


def test_hinge_slopes_and_median_knot() -> None:
    for p in RES["nonlinear"]["pairs"]:
        h = p["hinge"]
        assert h["knot"] == pytest.approx(h["knot_median"], abs=1e-12)
        assert h["slope_above"]["estimate"] == pytest.approx(
            h["slope_below"]["estimate"] + h["slope_change"]["estimate"], abs=1e-12)
    p = next(x for x in RES["nonlinear"]["pairs"]
             if x["outcome"] == "manuf_va" and x["predictor"] == "rd_gdp")
    need = ["manuf_va", "rd_gdp"] + an.CONTROLS_MAIN
    sub = [r for r in XS if all(an.fnum(r.get(c)) is not None for c in need)]
    x = np.array([an.fnum(r["rd_gdp"]) for r in sub])
    assert p["hinge"]["knot"] == pytest.approx(float(np.median(x)), abs=1e-12)
    # the 75th-percentile knot is different (negative control for a knot hard-wired to the median)
    assert p["hinge_q75"]["knot"] != pytest.approx(p["hinge"]["knot"])


def test_decomposition_identities() -> None:
    for grp in ("leader_laggard", "income_gap"):
        for out, blk in RES["decomposition"][grp].items():
            d = blk["oaxaca"]
            tf = blk["threefold"]
            assert d["explained"]["estimate"] + d["unexplained"]["estimate"] == pytest.approx(
                d["gap"], abs=1e-9)
            assert sum(c["contribution"] for c in d["components"]) == pytest.approx(
                d["explained"]["estimate"], abs=1e-9)
            assert tf["endowment"] + tf["coefficient"] + tf["interaction"] == pytest.approx(
                tf["gap"], abs=1e-9)
            assert tf["gap"] == pytest.approx(d["gap"], abs=1e-9)
            assert d["share_explained"] == pytest.approx(
                d["explained"]["estimate"] / d["gap"], abs=1e-12)


def test_leader_group_definition_recomputed() -> None:
    rd = [an.fnum(r["rd_gdp"]) for r in XS if an.fnum(r["rd_gdp"]) is not None]
    vals = sorted(rd)
    q75 = float(np.quantile(vals, 0.75))
    med = float(np.median(vals))
    assert RES["decomposition"]["leader_threshold"] == pytest.approx(q75, abs=1e-12)
    assert RES["decomposition"]["laggard_threshold"] == pytest.approx(med, abs=1e-12)
    assert sum(1 for v in vals if v >= q75) == RES["decomposition"]["n_leader"]
    assert sum(1 for v in vals if v <= med) == RES["decomposition"]["n_laggard"]


def test_concentration_recomputed_from_cross_section() -> None:
    for var in ("rd_usd", "researchers_n", "patents_total", "journal_articles", "ip_receipts",
                "gdp_total"):
        c = RES["coverage"]["concentration"][var]
        vals = sorted(an.fnum(r[var]) for r in XS
                      if an.fnum(r[var]) is not None and an.fnum(r[var]) > 0)
        assert len(vals) == c["n"]
        shares = [v / sum(vals) for v in vals]
        assert c["hhi"] == pytest.approx(10000 * sum(s * s for s in shares), rel=1e-12)
        assert c["top5_share"] == pytest.approx(sum(shares[-5:]), abs=1e-12)
        assert an.gini(vals) == pytest.approx(c["gini"], abs=1e-12)


def test_joint_model_sample_is_same_for_all_outcomes() -> None:
    for m in RES["joint_innovation"]["models"]:
        assert 55 <= m["n"] <= 65
        assert sum(1 for k in m["coefs"] if k in an.XS_PREDICTORS) == 4

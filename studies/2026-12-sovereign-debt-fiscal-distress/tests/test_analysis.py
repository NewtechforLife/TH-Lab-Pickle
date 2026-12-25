import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from stats_utils import add_constant, cluster_ols, ols, twoway_demean

RES = json.loads((ROOT / "results" / "analysis_results.json").read_text(encoding="utf-8"))


def fl(x):
    return float(x) if x not in ("", None) else None


def load_xs():
    with (ROOT / "data" / "processed" / "cross_section.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_panel():
    with (ROOT / "data" / "processed" / "panel.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["year"] = int(r["year"])
    return rows


CONTROLS = ["log_gdp_pc", "pop_65plus", "trade_gdp", "log_pop"]


def test_cross_section_adjusted_coefficient_recomputed():
    xs = load_xs()
    use = [r for r in xs if fl(r["gov_health_gdp"]) is not None and fl(r["interest_rev_pct"]) is not None
           and all(fl(r[c]) is not None for c in CONTROLS)]
    y = np.array([fl(r["gov_health_gdp"]) for r in use])
    X = np.column_stack([[fl(r["interest_rev_pct"]) for r in use]] + [[fl(r[c]) for r in use] for c in CONTROLS])
    fit = ols(y, add_constant(X))
    b = float(fit["beta"][1])
    se = float(np.sqrt(fit["cov_hc1"][1, 1]))
    stored = [x for x in RES["cross_section"]["results"]
              if x["outcome"] == "gov_health_gdp" and x["predictor"] == "interest_rev_pct"][0]
    assert len(use) == stored["n_model"] == 145
    assert abs(b - stored["adjusted"]["estimate"]) < 1e-10
    assert abs(se - stored["adjusted"]["se"]) < 1e-10
    # standardised per SD of predictor = estimate * sd_x
    sd_x = float(np.std(X[:, 0], ddof=1))
    assert abs(b * sd_x - stored["adjusted"]["standardized_per_sd_x"]) < 1e-10
    # negative control: the unstandardised coefficient differs from the standardised one
    assert abs(b - stored["adjusted"]["standardized_per_sd_x"]) > 0.1


def test_panel_two_way_fe_recomputed():
    panel = load_panel()
    recs = []
    for r in panel:
        if all(r.get(k) not in (None, "") for k in ["social_spend_gdp", "interest_rev_pct"] + CONTROLS):
            recs.append(r)
    iso = np.array([r["iso3"] for r in recs])
    yr = np.array([r["year"] for r in recs])
    y = np.array([fl(r["social_spend_gdp"]) for r in recs])
    X = np.column_stack([[fl(r["interest_rev_pct"]) for r in recs]] + [[fl(r[c]) for r in recs] for c in CONTROLS])
    M = twoway_demean(np.column_stack([y, X]), iso, yr)
    fit = cluster_ols(M[:, 0], M[:, 1:], iso, absorbed_k=len(np.unique(iso)) + len(np.unique(yr)) - 1)
    stored = [x for x in RES["panel_fe"]["results"]
              if x["outcome"] == "social_spend_gdp" and x["predictor"] == "interest_rev_pct"][0]["main"]
    assert fit["n"] == stored["n"] == 2015
    assert fit["G"] == stored["n_countries"] == 135
    assert abs(float(fit["beta"][0]) - stored["estimate"]) < 1e-10
    se = float(np.sqrt(fit["cov_cluster"][0, 0]))
    assert abs(se - stored["se"]) < 1e-10
    # negative control: clustered SE exceeds classical OLS SE here
    cls = ols(M[:, 0], M[:, 1:])
    assert se > float(np.sqrt(cls["cov"][0, 0]))


def test_hinge_slopes_identity_and_negative_control():
    for pair in RES["nonlinear"]["pairs"]:
        h = pair["hinge"]
        below = h["slope_below"]["estimate"]
        change = h["slope_change"]["estimate"]
        above = h["slope_above"]["estimate"]
        assert abs(above - (below + change)) < 1e-12
        # negative control: the change coefficient is NOT the slope above (L-214)
        assert abs(change - above) > 1e-9
        # slope-below equals the coefficient on x in the refit
        assert h["slope_above"]["se"] > 0


def test_nonlinear_turning_point_and_knot_within_grid():
    xs = load_xs()
    for pair in RES["nonlinear"]["pairs"]:
        q = pair["quadratic"]
        b1 = q["linear"]["estimate"]
        b2 = q["quadratic"]["estimate"]
        if b2 != 0:
            assert abs(-b1 / (2 * b2) - q["turning_point"]) < 1e-9
        h = pair["hinge"]
        assert 0.0 < h["knot_pct_rank"] < 100.0
        assert h["rss_hinge"] <= h["rss_linear"] + 1e-9
        assert h["delta_r2"] >= -1e-12


def test_event_counts_recomputed_from_panel():
    panel = load_panel()
    by = {(r["iso3"], r["year"]): r for r in panel}
    isos = sorted({r["iso3"] for r in panel})

    def count(var, kind, thr):
        n = ev = 0
        for iso in isos:
            for t in range(2000, 2021):
                a, b = by.get((iso, t)), by.get((iso, t + 3))
                if not a or not b:
                    continue
                va, vb = a.get(var), b.get(var)
                if va in (None, "") or vb in (None, ""):
                    continue
                va, vb = float(va), float(vb)
                n += 1
                if kind == "delta_ge":
                    ev += int(vb - va >= thr)
                elif kind == "delta_le":
                    ev += int(vb - va <= thr)
                else:
                    ev += int(vb >= thr)
        return n, ev

    n, ev = count("gov_debt_gdp", "delta_ge", 10.0)
    assert (n, ev) == (3879, 832)
    assert abs(RES["early_warning"]["events"]["debt_surge"]["event_rate_pct"] - 100 * ev / n) < 1e-9
    n, ev = count("fiscal_balance_gdp", "delta_le", -3.0)
    assert (n, ev) == (3929, 853)
    n, ev = count("debt_service_exports", "level_ge", 20.0)
    assert (n, ev) == (2279, 475)


def test_logistic_test_split_sizes_recomputed():
    panel = load_panel()
    by = {(r["iso3"], r["year"]): r for r in panel}
    isos = sorted({r["iso3"] for r in panel})
    core = ["debt_level", "debt_change_3y", "fiscal_balance_gdp", "interest_gdp", "gdp_growth_imf", "inflation_imf"]
    n_train = n_ev_train = n_test = n_ev_test = 0
    for iso in isos:
        for t in range(2000, 2021):
            cur, fut, prev3 = by.get((iso, t)), by.get((iso, t + 3)), by.get((iso, t - 3))
            if not cur or not fut:
                continue
            if cur["gov_debt_gdp"] in ("", None) or fut["gov_debt_gdp"] in ("", None):
                continue
            feats = {
                "debt_level": fl(cur["gov_debt_gdp"]),
                "debt_change_3y": (fl(cur["gov_debt_gdp"]) - fl(prev3["gov_debt_gdp"]))
                if prev3 and prev3["gov_debt_gdp"] not in ("", None) else None,
                "fiscal_balance_gdp": fl(cur["fiscal_balance_gdp"]),
                "interest_gdp": fl(cur["interest_gdp"]),
                "gdp_growth_imf": fl(cur["gdp_growth_imf"]),
                "inflation_imf": fl(cur["inflation_imf"]),
            }
            if any(feats[f] is None for f in core):
                continue
            y = int(fl(fut["gov_debt_gdp"]) - fl(cur["gov_debt_gdp"]) >= 10.0)
            if t <= 2012:
                n_train += 1
                n_ev_train += y
            else:
                n_test += 1
                n_ev_test += y
    ps = RES["early_warning"]["logistic"]["debt_surge"]["core"]["primary_split"]
    assert (n_train, n_ev_train) == (ps["n_train"], ps["n_events_train"]) == (1436, 260)
    assert (n_test, n_ev_test) == (ps["n_test"], ps["n_events_test"]) == (1186, 353)


def test_roc_points_integrate_to_stored_auroc():
    for ev in ["debt_surge", "fiscal_deterioration", "external_service_stress"]:
        for fs in ["core", "extended"]:
            Lg = RES["early_warning"]["logistic"][ev][fs]
            roc = Lg["primary_split"]["roc"]
            fpr = np.array(roc["fpr"])
            tpr = np.array(roc["tpr"])
            area = float(np.trapezoid(tpr, fpr)) if hasattr(np, "trapezoid") else float(np.trapz(tpr, fpr))
            assert abs(area - Lg["primary_split"]["auroc"]) < 0.01


def test_stress_arithmetic_recomputed_from_cross_section():
    xs = load_xs()
    need = ["gov_debt_gdp", "interest_gdp", "gdp_growth_imf", "inflation_imf", "primary_balance_gdp"]
    rows = [r for r in xs if all(fl(r[k]) is not None for k in need)]

    def path(d0, i, g, pi, pb, years=5):
        d = d0
        for _ in range(years):
            gn = 100 * ((1 + g / 100) * (1 + pi / 100) - 1)
            d = d * (1 + i / 100) / (1 + gn / 100) - pb
        return d

    assert len(rows) == 149 == RES["stress"]["n_available"]
    d = np.array([fl(r["gov_debt_gdp"]) for r in rows])
    i = np.array([100 * fl(r["interest_gdp"]) / fl(r["gov_debt_gdp"]) for r in rows])
    g = np.array([fl(r["gdp_growth_imf"]) for r in rows])
    pi = np.array([fl(r["inflation_imf"]) for r in rows])
    pb = np.array([fl(r["primary_balance_gdp"]) for r in rows])
    d0, ii, gg, pp, bb = [float(np.median(x)) for x in (d, i, g, pi, pb)]
    base = path(d0, ii, gg, pp, bb)
    st = RES["stress"]["groups"]["all"]
    assert abs(d0 - st["debt_2023"]) < 1e-9
    assert abs(base - st["scenarios"]["baseline"]["d5"]) < 1e-9
    assert abs(path(d0, ii + 2, gg, pp, bb) - base - st["scenarios"]["rate_plus_2pp"]["vs_baseline_pp"]) < 1e-9
    assert abs(path(d0, ii, gg - 1, pp, bb) - base - st["scenarios"]["growth_minus_1pp"]["vs_baseline_pp"]) < 1e-9
    assert abs(path(d0, ii, gg, pp, bb + 1) - base - st["scenarios"]["consolidation_plus_1pp"]["vs_baseline_pp"]) < 1e-9
    assert abs(0.02 * d0 - st["extra_interest_2pp_pp_gdp"]) < 1e-9
    # negative control: ignoring growth gives a different path
    base_no_growth = path(d0, ii, 0.0, 0.0, bb)
    assert abs(base_no_growth - base) > 1.0
    # high-debt group medians
    mask = d >= 90
    assert int(mask.sum()) == RES["stress"]["groups"]["high_debt_ge_90"]["n"] == 25

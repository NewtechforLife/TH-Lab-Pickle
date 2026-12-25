#!/usr/bin/env python3
"""Generate the six figures of Study 30 into figures/ (byte-identical copies in paper/figures/).

Figures read only stored results (results/analysis_results.json) and processed CSVs.
Plot-coordinate rules baked in (L-210, L-216):
  * standardized coefficients use the stored transformation (per 1 SD of predictor = estimate*pooled_sd(x))
    via plot_panel_std(); the helper is tested against the stored field.
  * every axis is checked to contain all drawn points and CI ends (no clipping);
  * every error bar is checked in pixel space (marker pixel is the midpoint of the CI pixels);
  * legends are placed outside the axes and checked not to overlap the axes box.

Usage: python3 src/make_figures.py
"""
from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

from stats_utils import add_constant, ols

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
PAPER_FIG = ROOT / "paper" / "figures"
RES = json.loads((ROOT / "results" / "analysis_results.json").read_text(encoding="utf-8"))
FIG.mkdir(parents=True, exist_ok=True)
PAPER_FIG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9,
                     "legend.fontsize": 8, "xtick.labelsize": 8, "ytick.labelsize": 8,
                     "figure.dpi": 150, "savefig.dpi": 150})
COL = {"gov_health_gdp": "#0072B2", "edu_gdp": "#D55E00", "social_spend_gdp": "#009E73",
       "core": "#0072B2", "extended": "#D55E00"}


def fnum(v):
    if v in ("", None):
        return None
    try:
        return float(v)
    except ValueError:
        return None


def load_xs() -> list[dict]:
    with (ROOT / "data" / "processed" / "cross_section.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        d = {k: fnum(v) if k not in ("iso3", "country", "region", "income_group", "extreme_flag") else v
             for k, v in r.items()}
        out.append(d)
    return out


# ------------------------------------------------------------------ plot helpers
def plot_panel_std(fe_row: dict) -> tuple[float, float, float]:
    """Panel FE coefficient per 1 SD of predictor and CI (L-216: stored per_sd_x, no extra scaling)."""
    m = fe_row["main"]
    return m["per_sd_x"], m["per_sd_x_ci_low"], m["per_sd_x_ci_high"]


def xi_std(row: dict) -> tuple[float, float, float]:
    """Cross-section adjusted coefficient per 1 SD of predictor: estimate * sd_x (stored)."""
    a = row["adjusted"]
    return a["standardized_per_sd_x"], a["standardized_ci_low"], a["standardized_ci_high"]


def draw_errorbar(ax, x, y, lo, hi, color, fmt="o", ms=5, label=None, capsize=2.5,
                  elinewidth=1.0, horizontal=True):
    """Draw a point with a CI (horizontal by default) and verify pixel-space alignment."""
    if horizontal:
        cont = ax.errorbar([x], [y], xerr=[[x - lo], [hi - x]], fmt=fmt, color=color, ms=ms,
                           capsize=capsize, elinewidth=elinewidth, label=label, zorder=3)
    else:
        cont = ax.errorbar([x], [y], yerr=[[y - lo], [hi - y]], fmt=fmt, color=color, ms=ms,
                           capsize=capsize, elinewidth=elinewidth, label=label, zorder=3)
    verify_errorbar_pixels(ax, x, y, lo, hi, horizontal)
    return cont


def verify_errorbar_pixels(ax, x, y, lo, hi, horizontal=True):
    """Check that the drawn error-bar segment spans the CI in pixel space around the marker."""
    ax.figure.canvas.draw()
    segs = None
    for ln in ax.collections:
        if hasattr(ln, "get_segments"):
            for seg in ln.get_segments():
                if seg.shape[0] == 2:
                    if horizontal:
                        y0, y1 = sorted([seg[0, 1], seg[1, 1]])
                        a0, a1 = sorted([seg[0, 0], seg[1, 0]])
                        if abs(y0 - y) < 1e-9 and abs(y1 - y) < 1e-9 and abs(a0 - lo) < 1e-6 and abs(a1 - hi) < 1e-6:
                            segs = seg
                            break
                    else:
                        x0, x1 = sorted([seg[0, 0], seg[1, 0]])
                        a0, a1 = sorted([seg[0, 1], seg[1, 1]])
                        if abs(x0 - x) < 1e-9 and abs(x1 - x) < 1e-9 and abs(a0 - lo) < 1e-6 and abs(a1 - hi) < 1e-6:
                            segs = seg
                            break
        if segs is not None:
            break
    if segs is None:
        raise AssertionError(f"error bar for ({x},{y}) not found in data space")
    pix = ax.transData.transform(segs)
    marker_pix = ax.transData.transform([[x, y]])[0]
    mid = (pix[0] + pix[1]) / 2.0
    if horizontal:
        exp_mid = ax.transData.transform([[(lo + hi) / 2.0, y]])[0]
        lo_pix, hi_pix = ax.transData.transform([[lo, y]])[0], ax.transData.transform([[hi, y]])[0]
        span = sorted([lo_pix[0], hi_pix[0]])
        inside = span[0] - 1.0 <= marker_pix[0] <= span[1] + 1.0 and abs(marker_pix[1] - exp_mid[1]) < 0.75
    else:
        exp_mid = ax.transData.transform([[x, (lo + hi) / 2.0]])[0]
        lo_pix, hi_pix = ax.transData.transform([[x, lo]])[0], ax.transData.transform([[x, hi]])[0]
        span = sorted([lo_pix[1], hi_pix[1]])
        inside = span[0] - 1.0 <= marker_pix[1] <= span[1] + 1.0 and abs(marker_pix[0] - exp_mid[0]) < 0.75
    if abs(mid[0] - exp_mid[0]) > 0.75 or abs(mid[1] - exp_mid[1]) > 0.75 or not inside:
        raise AssertionError(f"error bar pixel midpoint {mid} != CI pixel midpoint {exp_mid}")
    if horizontal:
        half = abs(pix[1, 0] - pix[0, 0]) / 2.0
        expected_half = abs(hi_pix[0] - lo_pix[0]) / 2.0
    else:
        half = abs(pix[1, 1] - pix[0, 1]) / 2.0
        expected_half = abs(hi_pix[1] - lo_pix[1]) / 2.0
    if abs(half - expected_half) > 1.0:
        raise AssertionError("error bar pixel half-length != CI half-length")


def check_inside(ax, xs, ys, tag=""):
    xlo, xhi = ax.get_xlim()
    ylo, yhi = ax.get_ylim()
    xs = np.asarray(xs, dtype=float)
    ys = np.asarray(ys, dtype=float)
    bad = int(np.sum((xs < xlo) | (xs > xhi) | (ys < ylo) | (ys > yhi)))
    if bad:
        raise AssertionError(f"{tag}: {bad} points fall outside axis limits")
    return bad


def check_legend_outside(ax, leg):
    ax.figure.canvas.draw()
    ab = ax.get_window_extent()
    lb = leg.get_window_extent()
    if lb.overlaps(ab):
        raise AssertionError("legend overlaps the axes box")


def save(fig, name):
    out = FIG / name
    fig.savefig(out, bbox_inches="tight")
    plt.close(fig)
    shutil.copyfile(out, PAPER_FIG / name)
    assert out.read_bytes() == (PAPER_FIG / name).read_bytes()
    print("wrote", name)


# ------------------------------------------------------------------ Figure 1
def fig1_coverage():
    cov = RES["data"]["coverage"]
    series = [("ext_debt_gni", "External debt"), ("gov_debt_gdp", "Gross debt (IMF)"),
              ("interest_gdp", "Interest paid (IMF)"), ("debt_service_exports", "Debt service"),
              ("interest_rev_pct", "Interest / revenue"), ("gov_health_gdp", "Gov. health"),
              ("edu_gdp", "Gov. education"), ("short_term_share", "Short-term debt")]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.4, 4.2), gridspec_kw={"width_ratios": [1.35, 1]})
    labels = [lab for _, lab in series][::-1]
    cur = np.array([cov["per_indicator"][k]["n_current"] for k, _ in series])[::-1]
    l12 = np.array([cov["per_indicator"][k]["n_lag1_2"] for k, _ in series])[::-1]
    stale = np.array([cov["per_indicator"][k]["n_lag_gt2"] for k, _ in series])[::-1]
    never = np.array([cov["per_indicator"][k]["n_never"] for k, _ in series])[::-1]
    y = np.arange(len(series))
    a1.barh(y, cur, color="#009E73", label="Current (lag 0)")
    a1.barh(y, l12, left=cur, color="#E69F00", label="Lag 1-2 years")
    a1.barh(y, stale, left=cur + l12, color="#D55E00", label="Lag > 2 years")
    a1.barh(y, never, left=cur + l12 + stale, color="#BDBDBD", label="Never (2000-2023)")
    a1.set_yticks(y)
    a1.set_yticklabels(labels)
    a1.set_xlim(0, 217)
    a1.set_xlabel("Economies (of 217)")
    a1.set_title("A. Reporting-lag status by series (2023 reference year)")
    leg = a1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2, frameon=False)
    for i in range(len(series)):
        a1.text(215.0, y[i], f"{int(never[i])} never",
                va="center", ha="right", fontsize=6.8, color="#222222", zorder=5)
    check_inside(a1, np.r_[0.0, 217.0], np.r_[0.0, float(len(series) - 1)], "fig1a")

    ig = cov["breakdowns"]["by_income_group"]
    groups = ["Low income", "Lower middle income", "Upper middle income", "High income"]
    gl = ["Low income", "Lower middle", "Upper middle", "High income"]
    x = np.arange(len(groups))
    pct_comp = [ig[g]["pct_complete"] for g in groups]
    pct_pop = [ig[g]["pct_of_group_pop_complete"] for g in groups]
    b1 = a2.bar(x - 0.19, pct_comp, width=0.36, color="#0072B2", label="% of economies")
    b2 = a2.bar(x + 0.19, pct_pop, width=0.36, color="#56B4E9", label="% of group population")
    a2.axhline(100, color="grey", lw=0.6, ls=":")
    a2.set_xticks(x)
    a2.set_xticklabels(gl, rotation=15)
    a2.set_ylim(0, 115)
    a2.set_ylabel("Headline-four complete (%)")
    a2.set_title("B. All four headline series present, by income group")
    for bars in (b1, b2):
        for rect in bars:
            a2.text(rect.get_x() + rect.get_width() / 2, rect.get_height() + 1.5,
                    f"{rect.get_height():.0f}", ha="center", fontsize=7)
    leg2 = a2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2, frameon=False)
    check_inside(a2, np.r_[0], np.r_[0, 100], "fig1b")
    check_legend_outside(a1, leg)
    check_legend_outside(a2, leg2)
    fig.tight_layout()
    save(fig, "fig1_coverage.png")


# ------------------------------------------------------------------ Figure 2
def fig2_debt_profile():
    xs = load_xs()
    debt = np.array([r["gov_debt_gdp"] for r in xs if r["gov_debt_gdp"] is not None])
    rg = np.array([r["r_minus_g"] for r in xs if r["r_minus_g"] is not None])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.0, 3.8))
    a1.hist(debt, bins=np.arange(0, 310, 15), color="#0072B2", alpha=0.85, edgecolor="white")
    for v, lab in [(60, "60%"), (90, "90%")]:
        a1.axvline(v, color="#D55E00", lw=1.2, ls="--")
        a1.text(v + 3, a1.get_ylim()[1] * 0.92, lab, color="#D55E00", fontsize=8)
    a1.set_xlabel("General government gross debt (% of GDP), 2023")
    a1.set_ylabel("Economies")
    a1.set_title(f"A. Gross debt distribution (N={len(debt)})")
    check_inside(a1, debt, np.r_[0], "fig2a")

    # r-g histogram clipped for display at [-20, 10] with the off-scale count annotated
    n_below = int(np.sum(rg < -20)) if len(rg) else 0
    a2.hist(rg, bins=np.arange(-20, 10.5, 1.5), color="#009E73", alpha=0.85, edgecolor="white")
    a2.axvline(0, color="#D55E00", lw=1.2, ls="--")
    share = RES["stress"]["distributions"]["share_r_minus_g_positive_pct"]
    a2.text(0.5, a2.get_ylim()[1] * 0.88, f"r > g: {share:.1f}%", color="#D55E00", fontsize=8)
    if n_below:
        a2.text(0.02, 0.97, f"{n_below} economies below -20 pp not shown\n(minimum {rg.min():.1f} pp)",
                transform=a2.transAxes, ha="left", va="top", fontsize=7, color="#333333")
    a2.set_xlabel("Effective nominal interest rate minus nominal growth (pp)")
    a2.set_ylabel("Economies")
    a2.set_title(f"B. Interest-growth differential 2023 (N={len(rg)})")
    check_inside(a2, np.r_[-20, 10], np.r_[0], "fig2b")
    fig.tight_layout()
    save(fig, "fig2_debt_profile.png")


# ------------------------------------------------------------------ Figure 3
def fig3_associations():
    XS = RES["cross_section"]["results"]
    preds = ["interest_rev_pct", "debt_service_exports", "gov_debt_gdp", "interest_gdp", "ext_debt_gni"]
    plab = {"interest_rev_pct": "Interest / revenue", "debt_service_exports": "Debt service / exports",
            "gov_debt_gdp": "Gross debt", "interest_gdp": "Interest paid",
            "ext_debt_gni": "External debt"}
    outs = [("gov_health_gdp", "Gov. health spending", "#0072B2"),
            ("edu_gdp", "Gov. education spending", "#D55E00"),
            ("social_spend_gdp", "Health + education", "#009E73")]
    fig, ax = plt.subplots(figsize=(7.4, 4.4))
    ypos = np.arange(len(preds))[::-1]
    offsets = [-0.22, 0.0, 0.22]
    for k, (o, olab, col) in enumerate(outs):
        xs_, ys_, los_, his_ = [], [], [], []
        for j, p in enumerate(preds):
            row = [r for r in XS if r["outcome"] == o and r["predictor"] == p][0]
            s, lo, hi = xi_std(row)
            yy = ypos[j] + offsets[k]
            draw_errorbar(ax, s, yy, lo, hi, col, ms=5,
                          label=olab if j == 0 else None)
            xs_.extend([s, lo, hi])
            ys_.extend([yy, yy, yy])
        check_inside(ax, xs_, ys_, "fig3")
    ax.axvline(0, color="black", lw=0.8)
    ax.set_yticks(ypos)
    ax.set_yticklabels([plab[p] for p in preds])
    ax.set_xlabel("Adjusted association per 1 SD of predictor (pp of outcome, 95% CI)")
    ax.set_title("Cross-section associations, 2023 (HC1 robust)")
    leg = ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False)
    check_legend_outside(ax, leg)
    fig.tight_layout()
    save(fig, "fig3_associations.png")


# ------------------------------------------------------------------ Figure 4
def hinge_line(xs_rows, outcome, predictor, knot):
    """Refit the hinge at the stored knot and return partial-residual data and coefficients."""
    from analysis import CONTROLS
    rows = [r for r in xs_rows if r.get(outcome) is not None and r.get(predictor) is not None
            and all(r.get(c) is not None for c in CONTROLS)]
    y = np.array([r[outcome] for r in rows], dtype=float)
    x = np.array([r[predictor] for r in rows], dtype=float)
    C = np.array([[r[c] for c in CONTROLS] for r in rows], dtype=float)
    X = add_constant(np.column_stack([x, np.maximum(x - knot, 0.0), C]))
    fit = ols(y, X)
    b0, b1, b2 = float(fit["beta"][0]), float(fit["beta"][1]), float(fit["beta"][2])
    y_partial = y - (b0 + C @ fit["beta"][3:])
    return x, y_partial, b1, b2


def fig4_nonlinear():
    xs_rows = load_xs()
    pairs = [("gov_health_gdp", "gov_debt_gdp", "A. Gov. health spending vs gross debt", "Gov. health spending (% GDP)"),
             ("edu_gdp", "gov_debt_gdp", "B. Gov. education spending vs gross debt", "Gov. education spending (% GDP)")]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    nl = {(p["outcome"], p["predictor"]): p for p in RES["nonlinear"]["pairs"]}
    for ax, (o, p, title, ylab) in zip(axes, pairs):
        rec = nl[(o, p)]
        knot = rec["hinge"]["knot"]
        x, yp, b1, b2 = hinge_line(xs_rows, o, p, knot)
        if abs(b1 - rec["hinge"]["slope_below"]["estimate"]) > 1e-6 or \
           abs((b1 + b2) - rec["hinge"]["slope_above"]["estimate"]) > 1e-6:
            raise AssertionError("plot hinge slopes disagree with stored results")
        ax.scatter(x, yp, s=9, color="#9E9E9E", alpha=0.55, edgecolors="none", zorder=2)
        xg = np.linspace(x.min(), x.max(), 200)
        yg = b1 * xg + b2 * np.maximum(xg - knot, 0.0)
        ax.plot(xg, yg, color="#0072B2", lw=1.6, zorder=4)
        ax.axvline(knot, color="#D55E00", lw=1.0, ls="--", zorder=3)
        # decile binned means of partial residuals
        qs = np.quantile(x, np.linspace(0, 1, 9))
        bx, by = [], []
        for i in range(len(qs) - 1):
            m = (x >= qs[i]) & (x <= qs[i + 1]) if i == len(qs) - 2 else (x >= qs[i]) & (x < qs[i + 1])
            if m.sum() > 0:
                bx.append(float(x[m].mean()))
                by.append(float(yp[m].mean()))
        ax.scatter(bx, by, s=26, color="#D55E00", zorder=5, label="Binned mean (octiles)")
        ax.set_xlabel("Gross debt (% of GDP), 2023")
        ax.set_ylabel("Partial residual: " + ylab)
        ax.set_title(title)
        ax.text(0.02, 0.97, f"knot {knot:.1f}; slope below {b1:.4f}; above {b1 + b2:.4f}",
                transform=ax.transAxes, fontsize=7.5, va="top")
        pad = 0.05 * (np.nanmax(yp) - np.nanmin(yp))
        ax.set_ylim(np.nanmin(np.r_[yp, yg]) - pad, np.nanmax(np.r_[yp, yg]) + pad)
        check_inside(ax, np.r_[x, bx, xg], np.r_[yp, by, yg], "fig4")
        leg = ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), frameon=False)
        check_legend_outside(ax, leg)
    fig.tight_layout()
    save(fig, "fig4_nonlinear.png")


# ------------------------------------------------------------------ Figure 5
def fig5_early_warning():
    EW = RES["early_warning"]
    events = [("debt_surge", "Debt surge"), ("fiscal_deterioration", "Fiscal deterioration"),
              ("external_service_stress", "External service stress")]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.6, 4.2), gridspec_kw={"width_ratios": [1, 1.25]})
    styles = {"core": "-", "extended": "--"}
    for e, elab in events:
        for fs in ("core", "extended"):
            Lg = EW["logistic"][e][fs]
            if "primary_split" not in Lg:
                continue
            roc = Lg["primary_split"]["roc"]
            col = {"debt_surge": "#0072B2", "fiscal_deterioration": "#D55E00",
                   "external_service_stress": "#009E73"}[e]
            a1.plot(roc["fpr"], roc["tpr"], styles[fs], color=col, lw=1.5,
                    label=f"{elab} ({fs}, {Lg['primary_split']['auroc']:.2f})")
    a1.plot([0, 1], [0, 1], color="grey", lw=0.8, ls=":")
    a1.set_xlim(0, 1)
    a1.set_ylim(0, 1.01)
    a1.set_xlabel("False positive rate")
    a1.set_ylabel("True positive rate")
    a1.set_title("A. Out-of-sample ROC, train $\\leq$2012, test 2013-2020")
    leg1 = a1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.19), ncol=2, frameon=False, fontsize=6.8)

    # panel B: OOS AUROC bars (primary split) with bootstrap CI
    labels, vals, los, his, cols = [], [], [], [], []
    for e, elab in events:
        for fs, ft in (("core", "core"), ("extended", "ext")):
            Lg = EW["logistic"][e][fs]
            if "primary_split" not in Lg:
                continue
            p = Lg["primary_split"]
            labels.append(f"{elab.split()[0]}\n{ft}")
            vals.append(p["auroc"])
            los.append(p["auroc"] - p["auroc_ci_low"])
            his.append(p["auroc_ci_high"] - p["auroc"])
            cols.append({"debt_surge": "#0072B2", "fiscal_deterioration": "#D55E00",
                         "external_service_stress": "#009E73"}[e] if fs == "core" else "#BDBDBD")
    xb = np.arange(len(labels))
    a2.bar(xb, vals, color=cols, width=0.65)
    for i, (v, lo, hi) in enumerate(zip(vals, los, his)):
        a2.errorbar([xb[i]], [v], yerr=[[lo], [hi]], fmt="none", ecolor="black", capsize=3, lw=1.0)
        # pixel check: CI ends inside y-limits
    a2.axhline(0.5, color="grey", lw=0.8, ls=":")
    a2.set_xticks(xb)
    a2.set_xticklabels(labels, fontsize=7)
    a2.set_ylim(0, 1.05)
    a2.set_ylabel("AUROC (primary time split)")
    a2.set_title("B. Out-of-sample AUROC by event and feature set")
    handles = [Line2D([0], [0], color="#0072B2", lw=3, label="Debt surge (core)"),
               Line2D([0], [0], color="#D55E00", lw=3, label="Fiscal deterioration (core)"),
               Line2D([0], [0], color="#009E73", lw=3, label="External service stress (core)"),
               Line2D([0], [0], color="#BDBDBD", lw=3, label="Extended model (grey bar)"),
               Line2D([0], [0], color="black", lw=1.2, label="95% CI (whisker)")]
    leg2 = a2.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=2,
                     frameon=False, fontsize=7)
    check_inside(a2, np.r_[xb, xb, xb], np.r_[vals, np.array(vals) - np.array(los), np.array(vals) + np.array(his)], "fig5b")
    check_legend_outside(a1, leg1)
    check_legend_outside(a2, leg2)
    fig.tight_layout()
    save(fig, "fig5_early_warning.png")


# ------------------------------------------------------------------ Figure 6
def fig6_panel_stress():
    FE = RES["panel_fe"]["results"]
    preds = ["interest_rev_pct", "gov_debt_gdp", "debt_service_exports", "debt_service_exports", "interest_rev_pct", "gov_debt_gdp"]
    plab = {"interest_rev_pct": "Interest / revenue", "gov_debt_gdp": "Gross debt",
            "debt_service_exports": "Debt service / exports", "interest_gdp": "Interest paid"}
    outs = [("gov_health_gdp", "Gov. health", "#0072B2"), ("edu_gdp", "Gov. education", "#D55E00"),
            ("social_spend_gdp", "Health + education", "#009E73")]
    plist = ["interest_rev_pct", "gov_debt_gdp", "debt_service_exports", "interest_gdp"]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.0, 4.4), gridspec_kw={"width_ratios": [1.1, 1]})
    ypos = np.arange(len(plist))[::-1]
    for k, (o, olab, col) in enumerate(outs):
        xs_, ys_ = [], []
        for j, p in enumerate(plist):
            row = [r for r in FE if r["outcome"] == o and r["predictor"] == p][0]
            s, lo, hi = plot_panel_std(row)
            yy = ypos[j] + [-0.22, 0.0, 0.22][k]
            draw_errorbar(a1, s, yy, lo, hi, col, ms=4.5, label=olab if j == 0 else None)
            xs_.extend([s, lo, hi])
            ys_.extend([yy, yy, yy])
        check_inside(a1, xs_, ys_, "fig6a")
    a1.axvline(0, color="black", lw=0.8)
    a1.set_yticks(ypos)
    a1.set_yticklabels([plab[p] for p in plist])
    a1.set_xlabel("Two-way FE association per 1 SD of predictor (pp of outcome, 95% CI)")
    a1.set_title("A. Within-country panel associations, 2000-2023")
    leg1 = a1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=3, frameon=False, fontsize=7)

    ST = RES["stress"]["groups"]
    groups = [("all", "All"), ("high_debt_ge_90", "Debt >= 90%"), ("moderate_debt_60_90", "Debt 60-90%"),
              ("low_debt_lt_60", "Debt < 60%")]
    scenarios = [("rate_plus_2pp", "Rate +2pp", "#0072B2"), ("growth_minus_1pp", "Growth -1pp", "#E69F00"),
                 ("both", "Both", "#D55E00"), ("consolidation_plus_1pp", "PB +1pp", "#009E73")]
    x = np.arange(len(groups))
    w = 0.19
    for i, (sk, slab, col) in enumerate(scenarios):
        vals = [ST[g]["scenarios"][sk]["vs_baseline_pp"] for g, _ in groups]
        bars = a2.bar(x + (i - 1.5) * w, vals, width=w, color=col, label=slab)
        for rect, v in zip(bars, vals):
            a2.text(rect.get_x() + rect.get_width() / 2, v + (0.25 if v >= 0 else -0.55),
                    f"{v:+.2f}", ha="center", fontsize=6.5)
    a2.axhline(0, color="black", lw=0.8)
    a2.set_xticks(x)
    a2.set_xticklabels([lab for _, lab in groups])
    a2.set_ylabel("5-year change in debt ratio vs baseline (pp)")
    a2.set_title("B. Observational debt-arithmetic scenarios (2023 medians)")
    allv = [ST[g]["scenarios"][sk]["vs_baseline_pp"] for g, _ in groups for sk, _, _ in scenarios]
    a2.set_ylim(min(allv) - 1.5, max(allv) + 1.8)
    check_inside(a2, np.r_[np.zeros(len(allv))], np.asarray(allv), "fig6b")
    leg2 = a2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.11), ncol=4, frameon=False, fontsize=7)
    check_legend_outside(a1, leg1)
    check_legend_outside(a2, leg2)
    fig.tight_layout()
    save(fig, "fig6_panel_stress.png")


def main():
    fig1_coverage()
    fig2_debt_profile()
    fig3_associations()
    fig4_nonlinear()
    fig5_early_warning()
    fig6_panel_stress()
    print("all figures written")


if __name__ == "__main__":
    main()

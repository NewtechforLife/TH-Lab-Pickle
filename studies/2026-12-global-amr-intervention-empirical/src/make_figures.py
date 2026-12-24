#!/usr/bin/env python3
"""Make the five figures of Study 28 from results/analysis_results.json (+ processed
country_coverage.csv for Figure 1). Deterministic, CPU-only (matplotlib Agg).

All legends are placed outside the plotting axes so they cannot cover data marks
(LESSONS L-196). Figure copies are written to figures/ and paper/figures/ byte-identical.

Usage: python3 src/make_figures.py
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import analysis as an  # noqa: E402
import stats_utils as su  # noqa: E402
RES = json.loads((ROOT / "results" / "analysis_results.json").read_text(encoding="utf-8"))
FIGDIR = ROOT / "figures"
PAPER_FIGDIR = ROOT / "paper" / "figures"

FIG_NAMES = ["fig1_surveillance_gap.png", "fig2_associations.png", "fig3_nonlinear.png",
             "fig4_scenarios.png", "fig5_consumption.png"]

plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
    "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150,
    "savefig.dpi": 150, "svg.hashsalt": "s28", "figure.constrained_layout.use": False,
})

PRED_LABELS = {
    "wash_ws": "WASH composite", "water_basic": "Basic drinking water",
    "sanitation_basic": "Basic sanitation", "handwashing": "Basic handwashing",
    "wash_all3": "WASH (3 components)", "dtp3": "DTP3 immunisation",
    "measles": "Measles immunisation", "amc_ddd": "Antibiotic consumption (AMC)",
    "aware_access": "AWaRe Access share",
}
INC_LABELS = {"High income": "High income", "Upper middle income": "Upper-middle income",
              "Lower middle income": "Lower-middle income", "Low income": "Low income"}


def _save(fig, name: str) -> None:
    FIGDIR.mkdir(parents=True, exist_ok=True)
    PAPER_FIGDIR.mkdir(parents=True, exist_ok=True)
    out = FIGDIR / name
    fig.savefig(out, format="png", metadata={"Software": "matplotlib"})
    plt.close(fig)
    (PAPER_FIGDIR / name).write_bytes(out.read_bytes())


# ------------------------------------------------------------------------------
def fig1() -> None:
    inc = RES["surveillance"]["by_income"]
    reg = sorted(RES["surveillance"]["by_region"], key=lambda r: r["pct_population_no_amr"])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.4, 3.3),
                                   gridspec_kw={"width_ratios": [1, 1.15]})
    y = np.arange(len(inc))[::-1]
    h = 0.36
    amr = [r["pct_amr"] for r in inc]
    amc = [r["pct_amc"] for r in inc]
    b1 = ax1.barh(y + h / 2, amr, height=h, color="#2b6cb0", label="GLASS AMR reporting")
    b2 = ax1.barh(y - h / 2, amc, height=h, color="#90b4d8", label="GLASS AMC reporting")
    for bars in (b1, b2):
        for bar in bars:
            w = bar.get_width()
            ax1.text(w + 1.0, bar.get_y() + bar.get_height() / 2, f"{w:.0f}%",
                     va="center", ha="left", fontsize=7)
    ax1.set_yticks(y)
    ax1.set_yticklabels([f"{INC_LABELS[r['group']]}\n(n={r['n_countries']})" for r in inc], fontsize=7.5)
    ax1.set_xlim(0, 92)
    ax1.set_xlabel("Countries with any 2016–2024 GLASS data (%)")
    ax1.set_title("(a) Reporting by income group", loc="left")
    ax1.axvline(0, color="0.3", lw=0.6)

    yr = np.arange(len(reg))
    vals = [r["pct_population_no_amr"] for r in reg]
    bars = ax2.barh(yr, vals, color="#c53030")
    for bar, r in zip(bars, reg):
        w = bar.get_width()
        ax2.text(w + 1.0, bar.get_y() + bar.get_height() / 2,
                 f"{w:.0f}%  (n={r['n_countries']})", va="center", ha="left", fontsize=7)
    ax2.set_yticks(yr)
    ax2.set_yticklabels([r["group"].replace("Middle East, North Africa, Afghanistan & Pakistan",
                                            "Middle East, N. Africa,\nAfghanistan & Pakistan")
                         for r in reg], fontsize=7)
    ax2.set_xlim(0, 110)
    ax2.set_xticks(np.arange(0, 101, 20))
    ax2.set_xlabel("Population without GLASS AMR data (%)")
    ax2.set_title("(b) Uncovered population by region", loc="left")
    ax2.axvline(0, color="0.3", lw=0.6)

    handles, labels = ax1.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False,
               bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    _save(fig, "fig1_surveillance_gap.png")


def fig2() -> None:
    keys = ["wash_ws", "water_basic", "sanitation_basic", "handwashing", "wash_all3",
            "dtp3", "measles", "amc_ddd", "aware_access"]
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.9), sharey=True)
    for ax, (outcome, title) in zip(axes, (("ecoli_3gc", r"$E.$ coli 3GC resistance"),
                                           ("mrsa", "MRSA bloodstream"))):
        ys = np.arange(len(keys))[::-1]
        for i, k in enumerate(keys):
            y = ys[i]
            b = RES["associations"][outcome][k]["bivar"]
            a = RES["associations"][outcome][k]["adj"]
            ax.plot([b["ci_low"], b["ci_high"]], [y + 0.16, y + 0.16], color="0.55", lw=1.2)
            ax.plot(b["estimate"], y + 0.16, "o", mfc="white", mec="0.45", ms=4.5)
            ax.plot([a["ci_low"], a["ci_high"]], [y - 0.16, y - 0.16], color="#2b6cb0", lw=1.4)
            ax.plot(a["estimate"], y - 0.16, "o", color="#2b6cb0", ms=4.5)
        ax.axvline(0, color="0.2", lw=0.8, ls="--")
        ax.set_yticks(ys)
        ax.set_yticklabels([PRED_LABELS[k] for k in keys], fontsize=7.5)
        ax.set_xlabel("Resistance change (pp per 1 SD)")
        ax.set_title(title, loc="left")
        ax.set_xlim(-22, 15)
    from matplotlib.lines import Line2D
    h = [Line2D([0], [0], color="0.55", marker="o", mfc="white", mec="0.45", label="Bivariate"),
         Line2D([0], [0], color="#2b6cb0", marker="o", label="Adjusted (GDP, health spending, urbanisation, population)")]
    fig.legend(handles=h, loc="lower center", ncol=1, frameon=False, bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    _save(fig, "fig2_associations.png")


def fig3_ylim(nl: dict) -> tuple[float, float]:
    """Axis limits of one Figure 3 panel: the union of the CI band and every observed country.

    Limits fitted to the CI band alone cut 36-59% of the observed points (independent audit
    M3). The panel must show every observed point, with a small margin below the lowest
    point for the rug and above the highest band edge. Exported so a test can check that no
    observed y lies outside the axis.
    """
    band_lo = [p["lo"] for p in nl["curve"]]
    band_hi = [p["hi"] for p in nl["curve"]]
    obs_y = [o["y"] for o in nl["observed"]]
    data_lo = min(min(band_lo), min(obs_y))
    data_hi = max(max(band_hi), max(obs_y))
    span = data_hi - data_lo
    y_lo = max(-5.0, data_lo - 0.10 * span)
    y_hi = min(105.0, data_hi + 0.05 * span)
    return min(y_lo, data_lo), max(y_hi, data_hi)


def fig3() -> None:
    fig, axes = plt.subplots(2, 2, figsize=(7.4, 5.4))
    panels = [("ecoli_3gc", "wash_ws", r"(a) $E.$ coli 3GC vs WASH composite"),
              ("ecoli_3gc", "dtp3", r"(b) $E.$ coli 3GC vs DTP3 immunisation"),
              ("mrsa", "wash_ws", r"(c) MRSA vs WASH composite"),
              ("mrsa", "dtp3", r"(d) MRSA vs DTP3 immunisation")]
    for ax, (outcome, pred, title) in zip(axes.ravel(), panels):
        nl = RES["nonlinear"][outcome][pred]
        xs = [p["x"] for p in nl["curve"]]
        ys = [p["y"] for p in nl["curve"]]
        lo = [p["lo"] for p in nl["curve"]]
        hi = [p["hi"] for p in nl["curve"]]
        ax.fill_between(xs, lo, hi, color="#2b6cb0", alpha=0.18, lw=0)
        ax.plot(xs, ys, color="#2b6cb0", lw=1.8)
        obs = nl["observed"]
        ox = np.array([o["x"] for o in obs])
        oy = np.array([o["y"] for o in obs])
        ax.plot(ox, oy, "o", ms=3.0, color="0.25", alpha=0.55)
        y_lo, y_hi = fig3_ylim(nl)
        span = y_hi - y_lo
        ax.vlines(ox, y_lo + 0.02 * span, y_lo + 0.05 * span, color="0.45", lw=0.5, alpha=0.6)
        ax.set_ylim(y_lo, y_hi)
        ax.set_yticks(np.arange(0, 101, 20))
        ax.set_title(title, loc="left")
        ax.set_xlabel(f"{PRED_LABELS[pred]} (%)")
        ax.set_ylabel("Resistance (%)")
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    h = [Line2D([0], [0], color="#2b6cb0", lw=1.8, label="Adjusted spline prediction"),
         Patch(facecolor="#2b6cb0", alpha=0.18, label="95% CI"),
         Line2D([0], [0], marker="o", color="0.25", ls="none", ms=3.5, label="Observed countries (rug at axis bottom)")]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    _save(fig, "fig3_nonlinear.png")


def fig4() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 4.2), sharex=True)
    rows = [("wash_ws", "median", "WASH → median"), ("wash_ws", "p75", "WASH → 75th pct"),
            ("dtp3", "median", "DTP3 → median"), ("dtp3", "p75", "DTP3 → 75th pct"),
            ("aware_access", "median", "AWaRe Access → median"),
            ("aware_access", "p75", "AWaRe Access → 75th pct")]
    for ax, (outcome, title) in zip(axes, (("ecoli_3gc", r"$E.$ coli 3GC resistance"),
                                           ("mrsa", "MRSA bloodstream"))):
        ys = np.arange(len(rows))[::-1]
        for i, (pred, tgt, lab) in enumerate(rows):
            t = RES["scenario"][pred][outcome]["targets"][tgt]
            y = ys[i]
            for off, kind, color, marker, mfc in (
                    (0.20, "linear_marginal", "0.55", "^", "white"),
                    (0.0, "linear_adjusted", "#2b6cb0", "o", "#2b6cb0"),
                    (-0.20, "spline_adjusted", "#c53030", "s", "#c53030")):
                r = t[kind]
                ax.plot([r["ci_low"], r["ci_high"]], [y + off, y + off], color=color, lw=1.1,
                        alpha=0.9)
                ax.plot(r["estimate"], y + off, marker, color=color, mfc=mfc, mec=color, ms=4.2)
        ax.axvline(0, color="0.2", lw=0.8, ls="--")
        ax.set_yticks(ys)
        ax.set_yticklabels([r[2] for r in rows], fontsize=7.5)
        ax.set_xlabel("Change in resistance (pp)")
        ax.set_title(title, loc="left")
        ax.set_xlim(-40, 35)
    from matplotlib.lines import Line2D
    h = [Line2D([0], [0], color="#2b6cb0", marker="o", label="Adjusted linear"),
         Line2D([0], [0], color="#c53030", marker="s", label="Adjusted spline"),
         Line2D([0], [0], color="0.55", marker="^", mfc="white", label="Marginal (unadjusted)")]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    _save(fig, "fig4_scenarios.png")


def fig5() -> None:
    cs = list(csv.DictReader((ROOT / "data" / "processed" / "cross_section.csv").open(encoding="utf-8")))

    def fl(r, k):
        v = r.get(k)
        return float(v) if v not in (None, "") else None

    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.4))
    for ax, (pred, xlabel, title) in zip(axes, (
            ("amc_ddd", "Antibiotic consumption (DDD per 1,000 per day)", "(a) Antibiotic consumption"),
            ("aware_access", "AWaRe Access share of consumption (%)", "(b) AWaRe Access share"))):
        data = [r for r in cs if fl(r, pred) is not None and fl(r, "ecoli_3gc") is not None
                and all(fl(r, c) is not None for c in ("log_gdp", "log_health", "urban_pct", "log_pop"))]
        x = np.array([fl(r, pred) for r in data])
        y = np.array([fl(r, "ecoli_3gc") for r in data])
        ax.plot(x, y, "o", ms=3.6, color="0.3", alpha=0.6)
        for r in data:
            if r["iso3"] in ("KOR", "JPN", "DEU", "ZAF", "RWA", "ZWE"):
                off = {"KOR": (4, 3), "JPN": (4, -7), "DEU": (-14, 4), "ZAF": (4, 3),
                       "RWA": (4, 3), "ZWE": (4, -6)}.get(r["iso3"], (3, 2))
                if pred == "aware_access":
                    # panel (b) packs the high-income cluster near DEU and the fit line near ZWE
                    off = {"KOR": (4, 3), "JPN": (4, -7), "DEU": (-7, -12), "ZAF": (4, 3),
                           "RWA": (4, 3), "ZWE": (-22, 10)}.get(r["iso3"], (3, 2))
                ax.annotate(r["iso3"], (fl(r, pred), fl(r, "ecoli_3gc")), xytext=off,
                            textcoords="offset points", fontsize=6.5, color="0.15")
        # adjusted linear fit: covariates held at their sample means (z = 0)
        a = RES["associations"]["ecoli_3gc"][pred]["adj"]
        mu, sd = a["x_mean"], a["x_sd"]
        fit = RES["associations"]["ecoli_3gc"][pred]
        # recover intercept from the model: mean(y) - b*mean(z) - sum(b_c*mean(z_c)) = mean(y) since z means 0
        ybar = float(np.mean(y))
        grid = np.linspace(x.min(), x.max(), 60)
        # exact intercept and control terms require the full model: recompute from stats_utils path
        X, names, meta = an.design_matrix(data, pred, an.CTRL_FULL)
        m = su.ols(y, X)
        # prediction at mean covariates: build rows [1, z, 0,0,0,0]
        Xg = np.column_stack([np.ones_like(grid), (grid - mu) / sd,
                              np.zeros((len(grid), len(an.CTRL_FULL)))])
        pred_y, lo, hi = su.spline_predict_ci(Xg, m["beta"], m["cov_hc1"], m["df"])
        ax.fill_between(grid, lo, hi, color="#2b6cb0", alpha=0.18, lw=0)
        ax.plot(grid, pred_y, color="#2b6cb0", lw=1.8)
        ax.set_xlabel(xlabel)
        ax.set_ylabel(r"$E.$ coli 3GC resistance (%)")
        ax.set_title(f"{title} (n={a['n']})", loc="left")
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    h = [Line2D([0], [0], marker="o", color="0.3", ls="none", ms=3.6, label="Countries (2024 or latest)"),
         Line2D([0], [0], color="#2b6cb0", lw=1.8, label="Adjusted fit (controls at means)"),
         Patch(facecolor="#2b6cb0", alpha=0.18, label="95% CI")]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    _save(fig, "fig5_consumption.png")


def main() -> None:
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    print("wrote", ", ".join(FIG_NAMES))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Make the six figures of Study 29 from results/analysis_results.json (+ processed CSVs
for Figure 1). Deterministic, CPU-only (matplotlib Agg).

All legends are placed outside the plotting axes so they cannot cover data marks.
Every axis is set to include all observed points (no clipping). Figure copies are written
to figures/ and paper/figures/ byte-identical.

Usage: python3 src/make_figures.py
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "data" / "processed"
RES = json.loads((ROOT / "results" / "analysis_results.json").read_text(encoding="utf-8"))
FIGDIR = ROOT / "figures"
PAPER_FIGDIR = ROOT / "paper" / "figures"

FIG_NAMES = ["fig1_transition.png", "fig2_blind_spots.png", "fig3_associations.png",
             "fig4_nonlinear.png", "fig5_levers.png", "fig6_panel_fe.png"]

plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9,
    "xtick.labelsize": 8, "ytick.labelsize": 8, "legend.fontsize": 8,
    "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 150,
    "savefig.dpi": 150, "svg.hashsalt": "s29", "figure.constrained_layout.use": False,
})

OUTCOME_LABELS = {
    "health_exp_gdp": "Health exp. (% GDP)",
    "gov_health_gdp": "Gov. health (% GDP)",
    "pub_health_share": "Public share (%)",
    "oop_health_pct": "Out-of-pocket (%)",
    "gdp_growth": "Real GDP growth (%)",
    "tax_gdp": "Tax revenue (% GDP)",
    "gov_debt_gdp": "Gov. debt (% GDP)",
    "gov_rev_gdp": "Gov. revenue (% GDP)",
    "gov_exp_gdp": "Gov. expenditure (% GDP)",
    "flfp": "Female LFP (%)",
    "lfp_total": "Total LFP (%)",
    "emp_ratio": "Employment ratio (%)",
}
INC_LABELS = {"High income": "High income", "Upper middle income": "Upper-middle income",
              "Lower middle income": "Lower-middle income", "Low income": "Low income"}
LEVER_LABELS = {"life_exp": "Life expectancy", "fertility": "Fertility",
                "flfp": "Female LFP"}
REV = {v: k for k, v in OUTCOME_LABELS.items()}


def _save(fig, name: str) -> None:
    FIGDIR.mkdir(parents=True, exist_ok=True)
    PAPER_FIGDIR.mkdir(parents=True, exist_ok=True)
    out = FIGDIR / name
    fig.savefig(out, format="png", metadata={"Software": "matplotlib"})
    plt.close(fig)
    (PAPER_FIGDIR / name).write_bytes(out.read_bytes())


def _fl(v):
    return None if v in (None, "") else float(v)


# ------------------------------------------------------------------------------
def fig1() -> None:
    series = list(csv.DictReader((PROC / "un_wpp_series.csv").open(encoding="utf-8")))
    un = list(csv.DictReader((PROC / "un_wpp_country.csv").open(encoding="utf-8")))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.4, 3.6),
                                   gridspec_kw={"width_ratios": [1.25, 1]})
    colors = {"KOR": "#c53030", "JPN": "#2b6cb0", "DEU": "#2f855a", "CHN": "#b7791f",
              "IND": "#805ad5", "USA": "#4a5568", "WORLD": "0.2"}
    names = {"KOR": "Korea", "JPN": "Japan", "DEU": "Germany", "CHN": "China",
             "IND": "India", "USA": "United States", "WORLD": "World"}
    for code in ("USA", "IND", "WORLD", "CHN", "DEU", "JPN", "KOR"):
        rows = [r for r in series if r["code"] == code and int(r["year"]) <= 2050]
        years = [int(r["year"]) for r in rows]
        vals = [float(r["share65"]) for r in rows]
        est = [(y, v) for y, v, r in zip(years, vals, rows) if r["projected"] == "0"]
        pro = [(y, v) for y, v, r in zip(years, vals, rows) if r["projected"] == "1"]
        ax1.plot([p[0] for p in est], [p[1] for p in est], color=colors[code], lw=1.6,
                 label=names[code])
        if pro:
            ax1.plot([est[-1][0]] + [p[0] for p in pro], [est[-1][1]] + [p[1] for p in pro],
                     color=colors[code], lw=1.4, ls="--")
    for th in (7, 14, 20):
        ax1.axhline(th, color="0.6", lw=0.6, ls=":")
        if th == 7:
            # placed at the right end: the United States series passes through the left
            # end near 8%, so a left-hand "7%" label would overlap it
            ax1.text(2049, th + 0.6, f"{th}%", fontsize=7, color="0.35", ha="right", va="bottom")
        else:
            ax1.text(1951, th + 0.5, f"{th}%", fontsize=7, color="0.35")
    ax1.set_xlim(1950, 2050)
    ax1.set_ylim(0, 42)
    ax1.set_xlabel("Year")
    ax1.set_ylabel("Population aged 65+ (%)")
    ax1.set_title("(a) 65+ share, estimates to 2023 and projection", loc="left")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=4, frameon=False)

    groups = ["High income", "Upper middle income", "Lower middle income", "Low income"]
    rng = np.random.default_rng(29)
    empty_groups = []
    for i, g in enumerate(groups):
        sp = [int(r["speed_7_14"]) for r in un
              if r["income_group"] == g and r["speed_7_14"] not in ("", None)
              and r["year14_projected"] == "0"]
        if not sp:
            empty_groups.append(i)
            continue
        jit = rng.uniform(-0.16, 0.16, size=len(sp))
        ax2.plot(np.array([i] * len(sp)) + jit, sp, "o", ms=3.2, color="#2b6cb0", alpha=0.55)
        med = float(np.median(sp))
        ax2.plot([i - 0.28, i + 0.28], [med, med], color="#c53030", lw=1.6)
        ax2.text(i + 0.31, med, f"median {med:.0f} (n={len(sp)})", va="center", fontsize=6.5)
    if empty_groups:
        ax2.text(sum(empty_groups) / len(empty_groups), 6,
                 "no economy completed\nthe 7%→14% transition\nby 2023", ha="center", va="bottom",
                 fontsize=6.5, color="0.45")
    kor = next(r for r in un if r["iso3"] == "KOR")
    ax2.plot([0], [int(kor["speed_7_14"])], "*", ms=11, color="#c53030", zorder=5)
    ax2.annotate("Korea", (0, int(kor["speed_7_14"])), xytext=(10, 6),
                 textcoords="offset points", fontsize=7, color="#c53030")
    ax2.set_xticks(range(len(groups)))
    ax2.set_xticklabels(["High", "Upper-\nmiddle", "Lower-\nmiddle", "Low"], fontsize=7.5)
    ax2.set_ylabel("Years from 7% to 14% (observed)")
    ax2.set_ylim(0, 80)
    ax2.set_xlim(-0.5, len(groups) - 0.1)
    ax2.set_title("(b) Transition speed by income group", loc="left")
    fig.tight_layout(rect=(0, 0.0, 1, 1))
    _save(fig, "fig1_transition.png")


# ------------------------------------------------------------------------------
def fig2() -> None:
    inc = RES["blind_spots"]["by_income"]
    reg = sorted(RES["blind_spots"]["by_region"], key=lambda r: r["pct_population_missing_any"])
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.4, 3.6),
                                   gridspec_kw={"width_ratios": [1.15, 1]})
    x = np.arange(len(inc))
    w = 0.2
    series = [("pct_has_health", "Health spending", "#2b6cb0"),
              ("pct_has_debt_imf", "IMF debt", "#90b4d8"),
              ("pct_has_rev_imf", "IMF revenue", "#c53030"),
              ("pct_has_flfp", "Female LFP", "#2f855a")]
    for k, (key, label, color) in enumerate(series):
        vals = [r[key] for r in inc]
        ax1.bar(x + (k - 1.5) * w, vals, width=w, color=color, label=label)
    ax1.set_xticks(x)
    ax1.set_xticklabels(["High", "Upper-\nmiddle", "Lower-\nmiddle", "Low"], fontsize=7.5)
    ax1.set_ylim(0, 118)
    ax1.set_ylabel("Economies with a 2023 value (%)")
    ax1.set_title("(a) Coverage of headline series by income group", loc="left")
    ax1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=2, frameon=False)

    yr = np.arange(len(reg))
    vals = [r["pct_population_missing_any"] for r in reg]
    bars = ax2.barh(yr, vals, color="#c53030")
    for bar, r in zip(bars, reg):
        wv = bar.get_width()
        ax2.text(wv + 0.8, bar.get_y() + bar.get_height() / 2, f"{wv:.1f}%", va="center",
                 fontsize=7)
    ax2.set_yticks(yr)
    ax2.set_yticklabels([r["group"].replace("Middle East, North Africa, Afghanistan & Pakistan",
                                            "Middle East, N. Africa,\nAfghanistan & Pakistan")
                         for r in reg], fontsize=6.8)
    ax2.set_xlim(0, 42)
    ax2.set_xlabel("Population missing a headline series (%)")
    ax2.set_title("(b) Population gap by region", loc="left")
    fig.tight_layout()
    _save(fig, "fig2_blind_spots.png")


# ------------------------------------------------------------------------------
def fig3() -> None:
    keys = list(OUTCOME_LABELS)
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ys = np.arange(len(keys))[::-1]
    for i, k in enumerate(keys):
        y = ys[i]
        b = RES["associations"][k]["old_dep"]["bivar"]
        a = RES["associations"][k]["old_dep"]["adj"]
        b_est, b_lo, b_hi = b["estimate"] / b["y_sd"], b["ci_low"] / b["y_sd"], b["ci_high"] / b["y_sd"]
        a_est, a_lo, a_hi = a["std_estimate"], a["std_ci_low"], a["std_ci_high"]
        ax.plot([b_lo, b_hi], [y + 0.16, y + 0.16], color="0.55", lw=1.2)
        ax.plot(b_est, y + 0.16, "o", mfc="white", mec="0.45", ms=4.5)
        ax.plot([a_lo, a_hi], [y - 0.16, y - 0.16], color="#2b6cb0", lw=1.4)
        ax.plot(a_est, y - 0.16, "o", color="#2b6cb0", ms=4.5)
    ax.axvline(0, color="0.2", lw=0.8, ls="--")
    ax.set_yticks(ys)
    ax.set_yticklabels([OUTCOME_LABELS[k] for k in keys], fontsize=7.5)
    ax.set_xlabel("Standardised association (SD of outcome per 1 SD of old-age dependency)")
    ax.set_xlim(-1.05, 0.95)
    from matplotlib.lines import Line2D
    h = [Line2D([0], [0], color="0.55", marker="o", mfc="white", mec="0.45", label="Bivariate"),
         Line2D([0], [0], color="#2b6cb0", marker="o",
                label="Adjusted (GDP per capita, urbanisation, population)")]
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=1, frameon=False)
    ax.set_title("Cross-country associations of the old-age dependency ratio (2023)", loc="left")
    fig.tight_layout()
    _save(fig, "fig3_associations.png")


# ------------------------------------------------------------------------------
def fig4_limits(nl: dict) -> tuple[float, float, float, float]:
    """Axis limits of one Figure 4 panel: union of the CI band and every observed point.

    Limits computed from the band alone would clip observed economies (LESSONS L-210).
    Exported so a test can assert that no observed point falls outside the axis and that
    band-only y-limits would clip many.
    """
    band_lo = [p["lo"] for p in nl["curve"]]
    band_hi = [p["hi"] for p in nl["curve"]]
    obs_y = [o["y"] for o in nl["observed"]]
    obs_x = [o["x"] for o in nl["observed"]]
    xs = [p["x"] for p in nl["curve"]]
    y_lo = min(min(band_lo), min(obs_y))
    y_hi = max(max(band_hi), max(obs_y))
    x_lo = min(min(obs_x), min(xs))
    x_hi = max(max(obs_x), max(xs))
    ysp = y_hi - y_lo
    xsp = x_hi - x_lo
    return (x_lo - 0.03 * xsp, x_hi + 0.03 * xsp,
            y_lo - 0.08 * ysp, y_hi + 0.08 * ysp)


def fig4() -> None:
    fig, axes = plt.subplots(2, 2, figsize=(7.4, 5.6))
    panels = [("health_exp_gdp", "(a) Current health expenditure (% GDP)"),
              ("gov_health_gdp", "(b) Government health expenditure (% GDP)"),
              ("gdp_growth", "(c) Real GDP growth (%)"),
              ("gov_debt_gdp", "(d) Government gross debt (% GDP)")]
    for ax, (ycol, title) in zip(axes.ravel(), panels):
        nl = RES["nonlinear"][ycol]
        xs = [p["x"] for p in nl["curve"]]
        ys = [p["y"] for p in nl["curve"]]
        lo = [p["lo"] for p in nl["curve"]]
        hi = [p["hi"] for p in nl["curve"]]
        ax.fill_between(xs, lo, hi, color="#2b6cb0", alpha=0.18, lw=0)
        ax.plot(xs, ys, color="#2b6cb0", lw=1.8)
        ox = [o["x"] for o in nl["observed"]]
        oy = [o["y"] for o in nl["observed"]]
        ax.plot(ox, oy, "o", ms=3.0, color="0.25", alpha=0.55)
        x_lo, x_hi, y_lo, y_hi = fig4_limits(nl)
        ax.set_xlim(x_lo, x_hi)
        ax.set_ylim(y_lo, y_hi)
        ax.set_title(title, loc="left")
        ax.set_xlabel("Old-age dependency ratio (per 100 aged 15–64)")
        ax.set_ylabel("Outcome")
    from matplotlib.patches import Patch
    from matplotlib.lines import Line2D
    h = [Line2D([0], [0], color="#2b6cb0", lw=1.8, label="Adjusted spline (controls at means)"),
         Patch(facecolor="#2b6cb0", alpha=0.18, label="95% CI"),
         Line2D([0], [0], marker="o", color="0.25", ls="none", ms=3.5, label="Observed economies")]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    _save(fig, "fig4_nonlinear.png")


# ------------------------------------------------------------------------------
def fig5() -> None:
    fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.6))
    for ax, (ycol, title) in zip(axes, (("old_dep", "(a) Old-age dependency ratio (points)"),
                                         ("gov_debt_gdp", "(b) Government gross debt (% GDP)"))):
        levers = ["life_exp", "fertility", "flfp"]
        ys = np.arange(len(levers))[::-1]
        for i, lev in enumerate(levers):
            sc = RES["levers"][lev]["scenario"][ycol]
            y = ys[i]
            for off, kind, color, marker, mfc in (
                    (0.20, "linear_marginal", "0.55", "^", "white"),
                    (0.0, "linear_adjusted", "#2b6cb0", "o", "#2b6cb0"),
                    (-0.20, "spline_adjusted", "#c53030", "s", "#c53030")):
                r = sc[kind]
                ax.plot([r["ci_low"], r["ci_high"]], [y + off, y + off], color=color, lw=1.1,
                        alpha=0.9)
                ax.plot(r["estimate"], y + off, marker, color=color, mfc=mfc, mec=color, ms=4.2)
        ax.axvline(0, color="0.2", lw=0.8, ls="--")
        ax.set_yticks(ys)
        ax.set_yticklabels([LEVER_LABELS[l] for l in levers], fontsize=7.5)
        ax.set_xlabel("Associated change in outcome")
        ax.set_title(title, loc="left")
        finite = []
        for lev in levers:
            sc = RES["levers"][lev]["scenario"][ycol]
            for kind in ("linear_marginal", "linear_adjusted", "spline_adjusted"):
                finite += [sc[kind]["ci_low"], sc[kind]["ci_high"]]
        ax.set_xlim(min(finite) - 2.5, max(finite) + 2.5)
    from matplotlib.lines import Line2D
    h = [Line2D([0], [0], color="#2b6cb0", marker="o", label="Adjusted linear"),
         Line2D([0], [0], color="#c53030", marker="s", label="Adjusted spline"),
         Line2D([0], [0], color="0.55", marker="^", mfc="white", label="Marginal (unadjusted)")]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    _save(fig, "fig5_levers.png")


# ------------------------------------------------------------------------------
def fig6_point(rec: dict, y_sd: float) -> tuple[float, float, float]:
    """Standardised panel-fe plot coordinates: SD of the outcome per 1 pooled SD of
    old-age dependency.

    The stored ``estimate``/``ci_low``/``ci_high`` from ``panel_fe`` are already per 1
    pooled SD of the old-age dependency ratio (the predictor is standardised by its pooled
    SD inside the panel regression). Dividing by the outcome SD therefore gives the
    standardised association; multiplying by the pooled SD again would overstate it by
    roughly 8.5 times (audit M1).
    """
    return (rec["estimate"] / y_sd, rec["ci_low"] / y_sd, rec["ci_high"] / y_sd)


def fig6() -> None:
    keys = list(OUTCOME_LABELS)
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ys = np.arange(len(keys))[::-1]
    for i, k in enumerate(keys):
        p = RES["panel_fe"][k]["old_dep"]
        if "error" in p:
            continue
        y_sd = p["y_sd"]
        y = ys[i]
        for off, kind, color, marker, mfc in ((0.16, "twfe", "#2b6cb0", "o", "#2b6cb0"),
                                              (-0.16, "country_fe", "0.45", "s", "white")):
            r = p[kind]
            est, lo, hi = fig6_point(r, y_sd)
            ax.plot([lo, hi], [y + off, y + off], color=color, lw=1.2)
            ax.plot(est, y + off, marker, color=color, mfc=mfc, mec=color, ms=4.2)
    ax.axvline(0, color="0.2", lw=0.8, ls="--")
    ax.set_yticks(ys)
    ax.set_yticklabels([OUTCOME_LABELS[k] for k in keys], fontsize=7.5)
    ax.set_xlabel("Standardised association (SD of outcome per 1 pooled SD of dependency)")
    ax.set_title("Panel fixed effects, 2000–2023 (cluster-robust 95% CI)", loc="left")
    from matplotlib.lines import Line2D
    h = [Line2D([0], [0], color="#2b6cb0", marker="o", label="Two-way FE (country + year)"),
         Line2D([0], [0], color="0.45", marker="s", mfc="white", label="Country FE only")]
    ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False)
    fig.tight_layout()
    _save(fig, "fig6_panel_fe.png")


def main() -> None:
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    fig6()
    print("wrote", ", ".join(FIG_NAMES))


if __name__ == "__main__":
    main()

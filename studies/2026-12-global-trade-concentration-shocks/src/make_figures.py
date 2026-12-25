#!/usr/bin/env python3
"""Generate the six figures of Study 32 (S32) from results/analysis_results.json.

Every plotted coordinate is derived from a stored result field (no hand-entered values).
Outputs are written to figures/ and copied byte-for-byte to paper/figures/.
Deterministic: no RNG, fixed style, metadata stripped.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RES = json.loads((ROOT / "results" / "analysis_results.json").read_text(encoding="utf-8"))
OUT = ROOT / "figures"
PAPER = ROOT / "paper" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
PAPER.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 10,
    "axes.labelsize": 9, "legend.fontsize": 8, "xtick.labelsize": 8,
    "ytick.labelsize": 8, "figure.dpi": 150, "savefig.dpi": 150,
    "axes.spines.top": False, "axes.spines.right": False,
})

INC_ORDER = ["High income", "Upper middle income", "Lower middle income", "Low income"]
INC_LABEL = {"High income": "High income", "Upper middle income": "Upper-middle",
             "Lower middle income": "Lower-middle", "Low income": "Low income"}
INC_COLOR = {"High income": "#2b6cb0", "Upper middle income": "#38a169",
             "Lower middle income": "#d69e2e", "Low income": "#c53030"}
SERIES_LABEL = {
    "WDI:NE.TRD.GNFS.ZS": "Trade / GDP", "WDI:TG.VAL.TOTL.GD.ZS": "Merch. trade / GDP",
    "WDI:TM.VAL.FOOD.ZS.UN": "Food imports", "WDI:TM.VAL.FUEL.ZS.UN": "Fuel imports",
    "WDI:TX.VAL.MANF.ZS.UN": "Manuf. exports", "COMTRADE:export_hhi": "Export HHI",
    "WDI:FP.CPI.TOTL.ZG": "Inflation", "WDI:NY.GDP.MKTP.KD.ZG": "GDP growth",
    "WDI:PA.NUS.FCRF": "Exchange rate", "WDI:GC.XPN.TOTL.GD.ZS": "Gov. expense",
}
PRED_LABEL = {"food_imports": "Food imports", "fuel_imports": "Fuel imports",
              "trade_openness": "Trade openness", "primary_export_share": "Primary export share",
              "export_hhi": "Export HHI"}
OUT_LABEL = {"inflation": "Inflation", "gdp_growth": "GDP growth"}


def save(fig, name: str) -> None:
    path = OUT / name
    fig.savefig(path, bbox_inches="tight", facecolor="white", metadata={"Software": "TH-Lab S32"})
    plt.close(fig)
    shutil.copyfile(path, PAPER / name)


# ---------------------------------------------------------------- fig1 coverage/lags
def fig1():
    cov = RES["coverage"]
    sl = {r["series"]: r for r in cov["series_lag"]}
    series = ["WDI:NE.TRD.GNFS.ZS", "WDI:TG.VAL.TOTL.GD.ZS", "WDI:TM.VAL.FOOD.ZS.UN",
              "WDI:TM.VAL.FUEL.ZS.UN", "COMTRADE:export_hhi", "WDI:FP.CPI.TOTL.ZG",
              "WDI:NY.GDP.MKTP.KD.ZG", "WDI:GC.XPN.TOTL.GD.ZS"]
    fig, axes = plt.subplots(1, 3, figsize=(13.6, 4.3))
    # (a) status stacked horizontal
    ax = axes[0]
    statuses = [("current", "#2b6cb0", "Current (lag 0)"), ("lag1_2", "#90cdf4", "Lag 1-2"),
                ("stale_gt2", "#f6ad55", "Stale >2"), ("never", "#c53030", "Never")]
    y = np.arange(len(series))
    left = np.zeros(len(series))
    for st, col, lab in statuses:
        vals = np.array([sl[s]["counts"].get(st, 0) for s in series], dtype=float)
        ax.barh(y, vals, left=left, color=col, label=lab, height=0.68)
        left += vals
    ax.set_yticks(y)
    ax.set_yticklabels([SERIES_LABEL[s] for s in series])
    ax.invert_yaxis()
    ax.set_xlabel("Economies (of 217)")
    ax.set_title("(a) Reporting status by series")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, frameon=False)
    # (b) HHI coverage by income
    ax = axes[1]
    hc = {r["income_group"]: r for r in cov["hhi_coverage"]["by_income"]}
    shares = [100.0 * hc[g]["share_2022"] for g in INC_ORDER]
    ns = [hc[g]["n_2022"] for g in INC_ORDER]
    ns_tot = [hc[g]["n"] for g in INC_ORDER]
    bars = ax.bar(range(len(INC_ORDER)), shares, color=[INC_COLOR[g] for g in INC_ORDER], width=0.65)
    for i, b in enumerate(bars):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 2, f"{ns[i]}/{ns_tot[i]}",
                ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, 112)
    ax.set_xticks(range(len(INC_ORDER)))
    ax.set_xticklabels([INC_LABEL[g] for g in INC_ORDER], rotation=20, ha="right")
    ax.set_ylabel("Economies with 2022 HHI (%)")
    ax.set_title("(b) Export HHI coverage, 2022")
    # (c) core complete by income
    ax = axes[2]
    cc = cov["blind_spot_summary"]["core_complete_by_income"]
    shares = [100.0 * cc[g]["share"] for g in INC_ORDER]
    ns = [cc[g]["n_complete"] for g in INC_ORDER]
    ns_tot = [cc[g]["n"] for g in INC_ORDER]
    bars = ax.bar(range(len(INC_ORDER)), shares, color=[INC_COLOR[g] for g in INC_ORDER], width=0.65)
    for i, b in enumerate(bars):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 2, f"{ns[i]}/{ns_tot[i]}",
                ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, 100)
    ax.set_xticks(range(len(INC_ORDER)))
    ax.set_xticklabels([INC_LABEL[g] for g in INC_ORDER], rotation=20, ha="right")
    ax.set_ylabel("Core-complete economies (%)")
    ax.set_title("(c) Core trade data complete, 2022")
    fig.tight_layout()
    save(fig, "fig1_coverage.png")


# ---------------------------------------------------------------- fig2 exposure
def fig2():
    import csv
    with (ROOT / "data" / "processed" / "cross_section.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    def fl(x):
        return None if x in ("", None) else float(x)
    fig, axes = plt.subplots(1, 3, figsize=(13.6, 4.2))
    # (a) food vs fuel scatter
    ax = axes[0]
    pts = [r for r in rows if fl(r["food_imports"]) is not None and fl(r["fuel_imports"]) is not None]
    for g in INC_ORDER:
        gs = [r for r in pts if r["income_group"] == g]
        ax.scatter([fl(r["food_imports"]) for r in gs], [fl(r["fuel_imports"]) for r in gs],
                   s=16, alpha=0.75, color=INC_COLOR[g], label=INC_LABEL[g], linewidths=0)
    typ = RES["typology"]
    tf = typ["thresholds"]["food_imports_p75"]
    tu = typ["thresholds"]["fuel_imports_p75"]
    ax.axvline(tf, color="grey", linestyle=":", linewidth=0.9)
    ax.axhline(tu, color="grey", linestyle=":", linewidth=0.9)
    ax.set_xlim(0, max(fl(r["food_imports"]) for r in pts) + 3)
    ax.set_ylim(0, max(fl(r["fuel_imports"]) for r in pts) + 4)
    ax.set_xlabel("Food imports (% of merch. imports)")
    ax.set_ylabel("Fuel imports (% of merch. imports)")
    ax.set_title("(a) Import exposure, 2022 (dotted: 75th pct.)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=2, frameon=False)
    # (b) HHI by income (box + points)
    ax = axes[1]
    data = []
    for g in INC_ORDER:
        v = [fl(r["export_hhi"]) for r in rows if r["income_group"] == g and fl(r["export_hhi"]) is not None]
        data.append(v)
    bp = ax.boxplot(data, orientation="vertical", patch_artist=True, widths=0.55, showfliers=True,
                    medianprops={"color": "black", "linewidth": 1.2})
    for patch, g in zip(bp["boxes"], INC_ORDER):
        patch.set_facecolor(INC_COLOR[g])
        patch.set_alpha(0.45)
    for i, g in enumerate(INC_ORDER, 1):
        v = data[i - 1]
        ax.scatter([i] * len(v), v, s=8, color=INC_COLOR[g], alpha=0.65, linewidths=0)
    ax.set_xticks(range(1, 5))
    ax.set_xticklabels([INC_LABEL[g] for g in INC_ORDER], rotation=20, ha="right")
    ax.set_ylabel("Export product HHI (0-10000)")
    ax.set_title("(b) Export HHI by income, 2022")
    # (c) median food & fuel import shares by income
    ax = axes[2]
    by_inc = {r["income_group"]: r for r in RES["coverage"]["by_income_2022"]}
    y = np.arange(len(INC_ORDER))
    food = [by_inc[g]["food_imports"].get("median", 0) for g in INC_ORDER]
    fuel = [by_inc[g]["fuel_imports"].get("median", 0) for g in INC_ORDER]
    ax.barh(y - 0.18, food, height=0.35, color="#38a169", label="Food imports")
    ax.barh(y + 0.18, fuel, height=0.35, color="#dd6b20", label="Fuel imports")
    for i in range(len(INC_ORDER)):
        ax.text(food[i] + 0.3, y[i] - 0.18, f"{food[i]:.1f}", va="center", fontsize=7.5)
        ax.text(fuel[i] + 0.3, y[i] + 0.18, f"{fuel[i]:.1f}", va="center", fontsize=7.5)
    ax.set_yticks(y)
    ax.set_yticklabels([INC_LABEL[g] for g in INC_ORDER])
    ax.invert_yaxis()
    ax.set_xlim(0, max(max(food), max(fuel)) * 1.25)
    ax.set_xlabel("Median share of merchandise imports (%)")
    ax.set_title("(c) Import dependence by income, 2022")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=2, frameon=False)
    fig.tight_layout()
    save(fig, "fig2_exposure.png")


# ---------------------------------------------------------------- fig3 associations
def fig3():
    cs = {(m["year"], m["outcome"], m["predictor"]): m for m in RES["cross_section"]["models"]}
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.8), gridspec_kw={"width_ratios": [1.0, 1.05]})
    # (a) 2022 main estimates
    ax = axes[0]
    rows = []
    for o in ("inflation", "gdp_growth"):
        for p in ("food_imports", "fuel_imports", "trade_openness", "primary_export_share", "export_hhi"):
            a = cs[(2022, o, p)]["main"]
            rows.append((o, p, a["std"]["estimate"], a["std"]["ci_low"], a["std"]["ci_high"], a["n"]))
    y = np.arange(len(rows))
    cols = {"inflation": "#c53030", "gdp_growth": "#2b6cb0"}
    for i, (o, p, est, lo, hi, n) in enumerate(rows):
        ax.errorbar(est, i, xerr=[[est - lo], [hi - est]], fmt="o", color=cols[o], ms=4,
                    capsize=2, linewidth=1.1)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{OUT_LABEL[o]} vs {PRED_LABEL[p]}" for o, p, *_ in rows], fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlabel("Standardised beta (95% CI)")
    ax.set_title("(a) 2022 cross-section, main controls")
    # (b) selected shock-year main estimates
    ax = axes[1]
    sel = [(2008, "inflation", "primary_export_share"), (2008, "inflation", "export_hhi"),
           (2008, "gdp_growth", "food_imports"), (2008, "inflation", "trade_openness"),
           (2009, "inflation", "food_imports"), (2009, "inflation", "primary_export_share"),
           (2009, "inflation", "fuel_imports"), (2009, "gdp_growth", "food_imports"),
           (2020, "gdp_growth", "trade_openness"), (2020, "inflation", "fuel_imports")]
    rows2 = []
    for y_, o, p in sel:
        a = cs[(y_, o, p)]["main"]
        rows2.append((y_, o, p, a["std"]["estimate"], a["std"]["ci_low"], a["std"]["ci_high"]))
    y2 = np.arange(len(rows2))
    for i, (y_, o, p, est, lo, hi) in enumerate(rows2):
        ax.errorbar(est, i, xerr=[[est - lo], [hi - est]], fmt="o", color=cols[o], ms=4,
                    capsize=2, linewidth=1.1)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_yticks(y2)
    out_short = {"inflation": "infl", "gdp_growth": "growth"}
    ax.set_yticklabels([f"{y_} {out_short[o]} vs {PRED_LABEL[p]}" for y_, o, p, *_ in rows2],
                       fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlabel("Standardised beta (95% CI)")
    ax.set_title("(b) Selected shock-year estimates, main controls")
    fig.tight_layout()
    save(fig, "fig3_associations.png")


# ---------------------------------------------------------------- fig4 nonlinear
def fig4():
    nl = {(int(p["year"]), p["outcome"], p["predictor"]): p for p in RES["nonlinear"]["pairs"]}
    pairs = [(2008, "inflation", "food_imports"), (2009, "inflation", "fuel_imports")]
    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.1))
    for ax, key in zip(axes, pairs):
        d = nl[key]
        q, h = d["quadratic"], d["hinge"]
        qm = d["quartile_means"]
        xq = [r["x_mean"] for r in qm]
        yq = [r["y_mean"] for r in qm]
        ax.scatter(xq, yq, s=34, color="#2b6cb0", zorder=3, label="Quartile mean")
        ax.plot(q["grid_x"], q["grid_y"], color="#2b6cb0", linewidth=1.6, label="Quadratic fit")
        ax.plot(h["grid_x"], h["grid_y"], color="#dd6b20", linewidth=1.4, linestyle="--", label="Hinge fit")
        ax.axvline(h["knot"], color="grey", linewidth=0.8, linestyle=":", label="Hinge knot")
        if q.get("turning_point"):
            tp = q["turning_point"]["estimate"]
            ax.axvline(tp, color="#805ad5", linewidth=0.9, linestyle="-.", label="Turning point")
        ax.set_xlabel(PRED_LABEL[key[2]] + " (% of merchandise imports)")
        ax.set_ylabel(OUT_LABEL[key[1]] + " (%)")
        ax.set_title(f"{key[0]} {OUT_LABEL[key[1]].lower()} vs {PRED_LABEL[key[2]].lower()}")
        ys = np.array(yq + q["grid_y"] + h["grid_y"], dtype=float)
        ax.set_ylim(float(np.min(ys)) - 4, float(np.max(ys)) + 4)
        ax.set_xlim(min(q["grid_x"]) - 1.5, max(q["grid_x"]) + 1.5)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=2, frameon=False)
    fig.tight_layout()
    save(fig, "fig4_nonlinear.png")


# ---------------------------------------------------------------- fig5 food vs fuel
def fig5():
    ff = RES["food_vs_fuel"]["models"]
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.3), gridspec_kw={"width_ratios": [1.1, 1.0]})
    ax = axes[0]
    labels, vals, los, his = [], [], [], []
    for m in ff:
        labels.append(f"{m['year']} {OUT_LABEL[m['outcome']]}")
        vals.append(m["difference_food_minus_fuel"]["estimate"])
        los.append(m["difference_food_minus_fuel"]["ci_low"])
        his.append(m["difference_food_minus_fuel"]["ci_high"])
    y = np.arange(len(labels))
    cols = ["#c53030" if "Inflation" in l else "#2b6cb0" for l in labels]
    for i in range(len(labels)):
        ax.errorbar(vals[i], i, xerr=[[vals[i] - los[i]], [his[i] - vals[i]]], fmt="o",
                    color=cols[i], ms=4, capsize=2)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlabel("Food minus fuel standardised beta (95% CI)")
    ax.set_title("(a) Food versus fuel import dependence (same sample)")
    # (b) typology means
    ax = axes[1]
    typ = RES["typology"]
    groups = ["both", "food_only", "fuel_only", "neither"]
    glab = {"both": "High food\n& fuel", "food_only": "High food\nonly",
            "fuel_only": "High fuel\nonly", "neither": "Neither\nhigh"}
    by = {g["group"]: g for g in typ["groups"]}
    inf = [by[g]["inflation"]["mean"] for g in groups]
    gro = [by[g]["gdp_growth"]["mean"] for g in groups]
    x = np.arange(len(groups))
    ax.bar(x - 0.18, inf, width=0.35, color="#c53030", label="Inflation")
    ax.bar(x + 0.18, gro, width=0.35, color="#2b6cb0", label="GDP growth")
    for i, g in enumerate(groups):
        ax.text(x[i] - 0.18, inf[i] + 0.25, f"{inf[i]:.1f}", ha="center", fontsize=7.5)
        ax.text(x[i] + 0.18, gro[i] + 0.25, f"{gro[i]:.1f}", ha="center", fontsize=7.5)
    ax.set_xticks(x)
    ax.set_xticklabels([glab[g] for g in groups], fontsize=8)
    ax.set_ylim(0, max(max(inf), max(gro)) + 3)
    ax.set_ylabel("2022 mean (%)")
    ax.set_title("(b) Import-dependence types, 2022")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False)
    fig.tight_layout()
    save(fig, "fig5_food_vs_fuel.png")


# ---------------------------------------------------------------- fig6 decomposition
def fig6():
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.3))
    comp_label = {"food_imports": "Food imports", "fuel_imports": "Fuel imports",
                  "log_gdp_pc": "Log GDP per capita", "xr_depr": "FX depreciation",
                  "current_account": "Current account", "reserves_months": "Reserves",
                  "investment": "Investment"}
    for ax, key, title in ((axes[0], "income_inflation", "(a) Income-group inflation gap"),
                           (axes[1], "vulnerable_inflation", "(b) Import-exposure inflation gap")):
        d = RES["decomposition"][key]
        items = [(comp_label[c["variable"]], c["contribution"]) for c in d["components"]]
        items.append(("Unexplained", d["unexplained"]["estimate"]))
        y = np.arange(len(items))
        vals = [v for _, v in items]
        cols = ["#2b6cb0" if v >= 0 else "#c53030" for v in vals]
        ax.barh(y, vals, color=cols, height=0.62)
        ax.axvline(0, color="black", linewidth=0.8)
        for i, v in enumerate(vals):
            ax.text(v + (0.15 if v >= 0 else -0.15), i, f"{v:+.1f}", va="center",
                    ha="left" if v >= 0 else "right", fontsize=7.5)
        ax.set_yticks(y)
        ax.set_yticklabels([n for n, _ in items], fontsize=8)
        ax.invert_yaxis()
        lim = max(abs(min(vals)), abs(max(vals))) * 1.35 + 0.5
        ax.set_xlim(-lim, lim)
        ax.set_xlabel("Contribution to gap (percentage points)")
        ax.set_title(title)
        ax.text(0.02, 0.02, f"Gap {d['gap']:+.1f} pp; explained {d['explained']['estimate']:+.1f} "
                            f"({100.0 * d['share_explained']:.0f}%)",
                transform=ax.transAxes, fontsize=8, va="bottom")
    fig.tight_layout()
    save(fig, "fig6_decomposition.png")


def main() -> int:
    fig1(); fig2(); fig3(); fig4(); fig5(); fig6()
    names = sorted(p.name for p in OUT.glob("*.png"))
    print(json.dumps({"figures": names, "n": len(names)}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

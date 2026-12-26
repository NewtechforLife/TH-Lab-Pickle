#!/usr/bin/env python3
"""Generate the six figures of Study 33 (S33) from results/analysis_results.json.

Writes figures/*.png and copies them to paper/figures/. Deterministic: no timestamps,
fixed matplotlib metadata and fixed sizes/axes; re-running produces byte-identical PNGs.
"""
from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RES = json.loads((ROOT / "results" / "analysis_results.json").read_text(encoding="utf-8"))
FIG = ROOT / "figures"
PFIG = ROOT / "paper" / "figures"
FIG.mkdir(parents=True, exist_ok=True)
PFIG.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.size": 9, "axes.titlesize": 10, "axes.labelsize": 9, "legend.fontsize": 8,
    "figure.dpi": 150, "savefig.dpi": 150, "axes.grid": True, "grid.alpha": 0.25,
    "lines.linewidth": 1.4, "axes.spines.top": False, "axes.spines.right": False,
})
META = {"Software": None}


def save(fig, name: str) -> None:
    p = FIG / name
    fig.savefig(p, bbox_inches="tight", metadata=META)
    plt.close(fig)
    shutil.copyfile(p, PFIG / name)


# ---------------------------------------------------------------- fig 1: coverage
def fig1():
    cov = RES["coverage"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1.1, 1]})
    series = [("rd_gdp", "R&D (% GDP)", "C0"), ("researchers_pm", "Researchers", "C1"),
              ("patents_res", "Patents (res.)", "C2"), ("journal_articles", "Articles", "C3"),
              ("high_tech_exports", "High-tech exports", "C4")]
    years = cov["coverage_by_year_years"]
    for var, lab, col in series:
        ys = [cov["coverage_by_year"][var][str(y)] for y in years]
        ax1.plot(years, ys, marker="o", label=lab, color=col)
    ax1.set_title("(a) Economies with a bounded value, 2020-2024")
    ax1.set_xlabel("Year")
    ax1.set_ylabel("Economies (of 217)")
    ax1.set_xticks(years)
    ax1.set_ylim(0, 217)
    ax1.legend(loc="lower left", frameon=False)

    lag_map = {r["series"]: r for r in cov["series_lag"]}
    rows = [("WDI:GB.XPD.RSDV.GD.ZS", "R&D (% GDP)"), ("WDI:SP.POP.SCIE.RD.P6", "Researchers"),
            ("WDI:IP.PAT.RESD", "Patents (res.)"), ("WDI:IP.JRN.ARTC.SC", "Articles"),
            ("WDI:TX.VAL.TECH.MF.ZS", "High-tech exports"),
            ("WDI:NV.IND.MANF.ZS", "Manufacturing VA"), ("WDI:IT.NET.USER.ZS", "Internet users"),
            ("WDI:NY.GDP.PCAP.KD", "GDP per capita")]
    labels = [r[1] for r in rows][::-1]
    cur = [lag_map[r[0]]["share_current"] * 100 for r in rows][::-1]
    lag12 = [lag_map[r[0]]["share_lag1_2"] * 100 for r in rows][::-1]
    stale = [lag_map[r[0]]["share_stale_gt2"] * 100 for r in rows][::-1]
    never = [lag_map[r[0]]["share_never"] * 100 for r in rows][::-1]
    y = np.arange(len(labels))
    left = np.zeros(len(labels))
    for vals, lab, col in ((cur, "Current (lag 0)", "#2b7a3d"), (lag12, "Lag 1-2", "#8ab84b"),
                           (stale, "Stale > 2", "#e0a33a"), (never, "Never", "#b23a3a")):
        ax2.barh(y, vals, left=left, label=lab, color=col, height=0.65)
        left = left + np.array(vals)
    ax2.set_yticks(y)
    ax2.set_yticklabels(labels)
    ax2.set_xlim(0, 100)
    ax2.set_xlabel("Share of 217 economies (%)")
    ax2.set_title("(b) Reporting-lag status, 2024 reference year")
    # Legend outside the axes (below the x label): inside the axes it covered the bottom bar.
    ax2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=4, frameon=False,
               fontsize=7)
    fig.tight_layout()
    save(fig, "fig1_coverage.png")


# ---------------------------------------------------------------- fig 2: concentration
def fig2():
    conc = RES["coverage"]["concentration"]
    order = [("rd_usd", "R&D spending", "C0"), ("researchers_n", "Researchers", "C1"),
             ("patents_total", "Patent applications", "C2"),
             ("journal_articles", "Journal articles", "C3"),
             ("ip_receipts", "IP charge receipts", "C5"),
             ("gdp_total", "GDP (benchmark)", "0.35")]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2))
    # Lorenz curves from the processed cross-section (same source as the concentration table)
    with (ROOT / "data" / "processed" / "cross_section.csv").open(newline="", encoding="utf-8") as f:
        xs = list(csv.DictReader(f))
    colmap = {"rd_usd": ("R&D spending", "C0"), "researchers_n": ("Researchers", "C1"),
              "patents_total": ("Patent applications", "C2"),
              "journal_articles": ("Journal articles", "C3"),
              "ip_receipts": ("IP charge receipts", "C5"),
              "gdp_total": ("GDP (benchmark)", "0.35")}
    for var, (lab, col) in colmap.items():
        vals = sorted(float(r[var]) for r in xs if r[var] not in ("", None) and float(r[var]) > 0)
        n = len(vals)
        if n == 0:
            continue
        cum = np.concatenate([[0.0], np.cumsum(vals) / sum(vals)])
        share = np.arange(0, n + 1) / n
        ax1.plot(share, cum, label=f"{lab} (Gini {conc[var]['gini']:.3f})", color=col)
    ax1.plot([0, 1], [0, 1], ls="--", color="0.6", lw=1)
    ax1.set_xlabel("Cumulative share of economies (poorest to richest)")
    ax1.set_ylabel("Cumulative share of quantity")
    ax1.set_title("(a) Lorenz curves, 2022 cross-section")
    ax1.legend(loc="upper left", frameon=False, fontsize=7)

    names = ["R&D", "Researchers", "Patents", "Articles", "IP receipts", "GDP"]
    keys = ["rd_usd", "researchers_n", "patents_total", "journal_articles", "ip_receipts",
            "gdp_total"]
    x = np.arange(len(keys))
    top1 = [conc[k]["top1_share"] * 100 for k in keys]
    top5 = [conc[k]["top5_share"] * 100 for k in keys]
    top10 = [conc[k]["top10_share"] * 100 for k in keys]
    w = 0.27
    ax2.bar(x - w, top1, width=w, label="Top 1", color="#b23a3a")
    ax2.bar(x, top5, width=w, label="Top 5", color="#e0a33a")
    ax2.bar(x + w, top10, width=w, label="Top 10", color="#2b6a99")
    ax2.set_xticks(x)
    ax2.set_xticklabels(names)
    ax2.set_ylim(0, 100)
    ax2.set_ylabel("Share of sample total (%)")
    ax2.set_title("(b) Top-economy shares of each quantity")
    ax2.legend(frameon=False, fontsize=7, loc="upper right")
    fig.tight_layout()
    save(fig, "fig2_concentration.png")


# ---------------------------------------------------------------- fig 3: cross-section
def fig3():
    res = RES["cross_section"]["models"]
    outs = [("high_tech_exports", "High-tech exports"), ("manuf_va", "Manufacturing VA"),
            ("growth10", "10y GDP pc growth")]
    preds = [("rd_gdp", "R&D"), ("researchers_pm", "Researchers"), ("patents_pm", "Patents"),
             ("articles_pm", "Articles")]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.4), gridspec_kw={"width_ratios": [1, 1.2]})
    with (ROOT / "data" / "processed" / "cross_section.csv").open(newline="", encoding="utf-8") as f:
        xs = list(csv.DictReader(f))
    pts = [(float(r["rd_gdp"]), float(r["high_tech_exports"])) for r in xs
           if r["rd_gdp"] not in ("", None) and r["high_tech_exports"] not in ("", None)]
    ax1.scatter([p[0] for p in pts], [p[1] for p in pts], s=18, alpha=0.7, color="C0",
                edgecolor="none")
    for p in RES["nonlinear"]["pairs"]:
        if p["outcome"] == "high_tech_exports" and p["predictor"] == "rd_gdp":
            q = p["quadratic"]
            gx = np.array(q["grid_x"], dtype=float)
            gy = np.array(q["grid_y"], dtype=float)
            ax1.plot(gx, gy, color="C3", lw=1.6, label="Quadratic fit (with controls)")
            qm = p["quartile_means"]
            ax1.scatter([m["x_mean"] for m in qm], [m["y_mean"] for m in qm], s=45, color="black",
                        marker="D", zorder=5, label="Quartile means")
    ax1.set_xlabel("R&D expenditure (% of GDP), 2022")
    ax1.set_ylabel("High-technology exports (% of manuf. exports)")
    ax1.set_title("(a) High-tech exports vs R&D intensity")
    ax1.legend(frameon=False, fontsize=7)

    ypos = []
    ylab = []
    k = 0
    colors = {"high_tech_exports": "C0", "manuf_va": "C2", "growth10": "C3"}
    for o, olab in outs:
        for p, plab in preds:
            m = next(x for x in res if x["outcome"] == o and x["predictor"] == p)["main"]
            est = m["std"]["estimate"]
            lo, hi = m["std"]["ci_low"], m["std"]["ci_high"]
            ax2.errorbar(est, k, xerr=[[est - lo], [hi - est]], fmt="o", ms=4,
                         color=colors[o], capsize=2)
            ypos.append(k)
            ylab.append(f"{plab}")
            k += 1
        k += 0.8
    ax2.axvline(0, color="0.5", lw=1, ls="--")
    ax2.set_yticks(ypos)
    ax2.set_yticklabels(ylab, fontsize=8)
    ax2.invert_yaxis()
    ax2.set_xlabel("Standardised beta (SD per SD), 95% CI")
    ax2.set_title("(b) Main-control associations (blue = HT exports, green = MVA, "
                  "red = growth)")
    fig.tight_layout()
    save(fig, "fig3_cross_section.png")


# ---------------------------------------------------------------- fig 4: nonlinear
def fig4():
    pairs = RES["nonlinear"]["pairs"]
    sel = [("manuf_va", "rd_gdp", "Manufacturing VA (% of GDP)", "R&D (% of GDP)"),
           ("med_high_tech_va", "rd_gdp", "Med-high-tech mfg VA (%)", "R&D (% of GDP)")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    for ax, (o, p, ylab, xlab) in zip(axes, sel):
        rec = next(x for x in pairs if x["outcome"] == o and x["predictor"] == p)
        q = rec["quadratic"]
        gx = np.array(q["grid_x"], dtype=float)
        gy = np.array(q["grid_y"], dtype=float)
        ax.plot(gx, gy, color="C0", lw=1.8, label="Quadratic fit (main controls at means)")
        qm = rec["quartile_means"]
        ax.scatter([m["x_mean"] for m in qm], [m["y_mean"] for m in qm], color="black", marker="D",
                   s=40, zorder=5, label="Quartile means")
        tp = q["turning_point"]["estimate"]
        ax.axvline(tp, color="C3", ls=":", lw=1.4, label=f"Turning point {tp:.2f}%")
        h = rec["hinge"]
        ax.axvline(h["knot"], color="C2", ls="--", lw=1.2, label=f"Median knot {h['knot']:.2f}%")
        ax.set_xlabel(xlab)
        ax.set_ylabel(ylab)
        ax.set_title(f"{o.replace('_', ' ')} vs R&D intensity, 2022")
        ax.legend(frameon=False, fontsize=7, loc="lower right")
    fig.tight_layout()
    save(fig, "fig4_nonlinear.png")


# ---------------------------------------------------------------- fig 5: panel
def fig5():
    models = RES["panel_fe"]["models"]
    outs = [("high_tech_exports", "High-tech exports"), ("manuf_va", "Manufacturing VA"),
            ("ip_payments_gdp", "IP payments (% GDP)"), ("gdp_growth", "GDP growth")]
    preds = [("rd_gdp", "R&D"), ("researchers_pm", "Researchers"), ("patents_pm", "Patents"),
             ("articles_pm", "Articles")]
    fig, ax = plt.subplots(figsize=(7.5, 5.2))
    k = 0
    ypos, ylab, cols = [], [], []
    palette = {"high_tech_exports": "C0", "manuf_va": "C2", "ip_payments_gdp": "C4",
               "gdp_growth": "C3"}
    for o, olab in outs:
        for p, plab in preds:
            m = next(x for x in models if x["outcome"] == o and x["predictor"] == p)["main"]
            est = m["per_sd_x"]
            lo, hi = m["per_sd_x_ci_low"], m["per_sd_x_ci_high"]
            ax.errorbar(est, k, xerr=[[est - lo], [hi - est]], fmt="o", ms=4,
                        color=palette[o], capsize=2)
            ypos.append(k)
            ylab.append(plab)
            k += 1
        k += 0.8
    ax.axvline(0, color="0.5", ls="--", lw=1)
    ax.set_yticks(ypos)
    ax.set_yticklabels(ylab, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("Two-way FE coefficient per 1 SD of the predictor (outcome units), 95% CI")
    ax.set_title("Panel two-way fixed effects, 2000-2023 (rows grouped: HT exports / MVA / "
                 "IP payments / GDP growth)")
    fig.tight_layout()
    save(fig, "fig5_panel.png")


# ---------------------------------------------------------------- fig 6: decomposition
def fig6():
    dec = RES["decomposition"]["leader_laggard"]
    labels = {"log_gdp_pc": "Log GDP per capita", "tertiary_enroll": "Tertiary enrolment",
              "investment": "Gross capital formation", "internet_users": "Internet users",
              "trade_openness": "Trade openness"}
    d = dec["high_tech_exports"]["oaxaca"]
    comps = d["components"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw={"width_ratios": [1.2, 1]})
    xs = [c["contribution"] for c in comps]
    labs = [labels[c["variable"]] for c in comps]
    ys = np.arange(len(xs))
    ax1.barh(ys, xs, color=["#2b6a99" if v > 0 else "#b23a3a" for v in xs], height=0.6)
    ax1.axvline(0, color="0.4", lw=1)
    ax1.set_yticks(ys)
    ax1.set_yticklabels(labs, fontsize=8)
    ax1.invert_yaxis()
    ax1.set_xlabel("Contribution to the gap (pp)")
    ax1.set_title(f"(a) Leader-laggard high-tech gap = {d['gap']:.2f} pp")
    for i, v in enumerate(xs):
        # Long bars carry the signed label inside in white; short bars cannot hold the sign
        # inside the bar, so the label goes just outside the bar end in black ink.
        if abs(v) >= 1.0:
            inside = v >= 0
            ax1.text(v - 0.12 if inside else v + 0.12, i, f"{v:+.2f}", va="center",
                     ha="right" if inside else "left", fontsize=8, color="white")
        else:
            ax1.text(v + 0.12 if v >= 0 else v - 0.12, i, f"{v:+.2f}", va="center",
                     ha="left" if v >= 0 else "right", fontsize=8, color="black")

    gaps, expls, unex = [], [], []
    glab = ["High-tech", "MVA", "10y growth"]
    for o in ("high_tech_exports", "manuf_va", "growth10"):
        dd = dec[o]["oaxaca"]
        gaps.append(dd["gap"])
        expls.append(dd["explained"]["estimate"])
        unex.append(dd["unexplained"]["estimate"])
    x = np.arange(3)
    w = 0.26
    ax2.bar(x - w, gaps, width=w, label="Observed gap", color="0.4")
    ax2.bar(x, expls, width=w, label="Explained", color="#2b6a99")
    ax2.bar(x + w, unex, width=w, label="Unexplained", color="#e0a33a")
    ax2.axhline(0, color="0.4", lw=0.8)
    ax2.set_xticks(x)
    ax2.set_xticklabels(glab)
    ax2.set_ylabel("Percentage points")
    ax2.set_title("(b) Leader-laggard gap: observed, explained, unexplained")
    ax2.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    save(fig, "fig6_decomposition.png")


def main() -> int:
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    fig6()
    names = sorted(p.name for p in FIG.glob("*.png"))
    print(json.dumps({"figures": names, "n": len(names)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

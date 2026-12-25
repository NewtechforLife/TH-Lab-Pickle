#!/usr/bin/env python3
"""Generate the six figures of Study 31 (S31) from results/analysis_results.json.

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
OUT_LABEL = {"emergency_easy": "Emergency easy", "emergency_very_difficult": "Emergency very difficult",
             "saved_any": "Saved any", "formal_save": "Formal save",
             "borrowed_any": "Borrowed any", "formal_borrow": "Formal borrow"}
PRED_LABEL = {"mobile_money": "Mobile money", "digital_account": "Digital account",
              "bank_account": "Bank account", "digital_merchant_payment": "Digital merchant payment"}
DIM_LABEL = {"gender": "Men - women", "income": "Rich 60 - poor 40",
             "education": "Secondary+ - primary", "urbanicity": "Urban - rural",
             "age": "25+ - 15-24", "laborforce": "In labour force - out"}


def save(fig, name: str) -> None:
    path = OUT / name
    fig.savefig(path, bbox_inches="tight", facecolor="white", metadata={"Software": "TH-Lab S31"})
    plt.close(fig)
    shutil.copyfile(path, PAPER / name)


# ---------------------------------------------------------------- fig1 coverage/lags
def fig1():
    fl = RES["coverage"]["findex_lag"]
    mod = {r["income_group"]: r for r in RES["coverage"]["module_2024"]["by_income"]}
    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.0))
    # (a) latest Findex wave by income
    ax = axes[0]
    years = ["2024", "2022", "2021", "2017", "2014", "2011"]
    colors = {"2024": "#2b6cb0", "2022": "#90cdf4", "2021": "#63b3ed", "2017": "#f6ad55",
              "2014": "#ed8936", "2011": "#c05621"}
    bottom = np.zeros(len(INC_ORDER))
    for y in years:
        vals = np.array([fl["latest_year_by_income"][g].get(y, 0) for g in INC_ORDER], dtype=float)
        if vals.sum() == 0:
            continue
        ax.bar(range(len(INC_ORDER)), vals, bottom=bottom, color=colors[y], label=y, width=0.65)
        bottom += vals
    ax.set_xticks(range(len(INC_ORDER)))
    ax.set_xticklabels([INC_LABEL[g] for g in INC_ORDER], rotation=20, ha="right")
    ax.set_ylabel("Economies")
    ax.set_title("(a) Latest Findex wave by income")
    ax.legend(title="Latest year", ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.27), frameon=False)
    # (b) detail coverage
    ax = axes[1]
    share = [100.0 * mod[g]["n_detail_share"] for g in INC_ORDER]
    n_detail = [mod[g]["n_detail"] for g in INC_ORDER]
    n_total = [mod[g]["n"] for g in INC_ORDER]
    bars = ax.bar(range(len(INC_ORDER)), share, color=["#c53030", "#2b6cb0", "#2b6cb0", "#2b6cb0"], width=0.65)
    for i, b in enumerate(bars):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 2, f"{n_detail[i]}/{n_total[i]}",
                ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, 112)
    ax.set_xticks(range(len(INC_ORDER)))
    ax.set_xticklabels([INC_LABEL[g] for g in INC_ORDER], rotation=20, ha="right")
    ax.set_ylabel("Economies with 2024 detail module (%)")
    ax.set_title("(b) Detailed module coverage, 2024")
    # (c) WDI reporting lag
    ax = axes[2]
    series = ["WDI:NY.GDP.PCAP.PP.KD", "WDI:IT.NET.USER.ZS", "WDI:IT.CEL.SETS.P2",
              "WDI:SI.POV.DDAY", "WDI:SI.POV.GINI"]
    lab = ["GDP pc", "Internet", "Mobile subs", "Poverty", "Gini"]
    sd = {r["series"]: r for r in RES["coverage"]["wdi_lag"]["series"]}
    stale = [100.0 * ((sd[s]["counts"].get("stale_gt2", 0) + sd[s]["counts"].get("never", 0))
                      / sd[s]["n_economies"]) for s in series]
    ax.bar(range(len(series)), stale, color="#805ad5", width=0.6)
    for i, v in enumerate(stale):
        ax.text(i, v + 1.5, f"{v:.1f}", ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, 70)
    ax.set_xticks(range(len(series)))
    ax.set_xticklabels(lab, rotation=20, ha="right")
    ax.set_ylabel("Stale (>2 years) or never (%)")
    ax.set_title("(c) WDI reporting lag, 2024")
    fig.tight_layout()
    save(fig, "fig1_coverage.png")


# ---------------------------------------------------------------- fig2 gaps
def fig2():
    gl = RES["gaps"]["group_levels"]
    wg = RES["gaps"]["within_country_gaps"]
    groups = ["all", "men", "women", "richest 60%", "poorest 40%", "secondary edu or more",
              "prim edu or less", "urban", "rural", "age 25+", "ages 15-24", "in laborforce",
              "out of laborforce"]
    gshort = {"all": "All", "men": "Men", "women": "Women", "richest 60%": "Richest 60%",
              "poorest 40%": "Poorest 40%", "secondary edu or more": "Secondary+",
              "prim edu or less": "Primary or less", "urban": "Urban", "rural": "Rural",
              "age 25+": "Age 25+", "ages 15-24": "Ages 15-24", "in laborforce": "In labour force",
              "out of laborforce": "Out of labour force"}
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.8), gridspec_kw={"width_ratios": [1.15, 1.0]})
    ax = axes[0]
    acc = [gl["account"].get(g, {}).get("mean") for g in groups]
    em = [gl["emergency_easy"].get(g, {}).get("mean") for g in groups]
    y = np.arange(len(groups))
    ax.barh(y - 0.18, acc, height=0.36, color="#2b6cb0", label="Account ownership")
    ax.barh(y + 0.18, em, height=0.36, color="#38a169", label="Emergency easy")
    ax.set_yticks(y)
    ax.set_yticklabels([gshort[g] for g in groups])
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.set_xlabel("Percent of adults")
    ax.set_title("(a) Group means, 2024")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=2, frameon=False)
    ax = axes[1]
    dims = ["gender", "income", "education", "urbanicity", "age", "laborforce"]
    y = np.arange(len(dims))
    for k, (var, col, lab) in enumerate([("account", "#2b6cb0", "Account"),
                                         ("emergency_easy", "#38a169", "Emergency easy"),
                                         ("mobile_money", "#d69e2e", "Mobile money")]):
        vals = [wg[var][d]["mean"] for d in dims]
        ax.barh(y + (k - 1) * 0.25, vals, height=0.23, color=col, label=lab)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels([DIM_LABEL[d] for d in dims])
    ax.invert_yaxis()
    ax.set_xlabel("Mean within-country gap (pp)")
    ax.set_title("(b) Within-country gaps, 2024")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=3, frameon=False)
    fig.tight_layout()
    save(fig, "fig2_gaps.png")


# ---------------------------------------------------------------- fig3 associations
def fig3():
    cs = {(m["outcome"], m["predictor"]): m for m in RES["cross_section"]["models"]}
    outcomes = ["emergency_easy", "emergency_very_difficult", "saved_any", "formal_save",
                "borrowed_any", "formal_borrow"]
    preds = ["mobile_money", "digital_account", "bank_account", "digital_merchant_payment"]
    colors = {"mobile_money": "#2b6cb0", "digital_account": "#38a169",
              "bank_account": "#805ad5", "digital_merchant_payment": "#dd6b20"}
    fig, ax = plt.subplots(figsize=(8.6, 4.6))
    y = np.arange(len(outcomes))
    for k, p in enumerate(preds):
        vals, lo, hi = [], [], []
        for o in outcomes:
            a = cs[(o, p)]["adjusted"]
            vals.append(a["std"]["estimate"]); lo.append(a["std"]["ci_low"]); hi.append(a["std"]["ci_high"])
        yr = y + (k - 1.5) * 0.18
        ax.errorbar(vals, yr, xerr=[np.array(vals) - np.array(lo), np.array(hi) - np.array(vals)],
                    fmt="o", color=colors[p], ms=4, capsize=2, label=PRED_LABEL[p])
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_yticks(y)
    ax.set_yticklabels([OUT_LABEL[o] for o in outcomes])
    ax.invert_yaxis()
    ax.set_xlabel("Standardised coefficient (SD of outcome per 1 SD of predictor), 95% CI")
    ax.set_title("Cross-sectional associations, 2024 (income + telecom controls)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, frameon=False)
    fig.tight_layout()
    save(fig, "fig3_associations.png")


# ---------------------------------------------------------------- fig4 nonlinear
def fig4():
    nl = {(p["outcome"], p["predictor"]): p for p in RES["nonlinear"]["pairs"]}
    pairs = [("emergency_easy", "digital_account"), ("formal_borrow", "digital_account")]
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.0))
    for ax, (o, p) in zip(axes, pairs):
        d = nl[(o, p)]
        q, h = d["quadratic"], d["hinge"]
        qm = d["quartile_means"]
        # observed quartile means
        xq = [r["x_mean"] for r in qm]
        yq = [r["y_mean"] for r in qm]
        ax.scatter(xq, yq, s=30, color="#2b6cb0", zorder=3, label="Quartile mean")
        ax.plot(q["grid_x"], q["grid_y"], color="#2b6cb0", linewidth=1.6, label="Quadratic fit")
        ax.plot(h["grid_x"], h["grid_y"], color="#dd6b20", linewidth=1.4, linestyle="--", label="Hinge fit")
        ax.axvline(h["knot"], color="grey", linewidth=0.8, linestyle=":")
        ax.set_xlabel("Digital account (% of adults)")
        ax.set_ylabel(OUT_LABEL[o] + " (% of adults)")
        ax.set_title(f"{OUT_LABEL[o]} vs digital account")
        # y-limits cover observed quartile means, curves and a margin
        ys = np.array(yq + q["grid_y"] + h["grid_y"], dtype=float)
        ax.set_ylim(float(np.min(ys)) - 6, float(np.max(ys)) + 6)
        ax.set_xlim(min(q["grid_x"]) - 3, max(q["grid_x"]) + 3)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.20), ncol=3, frameon=False)
    fig.tight_layout()
    save(fig, "fig4_nonlinear.png")


# ---------------------------------------------------------------- fig5 mobile vs bank
def fig5():
    mb = {m["outcome"]: m for m in RES["mobile_vs_bank"]["models"]}
    outcomes = ["emergency_easy", "emergency_very_difficult", "saved_any", "formal_save",
                "borrowed_any", "formal_borrow"]
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.3), gridspec_kw={"width_ratios": [1.2, 1.0]})
    ax = axes[0]
    y = np.arange(len(outcomes))
    for k, (field, col, lab) in enumerate([("mobile", "#2b6cb0", "Mobile money"),
                                           ("bank", "#805ad5", "Bank account")]):
        vals = [mb[o][field]["estimate"] for o in outcomes]
        lo = [mb[o][field]["ci_low"] for o in outcomes]
        hi = [mb[o][field]["ci_high"] for o in outcomes]
        ax.errorbar(vals, y + (k - 0.5) * 0.18, xerr=[np.array(vals) - np.array(lo), np.array(hi) - np.array(vals)],
                    fmt="o", color=col, ms=4, capsize=2, label=lab)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_yticks(y); ax.set_yticklabels([OUT_LABEL[o] for o in outcomes]); ax.invert_yaxis()
    ax.set_xlabel("Standardised coefficient in joint model, 95% CI")
    ax.set_title("(a) Mobile money vs bank account (same 76 economies)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, frameon=False)
    ax = axes[1]
    mo = RES["coverage"]["mobile_only_proxy"]["by_income_group"]
    byd = {r["group"]: r for r in mo}
    groups = [g for g in INC_ORDER if g in byd]
    means = [byd[g]["mean"] for g in groups]
    popw = [byd[g]["pop_weighted"] for g in groups]
    y2 = np.arange(len(groups))
    ax.barh(y2 - 0.18, means, height=0.35, color="#2b6cb0", label="Country mean")
    ax.barh(y2 + 0.18, popw, height=0.35, color="#90cdf4", label="Population-weighted")
    ax.set_yticks(y2); ax.set_yticklabels([INC_LABEL[g] for g in groups]); ax.invert_yaxis()
    ax.set_xlabel("Account minus bank-account share (pp)")
    ax.set_title("(b) Mobile-only proxy by income group")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, frameon=False)
    fig.tight_layout()
    save(fig, "fig5_mobile_vs_bank.png")


# ---------------------------------------------------------------- fig6 decomposition
def fig6():
    regions = RES["coverage"]["account_ownership"]["by_region"]
    fig, axes = plt.subplots(1, 2, figsize=(12.0, 4.3), gridspec_kw={"width_ratios": [1.1, 1.0]})
    ax = axes[0]
    regs = [r["group"] for r in regions]
    vals = [r["unbanked_adults"] / 1e6 for r in regions]
    shares = [100.0 * r["share_of_unbanked"] for r in regions]
    y = np.arange(len(regs))
    ax.barh(y, vals, color="#2b6cb0")
    for i, (v, sh) in enumerate(zip(vals, shares)):
        ax.text(v + 4, i, f"{v:.1f}m ({sh:.1f}%)", va="center", fontsize=8)
    ax.set_yticks(y); ax.set_yticklabels([r.replace("Middle East, North Africa, Afghanistan & Pakistan", "MENA") for r in regs])
    ax.invert_yaxis()
    ax.set_xlim(0, max(vals) * 1.45)
    ax.set_xlabel("Unbanked adults (millions)")
    ax.set_title("(a) Where the unbanked live, 2024")
    ax = axes[1]
    ga = RES["decomposition"]["gender_account"]["main"]
    gr = RES["decomposition"]["gender_resilience"]["main"]
    labels = ["Account ownership", "Emergency easy"]
    comp_order = ["Internet (Findex)", "Mobile phone (Findex)", "Account (Findex)", "Unexplained"]
    cols = {"Internet (Findex)": "#38a169", "Mobile phone (Findex)": "#2b6cb0",
            "Account (Findex)": "#805ad5", "Unexplained": "#a0aec0"}
    bottoms = np.zeros(2)
    comp_vals = {
        "Internet (Findex)": [ga["components"][0]["contribution"], gr["components"][1]["contribution"]],
        "Mobile phone (Findex)": [ga["components"][1]["contribution"], gr["components"][2]["contribution"]],
        "Account (Findex)": [0.0, gr["components"][0]["contribution"]],
        "Unexplained": [ga["unexplained"]["estimate"], gr["unexplained"]["estimate"]],
    }
    y2 = np.arange(2)
    for name in comp_order:
        v = np.array(comp_vals[name], dtype=float)
        ax.barh(y2, v, left=bottoms, color=cols[name], label=name, height=0.5)
        bottoms += v
    ax.barh(y2, [ga["gap"], gr["gap"]], height=0.5, facecolor="none", edgecolor="black", linewidth=0.9,
            label="Total gap")
    ax.set_yticks(y2); ax.set_yticklabels(labels); ax.invert_yaxis()
    ax.set_xlabel("Men minus women gap (pp)")
    ax.set_title("(b) Gender-gap accounting (same-country controls)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2, frameon=False)
    fig.tight_layout()
    save(fig, "fig6_decomposition.png")


def main() -> int:
    fig1(); fig2(); fig3(); fig4(); fig5(); fig6()
    names = sorted(p.name for p in OUT.glob("*.png"))
    print(json.dumps({"figures": names, "n": len(names)}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

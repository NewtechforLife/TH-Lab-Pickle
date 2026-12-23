"""Generate the four figures of Study 23 (deterministic, Agg backend).

Outputs figures/<name>.png and an identical byte copy in paper/figures/<name>.png.
"""

from __future__ import annotations

import json
import os
import shutil
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import theory as th            # noqa: E402

RESULTS = os.path.join(ROOT, "results", "watermark_results.json")
FIGDIR = os.path.join(ROOT, "figures")
PAPERFIG = os.path.join(ROOT, "paper", "figures")
FIG_NAMES = ["fig1_threshold.png", "fig2_posterior.png", "fig3_strength.png",
             "fig4_menu_tiers.png"]
P = th.P

plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3,
                     "figure.dpi": 150, "savefig.dpi": 150})


def _save(fig, name: str) -> None:
    os.makedirs(FIGDIR, exist_ok=True)
    os.makedirs(PAPERFIG, exist_ok=True)
    path = os.path.join(FIGDIR, name)
    fig.savefig(path, bbox_inches="tight", metadata={"Software": None})
    plt.close(fig)
    shutil.copyfile(path, os.path.join(PAPERFIG, name))


def fig1(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    ts = np.linspace(0.2, 2.8, 400)
    cost = [(1 - P.pi) * P.C_A * th.p1_fpr(float(t)) + P.pi * P.C_M * th.p1_miss(float(t), P.s)
            for t in ts]
    ax.plot(ts, cost, color="#1f5fa8", lw=2, label="expected cost $E(t)$")
    tstar = th.p1_threshold(P.s, P.pi, P.C_A, P.C_M)
    ax.axvline(tstar, color="#c0392b", ls="--", lw=1.2, label="$t^{\\star}$")
    ax.axvline(P.s, color="#2a8a3c", ls=":", lw=1.2, label="signal $s$")
    ax.plot([tstar], [(1 - P.pi) * P.C_A * th.p1_fpr(tstar) + P.pi * P.C_M * th.p1_miss(tstar, P.s)],
            "*", ms=11, color="#c0392b", zorder=5)
    ax.set_xlabel("detector threshold $t$")
    ax.set_ylabel("expected cost per item")
    ax.set_title("(a) cost-minimising threshold $t^{\\star}$ (P1)")
    ax.legend(fontsize=7.5, loc="upper center")
    ax2 = axes[1]
    for s, col in ((1.0, "#8e44ad"), (1.6, "#2a8a3c"), (2.0, "#1f5fa8"), (3.0, "#c0392b")):
        tt = np.linspace(-1.0, 5.0, 500)
        ax2.plot([th.p1_fpr(float(t)) for t in tt], [th.p1_power(float(t), s) for t in tt],
                 color=col, lw=1.8, label="$s=%g$" % s)
    for cid, cc in c.items():
        if cc["group"] != "P1":
            continue
        ax2.plot([cc["meas"]["fpr"]["mean"]], [cc["meas"]["power"]["mean"]], "o", ms=5,
                 mfc="none", mec="#e08a1e", mew=1.2,
                 label="simulated condition" if cid == "p1_base" else None)
    ax2.set_xlim(0.0, 0.35)
    ax2.set_ylim(0.0, 1.02)
    ax2.set_xlabel("false-accusation rate $\\alpha(t)$")
    ax2.set_ylabel("detection power $1-\\beta(t)$")
    ax2.set_title("(b) Gaussian ROC curves and simulated conditions")
    ax2.legend(fontsize=7.5, loc="lower right")
    fig.tight_layout()
    _save(fig, FIG_NAMES[0])


def fig2(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    pis = np.linspace(0.005, 0.30, 300)
    for sig, col in ((0.0, "#2a8a3c"), (0.02, "#1f5fa8"), (0.05, "#c0392b")):
        ax.plot(pis, [th.p2_posterior_wm(float(p), P.d, P.alpha, sig) for p in pis],
                color=col, lw=1.9, label="$\\sigma=%g$" % sig)
    ax.axhline(0.5, color="gray", ls="--", lw=1.0)
    ax.axvline(th.p2_collapse_prior(P.d, P.alpha, P.sigma), color="#c0392b", ls=":", lw=1.1,
               label="$\\pi_c$ at $\\sigma=0.02$")
    for cid, cc in c.items():
        if cc["group"] == "P2" and cc["hyper"]["alpha"] == P.alpha and cc["hyper"]["d"] == P.d \
                and cc["hyper"]["sigma"] == P.sigma and cc["hyper"]["phi"] == P.phi \
                and cc["hyper"]["v"] == P.v:
            ax.plot([cc["hyper"]["pi"]], [cc["meas"]["q_wm"]["mean"]], "o", ms=5, mfc="none",
                    mec="#e08a1e", mew=1.2,
                    label="simulated $q$" if cid == "p2_base" else None)
    ax.set_xlabel("prior $\\pi$ (share of synthetic content)")
    ax.set_ylabel("posterior $q$: flagged item is synthetic")
    ax.set_title("(a) a positive flag collapses below $q=1/2$ when $\\pi<\\pi_c$ (P2)")
    ax.legend(fontsize=7.2, loc="lower right")
    ax2 = axes[1]
    sigs = np.linspace(0.0, 0.12, 300)
    qs = [th.p2_posterior_wm(P.pi, P.d, P.alpha, float(sg)) for sg in sigs]
    ax2.plot(sigs, qs, color="#1f5fa8", lw=2, label="$q$ vs spoofing $\\sigma$ ($\\pi=0.05$)")
    sigc = th.p2_spoof_threshold(P.pi, P.d, P.alpha)
    ax2.axvline(sigc, color="#c0392b", ls="--", lw=1.2, label="$\\sigma_c$")
    ax2.axhline(0.5, color="gray", ls="--", lw=1.0)
    for cid, cc in c.items():
        if cc["group"] == "P2" and cc["hyper"]["pi"] == P.pi and cc["hyper"]["d"] == P.d \
                and cc["hyper"]["alpha"] == P.alpha and cc["hyper"]["phi"] == P.phi \
                and cc["hyper"]["v"] == P.v:
            ax2.plot([cc["hyper"]["sigma"]], [cc["meas"]["q_wm"]["mean"]], "o", ms=5,
                     mfc="none", mec="#e08a1e", mew=1.2,
                     label="simulated $q$" if cid == "p2_base" else None)
    ax2.set_xlabel("spoofing rate $\\sigma$ (authentic content stamped with the mark)")
    ax2.set_ylabel("posterior $q$")
    ax2.set_title("(b) spoofing threshold $\\sigma_c$ at $\\pi=%g$" % P.pi)
    ax2.legend(fontsize=7.5, loc="upper right")
    fig.tight_layout()
    _save(fig, FIG_NAMES[1])


def fig3(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    bm = th.p3_beta_min(P.s0, P.t)
    betas = np.linspace(bm * 0.98, 3.2, 400)
    for H, col in ((1000.0, "#2a8a3c"), (2000.0, "#1f5fa8"), (5000.0, "#8e44ad")):
        ys = [th.p3_cost(float(b), H, P.c_q, P.p, bm, P.rho) for b in betas]
        ax.plot(betas, ys, color=col, lw=1.8, label="$H=%g$" % H)
        bs = th.p3_beta_star(H, P.c_q, P.p, bm, P.rho)
        if bs > bm:
            ax.plot([bs], [th.p3_cost(bs, H, P.c_q, P.p, bm, P.rho)], "o", ms=6, color=col)
    ax.axhline(P.H, color="gray", ls="--", lw=1.0, label="$C(0)=H_{\\rm base}$")
    ax.axvline(bm, color="#2a8a3c", ls=":", lw=1.1, label="$\\beta_{\\min}$")
    ax.axvline(th.p3_quality_ceiling(P.D_max, P.c_q, P.p), color="#c0392b", ls="--", lw=1.1,
               label="$\\beta_q$")
    for cid, cc in c.items():
        if (cc["group"] == "P3" and cc["hyper"]["beta_opt"] > 0
                and cc["hyper"]["c_q"] == P.c_q and cc["hyper"]["rho"] == P.rho
                and cc["hyper"]["p"] == P.p and cc["hyper"]["s0"] == P.s0
                and cc["hyper"]["t"] == P.t and cc["hyper"]["D_max"] == P.D_max):
            # only conditions that share the plotted baseline parameters, so every point
            # sits on a curve of its own harm level (the y value is the closed-form cost)
            ax.plot([cc["hyper"]["beta_opt"]], [cc["theory"]["cost_opt"]],
                    "o", ms=4, mfc="none", mec="#e08a1e", mew=1.0,
                    label="grid condition optimum" if cid == "p3_base" else None)
    ax.set_xlabel("embedding strength $\\beta$")
    ax.set_ylabel("social cost $C(\\beta)$")
    ax.set_title("(a) strength optimum $\\beta^{\\star}$ and quality ceiling $\\beta_q$ (P3)")
    ax.legend(fontsize=7.0, loc="upper right")
    ax2 = axes[1]
    bgrid = np.linspace(bm, 3.0, 300)
    ax2.plot(bgrid, [th.p3_survival(float(b), bm, P.rho) for b in bgrid], color="#1f5fa8", lw=2,
             label="survival $S(\\beta)$")
    ax2.plot(bgrid, [1.0 - th.p3_survival(float(b), bm, P.rho) for b in bgrid], color="#c0392b",
             lw=1.8, ls="--", label="miss $1-S(\\beta)$")
    for cid, cc in c.items():
        if cc["group"] == "P3" and cc["hyper"]["beta_opt"] > 0:
            ax2.plot([cc["hyper"]["beta_opt"]], [cc["meas"]["survival"]["mean"]], "o", ms=5,
                     mfc="none", mec="#e08a1e", mew=1.1,
                     label="simulated survival" if cid == "p3_base" else None)
    ax2.axvline(th.p3_beta_star(P.H, P.c_q, P.p, bm, P.rho), color="gray", ls=":", lw=1.1)
    ax2.set_xlabel("embedding strength $\\beta$")
    ax2.set_ylabel("probability")
    ax2.set_title("(b) survival under exponential transformations ($\\rho=%g$)" % P.rho)
    ax2.legend(fontsize=7.5, loc="center right")
    fig.tight_layout()
    _save(fig, FIG_NAMES[2])


def fig4(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    Ls = np.linspace(10.0, 12000.0, 500)
    for pol, col, ls in (("N", "#2a8a3c", "-"), ("W", "#1f5fa8", "--"), ("C", "#8e44ad", "-.")):
        ys = []
        for L in Ls:
            cs = th.p4_costs(float(L), P.pi, P.d4, P.alpha4, P.C_F, P.c_W, P.v4, P.C_E, P.c_C, P.phi4)
            ys.append(cs[pol])
        ax.plot(Ls, ys, color=col, ls=ls, lw=1.9,
                label={"N": "none", "W": "ex-post detection", "C": "provenance"}[pol])
    ax.axvline(th.p4_L_NW(P.pi, P.d4, P.alpha4, P.C_F, P.c_W), color="#c0392b", ls=":", lw=1.1,
               label="$L_{NW}$")
    ax.axvline(th.p4_L_WC(P.pi, P.d4, P.phi4, P.alpha4, P.C_F, P.c_W, P.v4, P.C_E, P.c_C),
               color="#c0392b", ls="--", lw=1.1, label="$L_{WC}$")
    for cid, cc in c.items():
        if cc["group"] == "P4a" and cc["hyper"]["d"] == P.d4 and cc["hyper"]["alpha"] == P.alpha4 \
                and cc["hyper"]["C_F"] == P.C_F and cc["hyper"]["v"] == P.v4 \
                and cc["hyper"]["C_E"] == P.C_E and cc["hyper"]["c_C"] == P.c_C \
                and cc["hyper"]["phi"] == P.phi4 and cc["hyper"]["pi"] == P.pi:
            ax.plot([cc["hyper"]["L"]], [cc["meas"]["cost_%s" % cc["hyper"]["chosen"]]["mean"]],
                    "o", ms=5, mfc="none", mec="#e08a1e", mew=1.2,
                    label="simulated chosen cost" if cid == "p4_L1000" else None)
    ax.set_xscale("log")
    ax.set_xlabel("harm per undetected deepfake $L$ (log scale)")
    ax.set_ylabel("expected cost per item")
    ax.set_title("(a) policy menu: none $\\to$ detection $\\to$ provenance (P4a)")
    ax.legend(fontsize=7.0, loc="upper left")
    ax2 = axes[1]
    ts = th.p4b_thresholds(P.s4, P.b, P.C_A4, P.w, P.pi4, P.H4, P.A_cap)
    t0 = [th.p4b_t0(P.s4, P.b, P.C_A4, p, h) for p, h in zip(P.pi4, P.H4)]
    xs = np.arange(4)
    ax2.bar(xs - 0.19, t0, width=0.36, color="#9fc4e8", edgecolor="#1f5fa8",
            label="unconstrained $t_i^{0}$")
    ax2.bar(xs + 0.19, ts, width=0.36, color="#1f5fa8", label="capped $t_i^{\\star}$")
    ax2.axhline(P.s4, color="gray", ls=":", lw=1.0, label="signal $s=%g$" % P.s4)
    ax2.set_xticks(xs)
    ax2.set_xticklabels(["tier 1", "tier 2", "tier 3", "tier 4"])
    ax2.set_ylabel("tier threshold $t_i$")
    ax2.set_title("(b) tier thresholds: unconstrained vs capped ($A_{\\rm cap}=%g$)" % P.A_cap)
    ax2.legend(fontsize=7.0, loc="upper left")
    fig.tight_layout()
    _save(fig, FIG_NAMES[3])


def main() -> int:
    res = json.loads(open(RESULTS, encoding="utf-8").read())
    fig1(res)
    fig2(res)
    fig3(res)
    fig4(res)
    print("figures written: %s" % ", ".join(FIG_NAMES))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

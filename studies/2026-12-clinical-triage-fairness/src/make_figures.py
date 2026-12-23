"""Generate the four figures of Study 26 (deterministic, Agg backend).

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

RESULTS = os.path.join(ROOT, "results", "triage_results.json")
FIGDIR = os.path.join(ROOT, "figures")
PAPERFIG = os.path.join(ROOT, "paper", "figures")
FIG_NAMES = ["fig1_fatigue.png", "fig2_equity.png", "fig3_ladder.png", "fig4_review.png"]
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
    ts = np.linspace(0.0, 4.5, 400)
    styles = ((0.02, "#2a8a3c", "-"), (0.05, "#1f5fa8", "-"), (0.10, "#e08a1e", "-"),
              (0.20, "#8e44ad", "-"))
    for p, col, ls in styles:
        ys = [th.p1_cost(P.L1, p, P.beta1, P.c1, float(t)) for t in ts]
        ax.plot(ts, ys, color=col, ls=ls, lw=1.9, label="$p=%g$" % p)
        t_star = th.p1_t_star(P.L1, p, P.beta1, P.c1)
        ax.plot([t_star], [th.p1_cost(P.L1, p, P.beta1, P.c1, t_star)], "o", ms=5.5,
                mfc="none", mec=col, mew=1.3)
    tcap = th.p1_t_cap(P.p1, P.kappa1)
    ax.axvline(tcap, color="gray", ls=":", lw=1.2)
    ax.text(tcap + 0.06, 10.5, "$t_{\\rm cap}$", fontsize=8, ha="left", va="center",
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax.set_xlabel("alert threshold $t$")
    ax.set_ylabel("expected cost per patient $C(t)$")
    ax.set_title("(a) expected cost of the alert threshold (circles: $t^{\\star}$)")
    ax.set_ylim(0.0, 12.5)
    ax.legend(fontsize=7.5, loc="upper right")
    ax2 = axes[1]
    tp, mp = [], []
    for cc in c.values():
        if cc["group"] == "P1":
            tp.append(cc["theory"]["cost_selected"])
            mp.append(cc["meas"]["cost"]["mean"])
    lo = min(min(tp), min(mp)) - 1.0
    hi = max(max(tp), max(mp)) + 1.0
    ax2.plot([lo, hi], [lo, hi], "--", color="gray", lw=1.2, label="45-degree line")
    ax2.plot(tp, mp, "o", ms=5, mfc="none", mec="#1f5fa8", mew=1.3,
             label="simulated mean cost at the chosen policy (P1)")
    ax2.set_xlabel("closed-form selected cost")
    ax2.set_ylabel("simulated mean cost")
    ax2.set_title("(b) simulated vs closed-form alert cost")
    ax2.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    _save(fig, FIG_NAMES[0])


def fig2(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    ts = np.linspace(0.0, 5.0, 400)
    kv = th.p2_kappa_V(P.beta2, P.delta2)
    fnr_m = [1.0 - np.exp(-P.beta2 * t) for t in ts]
    fnr_v = [1.0 - kv * np.exp(-P.beta2 * t) for t in ts]
    ax.plot(ts, fnr_m, color="#1f5fa8", lw=1.9, label="majority FNR$_M(t)$")
    ax.plot(ts, fnr_v, color="#c0392b", lw=1.9, ls="--", label="vulnerable FNR$_V(t)$")
    tbar = th.p2_t_bar(P.L2, P.beta2, P.c2, P.piV2, P.pM2, P.pV2, P.delta2)
    tM = th.p2_t_group(P.L2, P.pM2, P.beta2, P.c2, 1.0)
    tV = th.p2_t_group(P.L2, P.pV2, P.beta2, P.c2, kv)
    for xv, ytxt, lab, ha, dx in ((tM, 0.08, "$t_M^{\\star}$", "right", 0.97),
                                  (tbar, 0.16, "$\\bar t^{\\star}$", "left", 1.03),
                                  (tV, 0.08, "$t_V^{\\star}$", "left", 1.03)):
        ax.axvline(xv, color="gray", ls=":", lw=1.0)
        ax.text(xv * dx, ytxt, lab, fontsize=8, ha=ha, va="center",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax.set_xlabel("common threshold $t$")
    ax.set_ylabel("false-negative rate")
    ax.set_title("(a) FNR by group under a common threshold")
    ax.set_ylim(0.0, 1.02)
    ax.legend(fontsize=7.5, loc="lower right")
    ax2 = axes[1]
    tp, mp = [], []
    for cc in c.values():
        if cc["group"] == "P2":
            tp.append(cc["theory"]["common_cost"])
            mp.append(cc["meas"]["c_cost_total"]["mean"])
            tp.append(cc["theory"]["sep_cost"])
            mp.append(cc["meas"]["s_cost_total"]["mean"])
    lo = min(min(tp), min(mp)) - 0.2
    hi = max(max(tp), max(mp)) + 0.2
    ax2.plot([lo, hi], [lo, hi], "--", color="gray", lw=1.2, label="45-degree line")
    ax2.plot(tp, mp, "o", ms=4.5, mfc="none", mec="#1f5fa8", mew=1.1,
             label="common and group-specific thresholds (P2)")
    ax2.set_xlabel("closed-form expected cost")
    ax2.set_ylabel("simulated mean cost")
    ax2.set_title("(b) simulated vs closed-form two-group cost")
    ax2.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    _save(fig, FIG_NAMES[1])


def fig3(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    rs = np.linspace(0.0, 1.0, 400)
    styles = ((0, "#7f8c8d", ":", "auto-pass $C_0$"),
              (1, "#1f5fa8", "-", "nurse review $C_1$"),
              (2, "#2a8a3c", "--", "physician $C_2$"),
              (3, "#8e44ad", "-.", "work-up $C_3$"))
    for i, col, ls, lab in styles:
        ys = [th.p3_cost_instrument(i, float(r), P.L3, P.cn3, P.sn3, P.cp3, P.sp3, P.cd3)
              for r in rs]
        ax.plot(rs, ys, color=col, ls=ls, lw=1.9, label=lab)
    t3 = th.p3_thresholds(P.L3, P.cn3, P.sn3, P.cp3, P.sp3, P.cd3)
    for xv, ytxt, lab, ha, dx in ((t3["r01"], 52.0, "$r_{01}$", "right", 0.97),
                                  (t3["r12"], 62.0, "$r_{12}$", "left", 1.02),
                                  (t3["r23"], 42.0, "$r_{23}$", "right", 0.97)):
        ax.axvline(xv, color="gray", ls=":", lw=1.0)
        ax.text(xv * dx, ytxt, lab, fontsize=8, ha=ha, va="center",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax.set_xlabel("patient risk $r$")
    ax.set_ylabel("expected cost of the instrument")
    ax.set_title("(a) triage ladder costs ($L=%g$, baseline)" % P.L3)
    ax.set_ylim(0.0, 70.0)
    ax.set_xlim(0.0, 1.0)
    ax.legend(fontsize=7.0, loc="lower right")
    ax2 = axes[1]
    tp, mp = [], []
    for cc in c.values():
        if cc["group"] == "P3":
            tp.append(cc["theory"]["pop_cost"])
            mp.append(cc["meas"]["pop_cost"]["mean"])
    lo = min(min(tp), min(mp)) - 2.0
    hi = max(max(tp), max(mp)) + 2.0
    ax2.plot([lo, hi], [lo, hi], "--", color="gray", lw=1.2, label="45-degree line")
    ax2.plot(tp, mp, "o", ms=5, mfc="none", mec="#1f5fa8", mew=1.3,
             label="simulated mean population cost (P3)")
    ax2.set_xlabel("closed-form population cost $C_{\\rm pop}$")
    ax2.set_ylabel("simulated mean cost")
    ax2.set_title("(b) simulated vs closed-form ladder cost")
    ax2.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    _save(fig, FIG_NAMES[2])


def fig4(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    H = th.p4_harm(P.L4, P.n4, P.p4, P.v4)
    xs = th.p4_x(H, P.gamma4)
    mu = th.p4_mu(xs, P.gamma4, P.B4)
    xg = np.linspace(0.5, max(xs) * 1.15, 400)
    ax.plot(xg, [th.p4_effort(float(x), mu, P.gamma4) for x in xg], color="#1f5fa8",
            lw=2, label="$e^{\\star}(x)=\\max\\{0,\\ln(x/\\mu)/\\gamma\\}$")
    ax.axvline(mu, color="gray", ls=":", lw=1.1)
    ax.text(mu + 0.15, 92.0, "$\\mu$", fontsize=8.5, ha="left", va="center",
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    offs = {0: (6, 12), 1: (6, 22), 2: (8, 6), 3: (8, -14), 4: (-12, 14)}
    names = {0: "class 1", 1: "class 2", 2: "class 3", 3: "class 4", 4: "class 5"}
    for i, x in enumerate(xs):
        ei = th.p4_effort(x, mu, P.gamma4)
        ax.plot([x], [ei], "o", ms=5.5, mfc="none", mec="#e08a1e", mew=1.3,
                label="class $e_i^{\\star}$ (closed form)" if i == 2 else None)
        ax.annotate(names[i], (x, ei), fontsize=6.8, textcoords="offset points",
                    xytext=offs[i], ha="center",
                    bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.7))
    ax.set_xlabel("water-filling index $x_i=\\gamma H_i$")
    ax.set_ylabel("review effort $e^{\\star}$ (minutes)")
    ax.set_title("(a) KKT water-filling of the review budget ($B=%g$)" % P.B4)
    ax.set_ylim(-6.0, 100.0)
    ax.set_xlim(0.5, max(xs) * 1.15)
    ax.legend(fontsize=7.2, loc="upper left")
    ax2 = axes[1]
    ds = np.linspace(0.0, 0.30, 400)
    ys = [th.p5_benefit(P.p5, P.L5, P.W5, P.k5, float(d)) for d in ds]
    ax2.plot(ds, ys, color="#1f5fa8", lw=2, label="net benefit $B(\\delta)$")
    ax2.axhline(0.0, color="black", lw=0.8)
    dmax = th.p5_delta_max(P.p5, P.L5, P.W5, P.k5)
    dmax_b = th.p5_delta_max_believed(P.p5, P.L5, P.W5, P.k5, P.rho5)
    ax2.axvspan(dmax_b, dmax, color="#c0392b", alpha=0.18,
                label="under-review band $\\delta_{\\max}^b<\\delta<\\delta_{\\max}$")
    for xv, ytxt, lab, ha, dx in ((dmax_b, 1.55, "$\\delta_{\\max}^b$", "right", 0.97),
                                  (dmax, 1.55, "$\\delta_{\\max}$", "left", 1.03)):
        ax2.axvline(xv, color="gray", ls=":", lw=1.0)
        ax2.text(xv * dx, ytxt, lab, fontsize=8.5, ha=ha, va="center",
                 bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax2.set_xlabel("evidence spread $\\delta$ (smaller = better separation)")
    ax2.set_ylabel("net benefit of review")
    ax2.set_title("(b) effective review and the overconfidence band (P5)")
    ax2.set_ylim(-0.6, 2.4)
    ax2.set_xlim(0.0, 0.30)
    ax2.legend(fontsize=6.8, loc="upper right")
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

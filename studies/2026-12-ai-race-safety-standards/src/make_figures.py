"""Generate the four figures of Study 24 (deterministic, Agg backend).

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

RESULTS = os.path.join(ROOT, "results", "race_results.json")
FIGDIR = os.path.join(ROOT, "figures")
PAPERFIG = os.path.join(ROOT, "paper", "figures")
FIG_NAMES = ["fig1_race.png", "fig2_repeat.png", "fig3_instruments.png",
             "fig4_kkt_wash.png"]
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
    Rs = np.linspace(0.0, 60.0, 400)
    for beta, col in ((0.2, "#2a8a3c"), (0.5, "#1f5fa8"), (0.9, "#8e44ad")):
        ys = [th.p1_audit_star(P.k, beta, P.D, P.q0, float(r)) for r in Rs]
        ax.plot(Rs, ys, color=col, lw=1.9, label="$\\beta=%g$" % beta)
        rc = th.p1_collapse_R(beta, P.D, P.q0)
        if rc <= 60.0:
            ax.plot([rc], [0.0], "v", ms=7, color=col)
    # condition points (closed-form values, not simulated)
    for cid, cc in c.items():
        if cc["group"] == "P1":
            ax.plot([cc["hyper"]["R"]], [cc["theory"]["a_star"]], "o", ms=4.5,
                    mfc="none", mec="#e08a1e", mew=1.2,
                    label="P1 condition (closed form)" if cid == "p1_base" else None)
    ax.set_xlabel("first-mover prize $R$")
    ax.set_ylabel("symmetric equilibrium audit $a^{\\star}$")
    ax.set_title("(a) equilibrium audit and the collapse boundary $R=4\\beta H$")
    ax.set_ylim(-0.01, 0.62)
    ax.legend(fontsize=7.2, loc="upper right")
    ax2 = axes[1]
    tp, mp = [], []
    for cc in c.values():
        if cc["group"] == "P1":
            tp.append(cc["theory"]["payoff"])
            mp.append(cc["meas"]["payoff"]["mean"])
    lo = min(min(tp), min(mp)) - 2.0
    hi = max(max(tp), max(mp)) + 2.0
    ax2.plot([lo, hi], [lo, hi], "--", color="gray", lw=1.2, label="45-degree line")
    ax2.plot(tp, mp, "o", ms=5, mfc="none", mec="#1f5fa8", mew=1.3,
             label="simulated mean payoff (P1 conditions)")
    ax2.set_xlabel("closed-form expected payoff at $(a^{\\star},a^{\\star})$")
    ax2.set_ylabel("simulated mean payoff")
    ax2.set_title("(b) simulated vs closed-form payoff")
    ax2.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    _save(fig, FIG_NAMES[0])


def fig2(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    cs = np.linspace(0.05, 9.0, 500)
    for F, col in ((15.0, "#2a8a3c"), (20.0, "#1f5fa8"), (30.0, "#8e44ad")):
        ys = []
        for cc_ in cs:
            if cc_ <= P.p2 * P.L2:
                ys.append(0.0)
            elif cc_ >= P.p2 * (P.L2 + F):
                ys.append(1.0)
            else:
                ys.append(th.p2_delta_star(float(cc_), P.p2, P.L2, F))
        ax.plot(cs, ys, color=col, lw=1.9, label="$F=%g$" % F)
    ax.axhline(1.0, color="gray", ls=":", lw=1.0)
    for cid, cc in c.items():
        if cc["group"] == "P2":
            h, t = cc["hyper"], cc["theory"]
            if t["region"] == "pd":
                ax.plot([h["c"]], [t["delta_star"]], "o", ms=4.5, mfc="none",
                        mec="#e08a1e", mew=1.2,
                        label="P2 condition (closed form)" if cid == "p2_base" else None)
    ax.set_xlabel("per-period audit cost $c$")
    ax.set_ylabel("discount threshold $\\delta^{\\star}$")
    ax.set_title("(a) $\\delta^{\\star}$ against $c$ ($L=%g$, $p=%g$)" % (P.L2, P.p2))
    ax.set_ylim(-0.02, 1.05)
    ax.legend(fontsize=7.2, loc="lower right")
    ax2 = axes[1]
    tp, mp = [], []
    for cc in c.values():
        if cc["group"] == "P2":
            tp.append(cc["theory"]["surplus"])
            mp.append(cc["meas"]["surplus"]["mean"])
    lo = min(min(tp), min(mp)) - 1.0
    hi = max(max(tp), max(mp)) + 1.0
    ax2.plot([lo, hi], [lo, hi], "--", color="gray", lw=1.2, label="45-degree line")
    ax2.plot(tp, mp, "o", ms=5, mfc="none", mec="#1f5fa8", mew=1.3,
             label="simulated mean discounted surplus (P2 conditions)")
    ax2.set_xlabel("closed-form discounted surplus at $\\delta$")
    ax2.set_ylabel("simulated mean surplus")
    ax2.set_title("(b) simulated vs closed-form surplus")
    ax2.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    _save(fig, FIG_NAMES[1])


def fig3(res) -> None:
    c = res["conditions"]
    Hs = np.linspace(2.0, 92.0, 500)
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    for z, col, ls, lab in (("N", "#2a8a3c", "-", "none"),
                            ("S", "#1f5fa8", "--", "sanction"),
                            ("T", "#17a2b8", "-.", "public audit"),
                            ("M", "#8e44ad", "-", "mandate"),
                            ("I", "#c0392b", ":", "insurance")):
        ys = [th.p3_costs(float(h), P.k3, P.beta3, P.mbar, P.A_M, P.c_s, P.A_S, P.lam,
                          P.A_I, P.c_T, P.A_T)[z] for h in Hs]
        ax.plot(Hs, ys, color=col, ls=ls, lw=1.9, label=lab)
    for nm, thr in (("H_{NS}", th.p3_H_NS(P.k3, P.beta3, P.c_s, P.A_S)),
                    ("H_{ST}", th.p3_H_ST(P.k3, P.beta3, P.c_s, P.c_T, P.A_S, P.A_T)),
                    ("H_{TM}", th.p3_H_TM(P.k3, P.beta3, P.c_T, P.A_M, P.A_T)),
                    ("H_{MI}", th.p3_H_MI(P.k3, P.mbar, P.lam, P.A_M, P.A_I))):
        ax.axvline(thr, color="gray", ls=":", lw=1.0)
        ax.text(thr, ax.get_ylim()[1], "$%s$" % nm, fontsize=7, rotation=90,
                va="top", ha="right")
    for cid, cc in c.items():
        if cc["group"] == "P3":
            h, t = cc["hyper"], cc["theory"]
            ax.plot([h["H"]], [t["best_cost"]], "o", ms=4.5, mfc="none", mec="#e08a1e",
                    mew=1.2,
                    label="P3 condition: chosen cost (closed form)"
                    if cid == "p3_base" else None)
    ax.set_xlabel("expected harm at zero audit $H$")
    ax.set_ylabel("social cost $J_z$")
    ax.set_title("(a) social cost of the five options and switch harms")
    # audit m-7: the upper-left legend covered the H_NS, H_ST and H_TM labels; the
    # lower-right corner is empty at the baseline curves
    ax.legend(fontsize=7.0, loc="lower right")
    ax2 = axes[1]
    # audit m-7: panel (b) is titled "interior regimes" and the distortion formulas need
    # a_z < 1; the binding boundary is a_I = 1, i.e. H = k/(1 + lambda) = 86.96
    Hs_int = np.linspace(2.0, P.k3 / (1.0 + P.lam), 500)
    for z, col, ls, lab in (("N", "#2a8a3c", "-", "$D_N$"),
                            ("S", "#1f5fa8", "--", "$D_S$"),
                            ("T", "#17a2b8", "-.", "$D_T$"),
                            ("M", "#8e44ad", "-", "$D_M$"),
                            ("I", "#c0392b", ":", "$D_I$")):
        ys = []
        for h in Hs_int:
            if z == "N":
                ys.append(th.p3_dist_none(float(h), P.k3, P.beta3))
            elif z == "S":
                ys.append(th.p3_dist_sanction(float(h), P.k3, P.beta3, P.c_s))
            elif z == "T":
                ys.append(th.p3_dist_public_audit(float(h), P.k3, P.beta3, P.c_T))
            elif z == "M":
                ys.append(th.p3_dist_mandate(float(h), P.k3, P.mbar))
            else:
                ys.append(th.p3_dist_insurance(float(h), P.k3, P.lam))
        ax2.plot(Hs_int, ys, color=col, ls=ls, lw=1.9, label=lab)
    ax2.axvline(P.k3 * P.mbar, color="gray", ls=":", lw=1.0)
    ax2.axvline(P.k3 / (1.0 + P.lam), color="gray", ls="--", lw=0.9)
    ax2.set_xlabel("expected harm at zero audit $H$")
    ax2.set_ylabel("distortion relative to the optimum $D_z$")
    ax2.set_title("(b) distortions (interior regimes $a_z<1$)")
    ax2.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    _save(fig, FIG_NAMES[2])


def fig4(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    xs = [th.p4b_x(h, k, P.S4, P.gamma) for h, k in
          zip([th.p4_harm(P.D4, P.q04, s) for s in P.shares], P.kfleet)]
    mu = th.p4b_mu(xs, P.gamma, P.B4)
    xg = np.linspace(0.05, max(xs) * 1.15, 400)
    ax.plot(xg, [th.p4b_p(float(x), mu) for x in xg], color="#1f5fa8", lw=2,
            label="$p^{\\star}(x)=\\max\\{0,1-\\mu/x\\}$")
    ax.plot(xg, [th.p4b_effort(float(x), mu, P.gamma) for x in xg], color="#c0392b",
            lw=1.7, ls="--", label="$e^{\\star}(x)=\\max\\{0,\\ln(x/\\mu)/\\gamma\\}$")
    ax.axvline(mu, color="gray", ls=":", lw=1.1, label="$\\mu$ (water level)")
    # audit m-7: firm annotations get per-firm offsets that avoid the points and curves,
    # and the firm markers are named in the legend
    firm_offsets = {0: (6, 4), 1: (-44, 12), 2: (10, -16), 3: (12, -20), 4: (-34, 10)}
    for i, x in enumerate(xs):
        ax.plot([x], [th.p4b_p(x, mu)], "o", ms=5.5, mfc="none", mec="#e08a1e", mew=1.3,
                label="firm $p_i^{\\star}$ (closed form)" if i == 0 else None)
        ax.plot([x], [th.p4b_effort(x, mu, P.gamma)], "s", ms=4.5, mfc="none",
                mec="#e08a1e", mew=1.1,
                label="firm $e_i^{\\star}$ (closed form)" if i == 0 else None)
        ax.annotate("firm %d" % (i + 1), (x, th.p4b_p(x, mu)), fontsize=6.5,
                    textcoords="offset points", xytext=firm_offsets[i])
    ax.set_xlabel("benefit-to-cost ratio $x_i=\\gamma S H_i/k_i$")
    ax.set_ylabel("inspection probability / effort")
    ax.set_title("(a) KKT water-filling (P4b, baseline budget $B=%g$)" % P.B4)
    ax.legend(fontsize=7.0, loc="upper left")
    ax2 = axes[1]
    ths = np.linspace(0.25, 0.95, 300)
    qs = [th.p5_qstar(P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL, float(t), P.alpha, P.S5, P.F5)
          for t in ths]
    xs5 = [th.p5_xstar(float(t), P.D5, P.qH, P.qL, P.A5, P.alpha, P.CF) for t in ths]
    ax2.plot(ths, qs, color="#1f5fa8", lw=2, label="$q^{\\star}$ (separating threshold)")
    ax2.plot(ths, xs5, color="#2a8a3c", lw=2, ls="--",
             label="$x^{\\star}$ (mixed-equilibrium compliance)")
    for cid, cc in c.items():
        if cc["group"] == "P5":
            h, t = cc["hyper"], cc["theory"]
            if abs(h["alpha"] - P.alpha) < 1e-12 and abs(h["S"] - P.S5) < 1e-12 \
                    and abs(h["F"] - P.F5) < 1e-12 and abs(h["c"] - P.c5) < 1e-12 \
                    and abs(h["D"] - P.D5) < 1e-12:
                ax2.plot([h["theta"]], [t["q_star"]], "o", ms=5, mfc="none",
                         mec="#e08a1e", mew=1.3,
                         label="P5 condition $q^{\\star}$ (closed form)"
                         if cid == "p5_base" else None)
                ax2.plot([h["theta"]], [t["x_star"]], "s", ms=4.5, mfc="none",
                         mec="#e08a1e", mew=1.1,
                         label="P5 condition $x^{\\star}$ (closed form)"
                         if cid == "p5_base" else None)
    ax2.set_xlabel("detection probability $\\theta$")
    ax2.set_ylabel("probability")
    ax2.set_title("(b) separating threshold $q^{\\star}$ and compliance share $x^{\\star}$ (P5)")
    ax2.set_ylim(0.0, 1.0)
    ax2.legend(fontsize=7.0, loc="center right")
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

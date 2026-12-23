"""Generate the four figures of Study 25 (deterministic, Agg backend).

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

RESULTS = os.path.join(ROOT, "results", "payment_results.json")
FIGDIR = os.path.join(ROOT, "figures")
PAPERFIG = os.path.join(ROOT, "paper", "figures")
FIG_NAMES = ["fig1_escrow.png", "fig2_split.png", "fig3_ladder.png",
             "fig4_kkt_mediation.png"]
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
    taus = np.linspace(0.0, 4.0, 400)
    for V, col in ((100.0, "#2a8a3c"), (400.0, "#1f5fa8"), (800.0, "#8e44ad")):
        ys = [th.p1_cost(V, P.q, P.lam, P.f, P.d, float(t)) for t in taus]
        ax.plot(taus, ys, color=col, lw=1.9, label="$V=%g$" % V)
        ts = th.p1_tau_star(V, P.q, P.lam, P.f, P.d)
        if ts > 0.0:
            ax.plot([ts], [th.p1_cost(V, P.q, P.lam, P.f, P.d, ts)], "o", ms=5.5,
                    mfc="none", mec=col, mew=1.3)
    ax.set_xlabel("escrow delay $\\tau$")
    ax.set_ylabel("expected cost $C(\\tau)$")
    ax.set_title("(a) expected cost of escrow delay (circles: $\\tau^{\\star}$)")
    ax.set_ylim(0.0, 22.0)
    ax.legend(fontsize=7.5, loc="upper right")
    ax2 = axes[1]
    tp, mp = [], []
    for cc in c.values():
        if cc["group"] == "P1":
            tp.append(cc["theory"]["cost_opt"])
            mp.append(cc["meas"]["cost"]["mean"])
    lo = min(min(tp), min(mp)) - 2.0
    hi = max(max(tp), max(mp)) + 2.0
    ax2.plot([lo, hi], [lo, hi], "--", color="gray", lw=1.2, label="45-degree line")
    ax2.plot(tp, mp, "o", ms=5, mfc="none", mec="#1f5fa8", mew=1.3,
             label="simulated mean cost at $\\tau_o$ (P1 conditions)")
    ax2.set_xlabel("closed-form cost $C(\\tau_o)$")
    ax2.set_ylabel("simulated mean cost")
    ax2.set_title("(b) simulated vs closed-form escrow cost")
    ax2.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    _save(fig, FIG_NAMES[0])


def fig2(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    ss = np.linspace(0.0, 1.0, 400)
    for H, col in ((40.0, "#2a8a3c"), (60.0, "#1f5fa8"), (70.0, "#e08a1e"),
                   (90.0, "#8e44ad")):
        ys = [th.p2_J(H, 100.0, 100.0, float(s), 0.0) for s in ss]
        ax.plot(ss, ys, color=col, lw=1.9, label="$H=%g$ ($H/k=%.2f$)" % (H, H / 100.0))
    ax.axvline(0.5, color="gray", ls=":", lw=1.1)
    ax.text(0.5, ax.get_ylim()[1], "$s=1/2$", fontsize=7, ha="center", va="top")
    ax.set_xlabel("provider liability share $s$")
    ax.set_ylabel("social cost $J(s)$")
    ax.set_title("(a) liability split and social cost ($k_A=k_U=100$, $\\gamma=0$)")
    ax.legend(fontsize=7.2, loc="upper right")
    ax2 = axes[1]
    tp, mp = [], []
    for cc in c.values():
        if cc["group"] == "P2":
            tp.append(cc["theory"]["J_eq"])
            mp.append(cc["meas"]["J_eq"]["mean"])
    lo = min(min(tp), min(mp)) - 2.0
    hi = max(max(tp), max(mp)) + 2.0
    ax2.plot([lo, hi], [lo, hi], "--", color="gray", lw=1.2, label="45-degree line")
    ax2.plot(tp, mp, "o", ms=5, mfc="none", mec="#1f5fa8", mew=1.3,
             label="simulated mean $J$ at equilibrium care (P2 conditions)")
    ax2.set_xlabel("closed-form social cost $J^{\\rm eq}$")
    ax2.set_ylabel("simulated mean social cost")
    ax2.set_title("(b) simulated vs closed-form social cost")
    ax2.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    _save(fig, FIG_NAMES[1])


def fig3(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    Vs = np.geomspace(30.0, 12000.0, 500)
    styles = (("0", "#7f8c8d", ":", "immediate $C_0$"),
              ("E", "#1f5fa8", "-", "escrow $C_E$"),
              ("S", "#2a8a3c", "--", "staged $C_S$"),
              ("B", "#8e44ad", "-.", "bond $C_B$"))
    for z, col, ls, lab in styles:
        ys = []
        for V in Vs:
            costs = th.p3_costs(float(V), P.q3, P.lam3, P.f3, P.d3, P.taumax3, P.a3,
                                P.Lmax3, P.r3, P.th3, P.AB3)
            ys.append(costs[z])
        ax.plot(Vs, ys, color=col, ls=ls, lw=1.9, label=lab)
    for nm, thr in (("V^{*}", th.p3_V_esc(P.d3, P.f3, P.lam3, P.q3)),
                    ("V_{ES}", th.p3_V_ES(P.q3, P.f3, P.d3, P.lam3, P.taumax3, P.a3)),
                    ("V_{SB}", th.p3_V_SB(P.q3, P.a3, P.Lmax3, P.r3, P.th3, P.AB3))):
        ax.axvline(thr, color="gray", ls=":", lw=1.0)
    # switch-value labels: horizontal, 8.5 pt, at the top of the panel with a white
    # backing box, offset left/right so nearby values (V_ES, V_SB) do not collide
    for nm, thr, ytxt, ha, dx in (("V^{*}", th.p3_V_esc(P.d3, P.f3, P.lam3, P.q3),
                                   15.0, "left", 1.06),
                                  ("V_{ES}", th.p3_V_ES(P.q3, P.f3, P.d3, P.lam3, P.taumax3, P.a3),
                                   82.0, "right", 0.94),
                                  ("V_{SB}", th.p3_V_SB(P.q3, P.a3, P.Lmax3, P.r3, P.th3, P.AB3),
                                   74.0, "left", 1.06)):
        ax.text(thr * dx, ytxt, "$%s$" % nm, fontsize=8.5, ha=ha, va="center",
                bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.85))
    ax.set_xscale("log")
    ax.set_xlabel("transaction value $V$ (log scale)")
    ax.set_ylabel("expected social cost")
    ax.set_title("(a) instrument costs and the switch values (baseline)")
    ax.set_ylim(0.0, 90.0)
    ax.legend(fontsize=7.0, loc="upper left")
    ax2 = axes[1]
    tp, mp = [], []
    for cc in c.values():
        if cc["group"] == "P3":
            for z in ("0", "E", "S", "B"):
                tp.append(cc["theory"]["cost_" + z])
                mp.append(cc["meas"]["cost_" + z]["mean"])
    lo = min(min(tp), min(mp)) - 2.0
    hi = max(max(tp), max(mp)) + 2.0
    ax2.plot([lo, hi], [lo, hi], "--", color="gray", lw=1.2, label="45-degree line")
    ax2.plot(tp, mp, "o", ms=4.5, mfc="none", mec="#1f5fa8", mew=1.1,
             label="simulated mean cost, four instruments (P3 conditions)")
    ax2.set_xlabel("closed-form instrument cost")
    ax2.set_ylabel("simulated mean cost")
    ax2.set_title("(b) simulated vs closed-form instrument costs")
    ax2.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    _save(fig, FIG_NAMES[2])


def fig4(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    xs = [th.p4b_x(th.p4_harm(P.D4, n, q), P.gamma4) for n, q in zip(P.n4, P.q4)]
    mu = th.p4b_mu(xs, P.gamma4, P.B4)
    xg = np.linspace(1.0, max(xs) * 1.15, 400)
    ax.plot(xg, [th.p4b_effort(float(x), mu, P.gamma4) for x in xg], color="#1f5fa8",
            lw=2, label="$e^{\\star}(x)=\\max\\{0,\\ln(x/\\mu)/\\gamma\\}$ (left)")
    ax.axvline(mu, color="gray", ls=":", lw=1.1)
    ax2r = ax.twinx()
    ax2r.plot(xg, [min(1.0, mu / x) if x > mu else 1.0 for x in xg], color="#c0392b",
              lw=1.7, ls="--",
              label="residual share $r^{\\star}(x)=\\min\\{1,\\mu/x\\}$ (right)")
    ax2r.axvline(mu, color="gray", ls=":", lw=1.1, label="$\\mu$ (water level)")
    ax2r.set_ylabel("residual dispute share")
    ax2r.set_ylim(0.0, 1.1)
    ax2r.grid(False)
    offs = {0: (-58, 4), 2: (10, -16), 3: (8, 8), 4: (4, 12)}
    for i, x in enumerate(xs):
        ax.plot([x], [th.p4b_effort(x, mu, P.gamma4)], "o", ms=5.5, mfc="none",
                mec="#e08a1e", mew=1.3,
                label="class $e_i^{\\star}$ (closed form)" if i == 0 else None)
        if i == 1:
            continue                                    # classes 1 and 2 are tied in x
        name = "classes 1,2" if i == 0 else "class %d" % (i + 1)
        ax.annotate(name, (x, th.p4b_effort(x, mu, P.gamma4)), fontsize=6.5,
                    textcoords="offset points", xytext=offs[i])
    ax.set_xlabel("index $x_i=\\gamma H_i$")
    ax.set_ylabel("mediation effort $e^{\\star}$")
    ax.set_title("(a) KKT water-filling of the mediation budget ($B=%g$)" % P.B4)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2r.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=6.4, loc="lower right")
    ax2 = axes[1]
    Vb = P.cF5 * P.S5 / ((P.c5 - P.cw5) + P.zeta5 * P.cF5 - P.cF5)
    Vs = np.linspace(Vb, 300.0, 400)
    qs = [max(0.0, th.p5_q_star(P.c5 - P.cw5, P.zeta5, P.cF5, float(v), P.S5, P.kappa5))
          if th.p5_theta_req(P.c5 - P.cw5, P.zeta5, P.cF5, float(v), P.S5)
          > th.p5_alpha_F(P.cF5, float(v)) else 0.0 for v in Vs]
    ax2.plot(Vs, qs, color="#1f5fa8", lw=2, label="separating threshold $q^{\\star}(V)$")
    ax2.axvline(Vb,
                color="gray", ls=":", lw=1.1, label="$V_b$ (zero-review boundary)")
    for cid, cc in c.items():
        if cc["group"] == "P5":
            h, t = cc["hyper"], cc["theory"]
            if abs(h["S"] - P.S5) < 1e-12 and abs(h["cF"] - P.cF5) < 1e-12 \
                    and abs(h["zeta"] - P.zeta5) < 1e-12 and abs(h["kappa"] - P.kappa5) < 1e-12 \
                    and abs(h["c"] - P.c5) < 1e-12 and abs(h["cw"] - P.cw5) < 1e-12:
                ax2.plot([h["V"]], [t["q_star"]], "o", ms=5.5, mfc="none",
                         mec="#e08a1e", mew=1.3,
                         label="P5 condition $q^{\\star}$ (closed form)"
                         if cid == "p5_base" else None)
    ax2.set_xlabel("transaction value $V$")
    ax2.set_ylabel("separating review intensity $q^{\\star}$")
    ax2.set_title("(b) separating threshold of noisy mediation (P5)")
    ax2.set_ylim(0.0, max(qs) * 1.05)
    ax2.legend(fontsize=7.0, loc="upper right")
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

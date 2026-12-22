"""Generate the four figures of Study 22 (deterministic, Agg backend).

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

RESULTS = os.path.join(ROOT, "results", "cooling_results.json")
FIGDIR = os.path.join(ROOT, "figures")
PAPERFIG = os.path.join(ROOT, "paper", "figures")
FIG_NAMES = ["fig1_attack.png", "fig2_cooling.png", "fig3_menu.png", "fig4_allocation.png"]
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
    xs = np.linspace(5.0, 240.0, 400)
    prof = [max(0.0, th.attack_profit(float(ca), P.L, P.p0, P.eta, P.cf)) for ca in xs]
    ax.plot(xs, prof, color="#1f5fa8", lw=2, label="maximised profit $\\Pi^{\\star}$")
    cac = th.entry_threshold(P.L, P.p0, P.eta, P.cf)
    ax.axvline(cac, color="#c0392b", ls="--", lw=1.2, label="entry threshold $c_a^{\\rm crit}$")
    ax.axvline(P.eta * P.L, color="#2a8a3c", ls=":", lw=1.2, label="cap boundary $\\eta L$")
    for cid in [k for k in c if c[k]["group"] == "P1" and c[k]["hyper"]["L"] == P.L
                and c[k]["hyper"]["eta"] == P.eta and c[k]["hyper"]["cf"] == P.cf]:
        cc = c[cid]
        ax.plot([cc["hyper"]["ca"]], [cc["meas"]["profit"]["mean"]], "o", ms=5,
                mfc="none", mec="#e08a1e", mew=1.3,
                label="simulation" if cid == "p1_ca060" else None)
    ax.set_xlabel("AI personalization cost scale $c_a$")
    ax.set_ylabel("attacker profit per target")
    ax.set_title("(a) entry threshold under collapsing personalization cost (P1)")
    ax.legend(fontsize=7.5, loc="upper right")
    ax2 = axes[1]
    ax2.plot(xs, [th.attack_intensity(float(ca), P.eta, P.L) for ca in xs],
             color="#1f5fa8", lw=2, label="$z^{\\star}(c_a)$")
    ax2.plot(xs, [th.attack_success(th.attack_intensity(float(ca), P.eta, P.L), P.p0, P.eta)
                  for ca in xs], color="#8e44ad", lw=2, ls="--",
             label="success $p(z^{\\star})$")
    for cid in [k for k in c if c[k]["group"] == "P1" and c[k]["hyper"]["L"] == P.L
                and c[k]["hyper"]["eta"] == P.eta and c[k]["hyper"]["cf"] == P.cf]:
        cc = c[cid]
        ax2.plot([cc["hyper"]["ca"]], [cc["meas"]["success_rate"]["mean"]], "o", ms=5,
                 mfc="none", mec="#e08a1e", mew=1.3,
                 label="simulated success" if cid == "p1_ca060" else None)
    ax2.axvline(cac, color="#c0392b", ls="--", lw=1.2)
    ax2.axvline(P.eta * P.L, color="#2a8a3c", ls=":", lw=1.2)
    ax2.set_xlabel("AI personalization cost scale $c_a$")
    ax2.set_ylabel("personalization intensity / success probability")
    ax2.set_title("(b) intensity, success probability and the cap $z^{\\star}=1$")
    ax2.legend(fontsize=7.5, loc="upper right")
    fig.tight_layout()
    _save(fig, FIG_NAMES[0])


def fig2(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    ts = np.linspace(0.0, 6.0, 300)
    for kap, col in ((0.6, "#2a8a3c"), (1.2, "#1f5fa8"), (2.5, "#8e44ad")):
        ys = [th.cooling_cost(float(t), P.A2, P.p0, kap, P.c2) for t in ts]
        ax.plot(ts, ys, color=col, lw=1.8, label="$\\kappa=%g$" % kap)
        tstar = th.cooling_tau_star(P.A2, P.p0, kap, P.c2, P.tau_max)
        ax.plot([tstar], [th.cooling_cost(tstar, P.A2, P.p0, kap, P.c2)], "*", ms=10,
                color=col, zorder=5)
    for cid in [k for k in c if c[k]["group"] == "P2" and c[k]["hyper"]["c"] == P.c2
                and c[k]["hyper"]["tau_max"] == P.tau_max
                and c[k]["hyper"]["p0"] == P.p0 and c[k]["hyper"]["A"] == P.A2
                and c[k]["hyper"]["kappa"] == P.kappa]:
        cc = c[cid]
        ax.plot([cc["theory"]["tau_star"]], [cc["meas"]["cost"]["mean"]], "o", ms=5,
                mfc="none", mec="#e08a1e", mew=1.3,
                label="simulation at $\\tau^{\\star}$")
    ax.set_xlabel("cooling delay $\\tau$ (hours)")
    ax.set_ylabel("social cost $C(\\tau)$")
    ax.set_title("(a) optimal cooling delay $\\tau^{\\star}$ across decay rates (P2)")
    ax.legend(fontsize=7.5, loc="upper right")
    ax2 = axes[1]
    tgrid = np.linspace(0.0, 5.0, 300)
    phi = P.c2 * tgrid
    H = [th.cooling_frontier_harm(float(p), P.A2, P.p0, P.kappa, P.c2) for p in phi]
    ax2.plot(phi, H, color="#1f5fa8", lw=2, label="harm-friction frontier $H(\\Phi)$")
    tstar = th.cooling_tau_star(P.A2, P.p0, P.kappa, P.c2, P.tau_max)
    astar, hstar = P.c2 * tstar, P.A2 * P.p0 * th.cooling_survival(tstar, P.kappa)
    ax2.plot([astar], [hstar], "*", ms=12, color="#c0392b", zorder=5,
             label="optimum (slope $-1$)")
    tang = [hstar - (x - astar) for x in np.linspace(0.0, P.c2 * 5.0, 50)]
    mask = np.array(tang) >= 0
    ax2.plot(np.linspace(0.0, P.c2 * 5.0, 50)[mask], np.array(tang)[mask],
             color="#c0392b", ls="--", lw=1.1, label="slope $-1$ tangent")
    for cid in [k for k in c if c[k]["group"] == "P2" and c[k]["hyper"]["kappa"] == P.kappa
                and c[k]["hyper"]["tau_max"] == P.tau_max and c[k]["hyper"]["A"] == P.A2
                and c[k]["hyper"]["p0"] == P.p0 and c[k]["hyper"]["c"] == P.c2]:
        cc = c[cid]
        ax2.plot([cc["hyper"]["c"] * cc["theory"]["tau_star"]],
                 [cc["hyper"]["A"] * cc["hyper"]["p0"] * cc["meas"]["hot_frac"]["mean"]],
                 "o", ms=5, mfc="none", mec="#e08a1e", mew=1.3, label="simulation at $\\tau^{\\star}$")
    ax2.set_xlabel("friction $\\Phi=c\\tau$")
    ax2.set_ylabel("residual harm $H$")
    ax2.set_title("(b) harm-friction Pareto frontier at $\\kappa=%g$" % P.kappa)
    ax2.legend(fontsize=7.5, loc="upper right")
    fig.tight_layout()
    _save(fig, FIG_NAMES[1])


def fig3(res) -> None:
    c = res["conditions"]
    sW = th.sigma_warning(P.eta_W)
    sD = th.sigma_delay(P.tau3, P.q_C, P.kappa)
    sP = th.sigma_approval(P.q_1, P.q_2)
    fD = P.F_D + P.c3 * P.tau3
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    As = np.linspace(0.0, 7000.0, 400)
    for name, sig, fric, col in (("warning alone", sW, P.f_W, "#2a8a3c"),
                                 ("delay + confirmation", sD, fD, "#1f5fa8"),
                                 ("two-person approval", sP, P.F_P, "#8e44ad")):
        ax.plot(As, [P.rho * P.theta * P.p03 * float(a) * sig + fric for a in As],
                color=col, lw=1.9, label=name)
    awd = th.threshold_WD(P.rho, P.theta, P.p03, sW, sD, P.f_W, P.F_D, P.c3, P.tau3)
    adp = th.threshold_DP(P.rho, P.theta, P.p03, sD, sP, P.F_D, P.c3, P.tau3, P.F_P)
    ax.axvline(awd, color="#c0392b", ls="--", lw=1.1, label="$A_{WD}$")
    ax.axvline(adp, color="#c0392b", ls=":", lw=1.1, label="$A_{DP}$")
    for cid in [k for k in c if c[k]["group"] == "P3" and c[k]["hyper"]["rho"] == P.rho
                and c[k]["hyper"]["theta"] == P.theta and c[k]["hyper"]["tau"] == P.tau3
                and c[k]["hyper"]["q_C"] == P.q_C and c[k]["hyper"]["eta_W"] == P.eta_W]:
        cc = c[cid]
        ax.plot([cc["hyper"]["A"]], [cc["meas"]["cost_chosen"]["mean"]], "o", ms=5,
                mfc="none", mec="#e08a1e", mew=1.3,
                label="simulated chosen cost" if cid == "p3_A3000" else None)
    ax.set_xlabel("request amount $A$")
    ax.set_ylabel("expected cost $J_i(A)$")
    ax.set_title("(a) lower envelope of warning, delay+confirmation, two-person approval (P3)")
    ax.legend(fontsize=7.2, loc="upper left")
    ax2 = axes[1]
    rhos = np.linspace(0.01, 0.20, 200)
    for theta, col, ls in ((1.0, "#1f5fa8", "-"), (1.6, "#c0392b", "--")):
        ax2.plot(rhos, [th.threshold_WD(float(r), theta, P.p03, sW, sD, P.f_W, P.F_D, P.c3, P.tau3)
                        for r in rhos], color=col, lw=1.8, ls=ls,
                 label="$A_{WD}$, $\\theta=%g$" % theta)
        ax2.plot(rhos, [th.threshold_DP(float(r), theta, P.p03, sD, sP, P.F_D, P.c3, P.tau3, P.F_P)
                        for r in rhos], color=col, lw=1.8, ls=":")
    ax2.plot([], [], color="gray", ls=":", label="$A_{DP}$ (dotted)")
    for cid in [k for k in c if c[k]["group"] == "P3"]:
        cc = c[cid]
        h = cc["hyper"]
        if (h["tau"] == P.tau3 and h["q_C"] == P.q_C and h["eta_W"] == P.eta_W
                and h["theta"] in (1.0, 1.6)):
            ax2.plot([h["rho"]], [cc["theory"]["A_WD"]], "o", ms=5, mfc="none",
                     mec="#e08a1e", mew=1.3,
                     label="condition $A_{WD}$" if cid == "p3_A3000" else None)
    ax2.set_yscale("log")
    ax2.set_xlabel("fraud prior $\\rho$")
    ax2.set_ylabel("switch amount $A$ (log scale)")
    ax2.set_title("(b) switch amounts fall with risk $\\rho$ and vulnerability $\\theta$")
    ax2.legend(fontsize=7.2, loc="upper right")
    fig.tight_layout()
    _save(fig, FIG_NAMES[2])


def fig4(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    Bs = np.linspace(0.0, 12.0, 240)
    ax.plot(Bs, [th.tiered_allocate(float(b), P.H4, P.kappa4)["residual"] for b in Bs],
            color="#1f5fa8", lw=2, label="tiered $R^{\\star}(B)$")
    ax.plot(Bs, [th.uniform_allocate(float(b), P.H4, P.kappa4)["residual"] for b in Bs],
            color="#c0392b", lw=1.8, ls="--", label="uniform $R_{\\rm unif}(B)$")
    for cid in [k for k in c if c[k]["group"] == "P4" and c[k]["hyper"]["harms"] == list(P.H4)
                and c[k]["hyper"]["kappa"] == P.kappa4]:
        cc = c[cid]
        ax.plot([cc["hyper"]["B"]], [cc["meas"]["harm"]["mean"]], "o", ms=5,
                mfc="none", mec="#1f5fa8", mew=1.4)
        ax.plot([cc["hyper"]["B"]], [cc["meas"]["harm_uniform"]["mean"]], "s", ms=4,
                mfc="none", mec="#c0392b", mew=1.2)
    ax.plot([], [], "o", ms=5, mfc="none", mec="#1f5fa8", label="tiered sim.")
    ax.plot([], [], "s", ms=4, mfc="none", mec="#c0392b", label="uniform sim.")
    ax.axvline(P.B4, color="gray", ls=":", lw=1.0)
    ax.set_xlabel("friction budget $B$")
    ax.set_ylabel("residual expected harm")
    ax.set_title("(a) residual harm across budgets (P4)")
    ax.legend(fontsize=7.5, loc="upper right")
    ax2 = axes[1]
    sol = th.tiered_allocate(P.B4, P.H4, P.kappa4)
    uni = th.uniform_allocate(P.B4, P.H4, P.kappa4)
    xs = np.arange(len(P.H4))
    ax2.bar(xs - 0.18, sol["x"], width=0.36, color="#1f5fa8", label="tiered $x^{\\star}$")
    ax2.bar(xs + 0.18, uni["x"], width=0.36, color="#c0392b", label="uniform $B/n$")
    ax2.set_xticks(xs)
    ax2.set_xticklabels(["tier 1 (65+)", "tier 2 (50-64)", "tier 3 (30-49)", "tier 4 (18-29)"])
    ax2.set_ylabel("friction budget allocated")
    ax2.set_title("(b) allocation at $B=%g$, $h=(%g,%g,%g,%g)$" % ((P.B4,) + tuple(P.H4)))
    ax2.legend(fontsize=8)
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

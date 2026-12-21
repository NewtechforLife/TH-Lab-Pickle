"""Generate the four figures of Study 19 (deterministic, Agg backend).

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

RESULTS = os.path.join(ROOT, "results", "lpp_results.json")
FIGDIR = os.path.join(ROOT, "figures")
PAPERFIG = os.path.join(ROOT, "paper", "figures")
FIG_NAMES = ["fig1_frontier.png", "fig2_jit.png", "fig3_branch.png", "fig4_kkt.png"]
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
    verts = th.frontier_vertices(P)
    h = [v[0] for v in verts]
    u = [v[1] for v in verts]
    fig, ax = plt.subplots(figsize=(6.2, 4.0))
    ax.plot(h, u, "-o", color="#1f5fa8", lw=2, label="tiered frontier $U^*(B)$")
    Bs = np.linspace(0, th.harm_tot(P), 200)
    ax.plot(Bs, [th.blanket_utility(float(b), P) for b in Bs], "--", color="#c0392b", lw=2,
            label="blanket (single switch)")
    for (hx, ux), lab in zip(verts[1:], [r"$\kappa_1$", r"$\kappa_2$", r"$\kappa_3$"]):
        ax.annotate(lab, (hx, ux), textcoords="offset points", xytext=(6, -12), fontsize=9)
    c = res["conditions"]
    xb, yb = c["p1_tier_base"]["meas"]["harm"]["mean"], c["p1_tier_base"]["meas"]["utility"]["mean"]
    xl, yl = c["p1_blanket_base"]["meas"]["harm"]["mean"], c["p1_blanket_base"]["meas"]["utility"]["mean"]
    ax.plot([xb], [yb], "o", ms=8, mfc="none", mec="#1f5fa8", mew=1.8, label="sim. tiered at $B=12$")
    ax.plot([xl], [yl], "s", ms=8, mfc="none", mec="#c0392b", mew=1.8, label="sim. blanket at $B=12$")
    ax.axvline(P.B_base, color="gray", lw=0.8, ls=":")
    ax.set_xlabel("expected harm $H$ (loss units per 100 tasks)")
    ax.set_ylabel("utility $U$ (completed tasks per 100)")
    ax.set_title("Tiered vs blanket permission frontier (Prop. 1)")
    ax.legend(fontsize=8, loc="lower right")
    _save(fig, FIG_NAMES[0])


def fig2(res) -> None:
    Ls = list(range(0, 16))
    ys = [th.jit_cost_L(L, P) for L in Ls if L >= 1]
    fig, ax = plt.subplots(figsize=(6.2, 4.0))
    ax.plot(Ls[1:], ys, "-", color="#1f5fa8", lw=2, label="closed form $C(L)$")
    ax.axhline(th.jit_cost_L(0, P), color="#c0392b", ls="--", lw=1.5, label="static ($L=\\infty$)")
    c = res["conditions"]
    for cid in ["p2_L1", "p2_L2", "p2_L3", "p2_L4", "p2_L5", "p2_L6", "p2_L8", "p2_L12"]:
        L = c[cid]["hyper"]["L"]
        m = c[cid]["meas"]["cost"]
        err = [[m["mean"] - m["lo"]], [m["hi"] - m["mean"]]]
        ax.errorbar([L], [m["mean"]], yerr=err, fmt="o", ms=4, color="#e08a1e", capsize=2)
    ax.plot([], [], "o", ms=4, color="#e08a1e", label="simulation (95% CI)")
    Lopt, Copt = th.jit_int_optimum(P)
    ax.plot([Lopt], [Copt], "*", ms=14, color="#2a8a3c", zorder=5,
            label="optimum $L^\\star=%d$" % Lopt)
    ax.set_xlabel("lease length $L$ (task steps)")
    ax.set_ylabel("expected cost per task step")
    ax.set_title("Just-in-time lease cost (Prop. 2)")
    ax.legend(fontsize=8)
    _save(fig, FIG_NAMES[1])


def fig3(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.0, 4.0))
    ax = axes[0]
    gs = [0.0, 0.2, 0.4, 0.6]
    ss = [0.0, 0.2, 0.4]
    Z = np.zeros((len(ss), len(gs)))
    for i, s in enumerate(ss):
        for j, g in enumerate(gs):
            cid = "p3_g%d_s%d" % (int(round(g * 100)), int(round(s * 100)))
            Z[i, j] = c[cid]["meas"]["outbreak_frac"]["mean"]
    im = ax.imshow(Z, origin="lower", aspect="auto", cmap="viridis",
                   extent=[-0.1, 0.7, -0.1, 0.5], vmin=0, vmax=1)
    gg = np.linspace(0, 0.7, 200)
    base = P.tau * P.b
    with np.errstate(divide="ignore", invalid="ignore"):
        sc = 1.0 - 1.0 / (base * (1.0 - P.d_gate * gg))
    ok = (sc >= 0) & (sc <= 0.5)
    ax.plot(gg[ok], sc[ok], "w-", lw=2.5, label="$R=1$ threshold")
    ax.plot(gg[ok], sc[ok], "k--", lw=1.2)
    ax.set_xlabel("gate coverage $g$")
    ax.set_ylabel("scope separation $s$")
    ax.set_title("(a) measured outbreak fraction")
    ax.legend(fontsize=8, loc="upper right")
    fig.colorbar(im, ax=ax, fraction=0.046)
    ax2 = axes[1]
    Rs = np.linspace(0.5, 2.1, 400)
    ax2.plot(Rs, [th.outbreak_prob(float(r)) for r in Rs], color="#1f5fa8", lw=2,
             label="closed form $1-q$")
    rx = [c[cid]["theory"]["R"] for cid in c if cid.startswith("p3_")]
    my = [c[cid]["meas"]["outbreak_frac"]["mean"] for cid in c if cid.startswith("p3_")]
    ax2.plot(rx, my, "o", ms=5, color="#e08a1e", label="simulation")
    ax2.axvline(1.0, color="gray", ls=":", lw=1)
    ax2.set_xlabel("reproduction number $R$")
    ax2.set_ylabel("outbreak probability")
    ax2.set_title("(b) propagation threshold at $R=1$")
    ax2.legend(fontsize=8)
    fig.tight_layout()
    _save(fig, FIG_NAMES[2])


def fig4(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.0, 4.0))
    ax = axes[0]
    As = [0, 5, 10, 20, 40]
    kk = [c["p4_kkt_A%02d" % a]["theory"]["residual"] for a in As]
    un = [c["p4_uniform_A%02d" % a]["theory"]["residual"] for a in As]
    ax.plot(As, kk, "-o", color="#1f5fa8", lw=2, label="KKT optimal")
    ax.plot(As, un, "--s", color="#c0392b", lw=2, label="uniform allocation")
    kms = [c["p4_kkt_A%02d" % a]["meas"]["residual"]["mean"] for a in As]
    ax.plot(As, kms, "o", ms=8, mfc="none", mec="#1f5fa8", label="KKT simulation")
    ax.set_xlabel("approval capacity $A$ (approvals per session)")
    ax.set_ylabel("residual harm")
    ax.set_title("(a) KKT allocation vs uniform (Prop. 4)")
    ax.legend(fontsize=8)
    ax2 = axes[1]
    sol = th.kkt_solve(P.A_base, P)["lam"]
    uni = th.uniform_allocation(P.A_base, len(P.H4))
    xs = np.arange(len(P.H4))
    ax2.bar(xs - 0.18, sol, width=0.36, color="#1f5fa8", label="KKT $\\lambda$ at $A=20$")
    ax2.bar(xs + 0.18, uni, width=0.36, color="#c0392b", label="uniform")
    ax2.set_xticks(xs)
    ax2.set_xticklabels(["tier 1 (read)", "tier 2 (write)", "tier 3 (act)"])
    ax2.set_ylabel("approval load $\\lambda_t$")
    ax2.set_title("(b) approval load by tier")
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

"""Generate the four figures of Study 21 (deterministic, Agg backend).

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

RESULTS = os.path.join(ROOT, "results", "deskilling_results.json")
FIGDIR = os.path.join(ROOT, "figures")
PAPERFIG = os.path.join(ROOT, "paper", "figures")
FIG_NAMES = ["fig1_skill.png", "fig2_transfer.png", "fig3_protocol.png", "fig4_allocation.png"]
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
    ac = th.a_crit(P.lam, P.d, P.gam)
    xs = np.linspace(0.0, 0.99, 300)
    ys = [th.skill_steady(float(a), P.lam, P.d, P.gam) for a in xs]
    ax.plot(xs, ys, color="#1f5fa8", lw=2, label="theory $s^{\\star}(a)$")
    ax.axvline(ac, color="#c0392b", ls="--", lw=1.2)
    ax.axvspan(ac, 1.0, color="#c0392b", alpha=0.10, label="collapse ($a\\geq a_c$)")
    for cid in ["p1_a000", "p1_a010", "p1_a020", "p1_a030", "p1_a040", "p1_a050",
                "p1_a055", "p1_a060", "p1_a068", "p1_a075", "p1_a085"]:
        cc = c[cid]
        ax.plot([cc["hyper"]["a"]], [cc["meas"]["s_final"]["mean"]], "o", ms=5,
                mfc="none", mec="#e08a1e", mew=1.4,
                label="simulation" if cid == "p1_a000" else None)
    ax.set_xlabel("AI reliance rate $a$")
    ax.set_ylabel("steady-state skill $s^{\\star}$")
    ax.set_title("(a) deskilling steady state and collapse (P1)")
    ax.legend(fontsize=8, loc="upper right")
    ax2 = axes[1]
    ts = np.arange(0, P.T_trans + 1)
    colors = {0.0: "#2a8a3c", 0.2: "#1f5fa8", 0.4: "#e08a1e", 0.55: "#8e44ad"}
    ids = {0.0: "p5a_q00", 0.2: "p5a_q20", 0.4: "p5a_q40", 0.55: "p5a_q55"}
    for a1, col in colors.items():
        ax2.plot(ts, [th.skill_transient(P.s_init, int(t), a1, P.lam, P.d, P.gam) for t in ts],
                 color=col, lw=1.8, label="$a_1=%g$" % a1)
        cc = c[ids[a1]]
        ax2.plot([P.T_trans], [cc["meas"]["s_final"]["mean"]], "o", ms=5, color=col,
                 mfc="none", mew=1.4)
    ax2.plot([], [], "o", ms=5, mfc="none", mec="k", label="simulation at $T$")
    ax2.set_xlabel("rounds after the switch $t$")
    ax2.set_ylabel("skill $s_t$")
    ax2.set_title("(b) recovery transient from $s_{\\rm init}$ (P5a)")
    ax2.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    _save(fig, FIG_NAMES[0])


def fig2(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    xs = np.linspace(0.0, 1.0, 300)
    for e, col in ((0.02, "#2a8a3c"), (0.03, "#1f5fa8"), (0.04, "#e08a1e"), (0.05, "#8e44ad")):
        ax.plot(xs, [th.team_error(float(a), e, P.v0, P.v1, P.lam, P.d, P.gam) for a in xs],
                color=col, lw=1.8, label="$e=%g$" % e)
        ar = th.reversal_threshold(e, P.q0, P.v0, P.v1, P.lam, P.d, P.gam)
        if ar:
            ax.plot([ar], [P.q0], "*", ms=11, color=col, zorder=5)
    ax.axhline(P.q0, color="k", ls=":", lw=1.0, label="human alone $q_0$")
    for cid in ["p2_a000", "p2_a020", "p2_e030", "p2_a050", "p2_a052", "p2_a055",
                "p2_a060", "p2_a068"]:
        if cid not in c:
            continue
        cc = c[cid]
        ax.plot([cc["hyper"]["a"]], [cc["meas"]["team_error"]["mean"]], "o", ms=5,
                mfc="none", mec="#c0392b", mew=1.3,
                label="simulation ($e=0.03$)" if cid == "p2_a000" else None)
    ax.set_xlabel("AI reliance rate $a$")
    ax.set_ylabel("team error $E_T(a)$")
    ax.set_title("(a) reversal threshold $a_{\\rm rev}$ (P2)")
    ax.legend(fontsize=7.5, loc="lower right")
    ax2 = axes[1]
    es = np.linspace(0.012, 0.085, 300)
    ax2.plot(es, [th.team_error(P.a, float(e), P.v0, P.v1, P.lam, P.d, P.gam) for e in es],
             color="#1f5fa8", lw=2, label="$E_T$ at $a=0.40$")
    ax2.axhline(P.q0, color="k", ls=":", lw=1.0)
    el = th.e_low(P.q0, P.v0)
    eh = th.e_high(P.q0, P.v0, P.v1, P.lam, P.d)
    ax2.axvline(el, color="#2a8a3c", ls="--", lw=1.1, label="$e_{\\rm low}=%.4f$" % el)
    ax2.axvline(eh, color="#c0392b", ls="--", lw=1.1, label="$e_{\\rm high}=%.4f$" % eh)
    for cid in ["p2_e015", "p2_e020", "p2_e0225", "p2_e025", "p2_e030", "p2_e040",
                "p2_e050", "p2_e060", "p2_e070", "p2_e080"]:
        cc = c[cid]
        ax2.plot([cc["hyper"]["e"]], [cc["meas"]["team_error"]["mean"]], "o", ms=5,
                 mfc="none", mec="#e08a1e", mew=1.3,
                 label="simulation" if cid == "p2_e015" else None)
    ax2.set_xlabel("AI severe-error rate $e$")
    ax2.set_ylabel("team error")
    ax2.set_title("(b) the three reversal regimes in $e$")
    ax2.legend(fontsize=7.5, loc="upper left")
    fig.tight_layout()
    _save(fig, FIG_NAMES[1])


def fig3(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    fls = np.linspace(0.0, th.s_unassisted(P.lam, P.d) - 1e-3, 300)
    for a, col in ((0.40, "#1f5fa8"), (0.55, "#e08a1e"), (0.70, "#8e44ad")):
        ys = [th.blind_fraction(float(f), a, P.lam, P.d, P.gam) for f in fls]
        ax.plot(fls, ys, color=col, lw=1.8, label="$a=%g$" % a)
    for cid, cc in c.items():
        if cc["group"] == "P3a" and abs(cc["hyper"]["a"] - 0.40) < 1e-9:
            ax.plot([cc["hyper"]["s_floor"]], [cc["theory"]["r_min"]], "o", ms=5,
                    mfc="none", mec="#1f5fa8", mew=1.3)
    ax.plot([], [], "o", ms=5, mfc="none", mec="#1f5fa8", label="P3a conditions")
    ax.set_xlabel("skill floor $s_{\\min}$")
    ax.set_ylabel("minimum blind fraction $r_{\\min}$")
    ax.set_title("(a) blind practice for a skill floor (P3a)")
    ax.legend(fontsize=8, loc="upper left")
    ax2 = axes[1]
    rs = np.linspace(0.0, 0.85, 300)
    for k, col in ((1, "#8e44ad"), (2, "#1f5fa8"), (3, "#e08a1e"), (4, "#2a8a3c")):
        ax2.plot(rs, [th.reliance_ceiling(float(r), k, P.target, P.e, P.v0, P.v1,
                                          P.lam, P.d, P.gam) for r in rs],
                 color=col, lw=1.8, label="$k=%d$" % k)
    for cid, cc in c.items():
        if cc["group"] == "P5b":
            ax2.plot([cc["hyper"]["r"]], [cc["hyper"]["a_max"]], "o", ms=5, mfc="none",
                     mec="#c0392b", mew=1.3)
    ax2.plot([], [], "o", ms=5, mfc="none", mec="#c0392b", label="P5b conditions")
    ax2.axhline(1.0, color="gray", ls=":", lw=1.0)
    ax2.set_xlabel("blind fraction $r$")
    ax2.set_ylabel("safe reliance ceiling $a_{\\max}(r,k)$")
    ax2.set_title("(b) reliance ceiling for ceiling $\\tau$ (P5b)")
    ax2.legend(fontsize=7.5, loc="lower right")
    fig.tight_layout()
    _save(fig, FIG_NAMES[2])


def fig4(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    Bs = np.linspace(0.0, 12.0, 200)
    ax.plot(Bs, [th.tiered_allocate(float(b), P.H4, P.kappa)["residual"] for b in Bs],
            color="#1f5fa8", lw=2, label="tiered $R^{\\star}(B)$")
    ax.plot(Bs, [th.uniform_allocate(float(b), P.H4, P.kappa)["residual"] for b in Bs],
            color="#c0392b", lw=1.8, ls="--", label="uniform $R_{\\rm unif}(B)$")
    for cid in ["p4_B05", "p4_B1", "p4_B2", "p4_B4", "p4_B5", "p4_B6", "p4_B8", "p4_B12"]:
        cc = c[cid]
        ax.plot([cc["hyper"]["B"]], [cc["meas"]["harm"]["mean"]], "o", ms=5,
                mfc="none", mec="#1f5fa8", mew=1.4)
        ax.plot([cc["hyper"]["B"]], [cc["meas"]["harm_uniform"]["mean"]], "s", ms=4,
                mfc="none", mec="#c0392b", mew=1.2)
    ax.plot([], [], "o", ms=5, mfc="none", mec="#1f5fa8", label="tiered sim.")
    ax.plot([], [], "s", ms=4, mfc="none", mec="#c0392b", label="uniform sim.")
    ax.axvline(P.B, color="gray", ls=":", lw=1.0)
    ax.set_xlabel("review budget $B$")
    ax.set_ylabel("residual expected harm")
    ax.set_title("(a) residual harm across budgets (P4)")
    ax.legend(fontsize=7.5, loc="upper right")
    ax2 = axes[1]
    sol = th.tiered_allocate(P.B, P.H4, P.kappa)
    uni = th.uniform_allocate(P.B, P.H4, P.kappa)
    xs = np.arange(len(P.H4))
    ax2.bar(xs - 0.18, sol["x"], width=0.36, color="#1f5fa8", label="tiered $x^{\\star}$")
    ax2.bar(xs + 0.18, uni["x"], width=0.36, color="#c0392b", label="uniform $B/n$")
    ax2.set_xticks(xs)
    ax2.set_xticklabels(["tier 1 (ER/ICU)", "tier 2 (disaster)", "tier 3 (aviation)",
                         "tier 4 (finance)"])
    ax2.set_ylabel("review budget allocated")
    ax2.set_title("(b) allocation at $B=4$, $h=(100,60,30,10)$")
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

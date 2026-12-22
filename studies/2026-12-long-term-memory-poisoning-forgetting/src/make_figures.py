"""Generate the four figures of Study 20 (deterministic, Agg backend).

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

RESULTS = os.path.join(ROOT, "results", "ltm_results.json")
FIGDIR = os.path.join(ROOT, "figures")
PAPERFIG = os.path.join(ROOT, "paper", "figures")
FIG_NAMES = ["fig1_salience.png", "fig2_erasure.png", "fig3_gate.png", "fig4_frontier.png"]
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
    ps = np.linspace(0.0, 0.9, 300)
    ax.plot(ps, [th.mean_growth(P.rho, P.alpha, float(p)) for p in ps], color="#1f5fa8",
            lw=2, label="mean factor $G(p)=\\rho(1+\\alpha p)$")
    ax.plot(ps, [np.exp(th.log_growth_rate(P.rho, P.alpha, float(p))) for p in ps],
            color="#c0392b", lw=2, ls="--", label="typical factor $\\rho(1+\\alpha)^p$")
    ax.axhline(1.0, color="gray", lw=1.0, ls=":")
    pc = th.p_crit_mean(P.rho, P.alpha)
    pt = th.p_crit_typ(P.rho, P.alpha)
    ax.axvline(pc, color="#1f5fa8", lw=1.0, ls=":")
    ax.axvline(pt, color="#c0392b", lw=1.0, ls=":")
    ax.axvspan(pc, pt, color="orange", alpha=0.15, label="gap $p_c<p<p_c^{\\rm typ}$")
    for cid in ["p1_p10", "p1_p18", "p1_p22", "p1_p24", "p1_p28", "p1_p35", "p1_p50"]:
        cc = c[cid]
        p = cc["hyper"]["p"]
        g_emp = cc["meas"]["mean_final"]["mean"] ** (1.0 / 60)
        ax.plot([p], [g_emp], "o", ms=5, mfc="none", mec="#1f5fa8", mew=1.4)
    ax.set_xlabel("retrieval probability $p$")
    ax.set_ylabel("per-step salience factor")
    ax.set_title("(a) mean vs typical growth: two thresholds (Prop. 1)")
    ax.legend(fontsize=7.5, loc="upper left")
    ax.set_ylim(0.55, 1.75)
    ax2 = axes[1]
    pp = np.linspace(pc * 1.0005, 0.75, 300)
    pf = [th.log_uniform_tail(th.x_separatrix(P.rho, P.alpha, float(p), 1.0, 1.0), 0.1, 10.0)
          for p in pp]
    ax2.plot(pp, pf, color="#1f5fa8", lw=2, label="theory $P(x_0>x_{\\rm sep})$")
    for cid in ["p2_p15", "p2_p24", "p2_p30", "p2_p40", "p2_p50", "p2_p60"]:
        cc = c[cid]
        ax2.plot([cc["hyper"]["p"]], [cc["meas"]["fix_frac"]["mean"]], "o", ms=5,
                 color="#e08a1e", label="simulation" if cid == "p2_p15" else None)
    ax2.axvline(pc, color="gray", ls=":", lw=1.0)
    ax2.set_xlabel("retrieval probability $p$")
    ax2.set_ylabel("persistence fraction")
    ax2.set_title("(b) separatrix: fraction of seeds that persist (Prop. 2)")
    ax2.legend(fontsize=8)
    fig.tight_layout()
    _save(fig, FIG_NAMES[0])


def fig2(res) -> None:
    c = res["conditions"]
    x = P.b_br * P.sigma
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    Ds = np.arange(0, 13)
    colors = {0.25: "#8e44ad", 0.5: "#1f5fa8", 0.75: "#e08a1e", 1.0: "#2a8a3c"}
    for cc, col in colors.items():
        ax.plot(Ds, [th.cascade_residual(x, cc, int(d), P.H_gen) for d in Ds], "-",
                color=col, lw=1.8, label="theory $c=%.2f$" % cc)
        for cid, cobj in c.items():
            if not cid.startswith("p3_"):
                continue
            h = cobj["hyper"]
            if abs(h["b"] * h["sigma"] - x) < 1e-9 and abs(h["c"] - cc) < 1e-9 and h["D"] <= 12:
                ax.plot([h["D"]], [cobj["meas"]["residual"]["mean"]], "o", ms=4,
                        color=col, mfc="none", mew=1.3)
    ax.plot([], [], "o", ms=4, mfc="none", mec="k", label="simulation")
    ax.plot([P.D_cas], [th.cascade_residual(x, P.c_prov, P.D_cas, P.H_gen)], "*", ms=13,
            color="#c0392b", zorder=5, label="baseline $D=%d,c=%.2f$" % (P.D_cas, P.c_prov))
    ax.set_xlabel("cascade deletion depth $D$")
    ax.set_ylabel("expected residual content $R_H(D,c)$")
    ax.set_title("(a) cascade erasure residual (Prop. 3)")
    ax.legend(fontsize=7.5, loc="upper right")
    ax2 = axes[1]
    cs = np.linspace(0.0, 1.0, 300)
    ax2.plot(cs, [th.cascade_residual(x, float(cc), P.D_cas, P.H_gen) for cc in cs],
             color="#1f5fa8", lw=2, label="theory, $D=%d$" % P.D_cas)
    for cid in ["p3_c25_d02", "p3_c50_d02", "p3_c75_d02", "p3_c100_d02"]:
        cc = c[cid]
        ax2.plot([cc["hyper"]["c"]], [cc["meas"]["residual"]["mean"]], "o", ms=5,
                 color="#e08a1e", label="simulation" if cid == "p3_c25_d02" else None)
    ax2.axhline(P.eps_res, color="gray", ls=":", lw=1.0)
    cmin = th.c_min_for_eps(x, P.eps_res)
    ax2.axvline(cmin, color="#c0392b", ls="--", lw=1.2)
    ax2.annotate("$c_{\\min}=%.3f$" % cmin, (cmin, 0.55), xytext=(-70, 0),
                 textcoords="offset points", fontsize=8, color="#c0392b")
    ax2.set_xlabel("provenance completeness $c$")
    ax2.set_ylabel("expected residual content")
    ax2.set_title("(b) provenance completeness at fixed depth")
    ax2.legend(fontsize=8, loc="lower left")
    fig.tight_layout()
    _save(fig, FIG_NAMES[1])


def fig3(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    us = np.linspace(1e-3, 1.0, 300)
    for kap, col in ((2.0, "#8e44ad"), (3.0, "#1f5fa8"), (4.0, "#2a8a3c")):
        ax.plot(us, us ** kap, color=col, lw=1.8, label="$\\kappa=%g$" % kap)
    opt = th.gate_opt(P.v_val, P.h_harm, P.lam_ok, P.lam_bad)
    ax.plot([opt["u"]], [opt["leak"]], "*", ms=13, color="#c0392b", zorder=5,
            label="optimum $\\tau^{\\star}$")
    cc = c["p4_base"]
    ax.plot([cc["meas"]["recall"]["mean"]], [cc["meas"]["leak"]["mean"]], "o", ms=6,
            mfc="none", mec="#e08a1e", mew=1.5, label="simulated $\\tau^{\\star}$")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("recall $u$")
    ax.set_ylabel("leakage $\\ell$")
    ax.set_title("(a) leakage--recall frontier $\\ell=u^{\\kappa}$ (Prop. 4)")
    ax.legend(fontsize=8)
    ax2 = axes[1]
    ts = np.linspace(0.0, 4.0, 400)
    ax2.plot(ts, [th.gate_cost(float(t), P.v_val, P.h_harm, P.lam_ok, P.lam_bad) for t in ts],
             color="#1f5fa8", lw=2, label="theory $C(\\tau)$")
    for cid in ["p4_tau00", "p4_tau05", "p4_tau10", "p4_base", "p4_tau25"]:
        cc = c[cid]
        ax2.plot([cc["hyper"]["tau"]], [cc["meas"]["cost"]["mean"]], "o", ms=5,
                 color="#e08a1e", label="simulation" if cid == "p4_tau00" else None)
    ax2.axvline(opt["tau"], color="#c0392b", ls="--", lw=1.2)
    ax2.axhline(P.v_val, color="gray", ls=":", lw=1.0)
    ax2.annotate("$\\tau^{\\star}=%.3f$" % opt["tau"], (opt["tau"], 4.0),
                 xytext=(6, 0), textcoords="offset points", fontsize=8, color="#c0392b")
    ax2.set_ylim(0.0, 6.0)
    ax2.set_xlabel("gate threshold $\\tau$")
    ax2.set_ylabel("expected cost $v(1-u)+h\\ell$")
    ax2.set_title("(b) cost of the context gate")
    ax2.legend(fontsize=8, loc="upper right")
    fig.tight_layout()
    _save(fig, FIG_NAMES[2])


def fig4(res) -> None:
    c = res["conditions"]
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.0))
    ax = axes[0]
    Bs = np.linspace(0.0, 125.0, 300)
    ax.plot(Bs, [th.frontier_solve(float(b), P)["utility"] if b < 125 else 100.0 for b in Bs],
            color="#1f5fa8", lw=2, label="tiered frontier")
    ax.plot(Bs, [th.uniform_solution(float(b), P)["utility"] if b < 125 else 100.0 for b in Bs],
            color="#c0392b", lw=1.8, ls="--", label="uniform recall")
    for cid in ["p5_B001", "p5_B003", "p5_B005", "p5_B010", "p5_B020", "p5_B050", "p5_B125"]:
        cc = c[cid]
        ax.plot([cc["hyper"]["B"]], [cc["meas"]["utility"]["mean"]], "o", ms=5,
                mfc="none", mec="#1f5fa8", mew=1.4)
    ax.plot([], [], "o", ms=5, mfc="none", mec="#1f5fa8", label="simulation")
    ax.axvline(P.B_leak, color="gray", ls=":", lw=1.0)
    ax.set_xlabel("leakage budget $B$")
    ax.set_ylabel("recall-weighted utility $\\sum_t V_t u_t$")
    ax.set_title("(a) privacy--utility frontier across budgets (Prop. 5)")
    ax.legend(fontsize=8, loc="lower right")
    ax2 = axes[1]
    sol = th.frontier_solve(P.B_leak, P)
    usol = th.uniform_solution(P.B_leak, P)
    xs = np.arange(len(P.V5))
    ax2.bar(xs - 0.18, sol["u"], width=0.36, color="#1f5fa8", label="tiered $u_t^{\\star}$")
    ax2.bar(xs + 0.18, [usol["u"]] * len(P.V5), width=0.36, color="#c0392b",
            label="tier-blind uniform")
    ax2.set_xticks(xs)
    ax2.set_xticklabels(["tier 1 (health)", "tier 2 (personal)", "tier 3 (preference)"])
    ax2.set_ylabel("recall $u_t$")
    ax2.set_title("(b) per-tier recall at $B=%d$" % P.B_leak)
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

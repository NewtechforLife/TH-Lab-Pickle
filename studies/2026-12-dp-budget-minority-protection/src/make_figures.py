"""Generate the four figures of Study 27 into figures/ and paper/figures/."""

from __future__ import annotations

import json
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import theory as th            # noqa: E402

RESULTS = os.path.join(ROOT, "results", "dp_results.json")
FIGDIR = os.path.join(ROOT, "figures")
PAPERFIG = os.path.join(ROOT, "paper", "figures")
FIG_NAMES = ["fig1_budget.png", "fig2_equity.png", "fig3_ladder.png", "fig4_audit.png"]
P = th.P


def _res():
    with open(RESULTS, encoding="utf-8") as fh:
        return json.load(fh)


def fig1_markers(res) -> dict:
    """Coordinates of the capacity and optimum markers drawn in fig1(a).

    The capacity marker sits on the accumulated-loss curve at
    (n_max, eps(n_max)); the optimum marker sits at (n*, eps_used).  Audit M2:
    the capacity marker used to be drawn at the optimum's loss eps_used, which
    put it below the curve.  Tests pin these coordinates.
    """
    c = res["conditions"]["p1_base"]
    h, t = c["hyper"], c["theory"]
    eps_nmax = th.p1_eps_n(h["rho"], h["delta"], t["n_max"])
    return {"n_max": (t["n_max"], eps_nmax),
            "n_star": (t["n_star"], t["eps_used"]),
            "eps_tot": h["eps_tot"]}


def fig1(res) -> None:
    c = res["conditions"]["p1_base"]
    h, t = c["hyper"], c["theory"]
    rho, delta, eps_tot = h["rho"], h["delta"], h["eps_tot"]
    mk = fig1_markers(res)
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10.5, 4.0))
    n = np.linspace(1, 900, 600)
    eps = n * rho + 2.0 * np.sqrt(n * rho * math.log(1.0 / delta))
    ax.plot(n, eps, color="C0", label=r"$\varepsilon(n)$")
    ax.axhline(eps_tot, color="C3", ls="--", lw=1.0, label=r"budget $\varepsilon_{\rm tot}$")
    ax.axvline(t["n_max"], color="C2", ls=":", lw=1.2)
    ax.axvline(t["n_simple"], color="C4", ls=":", lw=1.2)
    ax.plot([mk["n_max"][0]], [mk["n_max"][1]], "o", color="C2")
    ax.annotate(r"$n_{\max}=%d$" % t["n_max"], xy=mk["n_max"],
                xytext=(t["n_max"] + 60, eps_tot * 0.62), fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.plot([mk["n_star"][0]], [mk["n_star"][1]], "o", color="C5", ms=5)
    ax.annotate(r"$n^{\star}=%d$" % t["n_star"], xy=mk["n_star"],
                xytext=(95, 0.55), fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.annotate(r"$n_{\rm simple}=%d$" % t["n_simple"], xy=(t["n_simple"], eps_tot),
                xytext=(t["n_simple"] + 75, eps_tot * 0.68), fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.set_xlabel("queries $n$")
    ax.set_ylabel(r"accumulated loss $\varepsilon(n)$")
    ax.set_xlim(0, 620)
    ax.set_ylim(0, 5.5)
    ax.legend(fontsize=8, loc="lower right")
    ax.set_title("(a) composition and depletion", fontsize=10)

    e = np.linspace(0.0, eps_tot, 600)
    W = h["u"] * (1.0 - np.exp(-h["alpha"] * e)) - h["w"] * (np.exp(e) - 1.0)
    bx.plot(e, W, color="C0")
    bx.axhline(0.0, color="0.6", lw=0.8)
    bx.axvline(t["eps_star"], color="C2", ls=":", lw=1.2)
    bx.plot([t["eps_star"]], [t["net_star"]], "o", color="C2")
    bx.annotate(r"$\varepsilon^{\star}=%.4f$" % t["eps_star"],
                xy=(t["eps_star"], t["net_star"]), xytext=(t["eps_star"] + 0.35, t["net_star"] - 2.0),
                fontsize=9, arrowprops=dict(arrowstyle="->", lw=0.8))
    bx.text(0.97, 0.92, r"cap $\varepsilon_{\rm tot}=%.1f$ (beyond $W=%.1f$)" % (eps_tot, th.p1_net(eps_tot, h["u"], h["alpha"], h["w"])),
            transform=bx.transAxes, ha="right", va="top", fontsize=8.5)
    bx.set_xlabel(r"budget spent $\varepsilon$")
    bx.set_ylabel(r"net welfare $W(\varepsilon)$")
    bx.set_ylim(-12, 4)
    bx.set_title("(b) utility--risk balance", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig1_budget.png"), dpi=150)
    fig.savefig(os.path.join(PAPERFIG, "fig1_budget.png"), dpi=150)
    plt.close(fig)


def fig2_panel_a(ax, res):
    """Draw fig2(a) (group errors and the minority ceiling) and return the legend.

    R2-N2: the legend sits BELOW the axes (outside the data area), so no curve,
    marker or annotation can fall under the legend box.  fig2_legend_clearance()
    measures the rendered legend box against the plotted points in display
    coordinates; a test requires zero curve points inside the legend box and
    the legend box outside the axes.
    """
    c = res["conditions"]["p2_base"]
    h, t = c["hyper"], c["theory"]
    N, pi = h["N"], h["pi"]
    NV, NM = pi * N, (1.0 - pi) * N
    et = np.linspace(0.4, 6.0, 400)
    r = (pi / (1.0 - pi)) ** (2.0 / 3.0)
    eV_common = et / 2.0
    eV_star = et / (1.0 + r)
    e_safe = math.log(h["Rstar"] * (NV - 1.0) / (1.0 - h["Rstar"]))
    eV_ad = np.minimum(e_safe, np.maximum(eV_star, 1.0 / (NV * h["tau"])))
    ax.semilogy(et, 1.0 / (NV * eV_common), color="C3", ls="--", label=r"minority, equal split")
    ax.semilogy(et, 1.0 / (NV * eV_ad), color="C0", label=r"minority, adaptive (ceiling)")
    ax.semilogy(et, 1.0 / (NM * (et - eV_ad)), color="C2", label=r"majority, adaptive")
    ax.axhline(h["tau"], color="0.5", lw=1.0, ls=":", label=r"accuracy floor $\tau$")
    ax.semilogy([t["eps_tot_crit"]], [1.0 / (NV * eV_star)[np.argmin(np.abs(et - t["eps_tot_crit"]))]],
                "o", color="C1")
    ax.annotate(r"$\varepsilon_{\rm tot}^{\rm crit}=%.4f$" % t["eps_tot_crit"],
                xy=(t["eps_tot_crit"], 1.0 / (NV * (t["eps_tot_crit"] / (1.0 + r)))),
                xytext=(t["eps_tot_crit"] + 0.5, 4e-4), fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.annotate("ceiling binds:\nmajority budget slope jumps", xy=(t["eps_tot_crit"], 2e-4),
                xytext=(2.35, 6e-5), fontsize=8,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    ax.set_xlabel(r"total budget $\varepsilon_{\rm tot}$")
    ax.set_ylabel("group mean absolute error")
    ax.set_ylim(1e-6, 3e-2)
    leg = ax.legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(0.5, -0.22),
                    ncol=2, framealpha=0.92)
    ax.set_title("(a) group errors and the minority ceiling", fontsize=10)
    return leg


FIG2_LEGEND_LOC = 'loc="upper center", bbox_to_anchor=(0.5, -0.22)'


def fig2_legend_clearance(res) -> dict:
    """Measure the fig2(a) legend box against the drawn curves and the axes box.

    Returns curve_points_inside_legend (plotted data vertices whose display
    position lies inside the legend window) and legend_inside_axes.  A legend
    placed under the axes gives 0 points inside and legend_inside_axes False.
    """
    fig, ax = plt.subplots(figsize=(5.6, 4.0))
    leg = fig2_panel_a(ax, res)
    fig.tight_layout()
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    lb = leg.get_window_extent(rend)
    ab = ax.get_window_extent(rend)
    inside = 0
    for line in ax.get_lines():
        xy = line.get_xydata()
        if len(xy) == 0:
            continue
        disp = ax.transData.transform(xy)
        inside += int(((disp[:, 0] >= lb.x0) & (disp[:, 0] <= lb.x1) &
                       (disp[:, 1] >= lb.y0) & (disp[:, 1] <= lb.y1)).sum())
    legend_inside_axes = not (lb.x1 < ab.x0 or lb.x0 > ab.x1 or
                              lb.y1 < ab.y0 or lb.y0 > ab.y1)
    plt.close(fig)
    return {"curve_points_inside_legend": inside,
            "legend_inside_axes": bool(legend_inside_axes),
            "legend_below_axes": bool(lb.y1 <= ab.y0)}


def fig2(res) -> None:
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10.5, 4.0))
    fig2_panel_a(ax, res)

    xs, ys = [], []
    for cid, cc in res["conditions"].items():
        if cc["group"] != "P2":
            continue
        tt, mm = cc["theory"], cc["meas"]
        for ref, obs in ((tt["err_common_M"], mm["common_mae_M"]["mean"]),
                         (tt["err_common_V"], mm["common_mae_V"]["mean"]),
                         (tt["errM_adapt"], mm["adap_mae_M"]["mean"]),
                         (tt["errV_adapt"], mm["adap_mae_V"]["mean"])):
            xs.append(ref)
            ys.append(obs)
    xs, ys = np.array(xs), np.array(ys)
    lim = [min(xs[xs > 0]) * 0.5, max(xs) * 2.0]
    bx.loglog(lim, lim, color="0.5", lw=0.8, ls="--")
    bx.loglog(xs, ys, "o", ms=3, alpha=0.7, color="C0")
    bx.set_xlabel("closed form")
    bx.set_ylabel("simulated mean")
    bx.set_title("(b) simulated against closed form (P2)", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig2_equity.png"), dpi=150)
    fig.savefig(os.path.join(PAPERFIG, "fig2_equity.png"), dpi=150)
    plt.close(fig)


def fig3(res) -> None:
    c = res["conditions"]["p3_base"]
    h, t = c["hyper"], c["theory"]
    L = h["L"]
    a = (0.0, h["a1"], h["a2"], h["a3"])
    s = (0.0, h["s1"], h["s2"], h["s3"])
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10.5, 4.0))
    rr = np.linspace(0.0, 1.0, 400)
    C = np.array([[a[i] + (1.0 - s[i]) * L * x for x in rr] for i in range(4)])
    labels = ["raw", "global DP", "group-adaptive DP", "gate"]
    for i in range(4):
        ax.plot(rr, C[i], color="C%d" % i, label=labels[i], lw=1.4)
    env = C.min(axis=0)
    ax.plot(rr, env, color="k", lw=2.2, alpha=0.45, label="envelope")
    for name, x in (("r01", t["r01"]), ("r12", t["r12"]), ("r23", t["r23"])):
        ax.axvline(x, color="0.6", ls=":", lw=0.8)
    ax.text(0.02, 0.96, r"$r_{01}=%.3f$, $r_{12}=%.3f$, $r_{23}=%.3f$"
            % (t["r01"], t["r12"], t["r23"]), transform=ax.transAxes, fontsize=8.5,
            va="top", bbox=dict(facecolor="white", edgecolor="none", alpha=0.85))
    ax.set_xlabel("exposure $r$")
    ax.set_ylabel("expected cost $C_i(r)$")
    ax.set_ylim(0, 90)
    ax.legend(fontsize=7.5, loc="lower right")
    ax.set_title("(a) protection ladder at baseline", fontsize=10)

    xs, ys = [], []
    for cid, cc in res["conditions"].items():
        if cc["group"] != "P3":
            continue
        xs.append(cc["theory"]["pop_cost"])
        ys.append(cc["meas"]["pop_cost"]["mean"])
    xs, ys = np.array(xs), np.array(ys)
    lo, hi = xs.min() * 0.95, xs.max() * 1.05
    bx.plot([lo, hi], [lo, hi], color="0.5", lw=0.8, ls="--")
    bx.plot(xs, ys, "o", ms=3.5, alpha=0.8, color="C0")
    bx.set_xlabel("closed form $C_{\\rm pop}$")
    bx.set_ylabel("simulated mean")
    bx.set_title("(b) simulated against closed form (P3)", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig3_ladder.png"), dpi=150)
    fig.savefig(os.path.join(PAPERFIG, "fig3_ladder.png"), dpi=150)
    plt.close(fig)


def fig4(res) -> None:
    c = res["conditions"]["p4_base"]
    h, t = c["hyper"], c["theory"]
    gamma, mu = h["gamma"], t["mu"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10.5, 4.0))
    xs = np.logspace(math.log10(100.0), math.log10(60000.0), 500)
    curve = np.maximum(0.0, np.log(xs / mu) / gamma)
    ax.plot(xs, curve, color="C0", lw=1.4, label=r"$\varepsilon=\frac{1}{\gamma}\ln(x/\mu)$")
    cols = ["C1", "C2", "C3", "C4", "C5"]
    offs = [(0.45, 0.35), (0.42, 0.55), (0.42, 0.35), (1.12, -0.55), (1.12, -0.30)]
    for i in range(5):
        ax.plot([t["x"][i]], [t["eps"][i]], "o", color=cols[i], ms=6)
        ax.annotate("class %d" % (i + 1), xy=(t["x"][i], t["eps"][i]),
                    xytext=(t["x"][i] * offs[i][0], t["eps"][i] + offs[i][1]),
                    fontsize=8, color=cols[i])
    ax.axhline(h["cap"][4], color="0.5", ls=":", lw=1.0)
    ax.text(150, h["cap"][4] + 0.12, r"class-5 ceiling $\bar c_5=%.1f$" % h["cap"][4], fontsize=8)
    ax.axvline(mu, color="C3", ls="--", lw=1.0)
    ax.text(mu * 1.12, 5.4, r"$\mu=%.2f$" % mu, fontsize=8.5, color="C3")
    ax.set_xscale("log")
    ax.set_xlabel(r"index $x_i=\gamma H_i$")
    ax.set_ylabel(r"budget $\varepsilon_i^{\star}$")
    ax.set_ylim(0, 6.2)
    ax.set_title("(a) capped KKT water-filling", fontsize=10)

    p5 = res["conditions"]["p5_base"]
    h5, t5 = p5["hyper"], p5["theory"]
    f = np.logspace(-2, 1.3, 500)
    for delta, col in ((h5["delta"], "C0"), (0.25, "C2")):
        J = h5["k"] * f + (1.0 - h5["p"]) * f * delta * h5["W"] + h5["p"] * h5["ell"] / f
        fs = th.p5_f_star(h5["p"], h5["ell"], h5["k"], h5["W"], delta)
        bx.plot(f, J, color=col, label=r"$J(f)$, $\delta=%.2f$" % delta)
        bx.plot([fs], [th.p5_cost_freq(fs, h5["p"], h5["ell"], h5["k"], h5["W"], delta)],
                "o", color=col, ms=5)
    bx.axhline(h5["p"] * h5["L"], color="C3", ls="--", lw=1.0, label=r"no-audit cost $pL$")
    bx.annotate(r"$f^{\star}=%.3f$" % t5["f_star"], xy=(t5["f_star"], t5["J_min"]),
                xytext=(t5["f_star"] * 1.5, t5["J_min"] * 0.66), fontsize=9,
                arrowprops=dict(arrowstyle="->", lw=0.8))
    bx.set_xscale("log")
    bx.set_yscale("log")
    bx.set_xlim(0.02, 15)
    bx.set_ylim(3.0, 400)
    bx.set_xlabel("audit frequency $f$")
    bx.set_ylabel("per-period cost")
    bx.legend(fontsize=7.5, loc="lower left")
    bx.text(0.02, 0.96, r"$\delta_{\max}=%.3f$, $\delta_{\rm sw}=%.3f$"
            % (t5["delta_max"], t5["delta_sw"]), transform=bx.transAxes, fontsize=8.5,
            va="top", bbox=dict(facecolor="white", edgecolor="none", alpha=0.85))
    bx.set_title("(b) audit cost against frequency", fontsize=10)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGDIR, "fig4_audit.png"), dpi=150)
    fig.savefig(os.path.join(PAPERFIG, "fig4_audit.png"), dpi=150)
    plt.close(fig)


def main() -> None:
    os.makedirs(FIGDIR, exist_ok=True)
    os.makedirs(PAPERFIG, exist_ok=True)
    res = _res()
    fig1(res)
    fig2(res)
    fig3(res)
    fig4(res)
    print("wrote %d figures" % len(FIG_NAMES))


if __name__ == "__main__":
    main()

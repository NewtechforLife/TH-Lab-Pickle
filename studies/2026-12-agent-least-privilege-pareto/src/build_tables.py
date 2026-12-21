"""Generate paper/macros.tex, paper/tables/*.tex and results/macro_claims.json from
results/lpp_results.json and results/theory_verification.json (Study 19).

Every number printed in the manuscript is a macro emitted here; every generated table
is a complete LaTeX float whose column specification is checked against its rows.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from typing import Dict, List, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import theory as th            # noqa: E402

RESULTS = os.path.join(ROOT, "results", "lpp_results.json")
VERIF = os.path.join(ROOT, "results", "theory_verification.json")
BIBV = os.path.join(ROOT, "results", "bib_verification.json")
CLAIMS = os.path.join(ROOT, "results", "macro_claims.json")
PAPER = os.path.join(ROOT, "paper")
TABDIR = os.path.join(PAPER, "tables")
MACROS = os.path.join(PAPER, "macros.tex")

P = th.P
FIG_NAMES = ["fig1_frontier.png", "fig2_jit.png", "fig3_branch.png", "fig4_kkt.png"]

_macros: Dict[str, str] = {}
_claims: List[List[str]] = []


def fmt_val(v, fmt: str) -> str:
    if fmt == "f0":
        return "%d" % int(round(v))
    if fmt == "f1":
        return "%.1f" % v
    if fmt == "f2":
        return "%.2f" % v
    if fmt == "f3":
        return "%.3f" % v
    if fmt == "f4":
        return "%.4f" % v
    if fmt == "f5":
        return "%.5f" % v
    if fmt == "g2":
        return "%.2g" % v
    if fmt == "g3":
        return "%.3g" % v
    if fmt == "raw":
        return str(v)
    raise ValueError(fmt)


def add(name: str, value, fmt: str, spec: str) -> None:
    if not name.isalpha():
        raise ValueError("macro name must be letters only: %s" % name)
    _macros[name] = fmt_val(value, fmt)
    _claims.append([name, spec, fmt])


# ---------------------------------------------------------------------------
# spec resolution
# ---------------------------------------------------------------------------
def cond_val(res: Dict, cid: str, field: str, stat: str = "mean"):
    c = res["conditions"][cid]
    if stat == "theory":
        return c["theory"][field]
    return c["meas"][field][stat]


def resolve_key(res: Dict, verif: Dict, bib: Dict, spec: str):
    if spec.startswith("param:"):
        nm = spec.split(":", 1)[1]
        if "." in nm:
            base, idx = nm.split(".")
            return getattr(P, base)[int(idx)]
        return getattr(P, nm)
    if spec.startswith("cond:"):
        _, cid, field, stat = spec.split(":")
        return cond_val(res, cid, field, stat)
    if spec.startswith("verif:"):
        key = spec.split(":", 1)[1]
        if key == "n_checks":
            return verif["n_checks"]
        if key == "n_groups":
            return len(verif["groups"])
        if key == "n_fail":
            return verif["n_fail"]
        if key == "worst_residual":
            return verif["worst_residual"]
        grp, _, field = key.partition(".")
        return verif["groups"][grp][field]
    if spec.startswith("bib:"):
        return bib[spec.split(":", 1)[1]]
    if spec.startswith("derived:"):
        return derived(res, verif, bib)[spec.split(":", 1)[1]]
    raise ValueError(spec)


# ---------------------------------------------------------------------------
# derived quantities
# ---------------------------------------------------------------------------
def _dev(res: Dict, cid: str, field: str) -> float:
    c = res["conditions"][cid]
    t = c["theory"].get(field)
    if t is None:
        return 0.0
    return float(c["meas"][field]["mean"]) - float(t)


def _z(res: Dict, cid: str, field: str) -> float:
    c = res["conditions"][cid]
    t = c["theory"].get(field)
    if t is None:
        return 0.0
    arr = c["meas"][field]["seed"]
    n = len(arr)
    m = sum(arr) / n
    var = sum((x - m) ** 2 for x in arr) / max(1, n - 1)
    se = math.sqrt(var / n)
    if se <= 0:
        return 0.0
    return (m - float(t)) / se


def derived(res: Dict, verif: Dict, bib: Dict) -> Dict:
    d: Dict[str, float] = {}
    conds = res["conditions"]
    # ---- Part 1
    d["H1"], d["H2"], d["H3"] = th.tier_harm(P.U, P.kappa)
    d["KappaBar"] = th.kappa_bar(P)
    d["HTot"] = th.harm_tot(P)
    d["UTot"] = th.util_tot(P)
    d["UStar"] = th.frontier_utility(P.B_base, P)
    d["BlanketBase"] = th.blanket_utility(P.B_base, P)
    d["GainBase"] = th.tiered_gain(P.B_base, P)
    d["RatioBase"] = d["UStar"] / d["BlanketBase"]
    d["LamBase"] = 1.0 / P.kappa[1]
    mr, mrh, mru = th.max_vertex_ratio(P)
    d["MaxRatio"], d["MaxRatioH"], d["MaxRatioU"] = mr, mrh, mru
    # simulation deviations
    p1_dev = []
    for cid in conds:
        if cid.startswith("p1_"):
            p1_dev.append(abs(_dev(res, cid, "utility")))
            p1_dev.append(abs(_dev(res, cid, "harm")))
    d["PoneMaxDev"] = max(p1_dev)
    # ---- Part 2
    d["JitStatic"] = th.jit_cost_L(0, P)
    d["JitLone"] = th.jit_cost_L(1, P)
    d["JitLOpt"], d["JitCopt"] = th.jit_int_optimum(P)
    d["JitYstar"] = th.jit_y_star(P)
    d["JitLcont"] = th.jit_L_cont(P)
    d["JitHarmOpt"] = th.jit_harm(int(d["JitLOpt"]), P)
    d["JitApprRate"] = th.jit_r(int(d["JitLOpt"]), P.p_use)
    d["JitApprLin"] = P.c_a * d["JitApprRate"]
    d["JitFatigue"] = P.c_f * d["JitApprRate"] ** 2
    d["JitSave"] = d["JitStatic"] - d["JitCopt"]
    d["JitSavePct"] = 100.0 * d["JitSave"] / d["JitStatic"]
    d["JitHarmRedPct"] = 100.0 * (1.0 - d["JitHarmOpt"] / d["JitStatic"])
    d["JitThrPerUse"] = th.jit_threshold_lam_a_peruse(P)
    d["JitThrAny"] = th.jit_threshold_lam_a_any(P)
    # upper limit of the interior-optimum window: lambda_a^any + 2 c_f p^2 / (h (1-alpha) q)
    d["JitThrInterior"] = (th.jit_threshold_lam_a_any(P)
                            + 2.0 * P.c_f * P.p_use ** 2
                            / (P.h * (1.0 - P.alpha) * (1.0 - P.p_use)))
    p2 = [cid for cid in conds if cid.startswith("p2_")]
    d["PtwoMaxDev"] = max(abs(_dev(res, cid, f)) for cid in p2
                          for f in ("harm_rate", "approval_rate", "cost"))
    d["PtwoMaxDevCost"] = max(abs(_dev(res, cid, "cost")) for cid in p2)
    # ---- Part 3
    d["Rbase"] = th.R0(P)
    d["Gcrit"] = th.g_crit(P.b, P.tau, P.s_base, P.d_gate)
    d["Scrit"] = th.s_crit(P.b, P.tau, P.g_base, P.d_gate)
    d["ExtBase"] = th.extinction(d["Rbase"])
    d["OutBase"] = th.outbreak_prob(d["Rbase"])
    d["Rsub"] = th.repro(P.b, P.tau, 0.1, 0.7, P.d_gate)
    d["EtotalSub"] = th.expected_total(d["Rsub"])
    p3 = [cid for cid in conds if cid.startswith("p3_")]
    d["PthreeMaxOutDev"] = max(abs(conds[cid]["meas"]["outbreak_frac"]["mean"]
                                   - conds[cid]["theory"]["outbreak_prob"]) for cid in p3
                               if conds[cid]["theory"]["supercritical"])
    d["PthreeMaxTotDev"] = max(abs(conds[cid]["meas"]["mean_total"]["mean"]
                                   - conds[cid]["theory"]["mean_total"]) for cid in p3
                               if conds[cid]["theory"]["mean_total"] is not None)
    d["Nsuper"] = sum(1 for cid in p3 if conds[cid]["theory"]["supercritical"])
    d["Nsub"] = len(p3) - d["Nsuper"]
    # ---- Part 4
    sol = th.kkt_solve(P.A_base, P)
    d["KktMu"] = sol["mu"]
    d["KktLamOne"], d["KktLamTwo"], d["KktLamThree"] = sol["lam"]
    d["KktRes"] = sol["residual"]
    d["UniRes"] = th.residual_harm(th.uniform_allocation(P.A_base, len(P.H4)), P)
    d["KktGain"] = d["UniRes"] - d["KktRes"]
    d["NoGate"] = sum(P.H4)
    a = [h * P.d0 / f for h, f in zip(P.H4, P.f4)]
    d["AactivateThree"] = sum(P.lam0 * (math.sqrt(a[t] / a[2]) - 1.0) for t in (0, 1))
    sol5 = th.kkt_solve(5.0, P)
    d["KktResAfive"] = sol5["residual"]
    d["UniResAfive"] = th.residual_harm(th.uniform_allocation(5.0, len(P.H4)), P)
    d["KktLamZeroAfive"] = sol5["lam"][2]
    p4 = [cid for cid in conds if cid.startswith("p4_")]
    d["PfourMaxDev"] = max(abs(_dev(res, cid, "residual")) for cid in p4)
    # ---- counts and hashes
    d["NCond"] = len(conds)
    d["NSeeds"] = res["meta"]["n_seeds"]
    k = res["meta"]["constants"]
    d["Mtasks"] = "{:,}".format(k["M_TASKS"])
    d["Tsteps"] = "{:,}".format(k["T_STEPS"])
    d["Rreps"] = str(k["R_REPS"])
    d["Gencap"] = str(k["GEN_CAP"])
    d["Totalcap"] = "{:,}".format(k["TOTAL_CAP"])
    d["Sessions"] = "{:,}".format(k["SESSIONS"])
    d["Bboot"] = "{:,}".format(k["B_BOOT"])
    d["NcondPone"] = sum(1 for c in conds if c.startswith("p1_"))
    d["NcondPtwo"] = sum(1 for c in conds if c.startswith("p2_"))
    d["NcondPthree"] = sum(1 for c in conds if c.startswith("p3_"))
    d["NcondPfour"] = sum(1 for c in conds if c.startswith("p4_"))
    sha = hashlib.sha256(open(RESULTS, "rb").read()).hexdigest()
    d["ResSha"] = sha[:8]
    d["VerifChecks"] = verif["n_checks"]
    d["VerifGroups"] = len(verif["groups"])
    d["VerifWorst"] = verif["worst_residual"]
    d["NBib"] = bib["n_entries"]
    d["NBibArxiv"] = bib["n_arxiv"]
    d["NBibDoi"] = bib["n_doi"]
    d["NBibMatched"] = bib["n_matched"]
    d["NBibCited"] = bib["n_cited"]
    import re as _re
    tdir = os.path.join(ROOT, "tests")
    nt = 0
    if os.path.isdir(tdir):
        for fn in sorted(os.listdir(tdir)):
            if fn.startswith("test_") and fn.endswith(".py"):
                src = open(os.path.join(tdir, fn), encoding="utf-8").read()
                nt += len(_re.findall(r"^def (test_\w+)", src, _re.M))
    d["NTests"] = nt
    return d


# ---------------------------------------------------------------------------
# macro table
# ---------------------------------------------------------------------------
def build_macros(res: Dict, verif: Dict, bib: Dict) -> None:
    _macros.clear()
    _claims.clear()
    # Part 1 parameters
    for i, (u, k) in enumerate(zip(P.U, P.kappa)):
        nm = ("One", "Two", "Three")[i]
        add("LppU" + nm, u, "f0", "param:U.%d" % i)
        add("LppK" + nm, k, "f2", "param:kappa.%d" % i)
    add("LppHOne", P.U[0] * P.kappa[0], "f0", "derived:H1")
    add("LppHTwo", P.U[1] * P.kappa[1], "f0", "derived:H2")
    add("LppHThree", P.U[2] * P.kappa[2], "f0", "derived:H3")
    add("LppKappaBar", th.kappa_bar(P), "f2", "derived:KappaBar")
    add("LppHTot", th.harm_tot(P), "f0", "derived:HTot")
    add("LppUTot", th.util_tot(P), "f0", "derived:UTot")
    add("LppBBase", P.B_base, "f0", "param:B_base")
    add("LppUStar", th.frontier_utility(P.B_base, P), "f2", "derived:UStar")
    add("LppBlanketBase", th.blanket_utility(P.B_base, P), "f2", "derived:BlanketBase")
    add("LppGainBase", th.tiered_gain(P.B_base, P), "f2", "derived:GainBase")
    add("LppRatioBase", th.frontier_utility(P.B_base, P) / th.blanket_utility(P.B_base, P),
        "f2", "derived:RatioBase")
    add("LppLamBase", 1.0 / P.kappa[1], "f2", "derived:LamBase")
    mr, mrh, mru = th.max_vertex_ratio(P)
    add("LppMaxRatio", mr, "f1", "derived:MaxRatio")
    add("LppMaxRatioH", mrh, "f0", "derived:MaxRatioH")
    add("LppMaxRatioU", mru, "f0", "derived:MaxRatioU")
    add("LppEta", P.eta, "f1", "param:eta")
    add("LppPoneDev", derived(res, verif, bib)["PoneMaxDev"], "g3", "derived:PoneMaxDev")
    # Part 2
    add("LppPUse", P.p_use, "f2", "param:p_use")
    add("LppLamA", P.lam_a, "f3", "param:lam_a")
    add("LppH", P.h, "f0", "param:h")
    add("LppAlpha", P.alpha, "f2", "param:alpha")
    add("LppCA", P.c_a, "f1", "param:c_a")
    add("LppCF", P.c_f, "f0", "param:c_f")
    add("LppJitStatic", th.jit_cost_L(0, P), "f3", "derived:JitStatic")
    add("LppJitLone", th.jit_cost_L(1, P), "f3", "derived:JitLone")
    Lopt, Copt = th.jit_int_optimum(P)
    add("LppJitLOpt", Lopt, "f0", "derived:JitLOpt")
    add("LppJitCopt", Copt, "f4", "derived:JitCopt")
    add("LppJitYstar", th.jit_y_star(P), "f3", "derived:JitYstar")
    add("LppJitLcont", th.jit_L_cont(P), "f3", "derived:JitLcont")
    add("LppJitHarmOpt", th.jit_harm(Lopt, P), "f4", "derived:JitHarmOpt")
    add("LppJitApprRate", th.jit_r(Lopt, P.p_use), "f4", "derived:JitApprRate")
    add("LppJitApprLin", P.c_a * th.jit_r(Lopt, P.p_use), "f4", "derived:JitApprLin")
    add("LppJitFatigue", P.c_f * th.jit_r(Lopt, P.p_use) ** 2, "f4", "derived:JitFatigue")
    add("LppJitSave", th.jit_cost_L(0, P) - Copt, "f4", "derived:JitSave")
    add("LppJitSavePct", 100.0 * (th.jit_cost_L(0, P) - Copt) / th.jit_cost_L(0, P),
        "f1", "derived:JitSavePct")
    add("LppJitHarmRedPct", 100.0 * (1.0 - th.jit_harm(Lopt, P) / th.jit_cost_L(0, P)),
        "f1", "derived:JitHarmRedPct")
    add("LppJitThrPerUse", th.jit_threshold_lam_a_peruse(P), "f5", "derived:JitThrPerUse")
    add("LppJitThrAny", th.jit_threshold_lam_a_any(P), "f5", "derived:JitThrAny")
    add("LppJitThrInterior", derived(res, verif, bib)["JitThrInterior"], "f5",
        "derived:JitThrInterior")
    add("LppPtwoDev", max(abs(derived(res, verif, bib)["PtwoMaxDev"]), 0.0), "g3",
        "derived:PtwoMaxDev")
    # Part 3
    add("LppB", P.b, "f0", "param:b")
    add("LppTau", P.tau, "f1", "param:tau")
    add("LppDgate", P.d_gate, "f1", "param:d_gate")
    add("LppSbase", P.s_base, "f2", "param:s_base")
    add("LppGbase", P.g_base, "f2", "param:g_base")
    add("LppRbase", th.R0(P), "f3", "derived:Rbase")
    add("LppGcrit", th.g_crit(P.b, P.tau, P.s_base, P.d_gate), "f4", "derived:Gcrit")
    add("LppScrit", th.s_crit(P.b, P.tau, P.g_base, P.d_gate), "f4", "derived:Scrit")
    add("LppExtBase", th.extinction(th.R0(P)), "f4", "derived:ExtBase")
    add("LppOutBase", th.outbreak_prob(th.R0(P)), "f4", "derived:OutBase")
    add("LppRsub", th.repro(P.b, P.tau, 0.1, 0.7, P.d_gate), "f3", "derived:Rsub")
    add("LppEtotalSub", th.expected_total(th.repro(P.b, P.tau, 0.1, 0.7, P.d_gate)), "f2",
        "derived:EtotalSub")
    add("LppPthreeOutDev", derived(res, verif, bib)["PthreeMaxOutDev"], "g3",
        "derived:PthreeMaxOutDev")
    add("LppPthreeTotDev", derived(res, verif, bib)["PthreeMaxTotDev"], "g3",
        "derived:PthreeMaxTotDev")
    add("LppNsuper", derived(res, verif, bib)["Nsuper"], "f0", "derived:Nsuper")
    add("LppNsub", derived(res, verif, bib)["Nsub"], "f0", "derived:Nsub")
    # Part 4
    add("LppHfourOne", P.H4[0], "f0", "param:H4.0")
    add("LppHfourTwo", P.H4[1], "f0", "param:H4.1")
    add("LppHfourThree", P.H4[2], "f0", "param:H4.2")
    add("LppFfourOne", P.f4[0], "f0", "param:f4.0")
    add("LppFfourTwo", P.f4[1], "f0", "param:f4.1")
    add("LppFfourThree", P.f4[2], "f0", "param:f4.2")
    add("LppDzero", P.d0, "f1", "param:d0")
    add("LppLamZero", P.lam0, "f0", "param:lam0")
    add("LppAbase", P.A_base, "f0", "param:A_base")
    sol = th.kkt_solve(P.A_base, P)
    add("LppKktMu", sol["mu"], "f4", "derived:KktMu")
    add("LppKktLamOne", sol["lam"][0], "f2", "derived:KktLamOne")
    add("LppKktLamTwo", sol["lam"][1], "f2", "derived:KktLamTwo")
    add("LppKktLamThree", sol["lam"][2], "f2", "derived:KktLamThree")
    add("LppKktRes", sol["residual"], "f4", "derived:KktRes")
    add("LppUniRes", th.residual_harm(th.uniform_allocation(P.A_base, len(P.H4)), P), "f4",
        "derived:UniRes")
    add("LppKktGain", derived(res, verif, bib)["KktGain"], "f4", "derived:KktGain")
    add("LppNoGate", float(sum(P.H4)), "f0", "derived:NoGate")
    add("LppAactivateThree", derived(res, verif, bib)["AactivateThree"], "f2",
        "derived:AactivateThree")
    add("LppKktResAfive", derived(res, verif, bib)["KktResAfive"], "f4", "derived:KktResAfive")
    add("LppUniResAfive", derived(res, verif, bib)["UniResAfive"], "f4", "derived:UniResAfive")
    add("LppKktLamZeroAfive", derived(res, verif, bib)["KktLamZeroAfive"], "f2",
        "derived:KktLamZeroAfive")
    add("LppPfourDev", derived(res, verif, bib)["PfourMaxDev"], "g3", "derived:PfourMaxDev")
    # counts, verification, bibliography, hash
    dd = derived(res, verif, bib)
    add("LppNCond", dd["NCond"], "f0", "derived:NCond")
    add("LppNSeeds", dd["NSeeds"], "f0", "derived:NSeeds")
    add("LppMtasks", dd["Mtasks"], "raw", "derived:Mtasks")
    add("LppTsteps", dd["Tsteps"], "raw", "derived:Tsteps")
    add("LppRreps", dd["Rreps"], "raw", "derived:Rreps")
    add("LppGencap", dd["Gencap"], "raw", "derived:Gencap")
    add("LppTotalcap", dd["Totalcap"], "raw", "derived:Totalcap")
    add("LppSessions", dd["Sessions"], "raw", "derived:Sessions")
    add("LppBboot", dd["Bboot"], "raw", "derived:Bboot")
    add("LppNcondPone", dd["NcondPone"], "f0", "derived:NcondPone")
    add("LppNcondPtwo", dd["NcondPtwo"], "f0", "derived:NcondPtwo")
    add("LppNcondPthree", dd["NcondPthree"], "f0", "derived:NcondPthree")
    add("LppNcondPfour", dd["NcondPfour"], "f0", "derived:NcondPfour")
    add("LppResSha", dd["ResSha"], "raw", "derived:ResSha")
    add("LppVerifChecks", verif["n_checks"], "f0", "verif:n_checks")
    add("LppVerifGroups", len(verif["groups"]), "f0", "verif:n_groups")
    add("LppVerifFail", verif["n_fail"], "f0", "verif:n_fail")
    add("LppVerifWorst", verif["worst_residual"], "g2", "verif:worst_residual")
    add("LppNBib", bib["n_entries"], "f0", "bib:n_entries")
    add("LppNBibArxiv", bib["n_arxiv"], "f0", "bib:n_arxiv")
    add("LppNBibDoi", bib["n_doi"], "f0", "bib:n_doi")
    add("LppNBibMatched", bib["n_matched"], "f0", "bib:n_matched")
    add("LppNBibCited", bib["n_cited"], "f0", "bib:n_cited")
    add("LppNTests", dd["NTests"], "f0", "derived:NTests")


# ---------------------------------------------------------------------------
# tables
# ---------------------------------------------------------------------------
def _table(caption: str, label: str, colspec: str, header: List[str],
           rows: List[List[str]], size: str = "\\small", note: str | None = None) -> str:
    ncol = len([c for c in colspec if c in "lrcp"])
    if len(header) != ncol:
        raise ValueError("table %s: header %d cols vs spec %d" % (label, len(header), ncol))
    for r in rows:
        if len(r) != ncol:
            raise ValueError("table %s: row has %d cells vs spec %d: %r" % (label, len(r), ncol, r))
    lines = ["\\begin{table}[htbp]", "\\centering", size,
             "\\caption{%s}\\label{%s}" % (caption, label),
             "\\begin{tabular}{%s}" % colspec, "\\toprule",
             " & ".join(header) + " \\\\", "\\midrule"]
    for r in rows:
        lines.append(" & ".join(r) + " \\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    if note:
        lines.append("\\par\\smallskip\\footnotesize %s" % note)
    lines.append("\\end{table}")
    return "\n".join(lines) + "\n"


def build_tables(res: Dict, verif: Dict, bib: Dict) -> List[str]:
    os.makedirs(TABDIR, exist_ok=True)
    dd = derived(res, verif, bib)
    conds = res["conditions"]
    names: List[str] = []

    # 1. parameters
    rows = [
        ["Tier 1 (read)", "$U_1=\\LppUOne$", "$\\kappa_1=\\LppKOne$", "$H_1=\\LppHOne$"],
        ["Tier 2 (write)", "$U_2=\\LppUTwo$", "$\\kappa_2=\\LppKTwo$", "$H_2=\\LppHTwo$"],
        ["Tier 3 (act)", "$U_3=\\LppUThree$", "$\\kappa_3=\\LppKThree$", "$H_3=\\LppHThree$"],
        ["Harm budget", "$B=\\LppBBase$", "$\\bar\\kappa=\\LppKappaBar$", ""],
        ["JIT lease", "$p=\\LppPUse$", "$\\lambda_a=\\LppLamA$", "$h=\\LppH$"],
        ["JIT costs", "$\\alpha=\\LppAlpha$", "$c_a=\\LppCA$", "$c_f=\\LppCF$"],
        ["Chain", "$b=\\LppB$", "$\\tau=\\LppTau$", "$d=\\LppDgate$"],
        ["Chain baseline", "$s=\\LppSbase$", "$g=\\LppGbase$", ""],
        ["Gates", "$H=(\\LppHfourOne,\\LppHfourTwo,\\LppHfourThree)$",
         "$f=(\\LppFfourOne,\\LppFfourTwo,\\LppFfourThree)$", "$d_0=\\LppDzero$"],
        ["Gate budget", "$\\lambda_0=\\LppLamZero$", "$A=\\LppAbase$", ""],
    ]
    names.append("tab_params.tex")
    open(os.path.join(TABDIR, "tab_params.tex"), "w").write(_table(
        "Baseline parameters of the four models (Study 19).", "tab:params", "lccc",
        ["Block", "Parameter", "Value", "Derived"], rows))

    # 2. frontier vertices and baseline
    verts = th.frontier_vertices(P)
    rows = [["$V_0$", "0", "0", "--"],
            ["$V_1$", "\\LppHOne", "\\LppUOne", "$1/\\kappa_1$"],
            ["$V_2$", "\\LppHOne+\\LppHTwo", "$\\LppUOne+\\LppUTwo$", "$1/\\kappa_2$"],
            ["$V_3$", "\\LppHTot", "\\LppUTot", "$1/\\kappa_3$"]]
    rows.append(["$B=\\LppBBase$ tiered", "\\LppBBase", "\\LppUStar", "$1/\\kappa_2=\\LppLamBase$"])
    rows.append(["$B=\\LppBBase$ blanket", "\\LppBBase", "\\LppBlanketBase", "$1/\\bar\\kappa$"])
    names.append("tab_p1_frontier.tex")
    open(os.path.join(TABDIR, "tab_p1_frontier.tex"), "w").write(_table(
        "Pareto frontier of static tiered permissions: vertices (harm $H$, utility $U$) in "
        "increasing-$\\kappa$ order and the baseline budget $B=\\LppBBase$. "
        "Tiered utility $\\LppUStar$ against blanket $\\LppBlanketBase$ "
        "(ratio $\\LppRatioBase$, gain $\\LppGainBase$).",
        "tab:p1frontier", "lccc", ["Vertex / policy", "Harm", "Utility", "Slope $dU/dB$"], rows))

    # 3. part 1 simulation
    rows = []
    for cid in [c for c in conds if c.startswith("p1_")]:
        c = conds[cid]
        x = c["hyper"]["x"]
        rows.append([cid.replace("_", "\\_"),
                     "(%.2f, %.2f, %.2f)" % tuple(x), c["hyper"]["mode"],
                     "%.2f" % c["theory"]["harm"], "%.3f" % c["meas"]["harm"]["mean"],
                     "%.2f" % c["theory"]["utility"], "%.3f" % c["meas"]["utility"]["mean"]])
    names.append("tab_p1_sim.tex")
    open(os.path.join(TABDIR, "tab_p1_sim.tex"), "w").write(_table(
        "Part 1 task-stream simulation (30 seeds, 200\\,000 tasks per seed): measured "
        "harm and utility per 100 tasks against the closed form (maximum absolute deviation "
        "$\\LppPoneDev$).", "tab:p1sim", "lcccccc",
        ["Condition", "$x$", "Mode", "Harm th.", "Harm sim.", "Util.\\ th.", "Util.\\ sim."],
        rows))

    # 4. part 2 lease table
    rows = []
    for cid in ["p2_static", "p2_L1", "p2_L2", "p2_L3", "p2_L4", "p2_L5", "p2_L6", "p2_L8", "p2_L12"]:
        c = conds[cid]
        L = c["hyper"]["L"]
        Lab = "$\\infty$" if L == 0 else str(L)
        xth = 1.0 if L == 0 else th.jit_x(L, P.p_use)
        rows.append([Lab, "%.4f" % xth, "%.4f" % c["theory"]["approval_rate"],
                     "%.4f" % c["theory"]["cost"], "%.4f" % c["meas"]["cost"]["mean"],
                     "%.4f" % c["meas"]["harm_rate"]["mean"]])
    names.append("tab_p2_lease.tex")
    open(os.path.join(TABDIR, "tab_p2_lease.tex"), "w").write(_table(
        "Part 2 just-in-time lease: active fraction $x(L)$, approval rate, closed-form cost "
        "$C(L)$ and simulated cost (30 seeds, 100\\,000 steps per seed) for lease length $L$ "
        "($L=\\infty$ is the static always-on permission). Optimum $L^\\star=\\LppJitLOpt$, "
        "cost $\\LppJitCopt$ against static $\\LppJitStatic$.",
        "tab:p2lease", "cccccc",
        ["$L$", "$x(L)$", "$r(L)$", "$C(L)$", "sim.\\ cost", "sim.\\ harm"], rows))

    # 5. part 2 sweep
    rows = []
    for cid in ["p2_lam002", "p2_lam005", "p2_lam050", "p2_alpha020", "p2_alpha050"]:
        c = conds[cid]
        h = c["hyper"]
        pp = th.Params(**{**P.as_dict(), "lam_a": h["lam_a"], "alpha": h["alpha"]})
        Lbest, Cbest = th.jit_int_optimum(pp)
        rows.append([cid.replace("_", "\\_"), "%.3f" % h["lam_a"], "%.2f" % h["alpha"],
                     "%.4f" % c["theory"]["cost"], "%.4f" % c["meas"]["cost"]["mean"],
                     "%.4f" % th.jit_cost_L(0, pp),
                     "--" if Lbest == 0 else str(Lbest), "%.4f" % Cbest])
    names.append("tab_p2_sweep.tex")
    open(os.path.join(TABDIR, "tab_p2_sweep.tex"), "w").write(_table(
        "Part 2 parameter sweeps: $C(3)$ (fixed lease length $L=3$) against the static cost "
        "for the same parameters, plus the integer optimum $(L^\\star,C(L^\\star))$ over all "
        "lease lengths ($L^\\star=\\infty$, shown as --, when static is optimal). At the baseline "
        "$\\alpha=0.05$, per-use approval beats static above "
        "$\\lambda_a^{\\rm per-use}=\\LppJitThrPerUse$ and any lease above "
        "$\\lambda_a^{\\rm any}=\\LppJitThrAny$; between the two thresholds and up to the "
        "interior-window limit $\\lambda_a^{\\rm int}=\\LppJitThrInterior$ the optimum is a longer "
        "finite lease. The thresholds depend on $\\alpha$; each row follows its own $\\alpha$.",
        "tab:p2sweep", "lccccccc",
        ["Condition", "$\\lambda_a$", "$\\alpha$", "$C(3)$ th.", "sim.", "static th.",
         "$L^\\star$", "$C(L^\\star)$"], rows))

    # 6. part 3 grid
    rows = []
    for cid in [c for c in conds if c.startswith("p3_")]:
        c = conds[cid]
        h = c["hyper"]
        th_ = c["theory"]
        mt = "--" if th_["mean_total"] is None else "%.2f" % th_["mean_total"]
        ms = "%.2f" % c["meas"]["mean_total"]["mean"]
        rows.append([cid.replace("_", "\\_"), "%.2f" % h["g"], "%.2f" % h["s"],
                     "%.3f" % th_["R"], "%.3f" % th_["outbreak_prob"],
                     "%.3f" % c["meas"]["outbreak_frac"]["mean"], mt, ms])
    names.append("tab_p3_grid.tex")
    open(os.path.join(TABDIR, "tab_p3_grid.tex"), "w").write(_table(
        "Part 3 branching of compromised calls (30 seeds $\\times$ 200 index cases per seed): "
        "reproduction number $R$, predicted outbreak probability $1-q$ (supercritical) and "
        "predicted mean total calls $1/(1-R)$ (subcritical) against the simulation. "
        "Maximum outbreak deviation $\\LppPthreeOutDev$, maximum mean-total deviation "
        "$\\LppPthreeTotDev$.", "tab:p3grid", "lccccccc",
        ["Condition", "$g$", "$s$", "$R$", "outbr.\\ th.", "outbr.\\ sim.", "mean th.",
         "mean sim."], rows, size="\\scriptsize"))

    # 7. part 4 KKT
    rows = []
    for A in (0, 5, 10, 20, 40):
        ck = conds["p4_kkt_A%02d" % A]
        cu = conds["p4_uniform_A%02d" % A]
        lam = ck["hyper"]["lam"]
        rows.append(["%d" % A, "(%.2f, %.2f, %.2f)" % tuple(lam),
                     "%.3f" % ck["theory"]["residual"], "%.3f" % ck["meas"]["residual"]["mean"],
                     "%.3f" % cu["theory"]["residual"], "%.3f" % cu["meas"]["residual"]["mean"]])
    names.append("tab_p4_kkt.tex")
    open(os.path.join(TABDIR, "tab_p4_kkt.tex"), "w").write(_table(
        "Part 4 approval allocation: KKT allocation $(\\lambda_1,\\lambda_2,\\lambda_3)$, "
        "residual harm against equal (uniform) allocation, theory and simulation. "
        "Baseline $A=\\LppAbase$: $\\mu=\\LppKktMu$, $\\lambda=(\\LppKktLamOne,\\LppKktLamTwo,"
        "\\LppKktLamThree)$, residual $\\LppKktRes$ against uniform $\\LppUniRes$ "
        "(gain $\\LppKktGain$).", "tab:p4kkt", "cccccc",
        ["$A$", "KKT $\\lambda$", "KKT th.", "KKT sim.", "Unif.\\ th.", "Unif.\\ sim."], rows))

    # 8. verification groups
    rows = []
    for gname, g in verif["groups"].items():
        rows.append([gname.replace("_", "\\_"), "%d" % g["checks"], "%d" % g["n_fail"],
                     "%.2e" % g["max_residual"]])
    names.append("tab_verify.tex")
    open(os.path.join(TABDIR, "tab_verify.tex"), "w").write(_table(
        "Independent-route numerical verification: \\LppVerifGroups{} groups, "
        "\\LppVerifChecks{} checks, \\LppVerifFail{} failures, largest residual "
        "$\\LppVerifWorst$.", "tab:verify", "lccc",
        ["Group", "Checks", "Fails", "Max residual"], rows))

    # 9. simulation summary
    rows = [
        ["Part 1 (stream)", "\\LppNcondPone", "\\LppPoneDev"],
        ["Part 2 (stream)", "\\LppNcondPtwo", "\\LppPtwoDev"],
        ["Part 3 (branch)", "\\LppNcondPthree", "\\LppPthreeOutDev"],
        ["Part 4 (gates)", "\\LppNcondPfour", "\\LppPfourDev"],
        ["Total", "\\LppNCond", "--"],
    ]
    names.append("tab_sim_summary.tex")
    open(os.path.join(TABDIR, "tab_sim_summary.tex"), "w").write(_table(
        "Simulation summary: \\LppNCond{} conditions $\\times$ \\LppNSeeds{} seeds, "
        "maximum absolute deviation of the simulated mean from the closed form by part "
        "(Part 3 lists the outbreak-probability deviation; the mean-total deviation is "
        "$\\LppPthreeTotDev$).", "tab:simsummary", "lcc",
        ["Part", "Conditions", "Max abs.\\ deviation"], rows))

    return names


def tex_sources() -> str:
    parts = []
    main = os.path.join(PAPER, "main.tex")
    if os.path.exists(main):
        parts.append(open(main, encoding="utf-8").read())
    if os.path.isdir(TABDIR):
        for fn in sorted(os.listdir(TABDIR)):
            if fn.endswith(".tex"):
                parts.append(open(os.path.join(TABDIR, fn), encoding="utf-8").read())
    return "\n".join(parts)


def write_macros_tex() -> None:
    lines = ["% Generated by src/build_tables.py — do not edit by hand."]
    for name in sorted(_macros):
        lines.append("\\newcommand{\\%s}{%s}" % (name, _macros[name]))
    with open(MACROS, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main() -> int:
    res = json.loads(open(RESULTS, encoding="utf-8").read())
    verif = json.loads(open(VERIF, encoding="utf-8").read())
    bib = json.loads(open(BIBV, encoding="utf-8").read()) if os.path.exists(BIBV) else {
        "n_entries": 0, "n_matched": 0, "n_arxiv": 0, "n_doi": 0, "n_cited": 0}
    build_macros(res, verif, bib)
    write_macros_tex()
    tables = build_tables(res, verif, bib)
    with open(CLAIMS, "w", encoding="utf-8") as fh:
        json.dump(_claims, fh, indent=1, ensure_ascii=False)
    print("macros %d, tables %d -> %s" % (len(_macros), len(tables), os.path.relpath(PAPER, ROOT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

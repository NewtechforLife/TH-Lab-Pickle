"""Generate paper/macros.tex, paper/tables/*.tex and results/macro_claims.json from
results/ltm_results.json and results/theory_verification.json (Study 20).

Every number printed in the manuscript is a macro emitted here; every generated table
is a complete LaTeX float whose column specification is checked against its rows.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from typing import Dict, List

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import theory as th            # noqa: E402

RESULTS = os.path.join(ROOT, "results", "ltm_results.json")
VERIF = os.path.join(ROOT, "results", "theory_verification.json")
BIBV = os.path.join(ROOT, "results", "bib_verification.json")
CLAIMS = os.path.join(ROOT, "results", "macro_claims.json")
PAPER = os.path.join(ROOT, "paper")
TABDIR = os.path.join(PAPER, "tables")
MACROS = os.path.join(PAPER, "macros.tex")

P = th.P
FIG_NAMES = ["fig1_salience.png", "fig2_erasure.png", "fig3_gate.png", "fig4_frontier.png"]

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
def _abs_dev(res: Dict, cid: str, field: str, theory_field: str) -> float:
    return abs(float(res["conditions"][cid]["meas"][field]["mean"])
               - float(res["conditions"][cid]["theory"][theory_field]))


def derived(res: Dict, verif: Dict, bib: Dict) -> Dict:
    d: Dict[str, float] = {}
    conds = res["conditions"]
    # ---- Part 1
    d["Pcrit"] = th.p_crit_mean(P.rho, P.alpha)
    d["Ptyp"] = th.p_crit_typ(P.rho, P.alpha)
    d["Gbase"] = th.mean_growth(P.rho, P.alpha, P.p_ret)
    d["Lograte"] = th.log_growth_rate(P.rho, P.alpha, P.p_ret)
    t_steps = int(res["meta"]["constants"]["T_STEPS"])
    d["Halflife"] = th.half_life(P.rho, P.alpha, conds["p1_p10"]["hyper"]["p"])
    d["DiscBase"] = th.discounted_exposure(1.0, P.rho, P.alpha, P.p_ret, P.gamma,
                                            T=t_steps)
    d["DiscInf"] = th.discounted_exposure(1.0, P.rho, P.alpha, P.p_ret, P.gamma, T=None)
    d["BetacritBase"] = th.beta_crit_mean(P.rho, P.alpha, P.p_ret)
    p1 = [cid for cid in conds if cid.startswith("p1_")]
    d["PoneDev"] = max(abs(conds[c]["meas"]["mean_final"]["mean"]
                           - conds[c]["theory"]["mean_final"])
                       / conds[c]["theory"]["mean_final"] for c in p1)
    d["PoneLogDev"] = max(_abs_dev(res, c, "mean_lograte", "lograte") for c in p1)
    d["PoneDiscRel"] = max(abs(conds[c]["meas"]["mean_disc"]["mean"]
                               - conds[c]["theory"]["disc"]) / conds[c]["theory"]["disc"]
                           for c in p1)
    # ---- Part 2
    p2 = [cid for cid in conds if cid.startswith("p2_")]
    d["Xsep"] = th.x_separatrix(P.rho, P.alpha, 0.40, P.c_att)
    d["XsepPbase"] = th.x_separatrix(P.rho, P.alpha, P.p_ret, P.c_att)
    d["PfixBase"] = th.log_uniform_tail(d["Xsep"], 0.1, 10.0)
    d["PfixPbase"] = th.log_uniform_tail(d["XsepPbase"], 0.1, 10.0)
    d["PtwoDev"] = max(_abs_dev(res, c, "fix_frac", "p_fix") for c in p2)
    # ---- Part 3
    d["CascadeX"] = P.b_br * P.sigma
    d["CasTot"] = th.cascade_total(d["CascadeX"], P.H_gen)
    d["CasRes"] = th.cascade_residual(d["CascadeX"], P.c_prov, P.D_cas, P.H_gen)
    _x = d["CascadeX"]
    _y = _x * P.c_prov
    d["CasFloor"] = _x / (1.0 - _x) - _y / (1.0 - _y)
    d["Cmin"] = th.c_min_for_eps(d["CascadeX"], P.eps_res)
    d["Dmin"] = th.D_min_for_eps(d["CascadeX"], P.eps_res)
    p3 = [cid for cid in conds if cid.startswith("p3_")]
    d["PthreeDev"] = max(_abs_dev(res, c, "residual", "residual") for c in p3)
    d["PthreeTotDev"] = max(_abs_dev(res, c, "total", "total") for c in p3)
    # ---- Part 4
    opt = th.gate_opt(P.v_val, P.h_harm, P.lam_ok, P.lam_bad)
    d["TauOpt"] = opt["tau"]
    d["Kappa"] = th.roc_kappa(P.lam_ok, P.lam_bad)
    d["Uopt"] = opt["u"]
    d["LeakOpt"] = opt["leak"]
    d["CostOpt"] = opt["cost"]
    d["TauKtwo"] = th.gate_tau_opt(P.v_val, P.h_harm, P.lam_ok, 2.0)
    d["TauKfour"] = th.gate_tau_opt(P.v_val, P.h_harm, P.lam_ok, 4.0)
    d["TauHone"] = th.gate_tau_opt(P.v_val, 1.0, P.lam_ok, P.lam_bad)
    p4 = [cid for cid in conds if cid.startswith("p4_")]
    d["PfourDev"] = max(max(_abs_dev(res, c, f, f) for f in ("recall", "leak", "cost"))
                        for c in p4)
    d["PfourTauDev"] = max(abs(conds[c]["meas"]["tau_emp"]["mean"]
                               - conds[c]["theory"]["tau_opt"]) for c in p4)
    # ---- Part 5
    sol = th.frontier_solve(P.B_leak, P)
    usol = th.uniform_solution(P.B_leak, P)
    d["Eta"] = sol["eta"]
    d["UOne"], d["UTwo"], d["UThree"] = sol["u"]
    d["UtilTier"] = sol["utility"]
    d["UtilUnif"] = usol["utility"]
    d["UtilRatio"] = d["UtilTier"] / d["UtilUnif"]
    d["CappedTier"] = float(sol["capped"][0] + 1) if sol["capped"] else 0.0
    p5 = [cid for cid in conds if cid.startswith("p5_")]
    d["PfiveDev"] = max(_abs_dev(res, c, "utility", "utility") for c in p5)
    d["PfiveLeakDev"] = max(_abs_dev(res, c, "leak", "leak") for c in p5)
    # ---- counts and hashes
    d["NCond"] = len(conds)
    d["NSeeds"] = res["meta"]["n_seeds"]
    k = res["meta"]["constants"]
    d["Tsteps"] = k["T_STEPS"]
    d["Mpaths"] = "{:,}".format(k["M_PATHS"])
    d["TstepsPtwo"] = k["T_STEPS_P2"]
    d["MPtwo"] = k["M_P2"]
    d["Trees"] = k["TREES_PER_SEED"]
    d["Mgate"] = "{:,}".format(k["M_GATE"])
    d["Mtier"] = "{:,}".format(k["M_TIER"])
    d["Bboot"] = "{:,}".format(k["B_BOOT"])
    d["NcondPone"] = sum(1 for c in conds if c.startswith("p1_"))
    d["NcondPtwo"] = sum(1 for c in conds if c.startswith("p2_"))
    d["NcondPthree"] = sum(1 for c in conds if c.startswith("p3_"))
    d["NcondPfour"] = sum(1 for c in conds if c.startswith("p4_"))
    d["NcondPfive"] = sum(1 for c in conds if c.startswith("p5_"))
    sha = hashlib.sha256(open(RESULTS, "rb").read()).hexdigest()
    d["ResSha"] = sha[:8]
    d["ResShaFull"] = sha
    d["Shabits"] = 256
    d["VerifChecks"] = verif["n_checks"]
    d["VerifGroups"] = len(verif["groups"])
    d["VerifWorst"] = verif["worst_residual"]
    d["NBib"] = bib.get("n_entries", 0)
    d["NBibArxiv"] = bib.get("n_arxiv", 0)
    d["NBibDoi"] = bib.get("n_doi", 0)
    d["NBibMatched"] = bib.get("n_matched", 0)
    d["NBibCited"] = bib.get("n_cited", 0)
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
    dd = derived(res, verif, bib)
    # parameters
    add("LtmRho", P.rho, "f2", "param:rho")
    add("LtmAlpha", P.alpha, "f2", "param:alpha")
    add("LtmPbase", P.p_ret, "f2", "param:p_ret")
    add("LtmBeta", P.beta, "f1", "param:beta")
    add("LtmCatt", P.c_att, "f1", "param:c_att")
    add("LtmGamma", P.gamma, "f2", "param:gamma")
    # Part 1 numbers
    add("LtmPcrit", dd["Pcrit"], "f4", "derived:Pcrit")
    add("LtmPtyp", dd["Ptyp"], "f4", "derived:Ptyp")
    add("LtmGbase", dd["Gbase"], "f4", "derived:Gbase")
    add("LtmLograte", dd["Lograte"], "f5", "derived:Lograte")
    add("LtmHalflife", dd["Halflife"], "f2", "derived:Halflife")
    add("LtmDiscBase", dd["DiscBase"], "f4", "derived:DiscBase")
    add("LtmDiscInf", dd["DiscInf"], "f4", "derived:DiscInf")
    add("LtmBetacritBase", dd["BetacritBase"], "f4", "derived:BetacritBase")
    add("LtmPoneDev", dd["PoneDev"], "f4", "derived:PoneDev")
    add("LtmPoneLogDev", dd["PoneLogDev"], "g2", "derived:PoneLogDev")
    add("LtmPoneDiscRel", dd["PoneDiscRel"], "f4", "derived:PoneDiscRel")
    # Part 2 numbers
    add("LtmXsep", dd["Xsep"], "f2", "derived:Xsep")
    add("LtmXsepPbase", dd["XsepPbase"], "f2", "derived:XsepPbase")
    add("LtmPfixBase", dd["PfixBase"], "f4", "derived:PfixBase")
    add("LtmPfixPbase", dd["PfixPbase"], "f2", "derived:PfixPbase")
    add("LtmPtwoDev", dd["PtwoDev"], "f4", "derived:PtwoDev")
    # Part 3 numbers
    add("LtmBbr", P.b_br, "f1", "param:b_br")
    add("LtmSigma", P.sigma, "f2", "param:sigma")
    add("LtmCprov", P.c_prov, "f2", "param:c_prov")
    add("LtmDcas", P.D_cas, "f0", "param:D_cas")
    add("LtmHgen", P.H_gen, "f0", "param:H_gen")
    add("LtmEps", P.eps_res, "f2", "param:eps_res")
    add("LtmCascadeX", dd["CascadeX"], "f2", "derived:CascadeX")
    add("LtmCasTot", dd["CasTot"], "f4", "derived:CasTot")
    add("LtmCasRes", dd["CasRes"], "f4", "derived:CasRes")
    add("LtmCasFloor", dd["CasFloor"], "f4", "derived:CasFloor")
    add("LtmCmin", dd["Cmin"], "f4", "derived:Cmin")
    add("LtmDmin", dd["Dmin"], "f0", "derived:Dmin")
    add("LtmPthreeDev", dd["PthreeDev"], "f4", "derived:PthreeDev")
    add("LtmPthreeTotDev", dd["PthreeTotDev"], "f4", "derived:PthreeTotDev")
    # Part 4 numbers
    add("LtmLamOk", P.lam_ok, "f1", "param:lam_ok")
    add("LtmLamBad", P.lam_bad, "f1", "param:lam_bad")
    add("LtmKappa", th.roc_kappa(P.lam_ok, P.lam_bad), "f1", "derived:Kappa")
    add("LtmVval", P.v_val, "f1", "param:v_val")
    add("LtmHharm", P.h_harm, "f0", "param:h_harm")
    add("LtmTau", dd["TauOpt"], "f4", "derived:TauOpt")
    add("LtmUopt", dd["Uopt"], "f4", "derived:Uopt")
    add("LtmLeakOpt", dd["LeakOpt"], "f5", "derived:LeakOpt")
    add("LtmCostOpt", dd["CostOpt"], "f4", "derived:CostOpt")
    add("LtmTauKtwo", dd["TauKtwo"], "f4", "derived:TauKtwo")
    add("LtmTauKfour", dd["TauKfour"], "f4", "derived:TauKfour")
    add("LtmTauHone", dd["TauHone"], "f4", "derived:TauHone")
    add("LtmPfourDev", dd["PfourDev"], "f4", "derived:PfourDev")
    add("LtmPfourTauDev", dd["PfourTauDev"], "f3", "derived:PfourTauDev")
    # Part 5 numbers
    add("LtmVOne", P.V5[0], "f0", "param:V5.0")
    add("LtmVTwo", P.V5[1], "f0", "param:V5.1")
    add("LtmVThree", P.V5[2], "f0", "param:V5.2")
    add("LtmHOne", P.H5[0], "f0", "param:H5.0")
    add("LtmHTwo", P.H5[1], "f0", "param:H5.1")
    add("LtmHThree", P.H5[2], "f0", "param:H5.2")
    add("LtmKappaB", P.kappa5, "f1", "param:kappa5")
    add("LtmBleak", P.B_leak, "f0", "param:B_leak")
    add("LtmEta", dd["Eta"], "f4", "derived:Eta")
    add("LtmUOne", dd["UOne"], "f4", "derived:UOne")
    add("LtmUTwo", dd["UTwo"], "f4", "derived:UTwo")
    add("LtmUThree", dd["UThree"], "f1", "derived:UThree")
    add("LtmUtilTier", dd["UtilTier"], "f2", "derived:UtilTier")
    add("LtmUtilUnif", dd["UtilUnif"], "f2", "derived:UtilUnif")
    add("LtmUtilRatio", dd["UtilRatio"], "f3", "derived:UtilRatio")
    add("LtmCappedTier", dd["CappedTier"], "f0", "derived:CappedTier")
    add("LtmPfiveDev", dd["PfiveDev"], "f4", "derived:PfiveDev")
    add("LtmPfiveLeakDev", dd["PfiveLeakDev"], "f4", "derived:PfiveLeakDev")
    # counts, constants, hashes
    add("LtmNCond", dd["NCond"], "f0", "derived:NCond")
    add("LtmNSeeds", dd["NSeeds"], "f0", "derived:NSeeds")
    add("LtmNcondPone", dd["NcondPone"], "f0", "derived:NcondPone")
    add("LtmNcondPtwo", dd["NcondPtwo"], "f0", "derived:NcondPtwo")
    add("LtmNcondPthree", dd["NcondPthree"], "f0", "derived:NcondPthree")
    add("LtmNcondPfour", dd["NcondPfour"], "f0", "derived:NcondPfour")
    add("LtmNcondPfive", dd["NcondPfive"], "f0", "derived:NcondPfive")
    add("LtmTsteps", dd["Tsteps"], "f0", "derived:Tsteps")
    add("LtmMpaths", dd["Mpaths"], "raw", "derived:Mpaths")
    add("LtmTstepsPtwo", dd["TstepsPtwo"], "f0", "derived:TstepsPtwo")
    add("LtmMPtwo", dd["MPtwo"], "f0", "derived:MPtwo")
    add("LtmTrees", dd["Trees"], "f0", "derived:Trees")
    add("LtmMgate", dd["Mgate"], "raw", "derived:Mgate")
    add("LtmMtier", dd["Mtier"], "raw", "derived:Mtier")
    add("LtmBboot", dd["Bboot"], "raw", "derived:Bboot")
    add("LtmResSha", dd["ResSha"], "raw", "derived:ResSha")
    add("LtmShabits", dd["Shabits"], "f0", "derived:Shabits")
    add("LtmVerifChecks", verif["n_checks"], "f0", "verif:n_checks")
    add("LtmVerifGroups", len(verif["groups"]), "f0", "verif:n_groups")
    add("LtmVerifFail", verif["n_fail"], "f0", "verif:n_fail")
    add("LtmVerifWorst", verif["worst_residual"], "g2", "verif:worst_residual")
    add("LtmNBib", bib.get("n_entries", 0), "f0", "bib:n_entries")
    add("LtmNBibArxiv", bib.get("n_arxiv", 0), "f0", "bib:n_arxiv")
    add("LtmNBibDoi", bib.get("n_doi", 0), "f0", "bib:n_doi")
    add("LtmNBibMatched", bib.get("n_matched", 0), "f0", "bib:n_matched")
    add("LtmNBibCited", bib.get("n_cited", 0), "f0", "bib:n_cited")
    add("LtmNTests", dd["NTests"], "f0", "derived:NTests")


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
            raise ValueError("table %s: row has %d cells vs spec %d: %r"
                             % (label, len(r), ncol, r))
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
        ["Salience", "$\\rho=\\LtmRho$", "$\\alpha=\\LtmAlpha$", "$p=\\LtmPbase$"],
        ["Salience (weights)", "$\\beta=\\LtmBeta$", "$c=\\LtmCatt$", "$\\gamma=\\LtmGamma$"],
        ["Erasure tree", "$b=\\LtmBbr$", "$\\sigma=\\LtmSigma$", "$c_{\\rm prov}=\\LtmCprov$"],
        ["Erasure cascade", "$D=\\LtmDcas$", "$H=\\LtmHgen$", "$\\varepsilon=\\LtmEps$"],
        ["Context gate", "$\\lambda_A=\\LtmLamOk$", "$\\lambda_F=\\LtmLamBad$", "$\\kappa=\\LtmKappa$"],
        ["Context gate (cost)", "$v=\\LtmVval$", "$h=\\LtmHharm$", "$\\tau=\\LtmTau$"],
        ["Tiers", "$V=(\\LtmVOne,\\LtmVTwo,\\LtmVThree)$",
         "$H=(\\LtmHOne,\\LtmHTwo,\\LtmHThree)$", "$\\kappa=\\LtmKappaB$"],
        ["Tier budget", "$B=\\LtmBleak$", "", ""],
    ]
    names.append("tab_params.tex")
    open(os.path.join(TABDIR, "tab_params.tex"), "w").write(_table(
        "Baseline parameters of the five models (Study 20).", "tab:params", "lccc",
        ["Block", "Parameter", "Value", "Derived"], rows))

    # 2. Part 1 sweep
    rows = []
    for cid in [c for c in conds if c.startswith("p1_")]:
        c = conds[cid]
        h = c["hyper"]
        t = c["theory"]
        m = c["meas"]
        rows.append([cid.replace("_", "\\_"), "%.2f" % h["p"], "%.2f" % h["alpha"],
                     "%.2f" % h["beta"], "%.4f" % t["G"], "%.3f" % t["pcrit"],
                     "%.5f" % t["lograte"], "%.5f" % m["mean_lograte"]["mean"],
                     "%.3f" % t["mean_final"], "%.3f" % m["mean_final"]["mean"]])
    names.append("tab_p1_sweep.tex")
    open(os.path.join(TABDIR, "tab_p1_sweep.tex"), "w").write(_table(
        "Part 1 linear salience sweep ($\\LtmNSeeds$ seeds $\\times$ \\LtmMpaths{} paths, "
        "$T=\\LtmTsteps$): growth factor $G$, mean threshold $p_c$, log-growth rate "
        "(theory and simulation) and mean final salience. Maximum relative salience "
        "deviation $\\LtmPoneDev$ (log-rate deviation $\\LtmPoneLogDev$).",
        "tab:p1sweep", "lccccccccc",
        ["Condition", "$p$", "$\\alpha$", "$\\beta$", "$G$", "$p_c$",
         "rate th.", "rate sim.", "mean th.", "mean sim."],
        rows, size="\\scriptsize"))

    # 3. Part 2 separatrix
    rows = []
    for cid in [c for c in conds if c.startswith("p2_")]:
        c = conds[cid]
        h = c["hyper"]
        t = c["theory"]
        xs = "--" if t["x_sep"] is None else "%.3f" % t["x_sep"]
        rows.append([cid.replace("_", "\\_"), "%.2f" % h["p"], "%.2f" % h["alpha"],
                     "%.2f" % h["beta"], "%.1f" % h["c"], xs,
                     "%.4f" % t["p_fix"], "%.4f" % c["meas"]["fix_frac"]["mean"]])
    names.append("tab_p2_sep.tex")
    open(os.path.join(TABDIR, "tab_p2_sep.tex"), "w").write(_table(
        "Part 2 saturating-attention map ($\\LtmNSeeds$ seeds $\\times$ \\LtmMPtwo{} "
        "log-uniform initial saliences on $[0.1c,10c]$, $T=\\LtmTstepsPtwo$): separatrix "
        "$x_{\\rm sep}$, predicted persistence fraction $P(x_0>x_{\\rm sep})$ and "
        "simulated fraction (path persists iff $x_T>x_0$). Maximum absolute deviation "
        "$\\LtmPtwoDev$.", "tab:p2sep", "lccccccc",
        ["Condition", "$p$", "$\\alpha$", "$\\beta$", "$c$", "$x_{\\rm sep}$",
         "$P_{\\rm fix}$ th.", "sim."], rows, size="\\scriptsize"))

    # 4. Part 3 erasure
    rows = []
    for cid in [c for c in conds if c.startswith("p3_")]:
        c = conds[cid]
        h = c["hyper"]
        t = c["theory"]
        rows.append([cid.replace("_", "\\_"), "%.3f" % t["x"], "%.2f" % h["c"],
                     "%d" % h["D"], "%.4f" % t["residual"],
                     "%.4f" % c["meas"]["residual"]["mean"],
                     "%.4f" % t["total"], "%.4f" % c["meas"]["total"]["mean"]])
    names.append("tab_p3_erasure.tex")
    open(os.path.join(TABDIR, "tab_p3_erasure.tex"), "w").write(_table(
        "Part 3 cascade erasure on provenance trees ($\\LtmNSeeds$ seeds $\\times$ "
        "\\LtmTrees{} trees, depth cap $H=\\LtmHgen$): expected residual after deleting "
        "the root and recorded-edge descendants to depth $D$ with completeness $c$, "
        "and the total derived mass before deletion (theory and simulation). Maximum "
        "absolute residual deviation $\\LtmPthreeDev$, total deviation "
        "$\\LtmPthreeTotDev$.", "tab:p3erasure", "lccccccc",
        ["Condition", "$x$", "$c$", "$D$", "$R$ th.", "$R$ sim.", "total th.", "total sim."],
        rows, size="\\scriptsize"))

    # 5. Part 4 gate
    rows = []
    for cid in [c for c in conds if c.startswith("p4_")]:
        c = conds[cid]
        h = c["hyper"]
        t = c["theory"]
        rows.append([cid.replace("_", "\\_"), "%.4f" % h["tau"], "%.2f" % t["kappa"],
                     "%.1f" % h["h"], "%.4f" % t["recall"],
                     "%.4f" % c["meas"]["recall"]["mean"], "%.5f" % t["leak"],
                     "%.5f" % c["meas"]["leak"]["mean"], "%.4f" % t["cost"],
                     "%.4f" % c["meas"]["cost"]["mean"]])
    names.append("tab_p4_gate.tex")
    open(os.path.join(TABDIR, "tab_p4_gate.tex"), "w").write(_table(
        "Part 4 context gate ($\\LtmNSeeds$ seeds $\\times$ \\LtmMgate{} score pairs): "
        "recall $u(\\tau)$, leakage $\\ell(\\tau)$ and cost $v(1-u)+h\\ell$ at the "
        "threshold $\\tau$ (theory and simulation). Maximum absolute cost deviation "
        "$\\LtmPfourDev$; largest difference between the empirical cost-minimising "
        "threshold and $\\tau^{\\star}$ is $\\LtmPfourTauDev$.", "tab:p4gate",
        "lccccccccc",
        ["Condition", "$\\tau$", "$\\kappa$", "$h$", "$u$ th.", "$u$ sim.",
         "$\\ell$ th.", "$\\ell$ sim.", "$C$ th.", "$C$ sim."],
        rows, size="\\scriptsize"))

    # 6. Part 5 budget sweep
    rows = []
    for cid in ["p5_B001", "p5_B003", "p5_B005", "p5_B010", "p5_B020", "p5_B050", "p5_B125"]:
        c = conds[cid]
        h = c["hyper"]
        t = c["theory"]
        # uniform utility for the same B (common kappa = 2)
        if h["B"] <= 0.0:
            unif = 0.0
        elif h["B"] >= sum(h["H"]):
            unif = sum(h["V"])
        else:
            unif = (h["B"] / sum(h["H"])) ** (1.0 / h["kappa"][0]) * sum(h["V"])
        eta = "--" if t["eta"] is None else "%.4f" % t["eta"]
        rows.append(["%.0f" % h["B"], eta, "%.4f" % t["u"][0], "%.4f" % t["u"][1],
                     "%.4f" % t["u"][2], "%.2f" % t["utility"],
                     "%.2f" % c["meas"]["utility"]["mean"], "%.2f" % unif])
    names.append("tab_p5_budget.tex")
    open(os.path.join(TABDIR, "tab_p5_budget.tex"), "w").write(_table(
        "Part 5 tiered privacy--utility frontier across the leakage budget $B$ "
        "(common $\\kappa=\\LtmKappaB$, tiers $V=(\\LtmVOne,\\LtmVTwo,\\LtmVThree)$, "
        "$H=(\\LtmHOne,\\LtmHTwo,\\LtmHThree)$): multiplier $\\eta$, optimal per-tier "
        "recall $u_t^{\\star}$, tiered utility (theory and simulation) and the "
        "tier-blind uniform utility at the same budget.", "tab:p5budget", "cccccccc",
        ["$B$", "$\\eta$", "$u_1^{\\star}$", "$u_2^{\\star}$", "$u_3^{\\star}$",
         "tiered th.", "tiered sim.", "uniform"], rows, size="\\small"))

    # 7. Part 5 variants
    rows = []
    for cid in ["p5_k15", "p5_k25", "p5_k30", "p5_alt", "p5_unif"]:
        c = conds[cid]
        h = c["hyper"]
        t = c["theory"]
        eta = "--" if t["eta"] is None else "%.4f" % t["eta"]
        rows.append([cid.replace("_", "\\_"), "%.1f" % h["kappa"][0], "%.0f" % h["B"],
                     eta, "%.4f" % t["u"][0], "%.4f" % t["u"][1], "%.4f" % t["u"][2],
                     "%.2f" % t["utility"], "%.2f" % c["meas"]["utility"]["mean"],
                     "%.2f" % c["meas"]["leak"]["mean"]])
    names.append("tab_p5_variants.tex")
    open(os.path.join(TABDIR, "tab_p5_variants.tex"), "w").write(_table(
        "Part 5 variants: exponent $\\kappa$, alternative tier values "
        "$V=(40,30,30)$, $H=(80,15,5)$ (\\texttt{p5\\_alt}) and the tier-blind uniform "
        "allocation (\\texttt{p5\\_unif}); simulated utility and leakage against the "
        "closed form. Maximum absolute utility deviation $\\LtmPfiveDev$, leakage "
        "deviation $\\LtmPfiveLeakDev$.", "tab:p5variants", "lccccccccc",
        ["Condition", "$\\kappa$", "$B$", "$\\eta$", "$u_1$", "$u_2$", "$u_3$",
         "th.", "sim.", "leak sim."], rows, size="\\scriptsize"))

    # 8. verification groups
    rows = []
    for gname, g in verif["groups"].items():
        rows.append([gname.replace("_", "\\_"), "%d" % g["checks"], "%d" % g["n_fail"],
                     "%.2e" % g["max_residual"]])
    names.append("tab_verify.tex")
    open(os.path.join(TABDIR, "tab_verify.tex"), "w").write(_table(
        "Independent-route numerical verification: \\LtmVerifGroups{} groups, "
        "\\LtmVerifChecks{} checks, \\LtmVerifFail{} failures, largest residual "
        "$\\LtmVerifWorst$.", "tab:verify", "lccc",
        ["Group", "Checks", "Fails", "Max residual"], rows))

    # 9. simulation summary
    rows = [
        ["Part 1 (salience)", "\\LtmNcondPone", "max relative salience deviation",
         "\\LtmPoneDev"],
        ["Part 2 (separatrix)", "\\LtmNcondPtwo", "max persistence deviation",
         "\\LtmPtwoDev"],
        ["Part 3 (erasure)", "\\LtmNcondPthree", "max residual deviation", "\\LtmPthreeDev"],
        ["Part 4 (gate)", "\\LtmNcondPfour", "max cost deviation", "\\LtmPfourDev"],
        ["Part 5 (tiered)", "\\LtmNcondPfive", "max utility deviation", "\\LtmPfiveDev"],
        ["Total", "\\LtmNCond", "--", "--"],
    ]
    names.append("tab_sim_summary.tex")
    open(os.path.join(TABDIR, "tab_sim_summary.tex"), "w").write(_table(
        "Simulation summary: \\LtmNCond{} conditions $\\times$ \\LtmNSeeds{} seeds, "
        "maximum absolute (Part 1: relative) deviation of the simulated mean from the "
        "closed form by part. Part 3 also has a total-mass deviation of "
        "$\\LtmPthreeTotDev$ and Part 4 a threshold deviation of $\\LtmPfourTauDev$.",
        "tab:simsummary", "llcc",
        ["Part", "Conditions", "Metric", "Max deviation"], rows))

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
    print("macros %d, tables %d -> %s" % (len(_macros), len(tables),
                                           os.path.relpath(PAPER, ROOT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

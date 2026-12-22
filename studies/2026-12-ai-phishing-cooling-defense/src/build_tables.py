"""Generate paper/macros.tex, paper/tables/*.tex and results/macro_claims.json from
results/cooling_results.json, results/theory_verification.json and
results/bib_verification.json (Study 22).

Every number printed in the manuscript is a macro emitted here; every generated table
is a complete LaTeX float whose column specification is checked against its rows.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sys
from typing import Dict, List

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import theory as th            # noqa: E402
import formula_claims as fc    # noqa: E402

RESULTS = os.path.join(ROOT, "results", "cooling_results.json")
VERIF = os.path.join(ROOT, "results", "theory_verification.json")
BIBV = os.path.join(ROOT, "results", "bib_verification.json")
CLAIMS = os.path.join(ROOT, "results", "macro_claims.json")
PAPER = os.path.join(ROOT, "paper")
TABDIR = os.path.join(PAPER, "tables")
MACROS = os.path.join(PAPER, "macros.tex")

P = th.P
FIG_NAMES = ["fig1_attack.png", "fig2_cooling.png", "fig3_menu.png", "fig4_allocation.png"]
N_TABLES = 10

_macros: Dict[str, str] = {}
_claims: List[List[str]] = []
_stash: Dict[str, float] = {}


def fmt_val(v, fmt: str) -> str:
    if v is None:
        return "--"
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
    if fmt == "f6":
        return "%.6f" % v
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
    _stash[name] = value
    _claims.append([name, spec, fmt])


# ---------------------------------------------------------------------------
# spec resolution
# ---------------------------------------------------------------------------
def resolve_key(res: Dict, verif: Dict, bib: Dict, spec: str):
    if spec.startswith("param:"):
        nm = spec.split(":", 1)[1]
        if "." in nm:
            base, idx = nm.split(".")
            return getattr(P, base)[int(idx)]
        return getattr(P, nm)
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
def _maxdev(res: Dict, group: str, meas_field: str, theory_field: str,
            rel: bool = False) -> float:
    vals = []
    for c in res["conditions"].values():
        if c["group"] != group:
            continue
        m = float(c["meas"][meas_field]["mean"])
        t = float(c["theory"][theory_field])
        d = abs(m - t)
        vals.append(d / max(abs(t), 1e-12) if rel else d)
    return max(vals) if vals else 0.0


def _cond(res: Dict, cid: str) -> Dict:
    return res["conditions"][cid]


def derived(res: Dict, verif: Dict, bib: Dict) -> Dict:
    d: Dict = {}
    conds = res["conditions"]
    groups = [c["group"] for c in conds.values()]

    # ---- P1 baseline ----
    d["Zstar"] = th.attack_intensity(P.ca, P.eta, P.L)
    d["Pstar"] = th.attack_success(d["Zstar"], P.p0, P.eta)
    d["Profit"] = th.attack_profit(P.ca, P.L, P.p0, P.eta, P.cf)
    d["Cacrit"] = th.entry_threshold(P.L, P.p0, P.eta, P.cf)
    d["CacritInt"] = th.entry_threshold_interior(P.L, P.p0, P.eta, P.cf)
    d["CapCf"] = P.L * P.p0 + 0.5 * P.eta * P.L
    d["UpperCf"] = P.L * (P.p0 + P.eta)
    d["Lpzero"] = P.L * P.p0
    d["EtaL"] = P.eta * P.L
    d["ProfitHigh"] = th.attack_profit(120.0, P.L, P.p0, P.eta, P.cf)
    d["ZstarHigh"] = th.attack_intensity(120.0, P.eta, P.L)
    d["CacritCap"] = th.entry_threshold(P.L, P.p0, P.eta, 40.0)
    d["ZCap"] = th.attack_intensity(15.0, P.eta, P.L)
    d["CacritLsix"] = th.entry_threshold(600.0, P.p0, P.eta, P.cf)
    d["CacritLfour"] = th.entry_threshold(400.0, P.p0, P.eta, P.cf)
    d["CacritEta"] = th.entry_threshold(P.L, P.p0, 0.10, P.cf)
    d["CacritCf"] = th.entry_threshold(P.L, P.p0, P.eta, 22.0)
    d["ZatCa"] = th.attack_intensity(P.ca, P.eta, P.L) / max(th.attack_intensity(2 * P.ca, P.eta, P.L), 1e-12)

    # ---- P2 baseline ----
    d["TauStar"] = th.cooling_tau_star(P.A2, P.p0, P.kappa, P.c2, P.tau_max)
    d["SurvStar"] = th.cooling_survival(d["TauStar"], P.kappa)
    d["HarmStar"] = P.A2 * P.p0 * d["SurvStar"]
    d["CostStar"] = th.cooling_cost_star(P.A2, P.p0, P.kappa, P.c2, P.tau_max)
    d["ACool"] = th.cooling_adoption_amount(P.p0, P.kappa, P.c2)
    d["KappaBound"] = math.e * P.c2 / (P.A2 * P.p0)
    d["TauUncap"] = math.log(P.A2 * P.p0 * P.kappa / P.c2) / P.kappa
    d["TauCapped"] = th.cooling_tau_star(P.A2, P.p0, 0.10, P.c2, P.tau_max)
    d["CostCapped"] = th.cooling_cost_star(P.A2, P.p0, 0.10, P.c2, P.tau_max)
    d["TauKzeroSix"] = th.cooling_tau_star(P.A2, P.p0, 0.06, P.c2, 12.0)
    d["TauKtwo"] = th.cooling_tau_star(P.A2, P.p0, 0.20, P.c2, 12.0)
    d["CostKtwo"] = th.cooling_cost_star(P.A2, P.p0, 0.20, P.c2, 12.0)
    d["TauNoCap"] = th.cooling_tau_star(P.A2, P.p0, P.kappa, P.c2, 1e6)
    d["HarmZero"] = P.A2 * P.p0
    d["HarmRed"] = d["HarmZero"] - d["HarmStar"]
    d["HarmRedFrac"] = 1.0 - d["SurvStar"]

    # ---- P3 baseline ----
    sW = th.sigma_warning(P.eta_W)
    sD = th.sigma_delay(P.tau3, P.q_C, P.kappa)
    sP = th.sigma_approval(P.q_1, P.q_2)
    fD = P.F_D + P.c3 * P.tau3
    d["SigmaW"], d["SigmaD"], d["SigmaP"] = sW, sD, sP
    d["FtotD"] = fD
    d["AWD"] = th.threshold_WD(P.rho, P.theta, P.p03, sW, sD, P.f_W, P.F_D, P.c3, P.tau3)
    d["ADP"] = th.threshold_DP(P.rho, P.theta, P.p03, sD, sP, P.F_D, P.c3, P.tau3, P.F_P)
    d["AWP"] = th.threshold_WP(P.rho, P.theta, P.p03, sW, sP, P.f_W, P.F_P)
    d["Kscale"] = P.rho * P.theta * P.p03
    d["AWDvuln"] = d["AWD"] / 1.6
    d["ADPvuln"] = d["ADP"] / 1.6
    d["AWDyoung"] = d["AWD"] / 0.6
    d["ADPyoung"] = d["ADP"] / 0.6
    d["AWDrho"] = d["AWD"] * (P.rho / 0.10)
    d["ADPrho"] = d["ADP"] * (P.rho / 0.10)
    d["MenuGap"] = d["ADP"] - d["AWD"]
    d["MenuGapRatio"] = d["ADP"] / d["AWD"]
    d["ConsistencyLhs"] = (fD - P.f_W) / (sW - sD)
    d["ConsistencyRhs"] = (P.F_P - fD) / (sD - sP)
    d["Fpcrit"] = fD + (fD - P.f_W) * (sD - sP) / (sW - sD)
    d["CostBaseW"] = th.protocol_cost(P.A3, "W", P.rho, P.theta, P.p03, sW, sD, sP, P.f_W, fD, P.F_P)
    d["CostBaseD"] = th.protocol_cost(P.A3, "D", P.rho, P.theta, P.p03, sW, sD, sP, P.f_W, fD, P.F_P)
    d["CostBaseP"] = th.protocol_cost(P.A3, "P", P.rho, P.theta, P.p03, sW, sD, sP, P.f_W, fD, P.F_P)
    d["ChoiceBase"] = th.protocol_choice(P.A3, P.rho, P.theta, P.p03, sW, sD, sP, P.f_W, fD, P.F_P)
    d["CompBaseD"] = P.theta * P.p03 * sD
    d["CompBaseW"] = P.theta * P.p03 * sW
    d["CompBaseP"] = P.theta * P.p03 * sP
    d["AWDtauOne"] = _cond(res, "p3_tau1")["theory"]["A_WD"]
    d["ADPtauOne"] = _cond(res, "p3_tau1")["theory"]["A_DP"]
    d["AWDtauFifteen"] = _cond(res, "p3_tau15")["theory"]["A_WD"]
    d["ADPtauFifteen"] = _cond(res, "p3_tau15")["theory"]["A_DP"]
    d["AWDqC"] = _cond(res, "p3_qC50")["theory"]["A_WD"]
    d["ADPqC"] = _cond(res, "p3_qC50")["theory"]["A_DP"]
    d["AWDboth"] = _cond(res, "p3_rho10_theta15")["theory"]["A_WD"]
    d["ADPboth"] = _cond(res, "p3_rho10_theta15")["theory"]["A_DP"]

    # ---- P4 baseline ----
    sol = th.tiered_allocate(P.B4, P.H4, P.kappa4)
    uni = th.uniform_allocate(P.B4, P.H4, P.kappa4)
    act = th.activation_budgets(P.H4, P.kappa4)
    d["Hcut"] = sol["h_cut"]
    d["Rstar"] = sol["residual"]
    d["Runif"] = uni["residual"]
    d["Baseline"] = sol["baseline"]
    d["RedTier"] = sol["reduction"]
    d["RedUnif"] = uni["reduction"]
    d["RedRatio"] = sol["reduction"] / uni["reduction"]
    # Two distinct relative measures (independent audit M-1): the residual harm is
    # (1 - R*/R_unif) lower than uniform, while the saving relative to the baseline is
    # RedRatio = RedTier/RedUnif times as large (i.e. 100*(RedRatio-1) % more saved).
    d["RedResidPct"] = 100.0 * (1.0 - sol["residual"] / uni["residual"])
    d["RedRatioPct"] = 100.0 * (d["RedRatio"] - 1.0)
    d["EtaFour"] = sol["eta"]
    d["Xone"], d["Xtwo"], d["Xthree"], d["Xfour"] = sol["x"]
    d["Btwo"], d["Bthree"], d["Bfour"] = act
    d["ActiveN"] = len(sol["active"])

    # ---- P5 baseline ----
    d["TauStar5"] = th.reengagement_tau_star(P.A5, P.p05, P.alpha5, P.mu, P.c5)
    d["HotStar"] = th.reengagement_hot(d["TauStar5"], P.alpha5, P.mu)
    d["Floor"] = th.reengagement_floor(P.alpha5, P.mu)
    d["FloorHarm"] = th.reengagement_floor_harm(P.A5, P.p05, P.alpha5, P.mu)
    d["CostStar5"] = th.reengagement_cost_star(P.A5, P.p05, P.alpha5, P.mu, P.c5)
    d["TauMuZero"] = th.reengagement_tau_star(P.A5, P.p05, P.alpha5, 0.0, P.c5)
    d["TauMuHalf"] = th.reengagement_tau_star(P.A5, P.p05, P.alpha5, 0.5, P.c5)
    d["CostMuHalf"] = th.reengagement_cost_star(P.A5, P.p05, P.alpha5, 0.5, P.c5)
    d["AlphaBound"] = 0.2786196299
    d["AlphaBound"] = _alpha_boundary(P.A5, P.p05, P.mu, P.c5)
    d["TauAlphaPos"] = th.reengagement_tau_star(P.A5, P.p05, 0.2, P.mu, P.c5)
    d["TauAlphaNeg"] = th.reengagement_tau_star(P.A5, P.p05, 1.0, P.mu, P.c5)
    d["FloorHarmMuZero"] = th.reengagement_floor_harm(P.A5, P.p05, P.alpha5, 0.0)

    # ---- simulation deviations ----
    d["PoneDev"] = _maxdev(res, "P1", "success_rate", "success_rate")
    d["PoneProfitDev"] = _maxdev(res, "P1", "profit", "profit")
    d["PtwoDev"] = _maxdev(res, "P2", "hot_frac", "survival")
    d["PtwoCostDev"] = _maxdev(res, "P2", "cost", "cost")
    d["PthreeDev"] = _maxdev(res, "P3", "compliance_chosen", "compliance_chosen")
    d["PthreeCostDev"] = _maxdev(res, "P3", "cost_chosen", "cost_chosen")
    d["PthreeWDev"] = _maxdev(res, "P3", "cost_W", "cost_W")
    d["PfourDev"] = _maxdev(res, "P4", "harm", "residual")
    d["PfourRelDev"] = _maxdev(res, "P4", "harm", "residual", rel=True)
    d["PfourUnifDev"] = _maxdev(res, "P4", "harm_uniform", "uniform_residual")
    d["PfiveDev"] = _maxdev(res, "P5", "hot_frac", "hot")
    d["PfiveFloorDev"] = _maxdev(res, "P5", "hot_floor", "floor")
    d["PfiveCostDev"] = _maxdev(res, "P5", "cost", "cost")

    # ---- counts, constants, hashes ----
    d["NCond"] = len(conds)
    d["NSeeds"] = res["meta"]["n_seeds"]
    k = res["meta"]["constants"]
    d["Bboot"] = "{:,}".format(k["B_BOOT"])
    d["Magents"] = "{:,}".format(k["M_AGENTS"])
    d["Nmicro"] = k["N_MICRO"]
    d["Tlong"] = k["T_LONG"]
    d["Mattack"] = "{:,}".format(k["M_ATTACK"])
    d["Mreq"] = "{:,}".format(k["M_REQ"])
    d["Mharm"] = "{:,}".format(k["M_HARM"])
    for key, grp in (("NcondPone", "P1"), ("NcondPtwo", "P2"), ("NcondPthree", "P3"),
                     ("NcondPfour", "P4"), ("NcondPfive", "P5")):
        d[key] = sum(1 for g in groups if g == grp)
    sha = hashlib.sha256(open(RESULTS, "rb").read()).hexdigest()
    d["ResSha"] = sha[:8]
    d["ResShaFull"] = sha
    d["Shabits"] = 256
    d["VerifChecks"] = verif["n_checks"]
    d["VerifGroups"] = len(verif["groups"])
    d["VerifFail"] = verif["n_fail"]
    d["VerifWorst"] = verif["worst_residual"]
    d["NBib"] = bib.get("n_entries", 0)
    d["NBibArxiv"] = bib.get("n_arxiv", 0)
    d["NBibDoi"] = bib.get("n_doi", 0)
    d["NBibMatched"] = bib.get("n_matched", 0)
    d["NBibCited"] = bib.get("n_cited", 0)
    d["NTables"] = N_TABLES
    d["NFigs"] = len(FIG_NAMES)
    d["NFormClaims"] = len(fc.CLAIMS)
    tdir = os.path.join(ROOT, "tests")
    nt = 0
    if os.path.isdir(tdir):
        for fn in sorted(os.listdir(tdir)):
            if fn.startswith("test_") and fn.endswith(".py"):
                src = open(os.path.join(tdir, fn), encoding="utf-8").read()
                nt += len(re.findall(r"^def (test_\w+)", src, re.M))
    d["NTests"] = nt
    return d


def _alpha_boundary(A: float, p0: float, mu: float, c: float) -> float:
    """Root of ln(A p0 alpha / c) = 1 + mu/alpha on (0.05, 5)."""
    lo, hi = 0.05, 5.0

    def f(a: float) -> float:
        return math.log(A * p0 * a / c) - 1.0 - mu / a

    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if (f(mid) > 0.0) == (f(lo) > 0.0):
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


# ---------------------------------------------------------------------------
# macro table
# ---------------------------------------------------------------------------
def build_macros(res: Dict, verif: Dict, bib: Dict) -> None:
    _macros.clear()
    _claims.clear()
    d = derived(res, verif, bib)
    # parameters
    add("CoolL", P.L, "f0", "param:L")
    add("CoolPzero", P.p0, "f3", "param:p0")
    add("CoolEta", P.eta, "f2", "param:eta")
    add("CoolCf", P.cf, "f0", "param:cf")
    add("CoolCa", P.ca, "f1", "param:ca")
    add("CoolAtwo", P.A2, "f0", "param:A2")
    add("CoolKappa", P.kappa, "f2", "param:kappa")
    add("CoolCtwo", P.c2, "f1", "param:c2")
    add("CoolTaumax", P.tau_max, "f1", "param:tau_max")
    add("CoolAlpha", P.alpha2, "f2", "param:alpha2")
    add("CoolBeta", P.beta2, "f2", "param:beta2")
    add("CoolRho", P.rho, "f2", "param:rho")
    add("CoolTheta", P.theta, "f1", "param:theta")
    add("CoolPthreeZero", P.p03, "f3", "param:p03")
    add("CoolEtaW", P.eta_W, "f2", "param:eta_W")
    add("CoolQC", P.q_C, "f2", "param:q_C")
    add("CoolQone", P.q_1, "f2", "param:q_1")
    add("CoolQtwo", P.q_2, "f2", "param:q_2")
    add("CoolTauD", P.tau3, "f1", "param:tau3")
    add("CoolFW", P.f_W, "f1", "param:f_W")
    add("CoolFD", P.F_D, "f1", "param:F_D")
    add("CoolCthree", P.c3, "f1", "param:c3")
    add("CoolFP", P.F_P, "f1", "param:F_P")
    add("CoolAthree", P.A3, "f0", "param:A3")
    add("CoolHone", P.H4[0], "f0", "param:H4.0")
    add("CoolHtwo", P.H4[1], "f0", "param:H4.1")
    add("CoolHthree", P.H4[2], "f0", "param:H4.2")
    add("CoolHfour", P.H4[3], "f0", "param:H4.3")
    add("CoolKappaFour", P.kappa4, "f1", "param:kappa4")
    add("CoolBFour", P.B4, "f1", "param:B4")
    add("CoolAfive", P.A5, "f0", "param:A5")
    add("CoolPfiveZero", P.p05, "f3", "param:p05")
    add("CoolAlphaFive", P.alpha5, "f1", "param:alpha5")
    add("CoolMu", P.mu, "f1", "param:mu")
    add("CoolCfive", P.c5, "f1", "param:c5")
    # P1
    add("CoolZstar", d["Zstar"], "f4", "derived:Zstar")
    add("CoolPstar", d["Pstar"], "f4", "derived:Pstar")
    add("CoolProfit", d["Profit"], "f4", "derived:Profit")
    add("CoolCacrit", d["Cacrit"], "f1", "derived:Cacrit")
    add("CoolCacritInt", d["CacritInt"], "f1", "derived:CacritInt")
    add("CoolCapCf", d["CapCf"], "f1", "derived:CapCf")
    add("CoolUpperCf", d["UpperCf"], "f1", "derived:UpperCf")
    add("CoolLpzero", d["Lpzero"], "f1", "derived:Lpzero")
    add("CoolEtaL", d["EtaL"], "f1", "derived:EtaL")
    add("CoolProfitHigh", d["ProfitHigh"], "f3", "derived:ProfitHigh")
    add("CoolZstarHigh", d["ZstarHigh"], "f4", "derived:ZstarHigh")
    add("CoolCacritCap", d["CacritCap"], "f1", "derived:CacritCap")
    add("CoolZCap", d["ZCap"], "f2", "derived:ZCap")
    add("CoolCacritLsix", d["CacritLsix"], "f1", "derived:CacritLsix")
    add("CoolCacritLfour", d["CacritLfour"], "f1", "derived:CacritLfour")
    add("CoolCacritEta", d["CacritEta"], "f1", "derived:CacritEta")
    add("CoolCacritCf", d["CacritCf"], "f1", "derived:CacritCf")
    add("CoolPoneDev", d["PoneDev"], "f5", "derived:PoneDev")
    add("CoolPoneProfitDev", d["PoneProfitDev"], "f3", "derived:PoneProfitDev")
    # P2
    add("CoolTauStar", d["TauStar"], "f4", "derived:TauStar")
    add("CoolSurvStar", d["SurvStar"], "f4", "derived:SurvStar")
    add("CoolHarmStar", d["HarmStar"], "f4", "derived:HarmStar")
    add("CoolCostStar", d["CostStar"], "f4", "derived:CostStar")
    add("CoolACool", d["ACool"], "f1", "derived:ACool")
    add("CoolKappaBound", d["KappaBound"], "f4", "derived:KappaBound")
    add("CoolTauUncap", d["TauUncap"], "f4", "derived:TauUncap")
    add("CoolTauCapped", d["TauCapped"], "f2", "derived:TauCapped")
    add("CoolCostCapped", d["CostCapped"], "f2", "derived:CostCapped")
    add("CoolTauKzeroSix", d["TauKzeroSix"], "f3", "derived:TauKzeroSix")
    add("CoolTauKtwo", d["TauKtwo"], "f3", "derived:TauKtwo")
    add("CoolCostKtwo", d["CostKtwo"], "f2", "derived:CostKtwo")
    add("CoolHarmZero", d["HarmZero"], "f2", "derived:HarmZero")
    add("CoolHarmRed", d["HarmRed"], "f2", "derived:HarmRed")
    add("CoolHarmRedFrac", d["HarmRedFrac"], "f4", "derived:HarmRedFrac")
    add("CoolPtwoDev", d["PtwoDev"], "f5", "derived:PtwoDev")
    add("CoolPtwoCostDev", d["PtwoCostDev"], "f4", "derived:PtwoCostDev")
    # P3
    add("CoolSigmaW", d["SigmaW"], "f4", "derived:SigmaW")
    add("CoolSigmaD", d["SigmaD"], "f4", "derived:SigmaD")
    add("CoolSigmaP", d["SigmaP"], "f4", "derived:SigmaP")
    add("CoolFtotD", d["FtotD"], "f2", "derived:FtotD")
    add("CoolAWD", d["AWD"], "f1", "derived:AWD")
    add("CoolADP", d["ADP"], "f1", "derived:ADP")
    add("CoolAWP", d["AWP"], "f1", "derived:AWP")
    add("CoolKscale", d["Kscale"], "f4", "derived:Kscale")
    add("CoolAWDvuln", d["AWDvuln"], "f1", "derived:AWDvuln")
    add("CoolADPvuln", d["ADPvuln"], "f1", "derived:ADPvuln")
    add("CoolAWDyoung", d["AWDyoung"], "f1", "derived:AWDyoung")
    add("CoolADPyoung", d["ADPyoung"], "f1", "derived:ADPyoung")
    add("CoolAWDrho", d["AWDrho"], "f1", "derived:AWDrho")
    add("CoolADPrho", d["ADPrho"], "f1", "derived:ADPrho")
    add("CoolMenuGap", d["MenuGap"], "f1", "derived:MenuGap")
    add("CoolMenuGapRatio", d["MenuGapRatio"], "f3", "derived:MenuGapRatio")
    add("CoolConsLhs", d["ConsistencyLhs"], "f3", "derived:ConsistencyLhs")
    add("CoolConsRhs", d["ConsistencyRhs"], "f3", "derived:ConsistencyRhs")
    add("CoolFpcrit", d["Fpcrit"], "f3", "derived:Fpcrit")
    add("CoolCostBaseW", d["CostBaseW"], "f3", "derived:CostBaseW")
    add("CoolCostBaseD", d["CostBaseD"], "f3", "derived:CostBaseD")
    add("CoolCostBaseP", d["CostBaseP"], "f3", "derived:CostBaseP")
    add("CoolCompBaseD", d["CompBaseD"], "f4", "derived:CompBaseD")
    add("CoolCompBaseW", d["CompBaseW"], "f4", "derived:CompBaseW")
    add("CoolCompBaseP", d["CompBaseP"], "f4", "derived:CompBaseP")
    add("CoolAWDtauOne", d["AWDtauOne"], "f1", "derived:AWDtauOne")
    add("CoolADPtauOne", d["ADPtauOne"], "f1", "derived:ADPtauOne")
    add("CoolAWDtauFifteen", d["AWDtauFifteen"], "f1", "derived:AWDtauFifteen")
    add("CoolADPtauFifteen", d["ADPtauFifteen"], "f1", "derived:ADPtauFifteen")
    add("CoolAWDqC", d["AWDqC"], "f1", "derived:AWDqC")
    add("CoolADPqC", d["ADPqC"], "f1", "derived:ADPqC")
    add("CoolAWDboth", d["AWDboth"], "f1", "derived:AWDboth")
    add("CoolADPboth", d["ADPboth"], "f1", "derived:ADPboth")
    add("CoolPthreeDev", d["PthreeDev"], "f5", "derived:PthreeDev")
    add("CoolPthreeCostDev", d["PthreeCostDev"], "f4", "derived:PthreeCostDev")
    add("CoolPthreeWDev", d["PthreeWDev"], "f4", "derived:PthreeWDev")
    # P4
    add("CoolHcut", d["Hcut"], "f4", "derived:Hcut")
    add("CoolRstar", d["Rstar"], "f4", "derived:Rstar")
    add("CoolRunif", d["Runif"], "f4", "derived:Runif")
    add("CoolBaseline", d["Baseline"], "f1", "derived:Baseline")
    add("CoolRedTier", d["RedTier"], "f4", "derived:RedTier")
    add("CoolRedUnif", d["RedUnif"], "f4", "derived:RedUnif")
    add("CoolRedRatio", d["RedRatio"], "f4", "derived:RedRatio")
    add("CoolRedResidPct", d["RedResidPct"], "f1", "derived:RedResidPct")
    add("CoolRedRatioPct", d["RedRatioPct"], "f1", "derived:RedRatioPct")
    add("CoolEtaFour", d["EtaFour"], "f4", "derived:EtaFour")
    add("CoolXone", d["Xone"], "f4", "derived:Xone")
    add("CoolXtwo", d["Xtwo"], "f4", "derived:Xtwo")
    add("CoolXthree", d["Xthree"], "f4", "derived:Xthree")
    add("CoolXfour", d["Xfour"], "f1", "derived:Xfour")
    add("CoolBtwo", d["Btwo"], "f4", "derived:Btwo")
    add("CoolBthree", d["Bthree"], "f4", "derived:Bthree")
    add("CoolBfour", d["Bfour"], "f4", "derived:Bfour")
    add("CoolActiveN", d["ActiveN"], "f0", "derived:ActiveN")
    add("CoolPfourDev", d["PfourDev"], "f4", "derived:PfourDev")
    add("CoolPfourRelDev", d["PfourRelDev"], "f5", "derived:PfourRelDev")
    add("CoolPfourUnifDev", d["PfourUnifDev"], "f4", "derived:PfourUnifDev")
    # P5
    add("CoolTauStarFive", d["TauStar5"], "f4", "derived:TauStar5")
    add("CoolHotStar", d["HotStar"], "f4", "derived:HotStar")
    add("CoolFloor", d["Floor"], "f4", "derived:Floor")
    add("CoolFloorHarm", d["FloorHarm"], "f2", "derived:FloorHarm")
    add("CoolCostStarFive", d["CostStar5"], "f4", "derived:CostStar5")
    add("CoolTauMuZero", d["TauMuZero"], "f4", "derived:TauMuZero")
    add("CoolTauMuHalf", d["TauMuHalf"], "f4", "derived:TauMuHalf")
    add("CoolCostMuHalf", d["CostMuHalf"], "f3", "derived:CostMuHalf")
    add("CoolAlphaBound", d["AlphaBound"], "f4", "derived:AlphaBound")
    add("CoolTauAlphaPos", d["TauAlphaPos"], "f4", "derived:TauAlphaPos")
    add("CoolTauAlphaNeg", d["TauAlphaNeg"], "f4", "derived:TauAlphaNeg")
    add("CoolFloorHarmMuZero", d["FloorHarmMuZero"], "f1", "derived:FloorHarmMuZero")
    add("CoolPfiveDev", d["PfiveDev"], "f5", "derived:PfiveDev")
    add("CoolPfiveFloorDev", d["PfiveFloorDev"], "f5", "derived:PfiveFloorDev")
    add("CoolPfiveCostDev", d["PfiveCostDev"], "f4", "derived:PfiveCostDev")
    # counts, constants, hashes
    add("CoolNCond", d["NCond"], "f0", "derived:NCond")
    add("CoolNSeeds", d["NSeeds"], "f0", "derived:NSeeds")
    add("CoolBboot", d["Bboot"], "raw", "derived:Bboot")
    add("CoolMagents", d["Magents"], "raw", "derived:Magents")
    add("CoolNmicro", d["Nmicro"], "f0", "derived:Nmicro")
    add("CoolTlong", d["Tlong"], "f0", "derived:Tlong")
    add("CoolMattack", d["Mattack"], "raw", "derived:Mattack")
    add("CoolMreq", d["Mreq"], "raw", "derived:Mreq")
    add("CoolMharm", d["Mharm"], "raw", "derived:Mharm")
    add("CoolNcondPone", d["NcondPone"], "f0", "derived:NcondPone")
    add("CoolNcondPtwo", d["NcondPtwo"], "f0", "derived:NcondPtwo")
    add("CoolNcondPthree", d["NcondPthree"], "f0", "derived:NcondPthree")
    add("CoolNcondPfour", d["NcondPfour"], "f0", "derived:NcondPfour")
    add("CoolNcondPfive", d["NcondPfive"], "f0", "derived:NcondPfive")
    add("CoolResSha", d["ResSha"], "raw", "derived:ResSha")
    add("CoolResShaFull", d["ResShaFull"], "raw", "derived:ResShaFull")
    add("CoolShabits", d["Shabits"], "f0", "derived:Shabits")
    add("CoolVerifChecks", d["VerifChecks"], "f0", "verif:n_checks")
    add("CoolVerifGroups", d["VerifGroups"], "f0", "verif:n_groups")
    add("CoolVerifFail", d["VerifFail"], "f0", "verif:n_fail")
    add("CoolVerifWorst", d["VerifWorst"], "g2", "verif:worst_residual")
    add("CoolNBib", d["NBib"], "f0", "bib:n_entries")
    add("CoolNBibArxiv", d["NBibArxiv"], "f0", "bib:n_arxiv")
    add("CoolNBibDoi", d["NBibDoi"], "f0", "bib:n_doi")
    add("CoolNBibMatched", d["NBibMatched"], "f0", "bib:n_matched")
    add("CoolNBibCited", d["NBibCited"], "f0", "bib:n_cited")
    add("CoolNTables", d["NTables"], "f0", "derived:NTables")
    add("CoolNFigs", d["NFigs"], "f0", "derived:NFigs")
    add("CoolNFormClaims", d["NFormClaims"], "f0", "derived:NFormClaims")
    add("CoolNTests", d["NTests"], "f0", "derived:NTests")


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


def _cond_ids(res: Dict, group: str) -> List[str]:
    return [cid for cid, c in res["conditions"].items() if c["group"] == group]


def build_tables(res: Dict, verif: Dict, bib: Dict) -> List[str]:
    os.makedirs(TABDIR, exist_ok=True)
    d = derived(res, verif, bib)
    conds = res["conditions"]
    names: List[str] = []

    # 1. parameters
    rows = [
        ["Attacker (P1)", "$L=\\CoolL$", "$p_0=\\CoolPzero$", "$\\eta=\\CoolEta$",
         "$c_f=\\CoolCf$, $c_a=\\CoolCa$"],
        ["Cooling (P2)", "$A=\\CoolAtwo$", "$\\kappa=\\CoolKappa$", "$c=\\CoolCtwo$",
         "$\\tau_{\\max}=\\CoolTaumax$"],
        ["Cooling rates", "$\\alpha=\\CoolAlpha$", "$\\beta=\\CoolBeta$", "", ""],
        ["Menu (P3)", "$\\rho=\\CoolRho$, $\\theta=\\CoolTheta$", "$p_0=\\CoolPthreeZero$",
         "$\\eta_W=\\CoolEtaW$, $q_C=\\CoolQC$", "$q_1=\\CoolQone$, $q_2=\\CoolQtwo$"],
        ["Menu frictions", "$\\tau=\\CoolTauD$", "$c=\\CoolCthree$",
         "$f_W=\\CoolFW$, $F_D=\\CoolFD$", "$F_P=\\CoolFP$, $A=\\CoolAthree$"],
        ["Tiers (P4)", "$h=(\\CoolHone,\\CoolHtwo,\\CoolHthree,\\CoolHfour)$",
         "$\\kappa=\\CoolKappaFour$", "$B=\\CoolBFour$", ""],
        ["Re-engagement (P5)", "$A=\\CoolAfive$", "$p_0=\\CoolPfiveZero$",
         "$\\alpha=\\CoolAlphaFive$, $\\mu=\\CoolMu$", "$c=\\CoolCfive$"],
    ]
    names.append("tab_params.tex")
    open(os.path.join(TABDIR, "tab_params.tex"), "w").write(_table(
        "Baseline parameters of the five models (Study 22). All values are illustrative "
        "settings, not estimates of any real system.", "tab:params", "lllll",
        ["Block", "Parameter 1", "Parameter 2", "Parameter 3", "Parameter 4"], rows))

    # 2. P1 attack conditions
    rows = []
    for cid in _cond_ids(res, "P1"):
        c = conds[cid]
        h, t, m = c["hyper"], c["theory"], c["meas"]
        rows.append([cid.replace("_", "\\_"), "%.0f" % h["L"], "%.2f" % h["eta"],
                     "%.0f" % h["cf"], "%.0f" % h["ca"], "%.4f" % t["z_star"],
                     "yes" if t["enters"] > 0.5 else "no",
                     "%.4f" % t["success_rate"], "%.4f" % m["success_rate"]["mean"],
                     "%.4f" % t["profit"], "%.4f" % m["profit"]["mean"]])
    names.append("tab_p1_attack.tex")
    open(os.path.join(TABDIR, "tab_p1_attack.tex"), "w").write(_table(
        "P1 attacker entry (environment B, $\\CoolNSeeds$ seeds $\\times$ \\CoolMattack{} "
        "targets): loss $L$, personalization gain $\\eta$, fixed cost $c_f$, AI cost scale "
        "$c_a$, optimal intensity $z^{\\star}$, entry flag, success probability $p(z)$ and "
        "profit per target (theory and simulation). Maximum success-rate deviation "
        "$\\CoolPoneDev$; maximum profit deviation $\\CoolPoneProfitDev$.", "tab:p1attack",
        "lcccccccccc",
        ["Condition", "$L$", "$\\eta$", "$c_f$", "$c_a$", "$z^{\\star}$", "entry",
         "$p^{\\star}$ th.", "sim.", "$\\Pi^{\\star}$ th.", "sim."], rows,
        size="\\scriptsize",
        note="For non-entry rows $z^{\\star}=0$: the attacker stays out (an exact tie at "
             "$c_a=c_a^{\\rm crit}$ is treated as no entry), so the conditional maximiser "
             "$\\min\\{1,\\eta L/c_a\\}$ is not chosen. The $\\Pi^{\\star}$ th. column is the "
             "chosen payoff $\\max\\{0,\\Pi^{\\star}(c_a)\\}$ (0 for non-entry rows); the "
             "conditional maximised profit before the stay-out option can be negative "
             "(e.g. $\\CoolProfitHigh$ at $c_a=120$)."))

    # 3. P2 cooling conditions
    rows = []
    for cid in _cond_ids(res, "P2"):
        c = conds[cid]
        h, t, m = c["hyper"], c["theory"], c["meas"]
        rows.append([cid.replace("_", "\\_"), "%.0f" % h["A"], "%.3f" % h["p0"],
                     "%.2f" % h["kappa"], "%.1f" % h["c"], "%.1f" % h["tau_max"],
                     "%.4f" % t["tau_star"], "yes" if t["capped"] > 0.5 else "no",
                     "%.4f" % t["survival"], "%.4f" % m["hot_frac"]["mean"],
                     "%.3f" % t["cost"], "%.3f" % m["cost"]["mean"]])
    names.append("tab_p2_cooling.tex")
    open(os.path.join(TABDIR, "tab_p2_cooling.tex"), "w").write(_table(
        "P2 cooling delay (environment A, $\\CoolNSeeds$ seeds $\\times$ \\CoolMagents{} "
        "victims $\\times$ \\CoolNmicro{} micro-steps): amount $A$, baseline compliance $p_0$, "
        "effective decay $\\kappa$, friction $c$, delay cap $\\tau_{\\max}$, optimal delay "
        "$\\tau^{\\star}$, cap flag, survival $e^{-\\kappa\\tau^{\\star}}$ (theory and "
        "simulated hot fraction) and social cost $C^{\\star}$ (theory and simulation). "
        "Maximum hot-fraction deviation $\\CoolPtwoDev$; cost deviation "
        "$\\CoolPtwoCostDev$.", "tab:p2cooling", "lccccccccccc",
        ["Condition", "$A$", "$p_0$", "$\\kappa$", "$c$", "$\\tau_{\\max}$",
         "$\\tau^{\\star}$", "cap", "surv. th.", "sim.", "$C^{\\star}$ th.", "sim."], rows,
        size="\\scriptsize"))

    # 4. P3 menu conditions
    rows = []
    for cid in _cond_ids(res, "P3"):
        c = conds[cid]
        h, t, m = c["hyper"], c["theory"], c["meas"]
        rows.append([cid.replace("_", "\\_"), "%.0f" % h["A"], "%.2f" % h["rho"],
                     "%.1f" % h["theta"], "%.1f" % h["tau"], "%.4f" % t["sigma_D"],
                     "%.1f" % t["A_WD"], "%.1f" % t["A_DP"], t["chosen"],
                     "%.4f" % t["compliance_chosen"],
                     "%.4f" % m["compliance_chosen"]["mean"]])
    names.append("tab_p3_menu.tex")
    open(os.path.join(TABDIR, "tab_p3_menu.tex"), "w").write(_table(
        "P3 protocol menu (environment B, $\\CoolNSeeds$ seeds $\\times$ \\CoolMreq{} "
        "requests): amount $A$, fraud prior $\\rho$, vulnerability $\\theta$, delay $\\tau$, "
        "delay-confirmation multiplier $\\sigma_D$, switch amounts $A_{WD}$ and $A_{DP}$, "
        "chosen protocol, and conditional compliance probability (theory and simulation). "
        "Maximum compliance deviation $\\CoolPthreeDev$; chosen-cost deviation "
        "$\\CoolPthreeCostDev$; warning-baseline cost deviation $\\CoolPthreeWDev$.", "tab:p3menu",
        "l" + "c" * 9 + "l",
        ["Condition", "$A$", "$\\rho$", "$\\theta$", "$\\tau$", "$\\sigma_D$", "$A_{WD}$",
         "$A_{DP}$", "choice", "compl. th.", "sim."], rows, size="\\scriptsize"))

    # 5. P3 switching scenarios
    rows = []
    for cid, label in (("p3_A3000", "baseline"), ("p3_rho10", "high risk $\\rho=0.10$"),
                       ("p3_rho02", "low risk $\\rho=0.02$"),
                       ("p3_theta16", "vulnerable $\\theta=1.6$"),
                       ("p3_theta06", "low vulnerability $\\theta=0.6$"),
                       ("p3_tau1", "short delay $\\tau=1.0$"),
                       ("p3_tau15", "medium delay $\\tau=1.5$"),
                       ("p3_qC50", "strong confirmation $q_C=0.50$"),
                       ("p3_rho10_theta15", "high risk, vulnerable")):
        t = conds[cid]["theory"]
        rows.append([label, "%.1f" % t["A_WD"], "%.1f" % t["A_DP"], "%.1f" % t["A_WP"],
                     t["chosen"] + " at $A=\\CoolAthree$"])
    names.append("tab_menu_switch.tex")
    open(os.path.join(TABDIR, "tab_menu_switch.tex"), "w").write(_table(
        "P3 switch amounts across risk, vulnerability and delay scenarios ($p_0=\\CoolPthreeZero$, "
        "$\\eta_W=\\CoolEtaW$, $q_C=\\CoolQC$, $q_1=\\CoolQone$, $q_2=\\CoolQtwo$, "
        "$f_W=\\CoolFW$, $F_D=\\CoolFD$, $c=\\CoolCthree$, $F_P=\\CoolFP$). Higher risk and "
        "higher vulnerability lower every switch amount; the chosen protocol at "
        "$A=\\CoolAthree$ is shown in the last column.", "tab:menuswitch", "lcccc",
        ["Scenario", "$A_{WD}$", "$A_{DP}$", "$A_{WP}$", "choice at baseline $A$"], rows))

    # 6. P4 tiers
    rows = []
    for cid in _cond_ids(res, "P4"):
        c = conds[cid]
        h, t, m = c["hyper"], c["theory"], c["meas"]
        rows.append([cid.replace("_", "\\_"), "%.1f" % h["B"], "%.1f" % h["kappa"],
                     "%.3f" % t["h_cut"],
                     "%.3f" % t["x"][0], "%.3f" % t["x"][1], "%.3f" % t["x"][2],
                     "%.3f" % t["x"][3], "%.3f" % t["residual"],
                     "%.3f" % m["harm"]["mean"], "%.3f" % t["uniform_residual"]])
    names.append("tab_p4_alloc.tex")
    open(os.path.join(TABDIR, "tab_p4_alloc.tex"), "w").write(_table(
        "P4 risk/age-tier allocation (environment B, $\\CoolNSeeds$ seeds $\\times$ "
        "\\CoolMharm{} draws per tier): budget $B$, curvature $\\kappa$, cutoff "
        "$h_{\\rm cut}$, optimal allocation $x^{\\star}$, residual $R^{\\star}$ (theory and "
        "simulation) and tier-blind uniform residual $R_{\\rm unif}$. Baseline harms "
        "$h=(\\CoolHone,\\CoolHtwo,\\CoolHthree,\\CoolHfour)$ except \\texttt{p4\\_alt} "
        "$(100,50,50,20)$ and \\texttt{p4\\_flat} $(30,30,30,30)$. Maximum absolute deviation "
        "$\\CoolPfourDev$ (relative $\\CoolPfourRelDev$); uniform deviation "
        "$\\CoolPfourUnifDev$.", "tab:p4alloc", "lcccccccccc",
        ["Condition", "$B$", "$\\kappa$", "$h_{\\rm cut}$", "$x_1$", "$x_2$", "$x_3$", "$x_4$",
         "$R^{\\star}$ th.", "$R^{\\star}$ sim.", "$R_{\\rm unif}$"], rows, size="\\scriptsize"))

    # 7. P5 re-engagement
    rows = []
    for cid in _cond_ids(res, "P5"):
        c = conds[cid]
        h, t, m = c["hyper"], c["theory"], c["meas"]
        rows.append([cid.replace("_", "\\_"), "%.0f" % h["A"], "%.2f" % h["alpha"],
                     "%.2f" % h["mu"], "%.1f" % h["c"], "%.4f" % t["tau_star"],
                     "%.4f" % t["hot"], "%.4f" % m["hot_frac"]["mean"],
                     "%.4f" % t["floor"], "%.4f" % m["hot_floor"]["mean"],
                     "%.3f" % t["cost"], "%.3f" % m["cost"]["mean"]])
    names.append("tab_p5_reengage.tex")
    open(os.path.join(TABDIR, "tab_p5_reengage.tex"), "w").write(_table(
        "P5 re-engagement (environment A, $\\CoolNSeeds$ seeds $\\times$ \\CoolMagents{} "
        "victims): amount $A$, decay $\\alpha$, re-heating $\\mu$, friction $c$, optimal "
        "delay $\\tau^{\\star}$, hot probability at $\\tau^{\\star}$ (theory and simulation), "
        "long-run floor $\\mu/(\\alpha+\\mu)$ (theory and simulation at horizon "
        "\\CoolTlong) and social cost. Maximum hot deviation $\\CoolPfiveDev$; floor "
        "deviation $\\CoolPfiveFloorDev$; cost deviation $\\CoolPfiveCostDev$.",
        "tab:p5reengage", "lccccccccccc",
        ["Condition", "$A$", "$\\alpha$", "$\\mu$", "$c$", "$\\tau^{\\star}$",
         "$P_{\\rm hot}$ th.", "sim.", "$P_{\\rm floor}$ th.", "sim.", "$C$ th.", "sim."],
        rows, size="\\scriptsize"))

    # 8. verification groups
    rows = []
    for gname, g in verif["groups"].items():
        rows.append([gname.replace("_", "\\_"), "%d" % g["checks"], "%d" % g["n_fail"],
                     "%.2e" % g["max_residual"]])
    names.append("tab_verify.tex")
    open(os.path.join(TABDIR, "tab_verify.tex"), "w").write(_table(
        "Independent-route numerical verification: \\CoolVerifGroups{} groups, "
        "\\CoolVerifChecks{} checks, \\CoolVerifFail{} failures, largest residual "
        "$\\CoolVerifWorst$. Every proposition parameter has a finite-difference sign check "
        "and every boundary is sampled on both sides.", "tab:verify", "lccc",
        ["Group", "Checks", "Fails", "Max residual"], rows))

    # 9. simulation summary
    rows = [
        ["P1 (attack entry)", "\\CoolNcondPone", "max success-rate deviation",
         "\\CoolPoneDev"],
        ["P2 (cooling)", "\\CoolNcondPtwo", "max hot-fraction deviation", "\\CoolPtwoDev"],
        ["P3 (menu)", "\\CoolNcondPthree", "max compliance deviation", "\\CoolPthreeDev"],
        ["P4 (tiers)", "\\CoolNcondPfour", "max absolute harm deviation", "\\CoolPfourDev"],
        ["P5 (re-engagement)", "\\CoolNcondPfive", "max hot-fraction deviation", "\\CoolPfiveDev"],
        ["Total", "\\CoolNCond", "--", "--"],
    ]
    names.append("tab_sim_summary.tex")
    open(os.path.join(TABDIR, "tab_sim_summary.tex"), "w").write(_table(
        "Simulation summary: \\CoolNCond{} conditions $\\times$ \\CoolNSeeds{} seeds across "
        "two CPU environments, maximum absolute deviation of the simulated mean from the "
        "closed form by group. P1 profit deviation $\\CoolPoneProfitDev$; P2 cost deviation "
        "$\\CoolPtwoCostDev$; P3 chosen-cost deviation $\\CoolPthreeCostDev$; P4 relative "
        "deviation $\\CoolPfourRelDev$; P5 floor deviation $\\CoolPfiveFloorDev$ and cost "
        "deviation $\\CoolPfiveCostDev$.", "tab:simsummary", "llcc",
        ["Group", "Conditions", "Metric", "Max deviation"], rows))

    # 10. P1 threshold regimes
    rows = [
        ["\\CoolLpzero", "$c_f\\le Lp_0$", "all $c_a>0$", "entry always"],
        ["\\CoolCf", "interior", "\\CoolCacrit", "\\CoolZstar"],
        ["\\CoolCapCf", "boundary $Lp_0+\\eta L/2$", "\\CoolEtaL", "cap just binds"],
        ["40", "cap", "\\CoolCacritCap", "\\CoolZCap"],
        ["\\CoolUpperCf", "upper $L(p_0+\\eta)$", "no entry", "--"],
        ["\\CoolCacritLsix", "interior, $L=600$", "$c_a^{\\rm crit}$", "higher loss"],
        ["\\CoolCacritLfour", "interior, $L=400$", "$c_a^{\\rm crit}$", "lower loss"],
    ]
    names.append("tab_p1_threshold.tex")
    open(os.path.join(TABDIR, "tab_p1_threshold.tex"), "w").write(_table(
        "P1 entry-threshold regimes: fixed cost $c_f$ against $Lp_0=\\CoolLpzero$, "
        "$Lp_0+\\eta L/2=\\CoolCapCf$ and $L(p_0+\\eta)=\\CoolUpperCf$ at baseline "
        "$L=\\CoolL$, $p_0=\\CoolPzero$, $\\eta=\\CoolEta$ (except the $L=600$ and $L=400$ rows).",
        "tab:p1threshold", "lcll", ["$c_f$ / case", "regime", "$c_a^{\\rm crit}$ or level", "note"],
        rows))

    if len(names) != N_TABLES:
        raise RuntimeError("expected %d tables, built %d" % (N_TABLES, len(names)))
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

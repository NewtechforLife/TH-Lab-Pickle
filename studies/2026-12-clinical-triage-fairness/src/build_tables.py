"""Generate paper/macros.tex, paper/tables/*.tex and results/macro_claims.json from
results/triage_results.json, results/theory_verification.json and
results/bib_verification.json (Study 26).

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

RESULTS = os.path.join(ROOT, "results", "triage_results.json")
VERIF = os.path.join(ROOT, "results", "theory_verification.json")
BIBV = os.path.join(ROOT, "results", "bib_verification.json")
CLAIMS = os.path.join(ROOT, "results", "macro_claims.json")
PAPER = os.path.join(ROOT, "paper")
TABDIR = os.path.join(PAPER, "tables")
MACROS = os.path.join(PAPER, "macros.tex")

P = th.P
FIG_NAMES = ["fig1_fatigue.png", "fig2_equity.png", "fig3_ladder.png", "fig4_review.png"]
N_TABLES = 9
BOUNDARY_TOL = 1e-12

_macros: Dict[str, str] = {}
_claims: List[List[str]] = []


def fmt_val(v, fmt: str) -> str:
    if v is None:
        return "--"
    if isinstance(v, str):
        return v
    if fmt == "f0":
        return "%d" % int(round(float(v)))
    if fmt == "f1":
        return "%.1f" % float(v)
    if fmt == "f2":
        return "%.2f" % float(v)
    if fmt == "f3":
        return "%.3f" % float(v)
    if fmt == "f4":
        return "%.4f" % float(v)
    if fmt == "f5":
        return "%.5f" % float(v)
    if fmt == "f6":
        return "%.6f" % float(v)
    if fmt == "g2":
        return "%.2g" % float(v)
    if fmt == "g3":
        return "%.3g" % float(v)
    if fmt == "raw":
        return str(v)
    raise ValueError(fmt)


def add(name: str, value, fmt: str, spec: str) -> None:
    if not name.isalpha():
        raise ValueError("macro name must be letters only: %s" % name)
    _macros[name] = fmt_val(value, fmt)
    _claims.append([name, spec, fmt])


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
        return verif["groups"][key]["checks"]
    if spec.startswith("bib:"):
        return bib[spec.split(":", 1)[1]]
    if spec.startswith("derived:"):
        return derived(res, verif, bib)[spec.split(":", 1)[1]]
    raise ValueError(spec)


def _cond(res: Dict, cid: str) -> Dict:
    return res["conditions"][cid]


def _tv(res: Dict, cid: str, field: str):
    return _cond(res, cid)["theory"][field]


# ---------------------------------------------------------------------------
# derived quantities
# ---------------------------------------------------------------------------
def derived(res: Dict, verif: Dict, bib: Dict) -> Dict:
    d: Dict = {}
    conds = res["conditions"]

    # ---- P1 baseline and examples ----
    d["Zed"] = th.p1_z(P.L1, P.p1, P.beta1, P.c1)
    d["TauStar"] = th.p1_t_star(P.L1, P.p1, P.beta1, P.c1)
    d["TauCap"] = th.p1_t_cap(P.p1, P.kappa1)
    d["TauOpt"] = th.p1_t_opt(P.L1, P.p1, P.beta1, P.c1, P.kappa1)
    d["CostStar"] = th.p1_cost_star(P.L1, P.p1, P.beta1, P.c1)
    d["CostOpt"] = th.p1_cost_opt(P.L1, P.p1, P.beta1, P.c1, P.kappa1)
    d["CostZero"] = P.c1 * (1.0 - P.p1)
    d["NB"] = th.p1_nb(P.L1, P.p1, P.beta1, P.c1, P.kappa1)
    d["NBUncon"] = th.p1_nb_unconstrained(P.L1, P.p1, P.beta1, P.c1)
    d["NBBind"] = th.p1_nb_binding(P.L1, P.p1, P.beta1, P.c1, P.kappa1)
    d["KapStar"] = th.p1_kappa_star(P.L1, P.p1, P.beta1, P.c1)
    d["TPRStar"] = th.p1_tpr(d["TauStar"], P.beta1)
    d["FNRStar"] = th.p1_fnr(d["TauStar"], P.beta1)
    d["FPRStar"] = th.p1_fpr(d["TauStar"])
    d["TPROpt"] = th.p1_tpr(d["TauOpt"], P.beta1)
    d["FNROpt"] = th.p1_fnr(d["TauOpt"], P.beta1)
    d["FPROpt"] = th.p1_fpr(d["TauOpt"])
    d["ZedPtwenty"] = _tv(res, "p1_p020", "z")
    d["TauPtwenty"] = _tv(res, "p1_p020", "t_opt")
    d["TauPten"] = _tv(res, "p1_p010", "t_star")
    d["TauPtwo"] = _tv(res, "p1_p002", "t_star")
    d["NBPtwo"] = _tv(res, "p1_p002", "nb")
    d["TauLfifty"] = _tv(res, "p1_L50", "t_star")
    d["NBLfifty"] = _tv(res, "p1_L50", "nb")
    d["TauLtwohundred"] = _tv(res, "p1_L200", "t_star")
    d["TauLthreehundred"] = _tv(res, "p1_L300", "t_opt")
    d["ZedLthreehundred"] = _tv(res, "p1_L300", "z")
    d["TauCthree"] = _tv(res, "p1_c3", "t_star")
    d["TauCtwelve"] = _tv(res, "p1_c12", "t_star")
    d["NBCtwelve"] = _tv(res, "p1_c12", "nb")
    d["TauBfast"] = _tv(res, "p1_bfast", "t_star")
    d["TauBetaZeroThree"] = _tv(res, "p1_beta03", "t_star")
    d["TauBetaZeroSeven"] = _tv(res, "p1_beta07", "t_star")
    d["TauBetaZeroEightFive"] = _tv(res, "p1_beta085", "t_star")
    d["NBBetaZeroSeven"] = _tv(res, "p1_beta07", "nb")
    d["TauKapZeroFive"] = _tv(res, "p1_kappa005", "t_opt")
    d["CostOptKapZeroFive"] = _tv(res, "p1_kappa005", "cost_opt")
    d["NBBindKapZeroFive"] = _tv(res, "p1_kappa005", "nb_binding")
    d["TauKapZeroTwoFive"] = _tv(res, "p1_kappa025", "t_opt")
    d["NBSlack"] = _tv(res, "p1_kappa025", "nb")
    d["TauKapZeroSix"] = _tv(res, "p1_kappa060", "t_opt")
    d["TauMixA"] = _tv(res, "p1_mixA", "t_opt")
    d["TauMixB"] = _tv(res, "p1_mixB", "t_opt")
    d["TauMixC"] = _tv(res, "p1_mixC", "t_opt")
    d["NBMixA"] = _tv(res, "p1_mixA", "nb")
    d["NBMixC"] = _tv(res, "p1_mixC", "nb")
    d["TauPhiOneOneZero"] = _tv(res, "p1_phi110", "t_opt")

    # ---- P2 baseline and examples ----
    d["KappaV"] = th.p2_kappa_V(P.beta2, P.delta2)
    d["ZM"] = th.p2_group_z(P.L2, P.pM2, P.beta2, P.c2, 1.0)
    d["ZV"] = th.p2_group_z(P.L2, P.pV2, P.beta2, P.c2, d["KappaV"])
    d["TM"] = th.p2_t_group(P.L2, P.pM2, P.beta2, P.c2, 1.0)
    d["TV"] = th.p2_t_group(P.L2, P.pV2, P.beta2, P.c2, d["KappaV"])
    d["TBar"] = th.p2_t_bar(P.L2, P.beta2, P.c2, P.piV2, P.pM2, P.pV2, P.delta2)
    d["TEqV"] = th.p2_t_equal_fnr(d["TM"], P.delta2)
    d["TMDiffDelta"] = d["TM"] - P.delta2
    d["ResidGap"] = th.p2_residual_gap(d["TM"], P.beta2, P.delta2)
    d["FNRMBar"] = 1.0 - math.exp(-P.beta2 * d["TBar"])
    d["FNRVBar"] = 1.0 - d["KappaV"] * math.exp(-P.beta2 * d["TBar"])
    d["GapBar"] = th.p2_fnr_gap(P.beta2, P.delta2, d["TBar"])
    d["GapZero"] = 1.0 - d["KappaV"]
    d["FNRSepM"] = 1.0 - math.exp(-P.beta2 * d["TM"])
    d["FNRSepV"] = 1.0 - d["KappaV"] * math.exp(-P.beta2 * d["TV"])
    d["CM"] = th.p2_cost_group_star(P.L2, P.pM2, P.beta2, P.c2, 1.0)
    d["CV"] = th.p2_cost_group_star(P.L2, P.pV2, P.beta2, P.c2, d["KappaV"])
    d["SepCost"] = th.p2_sep_cost_star(P.L2, P.beta2, P.c2, P.piV2, P.pM2, P.pV2, P.delta2)
    d["CommonCost"] = th.p2_common_cost_star(P.L2, P.beta2, P.c2, P.piV2, P.pM2, P.pV2, P.delta2)
    d["CostDiff"] = d["CommonCost"] - d["SepCost"]
    d["TBeV"] = th.p2_t_be_V(P.L2, P.pV2, P.beta2, P.c2, P.delta2)
    d["NBVBar"] = th.p2_nb_V(P.L2, P.pV2, P.beta2, P.c2, P.delta2, d["TBar"])
    d["NBVStar"] = th.p2_nb_V(P.L2, P.pV2, P.beta2, P.c2, P.delta2, d["TV"])
    d["PBar"] = th.p2_pbar(P.piV2, P.pM2, P.pV2)
    d["PEff"] = th.p2_peff(P.piV2, P.pM2, P.pV2, d["KappaV"])
    d["ZBar"] = th.p2_z_bar(P.L2, P.beta2, P.c2, P.piV2, P.pM2, P.pV2, P.delta2)
    d["FPRBar"] = math.exp(-d["TBar"])
    d["KappaVTwoFive"] = _tv(res, "p2_noise25", "kappaV")
    d["TBarNoiseTwoFive"] = _tv(res, "p2_noise25", "t_bar")
    d["TBeVNoiseTwoFive"] = _tv(res, "p2_noise25", "t_be_V")
    d["NBVNoiseTwoFive"] = _tv(res, "p2_noise25", "nb_V_bar")
    d["GapNoiseTwoFive"] = _tv(res, "p2_noise25", "gap_bar")
    d["TVNoiseTwoFive"] = _tv(res, "p2_noise25", "tV")
    d["CostDiffNoiseTwoFive"] = _tv(res, "p2_noise25", "cost_diff")
    d["TBarNoiseTwo"] = _tv(res, "p2_noise20", "t_bar")
    d["TBeVNoiseTwo"] = _tv(res, "p2_noise20", "t_be_V")
    d["NBVNoiseTwo"] = _tv(res, "p2_noise20", "nb_V_bar")
    d["GapNoiseTwo"] = _tv(res, "p2_noise20", "gap_bar")
    d["TVNoiseTwo"] = _tv(res, "p2_noise20", "tV")
    d["TBarNoiseOne"] = _tv(res, "p2_noise10", "t_bar")
    d["GapNoiseOne"] = _tv(res, "p2_noise10", "gap_bar")
    d["TBarNoiseHalf"] = _tv(res, "p2_noise05", "t_bar")
    d["GapNoiseHalf"] = _tv(res, "p2_noise05", "gap_bar")
    d["TBarNoiseZero"] = _tv(res, "p2_noise00", "t_bar")
    d["CostDiffNoiseZero"] = _tv(res, "p2_noise00", "cost_diff")
    d["GapNoiseZero"] = _tv(res, "p2_noise00", "gap_bar")
    d["TVBetaZeroSeven"] = _tv(res, "p2_beta07", "tV")
    d["TBeVBetaZeroSeven"] = _tv(res, "p2_beta07", "t_be_V")
    d["NBVBetaZeroSeven"] = _tv(res, "p2_beta07", "nb_V_bar")
    d["CostDiffBetaZeroSeven"] = _tv(res, "p2_beta07", "cost_diff")
    d["TBarBetaZeroThree"] = _tv(res, "p2_beta03", "t_bar")
    d["TBarBetaZeroSeven"] = _tv(res, "p2_beta07", "t_bar")
    d["TVPrevVZeroThree"] = _tv(res, "p2_prevV03", "tV")
    d["NBVPrevVZeroThree"] = _tv(res, "p2_prevV03", "nb_V_bar")
    d["TBeVPrevVZeroThree"] = _tv(res, "p2_prevV03", "t_be_V")
    d["CostDiffPrevVZeroThree"] = _tv(res, "p2_prevV03", "cost_diff")
    d["TBarPrevMTen"] = _tv(res, "p2_prevM10", "t_bar")
    d["NBVPrevMTen"] = _tv(res, "p2_prevM10", "nb_V_bar")
    d["CostDiffPrevMTen"] = _tv(res, "p2_prevM10", "cost_diff")
    d["TMPrevMTen"] = _tv(res, "p2_prevM10", "tM")
    d["TBarPiZeroOne"] = _tv(res, "p2_pi01", "t_bar")
    d["NBVPiZeroOne"] = _tv(res, "p2_pi01", "nb_V_bar")
    d["TBarPiZeroFive"] = _tv(res, "p2_pi05", "t_bar")
    d["CostDiffPiZeroFive"] = _tv(res, "p2_pi05", "cost_diff")
    d["TBarLfifty"] = _tv(res, "p2_L50", "t_bar")
    d["TBarLtwohundred"] = _tv(res, "p2_L200", "t_bar")
    d["TMLtwohundred"] = _tv(res, "p2_L200", "tM")
    d["TVLtwohundred"] = _tv(res, "p2_L200", "tV")
    d["TVLfifty"] = _tv(res, "p2_L50", "tV")
    d["CostDiffMixB"] = _tv(res, "p2_mixB", "cost_diff")
    d["GapMixB"] = _tv(res, "p2_mixB", "gap_bar")
    d["TBarMixB"] = _tv(res, "p2_mixB", "t_bar")
    d["NBVMixB"] = _tv(res, "p2_mixB", "nb_V_bar")
    d["TBarMixA"] = _tv(res, "p2_mixA", "t_bar")
    d["CostDiffMixA"] = _tv(res, "p2_mixA", "cost_diff")
    d["TVMixA"] = _tv(res, "p2_mixA", "tV")
    d["TMMixA"] = _tv(res, "p2_mixA", "tM")

    # ---- P3 ----
    t3 = th.p3_thresholds(P.L3, P.cn3, P.sn3, P.cp3, P.sp3, P.cd3)
    d["RhoOne"] = t3["rho1"]
    d["RhoTwo"] = t3["rho2"]
    d["RhoThree"] = t3["rho3"]
    d["ROne"] = t3["r01"]
    d["RTwo"] = t3["r12"]
    d["RThree"] = t3["r23"]
    lad = th.p3_ladder(P.L3, P.cn3, P.sn3, P.cp3, P.sp3, P.cd3)
    d["PopCost"] = lad["pop_cost"]
    for k in range(4):
        d["Share%d" % k] = lad["shares"][k] if k < len(lad["shares"]) else 0.0
    d["ROneLOneHundred"] = _tv(res, "p3_L100", "r01")
    d["RTwoLOneHundred"] = _tv(res, "p3_L100", "r12")
    d["RThreeLOneHundred"] = _tv(res, "p3_L100", "r23")
    d["PopCostLOneHundred"] = _tv(res, "p3_L100", "pop_cost")
    d["ROneLFifty"] = _tv(res, "p3_L50", "r01")
    d["RTwoLFifty"] = _tv(res, "p3_L50", "r12")
    d["PopCostLFifty"] = _tv(res, "p3_L50", "pop_cost")
    d["ROneLSixhundred"] = _tv(res, "p3_L600", "r01")
    d["RTwoLSixhundred"] = _tv(res, "p3_L600", "r12")
    d["RThreeLSixhundred"] = _tv(res, "p3_L600", "r23")
    d["PopCostLSixhundred"] = _tv(res, "p3_L600", "pop_cost")
    d["ShareThreeLSixhundred"] = _tv(res, "p3_L600", "band_share_3")
    d["ROneCnEight"] = _tv(res, "p3_cn8", "r01")
    d["RTwoCnEight"] = _tv(res, "p3_cn8", "r12")
    d["PopCostCnEight"] = _tv(res, "p3_cn8", "pop_cost")
    d["ROneCnTwentyfour"] = _tv(res, "p3_cn24", "r01")
    d["RTwoCnTwentyfour"] = _tv(res, "p3_cn24", "r12")
    d["PopCostCnTwentyfour"] = _tv(res, "p3_cn24", "pop_cost")
    d["ROneSnFive"] = _tv(res, "p3_sn05", "r01")
    d["RTwoSnFive"] = _tv(res, "p3_sn05", "r12")
    d["PopCostSnFive"] = _tv(res, "p3_sn05", "pop_cost")
    d["ROneSnSeven"] = _tv(res, "p3_sn07", "r01")
    d["RTwoSnSeven"] = _tv(res, "p3_sn07", "r12")
    d["PopCostSnSeven"] = _tv(res, "p3_sn07", "pop_cost")
    d["RTwoCpThirty"] = _tv(res, "p3_cp30", "r12")
    d["RThreeCpThirty"] = _tv(res, "p3_cp30", "r23")
    d["PopCostCpThirty"] = _tv(res, "p3_cp30", "pop_cost")
    d["RTwoCpFortyeight"] = _tv(res, "p3_cp48", "r12")
    d["RThreeCpFortyeight"] = _tv(res, "p3_cp48", "r23")
    d["PopCostCpFortyeight"] = _tv(res, "p3_cp48", "pop_cost")
    d["ShareOneCpFortyeight"] = _tv(res, "p3_cp48", "band_share_1")
    d["ShareTwoCpFortyeight"] = _tv(res, "p3_cp48", "band_share_2")
    d["RTwoSpNineFive"] = _tv(res, "p3_sp095", "r12")
    d["RThreeSpNineFive"] = _tv(res, "p3_sp095", "r23")
    d["PopCostSpNineFive"] = _tv(res, "p3_sp095", "pop_cost")
    d["RTwoSpEight"] = _tv(res, "p3_sp080", "r12")
    d["RThreeSpEight"] = _tv(res, "p3_sp080", "r23")
    d["RTwoCdForty"] = _tv(res, "p3_cd40", "r12")
    d["RThreeCdForty"] = _tv(res, "p3_cd40", "r23")
    d["PopCostCdForty"] = _tv(res, "p3_cd40", "pop_cost")
    d["RThreeCdEighty"] = _tv(res, "p3_cd80", "r23")
    d["PopCostCdEighty"] = _tv(res, "p3_cd80", "pop_cost")
    d["PopCostMixA"] = _tv(res, "p3_mixA", "pop_cost")
    d["RThreeMixA"] = _tv(res, "p3_mixA", "r23")
    d["PopCostMixB"] = _tv(res, "p3_mixB", "pop_cost")
    d["ROneMixB"] = _tv(res, "p3_mixB", "r01")
    d["RTwoMixB"] = _tv(res, "p3_mixB", "r12")
    d["RThreeMixB"] = _tv(res, "p3_mixB", "r23")
    d["PopCostMixC"] = _tv(res, "p3_mixC", "pop_cost")
    d["RTwoMixC"] = _tv(res, "p3_mixC", "r12")
    d["RThreeMixC"] = _tv(res, "p3_mixC", "r23")
    d["PopCostLFourhundred"] = _tv(res, "p3_L400", "pop_cost")
    d["ROneCnTwenty"] = _tv(res, "p3_cn20_sn065", "r01")
    d["RTwoCnTwenty"] = _tv(res, "p3_cn20_sn065", "r12")
    d["PopCostCnTwenty"] = _tv(res, "p3_cn20_sn065", "pop_cost")
    d["RTwoCpThirtyfive"] = _tv(res, "p3_cp35_sp085", "r12")
    d["RThreeCpThirtyfive"] = _tv(res, "p3_cp35_sp085", "r23")
    d["PopCostCpThirtyfive"] = _tv(res, "p3_cp35_sp085", "pop_cost")
    d["CpNurseBound"] = P.cn3 * P.sp3 / P.sn3
    d["CpPhysBound"] = (P.cd3 * (P.sp3 - P.sn3) + P.cn3 * (1.0 - P.sp3)) / (1.0 - P.sn3)

    # ---- P4 ----
    H0 = th.p4_harm(P.L4, P.n4, P.p4, P.v4)
    xs0 = th.p4_x(H0, P.gamma4)
    mu0 = th.p4_mu(xs0, P.gamma4, P.B4)
    for i in range(5):
        d["H%s" % "One Two Three Four Five".split()[i]] = H0[i]
        d["X%s" % "One Two Three Four Five".split()[i]] = xs0[i]
    d["Mu"] = mu0
    d["MuClosed"] = th.p4_mu_closed(xs0, P.gamma4, P.B4)
    act0 = th.p4_active(xs0, mu0)
    d["NActive"] = len(act0)
    for i in range(5):
        d["E%s" % "One Two Three Four Five".split()[i]] = th.p4_effort(xs0[i], mu0, P.gamma4)
    d["Residual"] = th.p4_residual(xs0, H0, mu0, P.gamma4)
    d["Prevented"] = th.p4_prevented(xs0, H0, mu0, P.gamma4)
    d["HTot"] = sum(H0)
    d["PrevShare"] = d["Prevented"] / d["HTot"]
    d["REq"] = th.p4_benchmark_equal(H0, P.gamma4, P.B4)
    d["RProp"] = th.p4_benchmark_proportional(H0, P.n4, P.gamma4, P.B4)
    d["RPrio"] = th.p4_benchmark_priority(H0, P.n4, P.gamma4, P.B4)
    d["RedEq"] = (d["REq"] - d["Residual"]) / d["REq"]
    d["RedPrio"] = (d["RPrio"] - d["Residual"]) / d["RPrio"]
    d["RedProp"] = (d["RProp"] - d["Residual"]) / d["RProp"]
    d["GainEqBase"] = (d["REq"] - d["Residual"]) / d["HTot"]
    d["GainPrioBase"] = (d["RPrio"] - d["Residual"]) / d["HTot"]
    lead = th.p4_leader(xs0)
    d["LeaderOne"] = lead + 1
    d["RatioLeadLast"] = th.p4_ratio_leader_last(xs0)
    d["ELead"] = th.p4_effort(xs0[lead], mu0, P.gamma4)
    d["ELast"] = th.p4_effort(xs0[-1], mu0, P.gamma4)
    d["ELeadLast"] = d["ELead"] / d["ELast"]
    d["BudgetUsed"] = th.p4_budget_used(xs0, mu0, P.gamma4)
    d["MuB20"] = _tv(res, "p4_B20", "mu")
    d["NActB20"] = _tv(res, "p4_B20", "n_active")
    d["ResidualB20"] = _tv(res, "p4_B20", "residual")
    d["PrevShareB20"] = _tv(res, "p4_B20", "prevented_share")
    d["NActB42"] = _tv(res, "p4_B42", "n_active")
    d["NActB48"] = _tv(res, "p4_B48", "n_active")
    d["MuB48"] = _tv(res, "p4_B48", "mu")
    d["NActB190"] = _tv(res, "p4_B190", "n_active")
    d["MuB190"] = _tv(res, "p4_B190", "mu")
    d["MuB470"] = _tv(res, "p4_B470", "mu")
    d["NActB470"] = _tv(res, "p4_B470", "n_active")
    d["ResidualB470"] = _tv(res, "p4_B470", "residual")
    d["PrevShareB470"] = _tv(res, "p4_B470", "prevented_share")
    d["RedEqB470"] = _tv(res, "p4_B470", "red_vs_equal")
    d["MuGamZeroZeroFive"] = _tv(res, "p4_gam005", "mu")
    d["MuGamZeroTwo"] = _tv(res, "p4_gam02", "mu")
    d["NActGamZeroTwo"] = _tv(res, "p4_gam02", "n_active")
    d["RedEqGamZeroTwo"] = _tv(res, "p4_gam02", "red_vs_equal")
    d["PrevShareGamZeroTwo"] = _tv(res, "p4_gam02", "prevented_share")
    d["MuVone"] = _tv(res, "p4_vone", "mu")
    d["NActVone"] = _tv(res, "p4_vone", "n_active")
    d["EVoneFive"] = _tv(res, "p4_vone", "e")[4]
    d["EVoneThree"] = _tv(res, "p4_vone", "e")[2]
    d["RatioLeadLastVone"] = _tv(res, "p4_vone", "ratio_leader_last")
    d["RedEqVone"] = _tv(res, "p4_vone", "red_vs_equal")
    d["PrevShareVone"] = _tv(res, "p4_vone", "prevented_share")
    d["PreventedVone"] = _tv(res, "p4_vone", "prevented")
    d["ResidualLfifty"] = _tv(res, "p4_L50", "residual")
    d["ResidualLtwohundred"] = _tv(res, "p4_L200", "residual")
    d["MuLfifty"] = _tv(res, "p4_L50", "mu")
    d["MuFlatn"] = _tv(res, "p4_flatn", "mu")
    d["NActFlatn"] = _tv(res, "p4_flatn", "n_active")
    d["RedEqFlatn"] = _tv(res, "p4_flatn", "red_vs_equal")
    d["PrevShareFlatn"] = _tv(res, "p4_flatn", "prevented_share")
    d["LeaderFlatn"] = _tv(res, "p4_flatn", "leader") + 1
    d["RedEqHighrisk"] = _tv(res, "p4_highrisk", "red_vs_equal")
    d["ResidualHighrisk"] = _tv(res, "p4_highrisk", "residual")
    d["RedEqLowrisk"] = _tv(res, "p4_lowrisk", "red_vs_equal")
    d["RedEqBigv"] = _tv(res, "p4_bigv", "red_vs_equal")
    d["EBigvFive"] = _tv(res, "p4_bigv", "e")[4]
    d["ResidualMixA"] = _tv(res, "p4_mixA", "residual")
    d["RedEqMixA"] = _tv(res, "p4_mixA", "red_vs_equal")
    d["PrevShareMixA"] = _tv(res, "p4_mixA", "prevented_share")
    d["RedEqMixB"] = _tv(res, "p4_mixB", "red_vs_equal")
    d["NActMixB"] = _tv(res, "p4_mixB", "n_active")
    d["RatioLeadLastMixB"] = _tv(res, "p4_mixB", "ratio_leader_last")
    d["LeaderMixB"] = _tv(res, "p4_mixB", "leader") + 1

    # ---- P5 ----
    d["DMax"] = th.p5_delta_max(P.p5, P.L5, P.W5, P.k5)
    d["DMaxBel"] = th.p5_delta_max_believed(P.p5, P.L5, P.W5, P.k5, P.rho5)
    d["BiasWidth"] = d["DMax"] - d["DMaxBel"]
    d["Benefit"] = th.p5_benefit(P.p5, P.L5, P.W5, P.k5, P.delta5)
    d["CostPolicy"] = (1.0 - P.p5) * P.W5 * P.delta5 + P.k5
    d["CostNo"] = P.p5 * P.L5
    d["QStar"] = th.p5_q_star(P.p5, P.W5, P.kappa5, P.h5)
    d["GStar"] = th.p5_G_at_qstar(P.p5, P.L5, P.W5, P.kappa5, P.h5)
    d["HCol"] = th.p5_h_col(P.p5, P.L5, P.W5, P.kappa5)
    d["Ytwo"] = th.p5_h_col_y(P.p5, P.L5, P.W5)
    d["QStarCol"] = math.log(d["Ytwo"]) / P.kappa5
    d["DeltaQ"] = th.p5_delta_of_q(d["QStar"], P.kappa5)
    d["DMaxBelHalf"] = th.p5_delta_max_believed(P.p5, P.L5, P.W5, P.k5, 0.5)
    d["DMaxBelEight"] = th.p5_delta_max_believed(P.p5, P.L5, P.W5, P.k5, 0.8)
    d["BiasWidthHalf"] = d["DMax"] - d["DMaxBelHalf"]
    d["BiasWidthEight"] = d["DMax"] - d["DMaxBelEight"]
    d["DMaxPTwo"] = _tv(res, "p5_p002", "delta_max")
    d["DMaxPTen"] = _tv(res, "p5_p010", "delta_max")
    d["GStarPTen"] = _tv(res, "p5_p010", "G_star")
    d["HColPTen"] = _tv(res, "p5_p010", "h_col")
    d["DMaxLFifty"] = _tv(res, "p5_L50", "delta_max")
    d["DMaxLTwohundred"] = _tv(res, "p5_L200", "delta_max")
    d["HColLTwohundred"] = _tv(res, "p5_L200", "h_col")
    d["DMaxWFifteen"] = _tv(res, "p5_W15", "delta_max")
    d["HColWFifteen"] = _tv(res, "p5_W15", "h_col")
    d["GStarWFifteen"] = _tv(res, "p5_W15", "G_star")
    d["DMaxWForty"] = _tv(res, "p5_W40", "delta_max")
    d["HColWForty"] = _tv(res, "p5_W40", "h_col")
    d["GStarWForty"] = _tv(res, "p5_W40", "G_star")
    d["DMaxKHalf"] = _tv(res, "p5_k05", "delta_max")
    d["DMaxKTwo"] = _tv(res, "p5_k2", "delta_max")
    d["CostDeltaZeroFive"] = _tv(res, "p5_delta005", "cost_policy")
    d["BenefitDeltaZeroFive"] = _tv(res, "p5_delta005", "benefit_policy")
    d["CostDeltaZeroOneSix"] = _tv(res, "p5_delta016", "cost_policy")
    d["BenefitDeltaZeroOneSix"] = _tv(res, "p5_delta016", "benefit_policy")
    d["QStarHZeroFive"] = _tv(res, "p5_h05", "q_star")
    d["GStarHZeroFive"] = _tv(res, "p5_h05", "G_star")
    d["DeltaQHZeroFive"] = _tv(res, "p5_h05", "delta_q")
    d["CostHZeroFive"] = _tv(res, "p5_h05", "cost_policy")
    d["QStarHTwelve"] = _tv(res, "p5_h12", "q_star")
    d["GStarHTwelve"] = _tv(res, "p5_h12", "G_star")
    d["DeltaQHTwelve"] = _tv(res, "p5_h12", "delta_q")
    d["CostHTwelve"] = _tv(res, "p5_h12", "cost_policy")
    d["QStarHThirteen"] = _tv(res, "p5_h13", "q_star")
    d["GStarHThirteen"] = _tv(res, "p5_h13", "G_star")
    d["HColGamHalf"] = _tv(res, "p5_gam05", "h_col")
    d["HColGamTwo"] = _tv(res, "p5_gam20", "h_col")
    d["QStarGamHalf"] = _tv(res, "p5_gam05", "q_star")
    d["QStarGamTwo"] = _tv(res, "p5_gam20", "q_star")
    d["GStarGamTwo"] = _tv(res, "p5_gam20", "G_star")
    d["CostGamTwo"] = _tv(res, "p5_gam20", "cost_policy")
    d["OverconfBenefit"] = _tv(res, "p5_overclaim", "overconf_benefit")
    d["OverconfLoss"] = -d["OverconfBenefit"]
    d["OverconfCost"] = _tv(res, "p5_overclaim", "cost_policy")
    d["OverconfTPR"] = _tv(res, "p5_overclaim", "tpr_policy")
    d["OverconfFPR"] = _tv(res, "p5_overclaim", "fpr_policy")

    # ---- simulation deviations ----
    dev1 = []
    for cid, c in conds.items():
        if c["group"] != "P1":
            continue
        t, m = c["theory"], c["meas"]
        dev1 += [abs(m["cost"]["mean"] - t["cost_selected"]),
                 abs(m["fnr"]["mean"] - t["fnr_sel"]),
                 abs(m["fpr"]["mean"] - t["fpr_sel"])]
    d["PoneDev"] = max(dev1)

    dev2 = []
    for cid, c in conds.items():
        if c["group"] != "P2":
            continue
        t, m = c["theory"], c["meas"]
        dev2 += [abs(m["c_cost_total"]["mean"] - t["common_cost"]),
                 abs(m["s_cost_total"]["mean"] - t["sep_cost"]),
                 abs(m["c_fnr_M"]["mean"] - t["fnrM_bar"]),
                 abs(m["c_fnr_V"]["mean"] - t["fnrV_bar"]),
                 abs(m["s_fnr_M"]["mean"] - t["fnrM_sep"]),
                 abs(m["s_fnr_V"]["mean"] - t["fnrV_sep"])]
    d["PtwoDev"] = max(dev2)

    dev3 = []
    for cid, c in conds.items():
        if c["group"] != "P3":
            continue
        t, m = c["theory"], c["meas"]
        dev3.append(abs(m["pop_cost"]["mean"] - t["pop_cost"]))
        for k in range(4):
            dev3.append(abs(m["share_%d" % k]["mean"] - t["band_share_%d" % k]))
    d["PthreeDev"] = max(dev3)

    dev4 = []
    for cid, c in conds.items():
        if c["group"] != "P4":
            continue
        t, m = c["theory"], c["meas"]
        dev4.append(abs(m["harm_total"]["mean"] - t["residual"]))
        for i in range(5):
            dev4.append(abs(m["harm_%d" % i]["mean"] - t["residual_i"][i]))
    d["PfourDev"] = max(dev4)

    dev5 = []
    for cid, c in conds.items():
        if c["group"] != "P5":
            continue
        t, m = c["theory"], c["meas"]
        dev5 += [abs(m["cost"]["mean"] - t["cost_policy"]),
                 abs(m["tpr"]["mean"] - t["tpr_policy"]),
                 abs(m["fpr"]["mean"] - t["fpr_policy"])]
    d["PfiveDev"] = max(dev5)

    # ---- counts, constants, hashes ----
    d["NCond"] = len(conds)
    d["NSeeds"] = res["meta"]["n_seeds"]
    d["SeedStride"] = res["meta"]["seed_stride"]
    k = res["meta"]["constants"]
    d["Bboot"] = "{:,}".format(k["B_BOOT"])
    d["MAlert"] = "{:,}".format(k["M_ALERT"])
    d["MLadder"] = "{:,}".format(k["M_LADDER"])
    d["MReview"] = "{:,}".format(k["M_REVIEW"])
    d["MPat"] = "{:,}".format(k["M_PAT"])
    d["MEvid"] = "{:,}".format(k["M_EVID"])
    groups = [c["group"] for c in conds.values()]
    for key, grp in (("NcondPone", "P1"), ("NcondPtwo", "P2"), ("NcondPthree", "P3"),
                     ("NcondPfour", "P4"), ("NcondPfive", "P5")):
        d[key] = sum(1 for g in groups if g == grp)
    sha = hashlib.sha256(open(RESULTS, "rb").read()).hexdigest()
    d["ResSha"] = sha[:8]
    d["ResShaFull"] = sha
    tv_sha = hashlib.sha256(open(VERIF, "rb").read()).hexdigest()
    d["TSha"] = tv_sha[:8]
    d["TShaFull"] = tv_sha
    d["Shabits"] = 256
    d["VerifChecks"] = verif["n_checks"]
    d["VerifIdentities"] = verif.get("n_identities", 0)
    d["VerifIndependent"] = verif.get("n_independent", verif["n_checks"])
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
    tdir = os.path.join(ROOT, "tests")
    nt = 0
    if os.path.isdir(tdir):
        for fn in sorted(os.listdir(tdir)):
            if fn.startswith("test_") and fn.endswith(".py"):
                src = open(os.path.join(tdir, fn), encoding="utf-8").read()
                nt += len(re.findall(r"^def (test_\w+)", src, re.M))
    d["NTests"] = nt
    return d


# ---------------------------------------------------------------------------
# macro table
# ---------------------------------------------------------------------------
def build_macros(res: Dict, verif: Dict, bib: Dict) -> None:
    _macros.clear()
    _claims.clear()
    d = derived(res, verif, bib)
    # ---- parameters ----
    add("ClLone", P.L1, "f0", "param:L1")
    add("ClPone", P.p1, "f2", "param:p1")
    add("ClCone", P.c1, "f1", "param:c1")
    add("ClBetaOne", P.beta1, "f1", "param:beta1")
    add("ClKapOne", P.kappa1, "f2", "param:kappa1")
    add("ClPhiOne", P.phi1, "f1", "param:phi1")
    add("ClPiV", P.piV2, "f1", "param:piV2")
    add("ClPM", P.pM2, "f2", "param:pM2")
    add("ClPV", P.pV2, "f2", "param:pV2")
    add("ClBetaTwo", P.beta2, "f1", "param:beta2")
    add("ClLTwo", P.L2, "f0", "param:L2")
    add("ClCTwo", P.c2, "f1", "param:c2")
    add("ClDeltaTwo", P.delta2, "f1", "param:delta2")
    add("ClLThree", P.L3, "f0", "param:L3")
    add("ClCN", P.cn3, "f0", "param:cn3")
    add("ClSN", P.sn3, "f1", "param:sn3")
    add("ClCP", P.cp3, "f0", "param:cp3")
    add("ClSP", P.sp3, "f1", "param:sp3")
    add("ClCD", P.cd3, "f0", "param:cd3")
    add("ClLFour", P.L4, "f0", "param:L4")
    add("ClNOne", P.n4[0], "f0", "param:n4.0")
    add("ClNTwo", P.n4[1], "f0", "param:n4.1")
    add("ClNThree", P.n4[2], "f0", "param:n4.2")
    add("ClNFour", P.n4[3], "f0", "param:n4.3")
    add("ClNFive", P.n4[4], "f0", "param:n4.4")
    add("ClPFourOne", P.p4[0], "f3", "param:p4.0")
    add("ClPFourTwo", P.p4[1], "f3", "param:p4.1")
    add("ClPFourThree", P.p4[2], "f3", "param:p4.2")
    add("ClPFourFour", P.p4[3], "f2", "param:p4.3")
    add("ClPFourFive", P.p4[4], "f3", "param:p4.4")
    add("ClVOne", P.v4[0], "f1", "param:v4.0")
    add("ClVTwo", P.v4[1], "f1", "param:v4.1")
    add("ClVThree", P.v4[2], "f1", "param:v4.2")
    add("ClVFour", P.v4[3], "f1", "param:v4.3")
    add("ClVFive", P.v4[4], "f1", "param:v4.4")
    add("ClGamFour", P.gamma4, "f2", "param:gamma4")
    add("ClBFour", P.B4, "f0", "param:B4")
    add("ClPFive", P.p5, "f2", "param:p5")
    add("ClLFive", P.L5, "f0", "param:L5")
    add("ClWFive", P.W5, "f0", "param:W5")
    add("ClKFive", P.k5, "f1", "param:k5")
    add("ClDeltaFive", P.delta5, "f2", "param:delta5")
    add("ClKapFive", P.kappa5, "f1", "param:kappa5")
    add("ClHFive", P.h5, "f1", "param:h5")
    add("ClRhoFive", P.rho5, "f1", "param:rho5")
    add("ClDClaimFive", P.delta_claim5, "f2", "param:delta_claim5")
    add("ClDTrueFive", P.delta_true5, "f2", "param:delta_true5")
    # ---- P1 ----
    add("ClZed", d["Zed"], "f4", "derived:Zed")
    add("ClTauStar", d["TauStar"], "f4", "derived:TauStar")
    add("ClTauCap", d["TauCap"], "f4", "derived:TauCap")
    add("ClTauOpt", d["TauOpt"], "f4", "derived:TauOpt")
    add("ClCostStar", d["CostStar"], "f4", "derived:CostStar")
    add("ClCostOpt", d["CostOpt"], "f4", "derived:CostOpt")
    add("ClCostZero", d["CostZero"], "f2", "derived:CostZero")
    add("ClNB", d["NB"], "f4", "derived:NB")
    add("ClNBUncon", d["NBUncon"], "f4", "derived:NBUncon")
    add("ClNBBind", d["NBBind"], "f4", "derived:NBBind")
    add("ClKapStar", d["KapStar"], "f4", "derived:KapStar")
    add("ClTPRStar", d["TPRStar"], "f4", "derived:TPRStar")
    add("ClFNRStar", d["FNRStar"], "f4", "derived:FNRStar")
    add("ClFPRStar", d["FPRStar"], "f4", "derived:FPRStar")
    add("ClTPROpt", d["TPROpt"], "f4", "derived:TPROpt")
    add("ClFNROpt", d["FNROpt"], "f4", "derived:FNROpt")
    add("ClFPROpt", d["FPROpt"], "f4", "derived:FPROpt")
    add("ClZedPtwenty", d["ZedPtwenty"], "f4", "derived:ZedPtwenty")
    add("ClTauPtwenty", d["TauPtwenty"], "f4", "derived:TauPtwenty")
    add("ClTauPten", d["TauPten"], "f4", "derived:TauPten")
    add("ClTauPtwo", d["TauPtwo"], "f4", "derived:TauPtwo")
    add("ClNBPtwo", d["NBPtwo"], "f4", "derived:NBPtwo")
    add("ClTauLfifty", d["TauLfifty"], "f4", "derived:TauLfifty")
    add("ClNBLfifty", d["NBLfifty"], "f4", "derived:NBLfifty")
    add("ClTauLtwohundred", d["TauLtwohundred"], "f4", "derived:TauLtwohundred")
    add("ClTauLthreehundred", d["TauLthreehundred"], "f4", "derived:TauLthreehundred")
    add("ClZedLthreehundred", d["ZedLthreehundred"], "f4", "derived:ZedLthreehundred")
    add("ClTauCthree", d["TauCthree"], "f4", "derived:TauCthree")
    add("ClTauCtwelve", d["TauCtwelve"], "f4", "derived:TauCtwelve")
    add("ClNBCtwelve", d["NBCtwelve"], "f4", "derived:NBCtwelve")
    add("ClTauBfast", d["TauBfast"], "f4", "derived:TauBfast")
    add("ClTauBetaZeroThree", d["TauBetaZeroThree"], "f4", "derived:TauBetaZeroThree")
    add("ClTauBetaZeroSeven", d["TauBetaZeroSeven"], "f4", "derived:TauBetaZeroSeven")
    add("ClTauBetaZeroEightFive", d["TauBetaZeroEightFive"], "f4", "derived:TauBetaZeroEightFive")
    add("ClNBBetaZeroSeven", d["NBBetaZeroSeven"], "f4", "derived:NBBetaZeroSeven")
    add("ClTauKapZeroFive", d["TauKapZeroFive"], "f4", "derived:TauKapZeroFive")
    add("ClCostOptKapZeroFive", d["CostOptKapZeroFive"], "f4", "derived:CostOptKapZeroFive")
    add("ClNBBindKapZeroFive", d["NBBindKapZeroFive"], "f4", "derived:NBBindKapZeroFive")
    add("ClTauKapZeroTwoFive", d["TauKapZeroTwoFive"], "f4", "derived:TauKapZeroTwoFive")
    add("ClNBSlack", d["NBSlack"], "f4", "derived:NBSlack")
    add("ClTauKapZeroSix", d["TauKapZeroSix"], "f4", "derived:TauKapZeroSix")
    add("ClTauMixA", d["TauMixA"], "f4", "derived:TauMixA")
    add("ClTauMixB", d["TauMixB"], "f4", "derived:TauMixB")
    add("ClTauMixC", d["TauMixC"], "f4", "derived:TauMixC")
    add("ClNBMixA", d["NBMixA"], "f4", "derived:NBMixA")
    add("ClNBMixC", d["NBMixC"], "f4", "derived:NBMixC")
    add("ClTauPhiOneOneZero", d["TauPhiOneOneZero"], "f4", "derived:TauPhiOneOneZero")
    # ---- P2 ----
    add("ClKappaV", d["KappaV"], "f4", "derived:KappaV")
    add("ClZM", d["ZM"], "f4", "derived:ZM")
    add("ClZV", d["ZV"], "f4", "derived:ZV")
    add("ClTM", d["TM"], "f4", "derived:TM")
    add("ClTV", d["TV"], "f4", "derived:TV")
    add("ClTBar", d["TBar"], "f4", "derived:TBar")
    add("ClTEqV", d["TEqV"], "f4", "derived:TEqV")
    add("ClTMDiffDelta", d["TMDiffDelta"], "f4", "derived:TMDiffDelta")
    add("ClResidGap", d["ResidGap"], "f4", "derived:ResidGap")
    add("ClFNRMBar", d["FNRMBar"], "f4", "derived:FNRMBar")
    add("ClFNRVBar", d["FNRVBar"], "f4", "derived:FNRVBar")
    add("ClGapBar", d["GapBar"], "f4", "derived:GapBar")
    add("ClGapZero", d["GapZero"], "f4", "derived:GapZero")
    add("ClFNRSepM", d["FNRSepM"], "f4", "derived:FNRSepM")
    add("ClFNRSepV", d["FNRSepV"], "f4", "derived:FNRSepV")
    add("ClCM", d["CM"], "f4", "derived:CM")
    add("ClCV", d["CV"], "f4", "derived:CV")
    add("ClSepCost", d["SepCost"], "f4", "derived:SepCost")
    add("ClCommonCost", d["CommonCost"], "f4", "derived:CommonCost")
    add("ClCostDiff", d["CostDiff"], "f4", "derived:CostDiff")
    add("ClTBeV", d["TBeV"], "f4", "derived:TBeV")
    add("ClNBVBar", d["NBVBar"], "f4", "derived:NBVBar")
    add("ClNBVStar", d["NBVStar"], "f4", "derived:NBVStar")
    add("ClPBar", d["PBar"], "f4", "derived:PBar")
    add("ClPEff", d["PEff"], "f4", "derived:PEff")
    add("ClZBar", d["ZBar"], "f4", "derived:ZBar")
    add("ClFPRBar", d["FPRBar"], "f4", "derived:FPRBar")
    add("ClKappaVTwoFive", d["KappaVTwoFive"], "f4", "derived:KappaVTwoFive")
    add("ClTBarNoiseTwoFive", d["TBarNoiseTwoFive"], "f4", "derived:TBarNoiseTwoFive")
    add("ClTBeVNoiseTwoFive", d["TBeVNoiseTwoFive"], "f4", "derived:TBeVNoiseTwoFive")
    add("ClNBVNoiseTwoFive", d["NBVNoiseTwoFive"], "f4", "derived:NBVNoiseTwoFive")
    add("ClGapNoiseTwoFive", d["GapNoiseTwoFive"], "f4", "derived:GapNoiseTwoFive")
    add("ClTVNoiseTwoFive", d["TVNoiseTwoFive"], "f4", "derived:TVNoiseTwoFive")
    add("ClCostDiffNoiseTwoFive", d["CostDiffNoiseTwoFive"], "f4", "derived:CostDiffNoiseTwoFive")
    add("ClTBarNoiseTwo", d["TBarNoiseTwo"], "f4", "derived:TBarNoiseTwo")
    add("ClTBeVNoiseTwo", d["TBeVNoiseTwo"], "f4", "derived:TBeVNoiseTwo")
    add("ClNBVNoiseTwo", d["NBVNoiseTwo"], "f4", "derived:NBVNoiseTwo")
    add("ClGapNoiseTwo", d["GapNoiseTwo"], "f4", "derived:GapNoiseTwo")
    add("ClTVNoiseTwo", d["TVNoiseTwo"], "f4", "derived:TVNoiseTwo")
    add("ClTBarNoiseOne", d["TBarNoiseOne"], "f4", "derived:TBarNoiseOne")
    add("ClGapNoiseOne", d["GapNoiseOne"], "f4", "derived:GapNoiseOne")
    add("ClTBarNoiseHalf", d["TBarNoiseHalf"], "f4", "derived:TBarNoiseHalf")
    add("ClGapNoiseHalf", d["GapNoiseHalf"], "f4", "derived:GapNoiseHalf")
    add("ClTBarNoiseZero", d["TBarNoiseZero"], "f4", "derived:TBarNoiseZero")
    add("ClCostDiffNoiseZero", d["CostDiffNoiseZero"], "f4", "derived:CostDiffNoiseZero")
    add("ClGapNoiseZero", d["GapNoiseZero"], "f4", "derived:GapNoiseZero")
    add("ClTVBetaZeroSeven", d["TVBetaZeroSeven"], "f4", "derived:TVBetaZeroSeven")
    add("ClTBeVBetaZeroSeven", d["TBeVBetaZeroSeven"], "f4", "derived:TBeVBetaZeroSeven")
    add("ClNBVBetaZeroSeven", d["NBVBetaZeroSeven"], "f4", "derived:NBVBetaZeroSeven")
    add("ClCostDiffBetaZeroSeven", d["CostDiffBetaZeroSeven"], "f4", "derived:CostDiffBetaZeroSeven")
    add("ClTBarBetaZeroThree", d["TBarBetaZeroThree"], "f4", "derived:TBarBetaZeroThree")
    add("ClTBarBetaZeroSeven", d["TBarBetaZeroSeven"], "f4", "derived:TBarBetaZeroSeven")
    add("ClTVPrevVZeroThree", d["TVPrevVZeroThree"], "f4", "derived:TVPrevVZeroThree")
    add("ClNBVPrevVZeroThree", d["NBVPrevVZeroThree"], "f4", "derived:NBVPrevVZeroThree")
    add("ClTBeVPrevVZeroThree", d["TBeVPrevVZeroThree"], "f4", "derived:TBeVPrevVZeroThree")
    add("ClCostDiffPrevVZeroThree", d["CostDiffPrevVZeroThree"], "f4", "derived:CostDiffPrevVZeroThree")
    add("ClTBarPrevMTen", d["TBarPrevMTen"], "f4", "derived:TBarPrevMTen")
    add("ClNBVPrevMTen", d["NBVPrevMTen"], "f4", "derived:NBVPrevMTen")
    add("ClCostDiffPrevMTen", d["CostDiffPrevMTen"], "f4", "derived:CostDiffPrevMTen")
    add("ClTMPrevMTen", d["TMPrevMTen"], "f4", "derived:TMPrevMTen")
    add("ClTBarPiZeroOne", d["TBarPiZeroOne"], "f4", "derived:TBarPiZeroOne")
    add("ClNBVPiZeroOne", d["NBVPiZeroOne"], "f4", "derived:NBVPiZeroOne")
    add("ClTBarPiZeroFive", d["TBarPiZeroFive"], "f4", "derived:TBarPiZeroFive")
    add("ClCostDiffPiZeroFive", d["CostDiffPiZeroFive"], "f4", "derived:CostDiffPiZeroFive")
    add("ClTBarLfifty", d["TBarLfifty"], "f4", "derived:TBarLfifty")
    add("ClTBarLtwohundred", d["TBarLtwohundred"], "f4", "derived:TBarLtwohundred")
    add("ClTMLtwohundred", d["TMLtwohundred"], "f4", "derived:TMLtwohundred")
    add("ClTVLtwohundred", d["TVLtwohundred"], "f4", "derived:TVLtwohundred")
    add("ClTVLfifty", d["TVLfifty"], "f4", "derived:TVLfifty")
    add("ClCostDiffMixB", d["CostDiffMixB"], "f4", "derived:CostDiffMixB")
    add("ClGapMixB", d["GapMixB"], "f4", "derived:GapMixB")
    add("ClTBarMixB", d["TBarMixB"], "f4", "derived:TBarMixB")
    add("ClNBVMixB", d["NBVMixB"], "f4", "derived:NBVMixB")
    add("ClTBarMixA", d["TBarMixA"], "f4", "derived:TBarMixA")
    add("ClCostDiffMixA", d["CostDiffMixA"], "f4", "derived:CostDiffMixA")
    add("ClTVMixA", d["TVMixA"], "f4", "derived:TVMixA")
    add("ClTMMixA", d["TMMixA"], "f4", "derived:TMMixA")
    # ---- P3 ----
    add("ClRhoOne", d["RhoOne"], "f2", "derived:RhoOne")
    add("ClRhoTwo", d["RhoTwo"], "f2", "derived:RhoTwo")
    add("ClRhoThree", d["RhoThree"], "f2", "derived:RhoThree")
    add("ClROne", d["ROne"], "f4", "derived:ROne")
    add("ClRTwo", d["RTwo"], "f4", "derived:RTwo")
    add("ClRThree", d["RThree"], "f4", "derived:RThree")
    add("ClPopCost", d["PopCost"], "f4", "derived:PopCost")
    add("ClShareZero", d["Share0"], "f4", "derived:Share0")
    add("ClShareOne", d["Share1"], "f4", "derived:Share1")
    add("ClShareTwo", d["Share2"], "f4", "derived:Share2")
    add("ClShareThree", d["Share3"], "f4", "derived:Share3")
    add("ClROneLOneHundred", d["ROneLOneHundred"], "f4", "derived:ROneLOneHundred")
    add("ClRTwoLOneHundred", d["RTwoLOneHundred"], "f4", "derived:RTwoLOneHundred")
    add("ClRThreeLOneHundred", d["RThreeLOneHundred"], "f4", "derived:RThreeLOneHundred")
    add("ClPopCostLOneHundred", d["PopCostLOneHundred"], "f4", "derived:PopCostLOneHundred")
    add("ClROneLFifty", d["ROneLFifty"], "f4", "derived:ROneLFifty")
    add("ClRTwoLFifty", d["RTwoLFifty"], "f4", "derived:RTwoLFifty")
    add("ClPopCostLFifty", d["PopCostLFifty"], "f4", "derived:PopCostLFifty")
    add("ClROneLSixhundred", d["ROneLSixhundred"], "f4", "derived:ROneLSixhundred")
    add("ClRTwoLSixhundred", d["RTwoLSixhundred"], "f4", "derived:RTwoLSixhundred")
    add("ClRThreeLSixhundred", d["RThreeLSixhundred"], "f4", "derived:RThreeLSixhundred")
    add("ClPopCostLSixhundred", d["PopCostLSixhundred"], "f4", "derived:PopCostLSixhundred")
    add("ClShareThreeLSixhundred", d["ShareThreeLSixhundred"], "f4", "derived:ShareThreeLSixhundred")
    add("ClROneCnEight", d["ROneCnEight"], "f4", "derived:ROneCnEight")
    add("ClRTwoCnEight", d["RTwoCnEight"], "f4", "derived:RTwoCnEight")
    add("ClPopCostCnEight", d["PopCostCnEight"], "f4", "derived:PopCostCnEight")
    add("ClROneCnTwentyfour", d["ROneCnTwentyfour"], "f4", "derived:ROneCnTwentyfour")
    add("ClRTwoCnTwentyfour", d["RTwoCnTwentyfour"], "f4", "derived:RTwoCnTwentyfour")
    add("ClPopCostCnTwentyfour", d["PopCostCnTwentyfour"], "f4", "derived:PopCostCnTwentyfour")
    add("ClROneSnFive", d["ROneSnFive"], "f4", "derived:ROneSnFive")
    add("ClRTwoSnFive", d["RTwoSnFive"], "f4", "derived:RTwoSnFive")
    add("ClPopCostSnFive", d["PopCostSnFive"], "f4", "derived:PopCostSnFive")
    add("ClROneSnSeven", d["ROneSnSeven"], "f4", "derived:ROneSnSeven")
    add("ClRTwoSnSeven", d["RTwoSnSeven"], "f4", "derived:RTwoSnSeven")
    add("ClPopCostSnSeven", d["PopCostSnSeven"], "f4", "derived:PopCostSnSeven")
    add("ClRTwoCpThirty", d["RTwoCpThirty"], "f4", "derived:RTwoCpThirty")
    add("ClRThreeCpThirty", d["RThreeCpThirty"], "f4", "derived:RThreeCpThirty")
    add("ClPopCostCpThirty", d["PopCostCpThirty"], "f4", "derived:PopCostCpThirty")
    add("ClRTwoCpFortyeight", d["RTwoCpFortyeight"], "f4", "derived:RTwoCpFortyeight")
    add("ClRThreeCpFortyeight", d["RThreeCpFortyeight"], "f4", "derived:RThreeCpFortyeight")
    add("ClPopCostCpFortyeight", d["PopCostCpFortyeight"], "f4", "derived:PopCostCpFortyeight")
    add("ClShareOneCpFortyeight", d["ShareOneCpFortyeight"], "f4", "derived:ShareOneCpFortyeight")
    add("ClShareTwoCpFortyeight", d["ShareTwoCpFortyeight"], "f4", "derived:ShareTwoCpFortyeight")
    add("ClRTwoSpNineFive", d["RTwoSpNineFive"], "f4", "derived:RTwoSpNineFive")
    add("ClRThreeSpNineFive", d["RThreeSpNineFive"], "f4", "derived:RThreeSpNineFive")
    add("ClPopCostSpNineFive", d["PopCostSpNineFive"], "f4", "derived:PopCostSpNineFive")
    add("ClRTwoSpEight", d["RTwoSpEight"], "f4", "derived:RTwoSpEight")
    add("ClRThreeSpEight", d["RThreeSpEight"], "f4", "derived:RThreeSpEight")
    add("ClRTwoCdForty", d["RTwoCdForty"], "f4", "derived:RTwoCdForty")
    add("ClRThreeCdForty", d["RThreeCdForty"], "f4", "derived:RThreeCdForty")
    add("ClPopCostCdForty", d["PopCostCdForty"], "f4", "derived:PopCostCdForty")
    add("ClRThreeCdEighty", d["RThreeCdEighty"], "f4", "derived:RThreeCdEighty")
    add("ClPopCostCdEighty", d["PopCostCdEighty"], "f4", "derived:PopCostCdEighty")
    add("ClPopCostMixA", d["PopCostMixA"], "f4", "derived:PopCostMixA")
    add("ClRThreeMixA", d["RThreeMixA"], "f4", "derived:RThreeMixA")
    add("ClPopCostMixB", d["PopCostMixB"], "f4", "derived:PopCostMixB")
    add("ClROneMixB", d["ROneMixB"], "f4", "derived:ROneMixB")
    add("ClRTwoMixB", d["RTwoMixB"], "f4", "derived:RTwoMixB")
    add("ClRThreeMixB", d["RThreeMixB"], "f4", "derived:RThreeMixB")
    add("ClPopCostMixC", d["PopCostMixC"], "f4", "derived:PopCostMixC")
    add("ClRTwoMixC", d["RTwoMixC"], "f4", "derived:RTwoMixC")
    add("ClRThreeMixC", d["RThreeMixC"], "f4", "derived:RThreeMixC")
    add("ClPopCostLFourhundred", d["PopCostLFourhundred"], "f4", "derived:PopCostLFourhundred")
    add("ClROneCnTwenty", d["ROneCnTwenty"], "f4", "derived:ROneCnTwenty")
    add("ClRTwoCnTwenty", d["RTwoCnTwenty"], "f4", "derived:RTwoCnTwenty")
    add("ClPopCostCnTwenty", d["PopCostCnTwenty"], "f4", "derived:PopCostCnTwenty")
    add("ClRTwoCpThirtyfive", d["RTwoCpThirtyfive"], "f4", "derived:RTwoCpThirtyfive")
    add("ClRThreeCpThirtyfive", d["RThreeCpThirtyfive"], "f4", "derived:RThreeCpThirtyfive")
    add("ClPopCostCpThirtyfive", d["PopCostCpThirtyfive"], "f4", "derived:PopCostCpThirtyfive")
    add("ClCpNurseBound", d["CpNurseBound"], "f0", "derived:CpNurseBound")
    add("ClCpPhysBound", d["CpPhysBound"], "f0", "derived:CpPhysBound")
    # ---- P4 ----
    add("ClHarmOne", d["HOne"], "f0", "derived:HOne")
    add("ClHarmTwo", d["HTwo"], "f0", "derived:HTwo")
    add("ClHarmThree", d["HThree"], "f0", "derived:HThree")
    add("ClHarmFour", d["HFour"], "f0", "derived:HFour")
    add("ClHarmFive", d["HFive"], "f0", "derived:HFive")
    add("ClXOne", d["XOne"], "f2", "derived:XOne")
    add("ClXTwo", d["XTwo"], "f2", "derived:XTwo")
    add("ClXThree", d["XThree"], "f2", "derived:XThree")
    add("ClXFour", d["XFour"], "f2", "derived:XFour")
    add("ClXFive", d["XFive"], "f2", "derived:XFive")
    add("ClMu", d["Mu"], "f4", "derived:Mu")
    add("ClMuClosed", d["MuClosed"], "f4", "derived:MuClosed")
    add("ClNActive", d["NActive"], "f0", "derived:NActive")
    add("ClEOne", d["EOne"], "f2", "derived:EOne")
    add("ClETwo", d["ETwo"], "f2", "derived:ETwo")
    add("ClEThree", d["EThree"], "f2", "derived:EThree")
    add("ClEFour", d["EFour"], "f2", "derived:EFour")
    add("ClEFive", d["EFive"], "f2", "derived:EFive")
    add("ClResidual", d["Residual"], "f2", "derived:Residual")
    add("ClPrevented", d["Prevented"], "f2", "derived:Prevented")
    add("ClHTot", d["HTot"], "f0", "derived:HTot")
    add("ClPrevShare", d["PrevShare"], "f4", "derived:PrevShare")
    add("ClREq", d["REq"], "f2", "derived:REq")
    add("ClRProp", d["RProp"], "f2", "derived:RProp")
    add("ClRPrio", d["RPrio"], "f2", "derived:RPrio")
    add("ClRedEq", d["RedEq"], "f4", "derived:RedEq")
    add("ClRedPrio", d["RedPrio"], "f4", "derived:RedPrio")
    add("ClRedProp", d["RedProp"], "f4", "derived:RedProp")
    add("ClGainEqBase", d["GainEqBase"], "f4", "derived:GainEqBase")
    add("ClGainPrioBase", d["GainPrioBase"], "f4", "derived:GainPrioBase")
    add("ClLeader", d["LeaderOne"], "f0", "derived:LeaderOne")
    add("ClRatioLeadLast", d["RatioLeadLast"], "f4", "derived:RatioLeadLast")
    add("ClELead", d["ELead"], "f2", "derived:ELead")
    add("ClELast", d["ELast"], "f2", "derived:ELast")
    add("ClELeadLast", d["ELeadLast"], "f4", "derived:ELeadLast")
    add("ClBudgetUsed", d["BudgetUsed"], "f4", "derived:BudgetUsed")
    add("ClMuBTwenty", d["MuB20"], "f4", "derived:MuB20")
    add("ClNActBTwenty", d["NActB20"], "f0", "derived:NActB20")
    add("ClResidualBTwenty", d["ResidualB20"], "f2", "derived:ResidualB20")
    add("ClPrevShareBTwenty", d["PrevShareB20"], "f4", "derived:PrevShareB20")
    add("ClNActBFortytwo", d["NActB42"], "f0", "derived:NActB42")
    add("ClNActBFortyeight", d["NActB48"], "f0", "derived:NActB48")
    add("ClMuBFortyeight", d["MuB48"], "f4", "derived:MuB48")
    add("ClNActBOnehundredninety", d["NActB190"], "f0", "derived:NActB190")
    add("ClMuBOnehundredninety", d["MuB190"], "f4", "derived:MuB190")
    add("ClMuBFourhundredseventy", d["MuB470"], "f4", "derived:MuB470")
    add("ClNActBFourhundredseventy", d["NActB470"], "f0", "derived:NActB470")
    add("ClResidualBFourhundredseventy", d["ResidualB470"], "f2", "derived:ResidualB470")
    add("ClPrevShareBFourhundredseventy", d["PrevShareB470"], "f4", "derived:PrevShareB470")
    add("ClRedEqBFourhundredseventy", d["RedEqB470"], "f4", "derived:RedEqB470")
    add("ClMuGamZeroZeroFive", d["MuGamZeroZeroFive"], "f4", "derived:MuGamZeroZeroFive")
    add("ClMuGamZeroTwo", d["MuGamZeroTwo"], "f4", "derived:MuGamZeroTwo")
    add("ClNActGamZeroTwo", d["NActGamZeroTwo"], "f0", "derived:NActGamZeroTwo")
    add("ClRedEqGamZeroTwo", d["RedEqGamZeroTwo"], "f4", "derived:RedEqGamZeroTwo")
    add("ClPrevShareGamZeroTwo", d["PrevShareGamZeroTwo"], "f4", "derived:PrevShareGamZeroTwo")
    add("ClMuVone", d["MuVone"], "f4", "derived:MuVone")
    add("ClNActVone", d["NActVone"], "f0", "derived:NActVone")
    add("ClEVoneFive", d["EVoneFive"], "f2", "derived:EVoneFive")
    add("ClEVoneThree", d["EVoneThree"], "f2", "derived:EVoneThree")
    add("ClRatioLeadLastVone", d["RatioLeadLastVone"], "f4", "derived:RatioLeadLastVone")
    add("ClRedEqVone", d["RedEqVone"], "f4", "derived:RedEqVone")
    add("ClPrevShareVone", d["PrevShareVone"], "f4", "derived:PrevShareVone")
    add("ClPreventedVone", d["PreventedVone"], "f2", "derived:PreventedVone")
    add("ClResidualLfifty", d["ResidualLfifty"], "f2", "derived:ResidualLfifty")
    add("ClResidualLtwohundred", d["ResidualLtwohundred"], "f2", "derived:ResidualLtwohundred")
    add("ClMuLfifty", d["MuLfifty"], "f4", "derived:MuLfifty")
    add("ClMuFlatn", d["MuFlatn"], "f4", "derived:MuFlatn")
    add("ClNActFlatn", d["NActFlatn"], "f0", "derived:NActFlatn")
    add("ClRedEqFlatn", d["RedEqFlatn"], "f4", "derived:RedEqFlatn")
    add("ClPrevShareFlatn", d["PrevShareFlatn"], "f4", "derived:PrevShareFlatn")
    add("ClLeaderFlatn", d["LeaderFlatn"], "f0", "derived:LeaderFlatn")
    add("ClRedEqHighrisk", d["RedEqHighrisk"], "f4", "derived:RedEqHighrisk")
    add("ClResidualHighrisk", d["ResidualHighrisk"], "f2", "derived:ResidualHighrisk")
    add("ClRedEqLowrisk", d["RedEqLowrisk"], "f4", "derived:RedEqLowrisk")
    add("ClRedEqBigv", d["RedEqBigv"], "f4", "derived:RedEqBigv")
    add("ClEBigvFive", d["EBigvFive"], "f2", "derived:EBigvFive")
    add("ClResidualMixA", d["ResidualMixA"], "f2", "derived:ResidualMixA")
    add("ClRedEqMixA", d["RedEqMixA"], "f4", "derived:RedEqMixA")
    add("ClPrevShareMixA", d["PrevShareMixA"], "f4", "derived:PrevShareMixA")
    add("ClRedEqMixB", d["RedEqMixB"], "f4", "derived:RedEqMixB")
    add("ClNActMixB", d["NActMixB"], "f0", "derived:NActMixB")
    add("ClRatioLeadLastMixB", d["RatioLeadLastMixB"], "f4", "derived:RatioLeadLastMixB")
    add("ClLeaderMixB", d["LeaderMixB"], "f0", "derived:LeaderMixB")
    # ---- P5 ----
    add("ClDMax", d["DMax"], "f4", "derived:DMax")
    add("ClDMaxBel", d["DMaxBel"], "f4", "derived:DMaxBel")
    add("ClBiasWidth", d["BiasWidth"], "f4", "derived:BiasWidth")
    add("ClBenefit", d["Benefit"], "f4", "derived:Benefit")
    add("ClCostPolicy", d["CostPolicy"], "f4", "derived:CostPolicy")
    add("ClCostNo", d["CostNo"], "f2", "derived:CostNo")
    add("ClQStar", d["QStar"], "f4", "derived:QStar")
    add("ClQStarCol", d["QStarCol"], "f4", "derived:QStarCol")
    add("ClGStar", d["GStar"], "f4", "derived:GStar")
    add("ClHCol", d["HCol"], "f4", "derived:HCol")
    add("ClYtwo", d["Ytwo"], "f4", "derived:Ytwo")
    add("ClDeltaQ", d["DeltaQ"], "f4", "derived:DeltaQ")
    add("ClDMaxBelHalf", d["DMaxBelHalf"], "f4", "derived:DMaxBelHalf")
    add("ClDMaxBelEight", d["DMaxBelEight"], "f4", "derived:DMaxBelEight")
    add("ClBiasWidthHalf", d["BiasWidthHalf"], "f4", "derived:BiasWidthHalf")
    add("ClBiasWidthEight", d["BiasWidthEight"], "f4", "derived:BiasWidthEight")
    add("ClDMaxPTwo", d["DMaxPTwo"], "f4", "derived:DMaxPTwo")
    add("ClDMaxPTen", d["DMaxPTen"], "f4", "derived:DMaxPTen")
    add("ClGStarPTen", d["GStarPTen"], "f4", "derived:GStarPTen")
    add("ClHColPTen", d["HColPTen"], "f4", "derived:HColPTen")
    add("ClDMaxLFifty", d["DMaxLFifty"], "f4", "derived:DMaxLFifty")
    add("ClDMaxLTwohundred", d["DMaxLTwohundred"], "f4", "derived:DMaxLTwohundred")
    add("ClHColLTwohundred", d["HColLTwohundred"], "f4", "derived:HColLTwohundred")
    add("ClDMaxWFifteen", d["DMaxWFifteen"], "f4", "derived:DMaxWFifteen")
    add("ClHColWFifteen", d["HColWFifteen"], "f4", "derived:HColWFifteen")
    add("ClGStarWFifteen", d["GStarWFifteen"], "f4", "derived:GStarWFifteen")
    add("ClDMaxWForty", d["DMaxWForty"], "f4", "derived:DMaxWForty")
    add("ClHColWForty", d["HColWForty"], "f4", "derived:HColWForty")
    add("ClGStarWForty", d["GStarWForty"], "f4", "derived:GStarWForty")
    add("ClDMaxKHalf", d["DMaxKHalf"], "f4", "derived:DMaxKHalf")
    add("ClDMaxKTwo", d["DMaxKTwo"], "f4", "derived:DMaxKTwo")
    add("ClCostDeltaZeroFive", d["CostDeltaZeroFive"], "f4", "derived:CostDeltaZeroFive")
    add("ClBenefitDeltaZeroFive", d["BenefitDeltaZeroFive"], "f4", "derived:BenefitDeltaZeroFive")
    add("ClCostDeltaZeroOneSix", d["CostDeltaZeroOneSix"], "f4", "derived:CostDeltaZeroOneSix")
    add("ClBenefitDeltaZeroOneSix", d["BenefitDeltaZeroOneSix"], "f4", "derived:BenefitDeltaZeroOneSix")
    add("ClQStarHZeroFive", d["QStarHZeroFive"], "f4", "derived:QStarHZeroFive")
    add("ClGStarHZeroFive", d["GStarHZeroFive"], "f4", "derived:GStarHZeroFive")
    add("ClDeltaQHZeroFive", d["DeltaQHZeroFive"], "f4", "derived:DeltaQHZeroFive")
    add("ClCostHZeroFive", d["CostHZeroFive"], "f4", "derived:CostHZeroFive")
    add("ClQStarHTwelve", d["QStarHTwelve"], "f4", "derived:QStarHTwelve")
    add("ClGStarHTwelve", d["GStarHTwelve"], "f4", "derived:GStarHTwelve")
    add("ClDeltaQHTwelve", d["DeltaQHTwelve"], "f4", "derived:DeltaQHTwelve")
    add("ClCostHTwelve", d["CostHTwelve"], "f4", "derived:CostHTwelve")
    add("ClQStarHThirteen", d["QStarHThirteen"], "f4", "derived:QStarHThirteen")
    add("ClGStarHThirteen", d["GStarHThirteen"], "f4", "derived:GStarHThirteen")
    add("ClHColGamHalf", d["HColGamHalf"], "f4", "derived:HColGamHalf")
    add("ClHColGamTwo", d["HColGamTwo"], "f4", "derived:HColGamTwo")
    add("ClQStarGamHalf", d["QStarGamHalf"], "f4", "derived:QStarGamHalf")
    add("ClQStarGamTwo", d["QStarGamTwo"], "f4", "derived:QStarGamTwo")
    add("ClGStarGamTwo", d["GStarGamTwo"], "f4", "derived:GStarGamTwo")
    add("ClCostGamTwo", d["CostGamTwo"], "f4", "derived:CostGamTwo")
    add("ClOverconfBenefit", d["OverconfBenefit"], "f4", "derived:OverconfBenefit")
    add("ClOverconfLoss", d["OverconfLoss"], "f4", "derived:OverconfLoss")
    add("ClOverconfCost", d["OverconfCost"], "f4", "derived:OverconfCost")
    add("ClOverconfTPR", d["OverconfTPR"], "f4", "derived:OverconfTPR")
    add("ClOverconfFPR", d["OverconfFPR"], "f4", "derived:OverconfFPR")
    # ---- deviations, counts, hashes ----
    add("ClPoneDev", d["PoneDev"], "f5", "derived:PoneDev")
    add("ClPtwoDev", d["PtwoDev"], "f5", "derived:PtwoDev")
    add("ClPthreeDev", d["PthreeDev"], "f5", "derived:PthreeDev")
    add("ClPfourDev", d["PfourDev"], "f5", "derived:PfourDev")
    add("ClPfiveDev", d["PfiveDev"], "f5", "derived:PfiveDev")
    add("ClNCond", d["NCond"], "f0", "derived:NCond")
    add("ClNSeeds", d["NSeeds"], "f0", "derived:NSeeds")
    add("ClSeedStride", d["SeedStride"], "f0", "derived:SeedStride")
    add("ClBboot", d["Bboot"], "raw", "derived:Bboot")
    add("ClMAlert", d["MAlert"], "raw", "derived:MAlert")
    add("ClMLadder", d["MLadder"], "raw", "derived:MLadder")
    add("ClMReview", d["MReview"], "raw", "derived:MReview")
    add("ClMPat", d["MPat"], "raw", "derived:MPat")
    add("ClMEvid", d["MEvid"], "raw", "derived:MEvid")
    add("ClNcondPone", d["NcondPone"], "f0", "derived:NcondPone")
    add("ClNcondPtwo", d["NcondPtwo"], "f0", "derived:NcondPtwo")
    add("ClNcondPthree", d["NcondPthree"], "f0", "derived:NcondPthree")
    add("ClNcondPfour", d["NcondPfour"], "f0", "derived:NcondPfour")
    add("ClNcondPfive", d["NcondPfive"], "f0", "derived:NcondPfive")
    add("ClResSha", d["ResSha"], "raw", "derived:ResSha")
    add("ClResShaFull", d["ResShaFull"], "raw", "derived:ResShaFull")
    add("ClTSha", d["TSha"], "raw", "derived:TSha")
    add("ClTShaFull", d["TShaFull"], "raw", "derived:TShaFull")
    add("ClShabits", d["Shabits"], "f0", "derived:Shabits")
    add("ClVerifChecks", d["VerifChecks"], "f0", "verif:n_checks")
    add("ClVerifIdentities", d["VerifIdentities"], "f0", "derived:VerifIdentities")
    add("ClVerifIndependent", d["VerifIndependent"], "f0", "derived:VerifIndependent")
    add("ClVerifGroups", d["VerifGroups"], "f0", "verif:n_groups")
    add("ClVerifFail", d["VerifFail"], "f0", "verif:n_fail")
    add("ClVerifWorst", d["VerifWorst"], "g2", "verif:worst_residual")
    add("ClNBib", d["NBib"], "f0", "bib:n_entries")
    add("ClNBibArxiv", d["NBibArxiv"], "f0", "bib:n_arxiv")
    add("ClNBibDoi", d["NBibDoi"], "f0", "bib:n_doi")
    add("ClNBibMatched", d["NBibMatched"], "f0", "bib:n_matched")
    add("ClNBibCited", d["NBibCited"], "f0", "bib:n_cited")
    add("ClNTables", d["NTables"], "f0", "derived:NTables")
    add("ClNFigs", d["NFigs"], "f0", "derived:NFigs")
    add("ClNTests", d["NTests"], "f0", "derived:NTests")


# ---------------------------------------------------------------------------
# tables
# ---------------------------------------------------------------------------
def _table(caption: str, label: str, colspec: str, header: List[str],
           rows: List[List[str]], size: str = "\\small", note: str | None = None,
           colsep: str | None = None) -> str:
    ncol = len([c for c in colspec if c in "lrcp"])
    if len(header) != ncol:
        raise ValueError("table %s: header %d cols vs spec %d" % (label, len(header), ncol))
    for r in rows:
        if len(r) != ncol:
            raise ValueError("table %s: row has %d cells vs spec %d: %r"
                             % (label, len(r), ncol, r))
    lines = ["\\begin{table}[htbp]", "\\centering", size]
    if colsep is not None:
        lines.append("\\setlength{\\tabcolsep}{%s}" % colsep)
    lines += ["\\caption{%s}\\label{%s}" % (caption, label),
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


def _label(cid: str) -> str:
    out = cid.split("_", 1)[1].replace("_", " ")
    out = re.sub(r"[^A-Za-z0-9 ]", " ", out)
    return out


def build_tables(res: Dict, verif: Dict, bib: Dict) -> List[str]:
    os.makedirs(TABDIR, exist_ok=True)
    conds = res["conditions"]
    names: List[str] = []

    # 1. parameters
    rows = [
        ["Alert fatigue (P1)",
         "$L=\\ClLone$, $p=\\ClPone$, $\\beta=\\ClBetaOne$, $c=\\ClCone$, "
         "$\\kappa=\\ClKapOne$, $\\phi=\\ClPhiOne$"],
        ["Two-group equity (P2)",
         "$\\pi_V=\\ClPiV$, $p_M=\\ClPM$, $p_V=\\ClPV$, $\\beta=\\ClBetaTwo$, "
         "$L=\\ClLTwo$, $c=\\ClCTwo$, $\\Delta=\\ClDeltaTwo$"],
        ["Triage ladder (P3)",
         "$L=\\ClLThree$, $c_n=\\ClCN$, $s_n=\\ClSN$, $c_p=\\ClCP$, $s_p=\\ClSP$, "
         "$c_d=\\ClCD$"],
        ["Review budget (P4)",
         "$L=\\ClLFour$, $n=(\\ClNOne,\\ClNTwo,\\ClNThree,\\ClNFour,\\ClNFive)$,\\newline "
         "$p=(\\ClPFourOne,\\ClPFourTwo,\\ClPFourThree,\\ClPFourFour,\\ClPFourFive)$,\\newline "
         "$v=(\\ClVOne,\\ClVTwo,\\ClVThree,\\ClVFour,\\ClVFive)$,\\newline "
         "$\\gamma=\\ClGamFour$, $B=\\ClBFour$"],
        ["Noisy re-review (P5)",
         "$p=\\ClPFive$, $L=\\ClLFive$, $W=\\ClWFive$, $k=\\ClKFive$, "
         "$\\delta=\\ClDeltaFive$,\\newline $\\kappa=\\ClKapFive$, $h=\\ClHFive$, "
         "$\\rho=\\ClRhoFive$, $\\delta_c=\\ClDClaimFive$, "
         "$\\delta_t=\\ClDTrueFive$"],
    ]
    names.append("tab_params.tex")
    open(os.path.join(TABDIR, "tab_params.tex"), "w").write(_table(
        "Baseline parameters of the five models (Study 26). All values are illustrative "
        "settings, not estimates of any real clinical system.", "tab:params",
        "lp{0.74\\textwidth}", ["Block", "Parameters"], rows, size="\\footnotesize"))

    # 2. P1 conditions
    rows = []
    for cid in _cond_ids(res, "P1"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        rows.append([_label(cid), "%.0f" % h["L"], "%.2f" % h["p"], "%.2f" % h["beta"],
                     "%.1f" % h["c"], "%.2f" % h["kappa"], "%.2f" % h["phi"],
                     "%.4f" % t["z"], "%.4f" % t["t_star"], "%.4f" % t["t_opt"],
                     "%.4f" % t["cost_opt"], "%.4f" % t["nb"],
                     "Y" if t["binds"] >= 0.5 else "N",
                     "Y" if t["survives"] >= 0.5 else "N"])
    names.append("tab_p1_alert.tex")
    open(os.path.join(TABDIR, "tab_p1_alert.tex"), "w").write(_table(
        "P1: alert fatigue. Ratio $z$, unconstrained threshold $t^{\\star}$, constrained "
        "threshold $t_o=\\max\\{t^{\\star},t_{\\rm cap}\\}$, cost at $t_o$, net benefit "
        "$\\mathrm{NB}$ over silence, and whether the fatigue capacity binds (cap) and "
        "the programme survives its fixed cost $\\phi$ (surv.).",
        "tab:p1alert", "lrrrrrrrrrrrcc",
        ["Cond.", "$L$", "$p$", "$\\beta$", "$c$", "$\\kappa$", "$\\phi$", "$z$",
         "$t^{\\star}$", "$t_o$", "$C(t_o)$", "NB", "cap", "surv."],
        rows, size="\\scriptsize"))

    # 3. P2 conditions
    rows = []
    for cid in _cond_ids(res, "P2"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        rows.append([_label(cid), "%.2f" % h["piV"], "%.2f" % h["pM"], "%.2f" % h["pV"],
                     "%.2f" % h["beta"], "%.0f" % h["L"], "%.1f" % h["c"],
                     "%.1f" % h["delta"], "%.4f" % t["tM"], "%.4f" % t["tV"],
                     "%.4f" % t["t_bar"], "%.4f" % t["gap_bar"],
                     "%.4f" % t["sep_cost"], "%.4f" % t["common_cost"],
                     "%.4f" % t["t_be_V"], "Y" if t["participates_bar"] >= 0.5 else "N"])
    names.append("tab_p2_equity.tex")
    open(os.path.join(TABDIR, "tab_p2_equity.tex"), "w").write(_table(
        "P2: two-group equity gap. Group-specific thresholds $t_M^{\\star}$, "
        "$t_V^{\\star}$, pooled common threshold $\\bar t^{\\star}$, FNR gap at the "
        "pooled threshold, cost with separate thresholds and with the common one, the "
        "vulnerable group's break-even threshold $t_{{\\rm be},V}$ (negative net benefit "
        "below it) and whether $V$ still participates at $\\bar t^{\\star}$.",
        "tab:p2equity", "lrrrrrrrrrrrrrrr",
        ["Cond.", "$\\pi_V$", "$p_M$", "$p_V$", "$\\beta$", "$L$", "$c$", "$\\Delta$",
         "$t_M^{\\star}$", "$t_V^{\\star}$", "$\\bar t^{\\star}$", "gap",
         "$C_{\\rm sep}$", "$C_{\\rm com}$", "$t_{{\\rm be},V}$", "$V$ part."],
        rows, size="\\scriptsize", colsep="3.5pt"))

    # 4. P3 conditions
    rows = []
    for cid in _cond_ids(res, "P3"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        active = "-".join(str(i) for i in t["active"])
        rows.append([_label(cid), "%.0f" % h["L"], "%.0f" % h["cn"], "%.2f" % h["sn"],
                     "%.0f" % h["cp"], "%.2f" % h["sp"], "%.0f" % h["cd"],
                     "%.4f" % t["r01"], "%.4f" % t["r12"], "%.4f" % t["r23"],
                     active, "%.4f" % t["pop_cost"]])
    names.append("tab_p3_ladder.tex")
    open(os.path.join(TABDIR, "tab_p3_ladder.tex"), "w").write(_table(
        "P3: risk-stratified triage ladder. Adjacent risk thresholds $r_{01}, r_{12}, "
        "r_{23}$, the instruments on the lower envelope (0 = auto-pass, 1 = nurse, "
        "2 = physician, 3 = work-up) and the population expected cost under a uniform "
        "case mix.",
        "tab:p3ladder", "lrrrrrrrrrrr",
        ["Cond.", "$L$", "$c_n$", "$s_n$", "$c_p$", "$s_p$", "$c_d$", "$r_{01}$",
         "$r_{12}$", "$r_{23}$", "envelope", "$C_{\\rm pop}$"],
        rows, size="\\scriptsize"))

    # 5. P4 conditions
    rows = []
    for cid in _cond_ids(res, "P4"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        e = t["e"]
        rows.append([_label(cid), "%.3f" % h["gamma"], "%.0f" % h["B"],
                     "%.0f" % h["L"], "%d" % t["n_active"], "%.4f" % t["mu"],
                     "%.2f" % e[0], "%.2f" % e[1], "%.2f" % e[2], "%.2f" % e[3],
                     "%.2f" % e[4], "%.2f" % t["residual"],
                     "%.4f" % t["red_vs_equal"]])
    names.append("tab_p4_review.tex")
    open(os.path.join(TABDIR, "tab_p4_review.tex"), "w").write(_table(
        "P4: physician review budget. Water level $\\mu$, number of active classes, "
        "efforts $e_i^{\\star}$, residual harm $R_{\\rm wf}$, and residual harm lower "
        "than the equal split, $(R_{\\rm eq}-R_{\\rm wf})/R_{\\rm eq}$.",
        "tab:p4review", "lrrrrrrrrrrrr",
        ["Cond.", "$\\gamma$", "$B$", "$L$", "act.", "$\\mu$", "$e_1$", "$e_2$",
         "$e_3$", "$e_4$", "$e_5$", "$R_{\\rm wf}$", "vs eq."],
        rows, size="\\scriptsize"))

    # 6. P5 conditions
    rows = []
    for cid in _cond_ids(res, "P5"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        rows.append([_label(cid), "%.2f" % h["p"], "%.0f" % h["L"], "%.0f" % h["W"],
                     "%.1f" % h["k"], "%.2f" % h["delta"], "%.1f" % h["kappa"],
                     "%.2f" % h["h"], "%.4f" % t["delta_max"],
                     "Y" if t["effective_true"] >= 0.5 else "N",
                     "Y" if t["survives"] >= 0.5 else "N",
                     "%.4f" % t["q_star"], "%.4f" % t["G_star"],
                     "%.4f" % t["h_col"], "%.4f" % t["cost_policy"]])
    names.append("tab_p5_rereview.tex")
    open(os.path.join(TABDIR, "tab_p5_rereview.tex"), "w").write(_table(
        "P5: noisy re-review. Separation boundary $\\delta_{\\max}(k)$; `eff.' is whether "
        "fixed-$\\delta$ escalation is effective at $\\delta$ ($\\delta<\\delta_{\\max}(k)$, "
        "$k<pL$); `surv.' is whether the model actually runs a review (for endogenous rows: "
        "$h<h_{\\rm col}$ and $G(q^{\\star})>0$; for fixed-$\\delta$ rows: the policy "
        "escalates, $\\alpha>0$), so a collapsed row such as $h=1.3$ or $\\kappa=0.5$ shows "
        "eff.\\ Y with surv.\\ N and cost $pL$; optimal review time $q^{\\star}$, its value "
        "$G(q^{\\star})$, collapse boundary $h_{\\rm col}$ and the expected cost of the "
        "policy actually chosen.",
        "tab:p5rereview", "lrrrrrrrrrrrrrr",
        ["Cond.", "$p$", "$L$", "$W$", "$k$", "$\\delta$", "$\\kappa$", "$h$",
         "$\\delta_{\\max}$", "eff.", "surv.", "$q^{\\star}$", "$G^{\\star}$", "$h_{\\rm col}$",
         "cost"], rows, size="\\scriptsize"))

    # 7. verification groups
    rows = []
    for gname, gv in verif["groups"].items():
        rows.append([gname.replace("_", "\\_"), "%d" % gv["checks"], "%d" % gv["n_fail"],
                     "%.2e" % gv["max_residual"]])
    rows.append(["\\textbf{total}", "\\textbf{%d}" % verif["n_checks"],
                 "\\textbf{%d}" % verif["n_fail"], "%.2e" % verif["worst_residual"]])
    names.append("tab_verify.tex")
    open(os.path.join(TABDIR, "tab_verify.tex"), "w").write(_table(
        "Independent-route numerical verification (src/verify\\_theory.py): checks, "
        "failures and largest absolute residual per group.", "tab:verify", "lrrr",
        ["Group", "Checks", "Fails", "Max residual"], rows, size="\\footnotesize"))

    # 8. simulation summary
    rows = [
        ["P1 alert fatigue", "A (PCG64)", "%d" % d_cnt(conds, "P1"),
         "%.5f" % _dv(res, verif, bib, "PoneDev")],
        ["P2 two-group equity", "B (MT19937)", "%d" % d_cnt(conds, "P2"),
         "%.5f" % _dv(res, verif, bib, "PtwoDev")],
        ["P3 triage ladder", "A (PCG64)", "%d" % d_cnt(conds, "P3"),
         "%.5f" % _dv(res, verif, bib, "PthreeDev")],
        ["P4 review budget", "A (PCG64)", "%d" % d_cnt(conds, "P4"),
         "%.5f" % _dv(res, verif, bib, "PfourDev")],
        ["P5 noisy re-review", "B (MT19937)", "%d" % d_cnt(conds, "P5"),
         "%.5f" % _dv(res, verif, bib, "PfiveDev")],
        ["\\textbf{total}", "both", "\\textbf{%d}" % _dv(res, verif, bib, "NCond"), "--"],
    ]
    names.append("tab_sim_summary.tex")
    open(os.path.join(TABDIR, "tab_sim_summary.tex"), "w").write(_table(
        "Simulation summary: conditions per proposition, environment, and the largest "
        "absolute deviation between the simulated mean and the closed form "
        "($\\ClNSeeds$ seeds per condition).", "tab:simsummary", "llrr",
        ["Block", "Environment", "Conditions", "Max abs. deviation"], rows,
        size="\\footnotesize"))

    # 9. key thresholds
    rows = [
        ["P1", "$z$, $t^{\\star}$, $t_o$, $\\mathrm{NB}$",
         "%.4f, %.4f, %.4f, %.4f" % (_dv(res, verif, bib, "Zed"),
                                     _dv(res, verif, bib, "TauStar"),
                                     _dv(res, verif, bib, "TauOpt"),
                                     _dv(res, verif, bib, "NB"))],
        ["P1", "$C(t^{\\star})$, $C(t_o)$, $C(0)$, $\\kappa_s$",
         "%.4f, %.4f, %.2f, %.4f" % (_dv(res, verif, bib, "CostStar"),
                                     _dv(res, verif, bib, "CostOpt"),
                                     _dv(res, verif, bib, "CostZero"),
                                     _dv(res, verif, bib, "KapStar"))],
        ["P2", "$\\kappa_V$, $t_M^{\\star}$, $t_V^{\\star}$, $\\bar t^{\\star}$",
         "%.4f, %.4f, %.4f, %.4f" % (_dv(res, verif, bib, "KappaV"),
                                     _dv(res, verif, bib, "TM"),
                                     _dv(res, verif, bib, "TV"),
                                     _dv(res, verif, bib, "TBar"))],
        ["P2", "gap, $C_{\\rm sep}$, $C_{\\rm com}$, $t_{{\\rm be},V}$",
         "%.4f, %.4f, %.4f, %.4f" % (_dv(res, verif, bib, "GapBar"),
                                     _dv(res, verif, bib, "SepCost"),
                                     _dv(res, verif, bib, "CommonCost"),
                                     _dv(res, verif, bib, "TBeV"))],
        ["P3", "$\\rho_1$, $\\rho_2$, $\\rho_3$",
         "%.2f, %.2f, %.2f" % (_dv(res, verif, bib, "RhoOne"),
                               _dv(res, verif, bib, "RhoTwo"),
                               _dv(res, verif, bib, "RhoThree"))],
        ["P3", "$r_{01}$, $r_{12}$, $r_{23}$, $C_{\\rm pop}$",
         "%.4f, %.4f, %.4f, %.4f" % (_dv(res, verif, bib, "ROne"),
                                     _dv(res, verif, bib, "RTwo"),
                                     _dv(res, verif, bib, "RThree"),
                                     _dv(res, verif, bib, "PopCost"))],
        ["P4", "$\\mu$, active, residual, prevented share",
         "%.4f, %d, %.2f, %.4f" % (_dv(res, verif, bib, "Mu"),
                                   _dv(res, verif, bib, "NActive"),
                                   _dv(res, verif, bib, "Residual"),
                                   _dv(res, verif, bib, "PrevShare"))],
        ["P4", "vs equal, vs priority, extra share of $H_{\\rm tot}$",
         "%.4f, %.4f, %.4f" % (_dv(res, verif, bib, "RedEq"),
                               _dv(res, verif, bib, "RedPrio"),
                               _dv(res, verif, bib, "GainEqBase"))],
        ["P5", "$\\delta_{\\max}$, $q^{\\star}$, $G^{\\star}$, $h_{\\rm col}$",
         "%.4f, %.4f, %.4f, %.4f" % (_dv(res, verif, bib, "DMax"),
                                     _dv(res, verif, bib, "QStar"),
                                     _dv(res, verif, bib, "GStar"),
                                     _dv(res, verif, bib, "HCol"))],
        ["P5", "$\\delta_{\\max}^b$, bias width, $\\delta(q^{\\star})$",
         "%.4f, %.4f, %.4f" % (_dv(res, verif, bib, "DMaxBel"),
                               _dv(res, verif, bib, "BiasWidth"),
                               _dv(res, verif, bib, "DeltaQ"))],
    ]
    names.append("tab_key_thresholds.tex")
    open(os.path.join(TABDIR, "tab_key_thresholds.tex"), "w").write(_table(
        "Baseline thresholds of the five propositions.", "tab:keythresholds", "lll",
        ["Prop.", "Quantity", "Baseline value"], rows, size="\\small"))

    if len(names) != N_TABLES:
        raise RuntimeError("expected %d tables, wrote %d" % (N_TABLES, len(names)))
    return names


def d_cnt(conds: Dict, group: str) -> int:
    return sum(1 for c in conds.values() if c["group"] == group)


def _dv(res: Dict, verif: Dict, bib: Dict, key: str):
    return derived(res, verif, bib)[key]


def tex_sources() -> str:
    parts = []
    main = os.path.join(PAPER, "main.tex")
    if os.path.isfile(main):
        parts.append(open(main, encoding="utf-8").read())
    if os.path.isdir(TABDIR):
        for fn in sorted(os.listdir(TABDIR)):
            if fn.endswith(".tex"):
                parts.append(open(os.path.join(TABDIR, fn), encoding="utf-8").read())
    return "\n".join(parts)


def main() -> int:
    res = json.loads(open(RESULTS, encoding="utf-8").read())
    verif = json.loads(open(VERIF, encoding="utf-8").read())
    bib = json.loads(open(BIBV, encoding="utf-8").read()) if os.path.exists(BIBV) else {}
    build_macros(res, verif, bib)
    lines = ["% Generated by src/build_tables.py — do not edit by hand.",
             "% Study 26 macros. Every value resolves to results/triage_results.json,",
             "% results/theory_verification.json or results/bib_verification.json.",
             ""]
    for name in sorted(_macros):
        lines.append("\\newcommand{\\%s}{%s}" % (name, _macros[name]))
    with open(MACROS, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    tables = build_tables(res, verif, bib)
    with open(CLAIMS, "w", encoding="utf-8") as fh:
        json.dump(_claims, fh, indent=1, ensure_ascii=False)
    print("macros: %d, tables: %d -> %s" % (len(_macros), len(tables),
                                             os.path.relpath(PAPER, ROOT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

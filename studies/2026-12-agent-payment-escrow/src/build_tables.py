"""Generate paper/macros.tex, paper/tables/*.tex and results/macro_claims.json from
results/payment_results.json, results/theory_verification.json and
results/bib_verification.json (Study 25).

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

RESULTS = os.path.join(ROOT, "results", "payment_results.json")
VERIF = os.path.join(ROOT, "results", "theory_verification.json")
BIBV = os.path.join(ROOT, "results", "bib_verification.json")
CLAIMS = os.path.join(ROOT, "results", "macro_claims.json")
PAPER = os.path.join(ROOT, "paper")
TABDIR = os.path.join(PAPER, "tables")
MACROS = os.path.join(PAPER, "macros.tex")

P = th.P
FIG_NAMES = ["fig1_escrow.png", "fig2_split.png", "fig3_ladder.png",
             "fig4_kkt_mediation.png"]
N_TABLES = 10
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


def _mv(res: Dict, cid: str, field: str):
    return _cond(res, cid)["meas"][field]["mean"]


# ---------------------------------------------------------------------------
# derived quantities
# ---------------------------------------------------------------------------
def derived(res: Dict, verif: Dict, bib: Dict) -> Dict:
    d: Dict = {}
    conds = res["conditions"]
    groups = [c["group"] for c in conds.values()]

    # ---- P1 baseline and examples ----
    d["Zed"] = th.p1_z(P.V, P.q, P.lam, P.f, P.d)
    d["TauStar"] = th.p1_tau_star(P.V, P.q, P.lam, P.f, P.d)
    d["TauOpt"] = th.p1_tau_opt(P.V, P.q, P.lam, P.f, P.d, P.taumax)
    d["CostOpt"] = th.p1_cost_opt(P.V, P.q, P.lam, P.f, P.d, P.taumax)
    d["CostZero"] = th.p1_cost_immediate(P.V, P.q)
    d["Saving"] = th.p1_saving(P.V, P.q, P.lam, P.f, P.d, P.taumax)
    d["VStar"] = th.p1_V_star(P.d, P.f, P.lam, P.q)
    d["VCap"] = th.p1_V_cap(P.d, P.f, P.lam, P.q, P.taumax)
    d["VBreak"] = th.p1_V_breakeven(P.d, P.f, P.lam, P.q, P.taumax)
    d["CaughtBase"] = 1.0 - math.exp(-P.lam * d["TauOpt"])
    d["TauVfifty"] = _tv(res, "p1_V50", "tau_opt")
    d["CostVfifty"] = _tv(res, "p1_V50", "cost_opt")
    d["SavingVfifty"] = _tv(res, "p1_V50", "saving")
    d["TauVtwohundred"] = _tv(res, "p1_V200", "tau_opt")
    d["SavingVtwohundred"] = _tv(res, "p1_V200", "saving")
    d["TauQtwo"] = _tv(res, "p1_q002", "tau_opt")
    d["TauQten"] = _tv(res, "p1_q010", "tau_opt")
    d["TauLamLow"] = _tv(res, "p1_lam02", "tau_opt")
    d["TauLamHigh"] = _tv(res, "p1_lam12", "tau_opt")
    d["TauFlower"] = _tv(res, "p1_f10", "tau_opt")
    d["TauFhigher"] = _tv(res, "p1_f40", "tau_opt")
    d["TauCapFifteen"] = _tv(res, "p1_cap15", "tau_opt")
    d["CostCapFifteen"] = _tv(res, "p1_cap15", "cost_opt")
    d["SavingCapFifteen"] = _tv(res, "p1_cap15", "saving")
    d["TauCapTwentyfive"] = _tv(res, "p1_cap25", "tau_opt")
    d["TauMixA"] = _tv(res, "p1_mixA", "tau_opt")
    d["TauMixB"] = _tv(res, "p1_mixB", "tau_opt")
    d["TauMixC"] = _tv(res, "p1_mixC", "tau_opt")

    # ---- P2 baseline and examples ----
    d["Astar"] = th.p2_care(P.H2, P.kA2, P.kU2, P.s2, P.gamma2)[0]
    d["Ustar"] = th.p2_care(P.H2, P.kA2, P.kU2, P.s2, P.gamma2)[1]
    d["Aopt"] = th.p2_opt(P.H2, P.kA2, P.kU2)[0]
    d["Uopt"] = th.p2_opt(P.H2, P.kA2, P.kU2)[1]
    d["Jbase"] = th.p2_J(P.H2, P.kA2, P.kU2, P.s2, P.gamma2)
    d["Jopt"] = th.p2_J_opt(P.H2, P.kA2, P.kU2)
    d["Jgap"] = d["Jbase"] - d["Jopt"]
    d["Hcol"] = th.p2_H_col(P.kA2, P.phi2)
    d["Theta"] = th.p2_theta(P.kA2, P.phi2)
    d["TwoTheta"] = 2.0 * d["Theta"]
    d["HpBase"] = (1.0 - P.gamma2) * P.H2
    gam02 = _cond(res, "p2_gamma02")["hyper"]
    d["HpGam"] = (1.0 - gam02["gamma"]) * gam02["H"]
    d["AGamEq"] = _tv(res, "p2_gamma02", "a_eq")
    d["UGamEq"] = _tv(res, "p2_gamma02", "u_eq")
    d["JGamEq"] = _tv(res, "p2_gamma02", "J_eq")
    d["GamKa"] = _tv(res, "p2_gamma02", "k_a")
    sig_gam = 0.5 * (1.0 - gam02["gamma"])
    d["GamGain"] = (sig_gam * gam02["H"]) ** 2 / (2.0 * gam02["kA"])
    d["GamOtherGain"] = (sig_gam * gam02["H"] * (1.0 - d["AGamEq"])) ** 2 / (2.0 * gam02["kU"])
    d["EqSthreeU"] = _tv(res, "p2_s03", "u_eq")
    d["EqSsevenA"] = _tv(res, "p2_s07", "a_eq")
    d["EqAsymA"] = _tv(res, "p2_kA80_kU140", "a_eq")
    d["EqHfortyJ"] = _tv(res, "p2_H40", "J_eq")
    d["EqHfiftyAlone"] = _tv(res, "p2_H50", "a_alone")
    d["ALowShare"] = _tv(res, "p2_s03", "a_N")
    d["UHighShare"] = _tv(res, "p2_s03", "u_N")
    d["AHighShare"] = _tv(res, "p2_s07", "a_N")
    d["ULowShare"] = _tv(res, "p2_s07", "u_N")
    d["AAsymA"] = _tv(res, "p2_kA80_kU140", "a_N")
    d["UAsymA"] = _tv(res, "p2_kA80_kU140", "u_N")
    d["AGam"] = _tv(res, "p2_gamma02", "a_N")
    d["JGam"] = _tv(res, "p2_gamma02", "J")
    d["AGamLow"] = _tv(res, "p2_gamma01", "a_N")
    d["AHforty"] = _tv(res, "p2_H40", "a_N")
    d["AHfifty"] = _tv(res, "p2_H50", "a_N")
    d["AHfiftyfive"] = _tv(res, "p2_H55", "a_N")
    d["AHseventy"] = _tv(res, "p2_H70", "a_N")
    d["AHninety"] = _tv(res, "p2_H90", "a_N")
    d["SplitThreshold"] = 2.0 / 3.0
    d["SplitCross"] = math.sqrt(3.0) - 1.0

    # ---- P3 baseline and examples ----
    d["Vth"] = th.p3_V_esc(P.d3, P.f3, P.lam3, P.q3)
    d["VCapE"] = th.p3_V_cap(P.d3, P.f3, P.lam3, P.q3, P.taumax3)
    d["VES"] = th.p3_V_ES(P.q3, P.f3, P.d3, P.lam3, P.taumax3, P.a3)
    d["VS"] = th.p3_V_S(P.q3, P.a3, P.Lmax3)
    d["VSB"] = th.p3_V_SB(P.q3, P.a3, P.Lmax3, P.r3, P.th3, P.AB3)
    d["ME"] = th.p3_escrow_capped_slope(P.q3, P.lam3, P.taumax3)
    d["Czero"] = th.p3_escrow_capped_intercept(P.q3, P.f3, P.d3, P.lam3, P.taumax3)
    d["SlopeStage"] = P.a3 / P.Lmax3
    d["SlopeBond"] = P.r3 / P.th3
    d["LstarBase"] = _tv(res, "p3_base", "L_star")
    d["CZeroBase"] = _tv(res, "p3_base", "cost_0")
    d["CEBase"] = _tv(res, "p3_base", "cost_E")
    d["CSBase"] = _tv(res, "p3_base", "cost_S")
    d["CBBase"] = _tv(res, "p3_base", "cost_B")
    d["TauOptBase"] = _tv(res, "p3_base", "tau_opt")
    d["StakeBase"] = _tv(res, "p3_base", "bond_stake")
    d["CSVtwo"] = _tv(res, "p3_V2000", "cost_S")
    d["CBVthreefive"] = _tv(res, "p3_V3500", "cost_B")
    d["CEVthreefive"] = _tv(res, "p3_V3500", "cost_E")
    d["CSVtwohundred"] = _tv(res, "p3_V300", "cost_S")
    d["CEVtwohundred"] = _tv(res, "p3_V300", "cost_E")
    d["VSBcheap"] = _tv(res, "p3_AB15", "V_SB")

    # ---- P4(a) baseline ----
    c4 = _cond(res, "p4a_base")
    t4 = c4["theory"]
    d["HarmOne"] = t4["H"][0]
    d["HarmTwo"] = t4["H"][1]
    d["HarmThree"] = t4["H"][2]
    d["HarmFour"] = t4["H"][3]
    d["HarmFive"] = t4["H"][4]
    lead = int(t4["leader"])
    d["LeadIdx"] = lead + 1
    d["LeadRatio"] = t4["H"][lead] / c4["hyper"]["k"][lead]
    d["LeadA"] = t4["a_N"][lead]
    d["LeadAO"] = t4["a_opt"][lead]
    d["LeadGap"] = t4["gap"][lead]
    d["LastA"] = t4["a_N"][4]
    d["LastAO"] = t4["a_opt"][4]
    d["LastGap"] = t4["gap"][4]
    d["RatioLeadLast"] = t4["a_N"][lead] / t4["a_N"][4]
    d["TotalGap"] = t4["total_gap"]
    d["HarmN"] = t4["total_harm_N"]
    d["HarmOpt"] = t4["total_harm_opt"]
    d["LeadRatioSat"] = _tv(res, "p4a_D200", "leader_ratio")
    d["LeadGapSat"] = _tv(res, "p4a_D200", "gap")[1]

    # ---- P4(b) baseline ----
    t4b = _cond(res, "p4b_base")["theory"]
    d["Mu"] = t4b["mu"]
    d["MuClosed"] = t4b["mu_closed"]
    d["NActive"] = t4b["n_active"]
    d["XOne"] = t4b["x"][0]
    d["XTwo"] = t4b["x"][1]
    d["XThree"] = t4b["x"][2]
    d["XFour"] = t4b["x"][3]
    d["XFive"] = t4b["x"][4]
    d["EOne"] = t4b["e"][0]
    d["ETwo"] = t4b["e"][1]
    d["EThree"] = t4b["e"][2]
    d["EFour"] = t4b["e"][3]
    d["Prevented"] = t4b["prevented"]
    d["Residual"] = t4b["residual"]
    d["TotalExposure"] = sum(_cond(res, "p4b_base")["hyper"]["H"])
    d["PrevShare"] = t4b["prevented"] / d["TotalExposure"]
    d["MuBthirty"] = _tv(res, "p4b_B30", "mu")
    d["NActBthirty"] = _tv(res, "p4b_B30", "n_active")
    d["MuBOnehundredtwenty"] = _tv(res, "p4b_B120", "mu")
    d["NActBOnehundredtwenty"] = _tv(res, "p4b_B120", "n_active")
    d["PrevBOnehundredtwenty"] = _tv(res, "p4b_B120", "prevented")
    d["MuBfive"] = _tv(res, "p4b_B5", "mu")
    d["NActBfive"] = _tv(res, "p4b_B5", "n_active")

    # ---- P5 baseline and examples ----
    d["AlphaF"] = th.p5_alpha_F(P.cF5, P.V5)
    d["Dc"] = P.c5 - P.cw5
    d["ThetaReq"] = th.p5_theta_req(P.c5 - P.cw5, P.zeta5, P.cF5, P.V5, P.S5)
    d["DeltaStar"] = th.p5_delta_star(P.c5 - P.cw5, P.zeta5, P.cF5, P.V5, P.S5)
    d["Qstar"] = th.p5_q_star(P.c5 - P.cw5, P.zeta5, P.cF5, P.V5, P.S5, P.kappa5)
    d["Tstar"] = _tv(res, "p5_base", "t_star")
    d["ThetaAt"] = _tv(res, "p5_base", "theta_at")
    d["AlphaAt"] = _tv(res, "p5_base", "alpha_at")
    d["QstarVfifty"] = _tv(res, "p5_V50", "q_star")
    d["QstarVtwohundred"] = _tv(res, "p5_V200", "q_star")
    d["QstarVsixteen"] = _tv(res, "p5_V16", "q_star")
    d["DeltaStarVsixteen"] = _tv(res, "p5_V16", "delta_star")
    d["TstarVsixteen"] = _tv(res, "p5_V16", "t_star")
    d["QstarS80"] = _tv(res, "p5_S80", "q_star")
    d["QstarS20"] = _tv(res, "p5_S20", "q_star")
    d["QstarC35"] = _tv(res, "p5_c35", "q_star")
    d["QstarC25"] = _tv(res, "p5_c25", "q_star")
    d["QstarZeta05"] = _tv(res, "p5_zeta05", "q_star")
    d["QstarZeta01"] = _tv(res, "p5_zeta01", "q_star")
    d["QstarCF12"] = _tv(res, "p5_cF12", "q_star")
    d["QstarCF4"] = _tv(res, "p5_cF4", "q_star")
    d["QstarKap05"] = _tv(res, "p5_kappa05", "q_star")
    d["QstarKap20"] = _tv(res, "p5_kappa20", "q_star")
    d["Vboundary"] = P.cF5 * P.S5 / ((P.c5 - P.cw5) + P.zeta5 * P.cF5 - P.cF5)
    # interior maximum of q*(V) for the baseline P5 parameters (zero below V_b)
    _dc5, _z5, _cf5, _s5, _kp5 = P.c5 - P.cw5, P.zeta5, P.cF5, P.S5, P.kappa5

    def _qstar_of_V(Vx: float) -> float:
        return th.p5_q_star(_dc5, _z5, _cf5, float(Vx), _s5, _kp5)

    _lo5, _hi5 = d["Vboundary"] * (1.0 + 1e-12), 1000.0
    _gr5 = (math.sqrt(5.0) - 1.0) / 2.0
    _c5 = _hi5 - _gr5 * (_hi5 - _lo5)
    _d5 = _lo5 + _gr5 * (_hi5 - _lo5)
    _fc5, _fd5 = _qstar_of_V(_c5), _qstar_of_V(_d5)
    for _ in range(200):
        if _fc5 < _fd5:
            _lo5, _c5, _fc5 = _c5, _d5, _fd5
            _d5 = _lo5 + _gr5 * (_hi5 - _lo5)
            _fd5 = _qstar_of_V(_d5)
        else:
            _hi5, _d5, _fd5 = _d5, _c5, _fc5
            _c5 = _hi5 - _gr5 * (_hi5 - _lo5)
            _fc5 = _qstar_of_V(_c5)
    d["QstarPeakV"] = 0.5 * (_lo5 + _hi5)
    d["QstarPeak"] = _qstar_of_V(d["QstarPeakV"])

    # ---- simulation deviations ----
    dev1 = []
    for cid, c in conds.items():
        if c["group"] != "P1":
            continue
        t, m = c["theory"], c["meas"]
        dev1 += [abs(m["cost"]["mean"] - t["cost_opt"]),
                 abs(m["cost_zero"]["mean"] - t["cost_zero"]),
                 abs(m["caught"]["mean"] - t["caught_prob"])]
    d["PoneDev"] = max(dev1)

    dev2 = []
    for cid, c in conds.items():
        if c["group"] != "P2":
            continue
        t, m = c["theory"], c["meas"]
        dev2 += [abs(m["J_eq"]["mean"] - t["J_eq"]), abs(m["J_opt"]["mean"] - t["J_opt"])]
    d["PtwoDev"] = max(dev2)

    dev3 = []
    for cid, c in conds.items():
        if c["group"] != "P3":
            continue
        t, m = c["theory"], c["meas"]
        for z in ("0", "E", "S", "B"):
            dev3.append(abs(m["cost_" + z]["mean"] - t["cost_" + z]))
        dev3.append(abs(m["forfeit"]["mean"] - c["hyper"]["V"]))
    d["PthreeDev"] = max(dev3)

    dev4a = []
    for cid, c in conds.items():
        if c["group"] != "P4a":
            continue
        t, m = c["theory"], c["meas"]
        for i in range(len(t["harm_N"])):
            dev4a.append(abs(m["harm_%d" % i]["mean"] - t["harm_N"][i]))
            dev4a.append(abs(m["acc_%d" % i]["mean"] - t["acc_N"][i]))
    d["PfourADev"] = max(dev4a)

    dev4b = []
    for cid, c in conds.items():
        if c["group"] != "P4b":
            continue
        t, m = c["theory"], c["meas"]
        for i in range(len(t["r"])):
            dev4b.append(abs(m["r_%d" % i]["mean"] - t["r"][i]))
    d["PfourBDev"] = max(dev4b)

    dev5 = []
    for cid, c in conds.items():
        if c["group"] != "P5":
            continue
        t, m = c["theory"], c["meas"]
        for mf, tf in (("theta", "theta_at"), ("alpha", "alpha_at"),
                       ("margin", "margin_at"), ("fmargin", "fmargin_at"),
                       ("cheat_gain", "cheat_gain_at")):
            dev5.append(abs(m[mf]["mean"] - t[tf]))
    d["PfiveDev"] = max(dev5)

    # ---- counts, constants, hashes ----
    d["NCond"] = len(conds)
    d["NSeeds"] = res["meta"]["n_seeds"]
    k = res["meta"]["constants"]
    d["Bboot"] = "{:,}".format(k["B_BOOT"])
    d["Mescrow"] = "{:,}".format(k["M_ESCROW"])
    d["Mfirm"] = "{:,}".format(k["M_FIRM"])
    d["Mmediate"] = "{:,}".format(k["M_MEDIATE"])
    d["Mtx"] = "{:,}".format(k["M_TX"])
    d["Mclaim"] = "{:,}".format(k["M_CLAIM"])
    d["Dtx"] = "{:,}".format(int(k["D_TX"]))
    for key, grp in (("NcondPone", "P1"), ("NcondPtwo", "P2"), ("NcondPthree", "P3"),
                     ("NcondPfourA", "P4a"), ("NcondPfourB", "P4b"),
                     ("NcondPfive", "P5")):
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
    add("ApVone", P.V, "f0", "param:V")
    add("ApQone", P.q, "f2", "param:q")
    add("ApLamOne", P.lam, "f1", "param:lam")
    add("ApFone", P.f, "f1", "param:f")
    add("ApDone", P.d, "f0", "param:d")
    add("ApTmaxOne", P.taumax, "f1", "param:taumax")
    add("ApHtwo", P.H2, "f0", "param:H2")
    add("ApKA", P.kA2, "f0", "param:kA2")
    add("ApKU", P.kU2, "f0", "param:kU2")
    add("ApSh", P.s2, "f2", "param:s2")
    add("ApGam", P.gamma2, "f1", "param:gamma2")
    add("ApPhi", P.phi2, "f1", "param:phi2")
    add("ApQthree", P.q3, "f2", "param:q3")
    add("ApLamThree", P.lam3, "f1", "param:lam3")
    add("ApFthree", P.f3, "f1", "param:f3")
    add("ApDthree", P.d3, "f0", "param:d3")
    add("ApTmaxThree", P.taumax3, "f1", "param:taumax3")
    add("ApAthree", P.a3, "f1", "param:a3")
    add("ApLmax", P.Lmax3, "f0", "param:Lmax3")
    add("ApRthree", P.r3, "f4", "param:r3")
    add("ApThetaThree", P.th3, "f1", "param:th3")
    add("ApABthree", P.AB3, "f0", "param:AB3")
    add("ApVthree", P.V3, "f0", "param:V3")
    add("ApDfour", P.D4, "f0", "param:D4")
    add("ApVolOne", P.n4[0], "f0", "param:n4.0")
    add("ApVolTwo", P.n4[1], "f0", "param:n4.1")
    add("ApVolThree", P.n4[2], "f0", "param:n4.2")
    add("ApVolFour", P.n4[3], "f0", "param:n4.3")
    add("ApVolFive", P.n4[4], "f0", "param:n4.4")
    add("ApRiskOne", P.q4[0], "f3", "param:q4.0")
    add("ApRiskTwo", P.q4[1], "f3", "param:q4.1")
    add("ApRiskThree", P.q4[2], "f3", "param:q4.2")
    add("ApRiskFour", P.q4[3], "f3", "param:q4.3")
    add("ApRiskFive", P.q4[4], "f2", "param:q4.4")
    add("ApCostOne", P.k4[0], "f0", "param:k4.0")
    add("ApCostTwo", P.k4[1], "f0", "param:k4.1")
    add("ApCostThree", P.k4[2], "f0", "param:k4.2")
    add("ApCostFour", P.k4[3], "f0", "param:k4.3")
    add("ApCostFive", P.k4[4], "f0", "param:k4.4")
    add("ApBetaFour", P.beta4, "f1", "param:beta4")
    add("ApGamFour", P.gamma4, "f2", "param:gamma4")
    add("ApBudFour", P.B4, "f0", "param:B4")
    add("ApVfive", P.V5, "f0", "param:V5")
    add("ApPenFive", P.S5, "f0", "param:S5")
    add("ApCfive", P.c5, "f0", "param:c5")
    add("ApCwFive", P.cw5, "f0", "param:cw5")
    add("ApCFfive", P.cF5, "f0", "param:cF5")
    add("ApZeta", P.zeta5, "f2", "param:zeta5")
    add("ApKappa", P.kappa5, "f1", "param:kappa5")
    # ---- P1 ----
    add("ApZed", d["Zed"], "f2", "derived:Zed")
    add("ApTauStar", d["TauStar"], "f4", "derived:TauStar")
    add("ApTauOpt", d["TauOpt"], "f4", "derived:TauOpt")
    add("ApCostOpt", d["CostOpt"], "f4", "derived:CostOpt")
    add("ApCostZero", d["CostZero"], "f2", "derived:CostZero")
    add("ApSaving", d["Saving"], "f4", "derived:Saving")
    add("ApVStar", d["VStar"], "f0", "derived:VStar")
    add("ApVCap", d["VCap"], "f1", "derived:VCap")
    add("ApVBreak", d["VBreak"], "f1", "derived:VBreak")
    add("ApCaughtBase", d["CaughtBase"], "f4", "derived:CaughtBase")
    add("ApTauVfifty", d["TauVfifty"], "f1", "derived:TauVfifty")
    add("ApCostVfifty", d["CostVfifty"], "f2", "derived:CostVfifty")
    add("ApSavingVfifty", d["SavingVfifty"], "f1", "derived:SavingVfifty")
    add("ApTauVtwohundred", d["TauVtwohundred"], "f4", "derived:TauVtwohundred")
    add("ApSavingVtwohundred", d["SavingVtwohundred"], "f4", "derived:SavingVtwohundred")
    add("ApTauQtwo", d["TauQtwo"], "f4", "derived:TauQtwo")
    add("ApTauQten", d["TauQten"], "f4", "derived:TauQten")
    add("ApTauLamLow", d["TauLamLow"], "f4", "derived:TauLamLow")
    add("ApTauLamHigh", d["TauLamHigh"], "f4", "derived:TauLamHigh")
    add("ApTauFlower", d["TauFlower"], "f4", "derived:TauFlower")
    add("ApTauFhigher", d["TauFhigher"], "f4", "derived:TauFhigher")
    add("ApTauCapFifteen", d["TauCapFifteen"], "f2", "derived:TauCapFifteen")
    add("ApCostCapFifteen", d["CostCapFifteen"], "f4", "derived:CostCapFifteen")
    add("ApSavingCapFifteen", d["SavingCapFifteen"], "f4", "derived:SavingCapFifteen")
    add("ApTauCapTwentyfive", d["TauCapTwentyfive"], "f2", "derived:TauCapTwentyfive")
    add("ApTauMixA", d["TauMixA"], "f2", "derived:TauMixA")
    add("ApTauMixB", d["TauMixB"], "f4", "derived:TauMixB")
    add("ApTauMixC", d["TauMixC"], "f1", "derived:TauMixC")
    # ---- P2 ----
    add("ApAstar", d["Astar"], "f4", "derived:Astar")
    add("ApUstar", d["Ustar"], "f4", "derived:Ustar")
    add("ApAopt", d["Aopt"], "f4", "derived:Aopt")
    add("ApUopt", d["Uopt"], "f4", "derived:Uopt")
    add("ApJbase", d["Jbase"], "f4", "derived:Jbase")
    add("ApJopt", d["Jopt"], "f4", "derived:Jopt")
    add("ApJgap", d["Jgap"], "f4", "derived:Jgap")
    add("ApHcol", d["Hcol"], "f1", "derived:Hcol")
    add("ApTheta", d["Theta"], "f1", "derived:Theta")
    add("ApHpBase", d["HpBase"], "f1", "derived:HpBase")
    add("ApHpGam", d["HpGam"], "f1", "derived:HpGam")
    add("ApALowShare", d["ALowShare"], "f4", "derived:ALowShare")
    add("ApUHighShare", d["UHighShare"], "f4", "derived:UHighShare")
    add("ApAHighShare", d["AHighShare"], "f4", "derived:AHighShare")
    add("ApULowShare", d["ULowShare"], "f4", "derived:ULowShare")
    add("ApAAsymA", d["AAsymA"], "f4", "derived:AAsymA")
    add("ApUAsymA", d["UAsymA"], "f4", "derived:UAsymA")
    add("ApAGam", d["AGam"], "f4", "derived:AGam")
    add("ApJGam", d["JGam"], "f4", "derived:JGam")
    add("ApAGamEq", d["AGamEq"], "f4", "derived:AGamEq")
    add("ApJGamEq", d["JGamEq"], "f4", "derived:JGamEq")
    add("ApGamKa", d["GamKa"], "f2", "derived:GamKa")
    add("ApGamGain", d["GamGain"], "f2", "derived:GamGain")
    add("ApGamOtherGain", d["GamOtherGain"], "f3", "derived:GamOtherGain")
    add("ApTwoTheta", d["TwoTheta"], "f1", "derived:TwoTheta")
    add("ApEqSthreeU", d["EqSthreeU"], "f4", "derived:EqSthreeU")
    add("ApEqSsevenA", d["EqSsevenA"], "f4", "derived:EqSsevenA")
    add("ApEqAsymA", d["EqAsymA"], "f4", "derived:EqAsymA")
    add("ApEqHfortyJ", d["EqHfortyJ"], "f2", "derived:EqHfortyJ")
    add("ApEqHfiftyAlone", d["EqHfiftyAlone"], "f4", "derived:EqHfiftyAlone")
    add("ApAGamLow", d["AGamLow"], "f4", "derived:AGamLow")
    add("ApAHforty", d["AHforty"], "f4", "derived:AHforty")
    add("ApAHfifty", d["AHfifty"], "f4", "derived:AHfifty")
    add("ApAHfiftyfive", d["AHfiftyfive"], "f4", "derived:AHfiftyfive")
    add("ApAHseventy", d["AHseventy"], "f4", "derived:AHseventy")
    add("ApAHninety", d["AHninety"], "f4", "derived:AHninety")
    add("ApSplitThreshold", d["SplitThreshold"], "f4", "derived:SplitThreshold")
    add("ApSplitCross", d["SplitCross"], "f4", "derived:SplitCross")
    # ---- P3 ----
    add("ApVth", d["Vth"], "f1", "derived:Vth")
    add("ApVCapE", d["VCapE"], "f2", "derived:VCapE")
    add("ApVES", d["VES"], "f2", "derived:VES")
    add("ApVS", d["VS"], "f2", "derived:VS")
    add("ApVSB", d["VSB"], "f2", "derived:VSB")
    add("ApME", d["ME"], "f6", "derived:ME")
    add("ApCzero", d["Czero"], "f4", "derived:Czero")
    add("ApSlopeStage", d["SlopeStage"], "f4", "derived:SlopeStage")
    add("ApSlopeBond", d["SlopeBond"], "f4", "derived:SlopeBond")
    add("ApLstarBase", d["LstarBase"], "f2", "derived:LstarBase")
    add("ApCZeroBase", d["CZeroBase"], "f2", "derived:CZeroBase")
    add("ApCEBase", d["CEBase"], "f4", "derived:CEBase")
    add("ApCSBase", d["CSBase"], "f4", "derived:CSBase")
    add("ApCBBase", d["CBBase"], "f2", "derived:CBBase")
    add("ApTauOptBase", d["TauOptBase"], "f1", "derived:TauOptBase")
    add("ApStakeBase", d["StakeBase"], "f0", "derived:StakeBase")
    add("ApCSVtwo", d["CSVtwo"], "f4", "derived:CSVtwo")
    add("ApCBVthreefive", d["CBVthreefive"], "f2", "derived:CBVthreefive")
    add("ApCEVthreefive", d["CEVthreefive"], "f4", "derived:CEVthreefive")
    add("ApCSVtwohundred", d["CSVtwohundred"], "f4", "derived:CSVtwohundred")
    add("ApCEVtwohundred", d["CEVtwohundred"], "f4", "derived:CEVtwohundred")
    add("ApVSBcheap", d["VSBcheap"], "f2", "derived:VSBcheap")
    # ---- P4(a) ----
    add("ApHarmOne", d["HarmOne"], "f0", "derived:HarmOne")
    add("ApHarmTwo", d["HarmTwo"], "f0", "derived:HarmTwo")
    add("ApHarmThree", d["HarmThree"], "f0", "derived:HarmThree")
    add("ApHarmFour", d["HarmFour"], "f0", "derived:HarmFour")
    add("ApHarmFive", d["HarmFive"], "f0", "derived:HarmFive")
    add("ApLeadIdx", d["LeadIdx"], "f0", "derived:LeadIdx")
    add("ApLeadRatio", d["LeadRatio"], "f3", "derived:LeadRatio")
    add("ApLeadA", d["LeadA"], "f4", "derived:LeadA")
    add("ApLeadAO", d["LeadAO"], "f4", "derived:LeadAO")
    add("ApLeadGap", d["LeadGap"], "f4", "derived:LeadGap")
    add("ApLastA", d["LastA"], "f4", "derived:LastA")
    add("ApLastAO", d["LastAO"], "f4", "derived:LastAO")
    add("ApLastGap", d["LastGap"], "f4", "derived:LastGap")
    add("ApRatioLeadLast", d["RatioLeadLast"], "f2", "derived:RatioLeadLast")
    add("ApTotalGap", d["TotalGap"], "f4", "derived:TotalGap")
    add("ApHarmN", d["HarmN"], "f2", "derived:HarmN")
    add("ApHarmOpt", d["HarmOpt"], "f2", "derived:HarmOpt")
    add("ApLeadRatioSat", d["LeadRatioSat"], "f2", "derived:LeadRatioSat")
    add("ApLeadGapSat", d["LeadGapSat"], "f4", "derived:LeadGapSat")
    # ---- P4(b) ----
    add("ApMu", d["Mu"], "f4", "derived:Mu")
    add("ApMuClosed", d["MuClosed"], "f4", "derived:MuClosed")
    add("ApNActive", d["NActive"], "f0", "derived:NActive")
    add("ApXOne", d["XOne"], "f2", "derived:XOne")
    add("ApXTwo", d["XTwo"], "f2", "derived:XTwo")
    add("ApXThree", d["XThree"], "f2", "derived:XThree")
    add("ApXFour", d["XFour"], "f2", "derived:XFour")
    add("ApXFive", d["XFive"], "f2", "derived:XFive")
    add("ApEOne", d["EOne"], "f4", "derived:EOne")
    add("ApETwo", d["ETwo"], "f4", "derived:ETwo")
    add("ApEThree", d["EThree"], "f4", "derived:EThree")
    add("ApEFour", d["EFour"], "f4", "derived:EFour")
    add("ApPrevented", d["Prevented"], "f4", "derived:Prevented")
    add("ApResidual", d["Residual"], "f4", "derived:Residual")
    add("ApTotalExposure", d["TotalExposure"], "f0", "derived:TotalExposure")
    add("ApPrevShare", d["PrevShare"], "f4", "derived:PrevShare")
    add("ApMuBthirty", d["MuBthirty"], "f4", "derived:MuBthirty")
    add("ApNActBthirty", d["NActBthirty"], "f0", "derived:NActBthirty")
    add("ApMuBOnehundredtwenty", d["MuBOnehundredtwenty"], "f4", "derived:MuBOnehundredtwenty")
    add("ApNActBOnehundredtwenty", d["NActBOnehundredtwenty"], "f0",
        "derived:NActBOnehundredtwenty")
    add("ApPrevBOnehundredtwenty", d["PrevBOnehundredtwenty"], "f4",
        "derived:PrevBOnehundredtwenty")
    add("ApMuBfive", d["MuBfive"], "f4", "derived:MuBfive")
    add("ApNActBfive", d["NActBfive"], "f0", "derived:NActBfive")
    # ---- P5 ----
    add("ApAlphaF", d["AlphaF"], "f4", "derived:AlphaF")
    add("ApDc", d["Dc"], "f0", "derived:Dc")
    add("ApThetaReq", d["ThetaReq"], "f4", "derived:ThetaReq")
    add("ApDeltaStar", d["DeltaStar"], "f4", "derived:DeltaStar")
    add("ApQstar", d["Qstar"], "f4", "derived:Qstar")
    add("ApTstar", d["Tstar"], "f4", "derived:Tstar")
    add("ApThetaAt", d["ThetaAt"], "f4", "derived:ThetaAt")
    add("ApAlphaAt", d["AlphaAt"], "f4", "derived:AlphaAt")
    add("ApQstarVfifty", d["QstarVfifty"], "f4", "derived:QstarVfifty")
    add("ApQstarVtwohundred", d["QstarVtwohundred"], "f4", "derived:QstarVtwohundred")
    add("ApQstarVsixteen", d["QstarVsixteen"], "f4", "derived:QstarVsixteen")
    add("ApDeltaStarVsixteen", d["DeltaStarVsixteen"], "f4", "derived:DeltaStarVsixteen")
    add("ApTstarVsixteen", d["TstarVsixteen"], "f4", "derived:TstarVsixteen")
    add("ApQstarSeighty", d["QstarS80"], "f4", "derived:QstarS80")
    add("ApQstarStwenty", d["QstarS20"], "f4", "derived:QstarS20")
    add("ApQstarCthirtyfive", d["QstarC35"], "f4", "derived:QstarC35")
    add("ApQstarCtwentyfive", d["QstarC25"], "f4", "derived:QstarC25")
    add("ApQstarZetafive", d["QstarZeta05"], "f4", "derived:QstarZeta05")
    add("ApQstarZetaone", d["QstarZeta01"], "f4", "derived:QstarZeta01")
    add("ApQstarCFtwelve", d["QstarCF12"], "f4", "derived:QstarCF12")
    add("ApQstarCFfour", d["QstarCF4"], "f4", "derived:QstarCF4")
    add("ApQstarKaphalf", d["QstarKap05"], "f4", "derived:QstarKap05")
    add("ApQstarKaptwo", d["QstarKap20"], "f4", "derived:QstarKap20")
    add("ApVboundary", d["Vboundary"], "f2", "derived:Vboundary")
    add("ApQstarPeak", d["QstarPeak"], "f4", "derived:QstarPeak")
    add("ApQstarPeakV", d["QstarPeakV"], "f1", "derived:QstarPeakV")
    # ---- deviations, counts, hashes ----
    add("ApPoneDev", d["PoneDev"], "f5", "derived:PoneDev")
    add("ApPtwoDev", d["PtwoDev"], "f5", "derived:PtwoDev")
    add("ApPthreeDev", d["PthreeDev"], "f4", "derived:PthreeDev")
    add("ApPfourADev", d["PfourADev"], "f3", "derived:PfourADev")
    add("ApPfourBDev", d["PfourBDev"], "f5", "derived:PfourBDev")
    add("ApPfiveDev", d["PfiveDev"], "f5", "derived:PfiveDev")
    add("ApNCond", d["NCond"], "f0", "derived:NCond")
    add("ApNSeeds", d["NSeeds"], "f0", "derived:NSeeds")
    add("ApBboot", d["Bboot"], "raw", "derived:Bboot")
    add("ApMescrow", d["Mescrow"], "raw", "derived:Mescrow")
    add("ApMfirm", d["Mfirm"], "raw", "derived:Mfirm")
    add("ApMmediate", d["Mmediate"], "raw", "derived:Mmediate")
    add("ApMtx", d["Mtx"], "raw", "derived:Mtx")
    add("ApMclaim", d["Mclaim"], "raw", "derived:Mclaim")
    add("ApDtx", d["Dtx"], "raw", "derived:Dtx")
    add("ApNcondPone", d["NcondPone"], "f0", "derived:NcondPone")
    add("ApNcondPtwo", d["NcondPtwo"], "f0", "derived:NcondPtwo")
    add("ApNcondPthree", d["NcondPthree"], "f0", "derived:NcondPthree")
    add("ApNcondPfourA", d["NcondPfourA"], "f0", "derived:NcondPfourA")
    add("ApNcondPfourB", d["NcondPfourB"], "f0", "derived:NcondPfourB")
    add("ApNcondPfive", d["NcondPfive"], "f0", "derived:NcondPfive")
    add("ApResSha", d["ResSha"], "raw", "derived:ResSha")
    add("ApResShaFull", d["ResShaFull"], "raw", "derived:ResShaFull")
    add("ApShabits", d["Shabits"], "f0", "derived:Shabits")
    add("ApVerifChecks", d["VerifChecks"], "f0", "verif:n_checks")
    add("ApVerifGroups", d["VerifGroups"], "f0", "verif:n_groups")
    add("ApVerifFail", d["VerifFail"], "f0", "verif:n_fail")
    add("ApVerifWorst", d["VerifWorst"], "g2", "verif:worst_residual")
    add("ApNBib", d["NBib"], "f0", "bib:n_entries")
    add("ApNBibArxiv", d["NBibArxiv"], "f0", "bib:n_arxiv")
    add("ApNBibDoi", d["NBibDoi"], "f0", "bib:n_doi")
    add("ApNBibMatched", d["NBibMatched"], "f0", "bib:n_matched")
    add("ApNBibCited", d["NBibCited"], "f0", "bib:n_cited")
    add("ApNTables", d["NTables"], "f0", "derived:NTables")
    add("ApNFigs", d["NFigs"], "f0", "derived:NFigs")
    add("ApNTests", d["NTests"], "f0", "derived:NTests")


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


def _label(cid: str) -> str:
    s = cid.split("_", 1)[1]
    return s.replace("_", " ").replace("gamma", "g").replace("kappa", "k")


def build_tables(res: Dict, verif: Dict, bib: Dict) -> List[str]:
    os.makedirs(TABDIR, exist_ok=True)
    conds = res["conditions"]
    names: List[str] = []

    # 1. parameters
    rows = [
        ["Escrow (P1)",
         "$V=\\ApVone$, $q=\\ApQone$, $\\lambda=\\ApLamOne$, $f=\\ApFone$, "
         "$d=\\ApDone$, $\\tau_{\\max}=\\ApTmaxOne$"],
        ["Liability split (P2)",
         "$H=\\ApHtwo$, $k_A=\\ApKA$, $k_U=\\ApKU$, $s=\\ApSh$, "
         "$\\gamma=\\ApGam$, $\\phi=\\ApPhi$"],
        ["Instrument ladder (P3)",
         "$q=\\ApQthree$, $\\lambda=\\ApLamThree$, $f=\\ApFthree$, $d=\\ApDthree$, "
         "$\\tau_{\\max}=\\ApTmaxThree$, $a=\\ApAthree$, $L_{\\max}=\\ApLmax$,\newline "
         "$r=\\ApRthree$, $\\theta=\\ApThetaThree$, $A_B=\\ApABthree$, baseline $V=\\ApVthree$"],
        ["Asymmetric classes (P4a)",
         "$D=\\ApDfour$, $n=(\\ApVolOne,\\ApVolTwo,\\ApVolThree,\\ApVolFour,\\ApVolFive)$,\newline "
         "$q_0=(\\ApRiskOne,\\ApRiskTwo,\\ApRiskThree,\\ApRiskFour,\\ApRiskFive)$,\newline "
         "$k=(\\ApCostOne,\\ApCostTwo,\\ApCostThree,\\ApCostFour,\\ApCostFive)$,\newline "
         "$\\beta=\\ApBetaFour$"],
        ["Mediation budget (P4b)",
         "$\\gamma=\\ApGamFour$, $B=\\ApBudFour$ (exposures $H_i$ from P4a)"],
        ["Noisy mediation (P5)",
         "$V=\\ApVfive$, $S=\\ApPenFive$, $c=\\ApCfive$, $c_w=\\ApCwFive$, "
         "$c_F=\\ApCFfive$, $\\zeta=\\ApZeta$, $\\kappa=\\ApKappa$"],
    ]
    names.append("tab_params.tex")
    open(os.path.join(TABDIR, "tab_params.tex"), "w").write(_table(
        "Baseline parameters of the five models (Study 25). All values are illustrative "
        "settings, not estimates of any real system.", "tab:params",
        "lp{0.72\\textwidth}", ["Block", "Parameters"], rows, size="\\footnotesize"))

    # 2. P1 conditions
    rows = []
    for cid in _cond_ids(res, "P1"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        cap = "Y" if t["capped"] >= 0.5 and t["interior"] >= 0.5 else "N"
        rows.append([_label(cid), "%.0f" % h["V"], "%.2f" % h["q"], "%.1f" % h["lam"],
                     "%.1f" % h["f"], "%.0f" % h["d"], "%.1f" % h["taumax"],
                     "%.4f" % t["tau_star"], "%.4f" % t["tau_opt"],
                     "%.4f" % t["cost_opt"], "%.2f" % t["cost_zero"],
                     "%.4f" % t["saving"], cap])
    names.append("tab_p1_escrow.tex")
    open(os.path.join(TABDIR, "tab_p1_escrow.tex"), "w").write(_table(
        "P1: escrow delay. Optimal uncapped delay $\\tau^{\\star}$, capped delay "
        "$\\tau_o=\\min\\{\\tau^{\\star},\\tau_{\\max}\\}$, expected cost at $\\tau_o$, "
        "cost of immediate payment $C(0)=qV$, saving $C(0)-C(\\tau_o)$, and whether the cap "
        "binds (Y when $\\tau^{\\star}\\ge\\tau_{\\max}$ and $z>1$).",
        "tab:p1escrow", "lrrrrrrrrrrrc",
        ["Cond.", "$V$", "$q$", "$\\lambda$", "$f$", "$d$", "$\\tau_{\\max}$",
         "$\\tau^{\\star}$", "$\\tau_o$", "$C(\\tau_o)$", "$C(0)$", "saving", "cap"],
        rows, size="\\scriptsize"))

    # 3. P2 conditions (equilibrium care by participation regime)
    rows = []
    for cid in _cond_ids(res, "P2"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        reg = t["regime"] + ("*" if t["boundary"] >= 0.5 else "")
        rows.append([_label(cid), "%.0f" % h["H"], "%.0f" % h["kA"], "%.0f" % h["kU"],
                     "%.2f" % h["s"], "%.2f" % h["gamma"], "%.1f" % h["phi"],
                     "%.4f" % t["a_eq"], "%.4f" % t["u_eq"], "%.4f" % t["a_opt"],
                     "%.2f" % t["J_eq"], "%.2f" % t["J_opt"], reg])
    names.append("tab_p2_split.tex")
    open(os.path.join(TABDIR, "tab_p2_split.tex"), "w").write(_table(
        "P2: liability split. Equilibrium care $(a^{\\rm eq},u^{\\rm eq})$ and equilibrium "
        "social cost $J^{\\rm eq}$ (set-up costs $\\phi$ excluded), first-best social audit "
        "$a^o$ and cost $J^o$, and participation regime: \\emph{both} = symmetric "
        "interior equilibrium $(a^N,u^N)$ of \\eqref{eq:p2care} with both participation "
        "constraints satisfied ($k_Aa^N>\\theta_A$ and $k_Uu^N>\\theta_U$; equality is "
        "the starred boundary); \\emph{asym} = "
        "single-party entry equilibrium (one party alone takes care $\\sigma_iH/k_i$, the "
        "other zero); \\emph{zero} = both take zero care ($J^{\\rm eq}=H$). An asterisk "
        "marks a participation boundary (indifferent party); where the regime is not "
        "\\emph{both} the interior-formula solution violates a participation constraint "
        "and is not an equilibrium.",
        "tab:p2split", "lrrrrrrrrrrrc",
        ["Cond.", "$H$", "$k_A$", "$k_U$", "$s$", "$\\gamma$", "$\\phi$",
         "$a^{\\rm eq}$", "$u^{\\rm eq}$", "$a^o$", "$J^{\\rm eq}$", "$J^o$", "regime"],
        rows, size="\\scriptsize"))

    # 4. P3 ladder conditions
    rows = []
    for cid in _cond_ids(res, "P3"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        rows.append([_label(cid), "%.0f" % h["V"], "%.2f" % h["q"], "%.1f" % h["lam"],
                     "%.1f" % h["taumax"], "%.1f" % h["a"], "%.0f" % h["Lmax"],
                     "%.2f" % t["tau_opt"], "%.1f" % t["L_star"],
                     "%.2f" % t["cost_0"], "%.2f" % t["cost_E"],
                     "%.2f" % t["cost_S"], "%.2f" % t["cost_B"], t["choice"]])
    names.append("tab_p3_ladder.tex")
    open(os.path.join(TABDIR, "tab_p3_ladder.tex"), "w").write(_table(
        "P3: instrument ladder at the condition's transaction value $V$. Optimal escrow "
        "delay $\\tau_o$, per-stage limit $L^{\\star}$, expected social cost of immediate "
        "payment (0), escrow (E), staged payment (S) and seller bond (B), and the "
        "cost-minimising instrument.",
        "tab:p3ladder", "lrrrrrrrrrrrrc",
        ["Cond.", "$V$", "$q$", "$\\lambda$", "$\\tau_{\\max}$", "$a$", "$L_{\\max}$",
         "$\\tau_o$", "$L^{\\star}$", "$C_0$", "$C_E$", "$C_S$", "$C_B$", "choice"],
        rows, size="\\scriptsize"))

    # 5. P4(a) conditions (leader row per condition)
    rows = []
    for cid in _cond_ids(res, "P4a"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        i = int(t["leader"])
        rows.append([_label(cid), "%.0f" % h["D"], "%.2f" % h["beta"],
                     "%d" % (i + 1), "%.3f" % t["leader_ratio"],
                     "%.4f" % t["a_N"][i], "%.4f" % t["a_opt"][i],
                     "%.4f" % t["gap"][i], "%.4f" % t["total_gap"],
                     "%.2f" % t["total_harm_N"], "%.2f" % t["total_harm_opt"]])
    names.append("tab_p4_asym.tex")
    open(os.path.join(TABDIR, "tab_p4_asym.tex"), "w").write(_table(
        "P4(a): five asymmetric agent classes. Leader class (largest $H_i/k_i$), its "
        "ratio $H_i/k_i$, private and socially optimal audit of the leader, leader gap, "
        "sum of gaps over classes, and total expected harm $\\sum H_i(1-a_i)$ under "
        "private choices and at the optimum.",
        "tab:p4asym", "lrrrrrrrrrr",
        ["Cond.", "$D$", "$\\beta$", "leader", "$H/k$", "$a^N$", "$a^o$", "gap",
         "sum gap", "harm$_N$", "harm$_o$"], rows, size="\\scriptsize"))

    # 6. P4(b) conditions
    rows = []
    for cid in _cond_ids(res, "P4b"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        e = t["e"]
        rows.append([_label(cid), "%.2f" % h["gamma"], "%.0f" % h["B"],
                     "%.4f" % t["mu"], "%d" % t["n_active"],
                     "%.2f" % e[0], "%.2f" % e[1], "%.2f" % e[2], "%.2f" % e[3],
                     "%.2f" % e[4], "%.2f" % t["prevented"]])
    names.append("tab_p4_kkt.tex")
    open(os.path.join(TABDIR, "tab_p4_kkt.tex"), "w").write(_table(
        "P4(b): KKT water-filling of the dispute-mediation budget. Water level $\\mu$, "
        "number of active classes, efforts $e_i^{\\star}$, and prevented dispute loss "
        "$\\sum_{i\\in\\mathcal A}(H_i-\\mu/\\gamma)$.",
        "tab:p4kkt", "lrrrrrrrrrr",
        ["Cond.", "$\\gamma$", "$B$", "$\\mu$", "act.", "$e_1$", "$e_2$", "$e_3$",
         "$e_4$", "$e_5$", "prev."], rows, size="\\scriptsize"))

    # 7. P5 conditions
    rows = []
    for cid in _cond_ids(res, "P5"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        rows.append([_label(cid), "%.0f" % h["V"], "%.0f" % h["S"],
                     "%.0f" % t["dc"], "%.0f" % h["cF"], "%.1f" % h["zeta"],
                     "%.1f" % h["kappa"], "%.4f" % t["alpha_F"],
                     "%.4f" % t["theta_req"], "%.4f" % t["delta_star"],
                     "%.4f" % t["q_star"], "%.4f" % t["t_star"]])
    names.append("tab_p5_mediation.tex")
    open(os.path.join(TABDIR, "tab_p5_mediation.tex"), "w").write(_table(
        "P5: noisy mediation with malicious sellers and friendly fraud. $\\Delta c$, "
        "friendly-fraud ceiling $\\alpha_F$, required deterrence $\\theta_{\\rm req}$, "
        "evidence separation $\\delta^{\\star}$, separating review threshold "
        "$q^{\\star}$ and separating cutoff $t^{\\star}$.",
        "tab:p5mediation", "lrrrrrrrrrrr",
        ["Cond.", "$V$", "$S$", "$\\Delta c$", "$c_F$", "$\\zeta$", "$\\kappa$",
         "$\\alpha_F$", "$\\theta_{\\rm req}$", "$\\delta^{\\star}$", "$q^{\\star}$",
         "$t^{\\star}$"], rows, size="\\scriptsize"))

    # 8. verification groups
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

    # 9. simulation summary
    rows = [
        ["P1 escrow delay", "A (PCG64)", "%d" % d_cnt(conds, "P1"), "%.5f" % _dv(res, verif, bib, "PoneDev")],
        ["P2 liability split", "B (MT19937)", "%d" % d_cnt(conds, "P2"),
         "%.5f" % _dv(res, verif, bib, "PtwoDev")],
        ["P3 instrument ladder", "B (MT19937)", "%d" % d_cnt(conds, "P3"),
         "%.5f" % _dv(res, verif, bib, "PthreeDev")],
        ["P4(a) asymmetric classes", "A (PCG64)", "%d" % d_cnt(conds, "P4a"),
         "%.5f" % _dv(res, verif, bib, "PfourADev")],
        ["P4(b) water-filling", "A (PCG64)", "%d" % d_cnt(conds, "P4b"),
         "%.5f" % _dv(res, verif, bib, "PfourBDev")],
        ["P5 noisy mediation", "B (MT19937)", "%d" % d_cnt(conds, "P5"),
         "%.5f" % _dv(res, verif, bib, "PfiveDev")],
        ["\\textbf{total}", "both", "\\textbf{%d}" % _dv(res, verif, bib, "NCond"), "--"],
    ]
    names.append("tab_sim_summary.tex")
    open(os.path.join(TABDIR, "tab_sim_summary.tex"), "w").write(_table(
        "Simulation summary: conditions per proposition, environment, and the largest "
        "absolute deviation between the simulated mean and the closed form "
        "($\\ApNSeeds$ seeds per condition).", "tab:simsummary", "llrr",
        ["Block", "Environment", "Conditions", "Max abs. deviation"], rows,
        size="\\footnotesize"))

    # 10. key thresholds
    rows = [
        ["P1", "$z$, $\\tau^{\\star}$, $\\tau_o$",
         "%.2f, %.4f, %.4f" % (_dv(res, verif, bib, "Zed"), _dv(res, verif, bib, "TauStar"),
                               _dv(res, verif, bib, "TauOpt"))],
        ["P1", "$C(\\tau_o)$, $C(0)$, saving",
         "%.4f, %.2f, %.4f" % (_dv(res, verif, bib, "CostOpt"), _dv(res, verif, bib, "CostZero"),
                               _dv(res, verif, bib, "Saving"))],
        ["P1", "$V^{*}$, $V_{\\rm cap}$, $V_E$",
         "%.1f, %.1f, %.1f" % (_dv(res, verif, bib, "VStar"), _dv(res, verif, bib, "VCap"),
                               _dv(res, verif, bib, "VBreak"))],
        ["P2", "$a^N$, $u^N$, $a^o$, $u^o$",
         "%.4f, %.4f, %.4f, %.4f" % (_dv(res, verif, bib, "Astar"), _dv(res, verif, bib, "Ustar"),
                                     _dv(res, verif, bib, "Aopt"), _dv(res, verif, bib, "Uopt"))],
        ["P2", "$J$, $J^o$, gap, $H_{\\rm col}$, $\\theta$",
         "%.4f, %.4f, %.4f, %.1f, %.1f" % (_dv(res, verif, bib, "Jbase"),
                                           _dv(res, verif, bib, "Jopt"),
                                           _dv(res, verif, bib, "Jgap"),
                                           _dv(res, verif, bib, "Hcol"),
                                           _dv(res, verif, bib, "Theta"))],
        ["P3", "$V^{*}$, $V_{\\rm cap}$, $V_{ES}$, $V_S$, $V_{SB}$",
         "%.1f, %.1f, %.1f, %.1f, %.1f" % (_dv(res, verif, bib, "Vth"),
                                           _dv(res, verif, bib, "VCapE"),
                                           _dv(res, verif, bib, "VES"),
                                           _dv(res, verif, bib, "VS"),
                                           _dv(res, verif, bib, "VSB"))],
        ["P3", "slopes $m_E$, $a/L_{\\max}$, $r/\\theta$",
         "%.6f, %.4f, %.4f" % (_dv(res, verif, bib, "ME"), _dv(res, verif, bib, "SlopeStage"),
                               _dv(res, verif, bib, "SlopeBond"))],
        ["P4(a)", "leader $a^N$, $a^o$, gap; total gap",
         "%.4f, %.4f, %.4f; %.4f" % (_dv(res, verif, bib, "LeadA"),
                                     _dv(res, verif, bib, "LeadAO"),
                                     _dv(res, verif, bib, "LeadGap"),
                                     _dv(res, verif, bib, "TotalGap"))],
        ["P4(a)", "harm$_N$, harm$_o$",
         "%.2f, %.2f" % (_dv(res, verif, bib, "HarmN"), _dv(res, verif, bib, "HarmOpt"))],
        ["P4(b)", "$\\mu$, active, prevented, share",
         "%.4f, %d, %.4f, %.4f" % (_dv(res, verif, bib, "Mu"),
                                   _dv(res, verif, bib, "NActive"),
                                   _dv(res, verif, bib, "Prevented"),
                                   _dv(res, verif, bib, "PrevShare"))],
        ["P5", "$\\alpha_F$, $\\theta_{\\rm req}$, $\\delta^{\\star}$",
         "%.4f, %.4f, %.4f" % (_dv(res, verif, bib, "AlphaF"),
                               _dv(res, verif, bib, "ThetaReq"),
                               _dv(res, verif, bib, "DeltaStar"))],
        ["P5", "$q^{\\star}$, $t^{\\star}$, $V_b$",
         "%.4f, %.4f, %.2f" % (_dv(res, verif, bib, "Qstar"),
                               _dv(res, verif, bib, "Tstar"),
                               _dv(res, verif, bib, "Vboundary"))],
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
             "% Study 25 macros. Every value resolves to results/payment_results.json,",
             "% results/theory_verification.json or results/bib_verification.json.",
             ""]
    for name in sorted(_macros):
        lines.append("\\newcommand{\\%s}{%s}" % (name, _macros[name]))
    with open(MACROS, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    tables = build_tables(res, verif, bib)
    with open(CLAIMS, "w", encoding="utf-8") as fh:
        json.dump(_claims, fh, indent=1, ensure_ascii=False)
    print("macros: %d, tables: %d -> %s" % (len(_macros), len(tables), os.path.relpath(PAPER, ROOT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

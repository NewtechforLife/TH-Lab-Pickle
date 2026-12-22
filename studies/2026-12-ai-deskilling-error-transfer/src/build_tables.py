"""Generate paper/macros.tex, paper/tables/*.tex and results/macro_claims.json from
results/deskilling_results.json and results/theory_verification.json (Study 21).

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

RESULTS = os.path.join(ROOT, "results", "deskilling_results.json")
VERIF = os.path.join(ROOT, "results", "theory_verification.json")
BIBV = os.path.join(ROOT, "results", "bib_verification.json")
CLAIMS = os.path.join(ROOT, "results", "macro_claims.json")
PAPER = os.path.join(ROOT, "paper")
TABDIR = os.path.join(PAPER, "tables")
MACROS = os.path.join(PAPER, "macros.tex")

P = th.P
FIG_NAMES = ["fig1_skill.png", "fig2_transfer.png", "fig3_protocol.png", "fig4_allocation.png"]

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
def _dev(res: Dict, group: str, meas_field: str, theory_field: str) -> float:
    vals = []
    for c in res["conditions"].values():
        if c["group"] != group:
            continue
        vals.append(abs(float(c["meas"][meas_field]["mean"]) - float(c["theory"][theory_field])))
    return max(vals) if vals else 0.0


def derived(res: Dict, verif: Dict, bib: Dict) -> Dict:
    d: Dict[str, float] = {}
    conds = res["conditions"]
    groups = [c["group"] for c in conds.values()]
    # parameters
    d["Szero"] = th.s_unassisted(P.lam, P.d)
    d["Acrit"] = th.a_crit(P.lam, P.d, P.gam)
    d["SstarBase"] = th.skill_steady(P.a, P.lam, P.d, P.gam)
    d["SstarAzero"] = th.skill_steady(0.0, P.lam, P.d, P.gam)
    d["SstarSixty"] = th.skill_steady(0.60, P.lam, P.d, P.gam)
    d["SstarFifty"] = th.skill_steady(0.50, P.lam, P.d, P.gam)
    d["RhoBase"] = th.conv_factor(P.a, P.lam)
    # P2
    d["ArBase"] = th.reversal_threshold(P.e, P.q0, P.v0, P.v1, P.lam, P.d, P.gam)
    d["Elow"] = th.e_low(P.q0, P.v0)
    d["Ehigh"] = th.e_high(P.q0, P.v0, P.v1, P.lam, P.d)
    d["ETBase"] = th.team_error(P.a, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    d["ETSixty"] = th.team_error(0.60, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    d["ETRev"] = th.team_error(d["ArBase"], P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    d["ETMax"] = th.team_error(1.0, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    d["RatioSixty"] = d["ETSixty"] / P.q0
    d["RatioBase"] = d["ETBase"] / P.q0
    d["ArEfour"] = th.reversal_threshold(0.04, P.q0, P.v0, P.v1, P.lam, P.d, P.gam)
    d["ArEfive"] = th.reversal_threshold(0.05, P.q0, P.v0, P.v1, P.lam, P.d, P.gam)
    d["ArEtwofive"] = th.reversal_threshold(0.025, P.q0, P.v0, P.v1, P.lam, P.d, P.gam)
    d["ETe040"] = th.team_error(P.a, 0.04, P.v0, P.v1, P.lam, P.d, P.gam)
    d["ETe025"] = th.team_error(P.a, 0.025, P.v0, P.v1, P.lam, P.d, P.gam)
    # P3
    d["QmaxBase"] = th.q_max(P.s_floor, P.lam, P.d, P.gam)
    d["RminBase"] = th.blind_fraction(P.s_floor, P.a, P.lam, P.d, P.gam)
    d["RminSeventy"] = th.blind_fraction(0.70, P.a, P.lam, P.d, P.gam)
    d["RminEighty"] = th.blind_fraction(0.80, P.a, P.lam, P.d, P.gam)
    d["VreqOne"] = th.v_req(P.target, P.e, 1)
    d["SreqOne"] = th.s_req(P.target, P.e, 1, P.v0, P.v1)
    d["RreqOne"] = th.r_req(P.target, P.e, 1, P.a, P.v0, P.v1, P.lam, P.d, P.gam)
    d["VreqTwo"] = th.v_req(P.target, P.e, 2)
    d["SreqTwo"] = th.s_req(P.target, P.e, 2, P.v0, P.v1)
    d["RreqTwo"] = th.r_req(P.target, P.e, 2, P.a, P.v0, P.v1, P.lam, P.d, P.gam)
    d["VreqThree"] = th.v_req(P.target, P.e, 3)
    d["SreqThree"] = th.s_req(P.target, P.e, 3, P.v0, P.v1)
    d["CsSwitch"] = th.c_rev_switch(P.target, P.e, P.a, P.v0, P.v1, P.lam, P.d, P.gam, P.c_blind)
    d["SreqEfour"] = th.s_req(P.target, 0.04, 1, P.v0, P.v1)
    d["RreqEfour"] = th.r_req(P.target, 0.04, 1, P.a, P.v0, P.v1, P.lam, P.d, P.gam)
    d["Tight"] = 0.005
    d["TightKoneError"] = P.e * (1.0 - P.v1)
    d["SreqTightKtwo"] = th.s_req(d["Tight"], P.e, 2, P.v0, P.v1)
    d["SbaseCatch"] = th.catch_prob(d["SstarBase"], P.v0, P.v1)
    d["ErrBaseKtwo"] = P.e * (1.0 - d["SbaseCatch"]) ** 2
    # P4
    sol = th.tiered_allocate(P.B, P.H4, P.kappa)
    uni = th.uniform_allocate(P.B, P.H4, P.kappa)
    d["Hcut"] = sol["h_cut"]
    d["Rstar"] = sol["residual"]
    d["Runif"] = uni["residual"]
    d["RedTier"] = sol["reduction"]
    d["RedUnif"] = uni["reduction"]
    d["RedRatio"] = sol["reduction"] / uni["reduction"]
    d["Eta"] = sol["eta"]
    d["Xone"], d["Xtwo"], d["Xthree"], d["Xfour"] = sol["x"]
    d["Baseline"] = sol["baseline"]
    srt = sorted(P.H4, reverse=True)
    S = 0.0
    prefix = []
    for h in srt:
        S += math.log(h)
        prefix.append(S)
    d["Btwo"] = (prefix[0] - 1.0 * math.log(srt[1])) / P.kappa
    d["Bthree"] = (prefix[1] - 2.0 * math.log(srt[2])) / P.kappa
    d["Bfour"] = (prefix[2] - 3.0 * math.log(srt[3])) / P.kappa
    # P5
    d["ThalfBase"] = th.recovery_halflife(P.a, P.lam)
    d["TreachBase"] = th.recovery_time_steps(P.s_init, 0.50, P.a, P.lam, P.d, P.gam)
    d["STbase"] = th.skill_transient(P.s_init, P.T_trans, P.a, P.lam, P.d, P.gam)
    d["ThalfQzero"] = th.recovery_halflife(0.0, P.lam)
    d["TreachQzero"] = th.recovery_time_steps(P.s_init, 0.50, 0.0, P.lam, P.d, P.gam)
    d["TreachQtwenty"] = th.recovery_time_steps(P.s_init, 0.50, 0.20, P.lam, P.d, P.gam)
    d["TreachQthirty"] = th.recovery_time_steps(P.s_init, 0.50, 0.30, P.lam, P.d, P.gam)
    d["QsafeTwo"] = th.q_safe(2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    d["RcapTwo"] = 1.0 - d["QsafeTwo"]
    d["AmaxRzeroKtwo"] = th.reliance_ceiling(0.0, 2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    d["AmaxRtwentyKtwo"] = th.reliance_ceiling(P.r_prot, 2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    d["AmaxRtwentyKone"] = th.reliance_ceiling(P.r_prot, 1, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    d["AmaxRtwentyKthree"] = th.reliance_ceiling(P.r_prot, 3, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    d["AmaxRtwentyKfour"] = th.reliance_ceiling(P.r_prot, 4, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    d["AmaxRsixtyKtwo"] = th.reliance_ceiling(0.60, 2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    d["QsafeOne"] = th.q_safe(1, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    d["AmaxRzeroKone"] = th.reliance_ceiling(0.0, 1, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam)
    # deviations
    d["PoneDev"] = _dev(res, "P1", "s_final", "s_star")
    d["PtwoDev"] = _dev(res, "P2", "team_error", "E_T")
    d["PtwoHumanDev"] = _dev(res, "P2", "human_error", "q0")
    d["PthreeADev"] = _dev(res, "P3a", "s_final", "s_star_eff")
    d["PthreeAFloorGap"] = max(
        abs(c["theory"]["s_star_eff"] - c["theory"]["s_floor"])
        for c in conds.values() if c["group"] == "P3a" and c["theory"]["r_min"] > 0.0)
    d["PthreeBDev"] = _dev(res, "P3b", "team_error", "error")
    d["PfourDev"] = _dev(res, "P4", "harm", "residual")
    d["PfourUnifDev"] = _dev(res, "P4", "harm_uniform", "uniform_residual")
    d["PfourRelDev"] = max(
        abs(c["meas"]["harm"]["mean"] - c["theory"]["residual"]) / c["theory"]["residual"]
        for c in conds.values() if c["group"] == "P4")
    d["PfiveADev"] = _dev(res, "P5a", "s_final", "s_T")
    d["PfiveAHalfDev"] = max(
        abs(c["meas"]["t_half_cross"]["mean"] - c["theory"]["t_half_ceil"])
        for c in conds.values() if c["group"] == "P5a")
    d["PfiveAReachDev"] = max(
        abs(c["meas"]["t_floor_cross"]["mean"] - c["theory"]["t_reach_ceil"])
        for c in conds.values() if c["group"] == "P5a")
    d["PfiveBDev"] = _dev(res, "P5b", "team_error", "error")
    # counts and constants
    d["NCond"] = len(conds)
    d["NSeeds"] = res["meta"]["n_seeds"]
    k = res["meta"]["constants"]
    d["Bboot"] = "{:,}".format(k["B_BOOT"])
    d["Tsteps"] = k["T_STEPS"]
    d["Magents"] = "{:,}".format(k["M_AGENTS"])
    d["Nmicro"] = k["N_MICRO"]
    d["Mdec"] = "{:,}".format(k["M_DEC"])
    d["Mharm"] = "{:,}".format(k["M_HARM"])
    d["Ttrans"] = k["T_TRANS"]
    for key, grp in (("NcondPone", "P1"), ("NcondPtwo", "P2"), ("NcondPthreeA", "P3a"),
                     ("NcondPthreeB", "P3b"), ("NcondPfour", "P4"),
                     ("NcondPfiveA", "P5a"), ("NcondPfiveB", "P5b")):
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
    dd = derived(res, verif, bib)
    # parameters
    add("DeskLam", P.lam, "f2", "param:lam")
    add("DeskD", P.d, "f2", "param:d")
    add("DeskGam", P.gam, "f2", "param:gam")
    add("DeskA", P.a, "f2", "param:a")
    add("DeskSzero", dd["Szero"], "f4", "derived:Szero")
    add("DeskVzero", P.v0, "f2", "param:v0")
    add("DeskVone", P.v1, "f2", "param:v1")
    add("DeskQzero", P.q0, "f3", "param:q0")
    add("DeskE", P.e, "f2", "param:e")
    add("DeskSfloor", P.s_floor, "f2", "param:s_floor")
    add("DeskTarget", P.target, "f2", "param:target")
    add("DeskCblind", P.c_blind, "f1", "param:c_blind")
    add("DeskCrev", P.c_rev, "f1", "param:c_rev")
    add("DeskHone", P.H4[0], "f0", "param:H4.0")
    add("DeskHtwo", P.H4[1], "f0", "param:H4.1")
    add("DeskHthree", P.H4[2], "f0", "param:H4.2")
    add("DeskHfour", P.H4[3], "f0", "param:H4.3")
    add("DeskKappa", P.kappa, "f1", "param:kappa")
    add("DeskB", P.B, "f1", "param:B")
    add("DeskSinit", P.s_init, "f2", "param:s_init")
    add("DeskRprot", P.r_prot, "f1", "param:r_prot")
    add("DeskKprot", P.k_prot, "f0", "param:k_prot")
    # P1
    add("DeskAcrit", dd["Acrit"], "f4", "derived:Acrit")
    add("DeskSstarBase", dd["SstarBase"], "f4", "derived:SstarBase")
    add("DeskSstarAzero", dd["SstarAzero"], "f4", "derived:SstarAzero")
    add("DeskSstarSixty", dd["SstarSixty"], "f4", "derived:SstarSixty")
    add("DeskSstarFifty", dd["SstarFifty"], "f4", "derived:SstarFifty")
    add("DeskRhoBase", dd["RhoBase"], "f2", "derived:RhoBase")
    add("DeskPoneDev", dd["PoneDev"], "f5", "derived:PoneDev")
    # P2
    add("DeskArBase", dd["ArBase"], "f3", "derived:ArBase")
    add("DeskElow", dd["Elow"], "f4", "derived:Elow")
    add("DeskEhigh", dd["Ehigh"], "f4", "derived:Ehigh")
    add("DeskETBase", dd["ETBase"], "f6", "derived:ETBase")
    add("DeskETSixty", dd["ETSixty"], "f6", "derived:ETSixty")
    add("DeskETRev", dd["ETRev"], "f4", "derived:ETRev")
    add("DeskETMax", dd["ETMax"], "f4", "derived:ETMax")
    add("DeskRatioSixty", dd["RatioSixty"], "f4", "derived:RatioSixty")
    add("DeskRatioBase", dd["RatioBase"], "f4", "derived:RatioBase")
    add("DeskArEfour", dd["ArEfour"], "f4", "derived:ArEfour")
    add("DeskArEfive", dd["ArEfive"], "f4", "derived:ArEfive")
    add("DeskArEtwofive", dd["ArEtwofive"], "f4", "derived:ArEtwofive")
    add("DeskETeFour", dd["ETe040"], "f5", "derived:ETe040")
    add("DeskETeTwoFive", dd["ETe025"], "f5", "derived:ETe025")
    add("DeskPtwoDev", dd["PtwoDev"], "f5", "derived:PtwoDev")
    add("DeskPtwoHumanDev", dd["PtwoHumanDev"], "f5", "derived:PtwoHumanDev")
    # P3
    add("DeskQmaxBase", dd["QmaxBase"], "f4", "derived:QmaxBase")
    add("DeskRminBase", dd["RminBase"], "f4", "derived:RminBase")
    add("DeskRminSeventy", dd["RminSeventy"], "f4", "derived:RminSeventy")
    add("DeskRminEighty", dd["RminEighty"], "f4", "derived:RminEighty")
    add("DeskVreqOne", dd["VreqOne"], "f4", "derived:VreqOne")
    add("DeskSreqOne", dd["SreqOne"], "f4", "derived:SreqOne")
    add("DeskRreqOne", dd["RreqOne"], "f4", "derived:RreqOne")
    add("DeskVreqTwo", dd["VreqTwo"], "f4", "derived:VreqTwo")
    add("DeskSreqTwo", dd["SreqTwo"], "f4", "derived:SreqTwo")
    add("DeskRreqTwo", dd["RreqTwo"], "f2", "derived:RreqTwo")
    add("DeskVreqThree", dd["VreqThree"], "f4", "derived:VreqThree")
    add("DeskSreqThree", dd["SreqThree"], "f4", "derived:SreqThree")
    add("DeskCsSwitch", dd["CsSwitch"], "f4", "derived:CsSwitch")
    add("DeskSreqEfour", dd["SreqEfour"], "f4", "derived:SreqEfour")
    add("DeskTight", dd["Tight"], "f3", "derived:Tight")
    add("DeskTightKoneError", dd["TightKoneError"], "f4", "derived:TightKoneError")
    add("DeskSreqTightKtwo", dd["SreqTightKtwo"], "f4", "derived:SreqTightKtwo")
    add("DeskSbaseCatch", dd["SbaseCatch"], "f4", "derived:SbaseCatch")
    add("DeskErrBaseKtwo", dd["ErrBaseKtwo"], "f5", "derived:ErrBaseKtwo")
    add("DeskPthreeADev", dd["PthreeADev"], "f5", "derived:PthreeADev")
    add("DeskPthreeBDev", dd["PthreeBDev"], "f5", "derived:PthreeBDev")
    # P4
    add("DeskHcut", dd["Hcut"], "f4", "derived:Hcut")
    add("DeskRstar", dd["Rstar"], "f4", "derived:Rstar")
    add("DeskRunif", dd["Runif"], "f4", "derived:Runif")
    add("DeskRedTier", dd["RedTier"], "f4", "derived:RedTier")
    add("DeskRedUnif", dd["RedUnif"], "f4", "derived:RedUnif")
    add("DeskRedRatio", dd["RedRatio"], "f4", "derived:RedRatio")
    add("DeskEta", dd["Eta"], "f4", "derived:Eta")
    add("DeskXone", dd["Xone"], "f4", "derived:Xone")
    add("DeskXtwo", dd["Xtwo"], "f4", "derived:Xtwo")
    add("DeskXthree", dd["Xthree"], "f4", "derived:Xthree")
    add("DeskXfour", dd["Xfour"], "f1", "derived:Xfour")
    add("DeskBaseline", dd["Baseline"], "f1", "derived:Baseline")
    add("DeskBtwo", dd["Btwo"], "f4", "derived:Btwo")
    add("DeskBthree", dd["Bthree"], "f4", "derived:Bthree")
    add("DeskBfour", dd["Bfour"], "f4", "derived:Bfour")
    add("DeskPfourDev", dd["PfourDev"], "f4", "derived:PfourDev")
    add("DeskPfourRelDev", dd["PfourRelDev"], "f5", "derived:PfourRelDev")
    add("DeskPfourUnifDev", dd["PfourUnifDev"], "f4", "derived:PfourUnifDev")
    # P5
    add("DeskThalfBase", dd["ThalfBase"], "f4", "derived:ThalfBase")
    add("DeskTreachBase", dd["TreachBase"], "f0", "derived:TreachBase")
    add("DeskSTbase", dd["STbase"], "f4", "derived:STbase")
    add("DeskThalfQzero", dd["ThalfQzero"], "f4", "derived:ThalfQzero")
    add("DeskTreachQzero", dd["TreachQzero"], "f0", "derived:TreachQzero")
    add("DeskTreachQtwenty", dd["TreachQtwenty"], "f0", "derived:TreachQtwenty")
    add("DeskTreachQthirty", dd["TreachQthirty"], "f0", "derived:TreachQthirty")
    add("DeskQsafeTwo", dd["QsafeTwo"], "f4", "derived:QsafeTwo")
    add("DeskRcapTwo", dd["RcapTwo"], "f4", "derived:RcapTwo")
    add("DeskAmaxRzeroKtwo", dd["AmaxRzeroKtwo"], "f4", "derived:AmaxRzeroKtwo")
    add("DeskAmaxRtwentyKtwo", dd["AmaxRtwentyKtwo"], "f4", "derived:AmaxRtwentyKtwo")
    add("DeskAmaxRtwentyKone", dd["AmaxRtwentyKone"], "f4", "derived:AmaxRtwentyKone")
    add("DeskAmaxRtwentyKthree", dd["AmaxRtwentyKthree"], "f4", "derived:AmaxRtwentyKthree")
    add("DeskAmaxRtwentyKfour", dd["AmaxRtwentyKfour"], "f4", "derived:AmaxRtwentyKfour")
    add("DeskAmaxRsixtyKtwo", dd["AmaxRsixtyKtwo"], "f2", "derived:AmaxRsixtyKtwo")
    add("DeskQsafeOne", dd["QsafeOne"], "f4", "derived:QsafeOne")
    add("DeskAmaxRzeroKone", dd["AmaxRzeroKone"], "f4", "derived:AmaxRzeroKone")
    add("DeskPfiveADev", dd["PfiveADev"], "f5", "derived:PfiveADev")
    add("DeskPfiveAHalfDev", dd["PfiveAHalfDev"], "f0", "derived:PfiveAHalfDev")
    add("DeskPfiveAReachDev", dd["PfiveAReachDev"], "f0", "derived:PfiveAReachDev")
    add("DeskPfiveBDev", dd["PfiveBDev"], "f5", "derived:PfiveBDev")
    # counts, constants, hashes
    add("DeskNCond", dd["NCond"], "f0", "derived:NCond")
    add("DeskNSeeds", dd["NSeeds"], "f0", "derived:NSeeds")
    add("DeskBboot", dd["Bboot"], "raw", "derived:Bboot")
    add("DeskTsteps", dd["Tsteps"], "f0", "derived:Tsteps")
    add("DeskMagents", dd["Magents"], "raw", "derived:Magents")
    add("DeskNmicro", dd["Nmicro"], "f0", "derived:Nmicro")
    add("DeskMdec", dd["Mdec"], "raw", "derived:Mdec")
    add("DeskMharm", dd["Mharm"], "raw", "derived:Mharm")
    add("DeskTtransK", dd["Ttrans"], "f0", "derived:Ttrans")
    add("DeskNcondPone", dd["NcondPone"], "f0", "derived:NcondPone")
    add("DeskNcondPtwo", dd["NcondPtwo"], "f0", "derived:NcondPtwo")
    add("DeskNcondPthreeA", dd["NcondPthreeA"], "f0", "derived:NcondPthreeA")
    add("DeskNcondPthreeB", dd["NcondPthreeB"], "f0", "derived:NcondPthreeB")
    add("DeskNcondPfour", dd["NcondPfour"], "f0", "derived:NcondPfour")
    add("DeskNcondPfiveA", dd["NcondPfiveA"], "f0", "derived:NcondPfiveA")
    add("DeskNcondPfiveB", dd["NcondPfiveB"], "f0", "derived:NcondPfiveB")
    add("DeskResSha", dd["ResSha"], "raw", "derived:ResSha")
    add("DeskResShaFull", dd["ResShaFull"], "raw", "derived:ResShaFull")
    add("DeskShabits", dd["Shabits"], "f0", "derived:Shabits")
    add("DeskVerifChecks", dd["VerifChecks"], "f0", "verif:n_checks")
    add("DeskVerifGroups", dd["VerifGroups"], "f0", "verif:n_groups")
    add("DeskVerifFail", dd["VerifFail"], "f0", "verif:n_fail")
    add("DeskVerifWorst", dd["VerifWorst"], "g2", "verif:worst_residual")
    add("DeskNBib", dd["NBib"], "f0", "bib:n_entries")
    add("DeskNBibArxiv", dd["NBibArxiv"], "f0", "bib:n_arxiv")
    add("DeskNBibDoi", dd["NBibDoi"], "f0", "bib:n_doi")
    add("DeskNBibMatched", dd["NBibMatched"], "f0", "bib:n_matched")
    add("DeskNBibCited", dd["NBibCited"], "f0", "bib:n_cited")
    add("DeskNTests", dd["NTests"], "f0", "derived:NTests")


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
    dd = derived(res, verif, bib)
    conds = res["conditions"]
    names: List[str] = []

    # 1. parameters
    rows = [
        ["Skill dynamics (P1)", "$\\lambda=\\DeskLam$", "$d=\\DeskD$", "$\\gamma=\\DeskGam$"],
        ["Skill dynamics (state)", "$a=\\DeskA$", "$s_0=\\DeskSzero$", "$a_c=\\DeskAcrit$"],
        ["Error transfer (P2)", "$v_0=\\DeskVzero$", "$v_1=\\DeskVone$", "$q_0=\\DeskQzero$"],
        ["Error transfer (AI)", "$e=\\DeskE$", "$e_{\\rm low}=\\DeskElow$",
         "$e_{\\rm high}=\\DeskEhigh$"],
        ["Protocol (P3)", "$s_{\\min}=\\DeskSfloor$", "$\\tau=\\DeskTarget$",
         "$c_B=\\DeskCblind$, $c_k=\\DeskCrev$"],
        ["Tiers (P4)", "$h=(\\DeskHone,\\DeskHtwo,\\DeskHthree,\\DeskHfour)$",
         "$\\kappa=\\DeskKappa$", "$B=\\DeskB$"],
        ["Ceiling (P5)", "$r=\\DeskRprot$", "$k=\\DeskKprot$", "$s_{\\rm init}=\\DeskSinit$"],
    ]
    names.append("tab_params.tex")
    open(os.path.join(TABDIR, "tab_params.tex"), "w").write(_table(
        "Baseline parameters of the five models (Study 21). The unassisted steady state is "
        "$s_0=1-d/\\lambda=\\DeskSzero$ and the collapse threshold is "
        "$a_c=(\\lambda-d)/(\\lambda+\\gamma)=\\DeskAcrit$.", "tab:params", "lccc",
        ["Block", "Parameter 1", "Parameter 2", "Parameter 3"], rows))

    # 2. P1 skill
    rows = []
    for cid in _cond_ids(res, "P1"):
        c = conds[cid]
        h, t, m = c["hyper"], c["theory"], c["meas"]
        rows.append([cid.replace("_", "\\_"), "%.2f" % h["a"], "%.2f" % h["lam"],
                     "%.2f" % h["d"], "%.2f" % h["gam"], "%.4f" % t["s_star"],
                     "yes" if t["collapsed"] > 0.5 else "no",
                     "%.4f" % m["s_final"]["mean"],
                     "%.5f" % abs(m["s_final"]["mean"] - t["s_star"])])
    names.append("tab_p1_skill.tex")
    open(os.path.join(TABDIR, "tab_p1_skill.tex"), "w").write(_table(
        "P1 skill dynamics (environment A, $\\DeskNSeeds$ seeds $\\times$ \\DeskMagents{} "
        "agents $\\times$ $\\DeskTsteps$ rounds of \\DeskNmicro{} micro-steps): steady state "
        "$s^{\\star}(a)$ (clamped at zero), collapse flag, simulated final skill and absolute "
        "deviation. Maximum deviation $\\DeskPoneDev$.", "tab:p1skill",
        "lcccccccc", ["Condition", "$a$", "$\\lambda$", "$d$", "$\\gamma$", "$s^{\\star}$",
                      "coll.", "sim.", "dev."], rows, size="\\scriptsize"))

    # 3. P2 transfer
    rows = []
    for cid in _cond_ids(res, "P2"):
        c = conds[cid]
        h, t, m = c["hyper"], c["theory"], c["meas"]
        ar = "--" if t["a_rev"] is None else "%.3f" % t["a_rev"]
        rows.append([cid.replace("_", "\\_"), "%.2f" % h["a"], "%.3f" % h["e"],
                     "%.3f" % t["catch"], "%.5f" % t["E_T"],
                     "%.5f" % m["team_error"]["mean"], "%.5f" % m["human_error"]["mean"],
                     ar, t["regime"]])
    names.append("tab_p2_transfer.tex")
    open(os.path.join(TABDIR, "tab_p2_transfer.tex"), "w").write(_table(
        "P2 error-transfer reversal (environment B, $\\DeskNSeeds$ seeds $\\times$ "
        "\\DeskMdec{} decisions): catch probability $v(s(a))$, team error $E_T(a)$, simulated "
        "team and human-alone error rates, reversal threshold $a_{\\rm rev}$ (-- when "
        "$e\\le e_{\\rm low}$) and regime. Maximum team-error deviation $\\DeskPtwoDev$; "
        "human-alone deviation $\\DeskPtwoHumanDev$.", "tab:p2transfer", "lcccccccl",
        ["Condition", "$a$", "$e$", "$v$", "$E_T$ th.", "team sim.", "human sim.",
         "$a_{\\rm rev}$", "regime"], rows, size="\\scriptsize"))

    # 4. P3a blind fraction
    rows = []
    for cid in _cond_ids(res, "P3a"):
        c = conds[cid]
        h, t, m = c["hyper"], c["theory"], c["meas"]
        rows.append([cid.replace("_", "\\_"), "%.2f" % h["a"], "%.2f" % h["s_floor"],
                     "%.4f" % t["r_min"], "%.4f" % t["q_eff"], "%.4f" % t["s_star_eff"],
                     "%.4f" % m["s_final"]["mean"],
                     "%.5f" % abs(m["s_final"]["mean"] - t["s_star_eff"])])
    names.append("tab_p3_blind.tex")
    open(os.path.join(TABDIR, "tab_p3_blind.tex"), "w").write(_table(
        "P3a minimum blind-practice fraction (environment A, $\\DeskNSeeds$ seeds): floor "
        "$s_{\\min}$, closed-form $r_{\\min}=\\max\\{0,1-q_{\\max}(s_{\\min})/a\\}$, effective "
        "reliance $q=a(1-r)$, implied steady state $s^{\\star}(q)$ (equals the floor when "
        "$0<r<1$) and simulation. Maximum deviation $\\DeskPthreeADev$.", "tab:p3blind",
        "lccccccc", ["Condition", "$a$", "$s_{\\min}$", "$r_{\\min}$", "$q$",
                      "$s^{\\star}(q)$", "sim.", "dev."], rows, size="\\scriptsize"))

    # 5. P3b review ceiling
    rows = []
    for cid in _cond_ids(res, "P3b"):
        c = conds[cid]
        h, t, m = c["hyper"], c["theory"], c["meas"]
        sr = "--" if t["s_req"] is None else "%.4f" % t["s_req"]
        rows.append([cid.replace("_", "\\_"), "%d" % h["k"], "%.4f" % h["s"],
                     "%.4f" % t["v"], "%.4f" % t["target"], sr,
                     "%.5f" % t["error"], "%.5f" % m["team_error"]["mean"]])
    names.append("tab_p3_review.tex")
    open(os.path.join(TABDIR, "tab_p3_review.tex"), "w").write(_table(
        "P3b review-error ceiling (environment B, $\\DeskNSeeds$ seeds $\\times$ \\DeskMdec{} "
        "decisions): number of reviews $k$, skill $s$, catch probability $v(s)$, ceiling "
        "$\\tau$, required skill $s_{\\rm req}(k)$ (-- when infeasible), error probability "
        "$e(1-v)^k$ and simulation. Maximum deviation $\\DeskPthreeBDev$.", "tab:p3review",
        "lccccccc", ["Condition", "$k$", "$s$", "$v$", "$\\tau$", "$s_{\\rm req}$",
                      "th.", "sim."], rows, size="\\scriptsize"))

    # 6. P4 allocation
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
        "P4 risk-tiered allocation (environment B, $\\DeskNSeeds$ seeds $\\times$ "
        "\\DeskMharm{} decisions per tier): budget $B$, curvature $\\kappa$, cutoff "
        "$h_{\\rm cut}$, optimal allocation $x^{\\star}$, residual $R^{\\star}$ (theory and "
        "simulation) and the tier-blind uniform residual $R_{\\rm unif}$. Baseline harms "
        "$h=(\\DeskHone,\\DeskHtwo,\\DeskHthree,\\DeskHfour)$ except \\texttt{p4\\_alt} "
        "$(80,50,50,20)$ and \\texttt{p4\\_flat} $(25,25,25,25)$. Maximum absolute deviation "
        "$\\DeskPfourDev$ (relative $\\DeskPfourRelDev$); uniform deviation "
        "$\\DeskPfourUnifDev$.", "tab:p4alloc", "lcccccccccc",
        ["Condition", "$B$", "$\\kappa$", "$h_{\\rm cut}$", "$x_1$", "$x_2$", "$x_3$", "$x_4$",
         "$R^{\\star}$ th.", "$R^{\\star}$ sim.", "$R_{\\rm unif}$"], rows,
        size="\\scriptsize"))

    # 7. P5a transient
    rows = []
    for cid in _cond_ids(res, "P5a"):
        c = conds[cid]
        h, t, m = c["hyper"], c["theory"], c["meas"]
        rows.append([cid.replace("_", "\\_"), "%.2f" % h["a1"], "%.2f" % h["s_init"],
                     "%.4f" % t["s_star"], "%.4f" % t["s_T"],
                     "%.4f" % m["s_final"]["mean"], "%d" % t["t_half_ceil"],
                     "%d" % round(m["t_half_cross"]["mean"]), "%d" % t["t_reach_ceil"],
                     "%d" % round(m["t_floor_cross"]["mean"])])
    names.append("tab_p5_transient.tex")
    open(os.path.join(TABDIR, "tab_p5_transient.tex"), "w").write(_table(
        "P5a recovery transient (environment A, $\\DeskNSeeds$ seeds, horizon "
        "$\\DeskTtransK$ rounds): effective reliance $a_1$, starting skill, steady state "
        "$s^{\\star}(a_1)$, skill at the horizon $s_T$ (theory and simulation), half-life "
        "round and floor-crossing round (theory and simulation). Maximum skill deviation "
        "$\\DeskPfiveADev$; largest crossing-round difference $\\DeskPfiveAHalfDev$ "
        "(half-life) and $\\DeskPfiveAReachDev$ (floor).", "tab:p5transient",
        "lccccccccc",
        ["Condition", "$a_1$", "$s_{\\rm init}$", "$s^{\\star}$", "$s_T$ th.", "$s_T$ sim.",
         "$t_{1/2}$", "cross", "$t_{\\rm reach}$", "cross"], rows, size="\\scriptsize"))

    # 8. P5b ceiling
    rows = []
    for cid in _cond_ids(res, "P5b"):
        c = conds[cid]
        h, t, m = c["hyper"], c["theory"], c["meas"]
        rows.append([cid.replace("_", "\\_"), "%.2f" % h["r"], "%d" % h["k"],
                     "%.3f" % h["target"], "%.4f" % t["a_max"], "%.4f" % t["s_eff"],
                     "%.4f" % t["error"], "%.5f" % m["team_error"]["mean"],
                     "yes" if t["capped"] > 0.5 else "no"])
    names.append("tab_p5_ceiling.tex")
    open(os.path.join(TABDIR, "tab_p5_ceiling.tex"), "w").write(_table(
        "P5b safe reliance ceiling (environment B, $\\DeskNSeeds$ seeds $\\times$ "
        "\\DeskMdec{} decisions): blind fraction $r$, reviews $k$, ceiling $\\tau$, reliance "
        "ceiling $a_{\\max}(r,k)$, implied skill $s(a_{\\max}(1-r))$, error at the ceiling "
        "(theory and simulation) and whether the cap $a_{\\max}=1$ binds. Maximum deviation "
        "$\\DeskPfiveBDev$.", "tab:p5ceiling", "lcccccccc",
        ["Condition", "$r$", "$k$", "$\\tau$", "$a_{\\max}$", "$s$", "err th.", "err sim.",
         "capped"], rows, size="\\scriptsize"))

    # 9. verification groups
    rows = []
    for gname, g in verif["groups"].items():
        rows.append([gname.replace("_", "\\_"), "%d" % g["checks"], "%d" % g["n_fail"],
                     "%.2e" % g["max_residual"]])
    names.append("tab_verify.tex")
    open(os.path.join(TABDIR, "tab_verify.tex"), "w").write(_table(
        "Independent-route numerical verification: \\DeskVerifGroups{} groups, "
        "\\DeskVerifChecks{} checks, \\DeskVerifFail{} failures, largest residual "
        "$\\DeskVerifWorst$. Every proposition parameter has a finite-difference sign check "
        "and every boundary is sampled on both sides.", "tab:verify", "lccc",
        ["Group", "Checks", "Fails", "Max residual"], rows))

    # 10. simulation summary
    rows = [
        ["P1 (skill)", "\\DeskNcondPone", "max absolute skill deviation", "\\DeskPoneDev"],
        ["P2 (reversal)", "\\DeskNcondPtwo", "max team-error deviation", "\\DeskPtwoDev"],
        ["P3a (blind fraction)", "\\DeskNcondPthreeA", "max skill deviation", "\\DeskPthreeADev"],
        ["P3b (review ceiling)", "\\DeskNcondPthreeB", "max error deviation", "\\DeskPthreeBDev"],
        ["P4 (allocation)", "\\DeskNcondPfour", "max absolute harm deviation", "\\DeskPfourDev"],
        ["P5a (transient)", "\\DeskNcondPfiveA", "max skill deviation", "\\DeskPfiveADev"],
        ["P5b (ceiling)", "\\DeskNcondPfiveB", "max error deviation", "\\DeskPfiveBDev"],
        ["Total", "\\DeskNCond", "--", "--"],
    ]
    names.append("tab_sim_summary.tex")
    open(os.path.join(TABDIR, "tab_sim_summary.tex"), "w").write(_table(
        "Simulation summary: \\DeskNCond{} conditions $\\times$ \\DeskNSeeds{} seeds across "
        "two CPU environments, maximum absolute deviation of the simulated mean from the "
        "closed form by group. P2 human-alone deviation $\\DeskPtwoHumanDev$; P4 relative "
        "deviation $\\DeskPfourRelDev$; P5a crossing-round deviations "
        "$\\DeskPfiveAHalfDev$ and $\\DeskPfiveAReachDev$.", "tab:simsummary", "llcc",
        ["Group", "Conditions", "Metric", "Max deviation"], rows))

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

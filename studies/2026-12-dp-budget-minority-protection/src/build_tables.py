"""Generate paper/macros.tex, paper/tables/*.tex and results/macro_claims.json from
results/dp_results.json, results/theory_verification.json and
results/bib_verification.json (Study 27).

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

RESULTS = os.path.join(ROOT, "results", "dp_results.json")
VERIF = os.path.join(ROOT, "results", "theory_verification.json")
BIBV = os.path.join(ROOT, "results", "bib_verification.json")
CLAIMS = os.path.join(ROOT, "results", "macro_claims.json")
PAPER = os.path.join(ROOT, "paper")
TABDIR = os.path.join(PAPER, "tables")
MACROS = os.path.join(PAPER, "macros.tex")

P = th.P
FIG_NAMES = ["fig1_budget.png", "fig2_equity.png", "fig3_ladder.png", "fig4_audit.png"]
N_TABLES = 9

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
    if fmt == "e2":
        return "%.2e" % float(v)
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
        if key == "n_identities":
            return verif["n_identities"]
        if key == "n_independent":
            return verif["n_independent"]
        return verif["groups"][key]["checks"]
    if spec.startswith("bib:"):
        return bib[spec.split(":", 1)[1]]
    if spec.startswith("cond:"):
        _, cid, field = spec.split(":", 2)
        return res["conditions"][cid]["theory"][field]
    if spec.startswith("meas:"):
        _, cid, field = spec.split(":", 2)
        return res["conditions"][cid]["meas"][field]["mean"]
    if spec.startswith("derived:"):
        return derived(res, verif, bib)[spec.split(":", 1)[1]]
    raise ValueError(spec)


def _cond(res: Dict, cid: str) -> Dict:
    return res["conditions"][cid]


def _tv(res: Dict, cid: str, field: str):
    return _cond(res, cid)["theory"][field]


def _hyper(res: Dict, cid: str, field: str):
    return _cond(res, cid)["hyper"][field]


# ---------------------------------------------------------------------------
# derived quantities
# ---------------------------------------------------------------------------
def derived(res: Dict, verif: Dict, bib: Dict) -> Dict:
    d: Dict = {}
    c = res["conditions"]
    meta = res["meta"]

    # ---------------- study-level ----------------
    d["NCond"] = len(c)
    for g in ("P1", "P2", "P3", "P4", "P5"):
        d["Ncond" + g] = sum(1 for v in c.values() if v["group"] == g)
    d["NSeeds"] = meta["n_seeds"]
    d["SeedStride"] = meta["seed_stride"]
    d["Bboot"] = meta["constants"]["B_BOOT"]
    import re as _re
    _tdir = os.path.join(ROOT, "tests")
    _nt = 0
    if os.path.isdir(_tdir):
        for _fn in sorted(os.listdir(_tdir)):
            if _fn.startswith("test_") and _fn.endswith(".py"):
                _nt += len(_re.findall(r"^def (test_\w+)",
                                       open(os.path.join(_tdir, _fn), encoding="utf-8").read(), _re.M))
    d["NTests"] = _nt
    d["Shabits"] = 256
    d["NList"] = "(" + ",".join("%.0f" % x for x in P.n) + ")"
    d["PList"] = "(" + ",".join("%.2f" % x for x in P.p) + ")"
    d["VList"] = "(" + ",".join("%.1f" % x for x in P.v) + ")"
    d["CapList"] = "(" + ",".join("%.1f" % x for x in P.cap) + ")"
    res_sha = hashlib.sha256(open(RESULTS, "rb").read()).hexdigest()
    d["ResShaFull"] = res_sha
    d["ResSha"] = res_sha[:8]
    tv_sha = hashlib.sha256(open(VERIF, "rb").read()).hexdigest()
    d["TShaFull"] = tv_sha
    d["TSha"] = tv_sha[:8]
    d["NTables"] = N_TABLES
    d["NFigs"] = len(FIG_NAMES)
    d["VerifNChecks"] = verif["n_checks"]
    d["VerifIdentities"] = verif["n_identities"]
    d["VerifIndependent"] = verif["n_independent"]
    d["VerifNFail"] = verif["n_fail"]
    d["VerifWorst"] = verif["worst_residual"]
    for g in ("p1", "p2", "p3", "p4", "p5"):
        d["Verif" + g.upper()] = verif["groups"][g]["checks"]
    # maximum simulation deviation per proposition (absolute, and the relative size of
    # that same maximum against the closed form where it occurs; audit m11)
    dev = {"P1": 0.0, "P2": 0.0, "P3": 0.0, "P4": 0.0, "P5": 0.0}
    dev_rel = {"P1": 0.0, "P2": 0.0, "P3": 0.0, "P4": 0.0, "P5": 0.0}
    for cid, cc in c.items():
        g, t, m = cc["group"], cc["theory"], cc["meas"]
        pairs: List = []
        if g == "P1":
            pairs = [("l_mean", t["mean_nstar"]), ("l_var", t["var_nstar"]),
                     ("q95", t["q95"]), ("tail", t["tail"]), ("mse", t["mse"])]
        elif g == "P2":
            pairs = [("common_mae_M", t["err_common_M"]), ("common_mae_V", t["err_common_V"]),
                     ("adap_mae_M", t["errM_adapt"]), ("adap_mae_V", t["errV_adapt"]),
                     ("common_q90_M", t["q90_common_M"]), ("common_q90_V", t["q90_common_V"]),
                     ("adap_q90_M", t["q90_adapt_M"]), ("adap_q90_V", t["q90_adapt_V"])]
        elif g == "P3":
            pairs = [("pop_cost", t["pop_cost"])] + [("share_%d" % k, t["band_share_%d" % k]) for k in range(4)]
        elif g == "P4":
            pairs = [("harm_total", t["residual"])] + [("harm_%d" % k, t["residual_i"][k]) for k in range(5)]
        elif g == "P5":
            pairs = [("detect", t["theta_policy"]), ("false_rate", t["fpr_policy"]),
                     ("cost", t["cost_policy"]), ("delay_rounds", t["delay_policy"]),
                     ("cost_freq", t["cost_freq_policy"])]
        for key, ref in pairs:
            dd = abs(m[key]["mean"] - ref)
            if dd > dev[g]:
                dev[g] = dd
                dev_rel[g] = dd / abs(ref) if abs(ref) > 1e-300 else 0.0
    for g in ("P1", "P2", "P3", "P4", "P5"):
        d["Dev" + g] = dev[g]
        d["DevRel" + g] = dev_rel[g]
    # audit M4: the proportional and risk-first P4 benchmarks ignore the per-class
    # ceilings; count the conditions in which each violates a ceiling, and in which the
    # uncapped proportional rule falls below the feasible water-filling residual.
    prop_viol, prio_viol, prop_beats = [], [], []
    for cid, cc in c.items():
        if cc["group"] != "P4":
            continue
        hh, tt = cc["hyper"], cc["theory"]
        caps_ = hh["cap"]
        H_ = tt["harm"]
        Htot_ = sum(H_)
        eps_prop = [hh["B"] * H_[i] / Htot_ for i in range(5)]
        if any(eps_prop[i] > caps_[i] + 1e-12 for i in range(5)):
            prop_viol.append(cid)
        top_ = max(range(5), key=lambda i: tt["x"][i])
        if hh["B"] > caps_[top_] + 1e-12:
            prio_viol.append(cid)
        if tt["rprop"] < tt["residual"] - 1e-12:
            prop_beats.append(cid)
    d["NCapViolProp"] = len(prop_viol)
    d["NCapViolPrio"] = len(prio_viol)
    d["NPropBeats"] = len(prop_beats)

    # ---------------- P1 ----------------
    rho, delta, eps_tot, u, alpha, w = P.rho1, P.delta1, P.epsTot1, P.u1, P.alpha1, P.w1
    d["Cone"] = th.p1_c(delta)
    d["EpsQuery"] = th.p1_eps_query(rho, delta)
    d["NMax"] = th.p1_n_max(eps_tot, rho, delta)
    d["NSimple"] = th.p1_n_simple(eps_tot, rho, delta)
    d["RatioNmax"] = d["NMax"] / d["NSimple"]
    d["EpsStar"] = th.p1_eps_star(u, alpha, w)
    d["EpsOpt"] = th.p1_eps_opt(eps_tot, u, alpha, w)
    d["NStar"] = th.p1_n_star(eps_tot, rho, delta, u, alpha, w)
    d["EpsUsed"] = th.p1_eps_n(rho, delta, d["NStar"]) if d["NStar"] > 0 else 0.0
    d["TailStar"] = th.p1_tail(d["NStar"], rho, delta, d["EpsUsed"])
    d["Q95Star"] = th.p1_quantile(d["NStar"], rho, 0.95)
    d["MseStar"] = th.p1_mse(rho, d["NStar"])
    d["MarginalN"] = th.p1_marginal(rho, delta, d["NMax"])
    d["NetStar"] = th.p1_net(d["EpsOpt"], u, alpha, w)
    d["NetTot"] = th.p1_net(eps_tot, u, alpha, w)
    d["CapBinds"] = 1 if th.p1_cap_binds(eps_tot, u, alpha, w) else 0
    d["VarStar"] = 2.0 * d["NStar"] * rho
    d["MeanStar"] = -d["NStar"] * rho
    # P1 example lookups
    for cid, tag in (("p1_epsT1", "EpsTOne"), ("p1_epsT2", "EpsTTwo"), ("p1_epsT8", "EpsTEight"),
                     ("p1_rho0002", "RhoSmall"), ("p1_rho005", "RhoMid"), ("p1_rho02", "RhoBig"),
                     ("p1_delta1e4", "DelSmall"), ("p1_delta1e2", "DelBig"),
                     ("p1_u5", "UFive"), ("p1_u20", "UTwenty"), ("p1_u18corner", "UCorner"),
                     ("p1_alpha02", "AlphaLow"), ("p1_alpha10", "AlphaHigh"),
                     ("p1_w03", "WLow"), ("p1_w3", "WHigh"),
                     ("p1_mixA", "MixA"), ("p1_mixB", "MixB")):
        for fld, sfx in (("n_max", "NMax"), ("n_simple", "NSimple"), ("eps_star", "EpsStar"),
                         ("eps_opt", "EpsOpt"), ("n_star", "NStar"), ("net_star", "NetStar"),
                         ("cap_binds", "Binds"), ("tail", "Tail"), ("mse", "Mse")):
            d[tag + sfx] = _tv(res, cid, fld)
        d[tag + "Rho"] = _hyper(res, cid, "rho")
        d[tag + "Delta"] = _hyper(res, cid, "delta")
        d[tag + "EpsTot"] = _hyper(res, cid, "eps_tot")
        d[tag + "U"] = _hyper(res, cid, "u")
        d[tag + "Alpha"] = _hyper(res, cid, "alpha")
        d[tag + "W"] = _hyper(res, cid, "w")

    # ---------------- P2 ----------------
    N, pi, e2, Rstar, tau = P.N2, P.piV2, P.epsTot2, P.Rstar2, P.tau2
    d["NPop"] = N
    d["PiV"] = pi
    d["NV"] = pi * N
    d["NM"] = (1 - pi) * N
    d["EpsTotTwo"] = e2
    d["RStar"] = Rstar
    d["TauAcc"] = tau
    d["EpsVStar"] = th.p2_eps_star_V(pi, e2)
    d["EpsMStar"] = th.p2_eps_star_M(pi, e2)
    d["ErrVStar"] = th.p2_err(d["NV"], d["EpsVStar"])
    d["ErrMStar"] = th.p2_err(d["NM"], d["EpsMStar"])
    d["ErrCommonV"] = th.p2_err(d["NV"], e2 / 2)
    d["ErrCommonM"] = th.p2_err(d["NM"], e2 / 2)
    d["RatioCommon"] = th.p2_ratio_common(pi)
    d["GapCommon"] = th.p2_gap_common(N, pi, e2)
    d["EpsSafeV"] = th.p2_eps_safe(d["NV"], Rstar)
    d["EpsSafeM"] = th.p2_eps_safe(d["NM"], Rstar)
    d["EpsSafePop"] = th.p2_eps_safe(N, Rstar)
    d["EpsTotCrit"] = th.p2_eps_tot_crit(pi, N, Rstar)
    d["NVCrit"] = th.p2_NV_crit(pi, N, e2, Rstar)
    d["RiskVStar"] = th.p2_risk(d["NV"], d["EpsVStar"])
    d["RiskPop"] = th.p2_risk(N, e2)
    d["EpsFloorV"] = th.p2_eps_floor(d["NV"], tau)
    d["EpsFloorM"] = th.p2_eps_floor(d["NM"], tau)
    d["EpsMin"] = th.p2_eps_min(N, pi, tau)
    d["RhoMin"] = th.p2_rho_min(pi)
    d["Feasible"] = 1 if th.p2_feasible(N, pi, Rstar, tau) else 0
    d["EpsVAdapt"] = th.p2_eps_V_adaptive(N, pi, e2, Rstar, tau)
    d["EpsMAdapt"] = e2 - d["EpsVAdapt"]
    d["ErrVAdapt"] = th.p2_err(d["NV"], d["EpsVAdapt"])
    d["ErrMAdapt"] = th.p2_err(d["NM"], d["EpsMAdapt"])
    d["RiskVAdapt"] = th.p2_risk(d["NV"], d["EpsVAdapt"])
    d["KappaRatio"] = (pi / (1 - pi)) ** (2.0 / 3.0)
    d["BreachStar"] = 1 if th.p2_breach(d["NV"], d["EpsVStar"], Rstar) else 0
    d["BreachCommon"] = 1 if th.p2_breach(d["NV"], e2 / 2, Rstar) else 0
    for cid, tag in (("p2_pi001", "PiOne"), ("p2_pi002", "PiTwo"), ("p2_pi02", "PiTwoPct"),
                     ("p2_pi05", "PiFivePct"), ("p2_pi01", "PiTenPct"), ("p2_pi03", "PiThirtyPct"),
                     ("p2_eps1", "EpsOne"), ("p2_eps2", "EpsTwoEx"), ("p2_eps6", "EpsSix"),
                     ("p2_eps8", "EpsEight"), ("p2_R05", "RFive"), ("p2_R005", "RHalfPct"),
                     ("p2_R02", "RTwoPct"), ("p2_tau005", "TauSmall"), ("p2_tau001", "TauTiny"),
                     ("p2_tau050", "TauBig"), ("p2_N50000", "NSmall"),
                     ("p2_N200000", "NBig"), ("p2_mixA", "MixA"), ("p2_mixB", "MixB"),
                     ("p2_mixC", "MixC")):
        for fld, sfx in (("epsV_star", "EpsVStar"), ("eps_safe_V", "EpsSafeV"),
                         ("eps_tot_crit", "EpsTotCrit"), ("NV_crit", "NVCrit"),
                         ("errV_star", "ErrVStar"), ("errV_adapt", "ErrVAdapt"),
                         ("epsV_adapt", "EpsVAdapt"), ("riskV_star", "RiskVStar"),
                         ("gap_common", "GapCommon"), ("ratio_common", "RatioCommon"),
                         ("breach_star", "Breach"), ("feasible", "Feasible"),
                         ("eps_min", "EpsMin"), ("eps_floor_V", "EpsFloorV"),
                         ("NV", "NV"), ("risk_pop", "RiskPop"), ("eps_safe_pop", "EpsSafePop")):
            d[tag + sfx] = _tv(res, cid, fld)
        d[tag + "Pi"] = _hyper(res, cid, "pi")
        d[tag + "EpsTot"] = _hyper(res, cid, "eps_tot")
        d[tag + "RStar"] = _hyper(res, cid, "Rstar")
        d[tag + "Tau"] = _hyper(res, cid, "tau")
        d[tag + "N"] = _hyper(res, cid, "N")

    # ---------------- P3 ----------------
    b3 = (P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, P.a3_3, P.s3_3)
    t3 = th.p3_thresholds(*b3)
    d["LThree"] = P.L3
    d["AOne"] = P.a1_3
    d["SOne"] = P.s1_3
    d["ATwo"] = P.a2_3
    d["STwo"] = P.s2_3
    d["AThree"] = P.a3_3
    d["SThree"] = P.s3_3
    d["RhoOne"] = t3["rho1"]
    d["RhoTwo"] = t3["rho2"]
    d["RhoThree"] = t3["rho3"]
    d["ROne"] = t3["r01"]
    d["RTwo"] = t3["r12"]
    d["RThree"] = t3["r23"]
    d["RZeroTwo"] = t3["r02"]
    d["ROneThree"] = t3["r13"]
    d["RZeroThree"] = t3["r03"]
    lad = th.p3_ladder(*b3)
    d["PopCost"] = lad["pop_cost"]
    for k in range(4):
        d["Share%d" % k] = lad["shares"][k]
    d["NActiveThree"] = len(lad["active"])
    d["AOneStar"] = P.s1_3 * P.a2_3 / P.s2_3   # r01 = r12 boundary
    d["AThreeStar"] = P.a2_3 + (P.s3_3 - P.s2_3) * P.L3 * t3["r12"]  # r12 = r23 boundary
    d["LGateCorner"] = P.a2_3 + (P.s3_3 - P.s2_3) * P.L3  # r23 = 1 corner
    for cid, tag in (("p3_L50", "LFifty"), ("p3_L200", "LTwoHundred"), ("p3_L400", "LFourHundred"),
                     ("p3_L1000", "LOneThousand"), ("p3_a1_4", "AOneFour"), ("p3_a1_14", "AOneFourteen"),
                     ("p3_a2_14", "ATwoFourteen"), ("p3_a2_30", "ATwoThirty"),
                     ("p3_a3_28", "AThreeTwentyeight"), ("p3_a3_34", "AThreeThirtyfour"),
                     ("p3_a3_50", "AThreeFifty"), ("p3_s1_02", "SOneLow"),
                     ("p3_s1_045", "SOneHigh"), ("p3_s2_05", "STwoLow"), ("p3_s2_08", "STwoHigh"),
                     ("p3_s3_075", "SThreeLow"), ("p3_s3_098", "SThreeHigh"),
                     ("p3_cex1", "CexOne"), ("p3_cex2", "CexTwo"),
                     ("p3_mixA", "LadMixA"), ("p3_mixB", "LadMixB")):
        for fld, sfx in (("r01", "ROne"), ("r12", "RTwo"), ("r23", "RThree"),
                         ("r13", "ROneThree"), ("r02", "RZeroTwo"),
                         ("rho1", "RhoOne"), ("rho2", "RhoTwo"), ("rho3", "RhoThree"),
                         ("pop_cost", "PopCost"), ("n_active", "NActive"),
                         ("band_share_0", "ShareZero"), ("band_share_1", "ShareOne"),
                         ("band_share_2", "ShareTwo"), ("band_share_3", "ShareThree"),
                         ("instrument1_on_envelope", "OnOne"),
                         ("instrument2_on_envelope", "OnTwo"),
                         ("instrument3_on_envelope", "OnThree"),
                         ("adjacent_order_23", "AdjTwoThree"), ("icer_order", "IcerOrder")):
            d[tag + sfx] = _tv(res, cid, fld)
        d[tag + "L"] = _hyper(res, cid, "L")
        d[tag + "AOne"] = _hyper(res, cid, "a1")
        d[tag + "ATwo"] = _hyper(res, cid, "a2")
        d[tag + "AThree"] = _hyper(res, cid, "a3")

    # ---------------- P4 ----------------
    H = th.p4_harm(P.L4, P.n, P.p, P.v)
    x4 = th.p4_x(H, P.gamma4)
    wf = th.p4_waterfill_capped(x4, P.gamma4, P.B4, P.cap)
    d["LFour"] = P.L4
    d["GamFour"] = P.gamma4
    d["BFour"] = P.B4
    d["HTot"] = sum(H)
    names = ("One", "Two", "Three", "Four", "Five")
    for i, nm in enumerate(names):
        d["H" + nm] = H[i]
        d["X" + nm] = x4[i]
        d["Eps" + nm] = wf["eps"][i]
        d["ResI" + nm] = th.p4_residual(H, P.gamma4, wf["eps"])[i]
        d["N" + nm] = P.n[i]
        d["P" + nm] = P.p[i]
        d["V" + nm] = P.v[i]
        d["Cap" + nm] = P.cap[i]
    d["Mu"] = wf["mu"]
    d["Residual"] = th.p4_residual_total(H, P.gamma4, wf["eps"])
    d["Prevented"] = d["HTot"] - d["Residual"]
    d["PrevShare"] = d["Prevented"] / d["HTot"]
    d["REq"] = th.p4_req_equal(H, P.gamma4, P.B4, P.cap)
    d["RProp"] = th.p4_rprop(H, P.gamma4, P.B4)
    d["RPrio"] = th.p4_rprio(H, P.gamma4, P.B4)
    d["RedEq"] = (d["REq"] - d["Residual"]) / d["REq"]
    d["GainEq"] = (d["REq"] - d["Residual"]) / d["HTot"]
    d["RedProp"] = (d["RProp"] - d["Residual"]) / d["RProp"]
    d["RedPrio"] = (d["RPrio"] - d["Residual"]) / d["RPrio"]
    d["Leader"] = max(range(5), key=lambda i: x4[i]) + 1
    d["RatioLeadMin"] = x4[d["Leader"] - 1] / min(x4)
    d["ELeadMin"] = wf["eps"][d["Leader"] - 1] / wf["eps"][x4.index(min(x4))]
    d["NActiveFour"] = len(wf["active"])
    d["NCappedFour"] = len(wf["capped"])
    d["CapSum"] = sum(P.cap)
    wf0 = th.p4_waterfill_capped(x4, P.gamma4, P.B4, (100.0,) * 5)
    d["MuNoCap"] = wf0["mu"]
    d["ResNoCap"] = th.p4_residual_total(H, P.gamma4, wf0["eps"])
    for cid, tag in (("p4_B5", "BFive"), ("p4_B10", "BTen"), ("p4_B30", "BThirty"),
                     ("p4_nocap", "NoCap"), ("p4_gam02", "GamLow"), ("p4_gam10", "GamHigh"),
                     ("p4_L200", "LTwoHundred"), ("p4_L5000", "LFiveThousand"), ("p4_vone", "VOne"),
                     ("p4_highrisk", "HighRisk"), ("p4_lowrisk", "LowRisk"),
                     ("p4_bign", "BigN"), ("p4_flatn", "FlatN"), ("p4_cap5_2", "CapFiveTwo"),
                     ("p4_mixA", "MixA"), ("p4_mixB", "MixB")):
        for fld, sfx in (("mu", "Mu"), ("residual", "Residual"), ("n_active", "NActive"),
                         ("n_capped", "NCapped"), ("red_eq", "RedEq"),
                         ("prev_share", "PrevShare"),
                         ("ratio_leader_min", "RatioLeadMin"), ("eps", "EpsList"),
                         ("harm", "HList"), ("x", "XList")):
            d[tag + sfx] = _tv(res, cid, fld)
        d[tag + "Leader"] = _tv(res, cid, "leader") + 1
        d[tag + "B"] = _hyper(res, cid, "B")
        d[tag + "Gam"] = _hyper(res, cid, "gamma")
        d[tag + "L"] = _hyper(res, cid, "L")
        d[tag + "EpsFive"] = _tv(res, cid, "eps")[4]
        d[tag + "MuEps"] = _tv(res, cid, "mu")

    # ---------------- P5 ----------------
    p5_, L5, W5, k5, ell5, del5, kap5, h5, rho5, dc5, dt5 = (
        P.p5, P.L5, P.W5, P.k5, P.ell5, P.delta5, P.kappa5, P.h5, P.rho5,
        P.delta_claim5, P.delta_true5)
    d["PFive"] = p5_
    d["LFive"] = L5
    d["WFive"] = W5
    d["KFive"] = k5
    d["EllFive"] = ell5
    d["DeltaFive"] = del5
    d["KapFive"] = kap5
    d["HParamFive"] = h5
    d["RhoFive"] = rho5
    d["DeltaClaim"] = dc5
    d["DeltaTrue"] = dt5
    d["DMax"] = th.p5_delta_max(p5_, L5, W5, k5)
    d["Worth"] = 1 if th.p5_audit_worth(p5_, L5, W5, k5, del5) else 0
    d["CostPolicy"] = th.p5_cost(del5, p5_, L5, W5, k5, del5)
    d["BenefitSingle"] = p5_ * L5 - d["CostPolicy"]
    d["FStar"] = th.p5_f_star(p5_, ell5, k5, W5, del5)
    d["JMin"] = th.p5_J_min(p5_, ell5, k5, W5, del5)
    d["DSw"] = th.p5_delta_sw(p5_, L5, ell5, W5, k5)
    d["QStar"] = th.p5_q_star(h5, kap5, W5, p5_)
    d["HMin"] = th.p5_H_min(k5, h5, W5, p5_, kap5)
    d["JEffort"] = 2.0 * math.sqrt(p5_ * ell5 * d["HMin"])
    d["HCol"] = th.p5_h_col(p5_, L5, ell5, k5, W5, kap5)
    d["DMaxBel"] = th.p5_delta_max_bel(p5_, L5, W5, k5, rho5)
    d["BiasWidth"] = d["DMax"] - d["DMaxBel"]
    over = th.p5_overconf(p5_, L5, W5, k5, dc5, dt5)
    d["OverTheta"] = over["theta"]
    d["OverCost"] = over["cost"]
    d["OverBenefit"] = over["benefit"]
    d["OverLoss"] = over["loss"]
    d["LossNoAudit"] = p5_ * L5
    d["Ytwo"] = kap5 * (1 - p5_) * W5 / d["HCol"]
    d["QStarCol"] = math.log(d["Ytwo"]) / kap5
    d["DeltaSwRatio"] = d["DSw"] / d["DMax"]
    d["EllCrit"] = L5 / 4.0
    d["FCost"] = th.p5_cost_freq(d["FStar"], p5_, ell5, k5, W5, del5)
    for cid, tag in (("p5_p002", "PTwo"), ("p5_p004", "PFour"), ("p5_p015", "PFifteen"),
                     ("p5_L100", "LHundred"), ("p5_L400", "LFourHundred"), ("p5_W30", "WThirty"),
                     ("p5_W120", "WOneTwenty"), ("p5_k1", "KOne"), ("p5_k10", "KTen"),
                     ("p5_ell5", "EllFive"), ("p5_ell80", "EllEighty"),
                     ("p5_delta005", "DeltaFivePct"), ("p5_delta025", "DeltaTwentyfive"),
                     ("p5_delta045", "DeltaFortyfive"), ("p5_delta070", "DeltaSeventy"),
                     ("p5_kappa025", "KapLow"), ("p5_kappa10", "KapHigh"),
                     ("p5_h2", "HTwo"), ("p5_h8", "HEight"), ("p5_h9", "HNine"),
                     ("p5_h12", "HTwelve"), ("p5_rho03", "RhoLow"), ("p5_rho08", "RhoHigh"),
                     ("p5_overclaim", "Overclaim")):
        for fld, sfx in (("delta_max", "DMax"), ("worth", "Worth"), ("cost_policy", "Cost"),
                         ("f_star", "FStar"), ("J_min", "JMin"), ("delta_sw", "DSw"),
                         ("worth_freq", "WorthFreq"), ("q_star", "QStar"),
                         ("H_min", "HMin"), ("J_effort", "JEffort"),
                         ("worth_effort", "WorthEffort"), ("h_col", "HCol"),
                         ("delta_max_bel", "DMaxBel"), ("bias_width", "BiasWidth"),
                         ("over_loss", "OverLoss"), ("over_theta", "OverTheta"),
                         ("over_cost", "OverCost"), ("over_benefit", "OverBenefit"),
                         ("cost_freq_policy", "CostFreq")):
            d[tag + sfx] = _tv(res, cid, fld)
        d[tag + "Delta"] = _hyper(res, cid, "delta")
        d[tag + "P"] = _hyper(res, cid, "p")
        d[tag + "L"] = _hyper(res, cid, "L")
        d[tag + "W"] = _hyper(res, cid, "W")
        d[tag + "K"] = _hyper(res, cid, "k")
        d[tag + "Ell"] = _hyper(res, cid, "ell")
        d[tag + "Kap"] = _hyper(res, cid, "kappa")
        d[tag + "H"] = _hyper(res, cid, "h")

    # ---------------- bibliography ----------------
    if bib:
        d["NBib"] = bib.get("n_entries", 0)
        d["NBibArxiv"] = bib.get("n_arxiv", 0)
        d["NBibDoi"] = bib.get("n_doi", 0)
        d["NBibMatched"] = bib.get("n_matched", 0)
        d["NBibCited"] = bib.get("n_cited", 0)
    return d


# ---------------------------------------------------------------------------
# tables
# ---------------------------------------------------------------------------
def tab_params(res, verif, bib) -> str:
    rows = [
        ("P1 composition",
         "$\\rho=\\DpParamRho$, $\\delta=\\DpParamDelta$, $\\varepsilon_{\\rm tot}=\\DpParamEpsTot$, $u=\\DpParamU$, $\\alpha=\\DpParamAlpha$, $w=\\DpParamW$"),
        ("P2 equity",
         "$N=\\DpParamN$, $\\pi=\\DpParamPi$, $\\varepsilon_{\\rm tot}=\\DpParamEpsTotTwo$, $R^{\\star}=\\DpParamRStar$, $\\tau=\\DpParamTau$"),
        ("P3 ladder",
         "$L=\\DpParamLThree$, $(a_1,s_1)=\\DpParamAOne,\\DpParamSOne$, $(a_2,s_2)=\\DpParamATwo,\\DpParamSTwo$, $(a_3,s_3)=\\DpParamAThree,\\DpParamSThree$"),
        ("P4 water-filling",
         "$L=\\DpParamLFour$, $\\gamma=\\DpParamGamFour$, $B=\\DpParamBFour$; $n=\\DpParamNList$, $p=\\DpParamPList$, $v=\\DpParamVList$, $\\bar c=\\DpParamCapList$"),
        ("P5 audit",
         "$p=\\DpParamPFive$, $L=\\DpParamLFive$, $W=\\DpParamWFive$, $k=\\DpParamKFive$, $\\ell=\\DpParamEllFive$, $\\delta=\\DpParamDeltaFive$, $\\kappa=\\DpParamKapFive$, $h=\\DpParamHFive$, $\\rho=\\DpParamRhoFive$"),
    ]
    body = "\n".join("%s & %s \\\\" % (a, b) for a, b in rows)
    return (
        "\\begin{table}[htbp]\n\\centering\n\\small\n"
        "\\caption{Baseline parameters (illustrative settings, not estimates of any real system).}\n"
        "\\label{tab:params}\n"
        "\\begin{tabular}{@{}lp{0.80\\linewidth}@{}}\n\\toprule\n"
        "Model & Baseline values \\\\\n\\midrule\n" + body + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def tab_key_thresholds(res, verif, bib) -> str:
    d = derived(res, verif, bib)
    rows = [
        ("P1", "$n_{\\max}=%d$, $n_{\\rm simple}=%d$, $\\varepsilon^{\\star}=%s$, $n^{\\star}=%d$, $W(\\varepsilon^{\\star})=%s$"
         % (d["NMax"], d["NSimple"], fmt_val(d["EpsStar"], "f4"), d["NStar"], fmt_val(d["NetStar"], "f4"))),
        ("P2", "$\\varepsilon_V^{\\star}=%s$, $\\varepsilon_V^{\\rm safe}=%s$, $\\varepsilon_{\\rm tot}^{\\rm crit}=%s$, $N_V^{\\rm crit}=%s$"
         % (fmt_val(d["EpsVStar"], "f4"), fmt_val(d["EpsSafeV"], "f4"),
            fmt_val(d["EpsTotCrit"], "f4"), fmt_val(d["NVCrit"], "f1"))),
        ("P3", "$r_{01}=%s$, $r_{12}=%s$, $r_{23}=%s$, $C_{\\rm pop}=%s$"
         % (fmt_val(d["ROne"], "f4"), fmt_val(d["RTwo"], "f4"),
            fmt_val(d["RThree"], "f4"), fmt_val(d["PopCost"], "f4"))),
        ("P4", "$\\mu=%s$, $R_{\\rm wf}=%s$, $R_{\\rm eq}=%s$, $(R_{\\rm eq}-R_{\\rm wf})/R_{\\rm eq}=%s$"
         % (fmt_val(d["Mu"], "f2"), fmt_val(d["Residual"], "f2"),
            fmt_val(d["REq"], "f2"), fmt_val(d["RedEq"], "f4"))),
        ("P5", "$\\delta_{\\max}=%s$, $\\delta_{\\rm sw}=%s$, $f^{\\star}=%s$, $q^{\\star}=%s$, $h_{\\rm col}=%s$"
         % (fmt_val(d["DMax"], "f4"), fmt_val(d["DSw"], "f4"), fmt_val(d["FStar"], "f4"),
            fmt_val(d["QStar"], "f4"), fmt_val(d["HCol"], "f4"))),
    ]
    body = "\n".join("%s & %s \\\\" % (a, b) for a, b in rows)
    return (
        "\\begin{table}[htbp]\n\\centering\n\\small\n"
        "\\caption{Baseline thresholds of the five propositions.}\n\\label{tab:keythresholds}\n"
        "\\begin{tabular}{@{}lp{0.84\\linewidth}@{}}\n\\toprule\n"
        " & Baseline value \\\\\n\\midrule\n" + body + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def tab_p1(res, verif, bib) -> str:
    rows = []
    for cid, cc in res["conditions"].items():
        if cc["group"] != "P1":
            continue
        h, t = cc["hyper"], cc["theory"]
        short = cid[3:].replace("_", "\\_")
        # audit m2: print the spent budget eps_o = min(eps*, eps_tot) so that a capped
        # row never shows the unconstrained eps* beside the constrained welfare.
        rows.append("%s & %.4f & %.0e & %.1f & %d & %d & %.4f & %d & %.4f \\\\" % (
            short, h["rho"], h["delta"], h["eps_tot"], t["n_max"], t["n_simple"],
            t["eps_opt"], t["n_star"], t["net_star"]))
    return (
        "\\begin{table}[htbp]\n\\centering\n\\scriptsize\n"
        "\\caption{P1 composition conditions: accumulated budget capacity $n_{\\max}$ (zCDP) "
        "and $n_{\\rm simple}$ (per-query composition), utility-risk optimal spent budget "
        "$\\varepsilon_o=\\min\\{\\varepsilon^{\\star},\\varepsilon_{\\rm tot}\\}$ "
        "(equal to $\\varepsilon^{\\star}$ where the cap is slack), funded queries $n^{\\star}$ "
        "and net welfare $W(\\varepsilon_o)$.}\n\\label{tab:p1compose}\n"
        "\\begin{tabular}{@{}lrrrrrrrr@{}}\n\\toprule\n"
        "id & $\\rho$ & $\\delta$ & $\\varepsilon_{\\rm tot}$ & $n_{\\max}$ & $n_{\\rm simple}$ "
        "& $\\varepsilon_o$ & $n^{\\star}$ & $W(\\varepsilon_o)$ \\\\\n\\midrule\n"
        + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def tab_p2(res, verif, bib) -> str:
    rows = []
    for cid, cc in res["conditions"].items():
        if cc["group"] != "P2":
            continue
        h, t = cc["hyper"], cc["theory"]
        short = cid[3:].replace("_", "\\_")
        brut = "B" if t["breach_star"] > 0.5 else "--"
        feas = "Y" if t["feasible"] > 0.5 else "N"
        rows.append("%s & %.4f & %.0f & %.1f & %.4f & %.4f & %s & %.4f & %s \\\\" % (
            short, h["pi"], t["NV"], h["eps_tot"], t["epsV_star"], t["eps_safe_V"], brut,
            t["epsV_adapt"], feas))
    return (
        "\\begin{table}[htbp]\n\\centering\n\\scriptsize\n"
        "\\caption{P2 equity conditions: error-optimal minority budget $\\varepsilon_V^{\\star}$, "
        "risk ceiling $\\varepsilon_V^{\\rm safe}$, ceiling breach B, adaptive budget "
        "$\\varepsilon_V^{\\rm ad}$ and floor feasibility.}\n\\label{tab:p2equity}\n"
        "\\begin{tabular}{@{}lrrrrrlrl@{}}\n\\toprule\n"
        "id & $\\pi$ & $N_V$ & $\\varepsilon_{\\rm tot}$ & $\\varepsilon_V^{\\star}$ & "
        "$\\varepsilon_V^{\\rm safe}$ & breach & $\\varepsilon_V^{\\rm ad}$ & feas. \\\\\n\\midrule\n"
        + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def tab_p3(res, verif, bib) -> str:
    rows = []
    for cid, cc in res["conditions"].items():
        if cc["group"] != "P3":
            continue
        h, t = cc["hyper"], cc["theory"]
        short = cid[3:].replace("_", "\\_")
        act = ",".join(str(a) for a in t["active"])
        rows.append("%s & %.4f & %.4f & %.4f & %s & %d & %.4f \\\\" % (
            short, t["r01"], t["r12"], t["r23"], act, t["n_active"], t["pop_cost"]))
    return (
        "\\begin{table}[htbp]\n\\centering\n\\scriptsize\n"
        "\\caption{P3 protection-ladder conditions: switch exposures and the exact lower-envelope "
        "active set (0 raw, 1 global DP, 2 group-adaptive DP, 3 stop/synthetic gate).}\n"
        "\\label{tab:p3ladder}\n"
        "\\begin{tabular}{@{}lrrrlrr@{}}\n\\toprule\n"
        "id & $r_{01}$ & $r_{12}$ & $r_{23}$ & active & $n_{\\rm act}$ & $C_{\\rm pop}$ \\\\\n\\midrule\n"
        + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def tab_p4(res, verif, bib) -> str:
    rows = []
    n_prop_viol = n_prio_viol = n_cond = 0
    for cid, cc in res["conditions"].items():
        if cc["group"] != "P4":
            continue
        h, t = cc["hyper"], cc["theory"]
        short = cid[3:].replace("_", "\\_")
        n_cond += 1
        H, caps, B = t["harm"], h["cap"], h["B"]
        Htot = sum(H)
        vp = any(B * H[i] / Htot > caps[i] + 1e-12 for i in range(5))
        top = max(range(5), key=lambda i: t["x"][i])
        vq = B > caps[top] + 1e-12
        n_prop_viol += int(vp)
        n_prio_viol += int(vq)
        rows.append("%s & %.1f & %.2f & %d & %d & %.2f & %.4f & %.2f%s & %.2f%s \\\\" % (
            short, B, t["mu"], t["n_active"], t["n_capped"], t["residual"], t["red_eq"],
            t["rprop"], "$^\\ast$" if vp else "", t["rprio"], "$^\\ast$" if vq else ""))
    return (
        "\\begin{table}[htbp]\n\\centering\n\\scriptsize\n"
        "\\caption{P4 capped water-filling conditions: water level $\\mu$, active and capped "
        "classes, feasible residual risk $R_{\\rm wf}$ and the reduction $(R_{\\rm eq}-R_{\\rm wf})/R_{\\rm eq}$ "
        "against the feasible equal-level split; the last two columns are the uncapped reference "
        "rules $R_{\\rm prop}^{\\dagger}$ (harm-proportional) and $R_{\\rm prio}^{\\dagger}$ (risk-first), "
        "which ignore the per-class ceilings and are not feasible allocations. "
        "$^{\\dagger}$uncapped rule; $^{\\ast}$exceeds at least one class ceiling "
        "(proportional in %d of %d conditions, risk-first in %d of %d).}"
        "\\label{tab:p4waterfill}\n"
        "\\begin{tabular}{@{}lrrrrrrrr@{}}\n\\toprule\n"
        "id & $B$ & $\\mu$ & active & capped & $R_{\\rm wf}$ & $(R_{\\rm eq}-R_{\\rm wf})/R_{\\rm eq}$ "
        "& $R_{\\rm prop}^{\\dagger}$ & $R_{\\rm prio}^{\\dagger}$ \\\\\n\\midrule\n"
        % (n_prop_viol, n_cond, n_prio_viol, n_cond)
        + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def tab_p5(res, verif, bib) -> str:
    rows = []
    for cid, cc in res["conditions"].items():
        if cc["group"] != "P5":
            continue
        h, t = cc["hyper"], cc["theory"]
        short = cid[3:].replace("_", "\\_")
        worth = "Y" if t["worth"] > 0.5 else "--"
        wfreq = "Y" if t["worth_freq"] > 0.5 else "--"
        rows.append("%s & %.2f & %.4f & %s & %s & %.4f & %.4f & %.2f \\\\" % (
            short, h["delta"], t["delta_max"], worth, wfreq, t["f_star"], t["delta_sw"],
            t["J_min"]))
    return (
        "\\begin{table}[htbp]\n\\centering\n\\scriptsize\n"
        "\\caption{P5 noisy-audit conditions: separation boundary $\\delta_{\\max}$ (single audit), "
        "frequency boundary $\\delta_{\\rm sw}$, optimal frequency $f^{\\star}$ and cost $J_{\\min}$.}\n"
        "\\label{tab:p5audit}\n"
        "\\begin{tabular}{@{}lrrrrrrr@{}}\n\\toprule\n"
        "id & $\\delta$ & $\\delta_{\\max}$ & single & freq. & $f^{\\star}$ & $\\delta_{\\rm sw}$ & $J_{\\min}$ \\\\\n\\midrule\n"
        + "\n".join(rows) + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def tab_sim_summary(res, verif, bib) -> str:
    d = derived(res, verif, bib)
    rows = [
        ("P1", d["NcondP1"], d["DevP1"], d["DevRelP1"], "Gaussian privacy loss, averaged MSE"),
        ("P2", d["NcondP2"], d["DevP2"], d["DevRelP2"], "Laplace group-mean errors"),
        ("P3", d["NcondP3"], d["DevP3"], d["DevRelP3"], "uniform exposure draw"),
        ("P4", d["NcondP4"], d["DevP4"], d["DevRelP4"], "binomial breach counts"),
        ("P5", d["NcondP5"], d["DevP5"], d["DevRelP5"], "audit evidence, geometric delay"),
    ]
    body = "\n".join("%s & %d & %s & %.2f\\%% & %s \\\\" % (
        g, n, fmt_val(dv, "f5"), 100.0 * dr, what) for g, n, dv, dr, what in rows)
    return (
        "\\begin{table}[htbp]\n\\centering\n\\small\n"
        "\\caption{CPU simulation summary: conditions per proposition, the largest absolute "
        "deviation between the simulated mean and the closed form, and the relative size of "
        "that same maximum against the closed-form value where it occurs (the absolute "
        "deviations span different scales, e.g. P4 residuals of order $10^4$ against P1 MSE "
        "of order $10^2$).}\n\\label{tab:simsummary}\n"
        "\\begin{tabular}{@{}lrllp{0.40\\linewidth}@{}}\n\\toprule\n"
        "group & conditions & max $|$sim $-$ closed form$|$ & relative at max & simulated quantity \\\\\n\\midrule\n"
        + body + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


def tab_verify(res, verif, bib) -> str:
    rows = []
    for g in ("p1", "p2", "p3", "p4", "p5"):
        v = verif["groups"][g]
        rows.append("%s & %d & %d & %d & %d & %s \\\\" % (
            g.upper(), v["checks"], v["identities"], v["independent"], v["n_fail"],
            fmt_val(v["max_residual"], "g3")))
    body = "\n".join(rows)
    return (
        "\\begin{table}[htbp]\n\\centering\n\\small\n"
        "\\caption{Independent-route verification: checks per proposition, of which definitional "
        "identities are counted separately from independent-route checks.}\n\\label{tab:verify}\n"
        "\\begin{tabular}{@{}lrrrrr@{}}\n\\toprule\n"
        "group & checks & identities & independent & failures & max residual \\\\\n\\midrule\n"
        + body + "\n\\bottomrule\n\\end{tabular}\n\\end{table}\n")


# ---------------------------------------------------------------------------
# macros
# ---------------------------------------------------------------------------
def build_macros(res, verif, bib) -> None:
    global _macros, _claims
    _macros = {}
    _claims = []
    d = derived(res, verif, bib)

    def M(name, key, fmt="f4"):
        add("Dp" + name, d[key], fmt, "derived:" + key)

    def P_(name, value, fmt, param):
        add("Dp" + name, value, fmt, "param:" + param)

    # ---- study level ----
    for nm, key, fmt in (
            ("NCond", "NCond", "f0"), ("NcondPone", "NcondP1", "f0"),
            ("NcondPtwo", "NcondP2", "f0"), ("NcondPthree", "NcondP3", "f0"),
            ("NcondPfour", "NcondP4", "f0"), ("NcondPfive", "NcondP5", "f0"),
            ("NSeeds", "NSeeds", "f0"), ("SeedStride", "SeedStride", "f0"),
            ("Bboot", "Bboot", "raw"), ("ResShaFull", "ResShaFull", "raw"),
            ("ResSha", "ResSha", "raw"), ("TShaFull", "TShaFull", "raw"),
            ("TSha", "TSha", "raw"), ("Shabits", "Shabits", "f0"),
            ("NTables", "NTables", "f0"), ("NFigs", "NFigs", "f0"),
            ("NTests", "NTests", "f0"), ("VerifNChecks", "VerifNChecks", "f0"),
            ("VerifIdentities", "VerifIdentities", "f0"),
            ("VerifIndependent", "VerifIndependent", "f0"),
            ("VerifNFail", "VerifNFail", "f0"), ("VerifWorst", "VerifWorst", "g3"),
            ("VerifPone", "VerifP1", "f0"), ("VerifPtwo", "VerifP2", "f0"),
            ("VerifPthree", "VerifP3", "f0"), ("VerifPfour", "VerifP4", "f0"),
            ("VerifPfive", "VerifP5", "f0"),
            ("DevPone", "DevP1", "f5"), ("DevPtwo", "DevP2", "f5"),
            ("DevPthree", "DevP3", "f5"), ("DevPfour", "DevP4", "f5"),
            ("DevPfive", "DevP5", "f5"),
            ("NBib", "NBib", "f0"), ("NBibArxiv", "NBibArxiv", "f0"),
            ("NBibDoi", "NBibDoi", "f0"), ("NBibMatched", "NBibMatched", "f0"),
            ("NBibCited", "NBibCited", "f0"),
            ("NCapViolProp", "NCapViolProp", "f0"),
            ("NCapViolPrio", "NCapViolPrio", "f0"),
            ("NPropBeats", "NPropBeats", "f0")):
        M(nm, key, fmt)

    # ---- parameters ----
    P_("ParamRho", P.rho1, "raw", "rho1")
    P_("ParamDelta", P.delta1, "raw", "delta1")
    P_("ParamEpsTot", P.epsTot1, "f1", "epsTot1")
    P_("ParamU", P.u1, "f1", "u1")
    P_("ParamAlpha", P.alpha1, "f2", "alpha1")
    P_("ParamW", P.w1, "f1", "w1")
    P_("ParamN", P.N2, "raw", "N2")
    P_("ParamPi", P.piV2, "raw", "piV2")
    P_("ParamEpsTotTwo", P.epsTot2, "f1", "epsTot2")
    P_("ParamRStar", P.Rstar2, "raw", "Rstar2")
    P_("ParamTau", P.tau2, "raw", "tau2")
    P_("ParamLThree", P.L3, "f0", "L3")
    P_("ParamAOne", P.a1_3, "f1", "a1_3")
    P_("ParamSOne", P.s1_3, "f2", "s1_3")
    P_("ParamATwo", P.a2_3, "f1", "a2_3")
    P_("ParamSTwo", P.s2_3, "f2", "s2_3")
    P_("ParamAThree", P.a3_3, "f1", "a3_3")
    P_("ParamSThree", P.s3_3, "f2", "s3_3")
    P_("ParamLFour", P.L4, "f0", "L4")
    P_("ParamGamFour", P.gamma4, "f2", "gamma4")
    P_("ParamBFour", P.B4, "f1", "B4")
    add("DpParamNList", d["NList"], "raw", "derived:NList")
    add("DpParamPList", d["PList"], "raw", "derived:PList")
    add("DpParamVList", d["VList"], "raw", "derived:VList")
    add("DpParamCapList", d["CapList"], "raw", "derived:CapList")
    P_("ParamPFive", P.p5, "f2", "p5")
    P_("ParamLFive", P.L5, "f0", "L5")
    P_("ParamWFive", P.W5, "f0", "W5")
    P_("ParamKFive", P.k5, "f1", "k5")
    P_("ParamEllFive", P.ell5, "f0", "ell5")
    P_("ParamDeltaFive", P.delta5, "f2", "delta5")
    P_("ParamKapFive", P.kappa5, "f2", "kappa5")
    P_("ParamHFive", P.h5, "f1", "h5")
    P_("ParamRhoFive", P.rho5, "f2", "rho5")

    # ---- curated proposition macros ----
    specs = [
        # P1
        ("Cone", "Cone", "f4"), ("EpsQuery", "EpsQuery", "f4"), ("NMax", "NMax", "f0"),
        ("NSimple", "NSimple", "f0"), ("RatioNmax", "RatioNmax", "f2"),
        ("EpsStar", "EpsStar", "f4"), ("EpsOpt", "EpsOpt", "f4"), ("NStar", "NStar", "f0"),
        ("EpsUsed", "EpsUsed", "f4"), ("TailStar", "TailStar", "e2"),
        ("QNinetyFiveStar", "Q95Star", "f4"), ("MseStar", "MseStar", "f4"),
        ("MarginalN", "MarginalN", "f4"), ("NetStar", "NetStar", "f4"),
        ("NetTot", "NetTot", "f4"), ("VarStar", "VarStar", "f4"), ("MeanStar", "MeanStar", "f4"),
        ("PoneEpsTOneEpsOpt", "EpsTOneEpsOpt", "f4"), ("PoneEpsTOneNStar", "EpsTOneNStar", "f0"),
        ("PoneEpsTOneNMax", "EpsTOneNMax", "f0"),
        ("PoneRhoSmallNMax", "RhoSmallNMax", "f0"), ("PoneRhoMidNMax", "RhoMidNMax", "f0"),
        ("PoneRhoBigNMax", "RhoBigNMax", "f0"),
        ("PoneDelSmallNMax", "DelSmallNMax", "f0"), ("PoneDelBigNMax", "DelBigNMax", "f0"),
        ("PoneDelSmallTail", "DelSmallTail", "e2"), ("PoneDelBigTail", "DelBigTail", "e2"),
        ("PoneUFiveEpsStar", "UFiveEpsStar", "f4"), ("PoneUFiveNStar", "UFiveNStar", "f0"),
        ("PoneUTwentyEpsStar", "UTwentyEpsStar", "f4"),
        ("PoneUCornerEpsStar", "UCornerEpsStar", "f4"), ("PoneUCornerNStar", "UCornerNStar", "f0"),
        ("PoneAlphaLowEpsStar", "AlphaLowEpsStar", "f4"), ("PoneAlphaLowNStar", "AlphaLowNStar", "f0"),
        ("PoneAlphaHighEpsStar", "AlphaHighEpsStar", "f4"), ("PoneAlphaHighNStar", "AlphaHighNStar", "f0"),
        ("PoneWLowEpsStar", "WLowEpsStar", "f4"), ("PoneWHighEpsStar", "WHighEpsStar", "f4"),
        ("PoneMixAEpsStar", "MixAEpsStar", "f4"), ("PoneMixANStar", "MixANStar", "f0"),
        ("PoneMixBEpsStar", "MixBEpsStar", "f4"), ("PoneMixBNStar", "MixBNStar", "f0"),
        # P2
        ("NPop", "NPop", "raw"), ("PiV", "PiV", "raw"), ("NV", "NV", "f0"), ("NM", "NM", "f0"),
        ("EpsTotTwo", "EpsTotTwo", "f1"), ("RStar", "RStar", "raw"), ("TauAcc", "TauAcc", "raw"),
        ("EpsVStar", "EpsVStar", "f4"), ("EpsMStar", "EpsMStar", "f4"),
        ("ErrVStar", "ErrVStar", "e2"), ("ErrMStar", "ErrMStar", "e2"),
        ("ErrCommonV", "ErrCommonV", "e2"), ("ErrCommonM", "ErrCommonM", "e2"),
        ("RatioCommon", "RatioCommon", "f1"), ("GapCommon", "GapCommon", "e2"),
        ("EpsSafeV", "EpsSafeV", "f4"), ("EpsSafeM", "EpsSafeM", "f4"),
        ("EpsSafePop", "EpsSafePop", "f4"), ("EpsTotCrit", "EpsTotCrit", "f4"),
        ("NVCrit", "NVCrit", "f1"), ("RiskVStar", "RiskVStar", "f4"), ("RiskPop", "RiskPop", "e2"),
        ("EpsFloorV", "EpsFloorV", "f4"), ("EpsFloorM", "EpsFloorM", "e2"),
        ("EpsMin", "EpsMin", "f4"), ("RhoMin", "RhoMin", "f3"),
        ("EpsVAdapt", "EpsVAdapt", "f4"), ("EpsMAdapt", "EpsMAdapt", "f4"),
        ("ErrVAdapt", "ErrVAdapt", "e2"), ("ErrMAdapt", "ErrMAdapt", "e2"),
        ("RiskVAdapt", "RiskVAdapt", "f4"), ("KappaRatio", "KappaRatio", "f4"),
        ("PtwoPiOneNV", "PiOneNV", "f0"), ("PtwoPiOneEpsVStar", "PiOneEpsVStar", "f4"),
        ("PtwoPiOneEpsSafeV", "PiOneEpsSafeV", "f4"), ("PtwoPiOneEpsVAdapt", "PiOneEpsVAdapt", "f4"),
        ("PtwoPiTenPctNV", "PiTenPctNV", "f0"), ("PtwoPiTenPctEpsSafeV", "PiTenPctEpsSafeV", "f4"),
        ("PtwoPiTenPctEpsVAdapt", "PiTenPctEpsVAdapt", "f4"),
        ("PtwoPiThirtyPctNV", "PiThirtyPctNV", "f0"),
        ("PtwoPiThirtyPctEpsSafeV", "PiThirtyPctEpsSafeV", "f4"),
        ("PtwoEpsOneBreach", "EpsOneBreach", "f0"), ("PtwoEpsTwoExBreach", "EpsTwoExBreach", "f0"),
        ("PtwoEpsSixBreach", "EpsSixBreach", "f0"), ("PtwoEpsEightBreach", "EpsEightBreach", "f0"),
        ("PtwoEpsSixRiskPop", "EpsSixRiskPop", "e2"), ("PtwoEpsEightRiskPop", "EpsEightRiskPop", "e2"),
        ("PtwoEpsSixEpsSafePop", "EpsSixEpsSafePop", "f4"),
        ("PtwoRFiveEpsSafeV", "RFiveEpsSafeV", "f4"), ("PtwoRFiveEpsTotCrit", "RFiveEpsTotCrit", "f4"),
        ("PtwoRHalfPctEpsSafeV", "RHalfPctEpsSafeV", "f4"),
        ("PtwoRTwoPctEpsSafeV", "RTwoPctEpsSafeV", "f4"), ("PtwoRTwoPctEpsVAdapt", "RTwoPctEpsVAdapt", "f4"),
        ("PtwoTauSmallEpsFloorV", "TauSmallEpsFloorV", "f4"), ("PtwoTauSmallEpsMin", "TauSmallEpsMin", "f4"),
        ("PtwoTauTinyEpsFloorV", "TauTinyEpsFloorV", "f4"), ("PtwoTauTinyFeasible", "TauTinyFeasible", "f0"),
        ("PtwoTauBigEpsFloorV", "TauBigEpsFloorV", "f4"),
        ("PtwoNSmallEpsSafeV", "NSmallEpsSafeV", "f4"), ("PtwoNSmallEpsTotCrit", "NSmallEpsTotCrit", "f4"),
        ("PtwoNBigEpsSafeV", "NBigEpsSafeV", "f4"), ("PtwoNBigNV", "NBigNV", "f0"),
        ("PtwoMixAEpsVAdapt", "MixAEpsVAdapt", "f4"), ("PtwoMixAEpsSafeV", "MixAEpsSafeV", "f4"),
        ("PtwoMixBEpsVAdapt", "MixBEpsVAdapt", "f4"), ("PtwoMixBEpsSafeV", "MixBEpsSafeV", "f4"),
        ("PtwoMixBEpsFloorV", "MixBEpsFloorV", "f4"), ("PtwoMixBFeasible", "MixBFeasible", "f0"),
        ("PtwoMixCEpsVAdapt", "MixCEpsVAdapt", "f4"), ("PtwoMixCEpsTotCrit", "MixCEpsTotCrit", "f4"),
        # P3
        ("LThree", "LThree", "f0"), ("AOne", "AOne", "f1"), ("SOne", "SOne", "f2"),
        ("ATwo", "ATwo", "f1"), ("STwo", "STwo", "f2"), ("AThree", "AThree", "f1"),
        ("SThree", "SThree", "f2"), ("RhoOne", "RhoOne", "f2"), ("RhoTwo", "RhoTwo", "f2"),
        ("RhoThree", "RhoThree", "f2"), ("ROne", "ROne", "f4"), ("RTwo", "RTwo", "f4"),
        ("RThree", "RThree", "f4"), ("RZeroTwo", "RZeroTwo", "f4"), ("ROneThree", "ROneThree", "f4"),
        ("RZeroThree", "RZeroThree", "f4"), ("PopCost", "PopCost", "f4"),
        ("ShareZero", "Share0", "f4"), ("ShareOne", "Share1", "f4"),
        ("ShareTwo", "Share2", "f4"), ("ShareThree", "Share3", "f4"),
        ("NActiveThree", "NActiveThree", "f0"), ("AOneStar", "AOneStar", "f4"),
        ("AThreeStar", "AThreeStar", "f2"), ("LGateCorner", "LGateCorner", "f1"),
        ("PthreeAOneFourROne", "AOneFourROne", "f4"), ("PthreeAOneFourRTwo", "AOneFourRTwo", "f4"),
        ("PthreeAOneFourPopCost", "AOneFourPopCost", "f4"),
        ("PthreeAOneFourteenROne", "AOneFourteenROne", "f4"), ("PthreeAOneFourteenRTwo", "AOneFourteenRTwo", "f4"),
        ("PthreeAOneFourteenOnOne", "AOneFourteenOnOne", "f0"), ("PthreeAOneFourteenNActive", "AOneFourteenNActive", "f0"),
        ("PthreeAOneFourteenPopCost", "AOneFourteenPopCost", "f4"),
        ("PthreeATwoFourteenRTwo", "ATwoFourteenRTwo", "f4"), ("PthreeATwoFourteenRThree", "ATwoFourteenRThree", "f4"),
        ("PthreeATwoFourteenNActive", "ATwoFourteenNActive", "f0"), ("PthreeATwoFourteenShareTwo", "ATwoFourteenShareTwo", "f4"),
        ("PthreeATwoFourteenPopCost", "ATwoFourteenPopCost", "f4"),
        ("PthreeATwoThirtyRTwo", "ATwoThirtyRTwo", "f4"), ("PthreeATwoThirtyRThree", "ATwoThirtyRThree", "f4"),
        ("PthreeATwoThirtyOnTwo", "ATwoThirtyOnTwo", "f0"), ("PthreeATwoThirtyShareOne", "ATwoThirtyShareOne", "f4"),
        ("PthreeATwoThirtyShareThree", "ATwoThirtyShareThree", "f4"), ("PthreeATwoThirtyPopCost", "ATwoThirtyPopCost", "f4"),
        ("PthreeAThreeTwentyeightRThree", "AThreeTwentyeightRThree", "f4"),
        ("PthreeAThreeTwentyeightOnTwo", "AThreeTwentyeightOnTwo", "f0"),
        ("PthreeAThreeTwentyeightPopCost", "AThreeTwentyeightPopCost", "f4"),
        ("PthreeAThreeThirtyfourRThree", "AThreeThirtyfourRThree", "f4"),
        ("PthreeAThreeThirtyfourShareTwo", "AThreeThirtyfourShareTwo", "f4"),
        ("PthreeAThreeThirtyfourShareThree", "AThreeThirtyfourShareThree", "f4"),
        ("PthreeAThreeThirtyfourPopCost", "AThreeThirtyfourPopCost", "f4"),
        ("PthreeAThreeFiftyRThree", "AThreeFiftyRThree", "f4"),
        ("PthreeAThreeFiftyOnThree", "AThreeFiftyOnThree", "f0"),
        ("PthreeAThreeFiftyShareTwo", "AThreeFiftyShareTwo", "f4"),
        ("PthreeAThreeFiftyPopCost", "AThreeFiftyPopCost", "f4"),
        ("PthreeSOneLowRhoOne", "SOneLowRhoOne", "f2"), ("PthreeSOneLowROne", "SOneLowROne", "f4"),
        ("PthreeSOneLowOnOne", "SOneLowOnOne", "f0"), ("PthreeSOneLowNActive", "SOneLowNActive", "f0"),
        ("PthreeSOneHighROne", "SOneHighROne", "f4"), ("PthreeSOneHighRTwo", "SOneHighRTwo", "f4"),
        ("PthreeSOneHighShareTwo", "SOneHighShareTwo", "f4"), ("PthreeSOneHighShareThree", "SOneHighShareThree", "f4"),
        ("PthreeSTwoLowRTwo", "STwoLowRTwo", "f4"), ("PthreeSTwoLowRThree", "STwoLowRThree", "f4"),
        ("PthreeSTwoLowOnTwo", "STwoLowOnTwo", "f0"), ("PthreeSTwoLowShareOne", "STwoLowShareOne", "f4"),
        ("PthreeSTwoLowPopCost", "STwoLowPopCost", "f4"),
        ("PthreeSTwoHighRTwo", "STwoHighRTwo", "f4"), ("PthreeSTwoHighRThree", "STwoHighRThree", "f4"),
        ("PthreeSTwoHighOnThree", "STwoHighOnThree", "f0"), ("PthreeSTwoHighNActive", "STwoHighNActive", "f0"),
        ("PthreeSThreeLowRThree", "SThreeLowRThree", "f4"), ("PthreeSThreeLowOnThree", "SThreeLowOnThree", "f0"),
        ("PthreeSThreeHighRThree", "SThreeHighRThree", "f4"), ("PthreeSThreeHighShareTwo", "SThreeHighShareTwo", "f4"),
        ("PthreeSThreeHighShareThree", "SThreeHighShareThree", "f4"),
        ("PthreeLFiftyROne", "LFiftyROne", "f4"), ("PthreeLFiftyRTwo", "LFiftyRTwo", "f4"),
        ("PthreeLFiftyOnThree", "LFiftyOnThree", "f0"), ("PthreeLFiftyPopCost", "LFiftyPopCost", "f4"),
        ("PthreeLTwoHundredROne", "LTwoHundredROne", "f4"), ("PthreeLTwoHundredRTwo", "LTwoHundredRTwo", "f4"),
        ("PthreeLTwoHundredRThree", "LTwoHundredRThree", "f4"), ("PthreeLTwoHundredPopCost", "LTwoHundredPopCost", "f4"),
        ("PthreeLFourHundredRThree", "LFourHundredRThree", "f4"), ("PthreeLFourHundredPopCost", "LFourHundredPopCost", "f4"),
        ("PthreeLOneThousandROne", "LOneThousandROne", "f4"), ("PthreeLOneThousandPopCost", "LOneThousandPopCost", "f4"),
        ("PthreeCexOneRhoTwo", "CexOneRhoTwo", "f2"), ("PthreeCexOneRhoThree", "CexOneRhoThree", "f2"),
        ("PthreeCexOneRZeroTwo", "CexOneRZeroTwo", "f4"), ("PthreeCexOneRThree", "CexOneRThree", "f4"),
        ("PthreeCexOneOnTwo", "CexOneOnTwo", "f0"), ("PthreeCexOneNActive", "CexOneNActive", "f0"),
        ("PthreeCexOnePopCost", "CexOnePopCost", "f4"),
        ("PthreeCexTwoRhoOne", "CexTwoRhoOne", "f2"), ("PthreeCexTwoRhoTwo", "CexTwoRhoTwo", "f2"),
        ("PthreeCexTwoROne", "CexTwoROne", "f4"), ("PthreeCexTwoROneThree", "CexTwoROneThree", "f4"),
        ("PthreeCexTwoOnOne", "CexTwoOnOne", "f0"), ("PthreeCexTwoOnTwo", "CexTwoOnTwo", "f0"),
        ("PthreeCexTwoNActive", "CexTwoNActive", "f0"), ("PthreeCexTwoPopCost", "CexTwoPopCost", "f4"),
        ("PthreeMixAPopCost", "LadMixAPopCost", "f4"), ("PthreeMixBPopCost", "LadMixBPopCost", "f4"),
        ("PthreeMixBNActive", "LadMixBNActive", "f0"),
        # P4
        ("HTot", "HTot", "f0"), ("Mu", "Mu", "f2"), ("Residual", "Residual", "f2"),
        ("Prevented", "Prevented", "f0"), ("PrevShare", "PrevShare", "f4"),
        ("REq", "REq", "f2"), ("RProp", "RProp", "f2"), ("RPrio", "RPrio", "f2"),
        ("RedEq", "RedEq", "f4"), ("GainEq", "GainEq", "f4"), ("RedProp", "RedProp", "f4"),
        ("RedPrio", "RedPrio", "f4"), ("Leader", "Leader", "f0"),
        ("RatioLeadMin", "RatioLeadMin", "f4"), ("ELeadMin", "ELeadMin", "f4"),
        ("NActiveFour", "NActiveFour", "f0"), ("NCappedFour", "NCappedFour", "f0"),
        ("CapSum", "CapSum", "f1"), ("MuNoCap", "MuNoCap", "f2"), ("ResNoCap", "ResNoCap", "f2"),
        ("HOne", "HOne", "f0"), ("HTwo", "HTwo", "f0"), ("HThree", "HThree", "f0"),
        ("HFour", "HFour", "f0"), ("HFive", "HFive", "f0"),
        ("XOne", "XOne", "f0"), ("XTwo", "XTwo", "f0"), ("XThree", "XThree", "f0"),
        ("XFour", "XFour", "f0"), ("XFive", "XFive", "f0"),
        ("EpsOne", "EpsOne", "f4"), ("EpsTwo", "EpsTwo", "f4"), ("EpsThree", "EpsThree", "f4"),
        ("EpsFour", "EpsFour", "f4"), ("EpsFive", "EpsFive", "f4"),
        ("ResIOne", "ResIOne", "f2"), ("ResITwo", "ResITwo", "f2"), ("ResIThree", "ResIThree", "f2"),
        ("ResIFour", "ResIFour", "f2"), ("ResIFive", "ResIFive", "f2"),
        ("CapFive", "CapFive", "f1"),
        ("PfourBFiveNActive", "BFiveNActive", "f0"), ("PfourBFiveMu", "BFiveMu", "f2"),
        ("PfourBFiveResidual", "BFiveResidual", "f2"), ("PfourBFivePrevShare", "BFivePrevShare", "f4"),
        ("PfourBFiveRedEq", "BFiveRedEq", "f4"),
        ("PfourBTenNActive", "BTenNActive", "f0"), ("PfourBTenMu", "BTenMu", "f2"),
        ("PfourBTenResidual", "BTenResidual", "f2"), ("PfourBTenPrevShare", "BTenPrevShare", "f4"),
        ("PfourBThirtyNActive", "BThirtyNActive", "f0"), ("PfourBThirtyNCapped", "BThirtyNCapped", "f0"),
        ("PfourBThirtyResidual", "BThirtyResidual", "f2"), ("PfourBThirtyPrevShare", "BThirtyPrevShare", "f4"),
        ("PfourBThirtyRedEq", "BThirtyRedEq", "f4"),
        ("PfourNoCapMu", "NoCapMu", "f2"), ("PfourNoCapResidual", "NoCapResidual", "f2"),
        ("PfourGamLowMu", "GamLowMu", "f2"), ("PfourGamLowResidual", "GamLowResidual", "f2"),
        ("PfourGamHighMu", "GamHighMu", "f2"), ("PfourGamHighResidual", "GamHighResidual", "f2"),
        ("PfourLTwoHundredResidual", "LTwoHundredResidual", "f2"),
        ("PfourLFiveThousandResidual", "LFiveThousandResidual", "f2"),
        ("PfourVOneEpsFive", "VOneEpsFive", "f4"), ("PfourVOneLeader", "VOneLeader", "f0"),
        ("PfourVOneRatioLeadMin", "VOneRatioLeadMin", "f4"),
        ("PfourHighRiskRedEq", "HighRiskRedEq", "f4"), ("PfourHighRiskResidual", "HighRiskResidual", "f2"),
        ("PfourLowRiskRedEq", "LowRiskRedEq", "f4"),
        ("PfourBigNResidual", "BigNResidual", "f2"), ("PfourBigNPrevShare", "BigNPrevShare", "f4"),
        ("PfourFlatNLeader", "FlatNLeader", "f0"), ("PfourFlatNRedEq", "FlatNRedEq", "f4"),
        ("PfourFlatNPrevShare", "FlatNPrevShare", "f4"),
        ("PfourCapFiveTwoNActive", "CapFiveTwoNActive", "f0"), ("PfourCapFiveTwoNCapped", "CapFiveTwoNCapped", "f0"),
        ("PfourCapFiveTwoRedEq", "CapFiveTwoRedEq", "f4"), ("PfourCapFiveTwoResidual", "CapFiveTwoResidual", "f2"),
        ("PfourCapFiveTwoPrevShare", "CapFiveTwoPrevShare", "f4"), ("PfourCapFiveTwoEpsFive", "CapFiveTwoEpsFive", "f4"),
        ("PfourMixAResidual", "MixAResidual", "f2"), ("PfourMixAPrevShare", "MixAPrevShare", "f4"),
        ("PfourMixARedEq", "MixARedEq", "f4"), ("PfourMixANActive", "MixANActive", "f0"),
        ("PfourMixBNActive", "MixBNActive", "f0"), ("PfourMixBLeader", "MixBLeader", "f0"),
        ("PfourMixBRatioLeadMin", "MixBRatioLeadMin", "f4"), ("PfourMixBRedEq", "MixBRedEq", "f4"),
        ("PfourMixBResidual", "MixBResidual", "f2"),
        # P5
        ("DeltaFive", "DeltaFive", "f2"), ("DMax", "DMax", "f4"), ("CostPolicy", "CostPolicy", "f2"),
        ("BenefitSingle", "BenefitSingle", "f2"), ("FStar", "FStar", "f4"), ("JMin", "JMin", "f2"),
        ("DSw", "DSw", "f4"), ("QStar", "QStar", "f4"), ("HMin", "HMin", "f2"),
        ("JEffort", "JEffort", "f2"), ("HCol", "HCol", "f4"), ("DMaxBel", "DMaxBel", "f4"),
        ("BiasWidth", "BiasWidth", "f4"), ("OverTheta", "OverTheta", "f2"),
        ("OverCost", "OverCost", "f2"), ("OverBenefit", "OverBenefit", "f2"),
        ("OverLoss", "OverLoss", "f2"), ("LossNoAudit", "LossNoAudit", "f0"),
        ("Ytwo", "Ytwo", "f4"), ("QStarCol", "QStarCol", "f4"),
        ("DeltaSwRatio", "DeltaSwRatio", "f2"), ("EllCrit", "EllCrit", "f1"), ("FCost", "FCost", "f2"),
        ("PfivePTwoDMax", "PTwoDMax", "f4"), ("PfivePTwoWorth", "PTwoWorth", "f0"),
        ("PfivePTwoJMin", "PTwoJMin", "f2"), ("PfivePTwoWorthFreq", "PTwoWorthFreq", "f0"),
        ("PfivePFourDMax", "PFourDMax", "f4"), ("PfivePFourWorth", "PFourWorth", "f0"),
        ("PfivePFifteenDMax", "PFifteenDMax", "f4"), ("PfivePFifteenCost", "PFifteenCost", "f2"),
        ("PfiveLHundredDMax", "LHundredDMax", "f4"), ("PfiveLHundredWorth", "LHundredWorth", "f0"),
        ("PfiveLFourHundredDMax", "LFourHundredDMax", "f4"),
        ("PfiveWThirtyDMax", "WThirtyDMax", "f4"), ("PfiveWThirtyCost", "WThirtyCost", "f2"),
        ("PfiveWOneTwentyDMax", "WOneTwentyDMax", "f4"), ("PfiveWOneTwentyWorth", "WOneTwentyWorth", "f0"),
        ("PfiveKOneDMax", "KOneDMax", "f4"), ("PfiveKTenDMax", "KTenDMax", "f4"),
        ("PfiveKTenWorth", "KTenWorth", "f0"),
        ("PfiveEllFiveDSw", "EllFiveDSw", "f4"), ("PfiveEllEightyDSw", "EllEightyDSw", "f4"),
        ("PfiveEllEightyWorthFreq", "EllEightyWorthFreq", "f0"),
        ("PfiveDeltaFivePctWorth", "DeltaFivePctWorth", "f0"), ("PfiveDeltaFivePctCost", "DeltaFivePctCost", "f2"),
        ("PfiveDeltaFivePctFStar", "DeltaFivePctFStar", "f4"), ("PfiveDeltaFivePctJMin", "DeltaFivePctJMin", "f2"),
        ("PfiveDeltaTwentyfiveWorth", "DeltaTwentyfiveWorth", "f0"),
        ("PfiveDeltaTwentyfiveWorthFreq", "DeltaTwentyfiveWorthFreq", "f0"),
        ("PfiveDeltaTwentyfiveCostFreq", "DeltaTwentyfiveCostFreq", "f2"),
        ("PfiveDeltaTwentyfiveFStar", "DeltaTwentyfiveFStar", "f4"),
        ("PfiveDeltaFortyfiveWorth", "DeltaFortyfiveWorth", "f0"),
        ("PfiveDeltaFortyfiveWorthFreq", "DeltaFortyfiveWorthFreq", "f0"),
        ("PfiveDeltaFortyfiveCostFreq", "DeltaFortyfiveCostFreq", "f2"),
        ("PfiveDeltaSeventyWorthFreq", "DeltaSeventyWorthFreq", "f0"),
        ("PfiveDeltaSeventyCostFreq", "DeltaSeventyCostFreq", "f2"),
        ("PfiveKapLowQStar", "KapLowQStar", "f4"), ("PfiveKapLowHMin", "KapLowHMin", "f2"),
        ("PfiveKapLowJEffort", "KapLowJEffort", "f2"), ("PfiveKapLowWorthEffort", "KapLowWorthEffort", "f0"),
        ("PfiveKapHighQStar", "KapHighQStar", "f4"), ("PfiveKapHighHMin", "KapHighHMin", "f2"),
        ("PfiveKapHighJEffort", "KapHighJEffort", "f2"),
        ("PfiveHTwoQStar", "HTwoQStar", "f4"), ("PfiveHTwoHMin", "HTwoHMin", "f2"),
        ("PfiveHTwoJEffort", "HTwoJEffort", "f2"),
        ("PfiveHEightQStar", "HEightQStar", "f4"), ("PfiveHEightHMin", "HEightHMin", "f2"),
        ("PfiveHEightJEffort", "HEightJEffort", "f2"),
        ("PfiveHNineQStar", "HNineQStar", "f4"), ("PfiveHNineJEffort", "HNineJEffort", "f2"),
        ("PfiveHNineWorthEffort", "HNineWorthEffort", "f0"),
        ("PfiveHTwelveWorthEffort", "HTwelveWorthEffort", "f0"), ("PfiveHTwelveJEffort", "HTwelveJEffort", "f2"),
        ("PfiveRhoLowDMaxBel", "RhoLowDMaxBel", "f4"), ("PfiveRhoLowBiasWidth", "RhoLowBiasWidth", "f4"),
        ("PfiveRhoHighDMaxBel", "RhoHighDMaxBel", "f4"), ("PfiveRhoHighBiasWidth", "RhoHighBiasWidth", "f4"),
        ("PfiveOverclaimOverLoss", "OverclaimOverLoss", "f2"), ("PfiveOverclaimOverTheta", "OverclaimOverTheta", "f2"),
        ("PfiveOverclaimOverCost", "OverclaimOverCost", "f2"), ("PfiveOverclaimOverBenefit", "OverclaimOverBenefit", "f2"),
    ]
    for nm, key, fmt in specs:
        M(nm, key, fmt)

    lines = ["% Generated by src/build_tables.py — do not edit by hand."]
    for name in sorted(_macros):
        lines.append("\\newcommand{\\%s}{%s}" % (name, _macros[name]))
    with open(MACROS, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    with open(CLAIMS, "w", encoding="utf-8") as fh:
        json.dump(_claims, fh, indent=1, ensure_ascii=False)


def _tag2cid(tag: str) -> str:
    mapping = {
        "BFive": "p4_B5", "BTen": "p4_B10", "BThirty": "p4_B30", "NoCap": "p4_nocap",
        "GamLow": "p4_gam02", "GamHigh": "p4_gam10", "L200": "p4_L200", "L5000": "p4_L5000",
        "VOne": "p4_vone", "HighRisk": "p4_highrisk", "LowRisk": "p4_lowrisk",
        "BigN": "p4_bign", "FlatN": "p4_flatn", "CapFiveTwo": "p4_cap5_2",
        "MixA": "p4_mixA", "MixB": "p4_mixB",
    }
    return mapping[tag]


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


def main() -> None:
    res = json.loads(open(RESULTS, encoding="utf-8").read())
    verif = json.loads(open(VERIF, encoding="utf-8").read())
    bib = json.loads(open(BIBV, encoding="utf-8").read()) if os.path.exists(BIBV) else {}
    os.makedirs(TABDIR, exist_ok=True)
    for name, fn in (("tab_params", tab_params), ("tab_key_thresholds", tab_key_thresholds),
                     ("tab_p1_compose", tab_p1), ("tab_p2_equity", tab_p2),
                     ("tab_p3_ladder", tab_p3), ("tab_p4_waterfill", tab_p4),
                     ("tab_p5_audit", tab_p5), ("tab_sim_summary", tab_sim_summary),
                     ("tab_verify", tab_verify)):
        with open(os.path.join(TABDIR, name + ".tex"), "w", encoding="utf-8") as fh:
            fh.write(fn(res, verif, bib))
    build_macros(res, verif, bib)
    lines = ["% Generated by src/build_tables.py — do not edit by hand."]
    for name in sorted(_macros):
        lines.append("\\newcommand{\\%s}{%s}" % (name, _macros[name]))
    with open(MACROS, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    with open(CLAIMS, "w", encoding="utf-8") as fh:
        json.dump(_claims, fh, indent=1, ensure_ascii=False)
    print("wrote %d macros and %d tables" % (len(_macros), N_TABLES))


if __name__ == "__main__":
    main()

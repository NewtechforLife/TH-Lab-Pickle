"""Generate paper/macros.tex, paper/tables/*.tex and results/macro_claims.json from
results/race_results.json, results/theory_verification.json and
results/bib_verification.json (Study 24).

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

RESULTS = os.path.join(ROOT, "results", "race_results.json")
VERIF = os.path.join(ROOT, "results", "theory_verification.json")
BIBV = os.path.join(ROOT, "results", "bib_verification.json")
CLAIMS = os.path.join(ROOT, "results", "macro_claims.json")
PAPER = os.path.join(ROOT, "paper")
TABDIR = os.path.join(PAPER, "tables")
MACROS = os.path.join(PAPER, "macros.tex")

P = th.P
FIG_NAMES = ["fig1_race.png", "fig2_repeat.png", "fig3_instruments.png",
             "fig4_kkt_wash.png"]
N_TABLES = 10
# zero tolerance for sign flags and printed values of quantities that are exactly zero
# on a boundary (audit m-6: delta = delta* gives a theoretical surplus of zero)
BOUNDARY_TOL = 1e-12

_macros: Dict[str, str] = {}
_claims: List[List[str]] = []
_stash: Dict[str, float] = {}


def fmt_val(v, fmt: str) -> str:
    if v is None:
        return "--"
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
    _stash[name] = value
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


# ---------------------------------------------------------------------------
# derived quantities
# ---------------------------------------------------------------------------
def _maxdev(res: Dict, group: str, pairs: List[tuple], absval: bool = True) -> float:
    """Largest |measured mean - theory| over (meas_field, theory_field) pairs."""
    vals = []
    for c in res["conditions"].values():
        if c["group"] != group:
            continue
        for mf, tf in pairs:
            m = float(c["meas"][mf]["mean"])
            if tf == "p_i":
                t = c["theory"]["p"][int(mf.split("_")[1])]
            elif tf == "harm_N":
                t = c["theory"]["harm_N"][int(mf.split("_")[1])]
            elif tf == "acc_N":
                t = c["theory"]["acc_N"][int(mf.split("_")[1])]
            else:
                t = c["theory"][tf]
            if t is None:
                continue
            d = abs(m - float(t))
            vals.append(d)
    return max(vals) if vals else 0.0


def _cond(res: Dict, cid: str) -> Dict:
    return res["conditions"][cid]


def derived(res: Dict, verif: Dict, bib: Dict) -> Dict:
    d: Dict = {}
    conds = res["conditions"]
    groups = [c["group"] for c in conds.values()]

    # ---- P1 baseline ----
    H1 = th.p1_H(P.D, P.q0)
    d["Hone"] = H1
    d["Bone"] = th.p1_B(P.beta, P.D, P.q0)
    d["Astar"] = th.p1_audit_star(P.k, P.beta, P.D, P.q0, P.R)
    d["Aopt"] = th.p1_audit_soc(P.k, P.D, P.q0)
    d["Gap"] = th.p1_gap(P.k, P.beta, P.D, P.q0, P.R)
    d["Wloss"] = th.p1_welfare_loss(P.k, P.beta, P.D, P.q0, P.R)
    d["Rcol"] = th.p1_collapse_R(P.beta, P.D, P.q0)
    d["Hcol"] = th.p1_collapse_H(P.k, P.beta, P.R)
    d["AstarFull"] = th.p1_audit_star(P.k, 1.0, P.D, P.q0, P.R)
    d["GapFull"] = p1_gap_full = th.p1_audit_soc(P.k, P.D, P.q0) - d["AstarFull"]
    d["Devgain"] = _cond(res, "p1_base")["theory"]["dev_gain"]
    # Audit M-1/m-10: also evaluate the symmetric downward deviation a - 0.1, so the
    # manuscript can show both one-sided deviation gains instead of asserting that the
    # best deviation is downward without printing its value.
    _a0 = d["Astar"]
    _p0 = th.p1_payoff(_a0, _a0, P.k, P.beta, P.D, P.q0, P.R)
    d["DevgainDown"] = (th.p1_payoff(min(0.99, _a0 - 0.1), _a0, P.k, P.beta, P.D, P.q0, P.R)
                        - _p0)
    d["AstarRfive"] = _cond(res, "p1_R5")["theory"]["a_star"]
    d["AstarRtwenty"] = _cond(res, "p1_R20")["theory"]["a_star"]
    d["AstarRforty"] = _cond(res, "p1_R40")["theory"]["a_star"]
    d["AstarRfiftyeight"] = _cond(res, "p1_R58")["theory"]["a_star"]
    d["AstarRsixty"] = _cond(res, "p1_R60")["theory"]["a_star"]
    d["AstarKthirtytwo"] = _cond(res, "p1_k32")["theory"]["a_star"]
    d["AstarKhundred"] = _cond(res, "p1_k100")["theory"]["a_star"]
    d["AstarBetatwenty"] = _cond(res, "p1_beta02")["theory"]["a_star"]
    d["AstarBetaten"] = _cond(res, "p1_beta01")["theory"]["a_star"]
    d["AstarBetaninety"] = _cond(res, "p1_beta09")["theory"]["a_star"]
    d["AstarDtf"] = _cond(res, "p1_D2400")["theory"]["a_star"]
    d["AstarDthirtysix"] = _cond(res, "p1_D3600")["theory"]["a_star"]
    d["AstarDfortyfive"] = _cond(res, "p1_D4500")["theory"]["a_star"]
    d["AstarMixa"] = _cond(res, "p1_mixA")["theory"]["a_star"]
    d["AstarMixb"] = _cond(res, "p1_mixB")["theory"]["a_star"]
    d["AstarMixc"] = _cond(res, "p1_mixC")["theory"]["a_star"]
    d["OptDfortyfive"] = _cond(res, "p1_D4500")["theory"]["a_opt"]
    d["GapDfortyfive"] = _cond(res, "p1_D4500")["theory"]["gap"]

    # ---- P2 baseline ----
    d["Deltastar"] = th.p2_delta_star(P.c2, P.p2, P.L2, P.F2)
    d["Surbase"] = th.p2_surplus(P.delta, P.c2, P.p2, P.L2, P.F2)
    d["Pmin"] = th.p2_p_min(P.c2, P.L2, P.F2, P.delta)
    d["Fmin"] = th.p2_F_min(P.c2, P.p2, P.L2, P.delta)
    d["Lmin"] = th.p2_L_min(P.c2, P.p2, P.F2, P.delta)
    d["Cmax"] = th.p2_c_max(P.p2, P.L2, P.F2, P.delta)
    d["Devgaingtwo"] = th.p2_dev_gain(P.c2, P.p2, P.L2)
    d["Coopgain"] = th.p2_coop_gain(P.c2, P.p2, P.L2, P.F2)
    d["SurDeltaSix"] = _cond(res, "p2_delta06")["theory"]["surplus"]
    d["SurDeltaNine"] = _cond(res, "p2_delta09")["theory"]["surplus"]
    d["DeltastarCfour"] = _cond(res, "p2_c4")["theory"]["delta_star"]
    d["DeltastarCseven"] = _cond(res, "p2_c7")["theory"]["delta_star"]
    d["DeltastarPzeroonefive"] = _cond(res, "p2_p015")["theory"]["delta_star"]
    d["DeltastarPzerothreefive"] = _cond(res, "p2_p035")["theory"]["delta_star"]
    d["DeltastarLfive"] = _cond(res, "p2_L5")["theory"]["delta_star"]
    d["DeltastarLfifteen"] = _cond(res, "p2_L15")["theory"]["delta_star"]
    d["DeltastarFfifteen"] = _cond(res, "p2_F15")["theory"]["delta_star"]
    d["DeltastarFthirty"] = _cond(res, "p2_F30")["theory"]["delta_star"]
    d["DeltastarCsevenfive"] = _cond(res, "p2_c75")["theory"]["delta_star"]
    d["DeltastarNodisc"] = _cond(res, "p2_nodisc")["theory"]["delta_star"]
    d["DeltastarAuto"] = _cond(res, "p2_c2")["theory"]["delta_star"]
    d["PminPzerothreefive"] = _cond(res, "p2_p035")["theory"]["p_min"]

    # ---- P3 baseline ----
    d["Jopt"] = th.p3_J_opt(P.H3, P.k3)
    c3 = th.p3_costs(P.H3, P.k3, P.beta3, P.mbar, P.A_M, P.c_s, P.A_S, P.lam, P.A_I,
                     P.c_T, P.A_T)
    d["JN"] = c3["N"]
    d["JM"] = c3["M"]
    d["JS"] = c3["S"]
    d["JI"] = c3["I"]
    d["JT"] = c3["T"]
    d["DN"] = th.p3_dist_none(P.H3, P.k3, P.beta3)
    d["DM"] = th.p3_dist_mandate(P.H3, P.k3, P.mbar)
    d["DS"] = th.p3_dist_sanction(P.H3, P.k3, P.beta3, P.c_s)
    d["DI"] = th.p3_dist_insurance(P.H3, P.k3, P.lam)
    d["DT"] = th.p3_dist_public_audit(P.H3, P.k3, P.beta3, P.c_T)
    d["HNS"] = th.p3_H_NS(P.k3, P.beta3, P.c_s, P.A_S)
    d["HST"] = th.p3_H_ST(P.k3, P.beta3, P.c_s, P.c_T, P.A_S, P.A_T)
    d["HTM"] = th.p3_H_TM(P.k3, P.beta3, P.c_T, P.A_M, P.A_T)
    d["HMI"] = th.p3_H_MI(P.k3, P.mbar, P.lam, P.A_M, P.A_I)
    d["AuditOpt"] = th.p3_a_opt(P.H3, P.k3)
    d["AuditN"] = th.p3_a_none(P.H3, P.k3, P.beta3)
    d["AuditM"] = th.p3_a_mandate(P.H3, P.k3, P.beta3, P.mbar)
    d["AuditS"] = th.p3_a_sanction(P.H3, P.k3, P.beta3, P.c_s)
    d["AuditI"] = th.p3_a_insurance(P.H3, P.k3, P.lam)
    d["AuditT"] = th.p3_a_public_audit(P.H3, P.k3, P.beta3, P.c_T)
    d["JTHirtyfive"] = _cond(res, "p3_H35")["theory"]["cost_T"]
    d["JSHirtyfive"] = _cond(res, "p3_H35")["theory"]["cost_S"]
    d["JMHfifty"] = _cond(res, "p3_H50")["theory"]["cost_M"]
    d["JIHightyTwo"] = _cond(res, "p3_H82")["theory"]["cost_I"]
    d["JMHightyTwo"] = _cond(res, "p3_H82")["theory"]["cost_M"]
    d["JMHEightySix"] = _cond(res, "p3_H86")["theory"]["cost_M"]
    d["JNHEight"] = _cond(res, "p3_H8")["theory"]["cost_N"]
    d["JSHEight"] = _cond(res, "p3_H8")["theory"]["cost_S"]
    d["JSHtwelve"] = _cond(res, "p3_H12")["theory"]["cost_S"]
    d["JNHtwelve"] = _cond(res, "p3_H12")["theory"]["cost_N"]

    # ---- P4(a) baseline ----
    sh, kf = P.shares, P.kfleet
    d["AudNLead"] = th.p4_audit_N(sh[0], kf[0], P.beta4, P.D4, P.q04)
    d["AudOLd"] = th.p4_audit_opt(sh[0], kf[0], P.D4, P.q04)
    d["GapLead"] = th.p4_gap(sh[0], kf[0], P.beta4, P.D4, P.q04)
    d["AudNLast"] = th.p4_audit_N(sh[4], kf[4], P.beta4, P.D4, P.q04)
    d["AudOLast"] = th.p4_audit_opt(sh[4], kf[4], P.D4, P.q04)
    d["GapLast"] = th.p4_gap(sh[4], kf[4], P.beta4, P.D4, P.q04)
    d["RatioLead"] = th.p4_ratio(0, 4, sh, kf, P.beta4, P.D4, P.q04)
    d["TotalGap"] = th.p4_total_gap(sh, kf, P.beta4, P.D4, P.q04)
    d["HarmN"] = sum(th.p4_harm(P.D4, P.q04, s) * (1.0 - th.p4_audit_N(s, k, P.beta4,
                                                                      P.D4, P.q04))
                    for s, k in zip(sh, kf))
    d["HarmOpt"] = sum(th.p4_harm(P.D4, P.q04, s) * (1.0 - th.p4_audit_opt(s, k, P.D4,
                                                                          P.q04))
                      for s, k in zip(sh, kf))
    d["GapEqual"] = _cond(res, "p4a_equal")["theory"]["leader_gap"]
    d["RatioLeader"] = _cond(res, "p4a_leader60")["theory"]["ratio_leader_last"]
    d["TotalGapHeavy"] = _cond(res, "p4a_heavytail")["theory"]["total_gap"]

    # ---- P4(b) baseline ----
    H0 = [th.p4_harm(P.D4, P.q04, s) for s in sh]
    xs0 = [th.p4b_x(h, k, P.S4, P.gamma) for h, k in zip(H0, kf)]
    mu0 = th.p4b_mu(xs0, P.gamma, P.B4)
    d["Mu"] = mu0
    d["MuClosed"] = th.p4b_mu_closed(xs0, P.gamma, P.B4)
    d["Psi"] = mu0 / (P.gamma * P.S4)
    d["Nactive"] = len(th.p4b_active(xs0, mu0))
    po = [th.p4b_p(x, mu0) for x in xs0]
    d["HoneFour"] = th.p4_harm(P.D4, P.q04, P.shares[0])
    d["POne"] = po[0]
    d["PTwo"] = po[1]
    d["PThree"] = po[2]
    d["PFour"] = po[3]
    d["PFive"] = po[4]
    d["EOne"] = th.p4b_effort(xs0[0], mu0, P.gamma)
    d["ETwo"] = th.p4b_effort(xs0[1], mu0, P.gamma)
    d["EThree"] = th.p4b_effort(xs0[2], mu0, P.gamma)
    d["EFour"] = th.p4b_effort(xs0[3], mu0, P.gamma)
    d["EFive"] = th.p4b_effort(xs0[4], mu0, P.gamma)
    d["Prevented"] = th.p4b_prevented(xs0, mu0, P.gamma, H0, kf, P.S4)
    d["XOne"] = xs0[0]
    d["XFive"] = xs0[4]
    d["MuBone"] = th.p4b_mu(xs0, P.gamma, 1.0)
    d["NactiveBone"] = len(th.p4b_active(xs0, th.p4b_mu(xs0, P.gamma, 1.0)))
    d["MuBfive"] = th.p4b_mu(xs0, P.gamma, 5.0)
    d["NactiveBfive"] = len(th.p4b_active(xs0, th.p4b_mu(xs0, P.gamma, 5.0)))

    # ---- P5 baseline ----
    d["Gfive"] = th.p5_G(P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL)
    d["Tfive"] = th.p5_T(P.theta, P.S5, d["Gfive"], P.alpha, P.F5)
    d["DeltaDFive"] = th.p5_DeltaD(P.D5, P.qH, P.qL)
    d["Qstar"] = th.p5_qstar(P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL, P.theta, P.alpha,
                             P.S5, P.F5)
    d["Xstar"] = th.p5_xstar(P.theta, P.D5, P.qH, P.qL, P.A5, P.alpha, P.CF)
    d["CostC"] = th.p5_cost_comply(d["Qstar"], P.c5, P.beta5, P.D5, P.qH, P.alpha, P.F5)
    d["CostW"] = th.p5_cost_wash(d["Qstar"], P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL,
                                 P.theta, P.S5)
    d["Jmix"] = th.p5_J_mixed(d["Qstar"], d["Xstar"], P.A5, P.D5, P.qH, P.qL,
                              P.theta, P.alpha, P.CF)
    d["Enfmargin"] = th.p5_enforce_margin(P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL,
                                          P.theta, P.alpha, P.S5, P.F5, P.A5, P.CF)
    d["QstarTheta"] = _cond(res, "p5_theta05")["theory"]["q_star"]
    d["QstarThetaNine"] = _cond(res, "p5_theta09")["theory"]["q_star"]
    d["XstarTheta"] = _cond(res, "p5_theta05")["theory"]["x_star"]
    d["XstarThetaNine"] = _cond(res, "p5_theta09")["theory"]["x_star"]
    # Audit M-1: the alpha = 0.2 example must read the condition p5_alpha02 (not p5_c40).
    d["QstarAlphaZeroTwo"] = _cond(res, "p5_alpha02")["theory"]["q_star"]
    d["XstarAlphaZeroTwo"] = _cond(res, "p5_alpha02")["theory"]["x_star"]
    d["QstarCtwentyeight"] = _cond(res, "p5_c28")["theory"]["q_star"]
    d["QstarQLfour"] = _cond(res, "p5_qL04")["theory"]["q_star"]
    d["XstarQLfour"] = _cond(res, "p5_qL04")["theory"]["x_star"]
    d["QstarBetaTw"] = _cond(res, "p5_beta02")["theory"]["q_star"]
    d["XstarAtwenty"] = _cond(res, "p5_A20")["theory"]["x_star"]
    d["XstarAfive"] = _cond(res, "p5_A5")["theory"]["x_star"]
    d["QstarFforty"] = _cond(res, "p5_F40")["theory"]["q_star"]
    d["QstarSsixty"] = _cond(res, "p5_S60")["theory"]["q_star"]
    d["XstarMixb"] = _cond(res, "p5_mixB")["theory"]["x_star"]
    d["QstarMixb"] = _cond(res, "p5_mixB")["theory"]["q_star"]

    # ---- simulation deviations ----
    d["PoneDev"] = max(
        _maxdev(res, "P1", [("share", "share"), ("accident", "accident"),
                            ("accident_dev", "accident_opt"), ("payoff", "payoff"),
                            ("dev_gain", "dev_gain")]), 0.0)
    d["PtwoDev"] = _maxdev(res, "P2", [("surplus", "surplus"), ("v_coop", "v_coop"),
                                       ("v_dev", "v_dev")])
    d["PthreeDev"] = _maxdev(res, "P3", [("cost_" + z, "cost_" + z)
                                         for z in ("N", "M", "S", "I", "T")])
    d["PfourADev"] = _maxdev(res, "P4a", [("harm_%d" % i, "harm_N") for i in range(5)]
                             + [("acc_%d" % i, "acc_N") for i in range(5)])
    d["PfourBDev"] = _maxdev(res, "P4b", [("p_%d" % i, "p_i") for i in range(5)])
    d["PfiveDev"] = _maxdev(res, "P5", [("x", "x_star"), ("q", "q_star"),
                                        ("cost_comply", "cost_comply"),
                                        ("cost_wash", "cost_wash"),
                                        ("audit_net", "audit_net_theory"),
                                        ("J", "J_mixed")])

    # ---- counts, constants, hashes ----
    d["NCond"] = len(conds)
    d["NSeeds"] = res["meta"]["n_seeds"]
    k = res["meta"]["constants"]
    d["Bboot"] = "{:,}".format(k["B_BOOT"])
    d["Mcontest"] = "{:,}".format(k["M_CONTEST"])
    d["MfirmA"] = "{:,}".format(k["M_FIRM_A"])
    d["Minspect"] = "{:,}".format(k["M_INSPECT"])
    d["Mpath"] = "{:,}".format(k["M_PATH"])
    d["Mitem"] = "{:,}".format(k["M_ITEM"])
    d["MfirmB"] = "{:,}".format(k["M_FIRM_B"])
    for key, grp in (("NcondPone", "P1"), ("NcondPtwo", "P2"), ("NcondPthree", "P3"),
                     ("NcondPfourA", "P4a"), ("NcondPfourB", "P4b"), ("NcondPfive", "P5")):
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


# ---------------------------------------------------------------------------
# macro table
# ---------------------------------------------------------------------------
def build_macros(res: Dict, verif: Dict, bib: Dict) -> None:
    _macros.clear()
    _claims.clear()
    d = derived(res, verif, bib)
    # ---- parameters ----
    add("RsK", P.k, "f0", "param:k")
    add("RsBeta", P.beta, "f2", "param:beta")
    add("RsD", P.D, "f0", "param:D")
    add("RsQz", P.q0, "f2", "param:q0")
    add("RsR", P.R, "f0", "param:R")
    add("RsV", P.V, "f0", "param:V")
    add("RsC", P.c2, "f1", "param:c2")
    add("RsP", P.p2, "f2", "param:p2")
    add("RsL", P.L2, "f0", "param:L2")
    add("RsF", P.F2, "f0", "param:F2")
    add("RsDelta", P.delta, "f1", "param:delta")
    add("RsHthree", P.H3, "f0", "param:H3")
    add("RsKthree", P.k3, "f0", "param:k3")
    add("RsBetathree", P.beta3, "f1", "param:beta3")
    add("RsMbar", P.mbar, "f1", "param:mbar")
    add("RsAM", P.A_M, "f1", "param:A_M")
    add("RsCs", P.c_s, "f0", "param:c_s")
    add("RsAS", P.A_S, "f1", "param:A_S")
    add("RsLam", P.lam, "f2", "param:lam")
    add("RsAI", P.A_I, "f1", "param:A_I")
    add("RsCT", P.c_T, "f0", "param:c_T")
    add("RsAT", P.A_T, "f1", "param:A_T")
    add("RsShone", P.shares[0], "f2", "param:shares.0")
    add("RsShtwo", P.shares[1], "f2", "param:shares.1")
    add("RsShthree", P.shares[2], "f2", "param:shares.2")
    add("RsShfour", P.shares[3], "f2", "param:shares.3")
    add("RsShfive", P.shares[4], "f2", "param:shares.4")
    add("RsKfone", P.kfleet[0], "f0", "param:kfleet.0")
    add("RsKftwo", P.kfleet[1], "f0", "param:kfleet.1")
    add("RsBetafour", P.beta4, "f1", "param:beta4")
    add("RsDfour", P.D4, "f0", "param:D4")
    add("RsQzf", P.q04, "f2", "param:q04")
    add("RsSfour", P.S4, "f0", "param:S4")
    add("RsGamma", P.gamma, "f1", "param:gamma")
    add("RsBfour", P.B4, "f1", "param:B4")
    add("RsCfive", P.c5, "f0", "param:c5")
    add("RsCw", P.cw, "f0", "param:cw")
    add("RsBetafive", P.beta5, "f1", "param:beta5")
    add("RsDfive", P.D5, "f0", "param:D5")
    add("RsQH", P.qH, "f2", "param:qH")
    add("RsQL", P.qL, "f2", "param:qL")
    add("RsTheta", P.theta, "f1", "param:theta")
    add("RsAlpha", P.alpha, "f2", "param:alpha")
    add("RsSfive", P.S5, "f0", "param:S5")
    add("RsFfive", P.F5, "f0", "param:F5")
    add("RsAfive", P.A5, "f0", "param:A5")
    add("RsCF", P.CF, "f0", "param:CF")
    # ---- P1 ----
    add("RsHone", d["Hone"], "f0", "derived:Hone")
    add("RsBone", d["Bone"], "f1", "derived:Bone")
    add("RsAstar", d["Astar"], "f4", "derived:Astar")
    add("RsAopt", d["Aopt"], "f2", "derived:Aopt")
    add("RsGap", d["Gap"], "f4", "derived:Gap")
    add("RsWloss", d["Wloss"], "f2", "derived:Wloss")
    add("RsRcol", d["Rcol"], "f0", "derived:Rcol")
    add("RsHcol", d["Hcol"], "f0", "derived:Hcol")
    add("RsAstarFull", d["AstarFull"], "f4", "derived:AstarFull")
    add("RsGapFull", d["GapFull"], "f4", "derived:GapFull")
    add("RsDevgain", d["Devgain"], "f3", "derived:Devgain")
    add("RsDevgainDown", d["DevgainDown"], "f3", "derived:DevgainDown")
    add("RsAstarRfive", d["AstarRfive"], "f4", "derived:AstarRfive")
    add("RsAstarRtwenty", d["AstarRtwenty"], "f4", "derived:AstarRtwenty")
    add("RsAstarRforty", d["AstarRforty"], "f4", "derived:AstarRforty")
    add("RsAstarRfiftyeight", d["AstarRfiftyeight"], "f4", "derived:AstarRfiftyeight")
    add("RsAstarRsixty", d["AstarRsixty"], "f4", "derived:AstarRsixty")
    add("RsAstarKthirtytwo", d["AstarKthirtytwo"], "f4", "derived:AstarKthirtytwo")
    add("RsAstarKhundred", d["AstarKhundred"], "f4", "derived:AstarKhundred")
    add("RsAstarBetatwenty", d["AstarBetatwenty"], "f4", "derived:AstarBetatwenty")
    add("RsAstarBetaten", d["AstarBetaten"], "f4", "derived:AstarBetaten")
    add("RsAstarBetaninety", d["AstarBetaninety"], "f4", "derived:AstarBetaninety")
    add("RsAstarDtf", d["AstarDtf"], "f4", "derived:AstarDtf")
    add("RsAstarDthirtysix", d["AstarDthirtysix"], "f4", "derived:AstarDthirtysix")
    add("RsAstarDfortyfive", d["AstarDfortyfive"], "f4", "derived:AstarDfortyfive")
    add("RsAstarMixa", d["AstarMixa"], "f4", "derived:AstarMixa")
    add("RsAstarMixb", d["AstarMixb"], "f4", "derived:AstarMixb")
    add("RsAstarMixc", d["AstarMixc"], "f4", "derived:AstarMixc")
    add("RsOptDfortyfive", d["OptDfortyfive"], "f2", "derived:OptDfortyfive")
    add("RsGapDfortyfive", d["GapDfortyfive"], "f4", "derived:GapDfortyfive")
    # ---- P2 ----
    add("RsDeltastar", d["Deltastar"], "f4", "derived:Deltastar")
    add("RsSurbase", d["Surbase"], "f2", "derived:Surbase")
    add("RsPmin", d["Pmin"], "f4", "derived:Pmin")
    add("RsFmin", d["Fmin"], "f2", "derived:Fmin")
    add("RsLmin", d["Lmin"], "f2", "derived:Lmin")
    add("RsCmax", d["Cmax"], "f2", "derived:Cmax")
    add("RsDevgaingtwo", d["Devgaingtwo"], "f1", "derived:Devgaingtwo")
    add("RsCoopgain", d["Coopgain"], "f1", "derived:Coopgain")
    add("RsSurDeltaSix", d["SurDeltaSix"], "f3", "derived:SurDeltaSix")
    add("RsSurDeltaNine", d["SurDeltaNine"], "f2", "derived:SurDeltaNine")
    add("RsDeltastarCfour", d["DeltastarCfour"], "f3", "derived:DeltastarCfour")
    add("RsDeltastarCseven", d["DeltastarCseven"], "f3", "derived:DeltastarCseven")
    add("RsDeltastarPzeroonefive", d["DeltastarPzeroonefive"], "f4",
        "derived:DeltastarPzeroonefive")
    add("RsDeltastarPzerothreefive", d["DeltastarPzerothreefive"], "f4",
        "derived:DeltastarPzerothreefive")
    add("RsDeltastarLfive", d["DeltastarLfive"], "f3", "derived:DeltastarLfive")
    add("RsDeltastarLfifteen", d["DeltastarLfifteen"], "f3", "derived:DeltastarLfifteen")
    add("RsDeltastarFfifteen", d["DeltastarFfifteen"], "f4", "derived:DeltastarFfifteen")
    add("RsDeltastarFthirty", d["DeltastarFthirty"], "f4", "derived:DeltastarFthirty")
    add("RsDeltastarCsevenfive", d["DeltastarCsevenfive"], "f4", "derived:DeltastarCsevenfive")
    add("RsDeltastarNodisc", d["DeltastarNodisc"], "f2", "derived:DeltastarNodisc")
    add("RsDeltastarAuto", d["DeltastarAuto"], "f2", "derived:DeltastarAuto")
    add("RsPminPzerothreefive", d["PminPzerothreefive"], "f4", "derived:PminPzerothreefive")
    # ---- P3 ----
    add("RsJopt", d["Jopt"], "f2", "derived:Jopt")
    add("RsJN", d["JN"], "f2", "derived:JN")
    add("RsJM", d["JM"], "f2", "derived:JM")
    add("RsJS", d["JS"], "f2", "derived:JS")
    add("RsJI", d["JI"], "f2", "derived:JI")
    add("RsJT", d["JT"], "f2", "derived:JT")
    add("RsDN", d["DN"], "f2", "derived:DN")
    add("RsDM", d["DM"], "f2", "derived:DM")
    add("RsDS", d["DS"], "f2", "derived:DS")
    add("RsDI", d["DI"], "f2", "derived:DI")
    add("RsDT", d["DT"], "f2", "derived:DT")
    add("RsHNS", d["HNS"], "f2", "derived:HNS")
    add("RsHST", d["HST"], "f2", "derived:HST")
    add("RsHTM", d["HTM"], "f2", "derived:HTM")
    add("RsHMI", d["HMI"], "f2", "derived:HMI")
    add("RsAuditOpt", d["AuditOpt"], "f2", "derived:AuditOpt")
    add("RsAuditN", d["AuditN"], "f2", "derived:AuditN")
    add("RsAuditM", d["AuditM"], "f2", "derived:AuditM")
    add("RsAuditS", d["AuditS"], "f2", "derived:AuditS")
    add("RsAuditI", d["AuditI"], "f2", "derived:AuditI")
    add("RsAuditT", d["AuditT"], "f2", "derived:AuditT")
    add("RsJTHirtyfive", d["JTHirtyfive"], "f2", "derived:JTHirtyfive")
    add("RsJSHirtyfive", d["JSHirtyfive"], "f2", "derived:JSHirtyfive")
    add("RsJMHfifty", d["JMHfifty"], "f2", "derived:JMHfifty")
    add("RsJIHightyTwo", d["JIHightyTwo"], "f2", "derived:JIHightyTwo")
    add("RsJMHightyTwo", d["JMHightyTwo"], "f2", "derived:JMHightyTwo")
    add("RsJMHEightySix", d["JMHEightySix"], "f2", "derived:JMHEightySix")
    add("RsJNHEight", d["JNHEight"], "f2", "derived:JNHEight")
    add("RsJSHEight", d["JSHEight"], "f2", "derived:JSHEight")
    add("RsJSHtwelve", d["JSHtwelve"], "f2", "derived:JSHtwelve")
    add("RsJNHtwelve", d["JNHtwelve"], "f2", "derived:JNHtwelve")
    # ---- P4(a) ----
    add("RsAudNLead", d["AudNLead"], "f4", "derived:AudNLead")
    add("RsAudOLd", d["AudOLd"], "f4", "derived:AudOLd")
    add("RsGapLead", d["GapLead"], "f4", "derived:GapLead")
    add("RsAudNLast", d["AudNLast"], "f4", "derived:AudNLast")
    add("RsAudOLast", d["AudOLast"], "f4", "derived:AudOLast")
    add("RsGapLast", d["GapLast"], "f4", "derived:GapLast")
    add("RsRatioLead", d["RatioLead"], "f2", "derived:RatioLead")
    add("RsTotalGap", d["TotalGap"], "f4", "derived:TotalGap")
    add("RsHarmN", d["HarmN"], "f2", "derived:HarmN")
    add("RsHarmOpt", d["HarmOpt"], "f2", "derived:HarmOpt")
    add("RsGapEqual", d["GapEqual"], "f4", "derived:GapEqual")
    add("RsRatioLeader", d["RatioLeader"], "f2", "derived:RatioLeader")
    add("RsTotalGapHeavy", d["TotalGapHeavy"], "f4", "derived:TotalGapHeavy")
    # ---- P4(b) ----
    add("RsMu", d["Mu"], "f4", "derived:Mu")
    add("RsMuClosed", d["MuClosed"], "f4", "derived:MuClosed")
    add("RsPsi", d["Psi"], "f4", "derived:Psi")
    add("RsNactive", d["Nactive"], "f0", "derived:Nactive")
    add("RsHoneFour", d["HoneFour"], "f0", "derived:HoneFour")
    add("RsPOne", d["POne"], "f4", "derived:POne")
    add("RsPTwo", d["PTwo"], "f4", "derived:PTwo")
    add("RsPThree", d["PThree"], "f4", "derived:PThree")
    add("RsPFour", d["PFour"], "f4", "derived:PFour")
    add("RsPFive", d["PFive"], "f4", "derived:PFive")
    add("RsEOne", d["EOne"], "f4", "derived:EOne")
    add("RsETwo", d["ETwo"], "f4", "derived:ETwo")
    add("RsEThree", d["EThree"], "f4", "derived:EThree")
    add("RsEFour", d["EFour"], "f4", "derived:EFour")
    add("RsEFive", d["EFive"], "f4", "derived:EFive")
    add("RsPrevented", d["Prevented"], "f4", "derived:Prevented")
    add("RsXOne", d["XOne"], "f4", "derived:XOne")
    add("RsXFive", d["XFive"], "f4", "derived:XFive")
    add("RsMuBone", d["MuBone"], "f4", "derived:MuBone")
    add("RsNactiveBone", d["NactiveBone"], "f0", "derived:NactiveBone")
    add("RsMuBfive", d["MuBfive"], "f4", "derived:MuBfive")
    add("RsNactiveBfive", d["NactiveBfive"], "f0", "derived:NactiveBfive")
    # ---- P5 ----
    add("RsGfive", d["Gfive"], "f1", "derived:Gfive")
    add("RsTfive", d["Tfive"], "f2", "derived:Tfive")
    add("RsDeltaDFive", d["DeltaDFive"], "f0", "derived:DeltaDFive")
    add("RsQstar", d["Qstar"], "f4", "derived:Qstar")
    add("RsXstar", d["Xstar"], "f4", "derived:Xstar")
    add("RsCostC", d["CostC"], "f2", "derived:CostC")
    add("RsCostW", d["CostW"], "f2", "derived:CostW")
    add("RsJmix", d["Jmix"], "f2", "derived:Jmix")
    add("RsEnfmargin", d["Enfmargin"], "f2", "derived:Enfmargin")
    add("RsQstarTheta", d["QstarTheta"], "f4", "derived:QstarTheta")
    add("RsQstarThetaNine", d["QstarThetaNine"], "f4", "derived:QstarThetaNine")
    add("RsXstarTheta", d["XstarTheta"], "f4", "derived:XstarTheta")
    add("RsXstarThetaNine", d["XstarThetaNine"], "f4", "derived:XstarThetaNine")
    add("RsQstarAlphaZeroTwo", d["QstarAlphaZeroTwo"], "f4", "derived:QstarAlphaZeroTwo")
    add("RsXstarAlphaZeroTwo", d["XstarAlphaZeroTwo"], "f4", "derived:XstarAlphaZeroTwo")
    add("RsQstarCtwentyeight", d["QstarCtwentyeight"], "f4", "derived:QstarCtwentyeight")
    add("RsQstarQLfour", d["QstarQLfour"], "f4", "derived:QstarQLfour")
    add("RsXstarQLfour", d["XstarQLfour"], "f4", "derived:XstarQLfour")
    add("RsQstarBetaTw", d["QstarBetaTw"], "f4", "derived:QstarBetaTw")
    add("RsXstarAtwenty", d["XstarAtwenty"], "f4", "derived:XstarAtwenty")
    add("RsXstarAfive", d["XstarAfive"], "f4", "derived:XstarAfive")
    add("RsQstarFforty", d["QstarFforty"], "f4", "derived:QstarFforty")
    add("RsQstarSsixty", d["QstarSsixty"], "f4", "derived:QstarSsixty")
    add("RsXstarMixb", d["XstarMixb"], "f4", "derived:XstarMixb")
    add("RsQstarMixb", d["QstarMixb"], "f4", "derived:QstarMixb")
    # ---- deviations, counts, hashes ----
    add("RsPoneDev", d["PoneDev"], "f5", "derived:PoneDev")
    add("RsPtwoDev", d["PtwoDev"], "f5", "derived:PtwoDev")
    add("RsPthreeDev", d["PthreeDev"], "f3", "derived:PthreeDev")
    add("RsPfourADev", d["PfourADev"], "f3", "derived:PfourADev")
    add("RsPfourBDev", d["PfourBDev"], "f5", "derived:PfourBDev")
    add("RsPfiveDev", d["PfiveDev"], "f3", "derived:PfiveDev")
    add("RsNCond", d["NCond"], "f0", "derived:NCond")
    add("RsNSeeds", d["NSeeds"], "f0", "derived:NSeeds")
    add("RsBboot", d["Bboot"], "raw", "derived:Bboot")
    add("RsMcontest", d["Mcontest"], "raw", "derived:Mcontest")
    add("RsMfirmA", d["MfirmA"], "raw", "derived:MfirmA")
    add("RsMinspect", d["Minspect"], "raw", "derived:Minspect")
    add("RsMpath", d["Mpath"], "raw", "derived:Mpath")
    add("RsMitem", d["Mitem"], "raw", "derived:Mitem")
    add("RsMfirmB", d["MfirmB"], "raw", "derived:MfirmB")
    add("RsNcondPone", d["NcondPone"], "f0", "derived:NcondPone")
    add("RsNcondPtwo", d["NcondPtwo"], "f0", "derived:NcondPtwo")
    add("RsNcondPthree", d["NcondPthree"], "f0", "derived:NcondPthree")
    add("RsNcondPfourA", d["NcondPfourA"], "f0", "derived:NcondPfourA")
    add("RsNcondPfourB", d["NcondPfourB"], "f0", "derived:NcondPfourB")
    add("RsNcondPfive", d["NcondPfive"], "f0", "derived:NcondPfive")
    add("RsResSha", d["ResSha"], "raw", "derived:ResSha")
    add("RsResShaFull", d["ResShaFull"], "raw", "derived:ResShaFull")
    add("RsShabits", d["Shabits"], "f0", "derived:Shabits")
    add("RsVerifChecks", d["VerifChecks"], "f0", "verif:n_checks")
    add("RsVerifGroups", d["VerifGroups"], "f0", "verif:n_groups")
    add("RsVerifFail", d["VerifFail"], "f0", "verif:n_fail")
    add("RsVerifWorst", d["VerifWorst"], "g2", "verif:worst_residual")
    add("RsNBib", d["NBib"], "f0", "bib:n_entries")
    add("RsNBibArxiv", d["NBibArxiv"], "f0", "bib:n_arxiv")
    add("RsNBibDoi", d["NBibDoi"], "f0", "bib:n_doi")
    add("RsNBibMatched", d["NBibMatched"], "f0", "bib:n_matched")
    add("RsNBibCited", d["NBibCited"], "f0", "bib:n_cited")
    add("RsNTables", d["NTables"], "f0", "derived:NTables")
    add("RsNFigs", d["NFigs"], "f0", "derived:NFigs")
    add("RsNFormClaims", d["NFormClaims"], "f0", "derived:NFormClaims")
    add("RsNTests", d["NTests"], "f0", "derived:NTests")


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


def _f(v, nd=4):
    if v is None:
        return "--"
    return ("%." + str(nd) + "f") % float(v)


def build_tables(res: Dict, verif: Dict, bib: Dict) -> List[str]:
    os.makedirs(TABDIR, exist_ok=True)
    d = derived(res, verif, bib)
    conds = res["conditions"]
    names: List[str] = []

    # 1. parameters
    rows = [
        ["Deployment race (P1)",
         "$k=\\RsK$, $\\beta=\\RsBeta$, $D=\\RsD$, $q_0=\\RsQz$, $R=\\RsR$"],
        ["Repeated game (P2)",
         "$V=\\RsV$, $c=\\RsC$, $p=\\RsP$, $L=\\RsL$, $F=\\RsF$, $\\delta=\\RsDelta$"],
        ["Instruments (P3)",
         "$H=\\RsHthree$, $k=\\RsKthree$, $\\beta=\\RsBetathree$, $\\bar m=\\RsMbar$, $A_M=\\RsAM$, $c_s=\\RsCs$, $A_S=\\RsAS$, $\\lambda=\\RsLam$, $A_I=\\RsAI$, $c_T=\\RsCT$, $A_T=\\RsAT$"],
        ["Asymmetry (P4a)",
         "$s=(\\RsShone,\\RsShtwo,\\RsShthree,\\RsShfour,\\RsShfive)$, $k=(\\RsKfone,\\RsKftwo,100,100,100)$, $\\beta=\\RsBetafour$, $D=\\RsDfour$, $q_0=\\RsQzf$"],
        ["Water-filling (P4b)",
         "$S=\\RsSfour$, $\\gamma=\\RsGamma$, $B=\\RsBfour$ (harm $H_i$ and costs $k_i$ from P4a)"],
        ["Noisy audit (P5)",
         "$c=\\RsCfive$, $c_w=\\RsCw$, $\\beta=\\RsBetafive$, $D=\\RsDfive$, $q_H=\\RsQH$, $q_L=\\RsQL$, $\\theta=\\RsTheta$, $\\alpha=\\RsAlpha$, $S=\\RsSfive$, $F=\\RsFfive$, $A=\\RsAfive$, $C_F=\\RsCF$"],
    ]
    names.append("tab_params.tex")
    open(os.path.join(TABDIR, "tab_params.tex"), "w").write(_table(
        "Baseline parameters of the five models (Study 24). All values are illustrative "
        "settings, not estimates of any real system.", "tab:params", "lp{0.76\\textwidth}",
        ["Block", "Parameters"], rows, size="\\footnotesize"))

    # 2. P1 race conditions
    rows = []
    for cid in _cond_ids(res, "P1"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        rows.append([cid.replace("p1_", "").replace("_", " "), "%.0f" % h["k"],
                     "%.2f" % h["beta"], "%.1f" % t["H"], "%.4f" % h["q0"], "%.0f" % h["R"],
                     "%.4f" % t["a_star"], "%.3f" % t["a_opt"], "%.4f" % t["gap"],
                     "%.2f" % t["welfare_loss"], "Y" if t["collapse"] else "N"])
    names.append("tab_p1_race.tex")
    open(os.path.join(TABDIR, "tab_p1_race.tex"), "w").write(_table(
        "P1: deployment race. Symmetric equilibrium audit $a^{\\star}$, social optimum "
        "$a^{o}$, gap and welfare loss $k(a^{o}-a^{\\star})^2$; the collapse flag is Y "
        "when $R\\ge 4\\beta H$.",
        "tab:p1race", "lrrrrrrrrrc",
        ["Condition", "$k$", "$\\beta$", "$H$", "$q_0$", "$R$", "$a^{\\star}$",
         "$a^{o}$", "gap", "loss", "collapse"], rows, size="\\footnotesize"))

    # 3. P2 repeated-game conditions (audit m-6: a condition sitting exactly on the
    # boundary delta = delta* has a theoretical surplus of zero that floating point
    # evaluates as -4.4e-16; judge the sustained flag and the printed value with the
    # zero tolerance BOUNDARY_TOL instead of an exact >= 0 test)
    rows = []
    for cid in _cond_ids(res, "P2"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        sur = float(t["surplus"])
        at_zero = abs(sur) <= BOUNDARY_TOL
        sustained = bool(t["sustained"]) or at_zero
        rows.append([cid.replace("p2_", "").replace("_", " "), "%.1f" % h["c"],
                     "%.2f" % h["p"], "%.1f" % h["L"], "%.1f" % h["F"],
                     "%.2f" % h["delta"], "%.4f" % t["delta_star"], t["region"].replace("_", "\\_"),
                     "%.3f" % (0.0 if at_zero else sur), "Y" if sustained else "N"])
    names.append("tab_p2_repeat.tex")
    open(os.path.join(TABDIR, "tab_p2_repeat.tex"), "w").write(_table(
        "P2: repeated competition. Discount threshold $\\delta^{\\star}$, region "
        "(pd = prisoner's dilemma; autonomous = audit dominant; no\\_discount = "
        "no discount factor sustains the standard), discounted surplus at the "
        "condition's $\\delta$, and whether the shared standard is sustained "
        "(a surplus within $10^{-12}$ of zero is printed as $0.000$ and marked sustained).",
        "tab:p2repeat", "lrrrrrrlrc",
        ["Condition", "$c$", "$p$", "$L$", "$F$", "$\\delta$", "$\\delta^{\\star}$",
         "region", "surplus", "sust."], rows, size="\\footnotesize"))

    # 4. P3 instrument conditions
    rows = []
    for cid in _cond_ids(res, "P3"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        rows.append([cid.replace("p3_", "").replace("_", " "), "%.0f" % h["H"],
                     "%.0f" % h["k"], "%.2f" % h["beta"], "%.2f" % h["mbar"],
                     "%.0f" % h["c_s"], "%.0f" % h["c_T"], "%.2f" % h["lam"],
                     t["chosen"], "%.2f" % t["cost_N"], "%.2f" % t["cost_S"],
                     "%.2f" % t["cost_T"], "%.2f" % t["cost_M"], "%.2f" % t["cost_I"]])
    names.append("tab_p3_instruments.tex")
    open(os.path.join(TABDIR, "tab_p3_instruments.tex"), "w").write(_table(
        "P3: regulatory instruments. Baseline parameters otherwise; social costs "
        "$J_z$ for z = none (N), sanction (S), public audit (T), mandate (M), "
        "insurance (I), and the cost-minimising instrument.",
        "tab:p3instruments", "lrrrrrrrrccccc",
        ["Condition", "$H$", "$k$", "$\\beta$", "$\\bar m$", "$c_s$", "$c_T$",
         "$\\lambda$", "choice", "$J_N$", "$J_S$", "$J_T$", "$J_M$", "$J_I$"],
        rows, size="\\scriptsize"))

    # 5. P4(a) asymmetry conditions
    rows = []
    for cid in _cond_ids(res, "P4a"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        iL = 0
        rows.append([cid.replace("p4a_", "").replace("_", " "),
                     "%.2f" % h["shares"][0], "%.0f" % h["kfleet"][0],
                     "%.2f" % h["beta"], "%.0f" % h["D"],
                     "%.4f" % t["a_N"][0], "%.4f" % t["a_opt"][0],
                     "%.4f" % t["gap"][0], "%.2f" % t["ratio_leader_last"],
                     "%.4f" % t["total_gap"], "%.2f" % t["total_harm_N"],
                     "%.2f" % t["total_harm_opt"]])
    names.append("tab_p4_asym.tex")
    open(os.path.join(TABDIR, "tab_p4_asym.tex"), "w").write(_table(
        "P4(a): five asymmetric firms. Leader (firm 1) audit under the Nash choices "
        "$a_1^N$ and at the social optimum $a_1^o$, leader gap, ratio of leader to "
        "last firm audit, share-weighted total gap, total expected harm $\\sum H_i(1-a_i)$ "
        "under Nash choices and at the optimum.",
        "tab:p4asym", "lrrrrrrrrrrr",
        ["Condition", "$s_1$", "$k_1$", "$\\beta$", "$D$", "$a_1^N$", "$a_1^o$",
         "gap$_1$", "ratio", "tot. gap", "harm$_N$", "harm$_o$"], rows,
        size="\\scriptsize"))

    # 6. P4(b) water-filling conditions
    rows = []
    for cid in _cond_ids(res, "P4b"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        rows.append([cid.replace("p4b_", "").replace("_", " "), "%.0f" % h["S"],
                     "%.1f" % h["gamma"], "%.1f" % h["B"], "%.4f" % t["mu"],
                     "%d" % t["n_active"], "%.3f" % t["p"][0], "%.3f" % t["p"][1],
                     "%.3f" % t["p"][2], "%.3f" % t["p"][3], "%.3f" % t["p"][4],
                     "%.3f" % t["prevented"]])
    names.append("tab_p4_kkt.tex")
    open(os.path.join(TABDIR, "tab_p4_kkt.tex"), "w").write(_table(
        "P4(b): KKT water-filling of the audit budget. Water level $\\mu$, number of "
        "active firms, inspection probabilities $p_i^{\\star}$ and prevented harm "
        "$\\sum H_i S p_i^{\\star}/k_i$.",
        "tab:p4kkt", "lrrrrrrrrrrr",
        ["Condition", "$S$", "$\\gamma$", "$B$", "$\\mu$", "act.", "$p_1$", "$p_2$",
         "$p_3$", "$p_4$", "$p_5$", "prev."], rows, size="\\scriptsize"))

    # 7. P5 noisy-audit conditions
    rows = []
    for cid in _cond_ids(res, "P5"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        rows.append([cid.replace("p5_", "").replace("_", " "), "%.0f" % h["c"],
                     "%.2f" % h["theta"], "%.2f" % h["alpha"], "%.0f" % h["S"],
                     "%.1f" % t["G"], "%.1f" % t["T"], "%.4f" % t["q_star"],
                     "%.4f" % t["x_star"], "%.2f" % t["J_mixed"],
                     "%.1f" % t["enforce_margin"]])
    names.append("tab_p5_wash.tex")
    open(os.path.join(TABDIR, "tab_p5_wash.tex"), "w").write(_table(
        "P5: noisy audits and safety-washing. Temptation $G$, deterrence $T$, "
        "separating threshold $q^{\\star}$, mixed-equilibrium compliance share "
        "$x^{\\star}$, regulator cost $J(q^{\\star},x^{\\star})$ and the commitment "
        "enforcement margin $\\Delta D-q^{\\star}(A+\\alpha C_F)$.",
        "tab:p5wash", "lrrrrrrrrrr",
        ["Condition", "$c$", "$\\theta$", "$\\alpha$", "$S$", "$G$", "$T$",
         "$q^{\\star}$", "$x^{\\star}$", "$J$", "margin"], rows, size="\\scriptsize"))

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
        ["P1 deployment race", "A (PCG64)", "%d" % d["NcondPone"], "%.5f" % d["PoneDev"]],
        ["P2 repeated competition", "B (MT19937)", "%d" % d["NcondPtwo"],
         "%.5f" % d["PtwoDev"]],
        ["P3 instruments", "B (MT19937)", "%d" % d["NcondPthree"],
         "%.3f" % d["PthreeDev"]],
        ["P4(a) asymmetry", "A (PCG64)", "%d" % d["NcondPfourA"],
         "%.3f" % d["PfourADev"]],
        ["P4(b) water-filling", "A (PCG64)", "%d" % d["NcondPfourB"],
         "%.5f" % d["PfourBDev"]],
        ["P5 noisy audit", "B (MT19937)", "%d" % d["NcondPfive"],
         "%.3f" % d["PfiveDev"]],
        ["\\textbf{total}", "both", "\\textbf{%d}" % d["NCond"], "--"],
    ]
    names.append("tab_sim_summary.tex")
    open(os.path.join(TABDIR, "tab_sim_summary.tex"), "w").write(_table(
        "Simulation summary: conditions per proposition, environment, and the largest "
        "absolute deviation between the simulated mean and the closed form "
        "($\\RsNSeeds$ seeds per condition).", "tab:simsummary", "llrr",
        ["Block", "Environment", "Conditions", "Max abs. deviation"], rows,
        size="\\footnotesize"))

    # 10. key thresholds
    rows = [
        ["P1", "$H$, $B$, $R_{\\rm col}$, $H_{\\rm col}$",
         "%.1f, %.1f, %.0f, %.0f" % (d["Hone"], d["Bone"], d["Rcol"], d["Hcol"])],
        ["P1", "$a^{\\star}$, $a^{o}$, gap, loss",
         "%.4f, %.2f, %.4f, %.2f" % (d["Astar"], d["Aopt"], d["Gap"], d["Wloss"])],
        ["P2", "$\\delta^{\\star}$, surplus at $\\delta$", "%.4f, %.2f" % (d["Deltastar"], d["Surbase"])],
        ["P2", "$p_{\\min}$, $F_{\\min}$, $L_{\\min}$, $c_{\\max}$",
         "%.4f, %.1f, %.1f, %.2f" % (d["Pmin"], d["Fmin"], d["Lmin"], d["Cmax"])],
        ["P3", "$J^{o}$, $J_N$, $J_S$, $J_T$, $J_M$, $J_I$",
         "%.2f, %.2f, %.2f, %.2f, %.2f, %.2f" % (d["Jopt"], d["JN"], d["JS"], d["JT"],
                                                 d["JM"], d["JI"])],
        ["P3", "$H_{NS}$, $H_{ST}$, $H_{TM}$, $H_{MI}$",
         "%.2f, %.2f, %.2f, %.2f" % (d["HNS"], d["HST"], d["HTM"], d["HMI"])],
        ["P4(a)", "$a_1^N$, $a_1^o$, gap$_1$, ratio",
         "%.4f, %.4f, %.4f, %.2f" % (d["AudNLead"], d["AudOLd"], d["GapLead"],
                                     d["RatioLead"])],
        ["P4(a)", "total gap, harm$_N$, harm$_o$",
         "%.4f, %.2f, %.2f" % (d["TotalGap"], d["HarmN"], d["HarmOpt"])],
        ["P4(b)", "$\\mu$, $\\psi$, active, prevented",
         "%.4f, %.4f, %d, %.3f" % (d["Mu"], d["Psi"], d["Nactive"], d["Prevented"])],
        ["P5", "$G$, $T$, $\\Delta D$",
         "%.1f, %.2f, %.0f" % (d["Gfive"], d["Tfive"], d["DeltaDFive"])],
        ["P5", "$q^{\\star}$, $x^{\\star}$, $J$, margin",
         "%.4f, %.4f, %.2f, %.1f" % (d["Qstar"], d["Xstar"], d["Jmix"],
                                     d["Enfmargin"])],
    ]
    names.append("tab_key_thresholds.tex")
    open(os.path.join(TABDIR, "tab_key_thresholds.tex"), "w").write(_table(
        "Baseline thresholds of the five propositions.", "tab:keythresholds", "lll",
        ["Prop.", "Quantity", "Baseline value"], rows, size="\\small"))

    if len(names) != N_TABLES:
        raise RuntimeError("expected %d tables, wrote %d" % (N_TABLES, len(names)))
    return names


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
             "% Study 24 macros. Every value resolves to results/race_results.json,",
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

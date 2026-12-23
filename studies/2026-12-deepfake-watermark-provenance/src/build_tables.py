"""Generate paper/macros.tex, paper/tables/*.tex and results/macro_claims.json from
results/watermark_results.json, results/theory_verification.json and
results/bib_verification.json (Study 23).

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

RESULTS = os.path.join(ROOT, "results", "watermark_results.json")
VERIF = os.path.join(ROOT, "results", "theory_verification.json")
BIBV = os.path.join(ROOT, "results", "bib_verification.json")
CLAIMS = os.path.join(ROOT, "results", "macro_claims.json")
PAPER = os.path.join(ROOT, "paper")
TABDIR = os.path.join(PAPER, "tables")
MACROS = os.path.join(PAPER, "macros.tex")

P = th.P
FIG_NAMES = ["fig1_threshold.png", "fig2_posterior.png", "fig3_strength.png",
             "fig4_menu_tiers.png"]
N_TABLES = 10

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
            rel: bool = False, tier: int | None = None) -> float:
    vals = []
    for c in res["conditions"].values():
        if c["group"] != group:
            continue
        m = float(c["meas"][meas_field]["mean"])
        if tier is None:
            t = float(c["theory"][theory_field])
        else:
            t = float(c["theory"][theory_field][tier])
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
    t = th.p1_threshold(P.s, P.pi, P.C_A, P.C_M)
    d["Odds"] = th.p1_odds(P.pi, P.C_A, P.C_M)
    d["Tstar"] = t
    d["Fpr"] = th.p1_fpr(t)
    d["Miss"] = th.p1_miss(t, P.s)
    d["Power"] = th.p1_power(t, P.s)
    d["Xmin"] = th.p1_x_min(P.s, t, P.theta)
    d["Ccrit"] = th.p1_crit_cost(P.s, t, P.theta, P.V)
    d["AttProfit"] = th.p1_attack_chosen(P.s, t, P.theta, P.V, P.c_a)
    d["Sbound"] = th.p1_signal_boundary(P.pi, P.C_A, P.C_M)
    d["PiBound"] = P.C_A / (P.C_A + math.exp(0.5 * P.s * P.s) * P.C_M)
    d["TstarPiTwo"] = _cond(res, "p1_pi02")["theory"]["t_star"]
    d["TstarPiThreeFive"] = _cond(res, "p1_pi035")["theory"]["t_star"]
    d["TstarSOneFive"] = _cond(res, "p1_s15")["theory"]["t_star"]
    d["XminSOneEight"] = _cond(res, "p1_s18")["theory"]["x_min"]
    d["XminSOneEightCcrit"] = _cond(res, "p1_s18")["theory"]["c_crit"]
    d["XminSTwoFive"] = _cond(res, "p1_s25")["theory"]["x_min"]
    d["CcritSTwoFive"] = _cond(res, "p1_s25")["theory"]["c_crit"]
    d["XminPiTen"] = _cond(res, "p1_pi10")["theory"]["x_min"]
    d["CcritPiTen"] = _cond(res, "p1_pi10")["theory"]["c_crit"]
    d["XminPiTwentyFive"] = _cond(res, "p1_pi25")["theory"]["x_min"]
    d["CcritPiTwentyFive"] = _cond(res, "p1_pi25")["theory"]["c_crit"]
    d["CcritCAOneHundred"] = _cond(res, "p1_CA100")["theory"]["c_crit"]
    d["PowerSOneFive"] = _cond(res, "p1_s15")["theory"]["power"]
    d["FprPiTwentyFive"] = _cond(res, "p1_pi25")["theory"]["fpr"]
    d["PowerPiTwentyFive"] = _cond(res, "p1_pi25")["theory"]["power"]

    # ---- P2 baseline ----
    d["Falpha"] = th.p2_eff_false(P.alpha, P.sigma)
    d["Qwm"] = th.p2_posterior_wm(P.pi, P.d, P.alpha, P.sigma)
    d["Pic"] = th.p2_collapse_prior(P.d, P.alpha, P.sigma)
    d["Sigmac"] = th.p2_spoof_threshold(P.pi, P.d, P.alpha)
    d["Runm"] = th.p2_posterior_unmarked(P.pi, P.d, P.alpha, P.sigma)
    d["Piu"] = th.p2_unmarked_prior_bound(P.d, P.alpha, P.sigma)
    d["Qcred"] = th.p2_posterior_cred(P.pi, P.phi, P.v)
    d["Piccred"] = th.p2_cred_prior_bound(P.phi, P.v)
    d["QPitwo"] = _cond(res, "p2_pi02")["theory"]["q_wm"]
    d["QPithree"] = _cond(res, "p2_pi03")["theory"]["q_wm"]
    d["QPifour"] = _cond(res, "p2_pi04")["theory"]["q_wm"]
    d["QSigzero"] = _cond(res, "p2_sig0")["theory"]["q_wm"]
    d["QSigfive"] = _cond(res, "p2_sig05")["theory"]["q_wm"]
    d["QSigten"] = _cond(res, "p2_sig10")["theory"]["q_wm"]
    d["QCredHi"] = _cond(res, "p2_cred_hi")["theory"]["q_cred"]
    d["PiCAlphaFive"] = _cond(res, "p2_alpha05")["theory"]["pi_c"]
    d["PicDzeroSix"] = _cond(res, "p2_d06")["theory"]["pi_c"]
    d["SigmacDzeroSix"] = _cond(res, "p2_d06")["theory"]["sigma_c"]

    # ---- P3 baseline ----
    bm = th.p3_beta_min(P.s0, P.t)
    d["Betamin"] = bm
    d["Betastar"] = th.p3_beta_star(P.H, P.c_q, P.p, bm, P.rho)
    d["Missstar"] = th.p3_miss_star(P.H, P.c_q, P.p, bm, P.rho)
    d["Survstar"] = th.p3_survival(d["Betastar"], bm, P.rho)
    d["Coststar"] = th.p3_cost(d["Betastar"], P.H, P.c_q, P.p, bm, P.rho)
    d["Betaq"] = th.p3_quality_ceiling(P.D_max, P.c_q, P.p)
    d["Betaopt"] = th.p3_beta_opt(P.H, P.c_q, P.p, bm, P.rho, P.D_max)
    d["Worth"] = 1.0 if th.p3_worth(P.H, P.c_q, P.p, P.rho, bm) else 0.0
    d["Hadopt"] = cq_hadopt(P)
    d["Cqcrit"] = P.H * (P.rho / (P.p + P.rho)) * (P.p / (P.p + P.rho)) ** (P.p / P.rho) / bm ** P.p
    d["BetastarHTen"] = _cond(res, "p3_H1000")["theory"]["beta_star"]
    d["BetastarHTwelve"] = _cond(res, "p3_H1200")["theory"]["beta_star"]
    d["BetastarRhoHalf"] = _cond(res, "p3_rho05")["theory"]["beta_star"]
    d["BetastarRhoThree"] = _cond(res, "p3_rho30")["theory"]["beta_star"]
    d["BetastarPOneFive"] = _cond(res, "p3_p15")["theory"]["beta_star"]
    d["BetastarPThree"] = _cond(res, "p3_p30")["theory"]["beta_star"]
    d["BetaoptCqFourHundred"] = _cond(res, "p3_cq400")["theory"]["beta_opt"]
    d["BetaoptCapFiveHundred"] = _cond(res, "p3_cap500")["theory"]["beta_opt"]
    d["BetaoptCapFourHundred"] = _cond(res, "p3_cap400")["theory"]["beta_opt"]
    d["SurvoptCapFourHundred"] = _cond(res, "p3_cap400")["theory"]["survival_opt"]
    d["BetaoptSZeroTen"] = _cond(res, "p3_s0_10")["theory"]["beta_opt"]
    d["SurvoptCqFourHundred"] = _cond(res, "p3_cq400")["theory"]["survival_opt"]

    # ---- P4(a) baseline ----
    d["KW"] = th.p4_kW(P.pi, P.alpha4, P.C_F, P.c_W)
    d["KC"] = th.p4_kC(P.pi, P.v4, P.C_E, P.c_C)
    d["LNW"] = th.p4_L_NW(P.pi, P.d4, P.alpha4, P.C_F, P.c_W)
    d["LNC"] = th.p4_L_NC(P.pi, P.phi4, P.v4, P.C_E, P.c_C)
    d["LWC"] = th.p4_L_WC(P.pi, P.d4, P.phi4, P.alpha4, P.C_F, P.c_W, P.v4, P.C_E, P.c_C)
    d["ConsL"] = d["KW"] * (1.0 - P.phi4)
    d["ConsR"] = P.d4 * d["KC"]
    d["JN"] = th.p4_cost_none(P.L, P.pi)
    d["JW"] = th.p4_cost_w(P.L, P.pi, P.d4, P.alpha4, P.C_F, P.c_W)
    d["JC"] = th.p4_cost_c(P.L, P.pi, P.phi4, P.v4, P.C_E, P.c_C)
    d["ChosenBase"] = th.p4_choice(P.L, P.pi, P.d4, P.alpha4, P.C_F, P.c_W, P.v4, P.C_E, P.c_C, P.phi4)
    d["JNhigh"] = th.p4_cost_none(10000.0, P.pi)
    d["JWhigh"] = th.p4_cost_w(10000.0, P.pi, P.d4, P.alpha4, P.C_F, P.c_W)
    d["JChigh"] = th.p4_cost_c(10000.0, P.pi, P.phi4, P.v4, P.C_E, P.c_C)
    d["ChosenHigh"] = th.p4_choice(10000.0, P.pi, P.d4, P.alpha4, P.C_F, P.c_W, P.v4, P.C_E, P.c_C, P.phi4)
    d["LWCPhiFifteen"] = _cond(res, "p4_phi15")["theory"]["L_WC"]
    d["ChoicePhiTwentyFive"] = _cond(res, "p4_phi25")["theory"]["chosen"]
    d["LNWAlphaThree"] = _cond(res, "p4_alpha03")["theory"]["L_NW"]
    d["LWCAlphaThree"] = _cond(res, "p4_alpha03")["theory"]["L_WC"]
    d["LNWPiTen"] = _cond(res, "p4_pi10")["theory"]["L_NW"]
    d["LWCPiTen"] = _cond(res, "p4_pi10")["theory"]["L_WC"]
    d["LNCTwoFive"] = _cond(res, "p4_incons")["theory"]["L_NC"]
    d["LNWTwoFive"] = _cond(res, "p4_incons")["theory"]["L_NW"]
    d["ChoiceTwoFive"] = _cond(res, "p4_incons")["theory"]["chosen"]

    # ---- P4(b) baseline ----
    Z = th.p4b_Z(P.w, P.pi4, P.H4, P.C_A4)
    d["Z"] = Z
    d["Szero"] = th.p4b_S0(P.s4, P.b, Z)
    d["Shift"] = th.p4b_shift(P.s4, P.b, Z, P.A_cap)
    d["Binds"] = 1.0 if th.p4b_binds(P.s4, P.b, Z, P.A_cap) else 0.0
    ts = th.p4b_thresholds(P.s4, P.b, P.C_A4, P.w, P.pi4, P.H4, P.A_cap)
    t0 = [th.p4b_t0(P.s4, P.b, P.C_A4, p, h) for p, h in zip(P.pi4, P.H4)]
    for i in range(4):
        d["Tzero%d" % (i + 1)] = t0[i]
        d["Tstar%d" % (i + 1)] = ts[i]
    d["TierTotal"] = th.p4b_total_cost(P.s4, P.b, P.C_A4, P.w, P.pi4, P.H4, P.A_cap)
    d["CapVol"] = th.p4b_cap_volume(P.s4, P.b, P.C_A4, P.w, P.pi4, P.H4, P.A_cap)
    d["K"] = sum(w * math.sqrt((1.0 - p) * h * p) for w, p, h in zip(P.w, P.pi4, P.H4))
    d["TierSlackSzero"] = th.p4b_S0(P.s4, P.b, Z)
    d["ShiftSlack"] = th.p4b_shift(P.s4, P.b, Z, 0.20)
    d["ShiftAcap075"] = th.p4b_shift(P.s4, P.b, Z, 0.075)
    d["TstarFourAcap075"] = _cond(res, "p4t_acap075")["theory"]["t"][3]
    d["ShiftBtwo"] = _cond(res, "p4t_b2")["theory"]["shift"]
    d["TstarOneBtwo"] = _cond(res, "p4t_b2")["theory"]["t"][0]
    d["ShiftCAtwo"] = _cond(res, "p4t_CA100")["theory"]["shift"]
    d["BindsSlack"] = _cond(res, "p4t_slack")["theory"]["binds"]
    d["TstarOneSlack"] = _cond(res, "p4t_slack")["theory"]["t"][0]
    d["TstarOneBase"] = _cond(res, "p4t_base")["theory"]["t"][0]

    # ---- P5 baseline ----
    d["Qu"] = th.p5_q_unsigned(P.a, P.pi5, P.phi5)
    d["Qs"] = th.p5_q_signed(P.a, P.pi5, P.phi5)
    d["Amin"] = th.p5_a_min(P.qbar, P.pi5, P.phi5)
    d["Abad"] = th.p5_a_bad(P.eps, P.pi5, P.phi5)
    d["Aswitch"] = th.p5_a_switch(P.pi5, P.phi5, P.L5, P.C_E5, P.c_v)
    d["CostOpen"] = th.p5_cost_open(P.pi5, P.L5)
    d["CostStrict"] = th.p5_cost_strict(P.a, P.pi5, P.phi5, P.L5, P.C_E5, P.c_v)
    d["QuNinetyFive"] = _cond(res, "p5_a095")["theory"]["q_u"]
    d["QuNinetyNine"] = _cond(res, "p5_a099")["theory"]["q_u"]
    d["QuFive"] = _cond(res, "p5_a005")["theory"]["q_u"]
    d["AminPiTen"] = _cond(res, "p5_pi10")["theory"]["a_min"]
    d["AbadPiTen"] = _cond(res, "p5_pi10")["theory"]["a_bad"]
    d["AminQbarEight"] = _cond(res, "p5_qbar08")["theory"]["a_min"]
    d["AswitchPiTen"] = _cond(res, "p5_pi10")["theory"]["a_switch"]
    d["AswitchLThree"] = _cond(res, "p5_L300")["theory"]["a_switch"]
    d["AbadEpsOne"] = _cond(res, "p5_eps01")["theory"]["a_bad"]
    d["QsPiTen"] = _cond(res, "p5_pi10")["theory"]["q_s"]

    # ---- simulation deviations ----
    d["PoneDev"] = max(_maxdev(res, "P1", "fpr", "fpr"),
                       _maxdev(res, "P1", "power", "power"),
                       _maxdev(res, "P1", "power_attacked", "power_attacked"))
    d["PtwoDev"] = max(_maxdev(res, "P2", "q_wm", "q_wm"),
                       _maxdev(res, "P2", "r_unm", "r_unm"),
                       _maxdev(res, "P2", "q_cred", "q_cred"))
    d["PthreeDev"] = _maxdev(res, "P3", "survival", "survival_opt")
    d["PfourMenuDev"] = max(_maxdev(res, "P4a", "cost_N", "cost_N"),
                            _maxdev(res, "P4a", "cost_W", "cost_W"),
                            _maxdev(res, "P4a", "cost_C", "cost_C"))
    d["PfourTierDev"] = max(_maxdev(res, "P4b", "cost_0", "cost", tier=0),
                            _maxdev(res, "P4b", "cost_1", "cost", tier=1),
                            _maxdev(res, "P4b", "cost_2", "cost", tier=2),
                            _maxdev(res, "P4b", "cost_3", "cost", tier=3),
                            _maxdev(res, "P4b", "total_cost", "total_cost"))
    d["PfiveDev"] = max(_maxdev(res, "P5", "q_u", "q_u"),
                        _maxdev(res, "P5", "q_s", "q_s"),
                        _maxdev(res, "P5", "cost_strict", "cost_strict"),
                        _maxdev(res, "P5", "cost_open", "cost_open"))

    # ---- counts, constants, hashes ----
    d["NCond"] = len(conds)
    d["NSeeds"] = res["meta"]["n_seeds"]
    k = res["meta"]["constants"]
    d["Bboot"] = "{:,}".format(k["B_BOOT"])
    d["Mscore"] = "{:,}".format(k["M_SCORE"])
    d["Mitem"] = "{:,}".format(k["M_ITEM"])
    d["Mtransform"] = "{:,}".format(k["M_TRANSFORM"])
    d["Mpost"] = "{:,}".format(k["M_POST"])
    d["Mtier"] = "{:,}".format(k["M_TIER"])
    d["Meco"] = "{:,}".format(k["M_ECO"])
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


def cq_hadopt(P_: th.Params) -> float:
    """Adoption threshold H_adopt = (c_q beta_min^p)(p+rho)/rho ((p+rho)/p)^{p/rho}."""
    bm = th.p3_beta_min(P_.s0, P_.t)
    return (P_.c_q * bm ** P_.p) * (P_.p + P_.rho) / P_.rho * ((P_.p + P_.rho) / P_.p) ** (P_.p / P_.rho)


# ---------------------------------------------------------------------------
# macro table
# ---------------------------------------------------------------------------
def build_macros(res: Dict, verif: Dict, bib: Dict) -> None:
    _macros.clear()
    _claims.clear()
    d = derived(res, verif, bib)
    # parameters
    add("WmS", P.s, "f1", "param:s")
    add("WmPi", P.pi, "f2", "param:pi")
    add("WmCA", P.C_A, "f0", "param:C_A")
    add("WmCM", P.C_M, "f0", "param:C_M")
    add("WmTheta", P.theta, "f2", "param:theta")
    add("WmV", P.V, "f0", "param:V")
    add("WmCa", P.c_a, "f0", "param:c_a")
    add("WmXb", P.x_b, "f1", "param:x_b")
    add("WmD", P.d, "f2", "param:d")
    add("WmAlpha", P.alpha, "f2", "param:alpha")
    add("WmSigma", P.sigma, "f2", "param:sigma")
    add("WmPhi", P.phi, "f2", "param:phi")
    add("WmVcov", P.v, "f2", "param:v")
    add("WmSzero", P.s0, "f2", "param:s0")
    add("WmT", P.t, "f1", "param:t")
    add("WmRho", P.rho, "f1", "param:rho")
    add("WmP", P.p, "f1", "param:p")
    add("WmCq", P.c_q, "f0", "param:c_q")
    add("WmH", P.H, "f0", "param:H")
    add("WmDmax", P.D_max, "f0", "param:D_max")
    add("WmDfour", P.d4, "f2", "param:d4")
    add("WmAlphafour", P.alpha4, "f2", "param:alpha4")
    add("WmCF", P.C_F, "f0", "param:C_F")
    add("WmCW", P.c_W, "f1", "param:c_W")
    add("WmVfour", P.v4, "f2", "param:v4")
    add("WmCE", P.C_E, "f0", "param:C_E")
    add("WmCC", P.c_C, "f1", "param:c_C")
    add("WmPhifour", P.phi4, "f2", "param:phi4")
    add("WmL", P.L, "f0", "param:L")
    add("WmB", P.b, "f1", "param:b")
    add("WmSfour", P.s4, "f1", "param:s4")
    add("WmCAfour", P.C_A4, "f0", "param:C_A4")
    add("WmWone", P.w[0], "f2", "param:w.0")
    add("WmWtwo", P.w[1], "f2", "param:w.1")
    add("WmWthree", P.w[2], "f2", "param:w.2")
    add("WmWfour", P.w[3], "f2", "param:w.3")
    add("WmPifourone", P.pi4[0], "f2", "param:pi4.0")
    add("WmPifourtwo", P.pi4[1], "f2", "param:pi4.1")
    add("WmPifourthree", P.pi4[2], "f2", "param:pi4.2")
    add("WmPifourfour", P.pi4[3], "f2", "param:pi4.3")
    add("WmHfourone", P.H4[0], "f0", "param:H4.0")
    add("WmHfourtwo", P.H4[1], "f0", "param:H4.1")
    add("WmHfourthree", P.H4[2], "f0", "param:H4.2")
    add("WmHfourfour", P.H4[3], "f0", "param:H4.3")
    add("WmAcap", P.A_cap, "f2", "param:A_cap")
    add("WmPifive", P.pi5, "f2", "param:pi5")
    add("WmPhifive", P.phi5, "f2", "param:phi5")
    add("WmA", P.a, "f2", "param:a")
    add("WmLfive", P.L5, "f0", "param:L5")
    add("WmCEfive", P.C_E5, "f0", "param:C_E5")
    add("WmCv", P.c_v, "f1", "param:c_v")
    add("WmQbar", P.qbar, "f1", "param:qbar")
    add("WmEps", P.eps, "f2", "param:eps")
    # P1
    add("WmOdds", d["Odds"], "f2", "derived:Odds")
    add("WmTstar", d["Tstar"], "f4", "derived:Tstar")
    add("WmFpr", d["Fpr"], "f4", "derived:Fpr")
    add("WmMiss", d["Miss"], "f4", "derived:Miss")
    add("WmPower", d["Power"], "f4", "derived:Power")
    add("WmXmin", d["Xmin"], "f4", "derived:Xmin")
    add("WmCcrit", d["Ccrit"], "f1", "derived:Ccrit")
    add("WmAttProfit", d["AttProfit"], "f2", "derived:AttProfit")
    add("WmSbound", d["Sbound"], "f4", "derived:Sbound")
    add("WmPiBound", d["PiBound"], "f4", "derived:PiBound")
    add("WmTstarPiTwo", d["TstarPiTwo"], "f4", "derived:TstarPiTwo")
    add("WmTstarPiThreeFive", d["TstarPiThreeFive"], "f4", "derived:TstarPiThreeFive")
    add("WmTstarSOneFive", d["TstarSOneFive"], "f4", "derived:TstarSOneFive")
    add("WmXminSOneEight", d["XminSOneEight"], "f4", "derived:XminSOneEight")
    add("WmCcritSOneEight", d["XminSOneEightCcrit"], "f1", "derived:XminSOneEightCcrit")
    add("WmXminSTwoFive", d["XminSTwoFive"], "f4", "derived:XminSTwoFive")
    add("WmCcritSTwoFive", d["CcritSTwoFive"], "f1", "derived:CcritSTwoFive")
    add("WmXminPiTen", d["XminPiTen"], "f4", "derived:XminPiTen")
    add("WmCcritPiTen", d["CcritPiTen"], "f1", "derived:CcritPiTen")
    add("WmXminPiTwentyFive", d["XminPiTwentyFive"], "f4", "derived:XminPiTwentyFive")
    add("WmCcritPiTwentyFive", d["CcritPiTwentyFive"], "f1", "derived:CcritPiTwentyFive")
    add("WmCcritCAOneHundred", d["CcritCAOneHundred"], "f1", "derived:CcritCAOneHundred")
    add("WmPowerSOneFive", d["PowerSOneFive"], "f4", "derived:PowerSOneFive")
    add("WmFprPiTwentyFive", d["FprPiTwentyFive"], "f4", "derived:FprPiTwentyFive")
    add("WmPowerPiTwentyFive", d["PowerPiTwentyFive"], "f4", "derived:PowerPiTwentyFive")
    # P2
    add("WmFalpha", d["Falpha"], "f4", "derived:Falpha")
    add("WmQwm", d["Qwm"], "f4", "derived:Qwm")
    add("WmPic", d["Pic"], "f4", "derived:Pic")
    add("WmSigmac", d["Sigmac"], "f4", "derived:Sigmac")
    add("WmRunm", d["Runm"], "f4", "derived:Runm")
    add("WmPiu", d["Piu"], "f4", "derived:Piu")
    add("WmQcred", d["Qcred"], "f4", "derived:Qcred")
    add("WmPiccred", d["Piccred"], "f4", "derived:Piccred")
    add("WmQPitwo", d["QPitwo"], "f4", "derived:QPitwo")
    add("WmQPithree", d["QPithree"], "f4", "derived:QPithree")
    add("WmQPifour", d["QPifour"], "f4", "derived:QPifour")
    add("WmQSigzero", d["QSigzero"], "f4", "derived:QSigzero")
    add("WmQSigfive", d["QSigfive"], "f4", "derived:QSigfive")
    add("WmQSigten", d["QSigten"], "f4", "derived:QSigten")
    add("WmQCredHi", d["QCredHi"], "f4", "derived:QCredHi")
    add("WmPicAlphaFive", d["PiCAlphaFive"], "f4", "derived:PiCAlphaFive")
    add("WmPicDzeroSix", d["PicDzeroSix"], "f4", "derived:PicDzeroSix")
    add("WmSigmacDzeroSix", d["SigmacDzeroSix"], "f4", "derived:SigmacDzeroSix")
    # P3
    add("WmBetamin", d["Betamin"], "f4", "derived:Betamin")
    add("WmBetastar", d["Betastar"], "f4", "derived:Betastar")
    add("WmMissstar", d["Missstar"], "f4", "derived:Missstar")
    add("WmSurvstar", d["Survstar"], "f4", "derived:Survstar")
    add("WmCoststar", d["Coststar"], "f2", "derived:Coststar")
    add("WmBetaq", d["Betaq"], "f4", "derived:Betaq")
    add("WmBetaopt", d["Betaopt"], "f4", "derived:Betaopt")
    add("WmWorth", d["Worth"], "f0", "derived:Worth")
    add("WmHadopt", d["Hadopt"], "f1", "derived:Hadopt")
    add("WmCqcrit", d["Cqcrit"], "f1", "derived:Cqcrit")
    add("WmBetastarHTen", d["BetastarHTen"], "f4", "derived:BetastarHTen")
    add("WmBetastarHTwelve", d["BetastarHTwelve"], "f4", "derived:BetastarHTwelve")
    add("WmBetastarRhoHalf", d["BetastarRhoHalf"], "f4", "derived:BetastarRhoHalf")
    add("WmBetastarRhoThree", d["BetastarRhoThree"], "f4", "derived:BetastarRhoThree")
    add("WmBetastarPOneFive", d["BetastarPOneFive"], "f4", "derived:BetastarPOneFive")
    add("WmBetastarPThree", d["BetastarPThree"], "f4", "derived:BetastarPThree")
    add("WmBetaoptCqFourHundred", d["BetaoptCqFourHundred"], "f4", "derived:BetaoptCqFourHundred")
    add("WmBetaoptCapFiveHundred", d["BetaoptCapFiveHundred"], "f4", "derived:BetaoptCapFiveHundred")
    add("WmBetaoptCapFourHundred", d["BetaoptCapFourHundred"], "f4", "derived:BetaoptCapFourHundred")
    add("WmSurvoptCapFourHundred", d["SurvoptCapFourHundred"], "f4", "derived:SurvoptCapFourHundred")
    add("WmBetaoptSZeroTen", d["BetaoptSZeroTen"], "f4", "derived:BetaoptSZeroTen")
    add("WmSurvoptCqFourHundred", d["SurvoptCqFourHundred"], "f4", "derived:SurvoptCqFourHundred")
    # P4(a)
    add("WmKW", d["KW"], "f2", "derived:KW")
    add("WmKC", d["KC"], "f2", "derived:KC")
    add("WmLNW", d["LNW"], "f1", "derived:LNW")
    add("WmLNC", d["LNC"], "f1", "derived:LNC")
    add("WmLWC", d["LWC"], "f1", "derived:LWC")
    add("WmConsL", d["ConsL"], "f3", "derived:ConsL")
    add("WmConsR", d["ConsR"], "f3", "derived:ConsR")
    add("WmJN", d["JN"], "f2", "derived:JN")
    add("WmJW", d["JW"], "f2", "derived:JW")
    add("WmJC", d["JC"], "f2", "derived:JC")
    add("WmChosenBase", d["ChosenBase"], "raw", "derived:ChosenBase")
    add("WmJNhigh", d["JNhigh"], "f2", "derived:JNhigh")
    add("WmJWhigh", d["JWhigh"], "f2", "derived:JWhigh")
    add("WmJChigh", d["JChigh"], "f2", "derived:JChigh")
    add("WmChosenHigh", d["ChosenHigh"], "raw", "derived:ChosenHigh")
    add("WmLWCPhiFifteen", d["LWCPhiFifteen"], "f1", "derived:LWCPhiFifteen")
    add("WmChoicePhiTwentyFive", d["ChoicePhiTwentyFive"], "raw", "derived:ChoicePhiTwentyFive")
    add("WmLNWAlphaThree", d["LNWAlphaThree"], "f1", "derived:LNWAlphaThree")
    add("WmLWCAlphaThree", d["LWCAlphaThree"], "f1", "derived:LWCAlphaThree")
    add("WmLNWPiTen", d["LNWPiTen"], "f1", "derived:LNWPiTen")
    add("WmLWCPiTen", d["LWCPiTen"], "f1", "derived:LWCPiTen")
    add("WmLNCTwoFive", d["LNCTwoFive"], "f1", "derived:LNCTwoFive")
    add("WmLNWTwoFive", d["LNWTwoFive"], "f1", "derived:LNWTwoFive")
    add("WmChoiceTwoFive", d["ChoiceTwoFive"], "raw", "derived:ChoiceTwoFive")
    # P4(b)
    add("WmZ", d["Z"], "f4", "derived:Z")
    add("WmSvol", d["Szero"], "f4", "derived:Szero")
    add("WmShift", d["Shift"], "f4", "derived:Shift")
    add("WmBinds", d["Binds"], "f0", "derived:Binds")
    add("WmTzeroOne", d["Tzero1"], "f4", "derived:Tzero1")
    add("WmTzeroTwo", d["Tzero2"], "f4", "derived:Tzero2")
    add("WmTzeroThree", d["Tzero3"], "f4", "derived:Tzero3")
    add("WmTzeroFour", d["Tzero4"], "f4", "derived:Tzero4")
    add("WmTstarOne", d["Tstar1"], "f4", "derived:Tstar1")
    add("WmTstarTwo", d["Tstar2"], "f4", "derived:Tstar2")
    add("WmTstarThree", d["Tstar3"], "f4", "derived:Tstar3")
    add("WmTstarFour", d["Tstar4"], "f4", "derived:Tstar4")
    add("WmTierTotal", d["TierTotal"], "f2", "derived:TierTotal")
    add("WmCapVol", d["CapVol"], "f4", "derived:CapVol")
    add("WmK", d["K"], "f4", "derived:K")
    add("WmShiftSlack", d["ShiftSlack"], "f4", "derived:ShiftSlack")
    add("WmShiftTight", d["ShiftAcap075"], "f4", "derived:ShiftAcap075")
    add("WmTstarFourTight", d["TstarFourAcap075"], "f4", "derived:TstarFourAcap075")
    add("WmShiftBtwo", d["ShiftBtwo"], "f4", "derived:ShiftBtwo")
    add("WmTstarOneBtwo", d["TstarOneBtwo"], "f4", "derived:TstarOneBtwo")
    add("WmShiftCAtwo", d["ShiftCAtwo"], "f4", "derived:ShiftCAtwo")
    add("WmBindsSlack", d["BindsSlack"], "f0", "derived:BindsSlack")
    add("WmTstarOneSlack", d["TstarOneSlack"], "f4", "derived:TstarOneSlack")
    add("WmTstarOneBase", d["TstarOneBase"], "f4", "derived:TstarOneBase")
    # P5
    add("WmQu", d["Qu"], "f4", "derived:Qu")
    add("WmQs", d["Qs"], "f4", "derived:Qs")
    add("WmAmin", d["Amin"], "f4", "derived:Amin")
    add("WmAbad", d["Abad"], "f4", "derived:Abad")
    add("WmAswitch", d["Aswitch"], "f4", "derived:Aswitch")
    add("WmCostOpen", d["CostOpen"], "f2", "derived:CostOpen")
    add("WmCostStrict", d["CostStrict"], "f2", "derived:CostStrict")
    add("WmQuNinetyFive", d["QuNinetyFive"], "f4", "derived:QuNinetyFive")
    add("WmQuNinetyNine", d["QuNinetyNine"], "f4", "derived:QuNinetyNine")
    add("WmQuFive", d["QuFive"], "f4", "derived:QuFive")
    add("WmAminPiTen", d["AminPiTen"], "f4", "derived:AminPiTen")
    add("WmAbadPiTen", d["AbadPiTen"], "f4", "derived:AbadPiTen")
    add("WmAminQbarEight", d["AminQbarEight"], "f4", "derived:AminQbarEight")
    add("WmAswitchPiTen", d["AswitchPiTen"], "f4", "derived:AswitchPiTen")
    add("WmAswitchLThree", d["AswitchLThree"], "f4", "derived:AswitchLThree")
    add("WmAbadEpsOne", d["AbadEpsOne"], "f4", "derived:AbadEpsOne")
    add("WmQsPiTen", d["QsPiTen"], "f4", "derived:QsPiTen")
    # simulation deviations
    add("WmPoneDev", d["PoneDev"], "f5", "derived:PoneDev")
    add("WmPtwoDev", d["PtwoDev"], "f5", "derived:PtwoDev")
    add("WmPthreeDev", d["PthreeDev"], "f5", "derived:PthreeDev")
    add("WmPfourMenuDev", d["PfourMenuDev"], "f3", "derived:PfourMenuDev")
    add("WmPfourTierDev", d["PfourTierDev"], "f3", "derived:PfourTierDev")
    add("WmPfiveDev", d["PfiveDev"], "f5", "derived:PfiveDev")
    # counts, constants, hashes
    add("WmNCond", d["NCond"], "f0", "derived:NCond")
    add("WmNSeeds", d["NSeeds"], "f0", "derived:NSeeds")
    add("WmBboot", d["Bboot"], "raw", "derived:Bboot")
    add("WmMscore", d["Mscore"], "raw", "derived:Mscore")
    add("WmMitem", d["Mitem"], "raw", "derived:Mitem")
    add("WmMtransform", d["Mtransform"], "raw", "derived:Mtransform")
    add("WmMpost", d["Mpost"], "raw", "derived:Mpost")
    add("WmMtier", d["Mtier"], "raw", "derived:Mtier")
    add("WmMeco", d["Meco"], "raw", "derived:Meco")
    add("WmNcondPone", d["NcondPone"], "f0", "derived:NcondPone")
    add("WmNcondPtwo", d["NcondPtwo"], "f0", "derived:NcondPtwo")
    add("WmNcondPthree", d["NcondPthree"], "f0", "derived:NcondPthree")
    add("WmNcondPfourA", d["NcondPfourA"], "f0", "derived:NcondPfourA")
    add("WmNcondPfourB", d["NcondPfourB"], "f0", "derived:NcondPfourB")
    add("WmNcondPfive", d["NcondPfive"], "f0", "derived:NcondPfive")
    add("WmResSha", d["ResSha"], "raw", "derived:ResSha")
    add("WmResShaFull", d["ResShaFull"], "raw", "derived:ResShaFull")
    add("WmShabits", d["Shabits"], "f0", "derived:Shabits")
    add("WmVerifChecks", d["VerifChecks"], "f0", "verif:n_checks")
    add("WmVerifGroups", d["VerifGroups"], "f0", "verif:n_groups")
    add("WmVerifFail", d["VerifFail"], "f0", "verif:n_fail")
    add("WmVerifWorst", d["VerifWorst"], "g2", "verif:worst_residual")
    add("WmNBib", d["NBib"], "f0", "bib:n_entries")
    add("WmNBibArxiv", d["NBibArxiv"], "f0", "bib:n_arxiv")
    add("WmNBibDoi", d["NBibDoi"], "f0", "bib:n_doi")
    add("WmNBibMatched", d["NBibMatched"], "f0", "bib:n_matched")
    add("WmNBibCited", d["NBibCited"], "f0", "bib:n_cited")
    add("WmNTables", d["NTables"], "f0", "derived:NTables")
    add("WmNFigs", d["NFigs"], "f0", "derived:NFigs")
    add("WmNFormClaims", d["NFormClaims"], "f0", "derived:NFormClaims")
    add("WmNTests", d["NTests"], "f0", "derived:NTests")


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
        ["Detection / attack (P1)",
         "$s=\\WmS$, $\\pi=\\WmPi$, $C_A=\\WmCA$, $C_M=\\WmCM$, $\\theta=\\WmTheta$, $V=\\WmV$, $c_a=\\WmCa$, $x_b=\\WmXb$"],
        ["Posterior (P2)",
         "$d=\\WmD$, $\\alpha=\\WmAlpha$, $\\sigma=\\WmSigma$, $\\phi=\\WmPhi$, $v=\\WmVcov$"],
        ["Strength (P3)",
         "$s_0=\\WmSzero$, $t=\\WmT$, $\\rho=\\WmRho$, $p=\\WmP$, $c_q=\\WmCq$, $H=\\WmH$, $D_{\\max}=\\WmDmax$"],
        ["Menu (P4a)",
         "$\\pi=\\WmPi$, $d=\\WmDfour$, $\\alpha=\\WmAlphafour$, $C_F=\\WmCF$, $c_W=\\WmCW$, $v=\\WmVfour$, $C_E=\\WmCE$, $c_C=\\WmCC$, $\\phi=\\WmPhifour$, $L=\\WmL$"],
        ["Tiers (P4b)",
         "$w=(\\WmWone,\\WmWtwo,\\WmWthree,\\WmWfour)$, $\\pi=(\\WmPifourone,\\WmPifourtwo,\\WmPifourthree,\\WmPifourfour)$, $H=(\\WmHfourone,\\WmHfourtwo,\\WmHfourthree,\\WmHfourfour)$, $s=\\WmSfour$, $b=\\WmB$, $C_A=\\WmCAfour$, $A_{\\rm cap}=\\WmAcap$"],
        ["Adoption (P5)",
         "$\\pi=\\WmPifive$, $\\phi=\\WmPhifive$, $a=\\WmA$, $L=\\WmLfive$, $C_E=\\WmCEfive$, $c_v=\\WmCv$, $\\bar q=\\WmQbar$, $\\varepsilon=\\WmEps$"],
    ]
    names.append("tab_params.tex")
    open(os.path.join(TABDIR, "tab_params.tex"), "w").write(_table(
        "Baseline parameters of the five models (Study 23). All values are illustrative "
        "settings, not estimates of any real system.", "tab:params", "lp{0.76\\textwidth}",
        ["Block", "Parameters"], rows, size="\\footnotesize"))

    # 2. P1 conditions
    rows = []
    for cid in _cond_ids(res, "P1"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        cc = "--" if t["c_crit"] is None else "%.1f" % t["c_crit"]
        rows.append([cid.replace("p1_", "").replace("_", " "), "%.2f" % h["s"], "%.3f" % h["pi"],
                     "%.0f" % h["C_A"], "%.0f" % h["C_M"], "%.2f" % h["theta"], "%.1f" % h["t_star"],
                     "%.4f" % t["fpr"], "%.4f" % t["power"], "%.3f" % t["x_min"], cc,
                     ("Y" if t["enters"] else "N") + ("/" + ("P" if t["protected"] else "-"))])
    names.append("tab_p1_threshold.tex")
    open(os.path.join(TABDIR, "tab_p1_threshold.tex"), "w").write(_table(
        "P1: cost-minimising threshold $t^{\\star}$, false-positive rate $\\alpha(t^{\\star})$, "
        "detection power, cheapest evasion intensity $x_{\\min}$ and critical attack cost $c_a^{\\rm crit}$ "
        "(enters/protected flags at the baseline $V$, $c_a$, $x_b$).", "tab:p1threshold", "lrrrrrrrrrrr",
        ["Condition", "$s$", "$\\pi$", "$C_A$", "$C_M$", "$\\theta$", "$t^{\\star}$",
         "$\\alpha^{\\star}$", "power", "$x_{\\min}$", "$c_a^{\\rm crit}$", "ent/prot"], rows,
        size="\\footnotesize"))

    # 3. P2 conditions
    rows = []
    for cid in _cond_ids(res, "P2"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        rows.append([cid.replace("p2_", "").replace("_", " "), "%.2f" % h["pi"], "%.2f" % h["d"],
                     "%.3f" % h["alpha"], "%.3f" % h["sigma"], "%.2f" % h["phi"], "%.2f" % h["v"],
                     "%.4f" % t["f"], "%.4f" % t["q_wm"], "%.4f" % t["r_unm"], "%.4f" % t["q_cred"],
                     "%.4f" % t["pi_c"], "%.4f" % t["sigma_c"]])
    names.append("tab_p2_spoofing.tex")
    open(os.path.join(TABDIR, "tab_p2_spoofing.tex"), "w").write(_table(
        "P2: effective false-flag rate $f$, posteriors $q$ (flagged is synthetic), $r$ "
        "(unmarked is authentic) and $q_{\\rm cred}$ (credential-verified is synthetic), "
        "with the collapse prior $\\pi_c$ and critical spoofing rate $\\sigma_c$.",
        "tab:p2spoofing", "lrrrrrrrrrrrr",
        ["Condition", "$\\pi$", "$d$", "$\\alpha$", "$\\sigma$", "$\\phi$", "$v$", "$f$",
         "$q$", "$r$", "$q_{\\rm cred}$", "$\\pi_c$", "$\\sigma_c$"], rows, size="\\footnotesize"))

    # 4. P3 conditions
    rows = []
    for cid in _cond_ids(res, "P3"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        rows.append([cid.replace("p3_", "").replace("_", " "), "%.0f" % h["H"], "%.0f" % h["c_q"],
                     "%.1f" % h["rho"], "%.1f" % h["p"], "%.3f" % t["beta_min"], "%.0f" % h["D_max"],
                     "%.4f" % t["beta_star"], ("Y" if t["worth"] else "N"),
                     "%.4f" % t["beta_opt"], "%.4f" % t["survival_opt"], "%.1f" % t["cost_opt"]])
    names.append("tab_p3_strength.tex")
    open(os.path.join(TABDIR, "tab_p3_strength.tex"), "w").write(_table(
        "P3: stationary strength $\\beta^{\\star}$, adoption flag, chosen strength $\\beta_{\\rm opt}$ "
        "(quality ceiling $D_{\\max}$ applied), survival and social cost at the optimum.",
        "tab:p3strength", "lrrrrrrrrrrr",
        ["Condition", "$H$", "$c_q$", "$\\rho$", "$p$", "$\\beta_{\\min}$", "$D_{\\max}$",
         "$\\beta^{\\star}$", "worth", "$\\beta_{\\rm opt}$", "$S_{\\rm opt}$", "$C_{\\rm opt}$"],
        rows, size="\\footnotesize"))

    # 5. P4(a) conditions
    rows = []
    for cid in _cond_ids(res, "P4a"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        lwc = "--" if t["L_WC"] is None else "%.1f" % t["L_WC"]
        rows.append([cid.replace("p4_", "").replace("_", " "), "%.0f" % h["L"], "%.2f" % h["pi"],
                     "%.2f" % h["d"], "%.3f" % h["alpha"], "%.0f" % h["C_F"], "%.2f" % h["v"],
                     "%.1f" % t["L_NW"], lwc, "%.2f" % t["cost_N"], "%.2f" % t["cost_W"],
                     "%.2f" % t["cost_C"], t["chosen"]])
    names.append("tab_p4_menu.tex")
    open(os.path.join(TABDIR, "tab_p4_menu.tex"), "w").write(_table(
        "P4(a): policy menu. Switch harms $L_{NW}$, $L_{WC}$, the three expected costs at the "
        "condition's $L$ and the optimal policy (N = none, W = ex-post detection, C = provenance).",
        "tab:p4menu", "lrrrrrrrrrrrc",
        ["Condition", "$L$", "$\\pi$", "$d$", "$\\alpha$", "$C_F$", "$v$", "$L_{NW}$",
         "$L_{WC}$", "$J_N$", "$J_W$", "$J_C$", "choice"], rows, size="\\footnotesize"))

    # 6. P4(b) conditions
    rows = []
    for cid in _cond_ids(res, "P4b"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        rows.append([cid.replace("p4t_", "").replace("_", " "), "%.2f" % h["A_cap"],
                     "%.1f" % h["s"], "%.1f" % h["b"], "%.0f" % h["C_A"],
                     "%.4f" % t["S0"], ("Y" if t["binds"] else "N"), "%.4f" % t["shift"],
                     "%.3f" % t["t"][0], "%.3f" % t["t"][1], "%.3f" % t["t"][2],
                     "%.3f" % t["t"][3], "%.2f" % t["total_cost"]])
    names.append("tab_p4_tier.tex")
    open(os.path.join(TABDIR, "tab_p4_tier.tex"), "w").write(_table(
        "P4(b): tiered thresholds under the false-accusation cap. $S_0$ is the unconstrained "
        "volume, $\\delta$ the binding shift and $t_i^{\\star}$ the four tier thresholds.",
        "tab:p4tier", "lrrrrrrrrrrrr",
        ["Condition", "$A_{\\rm cap}$", "$s$", "$b$", "$C_A$", "$S_0$", "binds", "$\\delta$",
         "$t_1^{\\star}$", "$t_2^{\\star}$", "$t_3^{\\star}$", "$t_4^{\\star}$", "cost"],
        rows, size="\\footnotesize"))

    # 7. P5 conditions
    rows = []
    for cid in _cond_ids(res, "P5"):
        c = conds[cid]
        h, t = c["hyper"], c["theory"]
        rows.append([cid.replace("p5_", "").replace("_", " "), "%.2f" % h["a"], "%.2f" % h["pi"],
                     "%.2f" % h["phi"], "%.0f" % h["L"], "%.0f" % h["C_E"], "%.1f" % h["c_v"],
                     "%.4f" % t["q_u"], "%.4f" % t["q_s"], "%.4f" % t["a_min"],
                     "%.4f" % t["a_bad"], "%.4f" % t["a_switch"], "Y" if t["strict_better"] else "N"])
    names.append("tab_p5_adoption.tex")
    open(os.path.join(TABDIR, "tab_p5_adoption.tex"), "w").write(_table(
        "P5: partial adoption. Posteriors $q_u$ (unsigned is synthetic) and $q_s$ (signed is "
        "authentic), thresholds $a_{\\min}$, $a_{\\rm bad}$, $a_{\\rm switch}$ and whether the "
        "strict signature presumption beats no presumption at the condition's $a$.",
        "tab:p5adoption", "lrrrrrrrrrrrc",
        ["Condition", "$a$", "$\\pi$", "$\\phi$", "$L$", "$C_E$", "$c_v$", "$q_u$", "$q_s$",
         "$a_{\\min}$", "$a_{\\rm bad}$", "$a_{\\rm switch}$", "strict"], rows, size="\\footnotesize"))

    # 8. verification groups
    rows = []
    for gname, gv in verif["groups"].items():
        rows.append([gname.replace("_", "\\_"), "%d" % gv["checks"], "%d" % gv["n_fail"],
                     "%.2e" % gv["max_residual"]])
    rows.append(["\\textbf{total}", "\\textbf{%d}" % verif["n_checks"],
                 "\\textbf{%d}" % verif["n_fail"], "%.2e" % verif["worst_residual"]])
    names.append("tab_verify.tex")
    open(os.path.join(TABDIR, "tab_verify.tex"), "w").write(_table(
        "Independent-route numerical verification (src/verify\\_theory.py): checks, failures "
        "and largest absolute residual per group.", "tab:verify", "lrrr",
        ["Group", "Checks", "Fails", "Max residual"], rows, size="\\footnotesize"))

    # 9. simulation summary
    rows = [
        ["P1 threshold / attack", "A (PCG64)", "%d" % d["NcondPone"], "%.5f" % d["PoneDev"]],
        ["P2 posterior collapse", "A (PCG64)", "%d" % d["NcondPtwo"], "%.5f" % d["PtwoDev"]],
        ["P3 survival", "A (PCG64)", "%d" % d["NcondPthree"], "%.5f" % d["PthreeDev"]],
        ["P4(a) policy menu", "B (MT19937)", "%d" % d["NcondPfourA"], "%.3f" % d["PfourMenuDev"]],
        ["P4(b) tier thresholds", "B (MT19937)", "%d" % d["NcondPfourB"], "%.3f" % d["PfourTierDev"]],
        ["P5 partial adoption", "B (MT19937)", "%d" % d["NcondPfive"], "%.5f" % d["PfiveDev"]],
        ["\\textbf{total}", "both", "\\textbf{%d}" % d["NCond"], "--"],
    ]
    names.append("tab_sim_summary.tex")
    open(os.path.join(TABDIR, "tab_sim_summary.tex"), "w").write(_table(
        "Simulation summary: conditions per proposition, environment, and the largest absolute "
        "deviation between the simulated mean and the closed form (30 seeds per condition).",
        "tab:simsummary", "llrr",
        ["Block", "Environment", "Conditions", "Max abs. deviation"], rows, size="\\footnotesize"))

    # 10. key thresholds
    rows = [
        ["P1", "$t^{\\star}$, $\\alpha^{\\star}$, power", "%.4f, %.4f, %.4f" % (d["Tstar"], d["Fpr"], d["Power"])],
        ["P1", "$x_{\\min}$, $c_a^{\\rm crit}$, profit", "%.4f, %.1f, %.2f" % (d["Xmin"], d["Ccrit"], d["AttProfit"])],
        ["P1", "signal boundary $s_b$, prior boundary $\\pi_b$", "%.4f, %.4f" % (d["Sbound"], d["PiBound"])],
        ["P2", "$f$, $q$, $\\pi_c$", "%.4f, %.4f, %.4f" % (d["Falpha"], d["Qwm"], d["Pic"])],
        ["P2", "$\\sigma_c$, $\\pi_u$, $\\pi_c^{\\rm cred}$", "%.4f, %.4f, %.4f" % (d["Sigmac"], d["Piu"], d["Piccred"])],
        ["P3", "$\\beta_{\\min}$, $\\beta^{\\star}$, $\\beta_q$", "%.4f, %.4f, %.4f" % (d["Betamin"], d["Betastar"], d["Betaq"])],
        ["P3", "$M^{\\star}$, $C^{\\star}$, $H_{\\rm adopt}$", "%.4f, %.1f, %.1f" % (d["Missstar"], d["Coststar"], d["Hadopt"])],
        ["P4(a)", "$L_{NW}$, $L_{NC}$, $L_{WC}$", "%.1f, %.1f, %.1f" % (d["LNW"], d["LNC"], d["LWC"])],
        ["P4(a)", "$J_N$, $J_W$, $J_C$ at $L=\\WmL$", "%.2f, %.2f, %.2f" % (d["JN"], d["JW"], d["JC"])],
        ["P4(b)", "$Z$, $S_0$, $\\delta$", "%.4f, %.4f, %.4f" % (d["Z"], d["Szero"], d["Shift"])],
        ["P5", "$q_u$, $q_s$, $q_{\\rm cred}$", "%.4f, %.4f, %.4f" % (d["Qu"], d["Qs"], d["Qcred"])],
        ["P5", "$a_{\\min}$, $a_{\\rm bad}$, $a_{\\rm switch}$", "%.4f, %.4f, %.4f" % (d["Amin"], d["Abad"], d["Aswitch"])],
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
             "% Study 23 macros. Every value resolves to results/watermark_results.json,",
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

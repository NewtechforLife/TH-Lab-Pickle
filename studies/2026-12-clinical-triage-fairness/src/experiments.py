"""Condition registry, per-condition runner and deterministic merge for Study 26.

Two independent CPU environments:

  * environment A (env_triage, numpy PCG64) — continuous-score simulation:
    P1 alert fatigue, P3 risk-stratified triage ladder and P4 physician review budget;
  * environment B (env_clinic, numpy RandomState / MT19937) — discrete-evidence
    simulation: P2 two-group equity gap and P5 noisy re-review.

Every condition has one explicit seed (SEED_BASE + SEED_STRIDE * index, with
SEED_STRIDE = 1000 so the 30-replicate streams of adjacent conditions never overlap)
and one resumable JSON part under results/parts/.  Every part records code, condition
and payload SHA-256 (part_sha256); code_sha256 is the AST-normalized hash of
src/code_hash.py (docstrings/comments ignored).  --merge, --check and the number audit
refuse stale or edited parts.

Usage:
    python3 src/experiments.py                 # run missing conditions
    python3 src/experiments.py --force         # re-run every condition
    python3 src/experiments.py --only p1       # one prefix
    python3 src/experiments.py --merge         # merge -> results/triage_results.json
    python3 src/experiments.py --check         # provenance check only
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from typing import Dict, List

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import theory as th            # noqa: E402
import env_triage as en        # noqa: E402
import env_clinic as ek        # noqa: E402
from code_hash import code_hashes_normalized, bundle_sha256  # noqa: E402

PARTS = os.path.join(ROOT, "results", "parts")
RESULTS = os.path.join(ROOT, "results", "triage_results.json")
SEED_BASE = 2026122601
SEED_STRIDE = 1000
N_SEEDS = 30
B_BOOT = 2000

CONSTANTS = {"N_SEEDS": N_SEEDS, "B_BOOT": B_BOOT, "SEED_STRIDE": SEED_STRIDE,
             "M_ALERT": en.M_ALERT, "M_LADDER": en.M_LADDER, "M_REVIEW": en.M_REVIEW,
             "M_PAT": ek.M_PAT, "M_EVID": ek.M_EVID}

CODE_FILES = ("theory.py", "env_triage.py", "env_clinic.py", "experiments.py")


def code_hashes() -> Dict[str, str]:
    return code_hashes_normalized(HERE, CODE_FILES)


def code_sha256() -> str:
    return bundle_sha256(code_hashes())


def run_constants() -> Dict:
    return {"N_SEEDS": N_SEEDS, "B_BOOT": B_BOOT, "SEED_BASE": SEED_BASE,
            "SEED_STRIDE": SEED_STRIDE, "CONSTANTS": CONSTANTS}


def _jsonable(o):
    if isinstance(o, th.Params):
        d = asdict(o)
        d["__params__"] = True
        return d
    if isinstance(o, dict):
        return {k: _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, float) and not math.isfinite(o):
        return None
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def _canonical(obj) -> str:
    return json.dumps(_jsonable(obj), sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False)


def condition_sha256(c: Dict) -> str:
    blob = json.dumps({"id": c["id"], "kind": c["kind"], "hyper": _jsonable(c["hyper"]),
                       "theory": _jsonable(c["theory"]), "seed": c["seed"],
                       "n_seeds": N_SEEDS, "constants": run_constants()},
                      sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def provenance(c: Dict) -> Dict:
    return {"code_sha256": code_sha256(), "code_files": code_hashes(),
            "condition_sha256": condition_sha256(c), "constants": run_constants()}


def part_content_sha256(part: Dict) -> str:
    clone = json.loads(json.dumps({k: v for k, v in part.items() if k != "part_sha256"}))
    prov = dict(clone.get("provenance") or {})
    prov.pop("part_sha256", None)
    clone["provenance"] = prov
    blob = json.dumps(clone, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


def part_problems(part: Dict, c: Dict) -> List[str]:
    probs: List[str] = []
    cid = c["id"]
    want = provenance(c)
    got = part.get("provenance") or {}
    if got.get("code_sha256") != want["code_sha256"]:
        probs.append("part %s was produced by different code" % cid)
    elif got.get("condition_sha256") != want["condition_sha256"]:
        probs.append("part %s was produced for a different condition" % cid)
    elif got.get("condition_sha256") != condition_sha256(part):
        probs.append("part %s condition hash does not match its own hyper/theory/seed" % cid)
    elif (part.get("seed") != c["seed"]
          or _canonical(part.get("hyper")) != _canonical(c["hyper"])
          or _canonical(part.get("theory")) != _canonical(c["theory"])):
        probs.append("part %s hyper/theory/seed differ from the condition registry" % cid)
    elif got.get("part_sha256") != part_content_sha256(part):
        probs.append("part %s content hash mismatch (meas/hyper modified after the run)" % cid)
    return probs


def provenance_problems() -> List[str]:
    probs: List[str] = []
    conds = build_conditions()
    ids = {c["id"] for c in conds}
    if not os.path.isdir(PARTS):
        return ["results/parts missing"]
    for fn in sorted(os.listdir(PARTS)):
        if fn.endswith(".json") and fn[:-5] not in ids:
            probs.append("stale part not in the registry: %s" % fn[:-5])
    for c in conds:
        path = os.path.join(PARTS, c["id"] + ".json")
        if not os.path.isfile(path):
            probs.append("missing part: %s" % c["id"])
            continue
        with open(path) as fh:
            part = json.load(fh)
        probs.extend(part_problems(part, c))
    return probs


def _bootstrap(raw: Dict[str, np.ndarray], B: int = B_BOOT, boot_seed: int = 7) -> Dict:
    arrs = {k: np.asarray(v, dtype=float) for k, v in raw.items()}
    n = len(next(iter(arrs.values())))
    rng = np.random.default_rng(boot_seed)
    idx = rng.integers(0, n, size=(B, n))
    out: Dict[str, Dict] = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)
        for k, a in arrs.items():
            mean = float(np.mean(a))
            means = a[idx].mean(axis=1)
            out[k] = {"mean": mean, "lo": float(np.percentile(means, 2.5)),
                      "hi": float(np.percentile(means, 97.5)), "seed": a.tolist()}
    return out


# ---------------------------------------------------------------------------
# theory blocks
# ---------------------------------------------------------------------------
def _p1_theory(L: float, p: float, beta: float, c: float, kappa: float,
               phi: float) -> Dict:
    z = th.p1_z(L, p, beta, c)
    ts = th.p1_t_star(L, p, beta, c)
    tcap = th.p1_t_cap(p, kappa)
    topt = th.p1_t_opt(L, p, beta, c, kappa)
    nb = th.p1_nb(L, p, beta, c, kappa)
    survives = nb > phi
    t_use = topt if survives else 60.0
    return {"z": float(z), "t_star": float(ts), "t_cap": float(tcap),
            "t_opt": float(topt), "cost_star": float(th.p1_cost_star(L, p, beta, c)),
            "cost_opt": float(th.p1_cost_opt(L, p, beta, c, kappa)),
            "cost_zero": float(c * (1.0 - p)),
            "nb": float(nb), "nb_unconstrained": float(th.p1_nb_unconstrained(L, p, beta, c)),
            "nb_binding": float(th.p1_nb_binding(L, p, beta, c, kappa)),
            "kappa_star": float(th.p1_kappa_star(L, p, beta, c)),
            "binds": 1.0 if th.p1_capacity_binds(L, p, beta, c, kappa) else 0.0,
            "phi": float(phi), "survives": 1.0 if survives else 0.0,
            "t_use": float(t_use), "cost_selected": float(th.p1_cost(L, p, beta, c, t_use)),
            "fnr_sel": float(1.0 - math.exp(-beta * t_use)),
            "fpr_sel": float(math.exp(-t_use)),
            "tpr_sel": float(math.exp(-beta * t_use)),
            "fnr_opt": float(1.0 - math.exp(-beta * topt)),
            "fpr_opt": float(math.exp(-topt)),
            "tpr_opt": float(math.exp(-beta * topt))}


def _p2_theory(piV: float, pM: float, pV: float, beta: float, L: float, c: float,
               delta: float) -> Dict:
    kv = th.p2_kappa_V(beta, delta)
    zM = th.p2_group_z(L, pM, beta, c, 1.0)
    zV = th.p2_group_z(L, pV, beta, c, kv)
    tM = th.p2_t_group(L, pM, beta, c, 1.0)
    tV = th.p2_t_group(L, pV, beta, c, kv)
    tbar = th.p2_t_bar(L, beta, c, piV, pM, pV, delta)
    cm = th.p2_cost_group_star(L, pM, beta, c, 1.0)
    cv = th.p2_cost_group_star(L, pV, beta, c, kv)
    sep = (1.0 - piV) * cm + piV * cv
    common = th.p2_common_cost_star(L, beta, c, piV, pM, pV, delta)
    tbe = th.p2_t_be_V(L, pV, beta, c, delta)
    nbv_bar = th.p2_nb_V(L, pV, beta, c, delta, tbar)
    return {"kappaV": float(kv), "zM": float(zM), "zV": float(zV),
            "tM": float(tM), "tV": float(tV), "t_bar": float(tbar),
            "t_eq_V": float(th.p2_t_equal_fnr(tM, delta)),
            "residual_gap": float(th.p2_residual_gap(tM, beta, delta)),
            "fnrM_bar": float(1.0 - math.exp(-beta * tbar)),
            "fnrV_bar": float(1.0 - kv * math.exp(-beta * tbar)),
            "gap_bar": float(th.p2_fnr_gap(beta, delta, tbar)),
            "gap_zero": float(1.0 - kv),
            "fnrM_sep": float(1.0 - math.exp(-beta * tM)),
            "fnrV_sep": float(1.0 - kv * math.exp(-beta * tV)),
            "cm": float(cm), "cv": float(cv), "sep_cost": float(sep),
            "common_cost": float(common), "cost_diff": float(common - sep),
            "t_be_V": float(tbe), "nb_V_bar": float(nbv_bar),
            "nb_V_star": float(th.p2_nb_V(L, pV, beta, c, delta, tV)),
            "participates_bar": 1.0 if nbv_bar > 0.0 else 0.0,
            "pbar": float(th.p2_pbar(piV, pM, pV)),
            "peff": float(th.p2_peff(piV, pM, pV, kv)),
            "z_bar": float(th.p2_z_bar(L, beta, c, piV, pM, pV, delta)),
            "fpr_bar": float(math.exp(-tbar)),
            "cost_M_bar": float(th.p2_cost_group(L, pM, beta, c, 1.0, tbar)),
            "cost_V_bar": float(th.p2_cost_group(L, pV, beta, c, kv, tbar)),
            "cost_M_sep": float(cm), "cost_V_sep": float(cv)}


def _p3_theory(L: float, cn: float, sn: float, cp: float, sp: float, cd: float) -> Dict:
    t3 = th.p3_thresholds(L, cn, sn, cp, sp, cd)
    lad = th.p3_ladder(L, cn, sn, cp, sp, cd)
    ec = th.p3_envelope_conditions(L, cn, sn, cp, sp, cd)
    shares = list(lad["shares"])
    out = {"rho1": float(t3["rho1"]), "rho2": float(t3["rho2"]), "rho3": float(t3["rho3"]),
           "r01": float(t3["r01"]), "r12": float(t3["r12"]), "r23": float(t3["r23"]),
           "r02": float(ec["r02"]), "r13": float(ec["r13"]),
           "order_valid": 1.0 if th.p3_order_valid(L, cn, sn, cp, sp, cd) else 0.0,
           "n_active": int(len(lad["active"])), "active": [int(i) for i in lad["active"]],
           "cuts": [float(x) for x in lad["cuts"]],
           "shares": [float(x) for x in shares],
           "pop_cost": float(lad["pop_cost"]),
           "all_four": 1.0 if lad["all_four"] else 0.0,
           "nurse_on_envelope": 1.0 if lad["nurse_on_envelope"] else 0.0,
           "phys_on_envelope": 1.0 if lad["phys_on_envelope"] else 0.0,
           "icer_order_nurse": 1.0 if lad["icer_order_nurse"] else 0.0,
           "icer_order_phys": 1.0 if lad["icer_order_phys"] else 0.0}
    for k in range(4):
        out["band_share_%d" % k] = float(shares[k]) if k < len(shares) else 0.0
    return out


def _p4_theory(L: float, n, p, v, gamma: float, B: float) -> Dict:
    H = th.p4_harm(L, n, p, v)
    xs = th.p4_x(H, gamma)
    mu = th.p4_mu(xs, gamma, B)
    muc = th.p4_mu_closed(xs, gamma, B)
    act = th.p4_active(xs, mu)
    e = [th.p4_effort(x, mu, gamma) for x in xs]
    res_i = [H[i] * math.exp(-gamma * e[i]) for i in range(len(H))]
    htot = sum(H)
    r_wf = th.p4_residual(xs, H, mu, gamma)
    r_eq = th.p4_benchmark_equal(H, gamma, B)
    r_prop = th.p4_benchmark_proportional(H, n, gamma, B)
    r_prio = th.p4_benchmark_priority(H, n, gamma, B)
    lead = th.p4_leader(xs)
    e_lead = e[lead]
    e_last = e[-1]
    return {"H": [float(x) for x in H], "x": [float(x) for x in xs],
            "mu": float(mu), "mu_closed": float(muc),
            "active": [int(i) for i in act], "n_active": int(len(act)),
            "e": [float(x) for x in e], "residual_i": [float(x) for x in res_i],
            "H_total": float(htot),
            "residual": float(r_wf), "prevented": float(htot - r_wf),
            "prevented_share": float((htot - r_wf) / htot),
            "R_eq": float(r_eq), "R_prop": float(r_prop), "R_prio": float(r_prio),
            "prevented_eq": float(htot - r_eq),
            "prevented_prio": float(htot - r_prio),
            "red_vs_equal": float((r_eq - r_wf) / r_eq),
            "red_vs_prio": float((r_prio - r_wf) / r_prio),
            "red_vs_prop": float((r_prop - r_wf) / r_prop),
            "gain_vs_equal_base": float((r_eq - r_wf) / htot),
            "gain_vs_prio_base": float((r_prio - r_wf) / htot),
            "leader": int(lead),
            "ratio_leader_last": float(th.p4_ratio_leader_last(xs)),
            "e_leader_last": float(e_lead / e_last) if e_last > 0 else 0.0,
            "e_leader": float(e_lead), "e_last": float(e_last),
            "budget_used": float(th.p4_budget_used(xs, mu, gamma))}


def _p5_theory(p: float, L: float, W: float, k: float, delta: float, kappa: float,
               h: float, rho: float, endog: int,
               delta_policy_override: float | None) -> Dict:
    dmax = th.p5_delta_max(p, L, W, k)
    dmax_b = th.p5_delta_max_believed(p, L, W, k, rho)
    eff_true = th.p5_effective(p, L, W, k, delta)
    eff_bel = (k < p * L) and (delta < dmax_b)
    qs = th.p5_q_star(p, W, kappa, h)
    gstar = th.p5_G_at_qstar(p, L, W, kappa, h)
    hcol = th.p5_h_col(p, L, W, kappa)
    y2 = th.p5_h_col_y(p, L, W)
    dq = th.p5_delta_of_q(qs, kappa)
    if endog:
        survives = (h < hcol) and (gstar > 0.0) and (qs > 0.0)
        delta_true = dq
        alpha = dq if survives else 0.0
        k_charge = h * qs if survives else 0.0
        tpr = 1.0 if survives else 0.0
        cost_policy = (1.0 - p) * W * dq + h * qs if survives else p * L
    else:
        delta_true = delta
        if delta_policy_override is not None:
            alpha = float(delta_policy_override)
        else:
            alpha = delta if eff_bel else 0.0
        k_charge = k if alpha > 0.0 else 0.0
        tpr = th.p5_tpr(alpha, delta_true) if alpha > 0.0 else 0.0
        cost_policy = p * (1.0 - tpr) * L + (1.0 - p) * alpha * W + k_charge
        survives = alpha > 0.0
    return {"delta_max": float(dmax), "delta_max_believed": float(dmax_b),
            "bias_width": float(dmax - dmax_b),
            "effective_true": 1.0 if eff_true else 0.0,
            "effective_believed": 1.0 if eff_bel else 0.0,
            "underreview_band": 1.0 if (eff_true and not eff_bel and not endog
                                        and delta_policy_override is None) else 0.0,
            "q_star": float(qs), "G_star": float(gstar),
            "h_col": float(hcol), "y2": float(y2), "delta_q": float(dq),
            "endog": int(endog), "survives": 1.0 if survives else 0.0,
            "delta_true": float(delta_true), "alpha": float(alpha),
            "k_charge": float(k_charge), "tpr_policy": float(tpr),
            "fpr_policy": float(alpha), "cost_policy": float(cost_policy),
            "benefit_policy": float(p * L - cost_policy),
            "cost_no": float(p * L),
            "benefit_at_delta": float(th.p5_benefit(p, L, W, k, delta)),
            "overconf_benefit": float(th.p5_overconfident_benefit(
                p, L, W, k, float(delta_policy_override), delta))
            if delta_policy_override is not None else 0.0}


# ---------------------------------------------------------------------------
# condition registry
# ---------------------------------------------------------------------------
def build_conditions() -> List[Dict]:
    P = th.P
    conds: List[Dict] = []

    # ---- P1: alert fatigue (environment A) ---------------------------------
    b1 = (P.L1, P.p1, P.beta1, P.c1, P.kappa1, P.phi1)
    p1 = [
        ("p1_base", b1),
        ("p1_p002", (b1[0], 0.02, *b1[2:])),
        ("p1_p010", (b1[0], 0.10, *b1[2:])),
        ("p1_p020", (b1[0], 0.20, *b1[2:])),
        ("p1_L50", (50.0, *b1[1:])),
        ("p1_L200", (200.0, *b1[1:])),
        ("p1_c3", (b1[0], b1[1], b1[2], 3.0, *b1[4:])),
        ("p1_c12", (b1[0], b1[1], b1[2], 12.0, *b1[4:])),
        ("p1_beta03", (b1[0], b1[1], 0.3, *b1[3:])),
        ("p1_beta07", (b1[0], b1[1], 0.7, *b1[3:])),
        ("p1_beta085", (b1[0], b1[1], 0.85, *b1[3:])),
        ("p1_kappa005", (*b1[:4], 0.05, b1[5])),
        ("p1_kappa025", (*b1[:4], 0.25, b1[5])),
        ("p1_kappa060", (*b1[:4], 0.60, b1[5])),
        ("p1_phi105", (*b1[:5], 1.05)),
        ("p1_phi110", (*b1[:5], 1.10)),
        ("p1_phi050", (b1[0], b1[1], b1[2], b1[3], 0.05, 0.50)),
        ("p1_mixA", (150.0, 0.08, 0.4, 5.0, 0.10, 0.5)),
        ("p1_mixB", (80.0, 0.03, 0.6, 4.0, 0.15, 0.4)),
        ("p1_mixC", (120.0, 0.12, 0.3, 8.0, 0.06, 0.6)),
        ("p1_bfast", (100.0, 0.05, 0.8, 6.0, 0.12, 0.9)),
        ("p1_L300", (300.0, 0.05, 0.5, 6.0, 0.12, 0.9)),
    ]
    for cid, (L, p, beta, c, kappa, phi) in p1:
        t = _p1_theory(L, p, beta, c, kappa, phi)
        hyper = {"L": float(L), "p": float(p), "beta": float(beta), "c": float(c),
                 "kappa": float(kappa), "phi": float(phi), "t_use": t["t_use"]}
        conds.append({"id": cid, "kind": "p1", "group": "P1", "hyper": hyper, "theory": t})

    # ---- P2: two-group equity gap (environment B) -------------------------
    b2 = (P.piV2, P.pM2, P.pV2, P.beta2, P.L2, P.c2, P.delta2)
    p2 = [
        ("p2_base", b2),
        ("p2_noise00", (*b2[:6], 0.0)),
        ("p2_noise05", (*b2[:6], 0.5)),
        ("p2_noise10", (*b2[:6], 1.0)),
        ("p2_noise20", (*b2[:6], 2.0)),
        ("p2_noise25", (*b2[:6], 2.5)),
        ("p2_prevM10", (b2[0], 0.10, *b2[2:])),
        ("p2_prevM03", (b2[0], 0.03, *b2[2:])),
        ("p2_prevV10", (b2[0], b2[1], 0.10, *b2[3:])),
        ("p2_prevV03", (b2[0], b2[1], 0.03, *b2[3:])),
        ("p2_pi05", (0.5, *b2[1:])),
        ("p2_pi01", (0.1, *b2[1:])),
        ("p2_beta03", (*b2[:3], 0.3, *b2[4:])),
        ("p2_beta07", (*b2[:3], 0.7, *b2[4:])),
        ("p2_L50", (*b2[:4], 50.0, *b2[5:])),
        ("p2_L200", (*b2[:4], 200.0, *b2[5:])),
        ("p2_c3", (*b2[:5], 3.0, b2[6])),
        ("p2_c12", (*b2[:5], 12.0, b2[6])),
        ("p2_mixA", (0.1, 0.04, 0.09, 0.4, 120.0, 5.0, 1.0)),
        ("p2_mixB", (0.3, 0.08, 0.05, 0.6, 80.0, 4.0, 2.0)),
    ]
    for cid, (piV, pM, pV, beta, L, c, delta) in p2:
        t = _p2_theory(piV, pM, pV, beta, L, c, delta)
        hyper = {"piV": float(piV), "pM": float(pM), "pV": float(pV), "beta": float(beta),
                 "L": float(L), "c": float(c), "delta": float(delta),
                 "t_bar": t["t_bar"], "tM": t["tM"], "tV": t["tV"]}
        conds.append({"id": cid, "kind": "p2", "group": "P2", "hyper": hyper, "theory": t})

    # ---- P3: triage ladder (environment A) --------------------------------
    b3 = (P.L3, P.cn3, P.sn3, P.cp3, P.sp3, P.cd3)
    p3 = [
        ("p3_base", b3),
        ("p3_L100", (100.0, *b3[1:])),
        ("p3_L400", (400.0, *b3[1:])),
        ("p3_cn8", (b3[0], 8.0, *b3[2:])),
        ("p3_cn24", (b3[0], 24.0, *b3[2:])),
        ("p3_sn05", (b3[0], b3[1], 0.5, *b3[3:])),
        ("p3_sn07", (b3[0], b3[1], 0.7, *b3[3:])),
        ("p3_cp30", (b3[0], b3[1], b3[2], 30.0, *b3[4:])),
        ("p3_cp48", (b3[0], b3[1], b3[2], 48.0, *b3[4:])),
        ("p3_sp095", (b3[0], b3[1], b3[2], b3[3], 0.95, b3[5])),
        ("p3_sp080", (b3[0], b3[1], b3[2], b3[3], 0.80, b3[5])),
        ("p3_cd40", (*b3[:5], 40.0)),
        ("p3_cd80", (*b3[:5], 80.0)),
        ("p3_cn8_sp095", (b3[0], 8.0, b3[2], b3[3], 0.95, b3[5])),
        ("p3_cn8_sn08_cp50", (b3[0], 8.0, 0.8, 50.0, 0.9, b3[5])),
        ("p3_mixA", (300.0, 20.0, 0.65, 55.0, 0.92, 80.0)),
        ("p3_mixB", (150.0, 10.0, 0.55, 30.0, 0.85, 42.0)),
        ("p3_mixC", (250.0, 18.0, 0.6, 36.0, 0.9, 50.0)),
        ("p3_L50", (50.0, *b3[1:])),
        ("p3_L600", (600.0, *b3[1:])),
        ("p3_cn20_sn065", (b3[0], 20.0, 0.65, b3[3], b3[4], b3[5])),
        ("p3_cp35_sp085", (b3[0], b3[1], b3[2], 35.0, 0.85, b3[5])),
    ]
    for cid, (L, cn, sn, cp, sp, cd) in p3:
        t = _p3_theory(L, cn, sn, cp, sp, cd)
        hyper = {"L": float(L), "cn": float(cn), "sn": float(sn), "cp": float(cp),
                 "sp": float(sp), "cd": float(cd), "active": t["active"],
                 "cuts": t["cuts"], "n_active": t["n_active"]}
        conds.append({"id": cid, "kind": "p3", "group": "P3", "hyper": hyper, "theory": t})

    # ---- P4: physician review budget (environment A) ----------------------
    b4 = (P.L4, tuple(P.n4), tuple(P.p4), tuple(P.v4), P.gamma4, P.B4)
    p4 = [
        ("p4_base", b4),
        ("p4_B20", (*b4[:5], 20.0)),
        ("p4_B41", (*b4[:5], 41.0)),
        ("p4_B42", (*b4[:5], 42.0)),
        ("p4_B47", (*b4[:5], 47.0)),
        ("p4_B48", (*b4[:5], 48.0)),
        ("p4_B100", (*b4[:5], 100.0)),
        ("p4_B188", (*b4[:5], 188.0)),
        ("p4_B190", (*b4[:5], 190.0)),
        ("p4_B400", (*b4[:5], 400.0)),
        ("p4_B465", (*b4[:5], 465.0)),
        ("p4_B470", (*b4[:5], 470.0)),
        ("p4_gam005", (*b4[:4], 0.005, b4[5])),
        ("p4_gam02", (*b4[:4], 0.02, b4[5])),
        ("p4_vone", (b4[0], b4[1], b4[2], (1.0, 1.0, 1.0, 1.0, 1.0), b4[4], b4[5])),
        ("p4_L50", (50.0, *b4[1:])),
        ("p4_L200", (200.0, *b4[1:])),
        ("p4_flatn", (b4[0], (500.0,) * 5, b4[2], b4[3], b4[4], b4[5])),
        ("p4_highrisk", (b4[0], b4[1], (0.002, 0.008, 0.03, 0.06, 0.10), b4[3], b4[4], b4[5])),
        ("p4_lowrisk", (b4[0], b4[1], (0.0005, 0.002, 0.01, 0.02, 0.03), b4[3], b4[4], b4[5])),
        ("p4_bigv", (b4[0], b4[1], b4[2], (1.0, 1.0, 1.2, 2.0, 4.0), b4[4], b4[5])),
        ("p4_mixA", (120.0, (900.0, 500.0, 300.0, 100.0, 40.0),
                     (0.002, 0.006, 0.03, 0.05, 0.08), (1.0, 1.1, 1.3, 1.8, 2.5), 0.012, 150.0)),
        ("p4_mixB", (80.0, (1200.0, 400.0, 200.0, 100.0, 20.0),
                     (0.003, 0.010, 0.02, 0.045, 0.09), (1.0, 1.0, 1.5, 1.5, 2.0), 0.008, 90.0)),
    ]
    for cid, (L, n, p, v, gamma, B) in p4:
        t = _p4_theory(L, n, p, v, gamma, B)
        hyper = {"L": float(L), "n": [float(x) for x in n], "p": [float(x) for x in p],
                 "v": [float(x) for x in v], "gamma": float(gamma), "B": float(B),
                 "e": t["e"], "mu": t["mu"]}
        conds.append({"id": cid, "kind": "p4", "group": "P4", "hyper": hyper, "theory": t})

    # ---- P5: noisy re-review (environment B) ------------------------------
    # (p, L, W, k, delta, kappa, h, rho, endog, delta_policy_override)
    b5 = (P.p5, P.L5, P.W5, P.k5, P.delta5, P.kappa5, P.h5, 1.0, 0, None)
    p5 = [
        ("p5_base", b5),
        ("p5_delta005", (*b5[:4], 0.05, *b5[5:])),
        ("p5_delta010", (*b5[:4], 0.10, *b5[5:])),
        ("p5_delta016", (*b5[:4], 0.16, *b5[5:])),
        ("p5_delta020", (*b5[:4], 0.20, *b5[5:])),
        ("p5_p002", (0.02, *b5[1:])),
        ("p5_p010", (0.10, *b5[1:])),
        ("p5_L50", (b5[0], 50.0, *b5[2:])),
        ("p5_L200", (b5[0], 200.0, *b5[2:])),
        ("p5_W15", (*b5[:2], 15.0, *b5[3:])),
        ("p5_W40", (*b5[:2], 40.0, *b5[3:])),
        ("p5_k05", (*b5[:3], 0.5, *b5[4:])),
        ("p5_k2", (*b5[:3], 2.0, *b5[4:])),
        ("p5_h05", (*b5[:6], 0.5, *b5[7:])),
        ("p5_h12", (*b5[:6], 1.2, *b5[7:])),
        ("p5_h13", (*b5[:6], 1.3, *b5[7:])),
        ("p5_gam05", (*b5[:5], 0.5, *b5[6:])),
        ("p5_gam20", (*b5[:5], 2.0, *b5[6:])),
        ("p5_bias50", (*b5[:7], 0.5, *b5[8:])),
        ("p5_bias80", (*b5[:7], 0.8, *b5[8:])),
        ("p5_overclaim", (*b5[:4], 0.25, *b5[5:8], 0, 0.10)),
    ]
    # make the endogenous-effort conditions explicit (h05, h12, h13, gam05, gam20)
    endog_ids = {"p5_h05", "p5_h12", "p5_h13", "p5_gam05", "p5_gam20"}
    p5 = [(cid, (t[0], t[1], t[2], t[3], t[4], t[5], t[6], t[7],
                 1 if cid in endog_ids else t[8], t[9])) for cid, t in p5]
    for cid, (p, L, W, k, delta, kappa, h, rho, endog, override) in p5:
        t = _p5_theory(p, L, W, k, delta, kappa, h, rho, endog, override)
        hyper = {"p": float(p), "L": float(L), "W": float(W), "k": float(k),
                 "delta": float(delta), "kappa": float(kappa), "h": float(h),
                 "rho": float(rho), "endog": int(endog),
                 "delta_policy_override": (None if override is None else float(override)),
                 "alpha": t["alpha"], "k_charge": t["k_charge"]}
        conds.append({"id": cid, "kind": "p5", "group": "P5", "hyper": hyper, "theory": t})

    for i, c in enumerate(conds):
        c["seed"] = SEED_BASE + SEED_STRIDE * i
    return conds


def _run_condition(c: Dict) -> Dict:
    kind = c["kind"]
    h = c["hyper"]
    t = c["theory"]
    seed = c["seed"]
    raw: Dict[str, list] = {}
    if kind == "p1":
        rows = [en.run_alert(h["L"], h["p"], h["beta"], h["c"], h["t_use"], seed + s)
                for s in range(N_SEEDS)]
        raw = {k: [r[k] for r in rows] for k in ("cost", "fnr", "fpr", "tpr", "alert_rate")}
    elif kind == "p2":
        rows = [ek.run_two_group(h["pM"], h["pV"], h["piV"], h["beta"], h["L"], h["c"],
                                 h["delta"], h["t_bar"], seed + s) for s in range(N_SEEDS)]
        rows_s = [ek.run_two_group(h["pM"], h["pV"], h["piV"], h["beta"], h["L"], h["c"],
                                   h["delta"], h["tM"], seed + 100000 + s, t_V=h["tV"])
                  for s in range(N_SEEDS)]
        for k in ("cost_total", "fnr_M", "fnr_V", "fpr_M", "fpr_V", "cost_M", "cost_V"):
            raw["c_" + k] = [r[k] for r in rows]
            raw["s_" + k] = [r[k] for r in rows_s]
    elif kind == "p3":
        rows = [en.run_ladder(h["L"], h["cn"], h["sn"], h["cp"], h["sp"], h["cd"],
                              h["active"], h["cuts"], seed + s) for s in range(N_SEEDS)]
        raw = {k: [r[k] for r in rows]
               for k in ("pop_cost", "share_0", "share_1", "share_2", "share_3",
                         "miss_rate")}
    elif kind == "p4":
        rows = [en.run_review(h["n"], h["p"], h["v"], h["L"], h["gamma"], h["e"], seed + s)
                for s in range(N_SEEDS)]
        raw = {"harm_total": [r["harm_total"] for r in rows]}
        for i in range(5):
            raw["harm_%d" % i] = [r["harm_%d" % i] for r in rows]
    elif kind == "p5":
        rows = [ek.run_noisy_review(h["p"], h["L"], h["W"], t["delta_true"], h["alpha"],
                                    h["k_charge"], seed + s) for s in range(N_SEEDS)]
        raw = {k: [r[k] for r in rows] for k in ("tpr", "fpr", "cost", "escalate_rate")}
    else:
        raise ValueError(kind)
    meas = _bootstrap({k: np.array(v) for k, v in raw.items()})
    part = {"id": c["id"], "kind": kind, "group": c["group"], "seed": seed,
            "hyper": _jsonable(h), "theory": _jsonable(t), "meas": meas,
            "provenance": provenance(c)}
    part["provenance"]["part_sha256"] = part_content_sha256(part)
    return part


def _run_one(args) -> str:
    c, force = args
    path = os.path.join(PARTS, c["id"] + ".json")
    if os.path.exists(path) and not force:
        return "skip %s" % c["id"]
    part = _run_condition(c)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(part, fh, indent=1, ensure_ascii=False)
    return "done %s" % c["id"]


def merge() -> Dict:
    conds = build_conditions()
    merged = {"meta": {"study": "S26", "n_seeds": N_SEEDS, "b_boot": B_BOOT,
                       "seed_base": SEED_BASE, "seed_stride": SEED_STRIDE,
                       "constants": CONSTANTS,
                       "code_sha256": code_sha256(), "code_files": code_hashes(),
                       "n_conditions": len(conds),
                       "params": th.P.as_dict()},
              "conditions": {}}
    for c in conds:
        path = os.path.join(PARTS, c["id"] + ".json")
        with open(path) as fh:
            part = json.load(fh)
        probs = part_problems(part, c)
        if probs:
            raise SystemExit("merge refused: " + "; ".join(probs))
        merged["conditions"][c["id"]] = {
            "group": c["group"], "kind": c["kind"], "seed": c["seed"],
            "hyper": part["hyper"], "theory": part["theory"], "meas": part["meas"]}
    with open(RESULTS, "w", encoding="utf-8") as fh:
        json.dump(merged, fh, indent=1, ensure_ascii=False)
    return merged


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--only", default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--merge", action="store_true")
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    os.makedirs(PARTS, exist_ok=True)
    if args.merge:
        m = merge()
        print("merged %d conditions -> %s" % (len(m["conditions"]),
                                               os.path.relpath(RESULTS, ROOT)))
        return 0
    if args.check:
        probs = provenance_problems()
        print("provenance problems: %d" % len(probs))
        for p in probs:
            print("  ", p)
        return 1 if probs else 0
    conds = build_conditions()
    if args.only:
        conds = [c for c in conds if c["id"].startswith(args.only)]
    jobs = [(c, args.force) for c in conds]
    if args.workers > 1:
        with ProcessPoolExecutor(max_workers=args.workers) as ex:
            for msg in ex.map(_run_one, jobs):
                if not msg.startswith("skip"):
                    print(msg)
    else:
        for j in jobs:
            print(_run_one(j))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

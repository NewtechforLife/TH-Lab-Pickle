"""Condition registry, per-condition runner and deterministic merge for Study 27.

Two independent CPU environments:

  * environment A (env_dp, numpy PCG64) — continuous-mechanism simulation:
    P1 Gaussian privacy loss and averaged-answer MSE, P3 uniform exposure on the
    protection ladder, P4 binomial breach counts of the five release classes;
  * environment B (env_audit, numpy RandomState / MT19937) — discrete-event
    simulation: P2 Laplace group-mean errors, P5 noisy audit evidence and geometric
    detection delay.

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
    python3 src/experiments.py --merge         # merge -> results/dp_results.json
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
import env_dp as en            # noqa: E402
import env_audit as ek         # noqa: E402
from code_hash import code_hashes_normalized, bundle_sha256  # noqa: E402

PARTS = os.path.join(ROOT, "results", "parts")
RESULTS = os.path.join(ROOT, "results", "dp_results.json")
SEED_BASE = 2026122701
SEED_STRIDE = 1000
N_SEEDS = 30
B_BOOT = 2000

CONSTANTS = {"N_SEEDS": N_SEEDS, "B_BOOT": B_BOOT, "SEED_STRIDE": SEED_STRIDE,
             "M_P1": en.M_P1, "M_P1_MSE": en.M_P1_MSE, "M_P3": en.M_P3, "M_P4": en.M_P4,
             "M_P2": ek.M_P2, "M_P5": ek.M_P5}

CODE_FILES = ("theory.py", "env_dp.py", "env_audit.py", "experiments.py")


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
    if isinstance(o, bool):
        return o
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
def _p1_theory(rho: float, delta: float, eps_tot: float, u: float, alpha: float,
               w: float) -> Dict:
    n_max = th.p1_n_max(eps_tot, rho, delta)
    n_simple = th.p1_n_simple(eps_tot, rho, delta)
    eps_star = th.p1_eps_star(u, alpha, w)
    eps_opt = th.p1_eps_opt(eps_tot, u, alpha, w)
    n_star = th.p1_n_star(eps_tot, rho, delta, u, alpha, w)
    eps_used = th.p1_eps_n(rho, delta, n_star) if n_star > 0 else 0.0
    return {"c": float(th.p1_c(delta)), "eps_query": float(th.p1_eps_query(rho, delta)),
            "n_max": int(n_max), "n_simple": int(n_simple),
            "ratio_nmax": float(n_max / n_simple) if n_simple > 0 else 0.0,
            "eps_star": float(eps_star), "eps_opt": float(eps_opt),
            "cap_binds": 1.0 if th.p1_cap_binds(eps_tot, u, alpha, w) else 0.0,
            "n_star": int(n_star), "eps_used": float(eps_used),
            "tail": float(th.p1_tail(n_star, rho, delta, eps_used)) if n_star > 0 else 0.0,
            "q95": float(th.p1_quantile(n_star, rho, 0.95)) if n_star > 0 else 0.0,
            "mse": float(th.p1_mse(rho, n_star)) if n_star > 0 else 0.0,
            "marginal": float(th.p1_marginal(rho, delta, n_max)) if n_max > 0 else 0.0,
            "net_star": float(th.p1_net(eps_opt, u, alpha, w)) if eps_opt > 0 else 0.0,
            "net_tot": float(th.p1_net(eps_tot, u, alpha, w)),
            "var_nstar": float(2.0 * n_star * rho),
            "mean_nstar": float(-n_star * rho)}


def _p2_theory(N: float, pi: float, eps_tot: float, Rstar: float, tau: float) -> Dict:
    NV, NM = pi * N, (1.0 - pi) * N
    eV = th.p2_eps_star_V(pi, eps_tot)
    eM = th.p2_eps_star_M(pi, eps_tot)
    e_common = 0.5 * eps_tot
    e_safe_V = th.p2_eps_safe(NV, Rstar)
    e_safe_M = th.p2_eps_safe(NM, Rstar)
    e_safe_pop = th.p2_eps_safe(N, Rstar)
    eV_ad = th.p2_eps_V_adaptive(N, pi, eps_tot, Rstar, tau)
    eM_ad = eps_tot - eV_ad
    return {"N": float(N), "pi": float(pi), "NV": float(NV), "NM": float(NM),
            "epsV_star": float(eV), "epsM_star": float(eM),
            "errV_star": float(th.p2_err(NV, eV)), "errM_star": float(th.p2_err(NM, eM)),
            "err_common_V": float(th.p2_err(NV, e_common)),
            "err_common_M": float(th.p2_err(NM, e_common)),
            "ratio_common": float(th.p2_ratio_common(pi)),
            "gap_common": float(th.p2_gap_common(N, pi, eps_tot)),
            "eps_safe_V": float(e_safe_V), "eps_safe_M": float(e_safe_M),
            "eps_safe_pop": float(e_safe_pop),
            "eps_tot_crit": float(th.p2_eps_tot_crit(pi, N, Rstar)),
            "NV_crit": float(th.p2_NV_crit(pi, N, eps_tot, Rstar)),
            "riskV_star": float(th.p2_risk(NV, eV)),
            "riskV_adapt": float(th.p2_risk(NV, eV_ad)),
            "riskM_adapt": float(th.p2_risk(NM, eM_ad)),
            "risk_pop": float(th.p2_risk(N, eps_tot)),
            "breach_star": 1.0 if th.p2_breach(NV, eV, Rstar) else 0.0,
            "breach_adapt": 1.0 if th.p2_breach(NV, eV_ad, Rstar) else 0.0,
            "pop_safe": 1.0 if th.p2_risk(N, eps_tot) <= Rstar else 0.0,
            "eps_floor_V": float(th.p2_eps_floor(NV, tau)),
            "eps_floor_M": float(th.p2_eps_floor(NM, tau)),
            "eps_min": float(th.p2_eps_min(N, pi, tau)),
            "rho_min": float(th.p2_rho_min(pi)),
            "feasible": 1.0 if th.p2_feasible(N, pi, Rstar, tau) else 0.0,
            "epsV_adapt": float(eV_ad), "epsM_adapt": float(eM_ad),
            "errV_adapt": float(th.p2_err(NV, eV_ad)),
            "errM_adapt": float(th.p2_err(NM, eM_ad)),
            "q90_common_V": float(th.p2_err(NV, e_common) * math.log(10.0)),
            "q90_common_M": float(th.p2_err(NM, e_common) * math.log(10.0)),
            "q90_adapt_V": float(th.p2_err(NV, eV_ad) * math.log(10.0)),
            "q90_adapt_M": float(th.p2_err(NM, eM_ad) * math.log(10.0)),
            "tail_common_V": float(th.p2_tail(NV, e_common, tau)),
            "tail_adapt_V": float(th.p2_tail(NV, eV_ad, tau))}


def _p3_theory(L: float, a1: float, s1: float, a2: float, s2: float, a3: float,
               s3: float) -> Dict:
    t = th.p3_thresholds(L, a1, s1, a2, s2, a3, s3)
    ec = th.p3_envelope_conditions(L, a1, s1, a2, s2, a3, s3)
    lad = th.p3_ladder(L, a1, s1, a2, s2, a3, s3)
    out = dict(t)
    out.update(ec)
    out.update({"band_share_%d" % k: lad["shares"][k] for k in range(4)})
    out["pop_cost"] = lad["pop_cost"]
    out["active"] = lad["active"]
    out["n_active"] = len(lad["active"])
    out["bounds"] = lad["bounds"]
    out["n_bounds"] = len(lad["bounds"])
    return out


def _p4_theory(L: float, n, p, v, gamma: float, B: float, caps) -> Dict:
    H = th.p4_harm(L, n, p, v)
    x = th.p4_x(H, gamma)
    wf = th.p4_waterfill_capped(x, gamma, B, caps)
    eps = wf["eps"]
    res_i = th.p4_residual(H, gamma, eps)
    resid = sum(res_i)
    htot = sum(H)
    req = th.p4_req_equal(H, gamma, B, caps)
    rprop = th.p4_rprop(H, gamma, B)
    rprio = th.p4_rprio(H, gamma, B)
    leader = max(range(len(H)), key=lambda i: x[i])
    smallest = min(range(len(H)), key=lambda i: x[i])
    return {"harm": list(H), "x": list(x), "mu": float(wf["mu"]),
            "eps": list(eps), "active": list(wf["active"]), "capped": list(wf["capped"]),
            "n_active": len(wf["active"]), "n_capped": len(wf["capped"]),
            "residual_i": list(res_i), "residual": float(resid),
            "prevented": float(htot - resid), "prev_share": float((htot - resid) / htot),
            "h_total": float(htot),
            "req_equal": float(req), "rprop": float(rprop), "rprio": float(rprio),
            "red_eq": float((req - resid) / req),
            "gain_eq_base": float((req - resid) / htot),
            "red_prop": float((rprop - resid) / rprop),
            "red_prio": float((rprio - resid) / rprio),
            "gain_prop_base": float((rprop - resid) / htot),
            "leader": int(leader), "ratio_leader_min": float(x[leader] / x[smallest]),
            "e_leader_min": float(eps[leader] / eps[smallest]) if eps[smallest] > 0 else 0.0,
            "budget_used": float(sum(eps)),
            "budget_cap_sum": float(sum(caps))}


def _p5_theory(p: float, L: float, W: float, k: float, ell: float, delta: float,
               kappa: float, h: float, rho: float, delta_c: float,
               delta_t: float) -> Dict:
    dmax = th.p5_delta_max(p, L, W, k)
    worth = th.p5_audit_worth(p, L, W, k, delta)
    alpha = delta if worth else 0.0
    cost_pol = th.p5_cost(alpha, p, L, W, k, delta) if worth else float(p * L)
    f_star = th.p5_f_star(p, ell, k, W, delta)
    J_min = th.p5_J_min(p, ell, k, W, delta)
    dsw = th.p5_delta_sw(p, L, ell, W, k)
    worth_freq = J_min < p * L
    q_star = th.p5_q_star(h, kappa, W, p)
    H_min = th.p5_H_min(k, h, W, p, kappa)
    J_eff = 2.0 * math.sqrt(p * ell * H_min)
    h_col = th.p5_h_col(p, L, ell, k, W, kappa)
    dbel = th.p5_delta_max_bel(p, L, W, k, rho)
    over = th.p5_overconf(p, L, W, k, delta_c, delta_t)
    theta_pol = th.p5_theta(alpha, delta) if (delta > 0 and worth) else 0.0
    alpha_freq = delta if worth_freq else 0.0
    theta_freq = th.p5_theta(alpha_freq, delta) if (delta > 0 and worth_freq) else 0.0
    return {"delta_max": float(dmax), "worth": 1.0 if worth else 0.0,
            "alpha": float(alpha), "theta_policy": float(theta_pol),
            "alpha_freq": float(alpha_freq), "theta_freq": float(theta_freq),
            "fpr_policy": float(alpha), "cost_policy": float(cost_pol),
            "benefit_single": float(p * L - cost_pol),
            "f_star": float(f_star), "J_min": float(J_min),
            "worth_freq": 1.0 if worth_freq else 0.0,
            "cost_freq_policy": float(J_min if worth_freq else p * L),
            "delay_policy": float(1.0 / theta_freq) if theta_freq > 0 else 0.0,
            "delta_sw": float(dsw), "q_star": float(q_star), "H_min": float(H_min),
            "J_effort": float(J_eff), "worth_effort": 1.0 if J_eff < p * L else 0.0,
            "h_col": float(h_col) if math.isfinite(h_col) else None,
            "delta_max_bel": float(dbel), "bias_width": float(dmax - dbel),
            "over_theta": float(over["theta"]), "over_cost": float(over["cost"]),
            "over_benefit": float(over["benefit"]), "over_loss": float(over["loss"]),
            "loss_no_audit": float(p * L),
            "ratio_dsw_dmax": float(dsw / dmax) if dmax > 0 else 0.0}


# ---------------------------------------------------------------------------
# condition registry
# ---------------------------------------------------------------------------
def build_conditions() -> List[Dict]:
    P = th.P
    conds: List[Dict] = []

    # ---- P1: zCDP composition and utility-risk balance (environment A) -----
    b1 = (P.rho1, P.delta1, P.epsTot1, P.u1, P.alpha1, P.w1)
    p1 = [
        ("p1_base", b1),
        ("p1_epsT1", (*b1[:2], 1.0, *b1[3:])),
        ("p1_epsT2", (*b1[:2], 2.0, *b1[3:])),
        ("p1_epsT8", (*b1[:2], 8.0, *b1[3:])),
        ("p1_rho0002", (0.0002, *b1[1:])),
        ("p1_rho005", (0.005, *b1[1:])),
        ("p1_rho02", (0.02, *b1[1:])),
        ("p1_delta1e4", (b1[0], 1e-4, *b1[2:])),
        ("p1_delta1e2", (b1[0], 1e-2, *b1[2:])),
        ("p1_u5", (*b1[:3], 5.0, *b1[4:])),
        ("p1_u20", (*b1[:3], 20.0, *b1[4:])),
        ("p1_u18corner", (*b1[:3], 1.8, *b1[4:])),
        ("p1_alpha02", (*b1[:4], 0.2, b1[5])),
        ("p1_alpha10", (*b1[:4], 1.0, b1[5])),
        ("p1_w03", (*b1[:5], 0.3)),
        ("p1_w3", (*b1[:5], 3.0)),
        ("p1_mixA", (0.002, 1e-4, 2.5, 15.0, 0.4, 0.8)),
        ("p1_mixB", (0.0005, 5e-3, 1.2, 8.0, 0.8, 2.0)),
    ]
    for cid, (rho, delta, eps_tot, u, alpha, w) in p1:
        t = _p1_theory(rho, delta, eps_tot, u, alpha, w)
        hyper = {"rho": float(rho), "delta": float(delta), "eps_tot": float(eps_tot),
                 "u": float(u), "alpha": float(alpha), "w": float(w),
                 "n_star": t["n_star"]}
        conds.append({"id": cid, "kind": "p1", "group": "P1", "hyper": hyper, "theory": t})

    # ---- P2: majority-minority equity (environment B) ----------------------
    b2 = (P.N2, P.piV2, P.epsTot2, P.Rstar2, P.tau2)
    p2 = [
        ("p2_base", b2),
        ("p2_pi001", (b2[0], 0.01, *b2[2:])),
        ("p2_pi002", (b2[0], 0.002, *b2[2:])),
        ("p2_pi02", (b2[0], 0.02, *b2[2:])),
        ("p2_pi05", (b2[0], 0.05, *b2[2:])),
        ("p2_pi01", (b2[0], 0.10, *b2[2:])),
        ("p2_pi03", (b2[0], 0.30, *b2[2:])),
        ("p2_eps1", (*b2[:2], 1.0, *b2[3:])),
        ("p2_eps2", (*b2[:2], 2.0, *b2[3:])),
        ("p2_eps6", (*b2[:2], 6.0, *b2[3:])),
        ("p2_eps8", (*b2[:2], 8.0, *b2[3:])),
        ("p2_R05", (*b2[:3], 0.05, b2[4])),
        ("p2_R005", (*b2[:3], 0.005, b2[4])),
        ("p2_R02", (*b2[:3], 0.02, b2[4])),
        ("p2_tau005", (*b2[:4], 0.005)),
        ("p2_tau001", (*b2[:4], 0.001)),
        ("p2_tau050", (*b2[:4], 0.05)),
        ("p2_N50000", (50000.0, *b2[1:])),
        ("p2_N200000", (200000.0, *b2[1:])),
        ("p2_mixA", (80000.0, 0.01, 2.0, 0.02, 0.01)),
        ("p2_mixB", (120000.0, 0.003, 5.0, 0.02, 0.002)),
        ("p2_mixC", (40000.0, 0.02, 1.2, 0.05, 0.02)),
    ]
    for cid, (N, pi, eps_tot, Rstar, tau) in p2:
        t = _p2_theory(N, pi, eps_tot, Rstar, tau)
        hyper = {"N": float(N), "pi": float(pi), "eps_tot": float(eps_tot),
                 "Rstar": float(Rstar), "tau": float(tau),
                 "epsV_adapt": t["epsV_adapt"]}
        conds.append({"id": cid, "kind": "p2", "group": "P2", "hyper": hyper, "theory": t})

    # ---- P3: protection ladder (environment A) -----------------------------
    b3 = (P.L3, P.a1_3, P.s1_3, P.a2_3, P.s2_3, P.a3_3, P.s3_3)
    p3 = [
        ("p3_base", b3),
        ("p3_L50", (50.0, *b3[1:])),
        ("p3_L200", (200.0, *b3[1:])),
        ("p3_L400", (400.0, *b3[1:])),
        ("p3_L1000", (1000.0, *b3[1:])),
        ("p3_a1_4", (*b3[:1], 4.0, *b3[2:])),
        ("p3_a1_14", (*b3[:1], 14.0, *b3[2:])),
        ("p3_a2_14", (*b3[:3], 14.0, *b3[4:])),
        ("p3_a2_30", (*b3[:3], 30.0, *b3[4:])),
        ("p3_a3_28", (*b3[:5], 28.0, b3[6])),
        ("p3_a3_34", (*b3[:5], 34.0, b3[6])),
        ("p3_a3_50", (*b3[:5], 50.0, b3[6])),
        ("p3_s1_02", (*b3[:2], 0.20, *b3[3:])),
        ("p3_s1_045", (*b3[:2], 0.45, *b3[3:])),
        ("p3_s2_05", (*b3[:4], 0.50, *b3[5:])),
        ("p3_s2_08", (*b3[:4], 0.80, *b3[5:])),
        ("p3_s3_075", (*b3[:6], 0.75)),
        ("p3_s3_098", (*b3[:6], 0.98)),
        ("p3_cex1", (100.0, 8.0, 0.10, 22.0, 0.65, 30.0, 0.90)),
        ("p3_cex2", (100.0, 20.0, 0.40, 34.0, 0.60, 35.0, 0.80)),
        ("p3_mixA", (150.0, 6.0, 0.25, 18.0, 0.55, 32.0, 0.85)),
        ("p3_mixB", (80.0, 5.0, 0.35, 16.0, 0.70, 30.0, 0.92)),
    ]
    for cid, (L, a1, s1, a2, s2, a3, s3) in p3:
        t = _p3_theory(L, a1, s1, a2, s2, a3, s3)
        hyper = {"L": float(L), "a1": float(a1), "s1": float(s1), "a2": float(a2),
                 "s2": float(s2), "a3": float(a3), "s3": float(s3),
                 "active": t["active"], "n_active": t["n_active"]}
        conds.append({"id": cid, "kind": "p3", "group": "P3", "hyper": hyper, "theory": t})

    # ---- P4: capped water-filling across five classes (environment A) ------
    b4 = (P.L4, tuple(P.n), tuple(P.p), tuple(P.v), P.gamma4, P.B4, tuple(P.cap))
    free = (100.0,) * 5
    p4 = [
        ("p4_base", b4),
        ("p4_nocap", (*b4[:6], free)),
        ("p4_B5", (*b4[:5], 5.0, b4[6])),
        ("p4_B10", (*b4[:5], 10.0, b4[6])),
        ("p4_B30", (*b4[:5], 30.0, b4[6])),
        ("p4_gam02", (*b4[:4], 0.2, *b4[5:])),
        ("p4_gam10", (*b4[:4], 1.0, *b4[5:])),
        ("p4_L200", (200.0, *b4[1:])),
        ("p4_L5000", (5000.0, *b4[1:])),
        ("p4_vone", (b4[0], b4[1], b4[2], (1.0, 1.0, 1.0, 1.0, 1.0), *b4[4:])),
        ("p4_highrisk", (b4[0], b4[1], (0.005, 0.02, 0.06, 0.20, 0.50), *b4[3:])),
        ("p4_lowrisk", (b4[0], b4[1], (0.06, 0.08, 0.02, 0.06, 0.10), *b4[3:])),
        ("p4_bign", (b4[0], (5000.0, 3000.0, 1200.0, 600.0, 200.0), *b4[2:])),
        ("p4_flatn", (b4[0], (200.0,) * 5, *b4[2:])),
        ("p4_cap5_2", (*b4[:6], (8.0, 8.0, 8.0, 8.0, 2.0))),
        ("p4_mixA", (800.0, (400.0, 250.0, 150.0, 80.0, 30.0),
                     (0.03, 0.06, 0.05, 0.10, 0.25), (1.0, 1.2, 1.5, 2.0, 3.5),
                     0.4, 25.0, (7.0, 7.0, 7.0, 7.0, 5.0))),
        ("p4_mixB", (1500.0, (600.0, 200.0, 100.0, 50.0, 10.0),
                     (0.015, 0.07, 0.03, 0.15, 0.35), (1.0, 1.0, 2.0, 2.5, 5.0),
                     0.6, 12.0, (6.0, 6.0, 6.0, 6.0, 3.0))),
    ]
    for cid, (L, n, p, v, gamma, B, caps) in p4:
        t = _p4_theory(L, n, p, v, gamma, B, caps)
        hyper = {"L": float(L), "n": [float(x) for x in n], "p": [float(x) for x in p],
                 "v": [float(x) for x in v], "gamma": float(gamma), "B": float(B),
                 "cap": [float(x) for x in caps], "eps": t["eps"], "mu": t["mu"]}
        conds.append({"id": cid, "kind": "p4", "group": "P4", "hyper": hyper, "theory": t})

    # ---- P5: noisy privacy audit (environment B) ---------------------------
    b5 = (P.p5, P.L5, P.W5, P.k5, P.ell5, P.delta5, P.kappa5, P.h5, P.rho5,
          P.delta_claim5, P.delta_true5)
    p5 = [
        ("p5_base", b5),
        ("p5_p002", (0.02, *b5[1:])),
        ("p5_p004", (0.04, *b5[1:])),
        ("p5_p015", (0.15, *b5[1:])),
        ("p5_L100", (b5[0], 100.0, *b5[2:])),
        ("p5_L400", (b5[0], 400.0, *b5[2:])),
        ("p5_W30", (*b5[:2], 30.0, *b5[3:])),
        ("p5_W120", (*b5[:2], 120.0, *b5[3:])),
        ("p5_k1", (*b5[:3], 1.0, *b5[4:])),
        ("p5_k10", (*b5[:3], 10.0, *b5[4:])),
        ("p5_ell5", (*b5[:4], 5.0, *b5[5:])),
        ("p5_ell80", (*b5[:4], 80.0, *b5[5:])),
        ("p5_delta005", (*b5[:5], 0.05, *b5[6:])),
        ("p5_delta025", (*b5[:5], 0.25, *b5[6:])),
        ("p5_delta045", (*b5[:5], 0.45, *b5[6:])),
        ("p5_delta070", (*b5[:5], 0.70, *b5[6:])),
        ("p5_kappa025", (*b5[:6], 0.25, *b5[7:])),
        ("p5_kappa10", (*b5[:6], 1.0, *b5[7:])),
        ("p5_h2", (*b5[:7], 2.0, *b5[8:])),
        ("p5_h8", (*b5[:7], 8.0, *b5[8:])),
        ("p5_h9", (*b5[:7], 9.0, *b5[8:])),
        ("p5_h12", (*b5[:7], 12.0, *b5[8:])),
        ("p5_rho03", (*b5[:8], 0.3, *b5[9:])),
        ("p5_rho08", (*b5[:8], 0.8, *b5[9:])),
        ("p5_overclaim", (*b5[:9], 0.12, 0.30)),
    ]
    for cid, (p, L, W, k, ell, delta, kappa, h, rho, dc, dt) in p5:
        t = _p5_theory(p, L, W, k, ell, delta, kappa, h, rho, dc, dt)
        hyper = {"p": float(p), "L": float(L), "W": float(W), "k": float(k),
                 "ell": float(ell), "delta": float(delta), "kappa": float(kappa),
                 "h": float(h), "rho": float(rho), "delta_c": float(dc),
                 "delta_t": float(dt), "alpha": t["alpha"], "f_star": t["f_star"]}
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
        rows = []
        for s in range(N_SEEDS):
            rng = np.random.default_rng(seed + s)
            rows.append(en.sim_p1(rng, h["n_star"], h["rho"], h["delta"], h["eps_tot"]))
        raw = {k: [r[k] for r in rows] for k in ("l_mean", "l_var", "q95", "tail", "mse")}
    elif kind == "p2":
        rows = []
        for s in range(N_SEEDS):
            rs = np.random.RandomState(seed + s)
            rows.append(ek.sim_p2(rs, h["N"], h["pi"], h["eps_tot"], h["Rstar"], h["tau"]))
        raw = {k: [r[k] for r in rows] for k in rows[0]}
    elif kind == "p3":
        rows = []
        for s in range(N_SEEDS):
            rng = np.random.default_rng(seed + s)
            rows.append(en.sim_p3(rng, h["L"], h["a1"], h["s1"], h["a2"], h["s2"],
                                  h["a3"], h["s3"]))
        raw = {k: [r[k] for r in rows]
               for k in ("pop_cost", "share_0", "share_1", "share_2", "share_3")}
    elif kind == "p4":
        rows = []
        for s in range(N_SEEDS):
            rng = np.random.default_rng(seed + s)
            rows.append(en.sim_p4(rng, t["harm"], h["p"], h["gamma"], h["eps"]))
        raw = {"harm_total": [r["harm_total"] for r in rows]}
        for i in range(5):
            raw["harm_%d" % i] = [r["harm_%d" % i] for r in rows]
    elif kind == "p5":
        rows = []
        for s in range(N_SEEDS):
            rs = np.random.RandomState(seed + s)
            r1 = ek.sim_p5(rs, h["p"], h["L"], h["W"], h["k"], h["delta"],
                           h["alpha"], h["ell"], h["f_star"])
            r2 = ek.sim_p5(rs, h["p"], h["L"], h["W"], h["k"], h["delta"],
                           t["alpha_freq"], h["ell"], h["f_star"])
            rows.append({"detect": r1["detect"], "false_rate": r1["false_rate"],
                         "cost": r1["cost"], "delay_rounds": r2["delay_rounds"],
                         "cost_freq": r2["cost_freq"]})
        raw = {k: [r[k] for r in rows]
               for k in ("detect", "false_rate", "cost", "delay_rounds", "cost_freq")}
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
    merged = {"meta": {"study": "S27", "n_seeds": N_SEEDS, "b_boot": B_BOOT,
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

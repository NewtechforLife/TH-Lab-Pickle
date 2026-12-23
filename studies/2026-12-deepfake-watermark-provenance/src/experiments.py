"""Condition registry, per-condition runner and deterministic merge for Study 23.

Two independent CPU environments:

  * environment A (env_noise, numpy PCG64) — continuous-score simulation: P1 detection
    and removal, P2 posterior collapse, P3 survival under normal transformations;
  * environment B (env_market, numpy RandomState / MT19937) — discrete market
    simulation: P4(a) policy menu, P4(b) tier thresholds and P5 partial adoption.

Every condition has one explicit seed (SEED_BASE + SEED_STRIDE * index, with
SEED_STRIDE = 1000 so the 30-replicate streams of adjacent conditions never overlap)
and one resumable JSON part
under results/parts/.  Every part records code, condition and payload SHA-256
(part_sha256).  --merge, --check and the number audit refuse stale or edited parts.

Usage:
    python3 src/experiments.py                 # run missing conditions
    python3 src/experiments.py --force         # re-run every condition
    python3 src/experiments.py --only p1       # one prefix
    python3 src/experiments.py --merge         # merge -> results/watermark_results.json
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
import env_noise as en         # noqa: E402
import env_market as ek        # noqa: E402

PARTS = os.path.join(ROOT, "results", "parts")
RESULTS = os.path.join(ROOT, "results", "watermark_results.json")
SEED_BASE = 2026122301
SEED_STRIDE = 1000
N_SEEDS = 30
B_BOOT = 2000

CONSTANTS = {"N_SEEDS": N_SEEDS, "B_BOOT": B_BOOT, "SEED_STRIDE": SEED_STRIDE,
             "M_SCORE": en.M_SCORE, "M_ITEM": en.M_ITEM, "M_TRANSFORM": en.M_TRANSFORM,
             "M_POST": ek.M_POST, "M_TIER": ek.M_TIER, "M_ECO": ek.M_ECO}

CODE_FILES = ("theory.py", "env_noise.py", "env_market.py", "experiments.py")


def code_hashes() -> Dict[str, str]:
    out = {}
    for fn in CODE_FILES:
        with open(os.path.join(HERE, fn), "rb") as fh:
            out[fn] = hashlib.sha256(fh.read()).hexdigest()
    return out


def code_sha256() -> str:
    blob = json.dumps(code_hashes(), sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()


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
def _p1_theory(s: float, pi: float, C_A: float, C_M: float, theta: float,
               V: float, c_a: float, x_b: float) -> Dict:
    t = th.p1_threshold(s, pi, C_A, C_M)
    x_min = th.p1_x_min(s, t, theta)
    cc = th.p1_crit_cost(s, t, theta, V)
    return {"t_star": float(t),
            "t_below_s": 1.0 if t < s else 0.0,
            "fpr": float(th.p1_fpr(t)),
            "miss": float(th.p1_miss(t, s)),
            "power": float(th.p1_power(t, s)),
            "power_attacked": float(th.p1_power(t, s * math.exp(-theta * x_min))),
            "x_min": float(x_min),
            "c_crit": float(cc) if math.isfinite(cc) else None,
            "enters": 1.0 if th.p1_attacker_enters(s, t, theta, V, c_a) else 0.0,
            "profit": float(th.p1_attack_chosen(s, t, theta, V, c_a)),
            "protected": 1.0 if th.p1_protected(s, t, theta, x_b) else 0.0,
            "odds": float(th.p1_odds(pi, C_A, C_M)),
            "s_boundary": float(th.p1_signal_boundary(pi, C_A, C_M))}


def _p2_theory(pi: float, d: float, alpha: float, sigma: float, phi: float,
               v: float) -> Dict:
    f = th.p2_eff_false(alpha, sigma)
    return {"f": float(f),
            "q_wm": float(th.p2_posterior_wm(pi, d, alpha, sigma)),
            "r_unm": float(th.p2_posterior_unmarked(pi, d, alpha, sigma)),
            "q_cred": float(th.p2_posterior_cred(pi, phi, v)),
            "pi_c": float(th.p2_collapse_prior(d, alpha, sigma)),
            "sigma_c": float(th.p2_spoof_threshold(pi, d, alpha)),
            "pi_u": float(th.p2_unmarked_prior_bound(d, alpha, sigma)),
            "pi_c_cred": float(th.p2_cred_prior_bound(phi, v))}


def _p3_theory(s0: float, t: float, rho: float, p: float, c_q: float, H: float,
               D_max: float) -> Dict:
    bm = th.p3_beta_min(s0, t)
    bs = th.p3_beta_star(H, c_q, p, bm, rho)
    worth = th.p3_worth(H, c_q, p, rho, bm)
    bopt = th.p3_beta_opt(H, c_q, p, bm, rho, D_max)
    bq = th.p3_quality_ceiling(D_max, c_q, p)
    return {"beta_min": float(bm),
            "beta_star": float(bs),
            "miss_star": float(th.p3_miss_star(H, c_q, p, bm, rho)),
            "survival_star": float(th.p3_survival(bs, bm, rho)),
            "cost_star": float(th.p3_cost(bs, H, c_q, p, bm, rho)),
            "worth": 1.0 if worth else 0.0,
            "beta_q": float(bq),
            "cap_binds": 1.0 if bq < bs else 0.0,
            "beta_opt": float(bopt),
            "adopted": 1.0 if bopt > 0.0 else 0.0,
            "survival_opt": float(th.p3_survival(bopt, bm, rho)),
            "cost_opt": float(th.p3_cost(bopt, H, c_q, p, bm, rho))}


def _p4menu_theory(L: float, pi: float, d: float, alpha: float, C_F: float, c_W: float,
                   v: float, C_E: float, c_C: float, phi: float) -> Dict:
    costs = th.p4_costs(L, pi, d, alpha, C_F, c_W, v, C_E, c_C, phi)
    out = {"cost_N": float(costs["N"]), "cost_W": float(costs["W"]),
           "cost_C": float(costs["C"]),
           "chosen": th.p4_choice(L, pi, d, alpha, C_F, c_W, v, C_E, c_C, phi),
           "kW": float(th.p4_kW(pi, alpha, C_F, c_W)),
           "kC": float(th.p4_kC(pi, v, C_E, c_C)),
           "L_NW": float(th.p4_L_NW(pi, d, alpha, C_F, c_W)),
           "L_NC": float(th.p4_L_NC(pi, phi, v, C_E, c_C)),
           "L_WC": (float(th.p4_L_WC(pi, d, phi, alpha, C_F, c_W, v, C_E, c_C))
                    if d + phi < 1.0 else None),
           "consistent": 1.0 if th.p4_consistent(pi, d, phi, alpha, C_F, c_W, v, C_E,
                                                  c_C) else 0.0}
    return out


def _p4tier_theory(s: float, b: float, C_A: float, w, pi, H, A_cap: float) -> Dict:
    Z = th.p4b_Z(w, pi, H, C_A)
    S0 = th.p4b_S0(s, b, Z)
    ts = th.p4b_thresholds(s, b, C_A, w, pi, H, A_cap)
    t0 = tuple(th.p4b_t0(s, b, C_A, pii, Hi) for pii, Hi in zip(pi, H))
    costs = [float(th.p4b_tier_cost(ti, s, b, C_A, pii, Hi))
             for ti, pii, Hi in zip(ts, pi, H)]
    return {"Z": float(Z), "S0": float(S0),
            "binds": 1.0 if th.p4b_binds(s, b, Z, A_cap) else 0.0,
            "shift": float(th.p4b_shift(s, b, Z, A_cap)),
            "t0": [float(x) for x in t0],
            "t": [float(x) for x in ts],
            "t_closed": [float(x) for x in th.p4b_thresholds_closed(s, b, C_A, w, pi, H,
                                                                     A_cap)],
            "in_domain": 1.0 if all(0.0 < x < s for x in ts) else 0.0,
            "cost": costs,
            "total_cost": float(sum(wi * ci for wi, ci in zip(w, costs))),
            "cap_volume": float(th.p4b_cap_volume(s, b, C_A, w, pi, H, A_cap))}


def _p5_theory(a: float, pi: float, phi: float, L: float, C_E: float, c_v: float,
               qbar: float, eps: float) -> Dict:
    return {"q_u": float(th.p5_q_unsigned(a, pi, phi)),
            "q_s": float(th.p5_q_signed(a, pi, phi)),
            "a_min": float(th.p5_a_min(qbar, pi, phi)),
            "a_bad": float(th.p5_a_bad(eps, pi, phi)),
            "a_switch": float(th.p5_a_switch(pi, phi, L, C_E, c_v)),
            "cost_open": float(th.p5_cost_open(pi, L)),
            "cost_strict": float(th.p5_cost_strict(a, pi, phi, L, C_E, c_v)),
            "strict_better": 1.0 if th.p5_cost_strict(a, pi, phi, L, C_E, c_v)
            < th.p5_cost_open(pi, L) else 0.0}


# ---------------------------------------------------------------------------
# condition registry
# ---------------------------------------------------------------------------
def build_conditions() -> List[Dict]:
    P = th.P
    conds: List[Dict] = []

    # ---- P1: threshold and removal attack (environment A) ------------------
    base1 = (P.s, P.pi, P.C_A, P.C_M, P.theta, P.V, P.c_a, P.x_b)
    p1 = [
        ("p1_base", base1),
        ("p1_s15", (1.5,) + base1[1:]),
        ("p1_s18", (1.8,) + base1[1:]),
        ("p1_s25", (2.5,) + base1[1:]),
        ("p1_s30", (3.0,) + base1[1:]),
        ("p1_pi02", (base1[0], 0.02, *base1[2:])),
        ("p1_pi035", (base1[0], 0.035, *base1[2:])),
        ("p1_pi10", (base1[0], 0.10, *base1[2:])),
        ("p1_pi25", (base1[0], 0.25, *base1[2:])),
        ("p1_CA100", (base1[0], base1[1], 100.0, *base1[3:])),
        ("p1_CA350", (base1[0], base1[1], 350.0, *base1[3:])),
        ("p1_CM550", (base1[0], base1[1], base1[2], 550.0, *base1[4:])),
        ("p1_CM2000", (base1[0], base1[1], base1[2], 2000.0, *base1[4:])),
        ("p1_theta025", (*base1[:4], 0.25, *base1[5:])),
        ("p1_theta10", (*base1[:4], 1.0, *base1[5:])),
        ("p1_V50", (*base1[:5], 50.0, *base1[6:])),
        ("p1_V200", (*base1[:5], 200.0, *base1[6:])),
        ("p1_ca150", (*base1[:6], 150.0, base1[7])),
        ("p1_ca300", (*base1[:6], 300.0, base1[7])),
        ("p1_xb03", (*base1[:7], 0.3)),
        ("p1_xb10", (*base1[:7], 1.0)),
    ]
    for cid, (s, pi, C_A, C_M, theta, V, c_a, x_b) in p1:
        t = _p1_theory(s, pi, C_A, C_M, theta, V, c_a, x_b)
        hyper = {"s": float(s), "pi": float(pi), "C_A": float(C_A), "C_M": float(C_M),
                 "theta": float(theta), "V": float(V), "c_a": float(c_a),
                 "x_b": float(x_b), "t_star": t["t_star"], "x_min": t["x_min"],
                 "enters": int(t["enters"]), "protected": int(t["protected"])}
        conds.append({"id": cid, "kind": "p1", "group": "P1", "hyper": hyper, "theory": t})

    # ---- P2: spoofing and posterior collapse (environment A) ---------------
    p2 = [
        ("p2_base", P.pi, P.d, P.alpha, P.sigma, P.phi, P.v),
        ("p2_pi02", 0.02, P.d, P.alpha, P.sigma, P.phi, P.v),
        ("p2_pi03", 0.03, P.d, P.alpha, P.sigma, P.phi, P.v),
        ("p2_pi04", 0.04, P.d, P.alpha, P.sigma, P.phi, P.v),
        ("p2_pi10", 0.10, P.d, P.alpha, P.sigma, P.phi, P.v),
        ("p2_pi20", 0.20, P.d, P.alpha, P.sigma, P.phi, P.v),
        ("p2_sig0", P.pi, P.d, P.alpha, 0.0, P.phi, P.v),
        ("p2_sig01", P.pi, P.d, P.alpha, 0.01, P.phi, P.v),
        ("p2_sig03", P.pi, P.d, P.alpha, 0.0324, P.phi, P.v),
        ("p2_sig05", P.pi, P.d, P.alpha, 0.05, P.phi, P.v),
        ("p2_sig10", P.pi, P.d, P.alpha, 0.10, P.phi, P.v),
        ("p2_d06", P.pi, 0.60, P.alpha, P.sigma, P.phi, P.v),
        ("p2_d09", P.pi, 0.90, P.alpha, P.sigma, P.phi, P.v),
        ("p2_alpha005", P.pi, P.d, 0.005, P.sigma, P.phi, P.v),
        ("p2_alpha05", P.pi, P.d, 0.05, P.sigma, P.phi, P.v),
        ("p2_phi01", P.pi, P.d, P.alpha, P.sigma, 0.01, P.v),
        ("p2_phi20", P.pi, P.d, P.alpha, P.sigma, 0.20, P.v),
        ("p2_v50", P.pi, P.d, P.alpha, P.sigma, P.phi, 0.50),
        ("p2_pi30", 0.30, P.d, P.alpha, P.sigma, P.phi, P.v),
        ("p2_cred_hi", 0.55, P.d, P.alpha, P.sigma, 0.90, 0.90),
    ]
    for cid, pi, d, alpha, sigma, phi, v in p2:
        t = _p2_theory(pi, d, alpha, sigma, phi, v)
        hyper = {"pi": float(pi), "d": float(d), "alpha": float(alpha),
                 "sigma": float(sigma), "phi": float(phi), "v": float(v)}
        conds.append({"id": cid, "kind": "p2", "group": "P2", "hyper": hyper, "theory": t})

    # ---- P3: embedding strength under normal transformations (environment A)
    p3 = [
        ("p3_base", P.s0, P.t, P.rho, P.p, P.c_q, P.H, P.D_max),
        ("p3_H500", P.s0, P.t, P.rho, P.p, P.c_q, 500.0, P.D_max),
        ("p3_H1000", P.s0, P.t, P.rho, P.p, P.c_q, 1000.0, P.D_max),
        ("p3_H1200", P.s0, P.t, P.rho, P.p, P.c_q, 1200.0, P.D_max),
        ("p3_H5000", P.s0, P.t, P.rho, P.p, P.c_q, 5000.0, P.D_max),
        ("p3_cq100", P.s0, P.t, P.rho, P.p, 100.0, P.H, P.D_max),
        ("p3_cq400", P.s0, P.t, P.rho, P.p, 400.0, P.H, P.D_max),
        ("p3_cq500", P.s0, P.t, P.rho, P.p, 500.0, P.H, P.D_max),
        ("p3_rho05", P.s0, P.t, 0.5, P.p, P.c_q, P.H, P.D_max),
        ("p3_rho20", P.s0, P.t, 2.0, P.p, P.c_q, P.H, P.D_max),
        ("p3_rho30", P.s0, P.t, 3.0, P.p, P.c_q, P.H, P.D_max),
        ("p3_p15", P.s0, P.t, P.rho, 1.5, P.c_q, P.H, P.D_max),
        ("p3_p30", P.s0, P.t, P.rho, 3.0, P.c_q, P.H, P.D_max),
        ("p3_s0_10", 1.0, P.t, P.rho, P.p, P.c_q, P.H, P.D_max),
        ("p3_s0_16", 1.6, P.t, P.rho, P.p, P.c_q, P.H, P.D_max),
        ("p3_cap500", P.s0, P.t, P.rho, P.p, P.c_q, P.H, 500.0),
        ("p3_cap800", P.s0, P.t, P.rho, P.p, P.c_q, P.H, 800.0),
        ("p3_cap400", P.s0, P.t, P.rho, P.p, P.c_q, P.H, 400.0),
    ]
    for cid, s0, t, rho, p, c_q, H, D_max in p3:
        th3 = _p3_theory(s0, t, rho, p, c_q, H, D_max)
        hyper = {"s0": float(s0), "t": float(t), "rho": float(rho), "p": float(p),
                 "c_q": float(c_q), "H": float(H), "D_max": float(D_max),
                 "beta_opt": th3["beta_opt"], "beta_min": th3["beta_min"],
                 "adopted": int(th3["adopted"])}
        conds.append({"id": cid, "kind": "p3", "group": "P3", "hyper": hyper,
                      "theory": th3})

    # ---- P4(a): policy menu (environment B) --------------------------------
    base4 = (P.pi, P.d4, P.alpha4, P.C_F, P.c_W, P.v4, P.C_E, P.c_C, P.phi4)
    p4 = [
        ("p4_L30", 30.0, *base4),
        ("p4_L59", 59.0, *base4),
        ("p4_L61", 61.0, *base4),
        ("p4_L300", 300.0, *base4),
        ("p4_L1000", 1000.0, *base4),
        ("p4_L3000", 3000.0, *base4),
        ("p4_L3200", 3200.0, *base4),
        ("p4_L10000", 10000.0, *base4),
        ("p4_phi15", 10000.0, *base4[:8], 0.15),
        ("p4_phi25", 10000.0, *base4[:8], 0.25),
        ("p4_v50", 1000.0, *base4[:5], 0.50, *base4[6:]),
        ("p4_CE50", 1000.0, *base4[:6], 50.0, *base4[7:]),
        ("p4_cC5", 3000.0, *base4[:7], 5.0, base4[8]),
        ("p4_CF400", 150.0, *base4[:3], 400.0, *base4[4:]),
        ("p4_alpha03", 1000.0, base4[0], base4[1], 0.03, *base4[3:]),
        ("p4_d06", 1000.0, base4[0], 0.60, *base4[2:]),
        ("p4_pi02", 1000.0, 0.02, *base4[1:]),
        ("p4_pi10", 1000.0, 0.10, *base4[1:]),
        ("p4_cW1", 1000.0, *base4[:4], 1.0, *base4[5:]),
        ("p4_incons", 1000.0, base4[0], base4[1], base4[2], 2500.0, *base4[4:]),
    ]
    for cid, L, pi, d, alpha, C_F, c_W, v, C_E, c_C, phi in p4:
        t = _p4menu_theory(L, pi, d, alpha, C_F, c_W, v, C_E, c_C, phi)
        hyper = {"L": float(L), "pi": float(pi), "d": float(d), "alpha": float(alpha),
                 "C_F": float(C_F), "c_W": float(c_W), "v": float(v),
                 "C_E": float(C_E), "c_C": float(c_C), "phi": float(phi),
                 "chosen": t["chosen"], "kW": t["kW"], "kC": t["kC"]}
        conds.append({"id": cid, "kind": "p4menu", "group": "P4a", "hyper": hyper,
                      "theory": t})

    # ---- P4(b): tiered thresholds (environment B) --------------------------
    base4b = (P.s4, P.b, P.C_A4, P.w, P.pi4, P.H4, P.A_cap)
    p4b = [
        ("p4t_base", *base4b),
        ("p4t_slack", P.s4, P.b, P.C_A4, P.w, P.pi4, P.H4, 0.20),
        ("p4t_acap075", P.s4, P.b, P.C_A4, P.w, P.pi4, P.H4, 0.075),
        ("p4t_acap09", P.s4, P.b, P.C_A4, P.w, P.pi4, P.H4, 0.09),
        ("p4t_b2", 5.0, 2.0, P.C_A4, P.w, P.pi4, P.H4, 0.07),
        ("p4t_s25", 2.5, P.b, P.C_A4, P.w, P.pi4, P.H4, 0.07),
        ("p4t_H4", P.s4, P.b, P.C_A4, P.w, P.pi4, (5000.0, 2000.0, 4000.0, 800.0), P.A_cap),
        ("p4t_pi4", P.s4, P.b, P.C_A4, P.w, (0.05, 0.10, 0.08, 0.15), P.H4, P.A_cap),
        ("p4t_CA400", P.s4, P.b, 400.0, P.w, P.pi4, P.H4, P.A_cap),
        ("p4t_CA100", P.s4, P.b, 100.0, P.w, P.pi4, P.H4, P.A_cap),
    ]
    for cid, s, b, C_A, w, pi, H, A_cap in p4b:
        t = _p4tier_theory(s, b, C_A, w, pi, H, A_cap)
        hyper = {"s": float(s), "b": float(b), "C_A": float(C_A),
                 "w": [float(x) for x in w], "pi": [float(x) for x in pi],
                 "H": [float(x) for x in H], "A_cap": float(A_cap),
                 "t": [float(x) for x in t["t"]], "binds": int(t["binds"])}
        conds.append({"id": cid, "kind": "p4tier", "group": "P4b", "hyper": hyper,
                      "theory": t})

    # ---- P5: partial adoption (environment B) ------------------------------
    base5 = (P.a, P.pi5, P.phi5, P.L5, P.C_E5, P.c_v, P.qbar, P.eps)
    p5 = [
        ("p5_base", *base5),
        ("p5_a005", 0.05, *base5[1:]),
        ("p5_a02", 0.20, *base5[1:]),
        ("p5_a051", 0.51, *base5[1:]),
        ("p5_a052", 0.52, *base5[1:]),
        ("p5_a07", 0.70, *base5[1:]),
        ("p5_a095", 0.95, *base5[1:]),
        ("p5_a099", 0.99, *base5[1:]),
        ("p5_pi02", base5[0], 0.02, *base5[2:]),
        ("p5_pi10", base5[0], 0.10, *base5[2:]),
        ("p5_pi20", base5[0], 0.20, *base5[2:]),
        ("p5_phi01", base5[0], base5[1], 0.01, *base5[3:]),
        ("p5_phi20", base5[0], base5[1], 0.20, *base5[3:]),
        ("p5_L300", *base5[:3], 300.0, *base5[4:]),
        ("p5_CE200", *base5[:4], 200.0, *base5[5:]),
        ("p5_cv5", *base5[:5], 5.0, *base5[6:]),
        ("p5_eps01", *base5[:7], 0.01),
        ("p5_eps10", *base5[:7], 0.10),
        ("p5_qbar08", *base5[:6], 0.80, base5[7]),
    ]
    for cid, a, pi, phi, L, C_E, c_v, qbar, eps in p5:
        t = _p5_theory(a, pi, phi, L, C_E, c_v, qbar, eps)
        hyper = {"a": float(a), "pi": float(pi), "phi": float(phi), "L": float(L),
                 "C_E": float(C_E), "c_v": float(c_v), "qbar": float(qbar),
                 "eps": float(eps)}
        conds.append({"id": cid, "kind": "p5", "group": "P5", "hyper": hyper, "theory": t})

    for i, c in enumerate(conds):
        c["seed"] = SEED_BASE + SEED_STRIDE * i
    return conds


def _run_condition(c: Dict) -> Dict:
    kind = c["kind"]
    h = c["hyper"]
    seed = c["seed"]
    raw: Dict[str, list] = {}
    if kind == "p1":
        rows = [en.run_detect(h["s"], h["t_star"], h["theta"], h["x_min"], seed + s)
                for s in range(N_SEEDS)]
        raw = {k: [float(r[k]) for r in rows] for k in ("fpr", "power", "power_attacked")}
    elif kind == "p2":
        rows = [en.run_posterior(h["pi"], h["d"], h["alpha"], h["sigma"], h["phi"],
                                 h["v"], seed + s) for s in range(N_SEEDS)]
        raw = {k: [float(r[k]) for r in rows] for k in ("q_wm", "r_unm", "q_cred")}
    elif kind == "p3":
        rows = [en.run_survival(h["beta_opt"], h["beta_min"], h["rho"], seed + s)
                for s in range(N_SEEDS)]
        raw = {"survival": [float(r["survival"]) for r in rows]}
    elif kind == "p4menu":
        rows = [ek.run_menu(h["L"], h["pi"], h["d"], h["alpha"], h["C_F"], h["c_W"],
                            h["v"], h["C_E"], h["c_C"], h["phi"], seed + s)
                for s in range(N_SEEDS)]
        raw = {k: [float(r[k]) for r in rows] for k in ("cost_N", "cost_W", "cost_C")}
    elif kind == "p4tier":
        rows = [ek.run_tier(h["t"], h["s"], h["b"], h["C_A"], h["pi"], h["H"], seed + s)
                for s in range(N_SEEDS)]
        nt = len(h["t"])
        for i in range(nt):
            raw["cost_%d" % i] = [float(r["cost"][i]) for r in rows]
        raw["total_cost"] = [float(sum(wi * ci for wi, ci in zip(h["w"], r["cost"])))
                             for r in rows]
    elif kind == "p5":
        rows = [ek.run_ecosystem(h["a"], h["pi"], h["phi"], h["L"], h["C_E"], h["c_v"],
                                 seed + s) for s in range(N_SEEDS)]
        raw = {k: [float(r[k]) for r in rows]
               for k in ("q_u", "q_s", "cost_strict", "cost_open")}
    else:
        raise ValueError(kind)
    meas = _bootstrap({k: np.array(v) for k, v in raw.items()})
    part = {"id": c["id"], "kind": kind, "group": c["group"], "seed": seed,
            "hyper": _jsonable(h), "theory": _jsonable(c["theory"]), "meas": meas,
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
    merged = {"meta": {"study": "S23", "n_seeds": N_SEEDS, "b_boot": B_BOOT,
                       "seed_base": SEED_BASE, "constants": CONSTANTS,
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

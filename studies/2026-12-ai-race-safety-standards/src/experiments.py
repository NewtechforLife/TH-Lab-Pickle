"""Condition registry, per-condition runner and deterministic merge for Study 24.

Two independent CPU environments:

  * environment A (env_continuous, numpy PCG64) — continuous-draw simulation: P1
    deployment race, P4(a) asymmetric firms and P4(b) KKT water-filling;
  * environment B (env_market, numpy RandomState / MT19937) — discrete-event
    simulation: P2 repeated competition, P3 regulatory instruments and P5 noisy
    audit / safety-washing.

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
    python3 src/experiments.py --merge         # merge -> results/race_results.json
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
import env_continuous as en     # noqa: E402
import env_market as ek        # noqa: E402
from code_hash import code_hashes_normalized, bundle_sha256  # noqa: E402

PARTS = os.path.join(ROOT, "results", "parts")
RESULTS = os.path.join(ROOT, "results", "race_results.json")
SEED_BASE = 2026122401
SEED_STRIDE = 1000
N_SEEDS = 30
B_BOOT = 2000

CONSTANTS = {"N_SEEDS": N_SEEDS, "B_BOOT": B_BOOT, "SEED_STRIDE": SEED_STRIDE,
             "M_CONTEST": en.M_CONTEST, "M_FIRM_A": en.M_FIRM, "M_INSPECT": en.M_INSPECT,
             "M_PATH": ek.M_PATH, "M_ITEM": ek.M_ITEM, "M_FIRM_B": ek.M_FIRM}

CODE_FILES = ("theory.py", "env_continuous.py", "env_market.py", "experiments.py")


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
def _p1_theory(k: float, beta: float, D: float, q0: float, R: float) -> Dict:
    H = th.p1_H(D, q0)
    B = th.p1_B(beta, D, q0)
    a = th.p1_audit_star(k, beta, D, q0, R)
    ao = th.p1_audit_soc(k, D, q0)
    gap = ao - a
    wl = k * gap * gap
    ad = min(0.99, a + 0.1)
    return {"H": float(H), "B": float(B), "a_star": float(a), "a_opt": float(ao),
            "gap": float(gap), "welfare_loss": float(wl),
            "R_col": float(th.p1_collapse_R(beta, D, q0)),
            "H_col": float(th.p1_collapse_H(k, beta, R)),
            "collapse": 1.0 if a <= 0.0 else 0.0,
            "share": 0.5,
            "accident": float(q0 * (1.0 - a)),
            "accident_opt": float(q0 * (1.0 - ao)),
            "payoff": float(th.p1_payoff(a, a, k, beta, D, q0, R)),
            "a_dev": float(ad),
            "dev_gain": float(th.p1_payoff(ad, a, k, beta, D, q0, R)
                              - th.p1_payoff(a, a, k, beta, D, q0, R)),
            "W_star": float(th.p1_welfare(a, a, k, D, q0, R)),
            "W_opt": float(th.p1_welfare(ao, ao, k, D, q0, R)),
            "foc_res": float(th.p1_foc_sym(a, k, beta, D, q0, R)),
            "interior_ok": 1.0 if (H <= k) else 0.0}


def _p2_theory(V: float, c: float, p: float, L: float, F: float, delta: float) -> Dict:
    u = th.p2_payoffs(V, c, p, L, F)
    return {"u_AA": float(u["AA"]), "u_CA": float(u["CA"]), "u_AC": float(u["AC"]),
            "u_CC": float(u["CC"]),
            "v_coop": float((V - c) / (1.0 - delta)),
            "v_dev": float((V - p * L) + delta / (1.0 - delta) * (V - p * (L + F))),
            "delta_star": float(th.p2_delta_star(c, p, L, F)),
            "dev_gain": float(th.p2_dev_gain(c, p, L)),
            "coop_gain": float(th.p2_coop_gain(c, p, L, F)),
            "surplus": float(th.p2_surplus(delta, c, p, L, F)),
            "p_min": float(th.p2_p_min(c, L, F, delta)),
            "F_min": float(th.p2_F_min(c, p, L, delta)),
            "L_min": float(th.p2_L_min(c, p, F, delta)),
            "c_max": float(th.p2_c_max(p, L, F, delta)),
            "region": th.p2_region(c, p, L, F),
            "sustained": 1.0 if th.p2_surplus(delta, c, p, L, F) >= 0.0 else 0.0}


def _p3_theory(H: float, k: float, beta: float, mbar: float, A_M: float, c_s: float,
               A_S: float, lam: float, A_I: float, c_T: float, A_T: float) -> Dict:
    costs = th.p3_costs(H, k, beta, mbar, A_M, c_s, A_S, lam, A_I, c_T, A_T)
    chosen = th.p3_choice(H, k, beta, mbar, A_M, c_s, A_S, lam, A_I, c_T, A_T)
    aN = th.p3_a_none(H, k, beta)
    aM = th.p3_a_mandate(H, k, beta, mbar)
    aS = th.p3_a_sanction(H, k, beta, c_s)
    aI = th.p3_a_insurance(H, k, lam)
    aT = th.p3_a_public_audit(H, k, beta, c_T)
    return {"J_opt": float(th.p3_J_opt(H, k)),
            "cost_N": float(costs["N"]), "cost_M": float(costs["M"]),
            "cost_S": float(costs["S"]), "cost_I": float(costs["I"]),
            "cost_T": float(costs["T"]),
            "a_N": float(aN), "a_M": float(aM), "a_S": float(aS), "a_I": float(aI),
            "a_T": float(aT),
            "dist_N": float(th.p3_dist_none(H, k, beta)),
            "dist_M": float(th.p3_dist_mandate(H, k, mbar)),
            "dist_S": float(th.p3_dist_sanction(H, k, beta, c_s)),
            "dist_I": float(th.p3_dist_insurance(H, k, lam)),
            "dist_T": float(th.p3_dist_public_audit(H, k, beta, c_T)),
            "chosen": chosen,
            "best_cost": float(costs[chosen])}


def _p4a_theory(shares, kfleet, beta: float, D: float, q0: float) -> Dict:
    H = [th.p4_harm(D, q0, s) for s in shares]
    aN = [th.p4_audit_N(s, k, beta, D, q0) for s, k in zip(shares, kfleet)]
    ao = [th.p4_audit_opt(s, k, D, q0) for s, k in zip(shares, kfleet)]
    gap = [o - n for o, n in zip(ao, aN)]
    harmN = [H[i] * (1.0 - aN[i]) for i in range(len(shares))]
    harmO = [H[i] * (1.0 - ao[i]) for i in range(len(shares))]
    return {"H": [float(x) for x in H], "a_N": [float(x) for x in aN],
            "a_opt": [float(x) for x in ao], "gap": [float(x) for x in gap],
            "harm_N": [float(x) for x in harmN], "harm_opt": [float(x) for x in harmO],
            "acc_N": [float(q0 * shares[i] * (1.0 - aN[i])) for i in range(len(shares))],
            "ratio_leader_last": float(aN[0] / aN[-1]) if aN[-1] > 0 else 0.0,
            "total_gap": float(sum(shares[i] * gap[i] for i in range(len(shares)))),
            "leader_gap": float(gap[0]),
            "total_harm_N": float(sum(harmN)),
            "total_harm_opt": float(sum(harmO))}


def _p4b_theory(H, kfleet, beta: float, S: float, gamma: float, B: float) -> Dict:
    xs = [th.p4b_x(h, k, S, gamma) for h, k in zip(H, kfleet)]
    mu = th.p4b_mu(xs, gamma, B)
    muc = th.p4b_mu_closed(xs, gamma, B)
    active = th.p4b_active(xs, mu)
    e = [th.p4b_effort(x, mu, gamma) for x in xs]
    p = [th.p4b_p(x, mu) for x in xs]
    a = [th.p4b_compliance(H[i], kfleet[i], beta, S, p[i]) for i in range(len(H))]
    return {"x": [float(v) for v in xs], "mu": float(mu), "mu_closed": float(muc),
            "active": [int(i) for i in active],
            "n_active": int(len(active)),
            "e": [float(v) for v in e], "p": [float(v) for v in p],
            "a": [float(v) for v in a],
            "budget_used": float(th.p4b_budget(xs, mu, gamma)),
            "water_level": float(mu / (gamma * S)),
            "prevented": float(th.p4b_prevented(xs, mu, gamma, H, kfleet, S)),
            "harm_N": float(sum(H[i] * (1.0 - beta * H[i] / kfleet[i])
                                if beta * H[i] / kfleet[i] < 1 else 0.0
                                for i in range(len(H))))}


def _p5_theory(c: float, cw: float, beta: float, D: float, qH: float, qL: float,
               theta: float, alpha: float, S: float, F: float, A: float, CF: float) -> Dict:
    G = th.p5_G(c, cw, beta, D, qH, qL)
    T = th.p5_T(theta, S, G, alpha, F)
    qs = th.p5_qstar(c, cw, beta, D, qH, qL, theta, alpha, S, F)
    xs = th.p5_xstar(theta, D, qH, qL, A, alpha, CF)
    return {"G": float(G), "T": float(T), "DeltaD": float(th.p5_DeltaD(D, qH, qL)),
            "B": float(th.p5_B(beta, D, qH, qL)),
            "q_star": float(qs) if math.isfinite(qs) else None,
            "x_star": float(xs),
            "cost_comply": float(th.p5_cost_comply(qs, c, beta, D, qH, alpha, F))
            if math.isfinite(qs) else None,
            "cost_wash": float(th.p5_cost_wash(qs, c, cw, beta, D, qH, qL, theta, S))
            if math.isfinite(qs) else None,
            "gap_at_qstar": float(th.p5_gap(qs, c, cw, beta, D, qH, qL, theta, alpha, S, F))
            if math.isfinite(qs) else None,
            "J_mixed": float(th.p5_J_mixed(qs, xs, A, D, qH, qL, theta, alpha, CF))
            if math.isfinite(qs) else None,
            "audit_net_theory": float(theta * th.p5_DeltaD(D, qH, qL) * (1.0 - xs)
                                      - alpha * CF * xs - A),
            "enforce_margin": float(th.p5_enforce_margin(c, cw, beta, D, qH, qL, theta,
                                                         alpha, S, F, A, CF)),
            "mixed": 1.0 if th.p5_mixed_exists(c, cw, beta, D, qH, qL, theta, alpha, S,
                                               F, A, CF) else 0.0,
            "q_below_one": 1.0 if (math.isfinite(qs) and qs < 1.0) else 0.0}


# ---------------------------------------------------------------------------
# condition registry
# ---------------------------------------------------------------------------
def build_conditions() -> List[Dict]:
    P = th.P
    conds: List[Dict] = []

    # ---- P1: two-firm deployment race (environment A) ---------------------
    base1 = (P.k, P.beta, P.D, P.q0, P.R)
    p1 = [
        ("p1_base", base1),
        ("p1_R5", (*base1[:4], 5.0)),
        ("p1_R20", (*base1[:4], 20.0)),
        ("p1_R40", (*base1[:4], 40.0)),
        ("p1_R58", (*base1[:4], 58.0)),
        ("p1_R60", (*base1[:4], 60.0)),
        ("p1_R70", (*base1[:4], 70.0)),
        ("p1_k32", (32.0, *base1[1:])),
        ("p1_k100", (100.0, *base1[1:])),
        ("p1_beta02", (base1[0], 0.2, *base1[2:])),
        ("p1_beta01", (base1[0], 0.1, *base1[2:])),
        ("p1_beta09", (base1[0], 0.9, *base1[2:])),
        ("p1_D2400", (base1[0], base1[1], 2400.0, *base1[3:])),
        ("p1_D3600", (base1[0], base1[1], 3600.0, *base1[3:])),
        ("p1_D4500", (base1[0], base1[1], 4500.0, *base1[3:])),
        ("p1_q0008", (base1[0], base1[1], base1[2], 0.008, base1[4])),
        ("p1_q0012", (base1[0], base1[1], base1[2], 0.012, base1[4])),
        ("p1_mixA", (80.0, 0.3, 4000.0, 0.01, 25.0)),
        ("p1_mixB", (40.0, 0.7, 2500.0, 0.01, 30.0)),
        ("p1_mixC", (120.0, 0.6, 6000.0, 0.01, 12.0)),
    ]
    for cid, (k, beta, D, q0, R) in p1:
        t = _p1_theory(k, beta, D, q0, R)
        hyper = {"k": float(k), "beta": float(beta), "D": float(D), "q0": float(q0),
                 "R": float(R), "a_star": t["a_star"], "a_dev": t["a_dev"]}
        conds.append({"id": cid, "kind": "p1", "group": "P1", "hyper": hyper, "theory": t})

    # ---- P2: repeated competition (environment B) -------------------------
    p2 = [
        ("p2_base", (P.V, P.c2, P.p2, P.L2, P.F2, P.delta)),
        ("p2_delta06", (P.V, P.c2, P.p2, P.L2, P.F2, 0.6)),
        ("p2_delta07", (P.V, P.c2, P.p2, P.L2, P.F2, 0.7)),
        ("p2_delta09", (P.V, P.c2, P.p2, P.L2, P.F2, 0.9)),
        ("p2_c4", (P.V, 4.0, P.p2, P.L2, P.F2, P.delta)),
        ("p2_c7", (P.V, 7.0, P.p2, P.L2, P.F2, P.delta)),
        ("p2_c75", (P.V, 7.5, P.p2, P.L2, P.F2, P.delta)),
        ("p2_c2", (P.V, 2.0, P.p2, P.L2, P.F2, P.delta)),
        ("p2_p015", (P.V, 3.0, 0.15, P.L2, P.F2, P.delta)),
        ("p2_p035", (P.V, P.c2, 0.35, P.L2, P.F2, P.delta)),
        ("p2_L5", (P.V, P.c2, P.p2, 5.0, P.F2, P.delta)),
        ("p2_L15", (P.V, P.c2, P.p2, 15.0, P.F2, P.delta)),
        ("p2_F15", (P.V, P.c2, P.p2, P.L2, 15.0, P.delta)),
        ("p2_F30", (P.V, P.c2, P.p2, P.L2, 30.0, P.delta)),
        ("p2_A", (P.V, 5.0, 0.3, 8.0, 25.0, 0.75)),
        ("p2_B", (P.V, 8.0, 0.2, 12.0, 30.0, 0.9)),
        ("p2_C", (P.V, 5.5, 0.4, 6.0, 12.0, 0.85)),
        ("p2_nodisc", (P.V, 9.0, P.p2, P.L2, P.F2, P.delta)),
    ]
    for cid, (V, c, p, L, F, delta) in p2:
        t = _p2_theory(V, c, p, L, F, delta)
        hyper = {"V": float(V), "c": float(c), "p": float(p), "L": float(L),
                 "F": float(F), "delta": float(delta)}
        conds.append({"id": cid, "kind": "p2", "group": "P2", "hyper": hyper, "theory": t})

    # ---- P3: regulatory instruments (environment B) -----------------------
    base3 = (P.H3, P.k3, P.beta3, P.mbar, P.A_M, P.c_s, P.A_S, P.lam, P.A_I, P.c_T, P.A_T)
    p3 = [
        ("p3_base", base3),
        ("p3_H8", (8.0, *base3[1:])),
        ("p3_H12", (12.0, *base3[1:])),
        ("p3_H20", (20.0, *base3[1:])),
        ("p3_H28", (28.0, *base3[1:])),
        ("p3_H35", (35.0, *base3[1:])),
        ("p3_H45", (45.0, *base3[1:])),
        ("p3_H50", (50.0, *base3[1:])),
        ("p3_H70", (70.0, *base3[1:])),
        ("p3_H82", (82.0, *base3[1:])),
        ("p3_H86", (86.0, *base3[1:])),
        ("p3_k80", (base3[0], 80.0, *base3[2:])),
        ("p3_k120", (base3[0], 120.0, *base3[2:])),
        ("p3_beta02", (base3[0], base3[1], 0.2, *base3[3:])),
        ("p3_beta07", (base3[0], base3[1], 0.7, *base3[3:])),
        ("p3_AM1", (base3[0], base3[1], base3[2], base3[3], 1.0, *base3[5:])),
        ("p3_AM4", (base3[0], base3[1], base3[2], base3[3], 4.0, *base3[5:])),
        ("p3_cT16", (*base3[:9], 16.0, base3[10])),
        ("p3_AT1", (*base3[:10], 1.0)),
        ("p3_lam005", (*base3[:7], 0.05, *base3[8:])),
        ("p3_mbar05", (base3[0], base3[1], base3[2], 0.5, *base3[4:])),
        ("p3_cs14", (*base3[:5], 14.0, *base3[6:])),
        ("p3_AS1", (*base3[:6], 1.0, *base3[7:])),
        ("p3_mix", (40.0, 80.0, 0.5, 0.6, 1.5, 12.0, 0.3, 0.2, 0.6, 14.0, 0.5)),
    ]
    D3 = 2000.0
    for cid, (H, k, beta, mbar, A_M, c_s, A_S, lam, A_I, c_T, A_T) in p3:
        t = _p3_theory(H, k, beta, mbar, A_M, c_s, A_S, lam, A_I, c_T, A_T)
        hyper = {"H": float(H), "k": float(k), "beta": float(beta), "mbar": float(mbar),
                 "A_M": float(A_M), "c_s": float(c_s), "A_S": float(A_S),
                 "lam": float(lam), "A_I": float(A_I), "c_T": float(c_T),
                 "A_T": float(A_T), "D": D3, "q0": float(H / D3),
                 "chosen": t["chosen"]}
        conds.append({"id": cid, "kind": "p3", "group": "P3", "hyper": hyper, "theory": t})

    # ---- P4(a): asymmetric firms (environment A) --------------------------
    sh0, kf0 = P.shares, P.kfleet
    p4a = [
        ("p4a_base", (sh0, kf0, P.beta4, P.D4, P.q04)),
        ("p4a_equal", ((0.2, 0.2, 0.2, 0.2, 0.2), kf0, P.beta4, P.D4, P.q04)),
        ("p4a_leader60", ((0.6, 0.1, 0.1, 0.1, 0.1), kf0, P.beta4, P.D4, P.q04)),
        ("p4a_ktail", (sh0, (40.0, 100.0, 100.0, 100.0, 100.0), P.beta4, P.D4, P.q04)),
        ("p4a_ktail150", (sh0, (150.0, 100.0, 100.0, 100.0, 100.0), P.beta4, P.D4, P.q04)),
        ("p4a_beta02", (sh0, kf0, 0.2, P.D4, P.q04)),
        ("p4a_beta08", (sh0, kf0, 0.8, P.D4, P.q04)),
        ("p4a_D3000", (sh0, kf0, P.beta4, 3000.0, P.q04)),
        ("p4a_D8000", (sh0, kf0, P.beta4, 8000.0, P.q04)),
        ("p4a_q002", (sh0, kf0, P.beta4, P.D4, 0.02)),
        ("p4a_flatk", ((0.3, 0.25, 0.2, 0.15, 0.1), (100.0, 100.0, 100.0, 100.0, 100.0),
                       P.beta4, P.D4, P.q04)),
        ("p4a_heavytail", ((0.7, 0.1, 0.08, 0.07, 0.05), kf0, P.beta4, P.D4, P.q04)),
    ]
    for cid, (shares, kfleet, beta, D, q0) in p4a:
        t = _p4a_theory(shares, kfleet, beta, D, q0)
        hyper = {"shares": [float(x) for x in shares],
                 "kfleet": [float(x) for x in kfleet],
                 "beta": float(beta), "D": float(D), "q0": float(q0)}
        conds.append({"id": cid, "kind": "p4a", "group": "P4a", "hyper": hyper, "theory": t})

    # ---- P4(b): KKT water-filling (environment A) -------------------------
    h0 = [th.p4_harm(P.D4, P.q04, s) for s in sh0]
    p4b = [
        ("p4b_base", (h0, kf0, P.beta4, P.S4, P.gamma, P.B4)),
        ("p4b_B1", (h0, kf0, P.beta4, P.S4, P.gamma, 1.0)),
        ("p4b_B2", (h0, kf0, P.beta4, P.S4, P.gamma, 2.0)),
        ("p4b_B5", (h0, kf0, P.beta4, P.S4, P.gamma, 5.0)),
        ("p4b_B8", (h0, kf0, P.beta4, P.S4, P.gamma, 8.0)),
        ("p4b_S15", (h0, kf0, P.beta4, 15.0, P.gamma, P.B4)),
        ("p4b_S60", (h0, kf0, P.beta4, 60.0, P.gamma, P.B4)),
        ("p4b_gam05", (h0, kf0, P.beta4, P.S4, 0.5, P.B4)),
        ("p4b_gam20", (h0, kf0, P.beta4, P.S4, 2.0, P.B4)),
        ("p4b_k50", (h0, (50.0, 100.0, 100.0, 100.0, 100.0), P.beta4, P.S4, P.gamma, P.B4)),
        ("p4b_double", ([2.0 * x for x in h0], kf0, P.beta4, P.S4, P.gamma, P.B4)),
        ("p4b_flat", ([10.0, 10.0, 10.0, 10.0, 10.0], kf0, P.beta4, P.S4, P.gamma, P.B4)),
    ]
    for cid, (H, kfleet, beta, S, gamma, B) in p4b:
        t = _p4b_theory(H, kfleet, beta, S, gamma, B)
        hyper = {"H": [float(x) for x in H], "kfleet": [float(x) for x in kfleet],
                 "beta": float(beta), "S": float(S), "gamma": float(gamma),
                 "B": float(B), "mu": t["mu"], "xs": t["x"]}
        conds.append({"id": cid, "kind": "p4b", "group": "P4b", "hyper": hyper, "theory": t})

    # ---- P5: noisy audit and safety-washing (environment B) ---------------
    base5 = (P.c5, P.cw, P.beta5, P.D5, P.qH, P.qL, P.theta, P.alpha, P.S5, P.F5, P.A5, P.CF)
    p5 = [
        ("p5_base", base5),
        ("p5_theta05", (*base5[:6], 0.5, *base5[7:])),
        ("p5_theta09", (*base5[:6], 0.9, *base5[7:])),
        ("p5_alpha005", (*base5[:7], 0.05, *base5[8:])),
        ("p5_alpha02", (*base5[:7], 0.2, *base5[8:])),
        ("p5_S25", (*base5[:8], 25.0, *base5[9:])),
        ("p5_S60", (*base5[:8], 60.0, *base5[9:])),
        ("p5_F40", (*base5[:9], 40.0, *base5[10:])),
        ("p5_c28", (28.0, *base5[1:])),
        ("p5_c40", (40.0, *base5[1:])),
        ("p5_qL04", (*base5[:5], 0.04, *base5[6:])),
        ("p5_beta02", (*base5[:2], 0.2, *base5[3:])),
        ("p5_A20", (*base5[:10], 20.0, base5[11])),
        ("p5_A5", (*base5[:10], 5.0, base5[11])),
        ("p5_CF60", (*base5[:11], 60.0)),
        ("p5_mixA", (36.0, 2.0, 0.6, 1200.0, 0.01, 0.05, 0.5, 0.15, 50.0, 25.0, 8.0, 25.0)),
        ("p5_mixB", (35.0, 3.0, 0.4, 800.0, 0.02, 0.08, 0.6, 0.05, 30.0, 15.0, 12.0, 40.0)),
        ("p5_mixC", (30.0, 2.0, 0.5, 1500.0, 0.01, 0.03, 0.8, 0.1, 35.0, 30.0, 7.0, 20.0)),
    ]
    for cid, (c, cw, beta, D, qH, qL, theta, alpha, S, F, A, CF) in p5:
        t = _p5_theory(c, cw, beta, D, qH, qL, theta, alpha, S, F, A, CF)
        hyper = {"c": float(c), "cw": float(cw), "beta": float(beta), "D": float(D),
                 "qH": float(qH), "qL": float(qL), "theta": float(theta),
                 "alpha": float(alpha), "S": float(S), "F": float(F), "A": float(A),
                 "CF": float(CF), "q_star": t["q_star"], "x_star": t["x_star"]}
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
        rows = [en.run_race(h["k"], h["beta"], h["D"], h["q0"], h["R"], h["a_star"],
                            h["a_dev"], seed + s) for s in range(N_SEEDS)]
        raw = {k: [float(r[k]) for r in rows]
               for k in ("share", "accident", "accident_dev", "payoff", "dev_gain")}
    elif kind == "p2":
        rows = [ek.run_repeat(h["V"], h["c"], h["p"], h["L"], h["F"], h["delta"], seed + s)
                for s in range(N_SEEDS)]
        raw = {k: [float(r[k]) for r in rows] for k in ("surplus", "v_coop", "v_dev")}
    elif kind == "p3":
        D, q0, k = h["D"], h["q0"], h["k"]
        t = c["theory"]
        specs = {
            "N": (t["a_N"], 0.0, 1.0),
            "M": (t["a_M"], h["A_M"], 1.0),
            "S": (t["a_S"], h["A_S"], 1.0),
            "I": (t["a_I"], h["A_I"], 1.0 + h["lam"]),
            "T": (t["a_T"], h["A_T"], 1.0),
        }
        keys = ("N", "M", "S", "I", "T")
        raw = {("cost_" + z): [] for z in keys}
        raw["acc_rate"] = []
        for s in range(N_SEEDS):
            for j, z in enumerate(keys):
                a_z, admin, lm = specs[z]
                r = ek.run_instrument(D, q0, a_z, k, admin, lm, seed + 100000 * (j + 1) + s)
                raw["cost_" + z].append(float(r["cost"]))
                if z == h["chosen"]:
                    raw["acc_rate"].append(float(r["acc_rate"]))
    elif kind == "p4a":
        rows = [en.run_asym(h["shares"], h["kfleet"], h["beta"], h["D"], h["q0"],
                            seed + s) for s in range(N_SEEDS)]
        n = len(h["shares"])
        raw = {}
        for i in range(n):
            raw["harm_%d" % i] = [float(r["harm_%d" % i]) for r in rows]
            raw["acc_%d" % i] = [float(r["acc_%d" % i]) for r in rows]
    elif kind == "p4b":
        rows = [en.run_inspect(h["xs"], h["mu"], seed + s) for s in range(N_SEEDS)]
        n = len(h["xs"])
        raw = {"p_%d" % i: [float(r["p_%d" % i]) for r in rows] for i in range(n)}
    elif kind == "p5":
        rows = [ek.run_wash(h["q_star"], h["x_star"], h["c"], h["cw"], h["D"], h["qH"],
                            h["qL"], h["beta"], h["theta"], h["alpha"], h["S"], h["F"],
                            h["A"], h["CF"], seed + s) for s in range(N_SEEDS)]
        raw = {k: [float(r[k]) for r in rows]
               for k in ("x", "q", "cost_comply", "cost_wash", "audit_net", "J")}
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
    merged = {"meta": {"study": "S24", "n_seeds": N_SEEDS, "b_boot": B_BOOT,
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

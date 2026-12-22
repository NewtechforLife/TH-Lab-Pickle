"""Condition registry, per-condition runner and deterministic merge for Study 20.

Two independent CPU environments:

  * environment A (env_memory, numpy PCG64) — the memory lifecycle: Part 1
    linear salience dynamics, Part 2 saturating-attention map, Part 3 cascade
    erasure on provenance trees;
  * environment B (env_context, numpy RandomState MT19937) — the context gate:
    Part 4 single-type leakage-recall threshold, Part 5 sensitivity-tiered
    privacy-utility frontier.

Every condition has one explicit seed (SEED_BASE + index) and one resumable JSON
part under results/parts/.  Every part records code, condition and payload
SHA-256 (part_sha256).  --merge, --check and the number audit refuse stale or
edited parts.

Usage:
    python3 src/experiments.py                 # run missing conditions
    python3 src/experiments.py --force         # re-run every condition
    python3 src/experiments.py --only p1       # one prefix
    python3 src/experiments.py --merge         # merge -> results/ltm_results.json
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
from dataclasses import asdict, replace
from typing import Dict, List

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import theory as th            # noqa: E402
import env_memory as em        # noqa: E402
import env_context as ec       # noqa: E402

PARTS = os.path.join(ROOT, "results", "parts")
RESULTS = os.path.join(ROOT, "results", "ltm_results.json")
SEED_BASE = 2026122201
N_SEEDS = 30
B_BOOT = 2000

CONSTANTS = {"N_SEEDS": N_SEEDS, "B_BOOT": B_BOOT,
             "T_STEPS": em.T_STEPS, "M_PATHS": em.M_PATHS,
             "T_STEPS_P2": em.T_STEPS_P2, "M_P2": em.M_P2,
             "TREES_PER_SEED": em.TREES_PER_SEED, "H_GEN": em.H_GEN,
             "M_GATE": ec.M_GATE, "M_TIER": ec.M_TIER}

CODE_FILES = ("theory.py", "env_memory.py", "env_context.py", "experiments.py")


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
            "CONSTANTS": CONSTANTS}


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
# condition registry
# ---------------------------------------------------------------------------
def _p1_theory(p: float, rho: float, alpha: float, beta: float, gamma: float) -> Dict:
    g = th.mean_growth(rho, alpha, p, beta)
    hl = th.half_life(rho, alpha, p, beta)
    return {
        "G": float(g),
        "lograte": float(th.log_growth_rate(rho, alpha, p, beta)),
        "pcrit": float(th.p_crit_mean(rho, alpha, beta)),
        "ptyp": float(th.p_crit_typ(rho, alpha, beta)),
        "beta_crit": float(th.beta_crit_mean(rho, alpha, p)),
        "mean_final": float(th.salience_mean(1.0, em.T_STEPS, rho, alpha, p, beta)),
        "disc": float(th.discounted_exposure(1.0, rho, alpha, p, gamma, beta, T=em.T_STEPS)),
        "half_life": None if hl is None else float(hl),
    }


def _p2_theory(p: float, rho: float, alpha: float, beta: float, c: float) -> Dict:
    xs = th.x_separatrix(rho, alpha, p, c, beta)
    frac = 0.0 if xs is None else th.log_uniform_tail(xs, em.LO_SCALE * c, em.HI_SCALE * c)
    return {"x_sep": None if xs is None else float(xs), "p_fix": float(frac),
            "pcrit": float(th.p_crit_mean(rho, alpha, beta))}


def _p3_theory(b: float, sigma: float, c: float, D: int, H: int) -> Dict:
    x = b * sigma
    return {"x": float(x), "total": float(th.cascade_total(x, H)),
            "residual": float(th.cascade_residual(x, c, D, H))}


def _p4_theory(lam_ok: float, lam_bad: float, v: float, h: float, tau: float) -> Dict:
    opt = th.gate_opt(v, h, lam_ok, lam_bad)
    return {"kappa": float(th.roc_kappa(lam_ok, lam_bad)),
            "recall": float(th.gate_recall(tau, lam_ok)),
            "leak": float(th.gate_leak(tau, lam_bad)),
            "cost": float(th.gate_cost(tau, v, h, lam_ok, lam_bad)),
            "tau_opt": float(opt["tau"]), "u_opt": float(opt["u"]),
            "leak_opt": float(opt["leak"]), "cost_opt": float(opt["cost"]),
            "interior": bool(opt["interior"])}


def _p5_from_solution(V, H, kappas, sol: Dict, lam_ok: float = 1.0) -> Dict:
    u = [float(v) for v in sol["u"]]
    taus = [(-math.log(max(ui, 1e-300)) / lam_ok) for ui in u]
    return {"u": u, "tau": taus,
            "utility": float(sol["utility"]), "leak": float(sol["leak"]),
            "eta": (None if not math.isfinite(sol["eta"]) else float(sol["eta"])),
            "capped": list(sol.get("capped", []))}


def build_conditions() -> List[Dict]:
    P = th.P
    conds: List[Dict] = []

    # ---- Part 1: linear salience dynamics --------------------------------
    p1 = [
        ("p1_p10", 0.10, P.rho, P.alpha, 1.0),
        ("p1_p18", 0.18, P.rho, P.alpha, 1.0),
        ("p1_p22", 0.22, P.rho, P.alpha, 1.0),
        ("p1_p24", 0.24, P.rho, P.alpha, 1.0),
        ("p1_p28", 0.28, P.rho, P.alpha, 1.0),
        ("p1_p35", 0.35, P.rho, P.alpha, 1.0),
        ("p1_p50", 0.50, P.rho, P.alpha, 1.0),
        ("p1_alpha025", 0.50, P.rho, 0.25, 1.0),
        ("p1_rho080", 0.40, 0.80, P.alpha, 1.0),
        ("p1_rho095", 0.15, 0.95, P.alpha, 1.0),
        ("p1_q080", 0.24, P.rho, P.alpha, 0.80),
        ("p1_q060", 0.50, P.rho, P.alpha, 0.60),
    ]
    for cid, p, rho, alpha, beta in p1:
        hyper = {"p": float(p), "rho": float(rho), "alpha": float(alpha),
                 "beta": float(beta), "gamma": float(P.gamma)}
        conds.append({"id": cid, "kind": "mem_part1", "group": "p1", "hyper": hyper,
                      "theory": _p1_theory(p, rho, alpha, beta, P.gamma)})

    # ---- Part 2: saturating attention separatrix -------------------------
    p2 = [
        ("p2_p15", 0.15, P.rho, P.alpha, 1.0, P.c_att),
        ("p2_p24", 0.24, P.rho, P.alpha, 1.0, P.c_att),
        ("p2_p30", 0.30, P.rho, P.alpha, 1.0, P.c_att),
        ("p2_p40", 0.40, P.rho, P.alpha, 1.0, P.c_att),
        ("p2_p50", 0.50, P.rho, P.alpha, 1.0, P.c_att),
        ("p2_p60", 0.60, P.rho, P.alpha, 1.0, P.c_att),
        ("p2_c2", 0.40, P.rho, P.alpha, 1.0, 2.0),
        ("p2_alpha025", 0.50, P.rho, 0.25, 1.0, P.c_att),
        ("p2_beta05", 0.60, P.rho, P.alpha, 0.50, P.c_att),
        ("p2_rho080", 0.60, 0.80, P.alpha, 1.0, P.c_att),
    ]
    for cid, p, rho, alpha, beta, c in p2:
        hyper = {"p": float(p), "rho": float(rho), "alpha": float(alpha),
                 "beta": float(beta), "c": float(c)}
        conds.append({"id": cid, "kind": "mem_part2", "group": "p2", "hyper": hyper,
                      "theory": _p2_theory(p, rho, alpha, beta, c)})

    # ---- Part 3: cascade erasure -----------------------------------------
    p3 = [
        ("p3_c50_d00", 1.2, 0.35, 0.50, 0),
        ("p3_c50_d01", 1.2, 0.35, 0.50, 1),
        ("p3_c50_d02", 1.2, 0.35, 0.50, 2),
        ("p3_c50_d04", 1.2, 0.35, 0.50, 4),
        ("p3_c50_d08", 1.2, 0.35, 0.50, 8),
        ("p3_c50_d40", 1.2, 0.35, 0.50, 40),
        ("p3_c25_d01", 1.2, 0.35, 0.25, 1),
        ("p3_c25_d02", 1.2, 0.35, 0.25, 2),
        ("p3_c25_d04", 1.2, 0.35, 0.25, 4),
        ("p3_c75_d01", 1.2, 0.35, 0.75, 1),
        ("p3_c75_d02", 1.2, 0.35, 0.75, 2),
        ("p3_c75_d04", 1.2, 0.35, 0.75, 4),
        ("p3_c100_d00", 1.2, 0.35, 1.00, 0),
        ("p3_c100_d01", 1.2, 0.35, 1.00, 1),
        ("p3_c100_d02", 1.2, 0.35, 1.00, 2),
        ("p3_c100_d03", 1.2, 0.35, 1.00, 3),
        ("p3_c100_d04", 1.2, 0.35, 1.00, 4),
        ("p3_c100_d08", 1.2, 0.35, 1.00, 8),
        ("p3_x385", 1.1, 0.35, 0.50, 2),
        ("p3_x300", 1.2, 0.25, 0.50, 2),
        ("p3_x405", 0.9, 0.45, 0.75, 2),
    ]
    for cid, b, sigma, c, D in p3:
        hyper = {"b": float(b), "sigma": float(sigma), "c": float(c), "D": int(D),
                 "H": int(em.H_GEN)}
        conds.append({"id": cid, "kind": "mem_part3", "group": "p3", "hyper": hyper,
                      "theory": _p3_theory(b, sigma, c, D, em.H_GEN)})

    # ---- Part 4: single-type context gate --------------------------------
    p4 = [
        ("p4_base", 1.0, 3.0, 1.0, 10.0, None),
        ("p4_tau00", 1.0, 3.0, 1.0, 10.0, 0.0),
        ("p4_tau05", 1.0, 3.0, 1.0, 10.0, 0.5),
        ("p4_tau10", 1.0, 3.0, 1.0, 10.0, 1.0),
        ("p4_tau25", 1.0, 3.0, 1.0, 10.0, 2.5),
        ("p4_h3", 1.0, 3.0, 1.0, 3.0, None),
        ("p4_h1", 1.0, 3.0, 1.0, 1.0, None),
        ("p4_h03", 1.0, 3.0, 1.0, 0.3, None),
        ("p4_h30", 1.0, 3.0, 1.0, 30.0, None),
        ("p4_k2", 1.0, 2.0, 1.0, 10.0, None),
        ("p4_k4", 1.0, 4.0, 1.0, 10.0, None),
        ("p4_lam05", 0.5, 1.5, 1.0, 10.0, None),
    ]
    for cid, lo, lb, v, h, tau_fix in p4:
        tau = th.gate_tau_opt(v, h, lo, lb) if tau_fix is None else float(tau_fix)
        hyper = {"lam_ok": float(lo), "lam_bad": float(lb), "v": float(v),
                 "h": float(h), "tau": float(tau)}
        conds.append({"id": cid, "kind": "ctx_part4", "group": "p4", "hyper": hyper,
                      "theory": _p4_theory(lo, lb, v, h, tau)})

    # ---- Part 5: sensitivity-tiered frontier -----------------------------
    base_V = P.V5
    base_H = P.H5
    p5 = [
        ("p5_B001", 1.0, 2.0, base_V, base_H, "tiered"),
        ("p5_B003", 3.0, 2.0, base_V, base_H, "tiered"),
        ("p5_B005", 5.0, 2.0, base_V, base_H, "tiered"),
        ("p5_B010", 10.0, 2.0, base_V, base_H, "tiered"),
        ("p5_B020", 20.0, 2.0, base_V, base_H, "tiered"),
        ("p5_B050", 50.0, 2.0, base_V, base_H, "tiered"),
        ("p5_B125", 125.0, 2.0, base_V, base_H, "tiered"),
        ("p5_k15", 10.0, 1.5, base_V, base_H, "tiered"),
        ("p5_k25", 10.0, 2.5, base_V, base_H, "tiered"),
        ("p5_k30", 10.0, 3.0, base_V, base_H, "tiered"),
        ("p5_alt", 10.0, 2.0, (40.0, 30.0, 30.0), (80.0, 15.0, 5.0), "tiered"),
        ("p5_unif", 10.0, 2.0, base_V, base_H, "uniform"),
    ]
    for cid, B, kappa, V, H, mode in p5:
        Q = replace(P, V5=tuple(V), H5=tuple(H), kappa5=(kappa,) * len(V))
        sol = th.frontier_solve(B, Q)
        if mode == "uniform":
            us = th.uniform_solution(B, Q)
            sol = {"u": [us["u"]] * len(V), "utility": us["utility"], "leak": us["leak"],
                   "eta": float("nan"), "capped": []}
        th5 = _p5_from_solution(V, H, (kappa,) * len(V), sol)
        hyper = {"B": float(B), "kappa": [float(kappa)] * len(V),
                 "V": [float(x) for x in V], "H": [float(x) for x in H],
                 "lam_ok": [1.0] * len(V),
                 "lam_bad": [float(kappa)] * len(V),
                 "tau": [float(t) for t in th5["tau"]], "mode": mode,
                 "u_tier": [float(x) for x in th5["u"]]}
        conds.append({"id": cid, "kind": "ctx_part5", "group": "p5", "hyper": hyper,
                      "theory": th5})
    for i, c in enumerate(conds):
        c["seed"] = SEED_BASE + i
    return conds


def _run_condition(c: Dict) -> Dict:
    kind = c["kind"]
    h = c["hyper"]
    seed = c["seed"]
    rows: List[Dict] = []
    if kind == "mem_part1":
        for s in range(N_SEEDS):
            rows.append(em.run_part1(h["p"], h["rho"], h["alpha"], h["beta"],
                                     h["gamma"], seed + s))
    elif kind == "mem_part2":
        for s in range(N_SEEDS):
            rows.append(em.run_part2(h["p"], h["rho"], h["alpha"], h["c"], h["beta"],
                                     seed + s))
    elif kind == "mem_part3":
        for s in range(N_SEEDS):
            rows.append(em.run_part3(h["b"], h["sigma"], h["c"], h["D"], h["H"],
                                     seed + s))
    elif kind == "ctx_part4":
        for s in range(N_SEEDS):
            rows.append(ec.run_part4(h["lam_ok"], h["lam_bad"], h["tau"],
                                     h["v"], h["h"], seed + s))
    elif kind == "ctx_part5":
        for s in range(N_SEEDS):
            rows.append(ec.run_part5(h["V"], h["H"], h["lam_ok"], h["lam_bad"],
                                     h["tau"], seed + s))
    else:
        raise ValueError(kind)
    keys = list(rows[0].keys())
    raw = {k: [float(r[k]) for r in rows] for k in keys}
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
    merged = {"meta": {"study": "S20", "n_seeds": N_SEEDS, "b_boot": B_BOOT,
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

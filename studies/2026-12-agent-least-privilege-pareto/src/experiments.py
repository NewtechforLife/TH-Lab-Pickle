"""Condition registry, per-condition runner and deterministic merge for Study 19.

Two independent CPU environments:

  * environment A (env_stream) — task-stream simulator (numpy PCG64): Part 1
    tiered/blanket grant policies, Part 2 just-in-time leases;
  * environment B (env_branch) — explicit branching and gate simulator
    (numpy RandomState MT19937): Part 3 chained tool calls, Part 4 approval-gate
    residual harm.

Every condition has one explicit seed (SEED_BASE + index) and one resumable JSON
part under results/parts/.  Every part records code, condition and payload
SHA-256 (part_sha256).  --merge, --check and the number audit refuse stale or
edited parts.

Usage:
    python3 src/experiments.py                 # run missing conditions
    python3 src/experiments.py --force         # re-run every condition
    python3 src/experiments.py --only p1       # one prefix
    python3 src/experiments.py --merge         # merge -> results/lpp_results.json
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
import env_stream as es        # noqa: E402
import env_branch as eb        # noqa: E402

PARTS = os.path.join(ROOT, "results", "parts")
RESULTS = os.path.join(ROOT, "results", "lpp_results.json")
SEED_BASE = 2026122001
N_SEEDS = 30
B_BOOT = 2000

CONSTANTS = {"N_SEEDS": N_SEEDS, "B_BOOT": B_BOOT, "M_TASKS": es.M_TASKS,
             "T_STEPS": es.T_STEPS, "R_REPS": eb.R_REPS, "GEN_CAP": eb.GEN_CAP,
             "TOTAL_CAP": eb.TOTAL_CAP, "SESSIONS": eb.SESSIONS}

CODE_FILES = ("theory.py", "env_stream.py", "env_branch.py", "experiments.py")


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
def _p1_hyper(x, mode) -> Dict:
    return {"x": [float(v) for v in x], "mode": mode}


def _p1_theory(x, P: th.Params) -> Dict:
    H = th.tier_harm(P.U, P.kappa)
    return {"utility": float(sum(u * v for u, v in zip(P.U, x))),
            "harm": float(sum(h * v for h, v in zip(H, x)))}


def _p2_theory(L, P: th.Params) -> Dict:
    return {"harm_rate": float(th.jit_harm(L, P)),
            "approval_rate": float(th.jit_r(L, P.p_use)) if L > 0 else 0.0,
            "cost": float(th.jit_cost_L(L, P))}


def _p3_theory(b, tau, s, g, d) -> Dict:
    R = th.repro(b, tau, s, g, d)
    return {"R": float(R), "supercritical": bool(R > 1.0),
            "outbreak_prob": float(th.outbreak_prob(R)) if R > 1.0 else 0.0,
            "mean_total": float(th.expected_total(R)) if R < 1.0 else None}


def _p4_theory(lam, P: th.Params) -> Dict:
    return {"residual": float(th.residual_harm(lam, P))}


def build_conditions() -> List[Dict]:
    P = th.P
    conds: List[Dict] = []

    # ---- Part 1: static tiering ------------------------------------------
    x_base = th.frontier_allocation(P.B_base, P)
    x_base_vec = [x_base[i] for i in range(len(P.U))]
    p1 = [
        ("p1_tier_v1", [1.0, 0.0, 0.0], "tiered"),
        ("p1_tier_v2", [1.0, 1.0, 0.0], "tiered"),
        ("p1_tier_v3", [1.0, 1.0, 1.0], "tiered"),
        ("p1_tier_base", x_base_vec, "tiered"),
        ("p1_tier_mid", [0.5, 1.0, 0.0], "tiered"),
        ("p1_tier_q", [1.0, 0.25, 0.0], "tiered"),
        ("p1_blanket_one", [1.0, 1.0, 1.0], "blanket"),
        ("p1_blanket_half", [0.5, 0.5, 0.5], "blanket"),
        ("p1_blanket_base", [P.B_base / th.harm_tot(P)] * 3, "blanket"),
    ]
    for cid, x, mode in p1:
        conds.append({"id": cid, "kind": "stream_part1", "group": "p1",
                      "hyper": _p1_hyper(x, mode), "theory": _p1_theory(x, P)})

    # ---- Part 2: JIT leases ----------------------------------------------
    p2L = [("p2_L1", 1, {}), ("p2_L2", 2, {}), ("p2_L3", 3, {}), ("p2_L4", 4, {}),
           ("p2_L5", 5, {}), ("p2_L6", 6, {}), ("p2_L8", 8, {}), ("p2_L12", 12, {}),
           ("p2_static", 0, {}),
           ("p2_lam002", 3, {"lam_a": 0.002}), ("p2_lam005", 3, {"lam_a": 0.005}),
           ("p2_lam050", 3, {"lam_a": 0.05}),
           ("p2_alpha020", 3, {"alpha": 0.2}), ("p2_alpha050", 3, {"alpha": 0.5})]
    for cid, L, over in p2L:
        Q = th.Params(**{**P.as_dict(), **over})
        conds.append({"id": cid, "kind": "stream_part2", "group": "p2",
                      "hyper": {"L": int(L), "p_use": Q.p_use, "lam_a": Q.lam_a,
                                "h": Q.h, "alpha": Q.alpha, "c_a": Q.c_a, "c_f": Q.c_f},
                      "theory": _p2_theory(L, Q)})

    # ---- Part 3: branching chains ----------------------------------------
    grid = [("p3_g0_s0", 0.0, 0.0), ("p3_g0_s20", 0.0, 0.2), ("p3_g0_s40", 0.0, 0.4),
            ("p3_g20_s0", 0.2, 0.0), ("p3_g20_s20", 0.2, 0.2), ("p3_g20_s40", 0.2, 0.4),
            ("p3_g40_s0", 0.4, 0.0), ("p3_g40_s20", 0.4, 0.2), ("p3_g40_s40", 0.4, 0.4),
            ("p3_g60_s0", 0.6, 0.0), ("p3_g60_s20", 0.6, 0.2), ("p3_g60_s40", 0.6, 0.4),
            ("p3_base", P.g_base, P.s_base), ("p3_g70_s10", 0.7, 0.1),
            ("p3_g80_s20", 0.8, 0.2), ("p3_g50_s30", 0.5, 0.3)]
    for cid, g, s in grid:
        conds.append({"id": cid, "kind": "branch_part3", "group": "p3",
                      "hyper": {"b": P.b, "tau": P.tau, "s": float(s), "g": float(g),
                                "d": P.d_gate},
                      "theory": _p3_theory(P.b, P.tau, s, g, P.d_gate)})

    # ---- Part 4: approval allocation -------------------------------------
    for A in (0.0, 5.0, 10.0, 20.0, 40.0):
        sol = th.kkt_solve(A, P)
        conds.append({"id": "p4_kkt_A%02d" % int(A), "kind": "gate_part4", "group": "p4",
                      "hyper": {"lam": [float(v) for v in sol["lam"]], "A": float(A),
                                "H": list(P.H4), "f": list(P.f4), "d0": P.d0,
                                "lam0": P.lam0, "alloc": "kkt"},
                      "theory": _p4_theory(sol["lam"], P)})
        uni = th.uniform_allocation(A, len(P.H4))
        conds.append({"id": "p4_uniform_A%02d" % int(A), "kind": "gate_part4", "group": "p4",
                      "hyper": {"lam": [float(v) for v in uni], "A": float(A),
                                "H": list(P.H4), "f": list(P.f4), "d0": P.d0,
                                "lam0": P.lam0, "alloc": "uniform"},
                      "theory": _p4_theory(uni, P)})
    for i, c in enumerate(conds):
        c["seed"] = SEED_BASE + i
    return conds


# ---------------------------------------------------------------------------
# runner
# ---------------------------------------------------------------------------
def _run_condition(c: Dict) -> Dict:
    P = th.P
    kind = c["kind"]
    h = c["hyper"]
    seed = c["seed"]
    raw: Dict[str, List[float]] = {}
    if kind == "stream_part1":
        rows = [es.run_part1(h["x"], P, seed + s) for s in range(N_SEEDS)]
    elif kind == "stream_part2":
        Q = th.Params(**{**P.as_dict(), "p_use": h["p_use"], "lam_a": h["lam_a"], "h": h["h"],
                         "alpha": h["alpha"], "c_a": h["c_a"], "c_f": h["c_f"]})
        rows = [es.run_part2(h["L"], Q, seed + s) for s in range(N_SEEDS)]
    elif kind == "branch_part3":
        rows = [eb.run_part3(h["b"], h["tau"], h["s"], h["g"], h["d"], seed + s)
                for s in range(N_SEEDS)]
    elif kind == "gate_part4":
        rows = [eb.run_part4(h["lam"], h["H"], h["f"], h["d0"], h["lam0"], seed + s)
                for s in range(N_SEEDS)]
    else:
        raise ValueError(kind)
    keys = list(rows[0].keys())
    for k in keys:
        raw[k] = [float(r[k]) for r in rows]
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
    merged = {"meta": {"study": "S19", "n_seeds": N_SEEDS, "b_boot": B_BOOT,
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
        print("merged %d conditions -> %s" % (len(m["conditions"]), os.path.relpath(RESULTS, ROOT)))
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

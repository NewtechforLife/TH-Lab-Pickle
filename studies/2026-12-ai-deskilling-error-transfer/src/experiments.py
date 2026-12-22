"""Condition registry, per-condition runner and deterministic merge for Study 21.

Two independent CPU environments:

  * environment A (env_deskill, numpy PCG64) — the skill lifecycle: P1 skill
    dynamics and collapse, P3a blind-practice fraction, P5a recovery transient;
  * environment B (env_team, numpy RandomState / MT19937) — discrete team
    decisions and tier harm events: P2 error-transfer reversal, P3b review-error
    ceiling, P4 risk-tiered allocation, P5b safe reliance ceiling.

Every condition has one explicit seed (SEED_BASE + index) and one resumable JSON
part under results/parts/.  Every part records code, condition and payload
SHA-256 (part_sha256).  --merge, --check and the number audit refuse stale or
edited parts.

Usage:
    python3 src/experiments.py                 # run missing conditions
    python3 src/experiments.py --force         # re-run every condition
    python3 src/experiments.py --only p2       # one prefix
    python3 src/experiments.py --merge         # merge -> results/deskilling_results.json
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
import env_deskill as ed       # noqa: E402
import env_team as et          # noqa: E402

PARTS = os.path.join(ROOT, "results", "parts")
RESULTS = os.path.join(ROOT, "results", "deskilling_results.json")
SEED_BASE = 2026122201
N_SEEDS = 30
B_BOOT = 2000

CONSTANTS = {"N_SEEDS": N_SEEDS, "B_BOOT": B_BOOT,
             "T_STEPS": ed.T_STEPS, "T_TRANS": ed.T_TRANS,
             "M_AGENTS": ed.M_AGENTS, "N_MICRO": ed.N_MICRO,
             "INIT_SKILL": ed.INIT_SKILL,
             "M_DEC": et.M_DEC, "M_HARM": et.M_HARM}

CODE_FILES = ("theory.py", "env_deskill.py", "env_team.py", "experiments.py")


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
# theory blocks
# ---------------------------------------------------------------------------
def _p1_theory(a: float, lam: float, d: float, gam: float) -> Dict:
    return {"s_star": float(th.skill_steady(a, lam, d, gam)),
            "a_crit": float(th.a_crit(lam, d, gam)),
            "rho": float(th.conv_factor(a, lam)),
            "collapsed": 1.0 if th.is_collapsed(a, lam, d, gam) else 0.0}


def _p2_theory(a: float, e: float, q0: float, v0: float, v1: float, lam: float,
               d: float, gam: float) -> Dict:
    s = th.skill_steady(a, lam, d, gam)
    et_err = th.team_error(a, e, v0, v1, lam, d, gam)
    thr = th.reversal_threshold(e, q0, v0, v1, lam, d, gam)
    return {"s_star": float(s), "catch": float(th.catch_prob(s, v0, v1)),
            "E_T": float(et_err), "q0": float(q0), "diff": float(et_err - q0),
            "a_rev": None if thr is None else float(thr),
            "a_crit": float(th.a_crit(lam, d, gam)),
            "e_low": float(th.e_low(q0, v0)),
            "e_high": float(th.e_high(q0, v0, v1, lam, d)),
            "regime": th.reversal_regime(e, q0, v0, v1, lam, d)}


def _p3a_theory(a: float, s_floor: float, lam: float, d: float, gam: float) -> Dict:
    r = th.blind_fraction(s_floor, a, lam, d, gam)
    q_eff = a * (1.0 - r)
    return {"q_max": float(th.q_max(s_floor, lam, d, gam)),
            "r_min": float(r), "q_eff": float(q_eff),
            "s_star_eff": float(th.skill_steady(q_eff, lam, d, gam)),
            "s_floor": float(s_floor)}


def _p3b_theory(target: float, e: float, k: int, v0: float, v1: float, s: float) -> Dict:
    v = th.catch_prob(s, v0, v1)
    sr = th.s_req(target, e, k, v0, v1)
    return {"v_req": float(th.v_req(target, e, k)),
            "s_req": None if sr is None else float(sr),
            "v": float(v), "error": float(e * (1.0 - v) ** k),
            "target": float(target), "k": float(k)}


def _p4_theory(B: float, harms, kappa: float) -> Dict:
    sol = th.tiered_allocate(B, harms, kappa)
    uni = th.uniform_allocate(B, harms, kappa)
    n = len(harms)
    return {"h_cut": float(sol["h_cut"]), "residual": float(sol["residual"]),
            "uniform_residual": float(uni["residual"]),
            "baseline": float(sol["baseline"]), "reduction": float(sol["reduction"]),
            "uniform_reduction": float(uni["reduction"]),
            "eta": float(sol["eta"]),
            "active_n": int(len(sol["active"])),
            "x": [float(v) for v in sol["x"]],
            "x_uniform": [float(v) for v in uni["x"]]}


def _p5a_theory(a1: float, lam: float, d: float, gam: float, s_init: float,
                s_floor: float) -> Dict:
    ss = th.skill_star(a1, lam, d, gam)
    rho = th.conv_factor(a1, lam)
    t_half = th.recovery_halflife(a1, lam)
    tc = th.recovery_time_cont(s_init, s_floor, a1, lam, d, gam)
    t_reach = int(math.ceil(tc - 1e-12))
    return {"s_star": float(ss), "rho": float(rho),
            "s_T": float(th.skill_transient(s_init, ed.T_TRANS, a1, lam, d, gam)),
            "t_half": float(t_half), "t_half_ceil": int(math.ceil(t_half - 1e-12)),
            "t_reach": float(tc), "t_reach_ceil": t_reach,
            "mid": float(0.5 * (s_init + ss))}


def _p5b_theory(r: float, k: float, target: float, e: float, v0: float, v1: float,
                lam: float, d: float, gam: float) -> Dict:
    amax = th.reliance_ceiling(r, k, target, e, v0, v1, lam, d, gam)
    qs = th.q_safe(k, target, e, v0, v1, lam, d, gam)
    q_eff = amax * (1.0 - r)
    s_eff = th.skill_steady(q_eff, lam, d, gam)
    v = th.catch_prob(s_eff, v0, v1)
    err = th.team_error(q_eff, e, v0, v1, lam, d, gam, k)
    return {"a_max": float(amax), "q_safe": None if qs is None else float(qs),
            "q_eff": float(q_eff), "s_eff": float(s_eff), "v": float(v),
            "error": float(err), "capped": 1.0 if amax >= 1.0 else 0.0,
            "target": float(target)}


# ---------------------------------------------------------------------------
# condition registry
# ---------------------------------------------------------------------------
def build_conditions() -> List[Dict]:
    P = th.P
    conds: List[Dict] = []

    # ---- P1: skill dynamics and collapse (environment A) ------------------
    p1 = [
        ("p1_a000", 0.00, P.lam, P.d, P.gam),
        ("p1_a010", 0.10, P.lam, P.d, P.gam),
        ("p1_a020", 0.20, P.lam, P.d, P.gam),
        ("p1_a030", 0.30, P.lam, P.d, P.gam),
        ("p1_a040", 0.40, P.lam, P.d, P.gam),
        ("p1_a050", 0.50, P.lam, P.d, P.gam),
        ("p1_a055", 0.55, P.lam, P.d, P.gam),
        ("p1_a060", 0.60, P.lam, P.d, P.gam),
        ("p1_a068", 0.68, P.lam, P.d, P.gam),
        ("p1_a075", 0.75, P.lam, P.d, P.gam),
        ("p1_a085", 0.85, P.lam, P.d, P.gam),
        ("p1_lam30", 0.40, 0.30, P.d, P.gam),
        ("p1_lam60", 0.30, 0.60, P.d, P.gam),
        ("p1_d08", 0.40, P.lam, 0.08, P.gam),
        ("p1_gam25", 0.30, P.lam, P.d, 0.25),
        ("p1_lowlam", 0.10, 0.04, P.d, P.gam),
    ]
    for cid, a, lam, d, gam in p1:
        hyper = {"a": float(a), "lam": float(lam), "d": float(d), "gam": float(gam)}
        conds.append({"id": cid, "kind": "skill", "group": "P1", "hyper": hyper,
                      "theory": _p1_theory(a, lam, d, gam)})

    # ---- P2: error-transfer reversal (environment B) ----------------------
    p2 = [
        ("p2_e015", 0.40, 0.015, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_e020", 0.40, 0.020, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_e0225", 0.40, 0.0225, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_e025", 0.40, 0.025, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_e030", 0.40, 0.030, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_e040", 0.40, 0.040, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_e050", 0.40, 0.050, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_e060", 0.40, 0.060, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_e070", 0.40, 0.070, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_e080", 0.40, 0.080, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_a000", 0.00, P.e, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_a020", 0.20, P.e, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_a050", 0.50, P.e, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_a052", 0.52, P.e, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_a055", 0.55, P.e, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_a060", 0.60, P.e, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_a068", 0.68, P.e, P.q0, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_v1high", 0.50, P.e, P.q0, P.v0, 0.90, P.lam, P.d, P.gam),
        ("p2_q15", 0.50, P.e, 0.015, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p2_v0low", 0.50, P.e, P.q0, 0.05, P.v1, P.lam, P.d, P.gam),
    ]
    for cid, a, e, q0, v0, v1, lam, d, gam in p2:
        th2 = _p2_theory(a, e, q0, v0, v1, lam, d, gam)
        hyper = {"a": float(a), "e": float(e), "q0": float(q0), "v0": float(v0),
                 "v1": float(v1), "lam": float(lam), "d": float(d), "gam": float(gam),
                 "k": 1, "v": th2["catch"]}
        conds.append({"id": cid, "kind": "decisions", "group": "P2", "hyper": hyper,
                      "theory": th2})

    # ---- P3a: blind fraction for a skill floor (environment A) ------------
    p3a = [
        ("p3a_f50", 0.40, 0.50, P.lam, P.d, P.gam),
        ("p3a_f55", 0.40, 0.55, P.lam, P.d, P.gam),
        ("p3a_f60", 0.40, 0.60, P.lam, P.d, P.gam),
        ("p3a_f65", 0.40, 0.65, P.lam, P.d, P.gam),
        ("p3a_f70", 0.40, 0.70, P.lam, P.d, P.gam),
        ("p3a_f75", 0.40, 0.75, P.lam, P.d, P.gam),
        ("p3a_f80", 0.40, 0.80, P.lam, P.d, P.gam),
        ("p3a_a60f60", 0.60, 0.60, P.lam, P.d, P.gam),
        ("p3a_a70f60", 0.70, 0.60, P.lam, P.d, P.gam),
        ("p3a_a60f70", 0.60, 0.70, P.lam, P.d, P.gam),
        ("p3a_a55f80", 0.55, 0.80, P.lam, P.d, P.gam),
        ("p3a_lam50", 0.50, 0.60, 0.50, P.d, P.gam),
        ("p3a_gam30", 0.40, 0.60, P.lam, P.d, 0.30),
    ]
    for cid, a, s_floor, lam, d, gam in p3a:
        th3 = _p3a_theory(a, s_floor, lam, d, gam)
        hyper = {"a": float(a), "s_floor": float(s_floor), "lam": float(lam),
                 "d": float(d), "gam": float(gam), "r": th3["r_min"],
                 "a_eff": th3["q_eff"]}
        conds.append({"id": cid, "kind": "skill", "group": "P3a", "hyper": hyper,
                      "theory": th3})

    # ---- P3b: review-error ceiling (environment B) ------------------------
    def _p3b_entry(cid, target, e, k, v0, v1, s):
        th3 = _p3b_theory(target, e, k, v0, v1, s)
        hyper = {"target": float(target), "e": float(e), "k": int(k),
                 "v0": float(v0), "v1": float(v1), "s": float(s),
                 "v": th3["v"], "q0": float(P.q0)}
        return {"id": cid, "kind": "decisions", "group": "P3b", "hyper": hyper,
                "theory": th3}

    sr1 = th.s_req(P.target, P.e, 1, P.v0, P.v1)
    sr2 = th.s_req(P.target, P.e, 2, P.v0, P.v1)
    sr3 = th.s_req(P.target, P.e, 3, P.v0, P.v1)
    sr4 = th.s_req(P.target, P.e, 4, P.v0, P.v1)
    s_base = th.skill_steady(P.a, P.lam, P.d, P.gam)
    conds.append(_p3b_entry("p3b_k1", P.target, P.e, 1, P.v0, P.v1, sr1))
    conds.append(_p3b_entry("p3b_k2", P.target, P.e, 2, P.v0, P.v1, sr2))
    conds.append(_p3b_entry("p3b_k3", P.target, P.e, 3, P.v0, P.v1, sr3))
    conds.append(_p3b_entry("p3b_k4", P.target, P.e, 4, P.v0, P.v1, sr4))
    conds.append(_p3b_entry("p3b_base_k1", P.target, P.e, 1, P.v0, P.v1, s_base))
    conds.append(_p3b_entry("p3b_base_k2", P.target, P.e, 2, P.v0, P.v1, s_base))
    conds.append(_p3b_entry("p3b_e04_k1", P.target, 0.04, 1, P.v0, P.v1,
                            th.s_req(P.target, 0.04, 1, P.v0, P.v1)))
    conds.append(_p3b_entry("p3b_tight_k1", 0.005, P.e, 1, P.v0, P.v1, 1.0))
    conds.append(_p3b_entry("p3b_tight_k2", 0.005, P.e, 2, P.v0, P.v1,
                            th.s_req(0.005, P.e, 2, P.v0, P.v1)))
    conds.append(_p3b_entry("p3b_v1high", P.target, P.e, 1, P.v0, 0.90,
                            th.s_req(P.target, P.e, 1, P.v0, 0.90)))
    conds.append(_p3b_entry("p3b_e05_k2", P.target, 0.05, 2, P.v0, P.v1,
                            th.s_req(P.target, 0.05, 2, P.v0, P.v1)))
    conds.append(_p3b_entry("p3b_easy", 0.02, P.e, 1, P.v0, P.v1,
                            th.s_req(0.02, P.e, 1, P.v0, P.v1)))

    # ---- P4: risk-tiered allocation (environment B) -----------------------
    p4 = [
        ("p4_B05", 0.5, P.H4, P.kappa),
        ("p4_B1", 1.0, P.H4, P.kappa),
        ("p4_B2", 2.0, P.H4, P.kappa),
        ("p4_B4", 4.0, P.H4, P.kappa),
        ("p4_B5", 5.0, P.H4, P.kappa),
        ("p4_B6", 6.0, P.H4, P.kappa),
        ("p4_B8", 8.0, P.H4, P.kappa),
        ("p4_B12", 12.0, P.H4, P.kappa),
        ("p4_k05", 4.0, P.H4, 0.5),
        ("p4_k2", 4.0, P.H4, 2.0),
        ("p4_alt", 4.0, (80.0, 50.0, 50.0, 20.0), P.kappa),
        ("p4_flat", 4.0, (25.0, 25.0, 25.0, 25.0), P.kappa),
    ]
    for cid, B, harms, kappa in p4:
        th4 = _p4_theory(B, harms, kappa)
        hyper = {"B": float(B), "kappa": float(kappa), "harms": [float(v) for v in harms],
                 "x": th4["x"], "x_uniform": th4["x_uniform"]}
        conds.append({"id": cid, "kind": "harm", "group": "P4", "hyper": hyper,
                      "theory": th4})

    # ---- P5a: recovery transient (environment A) --------------------------
    p5a = [
        ("p5a_q00", 0.00, P.lam, P.d, P.gam, P.s_init, 0.50),
        ("p5a_q10", 0.10, P.lam, P.d, P.gam, P.s_init, 0.50),
        ("p5a_q20", 0.20, P.lam, P.d, P.gam, P.s_init, 0.50),
        ("p5a_q30", 0.30, P.lam, P.d, P.gam, P.s_init, 0.50),
        ("p5a_q40", 0.40, P.lam, P.d, P.gam, P.s_init, 0.50),
        ("p5a_q50", 0.50, P.lam, P.d, P.gam, P.s_init, 0.30),
        ("p5a_q30_s20", 0.30, P.lam, P.d, P.gam, 0.20, 0.55),
        ("p5a_q40_s05", 0.40, P.lam, P.d, P.gam, 0.05, 0.45),
        ("p5a_lam50", 0.30, 0.50, P.d, P.gam, P.s_init, 0.50),
        ("p5a_lam30", 0.30, 0.30, P.d, P.gam, P.s_init, 0.50),
        ("p5a_q55", 0.55, P.lam, P.d, P.gam, P.s_init, 0.20),
    ]
    for cid, a1, lam, d, gam, s_init, s_floor in p5a:
        th5 = _p5a_theory(a1, lam, d, gam, s_init, s_floor)
        hyper = {"a1": float(a1), "lam": float(lam), "d": float(d), "gam": float(gam),
                 "s_init": float(s_init), "s_floor": float(s_floor),
                 "mid": th5["mid"]}
        conds.append({"id": cid, "kind": "transient", "group": "P5a", "hyper": hyper,
                      "theory": th5})

    # ---- P5b: safe reliance ceiling (environment B) -----------------------
    p5b = [
        ("p5b_r0_k1", 0.0, 1, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p5b_r20_k1", 0.2, 1, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p5b_r50_k1", 0.5, 1, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p5b_r0_k2", 0.0, 2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p5b_r20_k2", 0.2, 2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p5b_r40_k2", 0.4, 2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p5b_r60_k2", 0.6, 2, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p5b_r20_k3", 0.2, 3, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p5b_r20_k4", 0.2, 4, P.target, P.e, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p5b_t02_k2", 0.2, 2, 0.02, P.e, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p5b_e05_k2", 0.2, 2, P.target, 0.05, P.v0, P.v1, P.lam, P.d, P.gam),
        ("p5b_v1hi_k2", 0.2, 2, P.target, P.e, P.v0, 0.90, P.lam, P.d, P.gam),
    ]
    for cid, r, k, target, e, v0, v1, lam, d, gam in p5b:
        th5 = _p5b_theory(r, k, target, e, v0, v1, lam, d, gam)
        hyper = {"r": float(r), "k": int(k), "target": float(target), "e": float(e),
                 "v0": float(v0), "v1": float(v1), "lam": float(lam), "d": float(d),
                 "gam": float(gam), "a_max": th5["a_max"], "q_eff": th5["q_eff"],
                 "v": th5["v"], "q0": float(P.q0)}
        conds.append({"id": cid, "kind": "decisions", "group": "P5b", "hyper": hyper,
                      "theory": th5})

    for i, c in enumerate(conds):
        c["seed"] = SEED_BASE + i
    return conds


def _run_condition(c: Dict) -> Dict:
    kind = c["kind"]
    h = c["hyper"]
    seed = c["seed"]
    rows: List[Dict] = []
    if kind == "skill":
        a_use = h.get("a_eff", h.get("a"))
        for s in range(N_SEEDS):
            rows.append(ed.run_skill(a_use, h["lam"], h["d"], h["gam"], seed + s))
    elif kind == "decisions":
        for s in range(N_SEEDS):
            rows.append(et.run_decisions(h["e"], h["v"], int(h["k"]), h["q0"], seed + s))
    elif kind == "harm":
        for s in range(N_SEEDS):
            r1 = et.run_harm(h["harms"], h["x"], h["kappa"], seed + s)
            r2 = et.run_harm(h["harms"], h["x_uniform"], h["kappa"], seed + s + 100003)
            rows.append({"harm": r1["harm"], "harm_uniform": r2["harm"]})
    elif kind == "transient":
        for s in range(N_SEEDS):
            rows.append(ed.run_transient(h["a1"], h["lam"], h["d"], h["gam"],
                                         h["s_init"], h["mid"], h["s_floor"], seed + s))
    else:
        raise ValueError(kind)
    keys = list(rows[0].keys())
    raw = {k: [float(r[k]) for r in rows] for k in keys}
    if kind == "decisions":
        raw["diff"] = [raw["team_error"][i] - raw["human_error"][i]
                       for i in range(N_SEEDS)]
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
    merged = {"meta": {"study": "S21", "n_seeds": N_SEEDS, "b_boot": B_BOOT,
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

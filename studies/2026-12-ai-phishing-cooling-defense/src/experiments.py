"""Condition registry, per-condition runner and deterministic merge for Study 22.

Two independent CPU environments:

  * environment A (env_markov, numpy PCG64) — the continuous-time two-state victim
    model: P2 cooling delay and P5 re-engagement;
  * environment B (env_market, numpy RandomState / MT19937) — discrete attacker,
    protocol-menu and tier-harm simulation: P1 attacker entry, P3 protocol menu and
    P4 risk/age-tier allocation.

Every condition has one explicit seed (SEED_BASE + index) and one resumable JSON part
under results/parts/.  Every part records code, condition and payload SHA-256
(part_sha256).  --merge, --check and the number audit refuse stale or edited parts.

Usage:
    python3 src/experiments.py                 # run missing conditions
    python3 src/experiments.py --force         # re-run every condition
    python3 src/experiments.py --only p2       # one prefix
    python3 src/experiments.py --merge         # merge -> results/cooling_results.json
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
import env_markov as em        # noqa: E402
import env_market as ek        # noqa: E402

PARTS = os.path.join(ROOT, "results", "parts")
RESULTS = os.path.join(ROOT, "results", "cooling_results.json")
SEED_BASE = 2026122202
N_SEEDS = 30
B_BOOT = 2000

CONSTANTS = {"N_SEEDS": N_SEEDS, "B_BOOT": B_BOOT,
             "M_AGENTS": em.M_AGENTS, "N_MICRO": em.N_MICRO, "T_LONG": em.T_LONG,
             "M_ATTACK": ek.M_ATTACK, "M_REQ": ek.M_REQ, "M_HARM": ek.M_HARM}

CODE_FILES = ("theory.py", "env_markov.py", "env_market.py", "experiments.py")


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
def _attack_theory(L: float, p0: float, eta: float, cf: float, ca: float) -> Dict:
    raw_z = th.attack_intensity(ca, eta, L)
    raw_profit = th.attack_profit(ca, L, p0, eta, cf)
    # Tolerance rule (independent audit m-2): an exact tie at ca = ca_crit stays out.
    enters = th.attack_enters(ca, L, p0, eta, cf)
    z_used = raw_z if enters else 0.0
    return {"z_star": float(z_used), "z_cond": float(raw_z),
            "enters": 1.0 if enters else 0.0,
            "z_used": float(z_used),
            "success_rate": float(th.attack_success(z_used, p0, eta)) if enters else 0.0,
            "profit": float(raw_profit) if enters else 0.0,
            "ca_crit": th.entry_threshold(L, p0, eta, cf)}


def _cooling_theory(A: float, p0: float, kappa: float, c: float,
                    tau_max: float) -> Dict:
    tau = th.cooling_tau_star(A, p0, kappa, c, tau_max)
    return {"tau_star": float(tau),
            "survival": float(th.cooling_survival(tau, kappa)),
            "harm": float(A * p0 * th.cooling_survival(tau, kappa)),
            "cost": float(th.cooling_cost(tau, A, p0, kappa, c)),
            "capped": 1.0 if th.cooling_cap_binds(A, p0, kappa, c, tau_max) else 0.0,
            "tau_uncapped": float(max(0.0, math.log(max(A * p0 * kappa / c, 1e-300)) / kappa))
            if A * p0 * kappa > c else 0.0,
            "adoption_amount": float(th.cooling_adoption_amount(p0, kappa, c)),
            "positive": 1.0 if tau > 0.0 else 0.0}


def _menu_theory(A: float, rho: float, theta: float, p0: float, eta_W: float,
                 q_C: float, q_1: float, q_2: float, tau: float, kappa: float,
                 f_W: float, F_D: float, c: float, F_P: float) -> Dict:
    sW = th.sigma_warning(eta_W)
    sD = th.sigma_delay(tau, q_C, kappa)
    sP = th.sigma_approval(q_1, q_2)
    fD = F_D + c * tau
    a_wd = th.threshold_WD(rho, theta, p0, sW, sD, f_W, F_D, c, tau)
    a_dp = th.threshold_DP(rho, theta, p0, sD, sP, F_D, c, tau, F_P)
    a_wp = th.threshold_WP(rho, theta, p0, sW, sP, f_W, F_P)
    chosen = th.protocol_choice(A, rho, theta, p0, sW, sD, sP, f_W, fD, F_P)
    costs = {p: th.protocol_cost(A, p, rho, theta, p0, sW, sD, sP, f_W, fD, F_P)
             for p in ("W", "D", "P")}
    comp = {p: theta * p0 * s for p, s in (("W", sW), ("D", sD), ("P", sP))}
    return {"sigma_W": float(sW), "sigma_D": float(sD), "sigma_P": float(sP),
            "f_D": float(fD), "A_WD": float(a_wd), "A_DP": float(a_dp),
            "A_WP": float(a_wp),
            "consistent": 1.0 if th.menu_consistent(sW, sD, sP, f_W, F_D, c, tau, F_P) else 0.0,
            "chosen": chosen, "cost_chosen": float(costs[chosen]),
            "cost_W": float(costs["W"]), "cost_D": float(costs["D"]),
            "cost_P": float(costs["P"]),
            "compliance_chosen": float(comp[chosen]),
            "compliance_W": float(comp["W"]), "compliance_D": float(comp["D"]),
            "compliance_P": float(comp["P"])}


def _harm_theory(B: float, harms, kappa: float) -> Dict:
    sol = th.tiered_allocate(B, harms, kappa)
    uni = th.uniform_allocate(B, harms, kappa)
    act = th.activation_budgets(harms, kappa)
    return {"h_cut": float(sol["h_cut"]), "residual": float(sol["residual"]),
            "uniform_residual": float(uni["residual"]),
            "baseline": float(sol["baseline"]), "reduction": float(sol["reduction"]),
            "uniform_reduction": float(uni["reduction"]),
            "eta": float(sol["eta"]), "active_n": int(len(sol["active"])),
            "x": [float(v) for v in sol["x"]],
            "x_uniform": [float(v) for v in uni["x"]],
            "activation": [float(v) for v in act]}


def _reengage_theory(A: float, p0: float, alpha: float, mu: float, c: float) -> Dict:
    tau = th.reengagement_tau_star(A, p0, alpha, mu, c)
    return {"tau_star": float(tau),
            "hot": float(th.reengagement_hot(tau, alpha, mu)),
            "floor": float(th.reengagement_floor(alpha, mu)),
            "floor_harm": float(th.reengagement_floor_harm(A, p0, alpha, mu)),
            "harm": float(A * p0 * th.reengagement_hot(tau, alpha, mu)),
            "cost": float(th.reengagement_cost(tau, A, p0, alpha, mu, c)),
            "cost_star": float(th.reengagement_cost_star(A, p0, alpha, mu, c)),
            "positive": 1.0 if tau > 0.0 else 0.0}


# ---------------------------------------------------------------------------
# condition registry
# ---------------------------------------------------------------------------
def build_conditions() -> List[Dict]:
    P = th.P
    conds: List[Dict] = []

    # ---- P1: attacker entry (environment B) -------------------------------
    base1 = (P.L, P.p0, P.eta, P.cf)
    p1 = [
        ("p1_ca020", base1[0], base1[1], base1[2], base1[3], 20.0),
        ("p1_ca040", base1[0], base1[1], base1[2], base1[3], 40.0),
        ("p1_ca060", base1[0], base1[1], base1[2], base1[3], 60.0),
        ("p1_ca080", base1[0], base1[1], base1[2], base1[3], 80.0),
        ("p1_ca095", base1[0], base1[1], base1[2], base1[3], 95.0),
        ("p1_ca100", base1[0], base1[1], base1[2], base1[3], 100.0),
        ("p1_ca105", base1[0], base1[1], base1[2], base1[3], 105.0),
        ("p1_ca120", base1[0], base1[1], base1[2], base1[3], 120.0),
        ("p1_ca160", base1[0], base1[1], base1[2], base1[3], 160.0),
        ("p1_ca240", base1[0], base1[1], base1[2], base1[3], 240.0),
        ("p1_L600", 600.0, base1[1], base1[2], base1[3], 60.0),
        ("p1_L400", 400.0, base1[1], base1[2], base1[3], 60.0),
        ("p1_eta10", base1[0], base1[1], 0.10, base1[3], 60.0),
        ("p1_cf16", base1[0], base1[1], base1[2], 16.0, 60.0),
        ("p1_cf22", base1[0], base1[1], base1[2], 22.0, 60.0),
        ("p1_cap15", base1[0], base1[1], base1[2], 40.0, 15.0),
        ("p1_cap25", base1[0], base1[1], base1[2], 40.0, 25.0),
        ("p1_cf55", base1[0], base1[1], base1[2], 55.0, 10.0),
    ]
    for cid, L, p0, eta, cf, ca in p1:
        t = _attack_theory(L, p0, eta, cf, ca)
        hyper = {"L": float(L), "p0": float(p0), "eta": float(eta), "cf": float(cf),
                 "ca": float(ca), "z_used": t["z_used"],
                 "enters": int(t["enters"])}
        conds.append({"id": cid, "kind": "attack", "group": "P1", "hyper": hyper,
                      "theory": t})

    # ---- P2: cooling delay (environment A) --------------------------------
    base2 = (P.A2, P.p0, P.kappa, P.c2, P.tau_max)
    p2 = [
        ("p2_base", base2[0], base2[1], base2[2], base2[3], base2[4]),
        ("p2_A1000", 1000.0, base2[1], base2[2], base2[3], base2[4]),
        ("p2_A300", 300.0, base2[1], base2[2], base2[3], base2[4]),
        ("p2_A150", 150.0, base2[1], base2[2], base2[3], base2[4]),
        ("p2_A210", 210.0, base2[1], base2[2], base2[3], base2[4]),
        ("p2_A10000", 10000.0, base2[1], base2[2], base2[3], base2[4]),
        ("p2_p001", base2[0], 0.01, base2[2], base2[3], base2[4]),
        ("p2_p004", base2[0], 0.04, base2[2], base2[3], base2[4]),
        ("p2_c3", base2[0], base2[1], base2[2], 3.0, base2[4]),
        ("p2_c10", base2[0], base2[1], base2[2], 10.0, base2[4]),
        ("p2_k006", base2[0], base2[1], 0.06, base2[3], 12.0),
        ("p2_k008", base2[0], base2[1], 0.08, base2[3], 12.0),
        ("p2_k020", base2[0], base2[1], 0.20, base2[3], 12.0),
        ("p2_k060", base2[0], base2[1], 0.60, base2[3], 12.0),
        ("p2_capk010", base2[0], base2[1], 0.10, base2[3], 6.0),
        ("p2_capk020", base2[0], base2[1], 0.20, base2[3], 6.0),
        ("p2_cap3_04", base2[0], base2[1], 0.04, base2[3], 3.0),
        ("p2_cap3_08", base2[0], base2[1], 0.08, base2[3], 3.0),
    ]
    for cid, A, p0, kappa, c, tau_max in p2:
        t = _cooling_theory(A, p0, kappa, c, tau_max)
        hyper = {"A": float(A), "p0": float(p0), "kappa": float(kappa), "c": float(c),
                 "tau_max": float(tau_max), "tau_eval": t["tau_star"]}
        conds.append({"id": cid, "kind": "cooling", "group": "P2", "hyper": hyper,
                      "theory": t})

    # ---- P3: protocol menu (environment B) --------------------------------
    base3 = (P.A3, P.rho, P.theta, P.p03, P.eta_W, P.q_C, P.q_1, P.q_2, P.tau3,
             P.kappa, P.f_W, P.F_D, P.c3, P.F_P)
    p3 = [
        ("p3_A1000", 1000.0, *base3[1:]),
        ("p3_A1500", 1500.0, *base3[1:]),
        ("p3_A1600", 1600.0, *base3[1:]),
        ("p3_A3000", 3000.0, *base3[1:]),
        ("p3_A4500", 4500.0, *base3[1:]),
        ("p3_A4700", 4700.0, *base3[1:]),
        ("p3_A6000", 6000.0, *base3[1:]),
        ("p3_A12000", 12000.0, *base3[1:]),
        ("p3_rho10", base3[0], 0.10, *base3[2:]),
        ("p3_rho02", base3[0], 0.02, *base3[2:]),
        ("p3_theta16", base3[0], base3[1], 1.6, *base3[3:]),
        ("p3_theta06", base3[0], base3[1], 0.6, *base3[3:]),
        ("p3_tau1", base3[0], *base3[1:8], 1.0, *base3[9:]),
        ("p3_tau15", base3[0], *base3[1:8], 1.5, *base3[9:]),
        ("p3_rho10_theta15", base3[0], 0.10, 1.5, *base3[3:]),
        ("p3_qC50", base3[0], *base3[1:5], 0.50, *base3[6:]),
    ]
    for row in p3:
        cid, A, rho, theta, p0, eta_W, q_C, q_1, q_2, tau, kappa, f_W, F_D, c, F_P = row
        t = _menu_theory(A, rho, theta, p0, eta_W, q_C, q_1, q_2, tau, kappa,
                         f_W, F_D, c, F_P)
        hyper = {"A": float(A), "rho": float(rho), "theta": float(theta),
                 "p0": float(p0), "eta_W": float(eta_W), "q_C": float(q_C),
                 "q_1": float(q_1), "q_2": float(q_2), "tau": float(tau),
                 "kappa": float(kappa), "f_W": float(f_W), "F_D": float(F_D),
                 "c": float(c), "F_P": float(F_P), "chosen": t["chosen"],
                 "sigmas": [t["sigma_W"], t["sigma_D"], t["sigma_P"]],
                 "frictions": [float(f_W), t["f_D"], float(F_P)]}
        conds.append({"id": cid, "kind": "menu", "group": "P3", "hyper": hyper,
                      "theory": t})

    # ---- P4: tier allocation (environment B) ------------------------------
    base4 = (P.B4, P.H4, P.kappa4)
    p4 = [
        ("p4_B05", 0.5, base4[1], base4[2]),
        ("p4_B1", 1.0, base4[1], base4[2]),
        ("p4_B19", 1.9, base4[1], base4[2]),
        ("p4_B2", 2.0, base4[1], base4[2]),
        ("p4_B4", 4.0, base4[1], base4[2]),
        ("p4_B51", 5.1, base4[1], base4[2]),
        ("p4_B6", 6.0, base4[1], base4[2]),
        ("p4_B8", 8.0, base4[1], base4[2]),
        ("p4_B12", 12.0, base4[1], base4[2]),
        ("p4_k05", 4.0, base4[1], 0.5),
        ("p4_k2", 4.0, base4[1], 2.0),
        ("p4_alt", 4.0, (100.0, 50.0, 50.0, 20.0), base4[2]),
        ("p4_flat", 4.0, (30.0, 30.0, 30.0, 30.0), base4[2]),
    ]
    for cid, B, harms, kappa in p4:
        t = _harm_theory(B, harms, kappa)
        hyper = {"B": float(B), "kappa": float(kappa),
                 "harms": [float(v) for v in harms], "x": t["x"],
                 "x_uniform": t["x_uniform"]}
        conds.append({"id": cid, "kind": "harm", "group": "P4", "hyper": hyper,
                      "theory": t})

    # ---- P5: re-engagement (environment A) --------------------------------
    base5 = (P.A5, P.p05, P.alpha5, P.mu, P.c5)
    p5 = [
        ("p5_base", *base5),
        ("p5_mu0", base5[0], base5[1], base5[2], 0.0, base5[4]),
        ("p5_mu01", base5[0], base5[1], base5[2], 0.1, base5[4]),
        ("p5_mu05", base5[0], base5[1], base5[2], 0.5, base5[4]),
        ("p5_mu20", base5[0], base5[1], base5[2], 2.0, base5[4]),
        ("p5_a05", base5[0], base5[1], 0.5, base5[3], base5[4]),
        ("p5_a02", base5[0], base5[1], 0.2, base5[3], base5[4]),
        ("p5_a10", base5[0], base5[1], 1.0, base5[3], base5[4]),
        ("p5_c2", base5[0], base5[1], base5[2], base5[3], 2.0),
        ("p5_c10", base5[0], base5[1], base5[2], base5[3], 10.0),
        ("p5_A1000", 1000.0, base5[1], base5[2], base5[3], base5[4]),
        ("p5_A300", 300.0, base5[1], base5[2], base5[3], base5[4]),
        ("p5_a006", base5[0], base5[1], 0.06, base5[3], base5[4]),
        ("p5_p004", base5[0], 0.04, base5[2], base5[3], base5[4]),
        ("p5_a03_mu01", base5[0], base5[1], 0.3, 0.1, base5[4]),
    ]
    for cid, A, p0, alpha, mu, c in p5:
        t = _reengage_theory(A, p0, alpha, mu, c)
        hyper = {"A": float(A), "p0": float(p0), "alpha": float(alpha), "mu": float(mu),
                 "c": float(c), "tau_eval": t["tau_star"]}
        conds.append({"id": cid, "kind": "reengage", "group": "P5", "hyper": hyper,
                      "theory": t})

    for i, c in enumerate(conds):
        c["seed"] = SEED_BASE + i
    return conds


def _run_condition(c: Dict) -> Dict:
    kind = c["kind"]
    h = c["hyper"]
    seed = c["seed"]
    raw: Dict[str, list] = {}
    if kind == "attack":
        rows = [ek.run_attack(h["L"], h["p0"], h["eta"], h["z_used"], h["cf"], h["ca"],
                              bool(h["enters"]), seed + s) for s in range(N_SEEDS)]
        keys = list(rows[0].keys())
        raw = {k: [float(r[k]) for r in rows] for k in keys}
    elif kind == "cooling":
        rows = [em.run_cooling(h["kappa"], h["tau_eval"], seed + s) for s in range(N_SEEDS)]
        hot = [float(r["hot_frac"]) for r in rows]
        raw = {"hot_frac": hot,
               "cost": [h["A"] * h["p0"] * hv + h["c"] * h["tau_eval"] for hv in hot]}
    elif kind == "menu":
        rows = [ek.run_menu(h["A"], h["rho"], h["theta"], h["p0"], h["sigmas"],
                            h["frictions"], h["chosen"], seed + s)
                for s in range(N_SEEDS)]
        keys = list(rows[0].keys())
        raw = {k: [float(r[k]) for r in rows] for k in keys}
    elif kind == "harm":
        rows = []
        for s in range(N_SEEDS):
            r1 = ek.run_harm(h["harms"], h["x"], h["kappa"], seed + s)
            r2 = ek.run_harm(h["harms"], h["x_uniform"], h["kappa"], seed + s + 100003)
            rows.append({"harm": r1["harm"], "harm_uniform": r2["harm"]})
        keys = list(rows[0].keys())
        raw = {k: [float(r[k]) for r in rows] for k in keys}
    elif kind == "reengage":
        rows = [em.run_reengage(h["alpha"], h["mu"], h["tau_eval"], seed + s)
                for s in range(N_SEEDS)]
        hot = [float(r["hot_frac"]) for r in rows]
        raw = {"hot_frac": hot,
               "hot_floor": [float(r["hot_floor"]) for r in rows],
               "cost": [h["A"] * h["p0"] * hv + h["c"] * h["tau_eval"] for hv in hot]}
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
    merged = {"meta": {"study": "S22", "n_seeds": N_SEEDS, "b_boot": B_BOOT,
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

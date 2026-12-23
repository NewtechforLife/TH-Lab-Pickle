"""Condition registry, per-condition runner and deterministic merge for Study 25.

Two independent CPU environments:

  * environment A (env_continuous, numpy PCG64) — continuous-draw simulation:
    P1 escrow delay, P4(a) asymmetric agent classes and P4(b) KKT water-filling of
    the dispute-mediation budget;
  * environment B (env_market, numpy RandomState / MT19937) — discrete-event
    simulation: P2 liability split, P3 instrument ladder and P5 noisy mediation.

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
    python3 src/experiments.py --merge         # merge -> results/payment_results.json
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
RESULTS = os.path.join(ROOT, "results", "payment_results.json")
SEED_BASE = 2026122501
SEED_STRIDE = 1000
N_SEEDS = 30
B_BOOT = 2000
D_TX = 1000.0          # harm per lost bundle in P2 (H = q0 D)

CONSTANTS = {"N_SEEDS": N_SEEDS, "B_BOOT": B_BOOT, "SEED_STRIDE": SEED_STRIDE,
             "M_ESCROW": en.M_ESCROW, "M_FIRM": en.M_FIRM, "M_MEDIATE": en.M_MEDIATE,
             "M_TX": ek.M_TX, "M_CLAIM": ek.M_CLAIM, "D_TX": D_TX}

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
def _p1_theory(V: float, q: float, lam: float, f: float, d: float,
               taumax: float) -> Dict:
    ts = th.p1_tau_star(V, q, lam, f, d)
    to = th.p1_tau_opt(V, q, lam, f, d, taumax)
    z = th.p1_z(V, q, lam, f, d)
    return {"z": float(z), "tau_star": float(ts), "tau_opt": float(to),
            "cost_opt": float(th.p1_cost_opt(V, q, lam, f, d, taumax)),
            "cost_zero": float(th.p1_cost_immediate(V, q)),
            "cost_star": float(th.p1_cost_star(V, q, lam, f, d)),
            "saving": float(th.p1_saving(V, q, lam, f, d, taumax)),
            "saving_formula": float(th.p1_saving_interior(V, q, lam, f, d)),
            "V_star": float(th.p1_V_star(d, f, lam, q)),
            "V_cap": float(th.p1_V_cap(d, f, lam, q, taumax)),
            "V_breakeven": float(th.p1_V_breakeven(d, f, lam, q, taumax)),
            "capped": 1.0 if th.p1_capped(V, q, lam, f, d, taumax) else 0.0,
            "interior": 1.0 if z > 1.0 else 0.0,
            "caught_prob": float(1.0 - math.exp(-lam * to)),
            "foc_res": float(th.p1_foc(V, q, lam, f, d, to))}


def _p2_theory(H: float, kA: float, kU: float, s: float, gamma: float,
               phi: float) -> Dict:
    a, u = th.p2_care(H, kA, kU, s, gamma)
    ao, uo = th.p2_opt(H, kA, kU)
    ok_a, ok_u = th.p2_active(H, kA, kU, s, gamma, phi, phi)
    eq = th.p2_equilibrium(H, kA, kU, s, gamma, phi, phi)
    return {"a_N": float(a), "u_N": float(u), "a_opt": float(ao), "u_opt": float(uo),
            "J": float(th.p2_cost(H, kA, kU, a, u)),
            "J_opt": float(th.p2_cost(H, kA, kU, ao, uo)),
            "J_gap": float(th.p2_cost(H, kA, kU, a, u) - th.p2_cost(H, kA, kU, ao, uo)),
            "Hp": float((1.0 - gamma) * H),
            "theta_A": float(th.p2_theta(kA, phi)),
            "theta_U": float(th.p2_theta(kU, phi)),
            "k_a": float(kA * a), "k_u": float(kU * u),
            "active_A": 1.0 if ok_a else 0.0, "active_U": 1.0 if ok_u else 0.0,
            "regime": eq["regime"], "boundary": float(eq["boundary"]),
            "a_eq": eq["a_eq"], "u_eq": eq["u_eq"], "J_eq": eq["J_eq"],
            "part_A": eq["part_A"], "part_U": eq["part_U"],
            "entry_A": eq["entry_A"], "entry_U": eq["entry_U"],
            "a_alone": eq["a_alone"], "u_alone": eq["u_alone"],
            "interior": 1.0 if th.p2_interior(H, kA, kU, s, gamma) else 0.0,
            "opt_interior": 1.0 if th.p2_opt_interior(H, kA, kU) else 0.0,
            "foc_prov": float(th.p2_foc_provider(H, kA, kU, s, gamma, a, u)),
            "foc_user": float(th.p2_foc_user(H, kA, kU, s, gamma, a, u))}


def _p3_theory(V: float, q: float, lam: float, f: float, d: float, taumax: float,
               a: float, Lmax: float, r: float, theta: float, AB: float) -> Dict:
    c = th.p3_costs(V, q, lam, f, d, taumax, a, Lmax, r, theta, AB)
    tau = th.p1_tau_opt(V, q, lam, f, d, taumax)
    L = th.p3_stage_limit(V, q, a, Lmax)
    return {"cost_0": float(c["0"]), "cost_E": float(c["E"]),
            "cost_S": float(c["S"]), "cost_B": float(c["B"]),
            "cost_S_closed": float(th.p3_cost_staged_closed(V, q, a, Lmax)),
            "choice": th.p3_choice(V, q, lam, f, d, taumax, a, Lmax, r, theta, AB),
            "tau_opt": float(tau), "L_star": float(L),
            "V_star": float(th.p3_V_esc(d, f, lam, q)),
            "V_cap": float(th.p3_V_cap(d, f, lam, q, taumax)),
            "V_S": float(th.p3_V_S(q, a, Lmax)),
            "V_ES": float(th.p3_V_ES(q, f, d, lam, taumax, a)),
            "V_SB": float(th.p3_V_SB(q, a, Lmax, r, theta, AB)),
            "m_E": float(th.p3_escrow_capped_slope(q, lam, taumax)),
            "c0": float(th.p3_escrow_capped_intercept(q, f, d, lam, taumax)),
            "bond_stake": float(V / theta),
            "escrow_capped": 1.0 if tau >= taumax else 0.0,
            "stage_capped": 1.0 if L >= Lmax else 0.0}


def _p4a_theory(D: float, volumes, qs, ks, beta: float) -> Dict:
    H = [th.p4_harm(D, n, q) for n, q in zip(volumes, qs)]
    aN = [th.p4_audit_N(H[i], ks[i], beta) for i in range(len(H))]
    ao = [th.p4_audit_opt(H[i], ks[i]) for i in range(len(H))]
    gap = [ao[i] - aN[i] for i in range(len(H))]
    gap2 = [th.p4_gap_piecewise(H[i], ks[i], beta) for i in range(len(H))]
    harmN = [H[i] * (1.0 - aN[i]) for i in range(len(H))]
    harmO = [H[i] * (1.0 - ao[i]) for i in range(len(H))]
    accN = [qs[i] * (1.0 - aN[i]) for i in range(len(H))]
    ratio = H[0] / ks[0]
    leader = max(range(len(H)), key=lambda i: H[i] / ks[i])
    return {"H": [float(x) for x in H], "a_N": [float(x) for x in aN],
            "a_opt": [float(x) for x in ao], "gap": [float(x) for x in gap],
            "gap_piecewise": [float(x) for x in gap2],
            "harm_N": [float(x) for x in harmN], "harm_opt": [float(x) for x in harmO],
            "acc_N": [float(x) for x in accN],
            "ratio_leader_last": float(aN[leader] / aN[-1]) if aN[-1] > 0 else 0.0,
            "leader": int(leader),
            "leader_ratio": float(max(H[i] / ks[i] for i in range(len(H)))),
            "total_gap": float(sum(th.p4_gap(H[i], ks[i], beta)
                                   for i in range(len(H)))),
            "total_harm_N": float(sum(harmN)), "total_harm_opt": float(sum(harmO)),
            "all_interior": 1.0 if all(H[i] / ks[i] <= 1.0 for i in range(len(H))) else 0.0}


def _p4b_theory(H, gamma: float, B: float) -> Dict:
    xs = [th.p4b_x(h, gamma) for h in H]
    mu = th.p4b_mu(xs, gamma, B)
    muc = th.p4b_mu_closed(xs, gamma, B)
    act = th.p4b_active(xs, mu)
    e = [th.p4b_effort(x, mu, gamma) for x in xs]
    r = [(mu / x) if x > mu else 1.0 for x in xs]
    return {"x": [float(v) for v in xs], "mu": float(mu), "mu_closed": float(muc),
            "active": [int(i) for i in act], "n_active": int(len(act)),
            "e": [float(v) for v in e], "r": [float(v) for v in r],
            "budget_used": float(th.p4b_budget(xs, mu, gamma)),
            "residual": float(th.p4b_residual(xs, mu, gamma)),
            "prevented": float(th.p4b_prevented(xs, mu, gamma))}


def _p5_theory(V: float, S: float, c: float, cw: float, cF: float, zeta: float,
               kappa: float) -> Dict:
    dc = c - cw
    aF = th.p5_alpha_F(cF, V)
    tr = th.p5_theta_req(dc, zeta, cF, V, S)
    ds = th.p5_delta_star(dc, zeta, cF, V, S)
    qs = th.p5_q_star(dc, zeta, cF, V, S, kappa)
    t_star = th.p5_cutoff(ds, aF)
    theta_at = th.p5_theta_of_t(t_star)
    alpha_at = th.p5_alpha_of_t(t_star, ds)
    return {"dc": float(dc), "alpha_F": float(aF), "theta_req": float(tr),
            "delta_star": float(ds), "q_star": float(qs) if math.isfinite(qs) else None,
            "q_infinite": 1.0 if (math.isfinite(qs) is False) else 0.0,
            "t_star": float(t_star), "theta_at": float(theta_at),
            "alpha_at": float(alpha_at),
            "margin_at": float(th.p5_deterrence_margin(theta_at, alpha_at, dc, zeta, V, S)),
            "fmargin_at": float(th.p5_friendly_margin(alpha_at, cF, V)),
            "cheat_gain_at": float(th.p5_cheat_gain(theta_at, alpha_at, c, cw, zeta, V, S)),
            "zero_review": 1.0 if (math.isfinite(qs) and qs == 0.0) else 0.0,
            "roc_theta": float(th.p5_roc_theta(ds, aF))}


# ---------------------------------------------------------------------------
# condition registry
# ---------------------------------------------------------------------------
def build_conditions() -> List[Dict]:
    P = th.P
    conds: List[Dict] = []

    # ---- P1: escrow delay (environment A) ---------------------------------
    b1 = (P.V, P.q, P.lam, P.f, P.d, P.taumax)
    p1 = [
        ("p1_base", b1),
        ("p1_V50", (50.0, *b1[1:])),
        ("p1_V70", (70.0, *b1[1:])),
        ("p1_V200", (200.0, *b1[1:])),
        ("p1_V800", (800.0, *b1[1:])),
        ("p1_V1600", (1600.0, *b1[1:])),
        ("p1_q002", (b1[0], 0.02, *b1[2:])),
        ("p1_q010", (b1[0], 0.10, *b1[2:])),
        ("p1_lam02", (b1[0], b1[1], 0.2, *b1[3:])),
        ("p1_lam04", (b1[0], b1[1], 0.4, *b1[3:])),
        ("p1_lam12", (b1[0], b1[1], 1.2, *b1[3:])),
        ("p1_f10", (b1[0], b1[1], b1[2], 1.0, *b1[4:])),
        ("p1_f40", (b1[0], b1[1], b1[2], 4.0, *b1[4:])),
        ("p1_d0", (b1[0], b1[1], b1[2], b1[3], 0.0, b1[5])),
        ("p1_cap15", (*b1[:5], 1.5)),
        ("p1_cap25", (*b1[:5], 2.5)),
        ("p1_cap30", (*b1[:5], 3.0)),
        ("p1_mixA", (250.0, 0.08, 1.2, 1.5, 10.0, 2.0)),
        ("p1_mixB", (900.0, 0.02, 0.6, 3.0, 30.0, 5.0)),
        ("p1_mixC", (120.0, 0.03, 1.0, 5.0, 10.0, 4.0)),
    ]
    for cid, (V, q, lam, f, d, taumax) in p1:
        t = _p1_theory(V, q, lam, f, d, taumax)
        hyper = {"V": float(V), "q": float(q), "lam": float(lam), "f": float(f),
                 "d": float(d), "taumax": float(taumax), "tau_opt": t["tau_opt"]}
        conds.append({"id": cid, "kind": "p1", "group": "P1", "hyper": hyper, "theory": t})

    # ---- P2: liability split (environment B) -------------------------------
    b2 = (P.H2, P.kA2, P.kU2, P.s2, P.gamma2, P.phi2)
    p2 = [
        ("p2_base", b2),
        ("p2_H40", (40.0, *b2[1:])),
        ("p2_H50", (50.0, *b2[1:])),
        ("p2_H55", (55.0, *b2[1:])),
        ("p2_H70", (70.0, *b2[1:])),
        ("p2_H90", (90.0, *b2[1:])),
        ("p2_s03", (b2[0], b2[1], b2[2], 0.3, *b2[4:])),
        ("p2_s07", (b2[0], b2[1], b2[2], 0.7, *b2[4:])),
        ("p2_s02", (b2[0], b2[1], b2[2], 0.2, *b2[4:])),
        ("p2_s08", (b2[0], b2[1], b2[2], 0.8, *b2[4:])),
        ("p2_kA80_kU140", (b2[0], 80.0, 140.0, *b2[3:])),
        ("p2_kA140_kU80", (b2[0], 140.0, 80.0, *b2[3:])),
        ("p2_gamma02", (b2[0], b2[1], b2[2], b2[3], 0.2, b2[5])),
        ("p2_gamma01", (b2[0], b2[1], b2[2], b2[3], 0.1, b2[5])),
        ("p2_H30", (30.0, *b2[1:])),
        ("p2_phi4", (*b2[:5], 4.0)),
        ("p2_mixA", (55.0, 80.0, 120.0, 0.4, 0.0, 2.0)),
        ("p2_mixB", (45.0, 80.0, 120.0, 0.4, 0.0, 1.0)),
    ]
    for cid, (H, kA, kU, s, gamma, phi) in p2:
        t = _p2_theory(H, kA, kU, s, gamma, phi)
        hyper = {"H": float(H), "kA": float(kA), "kU": float(kU), "s": float(s),
                 "gamma": float(gamma), "phi": float(phi), "D": D_TX,
                 "q0": float(H / D_TX), "a_N": t["a_N"], "u_N": t["u_N"],
                 "a_eq": t["a_eq"], "u_eq": t["u_eq"],
                 "a_opt": t["a_opt"], "u_opt": t["u_opt"]}
        conds.append({"id": cid, "kind": "p2", "group": "P2", "hyper": hyper, "theory": t})

    # ---- P3: instrument ladder (environment B) ----------------------------
    b3 = (P.q3, P.lam3, P.f3, P.d3, P.taumax3, P.a3, P.Lmax3, P.r3, P.th3, P.AB3)
    baseV = P.V3
    p3 = [
        ("p3_base", (baseV, *b3)),
        ("p3_V50", (50.0, *b3)),
        ("p3_V70", (70.0, *b3)),
        ("p3_V300", (300.0, *b3)),
        ("p3_V600", (600.0, *b3)),
        ("p3_V1800", (1800.0, *b3)),
        ("p3_V2000", (2000.0, *b3)),
        ("p3_V2200", (2200.0, *b3)),
        ("p3_V3000", (3000.0, *b3)),
        ("p3_V3500", (3500.0, *b3)),
        ("p3_V6000", (6000.0, *b3)),
        ("p3_q002", (baseV, 0.02, *b3[1:])),
        ("p3_lam05", (baseV, b3[0], 0.5, *b3[2:])),
        ("p3_lam12", (baseV, b3[0], 1.2, *b3[2:])),
        ("p3_f10", (baseV, *b3[:2], 1.0, *b3[3:])),
        ("p3_f40", (baseV, *b3[:2], 4.0, *b3[3:])),
        ("p3_d0", (baseV, *b3[:3], 0.0, *b3[4:])),
        ("p3_d40", (baseV, *b3[:3], 40.0, *b3[4:])),
        ("p3_taumax1", (baseV, *b3[:4], 1.0, *b3[5:])),
        ("p3_taumax3", (baseV, *b3[:4], 3.0, *b3[5:])),
        ("p3_a10", (baseV, *b3[:5], 1.0, *b3[6:])),
        ("p3_Lmax150", (baseV, *b3[:6], 150.0, *b3[7:])),
        ("p3_Lmax400", (baseV, *b3[:6], 400.0, *b3[7:])),
        ("p3_r0005", (baseV, *b3[:7], 0.0005, *b3[8:])),
        ("p3_th08", (baseV, *b3[:8], 0.8, b3[9])),
        ("p3_AB15", (baseV, *b3[:9], 15.0)),
        ("p3_mixA", (2500.0, *b3)),
        ("p3_mixB", (500.0, 0.04, 1.0, 1.5, 15.0, 1.5, 1.2, 200.0, 0.001, 0.6, 20.0)),
    ]
    for cid, (V, q, lam, f, d, taumax, a, Lmax, r, theta, AB) in p3:
        t = _p3_theory(V, q, lam, f, d, taumax, a, Lmax, r, theta, AB)
        hyper = {"V": float(V), "q": float(q), "lam": float(lam), "f": float(f),
                 "d": float(d), "taumax": float(taumax), "a": float(a),
                 "Lmax": float(Lmax), "r": float(r), "theta": float(theta),
                 "AB": float(AB), "tau_opt": t["tau_opt"], "L_star": t["L_star"],
                 "choice": t["choice"]}
        conds.append({"id": cid, "kind": "p3", "group": "P3", "hyper": hyper, "theory": t})

    # ---- P4(a): asymmetric agent classes (environment A) -------------------
    b4a = (P.D4, P.n4, P.q4, P.k4, P.beta4)
    p4a = [
        ("p4a_base", b4a),
        ("p4a_equalvol", (P.D4, (300.0,) * 5, P.q4, P.k4, P.beta4)),
        ("p4a_highrisk", (P.D4, P.n4, (0.004, 0.008, 0.015, 0.03, 0.06), P.k4, P.beta4)),
        ("p4a_flatk", (P.D4, P.n4, P.q4, (1000.0,) * 5, P.beta4)),
        ("p4a_beta02", (P.D4, P.n4, P.q4, P.k4, 0.2)),
        ("p4a_beta08", (P.D4, P.n4, P.q4, P.k4, 0.8)),
        ("p4a_D200", (200.0, P.n4, P.q4, P.k4, P.beta4)),
        ("p4a_D50", (50.0, P.n4, P.q4, P.k4, P.beta4)),
        ("p4a_D400", (400.0, P.n4, P.q4, P.k4, P.beta4)),
        ("p4a_ktail", (P.D4, P.n4, P.q4, (300.0, 600.0, 1000.0, 1200.0, 1500.0), P.beta4)),
        ("p4a_uniform", (P.D4, (400.0, 300.0, 200.0, 100.0, 50.0),
                         (0.01, 0.012, 0.02, 0.03, 0.04),
                         (800.0, 600.0, 800.0, 500.0, 250.0), P.beta4)),
        ("p4a_asymk", (P.D4, P.n4, P.q4, (2500.0, 1800.0, 1000.0, 500.0, 300.0), P.beta4)),
    ]
    for cid, (D, vols, qs, ks, beta) in p4a:
        t = _p4a_theory(D, vols, qs, ks, beta)
        hyper = {"D": float(D), "n": [float(x) for x in vols], "q": [float(x) for x in qs],
                 "k": [float(x) for x in ks], "beta": float(beta)}
        conds.append({"id": cid, "kind": "p4a", "group": "P4a", "hyper": hyper, "theory": t})

    # ---- P4(b): KKT water-filling of the mediation budget (environment A) --
    h0 = [th.p4_harm(P.D4, n, q) for n, q in zip(P.n4, P.q4)]
    p4b = [
        ("p4b_base", (h0, P.gamma4, P.B4)),
        ("p4b_B5", (h0, P.gamma4, 5.0)),
        ("p4b_B15", (h0, P.gamma4, 15.0)),
        ("p4b_B30", (h0, P.gamma4, 30.0)),
        ("p4b_B120", (h0, P.gamma4, 120.0)),
        ("p4b_B200", (h0, P.gamma4, 200.0)),
        ("p4b_gam02", (h0, 0.02, P.B4)),
        ("p4b_gam10", (h0, 0.10, P.B4)),
        ("p4b_Ddouble", ([2.0 * x for x in h0], P.gamma4, P.B4)),
        ("p4b_flatH", ([300.0] * 5, P.gamma4, P.B4)),
        ("p4b_mixA", ([th.p4_harm(150.0, n, q) for n, q in zip(P.n4, P.q4)], 0.08, 40.0)),
        ("p4b_mixB", ([th.p4_harm(80.0, n, q) for n, q in zip(P.n4, P.q4)], 0.03, 25.0)),
    ]
    for cid, (H, gamma, B) in p4b:
        t = _p4b_theory(H, gamma, B)
        hyper = {"H": [float(x) for x in H], "gamma": float(gamma), "B": float(B),
                 "mu": t["mu"], "xs": t["x"]}
        conds.append({"id": cid, "kind": "p4b", "group": "P4b", "hyper": hyper, "theory": t})

    # ---- P5: noisy mediation and friendly fraud (environment B) ------------
    b5 = (P.V5, P.S5, P.c5, P.cw5, P.cF5, P.zeta5, P.kappa5)
    p5 = [
        ("p5_base", b5),
        ("p5_V50", (50.0, *b5[1:])),
        ("p5_V200", (200.0, *b5[1:])),
        ("p5_V16", (16.0, *b5[1:])),
        ("p5_S80", (b5[0], 80.0, *b5[2:])),
        ("p5_S20", (b5[0], 20.0, *b5[2:])),
        ("p5_c35", (b5[0], b5[1], 35.0, *b5[3:])),
        ("p5_c25", (b5[0], b5[1], 25.0, *b5[3:])),
        ("p5_cw2", (b5[0], b5[1], b5[2], 2.0, *b5[4:])),
        ("p5_cF12", (b5[0], b5[1], b5[2], b5[3], 12.0, *b5[5:])),
        ("p5_cF4", (b5[0], b5[1], b5[2], b5[3], 4.0, *b5[5:])),
        ("p5_zeta05", (b5[0], b5[1], b5[2], b5[3], b5[4], 0.5, b5[6])),
        ("p5_zeta01", (b5[0], b5[1], b5[2], b5[3], b5[4], 0.1, b5[6])),
        ("p5_kappa05", (*b5[:6], 0.5)),
        ("p5_kappa20", (*b5[:6], 2.0)),
        ("p5_mixA", (120.0, 60.0, 40.0, 5.0, 10.0, 0.4, 1.2)),
        ("p5_mixB", (80.0, 30.0, 25.0, 5.0, 6.0, 0.25, 0.8)),
        ("p5_mixC", (150.0, 50.0, 45.0, 10.0, 12.0, 0.2, 1.5)),
    ]
    for cid, (V, S, c, cw, cF, zeta, kappa) in p5:
        t = _p5_theory(V, S, c, cw, cF, zeta, kappa)
        hyper = {"V": float(V), "S": float(S), "c": float(c), "cw": float(cw),
                 "cF": float(cF), "zeta": float(zeta), "kappa": float(kappa),
                 "q_star": t["q_star"], "delta_star": t["delta_star"],
                 "t_star": t["t_star"]}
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
        rows = [en.run_escrow(h["V"], h["q"], h["lam"], h["f"], h["d"], h["tau_opt"],
                              seed + s) for s in range(N_SEEDS)]
        rows0 = [en.run_escrow(h["V"], h["q"], h["lam"], h["f"], h["d"], 0.0,
                               seed + 100000 + s) for s in range(N_SEEDS)]
        raw = {"cost": [r["cost"] for r in rows],
               "cost_zero": [r["cost"] for r in rows0],
               "caught": [r["caught"] for r in rows]}
    elif kind == "p2":
        # simulate the participation-consistent equilibrium care (a_eq, u_eq); for the
        # both-active regime this equals the symmetric interior solution (a_N, u_N)
        D, q0 = h["D"], h["q0"]
        rows = [ek.run_split(D, q0, h["a_eq"], h["u_eq"], h["kA"], h["kU"], seed + s)
                for s in range(N_SEEDS)]
        rows_o = [ek.run_split(D, q0, h["a_opt"], h["u_opt"], h["kA"], h["kU"],
                               seed + 100000 + s) for s in range(N_SEEDS)]
        raw = {"J_eq": [r["J"] for r in rows], "J_opt": [r["J"] for r in rows_o],
               "acc_rate": [r["acc_rate"] for r in rows]}
    elif kind == "p3":
        rows = [ek.run_ladder(h["V"], h["q"], h["lam"], h["f"], h["d"], h["tau_opt"],
                              h["a"], h["L_star"], h["r"], h["theta"], h["AB"], seed + s)
                for s in range(N_SEEDS)]
        raw = {k: [r[k] for r in rows]
               for k in ("cost_0", "cost_E", "cost_S", "cost_B", "forfeit")}
    elif kind == "p4a":
        rows = [en.run_asym(h["D"], h["n"], h["q"], h["k"], h["beta"], seed + s)
                for s in range(N_SEEDS)]
        raw = {}
        for i in range(len(h["n"])):
            raw["harm_%d" % i] = [r["harm_%d" % i] for r in rows]
            raw["acc_%d" % i] = [r["acc_%d" % i] for r in rows]
    elif kind == "p4b":
        rows = [en.run_mediate(h["xs"], h["mu"], h["gamma"], seed + s)
                for s in range(N_SEEDS)]
        raw = {"r_%d" % i: [r["r_%d" % i] for r in rows] for i in range(len(h["xs"]))}
    elif kind == "p5":
        rows = [ek.run_mediation(h["delta_star"], h["t_star"], h["V"], h["S"], h["c"],
                                 h["cw"], h["zeta"], h["cF"], seed + s)
                for s in range(N_SEEDS)]
        raw = {k: [r[k] for r in rows]
               for k in ("theta", "alpha", "margin", "fmargin", "cheat_gain")}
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
    merged = {"meta": {"study": "S25", "n_seeds": N_SEEDS, "b_boot": B_BOOT,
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

#!/usr/bin/env python3
"""Reusable helpers for comparative-statics and boundary checks (verify_theory.py).

Copy into this study's verify_theory.py and adapt. Two release-blocking rules came
from Study 20 (M1, M2) and apply to every proposition:

  1. Comparative statics: EVERY parameter that appears in a proposition must have a
     finite-difference sign check.  An omitted parameter is a FAIL (a wrong sign on
     beta was missed because g5 never varied beta).  Use `check_param_signs`.
  2. Interior optimum: sample BOTH sides of a boundary condition (e.g. h >= v AND
     h < v).  Sampling only h > v*kappa missed an increasing branch.  Use `both_sides`.

This stub prints NOT IMPLEMENTED and exits 1 until replaced by the real checks.

Semantic pin (P2, default 2026-12-24, from the Study 26-27 audits): print every
comparative-statics sentence as a direction map and check it against finite differences
with `check_direction_phrase`; prove the pin is not vacuous with
`negative_control_directions` (flip one direction -> must fail); pin every printed
direction phrase or inequality literal with `pin_literal_with_negative_control`.
"""

from __future__ import annotations

import json
import sys


def central_diff(f, x, i, rel=1e-6):
    """Central finite-difference partial of f w.r.t. x[i]."""
    step = rel * max(1.0, abs(x[i]))
    xp = list(x)
    xp[i] += step
    xm = list(x)
    xm[i] -= step
    return (f(xp) - f(xm)) / (2.0 * step)


def sign(v, tol=1e-8):
    return 1 if v > tol else (-1 if v < -tol else 0)


def check_param_signs(f, x0, names, expected, rel=1e-6):
    """Rule 1: finite-difference sign for EVERY proposition parameter.

    names: every parameter symbol appearing in the proposition (list, in x0 order).
    expected: {name: +1 | -1 | 0}.  A missing name is a FAIL, never silently skipped.
    """
    missing = [n for n in names if n not in expected]
    if missing:
        raise AssertionError(f"comparative-statics check missing parameters: {missing}")
    for i, name in enumerate(names):
        d = central_diff(f, x0, i, rel=rel)
        got = sign(d)
        if got != expected[name]:
            raise AssertionError(
                f"d f / d {name} = {d:+.6g} (sign {got:+d}), expected {expected[name]:+d}"
            )


def both_sides(boundary_side, eps=1e-3):
    """Rule 2: cross-sample an interior-optimum boundary on both sides.

    boundary_side(delta) builds a parameter vector at signed distance delta from the
    boundary.  Example (h >= v): boundary_side = lambda d: [v + d, ...] -> h = v +/- eps.
    Returns [(+eps, point_plus), (-eps, point_minus)] so the test covers both regimes.
    """
    return [(+eps, boundary_side(+eps)), (-eps, boundary_side(-eps))]


def check_direction_phrase(f, x0, names, parsed, rel=1e-6):
    """Semantic pin P2: compare a printed direction phrase with finite differences.

    parsed is the map read off the prose, e.g. "f rises in a and falls in b" ->
    {"a": +1, "b": -1}. EVERY parameter of the sentence must appear in `names`/`parsed`
    (an omitted parameter is a FAIL), and each sign must equal the central
    finite-difference sign of f at x0. Returns the finite-difference map.
    """
    missing = [n for n in names if n not in parsed]
    extra = [n for n in parsed if n not in names]
    if missing or extra:
        raise AssertionError(f"direction phrase parameter mismatch: missing={missing} extra={extra}")
    fd = {name: sign(central_diff(f, x0, i, rel=rel)) for i, name in enumerate(names)}
    bad = {n: (parsed[n], fd[n]) for n in names if parsed[n] != fd[n]}
    if bad:
        raise AssertionError(f"direction phrase disagrees with finite differences (prose, fd): {bad}")
    return fd


def negative_control_directions(f, x0, names, parsed, rel=1e-6):
    """Semantic pin P2 negative control: flipping ONE direction must FAIL the check.

    A pin that still passes after the flip is vacuous (every semantic pin ships with a
    mutation negative control). Returns True when the flipped map is rejected.
    """
    if not names:
        raise AssertionError("direction phrase negative control needs at least one parameter")
    mutated = dict(parsed)
    mutated[names[0]] = -mutated[names[0]]
    try:
        check_direction_phrase(f, x0, names, mutated, rel=rel)
    except AssertionError:
        return True
    raise AssertionError("direction phrase negative control passed — the pin is vacuous")


def pin_literal_with_negative_control(text, phrase, old, new):
    """Semantic pin P2 for a prose direction phrase or a printed inequality literal.

    `phrase` must occur exactly once in the whitespace-normalized text, and swapping
    `old` -> `new` (e.g. 'rises' -> 'falls', '<' -> '>') must remove it. Use this on
    main.tex / README to pin full-sentence direction phrases and inequalities.
    """
    norm = " ".join(str(text).split())
    if norm.count(phrase) != 1:
        raise AssertionError(f"pinned phrase must occur exactly once: {phrase!r} (found {norm.count(phrase)})")
    mutated_phrase = phrase.replace(old, new)
    if mutated_phrase == phrase:
        raise AssertionError(f"negative control did not change the phrase: {phrase!r}")
    mutated = norm.replace(phrase, mutated_phrase)
    if mutated.count(phrase) != 0 or mutated.count(mutated_phrase) != 1:
        raise AssertionError(f"negative control did not swap the pinned phrase: {phrase!r}")
    return True


def main() -> int:
    print(json.dumps({
        "verdict": "NOT IMPLEMENTED",
        "detail": "Implement verify_theory.py using check_param_signs (every proposition "
                  "parameter) and both_sides (interior-optimum boundary) before release.",
    }, ensure_ascii=False))
    return 1


if __name__ == "__main__":
    sys.exit(main())

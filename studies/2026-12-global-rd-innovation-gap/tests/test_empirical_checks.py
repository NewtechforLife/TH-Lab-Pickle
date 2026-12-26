"""Default empirical pre-gate tests (skeleton, 2026-12-25; keep and adapt).

G5  falsy-zero AST gate (Study 30 M1): a legitimate 0 must not be dropped by `if not v`;
G6  English causal lint (L-222): the negation exemption is prefix-scoped to the verb phrase;
G7  manuscript_kr.md decimal pool: every decimal comes from the stored results.
Each helper is pinned with a positive and a negative control on tiny synthetic inputs.
"""

from __future__ import annotations

import sys
from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent
SRC = STUDY / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import empirical_checks as ec  # noqa: E402


def test_g5_falsy_zero_positive_and_negative_controls() -> None:
    # positive control: the Study 30 M1 pre-fix shape (zero-valued record dropped)
    m1 = 'for r in rows:\n    if not iso or not r.get("value"):\n        continue\n'
    hits = ec.find_falsy_zero_risks(m1, "m1.py")
    assert hits and "dict-get" in hits[0]
    assert ec.find_falsy_zero_risks('v = rec.get("value") or None\n')
    assert ec.find_falsy_zero_risks('if r.get("value"):\n    use(r["value"])\n')
    # negative controls: safe shapes must stay silent
    assert ec.find_falsy_zero_risks(
        'for r in rows:\n    if not iso or r.get("value") is None:\n        continue\n') == []
    assert ec.find_falsy_zero_risks('if not names:\n    return []\n') == []
    assert ec.find_falsy_zero_risks('if count == 0:\n    continue\n') == []
    assert ec.find_falsy_zero_risks('label = value or ""\n') == []
    assert ec.find_falsy_zero_risks('return v / total if total else float("nan")\n') == []


def test_g6_causal_lint_prefix_scoped_negation() -> None:
    # L-222 positive control: a "cannot" attached to another predicate must not exempt "raise"
    l222 = (
        "Fewer births today raise dependency with a lag of decades that a cross-section "
        "cannot capture."
    )
    assert ec.causal_lint_en(l222)
    assert ec.causal_lint_en("Higher old-age dependency raises current health spending by 1.88 pp.")
    # negative controls: negation before the verb, association wording, comparative adjective
    assert ec.causal_lint_en("The estimates do not raise dependency in this specification.") == []
    assert ec.causal_lint_en("Higher debt is associated with lower health spending.") == []
    # negation in a later clause must not exempt the causal verb
    assert ec.causal_lint_en("Interest raises spending, but the pattern is not causal.")
    # a later "cannot" in the same clause still does not exempt (prefix scope)
    assert ec.causal_lint_en("The estimates raise spending, which the authors cannot explain.")


def test_g7_korean_decimal_pool() -> None:
    results = {"estimate": 0.1234, "ci": [-0.5678, 0.9], "share": 0.25}
    pool = ec.build_decimal_pool(results)
    ok = "추정값 0.1234 [-0.5678, 0.9000], 비율 12.34%, 25.00%."
    assert ec.check_manuscript_kr_decimals(ok, pool=pool) == []
    bad = ec.check_manuscript_kr_decimals("추정값 0.1234, 다른 값 0.9999.", pool=pool)
    assert bad and "0.9999" in bad[0]
    # a token cannot hide inside a larger number: 7.25 is not satisfied by 17.25
    assert ec.check_manuscript_kr_decimals("감소율 17.25%", pool={"7.25"}) != []
    assert ec.check_manuscript_kr_decimals("감소율 7.25%", pool={"7.25"}) == []


def test_g6_causal_lint_innovation_outcome_vocabulary() -> None:
    """S33 outcome nouns (exports/patents/articles, 수출/특허/논문) are part of the lint."""
    assert ec.causal_lint_en("Higher R&D intensity causes higher high-technology exports.")
    assert ec.causal_lint_en("R&D spending raises patents.")
    assert ec.causal_lint_en("Research reduces articles.")
    assert ec.causal_lint_kr("R&D는 수출을 증가시킨다.")
    assert ec.causal_lint_kr("연구비는 특허를 높인다.")
    assert ec.causal_lint_kr("지원은 논문을 증가시킨다.")
    # negative controls: association wording stays silent
    assert ec.causal_lint_en("R&D intensity is associated with higher high-technology exports.") == []
    assert ec.causal_lint_kr("R&D는 수출과 양의 연관을 보입니다.") == []

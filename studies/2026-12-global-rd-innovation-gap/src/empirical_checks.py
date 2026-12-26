#!/usr/bin/env python3
"""Shared empirical pre-audit checks for TH-Lab (stdlib only).

Three defects that recurred in the Study 26-30 independent audits, packaged as common
helpers so a new study receives them by default (``platform/new_study.py`` copies this
file into ``src/empirical_checks.py`` and the skeleton's ``src/check_numbers.py`` wires
it into its static pre-gate). A study folder stays self-contained: it never imports
platform/, it carries its own copy of this module.

G5  find_falsy_zero_risks(source, filename)
    AST scan for truthiness tests on numeric data values that silently drop a legitimate
    0 (Study 30 M1: ``if not iso or not r.get("value"): continue`` discarded 299 real
    zeros of World Bank raw data). Catches ``not <numeric>`` / ``if <numeric>`` /
    ``<numeric> or <default>`` in the three shapes where zero is a valid value.
    Negative controls (safe code) are listed in TH-Lab/tests/test_platform.py and in
    the skeleton's tests/test_empirical_checks.py.

G6  causal_lint_en(text) / causal_lint_kr(text)
    Causal-verb lint for prose. English negation/qualification exemptions are PREFIX
    Scoped: only the clause text up to the end of the matched verb phrase is searched
    (LESSONS L-222 — an unrelated "cannot" later in the clause must not exempt "raise").
    Korean places the qualifier after the verb, so the Korean exemption keeps clause
    scope. ``latex_prose_for_lint`` strips comments, floats, citations and control words
    from a main.tex before linting.

G7  build_decimal_pool(results) / check_manuscript_kr_decimals(text, ...)
    Every decimal token in ``manuscript_kr.md`` must belong to the formatted results
    pool (numeric leaves scaled by 100, 1e-2, 1e-6, 1e-9, abs, 0-4 decimals). Catches a
    Korean summary number that no stored result supports, and a token hiding inside a
    larger number (17.25% does not satisfy 7.25%).
"""

from __future__ import annotations

import ast
import math
import re
from pathlib import Path

__all__ = [
    "NUMERIC_DATA_KEYS",
    "NUMERIC_DATA_VARS",
    "find_falsy_zero_risks",
    "scan_falsy_zero_tree",
    "split_sentences",
    "split_clauses",
    "negation_exempts_en",
    "ADJECTIVE_PREV_EN",
    "AND_COORD_ADJECTIVES_EN",
    "causal_lint_en",
    "causal_lint_kr",
    "latex_prose_for_lint",
    "numeric_leaves",
    "build_decimal_pool",
    "decimal_tokens",
    "find_decimals_outside_pool",
    "check_manuscript_kr_decimals",
]

# ---------------------------------------------------------------------------
# G5 — falsy test on numeric data values (Study 30 M1)
# ---------------------------------------------------------------------------

# Keys of numeric record fields whose legitimate value can be 0. Exact (whole-key) match
# only: generic flags such as ``page_count_ok``, ``health_exp_gdp`` or ``cost_rate_late``
# stay outside the gate so existing studies raise no false alarms.
NUMERIC_DATA_KEYS = frozenset({
    "value", "val", "amount", "score", "count", "num", "number", "total", "sum",
    "estimate", "mean", "sd", "pct", "percent", "rate", "ratio", "share", "balance",
    "price", "weight", "prob", "obs", "year", "gdp", "debt", "growth", "inflation",
    "deficit", "revenue", "coef", "beta", "n", "min", "max",
})
# Bare local variable names treated as numeric data values (only inside a skip branch:
# ``if not <name>: continue``).
NUMERIC_DATA_VARS = frozenset({
    "value", "val", "amount", "score", "estimate", "mean", "sd", "pct", "total", "sum",
})
_BOOL_PREFIXES = ("is_", "has_", "any_", "all_", "no_", "not_", "use_", "can_", "should_",
                  "allow_", "has", "is")
_BOOL_NAMES = frozenset({"ok", "found", "exists", "missing", "empty", "done", "flag",
                         "enabled", "valid", "available", "present", "passed", "success"})


def _numeric_like(node: ast.AST, allow_name: bool = True) -> str | None:
    """Return a short label when the expression may legitimately evaluate to numeric 0."""
    if isinstance(node, ast.Subscript):
        key = node.slice
        if isinstance(key, ast.Constant) and isinstance(key.value, str) \
                and key.value.strip().lower() in NUMERIC_DATA_KEYS:
            return "subscript"
        return None
    if isinstance(node, ast.Call):
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr in ("get", "pop", "setdefault") \
                and node.args:
            arg = node.args[0]
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str) \
                    and arg.value.strip().lower() in NUMERIC_DATA_KEYS:
                return "dict-get"
        return None
    if isinstance(node, ast.Name) and allow_name:
        low = node.id.lower()
        if any(low.startswith(p) for p in _BOOL_PREFIXES) or low in _BOOL_NAMES:
            return None
        if low in NUMERIC_DATA_VARS:
            return "numeric-name"
    return None


def _is_zero_constant(node: ast.AST) -> bool:
    """True for the literal 0 / 0.0 (a fallback 0 preserves a zero value)."""
    return (isinstance(node, ast.Constant) and isinstance(node.value, (int, float))
            and not isinstance(node.value, bool) and node.value == 0)


def _is_str_constant(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, str)


def _body_contains_continue(body: list[ast.stmt]) -> bool:
    return any(isinstance(n, ast.Continue) for stmt in body for n in ast.walk(stmt))


def find_falsy_zero_risks(source: str, filename: str = "<src>") -> list[str]:
    """G5: AST scan for falsy tests that treat a legitimate 0 as missing (Study 30 M1).

    Reported shapes:
      * ``if ... not <numeric> ...: continue`` (skip-record branch; also inside an ``or``
        boolean chain such as ``if not iso or not r.get("value"): continue``);
      * ``if <numeric>:`` truthy test on a numeric record field (``r.get("value")``,
        ``r["value"]``) in any branch;
      * ``<numeric> or <fallback>`` where the fallback is neither 0 nor a string literal
        (``rec.get("value") or None`` turns a real zero into None).

    Safe forms are NOT reported: ``is None`` checks, ``if not names:`` on lists, ``if not
    (a and b):``, ``if count == 0:``, ``if total:`` division guards on bare local names,
    ``x or ""`` string defaults, ``x or 0.0``. Returns ``"<file>:<line>: ..."`` strings.
    """
    tree = ast.parse(source, filename=filename)
    hits: list[str] = []

    def seg(expr: ast.AST) -> str:
        text = ast.get_source_segment(source, expr) or ast.dump(expr)
        text = re.sub(r"\s+", " ", text)
        return text if len(text) <= 80 else text[:77] + "..."

    def check_test(node: ast.AST, expr: ast.AST, skip_ctx: bool) -> None:
        if isinstance(expr, ast.UnaryOp) and isinstance(expr.op, ast.Not):
            inner = expr.operand
            if isinstance(inner, ast.BoolOp):
                for v in inner.values:
                    check_test(node, v, skip_ctx)
                return
            label = _numeric_like(inner)
            if label and (skip_ctx or label != "numeric-name"):
                hits.append(f"{filename}:{node.lineno}: `not` on {label} `{seg(expr)}` "
                            f"drops a legitimate 0 — compare with `is None` instead")
            return
        if isinstance(expr, ast.BoolOp):
            for v in expr.values:
                check_test(node, v, skip_ctx)
            return
        label = _numeric_like(expr, allow_name=False)
        if label:
            hits.append(f"{filename}:{node.lineno}: truthy test on {label} `{seg(expr)}` "
                        f"treats a legitimate 0 as missing — compare with `is None`")

    for node in ast.walk(tree):
        if isinstance(node, (ast.If, ast.IfExp)):
            skip_ctx = isinstance(node, ast.If) and _body_contains_continue(node.body)
            check_test(node, node.test, skip_ctx)
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
            for i, value in enumerate(node.values[:-1]):
                fallback = node.values[i + 1]
                label = _numeric_like(value, allow_name=True)
                if label and not _is_zero_constant(fallback) and not _is_str_constant(fallback):
                    hits.append(f"{filename}:{node.lineno}: `or` fallback on {label} `{seg(value)}` "
                                f"replaces a legitimate 0 — test `is None` explicitly")
    return hits


def scan_falsy_zero_tree(root: str | Path, skip_dirs: tuple[str, ...] = (
        "__pycache__", ".pytest_cache", ".git")) -> list[str]:
    """Run :func:`find_falsy_zero_risks` over every ``*.py`` under ``root`` (sorted)."""
    base = Path(root)
    hits: list[str] = []
    for path in sorted(base.rglob("*.py")):
        if any(part in skip_dirs for part in path.parts):
            continue
        rel = path.relative_to(base).as_posix()
        try:
            hits.extend(find_falsy_zero_risks(path.read_text(encoding="utf-8"), rel))
        except SyntaxError as exc:
            hits.append(f"{rel}:{exc.lineno}: syntax error ({exc.msg})")
        except (OSError, UnicodeDecodeError):
            continue
    return hits


# ---------------------------------------------------------------------------
# G6 — English / Korean causal-language lint (prefix-scoped negation, L-222)
# ---------------------------------------------------------------------------

CAUSAL_EN = re.compile(
    r"\b(raise|raises|raised|increase|increases|increased|reduce|reduces|reduced|lower|lowers|"
    r"lowered|drive|drives|boost|boosts|cause|causes|caused|leads? to|led to|curb|curbs|"
    r"bring down|brings down|improve|improves|worsen|worsens|shrink|shrinks|cut|cuts|"
    r"expand|expands|erode|erodes|dampen|dampens|push up|pushes up|push down|pushes down|"
    r"weaken|weakens|strengthen|strengthens|depress|depresses|stimulate|stimulates|"
    r"suppress|suppresses|suppressed|undermine|undermines|undermined|curtail|curtails|curtailed|"
    r"stifle|stifles|stifled|hamper|hampers|hampered|impede|impedes|impeded|obstruct|obstructs|obstructed|"
    r"diminish|diminishes|diminished|squeeze|squeezes|squeezed|hurt|hurts|harm|harms|"
    r"drag down|drags down|dragged down|hold down|holds down|held down|"
    r"pull down|pulls down|pulled down|crowd out|crowds out|crowded out|slash|slashes|slashed|"
    r"cut back|cuts back|shave|shaves|shaved)\b"
    r"(?:\s+(?!and\b|or\b|of\b|in\b|on\b|to\b|for\b|by\b|with\b|from\b|that\b|which\b|is\b|are\b|was\b|were\b|be\b|been\b)[A-Za-z\-]+){0,4}\s+"
    r"(spending|debt|balance|revenue|expenditure|growth|inflation|distress|deficit|education|health|"
    r"savings?|outcomes?|ratio|burden|tax|investment|output|unemployment|poverty|inequality|"
    r"dependency|dependencies|exports|patents|articles)\b",
    re.I)
NEG_EN = re.compile(r"\b(not|no|never|cannot|can not|without|nor|none|neither|unlikely|fails? to)\b", re.I)
# A comparative adjective ("lower health spending") or a coordinated noun phrase is not a
# causal verb: skip when the word right before the match is one of these. Precision over
# recall — a release gate must not raise false alarms on pure association sentences
# ("is associated with lower health spending", "with 1.88 pp lower GDP growth").
ADJECTIVE_PREV_EN = frozenset({
    "a", "an", "the", "with", "of", "than", "much", "far", "even", "significantly",
    "slightly", "substantially", "markedly", "somewhat", "relatively", "consistently",
    "systematically", "strongly", "negatively", "positively", "pp",
})
# After "and", only these verb-shaped words are read as adjectives (coordinated association
# lists: "associated with lower health spending ... and lower debt"); other verbs after
# "and" stay causal ("cut taxes and increased education spending").
AND_COORD_ADJECTIVES_EN = frozenset({"lower", "lowered", "reduced", "harm"})
CAUSAL_KR = re.compile(
    r"(높인다|높였다|높인|낮춘다|낮췄다|낮춘|줄인다|줄였다|줄인|늘린다|늘렸다|늘린|유발한다|유발했다|"
    r"초래한다|초래했다|악화시킨다|악화시켰다|개선한다|개선했다|증가시킨다|증가시켰다|감소시킨다|감소시켰다|"
    r"확대한다|확대했다|축소한다|축소했다|밀어낸다|밀어냈다|끌어올린다|끌어올렸다)")
NEG_KR = re.compile(r"(않|없|아님|아니다|못|안 )")
OUTCOME_KR = re.compile(r"(지출|부채|재정|수입|성장|물가|위기|적자|교육|보건|의료|세수|투자|수출|특허|논문)")


def split_sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text)
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z\\])", text)
    return [p.strip() for p in parts if p.strip()]


def split_clauses(sentence: str) -> list[str]:
    return [c for c in re.split(r";|—|\bbut\b|\bwhereas\b|\bhowever\b|\bwhile\b", sentence, flags=re.I)
            if c.strip()]


def negation_exempts_en(clause: str, match_end: int) -> bool:
    """L-222 prefix scope: search for a negation/qualifier only up to the end of the match.

    ``match_end`` is the end offset of the causal verb phrase (verb + modifiers + outcome)
    inside ``clause``. A negation later in the clause (e.g. "cannot" attached to another
    predicate) does not exempt the causal verb.
    """
    return NEG_EN.search(clause[:match_end]) is not None


def causal_lint_en(text: str) -> list[tuple[str, str]]:
    """English causal-verb lint. Negation exception is prefix-scoped to the match (L-222).

    Also skips a match whose immediately preceding word marks a comparative adjective or
    a coordinated noun phrase (``ADJECTIVE_PREV_EN``) — e.g. "associated with lower
    health spending" is an association sentence, not a causal claim.
    """
    hits: list[tuple[str, str]] = []
    for sent in split_sentences(text):
        for clause in split_clauses(sent):
            for m in CAUSAL_EN.finditer(clause):
                prev_words = re.findall(r"[A-Za-z%]+", clause[:m.start()])
                prev = prev_words[-1].lower() if prev_words else ""
                verb = m.group(0).split()[0].lower()
                if prev in ADJECTIVE_PREV_EN:
                    continue
                if prev == "and" and verb in AND_COORD_ADJECTIVES_EN:
                    continue
                if negation_exempts_en(clause, m.end()):
                    continue
                hits.append((m.group(0), clause.strip()[:160]))
    return hits


def causal_lint_kr(text: str) -> list[tuple[str, str]]:
    """Korean causal-verb lint. The outcome noun is searched within +-25 chars of the verb.

    Korean places the qualifier after the verb (L-222), so the negation exception keeps
    clause scope (do not narrow it to a prefix).
    """
    hits: list[tuple[str, str]] = []
    for sent in re.split(r"[.!?]\s|\n", text):
        for clause in re.split(r"[;]|그러나|하지만|반면|다만", sent):
            for m in CAUSAL_KR.finditer(clause):
                lo = max(0, m.start() - 25)
                hi = min(len(clause), m.end() + 25)
                if OUTCOME_KR.search(clause[lo:hi]) is None:
                    continue
                if NEG_KR.search(clause):
                    continue
                hits.append((m.group(0), clause.strip()[:160]))
    return hits


def strip_latex_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", line) for line in text.splitlines())


def strip_latex_floats(text: str) -> str:
    text = re.sub(r"\\begin\{table\*?\}.*?\\end\{table\*?\}", " ", text, flags=re.S)
    text = re.sub(r"\\begin\{sidewaystable\}.*?\\end\{sidewaystable\}", " ", text, flags=re.S)
    text = re.sub(r"\\begin\{figure\*?\}.*?\\end\{figure\*?\}", " ", text, flags=re.S)
    return text


def latex_prose_for_lint(tex: str) -> str:
    """LaTeX source → plain English prose for :func:`causal_lint_en`.

    Keeps only the document body, removes comments, tables/figures (captions included),
    ``\\cite`` arguments and control words (macros carry values audited elsewhere).
    """
    body = tex.split("\\begin{document}", 1)[1] if "\\begin{document}" in tex else tex
    text = strip_latex_comments(body)
    text = strip_latex_floats(text)
    text = re.sub(r"\\cite[pt]?\*?(?:\[[^\]]*\])*\{[^}]*\}", " ", text)
    text = re.sub(r"\\[A-Za-z]+", " ", text)
    return text


# ---------------------------------------------------------------------------
# G7 — manuscript_kr.md decimal pool
# ---------------------------------------------------------------------------

_DECIMAL_RE = re.compile(r"\d+\.\d+")


def numeric_leaves(obj) -> list[float]:
    """All finite numeric leaves (bool excluded) of a nested JSON-like object."""
    out: list[float] = []
    if isinstance(obj, dict):
        for v in obj.values():
            out.extend(numeric_leaves(v))
    elif isinstance(obj, list):
        for v in obj:
            out.extend(numeric_leaves(v))
    elif isinstance(obj, bool):
        return out
    elif isinstance(obj, (int, float)):
        if math.isfinite(float(obj)):
            out.append(float(obj))
    return out


def build_decimal_pool(results) -> set[str]:
    """Formatted decimal strings a stored result supports (0-4 decimals + scalings).

    For each numeric leaf v: v, v*100, v/100, v/1e6, v/1e9, |v|; for each of them and
    each decimal count 0..4 the ``f"{c:.{nd}f}"`` string, its unsigned form, and the
    negative form when c is positive.
    """
    pool: set[str] = set()
    for v in numeric_leaves(results):
        candidates = [v, v * 100.0, v / 100.0, v / 1e6, v / 1e9, abs(v)]
        for c in candidates:
            for nd in range(0, 5):
                s = f"{c:.{nd}f}"
                pool.add(s)
                if s.startswith("-"):
                    pool.add(s[1:])
                    pool.add("-" + s)
    return pool


def decimal_tokens(text: str) -> list[str]:
    """All ``\\d+.\\d+`` tokens in the text, in order (e.g. ``17.25`` → token ``17.25``)."""
    return _DECIMAL_RE.findall(text or "")


def find_decimals_outside_pool(text: str, results=None, *,
                               pool: set[str] | None = None) -> list[str]:
    """Sorted distinct decimal tokens in ``text`` that the results pool does not support.

    Pass either stored ``results`` (pool built by :func:`build_decimal_pool`) or a ready
    ``pool``. Each distinct offending token is reported once. Exact token match, so
    ``7.25`` is not satisfied by ``17.25``.
    """
    if pool is None:
        pool = build_decimal_pool(results if results is not None else {})
    return sorted({t for t in decimal_tokens(text) if t not in pool})


def check_manuscript_kr_decimals(text: str, results=None, *,
                                 pool: set[str] | None = None,
                                 name: str = "manuscript_kr.md") -> list[str]:
    """G7 findings: decimal tokens of a Korean summary absent from the results pool."""
    bad = find_decimals_outside_pool(text, results, pool=pool)
    if not bad:
        return []
    return [f"{name}: {len(bad)} decimal token(s) not in the results pool: {bad[:15]}"]

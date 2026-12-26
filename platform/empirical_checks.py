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

G8  check_bound_p_tex(text, name)
    Forbids the 'p =<' typesetting error: a bound p-value ('p \\le 0.001' or 'p < 0.001')
    printed after an '=' sign (Study 32-33 m2: a bound p macro follows '=' and renders
    'p =< 0.001').

G9  check_readme_direction(text, name) / check_readme_direction_docs(docs)
    Binds direction words in README.md / README.ko.md to the sign of the number they
    describe: English 'positively/negatively associated', 'positive/negative ...
    association|coefficient'; Korean '양의/음의 ... 연관'. The first number after the
    direction word (same sentence, within a window) supplies the sign; a direction word
    with no number or with a contradicting sign is a finding (Study 33 G11 README pin).

G10 sync_index_hashes(study_dir, index_path, apply=...) / check_index_hashes(...)
    Compares the actual SHA-256 of the study's PDF, ZIP package and
    results/analysis_results.json with the hashes recorded in RESEARCH_INDEX.json (only
    tokens bound to an artifact label: 'PDF SHA-256 <hex>', 'ZIP ... SHA-256 <hex>',
    'analysis_results.json SHA-256 <hex>') and, with apply=True, rewrites only those
    stale tokens. Never creates an index entry and refuses to write when the file's JSON
    formatting cannot be reproduced byte for byte (Study 33 m3: hand-edited ZIP hash).
"""

from __future__ import annotations

import ast
import hashlib
import json
import math
import os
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
    "check_bound_p_tex",
    "EN_DIRECTION_RX",
    "KR_DIRECTION_RX",
    "check_readme_direction",
    "check_readme_direction_docs",
    "study_artifact_paths",
    "sync_index_hashes",
    "check_index_hashes",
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
    r"dependency|dependencies)\b",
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
OUTCOME_KR = re.compile(r"(지출|부채|재정|수입|성장|물가|위기|적자|교육|보건|의료|세수|투자)")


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


# ---------------------------------------------------------------------------
# G8 — bound-p typesetting: 'p =<' forbidden (Study 32-33 m2)
# ---------------------------------------------------------------------------

# A bound p printed after '=' ('p =< 0.001', 'p = < 0.001') is the m2 defect: the macro
# carries '<0.001' and an '=' in front of it renders '=<'. The look-behind keeps
# macro names ending in p (e.g. \SfpValue, Sfp) out, and only a standalone p/P counts.
_BOUND_P_RE = re.compile(r"(?<![A-Za-z\\])[pP]\s*=\s*<")


def check_bound_p_tex(text: str, name: str = "main.tex") -> list[str]:
    """G8: flag 'p =<' / 'p = <' typesetting in LaTeX source (or extracted PDF text).

    Correct forms are ``p \\le 0.001`` (bound) or ``p < 0.001``. Returns
    ``"<name>:<line>: ..."`` findings. Runs on any text; a LaTeX comment line is skipped
    when ``name`` ends with ``.tex``.
    """
    findings: list[str] = []
    is_tex = str(name).lower().endswith(".tex")
    for lineno, line in enumerate(text.splitlines(), 1):
        if is_tex and line.lstrip().startswith("%"):
            continue
        for m in _BOUND_P_RE.finditer(line):
            snippet = re.sub(r"\s+", " ", line[max(0, m.start() - 30):m.end() + 30]).strip()
            findings.append(
                f"{name}:{lineno}: bound p printed after '=' ('{m.group(0)}') renders '=<' "
                f"— use p \\le or p < instead: {snippet}"
            )
    return findings


# ---------------------------------------------------------------------------
# G9 — README direction word bound to the sign of its number (Study 33 G11)
# ---------------------------------------------------------------------------

EN_DIRECTION_RX = re.compile(
    r"\b(positively|negatively)\s+associated\b"
    r"|\b(positive|negative)\b(?:\s+[A-Za-z][\w-]*){0,4}?\s+(?:association|coefficient)\b",
    re.I,
)
KR_DIRECTION_RX = re.compile(r"(양의|음의)\s*(?:[가-힣]+\s*)?연관")
_KR_DECIMAL_RX = re.compile(r"(?<![\d.])[+-]?\d+\.\d+(?!\s*%)")
_EN_NUMBER_RX = re.compile(r"(?<![\d.])[+-]?\d+(?:\.\d+)?")
_P_VALUE_BEFORE_RX = re.compile(r"(?i)\bp\s*[=<>≤≥]\s*$")
_CLAUSE_CUT_RX = re.compile(r";|—|\.\s")
_SENT_SPLIT_RX = re.compile(r"(?<=[.!?])\s+")
_WS_RE = re.compile(r"\s+")


def _bound_number(after: str, before: str, num_rx: re.Pattern) -> str | None:
    """Number that supplies the sign of a direction word: first after, else nearest before.

    A p-value ('p=0.011', 'p<0.001') never supplies the sign. The backward search stops at
    the previous clause boundary (; — or a sentence-ending '. ').
    """
    for mt in num_rx.finditer(after):
        if _P_VALUE_BEFORE_RX.search(after[max(0, mt.start() - 6): mt.start()]):
            continue
        return mt.group(0)
    cuts = list(_CLAUSE_CUT_RX.finditer(before))
    tail = before[cuts[-1].end():] if cuts else before
    valid = [mt.group(0) for mt in num_rx.finditer(tail)
             if not _P_VALUE_BEFORE_RX.search(tail[max(0, mt.start() - 6): mt.start()])]
    return valid[-1] if valid else None


def _norm_ws(text: str) -> str:
    # a Unicode minus (U+2212) is how typeset summaries write a negative number
    return _WS_RE.sub(" ", (text or "").replace("\u2212", "-")).strip()


def _direction_lang(name: str, lang: str | None) -> str:
    if lang:
        low = lang.lower()
        return "ko" if low.startswith("ko") or low.startswith("kr") else "en"
    low = str(name).lower()
    if low.endswith(".ko.md") or "_kr.md" in low or ".ko." in low:
        return "ko"
    return "en"


def check_readme_direction(text: str, name: str = "README.md", *, lang: str | None = None,
                           window: int | None = None) -> list[str]:
    """G9: direction words in README.md / README.ko.md must agree with their number.

    English (README.md): 'positively/negatively associated' and 'positive/negative ...
    association|coefficient'. Korean (README.ko.md): '양의/음의 ... 연관'. The first
    number after the direction word in the same sentence, within ``window`` characters
    (default 70 English / 60 Korean), supplies the sign; when nothing follows, the
    nearest number before the direction word (same clause, p-values skipped) is used —
    "HHI (+0.275) are positively associated with inflation" binds +0.275. An unsigned or
    '+' number is positive, '-' is negative (Korean binds signed decimals only, not
    percentages). A direction word with no bound number, or a number of the opposite
    sign, is a finding. ``lang`` is inferred from the file name when omitted.
    """
    kind = _direction_lang(name, lang)
    rx = KR_DIRECTION_RX if kind == "ko" else EN_DIRECTION_RX
    num_rx = _KR_DECIMAL_RX if kind == "ko" else _EN_NUMBER_RX
    if window is None:
        window = 60 if kind == "ko" else 70
    findings: list[str] = []
    for sent in _SENT_SPLIT_RX.split(_norm_ws(text)):
        matches = list(rx.finditer(sent))
        for idx, m in enumerate(matches):
            if kind == "ko":
                word = m.group(1)
                want_pos = word == "양의"
            else:
                word = m.group(1) or m.group(2)
                want_pos = word.lower().startswith("pos")
            # the number must sit in the same clause: stop at the next direction word
            fwd_end = m.end() + window
            if idx + 1 < len(matches):
                fwd_end = min(fwd_end, matches[idx + 1].start())
            bwd_start = max(0, m.start() - window)
            if idx > 0:
                bwd_start = max(bwd_start, matches[idx - 1].end())
            tail = sent[m.end(): fwd_end]
            head = sent[bwd_start: m.start()]
            tok = _bound_number(tail, head, num_rx)
            ctx = sent[max(0, m.start() - 30): m.end() + 45]
            if tok is None:
                findings.append(
                    f"{name}: direction word {word!r} has no number within {window} chars: {ctx}"
                )
                continue
            if (float(tok) > 0) != want_pos:
                findings.append(
                    f"{name}: direction word {word!r} contradicts {tok} in: {ctx}"
                )
    return findings


def check_readme_direction_docs(docs: dict[str, str], *, window: int | None = None) -> list[str]:
    """Run :func:`check_readme_direction` on README.md and README.ko.md present in ``docs``."""
    out: list[str] = []
    for name in ("README.md", "README.ko.md"):
        text = docs.get(name)
        if text is not None:
            out.extend(check_readme_direction(text, name, window=window))
    return out


# ---------------------------------------------------------------------------
# G10 — RESEARCH_INDEX.json artifact SHA-256 sync (Study 33 m3)
# ---------------------------------------------------------------------------

# Artifact labels as they appear in RESEARCH_INDEX.json strings, and the gap allowed
# between the label, the words 'SHA-256' and the 64-hex token. A gap that contains
# another artifact label is not bound to this artifact (it is skipped, never guessed).
_INDEX_ARTIFACT_PATTERNS = {
    "pdf": ("PDF", re.compile(
        r"(?<![A-Za-z0-9_])PDF(?P<gap>[ -~]{0,60}?)SHA-256(?P<sep>[:\s`]*)(?P<hex>[0-9a-f]{64})(?![0-9a-f])")),
    "zip": ("ZIP", re.compile(
        r"(?<![A-Za-z0-9_])ZIP(?P<gap>[ -~]{0,120}?)SHA-256(?P<sep>[:\s`]*)(?P<hex>[0-9a-f]{64})(?![0-9a-f])")),
    "analysis": ("analysis_results.json", re.compile(
        r"analysis_results\.json(?P<gap>[ -~]{0,50}?)SHA-256(?P<sep>[:\s`]*)(?P<hex>[0-9a-f]{64})(?![0-9a-f])")),
}
_OTHER_LABELS = {"pdf": ("ZIP", "analysis_results.json"),
                 "zip": ("PDF", "analysis_results.json"),
                 "analysis": ("PDF", "ZIP")}
_BAD_GAP_CHARS = ("(", ")", "[", "]", "\n")


def _gap_is_bound(gap: str, kind: str) -> bool:
    """A gap binds the label to the following SHA-256 only when it is plain ASCII prose.

    Korean status notes put the analysis_results.json hash after an unrelated label
    ('PDF 20쪽), ... 재실행 동일(SHA-256 ...)'): a gap with non-ASCII text, brackets or
    another artifact label is never read as a binding to this artifact (Study 33 m3).
    """
    if any(ch in gap for ch in _BAD_GAP_CHARS):
        return False
    return not any(other in gap for other in _OTHER_LABELS[kind])


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def study_artifact_paths(study_dir: str | Path, entry: dict | None = None,
                         repo_root: str | Path | None = None) -> dict[str, Path | None]:
    """Locate the three hashed artifacts of a study: pdf, zip package, analysis results.

    The index entry's ``pdf`` / ``package`` paths win when they exist; otherwise the
    usual skeleton locations are tried (``paper/main.pdf``, ``latex/main.pdf``,
    ``*_package.zip``, ``results/analysis_results.json``). A missing artifact is None.
    """
    study = Path(study_dir)
    root = Path(repo_root) if repo_root is not None else None
    out: dict[str, Path | None] = {"pdf": None, "zip": None, "analysis": None}
    entry = entry if isinstance(entry, dict) else {}

    def _from_entry(key: str) -> Path | None:
        rel = entry.get(key)
        if rel and root is not None:
            cand = root / str(rel)
            if cand.is_file():
                return cand
        return None

    pdf = _from_entry("pdf")
    if pdf is None:
        for rel in ("paper/main.pdf", "latex/main.pdf", "paper/build/main.pdf"):
            cand = study / rel
            if cand.is_file():
                pdf = cand
                break
    out["pdf"] = pdf
    zip_path = _from_entry("package")
    if zip_path is None:
        for cand in sorted(study.glob("*_package.zip")) + sorted(study.glob("*.zip")):
            if cand.is_file() and cand.parent == study:
                zip_path = cand
                break
    out["zip"] = zip_path
    an = study / "results" / "analysis_results.json"
    out["analysis"] = an if an.is_file() else None
    return out


def _iter_strings(obj, path=""):
    """Yield (path, key, list_index, value) for every string inside a JSON-like object.

    Returns mutable handles so a caller can replace ``obj[key][idx] = new_value``.
    """
    if isinstance(obj, dict):
        for k, v in obj.items():
            sub = f"{path}.{k}" if path else str(k)
            if isinstance(v, str):
                yield (obj, k, None, v, sub)
            else:
                yield from _iter_strings(v, sub)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            sub = f"{path}[{i}]"
            if isinstance(v, str):
                yield (obj, i, i, v, sub)
            else:
                yield from _iter_strings(v, sub)


def _bound_hashes(entry: dict, kind: str) -> list[tuple[str, str]]:
    """[(string path, hex)] of 64-hex tokens in the entry bound to the artifact label."""
    _label, rx = _INDEX_ARTIFACT_PATTERNS[kind]
    out: list[tuple[str, str]] = []
    for _parent, _key, _idx, text, sub in _iter_strings(entry):
        for m in rx.finditer(text):
            if not _gap_is_bound(m.group("gap"), kind):
                continue
            out.append((sub, m.group("hex")))
    return out


def _replace_bound_hashes(entry: dict, kind: str, new_hex: str) -> list[dict]:
    """Replace every stale hash bound to ``kind`` inside the entry; return change records."""
    _label, rx = _INDEX_ARTIFACT_PATTERNS[kind]
    changes: list[dict] = []
    for parent, key, _idx, text, sub in list(_iter_strings(entry)):
        pieces: list[str] = []
        last = 0
        for m in rx.finditer(text):
            if not _gap_is_bound(m.group("gap"), kind):
                continue
            old = m.group("hex")
            if old == new_hex:
                continue
            pieces.append(text[last:m.start("hex")])
            pieces.append(new_hex)
            last = m.end("hex")
            changes.append({"artifact": kind, "field": sub, "old": old, "new": new_hex})
        if pieces:
            pieces.append(text[last:])
            parent[key] = "".join(pieces)
    return changes


def _json_style(raw: str, data) -> tuple[int | None, bool] | None:
    """(indent, ensure_ascii) that reproduce ``raw`` byte for byte from ``data``, else None."""
    for indent in (1, 2, 4, None):
        for ascii_ in (False, True):
            text = json.dumps(data, ensure_ascii=ascii_, indent=indent)
            if text + "\n" == raw or text == raw:
                return indent, ascii_
    return None


def sync_index_hashes(study_dir: str | Path, index_path: str | Path, *, apply: bool = True,
                      only: tuple[str, ...] | None = None) -> dict:
    """G10: compare (and with apply=True, update) the study's hashes in RESEARCH_INDEX.json.

    Checks the actual SHA-256 of the study PDF, ZIP package and results/analysis_results.json
    against the 64-hex tokens in the study's index entry that are bound to the matching
    artifact label. Returns a report::

        {"ok": bool, "study": name, "entry_id": "S33",
         "artifacts": {"pdf": {"path": ..., "sha256": ..., "recorded": [...],
                               "status": "match|stale|conflict|unrecorded|missing"},
                       "zip": ..., "analysis": ...},
         "changes": [{"artifact", "field", "old", "new"}], "errors": [...], "written": bool}

    Safety rules: an index entry must already exist (never created); only label-bound
    tokens are touched (a hash whose context does not name the artifact is left alone);
    a stale token is rewritten only when the entry records a single distinct value for
    that artifact (several distinct values = a conflict with an older narrative record:
    reported, never rewritten automatically); the file is written only when the new JSON
    reproduces the original formatting byte for byte (same indent and escaping) and only
    when there is no error; writes go through a temporary file in the same folder.
    ``apply=False`` is the dry run: it reports the changes it would make.
    """
    study = Path(study_dir).resolve()
    index_path = Path(index_path)
    report: dict = {"ok": False, "study": study.name, "entry_id": None, "artifacts": {},
                    "changes": [], "errors": [], "written": False}
    if not index_path.is_file():
        report["errors"].append(f"index file not found: {index_path}")
        return report
    raw = index_path.read_text(encoding="utf-8")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        report["errors"].append(f"invalid JSON in {index_path.name}: {exc}")
        return report
    repo_root = index_path.resolve().parent.parent
    rel_folder = study.relative_to(repo_root).as_posix() if study.is_relative_to(repo_root) else study.name
    entry = None
    for st in data.get("studies", []) if isinstance(data, dict) else []:
        if isinstance(st, dict) and str(st.get("folder", "")).rstrip("/") in (rel_folder, study.name):
            entry = st
            break
    if entry is None:
        report["errors"].append(f"no RESEARCH_INDEX entry for folder {rel_folder}")
        return report
    report["entry_id"] = entry.get("id")
    paths = study_artifact_paths(study, entry, repo_root)
    kinds = tuple(only) if only else ("pdf", "zip", "analysis")
    for kind in kinds:
        if kind not in _INDEX_ARTIFACT_PATTERNS:
            report["errors"].append(f"unknown artifact kind {kind!r}")
            continue
        path = paths.get(kind)
        sha = _sha256_file(path) if path is not None and path.is_file() else None
        recorded = _bound_hashes(entry, kind)
        info: dict = {"path": str(path) if path is not None else None, "sha256": sha,
                      "recorded": recorded, "status": "unrecorded"}
        if sha is None:
            info["status"] = "missing"
            if recorded:
                report["errors"].append(
                    f"{kind}: the index records a SHA-256 but the artifact is missing "
                    f"({_INDEX_ARTIFACT_PATTERNS[kind][0]})"
                )
            report["artifacts"][kind] = info
            continue
        if not recorded:
            report["artifacts"][kind] = info
            continue
        distinct = sorted({h for _, h in recorded})
        if distinct == [sha]:
            info["status"] = "match"
        elif len(distinct) > 1:
            info["status"] = "conflict"
            report["errors"].append(
                f"{kind}: RESEARCH_INDEX[{entry.get('id')}] records conflicting SHA-256 values "
                f"({', '.join(h[:12] + '…' for h in distinct)}); the file is {sha[:12]}… — "
                "resolve the older record by hand; nothing was rewritten"
            )
        else:
            info["status"] = "stale"
            report["changes"].extend(_replace_bound_hashes(entry, kind, sha))
        report["artifacts"][kind] = info
    if report["changes"] and not report["errors"]:
        if apply:
            style = _json_style(raw, json.loads(raw))
            if style is None:
                report["errors"].append(
                    "refusing to write: the index JSON formatting cannot be reproduced byte "
                    "for byte (no indent/ensure_ascii round-trip)")
            else:
                indent, ascii_ = style
                new_text = json.dumps(data, ensure_ascii=ascii_, indent=indent)
                if raw.endswith("\n"):
                    new_text += "\n"
                tmp = index_path.with_name(index_path.name + ".sync.tmp")
                tmp.write_text(new_text, encoding="utf-8")
                os.replace(tmp, index_path)
                report["written"] = True
    report["ok"] = not report["errors"]
    return report


def check_index_hashes(study_dir: str | Path, index_path: str | Path) -> list[str]:
    """G10 dry run: findings for stale / missing artifact hashes recorded in the index."""
    res = sync_index_hashes(study_dir, index_path, apply=False)
    out: list[str] = list(res["errors"])
    for kind, info in res["artifacts"].items():
        if info["status"] == "stale":
            rec = ", ".join(f"{sub}: {h[:12]}…" for sub, h in info["recorded"])
            out.append(
                f"RESEARCH_INDEX[{res['entry_id']}] {kind} SHA-256 stale — index records "
                f"{rec} but the file is {info['sha256'][:12]}…"
            )
        elif info["status"] == "missing" and info["recorded"]:
            out.append(f"RESEARCH_INDEX[{res['entry_id']}] {kind} hash recorded but the file is missing")
    return out

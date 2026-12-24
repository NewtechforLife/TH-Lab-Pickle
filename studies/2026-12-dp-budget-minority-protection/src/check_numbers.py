"""Number audit for the  dp-budget-minority-protection alert-fatigue manuscript (Study 27).

Checks (all must pass):
  1. Regeneration.  Re-run build_tables.py and make_figures.py and compare macros.tex,
     every generated table and every figure (figures/ and paper/figures/) byte-wise.
  2. Claim resolution.  Every macro is traced to its spec, re-evaluated and re-formatted.
  3. Coverage.  Every emitted macro has a claim and is used (unused macros fail).
  4. PDF extraction.  Every used macro's value appears in the text of paper/main.pdf.
  5. Control-word typo.  A control word followed directly by a digit fails.
  6. Formula claims.  Every hand-written display formula in src/formula_claims.py must
     occur in main.tex and agree numerically with src/theory.py.
  7. Prose numbers.  After stripping math, comments and macro arguments, every numeric
     literal left in the running text must equal some emitted macro value.
  8. Bibliography gate.  results/bib_verification.json must match the current inputs by
     content hash and be reproducible now.
  9. Part provenance.  Every results/parts/*.json must carry current code, condition and
     payload hashes; the merged JSON must carry the current code hash.
 10. Static pre-audit gates G1-G4 (platform gate of 2026-12-20):
     G1 no vacuous test assertions; G2 manuscript_kr.md top status numbers and SHA tokens
     agree with knowledge/RESEARCH_INDEX.json; G3 figures named in make_figures.py and
     byte-identical in paper/figures; G4 no owner name, personal data or absolute path
     (general formats in public code; owner-specific patterns load only from the local,
     gitignored .thlab_private_patterns.txt when it exists).

Usage: python3 src/check_numbers.py [--json] [--skip-bib-live]
Exit code 0 means zero mismatches.
"""

from __future__ import annotations

import ast
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
from typing import Dict, List

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(ROOT))
sys.path.insert(0, HERE)

import build_tables as bt          # noqa: E402
import experiments as ex           # noqa: E402
import formula_claims as fc        # noqa: E402
import theory as th                # noqa: E402
import verify_bib as vb            # noqa: E402

PAPER = os.path.join(ROOT, "paper")
TABDIR = os.path.join(PAPER, "tables")
PIN_DIR = os.path.join(ROOT, "tests", "pins")
MATH_PIN = os.path.join(PIN_DIR, "math_literals.json")
MACRO_PIN = os.path.join(PIN_DIR, "macro_bindings.json")
MACRO_PREFIX = "Dp"

OPERATORS_BEFORE_DIGIT = {
    "ge", "geq", "le", "leq", "gg", "ll", "ne", "neq", "to", "rightarrow", "leftarrow",
    "Rightarrow", "Leftarrow", "mapsto", "cdot", "cdots", "ldots", "dots", "times", "div",
    "frac", "tfrac", "dfrac", "sqrt", "sim", "simeq", "approx", "equiv", "propto", "pm",
    "mp", "circ", "prime", "ast", "star", "in", "notin", "subset", "cup", "cap", "mid",
    "quad", "qquad", "hspace", "vspace", "mathrm", "text", "left", "right", "big", "Big",
    "bigg", "Bigg", "sum", "prod", "int", "min", "max", "log", "ln", "exp", "sup", "inf",
    "lim", "arg", "det", "dim", "gcd", "sin", "cos", "tan", "delta", "Delta", "alpha",
    "beta", "gamma", "kappa", "lambda", "mu", "nu", "rho", "sigma", "tau", "omega", "Omega",
    "zeta", "eta", "theta", "phi", "psi", "varphi", "varepsilon", "epsilon", "pi", "Pi",
    "downarrow", "ref", "eqref", "label", "cite", "citep", "citet", "begin", "end", "item",
    "par", "section", "subsection", "paragraph", "textbf", "emph", "texttt", "input",
    "includegraphics", "caption", "rule", "tiny", "small", "large", "footnotesize", "Pr",
    "Prob", "E", "logit", "lfloor", "rfloor", "ell", "mathbf", "mathcal", "boldsymbol",
    "hat", "bar", "tilde", "newtheorem", "theoremstyle", "documentclass", "usepackage",
    "title", "author", "date", "maketitle", "bibliographystyle", "bibliography", "appendix",
    "centering", "toprule", "midrule", "bottomrule", "hline", "multicolumn", "smallskip",
    "medskip", "bigskip", "noindent", "vfill", "hfill", "binom", "dbinom", "tbinom",
    "textwidth", "displaystyle", "Lambda", "Phi", "Bin", "phantom", "lefteqn", "cline",
    "array", "tabular", "framebox", "fbox", "colorbox", "boxed", "align", "textstyle",
    "Wzero", "clip",
}


def read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def regenerate() -> List[str]:
    targets = [os.path.join(PAPER, "macros.tex")] + [
        os.path.join(TABDIR, n) for n in sorted(os.listdir(TABDIR)) if n.endswith(".tex")]
    fig_targets = ([os.path.join(ROOT, "figures", n) for n in bt.FIG_NAMES]
                   + [os.path.join(PAPER, "figures", n) for n in bt.FIG_NAMES])
    all_targets = targets + fig_targets

    def blob(p: str):
        return open(p, "rb").read() if os.path.exists(p) else None

    before = {p: blob(p) for p in all_targets}
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            bt.main()
            import make_figures as mf
            mf.main()
    except Exception as exc:                                      # noqa: BLE001
        # A tampered or inconsistent results JSON must end as a clean FAIL finding,
        # not as a Python traceback (independent audit m4).
        return ["regeneration failed: %s: %s" % (type(exc).__name__, exc)]
    return [os.path.relpath(p, ROOT) for p in all_targets if before.get(p) != blob(p)]


def parse_macros(text: str) -> Dict[str, str]:
    return {m.group(1): m.group(2)
            for m in re.finditer(r"\\newcommand\{\\([A-Za-z]+)\}\{([^{}]*)\}", text)}


def check_macro_digit_typos(mac: Dict[str, str]) -> List[str]:
    hits: List[str] = []
    for dirpath, _dns, filenames in os.walk(PAPER):
        for fn in sorted(filenames):
            if not fn.endswith(".tex"):
                continue
            path = os.path.join(dirpath, fn)
            for lineno, line in enumerate(read(path).splitlines(), 1):
                for m in re.finditer(r"\\([A-Za-z]+)([0-9]+)", line):
                    base = m.group(1)
                    if base in mac:
                        hits.append("%s:%d: %s (macro + digit)" % (
                            os.path.relpath(path, ROOT), lineno, m.group(0)))
                    elif base not in OPERATORS_BEFORE_DIGIT:
                        hits.append("%s:%d: %s (unknown control word + digit)" % (
                            os.path.relpath(path, ROOT), lineno, m.group(0)))
    return hits


def pdf_text() -> tuple:
    import pymupdf
    doc = pymupdf.open(os.path.join(PAPER, "main.pdf"))
    txt = "\n".join(page.get_text() for page in doc)
    pages = doc.page_count
    doc.close()
    return txt, pages


def prose_numbers(maintex: str) -> List[str]:
    lines = maintex.splitlines()
    body_start = next((i for i, l in enumerate(lines) if l.startswith("\\begin{document}")), 0)
    hits: List[str] = []
    inside_env = False
    for lineno, line in enumerate(lines, 1):
        if lineno <= body_start:
            continue
        code = line.split("%")[0]
        if re.search(r"\\begin\{(equation|align|gather|eqnarray|table|figure|verbatim)\*?\}",
                     code):
            inside_env = True
        if inside_env:
            if re.search(r"\\end\{(equation|align|gather|eqnarray|table|figure|verbatim)\*?\}",
                         code):
                inside_env = False
            continue
        if "\\[" in code:
            inside_env = True
        if inside_env:
            if "\\]" in code:
                inside_env = False
            continue
        code = re.sub(r"\$[^$]*\$", " ", code)
        code = re.sub(r"\\\((?:[^\\]|\\.)*?\\\)", " ", code)
        code = re.sub(r"\\(ref|eqref|label|cite[pt]?|citealp|citealt|citeauthor|citeyear|input|includegraphics|bibliography\w*)"
                      r"\s*(\[[^\]]*\])?\{[^}]*\}", " ", code)
        code = re.sub(r"\\begin\{[^}]*\}(\s*\[[^\]]*\])?", " ", code)
        code = re.sub(r"\\end\{[^}]*\}", " ", code)
        for m in re.finditer(r"(?<![\w.$\\])\d[\d,]*(?:\.\d+)?", code):
            lit = m.group(0)
            before = code[max(0, m.start() - 1):m.start()]
            after = code[m.end():m.end() + 1]
            if before == "(" and after == ")" and len(lit) == 1:
                continue
            if len(lit) == 1:
                continue
            ctx = code[max(0, m.start() - 40):m.end() + 30].strip()
            hits.append("line %d: %s | ...%s..." % (lineno, lit, ctx))
    return hits


def normalize(s: str) -> str:
    return (s.replace("\u2212", "-").replace("\u2009", "").replace("\u00a0", "")
            .replace("\u2013", "-").replace(" ", "").replace("\n", ""))


# ---------------------------------------------------------------------------
# semantic pin layer (audit m11): math-literal inventory, macro bindings and
# document numbers (README.md / README.ko.md / manuscript_kr.md)
# ---------------------------------------------------------------------------
_MATH_LIT_RE = re.compile(r"(?<![A-Za-z0-9_{.])\d+(?:\.\d+)?(?:[eE][+-]?\d+)?")


def math_literal_inventory(maintex: str) -> Dict[str, int]:
    """Count every numeric literal written in math mode in main.tex (audit m11).

    Numeric values printed in the manuscript must come from macros; a hand-typed
    literal in math mode (e.g. ``\\phi=1.10``) is invisible to the macro claim and PDF
    text gates, so its multiset is pinned in tests/pins/math_literals.json.  Any
    edit to a literal (including replacing it with another macro's value, the
    reconciled-tamper #11 that went undetected in Round 1) changes the inventory.
    """
    lines = maintex.splitlines()
    start = next((i for i, l in enumerate(lines) if l.startswith("\\begin{document}")), 0)
    body = "\n".join(l.split("%")[0] for l in lines[start:])
    body = re.sub(r"\\(ref|eqref|label|cite[pt]?|citealp|citealt|citeauthor|citeyear|"
                  r"input|includegraphics|bibliography\w*)\s*(\[[^\]]*\])?\{[^}]*\}", " ", body)
    body = re.sub(r"\\(begin|end)\{[^}]*\}(\s*\[[^\]]*\])?", " ", body)
    segs = []
    for m in re.finditer(r"\\begin\{(equation|align|gather|eqnarray)\*?\}(.*?)"
                         r"\\end\{\1\*?\}", body, re.S):
        segs.append(m.group(2))
    rest = re.sub(r"\\begin\{(equation|align|gather|eqnarray)\*?\}.*?"
                  r"\\end\{\1\*?\}", " ", body, flags=re.S)
    for m in re.finditer(r"\\\[(.*?)\\\]", rest, re.S):
        segs.append(m.group(1))
    rest = re.sub(r"\\\[.*?\\\]", " ", rest, flags=re.S)
    for m in re.finditer(r"(?<!\\)\$(.*?)(?<!\\)\$", rest, re.S):
        segs.append(m.group(1))
    inv: Dict[str, int] = {}
    for seg in segs:
        seg = re.sub(r"\\text\{[^{}]*\}", " ", seg)
        seg = re.sub(r"\\(mathrm|texttt|mathbf|mathcal)\{[^{}]*\}",
                     lambda mm: re.sub(r"\d+", "", mm.group(0)), seg)
        for m in _MATH_LIT_RE.finditer(seg):
            inv[m.group(0)] = inv.get(m.group(0), 0) + 1
    return inv


def check_math_literals(maintex: str) -> List[str]:
    if not os.path.isfile(MATH_PIN):
        return ["math literal pin missing: %s" % os.path.relpath(MATH_PIN, ROOT)]
    pin = json.loads(read(MATH_PIN))
    inv = math_literal_inventory(maintex)
    out: List[str] = []
    for lit in sorted(set(pin) | set(inv)):
        if pin.get(lit, 0) != inv.get(lit, 0):
            out.append("math literal %r: main.tex has %d, pin has %d"
                       % (lit, inv.get(lit, 0), pin.get(lit, 0)))
    return out


def _pin_value(res: Dict, verif: Dict, bib: Dict, derived: Dict, e: Dict):
    src = e["source"]
    if src == "cond":
        v = res["conditions"][e["cond"]]["theory"][e["field"]]
        if "index" in e:
            v = v[e["index"]]
        return v
    if src == "derived":
        return derived[e["key"]]
    if src == "param":
        nm = e["name"]
        if "." in nm:
            base, idx = nm.split(".")
            return getattr(th.P, base)[int(idx)]
        return getattr(th.P, nm)
    if src == "verif":
        key = e["name"]
        if key == "n_checks":
            return verif["n_checks"]
        if key == "n_groups":
            return len(verif["groups"])
        if key == "n_fail":
            return verif["n_fail"]
        if key == "worst_residual":
            return verif["worst_residual"]
        return verif["groups"][key]["checks"]
    if src == "bib":
        return bib[e["name"]]
    raise ValueError("unknown pin source %r" % src)


def check_macro_bindings(res: Dict, verif: Dict, bib: Dict, mac: Dict[str, str],
                         claims: List) -> List[str]:
    """Every macro is bound to its pinned source (condition field or derived value).

    The pin was captured from the audited release, independent of build_tables.py's own
    claim specs, so re-wiring a macro (e.g. ClTauStar -> TauOpt) or changing a derived
    denominator (e.g. RedEq /R_eq -> /H_tot) fails here (audit m11 layers 13r/14r).
    """
    if not os.path.isfile(MACRO_PIN):
        return ["macro binding pin missing: %s" % os.path.relpath(MACRO_PIN, ROOT)]
    pin = json.loads(read(MACRO_PIN))
    out: List[str] = []
    derived = bt.derived(res, verif, bib)
    for name in sorted(set(pin) | set(mac)):
        if name not in pin:
            out.append("macro %s has no pinned binding" % name)
            continue
        if name not in mac:
            out.append("pinned macro %s missing from macros.tex" % name)
            continue
        e = pin[name]
        try:
            want = bt.fmt_val(_pin_value(res, verif, bib, derived, e), e["fmt"])
        except Exception as exc:                                  # noqa: BLE001
            out.append("macro %s pinned binding failed: %r (%s)" % (name, e, exc))
            continue
        if mac[name] != want:
            out.append("macro %s = %s but its pinned source %s gives %s"
                       % (name, mac[name], json.dumps(e, sort_keys=True), want))
    return out


def _doc_number_pool(res: Dict, verif: Dict, bib: Dict, mac: Dict[str, str],
                     pages: int) -> set:
    derived = bt.derived(res, verif, bib)
    pool = set()

    def addnum(v, pct=False):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return
        pool.add(str(v))
        for f in ("%.0e", "%.1e", "%.2e", "%.0f", "%.1f", "%.2f", "%.3f", "%.4f",
                  "%.5f", "%.6f"):
            try:
                pool.add(f % v)
            except (TypeError, ValueError):
                pass
        try:
            pool.add("{:,}".format(int(v)))
            pool.add(str(int(v)))
        except (TypeError, ValueError, OverflowError):
            pass
        if pct:
            for f in ("%.1f%%", "%.2f%%", "%.3f%%"):
                try:
                    pool.add(f % (100.0 * v))
                except (TypeError, ValueError):
                    pass

    def walk(o, depth=0):
        if depth > 8:
            return
        if isinstance(o, dict):
            for x in o.values():
                walk(x, depth + 1)
        elif isinstance(o, list):
            for x in o:
                walk(x, depth + 1)
        elif isinstance(o, (int, float)) and not isinstance(o, bool):
            addnum(o)
        elif isinstance(o, str):
            for m in re.finditer(r"-?\d+(?:\.\d+)?", o):
                pool.add(m.group(0))

    walk(res)
    walk(verif)
    walk(bib)
    # percentages are allowed only for headline derived values (not for the thousands of
    # raw per-seed numbers, where a rounded value could accidentally equal an edited token)
    for v in derived.values():
        addnum(v, pct=True)
        if isinstance(v, str):
            for m in re.finditer(r"-?\d+(?:\.\d+)?", v):
                pool.add(m.group(0))
        if isinstance(v, (list, tuple)):
            for x in v:
                if isinstance(x, (int, float)) and not isinstance(x, bool):
                    addnum(x)
                elif isinstance(x, str):
                    for m in re.finditer(r"-?\d+(?:\.\d+)?", x):
                        pool.add(m.group(0))
    for v in mac.values():
        pool.add(v)
    # derived counts and the P4 class-5 entry boundary (bisection, test-pinned)
    addnum(len(mac))
    addnum(verif.get("n_identities", 0))
    addnum(verif.get("n_independent", 0))
    addnum(len(verif["groups"]))
    addnum(pages)
    pool.update({"2026", "000", "10"})   # year; thousands-group remainder; two-digit table count
    return pool


def _scan_doc_numbers(text: str, pool: set) -> List[str]:
    t = re.sub(r"```.*?```", " ", text, flags=re.S)
    t = re.sub(r"`[^`]*`", " ", t)
    t = re.sub(r"\d{4}-\d{2}-\d{2}", " ", t)
    t = t.replace("\\%", "%")
    hits: List[str] = []
    for lineno, line in enumerate(t.splitlines(), 1):
        for m in re.finditer(r"(?<![A-Za-z0-9_.{])(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?%?)", line):
            tok = m.group(1)
            if tok in pool:
                continue
            ctx = line.strip()[:100]
            hits.append("line %d: %s | %s" % (lineno, tok, ctx))
    return hits


def _ws(s: str) -> str:
    return re.sub(r"\s+", " ", s)


# Sentence-level pins on the printed manuscript (audit C01, C09, C15, C16, C28):
# each literal contains a named macro or a condition word, so re-wiring a macro in the
# abstract or a P1 example sentence, or flipping an inequality or an "if and only if",
# makes the literal disappear even after a full PDF/ZIP rebuild.
SENTENCE_MACRO_PINS = (
    ("abstract optimum", r"the interior optimum $\varepsilon^{\star}=\DpEpsStar$ and funds $n^{\star}=\DpNStar$"),
    ("abstract minority", r"the error-optimal split gives the minority $\varepsilon_V^{\star}=\DpEpsVStar$"),
    ("abstract ceiling", r"breaches the ceiling $R^{\star}=\DpRStar$ as soon as the total budget exceeds $\varepsilon_{\rm tot}^{\rm crit}=\DpEpsTotCrit$"),
    ("abstract population", r"the population-level bound stays safe up to $\varepsilon_{\rm pop}^{\rm safe}=\DpEpsSafePop$"),
    ("abstract dmax", r"$\delta<\delta_{\max}=\DpDMax$"),
    ("abstract dsw", r"the boundary relaxes to $\delta_{\rm sw}=\DpDSw$"),
    ("abstract qstar", r"the optimal audit effort is $q^{\star}=\DpQStar$"),
    ("abstract hcol", r"the effort-cost collapse at $h_{\rm col}=\DpHCol$"),
    ("p1 example wiring", r"$u=5$ gives $\varepsilon^{\star}=\DpPoneUFiveEpsStar$ and $n^{\star}=\DpPoneUFiveNStar$"),
    ("p2 if and only if", r"breaches its membership ceiling under the error-optimal split if and only if"),
    ("p2 floor feasible", r"the floor is feasible. The adaptive split therefore hits the ceiling"),
    ("p1 cap binds", r"the cap binds if and only if $\varepsilon_{\rm tot}<\varepsilon^{\star}$"),
    ("p2 floor iff", r"the floor is feasible if and only if $\varepsilon_g^{\rm floor}\le\varepsilon_g^{\rm safe}$ for both groups"),
    ("p4 uncapped caveat", r"both ignore the per-class ceilings (they are uncapped and may be infeasible when a ceiling binds)"),
)


def check_sentence_macro_pins(maintex: str) -> List[str]:
    """Each pinned sentence must occur exactly once (audit C01/C09/C15/C16/C28)."""
    flat = _ws(maintex)
    out: List[str] = []
    for label, literal in SENTENCE_MACRO_PINS:
        lit = _ws(literal)
        n = flat.count(lit)
        if n != 1:
            out.append("sentence pin %s: expected exactly 1 occurrence, found %d (%s)"
                       % (label, n, literal[:90]))
    return out


def labeled_document_phrases(derived: Dict) -> Dict[str, list]:
    """Paired label=value phrases for the summary documents (audit C05, C17).

    The token scan proves a value exists somewhere in the document; these phrases
    prove the label and its value travel together, so swapping delta_max and delta_sw
    (or reversing a Korean direction word) fails.
    """
    en = [
        ("README P1 row", "$n_{\\max}=%d$ (per-query composition %d), $\\varepsilon^{\\star}=%.4f$, $n^{\\star}=%d$"
         % (derived["NMax"], derived["NSimple"], derived["EpsStar"], derived["NStar"])),
        ("README P2 row", "$\\varepsilon_V^{\\star}=%.4f$, $\\varepsilon_V^{\\rm safe}=%.4f$, $\\varepsilon_{\\rm tot}^{\\rm crit}=%.4f$, $N_V^{\\rm crit}=%.1f$"
         % (derived["EpsVStar"], derived["EpsSafeV"], derived["EpsTotCrit"], derived["NVCrit"])),
        ("README P3 row", "$r_{01}=%.4f$, $r_{12}=%.4f$, $r_{23}=%.4f$, $C_{\\rm pop}=%.4f$"
         % (derived["ROne"], derived["RTwo"], derived["RThree"], derived["PopCost"])),
        ("README P4 row", "$\\mu=%.2f$, $R_{\\rm wf}=%.2f$, $R_{\\rm eq}=%.2f$, reduction $%.4f$"
         % (derived["Mu"], derived["Residual"], derived["REq"], derived["RedEq"])),
        ("README P5 row", "$\\delta_{\\max}=%.4f$, $\\delta_{\\rm sw}=%.4f$, $q^{\\star}=%.4f$, $h_{\\rm col}=%.4f$"
         % (derived["DMax"], derived["DSw"], derived["QStar"], derived["HCol"])),
        ("README P4 uncapped note",
         "they ignore the per-class ceilings and exceed at least one ceiling in %d of %d "
         "(proportional) and %d of %d (risk-first) conditions; in %d conditions"
         % (derived["NCapViolProp"], derived["NcondP4"], derived["NCapViolPrio"],
            derived["NcondP4"], derived["NPropBeats"])),
    ]
    ko = [
        ("README.ko P1 row", "$n_{\\max}=%d$(질의별 합성 %d), $\\varepsilon^{\\star}=%.4f$, $n^{\\star}=%d$"
         % (derived["NMax"], derived["NSimple"], derived["EpsStar"], derived["NStar"])),
        ("README.ko P2 row", "$\\varepsilon_V^{\\star}=%.4f$, $\\varepsilon_V^{\\rm safe}=%.4f$, $\\varepsilon_{\\rm tot}^{\\rm crit}=%.4f$, $N_V^{\\rm crit}=%.1f$"
         % (derived["EpsVStar"], derived["EpsSafeV"], derived["EpsTotCrit"], derived["NVCrit"])),
        ("README.ko P3 row", "$r_{01}=%.4f$, $r_{12}=%.4f$, $r_{23}=%.4f$, $C_{\\rm pop}=%.4f$"
         % (derived["ROne"], derived["RTwo"], derived["RThree"], derived["PopCost"])),
        ("README.ko P4 row", "$\\mu=%.2f$, $R_{\\rm wf}=%.2f$, $R_{\\rm eq}=%.2f$, 감소 %.4f"
         % (derived["Mu"], derived["Residual"], derived["REq"], derived["RedEq"])),
        ("README.ko P5 row", "$\\delta_{\\max}=%.4f$, $\\delta_{\\rm sw}=%.4f$, $q^{\\star}=%.4f$, $h_{\\rm col}=%.4f$"
         % (derived["DMax"], derived["DSw"], derived["QStar"], derived["HCol"])),
        ("README.ko P4 uncapped note",
         "상한을 무시하는 상한 없는 참조 규칙이다. %d개 조건 중 비례 규칙은 %d개, "
         "위험우선 규칙은 %d개에서 상한을 넘고, %d개 조건에서는"
         % (derived["NcondP4"], derived["NCapViolProp"], derived["NCapViolPrio"],
            derived["NPropBeats"])),
    ]
    kr = [
        ("KR headline list",
         "예산이 감당하는 질의 수 %d개(질의별 합성으로는 %d개), 효용–위험 최적 예산 %.4f(질의 %d개), "
         "소수 집단 오류최적 예산 %.4f, 소수 집단 위험 상한 %.4f, 소수 집단이 먼저 뚫리는 임계 총예산 %.4f, "
         "사다리 기준 인구비용 %.4f, 물 채우기 수위 %.2f, 균등배분 대비 잔여위험 감소 %.4f, "
         "감사 중단 경계 %.4f, 빈도 최적 경계 %.4f, 노력비용 붕괴 경계 %.4f"
         % (derived["NMax"], derived["NSimple"], derived["EpsStar"], derived["NStar"],
            derived["EpsVStar"], derived["EpsSafeV"], derived["EpsTotCrit"], derived["PopCost"],
            derived["Mu"], derived["RedEq"], derived["DMax"], derived["DSw"], derived["HCol"])),
        ("KR marginal optimum", "한계 이득과 한계 위험이 같아지는 지점(%.4f)" % derived["EpsStar"]),
        ("KR relative reduction", "상대적으로 %.2f%%(%.4f)만큼" % (100.0 * derived["RedEq"], derived["RedEq"])),
        ("KR audit threshold direction", "감사 잡음이 %.4f보다 작을 때만 멈추는 결정이 이득이고" % derived["DMax"]),
        ("KR frequency spread direction", "그 문턱이 %.4f까지 넓어집니다" % derived["DSw"]),
        ("KR overconfidence directions", "해가 되는 감사를 하거나 이득이 되는 감사를 거절하는 구간"),
        ("KR P4 uncapped note",
         "상한을 무시하는 상한 없는 참조 규칙이다. %d개 조건 중 비례 규칙은 %d개, "
         "위험우선 규칙은 %d개에서 상한을 넘고, %d개 조건에서는"
         % (derived["NcondP4"], derived["NCapViolProp"], derived["NCapViolPrio"],
            derived["NPropBeats"])),
    ]
    return {"README.md": en, "README.ko.md": ko, "manuscript_kr.md": kr}


def check_documents(res: Dict, verif: Dict, bib: Dict, mac: Dict[str, str],
                    pages: int, texts: Dict[str, str] | None = None) -> List[str]:
    """README.md / README.ko.md / manuscript_kr.md numbers (audit m11 layers 31r/32r).

    1. Every numeric token in the three documents must equal some value formatted
       from the results, verification or bibliography records (or a macro value).
    2. A small set of key tokens (computed here from the same records) must occur in
       the documents, so deleting or relabelling a headline number fails too.
    `texts` overrides the files on disk by document name (used by the negative-control
    tests).
    """
    pool = _doc_number_pool(res, verif, bib, mac, pages)
    derived = bt.derived(res, verif, bib)
    out: List[str] = []
    docs = ("README.md", "README.ko.md", "manuscript_kr.md")
    for name in docs:
        if texts is not None:
            if name not in texts:
                continue
            txt = texts[name]
        else:
            path = os.path.join(ROOT, name)
            if not os.path.isfile(path):
                continue
            txt = read(path)
        for hit in _scan_doc_numbers(txt, pool):
            out.append("%s: number not in results/macros pool — %s" % (name, hit))
    key_tokens = {
        "README.md": ["%.4f" % derived["NMax"] if False else str(derived["NMax"]),
                      "%.4f" % derived["EpsStar"], str(derived["NStar"]),
                      "%.4f" % derived["EpsVStar"], "%.4f" % derived["EpsTotCrit"],
                      "%.4f" % derived["EpsSafeV"], "%.4f" % derived["PopCost"],
                      "%.2f" % derived["Mu"], "%.4f" % derived["RedEq"],
                      "%.4f" % derived["DMax"], "%.4f" % derived["DSw"],
                      "%.4f" % derived["HCol"], str(len(mac)),
                      str(verif["n_checks"])],
        "README.ko.md": [str(derived["NMax"]), "%.4f" % derived["EpsStar"],
                         str(derived["NStar"]), "%.4f" % derived["EpsVStar"],
                         "%.4f" % derived["EpsTotCrit"], "%.4f" % derived["EpsSafeV"],
                         "%.4f" % derived["PopCost"], "%.2f" % derived["Mu"],
                         "%.4f" % derived["RedEq"], "%.4f" % derived["DMax"],
                         "%.4f" % derived["DSw"], "%.4f" % derived["HCol"],
                         str(len(mac)), str(verif["n_checks"])],
        "manuscript_kr.md": [str(derived["NMax"]), "%.4f" % derived["EpsStar"],
                             str(derived["NStar"]), "%.4f" % derived["EpsVStar"],
                             "%.4f" % derived["EpsTotCrit"], "%.4f" % derived["EpsSafeV"],
                             "%.4f" % derived["PopCost"], "%.2f" % derived["Mu"],
                             "%.4f" % derived["RedEq"], "%.4f" % derived["DMax"],
                             "%.4f" % derived["DSw"], "%.4f" % derived["HCol"],
                             str(len(mac)), str(verif["n_checks"]),
                             str(verif.get("n_identities", 0)),
                             str(verif.get("n_independent", 0))],
    }
    for name, toks in key_tokens.items():
        if texts is not None:
            if name not in texts:
                continue
            txt = texts[name]
        else:
            path = os.path.join(ROOT, name)
            if not os.path.isfile(path):
                continue
            txt = read(path)
        txt = txt.replace("\\%", "%")
        for tok in toks:
            if tok not in txt:
                out.append("%s: key token %s missing from the document" % (name, tok))
    phrases = labeled_document_phrases(derived)
    for name, items in phrases.items():
        if texts is not None:
            if name not in texts:
                continue
            txt = texts[name]
        else:
            path = os.path.join(ROOT, name)
            if not os.path.isfile(path):
                continue
            txt = read(path)
        flat = _ws(txt).replace("\\%", "%")
        for label, literal in items:
            if _ws(literal) not in flat:
                out.append("%s: labeled phrase missing (%s): %s" % (name, label, literal[:90]))
    return out


def bib_gate(live: bool) -> Dict[str, object]:
    out: Dict[str, object] = {"problems": [], "live_check": "skipped"}
    rec_path = bt.BIBV
    if not os.path.exists(rec_path):
        out["problems"] = ["results/bib_verification.json missing — run src/verify_bib.py"]
        return out
    if live:
        pr = subprocess.run([sys.executable, os.path.join(ROOT, "src", "verify_bib.py")],
                            capture_output=True, text=True, timeout=1500)
        out["live_check"] = "exit %d" % pr.returncode
        if pr.returncode != 0:
            tail = (pr.stdout or "")[-400:] + (pr.stderr or "")[-400:]
            out["problems"].append("src/verify_bib.py re-run did not pass: " + tail.strip())
    rec = json.loads(read(rec_path))
    problems: List[str] = list(out["problems"])

    def sha(p):
        return hashlib.sha256(open(p, "rb").read()).hexdigest()

    inputs = rec.get("inputs") or {}
    for key, path in (("refs_bib_sha256", vb.BIB), ("main_tex_sha256", vb.MAINTEX)):
        if inputs.get(key) != sha(path):
            problems.append("bibliography record is stale: %s does not match %s" %
                            (key, os.path.basename(path)))
    cited = sorted(vb.cited_keys())
    bib = vb.parse_bib(vb.BIB)
    if rec.get("verdict") != "PASS":
        problems.append("bibliography record verdict is %r" % rec.get("verdict"))
    if rec.get("n_entries") != len(bib):
        problems.append("record has %r entries, refs.bib has %d" % (rec.get("n_entries"), len(bib)))
    if rec.get("n_cited") != len(cited):
        problems.append("record reports %r cited keys, main.tex cites %d" %
                        (rec.get("n_cited"), len(cited)))
    if rec.get("uncited_entries"):
        problems.append("entries never cited: " + ", ".join(rec["uncited_entries"]))
    if sorted(rec.get("cited_keys") or []) != cited:
        problems.append("record's cited-key list differs from the current main.tex")
    out["problems"] = problems
    out["n_entries"] = rec.get("n_entries")
    out["n_cited"] = rec.get("n_cited")
    out["verdict"] = rec.get("verdict")
    return out


# ---------------------------------------------------------------------------
# static pre-audit gates G1-G4 (2026-12-20)
# ---------------------------------------------------------------------------
SKIP_DIRS = {"__pycache__", ".pytest_cache", ".git"}
SKIP_SUFFIX = {".pdf", ".png", ".zip", ".pyc", ".aux", ".log"}

STATUS_METRIC_RE = re.compile(
    r"(\d[\d,]*(?:\.\d+)?)\s*(?:개\s*)?(검사|조건|시드|통과|매크로|게이트|묶음|그룹|참고문헌|테스트|주장|parts|회|/\d+)"
)
HEX_TOKEN_RE = re.compile(r"\b[0-9a-f]{6,64}\b")

# Public, non-identifying formats only (path shapes, mail domains, phone formats).
# Owner-specific literals (name, phone digits, birth date, mail local part) are never
# hardcoded here; they live in the gitignored .thlab_private_patterns.txt file and are
# read only when it exists locally (see TH-Lab LESSONS_LEARNED L-129).
GENERAL_PRIVACY_PATTERNS = [
    ("absolute local path", re.compile(r"[/]workspace(?:/|\b)|[/]Users/|[/]home/|C:.{0,2}Users")),
    ("personal email", re.compile(r"@(?:gmail|naver)[.]com", re.IGNORECASE)),
    ("Korean phone number", re.compile(r"010-\d{4}-\d{4}")),
]
PRIVATE_PATTERNS_FILE = ".thlab_private_patterns.txt"


def load_private_patterns(*search_dirs) -> list:
    """Load <label><TAB><regex> lines from the local, gitignored pattern file, if present."""
    env = os.environ.get("THLAB_PRIVATE_PATTERNS")
    candidates = [env] if env else [os.path.join(d, PRIVATE_PATTERNS_FILE) for d in search_dirs]
    out = []
    seen = set()
    for path in candidates:
        if not path or not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as fh:
            for lineno, line in enumerate(fh.read().splitlines(), 1):
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                parts = line.split("\t", 1)
                if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
                    raise ValueError("%s:%d: expected <label><TAB><regex>" % (path, lineno))
                label, rx = parts[0].strip(), parts[1].strip()
                try:
                    compiled = re.compile(rx)
                except re.error as exc:
                    raise ValueError("%s:%d: invalid regex (%s)" % (path, lineno, exc)) from exc
                if (label, rx) not in seen:
                    seen.add((label, rx))
                    out.append((label, compiled))
    return out


def privacy_patterns() -> list:
    return list(GENERAL_PRIVACY_PATTERNS) + load_private_patterns(
        ROOT, REPO, os.path.dirname(REPO))


def _truthy(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and bool(node.value)



def _is_zero_compare(node, op_type) -> bool:
    return (isinstance(node, ast.Compare) and len(node.ops) == 1
            and isinstance(node.ops[0], op_type)
            and isinstance(node.comparators[0], ast.Constant)
            and isinstance(node.comparators[0].value, (int, float))
            and not isinstance(node.comparators[0].value, bool)
            and node.comparators[0].value == 0)


def _is_tautological_placeholder(node) -> bool:
    """True for `f(...) > 0 or f(...) < 0` (audit m-11): it fails only at zero/NaN."""
    if not (isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or)
            and len(node.values) == 2):
        return False
    a, b = node.values
    same = isinstance(a, ast.Compare) and isinstance(b, ast.Compare) \
        and ast.dump(a.left) == ast.dump(b.left)
    if not same:
        return False
    return ((_is_zero_compare(a, ast.Gt) and _is_zero_compare(b, ast.Lt))
            or (_is_zero_compare(a, ast.Lt) and _is_zero_compare(b, ast.Gt)))


def _vacuous_expr_reason(t) -> str | None:
    """Why an expression is a vacuous check condition (None when it is a real check)."""
    if _truthy(t):
        return "truthy constant"
    if isinstance(t, ast.BoolOp) and isinstance(t.op, ast.Or) and any(_truthy(v) for v in t.values):
        return "`... or <truthy constant>`"
    if isinstance(t, ast.IfExp) and (_truthy(t.body) or _truthy(t.orelse)):
        return "`... if <cond> else True` placeholder branch"
    return None


def check_vacuous_tests() -> list:
    """G1: vacuous assertions in tests/*.py AND placeholder checks in verifier scripts.

    Audit m-11: the old scan covered only tests/*.py, so a `g.check(True or ...)` or a
    `g.check(..., cond if interior else True)` in src/verify_theory.py passed every gate.
    """
    hits = []
    targets = []
    tdir = os.path.join(ROOT, "tests")
    if os.path.isdir(tdir):
        for fn in sorted(os.listdir(tdir)):
            if fn.startswith("test_") and fn.endswith(".py"):
                targets.append(os.path.join(tdir, fn))
    sdir = os.path.join(ROOT, "src")
    if os.path.isdir(sdir):
        for fn in sorted(os.listdir(sdir)):
            if fn.endswith(".py"):
                targets.append(os.path.join(sdir, fn))
    for path in targets:
        rel = os.path.relpath(path, ROOT)
        text = read(path)
        try:
            tree = ast.parse(text, filename=rel)
        except SyntaxError as exc:
            hits.append("%s:%s: syntax error (%s)" % (rel, exc.lineno, exc.msg))
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Assert):
                why = _vacuous_expr_reason(node.test)
                if why:
                    hits.append("%s:%d: vacuous assertion (%s)" % (rel, node.lineno, why))
            elif isinstance(node, ast.Call):
                fname = ""
                if isinstance(node.func, ast.Attribute):
                    fname = node.func.attr
                elif isinstance(node.func, ast.Name):
                    fname = node.func.id
                if fname in ("assertTrue", "assert_", "check") and node.args:
                    why = _vacuous_expr_reason(node.args[0])
                    if why:
                        hits.append("%s:%d: vacuous %s call (%s)" % (rel, node.lineno, fname, why))
                # a check call for the verifier must carry at least a message argument
                if fname == "check" and isinstance(node.func, ast.Attribute) \
                        and rel.startswith(os.path.join("src", "")) and len(node.args) < 2:
                    hits.append("%s:%d: g.check without a message" % (rel, node.lineno))
        for node in ast.walk(tree):
            if isinstance(node, ast.BoolOp) and _is_tautological_placeholder(node):
                hits.append("%s:%d: tautological placeholder comparison (x > 0 or x < 0)"
                            % (rel, node.lineno))
    return hits


def check_manuscript_vs_index() -> list:
    errors = []
    mpath = os.path.join(ROOT, "manuscript_kr.md")
    ipath = os.path.join(REPO, "knowledge", "RESEARCH_INDEX.json")
    if not os.path.isfile(mpath):
        return errors
    if not os.path.isfile(ipath):
        return ["knowledge/RESEARCH_INDEX.json not found — cannot cross-check the manuscript status"]
    data = json.loads(read(ipath))
    rel_folder = os.path.relpath(ROOT, REPO).replace(os.sep, "/").rstrip("/")
    entry = None
    for st in data.get("studies", []):
        f = str(st.get("folder", "")).rstrip("/")
        if f == rel_folder or f.startswith(rel_folder + "/") or rel_folder.startswith(f + "/"):
            entry = st
            break
    if entry is None:
        return ["RESEARCH_INDEX.json has no entry for folder %s (add it before release)" % rel_folder]
    top_lines = []
    for line in read(mpath).splitlines():
        if line.startswith("## "):
            break
        top_lines.append(line)
    top = "\n".join(top_lines)
    flat = json.dumps(entry, ensure_ascii=False).lower()
    sid = entry.get("id", "?")
    flat_nc = flat.replace(",", "")
    for tok in HEX_TOKEN_RE.findall(top):
        if any(ch.isdigit() for ch in tok) and tok.lower() not in flat:
            errors.append("manuscript_kr.md: status SHA token '%s' not in RESEARCH_INDEX[%s]" % (tok, sid))
    for m in re.finditer(r"([0-9a-f]{4,})…([0-9a-f]{4,})", top):
        if m.group(1).lower() not in flat or m.group(2).lower() not in flat:
            errors.append("manuscript_kr.md: status SHA ellipsis '%s' not in RESEARCH_INDEX[%s]" % (m.group(0), sid))
    for num, unit in STATUS_METRIC_RE.findall(top):
        n = num.replace(",", "")
        if re.search(r"(?<![\d.])" + re.escape(n) + r"(?![\d.])", flat_nc) is None:
            errors.append("manuscript_kr.md: status metric '%s %s' not in RESEARCH_INDEX[%s]" % (num, unit, sid))
    return errors


def check_figures() -> list:
    errors = []
    fig_dir = os.path.join(ROOT, "figures")
    if not os.path.isdir(fig_dir):
        return errors
    pngs = sorted(f for f in os.listdir(fig_dir) if f.endswith(".png"))
    if not pngs:
        return errors
    names_fig = set(pngs)
    for name in pngs:
        if open(os.path.join(fig_dir, name), "rb").read(8) != b"\x89PNG\r\n\x1a\n":
            errors.append("figures/%s: not a PNG file" % name)
    mf = os.path.join(ROOT, "src", "make_figures.py")
    if not os.path.isfile(mf):
        errors.append("figures/*.png exist but make_figures.py is missing (not regenerable)")
    else:
        mf_text = read(mf)
        for name in pngs:
            if name not in mf_text and name[:-4] not in mf_text:
                errors.append("figures/%s: not named in make_figures.py (stale or manual figure)" % name)
        for name in sorted(set(re.findall(r"[A-Za-z0-9_\-]+\.png", mf_text))):
            if name not in names_fig:
                errors.append("make_figures.py writes '%s' but figures/%s is missing" % (name, name))
    lat = os.path.join(PAPER, "figures")
    if os.path.isdir(lat):
        lat_pngs = sorted(f for f in os.listdir(lat) if f.endswith(".png"))
        names_lat = set(lat_pngs)
        for name in sorted(names_fig - names_lat):
            errors.append("figures/%s has no copy in paper/figures/%s" % (name, name))
        for name in sorted(names_lat - names_fig):
            errors.append("paper/figures/%s has no source in figures/%s" % (name, name))
        for name in sorted(names_fig & names_lat):
            a = hashlib.sha256(open(os.path.join(fig_dir, name), "rb").read()).hexdigest()
            b = hashlib.sha256(open(os.path.join(lat, name), "rb").read()).hexdigest()
            if a != b:
                errors.append("figures/%s differs byte-wise from paper/figures/%s" % (name, name))
    return errors


def check_privacy() -> list:
    hits = []
    patterns = privacy_patterns()
    for dp, dns, fns in os.walk(ROOT):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for fn in sorted(fns):
            if fn == PRIVATE_PATTERNS_FILE:
                continue
            path = os.path.join(dp, fn)
            if os.path.splitext(fn)[1].lower() in SKIP_SUFFIX:
                continue
            try:
                data = open(path, "rb").read()
                if b"\x00" in data[:4096]:
                    continue
                text = data.decode("utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            rel = os.path.relpath(path, ROOT)
            for name, rx in patterns:
                m = rx.search(text)
                if m:
                    line_no = text.count("\n", 0, m.start()) + 1
                    hits.append("%s:%d: %s" % (rel, line_no, name))
    return hits


def static_pregate() -> Dict[str, list]:
    return {
        "G1_vacuous_tests": check_vacuous_tests(),
        "G2_manuscript_vs_index": check_manuscript_vs_index(),
        "G3_figures": check_figures(),
        "G4_privacy_paths": check_privacy(),
    }


def check_zip() -> list:
    """Read-only gate (L-140): reopen the package ZIP and compare every entry byte-wise."""
    import zipfile
    try:
        import build_package as bp
    except Exception as exc:                                      # noqa: BLE001
        return ["build_package.py unavailable: %r" % exc]
    zpath = os.path.join(ROOT, bp.ZIP_PATH.name)
    if not os.path.isfile(zpath):
        return ["package zip missing: %s" % os.path.basename(zpath)]
    issues: list = []
    try:
        with zipfile.ZipFile(zpath) as z:
            if z.testzip() is not None:
                issues.append("zip corrupt")
            names = z.namelist()
            if names != sorted(names):
                issues.append("zip entries not sorted")
            prefix = bp.PREFIX + "/"
            mapped = {}
            for n in names:
                if not n.startswith(prefix):
                    issues.append("zip entry outside prefix: %s" % n)
                    continue
                if "__pycache__" in n or ".pytest_cache" in n:
                    issues.append("cache entry in zip: %s" % n)
                mapped[n[len(prefix):]] = n
            expected = {p.relative_to(bp.ROOT).as_posix(): p for p in bp.collect()}
            for rel in sorted(expected):
                if rel not in mapped:
                    issues.append("missing from zip: %s" % rel)
                    continue
                if z.read(mapped[rel]) != expected[rel].read_bytes():
                    issues.append("zip entry differs byte-wise: %s" % rel)
            for rel in sorted(set(mapped) - set(expected)):
                issues.append("unexpected zip entry: %s" % rel)
    except Exception as exc:                                      # noqa: BLE001
        issues.append("zip unreadable: %s: %s" % (type(exc).__name__, exc))
    return issues


def main() -> int:
    as_json = "--json" in sys.argv
    try:
        res = json.loads(read(bt.RESULTS))
    except Exception as exc:                                      # noqa: BLE001
        msg = "results/dp_results.json unreadable: %s: %s" % (type(exc).__name__, exc)
        if as_json:
            print(json.dumps({"verdict": "FAIL", "error": msg}, indent=1))
        else:
            print("[results] %s" % msg)
            print("VERDICT: FAIL")
        return 1
    report: Dict[str, object] = {}
    report["bibliography"] = bib_gate(live="--skip-bib-live" not in sys.argv)
    report["part_provenance"] = ex.provenance_problems()
    if res["meta"].get("code_sha256") != ex.code_sha256():
        report["part_provenance"].append(
            "results/dp_results.json was merged by different code (re-run --force and --merge)")
    # Static pre-gates must inspect the files on disk BEFORE regenerate() rewrites them
    # in place; otherwise a tampered figure or table is restored first and G3 reports
    # nothing (independent audit m6).
    preg = static_pregate()
    report["static_pregate"] = preg
    report["static_pregate_findings"] = sum(len(v) for v in preg.values())
    zip_before = check_zip()
    report["regenerated_mismatches"] = regenerate()
    report["zip_identity"] = sorted(set(zip_before) | set(check_zip()))

    mac = parse_macros(read(os.path.join(PAPER, "macros.tex")))
    claims = json.loads(read(bt.CLAIMS))
    verif = json.loads(read(bt.VERIF))
    bib = json.loads(read(bt.BIBV)) if os.path.exists(bt.BIBV) else {}
    unresolved, value_mismatch = [], []
    for name, spec, fmt in claims:
        if name not in mac:
            unresolved.append("%s (missing from macros.tex)" % name)
            continue
        try:
            v = bt.resolve_key(res, verif, bib, spec)
        except Exception as e:                                  # noqa: BLE001
            unresolved.append("%s -> %s (%r)" % (name, spec, e))
            continue
        want = bt.fmt_val(v, fmt)
        if mac[name] != want:
            value_mismatch.append("%s: macro %s vs json %s (%s)" % (name, mac[name], want, spec))
    extra = sorted(set(mac) - {c[0] for c in claims})
    report["macro_count"] = len(mac)
    report["claim_count"] = len(claims)
    report["unclaimed_macros"] = extra
    report["unresolved_claims"] = unresolved
    report["value_mismatches"] = value_mismatch
    report["non_alpha_macro_names"] = sorted(k for k in mac if not k.isalpha())

    maintex = read(os.path.join(PAPER, "main.tex"))
    alltex = bt.tex_sources()
    used = set(re.findall(r"\\([A-Za-z]+)", alltex))
    report["unused_macros"] = sorted(k for k in mac if k not in used)
    report["undefined_macro_uses"] = sorted(
        k for k in used if k.startswith(MACRO_PREFIX) and k not in mac)
    # generated tables and figures must be exactly the ones the manuscript inputs (L-115)
    gen_tabs = sorted(n[:-4] for n in os.listdir(TABDIR) if n.endswith(".tex"))
    inc_tabs = sorted(set(re.findall(r"\\input\{tables/([A-Za-z0-9_]+)\}",
                                    "\n".join(l.split("%")[0] for l in maintex.splitlines()))))
    report["table_coverage"] = {"generated": gen_tabs, "included": inc_tabs,
                                "missing_input": sorted(set(gen_tabs) - set(inc_tabs)),
                                "missing_file": sorted(set(inc_tabs) - set(gen_tabs))}
    inc_figs = sorted(set(re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{figures/([A-Za-z0-9_]+)\.png\}", maintex)))
    gen_figs = sorted(n[:-4] for n in bt.FIG_NAMES)
    report["figure_coverage"] = {"generated": gen_figs, "included": inc_figs,
                                 "missing_include": sorted(set(gen_figs) - set(inc_figs)),
                                 "missing_file": sorted(set(inc_figs) - set(gen_figs))}

    txt, pages = pdf_text()
    txtn = normalize(txt)
    report["macros_missing_from_pdf"] = [k + "=" + v for k, v in mac.items()
                                         if k in used and normalize(v) not in txtn]
    values = {normalize(v) for v in mac.values()}
    prose = []
    for hit in prose_numbers(maintex):
        lit = hit.split(": ", 1)[1].split(" | ")[0]
        if normalize(lit) in values:
            continue
        prose.append(hit)
    report["prose_number_mismatches"] = prose
    typo = check_macro_digit_typos(mac)
    report["macro_digit_typos"] = typo
    report["pdf_pages"] = pages
    report["formula_status"] = fc.status(maintex)
    report["math_literal_pin"] = check_math_literals(maintex)
    report["macro_binding_pin"] = check_macro_bindings(res, verif, bib, mac, claims)
    report["document_numbers"] = check_documents(res, verif, bib, mac, pages)
    report["sentence_macro_pin"] = check_sentence_macro_pins(maintex)

    ok = (not report["regenerated_mismatches"] and not unresolved
          and not value_mismatch and not extra
          and not report["unused_macros"]
          and not report["undefined_macro_uses"]
          and not report["macros_missing_from_pdf"] and not typo
          and not report["non_alpha_macro_names"]
          and not report["prose_number_mismatches"]
          and report["formula_status"]["n_fail"] == 0
          and not report["math_literal_pin"]
          and not report["macro_binding_pin"]
          and not report["document_numbers"]
          and not report["sentence_macro_pin"]
          and not report["bibliography"]["problems"]
          and not report["part_provenance"]
          and report["static_pregate_findings"] == 0
          and not report["zip_identity"]
          and not report["table_coverage"]["missing_input"]
          and not report["table_coverage"]["missing_file"]
          and not report["figure_coverage"]["missing_include"]
          and not report["figure_coverage"]["missing_file"])
    report["verdict"] = "PASS (0 mismatches)" if ok else "FAIL"
    if as_json:
        print(json.dumps(report, indent=1))
    else:
        print("regenerated tables/macros/figures changed: %d" % len(report["regenerated_mismatches"]))
        print("macros %d, claims %d, unclaimed %d" % (len(mac), len(claims), len(extra)))
        print("unresolved claims: %d" % len(unresolved))
        print("value mismatches: %d" % len(value_mismatch))
        print("macros not used: %d" % len(report["unused_macros"]))
        print("undefined macro uses: %d" % len(report["undefined_macro_uses"]))
        print("macros missing from PDF: %d" % len(report["macros_missing_from_pdf"]))
        print("macro/digit typos: %d" % len(typo))
        print("prose number mismatches: %d" % len(report["prose_number_mismatches"]))
        print("formula claims: %d checked, %d failed" % (
            report["formula_status"]["n_claims"], report["formula_status"]["n_fail"]))
        print("part provenance: %d problem(s)" % len(report["part_provenance"]))
        for item in report["part_provenance"][:40]:
            print("  [provenance] %s" % item)
        print("bibliography: %s, %s entries / %s cited, live re-run %s, problems %d" % (
            report["bibliography"].get("verdict"), report["bibliography"].get("n_entries"),
            report["bibliography"].get("n_cited"), report["bibliography"].get("live_check"),
            len(report["bibliography"]["problems"])))
        for item in report["bibliography"]["problems"]:
            print("  [bibliography] %s" % item)
        print("pdf pages: %d" % pages)
        print("table coverage: %d generated / %d included (missing input %d, missing file %d)" % (
            len(report["table_coverage"]["generated"]), len(report["table_coverage"]["included"]),
            len(report["table_coverage"]["missing_input"]), len(report["table_coverage"]["missing_file"])))
        print("figure coverage: %d generated / %d included (missing input %d, missing file %d)" % (
            len(report["figure_coverage"]["generated"]), len(report["figure_coverage"]["included"]),
            len(report["figure_coverage"]["missing_include"]), len(report["figure_coverage"]["missing_file"])))
        print("static pre-gates G1-G4 findings: %d" % report["static_pregate_findings"])
        print("semantic pins: math literals %d, macro bindings %d, document numbers %d, sentence pins %d" % (
            len(report["math_literal_pin"]), len(report["macro_binding_pin"]),
            len(report["document_numbers"]), len(report["sentence_macro_pin"])))
        for key in ("math_literal_pin", "macro_binding_pin", "document_numbers", "sentence_macro_pin"):
            for it in report[key][:30]:
                print("  [%s] %s" % (key, it))
        print("zip byte-identity issues: %d" % len(report["zip_identity"]))
        for it in report["zip_identity"][:20]:
            print("  [zip] %s" % it)
        for g, items in preg.items():
            for it in items[:20]:
                print("  [%s] %s" % (g, it))
        for key in ("regenerated_mismatches", "unclaimed_macros", "unresolved_claims",
                    "value_mismatches", "unused_macros", "undefined_macro_uses",
                    "macros_missing_from_pdf", "macro_digit_typos", "non_alpha_macro_names",
                    "prose_number_mismatches"):
            for item in list(report.get(key, []))[:60]:
                print("  [%s] %s" % (key, item))
        for f in report["formula_status"]["fails"]:
            print("  [formula] %s: %s" % (f["label"], f["detail"]))
        print("VERDICT:", report["verdict"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

"""Tests for the AST-normalized code hash (src/code_hash.py)."""

import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import code_hash  # noqa: E402

BASE = (
    '"""module docstring"""\n'
    'X = 1  # comment\n'
    '\n'
    'def f(a):\n'
    '    """function docstring"""\n'
    '    return a + X\n'
    '\n'
    'class C:\n'
    '    """class docstring"""\n'
    '\n'
    '    def g(self):\n'
    '        """only a docstring"""\n'
)


def test_docstring_and_comment_edits_keep_the_hash() -> None:
    edited = (BASE.replace("module docstring", "other module docstring")
                  .replace("# comment", "# another comment")
                  .replace("function docstring", "changed docstring")
                  .replace("class docstring", "other class docstring"))
    assert edited != BASE
    assert code_hash.normalized_code_sha256(edited) == code_hash.normalized_code_sha256(BASE)


def test_semantic_edit_changes_the_hash() -> None:
    for edited in (BASE.replace("a + X", "a + 2 * X"),
                   BASE.replace("X = 1", "X = 2"),
                   BASE.replace("def f(a)", "def f(a=2)"),
                   BASE + "\nEXTRA = 1\n"):
        assert code_hash.normalized_code_sha256(edited) != code_hash.normalized_code_sha256(BASE)


def test_bundle_hash_is_order_independent() -> None:
    a = {"theory.py": "11" * 32, "experiments.py": "22" * 32}
    b = dict(reversed(list(a.items())))
    assert code_hash.bundle_sha256(a) == code_hash.bundle_sha256(b)


def test_file_hash_ignores_docstring_and_comment_noise(tmp_path: Path) -> None:
    p = tmp_path / "m.py"
    p.write_text('"""doc"""\nVALUE = 3  # note\n', encoding="utf-8")
    h1 = code_hash.normalized_file_sha256(p)
    p.write_text('"""other doc"""\n\nVALUE = 3  # other\n', encoding="utf-8")
    assert code_hash.normalized_file_sha256(p) == h1

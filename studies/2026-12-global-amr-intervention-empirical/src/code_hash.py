#!/usr/bin/env python3
"""AST-normalized Python code hash for provenance (code_sha256).

Study-local copy of platform/normalized_hash.py (a study folder stays self-contained
and never imports platform/). Use it for `code_sha256` in src/experiments.py so that
a docstring or comment edit does not change the code hash and force a --force re-run
of every condition:

    from code_hash import code_hashes_normalized, bundle_sha256

    CODE_FILES = ("theory.py", "env.py", "experiments.py")

    def code_hashes():
        return code_hashes_normalized(HERE, CODE_FILES)

    def code_sha256():
        return bundle_sha256(code_hashes())

ast.parse drops comments; module / class / function docstrings are removed; the
remaining tree is rendered by ast.unparse. Any semantic (AST) change still changes
the hash. Non-Python files are hashed as raw bytes.
"""

from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path
from typing import Iterable, Mapping

_DOC_OWNERS = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)


def _is_docstring_node(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Expr)
        and isinstance(node.value, ast.Constant)
        and isinstance(node.value.value, str)
    )


def strip_docstrings(tree: ast.AST) -> ast.AST:
    """Remove every module / class / function docstring statement from an AST in place."""
    for node in ast.walk(tree):
        if isinstance(node, _DOC_OWNERS) and node.body:
            first = node.body[0]
            if _is_docstring_node(first):
                rest = node.body[1:]
                node.body = rest if rest else [ast.Pass()]
    return tree


def normalized_source(source: str, filename: str = "<string>") -> str:
    """Canonical text of `source` without docstrings or comments (via ast.unparse)."""
    tree = ast.parse(source, filename=filename)
    return ast.unparse(strip_docstrings(tree))


def normalized_code_sha256(source: str, filename: str = "<string>") -> str:
    """SHA-256 of the docstring-free, comment-free AST rendering of Python source."""
    return hashlib.sha256(normalized_source(source, filename).encode("utf-8")).hexdigest()


def normalized_file_sha256(path: str | Path) -> str:
    """Normalized hash for a .py file; raw-bytes SHA-256 for any other file type."""
    p = Path(path)
    if p.suffix.lower() == ".py":
        return normalized_code_sha256(p.read_text(encoding="utf-8"), str(p))
    return hashlib.sha256(p.read_bytes()).hexdigest()


def code_hashes_normalized(base_dir: str | Path, files: Iterable[str]) -> dict[str, str]:
    """{file name: normalized hash} for the listed code files under `base_dir`."""
    base = Path(base_dir)
    return {name: normalized_file_sha256(base / name) for name in files}


def bundle_sha256(hashes: Mapping[str, str]) -> str:
    """Combined code hash, the same combination rule as a study's code_sha256()."""
    blob = json.dumps(dict(hashes), sort_keys=True).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def main(argv: list[str] | None = None) -> int:
    files = sys.argv[1:] if argv is None else argv
    if not files:
        print("usage: code_hash.py FILE [FILE ...]", file=sys.stderr)
        return 2
    hashes = {Path(f).name: normalized_file_sha256(f) for f in files}
    print(json.dumps({"code_files": hashes, "code_sha256": bundle_sha256(hashes)},
                     ensure_ascii=False, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

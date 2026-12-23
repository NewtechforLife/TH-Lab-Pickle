#!/usr/bin/env python3
"""AST-normalized Python code hash for provenance (code_sha256) — added 2026-12-23.

Why: a study's experiments.py records `code_sha256` with every result part and refuses
to `--merge` parts made by different code. Hashing the raw bytes means a one-line
docstring or comment edit in theory.py changes `code_sha256` and forces a `--force`
re-run of every condition, although the executed code is identical (seen in the
Study 22 release: a docstring-only edit forced 80 conditions x 30 seeds to re-run).

This helper hashes the *normalized* AST instead:

  * `ast.parse` drops comments by construction;
  * module, class and function docstrings (the first string-literal expression of a
    body) are removed;
  * the remaining tree is rendered by `ast.unparse`, so blank lines, wrapping and
    quote style do not matter either.

A docstring or comment edit leaves the hash unchanged; any change to executable code
(a value, an operator, a default argument, a type annotation, a non-docstring string
literal, a new statement) changes it. Non-Python files are hashed as raw bytes.

Usage in a study (each study keeps its own self-contained copy, `src/code_hash.py`,
written by platform/new_study.py — study folders must not import platform/):

    from code_hash import code_hashes_normalized, bundle_sha256

    CODE_FILES = ("theory.py", "env.py", "experiments.py")

    def code_hashes():
        return code_hashes_normalized(HERE, CODE_FILES)

    def code_sha256():
        return bundle_sha256(code_hashes())

CLI:  python3 platform/normalized_hash.py src/theory.py src/experiments.py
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
    """True for a bare string-literal expression statement (a docstring candidate)."""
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
                # A body that was only a docstring stays syntactically valid.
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
        print("usage: normalized_hash.py FILE [FILE ...]", file=sys.stderr)
        return 2
    hashes = {Path(f).name: normalized_file_sha256(f) for f in files}
    print(json.dumps({"code_files": hashes, "code_sha256": bundle_sha256(hashes)},
                     ensure_ascii=False, indent=1, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())

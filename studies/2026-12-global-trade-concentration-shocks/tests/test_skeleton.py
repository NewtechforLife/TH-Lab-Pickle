"""Skeleton test: replace or extend with tests of the study's claims."""

from pathlib import Path

STUDY = Path(__file__).resolve().parent.parent


def test_skeleton_files_exist() -> None:
    for name in ("README.md", "README.ko.md", "AUDIT_CHECKLIST.md", "manuscript_kr.md",
                 "src/check_numbers.py", "src/code_hash.py", "src/verify_bib.py",
                 "src/build_package.py", "paper/main.tex", "paper/main.pdf"):
        assert (STUDY / name).is_file(), name
    assert len(list((STUDY / "figures").glob("*.png"))) == 6
    assert len(list((STUDY / "paper" / "tables").glob("*.tex"))) == 14


def test_validation_status_and_limitations_sections() -> None:
    en = (STUDY / "README.md").read_text(encoding="utf-8")
    ko = (STUDY / "README.ko.md").read_text(encoding="utf-8")
    assert "Validation status" in en and "Known limitations" in en
    assert "검증 상태" in ko and "알려진 한계" in ko

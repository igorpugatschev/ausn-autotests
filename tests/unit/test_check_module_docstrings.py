"""Tests for the module docstring checker."""

from __future__ import annotations

from pathlib import Path

from scripts.tools import check_module_docstrings as checker


def write_file(path: Path, content: str) -> None:
    """Create a UTF-8 Python file for checker tests."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def test_find_missing_docstrings_reports_only_real_python_modules(tmp_path: Path) -> None:
    write_file(tmp_path / "src" / "has_docstring.py", '"""Module docs."""\n\nVALUE = 1\n')
    write_file(tmp_path / "src" / "missing_docstring.py", "VALUE = 1\n")
    write_file(tmp_path / "src" / "late_docstring.py", 'from __future__ import annotations\n"""Too late."""\n')
    write_file(tmp_path / "src" / "__init__.py", "VALUE = 1\n")
    write_file(tmp_path / "src" / "generated" / "generated_file.py", "VALUE = 1\n")
    write_file(tmp_path / ".venv" / "ignored.py", "VALUE = 1\n")

    issues = checker.find_missing_docstrings([tmp_path / "src", tmp_path / ".venv"], root=tmp_path)

    assert {issue.path.relative_to(tmp_path) for issue in issues} == {
        Path("src/missing_docstring.py"),
        Path("src/late_docstring.py"),
    }


def test_cli_returns_zero_when_all_files_have_module_docstrings(tmp_path: Path, capsys) -> None:
    write_file(tmp_path / "scripts" / "tool.py", '"""Module docs."""\n\nVALUE = 1\n')

    exit_code = checker.main(["--paths", str(tmp_path / "scripts")])

    assert exit_code == 0
    assert "OK:" in capsys.readouterr().out


def test_cli_returns_one_and_lists_files_without_module_docstrings(tmp_path: Path, capsys) -> None:
    write_file(tmp_path / "tests" / "test_without_docstring.py", "VALUE = 1\n")

    exit_code = checker.main(["--paths", str(tmp_path / "tests")])

    captured = capsys.readouterr()
    assert exit_code == 1
    assert "test_without_docstring.py" in captured.out

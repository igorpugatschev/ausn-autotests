"""Tests for repository-wide text encoding checks."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from typing import Any

import pytest


SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "check_text_encoding.py"


def _load_checker() -> Any:
    spec = importlib.util.spec_from_file_location("check_text_encoding_under_test", SCRIPT_PATH)
    assert spec is not None
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_repository_files_include_gitignored_env_and_skip_excluded_dirs(tmp_path: Path) -> None:
    checker = _load_checker()
    env_file = tmp_path / ".env"
    env_file.write_text("# damaged text\n", encoding="utf-8")
    (tmp_path / ".gitignore").write_text(".env\n", encoding="utf-8")
    excluded_file = tmp_path / ".venv" / "ignored.txt"
    excluded_file.parent.mkdir()
    excluded_file.write_text("ignored\n", encoding="utf-8")
    binary_file = tmp_path / ".coverage"
    binary_file.write_bytes(b"\x00coverage data")

    files = checker.repository_files(tmp_path)

    assert env_file in files
    assert excluded_file not in files
    assert binary_file not in files


@pytest.mark.parametrize("wrong_encoding", ["cp1251", "latin1", "cp1252"])
def test_check_path_detects_common_cyrillic_mojibake(tmp_path: Path, wrong_encoding: str) -> None:
    checker = _load_checker()
    source_text = "рт" if wrong_encoding == "cp1252" else "Токен пользователя"
    raw = source_text.encode()
    if wrong_encoding == "cp1252":
        damaged_chars: list[str] = []
        for byte in raw:
            try:
                damaged_chars.append(bytes([byte]).decode("cp1252"))
            except UnicodeDecodeError:
                damaged_chars.append(chr(byte))
        damaged = "".join(damaged_chars)
    else:
        damaged = raw.decode(wrong_encoding)
    env_file = tmp_path / ".env"
    env_file.write_text(f"# {damaged}\n", encoding="utf-8")

    problems = checker.check_path(env_file)

    assert any("mojibake" in problem for problem in problems)


def test_mojibake_only_check_ignores_cyrillic_decorators(tmp_path: Path) -> None:
    checker = _load_checker()
    test_file = tmp_path / "test_example.py"
    test_file.write_text(
        '@allure.story("Проверка авторизации")\ndef test_example() -> None:\n    pass\n',
        encoding="utf-8",
    )

    assert checker.check_path(test_file, mojibake_only=True) == []


def test_mojibake_only_check_still_detects_damaged_text(tmp_path: Path) -> None:
    checker = _load_checker()
    damaged = "Токен пользователя".encode().decode("cp1251")
    text_file = tmp_path / "damaged.txt"
    text_file.write_text(f"{damaged}\n", encoding="utf-8")

    problems = checker.check_path(text_file, mojibake_only=True)

    assert any("mojibake" in problem for problem in problems)


@pytest.mark.parametrize("text", ["Ângela", "汇总", "Why" + "?" * 4 + " Because."])
def test_check_path_allows_legitimate_unicode_and_question_marks(tmp_path: Path, text: str) -> None:
    checker = _load_checker()
    text_file = tmp_path / "valid.txt"
    text_file.write_text(text, encoding="utf-8")

    assert checker.check_path(text_file) == []


@pytest.mark.parametrize(
    "marker_line",
    [
        "<<<<<<< HEAD",
        "||||||| merged common ancestors",
        "=======",
        ">>>>>>> feature-branch",
    ],
)
def test_check_path_detects_unresolved_git_conflict_marker_lines(
    tmp_path: Path,
    marker_line: str,
) -> None:
    checker = _load_checker()
    text_file = tmp_path / "conflicted.txt"
    text_file.write_text(f"first line\n{marker_line}\nlast line\n", encoding="utf-8")

    problems = checker.check_path(text_file)

    assert problems == [f"unresolved git conflict marker at line 2: {marker_line!r}"]


@pytest.mark.parametrize(
    "text",
    [
        "The token <<<<<<< is discussed in prose.",
        "A ||||||| B is a visual comparison.",
        "The sequence ======= appears inside a sentence.",
        "Use >>>>>>> to illustrate a right shift.",
    ],
)
def test_check_path_allows_conflict_marker_sequences_in_prose(tmp_path: Path, text: str) -> None:
    checker = _load_checker()
    text_file = tmp_path / "valid-prose.txt"
    text_file.write_text(text, encoding="utf-8")

    assert checker.check_path(text_file) == []


@pytest.mark.parametrize(
    "marker_line",
    ["<<<<<<<<<< HEAD", "|||||||||| merged common ancestors", "==========", ">>>>>>>>>> feature"],
)
def test_check_path_detects_configured_long_conflict_markers(tmp_path: Path, marker_line: str) -> None:
    checker = _load_checker()
    text_file = tmp_path / "conflicted-long.txt"
    text_file.write_text(f"before\n{marker_line}\nafter\n", encoding="utf-8")

    assert checker.check_path(text_file) == [
        f"unresolved git conflict marker at line 2: {marker_line!r}",
    ]


def test_repository_files_raises_when_directory_cannot_be_scanned(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    checker = _load_checker()

    def failing_walk(*_args: Any, onerror: Any = None, **_kwargs: Any) -> list[Any]:
        if onerror is not None:
            onerror(OSError("scan failed"))
        return []

    monkeypatch.setattr(checker.os, "walk", failing_walk)

    with pytest.raises(OSError, match="scan failed"):
        checker.repository_files(tmp_path)


def test_main_reports_all_repository_text_files_checked(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    checker = _load_checker()
    monkeypatch.setattr(checker, "repository_files", list)

    assert checker.main() == 0
    assert "all repository text files" in capsys.readouterr().out

#!/usr/bin/env python3
"""Check all repository text files, including gitignored files, for portable encoding."""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Sequence
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

GIT_CONFLICT_MARKER_RE = re.compile(r"^[ \t]*(?:<{7,}(?: .*)?|\|{7,}(?: .*)?|={7,}|>{7,}(?: .*)?)[ \t]*$")

EXCLUDED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "env",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".tox",
    ".nox",
    ".reports",
    "node_modules",
    "dist",
    "build",
}

BINARY_EXTENSIONS = {
    ".7z",
    ".avif",
    ".bin",
    ".bmp",
    ".class",
    ".coverage",
    ".db",
    ".dll",
    ".doc",
    ".docx",
    ".eot",
    ".exe",
    ".gif",
    ".gz",
    ".ico",
    ".jar",
    ".jpeg",
    ".jpg",
    ".lockb",
    ".mp3",
    ".mp4",
    ".otf",
    ".pdf",
    ".png",
    ".pyc",
    ".pyd",
    ".pyo",
    ".rar",
    ".so",
    ".sqlite",
    ".sqlite3",
    ".tar",
    ".ttf",
    ".webp",
    ".woff",
    ".woff2",
    ".xls",
    ".xlsm",
    ".xlsx",
    ".zip",
}

BINARY_FILENAMES = {".coverage"}

MOJIBAKE_MARKERS = tuple(
    "".join(chr(codepoint) for codepoint in marker)
    for marker in (
        (0x0420, 0x0452),
        (0x0420, 0x0403),
        (0x0420, 0x0406),
        (0x0420, 0x0405),
        (0x0420, 0x0491),
        (0x0420, 0x0459),
        (0x0420, 0x040A),
        (0x0420, 0x040B),
        (0x0420, 0x045A),
        (0x0420, 0x045B),
        (0x0420, 0x040E),
        (0x0420, 0x040F),
        (0x0420, 0x2122),
        (0x0420, 0x045C),
        (0x0420, 0x0458),
        (0x0420, 0x040C),
        (0x0420, 0x045E),
        (0x0420, 0x045F),
        (0x0421, 0x0402),
        (0x0421, 0x0403),
        (0x0421, 0x201A),
        (0x0421, 0x040A),
        (0x0421, 0x2039),
        (0x0421, 0x040B),
        (0x0421, 0x040F),
        (0x0421, 0x2021),
        (0x0421, 0x20AC),
        (0x0421, 0x2030),
        (0x0432, 0x0402),
        (0x0432, 0x201E),
        (0x0432, 0x2020),
        (0x0413, 0x2014),
    )
)

DAMAGED_TEXT_MARKERS = (
    "".join(chr(codepoint) for codepoint in (0x0432, 0x0459)),
    "".join(chr(codepoint) for codepoint in (0x043F, 0x0451)),
    "".join(chr(codepoint) for codepoint in (0x0432, 0x2020)),
    "".join(chr(codepoint) for codepoint in (0x0432, 0x2030)),
)

CYRILLIC_RE = re.compile(r"[А-Яа-яЁё]")
DECORATOR_PREFIXES = ("@allure.", "@pytest.")


def generated_mojibake_markers() -> tuple[str, ...]:
    alphabet = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя—–→←№«»"
    markers: set[str] = set()
    for char in alphabet:
        try:
            decoded_as_cp1251 = char.encode("utf-8").decode("cp1251")
        except UnicodeDecodeError:
            continue
        if decoded_as_cp1251 != char:
            markers.add(decoded_as_cp1251)
    return tuple(sorted(markers))


EXACT_MOJIBAKE_MARKERS = generated_mojibake_markers()


def generated_western_mojibake_markers() -> tuple[str, ...]:
    alphabet = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя"
    markers: set[str] = set()
    for char in alphabet:
        raw = char.encode("utf-8")
        markers.add(raw.decode("latin1"))
        decoded_cp1252 = "".join(_decode_cp1252_byte(byte) for byte in raw)
        markers.add(decoded_cp1252)
    return tuple(sorted(markers))


def _decode_cp1252_byte(byte: int) -> str:
    try:
        return bytes([byte]).decode("cp1252")
    except UnicodeDecodeError:
        return chr(byte)


WESTERN_MOJIBAKE_MARKERS = generated_western_mojibake_markers()


def repository_files(root: Path = ROOT) -> list[Path]:
    files: list[Path] = []

    def raise_walk_error(error: OSError) -> None:
        raise OSError(f"Repository scan failed: {error}") from error

    for current_dir, dir_names, file_names in os.walk(root, onerror=raise_walk_error):
        dir_names[:] = sorted(name for name in dir_names if name not in EXCLUDED_DIRS)
        current_path = Path(current_dir)
        files.extend(
            current_path / name
            for name in sorted(file_names)
            if name not in BINARY_FILENAMES and (current_path / name).suffix.lower() not in BINARY_EXTENSIONS
        )
    return files


def is_excluded(path: Path) -> bool:
    relative = path.relative_to(ROOT)
    return any(part in EXCLUDED_DIRS for part in relative.parts) or path.suffix.lower() in BINARY_EXTENSIONS


def line_ending_problem(path: Path, data: bytes) -> str | None:
    crlf = data.count(b"\r\n")
    lf = data.count(b"\n") - crlf
    cr = data.count(b"\r") - crlf
    kinds = sum(count > 0 for count in (crlf, lf, cr))
    if kinds > 1:
        return "mixed line endings"
    if cr:
        return "classic Mac CR line endings"
    suffix = path.suffix.lower()
    if lf and suffix in {".cmd", ".bat"}:
        return "LF line endings in Windows command file"
    return None


def decorator_cyrillic_lines(text: str) -> list[int]:
    lines = text.splitlines()
    problem_lines: list[int] = []
    in_decorator = False
    paren_balance = 0
    for index, line in enumerate(lines, 1):
        stripped = line.lstrip()
        starts_tracked_decorator = stripped.startswith(DECORATOR_PREFIXES)
        if starts_tracked_decorator:
            in_decorator = True
            paren_balance = line.count("(") - line.count(")")
        elif in_decorator:
            paren_balance += line.count("(") - line.count(")")
            if stripped.startswith(("def ", "async def ", "class ")):
                in_decorator = False

        if in_decorator and CYRILLIC_RE.search(line):
            problem_lines.append(index)

        if in_decorator and paren_balance <= 0 and not stripped.endswith(("(", "[", "{", ",")):
            in_decorator = False
    return problem_lines


def git_conflict_marker_problems(text: str) -> list[str]:
    return [
        f"unresolved git conflict marker at line {line_number}: {line.strip()!r}"
        for line_number, line in enumerate(text.splitlines(), start=1)
        if GIT_CONFLICT_MARKER_RE.fullmatch(line)
    ]


def check_path(path: Path, *, mojibake_only: bool = False) -> list[str]:  # noqa: PLR0912
    data = path.read_bytes()
    problems: list[str] = []
    suffix = path.suffix.lower()

    if not mojibake_only and data.startswith(b"\xef\xbb\xbf") and suffix != ".md":
        problems.append("UTF-8 BOM")
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        problems.append("UTF-16 BOM")
    if b"\x00" in data:
        problems.append("NUL byte / possible UTF-16 or binary data")
        return problems

    if not mojibake_only:
        ending_problem = line_ending_problem(path, data)
        if ending_problem:
            problems.append(ending_problem)

    try:
        text = data.decode("utf-8-sig" if suffix == ".md" else "utf-8")
    except UnicodeDecodeError as exc:
        problems.append(f"not valid UTF-8: {exc}")
        return problems

    if "\ufffd" in text:
        problems.append("Unicode replacement character U+FFFD")

    if not mojibake_only:
        problems.extend(git_conflict_marker_problems(text))

    markers = sorted({marker for marker in MOJIBAKE_MARKERS if marker in text})
    if markers:
        sample = ", ".join(ascii(marker) for marker in markers[:5])
        problems.append(f"possible mojibake markers: {sample}")

    damaged_markers = sorted({marker for marker in DAMAGED_TEXT_MARKERS if marker in text})
    if damaged_markers:
        sample = ", ".join(ascii(marker) for marker in damaged_markers[:5])
        problems.append(f"possible damaged text markers: {sample}")

    exact_markers = sorted({marker for marker in EXACT_MOJIBAKE_MARKERS if marker in text})
    if exact_markers:
        sample = ", ".join(ascii(marker) for marker in exact_markers[:5])
        problems.append(f"exact UTF-8-as-CP1251 mojibake markers: {sample}")

    western_marker_count = sum(text.count(marker) for marker in WESTERN_MOJIBAKE_MARKERS)
    if western_marker_count >= 2:
        problems.append("possible UTF-8-as-Latin-1/Windows-1252 mojibake sequence")

    if suffix == ".py" and not mojibake_only:
        decorator_lines = decorator_cyrillic_lines(text)
        if decorator_lines:
            sample = ", ".join(str(line_no) for line_no in decorator_lines[:10])
            problems.append(f"Cyrillic text in pytest/allure decorators at lines: {sample}")

    return problems


def main(argv: Sequence[str] | None = ()) -> int:
    args = set(() if argv is None else argv)
    unknown_args = args - {"--mojibake-only"}
    if unknown_args:
        print(f"Unsupported arguments: {', '.join(sorted(unknown_args))}")
        return 2

    mojibake_only = "--mojibake-only" in args
    failures: list[tuple[Path, list[str]]] = []
    for path in repository_files():
        if not path.exists() or not path.is_file() or is_excluded(path):
            continue
        problems = check_path(path, mojibake_only=mojibake_only)
        if problems:
            failures.append((path, problems))

    if not failures:
        if mojibake_only:
            print("OK: checked all repository text files for mojibake and UTF-8 damage")
        else:
            print("OK: checked all repository text files, including gitignored files")
        return 0

    print("Mojibake/UTF-8 damage check failed:" if mojibake_only else "Text encoding check failed:")
    for path, problems in failures:
        relative = path.relative_to(ROOT).as_posix()
        print(f"- {relative}: {'; '.join(problems)}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

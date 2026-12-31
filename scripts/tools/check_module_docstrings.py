#!/usr/bin/env python3
"""Check that Python modules start with a module docstring."""

from __future__ import annotations

import argparse
import ast
import sys
from collections.abc import Iterable
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_PATHS = ("src", "tests", "scripts")
EXCLUDED_PARTS = frozenset(
    {
        ".git",
        ".hg",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        ".venv",
        "__pycache__",
        "build",
        "cache",
        "dist",
        "generated",
        "venv",
    },
)


@dataclass(frozen=True)
class DocstringIssue:
    """A Python file without a valid module docstring."""

    path: Path
    reason: str = "missing module docstring"


PathLike = str | Path


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description="Check Python files for module docstrings.")
    parser.add_argument(
        "--paths",
        nargs="+",
        default=None,
        help="Optional files or directories to check. Defaults to src, tests and scripts.",
    )
    return parser.parse_args(argv)


def resolve_paths(paths: Iterable[PathLike] | None, root: Path) -> list[Path]:
    """Resolve CLI paths against the repository root."""
    selected = paths if paths is not None else DEFAULT_PATHS
    resolved: list[Path] = []
    for raw_path in selected:
        path = Path(raw_path)
        resolved.append(path if path.is_absolute() else root / path)
    return resolved


def path_parts_for_exclusion(path: Path, root: Path) -> tuple[str, ...]:
    """Return stable path parts for exclusion checks."""
    try:
        return path.resolve().relative_to(root.resolve()).parts
    except ValueError:
        return path.parts


def is_excluded(path: Path, root: Path) -> bool:
    """Return True when a Python file should not be checked."""
    if path.name == "__init__.py":
        return True
    parts = path_parts_for_exclusion(path, root)
    return any(part in EXCLUDED_PARTS for part in parts)


def iter_python_files(paths: Iterable[Path], root: Path) -> list[Path]:
    """Collect Python files from files and directories."""
    files: list[Path] = []
    for base in paths:
        if not base.exists():
            continue
        candidates = [base] if base.is_file() else sorted(base.rglob("*.py"))
        files.extend(
            candidate
            for candidate in candidates
            if candidate.is_file() and candidate.suffix == ".py" and not is_excluded(candidate, root)
        )
    return sorted(files)


def first_statement_is_docstring(tree: ast.Module) -> bool:
    """Return True when the first AST statement is a non-empty string literal."""
    if not tree.body:
        return False
    first = tree.body[0]
    if not isinstance(first, ast.Expr) or not isinstance(first.value, ast.Constant):
        return False
    return isinstance(first.value.value, str) and bool(first.value.value.strip())


def check_file(path: Path) -> DocstringIssue | None:
    """Check one Python file for a module docstring."""
    try:
        source = path.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        return DocstringIssue(path, f"not valid UTF-8: {exc}")

    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        location = f"line {exc.lineno}" if exc.lineno is not None else "unknown line"
        return DocstringIssue(path, f"cannot parse Python at {location}: {exc.msg}")

    if first_statement_is_docstring(tree):
        return None
    return DocstringIssue(path)


def find_missing_docstrings(paths: Iterable[PathLike] | None = None, *, root: Path = ROOT) -> list[DocstringIssue]:
    """Return files whose first significant statement is not a module docstring."""
    resolved_paths = resolve_paths(paths, root)
    issues = [issue for path in iter_python_files(resolved_paths, root) if (issue := check_file(path))]
    return sorted(issues, key=lambda issue: display_path(issue.path, root))


def display_path(path: Path, root: Path) -> str:
    """Format a path relative to root when possible."""
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def print_summary(issues: list[DocstringIssue], root: Path) -> None:
    """Print a human-readable checker summary."""
    if not issues:
        print("OK: all checked Python modules have module docstrings")
        return

    print(f"Module docstring check failed: {len(issues)} file(s) without module docstring")
    for issue in issues:
        print(f"- {display_path(issue.path, root)}: {issue.reason}")


def main(argv: Sequence[str] | None = None) -> int:
    """Run the module docstring checker."""
    args = parse_args(argv)
    root = ROOT
    issues = find_missing_docstrings(args.paths, root=root)
    print_summary(issues, root)
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())

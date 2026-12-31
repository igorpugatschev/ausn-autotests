#!/usr/bin/env python3
"""Run the final QA audit gate for the repository."""

from __future__ import annotations

import argparse
import ast
import io
import os
import re
import subprocess
import sys
import tokenize
from collections.abc import Callable
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

TEXT_EXTENSIONS = frozenset(
    {
        ".bat",
        ".cmd",
        ".csv",
        ".ini",
        ".json",
        ".md",
        ".py",
        ".toml",
        ".txt",
        ".yaml",
        ".yml",
    },
)
EXCLUDED_PARTS = frozenset(
    {
        ".git",
        ".hg",
        ".mypy_cache",
        ".pytest_cache",
        ".reports",
        ".ruff_cache",
        ".tox",
        ".venv",
        "__pycache__",
        "build",
        "dist",
        "node_modules",
        "venv",
    },
)
SCAN_ROOTS = ("src", "tests", "scripts", "postman")
MAX_SCAN_ISSUES_PER_FILE = 3
MAX_PRINTED_SCAN_ISSUES = 50


@dataclass(frozen=True)
class ScanIssue:
    """A targeted scan finding."""

    path: Path
    line: int
    message: str


@dataclass(frozen=True)
class TargetedScan:
    """A Python-backed audit scan."""

    name: str
    scanner: Callable[[Path], list[ScanIssue]]


@dataclass(frozen=True)
class GateCheck:
    """One audit gate check, either a command or a targeted scan."""

    name: str
    command: tuple[str, ...] | None = None
    scan: TargetedScan | None = None


@dataclass(frozen=True)
class CheckOutcome:
    """Execution result for one gate check."""

    name: str
    return_code: int


CommandRunner = Callable[[tuple[str, ...], Path], int]
ScanRunner = Callable[[TargetedScan, Path], list[ScanIssue]]


def marker(*codepoints: int) -> str:
    """Build a Unicode marker without embedding mojibake text in this file."""
    return "".join(chr(codepoint) for codepoint in codepoints)


MOJIBAKE_MARKERS = (
    marker(0x0420, 0x0405),
    marker(0x0420, 0x00B0),
    marker(0x0420, 0x00B5),
    marker(0x0420, 0x040F),
    marker(0x0420, 0x0451),
    marker(0x0420, 0x0452),
    marker(0x0420, 0x0455),
    marker(0x0420, 0x045F),
    marker(0x0420, 0x0491),
    marker(0x0420, 0x2019),
    marker(0x0421, 0x0402),
    marker(0x0421, 0x0403),
    marker(0x0421, 0x201A),
    marker(0x0432, 0x0402),
    marker(0x0432, 0x201E),
    marker(0xFFFD),
    "?" * 4,
)

LEGACY_POSTMAN_PATTERNS = (
    (re.compile("tests/" + "rest_api"), "legacy tests/" + "rest_api reference"),
    (
        re.compile("AUSN_" + "Kafka_Messages" + r"\.postman_collection\.json"),
        "legacy Kafka Postman collection reference",
    ),
    (
        re.compile("postman/" + "verify_categorizer_result" + r"\.py"),
        "legacy Postman verification script reference",
    ),
)

PERMISSIVE_500_PATTERNS = (
    re.compile(r"status_code\s+in\s+\([^)]*\b500\b"),
    re.compile(r"status_code\s+in\s+\[[^\]]*\b500\b"),
    re.compile(r"expected_status(?:es)?\s*=\s*[\(\[][^\)\]]*\b500\b", re.IGNORECASE),
)
MIXED_STATUS_ALLOW_MARKER = re.compile(r"# audit: allow-mixed-status\s+\S.*$")


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments."""
    parser = argparse.ArgumentParser(description="Run the final QA audit gate.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--quick", action="store_true", help="Run fast checks only.")
    mode.add_argument("--full", action="store_true", help="Run quick checks plus mypy and pytest collection.")
    parser.add_argument(
        "--skip-docstrings",
        action="store_true",
        help="Skip module docstring enforcement for staged adoption.",
    )
    return parser.parse_args(argv)


def script_arg(*parts: str) -> str:
    """Return a stable script path argument for subprocess calls."""
    return "/".join(parts)


def pytest_basetemp() -> str:
    """Return a workspace-local temp directory unique to this gate process."""
    return f".reports/pytest-tmp-{os.getpid()}"


def build_checks(
    mode: str,
    root: Path = ROOT,
    python_executable: str = sys.executable,
    *,
    include_docstrings: bool = True,
) -> list[GateCheck]:
    """Build the ordered audit gate checks for a mode."""
    if mode not in {"quick", "full"}:
        raise ValueError(f"unsupported audit gate mode: {mode}")

    checks = [
        GateCheck(
            name="ruff check",
            command=(python_executable, "-m", "ruff", "check", "src", "tests", "scripts", "--no-cache"),
        ),
        GateCheck(
            name="ruff format --check",
            command=(python_executable, "-m", "ruff", "format", "src", "tests", "scripts", "--check"),
        ),
        GateCheck(
            name="text encoding",
            command=(python_executable, script_arg("scripts", "check_text_encoding.py")),
        ),
    ]
    if include_docstrings:
        checks.append(
            GateCheck(
                name="module docstrings",
                command=(python_executable, script_arg("scripts", "tools", "check_module_docstrings.py")),
            ),
        )

    checks.extend(
        [
            GateCheck(
                name="targeted scan: mojibake",
                scan=TargetedScan("mojibake", scan_mojibake),
            ),
            GateCheck(
                name="targeted scan: legacy Postman",
                scan=TargetedScan("legacy Postman", scan_legacy_postman),
            ),
            GateCheck(
                name="targeted scan: permissive 500",
                scan=TargetedScan("permissive 500", scan_permissive_500),
            ),
            GateCheck(
                name="targeted scan: mixed HTTP statuses",
                scan=TargetedScan("mixed HTTP statuses", scan_mixed_http_statuses),
            ),
        ],
    )

    if mode == "full":
        checks.extend(
            [
                GateCheck(
                    name="mypy",
                    command=(python_executable, "-m", "mypy", "src", "tests"),
                ),
                GateCheck(
                    name="pytest collect-only",
                    command=(python_executable, "-m", "pytest", "--collect-only", "-q"),
                ),
                GateCheck(
                    name="pytest unit/static",
                    command=(
                        python_executable,
                        "-m",
                        "pytest",
                        "tests/unit",
                        "tests/static",
                        "-q",
                        f"--basetemp={pytest_basetemp()}",
                    ),
                ),
            ],
        )
    _ = root
    return checks


def default_command_runner(command: tuple[str, ...], cwd: Path) -> int:
    """Run one subprocess check and return its exit code."""
    print(f"$ {' '.join(command)}", flush=True)
    completed = subprocess.run(command, cwd=cwd, check=False)  # noqa: S603
    return completed.returncode


def default_scan_runner(scan: TargetedScan, root: Path) -> list[ScanIssue]:
    """Run one targeted scan."""
    return scan.scanner(root)


def display_path(path: Path, root: Path) -> str:
    """Format paths relative to the repository root where possible."""
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def is_excluded(path: Path, root: Path) -> bool:
    """Return True when a path should be skipped by targeted scans."""
    try:
        parts = path.resolve().relative_to(root.resolve()).parts
    except ValueError:
        parts = path.parts
    return any(part in EXCLUDED_PARTS for part in parts)


def iter_text_files(root: Path, roots: Sequence[str] = SCAN_ROOTS) -> list[Path]:
    """Collect text-like files under selected repository roots."""
    files: list[Path] = []
    for root_name in roots:
        base = root / root_name
        if not base.exists():
            continue
        files.extend(
            path
            for path in sorted(base.rglob("*"))
            if path.is_file() and path.suffix.lower() in TEXT_EXTENSIONS and not is_excluded(path, root)
        )
    return files


def iter_python_test_files(root: Path) -> list[Path]:
    """Collect Python test files for permissive status scans."""
    tests_root = root / "tests"
    if not tests_root.exists():
        return []
    return [path for path in sorted(tests_root.rglob("*.py")) if path.is_file() and not is_excluded(path, root)]


def read_lines(path: Path) -> list[str]:
    """Read a UTF-8 text file as lines, returning an empty list on decode errors."""
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return []


def append_limited(
    issues: list[ScanIssue],
    per_file_count: int,
    path: Path,
    line_number: int,
    message: str,
) -> int:
    """Append an issue while limiting noisy findings per file."""
    if per_file_count < MAX_SCAN_ISSUES_PER_FILE:
        issues.append(ScanIssue(path, line_number, message))
    return per_file_count + 1


def scan_mojibake(root: Path) -> list[ScanIssue]:
    """Find common mojibake markers in source, script and Postman text files."""
    issues: list[ScanIssue] = []
    for path in iter_text_files(root):
        per_file_count = 0
        for line_number, line in enumerate(read_lines(path), 1):
            found = next((item for item in MOJIBAKE_MARKERS if item in line), None)
            if found is None:
                continue
            per_file_count = append_limited(
                issues,
                per_file_count,
                path,
                line_number,
                f"possible mojibake marker {found!a}",
            )
            if per_file_count >= MAX_SCAN_ISSUES_PER_FILE:
                break
    return issues


def scan_legacy_postman(root: Path) -> list[ScanIssue]:
    """Find references to obsolete Postman artifacts and paths."""
    issues: list[ScanIssue] = []
    for path in iter_text_files(root, roots=("scripts", "tests", "postman")):
        per_file_count = 0
        for line_number, line in enumerate(read_lines(path), 1):
            for pattern, message in LEGACY_POSTMAN_PATTERNS:
                if pattern.search(line):
                    per_file_count = append_limited(issues, per_file_count, path, line_number, message)
                    break
            if per_file_count >= MAX_SCAN_ISSUES_PER_FILE:
                break
    return issues


def scan_permissive_500(root: Path) -> list[ScanIssue]:
    """Find tests that allow HTTP 500 as an acceptable status."""
    issues: list[ScanIssue] = []
    for path in iter_python_test_files(root):
        per_file_count = 0
        for line_number, line in enumerate(read_lines(path), 1):
            if not any(pattern.search(line) for pattern in PERMISSIVE_500_PATTERNS):
                continue
            per_file_count = append_limited(
                issues,
                per_file_count,
                path,
                line_number,
                "HTTP 500 is accepted as a successful/expected status",
            )
            if per_file_count >= MAX_SCAN_ISSUES_PER_FILE:
                break
    return issues


def scan_mixed_http_statuses(root: Path) -> list[ScanIssue]:
    """Find literal status collections that mix success and error outcomes."""
    issues: list[ScanIssue] = []
    for path in iter_python_test_files(root):
        per_file_count = 0
        source = path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(source, filename=str(path))
        except SyntaxError:
            continue
        allowed_marker_lines = {
            token.start[0]
            for token in tokenize.generate_tokens(io.StringIO(source).readline)
            if token.type == tokenize.COMMENT and MIXED_STATUS_ALLOW_MARKER.search(token.string)
        }
        comparisons = sorted(
            (node for node in ast.walk(tree) if isinstance(node, ast.Compare)),
            key=lambda node: (node.lineno, node.col_offset),
        )
        statements = [node for node in ast.walk(tree) if isinstance(node, ast.stmt)]
        for comparison in comparisons:
            if not (
                isinstance(comparison.left, ast.Attribute)
                and comparison.left.attr == "status_code"
                and len(comparison.ops) == 1
                and isinstance(comparison.ops[0], ast.In)
                and len(comparison.comparators) == 1
                and isinstance(comparison.comparators[0], (ast.List, ast.Tuple))
            ):
                continue
            statuses = {
                element.value
                for element in comparison.comparators[0].elts
                if isinstance(element, ast.Constant) and isinstance(element.value, int)
            }
            has_success = any(200 <= status <= 299 for status in statuses)
            has_error = any(400 <= status <= 599 for status in statuses)
            if not (has_success and has_error):
                continue
            comparison_end = comparison.end_lineno or comparison.lineno
            containing_statement = min(
                (
                    statement
                    for statement in statements
                    if statement.lineno <= comparison.lineno
                    and (statement.end_lineno or statement.lineno) >= comparison_end
                ),
                key=lambda statement: (statement.end_lineno or statement.lineno) - statement.lineno,
            )
            end_line = (
                containing_statement.end_lineno
                if isinstance(
                    containing_statement,
                    (ast.AnnAssign, ast.Assert, ast.Assign, ast.Expr, ast.Return),
                )
                else comparison_end
            ) or comparison_end
            if any(line_number in allowed_marker_lines for line_number in range(comparison.lineno, end_line + 1)):
                continue
            per_file_count = append_limited(
                issues,
                per_file_count,
                path,
                comparison.lineno,
                "literal status collection mixes 2xx with 4xx/5xx",
            )
            if per_file_count >= MAX_SCAN_ISSUES_PER_FILE:
                break
    return issues


def print_scan_issues(issues: list[ScanIssue], root: Path) -> None:
    """Print scan findings with a bounded detailed section."""
    for issue in issues[:MAX_PRINTED_SCAN_ISSUES]:
        path = display_path(issue.path, root)
        print(f"- {path}:{issue.line}: {issue.message}")
    if len(issues) > MAX_PRINTED_SCAN_ISSUES:
        print(f"- ... {len(issues) - MAX_PRINTED_SCAN_ISSUES} more finding(s)")


def run_check(
    check: GateCheck,
    root: Path,
    command_runner: CommandRunner,
    scan_runner: ScanRunner,
) -> CheckOutcome:
    """Run one audit check."""
    print(f"\n== {check.name} ==", flush=True)
    if check.command is not None:
        return_code = command_runner(check.command, root)
    elif check.scan is not None:
        issues = scan_runner(check.scan, root)
        if issues:
            print_scan_issues(issues, root)
        return_code = 1 if issues else 0
    else:
        raise RuntimeError(f"gate check has no command or scan: {check.name}")

    status = "OK" if return_code == 0 else "FAILED"
    print(f"{status}: {check.name}")
    return CheckOutcome(check.name, return_code)


def print_gate_summary(outcomes: list[CheckOutcome]) -> None:
    """Print final gate summary."""
    print("\n== Audit gate summary ==")
    for outcome in outcomes:
        status = "OK" if outcome.return_code == 0 else "FAILED"
        print(f"{status}: {outcome.name}")
    failed = sum(1 for outcome in outcomes if outcome.return_code != 0)
    total = len(outcomes)
    passed = total - failed
    print(f"TOTAL: {passed}/{total} passed, {failed} failed")


def run_gate(
    mode: str,
    root: Path = ROOT,
    python_executable: str = sys.executable,
    *,
    include_docstrings: bool = True,
    command_runner: CommandRunner = default_command_runner,
    scan_runner: ScanRunner = default_scan_runner,
) -> int:
    """Run the selected audit gate mode."""
    root = root.resolve()
    print(f"QA audit gate: mode={mode}, root={root}", flush=True)
    checks = build_checks(mode, root, python_executable, include_docstrings=include_docstrings)
    outcomes = [run_check(check, root, command_runner, scan_runner) for check in checks]
    print_gate_summary(outcomes)
    return 0 if all(outcome.return_code == 0 for outcome in outcomes) else 1


def mode_from_args(args: argparse.Namespace) -> str:
    """Return selected gate mode."""
    return "full" if args.full else "quick"


def main(argv: Sequence[str] | None = None) -> int:
    """Run the audit gate CLI."""
    args = parse_args(argv)
    return run_gate(
        mode=mode_from_args(args),
        root=ROOT,
        python_executable=sys.executable,
        include_docstrings=not args.skip_docstrings,
    )


if __name__ == "__main__":
    sys.exit(main())

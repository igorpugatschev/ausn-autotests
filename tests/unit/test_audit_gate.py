"""Tests for the final QA audit gate."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.tools import audit_gate


def command_tuples(checks: list[audit_gate.GateCheck]) -> list[tuple[str, ...]]:
    """Return commands from a mixed gate check list."""
    return [check.command for check in checks if check.command is not None]


def test_quick_gate_builds_expected_commands_and_scans(tmp_path: Path) -> None:
    checks = audit_gate.build_checks(
        mode="quick",
        root=tmp_path,
        python_executable="PYTHON",
        include_docstrings=True,
    )

    assert command_tuples(checks) == [
        ("PYTHON", "-m", "ruff", "check", "src", "tests", "scripts", "--no-cache"),
        ("PYTHON", "-m", "ruff", "format", "src", "tests", "scripts", "--check"),
        ("PYTHON", "scripts/check_text_encoding.py"),
        ("PYTHON", "scripts/tools/check_module_docstrings.py"),
    ]
    assert [check.name for check in checks if check.scan is not None] == [
        "targeted scan: mojibake",
        "targeted scan: legacy Postman",
        "targeted scan: permissive 500",
        "targeted scan: mixed HTTP statuses",
    ]


def test_full_gate_adds_mypy_and_pytest_commands(tmp_path: Path) -> None:
    checks = audit_gate.build_checks(
        mode="full",
        root=tmp_path,
        python_executable="PYTHON",
        include_docstrings=True,
    )

    assert command_tuples(checks)[-3:] == [
        ("PYTHON", "-m", "mypy", "src", "tests"),
        ("PYTHON", "-m", "pytest", "--collect-only", "-q"),
        (
            "PYTHON",
            "-m",
            "pytest",
            "tests/unit",
            "tests/static",
            "-q",
            f"--basetemp={audit_gate.pytest_basetemp()}",
        ),
    ]


def test_full_gate_runs_unit_and_static_tests(tmp_path: Path) -> None:
    checks = audit_gate.build_checks(
        mode="full",
        root=tmp_path,
        python_executable="PYTHON",
        include_docstrings=True,
    )

    assert (
        "PYTHON",
        "-m",
        "pytest",
        "tests/unit",
        "tests/static",
        "-q",
        f"--basetemp={audit_gate.pytest_basetemp()}",
    ) in command_tuples(checks)


def test_full_gate_uses_process_unique_workspace_basetemp(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(audit_gate.os, "getpid", lambda: 12345)

    checks = audit_gate.build_checks("full", tmp_path, "PYTHON")

    assert command_tuples(checks)[-1][-1] == "--basetemp=.reports/pytest-tmp-12345"


def test_skip_docstrings_removes_docstring_checker(tmp_path: Path) -> None:
    checks = audit_gate.build_checks(
        mode="quick",
        root=tmp_path,
        python_executable="PYTHON",
        include_docstrings=False,
    )

    assert ("PYTHON", "scripts/tools/check_module_docstrings.py") not in command_tuples(checks)


def test_run_gate_uses_runner_cwd_and_returns_failure_for_failed_check(tmp_path: Path, capsys) -> None:
    seen_commands: list[tuple[tuple[str, ...], Path]] = []

    def fake_command_runner(command: tuple[str, ...], cwd: Path) -> int:
        seen_commands.append((command, cwd))
        if command[:4] == ("PYTHON", "-m", "ruff", "format"):
            return 1
        return 0

    def fake_scan_runner(scan: audit_gate.TargetedScan, root: Path) -> list[audit_gate.ScanIssue]:
        assert root == tmp_path
        return []

    exit_code = audit_gate.run_gate(
        mode="quick",
        root=tmp_path,
        python_executable="PYTHON",
        include_docstrings=True,
        command_runner=fake_command_runner,
        scan_runner=fake_scan_runner,
    )

    assert exit_code == 1
    assert {cwd for _, cwd in seen_commands} == {tmp_path}
    assert "FAILED" in capsys.readouterr().out


def _scan_mixed_status_line(tmp_path: Path, line: str) -> list[audit_gate.ScanIssue]:
    test_file = tmp_path / "tests" / "api" / "test_status_contract.py"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.write_text(f"def test_contract(response):\n    {line}\n", encoding="utf-8")
    return audit_gate.scan_mixed_http_statuses(tmp_path)


def test_mixed_http_status_scan_detects_tuple(tmp_path: Path) -> None:
    issues = _scan_mixed_status_line(tmp_path, "assert response.status_" + "code in (200, 409)")

    assert len(issues) == 1
    assert issues[0].line == 2


def test_mixed_http_status_scan_detects_list(tmp_path: Path) -> None:
    issues = _scan_mixed_status_line(tmp_path, "assert response.status_" + "code in [201, 400, 503]")

    assert len(issues) == 1


def test_mixed_http_status_scan_ignores_single_status_class(tmp_path: Path) -> None:
    assert _scan_mixed_status_line(tmp_path, "assert response.status_code in (200, 201, 204)") == []
    assert _scan_mixed_status_line(tmp_path, "assert response.status_code in [400, 404, 409]") == []


def test_mixed_http_status_scan_allows_exact_marker_with_reason(tmp_path: Path) -> None:
    issues = _scan_mixed_status_line(
        tmp_path,
        "assert response.status_code in (200, 404)  # audit: allow-mixed-status characterization baseline",
    )

    assert issues == []


def test_mixed_http_status_scan_allows_marker_on_formatted_statement_end(tmp_path: Path) -> None:
    test_file = tmp_path / "tests" / "api" / "test_status_contract.py"
    test_file.parent.mkdir(parents=True, exist_ok=True)
    test_file.write_text(
        "def test_contract(response):\n"
        "    assert response.status_code in (200, 404), (\n"
        "        'status-specific contract'\n"
        "    )  # audit: allow-mixed-status characterization baseline\n",
        encoding="utf-8",
    )

    assert audit_gate.scan_mixed_http_statuses(tmp_path) == []


def test_mixed_http_status_scan_rejects_marker_without_reason(tmp_path: Path) -> None:
    issues = _scan_mixed_status_line(
        tmp_path,
        "assert response.status_" + "code in (200, 404)  # audit: allow-mixed-status",
    )

    assert len(issues) == 1


def test_mixed_http_status_scan_rejects_marker_inside_string_literal(tmp_path: Path) -> None:
    issues = _scan_mixed_status_line(
        tmp_path,
        'assert response.status_code in (200, 404), "# audit: allow-mixed-status fake reason"',
    )

    assert len(issues) == 1


def test_mixed_http_status_scan_ignores_unrelated_code(tmp_path: Path) -> None:
    assert _scan_mixed_status_line(tmp_path, "assert result in (200, 409)") == []

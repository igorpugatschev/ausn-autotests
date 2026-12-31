import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import cast

import pytest

from src.testing.product_regression_gate import PRODUCT_REFRESH_JOB
from src.testing.product_regression_gate import PRODUCT_TEST_SELECTIONS
from src.testing.product_regression_gate import ProductRegressionError
from src.testing.product_regression_gate import assert_daily_refresh_configuration
from src.testing.product_regression_gate import build_gradle_command
from src.testing.product_regression_gate import copy_product_source
from src.testing.product_regression_gate import run_product_regression
from src.testing.product_regression_gate import validate_product_source


class FakeProcess:
    def __init__(
        self,
        returncode: int,
        stdout: str = "",
        stderr: str = "",
        *,
        pid: int = 4321,
        times_out: bool = False,
        timeout_count: int | None = None,
    ) -> None:
        self.pid = pid
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        self.timeout_count = timeout_count if timeout_count is not None else int(times_out)
        self.communicate_calls = 0
        self.communicate_timeouts: list[int | None] = []
        self.kill_calls = 0

    def communicate(self, timeout: int | None = None) -> tuple[str, str]:
        self.communicate_calls += 1
        self.communicate_timeouts.append(timeout)
        if self.communicate_calls <= self.timeout_count:
            raise subprocess.TimeoutExpired("gradlew", timeout or 0, output=self.stdout, stderr=self.stderr)
        return self.stdout, self.stderr

    def kill(self) -> None:
        self.kill_calls += 1
        self.returncode = -9


def process_factory_from_runner(
    runner: Callable[..., subprocess.CompletedProcess[str]],
) -> Callable[..., FakeProcess]:
    def factory(command: tuple[str, ...], **kwargs: object) -> FakeProcess:
        completed = runner(command, **kwargs)
        return FakeProcess(completed.returncode, completed.stdout, completed.stderr)

    return factory


@pytest.fixture
def product_source(tmp_path: Path) -> Path:
    source = tmp_path / "source"
    for selection in PRODUCT_TEST_SELECTIONS:
        path = source / selection.relative_source
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            f"class {selection.gradle_selector.removeprefix('*.')}\n",
            encoding="utf-8",
        )
    (source / "gradlew.bat").write_text("@echo off\n", encoding="utf-8")
    application = source / "src/main/resources/application.yml"
    application.parent.mkdir(parents=True, exist_ok=True)
    application.write_text(
        "jobs:\n"
        "  faktura-refresh-active-taxpayers:\n"
        "    cron: ${JOBS_FAKTURA_REFRESH_ACTIVE_TAXPAYERS_CRON:0 30 0 * * *}\n",
        encoding="utf-8",
    )
    refresh_job = source / PRODUCT_REFRESH_JOB
    refresh_job.parent.mkdir(parents=True, exist_ok=True)
    refresh_job.write_text(
        '@Scheduled(cron = "\\${jobs.faktura-refresh-active-taxpayers.cron}")\n@SchedulerLock\n',
        encoding="utf-8",
    )
    (source / ".git").mkdir()
    (source / "build").mkdir()
    (source / ".gradle").mkdir()
    return source


def test_daily_refresh_configuration_requires_daily_cron(product_source: Path) -> None:
    assert_daily_refresh_configuration(product_source)

    application = product_source / "src/main/resources/application.yml"
    application.write_text(
        application.read_text(encoding="utf-8").replace("0 30 0 * * *", "0 */5 * * * *"),
        encoding="utf-8",
    )

    with pytest.raises(AssertionError, match="daily cron"):
        assert_daily_refresh_configuration(product_source)


def test_daily_refresh_configuration_rejects_daily_cron_from_irrelevant_section(
    product_source: Path,
) -> None:
    application = product_source / "src/main/resources/application.yml"
    application.write_text(
        application.read_text(encoding="utf-8")
        .replace("0 30 0 * * *", "0 */5 * * * *")
        .replace("jobs:\n", "jobs:\n  irrelevant-daily-job:\n    cron: 0 30 0 * * *\n"),
        encoding="utf-8",
    )

    with pytest.raises(AssertionError, match="daily cron"):
        assert_daily_refresh_configuration(product_source)


def test_daily_refresh_configuration_requires_scheduled_property_reference(product_source: Path) -> None:
    job = product_source / PRODUCT_REFRESH_JOB
    job.write_text(
        job.read_text(encoding="utf-8").replace(
            "jobs.faktura-refresh-active-taxpayers.cron",
            "jobs.faktura-fetch-operations.cron",
        ),
        encoding="utf-8",
    )

    with pytest.raises(AssertionError, match="Scheduled property"):
        assert_daily_refresh_configuration(product_source)


def test_daily_refresh_configuration_requires_scheduler_lock(product_source: Path) -> None:
    job = product_source / PRODUCT_REFRESH_JOB
    job.write_text(
        job.read_text(encoding="utf-8").replace("@SchedulerLock", "@MissingLock"),
        encoding="utf-8",
    )

    with pytest.raises(AssertionError, match="SchedulerLock"):
        assert_daily_refresh_configuration(product_source)


def test_manifest_covers_refresh_faktura_core_and_operations() -> None:
    assert [selection.stage for selection in PRODUCT_TEST_SELECTIONS] == [
        "active taxpayer refresh",
        "Faktura taxpayer publishing",
        "core taxpayer publishing",
        "Faktura operation fetching",
        "Faktura operation publishing",
        "individual account classification",
        "Faktura operation mapping",
    ]
    assert all("PKAUSN" not in selection.gradle_selector for selection in PRODUCT_TEST_SELECTIONS)


def test_validate_product_source_reports_missing_wrapper(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match=r"gradlew\.bat"):
        validate_product_source(tmp_path)


def test_copy_excludes_repository_and_build_state(product_source: Path, tmp_path: Path) -> None:
    workspace = copy_product_source(product_source, tmp_path / "workspace")

    assert (workspace / "gradlew.bat").is_file()
    assert not (workspace / ".git").exists()
    assert not (workspace / "build").exists()
    assert not (workspace / ".gradle").exists()


def test_gradle_command_contains_every_selector(tmp_path: Path) -> None:
    command = build_gradle_command(tmp_path)

    assert command[:3] == (str(tmp_path / "gradlew.bat"), "test", "--no-daemon")
    assert [command[index + 1] for index, value in enumerate(command) if value == "--tests"] == [
        selection.gradle_selector for selection in PRODUCT_TEST_SELECTIONS
    ]


def test_run_product_regression_uses_copied_workspace_and_isolated_gradle_home(
    product_source: Path,
    tmp_path: Path,
) -> None:
    calls: list[dict[str, object]] = []

    def fake_runner(command: tuple[str, ...], **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append({"command": command, **kwargs})
        return subprocess.CompletedProcess(command, 0, stdout="BUILD SUCCESSFUL", stderr="")

    result = run_product_regression(product_source, tmp_path, process_factory=process_factory_from_runner(fake_runner))

    assert result.returncode == 0
    assert Path(calls[0]["cwd"]) != product_source
    assert Path(cast(dict[str, str], calls[0]["env"])["GRADLE_USER_HOME"]).is_relative_to(tmp_path)


@pytest.mark.parametrize("returncode", [0, 1])
def test_run_product_regression_does_not_cleanup_tree_without_timeout(
    product_source: Path,
    tmp_path: Path,
    returncode: int,
) -> None:
    process = FakeProcess(returncode, stdout="finished", pid=7654)
    cleaned_pids: list[int] = []

    if returncode:
        with pytest.raises(ProductRegressionError, match="failed"):
            run_product_regression(
                product_source,
                tmp_path,
                process_factory=lambda *args, **kwargs: process,
                tree_terminator=cleaned_pids.append,
            )
    else:
        run_product_regression(
            product_source,
            tmp_path,
            process_factory=lambda *args, **kwargs: process,
            tree_terminator=cleaned_pids.append,
        )

    assert cleaned_pids == []
    assert process.communicate_calls == 1


def test_run_product_regression_reports_gradle_failure(product_source: Path, tmp_path: Path) -> None:
    def failing_runner(command: tuple[str, ...], **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            command,
            1,
            stdout=(
                "FAILURE: Build failed with an exception.\n"
                "* What went wrong:\n"
                "Execution failed for task ':test'.\n"
                "> Task :test FAILED\n"
                "at example.RegressionTest.verifiesRefresh(RegressionTest.kt:42)"
            ),
            stderr="untrusted diagnostic",
        )

    with pytest.raises(ProductRegressionError, match="failed") as error:
        run_product_regression(product_source, tmp_path, process_factory=process_factory_from_runner(failing_runner))

    diagnostic = str(error.value)
    assert "Product regression failed (1)" in diagnostic
    assert "[output omitted: 6 lines]" in diagnostic
    assert "FAILURE:" not in diagnostic
    assert "Execution failed for task" not in diagnostic
    assert "untrusted diagnostic" not in diagnostic


def test_run_product_regression_omits_arbitrary_secret_lines(product_source: Path, tmp_path: Path) -> None:
    def failing_runner(command: tuple[str, ...], **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            command, 1, stdout="password=untrusted-secret\ntoken=another-secret", stderr=""
        )

    with pytest.raises(ProductRegressionError) as error:
        run_product_regression(product_source, tmp_path, process_factory=process_factory_from_runner(failing_runner))

    diagnostic = str(error.value)
    assert "untrusted-secret" not in diagnostic
    assert "another-secret" not in diagnostic
    assert "[output omitted: 2 lines]" in diagnostic


def test_run_product_regression_omits_json_authorization_line(product_source: Path, tmp_path: Path) -> None:
    def failing_runner(command: tuple[str, ...], **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(command, 1, stdout='{"Authorization": "Bearer json-secret"}', stderr="")

    with pytest.raises(ProductRegressionError) as error:
        run_product_regression(product_source, tmp_path, process_factory=process_factory_from_runner(failing_runner))

    diagnostic = str(error.value)
    assert "json-secret" not in diagnostic
    assert "[output omitted: 1 lines]" in diagnostic


@pytest.mark.parametrize(
    "line",
    [
        "FAILED top-secret",
        'FAILED {"Authorization": "Bearer json-secret"}',
        "FAILURE: top-secret",
        "Execution failed for task top-secret",
        "at top-secret",
        "Secret.kt:1 top-secret",
    ],
)
def test_run_product_regression_omits_unstructured_failed_line(
    product_source: Path,
    tmp_path: Path,
    line: str,
) -> None:
    def failing_runner(command: tuple[str, ...], **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(command, 1, stdout=line, stderr="")

    with pytest.raises(ProductRegressionError) as error:
        run_product_regression(product_source, tmp_path, process_factory=process_factory_from_runner(failing_runner))

    diagnostic = str(error.value)
    assert line not in diagnostic
    assert "top-secret" not in diagnostic
    assert "json-secret" not in diagnostic
    assert "[output omitted: 1 lines]" in diagnostic


def test_run_product_regression_summarizes_structured_junit_failure(product_source: Path, tmp_path: Path) -> None:
    line = "example.RegressionTest > refresh succeeds FAILED"

    def failing_runner(command: tuple[str, ...], **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(command, 1, stdout=line, stderr="")

    with pytest.raises(ProductRegressionError) as error:
        run_product_regression(product_source, tmp_path, process_factory=process_factory_from_runner(failing_runner))

    diagnostic = str(error.value)
    assert "Product regression failed (1)" in diagnostic
    assert "[output omitted: 1 lines]" in diagnostic
    assert line not in diagnostic


def test_run_product_regression_limits_diagnostic_to_last_80_lines(product_source: Path, tmp_path: Path) -> None:
    stdout = "\n".join(
        ("untrusted line", *(f"at example.RegressionTest.test(RegressionTest.kt:{index})" for index in range(82)))
    )

    def failing_runner(command: tuple[str, ...], **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(command, 1, stdout=stdout, stderr="")

    with pytest.raises(ProductRegressionError) as error:
        run_product_regression(product_source, tmp_path, process_factory=process_factory_from_runner(failing_runner))

    diagnostic = str(error.value)
    lines = diagnostic.splitlines()[1:]
    assert lines == ["[output omitted: 83 lines]"]


def test_run_product_regression_reports_timeout(product_source: Path, tmp_path: Path) -> None:
    process = FakeProcess(
        -9,
        stdout="partial timeout-secret",
        stderr="Authorization: Bearer test-token",
        pid=9876,
        times_out=True,
    )
    cleaned_pids: list[int] = []

    with pytest.raises(ProductRegressionError, match="timed out") as error:
        run_product_regression(
            product_source,
            tmp_path,
            timeout_seconds=10,
            process_factory=lambda *args, **kwargs: process,
            tree_terminator=cleaned_pids.append,
        )

    diagnostic = str(error.value)
    assert cleaned_pids == [9876]
    assert process.communicate_calls == 2
    assert "timeout-secret" not in diagnostic
    assert "timeout-token" not in diagnostic
    assert "[output omitted: 2 lines]" in diagnostic


def test_run_product_regression_bounds_cleanup_when_tree_terminator_raises(
    product_source: Path,
    tmp_path: Path,
) -> None:
    process = FakeProcess(-9, pid=2468, timeout_count=1)

    def failing_terminator(pid: int) -> None:
        assert pid == 2468
        raise RuntimeError("tree cleanup failed")

    with pytest.raises(ProductRegressionError, match="cleanup failed"):
        run_product_regression(
            product_source,
            tmp_path,
            timeout_seconds=10,
            process_factory=lambda *args, **kwargs: process,
            tree_terminator=failing_terminator,
        )

    assert process.kill_calls == 1
    assert process.communicate_timeouts == [10, 5]


def test_run_product_regression_kills_root_when_tree_cleanup_does_not_finish(
    product_source: Path,
    tmp_path: Path,
) -> None:
    process = FakeProcess(-9, pid=1357, timeout_count=2)
    cleaned_pids: list[int] = []

    with pytest.raises(ProductRegressionError, match="timed out"):
        run_product_regression(
            product_source,
            tmp_path,
            timeout_seconds=10,
            process_factory=lambda *args, **kwargs: process,
            tree_terminator=cleaned_pids.append,
        )

    assert cleaned_pids == [1357]
    assert process.kill_calls == 1
    assert process.communicate_timeouts == [10, 5, 5]


def test_run_product_regression_fails_closed_when_root_cannot_be_reaped(
    product_source: Path,
    tmp_path: Path,
) -> None:
    process = FakeProcess(-9, timeout_count=3)

    with pytest.raises(ProductRegressionError, match="cleanup failed") as error:
        run_product_regression(
            product_source,
            tmp_path,
            timeout_seconds=10,
            process_factory=lambda *args, **kwargs: process,
            tree_terminator=lambda pid: None,
        )

    assert process.kill_calls == 1
    assert process.communicate_timeouts == [10, 5, 5]
    assert "gradlew" not in str(error.value)

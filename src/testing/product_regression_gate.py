"""Подготовка изолированного запуска продуктовых регрессионных тестов."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol
from typing import cast


@dataclass(frozen=True)
class ProductTestSelection:
    """Описание одного функционального этапа product regression gate."""

    stage: str
    gradle_selector: str
    relative_source: Path


PRODUCT_TEST_SELECTIONS = (
    ProductTestSelection(
        "active taxpayer refresh",
        "*.FakturaActiveTaxpayersRefreshServiceTest",
        Path(
            "src/test/kotlin/se/exampleorg/ausn/dbointegration/tests/"
            "faktura/taxpayers/FakturaActiveTaxpayersRefreshServiceTest.kt"
        ),
    ),
    ProductTestSelection(
        "Faktura taxpayer publishing",
        "*.FakturaTaxpayersPublishServiceTest",
        Path(
            "src/test/kotlin/se/exampleorg/ausn/dbointegration/tests/"
            "faktura/taxpayers/FakturaTaxpayersPublishServiceTest.kt"
        ),
    ),
    ProductTestSelection(
        "core taxpayer publishing",
        "*.TaxpayersOnDboChunkedJobTest",
        Path(
            "src/test/kotlin/se/exampleorg/ausn/dbointegration/tests/faktura/taxpayers/TaxpayersOnDboChunkedJobTest.kt"
        ),
    ),
    ProductTestSelection(
        "Faktura operation fetching",
        "*.FakturaOperationFetchTest",
        Path(
            "src/test/kotlin/se/exampleorg/ausn/dbointegration/tests/faktura/operations/FakturaOperationFetchTest.kt"
        ),
    ),
    ProductTestSelection(
        "Faktura operation publishing",
        "*.FakturaOperationFlowTest",
        Path("src/test/kotlin/se/exampleorg/ausn/dbointegration/tests/faktura/operations/FakturaOperationFlowTest.kt"),
    ),
    ProductTestSelection(
        "individual account classification",
        "*.IndividualAccountNumberClassifierTest",
        Path(
            "src/test/kotlin/se/exampleorg/ausn/dbointegration/integrations/"
            "faktura/service/operations/IndividualAccountNumberClassifierTest.kt"
        ),
    ),
    ProductTestSelection(
        "Faktura operation mapping",
        "*.FakturaOperationMappingTest",
        Path(
            "src/test/kotlin/se/exampleorg/ausn/dbointegration/tests/faktura/operations/FakturaOperationMappingTest.kt"
        ),
    ),
)

IGNORED_PRODUCT_PATHS = {".git", ".gradle", ".idea", "build"}
CLEANUP_GRACE_SECONDS = 5
ACTIVE_TAXPAYER_REFRESH_CRON_PROPERTY = "jobs.faktura-refresh-active-taxpayers.cron"
ACTIVE_TAXPAYER_REFRESH_SCHEDULED = '@Scheduled(cron = "\\${jobs.faktura-refresh-active-taxpayers.cron}")'
PRODUCT_REFRESH_JOB = Path(
    "src/main/kotlin/se/exampleorg/ausn/dbointegration/integrations/"
    "faktura/service/taxpayers/FakturaActiveTaxpayersRefreshJob.kt"
)


@dataclass(frozen=True)
class ProductRegressionResult:
    """Результат изолированного запуска product regression."""

    command: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str


class ProductRegressionError(RuntimeError):
    """Ошибка выполнения product regression."""


class ManagedProcess(Protocol):
    pid: int
    returncode: int | None

    def communicate(self, timeout: int | None = None) -> tuple[str, str]: ...

    def kill(self) -> None: ...


ProcessFactory = Callable[..., ManagedProcess]
TreeTerminator = Callable[[int], None]


def validate_product_source(source: Path) -> None:
    """Проверить необходимые файлы исходного product-репозитория."""
    required = (
        source / "gradlew.bat",
        *(source / item.relative_source for item in PRODUCT_TEST_SELECTIONS),
    )
    missing = [path for path in required if not path.is_file()]
    if missing:
        raise FileNotFoundError("Missing product regression inputs: " + ", ".join(map(str, missing)))


def _yaml_mapping_value(source: str, path: tuple[str, ...]) -> str:
    """Извлечь значение конкретного пути из YAML mapping с двухпробельными отступами."""
    lines = source.splitlines()
    start = 0
    end = len(lines)
    indent = 0

    for index, key in enumerate(path):
        prefix = " " * indent + f"{key}:"
        matched = next(
            (line_number for line_number in range(start, end) if lines[line_number].startswith(prefix)),
            None,
        )
        assert matched is not None, f"Expected YAML property {'.'.join(path[: index + 1])}"

        value = lines[matched].removeprefix(prefix).strip()
        if index == len(path) - 1:
            return value

        start = matched + 1
        end = next(
            (
                line_number
                for line_number in range(start, end)
                if lines[line_number].strip() and len(lines[line_number]) - len(lines[line_number].lstrip()) <= indent
            ),
            end,
        )
        indent += 2

    raise AssertionError(f"Expected YAML property {'.'.join(path)}")


def assert_daily_refresh_configuration(source: Path) -> None:
    """Проверить статические свидетельства ежедневного обновления налогоплательщиков."""
    application = (source / "src/main/resources/application.yml").read_text(encoding="utf-8")
    job = (source / PRODUCT_REFRESH_JOB).read_text(encoding="utf-8")
    cron = _yaml_mapping_value(
        application,
        ("jobs", "faktura-refresh-active-taxpayers", "cron"),
    )

    assert "0 30 0 * * *" in cron, "Expected daily cron for active taxpayer refresh"
    assert ACTIVE_TAXPAYER_REFRESH_SCHEDULED in job, (
        f"Expected Scheduled property {ACTIVE_TAXPAYER_REFRESH_CRON_PROPERTY} on active taxpayer refresh job"
    )
    assert "@SchedulerLock" in job, "Expected @SchedulerLock on active taxpayer refresh job"


def copy_product_source(source: Path, destination: Path) -> Path:
    """Создать временную копию исходников без репозиторного и build-состояния."""
    validate_product_source(source)
    return Path(
        shutil.copytree(
            source,
            destination,
            ignore=shutil.ignore_patterns(*IGNORED_PRODUCT_PATHS),
        )
    )


def build_gradle_command(workspace: Path) -> tuple[str, ...]:
    """Собрать Gradle-команду с полным утверждённым набором тестов."""
    command = [str(workspace / "gradlew.bat"), "test", "--no-daemon"]
    for selection in PRODUCT_TEST_SELECTIONS:
        command.extend(("--tests", selection.gradle_selector))
    return tuple(command)


def _as_text(value: str | bytes | None) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value or ""


def _diagnostic_summary(stdout: str | bytes | None, stderr: str | bytes | None) -> str:
    line_count = len("\n".join((_as_text(stdout), _as_text(stderr))).splitlines())
    if line_count:
        return f"[output omitted: {line_count} lines]"
    return ""


def terminate_process_tree(pid: int) -> None:
    """Завершить дерево процесса строго по PID/группе созданного процесса."""
    if pid <= 0:
        raise ValueError("Process PID must be positive")
    if os.name == "nt":
        taskkill = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32" / "taskkill.exe"
        completed = subprocess.run(  # noqa: S603 - fixed executable and validated numeric PID
            (str(taskkill), "/PID", str(pid), "/T", "/F"),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if completed.returncode != 0:
            raise RuntimeError(f"taskkill failed for PID {pid} with code {completed.returncode}")
        return
    killpg = getattr(os, "killpg", None)
    sigkill = getattr(signal, "SIGKILL", None)
    if killpg is None or sigkill is None:
        raise RuntimeError("POSIX process-group termination is unavailable")
    killpg(pid, sigkill)


def _kill_root_and_reap(process: ManagedProcess) -> tuple[str, str]:
    try:
        process.kill()
        return process.communicate(timeout=CLEANUP_GRACE_SECONDS)
    except Exception as error:
        raise ProductRegressionError("Product regression timed out; process cleanup failed") from error


def run_product_regression(
    source: Path,
    temporary_root: Path,
    timeout_seconds: int = 900,
    process_factory: ProcessFactory | None = None,
    tree_terminator: TreeTerminator = terminate_process_tree,
) -> ProductRegressionResult:
    """Запустить product regression в изолированной временной копии исходников."""
    workspace = copy_product_source(source, temporary_root / "product")
    gradle_home = temporary_root / "gradle-home"
    gradle_home.mkdir()
    command = build_gradle_command(workspace)
    env = {**os.environ, "GRADLE_USER_HOME": str(gradle_home)}
    factory = process_factory or cast(ProcessFactory, subprocess.Popen)
    process_options: dict[str, object] = {
        "cwd": workspace,
        "env": env,
        "text": True,
        "stdout": subprocess.PIPE,
        "stderr": subprocess.PIPE,
    }
    if os.name == "nt":
        process_options["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    else:
        process_options["start_new_session"] = True
    process = factory(command, **process_options)
    try:
        stdout, stderr = process.communicate(timeout=timeout_seconds)
    except subprocess.TimeoutExpired as error:
        try:
            tree_terminator(process.pid)
        except Exception as cleanup_error:
            _kill_root_and_reap(process)
            raise ProductRegressionError("Product regression timed out; process cleanup failed") from cleanup_error
        try:
            stdout, stderr = process.communicate(timeout=CLEANUP_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            stdout, stderr = _kill_root_and_reap(process)
        diagnostic = _diagnostic_summary(stdout, stderr)
        message = f"Product regression timed out after {timeout_seconds}s"
        if diagnostic:
            message += f"\n{diagnostic}"
        raise ProductRegressionError(message) from error
    if process.returncode is None:
        raise RuntimeError("Product regression process did not report a return code")
    return _product_regression_result(command, process.returncode, stdout, stderr)


def _product_regression_result(
    command: tuple[str, ...], returncode: int, stdout: str, stderr: str
) -> ProductRegressionResult:
    result = ProductRegressionResult(command, returncode, stdout, stderr)
    if result.returncode != 0:
        diagnostic = _diagnostic_summary(result.stdout, result.stderr)
        message = f"Product regression failed ({result.returncode})"
        if diagnostic:
            message += f"\n{diagnostic}"
        raise ProductRegressionError(message)
    return result

"""Fixtures для Characterization Tests (Golden Master)."""

import json
import os
from collections.abc import Generator
from pathlib import Path

import httpx
import pytest


SNAPSHOTS_DIR = Path(__file__).parent / "snapshots"
MANAGED_CHARACTERIZATION_ENV = "AUSN_QA_RUN_MANAGED_CHARACTERIZATION"
MANAGED_CHARACTERIZATION_SKIP_REASON = (
    "managed characterization mutates shared QA state; opt in with "
    "--run-managed-characterization or AUSN_QA_RUN_MANAGED_CHARACTERIZATION=true"
)


def pytest_addoption(parser: pytest.Parser) -> None:
    """Добавить флаг явного обновления snapshot baseline."""
    parser.addoption(
        "--update-snapshots",
        action="store_true",
        default=False,
        help="Update characterization JSON snapshots explicitly.",
    )
    getgroup = getattr(parser, "getgroup", None)
    if getgroup is not None:
        getgroup("managed characterization").addoption(
            "--run-managed-characterization",
            action="store_true",
            default=False,
            help="Run characterization tests that mutate shared QA state.",
        )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Skip shared-state mutations unless the operator explicitly opts in."""
    cli_enabled = bool(config.getoption("--run-managed-characterization"))
    env_enabled = os.getenv(MANAGED_CHARACTERIZATION_ENV, "").strip().lower() == "true"
    if cli_enabled or env_enabled:
        return

    skip_marker = pytest.mark.skip(reason=MANAGED_CHARACTERIZATION_SKIP_REASON)
    for item in items:
        if "managed_characterization" in item.keywords:
            item.add_marker(skip_marker)


@pytest.fixture
def update_snapshots(request: pytest.FixtureRequest) -> bool:
    """Возвращает режим явного обновления snapshot baseline."""
    return bool(request.config.getoption("--update-snapshots"))


@pytest.fixture(scope="session")
def base_url() -> str:
    """Базовый URL API."""
    return os.getenv("AUSN_BASE_URL", "http://127.0.0.1:7001")


@pytest.fixture(scope="session")
def auth_token() -> str:
    """Токен авторизации для зарегистрированного ИП."""
    return os.getenv("AUSN_AUTH_TOKEN", "valid_token_for_900000000031")


@pytest.fixture(scope="session")
def auth_token_unregistered() -> str:
    """Токен для незарегистрированного НП."""
    return os.getenv("AUSN_TOKEN_UNREGISTERED", "valid_token_for_900000000008")


@pytest.fixture(scope="session")
def api_client(base_url: str, auth_token: str) -> Generator[httpx.Client, None, None]:
    """HTTP клиент с авторизацией."""
    client = httpx.Client(
        base_url=base_url,
        headers={"Authorization": f"Bearer {auth_token}"},
        timeout=30.0,
    )
    try:
        yield client
    finally:
        client.close()


@pytest.fixture(scope="session")
def api_client_unregistered(base_url: str, auth_token_unregistered: str) -> Generator[httpx.Client, None, None]:
    """HTTP клиент для незарегистрированного НП."""
    client = httpx.Client(
        base_url=base_url,
        headers={"Authorization": f"Bearer {auth_token_unregistered}"},
        timeout=30.0,
    )
    try:
        yield client
    finally:
        client.close()


def normalize_response_for_comparison(data: dict | list, exclude_fields: set[str] | None = None) -> dict | list:
    """Нормализовать ответ для сравнения (исключить изменчивые поля).

    Исключает:
    - Временные метки (receivedAt, dateChange, statusChangedDate, timestamp)
    - UUID (id, requestId, reportId)
    - Пагинацию (currentPage может меняться)
    - Контактные данные (phone, email — могут меняться другими тестами)
    """
    if exclude_fields is None:
        exclude_fields = set()

    # Поля которые всегда исключаются при сравнении
    always_exclude = {
        "timestamp",
        "requestId",  # Error responses
        "receivedAt",
        "dateChange",
        "statusChangedDate",
        "contactPersonInfoUpdateTime",  # Timestamps
        "reportId",  # UUID генерируется каждый раз заново
        "phone",
        "email",
        "contactPersonInfoUpdateStatus",  # Могут меняться другими тестами
    }

    combined_exclude = exclude_fields | always_exclude

    if isinstance(data, dict):
        result = {}
        for key, value in data.items():
            if key in combined_exclude:
                continue
            # Рекурсивно для вложенных структур
            if isinstance(value, (dict, list)):
                result[key] = normalize_response_for_comparison(value, combined_exclude)
            else:
                result[key] = value
        return result
    if isinstance(data, list):
        return [normalize_response_for_comparison(item, combined_exclude) for item in data]
    return data


def assert_snapshot_matches(actual: dict, snapshot_name: str, update: bool = False):
    """Проверить соответствие snapshot или явно обновить baseline."""
    snapshot_file = SNAPSHOTS_DIR / f"{snapshot_name}.json"

    # Нормализовать для сравнения
    actual_normalized = normalize_response_for_comparison(actual)

    if update:
        # Создать/обновить snapshot только в явном режиме
        SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        with open(snapshot_file, "w", encoding="utf-8") as f:
            json.dump(actual_normalized, f, ensure_ascii=False, indent=2)
        return True

    if not snapshot_file.exists():
        raise AssertionError(f"Snapshot does not exist: {snapshot_name}")

    # Загрузить baseline
    with open(snapshot_file, encoding="utf-8") as f:
        expected = json.load(f)

    # Сравнить
    if actual_normalized != expected:
        # Найти различия
        diff = _find_differences(expected, actual_normalized, snapshot_name)
        raise AssertionError(f"Snapshot mismatch for {snapshot_name}:\n{diff}")

    return True


def _find_differences(expected: dict, actual: dict, prefix: str = "") -> str:
    """Найти различия между expected и actual."""
    diffs = []

    if isinstance(expected, dict) and isinstance(actual, dict):
        all_keys = set(expected.keys()) | set(actual.keys())
        for key in all_keys:
            path = f"{prefix}.{key}" if prefix else key
            if key not in expected:
                diffs.append(f"  + NEW FIELD: {path} = {actual[key]}")
            elif key not in actual:
                diffs.append(f"  - MISSING FIELD: {path} (expected: {expected[key]})")
            elif expected[key] != actual[key]:
                if isinstance(expected[key], (dict, list)):
                    diffs.extend(_find_differences(expected[key], actual[key], path).split("\n"))
                else:
                    diffs.append(f"  ~ CHANGED: {path}: {expected[key]} → {actual[key]}")

    return "\n".join(diffs[:20])  # Показать первые 20 различий

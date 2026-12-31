# AUSN QA Codebase Remediation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Устранить найденные в полном ревью ложноположительные тесты, утечки секретов, ошибки генераторов и lifecycle ресурсов, после чего закрепить исправления обязательным quality gate.

**Architecture:** Исправления выполняются независимыми вертикальными задачами: сначала безопасность и достоверность Kafka-оракула, затем тестовые данные и lifecycle клиентов, после этого API/characterization-тесты и инфраструктурные проверки. Каждый этап начинается с теста, воспроизводящего дефект, и заканчивается отдельным коммитом и review gate.

**Tech Stack:** Python 3.12, pytest 9, httpx, SQLAlchemy 2, Pydantic 2, Ruff, mypy, Postman/Newman, PowerShell/Git hooks.

## Global Constraints

- Не запускать изменяющие стенд тесты без явного разрешения владельца окружения.
- Не выводить значения токенов, паролей и client secrets в терминал, Allure или Git diff.
- Не откатывать текущие незакоммиченные изменения в `src/utils/admin_auth.py`, `tests/conftest.py`, `tests/unit/test_admin_auth*.py` и `mypy.ini`.
- Для каждого исправления соблюдать red-green-refactor: сначала падающий тест, затем минимальная реализация.
- Каждый task завершается отдельным коммитом; security rotation и переписывание истории Git выполняются отдельной согласованной операцией.
- `pytest -n` разрешается только для тестов, не изменяющих общие данные стенда.
- Полный интеграционный прогон выполняется после исправления ownership/cleanup и только на выделенном тестовом окружении.

---

## Карта изменений

| Область | Основные файлы | Ответственность |
|---|---|---|
| Secrets | Postman environment JSON, Graylog scripts, `.gitignore` | Отсутствие credentials в Git и временных артефактах |
| Kafka oracle | `src/clients/kafka.py`, `tests/unit/test_kafka_categorizer_client.py` | Результат содержит только фактические данные |
| Kafka topics | `tests/kafka/topics/test_topics_integration.py` | Проверка полного input-to-output workflow |
| Test data | `src/utils/generators.py`, `tests/unit/test_generators.py` | Валидные ИНН и относительные даты |
| Resource lifecycle | Kafka/HTTP/DB clients and fixtures | Закрытие HTTP и SQLAlchemy ресурсов |
| Snapshots | `tests/characterization/conftest.py` and golden-master tests | Baseline изменяется только явным флагом |
| Data ownership | Characterization/UC24 tests | Собственные данные и гарантированный cleanup |
| API assertions | message requests, tooling, profile tests | Ни один сценарий не проходит без проверки результата |
| Quality gates | Ruff, audit gate, hooks, CI | Ошибки и secrets блокируют интеграцию |

---

### Task 1: Удалить секреты из отслеживаемых файлов

**Files:**
- Modify: `postman/AUSN_Full_Test_Environment.postman_environment.json`
- Modify: `postman/environments/AUSN_Full_Test_Environment.postman_environment.json`
- Modify: `scripts/create_graylog_dashboard.py`
- Modify: `scripts/tools/import_dashboard_to_graylog.py`
- Modify: `scripts/run_manual_postman_collections.py`
- Modify: `.gitignore`
- Create: `tests/static/test_no_tracked_secrets.py`

**Interfaces:**
- Consumes: environment variables `GRAYLOG_URL`, `GRAYLOG_USERNAME`, `GRAYLOG_PASSWORD`, `ADMIN_AUTH_*`.
- Produces: `require_env(name: str) -> str` for fail-fast configuration and a temporary Postman environment lifecycle.

- [ ] **Step 1: Ротировать credentials вне Git**

  Ротировать admin password/client secret и Graylog password в соответствующих сервисах. Не помещать новые значения в командную строку или план. Зафиксировать идентификатор заявки/операции ротации в закрытой системе управления задачами.

- [ ] **Step 2: Написать статический тест, запрещающий непустые secrets**

```python
import json
from pathlib import Path


SECRET_KEYS = {
    "admin_auth_client_secret",
    "admin_auth_password",
    "admin_auth_token",
    "graylog_password",
}


def test_tracked_postman_environments_do_not_contain_secrets() -> None:
    root = Path(__file__).parents[2]
    files = [
        root / "postman/AUSN_Full_Test_Environment.postman_environment.json",
        root / "postman/environments/AUSN_Full_Test_Environment.postman_environment.json",
    ]
    exposed: list[str] = []
    for path in files:
        payload = json.loads(path.read_text(encoding="utf-8"))
        for item in payload.get("values", []):
            if item.get("key") in SECRET_KEYS and str(item.get("value", "")).strip():
                exposed.append(f"{path.name}:{item['key']}")
    assert not exposed, f"Tracked secrets found: {exposed}"
```

- [ ] **Step 3: Запустить тест и подтвердить красную фазу**

  Run: `.venv\Scripts\python.exe -m pytest tests\static\test_no_tracked_secrets.py -q`

  Expected: FAIL со списком ключей, но без их значений.

- [ ] **Step 4: Очистить Postman environments**

  Для ключей `auth_token*`, `admin_auth_client_secret`, `admin_auth_username`, `admin_auth_password` и `admin_auth_token` установить `"value": ""`. Оставить URL и provider только если они не являются секретами. Обе отслеживаемые копии должны стать идентичными.

- [ ] **Step 5: Убрать credential defaults из Graylog scripts**

```python
def require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Required environment variable is not set: {name}")
    return value


GRAYLOG_URL = require_env("GRAYLOG_URL").rstrip("/")
GRAYLOG_USERNAME = require_env("GRAYLOG_USERNAME")
GRAYLOG_PASSWORD = require_env("GRAYLOG_PASSWORD")
```

  Не принимать пароль через CLI argument. Если интерактивный режим необходим, использовать `getpass.getpass()`.

- [ ] **Step 6: Сделать runtime Postman environment временным**

```python
from tempfile import TemporaryDirectory


with TemporaryDirectory(prefix="ausn-postman-") as directory:
    runtime_environment = Path(directory) / "runtime-environment.json"
    runtime_environment.write_text(json.dumps(payload), encoding="utf-8")
    return run_collection(collection, runtime_environment, report_dir)
```

  Удалить запись токена в `.reports/runtime-environment.postman_environment.json`.

- [ ] **Step 7: Проверить отсутствие secrets**

  Run: `.venv\Scripts\python.exe -m pytest tests\static\test_no_tracked_secrets.py -q`

  Expected: PASS.

  Run: `rg -n "admin_auth_client_secret|admin_auth_password|GRAYLOG_PASSWORD" postman scripts -g "*.json" -g "*.py"`

  Expected: только пустые/template значения и обращения к environment variables.

- [ ] **Step 8: Commit**

```bash
git add postman scripts .gitignore tests/static/test_no_tracked_secrets.py
git commit -m "security: remove tracked test credentials"
```

  Переписывание Git history выполнять после review отдельной согласованной операцией (`git filter-repo`) с последующей принудительной сменой всех уже опубликованных credentials.

---

### Task 2: Исправить самоподтверждающийся Kafka oracle

**Files:**
- Modify: `src/clients/kafka.py:350-382`
- Modify: `tests/unit/test_kafka_categorizer_client.py`
- Review consumers: `tests/kafka/categorizer/*.py`

**Interfaces:**
- Consumes: фактические строки `ausn-core.operations` и `front-module.operations_buffer`.
- Produces: `_front_module_result_from_row(row, operation_ids) -> dict[str, Any]`, где `ruleName` никогда не формируется из test expectation.

- [ ] **Step 1: Заменить существующий ошибочный unit-тест**

```python
def test_front_module_result_does_not_invent_rule_name() -> None:
    result = KafkaCategorizerClient._front_module_result_from_row(
        row={"status": "SUCCESS", "markup_items": [{"taxBaseCode": "A", "taxBaseAmount": 10}]},
        operation_ids=["operation-1"],
    )
    assert result["ruleName"] is None
    assert result["ruleNameSource"] is None
    assert result["markupItems"] == [{"taxBaseCode": "A", "taxBaseAmount": 10}]
```

- [ ] **Step 2: Подтвердить красную фазу**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_kafka_categorizer_client.py::test_front_module_result_does_not_invent_rule_name -q`

  Expected: FAIL, потому что helper требует `expected_rule` и возвращает его.

- [ ] **Step 3: Удалить expectation из результата**

```python
@staticmethod
def _front_module_result_from_row(
    row: Any,
    operation_ids: Sequence[str],
) -> dict[str, Any]:
    markup_items = KafkaCategorizerClient._normalize_markup_items(row.get("markup_items", []))
    return {
        "found": True,
        "ruleName": None,
        "ruleNameSource": None,
        "source": "front-module",
        "status": row.get("status"),
        "markupItems": markup_items,
        "operationId": operation_ids[0] if operation_ids else row.get("operation_id") or row.get("trace_id"),
    }
```

- [ ] **Step 4: Запретить fallback для проверки конкретного rule**

  В `find_categorized_result()` возвращать front-module fallback только при `expected_rule is None`. Если ожидается конкретное правило, продолжать polling фактической записи `ausn-core`; по timeout возвращать `None`.

```python
if buffer_row and expected_rule is None:
    return self._front_module_result_from_row(
        row=buffer_row._mapping,
        operation_ids=operation_ids,
    )
```

- [ ] **Step 5: Добавить regression test для timeout/fallback**

  Подменить DB sessions fake-объектами: core не возвращает строку, front возвращает markup, `expected_rule="EXPECTED"`. Проверить, что helper не возвращает `ruleName="EXPECTED"` и завершает поиск `None`.

- [ ] **Step 6: Запустить unit tests**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_kafka_categorizer_client.py -q`

  Expected: PASS.

- [ ] **Step 7: Найти зависящие от ложного oracle assertions**

  Run: `rg -n "result\[.ruleName.\]|expected_rule=" tests\kafka -g "*.py"`

  Для positive tests оставить проверку `ruleName` только при источнике `ausn-core`. Для front-module сценариев проверять точный `markupItems`/`taxBaseCode`, а не ожидаемое имя правила.

- [ ] **Step 8: Commit**

```bash
git add src/clients/kafka.py tests/unit/test_kafka_categorizer_client.py tests/kafka/categorizer
git commit -m "fix: use factual Kafka categorization results"
```

---

### Task 3: Проверять полный Kafka input-to-output workflow

**Files:**
- Modify: `src/clients/kafka.py`
- Modify: `tests/kafka/topics/test_topics_integration.py`
- Test: `tests/unit/test_kafka_categorizer_client.py`

**Interfaces:**
- Produces: `wait_for_topic_message(topic: str, correlation_ids: Sequence[str], timeout: float) -> dict[str, Any] | None` and `extract_message_body(message: dict[str, Any]) -> dict[str, Any]`.

- [ ] **Step 1: Написать unit-тест polling helper**

```python
def test_wait_for_topic_message_returns_correlated_message(monkeypatch) -> None:
    client = object.__new__(KafkaCategorizerClient)
    client.poll_interval = 0.0
    monkeypatch.setattr(
        client,
        "read_messages",
        lambda **_: [{"value": {"body": {"id": "request-42", "status": "SUCCESS"}}}],
    )
    result = client.wait_for_topic_message("topic-out", ["request-42"], timeout=0.1)
    assert result is not None
    assert result["value"]["body"]["id"] == "request-42"
```

- [ ] **Step 2: Подтвердить красную фазу**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_kafka_categorizer_client.py::test_wait_for_topic_message_returns_correlated_message -q`

  Expected: FAIL с отсутствующим методом.

- [ ] **Step 3: Реализовать bounded polling**

  Использовать `time.monotonic()`, декодировать payload через новый helper и сравнивать все идентификаторы из body (`id`, `traceId`, `operationDocId`, `operationIdempotencyKey`). Не использовать фиксированный `sleep` после timeout.

```python
@staticmethod
def extract_message_body(message: dict[str, Any]) -> dict[str, Any]:
    value = message.get("value", message)
    if isinstance(value, str):
        value = json.loads(value)
    if not isinstance(value, dict):
        return {}
    body = value.get("body", value)
    return body if isinstance(body, dict) else {}
```

- [ ] **Step 4: Переписать каждый topic test**

```python
request_id = str(uuid.uuid4())
kafka_client.send_operation(message, topic=input_topic)
result = kafka_client.wait_for_topic_message(output_topic, [request_id], timeout=30.0)
assert result is not None, f"No correlated response in {output_topic}"
body = extract_message_body(result)
assert body["id"] == request_id
assert body["status"] == "SUCCESS"
```

  Для negative case ожидать коррелированный `ERROR`/контрактный error status, а не только успешную публикацию.

- [ ] **Step 5: Локальная проверка без стенда**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_kafka_categorizer_client.py -q`

  Expected: PASS.

- [ ] **Step 6: Интеграционная проверка на выделенном окружении**

  Run after approval: `.venv\Scripts\python.exe -m pytest tests\kafka\topics\test_topics_integration.py -v`

  Expected: каждый тест подтверждает output-topic; отсутствие consumer response приводит к FAIL.

- [ ] **Step 7: Commit**

```bash
git add src/clients/kafka.py tests/unit/test_kafka_categorizer_client.py tests/kafka/topics/test_topics_integration.py
git commit -m "test: verify Kafka output messages"
```

---

### Task 4: Исправить генераторы ИНН и относительных дат

**Files:**
- Modify: `src/utils/generators.py:50-70,228-240`
- Create: `tests/unit/test_generators.py`
- Test integration: `src/steps/data_prep.py`

**Interfaces:**
- Produces: `generate_inn_ip() -> str` длиной 12; `generate_inn_ul() -> str` длиной 10; `_parse_date("-30d") -> date`.

- [ ] **Step 1: Написать падающие тесты**

```python
from datetime import date, timedelta

from src.utils.generators import DataGenerator


def test_generate_inn_lengths_match_taxpayer_types() -> None:
    generator = DataGenerator()
    assert len(generator.generate_inn_ip()) == 12
    assert len(generator.generate_inn_ul()) == 10


def test_parse_relative_day_expression() -> None:
    generator = DataGenerator()
    assert generator._parse_date("-30d") == date.today() - timedelta(days=30)
    assert generator._parse_date("+2d") == date.today() + timedelta(days=2)
```

- [ ] **Step 2: Подтвердить красную фазу**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_generators.py -q`

  Expected: обе проверки FAIL.

- [ ] **Step 3: Исправить длины**

```python
def generate_inn_ip(self) -> str:
    return self.fake.numerify(text="############")


def generate_inn_ul(self) -> str:
    return self.fake.numerify(text="##########")
```

- [ ] **Step 4: Исправить parser**

```python
def _parse_date(self, date_str: str) -> date:
    if date_str == "today":
        return date.today()
    if len(date_str) > 2 and date_str[0] in "+-" and date_str.endswith("d"):
        days = int(date_str[1:-1])
        delta = timedelta(days=days)
        return date.today() - delta if date_str[0] == "-" else date.today() + delta
    return date.fromisoformat(date_str)
```

- [ ] **Step 5: Добавить публичный regression test**

  Создать `DataPrepSteps` с fake HTTP client и вызвать генерацию taxpayer/operation data, проверив, что относительные даты сериализуются без `ValueError`.

- [ ] **Step 6: Запустить тесты**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_generators.py tests\unit -q`

  Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add src/utils/generators.py tests/unit/test_generators.py
git commit -m "fix: generate valid taxpayer test data"
```

---

### Task 5: Закрывать все ресурсы Kafka/HTTP/DB

**Files:**
- Modify: `src/clients/kafka.py:54-70,556-564`
- Modify: `tests/unit/test_runtime_clients.py`
- Modify: `tests/unit/test_kafka_categorizer_client.py`
- Modify: `tests/api/test_profile_status_consistency.py:24-29`

**Interfaces:**
- Consumes: `settings.db_name_core`, `settings.db_name_front`.
- Produces: идемпотентный `KafkaCategorizerClient.close() -> None`.

- [ ] **Step 1: Написать lifecycle test**

```python
def test_kafka_client_close_closes_all_resources() -> None:
    client = object.__new__(KafkaCategorizerClient)
    client.client = Mock()
    client._db = Mock()
    client._front_db = Mock()
    client.close()
    client.client.close.assert_called_once_with()
    client._db.close.assert_called_once_with()
    client._front_db.close.assert_called_once_with()
```

- [ ] **Step 2: Подтвердить красную фазу**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_kafka_categorizer_client.py::test_kafka_client_close_closes_all_resources -q`

  Expected: FAIL, DB clients не закрыты.

- [ ] **Step 3: Использовать настройки имён БД**

```python
self._db = DatabaseSession(database=settings.db_name_core)
self._front_db = DatabaseSession(database=settings.db_name_front)
```

- [ ] **Step 4: Реализовать полное закрытие**

```python
def close(self) -> None:
    try:
        self.client.close()
    finally:
        self._db.close()
        self._front_db.close()
```

- [ ] **Step 5: Исправить локальную fixture профиля**

```python
@pytest.fixture
def http_client() -> Iterator[HttpClient]:
    client = HttpClient(base_url=settings.base_url, timeout=30.0)
    yield client
    client.close()
```

  Удалить hardcoded fake bearer tokens и использовать глобальные `auth_headers`/`auth_token_unregistered_ip` fixtures.

- [ ] **Step 6: Запустить unit tests**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit -q`

  Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add src/clients/kafka.py tests/unit tests/api/test_profile_status_consistency.py
git commit -m "fix: close QA client resources"
```

---

### Task 6: Сделать snapshot updates явной операцией

**Files:**
- Modify: `tests/characterization/conftest.py`
- Modify: `tests/characterization/test_golden_master_put_delete.py`
- Modify: `tests/characterization/test_golden_master_post.py`
- Create: `tests/unit/test_characterization_snapshots.py`

**Interfaces:**
- Produces: pytest option `--update-snapshots`; `assert_snapshot_matches(actual, snapshot_name, update=False)` падает при отсутствующем baseline.

- [ ] **Step 1: Написать тест отсутствующего snapshot**

```python
def test_missing_snapshot_fails_without_update(monkeypatch, tmp_path) -> None:
    from tests.characterization import conftest as snapshot_module

    monkeypatch.setattr(snapshot_module, "SNAPSHOTS_DIR", tmp_path)
    with pytest.raises(AssertionError, match="Snapshot does not exist"):
        snapshot_module.assert_snapshot_matches({"status": "new"}, "missing")
    assert not (tmp_path / "missing.json").exists()
```

- [ ] **Step 2: Подтвердить красную фазу**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_characterization_snapshots.py -q`

  Expected: FAIL, текущий helper создаёт файл.

- [ ] **Step 3: Добавить option и fixture**

```python
def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--update-snapshots",
        action="store_true",
        default=False,
        help="Create or update characterization snapshots",
    )


@pytest.fixture
def update_snapshots(request: pytest.FixtureRequest) -> bool:
    return bool(request.config.getoption("--update-snapshots"))
```

- [ ] **Step 4: Изменить helper**

```python
if not snapshot_file.exists() and not update:
    raise AssertionError(f"Snapshot does not exist: {snapshot_file}")
if update:
    SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
    snapshot_file.write_text(
        json.dumps(actual_normalized, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return True
```

- [ ] **Step 5: Удалить подавление AssertionError**

  JSON parsing оборачивать только в `except ValueError`; `assert_snapshot_matches()` вызывать после parsing block, чтобы mismatch всегда падал.

- [ ] **Step 6: Проверить оба режима**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_characterization_snapshots.py -q`

  Expected: PASS.

  Run: `.venv\Scripts\python.exe -m pytest tests\characterization --collect-only -q`

  Expected: collection PASS и отсутствие новых файлов в `git status --short`.

- [ ] **Step 7: Commit**

```bash
git add tests/characterization tests/unit/test_characterization_snapshots.py
git commit -m "fix: require explicit snapshot updates"
```

---

### Task 7: Ввести ownership и cleanup для изменяющих тестов

**Files:**
- Modify: `tests/characterization/test_golden_master_put_delete.py`
- Modify: `tests/api/test_uc24_auto_unbind.py:1520-1580`
- Create: `tests/characterization/fixtures.py` if shared ownership helpers exceed one test module

**Interfaces:**
- Produces: fixtures, которые создают уникальную сущность, yield её ID и удаляют/восстанавливают её в `finally`.

- [ ] **Step 1: Зафиксировать ownership contract**

  Каждый PUT/DELETE test должен работать только с ID, созданным в Arrange этого теста. Запрещены выборки `ORDER BY created_date DESC LIMIT 1` без test correlation marker.

- [ ] **Step 2: Создать fixture с гарантированным cleanup**

```python
@pytest.fixture
def owned_employee(http_client: httpx.Client, auth_headers: dict[str, str]) -> Iterator[str]:
    marker = f"qa-characterization-{uuid.uuid4()}"
    payload = {
        "snils": DataGenerator().generate_snils(),
        "lastName": "QA",
        "firstName": marker,
        "birthDate": "1990-01-01",
        "phone": "79990000000",
        "email": f"{marker}@example.test",
    }
    response = http_client.post("/api/v1/employee", headers=auth_headers, json=payload)
    assert response.status_code in {200, 201}
    employee_id = response.json()["id"]
    try:
        yield employee_id
    finally:
        cleanup = http_client.delete(f"/api/v1/employee/{employee_id}", headers=auth_headers)
        assert cleanup.status_code in {200, 204, 404}
```

- [ ] **Step 3: Перевести PUT/DELETE snapshots на owned IDs**

  Удалить выбор первой операции/сотрудника/PIT-отчёта. Если API не позволяет создать сущность, сохранять исходное представление и восстанавливать его в `finally`.

- [ ] **Step 4: Исправить UC24 event lifecycle**

  Сохранять созданный `event_id`, polling выполнять по этому ID через `time.monotonic()`, cleanup делать в `finally`:

```python
try:
    event_id = insert_auto_unbind_event(session, inn)
    process = wait_for_process_by_event_id(session_factory, event_id, timeout=90.0)
    assert process is not None
finally:
    delete_auto_unbind_event(session_factory, event_id)
```

- [ ] **Step 5: Удалить фиксированный `sleep(60)`**

  Poll interval: 1 second. Timeout: 90 seconds. Timeout должен завершаться `pytest.fail()` с `event_id`, не skip.

- [ ] **Step 6: Добавить unit test cleanup при assertion failure**

  Подменить insert/wait/delete fakes и доказать, что delete вызывается при исключении из wait/assertion.

- [ ] **Step 7: Проверить collection и targeted tests**

  Run: `.venv\Scripts\python.exe -m pytest tests\characterization tests\api\test_uc24_auto_unbind.py --collect-only -q`

  Expected: PASS.

  Live run выполняется только после подтверждения владельца стенда.

- [ ] **Step 8: Commit**

```bash
git add tests/characterization tests/api/test_uc24_auto_unbind.py
git commit -m "test: isolate mutable stand data"
```

---

### Task 8: Сделать message_requests tests коррелированными

**Files:**
- Modify: `tests/api/test_message_requests_response.py`
- Add tests for helpers in: `tests/unit/test_message_request_polling.py`

**Interfaces:**
- Produces: `wait_for_message_request(db, request_id: str, expected_statuses: set[str], timeout: float) -> Mapping[str, Any]`.

- [ ] **Step 1: Извлечь correlation ID из HTTP response**

  Positive request обязан вернуть `200`; получить `requestId`/`id` из response. Если endpoint возвращает другой идентификатор, использовать уникальный outer ID из request payload и искать по нему.

- [ ] **Step 2: Написать unit test polling**

  Fake DB сначала возвращает `None`, затем нужную строку. Проверить, что helper возвращает только строку с переданным ID и не принимает более новую чужую запись.

- [ ] **Step 3: Реализовать helper с monotonic timeout**

```python
deadline = time.monotonic() + timeout
while time.monotonic() < deadline:
    row = fetch_message_request(db, request_id)
    if row and str(row["status"]).upper() in expected_statuses:
        return row
    time.sleep(0.5)
pytest.fail(f"message_request {request_id} did not reach {sorted(expected_statuses)}")
```

- [ ] **Step 4: Переписать success case**

  Требовать HTTP 200, конкретную DB row, terminal `SUCCESS` и `response_body is not None`. Удалить допустимые `400/409` и `if rows:`.

- [ ] **Step 5: Переписать error case**

  Требовать контрактный HTTP status, конкретную DB row в `ERROR` и заполненный error `response_body`. Невалидный INN должен быть уникальным и коррелируемым.

- [ ] **Step 6: Проверить unit и collection**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_message_request_polling.py -q`

  Expected: PASS.

  Run: `.venv\Scripts\python.exe -m pytest tests\api\test_message_requests_response.py --collect-only -q`

  Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add tests/api/test_message_requests_response.py tests/unit/test_message_request_polling.py
git commit -m "test: correlate message request assertions"
```

**Execution report (2026-07-13):**

- Выполнено без live-прогонов и без коммита по прямому указанию пользователя.
- `tests/api/test_message_requests_response.py`:
  - discovery оставлен fail-closed: baseline снимается до `POST`, после `HTTP 200` выполняется один snapshot по exact INN, принимается только ровно один новый `message_request`;
  - `0` или `>1` новых строк завершают тест через `pytest.fail` с `Correlation gap`;
  - invalid INN теперь 12-значный, numeric, checksum-invalid и уникализируется через process-local counter, а не через маленькую UUID-усечку.
- `tests/unit/test_message_request_polling.py`:
  - добавлены unit tests на stale ignored, zero fail, multiple fail;
  - добавлена проверка, что invalid INN остаётся 12-значным, уникальным и checksum-invalid на серии значений.
- Evidence:
  - `.venv\Scripts\python.exe -m pytest tests\unit\test_message_request_polling.py -q` → `8 passed`
  - `.venv\Scripts\python.exe -m pytest tests\api\test_message_requests_response.py --collect-only -q` → `3 tests collected`
  - `.venv\Scripts\python.exe -m ruff check tests\api\test_message_requests_response.py tests\unit\test_message_request_polling.py` → `All checks passed!`
  - `.venv\Scripts\python.exe -m ruff format --check tests\api\test_message_requests_response.py tests\unit\test_message_request_polling.py` → `2 files already formatted`
  - `.venv\Scripts\python.exe -m mypy tests\api\test_message_requests_response.py tests\unit\test_message_request_polling.py` → `Success: no issues found in 2 source files`

---

### Task 9: Устранить permissive assertions и ложные skips

**Files:**
- Modify: `tests/tooling/test_tooling_controller.py`
- Modify: `tests/api/test_profile_status_consistency.py`
- Modify: `tests/api/test_uc20_tax_regime_change.py`
- Modify: `tests/api/test_uc22_permission_change.py`
- Modify other files reported by targeted permissive-status scan
- Test: `tests/unit/test_audit_gate.py`

**Interfaces:**
- Produces: scan, который запрещает positive test assertions с одновременно 2xx и 4xx/5xx.

- [ ] **Step 1: Исправить tooling success helper**

```python
def _assert_tooling_success(response: Response) -> None:
    assert response.status_code == 200, response.text[:500]
    body = response.json()
    assert isinstance(body, dict)
    assert body.get("success") is True, body
```

- [ ] **Step 2: Разделить not-deployed и service failure**

  `_skip_if_not_deployed()` разрешает skip только на 404 при подтверждённом optional endpoint. `502/503` должны приводить к FAIL.

- [ ] **Step 3: Исправить profile repeated requests**

```python
results = []
for _ in range(3):
    response = http_client.get(url="/api/v1/taxpayer", headers=auth_headers_ip)
    assert response.status_code == 200, response.text[:500]
    status = TestProfileStatusConsistency._extract_status(response.json())
    assert status is not None
    results.append(status)
assert len(results) == 3
assert len(set(results)) == 1
```

- [ ] **Step 4: Разделить UC20/UC22 positive outcomes**

  Для теста успешного создания принимать только контрактный 200/201. Сценарии duplicate/conflict и validation оформить отдельными тестами с точным 409 и 400. Не считать отсутствие корректных данных причиной расширения списка допустимых статусов.

- [ ] **Step 5: Усилить targeted scan**

  В `audit_gate.py` добавить issue для строки, содержащей `status_code in (...)`, если tuple одновременно содержит значение из диапазона 200-299 и 400-599. Исключения допускаются точечно с `# audit: allow-mixed-status <reason>`.

- [ ] **Step 6: Запустить scan и исправлять до нуля**

  Run: `.venv\Scripts\python.exe scripts\tools\audit_gate.py --quick`

  Expected: PASS, нет permissive positive assertions.

- [ ] **Step 7: Запустить targeted collection**

  Run: `.venv\Scripts\python.exe -m pytest tests\tooling\test_tooling_controller.py tests\api\test_profile_status_consistency.py tests\api\test_uc20_tax_regime_change.py tests\api\test_uc22_permission_change.py --collect-only -q`

  Expected: PASS.

- [ ] **Step 8: Commit**

```bash
git add tests/tooling tests/api scripts/tools/audit_gate.py tests/unit/test_audit_gate.py
git commit -m "test: reject permissive API outcomes"
```

---

### Task 10: Безопасный TLS и маскирование payload logs

**Files:**
- Modify: `src/config/settings.py:250-256`
- Modify: `.env.example`
- Modify: `src/clients/api.py:129-149`
- Modify: `postman/runners/run_single_collection.py`
- Modify: `postman/runners/run_all_kafka_tests.py`
- Modify: `tests/unit/test_runtime_clients.py`

**Interfaces:**
- Produces: TLS verification enabled by default; `sanitize_payload(value: Any) -> Any`.

- [ ] **Step 1: Написать тест безопасного default**

```python
def test_http_client_verifies_tls_by_default(monkeypatch) -> None:
    monkeypatch.setattr(settings, "skip_ssl_verify", False)
    assert HttpClient().verify_ssl is True
```

- [ ] **Step 2: Написать payload masking test**

```python
def test_sanitize_payload_masks_nested_secrets() -> None:
    payload = {"login": "user", "password": "secret", "nested": {"accessToken": "token"}}
    assert sanitize_payload(payload) == {
        "login": "user",
        "password": "***",
        "nested": {"accessToken": "***"},
    }
```

- [ ] **Step 3: Изменить defaults**

  `skip_ssl_verify` default и `.env.example` установить в `false`. Отключение TLS разрешать только явной environment variable для локального стенда.

- [ ] **Step 4: Реализовать recursive masking**

  Маскировать ключи `authorization`, `password`, `secret`, `token`, `x-client-data`; body logging ограничить структурированным sanitized payload. Response body не логировать целиком, если он содержит персональные данные.

- [ ] **Step 5: Удалить Newman `--insecure`**

  При необходимости добавить необязательный `NEWMAN_EXTRA_CA_CERTS`, но не глобальный bypass проверки сертификата.

- [ ] **Step 6: Запустить unit tests**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_runtime_clients.py -q`

  Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add src/config/settings.py src/clients/api.py .env.example postman/runners tests/unit/test_runtime_clients.py
git commit -m "security: verify TLS and mask payload logs"
```

---

### Task 11: Сделать quality gates обязательными и зависимости воспроизводимыми

**Files:**
- Modify: `.githooks/pre-commit`
- Modify: `scripts/tools/audit_gate.py`
- Modify: `tests/unit/test_audit_gate.py`
- Modify: `ruff.toml`
- Modify: `pyproject.toml`
- Modify: `requirements.txt`
- Create CI file matching repository platform after confirming runner (`.gitlab-ci.yml` is preferred for current GitLab workflow)

**Interfaces:**
- Produces: `audit_gate --full` запускает unit/static tests; CI блокируется на любом failed check.

- [ ] **Step 1: Добавить failing audit-gate test**

```python
def test_full_gate_runs_unit_and_static_tests() -> None:
    commands = [check.command for check in build_checks("full", Path.cwd(), "python") if check.command]
    assert (
        "python",
        "-m",
        "pytest",
        "tests/unit",
        "tests/static",
        "-q",
    ) in commands
```

- [ ] **Step 2: Подтвердить красную фазу**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit\test_audit_gate.py -q`

  Expected: FAIL, full gate содержит только collect-only.

- [ ] **Step 3: Добавить реальный test command**

```python
GateCheck(
    name="pytest unit/static",
    command=(python_executable, "-m", "pytest", "tests/unit", "tests/static", "-q"),
)
```

- [ ] **Step 4: Сделать pre-commit checks блокирующими**

  В ветках `mypy` и `ruff format --check` заменить warning continuation на `exit 1`.

- [ ] **Step 5: Вернуть security rules Ruff**

  Удалить глобальные `S105`, `S106`; убрать широкие test ignores `S501` и `S608`. Для намеренных случаев использовать точечный `# noqa: S501`/`# noqa: S608` с объяснением.

- [ ] **Step 6: Синхронизировать dependencies**

  Добавить `requests>=2.32,<3` в `pyproject.toml` и `requirements.txt`, поскольку Graylog scripts импортируют его. Сравнить оба manifests и устранить остальные расхождения. В следующем отдельном улучшении перейти на lock-файл; не смешивать migration package manager с текущим remediation.

- [ ] **Step 7: Добавить CI stages**

```yaml
stages: [validate, test]

quality:
  stage: validate
  script:
    - python -m ruff check src tests scripts
    - python -m ruff format src tests scripts --check
    - python -m mypy src tests
    - python scripts/tools/audit_gate.py --full

unit:
  stage: test
  script:
    - python -m pytest tests/unit tests/static -q --cov=src --cov-fail-under=70
```

- [ ] **Step 8: Запустить полный локальный gate**

  Run: `.venv\Scripts\python.exe scripts\tools\audit_gate.py --full`

  Expected: PASS; любое падение команды возвращает ненулевой exit code.

- [ ] **Step 9: Commit**

```bash
git add .githooks scripts/tools/audit_gate.py tests/unit/test_audit_gate.py ruff.toml pyproject.toml requirements.txt .gitlab-ci.yml
git commit -m "ci: enforce QA quality gates"
```

---

### Task 12: Финальный regression gate и controlled live run

**Files:**
- Review: полный diff всех предыдущих tasks
- No new production files expected

**Interfaces:**
- Consumes: все исправления Tasks 1-11.
- Produces: подтверждённый отчет с локальными и live результатами без secrets.

- [ ] **Step 1: Проверить diff и рабочее дерево**

  Run: `git status --short`

  Expected: только файлы текущей серии изменений; отсутствуют `.env`, runtime environments, snapshots и reports.

  Run: `git diff --check`

  Expected: exit 0.

- [ ] **Step 2: Запустить статические проверки**

  Run: `.venv\Scripts\python.exe -m ruff check src tests scripts`

  Run: `.venv\Scripts\python.exe -m ruff format src tests scripts --check`

  Run: `.venv\Scripts\python.exe -m mypy src tests`

  Expected: все команды exit 0.

- [ ] **Step 3: Запустить локальные тесты и coverage**

  Run: `.venv\Scripts\python.exe -m pytest tests\unit tests\static -q --cov=src --cov-report=term-missing --cov-fail-under=70`

  Expected: PASS и coverage не ниже 70%.

- [ ] **Step 4: Проверить collection**

  Run: `.venv\Scripts\python.exe -m pytest --collect-only -q`

  Expected: exit 0, отсутствуют unknown markers.

- [ ] **Step 5: Выполнить controlled live smoke после разрешения**

  Последовательно, без `-n`:

```bash
pytest -m critical_smoke -v
pytest tests/kafka/topics/test_topics_integration.py -v
pytest tests/api/test_message_requests_response.py -v
pytest tests/characterization -v
```

  Перед запуском подтвердить выделенное окружение и backup/cleanup policy. После запуска проверить отсутствие созданных snapshot-файлов и остаточных DB events.

- [ ] **Step 6: Провести code review**

  Проверить отдельно: отсутствие секретов, отсутствие expectation-derived actual values, наличие assertions на всех ветках, bounded polling, cleanup в `finally`, закрытие ресурсов.

- [ ] **Step 7: Финальный commit при необходимости**

```bash
git add -u
git commit -m "test: complete QA reliability remediation"
```

---

## Рекомендуемое разбиение на PR

1. **PR 1 — Security:** Tasks 1 и 10.
2. **PR 2 — Kafka reliability:** Tasks 2, 3 и 5.
3. **PR 3 — Test data and snapshots:** Tasks 4, 6 и 7.
4. **PR 4 — API assertion quality:** Tasks 8 и 9.
5. **PR 5 — Enforcement:** Tasks 11 и 12.

Каждый PR должен проходить собственные unit/static проверки. Live regression запускается после объединения PR 1-4 в интеграционной ветке.

## Definition of Done

- В tracked files и истории актуальной ветки отсутствуют действующие credentials.
- Kafka tests никогда не формируют фактический результат из `expected_rule`.
- Kafka topic tests подтверждают коррелированный output message.
- Snapshot baseline изменяется только с `--update-snapshots`.
- Изменяющие тесты используют собственные данные и cleanup.
- Positive API tests не принимают 4xx/5xx как успешный исход.
- Все polling loops ограничены timeout и привязаны к correlation ID.
- HTTP и DB ресурсы закрываются во всех fixtures/clients.
- `ruff`, format check, `mypy`, unit/static, collect-only и coverage gate проходят.
- Controlled live run завершён без остаточных данных и незапланированных файлов.

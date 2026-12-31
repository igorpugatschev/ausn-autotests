# EOM Auto-Bind Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Добавить contract-first интеграционное pytest-покрытие полного EOM Auto-Bind lifecycle без изменения production-кода и общих fixtures.

**Architecture:** Один новый модуль `tests/kafka/test_eom_auto_bind.py` работает через реальные core/front PostgreSQL fixtures и Kafka boundary. Локальные helpers владеют только синтетическими данными сценария, используют monotonic polling и удаляют записи в FK-порядке. Ledger хранит traceability, статусы запусков и document debt.

**Tech Stack:** Python 3.12, pytest, SQLAlchemy 2, Kafka/Redpanda Console client, ruff, mypy.

## Global Constraints

- Expected behavior: Confluence `195789240` и merged `ausn-core` `c8b671be`/`b56d2aa8`; спорные детали разрешены human review 29 июля 2026 года в пользу более нового GitLab-кода.
- QA-запись только в `C:\Users\qa\PycharmProjects\ausn-qa-project`.
- `C:\work\ausn` только read-only после штатной актуализации.
- Никаких push, Jira/GitLab/Confluence comments и других external-write без отдельного approval.
- Jira key запрещён в именах тестов, markers и Allure taxonomy.
- Не менять `tests/kafka/conftest.py`, общие clients, factories или pytest config.
- Каждый тест создаёт и удаляет собственные данные.

---

## File map

- Create `tests/kafka/test_eom_auto_bind.py`: DB/Kafka helpers и четыре интеграционных теста, покрывающих QL-001–QL-006.
- Modify `docs/reports/pkausn-1786-qa-loop-report.md`: перевод строк ledger по фактическим результатам.
- Keep `docs/superpowers/specs/2026-07-29-eom-auto-bind-design.md`: утверждённый дизайн.

### Task 1: Реализовать изолированные data/query/wait helpers

**Files:**
- Create: `tests/kafka/test_eom_auto_bind.py`
- Test: `tests/kafka/test_eom_auto_bind.py`

**Interfaces:**
- Consumes: `DatabaseSession`, pytest fixtures `core_db_session`, `front_db_session`, `KafkaCategorizerClient`.
- Produces: `_ScenarioIds`, `_wait_until`, `_insert_ready_core_taxpayer`, `_insert_front_taxpayer`, `_insert_event_bound`, `_insert_expired_process`, `_core_process`, `_eom_event`, `_profile`, `_front_inbox`, `_front_taxpayer`, `_cleanup_scenario`.

- [ ] **Step 1: Зафиксировать imports, markers и безопасные идентификаторы**

```python
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Any, Callable

import pytest
from sqlalchemy import text

from src.clients.database import DatabaseSession
from src.clients.kafka import KafkaCategorizerClient

pytestmark = [pytest.mark.kafka, pytest.mark.integration, pytest.mark.slow, pytest.mark.bind_partner]
POLL_TIMEOUT = 360.0
POLL_INTERVAL = 1.0
TEST_INN_PREFIX = "79"

@dataclass(frozen=True)
class _ScenarioIds:
    inn: str
    event_id: str
    confirmation_token: str
    front_taxpayer_id: str

    @classmethod
    def create(cls) -> "_ScenarioIds":
        return cls(
            inn=f"{TEST_INN_PREFIX}{uuid.uuid4().int % 10**10:010d}",
            event_id=f"qa-eom-bind-{uuid.uuid4()}",
            confirmation_token=f"qa-eom-token-{uuid.uuid4()}",
            front_taxpayer_id=str(uuid.uuid4()),
        )
```

- [ ] **Step 2: Добавить monotonic wait с диагностикой последнего безопасного snapshot**

```python
def _wait_until(
    probe: Callable[[], dict[str, Any] | None],
    condition: Callable[[dict[str, Any]], bool],
    *,
    description: str,
    timeout: float = POLL_TIMEOUT,
) -> dict[str, Any]:
    deadline = time.monotonic() + timeout
    last_snapshot: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        last_snapshot = probe()
        if last_snapshot is not None and condition(last_snapshot):
            return last_snapshot
        time.sleep(POLL_INTERVAL)
    pytest.fail(f"Не дождались {description}; последнее состояние: {last_snapshot!r}")
```

- [ ] **Step 3: Добавить SQL helpers с literal expectations**

`_insert_ready_core_taxpayer` вставляет `profiles(registration_status='AUSN_CLIENT', bind_partner_status='NOT_BIND')`, открытый `taxpayer_registry` и `taxpayers_on_dbo`. `_insert_event_bound` вставляет `eom_events(event_type='EventBound', status='NEW', archived=false, data=:jsonb)`. `_insert_front_taxpayer` создаёт строку `taxpayers` с `was_client_of_this_partner=true` и `bind_date=NULL`.

Каждая функция принимает только `DatabaseSession` и явные ids. SQL выполняется через:

```python
def _execute(db: DatabaseSession, sql: str, params: dict[str, Any]) -> None:
    with db.session() as session:
        session.execute(text(sql), params)
        session.commit()

def _fetch_one(db: DatabaseSession, sql: str, params: dict[str, Any]) -> dict[str, Any] | None:
    with db.session() as session:
        row = session.execute(text(sql), params).mappings().one_or_none()
    return dict(row) if row is not None else None
```

- [ ] **Step 4: Добавить cleanup до и после сценария**

`_cleanup_scenario` удаляет только точные `inn`, `event_id` и `front_taxpayer_id`. Порядок:

```text
front: application_history -> bind_partner_inbox -> applications -> taxpayers
core: bind_partner_process -> eom_events -> taxpayers_on_dbo -> taxpayer_registry -> profiles
```

В каждом тесте используется `try/finally`; перед insert вызывается тот же cleanup для защиты от повторного запуска.

- [ ] **Step 5: Проверить сборку helpers**

Run: `.venv\Scripts\python.exe -m pytest tests\kafka\test_eom_auto_bind.py --collect-only -q`

Expected: файл импортируется; тесты следующих tasks ещё отсутствуют или собираются по мере добавления.

- [ ] **Step 6: Запустить static gates**

Run:

```powershell
.venv\Scripts\python.exe -m ruff check tests\kafka\test_eom_auto_bind.py
.venv\Scripts\python.exe -m ruff format tests\kafka\test_eom_auto_bind.py --check
.venv\Scripts\python.exe -m mypy tests\kafka\test_eom_auto_bind.py
```

Expected: все команды exit 0.

- [ ] **Step 7: Commit**

```powershell
git add tests/kafka/test_eom_auto_bind.py
git commit -m "test(kafka): add EOM auto-bind test data helpers"
```

### Task 2: Happy path, Kafka request и token barrier (QL-001, QL-002, QL-003)

**Files:**
- Modify: `tests/kafka/test_eom_auto_bind.py`
- Modify: `docs/reports/pkausn-1786-qa-loop-report.md`

**Interfaces:**
- Consumes: helpers Task 1, `core_db_session`, `front_db_session`, `kafka_client`.
- Produces: `test_event_bound_completes_eom_auto_bind`.

- [ ] **Step 1: Написать тест до любых новых helper-изменений**

Тест создаёт два готовых EventBound с одним confirmation token и разными INN, ждёт оба процесса, проверяет request DTO через inbox `request_payload`, затем итоговые состояния.

```python
def test_event_bound_completes_eom_auto_bind(
    core_db_session: DatabaseSession,
    front_db_session: DatabaseSession,
    kafka_client: KafkaCategorizerClient,
) -> None:
    first = _ScenarioIds.create()
    second = _ScenarioIds.create()
    event_created_at = datetime.now(UTC) - timedelta(minutes=1)
    # prepare both datasets, wait first SUCCESS while second is not CONFIRMED,
    # then wait second SUCCESS and assert token-level completion invariants.
```

Обязательные literal assertions:

```python
assert process["source"] == "EOM"
assert process["eom_event_id"] == scenario.event_id
assert process["reason_code"] == "REGISTRATION"
assert process["status"] == "SUCCESS"
assert request["type"] == "BIND_PARTNER_EOM_REQUEST"
assert request["body"]["eventSource"] == "EOM"
assert request["body"]["eomToken"] == scenario.confirmation_token
assert request["body"]["eomEventId"] == scenario.event_id
assert profile["bind_partner_status"] == "BIND"
assert inbox["status"] == "SUCCESS"
assert front_taxpayer["was_client_of_this_partner"] is False
```

Если event `CONFIRMED`, обязательно `confirmed_at is not None`; до завершения обоих процессов ни один event общего token не должен быть `CONFIRMED`.

- [ ] **Step 2: Запустить targeted тест**

Run: `.venv\Scripts\python.exe -m pytest tests\kafka\test_eom_auto_bind.py::test_event_bound_completes_eom_auto_bind -v --tb=short`

Expected: PASS либо фактическое падение, которое переводится в `TESTED_FAILING` и triage до изменения assertions.

- [ ] **Step 3: Обновить ledger QL-001–QL-003 фактическим статусом и verification**

- [ ] **Step 4: Commit**

```powershell
git add tests/kafka/test_eom_auto_bind.py docs/reports/pkausn-1786-qa-loop-report.md
git commit -m "test(kafka): cover successful EOM auto-bind"
```

### Task 3: Recoverable failure, новый event_id и stale result (QL-004)

**Files:**
- Modify: `tests/kafka/test_eom_auto_bind.py`
- Modify: `docs/reports/pkausn-1786-qa-loop-report.md`

**Interfaces:**
- Consumes: core helpers Task 1.
- Produces: `test_failed_eom_result_is_retried_with_new_event_id`.

- [ ] **Step 1: Написать тест recoverable failure**

Не создавать front taxpayer. Дождаться `FAILED`, сохранить `event_id`, проверить `retry_attempts >= 1`, non-empty `last_failure_reason`, `next_retry_at`.
Точечно ускорить только созданный process:

```sql
UPDATE bind_partner_process
SET next_retry_at = NOW() - INTERVAL '1 second'
WHERE id = :process_id
  AND inn = :inn
  AND status = 'FAILED'
```

Дождаться `event_id != first_event_id`; отправить в `ausn.bind-partner.out` stale
`BIND_PARTNER_EOM_RESULT(COMPLETED)` со старым id и проверить, что текущий process
не становится `SUCCESS`.

- [ ] **Step 2: Запустить targeted тест и классифицировать результат**

Run: `.venv\Scripts\python.exe -m pytest tests\kafka\test_eom_auto_bind.py::test_failed_eom_result_is_retried_with_new_event_id -v --tb=short`

Expected: PASS; падение не исправляется до triage.

- [ ] **Step 3: Обновить QL-004 и commit**

```powershell
git add tests/kafka/test_eom_auto_bind.py docs/reports/pkausn-1786-qa-loop-report.md
git commit -m "test(kafka): cover EOM bind retry correlation"
```

### Task 4: Deadline expiry и дедупликация (QL-005–QL-006)

**Files:**
- Modify: `tests/kafka/test_eom_auto_bind.py`
- Modify: `docs/reports/pkausn-1786-qa-loop-report.md`

**Interfaces:**
- Consumes: helpers Task 1.
- Produces: `test_eom_bind_expires_after_retry_deadline`, `test_newer_event_bound_cancels_obsolete_process`.

- [ ] **Step 1: Написать deterministic expiry test**

DB-first process имеет `source='EOM'`, `status='FAILED'`, `next_retry_at < now`,
`retry_deadline_at < now`, `retry_attempts=4`. После job:

```python
assert process["status"] == "EXPIRED"
assert process["finished_at"] is not None
assert process["last_failure_reason"]
assert event["status"] == "EXPIRED"
assert event["archived"] is True
assert event["confirmed_at"] is None
assert profile["bind_partner_status"] == "NOT_BIND"
```

- [ ] **Step 2: Написать deduplication test**

Создать старый EventBound/PROCESSING и связанный process/PROCESSING, затем более
новый EventBound/NEW для того же INN. Дождаться:

```python
assert old_event["status"] == "CANCELED"
assert old_process["status"] == "CANCELED"
assert new_event["status"] == "PROCESSING"
assert new_process["eom_event_id"] == new_event_id
```

Отдельно проверить `COUNT(*) = 1` для process нового event.

- [ ] **Step 3: Запустить оба targeted теста**

```powershell
.venv\Scripts\python.exe -m pytest tests\kafka\test_eom_auto_bind.py::test_eom_bind_expires_after_retry_deadline -v --tb=short
.venv\Scripts\python.exe -m pytest tests\kafka\test_eom_auto_bind.py::test_newer_event_bound_cancels_obsolete_process -v --tb=short
```

Expected: PASS либо triage с evidence.

- [ ] **Step 4: Обновить QL-005–QL-006 и commit**

```powershell
git add tests/kafka/test_eom_auto_bind.py docs/reports/pkausn-1786-qa-loop-report.md
git commit -m "test(kafka): cover EOM bind expiry and deduplication"
```

### Task 5: Retest, quality gates и review

**Files:**
- Modify: `docs/reports/pkausn-1786-qa-loop-report.md`

- [ ] **Step 1: Полный targeted retest**

Run: `.venv\Scripts\python.exe -m pytest tests\kafka\test_eom_auto_bind.py -v --tb=short`

- [ ] **Step 2: Ближайшая Kafka-регрессия**

Run: `.venv\Scripts\python.exe -m pytest tests\kafka\test_front_taxpayer_binding_state.py -v --tb=short`

- [ ] **Step 3: Static quality gates**

```powershell
.venv\Scripts\python.exe -m ruff check tests\kafka\test_eom_auto_bind.py
.venv\Scripts\python.exe -m ruff format tests\kafka\test_eom_auto_bind.py --check
.venv\Scripts\python.exe -m mypy tests\kafka\test_eom_auto_bind.py
.venv\Scripts\python.exe -m pytest tests\kafka\test_eom_auto_bind.py --collect-only -q
```

- [ ] **Step 4: Review**

Проверить свежий diff, literal assertions, cleanup ownership, traceability,
отсутствие task key в taxonomy, секретов, raw sensitive payload и лишних Postman
артефактов. Обновить ledger до `RETESTED_PASS`, `DONE_WITH_CONCERNS` или `BLOCKED`
строго по фактическим результатам.

- [ ] **Step 5: Финальный локальный commit**

```powershell
git add tests/kafka/test_eom_auto_bind.py docs/reports/pkausn-1786-qa-loop-report.md
git commit -m "docs(qa): finalize EOM auto-bind loop ledger"
```

Push, merge в `develop`, cleanup worktree и внешние комментарии выполняются только
после отдельного approval пользователя.

# Acquiring Contract Marker Functional Taxonomy Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Убрать номер Jira-задачи из новых тестов полного маркера договора, сохранив функциональное Kafka-покрытие без изменений.

**Architecture:** Изменения ограничены существующим модулем Kafka-тестов, регистрацией pytest-маркеров и одним JSON fixture. Функциональные маркеры `kafka` и `categorizer`, payload и assertions сохраняются.

**Tech Stack:** Python 3.12, pytest, Ruff, mypy, Kafka categorizer client.

## Global Constraints

- Номер Jira-задачи не используется в pytest-маркере, имени теста, fixture или тестовых идентификаторах.
- Traceability сохраняется в QA-ledger и истории feature-ветки.
- Существующие ticket-маркеры других задач не исправляются в этой ветке.
- Push, MR и merge выполняются только после отдельного подтверждения пользователя.

---

### Task 1: Функциональное переименование тестов полного маркера договора

**Files:**
- Modify: `pytest.ini`
- Modify: `tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py`
- Rename: `tests/data/categorizer/ACQUIRING_INCOMING_4_4_1_FNS/P7_PKAUSN_1883_DOGOVORU.json` -> `tests/data/categorizer/ACQUIRING_INCOMING_4_4_1_FNS/P7_FULL_CONTRACT_MARKER.json`

**Interfaces:**
- Consumes: `_load_message(file_name: str)`, `KafkaCategorizerClient.send_and_verify(...)`, `_markup_amounts(result)`.
- Produces: два функционально именованных теста, использующих маркеры `kafka` и `categorizer`.

- [x] **Step 1: Удалить ticket-маркер из конфигурации и декораторов**

Удалить строку регистрации `pkausn_1883` из `pytest.ini` и оба декоратора `@pytest.mark.pkausn_1883`. Маркеры `@pytest.mark.kafka` и `@pytest.mark.categorizer` сохранить.

- [x] **Step 2: Переименовать тестовые функции по поведению**

```python
def test_acquiring_full_contract_marker_splits_commission_and_remainder(
    kafka_client: KafkaCategorizerClient,
    marker_variant: str,
) -> None:
    ...


def test_acquiring_contract_marker_without_commission_uses_fallback_rule(
    kafka_client: KafkaCategorizerClient,
) -> None:
    ...
```

- [x] **Step 3: Переименовать fixture и функциональные идентификаторы**

Оба вызова `_load_message` должны использовать `P7_FULL_CONTRACT_MARKER.json`. В JSON установить:

```json
{
  "id": "qa-acquiring-contract-marker",
  "traceId": "qa-acquiring-contract-marker-trace",
  "operationIdempotencyKey": "qa-acquiring-contract-marker-key",
  "operationDocId": "qa-acquiring-contract-marker-doc"
}
```

Остальные поля payload не изменять.

- [x] **Step 4: Обновить функциональное описание модуля**

Заменить формулировку `4 сценария задачи PKAUSN-1883` на `4 сценария полного маркера договора`, сохранив перечень вариантов.

- [x] **Step 5: Проверить отсутствие ticket-id в новых артефактах**

Run:

```powershell
rg -n "pkausn_1883|PKAUSN_1883|PKAUSN-1883" pytest.ini tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py tests/data/categorizer/ACQUIRING_INCOMING_4_4_1_FNS/P7_FULL_CONTRACT_MARKER.json
```

Expected: нет совпадений в изменениях полного маркера договора.

- [x] **Step 6: Выполнить статический gate**

Run:

```powershell
.venv\Scripts\python.exe -m ruff check src tests
.venv\Scripts\python.exe -m ruff format src tests --check
.venv\Scripts\python.exe -m mypy src tests
```

Expected: все команды завершаются с exit code 0.

- [x] **Step 7: Выполнить Kafka post-fix ретест по функциональным node-id**

Run оба node-id после безопасной загрузки основного `.env`:

```text
tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py::test_acquiring_full_contract_marker_splits_commission_and_remainder
tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py::test_acquiring_contract_marker_without_commission_uses_fallback_rule
```

Expected: `4 passed` с учётом трёх параметров позитивного теста.

- [x] **Step 8: Проверить diff и создать локальный коммит**

Run:

```powershell
git diff --check
git diff origin/codex/pkausn-1883-acquiring-contract-marker...HEAD
git status --short
```

Expected: только согласованные документы и функциональное переименование; assertions и ожидаемые суммы не изменены.

Commit:

```powershell
git add pytest.ini tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py tests/data/categorizer/ACQUIRING_INCOMING_4_4_1_FNS docs/superpowers
git commit -m "test: use functional taxonomy for acquiring marker coverage"
```

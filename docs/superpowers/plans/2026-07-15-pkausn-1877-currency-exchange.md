# PKAUSN-1877 Currency Exchange Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Добавить Kafka-покрытие всех новых текстовых веток валютного правила 4.15.1, guards одинакового ИНН и точной неналоговой разметки.

**Architecture:** Ветка создаётся от проверенного HEAD PKAUSN-1883. Один synthetic JSON служит базовой операцией; pytest глубоко копирует её и параметризует direction, purpose, ИНН и foreignCurrencyAmount, не создавая дублирующие payload-файлы.

**Tech Stack:** Python 3.12, pytest, Pydantic, Decimal, KafkaCategorizerClient, JSON fixtures, Allure.

## Global Constraints

- Expected behavior: Jira PKAUSN-1877 + GitLab MR !253 + `categorizer.rules` + Liquibase rule 4.15.1.
- Parent branch: проверенный `codex/pkausn-1883-acquiring-contract-marker`; PKAUSN-1882/1883 changes сохраняются.
- Разрешённая запись: QA-репозиторий; `C:\work\ausn` read-only.
- Не менять общий Kafka-клиент, Postman и product code.
- Marker: `pkausn_1877`; Kafka tests без `-n`; push запрещён.
- Negative tests не закрепляют конкретный fallback без контрактного источника.

---

### Task 1: Создать branch и реализовать RED/GREEN-покрытие

**Files:**
- Modify: `pytest.ini`
- Modify: `tests/kafka/categorizer/test_currency_exchange_incoming_outgoing_non_taxable_4_15_1.py`
- Test: same module

**Interfaces:**
- Consumes: `OperationMessage.model_validate_json`, `KafkaCategorizerClient.send_and_verify`, existing `DATA_DIR`.
- Produces: `CurrencyPositiveCase`, `POSITIVE_CASES`, helpers `_decimal`, `_load_extended_message`, `_assert_non_taxable_markup`, test `test_currency_exchange_extended_contract_pkausn_1877`.

- [ ] **Step 1: Создать stacked branch/worktree**

```powershell
git worktree add -b codex/pkausn-1877-currency-exchange C:\Users\qa\PycharmProjects\ausn-qa-project-worktrees\pkausn-1877 codex/pkausn-1883-acquiring-contract-marker
```

- [ ] **Step 2: Зарегистрировать marker**

```ini
    pkausn_1877: PKAUSN-1877 currency exchange text branches and tax base code 5
```

- [ ] **Step 3: Добавить positive matrix**

```python
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal


@dataclass(frozen=True)
class CurrencyPositiveCase:
    case_id: str
    direction: Literal["INCOMING", "OUTGOING"]
    payment_purpose: str
    foreign_currency_amount: float | None


POSITIVE_CASES = (
    CurrencyPositiveCase(
        "legacy-incoming",
        "INCOMING",
        "Исполнена заявка клиента по курсу 85.50",
        None,
    ),
    CurrencyPositiveCase(
        "legacy-outgoing",
        "OUTGOING",
        "ИСПОЛНЕНА ЗАЯВКА КЛИЕНТА ПО КУРСУ 85.50",
        123.45,
    ),
    CurrencyPositiveCase(
        "cashless-dot",
        "INCOMING",
        "Зачисление средств после покупки безнал.инвал.",
        123.45,
    ),
    CurrencyPositiveCase(
        "cashless-full",
        "OUTGOING",
        "Списание безналичной инвалюты для обязательной продажи",
        123.45,
    ),
    CurrencyPositiveCase(
        "cashless-no-dot-mixed-case",
        "INCOMING",
        "зАчИсЛеНиЕ БЕЗНАЛ ИНВАЛЮТЫ",
        123.45,
    ),
    CurrencyPositiveCase(
        "conversion-operation-order",
        "INCOMING",
        "Операция конвертации согл. поручения № QA-1",
        123.45,
    ),
    CurrencyPositiveCase(
        "conversion-disposal-outgoing",
        "OUTGOING",
        "Конвертация согл. распоряжения № QA-2",
        123.45,
    ),
)


def _decimal(value: object) -> Decimal:
    return Decimal(str(value))


def _load_extended_message() -> OperationMessage:
    data_path = DATA_DIR / "P3_PKAUSN_1877_EXTENDED.json"
    return OperationMessage.model_validate_json(data_path.read_text(encoding="utf-8"))


def _assert_non_taxable_markup(
    result: dict[str, object],
    *,
    amount: float,
    foreign_currency_amount: float | None,
) -> None:
    items = result["markupItems"]
    assert isinstance(items, list)
    assert len(items) == 1
    item = items[0]
    assert isinstance(item, dict)
    assert str(item["taxBaseCode"]) == "5"
    assert _decimal(item["taxBaseAmount"]) == _decimal(amount)
    if foreign_currency_amount is None:
        assert item["foreignCurrencyAmount"] is None
    else:
        assert _decimal(item["foreignCurrencyAmount"]) == _decimal(foreign_currency_amount)


@pytest.mark.pkausn_1877
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize("case", POSITIVE_CASES, ids=[case.case_id for case in POSITIVE_CASES])
def test_currency_exchange_extended_contract_pkausn_1877(
    kafka_client: KafkaCategorizerClient,
    case: CurrencyPositiveCase,
) -> None:
    message = _load_extended_message()
    message.body.cashFlowDirection = case.direction
    message.body.paymentPurpose = case.payment_purpose
    message.body.foreignCurrencyAmount = case.foreign_currency_amount

    result = kafka_client.send_and_verify(message=message, expected_rule=RULE_NAME, timeout=30.0)

    assert result["found"]
    assert result["ruleName"] == RULE_NAME
    _assert_non_taxable_markup(
        result,
        amount=message.body.amount,
        foreign_currency_amount=case.foreign_currency_amount,
    )
```

- [ ] **Step 4: Выполнить RED**

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m dotenv -f C:\Users\qa\PycharmProjects\ausn-qa-project\.env run -- C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest -m pkausn_1877 -v
```

Expected: 7 failures с `FileNotFoundError: P3_PKAUSN_1877_EXTENDED.json`.

#### Phase B: Добавить synthetic fixture и negative guards

**Files:**
- Create: `tests/data/categorizer/CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1/P3_PKAUSN_1877_EXTENDED.json`
- Modify: currency exchange pytest module

**Interfaces:**
- Consumes: positive helpers from Task 1.
- Produces: negative parameterization covering different INN and both missing halves of each new AND branch.

- [ ] **Step 1: Создать fixture**

```json
{
  "type": "OPERATION",
  "body": {
    "id": "qa-pkausn-1877",
    "traceId": "qa-pkausn-1877-trace",
    "operationIdempotencyKey": "qa-pkausn-1877-key",
    "operationDocId": "qa-pkausn-1877-doc",
    "inn": "900000000031",
    "amount": 10000.0,
    "cashFlowDirection": "INCOMING",
    "accountNumber": "40702810000870003499",
    "operationType": "17",
    "chargeDate": "2026-07-15",
    "currencyCode": "USD",
    "foreignCurrencyAmount": 123.45,
    "paymentPurpose": "Зачисление средств после покупки безнал.инвал.",
    "categorySource": "ACCOUNTING",
    "payer": {
      "name": "QA Владелец",
      "inn": "900000000031",
      "account": "40702810000870003499"
    },
    "recipient": {
      "name": "QA Владелец",
      "inn": "900000000031",
      "account": "40702810500000001000"
    },
    "kbk": null
  }
}
```

- [ ] **Step 2: Добавить negative matrix**

```python
@pytest.mark.pkausn_1877
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    ("payment_purpose", "different_inn"),
    [
        ("Исполнена заявка клиента по курсу 85.50", True),
        ("Зачисление безнал.инвал.", True),
        ("Конвертация согл. распоряжения", True),
        ("Зачисление средств после покупки", False),
        ("Перевод безналичной инвалюты", False),
        ("Операция конвертации без основания", False),
        ("Платёж согл. поручения без обмена", False),
    ],
    ids=[
        "legacy-different-inn",
        "cashless-different-inn",
        "conversion-different-inn",
        "action-without-currency",
        "currency-without-action",
        "conversion-without-agreement",
        "agreement-without-conversion",
    ],
)
def test_currency_exchange_contract_guards_pkausn_1877(
    kafka_client: KafkaCategorizerClient,
    payment_purpose: str,
    different_inn: bool,
) -> None:
    message = _load_extended_message()
    message.body.paymentPurpose = payment_purpose
    assert message.body.payer is not None
    assert message.body.recipient is not None
    if different_inn:
        message.body.recipient.inn = "9000000051"

    result = kafka_client.send_and_verify(message=message, expected_rule=None, timeout=30.0)

    assert result["found"]
    assert result["ruleName"] != RULE_NAME
```

- [ ] **Step 3: Выполнить GREEN и полный retest**

Run marker command from Task 1. Expected: `14 passed`.

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m dotenv -f C:\Users\qa\PycharmProjects\ausn-qa-project\.env run -- C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\kafka\categorizer\test_currency_exchange_incoming_outgoing_non_taxable_4_15_1.py -v
```

Expected: existing P1/N1/N2 remain passing plus 14 new cases.

- [ ] **Step 4: Static gates and commit**

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff check tests\kafka\categorizer\test_currency_exchange_incoming_outgoing_non_taxable_4_15_1.py
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff format tests\kafka\categorizer\test_currency_exchange_incoming_outgoing_non_taxable_4_15_1.py --check
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m mypy tests\kafka\categorizer\test_currency_exchange_incoming_outgoing_non_taxable_4_15_1.py
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest --collect-only -m pkausn_1877 -q
git diff --check
git add pytest.ini tests/kafka/categorizer/test_currency_exchange_incoming_outgoing_non_taxable_4_15_1.py tests/data/categorizer/CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1/P3_PKAUSN_1877_EXTENDED.json
git commit -m "test: cover PKAUSN-1877 currency exchange branches"
```

### Task 2: Report, ledger, whole-chain review

**Files:**
- Create: `docs/reports/pkausn-1877-qa-loop-report.md`

**Interfaces:**
- Consumes: actual test results, source evidence and PKAUSN-1877 commit range.
- Produces: ledger rows legacy, cashless branch, conversion branch, equal-INN guard, AND-boundaries, markup output and async correlation.

- [ ] **Step 1: Записать фактический QA-loop report**

Report отмечает устаревшую вторичную документацию как residual risk, но не меняет её до успешной pytest-приёмки. Каждая строка ledger содержит полный 16-column schema и фактическую verification command.

- [ ] **Step 2: Добавить отдельный журнал времени**

Текст перечисляет Jira/GitLab/DB research, 7 positive + 7 negative scenarios, exact code 5/amount/foreign amount assertions и фактические gates.

- [ ] **Step 3: Commit report**

```powershell
git add docs/reports/pkausn-1877-qa-loop-report.md
git commit -m "docs: record PKAUSN-1877 QA loop"
```

- [ ] **Step 4: Task review и final whole-chain review**

Фактический implementation/review range PKAUSN-1877: `c4cda4b..3c6b804`; отчёт зафиксирован commit `d0bf10c`. Initial whole-chain review выполнен для `3418852d..d0bf10c`: проверены traceability всех трёх Jira, отсутствие потери изменений PKAUSN-1882, секретов и лишних файлов. Настоящее docs-only исправление проверяется отдельным commit-range после фиксации; Critical/Important findings закрываются одним fix wave без изменения test code и fixtures.

- [ ] **Step 5: Подготовить приёмку без merge**

Показать пользователю три commit ranges, отчёты, test counts и остаточные риски. Только после явной приёмки выполнить fast-forward локального `develop` к финальному HEAD, проверить combined marker run и очистить worktrees. Push остаётся отдельным approval.

# PKAUSN-1883 Acquiring Marker Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Проверить полную форму `расчеты по договору`, сохранить старую `расчеты по дог.` и доказать корректное выделение комиссии.

**Architecture:** Ветка создаётся от проверенного HEAD PKAUSN-1882 и переиспользует helpers acquiring-модуля. Один synthetic fixture задаёт exact Jira case; purpose параметризуется для backward compatibility, case-insensitive и negative boundary.

**Tech Stack:** Python 3.12, pytest, Pydantic, KafkaCategorizerClient, JSON fixtures, Allure.

## Global Constraints

- Expected behavior: Jira PKAUSN-1883 + GitLab MR !254 + `categorizer.rules` + Liquibase rule 4.4.1.
- Parent branch: проверенный `codex/pkausn-1882-acquiring-30233`; его файлы и assertions сохраняются без ослабления.
- Разрешённая запись: только QA-репозиторий; `C:\work\ausn` read-only.
- Не менять общий Kafka-клиент, Postman, legacy N2/N4 и продуктовый код.
- Marker: `pkausn_1883`; Kafka tests без `-n`; push запрещён.

---

### Task 1: Создать ветку и реализовать RED/GREEN-сценарии

**Files:**
- Modify: `pytest.ini`
- Modify: `tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py`
- Test: `tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py`

**Interfaces:**
- Consumes: `_load_message`, `_markup_amounts`, `RULE_NAME` from PKAUSN-1882.
- Produces: tests `test_acquiring_contract_marker_pkausn_1883`, `test_acquiring_contract_marker_requires_commission_pkausn_1883`.

- [ ] **Step 1: Создать stacked branch/worktree**

```powershell
git worktree add -b codex/pkausn-1883-acquiring-contract-marker C:\Users\qa\PycharmProjects\ausn-qa-project-worktrees\pkausn-1883 codex/pkausn-1882-acquiring-30233
```

- [ ] **Step 2: Зарегистрировать marker**

```ini
    pkausn_1883: PKAUSN-1883 ACQUIRING_INCOMING_4_4_1_FNS full contract marker
```

- [ ] **Step 3: Добавить exact tests**

```python
@pytest.mark.pkausn_1883
@pytest.mark.kafka
@pytest.mark.categorizer
@pytest.mark.parametrize(
    "payment_purpose",
    [
        "Расчеты по договору Э-1822-У. За вычетом комиссии 1614.08, в т.ч. НДС 22%",
        "Расчеты по дог. Э-1822-У. Комиссия 1614.08, в т.ч. НДС 22%",
        "рАсЧеТы По ДоГоВоРу Э-1822-У. КоМиСсИя 1614.08, в т.ч. НДС 22%",
    ],
    ids=["full-dogovoru", "legacy-dog-dot", "mixed-case"],
)
def test_acquiring_contract_marker_pkausn_1883(
    kafka_client: KafkaCategorizerClient,
    payment_purpose: str,
) -> None:
    message = _load_message("P7_PKAUSN_1883_DOGOVORU.json")
    message.body.paymentPurpose = payment_purpose

    result = kafka_client.send_and_verify(message=message, expected_rule=RULE_NAME, timeout=30.0)

    assert result["found"]
    assert result["ruleName"] == RULE_NAME
    assert _markup_amounts(result) == {
        ("3", Decimal("1614.08")),
        ("5", Decimal("63001.00")),
    }
    assert all(str(item["taxBaseCode"]) != "1" for item in result["markupItems"])


@pytest.mark.pkausn_1883
@pytest.mark.kafka
@pytest.mark.categorizer
def test_acquiring_contract_marker_requires_commission_pkausn_1883(
    kafka_client: KafkaCategorizerClient,
) -> None:
    message = _load_message("P7_PKAUSN_1883_DOGOVORU.json")
    message.body.paymentPurpose = "Расчеты по договору Э-1822-У без удержаний"

    result = kafka_client.send_and_verify(message=message, expected_rule=None, timeout=30.0)

    assert result["found"]
    assert result["ruleName"] != RULE_NAME
```

- [ ] **Step 4: Выполнить RED**

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m dotenv -f C:\Users\qa\PycharmProjects\ausn-qa-project\.env run -- C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest -m pkausn_1883 -v
```

Expected: 4 failures с `FileNotFoundError: P7_PKAUSN_1883_DOGOVORU.json`.

#### Phase B: Добавить fixture и выполнить GREEN/retest

**Files:**
- Create: `tests/data/categorizer/ACQUIRING_INCOMING_4_4_1_FNS/P7_PKAUSN_1883_DOGOVORU.json`
- Test: `tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py`

**Interfaces:**
- Consumes: tests from Task 1.
- Produces: exact amount `61386.92`, commission `1614.08`, restored base `63001.00`, payer account 30232.

- [ ] **Step 1: Создать fixture**

```json
{
  "type": "OPERATION",
  "body": {
    "id": "qa-pkausn-1883",
    "traceId": "qa-pkausn-1883-trace",
    "operationIdempotencyKey": "qa-pkausn-1883-key",
    "operationDocId": "qa-pkausn-1883-doc",
    "inn": "900000000031",
    "amount": 61386.92,
    "cashFlowDirection": "INCOMING",
    "accountNumber": "40702810900000096267",
    "operationType": "17",
    "chargeDate": "2026-07-15",
    "currencyCode": "RUB",
    "paymentPurpose": "Расчеты по договору Э-1822-У. За вычетом комиссии 1614.08, в т.ч. НДС 22%",
    "categorySource": "ACCOUNTING",
    "payer": {
      "name": "QA Банк",
      "inn": "9000000051",
      "account": "30232810115000012095"
    },
    "recipient": {
      "name": "QA Получатель",
      "inn": "900000000031",
      "account": "40702810900000096267"
    },
    "kbk": null
  }
}
```

- [ ] **Step 2: Выполнить GREEN**

Run marker command from Task 1. Expected: `4 passed`. Если exact `За вычетом комиссии` применяет rule, но не даёт code 3/5 exact values, классифицировать `product_bug`, сохранить assertion и остановить QA-fix.

- [ ] **Step 3: Выполнить combined acquiring retest**

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m dotenv -f C:\Users\qa\PycharmProjects\ausn-qa-project\.env run -- C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest tests\kafka\categorizer\test_acquiring_incoming_4_4_1_fns.py -v
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m dotenv -f C:\Users\qa\PycharmProjects\ausn-qa-project\.env run -- C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest -m "pkausn_1882 or pkausn_1883" -v
```

Expected: PKAUSN-1882 remains passing; one legacy N2 remains skipped.

- [ ] **Step 4: Static gates and commit**

```powershell
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff check tests\kafka\categorizer\test_acquiring_incoming_4_4_1_fns.py
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m ruff format tests\kafka\categorizer\test_acquiring_incoming_4_4_1_fns.py --check
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m mypy tests\kafka\categorizer\test_acquiring_incoming_4_4_1_fns.py
C:\Users\qa\PycharmProjects\ausn-qa-project\.venv\Scripts\python.exe -m pytest --collect-only -m pkausn_1883 -q
git diff --check
git add pytest.ini tests/kafka/categorizer/test_acquiring_incoming_4_4_1_fns.py tests/data/categorizer/ACQUIRING_INCOMING_4_4_1_FNS/P7_PKAUSN_1883_DOGOVORU.json
git commit -m "test: cover PKAUSN-1883 acquiring marker"
```

### Task 2: Report, ledger and task review

**Files:**
- Create: `docs/reports/pkausn-1883-qa-loop-report.md`

**Interfaces:**
- Consumes: actual RED/GREEN/retest results and commit range after PKAUSN-1882.
- Produces: ledger rows full marker, old marker, mixed case, missing commission and async correlation.

- [ ] **Step 1: Записать sources и фактические результаты**

Report обязан отдельно указать, что product Kotlin exact Jira test не утверждал commission amount, а pytest теперь проверяет code 3/5 exact values.

- [ ] **Step 2: Добавить отдельный журнал времени**

Текст перечисляет Jira/GitLab/DB research, full/legacy/mixed-case/negative scenarios и фактические проверки.

- [ ] **Step 3: Commit report**

```powershell
git add docs/reports/pkausn-1883-qa-loop-report.md
git commit -m "docs: record PKAUSN-1883 QA loop"
```

- [ ] **Step 4: Independent task review**

Blocked reproducer на базе `e99988d` остался незакоммиченным и изолированным; clean docs-only report range: `e99988d..c4cda4b`. Тестовые изменения PKAUSN-1883 не переносились в следующую ветку из-за подтверждённого product defect.

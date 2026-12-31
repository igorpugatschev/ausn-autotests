# Архитектура системы категоризатора ПК АУСН

> Дата: 2026-04-24
> Источник: БД categorizer (PostgreSQL), GitLab: `example-org/projects/ausn/integrator/categorizer` (id: 38485639)

## 1. Общее описание

**Репозиторий:** `example-org/projects/ausn/integrator/categorizer`  
**Ветка:** develop  
**Технологии:** Kotlin, Spring Boot, PostgreSQL (JSONB), Kafka, Redis, Flyway

### Назначение

Categorizer — сервис автоматической категоризации банковских операций для расчёта налога АУСН. Сервис получает операции из Kafka, анализирует их по набору правил и возвращает категорию налогообложения.

---

## 2. Архитектура

### 2.1 Поток данных

```
Kafka (input topic: operation-in)
    ↓
[Categorizer Service]
    ↓
[DatabaseRuleService] → Apply SpEL rules
    ↓
[Enrich specific items]
    ↓
Kafka (output topic: operation-out)
    ↓
PostgreSQL (rules table)
```

### 2.2 Компоненты

| Компонент | Путь в GitLab | Назначение |
|-----------|------|------------|
| Categorizer.kt | `src/main/kotlin/se/exampleorg/integratorcategorizer/service/Categorizer.kt` | Точка входа, main метод |
| DatabaseRuleService.kt | `src/main/kotlin/se/exampleorg/integratorcategorizer/service/DatabaseRuleService.kt` | Логика применения правил |
| Rule.kt | `src/main/kotlin/se/exampleorg/integratorcategorizer/jpa/entities/Rule.kt` | JPA сущность правила |
| OperationDto.kt | `src/main/kotlin/se/exampleorg/integratorcategorizer/dto/OperationDto.kt` | Модель входящей операции |
| SpecificItem.kt | `src/main/kotlin/se/exampleorg/integratorcategorizer/dto/SpecificItem.kt` | Элемент разметки |

---

## 3. Алгоритм работы

### 3.1 Основной алгоритм (Categorizer.kt)

```kotlin
fun markupOperation(operation: OperationDto): OperationDto {
    // 1. Проверка источника категоризации
    if (operation.categorySource == MANUAL) {
        return operation  // Пропускаем ручную разметку
    }

    // 2. Применение правил
    val specificItems = databaseRuleService.applyRule(operation)

    // 3. Возврат результата
    return operation.copy(
        markupItems = specificItems.markupItems,
        ruleName = specificItems.ruleName,
        categorySource = ACCOUNTING
    )
}
```

### 3.2 Применение правил (DatabaseRuleService.kt)

```kotlin
fun applyRule(operation: OperationDto): RuleMarkupResult {
    // 1. Получить все включённые правила из БД
    val enabledRuleEntities = ruleRepository.findAllByEnabledTrue()

    // 2. Фильтрация по условию (condition)
    val matchedRules = enabledRuleEntities.filter { rule ->
        checkCondition(operation, rule.data.condition)
    }

    // 3. Выбрать правило с наименьшим приоритетом
    val selectedRuleEntity = matchedRules.minByOrNull { it.data.priority }
        ?: return RuleMarkupResult(ruleName = null, markupItems = emptyList())

    // 4. Вычислить markupItems на основе computation
    val specificItems = selectedRule.markupItems.mapNotNull { item ->
        val amount = calculate(operation, item.computation)
        if (amount == null || amount == 0) return@mapNotNull null
        SpecificItem(
            taxBaseCode = item.taxBaseCode,
            categoryCode = item.categoryCode,
            taxBaseAmount = amount
        )
    }

    // 5. Обогатить данными по валюте
    return RuleMarkupResult(ruleName, enrichedSpecificItems)
}
```

---

## 4. Структура правила

### 4.1 Сущность Rule (JSONB в PostgreSQL)

```json
{
  "name": "SIMPLE_INCOMING",
  "description": "Приход",
  "data": {
    "priority": 9,
    "condition": "cashFlowDirection.name == 'INCOMING'",
    "markupItems": [
      {
        "taxBaseCode": "1",
        "categoryCode": null,
        "computation": "amount",
        "foreignComputation": null
      }
    ]
  },
  "enabled": true
}
```

### 4.2 Поля правила

| Поле | Тип | Описание |
|------|-----|----------|
| `name` | String | Уникальное имя правила |
| `description` | String | Описание для документации |
| `data.priority` | Int | Приоритет (меньше = выше приоритет) |
| `data.condition` | String | SpEL-выражение для проверки условия |
| `data.markupItems` | Array | Массив элементов разметки |

### 4.3 MarkupItem (элемент разметки)

| Поле | Тип | Описание |
|------|-----|----------|
| `taxBaseCode` | String | Код объекта налогообложения (1-5) |
| `categoryCode` | String? | Код категории (опционально) |
| `computation` | String | SpEL-выражение для расчёта суммы |
| `foreignComputation` | String? | SpEL-выражение для суммы в валюте |

---

## 5. Коды налоговых баз (taxBaseCode)

| Код | Название | Описание |
|-----|---------|----------|
| 1 | Income | Доходы (приход) |
| 2 | ExpenseRefund | Возврат расходов |
| 3 | Expense | Расходы |
| 4 | IncomeRefund | Возврат доходов |
| 5 | NonTaxable | Не облагается / прочее |

---

## 6. Входящие данные (Input)

### 6.1 Формат сообщения

```json
{
  "type": "OPERATION",
  "body": {
    "id": "operation-uuid",
    "traceId": "trace-id",
    "inn": "900000000031",
    "amount": 50000.00,
    "cashFlowDirection": "INCOMING",
    "accountNumber": "40802810000870003498",
    "operationType": "17",
    "docNo": "60001",
    "chargeDate": "2026-01-23",
    "drawDate": "2026-01-23",
    "currencyCode": "RUB",
    "paymentPurpose": "Назначение платежа",
    "categorySource": "ACCOUNTING",
    "payer": {
      "name": "ООО Ромашка",
      "inn": "9000000100",
      "account": "40702810000870003499"
    },
    "recipient": {
      "name": "ИП Иванов",
      "inn": "9000000102",
      "account": "40802810000870003498"
    },
    "kbk": "18210102010061000160",
    "operationIdempotencyKey": "idem-key",
    "operationDocId": "doc-id"
  }
}
```

### 6.2 Поля OperationBody

| Поле | Тип | Обязательно | Описание |
|------|-----|------------|----------|
| `id` | String | Да | Уникальный ID операции |
| `traceId` | String | Да | Trace ID для логирования |
| `inn` | String | Да | ИНН налогоплательщика |
| `amount` | Double | Да | Сумма операции (положительная) |
| `cashFlowDirection` | Enum | Да | INCOMING / OUTGOING |
| `accountNumber` | String | Да | Счёт налогоплательщика |
| `operationType` | String | Нет | Тип операции (по умолчанию "17") |
| `docNo` | String | Нет | Номер документа |
| `chargeDate` | String | Да (INCOMING) | Дата списания (YYYY-MM-DD) |
| `drawDate` | String | Да (OUTGOING) | Дата проведения (YYYY-MM-DD) |
| `currencyCode` | String | Нет | Код валюты (RUB) |
| `paymentPurpose` | String | Нет | Назначение платежа |
| `categorySource` | String | Нет | ACCOUNTING / MANUAL |
| `payer` | Object | Нет | Плательщик |
| `recipient` | Object | Нет | Получатель |
| `kbk` | String | Нет | КБК |

---

## 7. Результат (Output)

### 7.1 Формат результата

```json
{
  "type": "CATEGORIZED_OPERATION",
  "body": {
    "operationId": "operation-uuid",
    "operationTraceId": "trace-id",
    "statusCode": "SUCCESS",
    "statusMessage": null,
    "categorySource": "ACCOUNTING",
    "markupItems": [
      {
        "taxBaseCode": "1",
        "categoryCode": null,
        "taxBaseAmount": 50000.00,
        "foreignCurrencyAmount": null
      }
    ],
    "operationIdempotencyKey": "idem-key",
    "operationDocId": "doc-id",
    "amount": 50000.00,
    "drawDate": "2026-01-23",
    "chargeDate": "2026-01-23"
  }
}
```

---

## 8. SpEL функции

### 8.1 Стандартные операции

| Операция | Описание |
|----------|----------|
| `cashFlowDirection.name` | Направление (INCOMING/OUTGOING) |
| `amount` | Сумма операции |
| `paymentPurpose` | Назначение платежа |
| `payer.inn` | ИНН плательщика |
| `recipient.inn` | ИНН получателя |
| `payer.account` | Счёт плательщика |
| `recipient.account` | Счёт получателя |
| `kbk` | КБК |

### 8.2 Методы строк

| Метод | Описание |
|-------|----------|
| `toLowerCase()` | Привести к нижнему регистру |
| `contains(substring)` | Проверить наличие подстроки |
| `containsIgnoreCase(substring)` | Проверить наличие (без регистра) |
| `containsAnyIgnoreCase(substrings...)` | Проверить наличие любого из значений |
| `containsAllIgnoreCase(substrings...)` | Проверить наличие всех значений |
| `startsWith(prefix)` | Проверить начало строки |
| `substring(n, m)` | Взять подстроку |

### 8.3 Специальные функции

| Функция | Описание |
|---------|----------|
| `@ruleExpressionFacade.parseAmount(#this)` | Извлечь сумму из paymentPurpose (для эквайринга) |
| `@ruleExpressionFacade.parseCommission(#this)` | Извлечь комиссию |
| `substringAnyIgnoreCase(n, m, val1, val2, ...)` | Проверить подстроку на любое из значений |
| `substringIntInRange(n, m, min, max)` | Проверить число в диапазоне |

---

## 9. Список правил (из БД categorizer, 89 активных)

### Основные правила (базовые)

| Правило | Priority | taxBaseCode | Описание |
|--------|----------|------------|----------|
| DEFAULT_RULE | 20 | - | Правило по умолчанию |
| SIMPLE_INCOMING | 9 | 1 | Простой приход |
| SIMPLE_OUTGOING | 10 | 3 | Простой расход |
| OUTGOING_REFUND | 5 | 2 | Возврат расхода (enabled=false) |
| INCOMING_REFUND | 5 | 4 | Возврат прихода |
| SELF_PAYOUT | 3 | 5 | Самовыплата |

### Категория 1 — Эквайринг (Priority: 1-2)

| Правило | Priority | Описание |
|--------|----------|----------|
| ACQUIRING | 1 | Эквайринг (общий) |
| ACQUIRING_INCOMING_4_4_1 | 2 | Эквайринг входящий |
| ACQUIRING_INCOMING_4_4_1_FNS | 1 | Эквайринг ФНС |
| ACQ_REFUND_OUTGOING_FNS | 3 | Возврат эквайринга ФНС |
| SBP_INCOMING_4_2_2 | 2 | СБП входящий |
| SBP_OUTGOING_4_2_1 | 2 | СБП исходящий |
| CORPORATE_CARD_PURCHASE_4_3_1 | 2 | Покупка по корпоративной карте |
| CORPORATE_CARD_REFUND_4_5_3 | 4 | Возврат по корпоративной карте |

### Категория 4.1 — Операции с контрагентами (Priority: 6-8)

| Правило | Priority | Описание |
|--------|----------|----------|
| OUTGOING_GOODS_SERVICES_4_1_1 | 7 | Оплата товаров/услуг |
| OUTGOING_FOREIGN_GOODS_SERVICES_4_1_1 | 6 | Иностранные товары/услуги |
| OUTGOING_GOV_RENT_4_1_1 | 6 | Аренда госсобственности |
| OUTGOING_GOV_REALTY_PURCHASE_4_1_1 | 6 | Выкуп госимущества |
| OUTGOING_LEASING_4_1_1 | 6 | Лизинг |
| INCOMING_FROM_BUSINESS_4_1_2 | 7 | Поступление от юрлица |
| INCOMING_FROM_INDIVIDUAL_WITH_TRU_MARKERS_4_1_3 | 8 | Поступление от физлица с маркерами ТРУ |
| INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4 | 7 | Поступление от иностранного контрагента |
| INCOMING_VAT_SPLIT_4_1_2 | 6 | НДС раздельный |

### Категория 4.10 — Выплаты сотрудникам (Priority: 6)

| Правило | Priority | Описание |
|--------|----------|----------|
| EMPLOYEE_PAYMENTS_4_10 | 6 | Выплаты сотрудникам |
| EMPLOYEE_NON_DEDUCTIBLE_PAYMENTS_4_10_4 | 5 | Неудерживаемые выплаты |
| ISSUING_ADVANCE_TO_EMPLOYEE_4_16_1 | 4 | Выдача аванса сотруднику |
| RETURN_ADVANCE_FROM_EMPLOYEE_4_16_2 | 4 | Возврат аванса от сотрудника |

### Категория 4.11 — Кредиты/займы (Priority: 4-6)

| Правило | Priority | Описание |
|--------|----------|----------|
| LOAN_CREDIT_INCOMING_4_11_1 | 4 | Кредит/заём полученный |
| LOAN_INTEREST_OUTGOING_4_11_2 | 6 | Проценты по кредиту исходящие |
| LOAN_REPAYMENT_4_11_3 | 4 | Погашение займа |
| LOAN_INCOMING_4_11_4 | 5 | Займ полученный |
| LOAN_INTEREST_TO_CONTRACTOR_OUTGOING_4_11_5 | 6 | Проценты контрагенту |
| LOAN_PRINCIPAL_REPAYMENT_TO_CONTRACTOR_4_11_6 | 6 | Возврат займа контрагенту |
| LOAN_ISSUANCE_TO_CONTRACTOR_4_11_7 | 6 | Выдача займа контрагенту |
| LOAN_INTEREST_FROM_CONTRACTOR_INCOMING_4_11_9 | 6 | Проценты от контрагента |
| LOAN_PRINCIPAL_REPAYMENT_FROM_CONTRACTOR_4_11_8 | 4 | Возврат займа от контрагента |

### Категория 4.13 — Депозиты (Priority: 3-4)

| Правило | Priority | Описание |
|--------|----------|----------|
| DEPOSIT_INTEREST_INCOMING_4_13_2 | 4 | Проценты по депозиту |
| DEPOSIT_INTEREST_INCOMING_4_13_2_LE | 3 | Проценты по депозиту (LE) |
| DEPOSIT_TRANSFER_INCOMING_OUTGOING_NON_TAXABLE_4_13_1 | 3 | Перевод депозита |
| DEPOSIT_RETURN_INCOMING_4_18_6 | 6 | Возврат депозита |

### Категория 4.14 — Бюджетные платежи (Priority: 3)

| Правило | Priority | Описание |
|--------|----------|----------|
| RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_1 | 3 | Бюджетные платежи (4 подправила) |
| RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_2 | 3 | ... |
| RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_3 | 3 | ... |
| RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4 | 3 | ... |
| CONTRACTUAL_OR_DEBT_OBLIGATIONS_BREACH_PAYMENTS_4_14_2_1 | 3 | Штрафы/пени (2 подправила) |
| CONTRACTUAL_OR_DEBT_OBLIGATIONS_BREACH_PAYMENTS_4_14_2_2 | 3 | ... |
| EXCESS_PAYMENT_REFUND_4_14_3_1 | 3 | Возврат избыточной оплаты (4 подправила) |
| EXCESS_PAYMENT_REFUND_4_14_3_2 | 3 | ... |
| EXCESS_PAYMENT_REFUND_4_14_3_3 | 3 | ... |
| EXCESS_PAYMENT_REFUND_4_14_3_4 | 3 | ... |
| RETURN_OF_OVERPAID_ENS_4_8_4 | 4 | Возврат переплаты ЕНС |

### Категория 4.18 — Обеспечение (Priority: 4)

| Правило | Priority | Описание |
|--------|----------|----------|
| SECURITY_DEPOSIT_INCOMING_4_18_1 | 4 | Обеспечение входящее |
| SECURITY_DEPOSIT_REFUND_OUTGOING_4_18_2 | 4 | Возврат обеспечения исходящий |
| EARNEST_PAYMENT_OUTGOING_4_18_4 | 5 | Задаток |
| SECURITY_GUARANTEE_REFUND_INCOMING_4_18_5 | 4 | Возврат гарантии |

### Категория 4.19 — Дивиденды (Priority: 8)

| Правило | Priority | Описание |
|--------|----------|----------|
| DIVIDENDS_OUTGOING_4_19_1 | 8 | Дивиденды исходящие |
| DIVIDENDS_INCOMING_4_19_2 | 8 | Дивиденды входящие |

### Категория 4.20 — Безвозмездные (Priority: 5-6)

| Правило | Priority | Описание |
|--------|----------|----------|
| OUTGOING_FREE_TRANSFER_4_20_1 | 6 | Безвозмездный перевод исходящий |
| GRATUITOUS_RECEIPT_INCOMING_4_20_2 | 6 | Безвозмездное поступление |

### Категория 4.21 — Государственная поддержка (Priority: 5-7)

| Правило | Priority | Описание |
|--------|----------|----------|
| TARGETED_FINANCING_INCOMING_4_21_1 | 7 | Целевое финансирование |
| STATE_SUPPORT_INCOMING_4_21_5 | 5 | Государственная поддержка |
| STATE_CONTRACT_INCOMING_4_12_1 | 5 | Поступление по госконтракту |

### Категория 4.8 — Налоги (Priority: 3)

| Правило | Priority | Описание |
|--------|----------|----------|
| TAXES_FEES_DEDUCTIBLE_4_8_1 | 6 | Налоги и сборы (вычитаемые) |
| NOT_TAX_BASE_TAX_PAYMENT_4_8_2_* | 3 | Не налоговая база (10 подправил) |
| TAXES_FEES_REFUND_4_8_5 | 3 | Возврат налогов/сборов |
| TAX_OVERPAYMENT_INTEREST_INCOMING_4_8_6 | 3 | Проценты по переплате налогов |

### Категория 4.15 — Валютные операции (Priority: 2)

| Правило | Priority | Описание |
|--------|----------|----------|
| CURRENCY_EXCHANGE_INCOMING_OUTGOING_NON_TAXABLE_4_15_1 | 2 | Валютный обмен |

### Категория 4.7 — Банковские комиссии (Priority: 9)

| Правило | Priority | Описание |
|--------|----------|----------|
| BANK_COMMISSION_OUTGOING_4_7_1 | 9 | Банковская комиссия |

### Категория 4.9 — Касса (Priority: 4)

| Правило | Priority | Описание |
|--------|----------|----------|
| CASH_WITHDRAWAL_4_9_1 | 4 | Снятие наличных |
| CASH_DEPOSIT_4_9_2 | 4 | Взнос наличных |

### Специальные правила (Priority: 1)

| Правило | Priority | Описание |
|--------|----------|----------|
| SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R | 1 | Маркер R (возврат расхода) |
| SPECIAL_MARKUP_BASE_PLUS_B_INCOMING | 1 | Маркер B (база) входящий |
| SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING | 1 | Маркер B (база) исходящий |
| SPECIAL_MARKUP_NON_TAXABLE_PLUS_N | 1 | Маркер N (необлагаемое) |
| SPECIAL_MARKUP_INCOME_REFUND_PLUS_P | 1 | Маркер P (возврат дохода) |

### Прочие (Priority: 3-4)

| Правило | Priority | Описание |
|--------|----------|----------|
| ENS_PAYMENT | 2 | ЕНС платёж |
| CONTRIBUTION_TO_CAPITAL_4_22_2 | 3 | Вклад в капитал |
| HUMANITARIAN_TECHNICAL_AID_INCOMING_4_23_7 | 4 | Гуманитарная/техническая помощь |
| BROKER_BOND_INTEREST_INCOMING_4_23_6 | 7 | Проценты по брокерским облигациям |
| OUTGOING_RETURN_OF_INCOME_4_5_1 | 5 | Возврат дохода |
| EXPENSE_REFUND_INCOMING_4_5_2 | 5 | Возврат расхода входящий |

---

## 10. Примеры правил

### 10.1 SIMPLE_INCOMING (базовое)

```json
{
  "condition": "cashFlowDirection.name == 'INCOMING'",
  "priority": 9,
  "markupItems": [{"taxBaseCode": "1", "computation": "amount"}]
}
```

### 10.2 SIMPLE_OUTGOING (базовое)

```json
{
  "condition": "cashFlowDirection.name == 'OUTGOING' and (paymentPurpose == null or !paymentPurpose.containsAnyIgnoreCase('оплат','по счету','договор','услуг','товар','акт','наклад','упд','аренд','подряд'))",
  "priority": 10,
  "markupItems": [{"taxBaseCode": "3", "computation": "amount"}]
}
```

### 10.3 SELF_PAYOUT (самовыплата)

```json
{
  "condition": "recipient != null and payer != null and recipient.inn != null and payer.inn != null and recipient.inn == payer.inn",
  "priority": 3,
  "markupItems": [{"taxBaseCode": "5", "computation": "amount"}]
}
```

### 10.4 ACQUIRING_INCOMING_4_4_1 (эквайринг)

```json
{
  "condition": "cashFlowDirection.name == 'INCOMING' and paymentPurpose != null and payer != null and payer.account != null and ((payer.account.startsWith('30232') or payer.account.startsWith('30233')) and ...)",
  "priority": 2,
  "markupItems": [
    {"taxBaseCode": "5", "computation": "@ruleExpressionFacade.parseAmount(#this)"},
    {"taxBaseCode": "3", "computation": "@ruleExpressionFacade.parseCommission(#this)"}
  ]
}
```

---

## 11. Тестирование

### 11.1 Структура тестов

```
tests/
  kafka/
    categorizer/
      test_simple_incoming.py      # Тесты правила SIMPLE_INCOMING
      test_simple_outgoing.py      # Тесты правила SIMPLE_OUTGOING
      ... (60+ тест-файлов)
```

### 11.2 Типы тестов

| Префикс | Тип | Описание |
|---------|-----|----------|
| P | Positive | Правило должно сработать |
| N | Negative | Правило НЕ должно сработать |
| B | Boundary | Граничные условия |
| G | Special | Специальные случаи |

### 11.3 Ожидаемый результат для Positive тестов

1. `ruleName: <имя правила>` — применённое правило
2. `markupItems` — не пустой массив с элементами разметки
3. `markupItems[*].taxBaseAmount > 0` — сумма должна быть положительной
4. `markupItems[*].taxBaseCode` in ["1", "2", "3", "4", "5"]

---

## 12. Известные проблемы (Known Issues)

### 12.1 Баги компилятора правил

> Словами разработчиков: "Что-то с компилятором, поэтому баги."

| Баг | Статус | Описание |
|-----|--------|----------|
| SIMPLE_OUTGOING → ruleName=None | Открыт | Ни одно правило не срабатывает (8 тестов падает) |
| INCOMING_FROM_BUSINESS_4_1_2 → DEFAULT_RULE | Открыт | P5, P6: данные верные, но срабатывает DEFAULT_RULE |
| ACQUIRING перехватывает SBP | Открыт | ACQUIRING priority=1/2 конфликтует с SBP (priority=2) |

### 12.2 Negative тесты

Многие Negative тесты падают — правило срабатывает на данных, которые НЕ должны его вызывать. Это может быть связано с Default Rule (priority=20), который срабатывает последним.

---

## 13. Источники данных

- **Репозиторий:** `example-org/projects/ausn/integrator/categorizer` (GitLab, project_id: 38485639)
- **Тесты:** `tests/kafka/categorizer/` в `ausn-qa-project`
- **Тестовые данные:** `data/categorizer/` в `ausn-qa-project`
- **База данных:** PostgreSQL, таблица `rules` (categorizer)
- **Актуально:** 89 активных правил, 1 отключено (OUTGOING_REFUND)

---

## 14. Ссылки

- GitLab: https://gitlab.com/example-org/projects/ausn/integrator/categorizer
- Баг-репорты: `docs/bugreport-*.md`
- Сводка багов: `docs/bugreport-summary.md`

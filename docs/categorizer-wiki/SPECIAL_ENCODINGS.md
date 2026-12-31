# Специальные кодировки (+Б+, +Н+, +Р+, +П+)

> **Источник:** Confluence page 161814383
> **Дата:** 2026-05-14

---

## Overview

Специальные кодировки — это маркеры в поле `paymentPurpose`, которые позволяют налогоплательщику
переопределить автоматическую категоризацию и принудительно установить нужный `taxBaseCode`.

Эти правила имеют **наивысший приоритет (1)**, поэтому они применяются первыми.

---

## Типы кодировок

| Маркер | Правило | taxBaseCode | Описание |
|--------|---------|-------------|----------|
| `+Б+` (INCOMING) | `SPECIAL_MARKUP_BASE_PLUS_B_INCOMING` | 1 | Приход с маркером базы |
| `+Б+` (OUTGOING) | `SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING` | 3 | Расход с маркером базы |
| `+Н+` | `SPECIAL_MARKUP_NON_TAXABLE_PLUS_N` | 5 | Не налоговая база |
| `+Р+` | `SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R` | 4 | Возврат расхода |
| `+П+` | `SPECIAL_MARKUP_INCOME_REFUND_PLUS_P` | 2 | Возврат прихода |

---

## Структура правил

### SPECIAL_MARKUP_BASE_PLUS_B_INCOMING

```json
{
  "name": "SPECIAL_MARKUP_BASE_PLUS_B_INCOMING",
  "description": "Специальная маркировка +Б+ для входящих операций",
  "data": {
    "priority": 1,
    "condition": "cashFlowDirection.name == 'INCOMING' and paymentPurpose.contains('+Б+')",
    "markupItems": [
      {
        "taxBaseCode": "1",
        "computation": "amount"
      }
    ]
  },
  "enabled": true
}
```

### SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING

```json
{
  "name": "SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING",
  "description": "Специальная маркировка +Б+ для исходящих операций",
  "data": {
    "priority": 1,
    "condition": "cashFlowDirection.name == 'OUTGOING' and paymentPurpose.contains('+Б+')",
    "markupItems": [
      {
        "taxBaseCode": "3",
        "computation": "amount"
      }
    ]
  },
  "enabled": true
}
```

### SPECIAL_MARKUP_NON_TAXABLE_PLUS_N

```json
{
  "name": "SPECIAL_MARKUP_NON_TAXABLE_PLUS_N",
  "description": "Специальная маркировка +Н+ для не облагаемых операций",
  "data": {
    "priority": 1,
    "condition": "paymentPurpose.contains('+Н+')",
    "markupItems": [
      {
        "taxBaseCode": "5",
        "computation": "amount"
      }
    ]
  },
  "enabled": true
}
```

### SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R

```json
{
  "name": "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R",
  "description": "Специальная маркировка +Р+ для возвратов расхода",
  "data": {
    "priority": 1,
    "condition": "paymentPurpose.contains('+Р+')",
    "markupItems": [
      {
        "taxBaseCode": "4",
        "computation": "amount"
      }
    ]
  },
  "enabled": true
}
```

### SPECIAL_MARKUP_INCOME_REFUND_PLUS_P

```json
{
  "name": "SPECIAL_MARKUP_INCOME_REFUND_PLUS_P",
  "description": "Специальная маркировка +П+ для возвратов прихода",
  "data": {
    "priority": 1,
    "condition": "paymentPurpose.contains('+П+')",
    "markupItems": [
      {
        "taxBaseCode": "2",
        "computation": "amount"
      }
    ]
  },
  "enabled": true
}
```

---

## Использование

### Пример: входящий платёж с +Б+

```
paymentPurpose: "Оплата по договору №123 +Б+"
```

Результат:
- `ruleName`: `SPECIAL_MARKUP_BASE_PLUS_B_INCOMING`
- `markupItems[0].taxBaseCode`: `1` (приход)
- `markupItems[0].taxBaseAmount`: `15000.00` (полная сумма)

### Пример: исходящий платёж с +Н+

```
paymentPurpose: "Оплата за товары +Н+"
```

Результат:
- `ruleName`: `SPECIAL_MARKUP_NON_TAXABLE_PLUS_N`
- `markupItems[0].taxBaseCode`: `5` (не налоговая база)
- `markupItems[0].taxBaseAmount`: `5000.00`

### Пример: возврат с +Р+

```
paymentPurpose: "Возврат товара +Р+"
```

Результат:
- `ruleName`: `SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R`
- `markupItems[0].taxBaseCode`: `4` (возврат расхода)
- `markupItems[0].taxBaseAmount`: `3000.00`

---

## Приоритет обработки

1. **Priority 1** — Специальные кодировки (`+Б+`, `+Н+`, `+Р+`, `+П+`)
2. **Priority 2** — Специальные сценарии (СБП, эквайринг, корпоративные карты)
3. **Priority 3–8** — Типовые случаи (разделы 4.x)
4. **Priority 9–10** — Общие правила (`SIMPLE_INCOMING`, `SIMPLE_OUTGOING`)
5. **Priority 20** — `DEFAULT_RULE`

---

## Коды налоговой базы для маркеров

| Маркер | taxBaseCode | Название |
|--------|-------------|----------|
| `+Б+` (INCOMING) | 1 | Приход |
| `+Б+` (OUTGOING) | 3 | Расход |
| `+Н+` | 5 | Не налоговая база |
| `+Р+` | 4 | Возврат расхода |
| `+П+` | 2 | Возврат прихода |

---

## Логика выбора направления для +Б+

Правило `+Б+` разделено на два:
- `SPECIAL_MARKUP_BASE_PLUS_B_INCOMING` — для входящих операций (INCOMING → taxBaseCode 1)
- `SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING` — для исходящих операций (OUTGOING → taxBaseCode 3)

Для `+Н+`, `+Р+`, `+П+` направление не проверяется, так как они явно указывают тип операции.

---

## Проверка маркера в условиях

```kotlin
// SpEL выражение для +Б+
"cashFlowDirection.name == 'INCOMING' and paymentPurpose.contains('+Б+')"

// SpEL выражение для +Н+
"paymentPurpose.contains('+Н+')"

// SpEL выражение для +Р+
"paymentPurpose.contains('+Р+')"

// SpEL выражение для +П+
"paymentPurpose.contains('+П+')"
```

---

## Примеры из документации (Confluence page 161814383)

| Описание | paymentPurpose | ruleName | taxBaseCode |
|----------|----------------|----------|-------------|
| +Б+ входящий | "Поступление от контрагента +Б+" | SPECIAL_MARKUP_BASE_PLUS_B_INCOMING | 1 |
| +Б+ исходящий | "Оплата поставщику +Б+" | SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING | 3 |
| +Н+ | "Оплата за товары +Н+" | SPECIAL_MARKUP_NON_TAXABLE_PLUS_N | 5 |
| +Р+ | "Возврат покупателю +Р+" | SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R | 4 |
| +П+ | "Возврат от поставщика +П+" | SPECIAL_MARKUP_INCOME_REFUND_PLUS_P | 2 |

---

## Тестирование

См. тест-файлы в `tests/kafka/categorizer/` с маркерами `SPECIAL_MARKUP`.

---

## История изменений

| Дата | Изменение |
|------|-----------|
| 2026-05-14 | Создан на основе Confluence page 161814383 |
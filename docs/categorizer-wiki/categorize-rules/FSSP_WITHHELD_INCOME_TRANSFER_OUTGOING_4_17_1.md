# FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1

## Общая информация

| Параметр | Значение |
|----------|----------|
| **Имя правила** | `FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1` |
| **Описание** | 4.17.1: Перечисление в адрес Федеральной службы судебных приставов из заработной платы на основании исполнительного документа |
| **Приоритет** | 5 |
| **Раздел методички ФНС** | 4.17 |
| **Добавлено** | PKAUSN-1715, PKAUSN-1477 (дубликат) |
| **Статус** | ✅ Активно |

---

## Условие срабатывания (condition)

```spel
cashFlowDirection.name == 'OUTGOING'
and recipient != null
and recipient.account != null
and recipient.account.startsWith('03')
and paymentPurpose != null
and (
  (
    paymentPurpose.toLowerCase().contains('удержан')
    and paymentPurpose.toLowerCase().contains('с доход')
  )
  or paymentPurpose.toLowerCase().contains('удержание денежных средств')
  or paymentPurpose.toLowerCase().contains('алим')
  or (
    paymentPurpose.toLowerCase().contains('удержан')
    and paymentPurpose.toLowerCase().contains('зар')
    and paymentPurpose.toLowerCase().contains('плат')
  )
  or paymentPurpose.toLowerCase().contains('взыскание с доход')
)
```

### Ключевые маркеры

| Маркер | Описание |
|--------|----------|
| `удержан` + `с доход` | Удержание из заработной платы |
| `удержание денежных средств` | Общий случай удержания |
| `алим` | Алименты |
| `удержан` + `зар` + `плат` | Удержание из зарплаты |
| `взыскание с доход` | Взыскание с дохода |

### Исключения (Negative)

Правило **НЕ срабатывает** если:
- Назначение содержит признаки третьего лица (оплата за третье лицо по ИП)
- Счёт получателя не начинается с `03`
- ИНН плательщика совпадает с ИНН операции (самобухгалтерия)

---

## Результат применения (markupItems)

```json
{
  "taxBaseCode": "3",
  "categoryCode": null,
  "computation": "amount",
  "foreignComputation": null
}
```

| Поле | Значение | Описание |
|------|----------|----------|
| `taxBaseCode` | `3` | Расход |
| `categoryCode` | `null` | Не требуется |
| `computation` | `amount` | Полная сумма операции |

---

## Тесты

| Тип | Файл | Статус |
|-----|------|--------|
| Positive | `FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1/P1.json` | ✅ |
| Negative | `FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1/N1.json` | ✅ |

**pytest:** `tests/kafka/categorizer/test_fssp_withheld_income_transfer_outgoing_4_17_1.py`

---

## Примеры операций

### Positive (правило срабатывает)

| Назначение платежа | Ожидаемый результат |
|--------------------|---------------------|
| "Удержано из заработной платы по исполнительному листу №ФС 123456789 от 01.06.2026" | `taxBaseCode=3` |
| "Алименты по исполнительному листу №123" | `taxBaseCode=3` |
| "Взыскание с доходов по исполнительному листу ФС №45678 от 01.06.2026" | `taxBaseCode=3` |

### Negative (правило НЕ срабатывает)

| Назначение платежа | Ожидаемый результат |
|--------------------|---------------------|
| "Оплата за товары по договору №123 от 01.06.2026" | Другое правило |
| "Исполнительное производство №98765/26/78002-ИП за третье лицо" | `FSSP_THIRD_PARTY_DEBT_PAYMENT_OUTGOING_4_17_3` |

---

## Связанные правила

| Правило | Связь |
|---------|-------|
| `FSSP_ENFORCEMENT_DEBT_WRITE_OFF_OUTGOING_4_17_2` | Списание задолженности за себя |
| `FSSP_THIRD_PARTY_DEBT_PAYMENT_OUTGOING_4_17_3` | Оплата за третье лицо |

---

## История изменений

| Дата | PKAUSN | Изменение |
|------|--------|-----------|
| 2026-06-02 | PKAUSN-1715 | Добавлено правило |
| 2026-06-01 | PKAUSN-1477 | Добавлено правило (дубликат) |
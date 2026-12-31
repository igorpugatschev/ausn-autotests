# FSSP_THIRD_PARTY_DEBT_PAYMENT_OUTGOING_4_17_3

## Общая информация

| Параметр | Значение |
|----------|----------|
| **Имя правила** | `FSSP_THIRD_PARTY_DEBT_PAYMENT_OUTGOING_4_17_3` |
| **Описание** | 4.17.3: Оплата налогоплательщиком задолженности в рамках исполнительного производства за третье лицо |
| **Приоритет** | 6 |
| **Раздел методички ФНС** | 4.17 |
| **Добавлено** | PKAUSN-1717 |
| **Статус** | ✅ Активно |

---

## Условие срабатывания (condition)

```spel
cashFlowDirection.name == 'OUTGOING'
and recipient != null
and recipient.account != null
and recipient.account.startsWith('03')
and payer != null
and payer.inn != null
and inn != null
and payer.inn != inn
and paymentPurpose != null
and (
  paymentPurpose.containsAllIgnoreCase('пост', 'исп пр')
  or paymentPurpose.containsAnyIgnoreCase('ИП №', 'оплата задолженности по ИП')
  or paymentPurpose.containsAllIgnoreCase('исполнительно', 'производств')
  or paymentPurpose.containsAllIgnoreCase('исполнительн', 'лист')
  or paymentPurpose.matches('.*\/\d{2}\/\d+-ИП.*')
)
and not (
  paymentPurpose.toLowerCase().contains('удержан')
  and paymentPurpose.toLowerCase().contains('с доход')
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

### Ключевые условия

1. **Счёт получателя** начинается с `03` (государственный счёт)
2. **ИНН плательщика != ИНН операции** (оплата за третье лицо)
3. **Признаки исполнительного документа** в назначении платежа

### Отличие от 4.17.1 и 4.17.2

| Правило | ИНН плательщика | Тип операции |
|---------|-----------------|--------------|
| `FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1` | = ИНН операции | Удержание из зарплаты |
| `FSSP_ENFORCEMENT_DEBT_WRITE_OFF_OUTGOING_4_17_2` | = ИНН операции | Списание за себя, type=06 |
| `FSSP_THIRD_PARTY_DEBT_PAYMENT_OUTGOING_4_17_3` | != ИНН операции | Оплата за третье лицо |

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
| `computation` | `amount` | Полная сумма |

---

## Тесты

| Тип | Файл | Статус |
|-----|------|--------|
| Positive | `FSSP_THIRD_PARTY_DEBT_PAYMENT_OUTGOING_4_17_3/P1.json` | ✅ |
| Negative | `FSSP_THIRD_PARTY_DEBT_PAYMENT_OUTGOING_4_17_3/N1.json` | ✅ |

**pytest:** `tests/kafka/categorizer/test_fssp_third_party_debt_payment_outgoing_4_17_3.py`

---

## Примеры операций

### Positive (правило срабатывает)

| Назначение платежа | Условие |
|---------------------|---------|
| "Оплата задолженности по ИП №12345/26/77001-ИП за третье лицо" | payer.inn != inn |
| "Исполнительный лист серия ФС №123456789 от 10.05.2026 по делу №А40-12345/2026" | payer.inn != inn |
| "Пост. суд. пристава-исполнителя о возбуждении исп. производства №54321/26/79003-ИП от 01.06.2026" | payer.inn != inn |

### Negative (правило НЕ срабатывает)

| Назначение платежа | Причина |
|---------------------|---------|
| "Удержано из заработной платы по исполнительному листу №ФС 123456789 от 01.06.2026" | Содержит `удержан` + `с доход` |
| "Алименты по исполнительному листу №123" | Содержит `алим` |
| "Оплата за товары по договору №123 от 01.06.2026" | Нет признаков ИП |

---

## Связанные правила

| Правило | Связь |
|---------|-------|
| `FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1` | Удержание из зарплаты (себя) |
| `FSSP_ENFORCEMENT_DEBT_WRITE_OFF_OUTGOING_4_17_2` | Списание за себя |

---

## История изменений

| Дата | PKAUSN | Изменение |
|------|--------|-----------|
| 2026-06-03 | PKAUSN-1717 | Добавлено правило |
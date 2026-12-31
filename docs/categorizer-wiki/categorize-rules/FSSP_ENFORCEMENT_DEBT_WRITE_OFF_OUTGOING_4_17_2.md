# FSSP_ENFORCEMENT_DEBT_WRITE_OFF_OUTGOING_4_17_2

## Общая информация

| Параметр | Значение |
|----------|----------|
| **Имя правила** | `FSSP_ENFORCEMENT_DEBT_WRITE_OFF_OUTGOING_4_17_2` |
| **Описание** | 4.17.2: Списание суммы задолженности в принудительном порядке в рамках исполнительного производства |
| **Приоритет** | 5 |
| **Раздел методички ФНС** | 4.17 |
| **Добавлено** | PKAUSN-1716 |
| **Статус** | ✅ Активно |

---

## Условие срабатывания (condition)

```spel
cashFlowDirection.name == 'OUTGOING'
and recipient != null
and recipient.account != null
and recipient.account.startsWith('03')
and payer != null
and inn != null
and payer.inn == inn
and operationType == '06'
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
2. **ИНН плательщика = ИНН операции** (самобухгалтерия, оплата за себя)
3. **operationType = '06'** (тип операции)
4. **Признаки исполнительного документа** в назначении платежа

### Исключения

Правило **НЕ срабатывает** если:
- Содержит маркеры удержания из зарплаты (`удержан` + `с доход`, `алим`, etc.)
- Это оплата за третье лицо (payer.inn != inn)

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
| Positive | `FSSP_ENFORCEMENT_DEBT_WRITE_OFF_OUTGOING_4_17_2/P1.json` | ✅ |
| Negative | `FSSP_ENFORCEMENT_DEBT_WRITE_OFF_OUTGOING_4_17_2/N1.json` | ✅ |

**pytest:** `tests/kafka/categorizer/test_fssp_enforcement_debt_write_off_outgoing_4_17_2.py`

---

## Связанные правила

| Правило | Связь |
|---------|-------|
| `FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1` | Удержание из зарплаты |
| `FSSP_THIRD_PARTY_DEBT_PAYMENT_OUTGOING_4_17_3` | Оплата за третье лицо |

---

## История изменений

| Дата | PKAUSN | Изменение |
|------|--------|-----------|
| 2026-06-02 | PKAUSN-1716 | Добавлено правило |
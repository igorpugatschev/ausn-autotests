# Тест-кейсы UC-20: Смена налогового режима

**Use Case:** UC-20  
**Kafka-топики:** `ausn.change-tax-regime-in` → `ausn.change-tax-regime-out`  
**Unit-тест:** `ChangeTaxRegimeConsumerTest.consumeFdReportRequestSuccessTest`  
**Всего тестов:** 3

---

## 📊 Сводная таблица

| ID | Название | Тип | Сценарий | Статус |
|----|----------|-----|----------|--------|
| TC-CTR-01 | Regular (полные данные) | Positive | Смена режима с полными данными | ✅ |
| TC-CTR-02 | Null IP Info | Positive | Без данных ИП | ✅ |
| TC-CTR-03 | Partial IP Info | Positive | Частичные данные ИП | ✅ |

---

## TC-CTR-01: Regular (полные данные)

**Тип:** Positive  
**Сценарий:** Смена налогового режима с полными данными

### Предусловия

1. Налогоплательщик зарегистрирован на АУСН
2. WireMock настроен на успешный ответ ФНС

### Шаги

1. Отправить `CHANGE_TAX_REGIME_REQUEST` в `ausn.change-tax-regime-in`
2. ausn-core создаёт запись в `change_tax_regime_process`
3. ausn-core отправляет запрос в ФНС
4. ausn-core получает ответ от ФНС
5. Отправка `CHANGE_TAX_REGIME_STATUS` в `ausn.change-tax-regime-out`

### Ожидаемый результат

**Входящее сообщение:**
```json
{
  "type": "CHANGE_TAX_REGIME_REQUEST",
  "body": {
    "id": "528b31a6-ec82-41c2-a11a-a5426fcee15a",
    "inn": "TEST_INN_1",
    "ipInformation": {
      "ipLastName": "TEST_LAST_NAME",
      "ipFirstName": "TEST_FIRST_NAME",
      "ipPatronymic": "TEST_PATRONYMIC"
    },
    "updateRequestDate": "2022-05-15T19:00:00Z",
    "taxObject": "INCOME",
    "dateUpdateType": "NEXT_YEAR"
  }
}
```

**Исходящее сообщение:**
```json
{
  "type": "CHANGE_TAX_REGIME_STATUS",
  "body": {
    "id": "528b31a6-ec82-41c2-a11a-a5426fcee15a",
    "status": "SUCCESS",
    "taxObject": "INCOME",
    "effectiveDate": "2023-01-01"
  }
}
```

**Критерии PASS:**
- ✅ `status` = SUCCESS
- ✅ `taxObject` = INCOME
- ✅ `effectiveDate` = следующий год

---

## TC-CTR-02: Null IP Info

**Тип:** Positive  
**Сценарий:** Смена режима без данных ИП

### Ожидаемый результат

**Входящее сообщение:**
```json
{
  "type": "CHANGE_TAX_REGIME_REQUEST",
  "body": {
    "id": "528b31a6-ec82-41c2-a11a-a5426fcee15a",
    "inn": "TEST_INN_1",
    "ipInformation": null,
    "updateRequestDate": "2022-05-15T19:00:00Z",
    "taxObject": "INCOME",
    "dateUpdateType": "NEXT_YEAR"
  }
}
```

**Критерии PASS:**
- ✅ Обработка прошла успешно
- ✅ `ipInformation` = null (допустимо)

---

## TC-CTR-03: Partial IP Info

**Тип:** Positive  
**Сценарий:** Смена режима с частичными данными ИП

### Ожидаемый результат

**Входящее сообщение:**
```json
{
  "type": "CHANGE_TAX_REGIME_REQUEST",
  "body": {
    "id": "528b31a6-ec82-41c2-a11a-a5426fcee15a",
    "inn": "TEST_INN_1",
    "ipInformation": {
      "ipLastName": "TEST_LAST_NAME"
      // ipFirstName и ipPatronymic отсутствуют
    },
    "updateRequestDate": "2022-05-15T19:00:00Z",
    "taxObject": "INCOME",
    "dateUpdateType": "NEXT_YEAR"
  }
}
```

**Критерии PASS:**
- ✅ Обработка прошла успешно
- ✅ Частичные данные ИП допустимы

---

## 📎 Тестовые данные

**Файлы:**
- `tax/regime/change_tax_regime_request.regular.json`
- `tax/regime/change_tax_regime_request.null_ipinfo.json`
- `tax/regime/change_tax_regime_request.partial_ipinfo.json`

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Kafka_Integration_Tests |
| **Папка** | `UC-20_Tax_Regime/Positive` |
| **Запросы** | `TC-CTR-01` ... `TC-CTR-03` |

---

**История изменений:**

| Дата | Версия | Изменение | Автор |
|------|--------|-----------|-------|
| 26.03.2026 | 1.0 | Первоначальная версия | Qwen Code |

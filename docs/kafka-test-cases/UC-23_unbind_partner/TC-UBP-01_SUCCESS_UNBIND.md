# Тест-кейсы UC-23: Отвязка партнёра (Unbind Partner)

**Use Case:** UC-23  
**Kafka-топики:** `ausn.unbind-partner-in` → `ausn.unbind-partner-out`  
**Unit-тест:** `UnbindPartnerConsumerTest.should read message from unbind-partner-in topic`  
**Всего тестов:** 1

---

## 📊 Сводная таблица

| ID | Название | Тип | Сценарий | Статус |
|----|----------|-----|----------|--------|
| TC-UBP-01 | Успешная отвязка | Positive | Отвязка партнёра по ИНН | ✅ |

---

## TC-UBP-01: Успешная отвязка

**Тип:** Positive  
**Сценарий:** Отвязка партнёра по запросу

### Предусловия

1. Партнёр привязан к налогоплательщику
2. Налогоплательщик существует в системе

### Шаги

1. Отправить `UNBIND_PARTNER_REQUEST` в `ausn.unbind-partner-in`
2. ausn-core создаёт запись в `unbind_partner_process`
3. ausn-core отправляет запрос в ФНС
4. ausn-core получает ответ от ФНС
5. Отправка `UNBIND_PARTNER_RESULT` в `ausn.unbind-partner-out`

### Ожидаемый результат

**Входящее сообщение:**
```json
{
  "type": "UNBIND_PARTNER_REQUEST",
  "body": {
    "inn": "9876543210",
    "id": "550e8400-e29b-41d4-a716-446655440000"
  }
}
```

**Исходящее сообщение:**
```json
{
  "type": "UNBIND_PARTNER_RESULT",
  "body": {
    "id": "550e8400-e29b-41d4-a716-446655440000",
    "inn": "9876543210",
    "status": "SUCCESS",
    "unboundDate": "2025-03-26"
  }
}
```

**Критерии PASS:**
- ✅ Сообщение отправлено в `ausn.unbind-partner-out`
- ✅ `status` = SUCCESS
- ✅ `inn` = "9876543210"
- ✅ `id` совпадает с запросом
- ✅ Запись создана в `unbind_partner_process`

---

## 📎 Тестовые данные

**Файлы:**
- `unbind/unbind_partner_request_message.json`

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Kafka_Integration_Tests |
| **Папка** | `UC-23_Unbind_Partner/Positive` |
| **Запрос** | `TC-UBP-01: UNBIND_PARTNER_REQUEST → SUCCESS` |
| **Match** | `exact` |

---

## 📝 Примечания

- Тест основан на unit-тесте `UnbindPartnerConsumerTest.should read message from unbind-partner-in topic`
- Проверяется базовый сценарий успешной отвязки
- Требуется WireMock для эмуляции ФНС

---

**История изменений:**

| Дата | Версия | Изменение | Автор |
|------|--------|-----------|-------|
| 26.03.2026 | 1.0 | Первоначальная версия | Qwen Code |

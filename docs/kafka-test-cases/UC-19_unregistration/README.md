# Тест-кейсы UC-19: Снятие с учёта (Unregistration)

**Use Case:** UC-19  
**Kafka-топики:** `ausn.unregistration-in` → `ausn.unregistration-out`  
**Unit-тест:** `UnregistrationConsumerTest.unregistrationKafkaListenerSuccessTest`  
**Всего тестов:** 3

---

## 📊 Сводная таблица

| ID | Название | Тип | Сценарий | Статус |
|----|----------|-----|----------|--------|
| TC-UNR-01 | Базовое снятие с учёта | Positive | С dateEshn | ✅ |
| TC-UNR-02 | Nullable date ESHN | Positive | dateEshn = null | ✅ |
| TC-UNR-03 | Nullable date USN | Positive | dateUsn = null | ✅ |

---

## TC-UNR-01: Базовое снятие с учёта

**Тип:** Positive  
**Сценарий:** Снятие с учёта по собственному желанию

### Предусловия

1. Налогоплательщик зарегистрирован на АУСН
2. Профиль существует в системе (WireMock)

### Шаги

1. Отправить `UNREGISTRATION` в `ausn.unregistration-in`
2. ausn-core создаёт запись в `unregistration_process`
3. ausn-core отправляет запрос в ФНС
4. ausn-core получает ответ от ФНС
5. Отправка `UNREGISTRATION_STATUS` в `ausn.unregistration-out`

### Ожидаемый результат

**Входящее сообщение:**
```json
{
  "type": "UNREGISTRATION",
  "body": {
    "inn": "TEST_INN_1",
    "id": "TEST_ID_1",
    "ulInformation": {
      "organizationName": "TEST_ORG",
      "kpp": "TEST_KPP"
    },
    "reason": "OWN_FREE_WILL",
    "usnRegister": 1,
    "eshnRegister": 1,
    "eshnRequisites": {
      "dateEshn": 1
    }
  }
}
```

**Исходящее сообщение:**
```json
{
  "type": "UNREGISTRATION_STATUS",
  "body": {
    "id": "TEST_ID_1",
    "inn": "TEST_INN_1",
    "status": "SUCCESS",
    "unregisteredDate": "2025-03-26"
  }
}
```

**Критерии PASS:**
- ✅ Сообщение отправлено в `ausn.unregistration-out`
- ✅ `status` = SUCCESS
- ✅ `id` совпадает с запросом
- ✅ Запись создана в `unregistration_process`

---

## TC-UNR-02: Nullable date ESHN

**Тип:** Positive  
**Сценарий:** Снятие с учёта без даты ЕШН

### Ожидаемый результат

**Входящее сообщение:**
```json
{
  "type": "UNREGISTRATION",
  "body": {
    "inn": "TEST_INN_1",
    "id": "TEST_ID_1",
    "ulInformation": {
      "organizationName": "TEST_ORG",
      "kpp": "TEST_KPP"
    },
    "reason": "OWN_FREE_WILL",
    "usnRegister": 1,
    "eshnRegister": 1,
    "eshnRequisites": {
      "dateEshn": null
    }
  }
}
```

**Критерии PASS:**
- ✅ Обработка прошла успешно
- ✅ `dateEshn` = null (допустимо)

---

## TC-UNR-03: Nullable date USN

**Тип:** Positive  
**Сценарий:** Снятие с учёта без даты УСН

### Ожидаемый результат

**Входящее сообщение:**
```json
{
  "type": "UNREGISTRATION",
  "body": {
    "inn": "TEST_INN_1",
    "id": "TEST_ID_1",
    "ulInformation": {
      "organizationName": "TEST_ORG",
      "kpp": "TEST_KPP"
    },
    "reason": "OWN_FREE_WILL",
    "usnRegister": 0,
    "eshnRegister": 1,
    "eshnRequisites": {
      "dateEshn": 1
    }
  }
}
```

**Критерии PASS:**
- ✅ Обработка прошла успешно
- ✅ `usnRegister` = 0 (не применяется)
- ✅ `dateUsn` = null (допустимо)

---

## 📎 Тестовые данные

**Файлы:**
- `unregistration/unregistration_dto.message.json`
- `unregistration/unregistration_dto.nullable_date_eshn.json`
- `unregistration/unregistration_dto.nullable_date_usn.json`

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Kafka_Integration_Tests |
| **Папка** | `UC-19_Unregistration/Positive` |
| **Запросы** | `TC-UNR-01` ... `TC-UNR-03` |

---

## 📝 Примечания

- Тесты основаны на unit-тесте `UnregistrationConsumerTest.unregistrationKafkaListenerSuccessTest`
- Проверяются 3 варианта: базовый, с null dateEshn, с null dateUsn
- WireMock требуется для эмуляции профилей в ФНС

---

**История изменений:**

| Дата | Версия | Изменение | Автор |
|------|--------|-----------|-------|
| 26.03.2026 | 1.0 | Первоначальная версия | Qwen Code |

# PKAUSN-T7: CANCEL_DOCUMENT. Отмена заявок

**Use Case:** UC-4 (Cancel Application)  
**Тип:** Integration  
**Kafka-топики:** `ausn.cancel-document-in` → `ausn.cancel-document-out`  
**Статус:** ✅ Approved (Zephyr Scale)

---

## 📋 Предусловия

1. Перейти на UI Kafka в список топиков: `http://localhost:8080/topics`
2. Подготовить ИНН, который использовался в методах REGISTRATION/UNREGISTRATION/CHANGE_TAX_REGIME

## 🔧 Шаги

### 1. Выбор ИНН

**Test Data:** `966811712595` (метод REGISTRATION)

**Ожидаемый:** ИНН выбран

### 2. Переход в топик

Перейти в kafka-ui в топик `ausn.cancel-document-in`

**Ожидаемый:** Топик открыт

### 3. Отправка сообщения

1. Нажать на кнопку **Produce Record**
2. Выбрать значения:
   - **COMPRESSION TYPE:** UNCOMPRESSED
   - **VALUE TYPE:** JSON

**Ожидаемый:** Открылась страница Produce Kafka record

### 4. Проверка ответа

Перейти в автоматически созданный топик `ausn.cancel-document-out`

**Ожидаемый ответ:**

```json
{
  "type": "CANCEL_DOCUMENT_STATUS",
  "body": {
    "type": "REGISTRATION",
    "documentId": "ed3fcd35-2645-4fa1-b41e-e675dfc83e78",
    "id": "80da4ee2-4d63-4e71-9763-db6d322c26fa",
    "status": "COMPLETED",
    "refusalToAccept": []
  }
}
```

---

## ✅ Ожидаемый результат

- Статус: `COMPLETED`
- Тип документа: `REGISTRATION`, `UNREGISTRATION`, или `CHANGE_TAX_REGIME`
- `documentId` — UUID отменённого документа
- `refusalToAccept` — пустой массив (успех) или список причин отказа

---

## 📎 Тестовые данные

### Пример сообщения (REQUEST)

```json
{
  "type": "CANCEL_DOCUMENT",
  "body": {
    "inn": "966811712595",
    "documentId": "ed3fcd35-2645-4fa1-b41e-e675dfc83e78",
    "documentType": "REGISTRATION",
    "cancelReason": "TEST_CANCEL"
  }
}
```

### Пример ответа (RESPONSE)

```json
{
  "type": "CANCEL_DOCUMENT_STATUS",
  "body": {
    "type": "REGISTRATION",
    "documentId": "ed3fcd35-2645-4fa1-b41e-e675dfc83e78",
    "id": "80da4ee2-4d63-4e71-9763-db6d322c26fa",
    "status": "COMPLETED",
    "refusalToAccept": []
  }
}
```

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | `AUSN_Kafka_Messages.postman_collection.json` |
| **Папка** | `UC-4_Cancel_Application/` |
| **Запрос** | `PKAUSN-T7: CANCEL_DOCUMENT. Отмена заявок` |
| **Match** | `exact` |

---

## 🔍 Проверка в БД

```sql
-- Проверка отменённого документа
SELECT * FROM applications a 
WHERE a.id = 'ed3fcd35-2645-4fa1-b41e-e675dfc83e78'
  AND a.status = 'CANCELLED';

-- Проверка Kafka-сообщений
SELECT * FROM message_requests mr 
WHERE mr.document_id = 'ed3fcd35-2645-4fa1-b41e-e675dfc83e78';
```

---

## ⚠️ Примечания

1. **Типы документов для отмены:**
   - `REGISTRATION` — заявление на регистрацию
   - `UNREGISTRATION` — заявление на снятие с учёта
   - `CHANGE_TAX_REGIME` — заявление на смену налогового режима

2. **Возможные статусы:**
   - `COMPLETED` — успешно отменено
   - `ERROR` — ошибка отмены
   - `IN_PROGRESS` — в процессе обработки

3. **Причины отказа** (в `refusalToAccept`):
   - Документ уже обработан
   - Документ не найден
   - Недостаточно прав

---

## 📊 Метрики

| Метрика | Значение |
|---------|----------|
| **Время обработки** | < 5 секунд |
| **Размер сообщения** | ~500 байт |
| **Частота** | По требованию |

---

**История изменений:**

| Дата | Версия | Изменение | Автор |
|------|--------|-----------|-------|
| 27.03.2026 | 1.0 | Создано на основе Zephyr Scale | Qwen Code |

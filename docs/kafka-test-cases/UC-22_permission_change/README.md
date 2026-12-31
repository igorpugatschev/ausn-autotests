# PKAUSN-T13: CHANGE_PERMISSIONS_REQUEST. Изменение группы прав

**Use Case:** UC-22 (Permission Change)  
**Тип:** Integration  
**Kafka-топики:** `ausn.change-permission-in` → `ausn.change-permission-out`  
**Статус:** ✅ Approved (Zephyr Scale)

---

## 📋 Предусловия

1. Перейти на UI Kafka в список топиков
2. Подготовить ИНН налогоплательщика

## 🔧 Шаги

### 1. Выбор ИНН

**Test Data:** `451389168278`

**Ожидаемый:** ИНН выбран

### 2. Переход в топик

Перейти в kafka-ui в топик `ausn.change-permission-in`

**Ожидаемый:** Топик открыт

### 3. Отправка сообщения

1. Нажать на кнопку **Produce Record**
2. Выбрать значения:
   - **COMPRESSION TYPE:** UNCOMPRESSED
   - **VALUE TYPE:** JSON

**Ожидаемый:** Открылась страница Produce Kafka record

### 4. Проверка ответа

Перейти в автоматически созданный топик `ausn.change-permission-out`

**Ожидаемый ответ:**

```json
{
  "type": "CHANGE_PERMISSIONS_STATUS",
  "body": {
    "id": "e2af838d-c062-45fb-9a7b-239058104452",
    "result": "COMPLETED",
    "inn": "451389168278",
    "permission": "AGGREGATES",
    "processingTime": "2025-04-08"
  }
}
```

---

## ✅ Ожидаемый результат

- Статус: `COMPLETED`
- Группа прав изменена
- `processingTime` — дата обработки

---

## 📎 Тестовые данные

### Пример сообщения (REQUEST)

```json
{
  "type": "CHANGE_PERMISSIONS_REQUEST",
  "body": {
    "inn": "451389168278",
    "permission": "AGGREGATES",
    "requestId": "e2af838d-c062-45fb-9a7b-239058104452"
  }
}
```

### Пример ответа (RESPONSE)

```json
{
  "type": "CHANGE_PERMISSIONS_STATUS",
  "body": {
    "id": "e2af838d-c062-45fb-9a7b-239058104452",
    "result": "COMPLETED",
    "inn": "451389168278",
    "permission": "AGGREGATES",
    "processingTime": "2025-04-08"
  }
}
```

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | `AUSN_Kafka_Messages.postman_collection.json` |
| **Папка** | `UC-22_Permission_Change/` |
| **Запрос** | `PKAUSN-T13: CHANGE_PERMISSIONS_REQUEST` |
| **Match** | `exact` |

---

## 🔍 Проверка в БД

```sql
-- Проверка группы прав
SELECT * FROM taxpayers t 
WHERE t.inn = '451389168278';

-- Проверка истории изменений прав
SELECT * FROM permission_change_history pch 
WHERE pch.inn = '451389168278'
ORDER BY pch.created_at DESC;
```

---

## ⚠️ Примечания

1. **Допустимые группы прав:**
   - `DEFAULT` — базовые права
   - `AGGREGATES` — права агрегатора
   - `TAXES` — налоговые права

2. **Возможные результаты:**
   - `COMPLETED` — успешно
   - `ERROR` — ошибка
   - `IN_PROGRESS` — в процессе

---

**История изменений:**

| Дата | Версия | Изменение | Автор |
|------|--------|-----------|-------|
| 27.03.2026 | 1.0 | Создано на основе Zephyr Scale | Qwen Code |

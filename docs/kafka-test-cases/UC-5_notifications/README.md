# PKAUSN-T15: NOTIFICATIONS_STATUS. Оповещения

**Use Case:** UC-5 (Notifications)  
**Тип:** Integration  
**Kafka-топики:** `ausn.notifications-status-in` → `ausn.notifications-status-out`  
**Статус:** ✅ Approved (Zephyr Scale)

---

## 📋 Предусловия

1. Перейти на UI Kafka в список топиков
2. Подготовить ИНН, зарегистрированный в АУСН

## 🔧 Шаги

### 1. Выбор ИНН

**Test Data:** `451389168278`

**Ожидаемый:** ИНН выбран (зарегистрирован в АУСН)

### 2. Переход в топик

Перейти в kafka-ui в топик `ausn.notifications-status-out`

**Ожидаемый:** Топик открыт

### 3. Отправка сообщения

1. Нажать на кнопку **Produce Record**
2. Выбрать значения:
   - **COMPRESSION TYPE:** UNCOMPRESSED
   - **VALUE TYPE:** JSON

**Ожидаемый:** Открылась страница Produce Kafka record

### 4. Проверка ответа

Перейти в автоматически созданный топик

**Ожидаемый ответ:**

```json
{
  "type": "NOTIFICATIONS_STATUS_RESPONSE",
  "body": {
    "notificationList": [
      {
        "inn": "451389168278",
        "notificationInfoList": [
          {
            "id": "820a5acd-0c89-4556-9b5e-7a319b8184b8",
            "status": "ARCHIVED"
          }
        ]
      }
    ]
  }
}
```

---

## ✅ Ожидаемый результат

- Статус: `SUCCESS`
- `notificationList` — массив уведомлений
- Каждое уведомление содержит:
  - `inn` — ИНН налогоплательщика
  - `notificationInfoList` — список статусов уведомлений
  - `id` — UUID уведомления
  - `status` — новый статус (`ARCHIVED`, `ACKNOWLEDGED`, `UNACKNOWLEDGED`)

---

## 📎 Тестовые данные

### Пример сообщения (REQUEST)

```json
{
  "type": "NOTIFICATIONS_STATUS_UPDATE",
  "body": {
    "inn": "451389168278",
    "notificationIds": [
      "820a5acd-0c89-4556-9b5e-7a319b8184b8"
    ],
    "newStatus": "ARCHIVED"
  }
}
```

### Пример ответа (RESPONSE)

```json
{
  "type": "NOTIFICATIONS_STATUS_RESPONSE",
  "body": {
    "notificationList": [
      {
        "inn": "451389168278",
        "notificationInfoList": [
          {
            "id": "820a5acd-0c89-4556-9b5e-7a319b8184b8",
            "status": "ARCHIVED"
          }
        ]
      }
    ]
  }
}
```

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | `AUSN_Kafka_Messages.postman_collection.json` |
| **Папка** | `UC-5_Notifications/` |
| **Запрос** | `PKAUSN-T15: NOTIFICATIONS_STATUS. Оповещения` |
| **Match** | `exact` |

---

## 🔍 Проверка в БД

```sql
-- Проверка статуса уведомления
SELECT * FROM notifications n 
WHERE n.id = '820a5acd-0c89-4556-9b5e-7a319b8184b8';

-- Проверка истории изменений
SELECT * FROM notification_history nh 
WHERE nh.notification_id = '820a5acd-0c89-4556-9b5e-7a319b8184b8'
ORDER BY nh.created_at DESC;
```

---

## ⚠️ Примечания

1. **Допустимые статусы:**
   - `ARCHIVED` — архивировано
   - `ACKNOWLEDGED` — прочитано
   - `UNACKNOWLEDGED` — не прочитано

2. **Массовое обновление:**
   - Можно обновить статус нескольких уведомлений одновременно
   - Все уведомления должны принадлежать одному ИНН

3. **Валидация:**
   - ИНН должен существовать в системе
   - Уведомления должны существовать
   - Статус должен быть допустимым значением enum

---

## 📊 Метрики

| Метрика | Значение |
|---------|----------|
| **Время обработки** | < 3 секунд |
| **Размер сообщения** | ~300 байт |
| **Частота** | По требованию |

---

**История изменений:**

| Дата | Версия | Изменение | Автор |
|------|--------|-----------|-------|
| 27.03.2026 | 1.0 | Создано на основе Zephyr Scale | Qwen Code |

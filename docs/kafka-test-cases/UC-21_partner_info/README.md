# PKAUSN-T5: TAXPAYER_INFO_UPDATE. Детальная информация по НП

**Use Case:** UC-21 (Partner Info)  
**Тип:** Integration  
**Kafka-топик:** `ausn.taxpayer-info-update`  
**Статус:** ✅ Approved (Zephyr Scale)

---

## 📋 Предусловия

1. Перейти на UI Kafka в список топиков
2. Подготовить ИНН налогоплательщика

## 🔧 Шаги

### 1. Переход в топик

Перейти в kafka-ui в топик `ausn.taxpayer-info-update`

**Ожидаемый:** Топик открыт

### 2. Отправка сообщения

1. Нажать на кнопку **Produce Record**
2. Выбрать значения:
   - **COMPRESSION TYPE:** UNCOMPRESSED
   - **VALUE TYPE:** JSON

**Ожидаемый:** Открылась страница Produce Kafka record

### 3. Проверка ответа

Перейти в автоматически созданный топик (если есть ответ)

**Ожидаемый ответ:**

```json
{
  "type": "TAXPAYER_INFO",
  "body": {
    "inn": "900000000031",
    "name": "ИП Тестовый Пользователь 05",
    "taxObject": "INCOME",
    "regionCode": "77",
    "registrationDate": "2024-01-15"
  }
}
```

---

## ✅ Ожидаемый результат

- Статус: `SUCCESS`
- Информация о налогоплательщике обновлена
- Данные синхронизированы с ФНС

---

## 📎 Тестовые данные

### Пример сообщения

```json
{
  "type": "TAXPAYER_INFO_UPDATE",
  "body": {
    "inn": "900000000031",
    "name": "ИП Тестовый Пользователь 05",
    "taxObject": "INCOME",
    "regionCode": "77",
    "registrationDate": "2024-01-15",
    "contactPerson": {
      "firstName": "Иван",
      "lastName": "Иванов",
      "phone": "+79991234567",
      "email": "test@example.com"
    }
  }
}
```

---

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | `AUSN_Kafka_Messages.postman_collection.json` |
| **Папка** | `UC-21_Partner_Info/` |
| **Запрос** | `PKAUSN-T5: TAXPAYER_INFO_UPDATE` |
| **Match** | `exact` |

---

## 🔍 Проверка в БД

```sql
-- Проверка информации о налогоплательщике
SELECT * FROM taxpayers t 
WHERE t.inn = '900000000031';

-- Проверка истории обновлений
SELECT * FROM taxpayer_update_history tuh 
WHERE tuh.inn = '900000000031'
ORDER BY tuh.created_at DESC;
```

---

## ⚠️ Примечания

1. **Обновляемые поля:**
   - `name` — название организации/ФИО ИП
   - `taxObject` — объект налогообложения
   - `regionCode` — код региона
   - `contactPerson` — контактное лицо

2. **Источники данных:**
   - ФНС (ЕГРЮЛ/ЕГРИП)
   - ДБО (банк)
   - Ручное обновление

---

**История изменений:**

| Дата | Версия | Изменение | Автор |
|------|--------|-----------|-------|
| 27.03.2026 | 1.0 | Создано на основе Zephyr Scale | Qwen Code |

# 📦 Kafka сообщения по топикам

## 📁 Структура директории

В этой директории хранятся Kafka сообщения, сгруппированные по топикам.

```
kafka_topics/
├── ausn.taxpayer-info-update.json       # Обновление информации о НП
├── ausn.cancel-document-in.json         # Отмена заявок
├── ausn.tax-calculation-in.json         # Запрос расчёта налоговой базы
├── ausn.income-sums-in.json             # Запрос деталировки выручки
├── ausn.fd-report-in.json               # Запрос детализации ККТ
├── ausn.pit-report-in.json              # Отчёт НДФЛ
├── ausn.change-permission-in.json       # Смена прав банка
├── ausn.change-tax-regime-in.json       # Смена объекта налогообложения
└── ausn.notifications-status-in.json    # Статусы уведомлений
```

---

## 📊 Формат файла

Каждый файл имеет следующую структуру:

```json
{
  "metadata": {
    "topic": "имя_топика",
    "description": "Описание топика",
    "direction": "in|out",
    "message_count": 1
  },
  "messages": [
    {
      "test_key": "PKAUSN-T{номер}",
      "test_name": "Название теста",
      "message": {
        "type": "Тип сообщения",
        "body": { ... }
      },
      "expected_response_topic": "ausn.xxx-out",
      "expected_response": { ... },
      "taxpayer_source": "taxpayersItems.json|active-taxpayers.json"
    }
  ]
}
```

---

## 📋 Описание топиков

### 1. `ausn.taxpayer-info-update.json`

**Топик:** `ausn.taxpayer-info-update`  
**Назначение:** Обновление информации о налогоплательщике  
**Сообщений:** 1  
**Тест:** PKAUSN-T5

**Пример использования:**
```python
import json
from pathlib import Path

with open('data/kafka_topics/ausn.taxpayer-info-update.json') as f:
    data = json.load(f)

message = data['messages'][0]['message']
# Отправка в Kafka ...
```

---

### 2. `ausn.cancel-document-in.json`

**Топик:** `ausn.cancel-document-in`  
**Назначение:** Отмена заявок (регистрация/снятие/смена объекта)  
**Сообщений:** 1  
**Тест:** PKAUSN-T7

**Типы отменяемых заявок:**
- `REGISTRATION` - Регистрация
- `UNREGISTRATION` - Снятие с учёта
- `CHANGE_TAX_REGIME` - Смена объекта налогообложения

---

### 3. `ausn.tax-calculation-in.json`

**Топик:** `ausn.tax-calculation-in`  
**Назначение:** Запрос расчёта налоговой базы за период  
**Сообщений:** 1  
**Тест:** PKAUSN-T8

**Параметры запроса:**
- `inn` - ИНН налогоплательщика
- `yearFrom`, `monthFrom` - Начало периода
- `yearTo`, `monthTo` - Конец периода

---

### 4. `ausn.income-sums-in.json`

**Топик:** `ausn.income-sums-in`  
**Назначение:** Запрос деталировки выручки по датам  
**Сообщений:** 1  
**Тест:** PKAUSN-T9

---

### 5. `ausn.fd-report-in.json`

**Топик:** `ausn.fd-report-in`  
**Назначение:** Запрос детализации ККТ  
**Сообщений:** 1  
**Тест:** PKAUSN-T10

---

### 6. `ausn.pit-report-in.json`

**Топик:** `ausn.pit-report-in`  
**Назначение:** Отчёт НДФЛ (расчёт и отправка в ФНС)  
**Сообщений:** 1  
**Тест:** PKAUSN-T12

**Структура сообщения:**
- `id` - Уникальный идентификатор отчёта
- `paymentDate` - Дата платежа
- `inn` - ИНН налогоплательщика
- `amount` - Общая сумма
- `employees` - Список сотрудников с доходами

**Ожидаемый ответ:** `PIT_REPORT_RESULT` со статусом `SUCCESS`

---

### 7. `ausn.change-permission-in.json`

**Топик:** `ausn.change-permission-in`  
**Назначение:** Запрос на изменение группы прав банка  
**Сообщений:** 1  
**Тест:** PKAUSN-T13

**Доступные права:**
- `DEFAULT` - Базовые права
- `AGGREGATES` - Расширенные (начисления)
- `TAXES` - Полные (НДФЛ, сотрудники)

---

### 8. `ausn.change-tax-regime-in.json`

**Топик:** `ausn.change-tax-regime-in`  
**Назначение:** Смена объекта налогообложения  
**Сообщений:** 1  
**Тест:** PKAUSN-T14

**Объекты налогообложения:**
- `INCOME` - Доходы
- `INCOME_MINUS_EXPENSES` - Доходы минус расходы

**Типы дат обновления:**
- `NEXT_YEAR` - С 1 января следующего года
- `NEXT_MONTH` - С 1 числа следующего месяца

---

### 9. `ausn.notifications-status-in.json`

**Топик:** `ausn.notifications-status-in`  
**Назначение:** Обновление статуса уведомлений  
**Сообщений:** 1  
**Тест:** PKAUSN-T15

**Статусы уведомлений:**
- `UNACKNOWLEDGED` - Не прочитано
- `ACKNOWLEDGED` - Прочитано
- `ARCHIVED` - В архиве

---

### 10. `operation-categorizer.operation-in.json`

**Топик:** `operation-categorizer.operation-in`  
**Назначение:** Операции для категоризации  
**Сообщений:** 1  
**Тест:** PKAUSN-T16

**Направление денежного потока:**
- `INCOMING` - Входящая операция
- `OUTGOING` - Исходящая операция

**Ожидаемый ответ:** Разметка операции с `taxBaseCode`

---

## 🔗 Связанные файлы

- [`taxpayersItems.json`](../taxpayersItems.json) - Незарегистрированные НП
- [`active-taxpayers.json`](../active-taxpayers.json) - Зарегистрированные НП
- [`kafka_messages.json`](../kafka_messages.json) - Общий файл со всеми сообщениями
- [`all_operations_list.md`](../all_operations_list.md) - Список операций для категоризации

---

## 🚀 Использование

### Загрузка сообщения для конкретного топика

```python
import json
from pathlib import Path

# Загрузка сообщения для топика
topic_file = Path('data/kafka_topics/ausn.pit-report-in.json')
with open(topic_file) as f:
    topic_data = json.load(f)

# Получение первого сообщения
message = topic_data['messages'][0]['message']

# Отправка в Kafka
await kafka_client.send_message(
    topic=topic_data['metadata']['topic'],
    message=message
)
```

### Итерация по всем сообщениям топика

```python
for msg_data in topic_data['messages']:
    print(f"Тест: {msg_data['test_key']} - {msg_data['test_name']}")
    print(f"Топик: {topic_data['metadata']['topic']}")
    print(f"Источник данных: {msg_data.get('taxpayer_source', 'N/A')}")
```

---

## 📊 Статистика

| Топик | Сообщений | Направление | Тесты |
|-------|-----------|-------------|-------|
| `ausn.taxpayer-info-update` | 1 | in | PKAUSN-T5 |
| `ausn.cancel-document-in` | 1 | in | PKAUSN-T7 |
| `ausn.tax-calculation-in` | 1 | in | PKAUSN-T8 |
| `ausn.income-sums-in` | 1 | in | PKAUSN-T9 |
| `ausn.fd-report-in` | 1 | in | PKAUSN-T10 |
| `ausn.pit-report-in` | 1 | in | PKAUSN-T12 |
| `ausn.change-permission-in` | 1 | in | PKAUSN-T13 |
| `ausn.change-tax-regime-in` | 1 | in | PKAUSN-T14 |
| `ausn.notifications-status-in` | 1 | in | PKAUSN-T15 |
| `operation-categorizer.operation-in` | 1 | in | PKAUSN-T16 |
| **ИТОГО** | **10** | **in** | **10** |

---

**Дата обновления:** 2026-03-11  
**Статус:** ✅ АКТУАЛЬНО

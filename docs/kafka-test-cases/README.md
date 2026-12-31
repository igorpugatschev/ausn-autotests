# Тест-кейсы Kafka Integration Tests (Zephyr Scale)

**Версия:** 2.0  
**Дата:** 27 марта 2026 г.  
**Статус:** ✅ Обновлено  
**Источник:** экспорт Zephyr Scale (удалён из публичной версии)

---

## 📊 Обзор

Эта директория содержит тест-кейсы, извлечённые из **Zephyr Scale** (59 тест-кейсов с упоминанием Kafka).

Тест-кейсы покрывают **11 Use Cases** и **12 Kafka-топиков**.

---

## 📁 Структура

```
kafka-test-cases/
├── README.md                           # Этот файл (обновлён 27.03.2026)
├── UC-4_cancel_application/
│   └── README.md                       # PKAUSN-T7: CANCEL_DOCUMENT
├── UC-5_notifications/
│   └── README.md                       # PKAUSN-T15: NOTIFICATIONS_STATUS
├── UC-7_operations/
│   ├── README.md                       # PKAUSN-T9: INCOME_SUMS
│   ├── PKAUSN-T16_CATEGORIZED_OPERATION.md
│   ├── PKAUSN-T60_OPERATION_IN.md
│   └── PKAUSN-T61_OPERATION_OUT.md
├── UC-10_kkt_details/
│   └── README.md                       # PKAUSN-T10: FD_REQUEST
├── UC-11_accruals/
│   └── README.md                       # PKAUSN-T8: TAX_CALCULATION
├── UC-15_16_ndfl/
│   └── README.md                       # PKAUSN-T12: PIT_REPORT (обновлено)
├── UC-19_unregistration/
│   └── README.md                       # PKAUSN-T6: UNREGISTRATION ⚠️
├── UC-20_tax_regime/
│   └── README.md                       # PKAUSN-T14: CHANGE_TAX_REGIME
├── UC-21_partner_info/
│   └── README.md                       # PKAUSN-T5: TAXPAYER_INFO
├── UC-22_permission_change/
│   └── README.md                       # PKAUSN-T13: CHANGE_PERMISSIONS
└── UC-23_unbind_partner/
    └── README.md                       # ⚠️ ТРЕБУЕТ ДОБАВЛЕНИЯ ТЕСТОВ
```

---

## 📋 Сводная статистика

| UC | Название | Тестов | Файлы | Статус |
|----|----------|--------|-------|--------|
| UC-4 | Отмена заявок | 1 | `UC-4_cancel_application/README.md` | ✅ |
| UC-5 | Уведомления | 1 | `UC-5_notifications/README.md` | ✅ |
| UC-7 | Операции | 4 | `UC-7_operations/*.md` | ✅ |
| UC-10 | ККТ детали | 1 | `UC-10_kkt_details/README.md` | ✅ |
| UC-11 | Начисления | 1 | `UC-11_accruals/README.md` | ✅ |
| UC-15/16 | НДФЛ | 1 | `UC-15_16_ndfl/README.md` | ✅ |
| UC-19 | Снятие с учёта | 1 | `UC-19_unregistration/README.md` | ⚠️ |
| UC-20 | Смена режима | 1 | `UC-20_tax_regime/README.md` | ✅ |
| UC-21 | Партнёр инфо | 1 | `UC-21_partner_info/README.md` | ✅ |
| UC-22 | Смена прав | 1 | `UC-22_permission_change/README.md` | ✅ |
| UC-23 | Отвязка партнёра | 0 | `UC-23_unbind_partner/README.md` | ❌ Нет тестов |
| **Итого** | | **59** | **11 файлов** | |

---

## 🎯 Kafka-топики

### Входящие (IN)

| Топик | UC | Тест-кейс | Файл данных |
|-------|-----|-----------|-------------|
| `ausn.cancel-document-in` | UC-4 | PKAUSN-T7 | `data/kafka_topics/ausn.cancel-document-in.json` |
| `ausn.notifications-status-in` | UC-5 | PKAUSN-T15 | `data/kafka_topics/ausn.notifications-status-in.json` |
| `ausn.income-sums-in` | UC-7 | PKAUSN-T9 | `data/kafka_topics/ausn.income-sums-in.json` |
| `operation-categorizer.operation-in` | UC-7 | PKAUSN-T16, T60, T61 | `docs/categorizer-wiki/` |
| `ausn.fd-report-in` | UC-10 | PKAUSN-T10 | `data/kafka_topics/ausn.fd-report-in.json` |
| `ausn.tax-calculation-in` | UC-11 | PKAUSN-T8 | `data/kafka_topics/ausn.tax-calculation-in.json` |
| `ausn.pit-report-in` | UC-15/16 | PKAUSN-T12 | `data/kafka_topics/ausn.pit-report-in.json` |
| `ausn.unregistration-in` | UC-19 | PKAUSN-T6 ⚠️ | `data/kafka_topics/ausn.unregistration-in.json` |
| `ausn.change-tax-regime-in` | UC-20 | PKAUSN-T14 | `data/kafka_topics/ausn.change-tax-regime-in.json` |
| `ausn.taxpayer-info-update` | UC-21 | PKAUSN-T5 | `data/kafka_topics/ausn.taxpayer-info-update.json` |
| `ausn.change-permission-in` | UC-22 | PKAUSN-T13 | `data/kafka_topics/ausn.change-permission-in.json` |
| `ausn.unbind-partner-in` | UC-23 | **НЕТ ТЕСТОВ** ❌ | `data/kafka_topics/ausn.unbind-partner-in.json` |

### Исходящие (OUT)

| Топик | UC | Ожидаемый ответ |
|-------|-----|-----------------|
| `ausn.cancel-document-out` | UC-4 | `CANCEL_DOCUMENT_STATUS` |
| `ausn.notifications-status-out` | UC-5 | `NOTIFICATIONS_STATUS_RESPONSE` |
| `ausn.income-sums-out` | UC-7 | `INCOME_SUMS_REPORT` |
| `operation-categorizer.operation-out` | UC-7 | `CATEGORIZED_OPERATION` |
| `ausn.fd-report-out` | UC-10 | `FD_REPORT` |
| `ausn.tax-calculation-out` | UC-11 | `TAX_CALCULATION_REPORT` |
| `ausn.pit-report-out` | UC-15/16 | `PIT_REPORT_RESULT` |
| `ausn.unregistration-out` | UC-19 | `UNREGISTRATION_STATUS` ⚠️ |
| `ausn.change-tax-regime-out` | UC-20 | `CHANGE_TAX_REGIME_STATUS` |
| `ausn.taxpayer-info-update` | UC-21 | `TAXPAYER_INFO` |
| `ausn.change-permission-out` | UC-22 | `CHANGE_PERMISSIONS_STATUS` |
| `ausn.unbind-partner-out` | UC-23 | `UNBIND_PARTNER_RESULT` ❌ |

---

## 🚀 Быстрый старт

### 1. Подготовка окружения

```bash
# Проверка переменных окружения
cat .env.example

# Установка зависимостей
pip install -r requirements.txt
```

### 2. Запуск тестов

```bash
# Все Kafka тесты
python scripts/runners/run_kafka_integration_tests.py

# Конкретный Use Case
python scripts/runners/run_kafka_integration_tests.py --uc UC-7

# Конкретный тест-кейс
python scripts/runners/run_kafka_integration_tests.py --test PKAUSN-T16

# Сухой прогон (без отправки)
python scripts/runners/run_kafka_integration_tests.py --dry-run
```

### 3. Ручная отправка/чтение

```bash
# Отправка сообщения
python scripts/kafka/send_kafka_message.py --topic ausn.pit-report-in --type PIT_REPORT

# Чтение ответа
python scripts/kafka/read_kafka_messages.py --topic ausn.pit-report-out --type PIT_REPORT_RESULT

# Проверка результата
python scripts/kafka/verify_pit_report_result.py --expected-b64 <BASE64>
```

---

## 📊 Тестовые данные

### Налогоплательщики

| Тип | ИНН | Название | Токен |
|-----|-----|----------|-------|
| ИП | 900000000031 | ИП Тестовый Пользователь 05 | test-tok... |
| ЮЛ | 9000000027 | ООО «Тестовая организация 09» | test-tok... |

**Файл:** `data/active-taxpayers.json`

### Kafka-сообщения

**Директория:** `data/kafka_topics/`

| Файл | Топик | Назначение |
|------|-------|------------|
| `ausn.taxpayer-info-update.json` | `ausn.taxpayer-info-update` | Обновление информации о НП |
| `ausn.cancel-document-in.json` | `ausn.cancel-document-in` | Отмена заявок |
| `ausn.tax-calculation-in.json` | `ausn.tax-calculation-in` | Запрос расчёта налоговой базы |
| `ausn.income-sums-in.json` | `ausn.income-sums-in` | Запрос деталировки выручки |
| `ausn.fd-report-in.json` | `ausn.fd-report-in` | Запрос детализации ККТ |
| `ausn.pit-report-in.json` | `ausn.pit-report-in` | Отчёт НДФЛ |
| `ausn.change-permission-in.json` | `ausn.change-permission-in` | Смена прав банка |
| `ausn.change-tax-regime-in.json` | `ausn.change-tax-regime-in` | Смена объекта налогообложения |
| `ausn.notifications-status-in.json` | `ausn.notifications-status-in` | Статусы уведомлений |
| `ausn.unbind-partner-in.json` | `ausn.unbind-partner-in` | Отвязка партнёра |
| `ausn.unregistration-in.json` | `ausn.unregistration-in` | Снятие с учёта ⚠️ |

---

## ⚠️ Проблемные зоны

### 1. PKAUSN-T6: UNREGISTRATION

**Проблема:** Возможно устаревший топик `ausn.unregistration-in/out`

**Требуется:**
- Проверить актуальность в исходном коде (c:\work\ausn\*)
- Сверить с документацией Atlassian
- Протестировать вручную

**Статус:** ⚠️ Требует проверки

---

### 2. UC-23: Отвязка партнёра

**Проблема:** Нет тест-кейсов в Zephyr Scale для топика `ausn.unbind-partner-in`

**Требуется:**
- Добавить тест-кейсы по аналогии с другими UC
- Создать файл `UC-23_unbind_partner/PKAUSN-TXX_UNBIND_PARTNER.md`

**Статус:** ❌ Нет тестов

---

### 3. 46 нераспределённых тест-кейсов

**Проблема:** Тест-кейсы не привязаны к Use Cases

**Требуется:**
- Классифицировать по соответствующим UC
- Обновить структуру директорий

**Статус:** ⏳ В работе

---

## 🔗 Связанные документы

- [`docs/SYNC_PROCESS.md`](../SYNC_PROCESS.md) — Процесс синхронизации тест-кейсов
- [экспорт Zephyr Scale (удалён из публичной версии)](../test-cases/zephyr-scale-tests-export.xlsx) — Исходный файл Zephyr
- [`.reports/KAFKA_TEST_CASES_ANALYSIS.md`](../.reports/KAFKA_TEST_CASES_ANALYSIS.md) — Полный анализ
- [`data/kafka_topics/README.md`](../data/kafka_topics/README.md) — Описание Kafka-топиков

---

## 📝 Шаблон тест-кейса

```markdown
# PKAUSN-TXX: <Название>

**Use Case:** UC-XX
**Тип:** Positive/Negative/Boundary/Integration
**Kafka-топики:** `<in-topic>` → `<out-topic>`

---

## 📋 Предусловия

1. ...
2. ...

## 🔧 Шаги

1. Перейти в kafka-ui в топик `<in-topic>`
2. Нажать Produce Record, выбрать COMPRESSION TYPE - UNCOMPRESSED, VALUE TYPE - JSON
3. Перейти в автоматически созданный топик `<out-topic>`

## ✅ Ожидаемый результат

```json
{
  "type": "<MESSAGE_TYPE>",
  "body": {
    ...
  }
}
```

## 📎 Тестовые данные

| Параметр | Значение |
|----------|----------|
| **ИНН** | `451389168278` |
| **Топик** | `<topic-name>` |
| **Тип сообщения** | `<MESSAGE_TYPE>` |

## 🔗 Postman-коллекция

| Параметр | Значение |
|----------|----------|
| **Коллекция** | AUSN_Kafka_Messages |
| **Папка** | `UC-XX_Folder/` |
| **Запрос** | `PKAUSN-TXX: ...` |
```

---

## 📊 Сравнение с unit-тестами разработчиков

| Источник | Тестов | Покрытие UC | Статус |
|----------|--------|-------------|--------|
| **Zephyr Scale** | 59 | 11 UC | ✅ Текущий |
| **Unit-тесты (c:\work\ausn\*)** | 23 | 7 UC | ⚠️ Дополнение |

**Рекомендация:** Использовать Zephyr Scale как основной источник, unit-тесты — как дополнение для специфичных сценариев.

---

**История изменений:**

| Дата | Версия | Изменение | Автор |
|------|--------|-----------|-------|
| 26.03.2026 | 1.0 | Первоначальная версия (unit-тесты) | Qwen Code |
| 27.03.2026 | 2.0 | Обновление (Zephyr Scale, 59 тестов) | Qwen Code |

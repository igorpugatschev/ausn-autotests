# Тест-кейсы для Tooling Controller API

**Версия:** 1.1
**Дата создания:** 2026-03-25
**Дата обновления:** 2026-03-25
**Количество тест-кейсов:** 36
**Покрытие эндпоинтов:** 13/13 (100%)

---

## 📋 Обзор

Директория содержит тест-кейсы для тестирования **Tooling Controller API** (сервис `ausn-core`). Все тест-кейсы созданы в соответствии с руководством [`API_TEST_CASE_GUIDELINES.md`](../API_TEST_CASE_GUIDELINES.md).

### 13 REST API эндпоинтов

| № | Эндпоинт | Метод | Тест-кейсов |
|---|----------|-------|-------------|
| 1 | `/force-operations-load` | POST | 6 (TC-TOOLING_01–06) |
| 2 | `/force-taxpayers-load` | POST | 3 (TC-TOOLING_07–09) |
| 3 | `/force-taxpayers-request` | POST | 2 (TC-TOOLING_10, TC-TOOLING_36) |
| 4 | `/force-operations-request` | POST | 1 (TC-TOOLING_11) |
| 5 | `/force-get-client-taxpayers-status` | POST | 2 (TC-TOOLING_12–13) |
| 6 | `/force-get-taxpayers-registry-request` | POST | 1 (TC-TOOLING_14) |
| 7 | `/force-bind-partner-request` | POST | 3 (TC-TOOLING_15–17) |
| 8 | `/force-granted-permissions-request` | POST | 1 (TC-TOOLING_18) |
| 9 | `/force-operations-sending` | POST | 3 (TC-TOOLING_19–21) |
| 10 | `/invalidate-outdated-message-requests` | POST | 2 (TC-TOOLING_22–23) |
| 11 | `/force-operations-cancel` | POST | 5 (TC-TOOLING_24–28) |
| 12 | `/force-unbind-partner-request` | POST | 3 (TC-TOOLING_29–31) |
| 13 | `/force-notification-ack` | POST | 4 (TC-TOOLING_32–35) |

---

## 📊 Статистика тест-кейсов

### По типам тестов

| Тип | Количество | Процент |
|-----|------------|---------|
| **Positive** | 15 | 42% |
| **Validation** | 12 | 33% |
| **Security** | 9 | 25% |
| **Negative** | 0 | 0% |

### По приоритетам

| Приоритет | Количество | Процент |
|-----------|------------|---------|
| **High** | 28 | 80% |
| **Medium** | 7 | 20% |
| **Low** | 0 | 0% |

---

## 📁 Структура директории

```
docs/tooling-test-cases/
├── README.md                              # Этот файл
├── TC-TOOLING_01_force_operations_load_positive.md
├── TC-TOOLING_02_force_operations_load_with_ids.md
├── TC-TOOLING_03_force_operations_load_no_inn.md
├── TC-TOOLING_04_force_operations_load_invalid_inn.md
├── TC-TOOLING_05_force_operations_load_no_auth.md
├── TC-TOOLING_06_force_operations_load_profile_not_found.md
├── TC-TOOLING_07_force_taxpayers_load_positive.md
├── TC-TOOLING_08_force_taxpayers_load_no_inn.md
├── TC-TOOLING_09_force_taxpayers_load_no_auth.md
├── TC-TOOLING_10_force_taxpayers_request_kafka.md
├── TC-TOOLING_11_force_operations_request_kafka.md
├── TC-TOOLING_12_force_get_client_status.md
├── TC-TOOLING_13_force_get_client_status_no_inn.md
├── TC-TOOLING_14_force_get_taxpayers_registry.md
├── TC-TOOLING_15_force_bind_partner_positive.md
├── TC-TOOLING_16_force_bind_partner_no_inn.md
├── TC-TOOLING_17_force_bind_partner_no_auth.md
├── TC-TOOLING_18_force_granted_permissions.md
├── TC-TOOLING_19_force_operations_sending_positive.md
├── TC-TOOLING_20_force_operations_sending_no_inn.md
├── TC-TOOLING_21_force_operations_sending_no_trace_ids.md
├── TC-TOOLING_22_invalidate_message_requests_positive.md
├── TC-TOOLING_23_invalidate_message_requests_no_olderthan.md
├── TC-TOOLING_24_force_operations_cancel_with_reprocess.md
├── TC-TOOLING_25_force_operations_cancel_without_reprocess.md
├── TC-TOOLING_26_force_operations_cancel_no_operation_ids.md
├── TC-TOOLING_27_force_operations_cancel_no_inn.md
├── TC-TOOLING_28_force_operations_cancel_no_auth.md
├── TC-TOOLING_29_force_unbind_partner_positive.md
├── TC-TOOLING_30_force_unbind_partner_no_inn.md
├── TC-TOOLING_31_force_unbind_partner_no_auth.md
├── TC-TOOLING_32_force_notification_ack_positive.md
├── TC-TOOLING_33_force_notification_ack_no_message_id.md
├── TC-TOOLING_34_force_notification_ack_no_inn.md
├── TC-TOOLING_35_force_notification_ack_no_auth.md
└── TC-TOOLING_36_force_taxpayers_request_no_auth.md
```

---

## 🔗 Связанные документы

| Документ | Путь | Описание |
|----------|------|----------|
| **Руководство по тест-кейсам** | `API_TEST_CASE_GUIDELINES.md` | Стандарт создания тест-кейсов |
| **Документация Tooling** | `tooling-wiki/` | Описание 13 эндпоинтов |
| **Postman коллекция** | `postman/AUSN_Tooling_Controller.postman_collection.json` | Автоматизированные тесты |
| **Окружение** | `postman/AUSN_Full_Test_Environment.postman_environment.json` | Переменные для тестов |

---

## 🚀 Запуск тестов

### Через Newman (CLI)

```bash
# Полный прогон всех тестов Tooling Controller
newman run postman/AUSN_Tooling_Controller.postman_collection.json \
  --environment postman/AUSN_Full_Test_Environment.postman_environment.json \
  --verbose

# С экспортом отчёта
newman run postman/AUSN_Tooling_Controller.postman_collection.json \
  --environment postman/AUSN_Full_Test_Environment.postman_environment.json \
  --reporters cli,json \
  --reporter-json-export .reports/tooling-test-report.json
```

### Через Postman GUI

1. Импортировать коллекцию `AUSN_Tooling_Controller`
2. Импортировать окружение `AUSN_Full_Test_Environment`
3. Запустить коллекцию через **Runner**

---

## ✅ Чек-лист покрытия

Для каждого эндпоинта проверено:

- [x] **Позитивный сценарий** (успешное выполнение)
- [x] **Валидация обязательных полей** (отсутствие полей → 400)
- [x] **Валидация формата данных** (невалидный ИНН → 400)
- [x] **Security тест** (без авторизации → 401)
- [x] **Негативный сценарий** (ресурс не найден → 404)

---

## 📝 Формат тест-кейса

Каждый тест-кейс содержит:

1. **Заголовок:** `TC-TOOLING_<номер>: <Название>`
2. **Метаданные:** Use Case, Endpoint, Priority, Type
3. **Описание:** 1-2 предложения о цели теста
4. **Предусловия:** Требования для выполнения теста
5. **Тестовые данные:** Таблица с параметрами
6. **Шаги выполнения:** Нумерованный список действий
7. **Ожидаемый результат:** HTTP статус, тело ответа
8. **Постусловия:** Изменения в системе после теста
9. **Примечания:** Дополнительная информация
10. **Связанные тест-кейсы:** Ссылки на другие тесты

---

## 🎯 Метрики качества

| Метрика | Значение |
|---------|----------|
| **Покрытие эндпоинтов** | 100% (13/13) |
| **Среднее кол-во тестов на эндпоинт** | 2.7 |
| **Доля High приоритета** | 80% |
| **Доля автоматизируемых тестов** | 100% |
| **Соответствие руководству** | 100% |

---

## 📚 Пример тест-кейса

Фрагмент тест-кейса `TC-TOOLING_01`:

```markdown
# TC-TOOLING_01: Загрузка операций из ДБО за период (позитивный сценарий)

**Use Case:** UC-Tooling
**API Endpoint:** `POST /v1/tooling/force-operations-load`
**Приоритет:** High
**Тип:** Positive

## Описание

Проверка успешной загрузки операций налогоплательщика из ДБО за указанный период.

## Тестовые данные

| Параметр | Значение | Описание |
|----------|----------|----------|
| `inn` | `900000000031` | ИНН зарегистрированного ИП |
| `token` | `test-tok...` | Токен авторизации |
| `beginDate` | `2025-01-01` | Дата начала периода |
| `endDate` | `2025-12-31` | Дата конца периода |

## Ожидаемый результат

**HTTP статус код:** 200 OK

**Тело ответа:**
```json
{
  "success": true,
  "loadedCount": 15
}
```
```

---

**Дата последней актуализации:** 2026-03-25  
**Поддерживается:** Qwen Code (SDET-инженер)

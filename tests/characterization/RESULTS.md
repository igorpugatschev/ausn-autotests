# Characterization Tests — Результат запуска

**Дата:** 2026-04-06  
**Тестов:** 98 | **Passed:** 68 | **Failed:** 24 | **Skipped:** 6  
**Success Rate:** 74% (без skipped)

---

## 📊 Сводка результатов

| Файл | Passed | Failed | Skipped | Total |
|------|--------|--------|---------|-------|
| `test_golden_master_get.py` | 36 | 6 | 1 | 43 |
| `test_golden_master_post.py` | 11 | 12 | 2 | 25 |
| `test_golden_master_put_delete.py` | 1 | 1 | 2 | 4 |
| `test_error_responses.py` | 20 | 5 | 1 | 26 |
| **Итого** | **68** | **24** | **6** | **98** |

---

## ✅ Passed — 68 тестов зафиксировали baseline

### snapshot файлы созданы

```
tests/characterization/snapshots/
├── GET_auth.json ✅
├── GET_taxpayer.json ✅
├── GET_operations_list.json ✅
├── GET_operations_recent.json ✅
├── GET_applications_list.json ✅
├── GET_employees_list.json ✅
├── GET_employee_details.json ✅
├── GET_notifications_list.json ✅
├── GET_notification_details.json ✅
├── GET_accrual_balance.json ✅
├── GET_accrual_oss.json ✅
├── GET_accrual_history.json ✅
├── GET_pit_reports_list.json ✅
├── GET_dict_*.json (15 файлов) ✅
├── GET_help.json ✅
├── GET_bank_info.json ✅
├── POST_possibility_check_wrong_inn.json ✅
├── POST_create_kkt_request.json ✅
├── ERROR_401_*.json (9 файлов) ✅
└── ERROR_400_*.json (5 файлов) ✅
```

---

## ❌ Failed — 24 теста выявили проблемы

### Категория 1: Tooling endpoint'ы не доступны через front-module (12 тестов)

**Проблема:** Tooling endpoint'ы НЕ доступны через `/ausn-service/v1/tooling/` на front-module.

```
POST /ausn-service/v1/tooling/force-operations-load → 404
POST /ausn-service/v1/tooling/force-taxpayers-load → 404
POST /ausn-service/v1/tooling/force-operations-request → 404
POST /ausn-service/v1/tooling/force-taxpayers-request → 404
POST /ausn-service/v1/tooling/force-granted-permissions-request → 404
POST /ausn-service/v1/tooling/force-operations-sending → 404
POST /ausn-service/v1/tooling/force-notification-ack → 404
POST /ausn-service/v1/tooling/force-get-client-taxpayers-status → 404
POST /ausn-service/v1/tooling/force-bind-partner-request → 404
POST /ausn-service/v1/tooling/force-operations-cancel → 404
POST /ausn-service/v1/tooling/invalidate-outdated-message-requests → 404
POST /ausn-service/v1/tooling/force-unbind-partner-request → 404
```

**Диагноз:** Tooling Controller работает на ausn-core (port 8001), НЕ на front-module (port 7001).
Нужно тестировать Tooling отдельно через `http://127.0.0.1:8001/v1/tooling/...`

---

### Категория 2: Изменения в структуре ответов (4 теста)

| Тест | Ожидание | Факт | Причина |
|------|----------|------|---------|
| `test_get_pit_report_details` | `reportId` на top level | `report.reportId` (nested) | API изменил структуру |
| `test_get_all_feature_flags` | `List[Flag]` | `{"flags": [...]}` (object) | API обернул в object |
| `test_get_ens_balance` | 200 | 404 | Endpoint не существует? |
| `test_get_income_sums` | 200 | 404 | Endpoint не существует? |

---

### Категория 3: PUT endpoint возвращает пустой body (2 теста)

| Тест | Ожидание | Факт |
|------|----------|------|
| `test_update_taxpayer_contacts` | JSON | 200 OK, empty body |
| `test_set_feature_flag` | JSON | 204 No Content |

---

### Категория 4: Неверные assertion (6 тестов)

| Тест | Ожидание | Факт |
|------|----------|------|
| `test_get_operation_details` | 200/404 | 400 Bad Request |
| `test_get_operation_export` | 200/404/500 | 400 Bad Request |
| `test_possibility_check_valid_inn` | 200/409 | 400 Bad Request |
| `test_get_on_post_endpoint` | 404/405 | 400 Bad Request |
| `test_get_single_feature_flag` | 200/404 | KeyError |
| `test_plan_date_calendar` | List[Object] | List[String] |

---

## 📝 Выводы и рекомендации

### 1. Tooling Controller — отдельный сервис

Tooling endpoint'ы работают на ausn-core (port 8001), НЕ через front-module.
**Решение:** Создать отдельный файл `test_tooling_characterization.py` с `base_url = http://127.0.0.1:8001`

### 2. Некоторые endpoint'ы изменились

- `GET /api/v1/accrual/ens` → 404 (возможно объединён с `/balance`)
- `GET /api/v1/accrual/income-sums` → 404 (возможно переименован)

**Решение:** Проверить Swagger/api-docs.json

### 3. Структура PIT Report изменилась

```json
// Было:
{"reportId": "...", "status": "CREATED", ...}

// Стало:
{"report": {"reportId": "...", "status": "CREATED", ...}}
```

**Решение:** Обновить assertion `assert "reportId" in data` на `assert "report" in data`

### 4. Feature Flags обёрнуты в object

```json
// Было: [{"key": "...", "value": "..."}]
// Стало: {"flags": [{"key": "...", "value": "..."}]}
```

**Решение:** Обновить assertion

### 5. PUT endpoint'ы возвращают empty body

Некоторые PUT endpoint'ы возвращают 200/204 без тела — это нормально.

**Решение:** Не проверять JSON body для этих endpoint'ов

---

## 🎯 Ценность Characterization Tests

### Что они зафиксировали:
1. **68 baseline snapshot** — текущее поведение API
2. **24 проблемы** — изменения в API или неверные ожидания
3. **12 Tooling 404** — Tooling работает на другом порту

### Что это даёт:
- **Baseline для регрессии:** При любом изменении API тесты покажут что изменилось
- **Документация:** Snapshot файлы — живая документация API
- **Обнаружение дрейфа:** Если API изменится — тесты упадут

---

## 📁 Артефакты

| Файл | Описание |
|------|----------|
| `tests/characterization/` | 4 тестовых файла, 98 тестов |
| `tests/characterization/snapshots/` | 30+ baseline JSON файлов |
| `tests/characterization/conftest.py` | Fixtures и утилиты |
| `tests/characterization/README.md` | Документация |

---

## 🚀 Следующие шаги

1. **Исправить 24 failed теста** — обновить assertions
2. **Создать Tooling characterization** — через port 8001
3. **Добавить snapshot для всех endpoint'ов** — расширить coverage
4. **Интегрировать в CI** — запускать при каждом PR
5. **Использовать как living documentation** — snapshot = документация API

---

*Characterization Tests успешно создали baseline для 68 endpoint'ов и выявили 24 проблемы.*

# PKAUSN-1660: Тестирование Bank Rights API — Отчёт

## Сделано

**Создан файл тестов:** `tests/api/test_pkausn_1660_bank_rights.py`

**12 тест-кейсов:**

| # | TC | Метод | Описание | Результат |
|---|-----|-------|---------|-----------|
| 1 | TC-1660_01 | GET | Базовый запрос bank-rights | ✅ PASS |
| 2 | TC-1660_02 | GET | Пагинация page/pageSize | ✅ PASS |
| 3 | TC-1660_03 | GET | Фильтр по дате startDate/endDate | ✅ PASS |
| 4 | TC-1660_04 | GET | Фильтр status=ERROR | ✅ PASS |
| 5 | TC-1660_05 | GET | Фильтр processId | ✅ PASS |
| 6 | TC-1660_06 | GET | isRestartPossible=true | ✅ PASS |
| 7 | TC-1660_07 | GET | isRestartPossible=false | ✅ PASS |
| 8 | TC-1660_08 | POST | Restart процесса | ⏭️ SKIP (не реализован) |
| 9 | TC-1660_09 | GET | Без авторизации (401) | ✅ PASS |
| 10 | TC-1660_10 | GET | Невалидный токен (401) | ✅ PASS |
| 11 | TC-1660_11 | GET | Неизвестный INN (404/empty) | ✅ PASS |
| 12 | TC-1660_12 | GET | Невалидный фильтр status (400) | ✅ PASS |

**Итого: 11 passed, 1 skipped**

## Конфигурация

- **URL:** `http://127.0.0.1:8884/ausn-service`
- **Auth:** Keycloak password grant → Bearer token
- **Test INN:** `900000000031` (есть FAILED/DUPLICATED), `9000000027` (есть PROCESSING)

## Зависимости

- Добавлен `admin_auth_token` в `src/config/settings.py`
- Добавлен `ADMIN_AUTH_TOKEN` в `.env`

## Запуск тестов

```bash
pytest tests/api/test_pkausn_1660_bank_rights.py -v
```

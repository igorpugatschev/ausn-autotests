# QA-TASK-FLOW: PKAUSN-1778 - Отчёт

**Дата:** 2026-06-17  
**Задача:** PKAUSN-1778 - Пользователь не предупрежден, почему не отображаются контактные данные  
**Статус Jira:** In Test  
**Тип:** Bug, Frontend, High

## Контракт

- `GET /api/v1/taxpayer` должен возвращать `contactPersonInfoUpdateStatus = INIT`, если контактные данные ещё не пришли от ФНС.
- При `INIT` контактные поля пустые/отсутствуют, чтобы фронт показал баннер: "Контактные данные появятся после получения информации от ФНС. Обычно это занимает некоторое время."
- Источники: Jira PKAUSN-1778, `ausn-front-module` `TaxpayerDTO`, `TaxpayerMapper`, `TaxpayerService`, `TaxpayerControllerIntegrationTest`.

## Тест-кейсы

| ID | Название | Результат | Примечание |
|----|----------|-----------|------------|
| TC-1735-01 | INIT возвращается в профиле, контактные данные пустые | PASSED | Проверен API-контракт для UI-баннера |
| TC-1735-02 | CONFIRMED возвращает заполненные контактные данные | PASSED | Проверен переход к нормальному отображению |

**Итого:** 2 PASSED, 0 FAILED, 0 SKIPPED.

## Запуск

```bash
.venv\Scripts\python.exe -m pytest -m pkausn_1778 -q
```

Результат: `2 passed, 1516 deselected`.

## Файлы

- `tests/api/test_taxpayer_contact_person_info_status.py`
- `pytest.ini`


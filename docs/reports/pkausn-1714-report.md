# PKAUSN-1714: Отчёт о выполненных работах

## Задача
Исключить массовую отправку запросов GRANTED_PERMISSIONS_GET после загрузки реестра ФНС.

**Статус задачи:** In Test
**Разработчик:** Демидов Алексей
**QA:** Пугачёв Игорь

---

## Выполненные работы

### 1. Анализ задачи
- Получена полная информация из Jira (PKAUSN-1714)
- Изучены требования: убрать публикацию GetPermissionsForAusnClientEvent из TaxpayersOnDboService
- Определены ключевые точки:
  - TaxpayersOnDboService.processTaxpayerRegistryReport()
  - GrantedPermissionsRequestService.runGrantedPermissionsTask()
  - Tooling endpoint: POST /v1/tooling/force-granted-permissions-request

### 2. Актуализация исходников
Обновлены репозитории:
| Репозиторий | Статус |
|------------|--------|
| ausn-front-module | Already up to date |
| ausn-core | Already up to date |
| ausn-categorizer | Already up to date |
| ausn-api | Already up to date |
| ausn-admin-backend | Already up to date |
| ausn-dbo-integration | Updated (2 new files) |
| ausn-front-gateway | Updated (build.gradle.kts) |

### 3. Индексация Socrat
- Проиндексировано: 1913 файлов, 6882 чанка
- Code graph: 212 files, 292 edges

### 4. Анализ tooling endpoint
- **Endpoint:** POST /v1/tooling/force-granted-permissions-request
- **Port:** 8080 (ausn-core)
- **Тестирование:**
  - `{}` → 200 OK (запуск джобы без конкретного INN)
  - `{"inn": "XXX"}` → 400 Bad Request (причина: предоставленный INN не найден в профиле)

### 5. Подготовка тестовых данных

Созданы данные для 2 НП (ФЛ и ЮЛ):

| ИНН | Тип | taxpayers_on_dbo | taxpayer_registry | profiles |
|-----|-----|-----------------|-------------------|----------|
| `900000000212` | ФЛ (12 цифр) | ✅ создано | NOT_SENT, открытый период | IS_NOT_AUSN_CLIENT |
| `9000000002` | ЮЛ (10 цифр) | ✅ создано | NOT_SENT, открытый период | IS_NOT_AUSN_CLIENT |

**SQL-скрипт:** `tests/data/sql/pkausn_1714_test_data.sql`

### 6. Тестирование

#### Вызов tooling endpoint
```bash
curl -X POST "http://127.0.0.1:8080/v1/tooling/force-get-taxpayers-registry-request"
# Результат: 200 OK
```

#### Проверка после запуска (через 60 сек)
| Таблица | ИНН | Статус | Изменение |
|---------|-----|--------|-----------|
| taxpayer_registry | 900000000212 | NOT_SENT | Не изменился |
| taxpayer_registry | 9000000002 | NOT_SENT | Не изменился |
| profiles | 900000000212 | IS_NOT_AUSN_CLIENT | Не изменился |
| profiles | 9000000002 | IS_NOT_AUSN_CLIENT | Не изменился |

#### GRANTED_PERMISSIONS_GET
- Новых запросов для тестовых INN не обнаружено ✅
- Штатная джоба работает для других INN (`534050611365`)

---

## Выводы

1. **TaxpayersOnDboService не обработал тестовые данные** — требуется дальнейшее исследование
2. **Массовой пачки GRANTED_PERMISSIONS_GET не обнаружено** — возможно PKAUSN-1714 работает
3. **Необходимо:**
   - Дождаться обработки TaxpayersOnDboService (scheduled job)
   - Или запустить force-get-taxpayers-registry-request повторно
   - Проверить штатную джобу runGrantedPermissionsTask

---

## Следующие шаги

1. [ ] Дождаться scheduled запуска TaxpayersOnDboService
2. [ ] Проверить изменение статуса в taxpayer_registry на 'SENT'
3. [ ] Проверить изменение registration_status в profiles на 'AUSN_CLIENT'
4. [ ] Убедиться, что НЕ создались GRANTED_PERMISSIONS_GET для тестовых INN
5. [ ] Запустить tooling force-granted-permissions-request ({}) для проверки штатного механизма
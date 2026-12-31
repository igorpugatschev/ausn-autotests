# Тест-кейсы UC-24: Автоматическая отвязка (P1.External)

**Use Case:** UC-24
**Приоритет:** P1 (критично)
**Описание:** Автоматическая отвязка НП от информационного партнёра через каналы EOM и EXTERNAL_REQUEST

---

## ⚠️ ВАЖНО: Обновлённая архитектура (22.05.2026)

### Что было некорректно в старом сценарии

**QA тест отправлял `UNBIND_ACTION_AUTO_REQUEST` напрямую в Kafka — это НЕПРАВИЛЬНО.**

Разработчик подтвердил:
> `UNBIND_ACTION_AUTO_REQUEST` — это **исходящее** сообщение из core → BFF (НЕ входящее)

```
СТАРЫЙ СЦЕНАРИЙ (НЕВЕРНЫЙ):
  QA → Kafka (ausn.unbind-auto.in) → BFF
                              ↑ 
                          НЕПРАВИЛЬНО!

НОВЫЙ СЦЕНАРИЙ (ВЕРНЫЙ):
  external event (TAXPAYER_NOT_BOUND) → unbind_auto_events → auto_unbind_processes → UNBIND_ACTION_AUTO_REQUEST → BFF
```

### Правильный flow

```
1. [external event] TAXPAYER_NOT_BOUND/TAXPAYER_NOT_FOUND поступает в core
      ↓
2. [core] создаёт запись в unbind_auto_events (reason_code, inn, status=NEW)
      ↓
3. [core] создаёт запись в auto_unbind_processes (status=NEW)
      ↓
4. [core] обновляет profiles: bindPartnerStatus=NOT_BIND, registrationStatus=IS_NOT_AUSN_CLIENT
      ↓
5. [core] отправляет UNBIND_ACTION_AUTO_REQUEST → Kafka (ausn.unbind-auto.in)
      ↓
6. [BFF] получает, обрабатывает, отправляет UNBIND_ACTION_AUTO_RESULT → Kafka (ausn.unbind-auto.out)
      ↓
7. [core] получает result, обновляет auto_unbind_processes.status=SUCCESS
```

### Поддерживаемые reasonCode

| reasonCode | EXTERNAL_REQUEST | EOM |
|------------|------------------|-----|
| TAXPAYER_NOT_BOUND | ✅ Поддерживается | ✅ |
| TAXPAYER_NOT_FOUND | ❌ Не поддерживается (PKAUSN-1562) | ✅ |
| TAXPAYER_UNREGISTERED | ❌ Не поддерживается (PKAUSN-1562) | ✅ |

---

## 📊 Сводная таблица

| ID | Название | Тип | Источник события | Статус |
|----|----------|-----|------------------|--------|
| TC-24-01 | Успешная AUTO-отвязка через EXTERNAL_REQUEST | Positive | EXTERNAL_REQUEST | 📋 |
| TC-24-02 | Успешная AUTO-отвязка через EOM | Positive | EOM | 📋 |
| TC-24-03 | Дубликат события — отклоняем | Negative | EXTERNAL_REQUEST | 📋 |
| TC-24-04 | Уже отвязан — процесс не запускается | Negative | EXTERNAL_REQUEST | 📋 |
| TC-24-05 | Активный ручной процесс — EOM отменяется | Negative | EOM | 📋 |
| TC-24-06 | EXPIRED после 14 дней без успеха | Negative | EOM | 📋 |
| TC-24-07 | Retry policy — 3 попытки по 5 мин | Negative | EXTERNAL_REQUEST | 📋 |
| TC-24-08 | BFF вернул FAILED → retry | Negative | EXTERNAL_REQUEST | 📋 |
| TC-24-09 | Проверка profiles после успешной отвязки | Positive | EXTERNAL_REQUEST | 📋 |
| TC-24-10 | Проверка taxpayers после успешной отвязки | Positive | BFF | 📋 |

---

## TC-24-01: Успешная AUTO-отвязка через EXTERNAL_REQUEST

**Тип:** Positive
**Сценарий:** Внешний источник (bind partner / granted permissions) возвращает `TAXPAYER_NOT_BOUND` → автоматическая отвязка

### Предусловия
1. `profiles.registration_status = AUSN_CLIENT`
2. `profiles.bind_partner_status = BIND`
3. НП отсутствует в `taxpayers_on_dbo` (банк больше не присылает)
4. Нет активных процессов в `unbind_partner_process` (статусы INIT/PROCESSING)
5. Нет активных процессов в `auto_unbind_processes` (статусы NEW/PROCESSING)
6. Нет активных процессов привязки

### Шаги (ПРАВИЛЬНЫЙ СЦЕНАРИЙ)

1. [external source] Возвращает `TAXPAYER_NOT_BOUND` для ИНН
2. [core] создаёт запись в `unbind_auto_events`:
   - `reason_code = TAXPAYER_NOT_BOUND` (ТОЛЬКО ЭТОТ поддерживается!)
   - `status = NEW`
3. [core] создаёт запись в `auto_unbind_processes`:
   - `source_type = EXTERNAL_REQUEST`
   - `status = NEW`
4. [core] обновляет `profiles`:
   - `bind_partner_status = NOT_BIND`
   - `registration_status = IS_NOT_AUSN_CLIENT`
5. [core] отправляет `UNBIND_ACTION_AUTO_REQUEST` в `ausn.unbind-auto.in`
6. [BFF] получает сообщение, обрабатывает
7. [BFF] обновляет `taxpayers`:
   - `is_client_with_account = FALSE`
   - `was_client_of_this_partner = TRUE`
   - `status = NULL`
   - `unbind_date = NOW()`
8. [BFF] отправляет `UNBIND_ACTION_AUTO_RESULT` со `status = SUCCESS`
9. [core] получает result, обновляет `auto_unbind_processes.status = SUCCESS`

### Ожидаемый результат

| Проверка | Критерий |
|----------|----------|
| `profiles.bind_partner_status` | `NOT_BIND` |
| `profiles.registration_status` | `IS_NOT_AUSN_CLIENT` |
| `auto_unbind_processes.status` | `SUCCESS` |
| `taxpayers.is_client_with_account` | `FALSE` |
| `taxpayers.was_client_of_this_partner` | `TRUE` |
| Kafka сообщение | `UNBIND_ACTION_AUTO_RESULT.status = SUCCESS` |

---

## TC-24-02: Успешная AUTO-отвязка через EOM

**Тип:** Positive
**Сценарий:** Событие EventUnbound из EOM (eventStream ФНС)

### Предусловия
1. `profiles.registration_status = AUSN_CLIENT`
2. `profiles.bind_partner_status = BIND`
3. Включён feature flag для EOM
4. Нет активных процессов (EOM/EXTERNAL_REQUEST/ручной/привязка)

### Шаги

1. [core] получает событие EventUnbound из EOM
2. [core] создаёт запись в `eom_events`:
   - `event_type = EventUnbound`
   - `status = NEW`
3. [core] создаёт запись в `auto_unbind_processes`:
   - `source_type = EOM`
   - `status = NEW`
4. [core] обновляет `eom_events.status = PROCESSING`
5. [core] обновляет `profiles` → NOT_BIND + IS_NOT_AUSN_CLIENT
6. [core] отправляет `UNBIND_ACTION_AUTO_REQUEST` в `ausn.unbind-auto.in`
7. [BFF] обрабатывает и отправляет `UNBIND_ACTION_AUTO_RESULT`
8. [core] обновляет `auto_unbind_processes.status = SUCCESS`
9. [core] отправляет подтверждение в ФНС (метод 4.5)
10. [core] обновляет `eom_events.status = CONFIRMED`

### Ожидаемый результат

| Проверка | Критерий |
|----------|----------|
| `eom_events.status` | `CONFIRMED` |
| `profiles.bind_partner_status` | `NOT_BIND` |
| `auto_unbind_processes.status` | `SUCCESS` |

---

## TC-24-03: Дубликат события — отклоняем

**Тип:** Negative
**Сценарий:** Пришёл дубликат TAXPAYER_NOT_BOUND, когда уже есть SUCCESS

### Предусловия
1. Есть запись в `unbind_auto_events` с `reason_code = TAXPAYER_NOT_BOUND` и `status = SUCCESS`

### Шаги

1. Приходит новый ответ ФНС с `TAXPAYER_NOT_BOUND` для того же ИНН

### Ожидаемый результат

| Проверка | Критерий |
|----------|----------|
| Новая запись в `unbind_auto_events` | Создаётся (разрешено дублирование SUCCESS) |
| Ожидание | Документация неясна — требует уточнения |

---

## TC-24-04: Уже отвязан — процесс не запускается

**Тип:** Negative
**Сценарий:** НП уже отвязан, пришёл новый ответ ФНС

### Предусловия
1. `profiles.bind_partner_status = NOT_BIND`
2. `profiles.registration_status = IS_NOT_AUSN_CLIENT`

### Шаги

1. Приходит событие TAXPAYER_NOT_BOUND/TAXPAYER_NOT_FOUND для отвязанного НП

### Ожидаемый результат

| Проверка | Критерий |
|----------|----------|
| Новый процесс | Не создаётся |
| `auto_unbind_processes` | Без изменений |
| `profiles` | Без изменений |

---

## TC-24-05: Активный ручной процесс — EOM отменяется

**Тип:** Negative
**Сценарий:** EOM получает событие, но уже есть активный ручной процесс

### Предусловия
1. Существует запись в `unbind_partner_process` со `status = INIT/PROCESSING`

### Шаги

1. Приходит EventUnbound из EOM
2. [core] обнаруживает активный ручной процесс

### Ожидаемый результат

| Проверка | Критерий |
|----------|----------|
| `eom_events.status` | `CANCELED` |
| `eom_events.archived` | `TRUE` |
| Новый AUTO процесс | Не создаётся |

---

## TC-24-06: EXPIRED после 14 дней без успеха

**Тип:** Negative
**Сценарий:** BFF не подтвердил обработку за 14 дней

### Предусловия
1. `auto_unbind_processes.retry_deadline_at` = `unbind_date + 14 дней`
2. Все ретраи исчерпаны

### Шаги

1. `retry_deadline_at` наступило
2. [core] обновляет `auto_unbind_processes.status = EXPIRED`
3. [core] обновляет `eom_events.status = EXPIRED` (если EOM)

### Ожидаемый результат

| Проверка | Критерий |
|----------|----------|
| `auto_unbind_processes.status` | `EXPIRED` |
| `eom_events.status` | `EXPIRED` |
| `eom_events.archived` | `TRUE` |

---

## TC-24-07: Retry policy — 3 попытки по 5 мин, затем 1 час

**Тип:** Negative
**Сценарий:** BFF вернул FAILED, проверяем политику ретраев

### Предусловия
1. `auto_unbind_processes.retry_attempts <= 3`
2. Отправка в BFF вернула FAILED

### Шаги

1. [core] получает `UNBIND_ACTION_AUTO_RESULT` со `status = FAILED`
2. [core] увеличивает `retry_attempts`
3. [core] рассчитывает `next_retry_at`:
   - `retry_attempts <= 3` → `now + 5 минут`
   - `retry_attempts > 3` → `now + 1 час`
4. [core] устанавливает `status = FAILED`

### Ожидаемый результат

| Проверка | Критерий |
|----------|----------|
| `retry_attempts` | Увеличен на 1 |
| `retry_deadline_at` | `unbind_date + 14 дней` |
| `next_retry_at` (при attempts <= 3) | `now + 5 минут` |
| `next_retry_at` (при attempts > 3) | `now + 1 час` |

---

## TC-24-08: BFF вернул FAILED → retry

**Тип:** Negative
**Сценарий:** BFF не смог обработать запрос

### Предусловия
1. Запрос отправлен в BFF
2. BFF вернул `UNBIND_ACTION_AUTO_RESULT` со `status = FAILED`

### Шаги

1. [core] получает FAILED
2. [core] записывает `last_failure_reason`
3. [core] планирует retry

### Ожидаемый результат

| Проверка | Критерий |
|----------|----------|
| `auto_unbind_processes.last_failure_reason` | Заполнен |
| `auto_unbind_processes.status` | `FAILED` |
| Retry | Выполняется по политике |

---

## TC-24-09: Проверка profiles после успешной отвязки

**Тип:** Positive
**Сценарий:** После успешной AUTO-отвязки проверяем состояние profiles

### Ожидаемый результат

| Поле | Значение |
|------|----------|
| `profiles.bind_partner_status` | `NOT_BIND` |
| `profiles.registration_status` | `IS_NOT_AUSN_CLIENT` |
| `profiles.updated_date` | `NOW()` |

---

## TC-24-10: Проверка taxpayers после успешной отвязки

**Тип:** Positive
**Сценарий:** BFF обновил таблицу taxpayers

### Ожидаемый результат

| Поле | Значение |
|------|----------|
| `taxpayers.is_client_with_account` | `FALSE` |
| `taxpayers.was_client_of_this_partner` | `TRUE` |
| `taxpayers.status` | `NULL` |
| `taxpayers.unbind_date` | `NOW()` |
| `taxpayers.updated_at` | `NOW()` |

---

## 📝 Как тестировать правильно

### 1. E2E сценарий (рекомендуется для интеграционных тестов)

Не отправлять `UNBIND_ACTION_AUTO_REQUEST` напрямую в Kafka. Вместо этого:
- Спровоцировать external source event (например, ответ ФНС `TAXPAYER_NOT_BOUND`)
- Дождаться `AutoUnbindJob`

### 2. Интеграционный тест core (укороченный)

Подготовить запись в `unbind_auto_events` напрямую:
```sql
INSERT INTO unbind_auto_events (id, inn, reason_code, event_source, status, received_at)
VALUES ('test-event-1', '7741465130', 'TAXPAYER_NOT_BOUND', 'EXTERNAL_REQUEST', 'NEW', NOW());
```
Затем запустить `AutoUnbindJob` и проверить результат.

### 3. BFF-only тест

Если цель — протестировать только BFF consumer:
- Прямая отправка `UNBIND_ACTION_AUTO_REQUEST` в `ausn.unbind-auto.in` допустима
- Проверять нужно BFF-сущности: `unbind_action_auto_inbox`, `applications`, `application_history`, `taxpayers`
- **НЕ** ожидать изменений в `core.auto_unbind_processes` и `core.profiles`

---

## 📝 Примечания

1. **Приоритет 1 (TC-24-01, TC-24-02, TC-24-09, TC-24-10)**: Основные positive-сценарии AUTO-отвязки
2. **Приоритет 2 (TC-24-04, TC-24-05, TC-24-06, TC-24-07, TC-24-08)**: Негативные сценарии, обработка ошибок
3. **EOM controlled by feature flag**: Для EOM-сценариев требуется включённый фича-флаг
4. **Ретраи**: 3 попытки × 5 мин, затем × 1 час, deadline 14 дней
5. **TAXPAYER_NOT_BOUND — ЕДИНСТВЕННЫЙ поддерживаемый reasonCode для EXTERNAL_REQUEST** (PKAUSN-1562)

---

## 🔗 Зависимости

- Kafka топики: `ausn.unbind-auto.in`, `ausn.unbind-auto.out`
- Таблицы: `profiles`, `taxpayers`, `auto_unbind_processes`, `eom_events`, `unbind_auto_events`
- Сообщения: `UNBIND_ACTION_AUTO_REQUEST`, `UNBIND_ACTION_AUTO_RESULT`

---

**История изменений:**

| Дата | Версия | Изменение | Автор |
|------|--------|-----------|-------|
| 21.05.2026 | 1.0 | Первоначальная версия | SDET |
| 22.05.2026 | 2.0 | Обновлена архитектура: UNBIND_ACTION_AUTO_REQUEST — исходящее из core, исправлены supported reasonCode | SDET |
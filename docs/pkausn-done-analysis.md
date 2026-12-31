# PKAUSN Done Tasks — Systematic Analysis

**Generated:** 2026-06-09
**Total Done tasks:** 1531
**Source:** `project = PKAUSN AND status = Done`

---

## Group 1: docs/categorizer-wiki — Правила категоризатора

Задачи типа "Добавить правило", "Доработать правило":
```
PKAUSN-1717 - Добавить правило FSSP_THIRD_PARTY_DEBT_PAYMENT_OUTGOING_4_17_3
PKAUSN-1713 - Доработать правило SELF_PAYOUT
PKAUSN-1720 - Доработать правило LOAN_INTEREST_OUTGOING_4_11_2
PKAUSN-1716 - Добавить правило: FSSP_ENFORCEMENT_DEBT_WRITE_OFF_OUTGOING_4_17_2
PKAUSN-1715 - Добавить правило FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1
PKAUSN-1477 - Добавить правило FSSP_WITHHELD_INCOME_TRANSFER_OUTGOING_4_17_1 (duplicate)
PKAUSN-1727 - Доработать правило OUTGOING_GOODS_SERVICES_4_1_1
PKAUSN-1502 - Добавить правило SPECIAL_MARKUP_PARTIAL_REFUND_PLUS_V_OUTGOING
PKAUSN-1499 - Добавить правило SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_INCOMING
PKAUSN-1501 - Добавить правило SPECIAL_MARKUP_PARTIAL_REFUND_PLUS_V_INCOMING
PKAUSN-1500 - Добавить правило SPECIAL_MARKUP_PARTIAL_BASE_PLUS_B_OUTGOING
PKAUSN-1731 - Исправить ошибку в правиле 4.5.1
```

**Action:** Проверить актуальность docs/categorizer-wiki/categorize-rules

---

## Group 2: docs/tooling-wiki — Админ-панель Backend

Задачи типа "Админ Панель. Backend":
```
PKAUSN-1660 - Админ Панель. Backend: Процессы. Права банка GET (TESTS DONE)
PKAUSN-1549 - Админ Панель. Backend: Карточка Операции. "История"
PKAUSN-1524 - Админ Панель. Backend: Карточка клиента, Операции
PKAUSN-1590 - Админ Панель. Поправить 500 при запросе операции с taxDocDate
PKAUSN-1470 - Backend. Изменение контракта получения списка налогоплательщиков
PKAUSN-1536 - Админ Панель. Backend: Карточка Операции. "Общее"
PKAUSN-1573 - Аудит логи в отдельном пакете
PKAUSN-1600 - Админ. Панель. Исправить текст ошибки 404
PKAUSN-1457 - Backend. Настройка тестовой среды
PKAUSN-1534 - Админ Панель. Backend. Изменить формат даты
PKAUSN-1509 - Backend. Добавление роли супер админа в base auth
PKAUSN-1504 - Backend. Проработать ролевую модель
PKAUSN-1689 - Админ Панель. Backend: Изменение контракта API карточки операции
PKAUSN-1699 - Админ панель. Поправить oldValue для операций DATA_CHANGING в Истории
PKAUSN-1575 - Настройки консула и конфиг сервера + ssl томката
PKAUSN-1541 - Админка. Исправить выявление ролей на Keycloak
```

**Action:** Обновить docs/tooling-wiki и docs/tooling-test-cases

---

## Group 3: docs/tooling-test-cases — Тесты админ-панели

Выполненные задачи по тестированию админ-панели:
```
PKAUSN-1660 - Админ Панель. Backend: Процессы. Права банка GET (TESTS DONE)
PKAUSN-1732 - Доступы для ролей BOUND_BANK_CLIENT и EX_BANK_CLIENT на бэке (TESTS DONE)
PKAUSN-1733 - Права на действия у ролей BOUND_BANK_CLIENT и EX_BANK_CLIENT (Frontend)
PKAUSN-1705 - Таблица "История процессов"
PKAUSN-1700 - Добавить тело ответа в колонку message_requests
PKAUSN-1714 - Исключить массовую отправку запросов GRANTED_PERMISSIONS_GET
```

**Action:** Дополнить docs/tooling-test-cases

---

## Group 4: docs/kafka-test-cases — Kafka тесты

Задачи связанные с интеграциями и Kafka:
```
PKAUSN-1030 - Переработать retry для запроса BIND_PARTNER_WITH_INN_POST
PKAUSN-1603 - Исправить отмену операций, которые еще не были отправлены в ФНС
PKAUSN-1763 - Правки таймингов джоб в dbo-integration
PKAUSN-1316 - Поддержка Прио-ВТБ
```

**Action:** Проверить docs/kafka-test-cases на актуальность

---

## Group 5: docs/use-cases-wiki — Use Cases

Задачи влияющие на UC:
```
PKAUSN-1746 - Сумма размеченной операции не может быть меньше суммы операции
PKAUSN-1730 - В taxpayers статус IS_NOT_AUSN_CLIENT, хотя в taxpayer_registry период открытый
PKAUSN-1729 - Неправильно рассчитался ausn_status в Registered_taxpayer_report
PKAUSN-1742 - Исправить ошибку при редактировании разметки операции
PKAUSN-1737 - Уязвимости от ККБ
PKAUSN-1707 - Разобраться с повторными запросами при выборе текущей вкладки меню
```

**Action:** Актуализировать docs/use-cases-wiki

---

## Group 6: docs/kkt-test-cases — ККТ тесты

Встречаются задачи связанные с ККТ/ККМ:
```
PKAUSN-1696 - Исправить 500 ошибку при вызове истории операции из operations_history
```

**Action:** Проверить docs/kkt-test-cases

---

## Group 7: Frontend (НЕ в фокусе)

Задачи чисто Frontend (UI/UX):
```
PKAUSN-1698 - Доработать монорепозиторий
PKAUSN-1749 - Дрожание меню при навигации
PKAUSN-1742 - Исправить ошибку при редактировании разметки
PKAUSN-1751 - Вернуть затертые изменения
PKAUSN-1682 - Дрожание меню при переключении между вкладками
PKAUSN-1728 - Сделать все формы ввода вертикальными
```

**Action:** Игнорировать для автотестирования

---

## Summary

| Группа | Кол-во задач | Приоритет анализа |
|--------|-------------|------------------|
| categorizer-wiki/categorize-rules | ~12 | Высокий |
| tooling-wiki | ~16 | Высокий |
| tooling-test-cases | ~6 | Высокий |
| kafka-test-cases | ~4 | Средний |
| use-cases-wiki | ~6 | Средний |
| kkt-test-cases | ~1 | Низкий |
| Frontend | ~7 | НЕ В ФОКУСЕ |

---

## Next Steps

1. **categorizer-wiki** — Проверить актуальность правил в docs/categorizer-wiki/categorize-rules
2. **tooling-wiki** — Актуализировать документацию по админ-панели
3. **tooling-test-cases** — Дополнить тест-кейсы админ-панели
4. **use-cases-wiki** — Проверить актуальность UC
5. **kafka-test-cases** — Актуализировать Kafka тесты

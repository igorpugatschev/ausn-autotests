# 📦 REST API Test Collections

Коллекции Postman для тестирования REST API АУСН по Use Cases.

## 📋 Структура

```
rest-api/
├── _INDEX.postman_collection.json          # Индекс всех коллекций (для запуска всех тестов)
├── UC-00_Landing.postman_collection.json
├── UC-01_Dashboard.postman_collection.json
├── ... (ещё 19 файлов)
└── README.md
```

## 🚀 Быстрый старт

### Запуск всех тестов
```bash
newman run collections/rest-api/_INDEX.postman_collection.json \
  --environment environments/AUSN_Full_Test_Environment.postman_environment.json \
  --verbose
```

### Запуск конкретного Use Case
```bash
newman run collections/rest-api/UC-01_Dashboard.postman_collection.json \
  --environment environments/AUSN_Full_Test_Environment.postman_environment.json \
  --verbose
```

### Запуск через Python-скрипт
```bash
python postman/runners/run_all_rest_tests.py
python postman/runners/run_single_collection.py UC-01_Dashboard
```

## 📊 Статистика

| Метрика | Значение |
|---------|----------|
| **Всего Use Cases** | 21 |
| **Покрыто тестами** | 21 из 25 (84%) |
| **Общий размер** | ~223 KB |

## 📂 Список коллекций

| № | Use Case | Файл | Связанная документация |
|---|----------|------|------------------------|
| 1 | UC-0_Landing | `UC-0_Landing.postman_collection.json` | [docs/test-cases/UC-0_*](../../docs/test-cases/UC-0_*/) |
| 2 | UC-1_Dashboard | `UC-1_Dashboard.postman_collection.json` | [docs/test-cases/UC-1_*](../../docs/test-cases/UC-1_*/) |
| 3 | UC-2_Possibility_Check | `UC-2_Possibility_Check.postman_collection.json` | [docs/test-cases/UC-2_*](../../docs/test-cases/UC-2_*/) |
| 4 | UC-3_Registration | `UC-3_Registration.postman_collection.json` | [docs/test-cases/UC-3_*](../../docs/test-cases/UC-3_*/) |
| 5 | UC-4_Cancel_Application | `UC-4_Cancel_Application.postman_collection.json` | [docs/test-cases/UC-4_*](../../docs/test-cases/UC-4_*/) |
| 6 | UC-5_Messages | `UC-5_Messages.postman_collection.json` | [docs/test-cases/UC-5_*](../../docs/test-cases/UC-5_*/) |
| 7 | UC-6_Notifications | `UC-6_Notifications.postman_collection.json` | [docs/test-cases/UC-6_*](../../docs/test-cases/UC-6_*/) |
| 8 | UC-7_Operations | `UC-7_Operations.postman_collection.json` | [docs/test-cases/UC-7_*](../../docs/test-cases/UC-7_*/) |
| 9 | UC-8_Markup_Edit | `UC-8_Markup_Edit.postman_collection.json` | [docs/test-cases/UC-8_*](../../docs/test-cases/UC-8_*/) |
| 10 | UC-10_KKT_Details | `UC-10_KKT_Details.postman_collection.json` | [docs/test-cases/UC-10_*](../../docs/test-cases/UC-10_*/) |
| 11 | UC-11_Accruals | `UC-11_Accruals.postman_collection.json` | [docs/test-cases/UC-11_*](../../docs/test-cases/UC-11_*/) |
| 12 | UC-12_Payment | `UC-12_Payment.postman_collection.json` | [docs/test-cases/UC-12_*](../../docs/test-cases/UC-12_*/) |
| 13 | UC-13_14_Employees | `UC-13_14_Employees.postman_collection.json` | [docs/test-cases/UC-13_*](../../docs/test-cases/UC-13_*/) |
| 14 | UC-15_16_NDFL | `UC-15_16_NDFL.postman_collection.json` | [docs/test-cases/UC-15_*](../../docs/test-cases/UC-15_*/) |
| 15 | UC-17_Profile | `UC-17_Profile.postman_collection.json` | [docs/test-cases/UC-17_*](../../docs/test-cases/UC-17_*/) |
| 16 | UC-18_Profile_Edit | `UC-18_Profile_Edit.postman_collection.json` | [docs/test-cases/UC-18_*](../../docs/test-cases/UC-18_*/) |
| 17 | UC-19_Unregistration | `UC-19_Unregistration.postman_collection.json` | [docs/test-cases/UC-19_*](../../docs/test-cases/UC-19_*/) |
| 18 | UC-20_Tax_Regime_Change | `UC-20_Tax_Regime_Change.postman_collection.json` | [docs/test-cases/UC-20_*](../../docs/test-cases/UC-20_*/) |
| 19 | UC-22_Permission_Change | `UC-22_Permission_Change.postman_collection.json` | [docs/test-cases/UC-22_*](../../docs/test-cases/UC-22_*/) |
| 20 | UC-24_Help | `UC-24_Help.postman_collection.json` | [docs/test-cases/UC-24_*](../../docs/test-cases/UC-24_*/) |
| 21 | UC-25_Dictionaries | `UC-25_Dictionaries.postman_collection.json` | [docs/test-cases/UC-25_*](../../docs/test-cases/UC-25_*/) |

## 🔗 Связанные документы

- [Тест-кейсы](../../docs/test-cases/)
- [MAPPING.md](../../docs/test-cases/MAPPING.md)
- [Переменные окружения](../environments/AUSN_Full_Test_Environment.postman_environment.json)

## ⚠️ Важно

1. **Всегда используйте файл окружения** `environments/AUSN_Full_Test_Environment.postman_environment.json`
2. **Не редактируйте индекс-коллекцию** вручную — она генерируется автоматически

---

**Дата обновления:** 2026-06-04  
**Инструмент:** Refactoring Script v1.0

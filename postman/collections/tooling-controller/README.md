# 🛠️ Tooling Controller API Collection

Коллекция для тестирования Tooling Controller API — 13 эндпоинтов для ручного управления фоновыми задачами АУСН.

## 📋 Эндпоинты

| № | Endpoint | Метод | Описание |
|---|----------|-------|----------|
| 1 | `/force-operations-load` | POST | Загрузка операций из ДБО |
| 2 | `/force-taxpayers-load` | POST | Загрузка налогоплательщиков |
| 3 | `/force-taxpayers-request` | POST | Запрос налогоплательщиков (Kafka) |
| 4 | `/force-operations-request` | POST | Запрос операций (Kafka) |
| 5 | `/force-get-client-taxpayers-status` | POST | Запрос статусов клиентов |
| 6 | `/force-get-taxpayers-registry-request` | POST | Запрос реестра налогоплательщиков |
| 7 | `/force-bind-partner-request` | POST | Привязка к партнеру |
| 8 | `/force-granted-permissions-request` | POST | Запрос привилегий |
| 9 | `/force-operations-sending` | POST | Отправка операций в ФНС |
| 10 | `/invalidate-outdated-message-requests` | POST | Удаление message_requests |
| 11 | `/force-operations-cancel` | POST | Отмена операций с переразметкой |
| 12 | `/force-unbind-partner-request` | POST | Отвязка от партнера |
| 13 | `/force-notification-ack` | POST | Подтверждение ФНС |

## 🚀 Использование

### Запуск через Newman

```bash
newman run postman/collections/tooling-controller/AUSN_Tooling_Controller.postman_collection.json \
  --environment postman/environments/AUSN_Full_Test_Environment.postman_environment.json \
  --verbose
```

### Запуск отдельного эндпоинта

Импортируйте коллекцию в Postman и выполните нужный запрос вручную.

## 🔗 Документация

- [Тест-кейсы](../../docs/tooling-test-cases/)
- [Swagger спецификация](../api-docs.json)

---

**Дата обновления:** 2026-06-04

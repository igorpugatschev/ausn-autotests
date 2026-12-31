# Скрипты AUSN QA Project

Каталог содержит вспомогательные скрипты для QA-автоматизации. Основной источник проверок проекта - `pytest`; Postman используется как вторичный и синхронизируемый артефакт.

## Структура

- `scripts/generate_manual_postman_collections.py` - генерация `postman/collections/manual-regression` из pytest-сценариев.
- `scripts/kafka/` - утилиты для Kafka-проверок: отправка, чтение и проверка сообщений.
- `scripts/runners/` - batch/runner-скрипты для воспроизводимых запусков поверх pytest.
- `scripts/tools/` - диагностические и сервисные QA-утилиты.

## Postman

```bash
python scripts/generate_manual_postman_collections.py
python postman/runners/run_all_kafka_tests.py
python postman/runners/run_single_collection.py kafka_categorizer_acquiring
```

Postman runner-коллекции поддерживаются для ручной регрессии. Основное покрытие Kafka Categorizer ведется в pytest и сверяется с актуальным набором `RULE_NAME`.

## Проверки

```bash
ruff check scripts/ postman/runners/
pytest tests/kafka/categorizer -v
```

## UTF-8 в PowerShell

Если PowerShell показывает русский текст как UTF-8-as-CP1251/CP1252 mojibake
(например, последовательности с `U+0420 U+045F`, `U+0421 U+0403` или `U+0432 U+0402`),
файл обычно не поврежден: консоль декодирует UTF-8 не той кодировкой. Для проектных запусков используйте wrapper:

```powershell
.\scripts\with_utf8_console.cmd .venv\Scripts\python.exe scripts\check_text_encoding.py --mojibake-only
```

Проверка только поврежденного UTF-8/mojibake:

```powershell
.venv\Scripts\python.exe scripts\check_text_encoding.py --mojibake-only
```

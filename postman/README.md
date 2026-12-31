# Postman Collections и окружения

Каталог содержит Postman-артефакты для ручной и полуавтоматической проверки. Основной источник тестового покрытия - pytest; Postman-коллекции синхронизируются с pytest-сценариями и используются как вторичный QA-инструмент.

## Структура

```text
postman/
├── collections/
│   └── manual-regression/        # коллекции, сгенерированные из pytest: API, tooling, Kafka Categorizer
├── environments/                 # Postman environment files
└── runners/
    ├── run_all_kafka_tests.py    # запуск kafka_categorizer_* из manual-regression
    └── run_single_collection.py  # запуск одной коллекции по имени
```

## Kafka Categorizer

Ручные Postman-коллекции для Kafka Categorizer поддерживаются для воспроизводимых проверок и сверки с pytest. Основное покрытие правил ведется в pytest и документации `docs/categorize-rules`.

## Быстрый Запуск

```bash
# Сгенерировать ручные Postman-коллекции из pytest-сценариев
python scripts/generate_manual_postman_collections.py

# Запустить все Kafka Categorizer коллекции
python postman/runners/run_all_kafka_tests.py

# Запустить одну коллекцию
python postman/runners/run_single_collection.py kafka_categorizer_acquiring
```

## Manual Regression

- Коллекции формируются из pytest test-case definitions.
- API/HTTP, Kafka/Redpanda и Manual/DB проверки хранятся вместе с ожидаемыми статусами.
- Kafka Categorizer коллекции синхронизируются по значениям `RULE_NAME`.

## Сопровождение

После изменения pytest-сценариев нужно регенерировать Postman-артефакты:

```bash
python scripts/generate_manual_postman_collections.py
```

После изменения окружения нужно обновить:

```text
postman/environments/AUSN_Full_Test_Environment.postman_environment.json
```

## Важно

1. Основной источник истины - pytest и QA-документация проекта.
2. Postman-коллекции вторичны и должны синхронизироваться с pytest.
3. Manual/DB items требуют ручной подготовки стенда или отдельной tooling/DB-проверки.
4. Legacy-коллекции не должны расходиться с актуальным `manual-regression`.

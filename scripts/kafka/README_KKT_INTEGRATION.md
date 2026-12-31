# Использование Kafka-утилит для тестирования ККТ Детализации

**Версия:** 1.1  
**Дата:** 26 марта 2026 г.  
**Статус:** ✅ Реализовано

---

## ✅ Реализованные компоненты

| Скрипт | Статус | Описание |
|--------|--------|----------|
| `send_kafka_message.py` | ✅ Готов | Поддержка `FD_REQUEST` через параметр `message_type` |
| `read_kafka_messages.py` | ✅ Готов | Поддержка `FD_REPORT` через параметр `message_type` |
| `verify_fd_report_result.py` | ✅ Готов | Проверка результатов ККТ |
| `run_fd_report_tests.py` | ✅ Готов | Батч-раннер тестов |
| `ausn.fd-report-in.json` | ✅ Готов | Тестовые сценарии |

---

## 🚀 Быстрый старт

### 1. Отправка FD_REQUEST вручную

```bash
# Отправка запроса ККТ
python scripts/kafka/send_kafka_message.py FD_REQUEST

# Отправка запроса категоризатора (по умолчанию)
python scripts/kafka/send_kafka_message.py
```

### 2. Чтение FD_REPORT вручную

```bash
# Чтение сообщений ККТ
python scripts/kafka/read_kafka_messages.py FD_REPORT

# Чтение сообщений категоризатора (по умолчанию)
python scripts/kafka/read_kafka_messages.py
```

### 3. Проверка результата

```bash
# Проверка по requestId
python scripts/kafka/verify_fd_report_result.py --request-id 550e8400-e29b-41d4-a716-446655440000

# Проверка по expected (base64)
python scripts/kafka/verify_fd_report_result.py --expected-b64 eyJ0eXBlIjoi...
```

### 4. Запуск батч-раннера

```bash
# Все тесты
python scripts/runners/run_fd_report_tests.py

# Конкретные сценарии
python scripts/runners/run_fd_report_tests.py --scenarios P01,N01,B01

# С задержкой 10 минут
python scripts/runners/run_fd_report_tests.py --delay 600

# Сухой прогон
python scripts/runners/run_fd_report_tests.py --dry-run
```

---

## 📋 Обзор

Существующие Python-скрипты для тестирования категоризатора операций могут быть адаптированы для тестирования ККТ Детализации. Ниже приведён анализ применимости и план адаптации.

---

## 🔧 Существующие скрипты

### 1. `scripts/kafka/send_kafka_message.py`

**Назначение:** Отправка сообщений в Kafka через Redpanda Console API

**Текущее использование:**
- Топик: `operation-categorizer.operation-in`
- Формат: `{"type": "OPERATION", "body": {...}}`

**Применимость для ККТ:**
| Аспект | Статус | Комментарий |
|--------|--------|-------------|
| **Метод отправки** | ✅ Готов | Redpanda Console API тот же |
| **Формат сообщения** | ⚠️ Требует адаптации | ККТ использует `{"type": "FD_REQUEST", "body": {...}}` |
| **Топик** | ⚠️ Требует изменения | `ausn.fd-report-in` вместо `operation-categorizer.operation-in` |

**Пример для ККТ:**
```python
from scripts.kafka.send_kafka_message import send_kafka_message

# Сообщение для ККТ Детализации
kkt_message = {
    "type": "FD_REQUEST",
    "body": {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "inn": "900000000031",
        "dateFrom": "2025-01-01",
        "dateTo": "2025-01-31",
        "kktRegId": "0001234567891234",
        "operationTaxbaseCode": null
    }
}

result = send_kafka_message(
    topic="ausn.fd-report-in",
    message_data=kkt_message,
)
```

---

### 2. `scripts/kafka/read_kafka_messages.py`

**Назначение:** Чтение сообщений из Kafka через Redpanda Console API

**Текущее использование:**
- Топик: `operation-categorizer.operation-out`
- Поиск по: `operationId`, `operationTraceId`

**Применимость для ККТ:**
| Аспект | Статус | Комментарий |
|--------|--------|-------------|
| **Метод чтения** | ✅ Готов | Redpanda Console API тот же |
| **Формат сообщения** | ⚠️ Требует адаптации | ККТ использует `{"type": "FD_REPORT", "body": {...}}` |
| **Топик** | ⚠️ Требует изменения | `ausn.fd-report-out` вместо `operation-categorizer.operation-out` |
| **Поиск по ID** | ⚠️ Требует адаптации | Поиск по `id` (requestId) вместо `operationId` |

**Пример для ККТ:**
```python
from scripts.kafka.read_kafka_messages import get_kafka_messages, find_message_by_id

# Чтение из топика ККТ
messages = get_kafka_messages(
    topic="ausn.fd-report-out",
    max_results=100
)

# Поиск по requestId
request_id = "550e8400-e29b-41d4-a716-446655440000"
found = find_message_by_id(messages, request_id)

if found:
    print(f"✅ Найдено: documentsCount = {found.get('documentsCount')}")
    print(f"   documentList: {len(found.get('documentList', []))} документов")
```

---

### 3. `scripts/kafka/verify_categorizer_result.py`

**Назначение:** Проверка результата категоризации в Kafka

**Текущее использование:**
- Сравнение `CATEGORIZED_OPERATION` с ожидаемым результатом
- Поиск по `operationIdempotencyKey` + `operationDocId`
- Коды возврата: 0=PASS, 1=FAIL, 2=NOT_FOUND

**Применимость для ККТ:**
| Аспект | Статус | Комментарий |
|--------|--------|-------------|
| **Логика сравнения** | ⚠️ Требует адаптации | ККТ использует другую структуру (`FD_REPORT`) |
| **Поиск по ключам** | ⚠️ Требует адаптации | Поиск по `id` (requestId) |
| **Формат expected** | ⚠️ Требует изменения | Ожидается `FD_REPORT`, а не `CATEGORIZED_OPERATION` |

**Необходимые изменения:**
1. Добавить поддержку типа `FD_REPORT`
2. Изменить поиск: по `id` вместо `operationIdempotencyKey`
3. Адаптировать сравнение: `documentsCount`, `documentList`, `refusalToAccept`

---

### 4. `postman/runners/run_all_kafka_tests.py`

**Назначение:** Пакетный запуск тестов категоризатора

**Текущее использование:**
- Чтение тестов из Postman-коллекции
- Отправка в Kafka
- Ожидание обработки
- Проверка результата

**Применимость для ККТ:**
| Аспект | Статус | Комментарий |
|--------|--------|-------------|
| **Архитектура** | ✅ Применима | Общая схема та же |
| **Извлечение тестов** | ⚠️ Требует адаптации | Другая структура коллекции |
| **Отправка в Kafka** | ✅ Применима | Через `send_kafka_message.py` |
| **Проверка результата** | ⚠️ Требует адаптации | Через модифицированный `verify_categorizer_result.py` |

---

## 🎯 План адаптации

### Этап 1: Создание утилит для ККТ

**Файлы:**
- `scripts/kafka/send_fd_request.py` — отправка FD_REQUEST
- `scripts/kafka/read_fd_report.py` — чтение FD_REPORT
- `scripts/kafka/verify_fd_report_result.py` — проверка результата

**Или универсальный подход:**
- Модифицировать существующие скрипты для поддержки обоих типов

---

### Этап 2: Модификация `send_kafka_message.py`

**Изменения:**
```python
# Добавить поддержку разных типов сообщений
def send_kafka_message(
    topic: str,
    message_data: dict,
    message_type: str = "OPERATION",  # или "FD_REQUEST"
    key: str | None = None,
) -> dict:
    """
    Args:
        message_type: Тип сообщения ("OPERATION" или "FD_REQUEST")
    """
    # Формирование сообщения в зависимости от типа
    if message_type == "FD_REQUEST":
        full_message = {
            "type": "FD_REQUEST",
            "body": message_data
        }
    else:
        full_message = {
            "type": "OPERATION",
            "body": message_data
        }
    
    # ... остальной код без изменений
```

---

### Этап 3: Модификация `read_kafka_messages.py`

**Изменения:**
```python
def get_kafka_messages(
    topic: str = "operation-categorizer.operation-out",
    max_results: int = 500,
    message_type: str = "OPERATION"  # или "FD_REPORT"
):
    """
    Args:
        message_type: Тип сообщений для фильтрации
    """
    # ... код чтения без изменений
    
    # Фильтрация по типу сообщения
    if message_type == "FD_REPORT":
        messages = [m for m in messages if m.get("type") == "FD_REPORT"]
    
    return messages


def find_message_by_id(messages: list, expected_id: str, id_field: str = "id"):
    """
    Args:
        id_field: Поле для поиска ("id" для ККТ, "operationId" для категоризатора)
    """
    for msg in messages:
        body = msg.get('body', msg)
        
        # Поиск по указанному полю
        if body.get(id_field) == expected_id:
            return body
    
    return None
```

---

### Этап 4: Создание `verify_fd_report_result.py`

**Структура:**
```python
"""
Скрипт для проверки результата обработки запроса ККТ в Kafka.

Коды возврата:
  0 = PASS (сообщение найдено, соответствует ожидаемому)
  1 = FAIL (сообщение найдено, есть расхождения)
  2 = NOT_FOUND (сообщение не найдено)
"""

import argparse
import base64
import json
import sys
from read_kafka_messages import get_kafka_messages


def compare_fd_report(expected: dict, actual: dict) -> list[dict]:
    """
    Сравнение ожидаемого и фактического FD_REPORT.
    
    Поля для сравнения:
    - documentsCount
    - documentList (количество и содержание)
    - refusalToAccept
    """
    diffs = []
    
    # documentsCount
    exp_count = expected.get("documentsCount")
    act_count = actual.get("documentsCount")
    
    if exp_count is not None and exp_count != act_count:
        diffs.append({
            "field": "documentsCount",
            "expected": exp_count,
            "actual": act_count
        })
    
    # documentList
    exp_docs = expected.get("documentList", [])
    act_docs = actual.get("documentList", [])
    
    if len(exp_docs) != len(act_docs):
        diffs.append({
            "field": "documentList.length",
            "expected": len(exp_docs),
            "actual": len(act_docs)
        })
    else:
        # Сравнение каждого документа
        for i, (exp_doc, act_doc) in enumerate(zip(exp_docs, act_docs)):
            prefix = f"documentList[{i}]"
            
            # fdNum
            if exp_doc.get("fdNum") != act_doc.get("fdNum"):
                diffs.append({
                    "field": f"{prefix}.fdNum",
                    "expected": exp_doc.get("fdNum"),
                    "actual": act_doc.get("fdNum")
                })
            
            # sum
            exp_sum = exp_doc.get("sum")
            act_sum = act_doc.get("sum")
            if exp_sum is not None and abs(float(exp_sum) - float(act_sum)) > 0.01:
                diffs.append({
                    "field": f"{prefix}.sum",
                    "expected": exp_sum,
                    "actual": act_sum
                })
            
            # taxBaseAmount
            exp_tba = exp_doc.get("taxBaseAmount")
            act_tba = act_doc.get("taxBaseAmount")
            if exp_tba is not None and abs(float(exp_tba) - float(act_tba)) > 0.01:
                diffs.append({
                    "field": f"{prefix}.taxBaseAmount",
                    "expected": exp_tba,
                    "actual": act_tba
                })
    
    # refusalToAccept
    exp_refusal = expected.get("refusalToAccept")
    act_refusal = actual.get("refusalToAccept")
    
    if exp_refusal is not None and exp_refusal != act_refusal:
        diffs.append({
            "field": "refusalToAccept",
            "expected": exp_refusal,
            "actual": act_refusal
        })
    
    return diffs


def main():
    args = parse_args()
    
    # Декодирование ожидаемого результата
    expected = decode_expected(args.expected_b64)
    request_id = args.request_id or expected.get("body", {}).get("id")
    
    # Чтение сообщений
    messages = get_kafka_messages(
        topic=args.topic or "ausn.fd-report-out",
        max_results=args.max_results
    )
    
    # Поиск по requestId
    found = find_message_by_id(messages, request_id, id_field="id")
    
    if not found:
        print("NOT_FOUND: Сообщение не найдено")
        sys.exit(2)
    
    # Сравнение
    exp_body = expected.get("body", expected)
    diffs = compare_fd_report(exp_body, found)
    
    if not diffs:
        print("PASS: Сообщение найдено, соответствует ожидаемому")
        sys.exit(0)
    else:
        print("FAIL: Сообщение найдено, есть расхождения")
        for d in diffs:
            print(f"  {d['field']}: expected={d['expected']}, actual={d['actual']}")
        sys.exit(1)


if __name__ == "__main__":
    main()
```

---

### Этап 5: Создание `run_fd_report_tests.py`

**Структура:**
```python
"""
Батч-раннер тестов ККТ Детализации.

Использование:
    # Все тесты
    python run_fd_report_tests.py
    
    # Конкретные сценарии
    python run_fd_report_tests.py --scenarios P01,N01,B01
    
    # С задержкой
    python run_fd_report_tests.py --delay 300  # 5 минут
"""

import argparse
import base64
import json
import subprocess
import sys
import time
from pathlib import Path

# Импорт утилит
from send_kafka_message import send_kafka_message
from read_kafka_messages import get_kafka_messages


def load_test_scenarios(scenario_file: str) -> list[dict]:
    """Загрузка сценариев из JSON-файла."""
    with open(scenario_file, encoding="utf-8") as f:
        return json.load(f)


def send_fd_request(scenario: dict) -> dict:
    """Отправка FD_REQUEST в Kafka."""
    message = {
        "type": "FD_REQUEST",
        "body": scenario["request"]
    }
    
    result = send_kafka_message(
        topic="ausn.fd-report-in",
        message_data=message,
    )
    
    return {
        "request_id": scenario["request"]["id"],
        "scenario_name": scenario["name"],
        "expected": scenario["expected"],
        "send_result": result
    }


def verify_fd_report(request_id: str, expected: dict, max_results: int = 50) -> int:
    """Проверка FD_REPORT через verify_fd_report_result.py."""
    b64 = base64.b64encode(json.dumps({
        "type": "FD_REPORT",
        "body": expected
    }).encode()).decode()
    
    result = subprocess.run(
        [sys.executable, "scripts/kafka/verify_fd_report_result.py",
         "--expected-b64", b64,
         "--request-id", request_id,
         "--max-results", str(max_results)],
        capture_output=True,
        text=True
    )
    
    return result.returncode


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenarios", help="Сценарии через запятую")
    parser.add_argument("--delay", type=int, default=300, help="Задержка (сек)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    
    # Загрузка сценариев
    scenarios = load_test_scenarios("data/kafka_topics/ausn.fd-report-in.json")
    
    # Фильтрация
    if args.scenarios:
        scenario_ids = args.scenarios.split(",")
        scenarios = [s for s in scenarios if s["test_key"] in scenario_ids]
    
    print(f"Тестов для запуска: {len(scenarios)}")
    
    if args.dry_run:
        for s in scenarios:
            print(f"  {s['test_key']}: {s['test_name']}")
        return
    
    # Выполнение
    results = {"pass": 0, "fail": 0, "not_found": 0}
    
    for scenario in scenarios:
        print(f"\n[{scenario['test_key']}] Отправка запроса...")
        send_result = send_fd_request(scenario)
        
        print(f"  Ожидание {args.delay} сек...")
        time.sleep(args.delay)
        
        print(f"  Проверка результата...")
        exit_code = verify_fd_report(
            send_result["request_id"],
            send_result["expected"]
        )
        
        if exit_code == 0:
            results["pass"] += 1
        elif exit_code == 1:
            results["fail"] += 1
        else:
            results["not_found"] += 1
    
    # Итоги
    print(f"\nВсего: {sum(results.values())}")
    print(f"PASS: {results['pass']}")
    print(f"FAIL: {results['fail']}")
    print(f"NOT_FOUND: {results['not_found']}")


if __name__ == "__main__":
    main()
```

---

## 📊 Сравнение подходов

### Вариант A: Модификация существующих скриптов

**Преимущества:**
- ✅ Единая кодовая база
- ✅ Меньше дублирования кода
- ✅ Легче поддерживать

**Недостатки:**
- ⚠️ Сложнее логика (поддержка двух типов сообщений)
- ⚠️ Риск сломать существующие тесты

---

### Вариант B: Создание отдельных скриптов для ККТ

**Преимущества:**
- ✅ Чёткое разделение ответственности
- ✅ Нет риска для существующих тестов
- ✅ Проще отладка

**Недостатки:**
- ⚠️ Дублирование кода
- ⚠️ Больше файлов для поддержки

---

### Рекомендуемый подход: **Вариант A с модульной архитектурой**

**Структура:**
```
scripts/kafka/
├── __init__.py
├── common/
│   ├── redpanda_client.py      # Общий клиент для Redpanda
│   └── message_validator.py    # Валидация сообщений
├── categorizer/
│   ├── send_operation.py       # Отправка OPERATION
│   ├── read_result.py          # Чтение CATEGORIZED_OPERATION
│   └── verify_result.py        # Проверка категоризации
└── kkt/
    ├── send_fd_request.py      # Отправка FD_REQUEST
    ├── read_fd_report.py       # Чтение FD_REPORT
    └── verify_fd_report.py     # Проверка ККТ
```

---

## 📁 Примеры тестовых данных

### Файл: `data/kafka_topics/ausn.fd-report-in.json`

```json
{
  "metadata": {
    "topic": "ausn.fd-report-in",
    "description": "Запрос детализации ККТ",
    "direction": "in"
  },
  "scenarios": [
    {
      "test_key": "P01",
      "test_name": "Успешный запрос детализации",
      "request": {
        "id": "550e8400-e29b-41d4-a716-446655440000",
        "inn": "900000000031",
        "dateFrom": "2025-01-01",
        "dateTo": "2025-01-31",
        "kktRegId": "0001234567891234"
      },
      "expected": {
        "documentsCount": 3,
        "documentList": [
          {
            "fdNum": "123",
            "fnNum": "9999999901234567",
            "kktRegId": "0001234567891234",
            "date": "2025-01-05T14:30:00",
            "sum": 1500.00,
            "taxBaseAmount": 1200.00
          }
        ],
        "refusalToAccept": null
      }
    },
    {
      "test_key": "N01",
      "test_name": "Ошибка ФНС (отказ валидации)",
      "request": {
        "id": "660f9511-f3ac-52e5-b827-557766551111",
        "inn": "900000000031",
        "dateFrom": "2025-01-01",
        "dateTo": "2025-01-31",
        "kktRegId": "0001234567891234"
      },
      "expected": {
        "documentsCount": 0,
        "documentList": null,
        "refusalToAccept": [
          {
            "code": "INVALID_PERIOD",
            "description": "Запрошенный период превышает допустимый лимит"
          }
        ]
      }
    }
  ]
}
```

---

## 🚀 Быстрый старт

### 1. Установка зависимостей

```bash
pip install httpx python-dotenv
```

### 2. Настройка окружения

```bash
# .env
REDPANDA_CONSOLE_URL=http://127.0.0.1:8090
```

### 3. Запуск тестов

```bash
# Сухой прогон
python scripts/runners/run_fd_report_tests.py --dry-run

# Все тесты
python scripts/runners/run_fd_report_tests.py

# Конкретные сценарии
python scripts/runners/run_fd_report_tests.py --scenarios P01,N01

# С задержкой 10 минут
python scripts/runners/run_fd_report_tests.py --delay 600
```

---

## 📝 История изменений

| Дата | Изменение |
|------|-----------|
| 2026-03-26 | Первоначальная версия |

---

## 🔗 Связанные документы

- [`scripts/kafka/send_kafka_message.py`](../../scripts/kafka/send_kafka_message.py)
- [`scripts/kafka/read_kafka_messages.py`](../../scripts/kafka/read_kafka_messages.py)
- [`scripts/kafka/verify_categorizer_result.py`](../../scripts/kafka/verify_categorizer_result.py)
- [`postman/runners/run_all_kafka_tests.py`](../../postman/runners/run_all_kafka_tests.py)
- [`docs/kkt-test-cases/`](../docs/kkt-test-cases/) — Тест-кейсы ККТ

---

**Конец документа**

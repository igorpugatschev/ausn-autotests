"""
Генератор правок для Postman-коллекции Operation Categorizer.

Модифицирует актуальную Kafka categorizer Postman-коллекцию:
1. Send-запросы: добавляет генерацию expected_result в pre-request
2. Read-запросы: заменяет Tests-скрипт на вывод команды Python в Console

Использование:
    python update_collection_scripts.py
    python update_collection_scripts.py --dry-run          # только подсчёт, без записи
    python update_collection_scripts.py --backup            # создать .bak перед записью
"""

import argparse
import csv
import json
import re
import shutil
from pathlib import Path


# ---------- Пути ----------
SCRIPT_DIR = Path(__file__).parent
COLLECTION_PATH = (
    SCRIPT_DIR.parent.parent
    / "postman"
    / "collections"
    / "manual-regression"
    / "kafka_categorizer_acquiring.postman_collection.json"
)
RULES_CSV_PATH = SCRIPT_DIR.parent.parent / "docs" / "categorizer-wiki" / "rules.csv"


# ---------- Парсинг rules.csv ----------


def parse_rules_csv() -> dict:
    """Парсит rules.csv → dict: rule_name → {markupItems, enabled, priority}."""
    rules = {}
    with RULES_CSV_PATH.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row["name"]
            try:
                data = json.loads(row["data"])
            except json.JSONDecodeError:
                continue
            markup_items = data.get("markupItems", [])
            is_complex = any("@ruleExpressionFacade" in item.get("computation", "") for item in markup_items)
            rules[name] = {
                "markupItems": markup_items,
                "enabled": row.get("enabled", "true") == "true",
                "priority": data.get("priority"),
                "is_complex": is_complex,
            }
    return rules


# ---------- Определение типа теста ----------


def is_negative_test(request_name: str) -> bool:
    """Определяет негативный тест по имени запроса: N1 Send, N2 Send, ..."""
    return bool(re.match(r"^N\d+\s+Send", request_name))


def get_test_id(request_name: str) -> str:
    """Извлекает ID теста из имени: 'P1 Send: ...' → 'P1'."""
    m = re.match(r"^([PNBSG]\d+)\s+", request_name)
    return m.group(1) if m else ""


# ---------- Генерация JS-кода для Send pre-request ----------


def build_send_expected_simple(rule_name: str, rule_data: dict) -> list[str]:
    """Генерирует JS-код expected_result для простого правила (позитивный тест)."""
    items = rule_data["markupItems"]
    item = items[0]
    tbc = item.get("taxBaseCode", 5)
    cc = item.get("categoryCode")
    has_foreign = bool(item.get("foreignComputation"))

    cc_js = f'"{cc}"' if cc is not None else "null"
    foreign_js = "messageBody.foreignCurrencyAmount || null" if has_foreign else "null"

    return [
        "",
        "// === expected_result: позитивный тест (простое правило) ===",
        "const expectedResult = {",
        '    type: "CATEGORIZED_OPERATION",',
        "    body: {",
        "        operationTraceId: messageBody.operationDocId,",
        "        operationId: messageBody.operationIdempotencyKey,",
        '        statusCode: "IN_PROGRESS",',
        "        statusMessage: null,",
        '        categorySource: messageBody.categorySource || "ACCOUNTING",',
        "        markupItems: [",
        "            {",
        f'                taxBaseCode: "{tbc}",',
        f"                categoryCode: {cc_js},",
        "                taxBaseAmount: messageBody.amount,",
        f"                foreignCurrencyAmount: {foreign_js}",
        "            }",
        "        ],",
        "        operationIdempotencyKey: messageBody.operationIdempotencyKey,",
        "        operationDocId: messageBody.operationDocId,",
        "        amount: messageBody.amount",
        "    }",
        "};",
        "pm.environment.set('expected_idempotency_key', messageBody.operationIdempotencyKey);",
        "pm.environment.set('expected_doc_id', messageBody.operationDocId);",
        "pm.environment.set('expected_result', JSON.stringify(expectedResult));",
    ]


def build_send_expected_complex(rule_name: str, rule_data: dict) -> list[str]:
    """Генерирует JS-код expected_result для сложного правила (только структура)."""
    items = rule_data["markupItems"]
    markup_js_parts = []
    for item in items:
        tbc = item.get("taxBaseCode", 5)
        cc = item.get("categoryCode")
        cc_js = f'"{cc}"' if cc is not None else "null"
        markup_js_parts.append(
            f'            {{ taxBaseCode: "{tbc}", categoryCode: {cc_js}, taxBaseAmount: null, foreignCurrencyAmount: null }}',
        )
    markup_js = ",\n".join(markup_js_parts)

    return [
        "",
        "// === expected_result: позитивный тест (сложное правило — только структура) ===",
        "const expectedResult = {",
        '    type: "CATEGORIZED_OPERATION",',
        "    body: {",
        "        operationTraceId: messageBody.operationDocId,",
        "        operationId: messageBody.operationIdempotencyKey,",
        '        statusCode: "IN_PROGRESS",',
        "        statusMessage: null,",
        '        categorySource: messageBody.categorySource || "ACCOUNTING",',
        "        markupItems: [",
        markup_js,
        "        ],",
        "        operationIdempotencyKey: messageBody.operationIdempotencyKey,",
        "        operationDocId: messageBody.operationDocId,",
        "        amount: messageBody.amount",
        "    }",
        "};",
        "pm.environment.set('expected_idempotency_key', messageBody.operationIdempotencyKey);",
        "pm.environment.set('expected_doc_id', messageBody.operationDocId);",
        "pm.environment.set('expected_result', JSON.stringify(expectedResult));",
    ]


def build_send_expected_negative(rule_name: str) -> list[str]:
    """Генерирует JS-код expected_result для негативного теста."""
    return [
        "",
        "// === expected_result: негативный тест ===",
        "const expectedResult = {",
        '    type: "NEGATIVE_TEST",',
        "    body: {",
        "        operationIdempotencyKey: messageBody.operationIdempotencyKey,",
        "        operationDocId: messageBody.operationDocId,",
        f'        expectedRule: "{rule_name}",',
        '        expectation: "RULE_NOT_APPLIED"',
        "    }",
        "};",
        "pm.environment.set('expected_idempotency_key', messageBody.operationIdempotencyKey);",
        "pm.environment.set('expected_doc_id', messageBody.operationDocId);",
        "pm.environment.set('expected_result', JSON.stringify(expectedResult));",
        "pm.environment.set('expected_case_type', 'negative');",
    ]


# ---------- Генерация нового Tests-скрипта для Read ----------

READ_TESTS_SCRIPT = [
    "// === Read: вывод команды проверки в Console ===",
    "",
    "const expectedResult = pm.environment.get('expected_result');",
    "const idempotencyKey = pm.environment.get('expected_idempotency_key');",
    "const docId = pm.environment.get('expected_doc_id');",
    "const ruleName = pm.environment.get('expected_rule_name');",
    "const caseType = pm.environment.get('expected_case_type') || 'positive';",
    "",
    "// 1. Проверка доступности топиков",
    "pm.test('Kafka topics API доступен', function () {",
    "    pm.response.to.have.status(200);",
    "});",
    "",
    "// 2. Вывод информации в Console",
    'console.log("=".repeat(55));',
    'console.log("  " + ruleName + " | " + caseType);',
    'console.log("=".repeat(55));',
    'console.log("  idempotencyKey: " + idempotencyKey);',
    'console.log("  docId: " + docId);',
    'console.log("");',
    "",
    "if (expectedResult) {",
    "    try {",
    "        const parsed = JSON.parse(expectedResult);",
    '        console.log("  Ожидаемый результат:");',
    "        console.log(JSON.stringify(parsed, null, 2));",
    "    } catch(e) {",
    '        console.log("  Ожидаемый результат: " + expectedResult);',
    "    }",
    '    console.log("");',
    '    console.log("=".repeat(55));',
    '    console.log("  Скопируйте и выполните команду:");',
    '    console.log("=".repeat(55));',
    '    console.log("");',
    "",
    "    // Формируем base64 для CLI",
    "    const b64 = Buffer.from(expectedResult).toString('base64');",
    '    console.log("python scripts/kafka/verify_categorizer_result.py --expected-b64 " + b64);',
    '    console.log("");',
    "",
    "    // Альтернатива: поиск без сравнения",
    '    console.log("--- ИЛИ только поиск: ---");',
    '    console.log("python scripts/kafka/verify_categorizer_result.py --idempotency-key " + idempotencyKey + " --doc-id " + docId);',
    '    console.log("");',
    '    console.log("=".repeat(55));',
    "} else {",
    '    console.log("  Ожидаемый результат не задан. Запустите Send-запрос сначала.");',
    "}",
]


# ---------- Обработка коллекции ----------


def has_expected_result_block(exec_lines: list[str]) -> bool:
    """Проверяет, был ли уже добавлен блок expected_result."""
    joined = "\n".join(exec_lines)
    return "expected_result" in joined and "expectedResult" in joined


def process_send_request(item: dict, rule_name: str, rule_data: dict) -> bool:
    """Модифицирует pre-request Send-запроса. Возвращает True если изменён."""
    name = item.get("name", "")
    events = item.get("event", [])

    prerequest = None
    for ev in events:
        if ev.get("listen") == "prerequest":
            prerequest = ev
            break

    if not prerequest or "script" not in prerequest:
        return False

    exec_lines = prerequest["script"].get("exec", [])

    # Не добавляем повторно
    if has_expected_result_block(exec_lines):
        return False

    # Определяем тип теста и генерируем блок
    if is_negative_test(name):
        new_lines = build_send_expected_negative(rule_name)
    elif rule_data["is_complex"]:
        new_lines = build_send_expected_complex(rule_name, rule_data)
    else:
        new_lines = build_send_expected_simple(rule_name, rule_data)

    exec_lines.extend(new_lines)
    prerequest["script"]["exec"] = exec_lines
    return True


def process_read_request(item: dict) -> bool:
    """Заменяет Tests-скрипт Read-запроса. Возвращает True если изменён."""
    events = item.get("event", [])

    test_event = None
    for ev in events:
        if ev.get("listen") == "test":
            test_event = ev
            break

    if not test_event or "script" not in test_event:
        return False

    old_exec = test_event["script"].get("exec", [])

    # Проверяем, что это старый скрипт с pm.sendRequest
    joined = "\n".join(old_exec)
    if "pm.sendRequest" not in joined:
        # Уже заменён или другой формат
        if "verify_categorizer_result" in joined:
            return False  # Уже обновлён
        # Неизвестный скрипт — не трогаем
        return False

    test_event["script"]["exec"] = list(READ_TESTS_SCRIPT)
    return True


def get_rule_data(rule_name: str, rules: dict, stats: dict) -> dict:
    """Return rule data or default values for missing CSV entry."""
    if rule_name in rules:
        return rules[rule_name]

    stats["rules_not_in_csv"].append(rule_name)
    return {
        "markupItems": [{"computation": "amount", "taxBaseCode": 5}],
        "enabled": True,
        "is_complex": False,
    }


def process_request_item(request_item: dict, rule_name: str, rule_data: dict, stats: dict, dry_run: bool) -> None:
    """Update collection request item statistics."""
    req_name = request_item.get("name", "")
    if "Send" in req_name:
        if dry_run or process_send_request(request_item, rule_name, rule_data):
            stats["send_modified"] += 1
        else:
            stats["send_skipped"] += 1
        return

    if "Read" in req_name:
        if dry_run or process_read_request(request_item):
            stats["read_modified"] += 1
        else:
            stats["read_skipped"] += 1


def process_collection(collection: dict, rules: dict, dry_run: bool = False) -> dict:
    """Process the whole collection and return statistics."""
    stats = {
        "send_modified": 0,
        "send_skipped": 0,
        "read_modified": 0,
        "read_skipped": 0,
        "rules_found": 0,
        "rules_not_in_csv": [],
    }

    op_cat_folder = next(
        (top_item for top_item in collection.get("item", []) if top_item.get("name") == "Operation Categorizer"),
        None,
    )
    if not op_cat_folder:
        print("  Error: folder 'Operation Categorizer' was not found")
        return stats

    for rule_folder in op_cat_folder.get("item", []):
        rule_name = rule_folder.get("name", "")
        stats["rules_found"] += 1
        rule_data = get_rule_data(rule_name, rules, stats)
        for request_item in rule_folder.get("item", []):
            process_request_item(request_item, rule_name, rule_data, stats, dry_run)

    return stats


# ---------- Main ----------


def main():

    parser = argparse.ArgumentParser(description="Обновление скриптов Postman-коллекции")
    parser.add_argument("--dry-run", action="store_true", help="Только подсчёт, без записи")
    parser.add_argument("--backup", action="store_true", help="Создать .bak перед записью")
    args = parser.parse_args()

    print("=== Обновление Postman-коллекции Operation Categorizer ===\n")

    # 1. Парсинг rules.csv
    print("Парсинг rules.csv...")
    rules = parse_rules_csv()
    simple = sum(1 for r in rules.values() if not r["is_complex"])
    complex_ = sum(1 for r in rules.values() if r["is_complex"])
    print(f"  Правил: {len(rules)} (простых: {simple}, сложных: {complex_})\n")

    # 2. Загрузка коллекции
    print(f"Загрузка коллекции: {COLLECTION_PATH.name}...")
    with COLLECTION_PATH.open(encoding="utf-8") as f:
        collection = json.load(f)
    print("  Загружена\n")

    # 3. Обработка
    mode = "DRY-RUN" if args.dry_run else "ОБНОВЛЕНИЕ"
    print(f"Режим: {mode}\n")

    stats = process_collection(collection, rules, dry_run=args.dry_run)

    print("\n=== Результат ===")
    print(f"  Папок-правил: {stats['rules_found']}")
    print(f"  Send модифицировано: {stats['send_modified']}")
    print(f"  Send пропущено: {stats['send_skipped']}")
    print(f"  Read модифицировано: {stats['read_modified']}")
    print(f"  Read пропущено: {stats['read_skipped']}")

    if stats["rules_not_in_csv"]:
        print(f"\n  Правила не найдены в rules.csv ({len(stats['rules_not_in_csv'])}):")
        for r in stats["rules_not_in_csv"]:
            print(f"    - {r}")

    # 4. Сохранение
    if not args.dry_run:
        if args.backup:
            bak_path = COLLECTION_PATH.with_suffix(".postman_collection.json.bak")
            shutil.copy2(COLLECTION_PATH, bak_path)
            print(f"\n  Бэкап: {bak_path.name}")

        with COLLECTION_PATH.open("w", encoding="utf-8") as f:
            json.dump(collection, f, ensure_ascii=False, indent=2)
        print(f"\n  Коллекция сохранена: {COLLECTION_PATH.name}")
    else:
        print("\n  (dry-run — файл не изменён)")

    print("\nГотово.")


if __name__ == "__main__":
    main()

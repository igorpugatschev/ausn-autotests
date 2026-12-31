"""
Скрипт для проверки результата категоризации операции в Kafka.

Сценарий использования:
1. Postman Send-запрос отправляет OPERATION в operation-categorizer.operation-in
2. Postman Read-запрос выводит в Console команду запуска этого скрипта
3. Пользователь копирует команду и запускает в терминале

Скрипт:
- Получает ожидаемый результат (base64 или ключи поиска)
- Читает последние N сообщений из operation-categorizer.operation-out
- Ищет сообщение по operationIdempotencyKey + operationDocId
- Сравнивает с ожидаемым результатом
- Выводит результат: PASS / FAIL / NOT_FOUND

Коды возврата:
  0 = PASS (сообщение найдено, совпадает с ожидаемым)
  1 = FAIL (сообщение найдено, есть расхождения)
  2 = NOT_FOUND (сообщение не найдено)
"""

import argparse
import base64
import json
import sys
import time

from read_kafka_messages import get_kafka_messages


# Настройка кодировки для Windows console
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Проверка результата категоризации в Kafka",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры:
  # Проверка по base64-кодированному ожидаемому результату (из Console Postman)
  python verify_categorizer_result.py --expected-b64 eyJ0eXBlIjoi...

  # Поиск по ключам идемпотентности (только поиск, без сравнения)
  python verify_categorizer_result.py --idempotency-key trace-self-payout-p1-123 --doc-id SELF-PAYOUT-P1-123
        """,
    )

    parser.add_argument(
        "--expected-b64",
        help="Ожидаемый результат в base64 (полный JSON CATEGORIZED_OPERATION)",
    )
    parser.add_argument(
        "--idempotency-key",
        help="operationIdempotencyKey для поиска сообщения",
    )
    parser.add_argument(
        "--doc-id",
        help="operationDocId для поиска сообщения",
    )
    parser.add_argument(
        "--topic",
        default="operation-categorizer.operation-out",
        help="Kafka-топик для чтения (по умолчанию: operation-categorizer.operation-out)",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=500,
        help="Макс. количество сообщений для чтения (по умолчанию: 500, макс: 500)",
    )
    parser.add_argument(
        "--retry-count",
        type=int,
        default=3,
        help="Количество попыток поиска с задержкой (по умолчанию: 3)",
    )
    parser.add_argument(
        "--retry-delay-ms",
        type=int,
        default=300,
        help="Задержка между попытками в мс (по умолчанию: 300)",
    )

    return parser.parse_args()


def decode_expected(b64_string: str) -> dict:
    """Декодирует ожидаемый результат из base64."""
    decoded = base64.b64decode(b64_string).decode("utf-8")
    return json.loads(decoded)


def find_message_by_keys(messages: list, idempotency_key: str, doc_id: str) -> dict | None:
    """
    Поиск сообщения по паре operationIdempotencyKey + operationDocId.

    Проверяет оба поля body: operationIdempotencyKey и operationDocId.
    Также проверяет operationId (= idempotencyKey после swap) и
    operationTraceId (= docId после swap).
    """
    for msg in messages:
        body = msg.get("body", msg)

        # Прямой поиск по полям DTO
        msg_idem_key = body.get("operationIdempotencyKey", "")
        msg_doc_id = body.get("operationDocId", "")

        if msg_idem_key == idempotency_key and msg_doc_id == doc_id:
            return body

        # Поиск по swapped-полям (operationId = idempotencyKey, operationTraceId = docId)
        msg_op_id = body.get("operationId", "")
        msg_trace_id = body.get("operationTraceId", "")

        if msg_op_id == idempotency_key and msg_trace_id == doc_id:
            return body

    return None


def compare_markup_items(expected_items: list, actual_items: list) -> list[dict]:
    """
    Сравнивает markupItems: taxBaseCode, categoryCode, taxBaseAmount, foreignCurrencyAmount.
    Возвращает список расхождений.
    """
    diffs = []

    if len(expected_items) != len(actual_items):
        diffs.append(
            {
                "field": "markupItems.length",
                "expected": len(expected_items),
                "actual": len(actual_items),
            },
        )
        return diffs

    for i, (exp, act) in enumerate(zip(expected_items, actual_items, strict=False)):
        prefix = f"markupItems[{i}]"

        exp_tbc = str(exp.get("taxBaseCode", ""))
        act_tbc = str(act.get("taxBaseCode", ""))
        if exp_tbc != act_tbc:
            diffs.append(
                {
                    "field": f"{prefix}.taxBaseCode",
                    "expected": exp_tbc,
                    "actual": act_tbc,
                },
            )

        # categoryCode
        exp_cc = exp.get("categoryCode")
        act_cc = act.get("categoryCode")
        if exp_cc is not None and str(exp_cc) != str(act_cc or ""):
            diffs.append(
                {
                    "field": f"{prefix}.categoryCode",
                    "expected": exp_cc,
                    "actual": act_cc,
                },
            )

        # taxBaseAmount (для простых правил — точное сравнение)
        exp_tba = exp.get("taxBaseAmount")
        act_tba = act.get("taxBaseAmount")
        if (
            exp_tba is not None
            and isinstance(exp_tba, (int, float))
            and (act_tba is None or abs(float(exp_tba) - float(act_tba)) > 0.01)
        ):
            diffs.append(
                {
                    "field": f"{prefix}.taxBaseAmount",
                    "expected": exp_tba,
                    "actual": act_tba,
                },
            )

        # foreignCurrencyAmount
        exp_fca = exp.get("foreignCurrencyAmount")
        act_fca = act.get("foreignCurrencyAmount")
        if (
            exp_fca is not None
            and isinstance(exp_fca, (int, float))
            and (act_fca is None or abs(float(exp_fca) - float(act_fca)) > 0.01)
        ):
            diffs.append(
                {
                    "field": f"{prefix}.foreignCurrencyAmount",
                    "expected": exp_fca,
                    "actual": act_fca,
                },
            )

    return diffs


def compare_results(expected: dict, actual: dict) -> list[dict]:
    """
    Полное сравнение ожидаемого и фактического CATEGORIZED_OPERATION.
    Возвращает список расхождений.
    """
    diffs = []
    exp_body = expected.get("body", expected)
    act_body = actual if "type" not in actual else actual.get("body", actual)

    # statusCode
    exp_status = exp_body.get("statusCode")
    act_status = act_body.get("statusCode")
    if exp_status and exp_status != act_status:
        diffs.append(
            {
                "field": "statusCode",
                "expected": exp_status,
                "actual": act_status,
            },
        )

    # categorySource
    exp_cs = exp_body.get("categorySource")
    act_cs = act_body.get("categorySource")
    if exp_cs and exp_cs != act_cs:
        diffs.append(
            {
                "field": "categorySource",
                "expected": exp_cs,
                "actual": act_cs,
            },
        )

    # amount
    exp_amount = exp_body.get("amount")
    act_amount = act_body.get("amount")
    if (
        exp_amount is not None
        and isinstance(exp_amount, (int, float))
        and (act_amount is None or abs(float(exp_amount) - float(act_amount)) > 0.01)
    ):
        diffs.append(
            {
                "field": "amount",
                "expected": exp_amount,
                "actual": act_amount,
            },
        )

    # markupItems
    exp_items = exp_body.get("markupItems", [])
    act_items = act_body.get("markupItems", [])
    diffs.extend(compare_markup_items(exp_items, act_items))

    return diffs


def print_separator():
    print("=" * 60)


def print_found_message(body: dict):
    """Выводит основные поля найденного сообщения."""
    print(f"  operationIdempotencyKey: {body.get('operationIdempotencyKey', 'N/A')}")
    print(f"  operationDocId: {body.get('operationDocId', 'N/A')}")
    print(f"  operationId: {body.get('operationId', 'N/A')}")
    print(f"  operationTraceId: {body.get('operationTraceId', 'N/A')}")
    print(f"  statusCode: {body.get('statusCode', 'N/A')}")
    print(f"  amount: {body.get('amount', 'N/A')}")

    markup = body.get("markupItems", [])
    if markup:
        print(f"  markupItems ({len(markup)}):")
        for i, item in enumerate(markup):
            tbc = item.get("taxBaseCode", "?")
            tba = item.get("taxBaseAmount", "?")
            cc = item.get("categoryCode", "null")
            fca = item.get("foreignCurrencyAmount", "null")
            print(f"    [{i}] taxBaseCode={tbc}, taxBaseAmount={tba}, categoryCode={cc}, foreignCurrency={fca}")


def parse_expected_keys(args) -> tuple[dict | None, str, str]:
    """Extract expected payload, operationIdempotencyKey, and operationDocId."""
    expected = None
    idempotency_key = args.idempotency_key
    doc_id = args.doc_id

    if args.expected_b64:
        try:
            expected = decode_expected(args.expected_b64)
        except Exception as e:
            print(f"Error decoding --expected-b64: {e}")
            return None, "", ""

        exp_body = expected.get("body", expected)
        if not idempotency_key:
            idempotency_key = exp_body.get("operationIdempotencyKey", "")
        if not doc_id:
            doc_id = exp_body.get("operationDocId", "")

    return expected, idempotency_key, doc_id


def get_expected_rule_info(expected: dict | None) -> tuple[bool, str]:
    """Extract expected payload, operationIdempotencyKey, and operationDocId."""
    if not expected:
        return False, ""
    if expected.get("type", "") == "NEGATIVE_TEST":
        return True, expected.get("body", {}).get("expectedRule", "")
    return False, "CATEGORIZED_OPERATION"


def print_search_header(rule_name: str, is_negative: bool, idempotency_key: str, doc_id: str) -> None:
    """Print categorizer check search header."""
    print_separator()
    print("  Categorizer result check")
    if rule_name:
        print(f"  Rule: {rule_name} | case: {'negative' if is_negative else 'positive'}")
    print_separator()
    print()
    print("  Search keys:")
    print(f"    operationIdempotencyKey: {idempotency_key}")
    print(f"    operationDocId: {doc_id}")
    print()


def find_with_retries(args, idempotency_key: str, doc_id: str) -> tuple[dict | None, list[dict]]:
    """Print categorizer check search header."""
    found = None
    messages = []
    for attempt in range(1, args.retry_count + 1):
        if attempt > 1:
            delay_sec = args.retry_delay_ms / 1000.0
            print(f"  Attempt {attempt}/{args.retry_count}: waiting {delay_sec:.1f}s...")
            time.sleep(delay_sec)

        print(f"  Reading last {args.max_results} messages from {args.topic}...")
        messages = get_kafka_messages(topic=args.topic, max_results=args.max_results)
        print(f"  Messages received: {len(messages)}")
        found = find_message_by_keys(messages, idempotency_key, doc_id)

        if found:
            print(f"  Message found on attempt {attempt}")
            print()
            break
        if attempt < args.retry_count:
            print("  Message not found, retrying...")
            print()

    if not found and messages:
        print(f"  Message was not found after {args.retry_count} attempts")
        print()
    return found, messages


def handle_negative_result(expected: dict, found: dict | None) -> int:
    """Validate that a negative categorizer case did not produce the expected rule."""
    if not found:
        print_separator()
        print("  PASS: no categorizer message was found for negative case")
        print_separator()
        return 0

    actual_rule = found.get("ruleName") or found.get("categorizationRuleName", "")
    expected_rule = expected.get("body", {}).get("expectedRule", "")

    if actual_rule and actual_rule != expected_rule:
        print_separator()
        print(f"  PASS: expected rule applied: {actual_rule}")
        print_separator()
        print()
        print_found_message(found)
        return 0
    if actual_rule == expected_rule:
        print_separator()
        print(f"  FAIL: rule {expected_rule} was applied but should not be")
        print_separator()
        print()
        print_found_message(found)
        return 1

    print_separator()
    print("  FOUND: message found with no expected rule match")
    print_separator()
    print()
    print_found_message(found)
    return 0


def print_not_found_advice(args) -> None:
    """Print advice for a missing categorizer result."""
    print_separator()
    print(f"  Message was not found after {args.retry_count} attempts")
    print_separator()
    print()
    print("  Search keys:")
    print(f"  - Increase --retry-count (current: {args.retry_count})")
    print(f"  - Increase --retry-delay-ms (current: {args.retry_delay_ms}ms)")
    print(f"  - Increase --max-results (current: {args.max_results})")
    print("  - Check that the producer sent the message")


def print_categorizer_diffs(diffs: list[dict]) -> None:
    """Print categorizer comparison differences."""
    print("  Differences:")
    print(f"  {'Field':<30} {'Expected':<20} {'Actual':<20}")
    print(f"  {'-' * 30} {'-' * 20} {'-' * 20}")
    for diff in diffs:
        print(f"  {diff['field']:<30} {diff['expected']!s:<20} {diff['actual']!s:<20}")


def handle_positive_result(expected: dict | None, found: dict | None, args) -> int:
    """Validate a positive categorizer result."""
    if not found:
        print_not_found_advice(args)
        return 2

    print("  Categorizer result check")
    print_found_message(found)
    print()

    if expected and expected.get("type") == "CATEGORIZED_OPERATION":
        diffs = compare_results(expected, found)
        if not diffs:
            print_separator()
            print("  PASS: message found, content matches expected payload")
            print_separator()
            return 0

        print_separator()
        print("  FAIL: message found, content does not match expected payload")
        print_separator()
        print()
        print_categorizer_diffs(diffs)
        return 1

    print_separator()
    print("  FOUND: message found (comparison was not performed)")
    print_separator()
    return 0


def main() -> int:
    args = parse_args()
    expected, idempotency_key, doc_id = parse_expected_keys(args)

    if args.expected_b64 and expected is None:
        return 1
    if not idempotency_key and not doc_id:
        print("Error: specify --expected-b64 or --idempotency-key + --doc-id")
        return 1

    is_negative, rule_name = get_expected_rule_info(expected)
    print_search_header(rule_name, is_negative, idempotency_key, doc_id)
    found, _messages = find_with_retries(args, idempotency_key, doc_id)

    if is_negative and expected:
        return handle_negative_result(expected, found)
    return handle_positive_result(expected, found, args)


if __name__ == "__main__":
    sys.exit(main())

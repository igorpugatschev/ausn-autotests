"""
Скрипт для проверки результата обработки отмены операций в Kafka.

Использование:
  # Проверка по expected (base64)
  python verify_operation_cancel_result.py --expected-b64 eyJ0eXBlIjoi...

  # Поиск по requestId
  python verify_operation_cancel_result.py --request-id <UUID>

Коды возврата:
  0 = PASS (сообщение найдено, совпадает с ожидаемым)
  1 = FAIL (сообщение найдено, есть расхождения)
  2 = NOT_FOUND (сообщение не найдено)
"""

import argparse
import base64
import json
import sys

from read_kafka_messages import find_message_by_id
from read_kafka_messages import get_kafka_messages


def parse_args():
    parser = argparse.ArgumentParser(
        description="Проверка результата отмены операций в Kafka",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры:
  # Проверка по base64-кодированному ожидаемому результату
  python verify_operation_cancel_result.py --expected-b64 eyJ0eXBlIjoi...

  # Поиск по requestId
  python verify_operation_cancel_result.py --request-id cancel-001
        """,
    )

    parser.add_argument(
        "--expected-b64",
        help="Ожидаемый результат в base64 (полный JSON OPERATION_CANCEL_ACCEPTANCE)",
    )
    parser.add_argument(
        "--request-id",
        help="ID запроса для поиска сообщения",
    )
    parser.add_argument(
        "--topic",
        default="ausn.operations-cancel-out",
        help="Kafka-топик для чтения (по умолчанию: ausn.operations-cancel-out)",
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=50,
        help="Макс. количество сообщений для чтения (по умолчанию: 50)",
    )

    return parser.parse_args()


def decode_expected(b64_string: str) -> dict:
    """Декодирует ожидаемый результат из base64."""
    decoded = base64.b64decode(b64_string).decode("utf-8")
    return json.loads(decoded)


def compare_operation_cancel_result(expected: dict, actual: dict) -> list[dict]:
    """
    Сравнение ожидаемого и фактического OPERATION_CANCEL_ACCEPTANCE.
    Возвращает список расхождений.

    Поля для сравнения:
    - id
    - inn
    - status
    - acceptedDocumentIds
    - rejectedDocumentIds
    """
    diffs = []

    # id
    exp_id = expected.get("id")
    act_id = actual.get("id")
    if exp_id is not None and exp_id != act_id:
        diffs.append(
            {
                "field": "id",
                "expected": exp_id,
                "actual": act_id,
            },
        )

    # inn
    exp_inn = expected.get("inn")
    act_inn = actual.get("inn")
    if exp_inn is not None and exp_inn != act_inn:
        diffs.append(
            {
                "field": "inn",
                "expected": exp_inn,
                "actual": act_inn,
            },
        )

    # status
    exp_status = expected.get("status")
    act_status = actual.get("status")
    if exp_status is not None and exp_status != act_status:
        diffs.append(
            {
                "field": "status",
                "expected": exp_status,
                "actual": act_status,
            },
        )

    # acceptedDocumentIds (сравнение списков)
    exp_accepted = expected.get("acceptedDocumentIds", [])
    act_accepted = actual.get("acceptedDocumentIds", [])
    if exp_accepted and set(exp_accepted) != set(act_accepted):
        diffs.append(
            {
                "field": "acceptedDocumentIds",
                "expected": sorted(exp_accepted),
                "actual": sorted(act_accepted),
            },
        )

    # rejectedDocumentIds (сравнение списков)
    exp_rejected = expected.get("rejectedDocumentIds", [])
    act_rejected = actual.get("rejectedDocumentIds", [])
    if exp_rejected and set(exp_rejected) != set(act_rejected):
        diffs.append(
            {
                "field": "rejectedDocumentIds",
                "expected": sorted(exp_rejected),
                "actual": sorted(act_rejected),
            },
        )

    return diffs


def print_separator():
    print("=" * 60)


def print_found_message(body: dict):
    """Выводит основные поля найденного сообщения OPERATION_CANCEL_ACCEPTANCE."""
    print(f"  id: {body.get('id', 'N/A')}")
    print(f"  inn: {body.get('inn', 'N/A')}")
    print(f"  status: {body.get('status', 'N/A')}")

    accepted = body.get("acceptedDocumentIds", [])
    rejected = body.get("rejectedDocumentIds", [])
    print(f"  acceptedDocumentIds: {accepted}")
    print(f"  rejectedDocumentIds: {rejected}")


def parse_expected_request_id(args) -> tuple[dict | None, str]:
    """Extract expected payload and requestId from CLI arguments."""
    expected = None
    request_id = args.request_id

    if args.expected_b64:
        try:
            expected = decode_expected(args.expected_b64)
        except Exception as e:
            print(f"Error decoding --expected-b64: {e}")
            return None, ""

        exp_body = expected.get("body", expected)
        if not request_id:
            request_id = exp_body.get("id", "")

    return expected, request_id


def print_search_header(title: str, request_id: str) -> None:
    """Print search header."""
    print_separator()
    print(f"  {title}")
    print_separator()
    print()
    print("  Search keys:")
    print(f"    requestId: {request_id}")
    print()


def read_messages(args):
    """Print search header."""
    print(f"  Reading last {args.max_results} messages from {args.topic}...")
    messages = get_kafka_messages(
        topic=args.topic,
        max_results=args.max_results,
        message_type="OPERATION_CANCEL_ACCEPTANCE",
    )
    print(f"  Messages received: {len(messages)}")
    print()
    return messages


def print_diffs(diffs: list[dict]) -> None:
    """Print search header."""
    print("  Search keys:")
    print(f"  {'Field':<35} {'Expected':<20} {'Actual':<20}")
    print(f"  {'-' * 35} {'-' * 20} {'-' * 20}")
    for diff in diffs:
        print(f"  {diff['field']:<35} {diff['expected']!s:<20} {diff['actual']!s:<20}")


def handle_expected_result(expected: dict, found: dict | None) -> int:
    """Print search header."""
    if not found:
        print_separator()
        print("  NOT_FOUND: message was not found, check is required")
        print_separator()
        print()
        print("  Search keys:")
        return 2

    print("  Search keys:")
    print_found_message(found)
    print()

    exp_body = expected.get("body", expected)
    diffs = compare_operation_cancel_result(exp_body, found)

    if not diffs:
        print_separator()
        print("  PASS: message found, content matches expected payload")
        print_separator()
        return 0

    print_separator()
    print("  FAIL: message found, content does not match expected payload")
    print_separator()
    print()
    print_diffs(diffs)
    return 1


def show_found_without_expected(found: dict | None) -> int:
    """Print search header."""
    if not found:
        print_separator()
        print("  NOT_FOUND: message was not found, check is required")
        print_separator()
        return 2

    print("  Search keys:")
    print_found_message(found)
    print()
    print_separator()
    print("  FOUND: message found (comparison was not performed)")
    print_separator()
    return 0


def main() -> int:
    args = parse_args()
    expected, request_id = parse_expected_request_id(args)

    if args.expected_b64 and expected is None:
        return 1
    if not request_id:
        print("  Tip: wait 5-10 seconds and run the check again.")
        return 1

    print_search_header("Operation cancel result check", request_id)
    messages = read_messages(args)
    found = find_message_by_id(messages, request_id, id_field="id")

    if expected and expected.get("type") == "OPERATION_CANCEL_ACCEPTANCE":
        return handle_expected_result(expected, found)
    return show_found_without_expected(found)


if __name__ == "__main__":
    sys.exit(main())

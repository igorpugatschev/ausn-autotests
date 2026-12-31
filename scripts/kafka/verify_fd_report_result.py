"""
Скрипт для проверки результата обработки запроса ККТ в Kafka.

Сценарий использования:
1. Postman Send-запрос отправляет FD_REQUEST в ausn.fd-report-in
2. Postman Read-запрос выводит в Console команду запуска этого скрипта
3. Пользователь копирует команду и запускает в терминале

Скрипт:
- Получает ожидаемый результат (base64 или ключи поиска)
- Читает последние N сообщений из ausn.fd-report-out
- Ищет сообщение по id (requestId)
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

from read_kafka_messages import find_message_by_id

# Импортируем функции из read_kafka_messages.py (в той же директории)
from read_kafka_messages import get_kafka_messages


def parse_args():
    parser = argparse.ArgumentParser(
        description="Проверка результата обработки ККТ в Kafka",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры:
  # Проверка по base64-кодированному ожидаемому результату (из Console Postman)
  python verify_fd_report_result.py --expected-b64 eyJ0eXBlIjoi...

  # Поиск по requestId (только поиск, без сравнения)
  python verify_fd_report_result.py --request-id 550e8400-e29b-41d4-a716-446655440000
        """,
    )

    parser.add_argument(
        "--expected-b64",
        help="Ожидаемый результат в base64 (полный JSON FD_REPORT)",
    )
    parser.add_argument(
        "--request-id",
        help="requestId для поиска сообщения",
    )
    parser.add_argument(
        "--topic",
        default="ausn.fd-report-out",
        help="Kafka-топик для чтения (по умолчанию: ausn.fd-report-out)",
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


def add_diff(diffs: list[dict], field: str, expected, actual, **extra) -> None:
    """Print search header."""
    diff = {"field": field, "expected": expected, "actual": actual}
    diff.update(extra)
    diffs.append(diff)


def compare_scalar_fields(
    prefix: str,
    expected: dict,
    actual: dict,
    fields: tuple[str, ...],
    diffs: list[dict],
) -> None:
    """Print search header."""
    for field in fields:
        exp_value = expected.get(field)
        act_value = actual.get(field)
        if exp_value is not None and exp_value != act_value:
            add_diff(diffs, f"{prefix}.{field}", exp_value, act_value)


def compare_fd_date(prefix: str, expected: dict, actual: dict, diffs: list[dict]) -> None:
    """Print search header."""
    exp_date = expected.get("date")
    act_date = actual.get("date")
    bug = "PKAUSN-1.0.22: fd date must be populated, empty value is invalid"
    if act_date is None:
        add_diff(diffs, f"{prefix}.date", "not null (ISO 8601)", "null", severity="CRITICAL", bug=bug)
    elif isinstance(act_date, str) and act_date.lower() == "null":
        add_diff(diffs, f"{prefix}.date", "not null (ISO 8601)", "'null' (string)", severity="CRITICAL", bug=bug)
    elif isinstance(act_date, str) and act_date.strip() == "":
        add_diff(diffs, f"{prefix}.date", "not null (ISO 8601)", "'' (empty string)", severity="CRITICAL", bug=bug)
    elif exp_date is not None and exp_date != act_date:
        add_diff(diffs, f"{prefix}.date", exp_date, act_date)


def compare_amount_field(prefix: str, expected: dict, actual: dict, field: str, diffs: list[dict]) -> None:
    """Compare numeric field with tolerance."""
    exp_value = expected.get(field)
    act_value = actual.get(field)
    if (
        exp_value is not None
        and isinstance(exp_value, (int, float))
        and (act_value is None or abs(float(exp_value) - float(act_value)) > 0.01)
    ):
        add_diff(diffs, f"{prefix}.{field}", exp_value, act_value)


def compare_fd_document(prefix: str, expected: dict, actual: dict, diffs: list[dict]) -> None:
    """Compare one FD_REPORT document."""
    compare_scalar_fields(prefix, expected, actual, ("fdNum", "fnNum", "kktRegId"), diffs)
    compare_fd_date(prefix, expected, actual, diffs)
    compare_amount_field(prefix, expected, actual, "sum", diffs)
    compare_amount_field(prefix, expected, actual, "taxBaseAmount", diffs)


def compare_document_list(expected: dict, actual: dict, diffs: list[dict]) -> None:
    """Compare documentList items."""
    exp_docs = expected.get("documentList", [])
    act_docs = actual.get("documentList", [])
    if exp_docs is None and act_docs is None:
        return
    if (exp_docs is None and act_docs == []) or (exp_docs == [] and act_docs is None):
        return
    if (exp_docs is None or act_docs is None) and exp_docs != act_docs:
        add_diff(diffs, "documentList", "null" if exp_docs is None else "[]", "null" if act_docs is None else "[]")
        return
    if len(exp_docs) != len(act_docs):
        add_diff(diffs, "documentList.length", len(exp_docs), len(act_docs))
        return
    for index, (exp_doc, act_doc) in enumerate(zip(exp_docs, act_docs, strict=True)):
        compare_fd_document(f"documentList[{index}]", exp_doc, act_doc, diffs)


def compare_fd_report(expected: dict, actual: dict) -> list[dict]:
    """Print search header."""
    diffs = []
    exp_count = expected.get("documentsCount")
    act_count = actual.get("documentsCount")
    if exp_count is not None and exp_count != act_count:
        add_diff(diffs, "documentsCount", exp_count, act_count)
    compare_document_list(expected, actual, diffs)
    exp_refusal = expected.get("refusalToAccept")
    act_refusal = actual.get("refusalToAccept")
    if exp_refusal is not None and exp_refusal != act_refusal:
        add_diff(diffs, "refusalToAccept", exp_refusal, act_refusal)
    return diffs


def print_separator():
    print("=" * 60)


def print_found_message(body: dict):
    """Выводит основные поля найденного сообщения FD_REPORT."""
    print(f"  id: {body.get('id', 'N/A')}")
    print(f"  documentsCount: {body.get('documentsCount', 'N/A')}")

    document_list = body.get("documentList", [])
    if document_list:
        print(f"  documentList ({len(document_list)}):")
        for i, doc in enumerate(document_list):
            fd_num = doc.get("fdNum", "?")
            fn_num = doc.get("fnNum", "?")
            kkt = doc.get("kktRegId", "?")
            date = doc.get("date", "?")
            sum_val = doc.get("sum", "?")
            tba = doc.get("taxBaseAmount", "?")

            # Проверка даты и вывод предупреждения (Bug 1.0.22)
            date_warning = ""
            if date is None:
                date_warning = " ⚠️ DATE=NULL (Bug 1.0.22)"
            elif isinstance(date, str) and date.lower() == "null":
                date_warning = " ⚠️ DATE='null' string (Bug 1.0.22)"
            elif isinstance(date, str) and date.strip() == "":
                date_warning = " ⚠️ DATE='' empty (Bug 1.0.22)"

            print(
                f"    [{i}] FD#{fd_num}, FN#{fn_num}, KKT#{kkt}, date={date}, sum={sum_val}, taxBase={tba}{date_warning}",
            )
    else:
        print("  documentList: []")

    refusal = body.get("refusalToAccept")
    if refusal:
        print(f"  refusalToAccept: {refusal}")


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


def print_search_header(request_id: str) -> None:
    """Print search header."""
    print_separator()
    print("  Search keys:")
    print_separator()
    print()
    print("  Search keys:")
    print(f"    requestId: {request_id}")
    print()


def read_fd_messages(args):
    """Print search header."""
    print(f"  Reading last {args.max_results} messages from {args.topic}...")
    messages = get_kafka_messages(topic=args.topic, max_results=args.max_results, message_type="FD_REPORT")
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
        print("  ausn-core may not have processed the request yet.")
        return 2

    print("  Search keys:")
    print_found_message(found)
    print()
    diffs = compare_fd_report(expected.get("body", expected), found)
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

    print_search_header(request_id)
    found = find_message_by_id(read_fd_messages(args), request_id, id_field="id")
    if expected and expected.get("type") == "FD_REPORT":
        return handle_expected_result(expected, found)
    return show_found_without_expected(found)


if __name__ == "__main__":
    sys.exit(main())

"""
Python-скрипт для чтения сообщений из Kafka через Redpanda Console API
Используется для Kafka/ККТ проверок и manual-regression коллекций.
"""

import argparse
import base64
import json
import os
import re
import struct

import httpx
from dotenv import load_dotenv


# Загрузка переменных окружения
load_dotenv()

REDPANDA_CONSOLE_URL = os.getenv("REDPANDA_CONSOLE_URL", "http://127.0.0.1:8090")
LIST_MESSAGES_ENDPOINT = f"{REDPANDA_CONSOLE_URL}/redpanda.api.console.v1alpha1.ConsoleService/ListMessages"
VERIFY_SSL = os.getenv("AUSN_VERIFY_SSL", "").lower() not in {"0", "false", "no"}

TOPIC_MAP = {
    "OPERATION": "operation-categorizer.operation-out",
    "FD_REPORT": "ausn.fd-report-out",
    "PIT_REPORT_RESULT": "ausn.pit-report-out",
    "CHANGE_TAX_REGIME_STATUS": "ausn.change-tax-regime-out",
    "TAXPAYERS_ON_DBO_ACCEPTANCE": "ausn.taxpayers-out",
    "UNREGISTRATION_STATUS": "ausn.unregistration-out",
    "UNBIND_PARTNER_RESULT": "ausn.unbind-partner-out",
    "OPERATION_CANCEL_ACCEPTANCE": "ausn.operations-cancel-out",
    "NOTIFICATIONS_STATUS_RESPONSE": "ausn.notifications-status-out",
}


def get_kafka_messages(
    topic="operation-categorizer.operation-out",
    max_results=500,
    message_type: str | None = None,
    start_offset: str = "-1",
    page_token: str | None = None,
):
    """
    Получение сообщений из Kafka топика через Redpanda Console API

    Args:
        topic: Имя топика
        max_results: Максимальное количество сообщений (1-500)
        message_type: Фильтр по типу сообщения ("OPERATION", "FD_REPORT" или None для всех)
        start_offset: Начальный офсет ("-1" для последних сообщений)
        page_token: Токен пагинации для следующей страницы

    Returns:
        Список декодированных сообщений
    """
    # Формируем payload
    payload = {
        "topic": topic,
        "startOffset": start_offset,
        "startTimestamp": "-1",
        "partitionId": -1,
        "maxResults": min(max_results, 500),  # Ограничение Redpanda
        "includeOriginalRawPayload": True,
        "keyDeserializer": "PAYLOAD_ENCODING_UNSPECIFIED",
        "valueDeserializer": "PAYLOAD_ENCODING_UNSPECIFIED",
    }

    # Добавляем page_token если есть (для пагинации)
    if page_token:
        payload["pageToken"] = page_token

    # Сериализуем JSON
    json_data = json.dumps(payload).encode("utf-8")

    # Connect Protocol: 1 byte flags (0) + 4 bytes length (big-endian) + JSON
    prefix = struct.pack(">B I", 0x00, len(json_data))
    full_payload = prefix + json_data

    # Заголовки
    headers = {
        "Content-Type": "application/connect+json",
        "connect-protocol-version": "1",
        "connect-timeout-ms": "1800000",
    }

    # Отправка запроса
    response = httpx.post(
        LIST_MESSAGES_ENDPOINT,
        headers=headers,
        content=full_payload,  # Бинарные данные
        timeout=30.0,
        verify=VERIFY_SSL,
    )

    if response.status_code != 200:
        print(f"❌ Ошибка: Status {response.status_code}")
        print(f"   Response: {response.text}")
        return []

    # Парсинг ответа (Connect Protocol streaming)
    response_data = response.content

    if len(response_data) < 5:
        print("❌ Пустой ответ")
        return []

    # Пропускаем 5-байтный префикс ответа
    response_text = response_data[5:].decode("utf-8", errors="replace")

    # Поиск originalPayload в ответе
    payloads = re.findall(r'"originalPayload"\s*:\s*"([^"]+)"', response_text)

    messages = []
    for payload_b64 in payloads:
        try:
            decoded = base64.b64decode(payload_b64).decode("utf-8")
            message = json.loads(decoded)

            # Обработка вложенной структуры: {"type": "X", "body": {"type": "X", "body": {...}}}
            # Извлекаем фактический body из вложенной структуры
            if "body" in message and isinstance(message.get("body"), dict):
                inner = message["body"]
                if "body" in inner and isinstance(inner.get("body"), dict):
                    # Это вложенная структура - извлекаем внутренний body
                    actual_body = inner["body"]
                    # Сохраняем тип из верхнего уровня
                    message = {"type": message.get("type", inner.get("type")), "body": actual_body}

            messages.append(message)
        except Exception as e:
            print(f"⚠️ Ошибка декодирования: {e}")

    # Фильтрация по типу сообщения
    if message_type:
        messages = [m for m in messages if m.get("type") == message_type]

    return messages


def get_all_kafka_messages_paginated(
    topic="operation-categorizer.operation-out",
    message_type: str | None = None,
    max_pages: int = 10,
) -> list:
    """
    Получение всех сообщений из Kafka топика с пагинацией.

    Redpanda Console API позволяет получать максимум 500 сообщений за запрос.
    Эта функция автоматически запрашивает следующие страницы.

    Args:
        topic: Имя топика
        message_type: Фильтр по типу сообщения
        max_pages: Максимальное количество страниц для получения

    Returns:
        Список всех декодированных сообщений
    """
    all_messages = []
    page_token = None

    for page in range(max_pages):
        print(f"  [PAGE {page + 1}/{max_pages}] Запрос сообщений...")

        messages = get_kafka_messages(
            topic=topic,
            max_results=500,
            message_type=message_type,
            page_token=page_token,
        )

        if not messages:
            print(f"  [PAGE {page + 1}] Сообщений нет, завершаем пагинацию")
            break

        all_messages.extend(messages)
        print(f"  [PAGE {page + 1}] Получено: {len(messages)} (всего: {len(all_messages)})")

        # Если получили меньше 500 сообщений, значит это последняя страница
        if len(messages) < 500:
            print(f"  [PAGE {page + 1}] Последняя страница")
            break

        # Action: add page token or startOffset extraction before enabling multi-page reads.
        # Сейчас Redpanda Console API не возвращает page_token в явном виде
        # Для продолжения пагинации нужно использовать startOffset
        # Для простоты, останавливаемся после первой страницы
        print(f"  [PAGE {page + 1}] Пагинация требует доработки (startOffset)")
        break

    return all_messages


def find_message_by_id(messages, expected_id, id_field: str = "id"):
    """
    Поиск сообщения по указанному полю ID.

    Args:
        messages: Список сообщений
        expected_id: Ожидаемый ID
        id_field: Имя поля для поиска ("id" для ККТ, "operationId" для категоризатора)

    Returns:
        Найденное сообщение (body) или None
    """
    for msg in messages:
        body = msg.get("body", msg)

        # Прямой поиск по указанному полю
        if body.get(id_field) == expected_id:
            return body

        # Для совместимости: поиск по operationId/operationTraceId для категоризатора
        if id_field == "operationId":
            op_id = body.get("operationId", "")
            trace_id = body.get("operationTraceId", "")
            if expected_id in (op_id, trace_id):
                return body
        elif id_field == "id":
            # Для ККТ: также проверяем вложенные поля
            msg_id = body.get("id", "")
            if msg_id == expected_id:
                return body

    return None


def main():
    """Точка входа"""
    parser = argparse.ArgumentParser(description="Чтение сообщений из Kafka")
    parser.add_argument(
        "message_type",
        nargs="?",
        default="OPERATION",
        help="Тип сообщения (OPERATION, FD_REPORT, PIT_REPORT_RESULT, etc.)",
    )
    parser.add_argument("--topic", help="Kafka-топик (по умолчанию определяется по типу)")
    parser.add_argument("--max-results", type=int, default=100, help="Макс. количество сообщений (по умолчанию: 100)")
    parser.add_argument("--filter-by-id", help="Фильтр по ID сообщения")

    args = parser.parse_args()

    print("=" * 80)
    print("ЧТЕНИЕ СООБЩЕНИЙ ИЗ KAFKA ЧЕРЕЗ REDPANDA CONSOLE API")
    print("=" * 80)

    topic = args.topic or TOPIC_MAP.get(args.message_type, "unknown-topic")

    # Получение сообщений
    print(f"\n[READ] Запрос сообщений из {topic}...")
    messages = get_kafka_messages(topic=topic, max_results=args.max_results, message_type=args.message_type)

    print(f"[INFO] Найдено сообщений: {len(messages)}")

    if messages:
        # Показываем последние 5 сообщений
        print("\n[INFO] Последние 5 сообщений:")
        for i, msg in enumerate(messages[-5:]):
            body = msg.get("body", msg)
            print(f"\n  {len(messages) - 4 + i}.", format_message_body(body, args.message_type))

    # Пример поиска по ID
    print("\n" + "=" * 80)
    print("ПРИМЕР: Поиск сообщения по ID")
    print("=" * 80)

    # Определение поля ID и тестового значения
    id_field, test_id = get_id_field_and_test_value(args.message_type)

    # Если указан фильтр по ID, используем его
    if args.filter_by_id:
        test_id = args.filter_by_id

    found = find_message_by_id(messages, test_id, id_field=id_field)

    if found:
        print(f"\n[OK] Найдено сообщение с ID={test_id}")
        print(format_message_body(found, args.message_type, indent=3))
    else:
        print(f"\n[WARN] Сообщение с ID={test_id} не найдено")
        print("   Попробуйте поискать по ID из последних сообщений выше")


def format_fd_report_body(body: dict) -> list[str]:
    """Форматирует FD_REPORT."""
    lines = [
        f"id: {body.get('id', 'N/A')}",
        f"documentsCount: {body.get('documentsCount', 'N/A')}",
    ]
    doc_list = body.get("documentList", [])
    lines.append(f"documentList: {len(doc_list)} документов")
    lines.extend(
        f"  - FD#{doc.get('fdNum')}, sum={doc.get('sum')}, taxBase={doc.get('taxBaseAmount')}" for doc in doc_list
    )
    refusal = body.get("refusalToAccept")
    if refusal:
        lines.append(f"refusalToAccept: {refusal}")
    return lines


def format_operation_body(body: dict) -> list[str]:
    """Форматирует OPERATION."""
    lines = [
        f"operationId: {body.get('operationId', 'N/A')}",
        f"operationTraceId: {body.get('operationTraceId', 'N/A')}",
        f"statusCode: {body.get('statusCode', 'N/A')}",
        f"amount: {body.get('amount', 'N/A')}",
    ]

    rules = body.get("categorizationRules", [])
    if rules:
        lines.append(f"rules: {len(rules)}")
        lines.extend(
            f"  - {rule.get('ruleName', 'N/A')} (taxBaseCode: {rule.get('taxBaseCode', 'N/A')})" for rule in rules
        )

    markup = body.get("markupItems", [])
    if markup:
        lines.append(f"markupItems: {len(markup)}")
        lines.extend(
            f"  - taxBaseCode: {item.get('taxBaseCode', 'N/A')}, amount: {item.get('taxBaseAmount', 'N/A')}"
            for item in markup
        )

    return lines


def format_simple_message_body(body: dict, fields: tuple[str, ...]) -> list[str]:
    """Форматирует сообщение как список простых полей."""
    return [f"{field}: {body.get(field, 'N/A')}" for field in fields]


def format_taxpayers_on_dbo_acceptance_body(body: dict) -> list[str]:
    """Форматирует TAXPAYERS_ON_DBO_ACCEPTANCE."""
    taxpayers = body.get("taxpayers", [])
    return [
        f"date: {body.get('date', 'N/A')}",
        f"status: {body.get('status', 'N/A')}",
        f"taxpayers: {len(taxpayers)} записей",
    ]


def format_operation_cancel_acceptance_body(body: dict) -> list[str]:
    """Форматирует OPERATION_CANCEL_ACCEPTANCE."""
    accepted = body.get("acceptedDocumentIds", [])
    rejected = body.get("rejectedDocumentIds", [])
    return [
        f"id: {body.get('id', 'N/A')}",
        f"inn: {body.get('inn', 'N/A')}",
        f"status: {body.get('status', 'N/A')}",
        f"acceptedDocumentIds: {accepted}",
        f"rejectedDocumentIds: {rejected}",
    ]


def format_notifications_status_response_body(body: dict) -> list[str]:
    """Форматирует NOTIFICATIONS_STATUS_RESPONSE."""
    notifications = body.get("notifications", [])
    return [
        f"id: {body.get('id', 'N/A')}",
        f"status: {body.get('status', 'N/A')}",
        f"notifications: {len(notifications)}",
    ]


def get_message_body_lines(body: dict, message_type: str) -> list[str]:
    """Возвращает строки тела сообщения в зависимости от типа."""
    simple_fields_by_type = {
        "PIT_REPORT_RESULT": ("id", "inn", "status", "statusChangedDate"),
        "CHANGE_TAX_REGIME_STATUS": ("id", "status"),
        "UNREGISTRATION_STATUS": ("id", "inn", "status", "unregisteredDate"),
        "UNBIND_PARTNER_RESULT": ("id", "inn", "status", "unboundDate"),
    }
    if message_type == "FD_REPORT":
        return format_fd_report_body(body)
    if message_type == "TAXPAYERS_ON_DBO_ACCEPTANCE":
        return format_taxpayers_on_dbo_acceptance_body(body)
    if message_type == "OPERATION_CANCEL_ACCEPTANCE":
        return format_operation_cancel_acceptance_body(body)
    if message_type == "NOTIFICATIONS_STATUS_RESPONSE":
        return format_notifications_status_response_body(body)
    if message_type in simple_fields_by_type:
        return format_simple_message_body(body, simple_fields_by_type[message_type])
    return format_operation_body(body)


def format_message_body(body: dict, message_type: str, indent: int = 0) -> str:
    """Форматированный вывод тела сообщения в зависимости от типа."""
    indent_str = " " * indent
    lines = get_message_body_lines(body, message_type)
    return ("\n" + indent_str).join(lines)


def get_id_field_and_test_value(message_type: str) -> tuple[str, str]:
    """Возвращает имя поля ID и тестовое значение для поиска."""
    id_map = {
        "FD_REPORT": ("id", "550e8400-e29b-41d4-a716-446655440000"),
        "PIT_REPORT_RESULT": ("id", "unique-report-id-789"),
        "CHANGE_TAX_REGIME_STATUS": ("id", "59b3c20d-0e93-4eb1-a76a-8e2500b44232"),
        "TAXPAYERS_ON_DBO_ACCEPTANCE": ("date", "2025-04-28"),
        "UNREGISTRATION_STATUS": ("id", "unreg-001"),
        "UNBIND_PARTNER_RESULT": ("id", "550e8400-e29b-41d4-a716-446655440000"),
        "OPERATION_CANCEL_ACCEPTANCE": ("id", "cancel-001"),
        "NOTIFICATIONS_STATUS_RESPONSE": ("id", "notif-001"),
        "OPERATION": ("operationId", "I94071"),
    }
    return id_map.get(message_type, ("id", "test-id"))


if __name__ == "__main__":
    main()

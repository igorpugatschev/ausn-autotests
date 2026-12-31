"""
Отправка сообщений в Kafka через Redpanda Console API.

Используется для тестирования Operation Categorizer и ККТ Детализации.
"""

import argparse
import base64
import json
import logging
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv


# Настройка кодировки для Windows console
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

# Загрузка переменных окружения
load_dotenv()

REDPANDA_CONSOLE_URL = os.getenv("REDPANDA_CONSOLE_URL", "http://127.0.0.1:8090")
SEND_MESSAGE_ENDPOINT = f"{REDPANDA_CONSOLE_URL}/redpanda.api.console.v1alpha1.ConsoleService/PublishMessage"
VERIFY_SSL = os.getenv("AUSN_VERIFY_SSL", "").lower() not in {"0", "false", "no"}

SUPPORTED_TYPES = {
    "OPERATION",
    "FD_REQUEST",
    "PIT_REPORT",
    "PIT_REPORT_RESULT",
    "CHANGE_TAX_REGIME_REQUEST",
    "CHANGE_TAX_REGIME_STATUS",
    "TAXPAYERS_ON_DBO",
    "TAXPAYERS_ON_DBO_ACCEPTANCE",
    "UNREGISTRATION",
    "UNREGISTRATION_STATUS",
    "UNBIND_PARTNER_REQUEST",
    "UNBIND_PARTNER_RESULT",
    "OPERATION_TO_CANCEL",
    "OPERATION_CANCEL_ACCEPTANCE",
    "NOTIFICATION_MESSAGE",
    "NOTIFICATIONS_STATUS_RESPONSE",
}

TOPIC_MAP = {
    "OPERATION": "operation-categorizer.operation-in",
    "FD_REQUEST": "ausn.fd-report-in",
    "PIT_REPORT": "ausn.pit-report-in",
    "CHANGE_TAX_REGIME_REQUEST": "ausn.change-tax-regime-in",
    "TAXPAYERS_ON_DBO": "ausn.taxpayers-in",
    "UNREGISTRATION": "ausn.unregistration-in",
    "UNBIND_PARTNER_REQUEST": "ausn.unbind-partner-in",
    "OPERATION_TO_CANCEL": "ausn.operations-cancel-in",
    "NOTIFICATION_MESSAGE": "ausn.notifications-in",
}


def send_kafka_message(
    topic: str,
    message_data: dict,
    message_type: str = "OPERATION",
    key: str | None = None,
) -> dict:
    """
    Отправка сообщения в Kafka через Redpanda Console API.

    Args:
        topic: Имя Kafka-топика
        message_data: Данные сообщения (dict, будет сериализован в JSON)
        message_type: Тип сообщения (см. SUPPORTED_TYPES)
        key: Опциональный ключ сообщения

    Returns:
        dict с результатом: {offset, partition, timestamp}

    Raises:
        httpx.HTTPError: При ошибке отправки
    """
    if message_type not in SUPPORTED_TYPES:
        raise ValueError(f"Неподдерживаемый тип сообщения: {message_type}. Доступные: {SUPPORTED_TYPES}")

    # Формирование сообщения
    full_message = {
        "type": message_type,
        "body": message_data,
    }

    # Сериализуем сообщение в JSON и кодируем в base64
    message_json = json.dumps(full_message, ensure_ascii=False)
    message_b64 = base64.b64encode(message_json.encode("utf-8")).decode("utf-8")

    # Формируем payload в формате Postman
    payload = {
        "topic": topic,
        "partitionId": -1,
        "compression": "COMPRESSION_TYPE_UNCOMPRESSED",
        "key": {
            "encoding": "PAYLOAD_ENCODING_TEXT",
        },
        "value": {
            "encoding": "PAYLOAD_ENCODING_JSON",
            "data": message_b64,
        },
    }

    # Сериализуем JSON
    json_data = json.dumps(payload).encode("utf-8")

    # Заголовки (как в Postman)
    headers = {
        "Content-Type": "application/json",
        "connect-protocol-version": "1",
        "Origin": REDPANDA_CONSOLE_URL,
    }

    # Отправка запроса (без Connect Protocol префикса)
    response = httpx.post(
        SEND_MESSAGE_ENDPOINT,
        headers=headers,
        content=json_data,
        timeout=30.0,
        verify=VERIFY_SSL,
    )

    if response.status_code != 200:
        raise httpx.HTTPError(
            f"Ошибка отправки: Status {response.status_code}, Response: {response.text}",
        )

    # Парсинг ответа
    response_text = response.text

    # Извлекаем результат из ответа
    try:
        # Ищем offset в ответе
        offset_match = json.loads(response_text)
        return {
            "offset": offset_match.get("offset"),
            "partition": offset_match.get("partition"),
            "timestamp": offset_match.get("timestamp"),
        }
    except json.JSONDecodeError:
        # Если не удалось распарсить JSON, пробуем пропустить префикс
        try:
            if len(response.content) >= 5:
                response_text = response.content[5:].decode("utf-8", errors="replace")
                offset_match = json.loads(response_text)
                return {
                    "offset": offset_match.get("offset"),
                    "partition": offset_match.get("partition"),
                    "timestamp": offset_match.get("timestamp"),
                }
        except Exception:
            logging.exception("Не удалось распарсить ответ Redpanda Console с Connect-префиксом")
        # Возвращаем базовый результат
        return {"offset": None, "partition": None, "timestamp": None}


def main():
    """Точка входа для тестирования."""
    parser = argparse.ArgumentParser(description="Отправка сообщений в Kafka")
    parser.add_argument(
        "message_type",
        nargs="?",
        default="OPERATION",
        help="Тип сообщения (OPERATION, FD_REQUEST, PIT_REPORT, etc.)",
    )
    parser.add_argument("--topic", help="Kafka-топик (по умолчанию определяется по типу)")
    parser.add_argument("--message-b64", help="Сообщение в base64 (для программного вызова)")
    parser.add_argument("--file", help="JSON-файл с сообщением")

    args = parser.parse_args()

    print("=" * 80)
    print("ОТПРАВКА СООБЩЕНИЯ В KAFKA ЧЕРЕЗ REDPANDA CONSOLE API")
    print("=" * 80)

    topic = args.topic or TOPIC_MAP.get(args.message_type, "unknown-topic")

    # Загрузка сообщения
    if args.message_b64:
        # Сообщение передано в base64
        message_json = base64.b64decode(args.message_b64).decode("utf-8")
        test_message = json.loads(message_json)
    elif args.file:
        # Сообщение из файла
        with Path(args.file).open(encoding="utf-8") as f:
            test_message = json.load(f)
    else:
        # Тестовое сообщение по умолчанию
        test_message = get_test_message(args.message_type)

    print(f"\n[SEND] Отправка сообщения ({args.message_type}) в {topic}...")
    print(f"   Сообщение: {json.dumps(test_message, ensure_ascii=False, indent=2)}")

    try:
        result = send_kafka_message(
            topic=topic,
            message_data=test_message,
            message_type=args.message_type,
        )
        print("\n[OK] Сообщение успешно отправлено!")
        print(f"   Offset: {result.get('offset')}")
        print(f"   Partition: {result.get('partition')}")
        print(f"   Timestamp: {result.get('timestamp')}")
    except Exception as e:
        print(f"\n[ERROR] Ошибка отправки: {e}")
        sys.exit(1)


def get_test_message(message_type: str) -> dict:
    """Возвращает тестовое сообщение по типу (в формате Postman)."""
    test_messages = {
        "OPERATION": {
            "id": "op-9000000000000",
            "traceId": "trace-12345",
            "inn": "900000000031",
            "amount": 50000.0,
            "cashFlowDirection": "OUTGOING",
            "drawDate": "2026-01-23",
            "chargeDate": "2026-01-23",  # Добавлено для совместимости
            "accountNumber": "40802810000870003498",
            "docNo": "71001",
            "currencyCode": "RUB",
            "operationType": "17",
            "paymentPurpose": "Перевод между своими счетами",
            "categorySource": "ACCOUNTING",
            "payer": {
                "name": "ИП Тестовый Пользователь 05",
                "inn": "900000000031",
                "kpp": None,  # Добавлено
                "account": "40802810000870003498",
                "bic": "044525787",
                "bankName": 'ПАО "БАНК УРАЛСИБ"',
                "corAccount": "30101810100000000787",  # Добавлено
            },
            "recipient": {
                "name": "ИП Тестовый Пользователь 05",
                "inn": "900000000031",
                "kpp": None,  # Добавлено
                "account": "40802810000870003499",
                "bic": "044525787",
                "bankName": 'ПАО "БАНК УРАЛСИБ"',
                "corAccount": "30101810100000000787",  # Добавлено
            },
        },
        "FD_REQUEST": {
            "id": "550e8400-e29b-41d4-a716-446655440000",
            "inn": "900000000031",
            "dateFrom": "2025-01-01",
            "dateTo": "2025-01-31",
            "kktRegId": "0001234567891234",
            "operationTaxbaseCode": None,
        },
        "PIT_REPORT": {
            "id": "pit-report-001",
            "lastModifiedDate": "2025-03-30T10:00:00Z",
            "bankOperationId": "bank-op-001",
            "paymentDate": "2025-04-01",
            "inn": "900000000031",
            "amount": 15000,
            "employees": [],
        },
        "CHANGE_TAX_REGIME_REQUEST": {
            "id": "59b3c20d-0e93-4eb1-a76a-8e2500b44232",
            "inn": "900000000031",
            "updateRequestDate": "2025-04-08T08:31:00+03:00",
            "taxObject": "INCOME_MINUS_EXPENSES",
            "dateUpdateType": "NEXT_YEAR",
        },
        "TAXPAYERS_ON_DBO": {
            "date": "2025-04-28",
            "taxpayers": ["9000000002", "0987654321"],
        },
        "UNREGISTRATION": {
            "inn": "900000000031",
            "id": "unreg-001",
            "ulInformation": {
                "organizationName": "TEST_ORG",
                "kpp": "TEST_KPP",
            },
            "reason": "OWN_FREE_WILL",
            "usnRegister": 1,
            "eshnRegister": 1,
            "eshnRequisites": {"dateEshn": 1},
        },
        "UNBIND_PARTNER_REQUEST": {
            "inn": "9876543210",
            "id": "550e8400-e29b-41d4-a716-446655440000",
        },
        "OPERATION_TO_CANCEL": {
            "inn": "900000000031",
            "documentIds": ["docId1", "docId2", "docId3"],
        },
    }

    return test_messages.get(message_type, {"test": "data"})


if __name__ == "__main__":
    main()

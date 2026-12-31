#!/usr/bin/env python3
"""
Проверка результатов категоризации операций через БД ausn-core.

Скрипт подключается к базе данных ausn-core и проверяет:
1. Статус операции (INIT/PROCESSING/FINISHED/ERROR)
2. Применённое правило категоризации (ruleName)
3. Разметку операции (markupItems)

Использование:
    python scripts/kafka/check_categorizer_result.py \
        --operation-id ACQUIRING_INCOMING_4_4_1-P1-1774849189521 \
        --expected-rule ACQUIRING_INCOMING_4_4_1_FNS

Или через переменные окружения:
    export CATEGORIZER_DB_HOST=127.0.0.1
    export CATEGORIZER_DB_PORT=5432
    export CATEGORIZER_DB_NAME=ausn-core
    export CATEGORIZER_DB_USER=ausn
    export CATEGORIZER_DB_PASSWORD=password
    python scripts/kafka/check_categorizer_result.py --operation-id <id> --expected-rule <rule>
"""

import argparse
import json
import os
import sys

from dotenv import load_dotenv


try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
except ImportError:
    print("❌ Модуль psycopg2 не установлен. Установите: pip install psycopg2-binary")
    sys.exit(1)


# Конфигурация подключения из переменных окружения
load_dotenv()


DB_CONFIG = {
    "host": os.getenv("CATEGORIZER_DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("CATEGORIZER_DB_PORT", "5432")),
    "dbname": os.getenv("CATEGORIZER_DB_NAME", "ausn-core"),
    "user": os.getenv("CATEGORIZER_DB_USER", "ausn"),
    "password": "",
}


def resolve_db_password(cli_password: str | None = None) -> str:
    """Resolve DB password from CLI or environment."""
    password = cli_password or os.getenv("CATEGORIZER_DB_PASSWORD")
    if not password:
        raise SystemExit("Database password is required. Use --db-password or CATEGORIZER_DB_PASSWORD.")
    return password


def connect():
    """Connect to database."""
    if not DB_CONFIG["password"]:
        raise SystemExit("Database password is required. Use --db-password or CATEGORIZER_DB_PASSWORD.")
    return psycopg2.connect(**DB_CONFIG)


def connect_to_db():
    """Подключение к базе данных ausn-core."""
    try:
        conn = connect()
    except Exception as e:
        print(f"❌ Ошибка подключения к БД: {e}")
        return None
    else:
        return conn


def get_operation_by_id(conn, operation_id: str) -> dict | None:
    """Получение операции по ID из таблицы operations."""
    query = """
        SELECT
            id,
            inn,
            data,
            status,
            refusal_to_accept,
            created_at,
            updated_at,
            is_actual
        FROM operations
        WHERE id = %s
        ORDER BY created_at DESC
        LIMIT 1
    """

    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(query, (operation_id,))
        return cur.fetchone()


def parse_operation_data(data: dict) -> dict:
    """Разбор поля data операции."""
    return {
        "ruleName": data.get("ruleName", "UNKNOWN"),
        "amount": data.get("amount"),
        "chargeDate": data.get("chargeDate"),
        "currencyCode": data.get("currencyCode"),
        "paymentPurpose": data.get("paymentPurpose"),
        "specifics": data.get("specifics", []),
        "operationTaxBaseCode": data.get("specifics", [{}])[0].get("operationTaxBaseCode")
        if data.get("specifics")
        else None,
        "operationCategory": data.get("specifics", [{}])[0].get("operationCategory") if data.get("specifics") else None,
    }


def print_not_found(operation_id: str) -> None:
    print(f"❌ Операция не найдена: {operation_id}")
    print("\n💡 Возможные причины:")
    print("   - Операция ещё не отправлена в Kafka")
    print("   - Операция отправлена в другой БД (ausn-front)")
    print("   - Неверный operationId")


def print_operation_summary(operation_id: str, operation: dict, parsed: dict, status: str) -> None:
    status_emoji = {
        "INIT": "вЏі",
        "PROCESSING": "рџ”„",
        "FINISHED": "вњ…",
        "ERROR": "вќЊ",
    }.get(status, "вќ“")

    print("=" * 70)
    print("📋 РЕЗУЛЬТАТЫ ПРОВЕРКИ ОПЕРАЦИИ")
    print("=" * 70)
    print(f"\nID операции: {operation_id}")
    print(f"ИНН: {operation['inn']}")
    print(f"Статус: {status_emoji} {status}")
    print(f"Создана: {operation['created_at']}")
    print(f"Обновлена: {operation['updated_at']}")
    print(f"Актуальна: {operation['is_actual']}")

    print("\n" + "-" * 70)
    print("📝 ДАННЫЕ ОПЕРАЦИИ")
    print("-" * 70)
    print(f"Правило категоризации: {parsed['ruleName']}")
    print(f"Сумма: {parsed['amount']} {parsed['currencyCode']}")
    print(f"Дата операции: {parsed['chargeDate']}")
    print(f"Назначение платежа: {parsed['paymentPurpose'][:80]}...")

    if parsed["operationTaxBaseCode"]:
        print(f"Код налоговой базы: {parsed['operationTaxBaseCode']}")
    if parsed["operationCategory"]:
        print(f"Категория операции: {parsed['operationCategory']}")


def check_expected_rule(parsed: dict, expected_rule: str) -> int:
    print("\n" + "-" * 70)
    print("✅ ПРОВЕРКА ПРАВИЛА")
    print("-" * 70)
    print(f"Ожидалось: {expected_rule}")
    print(f"Получено: {parsed['ruleName']}")

    if parsed["ruleName"] == expected_rule:
        print("\n✅ PASS: Правило применено верно")
        return 0
    print("\n❌ FAIL: Правило не совпадает!")
    print("\n💡 Возможные причины:")
    print("   - Неправильное expectedRule в тесте")
    print("   - Ошибка в логике категоризатора")
    print("   - Операция ещё не обработана (статус INIT/PROCESSING)")
    return 1


def check_error_status(operation: dict, status: str) -> int | None:
    if status != "ERROR":
        return None

    print("\n" + "-" * 70)
    print("❌ ОПЕРАЦИЯ ОТКЛОНЕНА")
    print("-" * 70)
    refusal = operation.get("refusal_to_accept", [])
    if refusal:
        print(f"Причины отказа: {json.dumps(refusal, ensure_ascii=False, indent=2)}")
    return 1


def print_success() -> None:
    print("\n" + "=" * 70)
    print("✅ ОПЕРАЦИЯ ОБРАБОТАНО УСПЕШНО")
    print("=" * 70)


def check_operation(operation_id: str, expected_rule: str | None = None) -> int:
    """
    Проверка операции.

    Returns:
        0 - PASS (правило совпадает)
        1 - FAIL (правило не совпадает или ошибка)
        2 - NOT_FOUND (операция не найдена)
    """
    conn = connect_to_db()
    if not conn:
        return 1

    exit_code = 1
    try:
        operation = get_operation_by_id(conn, operation_id)
        if not operation:
            print_not_found(operation_id)
            exit_code = 2
        else:
            data = json.loads(operation["data"]) if isinstance(operation["data"], str) else operation["data"]
            parsed = parse_operation_data(data)
            status = operation["status"]
            print_operation_summary(operation_id, operation, parsed, status)

            if expected_rule:
                exit_code = check_expected_rule(parsed, expected_rule)
            else:
                error_exit_code = check_error_status(operation, status)
                if error_exit_code is None:
                    print_success()
                    exit_code = 0
                else:
                    exit_code = error_exit_code
    except Exception as e:
        print(f"❌ Ошибка при проверке: {e}")
    finally:
        conn.close()
    return exit_code


def main():
    parser = argparse.ArgumentParser(
        description="Проверка результатов категоризации операций через БД ausn-core",
    )
    parser.add_argument(
        "--operation-id",
        required=True,
        help="ID операции (например, ACQUIRING_INCOMING_4_4_1-P1-1774849189521)",
    )
    parser.add_argument(
        "--expected-rule",
        required=False,
        help="Ожидаемое правило категоризации (например, ACQUIRING_INCOMING_4_4_1_FNS)",
    )
    parser.add_argument(
        "--db-host",
        default=DB_CONFIG["host"],
        help=f"Хост БД (по умолчанию: {DB_CONFIG['host']})",
    )
    parser.add_argument(
        "--db-port",
        default=DB_CONFIG["port"],
        help=f"Порт БД (по умолчанию: {DB_CONFIG['port']})",
    )
    parser.add_argument(
        "--db-name",
        default=DB_CONFIG["dbname"],
        help=f"Имя БД (по умолчанию: {DB_CONFIG['dbname']})",
    )
    parser.add_argument(
        "--db-user",
        default=DB_CONFIG["user"],
        help=f"Пользователь БД (по умолчанию: {DB_CONFIG['user']})",
    )
    parser.add_argument(
        "--db-password",
        default=None,
        help="Пароль БД (по умолчанию: скрыт)",
    )

    args = parser.parse_args()

    # Обновление конфигурации из аргументов
    DB_CONFIG["host"] = args.db_host
    DB_CONFIG["port"] = args.db_port
    DB_CONFIG["dbname"] = args.db_name
    DB_CONFIG["user"] = args.db_user
    DB_CONFIG["password"] = resolve_db_password(args.db_password)

    exit_code = check_operation(args.operation_id, args.expected_rule)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()

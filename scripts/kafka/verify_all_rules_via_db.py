#!/usr/bin/env python3
"""
Проверка всех 74 правил категоризатора через БД ausn-core.

Скрипт проверяет уже существующие операции в БД и сверяет применённые правила.

Использование:
    python scripts/kafka/verify_all_rules_via_db.py

Требуется:
    - .env файл с DB_USER, DB_PASSWORD
    - pip install psycopg2-binary python-dotenv
"""

import json
import os
import sys
from datetime import UTC
from datetime import datetime
from pathlib import Path


try:
    import psycopg2
    from dotenv import load_dotenv
    from psycopg2.extras import RealDictCursor
except ImportError as e:
    print(f"❌ Ошибка импорта: {e}")
    print("Установите: pip install psycopg2-binary")
    sys.exit(1)

load_dotenv()


def require_env(name: str) -> str:
    """Return required environment variable or stop with a clear message."""
    value = os.getenv(name)
    if not value:
        raise SystemExit(f"{name} is required. Set it in environment or .env before running this script.")
    return value


DB_CONFIG = {
    "host": os.getenv("CATEGORIZER_DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("CATEGORIZER_DB_PORT", "5432")),
    "dbname": os.getenv("CATEGORIZER_DB_NAME", "ausn-core"),
    "user": os.getenv("CATEGORIZER_DB_USER", "root"),
    "password": os.getenv("CATEGORIZER_DB_PASSWORD", ""),
}

REPORTS_DIR = Path(__file__).parent.parent.parent / ".reports"

# Список всех 74 правил
ALL_RULES = [
    "ACQUIRING",
    "ACQUIRING_INCOMING_4_4_1",
    "ACQUIRING_INCOMING_4_4_1_FNS",
    "ACQ_REFUND_OUTGOING_FNS",
    "BANK_COMMISSION_OUTGOING_4_7_1",
    "CASH_DEPOSIT_4_9_2",
    "CASH_WITHDRAWAL_4_9_1",
    "CONTRACTUAL_OR_DEBT_OBLIGATIONS_BREACH_PAYMENTS_4_14_2_1",
    "CONTRACTUAL_OR_DEBT_OBLIGATIONS_BREACH_PAYMENTS_4_14_2_2",
    "CORPORATE_CARD_PURCHASE_4_3_1",
    "CORPORATE_CARD_REFUND_4_5_3",
    "DEFAULT_RULE",
    "DEPOSIT_INTEREST_INCOMING_4_13_2",
    "DEPOSIT_INTEREST_INCOMING_4_13_2_LE",
    "DIVIDENDS_INCOMING_4_19_2",
    "DIVIDENDS_OUTGOING_4_19_1",
    "EARNEST_PAYMENT_OUTGOING_4_18_4",
    "EMPLOYEE_PAYMENTS_4_10",
    "ENS_PAYMENT",
    "EXCESS_PAYMENT_REFUND_4_14_3_1",
    "EXCESS_PAYMENT_REFUND_4_14_3_2",
    "EXCESS_PAYMENT_REFUND_4_14_3_3",
    "EXCESS_PAYMENT_REFUND_4_14_3_4",
    "GRATUITOUS_RECEIPT_INCOMING_4_20_2",
    "INCOMING_FROM_BUSINESS_4_1_2",
    "INCOMING_FROM_FOREIGN_CONTRACTOR_4_1_4",
    "INCOMING_FROM_INDIVIDUAL_WITH_TRU_MARKERS_4_1_3",
    "INCOMING_REFUND",
    "INCOMING_VAT_SPLIT_4_1_2",
    "ISSUING_ADVANCE_TO_EMPLOYEE_4_16_1",
    "LOAN_CREDIT_INCOMING_4_11_1",
    "LOAN_INTEREST_FROM_CONTRACTOR_INCOMING_4_11_9",
    "LOAN_INTEREST_OUTGOING_4_11_2",
    "LOAN_INTEREST_TO_CONTRACTOR_OUTGOING_4_11_5",
    "LOAN_ISSUANCE_TO_CONTRACTOR_4_11_7",
    "LOAN_PRINCIPAL_REPAYMENT_FROM_CONTRACTOR_4_11_8",
    "LOAN_PRINCIPAL_REPAYMENT_TO_CONTRACTOR_4_11_6",
    "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_1",
    "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_10",
    "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_2",
    "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_3",
    "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_4",
    "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_5",
    "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_6",
    "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_7",
    "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_8",
    "NOT_TAX_BASE_TAX_PAYMENT_4_8_2_9",
    "OUTGOING_FOREIGN_GOODS_SERVICES_4_1_1",
    "OUTGOING_FREE_TRANSFER_4_20_1",
    "OUTGOING_GOODS_SERVICES_4_1_1",
    "OUTGOING_GOV_REALTY_PURCHASE_4_1_1",
    "OUTGOING_GOV_RENT_4_1_1",
    "OUTGOING_LEASING_4_1_1",
    "OUTGOING_REFUND",
    "OUTGOING_RETURN_OF_INCOME_4_5_1",
    "RETURN_ADVANCE_FROM_EMPLOYEE_4_16_2",
    "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_1",
    "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_2",
    "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_3",
    "RF_BUDGET_SYSTEM_PAYMENTS_4_14_1_4",
    "SBP_INCOMING_4_2_2",
    "SBP_OUTGOING_4_2_1",
    "SECURITY_DEPOSIT_REFUND_OUTGOING_4_18_2",
    "SECURITY_GUARANTEE_REFUND_INCOMING_4_18_5",
    "SELF_PAYOUT",
    "SIMPLE_INCOMING",
    "SIMPLE_OUTGOING",
    "SPECIAL_MARKUP_BASE_PLUS_B_INCOMING",
    "SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING",
    "SPECIAL_MARKUP_EXPENSE_REFUND_PLUS_R",
    "SPECIAL_MARKUP_INCOME_REFUND_PLUS_P",
    "SPECIAL_MARKUP_NON_TAXABLE_PLUS_N",
    "STATE_SUPPORT_INCOMING_4_21_5",
    "TAXES_FEES_DEDUCTIBLE_4_8_1",
]


def connect():
    """Connect to database."""
    DB_CONFIG["password"] = DB_CONFIG["password"] or require_env("CATEGORIZER_DB_PASSWORD")
    return psycopg2.connect(**DB_CONFIG)


def connect_to_db():
    """Подключение к БД ausn-core."""
    try:
        conn = connect()
        print(f"  [OK] Подключение к БД: {DB_CONFIG['dbname']}")
    except Exception as e:
        print(f"  [X] Ошибка подключения к БД: {e}")
        return None
    else:
        return conn


def get_operations_by_rule(conn, rule_name: str, days: int = 30) -> list[dict]:
    """
    Получение операций по правилу из БД.
    """
    query = """
        SELECT
            id,
            inn,
            status,
            data,
            created_date,
            updated_date
        FROM operations
        WHERE data->>'ruleName' = %s
          AND created_date >= NOW() - INTERVAL '%s days'
        ORDER BY created_date DESC
        LIMIT 5
    """

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(query, (rule_name, days))
            rows = cur.fetchall()
            conn.commit()  # Фиксация после успешного запроса
            return [dict(row) for row in rows]
    except Exception as e:
        conn.rollback()  # Откат при ошибке
        print(f"  [X] Ошибка запроса: {e}")
        return []


def verify_rule(conn, rule_name: str) -> dict:
    """
    Проверка правила.

    Returns:
        Dict с результатами
    """
    result = {
        "rule": rule_name,
        "found": False,
        "total_operations": 0,
        "finished": 0,
        "error": 0,
        "processing": 0,
        "pass": False,
        "sample_operation": None,
    }

    operations = get_operations_by_rule(conn, rule_name)

    if operations:
        result["found"] = True
        result["total_operations"] = len(operations)

        for op in operations:
            status = op.get("status", "UNKNOWN")
            if status == "FINISHED":
                result["finished"] += 1
            elif status == "ERROR":
                result["error"] += 1
            elif status == "PROCESSING":
                result["processing"] += 1

            # Сохраняем пример операции
            if not result["sample_operation"] and status == "FINISHED":
                result["sample_operation"] = {
                    "id": op["id"],
                    "inn": op["inn"],
                    "created_date": str(op["created_date"]) if op.get("created_date") else None,
                }

        # Правило считается рабочим, если есть FINISHED операции
        result["pass"] = result["finished"] > 0

    return result


def run_verification():
    """Запуск проверки всех правил."""
    # Настройка кодировки для Windows
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")

    print("=" * 80)
    print("[*] ПРОВЕРКА 74 ПРАВИЛ КАТЕГОРИЗАТОРА ЧЕРЕЗ БД ausn-core")
    print("=" * 80)
    print(f"Время начала: {datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"БД: {DB_CONFIG['dbname']}@{DB_CONFIG['host']}")
    print(f"Правил для проверки: {len(ALL_RULES)}")
    print()

    # Подключение к БД
    conn = connect_to_db()
    if not conn:
        print("\n[X] Не удалось подключиться к БД. Проверьте .env файл")
        return None

    results = []
    stats = {
        "pass": 0,
        "fail": 0,
        "not_found": 0,
    }

    for i, rule in enumerate(ALL_RULES, 1):
        print(f"[{i:3d}/{len(ALL_RULES)}] {rule}")

        result = verify_rule(conn, rule)
        results.append(result)

        # Обновление статистики
        if result["pass"]:
            stats["pass"] += 1
            print(f"       [OK] PASS (FINISHED: {result['finished']}, всего: {result['total_operations']})")
        elif result["found"]:
            stats["fail"] += 1
            print(f"       [X] FAIL (ERROR: {result['error']}, PROCESSING: {result['processing']})")
        else:
            stats["not_found"] += 1
            print("       [!] NOT_FOUND (нет операций за последние 7 дней)")

        print()

    conn.close()

    # Генерация отчёта
    print("=" * 80)
    print("[#] ИТОГИ")
    print("=" * 80)
    print(f"Время завершения: {datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Всего правил: {len(ALL_RULES)}")
    print(f"[OK] PASS: {stats['pass']}")
    print(f"[X] FAIL: {stats['fail']}")
    print(f"[!] NOT_FOUND: {stats['not_found']}")
    print()

    # Процент успеха
    success_rate = (stats["pass"] / len(ALL_RULES)) * 100
    print(f"Success Rate: {success_rate:.1f}%")
    print()

    # Сохранение отчёта
    now = datetime.now(UTC)
    report_file = REPORTS_DIR / f"CATEGORIZER_DB_VERIFICATION_{now.strftime('%Y%m%d_%H%M%S')}.json"
    report = {
        "timestamp": now.isoformat(),
        "database": DB_CONFIG["dbname"],
        "total": len(ALL_RULES),
        "stats": stats,
        "success_rate": success_rate,
        "results": results,
    }

    with report_file.open("w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(f"[*] Отчёт сохранён: {report_file}")
    print("=" * 80)

    return stats


def main() -> int:
    stats = run_verification()
    return 0 if stats and stats["fail"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
Финальная проверка 75 правил категоризатора (включая EMPLOYEE_NON_DEDUCTIBLE_PAYMENTS_4_10_4).
"""

import json
import os
import sys
from datetime import UTC
from datetime import datetime
from pathlib import Path

import psycopg2
from dotenv import load_dotenv
from psycopg2.extras import RealDictCursor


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

REPORTS_DIR = Path(__file__).parent.parent / ".reports"

# 75 правил категоризатора (добавлено EMPLOYEE_NON_DEDUCTIBLE_PAYMENTS_4_10_4)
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
    "EMPLOYEE_NON_DEDUCTIBLE_PAYMENTS_4_10_4",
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
    DB_CONFIG["password"] = DB_CONFIG["password"] or require_env("CATEGORIZER_DB_PASSWORD")
    return psycopg2.connect(**DB_CONFIG)


def connect_to_db():
    return connect()


def check_operations_in_db(conn, rule_name: str) -> dict:
    result = {
        "found": False,
        "total": 0,
        "with_rule": 0,
        "correct_rule": 0,
        "wrong_rule": 0,
        "no_rule": 0,
        "statuses": {},
        "sample_correct": None,
    }

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(
                """
                SELECT id, inn, status, data, created_date
                FROM operations
                WHERE id LIKE %s
                ORDER BY created_date DESC LIMIT 10
            """,
                (f"%{rule_name}%",),
            )

            rows = cur.fetchall()
            if rows:
                result["found"] = True
                result["total"] = len(rows)

                for row in rows:
                    status = row.get("status", "UNKNOWN")
                    result["statuses"][status] = result["statuses"].get(status, 0) + 1

                    rule_name_in_db = None
                    if row.get("data"):
                        data = row["data"] if isinstance(row["data"], dict) else json.loads(row["data"])
                        rule_name_in_db = data.get("ruleName") if isinstance(data, dict) else None

                    if rule_name_in_db:
                        result["with_rule"] += 1
                        if rule_name_in_db == rule_name:
                            result["correct_rule"] += 1
                            if not result["sample_correct"]:
                                result["sample_correct"] = {
                                    "id": row["id"],
                                    "status": status,
                                    "ruleName": rule_name_in_db,
                                }
                        else:
                            result["wrong_rule"] += 1
                    else:
                        result["no_rule"] += 1
    except Exception as e:
        print(f"  [X] Ошибка: {e}")

    return result


def verify_rule(conn, rule_name: str) -> dict:
    db_result = check_operations_in_db(conn, rule_name)

    return {
        "rule": rule_name,
        "found": db_result["found"],
        "total_operations": db_result["total"],
        "with_rule": db_result["with_rule"],
        "correct_rule": db_result["correct_rule"],
        "wrong_rule": db_result["wrong_rule"],
        "no_rule": db_result["no_rule"],
        "statuses": db_result["statuses"],
        "pass": db_result["correct_rule"] > 0,
        "status_reason": "PASS"
        if db_result["correct_rule"] > 0
        else (
            "NOT_FOUND" if not db_result["found"] else "FAIL_RULE" if db_result["wrong_rule"] > 0 else "FAIL_NO_RULE"
        ),
    }


def run_verification():
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8")

    print("=" * 80)
    print(f"[*] ФИНАЛЬНАЯ ПРОВЕРКА {len(ALL_RULES)} ПРАВИЛ")
    print("=" * 80)
    print(f"Время: {datetime.now(UTC).strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    conn = connect_to_db()
    results = []
    stats = {"pass": 0, "fail_rule": 0, "fail_no_rule": 0, "not_found": 0}

    for i, rule in enumerate(ALL_RULES, 1):
        result = verify_rule(conn, rule)
        results.append(result)

        if result["pass"]:
            stats["pass"] += 1
            print(f"[{i:3d}/{len(ALL_RULES)}] {rule}: [OK] PASS")
        elif "FAIL_RULE" in result["status_reason"]:
            stats["fail_rule"] += 1
            print(f"[{i:3d}/{len(ALL_RULES)}] {rule}: [X] FAIL_RULE")
        elif "FAIL_NO_RULE" in result["status_reason"]:
            stats["fail_no_rule"] += 1
            print(f"[{i:3d}/{len(ALL_RULES)}] {rule}: [X] FAIL_NO_RULE")
        else:
            stats["not_found"] += 1
            print(f"[{i:3d}/{len(ALL_RULES)}] {rule}: [!] NOT_FOUND")

    conn.close()

    print()
    print("=" * 80)
    print("[#] ИТОГИ")
    print("=" * 80)
    print(f"Всего правил: {len(ALL_RULES)}")
    print(f"[OK] PASS: {stats['pass']}")
    print(f"[X] FAIL_RULE: {stats['fail_rule']}")
    print(f"[X] FAIL_NO_RULE: {stats['fail_no_rule']}")
    print(f"[!] NOT_FOUND: {stats['not_found']}")
    print()
    success_rate = (stats["pass"] / len(ALL_RULES)) * 100
    processed_rate = ((stats["pass"] + stats["fail_rule"] + stats["fail_no_rule"]) / len(ALL_RULES)) * 100
    print(f"Success Rate: {success_rate:.1f}%")
    print(f"Processed Rate: {processed_rate:.1f}%")
    print("=" * 80)

    return {"stats": stats, "results": results, "success_rate": success_rate, "processed_rate": processed_rate}


def main() -> None:
    run_verification()


if __name__ == "__main__":
    main()

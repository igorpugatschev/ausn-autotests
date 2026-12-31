#!/usr/bin/env python3
"""
Check operations table structure.
"""

import os

import psycopg2
from dotenv import load_dotenv


load_dotenv()


def require_env(name: str) -> str:
    """Return required environment variable or stop with a clear message."""
    value = os.getenv(name)
    if not value:
        raise SystemExit(f"{name} is required. Set it in environment or .env before running this script.")
    return value


DB_CONFIG = {
    "host": os.getenv("AUSN_CORE_DB_HOST", "127.0.0.1"),
    "port": os.getenv("AUSN_CORE_DB_PORT", "5432"),
    "database": os.getenv("AUSN_CORE_DB_NAME", "ausn-core"),
    "user": os.getenv("AUSN_CORE_DB_USER", "root"),
    "password": os.getenv("AUSN_CORE_DB_PASSWORD", ""),
}


def print_header(title: str) -> None:
    """Print a section header."""
    print("\n" + "=" * 80)
    print(title)
    print("-" * 80)


def print_columns(cursor) -> None:
    """Print operations table columns."""
    print_header("[INFO] Operations table columns:")
    cursor.execute("""
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_name = 'operations'
        ORDER BY ordinal_position;
    """)
    columns = cursor.fetchall()
    print(f"{'#':<3} {'Column Name':<35} {'Type':<20} {'Nullable':<10}")
    print("-" * 80)
    for index, column in enumerate(columns, 1):
        print(f"{index:<3} {column[0]:<35} {column[1]:<20} {column[2]:<10}")


def print_key_columns(cursor) -> None:
    """Print columns related to idempotency key."""
    print_header("[INFO] Search columns for idempotency key:")
    cursor.execute("""
        SELECT column_name
        FROM information_schema.columns
        WHERE table_name = 'operations'
        AND (column_name LIKE '%idempotency%' OR column_name LIKE '%key%');
    """)
    key_columns = cursor.fetchall()
    if key_columns:
        print("Matching columns:")
        for column in key_columns:
            print(f"   [INFO] {column[0]}")
    else:
        print("[WARN] Columns with 'idempotency' or 'key' were not found")


def print_json_keys(cursor) -> None:
    """Print JSONB data keys."""
    print_header("[INFO] JSONB data keys:")
    cursor.execute("""
        SELECT DISTINCT jsonb_object_keys(data) as key
        FROM operations
        WHERE data IS NOT NULL
        ORDER BY key;
    """)
    json_keys = cursor.fetchall()
    print("Keys in JSONB data:")
    for key in json_keys[:30]:
        print(f"   [INFO] {key[0]}")
    if len(json_keys) > 30:
        print(f"   ... and {len(json_keys) - 30} more")


def print_recent_operations(cursor) -> None:
    """Print recent operations."""
    print_header("[INFO] Recent 10 operations:")
    cursor.execute("""
        SELECT id, inn, data->>'operationIdempotencyKey' as idempotency_key,
               data->>'ruleName' as rule_name, status, created_date
        FROM operations
        ORDER BY created_date DESC
        LIMIT 10;
    """)
    for operation in cursor.fetchall():
        rule_status = "HAS_RULE" if operation[3] else "NO_RULE"
        print(f"\n   {rule_status} ID: {operation[0]}")
        print(f"      INN: {operation[1]}")
        print(f"      Idempotency Key: {operation[2]}")
        print(f"      Rule Name: {operation[3]}")
        print(f"      Status: {operation[4]}")
        print(f"      Created: {operation[5]}")


def check_table_structure() -> bool:
    """Check operations table structure."""
    print("=" * 80)
    print("[INFO] Checking operations table structure")
    print("=" * 80)
    DB_CONFIG["password"] = require_env("AUSN_CORE_DB_PASSWORD")
    try:
        with psycopg2.connect(**DB_CONFIG) as conn, conn.cursor() as cursor:
            print_columns(cursor)
            print_key_columns(cursor)
            print_json_keys(cursor)
            print_recent_operations(cursor)
    except Exception as e:
        print(f"\n[ERROR] Error: {e}")
        return False

    print("\n" + "=" * 80)
    print("[OK] Check completed")
    print("=" * 80)
    return True


if __name__ == "__main__":
    check_table_structure()

#!/usr/bin/env python3
"""
Check indexes for operation_idempotency_key.

Connects to ausn-core and prints operations table index state.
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


def print_section(title: str) -> None:
    """Print a section header."""
    print("\n" + "=" * 80)
    print(title)
    print("-" * 80)


def print_operations_indexes(cursor) -> None:
    """Print operations table indexes."""
    print("\n[INFO] Operations table indexes:")
    print("-" * 80)
    cursor.execute("""
        SELECT indexname, indexdef, tablename
        FROM pg_indexes
        WHERE tablename = 'operations'
        ORDER BY indexname;
    """)
    indexes = cursor.fetchall()
    if not indexes:
        print("[WARN] Indexes were not found!")
        return
    for index in indexes:
        print(f"\n[INFO] {index[0]}")
        print(f"   Table: {index[2]}")
        print(f"   Definition: {index[1][:200]}...")


def print_idempotency_indexes(cursor) -> None:
    """Check index for operation_idempotency_key."""
    print_section("[INFO] Search index for operation_idempotency_key:")
    cursor.execute("""
        SELECT indexname, indexdef
        FROM pg_indexes
        WHERE tablename = 'operations'
        AND indexdef LIKE '%operation_idempotency_key%';
    """)
    indexes = cursor.fetchall()
    if indexes:
        print("[OK] Index found:")
        for index in indexes:
            print(f"   [INFO] {index[0]}")
            print(f"      {index[1]}")
        return

    print("[ERROR] Index was not found!")
    print("\n[INFO] Recommendation: create index")
    print("""
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_operations_idempotency_key
ON operations(operation_idempotency_key);
""")


def print_table_stats(cursor) -> None:
    """Print operations table statistics."""
    print_section("[INFO] Operations table statistics:")
    cursor.execute("""
        SELECT relname as table_name,
               n_live_tup as row_count,
               pg_size_pretty(pg_total_relation_size(relid)) as total_size
        FROM pg_stat_user_tables
        WHERE relname = 'operations';
    """)
    stats = cursor.fetchone()
    if stats:
        print(f"   Table: {stats[0]}")
        print(f"   Rows: {stats[1]:,}")
        print(f"   Total size: {stats[2]}")


def print_foreign_keys(cursor) -> None:
    """Print operations table foreign keys."""
    print_section("[INFO] Operations table foreign keys:")
    cursor.execute("""
        SELECT conname as constraint_name,
               conrelid::regclass as table_name,
               a.attname as column_name,
               confrelid::regclass as referenced_table,
               af.attname as referenced_column
        FROM pg_constraint c
        JOIN pg_attribute a ON a.attnum = ANY(c.conkey) AND a.attrelid = c.conrelid
        JOIN pg_attribute af ON af.attnum = ANY(c.confkey) AND af.attrelid = c.confrelid
        WHERE c.contype = 'f'
        AND c.conrelid = 'operations'::regclass;
    """)
    fkeys = cursor.fetchall()
    if not fkeys:
        print("   Foreign keys were not found")
        return
    for fkey in fkeys:
        print(f"   [INFO] {fkey[0]}")
        print(f"      {fkey[2]} -> {fkey[3]}.{fkey[4]}")


def print_recent_operations(cursor) -> None:
    """Print recent operations."""
    print_section("[INFO] Recent 10 operations:")
    cursor.execute("""
        SELECT id, inn, operation_idempotency_key,
               data->>'ruleName' as rule_name, status, create_time
        FROM operations
        ORDER BY create_time DESC
        LIMIT 10;
    """)
    for operation in cursor.fetchall():
        print(f"\n   [INFO] ID: {operation[0]}")
        print(f"      INN: {operation[1]}")
        print(f"      Idempotency Key: {operation[2]}")
        print(f"      Rule Name: {operation[3]}")
        print(f"      Status: {operation[4]}")
        print(f"      Create Time: {operation[5]}")


def check_indexes() -> bool:
    """Check operations table indexes."""
    print("=" * 80)
    print("[INFO] Checking ausn-core indexes")
    print("=" * 80)
    DB_CONFIG["password"] = require_env("AUSN_CORE_DB_PASSWORD")
    try:
        with psycopg2.connect(**DB_CONFIG) as conn, conn.cursor() as cursor:
            print_operations_indexes(cursor)
            print_idempotency_indexes(cursor)
            print_table_stats(cursor)
            print_foreign_keys(cursor)
            print_recent_operations(cursor)
    except Exception as e:
        print(f"\n[ERROR] Database connection error: {e}")
        return False

    print("\n" + "=" * 80)
    print("[OK] Check completed")
    print("=" * 80)
    return True


if __name__ == "__main__":
    check_indexes()

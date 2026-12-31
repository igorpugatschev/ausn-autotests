#!/usr/bin/env python3
"""Export categorizer rules from the database."""

import json
import os
from pathlib import Path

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
    "host": os.getenv("CATEGORIZER_DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("CATEGORIZER_DB_PORT", "5432")),
    "dbname": os.getenv("CATEGORIZER_DB_NAME", "categorizer"),
    "user": os.getenv("CATEGORIZER_DB_USER", "root"),
    "password": os.getenv("CATEGORIZER_DB_PASSWORD", ""),
}


def connect():
    """Connect to categorizer database."""
    DB_CONFIG["password"] = DB_CONFIG["password"] or require_env("CATEGORIZER_DB_PASSWORD")
    return psycopg2.connect(**DB_CONFIG)


def main() -> None:
    """Dump rules table structure and data into a report JSON file."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_name = 'rules'
            ORDER BY ordinal_position
        """)
        columns = cur.fetchall()

        cur.execute("SELECT id, name, description, enabled, data FROM rules ORDER BY id")
        rules = cur.fetchall()

    result = {
        "table_structure": [{"column": c[0], "type": c[1], "nullable": c[2]} for c in columns],
        "rules": [],
    }

    for rule in rules:
        result["rules"].append(
            {
                "id": rule[0],
                "name": rule[1],
                "description": rule[2],
                "enabled": rule[3],
                "data": rule[4] if rule[4] else {},
            },
        )

    output_file = Path(__file__).parent.parent.parent / ".reports" / "categorizer_rules_from_db.json"
    with output_file.open("w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    print(f"Экспортировано правил: {len(rules)}")
    print(f"Файл: {output_file}")


if __name__ == "__main__":
    main()

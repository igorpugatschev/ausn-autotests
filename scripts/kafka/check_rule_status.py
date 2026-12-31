"""
Check categorizer rule status from database.

This script connects to the categorizer database and returns the current
status of all rules, useful for identifying which rules are active
before running tests.
"""

import os

import psycopg2
from dotenv import load_dotenv


load_dotenv()


def get_rule_status():
    """Get all rules and their status from the database."""

    conn = psycopg2.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=os.getenv("DB_PORT", "5432"),
        database="categorizer",
        user=os.getenv("DB_USER", "ausn"),
        password=os.getenv("DB_PASSWORD", ""),
    )

    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, name, enabled, create_time FROM rules ORDER BY id",
    )

    rules = [
        {
            "id": row[0],
            "name": row[1],
            "enabled": row[2],
            "created": row[3],
        }
        for row in cursor.fetchall()
    ]

    cursor.close()
    conn.close()

    return rules


def main():
    rules = get_rule_status()

    active = [r for r in rules if r["enabled"]]
    disabled = [r for r in rules if not r["enabled"]]

    print(f"Total rules: {len(rules)}")
    print(f"Active: {len(active)}")
    print(f"Disabled: {len(disabled)}")
    print()

    if disabled:
        print("Disabled rules:")
        for r in disabled:
            print(f"  {r['name']}")

    return disabled


if __name__ == "__main__":
    main()

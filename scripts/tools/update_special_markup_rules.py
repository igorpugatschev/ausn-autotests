"""Update categorizer SPECIAL_MARKUP rules in the test database."""

import json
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
    """Update SPECIAL_MARKUP rules."""
    rules_to_update = [
        "SPECIAL_MARKUP_BASE_PLUS_B_INCOMING",
        "SPECIAL_MARKUP_BASE_PLUS_B_OUTGOING",
    ]

    with connect() as connection, connection.cursor() as cursor:
        for rule_name in rules_to_update:
            cursor.execute("SELECT data FROM rules WHERE name = %s", (rule_name,))
            row = cursor.fetchone()
            if row and row[0]:
                data = row[0]
                old_condition = data.get("condition", "")
                if "contains('+б+')" in old_condition:
                    new_condition = old_condition.replace(
                        "contains('+б+')",
                        "(contains('+б+') or contains('+Б+'))",
                    )
                    data["condition"] = new_condition
                    cursor.execute("UPDATE rules SET data = %s WHERE name = %s", (json.dumps(data), rule_name))
                    print(f"{rule_name}: условие обновлено")
                else:
                    print(f"{rule_name}: условие не содержит +б+")
            else:
                print(f"{rule_name}: правило не найдено")

        connection.commit()

    print("\nОбновление завершено")


if __name__ == "__main__":
    main()

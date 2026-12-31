"""
Script dlya podgotovki testovyh dannyh Bind Partner Request (PKAUSN-1753).

Ispolzovaniye:
    python -m scripts.test_data.prepare_bind_partner_test_data
"""

import importlib
import sys
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import text


project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


env_file = project_root / ".env"
if env_file.exists():
    load_dotenv(str(env_file), override=True)

DatabaseSession = importlib.import_module("src.clients.database").DatabaseSession
settings = importlib.import_module("src.config.settings").settings


def execute_sql_file(session, sql_file: Path) -> None:
    """Execute SQL file."""
    with sql_file.open(encoding="utf-8") as f:
        sql_content = f.read()

    statements = sql_content.split(";")
    success_count = 0
    error_count = 0

    for statement in statements:
        stmt = statement.strip()
        if not stmt or stmt.startswith("--"):
            continue

        try:
            session.execute(text(stmt))
            session.commit()
            success_count += 1
        except Exception as e:
            error_count += 1
            session.rollback()
            err_msg = str(e).split("\n")[0]
            print(f"  WARNING: {err_msg}")

    print(f"\nStatements executed: {success_count} success, {error_count} warnings")


def main() -> None:
    print("=" * 70)
    print("Prepare Bind Partner Request Test Data (PKAUSN-1753)")
    print("=" * 70)

    sql_file = Path(__file__).parent / "bind_partner_request_test_data.sql"

    if not sql_file.exists():
        print(f"ERROR: SQL file not found: {sql_file}")
        sys.exit(1)

    db = DatabaseSession(
        host=settings.db_host,
        port=settings.db_port,
        database=settings.db_name_core,
        user=settings.db_user,
        password=settings.db_password,
    )

    print(f"\nConnecting to: {settings.db_host}:{settings.db_port}/{settings.db_name_core}")
    print(f"SQL file: {sql_file}\n")

    with db.session() as session:
        print("Executing SQL script...\n")
        execute_sql_file(session, sql_file)

    print("\n" + "=" * 70)
    print("Test data prepared!")
    print("=" * 70)


if __name__ == "__main__":
    main()

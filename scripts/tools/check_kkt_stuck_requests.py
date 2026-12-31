#!/usr/bin/env python3
"""
Проверка БД на наличие зависших запросов ККТ в PROCESSING.

Запрос из Graylog диагностики:
- 3 requestId зависли > 68 часов
- Проверить статус, error_message, documentList

Использование:
    python scripts/tools/check_kkt_stuck_requests.py
"""

import os
import re
import sys
from datetime import UTC
from datetime import datetime
from pathlib import Path

from loguru import logger
from sqlalchemy import bindparam
from sqlalchemy import create_engine
from sqlalchemy import text
from sqlalchemy.sql.elements import TextClause


# Добавить корень проекта в PYTHONPATH
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


# =============================================================================
# КОНФИГУРАЦИЯ
# =============================================================================

# Список зависших requestId (из Graylog/тестов)
STUCK_REQUEST_IDS = [
    "8ec957f9-ed81-40f4-9ba4-fa1748fb92b4",
    "ac3e9dc0-9466-4908-9eb8-c11c49bf1070",
    "f481b2a0-55e8-4586-93c7-aea97e60baf0",
]

ALLOWED_KKT_TABLES = (
    "fd_report_process",
    "kkt_detalization_request",
    "kkt_request",
    "kkt_detalization",
    "kkt_requests",
    "ausn_kkt_request",
    "request_kkt",
)
SQL_IDENTIFIER_PATTERN = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")

# Настройки подключения к ausn_core БД
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": os.getenv("DB_PORT", "5432"),
    "database": os.getenv("DB_NAME_CORE", "ausn_core"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}

# =============================================================================
# SQL-ЗАПРОСЫ
# =============================================================================

QUERY_KKT_REQUESTS = """
SELECT
    request_id,
    status,
    created_at,
    updated_at,
    error_message,
    documents_count,
    fns_request_id,
    inn,
    kkt_reg_id,
    date_from,
    date_to
FROM kkt_detalization_request
WHERE request_id IN :request_ids
ORDER BY created_at DESC;
"""

QUERY_FISCAL_DOCUMENTS = """
SELECT
    fd.kkt_request_id,
    fd.fd_num,
    fd.fn_num,
    fd.date,
    fd.kkt_reg_id,
    fd.sum,
    fd.tax_base_amount,
    fd.operation_taxbase_code
FROM fiscal_document fd
WHERE fd.kkt_request_id IN :request_ids
ORDER BY fd.kkt_request_id, fd.fd_num;
"""

QUERY_STUCK_PROCESSING_COUNT = """
SELECT
    status,
    COUNT(*) as count,
    MIN(created_at) as oldest,
    MAX(created_at) as newest
FROM kkt_detalization_request
GROUP BY status
ORDER BY count DESC;
"""

QUERY_OLD_PROCESSING = """
SELECT
    request_id,
    status,
    created_at,
    updated_at,
    EXTRACT(EPOCH FROM (NOW() - created_at)) / 3600 as age_hours
FROM kkt_detalization_request
WHERE status = 'PROCESSING'
  AND created_at < NOW() - INTERVAL '24 hours'
ORDER BY created_at ASC
LIMIT 20;
"""


def validate_allowed_table_name(table_name: str) -> str:
    """Вернуть имя таблицы только из заранее заданного allowlist."""
    if table_name not in ALLOWED_KKT_TABLES:
        msg = f"Неизвестная KKT-таблица: {table_name}"
        raise ValueError(msg)
    return table_name


def validate_sql_identifier(identifier: str) -> str:
    """Проверить SQL identifier, полученный из metadata БД."""
    if not SQL_IDENTIFIER_PATTERN.fullmatch(identifier):
        msg = f"Некорректный SQL identifier: {identifier}"
        raise ValueError(msg)
    return identifier


def build_table_count_query(table_name: str) -> TextClause:
    """Создать запрос подсчёта записей для allowlisted таблицы."""
    table_identifier = validate_allowed_table_name(table_name)
    return text(f"SELECT COUNT(*) FROM {table_identifier}")  # noqa: S608 - имя таблицы проверено allowlist; SQLAlchemy text не параметризует identifiers.


def build_sample_rows_query(table_name: str) -> TextClause:
    """Создать запрос первых диагностических строк для allowlisted таблицы."""
    table_identifier = validate_allowed_table_name(table_name)
    return text(f"SELECT * FROM {table_identifier} ORDER BY 1 DESC LIMIT 5")  # noqa: S608 - имя таблицы проверено allowlist; SQLAlchemy text не параметризует identifiers.


def build_request_lookup_query(table_name: str, uuid_column: str) -> TextClause:
    """Создать запрос поиска requestId по UUID-столбцу."""
    table_identifier = validate_allowed_table_name(table_name)
    column_identifier = validate_sql_identifier(uuid_column)
    # table_identifier проверен allowlist, column_identifier получен из metadata БД и провалидирован.
    query = (
        f"SELECT * FROM {table_identifier} "  # noqa: S608
        f"WHERE {column_identifier} IN :request_ids ORDER BY 1 DESC"
    )
    return text(query).bindparams(bindparam("request_ids", expanding=True))


def fetch_table_columns(conn, table_name: str):
    """Получить структуру найденной таблицы."""
    logger.info(f"\n📋 Структура таблицы {table_name}:")
    result = conn.execute(
        text("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_name = :table_name
            ORDER BY ordinal_position;
        """),
        {"table_name": table_name},
    )
    columns = result.fetchall()
    for col in columns:
        logger.info(f"  {col[0]:<30} {col[1]:<20} {'NULL' if col[2] == 'YES' else 'NOT NULL'}")
    return columns


def log_result_rows(rows, column_names: list[str]) -> None:
    """Вывести строки результата в диагностическом формате."""
    for row in rows:
        logger.info("-" * 80)
        for col_name, value in zip(column_names, row, strict=True):
            logger.info(f"{col_name:<30} {value}")
        logger.info("")


def log_sample_rows(conn, table_name: str) -> None:
    """Вывести первые 5 записей найденной таблицы."""
    logger.info(f"\n📋 Первые 5 записей из {table_name}:")
    result = conn.execute(build_sample_rows_query(table_name))
    sample_rows = result.fetchall()
    column_names = list(result.keys())
    log_result_rows(sample_rows, column_names)


def find_existing_kkt_table(conn) -> str | None:
    """Найти первую доступную KKT-таблицу из allowlist."""
    for table_name in ALLOWED_KKT_TABLES:
        try:
            result = conn.execute(build_table_count_query(table_name))
            count = result.scalar()
            logger.info(f"✅ Таблица найдена: {table_name} ({count} записей)")
        except Exception as exc:
            logger.debug(f"Таблица {table_name} недоступна: {exc}")
        else:
            return table_name
    return None


def log_request_ids() -> None:
    """Вывести проверяемые requestId."""
    logger.info(f"\n📋 Проверка {len(STUCK_REQUEST_IDS)} зависших requestId:")
    for req_id in STUCK_REQUEST_IDS:
        logger.info(f"   - {req_id}")


def find_rows_by_uuid_columns(conn, table_name: str, columns) -> None:
    """Попытаться найти зависшие запросы по UUID-столбцам."""
    uuid_columns = [col[0] for col in columns if "uuid" in col[0].lower() or col[1] == "uuid"]
    logger.info(f"\n🔍 UUID-столбцы: {uuid_columns}")

    if not uuid_columns:
        logger.warning("⚠️ Нет UUID-столбцов в таблице — запросы хранятся в message_requests")
        return

    for uuid_col in uuid_columns:
        try:
            result = conn.execute(
                build_request_lookup_query(table_name, uuid_col),
                {"request_ids": STUCK_REQUEST_IDS},
            )
            rows = result.fetchall()
            if rows:
                logger.info(f"\n✅ Найдено записей по {uuid_col}: {len(rows)}\n")
                log_result_rows(rows, list(result.keys()))
                return
        except Exception as exc:
            logger.debug(f"  Попытка по {uuid_col}: {exc}")

    logger.warning("⚠️ Запросы НЕ НАЙДЕНЫ в таблице")


def inspect_found_table(conn, table_name: str) -> None:
    """Выполнить диагностику найденной KKT-таблицы."""
    try:
        columns = fetch_table_columns(conn, table_name)
        log_sample_rows(conn, table_name)
        find_rows_by_uuid_columns(conn, table_name, columns)
    except Exception as exc:
        logger.error(f"❌ Ошибка выполнения запроса: {exc}")


def explore_database(engine) -> None:
    """Исследовать структуру БД: схемы и таблицы."""
    logger.info("=" * 80)
    logger.info("ИССЛЕДОВАНИЕ СТРУКТУРЫ БД")
    logger.info("=" * 80)

    with engine.connect() as conn:
        # Проверить текущую БД и схемы
        result = conn.execute(text("SELECT current_database(), current_schema()"))
        db_info = result.fetchone()
        logger.info(f"Текущая БД: {db_info[0]}")
        logger.info(f"Текущая схема: {db_info[1]}")

        # Проверить все доступные таблицы (все схемы)
        logger.info("\n📋 Таблицы, содержащие 'kkt' или 'fiscal' или 'detaliz':")
        result = conn.execute(
            text("""
            SELECT
                table_schema,
                table_name
            FROM information_schema.tables
            WHERE table_type = 'BASE TABLE'
              AND table_schema NOT IN ('pg_catalog', 'information_schema')
              AND (
                table_name ILIKE '%kkt%'
                OR table_name ILIKE '%fiscal%'
                OR table_name ILIKE '%detaliz%'
                OR table_name ILIKE '%request%'
              )
            ORDER BY table_schema, table_name;
        """),
        )
        tables = result.fetchall()

        if tables:
            for schema, table in tables:
                logger.info(f"  - {schema}.{table}")
        else:
            logger.warning("  ⚠️ Таблицы не найдены")

        # Проверить ВСЕ таблицы в БД
        logger.info("\n📋 ВСЕ таблицы в БД:")
        result = conn.execute(
            text("""
            SELECT
                table_schema,
                table_name
            FROM information_schema.tables
            WHERE table_type = 'BASE TABLE'
              AND table_schema NOT IN ('pg_catalog', 'information_schema')
            ORDER BY table_schema, table_name;
        """),
        )
        all_tables = result.fetchall()

        if all_tables:
            current_schema = None
            for schema, table in all_tables:
                if schema != current_schema:
                    current_schema = schema
                    logger.info(f"\n📁 Схема: {schema}")
                logger.info(f"  - {table}")
        else:
            logger.warning("  ⚠️ Нет таблиц в БД")


def check_stuck_requests(engine) -> None:
    """Проверить статус зависших requestId."""
    logger.info("=" * 80)
    logger.info("ПРОВЕРКА ЗАВИСШИХ ЗАПРОСОВ ККТ")
    logger.info("=" * 80)

    with engine.connect() as conn:
        # Сначала исследовать структуру
        explore_database(engine)

        logger.info("\n" + "=" * 80)
        logger.info("ПОПЫТКА ПОИСКА KKT ЗАПРОСОВ")
        logger.info("=" * 80)

        found_table = find_existing_kkt_table(conn)

        if not found_table:
            logger.error("❌ Ни одна из известных таблиц KKT не найдена")
            logger.info("💡 Возможно, таблица в другой БД (front_module или categorizer)")
            return

        log_request_ids()
        inspect_found_table(conn, found_table)


def main():
    """Главная функция."""
    logger.info("🔍 Диагностика БД ausn_core: Зависшие запросы ККТ")
    logger.info(f"🕐 Время: {datetime.now(UTC).isoformat()}")
    logger.info("")

    # Проверить настройки подключения
    if not DB_CONFIG["password"]:
        logger.error("❌ DB_PASSWORD не установлен в .env")
        logger.info("💡 Установите: export DB_PASSWORD=your_password")
        sys.exit(1)

    # Создать engine
    connection_url = (
        f"postgresql://{DB_CONFIG['user']}:{DB_CONFIG['password']}"
        f"@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"
    )

    logger.info(f"📡 Подключение к БД: {DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}")

    try:
        engine = create_engine(connection_url, pool_pre_ping=True)

        # Проверить соединение
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.scalar()
            logger.info(f"✅ Подключено: {version[:50]}...")

        # Выполнить проверки
        check_stuck_requests(engine)

        logger.info("\n" + "=" * 80)
        logger.info("✅ Диагностика завершена")
        logger.info("=" * 80)

    except Exception as e:
        logger.error(f"❌ Ошибка подключения к БД: {e}")
        logger.info("💡 Проверьте:")
        logger.info("   1. DB_HOST, DB_PORT, DB_NAME_CORE в .env")
        logger.info("   2. DB_USER и DB_PASSWORD корректны")
        logger.info("   3. Сервер PostgreSQL доступен (127.0.0.1:5432)")
        sys.exit(1)


if __name__ == "__main__":
    main()

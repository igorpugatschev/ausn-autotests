"""Inspect prepared test profiles in the core database."""

from sqlalchemy import text

from src.clients.database import DatabaseSession
from src.config.settings import settings


db = DatabaseSession(
    host=settings.db_host,
    port=settings.db_port,
    database=settings.db_name_core,
    user=settings.db_user,
    password=settings.db_password,
)

with db.session() as session:
    result = session.execute(
        text(
            "SELECT inn, registration_status, bind_partner_status FROM profiles WHERE inn LIKE 'TC%' ORDER BY inn",
        ),
    )
    rows = result.fetchall()
    print(f"Found {len(rows)} TC profiles:")
    for row in rows:
        print(f"  {row}")

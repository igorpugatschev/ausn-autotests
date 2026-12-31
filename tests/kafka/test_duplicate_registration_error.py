"""Сообщение об ошибке повторной регистрации уже зарегистрированного клиента."""

from __future__ import annotations

import uuid
from collections.abc import Iterator
from dataclasses import dataclass

import allure
import pytest
from sqlalchemy import text

from src.clients.database import DatabaseSession
from src.clients.kafka import KafkaCategorizerClient


REGISTRATION_IN_TOPIC = "ausn.registration-in"
REGISTRATION_OUT_TOPIC = "ausn.registration-out"
ERROR_CODE = "REGISTER_CLIENT_IN_AUSN"
EXPECTED_DESCRIPTION = "Налогоплательщику уже присвоен статус AUSN_CLIENT"

pytestmark = [pytest.mark.kafka, pytest.mark.integration, pytest.mark.uc3]


@dataclass(frozen=True)
class RegisteredProfile:
    inn: str
    document_id: str


@pytest.fixture
def registered_taxpayer_profile(core_db_session: DatabaseSession) -> Iterator[RegisteredProfile]:
    inn = f"78{uuid.uuid4().int % 10**10:010d}"
    document_id = str(uuid.uuid4())
    with core_db_session.session() as session:
        session.execute(
            text(
                """
                INSERT INTO profiles (
                    inn, permission, registration_status, created_date, updated_date
                )
                VALUES (:inn, 'DEFAULT', 'AUSN_CLIENT', NOW(), NOW())
                """,
            ),
            {"inn": inn},
        )
        session.commit()

    try:
        yield RegisteredProfile(inn=inn, document_id=document_id)
    finally:
        with core_db_session.session() as session:
            session.execute(
                text(
                    """
                    DELETE FROM process_history
                    WHERE inn = :inn AND process_type = 'REGISTRATION'
                    """,
                ),
                {"inn": inn},
            )
            session.execute(
                text("DELETE FROM message_requests WHERE params #>> '{}' = :document_id"),
                {"document_id": document_id},
            )
            session.execute(
                text("DELETE FROM registration_process WHERE document_id = :document_id AND inn = :inn"),
                {"document_id": document_id, "inn": inn},
            )
            session.execute(
                text("DELETE FROM profiles WHERE inn = :inn"),
                {"inn": inn},
            )
            session.commit()


@allure.feature("Registration")
@allure.story("Duplicate registration of an already registered taxpayer")
def test_registered_taxpayer_receives_localized_duplicate_registration_error(
    kafka_client: KafkaCategorizerClient,
    core_db_session: DatabaseSession,
    registered_taxpayer_profile: RegisteredProfile,
) -> None:
    document_id = registered_taxpayer_profile.document_id
    message = {
        "type": "REGISTRATION_APPLICATION",
        "body": {
            "inn": registered_taxpayer_profile.inn,
            "id": document_id,
            "registrationRequestDate": "2096-06-15T10:00:00Z",
            "taxObject": "INCOME",
            "expectedRegisterDate": 1,
        },
    }

    send_result = kafka_client.send_operation(message=message, topic=REGISTRATION_IN_TOPIC)
    assert send_result.get("offset") is not None

    response = kafka_client.wait_for_topic_message(
        topic=REGISTRATION_OUT_TOPIC,
        correlation_ids=[document_id],
        timeout=30.0,
    )
    assert response is not None, "Не получен коррелированный результат повторной регистрации"
    body = KafkaCategorizerClient.extract_message_body(response)

    assert body["id"] == document_id
    assert body["inn"] == registered_taxpayer_profile.inn
    assert body["status"] == "FAILED"
    assert body["integratorErrors"] == [ERROR_CODE]
    assert body["refusalToAccept"] == [
        {"code": ERROR_CODE, "description": EXPECTED_DESCRIPTION},
    ]

    with core_db_session.session() as session:
        registration_process_count = session.execute(
            text(
                """
                SELECT COUNT(*) FROM registration_process
                WHERE document_id = :document_id OR inn = :inn
                """,
            ),
            {"document_id": document_id, "inn": registered_taxpayer_profile.inn},
        ).scalar_one()
        message_request_count = session.execute(
            text("SELECT COUNT(*) FROM message_requests WHERE params #>> '{}' = :document_id"),
            {"document_id": document_id},
        ).scalar_one()
        process_history_count = session.execute(
            text(
                """
                SELECT COUNT(*) FROM process_history
                WHERE inn = :inn AND process_type = 'REGISTRATION'
                """,
            ),
            {"inn": registered_taxpayer_profile.inn},
        ).scalar_one()

    assert registration_process_count == 0
    assert message_request_count == 0
    assert process_history_count == 0

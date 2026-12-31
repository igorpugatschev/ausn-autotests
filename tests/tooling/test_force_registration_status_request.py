"""Contract coverage for forced registration-status requests through tooling."""

from __future__ import annotations

import json
import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import allure
import pytest
from httpx import Response
from pydantic import BaseModel
from sqlalchemy import text

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession


FORCE_REGISTRATION_STATUS_PATH = "/v1/tooling/force-get-registration-status-request"


class ForceRegistrationStatusResponse(BaseModel):
    """Full successful response of the forced registration-status request."""

    processId: int
    inn: str
    documentId: str
    registrationId: str
    messageId: str | None
    status: str
    stage: str


class ToolingApiError(BaseModel):
    """Standard error response returned by the tooling controller."""

    error: str
    message: str | None
    timestamp: datetime


@dataclass(frozen=True)
class RegistrationStatusProcessData:
    """Identifiers of an isolated registration process created for a scenario."""

    process_id: int
    inn: str
    document_id: str
    registration_id: str | None
    requested_registration_id: str
    replacement_registration_id: str
    owned_inns: tuple[str, ...]
    owned_document_ids: tuple[str, ...]
    owned_registration_ids: tuple[str, ...]
    process_ids: tuple[int, ...]
    correlation_ids: tuple[str, ...]


@dataclass(frozen=True)
class FixtureSideEffectSnapshot:
    """Fixture-owned DB state that must not change after a rejected request."""

    processes: tuple[dict[str, Any], ...]
    message_requests: tuple[dict[str, Any], ...]
    registration_post_count: int


def _assert_error(response: Response, expected_status: int, expected_error: str) -> ToolingApiError:
    assert response.status_code == expected_status, response.text
    error = ToolingApiError.model_validate(response.json())
    assert error.error == expected_error
    assert error.message
    return error


def _unique_inn() -> str:
    """Return a unique, 12-digit INN-like value owned by the current test."""
    return f"9{uuid.uuid4().int % 100_000_000_000:011d}"


def _execute(
    core_db_session: DatabaseSession,
    query: str,
    params: dict[str, Any] | None = None,
) -> None:
    with core_db_session.session() as session:
        session.execute(text(query), params or {})
        session.commit()


def _insert_profile(core_db_session: DatabaseSession, inn: str) -> None:
    _execute(
        core_db_session,
        """
        INSERT INTO profiles (inn, permission, registration_status, created_date, updated_date)
        VALUES (:inn, 'DEFAULT', 'IS_NOT_AUSN_CLIENT', NOW(), NOW())
        """,
        {"inn": inn},
    )


def _insert_registration_process(
    core_db_session: DatabaseSession,
    *,
    inn: str,
    document_id: str,
    registration_id: str | None,
    status: str = "ERROR",
) -> int:
    with core_db_session.session() as session:
        process_id = session.execute(
            text(
                """
                INSERT INTO registration_process (
                    inn,
                    document_id,
                    tax_object,
                    registration_request_date,
                    registration_id,
                    registration_uuid,
                    status,
                    stage,
                    refusal_to_accept,
                    success_violations,
                    created_date,
                    updated_date
                )
                VALUES (
                    :inn,
                    :document_id,
                    'INCOME',
                    NOW(),
                    :registration_id,
                    :registration_uuid,
                    :status,
                    'REGISTRATION_STATUS_RECEIVED',
                    CAST(:refusal_to_accept AS jsonb),
                    CAST(:success_violations AS jsonb),
                    NOW(),
                    NOW()
                )
                RETURNING id
                """
            ),
            {
                "inn": inn,
                "document_id": document_id,
                "registration_id": registration_id,
                "registration_uuid": str(uuid.uuid4()),
                "status": status,
                "refusal_to_accept": json.dumps(
                    [{"reasonCode": "TEST_ERROR", "reasonDescription": "isolated test data"}],
                ),
                "success_violations": json.dumps({"TEST_VIOLATION": "isolated test data"}),
            },
        ).scalar_one()
        session.commit()
    return int(process_id)


def _fetch_registration_process_contract(
    core_db_session: DatabaseSession,
    process_id: int,
) -> dict[str, Any]:
    with core_db_session.session() as session:
        row = (
            session.execute(
                text(
                    """
                SELECT
                    id,
                    inn,
                    document_id,
                    registration_id,
                    status,
                    stage,
                    refusal_to_accept,
                    success_violations
                FROM registration_process
                WHERE id = :process_id
                """
                ),
                {"process_id": process_id},
            )
            .mappings()
            .one()
        )
    return dict(row)


def _fetch_registration_process_snapshot(
    core_db_session: DatabaseSession,
    process_id: int,
) -> dict[str, Any]:
    """Return every persisted column to detect any rejected-call mutation."""
    with core_db_session.session() as session:
        row = (
            session.execute(
                text("SELECT * FROM registration_process WHERE id = :process_id"),
                {"process_id": process_id},
            )
            .mappings()
            .one()
        )
    return dict(row)


def _message_requests(
    core_db_session: DatabaseSession,
    registration_id: str,
) -> list[dict[str, Any]]:
    with core_db_session.session() as session:
        rows = session.execute(
            text(
                """
                SELECT id, status, type, params, params #>> '{}' AS registration_id
                FROM message_requests
                WHERE type = 'REGISTRATION_STATUS_GET'
                  AND params = CAST(:registration_id_json AS jsonb)
                ORDER BY created_date
                """
            ),
            {"registration_id_json": json.dumps(registration_id)},
        ).mappings()
        return [dict(row) for row in rows]


def _registration_post_count(core_db_session: DatabaseSession, registration_id: str) -> int:
    with core_db_session.session() as session:
        count = session.execute(
            text(
                """
                SELECT COUNT(*)
                FROM message_requests
                WHERE type = 'REGISTRATION_POST'
                  AND params::text LIKE :registration_id
                """
            ),
            {"registration_id": f"%{registration_id}%"},
        ).scalar_one()
    return int(count)


def _correlated_message_requests(
    core_db_session: DatabaseSession,
    correlation_ids: tuple[str, ...],
) -> list[dict[str, Any]]:
    """Return all message requests correlated with fixture-owned process identifiers."""
    requests_by_id: dict[str, dict[str, Any]] = {}
    with core_db_session.session() as session:
        for correlation_id in correlation_ids:
            rows = session.execute(
                text(
                    """
                    SELECT id, status, type, params::text AS params
                    FROM message_requests
                    WHERE params::text LIKE :correlation_id
                    """
                ),
                {"correlation_id": f"%{correlation_id}%"},
            ).mappings()
            for row in rows:
                request = dict(row)
                requests_by_id[str(request["id"])] = request
    return [requests_by_id[request_id] for request_id in sorted(requests_by_id)]


def _correlated_registration_post_count(
    core_db_session: DatabaseSession,
    correlation_ids: tuple[str, ...],
) -> int:
    return sum(_registration_post_count(core_db_session, correlation_id) for correlation_id in correlation_ids)


def _fixture_side_effect_snapshot(
    core_db_session: DatabaseSession,
    data: RegistrationStatusProcessData,
) -> FixtureSideEffectSnapshot:
    """Capture complete selected-process state and all correlated message artifacts."""
    return FixtureSideEffectSnapshot(
        processes=tuple(
            _fetch_registration_process_snapshot(core_db_session, process_id) for process_id in data.process_ids
        ),
        message_requests=tuple(_correlated_message_requests(core_db_session, data.correlation_ids)),
        registration_post_count=_correlated_registration_post_count(core_db_session, data.correlation_ids),
    )


def _assert_fixture_side_effects_unchanged(
    core_db_session: DatabaseSession,
    data: RegistrationStatusProcessData,
    snapshot: FixtureSideEffectSnapshot,
) -> None:
    """Rejected calls must preserve processes and create no correlated request artifacts."""
    assert _fixture_side_effect_snapshot(core_db_session, data) == snapshot


def _cleanup_registration_status_data(
    core_db_session: DatabaseSession,
    *,
    inns: tuple[str, ...],
    document_ids: tuple[str, ...],
    registration_ids: tuple[str, ...],
) -> None:
    """Delete only artifacts associated with data generated by this fixture."""
    for document_id in document_ids:
        _execute(
            core_db_session,
            "DELETE FROM message_requests WHERE params::text LIKE :document_id",
            {"document_id": f"%{document_id}%"},
        )
    for registration_id in registration_ids:
        _execute(
            core_db_session,
            "DELETE FROM message_requests WHERE params::text LIKE :registration_id",
            {"registration_id": f"%{registration_id}%"},
        )
    for inn in inns:
        _execute(
            core_db_session,
            "DELETE FROM process_history WHERE inn = :inn AND process_type = 'REGISTRATION'",
            {"inn": inn},
        )
    for document_id in document_ids:
        _execute(
            core_db_session,
            "DELETE FROM registration_process WHERE document_id = :document_id",
            {"document_id": document_id},
        )
    for inn in inns:
        _execute(core_db_session, "DELETE FROM profiles WHERE inn = :inn", {"inn": inn})


@pytest.fixture
def registration_status_process(
    request: pytest.FixtureRequest,
    core_db_session: DatabaseSession,
) -> Iterator[RegistrationStatusProcessData]:
    """Create and reliably remove isolated process data for one API scenario."""
    options = request.param if hasattr(request, "param") else {}
    primary_inn = _unique_inn()
    primary_document_id = str(uuid.uuid4())
    requested_registration_id = str(uuid.uuid4())
    replacement_registration_id = str(uuid.uuid4())
    stored_registration_id = requested_registration_id if options.get("stored_registration_id") else None
    status = str(options.get("status", "ERROR"))
    owned_inns = [primary_inn]
    owned_document_ids = [primary_document_id]
    secondary_inn = _unique_inn() if options.get("conflicting_registration_id") else None
    secondary_document_id = str(uuid.uuid4()) if secondary_inn is not None else None
    if secondary_inn is not None and secondary_document_id is not None:
        owned_inns.append(secondary_inn)
        owned_document_ids.append(secondary_document_id)

    try:
        _insert_profile(core_db_session, primary_inn)
        process_id = _insert_registration_process(
            core_db_session,
            inn=primary_inn,
            document_id=primary_document_id,
            registration_id=stored_registration_id,
            status=status,
        )
        process_ids = [process_id]
        if secondary_inn is not None and secondary_document_id is not None:
            _insert_profile(core_db_session, secondary_inn)
            process_ids.append(
                _insert_registration_process(
                    core_db_session,
                    inn=secondary_inn,
                    document_id=secondary_document_id,
                    registration_id=requested_registration_id,
                )
            )
        data = RegistrationStatusProcessData(
            process_id=process_id,
            inn=primary_inn,
            document_id=primary_document_id,
            registration_id=stored_registration_id,
            requested_registration_id=requested_registration_id,
            replacement_registration_id=replacement_registration_id,
            owned_inns=tuple(owned_inns),
            owned_document_ids=tuple(owned_document_ids),
            owned_registration_ids=(requested_registration_id, replacement_registration_id),
            process_ids=tuple(process_ids),
            correlation_ids=(*owned_document_ids, requested_registration_id, replacement_registration_id),
        )
        yield data
    finally:
        _cleanup_registration_status_data(
            core_db_session,
            inns=tuple(owned_inns),
            document_ids=tuple(owned_document_ids),
            registration_ids=(requested_registration_id, replacement_registration_id),
        )


@allure.feature("Registration")
@allure.story("Forced registration status request")
@pytest.mark.tooling
class TestForceRegistrationStatusRequest:
    """Contract tests for POST /force-get-registration-status-request."""

    @pytest.mark.parametrize(
        ("request_registration_id", "registration_status_process", "expected_source"),
        [
            (True, {"stored_registration_id": False}, "request"),
            (False, {"stored_registration_id": True}, "stored"),
            (False, {"stored_registration_id": False}, "document"),
        ],
        indirect=["registration_status_process"],
    )
    @pytest.mark.parametrize("selector", ["processId", "inn", "documentId"])
    def test_forces_status_request_with_selector_and_registration_id_priority(
        self,
        tooling_http_client: HttpClient,
        tooling_headers: dict[str, str],
        core_db_session: DatabaseSession,
        registration_status_process: RegistrationStatusProcessData,
        request_registration_id: bool,
        expected_source: str,
        selector: str,
    ) -> None:
        """A selector resolves a process and preserves registration-ID priority."""
        payload = {
            "processId": registration_status_process.process_id,
            "inn": registration_status_process.inn,
            "documentId": registration_status_process.document_id,
        }
        if request_registration_id:
            payload["registrationId"] = registration_status_process.requested_registration_id

        response = tooling_http_client.post(
            FORCE_REGISTRATION_STATUS_PATH,
            headers=tooling_headers,
            json={
                selector: payload[selector],
                **({"registrationId": payload["registrationId"]} if request_registration_id else {}),
            },
        )

        assert response.status_code == 200, response.text
        body = ForceRegistrationStatusResponse.model_validate(response.json())
        assert body.processId == registration_status_process.process_id
        assert body.inn == registration_status_process.inn
        assert body.documentId == registration_status_process.document_id
        assert body.messageId is not None
        assert body.status == "PROCESSING"
        assert body.stage == "REGISTRATION_STATUS_PROCESSING"
        expected_registration_id = (
            registration_status_process.requested_registration_id
            if expected_source == "request"
            else registration_status_process.registration_id
            if expected_source == "stored"
            else registration_status_process.document_id
        )
        assert body.registrationId == expected_registration_id

        process = _fetch_registration_process_contract(core_db_session, body.processId)
        assert process == {
            "id": body.processId,
            "inn": body.inn,
            "document_id": body.documentId,
            "registration_id": expected_registration_id,
            "status": "PROCESSING",
            "stage": "REGISTRATION_STATUS_PROCESSING",
            "refusal_to_accept": None,
            "success_violations": None,
        }
        status_requests = _message_requests(core_db_session, expected_registration_id)
        assert len(status_requests) == 1
        assert status_requests[0]["id"] == body.messageId
        assert status_requests[0]["status"] == "IN_PROGRESS"
        assert status_requests[0]["type"] == "REGISTRATION_STATUS_GET"
        assert status_requests[0]["registration_id"] == expected_registration_id
        assert _registration_post_count(core_db_session, expected_registration_id) == 0

    def test_rejects_request_without_selector(
        self,
        tooling_http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """At least one of processId, inn, or documentId is required."""
        response = tooling_http_client.post(
            FORCE_REGISTRATION_STATUS_PATH,
            headers=tooling_headers,
            json={},
        )

        _assert_error(response, 400, "BAD_REQUEST")

    def test_returns_not_found_for_unknown_process_id(
        self,
        tooling_http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """An unknown process selector must not create a request."""
        response = tooling_http_client.post(
            FORCE_REGISTRATION_STATUS_PATH,
            headers=tooling_headers,
            json={"processId": 9_223_372_036_854_775_000},
        )

        _assert_error(response, 404, "NOT_FOUND")

    @pytest.mark.parametrize(
        "registration_status_process",
        [{"status": "COMPLETED"}, {"status": "REJECT"}],
        indirect=True,
    )
    def test_rejects_terminal_registration_process(
        self,
        tooling_http_client: HttpClient,
        tooling_headers: dict[str, str],
        core_db_session: DatabaseSession,
        registration_status_process: RegistrationStatusProcessData,
    ) -> None:
        """Completed and rejected registration processes cannot be restarted."""
        snapshot = _fixture_side_effect_snapshot(core_db_session, registration_status_process)
        response = tooling_http_client.post(
            FORCE_REGISTRATION_STATUS_PATH,
            headers=tooling_headers,
            json={"processId": registration_status_process.process_id},
        )

        _assert_error(response, 409, "CONFLICT")
        _assert_fixture_side_effects_unchanged(
            core_db_session,
            registration_status_process,
            snapshot,
        )

    def test_rejects_mismatched_inn_for_process_selector(
        self,
        tooling_http_client: HttpClient,
        tooling_headers: dict[str, str],
        core_db_session: DatabaseSession,
        registration_status_process: RegistrationStatusProcessData,
    ) -> None:
        """A secondary selector must match the selected process."""
        snapshot = _fixture_side_effect_snapshot(core_db_session, registration_status_process)
        response = tooling_http_client.post(
            FORCE_REGISTRATION_STATUS_PATH,
            headers=tooling_headers,
            json={"processId": registration_status_process.process_id, "inn": "000000000000"},
        )

        _assert_error(response, 400, "BAD_REQUEST")
        _assert_fixture_side_effects_unchanged(
            core_db_session,
            registration_status_process,
            snapshot,
        )

    @pytest.mark.parametrize(
        "registration_status_process",
        [{"stored_registration_id": True}],
        indirect=True,
    )
    def test_rejects_explicit_registration_id_different_from_process_value(
        self,
        tooling_http_client: HttpClient,
        tooling_headers: dict[str, str],
        core_db_session: DatabaseSession,
        registration_status_process: RegistrationStatusProcessData,
    ) -> None:
        """An explicit ID cannot replace the registration ID already stored by the process."""
        snapshot = _fixture_side_effect_snapshot(core_db_session, registration_status_process)
        response = tooling_http_client.post(
            FORCE_REGISTRATION_STATUS_PATH,
            headers=tooling_headers,
            json={
                "processId": registration_status_process.process_id,
                "registrationId": registration_status_process.replacement_registration_id,
            },
        )

        _assert_error(response, 409, "CONFLICT")
        _assert_fixture_side_effects_unchanged(
            core_db_session,
            registration_status_process,
            snapshot,
        )

    @pytest.mark.parametrize(
        "registration_status_process",
        [{"conflicting_registration_id": True}],
        indirect=True,
    )
    def test_rejects_registration_id_owned_by_another_process(
        self,
        tooling_http_client: HttpClient,
        tooling_headers: dict[str, str],
        core_db_session: DatabaseSession,
        registration_status_process: RegistrationStatusProcessData,
    ) -> None:
        """An explicit registration ID cannot be reassigned from another process."""
        snapshot = _fixture_side_effect_snapshot(core_db_session, registration_status_process)
        response = tooling_http_client.post(
            FORCE_REGISTRATION_STATUS_PATH,
            headers=tooling_headers,
            json={
                "processId": registration_status_process.process_id,
                "registrationId": registration_status_process.requested_registration_id,
            },
        )

        _assert_error(response, 409, "CONFLICT")
        _assert_fixture_side_effects_unchanged(
            core_db_session,
            registration_status_process,
            snapshot,
        )

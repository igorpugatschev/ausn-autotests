"""Source-driven integration tests for ausn-core Kafka topics."""

from __future__ import annotations

import copy
import json
import os
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from typing import Protocol

import allure
import pytest
from sqlalchemy import text

from src.clients.database import DatabaseSession
from src.clients.kafka import KafkaCategorizerClient


DATA_DIR = Path(__file__).resolve().parents[2] / "data" / "kafka_topics"
WAIT_TIMEOUT_SECONDS = 45.0
POLL_INTERVAL_SECONDS = 1.0
MANAGED_KAFKA_ENV = "AUSN_QA_RUN_MANAGED_KAFKA"


@dataclass(frozen=True)
class TopicSpec:
    fixture: str
    input_topic: str
    input_type: str
    output_topic: str
    output_type: str
    declared_input_keys: tuple[str, ...]
    declared_output_keys: tuple[str, ...]
    optional_input_keys: tuple[str, ...] = ()
    optional_output_keys: tuple[str, ...] = ()
    output_enum_field: str | None = None
    allowed_output_values: tuple[str, ...] = ()
    acknowledgement_topic: str | None = None
    acknowledgement_type: str | None = None

    @property
    def required_input_keys(self) -> tuple[str, ...]:
        return tuple(key for key in self.declared_input_keys if key not in self.optional_input_keys)

    @property
    def required_output_keys(self) -> tuple[str, ...]:
        return tuple(key for key in self.declared_output_keys if key not in self.optional_output_keys)


TOPIC_SPECS = {
    "change_tax_regime": TopicSpec(
        fixture="ausn.change-tax-regime-in.json",
        input_topic="ausn.change-tax-regime-in",
        input_type="CHANGE_TAX_REGIME_REQUEST",
        output_topic="ausn.change-tax-regime-out",
        output_type="CHANGE_TAX_REGIME_STATUS",
        declared_input_keys=(
            "id",
            "inn",
            "ipInformation",
            "ulInformation",
            "updateRequestDate",
            "taxObject",
            "dateUpdateType",
        ),
        optional_input_keys=("ipInformation", "ulInformation"),
        declared_output_keys=("id", "status", "refusalToAccept"),
        optional_output_keys=("refusalToAccept",),
        output_enum_field="status",
        allowed_output_values=("IN_PROGRESS", "COMPLETED", "FAILED"),
    ),
    "unregistration": TopicSpec(
        fixture="ausn.unregistration-in.json",
        input_topic="ausn.unregistration-in",
        input_type="UNREGISTRATION",
        output_topic="ausn.unregistration-out",
        output_type="UNREGISTRATION_STATUS",
        declared_input_keys=(
            "inn",
            "id",
            "ulInformation",
            "ipInformation",
            "reason",
            "violationUnregistrationDate",
            "violationCodes",
            "usnRegister",
            "usnRequisites",
            "eshnRegister",
            "eshnRequisites",
        ),
        optional_input_keys=(
            "ulInformation",
            "ipInformation",
            "violationUnregistrationDate",
            "violationCodes",
            "usnRequisites",
            "eshnRequisites",
        ),
        declared_output_keys=("id", "status", "refusalToAccept"),
        optional_output_keys=("refusalToAccept",),
        output_enum_field="status",
        allowed_output_values=("INIT", "PROCESSING", "COMPLETED", "ERROR"),
    ),
    "unbind_partner": TopicSpec(
        fixture="ausn.unbind-partner-in.json",
        input_topic="ausn.unbind-partner-in",
        input_type="UNBIND_PARTNER_REQUEST",
        output_topic="ausn.unbind-partner-out",
        output_type="UNBIND_PARTNER_RESULT",
        declared_input_keys=("id", "inn"),
        declared_output_keys=("id", "result", "unregistrationTime", "message"),
        optional_output_keys=("unregistrationTime", "message"),
        output_enum_field="result",
        allowed_output_values=("COMPLETED", "FAILED"),
    ),
    "pit_report": TopicSpec(
        fixture="ausn.pit-report-in.json",
        input_topic="ausn.pit-report-in",
        input_type="PIT_REPORT",
        output_topic="ausn.pit-report-out",
        output_type="PIT_REPORT_RESULT",
        declared_input_keys=(
            "id",
            "lastModifiedDate",
            "bankOperationId",
            "paymentDate",
            "inn",
            "amount",
            "calculatedTaxAmount",
            "reorganizationInfo",
            "employees",
            "toBeAnnulled",
        ),
        optional_input_keys=("bankOperationId", "calculatedTaxAmount", "reorganizationInfo", "toBeAnnulled"),
        declared_output_keys=(
            "id",
            "inn",
            "pitReport",
            "requisites",
            "status",
            "statusChangedDate",
            "refusalToAccept",
            "calculationCompleted",
        ),
        optional_output_keys=(
            "requisites",
            "refusalToAccept",
            "statusChangedDate",
            "calculationCompleted",
        ),
        output_enum_field="status",
        allowed_output_values=("SUCCESS", "FAILED", "IN_PROGRESS", "PFR_FSS_SUCCESS", "PFR_FSS_FAILED"),
    ),
    "notifications_status": TopicSpec(
        fixture="ausn.notifications-status-in.json",
        input_topic="ausn.notifications-status-in",
        input_type="NOTIFICATIONS_STATUS_UPDATE",
        output_topic="ausn.notifications-status-out",
        output_type="NOTIFICATIONS_STATUS_RESPONSE",
        declared_input_keys=("notificationList",),
        declared_output_keys=("notificationList",),
    ),
    "operations_cancel": TopicSpec(
        fixture="ausn.operations-cancel-in.json",
        input_topic="ausn.operations-cancel-in",
        input_type="OPERATION_TO_CANCEL",
        output_topic="ausn.operations-cancel-out",
        output_type="OPERATION_TO_CANCEL_RESULT",
        declared_input_keys=("inn", "documentIds", "messageId"),
        optional_input_keys=("messageId",),
        declared_output_keys=("id", "inn", "statusCode", "statusMessage"),
        optional_output_keys=("statusMessage",),
        output_enum_field="statusCode",
        allowed_output_values=("COMPLETED", "NOT_FOUND", "FINAL_NOT_FOUND", "ALREADY_CANCELED", "FAILED"),
        acknowledgement_topic="ausn.event",
        acknowledgement_type="OPERATION_CANCEL_ACCEPTANCE",
    ),
    "cancel_document": TopicSpec(
        fixture="ausn.cancel-document-in.json",
        input_topic="ausn.cancel-document-in",
        input_type="CANCEL_DOCUMENT",
        output_topic="ausn.cancel-document-out",
        output_type="CANCEL_DOCUMENT_STATUS",
        declared_input_keys=("id", "type", "inn", "cancelRequestDate", "documentId"),
        declared_output_keys=("id", "type", "documentId", "status", "refusalToAccept"),
        optional_output_keys=("refusalToAccept",),
        output_enum_field="status",
        allowed_output_values=("PROCESSING", "COMPLETED", "ERROR"),
    ),
}
FAMILY_FIXTURES = {family: spec.fixture for family, spec in TOPIC_SPECS.items()}

OUTPUT_FIELD_TYPES: dict[str, dict[str, type[Any]]] = {
    "change_tax_regime": {"id": str, "status": str, "refusalToAccept": list},
    "unregistration": {"id": str, "status": str, "refusalToAccept": list},
    "unbind_partner": {"id": str, "result": str, "unregistrationTime": str, "message": str},
    "pit_report": {
        "id": str,
        "inn": str,
        "pitReport": dict,
        "requisites": dict,
        "status": str,
        "statusChangedDate": str,
        "refusalToAccept": list,
        "calculationCompleted": bool,
    },
    "notifications_status": {"notificationList": list},
    "operations_cancel": {"id": str, "inn": str, "statusCode": str, "statusMessage": str},
    "cancel_document": {
        "id": str,
        "type": str,
        "documentId": str,
        "status": str,
        "refusalToAccept": list,
    },
}


def validate_input_contract(family: str, body: dict[str, Any]) -> list[str]:
    spec = TOPIC_SPECS[family]
    missing = [key for key in spec.required_input_keys if key not in body]
    if missing:
        return [f"missing required field: {missing[0]}"]

    if family == "change_tax_regime" and body["dateUpdateType"] not in {"IMMEDIATELY", "NEXT_YEAR"}:
        return ["dateUpdateType must be IMMEDIATELY or NEXT_YEAR"]
    if family == "unregistration" and body["usnRegister"] == 1 and body["eshnRegister"] == 1:
        return ["usnRegister and eshnRegister cannot both equal 1"]
    if family == "notifications_status":
        allowed = {"UNACKNOWLEDGED", "ACKNOWLEDGED", "ARCHIVED"}
        for group in body["notificationList"]:
            for item in group.get("notificationInfoList", []):
                if item.get("status") not in allowed:
                    return ["notification status must be UNACKNOWLEDGED, ACKNOWLEDGED, or ARCHIVED"]
    if family == "cancel_document" and body["type"] not in {
        "REGISTRATION",
        "UNREGISTRATION",
        "CHANGE_TAX_REGIME",
    }:
        return ["type must be REGISTRATION, UNREGISTRATION, or CHANGE_TAX_REGIME"]
    return []


def load_family_cases(family: str) -> list[dict[str, Any]]:
    spec = TOPIC_SPECS[family]
    payload = json.loads((DATA_DIR / spec.fixture).read_text(encoding="utf-8"))
    if payload.get("metadata", {}).get("topic") != spec.input_topic:
        raise ValueError(f"{spec.fixture} must declare topic {spec.input_topic}")

    cases: list[dict[str, Any]] = payload["messages"]
    for case in cases:
        if case["message"].get("type") != spec.input_type:
            raise ValueError(f"{case['test_key']} must use message type {spec.input_type}")
    return cases


def _replace_env_placeholders(value: Any) -> Any:
    if isinstance(value, str) and value.startswith("${") and value.endswith("}"):
        env_name = value[2:-1]
        env_value = os.getenv(env_name)
        if not env_value:
            pytest.fail(f"Managed Kafka prerequisite requires environment variable {env_name}")
        return env_value
    if isinstance(value, dict):
        return {key: _replace_env_placeholders(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_replace_env_placeholders(item) for item in value]
    return value


def prepare_case_message(family: str, case: dict[str, Any]) -> dict[str, Any]:
    message = _replace_env_placeholders(copy.deepcopy(case["message"]))
    body = message["body"]
    unique_suffix = uuid.uuid4().hex

    if family in {"change_tax_regime", "unregistration", "unbind_partner", "pit_report", "cancel_document"}:
        body["id"] = f"qa-{family}-{unique_suffix}"
    elif family == "operations_cancel":
        body["messageId"] = f"qa-operations-cancel-{unique_suffix}"

    return message


def _correlation_ids(family: str, message: dict[str, Any]) -> list[str]:
    body = message["body"]
    if family == "notifications_status":
        return [item["id"] for group in body["notificationList"] for item in group.get("notificationInfoList", [])]
    if family == "operations_cancel":
        return list(body["documentIds"])
    return [body["id"]]


def _assert_output_contract(family: str, response: dict[str, Any], correlation_ids: list[str]) -> None:
    spec = TOPIC_SPECS[family]
    payload = response.get("value", response)
    if isinstance(payload, str):
        payload = json.loads(payload)
    assert isinstance(payload, dict)
    assert payload.get("type") == spec.output_type, (
        f"Expected message type {spec.output_type}, got {payload.get('type')!r}"
    )

    body = KafkaCategorizerClient.extract_message_body(response)
    missing = [key for key in spec.required_output_keys if key not in body]
    assert not missing, f"{spec.output_type} is missing required keys: {missing}"
    for field, expected_type in OUTPUT_FIELD_TYPES[family].items():
        value = body.get(field)
        if field in body and value is not None:
            assert isinstance(value, expected_type), (
                f"{spec.output_type}.{field} must be {expected_type.__name__}, got {type(value).__name__}"
            )
    actual_ids = KafkaCategorizerClient._iter_correlation_identifiers(body)
    assert set(actual_ids) & set(correlation_ids), (
        f"Response is not correlated: expected one of {correlation_ids}, got {actual_ids}"
    )
    if spec.output_enum_field:
        actual_value = body[spec.output_enum_field]
        assert actual_value in spec.allowed_output_values, (
            f"Invalid {spec.output_enum_field}={actual_value!r}; expected one of {spec.allowed_output_values}"
        )


def _assert_operation_cancel_acknowledgement(
    response: dict[str, Any],
    correlation_ids: list[str],
) -> None:
    payload = response.get("value", response)
    if isinstance(payload, str):
        payload = json.loads(payload)
    assert isinstance(payload, dict)
    assert payload.get("type") == "OPERATION_CANCEL_ACCEPTANCE"

    body = KafkaCategorizerClient.extract_message_body(response)
    assert body.get("eventType") == "OPERATION_CANCEL_ACCEPTANCE"
    assert isinstance(body.get("timestamp"), str), "acceptance.timestamp must be str"
    meta = body.get("meta")
    assert meta is None or isinstance(meta, dict), "acceptance.meta must be dict or null"
    if isinstance(meta, dict):
        assert isinstance(meta.get("messageId"), str), "acceptance.meta.messageId must be str"

    acceptance_payload = body.get("payload")
    assert isinstance(acceptance_payload, dict), "acceptance.payload must be dict"
    for field in ("messageId", "operationId", "inn"):
        assert isinstance(acceptance_payload.get(field), str), f"acceptance.payload.{field} must be str"
    assert isinstance(acceptance_payload.get("delivered"), bool), "acceptance.payload.delivered must be bool"
    reason = acceptance_payload.get("reason")
    assert reason is None or isinstance(reason, dict), "acceptance.payload.reason must be dict or null"
    if isinstance(reason, dict):
        assert isinstance(reason.get("code"), str), "acceptance.payload.reason.code must be str"
        assert isinstance(reason.get("description"), str), "acceptance.payload.reason.description must be str"
    assert acceptance_payload["operationId"] in correlation_ids, (
        f"Acceptance is not correlated: expected one of {correlation_ids}, got {acceptance_payload['operationId']!r}"
    )


def _execute_output_case(kafka_client: KafkaCategorizerClient, family: str, case: dict[str, Any]) -> None:
    spec = TOPIC_SPECS[family]
    message = prepare_case_message(family, case)
    correlation_ids = _correlation_ids(family, message)
    send_result = kafka_client.send_operation(topic=spec.input_topic, message=message)
    assert send_result.get("offset") is not None

    if spec.acknowledgement_topic:
        acknowledgement = kafka_client.wait_for_topic_message(
            topic=spec.acknowledgement_topic,
            correlation_ids=correlation_ids,
            timeout=WAIT_TIMEOUT_SECONDS,
        )
        assert acknowledgement is not None, f"No correlated {spec.acknowledgement_type} in {spec.acknowledgement_topic}"
        _assert_operation_cancel_acknowledgement(acknowledgement, correlation_ids)

    response = kafka_client.wait_for_topic_message(
        topic=spec.output_topic,
        correlation_ids=correlation_ids,
        timeout=WAIT_TIMEOUT_SECONDS,
    )
    assert response is not None, f"No correlated {spec.output_type} in {spec.output_topic}"
    _assert_output_contract(family, response, correlation_ids)


def _wait_for_change_process(core_db_session: DatabaseSession, outer_id: str) -> dict[str, Any]:
    query = text(
        """
        SELECT outer_id, status, request_id
        FROM change_tax_regime_process
        WHERE outer_id = :outer_id
        """
    )
    deadline = time.monotonic() + WAIT_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        with core_db_session.session() as session:
            row = session.execute(query, {"outer_id": outer_id}).mappings().first()
        if row is not None:
            return dict(row)
        time.sleep(POLL_INTERVAL_SECONDS)
    pytest.fail(f"change_tax_regime_process was not created for outer_id={outer_id}")


class _KafkaHealthClient(Protocol):
    def health_check(self) -> bool: ...

    def close(self) -> None: ...


def _require_kafka_health(client: _KafkaHealthClient) -> None:
    if not client.health_check():
        client.close()
        pytest.fail("Redpanda Console API is unavailable")


@pytest.fixture(scope="module")
def kafka_client() -> KafkaCategorizerClient:
    client = KafkaCategorizerClient(
        redpanda_url="http://127.0.0.1:8090",
        timeout=30.0,
        max_retries=10,
        poll_interval=2.0,
    )
    _require_kafka_health(client)
    try:
        yield client
    finally:
        client.close()


@pytest.fixture
def managed_kafka_prerequisite() -> None:
    if os.getenv(MANAGED_KAFKA_ENV, "").lower() != "true":
        pytest.skip(
            f"Requires owned Kafka/DB prerequisite; opt in with {MANAGED_KAFKA_ENV}=true and managed IDs",
        )


CHANGE_DB_CASES = [case for case in load_family_cases("change_tax_regime") if case["case_mode"] == "live_db"]
PIT_LIVE_CASES = [case for case in load_family_cases("pit_report") if case["case_mode"] == "live_output"]


@allure.feature("Kafka Integration")
@allure.story("Change Tax Regime Topic")
@pytest.mark.kafka
@pytest.mark.integration
class TestChangeTaxRegime:
    @pytest.mark.parametrize("case", CHANGE_DB_CASES, ids=lambda case: case["test_key"])
    def test_change_tax_regime_creates_process(
        self,
        kafka_client: KafkaCategorizerClient,
        core_db_session: DatabaseSession,
        case: dict[str, Any],
    ) -> None:
        message = prepare_case_message("change_tax_regime", case)
        outer_id = message["body"]["id"]
        send_result = kafka_client.send_operation(
            topic=TOPIC_SPECS["change_tax_regime"].input_topic,
            message=message,
        )
        assert send_result.get("offset") is not None

        process = _wait_for_change_process(core_db_session, outer_id)
        assert process["outer_id"] == outer_id
        assert process["status"] in {"INIT", "PROCESSING", "REJECT", "COMPLETED", "ERROR"}


@allure.feature("Kafka Integration")
@allure.story("PIT Report Topic")
@pytest.mark.kafka
@pytest.mark.integration
class TestPitReport:
    @pytest.mark.parametrize("case", PIT_LIVE_CASES, ids=lambda case: case["test_key"])
    def test_pit_report_output(self, kafka_client: KafkaCategorizerClient, case: dict[str, Any]) -> None:
        _execute_output_case(kafka_client, "pit_report", case)


MANAGED_FAMILIES = (
    "unregistration",
    "unbind_partner",
    "notifications_status",
    "operations_cancel",
    "cancel_document",
)
MANAGED_CASES = [
    (family, case)
    for family in MANAGED_FAMILIES
    for case in load_family_cases(family)
    if case["case_mode"] == "managed_output"
]


@allure.feature("Kafka Integration")
@allure.story("Managed prerequisite topic scenarios")
@pytest.mark.kafka
@pytest.mark.integration
@pytest.mark.managed_kafka_prerequisite
class TestManagedKafkaPrerequisites:
    @pytest.mark.parametrize(
        ("family", "case"),
        MANAGED_CASES,
        ids=[case["test_key"] for _, case in MANAGED_CASES],
    )
    def test_managed_output(
        self,
        kafka_client: KafkaCategorizerClient,
        managed_kafka_prerequisite: None,
        family: str,
        case: dict[str, Any],
    ) -> None:
        _execute_output_case(kafka_client, family, case)


@allure.feature("Kafka Integration")
@allure.story("Smoke Test")
@pytest.mark.kafka
@pytest.mark.smoke
class TestKafkaTopicsSmoke:
    def test_all_topics_accessible(self, kafka_client: KafkaCategorizerClient) -> None:
        topics = kafka_client.list_topics()
        required_topics = {
            topic for spec in TOPIC_SPECS.values() for topic in (spec.input_topic, spec.output_topic)
        } | {"ausn.event"}

        missing = sorted(required_topics - set(topics))
        assert not missing, f"Required topics are missing: {missing}"

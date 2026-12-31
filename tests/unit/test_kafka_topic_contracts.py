from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from tests.kafka.topics import test_topics_integration as topics


DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "kafka_topics"
MIRROR_DIR = Path(__file__).resolve().parents[2] / "data" / "kafka_topics"
FIXTURE_FILES = tuple(spec.fixture for spec in topics.TOPIC_SPECS.values())


def _response(message_type: str, body: dict[str, Any]) -> dict[str, Any]:
    return {"value": {"type": message_type, "body": body}}


@pytest.mark.parametrize(
    ("family", "response", "correlation_id"),
    [
        (
            "change_tax_regime",
            _response("CHANGE_TAX_REGIME_STATUS", {"id": "change-1", "status": "IN_PROGRESS"}),
            "change-1",
        ),
        (
            "unregistration",
            _response("UNREGISTRATION_STATUS", {"id": "unregistration-1", "status": "PROCESSING"}),
            "unregistration-1",
        ),
        (
            "unbind_partner",
            _response("UNBIND_PARTNER_RESULT", {"id": "unbind-1", "result": "COMPLETED"}),
            "unbind-1",
        ),
        (
            "pit_report",
            _response(
                "PIT_REPORT_RESULT",
                {"id": "pit-1", "inn": "900000000031", "pitReport": {}, "status": "SUCCESS"},
            ),
            "pit-1",
        ),
        (
            "notifications_status",
            _response(
                "NOTIFICATIONS_STATUS_RESPONSE",
                {"notificationList": [{"notificationInfoList": [{"id": "notification-1"}]}]},
            ),
            "notification-1",
        ),
        (
            "operations_cancel",
            _response(
                "OPERATION_TO_CANCEL_RESULT",
                {"id": "document-1", "inn": "900000000031", "statusCode": "COMPLETED"},
            ),
            "document-1",
        ),
        (
            "cancel_document",
            _response(
                "CANCEL_DOCUMENT_STATUS",
                {"id": "cancel-1", "type": "REGISTRATION", "documentId": "document-1", "status": "PROCESSING"},
            ),
            "cancel-1",
        ),
    ],
)
def test_output_contract_accepts_valid_payload_with_omitted_nullable_fields(
    family: str,
    response: dict[str, Any],
    correlation_id: str,
) -> None:
    topics._assert_output_contract(family, response, [correlation_id])


def test_pit_output_accepts_present_nullable_fields() -> None:
    response = _response(
        "PIT_REPORT_RESULT",
        {
            "id": "pit-2",
            "inn": "900000000031",
            "pitReport": {},
            "status": "IN_PROGRESS",
            "requisites": None,
            "refusalToAccept": None,
            "statusChangedDate": None,
            "calculationCompleted": None,
        },
    )

    topics._assert_output_contract("pit_report", response, ["pit-2"])


@pytest.mark.parametrize("missing_key", ["id", "inn", "pitReport", "status"])
def test_pit_output_rejects_missing_wire_required_key(missing_key: str) -> None:
    body = {"id": "pit-3", "inn": "900000000031", "pitReport": {}, "status": "SUCCESS"}
    del body[missing_key]

    with pytest.raises(AssertionError, match=missing_key):
        topics._assert_output_contract("pit_report", _response("PIT_REPORT_RESULT", body), ["pit-3"])


def test_output_contract_rejects_invalid_enum() -> None:
    response = _response("PIT_REPORT_RESULT", {"id": "pit-4", "inn": "900000000031", "pitReport": {}, "status": "DONE"})

    with pytest.raises(AssertionError, match="status"):
        topics._assert_output_contract("pit_report", response, ["pit-4"])


def test_output_contract_rejects_wrong_message_type() -> None:
    response = _response(
        "UNREGISTRATION_STATUS", {"id": "pit-5", "inn": "900000000031", "pitReport": {}, "status": "SUCCESS"}
    )

    with pytest.raises(AssertionError, match="PIT_REPORT_RESULT"):
        topics._assert_output_contract("pit_report", response, ["pit-5"])


def test_output_contract_rejects_uncorrelated_payload() -> None:
    response = _response("UNBIND_PARTNER_RESULT", {"id": "actual-id", "result": "FAILED"})

    with pytest.raises(AssertionError, match="not correlated"):
        topics._assert_output_contract("unbind_partner", response, ["expected-id"])


@pytest.mark.parametrize(
    ("family", "body", "field"),
    [
        ("change_tax_regime", {"id": 123, "status": "COMPLETED"}, "id"),
        ("unregistration", {"id": "unregistration-1", "status": "COMPLETED", "refusalToAccept": {}}, "refusalToAccept"),
        ("unbind_partner", {"id": "unbind-1", "result": "FAILED", "message": {}}, "message"),
        (
            "pit_report",
            {"id": "pit-1", "inn": 123, "pitReport": {}, "status": "SUCCESS"},
            "inn",
        ),
        (
            "pit_report",
            {"id": "pit-1", "inn": "900000000031", "pitReport": [], "status": "SUCCESS"},
            "pitReport",
        ),
        (
            "pit_report",
            {
                "id": "pit-1",
                "inn": "900000000031",
                "pitReport": {},
                "status": "SUCCESS",
                "calculationCompleted": "yes",
            },
            "calculationCompleted",
        ),
        ("notifications_status", {"notificationList": {}}, "notificationList"),
        (
            "operations_cancel",
            {"id": "document-1", "inn": "900000000031", "statusCode": "FAILED", "statusMessage": {}},
            "statusMessage",
        ),
        (
            "cancel_document",
            {"id": "cancel-1", "type": "REGISTRATION", "documentId": 123, "status": "COMPLETED"},
            "documentId",
        ),
    ],
)
def test_output_contract_rejects_wrong_field_type(family: str, body: dict[str, Any], field: str) -> None:
    correlation_id = str(body.get("id", "notification-1"))
    response = _response(topics.TOPIC_SPECS[family].output_type, body)

    with pytest.raises(AssertionError, match=field):
        topics._assert_output_contract(family, response, [correlation_id])


@pytest.mark.parametrize(
    ("family", "body"),
    [
        (
            "change_tax_regime",
            {
                "id": "change-1",
                "inn": "900000000031",
                "updateRequestDate": "2026-07-14T00:00:00Z",
                "taxObject": "INCOME",
                "dateUpdateType": "NEXT_YEAR",
            },
        ),
        (
            "unregistration",
            {
                "inn": "900000000031",
                "id": "unregistration-1",
                "reason": "2",
                "usnRegister": 0,
                "eshnRegister": 0,
            },
        ),
        (
            "pit_report",
            {
                "id": "pit-1",
                "lastModifiedDate": "2026-07-14T00:00:00Z",
                "paymentDate": "2026-07-14",
                "inn": "900000000031",
                "amount": 1000,
                "employees": [],
            },
        ),
        ("operations_cancel", {"inn": "900000000031", "documentIds": ["document-1"]}),
    ],
)
def test_input_contract_accepts_omitted_nullable_or_defaulted_fields(family: str, body: dict[str, Any]) -> None:
    assert topics.validate_input_contract(family, body) == []


@pytest.mark.parametrize(
    ("family", "body", "expected_error"),
    [
        (
            "change_tax_regime",
            {
                "id": "change-2",
                "inn": "900000000031",
                "updateRequestDate": "2026-07-14T00:00:00Z",
                "taxObject": "INCOME",
            },
            "missing required field: dateUpdateType",
        ),
        (
            "unregistration",
            {"inn": "900000000031", "id": "unregistration-2", "usnRegister": 0, "eshnRegister": 0},
            "missing required field: reason",
        ),
        (
            "pit_report",
            {
                "id": "pit-2",
                "lastModifiedDate": "2026-07-14T00:00:00Z",
                "paymentDate": "2026-07-14",
                "inn": "900000000031",
                "employees": [],
            },
            "missing required field: amount",
        ),
    ],
)
def test_input_contract_rejects_missing_required_field(
    family: str,
    body: dict[str, Any],
    expected_error: str,
) -> None:
    assert topics.validate_input_contract(family, body) == [expected_error]


def test_input_contract_rejects_invalid_notification_status() -> None:
    body = {
        "notificationList": [
            {"inn": "900000000031", "notificationInfoList": [{"id": "notification-1", "status": "READ"}]},
        ],
    }

    assert topics.validate_input_contract("notifications_status", body) == [
        "notification status must be UNACKNOWLEDGED, ACKNOWLEDGED, or ARCHIVED",
    ]


def test_operation_cancel_acknowledgement_uses_acceptance_topic() -> None:
    spec = topics.TOPIC_SPECS["operations_cancel"]

    assert spec.acknowledgement_topic == "ausn.event"
    assert spec.acknowledgement_type == "OPERATION_CANCEL_ACCEPTANCE"
    assert spec.output_topic == "ausn.operations-cancel-out"


def test_operation_cancel_managed_case_validates_acceptance_before_final_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    case = {
        "message": {
            "type": "OPERATION_TO_CANCEL",
            "body": {
                "inn": "900000000031",
                "documentIds": ["document-1"],
                "messageId": "request-1",
            },
        },
    }
    acknowledgement = _response(
        "OPERATION_CANCEL_ACCEPTANCE",
        {
            "eventType": "OPERATION_CANCEL_ACCEPTANCE",
            "timestamp": "2026-07-14T00:00:00Z",
            "meta": {"messageId": "request-1"},
            "payload": {
                "messageId": "request-1",
                "operationId": "document-1",
                "inn": "900000000031",
                "delivered": True,
            },
        },
    )
    final = _response(
        "OPERATION_TO_CANCEL_RESULT",
        {"id": "document-1", "inn": "900000000031", "statusCode": "COMPLETED"},
    )

    class FakeKafkaClient:
        def __init__(self) -> None:
            self.waited_topics: list[str] = []

        def send_operation(self, *, topic: str, message: dict[str, Any]) -> dict[str, int]:
            assert topic == "ausn.operations-cancel-in"
            return {"offset": 1}

        def wait_for_topic_message(
            self,
            *,
            topic: str,
            correlation_ids: list[str],
            timeout: float,
        ) -> dict[str, Any]:
            assert correlation_ids == ["document-1"]
            assert timeout == topics.WAIT_TIMEOUT_SECONDS
            self.waited_topics.append(topic)
            return acknowledgement if topic == "ausn.event" else final

    monkeypatch.setattr(topics, "prepare_case_message", lambda _family, _case: copy.deepcopy(case["message"]))
    client = FakeKafkaClient()

    topics._execute_output_case(client, "operations_cancel", case)

    assert client.waited_topics == ["ausn.event", "ausn.operations-cancel-out"]


def test_kafka_health_outage_fails_suite() -> None:
    class UnhealthyClient:
        closed = False

        def __init__(self, **_: Any) -> None:
            pass

        def health_check(self) -> bool:
            return False

        def close(self) -> None:
            self.closed = True

    client = UnhealthyClient()
    with pytest.raises(pytest.fail.Exception, match="Redpanda Console API is unavailable"):
        topics._require_kafka_health(client)
    assert client.closed


@pytest.mark.parametrize("family", topics.TOPIC_SPECS)
def test_fixture_cases_are_classified_and_validated(family: str) -> None:
    cases = topics.load_family_cases(family)

    assert cases
    for case in cases:
        assert case["case_mode"] in {"live_db", "live_output", "managed_output", "contract_invalid"}
        errors = topics.validate_input_contract(family, case["message"]["body"])
        if case["case_mode"] == "contract_invalid":
            assert errors == [case["expected_validation_error"]]
        else:
            assert errors == []


def test_preparation_changes_only_request_identifiers(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AUSN_QA_MANAGED_INN", "900000000031")
    monkeypatch.setenv("AUSN_QA_MANAGED_NOTIFICATION_ID", "notification-owned-1")
    monkeypatch.setenv("AUSN_QA_MANAGED_DOCUMENT_ID", "document-owned-1")
    cases = {
        family: copy.deepcopy(topics.load_family_cases(family)[0])
        for family in ("notifications_status", "operations_cancel", "cancel_document")
    }

    notification = topics.prepare_case_message("notifications_status", cases["notifications_status"])
    operation = topics.prepare_case_message("operations_cancel", cases["operations_cancel"])
    cancellation = topics.prepare_case_message("cancel_document", cases["cancel_document"])

    notification_info = notification["body"]["notificationList"][0]["notificationInfoList"][0]
    assert notification_info["id"] == "notification-owned-1"
    assert operation["body"]["documentIds"] == ["document-owned-1"]
    assert cancellation["body"]["documentId"] == "document-owned-1"
    assert operation["body"]["messageId"] != cases["operations_cancel"]["message"]["body"]["messageId"]
    assert cancellation["body"]["id"] != cases["cancel_document"]["message"]["body"]["id"]


@pytest.mark.parametrize("file_name", FIXTURE_FILES)
def test_fixture_mirrors_are_identical_and_valid_json(file_name: str) -> None:
    test_copy = DATA_DIR / file_name
    mirror_copy = MIRROR_DIR / file_name

    assert test_copy.read_bytes() == mirror_copy.read_bytes()
    json.loads(test_copy.read_text(encoding="utf-8"))

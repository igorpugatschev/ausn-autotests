"""Unit tests for the Kafka categorizer client and fixtures."""

import base64
import json
import struct
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from src.clients.kafka import KafkaCategorizerClient
from src.config.settings import settings
from src.models.categorizer import OperationBody
from src.models.categorizer import OperationMessage
from tests.kafka.topics import test_topics_integration as topics_module


TOPICS_FIXTURES_DIR = Path(__file__).resolve().parents[1] / "data" / "kafka_topics"


class _FakeRow:
    def __init__(self, mapping: dict[str, Any]) -> None:
        self._mapping = mapping


class _FakeResult:
    def __init__(self, row: dict[str, Any] | None) -> None:
        self._row = None if row is None else _FakeRow(row)

    def fetchone(self) -> _FakeRow | None:
        return self._row


class _FakeSession:
    def __init__(self, rows: list[dict[str, Any] | None]) -> None:
        self._rows = list(rows)

    def execute(self, *_args: Any, **_kwargs: Any) -> _FakeResult:
        if not self._rows:
            raise AssertionError("Unexpected execute() call in fake session")
        return _FakeResult(self._rows.pop(0))


class _FakeDatabase:
    def __init__(self, rows: list[dict[str, Any] | None]) -> None:
        self._rows = rows

    @contextmanager
    def session(self) -> Iterator[_FakeSession]:
        yield _FakeSession(list(self._rows))


class _CloseRecorder:
    def __init__(self, events: list[str], name: str, *, exc: Exception | None = None) -> None:
        self._events = events
        self._name = name
        self._exc = exc
        self.calls = 0

    def close(self) -> None:
        self.calls += 1
        self._events.append(self._name)
        if self._exc is not None:
            raise self._exc


def _load_topic_fixture(file_name: str) -> dict[str, Any]:
    return json.loads((TOPICS_FIXTURES_DIR / file_name).read_text(encoding="utf-8"))


@pytest.mark.parametrize(
    ("payload", "expected"),
    [
        ({"topics": [{"topicName": "topic-a"}, {"topicName": "topic-b"}]}, ["topic-a", "topic-b"]),
        ([{"topic": {"name": "topic-a"}}, {"name": "topic-b"}], ["topic-a", "topic-b"]),
    ],
)
def test_extract_topic_names_supports_redpanda_api_shapes(payload: Any, expected: list[str]) -> None:
    assert KafkaCategorizerClient.extract_topic_names(payload) == expected


def _connect_frame(payload: dict[str, Any], *, flags: int = 0) -> bytes:
    encoded = json.dumps(payload).encode("utf-8")
    return struct.pack(">BI", flags, len(encoded)) + encoded


def test_read_messages_uses_connect_framing_and_decodes_payload() -> None:
    message = {"type": "TEST_EVENT", "body": {"id": "message-id"}}
    original_payload = base64.b64encode(json.dumps(message).encode("utf-8")).decode("ascii")
    response_content = b"".join(
        [
            _connect_frame({"phase": {"phase": "Get Partitions"}}),
            _connect_frame(
                {
                    "data": {
                        "offset": "42",
                        "value": {
                            "originalPayload": original_payload,
                            "encoding": "PAYLOAD_ENCODING_JSON",
                        },
                    },
                }
            ),
            _connect_frame({}, flags=0x02),
        ]
    )
    sent: dict[str, Any] = {}

    class _Response:
        content = response_content

        @staticmethod
        def raise_for_status() -> None:
            return None

    class _HttpClient:
        def post(self, **kwargs: Any) -> _Response:
            sent.update(kwargs)
            return _Response()

    client = KafkaCategorizerClient.__new__(KafkaCategorizerClient)
    client.client = _HttpClient()

    messages = client.read_messages(topic="topic-out", max_results=7)

    assert sent["headers"] == {
        "Content-Type": "application/connect+json",
        "connect-protocol-version": "1",
    }
    request_content = sent["content"]
    assert request_content[0] == 0
    request_size = struct.unpack(">I", request_content[1:5])[0]
    request_payload = json.loads(request_content[5 : 5 + request_size])
    assert request_payload["topic"] == "topic-out"
    assert request_payload["maxResults"] == 7
    assert messages == [{"offset": "42", "value": message}]


def test_send_operation_can_publish_to_explicit_partition() -> None:
    sent: dict[str, Any] = {}

    class _Response:
        @staticmethod
        def raise_for_status() -> None:
            return None

        @staticmethod
        def json() -> dict[str, Any]:
            return {"partitionId": 3, "offset": "42"}

    class _HttpClient:
        def post(self, **kwargs: Any) -> _Response:
            sent.update(kwargs)
            return _Response()

    client = KafkaCategorizerClient.__new__(KafkaCategorizerClient)
    client.client = _HttpClient()
    client._pending_operations = set()

    result = client.send_operation({"type": "TEST", "body": {"id": "target"}}, partition_id=3)

    assert sent["json"]["partitionId"] == 3
    assert result == {"partitionId": 3, "offset": "42"}


def test_decode_list_messages_response_raises_for_connect_rpc_error() -> None:
    response_content = _connect_frame(
        {"error": {"code": "unavailable", "message": "broker unavailable"}},
        flags=0x02,
    )

    with pytest.raises(RuntimeError, match=r"unavailable.*broker unavailable"):
        KafkaCategorizerClient._decode_list_messages_response(response_content)


def test_decode_list_messages_response_requires_terminal_frame() -> None:
    response_content = _connect_frame({"phase": {"phase": "Get Partitions"}})

    with pytest.raises(ValueError, match="terminal"):
        KafkaCategorizerClient._decode_list_messages_response(response_content)


def test_decode_list_messages_response_keeps_binary_payload_without_losing_batch() -> None:
    valid_message = {"type": "TEST_EVENT", "body": {"id": "valid-id"}}
    binary_value = {
        "originalPayload": base64.b64encode(b"\xff").decode("ascii"),
        "encoding": "PAYLOAD_ENCODING_BINARY",
    }
    valid_value = {
        "originalPayload": base64.b64encode(json.dumps(valid_message).encode("utf-8")).decode("ascii"),
        "encoding": "PAYLOAD_ENCODING_JSON",
    }
    response_content = b"".join(
        [
            _connect_frame({"data": {"offset": "1", "value": binary_value}}),
            _connect_frame({"data": {"offset": "2", "value": valid_value}}),
            _connect_frame({}, flags=0x02),
        ]
    )

    messages = KafkaCategorizerClient._decode_list_messages_response(response_content)

    assert messages == [
        {"offset": "1", "value": binary_value},
        {"offset": "2", "value": valid_message},
    ]


def test_operation_identity_candidates_include_all_body_identifiers() -> None:
    message = OperationMessage(
        body=OperationBody(
            id="body-id",
            traceId="trace-id",
            inn="900000000031",
            amount=100.0,
            cashFlowDirection="OUTGOING",
            accountNumber="40802810000870003498",
            currencyCode="RUB",
            paymentPurpose="Перевод между собственными счетами",
            operationDocId="doc-id",
            operationIdempotencyKey="idem-id",
        ),
    )

    assert KafkaCategorizerClient._operation_identity_candidates(message) == [
        "body-id",
        "trace-id",
        "doc-id",
        "idem-id",
    ]


def test_kafka_client_uses_settings_database_names(monkeypatch: pytest.MonkeyPatch) -> None:
    databases: list[str] = []
    monkeypatch.setattr(settings, "db_name_core", "core-from-settings")
    monkeypatch.setattr(settings, "db_name_front", "front-from-settings")

    class _DummyHttpClient:
        def close(self) -> None:
            return None

    class _DummyDatabase:
        def close(self) -> None:
            return None

    def _fake_database_session(*, database: str, **_kwargs: Any) -> object:
        databases.append(database)
        return _DummyDatabase()

    monkeypatch.setattr("src.clients.kafka.httpx.Client", lambda **_kwargs: _DummyHttpClient())
    monkeypatch.setattr("src.clients.kafka.DatabaseSession", _fake_database_session)

    client = KafkaCategorizerClient()

    assert databases == [settings.db_name_core, settings.db_name_front]
    client.close()


def test_close_closes_kafka_and_both_databases() -> None:
    client = KafkaCategorizerClient.__new__(KafkaCategorizerClient)
    events: list[str] = []
    client.client = _CloseRecorder(events, "kafka")
    client._db = _CloseRecorder(events, "core-db")
    client._front_db = _CloseRecorder(events, "front-db")

    client.close()

    assert events == ["kafka", "core-db", "front-db"]


def test_close_continues_cleanup_when_kafka_close_raises() -> None:
    client = KafkaCategorizerClient.__new__(KafkaCategorizerClient)
    events: list[str] = []
    client.client = _CloseRecorder(events, "kafka", exc=RuntimeError("boom"))
    client._db = _CloseRecorder(events, "core-db")
    client._front_db = _CloseRecorder(events, "front-db")

    with pytest.raises(RuntimeError, match="boom"):
        client.close()

    assert events == ["kafka", "core-db", "front-db"]


def test_close_failure_still_makes_repeated_close_a_noop() -> None:
    client = KafkaCategorizerClient.__new__(KafkaCategorizerClient)
    events: list[str] = []
    kafka = _CloseRecorder(events, "kafka", exc=RuntimeError("boom"))
    core_db = _CloseRecorder(events, "core-db")
    front_db = _CloseRecorder(events, "front-db")
    client.client = kafka
    client._db = core_db
    client._front_db = front_db

    with pytest.raises(RuntimeError, match="boom"):
        client.close()
    client.close()

    assert kafka.calls == 1
    assert core_db.calls == 1
    assert front_db.calls == 1


def test_close_is_idempotent() -> None:
    client = KafkaCategorizerClient.__new__(KafkaCategorizerClient)
    events: list[str] = []
    kafka = _CloseRecorder(events, "kafka")
    core_db = _CloseRecorder(events, "core-db")
    front_db = _CloseRecorder(events, "front-db")
    client.client = kafka
    client._db = core_db
    client._front_db = front_db

    client.close()
    client.close()

    assert kafka.calls == 1
    assert core_db.calls == 1
    assert front_db.calls == 1


def test_operation_identity_candidates_deduplicate_preserving_order() -> None:
    message = OperationMessage(
        body=OperationBody(
            id="same-id",
            traceId="trace-id",
            inn="900000000031",
            amount=100.0,
            cashFlowDirection="OUTGOING",
            accountNumber="40802810000870003498",
            operationDocId="same-id",
            operationIdempotencyKey="trace-id",
        ),
    )

    assert KafkaCategorizerClient._operation_identity_candidates(message) == [
        "same-id",
        "trace-id",
    ]


def test_operation_identity_candidates_accept_dict_message_body() -> None:
    message = {
        "body": {
            "id": "body-id",
            "traceId": "trace-id",
            "operationDocId": "doc-id",
            "operationIdempotencyKey": "idem-id",
        },
    }

    assert KafkaCategorizerClient._operation_identity_candidates(message) == [
        "body-id",
        "trace-id",
        "doc-id",
        "idem-id",
    ]


def test_front_module_result_does_not_invent_rule_name() -> None:
    row = {
        "trace_id": "trace-id",
        "operation_id": "operation-id",
        "status": "OK",
        "markup_items": [
            {
                "tax_base_code": "5",
                "category_code": None,
                "tax_base_amount": 12000.0,
                "foreign_currency_amount": None,
            },
        ],
    }

    result = KafkaCategorizerClient._front_module_result_from_row(
        row=row,
        operation_ids=[],
    )

    assert result == {
        "found": True,
        "ruleName": None,
        "ruleNameSource": None,
        "source": "front-module",
        "status": "OK",
        "markupItems": [
            {
                "taxBaseCode": "5",
                "categoryCode": None,
                "taxBaseAmount": 12000.0,
                "foreignCurrencyAmount": None,
            },
        ],
        "operationId": "operation-id",
    }


def test_find_categorized_result_does_not_return_invented_rule_from_front_module(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = KafkaCategorizerClient.__new__(KafkaCategorizerClient)
    client.max_retries = 1
    client.poll_interval = 0.1
    client._db = _FakeDatabase(rows=[None])
    client._front_db = _FakeDatabase(
        rows=[
            {
                "trace_id": "trace-id",
                "operation_id": "operation-id",
                "status": "OK",
                "markup_items": [
                    {
                        "taxBaseCode": "17",
                        "categoryCode": None,
                        "taxBaseAmount": 3300.0,
                        "foreignCurrencyAmount": None,
                    },
                ],
            },
        ],
    )
    monkeypatch.setattr("src.clients.kafka.time.sleep", lambda *_args: None)

    result = client.find_categorized_result(
        operation_id=["operation-id", "trace-id"],
        timeout=0.05,
        poll_interval=0.01,
        expected_rule="EXPECTED",
    )

    assert result is None


def test_normalize_markup_items_accepts_front_module_snake_case() -> None:
    assert KafkaCategorizerClient._normalize_markup_items(
        [
            {
                "tax_base_code": "3",
                "category_code": "0",
                "tax_base_amount": 1250.0,
                "foreign_currency_amount": None,
            },
        ],
    ) == [
        {
            "taxBaseCode": "3",
            "categoryCode": "0",
            "taxBaseAmount": 1250.0,
            "foreignCurrencyAmount": None,
        },
    ]


def test_normalize_markup_items_preserves_zero_values() -> None:
    assert KafkaCategorizerClient._normalize_markup_items(
        [
            {
                "taxBaseCode": 0,
                "categoryCode": 0,
                "taxBaseAmount": 0,
                "foreignCurrencyAmount": 0,
            },
        ],
    ) == [
        {
            "taxBaseCode": "0",
            "categoryCode": 0,
            "taxBaseAmount": 0,
            "foreignCurrencyAmount": 0,
        },
    ]


def test_find_categorized_result_preserves_foreign_currency_amount() -> None:
    client = KafkaCategorizerClient.__new__(KafkaCategorizerClient)
    client.max_retries = 1
    client.poll_interval = 0.01
    client._db = _FakeDatabase(
        rows=[
            {
                "data": {
                    "ruleName": "ACQUIRING_INCOMING_4_4_1_FNS",
                    "specifics": [
                        {
                            "operationTaxBaseCode": "3",
                            "amount": 500.0,
                            "foreignCurrencyAmount": 5.0,
                        },
                    ],
                },
                "status": "SUCCESS",
                "refusal_to_accept": None,
            },
        ],
    )

    result = client.find_categorized_result(
        operation_id="operation-id",
        timeout=0.05,
        poll_interval=0.01,
        expected_rule="ACQUIRING_INCOMING_4_4_1_FNS",
    )

    assert result is not None
    assert result["markupItems"] == [
        {
            "taxBaseCode": "3",
            "categoryCode": None,
            "taxBaseAmount": 500.0,
            "foreignCurrencyAmount": 5.0,
        },
    ]


def test_wait_for_topic_message_returns_correlated_message(monkeypatch: pytest.MonkeyPatch) -> None:
    client = KafkaCategorizerClient.__new__(KafkaCategorizerClient)
    client.poll_interval = 0.01

    message = {"value": {"body": {"id": "request-42", "status": "SUCCESS"}}}
    monkeypatch.setattr(client, "read_messages", lambda topic, max_results=50: [message])

    result = client.wait_for_topic_message("topic-out", ["request-42"], timeout=0.1)

    assert result == message


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        (
            {"value": {"body": {"id": "request-42", "status": "SUCCESS"}}},
            {"id": "request-42", "status": "SUCCESS"},
        ),
        (
            {"value": '{"body": {"traceId": "trace-42", "status": "SUCCESS"}}'},
            {"traceId": "trace-42", "status": "SUCCESS"},
        ),
        (
            {"value": {"operationDocId": "doc-42", "status": "ERROR"}},
            {"operationDocId": "doc-42", "status": "ERROR"},
        ),
    ],
)
def test_extract_message_body_normalizes_supported_payload_shapes(
    message: dict[str, Any],
    expected: dict[str, Any],
) -> None:
    assert KafkaCategorizerClient.extract_message_body(message) == expected


@pytest.mark.parametrize(
    "value",
    [
        None,
        "not-json",
        123,
        [],
        {"body": "not-a-dict"},
    ],
)
def test_extract_message_body_returns_empty_dict_for_invalid_values(value: Any) -> None:
    assert KafkaCategorizerClient.extract_message_body({"value": value}) == {}


@pytest.mark.parametrize("id_field", ["id", "traceId", "operationDocId", "operationIdempotencyKey", "documentId"])
def test_wait_for_topic_message_matches_all_supported_identifiers(
    monkeypatch: pytest.MonkeyPatch,
    id_field: str,
) -> None:
    client = KafkaCategorizerClient.__new__(KafkaCategorizerClient)
    client.poll_interval = 0.01

    message = {"value": {"body": {id_field: "correlation-42", "status": "SUCCESS"}}}
    monkeypatch.setattr(client, "read_messages", lambda topic, max_results=50: [message])

    result = client.wait_for_topic_message("topic-out", ["correlation-42"], timeout=0.1)

    assert result == message


def test_wait_for_topic_message_matches_operation_id(monkeypatch: pytest.MonkeyPatch) -> None:
    client = KafkaCategorizerClient.__new__(KafkaCategorizerClient)
    client.poll_interval = 0.01

    message = {"value": {"body": {"operationId": "operation-42", "delivered": True}}}
    monkeypatch.setattr(client, "read_messages", lambda topic, max_results=50: [message])

    result = client.wait_for_topic_message("topic-out", ["operation-42"], timeout=0.1)

    assert result == message


def test_wait_for_topic_message_matches_nested_identifiers(monkeypatch: pytest.MonkeyPatch) -> None:
    client = KafkaCategorizerClient.__new__(KafkaCategorizerClient)
    client.poll_interval = 0.01

    message = {
        "value": {
            "body": {
                "notificationList": [
                    {
                        "inn": "900000000031",
                        "notificationInfoList": [
                            {
                                "id": "notification-42",
                                "status": "ARCHIVED",
                            },
                        ],
                    },
                ],
            },
        },
    }
    monkeypatch.setattr(client, "read_messages", lambda topic, max_results=50: [message])

    result = client.wait_for_topic_message("topic-out", ["notification-42"], timeout=0.1)

    assert result == message


def test_wait_for_topic_message_stops_at_timeout_without_extra_sleep(monkeypatch: pytest.MonkeyPatch) -> None:
    client = KafkaCategorizerClient.__new__(KafkaCategorizerClient)
    client.poll_interval = 0.5

    sleeps: list[float] = []
    monotonic_values = iter([10.0, 10.05, 10.11])

    def _remember_sleep(delay: float) -> None:
        sleeps.append(delay)

    monkeypatch.setattr(client, "read_messages", lambda topic, max_results=50: [])
    monkeypatch.setattr("src.clients.kafka.time.monotonic", lambda: next(monotonic_values))
    monkeypatch.setattr("src.clients.kafka.time.sleep", _remember_sleep)

    result = client.wait_for_topic_message("topic-out", ["missing-id"], timeout=0.1)

    assert result is None
    assert sleeps == pytest.approx([0.05])


def test_topic_specs_keep_distinct_input_and_output_topics() -> None:
    for spec in topics_module.TOPIC_SPECS.values():
        assert spec.input_topic != spec.output_topic

    assert topics_module.TOPIC_SPECS["operations_cancel"].output_topic == "ausn.operations-cancel-out"
    assert topics_module.TOPIC_SPECS["cancel_document"].output_topic == "ausn.cancel-document-out"


def test_operations_cancel_acknowledgement_metadata_uses_ausn_event() -> None:
    fixture = _load_topic_fixture("ausn.operations-cancel-in.json")
    spec = topics_module.TOPIC_SPECS["operations_cancel"]

    assert fixture["metadata"]["topic"] == spec.input_topic
    assert fixture["metadata"]["acknowledgement_topic"] == "ausn.event"
    assert spec.acknowledgement_topic == "ausn.event"
    assert spec.acknowledgement_type == "OPERATION_CANCEL_ACCEPTANCE"
    assert spec.output_type == "OPERATION_TO_CANCEL_RESULT"


def test_managed_document_ids_remain_unchanged_and_drive_correlation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AUSN_QA_MANAGED_INN", "900000000031")
    monkeypatch.setenv("AUSN_QA_MANAGED_DOCUMENT_ID", "owned-document-1")

    operations_case = topics_module.load_family_cases("operations_cancel")[0]
    cancellation_case = topics_module.load_family_cases("cancel_document")[0]
    operation = topics_module.prepare_case_message("operations_cancel", operations_case)
    cancellation = topics_module.prepare_case_message("cancel_document", cancellation_case)

    assert operation["body"]["documentIds"] == ["owned-document-1"]
    assert cancellation["body"]["documentId"] == "owned-document-1"
    assert topics_module._correlation_ids("operations_cancel", operation) == ["owned-document-1"]
    assert topics_module._correlation_ids("cancel_document", cancellation) == [cancellation["body"]["id"]]


def test_malformed_operation_cancel_case_is_local_contract_invalid() -> None:
    fixture = _load_topic_fixture("ausn.operations-cancel-in.json")
    invalid_case = next(case for case in fixture["messages"] if case["case_mode"] == "contract_invalid")

    assert "raw_message" not in invalid_case
    assert invalid_case["expected_validation_error"] == "missing required field: documentIds"
    assert topics_module.validate_input_contract("operations_cancel", invalid_case["message"]["body"]) == [
        invalid_case["expected_validation_error"],
    ]

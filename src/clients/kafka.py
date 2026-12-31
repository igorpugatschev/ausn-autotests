"""
Kafka-клиент для тестирования категоризатора операций АУСН.

Клиент работает через Redpanda Console API и поддерживает:
- Отправку сообщений в Kafka (publish)
- Чтение сообщений из Kafka (list messages)
- Send+Verify workflow для тестов категоризатора
"""

import base64
import binascii
import copy
import json
import logging
import struct
import time
import uuid
from collections.abc import Sequence
from typing import Any
from typing import cast

import httpx
from sqlalchemy import bindparam
from sqlalchemy import text

from src.clients.database import DatabaseSession
from src.config.settings import settings
from src.models.categorizer import OperationMessage


logger = logging.getLogger(__name__)


class KafkaCategorizerClient:
    """
    Клиент для тестирования категоризатора через Kafka.

    Использует Redpanda Console API для отправки и чтения сообщений.
    """

    def __init__(
        self,
        redpanda_url: str = "http://127.0.0.1:8090",
        timeout: float = 30.0,
        max_retries: int = 10,
        poll_interval: float = 2.0,
    ):
        """
        Инициализация клиента Kafka.

        Args:
            redpanda_url: URL Redpanda Console API
            timeout: Таймаут HTTP-запросов (секунды)
            max_retries: Максимальное количество попыток чтения результата
            poll_interval: Интервал между попытками чтения (секунды)
        """
        self.redpanda_url = redpanda_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.poll_interval = poll_interval

        self.client = httpx.Client(
            base_url=self.redpanda_url,
            timeout=httpx.Timeout(timeout),
            headers={
                "Content-Type": "application/json",
                "connect-protocol-version": "1",
            },
        )

        self._pending_operations: set[str] = set()
        self._db = DatabaseSession(database=settings.db_name_core)
        self._front_db = DatabaseSession(database=settings.db_name_front)
        self._closed = False

    def send_operation(
        self,
        message: OperationMessage | dict[str, Any],
        topic: str = "operation-categorizer.operation-in",
        partition_id: int = -1,
    ) -> dict[str, Any]:
        """
        Отправить операцию в Kafka.

        Args:
            message: Сообщение OPERATION (Pydantic-модель или dict)
            topic: Kafka топик

        Returns:
            Ответ Redpanda API (с offset, partition, topic)
        """
        # Конвертируем Pydantic-модель в dict если нужно
        if isinstance(message, OperationMessage):
            message_dict = message.model_dump(by_alias=True, exclude_none=False)
        else:
            message_dict = message

        # Кодируем сообщение в base64
        message_json = json.dumps(message_dict, ensure_ascii=False)
        message_base64 = base64.b64encode(message_json.encode("utf-8")).decode("utf-8")

        # Формируем запрос к Redpanda Console API
        payload = {
            "topic": topic,
            "partitionId": partition_id,
            "compression": "COMPRESSION_TYPE_UNCOMPRESSED",
            "key": {"encoding": "PAYLOAD_ENCODING_TEXT"},
            "value": {
                "encoding": "PAYLOAD_ENCODING_JSON",
                "data": message_base64,
            },
        }

        logger.info(f"📤 Отправка операции в топик {topic}")

        operation_id = message_dict.get("body", {}).get("operationDocId") or message_dict.get("body", {}).get(
            "id",
            "unknown",
        )
        logger.debug(f"Message ID: {operation_id}")

        response = self.client.post(
            url="/redpanda.api.console.v1alpha1.ConsoleService/PublishMessage",
            json=payload,
        )
        response.raise_for_status()

        result = cast(dict[str, Any], response.json())
        logger.info(f"✅ Операция отправлена: offset={result.get('offset', 'N/A')}")

        self._pending_operations.add(operation_id)

        return result

    def read_messages(
        self,
        topic: str = "operation-categorizer.operation-out",
        max_results: int = 50,
        include_raw_payload: bool = True,
    ) -> list[dict[str, Any]]:
        """
        Прочитать сообщения из Kafka топика.

        Args:
            topic: Kafka топик для чтения
            max_results: Максимальное количество сообщений
            include_raw_payload: Включить исходный payload

        Returns:
            Список сообщений
        """
        payload = {
            "topic": topic,
            "partitionId": -1,
            "startOffset": "-1",
            "startTimestamp": "-1",
            "maxResults": max_results,
            "includeOriginalRawPayload": include_raw_payload,
            "keyDeserializer": "PAYLOAD_ENCODING_UNSPECIFIED",
            "valueDeserializer": "PAYLOAD_ENCODING_UNSPECIFIED",
        }

        logger.info(f"🔍 Чтение сообщений из топика {topic}")

        payload_bytes = json.dumps(payload).encode("utf-8")
        request_content = struct.pack(">BI", 0, len(payload_bytes)) + payload_bytes
        response = self.client.post(
            url="/redpanda.api.console.v1alpha1.ConsoleService/ListMessages",
            content=request_content,
            headers={
                "Content-Type": "application/connect+json",
                "connect-protocol-version": "1",
            },
        )
        response.raise_for_status()

        messages = self._decode_list_messages_response(response.content)
        logger.info(f"📖 Прочитано {len(messages)} сообщений")

        return messages

    @staticmethod
    def _decode_list_messages_response(content: bytes) -> list[dict[str, Any]]:
        messages: list[dict[str, Any]] = []
        position = 0
        terminal_frame_seen = False

        while position < len(content):
            if len(content) - position < 5:
                raise ValueError("Incomplete Connect response frame header")

            flags, frame_size = struct.unpack(">BI", content[position : position + 5])
            position += 5
            frame_end = position + frame_size
            if frame_end > len(content):
                raise ValueError("Incomplete Connect response frame payload")

            frame = json.loads(content[position:frame_end])
            position = frame_end
            if flags & 0x02:
                terminal_frame_seen = True
                error = frame.get("error")
                if isinstance(error, dict):
                    code = error.get("code", "unknown")
                    message = error.get("message", "")
                    raise RuntimeError(f"Connect RPC error {code}: {message}")
                break

            data = frame.get("data")
            if not isinstance(data, dict):
                continue

            message = dict(data)
            value = message.get("value")
            if isinstance(value, dict) and isinstance(value.get("originalPayload"), str):
                try:
                    decoded = base64.b64decode(value["originalPayload"], validate=True).decode("utf-8")
                    message["value"] = json.loads(decoded)
                except (binascii.Error, UnicodeError, json.JSONDecodeError):
                    pass

            messages.append(message)

        if not terminal_frame_seen:
            raise ValueError("Connect response is missing a terminal frame")
        if position != len(content):
            raise ValueError("Unexpected data after Connect terminal frame")

        return messages

    @staticmethod
    def extract_message_body(message: dict[str, Any]) -> dict[str, Any]:
        """Normalize Kafka message payloads into a comparable body dict."""
        value = message.get("value", message)

        if isinstance(value, str):
            try:
                value = json.loads(value)
            except json.JSONDecodeError:
                return {}

        if not isinstance(value, dict):
            return {}

        body = value.get("body", value)
        return body if isinstance(body, dict) else {}

    @staticmethod
    def _iter_correlation_identifiers(payload: Any) -> list[str]:
        identifiers: list[str] = []
        seen: set[str] = set()
        keys = {"id", "traceId", "operationDocId", "operationIdempotencyKey", "documentId", "operationId"}

        def _visit(node: Any) -> None:
            if isinstance(node, dict):
                for key in keys:
                    value = node.get(key)
                    if isinstance(value, str) and value and value not in seen:
                        seen.add(value)
                        identifiers.append(value)
                for value in node.values():
                    _visit(value)
            elif isinstance(node, list):
                for item in node:
                    _visit(item)

        _visit(payload)
        return identifiers

    def wait_for_topic_message(
        self,
        topic: str,
        correlation_ids: Sequence[str],
        timeout: float,
    ) -> dict[str, Any] | None:
        """Poll an output topic until a correlated message appears or timeout expires."""
        expected_ids = {value for value in correlation_ids if value}
        if not expected_ids:
            logger.warning(f"Kafka topic polling skipped for {topic}: no correlation ids")
            return None

        deadline = time.monotonic() + timeout

        while True:
            messages = self.read_messages(topic=topic)
            for message in messages:
                body = self.extract_message_body(message)
                candidates = self._iter_correlation_identifiers(body)
                if any(candidate in expected_ids for candidate in candidates):
                    return message

            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return None

            time.sleep(min(self.poll_interval, remaining))

    def find_categorized_result(
        self,
        operation_id: str | Sequence[str],
        timeout: float | None = None,
        poll_interval: float | None = None,
        expected_rule: str | None = None,
    ) -> dict[str, Any] | None:
        """
        Найти результат категоризации по operation_id.

        Выполняет polling operation-out топика до нахождения результата
        или до истечения таймаута.

        Args:
            operation_id: ID операции для поиска
            timeout: Максимальное время ожидания (секунды, None = default)
            poll_interval: Интервал между попытками (секунды, None = default)

        Returns:
            CategorizedOperationMessage если найден, иначе None
        """
        timeout = timeout or (self.max_retries * self.poll_interval)
        poll_interval = poll_interval or self.poll_interval
        operation_ids = [operation_id] if isinstance(operation_id, str) else list(operation_id)

        if not operation_ids:
            logger.warning("Categorizer result lookup skipped: no operation ids")
            return None

        start_time = time.time()
        attempt = 0

        logger.info(f"⏳ Поиск результата категоризации для {operation_id} через БД")

        while time.time() - start_time < timeout:
            attempt += 1

            try:
                with self._db.session() as db:
                    result = db.execute(
                        text("""
                            SELECT id, data, status, refusal_to_accept
                            FROM operations
                            WHERE status NOT IN ('PROCESSING')
                              AND (
                                  id IN :op_ids
                               OR data->>'id' IN :op_ids
                               OR data->>'traceId' IN :op_ids
                               OR data->>'operationDocId' IN :op_ids
                               OR data->>'operationIdempotencyKey' IN :op_ids
                              )
                              AND data->>'ruleName' IS NOT NULL
                            ORDER BY created_date DESC
                            LIMIT 1
                        """).bindparams(bindparam("op_ids", expanding=True)),
                        {
                            "op_ids": operation_ids,
                        },
                    )
                    row = result.fetchone()

                    if row:
                        op_data = row._mapping["data"]
                        rule_name = op_data.get("ruleName") if op_data else None
                        status = row._mapping["status"]

                        logger.info(f"✅ Результат найден (попытка #{attempt}): ruleName={rule_name}, status={status}")

                        if status == "ERROR":
                            refusal = row._mapping.get("refusal_to_accept") or {}
                            logger.warning(f"❌ Операция отклонена: {refusal}")

                        specifics = op_data.get("specifics", []) if op_data else []
                        markup_items = self._normalize_markup_items(specifics)

                        result_dict = {
                            "found": True,
                            "ruleName": rule_name,
                            "ruleNameSource": "ausn-core.operations",
                            "source": "ausn-core",
                            "status": status,
                            "markupItems": markup_items,
                            "operationId": operation_ids[0],
                        }

                        logger.info(f"✅ Результат найден (попытка #{attempt}): ruleName={rule_name}, status={status}")

                        if status == "ERROR":
                            refusal = row._mapping.get("refusal_to_accept") or {}
                            logger.warning(f"❌ Операция отклонена: {refusal}")

                        return result_dict

                if expected_rule is None:
                    front_result = self._find_front_module_result(operation_ids=operation_ids)
                    if front_result is not None:
                        logger.info(
                            f"✅ Результат найден во front-module (попытка #{attempt}): "
                            f"ruleName={front_result.get('ruleName')}, status={front_result.get('status')}",
                        )
                        return front_result

            except Exception as e:
                logger.warning(f"Ошибка чтения БД: {e}")

            elapsed = time.time() - start_time
            remaining = max(0, timeout - elapsed)
            if remaining > 0:
                logger.debug(f"Не найдено, ожидание {poll_interval} сек (прошло {elapsed:.1f} сек)")
                time.sleep(poll_interval)

        logger.warning(f"❌ Результат категоризации не найден за {timeout} сек")
        return None

    def _find_front_module_result(
        self,
        operation_ids: Sequence[str],
    ) -> dict[str, Any] | None:
        with self._front_db.session() as db:
            operation_result = db.execute(
                text("""
                    SELECT
                        o.trace_id,
                        o.operation_id,
                        o.status,
                        COALESCE(
                            jsonb_agg(
                                jsonb_build_object(
                                    'taxBaseCode', si.tax_base_code,
                                    'categoryCode', si.category_code,
                                    'taxBaseAmount', si.tax_base_amount,
                                    'foreignCurrencyAmount', si.foreign_currency_amount
                                )
                                ORDER BY si.created_at
                            ) FILTER (WHERE si.id IS NOT NULL),
                            '[]'::jsonb
                        ) AS markup_items
                    FROM operations o
                    LEFT JOIN markup_items mi ON mi.operation_id = o.id
                    LEFT JOIN specific_item si ON si.markup_item_id = mi.id
                    WHERE o.trace_id IN :op_ids
                       OR o.operation_id IN :op_ids
                    GROUP BY o.id, o.trace_id, o.operation_id, o.status, o.created_at
                    ORDER BY o.created_at DESC
                    LIMIT 1
                """).bindparams(bindparam("op_ids", expanding=True)),
                {"op_ids": list(operation_ids)},
            )
            operation_row = operation_result.fetchone()
            if operation_row:
                return self._front_module_result_from_row(
                    row=operation_row._mapping,
                    operation_ids=operation_ids,
                )

            buffer_result = db.execute(
                text("""
                    SELECT trace_id, operation_id, status, markup_items
                    FROM categorized_buffer_operation
                    WHERE trace_id IN :op_ids
                       OR operation_id IN :op_ids
                    ORDER BY created_at DESC
                    LIMIT 1
                """).bindparams(bindparam("op_ids", expanding=True)),
                {"op_ids": list(operation_ids)},
            )
            buffer_row = buffer_result.fetchone()
            if buffer_row:
                return self._front_module_result_from_row(
                    row=buffer_row._mapping,
                    operation_ids=operation_ids,
                )

        return None

    @staticmethod
    def _front_module_result_from_row(
        row: Any,
        operation_ids: Sequence[str],
    ) -> dict[str, Any]:
        markup_items = KafkaCategorizerClient._normalize_markup_items(row.get("markup_items", []))
        return {
            "found": True,
            "ruleName": None,
            "ruleNameSource": None,
            "source": "front-module",
            "status": row.get("status"),
            "markupItems": markup_items,
            "operationId": operation_ids[0] if operation_ids else row.get("operation_id") or row.get("trace_id"),
        }

    @staticmethod
    def _normalize_markup_items(items: Any) -> list[dict[str, Any]]:
        if not items:
            return []

        if isinstance(items, str):
            items = json.loads(items)

        markup_items: list[dict[str, Any]] = []
        for item in items:
            if not isinstance(item, dict):
                continue

            tax_base_code = item.get("taxBaseCode")
            if tax_base_code is None:
                tax_base_code = item.get("tax_base_code")
            if tax_base_code is None:
                tax_base_code = item.get("operationTaxBaseCode")

            category_code = item.get("categoryCode")
            if category_code is None:
                category_code = item.get("category_code")

            tax_base_amount = item.get("taxBaseAmount")
            if tax_base_amount is None:
                tax_base_amount = item.get("tax_base_amount")
            if tax_base_amount is None:
                tax_base_amount = item.get("amount")

            foreign_currency_amount = item.get("foreignCurrencyAmount")
            if foreign_currency_amount is None:
                foreign_currency_amount = item.get("foreign_currency_amount")

            markup_items.append(
                {
                    "taxBaseCode": "" if tax_base_code is None else str(tax_base_code),
                    "categoryCode": category_code,
                    "taxBaseAmount": tax_base_amount,
                    "foreignCurrencyAmount": foreign_currency_amount,
                },
            )
        return markup_items

    @staticmethod
    def _operation_identity_candidates(message: OperationMessage | dict[str, Any]) -> list[str]:
        if isinstance(message, OperationMessage):
            body = message.body.model_dump(by_alias=True, exclude_none=True)
        else:
            body = message.get("body", {})

        values = [
            body.get("id"),
            body.get("traceId"),
            body.get("operationDocId"),
            body.get("operationIdempotencyKey"),
        ]

        result: list[str] = []
        for value in values:
            if isinstance(value, str) and value and value not in result:
                result.append(value)
        return result

    @staticmethod
    def _assign_unique_ids(message: OperationMessage | dict[str, Any]) -> OperationMessage | dict[str, Any]:
        """Заменяет ID операции на уникальные для избежания конфликтов в БД.

        Каждый запуск тестов создаёт новые операции с уникальными ID,
        чтобы не было ConflictRequestException от front-module при
        повторной категоризации существующих операций.
        """
        msg = copy.deepcopy(message)

        op_id = f"test-{uuid.uuid4().hex[:8]}"
        trace_id = f"trace-{uuid.uuid4().hex[:8]}"

        if isinstance(msg, OperationMessage):
            msg.body.id = op_id
            msg.body.traceId = trace_id
            msg.body.operationDocId = op_id
            msg.body.operationIdempotencyKey = trace_id
        elif isinstance(msg, dict):
            body = msg.setdefault("body", {})
            body["id"] = op_id
            body["traceId"] = trace_id
            body["operationDocId"] = op_id
            body["operationIdempotencyKey"] = trace_id

        return msg

    def send_and_verify(
        self,
        message: OperationMessage | dict[str, Any],
        expected_rule: str | None = None,
        expected_tax_base_code: str | int | None = None,
        timeout: float | None = None,
    ) -> dict[str, Any]:
        """
        Send + Read + Assert в одном вызове.

        Отправляет сообщение, ждёт результата категоризации и возвращает
        детальную информацию для ассертов.

        Args:
            message: Сообщение OPERATION
            expected_rule: Ожидаемое правило категоризации (None для негативных тестов)
            expected_tax_base_code: Ожидаемый taxBaseCode
            timeout: Таймаут ожидания результата

        Returns:
            Dict с результатами для ассертов:
            - found: bool (найден ли результат)
            - ruleName: str | None
            - ruleId: int | None
            - markupItems: list[dict]
            - message: CategorizedOperationMessage | None
        """
        # Присваиваем уникальные ID для избежания конфликтов
        message = self._assign_unique_ids(message)

        # Извлекаем operation_id из сообщения
        operation_ids = self._operation_identity_candidates(message)
        operation_id = operation_ids[0] if operation_ids else "unknown"

        # Отправляем сообщение
        send_result = self.send_operation(message)

        # Ждём результат категоризации
        categorized_result = self.find_categorized_result(
            operation_id=operation_ids,
            timeout=timeout,
            expected_rule=expected_rule,
        )

        if categorized_result is None:
            return {
                "found": False,
                "ruleName": None,
                "ruleId": None,
                "markupItems": [],
                "message": None,
                "send_result": send_result,
                "operation_id": operation_id,
            }

        result = {
            "found": True,
            "ruleName": categorized_result.get("ruleName"),
            "ruleNameSource": categorized_result.get("ruleNameSource"),
            "source": categorized_result.get("source"),
            "ruleId": None,
            "markupItems": categorized_result.get("markupItems", []),
            "message": categorized_result,
            "send_result": send_result,
            "operation_id": operation_id,
        }
        logger.info(
            f"📊 Результат: ruleName={categorized_result.get('ruleName')}, "
            f"markupItems={len(categorized_result.get('markupItems', []))}, "
            f"status={categorized_result.get('status')}",
        )
        return result

    def health_check(self) -> bool:
        """
        Проверка доступности Redpanda Console API.

        Returns:
            True если API доступен
        """
        try:
            response = self.client.get("/api/topics")
            return response.status_code == 200
        except Exception as e:
            logger.warning(f"Redpanda health check failed: {e}")
            return False

    @staticmethod
    def extract_topic_names(payload: Any) -> list[str]:
        """Normalize topic names returned by old and current Redpanda Console APIs."""
        entries = payload.get("topics", []) if isinstance(payload, dict) else payload
        if not isinstance(entries, list):
            return []

        names: list[str] = []
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            nested_topic = entry.get("topic")
            name = entry.get("topicName") or entry.get("name")
            if not name and isinstance(nested_topic, dict):
                name = nested_topic.get("name")
            if isinstance(name, str) and name:
                names.append(name)
        return names

    def list_topics(self) -> list[str]:
        response = self.client.get("/api/topics")
        response.raise_for_status()
        return self.extract_topic_names(response.json())

    def close(self) -> None:
        """Close HTTP and database resources exactly once."""
        if getattr(self, "_closed", False):
            return

        self._closed = True
        first_error: Exception | None = None

        for resource in (
            getattr(self, "client", None),
            getattr(self, "_db", None),
            getattr(self, "_front_db", None),
        ):
            if resource is None:
                continue

            try:
                resource.close()
            except Exception as exc:  # pragma: no cover - covered by unit tests
                if first_error is None:
                    first_error = exc

        if first_error is not None:
            raise first_error

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

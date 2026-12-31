"""
API tests for Tooling Controller API (ausn-core).

Tooling Controller — 13 эндпоинтов для ручного управления фоновыми задачами:
загрузка операций, работа с налогоплательщиками, привязка партнеров, отправка в ФНС.

API Endpoints (базовый URL: порт 8001, префикс /ausn-service):
    1.  POST /ausn-service/v1/tooling/force-operations-load
    2.  POST /ausn-service/v1/tooling/force-taxpayers-load
    3.  POST /ausn-service/v1/tooling/force-taxpayers-request
    4.  POST /ausn-service/v1/tooling/force-operations-request
    5.  POST /ausn-service/v1/tooling/force-get-client-taxpayers-status
    6.  POST /ausn-service/v1/tooling/force-get-taxpayers-registry-request
    7.  POST /ausn-service/v1/tooling/force-bind-partner-request
    8.  POST /ausn-service/v1/tooling/force-granted-permissions-request
    9.  POST /ausn-service/v1/tooling/force-operations-sending
    10. POST /ausn-service/v1/tooling/invalidate-outdated-message-requests
    11. POST /ausn-service/v1/tooling/force-operations-cancel
    12. POST /ausn-service/v1/tooling/force-unbind-partner-request
    13. POST /ausn-service/v1/tooling/force-notification-ack

Test Coverage:
    - Positive: корректные запросы с валидными параметрами
    - Negative: отсутствующий ИНН, невалидный ИНН, без авторизации
"""

import time
import uuid
from typing import Any

import allure
import pytest
from httpx import Response
from pydantic import BaseModel
from pydantic import Field

from src.clients.api import HttpClient
from src.clients.kafka import KafkaCategorizerClient
from src.config.settings import settings


# =============================================================================
# CONSTANTS
# =============================================================================

TOOLING_PREFIX = "/ausn-service/v1/tooling"
MANUAL_UNBIND_TOOLING_PREFIX = "http://127.0.0.1:8080/v1/tooling"
OPERATIONS_REQUEST_TOPIC = "ausn.operations-request"


# =============================================================================
# PYDANTIC MODELS
# =============================================================================


class ToolingSuccessResponse(BaseModel):
    """Модель успешного ответа Tooling Controller."""

    success: bool = Field(..., description="Флаг успешности")
    loadedCount: int | None = Field(None, description="Количество загруженных записей")
    message: str | None = Field(None, description="Сообщение")


class ToolingErrorResponse(BaseModel):
    """Модель ошибки Tooling Controller."""

    error: str | None = Field(None, description="Код ошибки")
    message: str | None = Field(None, description="Сообщение об ошибке")
    code: str | None = Field(None, description="Код ошибки (альтернативный формат)")


# =============================================================================
# FIXTURES
# =============================================================================


@pytest.fixture
def tooling_headers(auth_token_ip: str) -> dict[str, str]:
    """Заголовки для запросов к Tooling Controller."""
    return {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": auth_token_ip,
    }


@pytest.fixture
def tooling_kafka_client() -> KafkaCategorizerClient:
    """Redpanda Console client used to verify tooling Kafka side effects."""
    client = KafkaCategorizerClient(
        redpanda_url=settings.redpanda_url,
        timeout=30.0,
        max_retries=15,
        poll_interval=2.0,
    )
    if not client.health_check():
        client.close()
        pytest.skip("Redpanda Console API недоступен")

    yield client
    client.close()


def _topic_watermark(messages: list[dict[str, Any]]) -> dict[int, int]:
    """Return the highest observed offset for every topic partition."""
    watermark: dict[int, int] = {}
    for message in messages:
        partition = int(message.get("partitionId", message.get("partition", 0)))
        offset = int(message["offset"])
        watermark[partition] = max(watermark.get(partition, -1), offset)
    return watermark


def _wait_for_new_operations_request(
    kafka_client: KafkaCategorizerClient,
    *,
    watermark: dict[int, int],
    inn: str,
    start_date: str,
    end_date: str,
    timeout: float = 30.0,
) -> dict[str, Any]:
    """Wait for an exactly correlated message created after the HTTP request."""
    deadline = time.monotonic() + timeout
    while True:
        for message in kafka_client.read_messages(topic=OPERATIONS_REQUEST_TOPIC, max_results=200):
            partition = int(message.get("partitionId", message.get("partition", 0)))
            offset = int(message["offset"])
            if offset <= watermark.get(partition, -1):
                continue

            value = message.get("value")
            if not isinstance(value, dict):
                continue
            body = value.get("body")
            if not isinstance(body, dict):
                continue
            if body.get("inn") == inn and body.get("startDate") == start_date and body.get("endDate") == end_date:
                return value

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            pytest.fail("Новое коррелированное сообщение в ausn.operations-request не найдено")
        time.sleep(min(kafka_client.poll_interval, remaining))


def _manual_unbind_candidate(core_db_session, registration_status: str) -> str:
    """Find an INN that matches manual unbind preconditions."""
    from sqlalchemy import text

    query = text("""
        SELECT p.inn
        FROM profiles p
        WHERE p.registration_status = :registration_status
          AND p.bind_partner_status = 'BIND'
          AND NOT EXISTS (
              SELECT 1
              FROM taxpayers_on_dbo tod
              WHERE tod.inn = p.inn
          )
          AND NOT EXISTS (
              SELECT 1
              FROM unbind_partner_process upp
              WHERE upp.inn = p.inn AND upp.status IN ('INIT', 'PROCESSING')
          )
          AND NOT EXISTS (
              SELECT 1
              FROM message_requests mr
              WHERE mr.status = 'IN_PROGRESS'
                AND mr.type = 'BIND_PARTNER_WITH_INN_POST'
                AND mr.params = to_jsonb(CAST(p.inn AS text))
          )
          AND NOT EXISTS (
              SELECT 1
              FROM auto_unbind_processes aup
              WHERE aup.inn = p.inn AND aup.status IN ('NEW', 'PROCESSING', 'FAILED')
          )
          AND NOT EXISTS (
              SELECT 1
              FROM eom_events ee
              WHERE ee.inn = p.inn
                AND ee.event_type = 'EventUnbound'
                AND ee.status IN ('NEW', 'PROCESSING', 'FAILED')
                AND ee.archived = false
          )
          AND NOT EXISTS (
              SELECT 1
              FROM unbind_auto_events uae
              WHERE uae.inn = p.inn
                AND uae.reason_code = 'TAXPAYER_NOT_BOUND'
                AND uae.status IN ('NEW', 'PROCESSING', 'FAILED')
          )
        ORDER BY p.updated_date DESC NULLS LAST
        LIMIT 1
    """)
    with core_db_session.session() as session:
        row = session.execute(query, {"registration_status": registration_status}).fetchone()

    if row is None:
        pytest.skip(f"No manual unbind candidate for registration_status={registration_status}")
    return row[0]


@pytest.fixture
def manual_unbind_ausn_client_inn(core_db_session) -> str:
    """AUSN_CLIENT + BIND + absent from taxpayers_on_dbo."""
    return _manual_unbind_candidate(core_db_session, "AUSN_CLIENT")


@pytest.fixture
def manual_unbind_not_ausn_client_inn(core_db_session) -> str:
    """IS_NOT_AUSN_CLIENT + BIND + absent from taxpayers_on_dbo."""
    return _manual_unbind_candidate(core_db_session, "IS_NOT_AUSN_CLIENT")


def _count_unbind_partner_processes(core_db_session, inn: str) -> int:
    from sqlalchemy import text

    query = text("SELECT COUNT(*) FROM unbind_partner_process WHERE inn = :inn")
    with core_db_session.session() as session:
        return int(session.execute(query, {"inn": inn}).scalar() or 0)


def _count_unbind_partner_fns_requests(core_db_session, inn: str) -> int:
    from sqlalchemy import text

    query = text("""
        SELECT COUNT(*)
        FROM message_requests
        WHERE type = 'UNBIND_PARTNER_WITH_INN_POST'
          AND COALESCE(params::text, '') LIKE :needle
    """)
    with core_db_session.session() as session:
        return int(session.execute(query, {"needle": f"%{inn}%"}).scalar() or 0)


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================


def _assert_tooling_success(response: Response) -> None:
    """Проверка успешного ответа Tooling Controller."""
    assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"

    body = response.json()
    assert isinstance(body, dict), "Ответ должен быть JSON-объектом"
    assert body.get("success") is True, body


def _skip_if_not_deployed(response: Response, endpoint: str) -> None:
    """Пропуск теста, если эндпоинт не развёрнут."""
    if response.status_code == 404:
        pytest.skip(f"Эндпоинт {endpoint} не развёрнут (статус {response.status_code})")


# =============================================================================
# 01. Force Operations Load
# =============================================================================


@allure.feature("Tooling Controller")
@allure.story("01 - Zagruzka operatsiy iz DBO")
@pytest.mark.tooling
@pytest.mark.tooling_01
class TestToolingForceOperationsLoad:
    """Тесты для POST /force-operations-load."""

    BASE_URL = f"{TOOLING_PREFIX}/force-operations-load"

    @allure.title("01.1: Zagruzka operatsiy za period - uspekh")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_operations_load_success(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
        inn_registered_ip: str,
        default_date_range: tuple[str, str],
    ) -> None:
        """Загрузка операций по REST из ДБО за период."""
        begin_date, end_date = default_date_range
        payload = {
            "inn": inn_registered_ip,
            "beginDate": begin_date,
            "endDate": end_date,
        }

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        _assert_tooling_success(response)

        body = response.json()
        assert body.get("success") is True

    @allure.title("01.2: Zagruzka bez INN -> 400")
    @allure.severity(allure.severity_level.NORMAL)
    def test_force_operations_load_missing_inn(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """Загрузка без ИНН должна возвращать 400."""
        payload = {"beginDate": "2025-01-01", "endDate": "2025-12-31"}

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        assert response.status_code == 400, f"Ожидался статус 400, получено: {response.status_code}"

    @allure.title("01.3: Zagruzka s nevalidnym INN -> 400")
    @allure.severity(allure.severity_level.NORMAL)
    def test_force_operations_load_invalid_inn(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """Загрузка с невалидным ИНН (короткий) должна возвращать 400."""
        payload = {
            "inn": "12345",
            "beginDate": "2025-01-01",
            "endDate": "2025-12-31",
        }

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        assert response.status_code == 400

    @allure.title("01.4: Zagruzka bez avtorizatsii -> 401")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_operations_load_no_auth(
        self,
        http_client: HttpClient,
        inn_registered_ip: str,
        default_date_range: tuple[str, str],
    ) -> None:
        """Загрузка без токена должна возвращать 401."""
        begin_date, end_date = default_date_range
        payload = {
            "inn": inn_registered_ip,
            "beginDate": begin_date,
            "endDate": end_date,
        }

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        assert response.status_code == 401, f"Ожидался статус 401, получено: {response.status_code}"


# =============================================================================
# 02. Force Taxpayers Load
# =============================================================================


@allure.feature("Tooling Controller")
@allure.story("02 - Zagruzka nalogoplatelschikov")
@pytest.mark.tooling
@pytest.mark.tooling_02
class TestToolingForceTaxpayersLoad:
    """Тесты для POST /force-taxpayers-load."""

    BASE_URL = f"{TOOLING_PREFIX}/force-taxpayers-load"

    @allure.title("02.1: Zagruzka nalogoplatelschika - uspekh")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_taxpayers_load_success(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
        inn_registered_ip: str,
    ) -> None:
        """Загрузка налогоплательщика по REST."""
        payload = {"inn": inn_registered_ip}

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        _assert_tooling_success(response)

    @allure.title("02.2: Zagruzka bez INN -> 400")
    @allure.severity(allure.severity_level.NORMAL)
    def test_force_taxpayers_load_missing_inn(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """Загрузка без ИНН должна возвращать 400."""
        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json={},
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        assert response.status_code == 400

    @allure.title("02.3: Zagruzka bez avtorizatsii -> 401")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_taxpayers_load_no_auth(
        self,
        http_client: HttpClient,
        inn_registered_ip: str,
    ) -> None:
        """Загрузка без токена должна возвращать 401."""
        payload = {"inn": inn_registered_ip}

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        assert response.status_code == 401


# =============================================================================
# 03. Force Taxpayers Request (Kafka)
# =============================================================================


@allure.feature("Tooling Controller")
@allure.story("03 - Zapros nalogoplatelschikov cherez Kafka")
@pytest.mark.tooling
@pytest.mark.tooling_03
class TestToolingForceTaxpayersRequest:
    """Тесты для POST /force-taxpayers-request."""

    BASE_URL = f"{TOOLING_PREFIX}/force-taxpayers-request"

    @allure.title("03.1: Zapros nalogoplatelschikov Kafka - uspekh")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_taxpayers_request_success(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
        inn_registered_ip: str,
    ) -> None:
        """Запрос налогоплательщиков через Kafka."""
        payload = {"inn": inn_registered_ip}

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        _assert_tooling_success(response)

    @allure.title("03.2: Zapros bez avtorizatsii -> 401")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_taxpayers_request_no_auth(
        self,
        http_client: HttpClient,
        inn_registered_ip: str,
    ) -> None:
        """Запрос без токена должен возвращать 401."""
        payload = {"inn": inn_registered_ip}

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        assert response.status_code == 401


# =============================================================================
# 04. Force Operations Request (Kafka)
# =============================================================================


@allure.feature("Tooling Controller")
@allure.story("04 - Zapros operatsiy cherez Kafka")
@pytest.mark.tooling
@pytest.mark.tooling_04
class TestToolingForceOperationsRequest:
    """Тесты для POST /force-operations-request."""

    BASE_URL = "/v1/tooling/force-operations-request"

    @allure.title("04.1: Zapros operatsiy Kafka - uspekh")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_operations_request_success(
        self,
        tooling_http_client: HttpClient,
        tooling_headers: dict[str, str],
        tooling_kafka_client: KafkaCategorizerClient,
        inn_registered_ip: str,
        default_date_range: tuple[str, str],
    ) -> None:
        """Запрос операций через Kafka."""
        begin_date, end_date = default_date_range
        payload = {
            "inn": inn_registered_ip,
            "startDate": begin_date,
            "endDate": end_date,
        }
        watermark = _topic_watermark(
            tooling_kafka_client.read_messages(topic=OPERATIONS_REQUEST_TOPIC, max_results=200),
        )

        response: Response = tooling_http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"

        message = _wait_for_new_operations_request(
            tooling_kafka_client,
            watermark=watermark,
            inn=inn_registered_ip,
            start_date=begin_date,
            end_date=end_date,
        )
        assert message.get("type") == "OPERATION_REQUEST"
        assert message.get("body") == {
            "inn": inn_registered_ip,
            "startDate": begin_date,
            "endDate": end_date,
        }
        meta = message.get("meta")
        assert isinstance(meta, dict), "meta должен быть объектом"
        message_id = meta.get("message_id")
        assert isinstance(message_id, str), "meta.message_id должен быть строкой"
        assert str(uuid.UUID(message_id)) == message_id.lower(), "meta.message_id должен быть валидным UUID"


# =============================================================================
# 05. Force Get Client Taxpayers Status
# =============================================================================


@allure.feature("Tooling Controller")
@allure.story("05 - Zapros statusov klientov FNS")
@pytest.mark.tooling
@pytest.mark.tooling_05
class TestToolingForceGetClientTaxpayersStatus:
    """Тесты для POST /force-get-client-taxpayers-status."""

    BASE_URL = f"{TOOLING_PREFIX}/force-get-client-taxpayers-status"

    @allure.title("05.1: Zapros statusa klienta FNS - uspekh")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_get_client_taxpayers_status_success(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
        inn_registered_ip: str,
    ) -> None:
        """Запрос статуса клиента из ФНС."""
        payload = {"inn": inn_registered_ip}

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        _assert_tooling_success(response)


# =============================================================================
# 06. Force Get Taxpayers Registry Request
# =============================================================================


@allure.feature("Tooling Controller")
@allure.story("06 - Zapros reestra nalogoplatelschikov")
@pytest.mark.tooling
@pytest.mark.tooling_06
class TestToolingForceGetTaxpayersRegistryRequest:
    """Тесты для POST /force-get-taxpayers-registry-request."""

    BASE_URL = f"{TOOLING_PREFIX}/force-get-taxpayers-registry-request"

    @allure.title("06.1: Zapros reestra nalogoplatelschikov - uspekh")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_get_taxpayers_registry_request_success(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """Запрос реестра налогоплательщиков."""
        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json={},
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        _assert_tooling_success(response)


# =============================================================================
# 07. Force Bind Partner Request
# =============================================================================


@allure.feature("Tooling Controller")
@allure.story("07 - Privyazka k partneru")
@pytest.mark.tooling
@pytest.mark.tooling_07
class TestToolingForceBindPartnerRequest:
    """Тесты для POST /force-bind-partner-request."""

    BASE_URL = f"{TOOLING_PREFIX}/force-bind-partner-request"

    @allure.title("07.1: Privyazka k partneru - uspekh")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_bind_partner_request_success(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
        inn_registered_ip: str,
    ) -> None:
        """Привязка к информационному партнёру по ИНН."""
        payload = {"inn": inn_registered_ip}

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        _assert_tooling_success(response)

    @allure.title("07.2: Privyazka bez INN -> 400")
    @allure.severity(allure.severity_level.NORMAL)
    def test_force_bind_partner_request_missing_inn(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """Привязка без ИНН должна возвращать 400."""
        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json={},
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        assert response.status_code == 400


# =============================================================================
# 08. Force Granted Permissions Request
# =============================================================================


@allure.feature("Tooling Controller")
@allure.story("08 - Zapros privilegiy")
@pytest.mark.tooling
@pytest.mark.tooling_08
class TestToolingForceGrantedPermissionsRequest:
    """Тесты для POST /force-granted-permissions-request."""

    BASE_URL = f"{TOOLING_PREFIX}/force-granted-permissions-request"

    @allure.title("08.1: Zapros privilegiy - uspekh")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_granted_permissions_request_success(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
        inn_registered_ip: str,
    ) -> None:
        """Запрос привилегий налогоплательщиков."""
        payload = {"inn": inn_registered_ip}

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        _assert_tooling_success(response)


# =============================================================================
# 09. Force Operations Sending
# =============================================================================


@allure.feature("Tooling Controller")
@allure.story("09 - Otpravka operatsiy v FNS")
@pytest.mark.tooling
@pytest.mark.tooling_09
class TestToolingForceOperationsSending:
    """Тесты для POST /force-operations-sending."""

    BASE_URL = f"{TOOLING_PREFIX}/force-operations-sending"

    @allure.title("09.1: Otpravka operatsiy v FNS - uspekh")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_operations_sending_success(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
        inn_registered_ip: str,
    ) -> None:
        """Отправка операций в ФНС."""
        payload = {"inn": inn_registered_ip}

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        _assert_tooling_success(response)


# =============================================================================
# 10. Invalidate Outdated Message Requests
# =============================================================================


@allure.feature("Tooling Controller")
@allure.story("10 - Udalenie message_requests")
@pytest.mark.tooling
@pytest.mark.tooling_10
class TestToolingInvalidateOutdatedMessageRequests:
    """Тесты для POST /invalidate-outdated-message-requests."""

    BASE_URL = f"{TOOLING_PREFIX}/invalidate-outdated-message-requests"

    @allure.title("10.1: Udalenie message_requests - uspekh")
    @allure.severity(allure.severity_level.NORMAL)
    def test_invalidate_outdated_message_requests_success(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """Удаление устаревших message_requests."""
        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json={},
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        _assert_tooling_success(response)


# =============================================================================
# 11. Force Operations Cancel
# =============================================================================


@allure.feature("Tooling Controller")
@allure.story("11 - Otmena operatsiy s pererazmetkoy")
@pytest.mark.tooling
@pytest.mark.tooling_11
class TestToolingForceOperationsCancel:
    """Тесты для POST /force-operations-cancel."""

    BASE_URL = f"{TOOLING_PREFIX}/force-operations-cancel"

    @allure.title("11.1: Otmena operatsiy - uspekh")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_operations_cancel_success(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
        inn_registered_ip: str,
    ) -> None:
        """Отмена операций с переразметкой."""
        payload = {"inn": inn_registered_ip}

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        _assert_tooling_success(response)


# =============================================================================
# 12. Force Unbind Partner Request
# =============================================================================


@allure.feature("Tooling Controller")
@allure.story("12 - Otvyazka ot partnera")
@pytest.mark.tooling
@pytest.mark.tooling_12
@pytest.mark.pkausn_1436
class TestToolingForceUnbindPartnerRequest:
    """Тесты для POST /force-unbind-partner-request."""

    BASE_URL = f"{MANUAL_UNBIND_TOOLING_PREFIX}/force-unbind-partner-request"

    @allure.title("12.1: Otvyazka ot partnera - uspekh")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_unbind_partner_request_success(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
        core_db_session,
        manual_unbind_ausn_client_inn: str,
    ) -> None:
        """Отвязка от информационного партнёра."""
        inn = manual_unbind_ausn_client_inn
        processes_before = _count_unbind_partner_processes(core_db_session, inn)
        payload = {"inns": [inn]}

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json=payload,
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"

        processes_after = _count_unbind_partner_processes(core_db_session, inn)
        assert processes_after == processes_before + 1

    @allure.title("12.1b: Force unbind IS_NOT_AUSN_CLIENT + BIND without FNS request")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_unbind_partner_not_ausn_client_bind_without_fns_request(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
        core_db_session,
        manual_unbind_not_ausn_client_inn: str,
    ) -> None:
        """Manual unbind for non-AUSN client must not create an FNS message request."""
        inn = manual_unbind_not_ausn_client_inn
        processes_before = _count_unbind_partner_processes(core_db_session, inn)
        fns_requests_before = _count_unbind_partner_fns_requests(core_db_session, inn)

        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json={"inns": [inn]},
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"

        processes_after = _count_unbind_partner_processes(core_db_session, inn)
        fns_requests_after = _count_unbind_partner_fns_requests(core_db_session, inn)
        assert processes_after == processes_before + 1
        assert fns_requests_after == fns_requests_before

    @allure.title("12.2: Force unbind partner without inns -> 400")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_unbind_partner_request_missing_inns(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """The inns field is required by ForceUnbindPartnerRequest."""
        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json={},
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        assert response.status_code == 400, f"Ожидался статус 400, получено: {response.status_code}"

    @allure.title("12.3: Force unbind partner without auth -> 401")
    @allure.severity(allure.severity_level.CRITICAL)
    @pytest.mark.xfail(
        strict=True,
        reason="PKAUSN-1436: Tooling on 8080 currently returns business 400 instead of auth 401",
    )
    def test_force_unbind_partner_request_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """Tooling endpoint must reject requests without Authorization."""
        response: Response = http_client.post(
            url=self.BASE_URL,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            json={"inns": ["000000000000"]},
        )

        assert response.status_code == 401, f"Ожидался статус 401, получено: {response.status_code}"


# =============================================================================
# 13. Force Notification Ack
# =============================================================================


@allure.feature("Tooling Controller")
@allure.story("13 - Podtverzhdenie FNS")
@pytest.mark.tooling
@pytest.mark.tooling_13
class TestToolingForceNotificationAck:
    """Тесты для POST /force-notification-ack."""

    BASE_URL = f"{TOOLING_PREFIX}/force-notification-ack"

    @allure.title("13.1: Podtverzhdenie FNS - uspekh")
    @allure.severity(allure.severity_level.NORMAL)
    def test_force_notification_ack_success(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """Подтверждение уведомления ФНС."""
        response: Response = http_client.post(
            url=self.BASE_URL,
            headers=tooling_headers,
            json={},
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        _assert_tooling_success(response)

    @allure.title("13.2: Podtverzhdenie FNS bez avtorizatsii -> 401")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_force_notification_ack_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """Подтверждение без токена должно возвращать 401."""
        response: Response = http_client.post(
            url=self.BASE_URL,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            json={},
        )

        _skip_if_not_deployed(response, self.BASE_URL)
        assert response.status_code == 401

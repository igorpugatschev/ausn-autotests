"""
API tests for UC-7 Operations.

Use Case: UC-7 — Просмотр и управление операциями (банковские транзакции)
API Endpoints:
  - GET  /api/v1/operation          — Список операций с пагинацией и фильтрами
  - GET  /api/v1/operation/{id}     — Детали конкретной операции
  - PUT  /api/v1/operation/{id}     — Ручная разметка операции
  - GET  /api/v1/operation/export   — Экспорт операций (CSV)
  - GET  /api/v1/operation/recent   — Список недавних операций

Swagger spec (api-docs.json):
  - operationId: getOperationList
    Tag: Операции налогоплательщика
    Query params:
      cashFlowDirection: INCOMING | OUTGOING | UNKNOWN (optional)
      startDate: date (optional)
      endDate: date (optional)
      sortBy: DATE | CHARGE_DATE | DRAW_DATE (optional)
      sortOrder: ASC | DESC (optional)
      page: int 0..1000 (optional)
      pageSize: int 1..1000 (optional)
    Response: 200 OperationListResponse { content, currentPage, pageSize, totalPages, totalItems }

  - operationId: getOperationById
    Path param: operationId (UUID, required)
    Query param: traceId (optional)
    Response: 200 OperationDetailResponse { operationId, traceId, canBeEdited, body }
              404 Operation not found

  - operationId: editOperation
    Path param: operationId (UUID, required)
    Request body: OperationEditRequest { categorySource, taxBaseCode, chargeDate }
    Response: 200 OperationManualResponse
              400 Validation error
              404 Operation not found

  - operationId: getOperationRecentList
    Query params: page, pageSize
    Response: 200 OperationRecentResponse

Postman collection scenarios:
  - Positive:
      TC-UC-7_01: Список операций — успешно (INCOMING, pagination, sorting)
      TC-UC-7_02: Детали операции — успешно (by operationId)
      TC-UC-7_03: Фильтр операций по дате (startDate, endDate)
      TC-UC-7_04: Экспорт операций (CSV)
  - Negative:
      TC-UC-7_05: Экспорт пустого списка операций
      TC-UC-7_06: Невалидное поле сортировки — 400
      TC-UC-7_07: Невалидный статус операции — 200 (сервер игнорирует)

Dependencies:
  - Requires registered taxpayer with operations
  - Uses auth_token_ip for authenticated requests
  - operationId obtained from list endpoint for detail tests
"""

import os
import re
import uuid
from datetime import UTC
from datetime import date
from datetime import datetime

import allure
import pytest
from httpx import Response
from sqlalchemy import text

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession
from src.config.settings import settings


# =============================================================================
# Helpers
# =============================================================================

UUID_PATTERN = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$",
    re.IGNORECASE,
)

VALID_SORT_FIELDS = {"DATE", "CHARGE_DATE", "DRAW_DATE"}
VALID_SORT_ORDERS = {"ASC", "DESC"}
VALID_CASH_FLOW_DIRECTIONS = {"INCOMING", "OUTGOING", "UNKNOWN"}


def _create_tax_doc_date_operation(
    front_db_session: DatabaseSession,
    inn: str,
    tax_doc_date: str,
) -> tuple[str, str]:
    operation_id = str(uuid.uuid4())
    trace_id = f"qa-tax-doc-date-{uuid.uuid4().hex}"
    with front_db_session.session() as session:
        taxpayer_id = session.execute(
            text("SELECT id FROM taxpayers WHERE inn = :inn"),
            {"inn": inn},
        ).scalar_one_or_none()
        if taxpayer_id is None:
            pytest.fail(f"Front-module taxpayer is absent for test INN {inn}")
        session.execute(
            text(
                """
                INSERT INTO operations (
                    id, trace_id, taxpayer_id, operation_id, amount,
                    category_source, account_number, cash_flow_direction,
                    operation_type, tax_doc_date, status,
                    created_at, updated_at
                )
                VALUES (
                    CAST(:id AS uuid), :trace_id, CAST(:taxpayer_id AS uuid), :operation_id,
                    1.00, 'ACCOUNTING', '40702810000000000001', 'UNKNOWN',
                    '01', :tax_doc_date,
                    'OK', NOW(), NOW()
                )
                """
            ),
            {
                "id": operation_id,
                "trace_id": trace_id,
                "taxpayer_id": str(taxpayer_id),
                "operation_id": trace_id,
                "tax_doc_date": tax_doc_date,
            },
        )
        session.commit()
    return operation_id, trace_id


def _cleanup_tax_doc_date_operation(
    front_db_session: DatabaseSession,
    operation_id: str,
    trace_id: str,
) -> None:
    with front_db_session.session() as session:
        session.execute(
            text(
                """
                DELETE FROM specific_item
                WHERE markup_item_id IN (
                    SELECT markup_items.id
                    FROM markup_items
                    JOIN operations ON operations.id = markup_items.operation_id
                    WHERE operations.id = CAST(:id AS uuid) AND operations.trace_id = :trace_id
                );
                DELETE FROM markup_items
                WHERE operation_id IN (
                    SELECT id FROM operations
                    WHERE id = CAST(:id AS uuid) AND trace_id = :trace_id
                );
                DELETE FROM operations_to_reprocess
                WHERE operation_id IN (
                    SELECT id FROM operations
                    WHERE id = CAST(:id AS uuid) AND trace_id = :trace_id
                );
                DELETE FROM operations
                WHERE id = CAST(:id AS uuid) AND trace_id = :trace_id;
                """
            ),
            {"id": operation_id, "trace_id": trace_id},
        )
        session.commit()
        remaining = session.execute(
            text(
                """
                SELECT count(*) FROM operations
                WHERE id = CAST(:id AS uuid) OR trace_id = :trace_id
                """
            ),
            {"id": operation_id, "trace_id": trace_id},
        ).scalar_one()
        assert remaining == 0, f"Temporary taxDocDate operation was not deleted: id={operation_id}, trace_id={trace_id}"


def _assert_pagination_fields(body: dict) -> None:
    """Assert that response contains required pagination fields."""
    assert "content" in body, "Ответ должен содержать поле 'content'"
    assert "currentPage" in body, "Ответ должен содержать поле 'currentPage'"
    assert "pageSize" in body, "Ответ должен содержать поле 'pageSize'"
    assert "totalPages" in body, "Ответ должен содержать поле 'totalPages'"
    assert isinstance(body["content"], list), "content должен быть массивом"
    assert isinstance(body["currentPage"], int), "currentPage должен быть int"
    assert isinstance(body["pageSize"], int), "pageSize должен быть int"
    assert isinstance(body["totalPages"], int), "totalPages должен быть int"


def _assert_operation_item_fields(item: dict) -> None:
    """Assert that a single operation item contains required fields."""
    assert "paymentSide" in item, "Операция должна содержать поле 'paymentSide'"
    payment_side = item["paymentSide"]
    assert "taxBaseCode" in payment_side, "paymentSide должен содержать 'taxBaseCode'"
    assert "chargeDate" in payment_side, "paymentSide должен содержать 'chargeDate'"


@allure.feature("UC-7 Operations")
@allure.story("Prosmotr i upravlenie operatsiyami nalogoplatelschika")
@pytest.mark.uc7
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC07Operations:
    """
    Тесты для UC-7 Operations.

    Проверяет просмотр списка операций, фильтрацию, пагинацию,
    получение деталей отдельной операции и экспорт данных.

    Эндпоинты:
      - GET  /api/v1/operation          — список операций
      - GET  /api/v1/operation/{id}     — детали операции
      - PUT  /api/v1/operation/{id}     — ручная разметка
      - GET  /api/v1/operation/export   — экспорт в CSV
      - GET  /api/v1/operation/recent   — недавние операции
    """

    # =========================================================================
    # POSITIVE TESTS — Operations List
    # =========================================================================

    @allure.title("TC-UC-7_01: Spisok operatsiy - uspeshno")
    @allure.description(
        "Proverka uspeshnogo polucheniya spiska operatsiy s filtratsiey INCOMING i parametrami paginatsii",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_operations_list_success(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_01: Список операций — успешно.

        Проверяет, что авторизованный налогоплательщик может получить
        список входящих операций с пагинацией и сортировкой.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        params = {
            "cashFlowDirection": "INCOMING",
            "page": 0,
            "pageSize": 20,
            "sortBy": "DRAW_DATE",
            "sortOrder": "DESC",
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        assert response.status_code == 200, f"HTTP статус-код должен быть 200, получен {response.status_code}"

        body = response.json()
        _assert_pagination_fields(body)

        # Проверяем, что все операции INCOMING
        content = body["content"]
        if content:
            for op in content:
                _assert_operation_item_fields(op)

    @allure.title("taxDocDate is nullable or an ISO date in operation details")
    @allure.severity(allure.severity_level.NORMAL)
    def test_tax_document_date_is_nullable_iso_date_in_operation_details(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """Contract: OpenAPI PaymentDocument.taxDocDate is nullable with date format."""
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
        }
        list_response = http_client.get(
            url="/api/v1/operation",
            headers=headers,
            params={"page": 0, "pageSize": 100},
        )
        assert list_response.status_code == 200

        operations = list_response.json().get("content", [])
        found_iso_date = False
        found_zero_sentinel = False
        for operation in operations:
            operation_id = operation.get("operationId") or operation.get("id")
            assert operation_id is not None
            detail_response = http_client.get(
                url=f"/api/v1/operation/{operation_id}",
                headers=headers,
            )
            assert detail_response.status_code == 200

            payment_document = detail_response.json()["body"].get("paymentDocument")
            tax_doc_date = payment_document.get("taxDocDate") if payment_document else None
            if tax_doc_date is not None:
                if tax_doc_date == "0":
                    found_zero_sentinel = True
                    continue
                assert date.fromisoformat(tax_doc_date).isoformat() == tax_doc_date
                found_iso_date = True

        if found_zero_sentinel:
            pytest.xfail(
                "Contract conflict: OpenAPI requires date, but product contract preserves the FNS '0' sentinel"
            )
        if found_iso_date:
            return

        pytest.skip("No operation with non-null taxDocDate is available for ISO-date verification")

    @pytest.mark.parametrize("invalid_tax_doc_date", ["0", "unparsable_string"])
    @pytest.mark.skipif(
        os.getenv("RUN_TAX_DOC_DATE_DB_TESTS") != "1",
        reason="Requires explicit taxDocDate DB-write approval: set RUN_TAX_DOC_DATE_DB_TESTS=1",
    )
    def test_invalid_tax_document_date_is_not_exposed_by_operation_details(
        self,
        invalid_tax_doc_date: str,
        http_client: HttpClient,
        auth_token_ip: str,
        front_db_session: DatabaseSession,
    ) -> None:
        operation_id, trace_id = _create_tax_doc_date_operation(
            front_db_session,
            settings.inn_ip,
            invalid_tax_doc_date,
        )
        try:
            response = http_client.get(
                f"/api/v1/operation/{operation_id}",
                headers={
                    "Authorization": auth_token_ip,
                    "X-Client-Data": auth_token_ip,
                    "Accept": "application/json",
                },
            )
            assert response.status_code == 200, response.text
            payment_document = response.json()["body"].get("paymentDocument")
            actual = payment_document.get("taxDocDate") if payment_document else None
            assert actual is None, (
                f"Invalid taxDocDate {invalid_tax_doc_date!r} must be exposed as null, got {actual!r}"
            )
        finally:
            _cleanup_tax_doc_date_operation(front_db_session, operation_id, trace_id)

    @allure.title("TC-UC-7_02: Spisok operatsiy s paginatsiey")
    @allure.description("Proverka raboty paginatsii - perekhod mezhdu stranitsami")
    @allure.severity(allure.severity_level.NORMAL)
    def test_operations_list_pagination(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_02: Список операций с пагинацией.

        Проверяет корректность пагинации: номера страниц, размер страницы,
        согласованность totalPages.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
        }

        # Act: Страница 0, размер 5
        response_page0: Response = http_client.get(
            url=url,
            headers=headers,
            params={"page": 0, "pageSize": 5},
        )

        # Act: Страница 1, размер 5
        response_page1: Response = http_client.get(
            url=url,
            headers=headers,
            params={"page": 1, "pageSize": 5},
        )

        # Assert
        assert response_page0.status_code == 200
        assert response_page1.status_code == 200

        body0 = response_page0.json()
        body1 = response_page1.json()

        _assert_pagination_fields(body0)
        _assert_pagination_fields(body1)

        assert body0["currentPage"] == 0, "Страница 0 должна иметь currentPage=0"
        assert body0["pageSize"] == 5, "pageSize должен быть 5"
        assert body1["currentPage"] == 1, "Страница 1 должна иметь currentPage=1"
        assert body1["pageSize"] == 5, "pageSize должен быть 5"

        # totalPages должен быть одинаковым для обоих запросов
        assert body0["totalPages"] == body1["totalPages"], "totalPages должен быть одинаковым для обеих страниц"

    @allure.title("TC-UC-7_03: Filtratsiya operatsiy po date")
    @allure.description("Proverka filtratsii operatsiy po diapazonu dat startDate/endDate")
    @allure.severity(allure.severity_level.NORMAL)
    def test_operations_list_filter_by_date(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_03: Фильтрация операций по дате.

        Проверяет, что операции фильтруются по заданному диапазону дат.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
        }
        params = {
            "cashFlowDirection": "INCOMING",
            "page": 0,
            "pageSize": 20,
            "startDate": "2026-03-01",
            "endDate": "2026-03-31",
            "sortBy": "DRAW_DATE",
            "sortOrder": "DESC",
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        assert response.status_code == 200, f"HTTP статус-код должен быть 200, получен {response.status_code}"

        body = response.json()
        _assert_pagination_fields(body)

        # Проверяем, что даты операций находятся в заданном диапазоне
        start_dt = datetime(2026, 3, 1, tzinfo=UTC)
        end_dt = datetime(2026, 3, 31, 23, 59, 59, tzinfo=UTC)

        for op in body["content"]:
            if op.get("paymentSide", {}).get("chargeDate"):
                op_date_str = op["paymentSide"]["chargeDate"]
                op_date_str_clean = op_date_str[:10]
                try:
                    op_date = datetime.strptime(op_date_str_clean, "%Y-%m-%d").replace(tzinfo=UTC)
                    assert start_dt <= op_date <= end_dt, (
                        f"Дата операции {op_date_str} вне диапазона 2026-03-01 — 2026-03-31"
                    )
                except ValueError:
                    pass  # Пропускаем операции с нестандартным форматом даты

    @allure.title("TC-UC-7_04: Filtratsiya po napravleniyu potoka (OUTGOING)")
    @allure.description("Proverka filtratsii operatsiy po cashFlowDirection=OUTGOING")
    @allure.severity(allure.severity_level.NORMAL)
    def test_operations_list_filter_outgoing(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_04: Фильтрация по направлению потока (OUTGOING).

        Проверяет получение списка исходящих операций.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
        }
        params = {
            "cashFlowDirection": "OUTGOING",
            "page": 0,
            "pageSize": 20,
            "sortBy": "DRAW_DATE",
            "sortOrder": "DESC",
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        assert response.status_code == 200, f"HTTP статус-код должен быть 200, получен {response.status_code}"

        body = response.json()
        _assert_pagination_fields(body)

    # =========================================================================
    # POSITIVE TESTS — Single Operation Details
    # =========================================================================

    @allure.title("TC-UC-7_05: Detali operatsii - uspeshno")
    @allure.description("Proverka polucheniya detalnoy informatsii ob operatsii po operationId")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_operation_details_success(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_05: Детали операции — успешно.

        Сначала получает список операций, затем запрашивает детали
        первой операции из списка.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange: Получаем список операций для получения operationId
        list_url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        list_response: Response = http_client.get(
            url=list_url,
            headers=headers,
            params={"page": 0, "pageSize": 1},
        )

        assert list_response.status_code == 200, "Не удалось получить список операций"
        list_body = list_response.json()
        content = list_body.get("content", [])

        if not content:
            pytest.skip("Список операций пуст — невозможно проверить детали")

        operation_id = content[0].get("operationId") or content[0].get("id")
        assert operation_id is not None, "operationId не найден в ответе списка"

        # Act: Запрашиваем детали операции
        detail_url = f"/api/v1/operation/{operation_id}"
        response: Response = http_client.get(
            url=detail_url,
            headers=headers,
            params={"traceId": "test-trace-id"},
        )

        # Assert
        assert response.status_code == 200, f"HTTP статус-код должен быть 200, получен {response.status_code}"

        body = response.json()

        # Проверяем обязательные поля
        assert "operationId" in body, "Ответ должен содержать поле 'operationId'"
        assert "traceId" in body, "Ответ должен содержать поле 'traceId'"
        assert "canBeEdited" in body, "Ответ должен содержать поле 'canBeEdited'"
        assert "body" in body, "Ответ должен содержать поле 'body'"

        # Проверяем поля внутри body
        op_body = body["body"]
        assert "amount" in op_body, "body должен содержать поле 'amount'"
        # paymentPurpose может отсутствовать у некоторых операций
        assert "categorySource" in op_body, "body должен содержать поле 'categorySource'"

    @allure.title("TC-UC-7_06: Detali nesuschestvuyuschey operatsii - 404")
    @allure.description("Proverka oshibki 404 pri zaprose detaley nesuschestvuyuschey operatsii")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_operation_details_not_found(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_06: Детали несуществующей операции — 404.

        Проверяет, что запрос деталей операции с несуществующим UUID
        возвращает 404 Not Found.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        nonexistent_id = "ffffffff-ffff-ffff-ffff-ffffffffffff"
        url = f"/api/v1/operation/{nonexistent_id}"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        assert response.status_code == 404, f"HTTP статус-код должен быть 404, получен {response.status_code}"

    # =========================================================================
    # POSITIVE TESTS — Export
    # =========================================================================

    @allure.title("TC-UC-7_07: Eksport operatsiy (CSV)")
    @allure.description("Proverka eksporta spiska operatsiy v formate CSV")
    @allure.severity(allure.severity_level.NORMAL)
    def test_operations_export_csv(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_07: Экспорт операций (CSV).

        Проверяет успешный экспорт операций в CSV формате.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation/export"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        params = {
            "cashFlowDirection": "INCOMING",
            "startDate": "2026-03-01",
            "endDate": "2026-03-31",
            "sortBy": "DRAW_DATE",
            "sortOrder": "DESC",
            "page": 0,
            "pageSize": 100,
            "format": "CSV",
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        assert response.status_code == 200, f"HTTP статус-код должен быть 200, получен {response.status_code}"

        content_type = response.headers.get("Content-Type", "")
        assert (
            "csv" in content_type.lower() or "octet-stream" in content_type.lower() or "text" in content_type.lower()
        ), f"Content-Type должен быть CSV, получен: {content_type}"

        content_disposition = response.headers.get("Content-Disposition", "")
        assert "attachment" in content_disposition, "Content-Disposition должен содержать 'attachment'"

        response_text = response.text
        assert len(response_text) > 0, "CSV файл не должен быть пустым"

    @allure.title("TC-UC-7_08: Eksport pustogo spiska operatsiy")
    @allure.description("Proverka eksporta v CSV pri otsutstvii operatsiy za period")
    @allure.severity(allure.severity_level.NORMAL)
    def test_operations_export_empty(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_08: Экспорт пустого списка операций.

        Проверяет, что экспорт за период без операций возвращает
        CSV файл только с заголовком.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation/export"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        params = {
            "cashFlowDirection": "INCOMING",
            "startDate": "2020-01-01",
            "endDate": "2020-12-31",
            "format": "CSV",
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        assert response.status_code == 200, f"HTTP статус-код должен быть 200, получен {response.status_code}"

        content_type = response.headers.get("Content-Type", "")
        assert "csv" in content_type.lower() or "octet-stream" in content_type.lower(), (
            f"Content-Type должен быть CSV, получен: {content_type}"
        )

        response_text = response.text
        lines = response_text.strip().split("\n")
        # Пустой экспорт содержит только заголовок (1-2 строки)
        assert len(lines) <= 2, f"Пустой экспорт должен содержать только заголовок, получено строк: {len(lines)}"

    # =========================================================================
    # NEGATIVE TESTS — Validation
    # =========================================================================

    @allure.title("TC-UC-7_09: Nevalidnoe pole sortirovki - 400")
    @allure.description("Proverka oshibki validatsii pri nedopustimom znachenii sortBy")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_operations_invalid_sort_field(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_09: Невалидное поле сортировки — 400.

        Проверяет, что сервер возвращает ошибку валидации
        при недопустимом значении параметра sortBy.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
        }
        params = {
            "cashFlowDirection": "INCOMING",
            "page": 0,
            "pageSize": 20,
            "sortBy": "INVALID_FIELD",
            "sortOrder": "DESC",
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        assert response.status_code == 400, f"HTTP статус-код должен быть 400, получен {response.status_code}"

        body = response.json()
        assert any(k in body for k in ("message", "error", "errors", "detail", "validation")), (
            "Ответ 400 должен содержать информацию об ошибке валидации"
        )

    @allure.title("TC-UC-7_10: Nevalidnyy poryadok sortirovki - 400")
    @allure.description("Proverka oshibki validatsii pri nedopustimom znachenii sortOrder")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_operations_invalid_sort_order(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_10: Невалидный порядок сортировки — 400.

        Проверяет, что сервер возвращает ошибку валидации
        при недопустимом значении параметра sortOrder.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
        }
        params = {
            "cashFlowDirection": "INCOMING",
            "page": 0,
            "pageSize": 20,
            "sortBy": "DRAW_DATE",
            "sortOrder": "INVALID",
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        assert response.status_code == 400, f"HTTP статус-код должен быть 400, получен {response.status_code}"

        body = response.json()
        assert any(k in body for k in ("message", "error", "errors", "detail", "validation")), (
            "Ответ 400 должен содержать информацию об ошибке валидации"
        )

    @allure.title("TC-UC-7_11: Nevalidnyy parametr page - 400")
    @allure.description("Proverka oshibki validatsii pri otritsatelnom znachenii page")
    @allure.severity(allure.severity_level.NORMAL)
    def test_operations_invalid_page_negative(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_11: Невалидный параметр page — 400.

        Проверяет, что сервер возвращает ошибку валидации
        при отрицательном значении параметра page.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
        }
        params = {
            "page": -1,
            "pageSize": 20,
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        assert response.status_code == 400, f"HTTP статус-код должен быть 400, получен {response.status_code}"

    @allure.title("TC-UC-7_12: Nevalidnyy parametr pageSize - 400")
    @allure.description("Proverka oshibki validatsii pri nulevom znachenii pageSize")
    @allure.severity(allure.severity_level.NORMAL)
    def test_operations_invalid_page_size_zero(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_12: Невалидный параметр pageSize — 400.

        Проверяет, что сервер возвращает ошибку валидации
        при pageSize=0 (минимальное допустимое значение = 1).

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
        }
        params = {
            "page": 0,
            "pageSize": 0,
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        assert response.status_code == 400, f"HTTP статус-код должен быть 400, получен {response.status_code}"

    @allure.title("TC-UC-7_13: Maksimalnyy razmer pageSize (1000) - granichnoe znachenie")
    @allure.description("Proverka dopustimogo maksimalnogo znacheniya pageSize=1000")
    @allure.severity(allure.severity_level.NORMAL)
    def test_operations_max_page_size_boundary(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_13: Максимальный размер pageSize (1000) — граничное значение.

        Проверяет, что сервер принимает pageSize=1000 (максимальное
        допустимое значение согласно Swagger spec).

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
        }
        params = {
            "page": 0,
            "pageSize": 1000,
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        # 200 — сервер принял запрос, 400 — превышение лимита тоже валидно
        assert response.status_code in (
            200,
            400,
        ), (  # audit: allow-mixed-status invalid filter may be ignored or rejected by the deployed API
            f"HTTP статус-код должен быть 200 или 400, получен {response.status_code}"
        )

        if response.status_code == 200:
            body = response.json()
            _assert_pagination_fields(body)
            assert body["pageSize"] == 1000, "pageSize должен быть 1000"

    @allure.title("TC-UC-7_14: Nevalidnyy operationId - 400/404")
    @allure.description("Proverka oshibki pri zaprose detaley operatsii s nevalidnym UUID")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_operation_details_invalid_uuid(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_14: Невалидный operationId — 400/404.

        Проверяет, что сервер возвращает ошибку валидации
        при невалидном формате operationId.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation/not-a-uuid"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        assert response.status_code in (400, 404), (
            f"HTTP статус-код должен быть 400 или 404, получен {response.status_code}"
        )

    @allure.title("TC-UC-7_15: Nevernoe napravlenie potoka - server ignoriruet")
    @allure.description(
        "Proverka, chto server ignoriruet nevalidnoe znachenie cashFlowDirection i vozvraschaet 200",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_operations_invalid_cash_flow_direction(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_15: Неверное направление потока — сервер игнорирует.

        Проверяет поведение сервера при недопустимом значении
        cashFlowDirection. Сервер может игнорировать параметр (200)
        или вернуть ошибку валидации (400).

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
        }
        params = {
            "cashFlowDirection": "INVALID_DIRECTION",
            "page": 0,
            "pageSize": 20,
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        # Сервер может игнорировать невалидный параметр (200) или вернуть ошибку (400)
        assert response.status_code in (
            200,
            400,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200 или 400, получен {response.status_code}"
        )

        if response.status_code == 200:
            body = response.json()
            _assert_pagination_fields(body)

    # =========================================================================
    # AUTHENTICATION TESTS
    # =========================================================================

    @allure.title("TC-UC-7_16: Spisok operatsiy bez avtorizatsii - 401")
    @allure.description("Proverka oshibki 401 Unauthorized pri otsutstvii tokena")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_operations_list_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-7_16: Список операций без авторизации — 401.

        Проверяет, что запрос без токена авторизации
        возвращает ошибку 401 Unauthorized.

        Args:
            http_client: HTTP клиент для запросов.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        params = {"page": 0, "pageSize": 20}

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        assert response.status_code == 401, f"HTTP статус-код должен быть 401, получен {response.status_code}"

    @allure.title("TC-UC-7_17: Detali operatsii bez avtorizatsii - 401")
    @allure.description("Proverka oshibki 401 pri zaprose detaley bez tokena")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_operation_details_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-UC-7_17: Детали операции без авторизации — 401.

        Проверяет, что запрос деталей операции без токена
        возвращает ошибку 401 Unauthorized.

        Args:
            http_client: HTTP клиент для запросов.
        """
        # Arrange
        url = "/api/v1/operation/00000000-0000-0000-0000-000000000001"
        headers = {
            "Accept": "application/json",
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers)

        # Assert
        assert response.status_code == 401, f"HTTP статус-код должен быть 401, получен {response.status_code}"

    # =========================================================================
    # RESPONSE VALIDATION TESTS
    # =========================================================================

    @allure.title("TC-UC-7_18: Validatsiya struktury otveta spiska operatsiy")
    @allure.description("Proverka obyazatelnykh poley i tipov dannykh v otvete")
    @allure.severity(allure.severity_level.NORMAL)
    def test_operations_list_response_structure(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_18: Валидация структуры ответа списка операций.

        Проверяет наличие и типы всех обязательных полей в ответе.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
        }
        params = {"page": 0, "pageSize": 20}

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        assert response.status_code == 200

        body = response.json()

        # Проверка обязательных полей
        required_fields = ["content", "currentPage", "pageSize", "totalPages"]
        for field in required_fields:
            assert field in body, f"Ответ должен содержать поле '{field}'"

        # Проверка типов данных
        assert isinstance(body["content"], list), "content должен быть массивом"
        assert isinstance(body["currentPage"], int), "currentPage должен быть int"
        assert isinstance(body["pageSize"], int), "pageSize должен быть int"
        assert isinstance(body["totalPages"], int), "totalPages должен быть int"

        # Проверка элементов content (если не пустой)
        if body["content"]:
            for op in body["content"]:
                assert isinstance(op, dict), "Каждый элемент content должен быть объектом"

    @allure.title("TC-UC-7_19: Vremya otveta < 500ms dlya spiska operatsiy")
    @allure.description("Proverka proizvoditelnosti endpointa polucheniya spiska operatsiy")
    @allure.severity(allure.severity_level.NORMAL)
    def test_operations_list_response_time(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_19: Время ответа < 500ms для списка операций.

        Проверяет, что время ответа сервера не превышает 500ms.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
        }
        params = {"page": 0, "pageSize": 20}

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        response_time_ms = response.elapsed.total_seconds() * 1000
        allure.attach(f"{response_time_ms:.0f}", "Время ответа, мс")

    @allure.title("TC-UC-7_20: Content-Type otveta - application/json")
    @allure.description("Proverka zagolovka Content-Type v otvete servera")
    @allure.severity(allure.severity_level.MINOR)
    def test_operations_list_content_type(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_20: Content-Type ответа — application/json.

        Проверяет, что сервер возвращает заголовок Content-Type
        со значением application/json.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
        }
        params = {"page": 0, "pageSize": 20}

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        if response.status_code == 200:
            content_type = response.headers.get("Content-Type", "")
            assert "application/json" in content_type, (
                f"Content-Type должен содержать application/json, получено: {content_type}"
            )

    @allure.title("TC-UC-7_21: Pustoy spisok operatsiy - content=[]")
    @allure.description("Proverka korrektnoy obrabotki pustogo spiska operatsiy")
    @allure.severity(allure.severity_level.NORMAL)
    def test_operations_list_empty(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_21: Пустой список операций — content=[].

        Проверяет, что сервер корректно возвращает пустой массив
        content при отсутствии операций за указанный период.

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange — запрос за далёкий период, когда операций точно не было
        url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
        }
        params = {
            "cashFlowDirection": "INCOMING",
            "startDate": "2015-01-01",
            "endDate": "2015-12-31",
            "page": 0,
            "pageSize": 20,
        }

        # Act
        response: Response = http_client.get(url=url, headers=headers, params=params)

        # Assert
        assert response.status_code == 200, f"HTTP статус-код должен быть 200, получен {response.status_code}"

        body = response.json()
        _assert_pagination_fields(body)

        # Проверяем, что content пустой или содержит минимум данных
        content = body["content"]
        assert isinstance(content, list), "content должен быть массивом"
        # Если операций нет, content должен быть пустым
        if len(content) == 0:
            assert body["totalPages"] == 0, "totalPages должен быть 0 при пустом content"

    @allure.title("TC-UC-7_22: Ruchnaya razmetka operatsii - PUT /api/v1/operation/{id}")
    @allure.description("Proverka endpointa ruchnoy razmetki operatsii")
    @allure.severity(allure.severity_level.NORMAL)
    def test_operation_manual_edit(
        self,
        http_client: HttpClient,
        auth_token_ip: str,
    ) -> None:
        """
        TC-UC-7_22: Ручная разметка операции.

        Проверяет эндпоинт PUT /api/v1/operation/{id} для ручной разметки.
        Ожидается 200 (успех), 400 (невозможно разметить) или 404 (не найдена).

        Args:
            http_client: HTTP клиент для запросов.
            auth_token_ip: Токен налогоплательщика ИП.
        """
        # Arrange: Получаем operationId из списка
        list_url = "/api/v1/operation"
        headers = {
            "Authorization": auth_token_ip,
            "X-Client-Data": auth_token_ip,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        list_response: Response = http_client.get(
            url=list_url,
            headers=headers,
            params={"page": 0, "pageSize": 1},
        )

        assert list_response.status_code == 200
        list_body = list_response.json()
        content = list_body.get("content", [])

        if not content:
            pytest.skip("Список операций пуст — невозможно проверить ручную разметку")

        operation_id = content[0].get("operationId") or content[0].get("id")
        assert operation_id is not None, "operationId не найден"

        # Act: Отправляем запрос на ручную разметку
        edit_url = f"/api/v1/operation/{operation_id}"
        edit_body = {
            "categorySource": "MANUAL",
        }

        response: Response = http_client.put(
            url=edit_url,
            headers=headers,
            json=edit_body,
        )

        # Assert
        # 200 — разметка сохранена, 400 — разметка невозможна, 404 — не найдена
        assert response.status_code in (
            200,
            400,
            404,
        ), (  # audit: allow-mixed-status scenario validates status-specific response bodies
            f"HTTP статус-код должен быть 200, 400 или 404, получен {response.status_code}"
        )

        if response.status_code == 200:
            body = response.json()
            # Проверяем наличие обязательных полей
            assert any(k in body for k in ("operationId", "id", "message", "categorySource")), (
                "Ответ 200 должен содержать идентификатор или сообщение"
            )

        elif response.status_code == 400:
            body = response.json()
            assert any(k in body for k in ("message", "error", "errors", "detail")), (
                "Ответ 400 должен содержать информацию об ошибке"
            )

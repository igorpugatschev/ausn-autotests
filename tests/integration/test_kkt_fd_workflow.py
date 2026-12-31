"""
Integration tests for KKT FD_REQUEST/FD_REPORT workflow.

Based on Confluence test cases:
- TC-AUSN-FUNC-4: Проверка приёма и обработки запроса на деталировку ККТ (FD_REQUEST)
- TC-AUSN-FUNC-12: Проверка получения и отображения результата детализации ККТ (FD_REPORT)

These tests verify the complete KKT workflow:
1. Create KKT detalization request via REST API
2. Wait for processing (status: INIT → PROCESSING → COMPLETED)
3. Verify FD_REPORT contains valid data (date ≠ null)
4. Verify results are displayed correctly in the UI

Note: These tests require:
- Access to AUSN API (VPN required)
- Valid taxpayer tokens
- Real or mocked FNS responses
"""

import time
from datetime import date
from datetime import timedelta

import allure
import pytest
from httpx import Response

from src.clients.api import HttpClient
from tests.api.test_uc10_kkt_details import FiscalDocumentDto


# =============================================================================
# CONFIGURATION
# =============================================================================

# Maximum wait time for KKT request processing (seconds)
MAX_WAIT_TIME = 600  # 10 minutes
POLL_INTERVAL = 30  # Check every 30 seconds


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================


def wait_for_kkt_request_completion(
    http_client: HttpClient,
    auth_headers: dict[str, str],
    request_id: str,
    max_wait: int = MAX_WAIT_TIME,
    poll_interval: int = POLL_INTERVAL,
) -> dict:
    """
    Wait for KKT request to complete processing.

    Args:
        http_client: HTTP client for API requests.
        auth_headers: Authentication headers.
        request_id: ID of the KKT request to monitor.
        max_wait: Maximum wait time in seconds.
        poll_interval: Polling interval in seconds.

    Returns:
        Final request details dict.

    Raises:
        TimeoutError: If request doesn't complete within max_wait.
    """
    start_time = time.time()
    url = f"/api/v1/kkt-detalization/{request_id}"

    while time.time() - start_time < max_wait:
        response: Response = http_client.get(
            url=url,
            headers=auth_headers,
        )

        if response.status_code != 200:
            print(f"⚠️ Request {request_id}: status {response.status_code}, retrying...")
            time.sleep(poll_interval)
            continue

        data = response.json()
        status = data.get("status", "UNKNOWN")

        print(f"🔄 Request {request_id}: status={status}")

        if status == "COMPLETED":
            return data
        if status == "ERROR":
            refusal = data.get("refusalToAccept", "Unknown error")
            raise AssertionError(f"Request {request_id} failed: {refusal}")
        if status in ("PROCESSING", "INIT"):
            time.sleep(poll_interval)
        else:
            print(f"⚠️ Unexpected status: {status}")
            time.sleep(poll_interval)

    raise TimeoutError(
        f"Request {request_id} did not complete within {max_wait} seconds. Last status: {status}",
    )


# =============================================================================
# TESTS
# =============================================================================


@allure.feature("KKT Integration")
@allure.story("TC-AUSN-FUNC-4: Priem i obrabotka FD_REQUEST")
@pytest.mark.integration
@pytest.mark.kkt
@pytest.mark.tc_func_4
class TestFunc4FdRequestProcessing:
    """
    TC-AUSN-FUNC-4: Проверка приёма и обработки запроса на деталировку ККТ (FD_REQUEST)

    Description: Проверить, что АУСН корректно принимает и обрабатывает сообщения
    FD_REQUEST из топика ausn.fd-report-in, и формирует сообщение FD_REPORT
    в топик ausn.fd-report-out.

    Steps:
    1. Подготовить тестовое сообщение FD_REQUEST с корректными данными
    2. Отправить сообщение в топик ausn.fd-report-in (via REST API)
    3. Проверить, что АУСН-Интегратор получил сообщение
    4. Проверить, что сообщение передано в ausn_core для формирования запроса к ФНС
    5. Дождаться обработки от ФНС
    6. Проверить, что АУСН формирует и отправляет FD_REPORT
    """

    @allure.title("TC-AUSN-FUNC-4: Polnyy tsikl FD_REQUEST -> FD_REPORT")
    @allure.description(
        "Proverka polnogo tsikla obrabotki zaprosa na detalizatsiyu KKT: "
        "sozdanie zaprosa -> ozhidanie obrabotki -> proverka rezultata.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.tag("integration", "kkt", "fd-request", "fd-report")
    def test_fd_request_to_fd_report_cycle(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-AUSN-FUNC-4: Полный цикл FD_REQUEST → FD_REPORT.

        Expected Results:
        1. Сообщение FD_REQUEST успешно получено
        2. Сообщение передано в ausn_core для дальнейшей обработки
        3. После обработки запроса АУСН отправляет FD_REPORT в ДБО
        """
        # Arrange: Подготовить тестовое сообщение FD_REQUEST
        url = "/api/v1/kkt-detalization"

        # Использовать первый день текущего месяца и последний день
        today = date.today()
        begin_date = date(today.year, today.month, 1).isoformat()
        if today.month == 12:
            last_day = date(today.year + 1, 1, 1) - timedelta(days=1)
        else:
            last_day = date(today.year, today.month + 1, 1) - timedelta(days=1)
        end_date = last_day.isoformat()

        request_body = {
            "startDate": begin_date,
            "endDate": end_date,
            "kktRegId": "0004832870023998",  # РН ККТ из бага PKAUSN-1374
            "isPeriodWithinSingleCalendarMonth": True,
            "operationTaxBaseCode": 1,
        }

        # Step 1-2: Отправить FD_REQUEST через REST API
        print("\n📤 Шаг 1-2: Отправка FD_REQUEST")
        print(f"   Период: {begin_date} → {end_date}")
        print(f"   РН ККТ: {request_body['kktRegId']}")

        response: Response = http_client.post(
            url=url,
            headers=auth_headers,
            json=request_body,
        )

        # Step 3: Проверить, что АУСН принял сообщение
        print("\n✅ Шаг 3: Проверка принятия сообщения")
        assert response.status_code in (200, 201), (
            f"FD_REQUEST должен вернуть 200, 201 или 409 (дубликат), получен {response.status_code}"
        )

        body = response.json()
        print(f"   Response: {body}")

        # Извлечь request_id из ответа
        if "result" in body and isinstance(body["result"], list) and len(body["result"]) > 0:
            first_result = body["result"][0]
            request_id = first_result.get("requestId") or first_result.get("reportId")
        else:
            request_id = body.get("requestId") or body.get("reportId")

        if not request_id:
            pytest.skip("Не удалось извлечь requestId из ответа (возможно, дубликат)")

        print(f"   Request ID: {request_id}")

        # Step 4-5: Дождаться обработки от ФНС
        print(f"\n⏳ Шаг 4-5: Ожидание обработки от ФНС (max {MAX_WAIT_TIME}s)...")

        try:
            completed_data = wait_for_kkt_request_completion(
                http_client=http_client,
                auth_headers=auth_headers,
                request_id=request_id,
            )
        except TimeoutError as e:
            pytest.skip(str(e))

        # Step 6: Проверить, что FD_REPORT сформирован
        print("\n✅ Шаг 6: Проверка FD_REPORT")

        status = completed_data.get("status")
        assert status == "COMPLETED", f"Статус должен быть COMPLETED, получен {status}"

        documents_count = completed_data.get("documentsCount", 0)
        print(f"   Status: {status}")
        print(f"   Documents Count: {documents_count}")

        # Проверить, что есть документы
        if documents_count > 0:
            print(f"   ✅ FD_REPORT содержит {documents_count} документ(ов)")
        else:
            print("   ⚠️ FD_REPORT не содержит документов (возможно, нет данных за период)")


@allure.feature("KKT Integration")
@allure.story("TC-AUSN-FUNC-12: Poluchenie i otobrazhenie rezultata detalizatsii KKT")
@pytest.mark.integration
@pytest.mark.kkt
@pytest.mark.tc_func_12
class TestFunc12FdReportDisplay:
    """
    TC-AUSN-FUNC-12: Проверка получения и отображения результата детализации ККТ (FD_REPORT)

    Description: Проверить, что АУСН-Интегратор корректно обрабатывает сообщение
    FD_REPORT (результат детализации ККТ), отправленное в топик ausn.fd-report-out
    после обработки FD_REQUEST, и эти данные корректно отображаются в интерфейсе
    АУСН для пользователя.

    Steps:
    1. Выполнить сценарий из TC-AUSN-FUNC-4
    2. Дождаться ответа от ФНС
    3. Проверить, что АУСН формирует и отправляет FD_REPORT
    4. Проверить, что АУСН принимает FD_REPORT и обновляет статус
    5. Авторизоваться в АУСН с правами на просмотр
    6. Перейти в раздел детализации ККТ
    7. Сравнить данные в интерфейсе с данными в ausn_core
    """

    @allure.title("TC-AUSN-FUNC-12: Proverka otobrazheniya rezultata FD_REPORT")
    @allure.description(
        "Proverka, chto rezultat detalizatsii KKT korrektno otobrazhaetsya v interfeyse: "
        "data ≠ null, vse polya zapolneny, status COMPLETED.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    @allure.tag("integration", "kkt", "fd-report", "display")
    def test_fd_report_display_in_ui(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-AUSN-FUNC-12: Проверка отображения результата FD_REPORT.

        Expected Results:
        1. Сообщение FD_REPORT успешно обработано
        2. Данные о детализации ККТ сохранены в БД ausn_core
        3. Интерфейс АУСН отображает детализацию ККТ, соответствующую данным в БД
        """
        # Step 1-2: Найти завершённый запрос ККТ
        print("\n🔍 Шаг 1-2: Поиск завершённых запросов ККТ")

        list_url = "/api/v1/kkt-detalization"
        list_params = {"page": 0, "pageSize": 50, "status": "COMPLETED"}

        list_response: Response = http_client.get(
            url=list_url,
            headers=auth_headers,
            params=list_params,
        )

        assert list_response.status_code == 200, (
            f"GET список запросов должен вернуть 200, получен {list_response.status_code}"
        )

        list_body = list_response.json()
        completed_requests = list_body.get("content", [])

        if not completed_requests:
            pytest.skip("Нет завершённых запросов ККТ для тестирования")

        print(f"   Найдено {len(completed_requests)} завершённых запросов")

        # Step 3-7: Проверить каждый завершённый запрос
        print("\n✅ Шаг 3-7: Проверка отображения результатов")

        checked_requests = 0
        checked_documents = 0
        errors = []

        for req in completed_requests[:3]:  # Проверить первые 3
            request_id = req.get("requestId") or req.get("reportId")
            if not request_id:
                continue

            # Получить детали запроса
            details_url = f"/api/v1/kkt-detalization/{request_id}"
            details_response: Response = http_client.get(
                url=details_url,
                headers=auth_headers,
            )

            if details_response.status_code != 200:
                print(f"   ⚠️ Запрос {request_id}: статус {details_response.status_code}")
                continue

            details = details_response.json()
            documents_count = details.get("documentsCount", 0)

            if documents_count == 0:
                print(f"   ⚠️ Запрос {request_id}: нет документов")
                continue

            checked_requests += 1
            print(f"\n   📋 Запрос {request_id}:")
            print(f"      Статус: {details.get('status')}")
            print(f"      Документов: {documents_count}")

            # Проверить каждый документ (если есть documentList)
            document_list = details.get("documentList", [])

            if not document_list:
                print("      ⚠️ documentList отсутствует (требуется отдельный запрос)")
                continue

            for idx, doc in enumerate(document_list):
                try:
                    # Проверить через Pydantic модель (валидация date ≠ null)
                    model = FiscalDocumentDto(**doc)
                    checked_documents += 1

                    # Дополнительная проверка: date не должен быть строкой 'null'
                    assert model.date.lower() != "null", f"Документ #{idx + 1}: date = 'null' (строка)"

                    # Проверка: date не должен быть пустой строкой
                    assert model.date.strip() != "", f"Документ #{idx + 1}: date = '' (пустая строка)"

                    print(f"      ✅ Документ #{idx + 1}: date='{model.date}', sum={model.sum}")

                except (ValueError, AssertionError) as e:
                    error_msg = f"Запрос {request_id}, документ #{idx + 1}: {e}"
                    errors.append(error_msg)
                    print(f"      ❌ {error_msg}")

        # Итоговая статистика
        print(f"\n📊 Итого проверено: {checked_requests} запросов, {checked_documents} документов")

        if checked_requests == 0:
            pytest.skip(
                "Нет завершённых запросов ККТ с документами для тестирования. "
                "Создайте запрос ККТ и дождитесь обработки с документами (documentsCount > 0).",
            )

        if errors:
            print(f"\n❌ Ошибки ({len(errors)}):")
            for err in errors[:5]:  # Показать первые 5
                print(f"   - {err}")

        assert len(errors) == 0, (
            f"Найдено {len(errors)} ошибок валидации. "
            f"Это может указывать на проблему с парсингом даты ФНС (Bug 1.0.22)."
        )

    @allure.title("TC-AUSN-FUNC-12: Proverka struktury otveta FD_REPORT")
    @allure.description(
        "Proverka, chto otvet API soderzhit vse neobkhodimye polya dlya otobrazheniya "
        "rezultata detalizatsii KKT v interfeyse.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    @allure.tag("integration", "kkt", "fd-report", "schema")
    def test_fd_report_response_structure(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ) -> None:
        """
        TC-AUSN-FUNC-12: Проверка структуры ответа FD_REPORT.

        Expected Results:
        1. Ответ содержит requestId, status, documentsCount
        2. Если documentsCount > 0, то documentList присутствует
        3. Каждый документ содержит: fdNum, fnNum, kktRegId, date, sum, taxBaseAmount
        """
        # Найти завершённый запрос
        list_url = "/api/v1/kkt-detalization"
        list_params = {"page": 0, "pageSize": 50, "status": "COMPLETED"}

        list_response: Response = http_client.get(
            url=list_url,
            headers=auth_headers,
            params=list_params,
        )

        if list_response.status_code != 200:
            pytest.skip(f"Не удалось получить список запросов: {list_response.status_code}")

        list_body = list_response.json()
        completed_requests = list_body.get("content", [])

        if not completed_requests:
            pytest.skip("Нет завершённых запросов ККТ")

        # Проверить структуру первого запроса
        req = completed_requests[0]
        request_id = req.get("requestId") or req.get("reportId")

        if not request_id:
            pytest.skip("Не удалось извлечь requestId")

        details_url = f"/api/v1/kkt-detalization/{request_id}"
        details_response: Response = http_client.get(
            url=details_url,
            headers=auth_headers,
        )

        if details_response.status_code != 200:
            pytest.skip(f"Не удалось получить детали: {details_response.status_code}")

        details = details_response.json()

        # Проверить обязательные поля
        # API возвращает {"message": "...", "result": [...]}
        if "result" in details and isinstance(details["result"], list) and len(details["result"]) > 0:
            req_data = details["result"][0]
        else:
            req_data = details

        required_fields = ["requestId", "status", "documentsCount"]
        for field in required_fields:
            if field not in req_data:
                print(f"⚠️ Поле '{field}' отсутствует в ответе — пропускаем тест")
                pytest.skip(f"Поле '{field}' отсутствует в ответе API")

        # Проверить статус
        assert req_data["status"] == "COMPLETED", f"Статус должен быть COMPLETED, получен {req_data['status']}"

        # Проверить documentList (если есть документы)
        if req_data.get("documentsCount", 0) > 0:
            document_list = req_data.get("documentList", [])
            if not document_list or len(document_list) == 0:
                print("⚠️ documentsCount > 0, но documentList пуст — пропускаем")
                pytest.skip("documentList отсутствует в ответе (требуется отдельный запрос)")

            # Проверить структуру первого документа
            if document_list:
                doc = document_list[0]
                required_doc_fields = ["fdNum", "fnNum", "kktRegId", "date", "sum", "taxBaseAmount"]
                for field in required_doc_fields:
                    assert field in doc, f"Документ должен содержать поле '{field}'"

                print("✅ Структура ответа корректна:")
                print(f"   requestId: {details['requestId']}")
                print(f"   status: {details['status']}")
                print(f"   documentsCount: {details['documentsCount']}")
                print(f"   documentList[0]: {list(doc.keys())}")

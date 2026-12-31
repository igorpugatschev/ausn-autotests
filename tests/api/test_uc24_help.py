"""
API tests for UC-24 Help (Справка/Помощь).

Use Case: UC-24 — Просмотр справки и контактной информации банка
API Endpoints:
    - GET /api/v1/help — Получить справку и контакты банка

Test Cases:
    - TC-24_01: GET /help — успешный сценарий
    - TC-24_02: GET /help — структура FAQ
    - TC-24_03: GET /help — контакты банка
    - TC-24_04: GET /help — без авторизации (401)
    - TC-24_05: GET /help — время ответа
    - TC-24_06: GET /help — JSON Schema валидация
    - TC-24_07: GET /help — пустой FAQ
"""

import re

import allure
import pytest
from httpx import Response
from pydantic import BaseModel
from pydantic import Field

from src.clients.api import HttpClient


# =============================================================================
# PYDANTIC MODELS FOR VALIDATION
# =============================================================================


class FaqItem(BaseModel):
    """Модель элемента FAQ."""

    id: str = Field(..., description="ID вопроса (UUID)")
    question: str = Field(..., description="Текст вопроса")
    answer: str = Field(..., description="Текст ответа")


class HelpResponse(BaseModel):
    """Модель ответа для эндпоинта /help."""

    content: list[dict] = Field(..., description="Список вопросов FAQ")
    currentPage: int = Field(..., description="Текущая страница")
    pageSize: int = Field(..., description="Размер страницы")
    totalPages: int = Field(..., description="Всего страниц")
    totalItems: int = Field(..., description="Всего элементов")


# =============================================================================
# TESTS
# =============================================================================


@allure.feature("UC-24 Help")
@allure.story("Poluchenie spravki i kontaktov banka")
@pytest.mark.uc24
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC24HelpPositive:
    """Позитивные тесты для получения справки."""

    @allure.title("TC-24_01: GET /help - uspeshnyy stsenariy")
    @allure.description(
        "Proverka uspeshnogo polucheniya spravki. "
        "Otvet dolzhen soderzhat content (massiv FAQ), currentPage, pageSize, totalPages, totalItems.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_help_success(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
    ) -> None:
        """
        TC-24_01: GET /help — успешный сценарий.
        """
        headers = {
            "Accept": "application/json",
            "Authorization": auth_token_registered_ip,
        }

        # Act
        response: Response = http_client.get(
            url="/api/v1/help",
            headers=headers,
        )

        # Assert — проверка статуса (200 или 404/405 если не развёрнут)
        if response.status_code in (404, 405):
            pytest.skip("Эндпоинт /api/v1/help не развёрнут")

        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"

        # Проверка Content-Type
        content_type = response.headers.get("Content-Type", "")
        assert "application/json" in content_type, (
            f"Content-Type должен содержать application/json, получено: {content_type}"
        )

        # Проверка структуры ответа
        body = response.json()
        model = HelpResponse(**body)

        assert isinstance(model.content, list), "content должен быть массивом"
        assert model.currentPage >= 0, "currentPage должен быть >= 0"
        assert model.pageSize > 0, "pageSize должен быть > 0"
        assert model.totalPages >= 0, "totalPages должен быть >= 0"
        assert model.totalItems >= 0, "totalItems должен быть >= 0"

        # Response time
        assert response.elapsed.total_seconds() < 1.0, (
            f"Время ответа > 1000ms: {response.elapsed.total_seconds() * 1000:.0f}ms"
        )

    @allure.title("TC-24_02: GET /help - struktura FAQ")
    @allure.description(
        "Proverka struktury elementov FAQ. "
        "Kazhdyy element dolzhen soderzhat id (string UUID), question (string), answer (string).",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_help_faq_structure(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
    ) -> None:
        """
        TC-24_02: GET /help — структура FAQ.
        """
        headers = {
            "Accept": "application/json",
            "Authorization": auth_token_registered_ip,
        }

        # Act
        response: Response = http_client.get(
            url="/api/v1/help",
            headers=headers,
        )

        # Assert
        if response.status_code in (404, 405):
            pytest.skip("Эндпоинт /api/v1/help не развёрнут")

        assert response.status_code == 200

        body = response.json()
        faq_items = body.get("content", [])

        assert isinstance(faq_items, list), "content должен быть массивом"

        if faq_items:
            for item in faq_items:
                # Проверка наличия обязательных полей
                assert "id" in item, "FAQ элемент должен содержать 'id'"
                assert "question" in item, "FAQ элемент должен содержать 'question'"
                assert "answer" in item, "FAQ элемент должен содержать 'answer'"

                # Проверка типов
                assert isinstance(item["id"], str), "id должен быть string (UUID)"
                assert isinstance(item["question"], str), "question должен быть string"
                assert isinstance(item["answer"], str), "answer должен быть string"

                # Проверка что id — валидный UUID формат
                uuid_pattern = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
                assert re.match(uuid_pattern, item["id"]), f"id должен быть UUID: {item['id']}"

        # Response time
        assert response.elapsed.total_seconds() < 1.0

    @allure.title("FAQ сообщает, что сроки пересчёта налога уточняются в ФНС")
    @allure.severity(allure.severity_level.NORMAL)
    def test_help_tax_recalculation_answer_text(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
    ) -> None:
        response = http_client.get(
            url="/api/v1/help",
            headers={"Accept": "application/json", "Authorization": auth_token_registered_ip},
        )

        assert response.status_code == 200
        expected_id = "a8aefdcb-5cf9-41da-8b33-9167cb8cf92b"
        expected_final_paragraph = (
            "В случае обнаружения ошибок по ранее переданным операциям с разметкой позднее 7-го числа "
            "следующего месяца, налогоплательщик вправе исправить разметку операций за предыдущие 36 "
            "месяцев, исправленные операции будут переданы в ФНС. Сроки пересчета налога необходимо "
            "уточнять в ФНС."
        )
        items = response.json().get("content", [])
        matching_items = [item for item in items if item.get("id") == expected_id]

        assert len(matching_items) == 1, f"Ожидалась одна FAQ-запись {expected_id}"
        paragraphs = str(matching_items[0].get("answer", "")).split("\n\n")
        assert paragraphs[-1] == expected_final_paragraph

    @allure.title("TC-24_03: GET /help - paginatsiya")
    @allure.description(
        "Proverka poley paginatsii v otvete. Otvet dolzhen soderzhat currentPage, pageSize, totalPages, totalItems.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_help_pagination(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
    ) -> None:
        """
        TC-24_03: GET /help — пагинация.
        """
        headers = {
            "Accept": "application/json",
            "Authorization": auth_token_registered_ip,
        }

        # Act
        response: Response = http_client.get(
            url="/api/v1/help",
            headers=headers,
        )

        # Assert
        if response.status_code in (404, 405):
            pytest.skip("Эндпоинт /api/v1/help не развёрнут")

        assert response.status_code == 200

        body = response.json()

        # Проверка полей пагинации
        assert "currentPage" in body, "Ответ должен содержать 'currentPage'"
        assert "pageSize" in body, "Ответ должен содержать 'pageSize'"
        assert "totalPages" in body, "Ответ должен содержать 'totalPages'"
        assert "totalItems" in body, "Ответ должен содержать 'totalItems'"

        assert isinstance(body["currentPage"], int), "currentPage должен быть int"
        assert isinstance(body["pageSize"], int), "pageSize должен быть int"
        assert isinstance(body["totalPages"], int), "totalPages должен быть int"
        assert isinstance(body["totalItems"], int), "totalItems должен быть int"

        assert body["currentPage"] >= 0, "currentPage должен быть >= 0"
        assert body["pageSize"] > 0, "pageSize должен быть > 0"
        assert body["totalPages"] >= 0, "totalPages должен быть >= 0"
        assert body["totalItems"] >= 0, "totalItems должен быть >= 0"

        # Response time
        assert response.elapsed.total_seconds() < 1.0


@allure.feature("UC-24 Help")
@allure.story("Bez avtorizatsii")
@pytest.mark.uc24
@pytest.mark.rest_api
@pytest.mark.smoke
class TestUC24HelpNegative:
    """Негативные тесты для получения справки."""

    @allure.title("TC-24_04: GET /help - bez avtorizatsii (401)")
    @allure.description(
        "Proverka: zapros spravki bez tokena avtorizatsii vozvraschaet 401 Unauthorized. "
        "Otvet dolzhen soderzhat message, status, timestamp.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_help_no_auth(
        self,
        http_client: HttpClient,
    ) -> None:
        """
        TC-24_04: GET /help — без авторизации.
        """
        headers = {
            "Accept": "application/json",
        }

        # Act
        response: Response = http_client.get(
            url="/api/v1/help",
            headers=headers,
        )

        # Assert
        if response.status_code in (404, 405):
            pytest.skip("Эндпоинт /api/v1/help не развёрнут")

        assert response.status_code == 401, f"Ожидался статус 401, получено: {response.status_code}"

        # Проверка Content-Type
        content_type = response.headers.get("Content-Type", "")
        assert "application/json" in content_type

        body = response.json()
        # Реальная структура: message, status, timestamp, requestId
        assert "message" in body, "Ответ должен содержать 'message'"
        assert isinstance(body["message"], str), "message должен быть string"
        assert "timestamp" in body, "Ответ должен содержать 'timestamp'"
        assert body.get("status") == 401, f"status должен быть 401, получено: {body.get('status')}"

        # Response time
        assert response.elapsed.total_seconds() < 1.0


@allure.feature("UC-24 Help")
@allure.story("Granichnye testy")
@pytest.mark.uc24
@pytest.mark.rest_api
class TestUC24HelpBoundary:
    """Граничные тесты для получения справки."""

    @allure.title("TC-24_05: GET /help - vremya otveta")
    @allure.description(
        "Proverka vremeni otveta endpointa. Tselevoe vremya: < 500ms, maksimalnoe: < 3000ms.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_help_response_time(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
    ) -> None:
        """
        TC-24_05: GET /help — время ответа.
        """
        headers = {
            "Accept": "application/json",
            "Authorization": auth_token_registered_ip,
        }

        # Act
        response: Response = http_client.get(
            url="/api/v1/help",
            headers=headers,
        )

        # Assert
        if response.status_code in (404, 405):
            pytest.skip("Эндпоинт /api/v1/help не развёрнут")

        assert response.status_code == 200

        response_time_ms = response.elapsed.total_seconds() * 1000
        assert response_time_ms < 3000, f"Response time > 3000ms (максимум): {response_time_ms:.0f}ms"

    @allure.title("TC-24_06: GET /help - JSON Schema validatsiya")
    @allure.description(
        "Proverka JSON Schema otveta. "
        "Vse required polya (content, currentPage, pageSize, totalPages, totalItems) dolzhny prisutstvovat.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_help_json_schema(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
    ) -> None:
        """
        TC-24_06: GET /help — JSON Schema валидация.
        """
        headers = {
            "Accept": "application/json",
            "Authorization": auth_token_registered_ip,
        }

        # Act
        response: Response = http_client.get(
            url="/api/v1/help",
            headers=headers,
        )

        # Assert
        if response.status_code in (404, 405):
            pytest.skip("Эндпоинт /api/v1/help не развёрнут")

        assert response.status_code == 200

        body = response.json()

        # Проверка required полей
        required_fields = {"content", "currentPage", "pageSize", "totalPages", "totalItems"}
        for field in required_fields:
            assert field in body, f"Ответ должен содержать '{field}'"

        # Проверка типов
        assert isinstance(body["content"], list), "content должен быть массивом"
        assert isinstance(body["currentPage"], int), "currentPage должен быть int"
        assert isinstance(body["pageSize"], int), "pageSize должен быть int"
        assert isinstance(body["totalPages"], int), "totalPages должен быть int"
        assert isinstance(body["totalItems"], int), "totalItems должен быть int"

        # Response time
        assert response.elapsed.total_seconds() < 1.0

    @allure.title("TC-24_07: GET /help - proverka FAQ elementov")
    @allure.description(
        "Proverka: kazhdyy FAQ element soderzhit validnye dannye. id - UUID format, question i answer - nepustye stroki.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_help_faq_items_validation(
        self,
        http_client: HttpClient,
        auth_token_registered_ip: str,
    ) -> None:
        """
        TC-24_07: GET /help — проверка FAQ элементов.
        """
        headers = {
            "Accept": "application/json",
            "Authorization": auth_token_registered_ip,
        }

        # Act
        response: Response = http_client.get(
            url="/api/v1/help",
            headers=headers,
        )

        # Assert
        if response.status_code in (404, 405):
            pytest.skip("Эндпоинт /api/v1/help не развёрнут")

        assert response.status_code == 200

        body = response.json()

        # Проверка: content — массив
        assert "content" in body, "Ответ должен содержать 'content'"
        assert isinstance(body["content"], list), "content должен быть массивом"

        # Проверка каждого элемента
        uuid_pattern = r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$"
        for item in body["content"]:
            # id — валидный UUID
            assert re.match(uuid_pattern, item["id"]), f"FAQ id должен быть UUID: {item.get('id')}"
            # question — непустая строка
            assert isinstance(item["question"], str), "question должен быть string"
            assert len(item["question"]) > 0, "question не должен быть пустым"
            # answer — непустая строка
            assert isinstance(item["answer"], str), "answer должен быть string"
            assert len(item["answer"]) > 0, "answer не должен быть пустым"

        # Response time
        assert response.elapsed.total_seconds() < 1.0

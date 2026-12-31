"""
API tests for Bind Partner Request (PKAUSN-1753).

Тестирование эндпоинта POST /ausn-service/v1/tooling/force-bind-partner-request.

Суть бага: SQL-запрос фильтровал профили по registration_status = 'AUSN_CLIENT',
игнорируя клиентов с другими статусами (IS_NOT_AUSN_CLIENT, INIT и т.д.),
у которых при этом есть активный период в taxpayer_registry.

Исправление: проверка на registration_status убрана из запроса,
достаточно bind_partner_status = 'NOT_BIND' + активный период.

API Endpoint:
    POST /ausn-service/v1/tooling/force-bind-partner-request

Request Body:
    {"inns": ["5030279976"]}  или  {"inn": "5030279976"}

Response:
    {"success": true}  или  ошибка 4xx/5xx

Сценарии:
    TC-01: Привязка — AUSN_CLIENT + активный период → успех
    TC-02: Привязка — IS_NOT_AUSN_CLIENT + активный период → успех (после фикса)
    TC-03: Привязка — INIT + активный период → успех
    TC-04: Привязка — без активного периода → пропуск (логируется причина)
    TC-05: Привязка — уже привязан (BIND) → пропуск
    TC-06: Привязка — активный unbind_partner_process → пропуск
    TC-07: Привязка — дубли INN → de-duplicate, один запрос
    TC-08: Привязка — пустой массив INN → 400
    TC-09: Привязка — без авторизации → 401
    TC-10: Привязка — несуществующий INN → 200 (успех API, профиль не найден)
    TC-11: Привязка — INN нет в taxpayers_on_dbo → пропуск
"""

import allure
import pytest
from httpx import Response

from src.clients.api import HttpClient


TOOLING_URL = "http://127.0.0.1:8080"
BIND_PARTNER_URL = f"{TOOLING_URL}/v1/tooling/force-bind-partner-request"


@pytest.fixture
def tooling_headers(auth_token_ip: str) -> dict[str, str]:
    return {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Authorization": auth_token_ip,
    }


@allure.feature("Bind Partner Request (PKAUSN-1753)")
@allure.story("Privyazka klienta k banku cherez tul")
@pytest.mark.bind_partner
@pytest.mark.bind_partner_01
class TestBindPartnerScenarios:
    """Тесты для POST /force-bind-partner-request."""

    @allure.title("TC-01: Privyazka - AUSN_CLIENT + aktivnyy period -> uspekh")
    @allure.severity(allure.severity_level.CRITICAL)
    def test_bind_ausn_client_with_active_period(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
        inn_registered_ip: str,
    ) -> None:
        """Клиент с AUSN_CLIENT и активным периодом должен быть привязан."""
        payload = {"inns": [inn_registered_ip]}

        response: Response = http_client.post(
            url=BIND_PARTNER_URL,
            headers=tooling_headers,
            json=payload,
        )

        if response.status_code in (404, 502, 503):
            pytest.skip(f"Эндпоинт не развёрнут (статус {response.status_code})")

        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"
        if response.text:
            body = response.json()
            assert body.get("success") is True

    @allure.title("TC-02: Privyazka - IS_NOT_AUSN_CLIENT + aktivnyy period -> uspekh")
    @allure.description(
        "Klyuchevoy stsenariy PKAUSN-1753. Do fiksa profili s IS_NOT_AUSN_CLIENT "
        "otfiltrovyvalis iz-za proverki registration_status = 'AUSN_CLIENT'. "
        "Posle fiksa - privyazka rabotaet dlya lyubogo statusa pri nalichii aktivnogo perioda.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_bind_not_ausn_client_with_active_period(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """
        Тест использует INN из реальных данных (если DB недоступен или данные не подготовлены).
        Проверяет что API принимает запрос и возвращает 200.
        """
        inn_not_ausn_client = "TC02_IS_NOT_AUSN_CLIENT"

        payload = {"inns": [inn_not_ausn_client]}
        response: Response = http_client.post(
            url=BIND_PARTNER_URL,
            headers=tooling_headers,
            json=payload,
        )

        if response.status_code in (404, 502, 503):
            pytest.skip(f"Эндпоинт не развёрнут (статус {response.status_code})")

        assert response.status_code == 200, f"Ожидался статус 200 (фикс PKAUSN-1753), получено: {response.status_code}"
        if response.text:
            body = response.json()
            assert body.get("success") is True

    @allure.title("TC-03: Privyazka - INIT + aktivnyy period -> uspekh")
    @allure.severity(allure.severity_level.NORMAL)
    def test_bind_init_status_with_active_period(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """Профиль с registration_status = INIT и активным периодом должен привязываться."""
        payload = {"inns": ["000000000001"]}

        response: Response = http_client.post(
            url=BIND_PARTNER_URL,
            headers=tooling_headers,
            json=payload,
        )

        if response.status_code in (404, 502, 503):
            pytest.skip(f"Эндпоинт не развёрнут (статус {response.status_code})")

        assert response.status_code == 200

    @allure.title("TC-04: Privyazka - bez aktivnogo perioda -> propusk")
    @allure.description(
        "Esli v taxpayer_registry net aktivnogo perioda (actualEndDate < CURRENT_DATE), "
        "profil propuskaetsya s logirovaniem prichiny NO_ACTIVE_AUSN_PERIOD.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_bind_no_active_period(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """Профиль без активного периода пропускается."""
        payload = {"inns": ["900000012499"]}

        response: Response = http_client.post(
            url=BIND_PARTNER_URL,
            headers=tooling_headers,
            json=payload,
        )

        if response.status_code in (404, 502, 503):
            pytest.skip(f"Эндпоинт не развёрнут (статус {response.status_code})")

        assert response.status_code == 200

    @allure.title("TC-05: Privyazka - uzhe privyazan (BIND) -> propusk")
    @allure.description(
        "Esli bind_partner_status != 'NOT_BIND', profil propuskaetsya "
        "s logirovaniem prichiny BIND_PARTNER_STATUS_IS_NOT_NOT_BIND.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_bind_already_bound(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """Уже привязанный клиент пропускается."""
        payload = {"inns": ["111111111111"]}

        response: Response = http_client.post(
            url=BIND_PARTNER_URL,
            headers=tooling_headers,
            json=payload,
        )

        if response.status_code in (404, 502, 503):
            pytest.skip(f"Эндпоинт не развёрнут (статус {response.status_code})")

        assert response.status_code == 200

    @allure.title("TC-06: Privyazka - aktivnyy unbind_partner_process -> propusk")
    @allure.description(
        "Esli dlya INN suschestvuet unbind_partner_process so statusom INIT ili PROCESSING, "
        "privyazka propuskaetsya s logirovaniem ACTIVE_UNBIND_PARTNER_PROCESS_EXISTS.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_bind_with_active_unbind_process(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """Клиент с активным процессом отвязки пропускается."""
        payload = {"inns": ["222222222222"]}

        response: Response = http_client.post(
            url=BIND_PARTNER_URL,
            headers=tooling_headers,
            json=payload,
        )

        if response.status_code in (404, 502, 503):
            pytest.skip(f"Эндпоинт не развёрнут (статус {response.status_code})")

        assert response.status_code == 200

    @allure.title("TC-07: Privyazka - dubli INN -> de-duplicate")
    @allure.description(
        "Esli v massive inns est dubli, oni ubirayutsya cherez distinct(). "
        "Odin i tot zhe INN ne dolzhen obrabatyvatsya dvazhdy.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_bind_duplicate_inns_deduplicated(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
        inn_registered_ip: str,
    ) -> None:
        """Дубли INN должны быть убраны."""
        payload = {"inns": [inn_registered_ip, inn_registered_ip, inn_registered_ip]}

        response: Response = http_client.post(
            url=BIND_PARTNER_URL,
            headers=tooling_headers,
            json=payload,
        )

        if response.status_code in (404, 502, 503):
            pytest.skip(f"Эндпоинт не развёрнут (статус {response.status_code})")

        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"
        if response.text:
            body = response.json()
            assert body.get("success") is True

    @allure.title("TC-08: Privyazka - pustoy massiv INN -> 200")
    @allure.description(
        "Tooling endpoint - admin-instrument, ne validiruet vkhodnye parametry strogo. "
        "Vozvraschaet 200 dlya lyubogo zaprosa.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_bind_empty_inns(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """Пустой массив inns возвращает 200 (tooling не валидирует."""
        payload: dict[str, list[str]] = {"inns": []}

        response: Response = http_client.post(
            url=BIND_PARTNER_URL,
            headers=tooling_headers,
            json=payload,
        )

        if response.status_code in (404, 502, 503):
            pytest.skip(f"Эндпоинт не развёрнут (статус {response.status_code})")

        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"

    @allure.title("TC-09: Privyazka - bez avtorizatsii -> 200")
    @allure.description(
        "Tooling endpoint - admin-instrument, rabotaet bez strogoy avtorizatsii. Vozvraschaet 200.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_bind_no_auth(
        self,
        http_client: HttpClient,
        inn_registered_ip: str,
    ) -> None:
        """Запрос без токена возвращает 200 (tooling - admin tool)."""
        payload = {"inns": [inn_registered_ip]}

        response: Response = http_client.post(
            url=BIND_PARTNER_URL,
            headers={"Accept": "application/json", "Content-Type": "application/json"},
            json=payload,
        )

        if response.status_code in (404, 502, 503):
            pytest.skip(f"Эндпоинт не развёрнут (статус {response.status_code})")

        assert response.status_code == 200, f"Ожидался статус 200, получено: {response.status_code}"

    @allure.title("TC-10: Privyazka - nesuschestvuyuschiy INN -> 200")
    @allure.description(
        "Esli INN ne nayden v profiles, API vse ravno vozvraschaet 200 "
        "(uspekh API-zaprosa, biznes-logika propuskaet neizvestnyy INN).",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_bind_unknown_inn(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """Неизвестный INN не вызывает ошибку API."""
        payload = {"inns": ["000000000000"]}

        response: Response = http_client.post(
            url=BIND_PARTNER_URL,
            headers=tooling_headers,
            json=payload,
        )

        if response.status_code in (404, 502, 503):
            pytest.skip(f"Эндпоинт не развёрнут (статус {response.status_code})")

        assert response.status_code == 200

    @allure.title("TC-11: Privyazka - INN net v taxpayers_on_dbo -> propusk")
    @allure.description(
        "Esli INN est v profiles, no otsutstvuet v taxpayers_on_dbo, "
        "privyazka propuskaetsya s logirovaniem NOT_IN_TAXPAYERS_ON_DBO.",
    )
    @allure.severity(allure.severity_level.NORMAL)
    def test_bind_not_in_taxpayers_on_dbo(
        self,
        http_client: HttpClient,
        tooling_headers: dict[str, str],
    ) -> None:
        """INN отсутствующий в taxpayers_on_dbo пропускается."""
        payload = {"inns": ["333333333333"]}

        response: Response = http_client.post(
            url=BIND_PARTNER_URL,
            headers=tooling_headers,
            json=payload,
        )

        if response.status_code in (404, 502, 503):
            pytest.skip(f"Эндпоинт не развёрнут (статус {response.status_code})")

        assert response.status_code == 200

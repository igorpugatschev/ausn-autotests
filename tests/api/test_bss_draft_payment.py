"""
Контрактные проверки создания черновика платежного поручения в BSS.

Источники:
- Jira PKAUSN-1743.
- Confluence 191366622 "Формирование ПП", версия 14.
- GitLab ausn-front-gateway MR !83.
"""

from __future__ import annotations

import os
import uuid
from typing import Any

import allure
import pytest
from pydantic import BaseModel

from src.clients.api import HttpClient
from src.config.settings import settings


DRAFT_PAYMENT_PATH = "/api/v1/draft-payment"
BSS_GATEWAY_URL = os.getenv("BSS_GATEWAY_URL", settings.skb_url).rstrip("/")
BSS_AUTH_TOKEN = os.getenv("BSS_GATEWAY_AUTH_TOKEN", "")
BSS_ACCOUNT_NUMBER = os.getenv("BSS_GATEWAY_ACCOUNT_NUMBER")
ALLOW_BSS_DRAFT_CREATION = os.getenv("AUSN_QA_ALLOW_BSS_DRAFT_CREATION", "").lower() == "true"


class BssDraftPaymentError(BaseModel):
    """Ошибка или предупреждение, полученные при создании черновика в BSS."""

    level: str
    message: str
    source: str | None = None


class BssDraftPaymentResponse(BaseModel):
    """Ответ `POST /api/v1/draft-payment` для BSS-профиля."""

    id: str | None = None
    state: str
    errors: list[BssDraftPaymentError] | None = None


def _client() -> HttpClient:
    return HttpClient(base_url=BSS_GATEWAY_URL, timeout=10.0)


def _ens_payload(account_number: str | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "guid": f"qa-pkausn-1743-{uuid.uuid4()}",
        "amount": 13400,
        "paymentType": "ENS",
        "ensRequisite": {
            "inn": "9000000042",
            "field101": "01",
            "field8": "Иванов Иван Иванович",
            "field102": "900000000212",
            "field61": "9000000042",
            "field103": "770101001",
            "field13": "ПАО СБЕРБАНК",
            "field14": "044525225",
            "field15": "30101810400000000225",
            "field16": "УФК по г. Москве (ИФНС России N 10 по г. Москве)",
            "field17": "40101810800000010041",
            "field22": "0",
            "field24": "Уплата налога на доходы физических лиц",
            "field104": "18210102010011000110",
            "field105": "770100000",
            "field106": "ТП",
            "field107": "НС.01.2025",
            "field108": "9000000002",
            "field109": "01.03.2025",
            "taxpayerName": "ИП Иванов Иван Иванович",
            "taxpayerInn": "9000000042",
            "taxpayerKpp": "",
        },
    }
    if account_number:
        payload["accountNumber"] = account_number
    return payload


@allure.feature("BSS draft payment creation")
@pytest.mark.rest_api
@pytest.mark.uc12
class TestBssDraftPayment:
    @allure.title("TC-1743-01: POST /draft-payment requires Authorization")
    @allure.description(
        "PKAUSN-1743 contract: BssPaymentDelegate rejects a request without Authorization before external calls.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_bss_draft_payment_requires_authorization(self) -> None:
        with _client() as client:
            response = client.post(
                DRAFT_PAYMENT_PATH,
                headers={"Accept": "application/json", "Content-Type": "application/json"},
                json=_ens_payload(),
            )

        assert response.status_code == 400
        assert response.elapsed.total_seconds() < 10.0

    @allure.title("TC-1743-02: ENS draft payment is created in BSS")
    @allure.description(
        "Opt-in live check: creates a BSS draft payment and validates the Confluence 191366622 response shape.",
    )
    @allure.severity(allure.severity_level.CRITICAL)
    def test_bss_draft_payment_creates_ens_draft_with_configured_bss_token(self) -> None:
        if not ALLOW_BSS_DRAFT_CREATION or not BSS_AUTH_TOKEN:
            pytest.skip(
                "Создание черновика в BSS отключено: требуется "
                "AUSN_QA_ALLOW_BSS_DRAFT_CREATION=true и BSS_GATEWAY_AUTH_TOKEN.",
            )

        with _client() as client:
            response = client.post(
                DRAFT_PAYMENT_PATH,
                headers={
                    "Accept": "application/json",
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {BSS_AUTH_TOKEN}",
                },
                json=_ens_payload(BSS_ACCOUNT_NUMBER),
            )

        assert response.status_code == 200, response.text

        model = BssDraftPaymentResponse(**response.json())
        assert model.state in {"new", "invalid"}
        if model.state == "new":
            assert model.id
        if model.errors:
            assert all(error.level in {"ERROR", "WARN"} for error in model.errors)
            assert all(error.message for error in model.errors)

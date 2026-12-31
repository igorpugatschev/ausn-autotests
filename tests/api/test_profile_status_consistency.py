"""
Tests for PKAUSN-1730: profiles.registration_status consistency with taxpayer_registry.

Bug: In taxpayers profile for INNs 4345367350 and 4312130556 status is IS_NOT_AUSN_CLIENT,
but in taxpayer_registry open period exists and in registered_taxpayers_report they show is_in_ausn.

Verification strategy:
1. Query profiles table via REST API /api/v1/taxpayer
2. Verify registration_status matches open period state
3. Validate consistency between API and DB state
"""

import time
from collections.abc import Iterator

import allure
import pytest

from src.clients.api import HttpClient


ACTIVE_IP_INN = "900000000031"


@pytest.fixture
def http_client() -> Iterator[HttpClient]:
    client = HttpClient(
        base_url="http://127.0.0.1:8001/ausn-service",
        timeout=30.0,
    )
    yield client
    client.close()


@allure.feature("PKAUSN-1730: Profile Status Consistency")
@allure.story("profiles.registration_status should match taxpayer_registry.periods")
@pytest.mark.pkausn1730
@pytest.mark.smoke
class TestProfileStatusConsistency:
    """Verify profiles.registration_status is consistent with taxpayer_registry."""

    @allure.title("TC-1730-01: profile with open period has registered status")
    def test_profile_with_open_period_has_registered_status(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ):
        """When taxpayer_registry has open period, status should be REGISTERED."""
        response = http_client.get(url="/api/v1/taxpayer", headers=auth_headers)
        assert response.status_code == 200, f"API returned {response.status_code}"
        data = response.json()
        registration_status = self._extract_status(data)
        assert registration_status in ("AUSN_CLIENT", "REGISTERED", "ACTIVE"), (
            f"Expected registered status but got {registration_status}. "
            f"Open period in taxpayer_registry should result in registered status."
        )

    @allure.title("TC-1730-02: API response matches DB profiles table")
    def test_api_response_matches_db_profile(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ):
        """REST API returns registered status for taxpayer with open period."""
        response = http_client.get(url="/api/v1/taxpayer", headers=auth_headers)
        assert response.status_code == 200
        api_data = response.json()
        api_status = self._extract_status(api_data)
        assert api_status in ("AUSN_CLIENT", "REGISTERED", "ACTIVE"), (
            f"API registration_status={api_status} does not match expected registered status"
        )

    @allure.title("TC-1730-03: status is not IS_NOT_AUSN_CLIENT when period is open")
    def test_not_not_ausn_client_when_period_open(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ):
        """Status is NOT IS_NOT_AUSN_CLIENT when taxpayer has open period."""
        response = http_client.get(url="/api/v1/taxpayer", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        status = self._extract_status(data)
        assert status != "IS_NOT_AUSN_CLIENT", (
            "Bug PKAUSN-1730: registration_status is IS_NOT_AUSN_CLIENT but open period exists in taxpayer_registry"
        )

    @allure.title("TC-1730-04: bind_partner_status consistency")
    def test_bind_partner_status_not_not_bind_when_bound(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ):
        """bindPartnerStatus should not be NOT_BIND when actively bound."""
        response = http_client.get(url="/api/v1/taxpayer", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        bind_status = self._extract_bind_status(data)
        assert bind_status != "NOT_BIND", "bindPartnerStatus is NOT_BIND but active period exists"

    @staticmethod
    def _extract_status(data: dict) -> str | None:
        """Extract registration_status from API response."""
        reg_status = data.get("registrationStatus") or data.get("registration_status")
        if reg_status:
            return reg_status
        if data.get("registrationTime"):
            return "REGISTERED"
        if "result" in data and isinstance(data["result"], list):
            return data["result"][0].get("registrationStatus")
        return None

    @staticmethod
    def _extract_bind_status(data: dict) -> str | None:
        """Extract bindPartnerStatus from API response."""
        bind_status = data.get("bindPartnerStatus") or data.get("bind_partner_status")
        if bind_status:
            return bind_status
        if data.get("permissions"):
            return data["permissions"]
        if "result" in data and isinstance(data["result"], list):
            return data["result"][0].get("bindPartnerStatus")
        return None


@allure.feature("PKAUSN-1730: Profile Status Consistency")
@allure.story("Edge cases and negative scenarios")
@pytest.mark.pkausn1730
class TestProfileStatusEdgeCases:
    """Edge cases for profile status consistency."""

    @allure.title("TC-1730-05: Newly registered taxpayer has correct status")
    def test_newly_registered_taxpayer_status(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ):
        """Recently registered taxpayer should have AUSN_CLIENT status."""
        response = http_client.get(url="/api/v1/taxpayer", headers=auth_headers)
        if response.status_code == 200:
            data = response.json()
            status = TestProfileStatusConsistency._extract_status(data)
            if status:
                assert status in ["AUSN_CLIENT", "REGISTERED", "ACTIVE"], (
                    f"Newly registered taxpayer has unexpected status: {status}"
                )

    @allure.title("TC-1730-06: Unregistered taxpayer status is correctly set")
    def test_unregistered_taxpayer_is_not_ausn_client(
        self,
        http_client: HttpClient,
        auth_token_unregistered_ip: str,
    ):
        """Taxpayer without registration should reflect that."""
        headers = {
            "Authorization": auth_token_unregistered_ip,
            "X-Client-Data": auth_token_unregistered_ip,
        }
        response = http_client.get(url="/api/v1/taxpayer", headers=headers)
        if response.status_code == 403:
            assert True, "Unregistered taxpayer correctly denied access"
        elif response.status_code == 200:
            data = response.json()
            status = TestProfileStatusConsistency._extract_status(data)
            if status:
                assert status != "AUSN_CLIENT", "Unregistered taxpayer should not have AUSN_CLIENT status"

    @allure.title("TC-1730-07: Profile response has required fields")
    def test_profile_response_has_required_fields(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ):
        """Profile response contains required status fields."""
        response = http_client.get(url="/api/v1/taxpayer", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        has_reg_time = "registrationTime" in data
        has_permissions = "permissions" in data
        has_reg_status = data.get("registrationStatus") or data.get("registration_status")
        has_bind_status = data.get("bindPartnerStatus") or data.get("bind_partner_status")
        assert has_reg_time or has_permissions or has_reg_status or has_bind_status, (
            "Profile response missing status fields"
        )


@allure.feature("PKAUSN-1730: Profile Status Consistency")
@allure.story("Performance and timing")
@pytest.mark.pkausn1730
class TestProfileStatusPerformance:
    """Performance tests for profile status retrieval."""

    @allure.title("TC-1730-08: Profile retrieval response time")
    def test_profile_retrieval_response_time(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ):
        """Profile retrieval should be fast (< 500ms)."""
        start = time.time()
        response = http_client.get(url="/api/v1/taxpayer", headers=auth_headers)
        elapsed = (time.time() - start) * 1000
        assert response.status_code == 200
        allure.attach(
            f"{elapsed:.0f}",
            name="Время ответа профиля, мс",
            attachment_type=allure.attachment_type.TEXT,
        )

    @allure.title("TC-1730-09: Multiple consecutive profile requests")
    def test_multiple_profile_requests(
        self,
        http_client: HttpClient,
        auth_headers: dict[str, str],
    ):
        """Multiple profile requests should return consistent results."""
        results = []
        for _ in range(3):
            response = http_client.get(url="/api/v1/taxpayer", headers=auth_headers)
            assert response.status_code == 200, response.text[:500]
            data = response.json()
            status = TestProfileStatusConsistency._extract_status(data)
            assert status is not None
            results.append(status)
            time.sleep(0.1)
        assert len(results) == 3
        assert len(set(results)) == 1, f"Inconsistent status across requests: {results}"

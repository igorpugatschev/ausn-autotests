"""
Data preparation steps for test scenarios.

Provides reusable data setup actions (equivalent to Postman Pre-request Scripts).
"""

import json
from datetime import date
from datetime import timedelta
from typing import Any

from loguru import logger

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession
from src.utils.generators import DataGenerator


class DataPrepSteps:
    """
    Data preparation steps for test scenarios.

    Equivalent to Postman Pre-request Scripts, but in Python.

    Example:
        >>> prep = DataPrepSteps(client, db)
        >>> taxpayer_data = prep.generate_taxpayer_data()
    """

    def __init__(
        self,
        client: HttpClient,
        db_session: DatabaseSession | None = None,
    ) -> None:
        """
        Initialize data prep steps.

        Args:
            client: HTTP client for API requests.
            db_session: Optional database session.
        """
        self.client = client
        self.db = db_session
        self.generator = DataGenerator()

        logger.debug("DataPrepSteps initialized")

    def generate_timestamp(self) -> str:
        """
        Generate current timestamp in ISO format.

        Returns:
            Timestamp string.
        """
        timestamp = date.today().isoformat()
        logger.debug(f"Generated timestamp: {timestamp}")
        return timestamp

    def generate_date_range(
        self,
        days_back: int = 30,
    ) -> tuple[str, str]:
        """
        Generate date range for queries.

        Args:
            days_back: Number of days back from today.

        Returns:
            Tuple of (begin_date, end_date).
        """
        end_date = date.today()
        begin_date = end_date - timedelta(days=days_back)

        logger.debug(f"Generated date range: {begin_date} to {end_date}")
        return begin_date.isoformat(), end_date.isoformat()

    def generate_taxpayer_data(
        self,
        taxpayer_type: str = "ip",
    ) -> dict[str, Any]:
        """
        Generate taxpayer test data.

        Args:
            taxpayer_type: Type of taxpayer (ip/ul).

        Returns:
            Dictionary with taxpayer data.
        """
        logger.info(f"Generating taxpayer data (type={taxpayer_type})")

        if taxpayer_type == "ip":
            return {
                "inn": self.generator.generate_inn_ip(),
                "fullName": self.generator.generate_ip_full_name(),
                "ogrn": self.generator.generate_ogrn_ip(),
                "registrationDate": self.generator.generate_date("-365d", "-30d").isoformat(),
            }
        return {
            "inn": self.generator.generate_inn_ul(),
            "fullName": self.generator.generate_ul_full_name(),
            "kpp": self.generator.generate_kpp(),
            "ogrn": self.generator.generate_ogrn(),
            "registrationDate": self.generator.generate_date("-365d", "-30d").isoformat(),
        }

    def generate_operation_data(
        self,
        operation_type: str = "incoming",
        amount_range: tuple[float, float] = (1000.0, 500000.0),
    ) -> dict[str, Any]:
        """
        Generate operation test data.

        Args:
            operation_type: Type of operation (incoming/outgoing).
            amount_range: Tuple of (min_amount, max_amount).

        Returns:
            Dictionary with operation data.
        """
        logger.info(f"Generating operation data (type={operation_type})")

        return self.generator.generate_operation_data(operation_type)

    def save_to_environment(
        self,
        key: str,
        value: Any,
    ) -> None:
        """
        Save value to test environment (equivalent to pm.environment.set).

        Args:
            key: Environment variable key.
            value: Value to store.

        Note:
            In Python, we use a dictionary or settings instead of
            Postman environment. This is a placeholder for compatibility.
        """
        logger.debug(f"Saving to environment: {key} = {value}")
        # In real implementation, this would update a shared context

    def get_from_environment(
        self,
        key: str,
        default: Any = None,
    ) -> Any:
        """
        Get value from test environment (equivalent to pm.environment.get).

        Args:
            key: Environment variable key.
            default: Default value if key not found.

        Returns:
            Stored value or default.
        """
        logger.debug(f"Getting from environment: {key}")
        return default

    def generate_uuid(self) -> str:
        """
        Generate random UUID.

        Returns:
            UUID string.
        """
        uuid_value = self.generator.generate_uuid()
        logger.debug(f"Generated UUID: {uuid_value}")
        return uuid_value

    def generate_json_body(
        self,
        template: dict[str, Any],
        substitutions: dict[str, Any] | None = None,
    ) -> str:
        """
        Generate JSON request body from template.

        Args:
            template: JSON template dictionary.
            substitutions: Values to substitute in template.

        Returns:
            JSON string.

        Example:
            >>> template = {"inn": "{{inn}}", "amount": "{{amount}}"}
            >>> json_body = prep.generate_json_body(template, {"inn": "123", "amount": 1000})
        """
        if substitutions:
            for key, value in substitutions.items():
                template[key] = value

        json_str = json.dumps(template, ensure_ascii=False)
        logger.debug(f"Generated JSON body: {json_str[:100]}...")
        return json_str

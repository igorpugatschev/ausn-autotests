"""
Data generators for test data creation.

Uses Faker library for realistic fake data generation.
"""

import random
from datetime import date
from datetime import timedelta
from typing import Any
from uuid import uuid4

from faker import Faker


fake = Faker("ru_RU")


class DataGenerator:
    """
    Test data generator.

    Provides methods for generating realistic test data
    for Russian tax system (AUSN).

    Example:
        >>> gen = DataGenerator()
        >>> inn = gen.generate_inn_ip()
        >>> print(inn)
        900000000031
    """

    def __init__(self, locale: str = "ru_RU") -> None:
        """
        Initialize data generator.

        Args:
            locale: Faker locale for data generation.
        """
        self.fake = Faker(locale)

    def generate_uuid(self) -> str:
        """
        Generate random UUID.

        Returns:
            UUID string.
        """
        return str(uuid4())

    def generate_inn_ip(self) -> str:
        """
        Generate random INN for Individual Entrepreneur (12 digits).

        Returns:
            INN string.
        """
        return self.fake.numerify(text="############")

    def generate_inn_ul(self) -> str:
        """
        Generate random INN for Legal Entity (10 digits).

        Returns:
            INN string.
        """
        return self.fake.numerify(text="##########")

    def generate_kpp(self) -> str:
        """
        Generate random KPP (9 characters).

        Returns:
            KPP string.
        """
        return self.fake.numerify(text="#########")

    def generate_ogrn_ip(self) -> str:
        """
        Generate random OGRNIP (15 digits).

        Returns:
            OGRNIP string.
        """
        return self.fake.numerify(text="###############")

    def generate_ogrn(self) -> str:
        """
        Generate random OGRN (13 digits).

        Returns:
            OGRN string.
        """
        return self.fake.numerify(text="#############")

    def generate_snils(self) -> str:
        """
        Generate random SNILS in format XXX-XXX-XXX XX.

        Returns:
            SNILS string.
        """
        return self.fake.numerify(text="###-###-### ##")

    def generate_full_name(self) -> str:
        """
        Generate random full name (Russian).

        Returns:
            Full name string.
        """
        return self.fake.name()

    def generate_ip_full_name(self) -> str:
        """
        Generate random IP full name format.

        Returns:
            IP full name string.
        """
        last_name = self.fake.last_name()
        first_name = self.fake.first_name()
        patronymic = self.fake.middle_name()
        return f"ИП {last_name} {first_name} {patronymic}"

    def generate_ul_full_name(self) -> str:
        """
        Generate random UL full name format (OOO).

        Returns:
            UL full name string.
        """
        return f'ООО "{self.fake.company()}"'

    def generate_email(self) -> str:
        """
        Generate random email.

        Returns:
            Email string.
        """
        return self.fake.email()

    def generate_phone(self) -> str:
        """
        Generate random phone number in format +7XXXXXXXXXX.

        Returns:
            Phone string.
        """
        return self.fake.numerify(text="+7##########")

    def generate_date(
        self,
        start_date: date | str = "today",
        end_date: date | str = "today",
    ) -> date:
        """
        Generate random date in range.

        Args:
            start_date: Start of date range.
            end_date: End of date range.

        Returns:
            Date object.
        """
        if isinstance(start_date, str):
            start_date = self._parse_date(start_date)
        if isinstance(end_date, str):
            end_date = self._parse_date(end_date)

        delta = end_date - start_date
        random_days = random.randint(0, delta.days)
        return start_date + timedelta(days=random_days)

    def generate_amount(
        self,
        min_amount: float = 100.0,
        max_amount: float = 1000000.0,
        decimals: int = 2,
    ) -> float:
        """
        Generate random amount.

        Args:
            min_amount: Minimum amount.
            max_amount: Maximum amount.
            decimals: Number of decimal places.

        Returns:
            Amount float.
        """
        amount = random.uniform(min_amount, max_amount)
        return round(amount, decimals)

    def generate_payment_purpose(self, operation_type: str = "goods") -> str:
        """
        Generate payment purpose text.

        Args:
            operation_type: Type of operation (goods, services, lease, etc.).

        Returns:
            Payment purpose string.
        """
        templates = {
            "goods": [
                "Оплата за товары по договору №{num}",
                "Оплата товаров и услуг по счету №{num}",
            ],
            "services": [
                "Оплата за услуги по договору №{num}",
                "Оплата консультационных услуг №{num}",
            ],
            "lease": [
                "Арендная плата за помещение №{num}",
                "Лизинговый платеж №{num}",
            ],
            "salary": [
                "Выплата заработной платы",
                "Премия по результатам работы",
            ],
        }

        template_list = templates.get(operation_type, templates["goods"])
        template = random.choice(template_list)
        return template.format(num=random.randint(1, 1000))

    def _parse_date(self, date_str: str) -> date:
        """Parse date string to date object."""
        if date_str == "today":
            return date.today()
        if len(date_str) >= 3 and date_str[0] in "+-" and date_str.endswith("d") and date_str[1:-1].isdigit():
            days = int(date_str[1:-1])
            sign = 1 if date_str[0] == "+" else -1
            return date.today() + timedelta(days=sign * days)
        return date.fromisoformat(date_str)

    def generate_operation_data(
        self,
        operation_type: str = "incoming",
    ) -> dict[str, Any]:
        """
        Generate complete operation data.

        Args:
            operation_type: Type of operation (incoming/outgoing).

        Returns:
            Dictionary with operation data.
        """
        is_incoming = operation_type == "incoming"

        return {
            "operationId": self.generate_uuid(),
            "operationDate": self.generate_date("-30d", "today").isoformat(),
            "amount": self.generate_amount(1000, 500000),
            "counterpartyInn": self.generate_inn_ul() if is_incoming else self.generate_inn_ip(),
            "cashFlowDirection": "INCOMING" if is_incoming else "OUTGOING",
            "description": self.generate_payment_purpose("goods"),
            "payerAccount": self.fake.numerify(text="407###########"),
            "recipientAccount": self.fake.numerify(text="408###########"),
        }

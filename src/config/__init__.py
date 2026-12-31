"""
Configuration module for AUSN QA Framework.

Uses pydantic-settings for environment-based configuration.
"""

from src.config.settings import DatabaseSettings
from src.config.settings import KafkaSettings
from src.config.settings import settings


__all__ = [
    "DatabaseSettings",
    "KafkaSettings",
    "settings",
]

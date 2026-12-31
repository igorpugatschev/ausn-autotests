"""
AUSN QA Framework — Core library for API testing.

This package provides:
- HTTP client for REST API testing (httpx-based)
- Database session management (SQLAlchemy-based)
- Kafka client for message production/consumption
- Pydantic models for request/response validation
- Pytest fixtures and utilities
"""

__version__ = "2.0.0"
__author__ = "AUSN QA Team"

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession
from src.config.settings import settings


__all__ = [
    "DatabaseSession",
    "HttpClient",
    "__version__",
    "settings",
]

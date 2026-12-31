"""
Clients module — HTTP, Database, and Kafka clients.

Provides unified interface for external service communication.
"""

from src.clients.api import HttpClient
from src.clients.database import DatabaseSession
from src.clients.kafka import KafkaCategorizerClient


__all__ = [
    "DatabaseSession",
    "HttpClient",
    "KafkaCategorizerClient",
]

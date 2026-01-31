"""
🐕 Data Normalizer Service

This module handles:
1. Consuming raw events from Kafka
2. Aggregating trades into positions
3. Persisting to TimescaleDB and Redis

Example usage:
    >>> from services.normalizer import NormalizerService
    >>> service = NormalizerService(config)
    >>> await service.run()
"""

from services.normalizer.consumer import KafkaConsumer
from services.normalizer.aggregator import PositionAggregator
from services.normalizer.storage import StorageService

__all__ = ["KafkaConsumer", "PositionAggregator", "StorageService"]

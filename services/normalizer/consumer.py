"""
🐕 Kafka Consumer - Event Ingestion

This module consumes raw whale events from Kafka and forwards them
to the position aggregator for normalization.

⚠️  This is example/reference code only!
"""

from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import AsyncIterator, Callable, Optional

# Note: aiokafka is an optional dependency
try:
    from aiokafka import AIOKafkaConsumer
    from aiokafka.errors import KafkaError
    KAFKA_AVAILABLE = True
except ImportError:
    KAFKA_AVAILABLE = False
    AIOKafkaConsumer = None  # type: ignore

logger = logging.getLogger(__name__)


@dataclass
class RawTradeEvent:
    """
    Raw trade event from Layer 1 (tracehound-indexer).

    This represents the raw data format coming from Kafka.
    """
    event_id: str
    timestamp: datetime
    account: str
    symbol: str
    side: str  # "BUY" or "SELL"
    price: Decimal
    size: Decimal
    leverage: float
    tx_hash: str
    block_number: int

    @classmethod
    def from_json(cls, data: dict) -> "RawTradeEvent":
        """Parse from JSON message."""
        return cls(
            event_id=data["event_id"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            account=data["account"].lower(),
            symbol=data["symbol"].upper(),
            side=data["side"].upper(),
            price=Decimal(str(data["price"])),
            size=Decimal(str(data["size"])),
            leverage=float(data["leverage"]),
            tx_hash=data["tx_hash"],
            block_number=int(data["block_number"]),
        )


class KafkaConsumer:
    """
    Async Kafka consumer for whale events.

    🐕 Sniffs out raw whale activity from the event stream.

    Args:
        brokers: Comma-separated list of Kafka brokers
        topic: Kafka topic to consume (default: "whale_scents")
        group_id: Consumer group ID
        auto_offset_reset: Where to start reading ("earliest" or "latest")

    Example:
        >>> consumer = KafkaConsumer(
        ...     brokers="localhost:9092",
        ...     topic="whale_scents",
        ...     group_id="normalizer-1"
        ... )
        >>> async for event in consumer.consume():
        ...     print(f"Trade: {event.account} {event.side} {event.size} {event.symbol}")
    """

    def __init__(
        self,
        brokers: str,
        topic: str = "whale_scents",
        group_id: str = "tracehound-normalizer",
        auto_offset_reset: str = "latest"
    ):
        if not KAFKA_AVAILABLE:
            raise ImportError(
                "aiokafka is required for Kafka consumer. "
                "Install with: pip install tracehound[service]"
            )

        self.brokers = brokers.split(",")
        self.topic = topic
        self.group_id = group_id
        self.auto_offset_reset = auto_offset_reset

        self._consumer: Optional[AIOKafkaConsumer] = None
        self._running = False

    async def start(self) -> None:
        """Start the Kafka consumer."""
        logger.info(f"🐕 Starting Kafka consumer for topic: {self.topic}")

        self._consumer = AIOKafkaConsumer(
            self.topic,
            bootstrap_servers=self.brokers,
            group_id=self.group_id,
            auto_offset_reset=self.auto_offset_reset,
            enable_auto_commit=True,
            auto_commit_interval_ms=5000,
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        )

        await self._consumer.start()
        self._running = True
        logger.info("✅ Kafka consumer started")

    async def stop(self) -> None:
        """Stop the Kafka consumer."""
        self._running = False
        if self._consumer:
            await self._consumer.stop()
            self._consumer = None
        logger.info("🛑 Kafka consumer stopped")

    async def consume(self) -> AsyncIterator[RawTradeEvent]:
        """
        Consume events from Kafka.

        Yields:
            RawTradeEvent objects as they arrive

        Raises:
            RuntimeError: If consumer not started
        """
        if not self._consumer or not self._running:
            raise RuntimeError("Consumer not started. Call start() first.")

        try:
            async for msg in self._consumer:
                try:
                    event = RawTradeEvent.from_json(msg.value)
                    logger.debug(
                        f"🐕 Received event: {event.account[:10]}... "
                        f"{event.side} {event.size} {event.symbol}"
                    )
                    yield event
                except (KeyError, ValueError) as e:
                    logger.error(f"Failed to parse message: {e}")
                    continue

        except KafkaError as e:
            logger.error(f"Kafka error: {e}")
            raise

    async def __aenter__(self) -> "KafkaConsumer":
        """Async context manager entry."""
        await self.start()
        return self

    async def __aexit__(self, *args) -> None:
        """Async context manager exit."""
        await self.stop()


class MockKafkaConsumer:
    """
    Mock Kafka consumer for testing.

    Generates fake trade events for development and testing.
    """

    def __init__(self, events_per_second: float = 1.0):
        self.events_per_second = events_per_second
        self._running = False

    async def start(self) -> None:
        self._running = True
        logger.info("🐕 Mock Kafka consumer started")

    async def stop(self) -> None:
        self._running = False

    async def consume(self) -> AsyncIterator[RawTradeEvent]:
        """Generate mock trade events."""
        import random

        accounts = [
            "0x742d35cc6634c0532925a3b844bc9e7595f0beba",
            "0x8f3cf7ad23cd3cadbd9735aff958023239c6a063",
            "0x1234567890abcdef1234567890abcdef12345678",
        ]
        symbols = ["ETH", "BTC", "SOL", "ARB", "OP"]

        event_id = 0
        while self._running:
            event_id += 1
            event = RawTradeEvent(
                event_id=f"mock-{event_id}",
                timestamp=datetime.utcnow(),
                account=random.choice(accounts),
                symbol=random.choice(symbols),
                side=random.choice(["BUY", "SELL"]),
                price=Decimal(str(random.uniform(100, 5000))),
                size=Decimal(str(random.uniform(0.1, 100))),
                leverage=random.uniform(1, 20),
                tx_hash=f"0x{''.join(random.choices('0123456789abcdef', k=64))}",
                block_number=random.randint(1000000, 9999999),
            )
            yield event
            await asyncio.sleep(1 / self.events_per_second)

    async def __aenter__(self) -> "MockKafkaConsumer":
        await self.start()
        return self

    async def __aexit__(self, *args) -> None:
        await self.stop()

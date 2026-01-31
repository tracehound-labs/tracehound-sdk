"""
🐕 Storage Service - TimescaleDB + Redis

This module handles dual-write persistence:
- TimescaleDB: Historical position snapshots (time-series)
- Redis: Real-time position state (low-latency reads)

⚠️  This is example/reference code only!
"""

from __future__ import annotations

import json
import logging
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

# Note: These are optional dependencies
try:
    import asyncpg
    ASYNCPG_AVAILABLE = True
except ImportError:
    ASYNCPG_AVAILABLE = False
    asyncpg = None  # type: ignore

try:
    import redis.asyncio as redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    redis = None  # type: ignore

from tracehound.models.position import NormalizedPosition, PositionSide
from tracehound.models.account import AccountAggregate

logger = logging.getLogger(__name__)


class StorageService:
    """
    Dual-write storage service for position data.

    🐕 Stores sniffed positions in both TimescaleDB (historical)
    and Redis (real-time) for optimal query performance.

    Architecture:
        Write Path:
            Position Update → Redis (immediate) + TimescaleDB (batch)

        Read Path:
            Current Position → Redis (sub-ms latency)
            Historical Data → TimescaleDB (time-series optimized)

    Args:
        postgres_url: PostgreSQL/TimescaleDB connection string
        redis_url: Redis connection string
        batch_size: Number of records to batch before TimescaleDB write

    Example:
        >>> storage = StorageService(
        ...     postgres_url="postgresql://user:pass@localhost/tracehound",
        ...     redis_url="redis://localhost:6379/0"
        ... )
        >>> await storage.connect()
        >>> await storage.save_position(position)
    """

    def __init__(
        self,
        postgres_url: str,
        redis_url: str,
        batch_size: int = 100
    ):
        self.postgres_url = postgres_url
        self.redis_url = redis_url
        self.batch_size = batch_size

        self._pg_pool: Optional[asyncpg.Pool] = None
        self._redis: Optional[redis.Redis] = None

        # Batch buffer for TimescaleDB writes
        self._write_buffer: List[NormalizedPosition] = []

    async def connect(self) -> None:
        """Establish connections to databases."""
        logger.info("🐕 Connecting to storage backends...")

        # Connect to PostgreSQL/TimescaleDB
        if ASYNCPG_AVAILABLE:
            self._pg_pool = await asyncpg.create_pool(
                self.postgres_url,
                min_size=5,
                max_size=20,
            )
            logger.info("✅ Connected to TimescaleDB")
        else:
            logger.warning("asyncpg not available - TimescaleDB disabled")

        # Connect to Redis
        if REDIS_AVAILABLE:
            self._redis = redis.from_url(
                self.redis_url,
                decode_responses=True,
            )
            await self._redis.ping()
            logger.info("✅ Connected to Redis")
        else:
            logger.warning("redis not available - Redis disabled")

    async def close(self) -> None:
        """Close database connections."""
        if self._pg_pool:
            await self._pg_pool.close()
        if self._redis:
            await self._redis.close()
        logger.info("🛑 Storage connections closed")

    async def __aenter__(self) -> "StorageService":
        await self.connect()
        return self

    async def __aexit__(self, *args) -> None:
        await self.close()

    # =========================================================================
    # Position Storage
    # =========================================================================

    async def save_position(self, position: NormalizedPosition) -> None:
        """
        Save position to both Redis and TimescaleDB.

        Redis: Immediate write for real-time queries
        TimescaleDB: Batched write for historical analysis
        """
        # Write to Redis immediately (real-time state)
        await self._save_to_redis(position)

        # Add to batch buffer for TimescaleDB
        self._write_buffer.append(position)

        # Flush batch if full
        if len(self._write_buffer) >= self.batch_size:
            await self._flush_to_timescale()

    async def _save_to_redis(self, position: NormalizedPosition) -> None:
        """Save position to Redis for real-time access."""
        if not self._redis:
            return

        # Key format: position:{account}:{symbol}
        key = f"position:{position.account}:{position.symbol}"

        # Store as JSON hash
        data = {
            "account": position.account,
            "symbol": position.symbol,
            "side": position.side.value if isinstance(position.side, PositionSide) else position.side,
            "entry_price": str(position.entry_price),
            "size": str(position.size),
            "leverage": str(position.leverage),
            "unrealized_pnl": str(position.unrealized_pnl),
            "timestamp": position.timestamp.isoformat(),
            "liquidation_price": str(position.liquidation_price) if position.liquidation_price else "",
        }

        await self._redis.hset(key, mapping=data)

        # Set TTL of 24 hours (positions without updates are stale)
        await self._redis.expire(key, 86400)

        # Add to account's position set
        account_key = f"account:{position.account}:positions"
        await self._redis.sadd(account_key, f"{position.symbol}")

        logger.debug(f"🐕 Saved to Redis: {key}")

    async def _flush_to_timescale(self) -> None:
        """Batch write positions to TimescaleDB."""
        if not self._pg_pool or not self._write_buffer:
            return

        positions = self._write_buffer
        self._write_buffer = []

        async with self._pg_pool.acquire() as conn:
            # Batch insert using COPY for performance
            await conn.copy_records_to_table(
                "normalized_positions",
                records=[
                    (
                        pos.timestamp,
                        pos.account,
                        pos.symbol,
                        pos.side.value if isinstance(pos.side, PositionSide) else pos.side,
                        pos.entry_price,
                        pos.size,
                        pos.leverage,
                        pos.unrealized_pnl,
                        pos.liquidation_price,
                    )
                    for pos in positions
                ],
                columns=[
                    "time", "account", "symbol", "side",
                    "entry_price", "size", "leverage",
                    "unrealized_pnl", "liquidation_price"
                ],
            )

        logger.info(f"🐕 Flushed {len(positions)} positions to TimescaleDB")

    async def delete_position(self, account: str, symbol: str) -> None:
        """Remove position from Redis (position closed)."""
        if not self._redis:
            return

        key = f"position:{account.lower()}:{symbol.upper()}"
        await self._redis.delete(key)

        account_key = f"account:{account.lower()}:positions"
        await self._redis.srem(account_key, symbol.upper())

    # =========================================================================
    # Position Queries
    # =========================================================================

    async def get_position(
        self,
        account: str,
        symbol: str
    ) -> Optional[NormalizedPosition]:
        """Get current position from Redis."""
        if not self._redis:
            return None

        key = f"position:{account.lower()}:{symbol.upper()}"
        data = await self._redis.hgetall(key)

        if not data:
            return None

        return NormalizedPosition(
            account=data["account"],
            symbol=data["symbol"],
            side=PositionSide(data["side"]),
            entry_price=Decimal(data["entry_price"]),
            size=Decimal(data["size"]),
            leverage=float(data["leverage"]),
            unrealized_pnl=Decimal(data["unrealized_pnl"]),
            timestamp=datetime.fromisoformat(data["timestamp"]),
            liquidation_price=Decimal(data["liquidation_price"]) if data.get("liquidation_price") else None,
        )

    async def get_account_positions(
        self,
        account: str
    ) -> List[NormalizedPosition]:
        """Get all positions for an account from Redis."""
        if not self._redis:
            return []

        account_key = f"account:{account.lower()}:positions"
        symbols = await self._redis.smembers(account_key)

        positions = []
        for symbol in symbols:
            pos = await self.get_position(account, symbol)
            if pos:
                positions.append(pos)

        return positions

    async def get_position_history(
        self,
        account: str,
        symbol: str,
        start_time: datetime,
        end_time: Optional[datetime] = None,
        limit: int = 1000
    ) -> List[NormalizedPosition]:
        """Get historical positions from TimescaleDB."""
        if not self._pg_pool:
            return []

        end_time = end_time or datetime.utcnow()

        async with self._pg_pool.acquire() as conn:
            rows = await conn.fetch(
                """
                SELECT time, account, symbol, side, entry_price,
                       size, leverage, unrealized_pnl, liquidation_price
                FROM normalized_positions
                WHERE account = $1 AND symbol = $2
                  AND time BETWEEN $3 AND $4
                ORDER BY time DESC
                LIMIT $5
                """,
                account.lower(),
                symbol.upper(),
                start_time,
                end_time,
                limit,
            )

        return [
            NormalizedPosition(
                account=row["account"],
                symbol=row["symbol"],
                side=PositionSide(row["side"]),
                entry_price=row["entry_price"],
                size=row["size"],
                leverage=float(row["leverage"]),
                unrealized_pnl=row["unrealized_pnl"],
                timestamp=row["time"],
                liquidation_price=row["liquidation_price"],
            )
            for row in rows
        ]

    # =========================================================================
    # Account Aggregates
    # =========================================================================

    async def get_account_aggregate(self, account: str) -> Optional[AccountAggregate]:
        """Calculate account aggregate from current positions."""
        positions = await self.get_account_positions(account)

        if not positions:
            return None

        total_value = sum(pos.size * pos.entry_price for pos in positions)
        total_pnl = sum(pos.unrealized_pnl for pos in positions)
        avg_leverage = sum(pos.leverage for pos in positions) / len(positions)
        symbols = list(set(pos.symbol for pos in positions))
        last_activity = max(pos.timestamp for pos in positions)

        return AccountAggregate(
            account=account.lower(),
            total_position_value=total_value,
            total_unrealized_pnl=total_pnl,
            position_count=len(positions),
            active_symbols=symbols,
            avg_leverage=avg_leverage,
            last_activity=last_activity,
        )

    async def get_top_whales(
        self,
        metric: str = "position_value",
        limit: int = 50
    ) -> List[AccountAggregate]:
        """
        Get top whales by specified metric.

        Note: This is a simplified implementation.
        Production version would use Redis sorted sets or TimescaleDB aggregates.
        """
        if not self._redis:
            return []

        # Get all account keys
        cursor = "0"
        accounts = set()

        while True:
            cursor, keys = await self._redis.scan(
                cursor=cursor,
                match="account:*:positions",
                count=1000
            )
            for key in keys:
                # Extract account from key
                parts = key.split(":")
                if len(parts) >= 2:
                    accounts.add(parts[1])

            if cursor == "0":
                break

        # Get aggregates for each account
        aggregates = []
        for account in accounts:
            agg = await self.get_account_aggregate(account)
            if agg:
                aggregates.append(agg)

        # Sort by metric
        if metric == "position_value":
            aggregates.sort(key=lambda x: x.total_position_value, reverse=True)
        elif metric == "pnl":
            aggregates.sort(key=lambda x: x.total_unrealized_pnl, reverse=True)
        elif metric == "leverage":
            aggregates.sort(key=lambda x: x.avg_leverage, reverse=True)

        return aggregates[:limit]

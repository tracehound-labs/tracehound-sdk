"""
🐕 Tracehound gRPC Server Implementation

This module implements the gRPC service defined in proto/tracehound.proto.

⚠️  This is example/reference code only!
"""

from __future__ import annotations

import asyncio
import logging
import time
from datetime import datetime
from typing import Optional

import grpc
from grpc import aio

from tracehound.models.position import NormalizedPosition, PositionSide
from tracehound.models.account import AccountAggregate
from services.normalizer.storage import StorageService
from services.normalizer.aggregator import PositionAggregator

logger = logging.getLogger(__name__)

# Server start time for uptime tracking
_SERVER_START_TIME: Optional[float] = None


class TracehoundGRPCServer:
    """
    gRPC server for Tracehound data service.

    🐕 Serves normalized whale position data to internal clients.

    This server implements the DataService defined in tracehound.proto:
    - StreamPositions: Real-time position streaming
    - GetAccountState: Account aggregate queries
    - GetPositionHistory: Historical data queries
    - HealthCheck: Service health monitoring

    Args:
        storage: Storage service for position data
        aggregator: Position aggregator for real-time state
        port: Port to listen on (default: 50051)
        max_workers: Maximum number of worker threads

    Example:
        >>> storage = StorageService(postgres_url, redis_url)
        >>> aggregator = PositionAggregator()
        >>> server = TracehoundGRPCServer(storage, aggregator)
        >>> await server.start()
    """

    def __init__(
        self,
        storage: StorageService,
        aggregator: PositionAggregator,
        port: int = 50051,
        max_workers: int = 10
    ):
        self.storage = storage
        self.aggregator = aggregator
        self.port = port
        self.max_workers = max_workers

        self._server: Optional[aio.Server] = None

    async def start(self) -> None:
        """Start the gRPC server."""
        global _SERVER_START_TIME
        _SERVER_START_TIME = time.time()

        self._server = aio.server(
            options=[
                ('grpc.max_send_message_length', 50 * 1024 * 1024),
                ('grpc.max_receive_message_length', 50 * 1024 * 1024),
            ]
        )

        # Register service implementation
        # Note: This would use the generated servicer class
        # add_DataServiceServicer_to_server(
        #     DataServiceImpl(self.storage, self.aggregator),
        #     self._server
        # )

        # Add insecure port (use TLS in production)
        self._server.add_insecure_port(f"[::]:{self.port}")

        await self._server.start()
        logger.info(f"🐕 gRPC server started on port {self.port}")

    async def stop(self, grace: float = 5.0) -> None:
        """Stop the gRPC server gracefully."""
        if self._server:
            await self._server.stop(grace)
            logger.info("🛑 gRPC server stopped")

    async def wait_for_termination(self) -> None:
        """Wait for server termination."""
        if self._server:
            await self._server.wait_for_termination()


class DataServiceImpl:
    """
    Implementation of the DataService gRPC service.

    This class implements all the RPC methods defined in tracehound.proto.
    """

    def __init__(
        self,
        storage: StorageService,
        aggregator: PositionAggregator
    ):
        self.storage = storage
        self.aggregator = aggregator

        # Active position streams
        self._streams: dict[str, asyncio.Queue] = {}

    async def StreamPositions(self, request, context):
        """
        Stream real-time position updates.

        This is a server-streaming RPC that pushes position updates
        as they occur.
        """
        logger.info(
            f"🐕 New position stream: account={request.account or 'all'}, "
            f"symbol={request.symbol or 'all'}"
        )

        # Create queue for this stream
        stream_id = f"{context.peer()}-{time.time()}"
        queue: asyncio.Queue = asyncio.Queue()
        self._streams[stream_id] = queue

        try:
            while True:
                # Wait for position update
                position = await queue.get()

                # Apply filters
                if request.account and position.account != request.account.lower():
                    continue
                if request.symbol and position.symbol != request.symbol.upper():
                    continue
                if request.side and position.side != request.side:
                    continue

                # Convert to proto and yield
                yield _position_to_proto(position)

        except asyncio.CancelledError:
            pass
        finally:
            del self._streams[stream_id]
            logger.info(f"🐕 Position stream closed: {stream_id}")

    async def GetAccountState(self, request, context):
        """Get current account state (aggregate)."""
        account = request.account.lower()

        aggregate = await self.storage.get_account_aggregate(account)

        if not aggregate:
            context.set_code(grpc.StatusCode.NOT_FOUND)
            context.set_details(f"Account {account} not found")
            return None

        return _aggregate_to_proto(aggregate)

    async def GetPositionHistory(self, request, context):
        """Get historical position data."""
        positions = await self.storage.get_position_history(
            account=request.account.lower(),
            symbol=request.symbol.upper(),
            start_time=datetime.fromtimestamp(request.start_time),
            end_time=datetime.fromtimestamp(request.end_time) if request.end_time else None,
            limit=request.limit or 1000,
        )

        # Note: Would return PositionHistory proto message
        return {
            "positions": [_position_to_proto(p) for p in positions],
            "has_more": len(positions) == (request.limit or 1000),
        }

    async def HealthCheck(self, request, context):
        """Health check endpoint."""
        uptime = time.time() - _SERVER_START_TIME if _SERVER_START_TIME else 0

        return {
            "status": "SERVING",
            "version": "0.1.0",
            "uptime_seconds": int(uptime),
        }

    def broadcast_position_update(self, position: NormalizedPosition) -> None:
        """Broadcast position update to all streams."""
        for queue in self._streams.values():
            try:
                queue.put_nowait(position)
            except asyncio.QueueFull:
                pass  # Drop if queue is full


def _position_to_proto(position: NormalizedPosition):
    """Convert NormalizedPosition to proto message."""
    # Note: Would return actual proto message
    return {
        "account": position.account,
        "symbol": position.symbol,
        "side": position.side.value if isinstance(position.side, PositionSide) else position.side,
        "entry_price": str(position.entry_price),
        "size": str(position.size),
        "leverage": position.leverage,
        "unrealized_pnl": str(position.unrealized_pnl),
        "timestamp": int(position.timestamp.timestamp()),
        "liquidation_price": str(position.liquidation_price) if position.liquidation_price else None,
    }


def _aggregate_to_proto(aggregate: AccountAggregate):
    """Convert AccountAggregate to proto message."""
    return {
        "account": aggregate.account,
        "total_position_value": str(aggregate.total_position_value),
        "total_unrealized_pnl": str(aggregate.total_unrealized_pnl),
        "position_count": aggregate.position_count,
        "active_symbols": aggregate.active_symbols,
        "avg_leverage": aggregate.avg_leverage,
        "last_activity": int(aggregate.last_activity.timestamp()),
    }


async def run_server(
    postgres_url: str,
    redis_url: str,
    port: int = 50051
) -> None:
    """
    Run the gRPC server.

    This is a convenience function for running the server standalone.

    Example:
        >>> import asyncio
        >>> asyncio.run(run_server(
        ...     postgres_url="postgresql://...",
        ...     redis_url="redis://...",
        ...     port=50051
        ... ))
    """
    from services.normalizer.storage import StorageService
    from services.normalizer.aggregator import PositionAggregator

    storage = StorageService(postgres_url, redis_url)
    aggregator = PositionAggregator()

    await storage.connect()

    server = TracehoundGRPCServer(storage, aggregator, port)
    await server.start()

    logger.info("🐕 Tracehound gRPC server running. Press Ctrl+C to stop.")

    try:
        await server.wait_for_termination()
    except KeyboardInterrupt:
        pass
    finally:
        await server.stop()
        await storage.close()

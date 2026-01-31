"""
🐕 Tracehound gRPC Client Implementation

Internal gRPC client for low-latency position streaming.
This is used by internal services for real-time data access.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from datetime import datetime
from decimal import Decimal
from typing import Optional

import grpc

from tracehound.exceptions import (
    ConnectionError as TracehoundConnectionError,
)
from tracehound.models.account import AccountAggregate
from tracehound.models.position import NormalizedPosition, PositionSide


class TracehoundGRPCClient:
    """
    Async gRPC client for Tracehound data service.

    This client provides low-latency access to position data via gRPC.
    It supports both unary calls and streaming for real-time updates.

    🐕 This is primarily for internal services. Most users should use
    the REST-based TracehoundClient instead.

    Args:
        address: gRPC server address (e.g., "grpc.tracehound.io:50051")
        api_key: API key for authentication
        use_tls: Whether to use TLS encryption (default: True)
        timeout: Default timeout for unary calls in seconds

    Example:
        >>> async with TracehoundGRPCClient(
        ...     address="grpc.tracehound.io:50051",
        ...     api_key="sk_..."
        ... ) as client:
        ...     state = await client.get_account_state("0x742d35Cc...")
        ...     print(f"Total value: ${state.total_position_value}")
    """

    def __init__(
        self,
        address: str,
        api_key: Optional[str] = None,
        use_tls: bool = True,
        timeout: float = 30.0
    ):
        self.address = address
        self.api_key = api_key
        self.use_tls = use_tls
        self.timeout = timeout

        self._channel: Optional[grpc.aio.Channel] = None
        self._stub = None  # Will be DataServiceStub after proto generation

    async def connect(self) -> None:
        """
        Establish connection to gRPC server.

        This is called automatically when using the client as a context manager.

        Raises:
            TracehoundConnectionError: If connection fails
        """
        try:
            # Create channel based on TLS setting
            if self.use_tls:
                credentials = grpc.ssl_channel_credentials()
                self._channel = grpc.aio.secure_channel(
                    self.address,
                    credentials,
                    options=[
                        ('grpc.max_receive_message_length', 50 * 1024 * 1024),
                        ('grpc.keepalive_time_ms', 30000),
                    ]
                )
            else:
                self._channel = grpc.aio.insecure_channel(
                    self.address,
                    options=[
                        ('grpc.max_receive_message_length', 50 * 1024 * 1024),
                    ]
                )

            # Wait for channel to be ready
            await asyncio.wait_for(
                self._channel.channel_ready(),
                timeout=self.timeout
            )

            # Note: Stub initialization would happen here after proto generation
            # self._stub = DataServiceStub(self._channel)

        except asyncio.TimeoutError:
            raise TracehoundConnectionError(
                f"Timeout connecting to gRPC server at {self.address}"
            )
        except Exception as e:
            raise TracehoundConnectionError(
                f"Failed to connect to gRPC server: {e}"
            )

    async def close(self) -> None:
        """Close the gRPC channel."""
        if self._channel:
            await self._channel.close()
            self._channel = None
            self._stub = None

    async def __aenter__(self) -> TracehoundGRPCClient:
        """Async context manager entry."""
        await self.connect()
        return self

    async def __aexit__(self, *args: object) -> None:
        """Async context manager exit."""
        await self.close()

    def _get_metadata(self) -> list[tuple[str, str]]:
        """Get gRPC call metadata including auth token."""
        metadata = []
        if self.api_key:
            metadata.append(("authorization", f"Bearer {self.api_key}"))
        return metadata

    async def stream_positions(
        self,
        account: Optional[str] = None,
        symbol: Optional[str] = None,
        side: Optional[PositionSide] = None
    ) -> AsyncIterator[NormalizedPosition]:
        """
        Stream real-time position updates.

        🐕 Get notified instantly when whale positions change.

        Args:
            account: Filter by whale account (optional)
            symbol: Filter by trading symbol (optional)
            side: Filter by position side (optional)

        Yields:
            NormalizedPosition objects as they update

        Example:
            >>> async for position in client.stream_positions(symbol="ETH"):
            ...     print(f"Update: {position.account} - {position.side}")
        """
        if not self._channel:
            raise TracehoundConnectionError("Client not connected. Use 'async with' context manager.")

        # Build request
        # Note: This would use the generated proto classes
        # request = PositionRequest(
        #     account=account,
        #     symbol=symbol,
        #     side=side.value if side else None
        # )

        # Placeholder implementation
        raise NotImplementedError(
            "gRPC streaming requires proto generation. "
            "Run proto/generate.sh to generate the required classes."
        )

    async def get_account_state(self, account: str) -> AccountAggregate:
        """
        Get current account state via gRPC.

        Args:
            account: Whale account address

        Returns:
            AccountAggregate with current state

        Raises:
            NotFoundError: If account not found
            TracehoundConnectionError: If not connected
        """
        if not self._channel:
            raise TracehoundConnectionError("Client not connected. Use 'async with' context manager.")

        # Placeholder - would use generated proto classes
        raise NotImplementedError(
            "gRPC calls require proto generation. "
            "Run proto/generate.sh to generate the required classes."
        )

    async def get_position_history(
        self,
        account: str,
        symbol: str,
        start_time: datetime,
        end_time: Optional[datetime] = None
    ) -> list[NormalizedPosition]:
        """
        Get historical position data via gRPC.

        Args:
            account: Whale account address
            symbol: Trading symbol
            start_time: Start of time range
            end_time: End of time range (default: now)

        Returns:
            List of historical position snapshots
        """
        if not self._channel:
            raise TracehoundConnectionError("Client not connected. Use 'async with' context manager.")

        # Placeholder - would use generated proto classes
        raise NotImplementedError(
            "gRPC calls require proto generation. "
            "Run proto/generate.sh to generate the required classes."
        )


def _proto_to_position(proto_position: object) -> NormalizedPosition:
    """
    Convert protobuf position to Pydantic model.

    This helper converts the gRPC response into our public data model.
    Note: proto_position is a generated protobuf class (typed as object here).
    """
    # Type ignore comments because proto classes are generated
    return NormalizedPosition(
        account=proto_position.account,
        symbol=proto_position.symbol,
        side=PositionSide(proto_position.side),
        entry_price=Decimal(proto_position.entry_price),
        size=Decimal(proto_position.size),
        leverage=proto_position.leverage,
        unrealized_pnl=Decimal(proto_position.unrealized_pnl),
        timestamp=datetime.fromtimestamp(proto_position.timestamp),
        liquidation_price=(
            Decimal(proto_position.liquidation_price)
            if getattr(proto_position, "liquidation_price", None)
            else None
        )
    )


def _proto_to_account_state(proto_state: object) -> AccountAggregate:
    """Convert protobuf account state to Pydantic model."""
    return AccountAggregate(
        account=proto_state.account,
        total_position_value=Decimal(proto_state.total_position_value),
        total_unrealized_pnl=Decimal(proto_state.total_unrealized_pnl),
        position_count=proto_state.position_count,
        active_symbols=list(proto_state.active_symbols),
        avg_leverage=proto_state.avg_leverage,
        last_activity=datetime.fromtimestamp(proto_state.last_activity)
    )

"""
Tracehound SDK Client

Public Python client for querying normalized whale position data.

Example:
    >>> from tracehound import TracehoundClient
    >>>
    >>> client = TracehoundClient(api_key="your_api_key")
    >>>
    >>> # Get current positions for a whale
    >>> positions = client.get_positions(account="0x742d35Cc...")
    >>>
    >>> # Get top whales by position value
    >>> top_whales = client.get_top_whales(symbol="ETH", limit=10)
    >>>
    >>> # Stream real-time position updates
    >>> for position in client.stream_positions(symbol="ETH"):
    ...     print(f"Whale {position.account} updated position")
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from typing import Optional

import httpx

from tracehound.exceptions import (
    AuthenticationError,
    NotFoundError,
    RateLimitError,
    TracehoundAPIError,
    ValidationError,
)
from tracehound.models.account import AccountAggregate
from tracehound.models.position import NormalizedPosition, PositionSide


class TracehoundClient:
    """
    Main client for interacting with Tracehound data service.

    This client provides a high-level interface to query normalized
    whale position data from Hyperliquid.

    Args:
        api_key: Your Tracehound API key. Can also be set via
            TRACEHOUND_API_KEY environment variable.
        base_url: API base URL (default: production endpoint).
            Can also be set via TRACEHOUND_BASE_URL environment variable.
        timeout: Request timeout in seconds (default: 30.0)

    Example:
        >>> # Using API key directly
        >>> client = TracehoundClient(api_key="sk_...")
        >>>
        >>> # Using environment variable
        >>> # export TRACEHOUND_API_KEY=sk_...
        >>> client = TracehoundClient()
        >>>
        >>> # As context manager
        >>> with TracehoundClient(api_key="sk_...") as client:
        ...     positions = client.get_positions(symbol="ETH")

    Raises:
        AuthenticationError: If no API key is provided or found in environment
    """

    DEFAULT_BASE_URL = "https://api.tracehound.io/v1"

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        timeout: float = 30.0
    ):
        # Get API key from parameter or environment
        self.api_key = api_key or os.environ.get("TRACEHOUND_API_KEY")
        if not self.api_key:
            raise AuthenticationError(
                "API key is required. Pass api_key parameter or set "
                "TRACEHOUND_API_KEY environment variable."
            )

        # Get base URL from parameter or environment
        self.base_url = (
            base_url or
            os.environ.get("TRACEHOUND_BASE_URL") or
            self.DEFAULT_BASE_URL
        ).rstrip('/')

        self.timeout = timeout

        # Initialize HTTP client
        self._client = httpx.Client(
            base_url=self.base_url,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "User-Agent": "tracehound-sdk/0.1.0",
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            timeout=timeout
        )

    def get_positions(
        self,
        account: Optional[str] = None,
        symbol: Optional[str] = None,
        side: Optional[PositionSide] = None,
        min_size: Optional[float] = None,
        max_size: Optional[float] = None,
        min_leverage: Optional[float] = None,
        max_leverage: Optional[float] = None,
        limit: int = 100,
        offset: int = 0
    ) -> list[NormalizedPosition]:
        """
        Get current positions with optional filters.

        🐕 This is the main method for sniffing out whale positions.

        Args:
            account: Filter by whale account address (Ethereum address format)
            symbol: Filter by trading pair (e.g., "ETH", "BTC")
            side: Filter by position side (LONG/SHORT)
            min_size: Minimum position size filter
            max_size: Maximum position size filter
            min_leverage: Minimum leverage filter
            max_leverage: Maximum leverage filter
            limit: Maximum number of results (default: 100, max: 1000)
            offset: Pagination offset (default: 0)

        Returns:
            List of normalized positions matching the filters

        Raises:
            TracehoundAPIError: If API request fails
            AuthenticationError: If API key is invalid
            RateLimitError: If rate limit exceeded
            ValidationError: If parameters are invalid

        Example:
            >>> # Get all ETH long positions with size > 10
            >>> positions = client.get_positions(
            ...     symbol="ETH",
            ...     side=PositionSide.LONG,
            ...     min_size=10.0
            ... )
            >>>
            >>> # Get positions for a specific whale
            >>> positions = client.get_positions(
            ...     account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEb"
            ... )
        """
        # Validate parameters
        if limit < 1:
            raise ValidationError("limit must be >= 1", field="limit")
        if limit > 1000:
            raise ValidationError("limit must be <= 1000", field="limit")
        if offset < 0:
            raise ValidationError("offset must be >= 0", field="offset")

        # Build query parameters
        params: dict[str, str | int | float] = {
            "limit": min(limit, 1000),
            "offset": offset
        }

        if account:
            # Validate Ethereum address format
            if not account.startswith('0x') or len(account) != 42:
                raise ValidationError(
                    "Invalid Ethereum address format",
                    field="account"
                )
            params["account"] = account.lower()

        if symbol:
            params["symbol"] = symbol.upper()

        if side:
            params["side"] = side.value

        if min_size is not None:
            if min_size < 0:
                raise ValidationError("min_size must be >= 0", field="min_size")
            params["min_size"] = min_size

        if max_size is not None:
            if max_size < 0:
                raise ValidationError("max_size must be >= 0", field="max_size")
            params["max_size"] = max_size

        if min_leverage is not None:
            if min_leverage < 1:
                raise ValidationError(
                    "min_leverage must be >= 1",
                    field="min_leverage"
                )
            params["min_leverage"] = min_leverage

        if max_leverage is not None:
            if max_leverage < 1:
                raise ValidationError(
                    "max_leverage must be >= 1",
                    field="max_leverage"
                )
            params["max_leverage"] = max_leverage

        try:
            response = self._client.get("/positions", params=params)
            response.raise_for_status()

            data = response.json()
            return [NormalizedPosition(**item) for item in data["positions"]]

        except httpx.HTTPStatusError as e:
            self._handle_http_error(e)
            raise  # This line won't be reached, but helps type checker

    def get_position(
        self,
        account: str,
        symbol: str
    ) -> Optional[NormalizedPosition]:
        """
        Get a specific position by account and symbol.

        Args:
            account: Whale account address
            symbol: Trading pair symbol

        Returns:
            NormalizedPosition if found, None otherwise

        Example:
            >>> position = client.get_position(
            ...     account="0x742d35Cc...",
            ...     symbol="ETH"
            ... )
            >>> if position:
            ...     print(f"Entry price: ${position.entry_price}")
        """
        positions = self.get_positions(account=account, symbol=symbol, limit=1)
        return positions[0] if positions else None

    def get_account_aggregate(self, account: str) -> AccountAggregate:
        """
        Get aggregated statistics for a whale account.

        🐕 Get a complete overview of a whale's trading activity.

        Args:
            account: Whale account address (Ethereum address format)

        Returns:
            Account aggregate data including total position value,
            unrealized PnL, position count, and more.

        Raises:
            NotFoundError: If account has no recorded activity
            AuthenticationError: If API key is invalid
            RateLimitError: If rate limit exceeded

        Example:
            >>> agg = client.get_account_aggregate("0x742d35Cc...")
            >>> print(f"Total PnL: ${agg.total_unrealized_pnl}")
            >>> print(f"Active symbols: {', '.join(agg.active_symbols)}")
        """
        # Validate Ethereum address format
        if not account.startswith('0x') or len(account) != 42:
            raise ValidationError(
                "Invalid Ethereum address format",
                field="account"
            )

        try:
            response = self._client.get(
                f"/accounts/{account.lower()}/aggregate"
            )
            response.raise_for_status()

            return AccountAggregate(**response.json())

        except httpx.HTTPStatusError as e:
            self._handle_http_error(e)
            raise

    def get_top_whales(
        self,
        symbol: Optional[str] = None,
        metric: str = "position_value",
        limit: int = 50
    ) -> list[AccountAggregate]:
        """
        Get top whales ranked by specified metric.

        🐕 Find the biggest fish in the sea.

        Args:
            symbol: Filter by trading pair (optional)
            metric: Ranking metric. Options:
                - "position_value": Total position value in USD (default)
                - "pnl": Total unrealized profit/loss
                - "leverage": Average leverage
            limit: Number of results (default: 50, max: 100)

        Returns:
            List of top whale accounts sorted by metric

        Raises:
            ValidationError: If metric is invalid
            TracehoundAPIError: If API request fails

        Example:
            >>> # Get top 10 ETH whales by position value
            >>> top = client.get_top_whales(symbol="ETH", limit=10)
            >>> for whale in top:
            ...     print(f"{whale.account[:10]}... ${whale.total_position_value}")
        """
        valid_metrics = {"position_value", "pnl", "leverage"}
        if metric not in valid_metrics:
            raise ValidationError(
                f"Invalid metric. Must be one of: {valid_metrics}",
                field="metric"
            )

        if limit < 1:
            raise ValidationError("limit must be >= 1", field="limit")
        if limit > 100:
            raise ValidationError("limit must be <= 100", field="limit")

        params: dict[str, str | int] = {
            "metric": metric,
            "limit": min(limit, 100)
        }

        if symbol:
            params["symbol"] = symbol.upper()

        try:
            response = self._client.get("/whales/top", params=params)
            response.raise_for_status()

            data = response.json()
            return [AccountAggregate(**item) for item in data["whales"]]

        except httpx.HTTPStatusError as e:
            self._handle_http_error(e)
            raise

    def get_position_history(
        self,
        account: str,
        symbol: str,
        start_time: Optional[str] = None,
        end_time: Optional[str] = None,
        limit: int = 100
    ) -> list[NormalizedPosition]:
        """
        Get historical position snapshots for an account.

        🐕 Track the trail of a whale's position over time.

        Args:
            account: Whale account address
            symbol: Trading pair symbol
            start_time: Start time in ISO format (e.g., "2024-01-01T00:00:00Z")
            end_time: End time in ISO format
            limit: Maximum number of snapshots (default: 100, max: 1000)

        Returns:
            List of historical position snapshots, ordered by time descending

        Example:
            >>> history = client.get_position_history(
            ...     account="0x742d35Cc...",
            ...     symbol="ETH",
            ...     start_time="2024-01-01T00:00:00Z"
            ... )
        """
        # Validate address
        if not account.startswith('0x') or len(account) != 42:
            raise ValidationError(
                "Invalid Ethereum address format",
                field="account"
            )

        params: dict[str, str | int] = {
            "symbol": symbol.upper(),
            "limit": min(limit, 1000)
        }

        if start_time:
            params["start_time"] = start_time
        if end_time:
            params["end_time"] = end_time

        try:
            response = self._client.get(
                f"/accounts/{account.lower()}/positions/history",
                params=params
            )
            response.raise_for_status()

            data = response.json()
            return [NormalizedPosition(**item) for item in data["positions"]]

        except httpx.HTTPStatusError as e:
            self._handle_http_error(e)
            raise

    def stream_positions(
        self,
        symbol: Optional[str] = None,
        account: Optional[str] = None
    ) -> Iterator[NormalizedPosition]:
        """
        Stream real-time position updates via Server-Sent Events.

        🐕 Get notified instantly when whales make moves.

        This is a blocking call that yields position updates as they occur.

        Args:
            symbol: Filter by trading pair
            account: Filter by whale account

        Yields:
            NormalizedPosition objects as they update

        Example:
            >>> for position in client.stream_positions(symbol="ETH"):
            ...     print(f"🐕 Scent detected: {position.account}")
            ...     print(f"   {position.side.value} {position.size} @ ${position.entry_price}")

        Note:
            This method blocks indefinitely. Use in a separate thread
            or async context for non-blocking operation.

        Coming Soon:
            Real-time streaming will be available in v0.2.0
        """
        # TODO: Implement SSE streaming in v0.2.0
        raise NotImplementedError(
            "🐕 Real-time streaming will be available in v0.2.0. "
            "Stay tuned! For now, use get_positions() with polling."
        )

    def _handle_http_error(self, error: httpx.HTTPStatusError) -> None:
        """
        Handle HTTP errors and raise appropriate exceptions.

        Args:
            error: The httpx HTTP status error

        Raises:
            AuthenticationError: For 401 errors
            RateLimitError: For 429 errors
            NotFoundError: For 404 errors
            TracehoundAPIError: For all other errors
        """
        status = error.response.status_code

        try:
            body = error.response.json()
            message = body.get("error", {}).get("message", str(error))
        except Exception:
            message = error.response.text or str(error)

        if status == 401:
            raise AuthenticationError(
                f"Invalid API key: {message}"
            )
        elif status == 429:
            retry_after = error.response.headers.get("Retry-After")
            raise RateLimitError(
                f"Rate limit exceeded: {message}",
                retry_after=int(retry_after) if retry_after else None
            )
        elif status == 404:
            raise NotFoundError(f"Resource not found: {message}")
        elif status == 400:
            raise ValidationError(f"Invalid request: {message}")
        else:
            raise TracehoundAPIError(
                message=f"API request failed: {message}",
                status_code=status,
                response_body=error.response.text
            )

    def health_check(self) -> bool:
        """
        Check if the Tracehound API is reachable.

        Returns:
            True if API is healthy, False otherwise

        Example:
            >>> if client.health_check():
            ...     print("API is up!")
        """
        try:
            response = self._client.get("/health")
            return response.status_code == 200
        except Exception:
            return False

    def close(self) -> None:
        """
        Close the HTTP client and release resources.

        This method should be called when you're done using the client.
        Alternatively, use the client as a context manager.

        Example:
            >>> client = TracehoundClient(api_key="...")
            >>> # ... use client ...
            >>> client.close()
        """
        self._client.close()

    def __enter__(self) -> TracehoundClient:
        """Enter context manager."""
        return self

    def __exit__(self, *args: object) -> None:
        """Exit context manager and close client."""
        self.close()

    def __repr__(self) -> str:
        """Return string representation of client."""
        # api_key is guaranteed to be set (we raise in __init__ if not)
        key_suffix = self.api_key[-4:] if self.api_key and len(self.api_key) > 4 else "****"
        return (
            f"TracehoundClient(base_url='{self.base_url}', "
            f"api_key='***{key_suffix}')"
        )

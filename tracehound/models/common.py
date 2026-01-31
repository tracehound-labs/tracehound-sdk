"""
Common types and enums used across the Tracehound SDK.

This module contains shared enums and types that are used by multiple models.
"""

from enum import Enum


class TimeInterval(str, Enum):
    """
    Time interval for historical queries.

    Use these intervals when querying time-series data like position history.

    Example:
        >>> from tracehound.models import TimeInterval
        >>> # Get hourly snapshots
        >>> history = client.get_position_history(
        ...     account="0x...",
        ...     symbol="ETH",
        ...     interval=TimeInterval.HOUR_1
        ... )
    """
    MINUTE_1 = "1m"
    MINUTE_5 = "5m"
    MINUTE_15 = "15m"
    HOUR_1 = "1h"
    HOUR_4 = "4h"
    DAY_1 = "1d"
    WEEK_1 = "1w"


class SortOrder(str, Enum):
    """
    Sort order for queries.

    Use to specify ascending or descending order in list queries.

    Example:
        >>> from tracehound.models import SortOrder
        >>> positions = client.get_positions(
        ...     symbol="ETH",
        ...     sort_by="size",
        ...     sort_order=SortOrder.DESC
        ... )
    """
    ASC = "asc"
    DESC = "desc"


class TradeAction(str, Enum):
    """
    Trade action type (internal use).

    Represents the action taken in a trade event.
    """
    BUY = "BUY"
    SELL = "SELL"


class PositionStatus(str, Enum):
    """
    Position status.

    Indicates the current status of a position.
    """
    OPEN = "OPEN"
    CLOSED = "CLOSED"
    LIQUIDATED = "LIQUIDATED"

"""
🐕 Tracehound SDK - Sniff Out Smart Money

Python SDK for tracking whale behavior on Hyperliquid DEX.

This package provides:
- Normalized whale position data
- Account aggregate statistics
- Real-time position streaming (coming soon)
- Type-safe Pydantic models

Quick Start:
    >>> from tracehound import TracehoundClient
    >>> client = TracehoundClient(api_key="your_api_key")
    >>> positions = client.get_positions(symbol="ETH")

For more information, visit https://docs.tracehound.io
"""

__version__ = "0.1.0"
__author__ = "Tracehound Labs"
__email__ = "hello@tracehound.io"

from tracehound.client import TracehoundClient
from tracehound.exceptions import (
    AuthenticationError,
    NotFoundError,
    RateLimitError,
    TracehoundAPIError,
    TracehoundError,
    ValidationError,
)
from tracehound.models.account import AccountAggregate
from tracehound.models.common import SortOrder, TimeInterval
from tracehound.models.position import NormalizedPosition, PositionSide

__all__ = [
    # Client
    "TracehoundClient",
    # Models
    "NormalizedPosition",
    "PositionSide",
    "AccountAggregate",
    "TimeInterval",
    "SortOrder",
    # Exceptions
    "TracehoundError",
    "TracehoundAPIError",
    "AuthenticationError",
    "RateLimitError",
    "NotFoundError",
    "ValidationError",
]

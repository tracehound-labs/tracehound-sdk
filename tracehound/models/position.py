"""
🐕 Tracehound Position Models - Public Schema

This module defines the standardized position data structure.
All users can rely on this schema to build their applications.

Schema Stability:
    This is the public schema - it will not change without major version bump.
    Users can rely on this structure for their trading algorithms.
"""

from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Annotated, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PositionSide(str, Enum):
    """
    Position side enumeration.

    Indicates whether a position is long (betting price goes up)
    or short (betting price goes down).

    Example:
        >>> from tracehound.models import PositionSide
        >>> side = PositionSide.LONG
        >>> print(f"Position is {side.value}")
        Position is LONG
    """
    LONG = "LONG"
    SHORT = "SHORT"


# Type alias for validated Ethereum address
EthereumAddress = Annotated[
    str,
    Field(
        pattern=r"^0x[a-fA-F0-9]{40}$",
        description="Ethereum address in hex format"
    )
]


class NormalizedPosition(BaseModel):
    """
    Normalized position data structure.

    This is the core data model representing a whale's position on Hyperliquid.
    All position data returned by the SDK uses this schema.

    🐕 This is the public schema - it will not change without major version bump.
    Users can rely on this structure for their trading algorithms.

    Attributes:
        account: Trader account address (whale identifier)
        symbol: Trading pair symbol (e.g., 'ETH', 'BTC')
        side: Position side: LONG or SHORT
        entry_price: Average entry price (volume-weighted)
        size: Position size in base currency
        leverage: Leverage multiplier (1.0 to 100.0)
        unrealized_pnl: Unrealized profit/loss in USD
        timestamp: Last update timestamp (UTC)
        liquidation_price: Estimated liquidation price (optional)
        margin: Position margin in USD (optional)
        notional_value: Total position value in USD (optional)

    Example:
        >>> position = NormalizedPosition(
        ...     account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
        ...     symbol="ETH",
        ...     side=PositionSide.LONG,
        ...     entry_price=Decimal("2250.50"),
        ...     size=Decimal("10.5"),
        ...     leverage=5.0,
        ...     unrealized_pnl=Decimal("1250.00"),
        ...     timestamp=datetime.now()
        ... )
        >>> print(f"Position value: ${position.size * position.entry_price}")
    """

    model_config = ConfigDict(
        # Prevent additional fields - ensures schema stability
        extra='forbid',
        # Use enum values in serialization
        use_enum_values=True,
        # Validate on assignment
        validate_assignment=True,
        # JSON schema settings
        json_schema_extra={
            "example": {
                "account": "0x742d35cc6634c0532925a3b844bc9e7595f0beba",
                "symbol": "ETH",
                "side": "LONG",
                "entry_price": "2250.50",
                "size": "10.5",
                "leverage": 5.0,
                "unrealized_pnl": "1250.00",
                "timestamp": "2024-01-15T10:30:00Z",
                "liquidation_price": "1800.00"
            }
        }
    )

    account: str = Field(
        ...,
        description="Trader account address (whale identifier)",
        min_length=42,
        max_length=42,
    )

    symbol: str = Field(
        ...,
        description="Trading pair symbol (e.g., 'ETH', 'BTC')",
        min_length=1,
        max_length=20,
    )

    side: PositionSide = Field(
        ...,
        description="Position side: LONG or SHORT"
    )

    entry_price: Decimal = Field(
        ...,
        description="Average entry price (volume-weighted)",
        gt=Decimal("0"),
    )

    size: Decimal = Field(
        ...,
        description="Position size in base currency",
        gt=Decimal("0"),
    )

    leverage: float = Field(
        ...,
        description="Leverage multiplier",
        ge=1.0,
        le=100.0
    )

    unrealized_pnl: Decimal = Field(
        ...,
        description="Unrealized profit/loss in USD"
    )

    timestamp: datetime = Field(
        ...,
        description="Last update timestamp (UTC)"
    )

    liquidation_price: Optional[Decimal] = Field(
        None,
        description="Estimated liquidation price"
    )

    margin: Optional[Decimal] = Field(
        None,
        description="Position margin in USD"
    )

    notional_value: Optional[Decimal] = Field(
        None,
        description="Total position value in USD (size * entry_price)"
    )

    @field_validator('account')
    @classmethod
    def validate_account(cls, v: str) -> str:
        """
        Validate and normalize Ethereum address format.

        Args:
            v: The account address to validate

        Returns:
            Normalized lowercase address

        Raises:
            ValueError: If address format is invalid
        """
        if not v.startswith('0x'):
            raise ValueError('Address must start with 0x')
        if len(v) != 42:
            raise ValueError('Address must be 42 characters (including 0x prefix)')
        if not re.match(r'^0x[a-fA-F0-9]{40}$', v):
            raise ValueError('Address must contain only hexadecimal characters')
        return v.lower()  # Normalize to lowercase

    @field_validator('symbol')
    @classmethod
    def validate_symbol(cls, v: str) -> str:
        """
        Validate and normalize trading symbol.

        Args:
            v: The symbol to validate

        Returns:
            Normalized uppercase symbol

        Raises:
            ValueError: If symbol format is invalid
        """
        if not v.isalnum():
            raise ValueError('Symbol must contain only alphanumeric characters')
        return v.upper()  # Normalize to uppercase

    @field_validator('entry_price', 'size', mode='before')
    @classmethod
    def convert_to_decimal(cls, v: str | int | float | Decimal) -> Decimal:
        """
        Convert various numeric types to Decimal.

        Args:
            v: Value to convert (string, int, float, or Decimal)

        Returns:
            Decimal representation
        """
        if isinstance(v, Decimal):
            return v
        return Decimal(str(v))

    @property
    def position_value(self) -> Decimal:
        """
        Calculate the total position value.

        Returns:
            Position value in USD (size * entry_price)
        """
        return self.size * self.entry_price

    @property
    def roi_percent(self) -> Decimal:
        """
        Calculate the return on investment percentage.

        Returns:
            ROI as percentage (e.g., 5.25 for 5.25%)
        """
        if self.position_value == 0:
            return Decimal("0")
        return (self.unrealized_pnl / self.position_value) * 100

    def is_profitable(self) -> bool:
        """
        Check if the position is currently profitable.

        Returns:
            True if unrealized PnL is positive
        """
        return self.unrealized_pnl > 0

    def is_long(self) -> bool:
        """
        Check if this is a long position.

        Returns:
            True if position side is LONG
        """
        return self.side == PositionSide.LONG

    def is_short(self) -> bool:
        """
        Check if this is a short position.

        Returns:
            True if position side is SHORT
        """
        return self.side == PositionSide.SHORT

    def to_dict(self) -> dict:
        """
        Convert position to dictionary with string decimals.

        Returns:
            Dictionary representation with Decimals as strings
        """
        data = self.model_dump()
        # Convert Decimals to strings for JSON serialization
        for key, value in data.items():
            if isinstance(value, Decimal):
                data[key] = str(value)
        return data

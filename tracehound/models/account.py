"""
🐕 Tracehound Account Models

This module defines the account aggregate data structure.
Use these models to get a high-level overview of a whale's trading activity.
"""

from __future__ import annotations

import re
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AccountAggregate(BaseModel):
    """
    Aggregated account statistics.

    Provides a high-level overview of a whale's trading activity,
    including total position value, PnL, and active symbols.

    🐕 Use this to quickly assess a whale's overall market exposure.

    Attributes:
        account: Trader account address (lowercase hex)
        total_position_value: Total position value in USD
        total_unrealized_pnl: Sum of unrealized PnL across all positions
        position_count: Number of open positions
        active_symbols: List of symbols with open positions
        avg_leverage: Average leverage across positions
        last_activity: Timestamp of last trading activity
        total_margin_used: Total margin used (optional)
        win_rate: Win rate percentage (optional)

    Example:
        >>> agg = client.get_account_aggregate("0x742d35Cc...")
        >>> print(f"Total Value: ${agg.total_position_value:,.2f}")
        >>> print(f"PnL: ${agg.total_unrealized_pnl:+,.2f}")
        >>> print(f"Positions: {agg.position_count}")
        >>> print(f"Active in: {', '.join(agg.active_symbols)}")
    """

    model_config = ConfigDict(
        extra='forbid',
        validate_assignment=True,
        json_schema_extra={
            "example": {
                "account": "0x742d35cc6634c0532925a3b844bc9e7595f0beba",
                "total_position_value": "1250000.00",
                "total_unrealized_pnl": "45000.00",
                "position_count": 5,
                "active_symbols": ["ETH", "BTC", "SOL"],
                "avg_leverage": 3.5,
                "last_activity": "2024-01-15T10:30:00Z"
            }
        }
    )

    account: str = Field(
        ...,
        description="Trader account address (lowercase hex)",
        min_length=42,
        max_length=42
    )

    total_position_value: Decimal = Field(
        ...,
        description="Total position value in USD",
        ge=Decimal("0")
    )

    total_unrealized_pnl: Decimal = Field(
        ...,
        description="Sum of unrealized PnL across all positions"
    )

    position_count: int = Field(
        ...,
        description="Number of open positions",
        ge=0
    )

    active_symbols: list[str] = Field(
        default_factory=list,
        description="List of symbols with open positions"
    )

    avg_leverage: float = Field(
        ...,
        description="Average leverage across positions",
        ge=0.0
    )

    last_activity: datetime = Field(
        ...,
        description="Timestamp of last trading activity (UTC)"
    )

    total_margin_used: Optional[Decimal] = Field(
        None,
        description="Total margin used across all positions"
    )

    win_rate: Optional[float] = Field(
        None,
        description="Historical win rate percentage (0-100)",
        ge=0.0,
        le=100.0
    )

    realized_pnl_24h: Optional[Decimal] = Field(
        None,
        description="Realized PnL in the last 24 hours"
    )

    @field_validator('account')
    @classmethod
    def validate_account(cls, v: str) -> str:
        """Validate and normalize Ethereum address format."""
        if not v.startswith('0x'):
            raise ValueError('Address must start with 0x')
        if len(v) != 42:
            raise ValueError('Address must be 42 characters')
        if not re.match(r'^0x[a-fA-F0-9]{40}$', v):
            raise ValueError('Address must contain only hex characters')
        return v.lower()

    @field_validator('active_symbols')
    @classmethod
    def validate_symbols(cls, v: list[str]) -> list[str]:
        """Normalize symbols to uppercase."""
        return [symbol.upper() for symbol in v]

    @field_validator('total_position_value', 'total_unrealized_pnl', mode='before')
    @classmethod
    def convert_to_decimal(cls, v: str | int | float | Decimal) -> Decimal:
        """Convert various numeric types to Decimal."""
        if isinstance(v, Decimal):
            return v
        return Decimal(str(v))

    @property
    def is_profitable(self) -> bool:
        """Check if overall portfolio is profitable."""
        return self.total_unrealized_pnl > 0

    @property
    def risk_level(self) -> str:
        """
        Estimate risk level based on leverage.

        Returns:
            'low' (1-3x), 'medium' (3-10x), 'high' (10x+)
        """
        if self.avg_leverage <= 3:
            return "low"
        elif self.avg_leverage <= 10:
            return "medium"
        else:
            return "high"

    def get_exposure_ratio(self, total_balance: Decimal) -> Decimal:
        """
        Calculate exposure ratio (position value / total balance).

        Args:
            total_balance: Total account balance in USD

        Returns:
            Exposure ratio as decimal (e.g., 0.75 for 75%)
        """
        if total_balance == 0:
            return Decimal("0")
        return self.total_position_value / total_balance


class AccountSummary(BaseModel):
    """
    Minimal account summary for list views.

    A lightweight version of AccountAggregate with only essential fields.
    Used in list endpoints to reduce payload size.
    """

    model_config = ConfigDict(extra='forbid')

    account: str = Field(..., description="Trader account address")
    total_position_value: Decimal = Field(..., description="Total position value")
    position_count: int = Field(..., description="Number of open positions")
    last_activity: datetime = Field(..., description="Last activity timestamp")

    @field_validator('account')
    @classmethod
    def validate_account(cls, v: str) -> str:
        """Normalize address to lowercase."""
        return v.lower()

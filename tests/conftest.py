"""
🐕 Pytest Configuration and Fixtures

Shared fixtures and configuration for Tracehound SDK tests.
"""

import pytest
from datetime import datetime
from decimal import Decimal

from tracehound.models.position import NormalizedPosition, PositionSide
from tracehound.models.account import AccountAggregate


@pytest.fixture
def sample_position():
    """Create a sample NormalizedPosition for testing."""
    return NormalizedPosition(
        account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
        symbol="ETH",
        side=PositionSide.LONG,
        entry_price=Decimal("2250.50"),
        size=Decimal("10.5"),
        leverage=5.0,
        unrealized_pnl=Decimal("1250.00"),
        timestamp=datetime(2024, 1, 15, 10, 30, 0),
        liquidation_price=Decimal("1800.00")
    )


@pytest.fixture
def sample_short_position():
    """Create a sample short position for testing."""
    return NormalizedPosition(
        account="0x8f3cf7ad23cd3cadbd9735aff958023239c6a063",
        symbol="BTC",
        side=PositionSide.SHORT,
        entry_price=Decimal("42000.00"),
        size=Decimal("2.5"),
        leverage=10.0,
        unrealized_pnl=Decimal("-500.00"),
        timestamp=datetime(2024, 1, 15, 11, 0, 0)
    )


@pytest.fixture
def sample_account_aggregate():
    """Create a sample AccountAggregate for testing."""
    return AccountAggregate(
        account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
        total_position_value=Decimal("150000.00"),
        total_unrealized_pnl=Decimal("7500.00"),
        position_count=3,
        active_symbols=["ETH", "BTC", "SOL"],
        avg_leverage=5.5,
        last_activity=datetime(2024, 1, 15, 12, 0, 0)
    )


@pytest.fixture
def valid_ethereum_address():
    """Return a valid Ethereum address for testing."""
    return "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA"


@pytest.fixture
def mock_positions_response():
    """Create a mock API response for positions."""
    return {
        "positions": [
            {
                "account": "0x742d35cc6634c0532925a3b844bc9e7595f0beba",
                "symbol": "ETH",
                "side": "LONG",
                "entry_price": "2250.50",
                "size": "10.5",
                "leverage": 5.0,
                "unrealized_pnl": "1250.00",
                "timestamp": "2024-01-15T10:30:00Z",
                "liquidation_price": "1800.00"
            },
            {
                "account": "0x8f3cf7ad23cd3cadbd9735aff958023239c6a063",
                "symbol": "ETH",
                "side": "SHORT",
                "entry_price": "2300.00",
                "size": "5.0",
                "leverage": 3.0,
                "unrealized_pnl": "-150.00",
                "timestamp": "2024-01-15T10:45:00Z"
            }
        ]
    }


@pytest.fixture
def mock_whales_response():
    """Create a mock API response for top whales."""
    return {
        "whales": [
            {
                "account": "0x742d35cc6634c0532925a3b844bc9e7595f0beba",
                "total_position_value": "1000000.00",
                "total_unrealized_pnl": "50000.00",
                "position_count": 10,
                "active_symbols": ["ETH", "BTC", "SOL"],
                "avg_leverage": 5.0,
                "last_activity": "2024-01-15T10:30:00Z"
            },
            {
                "account": "0x8f3cf7ad23cd3cadbd9735aff958023239c6a063",
                "total_position_value": "750000.00",
                "total_unrealized_pnl": "25000.00",
                "position_count": 5,
                "active_symbols": ["ETH", "BTC"],
                "avg_leverage": 3.0,
                "last_activity": "2024-01-15T09:00:00Z"
            }
        ]
    }

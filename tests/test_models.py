"""
🐕 Tests for Tracehound Data Models

Tests for Pydantic models that define the public schema.
"""

import pytest
from datetime import datetime
from decimal import Decimal

from tracehound.models.position import NormalizedPosition, PositionSide
from tracehound.models.account import AccountAggregate
from tracehound.models.common import TimeInterval, SortOrder


class TestNormalizedPosition:
    """Tests for NormalizedPosition model."""

    def test_create_valid_position(self):
        """Test creating a valid position."""
        position = NormalizedPosition(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            symbol="ETH",
            side=PositionSide.LONG,
            entry_price=Decimal("2250.50"),
            size=Decimal("10.5"),
            leverage=5.0,
            unrealized_pnl=Decimal("1250.00"),
            timestamp=datetime.now()
        )

        # Account should be normalized to lowercase
        assert position.account == "0x742d35cc6634c0532925a3b844bc9e7595f0beba"
        # Symbol should be normalized to uppercase
        assert position.symbol == "ETH"
        assert position.side == PositionSide.LONG
        assert position.entry_price == Decimal("2250.50")
        assert position.size == Decimal("10.5")
        assert position.leverage == 5.0

    def test_position_with_string_side(self):
        """Test position accepts string side value."""
        position = NormalizedPosition(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            symbol="eth",  # lowercase
            side="LONG",   # string instead of enum
            entry_price="2250.50",  # string
            size="10.5",
            leverage=5.0,
            unrealized_pnl="1250.00",
            timestamp=datetime.now()
        )

        assert position.symbol == "ETH"  # normalized
        assert position.side == PositionSide.LONG

    def test_position_value_calculation(self):
        """Test position_value property."""
        position = NormalizedPosition(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            symbol="ETH",
            side=PositionSide.LONG,
            entry_price=Decimal("2000"),
            size=Decimal("10"),
            leverage=5.0,
            unrealized_pnl=Decimal("500"),
            timestamp=datetime.now()
        )

        assert position.position_value == Decimal("20000")

    def test_roi_percent_calculation(self):
        """Test ROI percentage calculation."""
        position = NormalizedPosition(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            symbol="ETH",
            side=PositionSide.LONG,
            entry_price=Decimal("2000"),
            size=Decimal("10"),
            leverage=5.0,
            unrealized_pnl=Decimal("2000"),  # 10% of 20000
            timestamp=datetime.now()
        )

        assert position.roi_percent == Decimal("10")

    def test_is_profitable(self):
        """Test is_profitable method."""
        profitable = NormalizedPosition(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            symbol="ETH",
            side=PositionSide.LONG,
            entry_price=Decimal("2000"),
            size=Decimal("10"),
            leverage=5.0,
            unrealized_pnl=Decimal("500"),
            timestamp=datetime.now()
        )

        unprofitable = NormalizedPosition(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            symbol="ETH",
            side=PositionSide.LONG,
            entry_price=Decimal("2000"),
            size=Decimal("10"),
            leverage=5.0,
            unrealized_pnl=Decimal("-500"),
            timestamp=datetime.now()
        )

        assert profitable.is_profitable() is True
        assert unprofitable.is_profitable() is False

    def test_is_long_and_short(self):
        """Test is_long and is_short methods."""
        long_pos = NormalizedPosition(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            symbol="ETH",
            side=PositionSide.LONG,
            entry_price=Decimal("2000"),
            size=Decimal("10"),
            leverage=5.0,
            unrealized_pnl=Decimal("0"),
            timestamp=datetime.now()
        )

        short_pos = NormalizedPosition(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            symbol="ETH",
            side=PositionSide.SHORT,
            entry_price=Decimal("2000"),
            size=Decimal("10"),
            leverage=5.0,
            unrealized_pnl=Decimal("0"),
            timestamp=datetime.now()
        )

        assert long_pos.is_long() is True
        assert long_pos.is_short() is False
        assert short_pos.is_long() is False
        assert short_pos.is_short() is True

    def test_invalid_account_address(self):
        """Test validation rejects invalid Ethereum addresses."""
        # Address without 0x prefix but with correct length gets validated
        with pytest.raises(ValueError, match="must start with 0x"):
            NormalizedPosition(
                account="xx742d35Cc6634C0532925a3b844Bc9e7595f0bEba",  # wrong prefix, correct 42 char length
                symbol="ETH",
                side=PositionSide.LONG,
                entry_price=Decimal("2000"),
                size=Decimal("10"),
                leverage=5.0,
                unrealized_pnl=Decimal("0"),
                timestamp=datetime.now()
            )

    def test_invalid_account_length(self):
        """Test validation rejects wrong length addresses."""
        with pytest.raises(ValueError, match="42 characters"):
            NormalizedPosition(
                account="0x742d35Cc",  # too short
                symbol="ETH",
                side=PositionSide.LONG,
                entry_price=Decimal("2000"),
                size=Decimal("10"),
                leverage=5.0,
                unrealized_pnl=Decimal("0"),
                timestamp=datetime.now()
            )

    def test_invalid_leverage_too_low(self):
        """Test validation rejects leverage < 1."""
        with pytest.raises(ValueError):
            NormalizedPosition(
                account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
                symbol="ETH",
                side=PositionSide.LONG,
                entry_price=Decimal("2000"),
                size=Decimal("10"),
                leverage=0.5,  # too low
                unrealized_pnl=Decimal("0"),
                timestamp=datetime.now()
            )

    def test_invalid_leverage_too_high(self):
        """Test validation rejects leverage > 100."""
        with pytest.raises(ValueError):
            NormalizedPosition(
                account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
                symbol="ETH",
                side=PositionSide.LONG,
                entry_price=Decimal("2000"),
                size=Decimal("10"),
                leverage=150.0,  # too high
                unrealized_pnl=Decimal("0"),
                timestamp=datetime.now()
            )

    def test_extra_fields_forbidden(self):
        """Test that extra fields are rejected (schema stability)."""
        with pytest.raises(ValueError):
            NormalizedPosition(
                account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
                symbol="ETH",
                side=PositionSide.LONG,
                entry_price=Decimal("2000"),
                size=Decimal("10"),
                leverage=5.0,
                unrealized_pnl=Decimal("0"),
                timestamp=datetime.now(),
                extra_field="not allowed"  # extra field
            )

    def test_to_dict(self):
        """Test to_dict method converts Decimals to strings."""
        position = NormalizedPosition(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            symbol="ETH",
            side=PositionSide.LONG,
            entry_price=Decimal("2250.50"),
            size=Decimal("10.5"),
            leverage=5.0,
            unrealized_pnl=Decimal("1250.00"),
            timestamp=datetime.now()
        )

        data = position.to_dict()

        assert isinstance(data["entry_price"], str)
        assert isinstance(data["size"], str)
        assert data["entry_price"] == "2250.50"

    def test_optional_liquidation_price(self):
        """Test optional liquidation_price field."""
        # Without liquidation price
        pos1 = NormalizedPosition(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            symbol="ETH",
            side=PositionSide.LONG,
            entry_price=Decimal("2000"),
            size=Decimal("10"),
            leverage=5.0,
            unrealized_pnl=Decimal("0"),
            timestamp=datetime.now()
        )
        assert pos1.liquidation_price is None

        # With liquidation price
        pos2 = NormalizedPosition(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            symbol="ETH",
            side=PositionSide.LONG,
            entry_price=Decimal("2000"),
            size=Decimal("10"),
            leverage=5.0,
            unrealized_pnl=Decimal("0"),
            timestamp=datetime.now(),
            liquidation_price=Decimal("1600")
        )
        assert pos2.liquidation_price == Decimal("1600")


class TestAccountAggregate:
    """Tests for AccountAggregate model."""

    def test_create_valid_aggregate(self):
        """Test creating a valid account aggregate."""
        agg = AccountAggregate(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            total_position_value=Decimal("100000"),
            total_unrealized_pnl=Decimal("5000"),
            position_count=5,
            active_symbols=["eth", "btc", "sol"],  # lowercase input
            avg_leverage=3.5,
            last_activity=datetime.now()
        )

        # Account normalized to lowercase
        assert agg.account == "0x742d35cc6634c0532925a3b844bc9e7595f0beba"
        # Symbols normalized to uppercase
        assert agg.active_symbols == ["ETH", "BTC", "SOL"]

    def test_is_profitable(self):
        """Test is_profitable property."""
        profitable = AccountAggregate(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            total_position_value=Decimal("100000"),
            total_unrealized_pnl=Decimal("5000"),
            position_count=5,
            avg_leverage=3.5,
            last_activity=datetime.now()
        )

        unprofitable = AccountAggregate(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            total_position_value=Decimal("100000"),
            total_unrealized_pnl=Decimal("-5000"),
            position_count=5,
            avg_leverage=3.5,
            last_activity=datetime.now()
        )

        assert profitable.is_profitable is True
        assert unprofitable.is_profitable is False

    def test_risk_level(self):
        """Test risk_level property."""
        low_risk = AccountAggregate(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            total_position_value=Decimal("100000"),
            total_unrealized_pnl=Decimal("0"),
            position_count=1,
            avg_leverage=2.0,  # Low leverage
            last_activity=datetime.now()
        )

        medium_risk = AccountAggregate(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            total_position_value=Decimal("100000"),
            total_unrealized_pnl=Decimal("0"),
            position_count=1,
            avg_leverage=7.0,  # Medium leverage
            last_activity=datetime.now()
        )

        high_risk = AccountAggregate(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            total_position_value=Decimal("100000"),
            total_unrealized_pnl=Decimal("0"),
            position_count=1,
            avg_leverage=15.0,  # High leverage
            last_activity=datetime.now()
        )

        assert low_risk.risk_level == "low"
        assert medium_risk.risk_level == "medium"
        assert high_risk.risk_level == "high"

    def test_exposure_ratio(self):
        """Test get_exposure_ratio method."""
        agg = AccountAggregate(
            account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
            total_position_value=Decimal("75000"),
            total_unrealized_pnl=Decimal("0"),
            position_count=1,
            avg_leverage=5.0,
            last_activity=datetime.now()
        )

        # 75000 / 100000 = 0.75
        ratio = agg.get_exposure_ratio(Decimal("100000"))
        assert ratio == Decimal("0.75")


class TestPositionSide:
    """Tests for PositionSide enum."""

    def test_enum_values(self):
        """Test enum has correct values."""
        assert PositionSide.LONG.value == "LONG"
        assert PositionSide.SHORT.value == "SHORT"

    def test_string_conversion(self):
        """Test string conversion."""
        assert str(PositionSide.LONG) == "PositionSide.LONG"
        assert PositionSide.LONG.value == "LONG"


class TestTimeInterval:
    """Tests for TimeInterval enum."""

    def test_all_intervals(self):
        """Test all time intervals exist."""
        assert TimeInterval.MINUTE_1.value == "1m"
        assert TimeInterval.MINUTE_5.value == "5m"
        assert TimeInterval.MINUTE_15.value == "15m"
        assert TimeInterval.HOUR_1.value == "1h"
        assert TimeInterval.HOUR_4.value == "4h"
        assert TimeInterval.DAY_1.value == "1d"
        assert TimeInterval.WEEK_1.value == "1w"


class TestSortOrder:
    """Tests for SortOrder enum."""

    def test_sort_orders(self):
        """Test sort order values."""
        assert SortOrder.ASC.value == "asc"
        assert SortOrder.DESC.value == "desc"

"""
🐕 Position Aggregator - Core Normalization Logic

This is示例代码 showing the aggregation algorithm.
The actual implementation is private.

⚠️  This is example/reference code only!
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Dict, Optional, Tuple

from tracehound.models.position import NormalizedPosition, PositionSide

logger = logging.getLogger(__name__)


@dataclass
class PositionState:
    """
    Internal state representation for a position.

    This tracks the current state of a position as trades come in.
    Not exposed in the public SDK.
    """
    account: str
    symbol: str
    side: PositionSide
    entry_price: Decimal
    size: Decimal
    leverage: float
    timestamp: datetime
    total_cost: Decimal = field(default_factory=lambda: Decimal("0"))
    trade_count: int = 0

    def to_normalized_position(
        self,
        current_price: Optional[Decimal] = None
    ) -> NormalizedPosition:
        """Convert internal state to public NormalizedPosition model."""
        unrealized_pnl = Decimal("0")
        liquidation_price = None

        if current_price:
            unrealized_pnl = self._calculate_pnl(current_price)
            liquidation_price = self._calculate_liquidation_price()

        return NormalizedPosition(
            account=self.account,
            symbol=self.symbol,
            side=self.side,
            entry_price=self.entry_price,
            size=self.size,
            leverage=self.leverage,
            unrealized_pnl=unrealized_pnl,
            timestamp=self.timestamp,
            liquidation_price=liquidation_price,
        )

    def _calculate_pnl(self, current_price: Decimal) -> Decimal:
        """Calculate unrealized PnL."""
        price_diff = current_price - self.entry_price
        if self.side == PositionSide.SHORT:
            price_diff = -price_diff
        return price_diff * self.size

    def _calculate_liquidation_price(self) -> Optional[Decimal]:
        """
        Estimate liquidation price.

        Formula (simplified):
        - LONG: entry_price * (1 - 1/leverage + maintenance_margin)
        - SHORT: entry_price * (1 + 1/leverage - maintenance_margin)

        Note: Actual formula depends on exchange specifics.
        """
        if self.leverage <= 1:
            return None

        maintenance_margin = Decimal("0.005")  # 0.5% simplified
        leverage_factor = Decimal("1") / Decimal(str(self.leverage))

        if self.side == PositionSide.LONG:
            return self.entry_price * (1 - leverage_factor + maintenance_margin)
        else:
            return self.entry_price * (1 + leverage_factor - maintenance_margin)


class PositionAggregator:
    """
    Aggregates multiple trades into normalized positions.

    🐕 This is the core secret sauce - the algorithm that turns
    raw trade events into actionable position data.

    Features:
    - Calculates true average entry price (volume-weighted)
    - Handles partial closes correctly
    - Tracks unrealized PnL in real-time
    - Detects position flips (long -> short)
    - Maintains position history

    Example:
        >>> aggregator = PositionAggregator()
        >>> position = aggregator.process_trade(
        ...     account="0x742d35Cc...",
        ...     symbol="ETH",
        ...     side="BUY",
        ...     price=Decimal("2250.50"),
        ...     size=Decimal("10.5"),
        ...     leverage=5.0,
        ...     timestamp=datetime.now()
        ... )
        >>> if position:
        ...     print(f"Position updated: {position.side} {position.size} @ {position.entry_price}")
    """

    def __init__(self):
        # In-memory cache of current positions
        # Key: (account, symbol)
        # Value: PositionState
        self._positions: Dict[Tuple[str, str], PositionState] = {}

        # Callback for position updates (for persistence)
        self._on_position_update: Optional[callable] = None

    def set_update_callback(self, callback: callable) -> None:
        """Set callback function called on every position update."""
        self._on_position_update = callback

    def process_trade(
        self,
        account: str,
        symbol: str,
        side: str,  # "BUY" or "SELL"
        price: Decimal,
        size: Decimal,
        leverage: float,
        timestamp: datetime,
        current_price: Optional[Decimal] = None
    ) -> Optional[NormalizedPosition]:
        """
        Process a single trade event and update position.

        This method implements the core aggregation algorithm:
        1. Determine if trade opens, adds to, or closes position
        2. Calculate new average entry price (for additions)
        3. Update position size
        4. Calculate unrealized PnL

        Args:
            account: Whale account address
            symbol: Trading pair symbol
            side: Trade side ("BUY" or "SELL")
            price: Trade execution price
            size: Trade size
            leverage: Position leverage
            timestamp: Trade timestamp
            current_price: Current market price (for PnL calculation)

        Returns:
            Updated NormalizedPosition, or None if position was closed
        """
        key = (account.lower(), symbol.upper())
        side = side.upper()

        current_pos = self._positions.get(key)

        # Case 1: No existing position - opening new
        if current_pos is None:
            result = self._open_position(
                account, symbol, side, price, size, leverage, timestamp
            )

        # Case 2: Adding to existing position (same side)
        elif self._is_same_side(current_pos.side, side):
            result = self._add_to_position(
                current_pos, price, size, leverage, timestamp
            )

        # Case 3: Reducing or closing position (opposite side)
        else:
            result = self._reduce_position(
                current_pos, price, size, timestamp
            )

        # Trigger callback if set
        if self._on_position_update and result is not None:
            self._on_position_update(result)

        # Return normalized position with current PnL
        if result:
            return result.to_normalized_position(current_price or price)
        return None

    def _open_position(
        self,
        account: str,
        symbol: str,
        side: str,
        price: Decimal,
        size: Decimal,
        leverage: float,
        timestamp: datetime
    ) -> PositionState:
        """
        Open a new position.

        Called when there's no existing position for this account/symbol.
        """
        key = (account.lower(), symbol.upper())

        position_side = PositionSide.LONG if side == "BUY" else PositionSide.SHORT

        state = PositionState(
            account=account.lower(),
            symbol=symbol.upper(),
            side=position_side,
            entry_price=price,
            size=size,
            leverage=leverage,
            timestamp=timestamp,
            total_cost=price * size,
            trade_count=1,
        )

        self._positions[key] = state
        logger.info(
            f"🐕 Position opened: {account[:10]}... {position_side.value} "
            f"{size} {symbol} @ ${price}"
        )

        return state

    def _add_to_position(
        self,
        current: PositionState,
        price: Decimal,
        size: Decimal,
        leverage: float,
        timestamp: datetime
    ) -> PositionState:
        """
        Add to existing position - recalculate average entry price.

        Formula:
        new_avg = (old_avg * old_size + new_price * new_size) / (old_size + new_size)

        This is volume-weighted average price (VWAP) calculation.
        """
        key = (current.account, current.symbol)

        # Calculate new average entry price
        old_total = current.entry_price * current.size
        new_total = price * size
        new_size = current.size + size

        new_entry_price = (old_total + new_total) / new_size

        # Update state
        current.entry_price = new_entry_price
        current.size = new_size
        current.total_cost = new_entry_price * new_size
        current.trade_count += 1
        current.timestamp = timestamp

        # Update leverage if changed
        if leverage != current.leverage:
            current.leverage = leverage

        logger.debug(
            f"🐕 Position increased: {current.account[:10]}... "
            f"now {current.size} @ ${current.entry_price:.2f}"
        )

        return current

    def _reduce_position(
        self,
        current: PositionState,
        price: Decimal,
        size: Decimal,
        timestamp: datetime
    ) -> Optional[PositionState]:
        """
        Reduce or close position.

        If reduction size > current size, position flips to opposite side.

        Args:
            current: Current position state
            price: Trade price
            size: Trade size (reduction amount)
            timestamp: Trade timestamp

        Returns:
            Updated PositionState, or None if position fully closed
        """
        key = (current.account, current.symbol)

        if size >= current.size:
            # Position fully closed (or flipped)
            remaining_size = size - current.size

            if remaining_size > Decimal("0"):
                # Position flip - close current and open opposite
                logger.info(
                    f"🐕 Position flipped: {current.account[:10]}... "
                    f"{current.side.value} → {'SHORT' if current.side == PositionSide.LONG else 'LONG'}"
                )

                # Determine new side
                new_side = "SELL" if current.side == PositionSide.LONG else "BUY"
                del self._positions[key]

                return self._open_position(
                    current.account,
                    current.symbol,
                    new_side,
                    price,
                    remaining_size,
                    current.leverage,
                    timestamp
                )
            else:
                # Position fully closed
                logger.info(
                    f"🐕 Position closed: {current.account[:10]}... "
                    f"{current.symbol}"
                )
                del self._positions[key]
                return None
        else:
            # Partial close - reduce size, keep entry price
            current.size -= size
            current.trade_count += 1
            current.timestamp = timestamp

            logger.debug(
                f"🐕 Position reduced: {current.account[:10]}... "
                f"now {current.size} @ ${current.entry_price:.2f}"
            )

            return current

    @staticmethod
    def _is_same_side(pos_side: PositionSide, trade_side: str) -> bool:
        """Check if trade is on same side as position."""
        if pos_side == PositionSide.LONG:
            return trade_side == "BUY"
        else:
            return trade_side == "SELL"

    def get_position(
        self,
        account: str,
        symbol: str,
        current_price: Optional[Decimal] = None
    ) -> Optional[NormalizedPosition]:
        """Get current position for account/symbol."""
        key = (account.lower(), symbol.upper())
        state = self._positions.get(key)

        if state:
            return state.to_normalized_position(current_price)
        return None

    def get_all_positions(
        self,
        current_prices: Optional[Dict[str, Decimal]] = None
    ) -> list[NormalizedPosition]:
        """Get all current positions."""
        positions = []
        for key, state in self._positions.items():
            current_price = None
            if current_prices:
                current_price = current_prices.get(state.symbol)
            positions.append(state.to_normalized_position(current_price))
        return positions

    def clear(self) -> None:
        """Clear all positions (for testing)."""
        self._positions.clear()


def calculate_unrealized_pnl(
    entry_price: Decimal,
    current_price: Decimal,
    size: Decimal,
    side: PositionSide
) -> Decimal:
    """
    Calculate unrealized PnL.

    Formula:
    - For LONG: (current_price - entry_price) * size
    - For SHORT: (entry_price - current_price) * size

    Args:
        entry_price: Position entry price
        current_price: Current market price
        size: Position size
        side: Position side (LONG/SHORT)

    Returns:
        Unrealized profit/loss in USD
    """
    price_diff = current_price - entry_price

    if side == PositionSide.SHORT:
        price_diff = -price_diff

    return price_diff * size

#!/usr/bin/env python3
"""
🐕 Tracehound SDK - Real-Time Position Tracking

This example shows how to build a real-time whale tracking system
using the Tracehound SDK.

Note: Real-time streaming (stream_positions) will be available in v0.2.0.
This example demonstrates polling-based tracking as an interim solution.

Prerequisites:
    pip install tracehound

Run:
    python real_time_tracking.py
"""

import time
import signal
import sys
from datetime import datetime
from typing import Dict, Optional
from decimal import Decimal

from tracehound import TracehoundClient
from tracehound.models.position import NormalizedPosition, PositionSide


class WhaleTracker:
    """
    Real-time whale position tracker.

    🐕 Continuously monitors whale positions and alerts on significant changes.

    Features:
    - Track multiple symbols
    - Detect new positions
    - Detect position changes (size, leverage)
    - Detect position closures
    - Alert on significant moves

    Example:
        >>> tracker = WhaleTracker(api_key="your_api_key")
        >>> tracker.add_symbol("ETH")
        >>> tracker.add_symbol("BTC")
        >>> tracker.run()
    """

    def __init__(
        self,
        api_key: str,
        poll_interval: float = 5.0,
        min_size_alert: float = 100.0,
        min_value_alert: float = 100000.0
    ):
        """
        Initialize whale tracker.

        Args:
            api_key: Tracehound API key
            poll_interval: Seconds between position polls
            min_size_alert: Minimum size to trigger alert
            min_value_alert: Minimum USD value to trigger alert
        """
        self.client = TracehoundClient(api_key=api_key)
        self.poll_interval = poll_interval
        self.min_size_alert = min_size_alert
        self.min_value_alert = min_value_alert

        self.symbols: list[str] = []
        self.running = False

        # Track previous state for change detection
        # Key: (account, symbol) -> NormalizedPosition
        self._previous_state: Dict[tuple, NormalizedPosition] = {}

        # Statistics
        self.stats = {
            "polls": 0,
            "new_positions": 0,
            "closed_positions": 0,
            "size_changes": 0,
        }

    def add_symbol(self, symbol: str) -> None:
        """Add a symbol to track."""
        symbol = symbol.upper()
        if symbol not in self.symbols:
            self.symbols.append(symbol)
            print(f"🐕 Now tracking: {symbol}")

    def remove_symbol(self, symbol: str) -> None:
        """Remove a symbol from tracking."""
        symbol = symbol.upper()
        if symbol in self.symbols:
            self.symbols.remove(symbol)
            print(f"🐕 Stopped tracking: {symbol}")

    def run(self) -> None:
        """
        Start the tracking loop.

        This blocks until stop() is called or Ctrl+C is pressed.
        """
        self.running = True

        print("\n" + "=" * 60)
        print("🐕 Whale Tracker Started")
        print(f"   Tracking: {', '.join(self.symbols)}")
        print(f"   Poll interval: {self.poll_interval}s")
        print(f"   Min size alert: {self.min_size_alert}")
        print("=" * 60)
        print("\nPress Ctrl+C to stop\n")

        try:
            while self.running:
                self._poll_positions()
                time.sleep(self.poll_interval)
        except KeyboardInterrupt:
            print("\n\n🛑 Stopping tracker...")
        finally:
            self.stop()

    def stop(self) -> None:
        """Stop the tracking loop."""
        self.running = False
        self.client.close()
        self._print_stats()

    def _poll_positions(self) -> None:
        """Poll positions for all tracked symbols."""
        self.stats["polls"] += 1

        current_state: Dict[tuple, NormalizedPosition] = {}

        for symbol in self.symbols:
            try:
                positions = self.client.get_positions(
                    symbol=symbol,
                    min_size=self.min_size_alert,
                    limit=200
                )

                for pos in positions:
                    key = (pos.account, pos.symbol)
                    current_state[key] = pos

                    # Check for changes
                    self._check_position_change(key, pos)

            except Exception as e:
                print(f"⚠️  Error polling {symbol}: {e}")

        # Check for closed positions
        self._check_closed_positions(current_state)

        # Update state
        self._previous_state = current_state

    def _check_position_change(
        self,
        key: tuple,
        current: NormalizedPosition
    ) -> None:
        """Check if position changed significantly."""
        previous = self._previous_state.get(key)

        if previous is None:
            # New position!
            self._on_new_position(current)
            return

        # Check for size change (> 10%)
        size_change = (float(current.size) - float(previous.size)) / float(previous.size)
        if abs(size_change) > 0.10:
            self._on_size_change(previous, current, size_change)

        # Check for leverage change
        if current.leverage != previous.leverage:
            self._on_leverage_change(previous, current)

    def _check_closed_positions(
        self,
        current_state: Dict[tuple, NormalizedPosition]
    ) -> None:
        """Check for positions that were closed."""
        for key, previous in self._previous_state.items():
            if key not in current_state:
                # Position closed!
                self._on_position_closed(previous)

    def _on_new_position(self, position: NormalizedPosition) -> None:
        """Handle new position detected."""
        self.stats["new_positions"] += 1

        value = float(position.size * position.entry_price)
        if value < self.min_value_alert:
            return

        emoji = "🟢" if position.is_long() else "🔴"
        timestamp = datetime.now().strftime("%H:%M:%S")

        print(f"\n[{timestamp}] {emoji} NEW POSITION OPENED")
        print(f"   Whale: {position.account[:10]}...")
        print(f"   {position.side.value if isinstance(position.side, PositionSide) else position.side} {position.size} {position.symbol} @ ${position.entry_price}")
        print(f"   Value: ${value:,.2f} | Leverage: {position.leverage}x")

    def _on_position_closed(self, position: NormalizedPosition) -> None:
        """Handle position closure detected."""
        self.stats["closed_positions"] += 1

        timestamp = datetime.now().strftime("%H:%M:%S")

        print(f"\n[{timestamp}] ⚫ POSITION CLOSED")
        print(f"   Whale: {position.account[:10]}...")
        print(f"   Was: {position.side.value if isinstance(position.side, PositionSide) else position.side} {position.size} {position.symbol}")

    def _on_size_change(
        self,
        previous: NormalizedPosition,
        current: NormalizedPosition,
        change_percent: float
    ) -> None:
        """Handle significant size change."""
        self.stats["size_changes"] += 1

        timestamp = datetime.now().strftime("%H:%M:%S")
        direction = "⬆️ INCREASED" if change_percent > 0 else "⬇️ DECREASED"

        print(f"\n[{timestamp}] {direction} POSITION")
        print(f"   Whale: {current.account[:10]}...")
        print(f"   {current.symbol}: {previous.size} → {current.size} ({change_percent:+.1%})")

    def _on_leverage_change(
        self,
        previous: NormalizedPosition,
        current: NormalizedPosition
    ) -> None:
        """Handle leverage change."""
        timestamp = datetime.now().strftime("%H:%M:%S")

        print(f"\n[{timestamp}] ⚡ LEVERAGE CHANGED")
        print(f"   Whale: {current.account[:10]}...")
        print(f"   {current.symbol}: {previous.leverage}x → {current.leverage}x")

    def _print_stats(self) -> None:
        """Print session statistics."""
        print("\n" + "=" * 60)
        print("📊 Session Statistics")
        print("-" * 60)
        print(f"   Total polls: {self.stats['polls']}")
        print(f"   New positions detected: {self.stats['new_positions']}")
        print(f"   Positions closed: {self.stats['closed_positions']}")
        print(f"   Size changes detected: {self.stats['size_changes']}")
        print("=" * 60)


def main():
    """Run the whale tracker."""

    print("🐕 Tracehound Real-Time Whale Tracker\n")

    # Initialize tracker
    tracker = WhaleTracker(
        api_key="your_api_key_here",
        poll_interval=5.0,          # Poll every 5 seconds
        min_size_alert=50.0,        # Alert on positions > 50 units
        min_value_alert=50000.0     # Alert on positions > $50k
    )

    # Add symbols to track
    tracker.add_symbol("ETH")
    tracker.add_symbol("BTC")
    tracker.add_symbol("SOL")

    # Handle Ctrl+C gracefully
    def signal_handler(sig, frame):
        tracker.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)

    # Start tracking
    tracker.run()


def demo_streaming_preview():
    """
    Preview of streaming API (coming in v0.2.0).

    This shows how the API will work when streaming is available.
    """

    print("🐕 Streaming API Preview (v0.2.0)\n")
    print("Note: This is a preview - streaming not yet available\n")

    code = '''
    # Coming in v0.2.0:
    from tracehound import TracehoundClient

    client = TracehoundClient(api_key="your_api_key")

    # Stream all ETH position updates
    for position in client.stream_positions(symbol="ETH"):
        print(f"🐕 Update: {position.account[:10]}...")
        print(f"   {position.side} {position.size} @ ${position.entry_price}")

        # React to changes in real-time
        if position.leverage > 20:
            print("   ⚠️  High leverage detected!")
    '''

    print(code)
    print("\nStay tuned for v0.2.0! 🚀")


if __name__ == "__main__":
    main()

    # Uncomment to see streaming preview:
    # demo_streaming_preview()

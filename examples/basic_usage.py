#!/usr/bin/env python3
"""
🐕 Tracehound SDK - Basic Usage Example

This example shows how to use the Tracehound SDK to query
normalized whale position data from Hyperliquid.

Prerequisites:
    pip install tracehound

Setup:
    export TRACEHOUND_API_KEY=your_api_key_here

Run:
    python basic_usage.py
"""

from tracehound import TracehoundClient
from tracehound.models.position import PositionSide


def main():
    """Basic usage examples of the Tracehound SDK."""

    print("🐕 Tracehound SDK - Sniffing out smart money...\n")
    print("=" * 60)

    # Initialize client with API key
    # API key can also be set via TRACEHOUND_API_KEY environment variable
    client = TracehoundClient(api_key="your_api_key_here")

    # =========================================================================
    # Example 1: Get positions for a specific whale
    # =========================================================================
    print("\n📍 Example 1: Get whale positions")
    print("-" * 50)

    whale_address = "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA"

    try:
        positions = client.get_positions(account=whale_address)

        if positions:
            print(f"Found {len(positions)} position(s) for whale {whale_address[:10]}...\n")

            for pos in positions:
                emoji = "📈" if pos.is_long() else "📉"
                profit_emoji = "💰" if pos.is_profitable() else "📉"

                print(f"{emoji} {pos.symbol} {pos.side.value}")
                print(f"   Size: {pos.size} @ ${pos.entry_price}")
                print(f"   Leverage: {pos.leverage}x")
                print(f"   {profit_emoji} Unrealized PnL: ${pos.unrealized_pnl:+,.2f}")
                print(f"   ROI: {pos.roi_percent:+.2f}%")
                if pos.liquidation_price:
                    print(f"   ⚠️  Liquidation: ${pos.liquidation_price}")
                print()
        else:
            print(f"No open positions found for {whale_address[:10]}...")

    except Exception as e:
        print(f"Error fetching positions: {e}")

    # =========================================================================
    # Example 2: Get top ETH whales
    # =========================================================================
    print("\n📍 Example 2: Top ETH whales")
    print("-" * 50)

    try:
        top_whales = client.get_top_whales(symbol="ETH", limit=5)

        print(f"Top 5 ETH whales by position value:\n")

        for i, whale in enumerate(top_whales, 1):
            risk = whale.risk_level.upper()
            risk_emoji = {"LOW": "🟢", "MEDIUM": "🟡", "HIGH": "🔴"}[risk]

            print(f"{i}. {whale.account[:10]}...")
            print(f"   Total Position Value: ${whale.total_position_value:,.2f}")
            print(f"   Unrealized PnL: ${whale.total_unrealized_pnl:+,.2f}")
            print(f"   Positions: {whale.position_count}")
            print(f"   Avg Leverage: {whale.avg_leverage:.1f}x {risk_emoji}")
            print(f"   Active in: {', '.join(whale.active_symbols)}")
            print()

    except Exception as e:
        print(f"Error fetching top whales: {e}")

    # =========================================================================
    # Example 3: Get account aggregate statistics
    # =========================================================================
    print("\n📍 Example 3: Account aggregate statistics")
    print("-" * 50)

    try:
        agg = client.get_account_aggregate(whale_address)

        print(f"Account: {agg.account[:10]}...")
        print(f"Total Position Value: ${agg.total_position_value:,.2f}")
        print(f"Total Unrealized PnL: ${agg.total_unrealized_pnl:+,.2f}")
        print(f"Number of Positions: {agg.position_count}")
        print(f"Active Symbols: {', '.join(agg.active_symbols)}")
        print(f"Average Leverage: {agg.avg_leverage:.1f}x")
        print(f"Risk Level: {agg.risk_level.upper()}")
        print(f"Last Activity: {agg.last_activity}")

    except Exception as e:
        print(f"Error fetching account aggregate: {e}")

    # =========================================================================
    # Example 4: Filter positions with multiple criteria
    # =========================================================================
    print("\n📍 Example 4: Filter large leveraged positions")
    print("-" * 50)

    try:
        # Find large ETH long positions with high leverage
        positions = client.get_positions(
            symbol="ETH",
            side=PositionSide.LONG,
            min_size=10.0,
            min_leverage=5.0,
            limit=10
        )

        print(f"Found {len(positions)} large leveraged ETH longs:\n")

        for pos in positions:
            value = float(pos.size * pos.entry_price)
            print(f"🐋 {pos.account[:10]}... - {pos.size} ETH @ ${pos.entry_price}")
            print(f"   Value: ${value:,.2f} | Leverage: {pos.leverage}x")
            print()

    except Exception as e:
        print(f"Error fetching filtered positions: {e}")

    # =========================================================================
    # Cleanup
    # =========================================================================
    client.close()

    print("\n" + "=" * 60)
    print("🐕 Done sniffing! Visit https://tracehound.io for more.")


def demo_context_manager():
    """Example using context manager (recommended)."""

    print("\n📍 Using context manager pattern:")
    print("-" * 50)

    # Using context manager automatically closes the client
    with TracehoundClient(api_key="your_api_key") as client:
        positions = client.get_positions(symbol="BTC", limit=5)
        print(f"Found {len(positions)} BTC positions")

    # Client is automatically closed here


def demo_error_handling():
    """Example with proper error handling."""

    from tracehound.exceptions import (
        AuthenticationError,
        RateLimitError,
        NotFoundError,
        TracehoundAPIError
    )
    import time

    print("\n📍 Error handling example:")
    print("-" * 50)

    client = TracehoundClient(api_key="your_api_key")

    try:
        positions = client.get_positions(symbol="ETH")

    except AuthenticationError:
        print("❌ Invalid API key. Please check your credentials.")

    except RateLimitError as e:
        print(f"⏳ Rate limited. Retry after {e.retry_after or 60}s")
        time.sleep(e.retry_after or 60)
        # Retry request...

    except NotFoundError:
        print("🔍 Resource not found.")

    except TracehoundAPIError as e:
        print(f"🚨 API error: {e}")

    finally:
        client.close()


if __name__ == "__main__":
    main()

    # Uncomment to see other examples:
    # demo_context_manager()
    # demo_error_handling()

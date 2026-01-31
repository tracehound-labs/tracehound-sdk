#!/usr/bin/env python3
"""
🐕 Tracehound SDK - Advanced Position Querying

This example demonstrates advanced position querying patterns
for building trading algorithms and analytics dashboards.

Prerequisites:
    pip install tracehound

Run:
    python position_query.py
"""

from decimal import Decimal
from datetime import datetime, timedelta
from typing import List

from tracehound import TracehoundClient
from tracehound.models.position import NormalizedPosition, PositionSide
from tracehound.models.account import AccountAggregate


def find_large_positions(
    client: TracehoundClient,
    symbol: str,
    min_size: float,
    min_value_usd: float = 100000
) -> List[NormalizedPosition]:
    """
    Find large positions meeting size and value thresholds.

    Args:
        client: Tracehound client
        symbol: Trading symbol (e.g., "ETH")
        min_size: Minimum position size
        min_value_usd: Minimum position value in USD

    Returns:
        List of qualifying positions
    """
    positions = client.get_positions(
        symbol=symbol,
        min_size=min_size,
        limit=100
    )

    # Filter by value
    return [
        pos for pos in positions
        if float(pos.size * pos.entry_price) >= min_value_usd
    ]


def analyze_whale_sentiment(
    client: TracehoundClient,
    symbol: str
) -> dict:
    """
    Analyze overall whale sentiment for a symbol.

    Returns aggregate long/short statistics.
    """
    # Get all positions for symbol
    long_positions = client.get_positions(
        symbol=symbol,
        side=PositionSide.LONG,
        limit=500
    )

    short_positions = client.get_positions(
        symbol=symbol,
        side=PositionSide.SHORT,
        limit=500
    )

    # Calculate totals
    long_size = sum(float(p.size) for p in long_positions)
    short_size = sum(float(p.size) for p in short_positions)
    total_size = long_size + short_size

    long_value = sum(float(p.size * p.entry_price) for p in long_positions)
    short_value = sum(float(p.size * p.entry_price) for p in short_positions)

    long_pnl = sum(float(p.unrealized_pnl) for p in long_positions)
    short_pnl = sum(float(p.unrealized_pnl) for p in short_positions)

    return {
        "symbol": symbol,
        "long_count": len(long_positions),
        "short_count": len(short_positions),
        "long_size": long_size,
        "short_size": short_size,
        "long_short_ratio": long_size / short_size if short_size > 0 else float('inf'),
        "long_value_usd": long_value,
        "short_value_usd": short_value,
        "net_exposure": long_value - short_value,
        "long_pnl": long_pnl,
        "short_pnl": short_pnl,
        "sentiment": "BULLISH" if long_size > short_size else "BEARISH"
    }


def find_high_conviction_whales(
    client: TracehoundClient,
    symbol: str,
    min_leverage: float = 10.0,
    min_size: float = 50.0
) -> List[NormalizedPosition]:
    """
    Find whales with high conviction (high leverage + large size).

    These are whales who are very confident in their position.
    """
    positions = client.get_positions(
        symbol=symbol,
        min_size=min_size,
        min_leverage=min_leverage,
        limit=50
    )

    # Sort by conviction score (leverage * size)
    return sorted(
        positions,
        key=lambda p: p.leverage * float(p.size),
        reverse=True
    )


def track_whale_portfolio(
    client: TracehoundClient,
    account: str
) -> dict:
    """
    Get complete portfolio analysis for a whale.
    """
    # Get aggregate statistics
    agg = client.get_account_aggregate(account)

    # Get all positions
    positions = client.get_positions(account=account, limit=100)

    # Analyze by side
    longs = [p for p in positions if p.is_long()]
    shorts = [p for p in positions if p.is_short()]

    # Calculate metrics
    portfolio = {
        "account": account,
        "summary": {
            "total_positions": agg.position_count,
            "total_value": float(agg.total_position_value),
            "total_pnl": float(agg.total_unrealized_pnl),
            "avg_leverage": agg.avg_leverage,
            "risk_level": agg.risk_level,
        },
        "breakdown": {
            "long_positions": len(longs),
            "short_positions": len(shorts),
            "long_value": sum(float(p.size * p.entry_price) for p in longs),
            "short_value": sum(float(p.size * p.entry_price) for p in shorts),
        },
        "active_symbols": agg.active_symbols,
        "positions": [
            {
                "symbol": p.symbol,
                "side": p.side.value if isinstance(p.side, PositionSide) else p.side,
                "size": float(p.size),
                "entry_price": float(p.entry_price),
                "value": float(p.size * p.entry_price),
                "pnl": float(p.unrealized_pnl),
                "roi": float(p.roi_percent),
                "leverage": p.leverage,
            }
            for p in positions
        ]
    }

    return portfolio


def find_positions_near_liquidation(
    client: TracehoundClient,
    symbol: str,
    current_price: float,
    threshold_percent: float = 10.0
) -> List[NormalizedPosition]:
    """
    Find positions close to liquidation.

    Args:
        symbol: Trading symbol
        current_price: Current market price
        threshold_percent: Distance to liquidation threshold (%)

    Returns:
        Positions within threshold of liquidation
    """
    positions = client.get_positions(symbol=symbol, limit=500)

    at_risk = []
    for pos in positions:
        if not pos.liquidation_price:
            continue

        liq_price = float(pos.liquidation_price)

        # Calculate distance to liquidation
        if pos.is_long():
            distance = (current_price - liq_price) / current_price * 100
        else:
            distance = (liq_price - current_price) / current_price * 100

        if distance <= threshold_percent:
            at_risk.append((pos, distance))

    # Sort by closest to liquidation
    at_risk.sort(key=lambda x: x[1])

    return [pos for pos, _ in at_risk]


def main():
    """Run advanced position query examples."""

    print("🐕 Tracehound SDK - Advanced Position Queries\n")
    print("=" * 60)

    client = TracehoundClient(api_key="your_api_key_here")

    try:
        # =====================================================================
        # Example 1: Whale Sentiment Analysis
        # =====================================================================
        print("\n📊 ETH Whale Sentiment Analysis")
        print("-" * 50)

        sentiment = analyze_whale_sentiment(client, "ETH")

        emoji = "🐂" if sentiment["sentiment"] == "BULLISH" else "🐻"
        print(f"{emoji} Sentiment: {sentiment['sentiment']}")
        print(f"   Long positions: {sentiment['long_count']}")
        print(f"   Short positions: {sentiment['short_count']}")
        print(f"   Long/Short ratio: {sentiment['long_short_ratio']:.2f}")
        print(f"   Net exposure: ${sentiment['net_exposure']:,.2f}")
        print(f"   Long PnL: ${sentiment['long_pnl']:+,.2f}")
        print(f"   Short PnL: ${sentiment['short_pnl']:+,.2f}")

        # =====================================================================
        # Example 2: High Conviction Whales
        # =====================================================================
        print("\n🎯 High Conviction ETH Whales (10x+ leverage, 50+ size)")
        print("-" * 50)

        high_conviction = find_high_conviction_whales(
            client, "ETH", min_leverage=10.0, min_size=50.0
        )

        for i, pos in enumerate(high_conviction[:5], 1):
            conviction = pos.leverage * float(pos.size)
            print(f"{i}. {pos.account[:10]}...")
            print(f"   {pos.side.value if isinstance(pos.side, PositionSide) else pos.side} {pos.size} ETH @ ${pos.entry_price}")
            print(f"   Leverage: {pos.leverage}x | Conviction score: {conviction:.0f}")
            print()

        # =====================================================================
        # Example 3: Whale Portfolio Tracker
        # =====================================================================
        print("\n💼 Whale Portfolio Analysis")
        print("-" * 50)

        whale = "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA"
        portfolio = track_whale_portfolio(client, whale)

        print(f"Account: {portfolio['account'][:10]}...")
        print(f"Total Value: ${portfolio['summary']['total_value']:,.2f}")
        print(f"Total PnL: ${portfolio['summary']['total_pnl']:+,.2f}")
        print(f"Risk Level: {portfolio['summary']['risk_level'].upper()}")
        print(f"\nPositions:")

        for pos in portfolio['positions'][:5]:
            emoji = "📈" if pos['side'] == 'LONG' else "📉"
            print(f"  {emoji} {pos['symbol']}: {pos['size']:.2f} @ ${pos['entry_price']:.2f}")
            print(f"     Value: ${pos['value']:,.2f} | PnL: ${pos['pnl']:+,.2f} ({pos['roi']:+.2f}%)")

        # =====================================================================
        # Example 4: Liquidation Risk Monitor
        # =====================================================================
        print("\n⚠️  Positions Near Liquidation (within 10%)")
        print("-" * 50)

        current_eth_price = 2500.0  # Replace with actual price
        at_risk = find_positions_near_liquidation(
            client, "ETH", current_eth_price, threshold_percent=10.0
        )

        if at_risk:
            for pos in at_risk[:5]:
                liq_distance = abs(
                    float(pos.liquidation_price) - current_eth_price
                ) / current_eth_price * 100
                print(f"🚨 {pos.account[:10]}... - {pos.side.value if isinstance(pos.side, PositionSide) else pos.side} {pos.size} ETH")
                print(f"   Liquidation: ${pos.liquidation_price} ({liq_distance:.1f}% away)")
        else:
            print("✅ No positions near liquidation")

    finally:
        client.close()

    print("\n" + "=" * 60)
    print("🐕 Analysis complete!")


if __name__ == "__main__":
    main()

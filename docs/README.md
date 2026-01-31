# 🐕 Tracehound SDK Documentation

Welcome to the Tracehound SDK documentation. This guide will help you get started with tracking whale positions on Hyperliquid.

## Table of Contents

1. [Getting Started](#getting-started)
2. [Installation](#installation)
3. [Quick Start](#quick-start)
4. [Core Concepts](#core-concepts)
5. [API Reference](API.md)
6. [Schema Reference](SCHEMA.md)
7. [Examples](#examples)
8. [Error Handling](#error-handling)
9. [Best Practices](#best-practices)

## Getting Started

### What is Tracehound?

Tracehound is a whale tracking platform for Hyperliquid DEX. It aggregates raw trading data into normalized position information, allowing you to:

- Track real-time whale positions
- Analyze trading patterns
- Build trading algorithms based on smart money movements
- Monitor market sentiment

### Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌─────────────────┐
│   Hyperliquid   │────▶│  tracehound-     │────▶│  tracehound-    │
│      DEX        │     │    indexer       │     │      sdk        │
│                 │     │   (Layer 1)      │     │   (Layer 2)     │
└─────────────────┘     └──────────────────┘     └─────────────────┘
                              │                         │
                              ▼                         ▼
                        Raw Events              Normalized Positions
                        (Kafka)                 (TimescaleDB + Redis)
```

## Installation

```bash
pip install tracehound
```

For development with optional dependencies:

```bash
pip install tracehound[service]
```

## Quick Start

```python
from tracehound import TracehoundClient

# Initialize client
client = TracehoundClient(api_key="your_api_key")

# Get positions for a whale
positions = client.get_positions(account="0x742d35Cc...")

for pos in positions:
    print(f"{pos.symbol}: {pos.side.value} {pos.size} @ ${pos.entry_price}")
    print(f"  PnL: ${pos.unrealized_pnl:+,.2f}")

# Close when done
client.close()
```

Using as context manager (recommended):

```python
with TracehoundClient(api_key="your_api_key") as client:
    positions = client.get_positions(symbol="ETH")
    # Client automatically closes when exiting the block
```

## Core Concepts

### Positions

A **position** represents a whale's current exposure in a trading pair:

- **account**: The whale's Ethereum address
- **symbol**: Trading pair (e.g., "ETH", "BTC")
- **side**: LONG (bullish) or SHORT (bearish)
- **entry_price**: Average entry price (volume-weighted)
- **size**: Position size in base currency
- **leverage**: Leverage multiplier (1-100x)
- **unrealized_pnl**: Current profit/loss

### Account Aggregates

An **account aggregate** provides a high-level view of a whale's activity:

- Total position value across all positions
- Total unrealized PnL
- Number of open positions
- Average leverage
- Active trading pairs

## Examples

See the [examples/](../examples/) directory for complete code examples:

- `basic_usage.py` - Getting started
- `position_query.py` - Advanced filtering and analysis
- `real_time_tracking.py` - Building a whale tracker

## Error Handling

```python
from tracehound.exceptions import (
    AuthenticationError,
    RateLimitError,
    NotFoundError,
    ValidationError
)

try:
    positions = client.get_positions()
except AuthenticationError:
    print("Invalid API key")
except RateLimitError as e:
    print(f"Rate limited. Retry after {e.retry_after}s")
except NotFoundError:
    print("Resource not found")
except ValidationError as e:
    print(f"Invalid parameter: {e.field}")
```

## Best Practices

### 1. Use Context Managers

```python
# ✅ Good
with TracehoundClient(api_key="...") as client:
    positions = client.get_positions()

# ❌ Bad - may leak connections
client = TracehoundClient(api_key="...")
positions = client.get_positions()
# forgot to call client.close()
```

### 2. Handle Rate Limits

```python
import time

def get_positions_with_retry(client, **kwargs):
    for attempt in range(3):
        try:
            return client.get_positions(**kwargs)
        except RateLimitError as e:
            if attempt < 2:
                time.sleep(e.retry_after or 60)
            else:
                raise
```

### 3. Use Filters

```python
# ✅ Good - filtered query
positions = client.get_positions(
    symbol="ETH",
    min_size=10.0,
    limit=50
)

# ❌ Bad - fetches all positions
all_positions = client.get_positions(limit=1000)
eth_positions = [p for p in all_positions if p.symbol == "ETH"]
```

### 4. Environment Variables

```bash
# Set API key in environment
export TRACEHOUND_API_KEY=your_api_key
```

```python
# Client picks up from environment
client = TracehoundClient()  # No need to pass api_key
```

## Support

- 📖 [Full API Documentation](https://docs.tracehound.io)
- 💬 [Discord Community](https://discord.gg/tracehound)
- 🐛 [GitHub Issues](https://github.com/tracehound-labs/tracehound-sdk/issues)
- 📧 Email: hello@tracehound.io

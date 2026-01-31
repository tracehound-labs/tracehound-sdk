```
     /\_/\
    ( o.o )  ~~~ 💨📊
     > ^ <
    /|   |\
   (_|   |_)
```

# Tracehound SDK

🐕 **Sniff Out Smart Money** | Python SDK for tracking whale behavior on Hyperliquid

[![PyPI](https://img.shields.io/pypi/v/tracehound.svg)](https://pypi.org/project/tracehound/)
[![Python](https://img.shields.io/pypi/pyversions/tracehound.svg)](https://pypi.org/project/tracehound/)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)
[![CI](https://github.com/tracehound-labs/tracehound-sdk/actions/workflows/ci.yml/badge.svg)](https://github.com/tracehound-labs/tracehound-sdk/actions/workflows/ci.yml)
[![Documentation](https://img.shields.io/badge/docs-tracehound.io-green.svg)](https://docs.tracehound.io)

## Overview

Tracehound SDK provides **normalized whale position data** from Hyperliquid DEX. Track smart money moves with a simple, type-safe Python API.

**What we track** 🐕:
- 📈 Real-time whale positions (long/short)
- 💰 Position size and leverage
- 📊 Unrealized PnL
- 🎯 Entry prices and liquidation levels
- 👥 Account aggregates

## Installation

```bash
pip install tracehound
```

## Quick Start

```python
from tracehound import TracehoundClient
from tracehound.models import PositionSide

# Initialize client
client = TracehoundClient(api_key="your_api_key")

# Get current positions for a whale
positions = client.get_positions(account="0x742d35Cc...")

for pos in positions:
    print(f"🐕 {pos.symbol}: {pos.side.value} {pos.size} @ ${pos.entry_price}")
    print(f"   PnL: ${pos.unrealized_pnl:+,.2f} ({pos.roi_percent:+.2f}%)")

# Get top ETH whales by position value
top_whales = client.get_top_whales(symbol="ETH", limit=10)

for whale in top_whales:
    print(f"🐋 {whale.account[:10]}... - ${whale.total_position_value:,.0f}")

# Close client when done
client.close()
```

Or use as a context manager:

```python
with TracehoundClient(api_key="your_api_key") as client:
    positions = client.get_positions(symbol="ETH", side=PositionSide.LONG)
```

## Features

✅ **Type-safe** - Full Pydantic validation with comprehensive type hints
✅ **Well-documented** - Detailed docstrings and API documentation
✅ **Production-ready** - Used by trading algorithms in production
✅ **Stable schema** - Public models maintain backward compatibility
✅ **Error handling** - Clear, actionable exception messages

## Core Concepts

### Positions

A **position** represents a whale's exposure in a trading pair:

```python
position = client.get_position(account="0x...", symbol="ETH")

print(f"Entry: ${position.entry_price}")
print(f"Size: {position.size} ETH")
print(f"Leverage: {position.leverage}x")
print(f"PnL: ${position.unrealized_pnl}")
print(f"Profitable: {position.is_profitable()}")
```

### Account Aggregates

Get a whale's complete trading overview:

```python
agg = client.get_account_aggregate("0x742d35Cc...")

print(f"Total Value: ${agg.total_position_value:,.2f}")
print(f"Total PnL: ${agg.total_unrealized_pnl:+,.2f}")
print(f"Positions: {agg.position_count}")
print(f"Active in: {', '.join(agg.active_symbols)}")
print(f"Risk Level: {agg.risk_level}")
```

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
    print("❌ Invalid API key")
except RateLimitError as e:
    print(f"⏳ Rate limited. Retry after {e.retry_after}s")
except NotFoundError:
    print("🔍 Resource not found")
```

## Environment Variables

```bash
export TRACEHOUND_API_KEY=your_api_key
export TRACEHOUND_BASE_URL=https://api.tracehound.io/v1  # optional
```

```python
# Client picks up from environment
client = TracehoundClient()
```

## Examples

See the [`examples/`](examples/) directory for complete examples:

- [`basic_usage.py`](examples/basic_usage.py) - Getting started
- [`position_query.py`](examples/position_query.py) - Advanced filtering and analysis
- [`real_time_tracking.py`](examples/real_time_tracking.py) - Building a whale tracker

## Documentation

- 📖 [Full API Documentation](https://docs.tracehound.io)
- 📊 [Schema Reference](docs/SCHEMA.md)
- 🔧 [API Reference](docs/API.md)

## Architecture

Tracehound operates as a **data normalization layer** between raw blockchain events and your trading algorithms:

```
Hyperliquid DEX → tracehound-indexer (L1) → tracehound-sdk (L2) → Your App
                      Raw Events              Normalized Positions
```

**Public SDK** (this package):
- Query normalized positions
- Type-safe Pydantic models
- Python client library

**Private Services** (not included):
- Kafka event consumption
- Position aggregation logic
- TimescaleDB + Redis storage

## Development

```bash
# Clone repository
git clone https://github.com/tracehound-labs/tracehound-sdk.git
cd tracehound-sdk

# Install dependencies
poetry install

# Run tests
poetry run pytest

# Type checking
poetry run mypy tracehound

# Linting
poetry run ruff check tracehound
```

## Contributing

We welcome contributions! Please see [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## License

Apache 2.0 - See [LICENSE](LICENSE) for details.

## Community

- 🐦 Twitter: [@tracehound_io](https://twitter.com/tracehound_io)
- 💬 Discord: [discord.gg/tracehound](https://discord.gg/tracehound)
- 📧 Email: hello@tracehound.io

---

**🐕 Happy whale hunting!**

# 🐕 Tracehound Schema Reference

This document describes the public data schemas used by Tracehound SDK.

## Schema Stability Guarantee

The schemas defined in this document are part of our public API contract:

- **Patch versions** (0.1.x): No schema changes
- **Minor versions** (0.x.0): New optional fields may be added
- **Major versions** (x.0.0): Breaking schema changes possible

You can safely build applications depending on these schemas.

---

## NormalizedPosition

A whale's position in a trading pair.

### Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `account` | `string` | Yes | Ethereum address (42 chars, lowercase) |
| `symbol` | `string` | Yes | Trading pair (e.g., "ETH", "BTC") |
| `side` | `enum` | Yes | Position side: "LONG" or "SHORT" |
| `entry_price` | `decimal` | Yes | Average entry price (> 0) |
| `size` | `decimal` | Yes | Position size in base currency (> 0) |
| `leverage` | `float` | Yes | Leverage multiplier (1.0 - 100.0) |
| `unrealized_pnl` | `decimal` | Yes | Unrealized profit/loss in USD |
| `timestamp` | `datetime` | Yes | Last update time (UTC, ISO 8601) |
| `liquidation_price` | `decimal` | No | Estimated liquidation price |
| `margin` | `decimal` | No | Position margin in USD |
| `notional_value` | `decimal` | No | Total position value (size × price) |

### JSON Example

```json
{
  "account": "0x742d35cc6634c0532925a3b844bc9e7595f0beba",
  "symbol": "ETH",
  "side": "LONG",
  "entry_price": "2250.50",
  "size": "10.5",
  "leverage": 5.0,
  "unrealized_pnl": "1250.00",
  "timestamp": "2024-01-15T10:30:00Z",
  "liquidation_price": "1800.00",
  "margin": "4725.00",
  "notional_value": "23630.25"
}
```

### Validation Rules

| Field | Rule |
|-------|------|
| `account` | Must match `^0x[a-fA-F0-9]{40}$` |
| `symbol` | 1-20 alphanumeric characters |
| `side` | Must be "LONG" or "SHORT" |
| `entry_price` | Must be > 0 |
| `size` | Must be > 0 |
| `leverage` | Must be 1.0 ≤ x ≤ 100.0 |

### Python Model

```python
from tracehound.models import NormalizedPosition, PositionSide
from decimal import Decimal
from datetime import datetime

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
```

---

## AccountAggregate

Aggregated statistics for a whale account.

### Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `account` | `string` | Yes | Ethereum address |
| `total_position_value` | `decimal` | Yes | Sum of all position values (USD) |
| `total_unrealized_pnl` | `decimal` | Yes | Sum of all unrealized PnL |
| `position_count` | `integer` | Yes | Number of open positions (≥ 0) |
| `active_symbols` | `array[string]` | Yes | List of symbols with positions |
| `avg_leverage` | `float` | Yes | Average leverage across positions |
| `last_activity` | `datetime` | Yes | Most recent trading activity |
| `total_margin_used` | `decimal` | No | Total margin across positions |
| `win_rate` | `float` | No | Historical win rate (0-100%) |
| `realized_pnl_24h` | `decimal` | No | Realized PnL in last 24 hours |

### JSON Example

```json
{
  "account": "0x742d35cc6634c0532925a3b844bc9e7595f0beba",
  "total_position_value": "150000.00",
  "total_unrealized_pnl": "7500.00",
  "position_count": 5,
  "active_symbols": ["ETH", "BTC", "SOL"],
  "avg_leverage": 4.5,
  "last_activity": "2024-01-15T12:00:00Z",
  "total_margin_used": "33333.33",
  "win_rate": 65.5,
  "realized_pnl_24h": "2500.00"
}
```

### Python Model

```python
from tracehound.models import AccountAggregate
from decimal import Decimal
from datetime import datetime

aggregate = AccountAggregate(
    account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
    total_position_value=Decimal("150000.00"),
    total_unrealized_pnl=Decimal("7500.00"),
    position_count=5,
    active_symbols=["ETH", "BTC", "SOL"],
    avg_leverage=4.5,
    last_activity=datetime.now()
)

# Computed properties
print(aggregate.is_profitable)  # True
print(aggregate.risk_level)     # "medium"
```

---

## Enums

### PositionSide

| Value | Description |
|-------|-------------|
| `LONG` | Bullish position (profits when price increases) |
| `SHORT` | Bearish position (profits when price decreases) |

### TimeInterval

| Value | Description |
|-------|-------------|
| `1m` | 1 minute |
| `5m` | 5 minutes |
| `15m` | 15 minutes |
| `1h` | 1 hour |
| `4h` | 4 hours |
| `1d` | 1 day |
| `1w` | 1 week |

### SortOrder

| Value | Description |
|-------|-------------|
| `asc` | Ascending order |
| `desc` | Descending order |

---

## API Response Formats

### Positions List Response

```json
{
  "positions": [
    { /* NormalizedPosition */ },
    { /* NormalizedPosition */ }
  ],
  "total": 150,
  "limit": 100,
  "offset": 0
}
```

### Top Whales Response

```json
{
  "whales": [
    { /* AccountAggregate */ },
    { /* AccountAggregate */ }
  ],
  "metric": "position_value",
  "symbol": "ETH"
}
```

### Error Response

```json
{
  "error": {
    "code": "AUTHENTICATION_ERROR",
    "message": "Invalid API key",
    "details": {
      "field": "api_key"
    }
  }
}
```

---

## gRPC Schema

The gRPC API uses Protocol Buffers. See [proto/tracehound.proto](../proto/tracehound.proto) for the full definition.

### Key Messages

```protobuf
message NormalizedPosition {
  string account = 1;
  string symbol = 2;
  string side = 3;
  string entry_price = 4;   // String for precision
  string size = 5;
  double leverage = 6;
  string unrealized_pnl = 7;
  int64 timestamp = 8;      // Unix timestamp
  optional string liquidation_price = 9;
}

message AccountState {
  string account = 1;
  string total_position_value = 2;
  string total_unrealized_pnl = 3;
  int32 position_count = 4;
  repeated string active_symbols = 5;
  double avg_leverage = 6;
  int64 last_activity = 7;
}
```

---

## TimescaleDB Schema

For historical position storage. See [migrations/001_positions_schema.sql](../migrations/001_positions_schema.sql).

```sql
CREATE TABLE normalized_positions (
    time TIMESTAMPTZ NOT NULL,
    account TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    entry_price NUMERIC(20,8) NOT NULL,
    size NUMERIC(20,8) NOT NULL,
    leverage NUMERIC(5,2) NOT NULL,
    unrealized_pnl NUMERIC(20,8),
    liquidation_price NUMERIC(20,8)
);

-- TimescaleDB hypertable for time-series optimization
SELECT create_hypertable('normalized_positions', 'time');
```

---

## Changelog

### v0.1.0 (Initial Release)

- `NormalizedPosition` schema defined
- `AccountAggregate` schema defined
- All enums defined
- gRPC protocol defined

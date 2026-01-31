# 🐕 Tracehound SDK API Reference

Complete API reference for the Tracehound Python SDK.

## TracehoundClient

The main client for interacting with the Tracehound API.

### Constructor

```python
TracehoundClient(
    api_key: str = None,
    base_url: str = "https://api.tracehound.io/v1",
    timeout: float = 30.0
)
```

**Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `api_key` | `str` | `None` | API key. Falls back to `TRACEHOUND_API_KEY` env var |
| `base_url` | `str` | Production URL | API base URL |
| `timeout` | `float` | `30.0` | Request timeout in seconds |

**Example:**

```python
# Using API key directly
client = TracehoundClient(api_key="sk_your_key")

# Using environment variable
# export TRACEHOUND_API_KEY=sk_your_key
client = TracehoundClient()

# Custom configuration
client = TracehoundClient(
    api_key="sk_your_key",
    base_url="https://api.staging.tracehound.io/v1",
    timeout=60.0
)
```

---

## Methods

### get_positions

Get current positions with optional filters.

```python
get_positions(
    account: str = None,
    symbol: str = None,
    side: PositionSide = None,
    min_size: float = None,
    max_size: float = None,
    min_leverage: float = None,
    max_leverage: float = None,
    limit: int = 100,
    offset: int = 0
) -> List[NormalizedPosition]
```

**Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `account` | `str` | `None` | Filter by whale address |
| `symbol` | `str` | `None` | Filter by trading pair |
| `side` | `PositionSide` | `None` | Filter by LONG/SHORT |
| `min_size` | `float` | `None` | Minimum position size |
| `max_size` | `float` | `None` | Maximum position size |
| `min_leverage` | `float` | `None` | Minimum leverage |
| `max_leverage` | `float` | `None` | Maximum leverage |
| `limit` | `int` | `100` | Max results (1-1000) |
| `offset` | `int` | `0` | Pagination offset |

**Returns:** `List[NormalizedPosition]`

**Example:**

```python
# Get all ETH long positions
positions = client.get_positions(
    symbol="ETH",
    side=PositionSide.LONG
)

# Get large positions for a specific whale
positions = client.get_positions(
    account="0x742d35Cc...",
    min_size=100.0
)

# Paginated query
page1 = client.get_positions(limit=100, offset=0)
page2 = client.get_positions(limit=100, offset=100)
```

---

### get_position

Get a specific position by account and symbol.

```python
get_position(
    account: str,
    symbol: str
) -> Optional[NormalizedPosition]
```

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `account` | `str` | Whale account address |
| `symbol` | `str` | Trading pair symbol |

**Returns:** `NormalizedPosition` or `None` if not found

**Example:**

```python
position = client.get_position(
    account="0x742d35Cc...",
    symbol="ETH"
)

if position:
    print(f"Size: {position.size}")
else:
    print("No position found")
```

---

### get_account_aggregate

Get aggregated statistics for a whale account.

```python
get_account_aggregate(account: str) -> AccountAggregate
```

**Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `account` | `str` | Whale account address |

**Returns:** `AccountAggregate`

**Raises:** `NotFoundError` if account has no activity

**Example:**

```python
agg = client.get_account_aggregate("0x742d35Cc...")

print(f"Total Value: ${agg.total_position_value:,.2f}")
print(f"Total PnL: ${agg.total_unrealized_pnl:+,.2f}")
print(f"Positions: {agg.position_count}")
print(f"Active in: {', '.join(agg.active_symbols)}")
```

---

### get_top_whales

Get top whales ranked by specified metric.

```python
get_top_whales(
    symbol: str = None,
    metric: str = "position_value",
    limit: int = 50
) -> List[AccountAggregate]
```

**Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `symbol` | `str` | `None` | Filter by trading pair |
| `metric` | `str` | `"position_value"` | Ranking metric |
| `limit` | `int` | `50` | Max results (1-100) |

**Valid metrics:**
- `"position_value"` - Total position value in USD
- `"pnl"` - Total unrealized profit/loss
- `"leverage"` - Average leverage

**Returns:** `List[AccountAggregate]`

**Example:**

```python
# Top 10 ETH whales by position value
top = client.get_top_whales(symbol="ETH", limit=10)

for i, whale in enumerate(top, 1):
    print(f"{i}. {whale.account[:10]}... - ${whale.total_position_value:,.0f}")

# Top whales by PnL
profitable = client.get_top_whales(metric="pnl", limit=20)
```

---

### get_position_history

Get historical position snapshots.

```python
get_position_history(
    account: str,
    symbol: str,
    start_time: str = None,
    end_time: str = None,
    limit: int = 100
) -> List[NormalizedPosition]
```

**Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `account` | `str` | Required | Whale account address |
| `symbol` | `str` | Required | Trading pair symbol |
| `start_time` | `str` | `None` | Start time (ISO format) |
| `end_time` | `str` | `None` | End time (ISO format) |
| `limit` | `int` | `100` | Max results (1-1000) |

**Returns:** `List[NormalizedPosition]` (sorted by time descending)

**Example:**

```python
history = client.get_position_history(
    account="0x742d35Cc...",
    symbol="ETH",
    start_time="2024-01-01T00:00:00Z",
    limit=500
)

for snapshot in history:
    print(f"{snapshot.timestamp}: {snapshot.size} @ ${snapshot.entry_price}")
```

---

### stream_positions

Stream real-time position updates (coming in v0.2.0).

```python
stream_positions(
    symbol: str = None,
    account: str = None
) -> Iterator[NormalizedPosition]
```

**Status:** Not yet implemented. Raises `NotImplementedError`.

---

### health_check

Check if the API is reachable.

```python
health_check() -> bool
```

**Returns:** `True` if API is healthy, `False` otherwise

**Example:**

```python
if client.health_check():
    print("API is up!")
else:
    print("API is down")
```

---

### close

Close the HTTP client.

```python
close() -> None
```

**Example:**

```python
client = TracehoundClient(api_key="...")
try:
    positions = client.get_positions()
finally:
    client.close()

# Or use context manager:
with TracehoundClient(api_key="...") as client:
    positions = client.get_positions()
```

---

## Data Models

### NormalizedPosition

| Field | Type | Description |
|-------|------|-------------|
| `account` | `str` | Whale address (lowercase) |
| `symbol` | `str` | Trading pair (uppercase) |
| `side` | `PositionSide` | LONG or SHORT |
| `entry_price` | `Decimal` | Average entry price |
| `size` | `Decimal` | Position size |
| `leverage` | `float` | Leverage (1-100) |
| `unrealized_pnl` | `Decimal` | Unrealized PnL (USD) |
| `timestamp` | `datetime` | Last update time |
| `liquidation_price` | `Decimal?` | Liquidation price |
| `margin` | `Decimal?` | Position margin |
| `notional_value` | `Decimal?` | Notional value |

**Properties:**
- `position_value` - Size × Entry price
- `roi_percent` - Return on investment %

**Methods:**
- `is_profitable()` - PnL > 0
- `is_long()` - Side == LONG
- `is_short()` - Side == SHORT
- `to_dict()` - Convert to dictionary

### AccountAggregate

| Field | Type | Description |
|-------|------|-------------|
| `account` | `str` | Whale address |
| `total_position_value` | `Decimal` | Total USD value |
| `total_unrealized_pnl` | `Decimal` | Total PnL |
| `position_count` | `int` | Number of positions |
| `active_symbols` | `List[str]` | Active trading pairs |
| `avg_leverage` | `float` | Average leverage |
| `last_activity` | `datetime` | Last trade time |

**Properties:**
- `is_profitable` - Total PnL > 0
- `risk_level` - "low"/"medium"/"high"

### PositionSide

```python
class PositionSide(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"
```

---

## Exceptions

| Exception | HTTP Code | Description |
|-----------|-----------|-------------|
| `TracehoundError` | - | Base exception |
| `TracehoundAPIError` | Various | API request failed |
| `AuthenticationError` | 401 | Invalid API key |
| `RateLimitError` | 429 | Rate limit exceeded |
| `NotFoundError` | 404 | Resource not found |
| `ValidationError` | 400 | Invalid parameters |

**RateLimitError** has `retry_after` attribute:

```python
try:
    client.get_positions()
except RateLimitError as e:
    time.sleep(e.retry_after or 60)
```

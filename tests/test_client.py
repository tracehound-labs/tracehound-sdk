"""
🐕 Tests for Tracehound Client

Tests for the main SDK client.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from decimal import Decimal
import json

import httpx

from tracehound import TracehoundClient
from tracehound.models.position import NormalizedPosition, PositionSide
from tracehound.models.account import AccountAggregate
from tracehound.exceptions import (
    AuthenticationError,
    RateLimitError,
    NotFoundError,
    ValidationError,
    TracehoundAPIError,
)


class TestTracehoundClientInit:
    """Tests for client initialization."""

    def test_init_with_api_key(self):
        """Test client initialization with API key."""
        client = TracehoundClient(api_key="test_api_key")

        assert client.api_key == "test_api_key"
        assert client.base_url == "https://api.tracehound.io/v1"
        assert client.timeout == 30.0

        client.close()

    def test_init_with_custom_base_url(self):
        """Test client initialization with custom base URL."""
        client = TracehoundClient(
            api_key="test_api_key",
            base_url="https://custom.api.io/v2/"  # trailing slash
        )

        # Trailing slash should be stripped
        assert client.base_url == "https://custom.api.io/v2"

        client.close()

    def test_init_from_environment(self, monkeypatch):
        """Test client initialization from environment variables."""
        monkeypatch.setenv("TRACEHOUND_API_KEY", "env_api_key")
        monkeypatch.setenv("TRACEHOUND_BASE_URL", "https://env.api.io/v1")

        client = TracehoundClient()

        assert client.api_key == "env_api_key"
        assert client.base_url == "https://env.api.io/v1"

        client.close()

    def test_init_without_api_key_raises(self, monkeypatch):
        """Test initialization without API key raises error."""
        # Ensure env var is not set
        monkeypatch.delenv("TRACEHOUND_API_KEY", raising=False)

        with pytest.raises(AuthenticationError, match="API key is required"):
            TracehoundClient()

    def test_context_manager(self):
        """Test client works as context manager."""
        with TracehoundClient(api_key="test_key") as client:
            assert client.api_key == "test_key"

        # Client should be closed after exiting context

    def test_repr(self):
        """Test client string representation."""
        client = TracehoundClient(api_key="sk_test_12345678")
        repr_str = repr(client)

        assert "TracehoundClient" in repr_str
        assert "api.tracehound.io" in repr_str
        assert "5678" in repr_str  # Last 4 chars of API key
        assert "sk_test" not in repr_str  # Full key not shown

        client.close()


class TestGetPositions:
    """Tests for get_positions method."""

    @pytest.fixture
    def mock_response(self):
        """Create mock response data."""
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
                }
            ]
        }

    def test_get_positions_success(self, mock_response):
        """Test successful position retrieval."""
        client = TracehoundClient(api_key="test_key")

        with patch.object(client._client, 'get') as mock_get:
            mock_resp = Mock()
            mock_resp.json.return_value = mock_response
            mock_resp.raise_for_status = Mock()
            mock_get.return_value = mock_resp

            positions = client.get_positions(symbol="ETH")

            assert len(positions) == 1
            assert isinstance(positions[0], NormalizedPosition)
            assert positions[0].symbol == "ETH"
            assert positions[0].side == PositionSide.LONG

        client.close()

    def test_get_positions_with_filters(self):
        """Test positions with various filters."""
        client = TracehoundClient(api_key="test_key")

        with patch.object(client._client, 'get') as mock_get:
            mock_resp = Mock()
            mock_resp.json.return_value = {"positions": []}
            mock_resp.raise_for_status = Mock()
            mock_get.return_value = mock_resp

            client.get_positions(
                account="0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA",
                symbol="ETH",
                side=PositionSide.LONG,
                min_size=10.0,
                max_size=100.0,
                min_leverage=2.0,
                limit=50
            )

            # Check params were passed correctly
            call_args = mock_get.call_args
            params = call_args.kwargs.get('params', call_args.args[1] if len(call_args.args) > 1 else {})

            assert params.get("account") == "0x742d35cc6634c0532925a3b844bc9e7595f0beba"
            assert params.get("symbol") == "ETH"
            assert params.get("side") == "LONG"
            assert params.get("min_size") == 10.0
            assert params.get("limit") == 50

        client.close()

    def test_get_positions_validation_errors(self):
        """Test parameter validation."""
        client = TracehoundClient(api_key="test_key")

        # Invalid limit
        with pytest.raises(ValidationError, match="limit must be >= 1"):
            client.get_positions(limit=0)

        with pytest.raises(ValidationError, match="limit must be <= 1000"):
            client.get_positions(limit=2000)

        # Invalid offset
        with pytest.raises(ValidationError, match="offset must be >= 0"):
            client.get_positions(offset=-1)

        # Invalid account
        with pytest.raises(ValidationError, match="Invalid Ethereum address"):
            client.get_positions(account="invalid")

        client.close()


class TestGetAccountAggregate:
    """Tests for get_account_aggregate method."""

    @pytest.fixture
    def mock_aggregate(self):
        """Create mock aggregate data."""
        return {
            "account": "0x742d35cc6634c0532925a3b844bc9e7595f0beba",
            "total_position_value": "100000.00",
            "total_unrealized_pnl": "5000.00",
            "position_count": 5,
            "active_symbols": ["ETH", "BTC"],
            "avg_leverage": 3.5,
            "last_activity": "2024-01-15T10:30:00Z"
        }

    def test_get_account_aggregate_success(self, mock_aggregate):
        """Test successful aggregate retrieval."""
        client = TracehoundClient(api_key="test_key")

        with patch.object(client._client, 'get') as mock_get:
            mock_resp = Mock()
            mock_resp.json.return_value = mock_aggregate
            mock_resp.raise_for_status = Mock()
            mock_get.return_value = mock_resp

            agg = client.get_account_aggregate(
                "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA"
            )

            assert isinstance(agg, AccountAggregate)
            assert agg.position_count == 5
            assert "ETH" in agg.active_symbols

        client.close()

    def test_get_account_aggregate_invalid_address(self):
        """Test validation rejects invalid address."""
        client = TracehoundClient(api_key="test_key")

        with pytest.raises(ValidationError, match="Invalid Ethereum address"):
            client.get_account_aggregate("invalid_address")

        client.close()


class TestGetTopWhales:
    """Tests for get_top_whales method."""

    def test_get_top_whales_success(self):
        """Test successful top whales retrieval."""
        client = TracehoundClient(api_key="test_key")

        mock_data = {
            "whales": [
                {
                    "account": "0x742d35cc6634c0532925a3b844bc9e7595f0beba",
                    "total_position_value": "1000000.00",
                    "total_unrealized_pnl": "50000.00",
                    "position_count": 10,
                    "active_symbols": ["ETH"],
                    "avg_leverage": 5.0,
                    "last_activity": "2024-01-15T10:30:00Z"
                }
            ]
        }

        with patch.object(client._client, 'get') as mock_get:
            mock_resp = Mock()
            mock_resp.json.return_value = mock_data
            mock_resp.raise_for_status = Mock()
            mock_get.return_value = mock_resp

            whales = client.get_top_whales(symbol="ETH", limit=10)

            assert len(whales) == 1
            assert isinstance(whales[0], AccountAggregate)

        client.close()

    def test_get_top_whales_invalid_metric(self):
        """Test validation rejects invalid metric."""
        client = TracehoundClient(api_key="test_key")

        with pytest.raises(ValidationError, match="Invalid metric"):
            client.get_top_whales(metric="invalid_metric")

        client.close()

    def test_get_top_whales_valid_metrics(self):
        """Test all valid metrics are accepted."""
        client = TracehoundClient(api_key="test_key")

        with patch.object(client._client, 'get') as mock_get:
            mock_resp = Mock()
            mock_resp.json.return_value = {"whales": []}
            mock_resp.raise_for_status = Mock()
            mock_get.return_value = mock_resp

            # Should not raise for valid metrics
            client.get_top_whales(metric="position_value")
            client.get_top_whales(metric="pnl")
            client.get_top_whales(metric="leverage")

        client.close()


class TestErrorHandling:
    """Tests for error handling."""

    def test_authentication_error(self):
        """Test 401 raises AuthenticationError."""
        client = TracehoundClient(api_key="test_key")

        with patch.object(client._client, 'get') as mock_get:
            mock_resp = Mock()
            mock_resp.status_code = 401
            mock_resp.text = "Invalid API key"
            mock_resp.json.return_value = {"error": {"message": "Invalid API key"}}
            mock_resp.raise_for_status.side_effect = httpx.HTTPStatusError(
                "401 Unauthorized",
                request=Mock(),
                response=mock_resp
            )
            mock_get.return_value = mock_resp

            with pytest.raises(AuthenticationError):
                client.get_positions()

        client.close()

    def test_rate_limit_error(self):
        """Test 429 raises RateLimitError."""
        client = TracehoundClient(api_key="test_key")

        with patch.object(client._client, 'get') as mock_get:
            mock_resp = Mock()
            mock_resp.status_code = 429
            mock_resp.text = "Rate limit exceeded"
            mock_resp.headers = {"Retry-After": "60"}
            mock_resp.json.return_value = {"error": {"message": "Rate limit exceeded"}}
            mock_resp.raise_for_status.side_effect = httpx.HTTPStatusError(
                "429 Too Many Requests",
                request=Mock(),
                response=mock_resp
            )
            mock_get.return_value = mock_resp

            with pytest.raises(RateLimitError) as exc_info:
                client.get_positions()

            assert exc_info.value.retry_after == 60

        client.close()

    def test_not_found_error(self):
        """Test 404 raises NotFoundError."""
        client = TracehoundClient(api_key="test_key")

        with patch.object(client._client, 'get') as mock_get:
            mock_resp = Mock()
            mock_resp.status_code = 404
            mock_resp.text = "Not found"
            mock_resp.json.return_value = {"error": {"message": "Not found"}}
            mock_resp.raise_for_status.side_effect = httpx.HTTPStatusError(
                "404 Not Found",
                request=Mock(),
                response=mock_resp
            )
            mock_get.return_value = mock_resp

            with pytest.raises(NotFoundError):
                client.get_account_aggregate(
                    "0x742d35Cc6634C0532925a3b844Bc9e7595f0bEbA"
                )

        client.close()

    def test_generic_api_error(self):
        """Test other errors raise TracehoundAPIError."""
        client = TracehoundClient(api_key="test_key")

        with patch.object(client._client, 'get') as mock_get:
            mock_resp = Mock()
            mock_resp.status_code = 500
            mock_resp.text = "Internal server error"
            mock_resp.json.return_value = {"error": {"message": "Internal error"}}
            mock_resp.raise_for_status.side_effect = httpx.HTTPStatusError(
                "500 Internal Server Error",
                request=Mock(),
                response=mock_resp
            )
            mock_get.return_value = mock_resp

            with pytest.raises(TracehoundAPIError):
                client.get_positions()

        client.close()


class TestHealthCheck:
    """Tests for health_check method."""

    def test_health_check_success(self):
        """Test health check returns True when healthy."""
        client = TracehoundClient(api_key="test_key")

        with patch.object(client._client, 'get') as mock_get:
            mock_resp = Mock()
            mock_resp.status_code = 200
            mock_get.return_value = mock_resp

            assert client.health_check() is True

        client.close()

    def test_health_check_failure(self):
        """Test health check returns False when unhealthy."""
        client = TracehoundClient(api_key="test_key")

        with patch.object(client._client, 'get') as mock_get:
            mock_get.side_effect = Exception("Connection failed")

            assert client.health_check() is False

        client.close()


class TestStreamPositions:
    """Tests for stream_positions method."""

    def test_stream_positions_not_implemented(self):
        """Test streaming raises NotImplementedError."""
        client = TracehoundClient(api_key="test_key")

        with pytest.raises(NotImplementedError, match="v0.2.0"):
            list(client.stream_positions(symbol="ETH"))

        client.close()


import pytest
import time
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from web.main import app
from web.middleware.rate_limit import RateLimitMiddleware

client = TestClient(app)

@pytest.fixture(autouse=True)
def reset_rate_limit():
    """Reset rate limit state by advancing time or patching"""
    # Since we can't easily access the middleware instance to clear history,
    # we'll patch time.time() to always return a new value far in the future
    # for each test function, effectively resetting the window.
    # However, within a test, we want time to be consistent or controlled.

    # Better approach: Find the middleware instance and clear history.
    middleware_instance = None
    # Traverse middleware stack to find RateLimitMiddleware
    # app.middleware_stack is the ASGI app.
    # We can't easily inspect it.

    # Fallback: Just patch time.time() to start at a specific value
    # and increment it manually?
    pass

def test_rate_limit_discovery():
    """Test rate limiting on discovery endpoint"""

    # Use a unique IP for this test to ensure clean state
    headers = {"X-Forwarded-For": "192.168.1.100"}

    with patch("web.api.discovery.get_discovery_runner") as mock_runner_get:
        mock_runner = MagicMock()
        mock_runner.start_discovery.return_value = "test-run-id"
        mock_runner_get.return_value = mock_runner

        # 1. Verify 10 successful requests
        for i in range(10):
            response = client.post(
                "/api/discovery/launch",
                json={"symbol": "EURUSD", "timeframe": "H1"},
                headers=headers
            )
            assert response.status_code != 429, f"Request {i+1} failed with 429"

        # 2. Verify 11th fails
        response = client.post(
            "/api/discovery/launch",
            json={"symbol": "EURUSD", "timeframe": "H1"},
            headers=headers
        )
        assert response.status_code == 429
        assert "Too many requests" in response.json()["detail"]

def test_rate_limit_strategy():
    """Test rate limiting on strategy backtest endpoint"""

    # Unique IP
    headers = {"X-Forwarded-For": "192.168.1.101"}

    with patch("web.services.strategy_builder.StrategyBuilderService.run_backtest") as mock_backtest:
        mock_backtest.return_value = {
            "success": True,
            "results": {"initial_balance": 10000, "final_balance": 10000, "profit": 0, "profit_pct": 0, "num_trades": 0},
            "metrics": {},
            "trades": []
        }

        # 1. Verify 10 successful requests
        for i in range(10):
            response = client.post(
                "/api/strategy/backtest",
                json={
                    "symbol": "EURUSD",
                    "timeframe": "H1",
                    "bars": 100,
                    "trigger": {"name": "RSI", "params": [14]},
                    "confirmation": {"name": "CCI", "params": [14]},
                    "baseline": {"name": "EMA", "params": [200]},
                    "volume": {"name": "VolumeOscillator", "params": [5, 10]},
                    "risk": {"atr_multiplier": 1.5, "max_hold": 50, "initial_balance": 10000, "lot_size": 0.01}
                },
                headers=headers
            )
            assert response.status_code != 429, f"Request {i+1} failed with 429"

        # 2. Verify 11th fails
        response = client.post(
            "/api/strategy/backtest",
            json={
                "symbol": "EURUSD",
                "timeframe": "H1",
                "bars": 100,
                "trigger": {"name": "RSI", "params": [14]},
                "confirmation": {"name": "CCI", "params": [14]},
                "baseline": {"name": "EMA", "params": [200]},
                "volume": {"name": "VolumeOscillator", "params": [5, 10]},
                "risk": {"atr_multiplier": 1.5, "max_hold": 50, "initial_balance": 10000, "lot_size": 0.01}
            },
            headers=headers
        )
        assert response.status_code == 429

def test_rate_limit_reset():
    """Test that rate limit resets after time passes"""
    headers = {"X-Forwarded-For": "192.168.1.102"}

    with patch("web.api.discovery.get_discovery_runner") as mock_runner_get:
        mock_runner = MagicMock()
        mock_runner.start_discovery.return_value = "test-run-id"
        mock_runner_get.return_value = mock_runner

        # Hit limit
        for _ in range(10):
            client.post(
                "/api/discovery/launch",
                json={"symbol": "EURUSD", "timeframe": "H1"},
                headers=headers
            )

        # Verify blocked
        response = client.post(
            "/api/discovery/launch",
            json={"symbol": "EURUSD", "timeframe": "H1"},
            headers=headers
        )
        assert response.status_code == 429

        # Advance time by 61 seconds
        with patch("time.time", return_value=time.time() + 65):
            # Verify allowed again
            response = client.post(
                "/api/discovery/launch",
                json={"symbol": "EURUSD", "timeframe": "H1"},
                headers=headers
            )
            assert response.status_code != 429

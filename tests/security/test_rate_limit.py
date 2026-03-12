import pytest
from fastapi.testclient import TestClient
from web.main import app

client = TestClient(app)

def test_rate_limit_enforced_discovery_launch():
    """Test that rate limiting is enforced on /api/discovery/launch"""
    # Use a specific IP for this test to avoid interference
    headers = {"X-Forwarded-For": "192.168.1.100"}

    # Payload for launch
    payload = {
        "category": "crypto",
        "timeframe": "H1",
        "run_backtest": False
    }

    # Send 10 requests (should succeed/not be rate limited)
    # The actual endpoint might return 202 or 500 depending on environment,
    # but we just care that it doesn't return 429 Too Many Requests
    for _ in range(10):
        response = client.post("/api/discovery/launch", json=payload, headers=headers)
        assert response.status_code != 429

    # The 11th request should be rate limited
    response = client.post("/api/discovery/launch", json=payload, headers=headers)
    assert response.status_code == 429
    assert response.json()["detail"] == "Too many requests. Please try again later."


def test_rate_limit_enforced_strategy_backtest():
    """Test that rate limiting is enforced on /api/strategy/backtest"""
    # Use a different IP to start fresh
    headers = {"X-Forwarded-For": "192.168.1.101"}

    # Payload for backtest
    payload = {
        "symbol": "EURUSD",
        "timeframe": "H1",
        "bars": 500,
        "trigger": {"name": "RSI", "params": [14]},
        "confirmation": {"name": "CCI", "params": [14]},
        "baseline": {"name": "EMA", "params": [200]},
        "volume": {"name": "VolumeOscillator", "params": [5, 10]}
    }

    # Send 10 requests
    for _ in range(10):
        response = client.post("/api/strategy/backtest", json=payload, headers=headers)
        assert response.status_code != 429

    # The 11th request should be rate limited
    response = client.post("/api/strategy/backtest", json=payload, headers=headers)
    assert response.status_code == 429
    assert response.json()["detail"] == "Too many requests. Please try again later."


def test_rate_limit_not_applied_to_other_endpoints():
    """Test that rate limiting is not applied to non-sensitive endpoints"""
    headers = {"X-Forwarded-For": "192.168.1.102"}

    # Send 15 requests to /health
    for _ in range(15):
        response = client.get("/health", headers=headers)
        assert response.status_code == 200

    # The limit should not be reached since it's not a sensitive path
    response = client.get("/health", headers=headers)
    assert response.status_code == 200

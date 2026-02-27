
import pytest
import time
from fastapi.testclient import TestClient
from unittest.mock import patch
from web.main import app

client = TestClient(app)

def test_symbol_path_traversal_blocked():
    """Verify that symbol validation blocks path traversal attempts"""
    # Reset rate limiter by advancing time significantly
    # This assumes test_rate_limit.py might have run before
    with patch("time.time", return_value=time.time() + 1000):
        # Attempt path traversal
        response = client.post(
            "/api/strategy/backtest",
            json={
                "symbol": "../../../etc/passwd",
                "timeframe": "H1",
                "bars": 100
            }
        )
        # Should be 422 Validation Error
        assert response.status_code == 422

        # Verify error message
        errors = response.json()["detail"]
        symbol_error = next((e for e in errors if "symbol" in e["loc"]), None)
        assert symbol_error is not None
        assert "Symbol contains invalid characters" in symbol_error["msg"] or "Value error" in symbol_error["msg"]

def test_symbol_injection_blocked():
    """Verify that symbol validation blocks injection attempts"""
    with patch("time.time", return_value=time.time() + 1000):
        response = client.post(
            "/api/strategy/backtest",
            json={
                "symbol": "EURUSD; DROP TABLE users;",
                "timeframe": "H1",
                "bars": 100
            }
        )
        assert response.status_code == 422

        errors = response.json()["detail"]
        symbol_error = next((e for e in errors if "symbol" in e["loc"]), None)
        assert symbol_error is not None
        assert "Symbol must contain only alphanumeric" in symbol_error["msg"] or "Value error" in symbol_error["msg"]

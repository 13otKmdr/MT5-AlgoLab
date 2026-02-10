
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient
from web.main import app

client = TestClient(app)

def test_launch_discovery_invalid_symbol_injection():
    """Test that symbols with potential injection characters are rejected."""
    payload = {
        "symbol": "BTC; rm -rf /",
        "timeframe": "H1"
    }
    response = client.post("/api/discovery/launch", json=payload)

    # Should be rejected by Pydantic validation (422 Unprocessable Entity)
    # If it returns 202, it means the input was accepted and passed to the runner!
    assert response.status_code == 422, f"Vulnerability: accepted invalid symbol. Status: {response.status_code}"

def test_launch_discovery_invalid_symbol_flags():
    """Test that symbols starting with dash (flags) are rejected."""
    payload = {
        "symbol": "--help",
        "timeframe": "H1"
    }
    response = client.post("/api/discovery/launch", json=payload)

    assert response.status_code == 422, f"Vulnerability: accepted flag-like symbol. Status: {response.status_code}"

def test_launch_discovery_valid_symbol():
    """Test that valid symbols are accepted."""
    # We verify that a valid symbol passes the Pydantic validation.
    # We mock the runner to avoid starting a real process.
    with patch("web.api.discovery.get_discovery_runner") as mock_get_runner:
        mock_runner = MagicMock()
        # Ensure start_discovery is an async mock
        mock_runner.start_discovery = AsyncMock(return_value="test-run-id")
        mock_get_runner.return_value = mock_runner

        payload = {
            "symbol": "BTCF26.sim",
            "timeframe": "H1"
        }
        response = client.post("/api/discovery/launch", json=payload)

        assert response.status_code == 202, f"Failed to accept valid symbol. Status: {response.status_code}, Body: {response.text}"

def test_launch_discovery_invalid_category_injection():
    """Test that categories with special characters are rejected."""
    payload = {
        "category": "crypto && echo hacked",
        "timeframe": "H1"
    }
    response = client.post("/api/discovery/launch", json=payload)

    assert response.status_code == 422, f"Vulnerability: accepted invalid category. Status: {response.status_code}"

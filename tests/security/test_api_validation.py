
import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, AsyncMock

# Assuming pytest is run from root
from web.main import app
from web.api import discovery

client = TestClient(app)

def test_launch_discovery_invalid_symbol():
    """Test that launching discovery with invalid symbol characters returns 422."""
    response = client.post("/api/discovery/launch", json={
        "symbol": "EURUSD; rm -rf /",
        "timeframe": "H1",
        "run_backtest": False
    })

    assert response.status_code == 422
    assert "Value error" in response.json()['detail'][0]['msg']
    assert "Symbol must contain only alphanumeric characters" in response.json()['detail'][0]['msg']

def test_launch_discovery_invalid_category():
    """Test that launching discovery with invalid category returns 422."""
    response = client.post("/api/discovery/launch", json={
        "category": "invalid_category_123",
        "timeframe": "H1",
        "run_backtest": False
    })

    assert response.status_code == 422
    assert "Invalid category" in response.json()['detail'][0]['msg']

def test_launch_discovery_valid_symbol():
    """Test that launching discovery with valid symbol works (mocked)."""

    # Mock the runner
    original_runner = discovery._runner
    mock_runner = MagicMock()
    mock_runner.start_discovery = AsyncMock(return_value="mock_run_id")
    discovery._runner = mock_runner

    try:
        response = client.post("/api/discovery/launch", json={
            "symbol": "EURUSD.sim",
            "timeframe": "H1",
            "run_backtest": False
        })

        assert response.status_code == 202
        data = response.json()
        assert data['run_id'] == "mock_run_id"
        assert data['symbol'] == "EURUSD.sim"

    finally:
        # Restore original runner
        discovery._runner = original_runner

def test_launch_discovery_valid_category():
    """Test that launching discovery with valid category works (mocked)."""

    # Mock the runner
    original_runner = discovery._runner
    mock_runner = MagicMock()
    mock_runner.start_discovery = AsyncMock(return_value="mock_run_id_cat")
    discovery._runner = mock_runner

    try:
        response = client.post("/api/discovery/launch", json={
            "category": "crypto",
            "timeframe": "H1",
            "run_backtest": False
        })

        assert response.status_code == 202
        data = response.json()
        assert data['run_id'] == "mock_run_id_cat"
        assert data['category'] == "crypto"

    finally:
        # Restore original runner
        discovery._runner = original_runner

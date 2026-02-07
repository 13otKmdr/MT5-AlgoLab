import pytest
from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from web.main import app
from web.services.discovery_runner import DiscoveryRunner

client = TestClient(app)

@pytest.fixture
def mock_runner():
    with patch("web.api.discovery.get_discovery_runner") as mock_get:
        runner_instance = MagicMock(spec=DiscoveryRunner)

        # Setup start_discovery to be an async mock returning "run-123"
        async def async_start(*args, **kwargs):
            return "run-123"
        runner_instance.start_discovery = MagicMock(side_effect=async_start)

        mock_get.return_value = runner_instance
        yield runner_instance

def test_launch_discovery_invalid_symbol_arg_injection(mock_runner):
    """Test that argument injection in symbol is REJECTED."""
    payload = {
        "symbol": "--category=crypto",
        "timeframe": "H1",
        "run_backtest": False
    }
    # This should fail with 400 Bad Request if validation is present
    response = client.post("/api/discovery/launch", json=payload)
    assert response.status_code == 400
    assert "Invalid symbol format" in response.json()["detail"]

def test_launch_discovery_invalid_symbol_chars(mock_runner):
    """Test that invalid characters in symbol are REJECTED."""
    payload = {
        "symbol": "EUR|USD",
        "timeframe": "H1"
    }
    response = client.post("/api/discovery/launch", json=payload)
    assert response.status_code == 400
    assert "Invalid symbol format" in response.json()["detail"]

def test_launch_discovery_invalid_symbol_path_traversal(mock_runner):
    """Test that path traversal in symbol is REJECTED."""
    payload = {
        "symbol": "../../etc/passwd",
        "timeframe": "H1"
    }
    response = client.post("/api/discovery/launch", json=payload)
    assert response.status_code == 400
    assert "Invalid symbol format" in response.json()["detail"]

def test_launch_discovery_invalid_category(mock_runner):
    """Test that invalid category is REJECTED."""
    payload = {
        "category": "invalid_category; rm -rf",
        "timeframe": "H1"
    }
    response = client.post("/api/discovery/launch", json=payload)
    assert response.status_code == 400
    assert "Invalid category" in response.json()["detail"]

def test_launch_discovery_valid_symbol(mock_runner):
    """Test that valid symbol is ACCEPTED."""
    payload = {
        "symbol": "EURUSD.sim",
        "timeframe": "H1"
    }
    response = client.post("/api/discovery/launch", json=payload)
    assert response.status_code == 202
    assert response.json()["run_id"] == "run-123"

def test_launch_discovery_valid_category(mock_runner):
    """Test that valid category is ACCEPTED."""
    payload = {
        "category": "crypto",
        "timeframe": "H1"
    }
    response = client.post("/api/discovery/launch", json=payload)
    assert response.status_code == 202
    assert response.json()["run_id"] == "run-123"

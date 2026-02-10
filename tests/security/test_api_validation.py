import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch
from web.api.discovery import router
from web.services.discovery_runner import DiscoveryRunner
from fastapi import FastAPI

# Create a test app
app = FastAPI()
app.include_router(router)
client = TestClient(app)

@pytest.fixture
def mock_runner():
    mock = MagicMock(spec=DiscoveryRunner)
    mock.start_discovery.return_value = "test-run-id"
    return mock

def test_path_traversal_category(mock_runner):
    payload = {
        "category": "../../etc/passwd",
        "timeframe": "H1",
        "run_backtest": False
    }
    with patch("web.api.discovery.get_discovery_runner", return_value=mock_runner):
        response = client.post("/api/discovery/launch", json=payload)
        assert response.status_code == 422
        assert "Invalid category" in response.text

def test_path_traversal_symbol(mock_runner):
    payload = {
        "symbol": "../../etc/passwd",
        "timeframe": "H1",
        "run_backtest": False
    }
    with patch("web.api.discovery.get_discovery_runner", return_value=mock_runner):
        response = client.post("/api/discovery/launch", json=payload)
        assert response.status_code == 422
        assert "Invalid symbol" in response.text

def test_valid_category(mock_runner):
    payload = {
        "category": "crypto",
        "timeframe": "H1",
        "run_backtest": False
    }
    with patch("web.api.discovery.get_discovery_runner", return_value=mock_runner):
        response = client.post("/api/discovery/launch", json=payload)
        assert response.status_code == 202
        assert response.json()["run_id"] == "test-run-id"

def test_valid_symbol(mock_runner):
    payload = {
        "symbol": "BTCF26.sim",
        "timeframe": "H4",
        "run_backtest": True
    }
    with patch("web.api.discovery.get_discovery_runner", return_value=mock_runner):
        response = client.post("/api/discovery/launch", json=payload)
        assert response.status_code == 202
        assert response.json()["run_id"] == "test-run-id"

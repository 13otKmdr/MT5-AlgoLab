import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock, AsyncMock
from web.main import app

client = TestClient(app)

def test_launch_invalid_category():
    response = client.post("/api/discovery/launch", json={
        "category": "invalid_category",
        "timeframe": "H1"
    })
    assert response.status_code == 400
    assert "Invalid category" in response.json()["detail"]

def test_launch_invalid_symbol_flag():
    response = client.post("/api/discovery/launch", json={
        "symbol": "--dangerous-flag",
        "timeframe": "H1"
    })
    assert response.status_code == 400
    assert "Symbol cannot start with '-'" in response.json()["detail"]

def test_launch_invalid_symbol_chars():
    response = client.post("/api/discovery/launch", json={
        "symbol": "EURUSD; rm -rf /",
        "timeframe": "H1"
    })
    assert response.status_code == 400
    assert "Invalid symbol format" in response.json()["detail"]

@patch("web.api.discovery.get_discovery_runner")
def test_launch_valid_category(mock_get_runner):
    mock_runner = MagicMock()
    mock_runner.start_discovery = AsyncMock(return_value="mock_run_id")
    mock_get_runner.return_value = mock_runner

    response = client.post("/api/discovery/launch", json={
        "category": "test",
        "timeframe": "H1"
    })

    assert response.status_code == 202
    assert response.json()["run_id"] == "mock_run_id"

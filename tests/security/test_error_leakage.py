import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

from web.main import app

client = TestClient(app)

@patch("web.api.discovery.get_discovery_runner")
def test_discovery_launch_error_leakage(mock_get_runner):
    mock_runner = mock_get_runner.return_value
    mock_runner.launch_discovery.side_effect = Exception("SENSITIVE_DISCOVERY_ERROR_DATA_123")

    response = client.post("/api/discovery/launch", json={"category": "crypto", "timeframe": "H1", "run_backtest": False})
    assert response.status_code == 500

    response_json = response.json()
    assert "detail" in response_json
    assert "SENSITIVE_DISCOVERY_ERROR_DATA_123" not in response_json["detail"]
    assert "unexpected error" in response_json["detail"].lower()

@patch("web.api.results.get_results_service")
def test_results_query_error_leakage(mock_get_service):
    mock_service = mock_get_service.return_value
    mock_service.query_strategies.side_effect = Exception("SENSITIVE_DB_ERROR_DATA_456")

    # Needs a context manager mock since we use `with service:`
    mock_service.__enter__.return_value = mock_service
    mock_service.__exit__.return_value = None

    response = client.get("/api/results")
    assert response.status_code == 500

    response_json = response.json()
    assert "detail" in response_json
    assert "SENSITIVE_DB_ERROR_DATA_456" not in response_json["detail"]
    assert "unexpected error" in response_json["detail"].lower()

@patch("web.services.strategy_builder.StrategyBuilderService.get_indicators")
def test_strategy_indicators_error_leakage(mock_get_indicators):
    mock_get_indicators.side_effect = Exception("SENSITIVE_INDICATOR_ERROR_DATA_789")

    response = client.get("/api/strategy/indicators")
    assert response.status_code == 500

    response_json = response.json()
    assert "detail" in response_json
    assert "SENSITIVE_INDICATOR_ERROR_DATA_789" not in response_json["detail"]
    assert "unexpected error" in response_json["detail"].lower()

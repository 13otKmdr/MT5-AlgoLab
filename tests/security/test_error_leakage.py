import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
import sys
import os

sys.path.append(os.getcwd())

from web.main import app
# Import the module explicitly so we can patch it
import web.services.strategy_builder

client = TestClient(app)

def test_api_results_error_leakage():
    with patch("web.api.results.get_results_service") as mock_get_service:
        mock_service = MagicMock()
        mock_service.get_strategies.side_effect = Exception("Sensitive internal database error 12345")
        mock_service.__enter__.return_value = mock_service
        mock_service.__exit__.return_value = None
        mock_get_service.return_value = mock_service

        response = client.get("/api/results?timeframe=H1")
        assert response.status_code == 500
        assert "Sensitive internal database error" not in response.text
        assert "An internal server error occurred while processing the request." in response.text

def test_api_strategy_error_leakage():
    with patch("web.services.strategy_builder.StrategyBuilderService.get_indicators") as mock_get_indicators:
        mock_get_indicators.side_effect = Exception("Sensitive indicators error")

        response = client.get("/api/strategy/indicators")
        assert response.status_code == 500
        assert "Sensitive indicators error" not in response.text
        assert "An internal server error occurred while retrieving indicators." in response.text

def test_api_discovery_error_leakage():
    with patch("web.api.discovery.get_discovery_runner") as mock_get_runner:
        mock_runner = MagicMock()
        mock_runner.start_discovery.side_effect = Exception("Sensitive discovery execution error")
        mock_get_runner.return_value = mock_runner

        response = client.post("/api/discovery/launch", json={"category": "crypto", "timeframe": "H1", "run_backtest": False})
        assert response.status_code == 500
        assert "Sensitive discovery execution error" not in response.text
        assert "An internal server error occurred while launching discovery." in response.text

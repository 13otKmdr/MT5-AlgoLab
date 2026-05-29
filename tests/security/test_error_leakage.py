import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

# Import the FastAPI app
from web.main import app
import web.services.strategy_builder

client = TestClient(app)

def test_discovery_error_leakage():
    # Mock the get_discovery_runner to throw an exception
    with patch('web.api.discovery.get_discovery_runner') as mock_get_runner:
        mock_runner = MagicMock()
        mock_runner.start_discovery.side_effect = Exception("SECRET_INTERNAL_DATABASE_ERROR")
        mock_get_runner.return_value = mock_runner

        # Make request
        response = client.post(
            "/api/discovery/launch",
            json={"category": "crypto", "timeframe": "H1", "run_backtest": False}
        )

        assert response.status_code == 500
        assert "An internal server error occurred" in response.json()["detail"]
        assert "SECRET_INTERNAL_DATABASE_ERROR" not in response.text

def test_strategy_error_leakage():
    # Mock StrategyBuilderService.get_indicators to throw an exception
    with patch('web.services.strategy_builder.StrategyBuilderService.get_indicators') as mock_get:
        mock_get.side_effect = Exception("SECRET_INTERNAL_API_ERROR")

        response = client.get("/api/strategy/indicators")

        assert response.status_code == 500
        assert "An internal server error occurred" in response.json()["detail"]
        assert "SECRET_INTERNAL_API_ERROR" not in response.text

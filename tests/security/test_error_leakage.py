import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from web.main import app

client = TestClient(app)

def test_discovery_launch_error_leakage():
    # Mock get_discovery_runner to throw a generic exception with sensitive data
    with patch('web.api.discovery.get_discovery_runner') as mock_get_runner:
        mock_runner = MagicMock()
        mock_runner.start_discovery.side_effect = Exception("Sensitive internal database connection string: user=admin password=secret")
        mock_get_runner.return_value = mock_runner

        # Valid request format that should reach the exception handling block
        response = client.post("/api/discovery/launch", json={
            "category": "crypto",
            "timeframe": "H1",
            "run_backtest": False
        })

        assert response.status_code == 500
        data = response.json()
        assert "An internal server error occurred" in data["detail"]
        assert "Sensitive internal" not in data["detail"]
        assert "secret" not in data["detail"]

def test_results_strategies_error_leakage():
    # Mock get_results_service to throw a generic exception with sensitive data
    with patch('web.api.results.get_results_service') as mock_get_service:
        mock_service = MagicMock()
        mock_service.__enter__.return_value = mock_service
        mock_service.get_strategies.side_effect = Exception("OperationalError: FATAL: password authentication failed for user 'postgres'")
        mock_get_service.return_value = mock_service

        response = client.get("/api/results/")

        assert response.status_code == 500
        data = response.json()
        assert "An internal server error occurred" in data["detail"]
        assert "OperationalError" not in data["detail"]
        assert "password authentication failed" not in data["detail"]

def test_strategy_indicators_error_leakage():
    # Mock get_results_service to throw a generic exception with sensitive data
    with patch('web.api.results.get_results_service') as mock_get_service:
        mock_service = MagicMock()
        mock_service.__enter__.return_value = mock_service
        mock_service.get_symbols.side_effect = Exception("KeyError: 'Invalid config path /home/user/app/config.yaml'")
        mock_get_service.return_value = mock_service

        response = client.get("/api/results/filters")

        assert response.status_code == 500
        data = response.json()
        assert "An internal server error occurred" in data["detail"]
        assert "KeyError" not in data["detail"]
        assert "/home/user/app/config.yaml" not in data["detail"]

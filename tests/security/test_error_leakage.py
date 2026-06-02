import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

# Set up test imports securely
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from web.main import app
from web.api.discovery import router as discovery_router

client = TestClient(app)

def test_discovery_launch_error_leakage():
    """
    Test that an unexpected exception during discovery launch
    does not leak internal exception details (like str(e)) to the client.
    """
    # Mock the discovery runner to raise a generic exception
    with patch('web.api.discovery.get_discovery_runner') as mock_get_runner:
        mock_runner = MagicMock()
        # Ensure it raises a regular Exception with an internal message
        mock_runner.start_discovery.side_effect = Exception("SENSITIVE_INTERNAL_ERROR_DATABASE_CREDENTIALS_LEAK")
        mock_get_runner.return_value = mock_runner

        # Make request to trigger the exception
        response = client.post("/api/discovery/launch", json={
            "category": "spot_fx_tier1",
            "timeframe": "H1",
            "run_backtest": False
        })

        # The response should be a 500
        assert response.status_code == 500
        data = response.json()

        # The error detail should NOT contain the sensitive internal message
        assert "SENSITIVE_INTERNAL_ERROR_DATABASE_CREDENTIALS_LEAK" not in data["detail"]
        assert data["detail"] == "An internal server error occurred while launching discovery."

def test_strategy_backtest_error_leakage():
    """
    Test that an unexpected exception during strategy backtest
    does not leak internal exception details to the client.
    """
    # Specifically target the StrategyBuilderService method
    with patch('web.services.strategy_builder.StrategyBuilderService.run_backtest') as mock_backtest:
        mock_backtest.side_effect = Exception("SENSITIVE_INTERNAL_BACKTEST_ERROR")

        response = client.post("/api/strategy/backtest", json={
            "symbol": "EURUSD",
            "timeframe": "H1",
            "bars": 100,
            "trigger": {"name": "RSI", "params": [14]},
            "confirmation": {"name": "CCI", "params": [14]},
            "baseline": {"name": "EMA", "params": [200]},
            "volume": {"name": "VolumeOscillator", "params": [5, 10]},
            "risk": {"atr_multiplier": 1.5, "max_hold": 50, "initial_balance": 10000, "lot_size": 0.01}
        })

        # Backtest returns a 200 with success=False and an error field
        assert response.status_code == 200
        data = response.json()
        assert data["success"] is False
        assert "SENSITIVE_INTERNAL_BACKTEST_ERROR" not in data.get("error", "")
        assert data.get("error") == "An internal error occurred during backtesting."

import sys
import os
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient

# Add parent directory to sys.path
sys.path.append(os.getcwd())

from web.main import app
from web.services.strategy_builder import StrategyBuilderService

class TestErrorLeakage(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    @patch("web.api.discovery.get_discovery_runner")
    def test_discovery_launch_error_leakage(self, mock_get_runner):
        # Setup mock to raise a generic exception with a sensitive string
        mock_runner = mock_get_runner.return_value
        mock_runner.start_discovery.side_effect = Exception("Sensitive internal database error message 12345")

        # Make request
        response = self.client.post("/api/discovery/launch", json={"category": "crypto", "timeframe": "H1", "run_backtest": False})

        # Verify 500 error
        self.assertEqual(response.status_code, 500)

        # Verify the sensitive string is NOT in the response
        self.assertNotIn("Sensitive internal database error message 12345", response.text)

        # Verify the generic message is in the response
        self.assertIn("unexpected internal error occurred", response.text)

    @patch("web.services.strategy_builder.StrategyBuilderService.get_indicators")
    def test_strategy_indicators_error_leakage(self, mock_get_indicators):
        mock_get_indicators.side_effect = Exception("Sensitive filesystem error 98765")

        response = self.client.get("/api/strategy/indicators")

        self.assertEqual(response.status_code, 500)
        self.assertNotIn("Sensitive filesystem error 98765", response.text)
        self.assertIn("unexpected internal error occurred", response.text)

    @patch("web.api.results.get_results_service")
    def test_results_query_error_leakage(self, mock_get_service):
        mock_service = mock_get_service.return_value
        mock_service.__enter__.return_value = mock_service
        mock_service.get_strategies.side_effect = Exception("Sensitive SQL Syntax Error XYZ")

        response = self.client.get("/api/results")

        self.assertEqual(response.status_code, 500)
        self.assertNotIn("Sensitive SQL Syntax Error XYZ", response.text)
        self.assertIn("unexpected internal error occurred", response.text)

if __name__ == "__main__":
    unittest.main()

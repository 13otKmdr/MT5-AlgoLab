
import unittest
from unittest.mock import MagicMock, patch
import sys
import os
from fastapi.testclient import TestClient

# Add parent directory to sys.path
sys.path.append(os.getcwd())

# We need to mock things that might be imported by web.main and fail
# For example, if web.main imports something that imports numpy and it fails...
# But I installed numpy, so it should be fine?

from web.main import app
from web.services.results_service import ResultsService

class TestResultsApiValidation(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

        # Patch get_results_service
        self.patcher = patch("web.api.results.get_results_service")
        self.mock_get_service = self.patcher.start()

        self.mock_service = MagicMock(spec=ResultsService)
        self.mock_get_service.return_value = self.mock_service

        # Setup context manager mock
        self.mock_service.__enter__.return_value = self.mock_service
        self.mock_service.__exit__.return_value = None

    def tearDown(self):
        self.patcher.stop()

    def test_query_strategies_invalid_timeframe(self):
        response = self.client.get("/api/results?timeframe=INVALID")
        self.assertEqual(response.status_code, 422)
        self.assertIn("timeframe", response.text)
        self.assertIn("String should match pattern", response.text)

    def test_query_strategies_valid_timeframe(self):
        # Mock return value
        self.mock_service.get_strategies.return_value = ([], 0)

        response = self.client.get("/api/results?timeframe=H1")
        self.assertEqual(response.status_code, 200)

    def test_export_csv_invalid_timeframe(self):
        response = self.client.get("/api/results/export/csv?timeframe=INVALID")
        self.assertEqual(response.status_code, 422)

    def test_export_json_invalid_timeframe(self):
        response = self.client.get("/api/results/export/json?timeframe=INVALID")
        self.assertEqual(response.status_code, 422)

    def test_top_strategies_invalid_timeframe(self):
        response = self.client.get("/api/results/top?timeframe=INVALID")
        self.assertEqual(response.status_code, 422)

    def test_query_strategies_invalid_order_by(self):
        # order_by with invalid characters (SQL injection attempt)
        response = self.client.get("/api/results?order_by=edge_score DESC; DROP TABLE strategies;")
        self.assertEqual(response.status_code, 422)
        self.assertIn("order_by", response.text)
        self.assertIn("String should match pattern", response.text)

    def test_query_strategies_valid_order_by(self):
        self.mock_service.get_strategies.return_value = ([], 0)
        response = self.client.get("/api/results?order_by=edge_score")
        self.assertEqual(response.status_code, 200)

    def test_top_strategies_invalid_order_by(self):
        # order_by with invalid characters (SQL injection attempt)
        response = self.client.get("/api/results/top?order_by=edge_score DESC; DROP TABLE strategies;")
        self.assertEqual(response.status_code, 422)
        self.assertIn("order_by", response.text)
        self.assertIn("String should match pattern", response.text)

    def test_query_strategies_invalid_symbol(self):
        # symbol with path traversal attempt
        response = self.client.get("/api/results?symbol=../../../etc/passwd")
        self.assertEqual(response.status_code, 422)
        self.assertIn("symbol", response.text)
        self.assertIn("String should match pattern", response.text)

    def test_query_strategies_valid_symbol(self):
        self.mock_service.get_strategies.return_value = ([], 0)
        response = self.client.get("/api/results?symbol=EURUSD")
        self.assertEqual(response.status_code, 200)

    def test_top_strategies_invalid_symbol(self):
        # symbol with path traversal attempt
        response = self.client.get("/api/results/top?symbol=../../../etc/passwd")
        self.assertEqual(response.status_code, 422)
        self.assertIn("symbol", response.text)
        self.assertIn("String should match pattern", response.text)

if __name__ == "__main__":
    unittest.main()

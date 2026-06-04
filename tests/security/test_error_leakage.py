import unittest
from unittest.mock import MagicMock, patch
import sys
import os
from fastapi.testclient import TestClient

# Add parent directory to sys.path
sys.path.append(os.getcwd())

from web.main import app

class TestErrorLeakage(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    @patch("web.api.results.get_results_service")
    def test_query_strategies_error_leakage(self, mock_get_service):
        mock_service = MagicMock()
        mock_get_service.return_value = mock_service

        # Setup context manager mock
        mock_service.__enter__.return_value = mock_service
        mock_service.__exit__.return_value = None

        # Mock the service to raise an exception
        mock_service.get_strategies.side_effect = Exception("SENSITIVE_DB_ERROR_CONNECTION_REFUSED")

        response = self.client.get("/api/results")

        # Should be a 500 error
        self.assertEqual(response.status_code, 500)

        # Should NOT contain the sensitive error details
        response_json = response.json()
        self.assertNotIn("SENSITIVE_DB_ERROR_CONNECTION_REFUSED", response_json.get("detail", ""))
        self.assertIn("An internal server error occurred", response_json.get("detail", ""))

if __name__ == "__main__":
    unittest.main()

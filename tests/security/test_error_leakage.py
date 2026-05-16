import unittest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
import sys
import os

sys.path.append(os.getcwd())
from web.main import app

class TestErrorLeakage(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    @patch("web.api.discovery.get_discovery_runner")
    def test_discovery_launch_error_leakage(self, mock_get_runner):
        # Simulate an internal error
        mock_runner = MagicMock()
        mock_runner.start_discovery.side_effect = Exception("Internal database connection failed with credentials admin:password123")
        mock_get_runner.return_value = mock_runner

        response = self.client.post(
            "/api/discovery/launch",
            json={"category": "crypto", "timeframe": "H1"}
        )

        self.assertEqual(response.status_code, 500)
        self.assertNotIn("password123", response.text)
        self.assertIn("Please check server logs", response.text)

    @patch("web.api.results.get_results_service")
    def test_results_query_error_leakage(self, mock_get_service):
        mock_service = MagicMock()
        mock_service.__enter__.return_value = mock_service
        mock_service.__exit__.return_value = None
        mock_service.get_strategies.side_effect = Exception("SQL syntax error near 'SELECT * FROM users'")
        mock_get_service.return_value = mock_service

        response = self.client.get("/api/results")

        self.assertEqual(response.status_code, 500)
        self.assertNotIn("SELECT * FROM users", response.text)
        self.assertIn("Please check server logs", response.text)

if __name__ == "__main__":
    unittest.main()

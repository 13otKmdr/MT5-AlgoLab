import unittest
from unittest.mock import MagicMock, patch
import sys
import os
from fastapi.testclient import TestClient
from fastapi import HTTPException

# Add parent directory to sys.path
sys.path.append(os.getcwd())

from web.main import app

class TestErrorLeakageSecurity(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    @patch("web.api.results.get_results_service")
    def test_results_api_error_leakage(self, mock_get_service):
        mock_service = MagicMock()
        mock_get_service.return_value = mock_service
        mock_service.__enter__.return_value = mock_service
        mock_service.__exit__.return_value = None

        # Make the service raise an exception with a specific stack trace / message
        mock_service.get_strategies.side_effect = Exception("SENSITIVE_DATABASE_DETAILS_LEAKED_12345")

        response = self.client.get("/api/results?timeframe=H1")

        self.assertEqual(response.status_code, 500)
        self.assertNotIn("SENSITIVE_DATABASE_DETAILS", response.text)
        self.assertNotIn("Exception(", response.text)

if __name__ == "__main__":
    unittest.main()

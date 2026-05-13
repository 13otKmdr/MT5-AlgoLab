import unittest
from unittest.mock import MagicMock, patch, AsyncMock
import sys
import os
from fastapi.testclient import TestClient

sys.path.append(os.getcwd())

from web.main import app

class TestErrorLeakage(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    @patch("web.api.results.get_results_service")
    def test_results_api_error_leakage(self, mock_get_service):
        mock_service = MagicMock()
        mock_get_service.return_value = mock_service
        mock_service.__enter__.return_value = mock_service
        mock_service.__exit__.return_value = None

        mock_service.get_strategies.side_effect = Exception("Sensitive data: SECRET_KEY=12345")

        response = self.client.get("/api/results")
        self.assertEqual(response.status_code, 500)

        self.assertNotIn("SECRET_KEY=12345", response.text)
        self.assertIn("internal error occurred", response.text.lower())

if __name__ == "__main__":
    unittest.main()

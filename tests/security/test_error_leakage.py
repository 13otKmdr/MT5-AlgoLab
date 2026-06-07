
import unittest
from unittest.mock import MagicMock, patch
import sys
import os
from fastapi.testclient import TestClient

sys.path.append(os.getcwd())

from web.main import app
from web.services.results_service import ResultsService

class TestResultsApiLeakage(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

        self.patcher = patch("web.api.results.get_results_service")
        self.mock_get_service = self.patcher.start()

        self.mock_service = MagicMock(spec=ResultsService)
        self.mock_get_service.return_value = self.mock_service

        self.mock_service.__enter__.return_value = self.mock_service
        self.mock_service.__exit__.return_value = None

    def tearDown(self):
        self.patcher.stop()

    def test_query_strategies_error_leakage(self):
        self.mock_service.get_strategies.side_effect = Exception("SENSITIVE_DB_ERROR")
        response = self.client.get("/api/results")
        self.assertEqual(response.status_code, 500)
        self.assertNotIn("SENSITIVE_DB_ERROR", response.text)

if __name__ == "__main__":
    unittest.main()

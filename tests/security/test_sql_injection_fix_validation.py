import unittest
from unittest.mock import MagicMock, patch
import sys
import os
from fastapi.testclient import TestClient

sys.path.append(os.getcwd())

from web.main import app
from web.services.results_service import ResultsService

class TestSqlInjectionFixValidation(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_order_by_sql_injection(self):
        response = self.client.get("/api/results?order_by=(SELECT 1)")
        # This currently returns 200 and defaults to 'edge_score' inside results_service.py
        # But wait, it hits the API with an invalid column. If it returns 200, it bypassed FastAPI validation.
        self.assertEqual(response.status_code, 422)

if __name__ == "__main__":
    unittest.main()

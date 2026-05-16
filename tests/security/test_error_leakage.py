import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
from web.main import app
import sys
import os

sys.path.append(os.getcwd())

client = TestClient(app)

def test_results_api_error_leakage_mitigated():
    # Patch get_results_service to raise a generic Exception
    with patch("web.api.results.get_results_service") as mock_get_service:
        # We need mock_get_service.return_value to act as a context manager and raise Exception
        class MockService:
            def __enter__(self):
                return self
            def __exit__(self, exc_type, exc_val, exc_tb):
                pass
            def get_strategies(self, *args, **kwargs):
                raise Exception("Secret Database Schema: SELECT * FROM secrets;")
            def get_summary_stats(self, *args, **kwargs):
                raise Exception("DB Connection failed for User: admin, Pass: root123")

        mock_get_service.return_value = MockService()

        response = client.get("/api/results")
        assert response.status_code == 500
        # The secret string should NOT be in the response
        assert "Secret Database Schema" not in response.text
        assert response.json()["detail"] == "An internal server error occurred while querying strategies."

        response2 = client.get("/api/results/summary")
        assert response2.status_code == 500
        assert "DB Connection failed" not in response2.text
        assert response2.json()["detail"] == "An internal server error occurred while getting summary statistics."

if __name__ == "__main__":
    pytest.main(["-v", "tests/security/test_error_leakage.py"])

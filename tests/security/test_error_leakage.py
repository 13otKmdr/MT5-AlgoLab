import pytest
from fastapi.testclient import TestClient
import sys
import os
from unittest.mock import patch

sys.path.append(os.getcwd())
from web.main import app

client = TestClient(app)

@patch("web.api.results.get_results_service")
def test_500_error_does_not_leak_exception(mock_get_service):
    # Make the service raise an exception with a sensitive message
    mock_service = mock_get_service.return_value.__enter__.return_value
    mock_service.get_strategies.side_effect = Exception("SENSITIVE_DATABASE_DETAILS_LEAKED")

    response = client.get("/api/results")

    # We expect a 500 status code
    assert response.status_code == 500

    # The sensitive detail should NOT be in the response
    assert "SENSITIVE_DATABASE_DETAILS_LEAKED" not in response.text
    assert "SENSITIVE_DATABASE_DETAILS_LEAKED" not in response.json().get("detail", "")

if __name__ == "__main__":
    pytest.main(["-v", "tests/security/test_error_leakage.py"])

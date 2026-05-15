import pytest
from fastapi.testclient import TestClient
from web.main import app
from unittest.mock import patch

client = TestClient(app)

def test_api_does_not_leak_exception_details():
    """Verify that the API returns generic error messages, not str(e)."""

    with patch("web.api.results.get_results_service") as mock_get_service:
        # Mock service to raise an exception with a sensitive detail
        mock_service = mock_get_service.return_value
        mock_service.__enter__.return_value = mock_service
        mock_service.get_strategies.side_effect = Exception("SENSITIVE_DATABASE_ERROR_123")

        response = client.get("/api/results")

        # The response should be a 500 error
        assert response.status_code == 500

        # The sensitive error detail should NOT be in the response
        assert "SENSITIVE_DATABASE_ERROR_123" not in response.text

        # The generic error detail SHOULD be in the response
        assert "An internal server error occurred" in response.text

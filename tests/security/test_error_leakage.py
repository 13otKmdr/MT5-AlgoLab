import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

from web.main import app
import web.services.strategy_builder

client = TestClient(app)

def test_api_does_not_leak_exception_details():
    with patch('web.services.strategy_builder.StrategyBuilderService.get_indicators') as mock_get:
        # Simulate an internal server error containing sensitive information
        mock_get.side_effect = Exception("Sensitive database credential: db_pass_12345")

        response = client.get("/api/strategy/indicators")

        assert response.status_code == 500
        # The response should NOT contain the sensitive string
        assert "db_pass_12345" not in response.json().get("detail", "")
        # The response should return a generic message
        assert "An internal server error occurred" in response.json().get("detail", "")

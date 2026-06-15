import pytest
from fastapi.testclient import TestClient
from web.main import app

client = TestClient(app)

def test_discovery_launch_error_leakage():
    from unittest.mock import patch
    with patch('web.api.discovery.get_discovery_runner') as mock_runner:
        mock_runner.return_value.start_discovery.side_effect = Exception("Super secret database error: user='admin' password='123'")

        response = client.post("/api/discovery/launch", json={"timeframe": "H1", "category": "crypto"})
        assert response.status_code == 500
        assert "Super secret database error" not in response.json()["detail"]
        assert response.json()["detail"] == "An internal server error occurred."

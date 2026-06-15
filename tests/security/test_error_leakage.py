import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock

# Absolute import using PYTHONPATH=. approach
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from web.main import app
from web.api.discovery import get_discovery_runner

client = TestClient(app)

def test_discovery_launch_error_leakage():
    # Mock to throw an exception with sensitive info
    with patch('web.api.discovery.get_discovery_runner') as mock_get_runner:
        mock_runner = MagicMock()
        # Make start_discovery async mock raise an exception
        from unittest.mock import AsyncMock
        mock_runner.start_discovery = AsyncMock(side_effect=Exception("SENSITIVE_DB_PASSWORD_1234"))
        mock_get_runner.return_value = mock_runner

        response = client.post("/api/discovery/launch", json={"category": "crypto", "timeframe": "H1"})

        assert response.status_code == 500
        # Ensure the generic message is present, not the sensitive info
        assert "An internal server error occurred while launching discovery." in response.text
        assert "SENSITIVE_DB_PASSWORD_1234" not in response.text

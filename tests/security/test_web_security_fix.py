
import pytest
from fastapi.testclient import TestClient
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../../")))

from web.main import app

client = TestClient(app)

def test_cors_blocks_evil_origin():
    """Verify that CORS blocks unauthorized origins."""
    # Simulating a request from an evil origin
    response = client.get("/", headers={"Origin": "http://evil.com"})

    # If permissive, it returns '*' or 'http://evil.com'
    allow_origin = response.headers.get("access-control-allow-origin")
    print(f"\nOrigin: http://evil.com -> Access-Control-Allow-Origin: {allow_origin}")

    # We want it to NOT return '*' or 'http://evil.com'
    # If not allowed, the header should be missing or not match the origin
    assert allow_origin != "*", "CORS is allowing all origins (*)"
    assert allow_origin != "http://evil.com", "CORS is allowing evil origin"

def test_input_validation_rejects_bad_symbol():
    """Verify that invalid symbols are rejected."""
    payload = {
        "symbol": "INVALID/SYMBOL", # Contains / which is bad
        "timeframe": "H1"
    }
    response = client.post("/api/discovery/launch", json=payload)
    print(f"\nPayload: {payload} -> Status: {response.status_code}")

    # Should be 422 Unprocessable Entity due to validation error
    assert response.status_code == 422, "Input validation failed to reject invalid symbol"

def test_input_validation_rejects_bad_category():
    """Verify that invalid categories are rejected."""
    payload = {
        "category": "invalid_category_name",
        "timeframe": "H1"
    }
    response = client.post("/api/discovery/launch", json=payload)
    print(f"\nPayload: {payload} -> Status: {response.status_code}")

    # Should be 422 Unprocessable Entity due to validation error
    assert response.status_code == 422, "Input validation failed to reject invalid category"

def test_input_validation_accepts_valid_symbol():
    """Verify that valid symbols are accepted."""
    # We need to mock the runner to avoid actually starting a process
    # But for input validation check, we might hit the runner first?
    # No, validation happens at Pydantic layer before function body.
    # However, if validation passes, it calls runner.start_discovery
    # which calls subprocess. This might be slow or fail.
    # We can mock get_discovery_runner.

    from unittest.mock import MagicMock, AsyncMock, patch

    with patch("web.api.discovery.get_discovery_runner") as mock_runner_getter:
        mock_runner = MagicMock()
        mock_runner.start_discovery = AsyncMock(return_value="mock_run_id")
        mock_runner_getter.return_value = mock_runner

        payload = {
            "symbol": "EURUSD",
            "timeframe": "H1"
        }
        response = client.post("/api/discovery/launch", json=payload)
        assert response.status_code == 202

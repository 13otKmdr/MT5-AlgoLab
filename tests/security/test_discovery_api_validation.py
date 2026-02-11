
import pytest
from fastapi.testclient import TestClient
from web.main import app

client = TestClient(app)

def test_launch_discovery_invalid_category():
    """Test that invalid category is rejected"""
    response = client.post("/api/discovery/launch", json={
        "category": "invalid_category_name_that_should_not_exist",
        "timeframe": "H1"
    })
    # Currently this passes validation (returns 202) or fails later (500)
    # We want it to fail validation (422 or 400)
    assert response.status_code in [400, 422]

def test_launch_discovery_invalid_symbol_chars():
    """Test that symbol with special characters is rejected"""
    response = client.post("/api/discovery/launch", json={
        "symbol": "EURUSD; DROP TABLE users;",
        "timeframe": "H1"
    })
    assert response.status_code in [400, 422]

def test_launch_discovery_symbol_too_long():
    """Test that symbol that is too long is rejected"""
    response = client.post("/api/discovery/launch", json={
        "symbol": "A" * 100,
        "timeframe": "H1"
    })
    assert response.status_code in [400, 422]

def test_launch_discovery_invalid_timeframe():
    """Test that invalid timeframe is rejected"""
    response = client.post("/api/discovery/launch", json={
        "category": "crypto",
        "timeframe": "INVALID_TIMEFRAME"
    })
    assert response.status_code in [400, 422]

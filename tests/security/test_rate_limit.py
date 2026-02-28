import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from web.middleware.rate_limit import RateLimitMiddleware
import time

def test_rate_limit_middleware():
    app = FastAPI()
    # Configure low limits for testing
    app.add_middleware(RateLimitMiddleware, max_requests=2, window_seconds=1)

    @app.post("/api/discovery/launch")
    async def launch():
        return {"status": "ok"}

    @app.get("/api/other")
    async def other():
        return {"status": "ok"}

    client = TestClient(app)

    # First request - should pass
    resp = client.post("/api/discovery/launch")
    assert resp.status_code == 200

    # Second request - should pass
    resp = client.post("/api/discovery/launch")
    assert resp.status_code == 200

    # Third request - should be rate limited
    resp = client.post("/api/discovery/launch")
    assert resp.status_code == 429
    assert "Too many requests" in resp.json()["detail"]

    # Other paths shouldn't be rate limited
    resp = client.get("/api/other")
    assert resp.status_code == 200
    resp = client.get("/api/other")
    assert resp.status_code == 200
    resp = client.get("/api/other")
    assert resp.status_code == 200

    # Wait for window to pass
    time.sleep(1.1)

    # Should work again
    resp = client.post("/api/discovery/launch")
    assert resp.status_code == 200

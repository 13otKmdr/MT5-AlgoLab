import pytest
from fastapi.testclient import TestClient
from web.main import app

client = TestClient(app)

def test_security_headers_present():
    """Verify that security headers are present in the response."""
    response = client.get("/")
    assert response.status_code == 200

    headers = response.headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["X-XSS-Protection"] == "1; mode=block"
    assert headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert "Content-Security-Policy" in headers

    csp = headers["Content-Security-Policy"]
    assert "default-src 'self'" in csp
    assert "script-src 'self' 'unsafe-inline'" in csp

def test_cors_headers_allowed_origin():
    """Verify CORS headers for allowed origin."""
    origin = "http://localhost:8000"
    response = client.get("/", headers={"Origin": origin})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin

def test_cors_headers_disallowed_origin():
    """Verify CORS headers for disallowed origin."""
    origin = "http://evil.com"
    response = client.get("/", headers={"Origin": origin})
    assert response.status_code == 200
    # Starlette/FastAPI CORS middleware does not add Access-Control-Allow-Origin if origin is not allowed
    assert "access-control-allow-origin" not in response.headers

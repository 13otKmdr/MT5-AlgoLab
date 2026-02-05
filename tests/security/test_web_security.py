import os
import pytest
from fastapi.testclient import TestClient
from web.main import app

client = TestClient(app)

def test_security_headers_present():
    """Verify that security headers are added to responses."""
    response = client.get("/health")
    assert response.status_code == 200

    headers = response.headers
    assert headers.get("X-Frame-Options") == "DENY"
    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert headers.get("X-XSS-Protection") == "1; mode=block"
    assert headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "Content-Security-Policy" in headers
    assert "default-src 'self'" in headers["Content-Security-Policy"]

def test_cors_restriction():
    """Verify that CORS restricts origins based on configuration."""
    # Test allowed origin (default localhost:8000)
    response = client.get(
        "/health",
        headers={"Origin": "http://localhost:8000"}
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:8000"

    # Test disallowed origin
    response = client.get(
        "/health",
        headers={"Origin": "http://evil.com"}
    )
    assert response.status_code == 200
    # Should NOT have the allow-origin header matching the evil origin
    # (FastAPI/Starlette implementation typically omits the header or doesn't echo it back)
    assert response.headers.get("access-control-allow-origin") != "http://evil.com"

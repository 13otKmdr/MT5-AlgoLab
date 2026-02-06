"""
Security tests for web interface.
Verifies CORS configuration and Security Headers.
"""
import pytest
from fastapi.testclient import TestClient
import os

# Set environment variables for testing before importing app
# Note: This might not work if app is already imported elsewhere,
# but in a fresh pytest run it should be fine.
os.environ["ALLOWED_ORIGINS"] = "http://localhost:3000,http://trusted.com"

from web.main import app

client = TestClient(app)

def test_security_headers_present():
    """Verify that security headers are present in responses."""
    # Test on root endpoint
    response = client.get("/")
    assert response.status_code == 200

    headers = response.headers
    assert headers.get("X-Content-Type-Options") == "nosniff"
    assert headers.get("X-Frame-Options") == "DENY"
    assert headers.get("X-XSS-Protection") == "1; mode=block"
    assert headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "Content-Security-Policy" in headers
    assert "default-src 'self'" in headers["Content-Security-Policy"]
    assert "Strict-Transport-Security" in headers

def test_cors_allowed_origin():
    """Verify CORS headers for allowed origin."""
    origin = "http://localhost:3000"
    headers = {
        "Origin": origin,
        "Access-Control-Request-Method": "GET"
    }
    response = client.options("/", headers=headers)
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == origin

def test_cors_another_allowed_origin():
    """Verify CORS headers for another allowed origin."""
    origin = "http://trusted.com"
    headers = {
        "Origin": origin,
        "Access-Control-Request-Method": "GET"
    }
    response = client.options("/", headers=headers)
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == origin

def test_cors_disallowed_origin():
    """Verify CORS headers are absent for disallowed origin."""
    origin = "http://evil.com"
    headers = {
        "Origin": origin,
        "Access-Control-Request-Method": "GET"
    }
    response = client.options("/", headers=headers)

    # Standard CORSMiddleware behavior: do not reflect origin if not allowed
    allow_origin = response.headers.get("access-control-allow-origin")
    assert allow_origin != origin
    assert allow_origin != "*"

import os
import sys
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch
from importlib import reload

def get_client_with_env(env_vars):
    """
    Helper to reload web.main with specific environment variables
    and return a TestClient.
    """
    # We patch os.environ for the duration of the reload
    with patch.dict(os.environ, env_vars):
        if 'web.main' in sys.modules:
            import web.main
            reload(web.main)
        else:
            import web.main

        return TestClient(web.main.app)

def test_cors_default_secure():
    """
    Test that default configuration blocks external origins
    but allows localhost and common frontend ports.
    """
    # Ensure ALLOWED_ORIGINS is NOT set
    env = os.environ.copy()
    if "ALLOWED_ORIGINS" in env:
        del env["ALLOWED_ORIGINS"]

    client = get_client_with_env(env)

    # 1. Test allowed origin (localhost backend)
    response = client.options("/health", headers={
        "Origin": "http://localhost:8000",
        "Access-Control-Request-Method": "GET"
    })
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:8000"

    # 2. Test allowed origin (Vite frontend)
    response = client.options("/health", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "GET"
    })
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"

    # 3. Test disallowed origin
    response = client.options("/health", headers={
        "Origin": "http://evil.com",
        "Access-Control-Request-Method": "GET"
    })
    # When origin is not allowed, Starlette's CORSMiddleware does not send Access-Control-Allow-Origin header
    allow_origin = response.headers.get("access-control-allow-origin")
    assert allow_origin is None or allow_origin != "http://evil.com"
    assert allow_origin != "*"

def test_cors_custom_env():
    """
    Test that we can configure allowed origins via environment variable.
    """
    custom_origin = "https://my-trusted-site.com"
    env = os.environ.copy()
    env["ALLOWED_ORIGINS"] = custom_origin

    client = get_client_with_env(env)

    # 1. Test custom allowed origin
    response = client.options("/health", headers={
        "Origin": custom_origin,
        "Access-Control-Request-Method": "GET"
    })
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == custom_origin

    # 2. Test localhost (should be blocked if not in list)
    # Our implementation REPLACES the list.
    response = client.options("/health", headers={
        "Origin": "http://localhost:8000",
        "Access-Control-Request-Method": "GET"
    })
    allow_origin = response.headers.get("access-control-allow-origin")
    assert allow_origin != "http://localhost:8000"

def test_cors_multiple_origins():
    """
    Test multiple origins in env var.
    """
    origins = "https://site1.com, https://site2.com"
    env = os.environ.copy()
    env["ALLOWED_ORIGINS"] = origins

    client = get_client_with_env(env)

    # Site 1
    response = client.options("/health", headers={
        "Origin": "https://site1.com",
        "Access-Control-Request-Method": "GET"
    })
    assert response.headers.get("access-control-allow-origin") == "https://site1.com"

    # Site 2
    response = client.options("/health", headers={
        "Origin": "https://site2.com",
        "Access-Control-Request-Method": "GET"
    })
    assert response.headers.get("access-control-allow-origin") == "https://site2.com"

    # Evil site
    response = client.options("/health", headers={
        "Origin": "https://evil.com",
        "Access-Control-Request-Method": "GET"
    })
    assert response.headers.get("access-control-allow-origin") is None

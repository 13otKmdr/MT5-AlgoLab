import pytest
from fastapi.middleware.cors import CORSMiddleware
import os
import importlib
import web.main
from unittest.mock import patch

def test_cors_configuration_is_secure():
    """
    Test that the CORS configuration is not overly permissive.

    Vulnerability: allow_origins=["*"] with allow_credentials=True allows any site
    to make authenticated requests to the API.
    """
    # Ensure we are testing the current state
    importlib.reload(web.main)
    app = web.main.app

    # Find CORSMiddleware
    cors_middleware = None
    for middleware in app.user_middleware:
        if middleware.cls == CORSMiddleware:
            cors_middleware = middleware
            break

    assert cors_middleware is not None, "CORSMiddleware not found in app"

    # Starlette Middleware object stores arguments in kwargs
    options = cors_middleware.kwargs

    # Check for the vulnerability
    allow_origins = options.get('allow_origins')
    allow_credentials = options.get('allow_credentials')

    # If allow_credentials is True, allow_origins MUST NOT be ["*"]
    if allow_credentials:
        assert allow_origins != ["*"], (
            "Security Vulnerability: CORS configured with allow_origins=['*'] "
            "and allow_credentials=True. This allows any website to make "
            "authenticated requests to the API."
        )

def test_cors_environment_configuration():
    """
    Test that CORS origins can be configured via environment variable.
    """
    # Mock environment variable using patch.dict to ensure cleanup
    test_origins = "http://example.com,http://test.com"
    with patch.dict(os.environ, {"ALLOWED_ORIGINS": test_origins}):
        # Reload module to pick up environment variable
        importlib.reload(web.main)
        app = web.main.app

        # Find CORSMiddleware
        cors_middleware = None
        for middleware in app.user_middleware:
            if middleware.cls == CORSMiddleware:
                cors_middleware = middleware
                break

        assert cors_middleware is not None
        options = cors_middleware.kwargs

        # Verify origins are set correctly
        expected_origins = ["http://example.com", "http://test.com"]
        actual_origins = options.get('allow_origins')

        # Sort to avoid order issues
        assert sorted(actual_origins) == sorted(expected_origins), \
            f"Expected origins {expected_origins}, but got {actual_origins}"

    # Verify environment is clean (though patch.dict handles this)
    assert "ALLOWED_ORIGINS" not in os.environ

    # Reload original module to restore state for other tests
    importlib.reload(web.main)

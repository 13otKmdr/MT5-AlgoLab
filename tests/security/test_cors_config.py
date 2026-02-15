import pytest
from fastapi.middleware.cors import CORSMiddleware
from web.main import app

def test_cors_configuration_is_secure():
    """
    Verify that CORS is not configured too permissively.
    Specifically, allow_origins=["*"] should not be used with allow_credentials=True.
    """
    cors_middleware = None
    for middleware in app.user_middleware:
        if middleware.cls == CORSMiddleware:
            cors_middleware = middleware
            break

    assert cors_middleware is not None, "CORSMiddleware should be present"

    # Inspect the options passed to the middleware
    # Use kwargs to access the configuration
    options = cors_middleware.kwargs

    allow_origins = options.get("allow_origins", [])
    allow_credentials = options.get("allow_credentials", False)

    # Check for insecure configuration: Wildcard origin with credentials
    is_insecure = (
        "*" in allow_origins and
        allow_credentials is True
    )

    assert not is_insecure, (
        "CORS configuration is insecure: allow_origins=['*'] is used with allow_credentials=True. "
        "This allows any website to make authenticated requests to the API."
    )

    # Also verifying that we are not using wildcard origin at all if we can help it,
    # but the critical check is the combination with credentials.
    # For this specific fix, we want to ensure we are using specific origins.
    assert "*" not in allow_origins, "Should define specific allowed origins, not wildcard '*'"

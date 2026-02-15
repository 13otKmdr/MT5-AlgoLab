import pytest
from fastapi.middleware.cors import CORSMiddleware
from web.main import app

def test_cors_configuration_is_secure():
    """
    Verify that the CORS configuration is not overly permissive.
    Critical Check:
    1. allow_origins should NOT be ["*"]
    2. If allow_origins is ["*"], allow_credentials MUST be False.
    """

    cors_middleware = None
    for middleware in app.user_middleware:
        if middleware.cls == CORSMiddleware:
            cors_middleware = middleware
            break

    assert cors_middleware is not None, "CORSMiddleware not found in application middleware"

    # Extract options
    # Starlette/FastAPI Middleware objects store configuration in kwargs
    options = cors_middleware.kwargs
    allow_origins = options.get("allow_origins", [])
    allow_credentials = options.get("allow_credentials", False)

    # Check for insecure configuration: allow_origins=["*"] AND allow_credentials=True
    is_insecure = (allow_origins == ["*"] or "*" in allow_origins) and allow_credentials

    assert not is_insecure, (
        "CRITICAL SECURITY VULNERABILITY: "
        "CORS is configured with allow_origins=['*'] AND allow_credentials=True. "
        "This allows any website to make authenticated requests to the API."
    )

    # Additionally, we generally want to avoid allow_origins=["*"] even without credentials
    # for a production-ready app, but the combination with credentials is the critical flaw.
    # We will strictly enforce that allow_origins is NOT ["*"]
    assert allow_origins != ["*"] and "*" not in allow_origins, (
        "CORS allow_origins is set to wildcard ['*']. "
        "It should be restricted to specific trusted domains."
    )

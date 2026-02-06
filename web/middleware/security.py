"""
Security Headers Middleware
Adds security-related headers to all HTTP responses.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware that adds security headers to all responses.

    Headers added:
    - X-Content-Type-Options: nosniff
    - X-Frame-Options: DENY
    - X-XSS-Protection: 1; mode=block
    - Referrer-Policy: strict-origin-when-cross-origin
    - Content-Security-Policy: default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline';
    - Strict-Transport-Security: max-age=31536000; includeSubDomains (for HTTPS)
    """

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Content Security Policy (adjust as needed for frontend requirements)
        # Using 'unsafe-inline' for styles/scripts as this is a common requirement for many frameworks,
        # but in a stricter environment, this should be replaced with nonces or hashes.
        csp = (
            "default-src 'self'; "
            "img-src 'self' data:; "
            "style-src 'self' 'unsafe-inline'; "
            "script-src 'self' 'unsafe-inline'; "
            "object-src 'none'; "
            "base-uri 'self';"
        )
        response.headers["Content-Security-Policy"] = csp

        # HSTS (Strict-Transport-Security) - relevant if running behind HTTPS proxy or directly
        # We can add it unconditionally as it is ignored on HTTP (usually), but good practice for production.
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"

        return response

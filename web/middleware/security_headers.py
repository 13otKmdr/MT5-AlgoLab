"""
Security Headers Middleware

Adds strict security headers to all responses to protect against common web vulnerabilities.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
from fastapi import Request


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Middleware that adds security headers to every response.

    Headers added:
    - X-Frame-Options: DENY (prevents clickjacking)
    - X-Content-Type-Options: nosniff (prevents MIME type sniffing)
    - X-XSS-Protection: 1; mode=block (enables browser XSS filtering)
    - Referrer-Policy: strict-origin-when-cross-origin (protects referrer data)
    - Content-Security-Policy: Default strict policy (prevents XSS/Injection)
    """

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Prevent Clickjacking
        response.headers["X-Frame-Options"] = "DENY"

        # Prevent MIME type sniffing
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Enable XSS protection in legacy browsers
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Control information sent in Referer header
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Content Security Policy (Basic restrictive policy)
        # Allow scripts/styles from self and inline (often needed for simple apps)
        # In production, 'unsafe-inline' should ideally be removed and replaced with nonces/hashes
        csp_policy = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data:; "
            "font-src 'self'; "
            "frame-ancestors 'none';"
        )
        response.headers["Content-Security-Policy"] = csp_policy

        return response

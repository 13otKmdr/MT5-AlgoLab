
import time
from typing import Dict, Tuple, List
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.status import HTTP_429_TOO_MANY_REQUESTS
import logging

logger = logging.getLogger("RateLimitMiddleware")

class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple fixed-window rate limiting for specific endpoints."""

    def __init__(self, app, limit: int = 10, window: int = 60, protected_routes: List[str] = None):
        super().__init__(app)
        self.limit = limit
        self.window = window
        self.protected_routes = protected_routes or ["/api/discovery/launch", "/api/strategy/backtest"]
        self.request_counts: Dict[str, Tuple[float, int]] = {}

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint):
        if not any(request.url.path.startswith(route) for route in self.protected_routes):
            return await call_next(request)

        # Get client IP (prefer X-Forwarded-For if available, else client.host)
        forwarded = request.headers.get("X-Forwarded-For")
        client_ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else "unknown")

        now = time.time()
        self._cleanup(now) # Prevent memory leak

        if self._is_rate_limited(client_ip, now):
            logger.warning(f"Rate limit exceeded for IP {client_ip} on {request.url.path}")
            return JSONResponse({"detail": "Too many requests."}, status_code=HTTP_429_TOO_MANY_REQUESTS)

        return await call_next(request)

    def _is_rate_limited(self, ip: str, now: float) -> bool:
        start_time, count = self.request_counts.get(ip, (now, 0))
        if now - start_time > self.window:
            start_time, count = now, 0

        if count >= self.limit:
            return True

        self.request_counts[ip] = (start_time, count + 1)
        return False

    def _cleanup(self, now: float):
        """Remove expired entries to prevent memory leaks."""
        if len(self.request_counts) > 1000: # Simple threshold
            expired = [ip for ip, (start, _) in self.request_counts.items() if now - start > self.window]
            for ip in expired:
                del self.request_counts[ip]

from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
import time
from collections import defaultdict, deque
import logging

logger = logging.getLogger(__name__)

class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_requests: int = 10, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        # Dictionary of IP -> deque of timestamps
        self.requests = defaultdict(deque)

    def _get_client_ip(self, request: Request) -> str:
        """Get the real client IP, considering potential proxies."""
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip.strip()
        return request.client.host if request.client else "unknown"

    def _cleanup_old_requests(self, now: float):
        """Periodically clean up old IPs to prevent memory leaks."""
        # Clean up IPs that have no recent requests
        stale_ips = []
        for ip, history in self.requests.items():
            while history and history[0] < now - self.window_seconds:
                history.popleft()
            if not history:
                stale_ips.append(ip)

        for ip in stale_ips:
            del self.requests[ip]

    async def dispatch(self, request: Request, call_next):
        # We only rate limit specific sensitive paths
        path = request.url.path
        if path not in ["/api/discovery/launch", "/api/strategy/backtest"]:
            return await call_next(request)

        client_ip = self._get_client_ip(request)
        now = time.time()

        # Clean up old requests for this IP specifically,
        # but also occasionally clean up the whole dictionary
        history = self.requests[client_ip]
        while history and history[0] < now - self.window_seconds:
            history.popleft()

        # Do a full cleanup occasionally (e.g., every ~100 requests to these endpoints)
        # We can just rely on the size of the dictionary as a heuristic
        if len(self.requests) > 1000:
            self._cleanup_old_requests(now)

        # Check limit
        if len(history) >= self.max_requests:
            logger.warning(f"Rate limit exceeded for {client_ip} on {path}")
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"detail": "Too many requests. Please try again later."},
                headers={"Retry-After": str(self.window_seconds)}
            )

        # Record request
        history.append(now)

        return await call_next(request)

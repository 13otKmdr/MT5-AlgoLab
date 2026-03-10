
import time
import logging
from collections import defaultdict, deque
from typing import Dict, Deque

from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp

logger = logging.getLogger("RateLimitMiddleware")

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware to limit request rates for sensitive endpoints.

    Protects against DoS and abuse by limiting requests per IP address
    for specific paths.

    Note: This implementation stores state in-memory (per process).
    In a multi-worker environment (e.g., Gunicorn with -w 4), the limit
    will be multiplied by the number of workers. For strict global limits,
    use an external store like Redis.

    Current limits:
    - /api/discovery/launch: 10 requests per 60 seconds
    - /api/strategy/backtest: 10 requests per 60 seconds
    """

    def __init__(self, app: ASGIApp):
        super().__init__(app)
        # Store request timestamps per IP per endpoint
        # Structure: {endpoint: {ip_address: deque([timestamp1, timestamp2, ...])}}
        self.request_history: Dict[str, Dict[str, Deque[float]]] = defaultdict(lambda: defaultdict(deque))

        # Configuration: {path_prefix: (limit, window_seconds)}
        self.limits = {
            "/api/discovery/launch": (10, 60),
            "/api/strategy/backtest": (10, 60),
        }

        # Cleanup counter to prevent memory leaks
        self.request_count = 0
        self.cleanup_interval = 1000  # Cleanup every 1000 requests

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint):
        path = request.url.path

        # Check if path is rate limited
        matched_limit = None
        limit_key = None

        for protected_path, limit_config in self.limits.items():
            if path.startswith(protected_path):
                matched_limit = limit_config
                limit_key = protected_path
                break

        if matched_limit:
            limit, window = matched_limit
            client_ip = request.client.host if request.client else "unknown"

            # Get history for this IP on this endpoint
            history = self.request_history[limit_key][client_ip]
            now = time.time()

            # Remove old requests outside the window
            while history and history[0] < now - window:
                history.popleft()

            # Check limit
            if len(history) >= limit:
                logger.warning(f"Rate limit exceeded for {client_ip} on {path}")
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": "Too many requests. Please try again later.",
                        "retry_after": int(window - (now - history[0])) if history else window
                    }
                )

            # Record new request
            history.append(now)

            # Periodic cleanup
            self.request_count += 1
            if self.request_count >= self.cleanup_interval:
                self._cleanup_history()
                self.request_count = 0

        return await call_next(request)

    def _cleanup_history(self):
        """Remove empty entries and old timestamps to prevent memory leaks."""
        now = time.time()
        for endpoint, ip_history in self.request_history.items():
            # Get window for this endpoint
            _, window = self.limits.get(endpoint, (10, 60))

            # Identify IPs to remove
            ips_to_remove = []
            for ip, history in ip_history.items():
                # Remove expired
                while history and history[0] < now - window:
                    history.popleft()

                # Mark for deletion if empty
                if not history:
                    ips_to_remove.append(ip)

            # Remove empty IPs
            for ip in ips_to_remove:
                del ip_history[ip]

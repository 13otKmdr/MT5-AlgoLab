import time
import logging
from collections import deque
from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint

logger = logging.getLogger("RateLimitMiddleware")

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware to limit the number of requests to sensitive endpoints from a single IP.
    """
    def __init__(self, app):
        super().__init__(app)
        # Limit paths
        self.sensitive_paths = {
            "/api/discovery/launch",
            "/api/strategy/backtest"
        }
        self.rate_limit = 10  # 10 requests
        self.window_seconds = 60  # per 60 seconds
        self.ip_requests = {}

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint):
        # Check if the request is to a sensitive path
        if request.url.path in self.sensitive_paths:
            # Determine client IP using X-Forwarded-For if behind a proxy
            forwarded = request.headers.get("X-Forwarded-For")
            if forwarded:
                client_ip = forwarded.split(",")[0].strip()
            else:
                client_ip = request.client.host if request.client else "unknown"

            current_time = time.time()

            if client_ip not in self.ip_requests:
                self.ip_requests[client_ip] = deque(maxlen=self.rate_limit)

            requests_deque = self.ip_requests[client_ip]

            # Remove timestamps outside the sliding window
            while requests_deque and current_time - requests_deque[0] > self.window_seconds:
                requests_deque.popleft()

            # If the deque is full (i.e. reaches rate limit within the window)
            if len(requests_deque) >= self.rate_limit:
                logger.warning(f"Rate limit exceeded for IP {client_ip} on {request.url.path}")
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Too many requests. Please try again later."}
                )

            # Record the new request timestamp
            requests_deque.append(current_time)

            # Clean up old IPs to prevent memory leaks
            if len(self.ip_requests) > 10000:
                # Basic cleanup: remove any IP with an empty deque
                stale_ips = [ip for ip, q in self.ip_requests.items() if not q or current_time - q[-1] > self.window_seconds]
                for ip in stale_ips:
                    del self.ip_requests[ip]

        response = await call_next(request)
        return response

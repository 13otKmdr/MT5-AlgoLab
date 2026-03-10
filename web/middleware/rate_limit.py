from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import JSONResponse
import time
from collections import deque

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Middleware to rate limit requests to sensitive endpoints.
    Allows 10 requests per 60 seconds per IP.
    """
    def __init__(self, app):
        super().__init__(app)
        self.limits = {}
        self.limit_count = 10
        self.limit_window = 60
        self.sensitive_endpoints = {"/api/discovery/launch", "/api/strategy/backtest"}

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint):
        path = request.url.path
        if path in self.sensitive_endpoints:
            # Get real IP, using X-Forwarded-For if available
            forwarded = request.headers.get("X-Forwarded-For")
            if forwarded:
                client_ip = forwarded.split(",")[0].strip()
            else:
                client_ip = request.client.host if request.client else "unknown"

            current_time = time.time()
            if client_ip not in self.limits:
                self.limits[client_ip] = deque(maxlen=self.limit_count)

            # Clean up old timestamps
            while self.limits[client_ip] and current_time - self.limits[client_ip][0] >= self.limit_window:
                self.limits[client_ip].popleft()

            if len(self.limits[client_ip]) >= self.limit_count:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too Many Requests"}
                )

            self.limits[client_ip].append(current_time)

        response = await call_next(request)
        return response

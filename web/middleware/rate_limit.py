import time
import logging
from collections import deque
from fastapi import Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("RateLimitMiddleware")

class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    In-memory rate limiter using a sliding window.
    Protects sensitive endpoints like /api/discovery/launch and /api/strategy/backtest
    from DoS attacks.
    """
    def __init__(self, app):
        super().__init__(app)
        # Limit: 10 requests per 60 seconds per IP
        self.rate_limit = 10
        self.window_size = 60
        # Store access times per IP: { "ip_address": deque([time1, time2, ...]) }
        self.access_records = {}

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # Only apply rate limiting to sensitive endpoints
        if path in ["/api/discovery/launch", "/api/strategy/backtest"]:
            # Do NOT use X-Forwarded-For for rate limiting as it can be easily spoofed
            # by clients to bypass the limit or cause memory exhaustion DoS.
            # Only trust the actual remote host IP.
            # If behind a proxy, proper rate limiting should be done at the proxy level
            # (e.g., Nginx, HAProxy, AWS WAF), or we must strictly validate trusted proxies.
            client_ip = request.client.host if request.client else "unknown"

            current_time = time.time()

            # Prevent memory exhaustion by limiting the number of tracked IPs
            if len(self.access_records) > 10000:
                # Cleanup old records
                keys_to_delete = []
                for ip, records in self.access_records.items():
                    if not records or records[-1] < current_time - self.window_size:
                        keys_to_delete.append(ip)
                for ip in keys_to_delete:
                    del self.access_records[ip]

                # If still too large, log warning and clear to prevent OOM
                if len(self.access_records) > 10000:
                    logger.warning("Rate limit access records grew too large, clearing to prevent OOM")
                    self.access_records.clear()

            if client_ip not in self.access_records:
                self.access_records[client_ip] = deque()

            records = self.access_records[client_ip]

            # Remove records older than the window size
            while records and records[0] <= current_time - self.window_size:
                records.popleft()

            # Check if limit exceeded
            if len(records) >= self.rate_limit:
                logger.warning(f"Rate limit exceeded for IP: {client_ip} on {path}")
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={"detail": "Too many requests. Please try again later."}
                )

            # Record access
            records.append(current_time)

        # Proceed with request
        response = await call_next(request)
        return response

from collections import defaultdict, deque
from time import monotonic
from threading import Lock

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from app.core.config import get_settings


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(self)"
        response.headers["Cache-Control"] = "no-store"
        return response


class AuthenticationRateLimitMiddleware(BaseHTTPMiddleware):
    WINDOW_SECONDS = 60
    MAX_REQUESTS = 10

    def __init__(self, app):
        super().__init__(app)
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    async def dispatch(self, request: Request, call_next):
        if get_settings().environment == "test":
            return await call_next(request)
        path = request.url.path
        if request.method == "POST" and path in {
            "/api/v1/auth/login",
            "/api/v1/auth/register",
            "/api/v1/auth/refresh",
        }:
            key = f"{request.client.host if request.client else 'unknown'}:{path}"
            now = monotonic()
            with self._lock:
                timestamps = self._hits[key]
                while timestamps and now - timestamps[0] >= self.WINDOW_SECONDS:
                    timestamps.popleft()
                if len(timestamps) >= self.MAX_REQUESTS:
                    retry_after = max(1, int(self.WINDOW_SECONDS - (now - timestamps[0])))
                    return JSONResponse(
                        status_code=429,
                        content={
                            "error": "rate_limited",
                            "detail": "Too many authentication attempts.",
                        },
                        headers={"Retry-After": str(retry_after)},
                    )
                timestamps.append(now)
        return await call_next(request)

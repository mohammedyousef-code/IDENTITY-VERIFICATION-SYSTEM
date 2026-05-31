from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from app.core.security import decode_token
import time
import logging

logger = logging.getLogger(__name__)

# ── Endpoints that don't need auth ────────────────────────
PUBLIC_PATHS = {
    "/",
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/v1/auth/register",
    "/v1/auth/login",
    "/v1/auth/refresh",
}


class AuthMiddleware(BaseHTTPMiddleware):
    """
    Global middleware that:
    1. Logs every request with timing
    2. Adds X-Request-ID header
    3. Optionally validates JWT for protected routes
       (main enforcement is in dependencies.py per-route)
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()
        request_id = f"{int(start * 1000)}"

        # Attach timing start
        request.state.start_time = start
        request.state.request_id = request_id

        try:
            response = await call_next(request)
        except Exception as exc:
            logger.error(f"[{request_id}] Unhandled error: {exc}")
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error", "request_id": request_id}
            )

        elapsed = round((time.perf_counter() - start) * 1000, 2)
        response.headers["X-Request-ID"]    = request_id
        response.headers["X-Response-Time"] = f"{elapsed}ms"

        logger.info(
            f"[{request_id}] {request.method} {request.url.path} "
            f"→ {response.status_code} ({elapsed}ms)"
        )
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """
    Simple in-memory sliding-window rate limiter.
    For production use Redis-based rate limiting.
    Max 100 requests per minute per IP.
    """

    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window = window_seconds
        self._store: dict[str, list[float]] = {}

    async def dispatch(self, request: Request, call_next) -> Response:
        ip = request.client.host if request.client else "unknown"
        now = time.time()
        window_start = now - self.window

        # Clean old timestamps
        timestamps = self._store.get(ip, [])
        timestamps = [t for t in timestamps if t > window_start]

        if len(timestamps) >= self.max_requests:
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please try again later."}
            )

        timestamps.append(now)
        self._store[ip] = timestamps

        return await call_next(request)
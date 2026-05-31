import time
import logging
from collections import defaultdict
from datetime import datetime, timedelta

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.core.security import decode_token

logger = logging.getLogger(__name__)

# ── In-memory rate limiter (use Redis in production) ─────────────
# Structure: { ip: [timestamp, timestamp, ...] }
_rate_store: dict[str, list[float]] = defaultdict(list)

RATE_LIMIT_REQUESTS = 100   # max requests
RATE_LIMIT_WINDOW   = 60    # per N seconds

# ── Public routes — skip auth check ───────────────────────────────
PUBLIC_PATHS = {
    "/",
    "/health",
    "/docs",
    "/redoc",
    "/openapi.json",
    "/v1/auth/login",
    "/v1/auth/register",
    "/v1/auth/refresh",
}


def _is_rate_limited(ip: str) -> bool:
    """Sliding-window rate limiter."""
    now = time.time()
    window_start = now - RATE_LIMIT_WINDOW

    # Keep only timestamps within the current window
    _rate_store[ip] = [t for t in _rate_store[ip] if t > window_start]

    if len(_rate_store[ip]) >= RATE_LIMIT_REQUESTS:
        return True

    _rate_store[ip].append(now)
    return False


class AuthMiddleware(BaseHTTPMiddleware):
    """
    Middleware responsibilities:
      1. Rate limiting per client IP.
      2. Inject request timing header (X-Process-Time).
      3. Log every request with method, path, status, and duration.
      4. Add standard security headers to every response.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        start = time.perf_counter()

        # ── Client IP ─────────────────────────────────────────────
        client_ip = (
            request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
            or (request.client.host if request.client else "unknown")
        )

        # ── Rate limiting ─────────────────────────────────────────
        if _is_rate_limited(client_ip):
            logger.warning("Rate limit exceeded for IP: %s", client_ip)
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Too many requests. Please slow down.",
                    "code": "RATE_LIMIT_EXCEEDED",
                },
                headers={"Retry-After": str(RATE_LIMIT_WINDOW)},
            )

        # ── Process request ───────────────────────────────────────
        try:
            response: Response = await call_next(request)
        except Exception as exc:
            logger.exception("Unhandled exception: %s", exc)
            return JSONResponse(
                status_code=500,
                content={"detail": "Internal server error", "code": "INTERNAL_ERROR"},
            )

        # ── Timing ────────────────────────────────────────────────
        duration_ms = int((time.perf_counter() - start) * 1000)
        response.headers["X-Process-Time"] = f"{duration_ms}ms"

        # ── Security headers ──────────────────────────────────────
        response.headers["X-Content-Type-Options"]    = "nosniff"
        response.headers["X-Frame-Options"]           = "DENY"
        response.headers["X-XSS-Protection"]          = "1; mode=block"
        response.headers["Referrer-Policy"]           = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"]        = "camera=self"  # webcam allowed only from same origin

        # ── Logging ───────────────────────────────────────────────
        logger.info(
            "%s  %s %s  →  %s  (%dms)  [%s]",
            datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            client_ip,
        )

        return response
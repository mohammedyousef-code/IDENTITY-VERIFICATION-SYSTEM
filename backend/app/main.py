import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import get_settings
from app.database import init_db
from app.api import api_router
from app.middleware.auth_middleware import AuthMiddleware

# ── Logging setup ─────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s  —  %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
logger = logging.getLogger(__name__)

settings = get_settings()


# ── Lifespan (startup / shutdown) ─────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── STARTUP ──
    logger.info("Starting up %s v%s …", settings.APP_NAME, settings.APP_VERSION)
    await init_db()
    logger.info("Database tables verified / created.")

    # Pre-warm the InsightFace model so the first request is not slow
    try:
        from app.services.face_recognition import get_face_app
        get_face_app()
        logger.info("InsightFace model loaded and ready.")
    except Exception as exc:
        logger.warning("Could not pre-load InsightFace model: %s", exc)

    yield

    # ── SHUTDOWN ──
    logger.info("Shutting down %s …", settings.APP_NAME)


# ── FastAPI application ────────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "## Identity Verification System\n\n"
        "Facial recognition authentication API built with **FastAPI**, "
        "**InsightFace (ArcFace)**, and **MySQL**.\n\n"
        "### Authentication\n"
        "All protected endpoints require an `Authorization: Bearer <access_token>` header.\n\n"
        "### Two-step login flow\n"
        "1. `POST /v1/auth/login` → receive JWT tokens\n"
        "2. `POST /v1/faces/verify` → confirm identity via face recognition\n"
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)


# ── CORS ───────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",   # React dev server (Vite)
        "http://localhost:5173",   # alternative Vite port
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Process-Time"],
)

# ── Custom middleware (rate limiting + security headers + logging) ─
app.add_middleware(AuthMiddleware)


# ── Global exception handlers ──────────────────────────────────────
@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException):
    """Return a consistent JSON envelope for all HTTP errors."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "code": _status_to_code(exc.status_code),
            "path": str(request.url.path),
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Return readable messages for Pydantic validation failures."""
    errors = []
    for error in exc.errors():
        field = " → ".join(str(loc) for loc in error["loc"])
        errors.append({"field": field, "message": error["msg"]})

    return JSONResponse(
        status_code=422,
        content={
            "detail": "Request validation failed",
            "code": "VALIDATION_ERROR",
            "errors": errors,
            "path": str(request.url.path),
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Catch-all for unexpected errors — never leak tracebacks to clients."""
    logger.exception("Unhandled exception on %s: %s", request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An unexpected error occurred. Please try again later.",
            "code": "INTERNAL_SERVER_ERROR",
            "path": str(request.url.path),
        },
    )


def _status_to_code(status: int) -> str:
    """Map HTTP status codes to application error code strings."""
    return {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        409: "CONFLICT",
        422: "UNPROCESSABLE_ENTITY",
        429: "RATE_LIMIT_EXCEEDED",
        500: "INTERNAL_SERVER_ERROR",
        503: "SERVICE_UNAVAILABLE",
    }.get(status, "HTTP_ERROR")


# ── Routers ────────────────────────────────────────────────────────
app.include_router(api_router, prefix="/v1")


# ── Health & info endpoints ────────────────────────────────────────
@app.get(
    "/",
    tags=["System"],
    summary="API root — basic info",
)
async def root():
    return {
        "name":        settings.APP_NAME,
        "version":     settings.APP_VERSION,
        "status":      "running",
        "docs":        "/docs",
        "health":      "/health",
    }


@app.get(
    "/health",
    tags=["System"],
    summary="Health check — used by Docker and load balancers",
)
async def health_check():
    """
    Returns 200 when the service is ready to handle requests.
    Checks database connectivity.
    """
    from sqlalchemy import text
    from app.database import AsyncSessionLocal

    db_status = "ok"
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
    except Exception as exc:
        logger.error("Health check — DB error: %s", exc)
        db_status = "error"

    overall = "ok" if db_status == "ok" else "degraded"

    return {
        "status":   overall,
        "database": db_status,
        "version":  settings.APP_VERSION,
    }


@app.get(
    "/info",
    tags=["System"],
    summary="Extended application info (non-sensitive)",
)
async def app_info():
    return {
        "app":              settings.APP_NAME,
        "version":          settings.APP_VERSION,
        "debug":            settings.DEBUG,
        "similarity_threshold": settings.SIMILARITY_THRESHOLD,
        "max_enroll_images":    settings.MAX_ENROLL_IMAGES,
        "access_token_ttl_min": settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    }
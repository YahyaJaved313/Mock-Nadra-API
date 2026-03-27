"""FastAPI application entry point with middleware, error handlers, and lifecycle."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy.ext.asyncio import AsyncSession

from app.api import auth, citizens, records, admin
from app.config import settings
from app.core.limiter import limiter
from app.core.redis import close_redis, init_redis
from app.database import async_session, engine
from app.models.audit import AuditLog


@asynccontextmanager
async def lifespan(app: FastAPI):
    """App startup and shutdown events."""
    # Startup
    await init_redis()
    yield
    # Shutdown
    await close_redis()
    await engine.dispose()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Mock NADRA (National Database and Registration Authority) API for Pakistan. "
        "This is a portfolio project with dummy data — not affiliated with the real NADRA."
    ),
    lifespan=lifespan,
)

# ── Middleware ────────────────────────────────────────────────────
app.state.limiter = limiter

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Audit Logging Middleware ─────────────────────────────────────
@app.middleware("http")
async def audit_logging_middleware(request: Request, call_next):
    """Log every request to the audit_logs table."""
    # Extract user info from token if available
    user_id = None
    username = None

    response = await call_next(request)

    # Log asynchronously (best-effort, don't block response)
    try:
        async with async_session() as session:
            log_entry = AuditLog(
                user_id=user_id,
                username=username,
                endpoint=str(request.url.path),
                method=request.method,
                response_status=response.status_code,
                ip_address=request.client.host if request.client else None,
            )
            session.add(log_entry)
            await session.commit()
    except Exception:
        pass  # Don't let audit logging break the API

    return response


# ── Exception Handlers ──────────────────────────────────────────
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": "Validation error", "errors": exc.errors()},
    )


@app.exception_handler(404)
async def not_found_handler(request: Request, exc):
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": "Resource not found"},
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc):
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


# ── Routes ──────────────────────────────────────────────────────
app.include_router(auth.router)
app.include_router(citizens.router)
app.include_router(records.router)
app.include_router(admin.router)


@app.get("/", tags=["Health"])
async def root():
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "operational",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "healthy"}

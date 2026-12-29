"""SimuVerse AI — FastAPI Application Entrypoint."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_v1_router
from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.core.exceptions import SimuVerseError, simuverse_exception_handler
from app.core.security import rate_limiter

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s [%(name)s] %(message)s")
logger = logging.getLogger("simuverse")

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if settings.app_env != "test":
        from scripts.seed_db import seed_database

        db = SessionLocal()
        try:
            seed_database(db)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Seed check skipped/failed: %s", exc)
        finally:
            db.close()
    yield


app = FastAPI(
    title="SimuVerse AI API",
    version="1.0.0",
    description=(
        "Autonomous Scenario Generation and Adaptive Simulation Platform powered by "
        "Google Gemini (official google-genai SDK) and 12-agent LangGraph orchestration."
    ),
    openapi_url=f"{settings.api_v1_prefix}/openapi.json",
    docs_url=f"{settings.api_v1_prefix}/docs",
    redoc_url=f"{settings.api_v1_prefix}/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    # Skip strict rate limits in automated tests or health checks
    if settings.app_env != "test" and request.url.path.startswith(settings.api_v1_prefix):
        client_ip = request.client.host if request.client else "unknown"
        allowed, retry_after = rate_limiter.allow(
            f"api:{client_ip}",
            settings.rate_limit_requests_per_minute,
            window_seconds=60,
        )
        if not allowed:
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={"error": {"code": "RATE_LIMITED", "message": f"Rate limit exceeded. Retry in {retry_after}s."}},
                headers={"Retry-After": str(retry_after)},
            )

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-SimuVerse-LLM-Mode"] = settings.llm_mode
    return response


app.add_exception_handler(SimuVerseError, simuverse_exception_handler)  # type: ignore[arg-type]
app.include_router(api_v1_router, prefix=settings.api_v1_prefix)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {
        "status": "healthy",
        "app": settings.app_name,
        "version": "1.0.0",
        "llm_mode": settings.llm_mode,
        "model": settings.gemini_model or "deterministic-demo-engine",
    }

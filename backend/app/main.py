from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api import auth, optimizer, settings as settings_router, strategy, war_room, wars
from app.core.config import get_settings
from app.core.exceptions import ClashMindError
from app.core.logging import logger
from app.db.database import engine, init_db


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    logger.info("ClashMind AI backend initialized.")
    yield


def create_app() -> FastAPI:
    cfg = get_settings()
    app = FastAPI(
        title=cfg.APP_NAME,
        version="1.0.0",
        description="ClashMind AI — War Allocation Optimizer, 6-Agent AI War Room, and Attack Strategy Planner.",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response

    @app.exception_handler(ClashMindError)
    async def domain_exception_handler(_request: Request, exc: ClashMindError):
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.code,
                "message": exc.message,
                "details": exc.details,
            },
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception):
        logger.error("Unhandled server error: %s", exc)
        return JSONResponse(
            status_code=500,
            content={
                "error": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected internal error occurred.",
            },
        )

    @app.get("/health", tags=["Health"])
    def health_check():
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {
            "status": "healthy",
            "app": cfg.APP_NAME,
            "database": "connected",
            "ai_configured": cfg.ai_configured,
        }

    app.include_router(auth.router)
    app.include_router(wars.router)
    app.include_router(optimizer.router)
    app.include_router(war_room.router)
    app.include_router(strategy.router)
    app.include_router(settings_router.router)

    return app


app = create_app()

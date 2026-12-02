"""Entry point. Nothing but wiring."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.apis.debug.router import debug_api_router
from app.apis.operational_testing.router import operational_testing_api_router
from app.apis.router import api_router
from app.config import settings
from app.core.logging import setup_logging
from app.db.session import AsyncSessionLocal, close_db, init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    logging.info("Starting %s [%s]", settings.APP_NAME, settings.ENV)
    await init_db()
    yield
    await close_db()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        debug=settings.DEBUG,
        lifespan=lifespan,
        docs_url="/docs" if settings.ENV != "production" else None,
        redoc_url="/redoc" if settings.ENV != "production" else None,
        openapi_url="/openapi.json" if settings.ENV != "production" else None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(api_router, prefix=settings.API_PREFIX)
    if settings.ENV == "development":
        app.include_router(debug_api_router, prefix="/debug")
    else:
        pass  # debug endpoints exist only in development
    if settings.OPERATIONAL_TESTING:
        app.include_router(operational_testing_api_router, prefix="/oat")
    else:
        pass  # operational testing endpoints are switched off

    @app.get("/health", tags=["Health"])
    async def health():
        db_status = "ok"
        try:
            async with AsyncSessionLocal() as session:
                await session.execute(text("SELECT 1"))
        except Exception as e:  # health must answer even when the DB is down
            logging.error("health: database check failed: %s", e)
            db_status = "down"
        return {"app": settings.APP_NAME, "version": settings.APP_VERSION, "env": settings.ENV, "db": db_status}

    @app.get("/", tags=["Health"])
    async def root():
        return {"app": settings.APP_NAME, "version": settings.APP_VERSION}

    return app


app = create_app()

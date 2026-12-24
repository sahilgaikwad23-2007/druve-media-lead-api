"""FastAPI application entry point for the Druve Media Mini Lead Management API."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError

import models  # noqa: F401
from database import Base, engine
from routes.leads import router as leads_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Ensure database tables exist on application startup."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Mini Lead Management API",
    version="1.0.0",
    description="Backend API for managing prospective client leads at Druve Media.",
    lifespan=lifespan,
)

app.include_router(leads_router)


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_exception_handler(
    request: Request,
    exc: SQLAlchemyError,
) -> JSONResponse:
    """Return a clean HTTP 500 JSON error when an unexpected database failure occurs."""
    return JSONResponse(
        status_code=500,
        content={"detail": "Database error occurred"},
    )


@app.get("/health", tags=["Health"], summary="Service health check")
def health_check() -> dict[str, str]:
    """Verify the API service is running."""
    return {"status": "ok"}

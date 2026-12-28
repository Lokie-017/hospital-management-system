from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.connection import get_db
from app.routers.auth import router as auth_router
from app.routers.patients import router as patient_router
from app.routers.doctors import router as doctors_router
from app.routers.departments import router as departments_router
from app.routers.appointments import router as appointments_router
from app.routers.medical import router as medical_router
from app.routers.admin import router as admin_router
from app.routers.beds import router as beds_router
from app.routers.billing import router as billing_router
from app.routers.inventory import router as inventory_router
from app.routers.notifications import router as notifications_router
from app.routers.emergency import router as emergency_router
from app.core.middleware import (
    AuthenticationRateLimitMiddleware,
    SecurityHeadersMiddleware,
)


configure_logging()
settings = get_settings()
settings.validate_production_secret()

allowed_origins = [
    origin.strip()
    for origin in settings.allowed_cors_origins.split(",")
    if origin.strip()
]

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    openapi_url=f"{settings.api_v1_prefix}/openapi.json",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(AuthenticationRateLimitMiddleware)


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request, exc):
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": "http_error",
            "detail": exc.detail,
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    return JSONResponse(
        status_code=422,
        content={
            "error": "validation_error",
            "detail": "Request validation failed.",
        },
    )

app.include_router(auth_router, prefix=settings.api_v1_prefix)
app.include_router(patient_router, prefix=settings.api_v1_prefix)
app.include_router(doctors_router, prefix=settings.api_v1_prefix)
app.include_router(departments_router, prefix=settings.api_v1_prefix)
app.include_router(appointments_router, prefix=settings.api_v1_prefix)
app.include_router(medical_router, prefix=settings.api_v1_prefix)
app.include_router(admin_router, prefix=settings.api_v1_prefix)
app.include_router(beds_router, prefix=settings.api_v1_prefix)
app.include_router(billing_router, prefix=settings.api_v1_prefix)
app.include_router(inventory_router, prefix=settings.api_v1_prefix)
app.include_router(notifications_router, prefix=settings.api_v1_prefix)
app.include_router(emergency_router, prefix=settings.api_v1_prefix)


@app.get("/")
def root() -> dict[str, str]:
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "documentation": f"{settings.api_v1_prefix}/docs",
    }


@app.get(f"{settings.api_v1_prefix}/health")
def health() -> dict[str, str]:
    return {"status": "healthy"}


@app.get(f"{settings.api_v1_prefix}/health/database")
def database_health(db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=503,
            detail="Database is unavailable",
        ) from exc
    return {
        "status": "healthy",
        "dialect": db.bind.dialect.name,
    }


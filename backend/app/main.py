"""FastAPI application entrypoint for st.GigHouse."""

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import (
    auth_routes,
    deliverable_routes,
    demo_routes,
    marketplace_routes,
    mediator_routes,
    student_routes,
    workflow_routes,
)
from app.core.config import get_settings
from app.core.errors import (
    AppError,
    app_error_handler,
    http_error_handler,
    unhandled_error_handler,
    validation_error_handler,
)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        description=(
            "AI-powered student earning ecosystem prototype (st.GigHouse). "
            "All accounts, employer verifications, Proof-of-Skill assessments, "
            "escrow records, and payment statuses are simulated for demo purposes."
        ),
        version="0.1.0",
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        openapi_url="/openapi.json" if settings.debug else None,
    )

    @app.middleware("http")
    async def add_security_headers(request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "camera=(), microphone=(), geolocation=()"
        )
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization"],
    )

    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(HTTPException, http_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)

    @app.get("/", tags=["Demo & Health"])
    def root():
        return {"status": "ok", "service": settings.app_name, "health": "/api/health"}

    app.include_router(auth_routes.router, prefix="/api")
    app.include_router(demo_routes.router, prefix="/api")
    app.include_router(student_routes.router, prefix="/api")
    app.include_router(marketplace_routes.router, prefix="/api")
    app.include_router(workflow_routes.router, prefix="/api")
    app.include_router(mediator_routes.router, prefix="/api")
    app.include_router(deliverable_routes.router, prefix="/api")

    return app


app = create_app()

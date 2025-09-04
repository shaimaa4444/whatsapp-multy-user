#!/usr/bin/env python3
"""
Main FastAPI application entry point
SaaS AI WhatsApp Backend
"""

import asyncio
import uvicorn
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.docs import get_swagger_ui_html, get_redoc_html
from fastapi.openapi.utils import get_openapi

from app.core import (
    settings,
    setup_logging,
    get_logger,
    init_database,
    close_database,
    init_cache,
    close_cache,
    init_events,
    close_events,
    setup_middleware,
    BaseAppException,
    map_exception_to_http
)
from app.api.v1 import api_router
from app.api.webhooks import webhook_router

# Setup logging
setup_logging()
logger = get_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager
    Handles startup and shutdown events
    """
    # Startup
    logger.info("🚀 Starting SaaS AI WhatsApp Backend...")
    
    try:
        # Initialize database
        await init_database()
        logger.info("✅ Database initialized")
        
        # Initialize cache
        await init_cache()
        logger.info("✅ Cache initialized")
        
        # Initialize events
        await init_events()
        logger.info("✅ Event system initialized")
        
        logger.info("🎉 Application startup completed successfully")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize application: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down SaaS AI WhatsApp Backend...")
    
    try:
        # Close events
        await close_events()
        logger.info("✅ Event system closed")
        
        # Close cache
        await close_cache()
        logger.info("✅ Cache closed")
        
        # Close database
        await close_database()
        logger.info("✅ Database closed")
        
        logger.info("👋 Application shutdown completed")
        
    except Exception as e:
        logger.error(f"❌ Error during shutdown: {e}")

def create_application() -> FastAPI:
    """
    Create and configure FastAPI application
    """
    app = FastAPI(
        title=settings.PROJECT_NAME,
        description="SaaS AI WhatsApp Backend - Intelligent WhatsApp automation platform",
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json" if settings.ENVIRONMENT != "production" else None,
        docs_url=None,  # We'll create custom docs
        redoc_url=None,
        lifespan=lifespan,
        debug=settings.DEBUG
    )
    
    # Setup middleware
    setup_middleware(app)
    
    # CORS middleware
    if settings.BACKEND_CORS_ORIGINS:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=[str(origin) for origin in settings.BACKEND_CORS_ORIGINS],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    
    # Trusted host middleware
    if settings.ALLOWED_HOSTS:
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.ALLOWED_HOSTS
        )
    
    # Include routers
    app.include_router(api_router, prefix=settings.API_V1_STR)
    app.include_router(webhook_router, prefix="/webhooks")
    
    # Static files (if needed)
    if settings.SERVE_STATIC_FILES:
        app.mount("/static", StaticFiles(directory="static"), name="static")

    # Custom exception handler
    @app.exception_handler(BaseAppException)
    async def custom_exception_handler(request: Request, exc: BaseAppException):
        """
        Handle custom application exceptions
        """
        http_exc = map_exception_to_http(exc)
        logger.error(
            f"Application exception: {exc.__class__.__name__}: {exc.message}",
            extra={
                "request_id": getattr(request.state, "request_id", None),
                "user_id": getattr(request.state, "user_id", None),
                "path": request.url.path,
                "method": request.method,
                "error_code": exc.error_code,
                "details": exc.details
            }
        )
        return JSONResponse(
            status_code=http_exc.status_code,
            content={
                "error": {
                    "code": exc.error_code,
                    "message": exc.message,
                    "details": exc.details,
                    "timestamp": exc.timestamp.isoformat()
                }
            }
        )
    
    # Global exception handler
    @app.exception_handler(Exception)
    async def global_exception_handler(request: Request, exc: Exception):
        """
        Handle unexpected exceptions
        """
        logger.error(
            f"Unexpected exception: {exc.__class__.__name__}: {str(exc)}",
            extra={
                "request_id": getattr(request.state, "request_id", None),
                "user_id": getattr(request.state, "user_id", None),
                "path": request.url.path,
                "method": request.method
            },
            exc_info=True
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred",
                    "details": str(exc) if settings.DEBUG else None
                }
            }
        )
    
    # Health check endpoint
    @app.get("/health")
    async def health_check():
        """
        Health check endpoint
        """
        return {
            "status": "healthy",
            "service": settings.PROJECT_NAME,
            "version": settings.VERSION,
            "environment": settings.ENVIRONMENT
        }
    
    # Custom documentation endpoints
    if settings.ENVIRONMENT != "production":
        @app.get("/docs", include_in_schema=False)
        async def custom_swagger_ui_html():
            return get_swagger_ui_html(
                openapi_url=app.openapi_url,
                title=f"{app.title} - Swagger UI",
                oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
                swagger_js_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js",
                swagger_css_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css",
            )
        
        @app.get("/redoc", include_in_schema=False)
        async def redoc_html():
            return get_redoc_html(
                openapi_url=app.openapi_url,
                title=f"{app.title} - ReDoc",
                redoc_js_url="https://cdn.jsdelivr.net/npm/redoc@2.1.0/bundles/redoc.standalone.js",
            )
    
    # Custom OpenAPI schema
    def custom_openapi():
        if app.openapi_schema:
            return app.openapi_schema
        
        openapi_schema = get_openapi(
            title=app.title,
            version=app.version,
            description=app.description,
            routes=app.routes,
        )
        
        # Add security schemes
        openapi_schema["components"]["securitySchemes"] = {
            "BearerAuth": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT"
            },
            "ApiKeyAuth": {
                "type": "apiKey",
                "in": "header",
                "name": "X-API-Key"
            }
        }
        
        app.openapi_schema = openapi_schema
        return app.openapi_schema
    
    app.openapi = custom_openapi
    
    return app


# Create the application instance
app = create_application()

if __name__ == "__main__":
    # Run the application
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info" if not settings.DEBUG else "debug",
        access_log=True,
        use_colors=True,
        loop="asyncio"
    )
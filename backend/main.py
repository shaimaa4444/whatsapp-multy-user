#!/usr/bin/env python3
"""
Main FastAPI application entry point
"""

import asyncio
import uvicorn
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.openapi.docs import get_swagger_ui_html, get_redoc_html
from fastapi.openapi.utils import get_openapi

from app.core import (
    settings,
    logger,
    init_database,
    close_database,
    init_cache,
    close_cache,
    init_event_system,
    close_event_system,
    init_file_storage,
    init_monitoring
)
from app.api import (
    api_router,
    setup_middleware,
    setup_exception_handlers
)
from app.api.webhooks import webhooks_router
from app.core.monitoring import health_check

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """
    Application lifespan manager
    Handles startup and shutdown events
    """
    # Startup
    logger.info("Starting SaaS AI WhatsApp application...")
    
    try:
        # Initialize core components
        logger.info("Initializing database...")
        await init_database()
        
        logger.info("Initializing cache...")
        await init_cache()
        
        logger.info("Initializing event system...")
        await init_event_system()
        
        logger.info("Initializing file storage...")
        await init_file_storage()
        
        logger.info("Initializing monitoring...")
        await init_monitoring()
        
        logger.info("Application startup completed successfully")
        
        yield
        
    except Exception as e:
        logger.error(f"Application startup failed: {str(e)}")
        raise
    
    finally:
        # Shutdown
        logger.info("Shutting down application...")
        
        try:
            await close_event_system()
            await close_cache()
            await close_database()
            logger.info("Application shutdown completed")
        except Exception as e:
            logger.error(f"Error during shutdown: {str(e)}")

def create_application() -> FastAPI:
    """
    Create and configure FastAPI application
    """
    
    # Create FastAPI app with lifespan
    app = FastAPI(
        title=settings.PROJECT_NAME,
        description="SaaS AI WhatsApp - Advanced WhatsApp automation platform with AI integration",
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json" if not settings.DISABLE_DOCS else None,
        docs_url=None,  # We'll handle this manually
        redoc_url=None,  # We'll handle this manually
        lifespan=lifespan,
        debug=settings.DEBUG
    )
    
    # Setup middleware
    setup_middleware(app)
    
    # Setup exception handlers
    setup_exception_handlers(app)
    
    # Include routers
    app.include_router(
        api_router,
        prefix=settings.API_V1_STR
    )
    
    app.include_router(
        webhooks_router,
        prefix="/webhooks",
        tags=["webhooks"]
    )

    # Health check endpoint
    @app.get("/health", tags=["health"])
    async def health_endpoint():
        """Health check endpoint"""
        return await health_check()
    
    # Root endpoint
    @app.get("/", tags=["root"])
    async def root():
        """Root endpoint"""
        return {
            "message": "SaaS AI WhatsApp API",
            "version": settings.VERSION,
            "status": "running",
            "docs": f"{settings.SERVER_HOST}/docs" if not settings.DISABLE_DOCS else None
        }
    
    # Custom OpenAPI schema
    def custom_openapi():
        if app.openapi_schema:
            return app.openapi_schema
        
        openapi_schema = get_openapi(
            title=settings.PROJECT_NAME,
            version=settings.VERSION,
            description="SaaS AI WhatsApp - Advanced WhatsApp automation platform with AI integration",
            routes=app.routes,
        )
        
        # Add security schemes
        openapi_schema["components"]["securitySchemes"] = {
            "HTTPBearer": {
                "type": "http",
                "scheme": "bearer",
                "bearerFormat": "JWT"
            }
        }
        
        # Add global security
        openapi_schema["security"] = [{"HTTPBearer": []}]
        
        app.openapi_schema = openapi_schema
        return app.openapi_schema
    
    app.openapi = custom_openapi

    # Custom docs endpoints (only if docs are enabled)
    if not settings.DISABLE_DOCS:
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
    
    # Mount static files (if directory exists)
    try:
        app.mount("/static", StaticFiles(directory="static"), name="static")
    except RuntimeError:
        # Static directory doesn't exist, skip mounting
        pass
    
    # Add request ID middleware
    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        import uuid
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    
    logger.info(f"FastAPI application created successfully")
    return app


# Create the application instance
app = create_application()

if __name__ == "__main__":
    # Development server
    logger.info(f"Starting development server on {settings.SERVER_HOST}:{settings.SERVER_PORT}")
    
    uvicorn.run(
        "main:app",
        host=settings.SERVER_HOST,
        port=settings.SERVER_PORT,
        reload=settings.DEBUG,
        log_level="debug" if settings.DEBUG else "info",
        access_log=True,
        use_colors=True,
        loop="asyncio"
    )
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
    map_exception_to_http,
    get_health_manager,
    get_metrics_collector,
    get_health_monitoring_service
)
from app.core.load_balancer import init_load_balancers, cleanup_load_balancers
from app.core.connection_pool import init_connection_pools, cleanup_connection_pools
from app.core.performance import init_performance_monitoring, cleanup_performance_monitoring
from app.db.indexes import create_performance_indexes, create_maintenance_task
from app.core.database_optimizer import (
    init_database_optimizer,
    cleanup_database_optimizer,
    scheduled_maintenance
)
from app.core.network_optimizer import (
    init_network_optimizer,
    cleanup_network_optimizer
)
from app.core.advanced_monitoring import init_advanced_monitoring, cleanup_advanced_monitoring
from app.core.backup_system import init_backup_system, cleanup_backup_system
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
        
        # Create performance indexes
        await create_performance_indexes()
        logger.info("✅ Performance indexes created")
        
        # Initialize connection pools
        await init_connection_pools()
        logger.info("✅ Connection pools initialized")
        
        # Initialize cache (disabled temporarily)
        # await init_cache()
        # logger.info("✅ Cache initialized")
        
        # Initialize load balancers
        await init_load_balancers()
        logger.info("✅ Load balancers initialized")
        
        # Initialize events
        await init_events()
        logger.info("✅ Event system initialized")
        
        # Initialize performance monitoring
        await init_performance_monitoring()
        logger.info("✅ Performance monitoring initialized")
        
        # Initialize database optimizer
    await init_database_optimizer()
    logger.info("✅ Database optimizer initialized")
    
    # Initialize network optimizer
    await init_network_optimizer()
    logger.info("✅ Network optimizer initialized")
    
    # Initialize advanced monitoring
        await init_advanced_monitoring()
        logger.info("✅ Advanced monitoring system initialized")
        
        # Initialize backup system
        await init_backup_system()
        logger.info("✅ Backup system initialized")
        
        # Start maintenance tasks
        await start_maintenance_tasks()
        logger.info("✅ Maintenance tasks started")
        
        # Start scheduled database maintenance
        asyncio.create_task(scheduled_maintenance())
        logger.info("✅ Scheduled database maintenance started")
        
        # Start health monitoring service
        health_service = get_health_monitoring_service()
        await health_service.start()
        logger.info("✅ Health monitoring service started")
        
        logger.info("🎉 Application startup completed successfully")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize application: {e}")
        raise
    
    yield
    
    # Shutdown
    logger.info("🛑 Shutting down SaaS AI WhatsApp Backend...")
    
    try:
        # Cleanup database optimizer
        await cleanup_database_optimizer()
        logger.info("✅ Database optimizer cleaned up")
        
        # Cleanup network optimizer
        await cleanup_network_optimizer()
        logger.info("✅ Network optimizer cleaned up")
        
        # Cleanup advanced monitoring
        await cleanup_advanced_monitoring()
        logger.info("✅ Advanced monitoring cleaned up")
        
        # Cleanup backup system
        await cleanup_backup_system()
        logger.info("✅ Backup system cleaned up")
        
        # Cleanup performance monitoring
        await cleanup_performance_monitoring()
        logger.info("✅ Performance monitoring cleaned up")
        
        # Close events
        await close_events()
        logger.info("✅ Event system closed")
        
        # Cleanup load balancers
        await cleanup_load_balancers()
        logger.info("✅ Load balancers cleaned up")
        
        # Close cache
        await close_cache()
        logger.info("✅ Cache closed")
        
        # Cleanup connection pools
        await cleanup_connection_pools()
        logger.info("✅ Connection pools cleaned up")
        
        # Stop health monitoring service
        health_service = get_health_monitoring_service()
        await health_service.stop()
        logger.info("✅ Health monitoring service stopped")
        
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
        title=settings.APP_NAME,
        description="""# SaaS AI WhatsApp Backend
        
        ## 🤖 Intelligent WhatsApp Automation Platform
        
        A comprehensive SaaS solution for WhatsApp Business automation powered by AI.
        
        ### 🚀 Key Features:
        - **User Management**: Complete user registration, authentication, and profile management
        - **WhatsApp Integration**: Seamless WhatsApp Business API integration
        - **AI Services**: Advanced AI-powered message processing and automation
        - **Subscription Management**: Flexible subscription plans and billing
        - **Analytics & Reports**: Comprehensive usage analytics and reporting
        - **Real-time Messaging**: WebSocket support for real-time communication
        
        ### 🔐 Authentication:
        - **Bearer Token**: JWT-based authentication for secure API access
        - **API Key**: Alternative API key authentication for service-to-service communication
        
        ### 📊 API Versions:
        - **v1**: Current stable API version with full feature support
        
        ### 🌍 Environment:
        - **Current**: {}
        - **Version**: {}
        """.format(settings.ENVIRONMENT, settings.VERSION),
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json" if settings.ENVIRONMENT != "production" else None,
        docs_url=None,  # We'll create custom docs
        redoc_url=None,
        lifespan=lifespan,
        debug=settings.DEBUG,
        contact={
            "name": "SaaS AI WhatsApp Support",
            "email": "support@saasaiwhatsapp.com",
            "url": "https://saasaiwhatsapp.com/support"
        },
        license_info={
            "name": "Proprietary License",
            "url": "https://saasaiwhatsapp.com/license"
        },
        servers=[
            {
                "url": "http://localhost:8000",
                "description": "Development server"
            },
            {
                "url": "https://api.saasaiwhatsapp.com",
                "description": "Production server"
            }
        ]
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
        import os
        static_dir = "static"
        if not os.path.exists(static_dir):
            os.makedirs(static_dir, exist_ok=True)
        app.mount("/static", StaticFiles(directory=static_dir), name="static")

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
    
    # Health check endpoints
    @app.get("/health")
    async def health_check():
        """
        Basic health check endpoint
        """
        return {
            "status": "healthy",
            "service": settings.APP_NAME,
            "version": settings.VERSION,
            "environment": settings.ENVIRONMENT
        }
    
    @app.get("/health/detailed")
    async def detailed_health_check():
        """
        Detailed health check with all components
        """
        health_manager = get_health_manager()
        return await health_manager.check_all()
    
    @app.get("/health/ready")
    async def readiness_check():
        """
        Kubernetes readiness probe
        """
        health_manager = get_health_manager()
        result = await health_manager.check_all()
        
        if result["status"] == "healthy":
            return {"status": "ready"}
        else:
            return JSONResponse(
                status_code=503,
                content={"status": "not ready", "details": result}
            )
    
    @app.get("/health/live")
    async def liveness_check():
        """
        Kubernetes liveness probe
        """
        return {"status": "alive"}
    
    @app.get("/metrics")
    async def metrics_endpoint():
        """
        Prometheus metrics endpoint
        """
        metrics_collector = get_metrics_collector()
        return Response(
            content=metrics_collector.generate_metrics(),
            media_type="text/plain"
        )
    
    # Custom documentation endpoints
    if settings.ENVIRONMENT != "production":
        @app.get("/docs", include_in_schema=False)
        async def custom_swagger_ui_html():
            return get_swagger_ui_html(
                openapi_url=app.openapi_url,
                title=f"{app.title} - API Documentation",
                oauth2_redirect_url=app.swagger_ui_oauth2_redirect_url,
                swagger_js_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js",
                swagger_css_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css",
                swagger_favicon_url="https://saasaiwhatsapp.com/favicon.ico",
                init_oauth={
                    "usePkceWithAuthorizationCodeGrant": True,
                    "clientId": "swagger-ui",
                    "realm": "swagger-ui-realm",
                    "appName": "Swagger UI",
                    "scopeSeparator": " ",
                    "additionalQueryStringParams": {},
                    "useBasicAuthenticationWithAccessCodeGrant": False,
                }
            )
        
        @app.get("/redoc", include_in_schema=False)
        async def redoc_html():
            return get_redoc_html(
                openapi_url=app.openapi_url,
                title=f"{app.title} - ReDoc Documentation",
                redoc_js_url="https://cdn.jsdelivr.net/npm/redoc@2.1.0/bundles/redoc.standalone.js",
                redoc_favicon_url="https://saasaiwhatsapp.com/favicon.ico",
                with_google_fonts=True
            )
        
        # API status endpoint
        @app.get("/api/status", tags=["System"], summary="API Status")
        async def api_status():
            """
            Get API status and basic information
            
            Returns:
                dict: API status information including version, environment, and health
            """
            return {
                "status": "online",
                "service": settings.APP_NAME,
                "version": settings.VERSION,
                "environment": settings.ENVIRONMENT,
                "docs_url": "/docs" if settings.ENVIRONMENT != "production" else None,
                "redoc_url": "/redoc" if settings.ENVIRONMENT != "production" else None,
                "openapi_url": app.openapi_url,
                "timestamp": "2024-01-15T10:00:00Z"
            }
    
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
                "bearerFormat": "JWT",
                "description": "JWT token obtained from /auth/login endpoint"
            },
            "ApiKeyAuth": {
                "type": "apiKey",
                "in": "header",
                "name": "X-API-Key",
                "description": "API key for service-to-service authentication"
            }
        }
        
        # Add global security requirement
        openapi_schema["security"] = [
            {"BearerAuth": []},
            {"ApiKeyAuth": []}
        ]
        
        # Add custom info
        openapi_schema["info"]["x-logo"] = {
            "url": "https://saasaiwhatsapp.com/logo.png",
            "altText": "SaaS AI WhatsApp Logo"
        }
        
        # Add tags with descriptions
        openapi_schema["tags"] = [
            {
                "name": "Authentication",
                "description": "User authentication and authorization endpoints"
            },
            {
                "name": "Users",
                "description": "User management and profile operations"
            },
            {
                "name": "Messages",
                "description": "WhatsApp message handling and conversation management"
            },
            {
                "name": "Subscriptions",
                "description": "Subscription plans and billing management"
            },
            {
                "name": "WhatsApp",
                "description": "WhatsApp Business API integration and session management"
            },
            {
                "name": "AI Services",
                "description": "AI-powered message processing and automation"
            },
            {
                "name": "Analytics & Reports",
                "description": "Usage analytics, statistics, and reporting"
            },
            {
                "name": "Admin",
                "description": "Administrative operations and system management"
            },
            {
                "name": "Files",
                "description": "File upload, download, and management"
            }
        ]
        
        # Add external documentation
        openapi_schema["externalDocs"] = {
            "description": "Find more info here",
            "url": "https://docs.saasaiwhatsapp.com"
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
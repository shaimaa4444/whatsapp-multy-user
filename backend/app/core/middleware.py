#!/usr/bin/env python3
"""
Middleware Configuration
Defines custom middleware for the FastAPI application
"""

import time
import uuid
from typing import Callable, Dict, Any, Optional
from datetime import datetime
import json

from fastapi import Request, Response, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.sessions import SessionMiddleware
from starlette.responses import JSONResponse

from app.core.config import get_settings
from app.core.logging import get_logger
from app.core.monitoring import MonitoringMiddleware

settings = get_settings()
logger = get_logger(__name__)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for logging HTTP requests and responses"""
    
    def __init__(self, app, log_requests: bool = True, log_responses: bool = True):
        super().__init__(app)
        self.log_requests = log_requests
        self.log_responses = log_responses
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate request ID
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        
        # Start timing
        start_time = time.time()
        
        # Log request
        if self.log_requests:
            await self._log_request(request, request_id)
        
        # Process request
        try:
            response = await call_next(request)
        except Exception as e:
            # Log error
            logger.error(
                f"Request {request_id} failed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "url": str(request.url),
                    "error": str(e),
                    "error_type": type(e).__name__
                }
            )
            raise
        
        # Calculate processing time
        process_time = time.time() - start_time
        
        # Add headers
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time"] = str(process_time)
        
        # Log response
        if self.log_responses:
            await self._log_response(request, response, request_id, process_time)
        
        return response
    
    async def _log_request(self, request: Request, request_id: str):
        """Log incoming request"""
        try:
            # Get client info
            client_ip = request.client.host if request.client else "unknown"
            user_agent = request.headers.get("user-agent", "unknown")
            
            # Get request body for POST/PUT requests (if not too large)
            body = None
            if request.method in ["POST", "PUT", "PATCH"]:
                content_type = request.headers.get("content-type", "")
                if "application/json" in content_type:
                    try:
                        body = await request.body()
                        if len(body) < 1000:  # Only log small bodies
                            body = body.decode("utf-8")
                        else:
                            body = f"<large body: {len(body)} bytes>"
                    except Exception:
                        body = "<unable to read body>"
            
            logger.info(
                f"Request {request_id} started",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "url": str(request.url),
                    "path": request.url.path,
                    "query_params": dict(request.query_params),
                    "client_ip": client_ip,
                    "user_agent": user_agent,
                    "headers": dict(request.headers),
                    "body": body
                }
            )
        except Exception as e:
            logger.error(f"Error logging request: {str(e)}")
    
    async def _log_response(self, request: Request, response: Response, request_id: str, process_time: float):
        """Log outgoing response"""
        try:
            logger.info(
                f"Request {request_id} completed",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "url": str(request.url),
                    "status_code": response.status_code,
                    "process_time": process_time,
                    "response_headers": dict(response.headers)
                }
            )
        except Exception as e:
            logger.error(f"Error logging response: {str(e)}")


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Middleware for adding security headers"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        
        # Add CSP header for non-API routes
        if not request.url.path.startswith("/api/"):
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; "
                "script-src 'self' 'unsafe-inline' 'unsafe-eval'; "
                "style-src 'self' 'unsafe-inline'; "
                "img-src 'self' data: https:; "
                "font-src 'self' https:; "
                "connect-src 'self' https:; "
                "frame-ancestors 'none';"
            )
        
        return response


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Simple rate limiting middleware"""
    
    def __init__(self, app, max_requests: int = 100, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: Dict[str, list] = {}
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for health checks and webhooks
        if request.url.path in ["/health", "/api/v1/webhooks/whatsapp", "/api/v1/webhooks/stripe"]:
            return await call_next(request)
        
        # Get client identifier
        client_ip = request.client.host if request.client else "unknown"
        auth_header = request.headers.get("authorization")
        
        # Use user ID if authenticated, otherwise use IP
        if auth_header and auth_header.startswith("Bearer "):
            # Extract user ID from token (simplified)
            client_key = f"user:{auth_header[-10:]}"  # Use last 10 chars of token
        else:
            client_key = f"ip:{client_ip}"
        
        # Check rate limit
        now = time.time()
        cutoff = now - self.window_seconds
        
        # Clean old requests
        if client_key in self.requests:
            self.requests[client_key] = [
                req_time for req_time in self.requests[client_key]
                if req_time > cutoff
            ]
        else:
            self.requests[client_key] = []
        
        # Check if limit exceeded
        if len(self.requests[client_key]) >= self.max_requests:
            logger.warning(
                f"Rate limit exceeded for {client_key}",
                extra={
                    "client_key": client_key,
                    "requests_count": len(self.requests[client_key]),
                    "max_requests": self.max_requests,
                    "window_seconds": self.window_seconds
                }
            )
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "detail": "Rate limit exceeded",
                    "retry_after": self.window_seconds
                },
                headers={"Retry-After": str(self.window_seconds)}
            )
        
        # Add current request
        self.requests[client_key].append(now)
        
        return await call_next(request)


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Middleware for handling and logging errors"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        try:
            return await call_next(request)
        except HTTPException:
            # Re-raise HTTP exceptions (they're handled by FastAPI)
            raise
        except Exception as e:
            # Log unexpected errors
            request_id = getattr(request.state, "request_id", "unknown")
            
            logger.error(
                f"Unhandled exception in request {request_id}",
                extra={
                    "request_id": request_id,
                    "method": request.method,
                    "url": str(request.url),
                    "error": str(e),
                    "error_type": type(e).__name__
                },
                exc_info=True
            )
            
            # Return generic error response
            return JSONResponse(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                content={
                    "detail": "Internal server error",
                    "request_id": request_id
                }
            )


class DatabaseMiddleware(BaseHTTPMiddleware):
    """Middleware for database connection management"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Add database session to request state if needed
        # This is handled by dependency injection, but we can add
        # connection pooling monitoring here
        
        start_time = time.time()
        response = await call_next(request)
        db_time = time.time() - start_time
        
        # Add database timing header
        response.headers["X-DB-Time"] = str(db_time)
        
        return response


class CacheMiddleware(BaseHTTPMiddleware):
    """Simple caching middleware for GET requests"""
    
    def __init__(self, app, cache_ttl: int = 300):
        super().__init__(app)
        self.cache_ttl = cache_ttl
        self.cache: Dict[str, Dict[str, Any]] = {}
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Only cache GET requests to specific endpoints
        if request.method != "GET" or not self._should_cache(request.url.path):
            return await call_next(request)
        
        # Generate cache key
        cache_key = f"{request.method}:{request.url.path}:{request.url.query}"
        
        # Check cache
        now = time.time()
        if cache_key in self.cache:
            cache_entry = self.cache[cache_key]
            if now - cache_entry["timestamp"] < self.cache_ttl:
                # Return cached response
                cached_response = cache_entry["response"]
                response = Response(
                    content=cached_response["content"],
                    status_code=cached_response["status_code"],
                    headers=cached_response["headers"]
                )
                response.headers["X-Cache"] = "HIT"
                return response
        
        # Process request
        response = await call_next(request)
        
        # Cache successful responses
        if response.status_code == 200:
            # Read response body
            body = b""
            async for chunk in response.body_iterator:
                body += chunk
            
            # Store in cache
            self.cache[cache_key] = {
                "timestamp": now,
                "response": {
                    "content": body,
                    "status_code": response.status_code,
                    "headers": dict(response.headers)
                }
            }
            
            # Create new response with cached body
            response = Response(
                content=body,
                status_code=response.status_code,
                headers=dict(response.headers)
            )
        
        response.headers["X-Cache"] = "MISS"
        return response
    
    def _should_cache(self, path: str) -> bool:
        """Determine if path should be cached"""
        cacheable_paths = [
            "/api/v1/plans",
            "/api/v1/ai/models",
            "/health"
        ]
        return any(path.startswith(cacheable_path) for cacheable_path in cacheable_paths)


def setup_middleware(app):
    """Setup all middleware for the FastAPI app"""
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_HOSTS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID", "X-Process-Time", "X-Cache"]
    )
    
    # Add trusted host middleware
    if settings.ENVIRONMENT == "production":
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.ALLOWED_HOSTS
        )
    
    # Add session middleware
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.SECRET_KEY,
        max_age=86400,  # 24 hours
        same_site="lax",
        https_only=settings.ENVIRONMENT == "production"
    )
    
    # Add compression middleware
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    
    # Add custom middleware (order matters - last added is executed first)
    app.add_middleware(ErrorHandlingMiddleware)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(DatabaseMiddleware)
    
    # Add comprehensive monitoring middleware
    app.add_middleware(MonitoringMiddleware)
    
    # Add caching middleware for production
    if settings.ENVIRONMENT == "production":
        app.add_middleware(CacheMiddleware, cache_ttl=300)
    
    # Add rate limiting middleware
    if settings.ENABLE_RATE_LIMITING:
        app.add_middleware(
            RateLimitMiddleware,
            max_requests=settings.RATE_LIMIT_REQUESTS,
            window_seconds=settings.RATE_LIMIT_WINDOW
        )
    
    # Add request logging middleware
    if settings.LOG_REQUESTS:
        app.add_middleware(
            RequestLoggingMiddleware,
            log_requests=True,
            log_responses=True
        )
    
    logger.info("Middleware setup completed")


# Health check middleware
class HealthCheckMiddleware(BaseHTTPMiddleware):
    """Middleware for health checks"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.url.path == "/health":
            return JSONResponse(
                content={
                    "status": "healthy",
                    "timestamp": datetime.utcnow().isoformat(),
                    "version": settings.VERSION
                }
            )
        
        return await call_next(request)
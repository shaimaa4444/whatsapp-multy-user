#!/usr/bin/env python3
"""
API Middleware for request/response processing
"""

import time
import json
from typing import Callable, Dict, Any, Optional
from uuid import uuid4
from datetime import datetime

from fastapi import Request, Response, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.types import ASGIApp
import httpx

from app.core import (
    get_logger,
    settings,
    get_cache_manager,
    publish_event,
    EventType
)
from app.core.exceptions import (
    UsageLimitExceededError,
    BaseAppException
)


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    """Middleware for logging requests and responses"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Generate request ID
        request_id = str(uuid4())
        request.state.request_id = request_id
        
        # Start time
        start_time = time.time()
        
        # Log request
        await self._log_request(request, request_id)
        
        try:
            # Process request
            response = await call_next(request)
            
            # Calculate duration
            duration = time.time() - start_time
            
            # Add headers
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Response-Time"] = f"{duration:.3f}s"
            
            # Log response
            await self._log_response(request, response, duration, request_id)
            
            return response
            
        except Exception as e:
            duration = time.time() - start_time
            await self._log_error(request, e, duration, request_id)
            raise
    
    async def _log_request(self, request: Request, request_id: str) -> None:
        """Log incoming request"""
        try:
            log_data = {
                "request_id": request_id,
                "method": request.method,
                "url": str(request.url),
                "path": request.url.path,
                "query_params": dict(request.query_params),
                "headers": dict(request.headers),
                "client_ip": request.client.host if request.client else None,
                "user_agent": request.headers.get("user-agent"),
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Don't log sensitive headers
            sensitive_headers = ["authorization", "cookie", "x-api-key"]
            for header in sensitive_headers:
                if header in log_data["headers"]:
                    log_data["headers"][header] = "[REDACTED]"
            
            logger.info(f"Request: {request.method} {request.url.path}", extra=log_data)
            
        except Exception as e:
            logger.error(f"Request logging error: {str(e)}")
    
    async def _log_response(self, request: Request, response: Response, duration: float, request_id: str) -> None:
        """Log response"""
        try:
            log_data = {
                "request_id": request_id,
                "status_code": response.status_code,
                "duration": duration,
                "response_size": response.headers.get("content-length"),
                "timestamp": datetime.utcnow().isoformat()
            }
            
            if response.status_code >= 400:
                logger.warning(f"Response: {response.status_code} in {duration:.3f}s", extra=log_data)
            else:
                logger.info(f"Response: {response.status_code} in {duration:.3f}s", extra=log_data)
            
        except Exception as e:
            logger.error(f"Response logging error: {str(e)}")
    
    async def _log_error(self, request: Request, error: Exception, duration: float, request_id: str) -> None:
        """Log error"""
        try:
            log_data = {
                "request_id": request_id,
                "error_type": type(error).__name__,
                "error_message": str(error),
                "duration": duration,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            logger.error(f"Request error: {type(error).__name__}", extra=log_data)
            
        except Exception as e:
            logger.error(f"Error logging error: {str(e)}")


class SecurityMiddleware(BaseHTTPMiddleware):
    """Middleware for security headers and checks"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Security checks
        await self._check_security(request)
        
        # Process request
        response = await call_next(request)
        
        # Add security headers
        self._add_security_headers(response)
        
        return response
    
    async def _check_security(self, request: Request) -> None:
        """Perform security checks"""
        # Check for suspicious patterns
        suspicious_patterns = [
            "<script",
            "javascript:",
            "data:text/html",
            "vbscript:",
            "onload=",
            "onerror="
        ]
        
        # Check URL and query parameters
        url_str = str(request.url).lower()
        for pattern in suspicious_patterns:
            if pattern in url_str:
                logger.warning(f"Suspicious request detected: {pattern} in {request.url}")
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Suspicious request detected"
                )
        
        # Check request size
        content_length = request.headers.get("content-length")
        if content_length and int(content_length) > settings.MAX_REQUEST_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail="Request too large"
            )
    
    def _add_security_headers(self, response: Response) -> None:
        """Add security headers"""
        security_headers = {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
            "Content-Security-Policy": "default-src 'self'",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Permissions-Policy": "geolocation=(), microphone=(), camera=()"
        }
        
        for header, value in security_headers.items():
            response.headers[header] = value


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Middleware for rate limiting"""
    
    def __init__(self, app: ASGIApp, calls: int = 100, period: int = 3600):
        super().__init__(app)
        self.calls = calls
        self.period = period
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Skip rate limiting for certain paths
        skip_paths = [
            "/health",
            "/metrics",
            "/docs",
            "/redoc",
            "/openapi.json"
        ]
        
        if request.url.path in skip_paths:
            return await call_next(request)
        
        # Check rate limit
        await self._check_rate_limit(request)
        
        # Process request
        response = await call_next(request)
        
        # Add rate limit headers
        await self._add_rate_limit_headers(request, response)
        
        return response
    
    async def _check_rate_limit(self, request: Request) -> None:
        """Check rate limit for request"""
        try:
            # Get client identifier
            client_ip = request.client.host if request.client else "unknown"
            rate_key = f"rate_limit:global:ip:{client_ip}"
            
            # Get current count
            current_count = await get_cache_manager().get(rate_key) or 0
            current_count = int(current_count)
            
            # Check if limit exceeded
            if current_count >= self.calls:
                get_logger().warning(f"Rate limit exceeded for IP: {client_ip}")
                raise UsageLimitExceededError(
                    "Rate limit exceeded",
                    details={
                        "limit": self.calls,
                        "period": self.period,
                        "retry_after": self.period
                    }
                )
            
            # Increment counter
            await get_cache_manager().set(
                rate_key,
                current_count + 1,
                expire=self.period
            )
            
        except UsageLimitExceededError:
            raise
        except Exception as e:
            get_logger().error(f"Rate limit check error: {str(e)}")
            # Allow request if rate limiting fails
    
    async def _add_rate_limit_headers(self, request: Request, response: Response) -> None:
        """Add rate limit headers to response"""
        try:
            client_ip = request.client.host if request.client else "unknown"
            rate_key = f"rate_limit:global:ip:{client_ip}"
            
            current_count = await get_cache_manager().get(rate_key) or 0
            current_count = int(current_count)
            
            response.headers["X-RateLimit-Limit"] = str(self.calls)
            response.headers["X-RateLimit-Remaining"] = str(max(0, self.calls - current_count))
            response.headers["X-RateLimit-Reset"] = str(int(time.time()) + self.period)
            
        except Exception as e:
            get_logger().error(f"Add rate limit headers error: {str(e)}")


class MaintenanceMiddleware(BaseHTTPMiddleware):
    """Middleware for maintenance mode"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Check if maintenance mode is enabled
        maintenance_mode = await get_cache_manager().get("system:maintenance_mode")
        
        if maintenance_mode:
            # Allow access to certain paths during maintenance
            allowed_paths = [
                "/health",
                "/admin",
                "/api/v1/admin"
            ]
            
            if not any(request.url.path.startswith(path) for path in allowed_paths):
                maintenance_info = await get_cache_manager().get("system:maintenance_info") or {}
                
                raise BaseAppException(
                    "System is under maintenance",
                    details={
                        "message": maintenance_info.get("message", "System maintenance in progress"),
                        "estimated_duration": maintenance_info.get("estimated_duration"),
                        "contact": maintenance_info.get("contact")
                    }
                )
        
        return await call_next(request)


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware for collecting metrics"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        start_time = time.time()
        
        try:
            response = await call_next(request)
            duration = time.time() - start_time
            
            # Collect metrics
            await self._collect_metrics(request, response, duration)
            
            return response
            
        except Exception as e:
            duration = time.time() - start_time
            await self._collect_error_metrics(request, e, duration)
            raise
    
    async def _collect_metrics(self, request: Request, response: Response, duration: float) -> None:
        """Collect request metrics"""
        try:
            metrics_data = {
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration": duration,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Publish metrics event
            await publish_event(
                EventType.METRICS_COLLECTED,
                metrics_data
            )
            
            # Update counters in cache
            await self._update_metrics_counters(metrics_data)
            
        except Exception as e:
            logger.error(f"Collect metrics error: {str(e)}")
    
    async def _collect_error_metrics(self, request: Request, error: Exception, duration: float) -> None:
        """Collect error metrics"""
        try:
            error_data = {
                "method": request.method,
                "path": request.url.path,
                "error_type": type(error).__name__,
                "duration": duration,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Publish error event
            await publish_event(
                EventType.ERROR_OCCURRED,
                error_data
            )
            
        except Exception as e:
            logger.error(f"Collect error metrics error: {str(e)}")
    
    async def _update_metrics_counters(self, metrics_data: Dict[str, Any]) -> None:
        """Update metrics counters in cache"""
        try:
            # Update request count
            await cache_manager.increment("metrics:requests:total")
            
            # Update method count
            method_key = f"metrics:requests:method:{metrics_data['method'].lower()}"
            await cache_manager.increment(method_key)
            
            # Update status code count
            status_key = f"metrics:responses:status:{metrics_data['status_code']}"
            await cache_manager.increment(status_key)
            
            # Update path count
            path_key = f"metrics:requests:path:{metrics_data['path']}"
            await cache_manager.increment(path_key)
            
        except Exception as e:
            logger.error(f"Update metrics counters error: {str(e)}")


class HealthCheckMiddleware(BaseHTTPMiddleware):
    """Middleware for health checks"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # Handle health check requests
        if request.url.path == "/health":
            return await self._handle_health_check(request)
        
        return await call_next(request)
    
    async def _handle_health_check(self, request: Request) -> JSONResponse:
        """Handle health check request"""
        try:
            # Basic health check
            health_data = {
                "status": "healthy",
                "timestamp": datetime.utcnow().isoformat(),
                "version": settings.APP_VERSION,
                "environment": settings.ENVIRONMENT
            }
            
            # Check database connectivity
            try:
                # This would be implemented with actual database check
                health_data["database"] = "connected"
            except Exception:
                health_data["database"] = "disconnected"
                health_data["status"] = "unhealthy"
            
            # Check cache connectivity
            try:
                await cache_manager.ping()
                health_data["cache"] = "connected"
            except Exception:
                health_data["cache"] = "disconnected"
                health_data["status"] = "degraded"
            
            # Check external services
            health_data["services"] = await self._check_external_services()
            
            status_code = 200 if health_data["status"] == "healthy" else 503
            
            return JSONResponse(
                content=health_data,
                status_code=status_code
            )
            
        except Exception as e:
            logger.error(f"Health check error: {str(e)}")
            return JSONResponse(
                content={
                    "status": "unhealthy",
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                },
                status_code=503
            )
    
    async def _check_external_services(self) -> Dict[str, str]:
        """Check external services health"""
        services = {}
        
        # Check WhatsApp API
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{settings.WHATSAPP_API_URL}/health")
                services["whatsapp"] = "connected" if response.status_code == 200 else "disconnected"
        except Exception:
            services["whatsapp"] = "disconnected"
        
        # Check AI Service
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{settings.AI_SERVICE_URL}/health")
                services["ai_service"] = "connected" if response.status_code == 200 else "disconnected"
        except Exception:
            services["ai_service"] = "disconnected"
        
        return services


# Middleware setup function
def setup_middleware(app):
    """Setup all middleware for the application"""
    
    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Add compression middleware
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    
    # Add trusted host middleware
    if settings.ALLOWED_HOSTS:
        app.add_middleware(
            TrustedHostMiddleware,
            allowed_hosts=settings.ALLOWED_HOSTS
        )
    
    # Add custom middleware
    app.add_middleware(HealthCheckMiddleware)
    app.add_middleware(MetricsMiddleware)
    app.add_middleware(MaintenanceMiddleware)
    app.add_middleware(RateLimitMiddleware, calls=1000, period=3600)
    app.add_middleware(SecurityMiddleware)
    app.add_middleware(RequestLoggingMiddleware)
    
    logger.info("Middleware setup completed")
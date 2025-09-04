#!/usr/bin/env python3
"""
Exception handlers for API endpoints
"""

import traceback
from typing import Dict, Any, Optional
from datetime import datetime

from fastapi import Request, HTTPException, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError, ResponseValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy.exc import (
    IntegrityError,
    OperationalError,
    DatabaseError,
    DisconnectionError
)
from pydantic import ValidationError as PydanticValidationError
import jwt

from app.core import logger, settings, publish_event, EventType
from app.core.exceptions import (
    APIError,
    AuthenticationError,
    AuthorizationError,
    ValidationError,
    NotFoundError,
    ConflictError,
    RateLimitError,
    MaintenanceError,
    ExternalServiceError,
    FileError,
    WebhookError,
    SubscriptionError,
    PaymentError
)


def create_error_response(
    status_code: int,
    error_type: str,
    message: str,
    details: Optional[Dict[str, Any]] = None,
    request_id: Optional[str] = None
) -> JSONResponse:
    """Create standardized error response"""
    error_data = {
        "error": {
            "type": error_type,
            "message": message,
            "timestamp": datetime.utcnow().isoformat(),
            "status_code": status_code
        }
    }
    
    if details:
        error_data["error"]["details"] = details
    
    if request_id:
        error_data["error"]["request_id"] = request_id
    
    return JSONResponse(
        status_code=status_code,
        content=error_data
    )


async def log_error(
    request: Request,
    error: Exception,
    status_code: int,
    error_type: str
) -> None:
    """Log error details"""
    try:
        request_id = getattr(request.state, 'request_id', None)
        
        error_data = {
            "request_id": request_id,
            "error_type": error_type,
            "error_message": str(error),
            "status_code": status_code,
            "method": request.method,
            "url": str(request.url),
            "client_ip": request.client.host if request.client else None,
            "user_agent": request.headers.get("user-agent"),
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Add traceback for 5xx errors
        if status_code >= 500:
            error_data["traceback"] = traceback.format_exc()
        
        # Log with appropriate level
        if status_code >= 500:
            logger.error(f"Server Error: {error_type}", extra=error_data)
        elif status_code >= 400:
            logger.warning(f"Client Error: {error_type}", extra=error_data)
        else:
            logger.info(f"Error: {error_type}", extra=error_data)
        
        # Publish error event for monitoring
        await publish_event(
            EventType.ERROR_OCCURRED,
            {
                "error_type": error_type,
                "status_code": status_code,
                "message": str(error),
                "request_id": request_id,
                "url": str(request.url),
                "method": request.method
            }
        )
        
    except Exception as e:
        logger.error(f"Error logging failed: {str(e)}")


# Custom exception handlers

async def api_error_handler(request: Request, exc: APIError) -> JSONResponse:
    """Handle custom API errors"""
    await log_error(request, exc, exc.status_code, exc.__class__.__name__)
    
    return create_error_response(
        status_code=exc.status_code,
        error_type=exc.__class__.__name__,
        message=exc.message,
        details=exc.details,
        request_id=getattr(request.state, 'request_id', None)
    )


async def authentication_error_handler(request: Request, exc: AuthenticationError) -> JSONResponse:
    """Handle authentication errors"""
    await log_error(request, exc, status.HTTP_401_UNAUTHORIZED, "AuthenticationError")
    
    return create_error_response(
        status_code=status.HTTP_401_UNAUTHORIZED,
        error_type="AuthenticationError",
        message=exc.message,
        details=exc.details,
        request_id=getattr(request.state, 'request_id', None)
    )


async def authorization_error_handler(request: Request, exc: AuthorizationError) -> JSONResponse:
    """Handle authorization errors"""
    await log_error(request, exc, status.HTTP_403_FORBIDDEN, "AuthorizationError")
    
    return create_error_response(
        status_code=status.HTTP_403_FORBIDDEN,
        error_type="AuthorizationError",
        message=exc.message,
        details=exc.details,
        request_id=getattr(request.state, 'request_id', None)
    )


async def validation_error_handler(request: Request, exc: ValidationError) -> JSONResponse:
    """Handle validation errors"""
    await log_error(request, exc, status.HTTP_422_UNPROCESSABLE_ENTITY, "ValidationError")
    
    return create_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        error_type="ValidationError",
        message=exc.message,
        details=exc.details,
        request_id=getattr(request.state, 'request_id', None)
    )


async def not_found_error_handler(request: Request, exc: NotFoundError) -> JSONResponse:
    """Handle not found errors"""
    await log_error(request, exc, status.HTTP_404_NOT_FOUND, "NotFoundError")
    
    return create_error_response(
        status_code=status.HTTP_404_NOT_FOUND,
        error_type="NotFoundError",
        message=exc.message,
        details=exc.details,
        request_id=getattr(request.state, 'request_id', None)
    )


async def conflict_error_handler(request: Request, exc: ConflictError) -> JSONResponse:
    """Handle conflict errors"""
    await log_error(request, exc, status.HTTP_409_CONFLICT, "ConflictError")
    
    return create_error_response(
        status_code=status.HTTP_409_CONFLICT,
        error_type="ConflictError",
        message=exc.message,
        details=exc.details,
        request_id=getattr(request.state, 'request_id', None)
    )


async def rate_limit_error_handler(request: Request, exc: RateLimitError) -> JSONResponse:
    """Handle rate limit errors"""
    await log_error(request, exc, status.HTTP_429_TOO_MANY_REQUESTS, "RateLimitError")
    
    response = create_error_response(
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        error_type="RateLimitError",
        message=exc.message,
        details=exc.details,
        request_id=getattr(request.state, 'request_id', None)
    )
    
    # Add rate limit headers
    if exc.details:
        if "retry_after" in exc.details:
            response.headers["Retry-After"] = str(exc.details["retry_after"])
        if "limit" in exc.details:
            response.headers["X-RateLimit-Limit"] = str(exc.details["limit"])
        if "remaining" in exc.details:
            response.headers["X-RateLimit-Remaining"] = str(exc.details["remaining"])
    
    return response


async def maintenance_error_handler(request: Request, exc: MaintenanceError) -> JSONResponse:
    """Handle maintenance mode errors"""
    await log_error(request, exc, status.HTTP_503_SERVICE_UNAVAILABLE, "MaintenanceError")
    
    return create_error_response(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        error_type="MaintenanceError",
        message=exc.message,
        details=exc.details,
        request_id=getattr(request.state, 'request_id', None)
    )


async def external_service_error_handler(request: Request, exc: ExternalServiceError) -> JSONResponse:
    """Handle external service errors"""
    await log_error(request, exc, status.HTTP_502_BAD_GATEWAY, "ExternalServiceError")
    
    return create_error_response(
        status_code=status.HTTP_502_BAD_GATEWAY,
        error_type="ExternalServiceError",
        message=exc.message,
        details=exc.details,
        request_id=getattr(request.state, 'request_id', None)
    )


async def file_error_handler(request: Request, exc: FileError) -> JSONResponse:
    """Handle file operation errors"""
    await log_error(request, exc, status.HTTP_400_BAD_REQUEST, "FileError")
    
    return create_error_response(
        status_code=status.HTTP_400_BAD_REQUEST,
        error_type="FileError",
        message=exc.message,
        details=exc.details,
        request_id=getattr(request.state, 'request_id', None)
    )


async def webhook_error_handler(request: Request, exc: WebhookError) -> JSONResponse:
    """Handle webhook errors"""
    await log_error(request, exc, status.HTTP_400_BAD_REQUEST, "WebhookError")
    
    return create_error_response(
        status_code=status.HTTP_400_BAD_REQUEST,
        error_type="WebhookError",
        message=exc.message,
        details=exc.details,
        request_id=getattr(request.state, 'request_id', None)
    )


async def subscription_error_handler(request: Request, exc: SubscriptionError) -> JSONResponse:
    """Handle subscription errors"""
    await log_error(request, exc, status.HTTP_402_PAYMENT_REQUIRED, "SubscriptionError")
    
    return create_error_response(
        status_code=status.HTTP_402_PAYMENT_REQUIRED,
        error_type="SubscriptionError",
        message=exc.message,
        details=exc.details,
        request_id=getattr(request.state, 'request_id', None)
    )


async def payment_error_handler(request: Request, exc: PaymentError) -> JSONResponse:
    """Handle payment errors"""
    await log_error(request, exc, status.HTTP_402_PAYMENT_REQUIRED, "PaymentError")
    
    return create_error_response(
        status_code=status.HTTP_402_PAYMENT_REQUIRED,
        error_type="PaymentError",
        message=exc.message,
        details=exc.details,
        request_id=getattr(request.state, 'request_id', None)
    )


# Standard exception handlers

async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    """Handle FastAPI HTTP exceptions"""
    await log_error(request, exc, exc.status_code, "HTTPException")
    
    return create_error_response(
        status_code=exc.status_code,
        error_type="HTTPException",
        message=exc.detail,
        request_id=getattr(request.state, 'request_id', None)
    )


async def starlette_http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Handle Starlette HTTP exceptions"""
    await log_error(request, exc, exc.status_code, "StarletteHTTPException")
    
    return create_error_response(
        status_code=exc.status_code,
        error_type="HTTPException",
        message=exc.detail,
        request_id=getattr(request.state, 'request_id', None)
    )


async def request_validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """Handle request validation errors"""
    await log_error(request, exc, status.HTTP_422_UNPROCESSABLE_ENTITY, "RequestValidationError")
    
    # Format validation errors
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(x) for x in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })
    
    return create_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        error_type="ValidationError",
        message="Request validation failed",
        details={"errors": errors},
        request_id=getattr(request.state, 'request_id', None)
    )


async def response_validation_error_handler(request: Request, exc: ResponseValidationError) -> JSONResponse:
    """Handle response validation errors"""
    await log_error(request, exc, status.HTTP_500_INTERNAL_SERVER_ERROR, "ResponseValidationError")
    
    return create_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_type="InternalServerError",
        message="Response validation failed" if settings.DEBUG else "Internal server error",
        details={"errors": exc.errors()} if settings.DEBUG else None,
        request_id=getattr(request.state, 'request_id', None)
    )


async def pydantic_validation_error_handler(request: Request, exc: PydanticValidationError) -> JSONResponse:
    """Handle Pydantic validation errors"""
    await log_error(request, exc, status.HTTP_422_UNPROCESSABLE_ENTITY, "PydanticValidationError")
    
    # Format validation errors
    errors = []
    for error in exc.errors():
        errors.append({
            "field": ".".join(str(x) for x in error["loc"]),
            "message": error["msg"],
            "type": error["type"]
        })
    
    return create_error_response(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        error_type="ValidationError",
        message="Data validation failed",
        details={"errors": errors},
        request_id=getattr(request.state, 'request_id', None)
    )


# Database exception handlers

async def integrity_error_handler(request: Request, exc: IntegrityError) -> JSONResponse:
    """Handle database integrity errors"""
    await log_error(request, exc, status.HTTP_409_CONFLICT, "IntegrityError")
    
    # Parse common integrity errors
    error_message = "Data integrity constraint violated"
    details = None
    
    if "unique constraint" in str(exc).lower():
        error_message = "Duplicate entry detected"
        details = {"type": "unique_constraint"}
    elif "foreign key constraint" in str(exc).lower():
        error_message = "Referenced record not found"
        details = {"type": "foreign_key_constraint"}
    elif "not null constraint" in str(exc).lower():
        error_message = "Required field is missing"
        details = {"type": "not_null_constraint"}
    
    return create_error_response(
        status_code=status.HTTP_409_CONFLICT,
        error_type="ConflictError",
        message=error_message,
        details=details,
        request_id=getattr(request.state, 'request_id', None)
    )


async def operational_error_handler(request: Request, exc: OperationalError) -> JSONResponse:
    """Handle database operational errors"""
    await log_error(request, exc, status.HTTP_503_SERVICE_UNAVAILABLE, "OperationalError")
    
    return create_error_response(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        error_type="ServiceUnavailableError",
        message="Database service temporarily unavailable",
        request_id=getattr(request.state, 'request_id', None)
    )


async def database_error_handler(request: Request, exc: DatabaseError) -> JSONResponse:
    """Handle general database errors"""
    await log_error(request, exc, status.HTTP_500_INTERNAL_SERVER_ERROR, "DatabaseError")
    
    return create_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_type="InternalServerError",
        message="Database error occurred" if settings.DEBUG else "Internal server error",
        details={"error": str(exc)} if settings.DEBUG else None,
        request_id=getattr(request.state, 'request_id', None)
    )


async def disconnection_error_handler(request: Request, exc: DisconnectionError) -> JSONResponse:
    """Handle database disconnection errors"""
    await log_error(request, exc, status.HTTP_503_SERVICE_UNAVAILABLE, "DisconnectionError")
    
    return create_error_response(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        error_type="ServiceUnavailableError",
        message="Database connection lost",
        request_id=getattr(request.state, 'request_id', None)
    )


# JWT exception handlers

async def jwt_error_handler(request: Request, exc: jwt.PyJWTError) -> JSONResponse:
    """Handle JWT errors"""
    await log_error(request, exc, status.HTTP_401_UNAUTHORIZED, "JWTError")
    
    error_message = "Invalid token"
    if isinstance(exc, jwt.ExpiredSignatureError):
        error_message = "Token has expired"
    elif isinstance(exc, jwt.InvalidTokenError):
        error_message = "Invalid token format"
    elif isinstance(exc, jwt.DecodeError):
        error_message = "Token decode failed"
    
    return create_error_response(
        status_code=status.HTTP_401_UNAUTHORIZED,
        error_type="AuthenticationError",
        message=error_message,
        request_id=getattr(request.state, 'request_id', None)
    )


# Generic exception handler

async def generic_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unexpected exceptions"""
    await log_error(request, exc, status.HTTP_500_INTERNAL_SERVER_ERROR, "UnexpectedError")
    
    return create_error_response(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        error_type="InternalServerError",
        message="An unexpected error occurred" if not settings.DEBUG else str(exc),
        details={"traceback": traceback.format_exc()} if settings.DEBUG else None,
        request_id=getattr(request.state, 'request_id', None)
    )


# Exception handler setup function

def setup_exception_handlers(app):
    """Setup all exception handlers for the application"""
    
    # Custom exception handlers
    app.add_exception_handler(APIError, api_error_handler)
    app.add_exception_handler(AuthenticationError, authentication_error_handler)
    app.add_exception_handler(AuthorizationError, authorization_error_handler)
    app.add_exception_handler(ValidationError, validation_error_handler)
    app.add_exception_handler(NotFoundError, not_found_error_handler)
    app.add_exception_handler(ConflictError, conflict_error_handler)
    app.add_exception_handler(RateLimitError, rate_limit_error_handler)
    app.add_exception_handler(MaintenanceError, maintenance_error_handler)
    app.add_exception_handler(ExternalServiceError, external_service_error_handler)
    app.add_exception_handler(FileError, file_error_handler)
    app.add_exception_handler(WebhookError, webhook_error_handler)
    app.add_exception_handler(SubscriptionError, subscription_error_handler)
    app.add_exception_handler(PaymentError, payment_error_handler)
    
    # Standard exception handlers
    app.add_exception_handler(HTTPException, http_exception_handler)
    app.add_exception_handler(StarletteHTTPException, starlette_http_exception_handler)
    app.add_exception_handler(RequestValidationError, request_validation_error_handler)
    app.add_exception_handler(ResponseValidationError, response_validation_error_handler)
    app.add_exception_handler(PydanticValidationError, pydantic_validation_error_handler)
    
    # Database exception handlers
    app.add_exception_handler(IntegrityError, integrity_error_handler)
    app.add_exception_handler(OperationalError, operational_error_handler)
    app.add_exception_handler(DatabaseError, database_error_handler)
    app.add_exception_handler(DisconnectionError, disconnection_error_handler)
    
    # JWT exception handlers
    app.add_exception_handler(jwt.PyJWTError, jwt_error_handler)
    
    # Generic exception handler (must be last)
    app.add_exception_handler(Exception, generic_exception_handler)
    
    logger.info("Exception handlers setup completed")
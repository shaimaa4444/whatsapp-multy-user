#!/usr/bin/env python3
"""
API package initialization
"""

from .v1 import api_router
from .dependencies import (
    get_current_user,
    get_current_active_user,
    get_current_superuser,
    get_pagination_params,
    get_filter_params,
    get_user_subscription,
    check_subscription_access,
    require_subscription_access,
    get_conversation_access,
    check_rate_limit,
    require_rate_limit,
    validate_uuid,
    validate_pagination,
    validate_date_range,
    log_api_access,
    get_authenticated_user_with_rate_limit,
    get_user_with_subscription_access,
    get_conversation_with_access,
    PaginationParams,
    FilterParams,
    RateLimitInfo
)

from .middleware import (
    RequestLoggingMiddleware,
    SecurityMiddleware,
    RateLimitMiddleware,
    MaintenanceMiddleware,
    MetricsMiddleware,
    HealthCheckMiddleware,
    setup_middleware
)

from .exception_handlers import (
    setup_exception_handlers,
    create_error_response,
    log_error
)

__all__ = [
    "api_router",
    
    # Dependencies
    "get_current_user",
    "get_current_active_user",
    "get_current_superuser",
    "get_pagination_params",
    "get_filter_params",
    "get_user_subscription",
    "check_subscription_access",
    "require_subscription_access",
    "get_conversation_access",
    "check_rate_limit",
    "require_rate_limit",
    "validate_uuid",
    "validate_pagination",
    "validate_date_range",
    "log_api_access",
    "get_authenticated_user_with_rate_limit",
    "get_user_with_subscription_access",
    "get_conversation_with_access",
    "PaginationParams",
    "FilterParams",
    "RateLimitInfo",
    
    # Middleware
    "RequestLoggingMiddleware",
    "SecurityMiddleware",
    "RateLimitMiddleware",
    "MaintenanceMiddleware",
    "MetricsMiddleware",
    "HealthCheckMiddleware",
    "setup_middleware",
    
    # Exception handlers
    "setup_exception_handlers",
    "create_error_response",
    "log_error"
]
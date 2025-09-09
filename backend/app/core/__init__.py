#!/usr/bin/env python3
"""
Core module initialization
Exports core functionality and configurations
"""

from .config import settings
from .security import (
    verify_password,
    get_password_hash,
    create_access_token,
    create_refresh_token,
    get_current_user,
    get_current_active_user,
    get_current_verified_user,
    get_current_superuser,
    verify_token,
    require_scopes
)
from .database import (
    Base,
    get_database_manager,
    get_db_session,
    init_database,
    close_database
)
from .cache import (
    get_cache_manager,
    init_cache,
    close_cache,
    cached,
    CacheKeys
)
from .events import (
    EventType,
    Event,
    get_event_bus,
    get_event_store,
    get_notification_manager,
    init_events,
    close_events,
    publish_event
)
from .logging import (
    setup_logging,
    get_logger,
    log_function_call,
    log_api_call,
    log_database_operation,
    PerformanceLogger
)
from .health import (
    HealthStatus,
    HealthCheck,
    DatabaseHealthCheck,
    RedisHealthCheck,
    SystemResourcesHealthCheck,
    ExternalServiceHealthCheck,
    ApplicationHealthCheck,
    HealthCheckManager,
    get_health_manager
)
from .metrics import (
    MetricsCollector,
    MetricsMiddleware,
    CustomMetrics,
    get_metrics_collector,
    track_execution_time,
    count_calls
)
from .monitoring import (
    MonitoringMiddleware,
    HealthMonitoringService,
    get_health_monitoring_service,
    monitoring_lifespan
)
from .exceptions import (
    BaseAppException,
    AuthenticationError,
    AuthorizationError,
    ValidationError,
    DatabaseError,
    ExternalServiceError,
    handle_exceptions
)
from .utils import (
    datetime_utils,
    string_utils,
    validation_utils,
    file_utils,
    crypto_utils
)
from .clients import (
    get_ai_client,
    get_embedding_client,
    openai_client,
    stripe_client,
    whatsapp_client
)
from .dependencies import (
    get_db,
    get_current_user_dep,
    get_current_active_user_dep,
    get_current_admin_user_dep,
    get_current_superuser_dep,
    get_optional_user_dep,
    get_user_service,
    get_subscription_service,
    get_ai_service,
    get_rag_service,
    get_file_service,
    get_whatsapp_service,
    get_conversation_service
)
from .middleware import setup_middleware
from .exceptions import map_exception_to_http

__all__ = [
    # Config
    "settings",
    
    # Security
    "verify_password",
    "get_password_hash",
    "create_access_token",
    "create_refresh_token",
    "get_current_user",
    "get_current_active_user",
    "get_current_verified_user",
    "get_current_superuser",
    "verify_token",
    "require_scopes",
    
    # Database
    "Base",
    "get_database_manager",
    "get_db_session",
    "init_database",
    "close_database",
    
    # Cache
    "get_cache_manager",
    "init_cache",
    "close_cache",
    "cached",
    "CacheKeys",
    
    # Events
    "EventType",
    "Event",
    "get_event_bus",
    "get_event_store",
    "get_notification_manager",
    "init_events",
    "close_events",
    "publish_event",
    
    # Logging
    "setup_logging",
    "get_logger",
    "log_function_call",
    "log_api_call",
    "log_database_operation",
    "PerformanceLogger",
    
    # Health Checks
    "HealthStatus",
    "HealthCheck",
    "DatabaseHealthCheck",
    "RedisHealthCheck",
    "SystemResourcesHealthCheck",
    "ExternalServiceHealthCheck",
    "ApplicationHealthCheck",
    "HealthCheckManager",
    "get_health_manager",
    
    # Metrics
    "MetricsCollector",
    "MetricsMiddleware",
    "CustomMetrics",
    "get_metrics_collector",
    "track_execution_time",
    "count_calls",
    
    # Monitoring
    "MonitoringMiddleware",
    "HealthMonitoringService",
    "get_health_monitoring_service",
    "monitoring_lifespan",
    
    # Exceptions
    "BaseAppException",
    "AuthenticationError",
    "AuthorizationError",
    "ValidationError",
    "DatabaseError",
    "ExternalServiceError",
    "handle_exceptions",
    
    # Utils
    "datetime_utils",
    "string_utils",
    "validation_utils",
    "file_utils",
    "crypto_utils",
    
    # Clients
    "get_ai_client",
    "get_embedding_client",
    "openai_client",
    "stripe_client",
    "whatsapp_client",
    
    # Dependencies
    "get_db",
    "get_current_user_dep",
    "get_current_active_user_dep",
    "get_current_admin_user_dep",
    "get_current_superuser_dep",
    "get_optional_user_dep",
    "get_user_service",
    "get_subscription_service",
    "get_ai_service",
    "get_rag_service",
    "get_file_service",
    "get_whatsapp_service",
    "get_conversation_service",
    
    # Middleware
    "setup_middleware",
    
    # Exceptions
    "map_exception_to_http"
]
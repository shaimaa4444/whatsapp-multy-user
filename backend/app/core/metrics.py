from typing import Dict, Any, Optional, List
import time
import functools
from datetime import datetime, timedelta
from collections import defaultdict, deque
import threading
import asyncio

from prometheus_client import (
    Counter, Histogram, Gauge, Summary, Info,
    CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST
)
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from .logging import performance_logger, app_logger


class MetricsCollector:
    """Central metrics collector using Prometheus metrics"""
    
    def __init__(self):
        self.registry = CollectorRegistry()
        self._setup_metrics()
        self._custom_metrics = {}
        
    def _setup_metrics(self):
        """Setup all application metrics"""
        
        # HTTP Request Metrics
        self.http_requests_total = Counter(
            'http_requests_total',
            'Total HTTP requests',
            ['method', 'endpoint', 'status_code'],
            registry=self.registry
        )
        
        self.http_request_duration = Histogram(
            'http_request_duration_seconds',
            'HTTP request duration in seconds',
            ['method', 'endpoint'],
            buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
            registry=self.registry
        )
        
        self.http_request_size = Histogram(
            'http_request_size_bytes',
            'HTTP request size in bytes',
            ['method', 'endpoint'],
            registry=self.registry
        )
        
        self.http_response_size = Histogram(
            'http_response_size_bytes',
            'HTTP response size in bytes',
            ['method', 'endpoint'],
            registry=self.registry
        )
        
        # Database Metrics
        self.db_connections_active = Gauge(
            'db_connections_active',
            'Active database connections',
            registry=self.registry
        )
        
        self.db_connections_total = Counter(
            'db_connections_total',
            'Total database connections created',
            registry=self.registry
        )
        
        self.db_query_duration = Histogram(
            'db_query_duration_seconds',
            'Database query duration in seconds',
            ['operation', 'table'],
            buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0],
            registry=self.registry
        )
        
        self.db_queries_total = Counter(
            'db_queries_total',
            'Total database queries',
            ['operation', 'table', 'status'],
            registry=self.registry
        )
        
        # Redis Metrics
        self.redis_operations_total = Counter(
            'redis_operations_total',
            'Total Redis operations',
            ['operation', 'status'],
            registry=self.registry
        )
        
        self.redis_operation_duration = Histogram(
            'redis_operation_duration_seconds',
            'Redis operation duration in seconds',
            ['operation'],
            buckets=[0.001, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5],
            registry=self.registry
        )
        
        # WhatsApp API Metrics
        self.whatsapp_messages_sent = Counter(
            'whatsapp_messages_sent_total',
            'Total WhatsApp messages sent',
            ['message_type', 'status'],
            registry=self.registry
        )
        
        self.whatsapp_messages_received = Counter(
            'whatsapp_messages_received_total',
            'Total WhatsApp messages received',
            ['message_type'],
            registry=self.registry
        )
        
        self.whatsapp_api_calls = Counter(
            'whatsapp_api_calls_total',
            'Total WhatsApp API calls',
            ['endpoint', 'status_code'],
            registry=self.registry
        )
        
        self.whatsapp_api_duration = Histogram(
            'whatsapp_api_duration_seconds',
            'WhatsApp API call duration in seconds',
            ['endpoint'],
            registry=self.registry
        )
        
        # AI/OpenAI Metrics
        self.ai_requests_total = Counter(
            'ai_requests_total',
            'Total AI requests',
            ['model', 'status'],
            registry=self.registry
        )
        
        self.ai_request_duration = Histogram(
            'ai_request_duration_seconds',
            'AI request duration in seconds',
            ['model'],
            buckets=[0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 30.0],
            registry=self.registry
        )
        
        self.ai_tokens_used = Counter(
            'ai_tokens_used_total',
            'Total AI tokens used',
            ['model', 'type'],  # type: prompt, completion
            registry=self.registry
        )
        
        # Business Metrics
        self.users_active = Gauge(
            'users_active',
            'Currently active users',
            registry=self.registry
        )
        
        self.users_registered = Counter(
            'users_registered_total',
            'Total registered users',
            registry=self.registry
        )
        
        self.subscriptions_active = Gauge(
            'subscriptions_active',
            'Active subscriptions',
            ['plan_type'],
            registry=self.registry
        )
        
        self.payments_processed = Counter(
            'payments_processed_total',
            'Total payments processed',
            ['status', 'currency'],
            registry=self.registry
        )
        
        self.revenue_total = Counter(
            'revenue_total',
            'Total revenue',
            ['currency'],
            registry=self.registry
        )
        
        # System Metrics
        self.system_cpu_usage = Gauge(
            'system_cpu_usage_percent',
            'System CPU usage percentage',
            registry=self.registry
        )
        
        self.system_memory_usage = Gauge(
            'system_memory_usage_bytes',
            'System memory usage in bytes',
            registry=self.registry
        )
        
        self.system_disk_usage = Gauge(
            'system_disk_usage_bytes',
            'System disk usage in bytes',
            registry=self.registry
        )
        
        # Application Metrics
        self.app_errors_total = Counter(
            'app_errors_total',
            'Total application errors',
            ['error_type', 'severity'],
            registry=self.registry
        )
        
        self.app_uptime_seconds = Gauge(
            'app_uptime_seconds',
            'Application uptime in seconds',
            registry=self.registry
        )
        
        self.background_tasks_total = Counter(
            'background_tasks_total',
            'Total background tasks executed',
            ['task_type', 'status'],
            registry=self.registry
        )
        
        self.background_task_duration = Histogram(
            'background_task_duration_seconds',
            'Background task duration in seconds',
            ['task_type'],
            registry=self.registry
        )
        
        # Rate Limiting Metrics
        self.rate_limit_hits = Counter(
            'rate_limit_hits_total',
            'Total rate limit hits',
            ['endpoint', 'user_type'],
            registry=self.registry
        )
        
        # Cache Metrics
        self.cache_operations = Counter(
            'cache_operations_total',
            'Total cache operations',
            ['operation', 'result'],  # result: hit, miss, error
            registry=self.registry
        )
        
        # Application Info
        self.app_info = Info(
            'app_info',
            'Application information',
            registry=self.registry
        )
        
        # Set application info
        self.app_info.info({
            'version': '1.0.0',
            'environment': 'production',
            'build_date': datetime.utcnow().isoformat()
        })
    
    def record_http_request(self, method: str, endpoint: str, status_code: int, 
                           duration: float, request_size: int = 0, response_size: int = 0):
        """Record HTTP request metrics"""
        self.http_requests_total.labels(
            method=method,
            endpoint=endpoint,
            status_code=status_code
        ).inc()
        
        self.http_request_duration.labels(
            method=method,
            endpoint=endpoint
        ).observe(duration)
        
        if request_size > 0:
            self.http_request_size.labels(
                method=method,
                endpoint=endpoint
            ).observe(request_size)
        
        if response_size > 0:
            self.http_response_size.labels(
                method=method,
                endpoint=endpoint
            ).observe(response_size)
    
    def record_db_query(self, operation: str, table: str, duration: float, success: bool = True):
        """Record database query metrics"""
        status = 'success' if success else 'error'
        
        self.db_queries_total.labels(
            operation=operation,
            table=table,
            status=status
        ).inc()
        
        self.db_query_duration.labels(
            operation=operation,
            table=table
        ).observe(duration)
    
    def record_redis_operation(self, operation: str, duration: float, success: bool = True):
        """Record Redis operation metrics"""
        status = 'success' if success else 'error'
        
        self.redis_operations_total.labels(
            operation=operation,
            status=status
        ).inc()
        
        self.redis_operation_duration.labels(
            operation=operation
        ).observe(duration)
    
    def record_whatsapp_message(self, message_type: str, sent: bool = True, success: bool = True):
        """Record WhatsApp message metrics"""
        if sent:
            status = 'success' if success else 'error'
            self.whatsapp_messages_sent.labels(
                message_type=message_type,
                status=status
            ).inc()
        else:
            self.whatsapp_messages_received.labels(
                message_type=message_type
            ).inc()
    
    def record_whatsapp_api_call(self, endpoint: str, status_code: int, duration: float):
        """Record WhatsApp API call metrics"""
        self.whatsapp_api_calls.labels(
            endpoint=endpoint,
            status_code=status_code
        ).inc()
        
        self.whatsapp_api_duration.labels(
            endpoint=endpoint
        ).observe(duration)
    
    def record_ai_request(self, model: str, duration: float, success: bool = True, 
                         prompt_tokens: int = 0, completion_tokens: int = 0):
        """Record AI request metrics"""
        status = 'success' if success else 'error'
        
        self.ai_requests_total.labels(
            model=model,
            status=status
        ).inc()
        
        self.ai_request_duration.labels(
            model=model
        ).observe(duration)
        
        if prompt_tokens > 0:
            self.ai_tokens_used.labels(
                model=model,
                type='prompt'
            ).inc(prompt_tokens)
        
        if completion_tokens > 0:
            self.ai_tokens_used.labels(
                model=model,
                type='completion'
            ).inc(completion_tokens)
    
    def record_user_registration(self):
        """Record user registration"""
        self.users_registered.inc()
    
    def update_active_users(self, count: int):
        """Update active users count"""
        self.users_active.set(count)
    
    def update_active_subscriptions(self, plan_type: str, count: int):
        """Update active subscriptions count"""
        self.subscriptions_active.labels(plan_type=plan_type).set(count)
    
    def record_payment(self, amount: float, currency: str, success: bool = True):
        """Record payment processing"""
        status = 'success' if success else 'error'
        
        self.payments_processed.labels(
            status=status,
            currency=currency
        ).inc()
        
        if success:
            self.revenue_total.labels(currency=currency).inc(amount)
    
    def update_system_metrics(self, cpu_percent: float, memory_bytes: int, disk_bytes: int):
        """Update system resource metrics"""
        self.system_cpu_usage.set(cpu_percent)
        self.system_memory_usage.set(memory_bytes)
        self.system_disk_usage.set(disk_bytes)
    
    def record_error(self, error_type: str, severity: str = 'error'):
        """Record application error"""
        self.app_errors_total.labels(
            error_type=error_type,
            severity=severity
        ).inc()
    
    def update_uptime(self, seconds: float):
        """Update application uptime"""
        self.app_uptime_seconds.set(seconds)
    
    def record_background_task(self, task_type: str, duration: float, success: bool = True):
        """Record background task execution"""
        status = 'success' if success else 'error'
        
        self.background_tasks_total.labels(
            task_type=task_type,
            status=status
        ).inc()
        
        self.background_task_duration.labels(
            task_type=task_type
        ).observe(duration)
    
    def record_rate_limit_hit(self, endpoint: str, user_type: str = 'anonymous'):
        """Record rate limit hit"""
        self.rate_limit_hits.labels(
            endpoint=endpoint,
            user_type=user_type
        ).inc()
    
    def record_cache_operation(self, operation: str, result: str):
        """Record cache operation (hit/miss/error)"""
        self.cache_operations.labels(
            operation=operation,
            result=result
        ).inc()
    
    def get_metrics(self) -> str:
        """Get all metrics in Prometheus format"""
        return generate_latest(self.registry)


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware to collect HTTP metrics"""
    
    def __init__(self, app, metrics_collector: MetricsCollector):
        super().__init__(app)
        self.metrics = metrics_collector
        
    async def dispatch(self, request: Request, call_next) -> Response:
        start_time = time.time()
        
        # Get request size
        request_size = 0
        if hasattr(request, 'body'):
            try:
                body = await request.body()
                request_size = len(body)
            except:
                pass
        
        # Process request
        response = await call_next(request)
        
        # Calculate metrics
        duration = time.time() - start_time
        endpoint = self._normalize_endpoint(request.url.path)
        
        # Get response size
        response_size = 0
        if hasattr(response, 'body'):
            try:
                response_size = len(response.body)
            except:
                pass
        
        # Record metrics
        self.metrics.record_http_request(
            method=request.method,
            endpoint=endpoint,
            status_code=response.status_code,
            duration=duration,
            request_size=request_size,
            response_size=response_size
        )
        
        return response
    
    def _normalize_endpoint(self, path: str) -> str:
        """Normalize endpoint path for metrics"""
        # Replace dynamic segments with placeholders
        import re
        
        # Replace UUIDs
        path = re.sub(
            r'/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}',
            '/{uuid}',
            path
        )
        
        # Replace numeric IDs
        path = re.sub(r'/\d+', '/{id}', path)
        
        return path


class CustomMetrics:
    """Custom application-specific metrics"""
    
    def __init__(self, metrics_collector: MetricsCollector):
        self.metrics = metrics_collector
        self._counters = defaultdict(int)
        self._gauges = defaultdict(float)
        self._histograms = defaultdict(list)
        self._lock = threading.Lock()
    
    def increment_counter(self, name: str, value: int = 1, labels: Optional[Dict[str, str]] = None):
        """Increment a custom counter"""
        with self._lock:
            key = f"{name}:{labels or {}}"
            self._counters[key] += value
    
    def set_gauge(self, name: str, value: float, labels: Optional[Dict[str, str]] = None):
        """Set a custom gauge value"""
        with self._lock:
            key = f"{name}:{labels or {}}"
            self._gauges[key] = value
    
    def observe_histogram(self, name: str, value: float, labels: Optional[Dict[str, str]] = None):
        """Add observation to custom histogram"""
        with self._lock:
            key = f"{name}:{labels or {}}"
            self._histograms[key].append(value)
            
            # Keep only last 1000 observations
            if len(self._histograms[key]) > 1000:
                self._histograms[key] = self._histograms[key][-1000:]
    
    def get_counter(self, name: str, labels: Optional[Dict[str, str]] = None) -> int:
        """Get counter value"""
        key = f"{name}:{labels or {}}"
        return self._counters.get(key, 0)
    
    def get_gauge(self, name: str, labels: Optional[Dict[str, str]] = None) -> float:
        """Get gauge value"""
        key = f"{name}:{labels or {}}"
        return self._gauges.get(key, 0.0)
    
    def get_histogram_stats(self, name: str, labels: Optional[Dict[str, str]] = None) -> Dict[str, float]:
        """Get histogram statistics"""
        key = f"{name}:{labels or {}}"
        values = self._histograms.get(key, [])
        
        if not values:
            return {'count': 0, 'sum': 0, 'avg': 0, 'min': 0, 'max': 0}
        
        return {
            'count': len(values),
            'sum': sum(values),
            'avg': sum(values) / len(values),
            'min': min(values),
            'max': max(values)
        }


# Decorators for automatic metrics collection
def track_time(metric_name: str, labels: Optional[Dict[str, str]] = None):
    """Decorator to track execution time"""
    def decorator(func):
        @functools.wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                duration = time.time() - start_time
                
                # Log performance
                performance_logger.log_api_performance(
                    func.__name__,
                    'FUNCTION',
                    duration,
                    200
                )
                
                return result
            except Exception as e:
                duration = time.time() - start_time
                
                # Log error performance
                performance_logger.log_api_performance(
                    func.__name__,
                    'FUNCTION',
                    duration,
                    500
                )
                
                raise
        
        @functools.wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                
                # Log performance
                performance_logger.log_api_performance(
                    func.__name__,
                    'FUNCTION',
                    duration,
                    200
                )
                
                return result
            except Exception as e:
                duration = time.time() - start_time
                
                # Log error performance
                performance_logger.log_api_performance(
                    func.__name__,
                    'FUNCTION',
                    duration,
                    500
                )
                
                raise
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    
    return decorator


def count_calls(metric_name: str, labels: Optional[Dict[str, str]] = None):
    """Decorator to count function calls"""
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            # Increment call counter
            metrics_collector.record_background_task(
                func.__name__,
                0,  # Duration will be tracked separately if needed
                True
            )
            
            return func(*args, **kwargs)
        
        return wrapper
    
    return decorator


# Global metrics collector instance
metrics_collector = MetricsCollector()
custom_metrics = CustomMetrics(metrics_collector)


# Utility functions
def get_metrics_summary() -> Dict[str, Any]:
    """Get a summary of key metrics"""
    return {
        'timestamp': datetime.utcnow().isoformat(),
        'http_requests': {
            'total': metrics_collector.http_requests_total._value.sum(),
        },
        'database': {
            'active_connections': metrics_collector.db_connections_active._value.get(),
            'total_queries': metrics_collector.db_queries_total._value.sum(),
        },
        'whatsapp': {
            'messages_sent': metrics_collector.whatsapp_messages_sent._value.sum(),
            'messages_received': metrics_collector.whatsapp_messages_received._value.sum(),
        },
        'ai': {
            'requests_total': metrics_collector.ai_requests_total._value.sum(),
            'tokens_used': metrics_collector.ai_tokens_used._value.sum(),
        },
        'business': {
            'active_users': metrics_collector.users_active._value.get(),
            'total_revenue': metrics_collector.revenue_total._value.sum(),
        },
        'system': {
            'cpu_usage': metrics_collector.system_cpu_usage._value.get(),
            'memory_usage': metrics_collector.system_memory_usage._value.get(),
        },
        'errors': {
            'total': metrics_collector.app_errors_total._value.sum(),
        }
    }


def export_metrics() -> str:
    """Export all metrics in Prometheus format"""
    return metrics_collector.get_metrics()
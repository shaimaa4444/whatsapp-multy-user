#!/usr/bin/env python3
"""
Monitoring Integration
Integrates health checks, metrics, and logging for comprehensive monitoring
"""

import asyncio
import time
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from contextlib import asynccontextmanager

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.logging import get_logger, SecurityLogger, PerformanceLogger, BusinessLogger
from app.core.health import get_health_manager, HealthStatus
from app.core.metrics import get_metrics_collector
from app.core.config import get_settings

settings = get_settings()
logger = get_logger(__name__)
security_logger = SecurityLogger()
performance_logger = PerformanceLogger()
business_logger = BusinessLogger()


class MonitoringMiddleware(BaseHTTPMiddleware):
    """
    Comprehensive monitoring middleware that integrates:
    - Request/Response logging
    - Performance metrics
    - Security monitoring
    - Business metrics
    - Health status tracking
    """
    
    def __init__(self, app):
        super().__init__(app)
        self.metrics_collector = get_metrics_collector()
        self.health_manager = get_health_manager()
        
        # Performance thresholds
        self.slow_request_threshold = 2.0  # seconds
        self.very_slow_request_threshold = 5.0  # seconds
        
        # Security monitoring
        self.suspicious_patterns = [
            'script', 'alert', 'javascript:', 'vbscript:',
            'onload', 'onerror', 'onclick', '../', '..\\',
            'union', 'select', 'insert', 'delete', 'drop',
            'exec', 'eval', 'system', 'cmd'
        ]
    
    async def dispatch(self, request: Request, call_next) -> Response:
        start_time = time.time()
        request_id = getattr(request.state, 'request_id', 'unknown')
        
        # Extract request info
        method = request.method
        path = request.url.path
        client_ip = request.client.host if request.client else 'unknown'
        user_agent = request.headers.get('user-agent', 'unknown')
        
        # Security monitoring
        await self._monitor_security(request, client_ip, user_agent)
        
        # Track request start
        self.metrics_collector.track_http_request(method, path)
        
        try:
            # Process request
            response = await call_next(request)
            
            # Calculate processing time
            process_time = time.time() - start_time
            
            # Track response
            self.metrics_collector.track_http_response(
                method, path, response.status_code, process_time
            )
            
            # Performance monitoring
            await self._monitor_performance(
                request, response, process_time, request_id
            )
            
            # Business metrics
            await self._track_business_metrics(
                request, response, process_time
            )
            
            # Add monitoring headers
            response.headers['X-Response-Time'] = f'{process_time:.3f}s'
            response.headers['X-Request-ID'] = request_id
            
            return response
            
        except Exception as e:
            process_time = time.time() - start_time
            
            # Track error
            self.metrics_collector.track_http_error(method, path, str(e))
            
            # Log error with context
            logger.error(
                f"Request failed: {method} {path}",
                extra={
                    'request_id': request_id,
                    'method': method,
                    'path': path,
                    'client_ip': client_ip,
                    'user_agent': user_agent,
                    'process_time': process_time,
                    'error': str(e),
                    'error_type': type(e).__name__
                },
                exc_info=True
            )
            
            raise
    
    async def _monitor_security(self, request: Request, client_ip: str, user_agent: str):
        """
        Monitor for security threats and suspicious activity
        """
        try:
            # Check for suspicious patterns in URL
            url_str = str(request.url).lower()
            for pattern in self.suspicious_patterns:
                if pattern in url_str:
                    security_logger.log_suspicious_activity(
                        client_ip=client_ip,
                        user_agent=user_agent,
                        request_path=request.url.path,
                        threat_type='suspicious_url_pattern',
                        details={'pattern': pattern, 'url': url_str}
                    )
                    break
            
            # Check for suspicious headers
            suspicious_headers = [
                'x-forwarded-for', 'x-real-ip', 'x-originating-ip'
            ]
            for header in suspicious_headers:
                if header in request.headers:
                    value = request.headers[header]
                    if any(p in value.lower() for p in self.suspicious_patterns):
                        security_logger.log_suspicious_activity(
                            client_ip=client_ip,
                            user_agent=user_agent,
                            request_path=request.url.path,
                            threat_type='suspicious_header',
                            details={'header': header, 'value': value}
                        )
            
            # Rate limiting check
            if hasattr(request.state, 'rate_limit_exceeded'):
                security_logger.log_rate_limit_exceeded(
                    client_ip=client_ip,
                    user_agent=user_agent,
                    request_path=request.url.path
                )
            
        except Exception as e:
            logger.warning(f"Security monitoring error: {e}")
    
    async def _monitor_performance(self, request: Request, response: Response, 
                                 process_time: float, request_id: str):
        """
        Monitor and log performance metrics
        """
        try:
            method = request.method
            path = request.url.path
            status_code = response.status_code
            
            # Log slow requests
            if process_time > self.very_slow_request_threshold:
                performance_logger.log_slow_request(
                    request_id=request_id,
                    method=method,
                    path=path,
                    duration=process_time,
                    severity='critical'
                )
            elif process_time > self.slow_request_threshold:
                performance_logger.log_slow_request(
                    request_id=request_id,
                    method=method,
                    path=path,
                    duration=process_time,
                    severity='warning'
                )
            
            # Track performance metrics
            self.metrics_collector.track_request_duration(method, path, process_time)
            
            # Log performance data
            performance_logger.log_request_performance(
                request_id=request_id,
                method=method,
                path=path,
                status_code=status_code,
                duration=process_time,
                response_size=len(response.body) if hasattr(response, 'body') else 0
            )
            
        except Exception as e:
            logger.warning(f"Performance monitoring error: {e}")
    
    async def _track_business_metrics(self, request: Request, response: Response, 
                                    process_time: float):
        """
        Track business-specific metrics
        """
        try:
            path = request.url.path
            method = request.method
            status_code = response.status_code
            
            # Track API usage by endpoint
            if path.startswith('/api/v1/'):
                endpoint = path.replace('/api/v1/', '').split('/')[0]
                self.metrics_collector.track_api_usage(endpoint)
                
                # Track successful API calls
                if 200 <= status_code < 300:
                    business_logger.log_api_success(
                        endpoint=endpoint,
                        method=method,
                        user_id=getattr(request.state, 'user_id', None),
                        duration=process_time
                    )
            
            # Track WhatsApp API calls
            if 'whatsapp' in path.lower():
                self.metrics_collector.track_whatsapp_api_call(method, status_code)
                
                if 200 <= status_code < 300:
                    business_logger.log_whatsapp_activity(
                        action=method.lower(),
                        user_id=getattr(request.state, 'user_id', None),
                        success=True
                    )
            
            # Track AI service usage
            if 'ai' in path.lower() or 'chat' in path.lower():
                self.metrics_collector.track_ai_request()
                
                if 200 <= status_code < 300:
                    business_logger.log_ai_usage(
                        user_id=getattr(request.state, 'user_id', None),
                        service_type='chat',
                        duration=process_time
                    )
            
            # Track authentication events
            if 'auth' in path.lower() or 'login' in path.lower():
                if method == 'POST':
                    if 200 <= status_code < 300:
                        business_logger.log_user_login(
                            user_id=getattr(request.state, 'user_id', None),
                            success=True
                        )
                    else:
                        business_logger.log_user_login(
                            user_id=getattr(request.state, 'user_id', None),
                            success=False,
                            reason=f'HTTP {status_code}'
                        )
            
        except Exception as e:
            logger.warning(f"Business metrics tracking error: {e}")


class HealthMonitoringService:
    """
    Background service for continuous health monitoring
    """
    
    def __init__(self):
        self.health_manager = get_health_manager()
        self.metrics_collector = get_metrics_collector()
        self.logger = get_logger(__name__)
        self.running = False
        self.check_interval = 30  # seconds
        
    async def start(self):
        """Start the health monitoring service"""
        if self.running:
            return
            
        self.running = True
        self.logger.info("Starting health monitoring service")
        
        # Start background task
        asyncio.create_task(self._monitoring_loop())
    
    async def stop(self):
        """Stop the health monitoring service"""
        self.running = False
        self.logger.info("Stopping health monitoring service")
    
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.running:
            try:
                # Perform health checks
                health_result = await self.health_manager.check_all()
                
                # Update health metrics
                if health_result['status'] == 'healthy':
                    self.metrics_collector.track_health_status(1)
                else:
                    self.metrics_collector.track_health_status(0)
                    
                    # Log unhealthy components
                    for component, status in health_result.get('checks', {}).items():
                        if status.get('status') != 'healthy':
                            self.logger.warning(
                                f"Component {component} is unhealthy: {status.get('message')}"
                            )
                
                # Update system metrics
                await self._update_system_metrics()
                
            except Exception as e:
                self.logger.error(f"Health monitoring error: {e}", exc_info=True)
            
            # Wait for next check
            await asyncio.sleep(self.check_interval)
    
    async def _update_system_metrics(self):
        """Update system-level metrics"""
        try:
            import psutil
            
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            self.metrics_collector.track_system_cpu(cpu_percent)
            
            # Memory usage
            memory = psutil.virtual_memory()
            self.metrics_collector.track_system_memory(
                memory.used, memory.total, memory.percent
            )
            
            # Disk usage
            disk = psutil.disk_usage('/')
            self.metrics_collector.track_system_disk(
                disk.used, disk.total, disk.percent
            )
            
        except ImportError:
            # psutil not available
            pass
        except Exception as e:
            self.logger.warning(f"System metrics update error: {e}")


# Global health monitoring service instance
_health_monitoring_service = None


def get_health_monitoring_service() -> HealthMonitoringService:
    """Get the global health monitoring service instance"""
    global _health_monitoring_service
    if _health_monitoring_service is None:
        _health_monitoring_service = HealthMonitoringService()
    return _health_monitoring_service


@asynccontextmanager
async def monitoring_lifespan():
    """Context manager for monitoring service lifecycle"""
    service = get_health_monitoring_service()
    
    try:
        await service.start()
        yield service
    finally:
        await service.stop()
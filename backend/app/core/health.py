from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import asyncio
import psutil
import time
from enum import Enum

from sqlalchemy import text
from fastapi import HTTPException
import redis
import httpx

from .database import get_db
from .config import settings
from .logging import app_logger, performance_logger


class HealthStatus(str, Enum):
    """Health check status enumeration"""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"


class HealthCheck:
    """Base class for health checks"""
    
    def __init__(self, name: str, timeout: float = 5.0, critical: bool = True):
        self.name = name
        self.timeout = timeout
        self.critical = critical
        self.last_check = None
        self.last_status = HealthStatus.UNKNOWN
        self.last_error = None
        
    async def check(self) -> Dict[str, Any]:
        """Perform the health check"""
        start_time = time.time()
        
        try:
            result = await asyncio.wait_for(
                self._perform_check(),
                timeout=self.timeout
            )
            
            duration = time.time() - start_time
            self.last_check = datetime.utcnow()
            self.last_status = HealthStatus.HEALTHY
            self.last_error = None
            
            return {
                "name": self.name,
                "status": self.last_status,
                "duration_ms": round(duration * 1000, 2),
                "timestamp": self.last_check.isoformat(),
                "critical": self.critical,
                "details": result
            }
            
        except asyncio.TimeoutError:
            duration = time.time() - start_time
            self.last_check = datetime.utcnow()
            self.last_status = HealthStatus.UNHEALTHY
            self.last_error = f"Timeout after {self.timeout}s"
            
            app_logger.error(
                f"Health check timeout: {self.name}",
                extra={
                    "health_check": self.name,
                    "timeout": self.timeout,
                    "duration": duration
                }
            )
            
            return {
                "name": self.name,
                "status": self.last_status,
                "duration_ms": round(duration * 1000, 2),
                "timestamp": self.last_check.isoformat(),
                "critical": self.critical,
                "error": self.last_error
            }
            
        except Exception as e:
            duration = time.time() - start_time
            self.last_check = datetime.utcnow()
            self.last_status = HealthStatus.UNHEALTHY
            self.last_error = str(e)
            
            app_logger.error(
                f"Health check failed: {self.name}",
                extra={
                    "health_check": self.name,
                    "error": str(e),
                    "duration": duration
                },
                exc_info=True
            )
            
            return {
                "name": self.name,
                "status": self.last_status,
                "duration_ms": round(duration * 1000, 2),
                "timestamp": self.last_check.isoformat(),
                "critical": self.critical,
                "error": self.last_error
            }
    
    async def _perform_check(self) -> Dict[str, Any]:
        """Override this method to implement the actual check"""
        raise NotImplementedError


class DatabaseHealthCheck(HealthCheck):
    """Database connectivity and performance check"""
    
    def __init__(self):
        super().__init__("database", timeout=10.0, critical=True)
        
    async def _perform_check(self) -> Dict[str, Any]:
        """Check database connectivity and performance"""
        db = next(get_db())
        
        try:
            # Test basic connectivity
            start_time = time.time()
            result = db.execute(text("SELECT 1 as test")).fetchone()
            query_time = time.time() - start_time
            
            if result[0] != 1:
                raise Exception("Database query returned unexpected result")
            
            # Check connection pool status
            pool = db.get_bind().pool
            pool_status = {
                "size": pool.size(),
                "checked_in": pool.checkedin(),
                "checked_out": pool.checkedout(),
                "overflow": pool.overflow(),
                "invalid": pool.invalid()
            }
            
            # Test table access
            start_time = time.time()
            user_count = db.execute(text("SELECT COUNT(*) FROM users")).scalar()
            count_time = time.time() - start_time
            
            return {
                "connectivity": "ok",
                "query_time_ms": round(query_time * 1000, 2),
                "count_query_time_ms": round(count_time * 1000, 2),
                "user_count": user_count,
                "pool_status": pool_status
            }
            
        finally:
            db.close()


class RedisHealthCheck(HealthCheck):
    """Redis connectivity and performance check"""
    
    def __init__(self):
        super().__init__("redis", timeout=5.0, critical=True)
        
    async def _perform_check(self) -> Dict[str, Any]:
        """Check Redis connectivity and performance"""
        redis_client = redis.Redis(
            host=settings.REDIS_HOST,
            port=settings.REDIS_PORT,
            password=settings.REDIS_PASSWORD,
            decode_responses=True
        )
        
        try:
            # Test basic connectivity
            start_time = time.time()
            pong = redis_client.ping()
            ping_time = time.time() - start_time
            
            if not pong:
                raise Exception("Redis ping failed")
            
            # Test read/write operations
            test_key = "health_check_test"
            test_value = f"test_{int(time.time())}"
            
            start_time = time.time()
            redis_client.set(test_key, test_value, ex=60)
            write_time = time.time() - start_time
            
            start_time = time.time()
            retrieved_value = redis_client.get(test_key)
            read_time = time.time() - start_time
            
            if retrieved_value != test_value:
                raise Exception("Redis read/write test failed")
            
            # Clean up test key
            redis_client.delete(test_key)
            
            # Get Redis info
            info = redis_client.info()
            
            return {
                "connectivity": "ok",
                "ping_time_ms": round(ping_time * 1000, 2),
                "write_time_ms": round(write_time * 1000, 2),
                "read_time_ms": round(read_time * 1000, 2),
                "version": info.get("redis_version"),
                "connected_clients": info.get("connected_clients"),
                "used_memory_human": info.get("used_memory_human"),
                "keyspace_hits": info.get("keyspace_hits"),
                "keyspace_misses": info.get("keyspace_misses")
            }
            
        finally:
            redis_client.close()


class SystemResourcesHealthCheck(HealthCheck):
    """System resources (CPU, Memory, Disk) check"""
    
    def __init__(self):
        super().__init__("system_resources", timeout=3.0, critical=False)
        
    async def _perform_check(self) -> Dict[str, Any]:
        """Check system resource usage"""
        # CPU usage
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count = psutil.cpu_count()
        
        # Memory usage
        memory = psutil.virtual_memory()
        
        # Disk usage
        disk = psutil.disk_usage('/')
        
        # Network I/O
        network = psutil.net_io_counters()
        
        # Process info
        process = psutil.Process()
        process_memory = process.memory_info()
        
        return {
            "cpu": {
                "percent": cpu_percent,
                "count": cpu_count,
                "load_avg": list(psutil.getloadavg()) if hasattr(psutil, 'getloadavg') else None
            },
            "memory": {
                "total_gb": round(memory.total / (1024**3), 2),
                "available_gb": round(memory.available / (1024**3), 2),
                "percent": memory.percent,
                "used_gb": round(memory.used / (1024**3), 2)
            },
            "disk": {
                "total_gb": round(disk.total / (1024**3), 2),
                "free_gb": round(disk.free / (1024**3), 2),
                "used_gb": round(disk.used / (1024**3), 2),
                "percent": round((disk.used / disk.total) * 100, 2)
            },
            "network": {
                "bytes_sent": network.bytes_sent,
                "bytes_recv": network.bytes_recv,
                "packets_sent": network.packets_sent,
                "packets_recv": network.packets_recv
            },
            "process": {
                "memory_mb": round(process_memory.rss / (1024**2), 2),
                "cpu_percent": process.cpu_percent()
            }
        }


class ExternalServiceHealthCheck(HealthCheck):
    """External services connectivity check"""
    
    def __init__(self, service_name: str, url: str, timeout: float = 10.0):
        super().__init__(f"external_{service_name}", timeout=timeout, critical=False)
        self.service_name = service_name
        self.url = url
        
    async def _perform_check(self) -> Dict[str, Any]:
        """Check external service connectivity"""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            start_time = time.time()
            
            try:
                response = await client.get(self.url)
                response_time = time.time() - start_time
                
                return {
                    "service": self.service_name,
                    "url": self.url,
                    "status_code": response.status_code,
                    "response_time_ms": round(response_time * 1000, 2),
                    "accessible": response.status_code < 400
                }
                
            except Exception as e:
                response_time = time.time() - start_time
                
                return {
                    "service": self.service_name,
                    "url": self.url,
                    "error": str(e),
                    "response_time_ms": round(response_time * 1000, 2),
                    "accessible": False
                }


class ApplicationHealthCheck(HealthCheck):
    """Application-specific health checks"""
    
    def __init__(self):
        super().__init__("application", timeout=5.0, critical=True)
        
    async def _perform_check(self) -> Dict[str, Any]:
        """Check application-specific health indicators"""
        db = next(get_db())
        
        try:
            # Check recent activity
            recent_messages = db.execute(
                text("""
                    SELECT COUNT(*) 
                    FROM messages 
                    WHERE created_at > NOW() - INTERVAL '1 hour'
                """)
            ).scalar()
            
            # Check active users
            active_users = db.execute(
                text("""
                    SELECT COUNT(DISTINCT user_id) 
                    FROM user_sessions 
                    WHERE last_activity > NOW() - INTERVAL '24 hours'
                """)
            ).scalar()
            
            # Check subscription status
            active_subscriptions = db.execute(
                text("""
                    SELECT COUNT(*) 
                    FROM subscriptions 
                    WHERE status = 'active' AND expires_at > NOW()
                """)
            ).scalar()
            
            # Check error rate (last hour)
            error_count = db.execute(
                text("""
                    SELECT COUNT(*) 
                    FROM error_logs 
                    WHERE created_at > NOW() - INTERVAL '1 hour'
                """)
            ).scalar() if hasattr(db, 'error_logs') else 0
            
            return {
                "recent_messages_1h": recent_messages,
                "active_users_24h": active_users,
                "active_subscriptions": active_subscriptions,
                "errors_1h": error_count,
                "uptime_seconds": time.time() - getattr(self, '_start_time', time.time()),
                "environment": settings.ENVIRONMENT,
                "version": getattr(settings, 'VERSION', 'unknown')
            }
            
        finally:
            db.close()


class HealthCheckManager:
    """Manager for all health checks"""
    
    def __init__(self):
        self.checks: List[HealthCheck] = []
        self._start_time = time.time()
        self._setup_checks()
        
    def _setup_checks(self):
        """Setup all health checks"""
        # Core infrastructure checks
        self.checks.append(DatabaseHealthCheck())
        self.checks.append(RedisHealthCheck())
        self.checks.append(SystemResourcesHealthCheck())
        self.checks.append(ApplicationHealthCheck())
        
        # External service checks
        external_services = [
            ("openai", "https://api.openai.com/v1/models"),
            ("whatsapp", "https://graph.facebook.com/v18.0/me"),
            ("stripe", "https://api.stripe.com/v1/account")
        ]
        
        for service_name, url in external_services:
            self.checks.append(ExternalServiceHealthCheck(service_name, url))
        
        # Set start time for uptime calculation
        for check in self.checks:
            if hasattr(check, '_start_time'):
                check._start_time = self._start_time
    
    async def run_all_checks(self) -> Dict[str, Any]:
        """Run all health checks"""
        start_time = time.time()
        
        # Run all checks concurrently
        tasks = [check.check() for check in self.checks]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Process results
        check_results = []
        critical_failures = 0
        total_failures = 0
        
        for i, result in enumerate(results):
            if isinstance(result, Exception):
                # Handle unexpected exceptions
                check = self.checks[i]
                check_result = {
                    "name": check.name,
                    "status": HealthStatus.UNHEALTHY,
                    "critical": check.critical,
                    "error": str(result),
                    "timestamp": datetime.utcnow().isoformat()
                }
            else:
                check_result = result
            
            check_results.append(check_result)
            
            # Count failures
            if check_result["status"] != HealthStatus.HEALTHY:
                total_failures += 1
                if check_result.get("critical", False):
                    critical_failures += 1
        
        # Determine overall status
        if critical_failures > 0:
            overall_status = HealthStatus.UNHEALTHY
        elif total_failures > 0:
            overall_status = HealthStatus.DEGRADED
        else:
            overall_status = HealthStatus.HEALTHY
        
        total_duration = time.time() - start_time
        
        health_report = {
            "status": overall_status,
            "timestamp": datetime.utcnow().isoformat(),
            "duration_ms": round(total_duration * 1000, 2),
            "checks": check_results,
            "summary": {
                "total_checks": len(check_results),
                "healthy_checks": len([c for c in check_results if c["status"] == HealthStatus.HEALTHY]),
                "failed_checks": total_failures,
                "critical_failures": critical_failures
            }
        }
        
        # Log health check results
        app_logger.info(
            f"Health check completed: {overall_status}",
            extra={
                "health_status": overall_status,
                "total_checks": len(check_results),
                "failed_checks": total_failures,
                "critical_failures": critical_failures,
                "duration": total_duration
            }
        )
        
        # Log performance metrics
        performance_logger.log_api_performance(
            "/health",
            "GET",
            total_duration,
            200 if overall_status != HealthStatus.UNHEALTHY else 503
        )
        
        return health_report
    
    async def run_check(self, check_name: str) -> Dict[str, Any]:
        """Run a specific health check"""
        for check in self.checks:
            if check.name == check_name:
                return await check.check()
        
        raise HTTPException(
            status_code=404,
            detail=f"Health check '{check_name}' not found"
        )
    
    def get_check_names(self) -> List[str]:
        """Get list of available health check names"""
        return [check.name for check in self.checks]


# Global health check manager instance
health_manager = HealthCheckManager()


# Utility functions
async def is_healthy() -> bool:
    """Quick health check - returns True if system is healthy"""
    try:
        result = await health_manager.run_all_checks()
        return result["status"] == HealthStatus.HEALTHY
    except Exception:
        return False


async def get_health_status() -> HealthStatus:
    """Get current health status"""
    try:
        result = await health_manager.run_all_checks()
        return HealthStatus(result["status"])
    except Exception:
        return HealthStatus.UNKNOWN


async def wait_for_healthy(timeout: float = 30.0, check_interval: float = 1.0) -> bool:
    """Wait for system to become healthy"""
    start_time = time.time()
    
    while time.time() - start_time < timeout:
        if await is_healthy():
            return True
        await asyncio.sleep(check_interval)
    
    return False
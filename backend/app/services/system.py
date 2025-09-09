#!/usr/bin/env python3
"""
System Service
Handles system-level operations, monitoring, and configuration
"""

import asyncio
import logging
import psutil
import platform
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import func, select, text
import redis
from pathlib import Path

from ..core.config import settings
from ..core.logging import get_logger
from ..models.user import User
from ..models.conversation import Conversation
from ..models.message import Message
from ..core.exceptions import (
    ValidationError,
    SystemError
)

logger = get_logger(__name__)

class SystemService:
    """Service for system operations and monitoring"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.logger = logger
    
    async def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information"""
        try:
            # System information
            system_info = {
                "platform": platform.platform(),
                "python_version": platform.python_version(),
                "architecture": platform.architecture()[0],
                "processor": platform.processor(),
                "hostname": platform.node(),
                "boot_time": datetime.fromtimestamp(psutil.boot_time()).isoformat()
            }
            
            # CPU information
            cpu_info = {
                "physical_cores": psutil.cpu_count(logical=False),
                "total_cores": psutil.cpu_count(logical=True),
                "max_frequency": psutil.cpu_freq().max if psutil.cpu_freq() else None,
                "current_frequency": psutil.cpu_freq().current if psutil.cpu_freq() else None,
                "cpu_usage_percent": psutil.cpu_percent(interval=1)
            }
            
            # Memory information
            memory = psutil.virtual_memory()
            memory_info = {
                "total_gb": round(memory.total / (1024**3), 2),
                "available_gb": round(memory.available / (1024**3), 2),
                "used_gb": round(memory.used / (1024**3), 2),
                "percentage": memory.percent
            }
            
            # Disk information
            disk = psutil.disk_usage('/')
            disk_info = {
                "total_gb": round(disk.total / (1024**3), 2),
                "used_gb": round(disk.used / (1024**3), 2),
                "free_gb": round(disk.free / (1024**3), 2),
                "percentage": round((disk.used / disk.total) * 100, 2)
            }
            
            # Network information
            network = psutil.net_io_counters()
            network_info = {
                "bytes_sent": network.bytes_sent,
                "bytes_received": network.bytes_recv,
                "packets_sent": network.packets_sent,
                "packets_received": network.packets_recv
            }
            
            return {
                "system": system_info,
                "cpu": cpu_info,
                "memory": memory_info,
                "disk": disk_info,
                "network": network_info,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error getting system info: {str(e)}")
            raise SystemError(f"Failed to get system info: {str(e)}")
    
    async def get_database_stats(self) -> Dict[str, Any]:
        """Get database statistics and health"""
        try:
            # Basic connection test
            connection_healthy = True
            try:
                await self.db.execute(select(1))
            except Exception:
                connection_healthy = False
            
            if not connection_healthy:
                return {
                    "healthy": False,
                    "error": "Database connection failed",
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            # Table statistics
            stats = {}
            
            # Users table
            user_count = await self.db.execute(select(func.count(User.id)))
            stats["users"] = {
                "total": user_count.scalar(),
                "active_today": 0  # Would need activity tracking
            }
            
            # Conversations table
            conv_count = await self.db.execute(select(func.count(Conversation.id)))
            stats["conversations"] = {
                "total": conv_count.scalar()
            }
            
            # Messages table
            msg_count = await self.db.execute(select(func.count(Message.id)))
            stats["messages"] = {
                "total": msg_count.scalar()
            }
            
            # Database size (PostgreSQL specific)
            try:
                size_query = text(
                    "SELECT pg_size_pretty(pg_database_size(current_database())) as size"
                )
                size_result = await self.db.execute(size_query)
                db_size = size_result.scalar()
            except Exception:
                db_size = "Unknown"
            
            return {
                "healthy": True,
                "connection": "active",
                "size": db_size,
                "tables": stats,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error getting database stats: {str(e)}")
            raise SystemError(f"Failed to get database stats: {str(e)}")
    
    async def get_performance_metrics(self) -> Dict[str, Any]:
        """Get system performance metrics"""
        try:
            # CPU usage over time
            cpu_percent = psutil.cpu_percent(interval=1, percpu=True)
            
            # Memory usage
            memory = psutil.virtual_memory()
            
            # Disk I/O
            disk_io = psutil.disk_io_counters()
            
            # Network I/O
            network_io = psutil.net_io_counters()
            
            # Process information
            current_process = psutil.Process()
            process_info = {
                "cpu_percent": current_process.cpu_percent(),
                "memory_mb": round(current_process.memory_info().rss / (1024**2), 2),
                "threads": current_process.num_threads(),
                "open_files": len(current_process.open_files()),
                "connections": len(current_process.connections())
            }
            
            return {
                "cpu": {
                    "overall_percent": sum(cpu_percent) / len(cpu_percent),
                    "per_core": cpu_percent,
                    "load_average": psutil.getloadavg() if hasattr(psutil, 'getloadavg') else None
                },
                "memory": {
                    "total_mb": round(memory.total / (1024**2), 2),
                    "available_mb": round(memory.available / (1024**2), 2),
                    "used_percent": memory.percent
                },
                "disk_io": {
                    "read_bytes": disk_io.read_bytes if disk_io else 0,
                    "write_bytes": disk_io.write_bytes if disk_io else 0,
                    "read_count": disk_io.read_count if disk_io else 0,
                    "write_count": disk_io.write_count if disk_io else 0
                },
                "network_io": {
                    "bytes_sent": network_io.bytes_sent,
                    "bytes_recv": network_io.bytes_recv,
                    "packets_sent": network_io.packets_sent,
                    "packets_recv": network_io.packets_recv
                },
                "process": process_info,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Error getting performance metrics: {str(e)}")
            raise SystemError(f"Failed to get performance metrics: {str(e)}")
    
    async def check_service_health(self) -> Dict[str, Any]:
        """Check health of all system services"""
        try:
            health_status = {
                "overall": "healthy",
                "services": {},
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Database health
            try:
                await self.db.execute(select(1))
                health_status["services"]["database"] = {
                    "status": "healthy",
                    "response_time_ms": 0  # Would measure actual response time
                }
            except Exception as e:
                health_status["services"]["database"] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
                health_status["overall"] = "degraded"
            
            # Redis health (if configured)
            try:
                # This would check Redis connection if configured
                health_status["services"]["redis"] = {
                    "status": "not_configured"
                }
            except Exception as e:
                health_status["services"]["redis"] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
            
            # File system health
            try:
                # Check if we can write to temp directory
                temp_file = Path("/tmp/health_check.txt")
                temp_file.write_text("health check")
                temp_file.unlink()
                
                health_status["services"]["filesystem"] = {
                    "status": "healthy"
                }
            except Exception as e:
                health_status["services"]["filesystem"] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
                health_status["overall"] = "degraded"
            
            # External services (placeholder)
            health_status["services"]["whatsapp_api"] = {
                "status": "unknown",
                "note": "External service check not implemented"
            }
            
            health_status["services"]["ai_service"] = {
                "status": "unknown",
                "note": "AI service check not implemented"
            }
            
            return health_status
            
        except Exception as e:
            self.logger.error(f"Error checking service health: {str(e)}")
            return {
                "overall": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def get_logs(
        self,
        level: str = "INFO",
        limit: int = 100,
        service: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get system logs"""
        try:
            # In a real implementation, this would read from log files or log aggregation service
            # For now, return placeholder data
            logs = [
                {
                    "timestamp": datetime.utcnow().isoformat(),
                    "level": "INFO",
                    "service": "system",
                    "message": "System health check completed",
                    "details": {}
                }
            ]
            
            self.logger.info(f"Logs requested: level={level}, limit={limit}, service={service}")
            
            return logs
            
        except Exception as e:
            self.logger.error(f"Error getting logs: {str(e)}")
            raise SystemError(f"Failed to get logs: {str(e)}")
    
    async def restart_service(self, service_name: str) -> Dict[str, Any]:
        """Restart a specific service (placeholder)"""
        try:
            # In a real implementation, this would restart actual services
            # For now, just log the action
            
            self.logger.info(f"Service restart requested: {service_name}")
            
            return {
                "service": service_name,
                "action": "restart",
                "status": "completed",
                "timestamp": datetime.utcnow().isoformat(),
                "note": "Service restart simulation - not implemented"
            }
            
        except Exception as e:
            self.logger.error(f"Error restarting service {service_name}: {str(e)}")
            raise SystemError(f"Failed to restart service {service_name}: {str(e)}")
    
    async def backup_database(self) -> Dict[str, Any]:
        """Create database backup (placeholder)"""
        try:
            # In a real implementation, this would create actual database backup
            backup_info = {
                "backup_id": f"backup_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
                "status": "completed",
                "size_mb": 0,  # Would be actual backup size
                "location": "/backups/",  # Would be actual backup location
                "timestamp": datetime.utcnow().isoformat(),
                "note": "Database backup simulation - not implemented"
            }
            
            self.logger.info(f"Database backup created: {backup_info['backup_id']}")
            
            return backup_info
            
        except Exception as e:
            self.logger.error(f"Error creating database backup: {str(e)}")
            raise SystemError(f"Failed to create database backup: {str(e)}")
    
    async def get_configuration(self) -> Dict[str, Any]:
        """Get system configuration (safe values only)"""
        try:
            # Return safe configuration values (no secrets)
            config = {
                "environment": getattr(settings, 'ENVIRONMENT', 'development'),
                "debug": getattr(settings, 'DEBUG', False),
                "api_version": "v1",
                "database": {
                    "type": "postgresql",
                    "pool_size": getattr(settings, 'DATABASE_POOL_SIZE', 10)
                },
                "features": {
                    "whatsapp_integration": True,
                    "ai_responses": True,
                    "file_uploads": True,
                    "subscriptions": True
                },
                "limits": {
                    "max_file_size_mb": 10,
                    "max_message_length": 4000,
                    "rate_limit_per_minute": 60
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
            return config
            
        except Exception as e:
            self.logger.error(f"Error getting configuration: {str(e)}")
            raise SystemError(f"Failed to get configuration: {str(e)}")
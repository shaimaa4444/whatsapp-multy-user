"""Advanced monitoring and alerting system for performance optimization."""

import asyncio
import logging
import psutil
import time
import json
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from collections import deque, defaultdict
import statistics
from app.core.cache import cache_manager
from app.core.performance import performance_monitor
from app.core.database_optimizer import db_optimizer
from app.core.network_optimizer import network_optimizer

logger = logging.getLogger(__name__)

class AlertLevel(Enum):
    """Alert severity levels."""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

class MetricType(Enum):
    """Types of metrics to monitor."""
    SYSTEM = "system"
    APPLICATION = "application"
    DATABASE = "database"
    NETWORK = "network"
    BUSINESS = "business"

@dataclass
class Alert:
    """Alert configuration and state."""
    name: str
    level: AlertLevel
    message: str
    metric_type: MetricType
    threshold: float
    current_value: float
    timestamp: datetime
    resolved: bool = False
    resolution_time: Optional[datetime] = None
    count: int = 1
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class MetricThreshold:
    """Metric threshold configuration."""
    name: str
    warning_threshold: float
    error_threshold: float
    critical_threshold: float
    comparison: str = "greater"  # greater, less, equal
    window_size: int = 5  # Number of samples to consider
    enabled: bool = True

class AdvancedMonitor:
    """Advanced monitoring system with alerting and analytics."""
    
    def __init__(self):
        self.metrics_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []
        self.thresholds: Dict[str, MetricThreshold] = {}
        self.alert_callbacks: List[Callable] = []
        self.monitoring_tasks: List[asyncio.Task] = []
        self.stats = {
            'total_alerts': 0,
            'active_alerts': 0,
            'resolved_alerts': 0,
            'monitoring_uptime': 0,
            'last_health_check': None
        }
        self.start_time = datetime.utcnow()
        self._setup_default_thresholds()
    
    def _setup_default_thresholds(self):
        """Setup default monitoring thresholds."""
        self.thresholds.update({
            # System metrics
            'cpu_usage': MetricThreshold(
                name='cpu_usage',
                warning_threshold=70.0,
                error_threshold=85.0,
                critical_threshold=95.0
            ),
            'memory_usage': MetricThreshold(
                name='memory_usage',
                warning_threshold=75.0,
                error_threshold=90.0,
                critical_threshold=98.0
            ),
            'disk_usage': MetricThreshold(
                name='disk_usage',
                warning_threshold=80.0,
                error_threshold=90.0,
                critical_threshold=95.0
            ),
            
            # Application metrics
            'response_time': MetricThreshold(
                name='response_time',
                warning_threshold=1000.0,  # 1 second
                error_threshold=3000.0,    # 3 seconds
                critical_threshold=5000.0  # 5 seconds
            ),
            'error_rate': MetricThreshold(
                name='error_rate',
                warning_threshold=5.0,   # 5%
                error_threshold=10.0,    # 10%
                critical_threshold=25.0  # 25%
            ),
            'active_connections': MetricThreshold(
                name='active_connections',
                warning_threshold=80.0,   # 80% of max
                error_threshold=90.0,     # 90% of max
                critical_threshold=95.0   # 95% of max
            ),
            
            # Database metrics
            'db_connection_usage': MetricThreshold(
                name='db_connection_usage',
                warning_threshold=70.0,
                error_threshold=85.0,
                critical_threshold=95.0
            ),
            'slow_query_count': MetricThreshold(
                name='slow_query_count',
                warning_threshold=10.0,
                error_threshold=25.0,
                critical_threshold=50.0
            ),
            
            # Network metrics
            'network_latency': MetricThreshold(
                name='network_latency',
                warning_threshold=200.0,  # 200ms
                error_threshold=500.0,    # 500ms
                critical_threshold=1000.0 # 1s
            ),
            'failed_requests': MetricThreshold(
                name='failed_requests',
                warning_threshold=5.0,    # 5%
                error_threshold=15.0,     # 15%
                critical_threshold=30.0   # 30%
            )
        })
    
    async def start_monitoring(self):
        """Start all monitoring tasks."""
        try:
            logger.info("Starting advanced monitoring system...")
            
            # Start system monitoring
            task1 = asyncio.create_task(self._monitor_system_metrics())
            self.monitoring_tasks.append(task1)
            
            # Start application monitoring
            task2 = asyncio.create_task(self._monitor_application_metrics())
            self.monitoring_tasks.append(task2)
            
            # Start database monitoring
            task3 = asyncio.create_task(self._monitor_database_metrics())
            self.monitoring_tasks.append(task3)
            
            # Start network monitoring
            task4 = asyncio.create_task(self._monitor_network_metrics())
            self.monitoring_tasks.append(task4)
            
            # Start alert processor
            task5 = asyncio.create_task(self._process_alerts())
            self.monitoring_tasks.append(task5)
            
            # Start health check
            task6 = asyncio.create_task(self._health_check_loop())
            self.monitoring_tasks.append(task6)
            
            logger.info("Advanced monitoring system started successfully")
            
        except Exception as e:
            logger.error(f"Error starting monitoring system: {e}")
    
    async def _monitor_system_metrics(self):
        """Monitor system-level metrics."""
        while True:
            try:
                await asyncio.sleep(30)  # Check every 30 seconds
                
                # CPU usage
                cpu_percent = psutil.cpu_percent(interval=1)
                await self._record_metric('cpu_usage', cpu_percent, MetricType.SYSTEM)
                
                # Memory usage
                memory = psutil.virtual_memory()
                memory_percent = memory.percent
                await self._record_metric('memory_usage', memory_percent, MetricType.SYSTEM)
                
                # Disk usage
                disk = psutil.disk_usage('/')
                disk_percent = (disk.used / disk.total) * 100
                await self._record_metric('disk_usage', disk_percent, MetricType.SYSTEM)
                
                # Network I/O
                net_io = psutil.net_io_counters()
                await self._record_metric('network_bytes_sent', net_io.bytes_sent, MetricType.SYSTEM)
                await self._record_metric('network_bytes_recv', net_io.bytes_recv, MetricType.SYSTEM)
                
                # Process count
                process_count = len(psutil.pids())
                await self._record_metric('process_count', process_count, MetricType.SYSTEM)
                
            except Exception as e:
                logger.error(f"Error monitoring system metrics: {e}")
                await asyncio.sleep(60)  # Wait longer on error
    
    async def _monitor_application_metrics(self):
        """Monitor application-level metrics."""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                # Get performance stats
                perf_stats = performance_monitor.get_stats()
                
                # Response time
                if 'avg_response_time' in perf_stats:
                    await self._record_metric(
                        'response_time',
                        perf_stats['avg_response_time'],
                        MetricType.APPLICATION
                    )
                
                # Error rate
                if 'total_requests' in perf_stats and perf_stats['total_requests'] > 0:
                    error_rate = (perf_stats.get('failed_requests', 0) / perf_stats['total_requests']) * 100
                    await self._record_metric('error_rate', error_rate, MetricType.APPLICATION)
                
                # Memory usage by application
                process = psutil.Process()
                app_memory = process.memory_info().rss / 1024 / 1024  # MB
                await self._record_metric('app_memory_usage', app_memory, MetricType.APPLICATION)
                
                # Cache hit rate
                cache_stats = await cache_manager.get_stats()
                if cache_stats and 'hit_rate' in cache_stats:
                    await self._record_metric('cache_hit_rate', cache_stats['hit_rate'], MetricType.APPLICATION)
                
            except Exception as e:
                logger.error(f"Error monitoring application metrics: {e}")
                await asyncio.sleep(60)
    
    async def _monitor_database_metrics(self):
        """Monitor database-level metrics."""
        while True:
            try:
                await asyncio.sleep(120)  # Check every 2 minutes
                
                # Get database stats
                db_stats = db_optimizer.get_stats()
                
                # Slow queries
                if 'slow_queries' in db_stats:
                    await self._record_metric(
                        'slow_query_count',
                        len(db_stats['slow_queries']),
                        MetricType.DATABASE
                    )
                
                # Connection pool usage (simulated)
                # In real implementation, get from actual connection pool
                connection_usage = 45.0  # Placeholder
                await self._record_metric('db_connection_usage', connection_usage, MetricType.DATABASE)
                
            except Exception as e:
                logger.error(f"Error monitoring database metrics: {e}")
                await asyncio.sleep(120)
    
    async def _monitor_network_metrics(self):
        """Monitor network-level metrics."""
        while True:
            try:
                await asyncio.sleep(90)  # Check every 90 seconds
                
                # Get network stats
                network_stats = await network_optimizer.get_stats()
                
                if 'global_stats' in network_stats:
                    stats = network_stats['global_stats']
                    
                    # Network latency
                    if 'avg_response_time' in stats:
                        await self._record_metric(
                            'network_latency',
                            stats['avg_response_time'],
                            MetricType.NETWORK
                        )
                    
                    # Failed request rate
                    if 'total_requests' in stats and stats['total_requests'] > 0:
                        failed_rate = (stats.get('failed_requests', 0) / stats['total_requests']) * 100
                        await self._record_metric('failed_requests', failed_rate, MetricType.NETWORK)
                
            except Exception as e:
                logger.error(f"Error monitoring network metrics: {e}")
                await asyncio.sleep(90)
    
    async def _record_metric(self, name: str, value: float, metric_type: MetricType):
        """Record a metric value and check thresholds."""
        try:
            # Store metric
            timestamp = datetime.utcnow()
            metric_data = {
                'value': value,
                'timestamp': timestamp.isoformat(),
                'type': metric_type.value
            }
            
            self.metrics_history[name].append(metric_data)
            
            # Cache recent metrics
            await cache_manager.set(
                f"metric:{name}:latest",
                metric_data,
                expire=300
            )
            
            # Check thresholds
            await self._check_threshold(name, value, metric_type)
            
        except Exception as e:
            logger.error(f"Error recording metric {name}: {e}")
    
    async def _check_threshold(self, metric_name: str, value: float, metric_type: MetricType):
        """Check if metric value exceeds thresholds."""
        try:
            if metric_name not in self.thresholds:
                return
            
            threshold = self.thresholds[metric_name]
            if not threshold.enabled:
                return
            
            # Get recent values for window analysis
            recent_values = [m['value'] for m in list(self.metrics_history[metric_name])[-threshold.window_size:]]
            
            if len(recent_values) < threshold.window_size:
                return
            
            # Calculate average over window
            avg_value = statistics.mean(recent_values)
            
            # Determine alert level
            alert_level = None
            if threshold.comparison == "greater":
                if avg_value >= threshold.critical_threshold:
                    alert_level = AlertLevel.CRITICAL
                elif avg_value >= threshold.error_threshold:
                    alert_level = AlertLevel.ERROR
                elif avg_value >= threshold.warning_threshold:
                    alert_level = AlertLevel.WARNING
            elif threshold.comparison == "less":
                if avg_value <= threshold.critical_threshold:
                    alert_level = AlertLevel.CRITICAL
                elif avg_value <= threshold.error_threshold:
                    alert_level = AlertLevel.ERROR
                elif avg_value <= threshold.warning_threshold:
                    alert_level = AlertLevel.WARNING
            
            # Create or update alert
            if alert_level:
                await self._create_alert(
                    name=f"{metric_name}_threshold",
                    level=alert_level,
                    message=f"{metric_name} is {avg_value:.2f} (threshold: {getattr(threshold, f'{alert_level.value}_threshold')})",
                    metric_type=metric_type,
                    threshold=getattr(threshold, f'{alert_level.value}_threshold'),
                    current_value=avg_value
                )
            else:
                # Resolve alert if it exists
                alert_key = f"{metric_name}_threshold"
                if alert_key in self.active_alerts:
                    await self._resolve_alert(alert_key)
            
        except Exception as e:
            logger.error(f"Error checking threshold for {metric_name}: {e}")
    
    async def _create_alert(self, name: str, level: AlertLevel, message: str, 
                          metric_type: MetricType, threshold: float, current_value: float):
        """Create or update an alert."""
        try:
            timestamp = datetime.utcnow()
            
            if name in self.active_alerts:
                # Update existing alert
                alert = self.active_alerts[name]
                alert.count += 1
                alert.current_value = current_value
                alert.timestamp = timestamp
            else:
                # Create new alert
                alert = Alert(
                    name=name,
                    level=level,
                    message=message,
                    metric_type=metric_type,
                    threshold=threshold,
                    current_value=current_value,
                    timestamp=timestamp
                )
                
                self.active_alerts[name] = alert
                self.alert_history.append(alert)
                self.stats['total_alerts'] += 1
                self.stats['active_alerts'] += 1
                
                logger.warning(f"Alert created: {alert.level.value.upper()} - {alert.message}")
                
                # Trigger alert callbacks
                for callback in self.alert_callbacks:
                    try:
                        await callback(alert)
                    except Exception as e:
                        logger.error(f"Error in alert callback: {e}")
            
            # Cache alert
            await cache_manager.set(
                f"alert:{name}",
                {
                    'name': alert.name,
                    'level': alert.level.value,
                    'message': alert.message,
                    'timestamp': alert.timestamp.isoformat(),
                    'count': alert.count
                },
                expire=3600
            )
            
        except Exception as e:
            logger.error(f"Error creating alert {name}: {e}")
    
    async def _resolve_alert(self, name: str):
        """Resolve an active alert."""
        try:
            if name in self.active_alerts:
                alert = self.active_alerts[name]
                alert.resolved = True
                alert.resolution_time = datetime.utcnow()
                
                del self.active_alerts[name]
                self.stats['active_alerts'] -= 1
                self.stats['resolved_alerts'] += 1
                
                logger.info(f"Alert resolved: {alert.name}")
                
                # Remove from cache
                await cache_manager.delete(f"alert:{name}")
            
        except Exception as e:
            logger.error(f"Error resolving alert {name}: {e}")
    
    async def _process_alerts(self):
        """Process and manage alerts."""
        while True:
            try:
                await asyncio.sleep(300)  # Process every 5 minutes
                
                # Auto-resolve old alerts
                current_time = datetime.utcnow()
                alerts_to_resolve = []
                
                for name, alert in self.active_alerts.items():
                    # Auto-resolve alerts older than 1 hour if metric is back to normal
                    if (current_time - alert.timestamp).total_seconds() > 3600:
                        alerts_to_resolve.append(name)
                
                for name in alerts_to_resolve:
                    await self._resolve_alert(name)
                
                # Clean up old alert history (keep last 1000)
                if len(self.alert_history) > 1000:
                    self.alert_history = self.alert_history[-1000:]
                
            except Exception as e:
                logger.error(f"Error processing alerts: {e}")
                await asyncio.sleep(60)
    
    async def _health_check_loop(self):
        """Continuous health check and uptime tracking."""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                # Update uptime
                uptime = (datetime.utcnow() - self.start_time).total_seconds()
                self.stats['monitoring_uptime'] = uptime
                self.stats['last_health_check'] = datetime.utcnow().isoformat()
                
                # Cache health status
                health_status = {
                    'status': 'healthy',
                    'uptime_seconds': uptime,
                    'active_alerts': len(self.active_alerts),
                    'monitoring_tasks': len([t for t in self.monitoring_tasks if not t.done()]),
                    'timestamp': datetime.utcnow().isoformat()
                }
                
                await cache_manager.set(
                    'monitoring_health',
                    health_status,
                    expire=120
                )
                
            except Exception as e:
                logger.error(f"Error in health check: {e}")
                await asyncio.sleep(60)
    
    def add_alert_callback(self, callback: Callable):
        """Add a callback function for alert notifications."""
        self.alert_callbacks.append(callback)
    
    async def get_dashboard_data(self) -> Dict[str, Any]:
        """Get comprehensive dashboard data."""
        try:
            # Recent metrics
            recent_metrics = {}
            for name, history in self.metrics_history.items():
                if history:
                    recent_metrics[name] = {
                        'current': history[-1]['value'],
                        'trend': [m['value'] for m in list(history)[-10:]],  # Last 10 values
                        'timestamp': history[-1]['timestamp']
                    }
            
            # Active alerts summary
            alerts_by_level = defaultdict(int)
            for alert in self.active_alerts.values():
                alerts_by_level[alert.level.value] += 1
            
            return {
                'metrics': recent_metrics,
                'alerts': {
                    'active': len(self.active_alerts),
                    'by_level': dict(alerts_by_level),
                    'recent': [
                        {
                            'name': alert.name,
                            'level': alert.level.value,
                            'message': alert.message,
                            'timestamp': alert.timestamp.isoformat(),
                            'count': alert.count
                        }
                        for alert in list(self.active_alerts.values())[-10:]
                    ]
                },
                'stats': self.stats,
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting dashboard data: {e}")
            return {'error': str(e)}
    
    async def cleanup(self):
        """Cleanup monitoring resources."""
        try:
            logger.info("Cleaning up advanced monitoring system...")
            
            # Cancel all monitoring tasks
            for task in self.monitoring_tasks:
                task.cancel()
            
            # Save final stats
            final_stats = {
                'stats': self.stats,
                'active_alerts': len(self.active_alerts),
                'total_metrics': sum(len(history) for history in self.metrics_history.values()),
                'shutdown_time': datetime.utcnow().isoformat()
            }
            
            await cache_manager.set(
                'monitoring_final_stats',
                final_stats,
                expire=86400
            )
            
            logger.info("Advanced monitoring cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during monitoring cleanup: {e}")

# Global advanced monitor instance
advanced_monitor = AdvancedMonitor()

# Initialization functions
async def init_advanced_monitoring():
    """Initialize advanced monitoring system."""
    try:
        logger.info("Initializing advanced monitoring system...")
        await advanced_monitor.start_monitoring()
        logger.info("Advanced monitoring system initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize advanced monitoring: {e}")

async def cleanup_advanced_monitoring():
    """Cleanup advanced monitoring system."""
    try:
        logger.info("Cleaning up advanced monitoring system...")
        await advanced_monitor.cleanup()
        logger.info("Advanced monitoring cleanup completed")
    except Exception as e:
        logger.error(f"Error during advanced monitoring cleanup: {e}")

# Utility functions
async def get_monitoring_dashboard() -> Dict[str, Any]:
    """Get monitoring dashboard data."""
    return await advanced_monitor.get_dashboard_data()

async def add_custom_alert_callback(callback: Callable):
    """Add custom alert callback."""
    advanced_monitor.add_alert_callback(callback)
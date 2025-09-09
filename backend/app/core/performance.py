"""Performance optimization utilities and monitoring."""

import asyncio
import gc
import psutil
import time
import threading
from typing import Dict, List, Any, Optional, Callable, Union
from dataclasses import dataclass, field
from collections import defaultdict, deque
from functools import wraps, lru_cache
from contextlib import contextmanager
import cProfile
import pstats
import io
from memory_profiler import profile as memory_profile
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)

@dataclass
class PerformanceMetrics:
    """Performance metrics tracking."""
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    memory_available: float = 0.0
    disk_usage: float = 0.0
    network_io: Dict[str, int] = field(default_factory=dict)
    disk_io: Dict[str, int] = field(default_factory=dict)
    active_connections: int = 0
    request_count: int = 0
    error_count: int = 0
    response_times: deque = field(default_factory=lambda: deque(maxlen=1000))
    timestamp: float = field(default_factory=time.time)
    
    @property
    def average_response_time(self) -> float:
        """Get average response time."""
        if not self.response_times:
            return 0.0
        return sum(self.response_times) / len(self.response_times)
    
    @property
    def error_rate(self) -> float:
        """Get error rate."""
        if self.request_count == 0:
            return 0.0
        return self.error_count / self.request_count

class PerformanceMonitor:
    """System performance monitoring."""
    
    def __init__(self, collection_interval: float = 60.0):
        self.collection_interval = collection_interval
        self.metrics_history: deque = deque(maxlen=1440)  # 24 hours of data
        self.current_metrics = PerformanceMetrics()
        self.monitoring_task: Optional[asyncio.Task] = None
        self.process = psutil.Process()
        
        # Performance thresholds
        self.cpu_threshold = 80.0
        self.memory_threshold = 85.0
        self.disk_threshold = 90.0
        self.response_time_threshold = 5000.0  # ms
        self.error_rate_threshold = 0.05  # 5%
        
        # Alert callbacks
        self.alert_callbacks: List[Callable] = []
    
    async def start_monitoring(self):
        """Start performance monitoring."""
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        logger.info("Performance monitoring started")
    
    async def stop_monitoring(self):
        """Stop performance monitoring."""
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        logger.info("Performance monitoring stopped")
    
    def add_alert_callback(self, callback: Callable[[PerformanceMetrics], None]):
        """Add alert callback."""
        self.alert_callbacks.append(callback)
    
    async def _monitoring_loop(self):
        """Main monitoring loop."""
        while True:
            try:
                await self._collect_metrics()
                await self._check_thresholds()
                await asyncio.sleep(self.collection_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Performance monitoring error: {e}")
                await asyncio.sleep(5)
    
    async def _collect_metrics(self):
        """Collect system metrics."""
        try:
            # CPU usage
            self.current_metrics.cpu_usage = self.process.cpu_percent()
            
            # Memory usage
            memory_info = self.process.memory_info()
            system_memory = psutil.virtual_memory()
            self.current_metrics.memory_usage = (memory_info.rss / system_memory.total) * 100
            self.current_metrics.memory_available = system_memory.available
            
            # Disk usage
            disk_usage = psutil.disk_usage('/')
            self.current_metrics.disk_usage = (disk_usage.used / disk_usage.total) * 100
            
            # Network I/O
            net_io = psutil.net_io_counters()
            if net_io:
                self.current_metrics.network_io = {
                    'bytes_sent': net_io.bytes_sent,
                    'bytes_recv': net_io.bytes_recv,
                    'packets_sent': net_io.packets_sent,
                    'packets_recv': net_io.packets_recv
                }
            
            # Disk I/O
            disk_io = psutil.disk_io_counters()
            if disk_io:
                self.current_metrics.disk_io = {
                    'read_bytes': disk_io.read_bytes,
                    'write_bytes': disk_io.write_bytes,
                    'read_count': disk_io.read_count,
                    'write_count': disk_io.write_count
                }
            
            # Update timestamp
            self.current_metrics.timestamp = time.time()
            
            # Store in history
            self.metrics_history.append(self.current_metrics)
            
        except Exception as e:
            logger.error(f"Failed to collect metrics: {e}")
    
    async def _check_thresholds(self):
        """Check performance thresholds and trigger alerts."""
        alerts = []
        
        if self.current_metrics.cpu_usage > self.cpu_threshold:
            alerts.append(f"High CPU usage: {self.current_metrics.cpu_usage:.1f}%")
        
        if self.current_metrics.memory_usage > self.memory_threshold:
            alerts.append(f"High memory usage: {self.current_metrics.memory_usage:.1f}%")
        
        if self.current_metrics.disk_usage > self.disk_threshold:
            alerts.append(f"High disk usage: {self.current_metrics.disk_usage:.1f}%")
        
        if self.current_metrics.average_response_time > self.response_time_threshold:
            alerts.append(f"High response time: {self.current_metrics.average_response_time:.1f}ms")
        
        if self.current_metrics.error_rate > self.error_rate_threshold:
            alerts.append(f"High error rate: {self.current_metrics.error_rate:.2%}")
        
        if alerts:
            logger.warning(f"Performance alerts: {'; '.join(alerts)}")
            
            # Trigger alert callbacks
            for callback in self.alert_callbacks:
                try:
                    await callback(self.current_metrics)
                except Exception as e:
                    logger.error(f"Alert callback error: {e}")
    
    def record_request(self, response_time: float, success: bool = True):
        """Record request metrics."""
        self.current_metrics.request_count += 1
        self.current_metrics.response_times.append(response_time)
        
        if not success:
            self.current_metrics.error_count += 1
    
    def get_current_metrics(self) -> PerformanceMetrics:
        """Get current performance metrics."""
        return self.current_metrics
    
    def get_metrics_history(self, hours: int = 1) -> List[PerformanceMetrics]:
        """Get metrics history for specified hours."""
        cutoff_time = time.time() - (hours * 3600)
        return [m for m in self.metrics_history if m.timestamp > cutoff_time]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get performance statistics."""
        if not self.metrics_history:
            return {}
        
        recent_metrics = self.get_metrics_history(1)  # Last hour
        
        return {
            'current': {
                'cpu_usage': self.current_metrics.cpu_usage,
                'memory_usage': self.current_metrics.memory_usage,
                'disk_usage': self.current_metrics.disk_usage,
                'average_response_time': self.current_metrics.average_response_time,
                'error_rate': self.current_metrics.error_rate,
                'active_connections': self.current_metrics.active_connections
            },
            'hourly_averages': {
                'cpu_usage': sum(m.cpu_usage for m in recent_metrics) / len(recent_metrics) if recent_metrics else 0,
                'memory_usage': sum(m.memory_usage for m in recent_metrics) / len(recent_metrics) if recent_metrics else 0,
                'response_time': sum(m.average_response_time for m in recent_metrics) / len(recent_metrics) if recent_metrics else 0
            },
            'totals': {
                'requests': self.current_metrics.request_count,
                'errors': self.current_metrics.error_count
            }
        }

class QueryOptimizer:
    """Database query optimization utilities."""
    
    def __init__(self):
        self.query_stats: Dict[str, Dict] = defaultdict(lambda: {
            'count': 0,
            'total_time': 0.0,
            'avg_time': 0.0,
            'max_time': 0.0,
            'min_time': float('inf')
        })
        self.slow_query_threshold = 1000.0  # ms
        self.slow_queries: List[Dict] = []
    
    def record_query(self, query: str, execution_time: float):
        """Record query execution statistics."""
        # Normalize query for statistics
        normalized_query = self._normalize_query(query)
        
        stats = self.query_stats[normalized_query]
        stats['count'] += 1
        stats['total_time'] += execution_time
        stats['avg_time'] = stats['total_time'] / stats['count']
        stats['max_time'] = max(stats['max_time'], execution_time)
        stats['min_time'] = min(stats['min_time'], execution_time)
        
        # Track slow queries
        if execution_time > self.slow_query_threshold:
            self.slow_queries.append({
                'query': query,
                'execution_time': execution_time,
                'timestamp': time.time()
            })
            
            # Keep only recent slow queries
            cutoff_time = time.time() - 3600  # 1 hour
            self.slow_queries = [q for q in self.slow_queries if q['timestamp'] > cutoff_time]
    
    def _normalize_query(self, query: str) -> str:
        """Normalize query for statistics grouping."""
        # Remove values and normalize whitespace
        import re
        normalized = re.sub(r'\$\d+', '?', query)
        normalized = re.sub(r'\s+', ' ', normalized)
        return normalized.strip().upper()
    
    def get_slow_queries(self) -> List[Dict]:
        """Get recent slow queries."""
        return sorted(self.slow_queries, key=lambda x: x['execution_time'], reverse=True)
    
    def get_query_stats(self) -> Dict[str, Any]:
        """Get query statistics."""
        # Top queries by frequency
        top_by_count = sorted(
            self.query_stats.items(),
            key=lambda x: x[1]['count'],
            reverse=True
        )[:10]
        
        # Top queries by average time
        top_by_time = sorted(
            self.query_stats.items(),
            key=lambda x: x[1]['avg_time'],
            reverse=True
        )[:10]
        
        return {
            'total_queries': sum(stats['count'] for stats in self.query_stats.values()),
            'unique_queries': len(self.query_stats),
            'slow_queries_count': len(self.slow_queries),
            'top_by_frequency': [{
                'query': query[:100] + '...' if len(query) > 100 else query,
                'count': stats['count'],
                'avg_time': stats['avg_time']
            } for query, stats in top_by_count],
            'top_by_time': [{
                'query': query[:100] + '...' if len(query) > 100 else query,
                'avg_time': stats['avg_time'],
                'count': stats['count']
            } for query, stats in top_by_time]
        }

class MemoryManager:
    """Memory management and optimization."""
    
    def __init__(self):
        self.gc_threshold = 85.0  # Memory usage percentage
        self.gc_interval = 300  # 5 minutes
        self.gc_task: Optional[asyncio.Task] = None
        self.memory_pools: Dict[str, List] = defaultdict(list)
        self.pool_limits: Dict[str, int] = {
            'connections': 1000,
            'queries': 500,
            'responses': 200
        }
    
    async def start_gc_monitoring(self):
        """Start garbage collection monitoring."""
        self.gc_task = asyncio.create_task(self._gc_loop())
        logger.info("Memory management started")
    
    async def stop_gc_monitoring(self):
        """Stop garbage collection monitoring."""
        if self.gc_task:
            self.gc_task.cancel()
            try:
                await self.gc_task
            except asyncio.CancelledError:
                pass
        logger.info("Memory management stopped")
    
    async def _gc_loop(self):
        """Garbage collection monitoring loop."""
        while True:
            try:
                await self._check_memory_usage()
                await asyncio.sleep(self.gc_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Memory management error: {e}")
                await asyncio.sleep(30)
    
    async def _check_memory_usage(self):
        """Check memory usage and trigger GC if needed."""
        memory_percent = psutil.virtual_memory().percent
        
        if memory_percent > self.gc_threshold:
            logger.info(f"High memory usage ({memory_percent:.1f}%), triggering garbage collection")
            
            # Force garbage collection
            collected = gc.collect()
            
            # Clean memory pools
            self._clean_memory_pools()
            
            new_memory_percent = psutil.virtual_memory().percent
            logger.info(f"GC completed: collected {collected} objects, memory: {memory_percent:.1f}% -> {new_memory_percent:.1f}%")
    
    def _clean_memory_pools(self):
        """Clean memory pools."""
        for pool_name, pool in self.memory_pools.items():
            limit = self.pool_limits.get(pool_name, 100)
            if len(pool) > limit:
                # Keep only the most recent items
                self.memory_pools[pool_name] = pool[-limit:]
                logger.debug(f"Cleaned memory pool '{pool_name}': {len(pool)} -> {len(self.memory_pools[pool_name])}")
    
    def add_to_pool(self, pool_name: str, item: Any):
        """Add item to memory pool."""
        self.memory_pools[pool_name].append(item)
    
    def get_from_pool(self, pool_name: str) -> Optional[Any]:
        """Get item from memory pool."""
        pool = self.memory_pools[pool_name]
        return pool.pop() if pool else None
    
    def get_memory_stats(self) -> Dict[str, Any]:
        """Get memory statistics."""
        process = psutil.Process()
        memory_info = process.memory_info()
        system_memory = psutil.virtual_memory()
        
        return {
            'process': {
                'rss': memory_info.rss,
                'vms': memory_info.vms,
                'percent': process.memory_percent()
            },
            'system': {
                'total': system_memory.total,
                'available': system_memory.available,
                'percent': system_memory.percent,
                'used': system_memory.used,
                'free': system_memory.free
            },
            'pools': {name: len(pool) for name, pool in self.memory_pools.items()},
            'gc_stats': {
                'collections': gc.get_stats(),
                'threshold': gc.get_threshold()
            }
        }

# Performance decorators
def performance_monitor(func_name: str = None):
    """Decorator to monitor function performance."""
    def decorator(func):
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = await func(*args, **kwargs)
                execution_time = (time.time() - start_time) * 1000
                performance_monitor_instance.record_request(execution_time, True)
                return result
            except Exception as e:
                execution_time = (time.time() - start_time) * 1000
                performance_monitor_instance.record_request(execution_time, False)
                raise
        
        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                execution_time = (time.time() - start_time) * 1000
                performance_monitor_instance.record_request(execution_time, True)
                return result
            except Exception as e:
                execution_time = (time.time() - start_time) * 1000
                performance_monitor_instance.record_request(execution_time, False)
                raise
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator

def query_monitor(func):
    """Decorator to monitor database queries."""
    @wraps(func)
    async def wrapper(*args, **kwargs):
        start_time = time.time()
        query = args[0] if args else "Unknown"
        
        try:
            result = await func(*args, **kwargs)
            execution_time = (time.time() - start_time) * 1000
            query_optimizer.record_query(query, execution_time)
            return result
        except Exception as e:
            execution_time = (time.time() - start_time) * 1000
            query_optimizer.record_query(query, execution_time)
            raise
    
    return wrapper

@contextmanager
def profile_code(name: str = "code_block"):
    """Context manager for profiling code blocks."""
    profiler = cProfile.Profile()
    profiler.enable()
    
    start_time = time.time()
    try:
        yield
    finally:
        profiler.disable()
        execution_time = time.time() - start_time
        
        # Generate profile report
        s = io.StringIO()
        ps = pstats.Stats(profiler, stream=s).sort_stats('cumulative')
        ps.print_stats(10)  # Top 10 functions
        
        logger.info(f"Profile '{name}' completed in {execution_time:.3f}s:\n{s.getvalue()}")

# Global instances
performance_monitor_instance = PerformanceMonitor()
query_optimizer = QueryOptimizer()
memory_manager = MemoryManager()

# Cache optimization
class SmartCache:
    """Smart caching with automatic optimization."""
    
    def __init__(self, max_size: int = 1000, ttl: float = 3600):
        self.max_size = max_size
        self.ttl = ttl
        self.cache: Dict[str, Tuple[Any, float, int]] = {}  # value, timestamp, access_count
        self.access_times: Dict[str, deque] = defaultdict(lambda: deque(maxlen=100))
        self.hit_count = 0
        self.miss_count = 0
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache."""
        if key in self.cache:
            value, timestamp, access_count = self.cache[key]
            
            # Check TTL
            if time.time() - timestamp < self.ttl:
                # Update access statistics
                self.cache[key] = (value, timestamp, access_count + 1)
                self.access_times[key].append(time.time())
                self.hit_count += 1
                return value
            else:
                # Expired
                del self.cache[key]
                del self.access_times[key]
        
        self.miss_count += 1
        return None
    
    def set(self, key: str, value: Any):
        """Set value in cache."""
        # Clean expired entries
        self._clean_expired()
        
        # Evict if at capacity
        if len(self.cache) >= self.max_size:
            self._evict_lru()
        
        self.cache[key] = (value, time.time(), 1)
        self.access_times[key].append(time.time())
    
    def _clean_expired(self):
        """Clean expired cache entries."""
        current_time = time.time()
        expired_keys = [
            key for key, (_, timestamp, _) in self.cache.items()
            if current_time - timestamp >= self.ttl
        ]
        
        for key in expired_keys:
            del self.cache[key]
            if key in self.access_times:
                del self.access_times[key]
    
    def _evict_lru(self):
        """Evict least recently used item."""
        if not self.cache:
            return
        
        # Find LRU item based on access frequency and recency
        lru_key = min(
            self.cache.keys(),
            key=lambda k: (
                len(self.access_times[k]),  # Access frequency
                max(self.access_times[k]) if self.access_times[k] else 0  # Last access time
            )
        )
        
        del self.cache[lru_key]
        del self.access_times[lru_key]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total_requests = self.hit_count + self.miss_count
        hit_rate = self.hit_count / total_requests if total_requests > 0 else 0
        
        return {
            'size': len(self.cache),
            'max_size': self.max_size,
            'hit_count': self.hit_count,
            'miss_count': self.miss_count,
            'hit_rate': hit_rate,
            'ttl': self.ttl
        }

# Global smart cache
smart_cache = SmartCache()

# Initialize performance monitoring
async def init_performance_monitoring():
    """Initialize performance monitoring."""
    await performance_monitor_instance.start_monitoring()
    await memory_manager.start_gc_monitoring()
    logger.info("Performance monitoring initialized")

async def cleanup_performance_monitoring():
    """Cleanup performance monitoring."""
    await performance_monitor_instance.stop_monitoring()
    await memory_manager.stop_gc_monitoring()
    logger.info("Performance monitoring cleaned up")
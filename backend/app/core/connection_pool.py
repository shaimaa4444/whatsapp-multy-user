"""Advanced connection pooling and query batching."""

import asyncio
import time
from typing import Dict, List, Any, Optional, Callable, Union, Tuple
from dataclasses import dataclass, field
from collections import defaultdict, deque
from contextlib import asynccontextmanager
import asyncpg
import aioredis
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)

@dataclass
class ConnectionStats:
    """Connection statistics."""
    total_connections: int = 0
    active_connections: int = 0
    idle_connections: int = 0
    failed_connections: int = 0
    total_queries: int = 0
    failed_queries: int = 0
    average_query_time: float = 0.0
    query_times: deque = field(default_factory=lambda: deque(maxlen=1000))
    created_at: float = field(default_factory=time.time)
    
    def record_query(self, query_time: float, success: bool = True):
        """Record query execution."""
        self.total_queries += 1
        self.query_times.append(query_time)
        
        if not success:
            self.failed_queries += 1
        
        # Update average
        if self.query_times:
            self.average_query_time = sum(self.query_times) / len(self.query_times)
    
    @property
    def success_rate(self) -> float:
        """Get query success rate."""
        if self.total_queries == 0:
            return 1.0
        return (self.total_queries - self.failed_queries) / self.total_queries

class AdvancedConnectionPool:
    """Advanced connection pool with monitoring and optimization."""
    
    def __init__(
        self,
        dsn: str,
        min_size: int = 5,
        max_size: int = 20,
        max_queries: int = 50000,
        max_inactive_connection_lifetime: float = 300.0,
        retry_attempts: int = 3,
        retry_delay: float = 1.0
    ):
        self.dsn = dsn
        self.min_size = min_size
        self.max_size = max_size
        self.max_queries = max_queries
        self.max_inactive_connection_lifetime = max_inactive_connection_lifetime
        self.retry_attempts = retry_attempts
        self.retry_delay = retry_delay
        
        self.pool: Optional[asyncpg.Pool] = None
        self.stats = ConnectionStats()
        self.query_cache: Dict[str, Tuple[Any, float]] = {}
        self.cache_ttl = 300  # 5 minutes
        
        # Query batching
        self.batch_queue: Dict[str, List[Dict]] = defaultdict(list)
        self.batch_size = 100
        self.batch_timeout = 0.1  # 100ms
        self.batch_tasks: Dict[str, asyncio.Task] = {}
        
        # Connection health monitoring
        self.health_check_interval = 60  # seconds
        self.health_check_task: Optional[asyncio.Task] = None
        
        # Prepared statements cache
        self.prepared_statements: Dict[str, str] = {}
    
    async def initialize(self):
        """Initialize connection pool."""
        try:
            self.pool = await asyncpg.create_pool(
                self.dsn,
                min_size=self.min_size,
                max_size=self.max_size,
                max_queries=self.max_queries,
                max_inactive_connection_lifetime=self.max_inactive_connection_lifetime,
                command_timeout=30,
                server_settings={
                    'jit': 'off',  # Disable JIT for better performance on small queries
                    'application_name': 'saas_whatsapp_ai'
                }
            )
            
            self.stats.total_connections = self.max_size
            
            # Start health check task
            self.health_check_task = asyncio.create_task(self._health_check_loop())
            
            logger.info(f"Database connection pool initialized (min: {self.min_size}, max: {self.max_size})")
            
        except Exception as e:
            logger.error(f"Failed to initialize connection pool: {e}")
            raise
    
    async def close(self):
        """Close connection pool."""
        if self.health_check_task:
            self.health_check_task.cancel()
            try:
                await self.health_check_task
            except asyncio.CancelledError:
                pass
        
        # Cancel all batch tasks
        for task in self.batch_tasks.values():
            task.cancel()
        
        if self.pool:
            await self.pool.close()
            logger.info("Database connection pool closed")
    
    @asynccontextmanager
    async def acquire_connection(self):
        """Acquire connection from pool with retry logic."""
        connection = None
        for attempt in range(self.retry_attempts):
            try:
                connection = await self.pool.acquire()
                self.stats.active_connections += 1
                yield connection
                break
                
            except Exception as e:
                self.stats.failed_connections += 1
                logger.error(f"Connection acquisition failed (attempt {attempt + 1}): {e}")
                
                if attempt < self.retry_attempts - 1:
                    await asyncio.sleep(self.retry_delay * (2 ** attempt))  # Exponential backoff
                else:
                    raise
            
            finally:
                if connection:
                    try:
                        await self.pool.release(connection)
                        self.stats.active_connections -= 1
                    except Exception as e:
                        logger.error(f"Failed to release connection: {e}")
    
    async def execute_query(
        self,
        query: str,
        *args,
        use_cache: bool = False,
        cache_key: str = None,
        timeout: float = 30.0
    ) -> Any:
        """Execute single query with caching and monitoring."""
        # Check cache first
        if use_cache and cache_key:
            cached_result = self._get_cached_result(cache_key)
            if cached_result is not None:
                return cached_result
        
        start_time = time.time()
        
        try:
            async with self.acquire_connection() as conn:
                result = await asyncio.wait_for(
                    conn.fetch(query, *args),
                    timeout=timeout
                )
                
                query_time = (time.time() - start_time) * 1000  # ms
                self.stats.record_query(query_time, True)
                
                # Cache result if requested
                if use_cache and cache_key:
                    self._cache_result(cache_key, result)
                
                return result
                
        except Exception as e:
            query_time = (time.time() - start_time) * 1000
            self.stats.record_query(query_time, False)
            logger.error(f"Query execution failed: {e}")
            raise
    
    async def execute_batch(
        self,
        queries: List[Tuple[str, tuple]],
        timeout: float = 60.0
    ) -> List[Any]:
        """Execute batch of queries in transaction."""
        start_time = time.time()
        results = []
        
        try:
            async with self.acquire_connection() as conn:
                async with conn.transaction():
                    for query, args in queries:
                        result = await conn.fetch(query, *args)
                        results.append(result)
                
                query_time = (time.time() - start_time) * 1000
                self.stats.record_query(query_time, True)
                
                return results
                
        except Exception as e:
            query_time = (time.time() - start_time) * 1000
            self.stats.record_query(query_time, False)
            logger.error(f"Batch execution failed: {e}")
            raise
    
    async def queue_batch_operation(
        self,
        operation_type: str,
        query: str,
        args: tuple,
        callback: Optional[Callable] = None
    ):
        """Queue operation for batch processing."""
        operation = {
            'query': query,
            'args': args,
            'callback': callback,
            'timestamp': time.time()
        }
        
        self.batch_queue[operation_type].append(operation)
        
        # Start batch processing task if not exists
        if operation_type not in self.batch_tasks:
            self.batch_tasks[operation_type] = asyncio.create_task(
                self._process_batch_queue(operation_type)
            )
    
    async def _process_batch_queue(self, operation_type: str):
        """Process batch queue for specific operation type."""
        while True:
            try:
                # Wait for batch to fill up or timeout
                await asyncio.sleep(self.batch_timeout)
                
                queue = self.batch_queue[operation_type]
                if not queue:
                    continue
                
                # Process batch
                batch = queue[:self.batch_size]
                self.batch_queue[operation_type] = queue[self.batch_size:]
                
                if batch:
                    await self._execute_batch_operations(batch)
                
                # Clean up task if queue is empty
                if not self.batch_queue[operation_type]:
                    del self.batch_tasks[operation_type]
                    break
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Batch processing error for {operation_type}: {e}")
    
    async def _execute_batch_operations(self, operations: List[Dict]):
        """Execute batch of operations."""
        try:
            queries = [(op['query'], op['args']) for op in operations]
            results = await self.execute_batch(queries)
            
            # Execute callbacks
            for i, operation in enumerate(operations):
                if operation['callback']:
                    try:
                        await operation['callback'](results[i])
                    except Exception as e:
                        logger.error(f"Batch callback error: {e}")
                        
        except Exception as e:
            logger.error(f"Batch operations execution failed: {e}")
    
    def _get_cached_result(self, cache_key: str) -> Optional[Any]:
        """Get cached query result."""
        if cache_key in self.query_cache:
            result, timestamp = self.query_cache[cache_key]
            if time.time() - timestamp < self.cache_ttl:
                return result
            else:
                del self.query_cache[cache_key]
        return None
    
    def _cache_result(self, cache_key: str, result: Any):
        """Cache query result."""
        self.query_cache[cache_key] = (result, time.time())
        
        # Clean old cache entries
        if len(self.query_cache) > 1000:
            current_time = time.time()
            expired_keys = [
                key for key, (_, timestamp) in self.query_cache.items()
                if current_time - timestamp > self.cache_ttl
            ]
            for key in expired_keys:
                del self.query_cache[key]
    
    async def prepare_statement(self, name: str, query: str):
        """Prepare statement for reuse."""
        self.prepared_statements[name] = query
        logger.info(f"Prepared statement '{name}' cached")
    
    async def execute_prepared(
        self,
        statement_name: str,
        *args,
        timeout: float = 30.0
    ) -> Any:
        """Execute prepared statement."""
        if statement_name not in self.prepared_statements:
            raise ValueError(f"Prepared statement '{statement_name}' not found")
        
        query = self.prepared_statements[statement_name]
        return await self.execute_query(query, *args, timeout=timeout)
    
    async def _health_check_loop(self):
        """Periodic health check loop."""
        while True:
            try:
                await self._perform_health_check()
                await asyncio.sleep(self.health_check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Health check error: {e}")
                await asyncio.sleep(10)
    
    async def _perform_health_check(self):
        """Perform connection pool health check."""
        try:
            async with self.acquire_connection() as conn:
                await conn.fetchval("SELECT 1")
            
            # Update stats
            if self.pool:
                self.stats.idle_connections = self.pool.get_idle_size()
                self.stats.active_connections = self.pool.get_size() - self.stats.idle_connections
            
            logger.debug("Database health check passed")
            
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get connection pool statistics."""
        pool_stats = {}
        if self.pool:
            pool_stats = {
                'size': self.pool.get_size(),
                'idle_size': self.pool.get_idle_size(),
                'min_size': self.pool.get_min_size(),
                'max_size': self.pool.get_max_size()
            }
        
        return {
            'pool': pool_stats,
            'connections': {
                'total': self.stats.total_connections,
                'active': self.stats.active_connections,
                'idle': self.stats.idle_connections,
                'failed': self.stats.failed_connections
            },
            'queries': {
                'total': self.stats.total_queries,
                'failed': self.stats.failed_queries,
                'success_rate': self.stats.success_rate,
                'average_time_ms': self.stats.average_query_time
            },
            'cache': {
                'size': len(self.query_cache),
                'prepared_statements': len(self.prepared_statements)
            },
            'batching': {
                'active_queues': len(self.batch_queue),
                'active_tasks': len(self.batch_tasks),
                'queue_sizes': {k: len(v) for k, v in self.batch_queue.items()}
            }
        }

class RedisConnectionPool:
    """Redis connection pool manager."""
    
    def __init__(self, redis_url: str, max_connections: int = 20):
        self.redis_url = redis_url
        self.max_connections = max_connections
        self.pool: Optional[aioredis.ConnectionPool] = None
        self.redis: Optional[aioredis.Redis] = None
        self.stats = ConnectionStats()
    
    async def initialize(self):
        """Initialize Redis connection pool."""
        try:
            self.pool = aioredis.ConnectionPool.from_url(
                self.redis_url,
                max_connections=self.max_connections,
                retry_on_timeout=True,
                health_check_interval=30
            )
            
            self.redis = aioredis.Redis(connection_pool=self.pool)
            
            # Test connection
            await self.redis.ping()
            
            logger.info(f"Redis connection pool initialized (max: {self.max_connections})")
            
        except Exception as e:
            logger.error(f"Failed to initialize Redis pool: {e}")
            raise
    
    async def close(self):
        """Close Redis connection pool."""
        if self.redis:
            await self.redis.close()
        if self.pool:
            await self.pool.disconnect()
        logger.info("Redis connection pool closed")
    
    async def execute_command(self, command: str, *args, **kwargs) -> Any:
        """Execute Redis command with monitoring."""
        start_time = time.time()
        
        try:
            method = getattr(self.redis, command.lower())
            result = await method(*args, **kwargs)
            
            query_time = (time.time() - start_time) * 1000
            self.stats.record_query(query_time, True)
            
            return result
            
        except Exception as e:
            query_time = (time.time() - start_time) * 1000
            self.stats.record_query(query_time, False)
            logger.error(f"Redis command '{command}' failed: {e}")
            raise
    
    def get_stats(self) -> Dict[str, Any]:
        """Get Redis pool statistics."""
        pool_stats = {}
        if self.pool:
            pool_stats = {
                'created_connections': getattr(self.pool, 'created_connections', 0),
                'available_connections': getattr(self.pool, 'available_connections', 0),
                'in_use_connections': getattr(self.pool, 'in_use_connections', 0)
            }
        
        return {
            'pool': pool_stats,
            'commands': {
                'total': self.stats.total_queries,
                'failed': self.stats.failed_queries,
                'success_rate': self.stats.success_rate,
                'average_time_ms': self.stats.average_query_time
            }
        }

# Global connection pools
db_pool: Optional[AdvancedConnectionPool] = None
redis_pool: Optional[RedisConnectionPool] = None

# Query builders for common operations
class QueryBuilder:
    """Advanced query builder with optimization."""
    
    @staticmethod
    def build_select(
        table: str,
        columns: List[str] = None,
        where_conditions: Dict[str, Any] = None,
        joins: List[Dict] = None,
        order_by: List[str] = None,
        limit: int = None,
        offset: int = None
    ) -> Tuple[str, tuple]:
        """Build optimized SELECT query."""
        # Select columns
        if columns:
            select_clause = f"SELECT {', '.join(columns)}"
        else:
            select_clause = "SELECT *"
        
        # From clause
        from_clause = f"FROM {table}"
        
        # Joins
        join_clause = ""
        if joins:
            for join in joins:
                join_type = join.get('type', 'INNER')
                join_table = join['table']
                join_condition = join['condition']
                join_clause += f" {join_type} JOIN {join_table} ON {join_condition}"
        
        # Where conditions
        where_clause = ""
        args = []
        if where_conditions:
            conditions = []
            for i, (column, value) in enumerate(where_conditions.items(), 1):
                conditions.append(f"{column} = ${i}")
                args.append(value)
            where_clause = f"WHERE {' AND '.join(conditions)}"
        
        # Order by
        order_clause = ""
        if order_by:
            order_clause = f"ORDER BY {', '.join(order_by)}"
        
        # Limit and offset
        limit_clause = ""
        if limit:
            limit_clause = f"LIMIT {limit}"
            if offset:
                limit_clause += f" OFFSET {offset}"
        
        # Combine all clauses
        query_parts = [select_clause, from_clause, join_clause, where_clause, order_clause, limit_clause]
        query = " ".join(part for part in query_parts if part)
        
        return query, tuple(args)
    
    @staticmethod
    def build_insert(
        table: str,
        data: Dict[str, Any],
        on_conflict: str = None,
        returning: List[str] = None
    ) -> Tuple[str, tuple]:
        """Build optimized INSERT query."""
        columns = list(data.keys())
        values = list(data.values())
        
        placeholders = [f"${i}" for i in range(1, len(values) + 1)]
        
        query = f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(placeholders)})"
        
        if on_conflict:
            query += f" {on_conflict}"
        
        if returning:
            query += f" RETURNING {', '.join(returning)}"
        
        return query, tuple(values)
    
    @staticmethod
    def build_update(
        table: str,
        data: Dict[str, Any],
        where_conditions: Dict[str, Any],
        returning: List[str] = None
    ) -> Tuple[str, tuple]:
        """Build optimized UPDATE query."""
        set_clauses = []
        args = []
        
        # Set clauses
        for i, (column, value) in enumerate(data.items(), 1):
            set_clauses.append(f"{column} = ${i}")
            args.append(value)
        
        # Where conditions
        where_clauses = []
        for column, value in where_conditions.items():
            args.append(value)
            where_clauses.append(f"{column} = ${len(args)}")
        
        query = f"UPDATE {table} SET {', '.join(set_clauses)} WHERE {' AND '.join(where_clauses)}"
        
        if returning:
            query += f" RETURNING {', '.join(returning)}"
        
        return query, tuple(args)
    
    @staticmethod
    def build_delete(
        table: str,
        where_conditions: Dict[str, Any],
        returning: List[str] = None
    ) -> Tuple[str, tuple]:
        """Build optimized DELETE query."""
        where_clauses = []
        args = []
        
        for column, value in where_conditions.items():
            args.append(value)
            where_clauses.append(f"{column} = ${len(args)}")
        
        query = f"DELETE FROM {table} WHERE {' AND '.join(where_clauses)}"
        
        if returning:
            query += f" RETURNING {', '.join(returning)}"
        
        return query, tuple(args)

# Initialize connection pools
async def init_connection_pools():
    """Initialize all connection pools."""
    global db_pool, redis_pool
    
    # Database pool
    db_pool = AdvancedConnectionPool(
        dsn=settings.DATABASE_URL,
        min_size=settings.DB_POOL_MIN_SIZE,
        max_size=settings.DB_POOL_MAX_SIZE
    )
    await db_pool.initialize()
    
    # Redis pool
    redis_pool = RedisConnectionPool(
        redis_url=settings.REDIS_URL,
        max_connections=settings.REDIS_POOL_MAX_SIZE
    )
    await redis_pool.initialize()
    
    logger.info("Connection pools initialized")

async def cleanup_connection_pools():
    """Cleanup all connection pools."""
    if db_pool:
        await db_pool.close()
    if redis_pool:
        await redis_pool.close()
    
    logger.info("Connection pools cleaned up")
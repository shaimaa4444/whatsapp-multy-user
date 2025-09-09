"""Load balancing and performance optimization."""

import asyncio
import random
import time
from typing import List, Dict, Any, Optional, Callable, Tuple
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque
import aiohttp
from app.core.logging import get_logger
from app.core.config import settings

logger = get_logger(__name__)

class LoadBalancingStrategy(Enum):
    """Load balancing strategies."""
    ROUND_ROBIN = "round_robin"
    WEIGHTED_ROUND_ROBIN = "weighted_round_robin"
    LEAST_CONNECTIONS = "least_connections"
    LEAST_RESPONSE_TIME = "least_response_time"
    IP_HASH = "ip_hash"
    RANDOM = "random"
    HEALTH_BASED = "health_based"

@dataclass
class ServerNode:
    """Server node configuration."""
    id: str
    host: str
    port: int
    weight: int = 1
    max_connections: int = 100
    current_connections: int = 0
    total_requests: int = 0
    failed_requests: int = 0
    response_times: deque = field(default_factory=lambda: deque(maxlen=100))
    last_health_check: float = 0
    is_healthy: bool = True
    is_active: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def url(self) -> str:
        """Get server URL."""
        return f"http://{self.host}:{self.port}"
    
    @property
    def average_response_time(self) -> float:
        """Get average response time."""
        if not self.response_times:
            return 0.0
        return sum(self.response_times) / len(self.response_times)
    
    @property
    def success_rate(self) -> float:
        """Get success rate."""
        if self.total_requests == 0:
            return 1.0
        return (self.total_requests - self.failed_requests) / self.total_requests
    
    @property
    def load_score(self) -> float:
        """Calculate load score for health-based balancing."""
        if not self.is_healthy or not self.is_active:
            return float('inf')
        
        # Combine connection load, response time, and success rate
        connection_load = self.current_connections / self.max_connections
        response_time_factor = min(self.average_response_time / 1000, 1.0)  # Normalize to seconds
        success_factor = 1.0 - self.success_rate
        
        return (connection_load * 0.4) + (response_time_factor * 0.4) + (success_factor * 0.2)
    
    def record_request(self, response_time: float, success: bool = True):
        """Record request metrics."""
        self.total_requests += 1
        self.response_times.append(response_time)
        
        if not success:
            self.failed_requests += 1
    
    def increment_connections(self):
        """Increment active connections."""
        self.current_connections += 1
    
    def decrement_connections(self):
        """Decrement active connections."""
        self.current_connections = max(0, self.current_connections - 1)

class LoadBalancer:
    """Advanced load balancer with multiple strategies."""
    
    def __init__(self, strategy: LoadBalancingStrategy = LoadBalancingStrategy.ROUND_ROBIN):
        self.strategy = strategy
        self.servers: List[ServerNode] = []
        self.current_index = 0
        self.health_check_interval = 30  # seconds
        self.health_check_timeout = 5  # seconds
        self.health_check_task: Optional[asyncio.Task] = None
        self.session: Optional[aiohttp.ClientSession] = None
        
        # Circuit breaker settings
        self.circuit_breaker_threshold = 5  # failures
        self.circuit_breaker_timeout = 60  # seconds
        self.circuit_breaker_state: Dict[str, Dict] = defaultdict(lambda: {
            'failures': 0,
            'last_failure': 0,
            'state': 'closed'  # closed, open, half_open
        })
    
    async def initialize(self):
        """Initialize load balancer."""
        self.session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
            connector=aiohttp.TCPConnector(limit=100)
        )
        
        # Start health check task
        self.health_check_task = asyncio.create_task(self._health_check_loop())
        
        logger.info(f"Load balancer initialized with {len(self.servers)} servers")
    
    async def close(self):
        """Close load balancer."""
        if self.health_check_task:
            self.health_check_task.cancel()
            try:
                await self.health_check_task
            except asyncio.CancelledError:
                pass
        
        if self.session:
            await self.session.close()
    
    def add_server(self, server: ServerNode):
        """Add server to load balancer."""
        self.servers.append(server)
        logger.info(f"Added server {server.id} ({server.url}) to load balancer")
    
    def remove_server(self, server_id: str):
        """Remove server from load balancer."""
        self.servers = [s for s in self.servers if s.id != server_id]
        logger.info(f"Removed server {server_id} from load balancer")
    
    def get_healthy_servers(self) -> List[ServerNode]:
        """Get list of healthy and active servers."""
        return [s for s in self.servers if s.is_healthy and s.is_active]
    
    def select_server(self, client_ip: str = None) -> Optional[ServerNode]:
        """Select server based on load balancing strategy."""
        healthy_servers = self.get_healthy_servers()
        
        if not healthy_servers:
            logger.warning("No healthy servers available")
            return None
        
        if self.strategy == LoadBalancingStrategy.ROUND_ROBIN:
            return self._round_robin_select(healthy_servers)
        
        elif self.strategy == LoadBalancingStrategy.WEIGHTED_ROUND_ROBIN:
            return self._weighted_round_robin_select(healthy_servers)
        
        elif self.strategy == LoadBalancingStrategy.LEAST_CONNECTIONS:
            return self._least_connections_select(healthy_servers)
        
        elif self.strategy == LoadBalancingStrategy.LEAST_RESPONSE_TIME:
            return self._least_response_time_select(healthy_servers)
        
        elif self.strategy == LoadBalancingStrategy.IP_HASH:
            return self._ip_hash_select(healthy_servers, client_ip)
        
        elif self.strategy == LoadBalancingStrategy.RANDOM:
            return self._random_select(healthy_servers)
        
        elif self.strategy == LoadBalancingStrategy.HEALTH_BASED:
            return self._health_based_select(healthy_servers)
        
        else:
            return self._round_robin_select(healthy_servers)
    
    def _round_robin_select(self, servers: List[ServerNode]) -> ServerNode:
        """Round robin selection."""
        server = servers[self.current_index % len(servers)]
        self.current_index += 1
        return server
    
    def _weighted_round_robin_select(self, servers: List[ServerNode]) -> ServerNode:
        """Weighted round robin selection."""
        total_weight = sum(s.weight for s in servers)
        if total_weight == 0:
            return self._round_robin_select(servers)
        
        # Create weighted list
        weighted_servers = []
        for server in servers:
            weighted_servers.extend([server] * server.weight)
        
        server = weighted_servers[self.current_index % len(weighted_servers)]
        self.current_index += 1
        return server
    
    def _least_connections_select(self, servers: List[ServerNode]) -> ServerNode:
        """Least connections selection."""
        return min(servers, key=lambda s: s.current_connections)
    
    def _least_response_time_select(self, servers: List[ServerNode]) -> ServerNode:
        """Least response time selection."""
        return min(servers, key=lambda s: s.average_response_time)
    
    def _ip_hash_select(self, servers: List[ServerNode], client_ip: str) -> ServerNode:
        """IP hash selection for session affinity."""
        if not client_ip:
            return self._round_robin_select(servers)
        
        hash_value = hash(client_ip)
        return servers[hash_value % len(servers)]
    
    def _random_select(self, servers: List[ServerNode]) -> ServerNode:
        """Random selection."""
        return random.choice(servers)
    
    def _health_based_select(self, servers: List[ServerNode]) -> ServerNode:
        """Health-based selection using load scores."""
        return min(servers, key=lambda s: s.load_score)
    
    async def make_request(
        self,
        method: str,
        path: str,
        client_ip: str = None,
        max_retries: int = 3,
        **kwargs
    ) -> Tuple[Optional[Any], Optional[ServerNode]]:
        """Make load-balanced request with retries and circuit breaker."""
        last_exception = None
        
        for attempt in range(max_retries):
            server = self.select_server(client_ip)
            if not server:
                logger.error("No available servers for request")
                return None, None
            
            # Check circuit breaker
            if not self._is_circuit_closed(server.id):
                logger.warning(f"Circuit breaker open for server {server.id}")
                continue
            
            try:
                server.increment_connections()
                start_time = time.time()
                
                url = f"{server.url}{path}"
                async with self.session.request(method, url, **kwargs) as response:
                    response_time = (time.time() - start_time) * 1000  # ms
                    
                    # Record metrics
                    success = response.status < 400
                    server.record_request(response_time, success)
                    
                    if success:
                        self._reset_circuit_breaker(server.id)
                        result = await response.json() if response.content_type == 'application/json' else await response.text()
                        return result, server
                    else:
                        self._record_failure(server.id)
                        last_exception = Exception(f"HTTP {response.status}: {await response.text()}")
                        
            except Exception as e:
                response_time = (time.time() - start_time) * 1000
                server.record_request(response_time, False)
                self._record_failure(server.id)
                last_exception = e
                logger.error(f"Request failed to server {server.id}: {e}")
                
            finally:
                server.decrement_connections()
        
        logger.error(f"All retry attempts failed. Last error: {last_exception}")
        return None, None
    
    def _is_circuit_closed(self, server_id: str) -> bool:
        """Check if circuit breaker is closed for server."""
        cb_state = self.circuit_breaker_state[server_id]
        
        if cb_state['state'] == 'closed':
            return True
        
        elif cb_state['state'] == 'open':
            # Check if timeout has passed
            if time.time() - cb_state['last_failure'] > self.circuit_breaker_timeout:
                cb_state['state'] = 'half_open'
                return True
            return False
        
        elif cb_state['state'] == 'half_open':
            return True
        
        return False
    
    def _record_failure(self, server_id: str):
        """Record failure for circuit breaker."""
        cb_state = self.circuit_breaker_state[server_id]
        cb_state['failures'] += 1
        cb_state['last_failure'] = time.time()
        
        if cb_state['failures'] >= self.circuit_breaker_threshold:
            cb_state['state'] = 'open'
            logger.warning(f"Circuit breaker opened for server {server_id}")
    
    def _reset_circuit_breaker(self, server_id: str):
        """Reset circuit breaker on successful request."""
        cb_state = self.circuit_breaker_state[server_id]
        if cb_state['state'] == 'half_open':
            cb_state['state'] = 'closed'
            cb_state['failures'] = 0
            logger.info(f"Circuit breaker closed for server {server_id}")
    
    async def _health_check_loop(self):
        """Periodic health check loop."""
        while True:
            try:
                await self._perform_health_checks()
                await asyncio.sleep(self.health_check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Health check error: {e}")
                await asyncio.sleep(5)
    
    async def _perform_health_checks(self):
        """Perform health checks on all servers."""
        tasks = []
        for server in self.servers:
            if server.is_active:
                task = asyncio.create_task(self._check_server_health(server))
                tasks.append(task)
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _check_server_health(self, server: ServerNode):
        """Check individual server health."""
        try:
            start_time = time.time()
            health_url = f"{server.url}/health"
            
            async with self.session.get(
                health_url,
                timeout=aiohttp.ClientTimeout(total=self.health_check_timeout)
            ) as response:
                response_time = (time.time() - start_time) * 1000
                
                if response.status == 200:
                    server.is_healthy = True
                    server.last_health_check = time.time()
                    
                    # Update health metrics
                    if not server.response_times or len(server.response_times) < 10:
                        server.response_times.append(response_time)
                    
                    logger.debug(f"Server {server.id} health check passed ({response_time:.2f}ms)")
                else:
                    server.is_healthy = False
                    logger.warning(f"Server {server.id} health check failed: HTTP {response.status}")
                    
        except Exception as e:
            server.is_healthy = False
            logger.error(f"Server {server.id} health check error: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get load balancer statistics."""
        healthy_servers = self.get_healthy_servers()
        
        stats = {
            'strategy': self.strategy.value,
            'total_servers': len(self.servers),
            'healthy_servers': len(healthy_servers),
            'unhealthy_servers': len(self.servers) - len(healthy_servers),
            'servers': []
        }
        
        for server in self.servers:
            server_stats = {
                'id': server.id,
                'url': server.url,
                'is_healthy': server.is_healthy,
                'is_active': server.is_active,
                'current_connections': server.current_connections,
                'total_requests': server.total_requests,
                'failed_requests': server.failed_requests,
                'success_rate': server.success_rate,
                'average_response_time': server.average_response_time,
                'load_score': server.load_score,
                'circuit_breaker_state': self.circuit_breaker_state[server.id]['state']
            }
            stats['servers'].append(server_stats)
        
        return stats

# Global load balancer instances
api_load_balancer = LoadBalancer(LoadBalancingStrategy.HEALTH_BASED)
ai_load_balancer = LoadBalancer(LoadBalancingStrategy.LEAST_RESPONSE_TIME)
whatsapp_load_balancer = LoadBalancer(LoadBalancingStrategy.ROUND_ROBIN)

# Database connection pool manager
class DatabasePoolManager:
    """Database connection pool manager with load balancing."""
    
    def __init__(self):
        self.read_pools: List[Any] = []
        self.write_pool: Optional[Any] = None
        self.current_read_index = 0
    
    def add_read_pool(self, pool):
        """Add read replica pool."""
        self.read_pools.append(pool)
    
    def set_write_pool(self, pool):
        """Set write master pool."""
        self.write_pool = pool
    
    def get_read_connection(self):
        """Get connection from read replica (round-robin)."""
        if not self.read_pools:
            return self.write_pool
        
        pool = self.read_pools[self.current_read_index % len(self.read_pools)]
        self.current_read_index += 1
        return pool
    
    def get_write_connection(self):
        """Get connection from write master."""
        return self.write_pool

# Global database pool manager
db_pool_manager = DatabasePoolManager()

# Initialize load balancers with default servers
async def init_load_balancers():
    """Initialize load balancers with configured servers."""
    
    # API servers
    if hasattr(settings, 'API_SERVERS'):
        for server_config in settings.API_SERVERS:
            server = ServerNode(
                id=server_config['id'],
                host=server_config['host'],
                port=server_config['port'],
                weight=server_config.get('weight', 1),
                max_connections=server_config.get('max_connections', 100)
            )
            api_load_balancer.add_server(server)
    
    # AI service servers
    if hasattr(settings, 'AI_SERVERS'):
        for server_config in settings.AI_SERVERS:
            server = ServerNode(
                id=server_config['id'],
                host=server_config['host'],
                port=server_config['port'],
                weight=server_config.get('weight', 1),
                max_connections=server_config.get('max_connections', 50)
            )
            ai_load_balancer.add_server(server)
    
    # WhatsApp API servers
    if hasattr(settings, 'WHATSAPP_SERVERS'):
        for server_config in settings.WHATSAPP_SERVERS:
            server = ServerNode(
                id=server_config['id'],
                host=server_config['host'],
                port=server_config['port'],
                weight=server_config.get('weight', 1),
                max_connections=server_config.get('max_connections', 200)
            )
            whatsapp_load_balancer.add_server(server)
    
    # Initialize all load balancers
    await api_load_balancer.initialize()
    await ai_load_balancer.initialize()
    await whatsapp_load_balancer.initialize()
    
    logger.info("Load balancers initialized")

async def cleanup_load_balancers():
    """Cleanup load balancers."""
    await api_load_balancer.close()
    await ai_load_balancer.close()
    await whatsapp_load_balancer.close()
    
    logger.info("Load balancers cleaned up")
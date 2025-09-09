"""Network and connection optimization utilities."""

import asyncio
import aiohttp
import httpx
import logging
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import time
import json
from app.core.cache import cache_manager
from app.core.performance import performance_monitor

logger = logging.getLogger(__name__)

class ConnectionStrategy(Enum):
    """Connection pooling strategies."""
    ROUND_ROBIN = "round_robin"
    LEAST_CONNECTIONS = "least_connections"
    WEIGHTED = "weighted"
    HEALTH_BASED = "health_based"

@dataclass
class NetworkEndpoint:
    """Network endpoint configuration."""
    url: str
    weight: int = 1
    max_connections: int = 100
    timeout: float = 30.0
    retry_count: int = 3
    health_check_interval: int = 60
    is_healthy: bool = True
    last_health_check: Optional[datetime] = None
    connection_count: int = 0
    total_requests: int = 0
    failed_requests: int = 0
    avg_response_time: float = 0.0
    last_error: Optional[str] = None

class NetworkOptimizer:
    """Advanced network connection optimizer."""
    
    def __init__(self):
        self.endpoints: Dict[str, List[NetworkEndpoint]] = {}
        self.connection_pools: Dict[str, aiohttp.ClientSession] = {}
        self.httpx_clients: Dict[str, httpx.AsyncClient] = {}
        self.strategy = ConnectionStrategy.HEALTH_BASED
        self.stats = {
            'total_requests': 0,
            'successful_requests': 0,
            'failed_requests': 0,
            'avg_response_time': 0.0,
            'cache_hits': 0,
            'cache_misses': 0
        }
        self._health_check_tasks: List[asyncio.Task] = []
    
    async def add_endpoint_group(self, group_name: str, endpoints: List[Dict[str, Any]]):
        """Add a group of endpoints for load balancing."""
        try:
            self.endpoints[group_name] = []
            
            for endpoint_config in endpoints:
                endpoint = NetworkEndpoint(
                    url=endpoint_config['url'],
                    weight=endpoint_config.get('weight', 1),
                    max_connections=endpoint_config.get('max_connections', 100),
                    timeout=endpoint_config.get('timeout', 30.0),
                    retry_count=endpoint_config.get('retry_count', 3)
                )
                self.endpoints[group_name].append(endpoint)
            
            # Create connection pool for this group
            connector = aiohttp.TCPConnector(
                limit=sum(ep.max_connections for ep in self.endpoints[group_name]),
                limit_per_host=max(ep.max_connections for ep in self.endpoints[group_name]),
                ttl_dns_cache=300,
                use_dns_cache=True,
                keepalive_timeout=60,
                enable_cleanup_closed=True
            )
            
            timeout = aiohttp.ClientTimeout(
                total=max(ep.timeout for ep in self.endpoints[group_name]),
                connect=10,
                sock_read=30
            )
            
            self.connection_pools[group_name] = aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                headers={
                    'User-Agent': 'SaaS-AI-WhatsApp/1.0',
                    'Accept-Encoding': 'gzip, deflate',
                    'Connection': 'keep-alive'
                }
            )
            
            # Create HTTPX client for HTTP/2 support
            self.httpx_clients[group_name] = httpx.AsyncClient(
                limits=httpx.Limits(
                    max_keepalive_connections=50,
                    max_connections=100,
                    keepalive_expiry=60
                ),
                timeout=httpx.Timeout(30.0),
                http2=True
            )
            
            # Start health checks
            task = asyncio.create_task(self._health_check_loop(group_name))
            self._health_check_tasks.append(task)
            
            logger.info(f"Added endpoint group '{group_name}' with {len(endpoints)} endpoints")
            
        except Exception as e:
            logger.error(f"Error adding endpoint group {group_name}: {e}")
    
    def _select_endpoint(self, group_name: str) -> Optional[NetworkEndpoint]:
        """Select the best endpoint based on strategy."""
        if group_name not in self.endpoints:
            return None
        
        healthy_endpoints = [ep for ep in self.endpoints[group_name] if ep.is_healthy]
        
        if not healthy_endpoints:
            # Fallback to any available endpoint
            healthy_endpoints = self.endpoints[group_name]
        
        if not healthy_endpoints:
            return None
        
        if self.strategy == ConnectionStrategy.ROUND_ROBIN:
            # Simple round-robin
            return min(healthy_endpoints, key=lambda ep: ep.total_requests)
        
        elif self.strategy == ConnectionStrategy.LEAST_CONNECTIONS:
            # Select endpoint with least active connections
            return min(healthy_endpoints, key=lambda ep: ep.connection_count)
        
        elif self.strategy == ConnectionStrategy.WEIGHTED:
            # Weighted selection based on endpoint weight
            total_weight = sum(ep.weight for ep in healthy_endpoints)
            import random
            target = random.uniform(0, total_weight)
            current = 0
            for ep in healthy_endpoints:
                current += ep.weight
                if current >= target:
                    return ep
            return healthy_endpoints[0]
        
        elif self.strategy == ConnectionStrategy.HEALTH_BASED:
            # Select based on health score (response time + success rate)
            def health_score(ep):
                success_rate = 1.0 if ep.total_requests == 0 else (
                    (ep.total_requests - ep.failed_requests) / ep.total_requests
                )
                response_penalty = min(ep.avg_response_time / 1000, 1.0)  # Normalize to 0-1
                return success_rate * ep.weight * (1 - response_penalty)
            
            return max(healthy_endpoints, key=health_score)
        
        return healthy_endpoints[0]
    
    async def make_request(
        self,
        group_name: str,
        method: str = 'GET',
        path: str = '',
        **kwargs
    ) -> Optional[Dict[str, Any]]:
        """Make an optimized HTTP request."""
        start_time = time.time()
        
        try:
            # Check cache first
            cache_key = f"network_request:{group_name}:{method}:{path}:{hash(str(kwargs))}"
            cached_response = await cache_manager.get(cache_key)
            
            if cached_response and method == 'GET':
                self.stats['cache_hits'] += 1
                return cached_response
            
            self.stats['cache_misses'] += 1
            
            # Select best endpoint
            endpoint = self._select_endpoint(group_name)
            if not endpoint:
                raise Exception(f"No healthy endpoints available for group {group_name}")
            
            # Increment connection count
            endpoint.connection_count += 1
            endpoint.total_requests += 1
            self.stats['total_requests'] += 1
            
            try:
                # Use HTTPX for HTTP/2 support or aiohttp for HTTP/1.1
                if group_name in self.httpx_clients:
                    client = self.httpx_clients[group_name]
                    url = f"{endpoint.url.rstrip('/')}/{path.lstrip('/')}"
                    
                    response = await client.request(
                        method=method,
                        url=url,
                        **kwargs
                    )
                    
                    result = {
                        'status_code': response.status_code,
                        'headers': dict(response.headers),
                        'content': response.text if response.headers.get('content-type', '').startswith('text') else response.content,
                        'json': response.json() if 'application/json' in response.headers.get('content-type', '') else None
                    }
                    
                else:
                    # Fallback to aiohttp
                    session = self.connection_pools[group_name]
                    url = f"{endpoint.url.rstrip('/')}/{path.lstrip('/')}"
                    
                    async with session.request(method, url, **kwargs) as response:
                        content = await response.text()
                        
                        result = {
                            'status_code': response.status,
                            'headers': dict(response.headers),
                            'content': content,
                            'json': await response.json() if 'application/json' in response.headers.get('content-type', '') else None
                        }
                
                # Update endpoint stats
                response_time = (time.time() - start_time) * 1000
                endpoint.avg_response_time = (
                    (endpoint.avg_response_time * (endpoint.total_requests - 1) + response_time) /
                    endpoint.total_requests
                )
                
                # Cache successful GET requests
                if method == 'GET' and result['status_code'] < 400:
                    await cache_manager.set(
                        cache_key,
                        result,
                        expire=300  # 5 minutes
                    )
                
                self.stats['successful_requests'] += 1
                return result
                
            except Exception as e:
                endpoint.failed_requests += 1
                endpoint.last_error = str(e)
                self.stats['failed_requests'] += 1
                raise
            
            finally:
                endpoint.connection_count -= 1
        
        except Exception as e:
            logger.error(f"Request failed for group {group_name}: {e}")
            return None
        
        finally:
            # Update global response time stats
            total_time = (time.time() - start_time) * 1000
            self.stats['avg_response_time'] = (
                (self.stats['avg_response_time'] * (self.stats['total_requests'] - 1) + total_time) /
                max(self.stats['total_requests'], 1)
            )
    
    async def _health_check_loop(self, group_name: str):
        """Continuous health checking for endpoints."""
        while True:
            try:
                await asyncio.sleep(60)  # Check every minute
                
                if group_name not in self.endpoints:
                    break
                
                for endpoint in self.endpoints[group_name]:
                    await self._check_endpoint_health(endpoint)
                
            except Exception as e:
                logger.error(f"Health check error for group {group_name}: {e}")
                await asyncio.sleep(30)  # Retry in 30 seconds
    
    async def _check_endpoint_health(self, endpoint: NetworkEndpoint):
        """Check individual endpoint health."""
        try:
            start_time = time.time()
            
            # Use a simple health check request
            if endpoint.url in self.httpx_clients:
                client = list(self.httpx_clients.values())[0]
                response = await client.get(
                    f"{endpoint.url}/health",
                    timeout=10.0
                )
                is_healthy = response.status_code < 400
            else:
                # Fallback health check
                connector = aiohttp.TCPConnector()
                timeout = aiohttp.ClientTimeout(total=10)
                
                async with aiohttp.ClientSession(
                    connector=connector,
                    timeout=timeout
                ) as session:
                    async with session.get(f"{endpoint.url}/health") as response:
                        is_healthy = response.status < 400
            
            endpoint.is_healthy = is_healthy
            endpoint.last_health_check = datetime.utcnow()
            
            if not is_healthy:
                logger.warning(f"Endpoint {endpoint.url} is unhealthy")
            
        except Exception as e:
            endpoint.is_healthy = False
            endpoint.last_error = str(e)
            endpoint.last_health_check = datetime.utcnow()
            logger.error(f"Health check failed for {endpoint.url}: {e}")
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get network optimizer statistics."""
        endpoint_stats = {}
        
        for group_name, endpoints in self.endpoints.items():
            endpoint_stats[group_name] = [
                {
                    'url': ep.url,
                    'is_healthy': ep.is_healthy,
                    'connection_count': ep.connection_count,
                    'total_requests': ep.total_requests,
                    'failed_requests': ep.failed_requests,
                    'success_rate': (
                        (ep.total_requests - ep.failed_requests) / max(ep.total_requests, 1)
                    ) * 100,
                    'avg_response_time': ep.avg_response_time,
                    'last_health_check': ep.last_health_check.isoformat() if ep.last_health_check else None,
                    'last_error': ep.last_error
                }
                for ep in endpoints
            ]
        
        return {
            'global_stats': self.stats,
            'endpoint_groups': endpoint_stats,
            'strategy': self.strategy.value,
            'timestamp': datetime.utcnow().isoformat()
        }
    
    async def cleanup(self):
        """Cleanup network optimizer resources."""
        try:
            # Cancel health check tasks
            for task in self._health_check_tasks:
                task.cancel()
            
            # Close connection pools
            for session in self.connection_pools.values():
                await session.close()
            
            # Close HTTPX clients
            for client in self.httpx_clients.values():
                await client.aclose()
            
            logger.info("Network optimizer cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during network optimizer cleanup: {e}")

# Global network optimizer instance
network_optimizer = NetworkOptimizer()

# Initialization functions
async def init_network_optimizer():
    """Initialize network optimizer with default endpoints."""
    try:
        logger.info("Initializing network optimizer...")
        
        # Add AI service endpoints
        await network_optimizer.add_endpoint_group('ai_services', [
            {'url': 'http://localhost:8001', 'weight': 2},
            {'url': 'http://localhost:8002', 'weight': 1}
        ])
        
        # Add WhatsApp API endpoints
        await network_optimizer.add_endpoint_group('whatsapp_api', [
            {'url': 'https://graph.facebook.com', 'weight': 1}
        ])
        
        # Add external API endpoints
        await network_optimizer.add_endpoint_group('external_apis', [
            {'url': 'https://api.openai.com', 'weight': 1},
            {'url': 'https://api.anthropic.com', 'weight': 1}
        ])
        
        logger.info("Network optimizer initialized successfully")
        
    except Exception as e:
        logger.error(f"Failed to initialize network optimizer: {e}")

async def cleanup_network_optimizer():
    """Cleanup network optimizer."""
    try:
        logger.info("Cleaning up network optimizer...")
        
        # Save final stats
        stats = await network_optimizer.get_stats()
        await cache_manager.set(
            'network_optimizer_final_stats',
            stats,
            expire=86400
        )
        
        # Cleanup resources
        await network_optimizer.cleanup()
        
        logger.info("Network optimizer cleanup completed")
        
    except Exception as e:
        logger.error(f"Error during network optimizer cleanup: {e}")

# Utility functions
async def make_optimized_request(
    service: str,
    method: str = 'GET',
    path: str = '',
    **kwargs
) -> Optional[Dict[str, Any]]:
    """Make an optimized request to a service."""
    return await network_optimizer.make_request(
        group_name=service,
        method=method,
        path=path,
        **kwargs
    )

async def get_network_stats() -> Dict[str, Any]:
    """Get current network statistics."""
    return await network_optimizer.get_stats()
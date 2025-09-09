"""Database optimization utilities for performance enhancement."""

import asyncio
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from sqlalchemy import text, inspect, MetaData, Table
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import sessionmaker
from app.database import get_db
from app.core.cache import cache_manager
from app.core.performance import performance_monitor

logger = logging.getLogger(__name__)

class DatabaseOptimizer:
    """Advanced database optimization and maintenance."""
    
    def __init__(self):
        self.stats = {
            'queries_optimized': 0,
            'indexes_created': 0,
            'maintenance_runs': 0,
            'performance_improvements': []
        }
        self.slow_queries = []
        self.index_recommendations = []
    
    async def analyze_query_performance(self, session: AsyncSession) -> Dict[str, Any]:
        """Analyze database query performance."""
        try:
            # Get slow queries from PostgreSQL
            slow_query_sql = """
            SELECT query, calls, total_time, mean_time, rows
            FROM pg_stat_statements 
            WHERE mean_time > 100
            ORDER BY mean_time DESC
            LIMIT 20;
            """
            
            result = await session.execute(text(slow_query_sql))
            slow_queries = result.fetchall()
            
            # Analyze table statistics
            table_stats_sql = """
            SELECT 
                schemaname,
                tablename,
                n_tup_ins as inserts,
                n_tup_upd as updates,
                n_tup_del as deletes,
                n_live_tup as live_tuples,
                n_dead_tup as dead_tuples,
                last_vacuum,
                last_autovacuum,
                last_analyze,
                last_autoanalyze
            FROM pg_stat_user_tables
            ORDER BY n_live_tup DESC;
            """
            
            table_result = await session.execute(text(table_stats_sql))
            table_stats = table_result.fetchall()
            
            # Check index usage
            index_usage_sql = """
            SELECT 
                schemaname,
                tablename,
                indexname,
                idx_tup_read,
                idx_tup_fetch,
                idx_scan
            FROM pg_stat_user_indexes
            WHERE idx_scan < 10
            ORDER BY idx_scan ASC;
            """
            
            index_result = await session.execute(text(index_usage_sql))
            unused_indexes = index_result.fetchall()
            
            analysis = {
                'slow_queries': [dict(row._mapping) for row in slow_queries],
                'table_statistics': [dict(row._mapping) for row in table_stats],
                'unused_indexes': [dict(row._mapping) for row in unused_indexes],
                'analysis_timestamp': datetime.utcnow().isoformat()
            }
            
            # Cache analysis results
            await cache_manager.set(
                'db_performance_analysis',
                analysis,
                expire=3600  # 1 hour
            )
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing query performance: {e}")
            return {'error': str(e)}
    
    async def optimize_queries(self, session: AsyncSession) -> Dict[str, Any]:
        """Optimize database queries and suggest improvements."""
        try:
            optimizations = []
            
            # Update table statistics
            await session.execute(text("ANALYZE;"))
            optimizations.append("Updated table statistics")
            
            # Vacuum dead tuples
            vacuum_sql = """
            SELECT 'VACUUM ' || schemaname || '.' || tablename || ';' as vacuum_cmd
            FROM pg_stat_user_tables 
            WHERE n_dead_tup > 1000;
            """
            
            result = await session.execute(text(vacuum_sql))
            vacuum_commands = result.fetchall()
            
            for cmd in vacuum_commands:
                try:
                    await session.execute(text(cmd[0]))
                    optimizations.append(f"Executed: {cmd[0]}")
                except Exception as e:
                    logger.warning(f"Vacuum command failed: {e}")
            
            # Reindex heavily used tables
            reindex_sql = """
            SELECT 'REINDEX TABLE ' || schemaname || '.' || tablename || ';' as reindex_cmd
            FROM pg_stat_user_tables 
            WHERE n_tup_upd + n_tup_del > 10000;
            """
            
            result = await session.execute(text(reindex_sql))
            reindex_commands = result.fetchall()
            
            for cmd in reindex_commands[:5]:  # Limit to 5 tables
                try:
                    await session.execute(text(cmd[0]))
                    optimizations.append(f"Executed: {cmd[0]}")
                except Exception as e:
                    logger.warning(f"Reindex command failed: {e}")
            
            await session.commit()
            
            self.stats['queries_optimized'] += len(optimizations)
            self.stats['maintenance_runs'] += 1
            
            return {
                'optimizations_applied': optimizations,
                'timestamp': datetime.utcnow().isoformat(),
                'status': 'success'
            }
            
        except Exception as e:
            logger.error(f"Error optimizing queries: {e}")
            await session.rollback()
            return {'error': str(e), 'status': 'failed'}
    
    async def create_missing_indexes(self, session: AsyncSession) -> Dict[str, Any]:
        """Create missing indexes based on query patterns."""
        try:
            indexes_created = []
            
            # Common index patterns for our application
            index_definitions = [
                # User-related indexes
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_email_active ON users(email) WHERE is_active = true;",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_users_created_at ON users(created_at);",
                
                # Message-related indexes
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_messages_conversation_timestamp ON messages(conversation_id, timestamp);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_messages_status_timestamp ON messages(status, timestamp);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_messages_sender_timestamp ON messages(sender_id, timestamp);",
                
                # Conversation indexes
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_conversations_user_updated ON conversations(user_id, updated_at);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_conversations_status ON conversations(status);",
                
                # Subscription indexes
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_subscriptions_user_status ON subscriptions(user_id, status);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_subscriptions_expires_at ON subscriptions(expires_at);",
                
                # WhatsApp account indexes
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_whatsapp_accounts_user_status ON whatsapp_accounts(user_id, status);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_whatsapp_accounts_phone ON whatsapp_accounts(phone_number);",
                
                # Analytics indexes
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_analytics_user_date ON analytics(user_id, date);",
                "CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_analytics_event_date ON analytics(event_type, date);",
            ]
            
            for index_sql in index_definitions:
                try:
                    await session.execute(text(index_sql))
                    indexes_created.append(index_sql.split('IF NOT EXISTS ')[1].split(' ON')[0])
                    logger.info(f"Created index: {index_sql}")
                except Exception as e:
                    logger.warning(f"Index creation failed: {e}")
            
            await session.commit()
            
            self.stats['indexes_created'] += len(indexes_created)
            
            return {
                'indexes_created': indexes_created,
                'timestamp': datetime.utcnow().isoformat(),
                'status': 'success'
            }
            
        except Exception as e:
            logger.error(f"Error creating indexes: {e}")
            await session.rollback()
            return {'error': str(e), 'status': 'failed'}
    
    async def optimize_connection_pool(self) -> Dict[str, Any]:
        """Optimize database connection pool settings."""
        try:
            # Get current connection stats
            async with get_db() as session:
                conn_stats_sql = """
                SELECT 
                    count(*) as total_connections,
                    count(*) FILTER (WHERE state = 'active') as active_connections,
                    count(*) FILTER (WHERE state = 'idle') as idle_connections,
                    count(*) FILTER (WHERE state = 'idle in transaction') as idle_in_transaction
                FROM pg_stat_activity 
                WHERE datname = current_database();
                """
                
                result = await session.execute(text(conn_stats_sql))
                stats = result.fetchone()
                
                connection_info = {
                    'total_connections': stats[0],
                    'active_connections': stats[1],
                    'idle_connections': stats[2],
                    'idle_in_transaction': stats[3],
                    'timestamp': datetime.utcnow().isoformat()
                }
                
                # Cache connection stats
                await cache_manager.set(
                    'db_connection_stats',
                    connection_info,
                    expire=300  # 5 minutes
                )
                
                return connection_info
                
        except Exception as e:
            logger.error(f"Error optimizing connection pool: {e}")
            return {'error': str(e)}
    
    async def run_maintenance(self) -> Dict[str, Any]:
        """Run comprehensive database maintenance."""
        try:
            maintenance_results = {
                'started_at': datetime.utcnow().isoformat(),
                'tasks': []
            }
            
            async with get_db() as session:
                # 1. Analyze performance
                analysis = await self.analyze_query_performance(session)
                maintenance_results['tasks'].append({
                    'task': 'performance_analysis',
                    'result': analysis,
                    'status': 'completed' if 'error' not in analysis else 'failed'
                })
                
                # 2. Create missing indexes
                index_result = await self.create_missing_indexes(session)
                maintenance_results['tasks'].append({
                    'task': 'index_creation',
                    'result': index_result,
                    'status': index_result.get('status', 'unknown')
                })
                
                # 3. Optimize queries
                optimization_result = await self.optimize_queries(session)
                maintenance_results['tasks'].append({
                    'task': 'query_optimization',
                    'result': optimization_result,
                    'status': optimization_result.get('status', 'unknown')
                })
                
                # 4. Check connection pool
                pool_result = await self.optimize_connection_pool()
                maintenance_results['tasks'].append({
                    'task': 'connection_pool_check',
                    'result': pool_result,
                    'status': 'completed' if 'error' not in pool_result else 'failed'
                })
            
            maintenance_results['completed_at'] = datetime.utcnow().isoformat()
            maintenance_results['overall_status'] = 'completed'
            
            # Cache maintenance results
            await cache_manager.set(
                'db_maintenance_last_run',
                maintenance_results,
                expire=86400  # 24 hours
            )
            
            return maintenance_results
            
        except Exception as e:
            logger.error(f"Error running maintenance: {e}")
            return {
                'error': str(e),
                'overall_status': 'failed',
                'timestamp': datetime.utcnow().isoformat()
            }
    
    def get_stats(self) -> Dict[str, Any]:
        """Get optimizer statistics."""
        return {
            **self.stats,
            'last_updated': datetime.utcnow().isoformat()
        }

# Global database optimizer instance
db_optimizer = DatabaseOptimizer()

# Maintenance functions
async def init_database_optimizer():
    """Initialize database optimizer."""
    try:
        logger.info("Initializing database optimizer...")
        # Run initial maintenance
        await db_optimizer.run_maintenance()
        logger.info("Database optimizer initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database optimizer: {e}")

async def cleanup_database_optimizer():
    """Cleanup database optimizer."""
    try:
        logger.info("Cleaning up database optimizer...")
        # Save final stats to cache
        await cache_manager.set(
            'db_optimizer_final_stats',
            db_optimizer.get_stats(),
            expire=86400
        )
        logger.info("Database optimizer cleanup completed")
    except Exception as e:
        logger.error(f"Error during database optimizer cleanup: {e}")

# Scheduled maintenance task
async def scheduled_maintenance():
    """Run scheduled database maintenance."""
    while True:
        try:
            await asyncio.sleep(3600)  # Run every hour
            logger.info("Running scheduled database maintenance...")
            await db_optimizer.run_maintenance()
            logger.info("Scheduled maintenance completed")
        except Exception as e:
            logger.error(f"Error in scheduled maintenance: {e}")
            await asyncio.sleep(300)  # Wait 5 minutes before retry
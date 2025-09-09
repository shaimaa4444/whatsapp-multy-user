#!/usr/bin/env python3
"""
نظام تحسين الأداء الشامل
Performance Optimization System for SaaS WhatsApp AI Platform
"""

import os
import sys
import json
import time
import psutil
import logging
import asyncio
import aioredis
import psycopg2
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor

# إعداد التسجيل
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('performance_optimizer.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class PerformanceConfig:
    """إعدادات تحسين الأداء"""
    database_url: str
    redis_url: str
    max_connections: int = 100
    cache_ttl: int = 3600
    enable_query_optimization: bool = True
    enable_index_analysis: bool = True
    enable_cache_warming: bool = True
    performance_threshold: float = 0.5  # ثانية

class DatabaseOptimizer:
    """محسن قاعدة البيانات"""
    
    def __init__(self, config: PerformanceConfig):
        self.config = config
        self.connection = None
    
    def connect(self):
        """الاتصال بقاعدة البيانات"""
        try:
            self.connection = psycopg2.connect(self.config.database_url)
            self.connection.autocommit = True
            logger.info("Connected to database")
        except Exception as e:
            logger.error(f"Database connection failed: {str(e)}")
            raise
    
    def analyze_slow_queries(self) -> List[Dict]:
        """تحليل الاستعلامات البطيئة"""
        try:
            cursor = self.connection.cursor()
            
            # تفعيل pg_stat_statements إذا لم يكن مفعلاً
            cursor.execute("""
                SELECT EXISTS (
                    SELECT 1 FROM pg_extension WHERE extname = 'pg_stat_statements'
                )
            """)
            
            if not cursor.fetchone()[0]:
                logger.warning("pg_stat_statements extension not installed")
                return []
            
            # الحصول على الاستعلامات البطيئة
            cursor.execute("""
                SELECT 
                    query,
                    calls,
                    total_time,
                    mean_time,
                    rows,
                    100.0 * shared_blks_hit / nullif(shared_blks_hit + shared_blks_read, 0) AS hit_percent
                FROM pg_stat_statements 
                WHERE mean_time > %s
                ORDER BY mean_time DESC 
                LIMIT 20
            """, (self.config.performance_threshold * 1000,))
            
            slow_queries = []
            for row in cursor.fetchall():
                slow_queries.append({
                    'query': row[0][:200] + '...' if len(row[0]) > 200 else row[0],
                    'calls': row[1],
                    'total_time': row[2],
                    'mean_time': row[3],
                    'rows': row[4],
                    'hit_percent': row[5] or 0
                })
            
            logger.info(f"Found {len(slow_queries)} slow queries")
            return slow_queries
            
        except Exception as e:
            logger.error(f"Slow query analysis failed: {str(e)}")
            return []
    
    def analyze_missing_indexes(self) -> List[Dict]:
        """تحليل الفهارس المفقودة"""
        try:
            cursor = self.connection.cursor()
            
            # البحث عن الجداول التي تحتاج فهارس
            cursor.execute("""
                SELECT 
                    schemaname,
                    tablename,
                    attname,
                    n_distinct,
                    correlation
                FROM pg_stats 
                WHERE schemaname = 'public'
                AND n_distinct > 100
                AND correlation < 0.1
                ORDER BY n_distinct DESC
            """)
            
            missing_indexes = []
            for row in cursor.fetchall():
                # فحص إذا كان الفهرس موجود
                cursor.execute("""
                    SELECT COUNT(*) FROM pg_indexes 
                    WHERE schemaname = %s 
                    AND tablename = %s 
                    AND indexdef LIKE %s
                """, (row[0], row[1], f'%{row[2]}%'))
                
                if cursor.fetchone()[0] == 0:
                    missing_indexes.append({
                        'schema': row[0],
                        'table': row[1],
                        'column': row[2],
                        'n_distinct': row[3],
                        'correlation': row[4],
                        'suggested_index': f'CREATE INDEX idx_{row[1]}_{row[2]} ON {row[1]} ({row[2]});'
                    })
            
            logger.info(f"Found {len(missing_indexes)} potential missing indexes")
            return missing_indexes
            
        except Exception as e:
            logger.error(f"Missing index analysis failed: {str(e)}")
            return []
    
    def optimize_table_statistics(self) -> Dict:
        """تحسين إحصائيات الجداول"""
        try:
            cursor = self.connection.cursor()
            
            # الحصول على قائمة الجداول
            cursor.execute("""
                SELECT tablename FROM pg_tables 
                WHERE schemaname = 'public'
            """)
            
            tables = [row[0] for row in cursor.fetchall()]
            optimized_tables = []
            
            for table in tables:
                try:
                    # تحديث الإحصائيات
                    cursor.execute(f'ANALYZE {table}')
                    optimized_tables.append(table)
                    logger.info(f"Analyzed table: {table}")
                except Exception as e:
                    logger.warning(f"Failed to analyze table {table}: {str(e)}")
            
            return {
                'total_tables': len(tables),
                'optimized_tables': len(optimized_tables),
                'tables': optimized_tables
            }
            
        except Exception as e:
            logger.error(f"Table statistics optimization failed: {str(e)}")
            return {}
    
    def create_recommended_indexes(self, missing_indexes: List[Dict]) -> Dict:
        """إنشاء الفهارس المقترحة"""
        try:
            cursor = self.connection.cursor()
            created_indexes = []
            failed_indexes = []
            
            for index_info in missing_indexes:
                try:
                    cursor.execute(index_info['suggested_index'])
                    created_indexes.append(index_info['suggested_index'])
                    logger.info(f"Created index: {index_info['suggested_index']}")
                except Exception as e:
                    failed_indexes.append({
                        'index': index_info['suggested_index'],
                        'error': str(e)
                    })
                    logger.warning(f"Failed to create index: {str(e)}")
            
            return {
                'created_count': len(created_indexes),
                'failed_count': len(failed_indexes),
                'created_indexes': created_indexes,
                'failed_indexes': failed_indexes
            }
            
        except Exception as e:
            logger.error(f"Index creation failed: {str(e)}")
            return {}
    
    def optimize_connection_pool(self) -> Dict:
        """تحسين مجموعة الاتصالات"""
        try:
            cursor = self.connection.cursor()
            
            # فحص الاتصالات الحالية
            cursor.execute("""
                SELECT 
                    state,
                    COUNT(*) as count
                FROM pg_stat_activity 
                WHERE datname = current_database()
                GROUP BY state
            """)
            
            connection_stats = {}
            for row in cursor.fetchall():
                connection_stats[row[0] or 'unknown'] = row[1]
            
            # اقتراحات التحسين
            recommendations = []
            total_connections = sum(connection_stats.values())
            
            if total_connections > self.config.max_connections * 0.8:
                recommendations.append("Consider increasing max_connections")
            
            if connection_stats.get('idle', 0) > total_connections * 0.3:
                recommendations.append("Too many idle connections, consider connection pooling")
            
            return {
                'current_connections': connection_stats,
                'total_connections': total_connections,
                'max_connections': self.config.max_connections,
                'recommendations': recommendations
            }
            
        except Exception as e:
            logger.error(f"Connection pool optimization failed: {str(e)}")
            return {}
    
    def close(self):
        """إغلاق الاتصال"""
        if self.connection:
            self.connection.close()
            logger.info("Database connection closed")

class CacheOptimizer:
    """محسن التخزين المؤقت"""
    
    def __init__(self, config: PerformanceConfig):
        self.config = config
        self.redis = None
    
    async def connect(self):
        """الاتصال بـ Redis"""
        try:
            self.redis = aioredis.from_url(self.config.redis_url)
            await self.redis.ping()
            logger.info("Connected to Redis")
        except Exception as e:
            logger.error(f"Redis connection failed: {str(e)}")
            raise
    
    async def analyze_cache_performance(self) -> Dict:
        """تحليل أداء التخزين المؤقت"""
        try:
            info = await self.redis.info()
            
            # حساب معدل الإصابة
            hits = info.get('keyspace_hits', 0)
            misses = info.get('keyspace_misses', 0)
            total_requests = hits + misses
            hit_rate = (hits / total_requests * 100) if total_requests > 0 else 0
            
            # تحليل استخدام الذاكرة
            used_memory = info.get('used_memory', 0)
            max_memory = info.get('maxmemory', 0)
            memory_usage = (used_memory / max_memory * 100) if max_memory > 0 else 0
            
            # اقتراحات التحسين
            recommendations = []
            if hit_rate < 80:
                recommendations.append("Low cache hit rate, consider increasing TTL or cache size")
            if memory_usage > 80:
                recommendations.append("High memory usage, consider increasing max memory or implementing eviction")
            
            return {
                'hit_rate': round(hit_rate, 2),
                'total_requests': total_requests,
                'memory_usage_percent': round(memory_usage, 2),
                'used_memory_mb': round(used_memory / 1024 / 1024, 2),
                'connected_clients': info.get('connected_clients', 0),
                'recommendations': recommendations
            }
            
        except Exception as e:
            logger.error(f"Cache performance analysis failed: {str(e)}")
            return {}
    
    async def warm_cache(self, warm_data: List[Dict]) -> Dict:
        """تسخين التخزين المؤقت"""
        try:
            warmed_keys = 0
            failed_keys = 0
            
            for item in warm_data:
                try:
                    key = item['key']
                    value = json.dumps(item['value'])
                    ttl = item.get('ttl', self.config.cache_ttl)
                    
                    await self.redis.setex(key, ttl, value)
                    warmed_keys += 1
                except Exception as e:
                    failed_keys += 1
                    logger.warning(f"Failed to warm cache key {item.get('key', 'unknown')}: {str(e)}")
            
            logger.info(f"Cache warming completed: {warmed_keys} keys warmed, {failed_keys} failed")
            return {
                'warmed_keys': warmed_keys,
                'failed_keys': failed_keys,
                'total_keys': len(warm_data)
            }
            
        except Exception as e:
            logger.error(f"Cache warming failed: {str(e)}")
            return {}
    
    async def optimize_cache_keys(self) -> Dict:
        """تحسين مفاتيح التخزين المؤقت"""
        try:
            # الحصول على عينة من المفاتيح
            keys = await self.redis.keys('*')
            
            # تحليل أنماط المفاتيح
            key_patterns = {}
            expired_keys = []
            large_keys = []
            
            for key in keys[:1000]:  # تحليل أول 1000 مفتاح
                try:
                    # فحص انتهاء الصلاحية
                    ttl = await self.redis.ttl(key)
                    if ttl == -1:  # لا يوجد انتهاء صلاحية
                        expired_keys.append(key.decode() if isinstance(key, bytes) else key)
                    
                    # فحص حجم القيمة
                    memory_usage = await self.redis.memory_usage(key)
                    if memory_usage and memory_usage > 1024 * 1024:  # أكبر من 1MB
                        large_keys.append({
                            'key': key.decode() if isinstance(key, bytes) else key,
                            'size_mb': round(memory_usage / 1024 / 1024, 2)
                        })
                    
                    # تحليل نمط المفتاح
                    key_str = key.decode() if isinstance(key, bytes) else key
                    pattern = key_str.split(':')[0] if ':' in key_str else 'other'
                    key_patterns[pattern] = key_patterns.get(pattern, 0) + 1
                    
                except Exception as e:
                    logger.warning(f"Failed to analyze key {key}: {str(e)}")
            
            return {
                'total_keys': len(keys),
                'key_patterns': key_patterns,
                'keys_without_ttl': len(expired_keys),
                'large_keys': large_keys[:10],  # أكبر 10 مفاتيح
                'recommendations': [
                    f"Set TTL for {len(expired_keys)} keys without expiration" if expired_keys else None,
                    f"Consider optimizing {len(large_keys)} large keys" if large_keys else None
                ]
            }
            
        except Exception as e:
            logger.error(f"Cache key optimization failed: {str(e)}")
            return {}
    
    async def close(self):
        """إغلاق الاتصال"""
        if self.redis:
            await self.redis.close()
            logger.info("Redis connection closed")

class SystemOptimizer:
    """محسن النظام"""
    
    def __init__(self, config: PerformanceConfig):
        self.config = config
    
    def analyze_system_resources(self) -> Dict:
        """تحليل موارد النظام"""
        try:
            # معلومات المعالج
            cpu_percent = psutil.cpu_percent(interval=1)
            cpu_count = psutil.cpu_count()
            
            # معلومات الذاكرة
            memory = psutil.virtual_memory()
            
            # معلومات القرص
            disk = psutil.disk_usage('/')
            
            # معلومات الشبكة
            network = psutil.net_io_counters()
            
            # العمليات الأكثر استهلاكاً للموارد
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    if proc.info['cpu_percent'] > 5 or proc.info['memory_percent'] > 5:
                        processes.append(proc.info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            processes.sort(key=lambda x: x['cpu_percent'], reverse=True)
            
            # اقتراحات التحسين
            recommendations = []
            if cpu_percent > 80:
                recommendations.append("High CPU usage detected, consider scaling or optimization")
            if memory.percent > 80:
                recommendations.append("High memory usage detected, consider increasing RAM")
            if disk.percent > 80:
                recommendations.append("High disk usage detected, consider cleanup or expansion")
            
            return {
                'cpu': {
                    'usage_percent': cpu_percent,
                    'core_count': cpu_count
                },
                'memory': {
                    'usage_percent': memory.percent,
                    'available_gb': round(memory.available / 1024**3, 2),
                    'total_gb': round(memory.total / 1024**3, 2)
                },
                'disk': {
                    'usage_percent': disk.percent,
                    'free_gb': round(disk.free / 1024**3, 2),
                    'total_gb': round(disk.total / 1024**3, 2)
                },
                'network': {
                    'bytes_sent': network.bytes_sent,
                    'bytes_recv': network.bytes_recv
                },
                'top_processes': processes[:10],
                'recommendations': recommendations
            }
            
        except Exception as e:
            logger.error(f"System resource analysis failed: {str(e)}")
            return {}
    
    def optimize_system_settings(self) -> Dict:
        """تحسين إعدادات النظام"""
        try:
            optimizations = []
            
            # فحص إعدادات الشبكة
            try:
                with open('/proc/sys/net/core/somaxconn', 'r') as f:
                    somaxconn = int(f.read().strip())
                if somaxconn < 1024:
                    optimizations.append({
                        'setting': 'net.core.somaxconn',
                        'current': somaxconn,
                        'recommended': 1024,
                        'command': 'echo 1024 > /proc/sys/net/core/somaxconn'
                    })
            except Exception:
                pass
            
            # فحص إعدادات الذاكرة
            try:
                with open('/proc/sys/vm/swappiness', 'r') as f:
                    swappiness = int(f.read().strip())
                if swappiness > 10:
                    optimizations.append({
                        'setting': 'vm.swappiness',
                        'current': swappiness,
                        'recommended': 10,
                        'command': 'echo 10 > /proc/sys/vm/swappiness'
                    })
            except Exception:
                pass
            
            return {
                'optimizations_found': len(optimizations),
                'optimizations': optimizations
            }
            
        except Exception as e:
            logger.error(f"System settings optimization failed: {str(e)}")
            return {}

class PerformanceOptimizer:
    """محسن الأداء الرئيسي"""
    
    def __init__(self, config: PerformanceConfig):
        self.config = config
        self.db_optimizer = DatabaseOptimizer(config)
        self.cache_optimizer = CacheOptimizer(config)
        self.system_optimizer = SystemOptimizer(config)
    
    async def run_full_optimization(self) -> Dict:
        """تنفيذ تحسين شامل للأداء"""
        try:
            logger.info("Starting full performance optimization")
            
            optimization_results = {
                'timestamp': time.time(),
                'database': {},
                'cache': {},
                'system': {},
                'summary': {}
            }
            
            # تحسين قاعدة البيانات
            if self.config.enable_query_optimization:
                try:
                    self.db_optimizer.connect()
                    
                    # تحليل الاستعلامات البطيئة
                    slow_queries = self.db_optimizer.analyze_slow_queries()
                    optimization_results['database']['slow_queries'] = slow_queries
                    
                    # تحليل الفهارس المفقودة
                    if self.config.enable_index_analysis:
                        missing_indexes = self.db_optimizer.analyze_missing_indexes()
                        optimization_results['database']['missing_indexes'] = missing_indexes
                        
                        # إنشاء الفهارس المقترحة (اختياري)
                        if missing_indexes:
                            index_results = self.db_optimizer.create_recommended_indexes(missing_indexes[:5])  # أول 5 فقط
                            optimization_results['database']['index_creation'] = index_results
                    
                    # تحسين إحصائيات الجداول
                    stats_results = self.db_optimizer.optimize_table_statistics()
                    optimization_results['database']['table_statistics'] = stats_results
                    
                    # تحسين مجموعة الاتصالات
                    connection_results = self.db_optimizer.optimize_connection_pool()
                    optimization_results['database']['connection_pool'] = connection_results
                    
                    self.db_optimizer.close()
                    
                except Exception as e:
                    logger.error(f"Database optimization failed: {str(e)}")
                    optimization_results['database']['error'] = str(e)
            
            # تحسين التخزين المؤقت
            try:
                await self.cache_optimizer.connect()
                
                # تحليل أداء التخزين المؤقت
                cache_performance = await self.cache_optimizer.analyze_cache_performance()
                optimization_results['cache']['performance'] = cache_performance
                
                # تحسين مفاتيح التخزين المؤقت
                key_optimization = await self.cache_optimizer.optimize_cache_keys()
                optimization_results['cache']['key_optimization'] = key_optimization
                
                # تسخين التخزين المؤقت
                if self.config.enable_cache_warming:
                    warm_data = self._get_cache_warm_data()
                    if warm_data:
                        warming_results = await self.cache_optimizer.warm_cache(warm_data)
                        optimization_results['cache']['warming'] = warming_results
                
                await self.cache_optimizer.close()
                
            except Exception as e:
                logger.error(f"Cache optimization failed: {str(e)}")
                optimization_results['cache']['error'] = str(e)
            
            # تحسين النظام
            try:
                system_analysis = self.system_optimizer.analyze_system_resources()
                optimization_results['system']['resources'] = system_analysis
                
                system_settings = self.system_optimizer.optimize_system_settings()
                optimization_results['system']['settings'] = system_settings
                
            except Exception as e:
                logger.error(f"System optimization failed: {str(e)}")
                optimization_results['system']['error'] = str(e)
            
            # ملخص النتائج
            optimization_results['summary'] = self._generate_summary(optimization_results)
            
            logger.info("Full performance optimization completed")
            return optimization_results
            
        except Exception as e:
            logger.error(f"Performance optimization failed: {str(e)}")
            return {
                'timestamp': time.time(),
                'error': str(e),
                'status': 'failed'
            }
    
    def _get_cache_warm_data(self) -> List[Dict]:
        """الحصول على بيانات تسخين التخزين المؤقت"""
        # بيانات تجريبية - يجب تخصيصها حسب التطبيق
        return [
            {
                'key': 'user:popular_contacts',
                'value': {'contacts': []},
                'ttl': 3600
            },
            {
                'key': 'messages:templates',
                'value': {'templates': []},
                'ttl': 7200
            }
        ]
    
    def _generate_summary(self, results: Dict) -> Dict:
        """إنشاء ملخص نتائج التحسين"""
        summary = {
            'total_optimizations': 0,
            'critical_issues': [],
            'recommendations': [],
            'performance_score': 100
        }
        
        # تحليل نتائج قاعدة البيانات
        if 'database' in results and 'slow_queries' in results['database']:
            slow_queries_count = len(results['database']['slow_queries'])
            if slow_queries_count > 0:
                summary['critical_issues'].append(f"{slow_queries_count} slow queries detected")
                summary['performance_score'] -= min(slow_queries_count * 5, 30)
        
        # تحليل نتائج التخزين المؤقت
        if 'cache' in results and 'performance' in results['cache']:
            hit_rate = results['cache']['performance'].get('hit_rate', 0)
            if hit_rate < 80:
                summary['critical_issues'].append(f"Low cache hit rate: {hit_rate}%")
                summary['performance_score'] -= (80 - hit_rate)
        
        # تحليل نتائج النظام
        if 'system' in results and 'resources' in results['system']:
            cpu_usage = results['system']['resources'].get('cpu', {}).get('usage_percent', 0)
            memory_usage = results['system']['resources'].get('memory', {}).get('usage_percent', 0)
            
            if cpu_usage > 80:
                summary['critical_issues'].append(f"High CPU usage: {cpu_usage}%")
                summary['performance_score'] -= (cpu_usage - 80)
            
            if memory_usage > 80:
                summary['critical_issues'].append(f"High memory usage: {memory_usage}%")
                summary['performance_score'] -= (memory_usage - 80)
        
        # ضمان أن النتيجة لا تقل عن 0
        summary['performance_score'] = max(0, summary['performance_score'])
        
        return summary

async def main():
    """الدالة الرئيسية"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Performance optimizer for SaaS WhatsApp AI')
    parser.add_argument('--database-only', action='store_true', help='Optimize database only')
    parser.add_argument('--cache-only', action='store_true', help='Optimize cache only')
    parser.add_argument('--system-only', action='store_true', help='Optimize system only')
    parser.add_argument('--output', type=str, help='Output file for results')
    
    args = parser.parse_args()
    
    # قراءة الإعدادات من متغيرات البيئة
    config = PerformanceConfig(
        database_url=os.getenv('DATABASE_URL', 'postgresql://user:pass@localhost/db'),
        redis_url=os.getenv('REDIS_URL', 'redis://localhost:6379'),
        max_connections=int(os.getenv('MAX_DB_CONNECTIONS', '100')),
        cache_ttl=int(os.getenv('CACHE_TTL', '3600')),
        enable_query_optimization=os.getenv('ENABLE_QUERY_OPTIMIZATION', 'true').lower() == 'true',
        enable_index_analysis=os.getenv('ENABLE_INDEX_ANALYSIS', 'true').lower() == 'true',
        enable_cache_warming=os.getenv('ENABLE_CACHE_WARMING', 'true').lower() == 'true',
        performance_threshold=float(os.getenv('PERFORMANCE_THRESHOLD', '0.5'))
    )
    
    optimizer = PerformanceOptimizer(config)
    
    # تنفيذ التحسين
    results = await optimizer.run_full_optimization()
    
    # حفظ النتائج
    if args.output:
        with open(args.output, 'w') as f:
            json.dump(results, f, indent=2)
        logger.info(f"Results saved to {args.output}")
    else:
        print(json.dumps(results, indent=2))
    
    # إنهاء البرنامج بحالة الخطأ إذا فشلت العملية
    if results.get('status') == 'failed':
        sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())
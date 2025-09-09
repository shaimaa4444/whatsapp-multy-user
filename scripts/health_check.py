#!/usr/bin/env python3
"""
نظام فحص الصحة الشامل
Comprehensive Health Check System for SaaS WhatsApp AI Platform
"""

import os
import sys
import json
import time
import psutil
import logging
import asyncio
import aiohttp
import aioredis
import psycopg2
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

# إعداد التسجيل
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('health_check.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class HealthCheckConfig:
    """إعدادات فحص الصحة"""
    database_url: str
    redis_url: str
    services_urls: Dict[str, str]
    check_interval: int = 60  # ثانية
    timeout: int = 30  # ثانية
    max_retries: int = 3
    alert_webhook: Optional[str] = None
    metrics_endpoint: Optional[str] = None
    enable_detailed_checks: bool = True
    cpu_threshold: float = 80.0  # %
    memory_threshold: float = 80.0  # %
    disk_threshold: float = 80.0  # %
    response_time_threshold: float = 2.0  # ثانية

@dataclass
class HealthStatus:
    """حالة الصحة"""
    service: str
    status: str  # healthy, unhealthy, warning, unknown
    response_time: Optional[float] = None
    error: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    timestamp: float = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()

class DatabaseHealthChecker:
    """فاحص صحة قاعدة البيانات"""
    
    def __init__(self, config: HealthCheckConfig):
        self.config = config
        self.connection = None
    
    async def check_health(self) -> HealthStatus:
        """فحص صحة قاعدة البيانات"""
        try:
            start_time = time.time()
            
            # الاتصال بقاعدة البيانات
            self.connection = psycopg2.connect(
                self.config.database_url,
                connect_timeout=self.config.timeout
            )
            
            cursor = self.connection.cursor()
            
            # فحص أساسي - استعلام بسيط
            cursor.execute('SELECT 1')
            cursor.fetchone()
            
            response_time = time.time() - start_time
            
            # فحوصات تفصيلية
            details = {}
            if self.config.enable_detailed_checks:
                details = await self._detailed_database_checks(cursor)
            
            # تحديد الحالة
            status = 'healthy'
            if response_time > self.config.response_time_threshold:
                status = 'warning'
            
            # فحص المشاكل الحرجة
            if details.get('active_connections', 0) > details.get('max_connections', 100) * 0.9:
                status = 'warning'
            
            if details.get('deadlocks', 0) > 0:
                status = 'warning'
            
            return HealthStatus(
                service='database',
                status=status,
                response_time=round(response_time, 3),
                details=details
            )
            
        except psycopg2.OperationalError as e:
            return HealthStatus(
                service='database',
                status='unhealthy',
                error=f'Connection failed: {str(e)}'
            )
        except Exception as e:
            return HealthStatus(
                service='database',
                status='unhealthy',
                error=str(e)
            )
        finally:
            if self.connection:
                self.connection.close()
    
    async def _detailed_database_checks(self, cursor) -> Dict[str, Any]:
        """فحوصات تفصيلية لقاعدة البيانات"""
        details = {}
        
        try:
            # عدد الاتصالات النشطة
            cursor.execute("""
                SELECT COUNT(*) FROM pg_stat_activity 
                WHERE state = 'active'
            """)
            details['active_connections'] = cursor.fetchone()[0]
            
            # الحد الأقصى للاتصالات
            cursor.execute('SHOW max_connections')
            details['max_connections'] = int(cursor.fetchone()[0])
            
            # حجم قاعدة البيانات
            cursor.execute("""
                SELECT pg_size_pretty(pg_database_size(current_database()))
            """)
            details['database_size'] = cursor.fetchone()[0]
            
            # الاستعلامات البطيئة (إذا كان pg_stat_statements مفعل)
            try:
                cursor.execute("""
                    SELECT COUNT(*) FROM pg_stat_statements 
                    WHERE mean_time > 1000
                """)
                details['slow_queries'] = cursor.fetchone()[0]
            except:
                details['slow_queries'] = 'N/A'
            
            # المعاملات المعلقة
            cursor.execute("""
                SELECT COUNT(*) FROM pg_stat_activity 
                WHERE state IN ('idle in transaction', 'idle in transaction (aborted)')
            """)
            details['idle_transactions'] = cursor.fetchone()[0]
            
            # الـ Deadlocks
            cursor.execute("""
                SELECT deadlocks FROM pg_stat_database 
                WHERE datname = current_database()
            """)
            details['deadlocks'] = cursor.fetchone()[0] or 0
            
            # معدل الإصابة في Buffer
            cursor.execute("""
                SELECT 
                    round(100.0 * blks_hit / (blks_hit + blks_read), 2) as hit_ratio
                FROM pg_stat_database 
                WHERE datname = current_database()
            """)
            result = cursor.fetchone()
            details['buffer_hit_ratio'] = result[0] if result and result[0] else 0
            
            # حالة الـ Replication (إذا كان موجود)
            try:
                cursor.execute("""
                    SELECT state, sync_state FROM pg_stat_replication
                """)
                replication_info = cursor.fetchall()
                details['replication_status'] = [
                    {'state': row[0], 'sync_state': row[1]} 
                    for row in replication_info
                ] if replication_info else []
            except:
                details['replication_status'] = []
            
        except Exception as e:
            logger.warning(f"Detailed database checks failed: {str(e)}")
        
        return details

class RedisHealthChecker:
    """فاحص صحة Redis"""
    
    def __init__(self, config: HealthCheckConfig):
        self.config = config
        self.redis = None
    
    async def check_health(self) -> HealthStatus:
        """فحص صحة Redis"""
        try:
            start_time = time.time()
            
            # الاتصال بـ Redis
            self.redis = aioredis.from_url(
                self.config.redis_url,
                socket_timeout=self.config.timeout,
                socket_connect_timeout=self.config.timeout
            )
            
            # فحص أساسي - ping
            await self.redis.ping()
            
            response_time = time.time() - start_time
            
            # فحوصات تفصيلية
            details = {}
            if self.config.enable_detailed_checks:
                details = await self._detailed_redis_checks()
            
            # تحديد الحالة
            status = 'healthy'
            if response_time > self.config.response_time_threshold:
                status = 'warning'
            
            # فحص المشاكل الحرجة
            memory_usage = details.get('memory_usage_percent', 0)
            if memory_usage > 90:
                status = 'warning'
            
            connected_clients = details.get('connected_clients', 0)
            if connected_clients > 1000:  # حد تحذيري
                status = 'warning'
            
            return HealthStatus(
                service='redis',
                status=status,
                response_time=round(response_time, 3),
                details=details
            )
            
        except aioredis.ConnectionError as e:
            return HealthStatus(
                service='redis',
                status='unhealthy',
                error=f'Connection failed: {str(e)}'
            )
        except Exception as e:
            return HealthStatus(
                service='redis',
                status='unhealthy',
                error=str(e)
            )
        finally:
            if self.redis:
                await self.redis.close()
    
    async def _detailed_redis_checks(self) -> Dict[str, Any]:
        """فحوصات تفصيلية لـ Redis"""
        details = {}
        
        try:
            # معلومات Redis
            info = await self.redis.info()
            
            # استخدام الذاكرة
            used_memory = info.get('used_memory', 0)
            max_memory = info.get('maxmemory', 0)
            details['used_memory_mb'] = round(used_memory / 1024 / 1024, 2)
            details['max_memory_mb'] = round(max_memory / 1024 / 1024, 2) if max_memory > 0 else 'unlimited'
            details['memory_usage_percent'] = round(
                (used_memory / max_memory * 100) if max_memory > 0 else 0, 2
            )
            
            # الاتصالات
            details['connected_clients'] = info.get('connected_clients', 0)
            details['blocked_clients'] = info.get('blocked_clients', 0)
            
            # معدل الإصابة في Cache
            hits = info.get('keyspace_hits', 0)
            misses = info.get('keyspace_misses', 0)
            total_requests = hits + misses
            details['cache_hit_rate'] = round(
                (hits / total_requests * 100) if total_requests > 0 else 0, 2
            )
            
            # عدد المفاتيح
            details['total_keys'] = 0
            for db_key, db_info in info.items():
                if db_key.startswith('db'):
                    if isinstance(db_info, dict) and 'keys' in db_info:
                        details['total_keys'] += db_info['keys']
            
            # معلومات الخادم
            details['redis_version'] = info.get('redis_version', 'unknown')
            details['uptime_seconds'] = info.get('uptime_in_seconds', 0)
            details['role'] = info.get('role', 'unknown')
            
            # معلومات الـ Replication
            if info.get('role') == 'master':
                details['connected_slaves'] = info.get('connected_slaves', 0)
            elif info.get('role') == 'slave':
                details['master_link_status'] = info.get('master_link_status', 'unknown')
                details['master_last_io_seconds_ago'] = info.get('master_last_io_seconds_ago', 0)
            
            # فحص بسيط للكتابة والقراءة
            test_key = f'health_check_{int(time.time())}'
            await self.redis.set(test_key, 'test_value', ex=60)
            test_value = await self.redis.get(test_key)
            await self.redis.delete(test_key)
            
            details['read_write_test'] = 'passed' if test_value == b'test_value' else 'failed'
            
        except Exception as e:
            logger.warning(f"Detailed Redis checks failed: {str(e)}")
            details['detailed_checks_error'] = str(e)
        
        return details

class ServiceHealthChecker:
    """فاحص صحة الخدمات الخارجية"""
    
    def __init__(self, config: HealthCheckConfig):
        self.config = config
    
    async def check_services_health(self) -> List[HealthStatus]:
        """فحص صحة جميع الخدمات"""
        health_results = []
        
        async with aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=self.config.timeout)
        ) as session:
            
            tasks = []
            for service_name, service_url in self.config.services_urls.items():
                task = self._check_single_service(session, service_name, service_url)
                tasks.append(task)
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for result in results:
                if isinstance(result, HealthStatus):
                    health_results.append(result)
                elif isinstance(result, Exception):
                    health_results.append(HealthStatus(
                        service='unknown',
                        status='unhealthy',
                        error=str(result)
                    ))
        
        return health_results
    
    async def _check_single_service(self, session: aiohttp.ClientSession, 
                                   service_name: str, service_url: str) -> HealthStatus:
        """فحص خدمة واحدة"""
        for attempt in range(self.config.max_retries):
            try:
                start_time = time.time()
                
                async with session.get(service_url) as response:
                    response_time = time.time() - start_time
                    
                    if response.status == 200:
                        # محاولة قراءة البيانات
                        try:
                            response_data = await response.json()
                        except:
                            response_data = {'status': 'ok'}
                        
                        # تحديد الحالة بناءً على وقت الاستجابة
                        status = 'healthy'
                        if response_time > self.config.response_time_threshold:
                            status = 'warning'
                        
                        return HealthStatus(
                            service=service_name,
                            status=status,
                            response_time=round(response_time, 3),
                            details={
                                'http_status': response.status,
                                'response_data': response_data,
                                'attempt': attempt + 1
                            }
                        )
                    else:
                        # إذا لم تكن الحالة 200، جرب مرة أخرى
                        if attempt == self.config.max_retries - 1:
                            return HealthStatus(
                                service=service_name,
                                status='unhealthy',
                                response_time=round(response_time, 3),
                                error=f'HTTP {response.status}',
                                details={
                                    'http_status': response.status,
                                    'attempts': attempt + 1
                                }
                            )
                        
                        # انتظار قبل المحاولة التالية
                        await asyncio.sleep(1)
                        
            except asyncio.TimeoutError:
                if attempt == self.config.max_retries - 1:
                    return HealthStatus(
                        service=service_name,
                        status='unhealthy',
                        error='Timeout',
                        details={'attempts': attempt + 1}
                    )
                await asyncio.sleep(1)
                
            except Exception as e:
                if attempt == self.config.max_retries - 1:
                    return HealthStatus(
                        service=service_name,
                        status='unhealthy',
                        error=str(e),
                        details={'attempts': attempt + 1}
                    )
                await asyncio.sleep(1)
        
        return HealthStatus(
            service=service_name,
            status='unknown',
            error='Max retries exceeded'
        )

class SystemHealthChecker:
    """فاحص صحة النظام"""
    
    def __init__(self, config: HealthCheckConfig):
        self.config = config
    
    def check_system_health(self) -> HealthStatus:
        """فحص صحة النظام"""
        try:
            details = {}
            warnings = []
            
            # فحص المعالج
            cpu_percent = psutil.cpu_percent(interval=1)
            details['cpu_usage_percent'] = cpu_percent
            details['cpu_count'] = psutil.cpu_count()
            
            if cpu_percent > self.config.cpu_threshold:
                warnings.append(f'High CPU usage: {cpu_percent}%')
            
            # فحص الذاكرة
            memory = psutil.virtual_memory()
            details['memory_usage_percent'] = memory.percent
            details['memory_available_gb'] = round(memory.available / 1024**3, 2)
            details['memory_total_gb'] = round(memory.total / 1024**3, 2)
            
            if memory.percent > self.config.memory_threshold:
                warnings.append(f'High memory usage: {memory.percent}%')
            
            # فحص القرص
            disk = psutil.disk_usage('/')
            details['disk_usage_percent'] = round(disk.used / disk.total * 100, 2)
            details['disk_free_gb'] = round(disk.free / 1024**3, 2)
            details['disk_total_gb'] = round(disk.total / 1024**3, 2)
            
            if details['disk_usage_percent'] > self.config.disk_threshold:
                warnings.append(f'High disk usage: {details["disk_usage_percent"]}%')
            
            # فحص الشبكة
            network = psutil.net_io_counters()
            details['network_bytes_sent'] = network.bytes_sent
            details['network_bytes_recv'] = network.bytes_recv
            details['network_packets_sent'] = network.packets_sent
            details['network_packets_recv'] = network.packets_recv
            
            # فحص العمليات
            process_count = len(psutil.pids())
            details['process_count'] = process_count
            
            # العمليات الأكثر استهلاكاً للموارد
            top_processes = []
            for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent']):
                try:
                    if proc.info['cpu_percent'] > 5 or proc.info['memory_percent'] > 5:
                        top_processes.append({
                            'pid': proc.info['pid'],
                            'name': proc.info['name'],
                            'cpu_percent': proc.info['cpu_percent'],
                            'memory_percent': round(proc.info['memory_percent'], 2)
                        })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            
            # ترتيب حسب استهلاك المعالج
            top_processes.sort(key=lambda x: x['cpu_percent'], reverse=True)
            details['top_processes'] = top_processes[:10]
            
            # فحص مساحة التخزين المؤقت
            try:
                temp_usage = psutil.disk_usage('/tmp')
                details['temp_usage_percent'] = round(temp_usage.used / temp_usage.total * 100, 2)
                
                if details['temp_usage_percent'] > 80:
                    warnings.append(f'High temp directory usage: {details["temp_usage_percent"]}%')
            except:
                pass
            
            # فحص Load Average (Linux/Unix)
            try:
                load_avg = os.getloadavg()
                details['load_average'] = {
                    '1min': load_avg[0],
                    '5min': load_avg[1],
                    '15min': load_avg[2]
                }
                
                cpu_count = psutil.cpu_count()
                if load_avg[0] > cpu_count * 0.8:
                    warnings.append(f'High load average: {load_avg[0]}')
            except:
                pass
            
            # تحديد الحالة العامة
            if warnings:
                status = 'warning'
                details['warnings'] = warnings
            else:
                status = 'healthy'
            
            return HealthStatus(
                service='system',
                status=status,
                details=details
            )
            
        except Exception as e:
            return HealthStatus(
                service='system',
                status='unhealthy',
                error=str(e)
            )

class HealthCheckManager:
    """مدير فحص الصحة الرئيسي"""
    
    def __init__(self, config: HealthCheckConfig):
        self.config = config
        self.db_checker = DatabaseHealthChecker(config)
        self.redis_checker = RedisHealthChecker(config)
        self.service_checker = ServiceHealthChecker(config)
        self.system_checker = SystemHealthChecker(config)
        self.health_history = []
    
    async def run_full_health_check(self) -> Dict[str, Any]:
        """تنفيذ فحص صحة شامل"""
        try:
            logger.info("Starting comprehensive health check")
            
            health_report = {
                'timestamp': time.time(),
                'datetime': datetime.now().isoformat(),
                'checks': {},
                'summary': {}
            }
            
            # فحص قاعدة البيانات
            try:
                db_health = await self.db_checker.check_health()
                health_report['checks']['database'] = asdict(db_health)
                logger.info(f"Database health: {db_health.status}")
            except Exception as e:
                health_report['checks']['database'] = {
                    'service': 'database',
                    'status': 'error',
                    'error': str(e),
                    'timestamp': time.time()
                }
                logger.error(f"Database health check failed: {str(e)}")
            
            # فحص Redis
            try:
                redis_health = await self.redis_checker.check_health()
                health_report['checks']['redis'] = asdict(redis_health)
                logger.info(f"Redis health: {redis_health.status}")
            except Exception as e:
                health_report['checks']['redis'] = {
                    'service': 'redis',
                    'status': 'error',
                    'error': str(e),
                    'timestamp': time.time()
                }
                logger.error(f"Redis health check failed: {str(e)}")
            
            # فحص الخدمات
            try:
                services_health = await self.service_checker.check_services_health()
                for service_health in services_health:
                    health_report['checks'][service_health.service] = asdict(service_health)
                    logger.info(f"Service {service_health.service} health: {service_health.status}")
            except Exception as e:
                health_report['checks']['services'] = {
                    'service': 'services',
                    'status': 'error',
                    'error': str(e),
                    'timestamp': time.time()
                }
                logger.error(f"Services health check failed: {str(e)}")
            
            # فحص النظام
            try:
                system_health = self.system_checker.check_system_health()
                health_report['checks']['system'] = asdict(system_health)
                logger.info(f"System health: {system_health.status}")
            except Exception as e:
                health_report['checks']['system'] = {
                    'service': 'system',
                    'status': 'error',
                    'error': str(e),
                    'timestamp': time.time()
                }
                logger.error(f"System health check failed: {str(e)}")
            
            # إنشاء الملخص
            health_report['summary'] = self._generate_health_summary(health_report['checks'])
            
            # حفظ في التاريخ
            self.health_history.append(health_report)
            
            # الاحتفاظ بآخر 100 تقرير فقط
            if len(self.health_history) > 100:
                self.health_history = self.health_history[-100:]
            
            # إرسال التنبيهات إذا لزم الأمر
            await self._send_alerts_if_needed(health_report)
            
            # إرسال المقاييس
            await self._send_metrics(health_report)
            
            logger.info(f"Health check completed. Overall status: {health_report['summary']['overall_status']}")
            return health_report
            
        except Exception as e:
            logger.error(f"Health check failed: {str(e)}")
            return {
                'timestamp': time.time(),
                'datetime': datetime.now().isoformat(),
                'status': 'error',
                'error': str(e)
            }
    
    def _generate_health_summary(self, checks: Dict[str, Any]) -> Dict[str, Any]:
        """إنشاء ملخص الصحة"""
        summary = {
            'total_checks': len(checks),
            'healthy_count': 0,
            'warning_count': 0,
            'unhealthy_count': 0,
            'error_count': 0,
            'overall_status': 'healthy',
            'critical_issues': [],
            'warnings': [],
            'average_response_time': 0
        }
        
        response_times = []
        
        for service_name, check_result in checks.items():
            status = check_result.get('status', 'unknown')
            
            if status == 'healthy':
                summary['healthy_count'] += 1
            elif status == 'warning':
                summary['warning_count'] += 1
                summary['warnings'].append(f"{service_name}: {check_result.get('error', 'Warning condition')}")
            elif status == 'unhealthy':
                summary['unhealthy_count'] += 1
                summary['critical_issues'].append(f"{service_name}: {check_result.get('error', 'Unhealthy')}")
            elif status == 'error':
                summary['error_count'] += 1
                summary['critical_issues'].append(f"{service_name}: {check_result.get('error', 'Check error')}")
            
            # جمع أوقات الاستجابة
            response_time = check_result.get('response_time')
            if response_time is not None:
                response_times.append(response_time)
        
        # حساب متوسط وقت الاستجابة
        if response_times:
            summary['average_response_time'] = round(sum(response_times) / len(response_times), 3)
        
        # تحديد الحالة العامة
        if summary['unhealthy_count'] > 0 or summary['error_count'] > 0:
            summary['overall_status'] = 'unhealthy'
        elif summary['warning_count'] > 0:
            summary['overall_status'] = 'warning'
        else:
            summary['overall_status'] = 'healthy'
        
        return summary
    
    async def _send_alerts_if_needed(self, health_report: Dict[str, Any]):
        """إرسال التنبيهات عند الحاجة"""
        if not self.config.alert_webhook:
            return
        
        summary = health_report.get('summary', {})
        
        # إرسال تنبيه إذا كانت هناك مشاكل حرجة
        if summary.get('overall_status') in ['unhealthy', 'warning']:
            try:
                alert_data = {
                    'timestamp': health_report['timestamp'],
                    'overall_status': summary['overall_status'],
                    'critical_issues': summary.get('critical_issues', []),
                    'warnings': summary.get('warnings', []),
                    'healthy_count': summary.get('healthy_count', 0),
                    'unhealthy_count': summary.get('unhealthy_count', 0),
                    'warning_count': summary.get('warning_count', 0)
                }
                
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        self.config.alert_webhook,
                        json=alert_data,
                        timeout=aiohttp.ClientTimeout(total=30)
                    ) as response:
                        if response.status == 200:
                            logger.info("Alert sent successfully")
                        else:
                            logger.warning(f"Alert sending failed with status {response.status}")
                            
            except Exception as e:
                logger.error(f"Failed to send alert: {str(e)}")
    
    async def _send_metrics(self, health_report: Dict[str, Any]):
        """إرسال المقاييس إلى نظام المراقبة"""
        if not self.config.metrics_endpoint:
            return
        
        try:
            # تحويل التقرير إلى مقاييس Prometheus
            metrics = self._convert_to_prometheus_metrics(health_report)
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.config.metrics_endpoint,
                    data=metrics,
                    headers={'Content-Type': 'text/plain'},
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as response:
                    if response.status == 200:
                        logger.debug("Metrics sent successfully")
                    else:
                        logger.warning(f"Metrics sending failed with status {response.status}")
                        
        except Exception as e:
            logger.error(f"Failed to send metrics: {str(e)}")
    
    def _convert_to_prometheus_metrics(self, health_report: Dict[str, Any]) -> str:
        """تحويل التقرير إلى تنسيق Prometheus"""
        metrics = []
        timestamp = int(health_report['timestamp'] * 1000)
        
        # مقاييس الحالة العامة
        summary = health_report.get('summary', {})
        metrics.append(f'health_check_overall_status{{status="{summary.get("overall_status", "unknown")}"}} 1 {timestamp}')
        metrics.append(f'health_check_total_services {summary.get("total_checks", 0)} {timestamp}')
        metrics.append(f'health_check_healthy_services {summary.get("healthy_count", 0)} {timestamp}')
        metrics.append(f'health_check_unhealthy_services {summary.get("unhealthy_count", 0)} {timestamp}')
        metrics.append(f'health_check_warning_services {summary.get("warning_count", 0)} {timestamp}')
        
        # مقاييس الخدمات الفردية
        for service_name, check_result in health_report.get('checks', {}).items():
            status = check_result.get('status', 'unknown')
            status_value = 1 if status == 'healthy' else 0
            
            metrics.append(f'health_check_service_status{{service="{service_name}",status="{status}"}} {status_value} {timestamp}')
            
            # وقت الاستجابة
            response_time = check_result.get('response_time')
            if response_time is not None:
                metrics.append(f'health_check_response_time_seconds{{service="{service_name}"}} {response_time} {timestamp}')
            
            # مقاييس تفصيلية للنظام
            if service_name == 'system' and check_result.get('details'):
                details = check_result['details']
                
                if 'cpu_usage_percent' in details:
                    metrics.append(f'system_cpu_usage_percent {details["cpu_usage_percent"]} {timestamp}')
                
                if 'memory_usage_percent' in details:
                    metrics.append(f'system_memory_usage_percent {details["memory_usage_percent"]} {timestamp}')
                
                if 'disk_usage_percent' in details:
                    metrics.append(f'system_disk_usage_percent {details["disk_usage_percent"]} {timestamp}')
        
        return '\n'.join(metrics)
    
    def get_health_history(self, hours: int = 24) -> List[Dict[str, Any]]:
        """الحصول على تاريخ الصحة"""
        cutoff_time = time.time() - (hours * 3600)
        return [
            report for report in self.health_history 
            if report.get('timestamp', 0) > cutoff_time
        ]
    
    async def run_continuous_monitoring(self):
        """تشغيل المراقبة المستمرة"""
        logger.info(f"Starting continuous health monitoring (interval: {self.config.check_interval}s)")
        
        while True:
            try:
                await self.run_full_health_check()
                await asyncio.sleep(self.config.check_interval)
            except KeyboardInterrupt:
                logger.info("Continuous monitoring stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in continuous monitoring: {str(e)}")
                await asyncio.sleep(self.config.check_interval)

async def main():
    """الدالة الرئيسية"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Health check system for SaaS WhatsApp AI')
    parser.add_argument('--continuous', action='store_true', help='Run continuous monitoring')
    parser.add_argument('--interval', type=int, default=60, help='Check interval in seconds')
    parser.add_argument('--output', type=str, help='Output file for results')
    parser.add_argument('--history', type=int, help='Show health history for N hours')
    
    args = parser.parse_args()
    
    # قراءة الإعدادات من متغيرات البيئة
    config = HealthCheckConfig(
        database_url=os.getenv('DATABASE_URL', 'postgresql://user:pass@localhost/db'),
        redis_url=os.getenv('REDIS_URL', 'redis://localhost:6379'),
        services_urls={
            'frontend': os.getenv('FRONTEND_HEALTH_URL', 'http://localhost:3000/health'),
            'backend': os.getenv('BACKEND_HEALTH_URL', 'http://localhost:8000/health'),
            'gateway': os.getenv('GATEWAY_HEALTH_URL', 'http://localhost:8080/health'),
            'ai-services': os.getenv('AI_SERVICES_HEALTH_URL', 'http://localhost:8001/health')
        },
        check_interval=args.interval,
        timeout=int(os.getenv('HEALTH_CHECK_TIMEOUT', '30')),
        max_retries=int(os.getenv('HEALTH_CHECK_RETRIES', '3')),
        alert_webhook=os.getenv('HEALTH_ALERT_WEBHOOK'),
        metrics_endpoint=os.getenv('HEALTH_METRICS_ENDPOINT'),
        enable_detailed_checks=os.getenv('ENABLE_DETAILED_CHECKS', 'true').lower() == 'true',
        cpu_threshold=float(os.getenv('CPU_THRESHOLD', '80.0')),
        memory_threshold=float(os.getenv('MEMORY_THRESHOLD', '80.0')),
        disk_threshold=float(os.getenv('DISK_THRESHOLD', '80.0')),
        response_time_threshold=float(os.getenv('RESPONSE_TIME_THRESHOLD', '2.0'))
    )
    
    health_manager = HealthCheckManager(config)
    
    if args.history:
        # عرض التاريخ
        history = health_manager.get_health_history(args.history)
        print(json.dumps(history, indent=2))
        return
    
    if args.continuous:
        # تشغيل المراقبة المستمرة
        await health_manager.run_continuous_monitoring()
    else:
        # تشغيل فحص واحد
        results = await health_manager.run_full_health_check()
        
        # حفظ النتائج
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(results, f, indent=2)
            logger.info(f"Results saved to {args.output}")
        else:
            print(json.dumps(results, indent=2))
        
        # إنهاء البرنامج بحالة الخطأ إذا كانت هناك مشاكل
        overall_status = results.get('summary', {}).get('overall_status', 'unknown')
        if overall_status in ['unhealthy', 'error']:
            sys.exit(1)

if __name__ == '__main__':
    asyncio.run(main())
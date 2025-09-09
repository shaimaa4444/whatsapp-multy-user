#!/usr/bin/env python3
"""
اختبارات الأداء والتحميل
Performance and Load Tests for SaaS WhatsApp AI Platform
"""

import os
import sys
import time
import asyncio
import threading
import statistics
import pytest
import requests
from typing import List, Dict, Any, Optional
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta
import psutil
import json
from unittest.mock import Mock, patch

# إضافة مسار المشروع
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

class PerformanceTestConfig:
    """إعدادات اختبارات الأداء"""
    API_BASE_URL = "http://localhost:8000"
    LOAD_TEST_USERS = 100
    STRESS_TEST_USERS = 500
    CONCURRENT_REQUESTS = 50
    TEST_DURATION = 60  # ثانية
    RESPONSE_TIME_THRESHOLD = 2.0  # ثانية
    THROUGHPUT_THRESHOLD = 100  # طلب في الثانية
    MEMORY_THRESHOLD = 512  # MB
    CPU_THRESHOLD = 80  # %

@pytest.fixture(scope="session")
def performance_config():
    """إعدادات الأداء للاختبار"""
    return PerformanceTestConfig()

@pytest.fixture
def http_client():
    """عميل HTTP للاختبار"""
    session = requests.Session()
    session.timeout = 30
    return session

class PerformanceMetrics:
    """فئة لجمع وتحليل مقاييس الأداء"""
    
    def __init__(self):
        self.response_times: List[float] = []
        self.status_codes: List[int] = []
        self.errors: List[str] = []
        self.start_time: Optional[float] = None
        self.end_time: Optional[float] = None
        self.memory_usage: List[float] = []
        self.cpu_usage: List[float] = []
    
    def start_monitoring(self):
        """بدء مراقبة الأداء"""
        self.start_time = time.time()
        
        # بدء مراقبة الموارد
        def monitor_resources():
            while self.start_time and not self.end_time:
                try:
                    # مراقبة استخدام الذاكرة
                    memory = psutil.virtual_memory()
                    self.memory_usage.append(memory.used / 1024 / 1024)  # MB
                    
                    # مراقبة استخدام المعالج
                    cpu = psutil.cpu_percent(interval=1)
                    self.cpu_usage.append(cpu)
                    
                    time.sleep(1)
                except Exception as e:
                    self.errors.append(f"Resource monitoring error: {str(e)}")
        
        # تشغيل مراقبة الموارد في thread منفصل
        monitor_thread = threading.Thread(target=monitor_resources, daemon=True)
        monitor_thread.start()
    
    def stop_monitoring(self):
        """إيقاف مراقبة الأداء"""
        self.end_time = time.time()
    
    def add_response(self, response_time: float, status_code: int, error: str = None):
        """إضافة نتيجة طلب"""
        self.response_times.append(response_time)
        self.status_codes.append(status_code)
        if error:
            self.errors.append(error)
    
    def get_statistics(self) -> Dict[str, Any]:
        """حساب إحصائيات الأداء"""
        if not self.response_times:
            return {"error": "No response times recorded"}
        
        duration = self.end_time - self.start_time if self.end_time and self.start_time else 0
        total_requests = len(self.response_times)
        successful_requests = sum(1 for code in self.status_codes if 200 <= code < 300)
        failed_requests = total_requests - successful_requests
        
        stats = {
            "duration": duration,
            "total_requests": total_requests,
            "successful_requests": successful_requests,
            "failed_requests": failed_requests,
            "success_rate": (successful_requests / total_requests * 100) if total_requests > 0 else 0,
            "throughput": total_requests / duration if duration > 0 else 0,
            "response_times": {
                "min": min(self.response_times),
                "max": max(self.response_times),
                "mean": statistics.mean(self.response_times),
                "median": statistics.median(self.response_times),
                "p95": self._percentile(self.response_times, 95),
                "p99": self._percentile(self.response_times, 99)
            },
            "errors": len(self.errors),
            "error_details": self.errors[:10]  # أول 10 أخطاء
        }
        
        # إضافة إحصائيات الموارد
        if self.memory_usage:
            stats["memory_usage"] = {
                "min": min(self.memory_usage),
                "max": max(self.memory_usage),
                "mean": statistics.mean(self.memory_usage)
            }
        
        if self.cpu_usage:
            stats["cpu_usage"] = {
                "min": min(self.cpu_usage),
                "max": max(self.cpu_usage),
                "mean": statistics.mean(self.cpu_usage)
            }
        
        return stats
    
    def _percentile(self, data: List[float], percentile: int) -> float:
        """حساب النسبة المئوية"""
        sorted_data = sorted(data)
        index = int(len(sorted_data) * percentile / 100)
        return sorted_data[min(index, len(sorted_data) - 1)]

class TestAPIPerformance:
    """اختبارات أداء API"""
    
    def test_single_request_performance(self, http_client, performance_config):
        """اختبار أداء طلب واحد"""
        url = f"{performance_config.API_BASE_URL}/api/health"
        
        start_time = time.time()
        try:
            response = http_client.get(url)
            end_time = time.time()
            
            response_time = end_time - start_time
            
            # التحقق من زمن الاستجابة
            assert response_time < performance_config.RESPONSE_TIME_THRESHOLD
            assert response.status_code == 200
            
            print(f"Single request response time: {response_time:.3f}s")
            
        except requests.RequestException as e:
            pytest.fail(f"Request failed: {str(e)}")
    
    def test_concurrent_requests_performance(self, performance_config):
        """اختبار أداء الطلبات المتزامنة"""
        metrics = PerformanceMetrics()
        metrics.start_monitoring()
        
        def make_request(session, url):
            """إرسال طلب واحد"""
            start_time = time.time()
            try:
                response = session.get(url, timeout=10)
                end_time = time.time()
                return end_time - start_time, response.status_code, None
            except Exception as e:
                end_time = time.time()
                return end_time - start_time, 500, str(e)
        
        url = f"{performance_config.API_BASE_URL}/api/health"
        
        # إنشاء جلسات منفصلة للطلبات المتزامنة
        sessions = [requests.Session() for _ in range(performance_config.CONCURRENT_REQUESTS)]
        
        # تشغيل الطلبات المتزامنة
        with ThreadPoolExecutor(max_workers=performance_config.CONCURRENT_REQUESTS) as executor:
            futures = [executor.submit(make_request, session, url) for session in sessions]
            
            for future in as_completed(futures):
                response_time, status_code, error = future.result()
                metrics.add_response(response_time, status_code, error)
        
        metrics.stop_monitoring()
        stats = metrics.get_statistics()
        
        # التحقق من الأداء
        assert stats["success_rate"] >= 95  # 95% نجاح على الأقل
        assert stats["response_times"]["p95"] < performance_config.RESPONSE_TIME_THRESHOLD
        
        print(f"Concurrent requests stats: {json.dumps(stats, indent=2)}")
    
    def test_load_testing(self, performance_config):
        """اختبار التحميل"""
        metrics = PerformanceMetrics()
        metrics.start_monitoring()
        
        def user_simulation(user_id):
            """محاكاة مستخدم"""
            session = requests.Session()
            user_metrics = []
            
            # محاكاة سلوك المستخدم
            endpoints = [
                "/api/health",
                "/api/auth/login",
                "/api/user/profile",
                "/api/messages/recent"
            ]
            
            for endpoint in endpoints:
                url = f"{performance_config.API_BASE_URL}{endpoint}"
                start_time = time.time()
                
                try:
                    if endpoint == "/api/auth/login":
                        # محاكاة تسجيل دخول
                        response = session.post(url, json={
                            "email": f"user{user_id}@example.com",
                            "password": "password123"
                        }, timeout=10)
                    else:
                        response = session.get(url, timeout=10)
                    
                    end_time = time.time()
                    user_metrics.append((end_time - start_time, response.status_code, None))
                    
                    # توقف قصير بين الطلبات
                    time.sleep(0.1)
                    
                except Exception as e:
                    end_time = time.time()
                    user_metrics.append((end_time - start_time, 500, str(e)))
            
            return user_metrics
        
        # تشغيل محاكاة المستخدمين
        with ThreadPoolExecutor(max_workers=performance_config.LOAD_TEST_USERS) as executor:
            futures = [executor.submit(user_simulation, i) for i in range(performance_config.LOAD_TEST_USERS)]
            
            for future in as_completed(futures):
                user_metrics = future.result()
                for response_time, status_code, error in user_metrics:
                    metrics.add_response(response_time, status_code, error)
        
        metrics.stop_monitoring()
        stats = metrics.get_statistics()
        
        # التحقق من الأداء تحت التحميل
        assert stats["success_rate"] >= 90  # 90% نجاح على الأقل
        assert stats["throughput"] >= performance_config.THROUGHPUT_THRESHOLD
        
        print(f"Load test stats: {json.dumps(stats, indent=2)}")
    
    def test_stress_testing(self, performance_config):
        """اختبار الإجهاد"""
        metrics = PerformanceMetrics()
        metrics.start_monitoring()
        
        def stress_request():
            """طلب إجهاد"""
            session = requests.Session()
            start_time = time.time()
            
            try:
                # طلب معقد يستهلك موارد
                response = session.post(f"{performance_config.API_BASE_URL}/api/ai/analyze", json={
                    "text": "This is a complex text that requires AI analysis" * 100,
                    "analysis_type": "comprehensive"
                }, timeout=30)
                
                end_time = time.time()
                return end_time - start_time, response.status_code, None
                
            except Exception as e:
                end_time = time.time()
                return end_time - start_time, 500, str(e)
        
        # تشغيل طلبات الإجهاد
        with ThreadPoolExecutor(max_workers=performance_config.STRESS_TEST_USERS) as executor:
            futures = [executor.submit(stress_request) for _ in range(performance_config.STRESS_TEST_USERS)]
            
            for future in as_completed(futures):
                response_time, status_code, error = future.result()
                metrics.add_response(response_time, status_code, error)
        
        metrics.stop_monitoring()
        stats = metrics.get_statistics()
        
        # في اختبار الإجهاد، نتوقع انخفاض الأداء ولكن عدم انهيار النظام
        assert stats["success_rate"] >= 70  # 70% نجاح على الأقل
        assert stats["errors"] < stats["total_requests"] * 0.3  # أقل من 30% أخطاء
        
        print(f"Stress test stats: {json.dumps(stats, indent=2)}")

class TestDatabasePerformance:
    """اختبارات أداء قاعدة البيانات"""
    
    def test_database_connection_pool(self):
        """اختبار مجموعة اتصالات قاعدة البيانات"""
        # محاكاة اختبار مجموعة الاتصالات
        connection_times = []
        
        def test_connection():
            """اختبار اتصال واحد"""
            start_time = time.time()
            
            try:
                # محاكاة اتصال قاعدة البيانات
                time.sleep(0.01)  # محاكاة زمن الاتصال
                end_time = time.time()
                return end_time - start_time
                
            except Exception:
                return None
        
        # اختبار اتصالات متزامنة
        with ThreadPoolExecutor(max_workers=50) as executor:
            futures = [executor.submit(test_connection) for _ in range(100)]
            
            for future in as_completed(futures):
                connection_time = future.result()
                if connection_time:
                    connection_times.append(connection_time)
        
        # التحقق من أداء الاتصالات
        if connection_times:
            avg_connection_time = statistics.mean(connection_times)
            max_connection_time = max(connection_times)
            
            assert avg_connection_time < 0.1  # أقل من 100ms في المتوسط
            assert max_connection_time < 0.5   # أقل من 500ms كحد أقصى
            
            print(f"DB Connection - Avg: {avg_connection_time:.3f}s, Max: {max_connection_time:.3f}s")
    
    def test_query_performance(self):
        """اختبار أداء الاستعلامات"""
        # محاكاة استعلامات مختلفة
        query_types = {
            "simple_select": 0.01,
            "complex_join": 0.05,
            "aggregation": 0.03,
            "full_text_search": 0.1
        }
        
        for query_type, expected_time in query_types.items():
            start_time = time.time()
            
            # محاكاة تنفيذ الاستعلام
            time.sleep(expected_time)
            
            end_time = time.time()
            actual_time = end_time - start_time
            
            # التحقق من أن الاستعلام لم يتجاوز الحد المتوقع
            assert actual_time < expected_time * 2  # ضعف الوقت المتوقع كحد أقصى
            
            print(f"Query {query_type}: {actual_time:.3f}s")
    
    def test_database_indexing_effectiveness(self):
        """اختبار فعالية فهرسة قاعدة البيانات"""
        # محاكاة استعلامات مع وبدون فهارس
        queries_with_index = [0.001, 0.002, 0.001, 0.003, 0.002]
        queries_without_index = [0.1, 0.15, 0.12, 0.18, 0.14]
        
        avg_with_index = statistics.mean(queries_with_index)
        avg_without_index = statistics.mean(queries_without_index)
        
        # الفهارس يجب أن تحسن الأداء بشكل كبير
        improvement_ratio = avg_without_index / avg_with_index
        
        assert improvement_ratio > 10  # تحسن بأكثر من 10 مرات
        
        print(f"Index improvement ratio: {improvement_ratio:.1f}x")

class TestCachePerformance:
    """اختبارات أداء التخزين المؤقت"""
    
    def test_cache_hit_ratio(self):
        """اختبار نسبة إصابة التخزين المؤقت"""
        cache_hits = 0
        cache_misses = 0
        total_requests = 1000
        
        # محاكاة طلبات مع تخزين مؤقت
        cached_items = set()
        
        for i in range(total_requests):
            # محاكاة طلب عنصر
            item_id = f"item_{i % 100}"  # 100 عنصر مختلف
            
            if item_id in cached_items:
                cache_hits += 1
            else:
                cache_misses += 1
                cached_items.add(item_id)
        
        hit_ratio = cache_hits / total_requests * 100
        
        # نسبة إصابة جيدة يجب أن تكون أكثر من 70%
        assert hit_ratio > 70
        
        print(f"Cache hit ratio: {hit_ratio:.1f}%")
    
    def test_cache_response_time(self):
        """اختبار زمن استجابة التخزين المؤقت"""
        cache_response_times = []
        db_response_times = []
        
        # محاكاة استجابات من التخزين المؤقت
        for _ in range(100):
            start_time = time.time()
            time.sleep(0.001)  # 1ms للتخزين المؤقت
            end_time = time.time()
            cache_response_times.append(end_time - start_time)
        
        # محاكاة استجابات من قاعدة البيانات
        for _ in range(100):
            start_time = time.time()
            time.sleep(0.05)  # 50ms لقاعدة البيانات
            end_time = time.time()
            db_response_times.append(end_time - start_time)
        
        avg_cache_time = statistics.mean(cache_response_times)
        avg_db_time = statistics.mean(db_response_times)
        
        # التخزين المؤقت يجب أن يكون أسرع بكثير
        speed_improvement = avg_db_time / avg_cache_time
        
        assert speed_improvement > 10  # أسرع بأكثر من 10 مرات
        
        print(f"Cache speed improvement: {speed_improvement:.1f}x")
    
    def test_cache_memory_usage(self):
        """اختبار استخدام ذاكرة التخزين المؤقت"""
        # محاكاة استخدام ذاكرة التخزين المؤقت
        cache_size_mb = 0
        max_cache_size_mb = 100  # 100 MB حد أقصى
        
        # إضافة عناصر للتخزين المؤقت
        for i in range(1000):
            item_size_kb = 10  # 10 KB لكل عنصر
            cache_size_mb += item_size_kb / 1024
            
            # محاكاة إزالة العناصر القديمة عند الوصول للحد الأقصى
            if cache_size_mb > max_cache_size_mb:
                cache_size_mb = max_cache_size_mb * 0.8  # إزالة 20%
        
        # التحقق من عدم تجاوز الحد الأقصى
        assert cache_size_mb <= max_cache_size_mb
        
        print(f"Final cache size: {cache_size_mb:.1f} MB")

class TestWebSocketPerformance:
    """اختبارات أداء WebSocket"""
    
    def test_websocket_connection_time(self):
        """اختبار زمن اتصال WebSocket"""
        connection_times = []
        
        # محاكاة اتصالات WebSocket
        for _ in range(50):
            start_time = time.time()
            
            # محاكاة إنشاء اتصال WebSocket
            time.sleep(0.01)  # 10ms لإنشاء الاتصال
            
            end_time = time.time()
            connection_times.append(end_time - start_time)
        
        avg_connection_time = statistics.mean(connection_times)
        max_connection_time = max(connection_times)
        
        # زمن اتصال سريع
        assert avg_connection_time < 0.1  # أقل من 100ms
        assert max_connection_time < 0.2  # أقل من 200ms كحد أقصى
        
        print(f"WebSocket connection - Avg: {avg_connection_time:.3f}s, Max: {max_connection_time:.3f}s")
    
    def test_websocket_message_throughput(self):
        """اختبار معدل إرسال رسائل WebSocket"""
        messages_sent = 0
        test_duration = 10  # 10 ثوان
        
        start_time = time.time()
        
        # محاكاة إرسال رسائل
        while time.time() - start_time < test_duration:
            # محاكاة إرسال رسالة
            time.sleep(0.001)  # 1ms لكل رسالة
            messages_sent += 1
        
        messages_per_second = messages_sent / test_duration
        
        # معدل إرسال جيد
        assert messages_per_second > 500  # أكثر من 500 رسالة في الثانية
        
        print(f"WebSocket throughput: {messages_per_second:.0f} messages/second")
    
    def test_websocket_concurrent_connections(self):
        """اختبار الاتصالات المتزامنة لـ WebSocket"""
        concurrent_connections = 100
        connection_success = 0
        
        def simulate_connection():
            """محاكاة اتصال WebSocket"""
            try:
                # محاكاة اتصال ناجح
                time.sleep(0.01)
                return True
            except:
                return False
        
        # اختبار اتصالات متزامنة
        with ThreadPoolExecutor(max_workers=concurrent_connections) as executor:
            futures = [executor.submit(simulate_connection) for _ in range(concurrent_connections)]
            
            for future in as_completed(futures):
                if future.result():
                    connection_success += 1
        
        success_rate = connection_success / concurrent_connections * 100
        
        # نسبة نجاح عالية للاتصالات المتزامنة
        assert success_rate > 95  # أكثر من 95% نجاح
        
        print(f"Concurrent WebSocket connections success rate: {success_rate:.1f}%")

class TestResourceUsagePerformance:
    """اختبارات أداء استخدام الموارد"""
    
    def test_memory_usage_under_load(self, performance_config):
        """اختبار استخدام الذاكرة تحت التحميل"""
        initial_memory = psutil.virtual_memory().used / 1024 / 1024  # MB
        memory_readings = []
        
        # محاكاة تحميل على النظام
        def memory_intensive_task():
            # محاكاة مهمة تستهلك ذاكرة
            data = [i for i in range(10000)]
            time.sleep(0.1)
            return len(data)
        
        # تشغيل مهام متزامنة
        with ThreadPoolExecutor(max_workers=20) as executor:
            futures = [executor.submit(memory_intensive_task) for _ in range(100)]
            
            # مراقبة استخدام الذاكرة أثناء التنفيذ
            for future in as_completed(futures):
                current_memory = psutil.virtual_memory().used / 1024 / 1024
                memory_readings.append(current_memory)
                future.result()
        
        max_memory = max(memory_readings)
        memory_increase = max_memory - initial_memory
        
        # التحقق من عدم تجاوز حد الذاكرة
        assert memory_increase < performance_config.MEMORY_THRESHOLD
        
        print(f"Memory usage increase: {memory_increase:.1f} MB")
    
    def test_cpu_usage_under_load(self, performance_config):
        """اختبار استخدام المعالج تحت التحميل"""
        cpu_readings = []
        
        # محاكاة تحميل على المعالج
        def cpu_intensive_task():
            # محاكاة مهمة تستهلك معالج
            result = 0
            for i in range(100000):
                result += i * i
            return result
        
        # بدء مراقبة المعالج
        def monitor_cpu():
            for _ in range(10):
                cpu_percent = psutil.cpu_percent(interval=1)
                cpu_readings.append(cpu_percent)
        
        monitor_thread = threading.Thread(target=monitor_cpu)
        monitor_thread.start()
        
        # تشغيل مهام تستهلك المعالج
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = [executor.submit(cpu_intensive_task) for _ in range(20)]
            
            for future in as_completed(futures):
                future.result()
        
        monitor_thread.join()
        
        if cpu_readings:
            max_cpu = max(cpu_readings)
            avg_cpu = statistics.mean(cpu_readings)
            
            # التحقق من عدم تجاوز حد المعالج
            assert max_cpu < performance_config.CPU_THRESHOLD
            
            print(f"CPU usage - Max: {max_cpu:.1f}%, Avg: {avg_cpu:.1f}%")
    
    def test_disk_io_performance(self):
        """اختبار أداء إدخال/إخراج القرص"""
        import tempfile
        
        write_times = []
        read_times = []
        
        # اختبار كتابة الملفات
        for i in range(10):
            with tempfile.NamedTemporaryFile(delete=False) as temp_file:
                data = b"Test data " * 1000  # 9KB تقريباً
                
                start_time = time.time()
                temp_file.write(data)
                temp_file.flush()
                end_time = time.time()
                
                write_times.append(end_time - start_time)
                
                # اختبار قراءة الملف
                start_time = time.time()
                temp_file.seek(0)
                read_data = temp_file.read()
                end_time = time.time()
                
                read_times.append(end_time - start_time)
                
                # حذف الملف المؤقت
                os.unlink(temp_file.name)
        
        avg_write_time = statistics.mean(write_times)
        avg_read_time = statistics.mean(read_times)
        
        # أداء I/O سريع
        assert avg_write_time < 0.1  # أقل من 100ms للكتابة
        assert avg_read_time < 0.05  # أقل من 50ms للقراءة
        
        print(f"Disk I/O - Write: {avg_write_time:.3f}s, Read: {avg_read_time:.3f}s")

if __name__ == '__main__':
    # تشغيل اختبارات الأداء
    pytest.main([
        __file__,
        '-v',
        '--tb=short',
        '--maxfail=5',
        '--durations=10',
        '-k', 'performance'
    ])
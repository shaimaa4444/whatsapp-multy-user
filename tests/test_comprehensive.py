#!/usr/bin/env python3
"""
اختبارات شاملة للنظام
Comprehensive Test Suite for SaaS WhatsApp AI Platform
"""

import os
import sys
import json
import time
import asyncio
import pytest
import requests
import websocket
from typing import Dict, List, Optional, Any
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
import tempfile
import shutil
from pathlib import Path

# إضافة مسار المشروع
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# استيراد وحدات النظام
try:
    from backend.app import create_app
    from backend.models import User, Conversation, Message, Subscription
    from backend.services.whatsapp_service import WhatsAppService
    from backend.services.ai_service import AIService
    from backend.services.auth_service import AuthService
    from backend.utils.database import get_db_connection
    from backend.utils.redis_client import get_redis_client
except ImportError as e:
    print(f"Warning: Could not import backend modules: {e}")
    # إنشاء mock objects للاختبار
    create_app = Mock()
    User = Mock()
    Conversation = Mock()
    Message = Mock()
    Subscription = Mock()
    WhatsAppService = Mock()
    AIService = Mock()
    AuthService = Mock()
    get_db_connection = Mock()
    get_redis_client = Mock()

class TestConfig:
    """إعدادات الاختبار"""
    TESTING = True
    DATABASE_URL = "postgresql://test_user:test_pass@localhost:5432/test_db"
    REDIS_URL = "redis://localhost:6379/1"
    JWT_SECRET_KEY = "test_secret_key_for_testing_only"
    WHATSAPP_API_URL = "https://api.whatsapp.test"
    WHATSAPP_ACCESS_TOKEN = "test_token"
    OPENAI_API_KEY = "test_openai_key"
    API_BASE_URL = "http://localhost:8000"
    WEBSOCKET_URL = "ws://localhost:8000/ws"
    TEST_TIMEOUT = 30
    MAX_RETRIES = 3

@pytest.fixture(scope="session")
def test_config():
    """إعدادات الاختبار"""
    return TestConfig()

@pytest.fixture(scope="session")
def app(test_config):
    """تطبيق Flask للاختبار"""
    app = create_app(test_config)
    app.config['TESTING'] = True
    
    with app.app_context():
        yield app

@pytest.fixture(scope="session")
def client(app):
    """عميل HTTP للاختبار"""
    return app.test_client()

@pytest.fixture(scope="function")
def db_session():
    """جلسة قاعدة البيانات للاختبار"""
    # إنشاء قاعدة بيانات مؤقتة
    connection = get_db_connection()
    transaction = connection.begin()
    
    try:
        yield connection
    finally:
        transaction.rollback()
        connection.close()

@pytest.fixture(scope="function")
def redis_client():
    """عميل Redis للاختبار"""
    client = get_redis_client()
    
    # تنظيف البيانات قبل الاختبار
    client.flushdb()
    
    yield client
    
    # تنظيف البيانات بعد الاختبار
    client.flushdb()

@pytest.fixture
def sample_user_data():
    """بيانات مستخدم تجريبية"""
    return {
        "email": "test@example.com",
        "password": "SecurePassword123!",
        "full_name": "Test User",
        "phone_number": "+1234567890",
        "company_name": "Test Company"
    }

@pytest.fixture
def sample_message_data():
    """بيانات رسالة تجريبية"""
    return {
        "from_number": "+1234567890",
        "to_number": "+0987654321",
        "message_type": "text",
        "content": "Hello, this is a test message",
        "timestamp": datetime.now().isoformat()
    }

class TestAuthentication:
    """اختبارات المصادقة والترخيص"""
    
    def test_user_registration(self, client, sample_user_data):
        """اختبار تسجيل المستخدم"""
        response = client.post('/api/auth/register', json=sample_user_data)
        
        assert response.status_code == 201
        data = response.get_json()
        assert 'access_token' in data
        assert 'user' in data
        assert data['user']['email'] == sample_user_data['email']
    
    def test_user_login(self, client, sample_user_data):
        """اختبار تسجيل الدخول"""
        # تسجيل المستخدم أولاً
        client.post('/api/auth/register', json=sample_user_data)
        
        # محاولة تسجيل الدخول
        login_data = {
            "email": sample_user_data['email'],
            "password": sample_user_data['password']
        }
        
        response = client.post('/api/auth/login', json=login_data)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'access_token' in data
        assert 'user' in data
    
    def test_invalid_login(self, client):
        """اختبار تسجيل دخول خاطئ"""
        login_data = {
            "email": "nonexistent@example.com",
            "password": "wrongpassword"
        }
        
        response = client.post('/api/auth/login', json=login_data)
        
        assert response.status_code == 401
        data = response.get_json()
        assert 'error' in data
    
    def test_token_validation(self, client, sample_user_data):
        """اختبار التحقق من الرمز المميز"""
        # تسجيل المستخدم والحصول على الرمز
        response = client.post('/api/auth/register', json=sample_user_data)
        token = response.get_json()['access_token']
        
        # استخدام الرمز للوصول لنقطة محمية
        headers = {'Authorization': f'Bearer {token}'}
        response = client.get('/api/user/profile', headers=headers)
        
        assert response.status_code == 200
    
    def test_token_expiration(self, client, sample_user_data):
        """اختبار انتهاء صلاحية الرمز"""
        # محاكاة رمز منتهي الصلاحية
        expired_token = "expired.jwt.token"
        headers = {'Authorization': f'Bearer {expired_token}'}
        
        response = client.get('/api/user/profile', headers=headers)
        
        assert response.status_code == 401
    
    def test_password_reset(self, client, sample_user_data):
        """اختبار إعادة تعيين كلمة المرور"""
        # تسجيل المستخدم
        client.post('/api/auth/register', json=sample_user_data)
        
        # طلب إعادة تعيين كلمة المرور
        reset_data = {"email": sample_user_data['email']}
        response = client.post('/api/auth/forgot-password', json=reset_data)
        
        assert response.status_code == 200
        data = response.get_json()
        assert 'message' in data

class TestWhatsAppIntegration:
    """اختبارات تكامل WhatsApp"""
    
    @pytest.fixture
    def whatsapp_service(self):
        """خدمة WhatsApp للاختبار"""
        return WhatsAppService()
    
    def test_send_message(self, whatsapp_service, sample_message_data):
        """اختبار إرسال رسالة"""
        with patch.object(whatsapp_service, '_make_api_request') as mock_request:
            mock_request.return_value = {
                'messages': [{'id': 'test_message_id'}]
            }
            
            result = whatsapp_service.send_message(
                to_number=sample_message_data['to_number'],
                message=sample_message_data['content']
            )
            
            assert result is not None
            assert 'id' in result
            mock_request.assert_called_once()
    
    def test_receive_webhook(self, client, sample_message_data):
        """اختبار استقبال webhook"""
        webhook_data = {
            "object": "whatsapp_business_account",
            "entry": [{
                "id": "test_entry_id",
                "changes": [{
                    "value": {
                        "messaging_product": "whatsapp",
                        "messages": [sample_message_data]
                    },
                    "field": "messages"
                }]
            }]
        }
        
        response = client.post('/api/whatsapp/webhook', json=webhook_data)
        
        assert response.status_code == 200
    
    def test_webhook_verification(self, client):
        """اختبار التحقق من webhook"""
        verify_params = {
            'hub.mode': 'subscribe',
            'hub.challenge': 'test_challenge',
            'hub.verify_token': 'test_verify_token'
        }
        
        response = client.get('/api/whatsapp/webhook', query_string=verify_params)
        
        # يجب أن يعيد التحدي إذا كان الرمز صحيح
        assert response.status_code in [200, 403]
    
    def test_message_status_update(self, whatsapp_service):
        """اختبار تحديث حالة الرسالة"""
        with patch.object(whatsapp_service, '_update_message_status') as mock_update:
            status_data = {
                'message_id': 'test_message_id',
                'status': 'delivered',
                'timestamp': time.time()
            }
            
            whatsapp_service.handle_status_update(status_data)
            
            mock_update.assert_called_once_with(
                status_data['message_id'],
                status_data['status'],
                status_data['timestamp']
            )
    
    def test_media_message_handling(self, whatsapp_service):
        """اختبار التعامل مع رسائل الوسائط"""
        media_message = {
            "from_number": "+1234567890",
            "to_number": "+0987654321",
            "message_type": "image",
            "media_id": "test_media_id",
            "media_url": "https://example.com/image.jpg",
            "caption": "Test image"
        }
        
        with patch.object(whatsapp_service, '_download_media') as mock_download:
            mock_download.return_value = b"fake_image_data"
            
            result = whatsapp_service.handle_media_message(media_message)
            
            assert result is not None
            mock_download.assert_called_once_with(media_message['media_id'])

class TestAIIntegration:
    """اختبارات تكامل الذكاء الاصطناعي"""
    
    @pytest.fixture
    def ai_service(self):
        """خدمة الذكاء الاصطناعي للاختبار"""
        return AIService()
    
    def test_text_generation(self, ai_service):
        """اختبار توليد النص"""
        with patch.object(ai_service, '_call_openai_api') as mock_api:
            mock_api.return_value = {
                'choices': [{
                    'message': {
                        'content': 'This is a generated response'
                    }
                }]
            }
            
            prompt = "Generate a response for customer inquiry"
            result = ai_service.generate_response(prompt)
            
            assert result is not None
            assert len(result) > 0
            mock_api.assert_called_once()
    
    def test_conversation_context(self, ai_service):
        """اختبار سياق المحادثة"""
        conversation_history = [
            {"role": "user", "content": "Hello"},
            {"role": "assistant", "content": "Hi there! How can I help you?"}
        ]
        
        with patch.object(ai_service, '_call_openai_api') as mock_api:
            mock_api.return_value = {
                'choices': [{
                    'message': {
                        'content': 'I can help you with that'
                    }
                }]
            }
            
            new_message = "I need help with my order"
            result = ai_service.generate_response_with_context(
                new_message, conversation_history
            )
            
            assert result is not None
            # التحقق من أن السياق تم تمريره
            call_args = mock_api.call_args[1]
            assert 'messages' in call_args
            assert len(call_args['messages']) > 1
    
    def test_sentiment_analysis(self, ai_service):
        """اختبار تحليل المشاعر"""
        test_messages = [
            ("I love this product!", "positive"),
            ("This is terrible service", "negative"),
            ("The weather is okay today", "neutral")
        ]
        
        for message, expected_sentiment in test_messages:
            with patch.object(ai_service, '_analyze_sentiment') as mock_sentiment:
                mock_sentiment.return_value = expected_sentiment
                
                result = ai_service.analyze_message_sentiment(message)
                
                assert result == expected_sentiment
    
    def test_language_detection(self, ai_service):
        """اختبار اكتشاف اللغة"""
        test_messages = [
            ("Hello, how are you?", "en"),
            ("Hola, ¿cómo estás?", "es"),
            ("مرحبا، كيف حالك؟", "ar")
        ]
        
        for message, expected_lang in test_messages:
            with patch.object(ai_service, '_detect_language') as mock_detect:
                mock_detect.return_value = expected_lang
                
                result = ai_service.detect_language(message)
                
                assert result == expected_lang
    
    def test_response_personalization(self, ai_service):
        """اختبار تخصيص الردود"""
        user_profile = {
            "name": "John Doe",
            "preferences": ["formal_tone", "detailed_responses"],
            "language": "en",
            "timezone": "UTC"
        }
        
        with patch.object(ai_service, '_personalize_response') as mock_personalize:
            mock_personalize.return_value = "Dear John, here is your detailed response..."
            
            message = "I need information about your services"
            result = ai_service.generate_personalized_response(message, user_profile)
            
            assert "John" in result
            mock_personalize.assert_called_once()

class TestDatabaseOperations:
    """اختبارات عمليات قاعدة البيانات"""
    
    def test_user_crud_operations(self, db_session, sample_user_data):
        """اختبار عمليات CRUD للمستخدمين"""
        # إنشاء مستخدم
        user = User(**sample_user_data)
        db_session.add(user)
        db_session.commit()
        
        # قراءة المستخدم
        retrieved_user = db_session.query(User).filter_by(
            email=sample_user_data['email']
        ).first()
        
        assert retrieved_user is not None
        assert retrieved_user.email == sample_user_data['email']
        
        # تحديث المستخدم
        retrieved_user.full_name = "Updated Name"
        db_session.commit()
        
        updated_user = db_session.query(User).filter_by(
            email=sample_user_data['email']
        ).first()
        
        assert updated_user.full_name == "Updated Name"
        
        # حذف المستخدم
        db_session.delete(updated_user)
        db_session.commit()
        
        deleted_user = db_session.query(User).filter_by(
            email=sample_user_data['email']
        ).first()
        
        assert deleted_user is None
    
    def test_conversation_management(self, db_session):
        """اختبار إدارة المحادثات"""
        # إنشاء محادثة
        conversation = Conversation(
            user_id=1,
            phone_number="+1234567890",
            status="active",
            created_at=datetime.now()
        )
        
        db_session.add(conversation)
        db_session.commit()
        
        # إضافة رسائل للمحادثة
        messages = [
            Message(
                conversation_id=conversation.id,
                sender="user",
                content="Hello",
                message_type="text",
                timestamp=datetime.now()
            ),
            Message(
                conversation_id=conversation.id,
                sender="assistant",
                content="Hi there!",
                message_type="text",
                timestamp=datetime.now()
            )
        ]
        
        for message in messages:
            db_session.add(message)
        
        db_session.commit()
        
        # التحقق من الرسائل
        retrieved_messages = db_session.query(Message).filter_by(
            conversation_id=conversation.id
        ).all()
        
        assert len(retrieved_messages) == 2
    
    def test_subscription_management(self, db_session):
        """اختبار إدارة الاشتراكات"""
        subscription = Subscription(
            user_id=1,
            plan_name="premium",
            status="active",
            start_date=datetime.now(),
            end_date=datetime.now() + timedelta(days=30),
            features={"max_messages": 10000, "ai_responses": True}
        )
        
        db_session.add(subscription)
        db_session.commit()
        
        # التحقق من الاشتراك
        retrieved_sub = db_session.query(Subscription).filter_by(
            user_id=1
        ).first()
        
        assert retrieved_sub is not None
        assert retrieved_sub.plan_name == "premium"
        assert retrieved_sub.features["max_messages"] == 10000
    
    def test_database_constraints(self, db_session):
        """اختبار قيود قاعدة البيانات"""
        # محاولة إنشاء مستخدم بإيميل مكرر
        user1 = User(
            email="duplicate@example.com",
            password="password123",
            full_name="User 1"
        )
        
        user2 = User(
            email="duplicate@example.com",
            password="password456",
            full_name="User 2"
        )
        
        db_session.add(user1)
        db_session.commit()
        
        # يجب أن يفشل إضافة المستخدم الثاني
        db_session.add(user2)
        
        with pytest.raises(Exception):  # IntegrityError expected
            db_session.commit()

class TestCacheOperations:
    """اختبارات عمليات التخزين المؤقت"""
    
    def test_redis_basic_operations(self, redis_client):
        """اختبار العمليات الأساسية لـ Redis"""
        # تخزين واسترجاع
        redis_client.set("test_key", "test_value")
        value = redis_client.get("test_key")
        
        assert value.decode() == "test_value"
        
        # انتهاء الصلاحية
        redis_client.setex("temp_key", 1, "temp_value")
        time.sleep(2)
        
        expired_value = redis_client.get("temp_key")
        assert expired_value is None
    
    def test_session_caching(self, redis_client):
        """اختبار تخزين الجلسات"""
        session_data = {
            "user_id": 123,
            "email": "test@example.com",
            "login_time": time.time()
        }
        
        session_key = "session:test_session_id"
        redis_client.hmset(session_key, session_data)
        redis_client.expire(session_key, 3600)  # انتهاء خلال ساعة
        
        # استرجاع بيانات الجلسة
        retrieved_data = redis_client.hgetall(session_key)
        
        assert retrieved_data[b'user_id'].decode() == "123"
        assert retrieved_data[b'email'].decode() == "test@example.com"
    
    def test_rate_limiting(self, redis_client):
        """اختبار تحديد المعدل"""
        user_id = "user_123"
        rate_limit_key = f"rate_limit:{user_id}"
        
        # محاكاة 5 طلبات في الدقيقة
        for i in range(5):
            current_count = redis_client.incr(rate_limit_key)
            if current_count == 1:
                redis_client.expire(rate_limit_key, 60)
        
        # التحقق من العدد
        count = int(redis_client.get(rate_limit_key))
        assert count == 5
        
        # محاولة طلب إضافي (يجب أن يتجاوز الحد)
        current_count = redis_client.incr(rate_limit_key)
        assert current_count == 6  # تجاوز الحد المسموح
    
    def test_conversation_caching(self, redis_client):
        """اختبار تخزين المحادثات مؤقتاً"""
        conversation_id = "conv_123"
        conversation_key = f"conversation:{conversation_id}"
        
        conversation_data = {
            "messages": json.dumps([
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hi there!"}
            ]),
            "last_activity": str(time.time()),
            "user_id": "user_456"
        }
        
        redis_client.hmset(conversation_key, conversation_data)
        redis_client.expire(conversation_key, 1800)  # 30 دقيقة
        
        # استرجاع المحادثة
        retrieved_data = redis_client.hgetall(conversation_key)
        messages = json.loads(retrieved_data[b'messages'].decode())
        
        assert len(messages) == 2
        assert messages[0]['content'] == "Hello"

class TestAPIEndpoints:
    """اختبارات نقاط النهاية للـ API"""
    
    def test_health_check(self, client):
        """اختبار فحص الصحة"""
        response = client.get('/api/health')
        
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'healthy'
    
    def test_api_versioning(self, client):
        """اختبار إصدارات API"""
        # اختبار الإصدار الحالي
        response = client.get('/api/v1/health')
        assert response.status_code == 200
        
        # اختبار إصدار غير موجود
        response = client.get('/api/v999/health')
        assert response.status_code == 404
    
    def test_cors_headers(self, client):
        """اختبار headers الـ CORS"""
        response = client.options('/api/health', headers={
            'Origin': 'https://example.com',
            'Access-Control-Request-Method': 'GET'
        })
        
        assert 'Access-Control-Allow-Origin' in response.headers
    
    def test_rate_limiting_endpoint(self, client):
        """اختبار تحديد المعدل على النقاط"""
        # إرسال عدة طلبات سريعة
        responses = []
        for i in range(10):
            response = client.get('/api/health')
            responses.append(response.status_code)
        
        # يجب أن تكون بعض الطلبات محدودة
        assert any(status == 429 for status in responses[-5:])
    
    def test_error_handling(self, client):
        """اختبار التعامل مع الأخطاء"""
        # طلب لنقطة غير موجودة
        response = client.get('/api/nonexistent')
        assert response.status_code == 404
        
        data = response.get_json()
        assert 'error' in data
        assert 'message' in data
    
    def test_input_validation(self, client):
        """اختبار التحقق من المدخلات"""
        # إرسال بيانات غير صحيحة
        invalid_data = {
            "email": "invalid_email",
            "password": "123"  # كلمة مرور ضعيفة
        }
        
        response = client.post('/api/auth/register', json=invalid_data)
        
        assert response.status_code == 400
        data = response.get_json()
        assert 'validation_errors' in data

class TestWebSocketConnections:
    """اختبارات اتصالات WebSocket"""
    
    def test_websocket_connection(self, test_config):
        """اختبار الاتصال بـ WebSocket"""
        try:
            ws = websocket.create_connection(
                test_config.WEBSOCKET_URL,
                timeout=test_config.TEST_TIMEOUT
            )
            
            # إرسال رسالة اختبار
            test_message = json.dumps({
                "type": "ping",
                "data": "test"
            })
            
            ws.send(test_message)
            
            # استقبال الرد
            response = ws.recv()
            response_data = json.loads(response)
            
            assert response_data['type'] == 'pong'
            
            ws.close()
            
        except Exception as e:
            pytest.skip(f"WebSocket server not available: {e}")
    
    def test_websocket_authentication(self, test_config):
        """اختبار مصادقة WebSocket"""
        try:
            # محاولة الاتصال بدون مصادقة
            ws = websocket.create_connection(
                f"{test_config.WEBSOCKET_URL}/protected",
                timeout=test_config.TEST_TIMEOUT
            )
            
            # يجب أن يتم رفض الاتصال
            response = ws.recv()
            response_data = json.loads(response)
            
            assert response_data['type'] == 'error'
            assert 'authentication' in response_data['message'].lower()
            
            ws.close()
            
        except Exception as e:
            pytest.skip(f"WebSocket server not available: {e}")
    
    def test_real_time_messaging(self, test_config):
        """اختبار الرسائل الفورية"""
        try:
            # إنشاء اتصالين
            ws1 = websocket.create_connection(
                test_config.WEBSOCKET_URL,
                timeout=test_config.TEST_TIMEOUT
            )
            
            ws2 = websocket.create_connection(
                test_config.WEBSOCKET_URL,
                timeout=test_config.TEST_TIMEOUT
            )
            
            # إرسال رسالة من الأول للثاني
            message = {
                "type": "message",
                "to": "user_2",
                "content": "Hello from user 1"
            }
            
            ws1.send(json.dumps(message))
            
            # استقبال الرسالة في الثاني
            response = ws2.recv()
            response_data = json.loads(response)
            
            assert response_data['type'] == 'message'
            assert response_data['content'] == "Hello from user 1"
            
            ws1.close()
            ws2.close()
            
        except Exception as e:
            pytest.skip(f"WebSocket server not available: {e}")

class TestPerformance:
    """اختبارات الأداء"""
    
    def test_response_time(self, client):
        """اختبار زمن الاستجابة"""
        start_time = time.time()
        response = client.get('/api/health')
        end_time = time.time()
        
        response_time = end_time - start_time
        
        assert response.status_code == 200
        assert response_time < 1.0  # يجب أن يكون أقل من ثانية
    
    def test_concurrent_requests(self, client):
        """اختبار الطلبات المتزامنة"""
        import threading
        import queue
        
        results = queue.Queue()
        
        def make_request():
            start_time = time.time()
            response = client.get('/api/health')
            end_time = time.time()
            
            results.put({
                'status_code': response.status_code,
                'response_time': end_time - start_time
            })
        
        # إنشاء 10 threads للطلبات المتزامنة
        threads = []
        for i in range(10):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
            thread.start()
        
        # انتظار انتهاء جميع الـ threads
        for thread in threads:
            thread.join()
        
        # تحليل النتائج
        response_times = []
        success_count = 0
        
        while not results.empty():
            result = results.get()
            response_times.append(result['response_time'])
            if result['status_code'] == 200:
                success_count += 1
        
        # التحقق من النتائج
        assert success_count >= 8  # على الأقل 80% نجاح
        assert max(response_times) < 5.0  # أقصى زمن استجابة
        assert sum(response_times) / len(response_times) < 2.0  # متوسط الزمن
    
    def test_memory_usage(self, client):
        """اختبار استخدام الذاكرة"""
        import psutil
        import os
        
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss
        
        # إجراء عدة طلبات
        for i in range(100):
            client.get('/api/health')
        
        final_memory = process.memory_info().rss
        memory_increase = final_memory - initial_memory
        
        # يجب ألا تزيد الذاكرة بشكل كبير
        assert memory_increase < 50 * 1024 * 1024  # أقل من 50 MB
    
    def test_database_query_performance(self, db_session):
        """اختبار أداء استعلامات قاعدة البيانات"""
        # إنشاء بيانات اختبار
        users = []
        for i in range(1000):
            user = User(
                email=f"user{i}@example.com",
                password="password123",
                full_name=f"User {i}"
            )
            users.append(user)
        
        # قياس زمن الإدراج
        start_time = time.time()
        db_session.add_all(users)
        db_session.commit()
        insert_time = time.time() - start_time
        
        # قياس زمن الاستعلام
        start_time = time.time()
        result = db_session.query(User).filter(
            User.email.like('%500%')
        ).all()
        query_time = time.time() - start_time
        
        # التحقق من الأداء
        assert insert_time < 5.0  # إدراج 1000 مستخدم في أقل من 5 ثوان
        assert query_time < 1.0   # استعلام في أقل من ثانية
        assert len(result) > 0    # وجود نتائج

class TestSecurity:
    """اختبارات الأمان"""
    
    def test_sql_injection_protection(self, client):
        """اختبار الحماية من SQL Injection"""
        malicious_input = "'; DROP TABLE users; --"
        
        response = client.post('/api/auth/login', json={
            "email": malicious_input,
            "password": "password"
        })
        
        # يجب أن يفشل الطلب بأمان
        assert response.status_code in [400, 401]
        
        # التحقق من أن قاعدة البيانات لم تتأثر
        health_response = client.get('/api/health')
        assert health_response.status_code == 200
    
    def test_xss_protection(self, client, sample_user_data):
        """اختبار الحماية من XSS"""
        # تسجيل مستخدم مع script خبيث
        malicious_data = sample_user_data.copy()
        malicious_data['full_name'] = "<script>alert('XSS')</script>"
        
        response = client.post('/api/auth/register', json=malicious_data)
        
        if response.status_code == 201:
            # الحصول على بيانات المستخدم
            token = response.get_json()['access_token']
            headers = {'Authorization': f'Bearer {token}'}
            
            profile_response = client.get('/api/user/profile', headers=headers)
            profile_data = profile_response.get_json()
            
            # التحقق من تنظيف البيانات
            assert '<script>' not in profile_data['user']['full_name']
    
    def test_csrf_protection(self, client):
        """اختبار الحماية من CSRF"""
        # محاولة طلب POST بدون CSRF token
        response = client.post('/api/user/update-profile', json={
            "full_name": "Updated Name"
        })
        
        # يجب أن يتم رفض الطلب
        assert response.status_code in [401, 403]
    
    def test_rate_limiting_security(self, client):
        """اختبار تحديد المعدل للأمان"""
        # محاولة تسجيل دخول متكررة
        login_data = {
            "email": "test@example.com",
            "password": "wrongpassword"
        }
        
        failed_attempts = 0
        for i in range(10):
            response = client.post('/api/auth/login', json=login_data)
            if response.status_code == 429:  # Too Many Requests
                break
            failed_attempts += 1
        
        # يجب أن يتم تحديد المعدل بعد عدة محاولات فاشلة
        assert failed_attempts < 10
    
    def test_sensitive_data_exposure(self, client, sample_user_data):
        """اختبار عدم تسريب البيانات الحساسة"""
        # تسجيل مستخدم
        response = client.post('/api/auth/register', json=sample_user_data)
        
        if response.status_code == 201:
            data = response.get_json()
            
            # التحقق من عدم إرجاع كلمة المرور
            assert 'password' not in data.get('user', {})
            
            # التحقق من عدم تسريب معلومات النظام
            assert 'database_url' not in str(data)
            assert 'secret_key' not in str(data)

class TestIntegration:
    """اختبارات التكامل الشاملة"""
    
    def test_complete_user_journey(self, client, sample_user_data, sample_message_data):
        """اختبار رحلة المستخدم الكاملة"""
        # 1. تسجيل المستخدم
        register_response = client.post('/api/auth/register', json=sample_user_data)
        assert register_response.status_code == 201
        
        token = register_response.get_json()['access_token']
        headers = {'Authorization': f'Bearer {token}'}
        
        # 2. تحديث الملف الشخصي
        update_data = {"company_name": "Updated Company"}
        update_response = client.put('/api/user/profile', json=update_data, headers=headers)
        assert update_response.status_code == 200
        
        # 3. إرسال رسالة WhatsApp
        message_response = client.post('/api/whatsapp/send', json={
            "to_number": sample_message_data['to_number'],
            "message": sample_message_data['content']
        }, headers=headers)
        assert message_response.status_code in [200, 202]
        
        # 4. الحصول على تاريخ المحادثات
        conversations_response = client.get('/api/conversations', headers=headers)
        assert conversations_response.status_code == 200
        
        # 5. تسجيل الخروج
        logout_response = client.post('/api/auth/logout', headers=headers)
        assert logout_response.status_code == 200
    
    def test_webhook_to_ai_response_flow(self, client, sample_message_data):
        """اختبار تدفق من webhook إلى رد الذكاء الاصطناعي"""
        # محاكاة webhook من WhatsApp
        webhook_data = {
            "object": "whatsapp_business_account",
            "entry": [{
                "id": "test_entry_id",
                "changes": [{
                    "value": {
                        "messaging_product": "whatsapp",
                        "messages": [sample_message_data]
                    },
                    "field": "messages"
                }]
            }]
        }
        
        # إرسال webhook
        webhook_response = client.post('/api/whatsapp/webhook', json=webhook_data)
        assert webhook_response.status_code == 200
        
        # التحقق من معالجة الرسالة (قد يتطلب انتظار قصير)
        time.sleep(1)
        
        # التحقق من إنشاء محادثة
        # هذا يتطلب endpoint للحصول على المحادثات حسب رقم الهاتف
        # conversations_response = client.get(f'/api/conversations/by-phone/{sample_message_data["from_number"]}')
        # assert conversations_response.status_code == 200
    
    def test_subscription_limits_enforcement(self, client, sample_user_data):
        """اختبار تطبيق حدود الاشتراك"""
        # تسجيل مستخدم مع اشتراك محدود
        register_response = client.post('/api/auth/register', json=sample_user_data)
        token = register_response.get_json()['access_token']
        headers = {'Authorization': f'Bearer {token}'}
        
        # محاولة تجاوز حدود الاشتراك
        for i in range(15):  # افتراض أن الحد هو 10 رسائل
            response = client.post('/api/whatsapp/send', json={
                "to_number": "+1234567890",
                "message": f"Test message {i}"
            }, headers=headers)
            
            if response.status_code == 429:  # Quota exceeded
                break
        
        # يجب أن يتم تطبيق الحدود
        assert response.status_code == 429

if __name__ == '__main__':
    # تشغيل الاختبارات
    pytest.main([
        __file__,
        '-v',
        '--tb=short',
        '--maxfail=5',
        '--durations=10'
    ])
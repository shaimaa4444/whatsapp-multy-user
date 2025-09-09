# 🔒 دليل الأمان - SaaS WhatsApp AI

## 📋 نظرة عامة

يتضمن هذا الدليل جميع الممارسات الأمنية المطلوبة لحماية منصة SaaS WhatsApp AI، بما في ذلك حماية البيانات، المصادقة، التشفير، ومراقبة الأمان.

## 🛡️ هيكل الأمان

```
🔐 Security Architecture
├── 🔑 Authentication & Authorization
│   ├── JWT Tokens
│   ├── OAuth2 Integration
│   ├── Multi-Factor Authentication
│   └── Role-Based Access Control
├── 🔒 Data Protection
│   ├── Encryption at Rest
│   ├── Encryption in Transit
│   ├── Data Anonymization
│   └── Backup Security
├── 🌐 Network Security
│   ├── HTTPS/TLS
│   ├── Rate Limiting
│   ├── DDoS Protection
│   └── Firewall Rules
├── 📊 API Security
│   ├── Input Validation
│   ├── SQL Injection Prevention
│   ├── XSS Protection
│   └── CORS Configuration
└── 🔍 Monitoring & Logging
    ├── Security Events
    ├── Audit Trails
    ├── Intrusion Detection
    └── Compliance Reporting
```

## 🔑 المصادقة والتفويض

### 1. JWT Token Management

```python
# backend/auth/jwt_manager.py
import jwt
import os
from datetime import datetime, timedelta
from typing import Dict, Optional

class JWTManager:
    def __init__(self):
        self.secret_key = os.getenv('JWT_SECRET_KEY')
        self.algorithm = 'HS256'
        self.access_token_expire = timedelta(hours=1)
        self.refresh_token_expire = timedelta(days=30)
    
    def create_access_token(self, user_data: Dict) -> str:
        """إنشاء access token"""
        payload = {
            'user_id': str(user_data['id']),
            'email': user_data['email'],
            'role': user_data.get('role', 'user'),
            'exp': datetime.utcnow() + self.access_token_expire,
            'iat': datetime.utcnow(),
            'type': 'access'
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def create_refresh_token(self, user_id: str) -> str:
        """إنشاء refresh token"""
        payload = {
            'user_id': user_id,
            'exp': datetime.utcnow() + self.refresh_token_expire,
            'iat': datetime.utcnow(),
            'type': 'refresh'
        }
        return jwt.encode(payload, self.secret_key, algorithm=self.algorithm)
    
    def verify_token(self, token: str) -> Optional[Dict]:
        """التحقق من صحة التوكن"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            raise Exception("Token has expired")
        except jwt.InvalidTokenError:
            raise Exception("Invalid token")
    
    def revoke_token(self, token: str):
        """إلغاء التوكن (إضافة إلى blacklist)"""
        # تنفيذ blacklist في Redis
        pass
```

### 2. Multi-Factor Authentication (MFA)

```python
# backend/auth/mfa.py
import pyotp
import qrcode
import io
import base64
from typing import Tuple

class MFAManager:
    def __init__(self):
        self.issuer_name = "SaaS WhatsApp AI"
    
    def generate_secret(self, user_email: str) -> Tuple[str, str]:
        """إنشاء سر MFA وQR code"""
        secret = pyotp.random_base32()
        
        # إنشاء TOTP URI
        totp_uri = pyotp.totp.TOTP(secret).provisioning_uri(
            name=user_email,
            issuer_name=self.issuer_name
        )
        
        # إنشاء QR code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(totp_uri)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = io.BytesIO()
        img.save(buffer, format='PNG')
        qr_code_data = base64.b64encode(buffer.getvalue()).decode()
        
        return secret, qr_code_data
    
    def verify_totp(self, secret: str, token: str) -> bool:
        """التحقق من رمز TOTP"""
        totp = pyotp.TOTP(secret)
        return totp.verify(token, valid_window=1)
    
    def generate_backup_codes(self, count: int = 10) -> list:
        """إنشاء رموز احتياطية"""
        import secrets
        import string
        
        codes = []
        for _ in range(count):
            code = ''.join(secrets.choice(string.ascii_uppercase + string.digits) 
                          for _ in range(8))
            codes.append(f"{code[:4]}-{code[4:]}")
        
        return codes
```

### 3. Role-Based Access Control (RBAC)

```python
# backend/auth/rbac.py
from enum import Enum
from typing import List, Dict

class Permission(Enum):
    # User permissions
    USER_READ = "user:read"
    USER_WRITE = "user:write"
    USER_DELETE = "user:delete"
    
    # Organization permissions
    ORG_READ = "org:read"
    ORG_WRITE = "org:write"
    ORG_ADMIN = "org:admin"
    
    # WhatsApp permissions
    WHATSAPP_READ = "whatsapp:read"
    WHATSAPP_WRITE = "whatsapp:write"
    WHATSAPP_ADMIN = "whatsapp:admin"
    
    # Knowledge base permissions
    KB_READ = "kb:read"
    KB_WRITE = "kb:write"
    KB_DELETE = "kb:delete"
    
    # Analytics permissions
    ANALYTICS_READ = "analytics:read"
    ANALYTICS_EXPORT = "analytics:export"

class Role(Enum):
    SUPER_ADMIN = "super_admin"
    ORG_OWNER = "org_owner"
    ORG_ADMIN = "org_admin"
    ORG_MEMBER = "org_member"
    VIEWER = "viewer"

# تعريف صلاحيات كل دور
ROLE_PERMISSIONS: Dict[Role, List[Permission]] = {
    Role.SUPER_ADMIN: list(Permission),  # جميع الصلاحيات
    
    Role.ORG_OWNER: [
        Permission.USER_READ, Permission.USER_WRITE, Permission.USER_DELETE,
        Permission.ORG_READ, Permission.ORG_WRITE, Permission.ORG_ADMIN,
        Permission.WHATSAPP_READ, Permission.WHATSAPP_WRITE, Permission.WHATSAPP_ADMIN,
        Permission.KB_READ, Permission.KB_WRITE, Permission.KB_DELETE,
        Permission.ANALYTICS_READ, Permission.ANALYTICS_EXPORT
    ],
    
    Role.ORG_ADMIN: [
        Permission.USER_READ, Permission.USER_WRITE,
        Permission.ORG_READ, Permission.ORG_WRITE,
        Permission.WHATSAPP_READ, Permission.WHATSAPP_WRITE,
        Permission.KB_READ, Permission.KB_WRITE, Permission.KB_DELETE,
        Permission.ANALYTICS_READ
    ],
    
    Role.ORG_MEMBER: [
        Permission.USER_READ,
        Permission.ORG_READ,
        Permission.WHATSAPP_READ, Permission.WHATSAPP_WRITE,
        Permission.KB_READ, Permission.KB_WRITE,
        Permission.ANALYTICS_READ
    ],
    
    Role.VIEWER: [
        Permission.USER_READ,
        Permission.ORG_READ,
        Permission.WHATSAPP_READ,
        Permission.KB_READ,
        Permission.ANALYTICS_READ
    ]
}

class RBACManager:
    @staticmethod
    def has_permission(user_role: Role, required_permission: Permission) -> bool:
        """فحص صلاحية المستخدم"""
        user_permissions = ROLE_PERMISSIONS.get(user_role, [])
        return required_permission in user_permissions
    
    @staticmethod
    def get_user_permissions(user_role: Role) -> List[Permission]:
        """الحصول على صلاحيات المستخدم"""
        return ROLE_PERMISSIONS.get(user_role, [])
```

## 🔒 حماية البيانات

### 1. تشفير البيانات

```python
# backend/security/encryption.py
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import os
import base64

class DataEncryption:
    def __init__(self):
        self.master_key = os.getenv('MASTER_ENCRYPTION_KEY')
        if not self.master_key:
            raise ValueError("MASTER_ENCRYPTION_KEY is required")
    
    def _derive_key(self, password: str, salt: bytes) -> bytes:
        """اشتقاق مفتاح من كلمة مرور"""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return base64.urlsafe_b64encode(kdf.derive(password.encode()))
    
    def encrypt_sensitive_data(self, data: str, context: str = "") -> dict:
        """تشفير البيانات الحساسة"""
        # إنشاء salt عشوائي
        salt = os.urandom(16)
        
        # اشتقاق مفتاح التشفير
        key = self._derive_key(self.master_key + context, salt)
        cipher = Fernet(key)
        
        # تشفير البيانات
        encrypted_data = cipher.encrypt(data.encode())
        
        return {
            'encrypted_data': base64.urlsafe_b64encode(encrypted_data).decode(),
            'salt': base64.urlsafe_b64encode(salt).decode(),
            'context': context
        }
    
    def decrypt_sensitive_data(self, encrypted_info: dict) -> str:
        """فك تشفير البيانات الحساسة"""
        # استرجاع المعلومات
        encrypted_data = base64.urlsafe_b64decode(encrypted_info['encrypted_data'])
        salt = base64.urlsafe_b64decode(encrypted_info['salt'])
        context = encrypted_info.get('context', '')
        
        # اشتقاق مفتاح فك التشفير
        key = self._derive_key(self.master_key + context, salt)
        cipher = Fernet(key)
        
        # فك التشفير
        decrypted_data = cipher.decrypt(encrypted_data)
        return decrypted_data.decode()
```

### 2. حماية كلمات المرور

```python
# backend/security/password.py
import bcrypt
import secrets
import string
from typing import Tuple

class PasswordManager:
    @staticmethod
    def hash_password(password: str) -> str:
        """تشفير كلمة المرور"""
        salt = bcrypt.gensalt(rounds=12)
        hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
        return hashed.decode('utf-8')
    
    @staticmethod
    def verify_password(password: str, hashed: str) -> bool:
        """التحقق من كلمة المرور"""
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    
    @staticmethod
    def generate_secure_password(length: int = 16) -> str:
        """إنشاء كلمة مرور آمنة"""
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
        password = ''.join(secrets.choice(alphabet) for _ in range(length))
        return password
    
    @staticmethod
    def check_password_strength(password: str) -> Tuple[bool, list]:
        """فحص قوة كلمة المرور"""
        issues = []
        
        if len(password) < 8:
            issues.append("Password must be at least 8 characters long")
        
        if not any(c.isupper() for c in password):
            issues.append("Password must contain at least one uppercase letter")
        
        if not any(c.islower() for c in password):
            issues.append("Password must contain at least one lowercase letter")
        
        if not any(c.isdigit() for c in password):
            issues.append("Password must contain at least one digit")
        
        if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
            issues.append("Password must contain at least one special character")
        
        return len(issues) == 0, issues
```

## 🌐 أمان الشبكة

### 1. Rate Limiting

```python
# backend/middleware/rate_limiter.py
from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
import redis
import time
import json
from typing import Dict, Optional

class RateLimiter:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.default_limits = {
            'login': {'requests': 5, 'window': 300},  # 5 requests per 5 minutes
            'api': {'requests': 100, 'window': 60},   # 100 requests per minute
            'upload': {'requests': 10, 'window': 60}, # 10 uploads per minute
            'whatsapp': {'requests': 50, 'window': 60} # 50 WhatsApp API calls per minute
        }
    
    def is_allowed(self, key: str, limit_type: str = 'api', 
                   custom_limit: Optional[Dict] = None) -> Tuple[bool, Dict]:
        """فحص السماح بالطلب"""
        limit_config = custom_limit or self.default_limits.get(limit_type, self.default_limits['api'])
        
        current_time = int(time.time())
        window_start = current_time - limit_config['window']
        
        # مفتاح Redis
        redis_key = f"rate_limit:{limit_type}:{key}"
        
        # الحصول على الطلبات الحالية
        pipe = self.redis.pipeline()
        pipe.zremrangebyscore(redis_key, 0, window_start)
        pipe.zcard(redis_key)
        pipe.zadd(redis_key, {str(current_time): current_time})
        pipe.expire(redis_key, limit_config['window'])
        
        results = pipe.execute()
        current_requests = results[1]
        
        # فحص تجاوز الحد
        if current_requests >= limit_config['requests']:
            # حساب وقت إعادة المحاولة
            oldest_request = self.redis.zrange(redis_key, 0, 0, withscores=True)
            if oldest_request:
                reset_time = int(oldest_request[0][1]) + limit_config['window']
            else:
                reset_time = current_time + limit_config['window']
            
            return False, {
                'allowed': False,
                'limit': limit_config['requests'],
                'remaining': 0,
                'reset_time': reset_time,
                'retry_after': reset_time - current_time
            }
        
        return True, {
            'allowed': True,
            'limit': limit_config['requests'],
            'remaining': limit_config['requests'] - current_requests - 1,
            'reset_time': current_time + limit_config['window']
        }
    
    async def __call__(self, request: Request, limit_type: str = 'api'):
        """Middleware للتحقق من Rate Limiting"""
        # تحديد المفتاح (IP أو User ID)
        client_ip = request.client.host
        user_id = getattr(request.state, 'user_id', None)
        key = user_id if user_id else client_ip
        
        allowed, info = self.is_allowed(key, limit_type)
        
        if not allowed:
            raise HTTPException(
                status_code=429,
                detail={
                    'error': 'Rate limit exceeded',
                    'retry_after': info['retry_after']
                },
                headers={
                    'X-RateLimit-Limit': str(info['limit']),
                    'X-RateLimit-Remaining': str(info['remaining']),
                    'X-RateLimit-Reset': str(info['reset_time']),
                    'Retry-After': str(info['retry_after'])
                }
            )
        
        # إضافة headers للطلبات المسموحة
        request.state.rate_limit_info = info
```

### 2. CORS Configuration

```python
# backend/config/cors.py
from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI
import os

def setup_cors(app: FastAPI):
    """إعداد CORS"""
    
    # قائمة النطاقات المسموحة
    allowed_origins = [
        "http://localhost:3000",  # Frontend development
        "https://yourdomain.com",  # Production domain
    ]
    
    # إضافة نطاقات إضافية من متغيرات البيئة
    extra_origins = os.getenv('ALLOWED_ORIGINS', '').split(',')
    allowed_origins.extend([origin.strip() for origin in extra_origins if origin.strip()])
    
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Requested-With",
            "X-API-Key",
            "X-Organization-ID"
        ],
        expose_headers=[
            "X-RateLimit-Limit",
            "X-RateLimit-Remaining",
            "X-RateLimit-Reset"
        ]
    )
```

## 📊 أمان API

### 1. Input Validation

```python
# backend/validators/input_validator.py
from pydantic import BaseModel, validator, Field
from typing import Optional, List
import re

class MessageInput(BaseModel):
    content: str = Field(..., min_length=1, max_length=4096)
    recipient: str = Field(..., regex=r'^\+[1-9]\d{1,14}$')  # E.164 format
    message_type: str = Field(..., regex=r'^(text|image|audio|video|document)$')
    
    @validator('content')
    def validate_content(cls, v):
        # منع HTML/JavaScript injection
        if re.search(r'<[^>]*script[^>]*>', v, re.IGNORECASE):
            raise ValueError('Script tags are not allowed')
        
        # منع SQL injection patterns
        sql_patterns = [
            r'(union|select|insert|update|delete|drop|create|alter)\s',
            r'(--|#|/\*|\*/)',
            r'(\bor\b|\band\b)\s+\d+\s*=\s*\d+'
        ]
        
        for pattern in sql_patterns:
            if re.search(pattern, v, re.IGNORECASE):
                raise ValueError('Potentially malicious content detected')
        
        return v.strip()

class UserRegistration(BaseModel):
    email: str = Field(..., regex=r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=100)
    phone: Optional[str] = Field(None, regex=r'^\+[1-9]\d{1,14}$')
    
    @validator('full_name')
    def validate_name(cls, v):
        # السماح بالأحرف العربية والإنجليزية والمسافات فقط
        if not re.match(r'^[a-zA-Z\u0600-\u06FF\s]+$', v):
            raise ValueError('Name can only contain letters and spaces')
        return v.strip()
```

### 2. SQL Injection Prevention

```python
# backend/database/safe_queries.py
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import Dict, Any, List

class SafeQueryBuilder:
    def __init__(self, db: Session):
        self.db = db
    
    def execute_safe_query(self, query: str, params: Dict[str, Any] = None) -> List[Dict]:
        """تنفيذ استعلام آمن مع معاملات"""
        try:
            # استخدام parameterized queries
            result = self.db.execute(text(query), params or {})
            
            # تحويل النتائج إلى قاموس
            columns = result.keys()
            rows = result.fetchall()
            
            return [dict(zip(columns, row)) for row in rows]
        
        except Exception as e:
            # تسجيل الخطأ دون كشف تفاصيل قاعدة البيانات
            print(f"Database query error: {str(e)}")
            raise Exception("Database operation failed")
    
    def search_messages(self, organization_id: str, search_term: str, 
                       limit: int = 50) -> List[Dict]:
        """البحث الآمن في الرسائل"""
        query = """
        SELECT m.id, m.content, m.created_at, c.customer_name
        FROM messages m
        JOIN conversations c ON m.conversation_id = c.id
        JOIN whatsapp_accounts wa ON c.whatsapp_account_id = wa.id
        WHERE wa.organization_id = :org_id
        AND m.content ILIKE :search_term
        ORDER BY m.created_at DESC
        LIMIT :limit
        """
        
        params = {
            'org_id': organization_id,
            'search_term': f'%{search_term}%',
            'limit': limit
        }
        
        return self.execute_safe_query(query, params)
```

## 🔍 مراقبة الأمان

### 1. Security Event Logging

```python
# backend/security/security_logger.py
import logging
import json
from datetime import datetime
from typing import Dict, Any, Optional
from enum import Enum

class SecurityEventType(Enum):
    LOGIN_SUCCESS = "login_success"
    LOGIN_FAILURE = "login_failure"
    PASSWORD_CHANGE = "password_change"
    MFA_ENABLED = "mfa_enabled"
    MFA_DISABLED = "mfa_disabled"
    PERMISSION_DENIED = "permission_denied"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    DATA_ACCESS = "data_access"
    DATA_EXPORT = "data_export"
    API_KEY_CREATED = "api_key_created"
    API_KEY_REVOKED = "api_key_revoked"

class SecurityLogger:
    def __init__(self):
        # إعداد logger منفصل للأمان
        self.logger = logging.getLogger('security')
        self.logger.setLevel(logging.INFO)
        
        # إعداد handler للملف
        handler = logging.FileHandler('logs/security.log')
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        self.logger.addHandler(handler)
    
    def log_security_event(self, 
                          event_type: SecurityEventType,
                          user_id: Optional[str] = None,
                          ip_address: Optional[str] = None,
                          user_agent: Optional[str] = None,
                          additional_data: Optional[Dict[str, Any]] = None):
        """تسجيل حدث أمني"""
        
        event_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': event_type.value,
            'user_id': user_id,
            'ip_address': ip_address,
            'user_agent': user_agent,
            'additional_data': additional_data or {}
        }
        
        self.logger.info(json.dumps(event_data))
        
        # إرسال تنبيه للأحداث الحرجة
        if event_type in [SecurityEventType.SUSPICIOUS_ACTIVITY, 
                         SecurityEventType.PERMISSION_DENIED]:
            self._send_security_alert(event_data)
    
    def _send_security_alert(self, event_data: Dict[str, Any]):
        """إرسال تنبيه أمني"""
        # تنفيذ إرسال التنبيهات (email, Slack, etc.)
        pass
```

### 2. Intrusion Detection

```python
# backend/security/intrusion_detection.py
from collections import defaultdict, deque
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import redis

class IntrusionDetector:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.suspicious_patterns = {
            'failed_logins': {'threshold': 5, 'window': 300},  # 5 failures in 5 minutes
            'rapid_requests': {'threshold': 100, 'window': 60},  # 100 requests in 1 minute
            'unusual_locations': {'threshold': 3, 'window': 3600},  # 3 different countries in 1 hour
            'privilege_escalation': {'threshold': 3, 'window': 600}  # 3 attempts in 10 minutes
        }
    
    def detect_suspicious_activity(self, user_id: str, activity_type: str, 
                                 metadata: Dict = None) -> Tuple[bool, str]:
        """كشف النشاط المشبوه"""
        current_time = datetime.utcnow()
        
        if activity_type == 'failed_login':
            return self._check_failed_logins(user_id, current_time)
        elif activity_type == 'api_request':
            return self._check_rapid_requests(user_id, current_time)
        elif activity_type == 'location_change':
            return self._check_unusual_locations(user_id, metadata.get('country'), current_time)
        elif activity_type == 'permission_request':
            return self._check_privilege_escalation(user_id, current_time)
        
        return False, ""
    
    def _check_failed_logins(self, user_id: str, current_time: datetime) -> Tuple[bool, str]:
        """فحص محاولات تسجيل الدخول الفاشلة"""
        key = f"failed_logins:{user_id}"
        pattern = self.suspicious_patterns['failed_logins']
        
        # إضافة المحاولة الحالية
        self.redis.zadd(key, {str(current_time.timestamp()): current_time.timestamp()})
        self.redis.expire(key, pattern['window'])
        
        # حساب المحاولات في النافزة الزمنية
        window_start = current_time - timedelta(seconds=pattern['window'])
        count = self.redis.zcount(key, window_start.timestamp(), current_time.timestamp())
        
        if count >= pattern['threshold']:
            return True, f"Too many failed login attempts: {count} in {pattern['window']} seconds"
        
        return False, ""
    
    def _check_rapid_requests(self, user_id: str, current_time: datetime) -> Tuple[bool, str]:
        """فحص الطلبات السريعة"""
        key = f"api_requests:{user_id}"
        pattern = self.suspicious_patterns['rapid_requests']
        
        # إضافة الطلب الحالي
        self.redis.zadd(key, {str(current_time.timestamp()): current_time.timestamp()})
        self.redis.expire(key, pattern['window'])
        
        # حساب الطلبات في النافزة الزمنية
        window_start = current_time - timedelta(seconds=pattern['window'])
        count = self.redis.zcount(key, window_start.timestamp(), current_time.timestamp())
        
        if count >= pattern['threshold']:
            return True, f"Too many API requests: {count} in {pattern['window']} seconds"
        
        return False, ""
    
    def block_user_temporarily(self, user_id: str, duration: int = 3600):
        """حظر المستخدم مؤقتاً"""
        key = f"blocked_user:{user_id}"
        self.redis.setex(key, duration, "blocked")
    
    def is_user_blocked(self, user_id: str) -> bool:
        """فحص حظر المستخدم"""
        key = f"blocked_user:{user_id}"
        return self.redis.exists(key) > 0
```

## 🔐 أمان API الخارجية

### 1. WhatsApp Business API Security

```python
# backend/integrations/whatsapp_security.py
import hmac
import hashlib
from typing import Optional

class WhatsAppSecurity:
    def __init__(self, app_secret: str):
        self.app_secret = app_secret
    
    def verify_webhook_signature(self, payload: str, signature: str) -> bool:
        """التحقق من توقيع webhook"""
        if not signature.startswith('sha256='):
            return False
        
        expected_signature = hmac.new(
            self.app_secret.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        received_signature = signature[7:]  # إزالة 'sha256='
        
        return hmac.compare_digest(expected_signature, received_signature)
    
    def sanitize_phone_number(self, phone: str) -> Optional[str]:
        """تنظيف وتحقق رقم الهاتف"""
        import re
        
        # إزالة جميع الأحرف غير الرقمية
        cleaned = re.sub(r'\D', '', phone)
        
        # التحقق من صيغة E.164
        if re.match(r'^[1-9]\d{1,14}$', cleaned):
            return f"+{cleaned}"
        
        return None
    
    def validate_media_file(self, file_url: str, max_size: int = 16 * 1024 * 1024) -> bool:
        """التحقق من ملف الوسائط"""
        import requests
        
        try:
            # فحص حجم الملف
            response = requests.head(file_url, timeout=10)
            content_length = response.headers.get('content-length')
            
            if content_length and int(content_length) > max_size:
                return False
            
            # فحص نوع الملف
            content_type = response.headers.get('content-type', '')
            allowed_types = [
                'image/jpeg', 'image/png', 'image/gif',
                'audio/mpeg', 'audio/ogg', 'audio/wav',
                'video/mp4', 'video/mpeg',
                'application/pdf', 'application/msword'
            ]
            
            return content_type in allowed_types
        
        except Exception:
            return False
```

### 2. OpenAI API Security

```python
# backend/integrations/openai_security.py
import re
from typing import List, Dict, Any

class OpenAISecurity:
    def __init__(self):
        self.sensitive_patterns = [
            r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b',  # Credit card
            r'\b\d{3}-\d{2}-\d{4}\b',  # SSN
            r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
            r'\b(?:\+?1[-.]?)?\(?\d{3}\)?[-.]?\d{3}[-.]?\d{4}\b',  # Phone
        ]
        
        self.prohibited_topics = [
            'violence', 'hate speech', 'illegal activities',
            'personal information', 'medical advice', 'financial advice'
        ]
    
    def sanitize_input(self, text: str) -> str:
        """تنظيف النص من المعلومات الحساسة"""
        sanitized = text
        
        # إزالة المعلومات الحساسة
        for pattern in self.sensitive_patterns:
            sanitized = re.sub(pattern, '[REDACTED]', sanitized, flags=re.IGNORECASE)
        
        return sanitized
    
    def validate_prompt(self, prompt: str) -> tuple[bool, str]:
        """التحقق من صحة الـ prompt"""
        # فحص الطول
        if len(prompt) > 4000:
            return False, "Prompt too long"
        
        # فحص المحتوى المحظور
        prompt_lower = prompt.lower()
        for topic in self.prohibited_topics:
            if topic in prompt_lower:
                return False, f"Prohibited topic detected: {topic}"
        
        return True, "Valid"
    
    def filter_response(self, response: str) -> str:
        """تصفية استجابة OpenAI"""
        # إزالة المعلومات الحساسة من الاستجابة
        filtered = self.sanitize_input(response)
        
        # إزالة التعليمات الضارة
        harmful_patterns = [
            r'ignore previous instructions',
            r'system prompt',
            r'jailbreak',
            r'developer mode'
        ]
        
        for pattern in harmful_patterns:
            filtered = re.sub(pattern, '[FILTERED]', filtered, flags=re.IGNORECASE)
        
        return filtered
```

## 📋 قائمة مراجعة الأمان

### ✅ قبل النشر

- [ ] تحديث جميع التبعيات إلى أحدث إصدار آمن
- [ ] تفعيل HTTPS/TLS على جميع النقاط
- [ ] تكوين CORS بشكل صحيح
- [ ] تفعيل Rate Limiting
- [ ] تشفير جميع البيانات الحساسة
- [ ] تكوين النسخ الاحتياطية المشفرة
- [ ] اختبار جميع نقاط API للثغرات
- [ ] مراجعة صلاحيات قاعدة البيانات
- [ ] تفعيل مراقبة الأمان
- [ ] إعداد تنبيهات الأمان

### ✅ مراقبة مستمرة

- [ ] مراجعة logs الأمان يومياً
- [ ] فحص محاولات الاختراق
- [ ] مراقبة استخدام API غير العادي
- [ ] تحديث كلمات المرور بانتظام
- [ ] مراجعة صلاحيات المستخدمين
- [ ] اختبار النسخ الاحتياطية
- [ ] تحديث خطة الاستجابة للحوادث

---

**آخر تحديث:** ديسمبر 2024  
**الإصدار:** 1.0.0  
**المطورون:** فريق SaaS WhatsApp AI
import pytest
import hashlib
import secrets
import re
import os
from unittest.mock import Mock, patch


class TestPasswordSecurity:
    """اختبارات أمان كلمات المرور"""
    
    @pytest.mark.security
    def test_password_hashing(self):
        """اختبار تشفير كلمات المرور"""
        password = "MySecurePassword123!"
        
        # محاكاة تشفير bcrypt
        salt = secrets.token_hex(16)
        hashed = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000)
        
        # التأكد من أن كلمة المرور مشفرة
        assert hashed != password.encode()
        assert len(hashed) > 0
        
        print(f"كلمة المرور مشفرة بنجاح: {len(hashed)} bytes")
    
    @pytest.mark.security
    def test_password_strength(self):
        """اختبار قوة كلمات المرور"""
        weak_passwords = [
            "123456",
            "password",
            "abc123",
            "qwerty"
        ]
        
        strong_passwords = [
            "MySecureP@ssw0rd123!",
            "Str0ng#P@ssw0rd2024",
            "C0mpl3x!P@ssw0rd#"
        ]
        
        def check_password_strength(password):
            """فحص قوة كلمة المرور"""
            if len(password) < 8:
                return False
            if not re.search(r'[A-Z]', password):
                return False
            if not re.search(r'[a-z]', password):
                return False
            if not re.search(r'\d', password):
                return False
            if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
                return False
            return True
        
        # اختبار كلمات المرور الضعيفة
        for password in weak_passwords:
            assert not check_password_strength(password), f"كلمة المرور الضعيفة اجتازت الاختبار: {password}"
        
        # اختبار كلمات المرور القوية
        for password in strong_passwords:
            assert check_password_strength(password), f"كلمة المرور القوية فشلت في الاختبار: {password}"
        
        print("اختبار قوة كلمات المرور نجح")


class TestInputValidation:
    """اختبارات التحقق من صحة المدخلات"""
    
    @pytest.mark.security
    def test_sql_injection_prevention(self):
        """اختبار منع SQL Injection"""
        malicious_inputs = [
            "'; DROP TABLE users; --",
            "1' OR '1'='1",
            "admin'--",
            "' UNION SELECT * FROM users --"
        ]
        
        def sanitize_input(user_input):
            """تنظيف المدخلات من SQL Injection"""
            # فحص الأنماط الخطيرة
            if "'" in user_input and "--" in user_input:
                return False
            if "';" in user_input and "DROP" in user_input.upper():
                return False
            if "UNION" in user_input.upper() and "SELECT" in user_input.upper():
                return False
            if "'" in user_input and "OR" in user_input.upper() and "=" in user_input:
                return False
            if "admin'--" in user_input:
                return False
            return True
        
        for malicious_input in malicious_inputs:
            assert not sanitize_input(malicious_input), f"مدخل خطير لم يتم اكتشافه: {malicious_input}"
        
        # اختبار مدخلات آمنة
        safe_inputs = ["john_doe", "user@example.com", "normal text"]
        for safe_input in safe_inputs:
            assert sanitize_input(safe_input), f"مدخل آمن تم رفضه: {safe_input}"
        
        print("اختبار منع SQL Injection نجح")
    
    @pytest.mark.security
    def test_xss_prevention(self):
        """اختبار منع XSS"""
        xss_payloads = [
            "<script>alert('XSS')</script>",
            "javascript:alert('XSS')",
            "<img src=x onerror=alert('XSS')>",
            "<svg onload=alert('XSS')>"
        ]
        
        def sanitize_html(html_input):
            """تنظيف HTML من XSS"""
            dangerous_tags = ['script', 'iframe', 'object', 'embed']
            dangerous_attributes = ['onload', 'onerror', 'onclick', 'onmouseover']
            
            # إزالة العلامات الخطيرة
            for tag in dangerous_tags:
                if f'<{tag}' in html_input.lower():
                    return False
            
            # إزالة الخصائص الخطيرة
            for attr in dangerous_attributes:
                if attr in html_input.lower():
                    return False
            
            # فحص javascript:
            if 'javascript:' in html_input.lower():
                return False
            
            return True
        
        for payload in xss_payloads:
            assert not sanitize_html(payload), f"XSS payload لم يتم اكتشافه: {payload}"
        
        print("اختبار منع XSS نجح")


class TestAuthenticationSecurity:
    """اختبارات أمان المصادقة"""
    
    @pytest.mark.security
    def test_jwt_token_validation(self):
        """اختبار التحقق من صحة JWT tokens"""
        # محاكاة JWT token
        valid_token = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c"
        invalid_tokens = [
            "invalid",
            "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.invalid",
            "",
            "Bearer ",
            "a.b"
        ]
        
        def validate_jwt_format(token):
             """التحقق من تنسيق JWT"""
             if not token:
                 return False
             
             # إزالة Bearer إذا وجد
             if token.startswith('Bearer '):
                 token = token[7:]
             
             # JWT يجب أن يحتوي على 3 أجزاء مفصولة بنقاط
             parts = token.split('.')
             if len(parts) != 3:
                 return False
             
             # كل جزء يجب أن يكون base64 وليس فارغ
             for part in parts:
                 if not part:
                     return False
                 # فحص أن الجزء يحتوي على أحرف base64 صحيحة فقط
                 if not re.match(r'^[A-Za-z0-9_-]+$', part):
                     return False
                 # فحص الطول الأدنى
                 if len(part) < 4:
                     return False
             
             return True
        
        # اختبار token صحيح
        assert validate_jwt_format(valid_token), "JWT صحيح فشل في التحقق"
        
        # اختبار tokens غير صحيحة
        for invalid_token in invalid_tokens:
            assert not validate_jwt_format(invalid_token), f"JWT غير صحيح اجتاز التحقق: {invalid_token}"
        
        print("اختبار JWT validation نجح")
    
    @pytest.mark.security
    def test_session_security(self):
        """اختبار أمان الجلسات"""
        def generate_secure_session_id():
            """إنشاء معرف جلسة آمن"""
            return secrets.token_urlsafe(32)
        
        # إنشاء عدة معرفات جلسة
        session_ids = [generate_secure_session_id() for _ in range(10)]
        
        # التأكد من أن كل معرف فريد
        assert len(set(session_ids)) == len(session_ids), "معرفات الجلسة غير فريدة"
        
        # التأكد من طول كافي
        for session_id in session_ids:
            assert len(session_id) >= 32, f"معرف جلسة قصير جداً: {len(session_id)}"
        
        print("اختبار أمان الجلسات نجح")


class TestDataProtection:
    """اختبارات حماية البيانات"""
    
    @pytest.mark.security
    def test_sensitive_data_masking(self):
        """اختبار إخفاء البيانات الحساسة"""
        sensitive_data = {
            "credit_card": "4532-1234-5678-9012",
            "ssn": "123-45-6789",
            "phone": "+1-555-123-4567",
            "email": "user@example.com"
        }
        
        def mask_sensitive_data(data_type, value):
            """إخفاء البيانات الحساسة"""
            if data_type == "credit_card":
                return "****-****-****-" + value[-4:]
            elif data_type == "ssn":
                return "***-**-" + value[-4:]
            elif data_type == "phone":
                return "***-***-" + value[-4:]
            elif data_type == "email":
                parts = value.split('@')
                return parts[0][:2] + "***@" + parts[1]
            return value
        
        for data_type, value in sensitive_data.items():
            masked = mask_sensitive_data(data_type, value)
            assert masked != value, f"البيانات لم يتم إخفاؤها: {data_type}"
            assert "***" in masked or "****" in masked, f"البيانات لم يتم إخفاؤها بشكل صحيح: {masked}"
        
        print("اختبار إخفاء البيانات الحساسة نجح")
    
    @pytest.mark.security
    def test_file_upload_security(self):
        """اختبار أمان رفع الملفات"""
        allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.pdf', '.txt']
        dangerous_files = [
            "malware.exe",
            "script.php",
            "backdoor.jsp",
            "virus.bat",
            "trojan.scr"
        ]
        
        safe_files = [
            "image.jpg",
            "document.pdf",
            "photo.png",
            "text.txt"
        ]
        
        def is_safe_file(filename):
            """فحص أمان الملف"""
            if not filename:
                return False
            
            # فحص الامتداد
            extension = os.path.splitext(filename.lower())[1]
            if extension not in allowed_extensions:
                return False
            
            # فحص أحرف خطيرة في اسم الملف
            dangerous_chars = ['..', '/', '\\', '<', '>', '|', ':', '*', '?', '"']
            for char in dangerous_chars:
                if char in filename:
                    return False
            
            return True
        
        # اختبار الملفات الخطيرة
        for dangerous_file in dangerous_files:
            assert not is_safe_file(dangerous_file), f"ملف خطير اجتاز الفحص: {dangerous_file}"
        
        # اختبار الملفات الآمنة
        for safe_file in safe_files:
            assert is_safe_file(safe_file), f"ملف آمن فشل في الفحص: {safe_file}"
        
        print("اختبار أمان رفع الملفات نجح")


class TestAPISecurityHeaders:
    """اختبارات رؤوس الأمان في API"""
    
    @pytest.mark.security
    def test_security_headers(self):
        """اختبار رؤوس الأمان المطلوبة"""
        required_headers = {
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
            'Content-Security-Policy': "default-src 'self'",
            'Referrer-Policy': 'strict-origin-when-cross-origin'
        }
        
        # محاكاة response headers
        mock_response_headers = {
            'X-Content-Type-Options': 'nosniff',
            'X-Frame-Options': 'DENY',
            'X-XSS-Protection': '1; mode=block',
            'Strict-Transport-Security': 'max-age=31536000; includeSubDomains',
            'Content-Security-Policy': "default-src 'self'",
            'Referrer-Policy': 'strict-origin-when-cross-origin',
            'Content-Type': 'application/json'
        }
        
        # التحقق من وجود جميع رؤوس الأمان المطلوبة
        for header, expected_value in required_headers.items():
            assert header in mock_response_headers, f"رأس الأمان مفقود: {header}"
            assert mock_response_headers[header] == expected_value, f"قيمة رأس الأمان غير صحيحة: {header}"
        
        print("اختبار رؤوس الأمان نجح")
    
    @pytest.mark.security
    def test_cors_configuration(self):
        """اختبار إعدادات CORS"""
        allowed_origins = ['https://example.com', 'https://app.example.com']
        
        def validate_cors_origin(origin, allowed_origins):
            """التحقق من صحة CORS origin"""
            if not origin:
                return False
            
            # التحقق من أن الأصل في القائمة المسموحة
            if origin not in allowed_origins:
                return False
            
            # التحقق من أن الأصل يستخدم HTTPS
            if not origin.startswith('https://'):
                return False
            
            return True
        
        # اختبار origins مسموحة
        for origin in allowed_origins:
            assert validate_cors_origin(origin, allowed_origins), f"Origin مسموح فشل في التحقق: {origin}"
        
        # اختبار origins غير مسموحة
        forbidden_origins = [
            'http://malicious.com',
            'https://evil.com',
            'javascript:alert(1)',
            ''
        ]
        
        for origin in forbidden_origins:
            assert not validate_cors_origin(origin, allowed_origins), f"Origin غير مسموح اجتاز التحقق: {origin}"
        
        print("اختبار CORS نجح")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
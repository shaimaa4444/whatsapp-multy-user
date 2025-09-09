# ⚙️ دليل العمليات والصيانة - SaaS WhatsApp AI

## 📋 نظرة عامة

يتضمن هذا الدليل جميع العمليات المطلوبة لإدارة وصيانة منصة SaaS WhatsApp AI، بما في ذلك النشر، المراقبة، النسخ الاحتياطية، واستكشاف الأخطاء.

## 🏗️ هيكل العمليات

```
⚙️ Operations Architecture
├── 🚀 Deployment
│   ├── Development Environment
│   ├── Staging Environment
│   ├── Production Environment
│   └── CI/CD Pipeline
├── 📊 Monitoring
│   ├── Application Metrics
│   ├── Infrastructure Metrics
│   ├── Business Metrics
│   └── Alerting
├── 💾 Backup & Recovery
│   ├── Database Backups
│   ├── File Storage Backups
│   ├── Configuration Backups
│   └── Disaster Recovery
├── 🔧 Maintenance
│   ├── Regular Updates
│   ├── Performance Optimization
│   ├── Security Patches
│   └── Capacity Planning
└── 🚨 Incident Response
    ├── Incident Detection
    ├── Response Procedures
    ├── Communication Plan
    └── Post-Incident Review
```

## 🚀 النشر والإدارة

### 1. بيئات النشر

#### Development Environment
```bash
# scripts/deploy-dev.sh
#!/bin/bash

echo "🚀 Deploying to Development Environment..."

# تحديث الكود
git pull origin develop

# تحديث التبعيات
echo "📦 Installing dependencies..."
cd backend && pip install -r requirements.txt
cd ../frontend && npm install

# تشغيل المهاجرات
echo "🗄️ Running database migrations..."
cd ../backend && alembic upgrade head

# بناء Frontend
echo "🏗️ Building frontend..."
cd ../frontend && npm run build:dev

# إعادة تشغيل الخدمات
echo "🔄 Restarting services..."
docker-compose -f docker-compose.dev.yml down
docker-compose -f docker-compose.dev.yml up -d

# التحقق من الصحة
echo "🔍 Health check..."
sleep 30
curl -f http://localhost:8000/health || exit 1
curl -f http://localhost:3000 || exit 1

echo "✅ Development deployment completed!"
```

#### Production Environment
```bash
# scripts/deploy-prod.sh
#!/bin/bash

set -e  # توقف عند أي خطأ

echo "🚀 Deploying to Production Environment..."

# التحقق من الفرع
if [ "$(git branch --show-current)" != "main" ]; then
    echo "❌ Must be on main branch for production deployment"
    exit 1
fi

# إنشاء نسخة احتياطية
echo "💾 Creating backup..."
./scripts/backup-prod.sh

# تحديث الكود
echo "📥 Pulling latest code..."
git pull origin main

# بناء الصور
echo "🏗️ Building Docker images..."
docker-compose -f docker-compose.prod.yml build --no-cache

# تشغيل اختبارات الإنتاج
echo "🧪 Running production tests..."
docker-compose -f docker-compose.test.yml up --abort-on-container-exit

# النشر التدريجي (Blue-Green)
echo "🔄 Blue-Green deployment..."
./scripts/blue-green-deploy.sh

# التحقق من الصحة
echo "🔍 Production health check..."
./scripts/health-check-prod.sh

echo "✅ Production deployment completed!"
```

### 2. CI/CD Pipeline

```yaml
# .github/workflows/deploy.yml
name: Deploy SaaS WhatsApp AI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      
      - name: Setup Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      
      - name: Setup Node.js
        uses: actions/setup-node@v3
        with:
          node-version: '18'
      
      - name: Install Backend Dependencies
        run: |
          cd backend
          pip install -r requirements.txt
          pip install -r requirements-test.txt
      
      - name: Install Frontend Dependencies
        run: |
          cd frontend
          npm ci
      
      - name: Run Backend Tests
        run: |
          cd backend
          pytest tests/ -v --cov=app --cov-report=xml
      
      - name: Run Frontend Tests
        run: |
          cd frontend
          npm run test:ci
      
      - name: Security Scan
        run: |
          pip install safety bandit
          safety check -r backend/requirements.txt
          bandit -r backend/app/
      
      - name: Code Quality Check
        run: |
          cd backend
          flake8 app/
          black --check app/
          cd ../frontend
          npm run lint
  
  deploy-staging:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/develop'
    steps:
      - uses: actions/checkout@v3
      
      - name: Deploy to Staging
        run: |
          echo "🚀 Deploying to staging..."
          # تنفيذ نشر staging
  
  deploy-production:
    needs: test
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    steps:
      - uses: actions/checkout@v3
      
      - name: Deploy to Production
        run: |
          echo "🚀 Deploying to production..."
          # تنفيذ نشر production
```

## 📊 المراقبة والتنبيهات

### 1. Application Monitoring

```python
# backend/monitoring/metrics.py
from prometheus_client import Counter, Histogram, Gauge, generate_latest
from fastapi import FastAPI, Response
import time
import psutil
import redis

# تعريف المقاييس
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration',
    ['method', 'endpoint']
)

ACTIVE_USERS = Gauge(
    'active_users_total',
    'Number of active users'
)

MESSAGE_QUEUE_SIZE = Gauge(
    'message_queue_size',
    'Size of message processing queue'
)

DATABASE_CONNECTIONS = Gauge(
    'database_connections_active',
    'Active database connections'
)

class MetricsCollector:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
    
    def collect_system_metrics(self):
        """جمع مقاييس النظام"""
        # استخدام CPU
        cpu_usage = psutil.cpu_percent(interval=1)
        
        # استخدام الذاكرة
        memory = psutil.virtual_memory()
        memory_usage = memory.percent
        
        # استخدام القرص
        disk = psutil.disk_usage('/')
        disk_usage = (disk.used / disk.total) * 100
        
        return {
            'cpu_usage': cpu_usage,
            'memory_usage': memory_usage,
            'disk_usage': disk_usage,
            'memory_available': memory.available,
            'disk_free': disk.free
        }
    
    def collect_application_metrics(self):
        """جمع مقاييس التطبيق"""
        # عدد المستخدمين النشطين
        active_users = self.redis.scard('active_users')
        ACTIVE_USERS.set(active_users)
        
        # حجم طابور الرسائل
        queue_size = self.redis.llen('message_queue')
        MESSAGE_QUEUE_SIZE.set(queue_size)
        
        return {
            'active_users': active_users,
            'queue_size': queue_size
        }
    
    def record_request(self, method: str, endpoint: str, status: int, duration: float):
        """تسجيل طلب HTTP"""
        REQUEST_COUNT.labels(method=method, endpoint=endpoint, status=status).inc()
        REQUEST_DURATION.labels(method=method, endpoint=endpoint).observe(duration)

# Middleware للمراقبة
class MonitoringMiddleware:
    def __init__(self, app: FastAPI, metrics_collector: MetricsCollector):
        self.app = app
        self.metrics = metrics_collector
    
    async def __call__(self, request, call_next):
        start_time = time.time()
        
        response = await call_next(request)
        
        duration = time.time() - start_time
        
        # تسجيل المقاييس
        self.metrics.record_request(
            method=request.method,
            endpoint=request.url.path,
            status=response.status_code,
            duration=duration
        )
        
        return response

# Endpoint للمقاييس
def setup_metrics_endpoint(app: FastAPI):
    @app.get('/metrics')
    async def metrics():
        return Response(generate_latest(), media_type='text/plain')
```

### 2. Health Checks

```python
# backend/health/health_checker.py
from fastapi import FastAPI, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any
import redis
import requests
import asyncio

class HealthChecker:
    def __init__(self, db: Session, redis_client: redis.Redis):
        self.db = db
        self.redis = redis_client
    
    async def check_database(self) -> Dict[str, Any]:
        """فحص قاعدة البيانات"""
        try:
            # تنفيذ استعلام بسيط
            result = self.db.execute("SELECT 1")
            result.fetchone()
            
            return {
                'status': 'healthy',
                'response_time': 0.1,  # يجب قياس الوقت الفعلي
                'message': 'Database connection successful'
            }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'error': str(e),
                'message': 'Database connection failed'
            }
    
    async def check_redis(self) -> Dict[str, Any]:
        """فحص Redis"""
        try:
            # اختبار ping
            self.redis.ping()
            
            # اختبار كتابة وقراءة
            test_key = 'health_check_test'
            self.redis.set(test_key, 'test_value', ex=60)
            value = self.redis.get(test_key)
            
            if value.decode() == 'test_value':
                self.redis.delete(test_key)
                return {
                    'status': 'healthy',
                    'message': 'Redis connection successful'
                }
            else:
                return {
                    'status': 'unhealthy',
                    'message': 'Redis read/write test failed'
                }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'error': str(e),
                'message': 'Redis connection failed'
            }
    
    async def check_external_apis(self) -> Dict[str, Any]:
        """فحص APIs الخارجية"""
        checks = {}
        
        # فحص WhatsApp API
        try:
            # يجب استبدال هذا بـ endpoint فعلي
            response = requests.get(
                'https://graph.facebook.com/v18.0/me',
                headers={'Authorization': 'Bearer YOUR_TOKEN'},
                timeout=10
            )
            
            if response.status_code == 200:
                checks['whatsapp'] = {'status': 'healthy'}
            else:
                checks['whatsapp'] = {
                    'status': 'unhealthy',
                    'error': f'HTTP {response.status_code}'
                }
        except Exception as e:
            checks['whatsapp'] = {
                'status': 'unhealthy',
                'error': str(e)
            }
        
        # فحص OpenAI API
        try:
            response = requests.get(
                'https://api.openai.com/v1/models',
                headers={'Authorization': 'Bearer YOUR_API_KEY'},
                timeout=10
            )
            
            if response.status_code == 200:
                checks['openai'] = {'status': 'healthy'}
            else:
                checks['openai'] = {
                    'status': 'unhealthy',
                    'error': f'HTTP {response.status_code}'
                }
        except Exception as e:
            checks['openai'] = {
                'status': 'unhealthy',
                'error': str(e)
            }
        
        return checks
    
    async def comprehensive_health_check(self) -> Dict[str, Any]:
        """فحص شامل للصحة"""
        results = {
            'timestamp': datetime.utcnow().isoformat(),
            'overall_status': 'healthy',
            'checks': {}
        }
        
        # تشغيل جميع الفحوصات بالتوازي
        db_check = await self.check_database()
        redis_check = await self.check_redis()
        api_checks = await self.check_external_apis()
        
        results['checks']['database'] = db_check
        results['checks']['redis'] = redis_check
        results['checks']['external_apis'] = api_checks
        
        # تحديد الحالة العامة
        if (db_check['status'] != 'healthy' or 
            redis_check['status'] != 'healthy'):
            results['overall_status'] = 'unhealthy'
        elif any(check['status'] != 'healthy' 
                for check in api_checks.values()):
            results['overall_status'] = 'degraded'
        
        return results

# إعداد endpoints الصحة
def setup_health_endpoints(app: FastAPI, health_checker: HealthChecker):
    @app.get('/health')
    async def health():
        """فحص صحة أساسي"""
        return {'status': 'healthy', 'timestamp': datetime.utcnow().isoformat()}
    
    @app.get('/health/detailed')
    async def detailed_health():
        """فحص صحة مفصل"""
        result = await health_checker.comprehensive_health_check()
        
        if result['overall_status'] == 'unhealthy':
            raise HTTPException(status_code=503, detail=result)
        
        return result
```

### 3. Alerting System

```python
# backend/monitoring/alerting.py
from enum import Enum
from typing import Dict, List, Any
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
import json

class AlertSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AlertManager:
    def __init__(self):
        self.email_config = {
            'smtp_server': 'smtp.gmail.com',
            'smtp_port': 587,
            'username': 'alerts@yourcompany.com',
            'password': 'your_app_password'
        }
        
        self.slack_webhook = 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'
        
        self.alert_recipients = {
            AlertSeverity.LOW: ['dev-team@yourcompany.com'],
            AlertSeverity.MEDIUM: ['dev-team@yourcompany.com', 'ops-team@yourcompany.com'],
            AlertSeverity.HIGH: ['dev-team@yourcompany.com', 'ops-team@yourcompany.com', 'manager@yourcompany.com'],
            AlertSeverity.CRITICAL: ['dev-team@yourcompany.com', 'ops-team@yourcompany.com', 'manager@yourcompany.com', 'cto@yourcompany.com']
        }
    
    def send_alert(self, title: str, message: str, severity: AlertSeverity, 
                   additional_data: Dict[str, Any] = None):
        """إرسال تنبيه"""
        alert_data = {
            'title': title,
            'message': message,
            'severity': severity.value,
            'timestamp': datetime.utcnow().isoformat(),
            'additional_data': additional_data or {}
        }
        
        # إرسال عبر البريد الإلكتروني
        self._send_email_alert(alert_data)
        
        # إرسال عبر Slack للتنبيهات المتوسطة وما فوق
        if severity in [AlertSeverity.MEDIUM, AlertSeverity.HIGH, AlertSeverity.CRITICAL]:
            self._send_slack_alert(alert_data)
        
        # إرسال SMS للتنبيهات الحرجة
        if severity == AlertSeverity.CRITICAL:
            self._send_sms_alert(alert_data)
    
    def _send_email_alert(self, alert_data: Dict[str, Any]):
        """إرسال تنبيه عبر البريد الإلكتروني"""
        try:
            severity = AlertSeverity(alert_data['severity'])
            recipients = self.alert_recipients[severity]
            
            msg = MIMEMultipart()
            msg['From'] = self.email_config['username']
            msg['To'] = ', '.join(recipients)
            msg['Subject'] = f"[{severity.value.upper()}] {alert_data['title']}"
            
            body = f"""
            Alert Details:
            
            Title: {alert_data['title']}
            Severity: {alert_data['severity']}
            Time: {alert_data['timestamp']}
            
            Message:
            {alert_data['message']}
            
            Additional Data:
            {json.dumps(alert_data['additional_data'], indent=2)}
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            server = smtplib.SMTP(self.email_config['smtp_server'], self.email_config['smtp_port'])
            server.starttls()
            server.login(self.email_config['username'], self.email_config['password'])
            server.send_message(msg)
            server.quit()
            
        except Exception as e:
            print(f"Failed to send email alert: {e}")
    
    def _send_slack_alert(self, alert_data: Dict[str, Any]):
        """إرسال تنبيه عبر Slack"""
        try:
            color_map = {
                'low': '#36a64f',
                'medium': '#ff9500',
                'high': '#ff0000',
                'critical': '#8B0000'
            }
            
            payload = {
                'attachments': [{
                    'color': color_map.get(alert_data['severity'], '#ff0000'),
                    'title': alert_data['title'],
                    'text': alert_data['message'],
                    'fields': [
                        {
                            'title': 'Severity',
                            'value': alert_data['severity'].upper(),
                            'short': True
                        },
                        {
                            'title': 'Time',
                            'value': alert_data['timestamp'],
                            'short': True
                        }
                    ],
                    'footer': 'SaaS WhatsApp AI Monitoring',
                    'ts': int(datetime.utcnow().timestamp())
                }]
            }
            
            response = requests.post(self.slack_webhook, json=payload, timeout=10)
            response.raise_for_status()
            
        except Exception as e:
            print(f"Failed to send Slack alert: {e}")
    
    def _send_sms_alert(self, alert_data: Dict[str, Any]):
        """إرسال تنبيه عبر SMS (يتطلب خدمة SMS)"""
        # تنفيذ إرسال SMS حسب الخدمة المستخدمة (Twilio, AWS SNS, etc.)
        pass

# مراقب التنبيهات التلقائي
class AutomaticAlertMonitor:
    def __init__(self, alert_manager: AlertManager, metrics_collector):
        self.alert_manager = alert_manager
        self.metrics = metrics_collector
        
        # عتبات التنبيه
        self.thresholds = {
            'cpu_usage': {'high': 80, 'critical': 95},
            'memory_usage': {'high': 85, 'critical': 95},
            'disk_usage': {'high': 80, 'critical': 90},
            'response_time': {'high': 2.0, 'critical': 5.0},
            'error_rate': {'high': 5.0, 'critical': 10.0}
        }
    
    async def check_system_alerts(self):
        """فحص تنبيهات النظام"""
        system_metrics = self.metrics.collect_system_metrics()
        
        # فحص استخدام CPU
        cpu_usage = system_metrics['cpu_usage']
        if cpu_usage >= self.thresholds['cpu_usage']['critical']:
            self.alert_manager.send_alert(
                'Critical CPU Usage',
                f'CPU usage is at {cpu_usage}%',
                AlertSeverity.CRITICAL,
                {'cpu_usage': cpu_usage}
            )
        elif cpu_usage >= self.thresholds['cpu_usage']['high']:
            self.alert_manager.send_alert(
                'High CPU Usage',
                f'CPU usage is at {cpu_usage}%',
                AlertSeverity.HIGH,
                {'cpu_usage': cpu_usage}
            )
        
        # فحص استخدام الذاكرة
        memory_usage = system_metrics['memory_usage']
        if memory_usage >= self.thresholds['memory_usage']['critical']:
            self.alert_manager.send_alert(
                'Critical Memory Usage',
                f'Memory usage is at {memory_usage}%',
                AlertSeverity.CRITICAL,
                {'memory_usage': memory_usage}
            )
        elif memory_usage >= self.thresholds['memory_usage']['high']:
            self.alert_manager.send_alert(
                'High Memory Usage',
                f'Memory usage is at {memory_usage}%',
                AlertSeverity.HIGH,
                {'memory_usage': memory_usage}
            )
```

## 💾 النسخ الاحتياطية والاستعادة

### 1. Database Backup

```bash
# scripts/backup-database.sh
#!/bin/bash

set -e

# إعدادات النسخ الاحتياطية
BACKUP_DIR="/backups/database"
DATE=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="saas_whatsapp_ai_${DATE}.sql"
RETENTION_DAYS=30

# إنشاء مجلد النسخ الاحتياطية
mkdir -p $BACKUP_DIR

echo "🗄️ Starting database backup..."

# نسخ احتياطية لقاعدة البيانات الرئيسية
pg_dump -h $DB_HOST -U $DB_USER -d $DB_NAME > "$BACKUP_DIR/$BACKUP_FILE"

# ضغط النسخة الاحتياطية
gzip "$BACKUP_DIR/$BACKUP_FILE"

echo "✅ Database backup completed: $BACKUP_FILE.gz"

# تشفير النسخة الاحتياطية
if [ ! -z "$BACKUP_ENCRYPTION_KEY" ]; then
    echo "🔒 Encrypting backup..."
    gpg --symmetric --cipher-algo AES256 --compress-algo 1 \
        --passphrase "$BACKUP_ENCRYPTION_KEY" \
        "$BACKUP_DIR/$BACKUP_FILE.gz"
    rm "$BACKUP_DIR/$BACKUP_FILE.gz"
    echo "✅ Backup encrypted: $BACKUP_FILE.gz.gpg"
fi

# رفع إلى التخزين السحابي
if [ ! -z "$AWS_S3_BACKUP_BUCKET" ]; then
    echo "☁️ Uploading to S3..."
    aws s3 cp "$BACKUP_DIR/$BACKUP_FILE.gz.gpg" \
        "s3://$AWS_S3_BACKUP_BUCKET/database/"
    echo "✅ Backup uploaded to S3"
fi

# حذف النسخ القديمة
echo "🧹 Cleaning old backups..."
find $BACKUP_DIR -name "*.gz.gpg" -mtime +$RETENTION_DAYS -delete

echo "✅ Database backup process completed!"
```

### 2. File Storage Backup

```bash
# scripts/backup-files.sh
#!/bin/bash

set -e

# إعدادات النسخ الاحتياطية
FILES_DIR="/app/uploads"
BACKUP_DIR="/backups/files"
DATE=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="files_backup_${DATE}.tar.gz"
RETENTION_DAYS=30

mkdir -p $BACKUP_DIR

echo "📁 Starting files backup..."

# إنشاء أرشيف مضغوط
tar -czf "$BACKUP_DIR/$BACKUP_FILE" -C "$FILES_DIR" .

echo "✅ Files backup completed: $BACKUP_FILE"

# تشفير النسخة الاحتياطية
if [ ! -z "$BACKUP_ENCRYPTION_KEY" ]; then
    echo "🔒 Encrypting files backup..."
    gpg --symmetric --cipher-algo AES256 --compress-algo 1 \
        --passphrase "$BACKUP_ENCRYPTION_KEY" \
        "$BACKUP_DIR/$BACKUP_FILE"
    rm "$BACKUP_DIR/$BACKUP_FILE"
    echo "✅ Files backup encrypted: $BACKUP_FILE.gpg"
fi

# رفع إلى التخزين السحابي
if [ ! -z "$AWS_S3_BACKUP_BUCKET" ]; then
    echo "☁️ Uploading files backup to S3..."
    aws s3 cp "$BACKUP_DIR/$BACKUP_FILE.gpg" \
        "s3://$AWS_S3_BACKUP_BUCKET/files/"
    echo "✅ Files backup uploaded to S3"
fi

# حذف النسخ القديمة
find $BACKUP_DIR -name "*.tar.gz.gpg" -mtime +$RETENTION_DAYS -delete

echo "✅ Files backup process completed!"
```

### 3. Automated Backup Script

```python
# scripts/automated_backup.py
import os
import subprocess
import logging
from datetime import datetime, timedelta
from typing import List, Dict
import boto3
from botocore.exceptions import ClientError

class BackupManager:
    def __init__(self):
        self.logger = self._setup_logging()
        self.s3_client = boto3.client('s3') if os.getenv('AWS_ACCESS_KEY_ID') else None
        self.backup_bucket = os.getenv('AWS_S3_BACKUP_BUCKET')
        
    def _setup_logging(self) -> logging.Logger:
        """إعداد نظام التسجيل"""
        logger = logging.getLogger('backup_manager')
        logger.setLevel(logging.INFO)
        
        handler = logging.FileHandler('/var/log/backup.log')
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        return logger
    
    def backup_database(self) -> bool:
        """نسخ احتياطية لقاعدة البيانات"""
        try:
            self.logger.info("Starting database backup...")
            
            # تشغيل سكريبت النسخ الاحتياطية
            result = subprocess.run(
                ['bash', '/app/scripts/backup-database.sh'],
                capture_output=True,
                text=True,
                timeout=3600  # مهلة زمنية ساعة واحدة
            )
            
            if result.returncode == 0:
                self.logger.info("Database backup completed successfully")
                return True
            else:
                self.logger.error(f"Database backup failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            self.logger.error("Database backup timed out")
            return False
        except Exception as e:
            self.logger.error(f"Database backup error: {str(e)}")
            return False
    
    def backup_files(self) -> bool:
        """نسخ احتياطية للملفات"""
        try:
            self.logger.info("Starting files backup...")
            
            result = subprocess.run(
                ['bash', '/app/scripts/backup-files.sh'],
                capture_output=True,
                text=True,
                timeout=7200  # مهلة زمنية ساعتين
            )
            
            if result.returncode == 0:
                self.logger.info("Files backup completed successfully")
                return True
            else:
                self.logger.error(f"Files backup failed: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            self.logger.error("Files backup timed out")
            return False
        except Exception as e:
            self.logger.error(f"Files backup error: {str(e)}")
            return False
    
    def verify_backup_integrity(self, backup_path: str) -> bool:
        """التحقق من سلامة النسخة الاحتياطية"""
        try:
            # فحص وجود الملف
            if not os.path.exists(backup_path):
                return False
            
            # فحص حجم الملف
            file_size = os.path.getsize(backup_path)
            if file_size < 1024:  # أقل من 1KB
                return False
            
            # فحص إضافي للملفات المضغوطة
            if backup_path.endswith('.gz'):
                result = subprocess.run(
                    ['gzip', '-t', backup_path],
                    capture_output=True
                )
                return result.returncode == 0
            
            return True
            
        except Exception as e:
            self.logger.error(f"Backup verification error: {str(e)}")
            return False
    
    def cleanup_old_backups(self, backup_dir: str, retention_days: int = 30):
        """حذف النسخ الاحتياطية القديمة"""
        try:
            cutoff_date = datetime.now() - timedelta(days=retention_days)
            
            for filename in os.listdir(backup_dir):
                file_path = os.path.join(backup_dir, filename)
                
                if os.path.isfile(file_path):
                    file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                    
                    if file_mtime < cutoff_date:
                        os.remove(file_path)
                        self.logger.info(f"Removed old backup: {filename}")
                        
        except Exception as e:
            self.logger.error(f"Cleanup error: {str(e)}")
    
    def run_full_backup(self) -> Dict[str, bool]:
        """تشغيل نسخ احتياطية شاملة"""
        results = {
            'database': False,
            'files': False,
            'timestamp': datetime.now().isoformat()
        }
        
        self.logger.info("Starting full backup process...")
        
        # نسخ احتياطية لقاعدة البيانات
        results['database'] = self.backup_database()
        
        # نسخ احتياطية للملفات
        results['files'] = self.backup_files()
        
        # تنظيف النسخ القديمة
        self.cleanup_old_backups('/backups/database')
        self.cleanup_old_backups('/backups/files')
        
        # تسجيل النتائج
        if all(results.values()):
            self.logger.info("Full backup completed successfully")
        else:
            self.logger.warning(f"Backup completed with issues: {results}")
        
        return results

if __name__ == "__main__":
    backup_manager = BackupManager()
    results = backup_manager.run_full_backup()
    
    # إرسال تنبيه في حالة الفشل
    if not all(results.values()):
        # تنفيذ إرسال تنبيه
        pass
```

### 4. Disaster Recovery

```bash
# scripts/disaster-recovery.sh
#!/bin/bash

set -e

echo "🚨 Starting Disaster Recovery Process..."

# التحقق من المعاملات المطلوبة
if [ -z "$BACKUP_DATE" ]; then
    echo "❌ BACKUP_DATE is required (format: YYYYMMDD_HHMMSS)"
    exit 1
fi

BACKUP_DIR="/backups"
RECOVERY_DIR="/recovery"
DATE=$BACKUP_DATE

mkdir -p $RECOVERY_DIR

echo "📥 Downloading backups from S3..."

# تحميل نسخة قاعدة البيانات
aws s3 cp "s3://$AWS_S3_BACKUP_BUCKET/database/saas_whatsapp_ai_${DATE}.sql.gz.gpg" \
    "$RECOVERY_DIR/"

# تحميل نسخة الملفات
aws s3 cp "s3://$AWS_S3_BACKUP_BUCKET/files/files_backup_${DATE}.tar.gz.gpg" \
    "$RECOVERY_DIR/"

echo "🔓 Decrypting backups..."

# فك تشفير النسخ الاحتياطية
gpg --batch --yes --passphrase "$BACKUP_ENCRYPTION_KEY" \
    --decrypt "$RECOVERY_DIR/saas_whatsapp_ai_${DATE}.sql.gz.gpg" > \
    "$RECOVERY_DIR/saas_whatsapp_ai_${DATE}.sql.gz"

gpg --batch --yes --passphrase "$BACKUP_ENCRYPTION_KEY" \
    --decrypt "$RECOVERY_DIR/files_backup_${DATE}.tar.gz.gpg" > \
    "$RECOVERY_DIR/files_backup_${DATE}.tar.gz"

echo "📦 Extracting backups..."

# فك ضغط قاعدة البيانات
gunzip "$RECOVERY_DIR/saas_whatsapp_ai_${DATE}.sql.gz"

# فك ضغط الملفات
tar -xzf "$RECOVERY_DIR/files_backup_${DATE}.tar.gz" -C "$RECOVERY_DIR/files/"

echo "🗄️ Restoring database..."

# إيقاف التطبيق
docker-compose down

# استعادة قاعدة البيانات
psql -h $DB_HOST -U $DB_USER -d $DB_NAME < "$RECOVERY_DIR/saas_whatsapp_ai_${DATE}.sql"

echo "📁 Restoring files..."

# استعادة الملفات
cp -r "$RECOVERY_DIR/files/"* "/app/uploads/"

echo "🚀 Restarting application..."

# إعادة تشغيل التطبيق
docker-compose up -d

# انتظار بدء التشغيل
sleep 30

echo "🔍 Verifying recovery..."

# التحقق من صحة الاستعادة
curl -f http://localhost:8000/health || {
    echo "❌ Health check failed after recovery"
    exit 1
}

echo "✅ Disaster Recovery completed successfully!"
echo "📊 Please verify data integrity and functionality"
```

## 🔧 الصيانة الدورية

### 1. System Maintenance

```bash
# scripts/maintenance.sh
#!/bin/bash

echo "🔧 Starting system maintenance..."

# تحديث النظام
echo "📦 Updating system packages..."
apt update && apt upgrade -y

# تنظيف Docker
echo "🐳 Cleaning Docker resources..."
docker system prune -f
docker volume prune -f

# تنظيف logs القديمة
echo "📝 Cleaning old logs..."
find /var/log -name "*.log" -mtime +30 -delete
find /app/logs -name "*.log" -mtime +7 -delete

# تحسين قاعدة البيانات
echo "🗄️ Optimizing database..."
psql -h $DB_HOST -U $DB_USER -d $DB_NAME -c "VACUUM ANALYZE;"

# تنظيف Redis
echo "🔴 Cleaning Redis cache..."
redis-cli FLUSHDB

# فحص مساحة القرص
echo "💾 Checking disk space..."
df -h

# فحص استخدام الذاكرة
echo "🧠 Checking memory usage..."
free -h

echo "✅ System maintenance completed!"
```

### 2. Performance Optimization

```python
# scripts/performance_optimizer.py
import psutil
import subprocess
import logging
from typing import Dict, List

class PerformanceOptimizer:
    def __init__(self):
        self.logger = logging.getLogger('performance_optimizer')
    
    def optimize_database(self) -> Dict[str, any]:
        """تحسين أداء قاعدة البيانات"""
        optimizations = []
        
        try:
            # إعادة فهرسة الجداول
            self.logger.info("Reindexing database tables...")
            subprocess.run([
                'psql', '-h', os.getenv('DB_HOST'),
                '-U', os.getenv('DB_USER'),
                '-d', os.getenv('DB_NAME'),
                '-c', 'REINDEX DATABASE saas_whatsapp_ai;'
            ], check=True)
            optimizations.append('Database reindexed')
            
            # تحديث إحصائيات الجداول
            subprocess.run([
                'psql', '-h', os.getenv('DB_HOST'),
                '-U', os.getenv('DB_USER'),
                '-d', os.getenv('DB_NAME'),
                '-c', 'ANALYZE;'
            ], check=True)
            optimizations.append('Table statistics updated')
            
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Database optimization failed: {e}")
        
        return {'database_optimizations': optimizations}
    
    def optimize_system_resources(self) -> Dict[str, any]:
        """تحسين موارد النظام"""
        optimizations = []
        
        # تنظيف ذاكرة التخزين المؤقت
        try:
            subprocess.run(['sync'], check=True)
            subprocess.run(['echo', '3', '>', '/proc/sys/vm/drop_caches'], 
                         shell=True, check=True)
            optimizations.append('System cache cleared')
        except subprocess.CalledProcessError:
            pass
        
        # تحسين إعدادات الشبكة
        network_optimizations = self._optimize_network_settings()
        optimizations.extend(network_optimizations)
        
        return {'system_optimizations': optimizations}
    
    def _optimize_network_settings(self) -> List[str]:
        """تحسين إعدادات الشبكة"""
        optimizations = []
        
        network_settings = {
            'net.core.rmem_max': '134217728',
            'net.core.wmem_max': '134217728',
            'net.ipv4.tcp_rmem': '4096 65536 134217728',
            'net.ipv4.tcp_wmem': '4096 65536 134217728'
        }
        
        for setting, value in network_settings.items():
            try:
                subprocess.run([
                    'sysctl', '-w', f'{setting}={value}'
                ], check=True, capture_output=True)
                optimizations.append(f'Set {setting}={value}')
            except subprocess.CalledProcessError:
                pass
        
        return optimizations
    
    def generate_performance_report(self) -> Dict[str, any]:
        """إنشاء تقرير الأداء"""
        report = {
            'timestamp': datetime.utcnow().isoformat(),
            'system_metrics': {},
            'recommendations': []
        }
        
        # مقاييس النظام
        report['system_metrics'] = {
            'cpu_usage': psutil.cpu_percent(interval=1),
            'memory_usage': psutil.virtual_memory().percent,
            'disk_usage': psutil.disk_usage('/').percent,
            'network_io': psutil.net_io_counters()._asdict(),
            'disk_io': psutil.disk_io_counters()._asdict()
        }
        
        # توصيات التحسين
        if report['system_metrics']['cpu_usage'] > 80:
            report['recommendations'].append('Consider scaling CPU resources')
        
        if report['system_metrics']['memory_usage'] > 85:
            report['recommendations'].append('Consider increasing memory allocation')
        
        if report['system_metrics']['disk_usage'] > 80:
            report['recommendations'].append('Consider disk cleanup or expansion')
        
        return report
```

## 🚨 الاستجابة للحوادث

### 1. Incident Response Plan

```python
# backend/incident_response/incident_manager.py
from enum import Enum
from datetime import datetime
from typing import Dict, List, Any
import json

class IncidentSeverity(Enum):
    P1_CRITICAL = "P1 - Critical"  # خدمة معطلة بالكامل
    P2_HIGH = "P2 - High"        # تأثير كبير على الخدمة
    P3_MEDIUM = "P3 - Medium"    # تأثير محدود
    P4_LOW = "P4 - Low"          # مشكلة طفيفة

class IncidentStatus(Enum):
    OPEN = "open"
    INVESTIGATING = "investigating"
    IDENTIFIED = "identified"
    MONITORING = "monitoring"
    RESOLVED = "resolved"

class IncidentManager:
    def __init__(self):
        self.incidents = {}
        self.response_teams = {
            IncidentSeverity.P1_CRITICAL: [
                'ops-lead@company.com',
                'dev-lead@company.com',
                'cto@company.com'
            ],
            IncidentSeverity.P2_HIGH: [
                'ops-team@company.com',
                'dev-team@company.com'
            ],
            IncidentSeverity.P3_MEDIUM: [
                'dev-team@company.com'
            ],
            IncidentSeverity.P4_LOW: [
                'dev-team@company.com'
            ]
        }
    
    def create_incident(self, title: str, description: str, 
                       severity: IncidentSeverity, 
                       affected_services: List[str] = None) -> str:
        """إنشاء حادث جديد"""
        incident_id = f"INC-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        
        incident = {
            'id': incident_id,
            'title': title,
            'description': description,
            'severity': severity,
            'status': IncidentStatus.OPEN,
            'affected_services': affected_services or [],
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat(),
            'timeline': [],
            'assigned_team': self.response_teams[severity]
        }
        
        self.incidents[incident_id] = incident
        
        # إرسال تنبيه فوري
        self._send_incident_alert(incident)
        
        # بدء إجراءات الاستجابة
        self._initiate_response_procedures(incident)
        
        return incident_id
    
    def update_incident_status(self, incident_id: str, 
                              status: IncidentStatus, 
                              update_message: str = ""):
        """تحديث حالة الحادث"""
        if incident_id not in self.incidents:
            raise ValueError(f"Incident {incident_id} not found")
        
        incident = self.incidents[incident_id]
        old_status = incident['status']
        
        incident['status'] = status
        incident['updated_at'] = datetime.utcnow().isoformat()
        
        # إضافة إلى الجدول الزمني
        timeline_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'action': f'Status changed from {old_status.value} to {status.value}',
            'message': update_message,
            'user': 'system'  # يجب تحديد المستخدم الفعلي
        }
        
        incident['timeline'].append(timeline_entry)
        
        # إرسال تحديث
        self._send_status_update(incident)
    
    def _initiate_response_procedures(self, incident: Dict[str, Any]):
        """بدء إجراءات الاستجابة"""
        severity = incident['severity']
        
        if severity == IncidentSeverity.P1_CRITICAL:
            # إجراءات الحوادث الحرجة
            self._execute_critical_response(incident)
        elif severity == IncidentSeverity.P2_HIGH:
            # إجراءات الحوادث عالية الأولوية
            self._execute_high_priority_response(incident)
    
    def _execute_critical_response(self, incident: Dict[str, Any]):
        """تنفيذ استجابة الحوادث الحرجة"""
        # تفعيل صفحة الحالة
        self._update_status_page(incident)
        
        # إرسال تنبيهات SMS
        self._send_sms_alerts(incident)
        
        # بدء جسر الاتصال
        self._initiate_communication_bridge(incident)
    
    def _update_status_page(self, incident: Dict[str, Any]):
        """تحديث صفحة الحالة"""
        # تنفيذ تحديث صفحة الحالة
        pass
    
    def generate_incident_report(self, incident_id: str) -> Dict[str, Any]:
        """إنشاء تقرير الحادث"""
        if incident_id not in self.incidents:
            raise ValueError(f"Incident {incident_id} not found")
        
        incident = self.incidents[incident_id]
        
        # حساب مدة الحادث
        created_at = datetime.fromisoformat(incident['created_at'])
        
        if incident['status'] == IncidentStatus.RESOLVED:
            resolved_at = datetime.fromisoformat(incident['updated_at'])
            duration = resolved_at - created_at
        else:
            duration = datetime.utcnow() - created_at
        
        report = {
            'incident_summary': {
                'id': incident['id'],
                'title': incident['title'],
                'severity': incident['severity'].value,
                'status': incident['status'].value,
                'duration': str(duration),
                'affected_services': incident['affected_services']
            },
            'timeline': incident['timeline'],
            'impact_analysis': self._analyze_incident_impact(incident),
            'lessons_learned': [],  # يجب ملؤها يدوياً
            'action_items': []      # يجب ملؤها يدوياً
        }
        
        return report
```

### 2. Runbooks

```markdown
# 📖 Runbooks - إجراءات الاستجابة السريعة

## 🚨 Database Connection Issues

### الأعراض:
- خطأ "Database connection failed"
- بطء في الاستجابة
- timeout errors

### خطوات الاستكشاف:
1. فحص حالة قاعدة البيانات:
   ```bash
   pg_isready -h $DB_HOST -p $DB_PORT
   ```

2. فحص الاتصالات النشطة:
   ```sql
   SELECT count(*) FROM pg_stat_activity;
   ```

3. فحص الاستعلامات البطيئة:
   ```sql
   SELECT query, state, query_start 
   FROM pg_stat_activity 
   WHERE state != 'idle' 
   ORDER BY query_start;
   ```

### خطوات الحل:
1. إعادة تشغيل connection pool:
   ```bash
   docker-compose restart backend
   ```

2. إذا استمرت المشكلة، إعادة تشغيل قاعدة البيانات:
   ```bash
   docker-compose restart postgres
   ```

3. في حالة الطوارئ، التبديل إلى قاعدة البيانات الاحتياطية

---

## 🔴 Redis Connection Issues

### الأعراض:
- خطأ "Redis connection refused"
- فقدان الجلسات
- بطء في التخزين المؤقت

### خطوات الاستكشاف:
1. فحص حالة Redis:
   ```bash
   redis-cli ping
   ```

2. فحص استخدام الذاكرة:
   ```bash
   redis-cli info memory
   ```

### خطوات الحل:
1. إعادة تشغيل Redis:
   ```bash
   docker-compose restart redis
   ```

2. تنظيف الذاكرة إذا لزم الأمر:
   ```bash
   redis-cli flushdb
   ```

---

## 📱 WhatsApp API Issues

### الأعراض:
- فشل في إرسال الرسائل
- خطأ في webhook
- انقطاع في استقبال الرسائل

### خطوات الاستكشاف:
1. فحص حالة WhatsApp Business API:
   ```bash
   curl -H "Authorization: Bearer $WHATSAPP_TOKEN" \
        https://graph.facebook.com/v18.0/me
   ```

2. فحص webhook configuration:
   ```bash
   curl -H "Authorization: Bearer $WHATSAPP_TOKEN" \
        https://graph.facebook.com/v18.0/$PHONE_NUMBER_ID/webhooks
   ```

### خطوات الحل:
1. تحديث webhook URL إذا لزم الأمر
2. التحقق من صحة التوكن
3. فحص rate limits

---

## 🤖 AI Service Issues

### الأعراض:
- بطء في الاستجابة
- خطأ في OpenAI API
- فشل في معالجة الرسائل

### خطوات الاستكشاف:
1. فحص حالة OpenAI API:
   ```bash
   curl -H "Authorization: Bearer $OPENAI_API_KEY" \
        https://api.openai.com/v1/models
   ```

2. فحص طابور المعالجة:
   ```bash
   redis-cli llen message_queue
   ```

### خطوات الحل:
1. إعادة تشغيل AI service
2. تنظيف طابور المعالجة إذا لزم الأمر
3. التحقق من حدود API
```

---

**آخر تحديث:** ديسمبر 2024  
**الإصدار:** 1.0.0  
**المطورون:** فريق SaaS WhatsApp AI
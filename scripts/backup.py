#!/usr/bin/env python3
"""
نظام النسخ الاحتياطي الشامل للمشروع
Backup System for SaaS WhatsApp AI Platform
"""

import os
import sys
import json
import boto3
import logging
import datetime
import subprocess
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass
from concurrent.futures import ThreadPoolExecutor, as_completed

# إعداد التسجيل
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('backup.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class BackupConfig:
    """إعدادات النسخ الاحتياطي"""
    database_url: str
    redis_url: str
    s3_bucket: str
    s3_region: str
    backup_retention_days: int = 30
    encryption_key: Optional[str] = None
    notification_webhook: Optional[str] = None

class DatabaseBackup:
    """نسخ احتياطي لقاعدة البيانات"""
    
    def __init__(self, config: BackupConfig):
        self.config = config
        self.timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    
    def backup_postgresql(self) -> str:
        """إنشاء نسخة احتياطية من PostgreSQL"""
        try:
            backup_filename = f"postgres_backup_{self.timestamp}.sql"
            backup_path = f"/tmp/{backup_filename}"
            
            # استخراج معلومات الاتصال من URL
            db_parts = self.config.database_url.replace('postgresql://', '').split('@')
            user_pass = db_parts[0].split(':')
            host_db = db_parts[1].split('/')
            
            username = user_pass[0]
            password = user_pass[1]
            host = host_db[0].split(':')[0]
            port = host_db[0].split(':')[1] if ':' in host_db[0] else '5432'
            database = host_db[1]
            
            # تنفيذ pg_dump
            env = os.environ.copy()
            env['PGPASSWORD'] = password
            
            cmd = [
                'pg_dump',
                '-h', host,
                '-p', port,
                '-U', username,
                '-d', database,
                '--verbose',
                '--no-password',
                '--format=custom',
                '--compress=9',
                '--file', backup_path
            ]
            
            result = subprocess.run(cmd, env=env, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise Exception(f"pg_dump failed: {result.stderr}")
            
            logger.info(f"Database backup created: {backup_path}")
            return backup_path
            
        except Exception as e:
            logger.error(f"Database backup failed: {str(e)}")
            raise
    
    def backup_redis(self) -> str:
        """إنشاء نسخة احتياطية من Redis"""
        try:
            import redis
            
            backup_filename = f"redis_backup_{self.timestamp}.rdb"
            backup_path = f"/tmp/{backup_filename}"
            
            # الاتصال بـ Redis
            r = redis.from_url(self.config.redis_url)
            
            # تنفيذ BGSAVE
            r.bgsave()
            
            # انتظار انتهاء العملية
            import time
            while r.lastsave() == r.lastsave():
                time.sleep(1)
            
            # نسخ ملف RDB
            redis_data_dir = r.config_get('dir')['dir']
            redis_dbfilename = r.config_get('dbfilename')['dbfilename']
            source_path = os.path.join(redis_data_dir, redis_dbfilename)
            
            subprocess.run(['cp', source_path, backup_path], check=True)
            
            logger.info(f"Redis backup created: {backup_path}")
            return backup_path
            
        except Exception as e:
            logger.error(f"Redis backup failed: {str(e)}")
            raise

class FileBackup:
    """نسخ احتياطي للملفات"""
    
    def __init__(self, config: BackupConfig):
        self.config = config
        self.timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    
    def backup_application_files(self) -> str:
        """نسخ احتياطي لملفات التطبيق"""
        try:
            backup_filename = f"app_files_{self.timestamp}.tar.gz"
            backup_path = f"/tmp/{backup_filename}"
            
            # قائمة المجلدات المهمة
            important_dirs = [
                'backend/app',
                'packages/frontend/src',
                'packages/gateway/src',
                'packages/ai-services/src',
                'nginx',
                'monitoring',
                'scripts',
                'docker-compose.yml',
                '.env.example',
                'requirements.txt'
            ]
            
            # إنشاء أرشيف مضغوط
            cmd = ['tar', '-czf', backup_path] + important_dirs
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise Exception(f"File backup failed: {result.stderr}")
            
            logger.info(f"Application files backup created: {backup_path}")
            return backup_path
            
        except Exception as e:
            logger.error(f"File backup failed: {str(e)}")
            raise
    
    def backup_user_uploads(self) -> str:
        """نسخ احتياطي لملفات المستخدمين"""
        try:
            backup_filename = f"user_uploads_{self.timestamp}.tar.gz"
            backup_path = f"/tmp/{backup_filename}"
            
            uploads_dir = 'uploads'
            if os.path.exists(uploads_dir):
                cmd = ['tar', '-czf', backup_path, uploads_dir]
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                if result.returncode != 0:
                    raise Exception(f"User uploads backup failed: {result.stderr}")
                
                logger.info(f"User uploads backup created: {backup_path}")
                return backup_path
            else:
                logger.warning("No uploads directory found")
                return None
                
        except Exception as e:
            logger.error(f"User uploads backup failed: {str(e)}")
            raise

class CloudStorage:
    """تخزين النسخ الاحتياطية في السحابة"""
    
    def __init__(self, config: BackupConfig):
        self.config = config
        self.s3_client = boto3.client(
            's3',
            region_name=config.s3_region,
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
        )
    
    def upload_to_s3(self, local_path: str, s3_key: str) -> bool:
        """رفع ملف إلى S3"""
        try:
            # تشفير الملف إذا كان مطلوباً
            if self.config.encryption_key:
                encrypted_path = self._encrypt_file(local_path)
                local_path = encrypted_path
            
            # رفع الملف
            self.s3_client.upload_file(
                local_path,
                self.config.s3_bucket,
                s3_key,
                ExtraArgs={
                    'ServerSideEncryption': 'AES256',
                    'Metadata': {
                        'backup_date': datetime.datetime.now().isoformat(),
                        'backup_type': 'automated'
                    }
                }
            )
            
            logger.info(f"File uploaded to S3: s3://{self.config.s3_bucket}/{s3_key}")
            return True
            
        except Exception as e:
            logger.error(f"S3 upload failed: {str(e)}")
            return False
    
    def _encrypt_file(self, file_path: str) -> str:
        """تشفير الملف"""
        try:
            from cryptography.fernet import Fernet
            
            # إنشاء مفتاح التشفير
            key = self.config.encryption_key.encode()
            fernet = Fernet(key)
            
            # قراءة وتشفير الملف
            with open(file_path, 'rb') as file:
                file_data = file.read()
            
            encrypted_data = fernet.encrypt(file_data)
            
            # حفظ الملف المشفر
            encrypted_path = f"{file_path}.encrypted"
            with open(encrypted_path, 'wb') as encrypted_file:
                encrypted_file.write(encrypted_data)
            
            return encrypted_path
            
        except Exception as e:
            logger.error(f"File encryption failed: {str(e)}")
            raise
    
    def cleanup_old_backups(self):
        """حذف النسخ الاحتياطية القديمة"""
        try:
            cutoff_date = datetime.datetime.now() - datetime.timedelta(
                days=self.config.backup_retention_days
            )
            
            # قائمة الكائنات في S3
            response = self.s3_client.list_objects_v2(
                Bucket=self.config.s3_bucket,
                Prefix='backups/'
            )
            
            if 'Contents' in response:
                for obj in response['Contents']:
                    if obj['LastModified'].replace(tzinfo=None) < cutoff_date:
                        self.s3_client.delete_object(
                            Bucket=self.config.s3_bucket,
                            Key=obj['Key']
                        )
                        logger.info(f"Deleted old backup: {obj['Key']}")
            
        except Exception as e:
            logger.error(f"Cleanup failed: {str(e)}")

class BackupManager:
    """مدير النسخ الاحتياطي الرئيسي"""
    
    def __init__(self, config: BackupConfig):
        self.config = config
        self.db_backup = DatabaseBackup(config)
        self.file_backup = FileBackup(config)
        self.cloud_storage = CloudStorage(config)
        self.backup_manifest = {
            'timestamp': datetime.datetime.now().isoformat(),
            'files': [],
            'status': 'started'
        }
    
    def run_full_backup(self) -> Dict:
        """تنفيذ نسخة احتياطية كاملة"""
        try:
            logger.info("Starting full backup process")
            
            backup_tasks = [
                ('database', self.db_backup.backup_postgresql),
                ('redis', self.db_backup.backup_redis),
                ('app_files', self.file_backup.backup_application_files),
                ('user_uploads', self.file_backup.backup_user_uploads)
            ]
            
            # تنفيذ النسخ الاحتياطي بالتوازي
            with ThreadPoolExecutor(max_workers=4) as executor:
                future_to_task = {
                    executor.submit(task_func): task_name 
                    for task_name, task_func in backup_tasks
                }
                
                for future in as_completed(future_to_task):
                    task_name = future_to_task[future]
                    try:
                        backup_path = future.result()
                        if backup_path:
                            # رفع إلى S3
                            s3_key = f"backups/{task_name}/{os.path.basename(backup_path)}"
                            if self.cloud_storage.upload_to_s3(backup_path, s3_key):
                                self.backup_manifest['files'].append({
                                    'type': task_name,
                                    'local_path': backup_path,
                                    's3_key': s3_key,
                                    'size': os.path.getsize(backup_path)
                                })
                            
                            # حذف الملف المحلي
                            os.remove(backup_path)
                            
                    except Exception as e:
                        logger.error(f"Task {task_name} failed: {str(e)}")
                        self.backup_manifest['errors'] = self.backup_manifest.get('errors', [])
                        self.backup_manifest['errors'].append({
                            'task': task_name,
                            'error': str(e)
                        })
            
            # تنظيف النسخ القديمة
            self.cloud_storage.cleanup_old_backups()
            
            # حفظ manifest
            self.backup_manifest['status'] = 'completed'
            self._save_manifest()
            
            # إرسال إشعار
            self._send_notification()
            
            logger.info("Full backup process completed")
            return self.backup_manifest
            
        except Exception as e:
            logger.error(f"Backup process failed: {str(e)}")
            self.backup_manifest['status'] = 'failed'
            self.backup_manifest['error'] = str(e)
            return self.backup_manifest
    
    def _save_manifest(self):
        """حفظ manifest النسخة الاحتياطية"""
        try:
            manifest_filename = f"backup_manifest_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            manifest_path = f"/tmp/{manifest_filename}"
            
            with open(manifest_path, 'w') as f:
                json.dump(self.backup_manifest, f, indent=2)
            
            # رفع manifest إلى S3
            s3_key = f"manifests/{manifest_filename}"
            self.cloud_storage.upload_to_s3(manifest_path, s3_key)
            
            os.remove(manifest_path)
            
        except Exception as e:
            logger.error(f"Failed to save manifest: {str(e)}")
    
    def _send_notification(self):
        """إرسال إشعار بحالة النسخة الاحتياطية"""
        if not self.config.notification_webhook:
            return
        
        try:
            import requests
            
            status = self.backup_manifest['status']
            files_count = len(self.backup_manifest['files'])
            errors_count = len(self.backup_manifest.get('errors', []))
            
            message = {
                'text': f"Backup Status: {status}\n"
                       f"Files backed up: {files_count}\n"
                       f"Errors: {errors_count}\n"
                       f"Timestamp: {self.backup_manifest['timestamp']}"
            }
            
            requests.post(self.config.notification_webhook, json=message)
            
        except Exception as e:
            logger.error(f"Failed to send notification: {str(e)}")

def main():
    """الدالة الرئيسية"""
    # قراءة الإعدادات من متغيرات البيئة
    config = BackupConfig(
        database_url=os.getenv('DATABASE_URL', 'postgresql://user:pass@localhost/db'),
        redis_url=os.getenv('REDIS_URL', 'redis://localhost:6379'),
        s3_bucket=os.getenv('BACKUP_S3_BUCKET', 'my-app-backups'),
        s3_region=os.getenv('AWS_REGION', 'us-east-1'),
        backup_retention_days=int(os.getenv('BACKUP_RETENTION_DAYS', '30')),
        encryption_key=os.getenv('BACKUP_ENCRYPTION_KEY'),
        notification_webhook=os.getenv('BACKUP_NOTIFICATION_WEBHOOK')
    )
    
    # تنفيذ النسخة الاحتياطية
    backup_manager = BackupManager(config)
    result = backup_manager.run_full_backup()
    
    # طباعة النتيجة
    print(json.dumps(result, indent=2))
    
    # إنهاء البرنامج بحالة الخطأ إذا فشلت العملية
    if result['status'] == 'failed':
        sys.exit(1)

if __name__ == '__main__':
    main()
#!/usr/bin/env python3
"""
نظام استعادة النسخ الاحتياطية
Restore System for SaaS WhatsApp AI Platform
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

# إعداد التسجيل
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('restore.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class RestoreConfig:
    """إعدادات الاستعادة"""
    database_url: str
    redis_url: str
    s3_bucket: str
    s3_region: str
    backup_date: Optional[str] = None
    encryption_key: Optional[str] = None
    restore_path: str = '/tmp/restore'

class BackupDownloader:
    """تحميل النسخ الاحتياطية من السحابة"""
    
    def __init__(self, config: RestoreConfig):
        self.config = config
        self.s3_client = boto3.client(
            's3',
            region_name=config.s3_region,
            aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
            aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY')
        )
        
        # إنشاء مجلد الاستعادة
        os.makedirs(config.restore_path, exist_ok=True)
    
    def list_available_backups(self) -> List[Dict]:
        """قائمة النسخ الاحتياطية المتاحة"""
        try:
            backups = []
            
            # البحث عن manifests
            response = self.s3_client.list_objects_v2(
                Bucket=self.config.s3_bucket,
                Prefix='manifests/'
            )
            
            if 'Contents' in response:
                for obj in response['Contents']:
                    if obj['Key'].endswith('.json'):
                        # تحميل manifest
                        manifest_obj = self.s3_client.get_object(
                            Bucket=self.config.s3_bucket,
                            Key=obj['Key']
                        )
                        manifest_data = json.loads(manifest_obj['Body'].read())
                        
                        backups.append({
                            'date': manifest_data['timestamp'],
                            'status': manifest_data['status'],
                            'files_count': len(manifest_data['files']),
                            'manifest_key': obj['Key'],
                            'size': obj['Size']
                        })
            
            # ترتيب حسب التاريخ
            backups.sort(key=lambda x: x['date'], reverse=True)
            return backups
            
        except Exception as e:
            logger.error(f"Failed to list backups: {str(e)}")
            return []
    
    def download_backup_manifest(self, manifest_key: str) -> Dict:
        """تحميل manifest النسخة الاحتياطية"""
        try:
            response = self.s3_client.get_object(
                Bucket=self.config.s3_bucket,
                Key=manifest_key
            )
            
            manifest_data = json.loads(response['Body'].read())
            logger.info(f"Downloaded manifest: {manifest_key}")
            return manifest_data
            
        except Exception as e:
            logger.error(f"Failed to download manifest: {str(e)}")
            raise
    
    def download_backup_file(self, s3_key: str, local_path: str) -> bool:
        """تحميل ملف نسخة احتياطية"""
        try:
            self.s3_client.download_file(
                self.config.s3_bucket,
                s3_key,
                local_path
            )
            
            # فك التشفير إذا كان مطلوباً
            if self.config.encryption_key and local_path.endswith('.encrypted'):
                decrypted_path = self._decrypt_file(local_path)
                os.remove(local_path)  # حذف الملف المشفر
                os.rename(decrypted_path, local_path.replace('.encrypted', ''))
            
            logger.info(f"Downloaded backup file: {s3_key}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to download backup file {s3_key}: {str(e)}")
            return False
    
    def _decrypt_file(self, encrypted_path: str) -> str:
        """فك تشفير الملف"""
        try:
            from cryptography.fernet import Fernet
            
            # إنشاء مفتاح فك التشفير
            key = self.config.encryption_key.encode()
            fernet = Fernet(key)
            
            # قراءة وفك تشفير الملف
            with open(encrypted_path, 'rb') as encrypted_file:
                encrypted_data = encrypted_file.read()
            
            decrypted_data = fernet.decrypt(encrypted_data)
            
            # حفظ الملف المفكوك التشفير
            decrypted_path = encrypted_path.replace('.encrypted', '.decrypted')
            with open(decrypted_path, 'wb') as decrypted_file:
                decrypted_file.write(decrypted_data)
            
            return decrypted_path
            
        except Exception as e:
            logger.error(f"File decryption failed: {str(e)}")
            raise

class DatabaseRestore:
    """استعادة قواعد البيانات"""
    
    def __init__(self, config: RestoreConfig):
        self.config = config
    
    def restore_postgresql(self, backup_file: str) -> bool:
        """استعادة PostgreSQL من النسخة الاحتياطية"""
        try:
            # استخراج معلومات الاتصال من URL
            db_parts = self.config.database_url.replace('postgresql://', '').split('@')
            user_pass = db_parts[0].split(':')
            host_db = db_parts[1].split('/')
            
            username = user_pass[0]
            password = user_pass[1]
            host = host_db[0].split(':')[0]
            port = host_db[0].split(':')[1] if ':' in host_db[0] else '5432'
            database = host_db[1]
            
            # إنشاء قاعدة بيانات جديدة للاستعادة
            restore_db = f"{database}_restore_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
            
            env = os.environ.copy()
            env['PGPASSWORD'] = password
            
            # إنشاء قاعدة البيانات
            create_cmd = [
                'createdb',
                '-h', host,
                '-p', port,
                '-U', username,
                restore_db
            ]
            
            result = subprocess.run(create_cmd, env=env, capture_output=True, text=True)
            if result.returncode != 0:
                raise Exception(f"Failed to create restore database: {result.stderr}")
            
            # استعادة البيانات
            restore_cmd = [
                'pg_restore',
                '-h', host,
                '-p', port,
                '-U', username,
                '-d', restore_db,
                '--verbose',
                '--no-password',
                '--clean',
                '--if-exists',
                backup_file
            ]
            
            result = subprocess.run(restore_cmd, env=env, capture_output=True, text=True)
            if result.returncode != 0:
                logger.warning(f"pg_restore warnings: {result.stderr}")
            
            logger.info(f"Database restored to: {restore_db}")
            return True
            
        except Exception as e:
            logger.error(f"Database restore failed: {str(e)}")
            return False
    
    def restore_redis(self, backup_file: str) -> bool:
        """استعادة Redis من النسخة الاحتياطية"""
        try:
            import redis
            
            # الاتصال بـ Redis
            r = redis.from_url(self.config.redis_url)
            
            # إيقاف Redis مؤقتاً
            r.shutdown(nosave=True)
            
            # نسخ ملف RDB
            redis_data_dir = '/var/lib/redis'  # المسار الافتراضي
            redis_dbfilename = 'dump.rdb'
            target_path = os.path.join(redis_data_dir, redis_dbfilename)
            
            subprocess.run(['cp', backup_file, target_path], check=True)
            
            # إعادة تشغيل Redis
            subprocess.run(['systemctl', 'start', 'redis'], check=True)
            
            logger.info("Redis restored successfully")
            return True
            
        except Exception as e:
            logger.error(f"Redis restore failed: {str(e)}")
            return False

class FileRestore:
    """استعادة الملفات"""
    
    def __init__(self, config: RestoreConfig):
        self.config = config
    
    def restore_application_files(self, backup_file: str, target_dir: str = '.') -> bool:
        """استعادة ملفات التطبيق"""
        try:
            # إنشاء مجلد مؤقت للاستعادة
            restore_dir = os.path.join(self.config.restore_path, 'app_files')
            os.makedirs(restore_dir, exist_ok=True)
            
            # استخراج الأرشيف
            cmd = ['tar', '-xzf', backup_file, '-C', restore_dir]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise Exception(f"Failed to extract app files: {result.stderr}")
            
            logger.info(f"Application files restored to: {restore_dir}")
            return True
            
        except Exception as e:
            logger.error(f"Application files restore failed: {str(e)}")
            return False
    
    def restore_user_uploads(self, backup_file: str, target_dir: str = 'uploads') -> bool:
        """استعادة ملفات المستخدمين"""
        try:
            # إنشاء مجلد الرفع
            os.makedirs(target_dir, exist_ok=True)
            
            # استخراج الأرشيف
            cmd = ['tar', '-xzf', backup_file, '-C', '.']
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                raise Exception(f"Failed to extract user uploads: {result.stderr}")
            
            logger.info(f"User uploads restored to: {target_dir}")
            return True
            
        except Exception as e:
            logger.error(f"User uploads restore failed: {str(e)}")
            return False

class RestoreManager:
    """مدير الاستعادة الرئيسي"""
    
    def __init__(self, config: RestoreConfig):
        self.config = config
        self.downloader = BackupDownloader(config)
        self.db_restore = DatabaseRestore(config)
        self.file_restore = FileRestore(config)
    
    def list_backups(self) -> List[Dict]:
        """عرض قائمة النسخ الاحتياطية المتاحة"""
        return self.downloader.list_available_backups()
    
    def restore_from_backup(self, backup_date: str = None) -> Dict:
        """استعادة من نسخة احتياطية محددة"""
        try:
            logger.info("Starting restore process")
            
            # العثور على النسخة الاحتياطية المطلوبة
            backups = self.list_backups()
            if not backups:
                raise Exception("No backups found")
            
            # اختيار النسخة الاحتياطية
            selected_backup = None
            if backup_date:
                for backup in backups:
                    if backup_date in backup['date']:
                        selected_backup = backup
                        break
            else:
                selected_backup = backups[0]  # أحدث نسخة
            
            if not selected_backup:
                raise Exception(f"Backup not found for date: {backup_date}")
            
            logger.info(f"Selected backup: {selected_backup['date']}")
            
            # تحميل manifest
            manifest = self.downloader.download_backup_manifest(
                selected_backup['manifest_key']
            )
            
            restore_results = {
                'timestamp': datetime.datetime.now().isoformat(),
                'backup_date': selected_backup['date'],
                'restored_files': [],
                'errors': []
            }
            
            # استعادة كل ملف
            for file_info in manifest['files']:
                try:
                    file_type = file_info['type']
                    s3_key = file_info['s3_key']
                    local_filename = os.path.basename(s3_key)
                    local_path = os.path.join(self.config.restore_path, local_filename)
                    
                    # تحميل الملف
                    if self.downloader.download_backup_file(s3_key, local_path):
                        # استعادة حسب النوع
                        success = False
                        if file_type == 'database':
                            success = self.db_restore.restore_postgresql(local_path)
                        elif file_type == 'redis':
                            success = self.db_restore.restore_redis(local_path)
                        elif file_type == 'app_files':
                            success = self.file_restore.restore_application_files(local_path)
                        elif file_type == 'user_uploads':
                            success = self.file_restore.restore_user_uploads(local_path)
                        
                        if success:
                            restore_results['restored_files'].append({
                                'type': file_type,
                                'file': local_filename,
                                'status': 'success'
                            })
                        else:
                            restore_results['errors'].append({
                                'type': file_type,
                                'file': local_filename,
                                'error': 'Restore failed'
                            })
                        
                        # حذف الملف المحلي
                        os.remove(local_path)
                    
                except Exception as e:
                    logger.error(f"Failed to restore {file_info['type']}: {str(e)}")
                    restore_results['errors'].append({
                        'type': file_info['type'],
                        'error': str(e)
                    })
            
            # تحديد حالة الاستعادة
            if restore_results['errors']:
                restore_results['status'] = 'partial'
            else:
                restore_results['status'] = 'success'
            
            logger.info("Restore process completed")
            return restore_results
            
        except Exception as e:
            logger.error(f"Restore process failed: {str(e)}")
            return {
                'timestamp': datetime.datetime.now().isoformat(),
                'status': 'failed',
                'error': str(e)
            }
    
    def verify_restore(self) -> Dict:
        """التحقق من صحة الاستعادة"""
        try:
            verification_results = {
                'timestamp': datetime.datetime.now().isoformat(),
                'checks': []
            }
            
            # فحص قاعدة البيانات
            try:
                import psycopg2
                conn = psycopg2.connect(self.config.database_url)
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM users")
                user_count = cursor.fetchone()[0]
                conn.close()
                
                verification_results['checks'].append({
                    'component': 'database',
                    'status': 'ok',
                    'details': f'Users table has {user_count} records'
                })
            except Exception as e:
                verification_results['checks'].append({
                    'component': 'database',
                    'status': 'error',
                    'error': str(e)
                })
            
            # فحص Redis
            try:
                import redis
                r = redis.from_url(self.config.redis_url)
                info = r.info()
                
                verification_results['checks'].append({
                    'component': 'redis',
                    'status': 'ok',
                    'details': f'Redis version: {info["redis_version"]}'
                })
            except Exception as e:
                verification_results['checks'].append({
                    'component': 'redis',
                    'status': 'error',
                    'error': str(e)
                })
            
            # فحص الملفات
            important_files = [
                'backend/app/main.py',
                'packages/frontend/package.json',
                'docker-compose.yml'
            ]
            
            for file_path in important_files:
                if os.path.exists(file_path):
                    verification_results['checks'].append({
                        'component': 'files',
                        'status': 'ok',
                        'details': f'File exists: {file_path}'
                    })
                else:
                    verification_results['checks'].append({
                        'component': 'files',
                        'status': 'warning',
                        'details': f'File missing: {file_path}'
                    })
            
            return verification_results
            
        except Exception as e:
            logger.error(f"Verification failed: {str(e)}")
            return {
                'timestamp': datetime.datetime.now().isoformat(),
                'status': 'failed',
                'error': str(e)
            }

def main():
    """الدالة الرئيسية"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Restore system for SaaS WhatsApp AI')
    parser.add_argument('--list', action='store_true', help='List available backups')
    parser.add_argument('--restore', type=str, help='Restore from backup (date)')
    parser.add_argument('--verify', action='store_true', help='Verify restore')
    
    args = parser.parse_args()
    
    # قراءة الإعدادات من متغيرات البيئة
    config = RestoreConfig(
        database_url=os.getenv('DATABASE_URL', 'postgresql://user:pass@localhost/db'),
        redis_url=os.getenv('REDIS_URL', 'redis://localhost:6379'),
        s3_bucket=os.getenv('BACKUP_S3_BUCKET', 'my-app-backups'),
        s3_region=os.getenv('AWS_REGION', 'us-east-1'),
        encryption_key=os.getenv('BACKUP_ENCRYPTION_KEY'),
        restore_path=os.getenv('RESTORE_PATH', '/tmp/restore')
    )
    
    restore_manager = RestoreManager(config)
    
    if args.list:
        # عرض قائمة النسخ الاحتياطية
        backups = restore_manager.list_backups()
        print("Available backups:")
        for backup in backups:
            print(f"  Date: {backup['date']}")
            print(f"  Status: {backup['status']}")
            print(f"  Files: {backup['files_count']}")
            print("  ---")
    
    elif args.restore:
        # استعادة من نسخة احتياطية
        result = restore_manager.restore_from_backup(args.restore)
        print(json.dumps(result, indent=2))
        
        if result['status'] == 'failed':
            sys.exit(1)
    
    elif args.verify:
        # التحقق من الاستعادة
        result = restore_manager.verify_restore()
        print(json.dumps(result, indent=2))
    
    else:
        parser.print_help()

if __name__ == '__main__':
    main()
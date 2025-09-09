"""Comprehensive backup and recovery system for data protection."""

import asyncio
import logging
import os
import shutil
import gzip
import json
import hashlib
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
import boto3
from botocore.exceptions import ClientError
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.core.config import settings
from app.core.cache import cache_manager
from app.db.database import get_db

logger = logging.getLogger(__name__)

class BackupType(Enum):
    """Types of backups."""
    FULL = "full"
    INCREMENTAL = "incremental"
    DIFFERENTIAL = "differential"
    SNAPSHOT = "snapshot"

class BackupStatus(Enum):
    """Backup operation status."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class StorageType(Enum):
    """Backup storage types."""
    LOCAL = "local"
    S3 = "s3"
    AZURE = "azure"
    GCS = "gcs"

@dataclass
class BackupConfig:
    """Backup configuration."""
    name: str
    backup_type: BackupType
    storage_type: StorageType
    schedule: str  # Cron expression
    retention_days: int
    compression: bool = True
    encryption: bool = True
    include_files: List[str] = field(default_factory=list)
    exclude_files: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class BackupRecord:
    """Backup operation record."""
    id: str
    config_name: str
    backup_type: BackupType
    status: BackupStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    file_path: Optional[str] = None
    file_size: int = 0
    checksum: Optional[str] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

class BackupManager:
    """Comprehensive backup and recovery manager."""
    
    def __init__(self):
        self.configs: Dict[str, BackupConfig] = {}
        self.backup_history: List[BackupRecord] = []
        self.active_backups: Dict[str, asyncio.Task] = {}
        self.backup_dir = Path(settings.BACKUP_DIR if hasattr(settings, 'BACKUP_DIR') else './backups')
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        self.stats = {
            'total_backups': 0,
            'successful_backups': 0,
            'failed_backups': 0,
            'total_size': 0,
            'last_backup': None
        }
        self._setup_default_configs()
    
    def _setup_default_configs(self):
        """Setup default backup configurations."""
        self.configs.update({
            'daily_full': BackupConfig(
                name='daily_full',
                backup_type=BackupType.FULL,
                storage_type=StorageType.LOCAL,
                schedule='0 2 * * *',  # Daily at 2 AM
                retention_days=30,
                include_files=['database', 'uploads', 'logs'],
                metadata={'priority': 'high'}
            ),
            'hourly_incremental': BackupConfig(
                name='hourly_incremental',
                backup_type=BackupType.INCREMENTAL,
                storage_type=StorageType.LOCAL,
                schedule='0 * * * *',  # Every hour
                retention_days=7,
                include_files=['database'],
                metadata={'priority': 'medium'}
            ),
            'weekly_archive': BackupConfig(
                name='weekly_archive',
                backup_type=BackupType.FULL,
                storage_type=StorageType.S3,
                schedule='0 1 * * 0',  # Weekly on Sunday at 1 AM
                retention_days=90,
                include_files=['database', 'uploads', 'logs', 'config'],
                metadata={'priority': 'high', 'archive': True}
            )
        })
    
    async def create_backup(self, config_name: str, force: bool = False) -> BackupRecord:
        """Create a backup based on configuration."""
        try:
            if config_name not in self.configs:
                raise ValueError(f"Backup configuration '{config_name}' not found")
            
            config = self.configs[config_name]
            
            # Check if backup is already running
            if config_name in self.active_backups and not self.active_backups[config_name].done():
                if not force:
                    raise RuntimeError(f"Backup '{config_name}' is already running")
                else:
                    self.active_backups[config_name].cancel()
            
            # Create backup record
            backup_id = f"{config_name}_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
            record = BackupRecord(
                id=backup_id,
                config_name=config_name,
                backup_type=config.backup_type,
                status=BackupStatus.PENDING,
                start_time=datetime.utcnow()
            )
            
            self.backup_history.append(record)
            
            # Start backup task
            task = asyncio.create_task(self._execute_backup(config, record))
            self.active_backups[config_name] = task
            
            logger.info(f"Backup '{config_name}' started with ID: {backup_id}")
            return record
            
        except Exception as e:
            logger.error(f"Error creating backup '{config_name}': {e}")
            raise
    
    async def _execute_backup(self, config: BackupConfig, record: BackupRecord):
        """Execute the actual backup process."""
        try:
            record.status = BackupStatus.RUNNING
            logger.info(f"Executing backup: {record.id}")
            
            # Create backup directory
            backup_path = self.backup_dir / record.id
            backup_path.mkdir(parents=True, exist_ok=True)
            
            # Backup database
            if 'database' in config.include_files:
                await self._backup_database(backup_path, config)
            
            # Backup files
            if 'uploads' in config.include_files:
                await self._backup_uploads(backup_path, config)
            
            # Backup logs
            if 'logs' in config.include_files:
                await self._backup_logs(backup_path, config)
            
            # Backup configuration
            if 'config' in config.include_files:
                await self._backup_config(backup_path, config)
            
            # Create archive
            archive_path = await self._create_archive(backup_path, config)
            record.file_path = str(archive_path)
            record.file_size = archive_path.stat().st_size
            
            # Calculate checksum
            record.checksum = await self._calculate_checksum(archive_path)
            
            # Upload to remote storage if configured
            if config.storage_type != StorageType.LOCAL:
                await self._upload_to_remote(archive_path, config, record)
            
            # Clean up temporary files
            shutil.rmtree(backup_path)
            
            # Update record
            record.status = BackupStatus.COMPLETED
            record.end_time = datetime.utcnow()
            
            # Update stats
            self.stats['total_backups'] += 1
            self.stats['successful_backups'] += 1
            self.stats['total_size'] += record.file_size
            self.stats['last_backup'] = record.end_time.isoformat()
            
            # Cache backup info
            await cache_manager.set(
                f"backup:{record.id}",
                {
                    'id': record.id,
                    'status': record.status.value,
                    'size': record.file_size,
                    'checksum': record.checksum,
                    'created': record.start_time.isoformat(),
                    'completed': record.end_time.isoformat()
                },
                expire=86400 * 30  # 30 days
            )
            
            logger.info(f"Backup completed successfully: {record.id}")
            
        except Exception as e:
            record.status = BackupStatus.FAILED
            record.end_time = datetime.utcnow()
            record.error_message = str(e)
            
            self.stats['total_backups'] += 1
            self.stats['failed_backups'] += 1
            
            logger.error(f"Backup failed: {record.id} - {e}")
            raise
        finally:
            # Clean up active backup tracking
            if config.name in self.active_backups:
                del self.active_backups[config.name]
    
    async def _backup_database(self, backup_path: Path, config: BackupConfig):
        """Backup database."""
        try:
            logger.info("Starting database backup...")
            
            # Create database dump
            db_backup_path = backup_path / "database.sql"
            
            # Use pg_dump for PostgreSQL
            if settings.DATABASE_URL.startswith('postgresql'):
                import subprocess
                
                # Extract connection details
                db_url = settings.DATABASE_URL
                cmd = [
                    'pg_dump',
                    '--no-password',
                    '--verbose',
                    '--clean',
                    '--no-acl',
                    '--no-owner',
                    db_url
                ]
                
                with open(db_backup_path, 'w') as f:
                    process = await asyncio.create_subprocess_exec(
                        *cmd,
                        stdout=f,
                        stderr=asyncio.subprocess.PIPE
                    )
                    
                    _, stderr = await process.communicate()
                    
                    if process.returncode != 0:
                        raise RuntimeError(f"Database backup failed: {stderr.decode()}")
            
            # Alternative: SQLAlchemy-based backup for smaller databases
            else:
                await self._backup_database_sqlalchemy(db_backup_path)
            
            logger.info(f"Database backup completed: {db_backup_path}")
            
        except Exception as e:
            logger.error(f"Database backup failed: {e}")
            raise
    
    async def _backup_database_sqlalchemy(self, backup_path: Path):
        """Backup database using SQLAlchemy (for smaller databases)."""
        try:
            engine = create_engine(settings.DATABASE_URL)
            
            # Get all table names
            with engine.connect() as conn:
                tables_result = conn.execute(text(
                    "SELECT tablename FROM pg_tables WHERE schemaname = 'public'"
                ))
                tables = [row[0] for row in tables_result]
            
            backup_data = {}
            
            # Backup each table
            for table in tables:
                with engine.connect() as conn:
                    result = conn.execute(text(f"SELECT * FROM {table}"))
                    rows = [dict(row._mapping) for row in result]
                    backup_data[table] = rows
            
            # Save as JSON
            with open(backup_path, 'w') as f:
                json.dump(backup_data, f, indent=2, default=str)
            
        except Exception as e:
            logger.error(f"SQLAlchemy database backup failed: {e}")
            raise
    
    async def _backup_uploads(self, backup_path: Path, config: BackupConfig):
        """Backup uploaded files."""
        try:
            logger.info("Starting uploads backup...")
            
            uploads_dir = Path('./uploads')
            if uploads_dir.exists():
                backup_uploads_path = backup_path / "uploads"
                shutil.copytree(uploads_dir, backup_uploads_path)
                logger.info(f"Uploads backup completed: {backup_uploads_path}")
            else:
                logger.info("No uploads directory found, skipping")
            
        except Exception as e:
            logger.error(f"Uploads backup failed: {e}")
            raise
    
    async def _backup_logs(self, backup_path: Path, config: BackupConfig):
        """Backup log files."""
        try:
            logger.info("Starting logs backup...")
            
            logs_dir = Path('./logs')
            if logs_dir.exists():
                backup_logs_path = backup_path / "logs"
                shutil.copytree(logs_dir, backup_logs_path)
                logger.info(f"Logs backup completed: {backup_logs_path}")
            else:
                logger.info("No logs directory found, skipping")
            
        except Exception as e:
            logger.error(f"Logs backup failed: {e}")
            raise
    
    async def _backup_config(self, backup_path: Path, config: BackupConfig):
        """Backup configuration files."""
        try:
            logger.info("Starting config backup...")
            
            config_files = [
                '.env',
                'requirements.txt',
                'docker-compose.yml',
                'Dockerfile'
            ]
            
            config_backup_path = backup_path / "config"
            config_backup_path.mkdir(exist_ok=True)
            
            for config_file in config_files:
                source_path = Path(config_file)
                if source_path.exists():
                    shutil.copy2(source_path, config_backup_path / config_file)
            
            logger.info(f"Config backup completed: {config_backup_path}")
            
        except Exception as e:
            logger.error(f"Config backup failed: {e}")
            raise
    
    async def _create_archive(self, backup_path: Path, config: BackupConfig) -> Path:
        """Create compressed archive of backup."""
        try:
            logger.info("Creating backup archive...")
            
            archive_name = f"{backup_path.name}.tar.gz"
            archive_path = self.backup_dir / archive_name
            
            # Create tar.gz archive
            import tarfile
            
            with tarfile.open(archive_path, 'w:gz') as tar:
                tar.add(backup_path, arcname=backup_path.name)
            
            logger.info(f"Archive created: {archive_path}")
            return archive_path
            
        except Exception as e:
            logger.error(f"Archive creation failed: {e}")
            raise
    
    async def _calculate_checksum(self, file_path: Path) -> str:
        """Calculate SHA256 checksum of file."""
        try:
            sha256_hash = hashlib.sha256()
            
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(chunk)
            
            return sha256_hash.hexdigest()
            
        except Exception as e:
            logger.error(f"Checksum calculation failed: {e}")
            raise
    
    async def _upload_to_remote(self, file_path: Path, config: BackupConfig, record: BackupRecord):
        """Upload backup to remote storage."""
        try:
            if config.storage_type == StorageType.S3:
                await self._upload_to_s3(file_path, config, record)
            elif config.storage_type == StorageType.AZURE:
                await self._upload_to_azure(file_path, config, record)
            elif config.storage_type == StorageType.GCS:
                await self._upload_to_gcs(file_path, config, record)
            
        except Exception as e:
            logger.error(f"Remote upload failed: {e}")
            raise
    
    async def _upload_to_s3(self, file_path: Path, config: BackupConfig, record: BackupRecord):
        """Upload backup to Amazon S3."""
        try:
            logger.info("Uploading backup to S3...")
            
            s3_client = boto3.client(
                's3',
                aws_access_key_id=getattr(settings, 'AWS_ACCESS_KEY_ID', None),
                aws_secret_access_key=getattr(settings, 'AWS_SECRET_ACCESS_KEY', None),
                region_name=getattr(settings, 'AWS_REGION', 'us-east-1')
            )
            
            bucket_name = getattr(settings, 'S3_BACKUP_BUCKET', 'app-backups')
            s3_key = f"backups/{record.id}/{file_path.name}"
            
            # Upload file
            s3_client.upload_file(
                str(file_path),
                bucket_name,
                s3_key,
                ExtraArgs={
                    'Metadata': {
                        'backup-id': record.id,
                        'backup-type': config.backup_type.value,
                        'created': record.start_time.isoformat()
                    }
                }
            )
            
            record.metadata['s3_bucket'] = bucket_name
            record.metadata['s3_key'] = s3_key
            
            logger.info(f"S3 upload completed: s3://{bucket_name}/{s3_key}")
            
        except Exception as e:
            logger.error(f"S3 upload failed: {e}")
            raise
    
    async def _upload_to_azure(self, file_path: Path, config: BackupConfig, record: BackupRecord):
        """Upload backup to Azure Blob Storage."""
        # Implementation for Azure Blob Storage
        logger.info("Azure upload not implemented yet")
        pass
    
    async def _upload_to_gcs(self, file_path: Path, config: BackupConfig, record: BackupRecord):
        """Upload backup to Google Cloud Storage."""
        # Implementation for Google Cloud Storage
        logger.info("GCS upload not implemented yet")
        pass
    
    async def restore_backup(self, backup_id: str, target_path: Optional[str] = None) -> bool:
        """Restore from backup."""
        try:
            logger.info(f"Starting restore from backup: {backup_id}")
            
            # Find backup record
            backup_record = None
            for record in self.backup_history:
                if record.id == backup_id:
                    backup_record = record
                    break
            
            if not backup_record:
                raise ValueError(f"Backup record not found: {backup_id}")
            
            if backup_record.status != BackupStatus.COMPLETED:
                raise ValueError(f"Backup is not completed: {backup_record.status}")
            
            # Verify backup file exists
            backup_file = Path(backup_record.file_path)
            if not backup_file.exists():
                raise FileNotFoundError(f"Backup file not found: {backup_file}")
            
            # Verify checksum
            current_checksum = await self._calculate_checksum(backup_file)
            if current_checksum != backup_record.checksum:
                raise ValueError("Backup file checksum mismatch - file may be corrupted")
            
            # Extract backup
            restore_path = Path(target_path) if target_path else Path('./restore_temp')
            restore_path.mkdir(parents=True, exist_ok=True)
            
            import tarfile
            with tarfile.open(backup_file, 'r:gz') as tar:
                tar.extractall(restore_path)
            
            logger.info(f"Backup restored to: {restore_path}")
            return True
            
        except Exception as e:
            logger.error(f"Restore failed: {e}")
            return False
    
    async def cleanup_old_backups(self):
        """Clean up old backups based on retention policies."""
        try:
            logger.info("Starting backup cleanup...")
            
            current_time = datetime.utcnow()
            cleaned_count = 0
            
            for config in self.configs.values():
                cutoff_date = current_time - timedelta(days=config.retention_days)
                
                # Find old backups
                old_backups = [
                    record for record in self.backup_history
                    if (record.config_name == config.name and 
                        record.start_time < cutoff_date and
                        record.status == BackupStatus.COMPLETED)
                ]
                
                # Delete old backup files
                for record in old_backups:
                    try:
                        if record.file_path and Path(record.file_path).exists():
                            Path(record.file_path).unlink()
                            cleaned_count += 1
                            logger.info(f"Deleted old backup: {record.id}")
                    except Exception as e:
                        logger.error(f"Error deleting backup {record.id}: {e}")
            
            # Remove old records from history
            self.backup_history = [
                record for record in self.backup_history
                if record.start_time >= (current_time - timedelta(days=365))  # Keep records for 1 year
            ]
            
            logger.info(f"Backup cleanup completed. Deleted {cleaned_count} old backups")
            
        except Exception as e:
            logger.error(f"Backup cleanup failed: {e}")
    
    async def get_backup_status(self) -> Dict[str, Any]:
        """Get comprehensive backup system status."""
        try:
            # Recent backups
            recent_backups = [
                {
                    'id': record.id,
                    'config': record.config_name,
                    'type': record.backup_type.value,
                    'status': record.status.value,
                    'size': record.file_size,
                    'start_time': record.start_time.isoformat(),
                    'end_time': record.end_time.isoformat() if record.end_time else None,
                    'error': record.error_message
                }
                for record in sorted(self.backup_history, key=lambda x: x.start_time, reverse=True)[:10]
            ]
            
            # Active backups
            active_backups = [
                {
                    'config': config_name,
                    'running': not task.done(),
                    'start_time': datetime.utcnow().isoformat()  # Approximate
                }
                for config_name, task in self.active_backups.items()
            ]
            
            return {
                'stats': self.stats,
                'recent_backups': recent_backups,
                'active_backups': active_backups,
                'configurations': {
                    name: {
                        'type': config.backup_type.value,
                        'storage': config.storage_type.value,
                        'schedule': config.schedule,
                        'retention_days': config.retention_days
                    }
                    for name, config in self.configs.items()
                },
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting backup status: {e}")
            return {'error': str(e)}
    
    async def cleanup(self):
        """Cleanup backup system resources."""
        try:
            logger.info("Cleaning up backup system...")
            
            # Cancel active backups
            for task in self.active_backups.values():
                task.cancel()
            
            # Save final stats
            final_stats = {
                'stats': self.stats,
                'total_backups_in_history': len(self.backup_history),
                'configurations': len(self.configs),
                'shutdown_time': datetime.utcnow().isoformat()
            }
            
            await cache_manager.set(
                'backup_final_stats',
                final_stats,
                expire=86400
            )
            
            logger.info("Backup system cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during backup cleanup: {e}")

# Global backup manager instance
backup_manager = BackupManager()

# Initialization functions
async def init_backup_system():
    """Initialize backup system."""
    try:
        logger.info("Initializing backup system...")
        
        # Create backup directory
        backup_manager.backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Schedule automatic cleanup
        asyncio.create_task(scheduled_backup_cleanup())
        
        logger.info("Backup system initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize backup system: {e}")

async def cleanup_backup_system():
    """Cleanup backup system."""
    try:
        logger.info("Cleaning up backup system...")
        await backup_manager.cleanup()
        logger.info("Backup system cleanup completed")
    except Exception as e:
        logger.error(f"Error during backup cleanup: {e}")

async def scheduled_backup_cleanup():
    """Scheduled backup cleanup task."""
    while True:
        try:
            await asyncio.sleep(86400)  # Run daily
            await backup_manager.cleanup_old_backups()
        except Exception as e:
            logger.error(f"Error in scheduled backup cleanup: {e}")
            await asyncio.sleep(3600)  # Retry in 1 hour

# Utility functions
async def create_manual_backup(config_name: str = 'daily_full') -> BackupRecord:
    """Create a manual backup."""
    return await backup_manager.create_backup(config_name, force=True)

async def get_backup_dashboard() -> Dict[str, Any]:
    """Get backup dashboard data."""
    return await backup_manager.get_backup_status()

async def restore_from_backup(backup_id: str, target_path: Optional[str] = None) -> bool:
    """Restore from a specific backup."""
    return await backup_manager.restore_backup(backup_id, target_path)
from sqlalchemy import create_engine, MetaData
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool
from typing import Generator
import asyncio
import os
from loguru import logger

from app.core.config import get_settings

settings = get_settings()

# دعم Supabase
SUPABASE_DATABASE_URL = os.getenv("SUPABASE_DATABASE_URL")
if SUPABASE_DATABASE_URL:
    DATABASE_URL = SUPABASE_DATABASE_URL
    logger.info("🔗 استخدام Supabase Database")
else:
    DATABASE_URL = settings.DATABASE_URL
    logger.info("🔗 استخدام Database URL من الإعدادات")

# Create SQLAlchemy engine
if DATABASE_URL.startswith("sqlite"):
    # SQLite configuration for testing
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        echo=settings.DATABASE_ECHO
    )
    logger.info("🗄️ استخدام SQLite Database")
else:
    # PostgreSQL/Supabase configuration for production
    engine = create_engine(
        DATABASE_URL,
        echo=settings.DATABASE_ECHO,
        pool_size=settings.DATABASE_POOL_SIZE,
        max_overflow=settings.DATABASE_MAX_OVERFLOW,
        pool_pre_ping=True,
        pool_recycle=settings.DATABASE_POOL_RECYCLE
    )
    if "supabase.co" in DATABASE_URL:
        logger.info("🚀 استخدام Supabase PostgreSQL Database")
    else:
        logger.info("🐘 استخدام PostgreSQL Database")

# Create SessionLocal class
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Create Base class for models
Base = declarative_base()

# Metadata for migrations
metadata = MetaData()

def get_db() -> Generator[Session, None, None]:
    """Dependency to get database session"""
    db = SessionLocal()
    try:
        yield db
    except Exception as e:
        logger.error(f"Database session error: {e}")
        db.rollback()
        raise
    finally:
        db.close()

async def create_tables():
    """Create all database tables"""
    try:
        # Import all models to ensure they are registered
        from app.models import (
            user, subscription, conversation, message, file_upload,
            knowledge_base, billing, settings
        )
        
        # Create all tables
        Base.metadata.create_all(bind=engine)
        logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")
        raise

async def drop_tables():
    """Drop all database tables (use with caution!)"""
    try:
        Base.metadata.drop_all(bind=engine)
        logger.warning("All database tables dropped")
    except Exception as e:
        logger.error(f"Error dropping database tables: {e}")
        raise

def test_database_connection():
    """Test database connection"""
    try:
        with engine.connect() as connection:
            result = connection.execute("SELECT 1")
            logger.info("Database connection successful")
            return True
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False

class DatabaseManager:
    """Database manager for advanced operations"""
    
    def __init__(self):
        self.engine = engine
        self.SessionLocal = SessionLocal
    
    def create_session(self) -> Session:
        """Create a new database session"""
        return self.SessionLocal()
    
    def execute_raw_sql(self, sql: str, params: dict = None):
        """Execute raw SQL query"""
        with self.engine.connect() as connection:
            if params:
                result = connection.execute(sql, params)
            else:
                result = connection.execute(sql)
            return result.fetchall()
    
    def backup_database(self, backup_path: str):
        """Create database backup (PostgreSQL only)"""
        if not settings.database_url.startswith("postgresql"):
            raise ValueError("Backup is only supported for PostgreSQL")
        
        import subprocess
        import os
        
        # Extract database info from URL
        # postgresql://user:password@host:port/database
        url_parts = settings.database_url.replace("postgresql://", "").split("/")
        db_name = url_parts[-1]
        host_info = url_parts[0].split("@")
        user_pass = host_info[0].split(":")
        host_port = host_info[1].split(":")
        
        user = user_pass[0]
        password = user_pass[1] if len(user_pass) > 1 else ""
        host = host_port[0]
        port = host_port[1] if len(host_port) > 1 else "5432"
        
        # Set environment variables for pg_dump
        env = os.environ.copy()
        if password:
            env["PGPASSWORD"] = password
        
        # Run pg_dump
        cmd = [
            "pg_dump",
            "-h", host,
            "-p", port,
            "-U", user,
            "-d", db_name,
            "-f", backup_path,
            "--verbose"
        ]
        
        try:
            subprocess.run(cmd, env=env, check=True)
            logger.info(f"Database backup created: {backup_path}")
        except subprocess.CalledProcessError as e:
            logger.error(f"Database backup failed: {e}")
            raise
    
    def restore_database(self, backup_path: str):
        """Restore database from backup (PostgreSQL only)"""
        if not settings.database_url.startswith("postgresql"):
            raise ValueError("Restore is only supported for PostgreSQL")
        
        import subprocess
        import os
        
        # Extract database info (same as backup)
        url_parts = settings.database_url.replace("postgresql://", "").split("/")
        db_name = url_parts[-1]
        host_info = url_parts[0].split("@")
        user_pass = host_info[0].split(":")
        host_port = host_info[1].split(":")
        
        user = user_pass[0]
        password = user_pass[1] if len(user_pass) > 1 else ""
        host = host_port[0]
        port = host_port[1] if len(host_port) > 1 else "5432"
        
        # Set environment variables
        env = os.environ.copy()
        if password:
            env["PGPASSWORD"] = password
        
        # Run psql to restore
        cmd = [
            "psql",
            "-h", host,
            "-p", port,
            "-U", user,
            "-d", db_name,
            "-f", backup_path
        ]
        
        try:
            subprocess.run(cmd, env=env, check=True)
            logger.info(f"Database restored from: {backup_path}")
        except subprocess.CalledProcessError as e:
            logger.error(f"Database restore failed: {e}")
            raise

# Create database manager instance
db_manager = DatabaseManager()
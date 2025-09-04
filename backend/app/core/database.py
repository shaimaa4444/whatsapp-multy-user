#!/usr/bin/env python3
"""
Database Configuration and Management
Handles PostgreSQL connection, session management, and database operations
"""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional, Dict, Any, List
from datetime import datetime

from sqlalchemy import (
    create_engine, 
    MetaData, 
    event, 
    pool,
    text
)
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
    AsyncEngine
)
from sqlalchemy.orm import (
    sessionmaker,
    Session,
    declarative_base
)
from sqlalchemy.pool import QueuePool
from sqlalchemy.exc import SQLAlchemyError, DisconnectionError
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.operations import Operations

from app.core.config import settings
from app.core.logging import get_logger, log_database_operation
from app.core.exceptions import DatabaseError, DatabaseConnectionError

logger = get_logger(__name__)

# Create declarative base
Base = declarative_base()

# Metadata for database schema
metadata = MetaData()


class DatabaseManager:
    """Database connection and session manager"""
    
    def __init__(self):
        self.async_engine: Optional[AsyncEngine] = None
        self.sync_engine = None
        self.async_session_factory: Optional[async_sessionmaker] = None
        self.sync_session_factory = None
        self._is_connected = False
        
    async def connect(self):
        """Initialize database connections"""
        try:
            # Create async engine
            self.async_engine = create_async_engine(
                settings.ASYNC_DATABASE_URL,
                echo=settings.DATABASE_ECHO,
                pool_size=settings.DATABASE_POOL_SIZE,
                max_overflow=settings.DATABASE_MAX_OVERFLOW,
                pool_timeout=settings.DATABASE_POOL_TIMEOUT,
                pool_recycle=settings.DATABASE_POOL_RECYCLE,
                pool_pre_ping=True,
                poolclass=QueuePool,
                connect_args={
                    "server_settings": {
                        "application_name": "SaaS_AI_WhatsApp_Backend",
                        "jit": "off"
                    }
                }
            )
            
            # Create sync engine for migrations
            self.sync_engine = create_engine(
                settings.DATABASE_URL,
                echo=settings.DATABASE_ECHO,
                pool_size=settings.DATABASE_POOL_SIZE,
                max_overflow=settings.DATABASE_MAX_OVERFLOW,
                pool_timeout=settings.DATABASE_POOL_TIMEOUT,
                pool_recycle=settings.DATABASE_POOL_RECYCLE,
                pool_pre_ping=True,
                poolclass=QueuePool
            )
            
            # Create session factories
            self.async_session_factory = async_sessionmaker(
                bind=self.async_engine,
                class_=AsyncSession,
                expire_on_commit=False,
                autoflush=True,
                autocommit=False
            )
            
            self.sync_session_factory = sessionmaker(
                bind=self.sync_engine,
                class_=Session,
                expire_on_commit=False,
                autoflush=True,
                autocommit=False
            )
            
            # Test connection
            await self._test_connection()
            
            # Setup event listeners
            self._setup_event_listeners()
            
            self._is_connected = True
            logger.info("Database connection established successfully")
            
        except Exception as e:
            logger.error(f"Failed to connect to database: {str(e)}")
            raise DatabaseConnectionError(f"Database connection failed: {str(e)}")
    
    async def disconnect(self):
        """Close database connections"""
        try:
            if self.async_engine:
                await self.async_engine.dispose()
                self.async_engine = None
            
            if self.sync_engine:
                self.sync_engine.dispose()
                self.sync_engine = None
            
            self._is_connected = False
            logger.info("Database connections closed")
            
        except Exception as e:
            logger.error(f"Error closing database connections: {str(e)}")
    
    async def _test_connection(self):
        """Test database connection"""
        try:
            async with self.async_engine.begin() as conn:
                result = await conn.execute(text("SELECT 1"))
                assert result.scalar() == 1
                
        except Exception as e:
            raise DatabaseConnectionError(f"Database connection test failed: {str(e)}")
    
    def _setup_event_listeners(self):
        """Setup SQLAlchemy event listeners"""
        
        @event.listens_for(self.async_engine.sync_engine, "connect")
        def set_sqlite_pragma(dbapi_connection, connection_record):
            """Set database-specific settings on connect"""
            if "postgresql" in str(dbapi_connection):
                with dbapi_connection.cursor() as cursor:
                    # Set timezone
                    cursor.execute("SET timezone TO 'UTC'")
                    # Set statement timeout
                    cursor.execute("SET statement_timeout = '30s'")
        
        @event.listens_for(self.async_engine.sync_engine, "checkout")
        def receive_checkout(dbapi_connection, connection_record, connection_proxy):
            """Log connection checkout"""
            logger.debug("Database connection checked out")
        
        @event.listens_for(self.async_engine.sync_engine, "checkin")
        def receive_checkin(dbapi_connection, connection_record):
            """Log connection checkin"""
            logger.debug("Database connection checked in")
    
    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get async database session"""
        if not self._is_connected or not self.async_session_factory:
            raise DatabaseConnectionError("Database not connected")
        
        session = self.async_session_factory()
        try:
            yield session
        except Exception as e:
            await session.rollback()
            logger.error(f"Database session error: {str(e)}")
            raise DatabaseError(f"Database operation failed: {str(e)}")
        finally:
            await session.close()
    
    def get_sync_session(self) -> Session:
        """Get sync database session"""
        if not self._is_connected or not self.sync_session_factory:
            raise DatabaseConnectionError("Database not connected")
        
        return self.sync_session_factory()
    
    async def execute_raw_sql(self, sql: str, params: Dict[str, Any] = None) -> Any:
        """Execute raw SQL query"""
        async with self.get_session() as session:
            try:
                result = await session.execute(text(sql), params or {})
                await session.commit()
                return result
            except Exception as e:
                await session.rollback()
                raise DatabaseError(f"Raw SQL execution failed: {str(e)}")
    
    async def get_database_info(self) -> Dict[str, Any]:
        """Get database information"""
        try:
            async with self.get_session() as session:
                # Get PostgreSQL version
                version_result = await session.execute(text("SELECT version()"))
                version = version_result.scalar()
                
                # Get database size
                size_result = await session.execute(
                    text("SELECT pg_size_pretty(pg_database_size(current_database()))")
                )
                size = size_result.scalar()
                
                # Get connection count
                conn_result = await session.execute(
                    text("SELECT count(*) FROM pg_stat_activity WHERE datname = current_database()")
                )
                connections = conn_result.scalar()
                
                # Get table count
                table_result = await session.execute(
                    text("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'")
                )
                tables = table_result.scalar()
                
                return {
                    "version": version,
                    "size": size,
                    "connections": connections,
                    "tables": tables,
                    "connected": self._is_connected
                }
                
        except Exception as e:
            logger.error(f"Failed to get database info: {str(e)}")
            return {"error": str(e), "connected": self._is_connected}
    
    async def check_health(self) -> Dict[str, Any]:
        """Check database health"""
        try:
            start_time = datetime.utcnow()
            
            async with self.get_session() as session:
                # Simple query to test responsiveness
                await session.execute(text("SELECT 1"))
                
            end_time = datetime.utcnow()
            response_time = (end_time - start_time).total_seconds() * 1000
            
            return {
                "status": "healthy",
                "response_time_ms": response_time,
                "connected": self._is_connected,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "connected": False,
                "timestamp": datetime.utcnow().isoformat()
            }


class MigrationManager:
    """Database migration manager"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.alembic_cfg = Config("alembic.ini")
    
    def get_current_revision(self) -> Optional[str]:
        """Get current database revision"""
        try:
            with self.db_manager.sync_engine.connect() as connection:
                context = MigrationContext.configure(connection)
                return context.get_current_revision()
        except Exception as e:
            logger.error(f"Failed to get current revision: {str(e)}")
            return None
    
    def get_head_revision(self) -> Optional[str]:
        """Get head revision from migrations"""
        try:
            return command.current(self.alembic_cfg)
        except Exception as e:
            logger.error(f"Failed to get head revision: {str(e)}")
            return None
    
    def upgrade_to_head(self):
        """Upgrade database to head revision"""
        try:
            command.upgrade(self.alembic_cfg, "head")
            logger.info("Database upgraded to head revision")
        except Exception as e:
            logger.error(f"Failed to upgrade database: {str(e)}")
            raise DatabaseError(f"Migration failed: {str(e)}")
    
    def downgrade(self, revision: str):
        """Downgrade database to specific revision"""
        try:
            command.downgrade(self.alembic_cfg, revision)
            logger.info(f"Database downgraded to revision {revision}")
        except Exception as e:
            logger.error(f"Failed to downgrade database: {str(e)}")
            raise DatabaseError(f"Downgrade failed: {str(e)}")
    
    def create_migration(self, message: str, autogenerate: bool = True):
        """Create new migration"""
        try:
            command.revision(
                self.alembic_cfg,
                message=message,
                autogenerate=autogenerate
            )
            logger.info(f"Created migration: {message}")
        except Exception as e:
            logger.error(f"Failed to create migration: {str(e)}")
            raise DatabaseError(f"Migration creation failed: {str(e)}")
    
    def get_migration_history(self) -> List[Dict[str, Any]]:
        """Get migration history"""
        try:
            with self.db_manager.sync_engine.connect() as connection:
                context = MigrationContext.configure(connection)
                
                # Get all revisions
                revisions = []
                for revision in context.get_revisions():
                    revisions.append({
                        "revision": revision.revision,
                        "down_revision": revision.down_revision,
                        "branch_labels": revision.branch_labels,
                        "depends_on": revision.depends_on,
                        "doc": revision.doc
                    })
                
                return revisions
                
        except Exception as e:
            logger.error(f"Failed to get migration history: {str(e)}")
            return []


class DatabaseTransaction:
    """Database transaction context manager"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
        self._savepoint = None
    
    async def __aenter__(self):
        self._savepoint = await self.session.begin()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            await self._savepoint.rollback()
            logger.error(f"Transaction rolled back due to: {exc_val}")
        else:
            await self._savepoint.commit()
            logger.debug("Transaction committed successfully")


class DatabaseRepository:
    """Base repository class for database operations"""
    
    def __init__(self, session: AsyncSession):
        self.session = session
    
    async def create(self, obj) -> Any:
        """Create new object"""
        try:
            self.session.add(obj)
            await self.session.commit()
            await self.session.refresh(obj)
            return obj
        except Exception as e:
            await self.session.rollback()
            raise DatabaseError(f"Create operation failed: {str(e)}")
    
    async def get_by_id(self, model_class, obj_id: int) -> Optional[Any]:
        """Get object by ID"""
        try:
            result = await self.session.get(model_class, obj_id)
            return result
        except Exception as e:
            raise DatabaseError(f"Get operation failed: {str(e)}")
    
    async def update(self, obj) -> Any:
        """Update object"""
        try:
            await self.session.commit()
            await self.session.refresh(obj)
            return obj
        except Exception as e:
            await self.session.rollback()
            raise DatabaseError(f"Update operation failed: {str(e)}")
    
    async def delete(self, obj) -> bool:
        """Delete object"""
        try:
            await self.session.delete(obj)
            await self.session.commit()
            return True
        except Exception as e:
            await self.session.rollback()
            raise DatabaseError(f"Delete operation failed: {str(e)}")
    
    async def execute_query(self, query, params: Dict[str, Any] = None) -> Any:
        """Execute custom query"""
        try:
            result = await self.session.execute(query, params or {})
            return result
        except Exception as e:
            raise DatabaseError(f"Query execution failed: {str(e)}")


# Global database manager instance
_db_manager: Optional[DatabaseManager] = None


def get_database_manager() -> DatabaseManager:
    """Get global database manager instance"""
    global _db_manager
    if _db_manager is None:
        _db_manager = DatabaseManager()
    return _db_manager


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency for database session"""
    db_manager = get_database_manager()
    async with db_manager.get_session() as session:
        yield session


async def init_database():
    """Initialize database connection"""
    db_manager = get_database_manager()
    await db_manager.connect()
    
    # Run migrations if enabled
    if settings.AUTO_MIGRATE:
        migration_manager = MigrationManager(db_manager)
        migration_manager.upgrade_to_head()


async def close_database():
    """Close database connection"""
    db_manager = get_database_manager()
    await db_manager.disconnect()


# Database utilities
async def create_tables():
    """Create all database tables"""
    db_manager = get_database_manager()
    async with db_manager.async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created")


async def drop_tables():
    """Drop all database tables"""
    db_manager = get_database_manager()
    async with db_manager.async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    logger.info("Database tables dropped")


async def reset_database():
    """Reset database (drop and create tables)"""
    await drop_tables()
    await create_tables()
    logger.info("Database reset completed")


# Database health check
async def check_database_health() -> Dict[str, Any]:
    """Check database health status"""
    db_manager = get_database_manager()
    return await db_manager.check_health()


# Export main classes and functions
__all__ = [
    "Base",
    "metadata",
    "DatabaseManager",
    "MigrationManager",
    "DatabaseTransaction",
    "DatabaseRepository",
    "get_database_manager",
    "get_db_session",
    "init_database",
    "close_database",
    "create_tables",
    "drop_tables",
    "reset_database",
    "check_database_health"
]
#!/usr/bin/env python3
"""
Admin management endpoints
"""

from typing import List, Optional, Dict, Any, Union
from uuid import UUID
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import (
    get_db,
    get_current_superuser,
    logger,
    publish_event,
    EventType,
    cache_manager
)
from app.models import User
from app.schemas import (
    AdminDashboardStats,
    AdminUserList,
    AdminUserUpdate,
    AdminSystemSettings,
    AdminSystemSettingsUpdate,
    AdminAuditLog,
    AdminAuditLogList,
    AdminBackupResponse,
    AdminMaintenanceMode,
    AdminAnalytics,
    AdminRevenueStats,
    AdminUsageStats,
    AdminSystemHealth
)
from app.services import (
    UserService,
    SubscriptionService,
    ConversationService,
    MessageService,
    WhatsAppService,
    AIService,
    AdminService,
    SystemService
)
from app.core.exceptions import (
    NotFoundError,
    ValidationError,
    PermissionError
)

router = APIRouter()


@router.get("/dashboard", response_model=AdminDashboardStats)
async def get_admin_dashboard(
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get admin dashboard statistics
    """
    try:
        # Get various statistics
        user_stats = await UserService.get_admin_stats(db)
        subscription_stats = await SubscriptionService.get_admin_stats(db)
        conversation_stats = await ConversationService.get_admin_stats(db)
        message_stats = await MessageService.get_admin_stats(db)
        whatsapp_stats = await WhatsAppService.get_admin_stats(db)
        ai_stats = await AIService.get_admin_stats(db)
        system_health = await SystemService.get_health_status()
        
        dashboard_stats = {
            "users": user_stats,
            "subscriptions": subscription_stats,
            "conversations": conversation_stats,
            "messages": message_stats,
            "whatsapp": whatsapp_stats,
            "ai": ai_stats,
            "system": system_health,
            "last_updated": datetime.utcnow()
        }
        
        return dashboard_stats
        
    except Exception as e:
        logger.error(f"Get admin dashboard error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve dashboard statistics"
        )


@router.get("/users", response_model=AdminUserList)
async def get_admin_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    search: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    subscription_status: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get all users with filtering (Admin only)
    """
    try:
        users, total = await UserService.get_admin_users(
            db,
            skip=skip,
            limit=limit,
            search=search,
            status=status,
            subscription_status=subscription_status,
            date_from=date_from,
            date_to=date_to
        )
        
        return {
            "users": users,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"Get admin users error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve users"
        )


@router.put("/users/{user_id}", response_model=AdminUserUpdate)
async def update_admin_user(
    user_id: UUID,
    user_data: AdminUserUpdate,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> User:
    """
    Update user (Admin only)
    """
    try:
        user = await UserService.get_by_id(db, user_id)
        
        if not user:
            raise NotFoundError("User not found")
        
        # Prevent admin from modifying their own superuser status
        if user_id == current_user.id and "is_superuser" in user_data.dict(exclude_unset=True):
            raise ValidationError("Cannot modify your own superuser status")
        
        updated_user = await UserService.admin_update_user(
            db,
            user_id,
            user_data.dict(exclude_unset=True)
        )
        
        # Log admin action
        await AdminService.log_action(
            db,
            admin_id=current_user.id,
            action="user_updated",
            target_type="user",
            target_id=user_id,
            details=user_data.dict(exclude_unset=True)
        )
        
        logger.info(f"User updated by admin: {current_user.email} - {user_id}")
        
        return updated_user
        
    except Exception as e:
        logger.error(f"Update admin user error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/users/{user_id}")
async def delete_admin_user(
    user_id: UUID,
    force: bool = Query(False),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete user (Admin only)
    """
    try:
        user = await UserService.get_by_id(db, user_id)
        
        if not user:
            raise NotFoundError("User not found")
        
        # Prevent admin from deleting themselves
        if user_id == current_user.id:
            raise ValidationError("Cannot delete your own account")
        
        # Prevent deleting other superusers unless force is true
        if user.is_superuser and not force:
            raise ValidationError("Cannot delete superuser without force flag")
        
        await UserService.admin_delete_user(db, user_id, force=force)
        
        # Log admin action
        await AdminService.log_action(
            db,
            admin_id=current_user.id,
            action="user_deleted",
            target_type="user",
            target_id=user_id,
            details={"force": force, "email": user.email}
        )
        
        logger.info(f"User deleted by admin: {current_user.email} - {user_id}")
        
        return {"message": "User deleted successfully"}
        
    except Exception as e:
        logger.error(f"Delete admin user error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/users/{user_id}/impersonate")
async def impersonate_user(
    user_id: UUID,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Impersonate user (Admin only)
    """
    try:
        user = await UserService.get_by_id(db, user_id)
        
        if not user:
            raise NotFoundError("User not found")
        
        # Prevent impersonating other superusers
        if user.is_superuser:
            raise ValidationError("Cannot impersonate superuser")
        
        # Generate impersonation token
        impersonation_token = await AdminService.create_impersonation_token(
            db,
            admin_id=current_user.id,
            user_id=user_id
        )
        
        # Log admin action
        await AdminService.log_action(
            db,
            admin_id=current_user.id,
            action="user_impersonated",
            target_type="user",
            target_id=user_id,
            details={"email": user.email}
        )
        
        logger.info(f"User impersonated by admin: {current_user.email} - {user_id}")
        
        return {
            "impersonation_token": impersonation_token,
            "user": user,
            "expires_in": 3600  # 1 hour
        }
        
    except Exception as e:
        logger.error(f"Impersonate user error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/analytics", response_model=AdminAnalytics)
async def get_admin_analytics(
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    granularity: str = Query("day", regex="^(hour|day|week|month)$"),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get admin analytics
    """
    try:
        # Set default date range if not provided
        if not date_to:
            date_to = datetime.utcnow()
        if not date_from:
            date_from = date_to - timedelta(days=30)
        
        analytics = await AdminService.get_analytics(
            db,
            date_from=date_from,
            date_to=date_to,
            granularity=granularity
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get admin analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve analytics"
        )


@router.get("/revenue", response_model=AdminRevenueStats)
async def get_admin_revenue(
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get revenue statistics
    """
    try:
        revenue_stats = await SubscriptionService.get_revenue_stats(
            db,
            date_from=date_from,
            date_to=date_to
        )
        
        return revenue_stats
        
    except Exception as e:
        logger.error(f"Get admin revenue error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve revenue statistics"
        )


@router.get("/usage", response_model=AdminUsageStats)
async def get_admin_usage(
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get usage statistics
    """
    try:
        usage_stats = await AdminService.get_usage_stats(
            db,
            date_from=date_from,
            date_to=date_to
        )
        
        return usage_stats
        
    except Exception as e:
        logger.error(f"Get admin usage error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve usage statistics"
        )


@router.get("/audit-logs", response_model=AdminAuditLogList)
async def get_audit_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    action: Optional[str] = Query(None),
    admin_id: Optional[UUID] = Query(None),
    target_type: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get audit logs
    """
    try:
        logs, total = await AdminService.get_audit_logs(
            db,
            skip=skip,
            limit=limit,
            action=action,
            admin_id=admin_id,
            target_type=target_type,
            date_from=date_from,
            date_to=date_to
        )
        
        return {
            "logs": logs,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"Get audit logs error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve audit logs"
        )


@router.get("/system/settings", response_model=AdminSystemSettings)
async def get_system_settings(
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get system settings
    """
    try:
        settings = await SystemService.get_settings(db)
        
        return settings
        
    except Exception as e:
        logger.error(f"Get system settings error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve system settings"
        )


@router.put("/system/settings", response_model=AdminSystemSettings)
async def update_system_settings(
    settings_data: AdminSystemSettingsUpdate,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Update system settings
    """
    try:
        updated_settings = await SystemService.update_settings(
            db,
            settings_data.dict(exclude_unset=True)
        )
        
        # Log admin action
        await AdminService.log_action(
            db,
            admin_id=current_user.id,
            action="system_settings_updated",
            target_type="system",
            target_id=None,
            details=settings_data.dict(exclude_unset=True)
        )
        
        logger.info(f"System settings updated by admin: {current_user.email}")
        
        return updated_settings
        
    except Exception as e:
        logger.error(f"Update system settings error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/system/health", response_model=AdminSystemHealth)
async def get_system_health(
    current_user: User = Depends(get_current_superuser)
) -> Dict[str, Any]:
    """
    Get system health status
    """
    try:
        health_status = await SystemService.get_health_status()
        
        return health_status
        
    except Exception as e:
        logger.error(f"Get system health error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve system health"
        )


@router.post("/system/maintenance")
async def toggle_maintenance_mode(
    maintenance_data: AdminMaintenanceMode,
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Toggle maintenance mode
    """
    try:
        result = await SystemService.toggle_maintenance_mode(
            enabled=maintenance_data.enabled,
            message=maintenance_data.message,
            estimated_duration=maintenance_data.estimated_duration
        )
        
        # Log admin action
        await AdminService.log_action(
            db,
            admin_id=current_user.id,
            action="maintenance_mode_toggled",
            target_type="system",
            target_id=None,
            details={
                "enabled": maintenance_data.enabled,
                "message": maintenance_data.message
            }
        )
        
        logger.info(f"Maintenance mode toggled by admin: {current_user.email} - {maintenance_data.enabled}")
        
        return result
        
    except Exception as e:
        logger.error(f"Toggle maintenance mode error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/system/backup")
async def create_system_backup(
    background_tasks: BackgroundTasks,
    include_files: bool = Query(True),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Create system backup
    """
    try:
        # Start backup in background
        background_tasks.add_task(
            SystemService.create_backup,
            include_files=include_files,
            admin_id=current_user.id
        )
        
        # Log admin action
        await AdminService.log_action(
            db,
            admin_id=current_user.id,
            action="backup_created",
            target_type="system",
            target_id=None,
            details={"include_files": include_files}
        )
        
        logger.info(f"System backup initiated by admin: {current_user.email}")
        
        return {"message": "Backup creation started"}
        
    except Exception as e:
        logger.error(f"Create system backup error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/system/backups", response_model=List[AdminBackupResponse])
async def get_system_backups(
    current_user: User = Depends(get_current_superuser)
) -> List[Dict[str, Any]]:
    """
    Get system backups
    """
    try:
        backups = await SystemService.get_backups()
        
        return backups
        
    except Exception as e:
        logger.error(f"Get system backups error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve backups"
        )


@router.post("/system/cache/clear")
async def clear_system_cache(
    cache_type: Optional[str] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Clear system cache
    """
    try:
        if cache_type:
            await cache_manager.clear_pattern(f"{cache_type}:*")
        else:
            await cache_manager.clear_all()
        
        # Log admin action
        await AdminService.log_action(
            db,
            admin_id=current_user.id,
            action="cache_cleared",
            target_type="system",
            target_id=None,
            details={"cache_type": cache_type or "all"}
        )
        
        logger.info(f"Cache cleared by admin: {current_user.email} - {cache_type or 'all'}")
        
        return {"message": "Cache cleared successfully"}
        
    except Exception as e:
        logger.error(f"Clear system cache error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/system/cleanup")
async def cleanup_system(
    background_tasks: BackgroundTasks,
    cleanup_type: str = Query("all", regex="^(logs|files|sessions|all)$"),
    days_old: int = Query(30, ge=1),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Cleanup system data
    """
    try:
        # Start cleanup in background
        background_tasks.add_task(
            SystemService.cleanup_system,
            cleanup_type=cleanup_type,
            days_old=days_old,
            admin_id=current_user.id
        )
        
        # Log admin action
        await AdminService.log_action(
            db,
            admin_id=current_user.id,
            action="system_cleanup",
            target_type="system",
            target_id=None,
            details={"cleanup_type": cleanup_type, "days_old": days_old}
        )
        
        logger.info(f"System cleanup initiated by admin: {current_user.email} - {cleanup_type}")
        
        return {"message": "System cleanup started"}
        
    except Exception as e:
        logger.error(f"Cleanup system error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
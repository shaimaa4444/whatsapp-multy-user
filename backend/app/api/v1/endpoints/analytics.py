#!/usr/bin/env python3
"""
Analytics & Reports API endpoints
Handles analytics, reports, and dashboard statistics
"""

from typing import List, Optional, Dict, Any, Union
from uuid import UUID
from datetime import datetime, timedelta
from enum import Enum

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import (
    get_db,
    get_current_active_user,
    get_current_superuser,
    get_logger,
    publish_event,
    EventType,
    get_cache_manager
)
from app.api.dependencies import (
    get_current_user, get_current_superuser,
    get_pagination_params, get_date_range_params,
    require_subscription_access, check_rate_limit
)
from app.services.analytics import AnalyticsService
from app.models import User
from app.schemas.analytics import (
    DashboardStatsResponse,
    UserAnalyticsResponse,
    ConversationAnalyticsResponse,
    MessageAnalyticsResponse,
    AIAnalyticsResponse,
    WhatsAppAnalyticsResponse,
    SubscriptionAnalyticsResponse,
    RevenueAnalyticsResponse,
    UsageAnalyticsResponse,
    PerformanceAnalyticsResponse,
    RealtimeStatsResponse,
    ExportRequest,
    ExportResponse,
    AnalyticsFilter,
    TimeRange,
    MetricType
)
from app.services import (
    UserService,
    ConversationService,
    MessageService,
    AIService,
    WhatsAppService,
    SubscriptionService,
    BillingService,
    AnalyticsService,
    ReportService
)
from app.core.exceptions import (
    ValidationError,
    InsufficientPermissionsError
)

# Router configuration
router = APIRouter()
logger = get_logger(__name__)


class ReportFormat(str, Enum):
    """Report export formats"""
    PDF = "pdf"
    CSV = "csv"
    EXCEL = "xlsx"
    JSON = "json"


class MetricPeriod(str, Enum):
    """Metric aggregation periods"""
    HOUR = "hour"
    DAY = "day"
    WEEK = "week"
    MONTH = "month"
    QUARTER = "quarter"
    YEAR = "year"


# Dashboard Analytics
@router.get("/dashboard", response_model=DashboardStatsResponse)
async def get_dashboard_stats(
    period: MetricPeriod = Query(MetricPeriod.DAY),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get user dashboard statistics
    """
    try:
        # Set default date range
        if not date_to:
            date_to = datetime.utcnow()
        if not date_from:
            date_from = date_to - timedelta(days=30)
        
        # Get dashboard stats for current user
        dashboard_stats = await AnalyticsService.get_user_dashboard_stats(
            db,
            user_id=current_user.id,
            period=period.value,
            date_from=date_from,
            date_to=date_to
        )
        
        logger.info(f"Retrieved dashboard stats for user {current_user.id}")
        return dashboard_stats
        
    except Exception as e:
        logger.error(f"Get dashboard stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve dashboard statistics"
        )


# User Analytics
@router.get("/users", response_model=UserAnalyticsResponse)
async def get_user_analytics(
    period: MetricPeriod = Query(MetricPeriod.DAY),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get user analytics
    """
    try:
        analytics = await AnalyticsService.get_user_analytics(
            db,
            user_id=current_user.id,
            period=period.value,
            date_from=date_from,
            date_to=date_to
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get user analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user analytics"
        )


# Conversation Analytics
@router.get("/conversations", response_model=ConversationAnalyticsResponse)
async def get_conversation_analytics(
    period: MetricPeriod = Query(MetricPeriod.DAY),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    conversation_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get conversation analytics
    """
    try:
        analytics = await AnalyticsService.get_conversation_analytics(
            db,
            user_id=current_user.id,
            conversation_id=conversation_id,
            period=period.value,
            date_from=date_from,
            date_to=date_to
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get conversation analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversation analytics"
        )


# Message Analytics
@router.get("/messages", response_model=MessageAnalyticsResponse)
async def get_message_analytics(
    period: MetricPeriod = Query(MetricPeriod.DAY),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    message_type: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get message analytics
    """
    try:
        analytics = await AnalyticsService.get_message_analytics(
            db,
            user_id=current_user.id,
            period=period.value,
            date_from=date_from,
            date_to=date_to,
            message_type=message_type
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get message analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve message analytics"
        )


# AI Analytics
@router.get("/ai", response_model=AIAnalyticsResponse)
async def get_ai_analytics(
    period: MetricPeriod = Query(MetricPeriod.DAY),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    model: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get AI usage analytics
    """
    try:
        analytics = await AnalyticsService.get_ai_analytics(
            db,
            user_id=current_user.id,
            period=period.value,
            date_from=date_from,
            date_to=date_to,
            model=model
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get AI analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve AI analytics"
        )


# WhatsApp Analytics
@router.get("/whatsapp", response_model=WhatsAppAnalyticsResponse)
async def get_whatsapp_analytics(
    period: MetricPeriod = Query(MetricPeriod.DAY),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    session_id: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get WhatsApp analytics
    """
    try:
        analytics = await AnalyticsService.get_whatsapp_analytics(
            db,
            user_id=current_user.id,
            period=period.value,
            date_from=date_from,
            date_to=date_to,
            session_id=session_id
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get WhatsApp analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve WhatsApp analytics"
        )


# Subscription Analytics
@router.get("/subscriptions", response_model=SubscriptionAnalyticsResponse)
async def get_subscription_analytics(
    period: MetricPeriod = Query(MetricPeriod.DAY),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get subscription analytics
    """
    try:
        analytics = await AnalyticsService.get_subscription_analytics(
            db,
            user_id=current_user.id,
            period=period.value,
            date_from=date_from,
            date_to=date_to
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get subscription analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve subscription analytics"
        )


# Usage Analytics
@router.get("/usage", response_model=UsageAnalyticsResponse)
async def get_usage_analytics(
    period: MetricPeriod = Query(MetricPeriod.DAY),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    service: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get usage analytics
    """
    try:
        analytics = await AnalyticsService.get_usage_analytics(
            db,
            user_id=current_user.id,
            period=period.value,
            date_from=date_from,
            date_to=date_to,
            service=service
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get usage analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve usage analytics"
        )


# Performance Analytics
@router.get("/performance", response_model=PerformanceAnalyticsResponse)
async def get_performance_analytics(
    period: MetricPeriod = Query(MetricPeriod.DAY),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    metric: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get performance analytics
    """
    try:
        analytics = await AnalyticsService.get_performance_analytics(
            db,
            user_id=current_user.id,
            period=period.value,
            date_from=date_from,
            date_to=date_to,
            metric=metric
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get performance analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve performance analytics"
        )


# Real-time Stats
@router.get("/realtime", response_model=RealtimeStatsResponse)
async def get_realtime_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get real-time statistics
    """
    try:
        stats = await AnalyticsService.get_realtime_stats(
            db,
            user_id=current_user.id
        )
        
        return stats
        
    except Exception as e:
        logger.error(f"Get realtime stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve real-time statistics"
        )


# Export Reports
@router.post("/export", response_model=ExportResponse)
async def export_analytics_report(
    export_request: ExportRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Export analytics report
    """
    try:
        # Start background task for report generation
        task_id = await ReportService.create_export_task(
            db,
            user_id=current_user.id,
            export_request=export_request
        )
        
        background_tasks.add_task(
            ReportService.generate_report,
            db,
            task_id,
            current_user.id,
            export_request
        )
        
        return {
            "task_id": task_id,
            "status": "processing",
            "message": "Report generation started"
        }
        
    except Exception as e:
        logger.error(f"Export analytics report error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start report export"
        )


@router.get("/export/{task_id}/status")
async def get_export_status(
    task_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get export task status
    """
    try:
        status_info = await ReportService.get_export_status(
            db,
            task_id=task_id,
            user_id=current_user.id
        )
        
        return status_info
        
    except Exception as e:
        logger.error(f"Get export status error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve export status"
        )


@router.get("/export/{task_id}/download")
async def download_export(
    task_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Download exported report
    """
    try:
        return await ReportService.download_export(
            db,
            task_id=task_id,
            user_id=current_user.id
        )
        
    except Exception as e:
        logger.error(f"Download export error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to download export"
        )


# Admin Analytics Endpoints
@router.get("/admin/dashboard", response_model=DashboardStatsResponse)
async def get_admin_dashboard_stats(
    period: MetricPeriod = Query(MetricPeriod.DAY),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get admin dashboard statistics
    """
    try:
        dashboard_stats = await AnalyticsService.get_admin_dashboard_stats(
            db,
            period=period.value,
            date_from=date_from,
            date_to=date_to
        )
        
        return dashboard_stats
        
    except Exception as e:
        logger.error(f"Get admin dashboard stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve admin dashboard statistics"
        )


@router.get("/admin/revenue", response_model=RevenueAnalyticsResponse)
async def get_admin_revenue_analytics(
    period: MetricPeriod = Query(MetricPeriod.DAY),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get admin revenue analytics
    """
    try:
        analytics = await AnalyticsService.get_revenue_analytics(
            db,
            period=period.value,
            date_from=date_from,
            date_to=date_to
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get admin revenue analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve revenue analytics"
        )


@router.get("/admin/users", response_model=UserAnalyticsResponse)
async def get_admin_user_analytics(
    period: MetricPeriod = Query(MetricPeriod.DAY),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    user_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get admin user analytics
    """
    try:
        analytics = await AnalyticsService.get_admin_user_analytics(
            db,
            period=period.value,
            date_from=date_from,
            date_to=date_to,
            user_id=user_id
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get admin user analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve user analytics"
        )


@router.get("/admin/performance", response_model=PerformanceAnalyticsResponse)
async def get_admin_performance_analytics(
    period: MetricPeriod = Query(MetricPeriod.DAY),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    service: Optional[str] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get admin performance analytics
    """
    try:
        analytics = await AnalyticsService.get_admin_performance_analytics(
            db,
            period=period.value,
            date_from=date_from,
            date_to=date_to,
            service=service
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get admin performance analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve performance analytics"
        )


@router.get("/admin/export")
async def get_admin_exports(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status_filter: Optional[str] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get admin export tasks
    """
    try:
        exports = await ReportService.get_admin_exports(
            db,
            skip=skip,
            limit=limit,
            status_filter=status_filter
        )
        
        return exports
        
    except Exception as e:
        logger.error(f"Get admin exports error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve export tasks"
        )
#!/usr/bin/env python3
"""
Analytics schemas
Pydantic models for analytics and reporting
"""

from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from uuid import UUID
from enum import Enum

from pydantic import BaseModel, Field, validator


class TimeRange(BaseModel):
    """Time range for analytics"""
    start_date: datetime
    end_date: datetime
    period: str = Field(..., regex="^(hour|day|week|month|quarter|year)$")


class MetricType(str, Enum):
    """Metric types"""
    COUNT = "count"
    SUM = "sum"
    AVERAGE = "average"
    PERCENTAGE = "percentage"
    RATE = "rate"


class AnalyticsFilter(BaseModel):
    """Analytics filter parameters"""
    user_id: Optional[UUID] = None
    conversation_id: Optional[UUID] = None
    message_type: Optional[str] = None
    ai_model: Optional[str] = None
    whatsapp_session: Optional[str] = None
    subscription_plan: Optional[str] = None
    service: Optional[str] = None
    status: Optional[str] = None


class MetricData(BaseModel):
    """Single metric data point"""
    timestamp: datetime
    value: Union[int, float]
    label: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class TimeSeriesData(BaseModel):
    """Time series data"""
    metric_name: str
    metric_type: MetricType
    data_points: List[MetricData]
    total: Optional[Union[int, float]] = None
    average: Optional[float] = None
    growth_rate: Optional[float] = None


class ChartData(BaseModel):
    """Chart data structure"""
    chart_type: str = Field(..., regex="^(line|bar|pie|area|scatter)$")
    title: str
    labels: List[str]
    datasets: List[Dict[str, Any]]
    options: Optional[Dict[str, Any]] = None


# Dashboard Analytics
class DashboardStatsResponse(BaseModel):
    """Dashboard statistics response"""
    overview: Dict[str, Any]
    charts: List[ChartData]
    metrics: List[TimeSeriesData]
    alerts: List[Dict[str, Any]] = []
    last_updated: datetime
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


# User Analytics
class UserAnalyticsResponse(BaseModel):
    """User analytics response"""
    user_stats: Dict[str, Any]
    activity_timeline: TimeSeriesData
    usage_patterns: Dict[str, Any]
    engagement_metrics: Dict[str, Any]
    growth_metrics: Dict[str, Any]
    charts: List[ChartData]


# Conversation Analytics
class ConversationAnalyticsResponse(BaseModel):
    """Conversation analytics response"""
    conversation_stats: Dict[str, Any]
    message_flow: TimeSeriesData
    response_times: Dict[str, Any]
    satisfaction_scores: Dict[str, Any]
    topic_analysis: Dict[str, Any]
    charts: List[ChartData]


# Message Analytics
class MessageAnalyticsResponse(BaseModel):
    """Message analytics response"""
    message_stats: Dict[str, Any]
    message_types: Dict[str, Any]
    delivery_rates: Dict[str, Any]
    error_rates: Dict[str, Any]
    volume_trends: TimeSeriesData
    charts: List[ChartData]


# AI Analytics
class AIAnalyticsResponse(BaseModel):
    """AI analytics response"""
    ai_stats: Dict[str, Any]
    model_usage: Dict[str, Any]
    performance_metrics: Dict[str, Any]
    cost_analysis: Dict[str, Any]
    accuracy_metrics: Dict[str, Any]
    usage_trends: TimeSeriesData
    charts: List[ChartData]


# WhatsApp Analytics
class WhatsAppAnalyticsResponse(BaseModel):
    """WhatsApp analytics response"""
    whatsapp_stats: Dict[str, Any]
    session_metrics: Dict[str, Any]
    connection_health: Dict[str, Any]
    message_delivery: Dict[str, Any]
    webhook_stats: Dict[str, Any]
    charts: List[ChartData]


# Subscription Analytics
class SubscriptionAnalyticsResponse(BaseModel):
    """Subscription analytics response"""
    subscription_stats: Dict[str, Any]
    plan_distribution: Dict[str, Any]
    churn_analysis: Dict[str, Any]
    upgrade_patterns: Dict[str, Any]
    revenue_impact: Dict[str, Any]
    charts: List[ChartData]


# Revenue Analytics
class RevenueAnalyticsResponse(BaseModel):
    """Revenue analytics response"""
    revenue_stats: Dict[str, Any]
    revenue_trends: TimeSeriesData
    plan_revenue: Dict[str, Any]
    mrr_analysis: Dict[str, Any]
    forecasting: Dict[str, Any]
    charts: List[ChartData]


# Usage Analytics
class UsageAnalyticsResponse(BaseModel):
    """Usage analytics response"""
    usage_stats: Dict[str, Any]
    service_usage: Dict[str, Any]
    quota_utilization: Dict[str, Any]
    peak_usage_times: Dict[str, Any]
    usage_trends: TimeSeriesData
    charts: List[ChartData]


# Performance Analytics
class PerformanceAnalyticsResponse(BaseModel):
    """Performance analytics response"""
    performance_stats: Dict[str, Any]
    response_times: Dict[str, Any]
    throughput_metrics: Dict[str, Any]
    error_rates: Dict[str, Any]
    availability_metrics: Dict[str, Any]
    performance_trends: TimeSeriesData
    charts: List[ChartData]


# Real-time Stats
class RealtimeStatsResponse(BaseModel):
    """Real-time statistics response"""
    active_users: int
    active_conversations: int
    messages_per_minute: float
    ai_requests_per_minute: float
    system_health: Dict[str, Any]
    alerts: List[Dict[str, Any]]
    last_updated: datetime


# Export Models
class ExportFormat(str, Enum):
    """Export formats"""
    PDF = "pdf"
    CSV = "csv"
    EXCEL = "xlsx"
    JSON = "json"


class ExportRequest(BaseModel):
    """Export request"""
    report_type: str = Field(..., regex="^(dashboard|users|conversations|messages|ai|whatsapp|subscriptions|revenue|usage|performance)$")
    format: ExportFormat
    time_range: TimeRange
    filters: Optional[AnalyticsFilter] = None
    include_charts: bool = True
    include_raw_data: bool = False
    email_delivery: bool = False
    
    @validator('time_range')
    def validate_time_range(cls, v):
        if v.end_date <= v.start_date:
            raise ValueError('End date must be after start date')
        return v


class ExportStatus(str, Enum):
    """Export task status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"


class ExportResponse(BaseModel):
    """Export response"""
    task_id: UUID
    status: ExportStatus
    progress: Optional[int] = None  # 0-100
    message: Optional[str] = None
    download_url: Optional[str] = None
    expires_at: Optional[datetime] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    file_size: Optional[int] = None
    error_message: Optional[str] = None


# Comparison Models
class ComparisonPeriod(BaseModel):
    """Comparison period"""
    current: TimeRange
    previous: TimeRange
    comparison_type: str = Field(..., regex="^(period|year_over_year|month_over_month)$")


class ComparisonMetric(BaseModel):
    """Comparison metric"""
    metric_name: str
    current_value: Union[int, float]
    previous_value: Union[int, float]
    change_value: Union[int, float]
    change_percentage: float
    trend: str = Field(..., regex="^(up|down|stable)$")


class ComparisonAnalytics(BaseModel):
    """Comparison analytics"""
    comparison_period: ComparisonPeriod
    metrics: List[ComparisonMetric]
    insights: List[str]
    recommendations: List[str]


# Alert Models
class AlertSeverity(str, Enum):
    """Alert severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AnalyticsAlert(BaseModel):
    """Analytics alert"""
    id: UUID
    title: str
    message: str
    severity: AlertSeverity
    metric_name: str
    threshold_value: Union[int, float]
    current_value: Union[int, float]
    created_at: datetime
    acknowledged: bool = False
    metadata: Optional[Dict[str, Any]] = None


# Insight Models
class InsightType(str, Enum):
    """Insight types"""
    TREND = "trend"
    ANOMALY = "anomaly"
    OPPORTUNITY = "opportunity"
    RISK = "risk"
    RECOMMENDATION = "recommendation"


class AnalyticsInsight(BaseModel):
    """Analytics insight"""
    id: UUID
    type: InsightType
    title: str
    description: str
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    impact_score: float = Field(..., ge=0.0, le=1.0)
    related_metrics: List[str]
    action_items: List[str]
    created_at: datetime
    metadata: Optional[Dict[str, Any]] = None


# Forecast Models
class ForecastData(BaseModel):
    """Forecast data point"""
    timestamp: datetime
    predicted_value: float
    confidence_interval_lower: float
    confidence_interval_upper: float
    actual_value: Optional[float] = None


class ForecastAnalytics(BaseModel):
    """Forecast analytics"""
    metric_name: str
    forecast_period: TimeRange
    forecast_data: List[ForecastData]
    model_accuracy: float
    trend_direction: str = Field(..., regex="^(increasing|decreasing|stable)$")
    seasonal_patterns: Dict[str, Any]
    confidence_level: float


# Custom Dashboard Models
class DashboardWidget(BaseModel):
    """Dashboard widget configuration"""
    id: UUID
    type: str = Field(..., regex="^(metric|chart|table|alert|insight)$")
    title: str
    position: Dict[str, int]  # {x, y, width, height}
    config: Dict[str, Any]
    data_source: str
    refresh_interval: int = 300  # seconds
    visible: bool = True


class CustomDashboard(BaseModel):
    """Custom dashboard configuration"""
    id: UUID
    name: str
    description: Optional[str] = None
    widgets: List[DashboardWidget]
    layout: Dict[str, Any]
    is_default: bool = False
    is_public: bool = False
    created_by: UUID
    created_at: datetime
    updated_at: datetime


class DashboardTemplate(BaseModel):
    """Dashboard template"""
    id: UUID
    name: str
    description: str
    category: str
    widgets: List[Dict[str, Any]]
    preview_image: Optional[str] = None
    is_premium: bool = False
    usage_count: int = 0
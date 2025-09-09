#!/usr/bin/env python3
"""
Analytics service
Business logic for analytics and reporting
"""

import logging
from typing import Dict, List, Optional, Any, Union
from datetime import datetime, timedelta
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, text
from collections import defaultdict
import json
import asyncio
from concurrent.futures import ThreadPoolExecutor

from app.core.database import get_db
from app.core.cache import cache_manager
from app.models.user import User
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.subscription import Subscription, SubscriptionPlan
from app.models.whatsapp_session import WhatsAppSession
from app.models.ai_usage import AIUsage
from app.schemas.analytics import (
    TimeRange, AnalyticsFilter, MetricData, TimeSeriesData,
    ChartData, DashboardStatsResponse, UserAnalyticsResponse,
    ConversationAnalyticsResponse, MessageAnalyticsResponse,
    AIAnalyticsResponse, WhatsAppAnalyticsResponse,
    SubscriptionAnalyticsResponse, RevenueAnalyticsResponse,
    UsageAnalyticsResponse, PerformanceAnalyticsResponse,
    RealtimeStatsResponse, ComparisonAnalytics, ComparisonPeriod,
    ComparisonMetric, AnalyticsInsight, ForecastAnalytics,
    AnalyticsAlert
)

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Analytics service for generating reports and statistics"""
    
    def __init__(self, db: Session):
        self.db = db
        self.cache_ttl = 300  # 5 minutes
        
    async def get_dashboard_stats(
        self,
        user_id: Optional[UUID] = None,
        time_range: Optional[TimeRange] = None,
        is_admin: bool = False
    ) -> DashboardStatsResponse:
        """Get dashboard statistics"""
        try:
            cache_key = f"dashboard_stats:{user_id}:{is_admin}:{time_range.start_date if time_range else 'all'}:{time_range.end_date if time_range else 'all'}"
            
            # Try cache first
            cached_data = await cache_manager.get(cache_key)
            if cached_data:
                return DashboardStatsResponse(**cached_data)
            
            # Set default time range if not provided
            if not time_range:
                end_date = datetime.utcnow()
                start_date = end_date - timedelta(days=30)
                time_range = TimeRange(
                    start_date=start_date,
                    end_date=end_date,
                    period="day"
                )
            
            # Get overview stats
            overview = await self._get_overview_stats(user_id, time_range, is_admin)
            
            # Get charts
            charts = await self._get_dashboard_charts(user_id, time_range, is_admin)
            
            # Get metrics
            metrics = await self._get_dashboard_metrics(user_id, time_range, is_admin)
            
            # Get alerts
            alerts = await self._get_dashboard_alerts(user_id, is_admin)
            
            result = DashboardStatsResponse(
                overview=overview,
                charts=charts,
                metrics=metrics,
                alerts=alerts,
                last_updated=datetime.utcnow()
            )
            
            # Cache result
            await cache_manager.set(cache_key, result.dict(), ttl=self.cache_ttl)
            
            return result
            
        except Exception as e:
            logger.error(f"Error getting dashboard stats: {str(e)}")
            raise
    
    async def get_user_analytics(
        self,
        user_id: Optional[UUID] = None,
        time_range: Optional[TimeRange] = None,
        filters: Optional[AnalyticsFilter] = None
    ) -> UserAnalyticsResponse:
        """Get user analytics"""
        try:
            # User statistics
            user_stats = await self._get_user_stats(user_id, time_range, filters)
            
            # Activity timeline
            activity_timeline = await self._get_user_activity_timeline(user_id, time_range)
            
            # Usage patterns
            usage_patterns = await self._get_user_usage_patterns(user_id, time_range)
            
            # Engagement metrics
            engagement_metrics = await self._get_user_engagement_metrics(user_id, time_range)
            
            # Growth metrics
            growth_metrics = await self._get_user_growth_metrics(user_id, time_range)
            
            # Charts
            charts = await self._get_user_charts(user_id, time_range)
            
            return UserAnalyticsResponse(
                user_stats=user_stats,
                activity_timeline=activity_timeline,
                usage_patterns=usage_patterns,
                engagement_metrics=engagement_metrics,
                growth_metrics=growth_metrics,
                charts=charts
            )
            
        except Exception as e:
            logger.error(f"Error getting user analytics: {str(e)}")
            raise
    
    async def get_conversation_analytics(
        self,
        user_id: Optional[UUID] = None,
        time_range: Optional[TimeRange] = None,
        filters: Optional[AnalyticsFilter] = None
    ) -> ConversationAnalyticsResponse:
        """Get conversation analytics"""
        try:
            # Conversation statistics
            conversation_stats = await self._get_conversation_stats(user_id, time_range, filters)
            
            # Message flow
            message_flow = await self._get_message_flow(user_id, time_range, filters)
            
            # Response times
            response_times = await self._get_response_times(user_id, time_range, filters)
            
            # Satisfaction scores
            satisfaction_scores = await self._get_satisfaction_scores(user_id, time_range, filters)
            
            # Topic analysis
            topic_analysis = await self._get_topic_analysis(user_id, time_range, filters)
            
            # Charts
            charts = await self._get_conversation_charts(user_id, time_range, filters)
            
            return ConversationAnalyticsResponse(
                conversation_stats=conversation_stats,
                message_flow=message_flow,
                response_times=response_times,
                satisfaction_scores=satisfaction_scores,
                topic_analysis=topic_analysis,
                charts=charts
            )
            
        except Exception as e:
            logger.error(f"Error getting conversation analytics: {str(e)}")
            raise
    
    async def get_message_analytics(
        self,
        user_id: Optional[UUID] = None,
        time_range: Optional[TimeRange] = None,
        filters: Optional[AnalyticsFilter] = None
    ) -> MessageAnalyticsResponse:
        """Get message analytics"""
        try:
            # Message statistics
            message_stats = await self._get_message_stats(user_id, time_range, filters)
            
            # Message types
            message_types = await self._get_message_types(user_id, time_range, filters)
            
            # Delivery rates
            delivery_rates = await self._get_delivery_rates(user_id, time_range, filters)
            
            # Error rates
            error_rates = await self._get_error_rates(user_id, time_range, filters)
            
            # Volume trends
            volume_trends = await self._get_volume_trends(user_id, time_range, filters)
            
            # Charts
            charts = await self._get_message_charts(user_id, time_range, filters)
            
            return MessageAnalyticsResponse(
                message_stats=message_stats,
                message_types=message_types,
                delivery_rates=delivery_rates,
                error_rates=error_rates,
                volume_trends=volume_trends,
                charts=charts
            )
            
        except Exception as e:
            logger.error(f"Error getting message analytics: {str(e)}")
            raise
    
    async def get_ai_analytics(
        self,
        user_id: Optional[UUID] = None,
        time_range: Optional[TimeRange] = None,
        filters: Optional[AnalyticsFilter] = None
    ) -> AIAnalyticsResponse:
        """Get AI analytics"""
        try:
            # AI statistics
            ai_stats = await self._get_ai_stats(user_id, time_range, filters)
            
            # Model usage
            model_usage = await self._get_model_usage(user_id, time_range, filters)
            
            # Performance metrics
            performance_metrics = await self._get_ai_performance_metrics(user_id, time_range, filters)
            
            # Cost analysis
            cost_analysis = await self._get_cost_analysis(user_id, time_range, filters)
            
            # Accuracy metrics
            accuracy_metrics = await self._get_accuracy_metrics(user_id, time_range, filters)
            
            # Usage trends
            usage_trends = await self._get_ai_usage_trends(user_id, time_range, filters)
            
            # Charts
            charts = await self._get_ai_charts(user_id, time_range, filters)
            
            return AIAnalyticsResponse(
                ai_stats=ai_stats,
                model_usage=model_usage,
                performance_metrics=performance_metrics,
                cost_analysis=cost_analysis,
                accuracy_metrics=accuracy_metrics,
                usage_trends=usage_trends,
                charts=charts
            )
            
        except Exception as e:
            logger.error(f"Error getting AI analytics: {str(e)}")
            raise
    
    async def get_whatsapp_analytics(
        self,
        user_id: Optional[UUID] = None,
        time_range: Optional[TimeRange] = None,
        filters: Optional[AnalyticsFilter] = None
    ) -> WhatsAppAnalyticsResponse:
        """Get WhatsApp analytics"""
        try:
            # WhatsApp statistics
            whatsapp_stats = await self._get_whatsapp_stats(user_id, time_range, filters)
            
            # Session metrics
            session_metrics = await self._get_session_metrics(user_id, time_range, filters)
            
            # Connection health
            connection_health = await self._get_connection_health(user_id, time_range, filters)
            
            # Message delivery
            message_delivery = await self._get_whatsapp_message_delivery(user_id, time_range, filters)
            
            # Webhook stats
            webhook_stats = await self._get_webhook_stats(user_id, time_range, filters)
            
            # Charts
            charts = await self._get_whatsapp_charts(user_id, time_range, filters)
            
            return WhatsAppAnalyticsResponse(
                whatsapp_stats=whatsapp_stats,
                session_metrics=session_metrics,
                connection_health=connection_health,
                message_delivery=message_delivery,
                webhook_stats=webhook_stats,
                charts=charts
            )
            
        except Exception as e:
            logger.error(f"Error getting WhatsApp analytics: {str(e)}")
            raise
    
    async def get_subscription_analytics(
        self,
        user_id: Optional[UUID] = None,
        time_range: Optional[TimeRange] = None,
        filters: Optional[AnalyticsFilter] = None
    ) -> SubscriptionAnalyticsResponse:
        """Get subscription analytics"""
        try:
            # Subscription statistics
            subscription_stats = await self._get_subscription_stats(user_id, time_range, filters)
            
            # Plan distribution
            plan_distribution = await self._get_plan_distribution(user_id, time_range, filters)
            
            # Churn analysis
            churn_analysis = await self._get_churn_analysis(user_id, time_range, filters)
            
            # Upgrade patterns
            upgrade_patterns = await self._get_upgrade_patterns(user_id, time_range, filters)
            
            # Revenue impact
            revenue_impact = await self._get_revenue_impact(user_id, time_range, filters)
            
            # Charts
            charts = await self._get_subscription_charts(user_id, time_range, filters)
            
            return SubscriptionAnalyticsResponse(
                subscription_stats=subscription_stats,
                plan_distribution=plan_distribution,
                churn_analysis=churn_analysis,
                upgrade_patterns=upgrade_patterns,
                revenue_impact=revenue_impact,
                charts=charts
            )
            
        except Exception as e:
            logger.error(f"Error getting subscription analytics: {str(e)}")
            raise
    
    async def get_revenue_analytics(
        self,
        time_range: Optional[TimeRange] = None,
        filters: Optional[AnalyticsFilter] = None
    ) -> RevenueAnalyticsResponse:
        """Get revenue analytics (admin only)"""
        try:
            # Revenue statistics
            revenue_stats = await self._get_revenue_stats(time_range, filters)
            
            # Revenue trends
            revenue_trends = await self._get_revenue_trends(time_range, filters)
            
            # Plan revenue
            plan_revenue = await self._get_plan_revenue(time_range, filters)
            
            # MRR analysis
            mrr_analysis = await self._get_mrr_analysis(time_range, filters)
            
            # Forecasting
            forecasting = await self._get_revenue_forecasting(time_range, filters)
            
            # Charts
            charts = await self._get_revenue_charts(time_range, filters)
            
            return RevenueAnalyticsResponse(
                revenue_stats=revenue_stats,
                revenue_trends=revenue_trends,
                plan_revenue=plan_revenue,
                mrr_analysis=mrr_analysis,
                forecasting=forecasting,
                charts=charts
            )
            
        except Exception as e:
            logger.error(f"Error getting revenue analytics: {str(e)}")
            raise
    
    async def get_usage_analytics(
        self,
        user_id: Optional[UUID] = None,
        time_range: Optional[TimeRange] = None,
        filters: Optional[AnalyticsFilter] = None
    ) -> UsageAnalyticsResponse:
        """Get usage analytics"""
        try:
            # Usage statistics
            usage_stats = await self._get_usage_stats(user_id, time_range, filters)
            
            # Service usage
            service_usage = await self._get_service_usage(user_id, time_range, filters)
            
            # Quota utilization
            quota_utilization = await self._get_quota_utilization(user_id, time_range, filters)
            
            # Peak usage times
            peak_usage_times = await self._get_peak_usage_times(user_id, time_range, filters)
            
            # Usage trends
            usage_trends = await self._get_usage_trends(user_id, time_range, filters)
            
            # Charts
            charts = await self._get_usage_charts(user_id, time_range, filters)
            
            return UsageAnalyticsResponse(
                usage_stats=usage_stats,
                service_usage=service_usage,
                quota_utilization=quota_utilization,
                peak_usage_times=peak_usage_times,
                usage_trends=usage_trends,
                charts=charts
            )
            
        except Exception as e:
            logger.error(f"Error getting usage analytics: {str(e)}")
            raise
    
    async def get_performance_analytics(
        self,
        time_range: Optional[TimeRange] = None,
        filters: Optional[AnalyticsFilter] = None
    ) -> PerformanceAnalyticsResponse:
        """Get performance analytics (admin only)"""
        try:
            # Performance statistics
            performance_stats = await self._get_performance_stats(time_range, filters)
            
            # Response times
            response_times = await self._get_system_response_times(time_range, filters)
            
            # Throughput metrics
            throughput_metrics = await self._get_throughput_metrics(time_range, filters)
            
            # Error rates
            error_rates = await self._get_system_error_rates(time_range, filters)
            
            # Availability metrics
            availability_metrics = await self._get_availability_metrics(time_range, filters)
            
            # Performance trends
            performance_trends = await self._get_performance_trends(time_range, filters)
            
            # Charts
            charts = await self._get_performance_charts(time_range, filters)
            
            return PerformanceAnalyticsResponse(
                performance_stats=performance_stats,
                response_times=response_times,
                throughput_metrics=throughput_metrics,
                error_rates=error_rates,
                availability_metrics=availability_metrics,
                performance_trends=performance_trends,
                charts=charts
            )
            
        except Exception as e:
            logger.error(f"Error getting performance analytics: {str(e)}")
            raise
    
    async def get_realtime_stats(
        self,
        user_id: Optional[UUID] = None,
        is_admin: bool = False
    ) -> RealtimeStatsResponse:
        """Get real-time statistics"""
        try:
            # Active users
            active_users = await self._get_active_users_count(user_id, is_admin)
            
            # Active conversations
            active_conversations = await self._get_active_conversations_count(user_id, is_admin)
            
            # Messages per minute
            messages_per_minute = await self._get_messages_per_minute(user_id, is_admin)
            
            # AI requests per minute
            ai_requests_per_minute = await self._get_ai_requests_per_minute(user_id, is_admin)
            
            # System health
            system_health = await self._get_system_health(is_admin)
            
            # Alerts
            alerts = await self._get_realtime_alerts(user_id, is_admin)
            
            return RealtimeStatsResponse(
                active_users=active_users,
                active_conversations=active_conversations,
                messages_per_minute=messages_per_minute,
                ai_requests_per_minute=ai_requests_per_minute,
                system_health=system_health,
                alerts=alerts,
                last_updated=datetime.utcnow()
            )
            
        except Exception as e:
            logger.error(f"Error getting realtime stats: {str(e)}")
            raise
    
    # Helper methods for data aggregation
    async def _get_overview_stats(
        self,
        user_id: Optional[UUID],
        time_range: TimeRange,
        is_admin: bool
    ) -> Dict[str, Any]:
        """Get overview statistics"""
        stats = {}
        
        # Base query conditions
        conditions = []
        if time_range:
            conditions.append(func.date(User.created_at) >= time_range.start_date.date())
            conditions.append(func.date(User.created_at) <= time_range.end_date.date())
        
        if not is_admin and user_id:
            conditions.append(User.id == user_id)
        
        # Total users
        user_query = self.db.query(func.count(User.id))
        if conditions:
            user_query = user_query.filter(and_(*conditions))
        stats['total_users'] = user_query.scalar() or 0
        
        # Active users (last 30 days)
        active_date = datetime.utcnow() - timedelta(days=30)
        active_conditions = conditions + [User.last_login >= active_date]
        active_query = self.db.query(func.count(User.id))
        if active_conditions:
            active_query = active_query.filter(and_(*active_conditions))
        stats['active_users'] = active_query.scalar() or 0
        
        # Total conversations
        conv_conditions = []
        if time_range:
            conv_conditions.append(func.date(Conversation.created_at) >= time_range.start_date.date())
            conv_conditions.append(func.date(Conversation.created_at) <= time_range.end_date.date())
        
        if not is_admin and user_id:
            conv_conditions.append(Conversation.user_id == user_id)
        
        conv_query = self.db.query(func.count(Conversation.id))
        if conv_conditions:
            conv_query = conv_query.filter(and_(*conv_conditions))
        stats['total_conversations'] = conv_query.scalar() or 0
        
        # Total messages
        msg_conditions = []
        if time_range:
            msg_conditions.append(func.date(Message.created_at) >= time_range.start_date.date())
            msg_conditions.append(func.date(Message.created_at) <= time_range.end_date.date())
        
        if not is_admin and user_id:
            msg_conditions.append(Message.user_id == user_id)
        
        msg_query = self.db.query(func.count(Message.id))
        if msg_conditions:
            msg_query = msg_query.filter(and_(*msg_conditions))
        stats['total_messages'] = msg_query.scalar() or 0
        
        # AI requests
        ai_conditions = []
        if time_range:
            ai_conditions.append(func.date(AIUsage.created_at) >= time_range.start_date.date())
            ai_conditions.append(func.date(AIUsage.created_at) <= time_range.end_date.date())
        
        if not is_admin and user_id:
            ai_conditions.append(AIUsage.user_id == user_id)
        
        ai_query = self.db.query(func.count(AIUsage.id))
        if ai_conditions:
            ai_query = ai_query.filter(and_(*ai_conditions))
        stats['total_ai_requests'] = ai_query.scalar() or 0
        
        return stats
    
    async def _get_dashboard_charts(
        self,
        user_id: Optional[UUID],
        time_range: TimeRange,
        is_admin: bool
    ) -> List[ChartData]:
        """Get dashboard charts"""
        charts = []
        
        # User growth chart
        user_growth_data = await self._get_user_growth_data(user_id, time_range, is_admin)
        charts.append(ChartData(
            chart_type="line",
            title="User Growth",
            labels=[point.timestamp.strftime("%Y-%m-%d") for point in user_growth_data],
            datasets=[{
                "label": "New Users",
                "data": [point.value for point in user_growth_data],
                "borderColor": "#3B82F6",
                "backgroundColor": "rgba(59, 130, 246, 0.1)"
            }]
        ))
        
        # Message volume chart
        message_volume_data = await self._get_message_volume_data(user_id, time_range, is_admin)
        charts.append(ChartData(
            chart_type="bar",
            title="Message Volume",
            labels=[point.timestamp.strftime("%Y-%m-%d") for point in message_volume_data],
            datasets=[{
                "label": "Messages",
                "data": [point.value for point in message_volume_data],
                "backgroundColor": "#10B981"
            }]
        ))
        
        return charts
    
    async def _get_dashboard_metrics(
        self,
        user_id: Optional[UUID],
        time_range: TimeRange,
        is_admin: bool
    ) -> List[TimeSeriesData]:
        """Get dashboard metrics"""
        metrics = []
        
        # User activity metric
        user_activity_data = await self._get_user_activity_data(user_id, time_range, is_admin)
        metrics.append(TimeSeriesData(
            metric_name="user_activity",
            metric_type="count",
            data_points=user_activity_data,
            total=sum(point.value for point in user_activity_data),
            average=sum(point.value for point in user_activity_data) / len(user_activity_data) if user_activity_data else 0
        ))
        
        return metrics
    
    async def _get_dashboard_alerts(
        self,
        user_id: Optional[UUID],
        is_admin: bool
    ) -> List[Dict[str, Any]]:
        """Get dashboard alerts"""
        alerts = []
        
        # Check for system alerts (admin only)
        if is_admin:
            # High error rate alert
            error_rate = await self._get_current_error_rate()
            if error_rate > 0.05:  # 5% threshold
                alerts.append({
                    "type": "error",
                    "title": "High Error Rate",
                    "message": f"Current error rate is {error_rate:.2%}",
                    "severity": "warning"
                })
        
        # User-specific alerts
        if user_id:
            # Quota usage alert
            quota_usage = await self._get_user_quota_usage(user_id)
            if quota_usage > 0.8:  # 80% threshold
                alerts.append({
                    "type": "quota",
                    "title": "Quota Usage High",
                    "message": f"You've used {quota_usage:.1%} of your quota",
                    "severity": "warning"
                })
        
        return alerts
    
    # Placeholder methods for specific analytics (to be implemented)
    async def _get_user_stats(self, user_id, time_range, filters):
        return {"placeholder": "user_stats"}
    
    async def _get_user_activity_timeline(self, user_id, time_range):
        return TimeSeriesData(metric_name="activity", metric_type="count", data_points=[])
    
    async def _get_user_usage_patterns(self, user_id, time_range):
        return {"placeholder": "usage_patterns"}
    
    async def _get_user_engagement_metrics(self, user_id, time_range):
        return {"placeholder": "engagement_metrics"}
    
    async def _get_user_growth_metrics(self, user_id, time_range):
        return {"placeholder": "growth_metrics"}
    
    async def _get_user_charts(self, user_id, time_range):
        return []
    
    # Additional placeholder methods...
    async def _get_conversation_stats(self, user_id, time_range, filters):
        return {"placeholder": "conversation_stats"}
    
    async def _get_message_flow(self, user_id, time_range, filters):
        return TimeSeriesData(metric_name="message_flow", metric_type="count", data_points=[])
    
    async def _get_response_times(self, user_id, time_range, filters):
        return {"placeholder": "response_times"}
    
    async def _get_satisfaction_scores(self, user_id, time_range, filters):
        return {"placeholder": "satisfaction_scores"}
    
    async def _get_topic_analysis(self, user_id, time_range, filters):
        return {"placeholder": "topic_analysis"}
    
    async def _get_conversation_charts(self, user_id, time_range, filters):
        return []
    
    # Continue with other placeholder methods...
    async def _get_message_stats(self, user_id, time_range, filters):
        return {"placeholder": "message_stats"}
    
    async def _get_message_types(self, user_id, time_range, filters):
        return {"placeholder": "message_types"}
    
    async def _get_delivery_rates(self, user_id, time_range, filters):
        return {"placeholder": "delivery_rates"}
    
    async def _get_error_rates(self, user_id, time_range, filters):
        return {"placeholder": "error_rates"}
    
    async def _get_volume_trends(self, user_id, time_range, filters):
        return TimeSeriesData(metric_name="volume_trends", metric_type="count", data_points=[])
    
    async def _get_message_charts(self, user_id, time_range, filters):
        return []
    
    # AI Analytics placeholders
    async def _get_ai_stats(self, user_id, time_range, filters):
        return {"placeholder": "ai_stats"}
    
    async def _get_model_usage(self, user_id, time_range, filters):
        return {"placeholder": "model_usage"}
    
    async def _get_ai_performance_metrics(self, user_id, time_range, filters):
        return {"placeholder": "ai_performance_metrics"}
    
    async def _get_cost_analysis(self, user_id, time_range, filters):
        return {"placeholder": "cost_analysis"}
    
    async def _get_accuracy_metrics(self, user_id, time_range, filters):
        return {"placeholder": "accuracy_metrics"}
    
    async def _get_ai_usage_trends(self, user_id, time_range, filters):
        return TimeSeriesData(metric_name="ai_usage_trends", metric_type="count", data_points=[])
    
    async def _get_ai_charts(self, user_id, time_range, filters):
        return []
    
    # Continue with other service methods...
    # (Additional methods would be implemented here)
    
    async def _get_user_growth_data(self, user_id, time_range, is_admin):
        return []
    
    async def _get_message_volume_data(self, user_id, time_range, is_admin):
        return []
    
    async def _get_user_activity_data(self, user_id, time_range, is_admin):
        return []
    
    async def _get_current_error_rate(self):
        return 0.0
    
    async def _get_user_quota_usage(self, user_id):
        return 0.0
    
    async def _get_active_users_count(self, user_id, is_admin):
        return 0
    
    async def _get_active_conversations_count(self, user_id, is_admin):
        return 0
    
    async def _get_messages_per_minute(self, user_id, is_admin):
        return 0.0
    
    async def _get_ai_requests_per_minute(self, user_id, is_admin):
        return 0.0
    
    async def _get_system_health(self, is_admin):
        return {"status": "healthy"}
    
    async def _get_realtime_alerts(self, user_id, is_admin):
        return []


# Additional service methods would continue here...
# This is a comprehensive foundation for the analytics service
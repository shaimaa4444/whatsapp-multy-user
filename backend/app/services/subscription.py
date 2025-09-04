#!/usr/bin/env python3
"""
Subscription Service
Handles subscription management, billing, and usage tracking
"""

import asyncio
import json
from typing import List, Dict, Any, Optional, Union
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc, or_

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.subscription import (
    Subscription, SubscriptionPlan, SubscriptionStatus
)
from app.models.billing import Invoice, InvoiceStatus, UsageRecord
from app.models.user import User
from app.schemas.billing import (
    SubscriptionResponse,
    SubscriptionPlanResponse,
    SubscriptionCreate as SubscriptionCreateRequest,
    SubscriptionUpdate as SubscriptionUpdateRequest,
    InvoiceResponse,
    UsageResponse as UsageRecordResponse
)
from app.core.clients import StripeClient

settings = get_settings()
logger = get_logger(__name__)


class SubscriptionService:
    """Service for subscription and billing management"""
    
    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db
        self.settings = settings
        self.logger = logger
        
        # Initialize payment clients
        self.stripe_client = StripeClient()
    
    async def get_plans(self) -> List[SubscriptionPlanResponse]:
        """Get all available subscription plans"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            stmt = select(SubscriptionPlan).where(SubscriptionPlan.is_active == True)
            result = await self.db.execute(stmt)
            plans = result.scalars().all()
            
            return [
                SubscriptionPlanResponse(
                    id=plan.id,
                    name=plan.name,
                    description=plan.description,
                    price=plan.price,
                    currency=plan.currency,
                    billing_period=plan.billing_period,
                    features=plan.features,
                    limits=plan.limits,
                    is_popular=plan.is_popular,
                    is_active=plan.is_active,
                    created_at=plan.created_at
                )
                for plan in plans
            ]
            
        except Exception as e:
            self.logger.error(f"Error getting plans: {str(e)}")
            raise
    
    async def get_user_subscription(
        self,
        user_id: int
    ) -> Optional[SubscriptionResponse]:
        """Get user's current subscription"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            stmt = (
                select(Subscription)
                .where(Subscription.user_id == user_id)
                .where(Subscription.status.in_([SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING]))
                .order_by(desc(Subscription.created_at))
            )
            result = await self.db.execute(stmt)
            subscription = result.scalar_one_or_none()
            
            if not subscription:
                return None
            
            # Get plan details
            plan_stmt = select(SubscriptionPlan).where(SubscriptionPlan.id == subscription.plan_id)
            plan_result = await self.db.execute(plan_stmt)
            plan = plan_result.scalar_one_or_none()
            
            return SubscriptionResponse(
                id=subscription.id,
                user_id=subscription.user_id,
                plan_id=subscription.plan_id,
                plan_name=plan.name if plan else "Unknown",
                status=subscription.status,
                current_period_start=subscription.current_period_start,
                current_period_end=subscription.current_period_end,
                trial_end=subscription.trial_end,
                cancel_at_period_end=subscription.cancel_at_period_end,
                stripe_subscription_id=subscription.stripe_subscription_id,
                paypal_subscription_id=subscription.paypal_subscription_id,
                created_at=subscription.created_at,
                updated_at=subscription.updated_at
            )
            
        except Exception as e:
            self.logger.error(f"Error getting user subscription: {str(e)}")
            raise
    
    async def create_subscription(
        self,
        user_id: int,
        request: SubscriptionCreateRequest
    ) -> SubscriptionResponse:
        """Create new subscription"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Get plan details
            plan_stmt = select(SubscriptionPlan).where(SubscriptionPlan.id == request.plan_id)
            plan_result = await self.db.execute(plan_stmt)
            plan = plan_result.scalar_one_or_none()
            
            if not plan:
                raise ValueError("Subscription plan not found")
            
            # Check if user already has active subscription
            existing_subscription = await self.get_user_subscription(user_id)
            if existing_subscription:
                raise ValueError("User already has an active subscription")
            
            # Create subscription with payment provider
            if request.payment_method == "stripe":
                provider_subscription = await self._create_stripe_subscription(
                    user_id, plan, request.payment_method_id
                )
                stripe_subscription_id = provider_subscription['id']
                paypal_subscription_id = None
            elif request.payment_method == "paypal":
                provider_subscription = await self._create_paypal_subscription(
                    user_id, plan, request.payment_method_id
                )
                stripe_subscription_id = None
                paypal_subscription_id = provider_subscription['id']
            else:
                raise ValueError("Invalid payment method")
            
            # Create subscription record
            subscription = Subscription(
                user_id=user_id,
                plan_id=plan.id,
                status=SubscriptionStatus.ACTIVE,
                current_period_start=datetime.utcnow(),
                current_period_end=self._calculate_period_end(plan.billing_period),
                trial_end=self._calculate_trial_end() if request.trial_days else None,
                stripe_subscription_id=stripe_subscription_id,
                paypal_subscription_id=paypal_subscription_id,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            self.db.add(subscription)
            await self.db.commit()
            await self.db.refresh(subscription)
            
            return SubscriptionResponse(
                id=subscription.id,
                user_id=subscription.user_id,
                plan_id=subscription.plan_id,
                plan_name=plan.name,
                status=subscription.status,
                current_period_start=subscription.current_period_start,
                current_period_end=subscription.current_period_end,
                trial_end=subscription.trial_end,
                cancel_at_period_end=subscription.cancel_at_period_end,
                stripe_subscription_id=subscription.stripe_subscription_id,
                paypal_subscription_id=subscription.paypal_subscription_id,
                created_at=subscription.created_at,
                updated_at=subscription.updated_at
            )
            
        except Exception as e:
            self.logger.error(f"Error creating subscription: {str(e)}")
            raise
    
    async def update_subscription(
        self,
        user_id: int,
        request: SubscriptionUpdateRequest
    ) -> SubscriptionResponse:
        """Update existing subscription"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Get current subscription
            subscription = await self._get_user_subscription_record(user_id)
            if not subscription:
                raise ValueError("No active subscription found")
            
            # Update plan if requested
            if request.plan_id and request.plan_id != subscription.plan_id:
                new_plan = await self._get_plan(request.plan_id)
                if not new_plan:
                    raise ValueError("New subscription plan not found")
                
                # Update with payment provider
                if subscription.stripe_subscription_id:
                    await self.stripe_client.update_subscription(
                        subscription.stripe_subscription_id,
                        new_plan.stripe_price_id
                    )
                elif subscription.paypal_subscription_id:
                    await self.paypal_client.update_subscription(
                        subscription.paypal_subscription_id,
                        new_plan.paypal_plan_id
                    )
                
                subscription.plan_id = request.plan_id
            
            # Update other fields
            if request.cancel_at_period_end is not None:
                subscription.cancel_at_period_end = request.cancel_at_period_end
                
                # Update with payment provider
                if subscription.stripe_subscription_id:
                    await self.stripe_client.cancel_subscription(
                        subscription.stripe_subscription_id,
                        at_period_end=request.cancel_at_period_end
                    )
                elif subscription.paypal_subscription_id:
                    if request.cancel_at_period_end:
                        await self.paypal_client.cancel_subscription(
                            subscription.paypal_subscription_id
                        )
            
            subscription.updated_at = datetime.utcnow()
            await self.db.commit()
            
            # Get updated subscription with plan details
            return await self.get_user_subscription(user_id)
            
        except Exception as e:
            self.logger.error(f"Error updating subscription: {str(e)}")
            raise
    
    async def cancel_subscription(
        self,
        user_id: int,
        immediate: bool = False
    ) -> SubscriptionResponse:
        """Cancel user subscription"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            subscription = await self._get_user_subscription_record(user_id)
            if not subscription:
                raise ValueError("No active subscription found")
            
            # Cancel with payment provider
            if subscription.stripe_subscription_id:
                await self.stripe_client.cancel_subscription(
                    subscription.stripe_subscription_id,
                    at_period_end=not immediate
                )
            elif subscription.paypal_subscription_id:
                await self.paypal_client.cancel_subscription(
                    subscription.paypal_subscription_id
                )
            
            # Update subscription status
            if immediate:
                subscription.status = SubscriptionStatus.CANCELED
                subscription.current_period_end = datetime.utcnow()
            else:
                subscription.cancel_at_period_end = True
            
            subscription.updated_at = datetime.utcnow()
            await self.db.commit()
            
            return await self.get_user_subscription(user_id)
            
        except Exception as e:
            self.logger.error(f"Error canceling subscription: {str(e)}")
            raise
    
    async def record_usage(
        self,
        user_id: int,
        usage_type: str,
        quantity: int = 1,
        metadata: Optional[Dict[str, Any]] = None
    ) -> UsageRecordResponse:
        """Record usage for billing"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Get current subscription
            subscription = await self._get_user_subscription_record(user_id)
            if not subscription:
                # Create usage record even without subscription for tracking
                subscription_id = None
            else:
                subscription_id = subscription.id
            
            # Create usage record
            usage_record = UsageRecord(
                user_id=user_id,
                subscription_id=subscription_id,
                usage_type=usage_type,
                quantity=quantity,
                metadata=metadata or {},
                created_at=datetime.utcnow()
            )
            
            self.db.add(usage_record)
            await self.db.commit()
            await self.db.refresh(usage_record)
            
            return UsageRecordResponse(
                id=usage_record.id,
                user_id=usage_record.user_id,
                subscription_id=usage_record.subscription_id,
                usage_type=usage_record.usage_type,
                quantity=usage_record.quantity,
                metadata=usage_record.metadata,
                created_at=usage_record.created_at
            )
            
        except Exception as e:
            self.logger.error(f"Error recording usage: {str(e)}")
            raise
    
    async def get_user_invoices(
        self,
        user_id: int,
        limit: int = 10,
        offset: int = 0
    ) -> List[InvoiceResponse]:
        """Get user's invoices"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            stmt = (
                select(Invoice)
                .where(Invoice.user_id == user_id)
                .order_by(desc(Invoice.created_at))
                .limit(limit)
                .offset(offset)
            )
            result = await self.db.execute(stmt)
            invoices = result.scalars().all()
            
            return [
                InvoiceResponse(
                    id=invoice.id,
                    user_id=invoice.user_id,
                    subscription_id=invoice.subscription_id,
                    amount=invoice.amount,
                    currency=invoice.currency,
                    status=invoice.status,
                    stripe_invoice_id=invoice.stripe_invoice_id,
                    paypal_invoice_id=invoice.paypal_invoice_id,
                    invoice_url=invoice.invoice_url,
                    due_date=invoice.due_date,
                    paid_at=invoice.paid_at,
                    created_at=invoice.created_at
                )
                for invoice in invoices
            ]
            
        except Exception as e:
            self.logger.error(f"Error getting user invoices: {str(e)}")
            raise
    
    async def check_message_limit(self, user_id: int) -> bool:
        """Check if user can send more messages"""
        try:
            subscription = await self._get_user_subscription_record(user_id)
            if not subscription:
                # Free tier limits
                return await self._check_free_tier_limit(user_id, "message")
            
            plan = await self._get_plan(subscription.plan_id)
            if not plan or not plan.limits:
                return True
            
            message_limit = plan.limits.get('messages_per_month')
            if not message_limit:
                return True
            
            # Count current month usage
            current_usage = await self._get_monthly_usage(user_id, "message")
            return current_usage < message_limit
            
        except Exception as e:
            self.logger.error(f"Error checking message limit: {str(e)}")
            return False
    
    async def check_ai_limit(self, user_id: int) -> bool:
        """Check if user can use AI features"""
        try:
            subscription = await self._get_user_subscription_record(user_id)
            if not subscription:
                return await self._check_free_tier_limit(user_id, "ai_query")
            
            plan = await self._get_plan(subscription.plan_id)
            if not plan or not plan.limits:
                return True
            
            ai_limit = plan.limits.get('ai_queries_per_month')
            if not ai_limit:
                return True
            
            current_usage = await self._get_monthly_usage(user_id, "ai_query")
            return current_usage < ai_limit
            
        except Exception as e:
            self.logger.error(f"Error checking AI limit: {str(e)}")
            return False
    
    async def check_broadcast_limit(self, user_id: int, recipient_count: int) -> bool:
        """Check if user can send broadcast to specified number of recipients"""
        try:
            subscription = await self._get_user_subscription_record(user_id)
            if not subscription:
                return recipient_count <= 10  # Free tier limit
            
            plan = await self._get_plan(subscription.plan_id)
            if not plan or not plan.limits:
                return True
            
            broadcast_limit = plan.limits.get('broadcast_recipients_per_month')
            if not broadcast_limit:
                return True
            
            current_usage = await self._get_monthly_usage(user_id, "broadcast")
            return (current_usage + recipient_count) <= broadcast_limit
            
        except Exception as e:
            self.logger.error(f"Error checking broadcast limit: {str(e)}")
            return False
    
    async def record_message_usage(self, user_id: int) -> None:
        """Record message usage"""
        await self.record_usage(user_id, "message")
    
    async def record_ai_usage(self, user_id: int, tokens_used: int = 1) -> None:
        """Record AI usage"""
        await self.record_usage(
            user_id, 
            "ai_query", 
            quantity=tokens_used,
            metadata={'tokens': tokens_used}
        )
    
    async def record_broadcast_usage(self, user_id: int, recipient_count: int) -> None:
        """Record broadcast usage"""
        await self.record_usage(
            user_id, 
            "broadcast", 
            quantity=recipient_count,
            metadata={'recipients': recipient_count}
        )
    
    async def get_subscription_stats(self) -> Dict[str, Any]:
        """Get subscription statistics (admin only)"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Total subscriptions
            total_stmt = select(func.count(Subscription.id))
            total_result = await self.db.execute(total_stmt)
            total_subscriptions = total_result.scalar() or 0
            
            # Active subscriptions
            active_stmt = select(func.count(Subscription.id)).where(
                Subscription.status == SubscriptionStatus.ACTIVE
            )
            active_result = await self.db.execute(active_stmt)
            active_subscriptions = active_result.scalar() or 0
            
            # Monthly revenue
            current_month = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            revenue_stmt = (
                select(func.sum(Invoice.amount))
                .where(Invoice.status == InvoiceStatus.PAID)
                .where(Invoice.created_at >= current_month)
            )
            revenue_result = await self.db.execute(revenue_stmt)
            monthly_revenue = revenue_result.scalar() or Decimal('0')
            
            # Churn rate (canceled in last 30 days)
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            churn_stmt = select(func.count(Subscription.id)).where(
                and_(
                    Subscription.status == SubscriptionStatus.CANCELED,
                    Subscription.updated_at >= thirty_days_ago
                )
            )
            churn_result = await self.db.execute(churn_stmt)
            churned_subscriptions = churn_result.scalar() or 0
            
            churn_rate = (churned_subscriptions / max(total_subscriptions, 1)) * 100
            
            return {
                "total_subscriptions": total_subscriptions,
                "active_subscriptions": active_subscriptions,
                "monthly_revenue": float(monthly_revenue),
                "churn_rate": round(churn_rate, 2),
                "conversion_rate": 0.0,  # Would need more complex calculation
                "average_revenue_per_user": float(monthly_revenue / max(active_subscriptions, 1))
            }
            
        except Exception as e:
            self.logger.error(f"Error getting subscription stats: {str(e)}")
            raise
    
    # Private helper methods
    async def _get_user_subscription_record(self, user_id: int) -> Optional[Subscription]:
        """Get user's subscription record"""
        if not self.db:
            return None
        
        stmt = (
            select(Subscription)
            .where(Subscription.user_id == user_id)
            .where(Subscription.status.in_([SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING]))
            .order_by(desc(Subscription.created_at))
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def _get_plan(self, plan_id: int) -> Optional[SubscriptionPlan]:
        """Get subscription plan by ID"""
        if not self.db:
            return None
        
        stmt = select(SubscriptionPlan).where(SubscriptionPlan.id == plan_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def _get_monthly_usage(self, user_id: int, usage_type: str) -> int:
        """Get current month usage for user and type"""
        if not self.db:
            return 0
        
        current_month = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        stmt = (
            select(func.sum(UsageRecord.quantity))
            .where(UsageRecord.user_id == user_id)
            .where(UsageRecord.usage_type == usage_type)
            .where(UsageRecord.created_at >= current_month)
        )
        result = await self.db.execute(stmt)
        return result.scalar() or 0
    
    async def _check_free_tier_limit(self, user_id: int, usage_type: str) -> bool:
        """Check free tier limits"""
        free_limits = {
            "message": 100,
            "ai_query": 10,
            "broadcast": 5
        }
        
        limit = free_limits.get(usage_type, 0)
        if limit == 0:
            return False
        
        current_usage = await self._get_monthly_usage(user_id, usage_type)
        return current_usage < limit
    
    def _calculate_period_end(self, billing_period: str) -> datetime:
        """Calculate subscription period end"""
        now = datetime.utcnow()
        
        if billing_period == "monthly":
            return now + timedelta(days=30)
        elif billing_period == "yearly":
            return now + timedelta(days=365)
        else:
            return now + timedelta(days=30)  # Default to monthly
    
    def _calculate_trial_end(self, trial_days: int = 7) -> datetime:
        """Calculate trial end date"""
        return datetime.utcnow() + timedelta(days=trial_days)
    
    async def _create_stripe_subscription(
        self,
        user_id: int,
        plan: SubscriptionPlan,
        payment_method_id: str
    ) -> Dict[str, Any]:
        """Create Stripe subscription"""
        # Get user details
        user_stmt = select(User).where(User.id == user_id)
        user_result = await self.db.execute(user_stmt)
        user = user_result.scalar_one_or_none()
        
        if not user:
            raise ValueError("User not found")
        
        return await self.stripe_client.create_subscription(
            customer_email=user.email,
            price_id=plan.stripe_price_id,
            payment_method_id=payment_method_id
        )
    
    async def _create_paypal_subscription(
        self,
        user_id: int,
        plan: SubscriptionPlan,
        payment_method_id: str
    ) -> Dict[str, Any]:
        """Create PayPal subscription"""
        # Get user details
        user_stmt = select(User).where(User.id == user_id)
        user_result = await self.db.execute(user_stmt)
        user = user_result.scalar_one_or_none()
        
        if not user:
            raise ValueError("User not found")
        
        return await self.paypal_client.create_subscription(
            plan_id=plan.paypal_plan_id,
            subscriber_email=user.email
        )
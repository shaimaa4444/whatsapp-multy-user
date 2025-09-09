from sqlalchemy import Column, Integer, String, Boolean, DateTime, Numeric, Text, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime, timedelta
import enum

from app.database import Base

class SubscriptionStatus(enum.Enum):
    """Subscription status enumeration"""
    ACTIVE = "active"
    CANCELED = "canceled"
    PAST_DUE = "past_due"
    UNPAID = "unpaid"
    TRIALING = "trialing"
    INCOMPLETE = "incomplete"
    INCOMPLETE_EXPIRED = "incomplete_expired"
    PAUSED = "paused"

class BillingInterval(enum.Enum):
    """Billing interval enumeration"""
    MONTHLY = "monthly"
    YEARLY = "yearly"
    WEEKLY = "weekly"
    DAILY = "daily"

class SubscriptionPlan(Base):
    """Subscription plans configuration"""
    __tablename__ = "subscription_plans"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    display_name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    
    # Pricing
    price = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default='USD')
    billing_interval = Column(Enum(BillingInterval), nullable=False)
    
    # Stripe integration
    stripe_price_id = Column(String(255), unique=True, nullable=True)
    stripe_product_id = Column(String(255), nullable=True)
    
    # Plan features and limits
    monthly_message_limit = Column(Integer, default=100)
    file_storage_limit_mb = Column(Integer, default=100)
    ai_model_access = Column(String(500), default='gpt-3.5-turbo')  # JSON array of allowed models
    whatsapp_numbers_limit = Column(Integer, default=1)
    conversation_history_days = Column(Integer, default=30)
    
    # Features flags
    has_priority_support = Column(Boolean, default=False)
    has_analytics = Column(Boolean, default=False)
    has_custom_branding = Column(Boolean, default=False)
    has_api_access = Column(Boolean, default=False)
    has_webhook_support = Column(Boolean, default=False)
    has_bulk_messaging = Column(Boolean, default=False)
    has_advanced_ai = Column(Boolean, default=False)
    
    # Trial settings
    trial_days = Column(Integer, default=0)
    
    # Plan status
    is_active = Column(Boolean, default=True)
    is_popular = Column(Boolean, default=False)
    sort_order = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    subscriptions = relationship("Subscription")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<SubscriptionPlan(id={self.id}, name='{self.name}', price={self.price})>"
    
    @property
    def is_free(self):
        """Check if this is a free plan"""
        return self.price == 0
    
    @property
    def monthly_price(self):
        """Get monthly equivalent price"""
        if self.billing_interval == BillingInterval.MONTHLY:
            return self.price
        elif self.billing_interval == BillingInterval.YEARLY:
            return self.price / 12
        elif self.billing_interval == BillingInterval.WEEKLY:
            return self.price * 4.33  # Average weeks per month
        elif self.billing_interval == BillingInterval.DAILY:
            return self.price * 30
        return self.price
    
    @property
    def yearly_price(self):
        """Get yearly equivalent price"""
        if self.billing_interval == BillingInterval.YEARLY:
            return self.price
        elif self.billing_interval == BillingInterval.MONTHLY:
            return self.price * 12
        elif self.billing_interval == BillingInterval.WEEKLY:
            return self.price * 52
        elif self.billing_interval == BillingInterval.DAILY:
            return self.price * 365
        return self.price
    
    def get_features_list(self):
        """Get list of plan features"""
        features = []
        
        if self.monthly_message_limit > 0:
            if self.monthly_message_limit == 999999:
                features.append("رسائل غير محدودة")
            else:
                features.append(f"{self.monthly_message_limit:,} رسالة شهرياً")
        
        if self.file_storage_limit_mb > 0:
            if self.file_storage_limit_mb >= 1024:
                features.append(f"{self.file_storage_limit_mb // 1024} GB تخزين")
            else:
                features.append(f"{self.file_storage_limit_mb} MB تخزين")
        
        if self.whatsapp_numbers_limit > 1:
            features.append(f"{self.whatsapp_numbers_limit} أرقام واتساب")
        elif self.whatsapp_numbers_limit == 1:
            features.append("رقم واتساب واحد")
        
        if self.has_priority_support:
            features.append("دعم فني مميز")
        
        if self.has_analytics:
            features.append("تحليلات متقدمة")
        
        if self.has_custom_branding:
            features.append("علامة تجارية مخصصة")
        
        if self.has_api_access:
            features.append("وصول API")
        
        if self.has_webhook_support:
            features.append("دعم Webhooks")
        
        if self.has_bulk_messaging:
            features.append("رسائل جماعية")
        
        if self.has_advanced_ai:
            features.append("ذكاء اصطناعي متقدم")
        
        return features

class Subscription(Base):
    """User subscriptions"""
    __tablename__ = "subscriptions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    plan_id = Column(Integer, ForeignKey("subscription_plans.id"), nullable=False)
    
    # Stripe integration
    stripe_subscription_id = Column(String(255), unique=True, nullable=True)
    stripe_customer_id = Column(String(255), nullable=True)
    stripe_payment_method_id = Column(String(255), nullable=True)
    
    # Subscription details
    status = Column(Enum(SubscriptionStatus), default=SubscriptionStatus.ACTIVE)
    
    # Billing
    current_period_start = Column(DateTime(timezone=True), nullable=True)
    current_period_end = Column(DateTime(timezone=True), nullable=True)
    
    # Trial
    trial_start = Column(DateTime(timezone=True), nullable=True)
    trial_end = Column(DateTime(timezone=True), nullable=True)
    
    # Cancellation
    cancel_at_period_end = Column(Boolean, default=False)
    canceled_at = Column(DateTime(timezone=True), nullable=True)
    cancellation_reason = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")  # Removed back_populates temporarily
    plan = relationship("SubscriptionPlan")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<Subscription(id={self.id}, user_id={self.user_id}, plan='{self.plan.name if self.plan else None}', status='{self.status.value}')>"
    
    @property
    def is_active(self):
        """Check if subscription is active"""
        return self.status in [SubscriptionStatus.ACTIVE, SubscriptionStatus.TRIALING]
    
    @property
    def is_trial(self):
        """Check if subscription is in trial period"""
        return (
            self.status == SubscriptionStatus.TRIALING and
            self.trial_end and
            datetime.utcnow() < self.trial_end
        )
    
    @property
    def is_expired(self):
        """Check if subscription is expired"""
        if not self.current_period_end:
            return False
        return datetime.utcnow() > self.current_period_end
    
    @property
    def days_until_renewal(self):
        """Get days until next renewal"""
        if not self.current_period_end:
            return None
        
        delta = self.current_period_end - datetime.utcnow()
        return max(0, delta.days)
    
    @property
    def trial_days_remaining(self):
        """Get remaining trial days"""
        if not self.is_trial or not self.trial_end:
            return 0
        
        delta = self.trial_end - datetime.utcnow()
        return max(0, delta.days)
    
    def cancel(self, reason=None, immediate=False):
        """Cancel subscription"""
        self.cancel_at_period_end = not immediate
        self.cancellation_reason = reason
        self.canceled_at = datetime.utcnow()
        
        if immediate:
            self.status = SubscriptionStatus.CANCELED
            self.current_period_end = datetime.utcnow()
    
    def reactivate(self):
        """Reactivate canceled subscription"""
        if self.status == SubscriptionStatus.CANCELED:
            self.status = SubscriptionStatus.ACTIVE
            self.cancel_at_period_end = False
            self.canceled_at = None
            self.cancellation_reason = None
    
    def extend_trial(self, days):
        """Extend trial period"""
        if self.trial_end:
            self.trial_end += timedelta(days=days)
        else:
            self.trial_start = datetime.utcnow()
            self.trial_end = datetime.utcnow() + timedelta(days=days)
            self.status = SubscriptionStatus.TRIALING
    
    def update_from_stripe(self, stripe_subscription):
        """Update subscription from Stripe subscription object"""
        self.status = SubscriptionStatus(stripe_subscription.status)
        self.current_period_start = datetime.fromtimestamp(stripe_subscription.current_period_start)
        self.current_period_end = datetime.fromtimestamp(stripe_subscription.current_period_end)
        
        if stripe_subscription.trial_end:
            self.trial_end = datetime.fromtimestamp(stripe_subscription.trial_end)
        
        self.cancel_at_period_end = stripe_subscription.cancel_at_period_end
        
        if stripe_subscription.canceled_at:
            self.canceled_at = datetime.fromtimestamp(stripe_subscription.canceled_at)
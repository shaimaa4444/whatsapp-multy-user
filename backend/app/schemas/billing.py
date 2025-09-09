from pydantic import BaseModel, EmailStr, validator, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal
from enum import Enum

class BillingInterval(str, Enum):
    """Billing interval enumeration"""
    MONTHLY = "monthly"
    YEARLY = "yearly"
    WEEKLY = "weekly"
    DAILY = "daily"

class SubscriptionStatus(str, Enum):
    """Subscription status enumeration"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    CANCELED = "canceled"
    PAST_DUE = "past_due"
    TRIALING = "trialing"
    PAUSED = "paused"
    EXPIRED = "expired"

class PaymentStatus(str, Enum):
    """Payment status enumeration"""
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELED = "canceled"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"

class InvoiceStatus(str, Enum):
    """Invoice status enumeration"""
    DRAFT = "draft"
    OPEN = "open"
    PAID = "paid"
    VOID = "void"
    UNCOLLECTIBLE = "uncollectible"

# Subscription Plan Schemas
class SubscriptionPlanBase(BaseModel):
    """Base schema for subscription plans"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    price: Decimal = Field(..., ge=0)
    billing_interval: BillingInterval
    currency: str = Field("USD", max_length=3)
    
    # Features
    max_conversations: Optional[int] = Field(None, ge=0)
    max_messages_per_month: Optional[int] = Field(None, ge=0)
    max_file_uploads: Optional[int] = Field(None, ge=0)
    max_storage_gb: Optional[float] = Field(None, ge=0)
    ai_features_enabled: bool = True
    priority_support: bool = False
    custom_branding: bool = False
    api_access: bool = False
    webhook_support: bool = False
    
    # Trial settings
    trial_period_days: Optional[int] = Field(None, ge=0, le=365)
    
    class Config:
        use_enum_values = True

class SubscriptionPlanCreate(SubscriptionPlanBase):
    """Schema for creating subscription plans"""
    stripe_price_id: Optional[str] = Field(None, max_length=100)
    is_active: bool = True
    is_featured: bool = False
    sort_order: int = Field(0, ge=0)

class SubscriptionPlanUpdate(BaseModel):
    """Schema for updating subscription plans"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    price: Optional[Decimal] = Field(None, ge=0)
    currency: Optional[str] = Field(None, max_length=3)
    
    # Features
    max_conversations: Optional[int] = Field(None, ge=0)
    max_messages_per_month: Optional[int] = Field(None, ge=0)
    max_file_uploads: Optional[int] = Field(None, ge=0)
    max_storage_gb: Optional[float] = Field(None, ge=0)
    ai_features_enabled: Optional[bool] = None
    priority_support: Optional[bool] = None
    custom_branding: Optional[bool] = None
    api_access: Optional[bool] = None
    webhook_support: Optional[bool] = None
    
    # Trial settings
    trial_period_days: Optional[int] = Field(None, ge=0, le=365)
    
    # Admin settings
    is_active: Optional[bool] = None
    is_featured: Optional[bool] = None
    sort_order: Optional[int] = Field(None, ge=0)

class SubscriptionPlanResponse(SubscriptionPlanBase):
    """Schema for subscription plan response"""
    id: int
    stripe_price_id: Optional[str]
    is_active: bool
    is_featured: bool
    sort_order: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    # Statistics
    active_subscriptions: Optional[int] = 0
    total_revenue: Optional[Decimal] = Decimal('0.00')
    
    class Config:
        from_attributes = True
        use_enum_values = True

# Subscription Schemas
class SubscriptionBase(BaseModel):
    """Base schema for subscriptions"""
    plan_id: int
    status: SubscriptionStatus = SubscriptionStatus.ACTIVE
    
class SubscriptionCreate(SubscriptionBase):
    """Schema for creating subscriptions"""
    payment_method_id: Optional[str] = None
    coupon_code: Optional[str] = Field(None, max_length=50)
    trial_end: Optional[datetime] = None

class SubscriptionUpdate(BaseModel):
    """Schema for updating subscriptions"""
    plan_id: Optional[int] = None
    status: Optional[SubscriptionStatus] = None
    cancel_at_period_end: Optional[bool] = None
    trial_end: Optional[datetime] = None
    
class SubscriptionResponse(BaseModel):
    """Schema for subscription response"""
    id: int
    user_id: int
    plan_id: int
    plan_name: str
    status: SubscriptionStatus
    stripe_subscription_id: Optional[str]
    
    # Billing details
    current_period_start: Optional[datetime]
    current_period_end: Optional[datetime]
    cancel_at_period_end: bool = False
    canceled_at: Optional[datetime]
    ended_at: Optional[datetime]
    
    # Trial details
    trial_start: Optional[datetime]
    trial_end: Optional[datetime]
    
    # Timestamps
    created_at: datetime
    updated_at: Optional[datetime]
    
    # Plan details
    plan_price: Decimal
    plan_currency: str
    plan_billing_interval: BillingInterval
    
    # Usage
    current_usage: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True
        use_enum_values = True

# Payment Method Schemas
class PaymentMethodBase(BaseModel):
    """Base schema for payment methods"""
    type: str = Field(..., pattern=r'^(card|bank_account|paypal)$')
    is_default: bool = False

class PaymentMethodCreate(PaymentMethodBase):
    """Schema for creating payment methods"""
    stripe_payment_method_id: str = Field(..., min_length=1)
    
class PaymentMethodUpdate(BaseModel):
    """Schema for updating payment methods"""
    is_default: Optional[bool] = None
    billing_details: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True

class PaymentMethodResponse(BaseModel):
    """Schema for payment method response"""
    id: int
    type: str
    is_default: bool
    stripe_payment_method_id: str
    
    # Card details (if type is card)
    card_brand: Optional[str] = None
    card_last4: Optional[str] = None
    card_exp_month: Optional[int] = None
    card_exp_year: Optional[int] = None
    
    # Bank account details (if type is bank_account)
    bank_name: Optional[str] = None
    account_last4: Optional[str] = None
    
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# Invoice Schemas
class InvoiceLineItem(BaseModel):
    """Schema for invoice line items"""
    description: str
    quantity: int = 1
    unit_amount: Decimal
    amount: Decimal
    currency: str = "USD"
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None

class InvoiceResponse(BaseModel):
    """Schema for invoice response"""
    id: int
    user_id: int
    subscription_id: Optional[int]
    stripe_invoice_id: Optional[str]
    
    # Invoice details
    invoice_number: str
    status: InvoiceStatus
    currency: str
    
    # Amounts
    subtotal: Decimal
    tax_amount: Decimal = Decimal('0.00')
    discount_amount: Decimal = Decimal('0.00')
    total: Decimal
    amount_paid: Decimal = Decimal('0.00')
    amount_due: Decimal
    
    # Dates
    invoice_date: datetime
    due_date: Optional[datetime]
    paid_at: Optional[datetime]
    
    # Line items
    line_items: List[InvoiceLineItem] = []
    
    # URLs
    invoice_pdf_url: Optional[str] = None
    hosted_invoice_url: Optional[str] = None
    
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True
        use_enum_values = True

# Payment Schemas
class PaymentResponse(BaseModel):
    """Schema for payment response"""
    id: int
    user_id: int
    subscription_id: Optional[int]
    invoice_id: Optional[int]
    stripe_payment_intent_id: Optional[str]
    
    # Payment details
    amount: Decimal
    currency: str
    status: PaymentStatus
    payment_method_type: str
    
    # Dates
    created_at: datetime
    updated_at: Optional[datetime]
    
    # Failure details
    failure_code: Optional[str] = None
    failure_message: Optional[str] = None
    
    class Config:
        from_attributes = True
        use_enum_values = True

# Coupon Schemas
class CouponBase(BaseModel):
    """Base schema for coupons"""
    code: str = Field(..., min_length=3, max_length=50)
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    
    # Discount details
    percent_off: Optional[float] = Field(None, ge=0, le=100)
    amount_off: Optional[Decimal] = Field(None, ge=0)
    currency: Optional[str] = Field(None, max_length=3)
    
    # Usage limits
    max_redemptions: Optional[int] = Field(None, ge=1)
    max_redemptions_per_customer: Optional[int] = Field(None, ge=1)
    
    # Validity
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    
    # Restrictions
    minimum_amount: Optional[Decimal] = Field(None, ge=0)
    applies_to_plans: Optional[List[int]] = None
    
    @validator('percent_off', 'amount_off')
    def validate_discount(cls, v, values):
        percent_off = values.get('percent_off')
        amount_off = values.get('amount_off')
        
        if percent_off is not None and amount_off is not None:
            raise ValueError('Cannot specify both percent_off and amount_off')
        if percent_off is None and amount_off is None:
            raise ValueError('Must specify either percent_off or amount_off')
        
        return v

class CouponCreate(CouponBase):
    """Schema for creating coupons"""
    is_active: bool = True
    stripe_coupon_id: Optional[str] = None

class CouponUpdate(BaseModel):
    """Schema for updating coupons"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    is_active: Optional[bool] = None
    max_redemptions: Optional[int] = Field(None, ge=1)
    valid_until: Optional[datetime] = None

class CouponResponse(CouponBase):
    """Schema for coupon response"""
    id: int
    stripe_coupon_id: Optional[str]
    is_active: bool
    times_redeemed: int = 0
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# Billing Address Schema
class BillingAddressBase(BaseModel):
    """Base schema for billing address"""
    line1: str = Field(..., min_length=1, max_length=200)
    line2: Optional[str] = Field(None, max_length=200)
    city: str = Field(..., min_length=1, max_length=100)
    state: Optional[str] = Field(None, max_length=100)
    postal_code: str = Field(..., min_length=1, max_length=20)
    country: str = Field(..., min_length=2, max_length=2)  # ISO country code
    
class BillingAddressUpdate(BillingAddressBase):
    """Schema for updating billing address"""
    line1: Optional[str] = Field(None, min_length=1, max_length=200)
    city: Optional[str] = Field(None, min_length=1, max_length=100)
    postal_code: Optional[str] = Field(None, min_length=1, max_length=20)
    country: Optional[str] = Field(None, min_length=2, max_length=2)

class BillingAddressResponse(BillingAddressBase):
    """Schema for billing address response"""
    id: int
    user_id: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True

# Usage Tracking Schemas
class UsageRecord(BaseModel):
    """Schema for usage records"""
    metric: str = Field(..., pattern=r'^(messages|storage|api_calls|conversations)$')
    quantity: int = Field(..., ge=0)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = None

class UsageCreate(BaseModel):
    """Schema for creating usage records"""
    metric: str = Field(..., pattern=r'^(messages|storage|api_calls|conversations)$')
    quantity: int = Field(..., ge=0)
    metadata: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True

class UsageResponse(BaseModel):
    """Schema for usage response"""
    user_id: int
    subscription_id: Optional[int]
    period_start: datetime
    period_end: datetime
    
    # Usage metrics
    messages_used: int = 0
    messages_limit: Optional[int] = None
    storage_used_gb: float = 0.0
    storage_limit_gb: Optional[float] = None
    api_calls_used: int = 0
    api_calls_limit: Optional[int] = None
    conversations_used: int = 0
    conversations_limit: Optional[int] = None
    
    # Overage
    has_overage: bool = False
    overage_charges: Decimal = Decimal('0.00')
    
    class Config:
        from_attributes = True

# Webhook Schemas
class WebhookEvent(BaseModel):
    """Schema for webhook events"""
    type: str
    data: Dict[str, Any]
    created: int
    livemode: bool = False
    pending_webhooks: int = 0
    request_id: Optional[str] = None

# Billing Dashboard Schemas
class BillingDashboardResponse(BaseModel):
    """Schema for billing dashboard response"""
    # Current subscription
    current_subscription: Optional[SubscriptionResponse] = None
    
    # Usage
    current_usage: UsageResponse
    
    # Payment method
    default_payment_method: Optional[PaymentMethodResponse] = None
    
    # Recent invoices
    recent_invoices: List[InvoiceResponse] = []
    
    # Upcoming invoice
    upcoming_invoice: Optional[InvoiceResponse] = None
    
    # Available plans
    available_plans: List[SubscriptionPlanResponse] = []
    
    # Billing address
    billing_address: Optional[BillingAddressResponse] = None

# Stripe Integration Schemas
class StripeCheckoutSession(BaseModel):
    """Schema for Stripe checkout session"""
    plan_id: int
    success_url: str
    cancel_url: str
    coupon_code: Optional[str] = None
    trial_period_days: Optional[int] = None
    
class StripeCheckoutResponse(BaseModel):
    """Schema for Stripe checkout response"""
    checkout_url: str
    session_id: str
    
class StripePortalSession(BaseModel):
    """Schema for Stripe customer portal session"""
    return_url: str
    
class StripePortalResponse(BaseModel):
    """Schema for Stripe customer portal response"""
    portal_url: str

# Analytics Schemas
class BillingResponse(BaseModel):
    """General billing response schema"""
    success: bool = True
    message: str = "Operation completed successfully"
    data: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True

class BillingAnalytics(BaseModel):
    """Schema for billing analytics"""
    period_start: datetime
    period_end: datetime
    
    # Revenue metrics
    total_revenue: Decimal
    recurring_revenue: Decimal
    one_time_revenue: Decimal
    
    # Subscription metrics
    new_subscriptions: int
    canceled_subscriptions: int
    active_subscriptions: int
    churn_rate: float
    
    # Customer metrics
    new_customers: int
    total_customers: int
    average_revenue_per_user: Decimal
    
    # Plan breakdown
    revenue_by_plan: Dict[str, Decimal]
    subscriptions_by_plan: Dict[str, int]
    
    class Config:
        from_attributes = True
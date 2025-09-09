from sqlalchemy import Column, Integer, String, Boolean, DateTime, Numeric, Text, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
import uuid

from app.database import Base

class PaymentMethodType(enum.Enum):
    """Payment method type enumeration"""
    CARD = "card"
    BANK_ACCOUNT = "bank_account"
    PAYPAL = "paypal"
    APPLE_PAY = "apple_pay"
    GOOGLE_PAY = "google_pay"
    OTHER = "other"

class InvoiceStatus(enum.Enum):
    """Invoice status enumeration"""
    DRAFT = "draft"
    OPEN = "open"
    PAID = "paid"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    UNCOLLECTIBLE = "uncollectible"

class PaymentStatus(enum.Enum):
    """Payment status enumeration"""
    PENDING = "pending"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELED = "canceled"
    REFUNDED = "refunded"
    PARTIALLY_REFUNDED = "partially_refunded"

class PaymentMethod(Base):
    """User payment methods"""
    __tablename__ = "payment_methods"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Stripe integration
    stripe_payment_method_id = Column(String(255), unique=True, nullable=False)
    stripe_customer_id = Column(String(255), nullable=False)
    
    # Payment method details
    type = Column(Enum(PaymentMethodType), nullable=False)
    is_default = Column(Boolean, default=False)
    
    # Card details (if applicable)
    card_brand = Column(String(50), nullable=True)  # visa, mastercard, etc.
    card_last4 = Column(String(4), nullable=True)
    card_exp_month = Column(Integer, nullable=True)
    card_exp_year = Column(Integer, nullable=True)
    card_country = Column(String(2), nullable=True)
    
    # Bank account details (if applicable)
    bank_name = Column(String(200), nullable=True)
    bank_last4 = Column(String(4), nullable=True)
    bank_country = Column(String(2), nullable=True)
    
    # Metadata
    payment_metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")  # Removed back_populates temporarily
    payments = relationship("Payment")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<PaymentMethod(id={self.id}, type='{self.type.value}', user_id={self.user_id})>"
    
    @property
    def display_name(self):
        """Get display name for payment method"""
        if self.type == PaymentMethodType.CARD:
            return f"{self.card_brand.title() if self.card_brand else 'Card'} ****{self.card_last4}"
        elif self.type == PaymentMethodType.BANK_ACCOUNT:
            return f"{self.bank_name or 'Bank'} ****{self.bank_last4}"
        else:
            return self.type.value.replace('_', ' ').title()
    
    @property
    def is_expired(self):
        """Check if card is expired"""
        if self.type != PaymentMethodType.CARD or not self.card_exp_month or not self.card_exp_year:
            return False
        
        now = datetime.utcnow()
        return (self.card_exp_year < now.year or 
                (self.card_exp_year == now.year and self.card_exp_month < now.month))
    
    def set_as_default(self):
        """Set this payment method as default"""
        # This should be handled in the service layer to update other payment methods
        self.is_default = True

class Invoice(Base):
    """User invoices"""
    __tablename__ = "invoices"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=True)
    
    # Stripe integration
    stripe_invoice_id = Column(String(255), unique=True, nullable=False)
    stripe_customer_id = Column(String(255), nullable=False)
    
    # Invoice details
    invoice_number = Column(String(100), unique=True, nullable=False)
    status = Column(Enum(InvoiceStatus), nullable=False, index=True)
    
    # Amounts (in cents)
    subtotal = Column(Integer, nullable=False)  # Amount before tax
    tax_amount = Column(Integer, default=0)
    discount_amount = Column(Integer, default=0)
    total_amount = Column(Integer, nullable=False)  # Final amount
    amount_paid = Column(Integer, default=0)
    amount_due = Column(Integer, nullable=False)
    
    # Currency
    currency = Column(String(3), default='USD')
    
    # Billing period
    period_start = Column(DateTime(timezone=True), nullable=True)
    period_end = Column(DateTime(timezone=True), nullable=True)
    
    # Due date
    due_date = Column(DateTime(timezone=True), nullable=True)
    
    # Payment details
    paid_at = Column(DateTime(timezone=True), nullable=True)
    payment_intent_id = Column(String(255), nullable=True)
    
    # Invoice URLs
    hosted_invoice_url = Column(String(1000), nullable=True)
    invoice_pdf_url = Column(String(1000), nullable=True)
    
    # Description and notes
    description = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    footer = Column(Text, nullable=True)
    
    # Metadata
    invoice_metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")  # Removed back_populates temporarily
    subscription = relationship("Subscription")
    invoice_items = relationship("InvoiceItem", cascade="all, delete-orphan")  # Removed back_populates temporarily
    payments = relationship("Payment")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<Invoice(id={self.id}, number='{self.invoice_number}', status='{self.status.value}', total={self.total_amount})>"
    
    @property
    def total_amount_dollars(self):
        """Get total amount in dollars"""
        return self.total_amount / 100
    
    @property
    def amount_due_dollars(self):
        """Get amount due in dollars"""
        return self.amount_due / 100
    
    @property
    def is_paid(self):
        """Check if invoice is fully paid"""
        return self.status == InvoiceStatus.PAID
    
    @property
    def is_overdue(self):
        """Check if invoice is overdue"""
        if not self.due_date or self.is_paid:
            return False
        return datetime.utcnow() > self.due_date
    
    def mark_as_paid(self):
        """Mark invoice as paid"""
        self.status = InvoiceStatus.PAID
        self.paid_at = datetime.utcnow()
        self.amount_paid = self.total_amount
        self.amount_due = 0

class InvoiceItem(Base):
    """Individual items on invoices"""
    __tablename__ = "invoice_items"
    
    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False, index=True)
    
    # Item details
    description = Column(String(500), nullable=False)
    quantity = Column(Integer, default=1)
    unit_amount = Column(Integer, nullable=False)  # Amount per unit in cents
    amount = Column(Integer, nullable=False)  # Total amount in cents
    
    # Tax
    tax_rate = Column(Numeric(5, 4), nullable=True)  # Tax rate as decimal (e.g., 0.0825 for 8.25%)
    tax_amount = Column(Integer, default=0)
    
    # Metadata
    item_metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    invoice = relationship("Invoice")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<InvoiceItem(id={self.id}, description='{self.description}', amount={self.amount})>"
    
    @property
    def unit_amount_dollars(self):
        """Get unit amount in dollars"""
        return self.unit_amount / 100
    
    @property
    def amount_dollars(self):
        """Get total amount in dollars"""
        return self.amount / 100

class Payment(Base):
    """Payment records"""
    __tablename__ = "payments"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=True)
    payment_method_id = Column(Integer, ForeignKey("payment_methods.id"), nullable=True)
    
    # Stripe integration
    stripe_payment_intent_id = Column(String(255), unique=True, nullable=False)
    stripe_charge_id = Column(String(255), nullable=True)
    
    # Payment details
    amount = Column(Integer, nullable=False)  # Amount in cents
    currency = Column(String(3), default='USD')
    status = Column(Enum(PaymentStatus), nullable=False, index=True)
    
    # Refund information
    refunded_amount = Column(Integer, default=0)
    refund_reason = Column(String(500), nullable=True)
    
    # Payment metadata
    description = Column(String(500), nullable=True)
    receipt_email = Column(String(255), nullable=True)
    receipt_url = Column(String(1000), nullable=True)
    
    # Failure information
    failure_code = Column(String(100), nullable=True)
    failure_message = Column(String(500), nullable=True)
    
    # Metadata
    payment_data = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")  # Removed back_populates temporarily
    invoice = relationship("Invoice")  # Removed back_populates temporarily
    payment_method = relationship("PaymentMethod")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<Payment(id={self.id}, amount={self.amount}, status='{self.status.value}')>"
    
    @property
    def amount_dollars(self):
        """Get amount in dollars"""
        return self.amount / 100
    
    @property
    def refunded_amount_dollars(self):
        """Get refunded amount in dollars"""
        return self.refunded_amount / 100
    
    @property
    def net_amount_dollars(self):
        """Get net amount after refunds in dollars"""
        return (self.amount - self.refunded_amount) / 100
    
    @property
    def is_successful(self):
        """Check if payment was successful"""
        return self.status == PaymentStatus.SUCCEEDED
    
    @property
    def is_refunded(self):
        """Check if payment was refunded"""
        return self.status in [PaymentStatus.REFUNDED, PaymentStatus.PARTIALLY_REFUNDED]
    
    def mark_as_succeeded(self):
        """Mark payment as successful"""
        self.status = PaymentStatus.SUCCEEDED
    
    def mark_as_failed(self, failure_code=None, failure_message=None):
        """Mark payment as failed"""
        self.status = PaymentStatus.FAILED
        if failure_code:
            self.failure_code = failure_code
        if failure_message:
            self.failure_message = failure_message
    
    def add_refund(self, amount, reason=None):
        """Add refund to payment"""
        self.refunded_amount += amount
        if reason:
            self.refund_reason = reason
        
        if self.refunded_amount >= self.amount:
            self.status = PaymentStatus.REFUNDED
        else:
            self.status = PaymentStatus.PARTIALLY_REFUNDED

class UsageRecord(Base):
    """Usage tracking for billing"""
    __tablename__ = "usage_records"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    subscription_id = Column(Integer, ForeignKey("subscriptions.id"), nullable=True)
    
    # Usage details
    usage_type = Column(String(100), nullable=False, index=True)  # messages, storage, api_calls, etc.
    quantity = Column(Integer, nullable=False)
    unit = Column(String(50), nullable=False)  # count, bytes, minutes, etc.
    
    # Billing period
    period_start = Column(DateTime(timezone=True), nullable=False)
    period_end = Column(DateTime(timezone=True), nullable=False)
    
    # Metadata
    usage_metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User")
    subscription = relationship("Subscription")
    
    def __repr__(self):
        return f"<UsageRecord(id={self.id}, type='{self.usage_type}', quantity={self.quantity})>"
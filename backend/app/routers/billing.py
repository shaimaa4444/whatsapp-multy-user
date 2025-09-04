from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from typing import List, Optional
import stripe
import logging
from datetime import datetime, timedelta

from ..database import get_db
from ..models.user import User
from ..models.billing import Subscription, SubscriptionPlan, Invoice, PaymentMethod, Coupon
from ..schemas.billing import (
    SubscriptionPlanResponse, SubscriptionResponse, SubscriptionCreate, SubscriptionUpdate,
    PaymentMethodResponse, InvoiceResponse, CouponResponse, BillingDashboardResponse,
    StripeCheckoutSession, StripeCheckoutResponse, StripePortalSession, StripePortalResponse,
    WebhookEvent, BillingAnalytics, UsageResponse, BillingAddressUpdate
)
from ..core.security import get_current_active_user, require_scope
from ..core.config import settings
from ..services.billing import BillingService
from ..services.email import EmailService

# Configure Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY

router = APIRouter(prefix="/billing", tags=["billing"])
logger = logging.getLogger(__name__)

# Initialize services
billing_service = BillingService()
email_service = EmailService()

# Subscription Plans
@router.get("/plans", response_model=List[SubscriptionPlanResponse])
async def get_subscription_plans(
    db: Session = Depends(get_db),
    active_only: bool = True
):
    """Get all available subscription plans"""
    try:
        plans = billing_service.get_subscription_plans(db, active_only=active_only)
        return plans
    except Exception as e:
        logger.error(f"Error fetching subscription plans: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch subscription plans"
        )

@router.get("/plans/{plan_id}", response_model=SubscriptionPlanResponse)
async def get_subscription_plan(
    plan_id: int,
    db: Session = Depends(get_db)
):
    """Get specific subscription plan"""
    plan = billing_service.get_subscription_plan(db, plan_id)
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Subscription plan not found"
        )
    return plan

# User Subscriptions
@router.get("/subscription", response_model=Optional[SubscriptionResponse])
async def get_user_subscription(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get current user's subscription"""
    try:
        subscription = billing_service.get_user_subscription(db, current_user.id)
        return subscription
    except Exception as e:
        logger.error(f"Error fetching user subscription: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch subscription"
        )

@router.post("/subscription", response_model=SubscriptionResponse)
async def create_subscription(
    subscription_data: SubscriptionCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create new subscription"""
    try:
        # Check if user already has active subscription
        existing_subscription = billing_service.get_user_subscription(db, current_user.id)
        if existing_subscription and existing_subscription.status == "active":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User already has an active subscription"
            )
        
        # Create subscription
        subscription = billing_service.create_subscription(
            db, current_user.id, subscription_data
        )
        
        # Send welcome email
        background_tasks.add_task(
            email_service.send_subscription_welcome,
            current_user.email,
            current_user.full_name,
            subscription.plan.name
        )
        
        return subscription
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating subscription: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create subscription"
        )

@router.put("/subscription", response_model=SubscriptionResponse)
async def update_subscription(
    subscription_data: SubscriptionUpdate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update user's subscription"""
    try:
        subscription = billing_service.update_subscription(
            db, current_user.id, subscription_data
        )
        
        if not subscription:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subscription not found"
            )
        
        # Send update notification
        background_tasks.add_task(
            email_service.send_subscription_updated,
            current_user.email,
            current_user.full_name,
            subscription.plan.name
        )
        
        return subscription
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating subscription: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update subscription"
        )

@router.delete("/subscription")
async def cancel_subscription(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Cancel user's subscription"""
    try:
        success = billing_service.cancel_subscription(db, current_user.id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active subscription found"
            )
        
        # Send cancellation email
        background_tasks.add_task(
            email_service.send_subscription_cancelled,
            current_user.email,
            current_user.full_name
        )
        
        return {"message": "Subscription cancelled successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling subscription: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to cancel subscription"
        )

# Stripe Integration
@router.post("/stripe/checkout", response_model=StripeCheckoutResponse)
async def create_stripe_checkout(
    checkout_data: StripeCheckoutSession,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create Stripe checkout session"""
    try:
        # Get subscription plan
        plan = billing_service.get_subscription_plan(db, checkout_data.plan_id)
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subscription plan not found"
            )
        
        # Create Stripe checkout session
        session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[{
                'price_data': {
                    'currency': plan.currency,
                    'product_data': {
                        'name': plan.name,
                        'description': plan.description,
                    },
                    'unit_amount': int(plan.price * 100),  # Convert to cents
                    'recurring': {
                        'interval': plan.billing_interval.value,
                        'interval_count': 1,
                    } if plan.billing_interval else None,
                },
                'quantity': 1,
            }],
            mode='subscription' if plan.billing_interval else 'payment',
            success_url=f"{settings.FRONTEND_URL}/billing/success?session_id={{CHECKOUT_SESSION_ID}}",
            cancel_url=f"{settings.FRONTEND_URL}/billing/cancel",
            customer_email=current_user.email,
            metadata={
                'user_id': str(current_user.id),
                'plan_id': str(plan.id),
            },
            allow_promotion_codes=True,
        )
        
        return StripeCheckoutResponse(
            session_id=session.id,
            checkout_url=session.url
        )
    except stripe.error.StripeError as e:
        logger.error(f"Stripe error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Payment processing error: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error creating checkout session: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create checkout session"
        )

@router.post("/stripe/portal", response_model=StripePortalResponse)
async def create_stripe_portal(
    portal_data: StripePortalSession,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create Stripe customer portal session"""
    try:
        # Get user's subscription
        subscription = billing_service.get_user_subscription(db, current_user.id)
        if not subscription or not subscription.stripe_customer_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No subscription found"
            )
        
        # Create portal session
        session = stripe.billing_portal.Session.create(
            customer=subscription.stripe_customer_id,
            return_url=portal_data.return_url or f"{settings.FRONTEND_URL}/billing",
        )
        
        return StripePortalResponse(
            portal_url=session.url
        )
    except stripe.error.StripeError as e:
        logger.error(f"Stripe error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Portal creation error: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error creating portal session: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create portal session"
        )

# Payment Methods
@router.get("/payment-methods", response_model=List[PaymentMethodResponse])
async def get_payment_methods(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user's payment methods"""
    try:
        payment_methods = billing_service.get_user_payment_methods(db, current_user.id)
        return payment_methods
    except Exception as e:
        logger.error(f"Error fetching payment methods: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch payment methods"
        )

@router.delete("/payment-methods/{payment_method_id}")
async def delete_payment_method(
    payment_method_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete payment method"""
    try:
        success = billing_service.delete_payment_method(
            db, current_user.id, payment_method_id
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payment method not found"
            )
        
        return {"message": "Payment method deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting payment method: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete payment method"
        )

# Invoices
@router.get("/invoices", response_model=List[InvoiceResponse])
async def get_user_invoices(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    limit: int = 20,
    offset: int = 0
):
    """Get user's invoices"""
    try:
        invoices = billing_service.get_user_invoices(
            db, current_user.id, limit=limit, offset=offset
        )
        return invoices
    except Exception as e:
        logger.error(f"Error fetching invoices: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch invoices"
        )

@router.get("/invoices/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get specific invoice"""
    try:
        invoice = billing_service.get_user_invoice(db, current_user.id, invoice_id)
        if not invoice:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invoice not found"
            )
        return invoice
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching invoice: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch invoice"
        )

@router.get("/invoices/{invoice_id}/download")
async def download_invoice(
    invoice_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Download invoice PDF"""
    try:
        invoice = billing_service.get_user_invoice(db, current_user.id, invoice_id)
        if not invoice:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Invoice not found"
            )
        
        # Generate PDF and return download URL
        pdf_url = billing_service.generate_invoice_pdf(invoice)
        return RedirectResponse(url=pdf_url)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading invoice: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to download invoice"
        )

# Usage and Analytics
@router.get("/usage", response_model=UsageResponse)
async def get_usage_stats(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    period_days: int = 30
):
    """Get user's usage statistics"""
    try:
        usage = billing_service.get_user_usage(
            db, current_user.id, period_days=period_days
        )
        return usage
    except Exception as e:
        logger.error(f"Error fetching usage stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch usage statistics"
        )

@router.get("/dashboard", response_model=BillingDashboardResponse)
async def get_billing_dashboard(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get billing dashboard data"""
    try:
        dashboard_data = billing_service.get_billing_dashboard(db, current_user.id)
        return dashboard_data
    except Exception as e:
        logger.error(f"Error fetching billing dashboard: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch billing dashboard"
        )

# Coupons
@router.post("/coupons/apply")
async def apply_coupon(
    coupon_code: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Apply coupon code"""
    try:
        result = billing_service.apply_coupon(db, current_user.id, coupon_code)
        if not result:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired coupon code"
            )
        
        return {"message": "Coupon applied successfully", "discount": result}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error applying coupon: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to apply coupon"
        )

@router.get("/coupons/validate/{coupon_code}")
async def validate_coupon(
    coupon_code: str,
    plan_id: Optional[int] = None,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Validate coupon code"""
    try:
        is_valid = billing_service.validate_coupon(db, coupon_code, plan_id)
        return {"valid": is_valid}
    except Exception as e:
        logger.error(f"Error validating coupon: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to validate coupon"
        )

# Billing Address
@router.put("/address")
async def update_billing_address(
    address_data: BillingAddressUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update billing address"""
    try:
        success = billing_service.update_billing_address(
            db, current_user.id, address_data
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to update billing address"
            )
        
        return {"message": "Billing address updated successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating billing address: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update billing address"
        )

# Webhooks
@router.post("/webhooks/stripe")
async def stripe_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Handle Stripe webhooks"""
    try:
        payload = await request.body()
        sig_header = request.headers.get('stripe-signature')
        
        # Verify webhook signature
        try:
            event = stripe.Webhook.construct_event(
                payload, sig_header, settings.STRIPE_WEBHOOK_SECRET
            )
        except ValueError:
            logger.error("Invalid payload in Stripe webhook")
            raise HTTPException(status_code=400, detail="Invalid payload")
        except stripe.error.SignatureVerificationError:
            logger.error("Invalid signature in Stripe webhook")
            raise HTTPException(status_code=400, detail="Invalid signature")
        
        # Process webhook event
        background_tasks.add_task(
            billing_service.process_stripe_webhook,
            db, event
        )
        
        return {"status": "success"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing Stripe webhook: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process webhook"
        )

# Admin endpoints
@router.get("/admin/analytics", response_model=BillingAnalytics)
async def get_billing_analytics(
    current_user: User = Depends(require_scope("admin")),
    db: Session = Depends(get_db),
    period_days: int = 30
):
    """Get billing analytics (admin only)"""
    try:
        analytics = billing_service.get_billing_analytics(db, period_days=period_days)
        return analytics
    except Exception as e:
        logger.error(f"Error fetching billing analytics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch billing analytics"
        )

@router.get("/admin/subscriptions", response_model=List[SubscriptionResponse])
async def get_all_subscriptions(
    current_user: User = Depends(require_scope("admin")),
    db: Session = Depends(get_db),
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0
):
    """Get all subscriptions (admin only)"""
    try:
        subscriptions = billing_service.get_all_subscriptions(
            db, status=status, limit=limit, offset=offset
        )
        return subscriptions
    except Exception as e:
        logger.error(f"Error fetching all subscriptions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch subscriptions"
        )

@router.get("/admin/revenue")
async def get_revenue_stats(
    current_user: User = Depends(require_scope("admin")),
    db: Session = Depends(get_db),
    period_days: int = 30
):
    """Get revenue statistics (admin only)"""
    try:
        revenue_stats = billing_service.get_revenue_stats(db, period_days=period_days)
        return revenue_stats
    except Exception as e:
        logger.error(f"Error fetching revenue stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch revenue statistics"
        )
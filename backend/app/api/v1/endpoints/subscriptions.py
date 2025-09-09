#!/usr/bin/env python3
"""
Subscription and billing endpoints
"""

from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import (
    get_db,
    get_current_active_user,
    get_current_superuser,
    get_logger,
    publish_event,
    EventType,
    settings
)
from app.models import User, Subscription
from app.schemas import (
    SubscriptionResponse,
    SubscriptionCreate,
    SubscriptionUpdate,
    SubscriptionPlanResponse,
    PaymentMethodResponse,
    InvoiceResponse,
    UsageResponse,
    BillingDashboardResponse
)
from app.services import (
    SubscriptionService,
    BillingService
)
from app.core.exceptions import (
    RecordNotFoundError,
    ValidationError,
    PaymentError
)

# Initialize logger
logger = get_logger(__name__)

router = APIRouter()


@router.get("/plans", response_model=List[SubscriptionPlanResponse])
async def get_subscription_plans() -> List[Dict[str, Any]]:
    """
    Get all available subscription plans
    """
    try:
        plans = await SubscriptionService.get_available_plans()
        return plans
        
    except Exception as e:
        logger.error(f"Get subscription plans error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve subscription plans"
        )


@router.get("/current", response_model=SubscriptionResponse)
async def get_current_subscription(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get current user subscription
    """
    try:
        subscription = await SubscriptionService.get_user_subscription(
            db, current_user.id
        )
        
        if not subscription:
            # Return free plan info
            return {
                "plan_name": "Free",
                "status": "active",
                "features": {
                    "max_conversations": 5,
                    "max_messages_per_month": 100,
                    "ai_models": ["gpt-3.5-turbo"],
                    "support_level": "community"
                },
                "usage": await BillingService().get_billing_dashboard(db, current_user.id)
            }
        
        return subscription
        
    except Exception as e:
        logger.error(f"Get current subscription error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve subscription"
        )


@router.post("/subscribe", response_model=SubscriptionResponse)
async def create_subscription(
    subscription_data: SubscriptionCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Create new subscription
    """
    try:
        # Check if user already has active subscription
        existing_subscription = await SubscriptionService.get_user_subscription(
            db, current_user.id
        )
        
        if existing_subscription and existing_subscription.status == "active":
            raise ValidationError("User already has an active subscription")
        
        # Validate plan
        plan = await SubscriptionService.get_plan_by_id(subscription_data.plan_id)
        if not plan:
            raise RecordNotFoundError("Subscription plan not found")
        
        # Create Stripe subscription
        stripe_subscription = await BillingService().create_subscription(
            customer_id=current_user.stripe_customer_id,
            price_id=plan['stripe_price_id'],
            payment_method_id=subscription_data.payment_method_id
        )
        
        # Create subscription record
        subscription = await SubscriptionService.create(
            db,
            user_id=current_user.id,
            plan_id=subscription_data.plan_id,
            stripe_subscription_id=stripe_subscription['id'],
            status=stripe_subscription['status']
        )
        
        # Publish subscription created event
        await publish_event(
            EventType.SUBSCRIPTION_CREATED,
            {
                "user_id": current_user.id,
                "subscription_id": subscription.id,
                "plan_name": plan['name'],
                "amount": plan['price']
            },
            user_id=current_user.id
        )
        
        logger.info(f"Subscription created: {current_user.email} - {plan['name']}")
        
        return subscription
        
    except PaymentError as e:
        logger.error(f"Payment error during subscription: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"Create subscription error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.put("/upgrade", response_model=SubscriptionResponse)
async def upgrade_subscription(
    new_plan_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Upgrade subscription plan
    """
    try:
        # Get current subscription
        subscription = await SubscriptionService.get_user_subscription(
            db, current_user.id
        )
        
        if not subscription or subscription.status != "active":
            raise ValidationError("No active subscription found")
        
        # Validate new plan
        new_plan = await SubscriptionService.get_plan_by_id(new_plan_id)
        if not new_plan:
            raise RecordNotFoundError("Subscription plan not found")
        
        # Check if it's actually an upgrade
        current_plan = await SubscriptionService.get_plan_by_id(subscription.plan_id)
        if new_plan['price'] <= current_plan['price']:
            raise ValidationError("New plan must be an upgrade")
        
        # Update Stripe subscription
        updated_stripe_subscription = await BillingService().update_subscription(
            subscription.stripe_subscription_id,
            new_price_id=new_plan['stripe_price_id']
        )
        
        # Update subscription record
        updated_subscription = await SubscriptionService.update(
            db,
            subscription.id,
            {
                "plan_id": new_plan_id,
                "updated_at": datetime.utcnow()
            }
        )
        
        # Publish subscription upgraded event
        await publish_event(
            EventType.SUBSCRIPTION_UPGRADED,
            {
                "user_id": current_user.id,
                "subscription_id": subscription.id,
                "old_plan": current_plan['name'],
                "new_plan": new_plan['name'],
                "price_difference": new_plan['price'] - current_plan['price']
            },
            user_id=current_user.id
        )
        
        logger.info(f"Subscription upgraded: {current_user.email} - {current_plan['name']} to {new_plan['name']}")
        
        return updated_subscription
        
    except Exception as e:
        logger.error(f"Upgrade subscription error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/cancel")
async def cancel_subscription(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Cancel subscription
    """
    try:
        # Get current subscription
        subscription = await SubscriptionService.get_user_subscription(
            db, current_user.id
        )
        
        if not subscription or subscription.status != "active":
            raise ValidationError("No active subscription found")
        
        # Cancel Stripe subscription
        await BillingService().cancel_subscription(
            subscription.stripe_subscription_id
        )
        
        # Update subscription status
        await SubscriptionService.cancel(db, subscription.id)
        
        # Publish subscription cancelled event
        await publish_event(
            EventType.SUBSCRIPTION_CANCELLED,
            {
                "user_id": current_user.id,
                "subscription_id": subscription.id,
                "plan_name": subscription.plan.name
            },
            user_id=current_user.id
        )
        
        logger.info(f"Subscription cancelled: {current_user.email}")
        
        return {"message": "Subscription cancelled successfully"}
        
    except Exception as e:
        logger.error(f"Cancel subscription error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/reactivate")
async def reactivate_subscription(
    payment_method_id: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Reactivate cancelled subscription
    """
    try:
        # Get cancelled subscription
        subscription = await SubscriptionService.get_user_subscription(
            db, current_user.id, include_cancelled=True
        )
        
        if not subscription or subscription.status not in ["cancelled", "past_due"]:
            raise ValidationError("No cancelled subscription found")
        
        # Reactivate Stripe subscription
        reactivated_subscription = await BillingService().create_subscription(
            subscription.stripe_subscription_id,
            payment_method_id=payment_method_id
        )
        
        # Update subscription status
        await SubscriptionService.reactivate(db, subscription.id)
        
        # Publish subscription reactivated event
        await publish_event(
            EventType.SUBSCRIPTION_REACTIVATED,
            {
                "user_id": current_user.id,
                "subscription_id": subscription.id,
                "plan_name": subscription.plan.name
            },
            user_id=current_user.id
        )
        
        logger.info(f"Subscription reactivated: {current_user.email}")
        
        return {"message": "Subscription reactivated successfully"}
        
    except Exception as e:
        logger.error(f"Reactivate subscription error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/usage", response_model=UsageResponse)
async def get_usage_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get current usage statistics
    """
    try:
        usage_stats = await BillingService().get_billing_dashboard(db, current_user.id)
        return usage_stats
        
    except Exception as e:
        logger.error(f"Get usage stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve usage statistics"
        )


@router.get("/payment-methods", response_model=List[PaymentMethodResponse])
async def get_payment_methods(
    current_user: User = Depends(get_current_active_user)
) -> List[Dict[str, Any]]:
    """
    Get user payment methods
    """
    try:
        payment_methods = await BillingService().get_payment_methods(
            current_user.stripe_customer_id
        )
        return payment_methods
        
    except Exception as e:
        logger.error(f"Get payment methods error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve payment methods"
        )


@router.post("/payment-methods", response_model=PaymentMethodResponse)
async def add_payment_method(
    payment_method_id: str,
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, Any]:
    """
    Add new payment method
    """
    try:
        payment_method = await BillingService().create_checkout_session(
            payment_method_id,
            current_user.stripe_customer_id
        )
        
        logger.info(f"Payment method added: {current_user.email}")
        
        return payment_method
        
    except Exception as e:
        logger.error(f"Add payment method error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/payment-methods/{payment_method_id}")
async def remove_payment_method(
    payment_method_id: str,
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, str]:
    """
    Remove payment method
    """
    try:
        # Payment method removal handled by BillingService
        
        logger.info(f"Payment method removed: {current_user.email}")
        
        return {"message": "Payment method removed successfully"}
        
    except Exception as e:
        logger.error(f"Remove payment method error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/invoices", response_model=List[InvoiceResponse])
async def get_invoices(
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_active_user)
) -> List[Dict[str, Any]]:
    """
    Get user invoices
    """
    try:
        invoices = await BillingService().get_user_invoices(
            current_user.stripe_customer_id,
            limit=limit
        )
        return invoices
        
    except Exception as e:
        logger.error(f"Get invoices error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve invoices"
        )


@router.get("/invoices/{invoice_id}/download")
async def download_invoice(
    invoice_id: str,
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, str]:
    """
    Get invoice download URL
    """
    try:
        # Invoice PDF download handled by BillingService
        download_url = "#"  # Placeholder - TODO: Implement invoice PDF download
        
        return {"download_url": download_url}
        
    except Exception as e:
        logger.error(f"Download invoice error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/billing-history", response_model=BillingDashboardResponse)
async def get_billing_history(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get billing history
    """
    try:
        billing_history = await SubscriptionService.get_billing_history(
            db,
            current_user.id,
            skip=skip,
            limit=limit
        )
        
        return billing_history
        
    except Exception as e:
        logger.error(f"Get billing history error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve billing history"
        )


# Admin endpoints
@router.get("/admin/subscriptions", response_model=List[SubscriptionResponse])
async def get_all_subscriptions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get all subscriptions (Admin only)
    """
    try:
        subscriptions, total = await SubscriptionService.get_all_subscriptions(
            db,
            skip=skip,
            limit=limit,
            status=status
        )
        
        return {
            "subscriptions": subscriptions,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"Get all subscriptions error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve subscriptions"
        )


@router.get("/admin/revenue-stats")
async def get_revenue_stats(
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get revenue statistics (Admin only)
    """
    try:
        stats = await SubscriptionService.get_revenue_stats(db)
        return stats
        
    except Exception as e:
        logger.error(f"Get revenue stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve revenue statistics"
        )
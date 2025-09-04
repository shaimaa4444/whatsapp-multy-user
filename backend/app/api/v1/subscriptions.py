#!/usr/bin/env python3
"""
Subscriptions API endpoints
Handles subscription and billing operations
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
import stripe

from app.database import get_db
from app.core.security import get_current_active_user
from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.user import User
from app.models.subscription import Plan, Subscription, SubscriptionStatus, PlanType, BillingCycle
from app.schemas.subscription import (
    PlanResponse,
    SubscriptionResponse,
    SubscriptionCreate,
    SubscriptionUpdate,
    UsageRecordResponse,
    SubscriptionStats
)
from app.services.subscription import SubscriptionService
from app.services.payment import PaymentService

router = APIRouter()
settings = get_settings()
logger = get_logger(__name__)

# Initialize Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY


@router.get("/plans", response_model=List[PlanResponse])
async def get_available_plans(
    plan_type: Optional[PlanType] = Query(None, description="Filter by plan type"),
    active_only: bool = Query(True, description="Show only active plans"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all available subscription plans
    """
    try:
        subscription_service = SubscriptionService(db)
        plans = await subscription_service.get_available_plans(
            plan_type=plan_type,
            active_only=active_only
        )
        
        logger.info(f"Retrieved {len(plans)} available plans")
        return plans
        
    except Exception as e:
        logger.error(f"Error retrieving plans: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve plans"
        )


@router.get("/plans/{plan_id}", response_model=PlanResponse)
async def get_plan_by_id(
    plan_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Get specific plan details
    """
    try:
        subscription_service = SubscriptionService(db)
        plan = await subscription_service.get_plan_by_id(plan_id)
        
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Plan not found"
            )
        
        logger.info(f"Retrieved plan {plan_id}")
        return plan
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving plan {plan_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve plan"
        )


@router.get("/my-subscription", response_model=Optional[SubscriptionResponse])
async def get_current_subscription(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user's subscription
    """
    try:
        subscription_service = SubscriptionService(db)
        subscription = await subscription_service.get_user_subscription(current_user.id)
        
        logger.info(f"Retrieved subscription for user {current_user.id}")
        return subscription
        
    except Exception as e:
        logger.error(f"Error retrieving subscription for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve subscription"
        )


@router.post("/subscribe", response_model=dict)
async def create_subscription(
    subscription_data: SubscriptionCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new subscription
    """
    try:
        subscription_service = SubscriptionService(db)
        payment_service = PaymentService(db)
        
        # Check if user already has an active subscription
        existing_subscription = await subscription_service.get_user_subscription(current_user.id)
        if existing_subscription and existing_subscription.status == SubscriptionStatus.ACTIVE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User already has an active subscription"
            )
        
        # Get plan details
        plan = await subscription_service.get_plan_by_id(subscription_data.plan_id)
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Plan not found"
            )
        
        # Create Stripe customer if not exists
        stripe_customer = await payment_service.get_or_create_customer(
            user_id=current_user.id,
            email=current_user.email,
            name=f"{current_user.first_name} {current_user.last_name}"
        )
        
        # Create Stripe subscription
        stripe_subscription = await payment_service.create_subscription(
            customer_id=stripe_customer.id,
            price_id=plan.stripe_price_id,
            payment_method_id=subscription_data.payment_method_id
        )
        
        # Create local subscription record
        subscription = await subscription_service.create_subscription(
            user_id=current_user.id,
            plan_id=subscription_data.plan_id,
            billing_cycle=subscription_data.billing_cycle,
            stripe_subscription_id=stripe_subscription.id
        )
        
        logger.info(f"Created subscription {subscription.id} for user {current_user.id}")
        return {
            "message": "Subscription created successfully",
            "subscription_id": subscription.id,
            "client_secret": stripe_subscription.latest_invoice.payment_intent.client_secret
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating subscription for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create subscription"
        )


@router.put("/my-subscription", response_model=SubscriptionResponse)
async def update_subscription(
    subscription_update: SubscriptionUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update current user's subscription
    """
    try:
        subscription_service = SubscriptionService(db)
        payment_service = PaymentService(db)
        
        # Get current subscription
        current_subscription = await subscription_service.get_user_subscription(current_user.id)
        if not current_subscription:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active subscription found"
            )
        
        # Update subscription
        if subscription_update.plan_id:
            # Change plan
            new_plan = await subscription_service.get_plan_by_id(subscription_update.plan_id)
            if not new_plan:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="New plan not found"
                )
            
            # Update Stripe subscription
            await payment_service.update_subscription(
                subscription_id=current_subscription.stripe_subscription_id,
                new_price_id=new_plan.stripe_price_id
            )
        
        # Update local subscription
        updated_subscription = await subscription_service.update_subscription(
            subscription_id=current_subscription.id,
            subscription_update=subscription_update
        )
        
        logger.info(f"Updated subscription {current_subscription.id} for user {current_user.id}")
        return updated_subscription
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating subscription for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update subscription"
        )


@router.post("/my-subscription/cancel")
async def cancel_subscription(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Cancel current user's subscription
    """
    try:
        subscription_service = SubscriptionService(db)
        payment_service = PaymentService(db)
        
        # Get current subscription
        current_subscription = await subscription_service.get_user_subscription(current_user.id)
        if not current_subscription:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active subscription found"
            )
        
        # Cancel Stripe subscription
        await payment_service.cancel_subscription(
            subscription_id=current_subscription.stripe_subscription_id
        )
        
        # Update local subscription
        await subscription_service.cancel_subscription(current_subscription.id)
        
        logger.info(f"Cancelled subscription {current_subscription.id} for user {current_user.id}")
        return {"message": "Subscription cancelled successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling subscription for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to cancel subscription"
        )


@router.get("/my-subscription/usage", response_model=List[UsageRecordResponse])
async def get_usage_records(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current user's usage records
    """
    try:
        subscription_service = SubscriptionService(db)
        usage_records = await subscription_service.get_user_usage_records(current_user.id)
        
        logger.info(f"Retrieved {len(usage_records)} usage records for user {current_user.id}")
        return usage_records
        
    except Exception as e:
        logger.error(f"Error retrieving usage records for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve usage records"
        )


@router.post("/my-subscription/usage")
async def record_usage(
    usage_type: str,
    quantity: int = 1,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Record usage for current user
    """
    try:
        subscription_service = SubscriptionService(db)
        
        # Get current subscription
        current_subscription = await subscription_service.get_user_subscription(current_user.id)
        if not current_subscription:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No active subscription found"
            )
        
        # Record usage
        usage_record = await subscription_service.record_usage(
            subscription_id=current_subscription.id,
            usage_type=usage_type,
            quantity=quantity
        )
        
        logger.info(f"Recorded usage for user {current_user.id}: {usage_type} x{quantity}")
        return {"message": "Usage recorded successfully", "usage_id": usage_record.id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error recording usage for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to record usage"
        )


@router.get("/invoices")
async def get_invoices(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user's invoices from Stripe
    """
    try:
        payment_service = PaymentService(db)
        
        # Get Stripe customer
        stripe_customer = await payment_service.get_customer_by_user_id(current_user.id)
        if not stripe_customer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No billing information found"
            )
        
        # Get invoices from Stripe
        invoices = await payment_service.get_customer_invoices(stripe_customer.id)
        
        logger.info(f"Retrieved {len(invoices)} invoices for user {current_user.id}")
        return invoices
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving invoices for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve invoices"
        )


# Admin endpoints
@router.get("/admin/subscriptions", response_model=List[SubscriptionResponse])
async def list_all_subscriptions(
    status_filter: Optional[SubscriptionStatus] = Query(None, description="Filter by status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List all subscriptions (admin only)
    """
    try:
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        subscription_service = SubscriptionService(db)
        subscriptions = await subscription_service.list_subscriptions(
            status_filter=status_filter,
            skip=skip,
            limit=limit
        )
        
        logger.info(f"Listed subscriptions by admin {current_user.id}")
        return subscriptions
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing subscriptions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list subscriptions"
        )


@router.get("/admin/stats", response_model=SubscriptionStats)
async def get_subscription_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get subscription statistics (admin only)
    """
    try:
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        subscription_service = SubscriptionService(db)
        stats = await subscription_service.get_subscription_stats()
        
        logger.info(f"Retrieved subscription stats by admin {current_user.id}")
        return stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving subscription stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve subscription statistics"
        )
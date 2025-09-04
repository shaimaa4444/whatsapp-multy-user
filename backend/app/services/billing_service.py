import logging
import stripe
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
from fastapi import HTTPException

from ..core.config import settings
from ..models.user import User
from ..models.subscription import Subscription, SubscriptionPlan, Invoice, PaymentMethod, Coupon
from ..schemas.billing import (
    SubscriptionPlanCreate, SubscriptionPlanUpdate, SubscriptionPlanResponse,
    SubscriptionCreate, SubscriptionUpdate, SubscriptionResponse,
    PaymentMethodCreate, PaymentMethodResponse,
    InvoiceResponse, PaymentResponse,
    CouponCreate, CouponUpdate, CouponResponse,
    BillingAddressUpdate, BillingAddressResponse,
    UsageRecord, UsageResponse,
    WebhookEvent, BillingDashboardResponse,
    StripeCheckoutSession, StripeCheckoutResponse,
    StripePortalSession, StripePortalResponse,
    BillingAnalytics,
    BillingInterval, SubscriptionStatus, PaymentStatus, InvoiceStatus
)

logger = logging.getLogger(__name__)

# Configure Stripe
stripe.api_key = settings.STRIPE_SECRET_KEY

class BillingService:
    def __init__(self):
        self.stripe_webhook_secret = settings.STRIPE_WEBHOOK_SECRET
        self.frontend_url = settings.FRONTEND_URL
        
    # Subscription Plans Management
    async def get_subscription_plans(
        self, 
        db: Session,
        active_only: bool = True
    ) -> List[SubscriptionPlanResponse]:
        """Get all subscription plans"""
        try:
            query = db.query(SubscriptionPlan)
            
            if active_only:
                query = query.filter(SubscriptionPlan.is_active == True)
            
            plans = query.order_by(SubscriptionPlan.price).all()
            
            return [SubscriptionPlanResponse.from_orm(plan) for plan in plans]
            
        except Exception as e:
            logger.error(f"Error getting subscription plans: {e}")
            raise HTTPException(status_code=500, detail="Failed to get subscription plans")

    async def create_subscription_plan(
        self, 
        db: Session, 
        plan_data: SubscriptionPlanCreate
    ) -> SubscriptionPlanResponse:
        """Create new subscription plan"""
        try:
            # Create Stripe product
            stripe_product = stripe.Product.create(
                name=plan_data.name,
                description=plan_data.description,
                metadata={
                    "plan_type": plan_data.name.lower().replace(" ", "_"),
                    "features": ",".join(plan_data.features)
                }
            )
            
            # Create Stripe price
            stripe_price = stripe.Price.create(
                product=stripe_product.id,
                unit_amount=int(plan_data.price * 100),  # Convert to cents
                currency=plan_data.currency.lower(),
                recurring={
                    "interval": plan_data.billing_interval.value,
                    "interval_count": 1
                }
            )
            
            # Create database record
            plan = SubscriptionPlan(
                name=plan_data.name,
                description=plan_data.description,
                price=plan_data.price,
                currency=plan_data.currency,
                billing_interval=plan_data.billing_interval,
                features=plan_data.features,
                limits=plan_data.limits,
                stripe_product_id=stripe_product.id,
                stripe_price_id=stripe_price.id,
                is_active=True
            )
            
            db.add(plan)
            db.commit()
            db.refresh(plan)
            
            return SubscriptionPlanResponse.from_orm(plan)
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating plan: {e}")
            raise HTTPException(status_code=400, detail=f"Stripe error: {str(e)}")
        except Exception as e:
            logger.error(f"Error creating subscription plan: {e}")
            raise HTTPException(status_code=500, detail="Failed to create subscription plan")

    # User Subscriptions Management
    async def get_user_subscription(
        self, 
        db: Session, 
        user_id: int
    ) -> Optional[SubscriptionResponse]:
        """Get user's current subscription"""
        try:
            subscription = db.query(Subscription).filter(
                and_(
                    Subscription.user_id == user_id,
                    Subscription.status.in_([
                        SubscriptionStatus.ACTIVE,
                        SubscriptionStatus.TRIALING,
                        SubscriptionStatus.PAST_DUE
                    ])
                )
            ).first()
            
            if not subscription:
                return None
            
            return SubscriptionResponse.from_orm(subscription)
            
        except Exception as e:
            logger.error(f"Error getting user subscription: {e}")
            raise HTTPException(status_code=500, detail="Failed to get subscription")

    async def create_subscription(
        self, 
        db: Session, 
        user_id: int, 
        subscription_data: SubscriptionCreate
    ) -> SubscriptionResponse:
        """Create new subscription for user"""
        try:
            # Get user
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise HTTPException(status_code=404, detail="User not found")
            
            # Get subscription plan
            plan = db.query(SubscriptionPlan).filter(
                SubscriptionPlan.id == subscription_data.plan_id
            ).first()
            if not plan:
                raise HTTPException(status_code=404, detail="Subscription plan not found")
            
            # Check if user already has active subscription
            existing_subscription = await self.get_user_subscription(db, user_id)
            if existing_subscription:
                raise HTTPException(
                    status_code=400, 
                    detail="User already has an active subscription"
                )
            
            # Create or get Stripe customer
            stripe_customer = await self._get_or_create_stripe_customer(user)
            
            # Create Stripe subscription
            stripe_subscription_data = {
                "customer": stripe_customer.id,
                "items": [{"price": plan.stripe_price_id}],
                "metadata": {
                    "user_id": str(user_id),
                    "plan_id": str(plan.id)
                }
            }
            
            # Add trial period if specified
            if subscription_data.trial_days and subscription_data.trial_days > 0:
                stripe_subscription_data["trial_period_days"] = subscription_data.trial_days
            
            # Add coupon if provided
            if subscription_data.coupon_code:
                coupon = await self._validate_coupon(db, subscription_data.coupon_code)
                if coupon:
                    stripe_subscription_data["coupon"] = coupon.stripe_coupon_id
            
            stripe_subscription = stripe.Subscription.create(**stripe_subscription_data)
            
            # Calculate dates
            current_period_start = datetime.fromtimestamp(stripe_subscription.current_period_start)
            current_period_end = datetime.fromtimestamp(stripe_subscription.current_period_end)
            trial_end = None
            if stripe_subscription.trial_end:
                trial_end = datetime.fromtimestamp(stripe_subscription.trial_end)
            
            # Create database record
            subscription = Subscription(
                user_id=user_id,
                plan_id=plan.id,
                stripe_subscription_id=stripe_subscription.id,
                stripe_customer_id=stripe_customer.id,
                status=SubscriptionStatus(stripe_subscription.status),
                current_period_start=current_period_start,
                current_period_end=current_period_end,
                trial_end=trial_end,
                cancel_at_period_end=stripe_subscription.cancel_at_period_end,
                metadata={
                    "stripe_subscription": stripe_subscription,
                    "coupon_applied": subscription_data.coupon_code
                }
            )
            
            db.add(subscription)
            db.commit()
            db.refresh(subscription)
            
            return SubscriptionResponse.from_orm(subscription)
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating subscription: {e}")
            raise HTTPException(status_code=400, detail=f"Stripe error: {str(e)}")
        except Exception as e:
            logger.error(f"Error creating subscription: {e}")
            raise HTTPException(status_code=500, detail="Failed to create subscription")

    async def update_subscription(
        self, 
        db: Session, 
        user_id: int, 
        subscription_data: SubscriptionUpdate
    ) -> SubscriptionResponse:
        """Update user subscription"""
        try:
            # Get current subscription
            subscription = db.query(Subscription).filter(
                and_(
                    Subscription.user_id == user_id,
                    Subscription.status.in_([
                        SubscriptionStatus.ACTIVE,
                        SubscriptionStatus.TRIALING,
                        SubscriptionStatus.PAST_DUE
                    ])
                )
            ).first()
            
            if not subscription:
                raise HTTPException(status_code=404, detail="No active subscription found")
            
            # Update Stripe subscription
            update_data = {}
            
            if subscription_data.plan_id:
                # Get new plan
                new_plan = db.query(SubscriptionPlan).filter(
                    SubscriptionPlan.id == subscription_data.plan_id
                ).first()
                if not new_plan:
                    raise HTTPException(status_code=404, detail="New plan not found")
                
                # Update subscription items
                stripe_subscription = stripe.Subscription.retrieve(subscription.stripe_subscription_id)
                update_data["items"] = [{
                    "id": stripe_subscription["items"]["data"][0]["id"],
                    "price": new_plan.stripe_price_id
                }]
                
                subscription.plan_id = new_plan.id
            
            if subscription_data.cancel_at_period_end is not None:
                update_data["cancel_at_period_end"] = subscription_data.cancel_at_period_end
                subscription.cancel_at_period_end = subscription_data.cancel_at_period_end
            
            # Update Stripe subscription
            if update_data:
                stripe.Subscription.modify(
                    subscription.stripe_subscription_id,
                    **update_data
                )
            
            subscription.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(subscription)
            
            return SubscriptionResponse.from_orm(subscription)
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error updating subscription: {e}")
            raise HTTPException(status_code=400, detail=f"Stripe error: {str(e)}")
        except Exception as e:
            logger.error(f"Error updating subscription: {e}")
            raise HTTPException(status_code=500, detail="Failed to update subscription")

    async def cancel_subscription(
        self, 
        db: Session, 
        user_id: int, 
        immediate: bool = False
    ) -> SubscriptionResponse:
        """Cancel user subscription"""
        try:
            # Get current subscription
            subscription = db.query(Subscription).filter(
                and_(
                    Subscription.user_id == user_id,
                    Subscription.status.in_([
                        SubscriptionStatus.ACTIVE,
                        SubscriptionStatus.TRIALING,
                        SubscriptionStatus.PAST_DUE
                    ])
                )
            ).first()
            
            if not subscription:
                raise HTTPException(status_code=404, detail="No active subscription found")
            
            # Cancel Stripe subscription
            if immediate:
                stripe.Subscription.delete(subscription.stripe_subscription_id)
                subscription.status = SubscriptionStatus.CANCELED
                subscription.canceled_at = datetime.utcnow()
            else:
                stripe.Subscription.modify(
                    subscription.stripe_subscription_id,
                    cancel_at_period_end=True
                )
                subscription.cancel_at_period_end = True
            
            subscription.updated_at = datetime.utcnow()
            db.commit()
            db.refresh(subscription)
            
            return SubscriptionResponse.from_orm(subscription)
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error canceling subscription: {e}")
            raise HTTPException(status_code=400, detail=f"Stripe error: {str(e)}")
        except Exception as e:
            logger.error(f"Error canceling subscription: {e}")
            raise HTTPException(status_code=500, detail="Failed to cancel subscription")

    # Stripe Checkout and Portal
    async def create_checkout_session(
        self, 
        db: Session, 
        user_id: int, 
        checkout_data: StripeCheckoutSession
    ) -> StripeCheckoutResponse:
        """Create Stripe checkout session"""
        try:
            # Get user
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise HTTPException(status_code=404, detail="User not found")
            
            # Get subscription plan
            plan = db.query(SubscriptionPlan).filter(
                SubscriptionPlan.id == checkout_data.plan_id
            ).first()
            if not plan:
                raise HTTPException(status_code=404, detail="Subscription plan not found")
            
            # Create or get Stripe customer
            stripe_customer = await self._get_or_create_stripe_customer(user)
            
            # Prepare checkout session data
            session_data = {
                "customer": stripe_customer.id,
                "payment_method_types": ["card"],
                "line_items": [{
                    "price": plan.stripe_price_id,
                    "quantity": 1
                }],
                "mode": "subscription",
                "success_url": f"{self.frontend_url}/billing/success?session_id={{CHECKOUT_SESSION_ID}}",
                "cancel_url": f"{self.frontend_url}/billing/cancel",
                "metadata": {
                    "user_id": str(user_id),
                    "plan_id": str(plan.id)
                }
            }
            
            # Add trial period if specified
            if checkout_data.trial_days and checkout_data.trial_days > 0:
                session_data["subscription_data"] = {
                    "trial_period_days": checkout_data.trial_days
                }
            
            # Add coupon if provided
            if checkout_data.coupon_code:
                coupon = await self._validate_coupon(db, checkout_data.coupon_code)
                if coupon:
                    session_data["discounts"] = [{
                        "coupon": coupon.stripe_coupon_id
                    }]
            
            # Create checkout session
            session = stripe.checkout.Session.create(**session_data)
            
            return StripeCheckoutResponse(
                session_id=session.id,
                url=session.url
            )
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating checkout session: {e}")
            raise HTTPException(status_code=400, detail=f"Stripe error: {str(e)}")
        except Exception as e:
            logger.error(f"Error creating checkout session: {e}")
            raise HTTPException(status_code=500, detail="Failed to create checkout session")

    async def create_portal_session(
        self, 
        db: Session, 
        user_id: int, 
        portal_data: StripePortalSession
    ) -> StripePortalResponse:
        """Create Stripe customer portal session"""
        try:
            # Get user
            user = db.query(User).filter(User.id == user_id).first()
            if not user:
                raise HTTPException(status_code=404, detail="User not found")
            
            # Get user's Stripe customer ID
            subscription = db.query(Subscription).filter(
                Subscription.user_id == user_id
            ).first()
            
            if not subscription or not subscription.stripe_customer_id:
                raise HTTPException(
                    status_code=404, 
                    detail="No billing information found"
                )
            
            # Create portal session
            session = stripe.billing_portal.Session.create(
                customer=subscription.stripe_customer_id,
                return_url=portal_data.return_url or f"{self.frontend_url}/billing"
            )
            
            return StripePortalResponse(url=session.url)
            
        except stripe.error.StripeError as e:
            logger.error(f"Stripe error creating portal session: {e}")
            raise HTTPException(status_code=400, detail=f"Stripe error: {str(e)}")
        except Exception as e:
            logger.error(f"Error creating portal session: {e}")
            raise HTTPException(status_code=500, detail="Failed to create portal session")

    # Payment Methods
    async def get_payment_methods(
        self, 
        db: Session, 
        user_id: int
    ) -> List[PaymentMethodResponse]:
        """Get user's payment methods"""
        try:
            payment_methods = db.query(PaymentMethod).filter(
                PaymentMethod.user_id == user_id
            ).all()
            
            return [PaymentMethodResponse.from_orm(pm) for pm in payment_methods]
            
        except Exception as e:
            logger.error(f"Error getting payment methods: {e}")
            raise HTTPException(status_code=500, detail="Failed to get payment methods")

    # Invoices
    async def get_user_invoices(
        self, 
        db: Session, 
        user_id: int,
        limit: int = 10,
        offset: int = 0
    ) -> List[InvoiceResponse]:
        """Get user's invoices"""
        try:
            invoices = db.query(Invoice).filter(
                Invoice.user_id == user_id
            ).order_by(desc(Invoice.created_at)).offset(offset).limit(limit).all()
            
            return [InvoiceResponse.from_orm(invoice) for invoice in invoices]
            
        except Exception as e:
            logger.error(f"Error getting user invoices: {e}")
            raise HTTPException(status_code=500, detail="Failed to get invoices")

    # Usage and Analytics
    async def record_usage(
        self, 
        db: Session, 
        user_id: int, 
        usage_data: UsageRecord
    ) -> UsageResponse:
        """Record usage for billing"""
        try:
            # Get user's subscription
            subscription = await self.get_user_subscription(db, user_id)
            if not subscription:
                raise HTTPException(status_code=404, detail="No active subscription found")
            
            # Record usage in Stripe (if metered billing)
            if usage_data.quantity > 0:
                # This would be used for metered billing
                # stripe.SubscriptionItem.create_usage_record(...)
                pass
            
            # Update local usage tracking
            # You might want to store usage in a separate table
            
            return UsageResponse(
                user_id=user_id,
                metric=usage_data.metric,
                quantity=usage_data.quantity,
                timestamp=usage_data.timestamp or datetime.utcnow()
            )
            
        except Exception as e:
            logger.error(f"Error recording usage: {e}")
            raise HTTPException(status_code=500, detail="Failed to record usage")

    async def get_billing_dashboard(
        self, 
        db: Session, 
        user_id: int
    ) -> BillingDashboardResponse:
        """Get billing dashboard data"""
        try:
            # Get current subscription
            subscription = await self.get_user_subscription(db, user_id)
            
            # Get recent invoices
            recent_invoices = await self.get_user_invoices(db, user_id, limit=5)
            
            # Get payment methods
            payment_methods = await self.get_payment_methods(db, user_id)
            
            # Calculate usage (simplified)
            current_usage = {
                "messages_sent": 0,
                "ai_requests": 0,
                "storage_used": 0
            }
            
            return BillingDashboardResponse(
                subscription=subscription,
                recent_invoices=recent_invoices,
                payment_methods=payment_methods,
                current_usage=current_usage
            )
            
        except Exception as e:
            logger.error(f"Error getting billing dashboard: {e}")
            raise HTTPException(status_code=500, detail="Failed to get billing dashboard")

    # Coupons
    async def validate_coupon(
        self, 
        db: Session, 
        coupon_code: str
    ) -> Optional[CouponResponse]:
        """Validate coupon code"""
        try:
            coupon = await self._validate_coupon(db, coupon_code)
            if coupon:
                return CouponResponse.from_orm(coupon)
            return None
            
        except Exception as e:
            logger.error(f"Error validating coupon: {e}")
            return None

    # Webhook handling
    async def handle_stripe_webhook(
        self, 
        db: Session, 
        payload: bytes, 
        signature: str
    ) -> Dict[str, Any]:
        """Handle Stripe webhook events"""
        try:
            # Verify webhook signature
            event = stripe.Webhook.construct_event(
                payload, signature, self.stripe_webhook_secret
            )
            
            # Process event
            if event["type"] == "customer.subscription.created":
                await self._handle_subscription_created(db, event["data"]["object"])
            elif event["type"] == "customer.subscription.updated":
                await self._handle_subscription_updated(db, event["data"]["object"])
            elif event["type"] == "customer.subscription.deleted":
                await self._handle_subscription_deleted(db, event["data"]["object"])
            elif event["type"] == "invoice.payment_succeeded":
                await self._handle_payment_succeeded(db, event["data"]["object"])
            elif event["type"] == "invoice.payment_failed":
                await self._handle_payment_failed(db, event["data"]["object"])
            
            return {"status": "success", "event_type": event["type"]}
            
        except stripe.error.SignatureVerificationError as e:
            logger.error(f"Webhook signature verification failed: {e}")
            raise HTTPException(status_code=400, detail="Invalid signature")
        except Exception as e:
            logger.error(f"Error handling webhook: {e}")
            raise HTTPException(status_code=500, detail="Webhook processing failed")

    # Helper methods
    async def _get_or_create_stripe_customer(self, user: User) -> stripe.Customer:
        """Get or create Stripe customer for user"""
        try:
            # Check if user already has a Stripe customer ID
            if user.stripe_customer_id:
                try:
                    return stripe.Customer.retrieve(user.stripe_customer_id)
                except stripe.error.InvalidRequestError:
                    # Customer doesn't exist, create new one
                    pass
            
            # Create new Stripe customer
            customer = stripe.Customer.create(
                email=user.email,
                name=user.full_name,
                metadata={"user_id": str(user.id)}
            )
            
            # Update user with Stripe customer ID
            user.stripe_customer_id = customer.id
            
            return customer
            
        except Exception as e:
            logger.error(f"Error creating Stripe customer: {e}")
            raise

    async def _validate_coupon(self, db: Session, coupon_code: str) -> Optional[Coupon]:
        """Validate coupon code"""
        try:
            coupon = db.query(Coupon).filter(
                and_(
                    Coupon.code == coupon_code,
                    Coupon.is_active == True,
                    or_(
                        Coupon.expires_at.is_(None),
                        Coupon.expires_at > datetime.utcnow()
                    ),
                    or_(
                        Coupon.max_uses.is_(None),
                        Coupon.used_count < Coupon.max_uses
                    )
                )
            ).first()
            
            return coupon
            
        except Exception as e:
            logger.error(f"Error validating coupon: {e}")
            return None

    async def _handle_subscription_created(self, db: Session, stripe_subscription: Dict[str, Any]):
        """Handle subscription created webhook"""
        # Implementation for subscription created
        pass

    async def _handle_subscription_updated(self, db: Session, stripe_subscription: Dict[str, Any]):
        """Handle subscription updated webhook"""
        # Implementation for subscription updated
        pass

    async def _handle_subscription_deleted(self, db: Session, stripe_subscription: Dict[str, Any]):
        """Handle subscription deleted webhook"""
        # Implementation for subscription deleted
        pass

    async def _handle_payment_succeeded(self, db: Session, stripe_invoice: Dict[str, Any]):
        """Handle payment succeeded webhook"""
        # Implementation for payment succeeded
        pass

    async def _handle_payment_failed(self, db: Session, stripe_invoice: Dict[str, Any]):
        """Handle payment failed webhook"""
        # Implementation for payment failed
        pass

# Create global instance
billing_service = BillingService()
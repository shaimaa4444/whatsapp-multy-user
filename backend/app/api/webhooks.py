#!/usr/bin/env python3
"""
Webhook endpoints for external services
"""

from typing import Dict, Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, Request, BackgroundTasks, Header
from sqlalchemy.ext.asyncio import AsyncSession
import hmac
import hashlib
import json

from app.core import (
    get_db,
    get_logger,
    publish_event,
    EventType,
    settings
)
from app.services import (
    ConversationService,
    SubscriptionService,
    BillingService
)
from app.core.exceptions import (
    BaseAppException
)

webhook_router = APIRouter()


@webhook_router.post("/whatsapp")
async def whatsapp_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Handle WhatsApp webhook events
    """
    try:
        # Get raw body for signature verification
        body = await request.body()
        
        # Verify webhook signature if configured
        if settings.WHATSAPP_WEBHOOK_SECRET:
            signature = request.headers.get("X-Hub-Signature-256")
            if not signature:
                raise BaseAppException("Missing webhook signature")
            
            expected_signature = hmac.new(
                settings.WHATSAPP_WEBHOOK_SECRET.encode(),
                body,
                hashlib.sha256
            ).hexdigest()
            
            if not hmac.compare_digest(f"sha256={expected_signature}", signature):
                raise BaseAppException("Invalid webhook signature")
        
        # Parse webhook data
        webhook_data = json.loads(body.decode())
        
        # Process webhook in background
        # TODO: Implement WhatsAppService.process_webhook
        # background_tasks.add_task(
        #     WhatsAppService.process_webhook,
        #     webhook_data
        # )
        
        get_logger().info(f"WhatsApp webhook received: {webhook_data.get('object', 'unknown')}")
        
        return {"status": "received"}
        
    except json.JSONDecodeError:
        get_logger().error("Invalid JSON in WhatsApp webhook")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid JSON payload"
        )
    except Exception as e:
        get_logger().error(f"WhatsApp webhook error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to process webhook"
        )


@webhook_router.get("/whatsapp")
async def verify_whatsapp_webhook(
    request: Request
) -> str:
    """
    Verify WhatsApp webhook subscription
    """
    try:
        # Get query parameters
        hub_mode = request.query_params.get("hub.mode")
        hub_challenge = request.query_params.get("hub.challenge")
        hub_verify_token = request.query_params.get("hub.verify_token")
        
        # Verify the webhook
        if (
            hub_mode == "subscribe" and
            hub_verify_token == settings.WHATSAPP_VERIFY_TOKEN
        ):
            get_logger().info("WhatsApp webhook verification successful")
            return hub_challenge
        else:
            get_logger().warning("WhatsApp webhook verification failed")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid verify token"
            )
            
    except Exception as e:
        get_logger().error(f"WhatsApp webhook verification error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Webhook verification failed"
        )


@webhook_router.post("/stripe")
async def stripe_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    stripe_signature: str = Header(None, alias="stripe-signature"),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Handle Stripe webhook events
    """
    try:
        # Get raw body for signature verification
        body = await request.body()
        
        # Verify webhook signature
        if not stripe_signature:
            raise BaseAppException("Missing Stripe signature")
        
        # Verify and construct event
        # TODO: Implement StripeService.verify_webhook
        # event = await StripeService.verify_webhook(
        #     body,
        #     stripe_signature,
        #     settings.STRIPE_WEBHOOK_SECRET
        # )
        
        # Process webhook in background
        # TODO: Implement StripeService.process_webhook
        # background_tasks.add_task(
        #     StripeService.process_webhook,
        #     event,
        #     db
        # )
        
        get_logger().info(f"Stripe webhook received: stripe_event")
        
        return {"status": "received"}
        
    except Exception as e:
        get_logger().error(f"Stripe webhook error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to process Stripe webhook"
        )


@webhook_router.post("/ai-service")
async def ai_service_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Handle AI service webhook events
    """
    try:
        # Verify authorization if configured
        if settings.AI_WEBHOOK_TOKEN:
            if not authorization or authorization != f"Bearer {settings.AI_WEBHOOK_TOKEN}":
                raise BaseAppException("Invalid authorization")
        
        # Parse webhook data
        webhook_data = await request.json()
        
        # Validate required fields
        if "event_type" not in webhook_data:
            raise BaseAppException("Missing event_type")
        
        event_type = webhook_data["event_type"]
        
        # Process different AI service events
        if event_type == "model_training_completed":
            background_tasks.add_task(
                _handle_model_training_completed,
                webhook_data,
                db
            )
        elif event_type == "knowledge_base_updated":
            background_tasks.add_task(
                _handle_knowledge_base_updated,
                webhook_data,
                db
            )
        elif event_type == "ai_response_feedback":
            background_tasks.add_task(
                _handle_ai_response_feedback,
                webhook_data,
                db
            )
        else:
            get_logger().warning(f"Unknown AI service event type: {event_type}")
        
        get_logger().info(f"AI service webhook received: {event_type}")
        
        return {"status": "received"}
        
    except Exception as e:
        get_logger().error(f"AI service webhook error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to process AI service webhook"
        )


@webhook_router.post("/system-health")
async def system_health_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    authorization: Optional[str] = Header(None)
) -> Dict[str, str]:
    """
    Handle system health monitoring webhooks
    """
    try:
        # Verify authorization
        if settings.SYSTEM_WEBHOOK_TOKEN:
            if not authorization or authorization != f"Bearer {settings.SYSTEM_WEBHOOK_TOKEN}":
                raise BaseAppException("Invalid authorization")
        
        # Parse webhook data
        webhook_data = await request.json()
        
        # Process health alert in background
        background_tasks.add_task(
            _handle_system_health_alert,
            webhook_data
        )
        
        get_logger().info(f"System health webhook received: {webhook_data.get('alert_type', 'unknown')}")
        
        return {"status": "received"}
        
    except Exception as e:
        get_logger().error(f"System health webhook error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to process system health webhook"
        )


@webhook_router.post("/email-service")
async def email_service_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Handle email service webhooks (delivery status, bounces, etc.)
    """
    try:
        # Verify authorization
        if settings.EMAIL_WEBHOOK_TOKEN:
            if not authorization or authorization != f"Bearer {settings.EMAIL_WEBHOOK_TOKEN}":
                raise BaseAppException("Invalid authorization")
        
        # Parse webhook data
        webhook_data = await request.json()
        
        # Process email event in background
        background_tasks.add_task(
            _handle_email_event,
            webhook_data,
            db
        )
        
        get_logger().info(f"Email service webhook received: {webhook_data.get('event_type', 'unknown')}")
        
        return {"status": "received"}
        
    except Exception as e:
        get_logger().error(f"Email service webhook error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to process email service webhook"
        )


# Background task handlers

async def _handle_model_training_completed(
    webhook_data: Dict[str, Any],
    db: AsyncSession
) -> None:
    """
    Handle AI model training completion
    """
    try:
        model_id = webhook_data.get("model_id")
        user_id = webhook_data.get("user_id")
        status = webhook_data.get("status")
        metrics = webhook_data.get("metrics", {})
        
        if model_id and user_id:
            # Update model status in database
            # await AIService.update_model_training_status(
            #     db, model_id, status, metrics
            # )
            
            # Publish event
            await publish_event(
                EventType.AI_MODEL_TRAINING_COMPLETED,
                {
                    "model_id": model_id,
                    "user_id": user_id,
                    "status": status,
                    "metrics": metrics
                },
                user_id=UUID(user_id)
            )
            
            get_logger().info(f"Model training completed: {model_id} - {status}")
        
    except Exception as e:
        get_logger().error(f"Handle model training completed error: {str(e)}")


async def _handle_knowledge_base_updated(
    webhook_data: Dict[str, Any],
    db: AsyncSession
) -> None:
    """
    Handle knowledge base update completion
    """
    try:
        kb_id = webhook_data.get("knowledge_base_id")
        user_id = webhook_data.get("user_id")
        documents_processed = webhook_data.get("documents_processed", 0)
        
        if kb_id and user_id:
            # Update knowledge base status
            # await AIService.update_knowledge_base_status(
            #     db, kb_id, "ready", documents_processed
            # )
            
            # Publish event
            await publish_event(
                EventType.KNOWLEDGE_BASE_UPDATED,
                {
                    "knowledge_base_id": kb_id,
                    "user_id": user_id,
                    "documents_processed": documents_processed
                },
                user_id=UUID(user_id)
            )
            
            get_logger().info(f"Knowledge base updated: {kb_id} - {documents_processed} documents")
        
    except Exception as e:
        get_logger().error(f"Handle knowledge base updated error: {str(e)}")


async def _handle_ai_response_feedback(
    webhook_data: Dict[str, Any],
    db: AsyncSession
) -> None:
    """
    Handle AI response feedback
    """
    try:
        response_id = webhook_data.get("response_id")
        user_id = webhook_data.get("user_id")
        feedback = webhook_data.get("feedback")
        rating = webhook_data.get("rating")
        
        if response_id and user_id:
            # Store feedback in database
            # await AIService.store_response_feedback(
            #     db, response_id, feedback, rating
            # )
            
            get_logger().info(f"AI response feedback received: {response_id} - {rating}")
        
    except Exception as e:
        get_logger().error(f"Handle AI response feedback error: {str(e)}")


async def _handle_system_health_alert(
    webhook_data: Dict[str, Any]
) -> None:
    """
    Handle system health alerts
    """
    try:
        alert_type = webhook_data.get("alert_type")
        severity = webhook_data.get("severity")
        message = webhook_data.get("message")
        metrics = webhook_data.get("metrics", {})
        
        # Publish system alert event
        await publish_event(
            EventType.SYSTEM_ALERT,
            {
                "alert_type": alert_type,
                "severity": severity,
                "message": message,
                "metrics": metrics,
                "timestamp": webhook_data.get("timestamp")
            }
        )
        
        get_logger().warning(f"System health alert: {alert_type} - {severity} - {message}")
        
    except Exception as e:
        get_logger().error(f"Handle system health alert error: {str(e)}")


async def _handle_email_event(
    webhook_data: Dict[str, Any],
    db: AsyncSession
) -> None:
    """
    Handle email service events
    """
    try:
        event_type = webhook_data.get("event_type")
        email_id = webhook_data.get("email_id")
        recipient = webhook_data.get("recipient")
        status = webhook_data.get("status")
        
        if event_type and email_id:
            # Update email status in database
            # await EmailService.update_email_status(
            #     db, email_id, status, webhook_data
            # )
            
            get_logger().info(f"Email event: {event_type} - {email_id} - {status}")
        
    except Exception as e:
        get_logger().error(f"Handle email event error: {str(e)}")
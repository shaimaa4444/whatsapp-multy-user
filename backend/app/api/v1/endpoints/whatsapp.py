#!/usr/bin/env python3
"""
WhatsApp integration endpoints
"""

from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import (
    get_db,
    get_current_active_user,
    get_current_superuser,
    logger,
    publish_event,
    EventType,
    cache_manager
)
from app.models import User, WhatsAppSession
from app.schemas import (
    WhatsAppSessionResponse,
    WhatsAppSessionCreate,
    WhatsAppSessionUpdate,
    WhatsAppSessionList,
    WhatsAppStats,
    WhatsAppContact,
    WhatsAppMessage,
    QRCodeResponse
)
from app.services import (
    WhatsAppService,
    ConversationService,
    MessageService
)
from app.core.exceptions import (
    NotFoundError,
    ValidationError,
    PermissionError,
    WhatsAppError
)

router = APIRouter()


@router.get("/sessions", response_model=WhatsAppSessionList)
async def get_whatsapp_sessions(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get user WhatsApp sessions
    """
    try:
        sessions, total = await WhatsAppService.get_user_sessions(
            db,
            user_id=current_user.id,
            skip=skip,
            limit=limit,
            status=status
        )
        
        return {
            "sessions": sessions,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"Get WhatsApp sessions error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve WhatsApp sessions"
        )


@router.post("/sessions", response_model=WhatsAppSessionResponse, status_code=status.HTTP_201_CREATED)
async def create_whatsapp_session(
    session_data: WhatsAppSessionCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> WhatsAppSession:
    """
    Create new WhatsApp session
    """
    try:
        # Check if user already has an active session
        existing_session = await WhatsAppService.get_active_session(db, current_user.id)
        
        if existing_session:
            raise ValidationError("User already has an active WhatsApp session")
        
        # Create session
        session = await WhatsAppService.create_session(
            db,
            user_id=current_user.id,
            session_name=session_data.session_name,
            phone_number=session_data.phone_number,
            settings=session_data.settings
        )
        
        # Initialize WhatsApp client in background
        background_tasks.add_task(
            WhatsAppService.initialize_client,
            session.id,
            current_user.id
        )
        
        # Publish session created event
        await publish_event(
            EventType.WHATSAPP_SESSION_CREATED,
            {
                "user_id": current_user.id,
                "session_id": session.id,
                "session_name": session_data.session_name,
                "phone_number": session_data.phone_number
            },
            user_id=current_user.id
        )
        
        logger.info(f"WhatsApp session created: {current_user.email} - {session.id}")
        
        return session
        
    except Exception as e:
        logger.error(f"Create WhatsApp session error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/sessions/{session_id}", response_model=WhatsAppSessionResponse)
async def get_whatsapp_session(
    session_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> WhatsAppSession:
    """
    Get WhatsApp session by ID
    """
    try:
        session = await WhatsAppService.get_session_by_id(db, session_id)
        
        if not session:
            raise NotFoundError("WhatsApp session not found")
        
        if session.user_id != current_user.id:
            raise PermissionError("Access denied")
        
        return session
        
    except Exception as e:
        logger.error(f"Get WhatsApp session error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.put("/sessions/{session_id}", response_model=WhatsAppSessionResponse)
async def update_whatsapp_session(
    session_id: UUID,
    session_data: WhatsAppSessionUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> WhatsAppSession:
    """
    Update WhatsApp session
    """
    try:
        session = await WhatsAppService.get_session_by_id(db, session_id)
        
        if not session:
            raise NotFoundError("WhatsApp session not found")
        
        if session.user_id != current_user.id:
            raise PermissionError("Access denied")
        
        updated_session = await WhatsAppService.update_session(
            db,
            session_id,
            session_data.dict(exclude_unset=True)
        )
        
        logger.info(f"WhatsApp session updated: {current_user.email} - {session_id}")
        
        return updated_session
        
    except Exception as e:
        logger.error(f"Update WhatsApp session error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/sessions/{session_id}")
async def delete_whatsapp_session(
    session_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete WhatsApp session
    """
    try:
        session = await WhatsAppService.get_session_by_id(db, session_id)
        
        if not session:
            raise NotFoundError("WhatsApp session not found")
        
        if session.user_id != current_user.id:
            raise PermissionError("Access denied")
        
        # Stop session if active
        if session.status == "connected":
            await WhatsAppService.disconnect_session(session_id)
        
        # Delete session
        await WhatsAppService.delete_session(db, session_id)
        
        # Publish session deleted event
        await publish_event(
            EventType.WHATSAPP_SESSION_DELETED,
            {
                "user_id": current_user.id,
                "session_id": session_id,
                "session_name": session.session_name
            },
            user_id=current_user.id
        )
        
        logger.info(f"WhatsApp session deleted: {current_user.email} - {session_id}")
        
        return {"message": "WhatsApp session deleted successfully"}
        
    except Exception as e:
        logger.error(f"Delete WhatsApp session error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/sessions/{session_id}/connect")
async def connect_whatsapp_session(
    session_id: UUID,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Connect WhatsApp session
    """
    try:
        session = await WhatsAppService.get_session_by_id(db, session_id)
        
        if not session:
            raise NotFoundError("WhatsApp session not found")
        
        if session.user_id != current_user.id:
            raise PermissionError("Access denied")
        
        if session.status == "connected":
            return {"message": "Session is already connected"}
        
        # Connect session in background
        background_tasks.add_task(
            WhatsAppService.connect_session,
            session_id,
            current_user.id
        )
        
        logger.info(f"WhatsApp session connection initiated: {current_user.email} - {session_id}")
        
        return {"message": "Connection initiated. Check QR code if required."}
        
    except Exception as e:
        logger.error(f"Connect WhatsApp session error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/sessions/{session_id}/disconnect")
async def disconnect_whatsapp_session(
    session_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Disconnect WhatsApp session
    """
    try:
        session = await WhatsAppService.get_session_by_id(db, session_id)
        
        if not session:
            raise NotFoundError("WhatsApp session not found")
        
        if session.user_id != current_user.id:
            raise PermissionError("Access denied")
        
        if session.status == "disconnected":
            return {"message": "Session is already disconnected"}
        
        # Disconnect session
        await WhatsAppService.disconnect_session(session_id)
        
        # Publish session disconnected event
        await publish_event(
            EventType.WHATSAPP_SESSION_DISCONNECTED,
            {
                "user_id": current_user.id,
                "session_id": session_id,
                "session_name": session.session_name
            },
            user_id=current_user.id
        )
        
        logger.info(f"WhatsApp session disconnected: {current_user.email} - {session_id}")
        
        return {"message": "Session disconnected successfully"}
        
    except Exception as e:
        logger.error(f"Disconnect WhatsApp session error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/sessions/{session_id}/qr", response_model=QRCodeResponse)
async def get_qr_code(
    session_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get QR code for WhatsApp session authentication
    """
    try:
        session = await WhatsAppService.get_session_by_id(db, session_id)
        
        if not session:
            raise NotFoundError("WhatsApp session not found")
        
        if session.user_id != current_user.id:
            raise PermissionError("Access denied")
        
        # Get QR code
        qr_data = await WhatsAppService.get_qr_code(session_id)
        
        if not qr_data:
            raise WhatsAppError("QR code not available. Session may already be connected.")
        
        return {
            "qr_code": qr_data["qr_code"],
            "expires_at": qr_data["expires_at"],
            "status": "waiting_for_scan"
        }
        
    except Exception as e:
        logger.error(f"Get QR code error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/sessions/{session_id}/status")
async def get_session_status(
    session_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get WhatsApp session status
    """
    try:
        session = await WhatsAppService.get_session_by_id(db, session_id)
        
        if not session:
            raise NotFoundError("WhatsApp session not found")
        
        if session.user_id != current_user.id:
            raise PermissionError("Access denied")
        
        # Get real-time status
        status_info = await WhatsAppService.get_session_status(session_id)
        
        return {
            "session_id": session_id,
            "status": status_info["status"],
            "connected_at": status_info.get("connected_at"),
            "last_seen": status_info.get("last_seen"),
            "phone_number": session.phone_number,
            "battery_level": status_info.get("battery_level"),
            "is_online": status_info.get("is_online", False)
        }
        
    except Exception as e:
        logger.error(f"Get session status error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get session status"
        )


@router.get("/sessions/{session_id}/contacts", response_model=List[WhatsAppContact])
async def get_whatsapp_contacts(
    session_id: UUID,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    search: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> List[Dict[str, Any]]:
    """
    Get WhatsApp contacts
    """
    try:
        session = await WhatsAppService.get_session_by_id(db, session_id)
        
        if not session:
            raise NotFoundError("WhatsApp session not found")
        
        if session.user_id != current_user.id:
            raise PermissionError("Access denied")
        
        if session.status != "connected":
            raise WhatsAppError("Session is not connected")
        
        # Get contacts
        contacts = await WhatsAppService.get_contacts(
            session_id,
            skip=skip,
            limit=limit,
            search=search
        )
        
        return contacts
        
    except Exception as e:
        logger.error(f"Get WhatsApp contacts error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve contacts"
        )


@router.post("/sessions/{session_id}/send-message")
async def send_whatsapp_message(
    session_id: UUID,
    to_number: str,
    message: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Send WhatsApp message directly
    """
    try:
        session = await WhatsAppService.get_session_by_id(db, session_id)
        
        if not session:
            raise NotFoundError("WhatsApp session not found")
        
        if session.user_id != current_user.id:
            raise PermissionError("Access denied")
        
        if session.status != "connected":
            raise WhatsAppError("Session is not connected")
        
        # Send message in background
        background_tasks.add_task(
            WhatsAppService.send_direct_message,
            session_id,
            to_number,
            message,
            current_user.id
        )
        
        logger.info(f"Direct WhatsApp message sent: {current_user.email} - {to_number}")
        
        return {"message": "Message sent successfully"}
        
    except Exception as e:
        logger.error(f"Send WhatsApp message error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/sessions/{session_id}/stats", response_model=WhatsAppStats)
async def get_whatsapp_stats(
    session_id: UUID,
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get WhatsApp session statistics
    """
    try:
        session = await WhatsAppService.get_session_by_id(db, session_id)
        
        if not session:
            raise NotFoundError("WhatsApp session not found")
        
        if session.user_id != current_user.id:
            raise PermissionError("Access denied")
        
        stats = await WhatsAppService.get_session_stats(
            db,
            session_id,
            date_from=date_from,
            date_to=date_to
        )
        
        return stats
        
    except Exception as e:
        logger.error(f"Get WhatsApp stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve WhatsApp statistics"
        )


@router.post("/webhook")
async def whatsapp_webhook(
    webhook_data: Dict[str, Any],
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Handle WhatsApp webhooks
    """
    try:
        # Validate webhook signature if configured
        # await WhatsAppService.validate_webhook_signature(webhook_data)
        
        # Process webhook in background
        background_tasks.add_task(
            WhatsAppService.process_webhook,
            webhook_data
        )
        
        logger.info(f"WhatsApp webhook received: {webhook_data.get('type', 'unknown')}")
        
        return {"status": "received"}
        
    except Exception as e:
        logger.error(f"WhatsApp webhook error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to process webhook"
        )


@router.get("/webhook/verify")
async def verify_webhook(
    hub_mode: str = Query(..., alias="hub.mode"),
    hub_challenge: str = Query(..., alias="hub.challenge"),
    hub_verify_token: str = Query(..., alias="hub.verify_token")
) -> str:
    """
    Verify WhatsApp webhook
    """
    try:
        if await WhatsAppService.verify_webhook_token(hub_verify_token):
            logger.info(f"Webhook verification successful")
            return hub_challenge
        else:
            logger.warning(f"Webhook verification failed")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Invalid verify token"
            )
            
    except Exception as e:
        logger.error(f"Webhook verification error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Webhook verification failed"
        )


# Admin endpoints
@router.get("/admin/sessions", response_model=WhatsAppSessionList)
async def get_all_whatsapp_sessions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    status: Optional[str] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get all WhatsApp sessions (Admin only)
    """
    try:
        sessions, total = await WhatsAppService.get_all_sessions(
            db,
            skip=skip,
            limit=limit,
            status=status
        )
        
        return {
            "sessions": sessions,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"Get all WhatsApp sessions error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve WhatsApp sessions"
        )


@router.get("/admin/stats", response_model=WhatsAppStats)
async def get_admin_whatsapp_stats(
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get global WhatsApp statistics (Admin only)
    """
    try:
        stats = await WhatsAppService.get_global_stats(
            db,
            date_from=date_from,
            date_to=date_to
        )
        
        return stats
        
    except Exception as e:
        logger.error(f"Get admin WhatsApp stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve WhatsApp statistics"
        )
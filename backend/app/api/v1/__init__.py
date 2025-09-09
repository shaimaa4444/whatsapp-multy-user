#!/usr/bin/env python3
"""
API v1 package initialization
"""

from fastapi import APIRouter
from .endpoints import (
    auth,
    users,
    subscriptions,
    conversations,
    messages,
    files,
    ai,
    whatsapp,
    admin,
    analytics
)

# Create main API router
api_router = APIRouter()

# Include all endpoint routers
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["Authentication"]
)

api_router.include_router(
    users.router,
    prefix="/users",
    tags=["Users"]
)

api_router.include_router(
    subscriptions.router,
    prefix="/subscriptions",
    tags=["Subscriptions"]
)

api_router.include_router(
    conversations.router,
    prefix="/conversations",
    tags=["Conversations"]
)

api_router.include_router(
    messages.router,
    prefix="/messages",
    tags=["Messages"]
)

api_router.include_router(
    files.router,
    prefix="/files",
    tags=["Files"]
)

api_router.include_router(
    ai.router,
    prefix="/ai",
    tags=["AI Services"]
)

api_router.include_router(
    whatsapp.router,
    prefix="/whatsapp",
    tags=["WhatsApp"]
)

api_router.include_router(
    admin.router,
    prefix="/admin",
    tags=["Admin"]
)

api_router.include_router(
    analytics.router,
    prefix="/analytics",
    tags=["Analytics & Reports"]
)

__all__ = ["api_router"]
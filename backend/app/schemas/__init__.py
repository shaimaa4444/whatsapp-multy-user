#!/usr/bin/env python3
"""
Schemas package
Pydantic models for request/response validation
"""

# Import all schemas for easy access
# Import auth schemas
from .auth import (
    UserCreate,
    UserResponse,
    Token,
    RefreshToken,
    PasswordReset,
    PasswordResetConfirm,
    EmailVerification
)

from .user import (
    UserUpdate,
    UserList,
    UserProfileUpdate as ProfileUpdate,
    NotificationSettings,
    UserStatsResponse as UserStats
)

from .ai import (
    AIQueryRequest,
    AIQueryResponse,
    RAGQueryRequest,
    RAGQueryResponse,
    EmbeddingRequest,
    EmbeddingResponse,
    AIModelResponse,
    AISettingsResponse,
    AISettingsUpdate,
    ConversationSummaryRequest,
    ConversationSummaryResponse,
    AIAnalyticsResponse,
    AIErrorResponse,
    KnowledgeBaseSearchRequest,
    KnowledgeBaseSearchResponse,
    AIConnectionTestResponse,
    BatchAIRequest,
    BatchAIResponse,
    ModelPerformanceStats,
    GlobalAIUsageStats,
    SummaryType,
    AIModel,
    EmbeddingModel
)

from .billing import (
    PaymentMethodResponse,
    PaymentMethodCreate,
    PaymentMethodUpdate,
    InvoiceResponse,
    UsageResponse,
    UsageCreate,
    BillingResponse,
    SubscriptionResponse,
    SubscriptionCreate,
    SubscriptionUpdate,
    SubscriptionPlanResponse,
    BillingDashboardResponse
)

# Conversation schemas
# Message schemas
from .message import (
    MessageResponse,
    MessageCreate,
    MessageUpdate,
    MessageListResponse,
    MessageSearchRequest,
    MessageSearchResponse,
    MessageStatsResponse,
    MessageExportRequest,
    MessageExportResponse
)

from .conversation import (
    ConversationBase,
    ConversationCreate,
    ConversationUpdate,
    ConversationResponse,
    ConversationListResponse,
    ConversationStatsResponse,
    ConversationAction,
    ConversationCloseRequest,
    ConversationEscalateRequest,
    ConversationAssignRequest,
    ConversationTagRequest,
    ConversationSearchRequest,
    ConversationSearchResponse,
    ConversationBulkAction,
    ConversationBulkResponse,
    ConversationExportRequest,
    ConversationExportResponse,
    ConversationAnalytics,
    ConversationAISettings,
    ConversationAIResponse,
    ConversationTemplate,
    ConversationTemplateResponse,
    ConversationStatus,
    ConversationPriority,
    ConversationCategory
)

__all__ = [
    # Auth Schemas
    "UserCreate",
    "UserResponse",
    "Token",
    "RefreshToken",
    "PasswordReset",
    "PasswordResetConfirm",
    "EmailVerification",
    
    # User Schemas
    "UserUpdate",
    "UserList",
    "ProfileUpdate",
    "NotificationSettings",
    "UserStats",
    
    # AI Schemas
    "AIQueryRequest",
    "AIQueryResponse",
    "RAGQueryRequest",
    "RAGQueryResponse",
    "EmbeddingRequest",
    "EmbeddingResponse",
    "AIModelResponse",
    "AISettingsResponse",
    "AISettingsUpdate",
    "ConversationSummaryRequest",
    "ConversationSummaryResponse",
    "AIAnalyticsResponse",
    "AIErrorResponse",
    "KnowledgeBaseSearchRequest",
    "KnowledgeBaseSearchResponse",
    "AIConnectionTestResponse",
    "BatchAIRequest",
    "BatchAIResponse",
    "ModelPerformanceStats",
    "GlobalAIUsageStats",
    # Enums
    "SummaryType",
    "AIModel",
    "EmbeddingModel",
    
    # Message schemas
    "MessageResponse",
    "MessageCreate",
    "MessageUpdate",
    "MessageListResponse",
    "MessageSearchRequest",
    "MessageSearchResponse",
    "MessageStatsResponse",
    "MessageExportRequest",
    "MessageExportResponse",
    
    # Conversation schemas
    "ConversationBase",
    "ConversationCreate",
    "ConversationUpdate",
    "ConversationResponse",
    "ConversationListResponse",
    "ConversationStatsResponse",
    "ConversationAction",
    "ConversationCloseRequest",
    "ConversationEscalateRequest",
    "ConversationAssignRequest",
    "ConversationTagRequest",
    "ConversationSearchRequest",
    "ConversationSearchResponse",
    "ConversationBulkAction",
    "ConversationBulkResponse",
    "ConversationExportRequest",
    "ConversationExportResponse",
    "ConversationAnalytics",
    "ConversationAISettings",
    "ConversationAIResponse",
    "ConversationTemplate",
    "ConversationTemplateResponse",
    "ConversationStatus",
    "ConversationPriority",
    "ConversationCategory",
]
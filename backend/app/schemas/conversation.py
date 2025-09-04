from pydantic import BaseModel, validator, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class ConversationStatus(str, Enum):
    """Conversation status enumeration"""
    ACTIVE = "active"
    CLOSED = "closed"
    ARCHIVED = "archived"
    ESCALATED = "escalated"
    PENDING = "pending"
    PAUSED = "paused"

class ConversationPriority(str, Enum):
    """Conversation priority enumeration"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"

class ConversationCategory(str, Enum):
    """Conversation category enumeration"""
    SUPPORT = "support"
    SALES = "sales"
    BILLING = "billing"
    TECHNICAL = "technical"
    GENERAL = "general"
    COMPLAINT = "complaint"
    FEEDBACK = "feedback"

# Base Schemas
class ConversationBase(BaseModel):
    """Base schema for conversations"""
    title: Optional[str] = Field(None, max_length=200)
    whatsapp_chat_id: str = Field(..., min_length=1, max_length=100)
    customer_phone: str = Field(..., min_length=8, max_length=20)
    customer_name: Optional[str] = Field(None, max_length=100)
    customer_email: Optional[str] = Field(None, max_length=255)
    
    # Conversation settings
    status: ConversationStatus = ConversationStatus.ACTIVE
    priority: ConversationPriority = ConversationPriority.NORMAL
    category: Optional[ConversationCategory] = None
    
    # AI settings
    ai_enabled: bool = True
    ai_model: Optional[str] = Field(None, max_length=50)
    ai_context: Optional[str] = Field(None, max_length=2000)
    
    # Business context
    tags: Optional[List[str]] = Field(default_factory=list)
    department: Optional[str] = Field(None, max_length=100)
    assigned_agent: Optional[str] = Field(None, max_length=100)
    
    # Customer information
    customer_language: Optional[str] = Field(None, max_length=10)
    customer_timezone: Optional[str] = Field(None, max_length=50)
    customer_metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    
    # Internal notes
    internal_notes: Optional[str] = Field(None, max_length=2000)
    
    @validator('customer_phone')
    def validate_phone(cls, v):
        # Remove all non-digit characters
        digits_only = ''.join(filter(str.isdigit, v))
        if len(digits_only) < 8 or len(digits_only) > 15:
            raise ValueError('Phone number must be between 8 and 15 digits')
        return v
    
    @validator('tags')
    def validate_tags(cls, v):
        if v is not None:
            # Limit number of tags
            if len(v) > 10:
                raise ValueError('Maximum 10 tags allowed')
            # Validate tag format
            for tag in v:
                if not isinstance(tag, str) or len(tag) > 50:
                    raise ValueError('Each tag must be a string with max 50 characters')
        return v
    
    class Config:
        use_enum_values = True

class ConversationCreate(ConversationBase):
    """Schema for creating conversations"""
    pass

class ConversationUpdate(BaseModel):
    """Schema for updating conversations"""
    title: Optional[str] = Field(None, max_length=200)
    customer_name: Optional[str] = Field(None, max_length=100)
    customer_email: Optional[str] = Field(None, max_length=255)
    
    # Conversation settings
    status: Optional[ConversationStatus] = None
    priority: Optional[ConversationPriority] = None
    category: Optional[ConversationCategory] = None
    
    # AI settings
    ai_enabled: Optional[bool] = None
    ai_model: Optional[str] = Field(None, max_length=50)
    ai_context: Optional[str] = Field(None, max_length=2000)
    
    # Business context
    tags: Optional[List[str]] = None
    department: Optional[str] = Field(None, max_length=100)
    assigned_agent: Optional[str] = Field(None, max_length=100)
    
    # Customer information
    customer_language: Optional[str] = Field(None, max_length=10)
    customer_timezone: Optional[str] = Field(None, max_length=50)
    customer_metadata: Optional[Dict[str, Any]] = None
    
    # Internal notes
    internal_notes: Optional[str] = Field(None, max_length=2000)
    
    @validator('tags')
    def validate_tags(cls, v):
        if v is not None:
            if len(v) > 10:
                raise ValueError('Maximum 10 tags allowed')
            for tag in v:
                if not isinstance(tag, str) or len(tag) > 50:
                    raise ValueError('Each tag must be a string with max 50 characters')
        return v
    
    class Config:
        use_enum_values = True

class ConversationResponse(ConversationBase):
    """Schema for conversation response"""
    id: int
    user_id: int
    
    # Timestamps
    created_at: datetime
    updated_at: Optional[datetime]
    last_message_at: Optional[datetime]
    closed_at: Optional[datetime]
    
    # Metrics
    message_count: int = 0
    unread_count: int = 0
    avg_response_time_seconds: Optional[float] = None
    satisfaction_rating: Optional[int] = Field(None, ge=1, le=5)
    satisfaction_comment: Optional[str] = None
    
    # SLA tracking
    sla_deadline: Optional[datetime] = None
    sla_breached: bool = False
    first_response_time_seconds: Optional[float] = None
    resolution_time_seconds: Optional[float] = None
    
    # Latest message preview
    last_message_preview: Optional[str] = None
    last_message_type: Optional[str] = None
    last_message_sender: Optional[str] = None
    
    class Config:
        from_attributes = True
        use_enum_values = True

class ConversationListResponse(BaseModel):
    """Schema for conversation list response"""
    id: int
    title: Optional[str]
    whatsapp_chat_id: str
    customer_phone: str
    customer_name: Optional[str]
    status: ConversationStatus
    priority: ConversationPriority
    category: Optional[ConversationCategory]
    
    # Timestamps
    created_at: datetime
    last_message_at: Optional[datetime]
    
    # Metrics
    message_count: int = 0
    unread_count: int = 0
    
    # Latest message preview
    last_message_preview: Optional[str] = None
    last_message_type: Optional[str] = None
    last_message_sender: Optional[str] = None
    
    # Tags
    tags: List[str] = []
    
    # Assignment
    assigned_agent: Optional[str] = None
    
    class Config:
        from_attributes = True
        use_enum_values = True

class ConversationStatsResponse(BaseModel):
    """Schema for conversation statistics"""
    total_conversations: int = 0
    active_conversations: int = 0
    closed_conversations: int = 0
    archived_conversations: int = 0
    escalated_conversations: int = 0
    
    # Priority breakdown
    urgent_conversations: int = 0
    high_priority_conversations: int = 0
    normal_priority_conversations: int = 0
    low_priority_conversations: int = 0
    
    # Category breakdown
    support_conversations: int = 0
    sales_conversations: int = 0
    billing_conversations: int = 0
    technical_conversations: int = 0
    
    # Performance metrics
    avg_response_time_minutes: Optional[float] = None
    avg_resolution_time_hours: Optional[float] = None
    satisfaction_score: Optional[float] = None
    sla_compliance_rate: Optional[float] = None
    
    # Time period
    period_start: datetime
    period_end: datetime
    
    class Config:
        from_attributes = True

# Conversation Actions
class ConversationAction(BaseModel):
    """Schema for conversation actions"""
    action: str = Field(..., pattern=r'^(close|reopen|escalate|archive|assign|tag|priority|category)$')
    reason: Optional[str] = Field(None, max_length=500)
    metadata: Optional[Dict[str, Any]] = None

class ConversationCloseRequest(BaseModel):
    """Schema for closing conversations"""
    reason: Optional[str] = Field(None, max_length=500)
    satisfaction_rating: Optional[int] = Field(None, ge=1, le=5)
    satisfaction_comment: Optional[str] = Field(None, max_length=1000)
    send_closing_message: bool = True
    closing_message: Optional[str] = Field(None, max_length=1000)

class ConversationEscalateRequest(BaseModel):
    """Schema for escalating conversations"""
    reason: str = Field(..., min_length=1, max_length=500)
    escalate_to: Optional[str] = Field(None, max_length=100)
    priority: Optional[ConversationPriority] = ConversationPriority.HIGH
    urgent: bool = False
    notes: Optional[str] = Field(None, max_length=1000)

class ConversationAssignRequest(BaseModel):
    """Schema for assigning conversations"""
    assigned_agent: str = Field(..., min_length=1, max_length=100)
    reason: Optional[str] = Field(None, max_length=500)
    notify_agent: bool = True
    transfer_context: Optional[str] = Field(None, max_length=1000)

class ConversationTagRequest(BaseModel):
    """Schema for tagging conversations"""
    tags: List[str] = Field(..., min_items=1, max_items=10)
    action: str = Field('add', pattern=r'^(add|remove|replace)$')
    
    @validator('tags')
    def validate_tags(cls, v):
        for tag in v:
            if not isinstance(tag, str) or len(tag) > 50:
                raise ValueError('Each tag must be a string with max 50 characters')
        return v

# Search and Filter
class ConversationSearchRequest(BaseModel):
    """Schema for conversation search"""
    query: Optional[str] = Field(None, min_length=1, max_length=200)
    status: Optional[List[ConversationStatus]] = None
    priority: Optional[List[ConversationPriority]] = None
    category: Optional[List[ConversationCategory]] = None
    tags: Optional[List[str]] = None
    assigned_agent: Optional[str] = None
    customer_phone: Optional[str] = None
    
    # Date filters
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None
    updated_after: Optional[datetime] = None
    updated_before: Optional[datetime] = None
    
    # Sorting
    sort_by: Optional[str] = Field('last_message_at', pattern=r'^(created_at|updated_at|last_message_at|priority|status)$')
    sort_order: Optional[str] = Field('desc', pattern=r'^(asc|desc)$')
    
    # Pagination
    page: Optional[int] = Field(1, ge=1)
    per_page: Optional[int] = Field(20, ge=1, le=100)
    
    class Config:
        use_enum_values = True

class ConversationSearchResponse(BaseModel):
    """Schema for conversation search response"""
    conversations: List[ConversationListResponse]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool

# Bulk Operations
class ConversationBulkAction(BaseModel):
    """Schema for bulk conversation actions"""
    conversation_ids: List[int] = Field(..., min_items=1, max_items=100)
    action: str = Field(..., pattern=r'^(close|archive|escalate|assign|tag|delete)$')
    reason: Optional[str] = Field(None, max_length=500)
    metadata: Optional[Dict[str, Any]] = None

class ConversationBulkResponse(BaseModel):
    """Schema for bulk conversation response"""
    success_count: int
    failed_count: int
    errors: List[Dict[str, Any]] = []
    updated_conversations: List[int] = []

# Export
class ConversationExportRequest(BaseModel):
    """Schema for conversation export"""
    format: str = Field('csv', pattern=r'^(csv|xlsx|json)$')
    filters: Optional[ConversationSearchRequest] = None
    include_messages: bool = False
    include_customer_data: bool = True
    include_metrics: bool = True
    date_range_start: Optional[datetime] = None
    date_range_end: Optional[datetime] = None

class ConversationExportResponse(BaseModel):
    """Schema for conversation export response"""
    export_id: str
    status: str = 'processing'
    download_url: Optional[str] = None
    expires_at: Optional[datetime] = None
    total_records: Optional[int] = None
    created_at: datetime

# Analytics
class ConversationAnalytics(BaseModel):
    """Schema for conversation analytics"""
    period_start: datetime
    period_end: datetime
    
    # Volume metrics
    total_conversations: int
    new_conversations: int
    closed_conversations: int
    
    # Performance metrics
    avg_first_response_time_minutes: Optional[float] = None
    avg_resolution_time_hours: Optional[float] = None
    customer_satisfaction_score: Optional[float] = None
    
    # Efficiency metrics
    conversations_per_agent: Optional[Dict[str, int]] = None
    resolution_rate: Optional[float] = None
    escalation_rate: Optional[float] = None
    
    # Trends
    daily_conversation_counts: Optional[List[Dict[str, Any]]] = None
    hourly_distribution: Optional[List[Dict[str, Any]]] = None
    
    # Category breakdown
    conversations_by_category: Optional[Dict[str, int]] = None
    conversations_by_priority: Optional[Dict[str, int]] = None
    
    class Config:
        from_attributes = True

# AI Integration
class ConversationAISettings(BaseModel):
    """Schema for conversation AI settings"""
    ai_enabled: bool = True
    ai_model: Optional[str] = Field(None, max_length=50)
    ai_context: Optional[str] = Field(None, max_length=2000)
    auto_reply: bool = False
    auto_reply_delay_seconds: int = Field(5, ge=0, le=300)
    sentiment_analysis: bool = True
    intent_detection: bool = True
    language_detection: bool = True
    
    # Response settings
    response_tone: str = Field('friendly', pattern=r'^(formal|casual|friendly|professional)$')
    max_response_length: int = Field(500, ge=50, le=2000)
    include_suggestions: bool = True
    
    # Escalation rules
    auto_escalate_negative_sentiment: bool = False
    auto_escalate_keywords: Optional[List[str]] = None
    escalation_threshold_score: Optional[float] = Field(None, ge=0, le=1)

class ConversationAIResponse(BaseModel):
    """Schema for conversation AI response"""
    suggested_reply: Optional[str] = None
    confidence_score: Optional[float] = Field(None, ge=0, le=1)
    detected_intent: Optional[str] = None
    detected_entities: Optional[List[Dict[str, Any]]] = None
    sentiment_score: Optional[float] = Field(None, ge=-1, le=1)
    sentiment_label: Optional[str] = None
    suggested_actions: Optional[List[str]] = None
    escalation_recommended: bool = False
    escalation_reason: Optional[str] = None

# Templates
class ConversationTemplate(BaseModel):
    """Schema for conversation templates"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    category: ConversationCategory
    
    # Default settings
    default_priority: ConversationPriority = ConversationPriority.NORMAL
    default_tags: Optional[List[str]] = None
    default_ai_context: Optional[str] = Field(None, max_length=2000)
    
    # Auto-assignment rules
    auto_assign_to: Optional[str] = Field(None, max_length=100)
    auto_assign_conditions: Optional[Dict[str, Any]] = None
    
    # Welcome message
    welcome_message: Optional[str] = Field(None, max_length=1000)
    send_welcome_message: bool = False
    
    class Config:
        use_enum_values = True

class ConversationTemplateResponse(ConversationTemplate):
    """Schema for conversation template response"""
    id: int
    user_id: int
    is_active: bool = True
    usage_count: int = 0
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True
        use_enum_values = True
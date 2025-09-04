from pydantic import BaseModel, validator, Field
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from enum import Enum

class MessageType(str, Enum):
    """Message type enumeration"""
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"
    LOCATION = "location"
    CONTACT = "contact"
    STICKER = "sticker"
    INTERACTIVE = "interactive"
    TEMPLATE = "template"
    SYSTEM = "system"
    REACTION = "reaction"
    POLL = "poll"
    BUTTON = "button"
    LIST = "list"

class MessageDirection(str, Enum):
    """Message direction enumeration"""
    INBOUND = "inbound"
    OUTBOUND = "outbound"

class MessageStatus(str, Enum):
    """Message status enumeration"""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"
    DELETED = "deleted"

class MessageSender(str, Enum):
    """Message sender enumeration"""
    CUSTOMER = "customer"
    AGENT = "agent"
    SYSTEM = "system"
    AI = "ai"

# Media Schemas
class MediaInfo(BaseModel):
    """Schema for media information"""
    url: Optional[str] = None
    mime_type: Optional[str] = None
    file_size: Optional[int] = None
    filename: Optional[str] = None
    caption: Optional[str] = Field(None, max_length=1000)
    
    # Image/Video specific
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[int] = None  # in seconds
    
    # Document specific
    page_count: Optional[int] = None
    
    # Audio specific
    voice_note: Optional[bool] = False
    
    @validator('file_size')
    def validate_file_size(cls, v):
        if v is not None and v > 100 * 1024 * 1024:  # 100MB limit
            raise ValueError('File size cannot exceed 100MB')
        return v

class LocationInfo(BaseModel):
    """Schema for location information"""
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    name: Optional[str] = Field(None, max_length=200)
    address: Optional[str] = Field(None, max_length=500)
    url: Optional[str] = None

class ContactInfo(BaseModel):
    """Schema for contact information"""
    name: str = Field(..., min_length=1, max_length=100)
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=255)
    organization: Optional[str] = Field(None, max_length=100)
    url: Optional[str] = None
    
    @validator('phone')
    def validate_phone(cls, v):
        if v is not None:
            digits_only = ''.join(filter(str.isdigit, v))
            if len(digits_only) < 8 or len(digits_only) > 15:
                raise ValueError('Phone number must be between 8 and 15 digits')
        return v

class InteractiveButton(BaseModel):
    """Schema for interactive button"""
    id: str = Field(..., min_length=1, max_length=256)
    title: str = Field(..., min_length=1, max_length=20)
    type: str = Field('reply', pattern=r'^(reply|url|phone)$')
    url: Optional[str] = None
    phone_number: Optional[str] = None

class InteractiveListItem(BaseModel):
    """Schema for interactive list item"""
    id: str = Field(..., min_length=1, max_length=256)
    title: str = Field(..., min_length=1, max_length=24)
    description: Optional[str] = Field(None, max_length=72)

class InteractiveListSection(BaseModel):
    """Schema for interactive list section"""
    title: Optional[str] = Field(None, max_length=24)
    rows: List[InteractiveListItem] = Field(..., min_items=1, max_items=10)

class InteractiveInfo(BaseModel):
    """Schema for interactive message information"""
    type: str = Field(..., pattern=r'^(button|list|flow)$')
    header: Optional[str] = Field(None, max_length=60)
    body: str = Field(..., min_length=1, max_length=1024)
    footer: Optional[str] = Field(None, max_length=60)
    
    # Button message
    buttons: Optional[List[InteractiveButton]] = Field(None, max_items=3)
    
    # List message
    button_text: Optional[str] = Field(None, max_length=20)
    sections: Optional[List[InteractiveListSection]] = Field(None, max_items=10)
    
    @validator('buttons')
    def validate_buttons(cls, v, values):
        if values.get('type') == 'button' and (not v or len(v) == 0):
            raise ValueError('Button messages must have at least one button')
        return v
    
    @validator('sections')
    def validate_sections(cls, v, values):
        if values.get('type') == 'list' and (not v or len(v) == 0):
            raise ValueError('List messages must have at least one section')
        return v

class TemplateParameter(BaseModel):
    """Schema for template parameter"""
    type: str = Field(..., pattern=r'^(text|currency|date_time|image|document|video)$')
    text: Optional[str] = None
    currency: Optional[Dict[str, Any]] = None
    date_time: Optional[Dict[str, Any]] = None
    image: Optional[MediaInfo] = None
    document: Optional[MediaInfo] = None
    video: Optional[MediaInfo] = None

class TemplateComponent(BaseModel):
    """Schema for template component"""
    type: str = Field(..., pattern=r'^(header|body|footer|button)$')
    parameters: Optional[List[TemplateParameter]] = None
    sub_type: Optional[str] = None  # For buttons: quick_reply, url, phone_number
    index: Optional[int] = None  # For buttons

class TemplateInfo(BaseModel):
    """Schema for template message information"""
    name: str = Field(..., min_length=1, max_length=512)
    language: str = Field(..., min_length=2, max_length=10)
    components: Optional[List[TemplateComponent]] = None

# AI Analysis Schemas
class AIAnalysis(BaseModel):
    """Schema for AI analysis results"""
    # Model information
    model_used: Optional[str] = None
    confidence_score: Optional[float] = Field(None, ge=0, le=1)
    processing_time_ms: Optional[int] = None
    
    # Intent detection
    detected_intent: Optional[str] = None
    intent_confidence: Optional[float] = Field(None, ge=0, le=1)
    
    # Entity extraction
    entities: Optional[List[Dict[str, Any]]] = None
    
    # Sentiment analysis
    sentiment_score: Optional[float] = Field(None, ge=-1, le=1)
    sentiment_label: Optional[str] = Field(None, pattern=r'^(positive|negative|neutral)$')
    
    # Language detection
    detected_language: Optional[str] = None
    language_confidence: Optional[float] = Field(None, ge=0, le=1)
    
    # Content analysis
    topics: Optional[List[str]] = None
    keywords: Optional[List[str]] = None
    summary: Optional[str] = Field(None, max_length=500)
    
    # Response suggestions
    suggested_responses: Optional[List[str]] = None
    escalation_recommended: Optional[bool] = False
    escalation_reason: Optional[str] = None
    
    # Custom analysis
    custom_analysis: Optional[Dict[str, Any]] = None

# Base Message Schemas
class MessageBase(BaseModel):
    """Base schema for messages"""
    conversation_id: int
    type: MessageType
    direction: MessageDirection
    sender: MessageSender
    
    # Content
    text_content: Optional[str] = Field(None, max_length=4096)
    media_info: Optional[MediaInfo] = None
    location_info: Optional[LocationInfo] = None
    contact_info: Optional[ContactInfo] = None
    interactive_info: Optional[InteractiveInfo] = None
    template_info: Optional[TemplateInfo] = None
    
    # WhatsApp specific
    whatsapp_message_id: Optional[str] = Field(None, max_length=100)
    reply_to_message_id: Optional[int] = None
    
    # Metadata
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    
    @validator('text_content')
    def validate_text_content(cls, v, values):
        message_type = values.get('type')
        if message_type == MessageType.TEXT and (not v or v.strip() == ''):
            raise ValueError('Text messages must have text content')
        return v
    
    @validator('media_info')
    def validate_media_info(cls, v, values):
        message_type = values.get('type')
        media_types = [MessageType.IMAGE, MessageType.VIDEO, MessageType.AUDIO, MessageType.DOCUMENT, MessageType.STICKER]
        if message_type in media_types and not v:
            raise ValueError(f'{message_type.value} messages must have media info')
        return v
    
    class Config:
        use_enum_values = True

class MessageCreate(MessageBase):
    """Schema for creating messages"""
    # Optional fields for creation
    status: MessageStatus = MessageStatus.PENDING
    scheduled_at: Optional[datetime] = None
    
    # AI processing
    process_with_ai: bool = True
    ai_context: Optional[str] = Field(None, max_length=1000)

class MessageUpdate(BaseModel):
    """Schema for updating messages"""
    status: Optional[MessageStatus] = None
    text_content: Optional[str] = Field(None, max_length=4096)
    metadata: Optional[Dict[str, Any]] = None
    
    # AI analysis
    ai_analysis: Optional[AIAnalysis] = None
    
    # Error information
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    
    class Config:
        use_enum_values = True

class MessageResponse(MessageBase):
    """Schema for message response"""
    id: int
    user_id: int
    
    # Status and timing
    status: MessageStatus
    created_at: datetime
    updated_at: Optional[datetime]
    sent_at: Optional[datetime]
    delivered_at: Optional[datetime]
    read_at: Optional[datetime]
    scheduled_at: Optional[datetime]
    
    # AI analysis
    ai_analysis: Optional[AIAnalysis] = None
    
    # Business context
    tags: Optional[List[str]] = None
    category: Optional[str] = None
    priority: Optional[str] = None
    
    # Error information
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    retry_count: Optional[int] = 0
    
    # Reply information
    reply_to: Optional['MessageResponse'] = None
    replies: Optional[List['MessageResponse']] = None
    
    class Config:
        from_attributes = True
        use_enum_values = True

# Update forward reference
MessageResponse.model_rebuild()

class MessageListResponse(BaseModel):
    """Schema for message list response"""
    id: int
    conversation_id: int
    type: MessageType
    direction: MessageDirection
    sender: MessageSender
    status: MessageStatus
    
    # Content preview
    text_content: Optional[str] = None
    media_type: Optional[str] = None
    has_media: bool = False
    
    # Timestamps
    created_at: datetime
    sent_at: Optional[datetime]
    
    # AI analysis summary
    sentiment_label: Optional[str] = None
    detected_intent: Optional[str] = None
    
    # Reply information
    reply_to_message_id: Optional[int] = None
    reply_count: int = 0
    
    class Config:
        from_attributes = True
        use_enum_values = True

# Message Search and Filter
class MessageSearchRequest(BaseModel):
    """Schema for message search"""
    query: Optional[str] = Field(None, min_length=1, max_length=200)
    conversation_id: Optional[int] = None
    type: Optional[List[MessageType]] = None
    direction: Optional[List[MessageDirection]] = None
    sender: Optional[List[MessageSender]] = None
    status: Optional[List[MessageStatus]] = None
    
    # Content filters
    has_media: Optional[bool] = None
    media_type: Optional[str] = None
    sentiment: Optional[str] = Field(None, pattern=r'^(positive|negative|neutral)$')
    intent: Optional[str] = None
    
    # Date filters
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None
    sent_after: Optional[datetime] = None
    sent_before: Optional[datetime] = None
    
    # AI filters
    min_confidence: Optional[float] = Field(None, ge=0, le=1)
    has_ai_analysis: Optional[bool] = None
    
    # Sorting
    sort_by: Optional[str] = Field('created_at', pattern=r'^(created_at|sent_at|updated_at)$')
    sort_order: Optional[str] = Field('desc', pattern=r'^(asc|desc)$')
    
    # Pagination
    page: Optional[int] = Field(1, ge=1)
    per_page: Optional[int] = Field(50, ge=1, le=100)
    
    class Config:
        use_enum_values = True

class MessageSearchResponse(BaseModel):
    """Schema for message search response"""
    messages: List[MessageListResponse]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool

# Message Templates
class MessageTemplate(BaseModel):
    """Schema for message templates"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    category: Optional[str] = Field(None, max_length=50)
    
    # Template content
    type: MessageType
    text_content: Optional[str] = Field(None, max_length=4096)
    media_info: Optional[MediaInfo] = None
    interactive_info: Optional[InteractiveInfo] = None
    
    # Variables
    variables: Optional[List[str]] = None
    
    # Usage settings
    is_active: bool = True
    language: Optional[str] = Field(None, max_length=10)
    
    class Config:
        use_enum_values = True

class MessageTemplateResponse(MessageTemplate):
    """Schema for message template response"""
    id: int
    user_id: int
    usage_count: int = 0
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True
        use_enum_values = True

# Bulk Operations
class MessageBulkAction(BaseModel):
    """Schema for bulk message actions"""
    message_ids: List[int] = Field(..., min_items=1, max_items=100)
    action: str = Field(..., pattern=r'^(delete|mark_read|mark_unread|tag|analyze)$')
    metadata: Optional[Dict[str, Any]] = None

class MessageBulkResponse(BaseModel):
    """Schema for bulk message response"""
    success_count: int
    failed_count: int
    errors: List[Dict[str, Any]] = []
    updated_messages: List[int] = []

# Message Statistics
class MessageStatsResponse(BaseModel):
    """Schema for message statistics"""
    total_messages: int = 0
    inbound_messages: int = 0
    outbound_messages: int = 0
    
    # By type
    text_messages: int = 0
    media_messages: int = 0
    interactive_messages: int = 0
    
    # By status
    sent_messages: int = 0
    delivered_messages: int = 0
    read_messages: int = 0
    failed_messages: int = 0
    
    # By sender
    customer_messages: int = 0
    agent_messages: int = 0
    ai_messages: int = 0
    system_messages: int = 0
    
    # AI analysis
    analyzed_messages: int = 0
    positive_sentiment: int = 0
    negative_sentiment: int = 0
    neutral_sentiment: int = 0
    
    # Time period
    period_start: datetime
    period_end: datetime
    
    class Config:
        from_attributes = True

# Export
class MessageExportRequest(BaseModel):
    """Schema for message export"""
    format: str = Field('csv', pattern=r'^(csv|xlsx|json)$')
    filters: Optional[MessageSearchRequest] = None
    include_media: bool = False
    include_ai_analysis: bool = True
    include_metadata: bool = False
    
class MessageExportResponse(BaseModel):
    """Schema for message export response"""
    export_id: str
    status: str = 'processing'
    download_url: Optional[str] = None
    expires_at: Optional[datetime] = None
    total_records: Optional[int] = None
    created_at: datetime

# WhatsApp API Integration
class WhatsAppMessageRequest(BaseModel):
    """Schema for WhatsApp API message request"""
    to: str = Field(..., min_length=8, max_length=20)
    type: MessageType
    
    # Content based on type
    text: Optional[Dict[str, str]] = None
    image: Optional[Dict[str, Any]] = None
    video: Optional[Dict[str, Any]] = None
    audio: Optional[Dict[str, Any]] = None
    document: Optional[Dict[str, Any]] = None
    location: Optional[Dict[str, Any]] = None
    contacts: Optional[List[Dict[str, Any]]] = None
    interactive: Optional[Dict[str, Any]] = None
    template: Optional[Dict[str, Any]] = None
    
    # Optional context
    context: Optional[Dict[str, str]] = None
    
    class Config:
        use_enum_values = True

class WhatsAppMessageResponse(BaseModel):
    """Schema for WhatsApp API message response"""
    messaging_product: str = "whatsapp"
    contacts: List[Dict[str, str]]
    messages: List[Dict[str, str]]

# Webhook Schemas
class WhatsAppWebhookMessage(BaseModel):
    """Schema for WhatsApp webhook message"""
    id: str
    from_: str = Field(..., alias='from')
    timestamp: str
    type: str
    context: Optional[Dict[str, Any]] = None
    
    # Content based on type
    text: Optional[Dict[str, str]] = None
    image: Optional[Dict[str, Any]] = None
    video: Optional[Dict[str, Any]] = None
    audio: Optional[Dict[str, Any]] = None
    document: Optional[Dict[str, Any]] = None
    location: Optional[Dict[str, Any]] = None
    contacts: Optional[List[Dict[str, Any]]] = None
    interactive: Optional[Dict[str, Any]] = None
    button: Optional[Dict[str, Any]] = None
    
    class Config:
        allow_population_by_field_name = True

class WhatsAppWebhookStatus(BaseModel):
    """Schema for WhatsApp webhook status"""
    id: str
    status: str
    timestamp: str
    recipient_id: str
    conversation: Optional[Dict[str, Any]] = None
    pricing: Optional[Dict[str, Any]] = None
    errors: Optional[List[Dict[str, Any]]] = None

class WhatsAppWebhookEntry(BaseModel):
    """Schema for WhatsApp webhook entry"""
    id: str
    changes: List[Dict[str, Any]]

class WhatsAppWebhookPayload(BaseModel):
    """Schema for WhatsApp webhook payload"""
    object: str
    entry: List[WhatsAppWebhookEntry]
from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field
from enum import Enum


class ConnectionStatusEnum(str, Enum):
    """Connection status enumeration for schemas"""
    PENDING = "pending"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    EXPIRED = "expired"


# Response Schemas
class WhatsAppConnectionResponse(BaseModel):
    """Schema for WhatsApp connection status response"""
    user_id: int
    status: ConnectionStatusEnum
    phone_number: Optional[str] = None
    whatsapp_business_account_id: Optional[str] = None
    connected_at: Optional[datetime] = None
    last_seen: Optional[datetime] = None
    qr_code: Optional[str] = None
    auto_reply_enabled: bool = True
    business_verified: bool = False
    last_error: Optional[str] = None
    error_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True
        use_enum_values = True


class WhatsAppContactResponse(BaseModel):
    """Schema for WhatsApp contact response"""
    phone_number: str
    name: Optional[str] = None
    profile_picture: Optional[str] = None
    last_seen: Optional[datetime] = None
    is_business: bool = False
    status: Optional[str] = None
    about: Optional[str] = None
    
    class Config:
        from_attributes = True


class WhatsAppStatusResponse(BaseModel):
    """Schema for WhatsApp status response"""
    status: str
    message: str
    timestamp: datetime
    
    class Config:
        from_attributes = True


# Request Schemas
class WhatsAppConnectionRequest(BaseModel):
    """Schema for WhatsApp connection request"""
    phone_number: Optional[str] = Field(None, min_length=8, max_length=20)
    auto_reply_enabled: bool = True
    webhook_url: Optional[str] = Field(None, max_length=500)


class WhatsAppSettingsUpdate(BaseModel):
    """Schema for updating WhatsApp settings"""
    auto_reply_enabled: Optional[bool] = None
    webhook_url: Optional[str] = Field(None, max_length=500)
    

# Message Schemas
class WhatsAppMessageRequest(BaseModel):
    """Schema for sending WhatsApp message"""
    to: str = Field(..., min_length=8, max_length=20)
    type: str = Field(..., description="Message type: text, image, video, audio, document, location, contact")
    text: Optional[Dict[str, str]] = None
    image: Optional[Dict[str, Any]] = None
    video: Optional[Dict[str, Any]] = None
    audio: Optional[Dict[str, Any]] = None
    document: Optional[Dict[str, Any]] = None
    location: Optional[Dict[str, Any]] = None
    contacts: Optional[List[Dict[str, Any]]] = None
    interactive: Optional[Dict[str, Any]] = None
    template: Optional[Dict[str, Any]] = None


class WhatsAppMessageResponse(BaseModel):
    """Schema for WhatsApp message response"""
    messaging_product: str = "whatsapp"
    contacts: List[Dict[str, str]]
    messages: List[Dict[str, str]]
    
    class Config:
        from_attributes = True


class WhatsAppBroadcastRequest(BaseModel):
    """Schema for WhatsApp broadcast message request"""
    recipients: List[str] = Field(..., min_items=1, max_items=1000)
    message: WhatsAppMessageRequest
    schedule_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class WhatsAppBroadcastResponse(BaseModel):
    """Schema for WhatsApp broadcast response"""
    broadcast_id: str
    status: str
    recipients_count: int
    sent_count: int = 0
    failed_count: int = 0
    scheduled_at: Optional[datetime] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# Webhook Schemas
class WhatsAppWebhookEntry(BaseModel):
    """Schema for WhatsApp webhook entry"""
    id: str
    changes: List[Dict[str, Any]]


class WhatsAppWebhookPayload(BaseModel):
    """Schema for WhatsApp webhook payload"""
    object: str
    entry: List[WhatsAppWebhookEntry]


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


class WhatsAppWebhookData(BaseModel):
    """Schema for WhatsApp webhook data"""
    messaging_product: str
    metadata: Dict[str, Any]
    contacts: Optional[List[Dict[str, Any]]] = None
    messages: Optional[List[WhatsAppWebhookMessage]] = None
    statuses: Optional[List[Dict[str, Any]]] = None
    
    class Config:
        from_attributes = True


# Admin Schemas
class WhatsAppConnectionList(BaseModel):
    """Schema for listing WhatsApp connections"""
    connections: List[WhatsAppConnectionResponse]
    total: int
    page: int
    limit: int
    
    class Config:
        from_attributes = True


class WhatsAppAnalytics(BaseModel):
    """Schema for WhatsApp analytics"""
    total_connections: int
    active_connections: int
    messages_sent: int
    messages_received: int
    period_start: datetime
    period_end: datetime
    
    class Config:
        from_attributes = True


# QR Code Schema
class WhatsAppQRCodeResponse(BaseModel):
    """Schema for WhatsApp QR code response"""
    qr_code: str
    expires_at: datetime
    session_id: Optional[str] = None
    
    class Config:
        from_attributes = True


class WhatsAppQRResponse(BaseModel):
    """Schema for WhatsApp QR response (alias for compatibility)"""
    qr_code: str
    expires_at: datetime
    session_id: Optional[str] = None
    
    class Config:
        from_attributes = True


# Error Schemas
class WhatsAppError(BaseModel):
    """Schema for WhatsApp error response"""
    error_code: str
    error_message: str
    details: Optional[Dict[str, Any]] = None
    timestamp: datetime
    
    class Config:
        from_attributes = True
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, Enum, JSON, Float
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
import uuid

from app.database import Base

class MessageType(enum.Enum):
    """Message type enumeration"""
    TEXT = "text"
    IMAGE = "image"
    DOCUMENT = "document"
    AUDIO = "audio"
    VIDEO = "video"
    STICKER = "sticker"
    LOCATION = "location"
    CONTACT = "contact"
    SYSTEM = "system"
    TEMPLATE = "template"
    INTERACTIVE = "interactive"
    BUTTON = "button"
    LIST = "list"

class MessageDirection(enum.Enum):
    """Message direction enumeration"""
    INBOUND = "inbound"  # From customer to business
    OUTBOUND = "outbound"  # From business to customer

class MessageStatus(enum.Enum):
    """Message delivery status enumeration"""
    PENDING = "pending"
    SENT = "sent"
    DELIVERED = "delivered"
    READ = "read"
    FAILED = "failed"
    REJECTED = "rejected"

class MessageSender(enum.Enum):
    """Message sender type enumeration"""
    CUSTOMER = "customer"
    AI = "ai"
    HUMAN = "human"
    SYSTEM = "system"

class Message(Base):
    """Message model for WhatsApp messages"""
    __tablename__ = "messages"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False, index=True)
    
    # WhatsApp message details
    whatsapp_message_id = Column(String(255), unique=True, nullable=True, index=True)
    whatsapp_timestamp = Column(DateTime(timezone=True), nullable=True)
    
    # Message content
    message_type = Column(Enum(MessageType), default=MessageType.TEXT, index=True)
    direction = Column(Enum(MessageDirection), nullable=False, index=True)
    sender_type = Column(Enum(MessageSender), nullable=False, index=True)
    
    # Text content
    content = Column(Text, nullable=True)  # Main message content
    original_content = Column(Text, nullable=True)  # Original content before AI processing
    
    # Media and attachments
    media_url = Column(String(1000), nullable=True)  # URL to media file
    media_type = Column(String(100), nullable=True)  # MIME type
    media_size = Column(Integer, nullable=True)  # File size in bytes
    media_filename = Column(String(500), nullable=True)  # Original filename
    thumbnail_url = Column(String(1000), nullable=True)  # Thumbnail for images/videos
    
    # Location data (for location messages)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    location_name = Column(String(500), nullable=True)
    location_address = Column(String(1000), nullable=True)
    
    # Contact data (for contact messages)
    contact_data = Column(JSON, nullable=True)  # Contact information
    
    # Interactive message data
    interactive_data = Column(JSON, nullable=True)  # Buttons, lists, etc.
    template_data = Column(JSON, nullable=True)  # Template message data
    
    # Message status and delivery
    status = Column(Enum(MessageStatus), default=MessageStatus.PENDING, index=True)
    delivery_timestamp = Column(DateTime(timezone=True), nullable=True)
    read_timestamp = Column(DateTime(timezone=True), nullable=True)
    
    # AI processing
    ai_processed = Column(Boolean, default=False)
    ai_model_used = Column(String(100), nullable=True)
    ai_confidence_score = Column(Float, nullable=True)  # AI confidence (0-1)
    ai_intent = Column(String(200), nullable=True)  # Detected intent
    ai_entities = Column(JSON, nullable=True)  # Extracted entities
    ai_sentiment = Column(String(50), nullable=True)  # positive, negative, neutral
    ai_language = Column(String(10), nullable=True)  # Detected language
    
    # Response generation (for AI responses)
    response_to_message_id = Column(Integer, ForeignKey("messages.id"), nullable=True)
    ai_prompt_used = Column(Text, nullable=True)  # Prompt used to generate response
    ai_tokens_used = Column(Integer, nullable=True)  # Tokens consumed
    ai_processing_time_ms = Column(Integer, nullable=True)  # Processing time
    
    # Business context
    is_automated = Column(Boolean, default=False)  # Was this an automated response?
    requires_human_review = Column(Boolean, default=False)
    escalation_trigger = Column(Boolean, default=False)  # Did this message trigger escalation?
    
    # Additional data
    message_metadata = Column(JSON, nullable=True)  # Additional metadata
    tags = Column(JSON, nullable=True)  # Message tags
    
    # Error handling
    error_message = Column(Text, nullable=True)  # Error details if failed
    retry_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    conversation = relationship("Conversation")  # Removed back_populates temporarily
    response_to = relationship("Message", remote_side=[id], backref="responses")
    
    def __repr__(self):
        return f"<Message(id={self.id}, type='{self.message_type.value}', direction='{self.direction.value}', sender='{self.sender_type.value}')>"
    
    @property
    def is_inbound(self):
        """Check if message is from customer"""
        return self.direction == MessageDirection.INBOUND
    
    @property
    def is_outbound(self):
        """Check if message is from business"""
        return self.direction == MessageDirection.OUTBOUND
    
    @property
    def is_from_ai(self):
        """Check if message is from AI"""
        return self.sender_type == MessageSender.AI
    
    @property
    def is_from_human(self):
        """Check if message is from human agent"""
        return self.sender_type == MessageSender.HUMAN
    
    @property
    def is_from_customer(self):
        """Check if message is from customer"""
        return self.sender_type == MessageSender.CUSTOMER
    
    @property
    def has_media(self):
        """Check if message has media attachment"""
        return self.media_url is not None
    
    @property
    def is_delivered(self):
        """Check if message was delivered"""
        return self.status in [MessageStatus.DELIVERED, MessageStatus.READ]
    
    @property
    def is_read(self):
        """Check if message was read"""
        return self.status == MessageStatus.READ
    
    @property
    def processing_time_seconds(self):
        """Get AI processing time in seconds"""
        if self.ai_processing_time_ms:
            return self.ai_processing_time_ms / 1000
        return None
    
    @property
    def content_preview(self):
        """Get a preview of message content"""
        if not self.content:
            return f"[{self.message_type.value.upper()}]"
        
        if len(self.content) <= 100:
            return self.content
        
        return self.content[:97] + "..."
    
    def mark_as_delivered(self):
        """Mark message as delivered"""
        self.status = MessageStatus.DELIVERED
        self.delivery_timestamp = datetime.utcnow()
    
    def mark_as_read(self):
        """Mark message as read"""
        self.status = MessageStatus.READ
        self.read_timestamp = datetime.utcnow()
    
    def mark_as_failed(self, error_message=None):
        """Mark message as failed"""
        self.status = MessageStatus.FAILED
        if error_message:
            self.error_message = error_message
    
    def add_tag(self, tag):
        """Add a tag to message"""
        if not self.tags:
            self.tags = []
        
        if tag not in self.tags:
            self.tags.append(tag)
    
    def remove_tag(self, tag):
        """Remove a tag from message"""
        if self.tags and tag in self.tags:
            self.tags.remove(tag)
    
    def set_ai_analysis(self, intent=None, entities=None, sentiment=None, confidence=None, language=None):
        """Set AI analysis results"""
        self.ai_processed = True
        
        if intent:
            self.ai_intent = intent
        
        if entities:
            self.ai_entities = entities
        
        if sentiment:
            self.ai_sentiment = sentiment
        
        if confidence is not None:
            self.ai_confidence_score = confidence
        
        if language:
            self.ai_language = language
    
    def set_ai_response_data(self, model_used, tokens_used, processing_time_ms, prompt_used=None):
        """Set AI response generation data"""
        self.ai_model_used = model_used
        self.ai_tokens_used = tokens_used
        self.ai_processing_time_ms = processing_time_ms
        
        if prompt_used:
            self.ai_prompt_used = prompt_used
    
    def increment_retry(self):
        """Increment retry counter"""
        self.retry_count += 1
    
    def get_message_summary(self):
        """Get a summary of the message"""
        return {
            "id": self.id,
            "uuid": self.uuid,
            "type": self.message_type.value,
            "direction": self.direction.value,
            "sender_type": self.sender_type.value,
            "content_preview": self.content_preview,
            "status": self.status.value,
            "has_media": self.has_media,
            "is_automated": self.is_automated,
            "ai_intent": self.ai_intent,
            "ai_sentiment": self.ai_sentiment,
            "created_at": self.created_at.isoformat(),
            "whatsapp_timestamp": self.whatsapp_timestamp.isoformat() if self.whatsapp_timestamp else None
        }
    
    def to_whatsapp_format(self):
        """Convert message to WhatsApp API format"""
        if self.message_type == MessageType.TEXT:
            return {
                "type": "text",
                "text": {"body": self.content}
            }
        elif self.message_type == MessageType.IMAGE:
            return {
                "type": "image",
                "image": {
                    "link": self.media_url,
                    "caption": self.content
                }
            }
        elif self.message_type == MessageType.DOCUMENT:
            return {
                "type": "document",
                "document": {
                    "link": self.media_url,
                    "filename": self.media_filename,
                    "caption": self.content
                }
            }
        elif self.message_type == MessageType.AUDIO:
            return {
                "type": "audio",
                "audio": {"link": self.media_url}
            }
        elif self.message_type == MessageType.VIDEO:
            return {
                "type": "video",
                "video": {
                    "link": self.media_url,
                    "caption": self.content
                }
            }
        elif self.message_type == MessageType.LOCATION:
            return {
                "type": "location",
                "location": {
                    "latitude": self.latitude,
                    "longitude": self.longitude,
                    "name": self.location_name,
                    "address": self.location_address
                }
            }
        elif self.message_type == MessageType.INTERACTIVE and self.interactive_data:
            return {
                "type": "interactive",
                "interactive": self.interactive_data
            }
        elif self.message_type == MessageType.TEMPLATE and self.template_data:
            return {
                "type": "template",
                "template": self.template_data
            }
        
        # Default fallback
        return {
            "type": "text",
            "text": {"body": self.content or "[Unsupported message type]"}
        }
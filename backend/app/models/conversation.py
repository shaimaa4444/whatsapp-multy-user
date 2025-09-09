from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
import uuid

from app.database import Base

class ConversationStatus(enum.Enum):
    """Conversation status enumeration"""
    ACTIVE = "active"
    CLOSED = "closed"
    ARCHIVED = "archived"
    PENDING = "pending"
    ESCALATED = "escalated"

class ConversationPriority(enum.Enum):
    """Conversation priority enumeration"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"

class Conversation(Base):
    """Conversation model for WhatsApp chats"""
    __tablename__ = "conversations"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # WhatsApp details
    whatsapp_chat_id = Column(String(255), nullable=False, index=True)  # WhatsApp chat ID
    customer_phone = Column(String(20), nullable=False, index=True)  # Customer's phone number
    customer_name = Column(String(200), nullable=True)  # Customer's display name
    
    # Conversation metadata
    title = Column(String(500), nullable=True)  # Auto-generated or manual title
    status = Column(Enum(ConversationStatus), default=ConversationStatus.ACTIVE, index=True)
    priority = Column(Enum(ConversationPriority), default=ConversationPriority.NORMAL)
    
    # AI and automation
    ai_enabled = Column(Boolean, default=True)
    auto_reply_enabled = Column(Boolean, default=True)
    ai_model_used = Column(String(100), nullable=True)  # Which AI model is being used
    ai_context = Column(JSON, nullable=True)  # AI conversation context
    
    # Business context
    tags = Column(JSON, nullable=True)  # Array of tags for categorization
    category = Column(String(100), nullable=True)  # Business category (support, sales, etc.)
    department = Column(String(100), nullable=True)  # Assigned department
    assigned_agent = Column(String(200), nullable=True)  # Human agent if escalated
    
    # Customer information
    customer_email = Column(String(255), nullable=True)
    customer_language = Column(String(10), default='ar')  # Detected/preferred language
    customer_timezone = Column(String(50), nullable=True)
    customer_metadata = Column(JSON, nullable=True)  # Additional customer data
    
    # Conversation metrics
    message_count = Column(Integer, default=0)
    ai_message_count = Column(Integer, default=0)
    human_message_count = Column(Integer, default=0)
    response_time_avg_seconds = Column(Integer, nullable=True)
    satisfaction_rating = Column(Integer, nullable=True)  # 1-5 rating
    satisfaction_feedback = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    last_message_at = Column(DateTime(timezone=True), nullable=True)
    closed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Business hours and SLA
    first_response_at = Column(DateTime(timezone=True), nullable=True)
    resolution_time_minutes = Column(Integer, nullable=True)
    sla_breached = Column(Boolean, default=False)
    
    # Notes and internal data
    internal_notes = Column(Text, nullable=True)  # Private notes for agents
    escalation_reason = Column(Text, nullable=True)
    
    # Relationships
    user = relationship("User")  # Removed back_populates temporarily
    messages = relationship("Message", cascade="all, delete-orphan", order_by="Message.created_at")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<Conversation(id={self.id}, customer_phone='{self.customer_phone}', status='{self.status.value}')>"
    
    @property
    def is_active(self):
        """Check if conversation is active"""
        return self.status == ConversationStatus.ACTIVE
    
    @property
    def duration_minutes(self):
        """Get conversation duration in minutes"""
        if self.closed_at:
            end_time = self.closed_at
        else:
            end_time = datetime.utcnow()
        
        delta = end_time - self.created_at
        return int(delta.total_seconds() / 60)
    
    @property
    def last_message(self):
        """Get the last message in conversation"""
        if self.messages:
            return self.messages[-1]
        return None
    
    @property
    def customer_display_name(self):
        """Get customer display name or phone"""
        return self.customer_name or self.customer_phone
    
    @property
    def is_overdue(self):
        """Check if conversation response is overdue (24 hours)"""
        if not self.last_message_at:
            return False
        
        hours_since_last = (datetime.utcnow() - self.last_message_at).total_seconds() / 3600
        return hours_since_last > 24
    
    def add_tag(self, tag):
        """Add a tag to conversation"""
        if not self.tags:
            self.tags = []
        
        if tag not in self.tags:
            self.tags.append(tag)
    
    def remove_tag(self, tag):
        """Remove a tag from conversation"""
        if self.tags and tag in self.tags:
            self.tags.remove(tag)
    
    def close(self, reason=None):
        """Close the conversation"""
        self.status = ConversationStatus.CLOSED
        self.closed_at = datetime.utcnow()
        
        if reason:
            if not self.internal_notes:
                self.internal_notes = f"Closed: {reason}"
            else:
                self.internal_notes += f"\n\nClosed: {reason}"
    
    def reopen(self):
        """Reopen a closed conversation"""
        self.status = ConversationStatus.ACTIVE
        self.closed_at = None
    
    def escalate(self, reason, agent=None):
        """Escalate conversation to human agent"""
        self.status = ConversationStatus.ESCALATED
        self.escalation_reason = reason
        self.ai_enabled = False
        
        if agent:
            self.assigned_agent = agent
    
    def archive(self):
        """Archive the conversation"""
        self.status = ConversationStatus.ARCHIVED
    
    def update_last_message_time(self):
        """Update last message timestamp"""
        self.last_message_at = datetime.utcnow()
        self.updated_at = datetime.utcnow()
    
    def increment_message_count(self, is_ai=False):
        """Increment message counters"""
        self.message_count += 1
        
        if is_ai:
            self.ai_message_count += 1
        else:
            self.human_message_count += 1
    
    def set_satisfaction_rating(self, rating, feedback=None):
        """Set customer satisfaction rating"""
        if 1 <= rating <= 5:
            self.satisfaction_rating = rating
            
        if feedback:
            self.satisfaction_feedback = feedback
    
    def calculate_resolution_time(self):
        """Calculate resolution time when conversation is closed"""
        if self.closed_at:
            delta = self.closed_at - self.created_at
            self.resolution_time_minutes = int(delta.total_seconds() / 60)
    
    def update_ai_context(self, context_data):
        """Update AI conversation context"""
        if not self.ai_context:
            self.ai_context = {}
        
        self.ai_context.update(context_data)
    
    def get_conversation_summary(self):
        """Get a summary of the conversation"""
        return {
            "id": self.id,
            "uuid": self.uuid,
            "customer_phone": self.customer_phone,
            "customer_name": self.customer_display_name,
            "status": self.status.value,
            "priority": self.priority.value,
            "message_count": self.message_count,
            "duration_minutes": self.duration_minutes,
            "created_at": self.created_at.isoformat(),
            "last_message_at": self.last_message_at.isoformat() if self.last_message_at else None,
            "tags": self.tags or [],
            "category": self.category,
            "satisfaction_rating": self.satisfaction_rating
        }
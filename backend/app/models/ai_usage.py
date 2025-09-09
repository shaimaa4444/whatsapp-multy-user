from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import uuid

from ..core.database import Base


class AIUsage(Base):
    """AI usage tracking model"""
    __tablename__ = "ai_usage"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Operation details
    operation_type = Column(String(50), nullable=False)  # chat, analysis, summary, etc.
    model_used = Column(String(100), nullable=False)
    
    # Token usage
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    
    # Cost tracking
    cost = Column(Float, default=0.0)
    
    # Performance metrics
    processing_time = Column(Float, default=0.0)  # in seconds
    
    # Context
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=True)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User")  # Removed back_populates temporarily
    conversation = relationship("Conversation")
    message = relationship("Message")


class AISettings(Base):
    """User AI settings model"""
    __tablename__ = "ai_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True, index=True)
    
    # Model preferences
    default_model = Column(String(100), default="gpt-3.5-turbo")
    default_temperature = Column(Float, default=0.7)
    default_max_tokens = Column(Integer, default=1000)
    
    # Language settings
    language_preference = Column(String(10), default="ar")
    auto_detect_language = Column(Boolean, default=True)
    
    # Response settings
    auto_summarize = Column(Boolean, default=False)
    custom_system_prompt = Column(Text, nullable=True)
    
    # RAG settings
    rag_enabled = Column(Boolean, default=True)
    default_knowledge_base_id = Column(Integer, ForeignKey("knowledge_bases.id"), nullable=True)
    
    # Embedding settings
    embedding_model = Column(String(100), default="text-embedding-ada-002")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")  # Removed back_populates temporarily
    knowledge_base = relationship("KnowledgeBase")
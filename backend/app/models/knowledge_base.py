from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
import uuid

from app.database import Base

class KnowledgeBaseStatus(enum.Enum):
    """Knowledge base status enumeration"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    PROCESSING = "processing"
    FAILED = "failed"
    ARCHIVED = "archived"

class DocumentStatus(enum.Enum):
    """Document processing status enumeration"""
    PENDING = "pending"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    DELETED = "deleted"

class KnowledgeBase(Base):
    """Knowledge base model for RAG system"""
    __tablename__ = "knowledge_bases"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # Basic information
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    
    # Configuration
    status = Column(Enum(KnowledgeBaseStatus), default=KnowledgeBaseStatus.ACTIVE, index=True)
    is_public = Column(Boolean, default=False)
    language = Column(String(10), default='ar')  # Primary language
    
    # Vector store configuration
    embedding_model = Column(String(100), default='sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2')
    chunk_size = Column(Integer, default=1000)
    chunk_overlap = Column(Integer, default=200)
    
    # Statistics
    document_count = Column(Integer, default=0)
    total_chunks = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    
    # Usage tracking
    query_count = Column(Integer, default=0)
    last_queried = Column(DateTime(timezone=True), nullable=True)
    
    # Additional data
    tags = Column(JSON, nullable=True)  # Array of tags
    kb_metadata = Column(JSON, nullable=True)  # Additional metadata
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")  # Removed back_populates temporarily
    documents = relationship("KnowledgeDocument", cascade="all, delete-orphan")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<KnowledgeBase(id={self.id}, name='{self.name}', status='{self.status.value}')>"
    
    @property
    def is_active(self):
        """Check if knowledge base is active"""
        return self.status == KnowledgeBaseStatus.ACTIVE
    
    @property
    def processed_documents(self):
        """Get count of processed documents"""
        return len([doc for doc in self.documents if doc.status == DocumentStatus.PROCESSED])
    
    def add_tag(self, tag):
        """Add a tag to knowledge base"""
        if not self.tags:
            self.tags = []
        
        if tag not in self.tags:
            self.tags.append(tag)
    
    def remove_tag(self, tag):
        """Remove a tag from knowledge base"""
        if self.tags and tag in self.tags:
            self.tags.remove(tag)
    
    def increment_query_count(self):
        """Increment query counter"""
        self.query_count += 1
        self.last_queried = datetime.utcnow()
    
    def update_statistics(self):
        """Update knowledge base statistics"""
        self.document_count = len(self.documents)
        self.total_chunks = sum(doc.chunk_count for doc in self.documents if doc.chunk_count)
        self.total_tokens = sum(doc.token_count for doc in self.documents if doc.token_count)
    
    def activate(self):
        """Activate knowledge base"""
        self.status = KnowledgeBaseStatus.ACTIVE
    
    def deactivate(self):
        """Deactivate knowledge base"""
        self.status = KnowledgeBaseStatus.INACTIVE
    
    def archive(self):
        """Archive knowledge base"""
        self.status = KnowledgeBaseStatus.ARCHIVED

class KnowledgeDocument(Base):
    """Documents within knowledge bases"""
    __tablename__ = "knowledge_documents"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    knowledge_base_id = Column(Integer, ForeignKey("knowledge_bases.id"), nullable=False, index=True)
    file_upload_id = Column(Integer, ForeignKey("file_uploads.id"), nullable=True)  # Optional link to uploaded file
    
    # Document information
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=True)  # Full document content
    source_url = Column(String(1000), nullable=True)  # If document is from URL
    
    # Processing status
    status = Column(Enum(DocumentStatus), default=DocumentStatus.PENDING, index=True)
    processing_error = Column(Text, nullable=True)
    
    # Document metadata
    document_type = Column(String(50), nullable=True)  # pdf, txt, html, etc.
    language = Column(String(10), nullable=True)
    author = Column(String(200), nullable=True)
    
    # Processing statistics
    chunk_count = Column(Integer, nullable=True)
    token_count = Column(Integer, nullable=True)
    word_count = Column(Integer, nullable=True)
    
    # Vector embeddings info
    embedding_model_used = Column(String(100), nullable=True)
    vector_store_id = Column(String(255), nullable=True)  # ID in vector store
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    processed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    knowledge_base = relationship("KnowledgeBase")  # Removed back_populates temporarily
    file_upload = relationship("FileUpload")
    chunks = relationship("DocumentChunk", cascade="all, delete-orphan")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<KnowledgeDocument(id={self.id}, title='{self.title}', status='{self.status.value}')>"
    
    @property
    def is_processed(self):
        """Check if document is processed"""
        return self.status == DocumentStatus.PROCESSED
    
    def mark_as_processing(self):
        """Mark document as being processed"""
        self.status = DocumentStatus.PROCESSING
    
    def mark_as_processed(self):
        """Mark document as successfully processed"""
        self.status = DocumentStatus.PROCESSED
        self.processed_at = datetime.utcnow()
    
    def mark_as_failed(self, error_message):
        """Mark document processing as failed"""
        self.status = DocumentStatus.FAILED
        self.processing_error = error_message
    
    def update_processing_stats(self, chunk_count, token_count, word_count=None):
        """Update processing statistics"""
        self.chunk_count = chunk_count
        self.token_count = token_count
        if word_count:
            self.word_count = word_count

class DocumentChunk(Base):
    """Text chunks from processed documents"""
    __tablename__ = "document_chunks"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    document_id = Column(Integer, ForeignKey("knowledge_documents.id"), nullable=False, index=True)
    
    # Chunk content
    content = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)  # Order within document
    
    # Chunk metadata
    start_char = Column(Integer, nullable=True)  # Start position in original document
    end_char = Column(Integer, nullable=True)  # End position in original document
    token_count = Column(Integer, nullable=True)
    
    # Vector embedding
    embedding_vector = Column(JSON, nullable=True)  # Stored as JSON array
    embedding_model = Column(String(100), nullable=True)
    
    # Usage tracking
    retrieval_count = Column(Integer, default=0)
    last_retrieved = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    document = relationship("KnowledgeDocument")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<DocumentChunk(id={self.id}, document_id={self.document_id}, chunk_index={self.chunk_index})>"
    
    def increment_retrieval_count(self):
        """Increment retrieval counter"""
        self.retrieval_count += 1
        self.last_retrieved = datetime.utcnow()
    
    @property
    def content_preview(self):
        """Get a preview of chunk content"""
        if len(self.content) <= 100:
            return self.content
        return self.content[:97] + "..."
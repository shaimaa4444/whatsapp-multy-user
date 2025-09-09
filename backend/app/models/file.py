from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, Enum as SQLEnum, ForeignKey, BigInteger
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base
import enum
from datetime import datetime


class FileType(enum.Enum):
    """أنواع الملفات"""
    DOCUMENT = "document"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    ARCHIVE = "archive"
    OTHER = "other"


class FileStatus(enum.Enum):
    """حالات الملف"""
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    ERROR = "error"
    DELETED = "deleted"


class ProcessingStatus(enum.Enum):
    """حالات المعالجة"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class File(Base):
    """نموذج الملف"""
    __tablename__ = "files"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    knowledge_base_id = Column(Integer, ForeignKey("knowledge_bases.id"), nullable=True, index=True)
    
    # معلومات الملف
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(BigInteger, nullable=False)  # in bytes
    mime_type = Column(String(100), nullable=False)
    file_type = Column(SQLEnum(FileType), nullable=False)
    
    # معلومات التخزين
    storage_provider = Column(String(50), default="local", nullable=False)  # local, s3, etc.
    storage_path = Column(String(500), nullable=False)
    public_url = Column(String(500), nullable=True)
    
    # حالة الملف
    status = Column(SQLEnum(FileStatus), default=FileStatus.UPLOADING, nullable=False)
    
    # معلومات المعالجة
    processing_status = Column(SQLEnum(ProcessingStatus), default=ProcessingStatus.PENDING, nullable=False)
    extracted_text = Column(Text, nullable=True)
    text_extraction_method = Column(String(50), nullable=True)  # ocr, pdf_parser, etc.
    
    # معلومات الفهرسة
    is_indexed = Column(Boolean, default=False, nullable=False)
    indexed_at = Column(DateTime(timezone=True), nullable=True)
    chunk_count = Column(Integer, default=0, nullable=False)
    
    # معلومات إضافية
    file_metadata = Column(Text, nullable=True)  # JSON data
    tags = Column(String(500), nullable=True)  # comma-separated tags
    description = Column(Text, nullable=True)
    
    # إحصائيات
    download_count = Column(Integer, default=0, nullable=False)
    view_count = Column(Integer, default=0, nullable=False)
    
    # تواريخ
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    processed_at = Column(DateTime(timezone=True), nullable=True)
    
    # العلاقات
    user = relationship("User")  # Removed back_populates temporarily
    knowledge_base = relationship("KnowledgeBase")  # Removed back_populates temporarily
    chunks = relationship("FileDocumentChunk", cascade="all, delete-orphan")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<File(id={self.id}, filename='{self.filename}', user_id={self.user_id})>"
    
    @property
    def file_size_mb(self) -> float:
        """حجم الملف بالميجابايت"""
        return round(self.file_size / (1024 * 1024), 2)
    
    @property
    def is_ready(self) -> bool:
        """التحقق من جاهزية الملف"""
        return self.status == FileStatus.READY
    
    @property
    def is_processed(self) -> bool:
        """التحقق من معالجة الملف"""
        return self.processing_status == ProcessingStatus.COMPLETED


class FileKnowledgeBase(Base):
    """قاعدة المعرفة للملفات"""
    __tablename__ = "file_knowledge_bases"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # معلومات قاعدة المعرفة
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # إعدادات المعالجة
    chunk_size = Column(Integer, default=1000, nullable=False)
    chunk_overlap = Column(Integer, default=200, nullable=False)
    embedding_model = Column(String(100), default="text-embedding-ada-002", nullable=False)
    
    # إعدادات البحث
    similarity_threshold = Column(String(10), default="0.7", nullable=False)
    max_results = Column(Integer, default=5, nullable=False)
    
    # حالة قاعدة المعرفة
    is_active = Column(Boolean, default=True, nullable=False)
    is_public = Column(Boolean, default=False, nullable=False)
    
    # إحصائيات
    total_files = Column(Integer, default=0, nullable=False)
    total_chunks = Column(Integer, default=0, nullable=False)
    total_size_bytes = Column(BigInteger, default=0, nullable=False)
    
    # تواريخ
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_indexed_at = Column(DateTime(timezone=True), nullable=True)
    
    # العلاقات
    user = relationship("User")  # Removed back_populates temporarily
    # files = relationship("File", cascade="all, delete-orphan")  # Temporarily disabled
    # conversations = relationship("Conversation")  # Temporarily disabled
    # chunks = relationship("FileDocumentChunk", cascade="all, delete-orphan")  # Temporarily disabled
    
    def __repr__(self):
        return f"<KnowledgeBase(id={self.id}, name='{self.name}', user_id={self.user_id})>"
    
    @property
    def total_size_mb(self) -> float:
        """الحجم الإجمالي بالميجابايت"""
        return round(self.total_size_bytes / (1024 * 1024), 2)


class FileDocumentChunk(Base):
    """قطعة من المستند للملفات"""
    __tablename__ = "file_document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    file_id = Column(Integer, ForeignKey("files.id"), nullable=False, index=True)
    knowledge_base_id = Column(Integer, ForeignKey("knowledge_bases.id"), nullable=False, index=True)
    
    # محتوى الجزء
    content = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    start_position = Column(Integer, nullable=True)
    end_position = Column(Integer, nullable=True)
    
    # معلومات الفهرسة
    embedding_vector = Column(Text, nullable=True)  # JSON array of floats
    vector_id = Column(String(100), nullable=True, unique=True)  # for external vector DBs
    
    # معلومات إضافية
    chunk_metadata = Column(Text, nullable=True)  # JSON data
    page_number = Column(Integer, nullable=True)
    section_title = Column(String(255), nullable=True)
    
    # تواريخ
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # العلاقات
    file = relationship("File")  # Removed back_populates temporarily
    knowledge_base = relationship("KnowledgeBase")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<DocumentChunk(id={self.id}, file_id={self.file_id}, chunk_index={self.chunk_index})>"
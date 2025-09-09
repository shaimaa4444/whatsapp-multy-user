from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, Enum, BigInteger
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
import uuid
import os

from app.database import Base

class FileType(enum.Enum):
    """File type enumeration"""
    IMAGE = "image"
    DOCUMENT = "document"
    AUDIO = "audio"
    VIDEO = "video"
    PDF = "pdf"
    SPREADSHEET = "spreadsheet"
    TEXT = "text"
    ARCHIVE = "archive"
    OTHER = "other"

class FileStatus(enum.Enum):
    """File processing status enumeration"""
    UPLOADING = "uploading"
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    PROCESSED = "processed"
    FAILED = "failed"
    DELETED = "deleted"

class FileUpload(Base):
    """File upload model for managing user uploaded files"""
    __tablename__ = "file_uploads"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # File details
    original_filename = Column(String(500), nullable=False)
    stored_filename = Column(String(500), nullable=False)  # UUID-based filename
    file_path = Column(String(1000), nullable=False)  # Full path to file
    file_url = Column(String(1000), nullable=True)  # Public URL if applicable
    
    # File metadata
    file_type = Column(Enum(FileType), nullable=False, index=True)
    mime_type = Column(String(200), nullable=False)
    file_size = Column(BigInteger, nullable=False)  # Size in bytes
    file_hash = Column(String(64), nullable=True, index=True)  # SHA-256 hash for deduplication
    
    # Processing status
    status = Column(Enum(FileStatus), default=FileStatus.UPLOADING, index=True)
    processing_error = Column(Text, nullable=True)
    
    # AI processing results
    ai_processed = Column(Boolean, default=False)
    extracted_text = Column(Text, nullable=True)  # OCR or document text extraction
    ai_summary = Column(Text, nullable=True)  # AI-generated summary
    ai_tags = Column(String(1000), nullable=True)  # AI-generated tags (comma-separated)
    ai_language = Column(String(10), nullable=True)  # Detected language
    file_metadata = Column(Text, nullable=True)  # JSON data
    
    # Image/Video specific metadata
    width = Column(Integer, nullable=True)
    height = Column(Integer, nullable=True)
    duration_seconds = Column(Integer, nullable=True)  # For audio/video
    thumbnail_path = Column(String(1000), nullable=True)
    thumbnail_url = Column(String(1000), nullable=True)
    
    # Document specific metadata
    page_count = Column(Integer, nullable=True)  # For PDFs
    word_count = Column(Integer, nullable=True)  # For text documents
    
    # Usage tracking
    download_count = Column(Integer, default=0)
    last_accessed = Column(DateTime(timezone=True), nullable=True)
    
    # Storage information
    storage_provider = Column(String(50), default='local')  # local, s3, gcs, etc.
    storage_bucket = Column(String(200), nullable=True)
    storage_region = Column(String(100), nullable=True)
    
    # Security and access
    is_public = Column(Boolean, default=False)
    access_token = Column(String(255), nullable=True)  # For secure access
    expires_at = Column(DateTime(timezone=True), nullable=True)  # Auto-deletion date
    
    # Virus scanning
    virus_scanned = Column(Boolean, default=False)
    virus_scan_result = Column(String(50), nullable=True)  # clean, infected, unknown
    virus_scan_details = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    uploaded_at = Column(DateTime(timezone=True), nullable=True)
    processed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user = relationship("User")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<FileUpload(id={self.id}, filename='{self.original_filename}', type='{self.file_type.value}', status='{self.status.value}')>"
    
    @property
    def file_size_mb(self):
        """Get file size in MB"""
        return round(self.file_size / (1024 * 1024), 2)
    
    @property
    def file_size_human(self):
        """Get human-readable file size"""
        size = self.file_size
        
        if size < 1024:
            return f"{size} B"
        elif size < 1024 * 1024:
            return f"{round(size / 1024, 1)} KB"
        elif size < 1024 * 1024 * 1024:
            return f"{round(size / (1024 * 1024), 1)} MB"
        else:
            return f"{round(size / (1024 * 1024 * 1024), 1)} GB"
    
    @property
    def file_extension(self):
        """Get file extension"""
        return os.path.splitext(self.original_filename)[1].lower()
    
    @property
    def is_image(self):
        """Check if file is an image"""
        return self.file_type == FileType.IMAGE
    
    @property
    def is_document(self):
        """Check if file is a document"""
        return self.file_type in [FileType.DOCUMENT, FileType.PDF, FileType.SPREADSHEET, FileType.TEXT]
    
    @property
    def is_media(self):
        """Check if file is media (audio/video)"""
        return self.file_type in [FileType.AUDIO, FileType.VIDEO]
    
    @property
    def is_processed(self):
        """Check if file processing is complete"""
        return self.status == FileStatus.PROCESSED
    
    @property
    def is_failed(self):
        """Check if file processing failed"""
        return self.status == FileStatus.FAILED
    
    @property
    def is_expired(self):
        """Check if file has expired"""
        if not self.expires_at:
            return False
        return datetime.utcnow() > self.expires_at
    
    @property
    def is_safe(self):
        """Check if file passed virus scan"""
        return self.virus_scanned and self.virus_scan_result == 'clean'
    
    def mark_as_uploaded(self):
        """Mark file as successfully uploaded"""
        self.status = FileStatus.UPLOADED
        self.uploaded_at = datetime.utcnow()
    
    def mark_as_processing(self):
        """Mark file as being processed"""
        self.status = FileStatus.PROCESSING
    
    def mark_as_processed(self):
        """Mark file as successfully processed"""
        self.status = FileStatus.PROCESSED
        self.processed_at = datetime.utcnow()
    
    def mark_as_failed(self, error_message):
        """Mark file processing as failed"""
        self.status = FileStatus.FAILED
        self.processing_error = error_message
    
    def mark_as_deleted(self):
        """Mark file as deleted"""
        self.status = FileStatus.DELETED
    
    def increment_download_count(self):
        """Increment download counter"""
        self.download_count += 1
        self.last_accessed = datetime.utcnow()
    
    def set_ai_results(self, extracted_text=None, summary=None, tags=None, language=None):
        """Set AI processing results"""
        self.ai_processed = True
        
        if extracted_text:
            self.extracted_text = extracted_text
            self.word_count = len(extracted_text.split())
        
        if summary:
            self.ai_summary = summary
        
        if tags:
            if isinstance(tags, list):
                self.ai_tags = ', '.join(tags)
            else:
                self.ai_tags = tags
        
        if language:
            self.ai_language = language
    
    def set_media_metadata(self, width=None, height=None, duration=None):
        """Set media-specific metadata"""
        if width:
            self.width = width
        
        if height:
            self.height = height
        
        if duration:
            self.duration_seconds = duration
    
    def set_document_metadata(self, page_count=None, word_count=None):
        """Set document-specific metadata"""
        if page_count:
            self.page_count = page_count
        
        if word_count:
            self.word_count = word_count
    
    def set_virus_scan_result(self, result, details=None):
        """Set virus scan results"""
        self.virus_scanned = True
        self.virus_scan_result = result
        
        if details:
            self.virus_scan_details = details
    
    def generate_access_token(self):
        """Generate secure access token for file"""
        import secrets
        self.access_token = secrets.token_urlsafe(32)
        return self.access_token
    
    def set_expiration(self, days=30):
        """Set file expiration date"""
        from datetime import timedelta
        self.expires_at = datetime.utcnow() + timedelta(days=days)
    
    def get_download_url(self, expires_in_hours=24):
        """Generate secure download URL"""
        if self.is_public:
            return self.file_url
        
        # For private files, generate signed URL
        if not self.access_token:
            self.generate_access_token()
        
        # This would typically integrate with your storage provider's signed URL generation
        # For now, return a placeholder URL with access token
        base_url = "/api/v1/files/download"
        return f"{base_url}/{self.uuid}?token={self.access_token}"
    
    def get_file_info(self):
        """Get comprehensive file information"""
        return {
            "id": self.id,
            "uuid": self.uuid,
            "original_filename": self.original_filename,
            "file_type": self.file_type.value,
            "mime_type": self.mime_type,
            "file_size": self.file_size,
            "file_size_human": self.file_size_human,
            "status": self.status.value,
            "is_processed": self.is_processed,
            "ai_processed": self.ai_processed,
            "ai_summary": self.ai_summary,
            "ai_tags": self.ai_tags.split(', ') if self.ai_tags else [],
            "download_count": self.download_count,
            "created_at": self.created_at.isoformat(),
            "uploaded_at": self.uploaded_at.isoformat() if self.uploaded_at else None,
            "processed_at": self.processed_at.isoformat() if self.processed_at else None,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "is_expired": self.is_expired,
            "is_safe": self.is_safe,
            "download_url": self.get_download_url() if self.status == FileStatus.PROCESSED else None
        }
    
    @staticmethod
    def get_file_type_from_mime(mime_type):
        """Determine file type from MIME type"""
        if mime_type.startswith('image/'):
            return FileType.IMAGE
        elif mime_type.startswith('audio/'):
            return FileType.AUDIO
        elif mime_type.startswith('video/'):
            return FileType.VIDEO
        elif mime_type == 'application/pdf':
            return FileType.PDF
        elif mime_type in ['application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet']:
            return FileType.SPREADSHEET
        elif mime_type.startswith('text/') or mime_type in ['application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document']:
            return FileType.DOCUMENT
        elif mime_type in ['application/zip', 'application/x-rar-compressed', 'application/x-7z-compressed']:
            return FileType.ARCHIVE
        else:
            return FileType.OTHER
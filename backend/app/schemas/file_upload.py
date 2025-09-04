from pydantic import BaseModel, validator, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

class FileType(str, Enum):
    """File type enumeration"""
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"
    ARCHIVE = "archive"
    OTHER = "other"

class FileStatus(str, Enum):
    """File status enumeration"""
    UPLOADING = "uploading"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    DELETED = "deleted"
    QUARANTINED = "quarantined"

class ProcessingStatus(str, Enum):
    """Processing status enumeration"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"

# Base File Schemas
class FileUploadBase(BaseModel):
    """Base schema for file uploads"""
    filename: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    tags: Optional[List[str]] = Field(default_factory=list)
    is_public: bool = False
    
    @validator('filename')
    def validate_filename(cls, v):
        # Check for invalid characters
        invalid_chars = ['<', '>', ':', '"', '|', '?', '*', '\\', '/']
        if any(char in v for char in invalid_chars):
            raise ValueError('Filename contains invalid characters')
        return v
    
    @validator('tags')
    def validate_tags(cls, v):
        if v is not None:
            if len(v) > 10:
                raise ValueError('Maximum 10 tags allowed')
            for tag in v:
                if not isinstance(tag, str) or len(tag) > 50:
                    raise ValueError('Each tag must be a string with max 50 characters')
        return v

class FileUploadCreate(FileUploadBase):
    """Schema for creating file uploads"""
    file_size: int = Field(..., gt=0)
    mime_type: str = Field(..., min_length=1, max_length=100)
    
    # Optional metadata
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    
    # Processing options
    extract_text: bool = True
    generate_thumbnail: bool = True
    scan_for_viruses: bool = True
    
    @validator('file_size')
    def validate_file_size(cls, v):
        max_size = 100 * 1024 * 1024  # 100MB
        if v > max_size:
            raise ValueError(f'File size cannot exceed {max_size // (1024 * 1024)}MB')
        return v
    
    @validator('mime_type')
    def validate_mime_type(cls, v):
        allowed_types = [
            # Images
            'image/jpeg', 'image/png', 'image/gif', 'image/webp', 'image/bmp',
            # Videos
            'video/mp4', 'video/avi', 'video/mov', 'video/wmv', 'video/webm',
            # Audio
            'audio/mp3', 'audio/wav', 'audio/ogg', 'audio/m4a', 'audio/aac',
            # Documents
            'application/pdf', 'application/msword', 
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'application/vnd.ms-powerpoint',
            'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            'text/plain', 'text/csv', 'text/html', 'text/xml',
            # Archives
            'application/zip', 'application/x-rar-compressed', 'application/x-7z-compressed',
            # Other
            'application/json', 'application/xml'
        ]
        
        if v not in allowed_types:
            raise ValueError(f'MIME type {v} is not allowed')
        return v

class FileUploadUpdate(BaseModel):
    """Schema for updating file uploads"""
    filename: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = Field(None, max_length=500)
    tags: Optional[List[str]] = None
    is_public: Optional[bool] = None
    
    # Status updates
    status: Optional[FileStatus] = None
    
    # Processing results
    extracted_text: Optional[str] = None
    ai_summary: Optional[str] = Field(None, max_length=1000)
    ai_tags: Optional[List[str]] = None
    detected_language: Optional[str] = Field(None, max_length=10)
    
    # Metadata updates
    metadata: Optional[Dict[str, Any]] = None
    
    @validator('filename')
    def validate_filename(cls, v):
        if v is not None:
            invalid_chars = ['<', '>', ':', '"', '|', '?', '*', '\\', '/']
            if any(char in v for char in invalid_chars):
                raise ValueError('Filename contains invalid characters')
        return v
    
    @validator('tags', 'ai_tags')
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

class FileUploadResponse(FileUploadBase):
    """Schema for file upload response"""
    id: int
    user_id: int
    
    # File information
    file_path: str
    file_url: Optional[str] = None
    file_size: int
    file_hash: Optional[str] = None
    mime_type: str
    file_type: FileType
    
    # Status
    status: FileStatus
    upload_progress: Optional[float] = Field(None, ge=0, le=100)
    
    # Processing information
    processing_status: ProcessingStatus = ProcessingStatus.PENDING
    processing_progress: Optional[float] = Field(None, ge=0, le=100)
    processing_error: Optional[str] = None
    
    # AI processing results
    extracted_text: Optional[str] = None
    ai_summary: Optional[str] = None
    ai_tags: Optional[List[str]] = None
    detected_language: Optional[str] = None
    
    # Media metadata
    width: Optional[int] = None
    height: Optional[int] = None
    duration: Optional[int] = None  # in seconds
    thumbnail_url: Optional[str] = None
    
    # Document metadata
    page_count: Optional[int] = None
    word_count: Optional[int] = None
    
    # Usage tracking
    download_count: int = 0
    view_count: int = 0
    last_accessed: Optional[datetime] = None
    
    # Storage information
    storage_provider: Optional[str] = None
    storage_path: Optional[str] = None
    storage_region: Optional[str] = None
    
    # Security
    access_token: Optional[str] = None
    expires_at: Optional[datetime] = None
    
    # Virus scan
    virus_scan_status: Optional[str] = None
    virus_scan_result: Optional[str] = None
    virus_scan_date: Optional[datetime] = None
    
    # Timestamps
    created_at: datetime
    updated_at: Optional[datetime]
    
    # Additional metadata
    metadata: Optional[Dict[str, Any]] = None
    
    class Config:
        from_attributes = True
        use_enum_values = True

class FileUploadListResponse(BaseModel):
    """Schema for file upload list response"""
    id: int
    filename: str
    file_size: int
    file_type: FileType
    mime_type: str
    status: FileStatus
    
    # Preview information
    thumbnail_url: Optional[str] = None
    description: Optional[str] = None
    tags: List[str] = []
    
    # Timestamps
    created_at: datetime
    last_accessed: Optional[datetime] = None
    
    # Usage
    download_count: int = 0
    view_count: int = 0
    
    # Processing status
    processing_status: ProcessingStatus
    
    class Config:
        from_attributes = True
        use_enum_values = True

# File Search and Filter
class FileSearchRequest(BaseModel):
    """Schema for file search"""
    query: Optional[str] = Field(None, min_length=1, max_length=200)
    file_type: Optional[List[FileType]] = None
    status: Optional[List[FileStatus]] = None
    tags: Optional[List[str]] = None
    
    # Size filters
    min_size: Optional[int] = Field(None, ge=0)
    max_size: Optional[int] = Field(None, ge=0)
    
    # Date filters
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None
    accessed_after: Optional[datetime] = None
    accessed_before: Optional[datetime] = None
    
    # Content filters
    has_text: Optional[bool] = None
    has_thumbnail: Optional[bool] = None
    language: Optional[str] = None
    
    # Sorting
    sort_by: Optional[str] = Field('created_at', pattern=r'^(created_at|updated_at|filename|file_size|download_count)$')
    sort_order: Optional[str] = Field('desc', pattern=r'^(asc|desc)$')
    
    # Pagination
    page: Optional[int] = Field(1, ge=1)
    per_page: Optional[int] = Field(20, ge=1, le=100)
    
    @validator('max_size')
    def validate_size_range(cls, v, values):
        min_size = values.get('min_size')
        if min_size is not None and v is not None and v < min_size:
            raise ValueError('max_size must be greater than min_size')
        return v
    
    class Config:
        use_enum_values = True

class FileSearchResponse(BaseModel):
    """Schema for file search response"""
    files: List[FileUploadListResponse]
    total: int
    page: int
    per_page: int
    total_pages: int
    has_next: bool
    has_prev: bool

# File Processing
class FileProcessingRequest(BaseModel):
    """Schema for file processing request"""
    file_id: int
    operations: List[str] = Field(..., min_items=1)
    options: Optional[Dict[str, Any]] = Field(default_factory=dict)
    
    @validator('operations')
    def validate_operations(cls, v):
        allowed_operations = [
            'extract_text', 'generate_thumbnail', 'compress', 'convert',
            'analyze_content', 'detect_language', 'generate_summary',
            'extract_metadata', 'scan_virus'
        ]
        for op in v:
            if op not in allowed_operations:
                raise ValueError(f'Operation {op} is not allowed')
        return v

class FileProcessingResponse(BaseModel):
    """Schema for file processing response"""
    processing_id: str
    file_id: int
    status: ProcessingStatus
    operations: List[str]
    progress: float = Field(0, ge=0, le=100)
    
    # Results
    results: Optional[Dict[str, Any]] = None
    errors: Optional[List[str]] = None
    
    # Timing
    started_at: datetime
    completed_at: Optional[datetime] = None
    estimated_completion: Optional[datetime] = None
    
    class Config:
        use_enum_values = True

# File Sharing
class FileShareRequest(BaseModel):
    """Schema for file sharing request"""
    file_id: int
    share_type: str = Field(..., pattern=r'^(public|private|temporary)$')
    expires_at: Optional[datetime] = None
    password: Optional[str] = Field(None, min_length=6, max_length=50)
    download_limit: Optional[int] = Field(None, ge=1, le=1000)
    
    @validator('expires_at')
    def validate_expiry(cls, v):
        if v is not None and v <= datetime.utcnow():
            raise ValueError('Expiry date must be in the future')
        return v

class FileShareResponse(BaseModel):
    """Schema for file sharing response"""
    share_id: str
    file_id: int
    share_url: str
    share_type: str
    
    # Access control
    expires_at: Optional[datetime] = None
    download_limit: Optional[int] = None
    download_count: int = 0
    
    # Security
    requires_password: bool = False
    
    # Timestamps
    created_at: datetime
    last_accessed: Optional[datetime] = None
    
    class Config:
        from_attributes = True

# File Statistics
class FileStatsResponse(BaseModel):
    """Schema for file statistics"""
    total_files: int = 0
    total_size_bytes: int = 0
    
    # By type
    images: int = 0
    videos: int = 0
    audio: int = 0
    documents: int = 0
    archives: int = 0
    other: int = 0
    
    # By status
    completed_files: int = 0
    processing_files: int = 0
    failed_files: int = 0
    
    # Usage
    total_downloads: int = 0
    total_views: int = 0
    
    # Storage
    storage_used_mb: float = 0.0
    storage_limit_mb: Optional[float] = None
    storage_usage_percentage: Optional[float] = None
    
    # Time period
    period_start: datetime
    period_end: datetime
    
    class Config:
        from_attributes = True

# Bulk Operations
class FileBulkAction(BaseModel):
    """Schema for bulk file actions"""
    file_ids: List[int] = Field(..., min_items=1, max_items=100)
    action: str = Field(..., pattern=r'^(delete|tag|process|share|move)$')
    options: Optional[Dict[str, Any]] = Field(default_factory=dict)

class FileBulkResponse(BaseModel):
    """Schema for bulk file response"""
    success_count: int
    failed_count: int
    errors: List[Dict[str, Any]] = []
    processed_files: List[int] = []

# File Export
class FileExportRequest(BaseModel):
    """Schema for file export request"""
    format: str = Field('zip', pattern=r'^(zip|tar|json)$')
    filters: Optional[FileSearchRequest] = None
    include_metadata: bool = True
    include_thumbnails: bool = False
    
class FileExportResponse(BaseModel):
    """Schema for file export response"""
    export_id: str
    status: str = 'processing'
    download_url: Optional[str] = None
    expires_at: Optional[datetime] = None
    total_files: Optional[int] = None
    total_size_bytes: Optional[int] = None
    created_at: datetime

# Upload Session
class UploadSessionCreate(BaseModel):
    """Schema for creating upload session"""
    filename: str = Field(..., min_length=1, max_length=255)
    file_size: int = Field(..., gt=0)
    mime_type: str = Field(..., min_length=1, max_length=100)
    chunk_size: Optional[int] = Field(1024 * 1024, ge=1024, le=10 * 1024 * 1024)  # 1KB to 10MB
    
    @validator('file_size')
    def validate_file_size(cls, v):
        max_size = 100 * 1024 * 1024  # 100MB
        if v > max_size:
            raise ValueError(f'File size cannot exceed {max_size // (1024 * 1024)}MB')
        return v

class UploadSessionResponse(BaseModel):
    """Schema for upload session response"""
    session_id: str
    upload_url: str
    chunk_size: int
    total_chunks: int
    expires_at: datetime
    
class ChunkUploadRequest(BaseModel):
    """Schema for chunk upload request"""
    session_id: str
    chunk_number: int = Field(..., ge=0)
    chunk_hash: str = Field(..., min_length=32, max_length=64)
    is_last_chunk: bool = False

class ChunkUploadResponse(BaseModel):
    """Schema for chunk upload response"""
    session_id: str
    chunk_number: int
    uploaded_chunks: List[int]
    total_chunks: int
    upload_complete: bool = False
    file_id: Optional[int] = None

# File Conversion
class FileConversionRequest(BaseModel):
    """Schema for file conversion request"""
    file_id: int
    target_format: str = Field(..., min_length=1, max_length=10)
    options: Optional[Dict[str, Any]] = Field(default_factory=dict)
    
    @validator('target_format')
    def validate_target_format(cls, v):
        allowed_formats = [
            'pdf', 'docx', 'txt', 'html', 'jpg', 'png', 'webp',
            'mp4', 'webm', 'mp3', 'wav', 'ogg'
        ]
        if v.lower() not in allowed_formats:
            raise ValueError(f'Target format {v} is not supported')
        return v.lower()

class FileConversionResponse(BaseModel):
    """Schema for file conversion response"""
    conversion_id: str
    original_file_id: int
    target_format: str
    status: ProcessingStatus
    progress: float = Field(0, ge=0, le=100)
    
    # Result
    converted_file_id: Optional[int] = None
    download_url: Optional[str] = None
    
    # Timing
    started_at: datetime
    completed_at: Optional[datetime] = None
    
    # Error information
    error_message: Optional[str] = None
    
    class Config:
        use_enum_values = True

# File Analytics
class FileAnalytics(BaseModel):
    """Schema for file analytics"""
    period_start: datetime
    period_end: datetime
    
    # Upload metrics
    total_uploads: int
    successful_uploads: int
    failed_uploads: int
    total_size_uploaded_mb: float
    
    # Usage metrics
    total_downloads: int
    total_views: int
    unique_users: int
    
    # Popular files
    most_downloaded: List[Dict[str, Any]] = []
    most_viewed: List[Dict[str, Any]] = []
    
    # File type distribution
    uploads_by_type: Dict[str, int] = {}
    storage_by_type: Dict[str, float] = {}
    
    # Performance metrics
    avg_upload_time_seconds: Optional[float] = None
    avg_processing_time_seconds: Optional[float] = None
    
    class Config:
        from_attributes = True
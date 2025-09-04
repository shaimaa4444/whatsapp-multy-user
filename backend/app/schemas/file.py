#!/usr/bin/env python3
"""
File Schemas
Pydantic models for file operations
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field, validator
from enum import Enum


class FileType(str, Enum):
    """أنواع الملفات"""
    DOCUMENT = "document"
    IMAGE = "image"
    AUDIO = "audio"
    VIDEO = "video"
    ARCHIVE = "archive"
    PDF = "pdf"
    DOCX = "docx"
    DOC = "doc"
    TXT = "txt"
    XLS = "xls"
    XLSX = "xlsx"
    CSV = "csv"
    JSON = "json"
    OTHER = "other"


class FileStatus(str, Enum):
    """حالات الملف"""
    UPLOADING = "uploading"
    PROCESSING = "processing"
    READY = "ready"
    ERROR = "error"
    DELETED = "deleted"


class ProcessingStatus(str, Enum):
    """حالات المعالجة"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class FileResponse(BaseModel):
    """استجابة الملف"""
    id: int
    filename: str
    original_filename: str
    file_type: FileType
    file_size: int
    mime_type: str
    status: FileStatus
    processing_status: ProcessingStatus
    knowledge_base_id: Optional[int] = None
    is_indexed: bool = False
    chunk_count: int = 0
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class FileUploadResponse(BaseModel):
    """استجابة رفع الملف"""
    id: int
    filename: str
    file_size: int
    file_type: FileType
    status: FileStatus
    upload_url: Optional[str] = None
    message: str = "File uploaded successfully"
    
    class Config:
        from_attributes = True


class FileProcessingResponse(BaseModel):
    """استجابة معالجة الملف"""
    id: int
    filename: str
    processing_status: ProcessingStatus
    extracted_text: Optional[str] = None
    chunk_count: int = 0
    is_indexed: bool = False
    message: str
    
    class Config:
        from_attributes = True


class KnowledgeBaseResponse(BaseModel):
    """استجابة قاعدة المعرفة"""
    id: int
    name: str
    description: Optional[str] = None
    chunk_size: int = 1000
    chunk_overlap: int = 200
    embedding_model: str = "text-embedding-ada-002"
    similarity_threshold: str = "0.7"
    max_results: int = 5
    is_active: bool = True
    is_public: bool = False
    total_files: int = 0
    total_chunks: int = 0
    total_size_bytes: int = 0
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class FileStatsResponse(BaseModel):
    """إحصائيات الملفات"""
    total_files: int
    total_size: int
    files_by_type: Dict[str, int]
    files_by_status: Dict[str, int]
    
    class Config:
        from_attributes = True


class DocumentChunkResponse(BaseModel):
    """استجابة قطعة المستند"""
    id: int
    content: str
    chunk_index: int
    file_id: int
    knowledge_base_id: Optional[int] = None
    embedding: Optional[List[float]] = None
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


# Request Schemas
class KnowledgeBaseCreate(BaseModel):
    """إنشاء قاعدة معرفة"""
    name: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    chunk_size: int = Field(default=1000, ge=100, le=4000)
    chunk_overlap: int = Field(default=200, ge=0, le=1000)
    embedding_model: str = Field(default="text-embedding-ada-002")
    similarity_threshold: str = Field(default="0.7")
    max_results: int = Field(default=5, ge=1, le=50)
    is_public: bool = False


class KnowledgeBaseUpdate(BaseModel):
    """تحديث قاعدة معرفة"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    chunk_size: Optional[int] = Field(None, ge=100, le=4000)
    chunk_overlap: Optional[int] = Field(None, ge=0, le=1000)
    embedding_model: Optional[str] = None
    similarity_threshold: Optional[str] = None
    max_results: Optional[int] = Field(None, ge=1, le=50)
    is_active: Optional[bool] = None
    is_public: Optional[bool] = None


class FileList(BaseModel):
    """قائمة الملفات"""
    files: List[FileResponse]
    total: int
    page: int = 1
    per_page: int = 50
    
    class Config:
        from_attributes = True


class KnowledgeBaseList(BaseModel):
    """قائمة قواعد المعرفة"""
    knowledge_bases: List[KnowledgeBaseResponse]
    total: int
    page: int = 1
    per_page: int = 50
    
    class Config:
        from_attributes = True


class FileStats(BaseModel):
    """إحصائيات الملفات"""
    total_files: int
    total_size_mb: float
    files_by_type: Dict[FileType, int]
    files_by_status: Dict[FileStatus, int]
    recent_uploads: List[FileResponse]
    
    class Config:
        from_attributes = True
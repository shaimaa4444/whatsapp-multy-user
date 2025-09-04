#!/usr/bin/env python3
"""
File Service
Handles file upload, processing, storage, and text extraction
"""

import os
import uuid
import magic
import hashlib
from typing import List, Dict, Any, Optional, Union, BinaryIO
from datetime import datetime
from pathlib import Path
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc
from fastapi import UploadFile

# Document processing imports
import pdfplumber
from PIL import Image
import pytesseract
from docx import Document
import pandas as pd
import json
import csv
import io

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.file import File, FileStatus, FileType, FileKnowledgeBase
from app.models.user import User
from app.schemas.file import (
    FileResponse,
    FileUploadResponse,
    FileProcessingResponse,
    KnowledgeBaseResponse,
    FileStatsResponse
)

settings = get_settings()
logger = get_logger(__name__)


class FileService:
    """Service for handling file operations"""
    
    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db
        self.settings = settings
        self.logger = logger
        
        # Ensure upload directory exists
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        
        # Supported file types
        self.supported_types = {
            'application/pdf': FileType.PDF,
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': FileType.DOCX,
            'application/msword': FileType.DOC,
            'text/plain': FileType.TXT,
            'application/vnd.ms-excel': FileType.XLS,
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': FileType.XLSX,
            'text/csv': FileType.CSV,
            'application/json': FileType.JSON,
            'image/jpeg': FileType.IMAGE,
            'image/png': FileType.IMAGE,
            'image/gif': FileType.IMAGE,
            'image/bmp': FileType.IMAGE,
            'image/tiff': FileType.IMAGE,
            'audio/mpeg': FileType.AUDIO,
            'audio/wav': FileType.AUDIO,
            'audio/ogg': FileType.AUDIO,
            'audio/mp4': FileType.AUDIO,
            'video/mp4': FileType.VIDEO,
            'video/avi': FileType.VIDEO,
            'video/mov': FileType.VIDEO
        }
    
    async def upload_file(
        self,
        file: UploadFile,
        user_id: int,
        knowledge_base_id: Optional[int] = None,
        auto_process: bool = True
    ) -> FileUploadResponse:
        """Upload and store file"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Validate file
            await self._validate_file(file, user_id)
            
            # Generate unique filename
            file_id = str(uuid.uuid4())
            file_extension = Path(file.filename).suffix
            stored_filename = f"{file_id}{file_extension}"
            file_path = self.upload_dir / stored_filename
            
            # Save file to disk
            content = await file.read()
            with open(file_path, "wb") as f:
                f.write(content)
            
            # Detect file type
            mime_type = magic.from_buffer(content, mime=True)
            file_type = self.supported_types.get(mime_type, FileType.OTHER)
            
            # Calculate file hash
            file_hash = hashlib.sha256(content).hexdigest()
            
            # Create database record
            db_file = File(
                id=file_id,
                filename=file.filename,
                original_filename=file.filename,
                file_path=str(file_path),
                file_type=file_type,
                file_size=len(content),
                mime_type=mime_type,
                file_hash=file_hash,
                user_id=user_id,
                knowledge_base_id=knowledge_base_id,
                status=FileStatus.UPLOADED,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
            self.db.add(db_file)
            await self.db.commit()
            await self.db.refresh(db_file)
            
            # Auto-process if requested
            processing_result = None
            if auto_process and file_type in [FileType.PDF, FileType.DOCX, FileType.TXT, FileType.IMAGE]:
                try:
                    processing_result = await self.process_file(db_file.id, user_id)
                except Exception as e:
                    self.logger.warning(f"Auto-processing failed for file {db_file.id}: {str(e)}")
            
            return FileUploadResponse(
                file_id=db_file.id,
                filename=db_file.filename,
                file_type=db_file.file_type,
                file_size=db_file.file_size,
                status=db_file.status,
                upload_url=f"/api/v1/files/{db_file.id}/download",
                processing_result=processing_result,
                created_at=db_file.created_at
            )
            
        except Exception as e:
            self.logger.error(f"Error uploading file: {str(e)}")
            # Clean up file if it was saved
            if 'file_path' in locals() and file_path.exists():
                file_path.unlink()
            raise
    
    async def process_file(
        self,
        file_id: str,
        user_id: int
    ) -> FileProcessingResponse:
        """Process file to extract text and metadata"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Get file record
            file_record = await self._get_file_record(file_id, user_id)
            if not file_record:
                raise ValueError("File not found or access denied")
            
            # Update status to processing
            file_record.status = FileStatus.PROCESSING
            file_record.updated_at = datetime.utcnow()
            await self.db.commit()
            
            # Extract text based on file type
            extracted_text = await self.extract_text_from_file(
                file_path=file_record.file_path,
                file_type=file_record.file_type
            )
            
            # Extract metadata
            metadata = await self._extract_metadata(file_record)
            
            # Update file record
            file_record.extracted_text = extracted_text
            file_record.metadata = metadata
            file_record.status = FileStatus.PROCESSED
            file_record.processed_at = datetime.utcnow()
            file_record.updated_at = datetime.utcnow()
            
            await self.db.commit()
            
            return FileProcessingResponse(
                file_id=file_record.id,
                status=file_record.status,
                extracted_text=extracted_text[:1000] + "..." if len(extracted_text) > 1000 else extracted_text,
                text_length=len(extracted_text),
                metadata=metadata,
                processed_at=file_record.processed_at
            )
            
        except Exception as e:
            self.logger.error(f"Error processing file {file_id}: {str(e)}")
            
            # Update status to failed
            if 'file_record' in locals():
                file_record.status = FileStatus.FAILED
                file_record.error_message = str(e)
                file_record.updated_at = datetime.utcnow()
                await self.db.commit()
            
            raise
    
    async def extract_text_from_file(
        self,
        file_path: str,
        file_type: FileType
    ) -> str:
        """Extract text from file based on type"""
        try:
            if file_type == FileType.PDF:
                return await self._extract_text_from_pdf(file_path)
            elif file_type == FileType.DOCX:
                return await self._extract_text_from_docx(file_path)
            elif file_type == FileType.TXT:
                return await self._extract_text_from_txt(file_path)
            elif file_type == FileType.CSV:
                return await self._extract_text_from_csv(file_path)
            elif file_type == FileType.XLSX:
                return await self._extract_text_from_xlsx(file_path)
            elif file_type == FileType.JSON:
                return await self._extract_text_from_json(file_path)
            elif file_type == FileType.IMAGE:
                return await self._extract_text_from_image(file_path)
            else:
                return "Unsupported file type for text extraction"
                
        except Exception as e:
            self.logger.error(f"Error extracting text from {file_path}: {str(e)}")
            raise
    
    async def get_file(
        self,
        file_id: str,
        user_id: int
    ) -> Optional[FileResponse]:
        """Get file information"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            file_record = await self._get_file_record(file_id, user_id)
            if not file_record:
                return None
            
            return FileResponse(
                id=file_record.id,
                filename=file_record.filename,
                original_filename=file_record.original_filename,
                file_type=file_record.file_type,
                file_size=file_record.file_size,
                mime_type=file_record.mime_type,
                status=file_record.status,
                knowledge_base_id=file_record.knowledge_base_id,
                extracted_text=file_record.extracted_text,
                metadata=file_record.metadata,
                download_url=f"/api/v1/files/{file_record.id}/download",
                created_at=file_record.created_at,
                updated_at=file_record.updated_at,
                processed_at=file_record.processed_at
            )
            
        except Exception as e:
            self.logger.error(f"Error getting file {file_id}: {str(e)}")
            raise
    
    async def delete_file(
        self,
        file_id: str,
        user_id: int
    ) -> bool:
        """Delete file"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            file_record = await self._get_file_record(file_id, user_id)
            if not file_record:
                return False
            
            # Delete physical file
            file_path = Path(file_record.file_path)
            if file_path.exists():
                file_path.unlink()
            
            # Delete database record
            await self.db.delete(file_record)
            await self.db.commit()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error deleting file {file_id}: {str(e)}")
            raise
    
    async def get_user_files(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 50,
        file_type: Optional[FileType] = None,
        knowledge_base_id: Optional[int] = None
    ) -> List[FileResponse]:
        """Get user's files"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Build query
            conditions = [File.user_id == user_id]
            
            if file_type:
                conditions.append(File.file_type == file_type)
            
            if knowledge_base_id:
                conditions.append(File.knowledge_base_id == knowledge_base_id)
            
            stmt = (
                select(File)
                .where(and_(*conditions))
                .order_by(desc(File.created_at))
                .offset(skip)
                .limit(limit)
            )
            
            result = await self.db.execute(stmt)
            files = result.scalars().all()
            
            return [
                FileResponse(
                    id=file.id,
                    filename=file.filename,
                    original_filename=file.original_filename,
                    file_type=file.file_type,
                    file_size=file.file_size,
                    mime_type=file.mime_type,
                    status=file.status,
                    knowledge_base_id=file.knowledge_base_id,
                    download_url=f"/api/v1/files/{file.id}/download",
                    created_at=file.created_at,
                    updated_at=file.updated_at,
                    processed_at=file.processed_at
                )
                for file in files
            ]
            
        except Exception as e:
            self.logger.error(f"Error getting user files: {str(e)}")
            raise
    
    async def get_file_stats(
        self,
        user_id: int
    ) -> FileStatsResponse:
        """Get file statistics for user"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Total files
            total_files_stmt = select(func.count(File.id)).where(File.user_id == user_id)
            total_files_result = await self.db.execute(total_files_stmt)
            total_files = total_files_result.scalar() or 0
            
            # Total size
            total_size_stmt = select(func.sum(File.file_size)).where(File.user_id == user_id)
            total_size_result = await self.db.execute(total_size_stmt)
            total_size = total_size_result.scalar() or 0
            
            # Files by type
            files_by_type_stmt = (
                select(File.file_type, func.count(File.id))
                .where(File.user_id == user_id)
                .group_by(File.file_type)
            )
            files_by_type_result = await self.db.execute(files_by_type_stmt)
            files_by_type = dict(files_by_type_result.fetchall())
            
            # Files by status
            files_by_status_stmt = (
                select(File.status, func.count(File.id))
                .where(File.user_id == user_id)
                .group_by(File.status)
            )
            files_by_status_result = await self.db.execute(files_by_status_stmt)
            files_by_status = dict(files_by_status_result.fetchall())
            
            return FileStatsResponse(
                total_files=total_files,
                total_size=total_size,
                files_by_type=files_by_type,
                files_by_status=files_by_status,
                storage_used_percentage=(total_size / settings.MAX_FILE_SIZE_PER_USER) * 100 if settings.MAX_FILE_SIZE_PER_USER else 0
            )
            
        except Exception as e:
            self.logger.error(f"Error getting file stats: {str(e)}")
            raise
    
    # Private helper methods
    async def _validate_file(self, file: UploadFile, user_id: int):
        """Validate uploaded file"""
        # Check file size
        content = await file.read()
        await file.seek(0)  # Reset file pointer
        
        if len(content) > settings.MAX_FILE_SIZE:
            raise ValueError(f"File size exceeds maximum allowed size of {settings.MAX_FILE_SIZE} bytes")
        
        # Check file type
        mime_type = magic.from_buffer(content, mime=True)
        if mime_type not in self.supported_types:
            raise ValueError(f"Unsupported file type: {mime_type}")
        
        # Check user storage quota
        if self.db:
            user_total_size = await self._get_user_total_file_size(user_id)
            if user_total_size + len(content) > settings.MAX_FILE_SIZE_PER_USER:
                raise ValueError("User storage quota exceeded")
    
    async def _get_file_record(self, file_id: str, user_id: int) -> Optional[File]:
        """Get file record from database"""
        stmt = select(File).where(
            and_(
                File.id == file_id,
                File.user_id == user_id
            )
        )
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()
    
    async def _get_user_total_file_size(self, user_id: int) -> int:
        """Get total file size for user"""
        stmt = select(func.sum(File.file_size)).where(File.user_id == user_id)
        result = await self.db.execute(stmt)
        return result.scalar() or 0
    
    async def _extract_text_from_pdf(self, file_path: str) -> str:
        """Extract text from PDF file"""
        text = ""
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"
        return text.strip()
    
    async def _extract_text_from_docx(self, file_path: str) -> str:
        """Extract text from DOCX file"""
        doc = Document(file_path)
        text = ""
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
        return text.strip()
    
    async def _extract_text_from_txt(self, file_path: str) -> str:
        """Extract text from TXT file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    
    async def _extract_text_from_csv(self, file_path: str) -> str:
        """Extract text from CSV file"""
        df = pd.read_csv(file_path)
        return df.to_string()
    
    async def _extract_text_from_xlsx(self, file_path: str) -> str:
        """Extract text from XLSX file"""
        df = pd.read_excel(file_path)
        return df.to_string()
    
    async def _extract_text_from_json(self, file_path: str) -> str:
        """Extract text from JSON file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return json.dumps(data, ensure_ascii=False, indent=2)
    
    async def _extract_text_from_image(self, file_path: str) -> str:
        """Extract text from image using OCR"""
        try:
            image = Image.open(file_path)
            # Configure tesseract for Arabic
            custom_config = r'--oem 3 --psm 6 -l ara+eng'
            text = pytesseract.image_to_string(image, config=custom_config)
            return text.strip()
        except Exception as e:
            self.logger.warning(f"OCR failed for {file_path}: {str(e)}")
            return "OCR text extraction failed"
    
    async def _extract_metadata(self, file_record: File) -> Dict[str, Any]:
        """Extract metadata from file"""
        metadata = {
            "file_size": file_record.file_size,
            "mime_type": file_record.mime_type,
            "file_hash": file_record.file_hash,
            "created_at": file_record.created_at.isoformat(),
        }
        
        try:
            file_path = Path(file_record.file_path)
            stat = file_path.stat()
            
            metadata.update({
                "file_permissions": oct(stat.st_mode)[-3:],
                "last_modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            })
            
            # File type specific metadata
            if file_record.file_type == FileType.IMAGE:
                try:
                    with Image.open(file_path) as img:
                        metadata.update({
                            "image_width": img.width,
                            "image_height": img.height,
                            "image_format": img.format,
                            "image_mode": img.mode
                        })
                except Exception:
                    pass
            
            elif file_record.file_type == FileType.PDF:
                try:
                    with pdfplumber.open(file_path) as pdf:
                        metadata.update({
                            "pdf_pages": len(pdf.pages),
                            "pdf_metadata": pdf.metadata
                        })
                except Exception:
                    pass
            
        except Exception as e:
            self.logger.warning(f"Error extracting metadata for {file_record.id}: {str(e)}")
        
        return metadata
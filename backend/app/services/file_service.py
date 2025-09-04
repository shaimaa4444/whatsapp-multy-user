import asyncio
import logging
import os
import shutil
import hashlib
import mimetypes
from typing import List, Dict, Any, Optional, BinaryIO, Tuple
from datetime import datetime, timedelta
from pathlib import Path
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, func, desc
import aiofiles
from PIL import Image, ImageOps
import magic
from pydub import AudioSegment
import cv2
import numpy as np
from PyPDF2 import PdfReader
import docx
import openpyxl
import pandas as pd
from io import BytesIO
import zipfile
import tarfile

from ..core.config import settings
from ..models.file_upload import FileUpload, UploadSession, FileShare
from ..models.user import User
from ..schemas.file_upload import (
    FileUploadCreate, FileUploadUpdate, FileUploadResponse,
    FileUploadListResponse, FileSearchRequest, FileSearchResponse,
    FileProcessingRequest, FileProcessingResponse,
    FileShareRequest, FileShareResponse,
    FileStatsResponse, FileBulkAction, FileBulkResponse,
    FileExportRequest, FileExportResponse,
    UploadSessionCreate, UploadSessionResponse,
    ChunkUploadRequest, ChunkUploadResponse,
    FileConversionRequest, FileConversionResponse,
    FileAnalytics, FileType, FileStatus, ProcessingStatus
)

logger = logging.getLogger(__name__)

class FileService:
    def __init__(self):
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.temp_dir = Path(settings.TEMP_DIR)
        self.max_file_size = settings.MAX_FILE_SIZE
        self.allowed_extensions = settings.ALLOWED_FILE_EXTENSIONS
        self.chunk_size = 1024 * 1024  # 1MB chunks
        
        # Create directories if they don't exist
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.temp_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize file type detector
        self.magic = magic.Magic(mime=True)

    async def create_upload_session(
        self, 
        db: Session, 
        user_id: int, 
        session_data: UploadSessionCreate
    ) -> UploadSessionResponse:
        """Create a new upload session for chunked uploads"""
        try:
            # Validate file size
            if session_data.total_size > self.max_file_size:
                raise ValueError(f"File size exceeds maximum allowed size of {self.max_file_size} bytes")
            
            # Create session
            session = UploadSession(
                user_id=user_id,
                filename=session_data.filename,
                total_size=session_data.total_size,
                chunk_size=session_data.chunk_size or self.chunk_size,
                total_chunks=session_data.total_chunks,
                mime_type=session_data.mime_type,
                metadata=session_data.metadata or {}
            )
            
            db.add(session)
            db.commit()
            db.refresh(session)
            
            # Create temporary directory for chunks
            session_dir = self.temp_dir / f"session_{session.id}"
            session_dir.mkdir(exist_ok=True)
            
            return UploadSessionResponse(
                session_id=session.id,
                upload_url=f"/api/files/upload/chunk/{session.id}",
                expires_at=session.expires_at,
                chunk_size=session.chunk_size,
                total_chunks=session.total_chunks,
                uploaded_chunks=[],
                status="active"
            )
            
        except Exception as e:
            logger.error(f"Error creating upload session: {e}")
            raise

    async def upload_chunk(
        self, 
        db: Session, 
        user_id: int, 
        session_id: int, 
        request: ChunkUploadRequest,
        chunk_data: bytes
    ) -> ChunkUploadResponse:
        """Upload a file chunk"""
        try:
            # Get upload session
            session = db.query(UploadSession).filter(
                and_(
                    UploadSession.id == session_id,
                    UploadSession.user_id == user_id,
                    UploadSession.status == "active"
                )
            ).first()
            
            if not session:
                raise ValueError("Upload session not found or expired")
            
            # Check if session is expired
            if session.expires_at < datetime.utcnow():
                session.status = "expired"
                db.commit()
                raise ValueError("Upload session expired")
            
            # Validate chunk
            if request.chunk_index >= session.total_chunks:
                raise ValueError("Invalid chunk index")
            
            if len(chunk_data) > session.chunk_size:
                raise ValueError("Chunk size exceeds maximum")
            
            # Save chunk to temporary file
            session_dir = self.temp_dir / f"session_{session.id}"
            chunk_file = session_dir / f"chunk_{request.chunk_index}"
            
            async with aiofiles.open(chunk_file, 'wb') as f:
                await f.write(chunk_data)
            
            # Update session
            uploaded_chunks = session.uploaded_chunks or []
            if request.chunk_index not in uploaded_chunks:
                uploaded_chunks.append(request.chunk_index)
                session.uploaded_chunks = uploaded_chunks
                session.updated_at = datetime.utcnow()
                db.commit()
            
            # Check if all chunks are uploaded
            is_complete = len(uploaded_chunks) == session.total_chunks
            
            if is_complete:
                # Assemble file
                file_upload = await self._assemble_chunks(db, session)
                session.status = "completed"
                session.file_id = file_upload.id
                db.commit()
                
                return ChunkUploadResponse(
                    chunk_index=request.chunk_index,
                    uploaded=True,
                    session_complete=True,
                    file_id=file_upload.id,
                    next_chunk_index=None
                )
            else:
                # Find next missing chunk
                all_chunks = set(range(session.total_chunks))
                missing_chunks = all_chunks - set(uploaded_chunks)
                next_chunk = min(missing_chunks) if missing_chunks else None
                
                return ChunkUploadResponse(
                    chunk_index=request.chunk_index,
                    uploaded=True,
                    session_complete=False,
                    file_id=None,
                    next_chunk_index=next_chunk
                )
                
        except Exception as e:
            logger.error(f"Error uploading chunk: {e}")
            raise

    async def _assemble_chunks(self, db: Session, session: UploadSession) -> FileUpload:
        """Assemble uploaded chunks into final file"""
        try:
            session_dir = self.temp_dir / f"session_{session.id}"
            
            # Create final file path
            file_hash = hashlib.md5(f"{session.user_id}_{session.filename}_{datetime.utcnow().isoformat()}".encode()).hexdigest()
            file_extension = Path(session.filename).suffix
            final_filename = f"{file_hash}{file_extension}"
            final_path = self.upload_dir / str(session.user_id) / final_filename
            
            # Create user directory
            final_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Assemble chunks
            with open(final_path, 'wb') as final_file:
                for chunk_index in range(session.total_chunks):
                    chunk_file = session_dir / f"chunk_{chunk_index}"
                    if chunk_file.exists():
                        with open(chunk_file, 'rb') as chunk:
                            final_file.write(chunk.read())
            
            # Verify file size
            actual_size = final_path.stat().st_size
            if actual_size != session.total_size:
                raise ValueError(f"Assembled file size mismatch: expected {session.total_size}, got {actual_size}")
            
            # Detect file type and MIME type
            detected_mime = self.magic.from_file(str(final_path))
            file_type = self._detect_file_type(final_path, detected_mime)
            
            # Calculate file hash
            file_content_hash = await self._calculate_file_hash(final_path)
            
            # Create file upload record
            file_upload = FileUpload(
                user_id=session.user_id,
                filename=session.filename,
                original_filename=session.filename,
                file_path=str(final_path),
                file_size=actual_size,
                file_type=file_type,
                mime_type=detected_mime,
                file_hash=file_content_hash,
                status=FileStatus.UPLOADED,
                metadata=session.metadata or {}
            )
            
            db.add(file_upload)
            db.commit()
            db.refresh(file_upload)
            
            # Process file in background
            asyncio.create_task(self._process_file_background(db, file_upload.id))
            
            # Clean up chunks
            shutil.rmtree(session_dir, ignore_errors=True)
            
            return file_upload
            
        except Exception as e:
            logger.error(f"Error assembling chunks: {e}")
            raise

    async def upload_file(
        self, 
        db: Session, 
        user_id: int, 
        file_data: FileUploadCreate,
        file_content: bytes
    ) -> FileUploadResponse:
        """Upload a single file"""
        try:
            # Validate file size
            if len(file_content) > self.max_file_size:
                raise ValueError(f"File size exceeds maximum allowed size of {self.max_file_size} bytes")
            
            # Validate file extension
            file_extension = Path(file_data.filename).suffix.lower()
            if file_extension not in self.allowed_extensions:
                raise ValueError(f"File type {file_extension} not allowed")
            
            # Create file path
            file_hash = hashlib.md5(f"{user_id}_{file_data.filename}_{datetime.utcnow().isoformat()}".encode()).hexdigest()
            final_filename = f"{file_hash}{file_extension}"
            file_path = self.upload_dir / str(user_id) / final_filename
            
            # Create user directory
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save file
            async with aiofiles.open(file_path, 'wb') as f:
                await f.write(file_content)
            
            # Detect file type and MIME type
            detected_mime = self.magic.from_file(str(file_path))
            file_type = self._detect_file_type(file_path, detected_mime)
            
            # Calculate file hash
            file_content_hash = await self._calculate_file_hash(file_path)
            
            # Create file upload record
            file_upload = FileUpload(
                user_id=user_id,
                filename=file_data.filename,
                original_filename=file_data.filename,
                file_path=str(file_path),
                file_size=len(file_content),
                file_type=file_type,
                mime_type=detected_mime,
                file_hash=file_content_hash,
                status=FileStatus.UPLOADED,
                metadata=file_data.metadata or {}
            )
            
            db.add(file_upload)
            db.commit()
            db.refresh(file_upload)
            
            # Process file in background
            asyncio.create_task(self._process_file_background(db, file_upload.id))
            
            return await self._create_file_response(file_upload)
            
        except Exception as e:
            logger.error(f"Error uploading file: {e}")
            raise

    def _detect_file_type(self, file_path: Path, mime_type: str) -> FileType:
        """Detect file type based on extension and MIME type"""
        extension = file_path.suffix.lower()
        
        # Image files
        if extension in ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'] or mime_type.startswith('image/'):
            return FileType.IMAGE
        
        # Video files
        elif extension in ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.webm'] or mime_type.startswith('video/'):
            return FileType.VIDEO
        
        # Audio files
        elif extension in ['.mp3', '.wav', '.ogg', '.m4a', '.aac'] or mime_type.startswith('audio/'):
            return FileType.AUDIO
        
        # Document files
        elif extension in ['.pdf', '.doc', '.docx', '.txt', '.rtf']:
            return FileType.DOCUMENT
        
        # Spreadsheet files
        elif extension in ['.xls', '.xlsx', '.csv']:
            return FileType.SPREADSHEET
        
        # Archive files
        elif extension in ['.zip', '.rar', '.7z', '.tar', '.gz']:
            return FileType.ARCHIVE
        
        # Default to document
        else:
            return FileType.OTHER

    async def _calculate_file_hash(self, file_path: Path) -> str:
        """Calculate SHA-256 hash of file"""
        hash_sha256 = hashlib.sha256()
        async with aiofiles.open(file_path, 'rb') as f:
            while chunk := await f.read(8192):
                hash_sha256.update(chunk)
        return hash_sha256.hexdigest()

    async def _process_file_background(self, db: Session, file_id: int):
        """Process file in background"""
        try:
            # Get fresh session for background task
            from ..database import SessionLocal
            db = SessionLocal()
            
            file_upload = db.query(FileUpload).filter(FileUpload.id == file_id).first()
            if not file_upload:
                return
            
            # Update status
            file_upload.processing_status = ProcessingStatus.PROCESSING
            db.commit()
            
            # Process based on file type
            processing_result = await self._process_file_content(file_upload)
            
            # Update file record
            file_upload.processing_status = ProcessingStatus.COMPLETED
            file_upload.processing_result = processing_result
            file_upload.processed_at = datetime.utcnow()
            
            # Extract metadata based on file type
            metadata = await self._extract_metadata(file_upload)
            file_upload.ai_analysis = metadata.get('ai_analysis', {})
            file_upload.extracted_text = metadata.get('extracted_text')
            file_upload.thumbnail_path = metadata.get('thumbnail_path')
            
            db.commit()
            
        except Exception as e:
            logger.error(f"Error processing file {file_id}: {e}")
            
            # Update status on error
            file_upload.processing_status = ProcessingStatus.FAILED
            file_upload.error_message = str(e)
            db.commit()
        
        finally:
            db.close()

    async def _process_file_content(self, file_upload: FileUpload) -> Dict[str, Any]:
        """Process file content based on type"""
        try:
            file_path = Path(file_upload.file_path)
            result = {"processed": True, "details": {}}
            
            if file_upload.file_type == FileType.IMAGE:
                result["details"] = await self._process_image(file_path)
            elif file_upload.file_type == FileType.VIDEO:
                result["details"] = await self._process_video(file_path)
            elif file_upload.file_type == FileType.AUDIO:
                result["details"] = await self._process_audio(file_path)
            elif file_upload.file_type == FileType.DOCUMENT:
                result["details"] = await self._process_document(file_path)
            elif file_upload.file_type == FileType.SPREADSHEET:
                result["details"] = await self._process_spreadsheet(file_path)
            
            return result
            
        except Exception as e:
            logger.error(f"Error processing file content: {e}")
            return {"processed": False, "error": str(e)}

    async def _process_image(self, file_path: Path) -> Dict[str, Any]:
        """Process image file"""
        try:
            with Image.open(file_path) as img:
                # Get image info
                width, height = img.size
                format_name = img.format
                mode = img.mode
                
                # Create thumbnail
                thumbnail_path = await self._create_thumbnail(file_path, img)
                
                # Extract EXIF data
                exif_data = {}
                if hasattr(img, '_getexif') and img._getexif():
                    exif_data = dict(img._getexif())
                
                return {
                    "width": width,
                    "height": height,
                    "format": format_name,
                    "mode": mode,
                    "thumbnail_path": str(thumbnail_path) if thumbnail_path else None,
                    "exif_data": exif_data
                }
                
        except Exception as e:
            logger.error(f"Error processing image: {e}")
            return {"error": str(e)}

    async def _create_thumbnail(self, file_path: Path, img: Image.Image) -> Optional[Path]:
        """Create thumbnail for image"""
        try:
            thumbnail_size = (300, 300)
            thumbnail_path = file_path.parent / f"thumb_{file_path.name}"
            
            # Create thumbnail
            img_copy = img.copy()
            img_copy.thumbnail(thumbnail_size, Image.Resampling.LANCZOS)
            img_copy.save(thumbnail_path, optimize=True, quality=85)
            
            return thumbnail_path
            
        except Exception as e:
            logger.error(f"Error creating thumbnail: {e}")
            return None

    async def _process_video(self, file_path: Path) -> Dict[str, Any]:
        """Process video file"""
        try:
            cap = cv2.VideoCapture(str(file_path))
            
            # Get video properties
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            duration = frame_count / fps if fps > 0 else 0
            
            cap.release()
            
            return {
                "duration": duration,
                "fps": fps,
                "frame_count": frame_count,
                "width": width,
                "height": height,
                "resolution": f"{width}x{height}"
            }
            
        except Exception as e:
            logger.error(f"Error processing video: {e}")
            return {"error": str(e)}

    async def _process_audio(self, file_path: Path) -> Dict[str, Any]:
        """Process audio file"""
        try:
            audio = AudioSegment.from_file(str(file_path))
            
            return {
                "duration": len(audio) / 1000.0,  # Convert to seconds
                "channels": audio.channels,
                "sample_rate": audio.frame_rate,
                "bit_depth": audio.sample_width * 8,
                "format": file_path.suffix.lower()
            }
            
        except Exception as e:
            logger.error(f"Error processing audio: {e}")
            return {"error": str(e)}

    async def _process_document(self, file_path: Path) -> Dict[str, Any]:
        """Process document file"""
        try:
            extension = file_path.suffix.lower()
            
            if extension == '.pdf':
                return await self._process_pdf(file_path)
            elif extension in ['.doc', '.docx']:
                return await self._process_word(file_path)
            elif extension == '.txt':
                return await self._process_text(file_path)
            else:
                return {"error": "Unsupported document format"}
                
        except Exception as e:
            logger.error(f"Error processing document: {e}")
            return {"error": str(e)}

    async def _process_pdf(self, file_path: Path) -> Dict[str, Any]:
        """Process PDF file"""
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PdfReader(file)
                
                page_count = len(pdf_reader.pages)
                text_content = ""
                
                for page in pdf_reader.pages:
                    text_content += page.extract_text() + "\n"
                
                return {
                    "page_count": page_count,
                    "text_length": len(text_content),
                    "extracted_text": text_content[:5000]  # First 5000 characters
                }
                
        except Exception as e:
            logger.error(f"Error processing PDF: {e}")
            return {"error": str(e)}

    async def _process_word(self, file_path: Path) -> Dict[str, Any]:
        """Process Word document"""
        try:
            doc = docx.Document(file_path)
            
            text_content = ""
            paragraph_count = 0
            
            for paragraph in doc.paragraphs:
                text_content += paragraph.text + "\n"
                paragraph_count += 1
            
            return {
                "paragraph_count": paragraph_count,
                "text_length": len(text_content),
                "extracted_text": text_content[:5000]  # First 5000 characters
            }
            
        except Exception as e:
            logger.error(f"Error processing Word document: {e}")
            return {"error": str(e)}

    async def _process_text(self, file_path: Path) -> Dict[str, Any]:
        """Process text file"""
        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as file:
                content = await file.read()
                
                line_count = content.count('\n') + 1
                word_count = len(content.split())
                
                return {
                    "line_count": line_count,
                    "word_count": word_count,
                    "character_count": len(content),
                    "extracted_text": content[:5000]  # First 5000 characters
                }
                
        except Exception as e:
            logger.error(f"Error processing text file: {e}")
            return {"error": str(e)}

    async def _process_spreadsheet(self, file_path: Path) -> Dict[str, Any]:
        """Process spreadsheet file"""
        try:
            extension = file_path.suffix.lower()
            
            if extension == '.csv':
                df = pd.read_csv(file_path)
            elif extension in ['.xls', '.xlsx']:
                df = pd.read_excel(file_path)
            else:
                return {"error": "Unsupported spreadsheet format"}
            
            return {
                "row_count": len(df),
                "column_count": len(df.columns),
                "columns": list(df.columns),
                "data_types": df.dtypes.to_dict(),
                "sample_data": df.head().to_dict()
            }
            
        except Exception as e:
            logger.error(f"Error processing spreadsheet: {e}")
            return {"error": str(e)}

    async def _extract_metadata(self, file_upload: FileUpload) -> Dict[str, Any]:
        """Extract metadata from file"""
        try:
            file_path = Path(file_upload.file_path)
            metadata = {}
            
            # Basic file stats
            stat = file_path.stat()
            metadata['file_stats'] = {
                'size': stat.st_size,
                'created': datetime.fromtimestamp(stat.st_ctime).isoformat(),
                'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
            }
            
            # Extract text for AI analysis
            if file_upload.file_type in [FileType.DOCUMENT, FileType.SPREADSHEET]:
                processing_result = file_upload.processing_result or {}
                extracted_text = processing_result.get('details', {}).get('extracted_text', '')
                metadata['extracted_text'] = extracted_text
                
                # Simple AI analysis (can be enhanced with actual AI models)
                if extracted_text:
                    metadata['ai_analysis'] = {
                        'language': 'ar' if any(ord(char) > 127 for char in extracted_text[:100]) else 'en',
                        'word_count': len(extracted_text.split()),
                        'character_count': len(extracted_text),
                        'summary': extracted_text[:200] + '...' if len(extracted_text) > 200 else extracted_text
                    }
            
            return metadata
            
        except Exception as e:
            logger.error(f"Error extracting metadata: {e}")
            return {}

    async def get_file(
        self, 
        db: Session, 
        user_id: int, 
        file_id: int
    ) -> FileUploadResponse:
        """Get file details"""
        try:
            file_upload = db.query(FileUpload).filter(
                and_(
                    FileUpload.id == file_id,
                    FileUpload.user_id == user_id
                )
            ).first()
            
            if not file_upload:
                raise ValueError("File not found")
            
            return await self._create_file_response(file_upload)
            
        except Exception as e:
            logger.error(f"Error getting file: {e}")
            raise

    async def _create_file_response(self, file_upload: FileUpload) -> FileUploadResponse:
        """Create file upload response"""
        return FileUploadResponse(
            id=file_upload.id,
            user_id=file_upload.user_id,
            filename=file_upload.filename,
            original_filename=file_upload.original_filename,
            file_size=file_upload.file_size,
            file_type=file_upload.file_type,
            mime_type=file_upload.mime_type,
            file_hash=file_upload.file_hash,
            status=file_upload.status,
            processing_status=file_upload.processing_status,
            processing_result=file_upload.processing_result,
            ai_analysis=file_upload.ai_analysis,
            extracted_text=file_upload.extracted_text,
            thumbnail_path=file_upload.thumbnail_path,
            download_url=f"/api/files/{file_upload.id}/download",
            preview_url=f"/api/files/{file_upload.id}/preview" if file_upload.thumbnail_path else None,
            share_url=None,  # Will be set if file is shared
            tags=file_upload.tags,
            metadata=file_upload.metadata,
            virus_scan_result=file_upload.virus_scan_result,
            access_count=file_upload.access_count,
            last_accessed=file_upload.last_accessed,
            expires_at=file_upload.expires_at,
            is_public=file_upload.is_public,
            error_message=file_upload.error_message,
            created_at=file_upload.created_at,
            updated_at=file_upload.updated_at,
            processed_at=file_upload.processed_at
        )

    async def list_files(
        self, 
        db: Session, 
        user_id: int, 
        skip: int = 0, 
        limit: int = 50,
        file_type: Optional[FileType] = None,
        status: Optional[FileStatus] = None
    ) -> FileUploadListResponse:
        """List user files"""
        try:
            query = db.query(FileUpload).filter(FileUpload.user_id == user_id)
            
            if file_type:
                query = query.filter(FileUpload.file_type == file_type)
            
            if status:
                query = query.filter(FileUpload.status == status)
            
            total = query.count()
            files = query.order_by(desc(FileUpload.created_at)).offset(skip).limit(limit).all()
            
            file_responses = []
            for file_upload in files:
                file_response = await self._create_file_response(file_upload)
                file_responses.append(file_response)
            
            return FileUploadListResponse(
                files=file_responses,
                total=total,
                skip=skip,
                limit=limit,
                has_more=skip + limit < total
            )
            
        except Exception as e:
            logger.error(f"Error listing files: {e}")
            raise

    async def delete_file(
        self, 
        db: Session, 
        user_id: int, 
        file_id: int
    ) -> bool:
        """Delete file"""
        try:
            file_upload = db.query(FileUpload).filter(
                and_(
                    FileUpload.id == file_id,
                    FileUpload.user_id == user_id
                )
            ).first()
            
            if not file_upload:
                raise ValueError("File not found")
            
            # Delete physical file
            file_path = Path(file_upload.file_path)
            if file_path.exists():
                file_path.unlink()
            
            # Delete thumbnail if exists
            if file_upload.thumbnail_path:
                thumbnail_path = Path(file_upload.thumbnail_path)
                if thumbnail_path.exists():
                    thumbnail_path.unlink()
            
            # Delete database record
            db.delete(file_upload)
            db.commit()
            
            return True
            
        except Exception as e:
            logger.error(f"Error deleting file: {e}")
            raise

    def health_check(self) -> Dict[str, Any]:
        """Check file service health"""
        return {
            "status": "healthy",
            "upload_dir_exists": self.upload_dir.exists(),
            "temp_dir_exists": self.temp_dir.exists(),
            "upload_dir_writable": os.access(self.upload_dir, os.W_OK),
            "temp_dir_writable": os.access(self.temp_dir, os.W_OK)
        }

# Create global instance
file_service = FileService()
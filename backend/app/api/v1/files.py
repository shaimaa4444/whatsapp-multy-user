#!/usr/bin/env python3
"""
Files API endpoints
Handles file uploads, knowledge base management, and document processing
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
import io

from app.database import get_db
from app.core.security import get_current_active_user
from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.user import User
from app.models.file import File as FileModel, KnowledgeBase, FileType, FileStatus, ProcessingStatus
from app.schemas.file import (
    FileResponse,
    FileUploadResponse,
    KnowledgeBaseResponse,
    KnowledgeBaseCreate,
    KnowledgeBaseUpdate,
    FileList,
    KnowledgeBaseList,
    FileStats,
    DocumentChunkResponse
)
from app.services.file import FileService
from app.services.knowledge_base import KnowledgeBaseService
from app.services.document_processor import DocumentProcessorService

router = APIRouter()
settings = get_settings()
logger = get_logger(__name__)


@router.post("/upload", response_model=FileUploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    knowledge_base_id: Optional[int] = Form(None),
    description: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Upload a file for processing
    """
    try:
        file_service = FileService(db)
        
        # Validate file type
        if not file.filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File name is required"
            )
        
        # Check file size
        content = await file.read()
        if len(content) > settings.MAX_FILE_SIZE:
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File size exceeds maximum limit of {settings.MAX_FILE_SIZE} bytes"
            )
        
        # Reset file pointer
        await file.seek(0)
        
        # Validate knowledge base ownership if provided
        if knowledge_base_id:
            kb_service = KnowledgeBaseService(db)
            kb = await kb_service.get_knowledge_base_by_id(
                knowledge_base_id=knowledge_base_id,
                user_id=current_user.id
            )
            if not kb:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Knowledge base not found"
                )
        
        # Upload and process file
        uploaded_file = await file_service.upload_file(
            file=file,
            user_id=current_user.id,
            knowledge_base_id=knowledge_base_id,
            description=description
        )
        
        logger.info(f"File {uploaded_file.id} uploaded by user {current_user.id}")
        return uploaded_file
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading file for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload file"
        )


@router.get("/", response_model=FileList)
async def get_files(
    file_type: Optional[FileType] = Query(None, description="Filter by file type"),
    status_filter: Optional[FileStatus] = Query(None, description="Filter by file status"),
    knowledge_base_id: Optional[int] = Query(None, description="Filter by knowledge base"),
    search: Optional[str] = Query(None, description="Search by filename or description"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(10, ge=1, le=100, description="Number of records to return"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user's files
    """
    try:
        file_service = FileService(db)
        files = await file_service.get_user_files(
            user_id=current_user.id,
            file_type=file_type,
            status_filter=status_filter,
            knowledge_base_id=knowledge_base_id,
            search=search,
            skip=skip,
            limit=limit
        )
        
        logger.info(f"Retrieved {len(files.files)} files for user {current_user.id}")
        return files
        
    except Exception as e:
        logger.error(f"Error retrieving files for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve files"
        )


@router.get("/{file_id}", response_model=FileResponse)
async def get_file(
    file_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get specific file details
    """
    try:
        file_service = FileService(db)
        file = await file_service.get_file_by_id(
            file_id=file_id,
            user_id=current_user.id
        )
        
        if not file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        logger.info(f"Retrieved file {file_id} for user {current_user.id}")
        return file
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving file {file_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve file"
        )


@router.get("/{file_id}/download")
async def download_file(
    file_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Download file
    """
    try:
        file_service = FileService(db)
        
        # Verify file ownership
        file = await file_service.get_file_by_id(
            file_id=file_id,
            user_id=current_user.id
        )
        
        if not file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        # Get file content
        file_content = await file_service.get_file_content(file_id)
        
        if not file_content:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File content not found"
            )
        
        # Create streaming response
        file_stream = io.BytesIO(file_content)
        
        logger.info(f"Downloaded file {file_id} by user {current_user.id}")
        return StreamingResponse(
            io.BytesIO(file_content),
            media_type=file.mime_type or 'application/octet-stream',
            headers={"Content-Disposition": f"attachment; filename={file.filename}"}
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error downloading file {file_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to download file"
        )


@router.delete("/{file_id}")
async def delete_file(
    file_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete file
    """
    try:
        file_service = FileService(db)
        
        # Verify file ownership
        file = await file_service.get_file_by_id(
            file_id=file_id,
            user_id=current_user.id
        )
        
        if not file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        # Delete file
        success = await file_service.delete_file(file_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete file"
            )
        
        logger.info(f"Deleted file {file_id} by user {current_user.id}")
        return {"message": "File deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting file {file_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete file"
        )


@router.post("/{file_id}/process")
async def process_file(
    file_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Process file for knowledge extraction
    """
    try:
        file_service = FileService(db)
        processor_service = DocumentProcessorService(db)
        
        # Verify file ownership
        file = await file_service.get_file_by_id(
            file_id=file_id,
            user_id=current_user.id
        )
        
        if not file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        # Check if file is already processed
        if file.processing_status == ProcessingStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File is already processed"
            )
        
        # Start processing
        await processor_service.process_file(file_id)
        
        logger.info(f"Started processing file {file_id} for user {current_user.id}")
        return {"message": "File processing started"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing file {file_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process file"
        )


@router.get("/{file_id}/chunks", response_model=List[DocumentChunkResponse])
async def get_file_chunks(
    file_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get document chunks for a file
    """
    try:
        file_service = FileService(db)
        
        # Verify file ownership
        file = await file_service.get_file_by_id(
            file_id=file_id,
            user_id=current_user.id
        )
        
        if not file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="File not found"
            )
        
        # Get chunks
        chunks = await file_service.get_file_chunks(
            file_id=file_id,
            skip=skip,
            limit=limit
        )
        
        logger.info(f"Retrieved {len(chunks)} chunks for file {file_id}")
        return chunks
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving chunks for file {file_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve file chunks"
        )


# Knowledge Base endpoints
@router.post("/knowledge-bases", response_model=KnowledgeBaseResponse)
async def create_knowledge_base(
    kb_data: KnowledgeBaseCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new knowledge base
    """
    try:
        kb_service = KnowledgeBaseService(db)
        
        # Check if knowledge base with same name exists
        existing_kb = await kb_service.get_knowledge_base_by_name(
            name=kb_data.name,
            user_id=current_user.id
        )
        
        if existing_kb:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Knowledge base with this name already exists"
            )
        
        # Create knowledge base
        kb = await kb_service.create_knowledge_base(
            user_id=current_user.id,
            kb_data=kb_data
        )
        
        logger.info(f"Created knowledge base {kb.id} for user {current_user.id}")
        return kb
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating knowledge base for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create knowledge base"
        )


@router.get("/knowledge-bases", response_model=KnowledgeBaseList)
async def get_knowledge_bases(
    search: Optional[str] = Query(None, description="Search by name or description"),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user's knowledge bases
    """
    try:
        kb_service = KnowledgeBaseService(db)
        knowledge_bases = await kb_service.get_user_knowledge_bases(
            user_id=current_user.id,
            search=search,
            skip=skip,
            limit=limit
        )
        
        logger.info(f"Retrieved {len(knowledge_bases.knowledge_bases)} knowledge bases for user {current_user.id}")
        return knowledge_bases
        
    except Exception as e:
        logger.error(f"Error retrieving knowledge bases for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve knowledge bases"
        )


@router.get("/knowledge-bases/{kb_id}", response_model=KnowledgeBaseResponse)
async def get_knowledge_base(
    kb_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get specific knowledge base
    """
    try:
        kb_service = KnowledgeBaseService(db)
        kb = await kb_service.get_knowledge_base_by_id(
            knowledge_base_id=kb_id,
            user_id=current_user.id
        )
        
        if not kb:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Knowledge base not found"
            )
        
        logger.info(f"Retrieved knowledge base {kb_id} for user {current_user.id}")
        return kb
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving knowledge base {kb_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve knowledge base"
        )


@router.put("/knowledge-bases/{kb_id}", response_model=KnowledgeBaseResponse)
async def update_knowledge_base(
    kb_id: int,
    kb_update: KnowledgeBaseUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update knowledge base
    """
    try:
        kb_service = KnowledgeBaseService(db)
        
        # Verify ownership
        kb = await kb_service.get_knowledge_base_by_id(
            knowledge_base_id=kb_id,
            user_id=current_user.id
        )
        
        if not kb:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Knowledge base not found"
            )
        
        # Update knowledge base
        updated_kb = await kb_service.update_knowledge_base(
            knowledge_base_id=kb_id,
            kb_update=kb_update
        )
        
        logger.info(f"Updated knowledge base {kb_id} for user {current_user.id}")
        return updated_kb
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating knowledge base {kb_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update knowledge base"
        )


@router.delete("/knowledge-bases/{kb_id}")
async def delete_knowledge_base(
    kb_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Delete knowledge base
    """
    try:
        kb_service = KnowledgeBaseService(db)
        
        # Verify ownership
        kb = await kb_service.get_knowledge_base_by_id(
            knowledge_base_id=kb_id,
            user_id=current_user.id
        )
        
        if not kb:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Knowledge base not found"
            )
        
        # Delete knowledge base
        success = await kb_service.delete_knowledge_base(kb_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to delete knowledge base"
            )
        
        logger.info(f"Deleted knowledge base {kb_id} for user {current_user.id}")
        return {"message": "Knowledge base deleted successfully"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting knowledge base {kb_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete knowledge base"
        )


@router.get("/stats/overview", response_model=FileStats)
async def get_file_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get file statistics for user
    """
    try:
        file_service = FileService(db)
        stats = await file_service.get_user_file_stats(current_user.id)
        
        logger.info(f"Retrieved file stats for user {current_user.id}")
        return stats
        
    except Exception as e:
        logger.error(f"Error retrieving file stats for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve file statistics"
        )


# Admin endpoints
@router.get("/admin/all", response_model=FileList)
async def list_all_files(
    file_type: Optional[FileType] = Query(None),
    status_filter: Optional[FileStatus] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    List all files (admin only)
    """
    try:
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        file_service = FileService(db)
        files = await file_service.list_all_files(
            file_type=file_type,
            status_filter=status_filter,
            skip=skip,
            limit=limit
        )
        
        logger.info(f"Listed all files by admin {current_user.id}")
        return files
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing all files: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list files"
        )


@router.get("/admin/stats", response_model=FileStats)
async def get_admin_file_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get global file statistics (admin only)
    """
    try:
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        file_service = FileService(db)
        stats = await file_service.get_global_file_stats()
        
        logger.info(f"Retrieved global file stats by admin {current_user.id}")
        return stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving global file stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve global file statistics"
        )
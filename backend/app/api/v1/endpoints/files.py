#!/usr/bin/env python3
"""
File management endpoints
"""

from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File, Form
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import (
    get_db,
    get_current_active_user,
    get_current_superuser,
    get_logger,
    publish_event,
    EventType
    # cache_manager  # TODO: Implement cache manager
)
from app.models import User, FileUpload
from app.schemas.file_upload import (
    FileUploadCreate,
    FileUploadResponse,
    FileUploadListResponse,
    FileStatsResponse,
    FileSearchRequest,
    FileSearchResponse
)
from app.schemas.file import FileResponse
from app.services import (
    FileService,
    ConversationService
)
from app.core.exceptions import (
    FileNotFoundError,
    ValidationError,
    InsufficientPermissionsError
)

router = APIRouter()


@router.post("/upload", response_model=FileResponse, status_code=status.HTTP_201_CREATED)
async def upload_file(
    file: UploadFile = File(...),
    conversation_id: Optional[UUID] = Form(None),
    description: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> FileUpload:
    """
    Upload a file
    """
    try:
        # Validate file size (max 50MB)
        if file.size and file.size > 50 * 1024 * 1024:
            raise ValidationError("File size exceeds 50MB limit")
        
        # Validate file type
        allowed_types = [
            "image/jpeg", "image/png", "image/gif", "image/webp",
            "video/mp4", "video/avi", "video/mov",
            "audio/mp3", "audio/wav", "audio/ogg",
            "application/pdf", "application/msword",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "text/plain", "text/csv"
        ]
        
        if file.content_type not in allowed_types:
            raise ValidationError(f"File type {file.content_type} not allowed")
        
        # Verify conversation access if provided
        if conversation_id:
            conversation = await ConversationService.get_by_id(db, conversation_id)
            if not conversation or conversation.user_id != current_user.id:
                raise InsufficientPermissionsError("Access denied to conversation")
        
        # Upload file
        file_upload = await FileService.upload_file(
            db,
            file,
            user_id=current_user.id,
            conversation_id=conversation_id,
            description=description
        )
        
        # Publish file uploaded event
        await publish_event(
            EventType.FILE_UPLOADED,
            {
                "user_id": current_user.id,
                "file_id": file_upload.id,
                "file_name": file.filename,
                "file_size": file_upload.size,
                "file_type": file_upload.mime_type,
                "conversation_id": conversation_id
            },
            user_id=current_user.id
        )
        
        get_logger().info(f"File uploaded: {current_user.email} - {file.filename}")
        
        return file_upload
        
    except Exception as e:
        get_logger().error(f"Upload file error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/", response_model=FileUploadListResponse)
async def get_files(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    conversation_id: Optional[UUID] = Query(None),
    file_type: Optional[str] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get user files with filtering
    """
    try:
        files, total = await FileService.get_user_files(
            db,
            user_id=current_user.id,
            skip=skip,
            limit=limit,
            conversation_id=conversation_id,
            file_type=file_type,
            date_from=date_from,
            date_to=date_to
        )
        
        return {
            "files": files,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        get_logger().error(f"Get files error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve files"
        )


@router.get("/{file_id}", response_model=FileResponse)
async def get_file_info(
    file_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> FileUpload:
    """
    Get file information by ID
    """
    try:
        file_upload = await FileService.get_by_id(db, file_id)
        
        if not file_upload:
            raise FileNotFoundError("File not found")
        
        if file_upload.user_id != current_user.id:
            raise InsufficientPermissionsError("Access denied")
        
        return file_upload
        
    except Exception as e:
        get_logger().error(f"Get file info error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get("/{file_id}/download")
async def download_file(
    file_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> FileResponse:
    """
    Download file by ID
    """
    try:
        file_record = await FileService.get_by_id(db, file_id)
        
        if not file_record:
            raise FileNotFoundError("File not found")
        
        if file_record.user_id != current_user.id:
            raise InsufficientPermissionsError("Access denied")
        
        # Get file path
        file_path = await FileService.get_file_path(file_record)
        
        if not file_path.exists():
            raise FileNotFoundError("File not found on disk")
        
        # Update download count
        await FileService.increment_download_count(db, file_id)
        
        # Publish file downloaded event
        await publish_event(
            EventType.FILE_DOWNLOADED,
            {
                "user_id": current_user.id,
                "file_id": file_id,
                "file_name": file_record.original_name
            },
            user_id=current_user.id
        )
        
        get_logger().info(f"File downloaded: {current_user.email} - {file_record.original_name}")
        
        return FileResponse(
            path=str(file_path),
            filename=file_record.original_name,
            media_type=file_record.mime_type
        )
        
    except Exception as e:
        get_logger().error(f"Download file error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get("/{file_id}/stream")
async def stream_file(
    file_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> StreamingResponse:
    """
    Stream file for media playback
    """
    try:
        file_record = await FileService.get_by_id(db, file_id)
        
        if not file_record:
            raise FileNotFoundError("File not found")
        
        if file_record.user_id != current_user.id:
            raise InsufficientPermissionsError("Access denied")
        
        # Check if file is streamable
        streamable_types = ["video/", "audio/", "image/"]
        if not any(file_record.mime_type.startswith(t) for t in streamable_types):
            raise ValidationError("File type not streamable")
        
        # Get file stream
        file_stream = await FileService.get_file_stream(file_record)
        
        get_logger().info(f"File streamed: {current_user.email} - {file_record.original_name}")
        
        return StreamingResponse(
            file_stream,
            media_type=file_record.mime_type,
            headers={"Content-Disposition": f"inline; filename={file_record.original_name}"}
        )
        
    except Exception as e:
        get_logger().error(f"Stream file error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.put("/{file_id}", response_model=FileResponse)
async def update_file(
    file_id: UUID,
    description: Optional[str] = Form(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> FileUpload:
    """
    Update file metadata
    """
    try:
        file_upload = await FileService.get_by_id(db, file_id)
        
        if not file_upload:
            raise FileNotFoundError("File not found")
        
        if file_upload.user_id != current_user.id:
            raise InsufficientPermissionsError("Access denied")
        
        # Update file
        update_data = {}
        if description is not None:
            update_data["description"] = description
        
        if not update_data:
            raise ValidationError("No valid fields to update")
        
        updated_file = await FileService.update(db, file_id, update_data)
        
        get_logger().info(f"File updated: {current_user.email} - {file_id}")
        
        return updated_file
        
    except Exception as e:
        get_logger().error(f"Update file error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{file_id}")
async def delete_file(
    file_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete file
    """
    try:
        file_record = await FileService.get_by_id(db, file_id)
        
        if not file_record:
            raise FileNotFoundError("File not found")
        
        if file_record.user_id != current_user.id:
            raise InsufficientPermissionsError("Access denied")
        
        # Delete file
        await FileService.delete_file(db, file_id)
        
        # Publish file deleted event
        await publish_event(
            EventType.FILE_DELETED,
            {
                "user_id": current_user.id,
                "file_id": file_id,
                "file_name": file_record.original_name
            },
            user_id=current_user.id
        )
        
        get_logger().info(f"File deleted: {current_user.email} - {file_id}")
        
        return {"message": "File deleted successfully"}
        
    except Exception as e:
        get_logger().error(f"Delete file error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/search", response_model=FileSearchResponse)
async def search_files(
    search_data: FileSearchRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Search files
    """
    try:
        files, total = await FileService.search_files(
            db,
            user_id=current_user.id,
            query=search_data.query,
            file_type=search_data.file_type,
            conversation_id=search_data.conversation_id,
            date_from=search_data.date_from,
            date_to=search_data.date_to,
            skip=search_data.skip,
            limit=search_data.limit
        )
        
        return {
            "files": files,
            "total": total,
            "skip": search_data.skip,
            "limit": search_data.limit,
            "query": search_data.query
        }
        
    except Exception as e:
        get_logger().error(f"Search files error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search files"
        )


@router.get("/stats", response_model=FileStatsResponse)
async def get_file_stats(
    conversation_id: Optional[UUID] = Query(None),
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get file statistics
    """
    try:
        stats = await FileService.get_user_file_stats(
            db,
            user_id=current_user.id,
            conversation_id=conversation_id,
            date_from=date_from,
            date_to=date_to
        )
        
        return stats
        
    except Exception as e:
        get_logger().error(f"Get file stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve file statistics"
        )


@router.post("/bulk-delete")
async def bulk_delete_files(
    file_ids: List[UUID],
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete multiple files
    """
    try:
        if len(file_ids) > 50:
            raise ValidationError("Cannot delete more than 50 files at once")
        
        # Verify all files belong to user
        for file_id in file_ids:
            file_record = await FileService.get_by_id(db, file_id)
            if file_record and file_record.user_id != current_user.id:
                raise InsufficientPermissionsError(f"Access denied for file {file_id}")
        
        # Delete files
        deleted_count = await FileService.bulk_delete_files(db, file_ids, current_user.id)
        
        get_logger().info(f"Bulk delete files: {current_user.email} - {deleted_count} files")
        
        return {"message": f"{deleted_count} files deleted successfully"}
        
    except Exception as e:
        get_logger().error(f"Bulk delete files error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/cleanup")
async def cleanup_orphaned_files(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Clean up orphaned files (files without associated messages)
    """
    try:
        cleaned_count = await FileService.cleanup_orphaned_files(db, current_user.id)
        
        get_logger().info(f"File cleanup: {current_user.email} - {cleaned_count} files")
        
        return {"message": f"{cleaned_count} orphaned files cleaned up"}
        
    except Exception as e:
        get_logger().error(f"Cleanup files error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to cleanup files"
        )


# Admin endpoints
@router.get("/admin/all", response_model=FileUploadListResponse)
async def get_all_files(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    file_type: Optional[str] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get all files (Admin only)
    """
    try:
        files, total = await FileService.get_all_files(
            db,
            skip=skip,
            limit=limit,
            file_type=file_type
        )
        
        return {
            "files": files,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        get_logger().error(f"Get all files error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve files"
        )


@router.get("/admin/stats", response_model=FileStatsResponse)
async def get_admin_file_stats(
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get global file statistics (Admin only)
    """
    try:
        stats = await FileService.get_global_file_stats(
            db,
            date_from=date_from,
            date_to=date_to
        )
        
        return stats
        
    except Exception as e:
        get_logger().error(f"Get admin file stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve file statistics"
        )


@router.post("/admin/cleanup")
async def admin_cleanup_files(
    days_old: int = Query(30, ge=1),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Clean up old files (Admin only)
    """
    try:
        cleaned_count = await FileService.cleanup_old_files(db, days_old)
        
        get_logger().info(f"Admin file cleanup: {current_user.email} - {cleaned_count} files")
        
        return {"message": f"{cleaned_count} old files cleaned up"}
        
    except Exception as e:
        get_logger().error(f"Admin cleanup files error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to cleanup files"
        )
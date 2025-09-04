#!/usr/bin/env python3
"""
AI services endpoints
"""

from typing import List, Optional, Dict, Any, Union
from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Query, BackgroundTasks, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import (
    get_db,
    get_current_active_user,
    get_current_superuser,
    logger,
    publish_event,
    EventType,
    cache_manager
)
from app.models import User, Conversation, Message
from app.schemas import (
    AIResponseRequest,
    AIResponseResponse,
    AIModelResponse,
    AIModelList,
    AIPromptTemplate,
    AIPromptTemplateCreate,
    AIPromptTemplateUpdate,
    AIPromptTemplateList,
    AIStats,
    AIKnowledgeBase,
    AIKnowledgeBaseCreate,
    AIKnowledgeBaseUpdate,
    AIKnowledgeBaseList,
    AITrainingData,
    AIAnalyticsResponse
)
from app.services import (
    AIService,
    ConversationService,
    MessageService,
    FileService
)
from app.core.exceptions import (
    NotFoundError,
    ValidationError,
    PermissionError,
    AIServiceError
)

router = APIRouter()


@router.post("/generate-response", response_model=AIResponseResponse)
async def generate_ai_response(
    request: AIResponseRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Generate AI response for a message
    """
    try:
        # Validate conversation access
        conversation = await ConversationService.get_by_id(
            db, request.conversation_id, current_user.id
        )
        
        if not conversation:
            raise NotFoundError("Conversation not found")
        
        # Generate AI response
        response = await AIService.generate_response(
            db,
            conversation_id=request.conversation_id,
            message_content=request.message,
            user_id=current_user.id,
            model=request.model,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            context_messages=request.context_messages
        )
        
        # Save response as message if requested
        if request.save_as_message:
            background_tasks.add_task(
                MessageService.create_ai_message,
                db,
                conversation_id=request.conversation_id,
                content=response["content"],
                ai_model=response["model"],
                tokens_used=response["tokens_used"],
                user_id=current_user.id
            )
        
        # Publish AI response event
        await publish_event(
            EventType.AI_RESPONSE_GENERATED,
            {
                "user_id": current_user.id,
                "conversation_id": request.conversation_id,
                "model": response["model"],
                "tokens_used": response["tokens_used"],
                "response_time": response["response_time"]
            },
            user_id=current_user.id
        )
        
        logger.info(f"AI response generated: {current_user.email} - {response['model']}")
        
        return response
        
    except Exception as e:
        logger.error(f"Generate AI response error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/models", response_model=AIModelList)
async def get_ai_models(
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, Any]:
    """
    Get available AI models
    """
    try:
        models = await AIService.get_available_models(current_user.id)
        
        return {
            "models": models,
            "total": len(models)
        }
        
    except Exception as e:
        logger.error(f"Get AI models error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve AI models"
        )


@router.get("/models/{model_id}", response_model=AIModelResponse)
async def get_ai_model(
    model_id: str,
    current_user: User = Depends(get_current_active_user)
) -> Dict[str, Any]:
    """
    Get AI model details
    """
    try:
        model = await AIService.get_model_details(model_id, current_user.id)
        
        if not model:
            raise NotFoundError("AI model not found")
        
        return model
        
    except Exception as e:
        logger.error(f"Get AI model error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.get("/prompt-templates", response_model=AIPromptTemplateList)
async def get_prompt_templates(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    category: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get user prompt templates
    """
    try:
        templates, total = await AIService.get_prompt_templates(
            db,
            user_id=current_user.id,
            skip=skip,
            limit=limit,
            category=category,
            search=search
        )
        
        return {
            "templates": templates,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"Get prompt templates error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve prompt templates"
        )


@router.post("/prompt-templates", response_model=AIPromptTemplate, status_code=status.HTTP_201_CREATED)
async def create_prompt_template(
    template_data: AIPromptTemplateCreate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> AIPromptTemplate:
    """
    Create new prompt template
    """
    try:
        template = await AIService.create_prompt_template(
            db,
            user_id=current_user.id,
            name=template_data.name,
            content=template_data.content,
            category=template_data.category,
            variables=template_data.variables,
            description=template_data.description
        )
        
        logger.info(f"Prompt template created: {current_user.email} - {template.name}")
        
        return template
        
    except Exception as e:
        logger.error(f"Create prompt template error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/prompt-templates/{template_id}", response_model=AIPromptTemplate)
async def get_prompt_template(
    template_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> AIPromptTemplate:
    """
    Get prompt template by ID
    """
    try:
        template = await AIService.get_prompt_template_by_id(
            db, template_id, current_user.id
        )
        
        if not template:
            raise NotFoundError("Prompt template not found")
        
        return template
        
    except Exception as e:
        logger.error(f"Get prompt template error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.put("/prompt-templates/{template_id}", response_model=AIPromptTemplate)
async def update_prompt_template(
    template_id: UUID,
    template_data: AIPromptTemplateUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> AIPromptTemplate:
    """
    Update prompt template
    """
    try:
        template = await AIService.get_prompt_template_by_id(
            db, template_id, current_user.id
        )
        
        if not template:
            raise NotFoundError("Prompt template not found")
        
        updated_template = await AIService.update_prompt_template(
            db,
            template_id,
            template_data.dict(exclude_unset=True)
        )
        
        logger.info(f"Prompt template updated: {current_user.email} - {template_id}")
        
        return updated_template
        
    except Exception as e:
        logger.error(f"Update prompt template error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/prompt-templates/{template_id}")
async def delete_prompt_template(
    template_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete prompt template
    """
    try:
        template = await AIService.get_prompt_template_by_id(
            db, template_id, current_user.id
        )
        
        if not template:
            raise NotFoundError("Prompt template not found")
        
        await AIService.delete_prompt_template(db, template_id)
        
        logger.info(f"Prompt template deleted: {current_user.email} - {template_id}")
        
        return {"message": "Prompt template deleted successfully"}
        
    except Exception as e:
        logger.error(f"Delete prompt template error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/knowledge-bases", response_model=AIKnowledgeBaseList)
async def get_knowledge_bases(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    search: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get user knowledge bases
    """
    try:
        knowledge_bases, total = await AIService.get_knowledge_bases(
            db,
            user_id=current_user.id,
            skip=skip,
            limit=limit,
            search=search
        )
        
        return {
            "knowledge_bases": knowledge_bases,
            "total": total,
            "skip": skip,
            "limit": limit
        }
        
    except Exception as e:
        logger.error(f"Get knowledge bases error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve knowledge bases"
        )


@router.post("/knowledge-bases", response_model=AIKnowledgeBase, status_code=status.HTTP_201_CREATED)
async def create_knowledge_base(
    kb_data: AIKnowledgeBaseCreate,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> AIKnowledgeBase:
    """
    Create new knowledge base
    """
    try:
        knowledge_base = await AIService.create_knowledge_base(
            db,
            user_id=current_user.id,
            name=kb_data.name,
            description=kb_data.description,
            settings=kb_data.settings
        )
        
        # Initialize knowledge base in background
        background_tasks.add_task(
            AIService.initialize_knowledge_base,
            knowledge_base.id,
            current_user.id
        )
        
        logger.info(f"Knowledge base created: {current_user.email} - {knowledge_base.name}")
        
        return knowledge_base
        
    except Exception as e:
        logger.error(f"Create knowledge base error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/knowledge-bases/{kb_id}", response_model=AIKnowledgeBase)
async def get_knowledge_base(
    kb_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> AIKnowledgeBase:
    """
    Get knowledge base by ID
    """
    try:
        knowledge_base = await AIService.get_knowledge_base_by_id(
            db, kb_id, current_user.id
        )
        
        if not knowledge_base:
            raise NotFoundError("Knowledge base not found")
        
        return knowledge_base
        
    except Exception as e:
        logger.error(f"Get knowledge base error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )


@router.put("/knowledge-bases/{kb_id}", response_model=AIKnowledgeBase)
async def update_knowledge_base(
    kb_id: UUID,
    kb_data: AIKnowledgeBaseUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> AIKnowledgeBase:
    """
    Update knowledge base
    """
    try:
        knowledge_base = await AIService.get_knowledge_base_by_id(
            db, kb_id, current_user.id
        )
        
        if not knowledge_base:
            raise NotFoundError("Knowledge base not found")
        
        updated_kb = await AIService.update_knowledge_base(
            db,
            kb_id,
            kb_data.dict(exclude_unset=True)
        )
        
        logger.info(f"Knowledge base updated: {current_user.email} - {kb_id}")
        
        return updated_kb
        
    except Exception as e:
        logger.error(f"Update knowledge base error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/knowledge-bases/{kb_id}")
async def delete_knowledge_base(
    kb_id: UUID,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Delete knowledge base
    """
    try:
        knowledge_base = await AIService.get_knowledge_base_by_id(
            db, kb_id, current_user.id
        )
        
        if not knowledge_base:
            raise NotFoundError("Knowledge base not found")
        
        await AIService.delete_knowledge_base(db, kb_id)
        
        logger.info(f"Knowledge base deleted: {current_user.email} - {kb_id}")
        
        return {"message": "Knowledge base deleted successfully"}
        
    except Exception as e:
        logger.error(f"Delete knowledge base error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/knowledge-bases/{kb_id}/upload")
async def upload_to_knowledge_base(
    kb_id: UUID,
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Upload document to knowledge base
    """
    try:
        knowledge_base = await AIService.get_knowledge_base_by_id(
            db, kb_id, current_user.id
        )
        
        if not knowledge_base:
            raise NotFoundError("Knowledge base not found")
        
        # Validate file type
        allowed_types = ["text/plain", "application/pdf", "application/msword", 
                        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
        
        if file.content_type not in allowed_types:
            raise ValidationError("Unsupported file type")
        
        # Save file and process in background
        file_content = await file.read()
        
        background_tasks.add_task(
            AIService.process_knowledge_base_document,
            kb_id,
            file.filename,
            file_content,
            file.content_type,
            current_user.id
        )
        
        logger.info(f"Document uploaded to knowledge base: {current_user.email} - {file.filename}")
        
        return {"message": "Document uploaded and processing started"}
        
    except Exception as e:
        logger.error(f"Upload to knowledge base error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/knowledge-bases/{kb_id}/search")
async def search_knowledge_base(
    kb_id: UUID,
    query: str,
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Search in knowledge base
    """
    try:
        knowledge_base = await AIService.get_knowledge_base_by_id(
            db, kb_id, current_user.id
        )
        
        if not knowledge_base:
            raise NotFoundError("Knowledge base not found")
        
        results = await AIService.search_knowledge_base(
            kb_id,
            query,
            limit=limit
        )
        
        return {
            "query": query,
            "results": results,
            "total": len(results)
        }
        
    except Exception as e:
        logger.error(f"Search knowledge base error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search knowledge base"
        )


@router.post("/train")
async def train_ai_model(
    training_data: AITrainingData,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, str]:
    """
    Train AI model with custom data
    """
    try:
        # Start training in background
        background_tasks.add_task(
            AIService.train_custom_model,
            current_user.id,
            training_data.model_name,
            training_data.training_examples,
            training_data.settings
        )
        
        logger.info(f"AI model training started: {current_user.email} - {training_data.model_name}")
        
        return {"message": "Model training started"}
        
    except Exception as e:
        logger.error(f"Train AI model error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/analytics", response_model=AIAnalyticsResponse)
async def get_ai_analytics(
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    model: Optional[str] = Query(None),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get AI usage analytics
    """
    try:
        analytics = await AIService.get_user_analytics(
            db,
            user_id=current_user.id,
            date_from=date_from,
            date_to=date_to,
            model=model
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get AI analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve AI analytics"
        )


@router.get("/stats", response_model=AIStats)
async def get_ai_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get AI usage statistics
    """
    try:
        stats = await AIService.get_user_stats(
            db,
            user_id=current_user.id
        )
        
        return stats
        
    except Exception as e:
        logger.error(f"Get AI stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve AI statistics"
        )


# Admin endpoints
@router.get("/admin/analytics", response_model=AIAnalyticsResponse)
async def get_admin_ai_analytics(
    date_from: Optional[datetime] = Query(None),
    date_to: Optional[datetime] = Query(None),
    model: Optional[str] = Query(None),
    user_id: Optional[UUID] = Query(None),
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get global AI analytics (Admin only)
    """
    try:
        analytics = await AIService.get_global_analytics(
            db,
            date_from=date_from,
            date_to=date_to,
            model=model,
            user_id=user_id
        )
        
        return analytics
        
    except Exception as e:
        logger.error(f"Get admin AI analytics error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve AI analytics"
        )


@router.get("/admin/stats", response_model=AIStats)
async def get_admin_ai_stats(
    current_user: User = Depends(get_current_superuser),
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get global AI statistics (Admin only)
    """
    try:
        stats = await AIService.get_global_stats(db)
        
        return stats
        
    except Exception as e:
        logger.error(f"Get admin AI stats error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve AI statistics"
        )


@router.post("/admin/models/{model_id}/enable")
async def enable_ai_model(
    model_id: str,
    current_user: User = Depends(get_current_superuser)
) -> Dict[str, str]:
    """
    Enable AI model (Admin only)
    """
    try:
        await AIService.enable_model(model_id)
        
        logger.info(f"AI model enabled: {current_user.email} - {model_id}")
        
        return {"message": "AI model enabled successfully"}
        
    except Exception as e:
        logger.error(f"Enable AI model error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/admin/models/{model_id}/disable")
async def disable_ai_model(
    model_id: str,
    current_user: User = Depends(get_current_superuser)
) -> Dict[str, str]:
    """
    Disable AI model (Admin only)
    """
    try:
        await AIService.disable_model(model_id)
        
        logger.info(f"AI model disabled: {current_user.email} - {model_id}")
        
        return {"message": "AI model disabled successfully"}
        
    except Exception as e:
        logger.error(f"Disable AI model error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
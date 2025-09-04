#!/usr/bin/env python3
"""
AI API endpoints
Handles AI services, RAG, and knowledge base queries
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.core.security import get_current_active_user
from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.user import User
from app.schemas.ai import (
    AIQueryRequest,
    AIQueryResponse,
    RAGQueryRequest,
    RAGQueryResponse,
    EmbeddingRequest,
    EmbeddingResponse,
    AIModelResponse,
    AISettingsResponse,
    AISettingsUpdate,
    ConversationSummaryRequest,
    ConversationSummaryResponse,
    AIAnalyticsResponse
)
from app.services.ai import AIService
from app.services.rag import RAGService
from app.services.embedding import EmbeddingService
from app.services.conversation import ConversationService
from app.services.subscription import SubscriptionService

router = APIRouter()
settings = get_settings()
logger = get_logger(__name__)


@router.post("/query", response_model=AIQueryResponse)
async def ai_query(
    query_request: AIQueryRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Send query to AI model
    """
    try:
        # Check user subscription and AI usage limits
        subscription_service = SubscriptionService(db)
        can_use_ai = await subscription_service.check_ai_usage_limit(current_user.id)
        
        if not can_use_ai:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="AI usage limit exceeded for current subscription"
            )
        
        ai_service = AIService(db)
        
        # Process AI query
        response = await ai_service.process_query(
            query=query_request.query,
            user_id=current_user.id,
            conversation_id=query_request.conversation_id,
            model=query_request.model,
            temperature=query_request.temperature,
            max_tokens=query_request.max_tokens
        )
        
        # Record AI usage
        await subscription_service.record_ai_usage(current_user.id)
        
        logger.info(f"Processed AI query for user {current_user.id}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing AI query for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process AI query"
        )


@router.post("/rag-query", response_model=RAGQueryResponse)
async def rag_query(
    rag_request: RAGQueryRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Query knowledge base using RAG
    """
    try:
        # Check user subscription and RAG usage limits
        subscription_service = SubscriptionService(db)
        can_use_rag = await subscription_service.check_rag_usage_limit(current_user.id)
        
        if not can_use_rag:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="RAG usage limit exceeded for current subscription"
            )
        
        rag_service = RAGService(db)
        
        # Verify knowledge base ownership
        if rag_request.knowledge_base_id:
            from app.services.knowledge_base import KnowledgeBaseService
            kb_service = KnowledgeBaseService(db)
            kb = await kb_service.get_knowledge_base_by_id(
                knowledge_base_id=rag_request.knowledge_base_id,
                user_id=current_user.id
            )
            if not kb:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Knowledge base not found"
                )
        
        # Process RAG query
        response = await rag_service.query_knowledge_base(
            query=rag_request.query,
            user_id=current_user.id,
            knowledge_base_id=rag_request.knowledge_base_id,
            top_k=rag_request.top_k,
            similarity_threshold=rag_request.similarity_threshold,
            include_metadata=rag_request.include_metadata
        )
        
        # Record RAG usage
        await subscription_service.record_rag_usage(current_user.id)
        
        logger.info(f"Processed RAG query for user {current_user.id}")
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error processing RAG query for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process RAG query"
        )


@router.post("/embeddings", response_model=EmbeddingResponse)
async def create_embeddings(
    embedding_request: EmbeddingRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create embeddings for text
    """
    try:
        # Check user subscription
        subscription_service = SubscriptionService(db)
        can_use_embeddings = await subscription_service.check_embedding_usage_limit(current_user.id)
        
        if not can_use_embeddings:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Embedding usage limit exceeded for current subscription"
            )
        
        embedding_service = EmbeddingService()
        
        # Create embeddings
        embeddings = await embedding_service.create_embeddings(
            texts=embedding_request.texts,
            model=embedding_request.model
        )
        
        # Record embedding usage
        await subscription_service.record_embedding_usage(
            user_id=current_user.id,
            token_count=sum(len(text.split()) for text in embedding_request.texts)
        )
        
        logger.info(f"Created embeddings for {len(embedding_request.texts)} texts for user {current_user.id}")
        return EmbeddingResponse(
            embeddings=embeddings,
            model=embedding_request.model,
            usage={
                "total_tokens": sum(len(text.split()) for text in embedding_request.texts)
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating embeddings for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create embeddings"
        )


@router.post("/summarize-conversation", response_model=ConversationSummaryResponse)
async def summarize_conversation(
    summary_request: ConversationSummaryRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Summarize conversation using AI
    """
    try:
        # Check user subscription
        subscription_service = SubscriptionService(db)
        can_use_ai = await subscription_service.check_ai_usage_limit(current_user.id)
        
        if not can_use_ai:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="AI usage limit exceeded for current subscription"
            )
        
        conversation_service = ConversationService(db)
        ai_service = AIService(db)
        
        # Verify conversation ownership
        conversation = await conversation_service.get_conversation_by_id(
            conversation_id=summary_request.conversation_id,
            user_id=current_user.id
        )
        
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found"
            )
        
        # Get conversation messages
        messages = await conversation_service.get_conversation_messages(
            conversation_id=summary_request.conversation_id,
            limit=summary_request.message_limit or 100
        )
        
        # Generate summary
        summary = await ai_service.summarize_conversation(
            messages=messages.messages,
            summary_type=summary_request.summary_type,
            language=summary_request.language
        )
        
        # Record AI usage
        await subscription_service.record_ai_usage(current_user.id)
        
        logger.info(f"Generated conversation summary for conversation {summary_request.conversation_id}")
        return ConversationSummaryResponse(
            conversation_id=summary_request.conversation_id,
            summary=summary,
            summary_type=summary_request.summary_type,
            message_count=len(messages.messages),
            generated_at=None  # Will be set by the response model
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error summarizing conversation {summary_request.conversation_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to summarize conversation"
        )


@router.get("/models", response_model=List[AIModelResponse])
async def get_available_models(
    current_user: User = Depends(get_current_active_user)
):
    """
    Get available AI models
    """
    try:
        ai_service = AIService()
        models = await ai_service.get_available_models()
        
        logger.info(f"Retrieved available AI models for user {current_user.id}")
        return models
        
    except Exception as e:
        logger.error(f"Error retrieving AI models: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve AI models"
        )


@router.get("/settings", response_model=AISettingsResponse)
async def get_ai_settings(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get user's AI settings
    """
    try:
        ai_service = AIService(db)
        settings = await ai_service.get_user_ai_settings(current_user.id)
        
        logger.info(f"Retrieved AI settings for user {current_user.id}")
        return settings
        
    except Exception as e:
        logger.error(f"Error retrieving AI settings for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve AI settings"
        )


@router.put("/settings", response_model=AISettingsResponse)
async def update_ai_settings(
    settings_update: AISettingsUpdate,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update user's AI settings
    """
    try:
        ai_service = AIService(db)
        updated_settings = await ai_service.update_user_ai_settings(
            user_id=current_user.id,
            settings_update=settings_update
        )
        
        logger.info(f"Updated AI settings for user {current_user.id}")
        return updated_settings
        
    except Exception as e:
        logger.error(f"Error updating AI settings for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update AI settings"
        )


@router.get("/analytics", response_model=AIAnalyticsResponse)
async def get_ai_analytics(
    days: int = Query(30, ge=1, le=365, description="Number of days to analyze"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get AI usage analytics
    """
    try:
        ai_service = AIService(db)
        analytics = await ai_service.get_user_ai_analytics(
            user_id=current_user.id,
            days=days
        )
        
        logger.info(f"Retrieved AI analytics for user {current_user.id}")
        return analytics
        
    except Exception as e:
        logger.error(f"Error retrieving AI analytics for user {current_user.id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve AI analytics"
        )


@router.post("/knowledge-base/{kb_id}/reindex")
async def reindex_knowledge_base(
    kb_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Reindex knowledge base
    """
    try:
        # Verify knowledge base ownership
        from app.services.knowledge_base import KnowledgeBaseService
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
        
        rag_service = RAGService(db)
        await rag_service.reindex_knowledge_base(kb_id)
        
        logger.info(f"Started reindexing knowledge base {kb_id} for user {current_user.id}")
        return {"message": "Knowledge base reindexing started"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error reindexing knowledge base {kb_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reindex knowledge base"
        )


@router.post("/knowledge-base/{kb_id}/search")
async def search_knowledge_base(
    kb_id: int,
    query: str = Query(..., description="Search query"),
    top_k: int = Query(5, ge=1, le=50, description="Number of results to return"),
    similarity_threshold: float = Query(0.7, ge=0.0, le=1.0, description="Similarity threshold"),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Search knowledge base
    """
    try:
        # Verify knowledge base ownership
        from app.services.knowledge_base import KnowledgeBaseService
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
        
        rag_service = RAGService(db)
        results = await rag_service.search_knowledge_base(
            knowledge_base_id=kb_id,
            query=query,
            top_k=top_k,
            similarity_threshold=similarity_threshold
        )
        
        logger.info(f"Searched knowledge base {kb_id} for user {current_user.id}")
        return {
            "query": query,
            "results": results,
            "total_results": len(results)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error searching knowledge base {kb_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to search knowledge base"
        )


@router.post("/test-connection")
async def test_ai_connection(
    current_user: User = Depends(get_current_active_user)
):
    """
    Test AI service connection
    """
    try:
        ai_service = AIService()
        connection_status = await ai_service.test_connection()
        
        logger.info(f"Tested AI connection for user {current_user.id}")
        return connection_status
        
    except Exception as e:
        logger.error(f"Error testing AI connection: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to test AI connection"
        )


# Admin endpoints
@router.get("/admin/usage-stats")
async def get_global_ai_usage_stats(
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get global AI usage statistics (admin only)
    """
    try:
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        ai_service = AIService(db)
        stats = await ai_service.get_global_ai_usage_stats(days)
        
        logger.info(f"Retrieved global AI usage stats by admin {current_user.id}")
        return stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving global AI usage stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve global AI usage statistics"
        )


@router.post("/admin/reset-usage/{user_id}")
async def reset_user_ai_usage(
    user_id: int,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Reset user's AI usage (admin only)
    """
    try:
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        subscription_service = SubscriptionService(db)
        await subscription_service.reset_user_ai_usage(user_id)
        
        logger.info(f"Reset AI usage for user {user_id} by admin {current_user.id}")
        return {"message": f"AI usage reset for user {user_id}"}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resetting AI usage for user {user_id}: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to reset user AI usage"
        )


@router.get("/admin/model-performance")
async def get_model_performance_stats(
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get AI model performance statistics (admin only)
    """
    try:
        if not current_user.is_superuser:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not enough permissions"
            )
        
        ai_service = AIService(db)
        performance_stats = await ai_service.get_model_performance_stats()
        
        logger.info(f"Retrieved model performance stats by admin {current_user.id}")
        return performance_stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving model performance stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve model performance statistics"
        )
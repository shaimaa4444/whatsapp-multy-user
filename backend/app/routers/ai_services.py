from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
import logging
from datetime import datetime

from ..database import get_db
from ..models.user import User
from ..models.conversation import Conversation
from ..models.message import Message
from ..models.file_upload import FileUpload
from ..schemas.ai_services import (
    AIAnalysisRequest, AIAnalysisResponse, ChatCompletionRequest, ChatCompletionResponse,
    RAGQueryRequest, RAGQueryResponse, KnowledgeBaseCreate, KnowledgeBaseResponse,
    KnowledgeBaseUpdate, DocumentProcessRequest, DocumentProcessResponse,
    AIModelResponse, AISettingsUpdate, AISettingsResponse, AIUsageResponse,
    SentimentAnalysisRequest, SentimentAnalysisResponse, LanguageDetectionRequest,
    LanguageDetectionResponse, TextSummaryRequest, TextSummaryResponse,
    IntentClassificationRequest, IntentClassificationResponse, EntityExtractionRequest,
    EntityExtractionResponse, AITrainingRequest, AITrainingResponse,
    ConversationAnalysisRequest, ConversationAnalysisResponse, AIInsightsResponse,
    AutoResponseRequest, AutoResponseResponse, AIRecommendationResponse
)
from ..core.security import get_current_active_user, require_scope
from ..services.ai_services import AIService
from ..services.rag_engine import RAGEngine
from ..services.file_upload import FileUploadService

router = APIRouter(prefix="/ai", tags=["ai-services"])
logger = logging.getLogger(__name__)

# Initialize services
ai_service = AIService()
rag_engine = RAGEngine()
file_service = FileUploadService()

# AI Models and Configuration
@router.get("/models", response_model=List[AIModelResponse])
async def get_available_models(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get available AI models"""
    try:
        models = ai_service.get_available_models()
        return models
    except Exception as e:
        logger.error(f"Error fetching AI models: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch AI models"
        )

@router.get("/settings", response_model=AISettingsResponse)
async def get_ai_settings(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user's AI settings"""
    try:
        settings = ai_service.get_user_ai_settings(db, current_user.id)
        return settings
    except Exception as e:
        logger.error(f"Error fetching AI settings: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch AI settings"
        )

@router.put("/settings", response_model=AISettingsResponse)
async def update_ai_settings(
    settings_data: AISettingsUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update user's AI settings"""
    try:
        settings = ai_service.update_user_ai_settings(
            db, current_user.id, settings_data
        )
        return settings
    except Exception as e:
        logger.error(f"Error updating AI settings: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update AI settings"
        )

# Chat Completion
@router.post("/chat/completions", response_model=ChatCompletionResponse)
async def create_chat_completion(
    request: ChatCompletionRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create chat completion using AI model"""
    try:
        # Check user's AI usage limits
        usage_check = ai_service.check_usage_limits(db, current_user.id)
        if not usage_check["allowed"]:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=usage_check["message"]
            )
        
        # Generate completion
        response = await ai_service.create_chat_completion(
            db, current_user.id, request
        )
        
        # Update usage statistics
        ai_service.update_usage_stats(
            db, current_user.id, "chat_completion", response.usage
        )
        
        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating chat completion: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create chat completion"
        )

# Text Analysis
@router.post("/analyze/text", response_model=AIAnalysisResponse)
async def analyze_text(
    request: AIAnalysisRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Analyze text using AI"""
    try:
        analysis = await ai_service.analyze_text(
            db, current_user.id, request
        )
        return analysis
    except Exception as e:
        logger.error(f"Error analyzing text: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to analyze text"
        )

@router.post("/analyze/sentiment", response_model=SentimentAnalysisResponse)
async def analyze_sentiment(
    request: SentimentAnalysisRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Analyze sentiment of text"""
    try:
        sentiment = await ai_service.analyze_sentiment(
            db, current_user.id, request.text, request.language
        )
        return sentiment
    except Exception as e:
        logger.error(f"Error analyzing sentiment: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to analyze sentiment"
        )

@router.post("/analyze/language", response_model=LanguageDetectionResponse)
async def detect_language(
    request: LanguageDetectionRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Detect language of text"""
    try:
        language = await ai_service.detect_language(
            db, current_user.id, request.text
        )
        return language
    except Exception as e:
        logger.error(f"Error detecting language: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to detect language"
        )

@router.post("/analyze/intent", response_model=IntentClassificationResponse)
async def classify_intent(
    request: IntentClassificationRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Classify intent of text"""
    try:
        intent = await ai_service.classify_intent(
            db, current_user.id, request
        )
        return intent
    except Exception as e:
        logger.error(f"Error classifying intent: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to classify intent"
        )

@router.post("/analyze/entities", response_model=EntityExtractionResponse)
async def extract_entities(
    request: EntityExtractionRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Extract entities from text"""
    try:
        entities = await ai_service.extract_entities(
            db, current_user.id, request
        )
        return entities
    except Exception as e:
        logger.error(f"Error extracting entities: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to extract entities"
        )

@router.post("/summarize", response_model=TextSummaryResponse)
async def summarize_text(
    request: TextSummaryRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Summarize text"""
    try:
        summary = await ai_service.summarize_text(
            db, current_user.id, request
        )
        return summary
    except Exception as e:
        logger.error(f"Error summarizing text: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to summarize text"
        )

# Conversation Analysis
@router.post("/analyze/conversation", response_model=ConversationAnalysisResponse)
async def analyze_conversation(
    request: ConversationAnalysisRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Analyze entire conversation"""
    try:
        # Start analysis
        analysis = await ai_service.analyze_conversation(
            db, current_user.id, request
        )
        
        # Process insights in background
        background_tasks.add_task(
            ai_service.generate_conversation_insights,
            current_user.id, request.conversation_id
        )
        
        return analysis
    except Exception as e:
        logger.error(f"Error analyzing conversation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to analyze conversation"
        )

@router.get("/conversations/{conversation_id}/insights", response_model=AIInsightsResponse)
async def get_conversation_insights(
    conversation_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get AI insights for conversation"""
    try:
        insights = ai_service.get_conversation_insights(
            db, current_user.id, conversation_id
        )
        return insights
    except Exception as e:
        logger.error(f"Error fetching conversation insights: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch conversation insights"
        )

# Auto Response
@router.post("/auto-response", response_model=AutoResponseResponse)
async def generate_auto_response(
    request: AutoResponseRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Generate automatic response suggestion"""
    try:
        response = await ai_service.generate_auto_response(
            db, current_user.id, request
        )
        return response
    except Exception as e:
        logger.error(f"Error generating auto response: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate auto response"
        )

@router.get("/recommendations", response_model=List[AIRecommendationResponse])
async def get_ai_recommendations(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    conversation_id: Optional[int] = None,
    limit: int = 5
):
    """Get AI recommendations for user"""
    try:
        recommendations = ai_service.get_recommendations(
            db, current_user.id, conversation_id=conversation_id, limit=limit
        )
        return recommendations
    except Exception as e:
        logger.error(f"Error fetching recommendations: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch recommendations"
        )

# RAG (Retrieval-Augmented Generation)
@router.post("/rag/query", response_model=RAGQueryResponse)
async def query_knowledge_base(
    request: RAGQueryRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Query knowledge base using RAG"""
    try:
        response = await rag_engine.query(
            db, current_user.id, request
        )
        return response
    except Exception as e:
        logger.error(f"Error querying knowledge base: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to query knowledge base"
        )

# Knowledge Base Management
@router.get("/knowledge-base", response_model=List[KnowledgeBaseResponse])
async def get_knowledge_bases(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get user's knowledge bases"""
    try:
        knowledge_bases = rag_engine.get_user_knowledge_bases(
            db, current_user.id
        )
        return knowledge_bases
    except Exception as e:
        logger.error(f"Error fetching knowledge bases: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch knowledge bases"
        )

@router.post("/knowledge-base", response_model=KnowledgeBaseResponse)
async def create_knowledge_base(
    kb_data: KnowledgeBaseCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Create new knowledge base"""
    try:
        knowledge_base = rag_engine.create_knowledge_base(
            db, current_user.id, kb_data
        )
        return knowledge_base
    except Exception as e:
        logger.error(f"Error creating knowledge base: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create knowledge base"
        )

@router.get("/knowledge-base/{kb_id}", response_model=KnowledgeBaseResponse)
async def get_knowledge_base(
    kb_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get specific knowledge base"""
    try:
        knowledge_base = rag_engine.get_knowledge_base(
            db, current_user.id, kb_id
        )
        if not knowledge_base:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Knowledge base not found"
            )
        return knowledge_base
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching knowledge base: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch knowledge base"
        )

@router.put("/knowledge-base/{kb_id}", response_model=KnowledgeBaseResponse)
async def update_knowledge_base(
    kb_id: int,
    kb_data: KnowledgeBaseUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Update knowledge base"""
    try:
        knowledge_base = rag_engine.update_knowledge_base(
            db, current_user.id, kb_id, kb_data
        )
        if not knowledge_base:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Knowledge base not found"
            )
        return knowledge_base
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating knowledge base: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update knowledge base"
        )

@router.delete("/knowledge-base/{kb_id}")
async def delete_knowledge_base(
    kb_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Delete knowledge base"""
    try:
        success = rag_engine.delete_knowledge_base(
            db, current_user.id, kb_id
        )
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Knowledge base not found"
            )
        return {"message": "Knowledge base deleted successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting knowledge base: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete knowledge base"
        )

# Document Processing
@router.post("/documents/process", response_model=DocumentProcessResponse)
async def process_document(
    request: DocumentProcessRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Process document for knowledge base"""
    try:
        # Start processing
        process_result = rag_engine.start_document_processing(
            db, current_user.id, request
        )
        
        # Process in background
        background_tasks.add_task(
            rag_engine.process_document_async,
            current_user.id, request
        )
        
        return process_result
    except Exception as e:
        logger.error(f"Error processing document: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process document"
        )

@router.post("/documents/upload")
async def upload_document_for_processing(
    file: UploadFile = File(...),
    knowledge_base_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Upload and process document for knowledge base"""
    try:
        # Upload file
        uploaded_file = await file_service.upload_file(
            db, current_user.id, file
        )
        
        # Process for knowledge base
        background_tasks.add_task(
            rag_engine.process_uploaded_document,
            current_user.id, uploaded_file.id, knowledge_base_id
        )
        
        return {
            "file_id": uploaded_file.id,
            "status": "processing",
            "message": "Document uploaded and processing started"
        }
    except Exception as e:
        logger.error(f"Error uploading document: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload document"
        )

# AI Training
@router.post("/training/start", response_model=AITrainingResponse)
async def start_ai_training(
    request: AITrainingRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Start AI model training"""
    try:
        # Check if user has permission for training
        if not ai_service.can_train_model(db, current_user.id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions for AI training"
            )
        
        # Start training
        training_result = ai_service.start_training(
            db, current_user.id, request
        )
        
        # Process training in background
        background_tasks.add_task(
            ai_service.process_training_async,
            current_user.id, request
        )
        
        return training_result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error starting AI training: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start AI training"
        )

@router.get("/training/{training_id}/status")
async def get_training_status(
    training_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """Get AI training status"""
    try:
        status_info = ai_service.get_training_status(
            db, current_user.id, training_id
        )
        return status_info
    except Exception as e:
        logger.error(f"Error fetching training status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch training status"
        )

# Usage Statistics
@router.get("/usage", response_model=AIUsageResponse)
async def get_ai_usage(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
    period_days: int = 30
):
    """Get AI usage statistics"""
    try:
        usage = ai_service.get_usage_statistics(
            db, current_user.id, period_days=period_days
        )
        return usage
    except Exception as e:
        logger.error(f"Error fetching AI usage: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch AI usage statistics"
        )

# Health Check
@router.get("/health")
async def ai_health_check():
    """Check AI services health"""
    try:
        health_status = {
            "ai_service": ai_service.health_check(),
            "rag_engine": rag_engine.health_check(),
            "timestamp": datetime.utcnow().isoformat()
        }
        return health_status
    except Exception as e:
        logger.error(f"Error checking AI health: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to check AI services health"
        )

# Admin endpoints
@router.get("/admin/models", response_model=List[AIModelResponse])
async def get_all_models(
    current_user: User = Depends(require_scope("admin")),
    db: Session = Depends(get_db)
):
    """Get all AI models (admin only)"""
    try:
        models = ai_service.get_all_models(db)
        return models
    except Exception as e:
        logger.error(f"Error fetching all models: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch all models"
        )

@router.get("/admin/usage-stats")
async def get_global_usage_stats(
    current_user: User = Depends(require_scope("admin")),
    db: Session = Depends(get_db),
    period_days: int = 30
):
    """Get global AI usage statistics (admin only)"""
    try:
        stats = ai_service.get_global_usage_stats(db, period_days=period_days)
        return stats
    except Exception as e:
        logger.error(f"Error fetching global usage stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch global usage statistics"
        )

@router.post("/admin/models/{model_id}/enable")
async def enable_model(
    model_id: str,
    current_user: User = Depends(require_scope("admin")),
    db: Session = Depends(get_db)
):
    """Enable AI model (admin only)"""
    try:
        success = ai_service.enable_model(db, model_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Model not found"
            )
        return {"message": "Model enabled successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error enabling model: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to enable model"
        )

@router.post("/admin/models/{model_id}/disable")
async def disable_model(
    model_id: str,
    current_user: User = Depends(require_scope("admin")),
    db: Session = Depends(get_db)
):
    """Disable AI model (admin only)"""
    try:
        success = ai_service.disable_model(db, model_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Model not found"
            )
        return {"message": "Model disabled successfully"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error disabling model: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to disable model"
        )
#!/usr/bin/env python3
"""
AI Service
Handles AI model interactions, query processing, and analytics
"""

import asyncio
import json
import time
from typing import List, Dict, Any, Optional, Union
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc

from app.core.config import get_settings
from app.core.logging import get_logger
from app.models.message import Message, MessageType, MessageDirection
from app.models.user import User
from app.schemas.ai import (
    AIQueryResponse,
    AIModelResponse,
    AISettingsResponse,
    AISettingsUpdate,
    AIAnalyticsResponse,
    AIUsageStats,
    ModelPerformanceStats,
    GlobalAIUsageStats,
    AIModel,
    SummaryType
)
from app.core.clients import openai_client, anthropic_client, gemini_client

settings = get_settings()
logger = get_logger(__name__)


class AIService:
    """AI service for handling AI model interactions"""
    
    def __init__(self, db: Optional[AsyncSession] = None):
        self.db = db
        self.settings = settings
        self.logger = logger
        
        # Initialize AI clients
        self.openai_client = openai_client if settings.OPENAI_API_KEY else None
        self.claude_client = anthropic_client if settings.ANTHROPIC_API_KEY else None
        self.gemini_client = gemini_client if settings.GOOGLE_API_KEY else None
        self.local_llm_client = None  # Not available in core.clients
        
        # Model routing
        self.model_clients = {
            AIModel.GPT_3_5_TURBO: self.openai_client,
            AIModel.GPT_4: self.openai_client,
            AIModel.GPT_4_TURBO: self.openai_client,
            AIModel.CLAUDE_3_HAIKU: self.claude_client,
            AIModel.CLAUDE_3_SONNET: self.claude_client,
            AIModel.CLAUDE_3_OPUS: self.claude_client,
            AIModel.GEMINI_PRO: self.gemini_client,
            AIModel.LLAMA_2_70B: self.local_llm_client,
        }
    
    async def process_query(
        self,
        query: str,
        user_id: int,
        conversation_id: Optional[int] = None,
        model: AIModel = AIModel.GPT_3_5_TURBO,
        temperature: float = 0.7,
        max_tokens: int = 1000,
        system_prompt: Optional[str] = None
    ) -> AIQueryResponse:
        """Process AI query"""
        start_time = time.time()
        
        try:
            # Get AI client for the specified model
            client = self.model_clients.get(model)
            if not client:
                raise ValueError(f"Model {model} is not available")
            
            # Get conversation context if provided
            context_messages = []
            if conversation_id and self.db:
                context_messages = await self._get_conversation_context(conversation_id, user_id)
            
            # Get user AI settings
            user_settings = await self._get_user_ai_settings(user_id) if self.db else {}
            
            # Prepare system prompt
            final_system_prompt = system_prompt or user_settings.get('custom_system_prompt') or self._get_default_system_prompt()
            
            # Prepare messages for AI
            messages = self._prepare_messages(
                query=query,
                context_messages=context_messages,
                system_prompt=final_system_prompt
            )
            
            # Call AI model
            response = await client.chat_completion(
                messages=messages,
                model=model.value,
                temperature=temperature,
                max_tokens=max_tokens
            )
            
            processing_time = time.time() - start_time
            
            # Log AI usage
            if self.db:
                await self._log_ai_usage(
                    user_id=user_id,
                    model=model.value,
                    tokens_used=response.get('usage', {}).get('total_tokens', 0),
                    processing_time=processing_time,
                    conversation_id=conversation_id
                )
            
            return AIQueryResponse(
                response=response['content'],
                model=model.value,
                conversation_id=conversation_id,
                tokens_used=response.get('usage', {}).get('total_tokens', 0),
                processing_time=processing_time,
                metadata={
                    'temperature': temperature,
                    'max_tokens': max_tokens,
                    'system_prompt_used': bool(final_system_prompt)
                }
            )
            
        except Exception as e:
            self.logger.error(f"Error processing AI query: {str(e)}")
            raise
    
    async def summarize_conversation(
        self,
        messages: List[Message],
        summary_type: SummaryType = SummaryType.BRIEF,
        language: str = "ar"
    ) -> str:
        """Summarize conversation messages"""
        try:
            if not messages:
                return "لا توجد رسائل للتلخيص"
            
            # Prepare conversation text
            conversation_text = self._format_messages_for_summary(messages)
            
            # Prepare summary prompt based on type and language
            summary_prompt = self._get_summary_prompt(summary_type, language)
            
            # Use default model for summarization
            client = self.openai_client or self.claude_client or self.gemini_client
            if not client:
                raise ValueError("No AI client available for summarization")
            
            messages_for_ai = [
                {"role": "system", "content": summary_prompt},
                {"role": "user", "content": conversation_text}
            ]
            
            response = await client.chat_completion(
                messages=messages_for_ai,
                model=AIModel.GPT_3_5_TURBO.value,
                temperature=0.3,
                max_tokens=500
            )
            
            return response['content']
            
        except Exception as e:
            self.logger.error(f"Error summarizing conversation: {str(e)}")
            raise
    
    async def get_available_models(self) -> List[AIModelResponse]:
        """Get list of available AI models"""
        models = []
        
        # OpenAI models
        if self.openai_client:
            models.extend([
                AIModelResponse(
                    id="gpt-3.5-turbo",
                    name="GPT-3.5 Turbo",
                    description="Fast and efficient model for most tasks",
                    max_tokens=4096,
                    cost_per_1k_tokens=0.002,
                    supports_streaming=True,
                    supports_function_calling=True,
                    languages=["ar", "en", "fr", "es"],
                    provider="OpenAI",
                    is_available=True
                ),
                AIModelResponse(
                    id="gpt-4",
                    name="GPT-4",
                    description="Most capable model for complex tasks",
                    max_tokens=8192,
                    cost_per_1k_tokens=0.03,
                    supports_streaming=True,
                    supports_function_calling=True,
                    languages=["ar", "en", "fr", "es"],
                    provider="OpenAI",
                    is_available=True
                )
            ])
        
        # Claude models
        if self.claude_client:
            models.extend([
                AIModelResponse(
                    id="claude-3-haiku",
                    name="Claude 3 Haiku",
                    description="Fast and cost-effective model",
                    max_tokens=4096,
                    cost_per_1k_tokens=0.0008,
                    supports_streaming=True,
                    supports_function_calling=False,
                    languages=["ar", "en", "fr", "es"],
                    provider="Anthropic",
                    is_available=True
                ),
                AIModelResponse(
                    id="claude-3-sonnet",
                    name="Claude 3 Sonnet",
                    description="Balanced performance and cost",
                    max_tokens=4096,
                    cost_per_1k_tokens=0.015,
                    supports_streaming=True,
                    supports_function_calling=False,
                    languages=["ar", "en", "fr", "es"],
                    provider="Anthropic",
                    is_available=True
                )
            ])
        
        # Gemini models
        if self.gemini_client:
            models.append(
                AIModelResponse(
                    id="gemini-pro",
                    name="Gemini Pro",
                    description="Google's advanced language model",
                    max_tokens=2048,
                    cost_per_1k_tokens=0.001,
                    supports_streaming=True,
                    supports_function_calling=True,
                    languages=["ar", "en", "fr", "es"],
                    provider="Google",
                    is_available=True
                )
            )
        
        return models
    
    async def get_user_ai_settings(self, user_id: int) -> AISettingsResponse:
        """Get user's AI settings"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Get user settings from database
            # This would typically involve a UserAISettings model
            # For now, return default settings
            return AISettingsResponse(
                default_model=AIModel.GPT_3_5_TURBO,
                default_temperature=0.7,
                default_max_tokens=1000,
                auto_summarize=True,
                language_preference="ar",
                custom_system_prompt=None,
                rag_enabled=True,
                default_knowledge_base_id=None,
                embedding_model="text-embedding-ada-002",
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            
        except Exception as e:
            self.logger.error(f"Error getting user AI settings: {str(e)}")
            raise
    
    async def update_user_ai_settings(
        self,
        user_id: int,
        settings_update: AISettingsUpdate
    ) -> AISettingsResponse:
        """Update user's AI settings"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Update user settings in database
            # This would typically involve updating a UserAISettings model
            # For now, return updated settings
            
            # Get current settings
            current_settings = await self.get_user_ai_settings(user_id)
            
            # Update with new values
            update_data = settings_update.dict(exclude_unset=True)
            for field, value in update_data.items():
                setattr(current_settings, field, value)
            
            current_settings.updated_at = datetime.utcnow()
            
            return current_settings
            
        except Exception as e:
            self.logger.error(f"Error updating user AI settings: {str(e)}")
            raise
    
    async def get_user_ai_analytics(
        self,
        user_id: int,
        days: int = 30
    ) -> AIAnalyticsResponse:
        """Get user's AI usage analytics"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # Calculate date range
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)
            
            # This would typically query AI usage logs
            # For now, return mock data
            ai_usage = AIUsageStats(
                total_queries=150,
                total_tokens=45000,
                total_cost=2.25,
                avg_response_time=1.2,
                most_used_model="gpt-3.5-turbo",
                queries_by_model={
                    "gpt-3.5-turbo": 120,
                    "gpt-4": 20,
                    "claude-3-haiku": 10
                },
                daily_usage=[]
            )
            
            rag_usage = {
                "total_queries": 50,
                "total_documents_retrieved": 200,
                "avg_similarity_score": 0.85,
                "knowledge_bases_used": 3
            }
            
            return AIAnalyticsResponse(
                period_days=days,
                ai_usage=ai_usage,
                rag_usage=rag_usage,
                embedding_usage={"total_embeddings": 1000, "total_tokens": 50000},
                cost_breakdown={"ai_queries": 2.25, "embeddings": 0.50, "rag": 0.75},
                usage_trends={"daily_queries": [5, 8, 12, 15, 10]}
            )
            
        except Exception as e:
            self.logger.error(f"Error getting user AI analytics: {str(e)}")
            raise
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test AI service connections"""
        results = {}
        
        # Test OpenAI
        if self.openai_client:
            try:
                start_time = time.time()
                await self.openai_client.test_connection()
                response_time = time.time() - start_time
                results["openai"] = {
                    "status": "connected",
                    "response_time": response_time,
                    "models_available": True
                }
            except Exception as e:
                results["openai"] = {
                    "status": "error",
                    "error": str(e),
                    "models_available": False
                }
        
        # Test Claude
        if self.claude_client:
            try:
                start_time = time.time()
                await self.claude_client.test_connection()
                response_time = time.time() - start_time
                results["claude"] = {
                    "status": "connected",
                    "response_time": response_time,
                    "models_available": True
                }
            except Exception as e:
                results["claude"] = {
                    "status": "error",
                    "error": str(e),
                    "models_available": False
                }
        
        # Test Gemini
        if self.gemini_client:
            try:
                start_time = time.time()
                await self.gemini_client.test_connection()
                response_time = time.time() - start_time
                results["gemini"] = {
                    "status": "connected",
                    "response_time": response_time,
                    "models_available": True
                }
            except Exception as e:
                results["gemini"] = {
                    "status": "error",
                    "error": str(e),
                    "models_available": False
                }
        
        return results
    
    async def get_global_ai_usage_stats(self, days: int = 30) -> GlobalAIUsageStats:
        """Get global AI usage statistics (admin only)"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # This would typically query usage logs across all users
            # For now, return mock data
            return GlobalAIUsageStats(
                total_users=1250,
                active_users_24h=89,
                total_queries=15000,
                total_tokens=4500000,
                total_cost=225.50,
                avg_queries_per_user=12.0,
                model_usage_distribution={
                    "gpt-3.5-turbo": 8000,
                    "gpt-4": 3000,
                    "claude-3-haiku": 2500,
                    "claude-3-sonnet": 1000,
                    "gemini-pro": 500
                },
                daily_usage_trend=[],
                top_users_by_usage=[],
                cost_by_model={
                    "gpt-3.5-turbo": 120.00,
                    "gpt-4": 75.50,
                    "claude-3-haiku": 20.00,
                    "claude-3-sonnet": 8.00,
                    "gemini-pro": 2.00
                }
            )
            
        except Exception as e:
            self.logger.error(f"Error getting global AI usage stats: {str(e)}")
            raise
    
    async def get_model_performance_stats(self) -> List[ModelPerformanceStats]:
        """Get model performance statistics"""
        if not self.db:
            raise ValueError("Database session required")
        
        try:
            # This would typically query performance metrics
            # For now, return mock data
            return [
                ModelPerformanceStats(
                    model_id="gpt-3.5-turbo",
                    total_requests=8000,
                    successful_requests=7950,
                    failed_requests=50,
                    avg_response_time=1.2,
                    avg_tokens_per_request=300,
                    total_cost=120.00,
                    uptime_percentage=99.4,
                    last_24h_requests=320,
                    error_rate=0.6
                ),
                ModelPerformanceStats(
                    model_id="gpt-4",
                    total_requests=3000,
                    successful_requests=2980,
                    failed_requests=20,
                    avg_response_time=2.5,
                    avg_tokens_per_request=450,
                    total_cost=75.50,
                    uptime_percentage=99.3,
                    last_24h_requests=120,
                    error_rate=0.7
                )
            ]
            
        except Exception as e:
            self.logger.error(f"Error getting model performance stats: {str(e)}")
            raise
    
    # Private helper methods
    async def _get_conversation_context(
        self,
        conversation_id: int,
        user_id: int,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get recent messages from conversation for context"""
        try:
            stmt = (
                select(Message)
                .where(
                    and_(
                        Message.conversation_id == conversation_id,
                        Message.conversation.has(user_id=user_id)
                    )
                )
                .order_by(desc(Message.created_at))
                .limit(limit)
            )
            
            result = await self.db.execute(stmt)
            messages = result.scalars().all()
            
            # Convert to context format
            context = []
            for msg in reversed(messages):  # Reverse to get chronological order
                role = "user" if msg.direction == MessageDirection.INCOMING else "assistant"
                context.append({
                    "role": role,
                    "content": msg.content
                })
            
            return context
            
        except Exception as e:
            self.logger.error(f"Error getting conversation context: {str(e)}")
            return []
    
    async def _get_user_ai_settings(self, user_id: int) -> Dict[str, Any]:
        """Get user AI settings from database"""
        try:
            # This would typically query a UserAISettings table
            # For now, return default settings
            return {
                "custom_system_prompt": None,
                "default_model": "gpt-3.5-turbo",
                "default_temperature": 0.7,
                "language_preference": "ar"
            }
            
        except Exception as e:
            self.logger.error(f"Error getting user AI settings: {str(e)}")
            return {}
    
    def _get_default_system_prompt(self) -> str:
        """Get default system prompt"""
        return (
            "أنت مساعد ذكي ومفيد. تجيب على الأسئلة باللغة العربية بشكل واضح ومفهوم. "
            "كن مهذباً ومساعداً في جميع تفاعلاتك."
        )
    
    def _prepare_messages(
        self,
        query: str,
        context_messages: List[Dict[str, Any]],
        system_prompt: str
    ) -> List[Dict[str, str]]:
        """Prepare messages for AI model"""
        messages = []
        
        # Add system prompt
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        
        # Add context messages
        messages.extend(context_messages)
        
        # Add current query
        messages.append({"role": "user", "content": query})
        
        return messages
    
    def _format_messages_for_summary(self, messages: List[Message]) -> str:
        """Format messages for summarization"""
        formatted_messages = []
        
        for msg in messages:
            sender = "العميل" if msg.direction == MessageDirection.INCOMING else "المساعد"
            timestamp = msg.created_at.strftime("%Y-%m-%d %H:%M")
            formatted_messages.append(f"[{timestamp}] {sender}: {msg.content}")
        
        return "\n".join(formatted_messages)
    
    def _get_summary_prompt(self, summary_type: SummaryType, language: str) -> str:
        """Get summary prompt based on type and language"""
        if language == "ar":
            prompts = {
                SummaryType.BRIEF: "لخص هذه المحادثة في جملة أو جملتين.",
                SummaryType.DETAILED: "اكتب ملخصاً مفصلاً لهذه المحادثة يتضمن النقاط الرئيسية والقرارات المتخذة.",
                SummaryType.BULLET_POINTS: "لخص هذه المحادثة في نقاط مرقمة.",
                SummaryType.KEYWORDS: "استخرج الكلمات المفتاحية الرئيسية من هذه المحادثة."
            }
        else:
            prompts = {
                SummaryType.BRIEF: "Summarize this conversation in one or two sentences.",
                SummaryType.DETAILED: "Write a detailed summary of this conversation including key points and decisions made.",
                SummaryType.BULLET_POINTS: "Summarize this conversation in numbered bullet points.",
                SummaryType.KEYWORDS: "Extract the main keywords from this conversation."
            }
        
        return prompts.get(summary_type, prompts[SummaryType.BRIEF])
    
    async def _log_ai_usage(
        self,
        user_id: int,
        model: str,
        tokens_used: int,
        processing_time: float,
        conversation_id: Optional[int] = None
    ):
        """Log AI usage for analytics"""
        try:
            # This would typically insert into an AIUsageLog table
            # For now, just log it
            self.logger.info(
                f"AI Usage - User: {user_id}, Model: {model}, "
                f"Tokens: {tokens_used}, Time: {processing_time:.2f}s"
            )
            
        except Exception as e:
            self.logger.error(f"Error logging AI usage: {str(e)}")
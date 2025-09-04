#!/usr/bin/env python3
"""
AI schemas for request/response models
"""

from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, validator


class SummaryType(str, Enum):
    """Conversation summary types"""
    BRIEF = "brief"
    DETAILED = "detailed"
    BULLET_POINTS = "bullet_points"
    KEYWORDS = "keywords"


class AIModel(str, Enum):
    """Available AI models"""
    GPT_3_5_TURBO = "gpt-3.5-turbo"
    GPT_4 = "gpt-4"
    GPT_4_TURBO = "gpt-4-turbo"
    CLAUDE_3_HAIKU = "claude-3-haiku"
    CLAUDE_3_SONNET = "claude-3-sonnet"
    CLAUDE_3_OPUS = "claude-3-opus"
    GEMINI_PRO = "gemini-pro"
    LLAMA_2_70B = "llama-2-70b"


class EmbeddingModel(str, Enum):
    """Available embedding models"""
    TEXT_EMBEDDING_ADA_002 = "text-embedding-ada-002"
    TEXT_EMBEDDING_3_SMALL = "text-embedding-3-small"
    TEXT_EMBEDDING_3_LARGE = "text-embedding-3-large"
    SENTENCE_TRANSFORMERS = "sentence-transformers/all-MiniLM-L6-v2"
    MULTILINGUAL_E5 = "intfloat/multilingual-e5-large"


# AI Query Schemas
class AIQueryRequest(BaseModel):
    """Request model for AI query"""
    query: str = Field(..., min_length=1, max_length=4000, description="User query")
    conversation_id: Optional[int] = Field(None, description="Conversation ID for context")
    model: Optional[AIModel] = Field(AIModel.GPT_3_5_TURBO, description="AI model to use")
    temperature: Optional[float] = Field(0.7, ge=0.0, le=2.0, description="Model temperature")
    max_tokens: Optional[int] = Field(1000, ge=1, le=4000, description="Maximum tokens in response")
    system_prompt: Optional[str] = Field(None, max_length=2000, description="Custom system prompt")
    include_context: bool = Field(True, description="Include conversation context")
    
    @validator('query')
    def validate_query(cls, v):
        if not v.strip():
            raise ValueError('Query cannot be empty')
        return v.strip()


class AIQueryResponse(BaseModel):
    """Response model for AI query"""
    response: str = Field(..., description="AI response")
    model: str = Field(..., description="Model used")
    conversation_id: Optional[int] = Field(None, description="Conversation ID")
    tokens_used: int = Field(..., description="Tokens used in this query")
    processing_time: float = Field(..., description="Processing time in seconds")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = Field(None, description="Additional metadata")


# RAG Query Schemas
class RAGQueryRequest(BaseModel):
    """Request model for RAG query"""
    query: str = Field(..., min_length=1, max_length=2000, description="Search query")
    knowledge_base_id: Optional[int] = Field(None, description="Specific knowledge base ID")
    top_k: int = Field(5, ge=1, le=50, description="Number of documents to retrieve")
    similarity_threshold: float = Field(0.7, ge=0.0, le=1.0, description="Similarity threshold")
    include_metadata: bool = Field(True, description="Include document metadata")
    rerank: bool = Field(True, description="Rerank results")
    
    @validator('query')
    def validate_query(cls, v):
        if not v.strip():
            raise ValueError('Query cannot be empty')
        return v.strip()


class DocumentChunk(BaseModel):
    """Document chunk in RAG response"""
    content: str = Field(..., description="Chunk content")
    similarity_score: float = Field(..., description="Similarity score")
    metadata: Dict[str, Any] = Field(..., description="Chunk metadata")
    file_name: Optional[str] = Field(None, description="Source file name")
    page_number: Optional[int] = Field(None, description="Page number")
    chunk_index: int = Field(..., description="Chunk index")


class RAGQueryResponse(BaseModel):
    """Response model for RAG query"""
    query: str = Field(..., description="Original query")
    answer: str = Field(..., description="Generated answer")
    sources: List[DocumentChunk] = Field(..., description="Source documents")
    knowledge_base_id: Optional[int] = Field(None, description="Knowledge base used")
    total_chunks: int = Field(..., description="Total chunks found")
    processing_time: float = Field(..., description="Processing time in seconds")
    model_used: str = Field(..., description="AI model used for generation")
    created_at: datetime = Field(default_factory=datetime.utcnow)


# Embedding Schemas
class EmbeddingRequest(BaseModel):
    """Request model for creating embeddings"""
    texts: List[str] = Field(..., min_items=1, max_items=100, description="Texts to embed")
    model: EmbeddingModel = Field(EmbeddingModel.TEXT_EMBEDDING_ADA_002, description="Embedding model")
    
    @validator('texts')
    def validate_texts(cls, v):
        if not v:
            raise ValueError('At least one text is required')
        for text in v:
            if not text.strip():
                raise ValueError('Text cannot be empty')
        return [text.strip() for text in v]


class EmbeddingResponse(BaseModel):
    """Response model for embeddings"""
    embeddings: List[List[float]] = Field(..., description="Generated embeddings")
    model: str = Field(..., description="Model used")
    usage: Dict[str, int] = Field(..., description="Token usage information")
    created_at: datetime = Field(default_factory=datetime.utcnow)


# AI Model Schemas
class AIModelResponse(BaseModel):
    """AI model information"""
    id: str = Field(..., description="Model ID")
    name: str = Field(..., description="Model name")
    description: str = Field(..., description="Model description")
    max_tokens: int = Field(..., description="Maximum tokens")
    cost_per_1k_tokens: float = Field(..., description="Cost per 1000 tokens")
    supports_streaming: bool = Field(..., description="Supports streaming")
    supports_function_calling: bool = Field(..., description="Supports function calling")
    languages: List[str] = Field(..., description="Supported languages")
    provider: str = Field(..., description="Model provider")
    is_available: bool = Field(..., description="Model availability")


# AI Settings Schemas
class AISettingsResponse(BaseModel):
    """User AI settings"""
    default_model: AIModel = Field(..., description="Default AI model")
    default_temperature: float = Field(..., description="Default temperature")
    default_max_tokens: int = Field(..., description="Default max tokens")
    auto_summarize: bool = Field(..., description="Auto-summarize conversations")
    language_preference: str = Field(..., description="Language preference")
    custom_system_prompt: Optional[str] = Field(None, description="Custom system prompt")
    rag_enabled: bool = Field(..., description="RAG enabled")
    default_knowledge_base_id: Optional[int] = Field(None, description="Default knowledge base")
    embedding_model: EmbeddingModel = Field(..., description="Default embedding model")
    created_at: datetime = Field(..., description="Settings created at")
    updated_at: datetime = Field(..., description="Settings updated at")


class AISettingsUpdate(BaseModel):
    """Update AI settings"""
    default_model: Optional[AIModel] = Field(None, description="Default AI model")
    default_temperature: Optional[float] = Field(None, ge=0.0, le=2.0, description="Default temperature")
    default_max_tokens: Optional[int] = Field(None, ge=1, le=4000, description="Default max tokens")
    auto_summarize: Optional[bool] = Field(None, description="Auto-summarize conversations")
    language_preference: Optional[str] = Field(None, description="Language preference")
    custom_system_prompt: Optional[str] = Field(None, max_length=2000, description="Custom system prompt")
    rag_enabled: Optional[bool] = Field(None, description="RAG enabled")
    default_knowledge_base_id: Optional[int] = Field(None, description="Default knowledge base")
    embedding_model: Optional[EmbeddingModel] = Field(None, description="Default embedding model")


# Conversation Summary Schemas
class ConversationSummaryRequest(BaseModel):
    """Request model for conversation summary"""
    conversation_id: int = Field(..., description="Conversation ID")
    summary_type: SummaryType = Field(SummaryType.BRIEF, description="Type of summary")
    language: str = Field("ar", description="Summary language")
    message_limit: Optional[int] = Field(100, ge=1, le=1000, description="Maximum messages to include")
    include_metadata: bool = Field(False, description="Include message metadata")


class ConversationSummaryResponse(BaseModel):
    """Response model for conversation summary"""
    conversation_id: int = Field(..., description="Conversation ID")
    summary: str = Field(..., description="Generated summary")
    summary_type: SummaryType = Field(..., description="Summary type")
    message_count: int = Field(..., description="Number of messages summarized")
    language: str = Field(..., description="Summary language")
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    processing_time: Optional[float] = Field(None, description="Processing time in seconds")


# Analytics Schemas
class AIUsageStats(BaseModel):
    """AI usage statistics"""
    total_queries: int = Field(..., description="Total AI queries")
    total_tokens: int = Field(..., description="Total tokens used")
    total_cost: float = Field(..., description="Total cost")
    avg_response_time: float = Field(..., description="Average response time")
    most_used_model: str = Field(..., description="Most used model")
    queries_by_model: Dict[str, int] = Field(..., description="Queries by model")
    daily_usage: List[Dict[str, Any]] = Field(..., description="Daily usage breakdown")


class RAGUsageStats(BaseModel):
    """RAG usage statistics"""
    total_queries: int = Field(..., description="Total RAG queries")
    total_documents_retrieved: int = Field(..., description="Total documents retrieved")
    avg_similarity_score: float = Field(..., description="Average similarity score")
    knowledge_bases_used: int = Field(..., description="Number of knowledge bases used")
    most_queried_kb: Optional[str] = Field(None, description="Most queried knowledge base")
    daily_usage: List[Dict[str, Any]] = Field(..., description="Daily usage breakdown")


class AIAnalyticsResponse(BaseModel):
    """AI analytics response"""
    period_days: int = Field(..., description="Analysis period in days")
    ai_usage: AIUsageStats = Field(..., description="AI usage statistics")
    rag_usage: RAGUsageStats = Field(..., description="RAG usage statistics")
    embedding_usage: Dict[str, Any] = Field(..., description="Embedding usage statistics")
    cost_breakdown: Dict[str, float] = Field(..., description="Cost breakdown by service")
    usage_trends: Dict[str, List[float]] = Field(..., description="Usage trends")
    generated_at: datetime = Field(default_factory=datetime.utcnow)


# Error Schemas
class AIErrorResponse(BaseModel):
    """AI error response"""
    error_code: str = Field(..., description="Error code")
    error_message: str = Field(..., description="Error message")
    error_type: str = Field(..., description="Error type")
    details: Optional[Dict[str, Any]] = Field(None, description="Error details")
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# Knowledge Base Search Schemas
class KnowledgeBaseSearchRequest(BaseModel):
    """Knowledge base search request"""
    query: str = Field(..., min_length=1, max_length=1000, description="Search query")
    filters: Optional[Dict[str, Any]] = Field(None, description="Search filters")
    top_k: int = Field(10, ge=1, le=100, description="Number of results")
    similarity_threshold: float = Field(0.5, ge=0.0, le=1.0, description="Similarity threshold")
    include_content: bool = Field(True, description="Include full content")
    
    @validator('query')
    def validate_query(cls, v):
        if not v.strip():
            raise ValueError('Query cannot be empty')
        return v.strip()


class KnowledgeBaseSearchResult(BaseModel):
    """Knowledge base search result"""
    chunk_id: int = Field(..., description="Chunk ID")
    content: str = Field(..., description="Chunk content")
    similarity_score: float = Field(..., description="Similarity score")
    metadata: Dict[str, Any] = Field(..., description="Chunk metadata")
    file_info: Dict[str, Any] = Field(..., description="Source file information")
    highlighted_content: Optional[str] = Field(None, description="Highlighted content")


class KnowledgeBaseSearchResponse(BaseModel):
    """Knowledge base search response"""
    query: str = Field(..., description="Original query")
    results: List[KnowledgeBaseSearchResult] = Field(..., description="Search results")
    total_results: int = Field(..., description="Total number of results")
    search_time: float = Field(..., description="Search time in seconds")
    filters_applied: Optional[Dict[str, Any]] = Field(None, description="Applied filters")
    suggestions: Optional[List[str]] = Field(None, description="Query suggestions")
    created_at: datetime = Field(default_factory=datetime.utcnow)


# AI Connection Test Schema
class AIConnectionTestResponse(BaseModel):
    """AI connection test response"""
    service: str = Field(..., description="Service name")
    status: str = Field(..., description="Connection status")
    response_time: float = Field(..., description="Response time in seconds")
    model_available: bool = Field(..., description="Model availability")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    tested_at: datetime = Field(default_factory=datetime.utcnow)


# Batch Processing Schemas
class BatchAIRequest(BaseModel):
    """Batch AI processing request"""
    queries: List[str] = Field(..., min_items=1, max_items=50, description="Batch queries")
    model: AIModel = Field(AIModel.GPT_3_5_TURBO, description="AI model to use")
    temperature: float = Field(0.7, ge=0.0, le=2.0, description="Model temperature")
    max_tokens: int = Field(1000, ge=1, le=4000, description="Maximum tokens per response")
    
    @validator('queries')
    def validate_queries(cls, v):
        if not v:
            raise ValueError('At least one query is required')
        for query in v:
            if not query.strip():
                raise ValueError('Query cannot be empty')
        return [query.strip() for query in v]


class BatchAIResponse(BaseModel):
    """Batch AI processing response"""
    responses: List[AIQueryResponse] = Field(..., description="AI responses")
    total_queries: int = Field(..., description="Total queries processed")
    successful_queries: int = Field(..., description="Successful queries")
    failed_queries: int = Field(..., description="Failed queries")
    total_tokens_used: int = Field(..., description="Total tokens used")
    total_processing_time: float = Field(..., description="Total processing time")
    batch_id: str = Field(..., description="Batch processing ID")
    created_at: datetime = Field(default_factory=datetime.utcnow)


# Model Performance Schemas
class ModelPerformanceStats(BaseModel):
    """Model performance statistics"""
    model_id: str = Field(..., description="Model ID")
    total_requests: int = Field(..., description="Total requests")
    successful_requests: int = Field(..., description="Successful requests")
    failed_requests: int = Field(..., description="Failed requests")
    avg_response_time: float = Field(..., description="Average response time")
    avg_tokens_per_request: float = Field(..., description="Average tokens per request")
    total_cost: float = Field(..., description="Total cost")
    uptime_percentage: float = Field(..., description="Uptime percentage")
    last_24h_requests: int = Field(..., description="Requests in last 24 hours")
    error_rate: float = Field(..., description="Error rate percentage")


class GlobalAIUsageStats(BaseModel):
    """Global AI usage statistics"""
    total_users: int = Field(..., description="Total users")
    active_users_24h: int = Field(..., description="Active users in last 24 hours")
    total_queries: int = Field(..., description="Total queries")
    total_tokens: int = Field(..., description="Total tokens used")
    total_cost: float = Field(..., description="Total cost")
    avg_queries_per_user: float = Field(..., description="Average queries per user")
    model_usage_distribution: Dict[str, int] = Field(..., description="Model usage distribution")
    daily_usage_trend: List[Dict[str, Any]] = Field(..., description="Daily usage trend")
    top_users_by_usage: List[Dict[str, Any]] = Field(..., description="Top users by usage")
    cost_by_model: Dict[str, float] = Field(..., description="Cost breakdown by model")
    generated_at: datetime = Field(default_factory=datetime.utcnow)
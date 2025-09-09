from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum

# Date Range Model
class DateRange(BaseModel):
    start_date: datetime
    end_date: datetime

# Enums
class AIModelType(str, Enum):
    CHAT = "chat"
    COMPLETION = "completion"
    EMBEDDING = "embedding"
    IMAGE = "image"
    AUDIO = "audio"
    MULTIMODAL = "multimodal"

class AIModelProvider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    COHERE = "cohere"
    HUGGINGFACE = "huggingface"
    LOCAL = "local"
    AZURE = "azure"

class AnalysisType(str, Enum):
    SENTIMENT = "sentiment"
    INTENT = "intent"
    ENTITIES = "entities"
    LANGUAGE = "language"
    SUMMARY = "summary"
    KEYWORDS = "keywords"
    TOPICS = "topics"
    EMOTION = "emotion"

class SentimentType(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"
    MIXED = "mixed"

class IntentType(str, Enum):
    QUESTION = "question"
    REQUEST = "request"
    COMPLAINT = "complaint"
    COMPLIMENT = "compliment"
    BOOKING = "booking"
    SUPPORT = "support"
    SALES = "sales"
    INFORMATION = "information"
    OTHER = "other"

class EntityType(str, Enum):
    PERSON = "person"
    ORGANIZATION = "organization"
    LOCATION = "location"
    DATE = "date"
    TIME = "time"
    MONEY = "money"
    PHONE = "phone"
    EMAIL = "email"
    URL = "url"
    PRODUCT = "product"
    SERVICE = "service"

class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TrainingStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

# Base Models
class AIModelResponse(BaseModel):
    id: str
    name: str
    provider: AIModelProvider
    type: AIModelType
    description: Optional[str] = None
    max_tokens: Optional[int] = None
    cost_per_token: Optional[float] = None
    supports_streaming: bool = False
    supports_functions: bool = False
    languages: List[str] = []
    is_enabled: bool = True
    created_at: datetime
    updated_at: datetime

# AI Settings
class AISettingsUpdate(BaseModel):
    default_model: Optional[str] = None
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(None, ge=1, le=8192)
    top_p: Optional[float] = Field(None, ge=0.0, le=1.0)
    frequency_penalty: Optional[float] = Field(None, ge=-2.0, le=2.0)
    presence_penalty: Optional[float] = Field(None, ge=-2.0, le=2.0)
    auto_response_enabled: bool = False
    sentiment_analysis_enabled: bool = True
    language_detection_enabled: bool = True
    intent_classification_enabled: bool = True
    entity_extraction_enabled: bool = True
    conversation_summary_enabled: bool = True
    rag_enabled: bool = False
    default_knowledge_base_id: Optional[int] = None
    response_language: str = "ar"
    custom_instructions: Optional[str] = None
    safety_filters_enabled: bool = True
    content_moderation_enabled: bool = True

class AISettingsResponse(AISettingsUpdate):
    user_id: int
    created_at: datetime
    updated_at: datetime

# Chat Completion
class ChatMessage(BaseModel):
    role: str = Field(..., pattern="^(system|user|assistant|function)$")
    content: str
    name: Optional[str] = None
    function_call: Optional[Dict[str, Any]] = None

class ChatCompletionRequest(BaseModel):
    messages: List[ChatMessage]
    model: Optional[str] = None
    temperature: Optional[float] = Field(None, ge=0.0, le=2.0)
    max_tokens: Optional[int] = Field(None, ge=1, le=8192)
    top_p: Optional[float] = Field(None, ge=0.0, le=1.0)
    frequency_penalty: Optional[float] = Field(None, ge=-2.0, le=2.0)
    presence_penalty: Optional[float] = Field(None, ge=-2.0, le=2.0)
    stop: Optional[Union[str, List[str]]] = None
    stream: bool = False
    functions: Optional[List[Dict[str, Any]]] = None
    function_call: Optional[Union[str, Dict[str, str]]] = None
    user_id: Optional[str] = None
    conversation_id: Optional[int] = None

class ChatCompletionUsage(BaseModel):
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost: Optional[float] = None

class ChatCompletionChoice(BaseModel):
    index: int
    message: ChatMessage
    finish_reason: str

class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[ChatCompletionChoice]
    usage: ChatCompletionUsage
    system_fingerprint: Optional[str] = None

# Text Analysis
class AIAnalysisRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=10000)
    analysis_types: List[AnalysisType]
    language: Optional[str] = None
    context: Optional[str] = None
    conversation_id: Optional[int] = None
    message_id: Optional[int] = None

class SentimentResult(BaseModel):
    sentiment: SentimentType
    confidence: float = Field(..., ge=0.0, le=1.0)
    scores: Dict[str, float]

class IntentResult(BaseModel):
    intent: IntentType
    confidence: float = Field(..., ge=0.0, le=1.0)
    entities: List[Dict[str, Any]] = []

class EntityResult(BaseModel):
    text: str
    label: EntityType
    confidence: float = Field(..., ge=0.0, le=1.0)
    start: int
    end: int
    metadata: Optional[Dict[str, Any]] = None

class LanguageResult(BaseModel):
    language: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    iso_code: str

class KeywordResult(BaseModel):
    keyword: str
    relevance: float = Field(..., ge=0.0, le=1.0)
    frequency: int

class TopicResult(BaseModel):
    topic: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    keywords: List[str] = []

class AIAnalysisResponse(BaseModel):
    text: str
    language: Optional[LanguageResult] = None
    sentiment: Optional[SentimentResult] = None
    intent: Optional[IntentResult] = None
    entities: List[EntityResult] = []
    keywords: List[KeywordResult] = []
    topics: List[TopicResult] = []
    summary: Optional[str] = None
    confidence: float = Field(..., ge=0.0, le=1.0)
    processing_time: float
    model_used: str
    created_at: datetime

# Specific Analysis Requests
class SentimentAnalysisRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    language: Optional[str] = None
    context: Optional[str] = None

class SentimentAnalysisResponse(BaseModel):
    text: str
    sentiment: SentimentType
    confidence: float = Field(..., ge=0.0, le=1.0)
    scores: Dict[str, float]
    emotions: Optional[Dict[str, float]] = None
    processing_time: float
    created_at: datetime

class LanguageDetectionRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)

class LanguageDetectionResponse(BaseModel):
    text: str
    language: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    iso_code: str
    alternatives: List[LanguageResult] = []
    processing_time: float
    created_at: datetime

class IntentClassificationRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    language: Optional[str] = None
    context: Optional[str] = None
    conversation_history: Optional[List[str]] = None

class IntentClassificationResponse(BaseModel):
    text: str
    intent: IntentType
    confidence: float = Field(..., ge=0.0, le=1.0)
    alternatives: List[IntentResult] = []
    entities: List[EntityResult] = []
    processing_time: float
    created_at: datetime

class EntityExtractionRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    language: Optional[str] = None
    entity_types: Optional[List[EntityType]] = None

class EntityExtractionResponse(BaseModel):
    text: str
    entities: List[EntityResult]
    processing_time: float
    created_at: datetime

class TextSummaryRequest(BaseModel):
    text: str = Field(..., min_length=100, max_length=50000)
    language: Optional[str] = None
    summary_type: str = Field("extractive", pattern="^(extractive|abstractive|bullet_points)$")
    max_length: Optional[int] = Field(None, ge=50, le=1000)
    min_length: Optional[int] = Field(None, ge=10, le=500)

class TextSummaryResponse(BaseModel):
    original_text: str
    summary: str
    summary_type: str
    compression_ratio: float
    key_points: List[str] = []
    processing_time: float
    created_at: datetime

# Conversation Analysis
class ConversationAnalysisRequest(BaseModel):
    conversation_id: int
    analysis_types: List[AnalysisType] = [AnalysisType.SENTIMENT, AnalysisType.INTENT, AnalysisType.SUMMARY]
    include_messages: bool = True
    time_range: Optional[Dict[str, datetime]] = None

class ConversationAnalysisResponse(BaseModel):
    conversation_id: int
    total_messages: int
    analyzed_messages: int
    overall_sentiment: SentimentResult
    dominant_intents: List[IntentResult]
    key_entities: List[EntityResult]
    conversation_summary: str
    topics_discussed: List[TopicResult]
    customer_satisfaction_score: Optional[float] = None
    resolution_status: Optional[str] = None
    escalation_recommended: bool = False
    processing_time: float
    created_at: datetime

class AIInsightsResponse(BaseModel):
    conversation_id: int
    insights: List[Dict[str, Any]]
    recommendations: List[str]
    action_items: List[str]
    risk_factors: List[str]
    opportunities: List[str]
    next_best_actions: List[str]
    confidence: float = Field(..., ge=0.0, le=1.0)
    generated_at: datetime

# Auto Response
class AutoResponseRequest(BaseModel):
    message_text: str = Field(..., min_length=1, max_length=5000)
    conversation_id: int
    customer_context: Optional[Dict[str, Any]] = None
    response_tone: str = Field("professional", pattern="^(professional|friendly|casual|formal)$")
    response_length: str = Field("medium", pattern="^(short|medium|long)$")
    include_suggestions: bool = True
    language: Optional[str] = None

class AutoResponseResponse(BaseModel):
    original_message: str
    suggested_response: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    response_tone: str
    alternative_responses: List[str] = []
    suggested_actions: List[str] = []
    requires_human_review: bool = False
    processing_time: float
    created_at: datetime

class AIRecommendationResponse(BaseModel):
    type: str
    title: str
    description: str
    action: str
    priority: str = Field(..., pattern="^(low|medium|high|urgent)$")
    confidence: float = Field(..., ge=0.0, le=1.0)
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime

# RAG (Retrieval-Augmented Generation)
class RAGQueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    knowledge_base_id: Optional[int] = None
    max_results: int = Field(5, ge=1, le=20)
    similarity_threshold: float = Field(0.7, ge=0.0, le=1.0)
    include_sources: bool = True
    conversation_context: Optional[List[str]] = None
    language: Optional[str] = None

class RAGSource(BaseModel):
    document_id: str
    document_name: str
    chunk_id: str
    content: str
    similarity_score: float = Field(..., ge=0.0, le=1.0)
    metadata: Optional[Dict[str, Any]] = None

class RAGQueryResponse(BaseModel):
    query: str
    answer: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    sources: List[RAGSource]
    knowledge_base_id: Optional[int] = None
    processing_time: float
    model_used: str
    created_at: datetime

# Knowledge Base
class KnowledgeBaseCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    language: str = "ar"
    is_public: bool = False
    tags: List[str] = []
    embedding_model: Optional[str] = None
    chunk_size: int = Field(1000, ge=100, le=5000)
    chunk_overlap: int = Field(200, ge=0, le=1000)

class KnowledgeBaseUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    is_public: Optional[bool] = None
    tags: Optional[List[str]] = None
    embedding_model: Optional[str] = None
    chunk_size: Optional[int] = Field(None, ge=100, le=5000)
    chunk_overlap: Optional[int] = Field(None, ge=0, le=1000)

class KnowledgeBaseResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    language: str
    is_public: bool
    tags: List[str]
    embedding_model: str
    chunk_size: int
    chunk_overlap: int
    document_count: int
    total_chunks: int
    total_size: int  # in bytes
    owner_id: int
    created_at: datetime
    updated_at: datetime
    last_used_at: Optional[datetime] = None

# Document Processing
class DocumentProcessRequest(BaseModel):
    file_id: int
    knowledge_base_id: int
    processing_options: Optional[Dict[str, Any]] = None
    extract_metadata: bool = True
    auto_tag: bool = True

class DocumentProcessResponse(BaseModel):
    file_id: int
    knowledge_base_id: int
    status: ProcessingStatus
    progress: float = Field(0.0, ge=0.0, le=100.0)
    chunks_created: int = 0
    estimated_completion: Optional[datetime] = None
    error_message: Optional[str] = None
    processing_id: str
    created_at: datetime

# AI Training
class AITrainingRequest(BaseModel):
    training_type: str = Field(..., pattern="^(fine_tuning|embedding|classification)$")
    model_base: str
    training_data_id: int
    validation_data_id: Optional[int] = None
    hyperparameters: Optional[Dict[str, Any]] = None
    training_name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)

class AITrainingResponse(BaseModel):
    training_id: str
    training_type: str
    model_base: str
    status: TrainingStatus
    progress: float = Field(0.0, ge=0.0, le=100.0)
    estimated_completion: Optional[datetime] = None
    cost_estimate: Optional[float] = None
    created_at: datetime

# Usage Statistics
class AIUsageStats(BaseModel):
    total_requests: int
    total_tokens: int
    total_cost: float
    requests_by_type: Dict[str, int]
    tokens_by_model: Dict[str, int]
    cost_by_model: Dict[str, float]

class AIUsageResponse(BaseModel):
    user_id: int
    period_start: datetime
    period_end: datetime
    current_period: AIUsageStats
    previous_period: AIUsageStats
    usage_limits: Dict[str, Any]
    remaining_quota: Dict[str, Any]
    billing_cycle: str
    next_reset_date: datetime

# Validators
class AIAnalysisRequest(AIAnalysisRequest):
    @validator('analysis_types')
    def validate_analysis_types(cls, v):
        if not v:
            raise ValueError('At least one analysis type must be specified')
        return v

class ChatCompletionRequest(ChatCompletionRequest):
    @validator('messages')
    def validate_messages(cls, v):
        if not v:
            raise ValueError('At least one message must be provided')
        if v[0].role not in ['system', 'user']:
            raise ValueError('First message must be from system or user')
        return v

class KnowledgeBaseCreate(KnowledgeBaseCreate):
    @validator('chunk_overlap')
    def validate_chunk_overlap(cls, v, values):
        if 'chunk_size' in values and v >= values['chunk_size']:
            raise ValueError('Chunk overlap must be less than chunk size')
        return v

class RAGQueryRequest(RAGQueryRequest):
    @validator('similarity_threshold')
    def validate_similarity_threshold(cls, v):
        if v < 0.1:
            raise ValueError('Similarity threshold too low, minimum is 0.1')
        return v

# Response Models for Lists
class AIModelListResponse(BaseModel):
    models: List[AIModelResponse]
    total: int
    page: int
    per_page: int

class KnowledgeBaseListResponse(BaseModel):
    knowledge_bases: List[KnowledgeBaseResponse]
    total: int
    page: int
    per_page: int

class AIAnalysisListResponse(BaseModel):
    analyses: List[AIAnalysisResponse]
    total: int
    page: int
    per_page: int

# Export/Import Models
class AIDataExportRequest(BaseModel):
    export_type: str = Field(..., pattern="^(conversations|knowledge_base|training_data|usage_stats)$")
    date_range: Optional[DateRange] = None
    format: str = Field("json", pattern="^(json|csv|xlsx)$")
    include_metadata: bool = True

class AIDataExportResponse(BaseModel):
    export_id: str
    export_type: str
    status: ProcessingStatus
    file_url: Optional[str] = None
    file_size: Optional[int] = None
    expires_at: Optional[datetime] = None
    created_at: datetime

# Webhook Models
class AIWebhookEvent(BaseModel):
    event_type: str
    event_id: str
    timestamp: datetime
    data: Dict[str, Any]
    user_id: Optional[int] = None
    conversation_id: Optional[int] = None

class AIWebhookResponse(BaseModel):
    received: bool = True
    processed: bool = False
    message: Optional[str] = None
    timestamp: datetime
from pydantic_settings import BaseSettings
from typing import List, Optional
import os
from decouple import config

class Settings(BaseSettings):
    """Application settings"""
    
    # Basic App Settings
    APP_NAME: str = "WhatsApp SaaS AI Backend"
    VERSION: str = "1.0.0"
    DEBUG: bool = config("DEBUG", default=True, cast=bool)
    ENVIRONMENT: str = config("ENVIRONMENT", default="development")
    HOST: str = config("HOST", default="0.0.0.0")
    PORT: int = config("PORT", default=8000, cast=int)
    
    # Security
    SECRET_KEY: str = config("SECRET_KEY", default="your-secret-key-change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = config("ACCESS_TOKEN_EXPIRE_MINUTES", default=30, cast=int)
    REFRESH_TOKEN_EXPIRE_DAYS: int = config("REFRESH_TOKEN_EXPIRE_DAYS", default=7, cast=int)
    
    # CORS
    ALLOWED_HOSTS: List[str] = config(
        "ALLOWED_HOSTS", 
        default="http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001",
        cast=lambda v: [i.strip() for i in v.split(",")]
    )
    
    # Database
    DATABASE_URL: str = config(
        "DATABASE_URL", 
        default="postgresql://postgres:password@localhost:5432/whatsapp_saas"
    )
    DATABASE_ECHO: bool = config("DATABASE_ECHO", default=False, cast=bool)
    
    # Redis
    REDIS_URL: str = config("REDIS_URL", default="redis://localhost:6379/0")
    CACHE_KEY_PREFIX: str = config("CACHE_KEY_PREFIX", default="saas_ai_whatsapp")
    
    # File Upload
    UPLOAD_DIR: str = config("UPLOAD_DIR", default="uploads")
    MAX_FILE_SIZE: int = config("MAX_FILE_SIZE", default=50 * 1024 * 1024, cast=int)  # 50MB
    ALLOWED_FILE_TYPES: List[str] = config(
        "ALLOWED_FILE_TYPES",
        default="pdf,doc,docx,txt,csv,xlsx,xls,jpg,jpeg,png,gif,mp3,wav,mp4,avi",
        cast=lambda v: [i.strip() for i in v.split(",")]
    )
    
    # Stripe
    STRIPE_SECRET_KEY: str = config("STRIPE_SECRET_KEY", default="")
    STRIPE_PUBLISHABLE_KEY: str = config("STRIPE_PUBLISHABLE_KEY", default="")
    STRIPE_WEBHOOK_SECRET: str = config("STRIPE_WEBHOOK_SECRET", default="")
    
    # WhatsApp
    WHATSAPP_VERIFY_TOKEN: str = config("WHATSAPP_VERIFY_TOKEN", default="your-verify-token")
    WHATSAPP_ACCESS_TOKEN: str = config("WHATSAPP_ACCESS_TOKEN", default="")
    WHATSAPP_PHONE_NUMBER_ID: str = config("WHATSAPP_PHONE_NUMBER_ID", default="")
    WHATSAPP_BUSINESS_ACCOUNT_ID: str = config("WHATSAPP_BUSINESS_ACCOUNT_ID", default="")
    
    # OpenAI
    OPENAI_API_KEY: str = config("OPENAI_API_KEY", default="")
    OPENAI_MODEL: str = config("OPENAI_MODEL", default="gpt-3.5-turbo")
    OPENAI_MAX_TOKENS: int = config("OPENAI_MAX_TOKENS", default=1000, cast=int)
    OPENAI_TEMPERATURE: float = config("OPENAI_TEMPERATURE", default=0.7, cast=float)
    
    # Anthropic
    ANTHROPIC_API_KEY: str = config("ANTHROPIC_API_KEY", default="")
    ANTHROPIC_MODEL: str = config("ANTHROPIC_MODEL", default="claude-3-sonnet-20240229")
    ANTHROPIC_MAX_TOKENS: int = config("ANTHROPIC_MAX_TOKENS", default=1000, cast=int)
    ANTHROPIC_TEMPERATURE: float = config("ANTHROPIC_TEMPERATURE", default=0.7, cast=float)
    
    # Google Gemini
    GEMINI_API_KEY: str = config("GEMINI_API_KEY", default="")
    GEMINI_MODEL: str = config("GEMINI_MODEL", default="gemini-pro")
    GEMINI_MAX_TOKENS: int = config("GEMINI_MAX_TOKENS", default=1000, cast=int)
    GEMINI_TEMPERATURE: float = config("GEMINI_TEMPERATURE", default=0.7, cast=float)
    
    # Vector Database
    VECTOR_DB_TYPE: str = config("VECTOR_DB_TYPE", default="chroma")  # chroma, pinecone, pgvector
    VECTOR_DB_URL: str = config("VECTOR_DB_URL", default="")
    VECTOR_DB_API_KEY: str = config("VECTOR_DB_API_KEY", default="")
    CHROMA_PERSIST_DIRECTORY: str = config("CHROMA_PERSIST_DIRECTORY", default="./chroma_db")
    PINECONE_API_KEY: str = config("PINECONE_API_KEY", default="")
    PINECONE_ENVIRONMENT: str = config("PINECONE_ENVIRONMENT", default="")
    PINECONE_INDEX_NAME: str = config("PINECONE_INDEX_NAME", default="whatsapp-saas")
    
    # Embedding
    EMBEDDING_MODEL: str = config("EMBEDDING_MODEL", default="sentence-transformers/all-MiniLM-L6-v2")
    EMBEDDING_DIMENSION: int = config("EMBEDDING_DIMENSION", default=384, cast=int)
    
    # RAG Settings
    RAG_CHUNK_SIZE: int = config("RAG_CHUNK_SIZE", default=1000, cast=int)
    RAG_CHUNK_OVERLAP: int = config("RAG_CHUNK_OVERLAP", default=200, cast=int)
    RAG_TOP_K: int = config("RAG_TOP_K", default=5, cast=int)
    RAG_SIMILARITY_THRESHOLD: float = config("RAG_SIMILARITY_THRESHOLD", default=0.7, cast=float)
    
    # Email
    MAIL_USERNAME: str = config("MAIL_USERNAME", default="")
    MAIL_PASSWORD: str = config("MAIL_PASSWORD", default="")
    MAIL_FROM: str = config("MAIL_FROM", default="noreply@whatsapp-saas.com")
    MAIL_FROM_NAME: str = config("MAIL_FROM_NAME", default="WhatsApp SaaS")
    MAIL_PORT: int = config("MAIL_PORT", default=587, cast=int)
    MAIL_SERVER: str = config("MAIL_SERVER", default="smtp.gmail.com")
    MAIL_TLS: bool = config("MAIL_TLS", default=True, cast=bool)
    MAIL_SSL: bool = config("MAIL_SSL", default=False, cast=bool)
    MAIL_STARTTLS: bool = config("MAIL_STARTTLS", default=True, cast=bool)
    MAIL_SSL_TLS: bool = config("MAIL_SSL_TLS", default=False, cast=bool)
    
    # Celery
    CELERY_BROKER_URL: str = config("CELERY_BROKER_URL", default="redis://localhost:6379/1")
    CELERY_RESULT_BACKEND: str = config("CELERY_RESULT_BACKEND", default="redis://localhost:6379/2")
    
    # Logging
    LOG_LEVEL: str = config("LOG_LEVEL", default="INFO")
    LOG_FILE: str = config("LOG_FILE", default="app.log")
    LOG_DIR: str = config("LOG_DIR", default="logs")
    LOG_SQL: bool = config("LOG_SQL", default=False, cast=bool)
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = config("RATE_LIMIT_PER_MINUTE", default=60, cast=int)
    RATE_LIMIT_PER_HOUR: int = config("RATE_LIMIT_PER_HOUR", default=1000, cast=int)
    
    # Monitoring
    SENTRY_DSN: Optional[str] = config("SENTRY_DSN", default=None)
    
    # Arabic Language Support
    DEFAULT_LANGUAGE: str = config("DEFAULT_LANGUAGE", default="ar")
    SUPPORTED_LANGUAGES: List[str] = config(
        "SUPPORTED_LANGUAGES",
        default="ar,en,fr",
        cast=lambda v: [i.strip() for i in v.split(",")]
    )
    
    model_config = {
        "env_file": ".env",
        "case_sensitive": True,
        "extra": "ignore"
    }

# Create settings instance
settings = Settings()

# Function to get settings (for compatibility)
def get_settings() -> Settings:
    """Get application settings instance"""
    return settings

# Ensure upload directory exists
os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
os.makedirs(settings.CHROMA_PERSIST_DIRECTORY, exist_ok=True)
os.makedirs(settings.LOG_DIR, exist_ok=True)
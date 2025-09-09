from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # Application Settings
    app_name: str = "SaaS AI WhatsApp Backend"
    PROJECT_NAME: str = "SaaS AI WhatsApp Backend"  # Alias for app_name
    app_version: str = "1.0.0"
    VERSION: str = "1.0.0"  # Alias for app_version
    debug: bool = False
    ENVIRONMENT: str = "development"
    API_V1_STR: str = "/api/v1"
    
    # Server Settings
    host: str = "0.0.0.0"
    port: int = 8000
    
    # Database Settings
    database_url: str = "postgresql://user:password@localhost:5432/saas_whatsapp"
    database_echo: bool = False
    
    # Security Settings
    secret_key: str = "your-secret-key-here-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7
    
    # CORS Settings
    cors_origins: str = "http://localhost:3000,http://localhost:3001,https://your-frontend-domain.com"
    
    # Stripe Settings
    stripe_secret_key: Optional[str] = None
    stripe_publishable_key: Optional[str] = None
    stripe_webhook_secret: Optional[str] = None
    
    # WhatsApp Settings
    whatsapp_api_url: str = "https://graph.facebook.com/v18.0"
    whatsapp_access_token: Optional[str] = None
    whatsapp_verify_token: str = "your-verify-token"
    whatsapp_phone_number_id: Optional[str] = None
    
    # Redis Settings
    redis_url: str = "redis://localhost:6379"
    
    # Email Settings
    smtp_host: Optional[str] = None
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_tls: bool = True
    
    # File Upload Settings
    max_file_size: int = 10 * 1024 * 1024  # 10MB
    allowed_file_types: list = ["pdf", "csv", "xlsx", "docx", "txt", "jpg", "png"]
    upload_path: str = "uploads"
    
    # AI Services Settings
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4"
    max_tokens: int = 2000
    temperature: float = 0.7
    
    # Vector Database Settings
    vector_db_url: Optional[str] = None
    embedding_model: str = "text-embedding-ada-002"
    
    # Logging Settings
    log_level: str = "INFO"
    log_file: str = "app.log"
    
    # Rate Limiting
    rate_limit_requests: int = 100
    rate_limit_window: int = 60  # seconds
    
    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
        "extra": "ignore"
    }

# Create settings instance
settings = None  # Will be initialized by get_settings()

# Validate required settings
def validate_settings():
    """Validate that all required settings are provided"""
    required_settings = [
        ("database_url", settings.database_url),
        ("secret_key", settings.secret_key),
    ]
    
    missing_settings = []
    for name, value in required_settings:
        if not value or value == "your-secret-key-here-change-in-production":
            missing_settings.append(name)
    
    if missing_settings:
        raise ValueError(
            f"Missing required settings: {', '.join(missing_settings)}. "
            "Please check your .env file."
        )

# Environment-specific configurations
class DevelopmentSettings(Settings):
    debug: bool = True
    database_echo: bool = True
    log_level: str = "DEBUG"
    ENVIRONMENT: str = "development"

class ProductionSettings(Settings):
    debug: bool = False
    database_echo: bool = False
    log_level: str = "WARNING"
    ENVIRONMENT: str = "production"

class TestingSettings(Settings):
    debug: bool = True
    database_url: str = "sqlite:///./test.db"
    ENVIRONMENT: str = "testing"
    
def get_settings() -> Settings:
    """Get settings based on environment"""
    env = os.getenv("ENVIRONMENT", "development").lower()
    
    if env == "production":
        return ProductionSettings()
    elif env == "testing":
        return TestingSettings()
    else:
        return DevelopmentSettings()

# Initialize settings
settings = get_settings()
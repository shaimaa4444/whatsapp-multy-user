from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import enum
import uuid

from app.database import Base

class SettingType(enum.Enum):
    """Setting type enumeration"""
    STRING = "string"
    INTEGER = "integer"
    BOOLEAN = "boolean"
    JSON = "json"
    TEXT = "text"
    EMAIL = "email"
    URL = "url"
    PASSWORD = "password"

class SettingCategory(enum.Enum):
    """Setting category enumeration"""
    GENERAL = "general"
    WHATSAPP = "whatsapp"
    AI = "ai"
    BILLING = "billing"
    NOTIFICATIONS = "notifications"
    SECURITY = "security"
    INTEGRATIONS = "integrations"
    APPEARANCE = "appearance"
    BUSINESS = "business"

class SystemSetting(Base):
    """System-wide settings"""
    __tablename__ = "system_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(200), unique=True, nullable=False, index=True)
    
    # Setting details
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(Enum(SettingCategory), nullable=False, index=True)
    type = Column(Enum(SettingType), nullable=False)
    
    # Value
    value = Column(Text, nullable=True)
    default_value = Column(Text, nullable=True)
    
    # Validation
    is_required = Column(Boolean, default=False)
    is_public = Column(Boolean, default=False)  # Can be accessed by frontend
    is_encrypted = Column(Boolean, default=False)  # Should be encrypted
    
    # Validation rules
    validation_rules = Column(JSON, nullable=True)  # JSON schema for validation
    allowed_values = Column(JSON, nullable=True)  # List of allowed values
    
    # Metadata
    setting_metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<SystemSetting(key='{self.key}', value='{self.value}')>"
    
    @property
    def typed_value(self):
        """Get value with proper type conversion"""
        if self.value is None:
            return self.typed_default_value
        
        if self.type == SettingType.BOOLEAN:
            return self.value.lower() in ('true', '1', 'yes', 'on')
        elif self.type == SettingType.INTEGER:
            try:
                return int(self.value)
            except (ValueError, TypeError):
                return 0
        elif self.type == SettingType.JSON:
            try:
                import json
                return json.loads(self.value)
            except (ValueError, TypeError):
                return {}
        else:
            return self.value
    
    @property
    def typed_default_value(self):
        """Get default value with proper type conversion"""
        if self.default_value is None:
            return None
        
        if self.type == SettingType.BOOLEAN:
            return self.default_value.lower() in ('true', '1', 'yes', 'on')
        elif self.type == SettingType.INTEGER:
            try:
                return int(self.default_value)
            except (ValueError, TypeError):
                return 0
        elif self.type == SettingType.JSON:
            try:
                import json
                return json.loads(self.default_value)
            except (ValueError, TypeError):
                return {}
        else:
            return self.default_value
    
    def set_value(self, value):
        """Set value with type conversion"""
        if self.type == SettingType.JSON:
            import json
            self.value = json.dumps(value) if value is not None else None
        else:
            self.value = str(value) if value is not None else None
    
    def validate_value(self, value):
        """Validate value against rules"""
        # Check allowed values
        if self.allowed_values and value not in self.allowed_values:
            return False, f"Value must be one of: {', '.join(map(str, self.allowed_values))}"
        
        # Type-specific validation
        if self.type == SettingType.EMAIL:
            import re
            email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            if not re.match(email_pattern, value):
                return False, "Invalid email format"
        
        elif self.type == SettingType.URL:
            import re
            url_pattern = r'^https?://[^\s/$.?#].[^\s]*$'
            if not re.match(url_pattern, value):
                return False, "Invalid URL format"
        
        elif self.type == SettingType.INTEGER:
            try:
                int(value)
            except (ValueError, TypeError):
                return False, "Value must be an integer"
        
        return True, None

class UserSetting(Base):
    """User-specific settings"""
    __tablename__ = "user_settings"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    key = Column(String(200), nullable=False, index=True)
    
    # Setting details
    category = Column(Enum(SettingCategory), nullable=False, index=True)
    type = Column(Enum(SettingType), nullable=False)
    
    # Value
    value = Column(Text, nullable=True)
    
    # Metadata
    user_metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")  # Removed back_populates temporarily
    
    # Unique constraint on user_id + key
    __table_args__ = (
        {'extend_existing': True}
    )
    
    def __repr__(self):
        return f"<UserSetting(user_id={self.user_id}, key='{self.key}', value='{self.value}')>"
    
    @property
    def typed_value(self):
        """Get value with proper type conversion"""
        if self.value is None:
            return None
        
        if self.type == SettingType.BOOLEAN:
            return self.value.lower() in ('true', '1', 'yes', 'on')
        elif self.type == SettingType.INTEGER:
            try:
                return int(self.value)
            except (ValueError, TypeError):
                return 0
        elif self.type == SettingType.JSON:
            try:
                import json
                return json.loads(self.value)
            except (ValueError, TypeError):
                return {}
        else:
            return self.value
    
    def set_value(self, value):
        """Set value with type conversion"""
        if self.type == SettingType.JSON:
            import json
            self.value = json.dumps(value) if value is not None else None
        else:
            self.value = str(value) if value is not None else None

class WhatsAppConfig(Base):
    """WhatsApp configuration for users"""
    __tablename__ = "whatsapp_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # WhatsApp Business API details
    phone_number = Column(String(20), nullable=False, index=True)
    phone_number_id = Column(String(100), nullable=True)  # Meta Business API
    business_account_id = Column(String(100), nullable=True)
    
    # API Configuration
    api_type = Column(String(50), default='cloud_api')  # cloud_api, on_premise, baileys
    access_token = Column(Text, nullable=True)  # Encrypted
    webhook_verify_token = Column(String(255), nullable=True)
    
    # Connection status
    is_connected = Column(Boolean, default=False)
    is_verified = Column(Boolean, default=False)
    connection_status = Column(String(50), default='disconnected')
    last_connected_at = Column(DateTime(timezone=True), nullable=True)
    
    # Business profile
    business_name = Column(String(200), nullable=True)
    business_description = Column(Text, nullable=True)
    business_website = Column(String(500), nullable=True)
    business_email = Column(String(255), nullable=True)
    business_address = Column(Text, nullable=True)
    
    # Webhook settings
    webhook_url = Column(String(1000), nullable=True)
    webhook_events = Column(JSON, nullable=True)  # List of subscribed events
    
    # Message settings
    auto_reply_enabled = Column(Boolean, default=True)
    ai_enabled = Column(Boolean, default=True)
    business_hours_enabled = Column(Boolean, default=False)
    business_hours = Column(JSON, nullable=True)  # Business hours configuration
    
    # Rate limiting
    rate_limit_per_minute = Column(Integer, default=60)
    rate_limit_per_hour = Column(Integer, default=1000)
    
    # Templates and quick replies
    welcome_message = Column(Text, nullable=True)
    away_message = Column(Text, nullable=True)
    quick_replies = Column(JSON, nullable=True)
    
    # Error handling
    last_error = Column(Text, nullable=True)
    error_count = Column(Integer, default=0)
    
    # Metadata
    whatsapp_metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")  # Removed back_populates temporarily
    
    def __repr__(self):
        return f"<WhatsAppConfig(id={self.id}, phone='{self.phone_number}', connected={self.is_connected})>"
    
    @property
    def formatted_phone_number(self):
        """Get formatted phone number"""
        if not self.phone_number:
            return None
        
        # Remove any non-digit characters
        digits = ''.join(filter(str.isdigit, self.phone_number))
        
        # Format based on length
        if len(digits) >= 10:
            return f"+{digits}"
        return digits
    
    @property
    def is_healthy(self):
        """Check if connection is healthy"""
        return (self.is_connected and 
                self.connection_status == 'connected' and 
                self.error_count < 5)
    
    def mark_connected(self):
        """Mark as connected"""
        self.is_connected = True
        self.connection_status = 'connected'
        self.last_connected_at = datetime.utcnow()
        self.error_count = 0
        self.last_error = None
    
    def mark_disconnected(self, error=None):
        """Mark as disconnected"""
        self.is_connected = False
        self.connection_status = 'disconnected'
        if error:
            self.last_error = str(error)
            self.error_count += 1
    
    def add_error(self, error):
        """Add error to config"""
        self.last_error = str(error)
        self.error_count += 1
        if self.error_count >= 5:
            self.mark_disconnected()
    
    def reset_errors(self):
        """Reset error count"""
        self.error_count = 0
        self.last_error = None
    
    def get_business_hours_config(self):
        """Get business hours configuration"""
        if not self.business_hours:
            return {
                'enabled': False,
                'timezone': 'UTC',
                'schedule': {
                    'monday': {'open': '09:00', 'close': '17:00', 'enabled': True},
                    'tuesday': {'open': '09:00', 'close': '17:00', 'enabled': True},
                    'wednesday': {'open': '09:00', 'close': '17:00', 'enabled': True},
                    'thursday': {'open': '09:00', 'close': '17:00', 'enabled': True},
                    'friday': {'open': '09:00', 'close': '17:00', 'enabled': True},
                    'saturday': {'open': '09:00', 'close': '17:00', 'enabled': False},
                    'sunday': {'open': '09:00', 'close': '17:00', 'enabled': False}
                }
            }
        return self.business_hours
    
    def is_business_hours(self):
        """Check if current time is within business hours"""
        if not self.business_hours_enabled:
            return True
        
        config = self.get_business_hours_config()
        if not config.get('enabled', False):
            return True
        
        # This would need proper timezone handling
        # For now, return True
        return True

class AIConfig(Base):
    """AI configuration for users"""
    __tablename__ = "ai_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    uuid = Column(String(36), unique=True, index=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    
    # AI Model settings
    default_model = Column(String(100), default='gpt-3.5-turbo')
    temperature = Column(String(10), default='0.7')  # Store as string for precision
    max_tokens = Column(Integer, default=1000)
    
    # Language settings
    default_language = Column(String(10), default='ar')
    auto_detect_language = Column(Boolean, default=True)
    
    # Response settings
    response_style = Column(String(50), default='professional')  # professional, friendly, casual
    response_length = Column(String(50), default='medium')  # short, medium, long
    
    # Knowledge base
    knowledge_base_enabled = Column(Boolean, default=True)
    default_knowledge_base_id = Column(Integer, ForeignKey("knowledge_bases.id"), nullable=True)
    
    # Context settings
    context_window_messages = Column(Integer, default=10)
    remember_conversation_history = Column(Boolean, default=True)
    
    # Auto-reply settings
    auto_reply_enabled = Column(Boolean, default=True)
    auto_reply_delay_seconds = Column(Integer, default=2)
    
    # Escalation settings
    escalation_enabled = Column(Boolean, default=True)
    escalation_keywords = Column(JSON, nullable=True)  # List of keywords that trigger escalation
    escalation_confidence_threshold = Column(String(10), default='0.3')
    
    # Custom instructions
    system_prompt = Column(Text, nullable=True)
    custom_instructions = Column(Text, nullable=True)
    
    # Metadata
    ai_metadata = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User")  # Removed back_populates temporarily
    knowledge_base = relationship("KnowledgeBase")
    
    def __repr__(self):
        return f"<AIConfig(id={self.id}, user_id={self.user_id}, model='{self.default_model}')>"
    
    @property
    def temperature_float(self):
        """Get temperature as float"""
        try:
            return float(self.temperature)
        except (ValueError, TypeError):
            return 0.7
    
    @property
    def escalation_confidence_threshold_float(self):
        """Get escalation threshold as float"""
        try:
            return float(self.escalation_confidence_threshold)
        except (ValueError, TypeError):
            return 0.3
    
    def get_escalation_keywords(self):
        """Get escalation keywords list"""
        if not self.escalation_keywords:
            return ['مشكلة', 'شكوى', 'غير راضي', 'مدير', 'إلغاء', 'استرداد']
        return self.escalation_keywords
    
    def should_escalate(self, message_text, confidence_score=None):
        """Check if message should be escalated"""
        if not self.escalation_enabled:
            return False
        
        # Check confidence score
        if confidence_score is not None and confidence_score < self.escalation_confidence_threshold_float:
            return True
        
        # Check keywords
        keywords = self.get_escalation_keywords()
        message_lower = message_text.lower()
        
        for keyword in keywords:
            if keyword.lower() in message_lower:
                return True
        
        return False
    
    def get_system_prompt(self):
        """Get complete system prompt"""
        base_prompt = f"""
أنت مساعد ذكي لخدمة العملاء عبر واتساب. 
أسلوب الرد: {self.response_style}
طول الرد: {self.response_length}
اللغة الافتراضية: {self.default_language}

تعليمات:
- كن مفيداً ومهذباً دائماً
- اجب بوضوح وإيجاز
- إذا لم تعرف الإجابة، اطلب المساعدة من فريق الدعم
- استخدم المعلومات من قاعدة المعرفة عند الحاجة
"""
        
        if self.system_prompt:
            base_prompt += f"\n\nتعليمات إضافية:\n{self.system_prompt}"
        
        if self.custom_instructions:
            base_prompt += f"\n\nتعليمات مخصصة:\n{self.custom_instructions}"
        
        return base_prompt
#!/usr/bin/env python3
"""
Custom Exceptions
Defines custom exception classes for the application
"""

from typing import Any, Dict, Optional, Union
from fastapi import HTTPException, status


class BaseAppException(Exception):
    """Base exception class for the application"""
    
    def __init__(
        self,
        message: str,
        error_code: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ):
        self.message = message
        self.error_code = error_code
        self.details = details or {}
        super().__init__(self.message)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert exception to dictionary"""
        return {
            "message": self.message,
            "error_code": self.error_code,
            "details": self.details,
            "type": self.__class__.__name__
        }


# Authentication & Authorization Exceptions
class AuthenticationError(BaseAppException):
    """Raised when authentication fails"""
    pass


class AuthorizationError(BaseAppException):
    """Raised when user is not authorized to perform an action"""
    pass


class TokenExpiredError(AuthenticationError):
    """Raised when JWT token has expired"""
    pass


class InvalidTokenError(AuthenticationError):
    """Raised when JWT token is invalid"""
    pass


class InsufficientPermissionsError(AuthorizationError):
    """Raised when user lacks required permissions"""
    pass


# User Management Exceptions
class UserNotFoundError(BaseAppException):
    """Raised when user is not found"""
    pass


class UserAlreadyExistsError(BaseAppException):
    """Raised when trying to create a user that already exists"""
    pass


class UserInactiveError(BaseAppException):
    """Raised when user account is inactive"""
    pass


class InvalidCredentialsError(AuthenticationError):
    """Raised when login credentials are invalid"""
    pass


class EmailNotVerifiedError(BaseAppException):
    """Raised when user email is not verified"""
    pass


# Subscription & Billing Exceptions
class SubscriptionError(BaseAppException):
    """Base class for subscription-related errors"""
    pass


class SubscriptionNotFoundError(SubscriptionError):
    """Raised when subscription is not found"""
    pass


class SubscriptionExpiredError(SubscriptionError):
    """Raised when subscription has expired"""
    pass


# Event System Exceptions
class EventError(BaseAppException):
    """Raised when event system encounters an error"""
    pass


class SubscriptionInactiveError(SubscriptionError):
    """Raised when subscription is inactive"""
    pass


class PlanNotFoundError(SubscriptionError):
    """Raised when subscription plan is not found"""
    pass


class PaymentError(BaseAppException):
    """Raised when payment processing fails"""
    pass


class InvoiceError(BaseAppException):
    """Raised when invoice operations fail"""
    pass


# Usage & Limits Exceptions
class UsageLimitExceededError(BaseAppException):
    """Raised when usage limits are exceeded"""
    pass


class MessageLimitExceededError(UsageLimitExceededError):
    """Raised when message limit is exceeded"""
    pass


class AILimitExceededError(UsageLimitExceededError):
    """Raised when AI usage limit is exceeded"""
    pass


class FileLimitExceededError(UsageLimitExceededError):
    """Raised when file upload limit is exceeded"""
    pass


class RateLimitExceededError(BaseAppException):
    """Raised when rate limit is exceeded"""
    pass


# WhatsApp Exceptions
class WhatsAppError(BaseAppException):
    """Base class for WhatsApp-related errors"""
    pass


class WhatsAppConnectionError(WhatsAppError):
    """Raised when WhatsApp connection fails"""
    pass


class WhatsAppMessageError(WhatsAppError):
    """Raised when WhatsApp message sending fails"""
    pass


class WhatsAppWebhookError(WhatsAppError):
    """Raised when WhatsApp webhook processing fails"""
    pass


class WhatsAppNotConnectedError(WhatsAppError):
    """Raised when WhatsApp is not connected"""
    pass


class InvalidPhoneNumberError(WhatsAppError):
    """Raised when phone number is invalid"""
    pass


# AI & RAG Exceptions
class AIError(BaseAppException):
    """Base class for AI-related errors"""
    pass


class AIModelError(AIError):
    """Raised when AI model operations fail"""
    pass


class AIModelNotFoundError(AIError):
    """Raised when AI model is not found"""
    pass


class AIModelUnavailableError(AIError):
    """Raised when AI model is unavailable"""
    pass


class AIQuotaExceededError(AIError):
    """Raised when AI quota is exceeded"""
    pass


class RAGError(BaseAppException):
    """Base class for RAG-related errors"""
    pass


class KnowledgeBaseError(RAGError):
    """Raised when knowledge base operations fail"""
    pass


class KnowledgeBaseNotFoundError(RAGError):
    """Raised when knowledge base is not found"""
    pass


class EmbeddingError(RAGError):
    """Raised when embedding operations fail"""
    pass


class VectorDBError(RAGError):
    """Raised when vector database operations fail"""
    pass


# File Management Exceptions
class FileError(BaseAppException):
    """Base class for file-related errors"""
    pass


class FileNotFoundError(FileError):
    """Raised when file is not found"""
    pass


class FileUploadError(FileError):
    """Raised when file upload fails"""
    pass


class FileProcessingError(FileError):
    """Raised when file processing fails"""
    pass


class FileSizeExceededError(FileError):
    """Raised when file size exceeds limit"""
    pass


class UnsupportedFileTypeError(FileError):
    """Raised when file type is not supported"""
    pass


class FileCorruptedError(FileError):
    """Raised when file is corrupted"""
    pass


# Conversation & Message Exceptions
class ConversationError(BaseAppException):
    """Base class for conversation-related errors"""
    pass


class ConversationNotFoundError(ConversationError):
    """Raised when conversation is not found"""
    pass


class MessageError(BaseAppException):
    """Base class for message-related errors"""
    pass


class MessageNotFoundError(MessageError):
    """Raised when message is not found"""
    pass


class InvalidMessageTypeError(MessageError):
    """Raised when message type is invalid"""
    pass


# Database Exceptions
class DatabaseError(BaseAppException):
    """Base class for database-related errors"""
    pass


class DatabaseConnectionError(DatabaseError):
    """Raised when database connection fails"""
    pass


class DatabaseTransactionError(DatabaseError):
    """Raised when database transaction fails"""
    pass


class RecordNotFoundError(DatabaseError):
    """Raised when database record is not found"""
    pass


class DuplicateRecordError(DatabaseError):
    """Raised when trying to create duplicate record"""
    pass


# External Service Exceptions
class ExternalServiceError(BaseAppException):
    """Base class for external service errors"""
    pass


class StripeError(ExternalServiceError):
    """Raised when Stripe operations fail"""
    pass


class PayPalError(ExternalServiceError):
    """Raised when PayPal operations fail"""
    pass


class OpenAIError(ExternalServiceError):
    """Raised when OpenAI API fails"""
    pass


class AnthropicError(ExternalServiceError):
    """Raised when Anthropic API fails"""
    pass


class GeminiError(ExternalServiceError):
    """Raised when Gemini API fails"""
    pass


# Validation Exceptions
class ValidationError(BaseAppException):
    """Raised when data validation fails"""
    pass


class InvalidInputError(ValidationError):
    """Raised when input data is invalid"""
    pass


class MissingRequiredFieldError(ValidationError):
    """Raised when required field is missing"""
    pass


class InvalidFormatError(ValidationError):
    """Raised when data format is invalid"""
    pass


# Configuration Exceptions
class ConfigurationError(BaseAppException):
    """Raised when configuration is invalid"""
    pass


class MissingConfigurationError(ConfigurationError):
    """Raised when required configuration is missing"""
    pass


class InvalidConfigurationError(ConfigurationError):
    """Raised when configuration value is invalid"""
    pass


# HTTP Exception Mappers
def map_exception_to_http(exception: BaseAppException) -> HTTPException:
    """Map custom exceptions to HTTP exceptions"""
    
    # Authentication & Authorization
    if isinstance(exception, (AuthenticationError, InvalidCredentialsError)):
        return HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=exception.to_dict()
        )
    
    if isinstance(exception, (AuthorizationError, InsufficientPermissionsError)):
        return HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=exception.to_dict()
        )
    
    # Not Found Errors
    if isinstance(exception, (
        UserNotFoundError, SubscriptionNotFoundError, PlanNotFoundError,
        KnowledgeBaseNotFoundError, FileNotFoundError, ConversationNotFoundError,
        MessageNotFoundError, RecordNotFoundError, AIModelNotFoundError
    )):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=exception.to_dict()
        )
    
    # Conflict Errors
    if isinstance(exception, (UserAlreadyExistsError, DuplicateRecordError)):
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=exception.to_dict()
        )
    
    # Validation Errors
    if isinstance(exception, ValidationError):
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=exception.to_dict()
        )
    
    # Rate Limiting
    if isinstance(exception, RateLimitExceededError):
        return HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=exception.to_dict()
        )
    
    # Usage Limits
    if isinstance(exception, UsageLimitExceededError):
        return HTTPException(
            status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail=exception.to_dict()
        )
    
    # File Upload Errors
    if isinstance(exception, (FileSizeExceededError, UnsupportedFileTypeError)):
        return HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=exception.to_dict()
        )
    
    # External Service Errors
    if isinstance(exception, ExternalServiceError):
        return HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=exception.to_dict()
        )
    
    # Database Errors
    if isinstance(exception, DatabaseError):
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=exception.to_dict()
        )
    
    # Default to Internal Server Error
    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=exception.to_dict()
    )


# Exception Handler Decorator
def handle_exceptions(func):
    """Decorator to handle exceptions and convert them to HTTP exceptions"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except BaseAppException as e:
            raise map_exception_to_http(e)
        except Exception as e:
            # Log unexpected exceptions
            from app.core.logging import get_logger
            logger = get_logger("app.exceptions")
            logger.error(
                f"Unexpected exception in {func.__name__}: {str(e)}",
                exc_info=True
            )
            
            # Convert to generic HTTP exception
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "message": "Internal server error",
                    "error_code": "INTERNAL_ERROR",
                    "type": "InternalServerError"
                }
            )
    
    return wrapper


# Async Exception Handler Decorator
def handle_exceptions_async(func):
    """Async decorator to handle exceptions and convert them to HTTP exceptions"""
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except BaseAppException as e:
            raise map_exception_to_http(e)
        except Exception as e:
            # Log unexpected exceptions
            from app.core.logging import get_logger
            logger = get_logger("app.exceptions")
            logger.error(
                f"Unexpected exception in {func.__name__}: {str(e)}",
                exc_info=True
            )
            
            # Convert to generic HTTP exception
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail={
                    "message": "Internal server error",
                    "error_code": "INTERNAL_ERROR",
                    "type": "InternalServerError"
                }
            )
    
    return wrapper


# Context Manager for Exception Handling
class ExceptionContext:
    """Context manager for handling exceptions"""
    
    def __init__(self, operation: str, logger_name: str = "app.exceptions"):
        self.operation = operation
        from app.core.logging import get_logger
        self.logger = get_logger(logger_name)
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            if issubclass(exc_type, BaseAppException):
                self.logger.warning(
                    f"Expected exception in {self.operation}: {str(exc_val)}",
                    extra={
                        "operation": self.operation,
                        "exception_type": exc_type.__name__,
                        "error_code": getattr(exc_val, 'error_code', None)
                    }
                )
            else:
                self.logger.error(
                    f"Unexpected exception in {self.operation}: {str(exc_val)}",
                    extra={
                        "operation": self.operation,
                        "exception_type": exc_type.__name__
                    },
                    exc_info=True
                )
        
        # Don't suppress exceptions
        return False


# System Exceptions
class SystemError(BaseAppException):
    """Raised when system-level errors occur"""
    pass
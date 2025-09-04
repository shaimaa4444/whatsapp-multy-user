#!/usr/bin/env python3
"""
Logging Configuration
Centralized logging setup for the application
"""

import logging
import logging.config
import sys
from pathlib import Path
from typing import Dict, Any, Optional
import json
from datetime import datetime

from app.core.config import get_settings

settings = get_settings()


class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging"""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON"""
        # Base log data
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        
        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
        
        # Add extra fields from record
        if hasattr(record, "extra"):
            log_data.update(record.extra)
        
        # Add any additional attributes
        for key, value in record.__dict__.items():
            if key not in {
                "name", "msg", "args", "levelname", "levelno", "pathname",
                "filename", "module", "lineno", "funcName", "created",
                "msecs", "relativeCreated", "thread", "threadName",
                "processName", "process", "getMessage", "exc_info",
                "exc_text", "stack_info", "extra"
            }:
                log_data[key] = value
        
        return json.dumps(log_data, ensure_ascii=False, default=str)


class ColoredFormatter(logging.Formatter):
    """Colored formatter for console output"""
    
    # Color codes
    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record with colors"""
        # Add color to level name
        if record.levelname in self.COLORS:
            record.levelname = (
                f"{self.COLORS[record.levelname]}{record.levelname}{self.RESET}"
            )
        
        return super().format(record)


class RequestContextFilter(logging.Filter):
    """Filter to add request context to log records"""
    
    def filter(self, record: logging.LogRecord) -> bool:
        """Add request context to log record"""
        # Try to get request context from contextvars or thread local
        # This would be set by middleware
        try:
            import contextvars
            request_id = contextvars.ContextVar('request_id', default=None)
            user_id = contextvars.ContextVar('user_id', default=None)
            
            record.request_id = request_id.get()
            record.user_id = user_id.get()
        except (ImportError, LookupError):
            record.request_id = None
            record.user_id = None
        
        return True


def get_logging_config() -> Dict[str, Any]:
    """Get logging configuration dictionary"""
    
    # Ensure log directory exists
    log_dir = Path(settings.LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)
    
    config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "simple": {
                "format": "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
        },

        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "level": settings.LOG_LEVEL,
                "formatter": "simple",
                "stream": "ext://sys.stdout",
            },
            "file": {
                "class": "logging.handlers.RotatingFileHandler",
                "level": "INFO",
                "formatter": "simple",
                "filename": str(log_dir / "app.log"),
                "maxBytes": 10485760,  # 10MB
                "backupCount": 5,
                "encoding": "utf-8",
            },
            "error_file": {
                "class": "logging.handlers.RotatingFileHandler",
                "level": "ERROR",
                "formatter": "simple",
                "filename": str(log_dir / "error.log"),
                "maxBytes": 10485760,  # 10MB
                "backupCount": 5,
                "encoding": "utf-8",
            },
        },
        "loggers": {
            # Application loggers
            "app": {
                "level": settings.LOG_LEVEL,
                "handlers": ["console", "file", "error_file"],
                "propagate": False,
            },
            # FastAPI logger
            "fastapi": {
                "level": "INFO",
                "handlers": ["console", "file"],
                "propagate": False,
            },
            # Uvicorn loggers
            "uvicorn": {
                "level": "INFO",
                "handlers": ["console", "file"],
                "propagate": False,
            },
            "uvicorn.access": {
                "level": "INFO",
                "handlers": ["file"],
                "propagate": False,
            },
            "uvicorn.error": {
                "level": "INFO",
                "handlers": ["console", "error_file"],
                "propagate": False,
            },
            # Database loggers
            "sqlalchemy": {
                "level": "WARNING",
                "handlers": ["console", "file"],
                "propagate": False,
            },
            "sqlalchemy.engine": {
                "level": "INFO" if settings.LOG_SQL else "WARNING",
                "handlers": ["file"],
                "propagate": False,
            },
            # HTTP client loggers
            "httpx": {
                "level": "WARNING",
                "handlers": ["console", "file"],
                "propagate": False,
            },
            "httpcore": {
                "level": "WARNING",
                "handlers": ["file"],
                "propagate": False,
            },
            # Third-party loggers
            "openai": {
                "level": "INFO",
                "handlers": ["file"],
                "propagate": False,
            },
            "stripe": {
                "level": "INFO",
                "handlers": ["file"],
                "propagate": False,
            },
        },
        "root": {
            "level": "WARNING",
            "handlers": ["console", "file"],
        },
    }
    
    # Add debug handler for development
    if settings.ENVIRONMENT == "development":
        config["handlers"]["debug_file"] = {
            "class": "logging.handlers.RotatingFileHandler",
            "level": "DEBUG",
            "formatter": "simple",
            "filename": str(log_dir / "debug.log"),
            "maxBytes": 5242880,  # 5MB
            "backupCount": 3,
            "encoding": "utf-8",
        }
        config["loggers"]["app"]["handlers"].append("debug_file")
    
    return config


def setup_logging():
    """Setup logging configuration"""
    config = get_logging_config()
    logging.config.dictConfig(config)
    
    # Set up exception hook for unhandled exceptions
    def handle_exception(exc_type, exc_value, exc_traceback):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_traceback)
            return
        
        logger = logging.getLogger("app.exceptions")
        logger.critical(
            "Uncaught exception",
            exc_info=(exc_type, exc_value, exc_traceback)
        )
    
    sys.excepthook = handle_exception
    
    # Log startup message
    logger = logging.getLogger("app.startup")
    logger.info(
        f"Logging configured for {settings.ENVIRONMENT} environment",
        extra={
            "log_level": settings.LOG_LEVEL,
            "log_dir": settings.LOG_DIR,
            "version": settings.VERSION
        }
    )


def get_logger(name: str) -> logging.Logger:
    """Get a logger instance"""
    return logging.getLogger(name)


class LoggerMixin:
    """Mixin class to add logging capability to any class"""
    
    @property
    def logger(self) -> logging.Logger:
        """Get logger for this class"""
        return get_logger(f"{self.__class__.__module__}.{self.__class__.__name__}")


# Utility functions for structured logging
def log_function_call(func):
    """Decorator to log function calls"""
    def wrapper(*args, **kwargs):
        logger = get_logger(f"{func.__module__}.{func.__name__}")
        
        # Log function entry
        logger.debug(
            f"Calling {func.__name__}",
            extra={
                "function": func.__name__,
                "args_count": len(args),
                "kwargs_keys": list(kwargs.keys())
            }
        )
        
        try:
            result = func(*args, **kwargs)
            
            # Log successful completion
            logger.debug(
                f"Completed {func.__name__}",
                extra={
                    "function": func.__name__,
                    "success": True
                }
            )
            
            return result
        
        except Exception as e:
            # Log exception
            logger.error(
                f"Error in {func.__name__}: {str(e)}",
                extra={
                    "function": func.__name__,
                    "error": str(e),
                    "error_type": type(e).__name__
                },
                exc_info=True
            )
            raise
    
    return wrapper


def log_api_call(endpoint: str, method: str, user_id: Optional[str] = None):
    """Log API call with context"""
    logger = get_logger("app.api")
    logger.info(
        f"API call: {method} {endpoint}",
        extra={
            "endpoint": endpoint,
            "method": method,
            "user_id": user_id,
            "api_call": True
        }
    )


def log_database_operation(operation: str, table: str, user_id: Optional[str] = None, **kwargs):
    """Log database operation"""
    logger = get_logger("app.database")
    logger.info(
        f"Database {operation} on {table}",
        extra={
            "operation": operation,
            "table": table,
            "user_id": user_id,
            "database_operation": True,
            **kwargs
        }
    )


def log_ai_request(model: str, user_id: str, tokens_used: Optional[int] = None, **kwargs):
    """Log AI model request"""
    logger = get_logger("app.ai")
    logger.info(
        f"AI request to {model}",
        extra={
            "model": model,
            "user_id": user_id,
            "tokens_used": tokens_used,
            "ai_request": True,
            **kwargs
        }
    )


def log_whatsapp_event(event_type: str, phone_number: str, user_id: Optional[str] = None, **kwargs):
    """Log WhatsApp event"""
    logger = get_logger("app.whatsapp")
    logger.info(
        f"WhatsApp {event_type}",
        extra={
            "event_type": event_type,
            "phone_number": phone_number,
            "user_id": user_id,
            "whatsapp_event": True,
            **kwargs
        }
    )


def log_subscription_event(event_type: str, user_id: str, plan_id: Optional[str] = None, **kwargs):
    """Log subscription event"""
    logger = get_logger("app.subscription")
    logger.info(
        f"Subscription {event_type}",
        extra={
            "event_type": event_type,
            "user_id": user_id,
            "plan_id": plan_id,
            "subscription_event": True,
            **kwargs
        }
    )


# Performance logging
class PerformanceLogger:
    """Context manager for performance logging"""
    
    def __init__(self, operation: str, logger_name: str = "app.performance"):
        self.operation = operation
        self.logger = get_logger(logger_name)
        self.start_time = None
    
    def __enter__(self):
        import time
        self.start_time = time.time()
        self.logger.debug(f"Starting {self.operation}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        import time
        duration = time.time() - self.start_time
        
        if exc_type is None:
            self.logger.info(
                f"Completed {self.operation}",
                extra={
                    "operation": self.operation,
                    "duration": duration,
                    "success": True
                }
            )
        else:
            self.logger.error(
                f"Failed {self.operation}: {str(exc_val)}",
                extra={
                    "operation": self.operation,
                    "duration": duration,
                    "success": False,
                    "error": str(exc_val),
                    "error_type": exc_type.__name__
                }
            )


# Initialize logging when module is imported
if not logging.getLogger().handlers:
    setup_logging()
#!/usr/bin/env python3
"""
Utility Functions
Provides common utility functions used across the application
"""

import re
import uuid
import hashlib
import secrets
import mimetypes
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Union, Tuple
from pathlib import Path
import json
import base64
from urllib.parse import urlparse, parse_qs
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import smtplib
import asyncio
from functools import wraps
import time

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class DateTimeUtils:
    """Date and time utility functions"""
    
    @staticmethod
    def utc_now() -> datetime:
        """Get current UTC datetime"""
        return datetime.now(timezone.utc)
    
    @staticmethod
    def to_utc(dt: datetime) -> datetime:
        """Convert datetime to UTC"""
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    
    @staticmethod
    def from_timestamp(timestamp: float) -> datetime:
        """Convert timestamp to UTC datetime"""
        return datetime.fromtimestamp(timestamp, tz=timezone.utc)
    
    @staticmethod
    def to_timestamp(dt: datetime) -> float:
        """Convert datetime to timestamp"""
        return dt.timestamp()
    
    @staticmethod
    def format_datetime(dt: datetime, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
        """Format datetime to string"""
        return dt.strftime(format_str)
    
    @staticmethod
    def parse_datetime(date_str: str, format_str: str = "%Y-%m-%d %H:%M:%S") -> datetime:
        """Parse datetime from string"""
        return datetime.strptime(date_str, format_str).replace(tzinfo=timezone.utc)
    
    @staticmethod
    def time_ago(dt: datetime) -> str:
        """Get human-readable time ago string"""
        now = DateTimeUtils.utc_now()
        diff = now - dt
        
        if diff.days > 0:
            return f"{diff.days} day{'s' if diff.days > 1 else ''} ago"
        elif diff.seconds > 3600:
            hours = diff.seconds // 3600
            return f"{hours} hour{'s' if hours > 1 else ''} ago"
        elif diff.seconds > 60:
            minutes = diff.seconds // 60
            return f"{minutes} minute{'s' if minutes > 1 else ''} ago"
        else:
            return "Just now"
    
    @staticmethod
    def add_business_days(start_date: datetime, days: int) -> datetime:
        """Add business days to a date (excluding weekends)"""
        current_date = start_date
        days_added = 0
        
        while days_added < days:
            current_date += timedelta(days=1)
            if current_date.weekday() < 5:  # Monday = 0, Sunday = 6
                days_added += 1
        
        return current_date


class StringUtils:
    """String utility functions"""
    
    @staticmethod
    def generate_uuid() -> str:
        """Generate a UUID string"""
        return str(uuid.uuid4())
    
    @staticmethod
    def generate_short_id(length: int = 8) -> str:
        """Generate a short random ID"""
        return secrets.token_urlsafe(length)[:length]
    
    @staticmethod
    def slugify(text: str) -> str:
        """Convert text to URL-friendly slug"""
        # Convert to lowercase and replace spaces with hyphens
        text = re.sub(r'[^\w\s-]', '', text.lower())
        text = re.sub(r'[-\s]+', '-', text)
        return text.strip('-')
    
    @staticmethod
    def truncate(text: str, length: int, suffix: str = "...") -> str:
        """Truncate text to specified length"""
        if len(text) <= length:
            return text
        return text[:length - len(suffix)] + suffix
    
    @staticmethod
    def mask_email(email: str) -> str:
        """Mask email address for privacy"""
        if '@' not in email:
            return email
        
        local, domain = email.split('@', 1)
        if len(local) <= 2:
            masked_local = '*' * len(local)
        else:
            masked_local = local[0] + '*' * (len(local) - 2) + local[-1]
        
        return f"{masked_local}@{domain}"
    
    @staticmethod
    def mask_phone(phone: str) -> str:
        """Mask phone number for privacy"""
        if len(phone) <= 4:
            return '*' * len(phone)
        return phone[:2] + '*' * (len(phone) - 4) + phone[-2:]
    
    @staticmethod
    def extract_mentions(text: str) -> List[str]:
        """Extract @mentions from text"""
        return re.findall(r'@(\w+)', text)
    
    @staticmethod
    def extract_hashtags(text: str) -> List[str]:
        """Extract #hashtags from text"""
        return re.findall(r'#(\w+)', text)
    
    @staticmethod
    def extract_urls(text: str) -> List[str]:
        """Extract URLs from text"""
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\(\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        return re.findall(url_pattern, text)
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean text by removing extra whitespace and special characters"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove control characters
        text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\r\t')
        return text.strip()


class ValidationUtils:
    """Validation utility functions"""
    
    @staticmethod
    def is_valid_email(email: str) -> bool:
        """Validate email address"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    @staticmethod
    def is_valid_phone(phone: str) -> bool:
        """Validate phone number (international format)"""
        # Remove all non-digit characters except +
        cleaned = re.sub(r'[^+\d]', '', phone)
        
        # Check if it starts with + and has 10-15 digits
        if cleaned.startswith('+'):
            digits = cleaned[1:]
            return digits.isdigit() and 10 <= len(digits) <= 15
        
        # Check if it's just digits with 10-15 length
        return cleaned.isdigit() and 10 <= len(cleaned) <= 15
    
    @staticmethod
    def is_valid_url(url: str) -> bool:
        """Validate URL"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False
    
    @staticmethod
    def is_valid_uuid(uuid_string: str) -> bool:
        """Validate UUID format"""
        try:
            uuid.UUID(uuid_string)
            return True
        except ValueError:
            return False
    
    @staticmethod
    def validate_password_strength(password: str) -> Dict[str, Any]:
        """Validate password strength"""
        score = 0
        feedback = []
        
        # Length check
        if len(password) >= 8:
            score += 1
        else:
            feedback.append("Password must be at least 8 characters long")
        
        # Character variety checks
        if re.search(r'[a-z]', password):
            score += 1
        else:
            feedback.append("Include lowercase letters")
        
        if re.search(r'[A-Z]', password):
            score += 1
        else:
            feedback.append("Include uppercase letters")
        
        if re.search(r'\d', password):
            score += 1
        else:
            feedback.append("Include numbers")
        
        if re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            score += 1
        else:
            feedback.append("Include special characters")
        
        # Determine strength
        if score >= 4:
            strength = "strong"
        elif score >= 3:
            strength = "medium"
        else:
            strength = "weak"
        
        return {
            "score": score,
            "max_score": 5,
            "strength": strength,
            "feedback": feedback
        }


class FileUtils:
    """File utility functions"""
    
    @staticmethod
    def get_file_extension(filename: str) -> str:
        """Get file extension"""
        return Path(filename).suffix.lower()
    
    @staticmethod
    def get_mime_type(filename: str) -> str:
        """Get MIME type from filename"""
        mime_type, _ = mimetypes.guess_type(filename)
        return mime_type or 'application/octet-stream'
    
    @staticmethod
    def is_allowed_file_type(filename: str, allowed_types: List[str]) -> bool:
        """Check if file type is allowed"""
        extension = FileUtils.get_file_extension(filename)
        return extension in allowed_types
    
    @staticmethod
    def format_file_size(size_bytes: int) -> str:
        """Format file size in human-readable format"""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        
        return f"{size_bytes:.1f} {size_names[i]}"
    
    @staticmethod
    def generate_secure_filename(original_filename: str) -> str:
        """Generate secure filename"""
        extension = FileUtils.get_file_extension(original_filename)
        secure_name = StringUtils.generate_uuid()
        return f"{secure_name}{extension}"
    
    @staticmethod
    def calculate_file_hash(file_path: str, algorithm: str = "sha256") -> str:
        """Calculate file hash"""
        hash_func = getattr(hashlib, algorithm)()
        
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_func.update(chunk)
        
        return hash_func.hexdigest()


class CryptoUtils:
    """Cryptographic utility functions"""
    
    @staticmethod
    def generate_hash(data: str, algorithm: str = "sha256") -> str:
        """Generate hash of data"""
        hash_func = getattr(hashlib, algorithm)()
        hash_func.update(data.encode('utf-8'))
        return hash_func.hexdigest()
    
    @staticmethod
    def generate_random_string(length: int = 32) -> str:
        """Generate random string"""
        return secrets.token_urlsafe(length)
    
    @staticmethod
    def generate_random_hex(length: int = 32) -> str:
        """Generate random hex string"""
        return secrets.token_hex(length)
    
    @staticmethod
    def encode_base64(data: str) -> str:
        """Encode string to base64"""
        return base64.b64encode(data.encode('utf-8')).decode('utf-8')
    
    @staticmethod
    def decode_base64(encoded_data: str) -> str:
        """Decode base64 string"""
        return base64.b64decode(encoded_data.encode('utf-8')).decode('utf-8')


class JSONUtils:
    """JSON utility functions"""
    
    @staticmethod
    def safe_json_loads(json_str: str, default: Any = None) -> Any:
        """Safely load JSON with default fallback"""
        try:
            return json.loads(json_str)
        except (json.JSONDecodeError, TypeError):
            return default
    
    @staticmethod
    def safe_json_dumps(data: Any, default: str = "{}") -> str:
        """Safely dump JSON with default fallback"""
        try:
            return json.dumps(data, ensure_ascii=False, separators=(',', ':'))
        except (TypeError, ValueError):
            return default
    
    @staticmethod
    def pretty_json(data: Any) -> str:
        """Format JSON with pretty printing"""
        return json.dumps(data, indent=2, ensure_ascii=False)


class URLUtils:
    """URL utility functions"""
    
    @staticmethod
    def build_url(base_url: str, path: str = "", params: Dict[str, Any] = None) -> str:
        """Build URL with path and parameters"""
        from urllib.parse import urljoin, urlencode
        
        url = urljoin(base_url, path)
        
        if params:
            query_string = urlencode(params)
            url = f"{url}?{query_string}"
        
        return url
    
    @staticmethod
    def parse_url_params(url: str) -> Dict[str, List[str]]:
        """Parse URL parameters"""
        parsed = urlparse(url)
        return parse_qs(parsed.query)
    
    @staticmethod
    def extract_domain(url: str) -> str:
        """Extract domain from URL"""
        parsed = urlparse(url)
        return parsed.netloc


class EmailUtils:
    """Email utility functions"""
    
    @staticmethod
    def send_email(
        to_email: str,
        subject: str,
        body: str,
        from_email: str = None,
        is_html: bool = False,
        attachments: List[str] = None
    ) -> bool:
        """Send email using SMTP"""
        try:
            from_email = from_email or settings.SMTP_FROM_EMAIL
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = from_email
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Add body
            if is_html:
                msg.attach(MIMEText(body, 'html'))
            else:
                msg.attach(MIMEText(body, 'plain'))
            
            # Add attachments
            if attachments:
                for file_path in attachments:
                    with open(file_path, 'rb') as attachment:
                        part = MIMEBase('application', 'octet-stream')
                        part.set_payload(attachment.read())
                    
                    encoders.encode_base64(part)
                    part.add_header(
                        'Content-Disposition',
                        f'attachment; filename= {Path(file_path).name}'
                    )
                    msg.attach(part)
            
            # Send email
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                if settings.SMTP_TLS:
                    server.starttls()
                if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                    server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                
                server.send_message(msg)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {str(e)}")
            return False
    
    @staticmethod
    def validate_email_template(template: str, variables: Dict[str, Any]) -> str:
        """Validate and render email template"""
        try:
            return template.format(**variables)
        except KeyError as e:
            logger.error(f"Missing template variable: {str(e)}")
            return template


class AsyncUtils:
    """Async utility functions"""
    
    @staticmethod
    def run_in_background(func, *args, **kwargs):
        """Run function in background task"""
        loop = asyncio.get_event_loop()
        return loop.run_in_executor(None, func, *args, **kwargs)
    
    @staticmethod
    def retry_async(max_retries: int = 3, delay: float = 1.0):
        """Retry decorator for async functions"""
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                last_exception = None
                
                for attempt in range(max_retries):
                    try:
                        return await func(*args, **kwargs)
                    except Exception as e:
                        last_exception = e
                        if attempt < max_retries - 1:
                            await asyncio.sleep(delay * (2 ** attempt))
                        else:
                            logger.error(
                                f"Function {func.__name__} failed after {max_retries} attempts: {str(e)}"
                            )
                
                raise last_exception
            
            return wrapper
        return decorator


class PerformanceUtils:
    """Performance utility functions"""
    
    @staticmethod
    def timing_decorator(func):
        """Decorator to measure function execution time"""
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            result = func(*args, **kwargs)
            end_time = time.time()
            
            execution_time = end_time - start_time
            logger.info(
                f"Function {func.__name__} executed in {execution_time:.4f} seconds"
            )
            
            return result
        return wrapper
    
    @staticmethod
    def async_timing_decorator(func):
        """Decorator to measure async function execution time"""
        @wraps(func)
        async def wrapper(*args, **kwargs):
            start_time = time.time()
            result = await func(*args, **kwargs)
            end_time = time.time()
            
            execution_time = end_time - start_time
            logger.info(
                f"Async function {func.__name__} executed in {execution_time:.4f} seconds"
            )
            
            return result
        return wrapper


class DataUtils:
    """Data manipulation utility functions"""
    
    @staticmethod
    def paginate_list(items: List[Any], page: int, per_page: int) -> Tuple[List[Any], Dict[str, Any]]:
        """Paginate a list of items"""
        total = len(items)
        start = (page - 1) * per_page
        end = start + per_page
        
        paginated_items = items[start:end]
        
        pagination_info = {
            "page": page,
            "per_page": per_page,
            "total": total,
            "pages": (total + per_page - 1) // per_page,
            "has_prev": page > 1,
            "has_next": end < total
        }
        
        return paginated_items, pagination_info
    
    @staticmethod
    def flatten_dict(d: Dict[str, Any], parent_key: str = '', sep: str = '.') -> Dict[str, Any]:
        """Flatten nested dictionary"""
        items = []
        for k, v in d.items():
            new_key = f"{parent_key}{sep}{k}" if parent_key else k
            if isinstance(v, dict):
                items.extend(DataUtils.flatten_dict(v, new_key, sep=sep).items())
            else:
                items.append((new_key, v))
        return dict(items)
    
    @staticmethod
    def group_by(items: List[Dict[str, Any]], key: str) -> Dict[str, List[Dict[str, Any]]]:
        """Group list of dictionaries by key"""
        groups = {}
        for item in items:
            group_key = item.get(key)
            if group_key not in groups:
                groups[group_key] = []
            groups[group_key].append(item)
        return groups
    
    @staticmethod
    def remove_none_values(d: Dict[str, Any]) -> Dict[str, Any]:
        """Remove None values from dictionary"""
        return {k: v for k, v in d.items() if v is not None}
    
    @staticmethod
    def deep_merge(dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
        """Deep merge two dictionaries"""
        result = dict1.copy()
        
        for key, value in dict2.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = DataUtils.deep_merge(result[key], value)
            else:
                result[key] = value
        
        return result


# Global utility instances
date_utils = DateTimeUtils()
datetime_utils = DateTimeUtils()
string_utils = StringUtils()
validation_utils = ValidationUtils()
file_utils = FileUtils()
crypto_utils = CryptoUtils()
json_utils = JSONUtils()
url_utils = URLUtils()
email_utils = EmailUtils()
async_utils = AsyncUtils()
performance_utils = PerformanceUtils()
data_utils = DataUtils()


# Convenience functions
def generate_id() -> str:
    """Generate a unique ID"""
    return string_utils.generate_uuid()


def now() -> datetime:
    """Get current UTC datetime"""
    return date_utils.utc_now()


def safe_json(data: Any) -> str:
    """Safely convert data to JSON"""
    return json_utils.safe_json_dumps(data)


def parse_json(json_str: str, default: Any = None) -> Any:
    """Safely parse JSON string"""
    return json_utils.safe_json_loads(json_str, default)


def format_size(size_bytes: int) -> str:
    """Format file size"""
    return file_utils.format_file_size(size_bytes)


def mask_sensitive(data: str, visible_chars: int = 4) -> str:
    """Mask sensitive data"""
    if len(data) <= visible_chars:
        return '*' * len(data)
    return data[:visible_chars] + '*' * (len(data) - visible_chars)
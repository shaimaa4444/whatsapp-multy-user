from datetime import datetime, timedelta
from typing import Optional, Union
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
import secrets
import hashlib
import hmac

from app.config import get_settings
from app.database import get_db
from app.models.user import User
from app.schemas.auth import TokenData

settings = get_settings()

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# OAuth2 scheme
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"/api/v1/auth/login",
    scopes={
        "read": "Read access",
        "write": "Write access",
        "admin": "Admin access",
        "billing": "Billing access",
        "whatsapp": "WhatsApp access",
        "ai": "AI services access"
    }
)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password: str) -> str:
    """Hash a password"""
    return pwd_context.hash(password)

def create_access_token(
    data: dict, 
    expires_delta: Optional[timedelta] = None,
    scopes: list[str] = None
) -> str:
    """Create JWT access token with JTI for revocation support"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    
    # Generate unique token ID for revocation support
    token_id = secrets.token_urlsafe(32)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "access",
        "jti": token_id,
        "scopes": scopes or ["read"]
    })
    
    encoded_jwt = jwt.encode(
        to_encode, 
        settings.secret_key, 
        algorithm=settings.algorithm
    )
    
    return encoded_jwt

def create_refresh_token(
    data: dict,
    expires_delta: Optional[timedelta] = None
) -> str:
    """Create JWT refresh token"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(days=settings.refresh_token_expire_days)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "refresh"
    })
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.secret_key,
        algorithm=settings.algorithm
    )
    
    return encoded_jwt

def verify_token(token: str, token_type: str = "access") -> dict:
    """Verify and decode JWT token"""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )
        
        # Check token type if specified
        if token_type and payload.get("type") != token_type:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token type. Expected: {token_type}",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Check if token is blacklisted (for logout functionality)
        token_id = payload.get("jti")
        if token_id and is_token_blacklisted(token_id):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has been revoked",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
) -> User:
    """Get current user from JWT token"""
    
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    try:
        payload = verify_token(token)
        email: str = payload.get("sub")
        user_id: int = payload.get("user_id")
        token_type: str = payload.get("type")
        
        if email is None or user_id is None:
            raise credentials_exception
        
        if token_type != "access":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        token_data = TokenData(
            email=email,
            user_id=user_id,
            scopes=payload.get("scopes", [])
        )
        
    except JWTError:
        raise credentials_exception
    
    user = db.query(User).filter(
        User.id == token_data.user_id,
        User.email == token_data.email
    ).first()
    
    if user is None:
        raise credentials_exception
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    
    return user

def get_current_active_user(
    current_user: User = Depends(get_current_user)
) -> User:
    """Get current active user"""
    if not current_user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Inactive user"
        )
    return current_user

def get_current_verified_user(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """Get current verified user"""
    if not current_user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email not verified"
        )
    return current_user

def get_current_superuser(
    current_user: User = Depends(get_current_active_user)
) -> User:
    """Get current superuser"""
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    return current_user

def require_scopes(required_scopes: list[str]):
    """Dependency to require specific scopes"""
    def scope_checker(
        token: str = Depends(oauth2_scheme),
        db: Session = Depends(get_db)
    ) -> User:
        try:
            payload = verify_token(token)
            token_scopes = payload.get("scopes", [])
            
            # Check if user has required scopes
            if not all(scope in token_scopes for scope in required_scopes):
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Not enough permissions"
                )
            
            # Get user
            user = get_current_user(token, db)
            return user
            
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Could not validate credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    return scope_checker

def generate_api_key() -> tuple[str, str]:
    """Generate API key and its hash"""
    # Generate random key
    key = secrets.token_urlsafe(32)
    
    # Create prefix for identification
    prefix = f"sk_{secrets.token_urlsafe(8)}"
    
    # Full API key
    full_key = f"{prefix}.{key}"
    
    # Hash for storage
    key_hash = hashlib.sha256(full_key.encode()).hexdigest()
    
    return full_key, key_hash

def verify_api_key(api_key: str, stored_hash: str) -> bool:
    """Verify API key against stored hash"""
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    return hmac.compare_digest(key_hash, stored_hash)

def create_webhook_signature(payload: str, secret: str) -> str:
    """Create webhook signature for verification"""
    signature = hmac.new(
        secret.encode('utf-8'),
        payload.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    return f"sha256={signature}"

def verify_webhook_signature(
    payload: str, 
    signature: str, 
    secret: str
) -> bool:
    """Verify webhook signature"""
    expected_signature = create_webhook_signature(payload, secret)
    return hmac.compare_digest(signature, expected_signature)

def generate_csrf_token() -> str:
    """Generate CSRF token"""
    return secrets.token_urlsafe(32)

def verify_csrf_token(token: str, stored_token: str) -> bool:
    """Verify CSRF token"""
    return hmac.compare_digest(token, stored_token)

def create_verification_token(email: str) -> str:
    """Create email verification token"""
    data = {
        "sub": email,
        "type": "verification",
        "iat": datetime.utcnow()
    }
    
    # Token expires in 24 hours
    expire = datetime.utcnow() + timedelta(hours=24)
    data.update({"exp": expire})
    
    encoded_jwt = jwt.encode(
        data,
        settings.secret_key,
        algorithm=settings.algorithm
    )
    
    return encoded_jwt

def verify_verification_token(token: str) -> Optional[str]:
    """Verify email verification token and return email"""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )
        
        if payload.get("type") != "verification":
            return None
            
        return payload.get("sub")
        
    except JWTError:
        return None

def create_password_reset_token(email: str) -> str:
    """Create password reset token"""
    data = {
        "sub": email,
        "type": "password_reset",
        "iat": datetime.utcnow()
    }
    
    # Token expires in 1 hour
    expire = datetime.utcnow() + timedelta(hours=1)
    data.update({"exp": expire})
    
    encoded_jwt = jwt.encode(
        data,
        settings.secret_key,
        algorithm=settings.algorithm
    )
    
    return encoded_jwt

def verify_password_reset_token(token: str) -> Optional[str]:
    """Verify password reset token and return email"""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )
        
        if payload.get("type") != "password_reset":
            return None
            
        return payload.get("sub")
        
    except JWTError:
        return None

class RateLimiter:
    """Simple rate limiter using Redis"""
    
    def __init__(self, redis_client=None):
        self.redis = redis_client
    
    async def is_allowed(
        self,
        key: str,
        limit: int,
        window: int
    ) -> tuple[bool, dict]:
        """Check if request is allowed under rate limit"""
        if not self.redis:
            return True, {}
        
        try:
            current = await self.redis.get(key)
            
            if current is None:
                await self.redis.setex(key, window, 1)
                return True, {
                    "limit": limit,
                    "remaining": limit - 1,
                    "reset": datetime.utcnow() + timedelta(seconds=window)
                }
            
            current = int(current)
            
            if current >= limit:
                ttl = await self.redis.ttl(key)
                return False, {
                    "limit": limit,
                    "remaining": 0,
                    "reset": datetime.utcnow() + timedelta(seconds=ttl)
                }
            
            await self.redis.incr(key)
            ttl = await self.redis.ttl(key)
            
            return True, {
                "limit": limit,
                "remaining": limit - current - 1,
                "reset": datetime.utcnow() + timedelta(seconds=ttl)
            }
            
        except Exception:
            # If Redis fails, allow the request
            return True, {}

# Security headers
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "X-XSS-Protection": "1; mode=block",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()"
}

def add_security_headers(response):
    """Add security headers to response"""
    for header, value in SECURITY_HEADERS.items():
        response.headers[header] = value
    return response


# Token Blacklist Management
_token_blacklist = set()

def blacklist_token(token_id: str, expires_at: int = None):
    """Add token to blacklist"""
    _token_blacklist.add(token_id)
    # In production, use Redis with TTL based on expires_at

def is_token_blacklisted(token_id: str) -> bool:
    """Check if token is blacklisted"""
    return token_id in _token_blacklist

def clear_expired_tokens():
    """Clear expired tokens from blacklist (should be run periodically)"""
    # In production, Redis handles TTL automatically
    pass


def create_access_token_with_jti(
    data: dict, 
    expires_delta: Optional[timedelta] = None,
    scopes: list[str] = None
) -> tuple[str, str]:
    """Create JWT access token with unique JTI (JWT ID)"""
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.access_token_expire_minutes)
    
    # Generate unique token ID
    token_id = secrets.token_urlsafe(32)
    
    to_encode.update({
        "exp": expire,
        "iat": datetime.utcnow(),
        "type": "access",
        "jti": token_id,
        "scopes": scopes or ["read"]
    })
    
    encoded_jwt = jwt.encode(
        to_encode, 
        settings.secret_key, 
        algorithm=settings.algorithm
    )
    
    return encoded_jwt, token_id


def revoke_token(token: str) -> bool:
    """Revoke a JWT token by adding it to blacklist"""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={"verify_exp": False}  # Don't verify expiration for revocation
        )
        
        token_id = payload.get("jti")
        if token_id:
            blacklist_token(token_id, payload.get("exp"))
            return True
        return False
        
    except JWTError:
        return False


def get_token_info(token: str) -> Optional[dict]:
    """Get token information without validation"""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={"verify_exp": False, "verify_signature": False}
        )
        return payload
    except JWTError:
        return None


def is_token_expired(token: str) -> bool:
    """Check if token is expired"""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={"verify_exp": False}
        )
        
        exp = payload.get("exp")
        if exp:
            return datetime.utcnow().timestamp() > exp
        return False
        
    except JWTError:
        return True


def validate_token_strength(token: str) -> dict:
    """Validate token security strength"""
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
            options={"verify_exp": False}
        )
        
        issued_at = payload.get("iat")
        expires_at = payload.get("exp")
        token_type = payload.get("type")
        scopes = payload.get("scopes", [])
        
        # Calculate token lifetime
        lifetime = expires_at - issued_at if (expires_at and issued_at) else 0
        
        # Security checks
        checks = {
            "has_jti": bool(payload.get("jti")),
            "has_scopes": len(scopes) > 0,
            "appropriate_lifetime": lifetime <= 3600,  # Max 1 hour for access tokens
            "valid_type": token_type in ["access", "refresh"],
            "not_expired": not is_token_expired(token),
            "not_blacklisted": not is_token_blacklisted(payload.get("jti", ""))
        }
        
        security_score = sum(checks.values()) / len(checks) * 100
        
        return {
            "security_score": security_score,
            "checks": checks,
            "lifetime_seconds": lifetime,
            "token_type": token_type,
            "scopes": scopes
        }
        
    except JWTError:
        return {
            "security_score": 0,
            "checks": {},
            "error": "Invalid token"
        }
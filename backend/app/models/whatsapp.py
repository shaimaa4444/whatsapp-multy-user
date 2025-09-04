from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.core.database import Base


class ConnectionStatus(enum.Enum):
    """WhatsApp connection status enumeration"""
    PENDING = "pending"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    ERROR = "error"
    EXPIRED = "expired"


class WhatsAppConnection(Base):
    """WhatsApp connection model for managing user connections"""
    __tablename__ = "whatsapp_connections"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True, index=True)
    
    # Connection details
    status = Column(Enum(ConnectionStatus), default=ConnectionStatus.PENDING, nullable=False, index=True)
    phone_number = Column(String(20), nullable=True, index=True)
    whatsapp_business_account_id = Column(String(255), nullable=True, unique=True)
    
    # QR Code for connection
    qr_code = Column(Text, nullable=True)
    qr_code_expires_at = Column(DateTime, nullable=True)
    
    # Connection timestamps
    connected_at = Column(DateTime, nullable=True)
    last_seen = Column(DateTime, nullable=True)
    disconnected_at = Column(DateTime, nullable=True)
    
    # Session information
    session_id = Column(String(255), nullable=True)
    webhook_url = Column(String(500), nullable=True)
    
    # Settings
    auto_reply_enabled = Column(Boolean, default=True)
    business_verified = Column(Boolean, default=False)
    
    # Error tracking
    last_error = Column(Text, nullable=True)
    error_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    user = relationship("User", back_populates="whatsapp_connection")
    
    def __repr__(self):
        return f"<WhatsAppConnection(id={self.id}, user_id={self.user_id}, status={self.status.value}, phone={self.phone_number})>"
    
    @property
    def is_connected(self) -> bool:
        """Check if connection is active"""
        return self.status == ConnectionStatus.CONNECTED
    
    @property
    def is_qr_code_valid(self) -> bool:
        """Check if QR code is still valid"""
        if not self.qr_code or not self.qr_code_expires_at:
            return False
        return datetime.utcnow() < self.qr_code_expires_at
    
    def update_status(self, new_status: ConnectionStatus, error_message: str = None):
        """Update connection status with proper timestamp handling"""
        old_status = self.status
        self.status = new_status
        self.updated_at = datetime.utcnow()
        
        if new_status == ConnectionStatus.CONNECTED:
            self.connected_at = datetime.utcnow()
            self.disconnected_at = None
            self.last_error = None
            self.error_count = 0
        elif new_status == ConnectionStatus.DISCONNECTED:
            self.disconnected_at = datetime.utcnow()
        elif new_status == ConnectionStatus.ERROR:
            self.last_error = error_message
            self.error_count += 1
    
    def reset_qr_code(self):
        """Reset QR code data"""
        self.qr_code = None
        self.qr_code_expires_at = None
        self.updated_at = datetime.utcnow()
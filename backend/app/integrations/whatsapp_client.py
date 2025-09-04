"""WhatsApp Client Integration"""

import asyncio
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

import aiohttp
from pydantic import BaseModel

from app.core.config import settings
from app.core.exceptions import WhatsAppConnectionError
from app.schemas.whatsapp import (
    WhatsAppMessageRequest,
    WhatsAppMessageResponse,
    WhatsAppContactResponse,
    WhatsAppConnectionResponse
)

logger = logging.getLogger(__name__)


class WhatsAppClient:
    """WhatsApp Business API Client"""
    
    def __init__(self, access_token: str, phone_number_id: str):
        self.access_token = access_token
        self.phone_number_id = phone_number_id
        self.base_url = "https://graph.facebook.com/v18.0"
        self.session: Optional[aiohttp.ClientSession] = None
    
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession(
            headers={
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json"
            },
            timeout=aiohttp.ClientTimeout(total=30)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def send_message(
        self, 
        to: str, 
        message: WhatsAppMessageRequest
    ) -> WhatsAppMessageResponse:
        """Send a WhatsApp message"""
        try:
            url = f"{self.base_url}/{self.phone_number_id}/messages"
            
            payload = {
                "messaging_product": "whatsapp",
                "to": to,
                "type": message.type,
            }
            
            if message.type == "text":
                payload["text"] = {"body": message.text}
            elif message.type == "template":
                payload["template"] = message.template
            elif message.type == "interactive":
                payload["interactive"] = message.interactive
            
            if not self.session:
                raise WhatsAppConnectionError("Client session not initialized")
            
            async with self.session.post(url, json=payload) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"WhatsApp API error: {response.status} - {error_text}")
                    raise WhatsAppConnectionError(f"Failed to send message: {error_text}")
                
                data = await response.json()
                return WhatsAppMessageResponse(**data)
                
        except aiohttp.ClientError as e:
            logger.error(f"Network error sending WhatsApp message: {e}")
            raise WhatsAppConnectionError(f"Network error: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error sending WhatsApp message: {e}")
            raise WhatsAppConnectionError(f"Unexpected error: {str(e)}")
    
    async def get_contacts(self, limit: int = 100) -> List[WhatsAppContactResponse]:
        """Get WhatsApp contacts"""
        try:
            url = f"{self.base_url}/{self.phone_number_id}/contacts"
            params = {"limit": limit}
            
            if not self.session:
                raise WhatsAppConnectionError("Client session not initialized")
            
            async with self.session.get(url, params=params) as response:
                if response.status != 200:
                    error_text = await response.text()
                    logger.error(f"WhatsApp API error: {response.status} - {error_text}")
                    raise WhatsAppConnectionError(f"Failed to get contacts: {error_text}")
                
                data = await response.json()
                contacts = []
                
                for contact_data in data.get("data", []):
                    contact = WhatsAppContactResponse(
                        wa_id=contact_data.get("wa_id"),
                        name=contact_data.get("profile", {}).get("name", ""),
                        phone=contact_data.get("wa_id"),
                        status="active",
                        last_seen=datetime.now()
                    )
                    contacts.append(contact)
                
                return contacts
                
        except aiohttp.ClientError as e:
            logger.error(f"Network error getting WhatsApp contacts: {e}")
            raise WhatsAppConnectionError(f"Network error: {str(e)}")
        except Exception as e:
            logger.error(f"Unexpected error getting WhatsApp contacts: {e}")
            raise WhatsAppConnectionError(f"Unexpected error: {str(e)}")
    
    async def get_connection_status(self) -> WhatsAppConnectionResponse:
        """Get WhatsApp connection status"""
        try:
            url = f"{self.base_url}/{self.phone_number_id}"
            
            if not self.session:
                raise WhatsAppConnectionError("Client session not initialized")
            
            async with self.session.get(url) as response:
                if response.status != 200:
                    return WhatsAppConnectionResponse(
                        status="disconnected",
                        phone_number=self.phone_number_id,
                        is_connected=False,
                        last_connected=None,
                        error_message=f"API returned status {response.status}"
                    )
                
                data = await response.json()
                
                return WhatsAppConnectionResponse(
                    status="connected",
                    phone_number=data.get("display_phone_number", self.phone_number_id),
                    is_connected=True,
                    last_connected=datetime.now(),
                    error_message=None
                )
                
        except aiohttp.ClientError as e:
            logger.error(f"Network error checking WhatsApp connection: {e}")
            return WhatsAppConnectionResponse(
                status="disconnected",
                phone_number=self.phone_number_id,
                is_connected=False,
                last_connected=None,
                error_message=f"Network error: {str(e)}"
            )
        except Exception as e:
            logger.error(f"Unexpected error checking WhatsApp connection: {e}")
            return WhatsAppConnectionResponse(
                status="disconnected",
                phone_number=self.phone_number_id,
                is_connected=False,
                last_connected=None,
                error_message=f"Unexpected error: {str(e)}"
            )
    
    async def mark_message_read(self, message_id: str) -> bool:
        """Mark a message as read"""
        try:
            url = f"{self.base_url}/{self.phone_number_id}/messages"
            payload = {
                "messaging_product": "whatsapp",
                "status": "read",
                "message_id": message_id
            }
            
            if not self.session:
                raise WhatsAppConnectionError("Client session not initialized")
            
            async with self.session.post(url, json=payload) as response:
                return response.status == 200
                
        except Exception as e:
            logger.error(f"Error marking message as read: {e}")
            return False
    
    async def send_template_message(
        self, 
        to: str, 
        template_name: str, 
        language_code: str = "en",
        parameters: Optional[List[str]] = None
    ) -> WhatsAppMessageResponse:
        """Send a template message"""
        template_data = {
            "name": template_name,
            "language": {"code": language_code}
        }
        
        if parameters:
            template_data["components"] = [{
                "type": "body",
                "parameters": [{"type": "text", "text": param} for param in parameters]
            }]
        
        message = WhatsAppMessageRequest(
            type="template",
            template=template_data
        )
        
        return await self.send_message(to, message)
    
    async def send_interactive_message(
        self, 
        to: str, 
        interactive_data: Dict[str, Any]
    ) -> WhatsAppMessageResponse:
        """Send an interactive message (buttons, lists, etc.)"""
        message = WhatsAppMessageRequest(
            type="interactive",
            interactive=interactive_data
        )
        
        return await self.send_message(to, message)
    
    @classmethod
    async def create_client(
        cls, 
        access_token: Optional[str] = None, 
        phone_number_id: Optional[str] = None
    ) -> "WhatsAppClient":
        """Create a WhatsApp client with default settings"""
        token = access_token or settings.WHATSAPP_ACCESS_TOKEN
        phone_id = phone_number_id or settings.WHATSAPP_PHONE_NUMBER_ID
        
        if not token or not phone_id:
            raise WhatsAppConnectionError(
                "WhatsApp access token and phone number ID are required"
            )
        
        return cls(access_token=token, phone_number_id=phone_id)
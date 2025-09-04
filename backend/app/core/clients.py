#!/usr/bin/env python3
"""
External Clients Configuration
Handles initialization and configuration of external service clients
"""

import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime
import json
import aiohttp
import openai
from anthropic import AsyncAnthropic
import stripe
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


class OpenAIClient:
    """OpenAI API Client"""
    
    def __init__(self):
        self.api_key = settings.OPENAI_API_KEY
        self.client = None
        self.logger = logger
        
        if self.api_key:
            openai.api_key = self.api_key
            self.client = openai.AsyncOpenAI(api_key=self.api_key)
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: str = "gpt-3.5-turbo",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Create chat completion"""
        if not self.client:
            raise ValueError("OpenAI client not initialized")
        
        try:
            response = await self.client.chat.completions.create(
                model=model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs
            )
            
            return {
                "content": response.choices[0].message.content,
                "model": response.model,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                },
                "finish_reason": response.choices[0].finish_reason
            }
            
        except Exception as e:
            self.logger.error(f"OpenAI API error: {str(e)}")
            raise
    
    async def create_embedding(
        self,
        text: str,
        model: str = "text-embedding-ada-002"
    ) -> List[float]:
        """Create text embedding"""
        if not self.client:
            raise ValueError("OpenAI client not initialized")
        
        try:
            response = await self.client.embeddings.create(
                model=model,
                input=text
            )
            
            return response.data[0].embedding
            
        except Exception as e:
            self.logger.error(f"OpenAI embedding error: {str(e)}")
            raise
    
    async def transcribe_audio(
        self,
        audio_file: bytes,
        filename: str,
        model: str = "whisper-1"
    ) -> str:
        """Transcribe audio to text"""
        if not self.client:
            raise ValueError("OpenAI client not initialized")
        
        try:
            # Create a temporary file-like object
            import io
            audio_buffer = io.BytesIO(audio_file)
            audio_buffer.name = filename
            
            response = await self.client.audio.transcriptions.create(
                model=model,
                file=audio_buffer
            )
            
            return response.text
            
        except Exception as e:
            self.logger.error(f"OpenAI transcription error: {str(e)}")
            raise


class AnthropicClient:
    """Anthropic Claude API Client"""
    
    def __init__(self):
        self.api_key = settings.ANTHROPIC_API_KEY
        self.client = None
        self.logger = logger
        
        if self.api_key:
            self.client = AsyncAnthropic(api_key=self.api_key)
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: str = "claude-3-sonnet-20240229",
        temperature: float = 0.7,
        max_tokens: int = 1000,
        **kwargs
    ) -> Dict[str, Any]:
        """Create chat completion"""
        if not self.client:
            raise ValueError("Anthropic client not initialized")
        
        try:
            # Convert messages format for Claude
            system_message = ""
            claude_messages = []
            
            for msg in messages:
                if msg["role"] == "system":
                    system_message = msg["content"]
                else:
                    claude_messages.append({
                        "role": msg["role"],
                        "content": msg["content"]
                    })
            
            response = await self.client.messages.create(
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                system=system_message,
                messages=claude_messages,
                **kwargs
            )
            
            return {
                "content": response.content[0].text,
                "model": response.model,
                "usage": {
                    "prompt_tokens": response.usage.input_tokens,
                    "completion_tokens": response.usage.output_tokens,
                    "total_tokens": response.usage.input_tokens + response.usage.output_tokens
                },
                "finish_reason": response.stop_reason
            }
            
        except Exception as e:
            self.logger.error(f"Anthropic API error: {str(e)}")
            raise


class GeminiClient:
    """Google Gemini API Client"""
    
    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.base_url = "https://generativelanguage.googleapis.com/v1beta"
        self.logger = logger
    
    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        model: str = "gemini-pro",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """Create chat completion"""
        if not self.api_key:
            raise ValueError("Gemini API key not configured")
        
        try:
            # Convert messages to Gemini format
            contents = []
            for msg in messages:
                if msg["role"] == "user":
                    contents.append({
                        "parts": [{"text": msg["content"]}]
                    })
                elif msg["role"] == "assistant":
                    contents.append({
                        "parts": [{"text": msg["content"]}],
                        "role": "model"
                    })
            
            payload = {
                "contents": contents,
                "generationConfig": {
                    "temperature": temperature,
                    "candidateCount": 1
                }
            }
            
            if max_tokens:
                payload["generationConfig"]["maxOutputTokens"] = max_tokens
            
            url = f"{self.base_url}/models/{model}:generateContent?key={self.api_key}"
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"Gemini API error: {error_text}")
                    
                    result = await response.json()
                    
                    if "candidates" not in result or not result["candidates"]:
                        raise Exception("No response from Gemini")
                    
                    candidate = result["candidates"][0]
                    content = candidate["content"]["parts"][0]["text"]
                    
                    return {
                        "content": content,
                        "model": model,
                        "usage": {
                            "prompt_tokens": result.get("usageMetadata", {}).get("promptTokenCount", 0),
                            "completion_tokens": result.get("usageMetadata", {}).get("candidatesTokenCount", 0),
                            "total_tokens": result.get("usageMetadata", {}).get("totalTokenCount", 0)
                        },
                        "finish_reason": candidate.get("finishReason", "stop")
                    }
            
        except Exception as e:
            self.logger.error(f"Gemini API error: {str(e)}")
            raise


class StripeClient:
    """Stripe Payment Client"""
    
    def __init__(self):
        self.api_key = settings.STRIPE_SECRET_KEY
        self.webhook_secret = settings.STRIPE_WEBHOOK_SECRET
        self.logger = logger
        
        if self.api_key:
            stripe.api_key = self.api_key
    
    async def create_customer(
        self,
        email: str,
        name: Optional[str] = None,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Create Stripe customer"""
        if not self.api_key:
            raise ValueError("Stripe API key not configured")
        
        try:
            customer_data = {"email": email}
            
            if name:
                customer_data["name"] = name
            
            if metadata:
                customer_data["metadata"] = metadata
            
            customer = stripe.Customer.create(**customer_data)
            
            return {
                "id": customer.id,
                "email": customer.email,
                "name": customer.name,
                "created": customer.created
            }
            
        except Exception as e:
            self.logger.error(f"Stripe customer creation error: {str(e)}")
            raise
    
    async def create_subscription(
        self,
        customer_id: str,
        price_id: str,
        metadata: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """Create Stripe subscription"""
        if not self.api_key:
            raise ValueError("Stripe API key not configured")
        
        try:
            subscription_data = {
                "customer": customer_id,
                "items": [{"price": price_id}],
                "payment_behavior": "default_incomplete",
                "payment_settings": {"save_default_payment_method": "on_subscription"},
                "expand": ["latest_invoice.payment_intent"]
            }
            
            if metadata:
                subscription_data["metadata"] = metadata
            
            subscription = stripe.Subscription.create(**subscription_data)
            
            return {
                "id": subscription.id,
                "status": subscription.status,
                "current_period_start": subscription.current_period_start,
                "current_period_end": subscription.current_period_end,
                "client_secret": subscription.latest_invoice.payment_intent.client_secret
            }
            
        except Exception as e:
            self.logger.error(f"Stripe subscription creation error: {str(e)}")
            raise
    
    async def cancel_subscription(
        self,
        subscription_id: str
    ) -> Dict[str, Any]:
        """Cancel Stripe subscription"""
        if not self.api_key:
            raise ValueError("Stripe API key not configured")
        
        try:
            subscription = stripe.Subscription.modify(
                subscription_id,
                cancel_at_period_end=True
            )
            
            return {
                "id": subscription.id,
                "status": subscription.status,
                "cancel_at_period_end": subscription.cancel_at_period_end,
                "canceled_at": subscription.canceled_at
            }
            
        except Exception as e:
            self.logger.error(f"Stripe subscription cancellation error: {str(e)}")
            raise
    
    def verify_webhook(
        self,
        payload: bytes,
        signature: str
    ) -> Dict[str, Any]:
        """Verify Stripe webhook"""
        if not self.webhook_secret:
            raise ValueError("Stripe webhook secret not configured")
        
        try:
            event = stripe.Webhook.construct_event(
                payload, signature, self.webhook_secret
            )
            return event
            
        except Exception as e:
            self.logger.error(f"Stripe webhook verification error: {str(e)}")
            raise


class WhatsAppClient:
    """WhatsApp Business API Client"""
    
    def __init__(self):
        self.access_token = settings.WHATSAPP_ACCESS_TOKEN
        self.phone_number_id = settings.WHATSAPP_PHONE_NUMBER_ID
        self.verify_token = settings.WHATSAPP_VERIFY_TOKEN
        self.base_url = "https://graph.facebook.com/v18.0"
        self.logger = logger
    
    async def send_message(
        self,
        to: str,
        message_type: str = "text",
        content: str = "",
        media_url: Optional[str] = None,
        media_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send WhatsApp message"""
        if not self.access_token or not self.phone_number_id:
            raise ValueError("WhatsApp credentials not configured")
        
        try:
            url = f"{self.base_url}/{self.phone_number_id}/messages"
            headers = {
                "Authorization": f"Bearer {self.access_token}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "messaging_product": "whatsapp",
                "to": to,
                "type": message_type
            }
            
            if message_type == "text":
                payload["text"] = {"body": content}
            elif message_type in ["image", "audio", "video", "document"]:
                if media_url:
                    payload[message_type] = {"link": media_url}
                    if content:
                        payload[message_type]["caption"] = content
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, headers=headers) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"WhatsApp API error: {error_text}")
                    
                    result = await response.json()
                    
                    return {
                        "message_id": result["messages"][0]["id"],
                        "status": "sent",
                        "to": to
                    }
            
        except Exception as e:
            self.logger.error(f"WhatsApp send message error: {str(e)}")
            raise
    
    async def download_media(
        self,
        media_id: str
    ) -> bytes:
        """Download WhatsApp media"""
        if not self.access_token:
            raise ValueError("WhatsApp access token not configured")
        
        try:
            # First, get media URL
            url = f"{self.base_url}/{media_id}"
            headers = {"Authorization": f"Bearer {self.access_token}"}
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"WhatsApp media info error: {error_text}")
                    
                    media_info = await response.json()
                    media_url = media_info["url"]
                
                # Download media content
                async with session.get(media_url, headers=headers) as response:
                    if response.status != 200:
                        error_text = await response.text()
                        raise Exception(f"WhatsApp media download error: {error_text}")
                    
                    return await response.read()
            
        except Exception as e:
            self.logger.error(f"WhatsApp media download error: {str(e)}")
            raise
    
    def verify_webhook(
        self,
        mode: str,
        token: str,
        challenge: str
    ) -> Optional[str]:
        """Verify WhatsApp webhook"""
        if mode == "subscribe" and token == self.verify_token:
            return challenge
        return None


class VectorDBClient:
    """Vector Database Client (Pinecone/Qdrant/etc.)"""
    
    def __init__(self):
        self.vector_db_type = settings.VECTOR_DB_TYPE
        self.vector_db_url = settings.VECTOR_DB_URL
        self.vector_db_api_key = settings.VECTOR_DB_API_KEY
        self.logger = logger
    
    async def upsert_vectors(
        self,
        vectors: List[Dict[str, Any]],
        namespace: str = "default"
    ) -> bool:
        """Upsert vectors to database"""
        # Implementation depends on vector DB type
        # This is a placeholder for the actual implementation
        try:
            self.logger.info(f"Upserting {len(vectors)} vectors to namespace {namespace}")
            # Actual implementation would go here
            return True
            
        except Exception as e:
            self.logger.error(f"Vector upsert error: {str(e)}")
            raise
    
    async def query_vectors(
        self,
        query_vector: List[float],
        top_k: int = 5,
        namespace: str = "default",
        filter_metadata: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """Query similar vectors"""
        # Implementation depends on vector DB type
        # This is a placeholder for the actual implementation
        try:
            self.logger.info(f"Querying vectors in namespace {namespace}")
            # Actual implementation would go here
            return []
            
        except Exception as e:
            self.logger.error(f"Vector query error: {str(e)}")
            raise
    
    async def delete_vectors(
        self,
        vector_ids: List[str],
        namespace: str = "default"
    ) -> bool:
        """Delete vectors from database"""
        try:
            self.logger.info(f"Deleting {len(vector_ids)} vectors from namespace {namespace}")
            # Actual implementation would go here
            return True
            
        except Exception as e:
            self.logger.error(f"Vector deletion error: {str(e)}")
            raise


# Global client instances
openai_client = OpenAIClient()
anthropic_client = AnthropicClient()
gemini_client = GeminiClient()
stripe_client = StripeClient()
whatsapp_client = WhatsAppClient()
vector_db_client = VectorDBClient()


def get_ai_client(model_name: str):
    """Get appropriate AI client based on model name"""
    if model_name.startswith("gpt-") or model_name.startswith("text-"):
        return openai_client
    elif model_name.startswith("claude-"):
        return anthropic_client
    elif model_name.startswith("gemini-"):
        return gemini_client
    else:
        return openai_client  # Default to OpenAI


def get_embedding_client(model_name: str):
    """Get appropriate embedding client based on model name"""
    if model_name.startswith("text-embedding"):
        return openai_client
    else:
        return openai_client  # Default to OpenAI
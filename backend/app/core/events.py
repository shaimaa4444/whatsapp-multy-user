#!/usr/bin/env python3
"""
Event Management System
Handles application events, notifications, and event-driven architecture
"""

import asyncio
import json
from datetime import datetime, timedelta
from typing import (
    Any, Dict, List, Optional, Callable, Union, 
    TypeVar, Generic, Set, Awaitable
)
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
from contextlib import asynccontextmanager
from collections import defaultdict
import uuid
import weakref

from app.core.logging import get_logger
from app.core.config import settings
from app.core.cache import get_cache_manager
from app.core.exceptions import EventError

logger = get_logger(__name__)

T = TypeVar('T')


class EventType(str, Enum):
    """Event types enumeration"""
    
    # User events
    USER_CREATED = "user.created"
    USER_UPDATED = "user.updated"
    USER_DELETED = "user.deleted"
    USER_LOGIN = "user.login"
    USER_LOGOUT = "user.logout"
    USER_PASSWORD_CHANGED = "user.password_changed"
    USER_EMAIL_VERIFIED = "user.email_verified"
    
    # Subscription events
    SUBSCRIPTION_CREATED = "subscription.created"
    SUBSCRIPTION_UPDATED = "subscription.updated"
    SUBSCRIPTION_CANCELLED = "subscription.cancelled"
    SUBSCRIPTION_RENEWED = "subscription.renewed"
    SUBSCRIPTION_EXPIRED = "subscription.expired"
    SUBSCRIPTION_PAYMENT_FAILED = "subscription.payment_failed"
    
    # WhatsApp events
    WHATSAPP_CONNECTED = "whatsapp.connected"
    WHATSAPP_DISCONNECTED = "whatsapp.disconnected"
    WHATSAPP_MESSAGE_RECEIVED = "whatsapp.message_received"
    WHATSAPP_MESSAGE_SENT = "whatsapp.message_sent"
    WHATSAPP_MESSAGE_FAILED = "whatsapp.message_failed"
    WHATSAPP_MEDIA_RECEIVED = "whatsapp.media_received"
    WHATSAPP_CONTACT_ADDED = "whatsapp.contact_added"
    
    # Conversation events
    CONVERSATION_CREATED = "conversation.created"
    CONVERSATION_UPDATED = "conversation.updated"
    CONVERSATION_DELETED = "conversation.deleted"
    CONVERSATION_ARCHIVED = "conversation.archived"
    MESSAGE_CREATED = "message.created"
    MESSAGE_UPDATED = "message.updated"
    MESSAGE_DELETED = "message.deleted"
    
    # AI events
    AI_REQUEST_STARTED = "ai.request_started"
    AI_REQUEST_COMPLETED = "ai.request_completed"
    AI_REQUEST_FAILED = "ai.request_failed"
    AI_MODEL_CHANGED = "ai.model_changed"
    RAG_QUERY_EXECUTED = "rag.query_executed"
    KNOWLEDGE_BASE_UPDATED = "knowledge_base.updated"
    
    # File events
    FILE_UPLOADED = "file.uploaded"
    FILE_PROCESSED = "file.processed"
    FILE_DELETED = "file.deleted"
    FILE_PROCESSING_FAILED = "file.processing_failed"
    
    # System events
    SYSTEM_STARTUP = "system.startup"
    SYSTEM_SHUTDOWN = "system.shutdown"
    SYSTEM_ERROR = "system.error"
    SYSTEM_HEALTH_CHECK = "system.health_check"
    
    # Usage events
    USAGE_LIMIT_REACHED = "usage.limit_reached"
    USAGE_LIMIT_EXCEEDED = "usage.limit_exceeded"
    USAGE_RESET = "usage.reset"
    
    # Webhook events
    WEBHOOK_RECEIVED = "webhook.received"
    WEBHOOK_PROCESSED = "webhook.processed"
    WEBHOOK_FAILED = "webhook.failed"


class EventPriority(str, Enum):
    """Event priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Event:
    """Base event class"""
    
    type: EventType
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    data: Dict[str, Any] = field(default_factory=dict)
    user_id: Optional[int] = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    priority: EventPriority = EventPriority.NORMAL
    source: Optional[str] = None
    correlation_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert event to dictionary"""
        return {
            "id": self.id,
            "type": self.type.value,
            "data": self.data,
            "user_id": self.user_id,
            "timestamp": self.timestamp.isoformat(),
            "priority": self.priority.value,
            "source": self.source,
            "correlation_id": self.correlation_id,
            "metadata": self.metadata
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Event':
        """Create event from dictionary"""
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            type=EventType(data["type"]),
            data=data.get("data", {}),
            user_id=data.get("user_id"),
            timestamp=datetime.fromisoformat(data["timestamp"]) if data.get("timestamp") else datetime.utcnow(),
            priority=EventPriority(data.get("priority", EventPriority.NORMAL.value)),
            source=data.get("source"),
            correlation_id=data.get("correlation_id"),
            metadata=data.get("metadata", {})
        )


class EventHandler(ABC):
    """Abstract base class for event handlers"""
    
    @abstractmethod
    async def handle(self, event: Event) -> None:
        """Handle the event"""
        pass
    
    @property
    @abstractmethod
    def event_types(self) -> Set[EventType]:
        """Event types this handler can process"""
        pass
    
    @property
    def priority(self) -> int:
        """Handler priority (lower number = higher priority)"""
        return 100


class EventListener:
    """Event listener wrapper"""
    
    def __init__(
        self,
        handler: Union[EventHandler, Callable[[Event], Awaitable[None]]],
        event_types: Set[EventType],
        priority: int = 100,
        filter_func: Optional[Callable[[Event], bool]] = None
    ):
        self.handler = handler
        self.event_types = event_types
        self.priority = priority
        self.filter_func = filter_func
        self.id = str(uuid.uuid4())
    
    async def handle_event(self, event: Event) -> None:
        """Handle event if applicable"""
        if event.type not in self.event_types:
            return
        
        if self.filter_func and not self.filter_func(event):
            return
        
        try:
            if isinstance(self.handler, EventHandler):
                await self.handler.handle(event)
            else:
                await self.handler(event)
        except Exception as e:
            logger.error(f"Event handler {self.id} failed: {str(e)}")
            raise EventError(f"Event handler failed: {str(e)}")


class EventBus:
    """Central event bus for managing events"""
    
    def __init__(self):
        self._listeners: List[EventListener] = []
        self._event_queue: asyncio.Queue = asyncio.Queue()
        self._processing_task: Optional[asyncio.Task] = None
        self._is_running = False
        self._stats = {
            "events_published": 0,
            "events_processed": 0,
            "events_failed": 0,
            "handlers_registered": 0
        }
    
    def start(self):
        """Start event processing"""
        if self._is_running:
            return
        
        self._is_running = True
        self._processing_task = asyncio.create_task(self._process_events())
        logger.info("Event bus started")
    
    async def stop(self):
        """Stop event processing"""
        if not self._is_running:
            return
        
        self._is_running = False
        
        if self._processing_task:
            self._processing_task.cancel()
            try:
                await self._processing_task
            except asyncio.CancelledError:
                pass
        
        logger.info("Event bus stopped")
    
    def subscribe(
        self,
        handler: Union[EventHandler, Callable[[Event], Awaitable[None]]],
        event_types: Union[EventType, Set[EventType]],
        priority: int = 100,
        filter_func: Optional[Callable[[Event], bool]] = None
    ) -> str:
        """Subscribe to events"""
        if isinstance(event_types, EventType):
            event_types = {event_types}
        
        listener = EventListener(handler, event_types, priority, filter_func)
        self._listeners.append(listener)
        
        # Sort listeners by priority
        self._listeners.sort(key=lambda x: x.priority)
        
        self._stats["handlers_registered"] += 1
        logger.debug(f"Event handler {listener.id} subscribed to {event_types}")
        
        return listener.id
    
    def unsubscribe(self, listener_id: str) -> bool:
        """Unsubscribe from events"""
        for i, listener in enumerate(self._listeners):
            if listener.id == listener_id:
                del self._listeners[i]
                self._stats["handlers_registered"] -= 1
                logger.debug(f"Event handler {listener_id} unsubscribed")
                return True
        return False
    
    async def publish(self, event: Event) -> None:
        """Publish event to the bus"""
        await self._event_queue.put(event)
        self._stats["events_published"] += 1
        
        logger.debug(f"Event published: {event.type.value} (ID: {event.id})")
    
    async def publish_sync(self, event: Event) -> None:
        """Publish and process event synchronously"""
        await self._process_event(event)
    
    async def _process_events(self):
        """Process events from queue"""
        while self._is_running:
            try:
                # Wait for event with timeout
                event = await asyncio.wait_for(
                    self._event_queue.get(),
                    timeout=1.0
                )
                
                await self._process_event(event)
                
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Event processing error: {str(e)}")
    
    async def _process_event(self, event: Event) -> None:
        """Process single event"""
        try:
            # Find matching listeners
            matching_listeners = [
                listener for listener in self._listeners
                if event.type in listener.event_types
            ]
            
            if not matching_listeners:
                logger.debug(f"No handlers for event type: {event.type.value}")
                return
            
            # Process event with all matching listeners
            tasks = []
            for listener in matching_listeners:
                task = asyncio.create_task(listener.handle_event(event))
                tasks.append(task)
            
            # Wait for all handlers to complete
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Check for errors
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Event handler {matching_listeners[i].id} failed: {str(result)}")
                    self._stats["events_failed"] += 1
            
            self._stats["events_processed"] += 1
            logger.debug(f"Event processed: {event.type.value} (ID: {event.id})")
            
        except Exception as e:
            logger.error(f"Event processing failed: {str(e)}")
            self._stats["events_failed"] += 1
    
    def get_stats(self) -> Dict[str, Any]:
        """Get event bus statistics"""
        return {
            **self._stats,
            "queue_size": self._event_queue.qsize(),
            "is_running": self._is_running,
            "listeners_count": len(self._listeners)
        }


class EventStore:
    """Event store for persisting events"""
    
    def __init__(self, cache_manager=None):
        self.cache_manager = cache_manager or get_cache_manager()
        self.events_key = "events:store"
        self.max_events = 10000  # Maximum events to store
    
    async def store_event(self, event: Event) -> None:
        """Store event in cache"""
        try:
            # Store individual event
            event_key = f"event:{event.id}"
            await self.cache_manager.set(
                event_key,
                event.to_dict(),
                ttl=86400  # 24 hours
            )
            
            # Add to events list
            events_list = await self.cache_manager.get(self.events_key, [])
            events_list.append({
                "id": event.id,
                "type": event.type.value,
                "timestamp": event.timestamp.isoformat(),
                "user_id": event.user_id
            })
            
            # Keep only recent events
            if len(events_list) > self.max_events:
                events_list = events_list[-self.max_events:]
            
            await self.cache_manager.set(self.events_key, events_list, ttl=86400)
            
        except Exception as e:
            logger.error(f"Failed to store event: {str(e)}")
    
    async def get_event(self, event_id: str) -> Optional[Event]:
        """Get event by ID"""
        try:
            event_key = f"event:{event_id}"
            event_data = await self.cache_manager.get(event_key)
            
            if event_data:
                return Event.from_dict(event_data)
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to get event: {str(e)}")
            return None
    
    async def get_events(
        self,
        event_type: Optional[EventType] = None,
        user_id: Optional[int] = None,
        limit: int = 100,
        offset: int = 0
    ) -> List[Event]:
        """Get events with filtering"""
        try:
            events_list = await self.cache_manager.get(self.events_key, [])
            
            # Filter events
            filtered_events = []
            for event_info in events_list:
                if event_type and event_info["type"] != event_type.value:
                    continue
                if user_id and event_info.get("user_id") != user_id:
                    continue
                
                filtered_events.append(event_info)
            
            # Apply pagination
            paginated_events = filtered_events[offset:offset + limit]
            
            # Load full event data
            events = []
            for event_info in paginated_events:
                event = await self.get_event(event_info["id"])
                if event:
                    events.append(event)
            
            return events
            
        except Exception as e:
            logger.error(f"Failed to get events: {str(e)}")
            return []
    
    async def delete_old_events(self, days: int = 7) -> int:
        """Delete events older than specified days"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            events_list = await self.cache_manager.get(self.events_key, [])
            
            deleted_count = 0
            new_events_list = []
            
            for event_info in events_list:
                event_timestamp = datetime.fromisoformat(event_info["timestamp"])
                
                if event_timestamp < cutoff_date:
                    # Delete individual event
                    event_key = f"event:{event_info['id']}"
                    await self.cache_manager.delete(event_key)
                    deleted_count += 1
                else:
                    new_events_list.append(event_info)
            
            # Update events list
            await self.cache_manager.set(self.events_key, new_events_list, ttl=86400)
            
            return deleted_count
            
        except Exception as e:
            logger.error(f"Failed to delete old events: {str(e)}")
            return 0


class NotificationManager:
    """Notification manager for handling user notifications"""
    
    def __init__(self, event_bus: EventBus, cache_manager=None):
        self.event_bus = event_bus
        self.cache_manager = cache_manager or get_cache_manager()
        self._setup_handlers()
    
    def _setup_handlers(self):
        """Setup notification handlers"""
        # Subscribe to relevant events
        notification_events = {
            EventType.SUBSCRIPTION_EXPIRED,
            EventType.SUBSCRIPTION_PAYMENT_FAILED,
            EventType.USAGE_LIMIT_REACHED,
            EventType.USAGE_LIMIT_EXCEEDED,
            EventType.WHATSAPP_DISCONNECTED,
            EventType.AI_REQUEST_FAILED,
            EventType.FILE_PROCESSING_FAILED
        }
        
        self.event_bus.subscribe(
            self._handle_notification_event,
            notification_events,
            priority=50
        )
    
    async def _handle_notification_event(self, event: Event) -> None:
        """Handle events that should generate notifications"""
        try:
            notification = await self._create_notification(event)
            if notification:
                await self._store_notification(notification)
                await self._send_notification(notification)
                
        except Exception as e:
            logger.error(f"Failed to handle notification event: {str(e)}")
    
    async def _create_notification(self, event: Event) -> Optional[Dict[str, Any]]:
        """Create notification from event"""
        notification_templates = {
            EventType.SUBSCRIPTION_EXPIRED: {
                "title": "Subscription Expired",
                "message": "Your subscription has expired. Please renew to continue using the service.",
                "type": "warning"
            },
            EventType.SUBSCRIPTION_PAYMENT_FAILED: {
                "title": "Payment Failed",
                "message": "Your payment could not be processed. Please update your payment method.",
                "type": "error"
            },
            EventType.USAGE_LIMIT_REACHED: {
                "title": "Usage Limit Reached",
                "message": "You have reached your usage limit for this month.",
                "type": "warning"
            },
            EventType.WHATSAPP_DISCONNECTED: {
                "title": "WhatsApp Disconnected",
                "message": "Your WhatsApp connection has been lost. Please reconnect.",
                "type": "error"
            }
        }
        
        template = notification_templates.get(event.type)
        if not template:
            return None
        
        return {
            "id": str(uuid.uuid4()),
            "user_id": event.user_id,
            "title": template["title"],
            "message": template["message"],
            "type": template["type"],
            "event_id": event.id,
            "timestamp": datetime.utcnow().isoformat(),
            "read": False,
            "data": event.data
        }
    
    async def _store_notification(self, notification: Dict[str, Any]) -> None:
        """Store notification in cache"""
        try:
            # Store individual notification
            notification_key = f"notification:{notification['id']}"
            await self.cache_manager.set(
                notification_key,
                notification,
                ttl=604800  # 7 days
            )
            
            # Add to user notifications list
            user_notifications_key = f"user_notifications:{notification['user_id']}"
            user_notifications = await self.cache_manager.get(user_notifications_key, [])
            user_notifications.append(notification['id'])
            
            # Keep only recent notifications
            if len(user_notifications) > 100:
                user_notifications = user_notifications[-100:]
            
            await self.cache_manager.set(
                user_notifications_key,
                user_notifications,
                ttl=604800
            )
            
        except Exception as e:
            logger.error(f"Failed to store notification: {str(e)}")
    
    async def _send_notification(self, notification: Dict[str, Any]) -> None:
        """Send notification (placeholder for actual implementation)"""
        # This would integrate with email, SMS, push notifications, etc.
        logger.info(f"Notification sent to user {notification['user_id']}: {notification['title']}")
    
    async def get_user_notifications(
        self,
        user_id: int,
        unread_only: bool = False,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get user notifications"""
        try:
            user_notifications_key = f"user_notifications:{user_id}"
            notification_ids = await self.cache_manager.get(user_notifications_key, [])
            
            notifications = []
            for notification_id in notification_ids[-limit:]:
                notification_key = f"notification:{notification_id}"
                notification = await self.cache_manager.get(notification_key)
                
                if notification:
                    if unread_only and notification.get("read", False):
                        continue
                    notifications.append(notification)
            
            return notifications
            
        except Exception as e:
            logger.error(f"Failed to get user notifications: {str(e)}")
            return []
    
    async def mark_notification_read(self, notification_id: str) -> bool:
        """Mark notification as read"""
        try:
            notification_key = f"notification:{notification_id}"
            notification = await self.cache_manager.get(notification_key)
            
            if notification:
                notification["read"] = True
                await self.cache_manager.set(notification_key, notification, ttl=604800)
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Failed to mark notification as read: {str(e)}")
            return False


# Global event system instances
_event_bus: Optional[EventBus] = None
_event_store: Optional[EventStore] = None
_notification_manager: Optional[NotificationManager] = None


def get_event_bus() -> EventBus:
    """Get global event bus instance"""
    global _event_bus
    if _event_bus is None:
        _event_bus = EventBus()
    return _event_bus


def get_event_store() -> EventStore:
    """Get global event store instance"""
    global _event_store
    if _event_store is None:
        _event_store = EventStore()
    return _event_store


def get_notification_manager() -> NotificationManager:
    """Get global notification manager instance"""
    global _notification_manager
    if _notification_manager is None:
        event_bus = get_event_bus()
        _notification_manager = NotificationManager(event_bus)
    return _notification_manager


async def init_events():
    """Initialize event system"""
    event_bus = get_event_bus()
    event_store = get_event_store()
    notification_manager = get_notification_manager()
    
    # Start event bus
    event_bus.start()
    
    # Subscribe event store to all events
    event_bus.subscribe(
        event_store.store_event,
        set(EventType),
        priority=1000  # Low priority to ensure other handlers run first
    )
    
    logger.info("Event system initialized")


async def close_events():
    """Close event system"""
    event_bus = get_event_bus()
    await event_bus.stop()
    logger.info("Event system closed")


# Convenience functions for publishing events
async def publish_event(
    event_type: EventType,
    data: Dict[str, Any] = None,
    user_id: Optional[int] = None,
    priority: EventPriority = EventPriority.NORMAL,
    source: Optional[str] = None,
    correlation_id: Optional[str] = None
) -> str:
    """Publish event to the bus"""
    event = Event(
        type=event_type,
        data=data or {},
        user_id=user_id,
        priority=priority,
        source=source,
        correlation_id=correlation_id
    )
    
    event_bus = get_event_bus()
    await event_bus.publish(event)
    
    return event.id


# Event decorators
def emit_event(
    event_type: EventType,
    data_func: Optional[Callable] = None,
    user_id_func: Optional[Callable] = None,
    priority: EventPriority = EventPriority.NORMAL
):
    """Decorator to emit events after function execution"""
    def decorator(func):
        async def async_wrapper(*args, **kwargs):
            result = await func(*args, **kwargs)
            
            # Extract event data
            event_data = data_func(*args, **kwargs, result=result) if data_func else {}
            user_id = user_id_func(*args, **kwargs, result=result) if user_id_func else None
            
            # Publish event
            await publish_event(
                event_type=event_type,
                data=event_data,
                user_id=user_id,
                priority=priority,
                source=func.__name__
            )
            
            return result
        
        def sync_wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            
            # Extract event data
            event_data = data_func(*args, **kwargs, result=result) if data_func else {}
            user_id = user_id_func(*args, **kwargs, result=result) if user_id_func else None
            
            # Publish event (run in event loop)
            loop = asyncio.get_event_loop()
            loop.create_task(publish_event(
                event_type=event_type,
                data=event_data,
                user_id=user_id,
                priority=priority,
                source=func.__name__
            ))
            
            return result
        
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper
    
    return decorator


# Export main classes and functions
__all__ = [
    "EventType",
    "EventPriority",
    "Event",
    "EventHandler",
    "EventListener",
    "EventBus",
    "EventStore",
    "NotificationManager",
    "get_event_bus",
    "get_event_store",
    "get_notification_manager",
    "init_events",
    "close_events",
    "publish_event",
    "emit_event"
]
"""Database indexes for performance optimization."""

from sqlalchemy import Index, text
from sqlalchemy.ext.declarative import declarative_base
from app.models.user import User
from app.models.subscription import Subscription
from app.models.whatsapp_account import WhatsAppAccount
from app.models.message import Message
from app.models.conversation import Conversation
from app.models.ai_interaction import AIInteraction
from app.models.webhook import WebhookLog
from app.models.api_key import APIKey
from app.models.usage_stats import UsageStats
from app.models.audit_log import AuditLog

# Performance indexes for User model
user_indexes = [
    # Email lookup (most common)
    Index('idx_user_email', User.email),
    
    # Phone number lookup
    Index('idx_user_phone', User.phone_number),
    
    # Active users filtering
    Index('idx_user_active_created', User.is_active, User.created_at),
    
    # User role filtering
    Index('idx_user_role', User.role),
    
    # Composite index for user search
    Index('idx_user_search', User.email, User.phone_number, User.is_active),
    
    # Last login tracking
    Index('idx_user_last_login', User.last_login_at),
]

# Performance indexes for Subscription model
subscription_indexes = [
    # User subscription lookup
    Index('idx_subscription_user', Subscription.user_id),
    
    # Active subscriptions
    Index('idx_subscription_active', Subscription.is_active, Subscription.end_date),
    
    # Plan type filtering
    Index('idx_subscription_plan', Subscription.plan_type),
    
    # Subscription status and dates
    Index('idx_subscription_status_dates', Subscription.status, Subscription.start_date, Subscription.end_date),
    
    # Expiring subscriptions
    Index('idx_subscription_expiring', Subscription.end_date, Subscription.is_active),
    
    # Payment status
    Index('idx_subscription_payment', Subscription.payment_status),
]

# Performance indexes for WhatsAppAccount model
whatsapp_account_indexes = [
    # User accounts lookup
    Index('idx_whatsapp_user', WhatsAppAccount.user_id),
    
    # Phone number lookup (unique)
    Index('idx_whatsapp_phone', WhatsAppAccount.phone_number),
    
    # Active accounts
    Index('idx_whatsapp_active', WhatsAppAccount.is_active, WhatsAppAccount.status),
    
    # Webhook URL lookup
    Index('idx_whatsapp_webhook', WhatsAppAccount.webhook_url),
    
    # Account status filtering
    Index('idx_whatsapp_status', WhatsAppAccount.status),
    
    # Business account verification
    Index('idx_whatsapp_verified', WhatsAppAccount.is_business_verified),
]

# Performance indexes for Message model
message_indexes = [
    # Conversation messages (most common query)
    Index('idx_message_conversation_created', Message.conversation_id, Message.created_at.desc()),
    
    # WhatsApp account messages
    Index('idx_message_account_created', Message.whatsapp_account_id, Message.created_at.desc()),
    
    # Message direction filtering
    Index('idx_message_direction', Message.direction),
    
    # Message status tracking
    Index('idx_message_status', Message.status),
    
    # Message type filtering
    Index('idx_message_type', Message.message_type),
    
    # WhatsApp message ID lookup
    Index('idx_message_whatsapp_id', Message.whatsapp_message_id),
    
    # Unread messages
    Index('idx_message_read_status', Message.is_read, Message.created_at),
    
    # Failed messages
    Index('idx_message_failed', Message.status, Message.created_at),
    
    # Message search by content (partial)
    Index('idx_message_content_search', text('content gin_trgm_ops'), postgresql_using='gin'),
]

# Performance indexes for Conversation model
conversation_indexes = [
    # WhatsApp account conversations
    Index('idx_conversation_account_updated', Conversation.whatsapp_account_id, Conversation.updated_at.desc()),
    
    # Contact phone lookup
    Index('idx_conversation_contact', Conversation.contact_phone),
    
    # Active conversations
    Index('idx_conversation_active', Conversation.is_active, Conversation.updated_at.desc()),
    
    # Unread conversations
    Index('idx_conversation_unread', Conversation.unread_count, Conversation.updated_at.desc()),
    
    # Conversation status
    Index('idx_conversation_status', Conversation.status),
    
    # Last message tracking
    Index('idx_conversation_last_message', Conversation.last_message_at.desc()),
]

# Performance indexes for AIInteraction model
ai_interaction_indexes = [
    # Message AI interactions
    Index('idx_ai_interaction_message', AIInteraction.message_id),
    
    # User AI usage tracking
    Index('idx_ai_interaction_user_created', AIInteraction.user_id, AIInteraction.created_at.desc()),
    
    # AI model usage
    Index('idx_ai_interaction_model', AIInteraction.ai_model),
    
    # Token usage tracking
    Index('idx_ai_interaction_tokens', AIInteraction.tokens_used),
    
    # Cost tracking
    Index('idx_ai_interaction_cost', AIInteraction.cost),
    
    # Processing time analysis
    Index('idx_ai_interaction_processing_time', AIInteraction.processing_time),
    
    # Status filtering
    Index('idx_ai_interaction_status', AIInteraction.status),
]

# Performance indexes for WebhookLog model
webhook_log_indexes = [
    # WhatsApp account webhook logs
    Index('idx_webhook_account_created', WebhookLog.whatsapp_account_id, WebhookLog.created_at.desc()),
    
    # Webhook status filtering
    Index('idx_webhook_status', WebhookLog.status),
    
    # Event type filtering
    Index('idx_webhook_event_type', WebhookLog.event_type),
    
    # Failed webhooks
    Index('idx_webhook_failed', WebhookLog.status, WebhookLog.created_at.desc()),
    
    # Response time analysis
    Index('idx_webhook_response_time', WebhookLog.response_time),
    
    # Retry tracking
    Index('idx_webhook_retry_count', WebhookLog.retry_count),
]

# Performance indexes for APIKey model
api_key_indexes = [
    # User API keys
    Index('idx_api_key_user', APIKey.user_id),
    
    # Key lookup (hashed)
    Index('idx_api_key_hash', APIKey.key_hash),
    
    # Active keys
    Index('idx_api_key_active', APIKey.is_active, APIKey.expires_at),
    
    # Key name lookup
    Index('idx_api_key_name', APIKey.name),
    
    # Expiring keys
    Index('idx_api_key_expiring', APIKey.expires_at, APIKey.is_active),
    
    # Last used tracking
    Index('idx_api_key_last_used', APIKey.last_used_at),
]

# Performance indexes for UsageStats model
usage_stats_indexes = [
    # User usage tracking
    Index('idx_usage_stats_user_date', UsageStats.user_id, UsageStats.date.desc()),
    
    # Date range queries
    Index('idx_usage_stats_date', UsageStats.date.desc()),
    
    # Usage type filtering
    Index('idx_usage_stats_type', UsageStats.usage_type),
    
    # High usage identification
    Index('idx_usage_stats_count', UsageStats.usage_count),
    
    # Cost analysis
    Index('idx_usage_stats_cost', UsageStats.cost),
    
    # Monthly aggregation
    Index('idx_usage_stats_monthly', text('date_trunc(\'month\', date)'), UsageStats.user_id),
]

# Performance indexes for AuditLog model
audit_log_indexes = [
    # User activity tracking
    Index('idx_audit_log_user_created', AuditLog.user_id, AuditLog.created_at.desc()),
    
    # Action type filtering
    Index('idx_audit_log_action', AuditLog.action),
    
    # Resource tracking
    Index('idx_audit_log_resource', AuditLog.resource_type, AuditLog.resource_id),
    
    # IP address tracking
    Index('idx_audit_log_ip', AuditLog.ip_address),
    
    # User agent analysis
    Index('idx_audit_log_user_agent', AuditLog.user_agent),
    
    # Date range queries
    Index('idx_audit_log_created', AuditLog.created_at.desc()),
    
    # Security monitoring
    Index('idx_audit_log_security', AuditLog.action, AuditLog.ip_address, AuditLog.created_at.desc()),
]

# Composite indexes for complex queries
composite_indexes = [
    # User subscription status
    Index('idx_user_subscription_status', 
          User.id, User.is_active, 
          Subscription.status, Subscription.end_date),
    
    # Message conversation thread
    Index('idx_message_thread', 
          Message.conversation_id, Message.created_at.desc(), 
          Message.direction, Message.status),
    
    # AI usage by user and date
    Index('idx_ai_usage_user_date', 
          AIInteraction.user_id, AIInteraction.created_at.desc(),
          AIInteraction.tokens_used, AIInteraction.cost),
    
    # Webhook performance monitoring
    Index('idx_webhook_performance', 
          WebhookLog.whatsapp_account_id, WebhookLog.created_at.desc(),
          WebhookLog.status, WebhookLog.response_time),
]

# Full-text search indexes (PostgreSQL specific)
fulltext_indexes = [
    # Message content search
    Index('idx_message_content_fulltext', 
          text('to_tsvector(\'english\', content)'), 
          postgresql_using='gin'),
    
    # User search
    Index('idx_user_fulltext', 
          text('to_tsvector(\'english\', coalesce(first_name, \'\') || \' \' || coalesce(last_name, \'\') || \' \' || coalesce(email, \'\'))'), 
          postgresql_using='gin'),
    
    # Conversation search
    Index('idx_conversation_fulltext', 
          text('to_tsvector(\'english\', coalesce(contact_name, \'\') || \' \' || coalesce(contact_phone, \'\'))'), 
          postgresql_using='gin'),
]

# Partial indexes for specific conditions
partial_indexes = [
    # Active users only
    Index('idx_user_active_only', User.email, 
          postgresql_where=User.is_active == True),
    
    # Failed messages only
    Index('idx_message_failed_only', Message.created_at.desc(), 
          postgresql_where=Message.status == 'failed'),
    
    # Unread messages only
    Index('idx_message_unread_only', Message.conversation_id, Message.created_at.desc(), 
          postgresql_where=Message.is_read == False),
    
    # Active subscriptions only
    Index('idx_subscription_active_only', Subscription.user_id, Subscription.end_date, 
          postgresql_where=Subscription.is_active == True),
    
    # Recent AI interactions (last 30 days)
    Index('idx_ai_interaction_recent', AIInteraction.user_id, AIInteraction.created_at.desc(), 
          postgresql_where=text('created_at > NOW() - INTERVAL \'30 days\'')),
]

# All indexes combined
all_indexes = (
    user_indexes + 
    subscription_indexes + 
    whatsapp_account_indexes + 
    message_indexes + 
    conversation_indexes + 
    ai_interaction_indexes + 
    webhook_log_indexes + 
    api_key_indexes + 
    usage_stats_indexes + 
    audit_log_indexes + 
    composite_indexes + 
    fulltext_indexes + 
    partial_indexes
)

# Index creation functions
def create_all_indexes(engine):
    """Create all performance indexes."""
    with engine.connect() as conn:
        # Enable pg_trgm extension for trigram search
        try:
            conn.execute(text('CREATE EXTENSION IF NOT EXISTS pg_trgm;'))
            conn.commit()
        except Exception as e:
            print(f"Warning: Could not create pg_trgm extension: {e}")
        
        # Create all indexes
        for index in all_indexes:
            try:
                index.create(conn, checkfirst=True)
                print(f"Created index: {index.name}")
            except Exception as e:
                print(f"Warning: Could not create index {index.name}: {e}")
        
        conn.commit()

def drop_all_indexes(engine):
    """Drop all performance indexes."""
    with engine.connect() as conn:
        for index in all_indexes:
            try:
                index.drop(conn, checkfirst=True)
                print(f"Dropped index: {index.name}")
            except Exception as e:
                print(f"Warning: Could not drop index {index.name}: {e}")
        
        conn.commit()

# Index maintenance functions
def analyze_table_stats(engine, table_name):
    """Analyze table statistics for query optimization."""
    with engine.connect() as conn:
        conn.execute(text(f'ANALYZE {table_name};'))
        conn.commit()

def get_index_usage_stats(engine):
    """Get index usage statistics."""
    query = text("""
        SELECT 
            schemaname,
            tablename,
            indexname,
            idx_tup_read,
            idx_tup_fetch,
            idx_scan
        FROM pg_stat_user_indexes 
        ORDER BY idx_scan DESC;
    """)
    
    with engine.connect() as conn:
        result = conn.execute(query)
        return result.fetchall()

def get_unused_indexes(engine):
    """Find unused indexes that can be dropped."""
    query = text("""
        SELECT 
            schemaname,
            tablename,
            indexname,
            idx_scan,
            pg_size_pretty(pg_relation_size(indexrelid)) as size
        FROM pg_stat_user_indexes 
        WHERE idx_scan = 0
        ORDER BY pg_relation_size(indexrelid) DESC;
    """)
    
    with engine.connect() as conn:
        result = conn.execute(query)
        return result.fetchall()

def get_slow_queries(engine, limit=10):
    """Get slow queries that might benefit from indexing."""
    query = text(f"""
        SELECT 
            query,
            calls,
            total_time,
            mean_time,
            rows
        FROM pg_stat_statements 
        ORDER BY mean_time DESC 
        LIMIT {limit};
    """)
    
    with engine.connect() as conn:
        try:
            result = conn.execute(query)
            return result.fetchall()
        except Exception as e:
            print(f"pg_stat_statements extension not available: {e}")
            return []

# Index monitoring
def monitor_index_performance(engine):
    """Monitor index performance and provide recommendations."""
    print("=== Index Usage Statistics ===")
    usage_stats = get_index_usage_stats(engine)
    for stat in usage_stats[:20]:  # Top 20
        print(f"{stat.indexname}: {stat.idx_scan} scans")
    
    print("\n=== Unused Indexes ===")
    unused = get_unused_indexes(engine)
    for index in unused:
        print(f"{index.indexname} ({index.size}) - {index.idx_scan} scans")
    
    print("\n=== Slow Queries ===")
    slow_queries = get_slow_queries(engine)
    for query in slow_queries:
        print(f"Mean time: {query.mean_time:.2f}ms - {query.query[:100]}...")

# Database maintenance
def vacuum_analyze_all_tables(engine):
    """Vacuum and analyze all tables for optimal performance."""
    tables = [
        'users', 'subscriptions', 'whatsapp_accounts', 'messages', 
        'conversations', 'ai_interactions', 'webhook_logs', 'api_keys',
        'usage_stats', 'audit_logs'
    ]
    
    with engine.connect() as conn:
        for table in tables:
            try:
                conn.execute(text(f'VACUUM ANALYZE {table};'))
                print(f"Vacuumed and analyzed: {table}")
            except Exception as e:
                print(f"Error processing {table}: {e}")
        
        conn.commit()
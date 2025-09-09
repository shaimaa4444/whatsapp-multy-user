# 🗄️ دليل قاعدة البيانات - SaaS WhatsApp AI

## 📋 نظرة عامة

يستخدم المشروع قاعدة بيانات PostgreSQL مع Supabase كخدمة مُدارة، بالإضافة إلى ChromaDB لتخزين المتجهات (Vector Database) و Redis للتخزين المؤقت.

### هيكل قواعد البيانات

```
📊 Database Architecture
├── 🐘 PostgreSQL (Supabase)
│   ├── Users & Authentication
│   ├── Organizations & Tenants
│   ├── WhatsApp Integration
│   ├── Messages & Conversations
│   ├── Knowledge Base
│   └── Analytics & Logs
├── 🔍 ChromaDB (Vector Database)
│   ├── Document Embeddings
│   ├── Message Embeddings
│   └── Knowledge Vectors
└── ⚡ Redis (Cache & Sessions)
    ├── Session Storage
    ├── Rate Limiting
    └── Temporary Data
```

## 🚀 إعداد Supabase

### 1. إنشاء مشروع جديد

1. **إنشاء حساب Supabase**
   - اذهب إلى [supabase.com](https://supabase.com)
   - أنشئ حساب جديد أو سجل دخول

2. **إنشاء مشروع جديد**
   ```bash
   Project Name: SaaS WhatsApp AI
   Database Password: [strong-password]
   Region: [closest-to-your-users]
   ```

3. **الحصول على بيانات الاتصال**
   ```env
   # من Settings > API
   SUPABASE_URL=https://your-project.supabase.co
   SUPABASE_ANON_KEY=eyJ...
   SUPABASE_SERVICE_ROLE_KEY=eyJ...
   
   # من Settings > Database
   DATABASE_URL=postgresql://postgres:[password]@db.[project].supabase.co:5432/postgres
   ```

### 2. إعداد Row Level Security (RLS)

```sql
-- تفعيل RLS على جميع الجداول
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE whatsapp_accounts ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE knowledge_base ENABLE ROW LEVEL SECURITY;

-- سياسات الأمان للمستخدمين
CREATE POLICY "Users can view own data" ON users
    FOR SELECT USING (auth.uid() = id);

CREATE POLICY "Users can update own data" ON users
    FOR UPDATE USING (auth.uid() = id);

-- سياسات الأمان للمؤسسات
CREATE POLICY "Organization members can view" ON organizations
    FOR SELECT USING (
        id IN (
            SELECT organization_id FROM user_organizations 
            WHERE user_id = auth.uid()
        )
    );
```

## 📊 هيكل الجداول

### 1. جداول المستخدمين والمصادقة

#### جدول `users`
```sql
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    avatar_url TEXT,
    phone VARCHAR(20),
    is_active BOOLEAN DEFAULT true,
    email_verified BOOLEAN DEFAULT false,
    last_login TIMESTAMPTZ,
    preferences JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- فهارس للأداء
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_active ON users(is_active);
CREATE INDEX idx_users_created_at ON users(created_at);
```

#### جدول `organizations`
```sql
CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    slug VARCHAR(100) UNIQUE NOT NULL,
    description TEXT,
    logo_url TEXT,
    website VARCHAR(255),
    industry VARCHAR(100),
    size VARCHAR(50), -- 'startup', 'small', 'medium', 'large'
    plan VARCHAR(50) DEFAULT 'free', -- 'free', 'pro', 'enterprise'
    settings JSONB DEFAULT '{}',
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_organizations_slug ON organizations(slug);
CREATE INDEX idx_organizations_plan ON organizations(plan);
```

#### جدول `user_organizations`
```sql
CREATE TABLE user_organizations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(id) ON DELETE CASCADE,
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    role VARCHAR(50) DEFAULT 'member', -- 'owner', 'admin', 'member'
    permissions JSONB DEFAULT '[]',
    joined_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(user_id, organization_id)
);

CREATE INDEX idx_user_orgs_user ON user_organizations(user_id);
CREATE INDEX idx_user_orgs_org ON user_organizations(organization_id);
```

### 2. جداول WhatsApp

#### جدول `whatsapp_accounts`
```sql
CREATE TABLE whatsapp_accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    phone_number VARCHAR(20) NOT NULL,
    phone_number_id VARCHAR(100) NOT NULL,
    business_account_id VARCHAR(100) NOT NULL,
    access_token TEXT NOT NULL,
    webhook_verify_token VARCHAR(255),
    status VARCHAR(50) DEFAULT 'pending', -- 'pending', 'active', 'suspended', 'error'
    last_webhook_at TIMESTAMPTZ,
    settings JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(phone_number_id)
);

CREATE INDEX idx_whatsapp_org ON whatsapp_accounts(organization_id);
CREATE INDEX idx_whatsapp_phone ON whatsapp_accounts(phone_number);
CREATE INDEX idx_whatsapp_status ON whatsapp_accounts(status);
```

### 3. جداول المحادثات والرسائل

#### جدول `conversations`
```sql
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    whatsapp_account_id UUID REFERENCES whatsapp_accounts(id) ON DELETE CASCADE,
    customer_phone VARCHAR(20) NOT NULL,
    customer_name VARCHAR(255),
    customer_profile_url TEXT,
    status VARCHAR(50) DEFAULT 'active', -- 'active', 'closed', 'archived'
    assigned_to UUID REFERENCES users(id),
    tags TEXT[] DEFAULT '{}',
    metadata JSONB DEFAULT '{}',
    last_message_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(whatsapp_account_id, customer_phone)
);

CREATE INDEX idx_conversations_whatsapp ON conversations(whatsapp_account_id);
CREATE INDEX idx_conversations_customer ON conversations(customer_phone);
CREATE INDEX idx_conversations_status ON conversations(status);
CREATE INDEX idx_conversations_assigned ON conversations(assigned_to);
CREATE INDEX idx_conversations_last_message ON conversations(last_message_at);
```

#### جدول `messages`
```sql
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID REFERENCES conversations(id) ON DELETE CASCADE,
    whatsapp_message_id VARCHAR(255),
    direction VARCHAR(20) NOT NULL, -- 'inbound', 'outbound'
    type VARCHAR(50) NOT NULL, -- 'text', 'image', 'audio', 'video', 'document', 'location'
    content TEXT,
    media_url TEXT,
    media_mime_type VARCHAR(100),
    media_size INTEGER,
    status VARCHAR(50) DEFAULT 'sent', -- 'sent', 'delivered', 'read', 'failed'
    is_ai_generated BOOLEAN DEFAULT false,
    ai_model VARCHAR(100),
    ai_confidence DECIMAL(3,2),
    metadata JSONB DEFAULT '{}',
    sent_at TIMESTAMPTZ DEFAULT NOW(),
    delivered_at TIMESTAMPTZ,
    read_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(whatsapp_message_id)
);

CREATE INDEX idx_messages_conversation ON messages(conversation_id);
CREATE INDEX idx_messages_whatsapp_id ON messages(whatsapp_message_id);
CREATE INDEX idx_messages_direction ON messages(direction);
CREATE INDEX idx_messages_type ON messages(type);
CREATE INDEX idx_messages_status ON messages(status);
CREATE INDEX idx_messages_ai ON messages(is_ai_generated);
CREATE INDEX idx_messages_sent_at ON messages(sent_at);
```

### 4. جداول قاعدة المعرفة

#### جدول `knowledge_base`
```sql
CREATE TABLE knowledge_base (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    title VARCHAR(500) NOT NULL,
    content TEXT NOT NULL,
    content_type VARCHAR(50) DEFAULT 'text', -- 'text', 'pdf', 'docx', 'url'
    source_url TEXT,
    file_path TEXT,
    file_size INTEGER,
    tags TEXT[] DEFAULT '{}',
    category VARCHAR(100),
    language VARCHAR(10) DEFAULT 'ar',
    is_active BOOLEAN DEFAULT true,
    embedding_status VARCHAR(50) DEFAULT 'pending', -- 'pending', 'processing', 'completed', 'failed'
    embedding_model VARCHAR(100),
    chunk_count INTEGER DEFAULT 0,
    metadata JSONB DEFAULT '{}',
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_knowledge_org ON knowledge_base(organization_id);
CREATE INDEX idx_knowledge_category ON knowledge_base(category);
CREATE INDEX idx_knowledge_language ON knowledge_base(language);
CREATE INDEX idx_knowledge_active ON knowledge_base(is_active);
CREATE INDEX idx_knowledge_embedding_status ON knowledge_base(embedding_status);
CREATE INDEX idx_knowledge_created_by ON knowledge_base(created_by);
```

#### جدول `knowledge_chunks`
```sql
CREATE TABLE knowledge_chunks (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    knowledge_base_id UUID REFERENCES knowledge_base(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    content TEXT NOT NULL,
    token_count INTEGER,
    embedding_vector VECTOR(1536), -- OpenAI embedding dimension
    metadata JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE(knowledge_base_id, chunk_index)
);

CREATE INDEX idx_chunks_knowledge ON knowledge_chunks(knowledge_base_id);
CREATE INDEX idx_chunks_embedding ON knowledge_chunks USING ivfflat (embedding_vector vector_cosine_ops);
```

### 5. جداول التحليلات والإحصائيات

#### جدول `analytics_events`
```sql
CREATE TABLE analytics_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    organization_id UUID REFERENCES organizations(id) ON DELETE CASCADE,
    event_type VARCHAR(100) NOT NULL,
    event_data JSONB NOT NULL,
    user_id UUID REFERENCES users(id),
    session_id VARCHAR(255),
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_analytics_org ON analytics_events(organization_id);
CREATE INDEX idx_analytics_type ON analytics_events(event_type);
CREATE INDEX idx_analytics_user ON analytics_events(user_id);
CREATE INDEX idx_analytics_created_at ON analytics_events(created_at);
```

## 🔧 إعداد ChromaDB

### تثبيت وتكوين ChromaDB

```python
# requirements.txt
chromadb==0.4.18
sentence-transformers==2.2.2
```

### إعداد ChromaDB Client

```python
# backend/services/vector_db.py
import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer
import os

class VectorDBService:
    def __init__(self):
        # إعداد ChromaDB
        self.client = chromadb.PersistentClient(
            path=os.getenv('CHROMA_DB_PATH', './data/chroma'),
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # إعداد نموذج التضمين
        self.embedding_model = SentenceTransformer(
            'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
        )
        
        # إنشاء المجموعات
        self.knowledge_collection = self.client.get_or_create_collection(
            name="knowledge_base",
            metadata={"description": "Knowledge base embeddings"}
        )
        
        self.messages_collection = self.client.get_or_create_collection(
            name="messages",
            metadata={"description": "Message embeddings for context"}
        )
    
    def add_knowledge_chunk(self, chunk_id: str, content: str, metadata: dict):
        """إضافة قطعة معرفة إلى قاعدة البيانات المتجهة"""
        embedding = self.embedding_model.encode([content])[0].tolist()
        
        self.knowledge_collection.add(
            embeddings=[embedding],
            documents=[content],
            metadatas=[metadata],
            ids=[chunk_id]
        )
    
    def search_similar_knowledge(self, query: str, n_results: int = 5):
        """البحث عن معرفة مشابهة"""
        query_embedding = self.embedding_model.encode([query])[0].tolist()
        
        results = self.knowledge_collection.query(
            query_embeddings=[query_embedding],
            n_results=n_results,
            include=['documents', 'metadatas', 'distances']
        )
        
        return results
```

## ⚡ إعداد Redis

### تكوين Redis للتخزين المؤقت

```python
# backend/services/cache.py
import redis
import json
from typing import Any, Optional
import os

class CacheService:
    def __init__(self):
        self.redis_client = redis.Redis(
            host=os.getenv('REDIS_HOST', 'localhost'),
            port=int(os.getenv('REDIS_PORT', 6379)),
            db=int(os.getenv('REDIS_DB', 0)),
            password=os.getenv('REDIS_PASSWORD'),
            decode_responses=True
        )
    
    def set(self, key: str, value: Any, expire: int = 3600):
        """حفظ قيمة في الكاش"""
        serialized_value = json.dumps(value) if not isinstance(value, str) else value
        return self.redis_client.setex(key, expire, serialized_value)
    
    def get(self, key: str) -> Optional[Any]:
        """استرجاع قيمة من الكاش"""
        value = self.redis_client.get(key)
        if value is None:
            return None
        
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return value
    
    def delete(self, key: str):
        """حذف قيمة من الكاش"""
        return self.redis_client.delete(key)
    
    def exists(self, key: str) -> bool:
        """فحص وجود مفتاح"""
        return self.redis_client.exists(key) > 0
```

## 🔄 مهاجرات قاعدة البيانات

### إعداد Alembic

```bash
# تثبيت Alembic
pip install alembic

# تهيئة Alembic
cd backend
alembic init alembic
```

### تكوين Alembic

```python
# backend/alembic/env.py
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import os
import sys

# إضافة مسار المشروع
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from models import Base  # استيراد النماذج

# تكوين Alembic
config = context.config
config.set_main_option('sqlalchemy.url', os.getenv('DATABASE_URL'))

# تكوين target metadata
target_metadata = Base.metadata

def run_migrations_online():
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, 
            target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()

run_migrations_online()
```

### إنشاء مهاجرة جديدة

```bash
# إنشاء مهاجرة تلقائية
alembic revision --autogenerate -m "Add users and organizations tables"

# تطبيق المهاجرات
alembic upgrade head

# العودة لمهاجرة سابقة
alembic downgrade -1
```

## 📈 مراقبة الأداء

### فحص أداء قاعدة البيانات

```sql
-- فحص الاستعلامات البطيئة
SELECT 
    query,
    calls,
    total_time,
    mean_time,
    rows
FROM pg_stat_statements 
WHERE mean_time > 100  -- أكثر من 100ms
ORDER BY total_time DESC 
LIMIT 20;

-- فحص حجم الجداول
SELECT 
    schemaname,
    tablename,
    attname,
    n_distinct,
    correlation
FROM pg_stats 
WHERE schemaname = 'public'
ORDER BY n_distinct DESC;

-- فحص الفهارس غير المستخدمة
SELECT 
    schemaname,
    tablename,
    indexname,
    idx_tup_read,
    idx_tup_fetch
FROM pg_stat_user_indexes 
WHERE idx_tup_read = 0
ORDER BY schemaname, tablename;
```

### مراقبة Redis

```bash
# فحص معلومات Redis
redis-cli info memory
redis-cli info stats
redis-cli info replication

# فحص المفاتيح الأكثر استخداماً
redis-cli --hotkeys

# فحص استخدام الذاكرة
redis-cli memory usage [key]
```

## 🔒 أفضل الممارسات الأمنية

### 1. تشفير البيانات الحساسة

```python
# backend/utils/encryption.py
from cryptography.fernet import Fernet
import os
import base64

class EncryptionService:
    def __init__(self):
        key = os.getenv('ENCRYPTION_KEY')
        if not key:
            raise ValueError("ENCRYPTION_KEY environment variable is required")
        self.cipher = Fernet(key.encode())
    
    def encrypt(self, data: str) -> str:
        """تشفير النص"""
        encrypted_data = self.cipher.encrypt(data.encode())
        return base64.urlsafe_b64encode(encrypted_data).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        """فك تشفير النص"""
        encrypted_bytes = base64.urlsafe_b64decode(encrypted_data.encode())
        decrypted_data = self.cipher.decrypt(encrypted_bytes)
        return decrypted_data.decode()
```

### 2. تدقيق العمليات

```sql
-- جدول تدقيق العمليات
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    table_name VARCHAR(100) NOT NULL,
    operation VARCHAR(20) NOT NULL, -- 'INSERT', 'UPDATE', 'DELETE'
    old_values JSONB,
    new_values JSONB,
    user_id UUID REFERENCES users(id),
    ip_address INET,
    user_agent TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- دالة تدقيق تلقائية
CREATE OR REPLACE FUNCTION audit_trigger_function()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'DELETE' THEN
        INSERT INTO audit_logs (table_name, operation, old_values, user_id)
        VALUES (TG_TABLE_NAME, TG_OP, row_to_json(OLD), current_setting('app.user_id', true)::UUID);
        RETURN OLD;
    ELSIF TG_OP = 'UPDATE' THEN
        INSERT INTO audit_logs (table_name, operation, old_values, new_values, user_id)
        VALUES (TG_TABLE_NAME, TG_OP, row_to_json(OLD), row_to_json(NEW), current_setting('app.user_id', true)::UUID);
        RETURN NEW;
    ELSIF TG_OP = 'INSERT' THEN
        INSERT INTO audit_logs (table_name, operation, new_values, user_id)
        VALUES (TG_TABLE_NAME, TG_OP, row_to_json(NEW), current_setting('app.user_id', true)::UUID);
        RETURN NEW;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;
```

## 🔧 أدوات الصيانة

### سكريبت النسخ الاحتياطي

```bash
#!/bin/bash
# scripts/backup_database.sh

set -e

DATE=$(date +"%Y%m%d_%H%M%S")
BACKUP_DIR="/backups/database"
BACKUP_FILE="$BACKUP_DIR/backup_$DATE.sql"

echo "🔄 Starting database backup..."

# إنشاء مجلد النسخ الاحتياطية
mkdir -p $BACKUP_DIR

# إنشاء النسخة الاحتياطية
pg_dump $DATABASE_URL > $BACKUP_FILE

# ضغط النسخة الاحتياطية
gzip $BACKUP_FILE

# رفع إلى S3 (اختياري)
if [ ! -z "$AWS_S3_BUCKET" ]; then
    aws s3 cp "$BACKUP_FILE.gz" "s3://$AWS_S3_BUCKET/backups/database/"
fi

# حذف النسخ القديمة (أكثر من 30 يوم)
find $BACKUP_DIR -name "backup_*.sql.gz" -mtime +30 -delete

echo "✅ Database backup completed: $BACKUP_FILE.gz"
```

### سكريبت تنظيف قاعدة البيانات

```sql
-- scripts/cleanup_database.sql

-- حذف الرسائل القديمة (أكثر من 6 أشهر)
DELETE FROM messages 
WHERE created_at < NOW() - INTERVAL '6 months'
AND conversation_id IN (
    SELECT id FROM conversations 
    WHERE status = 'archived'
);

-- حذف جلسات منتهية الصلاحية
DELETE FROM user_sessions 
WHERE expires_at < NOW();

-- حذف أحداث التحليلات القديمة (أكثر من سنة)
DELETE FROM analytics_events 
WHERE created_at < NOW() - INTERVAL '1 year';

-- تحديث إحصائيات الجداول
ANALYZE;

-- إعادة فهرسة الجداول الكبيرة
REINDEX TABLE messages;
REINDEX TABLE conversations;
REINDEX TABLE analytics_events;
```

---

**آخر تحديث:** ديسمبر 2024  
**الإصدار:** 1.0.0  
**المطورون:** فريق SaaS WhatsApp AI
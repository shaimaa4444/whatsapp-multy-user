# 👨‍💻 دليل المطورين - SaaS WhatsApp AI

> دليل شامل للمطورين للمساهمة في تطوير وصيانة منصة WhatsApp AI

## 📋 جدول المحتويات

- [نظرة عامة على المشروع](#نظرة-عامة-على-المشروع)
- [هيكل المشروع](#هيكل-المشروع)
- [إعداد بيئة التطوير](#إعداد-بيئة-التطوير)
- [معمارية النظام](#معمارية-النظام)
- [المكونات الأساسية](#المكونات-الأساسية)
- [إضافة ميزة جديدة](#إضافة-ميزة-جديدة)
- [تشغيل الاختبارات](#تشغيل-الاختبارات)
- [معايير الكود](#معايير-الكود)
- [CI/CD والنشر](#cicd-والنشر)
- [استكشاف الأخطاء](#استكشاف-الأخطاء)
- [المساهمة](#المساهمة)

## 🌍 نظرة عامة على المشروع

### الهدف
منصة SaaS لتوفير خدمات الذكاء الاصطناعي عبر WhatsApp باستخدام تقنيات RAG (Retrieval-Augmented Generation) و LLM.

### التقنيات المستخدمة

#### Backend
- **Python 3.11+**: اللغة الأساسية
- **FastAPI**: إطار عمل API
- **SQLAlchemy**: ORM لقاعدة البيانات
- **PostgreSQL**: قاعدة البيانات الرئيسية
- **Redis**: التخزين المؤقت والجلسات
- **ChromaDB**: قاعدة البيانات المتجهة
- **OpenAI API**: نماذج الذكاء الاصطناعي
- **WhatsApp Business API**: تكامل WhatsApp

#### Frontend
- **Next.js 14**: إطار عمل React
- **TypeScript**: لغة البرمجة
- **Tailwind CSS**: تصميم UI
- **Zustand**: إدارة الحالة
- **React Query**: إدارة البيانات
- **React Hook Form**: إدارة النماذج

#### DevOps
- **Docker**: الحاويات
- **Docker Compose**: تنسيق الخدمات
- **GitHub Actions**: CI/CD
- **Nginx**: خادم الويب
- **Grafana/Prometheus**: المراقبة

## 📁 هيكل المشروع

```
SaaS-AI-Whatsapp/
├── backend/                    # خادم Python/FastAPI
│   ├── app/
│   │   ├── api/               # نقاط النهاية API
│   │   │   ├── v1/
│   │   │   │   ├── auth.py    # المصادقة
│   │   │   │   ├── whatsapp.py # WhatsApp API
│   │   │   │   ├── messages.py # إدارة الرسائل
│   │   │   │   ├── knowledge.py # قاعدة المعرفة
│   │   │   │   └── ai.py      # الذكاء الاصطناعي
│   │   ├── core/              # الإعدادات الأساسية
│   │   │   ├── config.py      # إعدادات التطبيق
│   │   │   ├── security.py    # الأمان والتشفير
│   │   │   └── database.py    # إعداد قاعدة البيانات
│   │   ├── models/            # نماذج قاعدة البيانات
│   │   │   ├── user.py        # نموذج المستخدم
│   │   │   ├── message.py     # نموذج الرسالة
│   │   │   └── knowledge.py   # نموذج المعرفة
│   │   ├── services/          # منطق العمل
│   │   │   ├── whatsapp/      # خدمات WhatsApp
│   │   │   ├── ai/            # خدمات الذكاء الاصطناعي
│   │   │   └── knowledge/     # خدمات قاعدة المعرفة
│   │   ├── utils/             # أدوات مساعدة
│   │   └── tests/             # الاختبارات
│   ├── alembic/               # مهاجرات قاعدة البيانات
│   ├── requirements.txt       # تبعيات Python
│   └── Dockerfile            # حاوية Docker
├── packages/
│   └── frontend/              # تطبيق Next.js
│       ├── src/
│       │   ├── app/           # صفحات التطبيق
│       │   ├── components/    # مكونات React
│       │   ├── hooks/         # React Hooks مخصصة
│       │   ├── lib/           # مكتبات مساعدة
│       │   ├── stores/        # إدارة الحالة
│       │   └── types/         # تعريفات TypeScript
│       ├── public/            # الملفات العامة
│       ├── package.json       # تبعيات Node.js
│       └── Dockerfile        # حاوية Docker
├── scripts/                   # سكريبتات مساعدة
│   ├── setup.py             # إعداد المشروع
│   ├── backup.py             # النسخ الاحتياطي
│   └── deploy.py             # النشر
├── docs/                      # التوثيق
├── docker-compose.yml         # تكوين Docker Compose
├── .github/workflows/         # GitHub Actions
└── README.md                 # ملف README الرئيسي
```

## 🛠️ إعداد بيئة التطوير

### المتطلبات الأساسية

```bash
# تحقق من الإصدارات
python --version  # 3.11+
node --version    # 18+
docker --version  # 20+
git --version     # 2.30+
```

### 1. استنساخ المشروع

```bash
# استنساخ المستودع
git clone https://github.com/yourorg/saas-whatsapp-ai.git
cd saas-whatsapp-ai

# إنشاء فرع للتطوير
git checkout -b feature/your-feature-name
```

### 2. إعداد Backend

```bash
# الانتقال إلى مجلد Backend
cd backend

# إنشاء بيئة افتراضية
python -m venv venv

# تفعيل البيئة الافتراضية
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate

# تثبيت التبعيات
pip install -r requirements.txt

# إعداد متغيرات البيئة
cp .env.example .env
# قم بتحرير .env وإضافة القيم المطلوبة

# تشغيل مهاجرات قاعدة البيانات
alembic upgrade head

# تشغيل الخادم
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. إعداد Frontend

```bash
# الانتقال إلى مجلد Frontend
cd packages/frontend

# تثبيت التبعيات
npm install

# إعداد متغيرات البيئة
cp .env.example .env.local
# قم بتحرير .env.local

# تشغيل خادم التطوير
npm run dev
```

### 4. إعداد قواعد البيانات

```bash
# تشغيل PostgreSQL و Redis باستخدام Docker
docker-compose up -d postgres redis

# أو تثبيت محلي
# PostgreSQL
sudo apt install postgresql postgresql-contrib
# Redis
sudo apt install redis-server
```

### 5. التحقق من الإعداد

```bash
# تشغيل سكريبت التحقق
python scripts/check_environment.py

# اختبار API
curl http://localhost:8000/health

# اختبار Frontend
curl http://localhost:3000
```

## 🏗️ معمارية النظام

### نظرة عامة على التدفق

```mermaid
graph TD
    A[WhatsApp User] --> B[WhatsApp Business API]
    B --> C[Webhook Handler]
    C --> D[Message Orchestrator]
    D --> E[AI Service]
    E --> F[Knowledge Base]
    E --> G[LLM Provider]
    D --> H[Response Generator]
    H --> I[WhatsApp Sender]
    I --> B
    B --> A
    
    J[Web Dashboard] --> K[Frontend App]
    K --> L[Backend API]
    L --> M[Database]
    L --> N[Redis Cache]
```

### طبقات النظام

#### 1. طبقة العرض (Presentation Layer)
- **Frontend**: Next.js Dashboard
- **API**: FastAPI Endpoints
- **Webhooks**: WhatsApp Integration

#### 2. طبقة منطق العمل (Business Logic Layer)
- **Message Orchestrator**: تنسيق معالجة الرسائل
- **AI Service**: خدمات الذكاء الاصطناعي
- **Knowledge Service**: إدارة قاعدة المعرفة
- **User Service**: إدارة المستخدمين

#### 3. طبقة البيانات (Data Layer)
- **PostgreSQL**: البيانات الرئيسية
- **ChromaDB**: البيانات المتجهة
- **Redis**: التخزين المؤقت
- **S3**: تخزين الملفات

## 🧩 المكونات الأساسية

### 1. Message Orchestrator

```python
# backend/app/services/message_orchestrator.py

from typing import Dict, Any, Optional
from app.models.message import Message, MessageType, MessageDirection
from app.services.ai.llm_service import LLMService
from app.services.knowledge.knowledge_service import KnowledgeService
from app.services.whatsapp.whatsapp_service import WhatsAppService
from app.core.logging import get_logger

logger = get_logger(__name__)

class MessageOrchestrator:
    """
    منسق الرسائل - المكون المسؤول عن تنسيق معالجة الرسائل الواردة والصادرة
    
    يقوم هذا المكون بـ:
    - استقبال الرسائل من WhatsApp
    - تحليل نوع الرسالة ومحتواها
    - توجيه الرسالة للخدمة المناسبة (AI، قاعدة المعرفة، إلخ)
    - توليد الرد المناسب
    - إرسال الرد عبر WhatsApp
    """
    
    def __init__(
        self,
        llm_service: LLMService,
        knowledge_service: KnowledgeService,
        whatsapp_service: WhatsAppService
    ):
        """
        تهيئة منسق الرسائل
        
        Args:
            llm_service: خدمة نماذج اللغة الكبيرة
            knowledge_service: خدمة قاعدة المعرفة
            whatsapp_service: خدمة WhatsApp
        """
        self.llm_service = llm_service
        self.knowledge_service = knowledge_service
        self.whatsapp_service = whatsapp_service
    
    async def process_incoming_message(
        self, 
        message_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        معالجة رسالة واردة من WhatsApp
        
        Args:
            message_data: بيانات الرسالة الواردة من WhatsApp webhook
            
        Returns:
            Dict containing response data or None if no response needed
            
        Raises:
            MessageProcessingError: في حالة فشل معالجة الرسالة
        """
        try:
            # تحليل بيانات الرسالة
            parsed_message = await self._parse_whatsapp_message(message_data)
            
            # حفظ الرسالة في قاعدة البيانات
            message = await self._save_message(parsed_message)
            
            # تحديد نوع المعالجة المطلوبة
            processing_type = await self._determine_processing_type(message)
            
            # معالجة الرسالة حسب النوع
            response = await self._process_by_type(message, processing_type)
            
            # إرسال الرد إذا كان متوفراً
            if response:
                await self._send_response(message, response)
            
            return response
            
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}", exc_info=True)
            # إرسال رسالة خطأ عامة للمستخدم
            await self._send_error_response(message_data.get('from'))
            raise
    
    async def _parse_whatsapp_message(
        self, 
        message_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        تحليل بيانات رسالة WhatsApp الواردة
        
        Args:
            message_data: البيانات الخام من WhatsApp
            
        Returns:
            Dict containing parsed message information
        """
        # استخراج المعلومات الأساسية
        phone_number = message_data.get('from')
        message_id = message_data.get('id')
        timestamp = message_data.get('timestamp')
        
        # تحديد نوع الرسالة ومحتواها
        message_type = message_data.get('type')
        content = await self._extract_message_content(message_data, message_type)
        
        return {
            'phone_number': phone_number,
            'message_id': message_id,
            'timestamp': timestamp,
            'type': message_type,
            'content': content,
            'raw_data': message_data
        }
    
    async def _determine_processing_type(
        self, 
        message: Message
    ) -> str:
        """
        تحديد نوع المعالجة المطلوبة للرسالة
        
        Args:
            message: كائن الرسالة
            
        Returns:
            نوع المعالجة: 'ai_response', 'knowledge_search', 'human_handoff'
        """
        # تحليل محتوى الرسالة لتحديد النوع
        if message.type == MessageType.TEXT:
            # فحص الكلمات المفتاحية
            content = message.content.lower()
            
            if any(keyword in content for keyword in ['مساعدة', 'help', 'دعم']):
                return 'human_handoff'
            elif any(keyword in content for keyword in ['سعر', 'منتج', 'خدمة']):
                return 'knowledge_search'
            else:
                return 'ai_response'
        
        elif message.type in [MessageType.IMAGE, MessageType.DOCUMENT]:
            return 'media_processing'
        
        return 'ai_response'
    
    async def _process_by_type(
        self, 
        message: Message, 
        processing_type: str
    ) -> Optional[Dict[str, Any]]:
        """
        معالجة الرسالة حسب النوع المحدد
        
        Args:
            message: كائن الرسالة
            processing_type: نوع المعالجة
            
        Returns:
            بيانات الرد المولد
        """
        if processing_type == 'ai_response':
            return await self._generate_ai_response(message)
        
        elif processing_type == 'knowledge_search':
            return await self._search_knowledge_base(message)
        
        elif processing_type == 'human_handoff':
            return await self._initiate_human_handoff(message)
        
        elif processing_type == 'media_processing':
            return await self._process_media_message(message)
        
        return None
    
    async def _generate_ai_response(
        self, 
        message: Message
    ) -> Dict[str, Any]:
        """
        توليد رد ذكي باستخدام نماذج اللغة
        
        Args:
            message: كائن الرسالة
            
        Returns:
            بيانات الرد المولد من AI
        """
        # الحصول على سياق المحادثة
        conversation_context = await self._get_conversation_context(
            message.phone_number
        )
        
        # البحث في قاعدة المعرفة للحصول على معلومات ذات صلة
        relevant_knowledge = await self.knowledge_service.search(
            query=message.content,
            limit=3
        )
        
        # توليد الرد باستخدام LLM
        response = await self.llm_service.generate_response(
            message=message.content,
            context=conversation_context,
            knowledge=relevant_knowledge,
            user_id=message.user_id
        )
        
        return {
            'type': 'text',
            'content': response.content,
            'confidence_score': response.confidence_score,
            'sources': response.sources_used
        }
```

### 2. AI Service

```python
# backend/app/services/ai/llm_service.py

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from openai import AsyncOpenAI
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

@dataclass
class AIResponse:
    """
    كلاس لتمثيل استجابة الذكاء الاصطناعي
    
    Attributes:
        content: محتوى الرد
        confidence_score: درجة الثقة في الرد (0-1)
        sources_used: المصادر المستخدمة في توليد الرد
        tokens_used: عدد الرموز المستخدمة
        generation_time: وقت التوليد بالثواني
    """
    content: str
    confidence_score: float
    sources_used: List[Dict[str, Any]]
    tokens_used: int
    generation_time: float

class LLMService:
    """
    خدمة نماذج اللغة الكبيرة - مسؤولة عن التفاعل مع OpenAI API
    
    تقوم هذه الخدمة بـ:
    - توليد الردود الذكية
    - تحليل المشاعر
    - تلخيص النصوص
    - ترجمة المحتوى
    - تصنيف الرسائل
    """
    
    def __init__(self):
        """
        تهيئة خدمة LLM
        """
        self.client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            organization=settings.OPENAI_ORGANIZATION
        )
        self.default_model = settings.OPENAI_MODEL
        self.cheap_model = settings.OPENAI_CHEAP_MODEL
    
    async def generate_response(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None,
        knowledge: Optional[List[Dict[str, Any]]] = None,
        user_id: Optional[str] = None,
        **kwargs
    ) -> AIResponse:
        """
        توليد رد ذكي للرسالة
        
        Args:
            message: نص الرسالة
            context: سياق المحادثة
            knowledge: معلومات من قاعدة المعرفة
            user_id: معرف المستخدم
            **kwargs: معاملات إضافية
            
        Returns:
            AIResponse object containing the generated response
            
        Raises:
            LLMServiceError: في حالة فشل توليد الرد
        """
        try:
            start_time = time.time()
            
            # بناء الـ prompt
            system_prompt = self._build_system_prompt(user_id)
            user_prompt = self._build_user_prompt(
                message, context, knowledge
            )
            
            # استدعاء OpenAI API
            response = await self.client.chat.completions.create(
                model=kwargs.get('model', self.default_model),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=kwargs.get('max_tokens', settings.OPENAI_MAX_TOKENS),
                temperature=kwargs.get('temperature', settings.OPENAI_TEMPERATURE),
                top_p=kwargs.get('top_p', 0.9),
                frequency_penalty=0.1,
                presence_penalty=0.1
            )
            
            generation_time = time.time() - start_time
            
            # استخراج المحتوى
            content = response.choices[0].message.content
            tokens_used = response.usage.total_tokens
            
            # حساب درجة الثقة (مبسط)
            confidence_score = self._calculate_confidence_score(
                response, knowledge
            )
            
            # تحديد المصادر المستخدمة
            sources_used = self._extract_sources_used(knowledge)
            
            return AIResponse(
                content=content,
                confidence_score=confidence_score,
                sources_used=sources_used,
                tokens_used=tokens_used,
                generation_time=generation_time
            )
            
        except Exception as e:
            logger.error(f"Error generating AI response: {str(e)}", exc_info=True)
            raise LLMServiceError(f"Failed to generate response: {str(e)}")
    
    def _build_system_prompt(self, user_id: Optional[str] = None) -> str:
        """
        بناء الـ system prompt للذكاء الاصطناعي
        
        Args:
            user_id: معرف المستخدم لتخصيص الرد
            
        Returns:
            نص الـ system prompt
        """
        base_prompt = """
        أنت مساعد ذكي متخصص في خدمة العملاء عبر WhatsApp.
        
        مهامك:
        - الرد على استفسارات العملاء بطريقة مهنية ومفيدة
        - استخدام المعلومات من قاعدة المعرفة عند الحاجة
        - الحفاظ على نبرة ودية ومهنية
        - طلب توضيحات إضافية عند الحاجة
        - تحويل المحادثة للدعم البشري في الحالات المعقدة
        
        قواعد مهمة:
        - اكتب باللغة العربية إلا إذا طُلب منك غير ذلك
        - كن مختصراً ومفيداً
        - لا تخترع معلومات غير موجودة في قاعدة المعرفة
        - اعتذر بأدب إذا لم تتمكن من المساعدة
        """
        
        # إضافة تخصيصات حسب المستخدم إذا كان متوفراً
        if user_id:
            # يمكن إضافة معلومات مخصصة للمستخدم هنا
            pass
        
        return base_prompt.strip()
    
    def _build_user_prompt(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None,
        knowledge: Optional[List[Dict[str, Any]]] = None
    ) -> str:
        """
        بناء الـ user prompt مع السياق والمعرفة
        
        Args:
            message: رسالة المستخدم
            context: سياق المحادثة
            knowledge: معلومات من قاعدة المعرفة
            
        Returns:
            نص الـ user prompt المكتمل
        """
        prompt_parts = []
        
        # إضافة سياق المحادثة
        if context and context.get('previous_messages'):
            prompt_parts.append("سياق المحادثة السابقة:")
            for prev_msg in context['previous_messages'][-3:]:  # آخر 3 رسائل
                direction = "العميل" if prev_msg['direction'] == 'inbound' else "المساعد"
                prompt_parts.append(f"{direction}: {prev_msg['content']}")
            prompt_parts.append("")
        
        # إضافة المعلومات من قاعدة المعرفة
        if knowledge:
            prompt_parts.append("معلومات ذات صلة من قاعدة المعرفة:")
            for item in knowledge:
                prompt_parts.append(f"- {item['content']}")
            prompt_parts.append("")
        
        # إضافة الرسالة الحالية
        prompt_parts.append(f"رسالة العميل الحالية: {message}")
        prompt_parts.append("")
        prompt_parts.append("يرجى الرد على العميل:")
        
        return "\n".join(prompt_parts)
```

### 3. Knowledge Service

```python
# backend/app/services/knowledge/knowledge_service.py

import chromadb
from typing import List, Dict, Any, Optional
from sentence_transformers import SentenceTransformer
from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

class KnowledgeService:
    """
    خدمة قاعدة المعرفة - مسؤولة عن إدارة والبحث في قاعدة المعرفة
    
    تقوم هذه الخدمة بـ:
    - فهرسة المستندات والنصوص
    - البحث الدلالي في المحتوى
    - إدارة مجموعات المعرفة
    - تحديث وحذف المحتوى
    """
    
    def __init__(self):
        """
        تهيئة خدمة قاعدة المعرفة
        """
        # تهيئة ChromaDB
        self.chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_DB_PATH
        )
        
        # تهيئة نموذج التضمين
        self.embedding_model = SentenceTransformer(
            settings.EMBEDDING_MODEL
        )
        
        # الحصول على أو إنشاء المجموعة
        self.collection = self.chroma_client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION_NAME,
            metadata={"description": "Knowledge base for WhatsApp AI"}
        )
    
    async def add_document(
        self,
        content: str,
        metadata: Dict[str, Any],
        document_id: Optional[str] = None
    ) -> str:
        """
        إضافة مستند جديد إلى قاعدة المعرفة
        
        Args:
            content: محتوى المستند
            metadata: معلومات إضافية عن المستند
            document_id: معرف المستند (اختياري)
            
        Returns:
            معرف المستند المضاف
            
        Raises:
            KnowledgeServiceError: في حالة فشل إضافة المستند
        """
        try:
            # تقسيم المحتوى إلى أجزاء
            chunks = self._split_content(content)
            
            # توليد التضمينات
            embeddings = self.embedding_model.encode(chunks)
            
            # إنشاء معرفات للأجزاء
            chunk_ids = [
                f"{document_id or 'doc'}_{i}" 
                for i in range(len(chunks))
            ]
            
            # إضافة معلومات إضافية لكل جزء
            chunk_metadatas = [
                {**metadata, "chunk_index": i, "total_chunks": len(chunks)}
                for i in range(len(chunks))
            ]
            
            # إضافة إلى ChromaDB
            self.collection.add(
                documents=chunks,
                embeddings=embeddings.tolist(),
                metadatas=chunk_metadatas,
                ids=chunk_ids
            )
            
            logger.info(f"Added document with {len(chunks)} chunks to knowledge base")
            return document_id or chunk_ids[0].split('_')[0]
            
        except Exception as e:
            logger.error(f"Error adding document to knowledge base: {str(e)}")
            raise KnowledgeServiceError(f"Failed to add document: {str(e)}")
    
    async def search(
        self,
        query: str,
        limit: int = 5,
        similarity_threshold: float = 0.7,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        البحث في قاعدة المعرفة
        
        Args:
            query: نص البحث
            limit: عدد النتائج المطلوبة
            similarity_threshold: حد التشابه الأدنى
            filters: مرشحات إضافية
            
        Returns:
            قائمة بنتائج البحث
        """
        try:
            # توليد تضمين للاستعلام
            query_embedding = self.embedding_model.encode([query])
            
            # البحث في ChromaDB
            results = self.collection.query(
                query_embeddings=query_embedding.tolist(),
                n_results=limit * 2,  # نحصل على أكثر ثم نرشح
                where=filters
            )
            
            # معالجة النتائج
            processed_results = []
            for i, (doc, metadata, distance) in enumerate(zip(
                results['documents'][0],
                results['metadatas'][0],
                results['distances'][0]
            )):
                # تحويل المسافة إلى درجة تشابه
                similarity_score = 1 - distance
                
                # تطبيق حد التشابه
                if similarity_score >= similarity_threshold:
                    processed_results.append({
                        'content': doc,
                        'similarity_score': similarity_score,
                        'metadata': metadata,
                        'rank': i + 1
                    })
            
            # ترتيب حسب درجة التشابه
            processed_results.sort(
                key=lambda x: x['similarity_score'], 
                reverse=True
            )
            
            return processed_results[:limit]
            
        except Exception as e:
            logger.error(f"Error searching knowledge base: {str(e)}")
            raise KnowledgeServiceError(f"Search failed: {str(e)}")
    
    def _split_content(
        self, 
        content: str, 
        chunk_size: int = 1000, 
        overlap: int = 200
    ) -> List[str]:
        """
        تقسيم المحتوى إلى أجزاء صغيرة
        
        Args:
            content: المحتوى المراد تقسيمه
            chunk_size: حجم كل جزء
            overlap: التداخل بين الأجزاء
            
        Returns:
            قائمة بالأجزاء المقسمة
        """
        chunks = []
        start = 0
        
        while start < len(content):
            end = start + chunk_size
            
            # البحث عن نقطة قطع مناسبة (نهاية جملة)
            if end < len(content):
                # البحث عن آخر نقطة أو سطر جديد
                last_period = content.rfind('.', start, end)
                last_newline = content.rfind('\n', start, end)
                
                cut_point = max(last_period, last_newline)
                if cut_point > start:
                    end = cut_point + 1
            
            chunk = content[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            start = end - overlap
        
        return chunks
```

## 🆕 إضافة ميزة جديدة

### خطوات إضافة ميزة جديدة

#### 1. التخطيط والتصميم

```bash
# إنشاء فرع جديد
git checkout -b feature/new-feature-name

# إنشاء ملف التصميم
touch docs/features/new-feature-design.md
```

#### 2. تطوير Backend

```python
# إنشاء نموذج جديد
# backend/app/models/new_feature.py

from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func
from app.core.database import Base

class NewFeature(Base):
    """
    نموذج الميزة الجديدة
    
    Attributes:
        id: المعرف الفريد
        name: اسم الميزة
        description: وصف الميزة
        created_at: تاريخ الإنشاء
        updated_at: تاريخ آخر تحديث
    """
    __tablename__ = "new_features"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
```

```python
# إنشاء خدمة جديدة
# backend/app/services/new_feature_service.py

from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.new_feature import NewFeature
from app.core.logging import get_logger

logger = get_logger(__name__)

class NewFeatureService:
    """
    خدمة الميزة الجديدة
    
    تقوم هذه الخدمة بـ:
    - إدارة الميزة الجديدة
    - معالجة منطق العمل
    - التفاعل مع قاعدة البيانات
    """
    
    def __init__(self, db: Session):
        """
        تهيئة خدمة الميزة الجديدة
        
        Args:
            db: جلسة قاعدة البيانات
        """
        self.db = db
    
    async def create_feature(
        self, 
        name: str, 
        description: Optional[str] = None
    ) -> NewFeature:
        """
        إنشاء ميزة جديدة
        
        Args:
            name: اسم الميزة
            description: وصف الميزة
            
        Returns:
            كائن الميزة المنشأة
            
        Raises:
            NewFeatureServiceError: في حالة فشل الإنشاء
        """
        try:
            feature = NewFeature(
                name=name,
                description=description
            )
            
            self.db.add(feature)
            self.db.commit()
            self.db.refresh(feature)
            
            logger.info(f"Created new feature: {name}")
            return feature
            
        except Exception as e:
            self.db.rollback()
            logger.error(f"Error creating feature: {str(e)}")
            raise NewFeatureServiceError(f"Failed to create feature: {str(e)}")
```

```python
# إنشاء API endpoint
# backend/app/api/v1/new_feature.py

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.services.new_feature_service import NewFeatureService
from app.schemas.new_feature import NewFeatureCreate, NewFeatureResponse
from app.core.auth import get_current_user

router = APIRouter(prefix="/new-feature", tags=["new-feature"])

@router.post(
    "/",
    response_model=NewFeatureResponse,
    status_code=status.HTTP_201_CREATED
)
async def create_new_feature(
    feature_data: NewFeatureCreate,
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    إنشاء ميزة جديدة
    
    Args:
        feature_data: بيانات الميزة الجديدة
        db: جلسة قاعدة البيانات
        current_user: المستخدم الحالي
        
    Returns:
        بيانات الميزة المنشأة
    """
    service = NewFeatureService(db)
    
    try:
        feature = await service.create_feature(
            name=feature_data.name,
            description=feature_data.description
        )
        return feature
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
```

#### 3. تطوير Frontend

```typescript
// packages/frontend/src/types/new-feature.ts

/**
 * نوع بيانات الميزة الجديدة
 */
export interface NewFeature {
  id: number;
  name: string;
  description?: string;
  createdAt: string;
  updatedAt?: string;
}

/**
 * نوع بيانات إنشاء ميزة جديدة
 */
export interface CreateNewFeatureData {
  name: string;
  description?: string;
}
```

```typescript
// packages/frontend/src/lib/api/new-feature.ts

import { apiClient } from './client';
import type { NewFeature, CreateNewFeatureData } from '@/types/new-feature';

/**
 * API functions for new feature management
 */
export const newFeatureApi = {
  /**
   * إنشاء ميزة جديدة
   * @param data بيانات الميزة الجديدة
   * @returns Promise<NewFeature>
   */
  async create(data: CreateNewFeatureData): Promise<NewFeature> {
    const response = await apiClient.post('/new-feature', data);
    return response.data;
  },

  /**
   * الحصول على قائمة الميزات
   * @returns Promise<NewFeature[]>
   */
  async list(): Promise<NewFeature[]> {
    const response = await apiClient.get('/new-feature');
    return response.data;
  },

  /**
   * الحصول على ميزة محددة
   * @param id معرف الميزة
   * @returns Promise<NewFeature>
   */
  async get(id: number): Promise<NewFeature> {
    const response = await apiClient.get(`/new-feature/${id}`);
    return response.data;
  }
};
```

```tsx
// packages/frontend/src/components/new-feature/NewFeatureForm.tsx

import React from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import type { CreateNewFeatureData } from '@/types/new-feature';

// Schema للتحقق من البيانات
const newFeatureSchema = z.object({
  name: z.string().min(1, 'اسم الميزة مطلوب').max(255, 'الاسم طويل جداً'),
  description: z.string().optional()
});

interface NewFeatureFormProps {
  onSubmit: (data: CreateNewFeatureData) => Promise<void>;
  isLoading?: boolean;
}

/**
 * نموذج إنشاء ميزة جديدة
 */
export const NewFeatureForm: React.FC<NewFeatureFormProps> = ({
  onSubmit,
  isLoading = false
}) => {
  const {
    register,
    handleSubmit,
    formState: { errors },
    reset
  } = useForm<CreateNewFeatureData>({
    resolver: zodResolver(newFeatureSchema)
  });

  const handleFormSubmit = async (data: CreateNewFeatureData) => {
    try {
      await onSubmit(data);
      reset(); // إعادة تعيين النموذج بعد النجاح
    } catch (error) {
      console.error('Error creating feature:', error);
    }
  };

  return (
    <form onSubmit={handleSubmit(handleFormSubmit)} className="space-y-4">
      <div>
        <label htmlFor="name" className="block text-sm font-medium mb-1">
          اسم الميزة *
        </label>
        <Input
          id="name"
          {...register('name')}
          placeholder="أدخل اسم الميزة"
          className={errors.name ? 'border-red-500' : ''}
        />
        {errors.name && (
          <p className="text-red-500 text-sm mt-1">{errors.name.message}</p>
        )}
      </div>

      <div>
        <label htmlFor="description" className="block text-sm font-medium mb-1">
          الوصف
        </label>
        <Textarea
          id="description"
          {...register('description')}
          placeholder="أدخل وصف الميزة (اختياري)"
          rows={3}
        />
        {errors.description && (
          <p className="text-red-500 text-sm mt-1">
            {errors.description.message}
          </p>
        )}
      </div>

      <Button type="submit" disabled={isLoading} className="w-full">
        {isLoading ? 'جاري الإنشاء...' : 'إنشاء الميزة'}
      </Button>
    </form>
  );
};
```

#### 4. إنشاء Migration

```bash
# إنشاء migration جديد
cd backend
alembic revision --autogenerate -m "Add new feature table"

# تطبيق Migration
alembic upgrade head
```

#### 5. كتابة الاختبارات

```python
# backend/app/tests/test_new_feature.py

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.services.new_feature_service import NewFeatureService

client = TestClient(app)

class TestNewFeatureService:
    """
    اختبارات خدمة الميزة الجديدة
    """
    
    @pytest.mark.asyncio
    async def test_create_feature(self, db_session: Session):
        """
        اختبار إنشاء ميزة جديدة
        """
        service = NewFeatureService(db_session)
        
        feature = await service.create_feature(
            name="Test Feature",
            description="Test Description"
        )
        
        assert feature.name == "Test Feature"
        assert feature.description == "Test Description"
        assert feature.id is not None
    
    @pytest.mark.asyncio
    async def test_create_feature_without_description(self, db_session: Session):
        """
        اختبار إنشاء ميزة بدون وصف
        """
        service = NewFeatureService(db_session)
        
        feature = await service.create_feature(name="Test Feature")
        
        assert feature.name == "Test Feature"
        assert feature.description is None

class TestNewFeatureAPI:
    """
    اختبارات API الميزة الجديدة
    """
    
    def test_create_feature_endpoint(self, auth_headers):
        """
        اختبار endpoint إنشاء الميزة
        """
        response = client.post(
            "/api/v1/new-feature",
            json={
                "name": "API Test Feature",
                "description": "Created via API"
            },
            headers=auth_headers
        )
        
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "API Test Feature"
        assert data["description"] == "Created via API"
    
    def test_create_feature_invalid_data(self, auth_headers):
        """
        اختبار إنشاء ميزة ببيانات غير صحيحة
        """
        response = client.post(
            "/api/v1/new-feature",
            json={"description": "Missing name"},
            headers=auth_headers
        )
        
        assert response.status_code == 422
```

## 🧪 تشغيل الاختبارات

### إعداد بيئة الاختبار

```bash
# إنشاء قاعدة بيانات اختبار
createdb whatsapp_ai_test

# تعيين متغيرات البيئة للاختبار
export ENVIRONMENT=testing
export DATABASE_URL=postgresql://postgres:password@localhost:5432/whatsapp_ai_test
```

### تشغيل اختبارات Backend

```bash
cd backend

# تشغيل جميع الاختبارات
pytest

# تشغيل اختبارات محددة
pytest app/tests/test_new_feature.py

# تشغيل مع تغطية الكود
pytest --cov=app --cov-report=html

# تشغيل اختبارات الأداء
pytest -m performance

# تشغيل اختبارات التكامل
pytest -m integration
```

### تشغيل اختبارات Frontend

```bash
cd packages/frontend

# تشغيل اختبارات الوحدة
npm test

# تشغيل اختبارات E2E
npm run test:e2e

# تشغيل مع تغطية الكود
npm run test:coverage
```

### اختبارات التكامل

```bash
# تشغيل النظام كاملاً للاختبار
docker-compose -f docker-compose.test.yml up -d

# تشغيل اختبارات التكامل
pytest tests/integration/

# تنظيف بيئة الاختبار
docker-compose -f docker-compose.test.yml down -v
```

## 📏 معايير الكود

### Python Code Standards

```python
# استخدام Type Hints دائماً
def process_message(message: str, user_id: int) -> Dict[str, Any]:
    """معالجة الرسالة وإرجاع النتيجة"""
    pass

# استخدام Docstrings للتوثيق
class MessageProcessor:
    """
    معالج الرسائل - مسؤول عن معالجة رسائل WhatsApp
    
    Attributes:
        config: إعدادات المعالج
        logger: مسجل الأحداث
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        تهيئة معالج الرسائل
        
        Args:
            config: إعدادات المعالج
            
        Raises:
            ConfigurationError: في حالة إعدادات غير صحيحة
        """
        pass

# استخدام Exception Handling المناسب
try:
    result = risky_operation()
except SpecificException as e:
    logger.error(f"Specific error occurred: {str(e)}", exc_info=True)
    raise ProcessingError(f"Failed to process: {str(e)}")
except Exception as e:
    logger.error(f"Unexpected error: {str(e)}", exc_info=True)
    raise
```

### TypeScript Code Standards

```typescript
// استخدام Types و Interfaces
interface User {
  id: number;
  name: string;
  email: string;
  createdAt: Date;
}

// استخدام Generic Types
interface ApiResponse<T> {
  success: boolean;
  data: T;
  message?: string;
}

// استخدام Enums للثوابت
enum MessageStatus {
  PENDING = 'pending',
  SENT = 'sent',
  DELIVERED = 'delivered',
  READ = 'read',
  FAILED = 'failed'
}

// استخدام JSDoc للتوثيق
/**
 * معالجة رسالة WhatsApp
 * @param message - محتوى الرسالة
 * @param userId - معرف المستخدم
 * @returns Promise<ProcessedMessage>
 */
async function processMessage(
  message: string, 
  userId: number
): Promise<ProcessedMessage> {
  // Implementation
}
```

### تنسيق الكود

```bash
# Python formatting
black backend/
isort backend/
flake8 backend/
mypy backend/

# TypeScript formatting
cd packages/frontend
npm run lint
npm run format
npm run type-check
```

## 🚀 CI/CD والنشر

### GitHub Actions Workflow

```yaml
# .github/workflows/ci.yml
name: CI/CD Pipeline

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test-backend:
    runs-on: ubuntu-latest
    
    services:
      postgres:
        image: postgres:15
        env:
          POSTGRES_PASSWORD: postgres
          POSTGRES_DB: test_db
        options: >-
          --health-cmd pg_isready
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
      
      redis:
        image: redis:7
        options: >-
          --health-cmd "redis-cli ping"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 5
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: |
        cd backend
        pip install -r requirements.txt
    
    - name: Run tests
      run: |
        cd backend
        pytest --cov=app --cov-report=xml
      env:
        DATABASE_URL: postgresql://postgres:postgres@localhost:5432/test_db
        REDIS_URL: redis://localhost:6379/0
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./backend/coverage.xml

  test-frontend:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Node.js
      uses: actions/setup-node@v3
      with:
        node-version: '18'
        cache: 'npm'
        cache-dependency-path: packages/frontend/package-lock.json
    
    - name: Install dependencies
      run: |
        cd packages/frontend
        npm ci
    
    - name: Run tests
      run: |
        cd packages/frontend
        npm run test:coverage
    
    - name: Build
      run: |
        cd packages/frontend
        npm run build

  deploy:
    needs: [test-backend, test-frontend]
    runs-on: ubuntu-latest
    if: github.ref == 'refs/heads/main'
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Deploy to production
      run: |
        # نشر إلى الخادم
        echo "Deploying to production..."
```

### سكريبت النشر

```bash
#!/bin/bash
# scripts/deploy.sh

set -e

echo "🚀 Starting deployment..."

# التحقق من البيئة
if [ "$ENVIRONMENT" != "production" ]; then
    echo "❌ This script should only run in production"
    exit 1
fi

# إيقاف الخدمات
echo "⏹️ Stopping services..."
docker-compose down

# سحب آخر التحديثات
echo "📥 Pulling latest changes..."
git pull origin main

# بناء الصور الجديدة
echo "🔨 Building new images..."
docker-compose build --no-cache

# تشغيل مهاجرات قاعدة البيانات
echo "🗄️ Running database migrations..."
docker-compose run --rm backend alembic upgrade head

# تشغيل الخدمات
echo "▶️ Starting services..."
docker-compose up -d

# التحقق من حالة الخدمات
echo "🔍 Checking service health..."
sleep 30
curl -f http://localhost:8000/health || exit 1
curl -f http://localhost:3000 || exit 1

echo "✅ Deployment completed successfully!"
```

## 🔍 استكشاف الأخطاء

### مشاكل شائعة وحلولها

#### 1. مشاكل قاعدة البيانات

```bash
# فحص اتصال قاعدة البيانات
psql $DATABASE_URL -c "SELECT 1;"

# إعادة تشغيل PostgreSQL
sudo systemctl restart postgresql

# فحص logs قاعدة البيانات
sudo tail -f /var/log/postgresql/postgresql-*.log
```

#### 2. مشاكل Redis

```bash
# فحص حالة Redis
redis-cli ping

# فحص استخدام الذاكرة
redis-cli info memory

# مسح cache إذا لزم الأمر
redis-cli flushall
```

#### 3. مشاكل API الخارجية

```python
# فحص اتصال OpenAI API
import openai
try:
    response = openai.ChatCompletion.create(
        model="gpt-3.5-turbo",
        messages=[{"role": "user", "content": "test"}],
        max_tokens=5
    )
    print("OpenAI API: ✅ Working")
except Exception as e:
    print(f"OpenAI API: ❌ Error - {e}")

# فحص WhatsApp Business API
import requests
headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}"}
response = requests.get(
    f"https://graph.facebook.com/v18.0/{WHATSAPP_PHONE_ID}",
    headers=headers
)
if response.status_code == 200:
    print("WhatsApp API: ✅ Working")
else:
    print(f"WhatsApp API: ❌ Error - {response.status_code}")
```

#### 4. مشاكل الأداء

```python
# مراقبة استخدام الذاكرة
import psutil

def check_system_resources():
    cpu_percent = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    disk = psutil.disk_usage('/')
    
    print(f"CPU: {cpu_percent}%")
    print(f"Memory: {memory.percent}% ({memory.used // 1024**3}GB/{memory.total // 1024**3}GB)")
    print(f"Disk: {disk.percent}% ({disk.used // 1024**3}GB/{disk.total // 1024**3}GB)")

# فحص أداء قاعدة البيانات
SELECT 
    query,
    calls,
    total_time,
    mean_time,
    rows
FROM pg_stat_statements 
ORDER BY total_time DESC 
LIMIT 10;
```

### أدوات التشخيص

```bash
# فحص logs النظام
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f postgres
docker-compose logs -f redis

# فحص استخدام الموارد
docker stats

# فحص الشبكة
netstat -tulpn | grep :8000
netstat -tulpn | grep :3000
```

## 🤝 المساهمة

### خطوات المساهمة

1. **Fork المشروع**
   ```bash
   # استنساخ fork الخاص بك
   git clone https://github.com/yourusername/saas-whatsapp-ai.git
   cd saas-whatsapp-ai
   ```

2. **إنشاء فرع جديد**
   ```bash
   git checkout -b feature/amazing-feature
   ```

3. **تطوير الميزة**
   - اتبع معايير الكود
   - أضف اختبارات شاملة
   - حدث التوثيق

4. **اختبار التغييرات**
   ```bash
   # تشغيل جميع الاختبارات
   ./scripts/run_tests.sh
   ```

5. **Commit التغييرات**
   ```bash
   git add .
   git commit -m "feat: add amazing feature
   
   - Add new functionality X
   - Improve performance of Y
   - Fix bug in Z
   
   Closes #123"
   ```

6. **Push ورفع Pull Request**
   ```bash
   git push origin feature/amazing-feature
   ```

### معايير Commit Messages

```
type(scope): short description

[optional body]

[optional footer]
```

**Types:**
- `feat`: ميزة جديدة
- `fix`: إصلاح خطأ
- `docs`: تحديث توثيق
- `style`: تنسيق كود
- `refactor`: إعادة هيكلة
- `test`: إضافة اختبارات
- `chore`: مهام صيانة

**Examples:**
```bash
feat(api): add user authentication endpoint
fix(whatsapp): resolve message delivery issue
docs(readme): update installation instructions
test(ai): add unit tests for LLM service
```

### Code Review Guidelines

#### للمراجع (Reviewer)
- تحقق من جودة الكود ووضوحه
- تأكد من وجود اختبارات كافية
- راجع الأداء والأمان
- تحقق من التوثيق

#### للمطور (Developer)
- اشرح التغييرات بوضوح
- أضف screenshots للتغييرات المرئية
- رد على التعليقات بسرعة
- اختبر التغييرات محلياً

## 📚 موارد إضافية

### التوثيق التقني
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Next.js Documentation](https://nextjs.org/docs)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Redis Documentation](https://redis.io/documentation)
- [OpenAI API Documentation](https://platform.openai.com/docs)

### أدوات التطوير
- [Postman Collection](./postman/WhatsApp-AI-API.json)
- [VS Code Extensions](./.vscode/extensions.json)
- [Docker Compose Files](../docker/)

### مجتمع المطورين
- [GitHub Discussions](https://github.com/yourorg/saas-whatsapp-ai/discussions)
- [Discord Server](https://discord.gg/your-server)
- [Slack Workspace](https://your-workspace.slack.com)

---

**آخر تحديث:** ديسمبر 2024  
**الإصدار:** 1.0.0  
**المطورون:** فريق SaaS WhatsApp AI
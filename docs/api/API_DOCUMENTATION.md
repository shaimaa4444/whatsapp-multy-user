# 📡 توثيق API - SaaS WhatsApp AI

> دليل شامل لجميع نقاط النهاية (Endpoints) والتكامل مع منصة WhatsApp AI

## 📋 جدول المحتويات

- [نظرة عامة](#نظرة-عامة)
- [المصادقة والأمان](#المصادقة-والأمان)
- [هيكل الاستجابة](#هيكل-الاستجابة)
- [إدارة المستخدمين](#إدارة-المستخدمين)
- [إدارة WhatsApp](#إدارة-whatsapp)
- [معالجة الرسائل](#معالجة-الرسائل)
- [قاعدة المعرفة](#قاعدة-المعرفة)
- [الذكاء الاصطناعي](#الذكاء-الاصطناعي)
- [التحليلات والإحصائيات](#التحليلات-والإحصائيات)
- [إدارة الملفات](#إدارة-الملفات)
- [أمثلة التكامل](#أمثلة-التكامل)
- [رموز الأخطاء](#رموز-الأخطاء)

## 🌍 نظرة عامة

### معلومات أساسية
- **Base URL**: `https://api.yourplatform.com/v1`
- **Protocol**: HTTPS only
- **Format**: JSON
- **Encoding**: UTF-8
- **Rate Limiting**: 1000 requests/hour per user

### إصدارات API
- **Current Version**: v1
- **Supported Versions**: v1
- **Deprecation Policy**: 6 months notice

## 🔐 المصادقة والأمان

### JWT Authentication

جميع الطلبات تتطلب رمز JWT في الـ header:

```http
Authorization: Bearer <jwt_token>
Content-Type: application/json
```

### الحصول على JWT Token

#### `POST /auth/login`

**الطلب:**
```json
{
  "email": "user@example.com",
  "password": "secure_password"
}
```

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expires_in": 3600,
    "token_type": "Bearer",
    "user": {
      "id": "user_123",
      "email": "user@example.com",
      "name": "John Doe",
      "role": "user",
      "created_at": "2024-01-15T10:30:00Z"
    }
  }
}
```

**مثال cURL:**
```bash
curl -X POST https://api.yourplatform.com/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "secure_password"
  }'
```

### تجديد الرمز المميز

#### `POST /auth/refresh`

**الطلب:**
```json
{
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
}
```

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expires_in": 3600
  }
}
```

## 📊 هيكل الاستجابة

### استجابة ناجحة
```json
{
  "success": true,
  "data": {
    // البيانات المطلوبة
  },
  "meta": {
    "timestamp": "2024-01-15T10:30:00Z",
    "request_id": "req_123456789",
    "version": "v1"
  }
}
```

### استجابة خطأ
```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "البيانات المدخلة غير صحيحة",
    "details": {
      "field": "email",
      "issue": "البريد الإلكتروني مطلوب"
    }
  },
  "meta": {
    "timestamp": "2024-01-15T10:30:00Z",
    "request_id": "req_123456789"
  }
}
```

### استجابة مع ترقيم الصفحات
```json
{
  "success": true,
  "data": {
    "items": [...],
    "pagination": {
      "current_page": 1,
      "per_page": 20,
      "total_pages": 5,
      "total_items": 100,
      "has_next": true,
      "has_prev": false
    }
  }
}
```

## 👥 إدارة المستخدمين

### إنشاء حساب جديد

#### `POST /auth/register`

**الطلب:**
```json
{
  "name": "أحمد محمد",
  "email": "ahmed@example.com",
  "password": "SecurePass123!",
  "phone": "+966501234567",
  "company": "شركة التقنية المتقدمة",
  "plan": "starter"
}
```

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "user": {
      "id": "user_456",
      "name": "أحمد محمد",
      "email": "ahmed@example.com",
      "phone": "+966501234567",
      "company": "شركة التقنية المتقدمة",
      "plan": "starter",
      "status": "pending_verification",
      "created_at": "2024-01-15T10:30:00Z"
    },
    "verification_required": true
  }
}
```

### الحصول على معلومات المستخدم

#### `GET /users/me`

**Headers:**
```http
Authorization: Bearer <jwt_token>
```

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "id": "user_123",
    "name": "أحمد محمد",
    "email": "ahmed@example.com",
    "phone": "+966501234567",
    "company": "شركة التقنية المتقدمة",
    "plan": {
      "name": "starter",
      "features": [
        "whatsapp_integration",
        "basic_ai",
        "1000_messages_per_month"
      ],
      "limits": {
        "messages_per_month": 1000,
        "knowledge_base_size_mb": 100,
        "whatsapp_numbers": 1
      }
    },
    "usage": {
      "messages_this_month": 245,
      "knowledge_base_size_mb": 45,
      "whatsapp_numbers_connected": 1
    },
    "created_at": "2024-01-01T00:00:00Z",
    "last_login": "2024-01-15T10:30:00Z"
  }
}
```

### تحديث معلومات المستخدم

#### `PUT /users/me`

**الطلب:**
```json
{
  "name": "أحمد محمد السعيد",
  "phone": "+966501234568",
  "company": "شركة التقنية المتقدمة المحدودة"
}
```

## 📱 إدارة WhatsApp

### ربط رقم WhatsApp

#### `POST /whatsapp/connect`

**الطلب:**
```json
{
  "phone_number": "+966501234567",
  "display_name": "خدمة العملاء - شركة التقنية",
  "webhook_url": "https://yourplatform.com/webhook/whatsapp",
  "access_token": "your_whatsapp_access_token",
  "phone_number_id": "123456789012345"
}
```

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "whatsapp_account": {
      "id": "wa_789",
      "phone_number": "+966501234567",
      "display_name": "خدمة العملاء - شركة التقنية",
      "status": "connected",
      "verified": true,
      "webhook_configured": true,
      "connected_at": "2024-01-15T10:30:00Z"
    }
  }
}
```

### الحصول على حالة WhatsApp

#### `GET /whatsapp/status`

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "accounts": [
      {
        "id": "wa_789",
        "phone_number": "+966501234567",
        "display_name": "خدمة العملاء",
        "status": "connected",
        "health": {
          "webhook_status": "active",
          "last_webhook_received": "2024-01-15T10:25:00Z",
          "message_delivery_rate": 98.5,
          "api_rate_limit_remaining": 950
        },
        "statistics": {
          "messages_sent_today": 45,
          "messages_received_today": 67,
          "active_conversations": 12
        }
      }
    ]
  }
}
```

### إرسال رسالة WhatsApp

#### `POST /whatsapp/send`

**رسالة نصية:**
```json
{
  "to": "+966501234567",
  "type": "text",
  "content": {
    "text": "مرحباً! كيف يمكنني مساعدتك اليوم؟"
  }
}
```

**رسالة مع صورة:**
```json
{
  "to": "+966501234567",
  "type": "image",
  "content": {
    "image_url": "https://yourplatform.com/media/image.jpg",
    "caption": "هذه صورة توضيحية لمنتجنا الجديد"
  }
}
```

**رسالة مع أزرار:**
```json
{
  "to": "+966501234567",
  "type": "interactive",
  "content": {
    "text": "اختر الخدمة المطلوبة:",
    "buttons": [
      {
        "id": "support",
        "title": "الدعم الفني"
      },
      {
        "id": "sales",
        "title": "المبيعات"
      },
      {
        "id": "billing",
        "title": "الفواتير"
      }
    ]
  }
}
```

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "message_id": "msg_123456",
    "status": "sent",
    "sent_at": "2024-01-15T10:30:00Z",
    "estimated_delivery": "2024-01-15T10:30:05Z"
  }
}
```

## 💬 معالجة الرسائل

### استقبال رسائل WhatsApp (Webhook)

#### `POST /webhook/whatsapp`

**البيانات الواردة:**
```json
{
  "object": "whatsapp_business_account",
  "entry": [
    {
      "id": "123456789",
      "changes": [
        {
          "value": {
            "messaging_product": "whatsapp",
            "metadata": {
              "display_phone_number": "+966501234567",
              "phone_number_id": "123456789012345"
            },
            "messages": [
              {
                "from": "+966509876543",
                "id": "wamid.123456",
                "timestamp": "1705312200",
                "type": "text",
                "text": {
                  "body": "مرحباً، أريد معلومات عن منتجاتكم"
                }
              }
            ]
          },
          "field": "messages"
        }
      ]
    }
  ]
}
```

### الحصول على تاريخ المحادثات

#### `GET /messages/conversations`

**Parameters:**
- `phone_number` (optional): رقم هاتف محدد
- `limit` (default: 20): عدد المحادثات
- `offset` (default: 0): نقطة البداية
- `status` (optional): حالة المحادثة (active, closed, pending)

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "conversations": [
      {
        "id": "conv_123",
        "phone_number": "+966509876543",
        "contact_name": "عميل محتمل",
        "status": "active",
        "last_message": {
          "id": "msg_456",
          "content": "شكراً لك على المعلومات",
          "type": "text",
          "direction": "inbound",
          "timestamp": "2024-01-15T10:25:00Z"
        },
        "message_count": 15,
        "created_at": "2024-01-15T09:00:00Z",
        "updated_at": "2024-01-15T10:25:00Z"
      }
    ],
    "pagination": {
      "current_page": 1,
      "per_page": 20,
      "total_pages": 3,
      "total_items": 45
    }
  }
}
```

### الحصول على رسائل محادثة محددة

#### `GET /messages/conversations/{conversation_id}`

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "conversation": {
      "id": "conv_123",
      "phone_number": "+966509876543",
      "contact_name": "عميل محتمل",
      "status": "active"
    },
    "messages": [
      {
        "id": "msg_001",
        "content": "مرحباً، أريد معلومات عن منتجاتكم",
        "type": "text",
        "direction": "inbound",
        "timestamp": "2024-01-15T09:00:00Z",
        "status": "delivered"
      },
      {
        "id": "msg_002",
        "content": "مرحباً بك! يسعدنا مساعدتك. ما نوع المنتجات التي تهتم بها؟",
        "type": "text",
        "direction": "outbound",
        "timestamp": "2024-01-15T09:01:00Z",
        "status": "read",
        "ai_generated": true,
        "confidence_score": 0.95
      }
    ]
  }
}
```

## 📚 قاعدة المعرفة

### رفع ملف إلى قاعدة المعرفة

#### `POST /knowledge-base/upload`

**الطلب (multipart/form-data):**
```http
POST /knowledge-base/upload
Content-Type: multipart/form-data
Authorization: Bearer <jwt_token>

--boundary
Content-Disposition: form-data; name="file"; filename="product_catalog.pdf"
Content-Type: application/pdf

[binary file data]
--boundary
Content-Disposition: form-data; name="category"

products
--boundary
Content-Disposition: form-data; name="tags"

catalog,products,2024
--boundary--
```

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "document": {
      "id": "doc_789",
      "filename": "product_catalog.pdf",
      "original_name": "كتالوج المنتجات 2024.pdf",
      "size_bytes": 2048576,
      "type": "pdf",
      "category": "products",
      "tags": ["catalog", "products", "2024"],
      "status": "processing",
      "uploaded_at": "2024-01-15T10:30:00Z",
      "processing_progress": 0
    }
  }
}
```

### البحث في قاعدة المعرفة

#### `POST /knowledge-base/search`

**الطلب:**
```json
{
  "query": "ما هي أسعار المنتجات الجديدة؟",
  "limit": 5,
  "category": "products",
  "similarity_threshold": 0.7
}
```

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "results": [
      {
        "id": "chunk_123",
        "content": "أسعار المنتجات الجديدة لعام 2024: المنتج A: 500 ريال، المنتج B: 750 ريال، المنتج C: 1200 ريال",
        "similarity_score": 0.92,
        "source": {
          "document_id": "doc_789",
          "filename": "product_catalog.pdf",
          "page": 15
        },
        "metadata": {
          "category": "products",
          "tags": ["prices", "2024"],
          "last_updated": "2024-01-10T00:00:00Z"
        }
      }
    ],
    "total_results": 1,
    "search_time_ms": 45
  }
}
```

### إدارة المستندات

#### `GET /knowledge-base/documents`

**Parameters:**
- `category` (optional): فئة المستندات
- `status` (optional): حالة المعالجة
- `limit` (default: 20)
- `offset` (default: 0)

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "documents": [
      {
        "id": "doc_789",
        "filename": "product_catalog.pdf",
        "original_name": "كتالوج المنتجات 2024.pdf",
        "size_bytes": 2048576,
        "type": "pdf",
        "category": "products",
        "status": "processed",
        "chunks_count": 45,
        "uploaded_at": "2024-01-15T10:30:00Z",
        "processed_at": "2024-01-15T10:35:00Z"
      }
    ],
    "pagination": {
      "current_page": 1,
      "per_page": 20,
      "total_pages": 2,
      "total_items": 25
    }
  }
}
```

#### `DELETE /knowledge-base/documents/{document_id}`

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "message": "تم حذف المستند بنجاح",
    "deleted_document_id": "doc_789",
    "deleted_chunks_count": 45
  }
}
```

## 🤖 الذكاء الاصطناعي

### توليد رد ذكي

#### `POST /ai/generate-response`

**الطلب:**
```json
{
  "message": "أريد معلومات عن أسعار المنتجات الجديدة",
  "context": {
    "conversation_id": "conv_123",
    "customer_phone": "+966509876543",
    "previous_messages": [
      {
        "content": "مرحباً",
        "direction": "inbound",
        "timestamp": "2024-01-15T09:00:00Z"
      }
    ]
  },
  "settings": {
    "use_knowledge_base": true,
    "max_tokens": 500,
    "temperature": 0.7,
    "include_sources": true
  }
}
```

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "response": {
      "content": "بناءً على كتالوج منتجاتنا الجديد لعام 2024، إليك أسعار المنتجات:\n\n• المنتج A: 500 ريال\n• المنتج B: 750 ريال\n• المنتج C: 1200 ريال\n\nجميع الأسعار تشمل ضريبة القيمة المضافة. هل تريد معلومات إضافية عن أي منتج محدد؟",
      "confidence_score": 0.95,
      "sources_used": [
        {
          "document_id": "doc_789",
          "filename": "product_catalog.pdf",
          "relevance_score": 0.92
        }
      ],
      "tokens_used": 156,
      "generation_time_ms": 1200
    },
    "suggested_actions": [
      {
        "type": "quick_reply",
        "text": "معلومات عن المنتج A"
      },
      {
        "type": "quick_reply",
        "text": "معلومات عن المنتج B"
      }
    ]
  }
}
```

### تحليل المشاعر

#### `POST /ai/analyze-sentiment`

**الطلب:**
```json
{
  "text": "أنا غير راضي عن الخدمة، الرد بطيء جداً",
  "language": "ar"
}
```

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "sentiment": {
      "label": "negative",
      "confidence": 0.89,
      "scores": {
        "positive": 0.05,
        "neutral": 0.06,
        "negative": 0.89
      }
    },
    "emotions": [
      {
        "emotion": "frustration",
        "confidence": 0.82
      },
      {
        "emotion": "disappointment",
        "confidence": 0.67
      }
    ],
    "keywords": ["غير راضي", "بطيء", "الخدمة"],
    "urgency_level": "high",
    "suggested_response_tone": "empathetic_professional"
  }
}
```

## 📊 التحليلات والإحصائيات

### إحصائيات عامة

#### `GET /analytics/dashboard`

**Parameters:**
- `period` (default: 30d): فترة التحليل (1d, 7d, 30d, 90d)
- `timezone` (default: Asia/Riyadh): المنطقة الزمنية

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "period": {
      "start_date": "2024-01-01T00:00:00Z",
      "end_date": "2024-01-30T23:59:59Z",
      "days": 30
    },
    "messages": {
      "total_sent": 1250,
      "total_received": 1890,
      "ai_generated": 1100,
      "human_handled": 150,
      "average_response_time_seconds": 12.5,
      "delivery_rate": 98.2
    },
    "conversations": {
      "total_conversations": 245,
      "active_conversations": 23,
      "resolved_conversations": 198,
      "average_conversation_length": 8.5,
      "customer_satisfaction_score": 4.2
    },
    "knowledge_base": {
      "total_documents": 15,
      "total_chunks": 450,
      "search_queries": 890,
      "successful_matches": 825,
      "match_rate": 92.7
    },
    "ai_performance": {
      "average_confidence_score": 0.87,
      "successful_responses": 1045,
      "escalated_to_human": 55,
      "automation_rate": 95.0
    }
  }
}
```

### تحليل الأداء اليومي

#### `GET /analytics/daily-performance`

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "daily_stats": [
      {
        "date": "2024-01-15",
        "messages_sent": 45,
        "messages_received": 67,
        "conversations_started": 12,
        "conversations_resolved": 8,
        "average_response_time": 8.2,
        "customer_satisfaction": 4.5
      }
    ]
  }
}
```

## 📁 إدارة الملفات

### رفع ملف وسائط

#### `POST /media/upload`

**الطلب (multipart/form-data):**
```http
POST /media/upload
Content-Type: multipart/form-data

--boundary
Content-Disposition: form-data; name="file"; filename="product_image.jpg"
Content-Type: image/jpeg

[binary file data]
--boundary
Content-Disposition: form-data; name="type"

image
--boundary--
```

**الاستجابة:**
```json
{
  "success": true,
  "data": {
    "file": {
      "id": "media_456",
      "filename": "product_image.jpg",
      "original_name": "صورة المنتج.jpg",
      "type": "image",
      "mime_type": "image/jpeg",
      "size_bytes": 524288,
      "url": "https://cdn.yourplatform.com/media/product_image.jpg",
      "thumbnail_url": "https://cdn.yourplatform.com/media/thumbs/product_image.jpg",
      "uploaded_at": "2024-01-15T10:30:00Z",
      "expires_at": "2024-02-15T10:30:00Z"
    }
  }
}
```

## 🔧 أمثلة التكامل

### Python Example

```python
import requests
import json

class WhatsAppAIClient:
    def __init__(self, base_url, api_key):
        self.base_url = base_url
        self.headers = {
            'Authorization': f'Bearer {api_key}',
            'Content-Type': 'application/json'
        }
    
    def send_message(self, to, message):
        """إرسال رسالة WhatsApp"""
        url = f"{self.base_url}/whatsapp/send"
        data = {
            "to": to,
            "type": "text",
            "content": {
                "text": message
            }
        }
        
        response = requests.post(url, headers=self.headers, json=data)
        return response.json()
    
    def generate_ai_response(self, message, conversation_id=None):
        """توليد رد ذكي"""
        url = f"{self.base_url}/ai/generate-response"
        data = {
            "message": message,
            "context": {
                "conversation_id": conversation_id
            },
            "settings": {
                "use_knowledge_base": True,
                "max_tokens": 500
            }
        }
        
        response = requests.post(url, headers=self.headers, json=data)
        return response.json()

# الاستخدام
client = WhatsAppAIClient(
    base_url="https://api.yourplatform.com/v1",
    api_key="your_jwt_token"
)

# إرسال رسالة
result = client.send_message("+966501234567", "مرحباً من API!")
print(result)

# توليد رد ذكي
ai_response = client.generate_ai_response(
    "ما هي أسعار منتجاتكم؟",
    conversation_id="conv_123"
)
print(ai_response['data']['response']['content'])
```

### JavaScript/Node.js Example

```javascript
const axios = require('axios');

class WhatsAppAIClient {
    constructor(baseUrl, apiKey) {
        this.baseUrl = baseUrl;
        this.headers = {
            'Authorization': `Bearer ${apiKey}`,
            'Content-Type': 'application/json'
        };
    }

    async sendMessage(to, message) {
        try {
            const response = await axios.post(
                `${this.baseUrl}/whatsapp/send`,
                {
                    to: to,
                    type: 'text',
                    content: {
                        text: message
                    }
                },
                { headers: this.headers }
            );
            return response.data;
        } catch (error) {
            console.error('Error sending message:', error.response?.data);
            throw error;
        }
    }

    async generateAIResponse(message, conversationId = null) {
        try {
            const response = await axios.post(
                `${this.baseUrl}/ai/generate-response`,
                {
                    message: message,
                    context: {
                        conversation_id: conversationId
                    },
                    settings: {
                        use_knowledge_base: true,
                        max_tokens: 500
                    }
                },
                { headers: this.headers }
            );
            return response.data;
        } catch (error) {
            console.error('Error generating AI response:', error.response?.data);
            throw error;
        }
    }
}

// الاستخدام
const client = new WhatsAppAIClient(
    'https://api.yourplatform.com/v1',
    'your_jwt_token'
);

// إرسال رسالة
client.sendMessage('+966501234567', 'مرحباً من API!')
    .then(result => console.log(result))
    .catch(error => console.error(error));

// توليد رد ذكي
client.generateAIResponse('ما هي أسعار منتجاتكم؟', 'conv_123')
    .then(response => {
        console.log(response.data.response.content);
    })
    .catch(error => console.error(error));
```

### cURL Examples

```bash
# تسجيل الدخول
curl -X POST https://api.yourplatform.com/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "password123"
  }'

# إرسال رسالة WhatsApp
curl -X POST https://api.yourplatform.com/v1/whatsapp/send \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "to": "+966501234567",
    "type": "text",
    "content": {
      "text": "مرحباً من API!"
    }
  }'

# البحث في قاعدة المعرفة
curl -X POST https://api.yourplatform.com/v1/knowledge-base/search \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "أسعار المنتجات",
    "limit": 5
  }'

# رفع ملف
curl -X POST https://api.yourplatform.com/v1/knowledge-base/upload \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -F "file=@document.pdf" \
  -F "category=products"
```

## ❌ رموز الأخطاء

### أخطاء HTTP العامة

| الكود | الاسم | الوصف |
|-------|-------|-------|
| 200 | OK | نجح الطلب |
| 201 | Created | تم إنشاء المورد بنجاح |
| 400 | Bad Request | طلب غير صحيح |
| 401 | Unauthorized | غير مصرح |
| 403 | Forbidden | ممنوع |
| 404 | Not Found | غير موجود |
| 422 | Unprocessable Entity | بيانات غير صحيحة |
| 429 | Too Many Requests | تجاوز الحد المسموح |
| 500 | Internal Server Error | خطأ في الخادم |

### أخطاء التطبيق المخصصة

| الكود | الرسالة | الوصف |
|-------|---------|-------|
| `AUTH_INVALID_CREDENTIALS` | بيانات الدخول غير صحيحة | البريد الإلكتروني أو كلمة المرور خاطئة |
| `AUTH_TOKEN_EXPIRED` | انتهت صلاحية الرمز المميز | يجب تجديد الرمز |
| `AUTH_TOKEN_INVALID` | رمز مميز غير صحيح | الرمز المميز غير صالح |
| `WHATSAPP_NOT_CONNECTED` | WhatsApp غير متصل | يجب ربط رقم WhatsApp أولاً |
| `WHATSAPP_RATE_LIMIT` | تجاوز حد الإرسال | تم تجاوز حد إرسال الرسائل |
| `KNOWLEDGE_BASE_FULL` | قاعدة المعرفة ممتلئة | تجاوز الحد المسموح لحجم الملفات |
| `FILE_TOO_LARGE` | الملف كبير جداً | حجم الملف يتجاوز الحد المسموح |
| `FILE_TYPE_NOT_SUPPORTED` | نوع الملف غير مدعوم | نوع الملف غير مسموح |
| `AI_SERVICE_UNAVAILABLE` | خدمة الذكاء الاصطناعي غير متاحة | خطأ مؤقت في خدمة AI |
| `PLAN_LIMIT_EXCEEDED` | تجاوز حدود الخطة | تم تجاوز حدود الخطة المشترك بها |

### مثال على استجابة خطأ مفصلة

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "البيانات المدخلة غير صحيحة",
    "details": {
      "field": "phone_number",
      "issue": "رقم الهاتف يجب أن يبدأ بـ +",
      "provided_value": "966501234567",
      "expected_format": "+966501234567"
    },
    "suggestions": [
      "تأكد من إضافة رمز الدولة مع علامة +",
      "تحقق من صحة رقم الهاتف"
    ]
  },
  "meta": {
    "timestamp": "2024-01-15T10:30:00Z",
    "request_id": "req_123456789",
    "documentation_url": "https://docs.yourplatform.com/api/errors#validation-error"
  }
}
```

---

## 📞 الدعم والمساعدة

- **التوثيق التفاعلي**: [Swagger UI](https://api.yourplatform.com/docs)
- **البريد الإلكتروني**: api-support@yourplatform.com
- **Discord**: [رابط الخادم](https://discord.gg/yourplatform)
- **GitHub**: [مستودع المشروع](https://github.com/yourorg/whatsapp-ai)

---

**التالي**: [دليل المطور](../developer/DEVELOPER_GUIDE.md)
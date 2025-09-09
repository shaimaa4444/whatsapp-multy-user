# SaaS AI WhatsApp Backend - API Documentation

## 🚀 Overview

SaaS AI WhatsApp Backend is a comprehensive RESTful API for WhatsApp Business automation powered by artificial intelligence. This API provides complete functionality for user management, WhatsApp integration, AI services, subscription management, and analytics.

## 📋 Table of Contents

- [Getting Started](#getting-started)
- [Authentication](#authentication)
- [API Endpoints](#api-endpoints)
- [Error Handling](#error-handling)
- [Rate Limiting](#rate-limiting)
- [Webhooks](#webhooks)
- [Examples](#examples)
- [SDKs](#sdks)

## 🏁 Getting Started

### Base URL

- **Development**: `http://localhost:8000`
- **Production**: `https://api.saasaiwhatsapp.com`

### API Version

All API endpoints are versioned and prefixed with `/api/v1`.

### Interactive Documentation

- **Swagger UI**: `/docs`
- **ReDoc**: `/redoc`
- **OpenAPI Schema**: `/api/v1/openapi.json`

## 🔐 Authentication

### Bearer Token Authentication (Recommended)

```http
Authorization: Bearer <your-jwt-token>
```

**How to get a token:**

1. Register a new user: `POST /api/v1/auth/register`
2. Login: `POST /api/v1/auth/login`
3. Use the returned `access_token` in the Authorization header

### API Key Authentication

```http
X-API-Key: <your-api-key>
```

**Use cases:**
- Service-to-service communication
- Webhook endpoints
- Automated scripts

## 📚 API Endpoints

### 🔑 Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register new user |
| POST | `/api/v1/auth/login` | User login |
| POST | `/api/v1/auth/logout` | User logout |
| POST | `/api/v1/auth/refresh` | Refresh access token |
| POST | `/api/v1/auth/forgot-password` | Request password reset |
| POST | `/api/v1/auth/reset-password` | Reset password |
| GET | `/api/v1/auth/verify-email/{token}` | Verify email address |

### 👥 Users

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/users/me` | Get current user profile |
| PUT | `/api/v1/users/me` | Update current user profile |
| DELETE | `/api/v1/users/me` | Delete current user account |
| POST | `/api/v1/users/change-password` | Change user password |
| GET | `/api/v1/users/stats` | Get user statistics |

### 💬 Messages

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/messages/` | List user messages |
| POST | `/api/v1/messages/` | Send new message |
| GET | `/api/v1/messages/{message_id}` | Get specific message |
| PUT | `/api/v1/messages/{message_id}` | Update message |
| DELETE | `/api/v1/messages/{message_id}` | Delete message |
| GET | `/api/v1/messages/conversations` | List conversations |
| GET | `/api/v1/messages/conversations/{conversation_id}` | Get conversation messages |
| GET | `/api/v1/messages/stats` | Get message statistics |

### 💳 Subscriptions

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/subscriptions/plans` | List available plans |
| GET | `/api/v1/subscriptions/current` | Get current subscription |
| POST | `/api/v1/subscriptions/subscribe` | Subscribe to plan |
| POST | `/api/v1/subscriptions/cancel` | Cancel subscription |
| POST | `/api/v1/subscriptions/upgrade` | Upgrade subscription |
| GET | `/api/v1/subscriptions/usage` | Get usage statistics |
| GET | `/api/v1/subscriptions/invoices` | List invoices |

### 📱 WhatsApp

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/whatsapp/sessions` | List WhatsApp sessions |
| POST | `/api/v1/whatsapp/sessions` | Create new session |
| GET | `/api/v1/whatsapp/sessions/{session_id}` | Get session details |
| PUT | `/api/v1/whatsapp/sessions/{session_id}` | Update session |
| DELETE | `/api/v1/whatsapp/sessions/{session_id}` | Delete session |
| POST | `/api/v1/whatsapp/sessions/{session_id}/connect` | Connect session |
| POST | `/api/v1/whatsapp/sessions/{session_id}/disconnect` | Disconnect session |
| GET | `/api/v1/whatsapp/sessions/{session_id}/qr` | Get QR code |
| GET | `/api/v1/whatsapp/sessions/{session_id}/stats` | Get session statistics |

### 🤖 AI Services

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/ai/process-message` | Process message with AI |
| POST | `/api/v1/ai/generate-response` | Generate AI response |
| GET | `/api/v1/ai/models` | List available AI models |
| GET | `/api/v1/ai/usage` | Get AI usage statistics |
| POST | `/api/v1/ai/train` | Train custom AI model |
| GET | `/api/v1/ai/analytics` | Get AI analytics |

### 📊 Analytics & Reports

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/analytics/dashboard` | Get dashboard analytics |
| GET | `/api/v1/analytics/users` | Get user analytics |
| GET | `/api/v1/analytics/conversations` | Get conversation analytics |
| GET | `/api/v1/analytics/messages` | Get message analytics |
| GET | `/api/v1/analytics/ai` | Get AI analytics |
| GET | `/api/v1/analytics/whatsapp` | Get WhatsApp analytics |
| GET | `/api/v1/analytics/subscriptions` | Get subscription analytics |
| GET | `/api/v1/analytics/revenue` | Get revenue analytics |
| GET | `/api/v1/analytics/usage` | Get usage analytics |
| GET | `/api/v1/analytics/performance` | Get performance analytics |
| GET | `/api/v1/analytics/real-time` | Get real-time statistics |
| POST | `/api/v1/analytics/export` | Export analytics report |

### 🔧 Admin

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/admin/dashboard` | Get admin dashboard |
| GET | `/api/v1/admin/users` | List all users |
| GET | `/api/v1/admin/analytics` | Get admin analytics |
| GET | `/api/v1/admin/revenue` | Get revenue statistics |
| GET | `/api/v1/admin/usage` | Get usage statistics |
| GET | `/api/v1/admin/audit-logs` | Get audit logs |

### 📁 Files

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/files/upload` | Upload file |
| GET | `/api/v1/files/{file_id}` | Download file |
| DELETE | `/api/v1/files/{file_id}` | Delete file |
| GET | `/api/v1/files/` | List user files |
| GET | `/api/v1/files/stats` | Get file statistics |

## ⚠️ Error Handling

### Error Response Format

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human readable error message",
    "details": "Additional error details",
    "timestamp": "2024-01-15T10:00:00Z"
  }
}
```

### Common Error Codes

| Code | Status | Description |
|------|--------|-------------|
| `UNAUTHORIZED` | 401 | Invalid or missing authentication |
| `FORBIDDEN` | 403 | Insufficient permissions |
| `NOT_FOUND` | 404 | Resource not found |
| `VALIDATION_ERROR` | 422 | Invalid request data |
| `RATE_LIMIT_EXCEEDED` | 429 | Too many requests |
| `INTERNAL_SERVER_ERROR` | 500 | Server error |
| `SERVICE_UNAVAILABLE` | 503 | Service temporarily unavailable |

## 🚦 Rate Limiting

- **Default**: 100 requests per minute per user
- **Premium**: 1000 requests per minute per user
- **Enterprise**: Custom limits

### Rate Limit Headers

```http
X-RateLimit-Limit: 100
X-RateLimit-Remaining: 95
X-RateLimit-Reset: 1642248000
```

## 🔗 Webhooks

### Available Webhooks

- **Message Received**: `/webhooks/whatsapp/message`
- **Session Status**: `/webhooks/whatsapp/status`
- **Subscription Updated**: `/webhooks/subscription/updated`
- **Payment Processed**: `/webhooks/payment/processed`

### Webhook Security

All webhooks are signed with HMAC-SHA256:

```http
X-Webhook-Signature: sha256=<signature>
```

## 💡 Examples

### Register and Login

```bash
# Register
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "securepassword",
    "full_name": "John Doe"
  }'

# Login
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "securepassword"
  }'
```

### Send WhatsApp Message

```bash
curl -X POST "http://localhost:8000/api/v1/messages/" \
  -H "Authorization: Bearer <your-token>" \
  -H "Content-Type: application/json" \
  -d '{
    "to": "+1234567890",
    "message": "Hello from SaaS AI WhatsApp!",
    "type": "text"
  }'
```

### Get Analytics

```bash
curl -X GET "http://localhost:8000/api/v1/analytics/dashboard?start_date=2024-01-01&end_date=2024-01-31" \
  -H "Authorization: Bearer <your-token>"
```

## 🛠️ SDKs

### Official SDKs

- **Python**: `pip install saas-ai-whatsapp-sdk`
- **JavaScript/Node.js**: `npm install saas-ai-whatsapp-sdk`
- **PHP**: `composer require saas-ai-whatsapp/sdk`

### Python SDK Example

```python
from saas_ai_whatsapp import SaaSAIWhatsAppClient

client = SaaSAIWhatsAppClient(
    base_url="http://localhost:8000",
    api_key="your-api-key"
)

# Send message
response = client.messages.send(
    to="+1234567890",
    message="Hello from Python SDK!"
)

print(response)
```

## 📞 Support

- **Documentation**: https://docs.saasaiwhatsapp.com
- **Support Email**: support@saasaiwhatsapp.com
- **GitHub Issues**: https://github.com/saasaiwhatsapp/backend/issues
- **Discord Community**: https://discord.gg/saasaiwhatsapp

## 📄 License

This API is proprietary software. See [License](https://saasaiwhatsapp.com/license) for details.

---

**Version**: 1.0.0  
**Last Updated**: January 15, 2024  
**Environment**: Development
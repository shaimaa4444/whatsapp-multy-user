#!/bin/bash

# SaaS AI WhatsApp - Documentation Generation Script
# This script generates comprehensive documentation for the project

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
DOCS_DIR="docs"
API_DOCS_DIR="$DOCS_DIR/api"
ARCH_DOCS_DIR="$DOCS_DIR/architecture"
DEPLOY_DOCS_DIR="$DOCS_DIR/deployment"
USER_DOCS_DIR="$DOCS_DIR/user-guide"
DEV_DOCS_DIR="$DOCS_DIR/development"

# Functions
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

setup_docs_structure() {
    log_info "Setting up documentation structure..."
    
    # Create documentation directories
    mkdir -p "$API_DOCS_DIR"
    mkdir -p "$ARCH_DOCS_DIR"
    mkdir -p "$DEPLOY_DOCS_DIR"
    mkdir -p "$USER_DOCS_DIR"
    mkdir -p "$DEV_DOCS_DIR"
    mkdir -p "$DOCS_DIR/assets"
    mkdir -p "$DOCS_DIR/examples"
    
    log_success "Documentation structure created"
}

generate_api_docs() {
    log_info "Generating API documentation..."
    
    # Generate OpenAPI documentation for FastAPI backend
    if [ -d "backend" ]; then
        cat > "$API_DOCS_DIR/backend-api.md" << 'EOF'
# Backend API Documentation

## Overview
The SaaS AI WhatsApp backend provides RESTful APIs for managing users, conversations, AI interactions, and WhatsApp integration.

## Base URL
```
Production: https://api.yourdomain.com
Development: http://localhost:8000
```

## Authentication
All API endpoints require authentication using JWT tokens.

### Headers
```
Authorization: Bearer <jwt_token>
Content-Type: application/json
```

## Endpoints

### Authentication

#### POST /auth/register
Register a new user account.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "securepassword",
  "full_name": "John Doe",
  "company_name": "Acme Corp"
}
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "user": {
    "id": 1,
    "email": "user@example.com",
    "full_name": "John Doe",
    "is_active": true
  }
}
```

#### POST /auth/login
Authenticate user and get access token.

**Request Body:**
```json
{
  "email": "user@example.com",
  "password": "securepassword"
}
```

### Users

#### GET /users/me
Get current user profile.

**Response:**
```json
{
  "id": 1,
  "email": "user@example.com",
  "full_name": "John Doe",
  "company_name": "Acme Corp",
  "subscription_plan": "pro",
  "created_at": "2024-01-15T10:30:00Z"
}
```

#### PUT /users/me
Update current user profile.

### Conversations

#### GET /conversations
Get user's conversations with pagination.

**Query Parameters:**
- `page`: Page number (default: 1)
- `limit`: Items per page (default: 20)
- `search`: Search term
- `status`: Filter by status (active, archived)

**Response:**
```json
{
  "conversations": [
    {
      "id": 1,
      "contact_name": "Customer Name",
      "phone_number": "+1234567890",
      "last_message": "Hello, I need help",
      "last_message_at": "2024-01-15T10:30:00Z",
      "status": "active",
      "unread_count": 2
    }
  ],
  "total": 50,
  "page": 1,
  "pages": 3
}
```

#### GET /conversations/{conversation_id}/messages
Get messages for a specific conversation.

#### POST /conversations/{conversation_id}/messages
Send a message in a conversation.

### AI Services

#### POST /ai/chat
Send a message to AI for processing.

**Request Body:**
```json
{
  "message": "Hello, how can I help you?",
  "conversation_id": 1,
  "context": {
    "customer_name": "John Doe",
    "previous_interactions": []
  }
}
```

#### GET /ai/models
Get available AI models.

#### POST /ai/train
Train AI model with custom data.

### WhatsApp Integration

#### POST /whatsapp/send
Send WhatsApp message.

#### GET /whatsapp/status
Get WhatsApp connection status.

#### POST /whatsapp/webhook
Webhook endpoint for WhatsApp events.

### Analytics

#### GET /analytics/dashboard
Get dashboard analytics data.

#### GET /analytics/conversations
Get conversation analytics.

#### GET /analytics/ai-usage
Get AI usage statistics.

## Error Responses

All endpoints return consistent error responses:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid input data",
    "details": {
      "field": "email",
      "issue": "Invalid email format"
    }
  }
}
```

### Error Codes
- `VALIDATION_ERROR`: Input validation failed
- `AUTHENTICATION_ERROR`: Invalid or missing authentication
- `AUTHORIZATION_ERROR`: Insufficient permissions
- `NOT_FOUND`: Resource not found
- `RATE_LIMIT_EXCEEDED`: Too many requests
- `INTERNAL_ERROR`: Server error

## Rate Limiting

API endpoints are rate limited:
- Authentication: 5 requests per minute
- General API: 100 requests per minute
- AI Services: 20 requests per minute

## Webhooks

### WhatsApp Webhook
Receive WhatsApp message events.

**Endpoint:** `POST /whatsapp/webhook`

**Payload:**
```json
{
  "type": "message",
  "data": {
    "from": "+1234567890",
    "message": "Hello",
    "timestamp": "2024-01-15T10:30:00Z"
  }
}
```
EOF
        
        log_success "Backend API documentation generated"
    fi
    
    # Generate AI Services API documentation
    cat > "$API_DOCS_DIR/ai-services-api.md" << 'EOF'
# AI Services API Documentation

## Overview
The AI Services component provides intelligent conversation handling, RAG (Retrieval-Augmented Generation), and LLM integration.

## Base URL
```
Production: https://ai.yourdomain.com
Development: http://localhost:3002
```

## Endpoints

### Health Check

#### GET /health
Check service health status.

**Response:**
```json
{
  "status": "healthy",
  "services": {
    "llm": "healthy",
    "rag": "healthy",
    "vector_db": "healthy"
  },
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Chat Processing

#### POST /chat/process
Process incoming message with AI.

**Request Body:**
```json
{
  "message": "I need help with my order",
  "context": {
    "conversation_id": "conv_123",
    "customer_id": "cust_456",
    "customer_name": "John Doe",
    "conversation_history": [
      {
        "role": "user",
        "content": "Hello",
        "timestamp": "2024-01-15T10:25:00Z"
      }
    ]
  },
  "settings": {
    "model": "gpt-4",
    "temperature": 0.7,
    "max_tokens": 500
  }
}
```

**Response:**
```json
{
  "response": "I'd be happy to help you with your order. Could you please provide your order number?",
  "confidence": 0.95,
  "intent": "order_inquiry",
  "entities": [
    {
      "type": "order",
      "value": "order inquiry",
      "confidence": 0.9
    }
  ],
  "suggested_actions": [
    {
      "type": "request_order_number",
      "priority": "high"
    }
  ]
}
```

### Knowledge Base

#### POST /knowledge/query
Query the knowledge base using RAG.

#### POST /knowledge/add
Add documents to the knowledge base.

#### GET /knowledge/documents
List documents in knowledge base.

### Model Management

#### GET /models
List available AI models.

#### POST /models/switch
Switch active AI model.

#### GET /models/usage
Get model usage statistics.
EOF
        
        log_success "AI Services API documentation generated"
    
    # Generate WhatsApp Gateway API documentation
    cat > "$API_DOCS_DIR/gateway-api.md" << 'EOF'
# WhatsApp Gateway API Documentation

## Overview
The WhatsApp Gateway handles WhatsApp Web integration using Baileys library.

## Base URL
```
Production: https://gateway.yourdomain.com
Development: http://localhost:3001
```

## Endpoints

### Connection Management

#### GET /status
Get WhatsApp connection status.

**Response:**
```json
{
  "status": "connected",
  "phone_number": "+1234567890",
  "connected_at": "2024-01-15T10:30:00Z",
  "last_seen": "2024-01-15T10:35:00Z"
}
```

#### POST /connect
Initiate WhatsApp connection.

#### POST /disconnect
Disconnect from WhatsApp.

#### GET /qr
Get QR code for WhatsApp Web authentication.

### Message Operations

#### POST /send
Send WhatsApp message.

**Request Body:**
```json
{
  "to": "+1234567890",
  "message": "Hello, how can I help you?",
  "type": "text"
}
```

#### POST /send/media
Send media message (image, document, etc.).

#### GET /messages/{phone_number}
Get message history with a contact.

### Contact Management

#### GET /contacts
Get WhatsApp contacts.

#### GET /contacts/{phone_number}
Get specific contact information.

### Group Management

#### GET /groups
Get WhatsApp groups.

#### POST /groups/{group_id}/send
Send message to group.
EOF
        
        log_success "WhatsApp Gateway API documentation generated"
}

generate_architecture_docs() {
    log_info "Generating architecture documentation..."
    
    cat > "$ARCH_DOCS_DIR/overview.md" << 'EOF'
# System Architecture Overview

## High-Level Architecture

The SaaS AI WhatsApp platform follows a microservices architecture with the following components:

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   Backend       │    │  AI Services    │
│   (Next.js)     │◄──►│   (FastAPI)     │◄──►│   (Node.js)     │
│   Port: 3000    │    │   Port: 8000    │    │   Port: 3002    │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│     Nginx       │    │   PostgreSQL    │    │   Vector DB     │
│  (Reverse Proxy)│    │   (Database)    │    │   (Chroma)      │
│   Port: 80/443  │    │   Port: 5432    │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ WhatsApp Gateway│    │     Redis       │    │   File Storage  │
│   (Node.js)     │    │    (Cache)      │    │   (Local/S3)    │
│   Port: 3001    │    │   Port: 6379    │    │                 │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Component Details

### Frontend (Next.js)
- **Technology**: React, TypeScript, Tailwind CSS
- **Purpose**: User interface for managing conversations, AI settings, and analytics
- **Key Features**:
  - Responsive dashboard
  - Real-time conversation updates
  - AI model configuration
  - Analytics and reporting
  - Billing and subscription management

### Backend (FastAPI)
- **Technology**: Python, FastAPI, SQLAlchemy, Pydantic
- **Purpose**: Main API server handling business logic
- **Key Features**:
  - User authentication and authorization
  - Conversation management
  - AI service orchestration
  - WhatsApp integration
  - Analytics and reporting
  - Subscription and billing

### AI Services (Node.js)
- **Technology**: Node.js, LangChain, OpenAI, Hugging Face
- **Purpose**: AI processing and natural language understanding
- **Key Features**:
  - LLM integration (GPT-4, Claude, etc.)
  - RAG (Retrieval-Augmented Generation)
  - Intent recognition
  - Entity extraction
  - Conversation context management

### WhatsApp Gateway (Node.js)
- **Technology**: Node.js, Baileys, Express
- **Purpose**: WhatsApp Web integration
- **Key Features**:
  - WhatsApp Web connection management
  - Message sending and receiving
  - Media handling
  - Contact and group management
  - Webhook integration

### Database (PostgreSQL)
- **Purpose**: Primary data storage
- **Key Tables**:
  - Users and authentication
  - Conversations and messages
  - AI configurations
  - Analytics data
  - Billing information

### Cache (Redis)
- **Purpose**: Caching and session management
- **Use Cases**:
  - Session storage
  - API rate limiting
  - Conversation context caching
  - Real-time data

### Reverse Proxy (Nginx)
- **Purpose**: Load balancing and SSL termination
- **Features**:
  - SSL/TLS termination
  - Load balancing
  - Static file serving
  - Rate limiting
  - Security headers

## Data Flow

### Incoming WhatsApp Message
1. WhatsApp Gateway receives message
2. Gateway forwards to Backend API
3. Backend processes and stores message
4. Backend sends to AI Services for processing
5. AI Services return response
6. Backend stores AI response
7. Backend sends response via Gateway
8. Frontend updates in real-time

### User Interaction
1. User interacts with Frontend
2. Frontend calls Backend API
3. Backend processes request
4. Backend updates database
5. Backend returns response
6. Frontend updates UI

## Security Architecture

### Authentication & Authorization
- JWT-based authentication
- Role-based access control (RBAC)
- API key authentication for services

### Data Protection
- Encryption at rest (database)
- Encryption in transit (HTTPS/TLS)
- Input validation and sanitization
- SQL injection prevention

### Network Security
- Firewall rules
- VPN access for admin
- Rate limiting
- DDoS protection

## Scalability Considerations

### Horizontal Scaling
- Stateless service design
- Load balancer distribution
- Database read replicas
- Redis clustering

### Performance Optimization
- Database indexing
- Query optimization
- Caching strategies
- CDN for static assets

### Monitoring & Observability
- Application metrics
- Error tracking
- Performance monitoring
- Log aggregation
EOF
    
    cat > "$ARCH_DOCS_DIR/database-schema.md" << 'EOF'
# Database Schema Documentation

## Overview
The database schema is designed to support multi-tenant SaaS operations with efficient conversation management and AI integration.

## Core Tables

### Users
```sql
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    company_name VARCHAR(255),
    phone_number VARCHAR(20),
    is_active BOOLEAN DEFAULT TRUE,
    is_verified BOOLEAN DEFAULT FALSE,
    subscription_plan VARCHAR(50) DEFAULT 'free',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Conversations
```sql
CREATE TABLE conversations (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    contact_name VARCHAR(255),
    phone_number VARCHAR(20) NOT NULL,
    status VARCHAR(20) DEFAULT 'active',
    last_message_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### Messages
```sql
CREATE TABLE messages (
    id SERIAL PRIMARY KEY,
    conversation_id INTEGER REFERENCES conversations(id),
    sender_type VARCHAR(20) NOT NULL, -- 'user', 'contact', 'ai'
    content TEXT NOT NULL,
    message_type VARCHAR(20) DEFAULT 'text',
    metadata JSONB,
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

### AI Configurations
```sql
CREATE TABLE ai_configurations (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id),
    name VARCHAR(255) NOT NULL,
    model_name VARCHAR(100),
    temperature DECIMAL(3,2) DEFAULT 0.7,
    max_tokens INTEGER DEFAULT 500,
    system_prompt TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

## Indexes

```sql
-- Performance indexes
CREATE INDEX idx_conversations_user_id ON conversations(user_id);
CREATE INDEX idx_conversations_phone_number ON conversations(phone_number);
CREATE INDEX idx_messages_conversation_id ON messages(conversation_id);
CREATE INDEX idx_messages_created_at ON messages(created_at);
CREATE INDEX idx_users_email ON users(email);
```

## Relationships

- Users have many Conversations
- Conversations have many Messages
- Users have many AI Configurations
- Messages belong to Conversations
- Conversations belong to Users
EOF
    
    log_success "Architecture documentation generated"
}

generate_deployment_docs() {
    log_info "Generating deployment documentation..."
    
    cat > "$DEPLOY_DOCS_DIR/docker-deployment.md" << 'EOF'
# Docker Deployment Guide

## Prerequisites

- Docker 20.10+
- Docker Compose 2.0+
- 4GB+ RAM
- 20GB+ disk space

## Quick Start

### 1. Clone Repository
```bash
git clone <repository-url>
cd saas-ai-whatsapp
```

### 2. Environment Setup
```bash
cp .env.example .env
# Edit .env with your configuration
```

### 3. Build and Start
```bash
# Development
docker-compose -f docker-compose.dev.yml up --build

# Production
docker-compose up --build
```

## Environment Variables

### Required Variables
```env
# Database
DATABASE_URL=postgresql://user:password@postgres:5432/dbname

# JWT
JWT_SECRET_KEY=your-secret-key
JWT_ALGORITHM=HS256

# AI Services
OPENAI_API_KEY=your-openai-key
ANTHROPIC_API_KEY=your-anthropic-key

# Redis
REDIS_URL=redis://redis:6379

# Application
APP_NAME="SaaS AI WhatsApp"
APP_VERSION=1.0.0
ENVIRONMENT=production
```

## Service Configuration

### Frontend (Next.js)
- Port: 3000
- Build: Multi-stage Docker build
- Health check: HTTP GET /api/health

### Backend (FastAPI)
- Port: 8000
- Health check: HTTP GET /health
- Auto-reload in development

### AI Services
- Port: 3002
- Health check: HTTP GET /health
- GPU support available

### WhatsApp Gateway
- Port: 3001
- Health check: HTTP GET /health
- Persistent session storage

## Volumes

```yaml
volumes:
  postgres_data:     # Database data
  redis_data:        # Redis data
  uploads:           # File uploads
  whatsapp_sessions: # WhatsApp sessions
  ai_models:         # AI model cache
```

## Networking

```yaml
networks:
  app-network:
    driver: bridge
```

## Health Checks

All services include health checks:
- Interval: 30s
- Timeout: 10s
- Retries: 3
- Start period: 40s

## Scaling

### Horizontal Scaling
```bash
# Scale specific services
docker-compose up --scale backend=3 --scale ai-services=2
```

### Resource Limits
```yaml
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '1.0'
          memory: 1G
        reservations:
          cpus: '0.5'
          memory: 512M
```

## Monitoring

### Logs
```bash
# View all logs
docker-compose logs -f

# View specific service
docker-compose logs -f backend
```

### Metrics
- Container stats: `docker stats`
- Health status: `docker-compose ps`

## Backup

```bash
# Database backup
docker-compose exec postgres pg_dump -U user dbname > backup.sql

# Volume backup
docker run --rm -v saas_postgres_data:/data -v $(pwd):/backup alpine tar czf /backup/postgres_backup.tar.gz /data
```

## Troubleshooting

### Common Issues

1. **Port conflicts**
   ```bash
   # Check port usage
   netstat -tulpn | grep :3000
   ```

2. **Memory issues**
   ```bash
   # Increase Docker memory limit
   # Docker Desktop: Settings > Resources > Memory
   ```

3. **Permission issues**
   ```bash
   # Fix file permissions
   sudo chown -R $USER:$USER .
   ```

### Debug Mode
```bash
# Run with debug output
DOCKER_BUILDKIT=1 docker-compose up --build
```
EOF
    
    cat > "$DEPLOY_DOCS_DIR/production-deployment.md" << 'EOF'
# Production Deployment Guide

## Infrastructure Requirements

### Minimum Requirements
- 4 CPU cores
- 8GB RAM
- 100GB SSD storage
- Ubuntu 20.04+ or CentOS 8+

### Recommended Requirements
- 8 CPU cores
- 16GB RAM
- 200GB SSD storage
- Load balancer
- CDN

## Server Setup

### 1. System Updates
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y curl wget git nginx certbot
```

### 2. Docker Installation
```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 3. Firewall Configuration
```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

## SSL Certificate Setup

### Using Let's Encrypt
```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx

# Generate certificate
sudo certbot --nginx -d yourdomain.com -d api.yourdomain.com
```

## Environment Configuration

### Production .env
```env
# Environment
ENVIRONMENT=production
DEBUG=false

# Security
JWT_SECRET_KEY=<generate-strong-secret>
SECRET_KEY=<generate-strong-secret>

# Database
DATABASE_URL=postgresql://user:password@postgres:5432/production_db

# External Services
OPENAI_API_KEY=<your-key>
STRIPE_SECRET_KEY=<your-key>
SMTP_PASSWORD=<your-password>

# Domains
FRONTEND_URL=https://yourdomain.com
BACKEND_URL=https://api.yourdomain.com

# Security Headers
SECURE_SSL_REDIRECT=true
SESSION_COOKIE_SECURE=true
CSRF_COOKIE_SECURE=true
```

## Deployment Process

### 1. Code Deployment
```bash
# Clone repository
git clone <repository-url> /opt/saas-ai-whatsapp
cd /opt/saas-ai-whatsapp

# Set up environment
cp .env.example .env
# Edit .env with production values

# Build and start services
docker-compose up -d --build
```

### 2. Database Migration
```bash
# Run migrations
docker-compose exec backend alembic upgrade head

# Create admin user
docker-compose exec backend python scripts/create_admin.py
```

### 3. Nginx Configuration
```nginx
# /etc/nginx/sites-available/saas-ai-whatsapp
server {
    listen 80;
    server_name yourdomain.com;
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name yourdomain.com;
    
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    
    location / {
        proxy_pass http://localhost:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}

server {
    listen 443 ssl http2;
    server_name api.yourdomain.com;
    
    ssl_certificate /etc/letsencrypt/live/yourdomain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/yourdomain.com/privkey.pem;
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

### 4. Enable Site
```bash
sudo ln -s /etc/nginx/sites-available/saas-ai-whatsapp /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## Monitoring Setup

### 1. System Monitoring
```bash
# Install monitoring tools
sudo apt install htop iotop nethogs

# Set up log rotation
sudo nano /etc/logrotate.d/saas-ai-whatsapp
```

### 2. Application Monitoring
```bash
# Health check script
echo '#!/bin/bash
curl -f http://localhost:8000/health || exit 1' > /opt/health-check.sh
chmod +x /opt/health-check.sh

# Add to crontab
echo '*/5 * * * * /opt/health-check.sh' | crontab -
```

## Backup Strategy

### 1. Automated Backups
```bash
# Database backup script
echo '#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
docker-compose exec -T postgres pg_dump -U user dbname > /backups/db_$DATE.sql
gzip /backups/db_$DATE.sql
find /backups -name "*.gz" -mtime +7 -delete' > /opt/backup.sh
chmod +x /opt/backup.sh

# Schedule backups
echo '0 2 * * * /opt/backup.sh' | crontab -
```

### 2. File Backups
```bash
# Sync to remote storage
rsync -avz /opt/saas-ai-whatsapp/uploads/ user@backup-server:/backups/uploads/
```

## Security Hardening

### 1. System Security
```bash
# Disable root login
sudo sed -i 's/PermitRootLogin yes/PermitRootLogin no/' /etc/ssh/sshd_config
sudo systemctl restart ssh

# Install fail2ban
sudo apt install fail2ban
sudo systemctl enable fail2ban
```

### 2. Application Security
```bash
# Set proper file permissions
sudo chown -R www-data:www-data /opt/saas-ai-whatsapp
sudo chmod -R 755 /opt/saas-ai-whatsapp
sudo chmod 600 /opt/saas-ai-whatsapp/.env
```

## Maintenance

### 1. Updates
```bash
# Update application
cd /opt/saas-ai-whatsapp
git pull origin main
docker-compose down
docker-compose up -d --build
```

### 2. Log Management
```bash
# View logs
docker-compose logs -f --tail=100

# Clean old logs
docker system prune -f
```

### 3. Performance Monitoring
```bash
# Monitor resources
docker stats
df -h
free -h
```
EOF
    
    log_success "Deployment documentation generated"
}

generate_user_guide() {
    log_info "Generating user guide..."
    
    cat > "$USER_DOCS_DIR/getting-started.md" << 'EOF'
# Getting Started Guide

## Welcome to SaaS AI WhatsApp

This guide will help you get started with the SaaS AI WhatsApp platform for intelligent customer service automation.

## Account Setup

### 1. Registration
1. Visit the registration page
2. Enter your email and create a secure password
3. Provide your company information
4. Verify your email address
5. Choose your subscription plan

### 2. WhatsApp Integration
1. Navigate to Settings > WhatsApp
2. Click "Connect WhatsApp"
3. Scan the QR code with your WhatsApp mobile app
4. Wait for connection confirmation

### 3. AI Configuration
1. Go to Settings > AI Configuration
2. Choose your preferred AI model
3. Set up your system prompt
4. Configure response parameters
5. Test the configuration

## Dashboard Overview

### Main Dashboard
- **Conversations**: View and manage all customer conversations
- **Analytics**: Monitor performance metrics and insights
- **AI Settings**: Configure AI behavior and responses
- **Billing**: Manage subscription and usage

### Conversation Management
- View active conversations
- Search and filter conversations
- Manual message sending
- AI response review and editing
- Conversation archiving

## AI Features

### Automated Responses
- Intelligent message understanding
- Context-aware responses
- Multi-language support
- Custom knowledge base integration

### Intent Recognition
- Automatic intent classification
- Custom intent training
- Confidence scoring
- Fallback handling

### Knowledge Base
- Upload company documents
- FAQ integration
- Product information
- Policy documents

## Best Practices

### AI Training
1. Start with clear, specific prompts
2. Provide examples of good responses
3. Regularly review and improve
4. Monitor conversation quality

### Customer Service
1. Set clear expectations
2. Provide escalation paths
3. Monitor response times
4. Maintain brand voice

### Security
1. Use strong passwords
2. Enable two-factor authentication
3. Regularly review access logs
4. Keep software updated

## Troubleshooting

### Common Issues

**WhatsApp Connection Lost**
- Check internet connection
- Re-scan QR code
- Restart WhatsApp on mobile
- Contact support if persistent

**AI Not Responding**
- Check AI service status
- Verify API keys
- Review system prompts
- Check usage limits

**Slow Performance**
- Clear browser cache
- Check internet speed
- Reduce concurrent conversations
- Contact support for optimization

## Support

### Getting Help
- Documentation: [docs.yourdomain.com]
- Email Support: support@yourdomain.com
- Live Chat: Available in dashboard
- Community Forum: [community.yourdomain.com]

### Feature Requests
Submit feature requests through:
- Dashboard feedback form
- Email to features@yourdomain.com
- Community forum discussions
EOF
    
    log_success "User guide generated"
}

generate_dev_docs() {
    log_info "Generating development documentation..."
    
    cat > "$DEV_DOCS_DIR/setup.md" << 'EOF'
# Development Setup Guide

## Prerequisites

### Required Software
- Node.js 18+
- Python 3.11+
- Docker & Docker Compose
- Git
- PostgreSQL (optional, for local development)
- Redis (optional, for local development)

### Development Tools
- VS Code (recommended)
- Postman or similar API testing tool
- Database management tool (pgAdmin, DBeaver)

## Quick Setup

### 1. Clone Repository
```bash
git clone <repository-url>
cd saas-ai-whatsapp
```

### 2. Environment Setup
```bash
# Copy environment template
cp .env.example .env

# Install dependencies
make install

# Start development environment
make dev
```

### 3. Database Setup
```bash
# Run migrations
make migrate

# Seed test data
make seed
```

## Manual Setup

### Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
```

### Backend (FastAPI)
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### AI Services
```bash
cd packages/ai-services
npm install
npm run dev
```

### WhatsApp Gateway
```bash
cd packages/gateway
npm install
npm run dev
```

## Development Workflow

### 1. Feature Development
```bash
# Create feature branch
git checkout -b feature/new-feature

# Make changes
# ...

# Run tests
make test

# Commit changes
git add .
git commit -m "feat: add new feature"

# Push and create PR
git push origin feature/new-feature
```

### 2. Code Quality
```bash
# Lint code
make lint

# Format code
make format

# Type checking
make type-check

# Security scan
make security-scan
```

### 3. Testing
```bash
# Run all tests
make test

# Run specific service tests
make test-frontend
make test-backend
make test-ai
make test-gateway

# Run with coverage
make test-coverage
```

## Code Standards

### TypeScript/JavaScript
- Use TypeScript for all new code
- Follow ESLint configuration
- Use Prettier for formatting
- Write JSDoc comments for functions

### Python
- Follow PEP 8 style guide
- Use type hints
- Write docstrings for functions
- Use Black for formatting

### Git Conventions
- Use conventional commits
- Keep commits atomic
- Write descriptive commit messages
- Squash commits before merging

## Debugging

### Frontend Debugging
```bash
# Enable debug mode
DEBUG=true npm run dev

# Browser DevTools
# React DevTools extension
# Redux DevTools (if using Redux)
```

### Backend Debugging
```bash
# Enable debug logging
LOG_LEVEL=DEBUG uvicorn app.main:app --reload

# Use debugger
import pdb; pdb.set_trace()

# VS Code debugging configuration available
```

### Database Debugging
```bash
# Enable SQL logging
SQLALCHEMY_ECHO=true

# Connect to database
psql postgresql://user:password@localhost:5432/dbname
```

## Performance Optimization

### Frontend
- Use React.memo for expensive components
- Implement virtual scrolling for large lists
- Optimize bundle size with code splitting
- Use service workers for caching

### Backend
- Use database indexes
- Implement caching strategies
- Optimize database queries
- Use async/await properly

### AI Services
- Cache model responses
- Implement request batching
- Use streaming for long responses
- Optimize model parameters

## Contributing

### Pull Request Process
1. Fork the repository
2. Create feature branch
3. Make changes with tests
4. Update documentation
5. Submit pull request
6. Address review feedback
7. Merge after approval

### Code Review Guidelines
- Review for functionality
- Check code quality
- Verify test coverage
- Ensure documentation updates
- Test manually if needed
EOF
    
    cat > "$DEV_DOCS_DIR/testing.md" << 'EOF'
# Testing Guide

## Testing Strategy

### Test Pyramid
- **Unit Tests**: 70% - Fast, isolated tests
- **Integration Tests**: 20% - Component interaction tests
- **E2E Tests**: 10% - Full user journey tests

### Test Types
- **Frontend**: Component tests, integration tests, E2E tests
- **Backend**: Unit tests, API tests, database tests
- **AI Services**: Model tests, integration tests
- **Gateway**: Unit tests, WhatsApp integration tests

## Frontend Testing

### Setup
```bash
cd frontend
npm install
```

### Unit Tests (Jest + React Testing Library)
```typescript
// components/__tests__/Button.test.tsx
import { render, screen, fireEvent } from '@testing-library/react'
import Button from '../Button'

describe('Button', () => {
  it('renders button with text', () => {
    render(<Button>Click me</Button>)
    expect(screen.getByText('Click me')).toBeInTheDocument()
  })

  it('calls onClick when clicked', () => {
    const handleClick = jest.fn()
    render(<Button onClick={handleClick}>Click me</Button>)
    fireEvent.click(screen.getByText('Click me'))
    expect(handleClick).toHaveBeenCalledTimes(1)
  })
})
```

### Integration Tests
```typescript
// pages/__tests__/Dashboard.test.tsx
import { render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Dashboard from '../Dashboard'

const createTestQueryClient = () => new QueryClient({
  defaultOptions: {
    queries: { retry: false },
    mutations: { retry: false },
  },
})

describe('Dashboard', () => {
  it('loads and displays conversations', async () => {
    const queryClient = createTestQueryClient()
    render(
      <QueryClientProvider client={queryClient}>
        <Dashboard />
      </QueryClientProvider>
    )

    await waitFor(() => {
      expect(screen.getByText('Conversations')).toBeInTheDocument()
    })
  })
})
```

### E2E Tests (Playwright)
```typescript
// e2e/auth.spec.ts
import { test, expect } from '@playwright/test'

test('user can login', async ({ page }) => {
  await page.goto('/login')
  await page.fill('[data-testid=email]', 'test@example.com')
  await page.fill('[data-testid=password]', 'password')
  await page.click('[data-testid=login-button]')
  await expect(page).toHaveURL('/dashboard')
})
```

## Backend Testing

### Setup
```bash
cd backend
pip install -r requirements-dev.txt
```

### Unit Tests (pytest)
```python
# tests/test_auth.py
import pytest
from app.auth import create_access_token, verify_token

def test_create_access_token():
    token = create_access_token(data={"sub": "test@example.com"})
    assert token is not None
    assert isinstance(token, str)

def test_verify_token():
    token = create_access_token(data={"sub": "test@example.com"})
    payload = verify_token(token)
    assert payload["sub"] == "test@example.com"
```

### API Tests (FastAPI TestClient)
```python
# tests/test_api.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_register_user():
    response = client.post("/auth/register", json={
        "email": "test@example.com",
        "password": "password123",
        "full_name": "Test User"
    })
    assert response.status_code == 201
    assert "access_token" in response.json()

def test_login_user():
    # First register
    client.post("/auth/register", json={
        "email": "test@example.com",
        "password": "password123",
        "full_name": "Test User"
    })
    
    # Then login
    response = client.post("/auth/login", json={
        "email": "test@example.com",
        "password": "password123"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()
```

### Database Tests
```python
# tests/test_models.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import User

@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    session = SessionLocal()
    yield session
    session.close()

def test_create_user(db_session):
    user = User(
        email="test@example.com",
        hashed_password="hashed",
        full_name="Test User"
    )
    db_session.add(user)
    db_session.commit()
    
    assert user.id is not None
    assert user.email == "test@example.com"
```

## AI Services Testing

### Setup
```bash
cd packages/ai-services
npm install
```

### Unit Tests (Jest)
```javascript
// tests/llm.test.js
const { processMessage } = require('../src/services/llm')

describe('LLM Service', () => {
  it('processes simple message', async () => {
    const result = await processMessage({
      message: 'Hello',
      context: { conversation_id: '123' }
    })
    
    expect(result).toHaveProperty('response')
    expect(result).toHaveProperty('confidence')
    expect(result.confidence).toBeGreaterThan(0)
  })

  it('handles empty message', async () => {
    const result = await processMessage({
      message: '',
      context: {}
    })
    
    expect(result.response).toBe('I didn\'t understand that. Could you please rephrase?')
  })
})
```

### Integration Tests
```javascript
// tests/integration/api.test.js
const request = require('supertest')
const app = require('../src/app')

describe('AI Services API', () => {
  it('POST /chat/process', async () => {
    const response = await request(app)
      .post('/chat/process')
      .send({
        message: 'I need help with my order',
        context: { conversation_id: '123' }
      })
      .expect(200)
    
    expect(response.body).toHaveProperty('response')
    expect(response.body).toHaveProperty('intent')
  })
})
```

## Test Data Management

### Fixtures
```python
# tests/fixtures.py
import pytest
from app.models import User, Conversation, Message

@pytest.fixture
def sample_user(db_session):
    user = User(
        email="test@example.com",
        hashed_password="hashed",
        full_name="Test User"
    )
    db_session.add(user)
    db_session.commit()
    return user

@pytest.fixture
def sample_conversation(db_session, sample_user):
    conversation = Conversation(
        user_id=sample_user.id,
        contact_name="Test Contact",
        phone_number="+1234567890"
    )
    db_session.add(conversation)
    db_session.commit()
    return conversation
```

### Mock Data
```javascript
// tests/mocks/data.js
module.exports = {
  mockUser: {
    id: 1,
    email: 'test@example.com',
    full_name: 'Test User'
  },
  
  mockConversation: {
    id: 1,
    contact_name: 'Test Contact',
    phone_number: '+1234567890'
  },
  
  mockMessage: {
    id: 1,
    content: 'Hello, I need help',
    sender_type: 'contact'
  }
}
```

## Running Tests

### All Tests
```bash
make test
```

### Specific Services
```bash
make test-frontend
make test-backend
make test-ai
make test-gateway
```

### With Coverage
```bash
make test-coverage
```

### Watch Mode
```bash
# Frontend
npm run test:watch

# Backend
pytest --watch
```

## Continuous Integration

### GitHub Actions
```yaml
# .github/workflows/test.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Setup Node.js
      uses: actions/setup-node@v3
      with:
        node-version: '18'
    
    - name: Setup Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: make install
    
    - name: Run tests
      run: make test
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
```

## Best Practices

### Test Organization
- Group related tests in describe blocks
- Use descriptive test names
- Follow AAA pattern (Arrange, Act, Assert)
- Keep tests independent

### Mocking
- Mock external dependencies
- Use dependency injection
- Mock at the boundary
- Avoid over-mocking

### Performance
- Run tests in parallel
- Use test databases
- Clean up after tests
- Optimize slow tests
EOF
    
    log_success "Development documentation generated"
}

generate_examples() {
    log_info "Generating code examples..."
    
    mkdir -p "$DOCS_DIR/examples/api"
    mkdir -p "$DOCS_DIR/examples/frontend"
    mkdir -p "$DOCS_DIR/examples/ai"
    
    cat > "$DOCS_DIR/examples/api/authentication.md" << 'EOF'
# API Authentication Examples

## JavaScript/TypeScript

### Login and Store Token
```typescript
interface LoginResponse {
  access_token: string
  token_type: string
  user: {
    id: number
    email: string
    full_name: string
  }
}

async function login(email: string, password: string): Promise<LoginResponse> {
  const response = await fetch('/api/auth/login', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ email, password }),
  })
  
  if (!response.ok) {
    throw new Error('Login failed')
  }
  
  const data = await response.json()
  
  // Store token in localStorage or secure storage
  localStorage.setItem('access_token', data.access_token)
  
  return data
}
```

### Authenticated API Calls
```typescript
class ApiClient {
  private baseUrl: string
  private token: string | null
  
  constructor(baseUrl: string) {
    this.baseUrl = baseUrl
    this.token = localStorage.getItem('access_token')
  }
  
  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const url = `${this.baseUrl}${endpoint}`
    
    const headers = {
      'Content-Type': 'application/json',
      ...options.headers,
    }
    
    if (this.token) {
      headers['Authorization'] = `Bearer ${this.token}`
    }
    
    const response = await fetch(url, {
      ...options,
      headers,
    })
    
    if (response.status === 401) {
      // Token expired, redirect to login
      this.token = null
      localStorage.removeItem('access_token')
      window.location.href = '/login'
      throw new Error('Authentication required')
    }
    
    if (!response.ok) {
      throw new Error(`API error: ${response.statusText}`)
    }
    
    return response.json()
  }
  
  async getConversations(page = 1, limit = 20) {
    return this.request(`/conversations?page=${page}&limit=${limit}`)
  }
  
  async sendMessage(conversationId: number, content: string) {
    return this.request(`/conversations/${conversationId}/messages`, {
      method: 'POST',
      body: JSON.stringify({ content }),
    })
  }
}
```

## Python

### Using requests library
```python
import requests
from typing import Dict, Any

class SaaSAIWhatsAppClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.token = None
        self.session = requests.Session()
    
    def login(self, email: str, password: str) -> Dict[str, Any]:
        response = self.session.post(
            f"{self.base_url}/auth/login",
            json={"email": email, "password": password}
        )
        response.raise_for_status()
        
        data = response.json()
        self.token = data["access_token"]
        
        # Set authorization header for future requests
        self.session.headers.update({
            "Authorization": f"Bearer {self.token}"
        })
        
        return data
    
    def get_conversations(self, page: int = 1, limit: int = 20) -> Dict[str, Any]:
        response = self.session.get(
            f"{self.base_url}/conversations",
            params={"page": page, "limit": limit}
        )
        response.raise_for_status()
        return response.json()
    
    def send_message(self, conversation_id: int, content: str) -> Dict[str, Any]:
        response = self.session.post(
            f"{self.base_url}/conversations/{conversation_id}/messages",
            json={"content": content}
        )
        response.raise_for_status()
        return response.json()

# Usage
client = SaaSAIWhatsAppClient("https://api.yourdomain.com")
client.login("user@example.com", "password")
conversations = client.get_conversations()
```
EOF
    
    log_success "Code examples generated"
}

generate_index() {
    log_info "Generating documentation index..."
    
    cat > "$DOCS_DIR/README.md" << 'EOF'
# SaaS AI WhatsApp Documentation

Welcome to the comprehensive documentation for the SaaS AI WhatsApp platform.

## Quick Links

- [Getting Started](user-guide/getting-started.md)
- [API Documentation](api/)
- [Deployment Guide](deployment/)
- [Development Setup](development/setup.md)

## Documentation Structure

### 📚 User Guide
- [Getting Started](user-guide/getting-started.md) - New user onboarding
- [Dashboard Overview](user-guide/dashboard.md) - Platform features
- [AI Configuration](user-guide/ai-setup.md) - AI model setup
- [WhatsApp Integration](user-guide/whatsapp.md) - WhatsApp connection

### 🔧 API Documentation
- [Backend API](api/backend-api.md) - Main API endpoints
- [AI Services API](api/ai-services-api.md) - AI processing endpoints
- [WhatsApp Gateway API](api/gateway-api.md) - WhatsApp integration
- [Authentication](examples/api/authentication.md) - Auth examples

### 🏗️ Architecture
- [System Overview](architecture/overview.md) - High-level architecture
- [Database Schema](architecture/database-schema.md) - Data models
- [Security](architecture/security.md) - Security measures
- [Performance](architecture/performance.md) - Optimization guide

### 🚀 Deployment
- [Docker Deployment](deployment/docker-deployment.md) - Container setup
- [Production Deployment](deployment/production-deployment.md) - Production guide
- [Monitoring](deployment/monitoring.md) - Health monitoring
- [Backup & Recovery](deployment/backup.md) - Data protection

### 👨‍💻 Development
- [Setup Guide](development/setup.md) - Development environment
- [Testing Guide](development/testing.md) - Testing strategies
- [Contributing](development/contributing.md) - Contribution guidelines
- [Code Standards](development/standards.md) - Coding conventions

### 📋 Examples
- [API Examples](examples/api/) - Code samples
- [Frontend Examples](examples/frontend/) - UI components
- [AI Integration](examples/ai/) - AI service usage

## Support

- **Documentation Issues**: [GitHub Issues](https://github.com/your-repo/issues)
- **Technical Support**: support@yourdomain.com
- **Community**: [Discord](https://discord.gg/your-server)

## Contributing

Help us improve this documentation:

1. Fork the repository
2. Create a documentation branch
3. Make your changes
4. Submit a pull request

## License

This documentation is licensed under [MIT License](../LICENSE).
EOF
    
    log_success "Documentation index generated"
}

generate_changelog() {
    log_info "Generating changelog..."
    
    cat > "$DOCS_DIR/CHANGELOG.md" << 'EOF'
# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial project setup
- Complete documentation suite
- Docker containerization
- CI/CD pipeline

## [1.0.0] - 2024-01-15

### Added
- Frontend application with Next.js
- Backend API with FastAPI
- AI Services with LangChain integration
- WhatsApp Gateway with Baileys
- User authentication and authorization
- Conversation management
- AI-powered message processing
- Real-time messaging
- Analytics dashboard
- Billing integration with Stripe
- Multi-language support
- Knowledge base integration
- Rate limiting and security measures
- Comprehensive testing suite
- Production deployment configuration

### Security
- JWT-based authentication
- Input validation and sanitization
- SQL injection prevention
- XSS protection
- CSRF protection
- Rate limiting
- Secure headers

## [0.9.0] - 2024-01-10

### Added
- Beta release
- Core functionality implementation
- Basic UI components
- API endpoints
- Database schema

### Changed
- Improved error handling
- Enhanced security measures
- Optimized database queries

### Fixed
- Memory leaks in AI services
- WhatsApp connection stability
- Frontend performance issues

## [0.8.0] - 2024-01-05

### Added
- Alpha release
- Proof of concept
- Basic WhatsApp integration
- Simple AI responses

### Known Issues
- Limited scalability
- Basic error handling
- Minimal security measures
EOF
    
    log_success "Changelog generated"
}

main() {
    log_info "Starting documentation generation..."
    
    # Check if docs directory exists
    if [ -d "$DOCS_DIR" ]; then
        log_warning "Documentation directory already exists. Backing up..."
        mv "$DOCS_DIR" "${DOCS_DIR}_backup_$(date +%Y%m%d_%H%M%S)"
    fi
    
    # Generate documentation
    setup_docs_structure
    generate_api_docs
    generate_architecture_docs
    generate_deployment_docs
    generate_user_guide
    generate_dev_docs
    generate_examples
    generate_index
    generate_changelog
    
    log_success "Documentation generation completed!"
    log_info "Documentation available at: $DOCS_DIR"
    log_info "Open $DOCS_DIR/README.md to get started"
}

# Script execution
if [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
    echo "Usage: $0 [options]"
    echo "Options:"
    echo "  --help, -h    Show this help message"
    echo "  --clean       Clean existing documentation"
    echo "  --api-only    Generate only API documentation"
    echo "  --dev-only    Generate only development documentation"
    exit 0
fi

if [ "$1" = "--clean" ]; then
    log_info "Cleaning existing documentation..."
    rm -rf "$DOCS_DIR"
    log_success "Documentation cleaned"
    exit 0
fi

if [ "$1" = "--api-only" ]; then
    log_info "Generating API documentation only..."
    setup_docs_structure
    generate_api_docs
    log_success "API documentation generated"
    exit 0
fi

if [ "$1" = "--dev-only" ]; then
    log_info "Generating development documentation only..."
    setup_docs_structure
    generate_dev_docs
    log_success "Development documentation generated"
    exit 0
fi

# Run main function
main
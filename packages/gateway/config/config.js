/**
 * Configuration file for WhatsApp Gateway
 */

require('dotenv').config();

module.exports = {
    // Server configuration
    server: {
        port: process.env.GATEWAY_PORT || 3001,
        host: process.env.GATEWAY_HOST || '0.0.0.0',
        cors: {
            origin: process.env.FRONTEND_URL || 'http://localhost:3000',
            credentials: true
        }
    },

    // WhatsApp configuration
    whatsapp: {
        // Session storage path
        sessionPath: process.env.SESSION_PATH || './sessions',
        
        // Browser configuration for Baileys
        browser: {
            name: 'SaaS AI WhatsApp',
            version: '1.0.0'
        },
        
        // Connection timeout in milliseconds
        connectionTimeout: parseInt(process.env.CONNECTION_TIMEOUT) || 60000,
        
        // QR code timeout in milliseconds
        qrTimeout: parseInt(process.env.QR_TIMEOUT) || 120000,
        
        // Maximum retry attempts for connection
        maxRetries: parseInt(process.env.MAX_RETRIES) || 3,
        
        // Reconnection delay in milliseconds
        reconnectDelay: parseInt(process.env.RECONNECT_DELAY) || 5000
    },

    // Redis configuration for session management
    redis: {
        host: process.env.REDIS_HOST || 'localhost',
        port: parseInt(process.env.REDIS_PORT) || 6379,
        password: process.env.REDIS_PASSWORD || null,
        db: parseInt(process.env.REDIS_DB) || 0,
        keyPrefix: process.env.REDIS_KEY_PREFIX || 'whatsapp:',
        ttl: parseInt(process.env.REDIS_TTL) || 86400 // 24 hours
    },

    // Backend API configuration
    backend: {
        url: process.env.BACKEND_URL || 'http://localhost:8000',
        apiKey: process.env.BACKEND_API_KEY || null,
        timeout: parseInt(process.env.BACKEND_TIMEOUT) || 30000
    },

    // Logging configuration
    logging: {
        level: process.env.LOG_LEVEL || 'info',
        format: process.env.LOG_FORMAT || 'combined',
        file: {
            enabled: process.env.LOG_FILE_ENABLED === 'true',
            path: process.env.LOG_FILE_PATH || './logs/gateway.log',
            maxSize: process.env.LOG_MAX_SIZE || '10m',
            maxFiles: parseInt(process.env.LOG_MAX_FILES) || 5
        }
    },

    // File upload configuration
    upload: {
        maxSize: parseInt(process.env.UPLOAD_MAX_SIZE) || 50 * 1024 * 1024, // 50MB
        allowedTypes: {
            image: ['image/jpeg', 'image/png', 'image/gif', 'image/webp'],
            video: ['video/mp4', 'video/avi', 'video/mov', 'video/wmv'],
            audio: ['audio/mp3', 'audio/wav', 'audio/ogg', 'audio/m4a'],
            document: ['application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document']
        },
        tempPath: process.env.UPLOAD_TEMP_PATH || './temp'
    },

    // Rate limiting configuration
    rateLimit: {
        windowMs: parseInt(process.env.RATE_LIMIT_WINDOW) || 15 * 60 * 1000, // 15 minutes
        max: parseInt(process.env.RATE_LIMIT_MAX) || 100, // limit each IP to 100 requests per windowMs
        message: 'Too many requests from this IP, please try again later.'
    },

    // Security configuration
    security: {
        jwtSecret: process.env.JWT_SECRET || 'your-secret-key',
        jwtExpiration: process.env.JWT_EXPIRATION || '24h',
        encryptionKey: process.env.ENCRYPTION_KEY || 'your-encryption-key'
    },

    // Webhook configuration
    webhook: {
        enabled: process.env.WEBHOOK_ENABLED === 'true',
        url: process.env.WEBHOOK_URL || null,
        secret: process.env.WEBHOOK_SECRET || null,
        timeout: parseInt(process.env.WEBHOOK_TIMEOUT) || 10000,
        retries: parseInt(process.env.WEBHOOK_RETRIES) || 3
    },

    // Message queue configuration
    queue: {
        enabled: process.env.QUEUE_ENABLED === 'true',
        provider: process.env.QUEUE_PROVIDER || 'redis', // redis, rabbitmq, etc.
        concurrency: parseInt(process.env.QUEUE_CONCURRENCY) || 5,
        retryAttempts: parseInt(process.env.QUEUE_RETRY_ATTEMPTS) || 3,
        retryDelay: parseInt(process.env.QUEUE_RETRY_DELAY) || 5000
    },

    // Health check configuration
    health: {
        enabled: process.env.HEALTH_CHECK_ENABLED !== 'false',
        interval: parseInt(process.env.HEALTH_CHECK_INTERVAL) || 30000, // 30 seconds
        timeout: parseInt(process.env.HEALTH_CHECK_TIMEOUT) || 5000
    },

    // Development configuration
    development: {
        enabled: process.env.NODE_ENV === 'development',
        debugMode: process.env.DEBUG_MODE === 'true',
        mockMode: process.env.MOCK_MODE === 'true'
    }
};
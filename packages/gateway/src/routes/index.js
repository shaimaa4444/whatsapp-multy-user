/**
 * Main Routes Index
 * Central routing configuration
 */

const express = require('express');
const whatsappRoutes = require('./whatsapp');
const webhookRoutes = require('./webhook');
const healthRoutes = require('./health');
const authRoutes = require('./auth');
const fileRoutes = require('./files');
const analyticsRoutes = require('./analytics');
const logger = require('../utils/logger');
const auth = require('../middleware/auth');
const validation = require('../middleware/validation');
const rateLimiter = require('../middleware/rateLimiter');

const router = express.Router();

/**
 * API Documentation endpoint
 */
router.get('/', (req, res) => {
    res.json({
        success: true,
        message: 'WhatsApp Gateway API',
        version: '1.0.0',
        endpoints: {
            health: '/health',
            auth: '/auth',
            whatsapp: '/whatsapp',
            webhook: '/webhook',
            files: '/files',
            analytics: '/analytics'
        },
        documentation: {
            swagger: '/docs',
            postman: '/postman'
        },
        timestamp: new Date().toISOString()
    });
});

/**
 * Health check routes (no authentication required)
 */
router.use('/health', healthRoutes);

/**
 * Authentication routes
 */
router.use('/auth', 
    rateLimiter.createLimiter('auth', {
        windowMs: 15 * 60 * 1000, // 15 minutes
        max: 10, // 10 attempts per window
        message: 'Too many authentication attempts'
    }),
    authRoutes
);

/**
 * Webhook routes (special authentication)
 */
router.use('/webhook',
    rateLimiter.createLimiter('webhook', {
        windowMs: 1 * 60 * 1000, // 1 minute
        max: 100, // 100 webhooks per minute
        message: 'Webhook rate limit exceeded'
    }),
    webhookRoutes
);

/**
 * Protected routes (require authentication)
 */
router.use('/whatsapp',
    auth.validateApiKey(),
    rateLimiter.createLimiter('whatsapp', {
        windowMs: 1 * 60 * 1000, // 1 minute
        max: 60, // 60 requests per minute
        message: 'WhatsApp API rate limit exceeded'
    }),
    whatsappRoutes
);

router.use('/files',
    auth.validateApiKey(),
    rateLimiter.createLimiter('files', {
        windowMs: 5 * 60 * 1000, // 5 minutes
        max: 50, // 50 file operations per 5 minutes
        message: 'File API rate limit exceeded'
    }),
    fileRoutes
);

router.use('/analytics',
    auth.validateApiKey(),
    rateLimiter.createLimiter('analytics', {
        windowMs: 5 * 60 * 1000, // 5 minutes
        max: 30, // 30 analytics requests per 5 minutes
        message: 'Analytics API rate limit exceeded'
    }),
    analyticsRoutes
);

/**
 * API versioning middleware
 */
router.use('/v1', router);

/**
 * Request logging middleware
 */
router.use((req, res, next) => {
    const startTime = Date.now();
    
    // Override res.end to log response time
    const originalEnd = res.end;
    res.end = function(chunk, encoding) {
        const duration = Date.now() - startTime;
        
        logger.info('API Request:', {
            method: req.method,
            url: req.url,
            statusCode: res.statusCode,
            duration: `${duration}ms`,
            ip: req.ip,
            userAgent: req.get('User-Agent'),
            requestId: req.requestId,
            userId: req.user?.id
        });
        
        originalEnd.call(this, chunk, encoding);
    };
    
    next();
});

/**
 * Global error handling for routes
 */
router.use((err, req, res, next) => {
    logger.error('Route error:', {
        error: err.message,
        stack: err.stack,
        url: req.url,
        method: req.method,
        requestId: req.requestId
    });
    
    next(err);
});

module.exports = router;
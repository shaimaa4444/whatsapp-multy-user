/**
 * AI Services API Routes
 * Main router for all AI service endpoints
 */

const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const compression = require('compression');
const rateLimit = require('express-rate-limit');
const { body, query, param, validationResult } = require('express-validator');

// Import route modules
const llmRoutes = require('./llm');
const ragRoutes = require('./rag');
const ocrRoutes = require('./ocr');
const vectorRoutes = require('./vector');
const processorRoutes = require('./processor');
const analyticsRoutes = require('./analytics');

const router = express.Router();

// Middleware
router.use(helmet());
router.use(cors({
    origin: process.env.ALLOWED_ORIGINS?.split(',') || ['http://localhost:3000'],
    credentials: true
}));
router.use(compression());
router.use(express.json({ limit: '50mb' }));
router.use(express.urlencoded({ extended: true, limit: '50mb' }));

// Rate limiting
const limiter = rateLimit({
    windowMs: 15 * 60 * 1000, // 15 minutes
    max: 1000, // limit each IP to 1000 requests per windowMs
    message: {
        error: 'Too many requests from this IP, please try again later.',
        code: 'RATE_LIMIT_EXCEEDED'
    },
    standardHeaders: true,
    legacyHeaders: false
});

router.use(limiter);

// Request logging middleware
router.use((req, res, next) => {
    const startTime = Date.now();
    
    res.on('finish', () => {
        const duration = Date.now() - startTime;
        console.log(`${req.method} ${req.originalUrl} - ${res.statusCode} - ${duration}ms`);
    });
    
    next();
});

// Validation error handler
const handleValidationErrors = (req, res, next) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
        return res.status(400).json({
            success: false,
            error: 'Validation failed',
            details: errors.array()
        });
    }
    next();
};

// Health check endpoint
router.get('/health', async (req, res) => {
    try {
        const services = req.app.locals.services || {};
        
        const health = {
            status: 'healthy',
            timestamp: new Date().toISOString(),
            uptime: process.uptime(),
            memory: process.memoryUsage(),
            services: {
                llm: services.llmService?.isHealthy() || false,
                rag: services.ragService?.isHealthy() || false,
                ocr: services.ocrService?.isHealthy() || false,
                vectorDB: services.vectorDBService?.isHealthy() || false,
                processor: services.processorService?.isHealthy() || false
            }
        };
        
        // Check if any critical services are down
        const criticalServices = ['llm', 'vectorDB'];
        const unhealthyServices = criticalServices.filter(service => !health.services[service]);
        
        if (unhealthyServices.length > 0) {
            health.status = 'degraded';
            health.unhealthyServices = unhealthyServices;
        }
        
        const statusCode = health.status === 'healthy' ? 200 : 503;
        res.status(statusCode).json(health);
        
    } catch (error) {
        res.status(500).json({
            status: 'unhealthy',
            error: error.message,
            timestamp: new Date().toISOString()
        });
    }
});

// Metrics endpoint
router.get('/metrics', async (req, res) => {
    try {
        const services = req.app.locals.services || {};
        
        const metrics = {
            timestamp: new Date().toISOString(),
            uptime: process.uptime(),
            memory: process.memoryUsage(),
            cpu: process.cpuUsage(),
            services: {}
        };
        
        // Collect metrics from each service
        if (services.llmService?.getMetrics) {
            metrics.services.llm = await services.llmService.getMetrics();
        }
        
        if (services.ragService?.getMetrics) {
            metrics.services.rag = await services.ragService.getMetrics();
        }
        
        if (services.ocrService?.getMetrics) {
            metrics.services.ocr = await services.ocrService.getMetrics();
        }
        
        if (services.vectorDBService?.getMetrics) {
            metrics.services.vectorDB = await services.vectorDBService.getMetrics();
        }
        
        if (services.processorService?.getMetrics) {
            metrics.services.processor = await services.processorService.getMetrics();
        }
        
        res.json({
            success: true,
            data: metrics
        });
        
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

// Service status endpoint
router.get('/status', async (req, res) => {
    try {
        const services = req.app.locals.services || {};
        
        const status = {
            timestamp: new Date().toISOString(),
            version: process.env.npm_package_version || '1.0.0',
            environment: process.env.NODE_ENV || 'development',
            services: {
                llm: {
                    available: !!services.llmService,
                    healthy: services.llmService?.isHealthy() || false,
                    provider: services.llmService?.provider || 'unknown'
                },
                rag: {
                    available: !!services.ragService,
                    healthy: services.ragService?.isHealthy() || false
                },
                ocr: {
                    available: !!services.ocrService,
                    healthy: services.ocrService?.isHealthy() || false,
                    provider: services.ocrService?.provider || 'unknown'
                },
                vectorDB: {
                    available: !!services.vectorDBService,
                    healthy: services.vectorDBService?.isHealthy() || false,
                    provider: services.vectorDBService?.provider || 'unknown'
                },
                processor: {
                    available: !!services.processorService,
                    healthy: services.processorService?.isHealthy() || false
                },
                analytics: {
                    available: !!services.analyticsService,
                    healthy: services.analyticsService?.isHealthy() || false
                }
            }
        };
        
        res.json({
            success: true,
            data: status
        });
        
    } catch (error) {
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

// API Info endpoint
router.get('/info', (req, res) => {
    res.json({
        success: true,
        data: {
            name: 'AI Services API',
            version: process.env.npm_package_version || '1.0.0',
            description: 'AI Services for SaaS WhatsApp Platform',
            endpoints: {
                llm: '/api/llm',
                rag: '/api/rag',
                ocr: '/api/ocr',
                vector: '/api/vector',
                processor: '/api/processor',
                analytics: '/api/analytics'
            },
            documentation: '/api/docs',
            health: '/api/health',
            metrics: '/api/metrics',
            status: '/api/status'
        }
    });
});

// Authentication middleware (placeholder)
const authenticate = async (req, res, next) => {
    try {
        const authHeader = req.headers.authorization;
        
        if (!authHeader) {
            return res.status(401).json({
                success: false,
                error: 'Authorization header required'
            });
        }
        
        const token = authHeader.split(' ')[1];
        
        if (!token) {
            return res.status(401).json({
                success: false,
                error: 'Bearer token required'
            });
        }
        
        // TODO: Implement actual token validation
        // For now, accept any token that starts with 'ai-'
        if (!token.startsWith('ai-')) {
            return res.status(401).json({
                success: false,
                error: 'Invalid token format'
            });
        }
        
        // Add user info to request
        req.user = {
            id: 'user-123',
            email: 'user@example.com',
            role: 'user'
        };
        
        next();
        
    } catch (error) {
        res.status(401).json({
            success: false,
            error: 'Authentication failed'
        });
    }
};

// Apply authentication to protected routes
router.use('/llm', authenticate);
router.use('/rag', authenticate);
router.use('/ocr', authenticate);
router.use('/vector', authenticate);
router.use('/processor', authenticate);
router.use('/analytics', authenticate);

// Mount route modules
router.use('/llm', llmRoutes);
router.use('/rag', ragRoutes);
router.use('/ocr', ocrRoutes);
router.use('/vector', vectorRoutes);
router.use('/processor', processorRoutes);
router.use('/analytics', analyticsRoutes);

// 404 handler
router.use('*', (req, res) => {
    res.status(404).json({
        success: false,
        error: 'Endpoint not found',
        path: req.originalUrl,
        method: req.method
    });
});

// Error handler
router.use((error, req, res, next) => {
    console.error('API Error:', error);
    
    // Handle specific error types
    if (error.name === 'ValidationError') {
        return res.status(400).json({
            success: false,
            error: 'Validation error',
            details: error.message
        });
    }
    
    if (error.name === 'UnauthorizedError') {
        return res.status(401).json({
            success: false,
            error: 'Unauthorized'
        });
    }
    
    if (error.code === 'LIMIT_FILE_SIZE') {
        return res.status(413).json({
            success: false,
            error: 'File too large'
        });
    }
    
    // Default error response
    res.status(error.status || 500).json({
        success: false,
        error: error.message || 'Internal server error',
        ...(process.env.NODE_ENV === 'development' && { stack: error.stack })
    });
});

module.exports = router;
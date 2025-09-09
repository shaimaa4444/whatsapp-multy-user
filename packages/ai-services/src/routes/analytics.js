/**
 * Analytics API Routes
 * Handles analytics data collection and reporting for AI services
 */

const express = require('express');
const { body, query, param, validationResult } = require('express-validator');

const router = express.Router();

// Validation middleware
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

// Get analytics service from app locals
const getAnalyticsService = (req) => {
    const service = req.app.locals.services?.analyticsService;
    if (!service) {
        throw new Error('Analytics Service not available');
    }
    return service;
};

// Overview analytics endpoint
router.get('/overview',
    [
        query('period')
            .optional()
            .isIn(['hour', 'day', 'week', 'month', 'year'])
            .withMessage('Period must be hour, day, week, month, or year'),
        query('start_date')
            .optional()
            .isISO8601()
            .withMessage('Start date must be a valid ISO 8601 date'),
        query('end_date')
            .optional()
            .isISO8601()
            .withMessage('End date must be a valid ISO 8601 date')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const analyticsService = getAnalyticsService(req);
            
            const {
                period = 'day',
                start_date,
                end_date
            } = req.query;
            
            const overview = await analyticsService.getOverview({
                period,
                startDate: start_date,
                endDate: end_date,
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: overview
            });
            
        } catch (error) {
            console.error('Get overview analytics error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// LLM usage analytics endpoint
router.get('/llm',
    [
        query('period')
            .optional()
            .isIn(['hour', 'day', 'week', 'month'])
            .withMessage('Period must be hour, day, week, or month'),
        query('provider')
            .optional()
            .isIn(['openai', 'anthropic', 'google', 'all'])
            .withMessage('Provider must be openai, anthropic, google, or all'),
        query('model')
            .optional()
            .isString()
            .withMessage('Model must be a string'),
        query('start_date')
            .optional()
            .isISO8601()
            .withMessage('Start date must be a valid ISO 8601 date'),
        query('end_date')
            .optional()
            .isISO8601()
            .withMessage('End date must be a valid ISO 8601 date')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const analyticsService = getAnalyticsService(req);
            
            const {
                period = 'day',
                provider = 'all',
                model,
                start_date,
                end_date
            } = req.query;
            
            const llmAnalytics = await analyticsService.getLLMAnalytics({
                period,
                provider,
                model,
                startDate: start_date,
                endDate: end_date,
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: llmAnalytics
            });
            
        } catch (error) {
            console.error('Get LLM analytics error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// RAG analytics endpoint
router.get('/rag',
    [
        query('period')
            .optional()
            .isIn(['hour', 'day', 'week', 'month'])
            .withMessage('Period must be hour, day, week, or month'),
        query('collection')
            .optional()
            .isString()
            .withMessage('Collection must be a string'),
        query('start_date')
            .optional()
            .isISO8601()
            .withMessage('Start date must be a valid ISO 8601 date'),
        query('end_date')
            .optional()
            .isISO8601()
            .withMessage('End date must be a valid ISO 8601 date')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const analyticsService = getAnalyticsService(req);
            
            const {
                period = 'day',
                collection,
                start_date,
                end_date
            } = req.query;
            
            const ragAnalytics = await analyticsService.getRAGAnalytics({
                period,
                collection,
                startDate: start_date,
                endDate: end_date,
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: ragAnalytics
            });
            
        } catch (error) {
            console.error('Get RAG analytics error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// OCR analytics endpoint
router.get('/ocr',
    [
        query('period')
            .optional()
            .isIn(['hour', 'day', 'week', 'month'])
            .withMessage('Period must be hour, day, week, or month'),
        query('provider')
            .optional()
            .isIn(['tesseract', 'google', 'azure', 'aws', 'all'])
            .withMessage('Provider must be tesseract, google, azure, aws, or all'),
        query('language')
            .optional()
            .isString()
            .withMessage('Language must be a string'),
        query('start_date')
            .optional()
            .isISO8601()
            .withMessage('Start date must be a valid ISO 8601 date'),
        query('end_date')
            .optional()
            .isISO8601()
            .withMessage('End date must be a valid ISO 8601 date')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const analyticsService = getAnalyticsService(req);
            
            const {
                period = 'day',
                provider = 'all',
                language,
                start_date,
                end_date
            } = req.query;
            
            const ocrAnalytics = await analyticsService.getOCRAnalytics({
                period,
                provider,
                language,
                startDate: start_date,
                endDate: end_date,
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: ocrAnalytics
            });
            
        } catch (error) {
            console.error('Get OCR analytics error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Vector DB analytics endpoint
router.get('/vector-db',
    [
        query('period')
            .optional()
            .isIn(['hour', 'day', 'week', 'month'])
            .withMessage('Period must be hour, day, week, or month'),
        query('provider')
            .optional()
            .isIn(['chroma', 'pinecone', 'weaviate', 'faiss', 'all'])
            .withMessage('Provider must be chroma, pinecone, weaviate, faiss, or all'),
        query('collection')
            .optional()
            .isString()
            .withMessage('Collection must be a string'),
        query('start_date')
            .optional()
            .isISO8601()
            .withMessage('Start date must be a valid ISO 8601 date'),
        query('end_date')
            .optional()
            .isISO8601()
            .withMessage('End date must be a valid ISO 8601 date')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const analyticsService = getAnalyticsService(req);
            
            const {
                period = 'day',
                provider = 'all',
                collection,
                start_date,
                end_date
            } = req.query;
            
            const vectorAnalytics = await analyticsService.getVectorDBAnalytics({
                period,
                provider,
                collection,
                startDate: start_date,
                endDate: end_date,
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: vectorAnalytics
            });
            
        } catch (error) {
            console.error('Get Vector DB analytics error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Processing analytics endpoint
router.get('/processing',
    [
        query('period')
            .optional()
            .isIn(['hour', 'day', 'week', 'month'])
            .withMessage('Period must be hour, day, week, or month'),
        query('type')
            .optional()
            .isIn(['text', 'image', 'audio', 'document', 'ai_analysis', 'vector_operations', 'all'])
            .withMessage('Invalid processing type'),
        query('status')
            .optional()
            .isIn(['completed', 'failed', 'cancelled', 'all'])
            .withMessage('Status must be completed, failed, cancelled, or all'),
        query('start_date')
            .optional()
            .isISO8601()
            .withMessage('Start date must be a valid ISO 8601 date'),
        query('end_date')
            .optional()
            .isISO8601()
            .withMessage('End date must be a valid ISO 8601 date')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const analyticsService = getAnalyticsService(req);
            
            const {
                period = 'day',
                type = 'all',
                status = 'all',
                start_date,
                end_date
            } = req.query;
            
            const processingAnalytics = await analyticsService.getProcessingAnalytics({
                period,
                type,
                status,
                startDate: start_date,
                endDate: end_date,
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: processingAnalytics
            });
            
        } catch (error) {
            console.error('Get processing analytics error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Performance analytics endpoint
router.get('/performance',
    [
        query('period')
            .optional()
            .isIn(['hour', 'day', 'week', 'month'])
            .withMessage('Period must be hour, day, week, or month'),
        query('service')
            .optional()
            .isIn(['llm', 'rag', 'ocr', 'vector-db', 'processor', 'all'])
            .withMessage('Service must be llm, rag, ocr, vector-db, processor, or all'),
        query('metric')
            .optional()
            .isIn(['response_time', 'throughput', 'error_rate', 'success_rate', 'all'])
            .withMessage('Metric must be response_time, throughput, error_rate, success_rate, or all'),
        query('start_date')
            .optional()
            .isISO8601()
            .withMessage('Start date must be a valid ISO 8601 date'),
        query('end_date')
            .optional()
            .isISO8601()
            .withMessage('End date must be a valid ISO 8601 date')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const analyticsService = getAnalyticsService(req);
            
            const {
                period = 'day',
                service = 'all',
                metric = 'all',
                start_date,
                end_date
            } = req.query;
            
            const performanceAnalytics = await analyticsService.getPerformanceAnalytics({
                period,
                service,
                metric,
                startDate: start_date,
                endDate: end_date,
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: performanceAnalytics
            });
            
        } catch (error) {
            console.error('Get performance analytics error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Cost analytics endpoint
router.get('/costs',
    [
        query('period')
            .optional()
            .isIn(['hour', 'day', 'week', 'month'])
            .withMessage('Period must be hour, day, week, or month'),
        query('service')
            .optional()
            .isIn(['llm', 'rag', 'ocr', 'vector-db', 'processor', 'all'])
            .withMessage('Service must be llm, rag, ocr, vector-db, processor, or all'),
        query('provider')
            .optional()
            .isString()
            .withMessage('Provider must be a string'),
        query('start_date')
            .optional()
            .isISO8601()
            .withMessage('Start date must be a valid ISO 8601 date'),
        query('end_date')
            .optional()
            .isISO8601()
            .withMessage('End date must be a valid ISO 8601 date')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const analyticsService = getAnalyticsService(req);
            
            const {
                period = 'day',
                service = 'all',
                provider,
                start_date,
                end_date
            } = req.query;
            
            const costAnalytics = await analyticsService.getCostAnalytics({
                period,
                service,
                provider,
                startDate: start_date,
                endDate: end_date,
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: costAnalytics
            });
            
        } catch (error) {
            console.error('Get cost analytics error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Usage analytics endpoint
router.get('/usage',
    [
        query('period')
            .optional()
            .isIn(['hour', 'day', 'week', 'month'])
            .withMessage('Period must be hour, day, week, or month'),
        query('service')
            .optional()
            .isIn(['llm', 'rag', 'ocr', 'vector-db', 'processor', 'all'])
            .withMessage('Service must be llm, rag, ocr, vector-db, processor, or all'),
        query('user_id')
            .optional()
            .isString()
            .withMessage('User ID must be a string'),
        query('start_date')
            .optional()
            .isISO8601()
            .withMessage('Start date must be a valid ISO 8601 date'),
        query('end_date')
            .optional()
            .isISO8601()
            .withMessage('End date must be a valid ISO 8601 date')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const analyticsService = getAnalyticsService(req);
            
            const {
                period = 'day',
                service = 'all',
                user_id,
                start_date,
                end_date
            } = req.query;
            
            const usageAnalytics = await analyticsService.getUsageAnalytics({
                period,
                service,
                userId: user_id || req.user?.id,
                startDate: start_date,
                endDate: end_date
            });
            
            res.json({
                success: true,
                data: usageAnalytics
            });
            
        } catch (error) {
            console.error('Get usage analytics error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Track custom event endpoint
router.post('/events',
    [
        body('event_name')
            .isString()
            .isLength({ min: 1, max: 100 })
            .withMessage('Event name must be a string between 1 and 100 characters'),
        body('event_data')
            .optional()
            .isObject()
            .withMessage('Event data must be an object'),
        body('user_id')
            .optional()
            .isString()
            .withMessage('User ID must be a string'),
        body('session_id')
            .optional()
            .isString()
            .withMessage('Session ID must be a string'),
        body('metadata')
            .optional()
            .isObject()
            .withMessage('Metadata must be an object')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const analyticsService = getAnalyticsService(req);
            
            const {
                event_name,
                event_data = {},
                user_id,
                session_id,
                metadata = {}
            } = req.body;
            
            const event = await analyticsService.trackEvent({
                eventName: event_name,
                eventData: event_data,
                userId: user_id || req.user?.id,
                sessionId: session_id,
                metadata: {
                    ...metadata,
                    ip_address: req.ip,
                    user_agent: req.get('User-Agent'),
                    timestamp: new Date().toISOString()
                }
            });
            
            res.status(201).json({
                success: true,
                data: {
                    event_id: event.id,
                    message: 'Event tracked successfully'
                }
            });
            
        } catch (error) {
            console.error('Track event error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Export analytics data endpoint
router.get('/export',
    [
        query('type')
            .isIn(['overview', 'llm', 'rag', 'ocr', 'vector-db', 'processing', 'performance', 'costs', 'usage'])
            .withMessage('Invalid export type'),
        query('format')
            .optional()
            .isIn(['json', 'csv', 'xlsx'])
            .withMessage('Format must be json, csv, or xlsx'),
        query('period')
            .optional()
            .isIn(['hour', 'day', 'week', 'month'])
            .withMessage('Period must be hour, day, week, or month'),
        query('start_date')
            .optional()
            .isISO8601()
            .withMessage('Start date must be a valid ISO 8601 date'),
        query('end_date')
            .optional()
            .isISO8601()
            .withMessage('End date must be a valid ISO 8601 date')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const analyticsService = getAnalyticsService(req);
            
            const {
                type,
                format = 'json',
                period = 'day',
                start_date,
                end_date
            } = req.query;
            
            const exportData = await analyticsService.exportData({
                type,
                format,
                period,
                startDate: start_date,
                endDate: end_date,
                userId: req.user?.id
            });
            
            // Set appropriate headers based on format
            if (format === 'csv') {
                res.setHeader('Content-Type', 'text/csv');
                res.setHeader('Content-Disposition', `attachment; filename="analytics_${type}_${Date.now()}.csv"`);
            } else if (format === 'xlsx') {
                res.setHeader('Content-Type', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet');
                res.setHeader('Content-Disposition', `attachment; filename="analytics_${type}_${Date.now()}.xlsx"`);
            } else {
                res.setHeader('Content-Type', 'application/json');
            }
            
            res.send(exportData);
            
        } catch (error) {
            console.error('Export analytics error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Real-time analytics endpoint (WebSocket or Server-Sent Events)
router.get('/realtime',
    [
        query('services')
            .optional()
            .isString()
            .withMessage('Services must be a comma-separated string'),
        query('metrics')
            .optional()
            .isString()
            .withMessage('Metrics must be a comma-separated string')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const analyticsService = getAnalyticsService(req);
            
            const {
                services = 'all',
                metrics = 'all'
            } = req.query;
            
            // Set headers for Server-Sent Events
            res.writeHead(200, {
                'Content-Type': 'text/event-stream',
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
                'Access-Control-Allow-Origin': '*',
                'Access-Control-Allow-Headers': 'Cache-Control'
            });
            
            // Send initial connection message
            res.write('data: {"type": "connected", "message": "Real-time analytics stream started"}\n\n');
            
            // Set up real-time data streaming
            const streamId = await analyticsService.startRealtimeStream({
                services: services.split(','),
                metrics: metrics.split(','),
                userId: req.user?.id,
                onData: (data) => {
                    res.write(`data: ${JSON.stringify(data)}\n\n`);
                },
                onError: (error) => {
                    res.write(`data: {"type": "error", "message": "${error.message}"}\n\n`);
                }
            });
            
            // Handle client disconnect
            req.on('close', async () => {
                await analyticsService.stopRealtimeStream(streamId);
            });
            
        } catch (error) {
            console.error('Real-time analytics error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Get analytics dashboard configuration
router.get('/dashboard/config', async (req, res) => {
    try {
        const analyticsService = getAnalyticsService(req);
        
        const config = await analyticsService.getDashboardConfig({
            userId: req.user?.id
        });
        
        res.json({
            success: true,
            data: config
        });
        
    } catch (error) {
        console.error('Get dashboard config error:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

// Update analytics dashboard configuration
router.put('/dashboard/config',
    [
        body('widgets')
            .isArray()
            .withMessage('Widgets must be an array'),
        body('layout')
            .optional()
            .isObject()
            .withMessage('Layout must be an object'),
        body('preferences')
            .optional()
            .isObject()
            .withMessage('Preferences must be an object')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const analyticsService = getAnalyticsService(req);
            
            const {
                widgets,
                layout = {},
                preferences = {}
            } = req.body;
            
            const config = await analyticsService.updateDashboardConfig({
                userId: req.user?.id,
                widgets,
                layout,
                preferences
            });
            
            res.json({
                success: true,
                data: config
            });
            
        } catch (error) {
            console.error('Update dashboard config error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

module.exports = router;
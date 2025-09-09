/**
 * Analytics Routes
 * Routes for analytics and reporting
 */

const express = require('express');
const validation = require('../middleware/validation');
const auth = require('../middleware/auth');
const errorHandler = require('../middleware/errorHandler');
const logger = require('../utils/logger');
const Helpers = require('../utils/helpers');

const router = express.Router();

/**
 * @route GET /analytics/overview
 * @desc Get analytics overview
 * @access Private
 */
router.get('/overview',
    auth.checkPermissions(['analytics:read']),
    validation.validateQuery({
        period: {
            type: 'string',
            enum: ['today', 'yesterday', '7days', '30days', '90days', 'custom'],
            default: '7days'
        },
        startDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        },
        endDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { period, startDate, endDate } = req.validatedQuery;
        
        // Calculate date range
        const dateRange = calculateDateRange(period, startDate, endDate);
        
        // Get analytics data
        const analytics = await getAnalyticsOverview(userId, dateRange);
        
        res.json({
            success: true,
            data: analytics,
            period: {
                type: period,
                startDate: dateRange.startDate,
                endDate: dateRange.endDate
            },
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route GET /analytics/messages
 * @desc Get message analytics
 * @access Private
 */
router.get('/messages',
    auth.checkPermissions(['analytics:read']),
    validation.validateQuery({
        period: {
            type: 'string',
            enum: ['today', 'yesterday', '7days', '30days', '90days', 'custom'],
            default: '7days'
        },
        startDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        },
        endDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        },
        groupBy: {
            type: 'string',
            enum: ['hour', 'day', 'week', 'month'],
            default: 'day'
        },
        type: {
            type: 'string',
            enum: ['sent', 'received', 'delivered', 'read', 'failed'],
            required: false
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { period, startDate, endDate, groupBy, type } = req.validatedQuery;
        
        const dateRange = calculateDateRange(period, startDate, endDate);
        const messageAnalytics = await getMessageAnalytics(userId, dateRange, groupBy, type);
        
        res.json({
            success: true,
            data: messageAnalytics,
            period: {
                type: period,
                startDate: dateRange.startDate,
                endDate: dateRange.endDate,
                groupBy
            },
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route GET /analytics/conversations
 * @desc Get conversation analytics
 * @access Private
 */
router.get('/conversations',
    auth.checkPermissions(['analytics:read']),
    validation.validateQuery({
        period: {
            type: 'string',
            enum: ['today', 'yesterday', '7days', '30days', '90days', 'custom'],
            default: '7days'
        },
        startDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        },
        endDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        },
        groupBy: {
            type: 'string',
            enum: ['hour', 'day', 'week', 'month'],
            default: 'day'
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { period, startDate, endDate, groupBy } = req.validatedQuery;
        
        const dateRange = calculateDateRange(period, startDate, endDate);
        const conversationAnalytics = await getConversationAnalytics(userId, dateRange, groupBy);
        
        res.json({
            success: true,
            data: conversationAnalytics,
            period: {
                type: period,
                startDate: dateRange.startDate,
                endDate: dateRange.endDate,
                groupBy
            },
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route GET /analytics/performance
 * @desc Get performance analytics
 * @access Private
 */
router.get('/performance',
    auth.checkPermissions(['analytics:read']),
    validation.validateQuery({
        period: {
            type: 'string',
            enum: ['today', 'yesterday', '7days', '30days', '90days', 'custom'],
            default: '7days'
        },
        startDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        },
        endDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        },
        metric: {
            type: 'string',
            enum: ['response_time', 'delivery_rate', 'error_rate', 'uptime'],
            required: false
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { period, startDate, endDate, metric } = req.validatedQuery;
        
        const dateRange = calculateDateRange(period, startDate, endDate);
        const performanceAnalytics = await getPerformanceAnalytics(userId, dateRange, metric);
        
        res.json({
            success: true,
            data: performanceAnalytics,
            period: {
                type: period,
                startDate: dateRange.startDate,
                endDate: dateRange.endDate
            },
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route GET /analytics/ai
 * @desc Get AI analytics
 * @access Private
 */
router.get('/ai',
    auth.checkPermissions(['analytics:read']),
    auth.checkSubscription(['premium', 'enterprise']),
    validation.validateQuery({
        period: {
            type: 'string',
            enum: ['today', 'yesterday', '7days', '30days', '90days', 'custom'],
            default: '7days'
        },
        startDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        },
        endDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        },
        model: {
            type: 'string',
            required: false
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { period, startDate, endDate, model } = req.validatedQuery;
        
        const dateRange = calculateDateRange(period, startDate, endDate);
        const aiAnalytics = await getAIAnalytics(userId, dateRange, model);
        
        res.json({
            success: true,
            data: aiAnalytics,
            period: {
                type: period,
                startDate: dateRange.startDate,
                endDate: dateRange.endDate
            },
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route GET /analytics/usage
 * @desc Get usage analytics
 * @access Private
 */
router.get('/usage',
    auth.checkPermissions(['analytics:read']),
    validation.validateQuery({
        period: {
            type: 'string',
            enum: ['today', 'yesterday', '7days', '30days', '90days', 'custom'],
            default: '30days'
        },
        startDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        },
        endDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { period, startDate, endDate } = req.validatedQuery;
        
        const dateRange = calculateDateRange(period, startDate, endDate);
        const usageAnalytics = await getUsageAnalytics(userId, dateRange);
        
        res.json({
            success: true,
            data: usageAnalytics,
            period: {
                type: period,
                startDate: dateRange.startDate,
                endDate: dateRange.endDate
            },
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route GET /analytics/export
 * @desc Export analytics data
 * @access Private
 */
router.get('/export',
    auth.checkPermissions(['analytics:export']),
    validation.validateQuery({
        type: {
            type: 'string',
            enum: ['overview', 'messages', 'conversations', 'performance', 'ai', 'usage'],
            required: true
        },
        format: {
            type: 'string',
            enum: ['csv', 'json', 'xlsx'],
            default: 'csv'
        },
        period: {
            type: 'string',
            enum: ['today', 'yesterday', '7days', '30days', '90days', 'custom'],
            default: '30days'
        },
        startDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        },
        endDate: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}$/
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { type, format, period, startDate, endDate } = req.validatedQuery;
        
        const dateRange = calculateDateRange(period, startDate, endDate);
        
        // Get data based on type
        let data;
        switch (type) {
            case 'overview':
                data = await getAnalyticsOverview(userId, dateRange);
                break;
            case 'messages':
                data = await getMessageAnalytics(userId, dateRange, 'day');
                break;
            case 'conversations':
                data = await getConversationAnalytics(userId, dateRange, 'day');
                break;
            case 'performance':
                data = await getPerformanceAnalytics(userId, dateRange);
                break;
            case 'ai':
                data = await getAIAnalytics(userId, dateRange);
                break;
            case 'usage':
                data = await getUsageAnalytics(userId, dateRange);
                break;
            default:
                throw errorHandler.validationError('Invalid export type');
        }
        
        // Export data in requested format
        const exportResult = await exportData(data, format, type);
        
        // Set appropriate headers
        const filename = `${type}_analytics_${dateRange.startDate}_${dateRange.endDate}.${format}`;
        res.setHeader('Content-Type', getContentType(format));
        res.setHeader('Content-Disposition', `attachment; filename="${filename}"`);
        
        if (format === 'json') {
            res.json(exportResult);
        } else {
            res.send(exportResult);
        }
        
        logger.info('Analytics data exported', {
            userId,
            type,
            format,
            period: dateRange
        });
    })
);

/**
 * @route POST /analytics/events
 * @desc Track custom analytics events
 * @access Private
 */
router.post('/events',
    auth.checkPermissions(['analytics:write']),
    validation.validateBody({
        event: {
            type: 'string',
            required: true,
            maxLength: 100
        },
        properties: {
            type: 'object',
            required: false
        },
        value: {
            type: 'number',
            required: false
        },
        timestamp: {
            type: 'string',
            required: false,
            pattern: /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{3})?Z$/
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { event, properties = {}, value, timestamp } = req.validatedBody;
        
        const eventData = {
            userId,
            event,
            properties,
            value,
            timestamp: timestamp || new Date().toISOString(),
            ip: req.ip,
            userAgent: req.get('User-Agent')
        };
        
        // Store event (implement based on your analytics storage)
        await trackAnalyticsEvent(eventData);
        
        logger.info('Analytics event tracked', {
            userId,
            event,
            value
        });
        
        res.json({
            success: true,
            message: 'Event tracked successfully',
            timestamp: eventData.timestamp
        });
    })
);

/**
 * Calculate date range based on period
 */
function calculateDateRange(period, startDate, endDate) {
    const now = new Date();
    let start, end;
    
    switch (period) {
        case 'today':
            start = new Date(now.getFullYear(), now.getMonth(), now.getDate());
            end = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1);
            break;
        case 'yesterday':
            start = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1);
            end = new Date(now.getFullYear(), now.getMonth(), now.getDate());
            break;
        case '7days':
            start = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
            end = now;
            break;
        case '30days':
            start = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);
            end = now;
            break;
        case '90days':
            start = new Date(now.getTime() - 90 * 24 * 60 * 60 * 1000);
            end = now;
            break;
        case 'custom':
            if (!startDate || !endDate) {
                throw errorHandler.validationError('Start date and end date are required for custom period');
            }
            start = new Date(startDate);
            end = new Date(endDate);
            break;
        default:
            throw errorHandler.validationError('Invalid period');
    }
    
    return {
        startDate: start.toISOString().split('T')[0],
        endDate: end.toISOString().split('T')[0]
    };
}

/**
 * Get analytics overview
 */
async function getAnalyticsOverview(userId, dateRange) {
    // Mock data - implement based on your database
    return {
        totalMessages: 1250,
        sentMessages: 800,
        receivedMessages: 450,
        activeConversations: 45,
        newConversations: 12,
        responseTime: 2.5, // minutes
        deliveryRate: 98.5, // percentage
        aiResponses: 320,
        humanResponses: 480,
        errorRate: 1.2 // percentage
    };
}

/**
 * Get message analytics
 */
async function getMessageAnalytics(userId, dateRange, groupBy, type) {
    // Mock data - implement based on your database
    return {
        timeline: [
            { date: '2024-01-15', sent: 120, received: 80, delivered: 115, read: 110, failed: 5 },
            { date: '2024-01-16', sent: 95, received: 65, delivered: 90, read: 85, failed: 5 },
            { date: '2024-01-17', sent: 140, received: 90, delivered: 135, read: 130, failed: 5 }
        ],
        summary: {
            total: 355,
            sent: 355,
            received: 235,
            delivered: 340,
            read: 325,
            failed: 15
        },
        messageTypes: {
            text: 280,
            image: 45,
            video: 15,
            audio: 10,
            document: 5
        }
    };
}

/**
 * Get conversation analytics
 */
async function getConversationAnalytics(userId, dateRange, groupBy) {
    // Mock data - implement based on your database
    return {
        timeline: [
            { date: '2024-01-15', new: 5, active: 15, closed: 3 },
            { date: '2024-01-16', new: 3, active: 12, closed: 4 },
            { date: '2024-01-17', new: 4, active: 18, closed: 2 }
        ],
        summary: {
            total: 45,
            new: 12,
            active: 45,
            closed: 9
        },
        averageLength: 8.5, // messages per conversation
        averageDuration: 25.3 // minutes
    };
}

/**
 * Get performance analytics
 */
async function getPerformanceAnalytics(userId, dateRange, metric) {
    // Mock data - implement based on your database
    return {
        responseTime: {
            average: 2.5,
            median: 1.8,
            p95: 8.2,
            p99: 15.6
        },
        deliveryRate: 98.5,
        errorRate: 1.2,
        uptime: 99.8,
        throughput: 150 // messages per minute
    };
}

/**
 * Get AI analytics
 */
async function getAIAnalytics(userId, dateRange, model) {
    // Mock data - implement based on your database
    return {
        totalRequests: 320,
        successfulResponses: 312,
        failedResponses: 8,
        averageResponseTime: 1.2, // seconds
        tokensUsed: 45000,
        cost: 12.50, // USD
        models: {
            'gpt-4': { requests: 180, tokens: 25000, cost: 8.50 },
            'gpt-3.5-turbo': { requests: 140, tokens: 20000, cost: 4.00 }
        },
        categories: {
            'customer_support': 120,
            'sales': 80,
            'general': 120
        }
    };
}

/**
 * Get usage analytics
 */
async function getUsageAnalytics(userId, dateRange) {
    // Mock data - implement based on your database
    return {
        apiCalls: 2500,
        bandwidth: 1.2, // GB
        storage: 0.8, // GB
        limits: {
            messages: { used: 1250, limit: 5000 },
            apiCalls: { used: 2500, limit: 10000 },
            storage: { used: 0.8, limit: 5.0 }
        },
        billing: {
            currentPeriod: {
                start: '2024-01-01',
                end: '2024-01-31',
                amount: 29.99
            },
            usage: {
                base: 29.99,
                overages: 0.00,
                total: 29.99
            }
        }
    };
}

/**
 * Export data in specified format
 */
async function exportData(data, format, type) {
    switch (format) {
        case 'json':
            return data;
        case 'csv':
            return convertToCSV(data, type);
        case 'xlsx':
            return convertToXLSX(data, type);
        default:
            throw errorHandler.validationError('Invalid export format');
    }
}

/**
 * Convert data to CSV format
 */
function convertToCSV(data, type) {
    // Simple CSV conversion - implement based on data structure
    const headers = Object.keys(data).join(',');
    const values = Object.values(data).join(',');
    return `${headers}\n${values}`;
}

/**
 * Convert data to XLSX format
 */
function convertToXLSX(data, type) {
    // Implement XLSX conversion using a library like xlsx
    // For now, return JSON string
    return JSON.stringify(data, null, 2);
}

/**
 * Get content type for export format
 */
function getContentType(format) {
    switch (format) {
        case 'json':
            return 'application/json';
        case 'csv':
            return 'text/csv';
        case 'xlsx':
            return 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';
        default:
            return 'application/octet-stream';
    }
}

/**
 * Track analytics event
 */
async function trackAnalyticsEvent(eventData) {
    // Implement event tracking based on your analytics storage
    // This could be a database, analytics service, etc.
    logger.info('Analytics event stored', eventData);
}

module.exports = router;
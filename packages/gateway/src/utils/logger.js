/**
 * Logger Utility
 * Centralized logging system with multiple transports
 */

const winston = require('winston');
const path = require('path');
const fs = require('fs');
const config = require('../../config/config');

// Create logs directory if it doesn't exist
const logsDir = path.join(__dirname, '../../logs');
if (!fs.existsSync(logsDir)) {
    fs.mkdirSync(logsDir, { recursive: true });
}

// Custom format for console output
const consoleFormat = winston.format.combine(
    winston.format.timestamp({ format: 'YYYY-MM-DD HH:mm:ss' }),
    winston.format.colorize(),
    winston.format.printf(({ timestamp, level, message, ...meta }) => {
        let metaStr = '';
        if (Object.keys(meta).length > 0) {
            metaStr = ' ' + JSON.stringify(meta, null, 2);
        }
        return `${timestamp} [${level}]: ${message}${metaStr}`;
    })
);

// Custom format for file output
const fileFormat = winston.format.combine(
    winston.format.timestamp({ format: 'YYYY-MM-DD HH:mm:ss' }),
    winston.format.errors({ stack: true }),
    winston.format.json()
);

// Create transports array
const transports = [];

// Console transport (always enabled in development)
if (config.development.enabled || process.env.NODE_ENV !== 'production') {
    transports.push(
        new winston.transports.Console({
            level: config.logging.level,
            format: consoleFormat,
            handleExceptions: true,
            handleRejections: true
        })
    );
}

// File transports
if (config.logging.file.enabled) {
    // General log file
    transports.push(
        new winston.transports.File({
            filename: path.join(logsDir, 'app.log'),
            level: config.logging.level,
            format: fileFormat,
            maxsize: config.logging.file.maxSize,
            maxFiles: config.logging.file.maxFiles,
            handleExceptions: true,
            handleRejections: true
        })
    );

    // Error log file
    transports.push(
        new winston.transports.File({
            filename: path.join(logsDir, 'error.log'),
            level: 'error',
            format: fileFormat,
            maxsize: config.logging.file.maxSize,
            maxFiles: config.logging.file.maxFiles,
            handleExceptions: true,
            handleRejections: true
        })
    );

    // WhatsApp specific log file
    transports.push(
        new winston.transports.File({
            filename: path.join(logsDir, 'whatsapp.log'),
            level: 'debug',
            format: fileFormat,
            maxsize: config.logging.file.maxSize,
            maxFiles: config.logging.file.maxFiles
        })
    );
}

// Create the logger
const logger = winston.createLogger({
    level: config.logging.level,
    format: fileFormat,
    transports,
    exitOnError: false,
    silent: process.env.NODE_ENV === 'test'
});

// Add request ID to logs
logger.addRequestId = (requestId) => {
    return logger.child({ requestId });
};

// Add user ID to logs
logger.addUserId = (userId) => {
    return logger.child({ userId });
};

// Add session ID to logs
logger.addSessionId = (sessionId) => {
    return logger.child({ sessionId });
};

// WhatsApp specific logger
logger.whatsapp = winston.createLogger({
    level: 'debug',
    format: winston.format.combine(
        winston.format.timestamp(),
        winston.format.label({ label: 'WhatsApp' }),
        winston.format.json()
    ),
    transports: [
        new winston.transports.File({
            filename: path.join(logsDir, 'whatsapp.log'),
            maxsize: config.logging.file.maxSize,
            maxFiles: config.logging.file.maxFiles
        })
    ]
});

// Performance logger
logger.performance = winston.createLogger({
    level: 'info',
    format: winston.format.combine(
        winston.format.timestamp(),
        winston.format.label({ label: 'Performance' }),
        winston.format.json()
    ),
    transports: [
        new winston.transports.File({
            filename: path.join(logsDir, 'performance.log'),
            maxsize: config.logging.file.maxSize,
            maxFiles: config.logging.file.maxFiles
        })
    ]
});

// Security logger
logger.security = winston.createLogger({
    level: 'warn',
    format: winston.format.combine(
        winston.format.timestamp(),
        winston.format.label({ label: 'Security' }),
        winston.format.json()
    ),
    transports: [
        new winston.transports.File({
            filename: path.join(logsDir, 'security.log'),
            maxsize: config.logging.file.maxSize,
            maxFiles: config.logging.file.maxFiles
        })
    ]
});

// Helper methods
logger.logRequest = (req, res, responseTime) => {
    const logData = {
        method: req.method,
        url: req.url,
        userAgent: req.get('User-Agent'),
        ip: req.ip,
        statusCode: res.statusCode,
        responseTime: `${responseTime}ms`,
        contentLength: res.get('Content-Length') || 0
    };

    if (res.statusCode >= 400) {
        logger.warn('HTTP Request', logData);
    } else {
        logger.info('HTTP Request', logData);
    }
};

logger.logWhatsAppEvent = (event, userId, data = {}) => {
    logger.whatsapp.info('WhatsApp Event', {
        event,
        userId,
        timestamp: new Date().toISOString(),
        ...data
    });
};

logger.logPerformance = (operation, duration, metadata = {}) => {
    logger.performance.info('Performance Metric', {
        operation,
        duration: `${duration}ms`,
        timestamp: new Date().toISOString(),
        ...metadata
    });
};

logger.logSecurity = (event, details = {}) => {
    logger.security.warn('Security Event', {
        event,
        timestamp: new Date().toISOString(),
        ...details
    });
};

logger.logError = (error, context = {}) => {
    const errorData = {
        message: error.message,
        stack: error.stack,
        name: error.name,
        timestamp: new Date().toISOString(),
        ...context
    };

    logger.error('Application Error', errorData);
};

// Graceful shutdown
process.on('SIGINT', () => {
    logger.info('Received SIGINT, shutting down gracefully');
    logger.end();
});

process.on('SIGTERM', () => {
    logger.info('Received SIGTERM, shutting down gracefully');
    logger.end();
});

// Handle uncaught exceptions
process.on('uncaughtException', (error) => {
    logger.error('Uncaught Exception', {
        message: error.message,
        stack: error.stack,
        timestamp: new Date().toISOString()
    });
    process.exit(1);
});

// Handle unhandled promise rejections
process.on('unhandledRejection', (reason, promise) => {
    logger.error('Unhandled Promise Rejection', {
        reason: reason?.message || reason,
        stack: reason?.stack,
        promise: promise.toString(),
        timestamp: new Date().toISOString()
    });
});

module.exports = logger;
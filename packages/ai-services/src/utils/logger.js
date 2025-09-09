const winston = require('winston');
const path = require('path');
const config = require('../config/config');

// Custom log format
const logFormat = winston.format.combine(
    winston.format.timestamp({
        format: 'YYYY-MM-DD HH:mm:ss'
    }),
    winston.format.errors({ stack: true }),
    winston.format.json(),
    winston.format.prettyPrint()
);

// Console format for development
const consoleFormat = winston.format.combine(
    winston.format.colorize(),
    winston.format.timestamp({
        format: 'HH:mm:ss'
    }),
    winston.format.printf(({ timestamp, level, message, ...meta }) => {
        let log = `${timestamp} [${level}]: ${message}`;
        
        if (Object.keys(meta).length > 0) {
            log += ` ${JSON.stringify(meta, null, 2)}`;
        }
        
        return log;
    })
);

// Create logs directory if it doesn't exist
const logsDir = path.join(process.cwd(), 'logs');
const fs = require('fs');
if (!fs.existsSync(logsDir)) {
    fs.mkdirSync(logsDir, { recursive: true });
}

// Define log transports
const transports = [];

// Console transport (always enabled in development)
if (process.env.NODE_ENV !== 'production' || config.logging.console) {
    transports.push(
        new winston.transports.Console({
            format: consoleFormat,
            level: config.logging.level || 'info'
        })
    );
}

// File transports
if (config.logging.file) {
    // Combined log file
    transports.push(
        new winston.transports.File({
            filename: path.join(logsDir, 'combined.log'),
            format: logFormat,
            level: config.logging.level || 'info',
            maxsize: 5242880, // 5MB
            maxFiles: 5,
            tailable: true
        })
    );

    // Error log file
    transports.push(
        new winston.transports.File({
            filename: path.join(logsDir, 'error.log'),
            format: logFormat,
            level: 'error',
            maxsize: 5242880, // 5MB
            maxFiles: 5,
            tailable: true
        })
    );

    // Access log file for HTTP requests
    transports.push(
        new winston.transports.File({
            filename: path.join(logsDir, 'access.log'),
            format: logFormat,
            level: 'http',
            maxsize: 5242880, // 5MB
            maxFiles: 5,
            tailable: true
        })
    );
}

// Create logger instance
const logger = winston.createLogger({
    level: config.logging.level || 'info',
    format: logFormat,
    defaultMeta: {
        service: 'ai-services',
        version: process.env.npm_package_version || '1.0.0',
        environment: process.env.NODE_ENV || 'development'
    },
    transports,
    exitOnError: false
});

// Add custom log levels
logger.addColors({
    error: 'red',
    warn: 'yellow',
    info: 'cyan',
    http: 'magenta',
    verbose: 'white',
    debug: 'green',
    silly: 'rainbow'
});

// Custom logging methods
logger.request = (req, res, responseTime) => {
    const logData = {
        method: req.method,
        url: req.originalUrl || req.url,
        status: res.statusCode,
        responseTime: `${responseTime}ms`,
        ip: req.ip || req.connection.remoteAddress,
        userAgent: req.get('User-Agent'),
        contentLength: res.get('Content-Length') || 0
    };

    if (req.user) {
        logData.userId = req.user.id;
    }

    if (req.apiKey) {
        logData.apiKey = req.apiKey.substring(0, 10) + '...';
    }

    const level = res.statusCode >= 400 ? 'warn' : 'http';
    logger.log(level, 'HTTP Request', logData);
};

logger.llm = (operation, data) => {
    logger.info('LLM Operation', {
        operation,
        ...data,
        timestamp: new Date().toISOString()
    });
};

logger.rag = (operation, data) => {
    logger.info('RAG Operation', {
        operation,
        ...data,
        timestamp: new Date().toISOString()
    });
};

logger.ocr = (operation, data) => {
    logger.info('OCR Operation', {
        operation,
        ...data,
        timestamp: new Date().toISOString()
    });
};

logger.vector = (operation, data) => {
    logger.info('Vector DB Operation', {
        operation,
        ...data,
        timestamp: new Date().toISOString()
    });
};

logger.processor = (operation, data) => {
    logger.info('Processor Operation', {
        operation,
        ...data,
        timestamp: new Date().toISOString()
    });
};

logger.analytics = (operation, data) => {
    logger.info('Analytics Operation', {
        operation,
        ...data,
        timestamp: new Date().toISOString()
    });
};

logger.security = (event, data) => {
    logger.warn('Security Event', {
        event,
        ...data,
        timestamp: new Date().toISOString()
    });
};

logger.performance = (operation, metrics) => {
    logger.info('Performance Metrics', {
        operation,
        ...metrics,
        timestamp: new Date().toISOString()
    });
};

logger.cost = (operation, costData) => {
    logger.info('Cost Tracking', {
        operation,
        ...costData,
        timestamp: new Date().toISOString()
    });
};

// Error handling for logger
logger.on('error', (error) => {
    console.error('Logger error:', error);
});

// Graceful shutdown
process.on('SIGINT', () => {
    logger.info('Shutting down logger...');
    logger.end();
});

process.on('SIGTERM', () => {
    logger.info('Shutting down logger...');
    logger.end();
});

// Export logger and utility functions
module.exports = logger;

// Export additional utilities
module.exports.createChildLogger = (service) => {
    return logger.child({ service });
};

module.exports.createRequestLogger = () => {
    return (req, res, next) => {
        const start = Date.now();
        
        res.on('finish', () => {
            const responseTime = Date.now() - start;
            logger.request(req, res, responseTime);
        });
        
        next();
    };
};

module.exports.logLevels = {
    error: 0,
    warn: 1,
    info: 2,
    http: 3,
    verbose: 4,
    debug: 5,
    silly: 6
};

// Stream for Morgan HTTP logger
module.exports.stream = {
    write: (message) => {
        logger.http(message.trim());
    }
};
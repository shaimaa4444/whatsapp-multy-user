/**
 * Error Handler Middleware
 * Centralized error handling and response formatting
 */

const logger = require('../utils/logger');
const config = require('../../config/config');

class ErrorHandler {
    /**
     * Main error handling middleware
     * @param {Error} err - Error object
     * @param {Object} req - Express request object
     * @param {Object} res - Express response object
     * @param {Function} next - Next middleware function
     */
    handle(err, req, res, next) {
        // If response already sent, delegate to default Express error handler
        if (res.headersSent) {
            return next(err);
        }

        // Log the error
        this.logError(err, req);

        // Determine error type and create appropriate response
        const errorResponse = this.createErrorResponse(err, req);

        // Send error response
        res.status(errorResponse.statusCode).json(errorResponse.body);
    }

    /**
     * Create standardized error response
     * @param {Error} err - Error object
     * @param {Object} req - Express request object
     * @returns {Object} Error response
     */
    createErrorResponse(err, req) {
        const isDevelopment = config.isDevelopment;
        const requestId = req.requestId || 'unknown';

        // Default error response
        let statusCode = 500;
        let errorCode = 'INTERNAL_SERVER_ERROR';
        let message = 'An unexpected error occurred';
        let details = null;

        // Handle specific error types
        if (err.name === 'ValidationError') {
            statusCode = 400;
            errorCode = 'VALIDATION_ERROR';
            message = 'Validation failed';
            details = this.formatValidationErrors(err);
        }
        else if (err.name === 'CastError') {
            statusCode = 400;
            errorCode = 'INVALID_DATA_FORMAT';
            message = 'Invalid data format';
            details = isDevelopment ? err.message : null;
        }
        else if (err.name === 'MongoError' || err.name === 'MongoServerError') {
            statusCode = 500;
            errorCode = 'DATABASE_ERROR';
            message = 'Database operation failed';
            details = isDevelopment ? err.message : null;
        }
        else if (err.name === 'JsonWebTokenError') {
            statusCode = 401;
            errorCode = 'INVALID_TOKEN';
            message = 'Invalid authentication token';
        }
        else if (err.name === 'TokenExpiredError') {
            statusCode = 401;
            errorCode = 'TOKEN_EXPIRED';
            message = 'Authentication token has expired';
        }
        else if (err.name === 'MulterError') {
            const multerResponse = this.handleMulterError(err);
            statusCode = multerResponse.statusCode;
            errorCode = multerResponse.errorCode;
            message = multerResponse.message;
        }
        else if (err.code === 'ENOENT') {
            statusCode = 404;
            errorCode = 'FILE_NOT_FOUND';
            message = 'Requested file not found';
        }
        else if (err.code === 'EACCES') {
            statusCode = 403;
            errorCode = 'ACCESS_DENIED';
            message = 'Access denied to resource';
        }
        else if (err.code === 'EMFILE' || err.code === 'ENFILE') {
            statusCode = 503;
            errorCode = 'TOO_MANY_FILES';
            message = 'Too many open files';
        }
        else if (err.code === 'ECONNREFUSED') {
            statusCode = 503;
            errorCode = 'SERVICE_UNAVAILABLE';
            message = 'External service unavailable';
        }
        else if (err.code === 'ETIMEDOUT') {
            statusCode = 408;
            errorCode = 'REQUEST_TIMEOUT';
            message = 'Request timeout';
        }
        else if (err.type === 'entity.parse.failed') {
            statusCode = 400;
            errorCode = 'INVALID_JSON';
            message = 'Invalid JSON in request body';
        }
        else if (err.type === 'entity.too.large') {
            statusCode = 413;
            errorCode = 'REQUEST_TOO_LARGE';
            message = 'Request entity too large';
        }
        else if (err.status || err.statusCode) {
            statusCode = err.status || err.statusCode;
            errorCode = err.code || 'HTTP_ERROR';
            message = err.message || 'HTTP error occurred';
        }
        else if (err.message) {
            message = err.message;
            errorCode = err.code || 'APPLICATION_ERROR';
        }

        // Build response body
        const body = {
            success: false,
            error: message,
            code: errorCode,
            requestId,
            timestamp: new Date().toISOString()
        };

        // Add details in development mode or for validation errors
        if (details || (isDevelopment && err.stack)) {
            body.details = details || (isDevelopment ? {
                stack: err.stack,
                name: err.name,
                originalMessage: err.message
            } : null);
        }

        // Add retry information for temporary errors
        if (this.isRetryableError(statusCode)) {
            body.retryAfter = this.getRetryAfter(statusCode);
        }

        return { statusCode, body };
    }

    /**
     * Handle Multer-specific errors
     * @param {Error} err - Multer error
     * @returns {Object} Error details
     */
    handleMulterError(err) {
        switch (err.code) {
            case 'LIMIT_FILE_SIZE':
                return {
                    statusCode: 413,
                    errorCode: 'FILE_TOO_LARGE',
                    message: 'File size exceeds the allowed limit'
                };
            case 'LIMIT_FILE_COUNT':
                return {
                    statusCode: 400,
                    errorCode: 'TOO_MANY_FILES',
                    message: 'Too many files uploaded'
                };
            case 'LIMIT_FIELD_KEY':
                return {
                    statusCode: 400,
                    errorCode: 'FIELD_NAME_TOO_LONG',
                    message: 'Field name too long'
                };
            case 'LIMIT_FIELD_VALUE':
                return {
                    statusCode: 400,
                    errorCode: 'FIELD_VALUE_TOO_LONG',
                    message: 'Field value too long'
                };
            case 'LIMIT_FIELD_COUNT':
                return {
                    statusCode: 400,
                    errorCode: 'TOO_MANY_FIELDS',
                    message: 'Too many fields'
                };
            case 'LIMIT_UNEXPECTED_FILE':
                return {
                    statusCode: 400,
                    errorCode: 'UNEXPECTED_FILE',
                    message: 'Unexpected file field'
                };
            default:
                return {
                    statusCode: 400,
                    errorCode: 'FILE_UPLOAD_ERROR',
                    message: 'File upload failed'
                };
        }
    }

    /**
     * Format validation errors
     * @param {Error} err - Validation error
     * @returns {Array} Formatted validation errors
     */
    formatValidationErrors(err) {
        if (err.errors) {
            return Object.values(err.errors).map(error => ({
                field: error.path,
                message: error.message,
                value: error.value,
                kind: error.kind
            }));
        }
        
        if (err.details) {
            return err.details.map(detail => ({
                field: detail.path?.join('.') || detail.context?.key,
                message: detail.message,
                value: detail.context?.value
            }));
        }

        return null;
    }

    /**
     * Log error with appropriate level
     * @param {Error} err - Error object
     * @param {Object} req - Express request object
     */
    logError(err, req) {
        const errorInfo = {
            message: err.message,
            name: err.name,
            code: err.code,
            status: err.status || err.statusCode,
            stack: err.stack,
            url: req.url,
            method: req.method,
            ip: req.ip || req.connection?.remoteAddress,
            userAgent: req.get('User-Agent'),
            requestId: req.requestId,
            userId: req.user?.id,
            timestamp: new Date().toISOString()
        };

        // Log based on error severity
        if (this.isCriticalError(err)) {
            logger.error('Critical error occurred:', errorInfo);
        } else if (this.isClientError(err)) {
            logger.warn('Client error:', errorInfo);
        } else {
            logger.error('Server error:', errorInfo);
        }

        // Log security-related errors separately
        if (this.isSecurityError(err)) {
            logger.security('Security error:', errorInfo);
        }
    }

    /**
     * Check if error is critical
     * @param {Error} err - Error object
     * @returns {boolean} Is critical error
     */
    isCriticalError(err) {
        const criticalCodes = [
            'ENOSPC', // No space left on device
            'EMFILE', // Too many open files
            'ENFILE', // File table overflow
            'ENOMEM'  // Out of memory
        ];

        return criticalCodes.includes(err.code) ||
               err.name === 'MongoNetworkError' ||
               (err.status >= 500 && err.status < 600);
    }

    /**
     * Check if error is client-side
     * @param {Error} err - Error object
     * @returns {boolean} Is client error
     */
    isClientError(err) {
        return (err.status >= 400 && err.status < 500) ||
               err.name === 'ValidationError' ||
               err.name === 'CastError' ||
               err.type === 'entity.parse.failed';
    }

    /**
     * Check if error is security-related
     * @param {Error} err - Error object
     * @returns {boolean} Is security error
     */
    isSecurityError(err) {
        const securityErrors = [
            'JsonWebTokenError',
            'TokenExpiredError',
            'UnauthorizedError'
        ];

        return securityErrors.includes(err.name) ||
               err.code === 'EACCES' ||
               (err.status === 401 || err.status === 403);
    }

    /**
     * Check if error is retryable
     * @param {number} statusCode - HTTP status code
     * @returns {boolean} Is retryable
     */
    isRetryableError(statusCode) {
        const retryableCodes = [408, 429, 500, 502, 503, 504];
        return retryableCodes.includes(statusCode);
    }

    /**
     * Get retry-after value for retryable errors
     * @param {number} statusCode - HTTP status code
     * @returns {number} Retry after seconds
     */
    getRetryAfter(statusCode) {
        switch (statusCode) {
            case 429: return 60; // Rate limit - 1 minute
            case 503: return 30; // Service unavailable - 30 seconds
            case 502:
            case 504: return 5;  // Gateway errors - 5 seconds
            default: return 10;  // Default - 10 seconds
        }
    }

    /**
     * Handle 404 errors (route not found)
     * @param {Object} req - Express request object
     * @param {Object} res - Express response object
     * @param {Function} next - Next middleware function
     */
    notFound(req, res, next) {
        const error = new Error(`Route not found: ${req.method} ${req.url}`);
        error.status = 404;
        error.code = 'ROUTE_NOT_FOUND';
        
        logger.warn('Route not found:', {
            method: req.method,
            url: req.url,
            ip: req.ip,
            userAgent: req.get('User-Agent'),
            requestId: req.requestId
        });
        
        next(error);
    }

    /**
     * Handle async errors
     * @param {Function} fn - Async function
     * @returns {Function} Wrapped function
     */
    asyncHandler(fn) {
        return (req, res, next) => {
            Promise.resolve(fn(req, res, next)).catch(next);
        };
    }

    /**
     * Create custom error
     * @param {string} message - Error message
     * @param {number} statusCode - HTTP status code
     * @param {string} code - Error code
     * @param {*} details - Additional details
     * @returns {Error} Custom error
     */
    createError(message, statusCode = 500, code = 'APPLICATION_ERROR', details = null) {
        const error = new Error(message);
        error.status = statusCode;
        error.code = code;
        error.details = details;
        return error;
    }

    /**
     * Validation error helper
     * @param {string} message - Error message
     * @param {Array} details - Validation details
     * @returns {Error} Validation error
     */
    validationError(message = 'Validation failed', details = []) {
        return this.createError(message, 400, 'VALIDATION_ERROR', details);
    }

    /**
     * Authentication error helper
     * @param {string} message - Error message
     * @returns {Error} Authentication error
     */
    authError(message = 'Authentication required') {
        return this.createError(message, 401, 'AUTHENTICATION_REQUIRED');
    }

    /**
     * Authorization error helper
     * @param {string} message - Error message
     * @returns {Error} Authorization error
     */
    authzError(message = 'Insufficient permissions') {
        return this.createError(message, 403, 'INSUFFICIENT_PERMISSIONS');
    }

    /**
     * Not found error helper
     * @param {string} resource - Resource name
     * @returns {Error} Not found error
     */
    notFoundError(resource = 'Resource') {
        return this.createError(`${resource} not found`, 404, 'RESOURCE_NOT_FOUND');
    }

    /**
     * Conflict error helper
     * @param {string} message - Error message
     * @returns {Error} Conflict error
     */
    conflictError(message = 'Resource conflict') {
        return this.createError(message, 409, 'RESOURCE_CONFLICT');
    }

    /**
     * Rate limit error helper
     * @param {number} retryAfter - Retry after seconds
     * @returns {Error} Rate limit error
     */
    rateLimitError(retryAfter = 60) {
        const error = this.createError('Rate limit exceeded', 429, 'RATE_LIMIT_EXCEEDED');
        error.retryAfter = retryAfter;
        return error;
    }

    /**
     * Service unavailable error helper
     * @param {string} message - Error message
     * @returns {Error} Service unavailable error
     */
    serviceUnavailableError(message = 'Service temporarily unavailable') {
        return this.createError(message, 503, 'SERVICE_UNAVAILABLE');
    }

    /**
     * Process uncaught exceptions
     * @param {Error} err - Uncaught exception
     */
    handleUncaughtException(err) {
        logger.error('Uncaught Exception:', {
            message: err.message,
            stack: err.stack,
            timestamp: new Date().toISOString()
        });

        // Graceful shutdown
        process.exit(1);
    }

    /**
     * Process unhandled promise rejections
     * @param {*} reason - Rejection reason
     * @param {Promise} promise - Rejected promise
     */
    handleUnhandledRejection(reason, promise) {
        logger.error('Unhandled Promise Rejection:', {
            reason: reason?.message || reason,
            stack: reason?.stack,
            promise: promise.toString(),
            timestamp: new Date().toISOString()
        });

        // Graceful shutdown
        process.exit(1);
    }

    /**
     * Setup global error handlers
     */
    setupGlobalHandlers() {
        process.on('uncaughtException', this.handleUncaughtException.bind(this));
        process.on('unhandledRejection', this.handleUnhandledRejection.bind(this));
    }
}

module.exports = new ErrorHandler();
/**
 * Security Middleware
 * Security headers, CORS, and protection mechanisms
 */

const helmet = require('helmet');
const cors = require('cors');
const rateLimit = require('express-rate-limit');
const slowDown = require('express-slow-down');
const hpp = require('hpp');
const mongoSanitize = require('express-mongo-sanitize');
const xss = require('xss');
const crypto = require('crypto');
const config = require('../../config/config');
const logger = require('../utils/logger');
const Helpers = require('../utils/helpers');

class SecurityMiddleware {
    /**
     * Initialize security middleware
     */
    init() {
        return [
            this.helmet(),
            this.cors(),
            this.rateLimiting(),
            this.slowDown(),
            this.hpp(),
            this.mongoSanitize(),
            this.xssProtection(),
            this.requestSizeLimit(),
            this.securityHeaders(),
            this.ipWhitelist(),
            this.requestLogging()
        ];
    }

    /**
     * Helmet security headers
     */
    helmet() {
        return helmet({
            contentSecurityPolicy: {
                directives: {
                    defaultSrc: ["'self'"],
                    styleSrc: ["'self'", "'unsafe-inline'"],
                    scriptSrc: ["'self'"],
                    imgSrc: ["'self'", "data:", "https:"],
                    connectSrc: ["'self'"],
                    fontSrc: ["'self'"],
                    objectSrc: ["'none'"],
                    mediaSrc: ["'self'"],
                    frameSrc: ["'none'"]
                }
            },
            crossOriginEmbedderPolicy: false,
            hsts: {
                maxAge: 31536000,
                includeSubDomains: true,
                preload: true
            },
            noSniff: true,
            frameguard: { action: 'deny' },
            xssFilter: true,
            referrerPolicy: { policy: 'same-origin' }
        });
    }

    /**
     * CORS configuration
     */
    cors() {
        const corsOptions = {
            origin: (origin, callback) => {
                // Allow requests with no origin (mobile apps, etc.)
                if (!origin) return callback(null, true);
                
                const allowedOrigins = config.security.allowedOrigins || [];
                
                if (allowedOrigins.includes(origin) || 
                    allowedOrigins.includes('*') ||
                    config.isDevelopment) {
                    callback(null, true);
                } else {
                    logger.security('CORS blocked origin:', origin);
                    callback(new Error('Not allowed by CORS'));
                }
            },
            credentials: true,
            methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
            allowedHeaders: [
                'Origin',
                'X-Requested-With',
                'Content-Type',
                'Accept',
                'Authorization',
                'X-API-Key',
                'X-User-ID',
                'X-Session-ID',
                'X-Request-ID'
            ],
            exposedHeaders: [
                'X-Total-Count',
                'X-Page-Count',
                'X-Rate-Limit-Remaining',
                'X-Rate-Limit-Reset'
            ],
            maxAge: 86400 // 24 hours
        };

        return cors(corsOptions);
    }

    /**
     * Rate limiting
     */
    rateLimiting() {
        return rateLimit({
            windowMs: config.security.rateLimit.windowMs || 15 * 60 * 1000, // 15 minutes
            max: config.security.rateLimit.max || 100, // requests per window
            message: {
                success: false,
                error: 'Too many requests',
                code: 'RATE_LIMIT_EXCEEDED',
                retryAfter: Math.ceil((config.security.rateLimit.windowMs || 15 * 60 * 1000) / 1000)
            },
            standardHeaders: true,
            legacyHeaders: false,
            keyGenerator: (req) => {
                return req.ip || req.connection.remoteAddress;
            },
            skip: (req) => {
                // Skip rate limiting for health checks
                return req.path === '/health' || req.path === '/ping';
            },
            onLimitReached: (req, res, options) => {
                logger.security('Rate limit exceeded:', {
                    ip: req.ip,
                    userAgent: req.get('User-Agent'),
                    path: req.path,
                    method: req.method
                });
            }
        });
    }

    /**
     * Slow down repeated requests
     */
    slowDown() {
        return slowDown({
            windowMs: 15 * 60 * 1000, // 15 minutes
            delayAfter: 50, // allow 50 requests per windowMs without delay
            delayMs: 500, // add 500ms delay per request after delayAfter
            maxDelayMs: 20000, // max delay of 20 seconds
            skipFailedRequests: false,
            skipSuccessfulRequests: false,
            keyGenerator: (req) => {
                return req.ip || req.connection.remoteAddress;
            }
        });
    }

    /**
     * HTTP Parameter Pollution protection
     */
    hpp() {
        return hpp({
            whitelist: ['tags', 'categories'] // Allow arrays for these parameters
        });
    }

    /**
     * MongoDB injection protection
     */
    mongoSanitize() {
        return mongoSanitize({
            replaceWith: '_',
            onSanitize: ({ req, key }) => {
                logger.security('MongoDB injection attempt detected:', {
                    ip: req.ip,
                    key,
                    userAgent: req.get('User-Agent')
                });
            }
        });
    }

    /**
     * XSS protection
     */
    xssProtection() {
        return (req, res, next) => {
            try {
                // Sanitize request body
                if (req.body && typeof req.body === 'object') {
                    req.body = this.sanitizeObject(req.body);
                }

                // Sanitize query parameters
                if (req.query && typeof req.query === 'object') {
                    req.query = this.sanitizeObject(req.query);
                }

                next();
            } catch (error) {
                logger.error('XSS protection error:', error);
                next();
            }
        };
    }

    /**
     * Request size limiting
     */
    requestSizeLimit() {
        return (req, res, next) => {
            const maxSize = config.security.maxRequestSize || 10 * 1024 * 1024; // 10MB
            
            if (req.headers['content-length'] && 
                parseInt(req.headers['content-length']) > maxSize) {
                return res.status(413).json({
                    success: false,
                    error: 'Request entity too large',
                    code: 'REQUEST_TOO_LARGE',
                    maxSize: Helpers.formatFileSize(maxSize)
                });
            }

            next();
        };
    }

    /**
     * Additional security headers
     */
    securityHeaders() {
        return (req, res, next) => {
            // Remove server information
            res.removeHeader('X-Powered-By');
            res.removeHeader('Server');
            
            // Add custom security headers
            res.setHeader('X-Content-Type-Options', 'nosniff');
            res.setHeader('X-Frame-Options', 'DENY');
            res.setHeader('X-XSS-Protection', '1; mode=block');
            res.setHeader('Referrer-Policy', 'strict-origin-when-cross-origin');
            res.setHeader('Permissions-Policy', 'geolocation=(), microphone=(), camera=()');
            
            // Add request ID for tracking
            const requestId = Helpers.generateId();
            req.requestId = requestId;
            res.setHeader('X-Request-ID', requestId);
            
            next();
        };
    }

    /**
     * IP whitelist/blacklist
     */
    ipWhitelist() {
        return (req, res, next) => {
            const clientIp = this.getClientIp(req);
            const whitelist = config.security.ipWhitelist || [];
            const blacklist = config.security.ipBlacklist || [];

            // Check blacklist first
            if (blacklist.length > 0 && this.isIpInList(clientIp, blacklist)) {
                logger.security('Blocked IP from blacklist:', clientIp);
                return res.status(403).json({
                    success: false,
                    error: 'Access denied',
                    code: 'IP_BLOCKED'
                });
            }

            // Check whitelist if configured
            if (whitelist.length > 0 && !this.isIpInList(clientIp, whitelist)) {
                logger.security('IP not in whitelist:', clientIp);
                return res.status(403).json({
                    success: false,
                    error: 'Access denied',
                    code: 'IP_NOT_WHITELISTED'
                });
            }

            req.clientIp = clientIp;
            next();
        };
    }

    /**
     * Request logging for security monitoring
     */
    requestLogging() {
        return (req, res, next) => {
            const startTime = Date.now();
            
            // Log suspicious patterns
            this.detectSuspiciousActivity(req);
            
            // Override res.end to log response
            const originalEnd = res.end;
            res.end = function(chunk, encoding) {
                const duration = Date.now() - startTime;
                
                // Log security-relevant requests
                if (res.statusCode >= 400 || duration > 5000) {
                    logger.security('Security event:', {
                        method: req.method,
                        url: req.url,
                        ip: req.clientIp || req.ip,
                        userAgent: req.get('User-Agent'),
                        statusCode: res.statusCode,
                        duration,
                        requestId: req.requestId
                    });
                }
                
                originalEnd.call(this, chunk, encoding);
            };
            
            next();
        };
    }

    /**
     * Detect suspicious activity
     * @param {Object} req - Express request object
     */
    detectSuspiciousActivity(req) {
        const suspiciousPatterns = [
            /\.\.\//g, // Directory traversal
            /<script/gi, // XSS attempts
            /union.*select/gi, // SQL injection
            /javascript:/gi, // JavaScript injection
            /vbscript:/gi, // VBScript injection
            /onload=/gi, // Event handler injection
            /onerror=/gi, // Error handler injection
            /eval\(/gi, // Code evaluation
            /expression\(/gi, // CSS expression
            /import\s+/gi, // Import statements
            /document\./gi, // DOM manipulation
            /window\./gi, // Window object access
        ];

        const checkString = `${req.url} ${JSON.stringify(req.query)} ${JSON.stringify(req.body)}`;
        
        for (const pattern of suspiciousPatterns) {
            if (pattern.test(checkString)) {
                logger.security('Suspicious activity detected:', {
                    pattern: pattern.toString(),
                    ip: req.ip,
                    userAgent: req.get('User-Agent'),
                    url: req.url,
                    method: req.method
                });
                break;
            }
        }
    }

    /**
     * Get client IP address
     * @param {Object} req - Express request object
     * @returns {string} Client IP address
     */
    getClientIp(req) {
        return req.headers['x-forwarded-for']?.split(',')[0]?.trim() ||
               req.headers['x-real-ip'] ||
               req.connection?.remoteAddress ||
               req.socket?.remoteAddress ||
               req.ip ||
               'unknown';
    }

    /**
     * Check if IP is in list (supports CIDR notation)
     * @param {string} ip - IP address to check
     * @param {Array} list - List of IPs/CIDR blocks
     * @returns {boolean} Is IP in list
     */
    isIpInList(ip, list) {
        for (const item of list) {
            if (item === ip) {
                return true;
            }
            
            // Check CIDR notation
            if (item.includes('/')) {
                if (this.isIpInCidr(ip, item)) {
                    return true;
                }
            }
        }
        return false;
    }

    /**
     * Check if IP is in CIDR block
     * @param {string} ip - IP address
     * @param {string} cidr - CIDR block
     * @returns {boolean} Is IP in CIDR block
     */
    isIpInCidr(ip, cidr) {
        try {
            const [network, prefixLength] = cidr.split('/');
            const networkInt = this.ipToInt(network);
            const ipInt = this.ipToInt(ip);
            const mask = (0xFFFFFFFF << (32 - parseInt(prefixLength))) >>> 0;
            
            return (networkInt & mask) === (ipInt & mask);
        } catch (error) {
            logger.error('CIDR check error:', error);
            return false;
        }
    }

    /**
     * Convert IP address to integer
     * @param {string} ip - IP address
     * @returns {number} IP as integer
     */
    ipToInt(ip) {
        return ip.split('.').reduce((acc, octet) => {
            return (acc << 8) + parseInt(octet);
        }, 0) >>> 0;
    }

    /**
     * Sanitize object recursively for XSS
     * @param {*} obj - Object to sanitize
     * @returns {*} Sanitized object
     */
    sanitizeObject(obj) {
        if (typeof obj === 'string') {
            return xss(obj, {
                whiteList: {}, // No HTML tags allowed
                stripIgnoreTag: true,
                stripIgnoreTagBody: ['script']
            });
        }
        
        if (Array.isArray(obj)) {
            return obj.map(item => this.sanitizeObject(item));
        }
        
        if (obj && typeof obj === 'object') {
            const sanitized = {};
            for (const [key, value] of Object.entries(obj)) {
                sanitized[key] = this.sanitizeObject(value);
            }
            return sanitized;
        }
        
        return obj;
    }

    /**
     * Generate CSRF token
     * @returns {string} CSRF token
     */
    generateCsrfToken() {
        return crypto.randomBytes(32).toString('hex');
    }

    /**
     * Verify CSRF token
     * @param {string} token - Token to verify
     * @param {string} sessionToken - Session token
     * @returns {boolean} Is token valid
     */
    verifyCsrfToken(token, sessionToken) {
        return token && sessionToken && token === sessionToken;
    }

    /**
     * CSRF protection middleware
     * @returns {Function} Middleware function
     */
    csrfProtection() {
        return (req, res, next) => {
            // Skip CSRF for GET, HEAD, OPTIONS
            if (['GET', 'HEAD', 'OPTIONS'].includes(req.method)) {
                return next();
            }

            const token = req.headers['x-csrf-token'] || req.body._csrf;
            const sessionToken = req.session?.csrfToken;

            if (!this.verifyCsrfToken(token, sessionToken)) {
                logger.security('CSRF token validation failed:', {
                    ip: req.ip,
                    userAgent: req.get('User-Agent'),
                    path: req.path
                });
                
                return res.status(403).json({
                    success: false,
                    error: 'Invalid CSRF token',
                    code: 'CSRF_TOKEN_INVALID'
                });
            }

            next();
        };
    }

    /**
     * Content type validation
     * @param {Array} allowedTypes - Allowed content types
     * @returns {Function} Middleware function
     */
    validateContentType(allowedTypes = ['application/json']) {
        return (req, res, next) => {
            if (['GET', 'HEAD', 'OPTIONS'].includes(req.method)) {
                return next();
            }

            const contentType = req.headers['content-type'];
            
            if (!contentType) {
                return res.status(400).json({
                    success: false,
                    error: 'Content-Type header is required',
                    code: 'MISSING_CONTENT_TYPE'
                });
            }

            const isAllowed = allowedTypes.some(type => 
                contentType.toLowerCase().includes(type.toLowerCase())
            );

            if (!isAllowed) {
                return res.status(415).json({
                    success: false,
                    error: 'Unsupported Media Type',
                    code: 'UNSUPPORTED_MEDIA_TYPE',
                    allowedTypes
                });
            }

            next();
        };
    }

    /**
     * Request timeout middleware
     * @param {number} timeout - Timeout in milliseconds
     * @returns {Function} Middleware function
     */
    requestTimeout(timeout = 30000) {
        return (req, res, next) => {
            const timer = setTimeout(() => {
                if (!res.headersSent) {
                    logger.security('Request timeout:', {
                        ip: req.ip,
                        url: req.url,
                        method: req.method,
                        timeout
                    });
                    
                    res.status(408).json({
                        success: false,
                        error: 'Request timeout',
                        code: 'REQUEST_TIMEOUT'
                    });
                }
            }, timeout);

            // Clear timeout when response is sent
            const originalEnd = res.end;
            res.end = function(...args) {
                clearTimeout(timer);
                originalEnd.apply(this, args);
            };

            next();
        };
    }
}

module.exports = new SecurityMiddleware();
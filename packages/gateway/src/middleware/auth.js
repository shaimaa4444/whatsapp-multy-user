/**
 * Authentication Middleware
 * Handles API key validation and user authentication
 */

const axios = require('axios');
const logger = require('../utils/logger');
const config = require('../../config/config');
const Helpers = require('../utils/helpers');

class AuthMiddleware {
    constructor() {
        this.cache = new Map(); // Simple in-memory cache for API keys
        this.cacheTimeout = 5 * 60 * 1000; // 5 minutes
    }

    /**
     * Validate API key middleware
     */
    validateApiKey() {
        return async (req, res, next) => {
            try {
                const apiKey = this.extractApiKey(req);
                
                if (!apiKey) {
                    return res.status(401).json({
                        success: false,
                        error: 'API key is required',
                        code: 'MISSING_API_KEY'
                    });
                }

                // Check cache first
                const cached = this.getCachedApiKey(apiKey);
                if (cached) {
                    req.user = cached.user;
                    req.apiKey = apiKey;
                    return next();
                }

                // Validate with backend
                const user = await this.validateApiKeyWithBackend(apiKey);
                if (!user) {
                    logger.security('Invalid API key attempt', {
                        apiKey: apiKey.substring(0, 8) + '...',
                        ip: req.ip,
                        userAgent: req.get('User-Agent')
                    });
                    
                    return res.status(401).json({
                        success: false,
                        error: 'Invalid API key',
                        code: 'INVALID_API_KEY'
                    });
                }

                // Cache the result
                this.cacheApiKey(apiKey, user);
                
                req.user = user;
                req.apiKey = apiKey;
                next();

            } catch (error) {
                logger.error('API key validation error:', error);
                res.status(500).json({
                    success: false,
                    error: 'Authentication service unavailable',
                    code: 'AUTH_SERVICE_ERROR'
                });
            }
        };
    }

    /**
     * Validate JWT token middleware
     */
    validateJWT() {
        return async (req, res, next) => {
            try {
                const token = this.extractJWTToken(req);
                
                if (!token) {
                    return res.status(401).json({
                        success: false,
                        error: 'JWT token is required',
                        code: 'MISSING_JWT_TOKEN'
                    });
                }

                // Validate with backend
                const user = await this.validateJWTWithBackend(token);
                if (!user) {
                    return res.status(401).json({
                        success: false,
                        error: 'Invalid or expired token',
                        code: 'INVALID_JWT_TOKEN'
                    });
                }

                req.user = user;
                req.token = token;
                next();

            } catch (error) {
                logger.error('JWT validation error:', error);
                res.status(500).json({
                    success: false,
                    error: 'Authentication service unavailable',
                    code: 'AUTH_SERVICE_ERROR'
                });
            }
        };
    }

    /**
     * Check user permissions middleware
     */
    requirePermission(permission) {
        return (req, res, next) => {
            try {
                if (!req.user) {
                    return res.status(401).json({
                        success: false,
                        error: 'Authentication required',
                        code: 'AUTH_REQUIRED'
                    });
                }

                if (!this.hasPermission(req.user, permission)) {
                    logger.security('Permission denied', {
                        userId: req.user.id,
                        permission,
                        ip: req.ip
                    });
                    
                    return res.status(403).json({
                        success: false,
                        error: 'Insufficient permissions',
                        code: 'INSUFFICIENT_PERMISSIONS'
                    });
                }

                next();

            } catch (error) {
                logger.error('Permission check error:', error);
                res.status(500).json({
                    success: false,
                    error: 'Permission service unavailable',
                    code: 'PERMISSION_SERVICE_ERROR'
                });
            }
        };
    }

    /**
     * Check subscription status middleware
     */
    requireActiveSubscription() {
        return async (req, res, next) => {
            try {
                if (!req.user) {
                    return res.status(401).json({
                        success: false,
                        error: 'Authentication required',
                        code: 'AUTH_REQUIRED'
                    });
                }

                const subscription = await this.getSubscriptionStatus(req.user.id);
                if (!subscription || !subscription.active) {
                    return res.status(402).json({
                        success: false,
                        error: 'Active subscription required',
                        code: 'SUBSCRIPTION_REQUIRED',
                        subscription: subscription
                    });
                }

                req.subscription = subscription;
                next();

            } catch (error) {
                logger.error('Subscription check error:', error);
                res.status(500).json({
                    success: false,
                    error: 'Subscription service unavailable',
                    code: 'SUBSCRIPTION_SERVICE_ERROR'
                });
            }
        };
    }

    /**
     * Rate limiting by user middleware
     */
    rateLimitByUser(maxRequests = 100, windowMs = 60000) {
        const userRequests = new Map();
        
        return (req, res, next) => {
            try {
                const userId = req.user?.id || req.ip;
                const now = Date.now();
                const windowStart = now - windowMs;

                // Clean old entries
                if (userRequests.has(userId)) {
                    const requests = userRequests.get(userId);
                    const validRequests = requests.filter(time => time > windowStart);
                    userRequests.set(userId, validRequests);
                }

                const currentRequests = userRequests.get(userId) || [];
                
                if (currentRequests.length >= maxRequests) {
                    logger.security('Rate limit exceeded', {
                        userId,
                        requests: currentRequests.length,
                        maxRequests,
                        ip: req.ip
                    });
                    
                    return res.status(429).json({
                        success: false,
                        error: 'Rate limit exceeded',
                        code: 'RATE_LIMIT_EXCEEDED',
                        retryAfter: Math.ceil(windowMs / 1000)
                    });
                }

                currentRequests.push(now);
                userRequests.set(userId, currentRequests);
                
                next();

            } catch (error) {
                logger.error('Rate limiting error:', error);
                next(); // Continue on error
            }
        };
    }

    /**
     * Extract API key from request
     */
    extractApiKey(req) {
        // Check Authorization header
        const authHeader = req.get('Authorization');
        if (authHeader && authHeader.startsWith('Bearer ')) {
            return authHeader.substring(7);
        }

        // Check X-API-Key header
        const apiKeyHeader = req.get('X-API-Key');
        if (apiKeyHeader) {
            return apiKeyHeader;
        }

        // Check query parameter
        if (req.query.api_key) {
            return req.query.api_key;
        }

        return null;
    }

    /**
     * Extract JWT token from request
     */
    extractJWTToken(req) {
        const authHeader = req.get('Authorization');
        if (authHeader && authHeader.startsWith('Bearer ')) {
            return authHeader.substring(7);
        }
        return null;
    }

    /**
     * Validate API key with backend
     */
    async validateApiKeyWithBackend(apiKey) {
        try {
            const response = await axios.post(
                `${config.backend.baseUrl}/api/auth/validate-api-key`,
                { api_key: apiKey },
                {
                    timeout: config.backend.timeout,
                    headers: {
                        'Content-Type': 'application/json',
                        'X-Service': 'whatsapp-gateway'
                    }
                }
            );

            if (response.data.success) {
                return response.data.user;
            }

            return null;

        } catch (error) {
            if (error.response?.status === 401) {
                return null;
            }
            throw error;
        }
    }

    /**
     * Validate JWT token with backend
     */
    async validateJWTWithBackend(token) {
        try {
            const response = await axios.post(
                `${config.backend.baseUrl}/api/v1/auth/validate-token`,
                {},
                {
                    timeout: config.backend.timeout,
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': `Bearer ${token}`
                    }
                }
            );

            if (response.data.success) {
                // Return user with token info including jti for tracking
                return {
                    ...response.data.user,
                    token_info: response.data.token_info
                };
            }

            return null;

        } catch (error) {
            if (error.response?.status === 401 || error.response?.status === 403) {
                // Token is invalid, expired, or blacklisted
                logger.security('JWT validation failed', {
                    reason: error.response?.data?.detail || 'Invalid token',
                    ip: this.getClientIP()
                });
                return null;
            }
            
            // Log other errors but don't expose details
            logger.error('JWT validation service error:', error.message);
            throw error;
        }
    }

    /**
     * Get subscription status
     */
    async getSubscriptionStatus(userId) {
        try {
            const response = await axios.get(
                `${config.backend.baseUrl}/api/subscriptions/${userId}/status`,
                {
                    timeout: config.backend.timeout,
                    headers: {
                        'X-Service': 'whatsapp-gateway'
                    }
                }
            );

            return response.data.subscription;

        } catch (error) {
            logger.error('Error getting subscription status:', error);
            return null;
        }
    }

    /**
     * Check if user has permission
     */
    hasPermission(user, permission) {
        if (!user.permissions) {
            return false;
        }

        // Check direct permissions
        if (user.permissions.includes(permission)) {
            return true;
        }

        // Check role-based permissions
        if (user.role === 'admin') {
            return true;
        }

        // Check wildcard permissions
        const wildcardPermission = permission.split('.')[0] + '.*';
        if (user.permissions.includes(wildcardPermission)) {
            return true;
        }

        return false;
    }

    /**
     * Cache API key validation result
     */
    cacheApiKey(apiKey, user) {
        this.cache.set(apiKey, {
            user,
            timestamp: Date.now()
        });

        // Clean cache periodically
        setTimeout(() => {
            this.cleanCache();
        }, this.cacheTimeout);
    }

    /**
     * Get cached API key validation result
     */
    getCachedApiKey(apiKey) {
        const cached = this.cache.get(apiKey);
        if (!cached) {
            return null;
        }

        // Check if cache is expired
        if (Date.now() - cached.timestamp > this.cacheTimeout) {
            this.cache.delete(apiKey);
            return null;
        }

        return cached;
    }

    /**
     * Clean expired cache entries
     */
    cleanCache() {
        const now = Date.now();
        for (const [key, value] of this.cache.entries()) {
            if (now - value.timestamp > this.cacheTimeout) {
                this.cache.delete(key);
            }
        }
    }

    /**
     * Webhook signature validation
     */
    validateWebhookSignature(secret) {
        return (req, res, next) => {
            try {
                const signature = req.get('X-Webhook-Signature');
                if (!signature) {
                    return res.status(401).json({
                        success: false,
                        error: 'Webhook signature required',
                        code: 'MISSING_SIGNATURE'
                    });
                }

                const body = JSON.stringify(req.body);
                const expectedSignature = Helpers.hashString(body + secret);
                
                if (signature !== expectedSignature) {
                    logger.security('Invalid webhook signature', {
                        signature: signature.substring(0, 8) + '...',
                        ip: req.ip
                    });
                    
                    return res.status(401).json({
                        success: false,
                        error: 'Invalid webhook signature',
                        code: 'INVALID_SIGNATURE'
                    });
                }

                next();

            } catch (error) {
                logger.error('Webhook signature validation error:', error);
                res.status(500).json({
                    success: false,
                    error: 'Signature validation failed',
                    code: 'SIGNATURE_VALIDATION_ERROR'
                });
            }
        };
    }

    /**
     * Get client IP address
     */
    getClientIP(req) {
        return req?.ip || 
               req?.connection?.remoteAddress || 
               req?.socket?.remoteAddress ||
               (req?.connection?.socket ? req.connection.socket.remoteAddress : null) ||
               'unknown';
    }
}

module.exports = new AuthMiddleware();
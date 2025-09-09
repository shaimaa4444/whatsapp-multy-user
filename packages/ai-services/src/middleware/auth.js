const jwt = require('jsonwebtoken');
const rateLimit = require('express-rate-limit');
const config = require('../config/config');
const logger = require('../utils/logger');

/**
 * API Key Authentication Middleware
 * Validates API keys for service access
 */
const apiKeyAuth = (req, res, next) => {
    try {
        const apiKey = req.headers['x-api-key'] || req.headers['authorization']?.replace('Bearer ', '');
        
        if (!apiKey) {
            return res.status(401).json({
                error: 'API key required',
                message: 'Please provide a valid API key in X-API-Key header or Authorization header'
            });
        }

        // Validate API key format
        if (!apiKey.startsWith('sk-') || apiKey.length < 32) {
            return res.status(401).json({
                error: 'Invalid API key format',
                message: 'API key must start with "sk-" and be at least 32 characters long'
            });
        }

        // Check against configured API keys
        const validApiKeys = config.security.apiKeys || [];
        const isValidKey = validApiKeys.includes(apiKey) || apiKey === config.security.masterApiKey;

        if (!isValidKey) {
            logger.warn('Invalid API key attempt', {
                apiKey: apiKey.substring(0, 10) + '...',
                ip: req.ip,
                userAgent: req.get('User-Agent')
            });
            
            return res.status(401).json({
                error: 'Invalid API key',
                message: 'The provided API key is not valid'
            });
        }

        // Add API key info to request
        req.apiKey = apiKey;
        req.isMasterKey = apiKey === config.security.masterApiKey;
        
        logger.debug('API key validated successfully', {
            keyPrefix: apiKey.substring(0, 10) + '...',
            isMaster: req.isMasterKey
        });

        next();
    } catch (error) {
        logger.error('API key validation error:', error);
        res.status(500).json({
            error: 'Authentication error',
            message: 'Internal server error during authentication'
        });
    }
};

/**
 * JWT Authentication Middleware
 * Validates JWT tokens for user sessions with blacklist checking
 */
const jwtAuth = async (req, res, next) => {
    try {
        const token = req.headers['authorization']?.replace('Bearer ', '');
        
        if (!token) {
            return res.status(401).json({
                error: 'Token required',
                message: 'Please provide a valid JWT token in Authorization header'
            });
        }

        // Verify JWT token
        const decoded = jwt.verify(token, config.security.jwtSecret);
        
        // Check token expiration
        if (decoded.exp && Date.now() >= decoded.exp * 1000) {
            return res.status(401).json({
                error: 'Token expired',
                message: 'The provided token has expired'
            });
        }

        // Check if token is blacklisted (if JTI exists)
        if (decoded.jti && config.backend?.url) {
            try {
                const fetch = require('node-fetch');
                const blacklistCheck = await fetch(`${config.backend.url}/api/v1/auth/validate-token`, {
                    method: 'POST',
                    headers: {
                        'Authorization': `Bearer ${token}`,
                        'Content-Type': 'application/json'
                    },
                    timeout: 3000 // 3 second timeout
                });
                
                if (!blacklistCheck.ok) {
                    logger.warn('Token validation failed - possibly revoked', {
                        jti: decoded.jti,
                        userId: decoded.userId || decoded.sub
                    });
                    
                    return res.status(401).json({
                        error: 'Token revoked',
                        message: 'The provided token has been revoked'
                    });
                }
            } catch (fetchError) {
                logger.warn('Could not verify token blacklist status:', {
                    error: fetchError.message,
                    jti: decoded.jti
                });
                // Continue if backend is unavailable (graceful degradation)
            }
        }

        // Add user info to request
        req.user = {
            id: decoded.userId || decoded.sub,
            email: decoded.email,
            role: decoded.role || 'user',
            permissions: decoded.permissions || [],
            iat: decoded.iat,
            exp: decoded.exp,
            jti: decoded.jti
        };
        
        req.token = token;

        logger.debug('JWT token validated successfully', {
            userId: req.user.id,
            role: req.user.role
        });

        next();
    } catch (error) {
        if (error.name === 'JsonWebTokenError') {
            return res.status(401).json({
                error: 'Invalid token',
                message: 'The provided token is invalid'
            });
        }
        
        if (error.name === 'TokenExpiredError') {
            return res.status(401).json({
                error: 'Token expired',
                message: 'The provided token has expired'
            });
        }

        logger.error('JWT validation error:', error);
        res.status(500).json({
            error: 'Authentication error',
            message: 'Internal server error during authentication'
        });
    }
};

/**
 * Role-based Authorization Middleware
 * Checks if user has required role/permissions
 */
const requireRole = (roles) => {
    return (req, res, next) => {
        if (!req.user) {
            return res.status(401).json({
                error: 'Authentication required',
                message: 'Please authenticate first'
            });
        }

        const userRole = req.user.role;
        const allowedRoles = Array.isArray(roles) ? roles : [roles];

        if (!allowedRoles.includes(userRole)) {
            logger.warn('Insufficient permissions', {
                userId: req.user.id,
                userRole,
                requiredRoles: allowedRoles
            });
            
            return res.status(403).json({
                error: 'Insufficient permissions',
                message: `Required role: ${allowedRoles.join(' or ')}, current role: ${userRole}`
            });
        }

        next();
    };
};

/**
 * Permission-based Authorization Middleware
 * Checks if user has specific permissions
 */
const requirePermission = (permissions) => {
    return (req, res, next) => {
        if (!req.user) {
            return res.status(401).json({
                error: 'Authentication required',
                message: 'Please authenticate first'
            });
        }

        const userPermissions = req.user.permissions || [];
        const requiredPermissions = Array.isArray(permissions) ? permissions : [permissions];

        const hasPermission = requiredPermissions.every(permission => 
            userPermissions.includes(permission)
        );

        if (!hasPermission) {
            logger.warn('Insufficient permissions', {
                userId: req.user.id,
                userPermissions,
                requiredPermissions
            });
            
            return res.status(403).json({
                error: 'Insufficient permissions',
                message: `Required permissions: ${requiredPermissions.join(', ')}`
            });
        }

        next();
    };
};

/**
 * Rate Limiting Middleware
 * Applies different rate limits based on authentication
 */
const createRateLimit = (options = {}) => {
    const defaultOptions = {
        windowMs: 15 * 60 * 1000, // 15 minutes
        max: 100, // limit each IP to 100 requests per windowMs
        message: {
            error: 'Too many requests',
            message: 'Rate limit exceeded. Please try again later.'
        },
        standardHeaders: true,
        legacyHeaders: false,
        keyGenerator: (req) => {
            // Use API key or user ID for rate limiting if available
            if (req.apiKey) {
                return `api_key:${req.apiKey}`;
            }
            if (req.user?.id) {
                return `user:${req.user.id}`;
            }
            return req.ip;
        },
        skip: (req) => {
            // Skip rate limiting for master API key
            return req.isMasterKey;
        }
    };

    return rateLimit({ ...defaultOptions, ...options });
};

/**
 * Combined Authentication Middleware
 * Tries API key first, then JWT
 */
const authenticate = async (req, res, next) => {
    const apiKey = req.headers['x-api-key'];
    const authHeader = req.headers['authorization'];

    if (apiKey) {
        return apiKeyAuth(req, res, next);
    }
    
    if (authHeader?.startsWith('Bearer ')) {
        const token = authHeader.replace('Bearer ', '');
        
        // Check if it's an API key or JWT
        if (token.startsWith('sk-')) {
            req.headers['x-api-key'] = token;
            return apiKeyAuth(req, res, next);
        } else {
            return await jwtAuth(req, res, next);
        }
    }

    return res.status(401).json({
        error: 'Authentication required',
        message: 'Please provide either an API key (X-API-Key header) or JWT token (Authorization header)'
    });
};

/**
 * Optional Authentication Middleware
 * Authenticates if credentials provided, but doesn't require them
 */
const optionalAuth = async (req, res, next) => {
    const apiKey = req.headers['x-api-key'];
    const authHeader = req.headers['authorization'];

    if (!apiKey && !authHeader) {
        return next();
    }

    await authenticate(req, res, next);
};

module.exports = {
    apiKeyAuth,
    jwtAuth,
    requireRole,
    requirePermission,
    createRateLimit,
    authenticate,
    optionalAuth
};
/**
 * Validation Middleware
 * Request validation and sanitization
 */

const logger = require('../utils/logger');
const Helpers = require('../utils/helpers');

class ValidationMiddleware {
    /**
     * Validate request body against schema
     * @param {Object} schema - Validation schema
     * @returns {Function} Middleware function
     */
    validateBody(schema) {
        return (req, res, next) => {
            try {
                const validation = this.validateObject(req.body, schema);
                
                if (!validation.isValid) {
                    return res.status(400).json({
                        success: false,
                        error: 'Validation failed',
                        code: 'VALIDATION_ERROR',
                        details: validation.errors
                    });
                }

                // Sanitize and set validated data
                req.validatedBody = validation.data;
                next();

            } catch (error) {
                logger.error('Body validation error:', error);
                res.status(500).json({
                    success: false,
                    error: 'Validation service error',
                    code: 'VALIDATION_SERVICE_ERROR'
                });
            }
        };
    }

    /**
     * Validate query parameters against schema
     * @param {Object} schema - Validation schema
     * @returns {Function} Middleware function
     */
    validateQuery(schema) {
        return (req, res, next) => {
            try {
                const validation = this.validateObject(req.query, schema);
                
                if (!validation.isValid) {
                    return res.status(400).json({
                        success: false,
                        error: 'Query validation failed',
                        code: 'QUERY_VALIDATION_ERROR',
                        details: validation.errors
                    });
                }

                req.validatedQuery = validation.data;
                next();

            } catch (error) {
                logger.error('Query validation error:', error);
                res.status(500).json({
                    success: false,
                    error: 'Validation service error',
                    code: 'VALIDATION_SERVICE_ERROR'
                });
            }
        };
    }

    /**
     * Validate route parameters against schema
     * @param {Object} schema - Validation schema
     * @returns {Function} Middleware function
     */
    validateParams(schema) {
        return (req, res, next) => {
            try {
                const validation = this.validateObject(req.params, schema);
                
                if (!validation.isValid) {
                    return res.status(400).json({
                        success: false,
                        error: 'Parameter validation failed',
                        code: 'PARAM_VALIDATION_ERROR',
                        details: validation.errors
                    });
                }

                req.validatedParams = validation.data;
                next();

            } catch (error) {
                logger.error('Parameter validation error:', error);
                res.status(500).json({
                    success: false,
                    error: 'Validation service error',
                    code: 'VALIDATION_SERVICE_ERROR'
                });
            }
        };
    }

    /**
     * Validate file uploads
     * @param {Object} options - File validation options
     * @returns {Function} Middleware function
     */
    validateFiles(options = {}) {
        const {
            maxSize = 10 * 1024 * 1024, // 10MB
            allowedTypes = ['image/jpeg', 'image/png', 'image/gif', 'application/pdf'],
            maxFiles = 5,
            required = false
        } = options;

        return (req, res, next) => {
            try {
                const files = req.files || [];
                
                if (required && files.length === 0) {
                    return res.status(400).json({
                        success: false,
                        error: 'Files are required',
                        code: 'FILES_REQUIRED'
                    });
                }

                if (files.length > maxFiles) {
                    return res.status(400).json({
                        success: false,
                        error: `Maximum ${maxFiles} files allowed`,
                        code: 'TOO_MANY_FILES'
                    });
                }

                const errors = [];
                const validatedFiles = [];

                for (const file of files) {
                    const fileErrors = this.validateFile(file, { maxSize, allowedTypes });
                    if (fileErrors.length > 0) {
                        errors.push({
                            filename: file.originalname,
                            errors: fileErrors
                        });
                    } else {
                        validatedFiles.push(file);
                    }
                }

                if (errors.length > 0) {
                    return res.status(400).json({
                        success: false,
                        error: 'File validation failed',
                        code: 'FILE_VALIDATION_ERROR',
                        details: errors
                    });
                }

                req.validatedFiles = validatedFiles;
                next();

            } catch (error) {
                logger.error('File validation error:', error);
                res.status(500).json({
                    success: false,
                    error: 'File validation service error',
                    code: 'FILE_VALIDATION_SERVICE_ERROR'
                });
            }
        };
    }

    /**
     * Validate WhatsApp message data
     * @returns {Function} Middleware function
     */
    validateWhatsAppMessage() {
        const schema = {
            to: {
                type: 'string',
                required: true,
                validator: (value) => Helpers.isValidPhoneNumber(value)
            },
            type: {
                type: 'string',
                required: true,
                enum: ['text', 'image', 'video', 'audio', 'document', 'location', 'contact', 'template']
            },
            content: {
                type: 'object',
                required: true
            }
        };

        return this.validateBody(schema);
    }

    /**
     * Validate webhook data
     * @returns {Function} Middleware function
     */
    validateWebhook() {
        const schema = {
            event: {
                type: 'string',
                required: true,
                enum: ['message', 'status', 'connection', 'qr']
            },
            userId: {
                type: 'string',
                required: true
            },
            data: {
                type: 'object',
                required: true
            },
            timestamp: {
                type: 'string',
                required: false
            }
        };

        return this.validateBody(schema);
    }

    /**
     * Validate object against schema
     * @param {Object} obj - Object to validate
     * @param {Object} schema - Validation schema
     * @returns {Object} Validation result
     */
    validateObject(obj, schema) {
        const errors = [];
        const data = {};

        // Check required fields
        for (const [field, rules] of Object.entries(schema)) {
            const value = obj[field];
            const fieldErrors = this.validateField(field, value, rules);
            
            if (fieldErrors.length > 0) {
                errors.push(...fieldErrors);
            } else {
                // Sanitize and set the value
                data[field] = this.sanitizeValue(value, rules);
            }
        }

        return {
            isValid: errors.length === 0,
            errors,
            data
        };
    }

    /**
     * Validate individual field
     * @param {string} field - Field name
     * @param {*} value - Field value
     * @param {Object} rules - Validation rules
     * @returns {Array} Validation errors
     */
    validateField(field, value, rules) {
        const errors = [];

        // Check if required
        if (rules.required && (value === undefined || value === null || value === '')) {
            errors.push({
                field,
                message: `${field} is required`,
                code: 'REQUIRED'
            });
            return errors;
        }

        // Skip validation if value is not provided and not required
        if (value === undefined || value === null) {
            return errors;
        }

        // Type validation
        if (rules.type && !this.validateType(value, rules.type)) {
            errors.push({
                field,
                message: `${field} must be of type ${rules.type}`,
                code: 'INVALID_TYPE'
            });
        }

        // Enum validation
        if (rules.enum && !rules.enum.includes(value)) {
            errors.push({
                field,
                message: `${field} must be one of: ${rules.enum.join(', ')}`,
                code: 'INVALID_ENUM'
            });
        }

        // Length validation
        if (rules.minLength && value.length < rules.minLength) {
            errors.push({
                field,
                message: `${field} must be at least ${rules.minLength} characters`,
                code: 'MIN_LENGTH'
            });
        }

        if (rules.maxLength && value.length > rules.maxLength) {
            errors.push({
                field,
                message: `${field} must be at most ${rules.maxLength} characters`,
                code: 'MAX_LENGTH'
            });
        }

        // Numeric validation
        if (rules.min !== undefined && value < rules.min) {
            errors.push({
                field,
                message: `${field} must be at least ${rules.min}`,
                code: 'MIN_VALUE'
            });
        }

        if (rules.max !== undefined && value > rules.max) {
            errors.push({
                field,
                message: `${field} must be at most ${rules.max}`,
                code: 'MAX_VALUE'
            });
        }

        // Pattern validation
        if (rules.pattern && !rules.pattern.test(value)) {
            errors.push({
                field,
                message: `${field} format is invalid`,
                code: 'INVALID_PATTERN'
            });
        }

        // Custom validator
        if (rules.validator && !rules.validator(value)) {
            errors.push({
                field,
                message: rules.validatorMessage || `${field} is invalid`,
                code: 'CUSTOM_VALIDATION'
            });
        }

        return errors;
    }

    /**
     * Validate type
     * @param {*} value - Value to validate
     * @param {string} type - Expected type
     * @returns {boolean} Is valid type
     */
    validateType(value, type) {
        switch (type) {
            case 'string':
                return typeof value === 'string';
            case 'number':
                return typeof value === 'number' && !isNaN(value);
            case 'boolean':
                return typeof value === 'boolean';
            case 'array':
                return Array.isArray(value);
            case 'object':
                return typeof value === 'object' && value !== null && !Array.isArray(value);
            case 'email':
                return typeof value === 'string' && Helpers.isValidEmail(value);
            case 'phone':
                return typeof value === 'string' && Helpers.isValidPhoneNumber(value);
            case 'url':
                try {
                    new URL(value);
                    return true;
                } catch {
                    return false;
                }
            case 'uuid':
                const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
                return typeof value === 'string' && uuidRegex.test(value);
            case 'date':
                return !isNaN(Date.parse(value));
            default:
                return true;
        }
    }

    /**
     * Sanitize value based on rules
     * @param {*} value - Value to sanitize
     * @param {Object} rules - Sanitization rules
     * @returns {*} Sanitized value
     */
    sanitizeValue(value, rules) {
        if (value === undefined || value === null) {
            return rules.default || value;
        }

        // String sanitization
        if (typeof value === 'string') {
            if (rules.trim !== false) {
                value = value.trim();
            }
            
            if (rules.lowercase) {
                value = value.toLowerCase();
            }
            
            if (rules.uppercase) {
                value = value.toUpperCase();
            }
            
            if (rules.escape) {
                value = Helpers.escapeHtml(value);
            }
        }

        // Number sanitization
        if (rules.type === 'number' && typeof value === 'string') {
            const parsed = parseFloat(value);
            if (!isNaN(parsed)) {
                value = parsed;
            }
        }

        // Boolean sanitization
        if (rules.type === 'boolean' && typeof value === 'string') {
            value = value.toLowerCase() === 'true' || value === '1';
        }

        return value;
    }

    /**
     * Validate file
     * @param {Object} file - File object
     * @param {Object} options - Validation options
     * @returns {Array} Validation errors
     */
    validateFile(file, options = {}) {
        const errors = [];
        const { maxSize, allowedTypes } = options;

        // Size validation
        if (maxSize && file.size > maxSize) {
            errors.push({
                message: `File size exceeds ${Helpers.formatFileSize(maxSize)}`,
                code: 'FILE_TOO_LARGE'
            });
        }

        // Type validation
        if (allowedTypes && !allowedTypes.includes(file.mimetype)) {
            errors.push({
                message: `File type ${file.mimetype} is not allowed`,
                code: 'INVALID_FILE_TYPE'
            });
        }

        // Filename validation
        if (!file.originalname || file.originalname.trim() === '') {
            errors.push({
                message: 'Filename is required',
                code: 'MISSING_FILENAME'
            });
        }

        return errors;
    }

    /**
     * Sanitize request data
     * @returns {Function} Middleware function
     */
    sanitizeRequest() {
        return (req, res, next) => {
            try {
                // Sanitize body
                if (req.body) {
                    req.body = this.sanitizeObject(req.body);
                }

                // Sanitize query
                if (req.query) {
                    req.query = this.sanitizeObject(req.query);
                }

                // Sanitize params
                if (req.params) {
                    req.params = this.sanitizeObject(req.params);
                }

                next();

            } catch (error) {
                logger.error('Request sanitization error:', error);
                next(); // Continue on error
            }
        };
    }

    /**
     * Sanitize object recursively
     * @param {Object} obj - Object to sanitize
     * @returns {Object} Sanitized object
     */
    sanitizeObject(obj) {
        if (typeof obj !== 'object' || obj === null) {
            return obj;
        }

        if (Array.isArray(obj)) {
            return obj.map(item => this.sanitizeObject(item));
        }

        const sanitized = {};
        for (const [key, value] of Object.entries(obj)) {
            const sanitizedKey = this.sanitizeString(key);
            sanitized[sanitizedKey] = typeof value === 'string' 
                ? this.sanitizeString(value)
                : this.sanitizeObject(value);
        }

        return sanitized;
    }

    /**
     * Sanitize string
     * @param {string} str - String to sanitize
     * @returns {string} Sanitized string
     */
    sanitizeString(str) {
        if (typeof str !== 'string') {
            return str;
        }

        // Remove null bytes
        str = str.replace(/\0/g, '');
        
        // Trim whitespace
        str = str.trim();
        
        // Remove control characters except newlines and tabs
        str = str.replace(/[\x00-\x08\x0B\x0C\x0E-\x1F\x7F]/g, '');
        
        return str;
    }

    /**
     * Create validation schema for common patterns
     */
    static schemas = {
        phoneNumber: {
            type: 'phone',
            required: true,
            trim: true
        },
        email: {
            type: 'email',
            required: true,
            trim: true,
            lowercase: true
        },
        userId: {
            type: 'string',
            required: true,
            pattern: /^[a-zA-Z0-9_-]+$/,
            minLength: 1,
            maxLength: 50
        },
        messageText: {
            type: 'string',
            required: true,
            trim: true,
            maxLength: 4096
        },
        pagination: {
            page: {
                type: 'number',
                min: 1,
                default: 1
            },
            limit: {
                type: 'number',
                min: 1,
                max: 100,
                default: 20
            }
        }
    };
}

module.exports = new ValidationMiddleware();
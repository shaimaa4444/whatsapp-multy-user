/**
 * Helper Utilities
 * Common utility functions for the WhatsApp Gateway
 */

const crypto = require('crypto');
const fs = require('fs').promises;
const path = require('path');
const mime = require('mime-types');
const { fromBuffer } = require('file-type');
const logger = require('./logger');

class Helpers {
    /**
     * Generate a unique ID
     * @param {number} length - Length of the ID
     * @returns {string} Unique ID
     */
    static generateId(length = 16) {
        return crypto.randomBytes(length).toString('hex');
    }

    /**
     * Generate a UUID v4
     * @returns {string} UUID
     */
    static generateUUID() {
        return crypto.randomUUID();
    }

    /**
     * Hash a string using SHA256
     * @param {string} text - Text to hash
     * @returns {string} Hashed text
     */
    static hashString(text) {
        return crypto.createHash('sha256').update(text).digest('hex');
    }

    /**
     * Validate phone number format
     * @param {string} phoneNumber - Phone number to validate
     * @returns {boolean} Is valid
     */
    static isValidPhoneNumber(phoneNumber) {
        // Remove all non-digit characters
        const cleaned = phoneNumber.replace(/\D/g, '');
        
        // Check if it's a valid length (7-15 digits)
        if (cleaned.length < 7 || cleaned.length > 15) {
            return false;
        }

        // Check if it starts with a valid country code pattern
        const validPatterns = [
            /^\d{7,15}$/, // Basic pattern
            /^[1-9]\d{6,14}$/, // No leading zero
        ];

        return validPatterns.some(pattern => pattern.test(cleaned));
    }

    /**
     * Format phone number for WhatsApp
     * @param {string} phoneNumber - Phone number to format
     * @returns {string} Formatted phone number
     */
    static formatPhoneNumber(phoneNumber) {
        // Remove all non-digit characters
        let cleaned = phoneNumber.replace(/\D/g, '');
        
        // Add country code if missing
        if (!cleaned.startsWith('966') && cleaned.length === 9) {
            cleaned = '966' + cleaned;
        }
        
        return cleaned + '@s.whatsapp.net';
    }

    /**
     * Extract phone number from WhatsApp JID
     * @param {string} jid - WhatsApp JID
     * @returns {string} Phone number
     */
    static extractPhoneNumber(jid) {
        return jid.split('@')[0];
    }

    /**
     * Validate email format
     * @param {string} email - Email to validate
     * @returns {boolean} Is valid
     */
    static isValidEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    }

    /**
     * Sanitize filename
     * @param {string} filename - Filename to sanitize
     * @returns {string} Sanitized filename
     */
    static sanitizeFilename(filename) {
        return filename
            .replace(/[^a-zA-Z0-9.-]/g, '_')
            .replace(/_{2,}/g, '_')
            .replace(/^_|_$/g, '');
    }

    /**
     * Get file extension from filename
     * @param {string} filename - Filename
     * @returns {string} File extension
     */
    static getFileExtension(filename) {
        return path.extname(filename).toLowerCase();
    }

    /**
     * Get MIME type from filename
     * @param {string} filename - Filename
     * @returns {string} MIME type
     */
    static getMimeType(filename) {
        return mime.lookup(filename) || 'application/octet-stream';
    }

    /**
     * Detect file type from buffer
     * @param {Buffer} buffer - File buffer
     * @returns {Promise<Object>} File type info
     */
    static async detectFileType(buffer) {
        try {
            const fileType = await fromBuffer(buffer);
            return fileType || { ext: 'bin', mime: 'application/octet-stream' };
        } catch (error) {
            logger.error('Error detecting file type:', error);
            return { ext: 'bin', mime: 'application/octet-stream' };
        }
    }

    /**
     * Format file size in human readable format
     * @param {number} bytes - File size in bytes
     * @returns {string} Formatted size
     */
    static formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    }

    /**
     * Check if file size is within limit
     * @param {number} size - File size in bytes
     * @param {number} limit - Size limit in bytes
     * @returns {boolean} Is within limit
     */
    static isFileSizeValid(size, limit) {
        return size <= limit;
    }

    /**
     * Sleep for specified milliseconds
     * @param {number} ms - Milliseconds to sleep
     * @returns {Promise} Promise that resolves after sleep
     */
    static sleep(ms) {
        return new Promise(resolve => setTimeout(resolve, ms));
    }

    /**
     * Retry function with exponential backoff
     * @param {Function} fn - Function to retry
     * @param {number} maxRetries - Maximum number of retries
     * @param {number} baseDelay - Base delay in milliseconds
     * @returns {Promise} Promise that resolves with function result
     */
    static async retry(fn, maxRetries = 3, baseDelay = 1000) {
        let lastError;
        
        for (let i = 0; i <= maxRetries; i++) {
            try {
                return await fn();
            } catch (error) {
                lastError = error;
                
                if (i === maxRetries) {
                    throw lastError;
                }
                
                const delay = baseDelay * Math.pow(2, i);
                logger.warn(`Retry attempt ${i + 1}/${maxRetries + 1} failed, retrying in ${delay}ms:`, error.message);
                await this.sleep(delay);
            }
        }
        
        throw lastError;
    }

    /**
     * Debounce function
     * @param {Function} func - Function to debounce
     * @param {number} wait - Wait time in milliseconds
     * @returns {Function} Debounced function
     */
    static debounce(func, wait) {
        let timeout;
        return function executedFunction(...args) {
            const later = () => {
                clearTimeout(timeout);
                func(...args);
            };
            clearTimeout(timeout);
            timeout = setTimeout(later, wait);
        };
    }

    /**
     * Throttle function
     * @param {Function} func - Function to throttle
     * @param {number} limit - Time limit in milliseconds
     * @returns {Function} Throttled function
     */
    static throttle(func, limit) {
        let inThrottle;
        return function executedFunction(...args) {
            if (!inThrottle) {
                func.apply(this, args);
                inThrottle = true;
                setTimeout(() => inThrottle = false, limit);
            }
        };
    }

    /**
     * Deep clone an object
     * @param {Object} obj - Object to clone
     * @returns {Object} Cloned object
     */
    static deepClone(obj) {
        if (obj === null || typeof obj !== 'object') {
            return obj;
        }
        
        if (obj instanceof Date) {
            return new Date(obj.getTime());
        }
        
        if (obj instanceof Array) {
            return obj.map(item => this.deepClone(item));
        }
        
        if (typeof obj === 'object') {
            const cloned = {};
            for (const key in obj) {
                if (obj.hasOwnProperty(key)) {
                    cloned[key] = this.deepClone(obj[key]);
                }
            }
            return cloned;
        }
    }

    /**
     * Merge objects deeply
     * @param {Object} target - Target object
     * @param {Object} source - Source object
     * @returns {Object} Merged object
     */
    static deepMerge(target, source) {
        const result = { ...target };
        
        for (const key in source) {
            if (source.hasOwnProperty(key)) {
                if (typeof source[key] === 'object' && source[key] !== null && !Array.isArray(source[key])) {
                    result[key] = this.deepMerge(result[key] || {}, source[key]);
                } else {
                    result[key] = source[key];
                }
            }
        }
        
        return result;
    }

    /**
     * Check if object is empty
     * @param {Object} obj - Object to check
     * @returns {boolean} Is empty
     */
    static isEmpty(obj) {
        if (obj == null) return true;
        if (Array.isArray(obj) || typeof obj === 'string') return obj.length === 0;
        return Object.keys(obj).length === 0;
    }

    /**
     * Convert string to camelCase
     * @param {string} str - String to convert
     * @returns {string} CamelCase string
     */
    static toCamelCase(str) {
        return str.replace(/([-_][a-z])/g, group =>
            group.toUpperCase().replace('-', '').replace('_', '')
        );
    }

    /**
     * Convert string to snake_case
     * @param {string} str - String to convert
     * @returns {string} Snake_case string
     */
    static toSnakeCase(str) {
        return str.replace(/([A-Z])/g, '_$1').toLowerCase().replace(/^_/, '');
    }

    /**
     * Truncate string to specified length
     * @param {string} str - String to truncate
     * @param {number} length - Maximum length
     * @param {string} suffix - Suffix to add
     * @returns {string} Truncated string
     */
    static truncate(str, length, suffix = '...') {
        if (str.length <= length) return str;
        return str.substring(0, length - suffix.length) + suffix;
    }

    /**
     * Escape HTML characters
     * @param {string} text - Text to escape
     * @returns {string} Escaped text
     */
    static escapeHtml(text) {
        const map = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        };
        return text.replace(/[&<>"']/g, m => map[m]);
    }

    /**
     * Parse JSON safely
     * @param {string} jsonString - JSON string to parse
     * @param {*} defaultValue - Default value if parsing fails
     * @returns {*} Parsed object or default value
     */
    static safeJsonParse(jsonString, defaultValue = null) {
        try {
            return JSON.parse(jsonString);
        } catch (error) {
            logger.warn('Failed to parse JSON:', error.message);
            return defaultValue;
        }
    }

    /**
     * Stringify JSON safely
     * @param {*} obj - Object to stringify
     * @param {string} defaultValue - Default value if stringifying fails
     * @returns {string} JSON string or default value
     */
    static safeJsonStringify(obj, defaultValue = '{}') {
        try {
            return JSON.stringify(obj);
        } catch (error) {
            logger.warn('Failed to stringify JSON:', error.message);
            return defaultValue;
        }
    }

    /**
     * Get current timestamp
     * @returns {number} Current timestamp
     */
    static now() {
        return Date.now();
    }

    /**
     * Get current ISO string
     * @returns {string} Current ISO string
     */
    static nowISO() {
        return new Date().toISOString();
    }

    /**
     * Format date
     * @param {Date|string|number} date - Date to format
     * @param {string} format - Format string
     * @returns {string} Formatted date
     */
    static formatDate(date, format = 'YYYY-MM-DD HH:mm:ss') {
        const d = new Date(date);
        
        const year = d.getFullYear();
        const month = String(d.getMonth() + 1).padStart(2, '0');
        const day = String(d.getDate()).padStart(2, '0');
        const hours = String(d.getHours()).padStart(2, '0');
        const minutes = String(d.getMinutes()).padStart(2, '0');
        const seconds = String(d.getSeconds()).padStart(2, '0');
        
        return format
            .replace('YYYY', year)
            .replace('MM', month)
            .replace('DD', day)
            .replace('HH', hours)
            .replace('mm', minutes)
            .replace('ss', seconds);
    }

    /**
     * Check if file exists
     * @param {string} filePath - File path to check
     * @returns {Promise<boolean>} File exists
     */
    static async fileExists(filePath) {
        try {
            await fs.access(filePath);
            return true;
        } catch {
            return false;
        }
    }

    /**
     * Ensure directory exists
     * @param {string} dirPath - Directory path
     * @returns {Promise<void>}
     */
    static async ensureDir(dirPath) {
        try {
            await fs.mkdir(dirPath, { recursive: true });
        } catch (error) {
            if (error.code !== 'EEXIST') {
                throw error;
            }
        }
    }

    /**
     * Remove file safely
     * @param {string} filePath - File path to remove
     * @returns {Promise<boolean>} Success
     */
    static async removeFile(filePath) {
        try {
            await fs.unlink(filePath);
            return true;
        } catch (error) {
            if (error.code !== 'ENOENT') {
                logger.error('Error removing file:', error);
            }
            return false;
        }
    }
}

module.exports = Helpers;
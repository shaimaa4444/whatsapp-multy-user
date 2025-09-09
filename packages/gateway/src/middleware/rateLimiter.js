/**
 * Rate Limiter Middleware
 * Advanced rate limiting with multiple strategies
 */

const redis = require('redis');
const logger = require('../utils/logger');
const config = require('../../config/config');

class RateLimiter {
    constructor() {
        this.redisClient = null;
        this.useRedis = config.redis.host && config.redis.host !== 'localhost' || process.env.USE_REDIS === 'true';
        this.memoryStore = new Map(); // Fallback to memory
        this.initializeRedis();
    }

    async initializeRedis() {
        if (!this.useRedis) return;

        try {
            this.redisClient = redis.createClient({
                host: config.redis.host,
                port: config.redis.port,
                password: config.redis.password,
                db: config.redis.db
            });

            this.redisClient.on('error', (error) => {
                logger.error('Redis rate limiter error:', error);
                this.useRedis = false;
            });

            await this.redisClient.connect();
            logger.info('Rate limiter Redis connection established');

        } catch (error) {
            logger.error('Failed to connect rate limiter to Redis:', error);
            this.useRedis = false;
        }
    }

    /**
     * Token bucket rate limiter
     * @param {Object} options - Rate limiting options
     * @returns {Function} Middleware function
     */
    tokenBucket(options = {}) {
        const {
            capacity = 100,
            refillRate = 10,
            refillPeriod = 60000, // 1 minute
            keyGenerator = (req) => req.ip,
            skipSuccessfulRequests = false,
            skipFailedRequests = false
        } = options;

        return async (req, res, next) => {
            try {
                const key = `rate_limit:token_bucket:${keyGenerator(req)}`;
                const now = Date.now();

                let bucket;
                if (this.useRedis && this.redisClient) {
                    bucket = await this.getTokenBucketRedis(key, capacity, refillRate, refillPeriod, now);
                } else {
                    bucket = this.getTokenBucketMemory(key, capacity, refillRate, refillPeriod, now);
                }

                if (bucket.tokens < 1) {
                    const retryAfter = Math.ceil((refillPeriod - (now - bucket.lastRefill)) / 1000);
                    
                    logger.security('Token bucket rate limit exceeded', {
                        key: keyGenerator(req),
                        tokens: bucket.tokens,
                        capacity,
                        ip: req.ip
                    });

                    return res.status(429).json({
                        success: false,
                        error: 'Rate limit exceeded',
                        code: 'RATE_LIMIT_EXCEEDED',
                        retryAfter,
                        limit: capacity,
                        remaining: 0
                    });
                }

                // Consume a token
                bucket.tokens -= 1;
                await this.saveTokenBucket(key, bucket);

                // Add rate limit headers
                res.set({
                    'X-RateLimit-Limit': capacity,
                    'X-RateLimit-Remaining': Math.floor(bucket.tokens),
                    'X-RateLimit-Reset': new Date(bucket.lastRefill + refillPeriod).toISOString()
                });

                // Handle response tracking
                if (!skipSuccessfulRequests || !skipFailedRequests) {
                    const originalSend = res.send;
                    res.send = function(data) {
                        const statusCode = res.statusCode;
                        const isSuccess = statusCode >= 200 && statusCode < 300;
                        const isFailed = statusCode >= 400;

                        if ((isSuccess && skipSuccessfulRequests) || (isFailed && skipFailedRequests)) {
                            // Refund the token
                            bucket.tokens = Math.min(bucket.tokens + 1, capacity);
                        }

                        return originalSend.call(this, data);
                    };
                }

                next();

            } catch (error) {
                logger.error('Token bucket rate limiter error:', error);
                next(); // Continue on error
            }
        };
    }

    /**
     * Sliding window rate limiter
     * @param {Object} options - Rate limiting options
     * @returns {Function} Middleware function
     */
    slidingWindow(options = {}) {
        const {
            windowMs = 60000, // 1 minute
            maxRequests = 100,
            keyGenerator = (req) => req.ip
        } = options;

        return async (req, res, next) => {
            try {
                const key = `rate_limit:sliding_window:${keyGenerator(req)}`;
                const now = Date.now();
                const windowStart = now - windowMs;

                let requests;
                if (this.useRedis && this.redisClient) {
                    requests = await this.getSlidingWindowRedis(key, windowStart, now);
                } else {
                    requests = this.getSlidingWindowMemory(key, windowStart, now);
                }

                if (requests >= maxRequests) {
                    const retryAfter = Math.ceil(windowMs / 1000);
                    
                    logger.security('Sliding window rate limit exceeded', {
                        key: keyGenerator(req),
                        requests,
                        maxRequests,
                        windowMs,
                        ip: req.ip
                    });

                    return res.status(429).json({
                        success: false,
                        error: 'Rate limit exceeded',
                        code: 'RATE_LIMIT_EXCEEDED',
                        retryAfter,
                        limit: maxRequests,
                        remaining: 0
                    });
                }

                // Add current request
                await this.addSlidingWindowRequest(key, now, windowMs);

                // Add rate limit headers
                res.set({
                    'X-RateLimit-Limit': maxRequests,
                    'X-RateLimit-Remaining': Math.max(0, maxRequests - requests - 1),
                    'X-RateLimit-Reset': new Date(now + windowMs).toISOString()
                });

                next();

            } catch (error) {
                logger.error('Sliding window rate limiter error:', error);
                next(); // Continue on error
            }
        };
    }

    /**
     * Fixed window rate limiter
     * @param {Object} options - Rate limiting options
     * @returns {Function} Middleware function
     */
    fixedWindow(options = {}) {
        const {
            windowMs = 60000, // 1 minute
            maxRequests = 100,
            keyGenerator = (req) => req.ip
        } = options;

        return async (req, res, next) => {
            try {
                const now = Date.now();
                const windowStart = Math.floor(now / windowMs) * windowMs;
                const key = `rate_limit:fixed_window:${keyGenerator(req)}:${windowStart}`;

                let requests;
                if (this.useRedis && this.redisClient) {
                    requests = await this.getFixedWindowRedis(key, windowMs);
                } else {
                    requests = this.getFixedWindowMemory(key, windowStart, windowMs);
                }

                if (requests >= maxRequests) {
                    const retryAfter = Math.ceil((windowStart + windowMs - now) / 1000);
                    
                    logger.security('Fixed window rate limit exceeded', {
                        key: keyGenerator(req),
                        requests,
                        maxRequests,
                        windowStart,
                        ip: req.ip
                    });

                    return res.status(429).json({
                        success: false,
                        error: 'Rate limit exceeded',
                        code: 'RATE_LIMIT_EXCEEDED',
                        retryAfter,
                        limit: maxRequests,
                        remaining: 0
                    });
                }

                // Increment counter
                await this.incrementFixedWindow(key, windowMs);

                // Add rate limit headers
                res.set({
                    'X-RateLimit-Limit': maxRequests,
                    'X-RateLimit-Remaining': Math.max(0, maxRequests - requests - 1),
                    'X-RateLimit-Reset': new Date(windowStart + windowMs).toISOString()
                });

                next();

            } catch (error) {
                logger.error('Fixed window rate limiter error:', error);
                next(); // Continue on error
            }
        };
    }

    /**
     * Adaptive rate limiter based on system load
     * @param {Object} options - Rate limiting options
     * @returns {Function} Middleware function
     */
    adaptive(options = {}) {
        const {
            baseLimit = 100,
            windowMs = 60000,
            keyGenerator = (req) => req.ip,
            loadThresholds = {
                low: 0.3,
                medium: 0.6,
                high: 0.8
            },
            limitMultipliers = {
                low: 1.5,
                medium: 1.0,
                high: 0.5,
                critical: 0.2
            }
        } = options;

        return async (req, res, next) => {
            try {
                const systemLoad = await this.getSystemLoad();
                const currentLimit = this.calculateAdaptiveLimit(baseLimit, systemLoad, loadThresholds, limitMultipliers);

                // Use sliding window with adaptive limit
                const slidingWindowLimiter = this.slidingWindow({
                    windowMs,
                    maxRequests: currentLimit,
                    keyGenerator
                });

                // Add system load headers
                res.set({
                    'X-System-Load': systemLoad.toFixed(2),
                    'X-Adaptive-Limit': currentLimit
                });

                return slidingWindowLimiter(req, res, next);

            } catch (error) {
                logger.error('Adaptive rate limiter error:', error);
                next(); // Continue on error
            }
        };
    }

    // Redis implementations
    async getTokenBucketRedis(key, capacity, refillRate, refillPeriod, now) {
        const data = await this.redisClient.get(key);
        let bucket;

        if (data) {
            bucket = JSON.parse(data);
            // Refill tokens based on time passed
            const timePassed = now - bucket.lastRefill;
            const tokensToAdd = Math.floor((timePassed / refillPeriod) * refillRate);
            bucket.tokens = Math.min(bucket.tokens + tokensToAdd, capacity);
            bucket.lastRefill = now;
        } else {
            bucket = {
                tokens: capacity,
                lastRefill: now
            };
        }

        return bucket;
    }

    async saveTokenBucket(key, bucket) {
        if (this.useRedis && this.redisClient) {
            await this.redisClient.setEx(key, 3600, JSON.stringify(bucket)); // 1 hour TTL
        } else {
            this.memoryStore.set(key, bucket);
        }
    }

    async getSlidingWindowRedis(key, windowStart, now) {
        // Use Redis sorted set to store timestamps
        await this.redisClient.zRemRangeByScore(key, 0, windowStart);
        return await this.redisClient.zCard(key);
    }

    async addSlidingWindowRequest(key, timestamp, windowMs) {
        if (this.useRedis && this.redisClient) {
            await this.redisClient.zAdd(key, [{ score: timestamp, value: timestamp.toString() }]);
            await this.redisClient.expire(key, Math.ceil(windowMs / 1000));
        } else {
            if (!this.memoryStore.has(key)) {
                this.memoryStore.set(key, []);
            }
            this.memoryStore.get(key).push(timestamp);
        }
    }

    async getFixedWindowRedis(key, windowMs) {
        const count = await this.redisClient.get(key);
        return count ? parseInt(count) : 0;
    }

    async incrementFixedWindow(key, windowMs) {
        if (this.useRedis && this.redisClient) {
            const result = await this.redisClient.incr(key);
            if (result === 1) {
                await this.redisClient.expire(key, Math.ceil(windowMs / 1000));
            }
        } else {
            const current = this.memoryStore.get(key) || 0;
            this.memoryStore.set(key, current + 1);
        }
    }

    // Memory implementations
    getTokenBucketMemory(key, capacity, refillRate, refillPeriod, now) {
        let bucket = this.memoryStore.get(key);

        if (bucket) {
            // Refill tokens based on time passed
            const timePassed = now - bucket.lastRefill;
            const tokensToAdd = Math.floor((timePassed / refillPeriod) * refillRate);
            bucket.tokens = Math.min(bucket.tokens + tokensToAdd, capacity);
            bucket.lastRefill = now;
        } else {
            bucket = {
                tokens: capacity,
                lastRefill: now
            };
        }

        this.memoryStore.set(key, bucket);
        return bucket;
    }

    getSlidingWindowMemory(key, windowStart, now) {
        let requests = this.memoryStore.get(key) || [];
        // Filter out old requests
        requests = requests.filter(timestamp => timestamp > windowStart);
        this.memoryStore.set(key, requests);
        return requests.length;
    }

    getFixedWindowMemory(key, windowStart, windowMs) {
        const windowKey = `${key}:${windowStart}`;
        return this.memoryStore.get(windowKey) || 0;
    }

    // Utility methods
    async getSystemLoad() {
        try {
            const os = require('os');
            const loadAvg = os.loadavg()[0]; // 1-minute load average
            const cpuCount = os.cpus().length;
            return loadAvg / cpuCount; // Normalize by CPU count
        } catch (error) {
            logger.error('Error getting system load:', error);
            return 0.5; // Default to medium load
        }
    }

    calculateAdaptiveLimit(baseLimit, systemLoad, loadThresholds, limitMultipliers) {
        let multiplier;

        if (systemLoad < loadThresholds.low) {
            multiplier = limitMultipliers.low;
        } else if (systemLoad < loadThresholds.medium) {
            multiplier = limitMultipliers.medium;
        } else if (systemLoad < loadThresholds.high) {
            multiplier = limitMultipliers.high;
        } else {
            multiplier = limitMultipliers.critical;
        }

        return Math.floor(baseLimit * multiplier);
    }

    /**
     * Clean up expired entries from memory store
     */
    cleanupMemoryStore() {
        const now = Date.now();
        const expiredKeys = [];

        for (const [key, value] of this.memoryStore.entries()) {
            if (Array.isArray(value)) {
                // Sliding window entries
                const validEntries = value.filter(timestamp => now - timestamp < 3600000); // 1 hour
                if (validEntries.length === 0) {
                    expiredKeys.push(key);
                } else {
                    this.memoryStore.set(key, validEntries);
                }
            } else if (value.lastRefill && now - value.lastRefill > 3600000) {
                // Token bucket entries
                expiredKeys.push(key);
            }
        }

        expiredKeys.forEach(key => this.memoryStore.delete(key));
        
        if (expiredKeys.length > 0) {
            logger.debug(`Cleaned up ${expiredKeys.length} expired rate limit entries`);
        }
    }

    /**
     * Get rate limit status for a key
     */
    async getStatus(key, type = 'sliding_window') {
        try {
            const fullKey = `rate_limit:${type}:${key}`;
            
            if (this.useRedis && this.redisClient) {
                const data = await this.redisClient.get(fullKey);
                return data ? JSON.parse(data) : null;
            } else {
                return this.memoryStore.get(fullKey) || null;
            }
        } catch (error) {
            logger.error('Error getting rate limit status:', error);
            return null;
        }
    }

    /**
     * Reset rate limit for a key
     */
    async reset(key, type = 'sliding_window') {
        try {
            const fullKey = `rate_limit:${type}:${key}`;
            
            if (this.useRedis && this.redisClient) {
                await this.redisClient.del(fullKey);
            } else {
                this.memoryStore.delete(fullKey);
            }
            
            logger.info(`Rate limit reset for key: ${key}`);
        } catch (error) {
            logger.error('Error resetting rate limit:', error);
        }
    }

    /**
     * Start cleanup interval
     */
    startCleanupInterval(intervalMs = 300000) { // 5 minutes
        setInterval(() => {
            this.cleanupMemoryStore();
        }, intervalMs);
    }

    /**
     * Disconnect from Redis
     */
    async disconnect() {
        if (this.redisClient) {
            await this.redisClient.disconnect();
        }
    }
}

module.exports = new RateLimiter();
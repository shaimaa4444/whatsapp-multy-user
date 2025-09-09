/**
 * Session Manager
 * Manages WhatsApp session data and persistence
 */

const fs = require('fs').promises;
const path = require('path');
const redis = require('redis');
const logger = require('./logger');
const config = require('../../config/config');

class SessionManager {
    constructor() {
        this.redisClient = null;
        this.useRedis = config.redis.host && config.redis.host !== 'localhost' || process.env.USE_REDIS === 'true';
        this.sessions = new Map(); // In-memory fallback
    }

    async initialize() {
        try {
            if (this.useRedis) {
                await this.initializeRedis();
            }
            logger.info('Session Manager initialized successfully');
        } catch (error) {
            logger.error('Failed to initialize Session Manager:', error);
            this.useRedis = false;
            logger.warn('Falling back to in-memory session storage');
        }
    }

    async initializeRedis() {
        try {
            this.redisClient = redis.createClient({
                host: config.redis.host,
                port: config.redis.port,
                password: config.redis.password,
                db: config.redis.db,
                retryDelayOnFailover: 100,
                enableReadyCheck: false,
                maxRetriesPerRequest: null
            });

            this.redisClient.on('error', (error) => {
                logger.error('Redis error:', error);
            });

            this.redisClient.on('connect', () => {
                logger.info('Connected to Redis');
            });

            this.redisClient.on('disconnect', () => {
                logger.warn('Disconnected from Redis');
            });

            await this.redisClient.connect();
            
            // Test connection
            await this.redisClient.ping();
            logger.info('Redis connection established successfully');

        } catch (error) {
            logger.error('Failed to connect to Redis:', error);
            throw error;
        }
    }

    async saveSession(userId, sessionData) {
        try {
            const key = this.getSessionKey(userId);
            const data = {
                ...sessionData,
                updatedAt: new Date().toISOString()
            };

            if (this.useRedis && this.redisClient) {
                await this.redisClient.setEx(
                    key,
                    config.redis.ttl,
                    JSON.stringify(data)
                );
            } else {
                this.sessions.set(userId, data);
            }

            logger.debug(`Session saved for user: ${userId}`);

        } catch (error) {
            logger.error(`Failed to save session for user ${userId}:`, error);
            throw error;
        }
    }

    async getSession(userId) {
        try {
            const key = this.getSessionKey(userId);

            if (this.useRedis && this.redisClient) {
                const data = await this.redisClient.get(key);
                return data ? JSON.parse(data) : null;
            } else {
                return this.sessions.get(userId) || null;
            }

        } catch (error) {
            logger.error(`Failed to get session for user ${userId}:`, error);
            return null;
        }
    }

    async deleteSession(userId) {
        try {
            const key = this.getSessionKey(userId);

            if (this.useRedis && this.redisClient) {
                await this.redisClient.del(key);
            } else {
                this.sessions.delete(userId);
            }

            logger.debug(`Session deleted for user: ${userId}`);

        } catch (error) {
            logger.error(`Failed to delete session for user ${userId}:`, error);
            throw error;
        }
    }

    async getAllSessions() {
        try {
            if (this.useRedis && this.redisClient) {
                const pattern = this.getSessionKey('*');
                const keys = await this.redisClient.keys(pattern);
                const sessions = {};

                for (const key of keys) {
                    const userId = key.replace(config.redis.keyPrefix + 'session:', '');
                    const data = await this.redisClient.get(key);
                    if (data) {
                        sessions[userId] = JSON.parse(data);
                    }
                }

                return sessions;
            } else {
                const sessions = {};
                for (const [userId, data] of this.sessions) {
                    sessions[userId] = data;
                }
                return sessions;
            }

        } catch (error) {
            logger.error('Failed to get all sessions:', error);
            return {};
        }
    }

    async updateSessionStatus(userId, status) {
        try {
            const session = await this.getSession(userId);
            if (session) {
                session.status = status;
                session.statusUpdatedAt = new Date().toISOString();
                await this.saveSession(userId, session);
            }
        } catch (error) {
            logger.error(`Failed to update session status for user ${userId}:`, error);
        }
    }

    async extendSessionTTL(userId, ttl = null) {
        try {
            if (!this.useRedis || !this.redisClient) return;

            const key = this.getSessionKey(userId);
            const expireTime = ttl || config.redis.ttl;
            
            await this.redisClient.expire(key, expireTime);
            logger.debug(`Session TTL extended for user: ${userId}`);

        } catch (error) {
            logger.error(`Failed to extend session TTL for user ${userId}:`, error);
        }
    }

    async cleanupExpiredSessions() {
        try {
            if (this.useRedis && this.redisClient) {
                // Redis handles TTL automatically
                return;
            }

            // Clean up in-memory sessions
            const now = new Date();
            const expiredUsers = [];

            for (const [userId, session] of this.sessions) {
                if (session.updatedAt) {
                    const updatedAt = new Date(session.updatedAt);
                    const ageInSeconds = (now - updatedAt) / 1000;
                    
                    if (ageInSeconds > config.redis.ttl) {
                        expiredUsers.push(userId);
                    }
                }
            }

            for (const userId of expiredUsers) {
                this.sessions.delete(userId);
                logger.debug(`Expired session cleaned up for user: ${userId}`);
            }

            if (expiredUsers.length > 0) {
                logger.info(`Cleaned up ${expiredUsers.length} expired sessions`);
            }

        } catch (error) {
            logger.error('Failed to cleanup expired sessions:', error);
        }
    }

    async getActiveSessionsCount() {
        try {
            if (this.useRedis && this.redisClient) {
                const pattern = this.getSessionKey('*');
                const keys = await this.redisClient.keys(pattern);
                return keys.length;
            } else {
                return this.sessions.size;
            }
        } catch (error) {
            logger.error('Failed to get active sessions count:', error);
            return 0;
        }
    }

    async saveConnectionState(userId, state) {
        try {
            const key = this.getConnectionStateKey(userId);
            
            if (this.useRedis && this.redisClient) {
                await this.redisClient.setEx(
                    key,
                    config.redis.ttl,
                    JSON.stringify(state)
                );
            } else {
                // For in-memory storage, we'll use the same sessions map
                const session = this.sessions.get(userId) || {};
                session.connectionState = state;
                this.sessions.set(userId, session);
            }

            logger.debug(`Connection state saved for user: ${userId}`);

        } catch (error) {
            logger.error(`Failed to save connection state for user ${userId}:`, error);
        }
    }

    async getConnectionState(userId) {
        try {
            const key = this.getConnectionStateKey(userId);

            if (this.useRedis && this.redisClient) {
                const data = await this.redisClient.get(key);
                return data ? JSON.parse(data) : null;
            } else {
                const session = this.sessions.get(userId);
                return session?.connectionState || null;
            }

        } catch (error) {
            logger.error(`Failed to get connection state for user ${userId}:`, error);
            return null;
        }
    }

    async deleteConnectionState(userId) {
        try {
            const key = this.getConnectionStateKey(userId);

            if (this.useRedis && this.redisClient) {
                await this.redisClient.del(key);
            } else {
                const session = this.sessions.get(userId);
                if (session) {
                    delete session.connectionState;
                }
            }

            logger.debug(`Connection state deleted for user: ${userId}`);

        } catch (error) {
            logger.error(`Failed to delete connection state for user ${userId}:`, error);
        }
    }

    getSessionKey(userId) {
        return `${config.redis.keyPrefix}session:${userId}`;
    }

    getConnectionStateKey(userId) {
        return `${config.redis.keyPrefix}connection:${userId}`;
    }

    async disconnect() {
        try {
            if (this.redisClient) {
                await this.redisClient.disconnect();
                logger.info('Disconnected from Redis');
            }
        } catch (error) {
            logger.error('Error disconnecting from Redis:', error);
        }
    }

    // Health check method
    async isHealthy() {
        try {
            if (this.useRedis && this.redisClient) {
                await this.redisClient.ping();
                return { status: 'healthy', storage: 'redis' };
            } else {
                return { status: 'healthy', storage: 'memory' };
            }
        } catch (error) {
            return { status: 'unhealthy', error: error.message };
        }
    }
}

module.exports = SessionManager;
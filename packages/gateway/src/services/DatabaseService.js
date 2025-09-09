/**
 * Database Service
 * Handles database operations for WhatsApp Gateway
 */

const sqlite3 = require('sqlite3').verbose();
const { open } = require('sqlite');
const path = require('path');
const logger = require('../utils/logger');
const config = require('../../config/config');

class DatabaseService {
    constructor() {
        this.db = null;
        this.isInitialized = false;
    }

    /**
     * Initialize database connection
     */
    async initialize() {
        try {
            const dbPath = path.join(config.database.path, 'gateway.db');
            
            this.db = await open({
                filename: dbPath,
                driver: sqlite3.Database
            });

            // Enable foreign keys
            await this.db.exec('PRAGMA foreign_keys = ON');
            
            // Create tables
            await this.createTables();
            
            this.isInitialized = true;
            logger.info('Database service initialized successfully');
            
        } catch (error) {
            logger.error('Error initializing database service:', error);
            throw error;
        }
    }

    /**
     * Create database tables
     */
    async createTables() {
        try {
            // WhatsApp connections table
            await this.db.exec(`
                CREATE TABLE IF NOT EXISTS whatsapp_connections (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    connection_id TEXT UNIQUE NOT NULL,
                    phone_number TEXT,
                    name TEXT,
                    status TEXT NOT NULL DEFAULT 'disconnected',
                    connected_at DATETIME,
                    disconnected_at DATETIME,
                    last_activity DATETIME,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            `);

            // Messages table
            await this.db.exec(`
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    message_id TEXT NOT NULL,
                    chat_id TEXT NOT NULL,
                    from_jid TEXT NOT NULL,
                    from_me BOOLEAN NOT NULL DEFAULT 0,
                    participant TEXT,
                    message_type TEXT NOT NULL,
                    content TEXT,
                    media_url TEXT,
                    media_type TEXT,
                    media_size INTEGER,
                    caption TEXT,
                    timestamp BIGINT NOT NULL,
                    status TEXT DEFAULT 'sent',
                    is_forwarded BOOLEAN DEFAULT 0,
                    reply_to TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, message_id)
                )
            `);

            // Chats table
            await this.db.exec(`
                CREATE TABLE IF NOT EXISTS chats (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    chat_id TEXT NOT NULL,
                    name TEXT,
                    is_group BOOLEAN DEFAULT 0,
                    participant_count INTEGER DEFAULT 0,
                    last_message_time BIGINT,
                    last_message_content TEXT,
                    unread_count INTEGER DEFAULT 0,
                    is_archived BOOLEAN DEFAULT 0,
                    is_pinned BOOLEAN DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, chat_id)
                )
            `);

            // Contacts table
            await this.db.exec(`
                CREATE TABLE IF NOT EXISTS contacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    contact_id TEXT NOT NULL,
                    name TEXT,
                    notify_name TEXT,
                    phone_number TEXT,
                    profile_picture_url TEXT,
                    status TEXT,
                    is_business BOOLEAN DEFAULT 0,
                    is_blocked BOOLEAN DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, contact_id)
                )
            `);

            // Groups table
            await this.db.exec(`
                CREATE TABLE IF NOT EXISTS groups (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    group_id TEXT NOT NULL,
                    name TEXT NOT NULL,
                    description TEXT,
                    owner TEXT,
                    participant_count INTEGER DEFAULT 0,
                    created_by TEXT,
                    group_created_at BIGINT,
                    is_admin BOOLEAN DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, group_id)
                )
            `);

            // Group participants table
            await this.db.exec(`
                CREATE TABLE IF NOT EXISTS group_participants (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    group_id TEXT NOT NULL,
                    participant_id TEXT NOT NULL,
                    role TEXT DEFAULT 'member',
                    joined_at BIGINT,
                    added_by TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, group_id, participant_id)
                )
            `);

            // Message analytics table
            await this.db.exec(`
                CREATE TABLE IF NOT EXISTS message_analytics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    date DATE NOT NULL,
                    messages_sent INTEGER DEFAULT 0,
                    messages_received INTEGER DEFAULT 0,
                    media_sent INTEGER DEFAULT 0,
                    media_received INTEGER DEFAULT 0,
                    unique_chats INTEGER DEFAULT 0,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(user_id, date)
                )
            `);

            // Create indexes for better performance
            await this.db.exec(`
                CREATE INDEX IF NOT EXISTS idx_messages_user_chat ON messages(user_id, chat_id);
                CREATE INDEX IF NOT EXISTS idx_messages_timestamp ON messages(timestamp);
                CREATE INDEX IF NOT EXISTS idx_chats_user_id ON chats(user_id);
                CREATE INDEX IF NOT EXISTS idx_contacts_user_id ON contacts(user_id);
                CREATE INDEX IF NOT EXISTS idx_groups_user_id ON groups(user_id);
                CREATE INDEX IF NOT EXISTS idx_analytics_user_date ON message_analytics(user_id, date);
            `);

            logger.info('Database tables created successfully');
            
        } catch (error) {
            logger.error('Error creating database tables:', error);
            throw error;
        }
    }

    /**
     * Save WhatsApp connection
     */
    async saveWhatsAppConnection(userId, connectionData) {
        try {
            const {
                connectionId,
                phoneNumber,
                name,
                status,
                connectedAt
            } = connectionData;

            await this.db.run(`
                INSERT OR REPLACE INTO whatsapp_connections 
                (user_id, connection_id, phone_number, name, status, connected_at, last_activity, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            `, [userId, connectionId, phoneNumber, name, status, connectedAt, new Date()]);

            logger.info(`WhatsApp connection saved for user ${userId}`);
            
        } catch (error) {
            logger.error(`Error saving WhatsApp connection for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Update WhatsApp connection
     */
    async updateWhatsAppConnection(userId, updateData) {
        try {
            const fields = [];
            const values = [];

            Object.entries(updateData).forEach(([key, value]) => {
                if (key === 'disconnectedAt') {
                    fields.push('disconnected_at = ?');
                } else if (key === 'lastActivity') {
                    fields.push('last_activity = ?');
                } else {
                    fields.push(`${key} = ?`);
                }
                values.push(value);
            });

            fields.push('updated_at = CURRENT_TIMESTAMP');
            values.push(userId);

            await this.db.run(`
                UPDATE whatsapp_connections 
                SET ${fields.join(', ')}
                WHERE user_id = ?
            `, values);

            logger.info(`WhatsApp connection updated for user ${userId}`);
            
        } catch (error) {
            logger.error(`Error updating WhatsApp connection for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Save message
     */
    async saveMessage(userId, messageData) {
        try {
            const {
                id: messageId,
                from,
                fromMe,
                timestamp,
                type,
                content,
                participant
            } = messageData;

            const chatId = from;
            let contentText = null;
            let mediaUrl = null;
            let mediaType = null;
            let mediaSize = null;
            let caption = null;

            if (content) {
                if (typeof content === 'string') {
                    contentText = content;
                } else if (content.text) {
                    contentText = content.text;
                } else {
                    contentText = JSON.stringify(content);
                    
                    if (content.url) mediaUrl = content.url;
                    if (content.type) mediaType = content.type;
                    if (content.size) mediaSize = content.size;
                    if (content.caption) caption = content.caption;
                }
            }

            await this.db.run(`
                INSERT OR REPLACE INTO messages 
                (user_id, message_id, chat_id, from_jid, from_me, participant, message_type, 
                 content, media_url, media_type, media_size, caption, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            `, [
                userId, messageId, chatId, from, fromMe ? 1 : 0, participant,
                type, contentText, mediaUrl, mediaType, mediaSize, caption, timestamp
            ]);

            // Update chat last message
            await this.updateChatLastMessage(userId, chatId, contentText || caption, timestamp);

            // Update analytics
            await this.updateMessageAnalytics(userId, fromMe);

            logger.debug(`Message saved for user ${userId}`, { messageId, type });
            
        } catch (error) {
            logger.error(`Error saving message for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Update chat last message
     */
    async updateChatLastMessage(userId, chatId, content, timestamp) {
        try {
            await this.db.run(`
                INSERT OR REPLACE INTO chats 
                (user_id, chat_id, last_message_time, last_message_content, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            `, [userId, chatId, timestamp, content]);
            
        } catch (error) {
            logger.error(`Error updating chat last message for user ${userId}:`, error);
        }
    }

    /**
     * Update message analytics
     */
    async updateMessageAnalytics(userId, fromMe) {
        try {
            const today = new Date().toISOString().split('T')[0];
            const field = fromMe ? 'messages_sent' : 'messages_received';

            await this.db.run(`
                INSERT INTO message_analytics (user_id, date, ${field})
                VALUES (?, ?, 1)
                ON CONFLICT(user_id, date) DO UPDATE SET
                ${field} = ${field} + 1,
                updated_at = CURRENT_TIMESTAMP
            `, [userId, today]);
            
        } catch (error) {
            logger.error(`Error updating message analytics for user ${userId}:`, error);
        }
    }

    /**
     * Save chat
     */
    async saveChat(userId, chatData) {
        try {
            const {
                id: chatId,
                name,
                isGroup,
                participantCount,
                lastMessageTime,
                unreadCount
            } = chatData;

            await this.db.run(`
                INSERT OR REPLACE INTO chats 
                (user_id, chat_id, name, is_group, participant_count, 
                 last_message_time, unread_count, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            `, [
                userId, chatId, name, isGroup ? 1 : 0, 
                participantCount || 0, lastMessageTime, unreadCount || 0
            ]);

            logger.debug(`Chat saved for user ${userId}`, { chatId, name });
            
        } catch (error) {
            logger.error(`Error saving chat for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Save contact
     */
    async saveContact(userId, contactData) {
        try {
            const {
                id: contactId,
                name,
                notify,
                number,
                profilePictureUrl,
                status,
                isBusiness
            } = contactData;

            await this.db.run(`
                INSERT OR REPLACE INTO contacts 
                (user_id, contact_id, name, notify_name, phone_number, 
                 profile_picture_url, status, is_business, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            `, [
                userId, contactId, name, notify, number,
                profilePictureUrl, status, isBusiness ? 1 : 0
            ]);

            logger.debug(`Contact saved for user ${userId}`, { contactId, name });
            
        } catch (error) {
            logger.error(`Error saving contact for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Save group
     */
    async saveGroup(userId, groupData) {
        try {
            const {
                id: groupId,
                subject: name,
                desc: description,
                owner,
                participants,
                creation,
                subjectOwner
            } = groupData;

            const participantCount = participants ? participants.length : 0;
            const isAdmin = participants ? 
                participants.some(p => p.id === userId && (p.admin === 'admin' || p.admin === 'superadmin')) : false;

            await this.db.run(`
                INSERT OR REPLACE INTO groups 
                (user_id, group_id, name, description, owner, participant_count, 
                 created_by, group_created_at, is_admin, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            `, [
                userId, groupId, name, description, owner, participantCount,
                subjectOwner, creation, isAdmin ? 1 : 0
            ]);

            // Save participants
            if (participants) {
                for (const participant of participants) {
                    await this.saveGroupParticipant(userId, groupId, participant);
                }
            }

            logger.debug(`Group saved for user ${userId}`, { groupId, name });
            
        } catch (error) {
            logger.error(`Error saving group for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Save group participant
     */
    async saveGroupParticipant(userId, groupId, participantData) {
        try {
            const {
                id: participantId,
                admin,
                isAdmin,
                isSuperAdmin
            } = participantData;

            let role = 'member';
            if (admin === 'superadmin' || isSuperAdmin) {
                role = 'superadmin';
            } else if (admin === 'admin' || isAdmin) {
                role = 'admin';
            }

            await this.db.run(`
                INSERT OR REPLACE INTO group_participants 
                (user_id, group_id, participant_id, role)
                VALUES (?, ?, ?, ?)
            `, [userId, groupId, participantId, role]);
            
        } catch (error) {
            logger.error(`Error saving group participant for user ${userId}:`, error);
        }
    }

    /**
     * Get user chats
     */
    async getUserChats(userId, options = {}) {
        try {
            const {
                limit = 50,
                offset = 0,
                search = '',
                includeArchived = false
            } = options;

            let query = `
                SELECT * FROM chats 
                WHERE user_id = ?
            `;
            const params = [userId];

            if (search) {
                query += ` AND name LIKE ?`;
                params.push(`%${search}%`);
            }

            if (!includeArchived) {
                query += ` AND is_archived = 0`;
            }

            query += ` ORDER BY last_message_time DESC LIMIT ? OFFSET ?`;
            params.push(limit, offset);

            const chats = await this.db.all(query, params);
            return chats;
            
        } catch (error) {
            logger.error(`Error getting chats for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Get chat messages
     */
    async getChatMessages(userId, chatId, options = {}) {
        try {
            const {
                limit = 50,
                offset = 0,
                before = null,
                after = null
            } = options;

            let query = `
                SELECT * FROM messages 
                WHERE user_id = ? AND chat_id = ?
            `;
            const params = [userId, chatId];

            if (before) {
                query += ` AND timestamp < ?`;
                params.push(before);
            }

            if (after) {
                query += ` AND timestamp > ?`;
                params.push(after);
            }

            query += ` ORDER BY timestamp DESC LIMIT ? OFFSET ?`;
            params.push(limit, offset);

            const messages = await this.db.all(query, params);
            return messages.reverse(); // Return in chronological order
            
        } catch (error) {
            logger.error(`Error getting chat messages for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Get user contacts
     */
    async getUserContacts(userId, options = {}) {
        try {
            const {
                limit = 100,
                offset = 0,
                search = ''
            } = options;

            let query = `
                SELECT * FROM contacts 
                WHERE user_id = ?
            `;
            const params = [userId];

            if (search) {
                query += ` AND (name LIKE ? OR notify_name LIKE ? OR phone_number LIKE ?)`;
                const searchPattern = `%${search}%`;
                params.push(searchPattern, searchPattern, searchPattern);
            }

            query += ` ORDER BY name ASC LIMIT ? OFFSET ?`;
            params.push(limit, offset);

            const contacts = await this.db.all(query, params);
            return contacts;
            
        } catch (error) {
            logger.error(`Error getting contacts for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Get message analytics
     */
    async getMessageAnalytics(userId, options = {}) {
        try {
            const {
                startDate = null,
                endDate = null,
                period = 'day'
            } = options;

            let query = `
                SELECT * FROM message_analytics 
                WHERE user_id = ?
            `;
            const params = [userId];

            if (startDate) {
                query += ` AND date >= ?`;
                params.push(startDate);
            }

            if (endDate) {
                query += ` AND date <= ?`;
                params.push(endDate);
            }

            query += ` ORDER BY date DESC`;

            const analytics = await this.db.all(query, params);
            return analytics;
            
        } catch (error) {
            logger.error(`Error getting message analytics for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Close database connection
     */
    async close() {
        try {
            if (this.db) {
                await this.db.close();
                this.db = null;
                this.isInitialized = false;
                logger.info('Database connection closed');
            }
        } catch (error) {
            logger.error('Error closing database connection:', error);
            throw error;
        }
    }
}

module.exports = DatabaseService;
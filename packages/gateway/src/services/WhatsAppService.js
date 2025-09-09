/**
 * WhatsApp Service
 * Core service for managing WhatsApp connections and operations
 */

const { makeWASocket, DisconnectReason, useMultiFileAuthState, fetchLatestBaileysVersion } = require('@whiskeysockets/baileys');
const { Boom } = require('@hapi/boom');
const pino = require('pino');
const QRCode = require('qrcode');
const fs = require('fs').promises;
const path = require('path');
const EventEmitter = require('events');
const logger = require('../utils/logger');
const config = require('../../config/config');
const DatabaseService = require('./DatabaseService');
const AIService = require('./AIService');
const FileService = require('./FileService');

class WhatsAppService extends EventEmitter {
    constructor() {
        super();
        this.connections = new Map(); // userId -> connection info
        this.qrCodes = new Map(); // userId -> QR code data
        this.authStates = new Map(); // userId -> auth state
        this.reconnectAttempts = new Map(); // userId -> attempt count
        this.maxReconnectAttempts = 5;
        this.reconnectDelay = 5000; // 5 seconds
        
        // Initialize services
        this.dbService = new DatabaseService();
        this.aiService = new AIService();
        this.fileService = new FileService();
        
        // Bind methods
        this.handleConnection = this.handleConnection.bind(this);
        this.handleDisconnection = this.handleDisconnection.bind(this);
        this.handleMessage = this.handleMessage.bind(this);
        
        logger.info('WhatsApp Service initialized');
    }

    /**
     * Initialize WhatsApp connection for a user
     */
    async initializeConnection(userId, options = {}) {
        try {
            logger.info(`Initializing WhatsApp connection for user ${userId}`);
            
            // Check if user already has an active connection
            if (this.connections.has(userId)) {
                const existingConnection = this.connections.get(userId);
                if (existingConnection.socket && existingConnection.socket.ws.readyState === 1) {
                    return {
                        status: 'already_connected',
                        connectionId: existingConnection.id,
                        user: existingConnection.user
                    };
                }
            }

            // Create auth directory for user
            const authDir = path.join(config.whatsapp.authPath, userId.toString());
            await fs.mkdir(authDir, { recursive: true });

            // Get auth state
            const { state, saveCreds } = await useMultiFileAuthState(authDir);
            this.authStates.set(userId, { state, saveCreds });

            // Get latest Baileys version
            const { version, isLatest } = await fetchLatestBaileysVersion();
            logger.info(`Using Baileys version ${version}, isLatest: ${isLatest}`);

            // Create socket
            const socket = makeWASocket({
                version,
                logger: pino({ level: 'silent' }),
                printQRInTerminal: false,
                auth: state,
                browser: ['SaaS AI WhatsApp', 'Chrome', '1.0.0'],
                generateHighQualityLinkPreview: true,
                ...options
            });

            // Store connection info
            const connectionInfo = {
                id: `conn_${userId}_${Date.now()}`,
                userId,
                socket,
                status: 'connecting',
                createdAt: new Date(),
                lastActivity: new Date(),
                user: null,
                qrCode: null
            };

            this.connections.set(userId, connectionInfo);

            // Set up event handlers
            this.setupEventHandlers(userId, socket, saveCreds);

            return {
                status: 'connecting',
                connectionId: connectionInfo.id,
                message: 'Connection initialized, waiting for QR scan or authentication'
            };

        } catch (error) {
            logger.error(`Error initializing WhatsApp connection for user ${userId}:`, error);
            throw new Error(`Failed to initialize WhatsApp connection: ${error.message}`);
        }
    }

    /**
     * Set up event handlers for WhatsApp socket
     */
    setupEventHandlers(userId, socket, saveCreds) {
        // Connection updates
        socket.ev.on('connection.update', async (update) => {
            await this.handleConnectionUpdate(userId, update);
        });

        // Credentials update
        socket.ev.on('creds.update', saveCreds);

        // Messages
        socket.ev.on('messages.upsert', async (messageUpdate) => {
            await this.handleMessagesUpsert(userId, messageUpdate);
        });

        // Message updates (read, delivered, etc.)
        socket.ev.on('messages.update', async (messageUpdates) => {
            await this.handleMessagesUpdate(userId, messageUpdates);
        });

        // Presence updates
        socket.ev.on('presence.update', async (presenceUpdate) => {
            await this.handlePresenceUpdate(userId, presenceUpdate);
        });

        // Chats
        socket.ev.on('chats.upsert', async (chats) => {
            await this.handleChatsUpsert(userId, chats);
        });

        // Contacts
        socket.ev.on('contacts.upsert', async (contacts) => {
            await this.handleContactsUpsert(userId, contacts);
        });

        // Groups
        socket.ev.on('groups.upsert', async (groups) => {
            await this.handleGroupsUpsert(userId, groups);
        });
    }

    /**
     * Handle connection updates
     */
    async handleConnectionUpdate(userId, update) {
        const { connection, lastDisconnect, qr } = update;
        const connectionInfo = this.connections.get(userId);

        if (!connectionInfo) return;

        try {
            if (qr) {
                // Generate QR code
                const qrCodeData = await QRCode.toDataURL(qr);
                this.qrCodes.set(userId, {
                    qr: qrCodeData,
                    timestamp: new Date()
                });
                
                connectionInfo.qrCode = qrCodeData;
                connectionInfo.status = 'qr_generated';
                
                logger.info(`QR code generated for user ${userId}`);
                this.emit('qr_generated', { userId, qrCode: qrCodeData });
            }

            if (connection === 'close') {
                const shouldReconnect = lastDisconnect?.error?.output?.statusCode !== DisconnectReason.loggedOut;
                
                if (shouldReconnect) {
                    await this.handleReconnection(userId);
                } else {
                    await this.handleLogout(userId);
                }
            } else if (connection === 'open') {
                await this.handleConnection(userId);
            }

        } catch (error) {
            logger.error(`Error handling connection update for user ${userId}:`, error);
        }
    }

    /**
     * Handle successful connection
     */
    async handleConnection(userId) {
        try {
            const connectionInfo = this.connections.get(userId);
            if (!connectionInfo) return;

            const socket = connectionInfo.socket;
            const user = socket.user;

            connectionInfo.status = 'connected';
            connectionInfo.user = user;
            connectionInfo.lastActivity = new Date();

            // Clear QR code
            this.qrCodes.delete(userId);
            connectionInfo.qrCode = null;

            // Reset reconnect attempts
            this.reconnectAttempts.delete(userId);

            // Save connection to database
            await this.dbService.saveWhatsAppConnection(userId, {
                connectionId: connectionInfo.id,
                phoneNumber: user.id.replace('@s.whatsapp.net', ''),
                name: user.name || user.notify,
                status: 'connected',
                connectedAt: new Date()
            });

            logger.info(`WhatsApp connected successfully for user ${userId}`, {
                phoneNumber: user.id,
                name: user.name
            });

            this.emit('connected', { userId, user, connectionId: connectionInfo.id });

        } catch (error) {
            logger.error(`Error handling connection for user ${userId}:`, error);
        }
    }

    /**
     * Handle disconnection and reconnection logic
     */
    async handleReconnection(userId) {
        try {
            const attempts = this.reconnectAttempts.get(userId) || 0;
            
            if (attempts >= this.maxReconnectAttempts) {
                logger.warn(`Max reconnection attempts reached for user ${userId}`);
                await this.disconnect(userId);
                return;
            }

            this.reconnectAttempts.set(userId, attempts + 1);
            
            logger.info(`Attempting to reconnect user ${userId} (attempt ${attempts + 1}/${this.maxReconnectAttempts})`);
            
            // Wait before reconnecting
            await new Promise(resolve => setTimeout(resolve, this.reconnectDelay));
            
            // Reinitialize connection
            await this.initializeConnection(userId);

        } catch (error) {
            logger.error(`Error during reconnection for user ${userId}:`, error);
        }
    }

    /**
     * Handle logout
     */
    async handleLogout(userId) {
        try {
            logger.info(`User ${userId} logged out from WhatsApp`);
            
            // Clean up connection
            await this.disconnect(userId);
            
            // Remove auth state
            const authDir = path.join(config.whatsapp.authPath, userId.toString());
            try {
                await fs.rmdir(authDir, { recursive: true });
            } catch (error) {
                logger.warn(`Error removing auth directory for user ${userId}:`, error);
            }

            this.emit('logged_out', { userId });

        } catch (error) {
            logger.error(`Error handling logout for user ${userId}:`, error);
        }
    }

    /**
     * Handle incoming messages
     */
    async handleMessagesUpsert(userId, messageUpdate) {
        try {
            const { messages, type } = messageUpdate;
            
            for (const message of messages) {
                if (type === 'notify') {
                    await this.processIncomingMessage(userId, message);
                }
            }

        } catch (error) {
            logger.error(`Error handling messages for user ${userId}:`, error);
        }
    }

    /**
     * Process incoming message
     */
    async processIncomingMessage(userId, message) {
        try {
            const connectionInfo = this.connections.get(userId);
            if (!connectionInfo) return;

            // Extract message info
            const messageInfo = {
                id: message.key.id,
                from: message.key.remoteJid,
                fromMe: message.key.fromMe,
                timestamp: message.messageTimestamp,
                type: Object.keys(message.message || {})[0],
                content: this.extractMessageContent(message),
                participant: message.key.participant
            };

            // Save message to database
            await this.dbService.saveMessage(userId, messageInfo);

            // Process with AI if enabled
            if (config.ai.enabled && !messageInfo.fromMe) {
                await this.processWithAI(userId, messageInfo);
            }

            // Update last activity
            connectionInfo.lastActivity = new Date();

            this.emit('message_received', { userId, message: messageInfo });

        } catch (error) {
            logger.error(`Error processing incoming message for user ${userId}:`, error);
        }
    }

    /**
     * Extract message content based on type
     */
    extractMessageContent(message) {
        const msg = message.message;
        if (!msg) return null;

        if (msg.conversation) {
            return { text: msg.conversation };
        }
        
        if (msg.extendedTextMessage) {
            return { text: msg.extendedTextMessage.text };
        }
        
        if (msg.imageMessage) {
            return {
                type: 'image',
                caption: msg.imageMessage.caption,
                mimetype: msg.imageMessage.mimetype,
                url: msg.imageMessage.url
            };
        }
        
        if (msg.videoMessage) {
            return {
                type: 'video',
                caption: msg.videoMessage.caption,
                mimetype: msg.videoMessage.mimetype,
                url: msg.videoMessage.url
            };
        }
        
        if (msg.audioMessage) {
            return {
                type: 'audio',
                mimetype: msg.audioMessage.mimetype,
                url: msg.audioMessage.url,
                duration: msg.audioMessage.seconds
            };
        }
        
        if (msg.documentMessage) {
            return {
                type: 'document',
                filename: msg.documentMessage.fileName,
                mimetype: msg.documentMessage.mimetype,
                url: msg.documentMessage.url
            };
        }
        
        if (msg.locationMessage) {
            return {
                type: 'location',
                latitude: msg.locationMessage.degreesLatitude,
                longitude: msg.locationMessage.degreesLongitude,
                name: msg.locationMessage.name,
                address: msg.locationMessage.address
            };
        }
        
        if (msg.contactMessage) {
            return {
                type: 'contact',
                displayName: msg.contactMessage.displayName,
                vcard: msg.contactMessage.vcard
            };
        }

        return { type: 'unknown', raw: msg };
    }

    /**
     * Process message with AI
     */
    async processWithAI(userId, messageInfo) {
        try {
            if (messageInfo.content?.text) {
                const aiResponse = await this.aiService.processMessage(userId, messageInfo.content.text, {
                    from: messageInfo.from,
                    context: 'whatsapp'
                });

                if (aiResponse && aiResponse.shouldReply) {
                    await this.sendTextMessage(userId, messageInfo.from, aiResponse.response);
                }
            }

        } catch (error) {
            logger.error(`Error processing message with AI for user ${userId}:`, error);
        }
    }

    /**
     * Send text message
     */
    async sendTextMessage(userId, to, text) {
        try {
            const connectionInfo = this.connections.get(userId);
            if (!connectionInfo || connectionInfo.status !== 'connected') {
                throw new Error('WhatsApp not connected');
            }

            const socket = connectionInfo.socket;
            const result = await socket.sendMessage(to, { text });

            // Save sent message
            await this.dbService.saveMessage(userId, {
                id: result.key.id,
                from: result.key.remoteJid,
                fromMe: true,
                timestamp: Date.now(),
                type: 'text',
                content: { text }
            });

            logger.info(`Text message sent from user ${userId} to ${to}`);
            
            return {
                messageId: result.key.id,
                timestamp: result.messageTimestamp,
                status: 'sent'
            };

        } catch (error) {
            logger.error(`Error sending text message for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Send media message
     */
    async sendMediaMessage(userId, to, mediaFile, caption = '') {
        try {
            const connectionInfo = this.connections.get(userId);
            if (!connectionInfo || connectionInfo.status !== 'connected') {
                throw new Error('WhatsApp not connected');
            }

            const socket = connectionInfo.socket;
            
            // Process media file
            const mediaBuffer = await fs.readFile(mediaFile.path);
            const mediaType = this.getMediaType(mediaFile.mimetype);
            
            const messageContent = {
                [mediaType]: mediaBuffer,
                mimetype: mediaFile.mimetype,
                fileName: mediaFile.originalname
            };

            if (caption) {
                messageContent.caption = caption;
            }

            const result = await socket.sendMessage(to, messageContent);

            // Save sent message
            await this.dbService.saveMessage(userId, {
                id: result.key.id,
                from: result.key.remoteJid,
                fromMe: true,
                timestamp: Date.now(),
                type: mediaType,
                content: {
                    type: mediaType,
                    filename: mediaFile.originalname,
                    mimetype: mediaFile.mimetype,
                    caption
                }
            });

            logger.info(`Media message sent from user ${userId} to ${to}`, {
                type: mediaType,
                filename: mediaFile.originalname
            });
            
            return {
                messageId: result.key.id,
                timestamp: result.messageTimestamp,
                status: 'sent'
            };

        } catch (error) {
            logger.error(`Error sending media message for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Get media type from mimetype
     */
    getMediaType(mimetype) {
        if (mimetype.startsWith('image/')) return 'image';
        if (mimetype.startsWith('video/')) return 'video';
        if (mimetype.startsWith('audio/')) return 'audio';
        return 'document';
    }

    /**
     * Get connection status
     */
    async getConnectionStatus(userId) {
        const connectionInfo = this.connections.get(userId);
        
        if (!connectionInfo) {
            return {
                status: 'disconnected',
                message: 'No active connection'
            };
        }

        return {
            status: connectionInfo.status,
            connectionId: connectionInfo.id,
            user: connectionInfo.user,
            lastActivity: connectionInfo.lastActivity,
            createdAt: connectionInfo.createdAt
        };
    }

    /**
     * Get QR code
     */
    async getQRCode(userId) {
        const qrData = this.qrCodes.get(userId);
        return qrData ? qrData.qr : null;
    }

    /**
     * Disconnect user
     */
    async disconnect(userId) {
        try {
            const connectionInfo = this.connections.get(userId);
            
            if (connectionInfo) {
                if (connectionInfo.socket) {
                    await connectionInfo.socket.logout();
                }
                
                this.connections.delete(userId);
            }

            this.qrCodes.delete(userId);
            this.authStates.delete(userId);
            this.reconnectAttempts.delete(userId);

            // Update database
            await this.dbService.updateWhatsAppConnection(userId, {
                status: 'disconnected',
                disconnectedAt: new Date()
            });

            logger.info(`WhatsApp disconnected for user ${userId}`);
            this.emit('disconnected', { userId });

        } catch (error) {
            logger.error(`Error disconnecting user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Get user chats
     */
    async getChats(userId, options = {}) {
        try {
            const connectionInfo = this.connections.get(userId);
            if (!connectionInfo || connectionInfo.status !== 'connected') {
                throw new Error('WhatsApp not connected');
            }

            return await this.dbService.getUserChats(userId, options);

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
            return await this.dbService.getChatMessages(userId, chatId, options);

        } catch (error) {
            logger.error(`Error getting chat messages for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Get contacts
     */
    async getContacts(userId, options = {}) {
        try {
            const connectionInfo = this.connections.get(userId);
            if (!connectionInfo || connectionInfo.status !== 'connected') {
                throw new Error('WhatsApp not connected');
            }

            return await this.dbService.getUserContacts(userId, options);

        } catch (error) {
            logger.error(`Error getting contacts for user ${userId}:`, error);
            throw error;
        }
    }

    /**
     * Handle other event handlers (placeholder implementations)
     */
    async handleMessagesUpdate(userId, messageUpdates) {
        // Handle message status updates (read, delivered, etc.)
    }

    async handlePresenceUpdate(userId, presenceUpdate) {
        // Handle presence updates (online, offline, typing, etc.)
    }

    async handleChatsUpsert(userId, chats) {
        // Handle new chats
        for (const chat of chats) {
            await this.dbService.saveChat(userId, chat);
        }
    }

    async handleContactsUpsert(userId, contacts) {
        // Handle new contacts
        for (const contact of contacts) {
            await this.dbService.saveContact(userId, contact);
        }
    }

    async handleGroupsUpsert(userId, groups) {
        // Handle new groups
        for (const group of groups) {
            await this.dbService.saveGroup(userId, group);
        }
    }

    /**
     * Cleanup and shutdown
     */
    async shutdown() {
        logger.info('Shutting down WhatsApp Service...');
        
        // Disconnect all users
        const userIds = Array.from(this.connections.keys());
        for (const userId of userIds) {
            try {
                await this.disconnect(userId);
            } catch (error) {
                logger.error(`Error disconnecting user ${userId} during shutdown:`, error);
            }
        }

        this.removeAllListeners();
        logger.info('WhatsApp Service shutdown complete');
    }
}

module.exports = WhatsAppService;
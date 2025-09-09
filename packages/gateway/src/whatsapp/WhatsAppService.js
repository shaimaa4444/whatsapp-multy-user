/**
 * WhatsApp Service using Baileys
 * Handles WhatsApp connections, messaging, and session management
 */

const { 
    default: makeWASocket, 
    DisconnectReason, 
    useMultiFileAuthState,
    fetchLatestBaileysVersion,
    makeCacheableSignalKeyStore,
    Browsers
} = require('@whiskeysockets/baileys');
const { Boom } = require('@hapi/boom');
const QRCode = require('qrcode');
const fs = require('fs').promises;
const path = require('path');
const EventEmitter = require('events');

const logger = require('../utils/logger');
const config = require('../../config/config');
const MessageHandler = require('../handlers/MessageHandler');
const SessionManager = require('../utils/SessionManager');

class WhatsAppService extends EventEmitter {
    constructor(io) {
        super();
        this.io = io;
        this.connections = new Map(); // userId -> connection data
        this.qrCodes = new Map(); // userId -> QR code data
        this.messageHandler = new MessageHandler(this);
        this.sessionManager = new SessionManager();
        this.isInitialized = false;
    }

    async initialize() {
        try {
            logger.info('Initializing WhatsApp Service...');
            
            // Ensure sessions directory exists
            await this.ensureDirectoryExists(config.whatsapp.sessionPath);
            
            // Initialize session manager
            await this.sessionManager.initialize();
            
            this.isInitialized = true;
            logger.info('WhatsApp Service initialized successfully');
        } catch (error) {
            logger.error('Failed to initialize WhatsApp Service:', error);
            throw error;
        }
    }

    async initializeConnection(userId) {
        try {
            logger.info(`Initializing WhatsApp connection for user: ${userId}`);

            // Check if connection already exists
            if (this.connections.has(userId)) {
                const existingConnection = this.connections.get(userId);
                if (existingConnection.socket && existingConnection.socket.user) {
                    return {
                        success: true,
                        status: 'already_connected',
                        user: existingConnection.socket.user
                    };
                }
            }

            // Create session directory for user
            const sessionPath = path.join(config.whatsapp.sessionPath, userId);
            await this.ensureDirectoryExists(sessionPath);

            // Get auth state
            const { state, saveCreds } = await useMultiFileAuthState(sessionPath);
            
            // Get latest Baileys version
            const { version, isLatest } = await fetchLatestBaileysVersion();
            logger.info(`Using Baileys version: ${version}, Latest: ${isLatest}`);

            // Create socket connection
            const socket = makeWASocket({
                version,
                auth: {
                    creds: state.creds,
                    keys: makeCacheableSignalKeyStore(state.keys, logger)
                },
                browser: Browsers.macOS(config.whatsapp.browser.name),
                printQRInTerminal: false,
                generateHighQualityLinkPreview: true,
                syncFullHistory: false,
                markOnlineOnConnect: true,
                keepAliveIntervalMs: 30000,
                connectTimeoutMs: config.whatsapp.connectionTimeout,
                defaultQueryTimeoutMs: 60000,
                emitOwnEvents: true,
                fireInitQueries: true,
                logger: logger
            });

            // Store connection data
            const connectionData = {
                socket,
                userId,
                sessionPath,
                saveCreds,
                status: 'connecting',
                connectedAt: null,
                lastSeen: new Date(),
                retryCount: 0
            };

            this.connections.set(userId, connectionData);

            // Setup event handlers
            this.setupSocketEventHandlers(socket, userId, connectionData);

            return {
                success: true,
                status: 'connecting',
                message: 'Connection initialized, waiting for QR code or authentication'
            };

        } catch (error) {
            logger.error(`Failed to initialize connection for user ${userId}:`, error);
            throw error;
        }
    }

    setupSocketEventHandlers(socket, userId, connectionData) {
        // Connection updates
        socket.ev.on('connection.update', async (update) => {
            const { connection, lastDisconnect, qr } = update;
            
            logger.info(`Connection update for user ${userId}:`, { connection, qr: !!qr });

            if (qr) {
                await this.handleQRCode(userId, qr);
            }

            if (connection === 'close') {
                await this.handleDisconnection(userId, lastDisconnect, connectionData);
            } else if (connection === 'open') {
                await this.handleSuccessfulConnection(userId, connectionData);
            }
        });

        // Credentials update
        socket.ev.on('creds.update', connectionData.saveCreds);

        // Messages
        socket.ev.on('messages.upsert', async (messageUpdate) => {
            await this.messageHandler.handleIncomingMessages(userId, messageUpdate);
        });

        // Message updates (read receipts, etc.)
        socket.ev.on('messages.update', async (messageUpdates) => {
            await this.messageHandler.handleMessageUpdates(userId, messageUpdates);
        });

        // Presence updates
        socket.ev.on('presence.update', async (presenceUpdate) => {
            this.io.to(`user-${userId}`).emit('presence-update', presenceUpdate);
        });

        // Contacts update
        socket.ev.on('contacts.update', async (contactUpdates) => {
            this.io.to(`user-${userId}`).emit('contacts-update', contactUpdates);
        });

        // Chats update
        socket.ev.on('chats.update', async (chatUpdates) => {
            this.io.to(`user-${userId}`).emit('chats-update', chatUpdates);
        });
    }

    async handleQRCode(userId, qr) {
        try {
            // Generate QR code as data URL
            const qrDataURL = await QRCode.toDataURL(qr, {
                width: 256,
                margin: 2,
                color: {
                    dark: '#000000',
                    light: '#FFFFFF'
                }
            });

            const qrData = {
                qr: qrDataURL,
                raw: qr,
                timestamp: new Date().toISOString(),
                expiresAt: new Date(Date.now() + config.whatsapp.qrTimeout).toISOString()
            };

            this.qrCodes.set(userId, qrData);

            // Emit QR code to user's room
            this.io.to(`user-${userId}`).emit('qr-code', qrData);

            logger.info(`QR code generated for user: ${userId}`);

            // Auto-expire QR code
            setTimeout(() => {
                this.qrCodes.delete(userId);
                this.io.to(`user-${userId}`).emit('qr-expired', { userId });
            }, config.whatsapp.qrTimeout);

        } catch (error) {
            logger.error(`Failed to handle QR code for user ${userId}:`, error);
        }
    }

    async handleSuccessfulConnection(userId, connectionData) {
        try {
            const socket = connectionData.socket;
            
            // Update connection status
            connectionData.status = 'connected';
            connectionData.connectedAt = new Date();
            connectionData.retryCount = 0;

            // Clear QR code
            this.qrCodes.delete(userId);

            // Get user info
            const userInfo = {
                id: socket.user.id,
                name: socket.user.name || 'Unknown',
                phone: socket.user.id.split(':')[0],
                profilePicture: null
            };

            // Try to get profile picture
            try {
                const profilePicUrl = await socket.profilePictureUrl(socket.user.id, 'image');
                userInfo.profilePicture = profilePicUrl;
            } catch (error) {
                logger.warn(`Could not fetch profile picture for user ${userId}:`, error.message);
            }

            // Save session data
            await this.sessionManager.saveSession(userId, {
                userInfo,
                connectedAt: connectionData.connectedAt,
                status: 'connected'
            });

            // Emit connection success
            this.io.to(`user-${userId}`).emit('connection-success', {
                user: userInfo,
                connectedAt: connectionData.connectedAt
            });

            logger.info(`WhatsApp connected successfully for user: ${userId}`, userInfo);

        } catch (error) {
            logger.error(`Failed to handle successful connection for user ${userId}:`, error);
        }
    }

    async handleDisconnection(userId, lastDisconnect, connectionData) {
        try {
            const reason = new Boom(lastDisconnect?.error)?.output?.statusCode;
            
            logger.info(`WhatsApp disconnected for user ${userId}, reason: ${reason}`);

            let shouldReconnect = false;
            let statusMessage = 'Disconnected';

            switch (reason) {
                case DisconnectReason.badSession:
                    statusMessage = 'Bad session, please reconnect';
                    await this.clearSession(userId);
                    break;
                    
                case DisconnectReason.connectionClosed:
                    statusMessage = 'Connection closed';
                    shouldReconnect = true;
                    break;
                    
                case DisconnectReason.connectionLost:
                    statusMessage = 'Connection lost';
                    shouldReconnect = true;
                    break;
                    
                case DisconnectReason.connectionReplaced:
                    statusMessage = 'Connection replaced by another session';
                    break;
                    
                case DisconnectReason.loggedOut:
                    statusMessage = 'Logged out';
                    await this.clearSession(userId);
                    break;
                    
                case DisconnectReason.restartRequired:
                    statusMessage = 'Restart required';
                    shouldReconnect = true;
                    break;
                    
                case DisconnectReason.timedOut:
                    statusMessage = 'Connection timed out';
                    shouldReconnect = true;
                    break;
                    
                default:
                    statusMessage = 'Unknown disconnection reason';
                    shouldReconnect = true;
            }

            // Update connection status
            connectionData.status = 'disconnected';
            connectionData.lastDisconnect = new Date();

            // Emit disconnection event
            this.io.to(`user-${userId}`).emit('connection-lost', {
                reason: statusMessage,
                shouldReconnect,
                timestamp: new Date().toISOString()
            });

            // Handle reconnection
            if (shouldReconnect && connectionData.retryCount < config.whatsapp.maxRetries) {
                connectionData.retryCount++;
                logger.info(`Attempting to reconnect user ${userId}, attempt ${connectionData.retryCount}`);
                
                setTimeout(async () => {
                    try {
                        await this.initializeConnection(userId);
                    } catch (error) {
                        logger.error(`Reconnection failed for user ${userId}:`, error);
                    }
                }, config.whatsapp.reconnectDelay);
            } else {
                // Remove connection if max retries reached
                this.connections.delete(userId);
                this.qrCodes.delete(userId);
            }

        } catch (error) {
            logger.error(`Failed to handle disconnection for user ${userId}:`, error);
        }
    }

    async sendMessage(userId, to, message, type = 'text', options = {}) {
        try {
            const connectionData = this.connections.get(userId);
            
            if (!connectionData || !connectionData.socket || connectionData.status !== 'connected') {
                throw new Error('WhatsApp not connected for this user');
            }

            const socket = connectionData.socket;
            let messageData;

            // Format recipient number
            const recipient = to.includes('@') ? to : `${to}@s.whatsapp.net`;

            switch (type) {
                case 'text':
                    messageData = { text: message };
                    break;
                    
                case 'image':
                    messageData = {
                        image: { url: message },
                        caption: options.caption || ''
                    };
                    break;
                    
                case 'video':
                    messageData = {
                        video: { url: message },
                        caption: options.caption || ''
                    };
                    break;
                    
                case 'audio':
                    messageData = {
                        audio: { url: message },
                        mimetype: 'audio/mp4'
                    };
                    break;
                    
                case 'document':
                    messageData = {
                        document: { url: message },
                        fileName: options.fileName || 'document',
                        mimetype: options.mimetype || 'application/pdf'
                    };
                    break;
                    
                default:
                    throw new Error(`Unsupported message type: ${type}`);
            }

            // Send message
            const sentMessage = await socket.sendMessage(recipient, messageData);
            
            logger.info(`Message sent from user ${userId} to ${recipient}`);
            
            return {
                success: true,
                messageId: sentMessage.key.id,
                timestamp: new Date().toISOString(),
                recipient,
                type
            };

        } catch (error) {
            logger.error(`Failed to send message for user ${userId}:`, error);
            throw error;
        }
    }

    async getConnectionStatus(userId) {
        const connectionData = this.connections.get(userId);
        
        if (!connectionData) {
            return {
                status: 'not_connected',
                connected: false
            };
        }

        return {
            status: connectionData.status,
            connected: connectionData.status === 'connected',
            connectedAt: connectionData.connectedAt,
            lastSeen: connectionData.lastSeen,
            retryCount: connectionData.retryCount,
            user: connectionData.socket?.user || null
        };
    }

    async getQRCode(userId) {
        return this.qrCodes.get(userId) || null;
    }

    async disconnect(userId) {
        try {
            const connectionData = this.connections.get(userId);
            
            if (connectionData && connectionData.socket) {
                await connectionData.socket.logout();
            }

            // Clean up
            this.connections.delete(userId);
            this.qrCodes.delete(userId);
            
            // Clear session
            await this.clearSession(userId);
            
            logger.info(`User ${userId} disconnected successfully`);
            
        } catch (error) {
            logger.error(`Failed to disconnect user ${userId}:`, error);
            throw error;
        }
    }

    async clearSession(userId) {
        try {
            const sessionPath = path.join(config.whatsapp.sessionPath, userId);
            await this.deleteDirectory(sessionPath);
            await this.sessionManager.deleteSession(userId);
            
            logger.info(`Session cleared for user: ${userId}`);
        } catch (error) {
            logger.error(`Failed to clear session for user ${userId}:`, error);
        }
    }

    async handleWebhook(userId, webhookData) {
        // Handle external webhook data
        // This can be used for integrations with other services
        logger.info(`Webhook received for user ${userId}:`, webhookData);
        
        // Emit webhook data to user's room
        this.io.to(`user-${userId}`).emit('webhook-data', webhookData);
    }

    async ensureDirectoryExists(dirPath) {
        try {
            await fs.access(dirPath);
        } catch (error) {
            await fs.mkdir(dirPath, { recursive: true });
        }
    }

    async deleteDirectory(dirPath) {
        try {
            await fs.rm(dirPath, { recursive: true, force: true });
        } catch (error) {
            logger.warn(`Failed to delete directory ${dirPath}:`, error.message);
        }
    }

    async cleanup() {
        logger.info('Cleaning up WhatsApp Service...');
        
        // Disconnect all users
        for (const [userId, connectionData] of this.connections) {
            try {
                if (connectionData.socket) {
                    await connectionData.socket.end();
                }
            } catch (error) {
                logger.error(`Failed to cleanup connection for user ${userId}:`, error);
            }
        }

        this.connections.clear();
        this.qrCodes.clear();
        
        logger.info('WhatsApp Service cleanup completed');
    }
}

module.exports = WhatsAppService;
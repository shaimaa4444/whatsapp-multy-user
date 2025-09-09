#!/usr/bin/env node

/**
 * WhatsApp Gateway Service
 * Main entry point for the WhatsApp Gateway using Baileys
 */

const express = require('express');
const { createServer } = require('http');
const { Server } = require('socket.io');
const cors = require('cors');
require('dotenv').config();

const WhatsAppService = require('./whatsapp/WhatsAppService');
const logger = require('./utils/logger');
const config = require('../config/config');

class WhatsAppGateway {
    constructor() {
        this.app = express();
        this.server = createServer(this.app);
        this.io = new Server(this.server, {
            cors: {
                origin: process.env.FRONTEND_URL || "http://localhost:3000",
                methods: ["GET", "POST"]
            }
        });
        
        this.whatsappService = new WhatsAppService(this.io);
        this.setupMiddleware();
        this.setupRoutes();
        this.setupSocketHandlers();
    }

    setupMiddleware() {
        // CORS configuration
        this.app.use(cors({
            origin: process.env.FRONTEND_URL || "http://localhost:3000",
            credentials: true
        }));

        // Body parsing middleware
        this.app.use(express.json({ limit: '50mb' }));
        this.app.use(express.urlencoded({ extended: true, limit: '50mb' }));

        // Request logging
        this.app.use((req, res, next) => {
            logger.info(`${req.method} ${req.path}`, {
                ip: req.ip,
                userAgent: req.get('User-Agent')
            });
            next();
        });
    }

    setupRoutes() {
        // Health check endpoint
        this.app.get('/health', (req, res) => {
            res.json({
                status: 'healthy',
                timestamp: new Date().toISOString(),
                service: 'WhatsApp Gateway',
                version: '1.0.0'
            });
        });

        // WhatsApp connection routes
        this.app.post('/connect', async (req, res) => {
            try {
                const { userId } = req.body;
                if (!userId) {
                    return res.status(400).json({ error: 'User ID is required' });
                }

                const result = await this.whatsappService.initializeConnection(userId);
                res.json(result);
            } catch (error) {
                logger.error('Connection error:', error);
                res.status(500).json({ error: 'Failed to initialize connection' });
            }
        });

        // Disconnect WhatsApp
        this.app.post('/disconnect', async (req, res) => {
            try {
                const { userId } = req.body;
                if (!userId) {
                    return res.status(400).json({ error: 'User ID is required' });
                }

                await this.whatsappService.disconnect(userId);
                res.json({ success: true, message: 'Disconnected successfully' });
            } catch (error) {
                logger.error('Disconnect error:', error);
                res.status(500).json({ error: 'Failed to disconnect' });
            }
        });

        // Send message endpoint
        this.app.post('/send-message', async (req, res) => {
            try {
                const { userId, to, message, type = 'text' } = req.body;
                
                if (!userId || !to || !message) {
                    return res.status(400).json({ 
                        error: 'User ID, recipient, and message are required' 
                    });
                }

                const result = await this.whatsappService.sendMessage(userId, to, message, type);
                res.json(result);
            } catch (error) {
                logger.error('Send message error:', error);
                res.status(500).json({ error: 'Failed to send message' });
            }
        });

        // Get connection status
        this.app.get('/status/:userId', async (req, res) => {
            try {
                const { userId } = req.params;
                const status = await this.whatsappService.getConnectionStatus(userId);
                res.json(status);
            } catch (error) {
                logger.error('Status check error:', error);
                res.status(500).json({ error: 'Failed to get status' });
            }
        });

        // Get QR code for connection
        this.app.get('/qr/:userId', async (req, res) => {
            try {
                const { userId } = req.params;
                const qrData = await this.whatsappService.getQRCode(userId);
                
                if (!qrData) {
                    return res.status(404).json({ error: 'QR code not available' });
                }
                
                res.json(qrData);
            } catch (error) {
                logger.error('QR code error:', error);
                res.status(500).json({ error: 'Failed to get QR code' });
            }
        });

        // Webhook endpoint for external integrations
        this.app.post('/webhook/:userId', async (req, res) => {
            try {
                const { userId } = req.params;
                const webhookData = req.body;
                
                await this.whatsappService.handleWebhook(userId, webhookData);
                res.json({ success: true });
            } catch (error) {
                logger.error('Webhook error:', error);
                res.status(500).json({ error: 'Webhook processing failed' });
            }
        });
    }

    setupSocketHandlers() {
        this.io.on('connection', (socket) => {
            logger.info(`Client connected: ${socket.id}`);

            // Join user room for personalized updates
            socket.on('join-user', (userId) => {
                socket.join(`user-${userId}`);
                logger.info(`Socket ${socket.id} joined room user-${userId}`);
            });

            // Handle real-time message sending
            socket.on('send-message', async (data) => {
                try {
                    const { userId, to, message, type } = data;
                    const result = await this.whatsappService.sendMessage(userId, to, message, type);
                    socket.emit('message-sent', result);
                } catch (error) {
                    socket.emit('message-error', { error: error.message });
                }
            });

            // Handle connection requests
            socket.on('connect-whatsapp', async (data) => {
                try {
                    const { userId } = data;
                    const result = await this.whatsappService.initializeConnection(userId);
                    socket.emit('connection-status', result);
                } catch (error) {
                    socket.emit('connection-error', { error: error.message });
                }
            });

            socket.on('disconnect', () => {
                logger.info(`Client disconnected: ${socket.id}`);
            });
        });
    }

    async start() {
        const port = process.env.GATEWAY_PORT || 3001;
        
        try {
            // Initialize WhatsApp service
            await this.whatsappService.initialize();
            
            // Start server
            this.server.listen(port, () => {
                logger.info(`🚀 WhatsApp Gateway started on port ${port}`);
                logger.info(`📱 WebSocket server ready for connections`);
                logger.info(`🌐 Health check available at http://localhost:${port}/health`);
            });
        } catch (error) {
            logger.error('Failed to start WhatsApp Gateway:', error);
            process.exit(1);
        }
    }

    async stop() {
        logger.info('Shutting down WhatsApp Gateway...');
        
        try {
            await this.whatsappService.cleanup();
            this.server.close();
            logger.info('WhatsApp Gateway stopped successfully');
        } catch (error) {
            logger.error('Error during shutdown:', error);
        }
    }
}

// Handle graceful shutdown
process.on('SIGTERM', async () => {
    logger.info('SIGTERM received, shutting down gracefully');
    if (gateway) {
        await gateway.stop();
    }
    process.exit(0);
});

process.on('SIGINT', async () => {
    logger.info('SIGINT received, shutting down gracefully');
    if (gateway) {
        await gateway.stop();
    }
    process.exit(0);
});

// Start the gateway
const gateway = new WhatsAppGateway();
gateway.start().catch((error) => {
    logger.error('Failed to start gateway:', error);
    process.exit(1);
});

module.exports = WhatsAppGateway;
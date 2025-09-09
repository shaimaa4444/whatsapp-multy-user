/**
 * Webhook Routes
 * Routes for handling incoming webhooks
 */

const express = require('express');
const crypto = require('crypto');
const validation = require('../middleware/validation');
const auth = require('../middleware/auth');
const errorHandler = require('../middleware/errorHandler');
const logger = require('../utils/logger');
const config = require('../../config/config');

const router = express.Router();

/**
 * @route POST /webhooks/whatsapp
 * @desc Handle WhatsApp webhook events
 * @access Public (with signature verification)
 */
router.post('/whatsapp',
    // Raw body parser for signature verification
    express.raw({ type: 'application/json' }),
    validation.validateWebhookSignature(),
    errorHandler.asyncHandler(async (req, res) => {
        const signature = req.headers['x-whatsapp-signature'] || req.headers['x-hub-signature-256'];
        const payload = req.body;
        
        // Verify webhook signature
        if (config.webhooks.verifySignature && signature) {
            const expectedSignature = crypto
                .createHmac('sha256', config.webhooks.secret)
                .update(payload)
                .digest('hex');
            
            const providedSignature = signature.replace('sha256=', '');
            
            if (!crypto.timingSafeEqual(
                Buffer.from(expectedSignature, 'hex'),
                Buffer.from(providedSignature, 'hex')
            )) {
                logger.security('Invalid webhook signature', {
                    ip: req.ip,
                    userAgent: req.get('User-Agent'),
                    signature: providedSignature
                });
                
                return res.status(401).json({
                    success: false,
                    error: 'Invalid signature',
                    code: 'INVALID_SIGNATURE'
                });
            }
        }
        
        try {
            const data = JSON.parse(payload.toString());
            
            // Log webhook event
            logger.whatsapp('Webhook received', {
                type: 'webhook',
                event: data.event || 'unknown',
                userId: data.userId,
                timestamp: new Date().toISOString()
            });
            
            // Process webhook based on event type
            await processWebhookEvent(data);
            
            res.status(200).json({
                success: true,
                message: 'Webhook processed successfully'
            });
            
        } catch (error) {
            logger.error('Webhook processing error', {
                error: error.message,
                stack: error.stack,
                payload: payload.toString().substring(0, 1000)
            });
            
            res.status(400).json({
                success: false,
                error: 'Invalid webhook payload',
                code: 'INVALID_PAYLOAD'
            });
        }
    })
);

/**
 * @route GET /webhooks/whatsapp
 * @desc Verify WhatsApp webhook (for setup)
 * @access Public
 */
router.get('/whatsapp',
    errorHandler.asyncHandler(async (req, res) => {
        const mode = req.query['hub.mode'];
        const token = req.query['hub.verify_token'];
        const challenge = req.query['hub.challenge'];
        
        // Verify the webhook
        if (mode === 'subscribe' && token === config.webhooks.verifyToken) {
            logger.info('Webhook verified successfully');
            res.status(200).send(challenge);
        } else {
            logger.warning('Webhook verification failed', {
                mode,
                token,
                expectedToken: config.webhooks.verifyToken
            });
            res.status(403).json({
                success: false,
                error: 'Verification failed',
                code: 'VERIFICATION_FAILED'
            });
        }
    })
);

/**
 * @route POST /webhooks/stripe
 * @desc Handle Stripe webhook events
 * @access Public (with signature verification)
 */
router.post('/stripe',
    express.raw({ type: 'application/json' }),
    errorHandler.asyncHandler(async (req, res) => {
        const signature = req.headers['stripe-signature'];
        const payload = req.body;
        
        if (!signature) {
            return res.status(400).json({
                success: false,
                error: 'Missing signature',
                code: 'MISSING_SIGNATURE'
            });
        }
        
        try {
            // Verify Stripe signature
            const stripe = require('stripe')(config.stripe.secretKey);
            const event = stripe.webhooks.constructEvent(
                payload,
                signature,
                config.stripe.webhookSecret
            );
            
            logger.info('Stripe webhook received', {
                type: event.type,
                id: event.id,
                created: event.created
            });
            
            // Process Stripe event
            await processStripeEvent(event);
            
            res.status(200).json({
                success: true,
                message: 'Stripe webhook processed successfully'
            });
            
        } catch (error) {
            logger.error('Stripe webhook error', {
                error: error.message,
                signature
            });
            
            res.status(400).json({
                success: false,
                error: 'Invalid Stripe webhook',
                code: 'INVALID_STRIPE_WEBHOOK'
            });
        }
    })
);

/**
 * @route POST /webhooks/ai
 * @desc Handle AI service webhooks
 * @access Private
 */
router.post('/ai',
    auth.validateApiKey,
    validation.validateBody({
        event: {
            type: 'string',
            required: true,
            enum: ['processing_complete', 'processing_failed', 'model_updated']
        },
        userId: {
            type: 'string',
            required: true
        },
        data: {
            type: 'object',
            required: true
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const { event, userId, data } = req.validatedBody;
        
        logger.info('AI webhook received', {
            event,
            userId,
            timestamp: new Date().toISOString()
        });
        
        // Process AI event
        await processAIEvent({ event, userId, data });
        
        res.json({
            success: true,
            message: 'AI webhook processed successfully'
        });
    })
);

/**
 * @route POST /webhooks/system
 * @desc Handle system webhooks (health checks, alerts)
 * @access Private
 */
router.post('/system',
    auth.validateApiKey,
    validation.validateBody({
        type: {
            type: 'string',
            required: true,
            enum: ['health_check', 'alert', 'maintenance', 'update']
        },
        severity: {
            type: 'string',
            required: false,
            enum: ['low', 'medium', 'high', 'critical'],
            default: 'medium'
        },
        message: {
            type: 'string',
            required: true,
            maxLength: 1000
        },
        data: {
            type: 'object',
            required: false
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const { type, severity, message, data } = req.validatedBody;
        
        logger.info('System webhook received', {
            type,
            severity,
            message,
            data
        });
        
        // Process system event
        await processSystemEvent({ type, severity, message, data });
        
        res.json({
            success: true,
            message: 'System webhook processed successfully'
        });
    })
);

/**
 * Process WhatsApp webhook events
 */
async function processWebhookEvent(data) {
    const { event, userId, payload } = data;
    
    try {
        switch (event) {
            case 'message_received':
                await handleMessageReceived(userId, payload);
                break;
                
            case 'message_sent':
                await handleMessageSent(userId, payload);
                break;
                
            case 'message_delivered':
                await handleMessageDelivered(userId, payload);
                break;
                
            case 'message_read':
                await handleMessageRead(userId, payload);
                break;
                
            case 'connection_update':
                await handleConnectionUpdate(userId, payload);
                break;
                
            case 'qr_code':
                await handleQRCode(userId, payload);
                break;
                
            case 'auth_failure':
                await handleAuthFailure(userId, payload);
                break;
                
            case 'disconnected':
                await handleDisconnected(userId, payload);
                break;
                
            default:
                logger.warning('Unknown webhook event', { event, userId });
        }
    } catch (error) {
        logger.error('Webhook event processing error', {
            event,
            userId,
            error: error.message,
            stack: error.stack
        });
        throw error;
    }
}

/**
 * Process Stripe webhook events
 */
async function processStripeEvent(event) {
    try {
        switch (event.type) {
            case 'payment_intent.succeeded':
                await handlePaymentSucceeded(event.data.object);
                break;
                
            case 'payment_intent.payment_failed':
                await handlePaymentFailed(event.data.object);
                break;
                
            case 'customer.subscription.created':
                await handleSubscriptionCreated(event.data.object);
                break;
                
            case 'customer.subscription.updated':
                await handleSubscriptionUpdated(event.data.object);
                break;
                
            case 'customer.subscription.deleted':
                await handleSubscriptionCanceled(event.data.object);
                break;
                
            case 'invoice.payment_succeeded':
                await handleInvoicePaymentSucceeded(event.data.object);
                break;
                
            case 'invoice.payment_failed':
                await handleInvoicePaymentFailed(event.data.object);
                break;
                
            default:
                logger.info('Unhandled Stripe event', { type: event.type });
        }
    } catch (error) {
        logger.error('Stripe event processing error', {
            eventType: event.type,
            eventId: event.id,
            error: error.message,
            stack: error.stack
        });
        throw error;
    }
}

/**
 * Process AI service events
 */
async function processAIEvent(data) {
    const { event, userId, data: eventData } = data;
    
    try {
        switch (event) {
            case 'processing_complete':
                await handleAIProcessingComplete(userId, eventData);
                break;
                
            case 'processing_failed':
                await handleAIProcessingFailed(userId, eventData);
                break;
                
            case 'model_updated':
                await handleAIModelUpdated(userId, eventData);
                break;
                
            default:
                logger.warning('Unknown AI event', { event, userId });
        }
    } catch (error) {
        logger.error('AI event processing error', {
            event,
            userId,
            error: error.message,
            stack: error.stack
        });
        throw error;
    }
}

/**
 * Process system events
 */
async function processSystemEvent(data) {
    const { type, severity, message, data: eventData } = data;
    
    try {
        switch (type) {
            case 'health_check':
                await handleHealthCheck(eventData);
                break;
                
            case 'alert':
                await handleSystemAlert(severity, message, eventData);
                break;
                
            case 'maintenance':
                await handleMaintenanceEvent(message, eventData);
                break;
                
            case 'update':
                await handleSystemUpdate(message, eventData);
                break;
                
            default:
                logger.warning('Unknown system event', { type });
        }
    } catch (error) {
        logger.error('System event processing error', {
            type,
            error: error.message,
            stack: error.stack
        });
        throw error;
    }
}

// Event handlers (implement based on your business logic)
async function handleMessageReceived(userId, payload) {
    // Forward to backend API
    // Update message status
    // Trigger auto-responses if configured
}

async function handleMessageSent(userId, payload) {
    // Update message status in database
    // Log analytics
}

async function handleMessageDelivered(userId, payload) {
    // Update delivery status
}

async function handleMessageRead(userId, payload) {
    // Update read status
}

async function handleConnectionUpdate(userId, payload) {
    // Update connection status
    // Notify user via WebSocket
}

async function handleQRCode(userId, payload) {
    // Store QR code
    // Notify user via WebSocket
}

async function handleAuthFailure(userId, payload) {
    // Log auth failure
    // Notify user
    // Clean up session
}

async function handleDisconnected(userId, payload) {
    // Update connection status
    // Clean up resources
    // Notify user
}

async function handlePaymentSucceeded(paymentIntent) {
    // Update subscription status
    // Send confirmation email
}

async function handlePaymentFailed(paymentIntent) {
    // Log payment failure
    // Notify user
    // Update subscription status
}

async function handleSubscriptionCreated(subscription) {
    // Activate user subscription
    // Send welcome email
}

async function handleSubscriptionUpdated(subscription) {
    // Update subscription details
    // Notify user of changes
}

async function handleSubscriptionCanceled(subscription) {
    // Deactivate subscription
    // Send cancellation confirmation
}

async function handleInvoicePaymentSucceeded(invoice) {
    // Update billing records
    // Send receipt
}

async function handleInvoicePaymentFailed(invoice) {
    // Handle failed payment
    // Notify user
    // Update subscription status
}

async function handleAIProcessingComplete(userId, data) {
    // Update processing status
    // Notify user
    // Store results
}

async function handleAIProcessingFailed(userId, data) {
    // Log failure
    // Notify user
    // Retry if applicable
}

async function handleAIModelUpdated(userId, data) {
    // Update model version
    // Notify user
}

async function handleHealthCheck(data) {
    // Update health status
    // Log metrics
}

async function handleSystemAlert(severity, message, data) {
    // Log alert
    // Notify administrators
    // Take action based on severity
}

async function handleMaintenanceEvent(message, data) {
    // Log maintenance event
    // Notify users if necessary
}

async function handleSystemUpdate(message, data) {
    // Log update
    // Apply configuration changes
}

module.exports = router;
/**
 * WhatsApp API Routes
 * Routes for WhatsApp operations
 */

const express = require('express');
const multer = require('multer');
const path = require('path');
const WhatsAppService = require('../whatsapp/WhatsAppService');
const validation = require('../middleware/validation');
const auth = require('../middleware/auth');
const errorHandler = require('../middleware/errorHandler');
const logger = require('../utils/logger');
const Helpers = require('../utils/helpers');
const config = require('../../config/config');

const router = express.Router();

// Configure multer for file uploads
const storage = multer.diskStorage({
    destination: (req, file, cb) => {
        cb(null, config.upload.tempPath);
    },
    filename: (req, file, cb) => {
        const uniqueSuffix = Date.now() + '-' + Math.round(Math.random() * 1E9);
        cb(null, file.fieldname + '-' + uniqueSuffix + path.extname(file.originalname));
    }
});

const upload = multer({
    storage: storage,
    limits: {
        fileSize: config.upload.maxFileSize,
        files: config.upload.maxFiles
    },
    fileFilter: (req, file, cb) => {
        const allowedTypes = [
            'image/jpeg', 'image/png', 'image/gif', 'image/webp',
            'video/mp4', 'video/avi', 'video/mov', 'video/wmv',
            'audio/mp3', 'audio/wav', 'audio/ogg', 'audio/m4a',
            'application/pdf', 'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'text/plain', 'text/csv'
        ];
        
        if (allowedTypes.includes(file.mimetype)) {
            cb(null, true);
        } else {
            cb(new Error(`File type ${file.mimetype} not allowed`), false);
        }
    }
});

/**
 * @route GET /whatsapp/status
 * @desc Get WhatsApp connection status
 * @access Private
 */
router.get('/status', 
    auth.checkPermissions(['whatsapp:read']),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const status = await WhatsAppService.getConnectionStatus(userId);
        
        res.json({
            success: true,
            data: status,
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route POST /whatsapp/connect
 * @desc Initialize WhatsApp connection
 * @access Private
 */
router.post('/connect',
    auth.checkPermissions(['whatsapp:write']),
    auth.checkSubscription(['basic', 'premium', 'enterprise']),
    validation.validateBody({
        phoneNumber: {
            type: 'phone',
            required: false
        },
        options: {
            type: 'object',
            required: false
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { phoneNumber, options = {} } = req.validatedBody;
        
        const result = await WhatsAppService.initializeConnection(userId, {
            phoneNumber,
            ...options
        });
        
        res.json({
            success: true,
            data: result,
            message: 'WhatsApp connection initialized',
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route DELETE /whatsapp/disconnect
 * @desc Disconnect WhatsApp session
 * @access Private
 */
router.delete('/disconnect',
    auth.checkPermissions(['whatsapp:write']),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        
        await WhatsAppService.disconnect(userId);
        
        res.json({
            success: true,
            message: 'WhatsApp disconnected successfully',
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route GET /whatsapp/qr
 * @desc Get QR code for WhatsApp authentication
 * @access Private
 */
router.get('/qr',
    auth.checkPermissions(['whatsapp:read']),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const qrData = await WhatsAppService.getQRCode(userId);
        
        if (!qrData) {
            return res.status(404).json({
                success: false,
                error: 'QR code not available',
                code: 'QR_NOT_AVAILABLE'
            });
        }
        
        res.json({
            success: true,
            data: qrData,
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route POST /whatsapp/send/text
 * @desc Send text message
 * @access Private
 */
router.post('/send/text',
    auth.checkPermissions(['whatsapp:send']),
    auth.checkSubscription(['basic', 'premium', 'enterprise']),
    validation.validateBody({
        to: validation.schemas.phoneNumber,
        text: {
            type: 'string',
            required: true,
            trim: true,
            maxLength: 4096
        },
        options: {
            type: 'object',
            required: false
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { to, text, options = {} } = req.validatedBody;
        
        const result = await WhatsAppService.sendTextMessage(userId, to, text, options);
        
        res.json({
            success: true,
            data: result,
            message: 'Text message sent successfully',
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route POST /whatsapp/send/media
 * @desc Send media message (image, video, audio, document)
 * @access Private
 */
router.post('/send/media',
    auth.checkPermissions(['whatsapp:send']),
    auth.checkSubscription(['basic', 'premium', 'enterprise']),
    upload.single('media'),
    validation.validateBody({
        to: validation.schemas.phoneNumber,
        type: {
            type: 'string',
            required: true,
            enum: ['image', 'video', 'audio', 'document']
        },
        caption: {
            type: 'string',
            required: false,
            maxLength: 1024
        },
        filename: {
            type: 'string',
            required: false,
            maxLength: 255
        }
    }),
    validation.validateFiles({
        maxSize: config.upload.maxFileSize,
        required: true
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { to, type, caption, filename } = req.validatedBody;
        const file = req.file;
        
        if (!file) {
            throw errorHandler.validationError('Media file is required');
        }
        
        const result = await WhatsAppService.sendMediaMessage(userId, to, {
            type,
            path: file.path,
            caption,
            filename: filename || file.originalname,
            mimetype: file.mimetype
        });
        
        // Clean up uploaded file
        await Helpers.safeRemoveFile(file.path);
        
        res.json({
            success: true,
            data: result,
            message: 'Media message sent successfully',
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route POST /whatsapp/send/location
 * @desc Send location message
 * @access Private
 */
router.post('/send/location',
    auth.checkPermissions(['whatsapp:send']),
    auth.checkSubscription(['premium', 'enterprise']),
    validation.validateBody({
        to: validation.schemas.phoneNumber,
        latitude: {
            type: 'number',
            required: true,
            min: -90,
            max: 90
        },
        longitude: {
            type: 'number',
            required: true,
            min: -180,
            max: 180
        },
        name: {
            type: 'string',
            required: false,
            maxLength: 255
        },
        address: {
            type: 'string',
            required: false,
            maxLength: 500
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { to, latitude, longitude, name, address } = req.validatedBody;
        
        const result = await WhatsAppService.sendLocationMessage(userId, to, {
            latitude,
            longitude,
            name,
            address
        });
        
        res.json({
            success: true,
            data: result,
            message: 'Location message sent successfully',
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route POST /whatsapp/send/contact
 * @desc Send contact message
 * @access Private
 */
router.post('/send/contact',
    auth.checkPermissions(['whatsapp:send']),
    auth.checkSubscription(['premium', 'enterprise']),
    validation.validateBody({
        to: validation.schemas.phoneNumber,
        contact: {
            type: 'object',
            required: true,
            properties: {
                name: {
                    type: 'string',
                    required: true,
                    maxLength: 255
                },
                phone: {
                    type: 'phone',
                    required: true
                },
                email: {
                    type: 'email',
                    required: false
                },
                organization: {
                    type: 'string',
                    required: false,
                    maxLength: 255
                }
            }
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { to, contact } = req.validatedBody;
        
        const result = await WhatsAppService.sendContactMessage(userId, to, contact);
        
        res.json({
            success: true,
            data: result,
            message: 'Contact message sent successfully',
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route POST /whatsapp/send/template
 * @desc Send template message
 * @access Private
 */
router.post('/send/template',
    auth.checkPermissions(['whatsapp:send']),
    auth.checkSubscription(['enterprise']),
    validation.validateBody({
        to: validation.schemas.phoneNumber,
        template: {
            type: 'object',
            required: true,
            properties: {
                name: {
                    type: 'string',
                    required: true,
                    maxLength: 255
                },
                language: {
                    type: 'string',
                    required: true,
                    pattern: /^[a-z]{2}(_[A-Z]{2})?$/
                },
                components: {
                    type: 'array',
                    required: false
                }
            }
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { to, template } = req.validatedBody;
        
        const result = await WhatsAppService.sendTemplateMessage(userId, to, template);
        
        res.json({
            success: true,
            data: result,
            message: 'Template message sent successfully',
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route GET /whatsapp/chats
 * @desc Get chat list
 * @access Private
 */
router.get('/chats',
    auth.checkPermissions(['whatsapp:read']),
    validation.validateQuery({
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
        },
        search: {
            type: 'string',
            required: false,
            maxLength: 255
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { page, limit, search } = req.validatedQuery;
        
        const result = await WhatsAppService.getChats(userId, {
            page,
            limit,
            search
        });
        
        res.json({
            success: true,
            data: result.chats,
            pagination: {
                page,
                limit,
                total: result.total,
                pages: Math.ceil(result.total / limit)
            },
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route GET /whatsapp/messages/:chatId
 * @desc Get messages from a chat
 * @access Private
 */
router.get('/messages/:chatId',
    auth.checkPermissions(['whatsapp:read']),
    validation.validateParams({
        chatId: {
            type: 'string',
            required: true,
            pattern: /^[\w@.-]+$/
        }
    }),
    validation.validateQuery({
        page: {
            type: 'number',
            min: 1,
            default: 1
        },
        limit: {
            type: 'number',
            min: 1,
            max: 100,
            default: 50
        },
        before: {
            type: 'string',
            required: false
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { chatId } = req.validatedParams;
        const { page, limit, before } = req.validatedQuery;
        
        const result = await WhatsAppService.getMessages(userId, chatId, {
            page,
            limit,
            before
        });
        
        res.json({
            success: true,
            data: result.messages,
            pagination: {
                page,
                limit,
                total: result.total,
                pages: Math.ceil(result.total / limit),
                hasMore: result.hasMore
            },
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route POST /whatsapp/mark-read
 * @desc Mark messages as read
 * @access Private
 */
router.post('/mark-read',
    auth.checkPermissions(['whatsapp:write']),
    validation.validateBody({
        chatId: {
            type: 'string',
            required: true,
            pattern: /^[\w@.-]+$/
        },
        messageId: {
            type: 'string',
            required: false
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { chatId, messageId } = req.validatedBody;
        
        await WhatsAppService.markAsRead(userId, chatId, messageId);
        
        res.json({
            success: true,
            message: 'Messages marked as read',
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route GET /whatsapp/profile
 * @desc Get WhatsApp profile information
 * @access Private
 */
router.get('/profile',
    auth.checkPermissions(['whatsapp:read']),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const profile = await WhatsAppService.getProfile(userId);
        
        res.json({
            success: true,
            data: profile,
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route PUT /whatsapp/profile
 * @desc Update WhatsApp profile
 * @access Private
 */
router.put('/profile',
    auth.checkPermissions(['whatsapp:write']),
    validation.validateBody({
        name: {
            type: 'string',
            required: false,
            trim: true,
            maxLength: 25
        },
        status: {
            type: 'string',
            required: false,
            trim: true,
            maxLength: 139
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const updates = req.validatedBody;
        
        const result = await WhatsAppService.updateProfile(userId, updates);
        
        res.json({
            success: true,
            data: result,
            message: 'Profile updated successfully',
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route POST /whatsapp/groups/create
 * @desc Create WhatsApp group
 * @access Private
 */
router.post('/groups/create',
    auth.checkPermissions(['whatsapp:groups']),
    auth.checkSubscription(['premium', 'enterprise']),
    validation.validateBody({
        name: {
            type: 'string',
            required: true,
            trim: true,
            maxLength: 25
        },
        participants: {
            type: 'array',
            required: true,
            minItems: 1,
            maxItems: 256
        },
        description: {
            type: 'string',
            required: false,
            maxLength: 512
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { name, participants, description } = req.validatedBody;
        
        const result = await WhatsAppService.createGroup(userId, {
            name,
            participants,
            description
        });
        
        res.json({
            success: true,
            data: result,
            message: 'Group created successfully',
            timestamp: new Date().toISOString()
        });
    })
);

/**
 * @route GET /whatsapp/contacts
 * @desc Get contacts list
 * @access Private
 */
router.get('/contacts',
    auth.checkPermissions(['whatsapp:read']),
    validation.validateQuery({
        search: {
            type: 'string',
            required: false,
            maxLength: 255
        },
        limit: {
            type: 'number',
            min: 1,
            max: 1000,
            default: 100
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { search, limit } = req.validatedQuery;
        
        const contacts = await WhatsAppService.getContacts(userId, {
            search,
            limit
        });
        
        res.json({
            success: true,
            data: contacts,
            timestamp: new Date().toISOString()
        });
    })
);

module.exports = router;
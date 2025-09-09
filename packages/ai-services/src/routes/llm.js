/**
 * LLM API Routes
 * Handles Language Learning Model operations
 */

const express = require('express');
const { body, query, param, validationResult } = require('express-validator');
const multer = require('multer');
const path = require('path');
const fs = require('fs').promises;

const router = express.Router();

// Configure multer for file uploads
const upload = multer({
    dest: 'uploads/temp/',
    limits: {
        fileSize: 50 * 1024 * 1024, // 50MB
        files: 10
    },
    fileFilter: (req, file, cb) => {
        const allowedTypes = [
            'text/plain',
            'application/json',
            'image/jpeg',
            'image/png',
            'image/webp',
            'audio/mpeg',
            'audio/wav',
            'audio/ogg'
        ];
        
        if (allowedTypes.includes(file.mimetype)) {
            cb(null, true);
        } else {
            cb(new Error(`File type ${file.mimetype} not allowed`), false);
        }
    }
});

// Validation middleware
const handleValidationErrors = (req, res, next) => {
    const errors = validationResult(req);
    if (!errors.isEmpty()) {
        return res.status(400).json({
            success: false,
            error: 'Validation failed',
            details: errors.array()
        });
    }
    next();
};

// Get LLM service from app locals
const getLLMService = (req) => {
    const service = req.app.locals.services?.llmService;
    if (!service) {
        throw new Error('LLM Service not available');
    }
    return service;
};

// Chat completion endpoint
router.post('/chat/completions',
    [
        body('messages')
            .isArray({ min: 1 })
            .withMessage('Messages must be a non-empty array'),
        body('messages.*.role')
            .isIn(['system', 'user', 'assistant'])
            .withMessage('Message role must be system, user, or assistant'),
        body('messages.*.content')
            .isString()
            .isLength({ min: 1, max: 50000 })
            .withMessage('Message content must be a string between 1 and 50000 characters'),
        body('model')
            .optional()
            .isString()
            .withMessage('Model must be a string'),
        body('temperature')
            .optional()
            .isFloat({ min: 0, max: 2 })
            .withMessage('Temperature must be between 0 and 2'),
        body('max_tokens')
            .optional()
            .isInt({ min: 1, max: 4000 })
            .withMessage('Max tokens must be between 1 and 4000'),
        body('stream')
            .optional()
            .isBoolean()
            .withMessage('Stream must be a boolean')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const llmService = getLLMService(req);
            
            const {
                messages,
                model,
                temperature,
                max_tokens,
                top_p,
                frequency_penalty,
                presence_penalty,
                stream = false,
                user
            } = req.body;
            
            const options = {
                model,
                temperature,
                max_tokens,
                top_p,
                frequency_penalty,
                presence_penalty,
                stream,
                user: user || req.user?.id
            };
            
            if (stream) {
                // Handle streaming response
                res.setHeader('Content-Type', 'text/event-stream');
                res.setHeader('Cache-Control', 'no-cache');
                res.setHeader('Connection', 'keep-alive');
                
                const response = await llmService.generateStreamResponse({
                    messages,
                    ...options
                });
                
                response.on('data', (chunk) => {
                    res.write(`data: ${JSON.stringify(chunk)}\n\n`);
                });
                
                response.on('end', () => {
                    res.write('data: [DONE]\n\n');
                    res.end();
                });
                
                response.on('error', (error) => {
                    res.write(`data: ${JSON.stringify({ error: error.message })}\n\n`);
                    res.end();
                });
                
            } else {
                // Handle regular response
                const response = await llmService.generateResponse({
                    messages,
                    ...options
                });
                
                res.json({
                    success: true,
                    data: {
                        id: response.id || `chatcmpl-${Date.now()}`,
                        object: 'chat.completion',
                        created: Math.floor(Date.now() / 1000),
                        model: response.model,
                        choices: [{
                            index: 0,
                            message: {
                                role: 'assistant',
                                content: response.content
                            },
                            finish_reason: response.finish_reason || 'stop'
                        }],
                        usage: response.usage || {
                            prompt_tokens: 0,
                            completion_tokens: 0,
                            total_tokens: 0
                        }
                    }
                });
            }
            
        } catch (error) {
            console.error('Chat completion error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Text completion endpoint (legacy)
router.post('/completions',
    [
        body('prompt')
            .isString()
            .isLength({ min: 1, max: 50000 })
            .withMessage('Prompt must be a string between 1 and 50000 characters'),
        body('model')
            .optional()
            .isString()
            .withMessage('Model must be a string'),
        body('max_tokens')
            .optional()
            .isInt({ min: 1, max: 4000 })
            .withMessage('Max tokens must be between 1 and 4000')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const llmService = getLLMService(req);
            
            const {
                prompt,
                model,
                temperature,
                max_tokens,
                top_p,
                frequency_penalty,
                presence_penalty,
                user
            } = req.body;
            
            const response = await llmService.generateResponse({
                messages: [{ role: 'user', content: prompt }],
                model,
                temperature,
                max_tokens,
                top_p,
                frequency_penalty,
                presence_penalty,
                user: user || req.user?.id
            });
            
            res.json({
                success: true,
                data: {
                    id: response.id || `cmpl-${Date.now()}`,
                    object: 'text_completion',
                    created: Math.floor(Date.now() / 1000),
                    model: response.model,
                    choices: [{
                        text: response.content,
                        index: 0,
                        finish_reason: response.finish_reason || 'stop'
                    }],
                    usage: response.usage || {
                        prompt_tokens: 0,
                        completion_tokens: 0,
                        total_tokens: 0
                    }
                }
            });
            
        } catch (error) {
            console.error('Text completion error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Embeddings endpoint
router.post('/embeddings',
    [
        body('input')
            .custom((value) => {
                if (typeof value === 'string') return true;
                if (Array.isArray(value) && value.every(item => typeof item === 'string')) return true;
                throw new Error('Input must be a string or array of strings');
            }),
        body('model')
            .optional()
            .isString()
            .withMessage('Model must be a string')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const llmService = getLLMService(req);
            
            const { input, model, user } = req.body;
            
            const inputs = Array.isArray(input) ? input : [input];
            const embeddings = [];
            
            for (let i = 0; i < inputs.length; i++) {
                const embedding = await llmService.generateEmbedding({
                    text: inputs[i],
                    model: model || 'text-embedding-ada-002',
                    user: user || req.user?.id
                });
                
                embeddings.push({
                    object: 'embedding',
                    embedding: embedding.embedding,
                    index: i
                });
            }
            
            res.json({
                success: true,
                data: {
                    object: 'list',
                    data: embeddings,
                    model: model || 'text-embedding-ada-002',
                    usage: {
                        prompt_tokens: inputs.join(' ').length,
                        total_tokens: inputs.join(' ').length
                    }
                }
            });
            
        } catch (error) {
            console.error('Embeddings error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Models endpoint
router.get('/models', async (req, res) => {
    try {
        const llmService = getLLMService(req);
        
        const models = await llmService.getAvailableModels();
        
        res.json({
            success: true,
            data: {
                object: 'list',
                data: models.map(model => ({
                    id: model.id,
                    object: 'model',
                    created: model.created || Math.floor(Date.now() / 1000),
                    owned_by: model.owned_by || 'system',
                    permission: [],
                    root: model.id,
                    parent: null
                }))
            }
        });
        
    } catch (error) {
        console.error('Models error:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

// Model details endpoint
router.get('/models/:modelId',
    [
        param('modelId')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Model ID is required')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const llmService = getLLMService(req);
            const { modelId } = req.params;
            
            const model = await llmService.getModelDetails(modelId);
            
            if (!model) {
                return res.status(404).json({
                    success: false,
                    error: 'Model not found'
                });
            }
            
            res.json({
                success: true,
                data: {
                    id: model.id,
                    object: 'model',
                    created: model.created || Math.floor(Date.now() / 1000),
                    owned_by: model.owned_by || 'system',
                    permission: [],
                    root: model.id,
                    parent: null,
                    details: model.details || {}
                }
            });
            
        } catch (error) {
            console.error('Model details error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Audio transcription endpoint
router.post('/audio/transcriptions',
    upload.single('file'),
    [
        body('model')
            .optional()
            .isString()
            .withMessage('Model must be a string'),
        body('language')
            .optional()
            .isString()
            .isLength({ min: 2, max: 5 })
            .withMessage('Language must be a valid language code'),
        body('response_format')
            .optional()
            .isIn(['json', 'text', 'srt', 'verbose_json', 'vtt'])
            .withMessage('Response format must be json, text, srt, verbose_json, or vtt')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            if (!req.file) {
                return res.status(400).json({
                    success: false,
                    error: 'Audio file is required'
                });
            }
            
            const llmService = getLLMService(req);
            
            const {
                model = 'whisper-1',
                language,
                prompt,
                response_format = 'json',
                temperature
            } = req.body;
            
            const transcription = await llmService.transcribeAudio({
                audioPath: req.file.path,
                model,
                language,
                prompt,
                response_format,
                temperature
            });
            
            // Clean up uploaded file
            await fs.unlink(req.file.path).catch(() => {});
            
            if (response_format === 'text') {
                res.setHeader('Content-Type', 'text/plain');
                res.send(transcription.text);
            } else {
                res.json({
                    success: true,
                    data: transcription
                });
            }
            
        } catch (error) {
            console.error('Audio transcription error:', error);
            
            // Clean up uploaded file on error
            if (req.file) {
                await fs.unlink(req.file.path).catch(() => {});
            }
            
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Audio translation endpoint
router.post('/audio/translations',
    upload.single('file'),
    [
        body('model')
            .optional()
            .isString()
            .withMessage('Model must be a string'),
        body('response_format')
            .optional()
            .isIn(['json', 'text', 'srt', 'verbose_json', 'vtt'])
            .withMessage('Response format must be json, text, srt, verbose_json, or vtt')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            if (!req.file) {
                return res.status(400).json({
                    success: false,
                    error: 'Audio file is required'
                });
            }
            
            const llmService = getLLMService(req);
            
            const {
                model = 'whisper-1',
                prompt,
                response_format = 'json',
                temperature
            } = req.body;
            
            const translation = await llmService.translateAudio({
                audioPath: req.file.path,
                model,
                prompt,
                response_format,
                temperature
            });
            
            // Clean up uploaded file
            await fs.unlink(req.file.path).catch(() => {});
            
            if (response_format === 'text') {
                res.setHeader('Content-Type', 'text/plain');
                res.send(translation.text);
            } else {
                res.json({
                    success: true,
                    data: translation
                });
            }
            
        } catch (error) {
            console.error('Audio translation error:', error);
            
            // Clean up uploaded file on error
            if (req.file) {
                await fs.unlink(req.file.path).catch(() => {});
            }
            
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Image analysis endpoint
router.post('/images/analyze',
    upload.single('image'),
    [
        body('prompt')
            .optional()
            .isString()
            .isLength({ min: 1, max: 1000 })
            .withMessage('Prompt must be a string between 1 and 1000 characters'),
        body('model')
            .optional()
            .isString()
            .withMessage('Model must be a string')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            if (!req.file) {
                return res.status(400).json({
                    success: false,
                    error: 'Image file is required'
                });
            }
            
            const llmService = getLLMService(req);
            
            const {
                prompt = 'Describe this image in detail',
                model,
                max_tokens = 300
            } = req.body;
            
            const analysis = await llmService.analyzeImage({
                imagePath: req.file.path,
                prompt,
                model,
                max_tokens
            });
            
            // Clean up uploaded file
            await fs.unlink(req.file.path).catch(() => {});
            
            res.json({
                success: true,
                data: analysis
            });
            
        } catch (error) {
            console.error('Image analysis error:', error);
            
            // Clean up uploaded file on error
            if (req.file) {
                await fs.unlink(req.file.path).catch(() => {});
            }
            
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Usage statistics endpoint
router.get('/usage',
    [
        query('start_date')
            .optional()
            .isISO8601()
            .withMessage('Start date must be a valid ISO 8601 date'),
        query('end_date')
            .optional()
            .isISO8601()
            .withMessage('End date must be a valid ISO 8601 date')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const llmService = getLLMService(req);
            
            const { start_date, end_date } = req.query;
            
            const usage = await llmService.getUsageStats({
                startDate: start_date,
                endDate: end_date,
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: usage
            });
            
        } catch (error) {
            console.error('Usage stats error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Service status endpoint
router.get('/status', async (req, res) => {
    try {
        const llmService = getLLMService(req);
        
        const status = await llmService.getStatus();
        
        res.json({
            success: true,
            data: status
        });
        
    } catch (error) {
        console.error('LLM status error:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

module.exports = router;
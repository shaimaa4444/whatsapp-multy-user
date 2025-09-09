/**
 * RAG (Retrieval-Augmented Generation) API Routes
 * Handles document retrieval and augmented generation operations
 */

const express = require('express');
const { body, query, param, validationResult } = require('express-validator');
const multer = require('multer');
const path = require('path');
const fs = require('fs').promises;

const router = express.Router();

// Configure multer for document uploads
const upload = multer({
    dest: 'uploads/documents/',
    limits: {
        fileSize: 100 * 1024 * 1024, // 100MB
        files: 20
    },
    fileFilter: (req, file, cb) => {
        const allowedTypes = [
            'text/plain',
            'application/pdf',
            'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'application/vnd.ms-powerpoint',
            'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            'text/csv',
            'application/json',
            'text/markdown',
            'text/html'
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

// Get RAG service from app locals
const getRAGService = (req) => {
    const service = req.app.locals.services?.ragService;
    if (!service) {
        throw new Error('RAG Service not available');
    }
    return service;
};

// Create collection endpoint
router.post('/collections',
    [
        body('name')
            .isString()
            .isLength({ min: 1, max: 100 })
            .matches(/^[a-zA-Z0-9_-]+$/)
            .withMessage('Collection name must be alphanumeric with underscores/hyphens, 1-100 characters'),
        body('description')
            .optional()
            .isString()
            .isLength({ max: 500 })
            .withMessage('Description must be a string with max 500 characters'),
        body('metadata')
            .optional()
            .isObject()
            .withMessage('Metadata must be an object')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const ragService = getRAGService(req);
            
            const { name, description, metadata = {} } = req.body;
            
            const collection = await ragService.createCollection({
                name,
                description,
                metadata: {
                    ...metadata,
                    created_by: req.user?.id,
                    created_at: new Date().toISOString()
                }
            });
            
            res.status(201).json({
                success: true,
                data: collection
            });
            
        } catch (error) {
            console.error('Create collection error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// List collections endpoint
router.get('/collections',
    [
        query('page')
            .optional()
            .isInt({ min: 1 })
            .withMessage('Page must be a positive integer'),
        query('limit')
            .optional()
            .isInt({ min: 1, max: 100 })
            .withMessage('Limit must be between 1 and 100')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const ragService = getRAGService(req);
            
            const { page = 1, limit = 20 } = req.query;
            
            const collections = await ragService.listCollections({
                page: parseInt(page),
                limit: parseInt(limit),
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: collections
            });
            
        } catch (error) {
            console.error('List collections error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Get collection details endpoint
router.get('/collections/:collectionName',
    [
        param('collectionName')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Collection name is required')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const ragService = getRAGService(req);
            const { collectionName } = req.params;
            
            const collection = await ragService.getCollection(collectionName);
            
            if (!collection) {
                return res.status(404).json({
                    success: false,
                    error: 'Collection not found'
                });
            }
            
            res.json({
                success: true,
                data: collection
            });
            
        } catch (error) {
            console.error('Get collection error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Delete collection endpoint
router.delete('/collections/:collectionName',
    [
        param('collectionName')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Collection name is required')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const ragService = getRAGService(req);
            const { collectionName } = req.params;
            
            await ragService.deleteCollection(collectionName);
            
            res.json({
                success: true,
                message: 'Collection deleted successfully'
            });
            
        } catch (error) {
            console.error('Delete collection error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Add documents to collection endpoint
router.post('/collections/:collectionName/documents',
    upload.array('files', 20),
    [
        param('collectionName')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Collection name is required'),
        body('documents')
            .optional()
            .isArray()
            .withMessage('Documents must be an array'),
        body('documents.*.content')
            .optional()
            .isString()
            .isLength({ min: 1, max: 100000 })
            .withMessage('Document content must be a string between 1 and 100000 characters'),
        body('documents.*.metadata')
            .optional()
            .isObject()
            .withMessage('Document metadata must be an object'),
        body('chunk_size')
            .optional()
            .isInt({ min: 100, max: 2000 })
            .withMessage('Chunk size must be between 100 and 2000'),
        body('chunk_overlap')
            .optional()
            .isInt({ min: 0, max: 500 })
            .withMessage('Chunk overlap must be between 0 and 500')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const ragService = getRAGService(req);
            const { collectionName } = req.params;
            const { documents = [], chunk_size, chunk_overlap } = req.body;
            
            const allDocuments = [];
            
            // Process uploaded files
            if (req.files && req.files.length > 0) {
                for (const file of req.files) {
                    try {
                        const content = await ragService.extractTextFromFile(file.path, file.mimetype);
                        allDocuments.push({
                            content,
                            metadata: {
                                filename: file.originalname,
                                mimetype: file.mimetype,
                                size: file.size,
                                uploaded_by: req.user?.id,
                                uploaded_at: new Date().toISOString()
                            }
                        });
                        
                        // Clean up uploaded file
                        await fs.unlink(file.path).catch(() => {});
                        
                    } catch (error) {
                        console.error(`Error processing file ${file.originalname}:`, error);
                        await fs.unlink(file.path).catch(() => {});
                    }
                }
            }
            
            // Add documents from request body
            allDocuments.push(...documents.map(doc => ({
                ...doc,
                metadata: {
                    ...doc.metadata,
                    added_by: req.user?.id,
                    added_at: new Date().toISOString()
                }
            })));
            
            if (allDocuments.length === 0) {
                return res.status(400).json({
                    success: false,
                    error: 'No documents provided'
                });
            }
            
            const result = await ragService.addDocuments({
                collectionName,
                documents: allDocuments,
                chunkSize: chunk_size,
                chunkOverlap: chunk_overlap
            });
            
            res.status(201).json({
                success: true,
                data: result
            });
            
        } catch (error) {
            console.error('Add documents error:', error);
            
            // Clean up uploaded files on error
            if (req.files) {
                for (const file of req.files) {
                    await fs.unlink(file.path).catch(() => {});
                }
            }
            
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Query collection endpoint
router.post('/collections/:collectionName/query',
    [
        param('collectionName')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Collection name is required'),
        body('query')
            .isString()
            .isLength({ min: 1, max: 1000 })
            .withMessage('Query must be a string between 1 and 1000 characters'),
        body('n_results')
            .optional()
            .isInt({ min: 1, max: 50 })
            .withMessage('Number of results must be between 1 and 50'),
        body('include_metadata')
            .optional()
            .isBoolean()
            .withMessage('Include metadata must be a boolean'),
        body('where')
            .optional()
            .isObject()
            .withMessage('Where clause must be an object'),
        body('generate_response')
            .optional()
            .isBoolean()
            .withMessage('Generate response must be a boolean'),
        body('response_model')
            .optional()
            .isString()
            .withMessage('Response model must be a string'),
        body('response_temperature')
            .optional()
            .isFloat({ min: 0, max: 2 })
            .withMessage('Response temperature must be between 0 and 2')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const ragService = getRAGService(req);
            const { collectionName } = req.params;
            
            const {
                query,
                n_results = 5,
                include_metadata = true,
                where,
                generate_response = false,
                response_model,
                response_temperature,
                response_max_tokens
            } = req.body;
            
            if (generate_response) {
                // Generate augmented response
                const response = await ragService.query({
                    collectionName,
                    query,
                    nResults: n_results,
                    includeMetadata: include_metadata,
                    where,
                    generateResponse: true,
                    responseOptions: {
                        model: response_model,
                        temperature: response_temperature,
                        max_tokens: response_max_tokens
                    }
                });
                
                res.json({
                    success: true,
                    data: {
                        query,
                        response: response.response,
                        sources: response.sources,
                        metadata: {
                            total_documents: response.totalDocuments,
                            search_time: response.searchTime,
                            generation_time: response.generationTime
                        }
                    }
                });
                
            } else {
                // Return only retrieved documents
                const results = await ragService.retrieveDocuments({
                    collectionName,
                    query,
                    nResults: n_results,
                    includeMetadata: include_metadata,
                    where
                });
                
                res.json({
                    success: true,
                    data: {
                        query,
                        documents: results.documents,
                        distances: results.distances,
                        metadata: {
                            total_documents: results.totalDocuments,
                            search_time: results.searchTime
                        }
                    }
                });
            }
            
        } catch (error) {
            console.error('Query collection error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Chat with collection endpoint (conversational RAG)
router.post('/collections/:collectionName/chat',
    [
        param('collectionName')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Collection name is required'),
        body('messages')
            .isArray({ min: 1 })
            .withMessage('Messages must be a non-empty array'),
        body('messages.*.role')
            .isIn(['system', 'user', 'assistant'])
            .withMessage('Message role must be system, user, or assistant'),
        body('messages.*.content')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Message content is required'),
        body('n_results')
            .optional()
            .isInt({ min: 1, max: 20 })
            .withMessage('Number of results must be between 1 and 20'),
        body('model')
            .optional()
            .isString()
            .withMessage('Model must be a string'),
        body('temperature')
            .optional()
            .isFloat({ min: 0, max: 2 })
            .withMessage('Temperature must be between 0 and 2')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const ragService = getRAGService(req);
            const { collectionName } = req.params;
            
            const {
                messages,
                n_results = 5,
                model,
                temperature,
                max_tokens,
                stream = false
            } = req.body;
            
            // Get the last user message as the query
            const lastUserMessage = messages.filter(m => m.role === 'user').pop();
            if (!lastUserMessage) {
                return res.status(400).json({
                    success: false,
                    error: 'No user message found'
                });
            }
            
            if (stream) {
                // Handle streaming response
                res.setHeader('Content-Type', 'text/event-stream');
                res.setHeader('Cache-Control', 'no-cache');
                res.setHeader('Connection', 'keep-alive');
                
                const response = await ragService.chatStream({
                    collectionName,
                    messages,
                    nResults: n_results,
                    model,
                    temperature,
                    max_tokens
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
                const response = await ragService.chat({
                    collectionName,
                    messages,
                    nResults: n_results,
                    model,
                    temperature,
                    max_tokens
                });
                
                res.json({
                    success: true,
                    data: {
                        message: {
                            role: 'assistant',
                            content: response.content
                        },
                        sources: response.sources,
                        metadata: {
                            total_documents: response.totalDocuments,
                            search_time: response.searchTime,
                            generation_time: response.generationTime
                        }
                    }
                });
            }
            
        } catch (error) {
            console.error('Chat with collection error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Get collection statistics endpoint
router.get('/collections/:collectionName/stats',
    [
        param('collectionName')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Collection name is required')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const ragService = getRAGService(req);
            const { collectionName } = req.params;
            
            const stats = await ragService.getCollectionStats(collectionName);
            
            res.json({
                success: true,
                data: stats
            });
            
        } catch (error) {
            console.error('Get collection stats error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Update collection metadata endpoint
router.patch('/collections/:collectionName',
    [
        param('collectionName')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Collection name is required'),
        body('description')
            .optional()
            .isString()
            .isLength({ max: 500 })
            .withMessage('Description must be a string with max 500 characters'),
        body('metadata')
            .optional()
            .isObject()
            .withMessage('Metadata must be an object')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const ragService = getRAGService(req);
            const { collectionName } = req.params;
            const { description, metadata } = req.body;
            
            const updatedCollection = await ragService.updateCollection({
                name: collectionName,
                description,
                metadata: {
                    ...metadata,
                    updated_by: req.user?.id,
                    updated_at: new Date().toISOString()
                }
            });
            
            res.json({
                success: true,
                data: updatedCollection
            });
            
        } catch (error) {
            console.error('Update collection error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Search across all collections endpoint
router.post('/search',
    [
        body('query')
            .isString()
            .isLength({ min: 1, max: 1000 })
            .withMessage('Query must be a string between 1 and 1000 characters'),
        body('collections')
            .optional()
            .isArray()
            .withMessage('Collections must be an array'),
        body('n_results')
            .optional()
            .isInt({ min: 1, max: 50 })
            .withMessage('Number of results must be between 1 and 50')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const ragService = getRAGService(req);
            
            const {
                query,
                collections,
                n_results = 10,
                include_metadata = true
            } = req.body;
            
            const results = await ragService.searchAcrossCollections({
                query,
                collections,
                nResults: n_results,
                includeMetadata: include_metadata,
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: results
            });
            
        } catch (error) {
            console.error('Search across collections error:', error);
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
        const ragService = getRAGService(req);
        
        const status = await ragService.getStatus();
        
        res.json({
            success: true,
            data: status
        });
        
    } catch (error) {
        console.error('RAG status error:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

module.exports = router;
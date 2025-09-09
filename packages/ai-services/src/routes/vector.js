/**
 * Vector Database API Routes
 * Handles vector storage and similarity search operations
 */

const express = require('express');
const { body, query, param, validationResult } = require('express-validator');
const multer = require('multer');
const path = require('path');
const fs = require('fs').promises;

const router = express.Router();

// Configure multer for document uploads
const upload = multer({
    dest: 'uploads/vectors/',
    limits: {
        fileSize: 50 * 1024 * 1024, // 50MB
        files: 10
    },
    fileFilter: (req, file, cb) => {
        const allowedTypes = [
            'text/plain',
            'application/json',
            'text/csv',
            'application/pdf',
            'text/markdown'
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

// Get Vector DB service from app locals
const getVectorDBService = (req) => {
    const service = req.app.locals.services?.vectorDBService;
    if (!service) {
        throw new Error('Vector DB Service not available');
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
        body('dimension')
            .optional()
            .isInt({ min: 1, max: 4096 })
            .withMessage('Dimension must be between 1 and 4096'),
        body('metric')
            .optional()
            .isIn(['cosine', 'euclidean', 'dot_product', 'manhattan'])
            .withMessage('Metric must be cosine, euclidean, dot_product, or manhattan'),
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
            const vectorDBService = getVectorDBService(req);
            
            const {
                name,
                dimension = 1536,
                metric = 'cosine',
                description,
                metadata = {}
            } = req.body;
            
            const collection = await vectorDBService.createCollection({
                name,
                dimension,
                metric,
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
            const vectorDBService = getVectorDBService(req);
            
            const { page = 1, limit = 20 } = req.query;
            
            const collections = await vectorDBService.listCollections({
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
            const vectorDBService = getVectorDBService(req);
            const { collectionName } = req.params;
            
            const collection = await vectorDBService.getCollection(collectionName);
            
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
            const vectorDBService = getVectorDBService(req);
            const { collectionName } = req.params;
            
            await vectorDBService.deleteCollection(collectionName);
            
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

// Add vectors to collection endpoint
router.post('/collections/:collectionName/vectors',
    [
        param('collectionName')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Collection name is required'),
        body('vectors')
            .isArray({ min: 1 })
            .withMessage('Vectors must be a non-empty array'),
        body('vectors.*.id')
            .optional()
            .isString()
            .withMessage('Vector ID must be a string'),
        body('vectors.*.vector')
            .isArray()
            .withMessage('Vector must be an array of numbers'),
        body('vectors.*.metadata')
            .optional()
            .isObject()
            .withMessage('Vector metadata must be an object')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const vectorDBService = getVectorDBService(req);
            const { collectionName } = req.params;
            const { vectors } = req.body;
            
            // Validate vector dimensions
            const collection = await vectorDBService.getCollection(collectionName);
            if (!collection) {
                return res.status(404).json({
                    success: false,
                    error: 'Collection not found'
                });
            }
            
            // Add user metadata to vectors
            const processedVectors = vectors.map((vector, index) => ({
                ...vector,
                id: vector.id || `vec_${Date.now()}_${index}`,
                metadata: {
                    ...vector.metadata,
                    added_by: req.user?.id,
                    added_at: new Date().toISOString()
                }
            }));
            
            const result = await vectorDBService.addVectors({
                collectionName,
                vectors: processedVectors
            });
            
            res.status(201).json({
                success: true,
                data: result
            });
            
        } catch (error) {
            console.error('Add vectors error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Add documents and generate embeddings endpoint
router.post('/collections/:collectionName/documents',
    upload.array('files', 10),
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
            .isLength({ min: 1, max: 50000 })
            .withMessage('Document content must be a string between 1 and 50000 characters'),
        body('documents.*.metadata')
            .optional()
            .isObject()
            .withMessage('Document metadata must be an object'),
        body('embedding_model')
            .optional()
            .isString()
            .withMessage('Embedding model must be a string'),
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
            const vectorDBService = getVectorDBService(req);
            const { collectionName } = req.params;
            const {
                documents = [],
                embedding_model = 'text-embedding-ada-002',
                chunk_size = 1000,
                chunk_overlap = 200
            } = req.body;
            
            const allDocuments = [];
            
            // Process uploaded files
            if (req.files && req.files.length > 0) {
                for (const file of req.files) {
                    try {
                        const content = await fs.readFile(file.path, 'utf-8');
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
            
            const result = await vectorDBService.addDocuments({
                collectionName,
                documents: allDocuments,
                embeddingModel: embedding_model,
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

// Search vectors endpoint
router.post('/collections/:collectionName/search',
    [
        param('collectionName')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Collection name is required'),
        body('query')
            .optional()
            .isString()
            .isLength({ min: 1, max: 1000 })
            .withMessage('Query must be a string between 1 and 1000 characters'),
        body('vector')
            .optional()
            .isArray()
            .withMessage('Vector must be an array of numbers'),
        body('n_results')
            .optional()
            .isInt({ min: 1, max: 100 })
            .withMessage('Number of results must be between 1 and 100'),
        body('include_metadata')
            .optional()
            .isBoolean()
            .withMessage('Include metadata must be a boolean'),
        body('include_distances')
            .optional()
            .isBoolean()
            .withMessage('Include distances must be a boolean'),
        body('where')
            .optional()
            .isObject()
            .withMessage('Where clause must be an object'),
        body('embedding_model')
            .optional()
            .isString()
            .withMessage('Embedding model must be a string')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const vectorDBService = getVectorDBService(req);
            const { collectionName } = req.params;
            
            const {
                query,
                vector,
                n_results = 10,
                include_metadata = true,
                include_distances = true,
                where,
                embedding_model = 'text-embedding-ada-002'
            } = req.body;
            
            if (!query && !vector) {
                return res.status(400).json({
                    success: false,
                    error: 'Either query or vector must be provided'
                });
            }
            
            const results = await vectorDBService.search({
                collectionName,
                query,
                vector,
                nResults: n_results,
                includeMetadata: include_metadata,
                includeDistances: include_distances,
                where,
                embeddingModel: embedding_model
            });
            
            res.json({
                success: true,
                data: {
                    query: query || 'vector_search',
                    results: results.results,
                    distances: results.distances,
                    metadata: {
                        total_results: results.totalResults,
                        search_time: results.searchTime,
                        collection: collectionName
                    }
                }
            });
            
        } catch (error) {
            console.error('Search vectors error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Get vector by ID endpoint
router.get('/collections/:collectionName/vectors/:vectorId',
    [
        param('collectionName')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Collection name is required'),
        param('vectorId')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Vector ID is required')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const vectorDBService = getVectorDBService(req);
            const { collectionName, vectorId } = req.params;
            
            const vector = await vectorDBService.getVector({
                collectionName,
                vectorId
            });
            
            if (!vector) {
                return res.status(404).json({
                    success: false,
                    error: 'Vector not found'
                });
            }
            
            res.json({
                success: true,
                data: vector
            });
            
        } catch (error) {
            console.error('Get vector error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Update vector endpoint
router.put('/collections/:collectionName/vectors/:vectorId',
    [
        param('collectionName')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Collection name is required'),
        param('vectorId')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Vector ID is required'),
        body('vector')
            .optional()
            .isArray()
            .withMessage('Vector must be an array of numbers'),
        body('metadata')
            .optional()
            .isObject()
            .withMessage('Metadata must be an object')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const vectorDBService = getVectorDBService(req);
            const { collectionName, vectorId } = req.params;
            const { vector, metadata } = req.body;
            
            const updatedVector = await vectorDBService.updateVector({
                collectionName,
                vectorId,
                vector,
                metadata: {
                    ...metadata,
                    updated_by: req.user?.id,
                    updated_at: new Date().toISOString()
                }
            });
            
            res.json({
                success: true,
                data: updatedVector
            });
            
        } catch (error) {
            console.error('Update vector error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Delete vector endpoint
router.delete('/collections/:collectionName/vectors/:vectorId',
    [
        param('collectionName')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Collection name is required'),
        param('vectorId')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Vector ID is required')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const vectorDBService = getVectorDBService(req);
            const { collectionName, vectorId } = req.params;
            
            await vectorDBService.deleteVector({
                collectionName,
                vectorId
            });
            
            res.json({
                success: true,
                message: 'Vector deleted successfully'
            });
            
        } catch (error) {
            console.error('Delete vector error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Batch delete vectors endpoint
router.delete('/collections/:collectionName/vectors',
    [
        param('collectionName')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Collection name is required'),
        body('vector_ids')
            .optional()
            .isArray()
            .withMessage('Vector IDs must be an array'),
        body('where')
            .optional()
            .isObject()
            .withMessage('Where clause must be an object')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const vectorDBService = getVectorDBService(req);
            const { collectionName } = req.params;
            const { vector_ids, where } = req.body;
            
            if (!vector_ids && !where) {
                return res.status(400).json({
                    success: false,
                    error: 'Either vector_ids or where clause must be provided'
                });
            }
            
            const result = await vectorDBService.deleteVectors({
                collectionName,
                vectorIds: vector_ids,
                where
            });
            
            res.json({
                success: true,
                data: {
                    deleted_count: result.deletedCount,
                    message: 'Vectors deleted successfully'
                }
            });
            
        } catch (error) {
            console.error('Batch delete vectors error:', error);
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
            const vectorDBService = getVectorDBService(req);
            const { collectionName } = req.params;
            
            const stats = await vectorDBService.getCollectionStats(collectionName);
            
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

// Generate embeddings endpoint
router.post('/embeddings',
    [
        body('texts')
            .isArray({ min: 1 })
            .withMessage('Texts must be a non-empty array'),
        body('texts.*')
            .isString()
            .isLength({ min: 1, max: 8000 })
            .withMessage('Each text must be a string between 1 and 8000 characters'),
        body('model')
            .optional()
            .isString()
            .withMessage('Model must be a string')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const vectorDBService = getVectorDBService(req);
            
            const {
                texts,
                model = 'text-embedding-ada-002'
            } = req.body;
            
            const embeddings = await vectorDBService.generateEmbeddings({
                texts,
                model
            });
            
            res.json({
                success: true,
                data: {
                    embeddings,
                    model,
                    total_texts: texts.length,
                    dimensions: embeddings[0]?.length || 0
                }
            });
            
        } catch (error) {
            console.error('Generate embeddings error:', error);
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
        const vectorDBService = getVectorDBService(req);
        
        const status = await vectorDBService.getStatus();
        
        res.json({
            success: true,
            data: status
        });
        
    } catch (error) {
        console.error('Vector DB status error:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

module.exports = router;
/**
 * Processor API Routes
 * Handles data processing tasks and job management
 */

const express = require('express');
const { body, query, param, validationResult } = require('express-validator');
const multer = require('multer');
const path = require('path');
const fs = require('fs').promises;

const router = express.Router();

// Configure multer for file uploads
const upload = multer({
    dest: 'uploads/processor/',
    limits: {
        fileSize: 100 * 1024 * 1024, // 100MB
        files: 20
    },
    fileFilter: (req, file, cb) => {
        const allowedTypes = [
            // Images
            'image/jpeg',
            'image/png',
            'image/gif',
            'image/webp',
            'image/bmp',
            'image/tiff',
            // Audio
            'audio/mpeg',
            'audio/wav',
            'audio/ogg',
            'audio/mp4',
            'audio/webm',
            'audio/flac',
            // Video
            'video/mp4',
            'video/avi',
            'video/mov',
            'video/wmv',
            'video/webm',
            // Documents
            'application/pdf',
            'text/plain',
            'application/json',
            'text/csv',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'application/vnd.openxmlformats-officedocument.presentationml.presentation'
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

// Get Processor service from app locals
const getProcessorService = (req) => {
    const service = req.app.locals.services?.processorService;
    if (!service) {
        throw new Error('Processor Service not available');
    }
    return service;
};

// Process text endpoint
router.post('/text',
    [
        body('text')
            .isString()
            .isLength({ min: 1, max: 100000 })
            .withMessage('Text must be a string between 1 and 100000 characters'),
        body('operations')
            .isArray({ min: 1 })
            .withMessage('Operations must be a non-empty array'),
        body('operations.*')
            .isIn([
                'sentiment_analysis',
                'entity_extraction',
                'keyword_extraction',
                'language_detection',
                'text_classification',
                'summarization',
                'translation',
                'toxicity_detection',
                'emotion_analysis'
            ])
            .withMessage('Invalid operation type'),
        body('options')
            .optional()
            .isObject()
            .withMessage('Options must be an object'),
        body('priority')
            .optional()
            .isIn(['low', 'normal', 'high', 'critical'])
            .withMessage('Priority must be low, normal, high, or critical'),
        body('async')
            .optional()
            .isBoolean()
            .withMessage('Async must be a boolean')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const processorService = getProcessorService(req);
            
            const {
                text,
                operations,
                options = {},
                priority = 'normal',
                async = false
            } = req.body;
            
            const jobData = {
                type: 'text_processing',
                data: {
                    text,
                    operations,
                    options,
                    userId: req.user?.id,
                    timestamp: new Date().toISOString()
                }
            };
            
            if (async) {
                const job = await processorService.addJob(jobData, {
                    priority,
                    delay: 0,
                    attempts: 3
                });
                
                res.status(202).json({
                    success: true,
                    data: {
                        job_id: job.id,
                        status: 'queued',
                        message: 'Text processing job queued successfully'
                    }
                });
            } else {
                const result = await processorService.processTextSync({
                    text,
                    operations,
                    options
                });
                
                res.json({
                    success: true,
                    data: result
                });
            }
            
        } catch (error) {
            console.error('Text processing error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Process images endpoint
router.post('/images',
    upload.array('images', 10),
    [
        body('operations')
            .isArray({ min: 1 })
            .withMessage('Operations must be a non-empty array'),
        body('operations.*')
            .isIn([
                'resize',
                'compress',
                'format_conversion',
                'thumbnail_generation',
                'watermark',
                'face_detection',
                'object_detection',
                'ocr',
                'image_enhancement',
                'background_removal'
            ])
            .withMessage('Invalid operation type'),
        body('options')
            .optional()
            .isObject()
            .withMessage('Options must be an object'),
        body('priority')
            .optional()
            .isIn(['low', 'normal', 'high', 'critical'])
            .withMessage('Priority must be low, normal, high, or critical'),
        body('async')
            .optional()
            .isBoolean()
            .withMessage('Async must be a boolean')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const processorService = getProcessorService(req);
            
            if (!req.files || req.files.length === 0) {
                return res.status(400).json({
                    success: false,
                    error: 'No images uploaded'
                });
            }
            
            const {
                operations,
                options = {},
                priority = 'normal',
                async = true
            } = req.body;
            
            const images = req.files.map(file => ({
                path: file.path,
                originalName: file.originalname,
                mimetype: file.mimetype,
                size: file.size
            }));
            
            const jobData = {
                type: 'image_processing',
                data: {
                    images,
                    operations,
                    options,
                    userId: req.user?.id,
                    timestamp: new Date().toISOString()
                }
            };
            
            if (async) {
                const job = await processorService.addJob(jobData, {
                    priority,
                    delay: 0,
                    attempts: 3
                });
                
                res.status(202).json({
                    success: true,
                    data: {
                        job_id: job.id,
                        status: 'queued',
                        images_count: images.length,
                        message: 'Image processing job queued successfully'
                    }
                });
            } else {
                const result = await processorService.processImagesSync({
                    images,
                    operations,
                    options
                });
                
                // Clean up uploaded files
                for (const file of req.files) {
                    await fs.unlink(file.path).catch(() => {});
                }
                
                res.json({
                    success: true,
                    data: result
                });
            }
            
        } catch (error) {
            console.error('Image processing error:', error);
            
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

// Process audio endpoint
router.post('/audio',
    upload.array('audio', 5),
    [
        body('operations')
            .isArray({ min: 1 })
            .withMessage('Operations must be a non-empty array'),
        body('operations.*')
            .isIn([
                'transcription',
                'translation',
                'format_conversion',
                'noise_reduction',
                'volume_normalization',
                'speech_enhancement',
                'speaker_identification',
                'emotion_detection',
                'audio_classification'
            ])
            .withMessage('Invalid operation type'),
        body('options')
            .optional()
            .isObject()
            .withMessage('Options must be an object'),
        body('priority')
            .optional()
            .isIn(['low', 'normal', 'high', 'critical'])
            .withMessage('Priority must be low, normal, high, or critical')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const processorService = getProcessorService(req);
            
            if (!req.files || req.files.length === 0) {
                return res.status(400).json({
                    success: false,
                    error: 'No audio files uploaded'
                });
            }
            
            const {
                operations,
                options = {},
                priority = 'normal'
            } = req.body;
            
            const audioFiles = req.files.map(file => ({
                path: file.path,
                originalName: file.originalname,
                mimetype: file.mimetype,
                size: file.size
            }));
            
            const jobData = {
                type: 'audio_processing',
                data: {
                    audioFiles,
                    operations,
                    options,
                    userId: req.user?.id,
                    timestamp: new Date().toISOString()
                }
            };
            
            const job = await processorService.addJob(jobData, {
                priority,
                delay: 0,
                attempts: 3
            });
            
            res.status(202).json({
                success: true,
                data: {
                    job_id: job.id,
                    status: 'queued',
                    audio_files_count: audioFiles.length,
                    message: 'Audio processing job queued successfully'
                }
            });
            
        } catch (error) {
            console.error('Audio processing error:', error);
            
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

// Process documents endpoint
router.post('/documents',
    upload.array('documents', 10),
    [
        body('operations')
            .isArray({ min: 1 })
            .withMessage('Operations must be a non-empty array'),
        body('operations.*')
            .isIn([
                'text_extraction',
                'ocr',
                'format_conversion',
                'metadata_extraction',
                'content_analysis',
                'document_classification',
                'entity_extraction',
                'summarization',
                'indexing'
            ])
            .withMessage('Invalid operation type'),
        body('options')
            .optional()
            .isObject()
            .withMessage('Options must be an object'),
        body('priority')
            .optional()
            .isIn(['low', 'normal', 'high', 'critical'])
            .withMessage('Priority must be low, normal, high, or critical')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const processorService = getProcessorService(req);
            
            if (!req.files || req.files.length === 0) {
                return res.status(400).json({
                    success: false,
                    error: 'No documents uploaded'
                });
            }
            
            const {
                operations,
                options = {},
                priority = 'normal'
            } = req.body;
            
            const documents = req.files.map(file => ({
                path: file.path,
                originalName: file.originalname,
                mimetype: file.mimetype,
                size: file.size
            }));
            
            const jobData = {
                type: 'document_processing',
                data: {
                    documents,
                    operations,
                    options,
                    userId: req.user?.id,
                    timestamp: new Date().toISOString()
                }
            };
            
            const job = await processorService.addJob(jobData, {
                priority,
                delay: 0,
                attempts: 3
            });
            
            res.status(202).json({
                success: true,
                data: {
                    job_id: job.id,
                    status: 'queued',
                    documents_count: documents.length,
                    message: 'Document processing job queued successfully'
                }
            });
            
        } catch (error) {
            console.error('Document processing error:', error);
            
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

// AI analysis endpoint
router.post('/ai-analysis',
    [
        body('data')
            .isObject()
            .withMessage('Data must be an object'),
        body('analysis_type')
            .isIn([
                'content_moderation',
                'spam_detection',
                'intent_classification',
                'topic_modeling',
                'similarity_analysis',
                'anomaly_detection',
                'recommendation',
                'clustering'
            ])
            .withMessage('Invalid analysis type'),
        body('model')
            .optional()
            .isString()
            .withMessage('Model must be a string'),
        body('options')
            .optional()
            .isObject()
            .withMessage('Options must be an object'),
        body('priority')
            .optional()
            .isIn(['low', 'normal', 'high', 'critical'])
            .withMessage('Priority must be low, normal, high, or critical')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const processorService = getProcessorService(req);
            
            const {
                data,
                analysis_type,
                model,
                options = {},
                priority = 'normal'
            } = req.body;
            
            const jobData = {
                type: 'ai_analysis',
                data: {
                    analysisData: data,
                    analysisType: analysis_type,
                    model,
                    options,
                    userId: req.user?.id,
                    timestamp: new Date().toISOString()
                }
            };
            
            const job = await processorService.addJob(jobData, {
                priority,
                delay: 0,
                attempts: 3
            });
            
            res.status(202).json({
                success: true,
                data: {
                    job_id: job.id,
                    status: 'queued',
                    analysis_type,
                    message: 'AI analysis job queued successfully'
                }
            });
            
        } catch (error) {
            console.error('AI analysis error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Vector operations endpoint
router.post('/vector-operations',
    [
        body('operation')
            .isIn([
                'embedding_generation',
                'similarity_search',
                'clustering',
                'dimensionality_reduction',
                'vector_indexing'
            ])
            .withMessage('Invalid vector operation'),
        body('data')
            .isObject()
            .withMessage('Data must be an object'),
        body('options')
            .optional()
            .isObject()
            .withMessage('Options must be an object'),
        body('priority')
            .optional()
            .isIn(['low', 'normal', 'high', 'critical'])
            .withMessage('Priority must be low, normal, high, or critical')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const processorService = getProcessorService(req);
            
            const {
                operation,
                data,
                options = {},
                priority = 'normal'
            } = req.body;
            
            const jobData = {
                type: 'vector_operations',
                data: {
                    operation,
                    operationData: data,
                    options,
                    userId: req.user?.id,
                    timestamp: new Date().toISOString()
                }
            };
            
            const job = await processorService.addJob(jobData, {
                priority,
                delay: 0,
                attempts: 3
            });
            
            res.status(202).json({
                success: true,
                data: {
                    job_id: job.id,
                    status: 'queued',
                    operation,
                    message: 'Vector operation job queued successfully'
                }
            });
            
        } catch (error) {
            console.error('Vector operations error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Get job status endpoint
router.get('/jobs/:jobId',
    [
        param('jobId')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Job ID is required')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const processorService = getProcessorService(req);
            const { jobId } = req.params;
            
            const job = await processorService.getJob(jobId);
            
            if (!job) {
                return res.status(404).json({
                    success: false,
                    error: 'Job not found'
                });
            }
            
            res.json({
                success: true,
                data: {
                    id: job.id,
                    status: job.status,
                    progress: job.progress,
                    result: job.result,
                    error: job.error,
                    created_at: job.created_at,
                    started_at: job.started_at,
                    completed_at: job.completed_at,
                    attempts: job.attempts,
                    type: job.data?.type
                }
            });
            
        } catch (error) {
            console.error('Get job status error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// List jobs endpoint
router.get('/jobs',
    [
        query('status')
            .optional()
            .isIn(['waiting', 'active', 'completed', 'failed', 'delayed'])
            .withMessage('Invalid status filter'),
        query('type')
            .optional()
            .isString()
            .withMessage('Type must be a string'),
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
            const processorService = getProcessorService(req);
            
            const {
                status,
                type,
                page = 1,
                limit = 20
            } = req.query;
            
            const jobs = await processorService.getJobs({
                status,
                type,
                page: parseInt(page),
                limit: parseInt(limit),
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: jobs
            });
            
        } catch (error) {
            console.error('List jobs error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Cancel job endpoint
router.delete('/jobs/:jobId',
    [
        param('jobId')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Job ID is required')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const processorService = getProcessorService(req);
            const { jobId } = req.params;
            
            await processorService.cancelJob(jobId);
            
            res.json({
                success: true,
                message: 'Job cancelled successfully'
            });
            
        } catch (error) {
            console.error('Cancel job error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Retry failed job endpoint
router.post('/jobs/:jobId/retry',
    [
        param('jobId')
            .isString()
            .isLength({ min: 1 })
            .withMessage('Job ID is required')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const processorService = getProcessorService(req);
            const { jobId } = req.params;
            
            const job = await processorService.retryJob(jobId);
            
            res.json({
                success: true,
                data: {
                    job_id: job.id,
                    status: job.status,
                    message: 'Job retry initiated successfully'
                }
            });
            
        } catch (error) {
            console.error('Retry job error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Get processing statistics endpoint
router.get('/stats',
    [
        query('period')
            .optional()
            .isIn(['hour', 'day', 'week', 'month'])
            .withMessage('Period must be hour, day, week, or month'),
        query('type')
            .optional()
            .isString()
            .withMessage('Type must be a string')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const processorService = getProcessorService(req);
            
            const {
                period = 'day',
                type
            } = req.query;
            
            const stats = await processorService.getStats({
                period,
                type,
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: stats
            });
            
        } catch (error) {
            console.error('Get processing stats error:', error);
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
        const processorService = getProcessorService(req);
        
        const status = await processorService.getStatus();
        
        res.json({
            success: true,
            data: status
        });
        
    } catch (error) {
        console.error('Processor service status error:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

module.exports = router;
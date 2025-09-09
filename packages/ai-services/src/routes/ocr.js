/**
 * OCR (Optical Character Recognition) API Routes
 * Handles text extraction from images and documents
 */

const express = require('express');
const { body, query, param, validationResult } = require('express-validator');
const multer = require('multer');
const path = require('path');
const fs = require('fs').promises;

const router = express.Router();

// Configure multer for image/document uploads
const upload = multer({
    dest: 'uploads/ocr/',
    limits: {
        fileSize: 50 * 1024 * 1024, // 50MB
        files: 10
    },
    fileFilter: (req, file, cb) => {
        const allowedTypes = [
            'image/jpeg',
            'image/jpg',
            'image/png',
            'image/gif',
            'image/bmp',
            'image/tiff',
            'image/webp',
            'application/pdf',
            'image/svg+xml'
        ];
        
        if (allowedTypes.includes(file.mimetype)) {
            cb(null, true);
        } else {
            cb(new Error(`File type ${file.mimetype} not allowed for OCR`), false);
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

// Get OCR service from app locals
const getOCRService = (req) => {
    const service = req.app.locals.services?.ocrService;
    if (!service) {
        throw new Error('OCR Service not available');
    }
    return service;
};

// Extract text from uploaded image/document
router.post('/extract',
    upload.single('file'),
    [
        body('provider')
            .optional()
            .isIn(['tesseract', 'google', 'azure', 'aws'])
            .withMessage('Provider must be tesseract, google, azure, or aws'),
        body('language')
            .optional()
            .isString()
            .isLength({ min: 2, max: 10 })
            .withMessage('Language must be a valid language code'),
        body('enhance_image')
            .optional()
            .isBoolean()
            .withMessage('Enhance image must be a boolean'),
        body('detect_orientation')
            .optional()
            .isBoolean()
            .withMessage('Detect orientation must be a boolean'),
        body('extract_tables')
            .optional()
            .isBoolean()
            .withMessage('Extract tables must be a boolean'),
        body('output_format')
            .optional()
            .isIn(['text', 'json', 'structured'])
            .withMessage('Output format must be text, json, or structured')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            if (!req.file) {
                return res.status(400).json({
                    success: false,
                    error: 'File is required'
                });
            }
            
            const ocrService = getOCRService(req);
            
            const {
                provider = 'tesseract',
                language = 'eng',
                enhance_image = true,
                detect_orientation = true,
                extract_tables = false,
                output_format = 'text'
            } = req.body;
            
            const result = await ocrService.extractText({
                imagePath: req.file.path,
                provider,
                language,
                enhanceImage: enhance_image,
                detectOrientation: detect_orientation,
                extractTables: extract_tables,
                outputFormat: output_format,
                metadata: {
                    filename: req.file.originalname,
                    mimetype: req.file.mimetype,
                    size: req.file.size,
                    user_id: req.user?.id
                }
            });
            
            // Clean up uploaded file
            await fs.unlink(req.file.path).catch(() => {});
            
            res.json({
                success: true,
                data: {
                    text: result.text,
                    confidence: result.confidence,
                    language: result.detectedLanguage || language,
                    orientation: result.orientation,
                    tables: result.tables,
                    metadata: {
                        provider,
                        processing_time: result.processingTime,
                        image_dimensions: result.imageDimensions,
                        word_count: result.wordCount,
                        character_count: result.characterCount
                    }
                }
            });
            
        } catch (error) {
            console.error('OCR extraction error:', error);
            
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

// Extract text from multiple images/documents
router.post('/extract/batch',
    upload.array('files', 10),
    [
        body('provider')
            .optional()
            .isIn(['tesseract', 'google', 'azure', 'aws'])
            .withMessage('Provider must be tesseract, google, azure, or aws'),
        body('language')
            .optional()
            .isString()
            .withMessage('Language must be a string'),
        body('enhance_image')
            .optional()
            .isBoolean()
            .withMessage('Enhance image must be a boolean'),
        body('parallel_processing')
            .optional()
            .isBoolean()
            .withMessage('Parallel processing must be a boolean')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            if (!req.files || req.files.length === 0) {
                return res.status(400).json({
                    success: false,
                    error: 'At least one file is required'
                });
            }
            
            const ocrService = getOCRService(req);
            
            const {
                provider = 'tesseract',
                language = 'eng',
                enhance_image = true,
                parallel_processing = true
            } = req.body;
            
            const results = await ocrService.extractTextBatch({
                imagePaths: req.files.map(file => file.path),
                provider,
                language,
                enhanceImage: enhance_image,
                parallelProcessing: parallel_processing,
                metadata: req.files.map(file => ({
                    filename: file.originalname,
                    mimetype: file.mimetype,
                    size: file.size
                }))
            });
            
            // Clean up uploaded files
            for (const file of req.files) {
                await fs.unlink(file.path).catch(() => {});
            }
            
            res.json({
                success: true,
                data: {
                    results,
                    total_files: req.files.length,
                    successful_extractions: results.filter(r => r.success).length,
                    failed_extractions: results.filter(r => !r.success).length
                }
            });
            
        } catch (error) {
            console.error('Batch OCR extraction error:', error);
            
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

// Extract text from image URL
router.post('/extract/url',
    [
        body('url')
            .isURL()
            .withMessage('Valid URL is required'),
        body('provider')
            .optional()
            .isIn(['tesseract', 'google', 'azure', 'aws'])
            .withMessage('Provider must be tesseract, google, azure, or aws'),
        body('language')
            .optional()
            .isString()
            .withMessage('Language must be a string'),
        body('enhance_image')
            .optional()
            .isBoolean()
            .withMessage('Enhance image must be a boolean')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const ocrService = getOCRService(req);
            
            const {
                url,
                provider = 'tesseract',
                language = 'eng',
                enhance_image = true,
                detect_orientation = true
            } = req.body;
            
            const result = await ocrService.extractTextFromUrl({
                imageUrl: url,
                provider,
                language,
                enhanceImage: enhance_image,
                detectOrientation: detect_orientation,
                metadata: {
                    source_url: url,
                    user_id: req.user?.id
                }
            });
            
            res.json({
                success: true,
                data: {
                    text: result.text,
                    confidence: result.confidence,
                    language: result.detectedLanguage || language,
                    orientation: result.orientation,
                    metadata: {
                        provider,
                        processing_time: result.processingTime,
                        image_dimensions: result.imageDimensions,
                        source_url: url
                    }
                }
            });
            
        } catch (error) {
            console.error('URL OCR extraction error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Get supported languages for a provider
router.get('/languages/:provider',
    [
        param('provider')
            .isIn(['tesseract', 'google', 'azure', 'aws'])
            .withMessage('Provider must be tesseract, google, azure, or aws')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const ocrService = getOCRService(req);
            const { provider } = req.params;
            
            const languages = await ocrService.getSupportedLanguages(provider);
            
            res.json({
                success: true,
                data: {
                    provider,
                    languages
                }
            });
            
        } catch (error) {
            console.error('Get languages error:', error);
            res.status(500).json({
                success: false,
                error: error.message
            });
        }
    }
);

// Validate image for OCR processing
router.post('/validate',
    upload.single('file'),
    handleValidationErrors,
    async (req, res) => {
        try {
            if (!req.file) {
                return res.status(400).json({
                    success: false,
                    error: 'File is required'
                });
            }
            
            const ocrService = getOCRService(req);
            
            const validation = await ocrService.validateImage({
                imagePath: req.file.path,
                metadata: {
                    filename: req.file.originalname,
                    mimetype: req.file.mimetype,
                    size: req.file.size
                }
            });
            
            // Clean up uploaded file
            await fs.unlink(req.file.path).catch(() => {});
            
            res.json({
                success: true,
                data: validation
            });
            
        } catch (error) {
            console.error('Image validation error:', error);
            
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

// Enhance image for better OCR results
router.post('/enhance',
    upload.single('file'),
    [
        body('enhancement_type')
            .optional()
            .isIn(['auto', 'denoise', 'sharpen', 'contrast', 'brightness'])
            .withMessage('Enhancement type must be auto, denoise, sharpen, contrast, or brightness'),
        body('return_enhanced_image')
            .optional()
            .isBoolean()
            .withMessage('Return enhanced image must be a boolean')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            if (!req.file) {
                return res.status(400).json({
                    success: false,
                    error: 'File is required'
                });
            }
            
            const ocrService = getOCRService(req);
            
            const {
                enhancement_type = 'auto',
                return_enhanced_image = false
            } = req.body;
            
            const result = await ocrService.enhanceImage({
                imagePath: req.file.path,
                enhancementType: enhancement_type,
                returnEnhancedImage: return_enhanced_image
            });
            
            // Clean up uploaded file
            await fs.unlink(req.file.path).catch(() => {});
            
            const response = {
                success: true,
                data: {
                    enhancement_applied: result.enhancementApplied,
                    quality_score: result.qualityScore,
                    recommendations: result.recommendations
                }
            };
            
            if (return_enhanced_image && result.enhancedImagePath) {
                // Return enhanced image as base64
                const imageBuffer = await fs.readFile(result.enhancedImagePath);
                response.data.enhanced_image = {
                    data: imageBuffer.toString('base64'),
                    mimetype: req.file.mimetype
                };
                
                // Clean up enhanced image file
                await fs.unlink(result.enhancedImagePath).catch(() => {});
            }
            
            res.json(response);
            
        } catch (error) {
            console.error('Image enhancement error:', error);
            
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

// Get OCR job status (for async processing)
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
            const ocrService = getOCRService(req);
            const { jobId } = req.params;
            
            const jobStatus = await ocrService.getJobStatus(jobId);
            
            if (!jobStatus) {
                return res.status(404).json({
                    success: false,
                    error: 'Job not found'
                });
            }
            
            res.json({
                success: true,
                data: jobStatus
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

// Start async OCR job
router.post('/jobs',
    upload.single('file'),
    [
        body('provider')
            .optional()
            .isIn(['tesseract', 'google', 'azure', 'aws'])
            .withMessage('Provider must be tesseract, google, azure, or aws'),
        body('language')
            .optional()
            .isString()
            .withMessage('Language must be a string'),
        body('callback_url')
            .optional()
            .isURL()
            .withMessage('Callback URL must be a valid URL')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            if (!req.file) {
                return res.status(400).json({
                    success: false,
                    error: 'File is required'
                });
            }
            
            const ocrService = getOCRService(req);
            
            const {
                provider = 'tesseract',
                language = 'eng',
                callback_url
            } = req.body;
            
            const job = await ocrService.startAsyncJob({
                imagePath: req.file.path,
                provider,
                language,
                callbackUrl: callback_url,
                metadata: {
                    filename: req.file.originalname,
                    mimetype: req.file.mimetype,
                    size: req.file.size,
                    user_id: req.user?.id
                }
            });
            
            res.status(202).json({
                success: true,
                data: {
                    job_id: job.id,
                    status: job.status,
                    created_at: job.createdAt,
                    estimated_completion: job.estimatedCompletion
                }
            });
            
        } catch (error) {
            console.error('Start OCR job error:', error);
            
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

// Get OCR usage statistics
router.get('/usage',
    [
        query('start_date')
            .optional()
            .isISO8601()
            .withMessage('Start date must be a valid ISO 8601 date'),
        query('end_date')
            .optional()
            .isISO8601()
            .withMessage('End date must be a valid ISO 8601 date'),
        query('provider')
            .optional()
            .isIn(['tesseract', 'google', 'azure', 'aws'])
            .withMessage('Provider must be tesseract, google, azure, or aws')
    ],
    handleValidationErrors,
    async (req, res) => {
        try {
            const ocrService = getOCRService(req);
            
            const { start_date, end_date, provider } = req.query;
            
            const usage = await ocrService.getUsageStats({
                startDate: start_date,
                endDate: end_date,
                provider,
                userId: req.user?.id
            });
            
            res.json({
                success: true,
                data: usage
            });
            
        } catch (error) {
            console.error('Get OCR usage error:', error);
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
        const ocrService = getOCRService(req);
        
        const status = await ocrService.getStatus();
        
        res.json({
            success: true,
            data: status
        });
        
    } catch (error) {
        console.error('OCR status error:', error);
        res.status(500).json({
            success: false,
            error: error.message
        });
    }
});

module.exports = router;
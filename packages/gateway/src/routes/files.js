/**
 * File Management Routes
 * Routes for handling file uploads, downloads, and management
 */

const express = require('express');
const multer = require('multer');
const path = require('path');
const fs = require('fs').promises;
const sharp = require('sharp');
const ffmpeg = require('fluent-ffmpeg');
const ffmpegStatic = require('ffmpeg-static');
const validation = require('../middleware/validation');
const auth = require('../middleware/auth');
const errorHandler = require('../middleware/errorHandler');
const logger = require('../utils/logger');
const Helpers = require('../utils/helpers');
const config = require('../../config/config');

const router = express.Router();

// Set ffmpeg path
ffmpeg.setFfmpegPath(ffmpegStatic);

// Configure multer for file uploads
const storage = multer.diskStorage({
    destination: async (req, file, cb) => {
        const uploadPath = path.join(config.upload.tempPath, req.user.id);
        await Helpers.ensureDirectoryExists(uploadPath);
        cb(null, uploadPath);
    },
    filename: (req, file, cb) => {
        const uniqueSuffix = Date.now() + '-' + Math.round(Math.random() * 1E9);
        const sanitizedName = Helpers.sanitizeFilename(file.originalname);
        const ext = path.extname(sanitizedName);
        const name = path.basename(sanitizedName, ext);
        cb(null, `${name}-${uniqueSuffix}${ext}`);
    }
});

const upload = multer({
    storage: storage,
    limits: {
        fileSize: config.upload.maxFileSize,
        files: config.upload.maxFiles,
        fieldSize: 10 * 1024 * 1024 // 10MB
    },
    fileFilter: (req, file, cb) => {
        const allowedTypes = [
            // Images
            'image/jpeg', 'image/jpg', 'image/png', 'image/gif', 'image/webp', 'image/bmp', 'image/tiff',
            // Videos
            'video/mp4', 'video/avi', 'video/mov', 'video/wmv', 'video/flv', 'video/webm', 'video/mkv',
            // Audio
            'audio/mp3', 'audio/wav', 'audio/ogg', 'audio/m4a', 'audio/aac', 'audio/flac', 'audio/wma',
            // Documents
            'application/pdf',
            'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'application/vnd.ms-powerpoint',
            'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            'text/plain', 'text/csv', 'text/rtf',
            // Archives
            'application/zip', 'application/x-rar-compressed', 'application/x-7z-compressed'
        ];
        
        if (allowedTypes.includes(file.mimetype)) {
            cb(null, true);
        } else {
            cb(new Error(`File type ${file.mimetype} not allowed`), false);
        }
    }
});

/**
 * @route POST /files/upload
 * @desc Upload single file
 * @access Private
 */
router.post('/upload',
    auth.checkPermissions(['files:write']),
    upload.single('file'),
    validation.validateFiles({
        maxSize: config.upload.maxFileSize,
        required: true
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const file = req.file;
        
        if (!file) {
            throw errorHandler.validationError('File is required');
        }
        
        try {
            // Get file info
            const fileInfo = {
                id: Helpers.generateUUID(),
                originalName: file.originalname,
                filename: file.filename,
                path: file.path,
                size: file.size,
                mimetype: file.mimetype,
                userId: userId,
                uploadedAt: new Date().toISOString()
            };
            
            // Detect actual file type from buffer
            const buffer = await fs.readFile(file.path);
            const detectedType = await Helpers.detectFileType(buffer);
            
            if (detectedType) {
                fileInfo.detectedMimetype = detectedType.mime;
                fileInfo.extension = detectedType.ext;
            }
            
            // Generate thumbnail for images
            if (file.mimetype.startsWith('image/')) {
                const thumbnailPath = await generateImageThumbnail(file.path, userId);
                fileInfo.thumbnailPath = thumbnailPath;
            }
            
            // Generate preview for videos
            if (file.mimetype.startsWith('video/')) {
                const previewPath = await generateVideoPreview(file.path, userId);
                fileInfo.previewPath = previewPath;
            }
            
            // Store file info in database (implement based on your database)
            // await FileService.saveFileInfo(fileInfo);
            
            logger.info('File uploaded successfully', {
                userId,
                fileId: fileInfo.id,
                filename: fileInfo.filename,
                size: fileInfo.size,
                mimetype: fileInfo.mimetype
            });
            
            res.json({
                success: true,
                data: {
                    id: fileInfo.id,
                    filename: fileInfo.filename,
                    originalName: fileInfo.originalName,
                    size: fileInfo.size,
                    mimetype: fileInfo.mimetype,
                    uploadedAt: fileInfo.uploadedAt,
                    thumbnailUrl: fileInfo.thumbnailPath ? `/files/thumbnail/${fileInfo.id}` : null,
                    previewUrl: fileInfo.previewPath ? `/files/preview/${fileInfo.id}` : null
                },
                message: 'File uploaded successfully'
            });
            
        } catch (error) {
            // Clean up uploaded file on error
            await Helpers.safeRemoveFile(file.path);
            throw error;
        }
    })
);

/**
 * @route POST /files/upload/multiple
 * @desc Upload multiple files
 * @access Private
 */
router.post('/upload/multiple',
    auth.checkPermissions(['files:write']),
    upload.array('files', config.upload.maxFiles),
    validation.validateFiles({
        maxSize: config.upload.maxFileSize,
        required: true,
        multiple: true
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const files = req.files;
        
        if (!files || files.length === 0) {
            throw errorHandler.validationError('At least one file is required');
        }
        
        const uploadedFiles = [];
        const errors = [];
        
        for (const file of files) {
            try {
                // Process each file similar to single upload
                const fileInfo = {
                    id: Helpers.generateUUID(),
                    originalName: file.originalname,
                    filename: file.filename,
                    path: file.path,
                    size: file.size,
                    mimetype: file.mimetype,
                    userId: userId,
                    uploadedAt: new Date().toISOString()
                };
                
                // Generate thumbnails/previews
                if (file.mimetype.startsWith('image/')) {
                    fileInfo.thumbnailPath = await generateImageThumbnail(file.path, userId);
                }
                
                if (file.mimetype.startsWith('video/')) {
                    fileInfo.previewPath = await generateVideoPreview(file.path, userId);
                }
                
                // Store file info
                // await FileService.saveFileInfo(fileInfo);
                
                uploadedFiles.push({
                    id: fileInfo.id,
                    filename: fileInfo.filename,
                    originalName: fileInfo.originalName,
                    size: fileInfo.size,
                    mimetype: fileInfo.mimetype,
                    uploadedAt: fileInfo.uploadedAt,
                    thumbnailUrl: fileInfo.thumbnailPath ? `/files/thumbnail/${fileInfo.id}` : null,
                    previewUrl: fileInfo.previewPath ? `/files/preview/${fileInfo.id}` : null
                });
                
            } catch (error) {
                errors.push({
                    filename: file.originalname,
                    error: error.message
                });
                
                // Clean up failed file
                await Helpers.safeRemoveFile(file.path);
            }
        }
        
        logger.info('Multiple files upload completed', {
            userId,
            totalFiles: files.length,
            successCount: uploadedFiles.length,
            errorCount: errors.length
        });
        
        res.json({
            success: true,
            data: {
                uploaded: uploadedFiles,
                errors: errors,
                summary: {
                    total: files.length,
                    success: uploadedFiles.length,
                    failed: errors.length
                }
            },
            message: `${uploadedFiles.length} files uploaded successfully`
        });
    })
);

/**
 * @route GET /files/:fileId
 * @desc Download file
 * @access Private
 */
router.get('/:fileId',
    auth.checkPermissions(['files:read']),
    validation.validateParams({
        fileId: {
            type: 'string',
            required: true,
            pattern: /^[a-zA-Z0-9-_]+$/
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { fileId } = req.validatedParams;
        
        // Get file info from database
        // const fileInfo = await FileService.getFileInfo(fileId, userId);
        
        // For demo purposes, create mock file info
        const fileInfo = {
            id: fileId,
            path: path.join(config.upload.tempPath, userId, 'sample.txt'),
            originalName: 'sample.txt',
            mimetype: 'text/plain',
            size: 1024
        };
        
        if (!fileInfo) {
            return res.status(404).json({
                success: false,
                error: 'File not found',
                code: 'FILE_NOT_FOUND'
            });
        }
        
        // Check if file exists
        const fileExists = await Helpers.fileExists(fileInfo.path);
        if (!fileExists) {
            return res.status(404).json({
                success: false,
                error: 'File not found on disk',
                code: 'FILE_NOT_FOUND_ON_DISK'
            });
        }
        
        // Set appropriate headers
        res.setHeader('Content-Type', fileInfo.mimetype);
        res.setHeader('Content-Disposition', `attachment; filename="${fileInfo.originalName}"`);
        res.setHeader('Content-Length', fileInfo.size);
        
        // Stream file
        const fileStream = require('fs').createReadStream(fileInfo.path);
        fileStream.pipe(res);
        
        logger.info('File downloaded', {
            userId,
            fileId,
            filename: fileInfo.originalName
        });
    })
);

/**
 * @route GET /files/thumbnail/:fileId
 * @desc Get file thumbnail
 * @access Private
 */
router.get('/thumbnail/:fileId',
    auth.checkPermissions(['files:read']),
    validation.validateParams({
        fileId: {
            type: 'string',
            required: true,
            pattern: /^[a-zA-Z0-9-_]+$/
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { fileId } = req.validatedParams;
        
        // Get file info
        // const fileInfo = await FileService.getFileInfo(fileId, userId);
        
        // Mock file info for demo
        const fileInfo = {
            thumbnailPath: path.join(config.upload.tempPath, userId, 'thumbnails', `${fileId}_thumb.jpg`)
        };
        
        if (!fileInfo || !fileInfo.thumbnailPath) {
            return res.status(404).json({
                success: false,
                error: 'Thumbnail not found',
                code: 'THUMBNAIL_NOT_FOUND'
            });
        }
        
        const thumbnailExists = await Helpers.fileExists(fileInfo.thumbnailPath);
        if (!thumbnailExists) {
            return res.status(404).json({
                success: false,
                error: 'Thumbnail file not found',
                code: 'THUMBNAIL_FILE_NOT_FOUND'
            });
        }
        
        res.setHeader('Content-Type', 'image/jpeg');
        res.setHeader('Cache-Control', 'public, max-age=86400'); // Cache for 1 day
        
        const thumbnailStream = require('fs').createReadStream(fileInfo.thumbnailPath);
        thumbnailStream.pipe(res);
    })
);

/**
 * @route GET /files/preview/:fileId
 * @desc Get file preview
 * @access Private
 */
router.get('/preview/:fileId',
    auth.checkPermissions(['files:read']),
    validation.validateParams({
        fileId: {
            type: 'string',
            required: true,
            pattern: /^[a-zA-Z0-9-_]+$/
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { fileId } = req.validatedParams;
        
        // Get file info
        // const fileInfo = await FileService.getFileInfo(fileId, userId);
        
        // Mock file info for demo
        const fileInfo = {
            previewPath: path.join(config.upload.tempPath, userId, 'previews', `${fileId}_preview.jpg`)
        };
        
        if (!fileInfo || !fileInfo.previewPath) {
            return res.status(404).json({
                success: false,
                error: 'Preview not found',
                code: 'PREVIEW_NOT_FOUND'
            });
        }
        
        const previewExists = await Helpers.fileExists(fileInfo.previewPath);
        if (!previewExists) {
            return res.status(404).json({
                success: false,
                error: 'Preview file not found',
                code: 'PREVIEW_FILE_NOT_FOUND'
            });
        }
        
        res.setHeader('Content-Type', 'image/jpeg');
        res.setHeader('Cache-Control', 'public, max-age=86400');
        
        const previewStream = require('fs').createReadStream(fileInfo.previewPath);
        previewStream.pipe(res);
    })
);

/**
 * @route DELETE /files/:fileId
 * @desc Delete file
 * @access Private
 */
router.delete('/:fileId',
    auth.checkPermissions(['files:delete']),
    validation.validateParams({
        fileId: {
            type: 'string',
            required: true,
            pattern: /^[a-zA-Z0-9-_]+$/
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { fileId } = req.validatedParams;
        
        // Get file info
        // const fileInfo = await FileService.getFileInfo(fileId, userId);
        
        // Delete file from disk
        // await Helpers.safeRemoveFile(fileInfo.path);
        
        // Delete thumbnails and previews
        // if (fileInfo.thumbnailPath) {
        //     await Helpers.safeRemoveFile(fileInfo.thumbnailPath);
        // }
        // if (fileInfo.previewPath) {
        //     await Helpers.safeRemoveFile(fileInfo.previewPath);
        // }
        
        // Delete from database
        // await FileService.deleteFile(fileId, userId);
        
        logger.info('File deleted', {
            userId,
            fileId
        });
        
        res.json({
            success: true,
            message: 'File deleted successfully'
        });
    })
);

/**
 * @route GET /files
 * @desc List user files
 * @access Private
 */
router.get('/',
    auth.checkPermissions(['files:read']),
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
        type: {
            type: 'string',
            required: false,
            enum: ['image', 'video', 'audio', 'document', 'archive']
        },
        search: {
            type: 'string',
            required: false,
            maxLength: 255
        },
        sortBy: {
            type: 'string',
            enum: ['name', 'size', 'date', 'type'],
            default: 'date'
        },
        sortOrder: {
            type: 'string',
            enum: ['asc', 'desc'],
            default: 'desc'
        }
    }),
    errorHandler.asyncHandler(async (req, res) => {
        const userId = req.user.id;
        const { page, limit, type, search, sortBy, sortOrder } = req.validatedQuery;
        
        // Get files from database
        // const result = await FileService.getUserFiles(userId, {
        //     page, limit, type, search, sortBy, sortOrder
        // });
        
        // Mock result for demo
        const result = {
            files: [],
            total: 0
        };
        
        res.json({
            success: true,
            data: result.files,
            pagination: {
                page,
                limit,
                total: result.total,
                pages: Math.ceil(result.total / limit)
            }
        });
    })
);

/**
 * Generate image thumbnail
 */
async function generateImageThumbnail(imagePath, userId) {
    try {
        const thumbnailDir = path.join(config.upload.tempPath, userId, 'thumbnails');
        await Helpers.ensureDirectoryExists(thumbnailDir);
        
        const filename = path.basename(imagePath, path.extname(imagePath));
        const thumbnailPath = path.join(thumbnailDir, `${filename}_thumb.jpg`);
        
        await sharp(imagePath)
            .resize(200, 200, {
                fit: 'cover',
                position: 'center'
            })
            .jpeg({ quality: 80 })
            .toFile(thumbnailPath);
        
        return thumbnailPath;
    } catch (error) {
        logger.error('Thumbnail generation failed', {
            imagePath,
            userId,
            error: error.message
        });
        return null;
    }
}

/**
 * Generate video preview
 */
async function generateVideoPreview(videoPath, userId) {
    return new Promise(async (resolve, reject) => {
        try {
            const previewDir = path.join(config.upload.tempPath, userId, 'previews');
            await Helpers.ensureDirectoryExists(previewDir);
            
            const filename = path.basename(videoPath, path.extname(videoPath));
            const previewPath = path.join(previewDir, `${filename}_preview.jpg`);
            
            ffmpeg(videoPath)
                .screenshots({
                    timestamps: ['10%'],
                    filename: `${filename}_preview.jpg`,
                    folder: previewDir,
                    size: '320x240'
                })
                .on('end', () => {
                    resolve(previewPath);
                })
                .on('error', (error) => {
                    logger.error('Video preview generation failed', {
                        videoPath,
                        userId,
                        error: error.message
                    });
                    resolve(null);
                });
        } catch (error) {
            logger.error('Video preview generation error', {
                videoPath,
                userId,
                error: error.message
            });
            resolve(null);
        }
    });
}

module.exports = router;
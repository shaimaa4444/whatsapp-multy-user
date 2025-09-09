/**
 * File Service
 * Handles file operations for WhatsApp Gateway
 */

const fs = require('fs').promises;
const path = require('path');
const crypto = require('crypto');
const sharp = require('sharp');
const ffmpeg = require('fluent-ffmpeg');
const mime = require('mime-types');
const logger = require('../utils/logger');
const config = require('../../config/config');

class FileService {
    constructor() {
        this.uploadDir = config.files.uploadDir || './uploads';
        this.maxFileSize = config.files.maxFileSize || 50 * 1024 * 1024; // 50MB
        this.allowedTypes = config.files.allowedTypes || [
            'image/jpeg', 'image/png', 'image/gif', 'image/webp',
            'video/mp4', 'video/avi', 'video/mov', 'video/wmv',
            'audio/mp3', 'audio/wav', 'audio/ogg', 'audio/m4a',
            'application/pdf', 'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'text/plain', 'text/csv'
        ];
        
        this.initializeDirectories();
        logger.info('File Service initialized');
    }

    /**
     * Initialize upload directories
     */
    async initializeDirectories() {
        try {
            const directories = [
                this.uploadDir,
                path.join(this.uploadDir, 'images'),
                path.join(this.uploadDir, 'videos'),
                path.join(this.uploadDir, 'audio'),
                path.join(this.uploadDir, 'documents'),
                path.join(this.uploadDir, 'temp'),
                path.join(this.uploadDir, 'processed')
            ];

            for (const dir of directories) {
                await fs.mkdir(dir, { recursive: true });
            }

            logger.info('Upload directories initialized');
        } catch (error) {
            logger.error('Error initializing directories:', error);
            throw error;
        }
    }

    /**
     * Save uploaded file
     */
    async saveFile(file, userId, options = {}) {
        try {
            const { category = 'general', compress = false } = options;
            
            // Validate file
            this.validateFile(file);
            
            // Generate unique filename
            const fileExtension = path.extname(file.originalname);
            const fileName = this.generateFileName(file.originalname, userId);
            const fullFileName = fileName + fileExtension;
            
            // Determine subdirectory based on file type
            const subDir = this.getSubDirectory(file.mimetype);
            const filePath = path.join(this.uploadDir, subDir, fullFileName);
            
            // Read file buffer
            let fileBuffer = file.buffer || await fs.readFile(file.path);
            
            // Process file if needed
            if (compress && this.isImage(file.mimetype)) {
                fileBuffer = await this.compressImage(fileBuffer);
            } else if (compress && this.isVideo(file.mimetype)) {
                fileBuffer = await this.compressVideo(file.path || fileBuffer, filePath);
            }
            
            // Save file
            await fs.writeFile(filePath, fileBuffer);
            
            // Generate file info
            const fileInfo = {
                id: fileName,
                originalName: file.originalname,
                fileName: fullFileName,
                filePath,
                relativePath: path.join(subDir, fullFileName),
                mimeType: file.mimetype,
                size: fileBuffer.length,
                userId,
                category,
                uploadedAt: new Date(),
                hash: this.generateFileHash(fileBuffer)
            };
            
            // Get additional metadata
            if (this.isImage(file.mimetype)) {
                fileInfo.metadata = await this.getImageMetadata(filePath);
            } else if (this.isVideo(file.mimetype)) {
                fileInfo.metadata = await this.getVideoMetadata(filePath);
            } else if (this.isAudio(file.mimetype)) {
                fileInfo.metadata = await this.getAudioMetadata(filePath);
            }
            
            logger.info(`File saved successfully`, {
                fileName: fullFileName,
                size: fileInfo.size,
                userId
            });
            
            return fileInfo;
            
        } catch (error) {
            logger.error('Error saving file:', error);
            throw error;
        }
    }

    /**
     * Validate uploaded file
     */
    validateFile(file) {
        if (!file) {
            throw new Error('No file provided');
        }
        
        if (file.size > this.maxFileSize) {
            throw new Error(`File size exceeds maximum allowed size of ${this.maxFileSize / 1024 / 1024}MB`);
        }
        
        if (!this.allowedTypes.includes(file.mimetype)) {
            throw new Error(`File type ${file.mimetype} is not allowed`);
        }
    }

    /**
     * Generate unique filename
     */
    generateFileName(originalName, userId) {
        const timestamp = Date.now();
        const random = crypto.randomBytes(8).toString('hex');
        const baseName = path.parse(originalName).name.replace(/[^a-zA-Z0-9]/g, '_');
        return `${userId}_${timestamp}_${random}_${baseName}`;
    }

    /**
     * Generate file hash
     */
    generateFileHash(buffer) {
        return crypto.createHash('sha256').update(buffer).digest('hex');
    }

    /**
     * Get subdirectory based on file type
     */
    getSubDirectory(mimeType) {
        if (this.isImage(mimeType)) return 'images';
        if (this.isVideo(mimeType)) return 'videos';
        if (this.isAudio(mimeType)) return 'audio';
        return 'documents';
    }

    /**
     * Check if file is image
     */
    isImage(mimeType) {
        return mimeType.startsWith('image/');
    }

    /**
     * Check if file is video
     */
    isVideo(mimeType) {
        return mimeType.startsWith('video/');
    }

    /**
     * Check if file is audio
     */
    isAudio(mimeType) {
        return mimeType.startsWith('audio/');
    }

    /**
     * Compress image
     */
    async compressImage(buffer, options = {}) {
        try {
            const {
                quality = 80,
                maxWidth = 1920,
                maxHeight = 1080,
                format = 'jpeg'
            } = options;
            
            let sharpInstance = sharp(buffer)
                .resize(maxWidth, maxHeight, {
                    fit: 'inside',
                    withoutEnlargement: true
                });
            
            if (format === 'jpeg') {
                sharpInstance = sharpInstance.jpeg({ quality });
            } else if (format === 'png') {
                sharpInstance = sharpInstance.png({ quality });
            } else if (format === 'webp') {
                sharpInstance = sharpInstance.webp({ quality });
            }
            
            return await sharpInstance.toBuffer();
            
        } catch (error) {
            logger.error('Error compressing image:', error);
            throw error;
        }
    }

    /**
     * Compress video
     */
    async compressVideo(inputPath, outputPath, options = {}) {
        return new Promise((resolve, reject) => {
            try {
                const {
                    quality = 'medium',
                    maxWidth = 1280,
                    maxHeight = 720,
                    bitrate = '1000k'
                } = options;
                
                ffmpeg(inputPath)
                    .videoCodec('libx264')
                    .audioCodec('aac')
                    .videoBitrate(bitrate)
                    .size(`${maxWidth}x${maxHeight}`)
                    .autopad()
                    .on('end', async () => {
                        try {
                            const compressedBuffer = await fs.readFile(outputPath);
                            resolve(compressedBuffer);
                        } catch (error) {
                            reject(error);
                        }
                    })
                    .on('error', (error) => {
                        logger.error('Error compressing video:', error);
                        reject(error);
                    })
                    .save(outputPath);
                    
            } catch (error) {
                reject(error);
            }
        });
    }

    /**
     * Get image metadata
     */
    async getImageMetadata(filePath) {
        try {
            const metadata = await sharp(filePath).metadata();
            return {
                width: metadata.width,
                height: metadata.height,
                format: metadata.format,
                channels: metadata.channels,
                hasAlpha: metadata.hasAlpha,
                orientation: metadata.orientation
            };
        } catch (error) {
            logger.error('Error getting image metadata:', error);
            return null;
        }
    }

    /**
     * Get video metadata
     */
    async getVideoMetadata(filePath) {
        return new Promise((resolve) => {
            ffmpeg.ffprobe(filePath, (error, metadata) => {
                if (error) {
                    logger.error('Error getting video metadata:', error);
                    resolve(null);
                    return;
                }
                
                const videoStream = metadata.streams.find(s => s.codec_type === 'video');
                const audioStream = metadata.streams.find(s => s.codec_type === 'audio');
                
                resolve({
                    duration: metadata.format.duration,
                    size: metadata.format.size,
                    bitrate: metadata.format.bit_rate,
                    video: videoStream ? {
                        codec: videoStream.codec_name,
                        width: videoStream.width,
                        height: videoStream.height,
                        fps: eval(videoStream.r_frame_rate),
                        bitrate: videoStream.bit_rate
                    } : null,
                    audio: audioStream ? {
                        codec: audioStream.codec_name,
                        sampleRate: audioStream.sample_rate,
                        channels: audioStream.channels,
                        bitrate: audioStream.bit_rate
                    } : null
                });
            });
        });
    }

    /**
     * Get audio metadata
     */
    async getAudioMetadata(filePath) {
        return new Promise((resolve) => {
            ffmpeg.ffprobe(filePath, (error, metadata) => {
                if (error) {
                    logger.error('Error getting audio metadata:', error);
                    resolve(null);
                    return;
                }
                
                const audioStream = metadata.streams.find(s => s.codec_type === 'audio');
                
                resolve({
                    duration: metadata.format.duration,
                    size: metadata.format.size,
                    bitrate: metadata.format.bit_rate,
                    codec: audioStream?.codec_name,
                    sampleRate: audioStream?.sample_rate,
                    channels: audioStream?.channels,
                    title: metadata.format.tags?.title,
                    artist: metadata.format.tags?.artist,
                    album: metadata.format.tags?.album
                });
            });
        });
    }

    /**
     * Get file by ID
     */
    async getFile(fileId, userId = null) {
        try {
            // Search in all subdirectories
            const subDirs = ['images', 'videos', 'audio', 'documents'];
            
            for (const subDir of subDirs) {
                const dirPath = path.join(this.uploadDir, subDir);
                const files = await fs.readdir(dirPath);
                
                const matchingFile = files.find(file => file.startsWith(fileId));
                if (matchingFile) {
                    const filePath = path.join(dirPath, matchingFile);
                    const stats = await fs.stat(filePath);
                    
                    return {
                        id: fileId,
                        fileName: matchingFile,
                        filePath,
                        relativePath: path.join(subDir, matchingFile),
                        mimeType: mime.lookup(matchingFile) || 'application/octet-stream',
                        size: stats.size,
                        createdAt: stats.birthtime,
                        modifiedAt: stats.mtime
                    };
                }
            }
            
            throw new Error('File not found');
            
        } catch (error) {
            logger.error(`Error getting file ${fileId}:`, error);
            throw error;
        }
    }

    /**
     * Read file buffer
     */
    async readFile(fileId, userId = null) {
        try {
            const fileInfo = await this.getFile(fileId, userId);
            const buffer = await fs.readFile(fileInfo.filePath);
            
            return {
                buffer,
                mimeType: fileInfo.mimeType,
                fileName: fileInfo.fileName,
                size: fileInfo.size
            };
            
        } catch (error) {
            logger.error(`Error reading file ${fileId}:`, error);
            throw error;
        }
    }

    /**
     * Delete file
     */
    async deleteFile(fileId, userId = null) {
        try {
            const fileInfo = await this.getFile(fileId, userId);
            await fs.unlink(fileInfo.filePath);
            
            logger.info(`File deleted successfully`, {
                fileId,
                fileName: fileInfo.fileName,
                userId
            });
            
            return true;
            
        } catch (error) {
            logger.error(`Error deleting file ${fileId}:`, error);
            throw error;
        }
    }

    /**
     * Generate thumbnail for image
     */
    async generateThumbnail(filePath, options = {}) {
        try {
            const {
                width = 200,
                height = 200,
                quality = 80
            } = options;
            
            const thumbnailBuffer = await sharp(filePath)
                .resize(width, height, {
                    fit: 'cover',
                    position: 'center'
                })
                .jpeg({ quality })
                .toBuffer();
            
            return thumbnailBuffer;
            
        } catch (error) {
            logger.error('Error generating thumbnail:', error);
            throw error;
        }
    }

    /**
     * Generate video thumbnail
     */
    async generateVideoThumbnail(filePath, options = {}) {
        return new Promise((resolve, reject) => {
            try {
                const {
                    timestamp = '00:00:01',
                    width = 200,
                    height = 200
                } = options;
                
                const tempPath = path.join(this.uploadDir, 'temp', `thumb_${Date.now()}.jpg`);
                
                ffmpeg(filePath)
                    .seekInput(timestamp)
                    .frames(1)
                    .size(`${width}x${height}`)
                    .on('end', async () => {
                        try {
                            const thumbnailBuffer = await fs.readFile(tempPath);
                            await fs.unlink(tempPath); // Clean up temp file
                            resolve(thumbnailBuffer);
                        } catch (error) {
                            reject(error);
                        }
                    })
                    .on('error', (error) => {
                        logger.error('Error generating video thumbnail:', error);
                        reject(error);
                    })
                    .save(tempPath);
                    
            } catch (error) {
                reject(error);
            }
        });
    }

    /**
     * Convert audio format
     */
    async convertAudio(inputPath, outputFormat = 'mp3', options = {}) {
        return new Promise((resolve, reject) => {
            try {
                const {
                    bitrate = '128k',
                    sampleRate = 44100
                } = options;
                
                const outputPath = path.join(
                    this.uploadDir,
                    'processed',
                    `${Date.now()}.${outputFormat}`
                );
                
                ffmpeg(inputPath)
                    .audioCodec(outputFormat === 'mp3' ? 'libmp3lame' : 'aac')
                    .audioBitrate(bitrate)
                    .audioFrequency(sampleRate)
                    .on('end', async () => {
                        try {
                            const convertedBuffer = await fs.readFile(outputPath);
                            resolve({
                                buffer: convertedBuffer,
                                path: outputPath,
                                format: outputFormat
                            });
                        } catch (error) {
                            reject(error);
                        }
                    })
                    .on('error', (error) => {
                        logger.error('Error converting audio:', error);
                        reject(error);
                    })
                    .save(outputPath);
                    
            } catch (error) {
                reject(error);
            }
        });
    }

    /**
     * Clean up old files
     */
    async cleanupOldFiles(maxAge = 7 * 24 * 60 * 60 * 1000) { // 7 days
        try {
            const subDirs = ['images', 'videos', 'audio', 'documents', 'temp', 'processed'];
            let deletedCount = 0;
            
            for (const subDir of subDirs) {
                const dirPath = path.join(this.uploadDir, subDir);
                
                try {
                    const files = await fs.readdir(dirPath);
                    
                    for (const file of files) {
                        const filePath = path.join(dirPath, file);
                        const stats = await fs.stat(filePath);
                        
                        const age = Date.now() - stats.mtime.getTime();
                        if (age > maxAge) {
                            await fs.unlink(filePath);
                            deletedCount++;
                        }
                    }
                } catch (error) {
                    logger.warn(`Error cleaning up directory ${subDir}:`, error);
                }
            }
            
            logger.info(`Cleanup completed. Deleted ${deletedCount} old files`);
            return deletedCount;
            
        } catch (error) {
            logger.error('Error during file cleanup:', error);
            throw error;
        }
    }

    /**
     * Get storage statistics
     */
    async getStorageStats() {
        try {
            const stats = {
                totalFiles: 0,
                totalSize: 0,
                byType: {
                    images: { count: 0, size: 0 },
                    videos: { count: 0, size: 0 },
                    audio: { count: 0, size: 0 },
                    documents: { count: 0, size: 0 }
                }
            };
            
            const subDirs = ['images', 'videos', 'audio', 'documents'];
            
            for (const subDir of subDirs) {
                const dirPath = path.join(this.uploadDir, subDir);
                
                try {
                    const files = await fs.readdir(dirPath);
                    
                    for (const file of files) {
                        const filePath = path.join(dirPath, file);
                        const fileStats = await fs.stat(filePath);
                        
                        stats.totalFiles++;
                        stats.totalSize += fileStats.size;
                        stats.byType[subDir].count++;
                        stats.byType[subDir].size += fileStats.size;
                    }
                } catch (error) {
                    logger.warn(`Error getting stats for directory ${subDir}:`, error);
                }
            }
            
            return stats;
            
        } catch (error) {
            logger.error('Error getting storage stats:', error);
            throw error;
        }
    }

    /**
     * Shutdown file service
     */
    async shutdown() {
        logger.info('Shutting down File Service...');
        // Cleanup any temporary files
        try {
            const tempDir = path.join(this.uploadDir, 'temp');
            const tempFiles = await fs.readdir(tempDir);
            
            for (const file of tempFiles) {
                await fs.unlink(path.join(tempDir, file));
            }
            
            logger.info('Temporary files cleaned up');
        } catch (error) {
            logger.warn('Error cleaning up temporary files:', error);
        }
        
        logger.info('File Service shutdown complete');
    }
}

module.exports = FileService;
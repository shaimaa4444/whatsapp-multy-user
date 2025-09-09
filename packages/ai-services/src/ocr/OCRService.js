/**
 * OCR (Optical Character Recognition) Service
 * Handles text extraction from images and documents
 */

const Tesseract = require('tesseract.js');
const vision = require('@google-cloud/vision');
const { ComputerVisionClient } = require('@azure/cognitiveservices-computervision');
const { CognitiveServicesCredentials } = require('@azure/ms-rest-azure-js');
const AWS = require('aws-sdk');
const sharp = require('sharp');
const EventEmitter = require('events');
const crypto = require('crypto');
const fs = require('fs').promises;
const path = require('path');

class OCRService extends EventEmitter {
    constructor(options = {}) {
        super();
        
        this.providers = options.providers || {};
        this.defaultProvider = options.defaultProvider || 'tesseract';
        this.redis = options.redis;
        this.logger = options.logger || console;
        
        this.clients = {};
        this.config = {
            preprocessing: options.preprocessing || {
                enabled: true,
                resize: { width: 2000, height: 2000, fit: 'inside' },
                enhance: true,
                denoise: true,
                sharpen: true
            },
            caching: options.caching || { enabled: true, ttl: 86400 },
            languages: options.languages || ['eng', 'ara'],
            confidence: options.confidence || 60,
            maxFileSize: options.maxFileSize || 10 * 1024 * 1024, // 10MB
            supportedFormats: options.supportedFormats || ['jpg', 'jpeg', 'png', 'gif', 'bmp', 'tiff', 'pdf']
        };
        
        this.metrics = {
            requests: 0,
            successful: 0,
            failed: 0,
            cacheHits: 0,
            totalProcessingTime: 0,
            averageConfidence: 0
        };
        
        this.isInitialized = false;
    }
    
    async initialize() {
        try {
            this.logger.info('Initializing OCR Service...');
            
            // Initialize Tesseract
            if (this.providers.tesseract?.enabled !== false) {
                await this.initializeTesseract();
            }
            
            // Initialize Google Vision
            if (this.providers.google?.keyFilename || this.providers.google?.credentials) {
                await this.initializeGoogleVision();
            }
            
            // Initialize Azure Computer Vision
            if (this.providers.azure?.apiKey && this.providers.azure?.endpoint) {
                await this.initializeAzureVision();
            }
            
            // Initialize AWS Textract
            if (this.providers.aws?.accessKeyId && this.providers.aws?.secretAccessKey) {
                await this.initializeAWSTextract();
            }
            
            this.isInitialized = true;
            this.logger.info('OCR Service initialized successfully');
            
        } catch (error) {
            this.logger.error('Failed to initialize OCR Service:', error);
            throw error;
        }
    }
    
    async initializeTesseract() {
        try {
            // Tesseract doesn't need explicit initialization
            this.clients.tesseract = {
                ready: true,
                languages: this.config.languages
            };
            this.logger.info('Tesseract OCR initialized');
        } catch (error) {
            this.logger.error('Failed to initialize Tesseract:', error);
            throw error;
        }
    }
    
    async initializeGoogleVision() {
        try {
            const config = {};
            
            if (this.providers.google.keyFilename) {
                config.keyFilename = this.providers.google.keyFilename;
            } else if (this.providers.google.credentials) {
                config.credentials = this.providers.google.credentials;
            }
            
            this.clients.google = new vision.ImageAnnotatorClient(config);
            
            // Test connection
            await this.clients.google.textDetection({ image: { content: Buffer.alloc(0) } })
                .catch(() => {}); // Ignore test error
            
            this.logger.info('Google Vision API initialized');
        } catch (error) {
            this.logger.error('Failed to initialize Google Vision:', error);
            throw error;
        }
    }
    
    async initializeAzureVision() {
        try {
            const credentials = new CognitiveServicesCredentials(this.providers.azure.apiKey);
            this.clients.azure = new ComputerVisionClient(credentials, this.providers.azure.endpoint);
            
            this.logger.info('Azure Computer Vision initialized');
        } catch (error) {
            this.logger.error('Failed to initialize Azure Vision:', error);
            throw error;
        }
    }
    
    async initializeAWSTextract() {
        try {
            AWS.config.update({
                accessKeyId: this.providers.aws.accessKeyId,
                secretAccessKey: this.providers.aws.secretAccessKey,
                region: this.providers.aws.region || 'us-east-1'
            });
            
            this.clients.aws = new AWS.Textract();
            
            this.logger.info('AWS Textract initialized');
        } catch (error) {
            this.logger.error('Failed to initialize AWS Textract:', error);
            throw error;
        }
    }
    
    async extractText(options = {}) {
        const {
            imageBuffer,
            imagePath,
            imageUrl,
            provider = this.defaultProvider,
            language = 'eng',
            preprocessing = true,
            userId,
            metadata = {}
        } = options;
        
        const startTime = Date.now();
        this.metrics.requests++;
        
        try {
            this.logger.info('Starting OCR text extraction', {
                provider,
                language,
                userId,
                hasBuffer: !!imageBuffer,
                hasPath: !!imagePath,
                hasUrl: !!imageUrl
            });
            
            // Validate inputs
            this.validateExtractionRequest(options);
            
            // Get image buffer
            let buffer = imageBuffer;
            if (!buffer) {
                if (imagePath) {
                    buffer = await fs.readFile(imagePath);
                } else if (imageUrl) {
                    buffer = await this.downloadImage(imageUrl);
                }
            }
            
            // Validate file size
            if (buffer.length > this.config.maxFileSize) {
                throw new Error(`File size exceeds maximum limit of ${this.config.maxFileSize} bytes`);
            }
            
            // Check cache
            const cacheKey = this.generateCacheKey(buffer, provider, language);
            if (this.config.caching.enabled) {
                const cached = await this.getFromCache(cacheKey);
                if (cached) {
                    this.metrics.cacheHits++;
                    this.logger.info('Returning cached OCR result');
                    return cached;
                }
            }
            
            // Preprocess image if enabled
            if (preprocessing && this.config.preprocessing.enabled) {
                buffer = await this.preprocessImage(buffer);
            }
            
            // Extract text using specified provider
            let result;
            switch (provider) {
                case 'tesseract':
                    result = await this.extractWithTesseract(buffer, language);
                    break;
                case 'google':
                    result = await this.extractWithGoogle(buffer);
                    break;
                case 'azure':
                    result = await this.extractWithAzure(buffer);
                    break;
                case 'aws':
                    result = await this.extractWithAWS(buffer);
                    break;
                default:
                    throw new Error(`Unsupported OCR provider: ${provider}`);
            }
            
            const endTime = Date.now();
            const processingTime = endTime - startTime;
            
            // Update metrics
            this.metrics.successful++;
            this.metrics.totalProcessingTime += processingTime;
            this.metrics.averageConfidence = (
                (this.metrics.averageConfidence * (this.metrics.successful - 1) + result.confidence) /
                this.metrics.successful
            );
            
            const finalResult = {
                ...result,
                provider,
                language,
                processingTime,
                timestamp: new Date().toISOString(),
                metadata: {
                    ...metadata,
                    fileSize: buffer.length,
                    preprocessed: preprocessing && this.config.preprocessing.enabled
                }
            };
            
            // Cache result
            if (this.config.caching.enabled) {
                await this.saveToCache(cacheKey, finalResult, this.config.caching.ttl);
            }
            
            // Log and emit event
            this.logger.info('OCR extraction completed', {
                provider,
                language,
                userId,
                confidence: result.confidence,
                textLength: result.text.length,
                processingTime
            });
            
            this.emit('text_extracted', {
                provider,
                language,
                userId,
                confidence: result.confidence,
                textLength: result.text.length,
                processingTime,
                metadata
            });
            
            return finalResult;
            
        } catch (error) {
            this.metrics.failed++;
            const processingTime = Date.now() - startTime;
            
            this.logger.error('OCR extraction failed:', {
                error: error.message,
                provider,
                language,
                userId,
                processingTime
            });
            
            this.emit('extraction_error', {
                error,
                provider,
                language,
                userId,
                processingTime,
                metadata
            });
            
            throw error;
        }
    }
    
    async extractWithTesseract(buffer, language) {
        try {
            const { data } = await Tesseract.recognize(buffer, language, {
                logger: (m) => {
                    if (m.status === 'recognizing text') {
                        this.logger.debug(`Tesseract progress: ${Math.round(m.progress * 100)}%`);
                    }
                }
            });
            
            return {
                text: data.text.trim(),
                confidence: data.confidence,
                words: data.words.map(word => ({
                    text: word.text,
                    confidence: word.confidence,
                    bbox: word.bbox
                })),
                lines: data.lines.map(line => ({
                    text: line.text,
                    confidence: line.confidence,
                    bbox: line.bbox
                })),
                blocks: data.blocks.map(block => ({
                    text: block.text,
                    confidence: block.confidence,
                    bbox: block.bbox
                }))
            };
        } catch (error) {
            this.logger.error('Tesseract extraction failed:', error);
            throw error;
        }
    }
    
    async extractWithGoogle(buffer) {
        try {
            const [result] = await this.clients.google.textDetection({
                image: { content: buffer }
            });
            
            const detections = result.textAnnotations;
            if (!detections || detections.length === 0) {
                return {
                    text: '',
                    confidence: 0,
                    words: [],
                    lines: [],
                    blocks: []
                };
            }
            
            const fullText = detections[0].description;
            const words = detections.slice(1).map(detection => ({
                text: detection.description,
                confidence: 95, // Google doesn't provide word-level confidence
                bbox: this.convertGoogleBbox(detection.boundingPoly)
            }));
            
            return {
                text: fullText.trim(),
                confidence: 95, // Google doesn't provide overall confidence
                words,
                lines: this.groupWordsIntoLines(words),
                blocks: [{
                    text: fullText.trim(),
                    confidence: 95,
                    bbox: this.convertGoogleBbox(detections[0].boundingPoly)
                }]
            };
        } catch (error) {
            this.logger.error('Google Vision extraction failed:', error);
            throw error;
        }
    }
    
    async extractWithAzure(buffer) {
        try {
            const result = await this.clients.azure.recognizeText(
                buffer,
                {
                    mode: 'Printed'
                }
            );
            
            // Azure returns operation location, need to poll for results
            const operationId = result.operationLocation.split('/').pop();
            
            let ocrResult;
            let attempts = 0;
            const maxAttempts = 30;
            
            while (attempts < maxAttempts) {
                await new Promise(resolve => setTimeout(resolve, 1000));
                
                ocrResult = await this.clients.azure.getTextOperationResult(operationId);
                
                if (ocrResult.status === 'Succeeded') {
                    break;
                } else if (ocrResult.status === 'Failed') {
                    throw new Error('Azure OCR operation failed');
                }
                
                attempts++;
            }
            
            if (ocrResult.status !== 'Succeeded') {
                throw new Error('Azure OCR operation timed out');
            }
            
            const lines = ocrResult.recognitionResult.lines;
            const allText = lines.map(line => line.text).join('\n');
            
            const words = [];
            const processedLines = [];
            
            lines.forEach(line => {
                const lineWords = line.words.map(word => ({
                    text: word.text,
                    confidence: word.confidence * 100,
                    bbox: this.convertAzureBbox(word.boundingBox)
                }));
                
                words.push(...lineWords);
                processedLines.push({
                    text: line.text,
                    confidence: line.words.reduce((sum, w) => sum + w.confidence, 0) / line.words.length * 100,
                    bbox: this.convertAzureBbox(line.boundingBox)
                });
            });
            
            const avgConfidence = words.length > 0 ?
                words.reduce((sum, w) => sum + w.confidence, 0) / words.length : 0;
            
            return {
                text: allText.trim(),
                confidence: avgConfidence,
                words,
                lines: processedLines,
                blocks: [{
                    text: allText.trim(),
                    confidence: avgConfidence,
                    bbox: this.calculateOverallBbox(words)
                }]
            };
        } catch (error) {
            this.logger.error('Azure Vision extraction failed:', error);
            throw error;
        }
    }
    
    async extractWithAWS(buffer) {
        try {
            const params = {
                Document: {
                    Bytes: buffer
                }
            };
            
            const result = await this.clients.aws.detectDocumentText(params).promise();
            
            const blocks = result.Blocks;
            const lines = blocks.filter(block => block.BlockType === 'LINE');
            const words = blocks.filter(block => block.BlockType === 'WORD');
            
            const allText = lines.map(line => line.Text).join('\n');
            
            const processedWords = words.map(word => ({
                text: word.Text,
                confidence: word.Confidence,
                bbox: this.convertAWSBbox(word.Geometry.BoundingBox)
            }));
            
            const processedLines = lines.map(line => ({
                text: line.Text,
                confidence: line.Confidence,
                bbox: this.convertAWSBbox(line.Geometry.BoundingBox)
            }));
            
            const avgConfidence = words.length > 0 ?
                words.reduce((sum, w) => sum + w.Confidence, 0) / words.length : 0;
            
            return {
                text: allText.trim(),
                confidence: avgConfidence,
                words: processedWords,
                lines: processedLines,
                blocks: [{
                    text: allText.trim(),
                    confidence: avgConfidence,
                    bbox: this.calculateOverallBbox(processedWords)
                }]
            };
        } catch (error) {
            this.logger.error('AWS Textract extraction failed:', error);
            throw error;
        }
    }
    
    async preprocessImage(buffer) {
        try {
            const { resize, enhance, denoise, sharpen } = this.config.preprocessing;
            
            let image = sharp(buffer);
            
            // Resize if needed
            if (resize) {
                image = image.resize(resize.width, resize.height, {
                    fit: resize.fit,
                    withoutEnlargement: true
                });
            }
            
            // Enhance contrast and brightness
            if (enhance) {
                image = image.normalize().gamma(1.2);
            }
            
            // Denoise
            if (denoise) {
                image = image.median(3);
            }
            
            // Sharpen
            if (sharpen) {
                image = image.sharpen();
            }
            
            // Convert to grayscale for better OCR
            image = image.grayscale();
            
            return await image.png().toBuffer();
        } catch (error) {
            this.logger.warn('Image preprocessing failed, using original:', error);
            return buffer;
        }
    }
    
    async downloadImage(url) {
        try {
            const response = await fetch(url);
            if (!response.ok) {
                throw new Error(`Failed to download image: ${response.statusText}`);
            }
            
            const arrayBuffer = await response.arrayBuffer();
            return Buffer.from(arrayBuffer);
        } catch (error) {
            this.logger.error('Image download failed:', error);
            throw error;
        }
    }
    
    validateExtractionRequest(options) {
        const { imageBuffer, imagePath, imageUrl, provider } = options;
        
        if (!imageBuffer && !imagePath && !imageUrl) {
            throw new Error('Either imageBuffer, imagePath, or imageUrl must be provided');
        }
        
        if (!this.clients[provider]) {
            throw new Error(`OCR provider '${provider}' is not available`);
        }
    }
    
    convertGoogleBbox(boundingPoly) {
        const vertices = boundingPoly.vertices;
        return {
            x0: Math.min(...vertices.map(v => v.x || 0)),
            y0: Math.min(...vertices.map(v => v.y || 0)),
            x1: Math.max(...vertices.map(v => v.x || 0)),
            y1: Math.max(...vertices.map(v => v.y || 0))
        };
    }
    
    convertAzureBbox(boundingBox) {
        return {
            x0: boundingBox[0],
            y0: boundingBox[1],
            x1: boundingBox[2],
            y1: boundingBox[3]
        };
    }
    
    convertAWSBbox(boundingBox) {
        return {
            x0: boundingBox.Left,
            y0: boundingBox.Top,
            x1: boundingBox.Left + boundingBox.Width,
            y1: boundingBox.Top + boundingBox.Height
        };
    }
    
    groupWordsIntoLines(words) {
        // Simple line grouping based on y-coordinate
        const lines = [];
        const sortedWords = words.sort((a, b) => a.bbox.y0 - b.bbox.y0);
        
        let currentLine = [];
        let currentY = -1;
        const lineThreshold = 10; // pixels
        
        for (const word of sortedWords) {
            if (currentY === -1 || Math.abs(word.bbox.y0 - currentY) <= lineThreshold) {
                currentLine.push(word);
                currentY = word.bbox.y0;
            } else {
                if (currentLine.length > 0) {
                    lines.push({
                        text: currentLine.map(w => w.text).join(' '),
                        confidence: currentLine.reduce((sum, w) => sum + w.confidence, 0) / currentLine.length,
                        bbox: this.calculateOverallBbox(currentLine)
                    });
                }
                currentLine = [word];
                currentY = word.bbox.y0;
            }
        }
        
        if (currentLine.length > 0) {
            lines.push({
                text: currentLine.map(w => w.text).join(' '),
                confidence: currentLine.reduce((sum, w) => sum + w.confidence, 0) / currentLine.length,
                bbox: this.calculateOverallBbox(currentLine)
            });
        }
        
        return lines;
    }
    
    calculateOverallBbox(items) {
        if (items.length === 0) {
            return { x0: 0, y0: 0, x1: 0, y1: 0 };
        }
        
        return {
            x0: Math.min(...items.map(item => item.bbox.x0)),
            y0: Math.min(...items.map(item => item.bbox.y0)),
            x1: Math.max(...items.map(item => item.bbox.x1)),
            y1: Math.max(...items.map(item => item.bbox.y1))
        };
    }
    
    generateCacheKey(buffer, provider, language) {
        const hash = crypto.createHash('sha256');
        hash.update(buffer);
        hash.update(provider);
        hash.update(language);
        return hash.digest('hex');
    }
    
    async getFromCache(key) {
        if (!this.redis) return null;
        
        try {
            const cached = await this.redis.get(`ocr:cache:${key}`);
            return cached ? JSON.parse(cached) : null;
        } catch (error) {
            this.logger.warn('Cache get error:', error);
            return null;
        }
    }
    
    async saveToCache(key, data, ttl) {
        if (!this.redis) return;
        
        try {
            await this.redis.setex(`ocr:cache:${key}`, ttl, JSON.stringify(data));
        } catch (error) {
            this.logger.warn('Cache save error:', error);
        }
    }
    
    async getMetrics() {
        return {
            ...this.metrics,
            providers: Object.keys(this.clients),
            averageProcessingTime: this.metrics.requests > 0 ?
                this.metrics.totalProcessingTime / this.metrics.requests : 0,
            successRate: this.metrics.requests > 0 ?
                (this.metrics.successful / this.metrics.requests) * 100 : 0,
            cacheHitRate: this.metrics.requests > 0 ?
                (this.metrics.cacheHits / this.metrics.requests) * 100 : 0,
            uptime: process.uptime(),
            timestamp: new Date().toISOString()
        };
    }
    
    async getProviderStatus() {
        const status = {};
        
        for (const provider of Object.keys(this.clients)) {
            try {
                await this.testProvider(provider);
                status[provider] = { healthy: true, lastCheck: new Date().toISOString() };
            } catch (error) {
                status[provider] = {
                    healthy: false,
                    error: error.message,
                    lastCheck: new Date().toISOString()
                };
            }
        }
        
        return status;
    }
    
    async testProvider(provider) {
        // Create a simple test image (1x1 white pixel)
        const testBuffer = await sharp({
            create: {
                width: 100,
                height: 50,
                channels: 3,
                background: { r: 255, g: 255, b: 255 }
            }
        })
        .png()
        .toBuffer();
        
        // Add some text to the test image
        const testImageWithText = await sharp(testBuffer)
            .composite([{
                input: Buffer.from('<svg><text x="10" y="30" font-size="20" fill="black">TEST</text></svg>'),
                top: 0,
                left: 0
            }])
            .png()
            .toBuffer();
        
        switch (provider) {
            case 'tesseract':
                await this.extractWithTesseract(testImageWithText, 'eng');
                break;
            case 'google':
                await this.extractWithGoogle(testImageWithText);
                break;
            case 'azure':
                await this.extractWithAzure(testImageWithText);
                break;
            case 'aws':
                await this.extractWithAWS(testImageWithText);
                break;
            default:
                throw new Error(`Unknown provider: ${provider}`);
        }
    }
    
    isHealthy() {
        return this.isInitialized && Object.keys(this.clients).length > 0;
    }
    
    async close() {
        this.logger.info('Closing OCR Service...');
        
        // Cleanup Tesseract workers if needed
        if (this.clients.tesseract) {
            // Tesseract.js workers are automatically cleaned up
        }
        
        this.clients = {};
        this.isInitialized = false;
        
        this.logger.info('OCR Service closed');
    }
}

module.exports = OCRService;
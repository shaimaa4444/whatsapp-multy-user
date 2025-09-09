/**
 * AI Services Main Entry Point
 * Handles LLM, RAG, OCR, and other AI processing services
 */

require('dotenv').config();
const express = require('express');
const cors = require('cors');
const helmet = require('helmet');
const compression = require('compression');
const morgan = require('morgan');
const rateLimit = require('express-rate-limit');
const winston = require('winston');
const Redis = require('redis');
const { createProxyMiddleware } = require('http-proxy-middleware');

// Import services
const LLMService = require('./llm/LLMService');
const RAGService = require('./rag/RAGService');
const OCRService = require('./ocr/OCRService');
const VectorDBService = require('./vector-db/VectorDBService');
const ProcessorService = require('./processors/ProcessorService');
const AnalyticsService = require('./services/AnalyticsService');

// Import routes
const llmRoutes = require('./routes/llm');
const ragRoutes = require('./routes/rag');
const ocrRoutes = require('./routes/ocr');
const vectorRoutes = require('./routes/vector');
const processorRoutes = require('./routes/processors');
const analyticsRoutes = require('./routes/analytics');
const healthRoutes = require('./routes/health');

// Import middleware
const authMiddleware = require('./middleware/auth');
const validationMiddleware = require('./middleware/validation');
const errorHandler = require('./middleware/errorHandler');
const securityMiddleware = require('./middleware/security');

// Import config
const config = require('./config/config');

class AIServicesApp {
    constructor() {
        this.app = express();
        this.server = null;
        this.redis = null;
        this.services = {};
        
        this.setupLogger();
        this.setupRedis();
        this.setupMiddleware();
        this.setupServices();
        this.setupRoutes();
        this.setupErrorHandling();
    }
    
    setupLogger() {
        this.logger = winston.createLogger({
            level: config.logging.level,
            format: winston.format.combine(
                winston.format.timestamp(),
                winston.format.errors({ stack: true }),
                winston.format.json()
            ),
            defaultMeta: { service: 'ai-services' },
            transports: [
                new winston.transports.File({ 
                    filename: 'logs/error.log', 
                    level: 'error' 
                }),
                new winston.transports.File({ 
                    filename: 'logs/combined.log' 
                }),
                new winston.transports.Console({
                    format: winston.format.combine(
                        winston.format.colorize(),
                        winston.format.simple()
                    )
                })
            ]
        });
        
        // Handle uncaught exceptions
        process.on('uncaughtException', (error) => {
            this.logger.error('Uncaught Exception:', error);
            process.exit(1);
        });
        
        process.on('unhandledRejection', (reason, promise) => {
            this.logger.error('Unhandled Rejection at:', promise, 'reason:', reason);
            process.exit(1);
        });
    }
    
    async setupRedis() {
        try {
            this.redis = Redis.createClient({
                host: config.redis.host,
                port: config.redis.port,
                password: config.redis.password,
                db: config.redis.db
            });
            
            this.redis.on('error', (err) => {
                this.logger.error('Redis Client Error:', err);
            });
            
            this.redis.on('connect', () => {
                this.logger.info('Connected to Redis');
            });
            
            await this.redis.connect();
        } catch (error) {
            this.logger.error('Failed to connect to Redis:', error);
            // Continue without Redis if not critical
        }
    }
    
    setupMiddleware() {
        // Security middleware
        this.app.use(helmet({
            contentSecurityPolicy: {
                directives: {
                    defaultSrc: ["'self'"],
                    styleSrc: ["'self'", "'unsafe-inline'"],
                    scriptSrc: ["'self'"],
                    imgSrc: ["'self'", "data:", "https:"],
                },
            },
        }));
        
        // CORS
        this.app.use(cors({
            origin: config.cors.origins,
            credentials: true,
            methods: ['GET', 'POST', 'PUT', 'DELETE', 'OPTIONS'],
            allowedHeaders: ['Content-Type', 'Authorization', 'X-API-Key']
        }));
        
        // Compression
        this.app.use(compression());
        
        // Request logging
        this.app.use(morgan('combined', {
            stream: {
                write: (message) => this.logger.info(message.trim())
            }
        }));
        
        // Body parsing
        this.app.use(express.json({ limit: config.upload.maxFileSize }));
        this.app.use(express.urlencoded({ extended: true, limit: config.upload.maxFileSize }));
        
        // Rate limiting
        const limiter = rateLimit({
            windowMs: config.rateLimit.windowMs,
            max: config.rateLimit.max,
            message: {
                error: 'Too many requests from this IP, please try again later.',
                retryAfter: Math.ceil(config.rateLimit.windowMs / 1000)
            },
            standardHeaders: true,
            legacyHeaders: false,
        });
        this.app.use('/api/', limiter);
        
        // Security middleware
        this.app.use(securityMiddleware);
        
        // Request ID
        this.app.use((req, res, next) => {
            req.id = require('uuid').v4();
            res.setHeader('X-Request-ID', req.id);
            next();
        });
        
        // Request timing
        this.app.use((req, res, next) => {
            req.startTime = Date.now();
            next();
        });
    }
    
    async setupServices() {
        try {
            this.logger.info('Initializing AI services...');
            
            // Initialize Vector Database Service
            this.services.vectorDB = new VectorDBService({
                provider: config.vectorDB.provider,
                config: config.vectorDB,
                redis: this.redis,
                logger: this.logger
            });
            await this.services.vectorDB.initialize();
            
            // Initialize LLM Service
            this.services.llm = new LLMService({
                providers: config.llm.providers,
                defaultProvider: config.llm.defaultProvider,
                redis: this.redis,
                logger: this.logger
            });
            await this.services.llm.initialize();
            
            // Initialize RAG Service
            this.services.rag = new RAGService({
                vectorDB: this.services.vectorDB,
                llm: this.services.llm,
                config: config.rag,
                redis: this.redis,
                logger: this.logger
            });
            await this.services.rag.initialize();
            
            // Initialize OCR Service
            this.services.ocr = new OCRService({
                providers: config.ocr.providers,
                defaultProvider: config.ocr.defaultProvider,
                redis: this.redis,
                logger: this.logger
            });
            await this.services.ocr.initialize();
            
            // Initialize Processor Service
            this.services.processor = new ProcessorService({
                services: this.services,
                config: config.processors,
                redis: this.redis,
                logger: this.logger
            });
            await this.services.processor.initialize();
            
            // Initialize Analytics Service
            this.services.analytics = new AnalyticsService({
                config: config.analytics,
                redis: this.redis,
                logger: this.logger
            });
            await this.services.analytics.initialize();
            
            this.logger.info('All AI services initialized successfully');
            
        } catch (error) {
            this.logger.error('Failed to initialize AI services:', error);
            throw error;
        }
    }
    
    setupRoutes() {
        // Health check
        this.app.get('/health', (req, res) => {
            res.json({
                status: 'healthy',
                timestamp: new Date().toISOString(),
                uptime: process.uptime(),
                memory: process.memoryUsage(),
                services: {
                    llm: this.services.llm?.isHealthy() || false,
                    rag: this.services.rag?.isHealthy() || false,
                    ocr: this.services.ocr?.isHealthy() || false,
                    vectorDB: this.services.vectorDB?.isHealthy() || false,
                    processor: this.services.processor?.isHealthy() || false,
                    analytics: this.services.analytics?.isHealthy() || false
                }
            });
        });
        
        // API routes
        this.app.use('/api/health', healthRoutes);
        this.app.use('/api/llm', authMiddleware, llmRoutes(this.services.llm));
        this.app.use('/api/rag', authMiddleware, ragRoutes(this.services.rag));
        this.app.use('/api/ocr', authMiddleware, ocrRoutes(this.services.ocr));
        this.app.use('/api/vector', authMiddleware, vectorRoutes(this.services.vectorDB));
        this.app.use('/api/process', authMiddleware, processorRoutes(this.services.processor));
        this.app.use('/api/analytics', authMiddleware, analyticsRoutes(this.services.analytics));
        
        // API documentation
        this.app.get('/api', (req, res) => {
            res.json({
                name: 'AI Services API',
                version: '1.0.0',
                description: 'AI Services for SaaS WhatsApp Platform',
                endpoints: {
                    health: '/health',
                    llm: '/api/llm',
                    rag: '/api/rag',
                    ocr: '/api/ocr',
                    vector: '/api/vector',
                    process: '/api/process',
                    analytics: '/api/analytics'
                },
                documentation: '/api/docs'
            });
        });
        
        // 404 handler
        this.app.use('*', (req, res) => {
            res.status(404).json({
                error: 'Endpoint not found',
                path: req.originalUrl,
                method: req.method,
                timestamp: new Date().toISOString()
            });
        });
    }
    
    setupErrorHandling() {
        // Global error handler
        this.app.use(errorHandler(this.logger));
        
        // Graceful shutdown
        const gracefulShutdown = async (signal) => {
            this.logger.info(`Received ${signal}. Starting graceful shutdown...`);
            
            if (this.server) {
                this.server.close(async () => {
                    this.logger.info('HTTP server closed');
                    
                    // Close services
                    try {
                        if (this.services.vectorDB) {
                            await this.services.vectorDB.close();
                        }
                        if (this.services.llm) {
                            await this.services.llm.close();
                        }
                        if (this.services.rag) {
                            await this.services.rag.close();
                        }
                        if (this.services.ocr) {
                            await this.services.ocr.close();
                        }
                        if (this.services.processor) {
                            await this.services.processor.close();
                        }
                        if (this.services.analytics) {
                            await this.services.analytics.close();
                        }
                        if (this.redis) {
                            await this.redis.quit();
                        }
                        
                        this.logger.info('All services closed successfully');
                        process.exit(0);
                    } catch (error) {
                        this.logger.error('Error during shutdown:', error);
                        process.exit(1);
                    }
                });
            } else {
                process.exit(0);
            }
        };
        
        process.on('SIGTERM', () => gracefulShutdown('SIGTERM'));
        process.on('SIGINT', () => gracefulShutdown('SIGINT'));
    }
    
    async start() {
        try {
            const port = config.server.port || 3002;
            const host = config.server.host || '0.0.0.0';
            
            this.server = this.app.listen(port, host, () => {
                this.logger.info(`AI Services server running on ${host}:${port}`);
                this.logger.info(`Environment: ${process.env.NODE_ENV || 'development'}`);
                this.logger.info(`Process ID: ${process.pid}`);
            });
            
            // Handle server errors
            this.server.on('error', (error) => {
                if (error.code === 'EADDRINUSE') {
                    this.logger.error(`Port ${port} is already in use`);
                } else {
                    this.logger.error('Server error:', error);
                }
                process.exit(1);
            });
            
        } catch (error) {
            this.logger.error('Failed to start server:', error);
            process.exit(1);
        }
    }
}

// Start the application
if (require.main === module) {
    const app = new AIServicesApp();
    app.start().catch((error) => {
        console.error('Failed to start AI Services:', error);
        process.exit(1);
    });
}

module.exports = AIServicesApp;
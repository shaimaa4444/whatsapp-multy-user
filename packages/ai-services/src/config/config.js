/**
 * AI Services Configuration
 * Central configuration for all AI services
 */

require('dotenv').config();

const config = {
    // Server Configuration
    server: {
        port: parseInt(process.env.AI_SERVICES_PORT) || 3002,
        host: process.env.AI_SERVICES_HOST || '0.0.0.0',
        env: process.env.NODE_ENV || 'development'
    },
    
    // CORS Configuration
    cors: {
        origins: process.env.CORS_ORIGINS ? 
            process.env.CORS_ORIGINS.split(',') : 
            ['http://localhost:3000', 'http://localhost:3001', 'http://localhost:8000']
    },
    
    // Redis Configuration
    redis: {
        host: process.env.REDIS_HOST || 'localhost',
        port: parseInt(process.env.REDIS_PORT) || 6379,
        password: process.env.REDIS_PASSWORD || '',
        db: parseInt(process.env.REDIS_AI_DB) || 2,
        keyPrefix: 'ai:',
        retryDelayOnFailover: 100,
        maxRetriesPerRequest: 3
    },
    
    // Logging Configuration
    logging: {
        level: process.env.LOG_LEVEL || 'info',
        format: process.env.LOG_FORMAT || 'json',
        maxFiles: parseInt(process.env.LOG_MAX_FILES) || 5,
        maxSize: process.env.LOG_MAX_SIZE || '20m'
    },
    
    // Rate Limiting
    rateLimit: {
        windowMs: parseInt(process.env.RATE_LIMIT_WINDOW_MS) || 15 * 60 * 1000, // 15 minutes
        max: parseInt(process.env.RATE_LIMIT_MAX) || 100, // requests per window
        skipSuccessfulRequests: false,
        skipFailedRequests: false
    },
    
    // File Upload Configuration
    upload: {
        maxFileSize: process.env.MAX_FILE_SIZE || '50mb',
        allowedTypes: {
            images: ['image/jpeg', 'image/png', 'image/gif', 'image/webp', 'image/bmp'],
            documents: ['application/pdf', 'application/msword', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'],
            spreadsheets: ['application/vnd.ms-excel', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'],
            text: ['text/plain', 'text/csv', 'text/html', 'text/markdown'],
            audio: ['audio/mpeg', 'audio/wav', 'audio/ogg', 'audio/m4a'],
            video: ['video/mp4', 'video/avi', 'video/mov', 'video/wmv']
        },
        tempDir: process.env.TEMP_DIR || './temp',
        cleanupInterval: parseInt(process.env.CLEANUP_INTERVAL) || 3600000 // 1 hour
    },
    
    // LLM Configuration
    llm: {
        defaultProvider: process.env.DEFAULT_LLM_PROVIDER || 'openai',
        providers: {
            openai: {
                apiKey: process.env.OPENAI_API_KEY,
                organization: process.env.OPENAI_ORGANIZATION,
                baseURL: process.env.OPENAI_BASE_URL,
                models: {
                    'gpt-4': {
                        maxTokens: 8192,
                        temperature: 0.7,
                        topP: 1,
                        frequencyPenalty: 0,
                        presencePenalty: 0,
                        costPer1kTokens: { input: 0.03, output: 0.06 }
                    },
                    'gpt-4-turbo': {
                        maxTokens: 4096,
                        temperature: 0.7,
                        topP: 1,
                        frequencyPenalty: 0,
                        presencePenalty: 0,
                        costPer1kTokens: { input: 0.01, output: 0.03 }
                    },
                    'gpt-3.5-turbo': {
                        maxTokens: 4096,
                        temperature: 0.7,
                        topP: 1,
                        frequencyPenalty: 0,
                        presencePenalty: 0,
                        costPer1kTokens: { input: 0.0015, output: 0.002 }
                    }
                },
                defaultModel: process.env.OPENAI_DEFAULT_MODEL || 'gpt-3.5-turbo',
                timeout: parseInt(process.env.OPENAI_TIMEOUT) || 60000,
                retries: parseInt(process.env.OPENAI_RETRIES) || 3
            },
            anthropic: {
                apiKey: process.env.ANTHROPIC_API_KEY,
                baseURL: process.env.ANTHROPIC_BASE_URL,
                models: {
                    'claude-3-opus': {
                        maxTokens: 4096,
                        temperature: 0.7,
                        topP: 1,
                        costPer1kTokens: { input: 0.015, output: 0.075 }
                    },
                    'claude-3-sonnet': {
                        maxTokens: 4096,
                        temperature: 0.7,
                        topP: 1,
                        costPer1kTokens: { input: 0.003, output: 0.015 }
                    },
                    'claude-3-haiku': {
                        maxTokens: 4096,
                        temperature: 0.7,
                        topP: 1,
                        costPer1kTokens: { input: 0.00025, output: 0.00125 }
                    }
                },
                defaultModel: process.env.ANTHROPIC_DEFAULT_MODEL || 'claude-3-sonnet',
                timeout: parseInt(process.env.ANTHROPIC_TIMEOUT) || 60000,
                retries: parseInt(process.env.ANTHROPIC_RETRIES) || 3
            },
            google: {
                apiKey: process.env.GOOGLE_AI_API_KEY,
                models: {
                    'gemini-pro': {
                        maxTokens: 2048,
                        temperature: 0.7,
                        topP: 1,
                        topK: 40,
                        costPer1kTokens: { input: 0.0005, output: 0.0015 }
                    },
                    'gemini-pro-vision': {
                        maxTokens: 2048,
                        temperature: 0.7,
                        topP: 1,
                        topK: 40,
                        costPer1kTokens: { input: 0.0005, output: 0.0015 }
                    }
                },
                defaultModel: process.env.GOOGLE_DEFAULT_MODEL || 'gemini-pro',
                timeout: parseInt(process.env.GOOGLE_TIMEOUT) || 60000,
                retries: parseInt(process.env.GOOGLE_RETRIES) || 3
            }
        },
        caching: {
            enabled: process.env.LLM_CACHE_ENABLED === 'true',
            ttl: parseInt(process.env.LLM_CACHE_TTL) || 3600, // 1 hour
            maxSize: parseInt(process.env.LLM_CACHE_MAX_SIZE) || 1000
        },
        rateLimiting: {
            requestsPerMinute: parseInt(process.env.LLM_REQUESTS_PER_MINUTE) || 60,
            tokensPerMinute: parseInt(process.env.LLM_TOKENS_PER_MINUTE) || 100000
        }
    },
    
    // Vector Database Configuration
    vectorDB: {
        provider: process.env.VECTOR_DB_PROVIDER || 'chroma',
        providers: {
            chroma: {
                host: process.env.CHROMA_HOST || 'localhost',
                port: parseInt(process.env.CHROMA_PORT) || 8000,
                ssl: process.env.CHROMA_SSL === 'true',
                auth: {
                    provider: process.env.CHROMA_AUTH_PROVIDER,
                    credentials: process.env.CHROMA_AUTH_CREDENTIALS
                },
                collection: process.env.CHROMA_COLLECTION || 'whatsapp_knowledge',
                timeout: parseInt(process.env.CHROMA_TIMEOUT) || 30000
            },
            pinecone: {
                apiKey: process.env.PINECONE_API_KEY,
                environment: process.env.PINECONE_ENVIRONMENT,
                indexName: process.env.PINECONE_INDEX || 'whatsapp-knowledge',
                namespace: process.env.PINECONE_NAMESPACE || 'default',
                timeout: parseInt(process.env.PINECONE_TIMEOUT) || 30000
            },
            weaviate: {
                host: process.env.WEAVIATE_HOST || 'localhost',
                port: parseInt(process.env.WEAVIATE_PORT) || 8080,
                scheme: process.env.WEAVIATE_SCHEME || 'http',
                apiKey: process.env.WEAVIATE_API_KEY,
                className: process.env.WEAVIATE_CLASS || 'WhatsAppKnowledge',
                timeout: parseInt(process.env.WEAVIATE_TIMEOUT) || 30000
            },
            faiss: {
                indexPath: process.env.FAISS_INDEX_PATH || './data/faiss_index',
                dimension: parseInt(process.env.FAISS_DIMENSION) || 1536,
                indexType: process.env.FAISS_INDEX_TYPE || 'IndexFlatIP'
            }
        },
        embeddings: {
            provider: process.env.EMBEDDINGS_PROVIDER || 'openai',
            model: process.env.EMBEDDINGS_MODEL || 'text-embedding-ada-002',
            dimension: parseInt(process.env.EMBEDDINGS_DIMENSION) || 1536,
            batchSize: parseInt(process.env.EMBEDDINGS_BATCH_SIZE) || 100,
            caching: {
                enabled: process.env.EMBEDDINGS_CACHE_ENABLED === 'true',
                ttl: parseInt(process.env.EMBEDDINGS_CACHE_TTL) || 86400 // 24 hours
            }
        },
        search: {
            defaultTopK: parseInt(process.env.VECTOR_SEARCH_TOP_K) || 5,
            maxTopK: parseInt(process.env.VECTOR_SEARCH_MAX_TOP_K) || 50,
            similarityThreshold: parseFloat(process.env.VECTOR_SIMILARITY_THRESHOLD) || 0.7,
            rerankingEnabled: process.env.VECTOR_RERANKING_ENABLED === 'true'
        }
    },
    
    // RAG Configuration
    rag: {
        chunkSize: parseInt(process.env.RAG_CHUNK_SIZE) || 1000,
        chunkOverlap: parseInt(process.env.RAG_CHUNK_OVERLAP) || 200,
        maxChunks: parseInt(process.env.RAG_MAX_CHUNKS) || 10,
        contextWindow: parseInt(process.env.RAG_CONTEXT_WINDOW) || 4000,
        retrievalStrategy: process.env.RAG_RETRIEVAL_STRATEGY || 'similarity',
        reranking: {
            enabled: process.env.RAG_RERANKING_ENABLED === 'true',
            model: process.env.RAG_RERANKING_MODEL || 'cross-encoder',
            topK: parseInt(process.env.RAG_RERANKING_TOP_K) || 3
        },
        generation: {
            temperature: parseFloat(process.env.RAG_TEMPERATURE) || 0.7,
            maxTokens: parseInt(process.env.RAG_MAX_TOKENS) || 1000,
            systemPrompt: process.env.RAG_SYSTEM_PROMPT || 'You are a helpful AI assistant. Use the provided context to answer questions accurately and concisely.'
        },
        caching: {
            enabled: process.env.RAG_CACHE_ENABLED === 'true',
            ttl: parseInt(process.env.RAG_CACHE_TTL) || 1800 // 30 minutes
        }
    },
    
    // OCR Configuration
    ocr: {
        defaultProvider: process.env.OCR_DEFAULT_PROVIDER || 'tesseract',
        providers: {
            tesseract: {
                language: process.env.TESSERACT_LANGUAGE || 'eng+ara',
                oem: parseInt(process.env.TESSERACT_OEM) || 1,
                psm: parseInt(process.env.TESSERACT_PSM) || 3,
                timeout: parseInt(process.env.TESSERACT_TIMEOUT) || 60000
            },
            googleVision: {
                apiKey: process.env.GOOGLE_VISION_API_KEY,
                projectId: process.env.GOOGLE_CLOUD_PROJECT_ID,
                keyFilename: process.env.GOOGLE_APPLICATION_CREDENTIALS,
                timeout: parseInt(process.env.GOOGLE_VISION_TIMEOUT) || 30000
            },
            azureVision: {
                apiKey: process.env.AZURE_VISION_API_KEY,
                endpoint: process.env.AZURE_VISION_ENDPOINT,
                timeout: parseInt(process.env.AZURE_VISION_TIMEOUT) || 30000
            },
            awsTextract: {
                accessKeyId: process.env.AWS_ACCESS_KEY_ID,
                secretAccessKey: process.env.AWS_SECRET_ACCESS_KEY,
                region: process.env.AWS_REGION || 'us-east-1',
                timeout: parseInt(process.env.AWS_TEXTRACT_TIMEOUT) || 30000
            }
        },
        preprocessing: {
            enabled: process.env.OCR_PREPROCESSING_ENABLED === 'true',
            operations: {
                resize: process.env.OCR_RESIZE === 'true',
                denoise: process.env.OCR_DENOISE === 'true',
                sharpen: process.env.OCR_SHARPEN === 'true',
                contrast: process.env.OCR_CONTRAST === 'true'
            }
        },
        postprocessing: {
            enabled: process.env.OCR_POSTPROCESSING_ENABLED === 'true',
            spellCheck: process.env.OCR_SPELL_CHECK === 'true',
            languageDetection: process.env.OCR_LANGUAGE_DETECTION === 'true'
        }
    },
    
    // Audio Processing Configuration
    audio: {
        speechToText: {
            provider: process.env.STT_PROVIDER || 'openai',
            providers: {
                openai: {
                    model: process.env.OPENAI_STT_MODEL || 'whisper-1',
                    language: process.env.STT_LANGUAGE || 'auto',
                    temperature: parseFloat(process.env.STT_TEMPERATURE) || 0
                },
                google: {
                    languageCode: process.env.GOOGLE_STT_LANGUAGE || 'en-US',
                    alternativeLanguageCodes: process.env.GOOGLE_STT_ALT_LANGUAGES ? 
                        process.env.GOOGLE_STT_ALT_LANGUAGES.split(',') : ['ar-SA'],
                    enableAutomaticPunctuation: true,
                    enableWordTimeOffsets: true
                },
                azure: {
                    subscriptionKey: process.env.AZURE_SPEECH_KEY,
                    serviceRegion: process.env.AZURE_SPEECH_REGION,
                    language: process.env.AZURE_STT_LANGUAGE || 'en-US'
                }
            }
        },
        textToSpeech: {
            provider: process.env.TTS_PROVIDER || 'openai',
            providers: {
                openai: {
                    model: process.env.OPENAI_TTS_MODEL || 'tts-1',
                    voice: process.env.OPENAI_TTS_VOICE || 'alloy',
                    speed: parseFloat(process.env.OPENAI_TTS_SPEED) || 1.0
                },
                google: {
                    languageCode: process.env.GOOGLE_TTS_LANGUAGE || 'en-US',
                    voiceName: process.env.GOOGLE_TTS_VOICE,
                    audioEncoding: process.env.GOOGLE_TTS_ENCODING || 'MP3'
                },
                azure: {
                    subscriptionKey: process.env.AZURE_SPEECH_KEY,
                    serviceRegion: process.env.AZURE_SPEECH_REGION,
                    voiceName: process.env.AZURE_TTS_VOICE || 'en-US-AriaNeural'
                }
            }
        },
        processing: {
            maxDuration: parseInt(process.env.AUDIO_MAX_DURATION) || 300, // 5 minutes
            supportedFormats: ['mp3', 'wav', 'ogg', 'm4a', 'flac'],
            outputFormat: process.env.AUDIO_OUTPUT_FORMAT || 'mp3',
            bitrate: process.env.AUDIO_BITRATE || '128k'
        }
    },
    
    // Processing Configuration
    processors: {
        maxConcurrentJobs: parseInt(process.env.MAX_CONCURRENT_JOBS) || 10,
        jobTimeout: parseInt(process.env.JOB_TIMEOUT) || 300000, // 5 minutes
        retryAttempts: parseInt(process.env.RETRY_ATTEMPTS) || 3,
        retryDelay: parseInt(process.env.RETRY_DELAY) || 5000,
        queueConfig: {
            redis: {
                host: process.env.REDIS_HOST || 'localhost',
                port: parseInt(process.env.REDIS_PORT) || 6379,
                password: process.env.REDIS_PASSWORD || '',
                db: parseInt(process.env.REDIS_QUEUE_DB) || 3
            },
            defaultJobOptions: {
                removeOnComplete: parseInt(process.env.REMOVE_ON_COMPLETE) || 100,
                removeOnFail: parseInt(process.env.REMOVE_ON_FAIL) || 50,
                attempts: parseInt(process.env.JOB_ATTEMPTS) || 3,
                backoff: {
                    type: 'exponential',
                    delay: parseInt(process.env.JOB_BACKOFF_DELAY) || 2000
                }
            }
        }
    },
    
    // Security Configuration
    security: {
        apiKeys: {
            required: process.env.API_KEYS_REQUIRED === 'true',
            headerName: process.env.API_KEY_HEADER || 'X-API-Key'
        },
        jwt: {
            secret: process.env.JWT_SECRET || 'your-super-secret-jwt-key',
            expiresIn: process.env.JWT_EXPIRES_IN || '24h',
            algorithm: process.env.JWT_ALGORITHM || 'HS256'
        },
        encryption: {
            algorithm: process.env.ENCRYPTION_ALGORITHM || 'aes-256-gcm',
            key: process.env.ENCRYPTION_KEY || 'your-32-character-encryption-key'
        },
        rateLimiting: {
            enabled: process.env.RATE_LIMITING_ENABLED === 'true',
            windowMs: parseInt(process.env.RATE_LIMIT_WINDOW) || 900000, // 15 minutes
            max: parseInt(process.env.RATE_LIMIT_MAX) || 100
        }
    },
    
    // Monitoring Configuration
    monitoring: {
        metrics: {
            enabled: process.env.METRICS_ENABLED === 'true',
            port: parseInt(process.env.METRICS_PORT) || 9090,
            path: process.env.METRICS_PATH || '/metrics'
        },
        healthCheck: {
            enabled: process.env.HEALTH_CHECK_ENABLED === 'true',
            interval: parseInt(process.env.HEALTH_CHECK_INTERVAL) || 30000,
            timeout: parseInt(process.env.HEALTH_CHECK_TIMEOUT) || 5000
        },
        tracing: {
            enabled: process.env.TRACING_ENABLED === 'true',
            serviceName: process.env.TRACING_SERVICE_NAME || 'ai-services',
            endpoint: process.env.TRACING_ENDPOINT
        }
    },
    
    // External Services
    external: {
        backend: {
            url: process.env.BACKEND_URL || 'http://localhost:8000',
            apiKey: process.env.BACKEND_API_KEY,
            timeout: parseInt(process.env.BACKEND_TIMEOUT) || 30000
        },
        gateway: {
            url: process.env.GATEWAY_URL || 'http://localhost:3001',
            apiKey: process.env.GATEWAY_API_KEY,
            timeout: parseInt(process.env.GATEWAY_TIMEOUT) || 30000
        },
        webhook: {
            url: process.env.WEBHOOK_URL,
            secret: process.env.WEBHOOK_SECRET,
            timeout: parseInt(process.env.WEBHOOK_TIMEOUT) || 10000
        }
    }
};

// Validation
function validateConfig() {
    const required = [
        'OPENAI_API_KEY'
    ];
    
    const missing = required.filter(key => !process.env[key]);
    
    if (missing.length > 0) {
        console.warn(`Warning: Missing environment variables: ${missing.join(', ')}`);
        console.warn('Some features may not work properly.');
    }
    
    // Validate numeric values
    if (config.server.port < 1 || config.server.port > 65535) {
        throw new Error('Invalid server port');
    }
    
    if (config.vectorDB.embeddings.dimension < 1) {
        throw new Error('Invalid embeddings dimension');
    }
    
    return true;
}

// Initialize validation
validateConfig();

module.exports = config;
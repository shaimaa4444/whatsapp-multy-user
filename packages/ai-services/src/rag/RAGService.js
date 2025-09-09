/**
 * RAG (Retrieval-Augmented Generation) Service
 * Handles document retrieval and augmented generation
 */

const EventEmitter = require('events');
const crypto = require('crypto');
const path = require('path');
const fs = require('fs').promises;

class RAGService extends EventEmitter {
    constructor(options = {}) {
        super();
        
        this.vectorDB = options.vectorDB;
        this.llmService = options.llmService;
        this.embeddingService = options.embeddingService;
        this.redis = options.redis;
        this.logger = options.logger || console;
        
        this.config = {
            chunkSize: options.chunkSize || 1000,
            chunkOverlap: options.chunkOverlap || 200,
            maxRetrievalResults: options.maxRetrievalResults || 5,
            similarityThreshold: options.similarityThreshold || 0.7,
            maxContextLength: options.maxContextLength || 4000,
            reranking: options.reranking || false,
            caching: options.caching || { enabled: true, ttl: 3600 }
        };
        
        this.collections = new Map();
        this.metrics = {
            queries: 0,
            retrievals: 0,
            generations: 0,
            cacheHits: 0,
            errors: 0
        };
        
        this.isInitialized = false;
    }
    
    async initialize() {
        try {
            this.logger.info('Initializing RAG Service...');
            
            // Validate dependencies
            if (!this.vectorDB) {
                throw new Error('Vector database is required');
            }
            
            if (!this.llmService) {
                throw new Error('LLM service is required');
            }
            
            if (!this.embeddingService) {
                throw new Error('Embedding service is required');
            }
            
            // Initialize vector database
            await this.vectorDB.initialize();
            
            // Load existing collections
            await this.loadCollections();
            
            this.isInitialized = true;
            this.logger.info('RAG Service initialized successfully');
            
        } catch (error) {
            this.logger.error('Failed to initialize RAG Service:', error);
            throw error;
        }
    }
    
    async createCollection(name, options = {}) {
        try {
            this.logger.info(`Creating collection: ${name}`);
            
            const collection = await this.vectorDB.createCollection(name, {
                dimension: options.dimension || 1536,
                metric: options.metric || 'cosine',
                metadata: {
                    created: new Date().toISOString(),
                    description: options.description || '',
                    ...options.metadata
                }
            });
            
            this.collections.set(name, {
                name,
                collection,
                documents: 0,
                lastUpdated: new Date().toISOString()
            });
            
            this.logger.info(`Collection '${name}' created successfully`);
            return collection;
            
        } catch (error) {
            this.logger.error(`Failed to create collection '${name}':`, error);
            throw error;
        }
    }
    
    async addDocuments(collectionName, documents, options = {}) {
        try {
            this.logger.info(`Adding ${documents.length} documents to collection '${collectionName}'`);
            
            const collection = this.collections.get(collectionName);
            if (!collection) {
                throw new Error(`Collection '${collectionName}' not found`);
            }
            
            const processedDocs = [];
            
            for (const doc of documents) {
                // Chunk document if needed
                const chunks = await this.chunkDocument(doc, options);
                
                for (const chunk of chunks) {
                    // Generate embedding
                    const embedding = await this.embeddingService.generateEmbedding(chunk.content);
                    
                    processedDocs.push({
                        id: chunk.id,
                        content: chunk.content,
                        embedding,
                        metadata: {
                            ...chunk.metadata,
                            documentId: doc.id,
                            chunkIndex: chunk.index,
                            addedAt: new Date().toISOString()
                        }
                    });
                }
            }
            
            // Add to vector database
            await this.vectorDB.addDocuments(collectionName, processedDocs);
            
            // Update collection info
            collection.documents += processedDocs.length;
            collection.lastUpdated = new Date().toISOString();
            
            this.logger.info(`Added ${processedDocs.length} chunks to collection '${collectionName}'`);
            
            this.emit('documents_added', {
                collectionName,
                documentsCount: documents.length,
                chunksCount: processedDocs.length
            });
            
            return processedDocs.length;
            
        } catch (error) {
            this.logger.error(`Failed to add documents to collection '${collectionName}':`, error);
            throw error;
        }
    }
    
    async query(options = {}) {
        const {
            query,
            collectionName,
            maxResults = this.config.maxRetrievalResults,
            threshold = this.config.similarityThreshold,
            generateResponse = true,
            systemPrompt,
            llmOptions = {},
            userId,
            conversationId,
            metadata = {}
        } = options;
        
        try {
            this.metrics.queries++;
            
            this.logger.info('Processing RAG query', {
                query: query.substring(0, 100),
                collectionName,
                userId,
                conversationId
            });
            
            // Check cache
            const cacheKey = this.generateCacheKey(query, collectionName, maxResults, threshold);
            if (this.config.caching.enabled) {
                const cached = await this.getFromCache(cacheKey);
                if (cached) {
                    this.metrics.cacheHits++;
                    this.logger.info('Returning cached RAG response');
                    return cached;
                }
            }
            
            // Retrieve relevant documents
            const retrievalResults = await this.retrieve({
                query,
                collectionName,
                maxResults,
                threshold
            });
            
            this.metrics.retrievals++;
            
            if (!generateResponse) {
                return {
                    query,
                    results: retrievalResults,
                    timestamp: new Date().toISOString()
                };
            }
            
            // Generate augmented response
            const response = await this.generateAugmentedResponse({
                query,
                context: retrievalResults,
                systemPrompt,
                llmOptions,
                userId,
                conversationId
            });
            
            this.metrics.generations++;
            
            const result = {
                query,
                response: response.content,
                context: retrievalResults,
                sources: this.extractSources(retrievalResults),
                llmMetadata: {
                    model: response.model,
                    provider: response.provider,
                    usage: response.usage,
                    cost: response.cost
                },
                timestamp: new Date().toISOString()
            };
            
            // Cache result
            if (this.config.caching.enabled) {
                await this.saveToCache(cacheKey, result, this.config.caching.ttl);
            }
            
            // Log and emit event
            this.logger.info('RAG query completed', {
                userId,
                conversationId,
                retrievedDocs: retrievalResults.length,
                responseLength: response.content.length,
                cost: response.cost
            });
            
            this.emit('query_completed', {
                query,
                collectionName,
                userId,
                conversationId,
                retrievedDocs: retrievalResults.length,
                responseLength: response.content.length,
                cost: response.cost,
                metadata
            });
            
            return result;
            
        } catch (error) {
            this.metrics.errors++;
            this.logger.error('RAG query failed:', {
                error: error.message,
                query: query.substring(0, 100),
                collectionName,
                userId,
                conversationId
            });
            
            this.emit('query_error', {
                error,
                query,
                collectionName,
                userId,
                conversationId,
                metadata
            });
            
            throw error;
        }
    }
    
    async retrieve(options = {}) {
        const {
            query,
            collectionName,
            maxResults = this.config.maxRetrievalResults,
            threshold = this.config.similarityThreshold,
            filter = {}
        } = options;
        
        try {
            // Generate query embedding
            const queryEmbedding = await this.embeddingService.generateEmbedding(query);
            
            // Search vector database
            const searchResults = await this.vectorDB.search(collectionName, {
                vector: queryEmbedding,
                limit: maxResults * 2, // Get more for potential reranking
                threshold,
                filter
            });
            
            // Filter by threshold
            const filteredResults = searchResults.filter(result => result.score >= threshold);
            
            // Rerank if enabled
            let finalResults = filteredResults;
            if (this.config.reranking && filteredResults.length > maxResults) {
                finalResults = await this.rerankResults(query, filteredResults);
            }
            
            // Limit results
            finalResults = finalResults.slice(0, maxResults);
            
            this.logger.info(`Retrieved ${finalResults.length} documents for query`);
            
            return finalResults.map(result => ({
                id: result.id,
                content: result.content,
                score: result.score,
                metadata: result.metadata
            }));
            
        } catch (error) {
            this.logger.error('Document retrieval failed:', error);
            throw error;
        }
    }
    
    async generateAugmentedResponse(options = {}) {
        const {
            query,
            context,
            systemPrompt,
            llmOptions = {},
            userId,
            conversationId
        } = options;
        
        try {
            // Prepare context
            const contextText = this.formatContext(context);
            
            // Prepare messages
            const messages = [];
            
            if (systemPrompt) {
                messages.push({
                    role: 'system',
                    content: systemPrompt
                });
            } else {
                messages.push({
                    role: 'system',
                    content: this.getDefaultSystemPrompt()
                });
            }
            
            messages.push({
                role: 'user',
                content: this.formatQueryWithContext(query, contextText)
            });
            
            // Generate response
            const response = await this.llmService.generateResponse({
                messages,
                userId,
                conversationId,
                ...llmOptions
            });
            
            return response;
            
        } catch (error) {
            this.logger.error('Augmented response generation failed:', error);
            throw error;
        }
    }
    
    async chunkDocument(document, options = {}) {
        const {
            chunkSize = this.config.chunkSize,
            chunkOverlap = this.config.chunkOverlap,
            preserveStructure = true
        } = options;
        
        const chunks = [];
        const content = document.content || document.text || '';
        
        if (content.length <= chunkSize) {
            return [{
                id: `${document.id}_0`,
                content,
                index: 0,
                metadata: {
                    ...document.metadata,
                    originalLength: content.length,
                    isComplete: true
                }
            }];
        }
        
        // Split by paragraphs first if preserving structure
        let segments = preserveStructure ? content.split('\n\n') : [content];
        
        let currentChunk = '';
        let chunkIndex = 0;
        
        for (const segment of segments) {
            if (currentChunk.length + segment.length <= chunkSize) {
                currentChunk += (currentChunk ? '\n\n' : '') + segment;
            } else {
                if (currentChunk) {
                    chunks.push({
                        id: `${document.id}_${chunkIndex}`,
                        content: currentChunk,
                        index: chunkIndex,
                        metadata: {
                            ...document.metadata,
                            originalLength: content.length,
                            chunkLength: currentChunk.length,
                            isComplete: false
                        }
                    });
                    chunkIndex++;
                }
                
                // Handle large segments
                if (segment.length > chunkSize) {
                    const subChunks = this.splitLargeSegment(segment, chunkSize, chunkOverlap);
                    for (const subChunk of subChunks) {
                        chunks.push({
                            id: `${document.id}_${chunkIndex}`,
                            content: subChunk,
                            index: chunkIndex,
                            metadata: {
                                ...document.metadata,
                                originalLength: content.length,
                                chunkLength: subChunk.length,
                                isComplete: false
                            }
                        });
                        chunkIndex++;
                    }
                    currentChunk = '';
                } else {
                    currentChunk = segment;
                }
            }
        }
        
        // Add final chunk
        if (currentChunk) {
            chunks.push({
                id: `${document.id}_${chunkIndex}`,
                content: currentChunk,
                index: chunkIndex,
                metadata: {
                    ...document.metadata,
                    originalLength: content.length,
                    chunkLength: currentChunk.length,
                    isComplete: chunkIndex === 0
                }
            });
        }
        
        return chunks;
    }
    
    splitLargeSegment(segment, chunkSize, chunkOverlap) {
        const chunks = [];
        let start = 0;
        
        while (start < segment.length) {
            const end = Math.min(start + chunkSize, segment.length);
            chunks.push(segment.substring(start, end));
            start = end - chunkOverlap;
            
            if (start >= segment.length) break;
        }
        
        return chunks;
    }
    
    async rerankResults(query, results) {
        // Simple reranking based on keyword matching
        // In production, you might want to use a dedicated reranking model
        const queryWords = query.toLowerCase().split(/\s+/);
        
        return results.map(result => {
            const content = result.content.toLowerCase();
            let keywordScore = 0;
            
            for (const word of queryWords) {
                const matches = (content.match(new RegExp(word, 'g')) || []).length;
                keywordScore += matches;
            }
            
            return {
                ...result,
                rerankScore: keywordScore,
                combinedScore: result.score + (keywordScore * 0.1)
            };
        }).sort((a, b) => b.combinedScore - a.combinedScore);
    }
    
    formatContext(context) {
        if (!context || context.length === 0) {
            return 'No relevant context found.';
        }
        
        let formattedContext = 'Relevant information:\n\n';
        
        context.forEach((doc, index) => {
            formattedContext += `[${index + 1}] ${doc.content}\n\n`;
        });
        
        // Truncate if too long
        if (formattedContext.length > this.config.maxContextLength) {
            formattedContext = formattedContext.substring(0, this.config.maxContextLength) + '...';
        }
        
        return formattedContext;
    }
    
    formatQueryWithContext(query, context) {
        return `${context}\n\nQuestion: ${query}\n\nPlease provide a comprehensive answer based on the relevant information above. If the information is not sufficient to answer the question, please indicate that clearly.`;
    }
    
    getDefaultSystemPrompt() {
        return `You are a helpful AI assistant that answers questions based on provided context. 
Your responses should be:
- Accurate and based on the provided information
- Clear and well-structured
- Honest about limitations when information is insufficient
- Professional and helpful in tone

If you cannot find relevant information in the context to answer a question, please say so clearly rather than making up information.`;
    }
    
    extractSources(context) {
        return context.map(doc => ({
            id: doc.id,
            score: doc.score,
            metadata: doc.metadata
        }));
    }
    
    generateCacheKey(query, collectionName, maxResults, threshold) {
        const content = JSON.stringify({ query, collectionName, maxResults, threshold });
        return crypto.createHash('sha256').update(content).digest('hex');
    }
    
    async getFromCache(key) {
        if (!this.redis) return null;
        
        try {
            const cached = await this.redis.get(`rag:cache:${key}`);
            return cached ? JSON.parse(cached) : null;
        } catch (error) {
            this.logger.warn('Cache get error:', error);
            return null;
        }
    }
    
    async saveToCache(key, data, ttl) {
        if (!this.redis) return;
        
        try {
            await this.redis.setex(`rag:cache:${key}`, ttl, JSON.stringify(data));
        } catch (error) {
            this.logger.warn('Cache save error:', error);
        }
    }
    
    async loadCollections() {
        try {
            const collections = await this.vectorDB.listCollections();
            
            for (const collection of collections) {
                this.collections.set(collection.name, {
                    name: collection.name,
                    collection,
                    documents: collection.count || 0,
                    lastUpdated: collection.lastUpdated || new Date().toISOString()
                });
            }
            
            this.logger.info(`Loaded ${collections.length} collections`);
        } catch (error) {
            this.logger.warn('Failed to load collections:', error);
        }
    }
    
    async deleteCollection(name) {
        try {
            await this.vectorDB.deleteCollection(name);
            this.collections.delete(name);
            this.logger.info(`Collection '${name}' deleted`);
        } catch (error) {
            this.logger.error(`Failed to delete collection '${name}':`, error);
            throw error;
        }
    }
    
    async getCollectionInfo(name) {
        const collection = this.collections.get(name);
        if (!collection) {
            throw new Error(`Collection '${name}' not found`);
        }
        
        return {
            ...collection,
            stats: await this.vectorDB.getCollectionStats(name)
        };
    }
    
    async listCollections() {
        return Array.from(this.collections.values());
    }
    
    async getMetrics() {
        return {
            ...this.metrics,
            collections: this.collections.size,
            totalDocuments: Array.from(this.collections.values())
                .reduce((sum, col) => sum + col.documents, 0),
            uptime: process.uptime(),
            timestamp: new Date().toISOString()
        };
    }
    
    isHealthy() {
        return this.isInitialized && this.vectorDB.isHealthy();
    }
    
    async close() {
        this.logger.info('Closing RAG Service...');
        
        if (this.vectorDB) {
            await this.vectorDB.close();
        }
        
        this.collections.clear();
        this.isInitialized = false;
        
        this.logger.info('RAG Service closed');
    }
}

module.exports = RAGService;
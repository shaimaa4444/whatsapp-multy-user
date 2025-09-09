/**
 * Vector Database Service
 * Handles vector storage and similarity search operations
 */

const { ChromaClient } = require('chromadb');
const { PineconeClient } = require('@pinecone-database/pinecone');
const weaviate = require('weaviate-ts-client');
const faiss = require('faiss-node');
const EventEmitter = require('events');
const crypto = require('crypto');
const fs = require('fs').promises;
const path = require('path');

class VectorDBService extends EventEmitter {
    constructor(options = {}) {
        super();
        
        this.provider = options.provider || 'chroma';
        this.config = options.config || {};
        this.redis = options.redis;
        this.logger = options.logger || console;
        
        this.client = null;
        this.collections = new Map();
        this.metrics = {
            operations: 0,
            searches: 0,
            inserts: 0,
            updates: 0,
            deletes: 0,
            errors: 0,
            totalVectors: 0
        };
        
        this.isInitialized = false;
    }
    
    async initialize() {
        try {
            this.logger.info(`Initializing Vector DB Service with provider: ${this.provider}`);
            
            switch (this.provider) {
                case 'chroma':
                    await this.initializeChroma();
                    break;
                case 'pinecone':
                    await this.initializePinecone();
                    break;
                case 'weaviate':
                    await this.initializeWeaviate();
                    break;
                case 'faiss':
                    await this.initializeFAISS();
                    break;
                default:
                    throw new Error(`Unsupported vector database provider: ${this.provider}`);
            }
            
            this.isInitialized = true;
            this.logger.info('Vector DB Service initialized successfully');
            
        } catch (error) {
            this.logger.error('Failed to initialize Vector DB Service:', error);
            throw error;
        }
    }
    
    async initializeChroma() {
        try {
            this.client = new ChromaClient({
                path: this.config.url || 'http://localhost:8000'
            });
            
            // Test connection
            await this.client.heartbeat();
            
            this.logger.info('ChromaDB client initialized');
        } catch (error) {
            this.logger.error('Failed to initialize ChromaDB:', error);
            throw error;
        }
    }
    
    async initializePinecone() {
        try {
            this.client = new PineconeClient();
            
            await this.client.init({
                apiKey: this.config.apiKey,
                environment: this.config.environment
            });
            
            this.logger.info('Pinecone client initialized');
        } catch (error) {
            this.logger.error('Failed to initialize Pinecone:', error);
            throw error;
        }
    }
    
    async initializeWeaviate() {
        try {
            this.client = weaviate.client({
                scheme: this.config.scheme || 'http',
                host: this.config.host || 'localhost:8080',
                apiKey: this.config.apiKey ? weaviate.apiKey(this.config.apiKey) : undefined,
                headers: this.config.headers || {}
            });
            
            // Test connection
            await this.client.misc.metaGetter().do();
            
            this.logger.info('Weaviate client initialized');
        } catch (error) {
            this.logger.error('Failed to initialize Weaviate:', error);
            throw error;
        }
    }
    
    async initializeFAISS() {
        try {
            // FAISS is file-based, create storage directory
            this.config.storageDir = this.config.storageDir || './faiss_storage';
            await fs.mkdir(this.config.storageDir, { recursive: true });
            
            this.client = {
                type: 'faiss',
                storageDir: this.config.storageDir,
                indices: new Map()
            };
            
            this.logger.info('FAISS client initialized');
        } catch (error) {
            this.logger.error('Failed to initialize FAISS:', error);
            throw error;
        }
    }
    
    async createCollection(name, options = {}) {
        try {
            this.logger.info(`Creating collection: ${name}`);
            
            const {
                dimension = 1536,
                metric = 'cosine',
                metadata = {}
            } = options;
            
            let collection;
            
            switch (this.provider) {
                case 'chroma':
                    collection = await this.createChromaCollection(name, { dimension, metric, metadata });
                    break;
                case 'pinecone':
                    collection = await this.createPineconeIndex(name, { dimension, metric, metadata });
                    break;
                case 'weaviate':
                    collection = await this.createWeaviateClass(name, { dimension, metric, metadata });
                    break;
                case 'faiss':
                    collection = await this.createFAISSIndex(name, { dimension, metric, metadata });
                    break;
                default:
                    throw new Error(`Unsupported provider: ${this.provider}`);
            }
            
            this.collections.set(name, {
                name,
                collection,
                dimension,
                metric,
                metadata,
                count: 0,
                created: new Date().toISOString()
            });
            
            this.logger.info(`Collection '${name}' created successfully`);
            return collection;
            
        } catch (error) {
            this.logger.error(`Failed to create collection '${name}':`, error);
            throw error;
        }
    }
    
    async createChromaCollection(name, options) {
        return await this.client.createCollection({
            name,
            metadata: options.metadata
        });
    }
    
    async createPineconeIndex(name, options) {
        await this.client.createIndex({
            createRequest: {
                name,
                dimension: options.dimension,
                metric: options.metric
            }
        });
        
        return this.client.Index(name);
    }
    
    async createWeaviateClass(name, options) {
        const classObj = {
            class: name,
            description: options.metadata.description || `Vector collection: ${name}`,
            vectorizer: 'none',
            properties: [
                {
                    name: 'content',
                    dataType: ['text'],
                    description: 'The content text'
                },
                {
                    name: 'metadata',
                    dataType: ['object'],
                    description: 'Additional metadata'
                }
            ]
        };
        
        await this.client.schema.classCreator().withClass(classObj).do();
        return { name, classObj };
    }
    
    async createFAISSIndex(name, options) {
        const index = new faiss.IndexFlatIP(options.dimension);
        const indexPath = path.join(this.client.storageDir, `${name}.index`);
        const metadataPath = path.join(this.client.storageDir, `${name}.metadata.json`);
        
        this.client.indices.set(name, {
            index,
            indexPath,
            metadataPath,
            vectors: [],
            metadata: []
        });
        
        // Save initial empty index
        await this.saveFAISSIndex(name);
        
        return { name, index };
    }
    
    async addDocuments(collectionName, documents) {
        try {
            this.logger.info(`Adding ${documents.length} documents to collection '${collectionName}'`);
            
            this.metrics.operations++;
            this.metrics.inserts++;
            
            const collection = this.collections.get(collectionName);
            if (!collection) {
                throw new Error(`Collection '${collectionName}' not found`);
            }
            
            switch (this.provider) {
                case 'chroma':
                    await this.addToChroma(collectionName, documents);
                    break;
                case 'pinecone':
                    await this.addToPinecone(collectionName, documents);
                    break;
                case 'weaviate':
                    await this.addToWeaviate(collectionName, documents);
                    break;
                case 'faiss':
                    await this.addToFAISS(collectionName, documents);
                    break;
                default:
                    throw new Error(`Unsupported provider: ${this.provider}`);
            }
            
            // Update collection count
            collection.count += documents.length;
            this.metrics.totalVectors += documents.length;
            
            this.logger.info(`Added ${documents.length} documents to collection '${collectionName}'`);
            
            this.emit('documents_added', {
                collectionName,
                count: documents.length,
                totalCount: collection.count
            });
            
        } catch (error) {
            this.metrics.errors++;
            this.logger.error(`Failed to add documents to collection '${collectionName}':`, error);
            throw error;
        }
    }
    
    async addToChroma(collectionName, documents) {
        const collection = await this.client.getCollection({ name: collectionName });
        
        const ids = documents.map(doc => doc.id);
        const embeddings = documents.map(doc => doc.embedding);
        const metadatas = documents.map(doc => doc.metadata || {});
        const documents_content = documents.map(doc => doc.content || '');
        
        await collection.add({
            ids,
            embeddings,
            metadatas,
            documents: documents_content
        });
    }
    
    async addToPinecone(collectionName, documents) {
        const index = this.client.Index(collectionName);
        
        const vectors = documents.map(doc => ({
            id: doc.id,
            values: doc.embedding,
            metadata: {
                content: doc.content || '',
                ...doc.metadata
            }
        }));
        
        await index.upsert({ vectors });
    }
    
    async addToWeaviate(collectionName, documents) {
        const batch = this.client.batch.objectsBatcher();
        
        for (const doc of documents) {
            batch.withObject({
                class: collectionName,
                id: doc.id,
                vector: doc.embedding,
                properties: {
                    content: doc.content || '',
                    metadata: doc.metadata || {}
                }
            });
        }
        
        await batch.do();
    }
    
    async addToFAISS(collectionName, documents) {
        const indexData = this.client.indices.get(collectionName);
        if (!indexData) {
            throw new Error(`FAISS index '${collectionName}' not found`);
        }
        
        for (const doc of documents) {
            indexData.index.add(doc.embedding);
            indexData.vectors.push(doc.embedding);
            indexData.metadata.push({
                id: doc.id,
                content: doc.content || '',
                metadata: doc.metadata || {}
            });
        }
        
        await this.saveFAISSIndex(collectionName);
    }
    
    async search(collectionName, options = {}) {
        try {
            const {
                vector,
                query,
                limit = 10,
                threshold = 0.0,
                filter = {}
            } = options;
            
            this.logger.info(`Searching collection '${collectionName}' with limit ${limit}`);
            
            this.metrics.operations++;
            this.metrics.searches++;
            
            const collection = this.collections.get(collectionName);
            if (!collection) {
                throw new Error(`Collection '${collectionName}' not found`);
            }
            
            let results;
            
            switch (this.provider) {
                case 'chroma':
                    results = await this.searchChroma(collectionName, { vector, query, limit, threshold, filter });
                    break;
                case 'pinecone':
                    results = await this.searchPinecone(collectionName, { vector, query, limit, threshold, filter });
                    break;
                case 'weaviate':
                    results = await this.searchWeaviate(collectionName, { vector, query, limit, threshold, filter });
                    break;
                case 'faiss':
                    results = await this.searchFAISS(collectionName, { vector, query, limit, threshold, filter });
                    break;
                default:
                    throw new Error(`Unsupported provider: ${this.provider}`);
            }
            
            this.logger.info(`Found ${results.length} results in collection '${collectionName}'`);
            
            this.emit('search_completed', {
                collectionName,
                resultsCount: results.length,
                limit,
                threshold
            });
            
            return results;
            
        } catch (error) {
            this.metrics.errors++;
            this.logger.error(`Search failed in collection '${collectionName}':`, error);
            throw error;
        }
    }
    
    async searchChroma(collectionName, options) {
        const collection = await this.client.getCollection({ name: collectionName });
        
        const queryParams = {
            nResults: options.limit
        };
        
        if (options.vector) {
            queryParams.queryEmbeddings = [options.vector];
        } else if (options.query) {
            queryParams.queryTexts = [options.query];
        }
        
        if (Object.keys(options.filter).length > 0) {
            queryParams.where = options.filter;
        }
        
        const results = await collection.query(queryParams);
        
        return this.formatChromaResults(results, options.threshold);
    }
    
    async searchPinecone(collectionName, options) {
        const index = this.client.Index(collectionName);
        
        const queryParams = {
            vector: options.vector,
            topK: options.limit,
            includeMetadata: true,
            includeValues: false
        };
        
        if (Object.keys(options.filter).length > 0) {
            queryParams.filter = options.filter;
        }
        
        const results = await index.query({ queryRequest: queryParams });
        
        return this.formatPineconeResults(results, options.threshold);
    }
    
    async searchWeaviate(collectionName, options) {
        let query = this.client.graphql.get()
            .withClassName(collectionName)
            .withFields('content metadata _additional { id distance }')
            .withLimit(options.limit);
        
        if (options.vector) {
            query = query.withNearVector({
                vector: options.vector,
                distance: 1 - options.threshold
            });
        }
        
        const results = await query.do();
        
        return this.formatWeaviateResults(results, collectionName, options.threshold);
    }
    
    async searchFAISS(collectionName, options) {
        const indexData = this.client.indices.get(collectionName);
        if (!indexData) {
            throw new Error(`FAISS index '${collectionName}' not found`);
        }
        
        const { distances, labels } = indexData.index.search(options.vector, options.limit);
        
        const results = [];
        for (let i = 0; i < labels.length; i++) {
            const score = distances[i];
            if (score >= options.threshold) {
                const metadata = indexData.metadata[labels[i]];
                results.push({
                    id: metadata.id,
                    content: metadata.content,
                    score,
                    metadata: metadata.metadata
                });
            }
        }
        
        return results;
    }
    
    formatChromaResults(results, threshold) {
        const formatted = [];
        
        if (results.ids && results.ids[0]) {
            for (let i = 0; i < results.ids[0].length; i++) {
                const score = 1 - (results.distances[0][i] || 0); // Convert distance to similarity
                if (score >= threshold) {
                    formatted.push({
                        id: results.ids[0][i],
                        content: results.documents[0][i] || '',
                        score,
                        metadata: results.metadatas[0][i] || {}
                    });
                }
            }
        }
        
        return formatted;
    }
    
    formatPineconeResults(results, threshold) {
        const formatted = [];
        
        if (results.matches) {
            for (const match of results.matches) {
                if (match.score >= threshold) {
                    formatted.push({
                        id: match.id,
                        content: match.metadata?.content || '',
                        score: match.score,
                        metadata: match.metadata || {}
                    });
                }
            }
        }
        
        return formatted;
    }
    
    formatWeaviateResults(results, className, threshold) {
        const formatted = [];
        
        if (results.data && results.data.Get && results.data.Get[className]) {
            for (const item of results.data.Get[className]) {
                const score = 1 - (item._additional.distance || 0); // Convert distance to similarity
                if (score >= threshold) {
                    formatted.push({
                        id: item._additional.id,
                        content: item.content || '',
                        score,
                        metadata: item.metadata || {}
                    });
                }
            }
        }
        
        return formatted;
    }
    
    async saveFAISSIndex(collectionName) {
        const indexData = this.client.indices.get(collectionName);
        if (!indexData) return;
        
        // Save index
        faiss.write_index(indexData.index, indexData.indexPath);
        
        // Save metadata
        await fs.writeFile(
            indexData.metadataPath,
            JSON.stringify({
                vectors: indexData.vectors,
                metadata: indexData.metadata
            })
        );
    }
    
    async loadFAISSIndex(collectionName) {
        const indexPath = path.join(this.client.storageDir, `${collectionName}.index`);
        const metadataPath = path.join(this.client.storageDir, `${collectionName}.metadata.json`);
        
        try {
            const index = faiss.read_index(indexPath);
            const metadataContent = await fs.readFile(metadataPath, 'utf8');
            const { vectors, metadata } = JSON.parse(metadataContent);
            
            this.client.indices.set(collectionName, {
                index,
                indexPath,
                metadataPath,
                vectors,
                metadata
            });
            
            return true;
        } catch (error) {
            this.logger.warn(`Failed to load FAISS index '${collectionName}':`, error);
            return false;
        }
    }
    
    async deleteCollection(name) {
        try {
            this.logger.info(`Deleting collection: ${name}`);
            
            switch (this.provider) {
                case 'chroma':
                    await this.client.deleteCollection({ name });
                    break;
                case 'pinecone':
                    await this.client.deleteIndex({ indexName: name });
                    break;
                case 'weaviate':
                    await this.client.schema.classDeleter().withClassName(name).do();
                    break;
                case 'faiss':
                    await this.deleteFAISSIndex(name);
                    break;
                default:
                    throw new Error(`Unsupported provider: ${this.provider}`);
            }
            
            this.collections.delete(name);
            this.logger.info(`Collection '${name}' deleted successfully`);
            
        } catch (error) {
            this.logger.error(`Failed to delete collection '${name}':`, error);
            throw error;
        }
    }
    
    async deleteFAISSIndex(name) {
        const indexPath = path.join(this.client.storageDir, `${name}.index`);
        const metadataPath = path.join(this.client.storageDir, `${name}.metadata.json`);
        
        try {
            await fs.unlink(indexPath);
            await fs.unlink(metadataPath);
            this.client.indices.delete(name);
        } catch (error) {
            this.logger.warn(`Failed to delete FAISS files for '${name}':`, error);
        }
    }
    
    async listCollections() {
        try {
            let collections = [];
            
            switch (this.provider) {
                case 'chroma':
                    collections = await this.client.listCollections();
                    break;
                case 'pinecone':
                    const indexList = await this.client.listIndexes();
                    collections = indexList.map(name => ({ name }));
                    break;
                case 'weaviate':
                    const schema = await this.client.schema.getter().do();
                    collections = schema.classes.map(cls => ({ name: cls.class }));
                    break;
                case 'faiss':
                    collections = Array.from(this.collections.keys()).map(name => ({ name }));
                    break;
                default:
                    throw new Error(`Unsupported provider: ${this.provider}`);
            }
            
            return collections;
        } catch (error) {
            this.logger.error('Failed to list collections:', error);
            throw error;
        }
    }
    
    async getCollectionStats(name) {
        try {
            const collection = this.collections.get(name);
            if (!collection) {
                throw new Error(`Collection '${name}' not found`);
            }
            
            let stats = {
                name,
                count: collection.count,
                dimension: collection.dimension,
                metric: collection.metric,
                created: collection.created
            };
            
            switch (this.provider) {
                case 'chroma':
                    const chromaCollection = await this.client.getCollection({ name });
                    const chromaCount = await chromaCollection.count();
                    stats.count = chromaCount;
                    break;
                case 'pinecone':
                    const index = this.client.Index(name);
                    const indexStats = await index.describeIndexStats();
                    stats.count = indexStats.totalVectorCount;
                    break;
                case 'weaviate':
                    // Weaviate doesn't provide direct count API
                    break;
                case 'faiss':
                    const indexData = this.client.indices.get(name);
                    stats.count = indexData ? indexData.metadata.length : 0;
                    break;
            }
            
            return stats;
        } catch (error) {
            this.logger.error(`Failed to get stats for collection '${name}':`, error);
            throw error;
        }
    }
    
    async getMetrics() {
        return {
            ...this.metrics,
            provider: this.provider,
            collections: this.collections.size,
            uptime: process.uptime(),
            timestamp: new Date().toISOString()
        };
    }
    
    isHealthy() {
        return this.isInitialized && this.client !== null;
    }
    
    async close() {
        this.logger.info('Closing Vector DB Service...');
        
        // Save FAISS indices if using FAISS
        if (this.provider === 'faiss') {
            for (const collectionName of this.client.indices.keys()) {
                await this.saveFAISSIndex(collectionName);
            }
        }
        
        this.client = null;
        this.collections.clear();
        this.isInitialized = false;
        
        this.logger.info('Vector DB Service closed');
    }
}

module.exports = VectorDBService;
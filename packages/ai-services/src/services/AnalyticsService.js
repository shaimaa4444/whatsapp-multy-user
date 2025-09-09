/**
 * Analytics Service
 * Handles data collection, analysis, and reporting for AI services
 */

const EventEmitter = require('events');
const Redis = require('ioredis');
const { v4: uuidv4 } = require('uuid');

class AnalyticsService extends EventEmitter {
    constructor(config = {}) {
        super();
        this.config = {
            redis: {
                host: process.env.REDIS_HOST || 'localhost',
                port: process.env.REDIS_PORT || 6379,
                password: process.env.REDIS_PASSWORD,
                db: process.env.REDIS_ANALYTICS_DB || 2,
                keyPrefix: 'analytics:',
                ...config.redis
            },
            retention: {
                realtime: 24 * 60 * 60, // 24 hours
                hourly: 7 * 24 * 60 * 60, // 7 days
                daily: 30 * 24 * 60 * 60, // 30 days
                weekly: 12 * 7 * 24 * 60 * 60, // 12 weeks
                monthly: 12 * 30 * 24 * 60 * 60, // 12 months
                ...config.retention
            },
            aggregation: {
                batchSize: 100,
                flushInterval: 60000, // 1 minute
                ...config.aggregation
            },
            ...config
        };
        
        this.redis = null;
        this.isInitialized = false;
        this.eventBuffer = [];
        this.realtimeStreams = new Map();
        this.aggregationTimer = null;
        
        // Metrics tracking
        this.metrics = {
            eventsProcessed: 0,
            eventsBuffered: 0,
            streamsActive: 0,
            lastFlush: null
        };
    }
    
    /**
     * Initialize the analytics service
     */
    async initialize() {
        try {
            // Initialize Redis connection
            this.redis = new Redis(this.config.redis);
            
            this.redis.on('error', (error) => {
                console.error('Analytics Redis error:', error);
                this.emit('error', error);
            });
            
            this.redis.on('connect', () => {
                console.log('Analytics Redis connected');
            });
            
            // Test Redis connection
            await this.redis.ping();
            
            // Start aggregation timer
            this.startAggregation();
            
            this.isInitialized = true;
            console.log('Analytics Service initialized successfully');
            
        } catch (error) {
            console.error('Failed to initialize Analytics Service:', error);
            throw error;
        }
    }
    
    /**
     * Start aggregation timer
     */
    startAggregation() {
        this.aggregationTimer = setInterval(() => {
            this.flushEventBuffer();
        }, this.config.aggregation.flushInterval);
    }
    
    /**
     * Track an event
     */
    async trackEvent(eventData) {
        try {
            const event = {
                id: uuidv4(),
                timestamp: new Date().toISOString(),
                ...eventData
            };
            
            // Add to buffer for batch processing
            this.eventBuffer.push(event);
            this.metrics.eventsBuffered++;
            
            // Flush if buffer is full
            if (this.eventBuffer.length >= this.config.aggregation.batchSize) {
                await this.flushEventBuffer();
            }
            
            // Emit real-time event
            this.emit('event', event);
            
            return event;
            
        } catch (error) {
            console.error('Track event error:', error);
            throw error;
        }
    }
    
    /**
     * Flush event buffer to Redis
     */
    async flushEventBuffer() {
        if (this.eventBuffer.length === 0) return;
        
        try {
            const events = [...this.eventBuffer];
            this.eventBuffer = [];
            
            const pipeline = this.redis.pipeline();
            
            for (const event of events) {
                // Store raw event
                const eventKey = `events:${event.timestamp.split('T')[0]}:${event.id}`;
                pipeline.setex(eventKey, this.config.retention.realtime, JSON.stringify(event));
                
                // Update counters
                await this.updateCounters(event, pipeline);
                
                // Update real-time metrics
                await this.updateRealtimeMetrics(event, pipeline);
            }
            
            await pipeline.exec();
            
            this.metrics.eventsProcessed += events.length;
            this.metrics.eventsBuffered -= events.length;
            this.metrics.lastFlush = new Date().toISOString();
            
            console.log(`Flushed ${events.length} events to analytics storage`);
            
        } catch (error) {
            console.error('Flush event buffer error:', error);
            // Re-add events to buffer on error
            this.eventBuffer.unshift(...events);
            throw error;
        }
    }
    
    /**
     * Update counters for aggregation
     */
    async updateCounters(event, pipeline) {
        const date = new Date(event.timestamp);
        const dateStr = date.toISOString().split('T')[0];
        const hourStr = `${dateStr}:${date.getUTCHours().toString().padStart(2, '0')}`;
        
        // Service-specific counters
        if (event.service) {
            pipeline.hincrby(`counters:${event.service}:daily:${dateStr}`, event.eventName || 'total', 1);
            pipeline.hincrby(`counters:${event.service}:hourly:${hourStr}`, event.eventName || 'total', 1);
            pipeline.expire(`counters:${event.service}:daily:${dateStr}`, this.config.retention.daily);
            pipeline.expire(`counters:${event.service}:hourly:${hourStr}`, this.config.retention.hourly);
        }
        
        // User-specific counters
        if (event.userId) {
            pipeline.hincrby(`counters:users:${event.userId}:daily:${dateStr}`, event.eventName || 'total', 1);
            pipeline.hincrby(`counters:users:${event.userId}:hourly:${hourStr}`, event.eventName || 'total', 1);
            pipeline.expire(`counters:users:${event.userId}:daily:${dateStr}`, this.config.retention.daily);
            pipeline.expire(`counters:users:${event.userId}:hourly:${hourStr}`, this.config.retention.hourly);
        }
        
        // Global counters
        pipeline.hincrby(`counters:global:daily:${dateStr}`, event.eventName || 'total', 1);
        pipeline.hincrby(`counters:global:hourly:${hourStr}`, event.eventName || 'total', 1);
        pipeline.expire(`counters:global:daily:${dateStr}`, this.config.retention.daily);
        pipeline.expire(`counters:global:hourly:${hourStr}`, this.config.retention.hourly);
    }
    
    /**
     * Update real-time metrics
     */
    async updateRealtimeMetrics(event, pipeline) {
        const timestamp = Math.floor(Date.now() / 1000);
        
        // Real-time counters (per minute)
        const minuteKey = `realtime:${Math.floor(timestamp / 60)}`;
        pipeline.hincrby(minuteKey, event.eventName || 'total', 1);
        pipeline.expire(minuteKey, this.config.retention.realtime);
        
        // Performance metrics
        if (event.responseTime) {
            const perfKey = `performance:${event.service}:${Math.floor(timestamp / 60)}`;
            pipeline.lpush(perfKey, event.responseTime);
            pipeline.ltrim(perfKey, 0, 999); // Keep last 1000 entries
            pipeline.expire(perfKey, this.config.retention.realtime);
        }
        
        // Error tracking
        if (event.error) {
            const errorKey = `errors:${event.service}:${Math.floor(timestamp / 60)}`;
            pipeline.hincrby(errorKey, event.error.type || 'unknown', 1);
            pipeline.expire(errorKey, this.config.retention.realtime);
        }
    }
    
    /**
     * Get overview analytics
     */
    async getOverview(options = {}) {
        const {
            period = 'day',
            startDate,
            endDate,
            userId
        } = options;
        
        try {
            const dateRange = this.getDateRange(period, startDate, endDate);
            const overview = {
                period,
                dateRange,
                totalEvents: 0,
                services: {},
                performance: {},
                errors: {},
                trends: []
            };
            
            // Get service statistics
            const services = ['llm', 'rag', 'ocr', 'vector-db', 'processor'];
            
            for (const service of services) {
                overview.services[service] = await this.getServiceStats(service, dateRange, userId);
                overview.totalEvents += overview.services[service].totalRequests;
            }
            
            // Get performance metrics
            overview.performance = await this.getPerformanceOverview(dateRange);
            
            // Get error statistics
            overview.errors = await this.getErrorOverview(dateRange);
            
            // Get trends
            overview.trends = await this.getTrends(period, dateRange);
            
            return overview;
            
        } catch (error) {
            console.error('Get overview error:', error);
            throw error;
        }
    }
    
    /**
     * Get LLM analytics
     */
    async getLLMAnalytics(options = {}) {
        const {
            period = 'day',
            provider = 'all',
            model,
            startDate,
            endDate,
            userId
        } = options;
        
        try {
            const dateRange = this.getDateRange(period, startDate, endDate);
            
            const analytics = {
                period,
                dateRange,
                provider,
                model,
                totalRequests: 0,
                totalTokens: 0,
                totalCost: 0,
                averageResponseTime: 0,
                successRate: 0,
                providers: {},
                models: {},
                timeline: []
            };
            
            // Get provider-specific data
            const providers = provider === 'all' ? ['openai', 'anthropic', 'google'] : [provider];
            
            for (const prov of providers) {
                analytics.providers[prov] = await this.getLLMProviderStats(prov, dateRange, model, userId);
                analytics.totalRequests += analytics.providers[prov].requests;
                analytics.totalTokens += analytics.providers[prov].tokens;
                analytics.totalCost += analytics.providers[prov].cost;
            }
            
            // Calculate averages
            if (analytics.totalRequests > 0) {
                analytics.averageResponseTime = await this.getAverageResponseTime('llm', dateRange);
                analytics.successRate = await this.getSuccessRate('llm', dateRange);
            }
            
            // Get timeline data
            analytics.timeline = await this.getTimelineData('llm', period, dateRange);
            
            return analytics;
            
        } catch (error) {
            console.error('Get LLM analytics error:', error);
            throw error;
        }
    }
    
    /**
     * Get RAG analytics
     */
    async getRAGAnalytics(options = {}) {
        const {
            period = 'day',
            collection,
            startDate,
            endDate,
            userId
        } = options;
        
        try {
            const dateRange = this.getDateRange(period, startDate, endDate);
            
            const analytics = {
                period,
                dateRange,
                collection,
                totalQueries: 0,
                totalDocuments: 0,
                averageRetrievalTime: 0,
                averageRelevanceScore: 0,
                collections: {},
                queryTypes: {},
                timeline: []
            };
            
            // Get collection-specific data
            if (collection) {
                analytics.collections[collection] = await this.getRAGCollectionStats(collection, dateRange, userId);
            } else {
                const collections = await this.getRAGCollections(userId);
                for (const coll of collections) {
                    analytics.collections[coll] = await this.getRAGCollectionStats(coll, dateRange, userId);
                }
            }
            
            // Aggregate totals
            for (const collStats of Object.values(analytics.collections)) {
                analytics.totalQueries += collStats.queries;
                analytics.totalDocuments += collStats.documents;
            }
            
            // Get averages
            if (analytics.totalQueries > 0) {
                analytics.averageRetrievalTime = await this.getAverageResponseTime('rag', dateRange);
                analytics.averageRelevanceScore = await this.getAverageRelevanceScore(dateRange);
            }
            
            // Get timeline data
            analytics.timeline = await this.getTimelineData('rag', period, dateRange);
            
            return analytics;
            
        } catch (error) {
            console.error('Get RAG analytics error:', error);
            throw error;
        }
    }
    
    /**
     * Get OCR analytics
     */
    async getOCRAnalytics(options = {}) {
        const {
            period = 'day',
            provider = 'all',
            language,
            startDate,
            endDate,
            userId
        } = options;
        
        try {
            const dateRange = this.getDateRange(period, startDate, endDate);
            
            const analytics = {
                period,
                dateRange,
                provider,
                language,
                totalExtractions: 0,
                totalCharacters: 0,
                averageAccuracy: 0,
                averageProcessingTime: 0,
                providers: {},
                languages: {},
                fileTypes: {},
                timeline: []
            };
            
            // Get provider-specific data
            const providers = provider === 'all' ? ['tesseract', 'google', 'azure', 'aws'] : [provider];
            
            for (const prov of providers) {
                analytics.providers[prov] = await this.getOCRProviderStats(prov, dateRange, language, userId);
                analytics.totalExtractions += analytics.providers[prov].extractions;
                analytics.totalCharacters += analytics.providers[prov].characters;
            }
            
            // Get language statistics
            analytics.languages = await this.getOCRLanguageStats(dateRange, userId);
            
            // Get file type statistics
            analytics.fileTypes = await this.getOCRFileTypeStats(dateRange, userId);
            
            // Get averages
            if (analytics.totalExtractions > 0) {
                analytics.averageAccuracy = await this.getAverageAccuracy('ocr', dateRange);
                analytics.averageProcessingTime = await this.getAverageResponseTime('ocr', dateRange);
            }
            
            // Get timeline data
            analytics.timeline = await this.getTimelineData('ocr', period, dateRange);
            
            return analytics;
            
        } catch (error) {
            console.error('Get OCR analytics error:', error);
            throw error;
        }
    }
    
    /**
     * Get Vector DB analytics
     */
    async getVectorDBAnalytics(options = {}) {
        const {
            period = 'day',
            provider = 'all',
            collection,
            startDate,
            endDate,
            userId
        } = options;
        
        try {
            const dateRange = this.getDateRange(period, startDate, endDate);
            
            const analytics = {
                period,
                dateRange,
                provider,
                collection,
                totalOperations: 0,
                totalVectors: 0,
                averageSearchTime: 0,
                averageSimilarityScore: 0,
                providers: {},
                operations: {},
                collections: {},
                timeline: []
            };
            
            // Get provider-specific data
            const providers = provider === 'all' ? ['chroma', 'pinecone', 'weaviate', 'faiss'] : [provider];
            
            for (const prov of providers) {
                analytics.providers[prov] = await this.getVectorDBProviderStats(prov, dateRange, collection, userId);
                analytics.totalOperations += analytics.providers[prov].operations;
                analytics.totalVectors += analytics.providers[prov].vectors;
            }
            
            // Get operation statistics
            analytics.operations = await this.getVectorDBOperationStats(dateRange, userId);
            
            // Get collection statistics
            analytics.collections = await this.getVectorDBCollectionStats(dateRange, userId);
            
            // Get averages
            if (analytics.totalOperations > 0) {
                analytics.averageSearchTime = await this.getAverageResponseTime('vector-db', dateRange);
                analytics.averageSimilarityScore = await this.getAverageSimilarityScore(dateRange);
            }
            
            // Get timeline data
            analytics.timeline = await this.getTimelineData('vector-db', period, dateRange);
            
            return analytics;
            
        } catch (error) {
            console.error('Get Vector DB analytics error:', error);
            throw error;
        }
    }
    
    /**
     * Get processing analytics
     */
    async getProcessingAnalytics(options = {}) {
        const {
            period = 'day',
            type = 'all',
            status = 'all',
            startDate,
            endDate,
            userId
        } = options;
        
        try {
            const dateRange = this.getDateRange(period, startDate, endDate);
            
            const analytics = {
                period,
                dateRange,
                type,
                status,
                totalJobs: 0,
                completedJobs: 0,
                failedJobs: 0,
                averageProcessingTime: 0,
                successRate: 0,
                types: {},
                statuses: {},
                timeline: []
            };
            
            // Get type-specific data
            const types = type === 'all' ? 
                ['text', 'image', 'audio', 'document', 'ai_analysis', 'vector_operations'] : [type];
            
            for (const jobType of types) {
                analytics.types[jobType] = await this.getProcessingTypeStats(jobType, dateRange, status, userId);
                analytics.totalJobs += analytics.types[jobType].total;
                analytics.completedJobs += analytics.types[jobType].completed;
                analytics.failedJobs += analytics.types[jobType].failed;
            }
            
            // Calculate success rate
            if (analytics.totalJobs > 0) {
                analytics.successRate = (analytics.completedJobs / analytics.totalJobs) * 100;
                analytics.averageProcessingTime = await this.getAverageResponseTime('processor', dateRange);
            }
            
            // Get status statistics
            analytics.statuses = await this.getProcessingStatusStats(dateRange, userId);
            
            // Get timeline data
            analytics.timeline = await this.getTimelineData('processor', period, dateRange);
            
            return analytics;
            
        } catch (error) {
            console.error('Get processing analytics error:', error);
            throw error;
        }
    }
    
    /**
     * Get performance analytics
     */
    async getPerformanceAnalytics(options = {}) {
        const {
            period = 'day',
            service = 'all',
            metric = 'all',
            startDate,
            endDate,
            userId
        } = options;
        
        try {
            const dateRange = this.getDateRange(period, startDate, endDate);
            
            const analytics = {
                period,
                dateRange,
                service,
                metric,
                services: {},
                metrics: {},
                timeline: []
            };
            
            // Get service-specific performance data
            const services = service === 'all' ? 
                ['llm', 'rag', 'ocr', 'vector-db', 'processor'] : [service];
            
            for (const svc of services) {
                analytics.services[svc] = await this.getServicePerformanceStats(svc, dateRange, userId);
            }
            
            // Get metric-specific data
            const metrics = metric === 'all' ? 
                ['response_time', 'throughput', 'error_rate', 'success_rate'] : [metric];
            
            for (const met of metrics) {
                analytics.metrics[met] = await this.getMetricStats(met, dateRange, service, userId);
            }
            
            // Get timeline data
            analytics.timeline = await this.getPerformanceTimelineData(period, dateRange, service, metric);
            
            return analytics;
            
        } catch (error) {
            console.error('Get performance analytics error:', error);
            throw error;
        }
    }
    
    /**
     * Get cost analytics
     */
    async getCostAnalytics(options = {}) {
        const {
            period = 'day',
            service = 'all',
            provider,
            startDate,
            endDate,
            userId
        } = options;
        
        try {
            const dateRange = this.getDateRange(period, startDate, endDate);
            
            const analytics = {
                period,
                dateRange,
                service,
                provider,
                totalCost: 0,
                services: {},
                providers: {},
                breakdown: {},
                timeline: []
            };
            
            // Get service-specific cost data
            const services = service === 'all' ? 
                ['llm', 'rag', 'ocr', 'vector-db', 'processor'] : [service];
            
            for (const svc of services) {
                analytics.services[svc] = await this.getServiceCostStats(svc, dateRange, provider, userId);
                analytics.totalCost += analytics.services[svc].total;
            }
            
            // Get provider-specific cost data
            if (provider) {
                analytics.providers[provider] = await this.getProviderCostStats(provider, dateRange, service, userId);
            } else {
                const providers = await this.getCostProviders(service, dateRange);
                for (const prov of providers) {
                    analytics.providers[prov] = await this.getProviderCostStats(prov, dateRange, service, userId);
                }
            }
            
            // Get cost breakdown
            analytics.breakdown = await this.getCostBreakdown(dateRange, service, provider, userId);
            
            // Get timeline data
            analytics.timeline = await this.getCostTimelineData(period, dateRange, service, provider);
            
            return analytics;
            
        } catch (error) {
            console.error('Get cost analytics error:', error);
            throw error;
        }
    }
    
    /**
     * Get usage analytics
     */
    async getUsageAnalytics(options = {}) {
        const {
            period = 'day',
            service = 'all',
            userId,
            startDate,
            endDate
        } = options;
        
        try {
            const dateRange = this.getDateRange(period, startDate, endDate);
            
            const analytics = {
                period,
                dateRange,
                service,
                userId,
                totalRequests: 0,
                uniqueUsers: 0,
                services: {},
                users: {},
                timeline: []
            };
            
            // Get service-specific usage data
            const services = service === 'all' ? 
                ['llm', 'rag', 'ocr', 'vector-db', 'processor'] : [service];
            
            for (const svc of services) {
                analytics.services[svc] = await this.getServiceUsageStats(svc, dateRange, userId);
                analytics.totalRequests += analytics.services[svc].requests;
            }
            
            // Get user statistics
            if (userId) {
                analytics.users[userId] = await this.getUserUsageStats(userId, dateRange, service);
            } else {
                analytics.uniqueUsers = await this.getUniqueUsersCount(dateRange, service);
                const topUsers = await this.getTopUsers(dateRange, service, 10);
                for (const user of topUsers) {
                    analytics.users[user.id] = user.stats;
                }
            }
            
            // Get timeline data
            analytics.timeline = await this.getUsageTimelineData(period, dateRange, service, userId);
            
            return analytics;
            
        } catch (error) {
            console.error('Get usage analytics error:', error);
            throw error;
        }
    }
    
    /**
     * Export analytics data
     */
    async exportData(options = {}) {
        const {
            type,
            format = 'json',
            period = 'day',
            startDate,
            endDate,
            userId
        } = options;
        
        try {
            let data;
            
            // Get data based on type
            switch (type) {
                case 'overview':
                    data = await this.getOverview({ period, startDate, endDate, userId });
                    break;
                case 'llm':
                    data = await this.getLLMAnalytics({ period, startDate, endDate, userId });
                    break;
                case 'rag':
                    data = await this.getRAGAnalytics({ period, startDate, endDate, userId });
                    break;
                case 'ocr':
                    data = await this.getOCRAnalytics({ period, startDate, endDate, userId });
                    break;
                case 'vector-db':
                    data = await this.getVectorDBAnalytics({ period, startDate, endDate, userId });
                    break;
                case 'processing':
                    data = await this.getProcessingAnalytics({ period, startDate, endDate, userId });
                    break;
                case 'performance':
                    data = await this.getPerformanceAnalytics({ period, startDate, endDate, userId });
                    break;
                case 'costs':
                    data = await this.getCostAnalytics({ period, startDate, endDate, userId });
                    break;
                case 'usage':
                    data = await this.getUsageAnalytics({ period, startDate, endDate, userId });
                    break;
                default:
                    throw new Error(`Unknown export type: ${type}`);
            }
            
            // Format data based on requested format
            switch (format) {
                case 'json':
                    return JSON.stringify(data, null, 2);
                case 'csv':
                    return this.convertToCSV(data);
                case 'xlsx':
                    return this.convertToXLSX(data);
                default:
                    throw new Error(`Unknown export format: ${format}`);
            }
            
        } catch (error) {
            console.error('Export data error:', error);
            throw error;
        }
    }
    
    /**
     * Start real-time analytics stream
     */
    async startRealtimeStream(options = {}) {
        const {
            services = ['all'],
            metrics = ['all'],
            userId,
            onData,
            onError
        } = options;
        
        try {
            const streamId = uuidv4();
            
            const stream = {
                id: streamId,
                services,
                metrics,
                userId,
                onData,
                onError,
                startTime: new Date(),
                lastUpdate: new Date()
            };
            
            this.realtimeStreams.set(streamId, stream);
            this.metrics.streamsActive++;
            
            // Set up event listener for real-time updates
            const eventHandler = (event) => {
                if (this.shouldIncludeInStream(event, stream)) {
                    const streamData = this.formatStreamData(event, stream);
                    onData(streamData);
                    stream.lastUpdate = new Date();
                }
            };
            
            this.on('event', eventHandler);
            stream.eventHandler = eventHandler;
            
            // Send initial data
            const initialData = await this.getRealtimeData(services, metrics, userId);
            onData({
                type: 'initial',
                data: initialData,
                timestamp: new Date().toISOString()
            });
            
            return streamId;
            
        } catch (error) {
            console.error('Start realtime stream error:', error);
            if (onError) onError(error);
            throw error;
        }
    }
    
    /**
     * Stop real-time analytics stream
     */
    async stopRealtimeStream(streamId) {
        try {
            const stream = this.realtimeStreams.get(streamId);
            if (!stream) return;
            
            // Remove event listener
            if (stream.eventHandler) {
                this.removeListener('event', stream.eventHandler);
            }
            
            this.realtimeStreams.delete(streamId);
            this.metrics.streamsActive--;
            
            console.log(`Stopped real-time stream: ${streamId}`);
            
        } catch (error) {
            console.error('Stop realtime stream error:', error);
            throw error;
        }
    }
    
    /**
     * Get dashboard configuration
     */
    async getDashboardConfig(options = {}) {
        const { userId } = options;
        
        try {
            const configKey = userId ? `dashboard:config:${userId}` : 'dashboard:config:default';
            const config = await this.redis.get(configKey);
            
            if (config) {
                return JSON.parse(config);
            }
            
            // Return default configuration
            return {
                widgets: [
                    { type: 'overview', position: { x: 0, y: 0, w: 12, h: 4 } },
                    { type: 'llm_usage', position: { x: 0, y: 4, w: 6, h: 4 } },
                    { type: 'performance', position: { x: 6, y: 4, w: 6, h: 4 } },
                    { type: 'costs', position: { x: 0, y: 8, w: 6, h: 4 } },
                    { type: 'errors', position: { x: 6, y: 8, w: 6, h: 4 } }
                ],
                layout: {
                    cols: 12,
                    rowHeight: 60,
                    margin: [10, 10]
                },
                preferences: {
                    theme: 'light',
                    autoRefresh: true,
                    refreshInterval: 30000,
                    timezone: 'UTC'
                }
            };
            
        } catch (error) {
            console.error('Get dashboard config error:', error);
            throw error;
        }
    }
    
    /**
     * Update dashboard configuration
     */
    async updateDashboardConfig(options = {}) {
        const {
            userId,
            widgets,
            layout,
            preferences
        } = options;
        
        try {
            const configKey = userId ? `dashboard:config:${userId}` : 'dashboard:config:default';
            
            const config = {
                widgets,
                layout,
                preferences,
                updatedAt: new Date().toISOString()
            };
            
            await this.redis.set(configKey, JSON.stringify(config));
            
            return config;
            
        } catch (error) {
            console.error('Update dashboard config error:', error);
            throw error;
        }
    }
    
    // Helper methods
    
    getDateRange(period, startDate, endDate) {
        const now = new Date();
        let start, end;
        
        if (startDate && endDate) {
            start = new Date(startDate);
            end = new Date(endDate);
        } else {
            end = now;
            switch (period) {
                case 'hour':
                    start = new Date(now.getTime() - 60 * 60 * 1000);
                    break;
                case 'day':
                    start = new Date(now.getTime() - 24 * 60 * 60 * 1000);
                    break;
                case 'week':
                    start = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
                    break;
                case 'month':
                    start = new Date(now.getTime() - 30 * 24 * 60 * 60 * 1000);
                    break;
                case 'year':
                    start = new Date(now.getTime() - 365 * 24 * 60 * 60 * 1000);
                    break;
                default:
                    start = new Date(now.getTime() - 24 * 60 * 60 * 1000);
            }
        }
        
        return { start, end };
    }
    
    async getServiceStats(service, dateRange, userId) {
        // Implementation for getting service statistics
        // This would query Redis counters for the specific service
        return {
            totalRequests: 0,
            successfulRequests: 0,
            failedRequests: 0,
            averageResponseTime: 0,
            totalCost: 0
        };
    }
    
    convertToCSV(data) {
        // Implementation for converting data to CSV format
        // This would flatten the data structure and create CSV rows
        return 'CSV data';
    }
    
    convertToXLSX(data) {
        // Implementation for converting data to XLSX format
        // This would use a library like xlsx to create Excel files
        return Buffer.from('XLSX data');
    }
    
    shouldIncludeInStream(event, stream) {
        // Check if event should be included in the stream based on filters
        if (stream.services.includes('all') || stream.services.includes(event.service)) {
            if (stream.metrics.includes('all') || stream.metrics.includes(event.eventName)) {
                if (!stream.userId || stream.userId === event.userId) {
                    return true;
                }
            }
        }
        return false;
    }
    
    formatStreamData(event, stream) {
        // Format event data for streaming
        return {
            type: 'event',
            service: event.service,
            eventName: event.eventName,
            timestamp: event.timestamp,
            data: event.eventData,
            streamId: stream.id
        };
    }
    
    async getRealtimeData(services, metrics, userId) {
        // Get initial real-time data for the stream
        return {
            services: services,
            metrics: metrics,
            timestamp: new Date().toISOString(),
            data: {}
        };
    }
    
    /**
     * Get service status
     */
    getStatus() {
        return {
            initialized: this.isInitialized,
            redis: this.redis?.status || 'disconnected',
            metrics: this.metrics,
            realtimeStreams: this.realtimeStreams.size,
            eventBufferSize: this.eventBuffer.length
        };
    }
    
    /**
     * Graceful shutdown
     */
    async shutdown() {
        try {
            console.log('Shutting down Analytics Service...');
            
            // Stop aggregation timer
            if (this.aggregationTimer) {
                clearInterval(this.aggregationTimer);
            }
            
            // Flush remaining events
            if (this.eventBuffer.length > 0) {
                await this.flushEventBuffer();
            }
            
            // Stop all real-time streams
            for (const streamId of this.realtimeStreams.keys()) {
                await this.stopRealtimeStream(streamId);
            }
            
            // Close Redis connection
            if (this.redis) {
                await this.redis.quit();
            }
            
            this.isInitialized = false;
            console.log('Analytics Service shut down successfully');
            
        } catch (error) {
            console.error('Analytics Service shutdown error:', error);
            throw error;
        }
    }
}

module.exports = AnalyticsService;
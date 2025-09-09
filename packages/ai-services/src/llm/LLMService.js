/**
 * LLM Service
 * Handles interactions with various Language Learning Models
 */

const OpenAI = require('openai');
const Anthropic = require('@anthropic-ai/sdk');
const { GoogleGenerativeAI } = require('@google/generative-ai');
const { encode } = require('gpt-3-encoder');
const EventEmitter = require('events');
const crypto = require('crypto');

class LLMService extends EventEmitter {
    constructor(options = {}) {
        super();
        
        this.providers = options.providers || {};
        this.defaultProvider = options.defaultProvider || 'openai';
        this.redis = options.redis;
        this.logger = options.logger || console;
        
        this.clients = {};
        this.metrics = {
            requests: 0,
            tokens: 0,
            errors: 0,
            costs: 0
        };
        
        this.rateLimits = new Map();
        this.isInitialized = false;
    }
    
    async initialize() {
        try {
            this.logger.info('Initializing LLM Service...');
            
            // Initialize OpenAI
            if (this.providers.openai?.apiKey) {
                this.clients.openai = new OpenAI({
                    apiKey: this.providers.openai.apiKey,
                    organization: this.providers.openai.organization,
                    baseURL: this.providers.openai.baseURL,
                    timeout: this.providers.openai.timeout || 60000,
                    maxRetries: this.providers.openai.retries || 3
                });
                this.logger.info('OpenAI client initialized');
            }
            
            // Initialize Anthropic
            if (this.providers.anthropic?.apiKey) {
                this.clients.anthropic = new Anthropic({
                    apiKey: this.providers.anthropic.apiKey,
                    baseURL: this.providers.anthropic.baseURL,
                    timeout: this.providers.anthropic.timeout || 60000,
                    maxRetries: this.providers.anthropic.retries || 3
                });
                this.logger.info('Anthropic client initialized');
            }
            
            // Initialize Google AI
            if (this.providers.google?.apiKey) {
                this.clients.google = new GoogleGenerativeAI(this.providers.google.apiKey);
                this.logger.info('Google AI client initialized');
            }
            
            this.isInitialized = true;
            this.logger.info('LLM Service initialized successfully');
            
        } catch (error) {
            this.logger.error('Failed to initialize LLM Service:', error);
            throw error;
        }
    }
    
    async generateResponse(options = {}) {
        const {
            provider = this.defaultProvider,
            model,
            messages,
            prompt,
            systemPrompt,
            temperature = 0.7,
            maxTokens = 1000,
            topP = 1,
            frequencyPenalty = 0,
            presencePenalty = 0,
            stream = false,
            userId,
            conversationId,
            metadata = {}
        } = options;
        
        try {
            // Validate inputs
            this.validateGenerationRequest(options);
            
            // Check rate limits
            await this.checkRateLimit(provider, userId);
            
            // Prepare messages
            const formattedMessages = this.formatMessages(messages, prompt, systemPrompt);
            
            // Check cache
            const cacheKey = this.generateCacheKey(provider, model, formattedMessages, {
                temperature, maxTokens, topP, frequencyPenalty, presencePenalty
            });
            
            if (this.providers[provider]?.caching?.enabled) {
                const cached = await this.getFromCache(cacheKey);
                if (cached) {
                    this.logger.info('Returning cached response', { provider, model, userId });
                    return cached;
                }
            }
            
            // Generate response
            const startTime = Date.now();
            let response;
            
            switch (provider) {
                case 'openai':
                    response = await this.generateOpenAIResponse({
                        model: model || this.providers.openai.defaultModel,
                        messages: formattedMessages,
                        temperature,
                        maxTokens,
                        topP,
                        frequencyPenalty,
                        presencePenalty,
                        stream
                    });
                    break;
                    
                case 'anthropic':
                    response = await this.generateAnthropicResponse({
                        model: model || this.providers.anthropic.defaultModel,
                        messages: formattedMessages,
                        temperature,
                        maxTokens,
                        topP,
                        stream
                    });
                    break;
                    
                case 'google':
                    response = await this.generateGoogleResponse({
                        model: model || this.providers.google.defaultModel,
                        messages: formattedMessages,
                        temperature,
                        maxTokens,
                        topP,
                        stream
                    });
                    break;
                    
                default:
                    throw new Error(`Unsupported provider: ${provider}`);
            }
            
            const endTime = Date.now();
            const duration = endTime - startTime;
            
            // Calculate costs
            const cost = this.calculateCost(provider, model, response.usage);
            
            // Update metrics
            this.updateMetrics({
                provider,
                model,
                tokens: response.usage,
                cost,
                duration,
                userId
            });
            
            // Cache response
            if (this.providers[provider]?.caching?.enabled && !stream) {
                await this.saveToCache(cacheKey, response, this.providers[provider].caching.ttl);
            }
            
            // Log request
            this.logger.info('LLM response generated', {
                provider,
                model,
                userId,
                conversationId,
                duration,
                tokens: response.usage,
                cost
            });
            
            // Emit event
            this.emit('response_generated', {
                provider,
                model,
                userId,
                conversationId,
                duration,
                tokens: response.usage,
                cost,
                metadata
            });
            
            return {
                ...response,
                provider,
                model,
                duration,
                cost,
                timestamp: new Date().toISOString()
            };
            
        } catch (error) {
            this.metrics.errors++;
            this.logger.error('LLM generation failed:', {
                error: error.message,
                provider,
                model,
                userId,
                conversationId
            });
            
            this.emit('generation_error', {
                error,
                provider,
                model,
                userId,
                conversationId,
                metadata
            });
            
            throw error;
        }
    }
    
    async generateOpenAIResponse(options) {
        const { model, messages, temperature, maxTokens, topP, frequencyPenalty, presencePenalty, stream } = options;
        
        const response = await this.clients.openai.chat.completions.create({
            model,
            messages,
            temperature,
            max_tokens: maxTokens,
            top_p: topP,
            frequency_penalty: frequencyPenalty,
            presence_penalty: presencePenalty,
            stream
        });
        
        if (stream) {
            return {
                stream: response,
                usage: null // Usage will be calculated from stream
            };
        }
        
        return {
            content: response.choices[0].message.content,
            finishReason: response.choices[0].finish_reason,
            usage: {
                promptTokens: response.usage.prompt_tokens,
                completionTokens: response.usage.completion_tokens,
                totalTokens: response.usage.total_tokens
            },
            model: response.model,
            id: response.id
        };
    }
    
    async generateAnthropicResponse(options) {
        const { model, messages, temperature, maxTokens, topP, stream } = options;
        
        // Convert messages format for Anthropic
        const systemMessage = messages.find(m => m.role === 'system');
        const userMessages = messages.filter(m => m.role !== 'system');
        
        const response = await this.clients.anthropic.messages.create({
            model,
            messages: userMessages,
            system: systemMessage?.content,
            temperature,
            max_tokens: maxTokens,
            top_p: topP,
            stream
        });
        
        if (stream) {
            return {
                stream: response,
                usage: null
            };
        }
        
        return {
            content: response.content[0].text,
            finishReason: response.stop_reason,
            usage: {
                promptTokens: response.usage.input_tokens,
                completionTokens: response.usage.output_tokens,
                totalTokens: response.usage.input_tokens + response.usage.output_tokens
            },
            model: response.model,
            id: response.id
        };
    }
    
    async generateGoogleResponse(options) {
        const { model, messages, temperature, maxTokens, topP, stream } = options;
        
        const genModel = this.clients.google.getGenerativeModel({ model });
        
        // Convert messages to Google format
        const prompt = messages.map(m => `${m.role}: ${m.content}`).join('\n');
        
        const result = await genModel.generateContent({
            contents: [{ parts: [{ text: prompt }] }],
            generationConfig: {
                temperature,
                maxOutputTokens: maxTokens,
                topP
            }
        });
        
        const response = await result.response;
        const text = response.text();
        
        // Estimate token usage (Google doesn't provide exact counts)
        const promptTokens = this.estimateTokens(prompt);
        const completionTokens = this.estimateTokens(text);
        
        return {
            content: text,
            finishReason: response.candidates[0].finishReason,
            usage: {
                promptTokens,
                completionTokens,
                totalTokens: promptTokens + completionTokens
            },
            model,
            id: crypto.randomUUID()
        };
    }
    
    formatMessages(messages, prompt, systemPrompt) {
        if (messages && Array.isArray(messages)) {
            return messages;
        }
        
        const formatted = [];
        
        if (systemPrompt) {
            formatted.push({
                role: 'system',
                content: systemPrompt
            });
        }
        
        if (prompt) {
            formatted.push({
                role: 'user',
                content: prompt
            });
        }
        
        return formatted;
    }
    
    validateGenerationRequest(options) {
        const { provider, messages, prompt } = options;
        
        if (!provider || !this.clients[provider]) {
            throw new Error(`Provider '${provider}' is not available`);
        }
        
        if (!messages && !prompt) {
            throw new Error('Either messages or prompt must be provided');
        }
        
        if (messages && !Array.isArray(messages)) {
            throw new Error('Messages must be an array');
        }
    }
    
    async checkRateLimit(provider, userId) {
        if (!userId) return;
        
        const key = `${provider}:${userId}`;
        const now = Date.now();
        const windowMs = 60000; // 1 minute
        const limit = this.providers[provider]?.rateLimiting?.requestsPerMinute || 60;
        
        if (!this.rateLimits.has(key)) {
            this.rateLimits.set(key, { count: 0, resetTime: now + windowMs });
        }
        
        const rateLimit = this.rateLimits.get(key);
        
        if (now > rateLimit.resetTime) {
            rateLimit.count = 0;
            rateLimit.resetTime = now + windowMs;
        }
        
        if (rateLimit.count >= limit) {
            throw new Error(`Rate limit exceeded for provider ${provider}`);
        }
        
        rateLimit.count++;
    }
    
    generateCacheKey(provider, model, messages, params) {
        const content = JSON.stringify({ provider, model, messages, params });
        return crypto.createHash('sha256').update(content).digest('hex');
    }
    
    async getFromCache(key) {
        if (!this.redis) return null;
        
        try {
            const cached = await this.redis.get(`llm:cache:${key}`);
            return cached ? JSON.parse(cached) : null;
        } catch (error) {
            this.logger.warn('Cache get error:', error);
            return null;
        }
    }
    
    async saveToCache(key, data, ttl) {
        if (!this.redis) return;
        
        try {
            await this.redis.setex(`llm:cache:${key}`, ttl, JSON.stringify(data));
        } catch (error) {
            this.logger.warn('Cache save error:', error);
        }
    }
    
    calculateCost(provider, model, usage) {
        const providerConfig = this.providers[provider];
        const modelConfig = providerConfig?.models?.[model];
        
        if (!modelConfig?.costPer1kTokens) {
            return 0;
        }
        
        const inputCost = (usage.promptTokens / 1000) * modelConfig.costPer1kTokens.input;
        const outputCost = (usage.completionTokens / 1000) * modelConfig.costPer1kTokens.output;
        
        return inputCost + outputCost;
    }
    
    updateMetrics(data) {
        this.metrics.requests++;
        this.metrics.tokens += data.tokens.totalTokens;
        this.metrics.costs += data.cost;
        
        // Store metrics in Redis for persistence
        if (this.redis) {
            this.redis.hincrby('llm:metrics', 'requests', 1);
            this.redis.hincrby('llm:metrics', 'tokens', data.tokens.totalTokens);
            this.redis.hincrbyfloat('llm:metrics', 'costs', data.cost);
        }
    }
    
    estimateTokens(text) {
        // Simple token estimation - replace with actual tokenizer if needed
        try {
            return encode(text).length;
        } catch {
            // Fallback estimation
            return Math.ceil(text.length / 4);
        }
    }
    
    async getMetrics() {
        return {
            ...this.metrics,
            providers: Object.keys(this.clients),
            uptime: process.uptime(),
            timestamp: new Date().toISOString()
        };
    }
    
    async getProviderStatus() {
        const status = {};
        
        for (const [provider, client] of Object.entries(this.clients)) {
            try {
                // Simple health check - try to make a minimal request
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
        const testMessage = [{ role: 'user', content: 'Hello' }];
        
        switch (provider) {
            case 'openai':
                await this.clients.openai.chat.completions.create({
                    model: 'gpt-3.5-turbo',
                    messages: testMessage,
                    max_tokens: 1
                });
                break;
                
            case 'anthropic':
                await this.clients.anthropic.messages.create({
                    model: 'claude-3-haiku-20240307',
                    messages: testMessage,
                    max_tokens: 1
                });
                break;
                
            case 'google':
                const model = this.clients.google.getGenerativeModel({ model: 'gemini-pro' });
                await model.generateContent('Hello');
                break;
                
            default:
                throw new Error(`Unknown provider: ${provider}`);
        }
    }
    
    isHealthy() {
        return this.isInitialized && Object.keys(this.clients).length > 0;
    }
    
    async close() {
        this.logger.info('Closing LLM Service...');
        
        // Clear rate limits
        this.rateLimits.clear();
        
        // Close clients if needed
        this.clients = {};
        
        this.isInitialized = false;
        this.logger.info('LLM Service closed');
    }
}

module.exports = LLMService;
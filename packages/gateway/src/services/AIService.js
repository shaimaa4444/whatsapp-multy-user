/**
 * AI Service
 * Handles AI operations for WhatsApp Gateway
 */

const axios = require('axios');
const logger = require('../utils/logger');
const config = require('../../config/config');

class AIService {
    constructor() {
        this.aiServicesUrl = config.ai.servicesUrl || 'http://localhost:8001';
        this.apiKey = config.ai.apiKey;
        this.enabled = config.ai.enabled || false;
        this.defaultModel = config.ai.defaultModel || 'gpt-3.5-turbo';
        this.maxTokens = config.ai.maxTokens || 1000;
        this.temperature = config.ai.temperature || 0.7;
        
        // Context management
        this.conversations = new Map(); // userId -> conversation history
        this.maxContextLength = 10; // Maximum messages to keep in context
        
        logger.info('AI Service initialized', {
            enabled: this.enabled,
            servicesUrl: this.aiServicesUrl
        });
    }

    /**
     * Process incoming message with AI
     */
    async processMessage(userId, message, context = {}) {
        try {
            if (!this.enabled) {
                return null;
            }

            const { from, messageType = 'text' } = context;
            
            // Get or create conversation context
            const conversationKey = `${userId}_${from}`;
            let conversation = this.conversations.get(conversationKey) || {
                messages: [],
                lastActivity: new Date(),
                settings: {
                    autoReply: true,
                    language: 'ar',
                    personality: 'helpful'
                }
            };

            // Add user message to conversation
            conversation.messages.push({
                role: 'user',
                content: message,
                timestamp: new Date(),
                type: messageType
            });

            // Trim conversation if too long
            if (conversation.messages.length > this.maxContextLength) {
                conversation.messages = conversation.messages.slice(-this.maxContextLength);
            }

            // Check if should reply
            const shouldReply = await this.shouldReply(message, conversation);
            
            if (!shouldReply) {
                this.conversations.set(conversationKey, conversation);
                return { shouldReply: false };
            }

            // Generate AI response
            const response = await this.generateResponse(message, conversation, context);
            
            if (response) {
                // Add AI response to conversation
                conversation.messages.push({
                    role: 'assistant',
                    content: response,
                    timestamp: new Date(),
                    type: 'text'
                });
                
                conversation.lastActivity = new Date();
                this.conversations.set(conversationKey, conversation);
                
                return {
                    shouldReply: true,
                    response,
                    conversationId: conversationKey
                };
            }

            return { shouldReply: false };

        } catch (error) {
            logger.error(`Error processing message with AI for user ${userId}:`, error);
            return { shouldReply: false, error: error.message };
        }
    }

    /**
     * Determine if AI should reply to message
     */
    async shouldReply(message, conversation) {
        try {
            // Simple rules for now - can be enhanced with ML
            const lowerMessage = message.toLowerCase();
            
            // Always reply to questions
            if (lowerMessage.includes('?') || lowerMessage.includes('؟')) {
                return true;
            }
            
            // Reply to greetings
            const greetings = ['مرحبا', 'السلام عليكم', 'أهلا', 'hello', 'hi', 'hey'];
            if (greetings.some(greeting => lowerMessage.includes(greeting))) {
                return true;
            }
            
            // Reply to help requests
            const helpKeywords = ['مساعدة', 'help', 'ساعدني', 'كيف'];
            if (helpKeywords.some(keyword => lowerMessage.includes(keyword))) {
                return true;
            }
            
            // Reply if conversation is active (recent messages)
            const lastActivity = conversation.lastActivity;
            const timeSinceLastActivity = Date.now() - lastActivity.getTime();
            const activeThreshold = 5 * 60 * 1000; // 5 minutes
            
            if (timeSinceLastActivity < activeThreshold) {
                return true;
            }
            
            return false;
            
        } catch (error) {
            logger.error('Error determining if should reply:', error);
            return false;
        }
    }

    /**
     * Generate AI response
     */
    async generateResponse(message, conversation, context) {
        try {
            // Prepare messages for AI
            const messages = [
                {
                    role: 'system',
                    content: this.getSystemPrompt(conversation.settings)
                },
                ...conversation.messages.slice(-5).map(msg => ({
                    role: msg.role,
                    content: msg.content
                }))
            ];

            // Call AI Services
            const response = await this.callAIServices('/api/llm/chat/completions', {
                model: this.defaultModel,
                messages,
                max_tokens: this.maxTokens,
                temperature: this.temperature,
                stream: false
            });

            if (response.data && response.data.choices && response.data.choices[0]) {
                return response.data.choices[0].message.content;
            }

            return null;

        } catch (error) {
            logger.error('Error generating AI response:', error);
            
            // Fallback responses
            return this.getFallbackResponse(message);
        }
    }

    /**
     * Get system prompt based on settings
     */
    getSystemPrompt(settings) {
        const { language = 'ar', personality = 'helpful' } = settings;
        
        let prompt = '';
        
        if (language === 'ar') {
            prompt = `أنت مساعد ذكي ومفيد في تطبيق واتساب. `;
            
            switch (personality) {
                case 'friendly':
                    prompt += `كن ودودًا ومرحًا في ردودك. استخدم الرموز التعبيرية بشكل مناسب.`;
                    break;
                case 'professional':
                    prompt += `كن مهنيًا ومباشرًا في ردودك. قدم معلومات دقيقة ومفيدة.`;
                    break;
                case 'casual':
                    prompt += `كن غير رسمي ومريح في ردودك. تحدث كصديق.`;
                    break;
                default:
                    prompt += `كن مفيدًا ومتعاونًا. اجب على الأسئلة بوضوح ودقة.`;
            }
            
            prompt += ` اجب باللغة العربية. اجعل ردودك قصيرة ومفيدة ومناسبة لمحادثة واتساب.`;
        } else {
            prompt = `You are a helpful AI assistant in a WhatsApp application. `;
            
            switch (personality) {
                case 'friendly':
                    prompt += `Be friendly and cheerful in your responses. Use emojis appropriately.`;
                    break;
                case 'professional':
                    prompt += `Be professional and direct in your responses. Provide accurate and useful information.`;
                    break;
                case 'casual':
                    prompt += `Be casual and relaxed in your responses. Talk like a friend.`;
                    break;
                default:
                    prompt += `Be helpful and cooperative. Answer questions clearly and accurately.`;
            }
            
            prompt += ` Respond in English. Keep your responses short, helpful, and appropriate for WhatsApp conversation.`;
        }
        
        return prompt;
    }

    /**
     * Get fallback response when AI fails
     */
    getFallbackResponse(message) {
        const fallbacks = [
            'عذرًا، لم أتمكن من فهم رسالتك. هل يمكنك إعادة صياغتها؟',
            'أعتذر، أواجه مشكلة تقنية حاليًا. حاول مرة أخرى لاحقًا.',
            'لم أتمكن من معالجة طلبك الآن. هل يمكنك المحاولة مرة أخرى؟'
        ];
        
        return fallbacks[Math.floor(Math.random() * fallbacks.length)];
    }

    /**
     * Call AI Services API
     */
    async callAIServices(endpoint, data) {
        try {
            const response = await axios.post(`${this.aiServicesUrl}${endpoint}`, data, {
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${this.apiKey}`,
                    'X-API-Key': this.apiKey
                },
                timeout: 30000 // 30 seconds
            });
            
            return response;
            
        } catch (error) {
            if (error.response) {
                logger.error('AI Services API error:', {
                    status: error.response.status,
                    data: error.response.data
                });
            } else {
                logger.error('AI Services connection error:', error.message);
            }
            throw error;
        }
    }

    /**
     * Analyze message sentiment
     */
    async analyzeSentiment(message) {
        try {
            const response = await this.callAIServices('/api/processor/text/sentiment', {
                text: message,
                language: 'auto'
            });
            
            return response.data;
            
        } catch (error) {
            logger.error('Error analyzing sentiment:', error);
            return null;
        }
    }

    /**
     * Extract entities from message
     */
    async extractEntities(message) {
        try {
            const response = await this.callAIServices('/api/processor/text/entities', {
                text: message,
                language: 'auto'
            });
            
            return response.data;
            
        } catch (error) {
            logger.error('Error extracting entities:', error);
            return null;
        }
    }

    /**
     * Translate message
     */
    async translateMessage(message, targetLanguage = 'en') {
        try {
            const response = await this.callAIServices('/api/processor/text/translate', {
                text: message,
                target_language: targetLanguage,
                source_language: 'auto'
            });
            
            return response.data;
            
        } catch (error) {
            logger.error('Error translating message:', error);
            return null;
        }
    }

    /**
     * Summarize conversation
     */
    async summarizeConversation(userId, chatId, messageCount = 50) {
        try {
            // This would typically get messages from database
            // For now, return a placeholder
            const response = await this.callAIServices('/api/processor/text/summarize', {
                text: 'Conversation summary placeholder',
                max_length: 200,
                language: 'ar'
            });
            
            return response.data;
            
        } catch (error) {
            logger.error('Error summarizing conversation:', error);
            return null;
        }
    }

    /**
     * Moderate content
     */
    async moderateContent(message) {
        try {
            const response = await this.callAIServices('/api/processor/ai/moderate', {
                text: message,
                categories: ['hate', 'harassment', 'violence', 'sexual', 'spam']
            });
            
            return response.data;
            
        } catch (error) {
            logger.error('Error moderating content:', error);
            return null;
        }
    }

    /**
     * Process image with AI
     */
    async processImage(imageBuffer, prompt = 'Describe this image') {
        try {
            // Convert buffer to base64
            const base64Image = imageBuffer.toString('base64');
            
            const response = await this.callAIServices('/api/llm/vision', {
                model: 'gpt-4-vision-preview',
                messages: [
                    {
                        role: 'user',
                        content: [
                            { type: 'text', text: prompt },
                            {
                                type: 'image_url',
                                image_url: {
                                    url: `data:image/jpeg;base64,${base64Image}`
                                }
                            }
                        ]
                    }
                ],
                max_tokens: 500
            });
            
            return response.data;
            
        } catch (error) {
            logger.error('Error processing image with AI:', error);
            return null;
        }
    }

    /**
     * Transcribe audio
     */
    async transcribeAudio(audioBuffer, language = 'ar') {
        try {
            // Create form data for audio upload
            const FormData = require('form-data');
            const form = new FormData();
            form.append('audio', audioBuffer, {
                filename: 'audio.ogg',
                contentType: 'audio/ogg'
            });
            form.append('language', language);
            
            const response = await axios.post(
                `${this.aiServicesUrl}/api/llm/audio/transcriptions`,
                form,
                {
                    headers: {
                        ...form.getHeaders(),
                        'Authorization': `Bearer ${this.apiKey}`,
                        'X-API-Key': this.apiKey
                    },
                    timeout: 60000 // 60 seconds for audio processing
                }
            );
            
            return response.data;
            
        } catch (error) {
            logger.error('Error transcribing audio:', error);
            return null;
        }
    }

    /**
     * Get conversation settings
     */
    getConversationSettings(userId, chatId) {
        const conversationKey = `${userId}_${chatId}`;
        const conversation = this.conversations.get(conversationKey);
        return conversation ? conversation.settings : null;
    }

    /**
     * Update conversation settings
     */
    updateConversationSettings(userId, chatId, settings) {
        const conversationKey = `${userId}_${chatId}`;
        let conversation = this.conversations.get(conversationKey) || {
            messages: [],
            lastActivity: new Date(),
            settings: {}
        };
        
        conversation.settings = { ...conversation.settings, ...settings };
        this.conversations.set(conversationKey, conversation);
        
        return conversation.settings;
    }

    /**
     * Clear conversation history
     */
    clearConversation(userId, chatId) {
        const conversationKey = `${userId}_${chatId}`;
        this.conversations.delete(conversationKey);
    }

    /**
     * Get AI usage statistics
     */
    async getUsageStats(userId, period = '24h') {
        try {
            const response = await this.callAIServices('/api/analytics/usage', {
                user_id: userId,
                period,
                service: 'whatsapp_gateway'
            });
            
            return response.data;
            
        } catch (error) {
            logger.error('Error getting AI usage stats:', error);
            return null;
        }
    }

    /**
     * Health check for AI services
     */
    async healthCheck() {
        try {
            const response = await axios.get(`${this.aiServicesUrl}/api/health`, {
                timeout: 5000
            });
            
            return {
                status: 'healthy',
                response: response.data
            };
            
        } catch (error) {
            logger.error('AI Services health check failed:', error);
            return {
                status: 'unhealthy',
                error: error.message
            };
        }
    }

    /**
     * Cleanup old conversations
     */
    cleanupOldConversations() {
        const now = Date.now();
        const maxAge = 24 * 60 * 60 * 1000; // 24 hours
        
        for (const [key, conversation] of this.conversations.entries()) {
            const age = now - conversation.lastActivity.getTime();
            if (age > maxAge) {
                this.conversations.delete(key);
            }
        }
        
        logger.info(`Cleaned up old conversations. Active conversations: ${this.conversations.size}`);
    }

    /**
     * Shutdown AI service
     */
    async shutdown() {
        logger.info('Shutting down AI Service...');
        this.conversations.clear();
        logger.info('AI Service shutdown complete');
    }
}

module.exports = AIService;
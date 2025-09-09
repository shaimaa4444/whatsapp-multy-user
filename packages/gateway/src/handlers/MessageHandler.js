/**
 * Message Handler
 * Handles incoming and outgoing WhatsApp messages
 */

const axios = require('axios');
const logger = require('../utils/logger');
const config = require('../../config/config');

class MessageHandler {
    constructor(whatsappService) {
        this.whatsappService = whatsappService;
        this.io = whatsappService.io;
    }

    async handleIncomingMessages(userId, messageUpdate) {
        try {
            const { messages, type } = messageUpdate;
            
            if (type !== 'notify') return;

            for (const message of messages) {
                await this.processIncomingMessage(userId, message);
            }
        } catch (error) {
            logger.error(`Error handling incoming messages for user ${userId}:`, error);
        }
    }

    async processIncomingMessage(userId, message) {
        try {
            // Skip if message is from the user themselves
            if (message.key.fromMe) return;

            // Extract message data
            const messageData = this.extractMessageData(message);
            
            if (!messageData) {
                logger.warn(`Unsupported message type received for user ${userId}`);
                return;
            }

            // Add metadata
            messageData.userId = userId;
            messageData.messageId = message.key.id;
            messageData.timestamp = new Date(message.messageTimestamp * 1000).toISOString();
            messageData.from = message.key.remoteJid;
            messageData.fromMe = message.key.fromMe;
            messageData.isGroup = message.key.remoteJid.endsWith('@g.us');

            // Get sender info
            if (messageData.isGroup && message.key.participant) {
                messageData.participant = message.key.participant;
            }

            // Extract contact info
            messageData.contact = await this.extractContactInfo(userId, messageData.from, messageData.participant);

            logger.info(`Incoming message for user ${userId}:`, {
                from: messageData.from,
                type: messageData.type,
                messageId: messageData.messageId
            });

            // Emit to user's room
            this.io.to(`user-${userId}`).emit('message-received', messageData);

            // Send to backend API for processing
            await this.sendToBackend(messageData);

            // Auto-respond if enabled
            await this.handleAutoResponse(userId, messageData);

        } catch (error) {
            logger.error(`Error processing incoming message for user ${userId}:`, error);
        }
    }

    extractMessageData(message) {
        const msg = message.message;
        
        if (!msg) return null;

        // Text message
        if (msg.conversation) {
            return {
                type: 'text',
                content: msg.conversation,
                text: msg.conversation
            };
        }

        // Extended text message
        if (msg.extendedTextMessage) {
            return {
                type: 'text',
                content: msg.extendedTextMessage.text,
                text: msg.extendedTextMessage.text,
                contextInfo: msg.extendedTextMessage.contextInfo
            };
        }

        // Image message
        if (msg.imageMessage) {
            return {
                type: 'image',
                content: msg.imageMessage.caption || '',
                caption: msg.imageMessage.caption || '',
                mimetype: msg.imageMessage.mimetype,
                fileLength: msg.imageMessage.fileLength,
                url: msg.imageMessage.url,
                mediaKey: msg.imageMessage.mediaKey
            };
        }

        // Video message
        if (msg.videoMessage) {
            return {
                type: 'video',
                content: msg.videoMessage.caption || '',
                caption: msg.videoMessage.caption || '',
                mimetype: msg.videoMessage.mimetype,
                fileLength: msg.videoMessage.fileLength,
                seconds: msg.videoMessage.seconds,
                url: msg.videoMessage.url,
                mediaKey: msg.videoMessage.mediaKey
            };
        }

        // Audio message
        if (msg.audioMessage) {
            return {
                type: 'audio',
                content: '',
                mimetype: msg.audioMessage.mimetype,
                fileLength: msg.audioMessage.fileLength,
                seconds: msg.audioMessage.seconds,
                ptt: msg.audioMessage.ptt || false,
                url: msg.audioMessage.url,
                mediaKey: msg.audioMessage.mediaKey
            };
        }

        // Document message
        if (msg.documentMessage) {
            return {
                type: 'document',
                content: msg.documentMessage.caption || '',
                caption: msg.documentMessage.caption || '',
                fileName: msg.documentMessage.fileName,
                mimetype: msg.documentMessage.mimetype,
                fileLength: msg.documentMessage.fileLength,
                url: msg.documentMessage.url,
                mediaKey: msg.documentMessage.mediaKey
            };
        }

        // Sticker message
        if (msg.stickerMessage) {
            return {
                type: 'sticker',
                content: '',
                mimetype: msg.stickerMessage.mimetype,
                fileLength: msg.stickerMessage.fileLength,
                url: msg.stickerMessage.url,
                mediaKey: msg.stickerMessage.mediaKey
            };
        }

        // Location message
        if (msg.locationMessage) {
            return {
                type: 'location',
                content: msg.locationMessage.name || 'Location',
                latitude: msg.locationMessage.degreesLatitude,
                longitude: msg.locationMessage.degreesLongitude,
                name: msg.locationMessage.name,
                address: msg.locationMessage.address
            };
        }

        // Contact message
        if (msg.contactMessage) {
            return {
                type: 'contact',
                content: msg.contactMessage.displayName || 'Contact',
                displayName: msg.contactMessage.displayName,
                vcard: msg.contactMessage.vcard
            };
        }

        // Contact array message
        if (msg.contactsArrayMessage) {
            return {
                type: 'contacts',
                content: `${msg.contactsArrayMessage.contacts.length} contacts`,
                contacts: msg.contactsArrayMessage.contacts
            };
        }

        // Live location message
        if (msg.liveLocationMessage) {
            return {
                type: 'live_location',
                content: 'Live location',
                latitude: msg.liveLocationMessage.degreesLatitude,
                longitude: msg.liveLocationMessage.degreesLongitude,
                accuracyInMeters: msg.liveLocationMessage.accuracyInMeters,
                speedInMps: msg.liveLocationMessage.speedInMps
            };
        }

        // Reaction message
        if (msg.reactionMessage) {
            return {
                type: 'reaction',
                content: msg.reactionMessage.text,
                emoji: msg.reactionMessage.text,
                targetMessageId: msg.reactionMessage.key.id
            };
        }

        // Poll message
        if (msg.pollCreationMessage) {
            return {
                type: 'poll',
                content: msg.pollCreationMessage.name,
                question: msg.pollCreationMessage.name,
                options: msg.pollCreationMessage.options.map(opt => opt.optionName),
                selectableOptionsCount: msg.pollCreationMessage.selectableOptionsCount
            };
        }

        // Group invite message
        if (msg.groupInviteMessage) {
            return {
                type: 'group_invite',
                content: 'Group invitation',
                groupJid: msg.groupInviteMessage.groupJid,
                inviteCode: msg.groupInviteMessage.inviteCode,
                groupName: msg.groupInviteMessage.groupName,
                caption: msg.groupInviteMessage.caption
            };
        }

        // Template message
        if (msg.templateMessage) {
            return {
                type: 'template',
                content: 'Template message',
                template: msg.templateMessage
            };
        }

        // List message
        if (msg.listMessage) {
            return {
                type: 'list',
                content: msg.listMessage.description || 'List message',
                title: msg.listMessage.title,
                description: msg.listMessage.description,
                buttonText: msg.listMessage.buttonText,
                listType: msg.listMessage.listType,
                sections: msg.listMessage.sections
            };
        }

        // Button response message
        if (msg.buttonsResponseMessage) {
            return {
                type: 'button_response',
                content: msg.buttonsResponseMessage.selectedDisplayText,
                selectedButtonId: msg.buttonsResponseMessage.selectedButtonId,
                selectedDisplayText: msg.buttonsResponseMessage.selectedDisplayText
            };
        }

        // List response message
        if (msg.listResponseMessage) {
            return {
                type: 'list_response',
                content: msg.listResponseMessage.title,
                title: msg.listResponseMessage.title,
                description: msg.listResponseMessage.description,
                singleSelectReply: msg.listResponseMessage.singleSelectReply
            };
        }

        // Unknown message type
        logger.warn('Unknown message type:', Object.keys(msg));
        return {
            type: 'unknown',
            content: 'Unsupported message type',
            raw: msg
        };
    }

    async extractContactInfo(userId, jid, participant = null) {
        try {
            const connectionData = this.whatsappService.connections.get(userId);
            if (!connectionData || !connectionData.socket) {
                return { jid, name: 'Unknown' };
            }

            const socket = connectionData.socket;
            const targetJid = participant || jid;

            // Try to get contact info
            let contactInfo = {
                jid: targetJid,
                name: 'Unknown',
                phone: targetJid.split('@')[0],
                isGroup: jid.endsWith('@g.us'),
                profilePicture: null
            };

            try {
                // Get contact name from phone book
                const contacts = await socket.getBusinessProfile(targetJid);
                if (contacts && contacts.description) {
                    contactInfo.businessDescription = contacts.description;
                }
            } catch (error) {
                // Ignore business profile errors
            }

            try {
                // Get profile picture
                const profilePicUrl = await socket.profilePictureUrl(targetJid, 'image');
                contactInfo.profilePicture = profilePicUrl;
            } catch (error) {
                // Ignore profile picture errors
            }

            // For groups, get group metadata
            if (contactInfo.isGroup) {
                try {
                    const groupMetadata = await socket.groupMetadata(jid);
                    contactInfo.name = groupMetadata.subject;
                    contactInfo.groupInfo = {
                        subject: groupMetadata.subject,
                        description: groupMetadata.desc,
                        participantsCount: groupMetadata.participants.length,
                        createdAt: new Date(groupMetadata.creation * 1000).toISOString(),
                        owner: groupMetadata.owner
                    };
                } catch (error) {
                    logger.warn(`Could not get group metadata for ${jid}:`, error.message);
                }
            }

            return contactInfo;

        } catch (error) {
            logger.error(`Error extracting contact info for ${jid}:`, error);
            return {
                jid: participant || jid,
                name: 'Unknown',
                phone: (participant || jid).split('@')[0]
            };
        }
    }

    async sendToBackend(messageData) {
        try {
            if (!config.backend.url) {
                logger.warn('Backend URL not configured, skipping message forwarding');
                return;
            }

            const backendUrl = `${config.backend.url}/api/v1/messages/incoming`;
            
            const headers = {
                'Content-Type': 'application/json'
            };

            if (config.backend.apiKey) {
                headers['Authorization'] = `Bearer ${config.backend.apiKey}`;
            }

            await axios.post(backendUrl, messageData, {
                headers,
                timeout: config.backend.timeout
            });

            logger.debug(`Message forwarded to backend for user ${messageData.userId}`);

        } catch (error) {
            logger.error('Failed to send message to backend:', error.message);
        }
    }

    async handleAutoResponse(userId, messageData) {
        try {
            // Skip auto-response for groups by default
            if (messageData.isGroup) return;

            // Skip if message is not text
            if (messageData.type !== 'text') return;

            // Get auto-response settings from backend
            const autoResponseSettings = await this.getAutoResponseSettings(userId);
            
            if (!autoResponseSettings || !autoResponseSettings.enabled) {
                return;
            }

            // Check if message matches any triggers
            const response = this.findMatchingResponse(messageData.content, autoResponseSettings.responses);
            
            if (response) {
                // Send auto-response
                await this.whatsappService.sendMessage(
                    userId,
                    messageData.from,
                    response.message,
                    'text'
                );

                logger.info(`Auto-response sent for user ${userId}`);
            }

        } catch (error) {
            logger.error(`Error handling auto-response for user ${userId}:`, error);
        }
    }

    async getAutoResponseSettings(userId) {
        try {
            if (!config.backend.url) return null;

            const backendUrl = `${config.backend.url}/api/v1/users/${userId}/auto-response`;
            
            const headers = {};
            if (config.backend.apiKey) {
                headers['Authorization'] = `Bearer ${config.backend.apiKey}`;
            }

            const response = await axios.get(backendUrl, {
                headers,
                timeout: config.backend.timeout
            });

            return response.data;

        } catch (error) {
            logger.error(`Failed to get auto-response settings for user ${userId}:`, error.message);
            return null;
        }
    }

    findMatchingResponse(message, responses) {
        if (!responses || !Array.isArray(responses)) return null;

        const lowerMessage = message.toLowerCase();

        for (const response of responses) {
            if (!response.triggers || !Array.isArray(response.triggers)) continue;

            for (const trigger of response.triggers) {
                if (typeof trigger === 'string') {
                    if (lowerMessage.includes(trigger.toLowerCase())) {
                        return response;
                    }
                } else if (trigger.type === 'regex') {
                    try {
                        const regex = new RegExp(trigger.pattern, 'i');
                        if (regex.test(message)) {
                            return response;
                        }
                    } catch (error) {
                        logger.warn('Invalid regex pattern:', trigger.pattern);
                    }
                }
            }
        }

        return null;
    }

    async handleMessageUpdates(userId, messageUpdates) {
        try {
            for (const update of messageUpdates) {
                const updateData = {
                    userId,
                    messageId: update.key.id,
                    from: update.key.remoteJid,
                    fromMe: update.key.fromMe,
                    update: {
                        status: update.update?.status,
                        readByMe: update.update?.readByMe,
                        starred: update.update?.starred,
                        reactions: update.update?.reactions
                    },
                    timestamp: new Date().toISOString()
                };

                // Emit message update to user's room
                this.io.to(`user-${userId}`).emit('message-update', updateData);

                logger.debug(`Message update for user ${userId}:`, updateData);
            }
        } catch (error) {
            logger.error(`Error handling message updates for user ${userId}:`, error);
        }
    }
}

module.exports = MessageHandler;
'use client';

import React, { useState } from 'react';
import { Card, CardContent } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Search,
  MoreVertical,
  Phone,
  Video,
  Paperclip,
  Smile,
  Send,
  Check,
  CheckCheck,
  Clock,
  Star,
  Archive,
  Trash2
} from 'lucide-react';
import { cn } from '@/lib/utils';

const conversations = [
  {
    id: '1',
    contact: {
      name: 'Ahmed Hassan',
      phone: '+201234567890',
      avatar: 'AH',
      status: 'online'
    },
    lastMessage: {
      text: 'Thank you for the quick response! The issue has been resolved.',
      time: '2:30 PM',
      sender: 'contact',
      status: 'read'
    },
    unread: 0,
    pinned: true
  },
  {
    id: '2',
    contact: {
      name: 'Sarah Johnson',
      phone: '+1234567890',
      avatar: 'SJ',
      status: 'offline'
    },
    lastMessage: {
      text: 'Can you help me with my order? I need to change the delivery address.',
      time: '1:45 PM',
      sender: 'contact',
      status: 'delivered'
    },
    unread: 2,
    pinned: false
  },
  {
    id: '3',
    contact: {
      name: 'Mohamed Ali',
      phone: '+201987654321',
      avatar: 'MA',
      status: 'online'
    },
    lastMessage: {
      text: 'Perfect! That solved my issue completely.',
      time: '12:20 PM',
      sender: 'contact',
      status: 'read'
    },
    unread: 0,
    pinned: false
  },
  {
    id: '4',
    contact: {
      name: 'Lisa Chen',
      phone: '+8612345678',
      avatar: 'LC',
      status: 'away'
    },
    lastMessage: {
      text: 'I need more information about your premium plans.',
      time: '11:30 AM',
      sender: 'contact',
      status: 'sent'
    },
    unread: 1,
    pinned: false
  },
  {
    id: '5',
    contact: {
      name: 'Omar Khaled',
      phone: '+201555666777',
      avatar: 'OK',
      status: 'offline'
    },
    lastMessage: {
      text: 'When will my order be delivered? It\'s been 3 days.',
      time: '10:15 AM',
      sender: 'contact',
      status: 'delivered'
    },
    unread: 3,
    pinned: false
  }
];

const currentMessages = [
  {
    id: '1',
    text: 'Hello! I have a question about my recent order.',
    sender: 'contact',
    time: '2:25 PM',
    status: 'read'
  },
  {
    id: '2',
    text: 'Hi Ahmed! I\'d be happy to help you with your order. Could you please provide your order number?',
    sender: 'agent',
    time: '2:26 PM',
    status: 'read'
  },
  {
    id: '3',
    text: 'Sure, it\'s #ORD-12345',
    sender: 'contact',
    time: '2:27 PM',
    status: 'read'
  },
  {
    id: '4',
    text: 'Thank you! I can see your order here. It\'s currently being processed and will be shipped within 24 hours. You\'ll receive a tracking number via email.',
    sender: 'agent',
    time: '2:28 PM',
    status: 'read'
  },
  {
    id: '5',
    text: 'Thank you for the quick response! The issue has been resolved.',
    sender: 'contact',
    time: '2:30 PM',
    status: 'read'
  }
];

function getStatusIcon(status: string) {
  switch (status) {
    case 'sent':
      return <Check className="h-4 w-4 text-gray-400" />;
    case 'delivered':
      return <CheckCheck className="h-4 w-4 text-gray-400" />;
    case 'read':
      return <CheckCheck className="h-4 w-4 text-blue-500" />;
    default:
      return <Clock className="h-4 w-4 text-gray-400" />;
  }
}

function getStatusColor(status: string) {
  switch (status) {
    case 'online':
      return 'bg-green-500';
    case 'away':
      return 'bg-yellow-500';
    case 'offline':
      return 'bg-gray-400';
    default:
      return 'bg-gray-400';
  }
}

export default function ConversationsPage() {
  const [selectedConversation, setSelectedConversation] = useState(conversations[0]);
  const [newMessage, setNewMessage] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  const filteredConversations = conversations.filter(conv =>
    conv.contact.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    conv.lastMessage.text.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleSendMessage = () => {
    if (newMessage.trim()) {
      // Here you would typically send the message to your backend
      console.log('Sending message:', newMessage);
      setNewMessage('');
    }
  };

  return (
    <div className="flex h-[calc(100vh-4rem)] bg-gray-50">
      {/* Conversations List */}
      <div className="w-1/3 border-r border-gray-200 bg-white">
        {/* Search */}
        <div className="border-b border-gray-200 p-4">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <Input
              type="text"
              placeholder="Search conversations..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10"
            />
          </div>
        </div>

        {/* Conversations */}
        <div className="overflow-y-auto">
          {filteredConversations.map((conversation) => (
            <div
              key={conversation.id}
              onClick={() => setSelectedConversation(conversation)}
              className={cn(
                'flex cursor-pointer items-center space-x-3 border-b border-gray-100 p-4 hover:bg-gray-50',
                selectedConversation.id === conversation.id && 'bg-blue-50'
              )}
            >
              {/* Avatar */}
              <div className="relative">
                <div className="flex h-12 w-12 items-center justify-center rounded-full bg-whatsapp-green text-white font-medium">
                  {conversation.contact.avatar}
                </div>
                <div className={cn(
                  'absolute bottom-0 right-0 h-3 w-3 rounded-full border-2 border-white',
                  getStatusColor(conversation.contact.status)
                )} />
              </div>

              {/* Content */}
              <div className="flex-1 min-w-0">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <h3 className="font-medium text-gray-900 truncate">
                      {conversation.contact.name}
                    </h3>
                    {conversation.pinned && (
                      <Star className="h-4 w-4 text-yellow-500 fill-current" />
                    )}
                  </div>
                  <div className="flex items-center space-x-1">
                    <span className="text-xs text-gray-500">
                      {conversation.lastMessage.time}
                    </span>
                    {conversation.lastMessage.sender === 'agent' && (
                      getStatusIcon(conversation.lastMessage.status)
                    )}
                  </div>
                </div>
                <div className="flex items-center justify-between mt-1">
                  <p className="text-sm text-gray-600 truncate">
                    {conversation.lastMessage.text}
                  </p>
                  {conversation.unread > 0 && (
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-whatsapp-green text-xs text-white">
                      {conversation.unread}
                    </span>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 flex flex-col bg-white">
        {selectedConversation ? (
          <>
            {/* Chat Header */}
            <div className="flex items-center justify-between border-b border-gray-200 p-4">
              <div className="flex items-center space-x-3">
                <div className="relative">
                  <div className="flex h-10 w-10 items-center justify-center rounded-full bg-whatsapp-green text-white font-medium">
                    {selectedConversation.contact.avatar}
                  </div>
                  <div className={cn(
                    'absolute bottom-0 right-0 h-3 w-3 rounded-full border-2 border-white',
                    getStatusColor(selectedConversation.contact.status)
                  )} />
                </div>
                <div>
                  <h2 className="font-medium text-gray-900">
                    {selectedConversation.contact.name}
                  </h2>
                  <p className="text-sm text-gray-500">
                    {selectedConversation.contact.status}
                  </p>
                </div>
              </div>
              <div className="flex items-center space-x-2">
                <Button variant="ghost" size="sm">
                  <Phone className="h-4 w-4" />
                </Button>
                <Button variant="ghost" size="sm">
                  <Video className="h-4 w-4" />
                </Button>
                <Button variant="ghost" size="sm">
                  <MoreVertical className="h-4 w-4" />
                </Button>
              </div>
            </div>

            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-4 space-y-4">
              {currentMessages.map((message) => (
                <div
                  key={message.id}
                  className={cn(
                    'flex',
                    message.sender === 'agent' ? 'justify-end' : 'justify-start'
                  )}
                >
                  <div
                    className={cn(
                      'max-w-xs lg:max-w-md px-4 py-2 rounded-lg',
                      message.sender === 'agent'
                        ? 'bg-whatsapp-green text-white'
                        : 'bg-gray-100 text-gray-900'
                    )}
                  >
                    <p className="text-sm">{message.text}</p>
                    <div className="flex items-center justify-end mt-1 space-x-1">
                      <span className={cn(
                        'text-xs',
                        message.sender === 'agent' ? 'text-white/70' : 'text-gray-500'
                      )}>
                        {message.time}
                      </span>
                      {message.sender === 'agent' && (
                        <div className="text-white/70">
                          {getStatusIcon(message.status)}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>

            {/* Message Input */}
            <div className="border-t border-gray-200 p-4">
              <div className="flex items-center space-x-2">
                <Button variant="ghost" size="sm">
                  <Paperclip className="h-4 w-4" />
                </Button>
                <div className="flex-1">
                  <Input
                    type="text"
                    placeholder="Type a message..."
                    value={newMessage}
                    onChange={(e) => setNewMessage(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
                    className="border-0 focus:ring-0"
                  />
                </div>
                <Button variant="ghost" size="sm">
                  <Smile className="h-4 w-4" />
                </Button>
                <Button
                  onClick={handleSendMessage}
                  disabled={!newMessage.trim()}
                  className="bg-whatsapp-green hover:bg-whatsapp-green/90"
                >
                  <Send className="h-4 w-4" />
                </Button>
              </div>
            </div>
          </>
        ) : (
          <div className="flex-1 flex items-center justify-center">
            <div className="text-center">
              <div className="flex h-20 w-20 items-center justify-center rounded-full bg-gray-100 mx-auto mb-4">
                <MessageCircle className="h-10 w-10 text-gray-400" />
              </div>
              <h3 className="text-lg font-medium text-gray-900 mb-2">
                Select a conversation
              </h3>
              <p className="text-gray-500">
                Choose a conversation from the list to start messaging
              </p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
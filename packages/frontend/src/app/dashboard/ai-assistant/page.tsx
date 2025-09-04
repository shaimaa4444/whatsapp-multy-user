'use client';

import React, { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Bot,
  Settings,
  Play,
  Pause,
  RotateCcw,
  Brain,
  MessageSquare,
  Zap,
  Shield,
  Clock,
  TrendingUp,
  AlertCircle,
  CheckCircle,
  XCircle,
  Edit,
  Save,
  Plus,
  Trash2,
  Copy,
  Eye,
  EyeOff
} from 'lucide-react';
import { cn } from '@/lib/utils';

const aiStats = {
  status: 'active',
  accuracy: 96.8,
  responsesHandled: 1247,
  avgResponseTime: 2.3,
  learningProgress: 78,
  lastTraining: '2 hours ago'
};

const predefinedResponses = [
  {
    id: 1,
    trigger: 'order status',
    response: 'I can help you check your order status. Please provide your order number.',
    category: 'Orders',
    active: true,
    usage: 234
  },
  {
    id: 2,
    trigger: 'business hours',
    response: 'Our business hours are Monday to Friday, 9 AM to 6 PM. We\'re closed on weekends.',
    category: 'General',
    active: true,
    usage: 189
  },
  {
    id: 3,
    trigger: 'return policy',
    response: 'You can return items within 30 days of purchase. Please keep your receipt.',
    category: 'Support',
    active: true,
    usage: 156
  },
  {
    id: 4,
    trigger: 'payment methods',
    response: 'We accept credit cards, PayPal, and bank transfers.',
    category: 'Billing',
    active: false,
    usage: 98
  }
];

const aiModels = [
  {
    id: 'gpt-4',
    name: 'GPT-4',
    description: 'Most advanced model with superior understanding',
    cost: '$0.03/1K tokens',
    speed: 'Medium',
    accuracy: 'Highest',
    selected: true
  },
  {
    id: 'gpt-3.5-turbo',
    name: 'GPT-3.5 Turbo',
    description: 'Fast and cost-effective for most use cases',
    cost: '$0.002/1K tokens',
    speed: 'Fast',
    accuracy: 'High',
    selected: false
  },
  {
    id: 'claude-3',
    name: 'Claude 3',
    description: 'Excellent for complex reasoning and analysis',
    cost: '$0.025/1K tokens',
    speed: 'Medium',
    accuracy: 'Highest',
    selected: false
  }
];

const trainingData = [
  {
    id: 1,
    question: 'What are your shipping options?',
    answer: 'We offer standard (3-5 days), express (1-2 days), and overnight shipping.',
    category: 'Shipping',
    confidence: 95
  },
  {
    id: 2,
    question: 'How do I cancel my order?',
    answer: 'You can cancel your order within 1 hour of placing it by contacting our support team.',
    category: 'Orders',
    confidence: 92
  },
  {
    id: 3,
    question: 'Do you offer international shipping?',
    answer: 'Yes, we ship to over 50 countries worldwide. Shipping costs vary by location.',
    category: 'Shipping',
    confidence: 88
  }
];

export default function AIAssistantPage() {
  const [aiEnabled, setAiEnabled] = useState(true);
  const [selectedModel, setSelectedModel] = useState('gpt-4');
  const [editingResponse, setEditingResponse] = useState<number | null>(null);
  const [newResponse, setNewResponse] = useState({ trigger: '', response: '', category: 'General' });
  const [showAddForm, setShowAddForm] = useState(false);

  const toggleAI = () => {
    setAiEnabled(!aiEnabled);
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'active':
        return 'text-green-600';
      case 'training':
        return 'text-blue-600';
      case 'inactive':
        return 'text-gray-600';
      default:
        return 'text-gray-600';
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'active':
        return <CheckCircle className="h-5 w-5 text-green-600" />;
      case 'training':
        return <Brain className="h-5 w-5 text-blue-600 animate-pulse" />;
      case 'inactive':
        return <XCircle className="h-5 w-5 text-gray-600" />;
      default:
        return <AlertCircle className="h-5 w-5 text-gray-600" />;
    }
  };

  return (
    <div className="min-h-screen bg-gray-50/50">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">AI Assistant</h1>
              <p className="mt-2 text-gray-600">
                Configure and manage your intelligent WhatsApp assistant.
              </p>
            </div>
            <div className="flex gap-3">
              <Button
                variant={aiEnabled ? "destructive" : "default"}
                onClick={toggleAI}
                className={cn(
                  !aiEnabled && "bg-whatsapp-green hover:bg-whatsapp-green/90"
                )}
              >
                {aiEnabled ? (
                  <>
                    <Pause className="mr-2 h-4 w-4" />
                    Pause AI
                  </>
                ) : (
                  <>
                    <Play className="mr-2 h-4 w-4" />
                    Start AI
                  </>
                )}
              </Button>
              <Button variant="outline">
                <Settings className="mr-2 h-4 w-4" />
                Settings
              </Button>
            </div>
          </div>
        </div>

        {/* AI Status Overview */}
        <div className="mb-8 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Status</p>
                  <div className="flex items-center space-x-2">
                    {getStatusIcon(aiStats.status)}
                    <p className={cn('text-lg font-semibold capitalize', getStatusColor(aiStats.status))}>
                      {aiStats.status}
                    </p>
                  </div>
                </div>
                <Bot className="h-8 w-8 text-blue-600" />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Accuracy</p>
                  <p className="text-2xl font-bold text-gray-900">{aiStats.accuracy}%</p>
                  <p className="text-sm text-green-600">+2.1% this week</p>
                </div>
                <TrendingUp className="h-8 w-8 text-green-600" />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Responses Handled</p>
                  <p className="text-2xl font-bold text-gray-900">{aiStats.responsesHandled.toLocaleString()}</p>
                  <p className="text-sm text-blue-600">Today</p>
                </div>
                <MessageSquare className="h-8 w-8 text-blue-600" />
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-gray-600">Avg Response Time</p>
                  <p className="text-2xl font-bold text-gray-900">{aiStats.avgResponseTime}s</p>
                  <p className="text-sm text-orange-600">-0.5s improvement</p>
                </div>
                <Clock className="h-8 w-8 text-orange-600" />
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
          {/* AI Model Selection */}
          <Card>
            <CardHeader>
              <CardTitle>AI Model Configuration</CardTitle>
              <CardDescription>
                Choose the AI model that best fits your needs
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {aiModels.map((model) => (
                  <div
                    key={model.id}
                    className={cn(
                      'rounded-lg border p-4 cursor-pointer transition-colors',
                      model.selected ? 'border-whatsapp-green bg-green-50' : 'border-gray-200 hover:border-gray-300'
                    )}
                    onClick={() => setSelectedModel(model.id)}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <div className="flex items-center space-x-2">
                          <h4 className="font-medium text-gray-900">{model.name}</h4>
                          {model.selected && (
                            <CheckCircle className="h-4 w-4 text-whatsapp-green" />
                          )}
                        </div>
                        <p className="mt-1 text-sm text-gray-600">{model.description}</p>
                        <div className="mt-2 flex space-x-4 text-xs text-gray-500">
                          <span>Cost: {model.cost}</span>
                          <span>Speed: {model.speed}</span>
                          <span>Accuracy: {model.accuracy}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Learning Progress */}
          <Card>
            <CardHeader>
              <CardTitle>Learning Progress</CardTitle>
              <CardDescription>
                AI training and improvement metrics
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-6">
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <span className="text-sm font-medium text-gray-700">Overall Progress</span>
                    <span className="text-sm text-gray-600">{aiStats.learningProgress}%</span>
                  </div>
                  <div className="h-2 rounded-full bg-gray-200">
                    <div
                      className="h-2 rounded-full bg-whatsapp-green"
                      style={{ width: `${aiStats.learningProgress}%` }}
                    />
                  </div>
                </div>

                <div className="space-y-3">
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-gray-600">Training Data</span>
                    <span className="font-medium">2,847 conversations</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-gray-600">Last Training</span>
                    <span className="font-medium">{aiStats.lastTraining}</span>
                  </div>
                  <div className="flex items-center justify-between text-sm">
                    <span className="text-gray-600">Model Version</span>
                    <span className="font-medium">v2.1.3</span>
                  </div>
                </div>

                <Button className="w-full bg-whatsapp-green hover:bg-whatsapp-green/90">
                  <Brain className="mr-2 h-4 w-4" />
                  Start New Training
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Predefined Responses */}
        <Card className="mt-8">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle>Predefined Responses</CardTitle>
                <CardDescription>
                  Manage automated responses for common queries
                </CardDescription>
              </div>
              <Button
                onClick={() => setShowAddForm(!showAddForm)}
                className="bg-whatsapp-green hover:bg-whatsapp-green/90"
              >
                <Plus className="mr-2 h-4 w-4" />
                Add Response
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {showAddForm && (
              <div className="mb-6 rounded-lg border border-gray-200 p-4">
                <h4 className="mb-4 font-medium text-gray-900">Add New Response</h4>
                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Trigger Keywords
                    </label>
                    <Input
                      placeholder="e.g., order status, shipping"
                      value={newResponse.trigger}
                      onChange={(e) => setNewResponse({ ...newResponse, trigger: e.target.value })}
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Category
                    </label>
                    <select
                      className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
                      value={newResponse.category}
                      onChange={(e) => setNewResponse({ ...newResponse, category: e.target.value })}
                    >
                      <option value="General">General</option>
                      <option value="Orders">Orders</option>
                      <option value="Support">Support</option>
                      <option value="Billing">Billing</option>
                      <option value="Shipping">Shipping</option>
                    </select>
                  </div>
                </div>
                <div className="mt-4">
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Response Message
                  </label>
                  <textarea
                    className="w-full rounded-md border border-gray-300 px-3 py-2 text-sm"
                    rows={3}
                    placeholder="Enter the automated response message..."
                    value={newResponse.response}
                    onChange={(e) => setNewResponse({ ...newResponse, response: e.target.value })}
                  />
                </div>
                <div className="mt-4 flex gap-2">
                  <Button size="sm" className="bg-whatsapp-green hover:bg-whatsapp-green/90">
                    <Save className="mr-2 h-4 w-4" />
                    Save Response
                  </Button>
                  <Button variant="outline" size="sm" onClick={() => setShowAddForm(false)}>
                    Cancel
                  </Button>
                </div>
              </div>
            )}

            <div className="space-y-4">
              {predefinedResponses.map((response) => (
                <div key={response.id} className="rounded-lg border border-gray-200 p-4">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center space-x-3">
                        <h4 className="font-medium text-gray-900">
                          "{response.trigger}"
                        </h4>
                        <span className="rounded-full bg-blue-100 px-2 py-1 text-xs font-medium text-blue-800">
                          {response.category}
                        </span>
                        <span className={cn(
                          'rounded-full px-2 py-1 text-xs font-medium',
                          response.active ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'
                        )}>
                          {response.active ? 'Active' : 'Inactive'}
                        </span>
                      </div>
                      <p className="mt-2 text-sm text-gray-600">{response.response}</p>
                      <p className="mt-2 text-xs text-gray-500">
                        Used {response.usage} times this month
                      </p>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Button variant="ghost" size="sm">
                        <Copy className="h-4 w-4" />
                      </Button>
                      <Button variant="ghost" size="sm">
                        <Edit className="h-4 w-4" />
                      </Button>
                      <Button variant="ghost" size="sm">
                        {response.active ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                      </Button>
                      <Button variant="ghost" size="sm">
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Training Data */}
        <Card className="mt-8">
          <CardHeader>
            <CardTitle>Training Data</CardTitle>
            <CardDescription>
              Review and manage AI training conversations
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              {trainingData.map((data) => (
                <div key={data.id} className="rounded-lg border border-gray-200 p-4">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center space-x-3">
                        <h4 className="font-medium text-gray-900">Q: {data.question}</h4>
                        <span className="rounded-full bg-purple-100 px-2 py-1 text-xs font-medium text-purple-800">
                          {data.category}
                        </span>
                        <span className={cn(
                          'rounded-full px-2 py-1 text-xs font-medium',
                          data.confidence >= 90 ? 'bg-green-100 text-green-800' :
                          data.confidence >= 80 ? 'bg-yellow-100 text-yellow-800' :
                          'bg-red-100 text-red-800'
                        )}>
                          {data.confidence}% confidence
                        </span>
                      </div>
                      <p className="mt-2 text-sm text-gray-600">A: {data.answer}</p>
                    </div>
                    <div className="flex items-center space-x-2">
                      <Button variant="ghost" size="sm">
                        <Edit className="h-4 w-4" />
                      </Button>
                      <Button variant="ghost" size="sm">
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
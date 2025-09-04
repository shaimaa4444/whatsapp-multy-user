'use client';

import React from 'react';
import { Metadata } from 'next';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { MessageCircle, Users, TrendingUp, Clock, Plus, Settings, Search, Filter } from 'lucide-react';
import Link from 'next/link';

const stats = [
  {
    title: 'Total Conversations',
    value: '2,847',
    change: '+12.5%',
    icon: MessageCircle,
    color: 'text-blue-600'
  },
  {
    title: 'Active Contacts',
    value: '1,234',
    change: '+8.2%',
    icon: Users,
    color: 'text-green-600'
  },
  {
    title: 'Response Rate',
    value: '94.2%',
    change: '+2.1%',
    icon: TrendingUp,
    color: 'text-purple-600'
  },
  {
    title: 'Avg Response Time',
    value: '2.3m',
    change: '-15.3%',
    icon: Clock,
    color: 'text-orange-600'
  }
];

const recentConversations = [
  {
    id: '1',
    contact: 'Ahmed Hassan',
    lastMessage: 'Thank you for the quick response!',
    time: '2 minutes ago',
    status: 'active',
    unread: 0
  },
  {
    id: '2',
    contact: 'Sarah Johnson',
    lastMessage: 'Can you help me with my order?',
    time: '15 minutes ago',
    status: 'pending',
    unread: 2
  },
  {
    id: '3',
    contact: 'Mohamed Ali',
    lastMessage: 'Perfect! That solved my issue.',
    time: '1 hour ago',
    status: 'resolved',
    unread: 0
  },
  {
    id: '4',
    contact: 'Lisa Chen',
    lastMessage: 'I need more information about...',
    time: '2 hours ago',
    status: 'active',
    unread: 1
  },
  {
    id: '5',
    contact: 'Omar Khaled',
    lastMessage: 'When will my order be delivered?',
    time: '3 hours ago',
    status: 'pending',
    unread: 3
  }
];

const quickActions = [
  {
    title: 'New Broadcast',
    description: 'Send message to multiple contacts',
    icon: MessageCircle,
    href: '/dashboard/broadcast',
    color: 'bg-blue-500'
  },
  {
    title: 'Add Contact',
    description: 'Import or add new contacts',
    icon: Users,
    href: '/dashboard/contacts/new',
    color: 'bg-green-500'
  },
  {
    title: 'View Analytics',
    description: 'Check performance metrics',
    icon: TrendingUp,
    href: '/dashboard/analytics',
    color: 'bg-purple-500'
  },
  {
    title: 'Settings',
    description: 'Configure your account',
    icon: Settings,
    href: '/dashboard/settings',
    color: 'bg-gray-500'
  }
];

function getStatusColor(status: string) {
  switch (status) {
    case 'active':
      return 'bg-green-100 text-green-800';
    case 'pending':
      return 'bg-yellow-100 text-yellow-800';
    case 'resolved':
      return 'bg-blue-100 text-blue-800';
    default:
      return 'bg-gray-100 text-gray-800';
  }
}

export default function DashboardPage() {
  return (
    <div className="min-h-screen bg-gray-50/50">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Dashboard</h1>
              <p className="mt-2 text-gray-600">
                Welcome back! Here's what's happening with your WhatsApp business.
              </p>
            </div>
            <div className="flex gap-3">
              <Button variant="outline" size="sm">
                <Filter className="mr-2 h-4 w-4" />
                Filter
              </Button>
              <Button size="sm">
                <Plus className="mr-2 h-4 w-4" />
                New Chat
              </Button>
            </div>
          </div>
        </div>

        {/* Stats Grid */}
        <div className="mb-8 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {stats.map((stat) => (
            <Card key={stat.title}>
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-gray-600">{stat.title}</p>
                    <p className="text-2xl font-bold text-gray-900">{stat.value}</p>
                    <p className="text-sm text-green-600">{stat.change}</p>
                  </div>
                  <div className={`rounded-lg p-3 ${stat.color} bg-opacity-10`}>
                    <stat.icon className={`h-6 w-6 ${stat.color}`} />
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        <div className="grid grid-cols-1 gap-8 lg:grid-cols-3">
          {/* Recent Conversations */}
          <div className="lg:col-span-2">
            <Card>
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle>Recent Conversations</CardTitle>
                    <CardDescription>
                      Your latest customer interactions
                    </CardDescription>
                  </div>
                  <Button variant="outline" size="sm">
                    <Search className="mr-2 h-4 w-4" />
                    Search
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  {recentConversations.map((conversation) => (
                    <div
                      key={conversation.id}
                      className="flex items-center justify-between rounded-lg border p-4 hover:bg-gray-50"
                    >
                      <div className="flex items-center space-x-4">
                        <div className="flex h-10 w-10 items-center justify-center rounded-full bg-whatsapp-green text-white">
                          {conversation.contact.charAt(0)}
                        </div>
                        <div className="flex-1">
                          <div className="flex items-center gap-2">
                            <h4 className="font-medium text-gray-900">
                              {conversation.contact}
                            </h4>
                            {conversation.unread > 0 && (
                              <span className="flex h-5 w-5 items-center justify-center rounded-full bg-red-500 text-xs text-white">
                                {conversation.unread}
                              </span>
                            )}
                          </div>
                          <p className="text-sm text-gray-600">
                            {conversation.lastMessage}
                          </p>
                        </div>
                      </div>
                      <div className="flex items-center space-x-3">
                        <span
                          className={`rounded-full px-2 py-1 text-xs font-medium ${
                            getStatusColor(conversation.status)
                          }`}
                        >
                          {conversation.status}
                        </span>
                        <span className="text-sm text-gray-500">
                          {conversation.time}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
                <div className="mt-6">
                  <Link href="/dashboard/conversations">
                    <Button variant="outline" className="w-full">
                      View All Conversations
                    </Button>
                  </Link>
                </div>
              </CardContent>
            </Card>
          </div>

          {/* Quick Actions */}
          <div>
            <Card>
              <CardHeader>
                <CardTitle>Quick Actions</CardTitle>
                <CardDescription>
                  Common tasks and shortcuts
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {quickActions.map((action) => (
                    <Link key={action.title} href={action.href}>
                      <div className="flex items-center space-x-3 rounded-lg border p-3 hover:bg-gray-50">
                        <div className={`rounded-lg p-2 text-white ${action.color}`}>
                          <action.icon className="h-4 w-4" />
                        </div>
                        <div className="flex-1">
                          <h4 className="font-medium text-gray-900">
                            {action.title}
                          </h4>
                          <p className="text-sm text-gray-600">
                            {action.description}
                          </p>
                        </div>
                      </div>
                    </Link>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* AI Assistant Status */}
            <Card className="mt-6">
              <CardHeader>
                <CardTitle>AI Assistant</CardTitle>
                <CardDescription>
                  Current status and performance
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">Status</span>
                    <span className="flex items-center text-sm text-green-600">
                      <div className="mr-2 h-2 w-2 rounded-full bg-green-500" />
                      Active
                    </span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">Auto-responses</span>
                    <span className="text-sm text-gray-600">847 today</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-medium">Accuracy</span>
                    <span className="text-sm text-gray-600">96.2%</span>
                  </div>
                  <Button variant="outline" size="sm" className="w-full">
                    Configure AI
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}
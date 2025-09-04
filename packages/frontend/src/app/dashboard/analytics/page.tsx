'use client';

import React, { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import {
  MessageCircle,
  Users,
  TrendingUp,
  Clock,
  Bot,
  CheckCircle,
  XCircle,
  Calendar,
  Download,
  Filter
} from 'lucide-react';
import { cn } from '@/lib/utils';

const timeRanges = [
  { label: 'Last 7 days', value: '7d' },
  { label: 'Last 30 days', value: '30d' },
  { label: 'Last 3 months', value: '3m' },
  { label: 'Last year', value: '1y' }
];

const metrics = [
  {
    title: 'Total Messages',
    value: '12,847',
    change: '+12.5%',
    changeType: 'positive',
    icon: MessageCircle,
    color: 'text-blue-600'
  },
  {
    title: 'Active Users',
    value: '2,134',
    change: '+8.2%',
    changeType: 'positive',
    icon: Users,
    color: 'text-green-600'
  },
  {
    title: 'Response Rate',
    value: '94.2%',
    change: '+2.1%',
    changeType: 'positive',
    icon: TrendingUp,
    color: 'text-purple-600'
  },
  {
    title: 'Avg Response Time',
    value: '2.3m',
    change: '-15.3%',
    changeType: 'positive',
    icon: Clock,
    color: 'text-orange-600'
  },
  {
    title: 'AI Accuracy',
    value: '96.8%',
    change: '+3.2%',
    changeType: 'positive',
    icon: Bot,
    color: 'text-indigo-600'
  },
  {
    title: 'Resolution Rate',
    value: '89.4%',
    change: '+5.7%',
    changeType: 'positive',
    icon: CheckCircle,
    color: 'text-emerald-600'
  }
];

const chartData = {
  messages: [
    { day: 'Mon', sent: 120, received: 180 },
    { day: 'Tue', sent: 150, received: 220 },
    { day: 'Wed', sent: 180, received: 250 },
    { day: 'Thu', sent: 200, received: 280 },
    { day: 'Fri', sent: 170, received: 240 },
    { day: 'Sat', sent: 140, received: 200 },
    { day: 'Sun', sent: 110, received: 160 }
  ],
  responseTime: [
    { hour: '00:00', time: 3.2 },
    { hour: '04:00', time: 2.8 },
    { hour: '08:00', time: 1.9 },
    { hour: '12:00', time: 2.1 },
    { hour: '16:00', time: 2.5 },
    { hour: '20:00', time: 3.1 }
  ]
};

const topContacts = [
  { name: 'Ahmed Hassan', messages: 45, lastActive: '2 hours ago' },
  { name: 'Sarah Johnson', messages: 38, lastActive: '1 hour ago' },
  { name: 'Mohamed Ali', messages: 32, lastActive: '30 minutes ago' },
  { name: 'Lisa Chen', messages: 28, lastActive: '4 hours ago' },
  { name: 'Omar Khaled', messages: 25, lastActive: '1 day ago' }
];

const aiInsights = [
  {
    category: 'Most Common Queries',
    items: [
      { query: 'Order status', count: 234, percentage: 28 },
      { query: 'Product information', count: 189, percentage: 23 },
      { query: 'Billing questions', count: 156, percentage: 19 },
      { query: 'Technical support', count: 123, percentage: 15 },
      { query: 'Returns & refunds', count: 98, percentage: 12 }
    ]
  },
  {
    category: 'Peak Hours',
    items: [
      { time: '9:00 AM - 11:00 AM', messages: 145 },
      { time: '2:00 PM - 4:00 PM', messages: 132 },
      { time: '7:00 PM - 9:00 PM', messages: 98 },
      { time: '11:00 AM - 1:00 PM', messages: 87 }
    ]
  }
];

export default function AnalyticsPage() {
  const [selectedTimeRange, setSelectedTimeRange] = useState('30d');

  return (
    <div className="min-h-screen bg-gray-50/50">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Analytics</h1>
              <p className="mt-2 text-gray-600">
                Insights and performance metrics for your WhatsApp business.
              </p>
            </div>
            <div className="flex gap-3">
              <div className="flex rounded-lg border border-gray-300 bg-white">
                {timeRanges.map((range) => (
                  <Button
                    key={range.value}
                    variant={selectedTimeRange === range.value ? 'default' : 'ghost'}
                    size="sm"
                    onClick={() => setSelectedTimeRange(range.value)}
                    className={cn(
                      'rounded-none first:rounded-l-lg last:rounded-r-lg',
                      selectedTimeRange === range.value && 'bg-whatsapp-green hover:bg-whatsapp-green/90'
                    )}
                  >
                    {range.label}
                  </Button>
                ))}
              </div>
              <Button variant="outline" size="sm">
                <Download className="mr-2 h-4 w-4" />
                Export
              </Button>
            </div>
          </div>
        </div>

        {/* Metrics Grid */}
        <div className="mb-8 grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {metrics.map((metric) => (
            <Card key={metric.title}>
              <CardContent className="p-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-gray-600">{metric.title}</p>
                    <p className="text-2xl font-bold text-gray-900">{metric.value}</p>
                    <p className={cn(
                      'text-sm',
                      metric.changeType === 'positive' ? 'text-green-600' : 'text-red-600'
                    )}>
                      {metric.change}
                    </p>
                  </div>
                  <div className={cn('rounded-lg p-3 bg-opacity-10', `${metric.color} bg-current`)}>
                    <metric.icon className={cn('h-6 w-6', metric.color)} />
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        <div className="grid grid-cols-1 gap-8 lg:grid-cols-2">
          {/* Message Volume Chart */}
          <Card>
            <CardHeader>
              <CardTitle>Message Volume</CardTitle>
              <CardDescription>
                Daily sent and received messages
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {chartData.messages.map((data, index) => (
                  <div key={data.day} className="flex items-center space-x-4">
                    <div className="w-12 text-sm font-medium text-gray-600">
                      {data.day}
                    </div>
                    <div className="flex-1">
                      <div className="flex space-x-2">
                        <div className="flex-1">
                          <div className="mb-1 flex justify-between text-xs">
                            <span>Sent: {data.sent}</span>
                          </div>
                          <div className="h-2 rounded-full bg-gray-200">
                            <div
                              className="h-2 rounded-full bg-blue-500"
                              style={{ width: `${(data.sent / 300) * 100}%` }}
                            />
                          </div>
                        </div>
                        <div className="flex-1">
                          <div className="mb-1 flex justify-between text-xs">
                            <span>Received: {data.received}</span>
                          </div>
                          <div className="h-2 rounded-full bg-gray-200">
                            <div
                              className="h-2 rounded-full bg-green-500"
                              style={{ width: `${(data.received / 300) * 100}%` }}
                            />
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Response Time Chart */}
          <Card>
            <CardHeader>
              <CardTitle>Response Time Trends</CardTitle>
              <CardDescription>
                Average response time throughout the day
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {chartData.responseTime.map((data, index) => (
                  <div key={data.hour} className="flex items-center space-x-4">
                    <div className="w-16 text-sm font-medium text-gray-600">
                      {data.hour}
                    </div>
                    <div className="flex-1">
                      <div className="mb-1 flex justify-between text-xs">
                        <span>{data.time}m</span>
                      </div>
                      <div className="h-3 rounded-full bg-gray-200">
                        <div
                          className="h-3 rounded-full bg-orange-500"
                          style={{ width: `${(data.time / 4) * 100}%` }}
                        />
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* Top Contacts */}
          <Card>
            <CardHeader>
              <CardTitle>Most Active Contacts</CardTitle>
              <CardDescription>
                Contacts with highest message volume
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {topContacts.map((contact, index) => (
                  <div key={contact.name} className="flex items-center justify-between">
                    <div className="flex items-center space-x-3">
                      <div className="flex h-8 w-8 items-center justify-center rounded-full bg-whatsapp-green text-white text-sm font-medium">
                        {contact.name.charAt(0)}
                      </div>
                      <div>
                        <p className="font-medium text-gray-900">{contact.name}</p>
                        <p className="text-sm text-gray-500">{contact.lastActive}</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-medium text-gray-900">{contact.messages}</p>
                      <p className="text-sm text-gray-500">messages</p>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>

          {/* AI Insights */}
          <Card>
            <CardHeader>
              <CardTitle>AI Insights</CardTitle>
              <CardDescription>
                Automated analysis and patterns
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="space-y-6">
                {aiInsights.map((insight) => (
                  <div key={insight.category}>
                    <h4 className="mb-3 font-medium text-gray-900">{insight.category}</h4>
                    <div className="space-y-2">
                      {insight.items.map((item, index) => (
                        <div key={index} className="flex items-center justify-between text-sm">
                          <span className="text-gray-600">
                            {'query' in item ? item.query : item.time}
                          </span>
                          <div className="flex items-center space-x-2">
                            <span className="font-medium text-gray-900">
                              {'count' in item ? item.count : item.messages}
                            </span>
                            {'percentage' in item && (
                              <span className="text-gray-500">({item.percentage}%)</span>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Performance Summary */}
        <Card className="mt-8">
          <CardHeader>
            <CardTitle>Performance Summary</CardTitle>
            <CardDescription>
              Key performance indicators and recommendations
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
              <div className="rounded-lg border border-green-200 bg-green-50 p-4">
                <div className="flex items-center space-x-2">
                  <CheckCircle className="h-5 w-5 text-green-600" />
                  <h4 className="font-medium text-green-900">Excellent Response Rate</h4>
                </div>
                <p className="mt-2 text-sm text-green-700">
                  Your 94.2% response rate is above industry average. Keep up the great work!
                </p>
              </div>
              
              <div className="rounded-lg border border-blue-200 bg-blue-50 p-4">
                <div className="flex items-center space-x-2">
                  <TrendingUp className="h-5 w-5 text-blue-600" />
                  <h4 className="font-medium text-blue-900">Growing User Base</h4>
                </div>
                <p className="mt-2 text-sm text-blue-700">
                  8.2% increase in active users this month. Consider scaling your support team.
                </p>
              </div>
              
              <div className="rounded-lg border border-orange-200 bg-orange-50 p-4">
                <div className="flex items-center space-x-2">
                  <Clock className="h-5 w-5 text-orange-600" />
                  <h4 className="font-medium text-orange-900">Improved Response Time</h4>
                </div>
                <p className="mt-2 text-sm text-orange-700">
                  15.3% faster responses compared to last month. AI automation is working well.
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
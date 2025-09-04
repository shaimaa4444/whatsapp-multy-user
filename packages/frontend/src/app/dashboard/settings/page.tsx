'use client';

import React, { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Switch } from '@/components/ui/switch';
import { Textarea } from '@/components/ui/textarea';
import {
  User,
  Bell,
  Shield,
  Smartphone,
  Globe,
  Key,
  Download,
  Upload,
  Trash2,
  Save,
  Eye,
  EyeOff,
  AlertTriangle,
  CheckCircle,
  Settings as SettingsIcon,
  Palette,
  Moon,
  Sun,
  Monitor,
  Volume2,
  VolumeX,
  Zap,
  Clock,
  MessageSquare,
  Bot,
  Database,
  Link,
  Mail,
  Phone
} from 'lucide-react';
import { cn } from '@/lib/utils';

const settingsSections = [
  { id: 'profile', label: 'Profile', icon: User },
  { id: 'notifications', label: 'Notifications', icon: Bell },
  { id: 'security', label: 'Security', icon: Shield },
  { id: 'whatsapp', label: 'WhatsApp', icon: Smartphone },
  { id: 'ai', label: 'AI Assistant', icon: Bot },
  { id: 'appearance', label: 'Appearance', icon: Palette },
  { id: 'integrations', label: 'Integrations', icon: Link },
  { id: 'data', label: 'Data & Privacy', icon: Database }
];

const userProfile = {
  firstName: 'Ahmed',
  lastName: 'Hassan',
  email: 'ahmed.hassan@company.com',
  phone: '+966501234567',
  company: 'Tech Solutions',
  timezone: 'Asia/Riyadh',
  language: 'ar',
  avatar: null
};

const notificationSettings = {
  emailNotifications: true,
  pushNotifications: true,
  smsNotifications: false,
  newMessages: true,
  aiResponses: true,
  systemUpdates: true,
  billingAlerts: true,
  weeklyReports: true,
  soundEnabled: true,
  desktopNotifications: true
};

const securitySettings = {
  twoFactorEnabled: true,
  sessionTimeout: 30,
  loginAlerts: true,
  apiAccess: false,
  dataEncryption: true
};

const whatsappSettings = {
  autoReply: true,
  businessHours: {
    enabled: true,
    start: '09:00',
    end: '18:00',
    timezone: 'Asia/Riyadh'
  },
  awayMessage: 'شكراً لتواصلك معنا. سنرد عليك في أقرب وقت ممكن.',
  welcomeMessage: 'مرحباً بك! كيف يمكنني مساعدتك اليوم؟',
  maxResponseTime: 5,
  readReceipts: true,
  typingIndicator: true
};

const aiSettings = {
  model: 'gpt-4',
  temperature: 0.7,
  maxTokens: 1000,
  language: 'ar',
  personality: 'professional',
  learningEnabled: true,
  contextMemory: 10,
  fallbackToHuman: true
};

const appearanceSettings = {
  theme: 'system',
  language: 'ar',
  dateFormat: 'DD/MM/YYYY',
  timeFormat: '24h',
  density: 'comfortable'
};

export default function SettingsPage() {
  const [activeSection, setActiveSection] = useState('profile');
  const [showPassword, setShowPassword] = useState(false);
  const [unsavedChanges, setUnsavedChanges] = useState(false);

  const renderProfileSettings = () => (
    <div className="space-y-6">
      <div className="flex items-center space-x-4">
        <div className="h-20 w-20 rounded-full bg-gray-200 flex items-center justify-center">
          <User className="h-8 w-8 text-gray-400" />
        </div>
        <div className="space-y-2">
          <Button variant="outline" size="sm">
            <Upload className="mr-2 h-4 w-4" />
            Upload Photo
          </Button>
          <Button variant="ghost" size="sm" className="text-red-600">
            <Trash2 className="mr-2 h-4 w-4" />
            Remove
          </Button>
        </div>
      </div>
      
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div>
          <Label htmlFor="firstName">First Name</Label>
          <Input id="firstName" defaultValue={userProfile.firstName} />
        </div>
        <div>
          <Label htmlFor="lastName">Last Name</Label>
          <Input id="lastName" defaultValue={userProfile.lastName} />
        </div>
        <div>
          <Label htmlFor="email">Email</Label>
          <Input id="email" type="email" defaultValue={userProfile.email} />
        </div>
        <div>
          <Label htmlFor="phone">Phone</Label>
          <Input id="phone" defaultValue={userProfile.phone} />
        </div>
        <div>
          <Label htmlFor="company">Company</Label>
          <Input id="company" defaultValue={userProfile.company} />
        </div>
        <div>
          <Label htmlFor="timezone">Timezone</Label>
          <select className="w-full rounded-md border border-gray-300 px-3 py-2">
            <option value="Asia/Riyadh">Asia/Riyadh (GMT+3)</option>
            <option value="Asia/Dubai">Asia/Dubai (GMT+4)</option>
            <option value="Europe/London">Europe/London (GMT+0)</option>
            <option value="America/New_York">America/New_York (GMT-5)</option>
          </select>
        </div>
      </div>
    </div>
  );

  const renderNotificationSettings = () => (
    <div className="space-y-6">
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">Notification Channels</h4>
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <Mail className="h-5 w-5 text-gray-400" />
              <div>
                <p className="font-medium">Email Notifications</p>
                <p className="text-sm text-gray-600">Receive notifications via email</p>
              </div>
            </div>
            <Switch defaultChecked={notificationSettings.emailNotifications} />
          </div>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <Bell className="h-5 w-5 text-gray-400" />
              <div>
                <p className="font-medium">Push Notifications</p>
                <p className="text-sm text-gray-600">Receive push notifications in browser</p>
              </div>
            </div>
            <Switch defaultChecked={notificationSettings.pushNotifications} />
          </div>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <Phone className="h-5 w-5 text-gray-400" />
              <div>
                <p className="font-medium">SMS Notifications</p>
                <p className="text-sm text-gray-600">Receive important alerts via SMS</p>
              </div>
            </div>
            <Switch defaultChecked={notificationSettings.smsNotifications} />
          </div>
        </div>
      </div>
      
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">Notification Types</h4>
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">New Messages</p>
              <p className="text-sm text-gray-600">When you receive new WhatsApp messages</p>
            </div>
            <Switch defaultChecked={notificationSettings.newMessages} />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">AI Responses</p>
              <p className="text-sm text-gray-600">When AI assistant responds to messages</p>
            </div>
            <Switch defaultChecked={notificationSettings.aiResponses} />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">System Updates</p>
              <p className="text-sm text-gray-600">Platform updates and maintenance</p>
            </div>
            <Switch defaultChecked={notificationSettings.systemUpdates} />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Billing Alerts</p>
              <p className="text-sm text-gray-600">Payment and subscription notifications</p>
            </div>
            <Switch defaultChecked={notificationSettings.billingAlerts} />
          </div>
        </div>
      </div>
    </div>
  );

  const renderSecuritySettings = () => (
    <div className="space-y-6">
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">Authentication</h4>
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Two-Factor Authentication</p>
              <p className="text-sm text-gray-600">Add an extra layer of security to your account</p>
            </div>
            <div className="flex items-center space-x-2">
              <Switch defaultChecked={securitySettings.twoFactorEnabled} />
              <Button variant="outline" size="sm">
                Configure
              </Button>
            </div>
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Login Alerts</p>
              <p className="text-sm text-gray-600">Get notified of new login attempts</p>
            </div>
            <Switch defaultChecked={securitySettings.loginAlerts} />
          </div>
        </div>
      </div>
      
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">Password</h4>
        <div className="space-y-3">
          <div>
            <Label htmlFor="currentPassword">Current Password</Label>
            <div className="relative">
              <Input
                id="currentPassword"
                type={showPassword ? 'text' : 'password'}
                placeholder="Enter current password"
              />
              <Button
                type="button"
                variant="ghost"
                size="sm"
                className="absolute right-0 top-0 h-full px-3"
                onClick={() => setShowPassword(!showPassword)}
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </Button>
            </div>
          </div>
          <div>
            <Label htmlFor="newPassword">New Password</Label>
            <Input id="newPassword" type="password" placeholder="Enter new password" />
          </div>
          <div>
            <Label htmlFor="confirmPassword">Confirm Password</Label>
            <Input id="confirmPassword" type="password" placeholder="Confirm new password" />
          </div>
          <Button className="bg-whatsapp-green hover:bg-whatsapp-green/90">
            Update Password
          </Button>
        </div>
      </div>
      
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">API Access</h4>
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">API Access</p>
              <p className="text-sm text-gray-600">Enable API access for integrations</p>
            </div>
            <Switch defaultChecked={securitySettings.apiAccess} />
          </div>
          {securitySettings.apiAccess && (
            <div className="rounded-lg border border-gray-200 p-4">
              <div className="flex items-center justify-between">
                <div>
                  <p className="font-medium">API Key</p>
                  <p className="text-sm text-gray-600 font-mono">sk-1234567890abcdef...</p>
                </div>
                <div className="flex space-x-2">
                  <Button variant="outline" size="sm">
                    Copy
                  </Button>
                  <Button variant="outline" size="sm">
                    Regenerate
                  </Button>
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );

  const renderWhatsAppSettings = () => (
    <div className="space-y-6">
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">Auto Reply</h4>
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Enable Auto Reply</p>
              <p className="text-sm text-gray-600">Automatically respond to incoming messages</p>
            </div>
            <Switch defaultChecked={whatsappSettings.autoReply} />
          </div>
          <div>
            <Label htmlFor="welcomeMessage">Welcome Message</Label>
            <Textarea
              id="welcomeMessage"
              defaultValue={whatsappSettings.welcomeMessage}
              placeholder="Enter welcome message"
              rows={3}
            />
          </div>
          <div>
            <Label htmlFor="awayMessage">Away Message</Label>
            <Textarea
              id="awayMessage"
              defaultValue={whatsappSettings.awayMessage}
              placeholder="Enter away message"
              rows={3}
            />
          </div>
        </div>
      </div>
      
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">Business Hours</h4>
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Enable Business Hours</p>
              <p className="text-sm text-gray-600">Set specific hours for auto replies</p>
            </div>
            <Switch defaultChecked={whatsappSettings.businessHours.enabled} />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <Label htmlFor="startTime">Start Time</Label>
              <Input
                id="startTime"
                type="time"
                defaultValue={whatsappSettings.businessHours.start}
              />
            </div>
            <div>
              <Label htmlFor="endTime">End Time</Label>
              <Input
                id="endTime"
                type="time"
                defaultValue={whatsappSettings.businessHours.end}
              />
            </div>
          </div>
        </div>
      </div>
      
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">Message Settings</h4>
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Read Receipts</p>
              <p className="text-sm text-gray-600">Show when messages are read</p>
            </div>
            <Switch defaultChecked={whatsappSettings.readReceipts} />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Typing Indicator</p>
              <p className="text-sm text-gray-600">Show typing indicator when responding</p>
            </div>
            <Switch defaultChecked={whatsappSettings.typingIndicator} />
          </div>
          <div>
            <Label htmlFor="maxResponseTime">Max Response Time (minutes)</Label>
            <Input
              id="maxResponseTime"
              type="number"
              defaultValue={whatsappSettings.maxResponseTime}
              min="1"
              max="60"
            />
          </div>
        </div>
      </div>
    </div>
  );

  const renderAISettings = () => (
    <div className="space-y-6">
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">AI Model</h4>
        <div className="space-y-3">
          <div>
            <Label htmlFor="aiModel">Model</Label>
            <select className="w-full rounded-md border border-gray-300 px-3 py-2">
              <option value="gpt-4">GPT-4 (Recommended)</option>
              <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
              <option value="claude-3">Claude 3</option>
            </select>
          </div>
          <div>
            <Label htmlFor="temperature">Creativity Level</Label>
            <input
              id="temperature"
              type="range"
              min="0"
              max="1"
              step="0.1"
              defaultValue={aiSettings.temperature}
              className="w-full"
            />
            <div className="flex justify-between text-sm text-gray-600">
              <span>Conservative</span>
              <span>Balanced</span>
              <span>Creative</span>
            </div>
          </div>
          <div>
            <Label htmlFor="maxTokens">Max Response Length</Label>
            <Input
              id="maxTokens"
              type="number"
              defaultValue={aiSettings.maxTokens}
              min="100"
              max="4000"
            />
          </div>
        </div>
      </div>
      
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">Behavior</h4>
        <div className="space-y-3">
          <div>
            <Label htmlFor="personality">Personality</Label>
            <select className="w-full rounded-md border border-gray-300 px-3 py-2">
              <option value="professional">Professional</option>
              <option value="friendly">Friendly</option>
              <option value="casual">Casual</option>
              <option value="formal">Formal</option>
            </select>
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Learning Enabled</p>
              <p className="text-sm text-gray-600">Allow AI to learn from conversations</p>
            </div>
            <Switch defaultChecked={aiSettings.learningEnabled} />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="font-medium">Fallback to Human</p>
              <p className="text-sm text-gray-600">Transfer complex queries to human agents</p>
            </div>
            <Switch defaultChecked={aiSettings.fallbackToHuman} />
          </div>
          <div>
            <Label htmlFor="contextMemory">Context Memory (messages)</Label>
            <Input
              id="contextMemory"
              type="number"
              defaultValue={aiSettings.contextMemory}
              min="1"
              max="50"
            />
          </div>
        </div>
      </div>
    </div>
  );

  const renderAppearanceSettings = () => (
    <div className="space-y-6">
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">Theme</h4>
        <div className="grid grid-cols-3 gap-4">
          <div className="flex flex-col items-center space-y-2">
            <div className="rounded-lg border-2 border-gray-200 p-4 hover:border-whatsapp-green cursor-pointer">
              <Sun className="h-6 w-6 text-gray-600" />
            </div>
            <span className="text-sm">Light</span>
          </div>
          <div className="flex flex-col items-center space-y-2">
            <div className="rounded-lg border-2 border-gray-200 p-4 hover:border-whatsapp-green cursor-pointer">
              <Moon className="h-6 w-6 text-gray-600" />
            </div>
            <span className="text-sm">Dark</span>
          </div>
          <div className="flex flex-col items-center space-y-2">
            <div className="rounded-lg border-2 border-whatsapp-green p-4 cursor-pointer">
              <Monitor className="h-6 w-6 text-gray-600" />
            </div>
            <span className="text-sm">System</span>
          </div>
        </div>
      </div>
      
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">Language & Region</h4>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <Label htmlFor="language">Language</Label>
            <select className="w-full rounded-md border border-gray-300 px-3 py-2">
              <option value="ar">العربية</option>
              <option value="en">English</option>
              <option value="fr">Français</option>
              <option value="es">Español</option>
            </select>
          </div>
          <div>
            <Label htmlFor="dateFormat">Date Format</Label>
            <select className="w-full rounded-md border border-gray-300 px-3 py-2">
              <option value="DD/MM/YYYY">DD/MM/YYYY</option>
              <option value="MM/DD/YYYY">MM/DD/YYYY</option>
              <option value="YYYY-MM-DD">YYYY-MM-DD</option>
            </select>
          </div>
          <div>
            <Label htmlFor="timeFormat">Time Format</Label>
            <select className="w-full rounded-md border border-gray-300 px-3 py-2">
              <option value="24h">24 Hour</option>
              <option value="12h">12 Hour</option>
            </select>
          </div>
          <div>
            <Label htmlFor="density">Display Density</Label>
            <select className="w-full rounded-md border border-gray-300 px-3 py-2">
              <option value="compact">Compact</option>
              <option value="comfortable">Comfortable</option>
              <option value="spacious">Spacious</option>
            </select>
          </div>
        </div>
      </div>
    </div>
  );

  const renderDataSettings = () => (
    <div className="space-y-6">
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">Data Export</h4>
        <div className="space-y-3">
          <div className="rounded-lg border border-gray-200 p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium">Export All Data</p>
                <p className="text-sm text-gray-600">Download all your data in JSON format</p>
              </div>
              <Button variant="outline">
                <Download className="mr-2 h-4 w-4" />
                Export
              </Button>
            </div>
          </div>
          <div className="rounded-lg border border-gray-200 p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium">Export Conversations</p>
                <p className="text-sm text-gray-600">Download conversation history</p>
              </div>
              <Button variant="outline">
                <Download className="mr-2 h-4 w-4" />
                Export
              </Button>
            </div>
          </div>
        </div>
      </div>
      
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900">Data Retention</h4>
        <div className="space-y-3">
          <div>
            <Label htmlFor="messageRetention">Message Retention (days)</Label>
            <select className="w-full rounded-md border border-gray-300 px-3 py-2">
              <option value="30">30 days</option>
              <option value="90">90 days</option>
              <option value="365">1 year</option>
              <option value="-1">Forever</option>
            </select>
          </div>
          <div>
            <Label htmlFor="analyticsRetention">Analytics Retention (days)</Label>
            <select className="w-full rounded-md border border-gray-300 px-3 py-2">
              <option value="90">90 days</option>
              <option value="365">1 year</option>
              <option value="730">2 years</option>
              <option value="-1">Forever</option>
            </select>
          </div>
        </div>
      </div>
      
      <div className="space-y-4">
        <h4 className="font-medium text-gray-900 text-red-600">Danger Zone</h4>
        <div className="rounded-lg border border-red-200 bg-red-50 p-4">
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium text-red-900">Delete All Data</p>
                <p className="text-sm text-red-700">Permanently delete all your data</p>
              </div>
              <Button variant="destructive">
                <Trash2 className="mr-2 h-4 w-4" />
                Delete
              </Button>
            </div>
            <div className="flex items-center justify-between">
              <div>
                <p className="font-medium text-red-900">Delete Account</p>
                <p className="text-sm text-red-700">Permanently delete your account</p>
              </div>
              <Button variant="destructive">
                <Trash2 className="mr-2 h-4 w-4" />
                Delete Account
              </Button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );

  const renderContent = () => {
    switch (activeSection) {
      case 'profile':
        return renderProfileSettings();
      case 'notifications':
        return renderNotificationSettings();
      case 'security':
        return renderSecuritySettings();
      case 'whatsapp':
        return renderWhatsAppSettings();
      case 'ai':
        return renderAISettings();
      case 'appearance':
        return renderAppearanceSettings();
      case 'data':
        return renderDataSettings();
      default:
        return renderProfileSettings();
    }
  };

  return (
    <div className="min-h-screen bg-gray-50/50">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Settings</h1>
              <p className="mt-2 text-gray-600">
                Manage your account settings and preferences.
              </p>
            </div>
            {unsavedChanges && (
              <div className="flex items-center space-x-3">
                <div className="flex items-center space-x-2 text-orange-600">
                  <AlertTriangle className="h-4 w-4" />
                  <span className="text-sm">Unsaved changes</span>
                </div>
                <Button className="bg-whatsapp-green hover:bg-whatsapp-green/90">
                  <Save className="mr-2 h-4 w-4" />
                  Save Changes
                </Button>
              </div>
            )}
          </div>
        </div>

        <div className="grid grid-cols-1 gap-8 lg:grid-cols-4">
          {/* Sidebar */}
          <div className="lg:col-span-1">
            <nav className="space-y-1">
              {settingsSections.map((section) => {
                const Icon = section.icon;
                return (
                  <button
                    key={section.id}
                    onClick={() => setActiveSection(section.id)}
                    className={cn(
                      'flex w-full items-center space-x-3 rounded-lg px-3 py-2 text-left text-sm font-medium transition-colors',
                      activeSection === section.id
                        ? 'bg-whatsapp-green text-white'
                        : 'text-gray-700 hover:bg-gray-100'
                    )}
                  >
                    <Icon className="h-5 w-5" />
                    <span>{section.label}</span>
                  </button>
                );
              })}
            </nav>
          </div>

          {/* Content */}
          <div className="lg:col-span-3">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center space-x-2">
                  {React.createElement(
                    settingsSections.find(s => s.id === activeSection)?.icon || SettingsIcon,
                    { className: 'h-5 w-5' }
                  )}
                  <span>{settingsSections.find(s => s.id === activeSection)?.label}</span>
                </CardTitle>
              </CardHeader>
              <CardContent>
                {renderContent()}
              </CardContent>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}
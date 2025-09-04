// User types
export interface User {
  id: string;
  email: string;
  name: string;
  avatar?: string;
  phone?: string;
  role: 'admin' | 'user';
  subscription?: Subscription;
  createdAt: string;
  updatedAt: string;
  isActive: boolean;
  lastLoginAt?: string;
  preferences: UserPreferences;
}

export interface UserPreferences {
  language: 'en' | 'ar';
  theme: 'light' | 'dark' | 'system';
  notifications: {
    email: boolean;
    push: boolean;
    sms: boolean;
  };
  timezone: string;
}

// Subscription types
export interface Subscription {
  id: string;
  userId: string;
  planId: string;
  plan: SubscriptionPlan;
  status: 'active' | 'inactive' | 'cancelled' | 'past_due' | 'trialing';
  currentPeriodStart: string;
  currentPeriodEnd: string;
  cancelAtPeriodEnd: boolean;
  stripeSubscriptionId?: string;
  paypalSubscriptionId?: string;
  createdAt: string;
  updatedAt: string;
}

export interface SubscriptionPlan {
  id: string;
  name: string;
  description: string;
  price: number;
  currency: string;
  interval: 'month' | 'year';
  features: PlanFeature[];
  limits: PlanLimits;
  isPopular?: boolean;
  stripePriceId?: string;
  paypalPlanId?: string;
}

export interface PlanFeature {
  id: string;
  name: string;
  description: string;
  included: boolean;
}

export interface PlanLimits {
  messagesPerMonth: number;
  whatsappAccounts: number;
  fileUploadsPerMonth: number;
  maxFileSize: number; // in MB
  aiResponsesPerMonth: number;
  customBranding: boolean;
  prioritySupport: boolean;
  apiAccess: boolean;
}

// WhatsApp types
export interface WhatsAppAccount {
  id: string;
  userId: string;
  phoneNumber: string;
  displayName: string;
  profilePicture?: string;
  status: 'connected' | 'disconnected' | 'connecting' | 'error';
  qrCode?: string;
  lastConnectedAt?: string;
  isActive: boolean;
  settings: WhatsAppSettings;
  createdAt: string;
  updatedAt: string;
}

export interface WhatsAppSettings {
  autoReply: boolean;
  businessHours: {
    enabled: boolean;
    timezone: string;
    schedule: {
      [key: string]: {
        start: string;
        end: string;
        enabled: boolean;
      };
    };
  };
  welcomeMessage: string;
  awayMessage: string;
  aiEnabled: boolean;
  fileProcessingEnabled: boolean;
  maxResponseTime: number; // in seconds
}

// Message types
export interface Message {
  id: string;
  whatsappAccountId: string;
  chatId: string;
  messageId: string;
  from: string;
  to: string;
  body: string;
  type: MessageType;
  timestamp: string;
  status: MessageStatus;
  direction: 'inbound' | 'outbound';
  media?: MediaAttachment;
  aiProcessed: boolean;
  aiResponse?: string;
  metadata?: Record<string, any>;
}

export type MessageType = 
  | 'text'
  | 'image'
  | 'video'
  | 'audio'
  | 'document'
  | 'location'
  | 'contact'
  | 'sticker';

export type MessageStatus = 
  | 'sent'
  | 'delivered'
  | 'read'
  | 'failed'
  | 'pending';

export interface MediaAttachment {
  id: string;
  filename: string;
  mimeType: string;
  size: number;
  url: string;
  thumbnailUrl?: string;
  caption?: string;
}

// Chat types
export interface Chat {
  id: string;
  whatsappAccountId: string;
  contactId: string;
  contact: Contact;
  lastMessage?: Message;
  unreadCount: number;
  isArchived: boolean;
  isPinned: boolean;
  tags: string[];
  assignedTo?: string;
  status: 'open' | 'closed' | 'pending';
  createdAt: string;
  updatedAt: string;
}

export interface Contact {
  id: string;
  phoneNumber: string;
  name?: string;
  profilePicture?: string;
  isBlocked: boolean;
  tags: string[];
  notes?: string;
  customFields?: Record<string, any>;
  createdAt: string;
  updatedAt: string;
}

// AI types
export interface AIResponse {
  id: string;
  messageId: string;
  prompt: string;
  response: string;
  model: string;
  tokensUsed: number;
  processingTime: number;
  confidence: number;
  createdAt: string;
}

export interface FileProcessingJob {
  id: string;
  userId: string;
  filename: string;
  fileType: string;
  fileSize: number;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress: number;
  result?: {
    extractedText?: string;
    summary?: string;
    keywords?: string[];
    entities?: any[];
  };
  error?: string;
  createdAt: string;
  updatedAt: string;
}

// Analytics types
export interface AnalyticsData {
  period: 'day' | 'week' | 'month' | 'year';
  startDate: string;
  endDate: string;
  metrics: {
    totalMessages: number;
    inboundMessages: number;
    outboundMessages: number;
    aiResponses: number;
    responseTime: {
      average: number;
      median: number;
    };
    activeChats: number;
    newContacts: number;
    fileUploads: number;
  };
  charts: {
    messagesOverTime: ChartDataPoint[];
    responseTimeOverTime: ChartDataPoint[];
    messageTypeDistribution: ChartDataPoint[];
    topContacts: ChartDataPoint[];
  };
}

export interface ChartDataPoint {
  label: string;
  value: number;
  date?: string;
}

// API types
export interface ApiResponse<T = any> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
  pagination?: {
    page: number;
    limit: number;
    total: number;
    totalPages: number;
  };
}

export interface PaginationParams {
  page?: number;
  limit?: number;
  sortBy?: string;
  sortOrder?: 'asc' | 'desc';
  search?: string;
  filters?: Record<string, any>;
}

// Form types
export interface LoginForm {
  email: string;
  password: string;
  rememberMe?: boolean;
}

export interface RegisterForm {
  name: string;
  email: string;
  password: string;
  confirmPassword: string;
  phone?: string;
  agreeToTerms: boolean;
}

export interface ProfileForm {
  name: string;
  email: string;
  phone?: string;
  avatar?: File;
  preferences: UserPreferences;
}

export interface WhatsAppAccountForm {
  phoneNumber: string;
  displayName: string;
  settings: WhatsAppSettings;
}

// Notification types
export interface Notification {
  id: string;
  userId: string;
  title: string;
  message: string;
  type: 'info' | 'success' | 'warning' | 'error';
  isRead: boolean;
  actionUrl?: string;
  createdAt: string;
}

// Webhook types
export interface WebhookEvent {
  id: string;
  type: string;
  data: any;
  timestamp: string;
  source: 'whatsapp' | 'stripe' | 'paypal' | 'system';
}

// Error types
export interface AppError {
  code: string;
  message: string;
  details?: any;
  timestamp: string;
}

// Theme types
export type Theme = 'light' | 'dark' | 'system';

// Language types
export type Language = 'en' | 'ar';

// Component props types
export interface BaseComponentProps {
  className?: string;
  children?: React.ReactNode;
}

export interface LoadingState {
  isLoading: boolean;
  error?: string | null;
}

export interface AsyncState<T> extends LoadingState {
  data?: T | null;
}
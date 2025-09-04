'use client';

import React, { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Search,
  Plus,
  MoreVertical,
  Phone,
  MessageCircle,
  Mail,
  Calendar,
  Filter,
  Download,
  Upload,
  Users,
  UserPlus,
  Edit,
  Trash2,
  Star,
  Clock
} from 'lucide-react';
import { cn } from '@/lib/utils';

const contactsData = [
  {
    id: 1,
    name: 'Ahmed Hassan',
    phone: '+201234567890',
    email: 'ahmed.hassan@email.com',
    lastMessage: 'Thank you for your help!',
    lastActive: '2 hours ago',
    messageCount: 45,
    status: 'online',
    tags: ['VIP', 'Customer'],
    avatar: 'AH',
    starred: true
  },
  {
    id: 2,
    name: 'Sarah Johnson',
    phone: '+1234567890',
    email: 'sarah.j@email.com',
    lastMessage: 'When will my order arrive?',
    lastActive: '1 hour ago',
    messageCount: 38,
    status: 'online',
    tags: ['Customer'],
    avatar: 'SJ',
    starred: false
  },
  {
    id: 3,
    name: 'Mohamed Ali',
    phone: '+201987654321',
    email: 'mohamed.ali@email.com',
    lastMessage: 'Perfect, thanks!',
    lastActive: '30 minutes ago',
    messageCount: 32,
    status: 'away',
    tags: ['Lead'],
    avatar: 'MA',
    starred: true
  },
  {
    id: 4,
    name: 'Lisa Chen',
    phone: '+8612345678',
    email: 'lisa.chen@email.com',
    lastMessage: 'I need technical support',
    lastActive: '4 hours ago',
    messageCount: 28,
    status: 'offline',
    tags: ['Support'],
    avatar: 'LC',
    starred: false
  },
  {
    id: 5,
    name: 'Omar Khaled',
    phone: '+201555666777',
    email: 'omar.khaled@email.com',
    lastMessage: 'Great service!',
    lastActive: '1 day ago',
    messageCount: 25,
    status: 'offline',
    tags: ['Customer', 'VIP'],
    avatar: 'OK',
    starred: false
  },
  {
    id: 6,
    name: 'Emma Wilson',
    phone: '+4412345678',
    email: 'emma.wilson@email.com',
    lastMessage: 'Can you send me the invoice?',
    lastActive: '3 hours ago',
    messageCount: 19,
    status: 'away',
    tags: ['Customer'],
    avatar: 'EW',
    starred: true
  }
];

const filterOptions = [
  { label: 'All Contacts', value: 'all', count: contactsData.length },
  { label: 'Online', value: 'online', count: contactsData.filter(c => c.status === 'online').length },
  { label: 'Starred', value: 'starred', count: contactsData.filter(c => c.starred).length },
  { label: 'VIP', value: 'vip', count: contactsData.filter(c => c.tags.includes('VIP')).length },
  { label: 'Customers', value: 'customers', count: contactsData.filter(c => c.tags.includes('Customer')).length },
  { label: 'Leads', value: 'leads', count: contactsData.filter(c => c.tags.includes('Lead')).length }
];

const getStatusColor = (status: string) => {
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
};

const getTagColor = (tag: string) => {
  switch (tag) {
    case 'VIP':
      return 'bg-purple-100 text-purple-800';
    case 'Customer':
      return 'bg-blue-100 text-blue-800';
    case 'Lead':
      return 'bg-green-100 text-green-800';
    case 'Support':
      return 'bg-orange-100 text-orange-800';
    default:
      return 'bg-gray-100 text-gray-800';
  }
};

export default function ContactsPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedFilter, setSelectedFilter] = useState('all');
  const [selectedContacts, setSelectedContacts] = useState<number[]>([]);

  const filteredContacts = contactsData.filter(contact => {
    const matchesSearch = contact.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
                         contact.phone.includes(searchQuery) ||
                         contact.email.toLowerCase().includes(searchQuery.toLowerCase());
    
    const matchesFilter = (() => {
      switch (selectedFilter) {
        case 'online':
          return contact.status === 'online';
        case 'starred':
          return contact.starred;
        case 'vip':
          return contact.tags.includes('VIP');
        case 'customers':
          return contact.tags.includes('Customer');
        case 'leads':
          return contact.tags.includes('Lead');
        default:
          return true;
      }
    })();

    return matchesSearch && matchesFilter;
  });

  const toggleContactSelection = (contactId: number) => {
    setSelectedContacts(prev => 
      prev.includes(contactId) 
        ? prev.filter(id => id !== contactId)
        : [...prev, contactId]
    );
  };

  const selectAllContacts = () => {
    setSelectedContacts(filteredContacts.map(c => c.id));
  };

  const clearSelection = () => {
    setSelectedContacts([]);
  };

  return (
    <div className="min-h-screen bg-gray-50/50">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Contacts</h1>
              <p className="mt-2 text-gray-600">
                Manage your WhatsApp contacts and customer relationships.
              </p>
            </div>
            <div className="flex gap-3">
              <Button variant="outline" size="sm">
                <Upload className="mr-2 h-4 w-4" />
                Import
              </Button>
              <Button variant="outline" size="sm">
                <Download className="mr-2 h-4 w-4" />
                Export
              </Button>
              <Button size="sm" className="bg-whatsapp-green hover:bg-whatsapp-green/90">
                <Plus className="mr-2 h-4 w-4" />
                Add Contact
              </Button>
            </div>
          </div>
        </div>

        {/* Search and Filters */}
        <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <Input
              placeholder="Search contacts by name, phone, or email..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10"
            />
          </div>
          <div className="flex gap-2">
            {filterOptions.map((option) => (
              <Button
                key={option.value}
                variant={selectedFilter === option.value ? 'default' : 'outline'}
                size="sm"
                onClick={() => setSelectedFilter(option.value)}
                className={cn(
                  selectedFilter === option.value && 'bg-whatsapp-green hover:bg-whatsapp-green/90'
                )}
              >
                {option.label}
                <span className="ml-1 rounded-full bg-white/20 px-1.5 py-0.5 text-xs">
                  {option.count}
                </span>
              </Button>
            ))}
          </div>
        </div>

        {/* Bulk Actions */}
        {selectedContacts.length > 0 && (
          <div className="mb-6 rounded-lg border border-blue-200 bg-blue-50 p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-3">
                <span className="text-sm font-medium text-blue-900">
                  {selectedContacts.length} contact(s) selected
                </span>
                <Button variant="ghost" size="sm" onClick={clearSelection}>
                  Clear
                </Button>
              </div>
              <div className="flex gap-2">
                <Button variant="outline" size="sm">
                  <MessageCircle className="mr-2 h-4 w-4" />
                  Send Message
                </Button>
                <Button variant="outline" size="sm">
                  <Star className="mr-2 h-4 w-4" />
                  Add to Starred
                </Button>
                <Button variant="outline" size="sm">
                  <Trash2 className="mr-2 h-4 w-4" />
                  Delete
                </Button>
              </div>
            </div>
          </div>
        )}

        {/* Contacts Grid */}
        <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
          {filteredContacts.map((contact) => (
            <Card key={contact.id} className="group hover:shadow-md transition-shadow">
              <CardContent className="p-6">
                <div className="flex items-start justify-between">
                  <div className="flex items-center space-x-3">
                    <input
                      type="checkbox"
                      checked={selectedContacts.includes(contact.id)}
                      onChange={() => toggleContactSelection(contact.id)}
                      className="rounded border-gray-300 text-whatsapp-green focus:ring-whatsapp-green"
                    />
                    <div className="relative">
                      <div className="flex h-12 w-12 items-center justify-center rounded-full bg-whatsapp-green text-white font-medium">
                        {contact.avatar}
                      </div>
                      <div className={cn(
                        'absolute -bottom-1 -right-1 h-4 w-4 rounded-full border-2 border-white',
                        getStatusColor(contact.status)
                      )} />
                    </div>
                  </div>
                  <div className="flex items-center space-x-2">
                    {contact.starred && (
                      <Star className="h-4 w-4 fill-yellow-400 text-yellow-400" />
                    )}
                    <Button variant="ghost" size="sm">
                      <MoreVertical className="h-4 w-4" />
                    </Button>
                  </div>
                </div>

                <div className="mt-4">
                  <h3 className="font-semibold text-gray-900">{contact.name}</h3>
                  <div className="mt-2 space-y-1">
                    <div className="flex items-center text-sm text-gray-600">
                      <Phone className="mr-2 h-3 w-3" />
                      {contact.phone}
                    </div>
                    <div className="flex items-center text-sm text-gray-600">
                      <Mail className="mr-2 h-3 w-3" />
                      {contact.email}
                    </div>
                    <div className="flex items-center text-sm text-gray-600">
                      <Clock className="mr-2 h-3 w-3" />
                      {contact.lastActive}
                    </div>
                  </div>

                  <div className="mt-3">
                    <p className="text-sm text-gray-600 line-clamp-2">
                      {contact.lastMessage}
                    </p>
                  </div>

                  <div className="mt-3 flex flex-wrap gap-1">
                    {contact.tags.map((tag) => (
                      <span
                        key={tag}
                        className={cn(
                          'rounded-full px-2 py-1 text-xs font-medium',
                          getTagColor(tag)
                        )}
                      >
                        {tag}
                      </span>
                    ))}
                  </div>

                  <div className="mt-4 flex items-center justify-between">
                    <div className="text-sm text-gray-600">
                      {contact.messageCount} messages
                    </div>
                    <div className="flex gap-2">
                      <Button variant="outline" size="sm">
                        <MessageCircle className="h-4 w-4" />
                      </Button>
                      <Button variant="outline" size="sm">
                        <Edit className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>

        {/* Empty State */}
        {filteredContacts.length === 0 && (
          <div className="text-center py-12">
            <Users className="mx-auto h-12 w-12 text-gray-400" />
            <h3 className="mt-4 text-lg font-medium text-gray-900">No contacts found</h3>
            <p className="mt-2 text-gray-600">
              {searchQuery ? 'Try adjusting your search terms.' : 'Get started by adding your first contact.'}
            </p>
            <Button className="mt-4 bg-whatsapp-green hover:bg-whatsapp-green/90">
              <UserPlus className="mr-2 h-4 w-4" />
              Add Contact
            </Button>
          </div>
        )}

        {/* Quick Actions */}
        <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Button variant="outline" className="h-auto p-4">
            <div className="text-center">
              <UserPlus className="mx-auto h-6 w-6 mb-2" />
              <div className="font-medium">Add Contact</div>
              <div className="text-sm text-gray-600">Create new contact</div>
            </div>
          </Button>
          <Button variant="outline" className="h-auto p-4">
            <div className="text-center">
              <Upload className="mx-auto h-6 w-6 mb-2" />
              <div className="font-medium">Import Contacts</div>
              <div className="text-sm text-gray-600">From CSV or Excel</div>
            </div>
          </Button>
          <Button variant="outline" className="h-auto p-4">
            <div className="text-center">
              <MessageCircle className="mx-auto h-6 w-6 mb-2" />
              <div className="font-medium">Broadcast Message</div>
              <div className="text-sm text-gray-600">Send to multiple contacts</div>
            </div>
          </Button>
          <Button variant="outline" className="h-auto p-4">
            <div className="text-center">
              <Filter className="mx-auto h-6 w-6 mb-2" />
              <div className="font-medium">Advanced Filters</div>
              <div className="text-sm text-gray-600">Custom contact filters</div>
            </div>
          </Button>
        </div>
      </div>
    </div>
  );
}
'use client';

import React, { useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Upload,
  FileText,
  Image,
  File,
  Download,
  Trash2,
  Eye,
  Search,
  Filter,
  MoreVertical,
  Calendar,
  User,
  HardDrive,
  CheckCircle,
  Clock,
  AlertCircle,
  Folder,
  Plus,
  Grid,
  List,
  SortAsc,
  Share
} from 'lucide-react';
import { cn } from '@/lib/utils';

const documentsData = [
  {
    id: 1,
    name: 'Product Catalog 2024.pdf',
    type: 'pdf',
    size: '2.4 MB',
    uploadedAt: '2024-01-15',
    uploadedBy: 'Ahmed Hassan',
    status: 'processed',
    downloads: 45,
    category: 'Marketing',
    tags: ['catalog', 'products', '2024']
  },
  {
    id: 2,
    name: 'Customer Support Guide.docx',
    type: 'docx',
    size: '1.8 MB',
    uploadedAt: '2024-01-14',
    uploadedBy: 'Sarah Johnson',
    status: 'processing',
    downloads: 23,
    category: 'Support',
    tags: ['guide', 'support', 'help']
  },
  {
    id: 3,
    name: 'Sales Report Q1.xlsx',
    type: 'xlsx',
    size: '856 KB',
    uploadedAt: '2024-01-13',
    uploadedBy: 'Mohamed Ali',
    status: 'processed',
    downloads: 67,
    category: 'Reports',
    tags: ['sales', 'q1', 'report']
  },
  {
    id: 4,
    name: 'Company Logo.png',
    type: 'png',
    size: '245 KB',
    uploadedAt: '2024-01-12',
    uploadedBy: 'Lisa Chen',
    status: 'processed',
    downloads: 89,
    category: 'Assets',
    tags: ['logo', 'branding', 'image']
  },
  {
    id: 5,
    name: 'Privacy Policy.pdf',
    type: 'pdf',
    size: '1.2 MB',
    uploadedAt: '2024-01-11',
    uploadedBy: 'Omar Khaled',
    status: 'failed',
    downloads: 12,
    category: 'Legal',
    tags: ['privacy', 'policy', 'legal']
  },
  {
    id: 6,
    name: 'Training Materials.zip',
    type: 'zip',
    size: '15.7 MB',
    uploadedAt: '2024-01-10',
    uploadedBy: 'Emma Wilson',
    status: 'processed',
    downloads: 34,
    category: 'Training',
    tags: ['training', 'materials', 'education']
  }
];

const categories = [
  { label: 'All Documents', value: 'all', count: documentsData.length },
  { label: 'Marketing', value: 'marketing', count: documentsData.filter(d => d.category === 'Marketing').length },
  { label: 'Support', value: 'support', count: documentsData.filter(d => d.category === 'Support').length },
  { label: 'Reports', value: 'reports', count: documentsData.filter(d => d.category === 'Reports').length },
  { label: 'Assets', value: 'assets', count: documentsData.filter(d => d.category === 'Assets').length },
  { label: 'Legal', value: 'legal', count: documentsData.filter(d => d.category === 'Legal').length },
  { label: 'Training', value: 'training', count: documentsData.filter(d => d.category === 'Training').length }
];

const getFileIcon = (type: string) => {
  switch (type) {
    case 'pdf':
      return <FileText className="h-8 w-8 text-red-600" />;
    case 'docx':
      return <FileText className="h-8 w-8 text-blue-600" />;
    case 'xlsx':
      return <FileText className="h-8 w-8 text-green-600" />;
    case 'png':
    case 'jpg':
    case 'jpeg':
      return <Image className="h-8 w-8 text-purple-600" />;
    default:
      return <File className="h-8 w-8 text-gray-600" />;
  }
};

const getStatusColor = (status: string) => {
  switch (status) {
    case 'processed':
      return 'text-green-600';
    case 'processing':
      return 'text-blue-600';
    case 'failed':
      return 'text-red-600';
    default:
      return 'text-gray-600';
  }
};

const getStatusIcon = (status: string) => {
  switch (status) {
    case 'processed':
      return <CheckCircle className="h-4 w-4 text-green-600" />;
    case 'processing':
      return <Clock className="h-4 w-4 text-blue-600 animate-spin" />;
    case 'failed':
      return <AlertCircle className="h-4 w-4 text-red-600" />;
    default:
      return <Clock className="h-4 w-4 text-gray-600" />;
  }
};

const storageStats = {
  used: 45.7,
  total: 100,
  files: documentsData.length,
  folders: 8
};

export default function DocumentsPage() {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('all');
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [selectedDocuments, setSelectedDocuments] = useState<number[]>([]);
  const [sortBy, setSortBy] = useState('date');

  const filteredDocuments = documentsData.filter(doc => {
    const matchesSearch = doc.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
                         doc.tags.some(tag => tag.toLowerCase().includes(searchQuery.toLowerCase()));
    
    const matchesCategory = selectedCategory === 'all' || 
                           doc.category.toLowerCase() === selectedCategory;

    return matchesSearch && matchesCategory;
  });

  const toggleDocumentSelection = (docId: number) => {
    setSelectedDocuments(prev => 
      prev.includes(docId) 
        ? prev.filter(id => id !== docId)
        : [...prev, docId]
    );
  };

  const selectAllDocuments = () => {
    setSelectedDocuments(filteredDocuments.map(d => d.id));
  };

  const clearSelection = () => {
    setSelectedDocuments([]);
  };

  return (
    <div className="min-h-screen bg-gray-50/50">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900">Documents</h1>
              <p className="mt-2 text-gray-600">
                Manage and organize your WhatsApp business documents.
              </p>
            </div>
            <div className="flex gap-3">
              <Button variant="outline" size="sm">
                <Folder className="mr-2 h-4 w-4" />
                New Folder
              </Button>
              <Button size="sm" className="bg-whatsapp-green hover:bg-whatsapp-green/90">
                <Upload className="mr-2 h-4 w-4" />
                Upload Files
              </Button>
            </div>
          </div>
        </div>

        {/* Storage Stats */}
        <Card className="mb-6">
          <CardContent className="p-6">
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-4">
              <div>
                <div className="flex items-center space-x-2">
                  <HardDrive className="h-5 w-5 text-gray-600" />
                  <span className="text-sm font-medium text-gray-600">Storage Used</span>
                </div>
                <div className="mt-2">
                  <div className="flex items-center justify-between text-sm">
                    <span>{storageStats.used} GB</span>
                    <span className="text-gray-500">of {storageStats.total} GB</span>
                  </div>
                  <div className="mt-1 h-2 rounded-full bg-gray-200">
                    <div
                      className="h-2 rounded-full bg-whatsapp-green"
                      style={{ width: `${(storageStats.used / storageStats.total) * 100}%` }}
                    />
                  </div>
                </div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-gray-900">{storageStats.files}</div>
                <div className="text-sm text-gray-600">Total Files</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-gray-900">{storageStats.folders}</div>
                <div className="text-sm text-gray-600">Folders</div>
              </div>
              <div className="text-center">
                <div className="text-2xl font-bold text-gray-900">
                  {documentsData.reduce((sum, doc) => sum + doc.downloads, 0)}
                </div>
                <div className="text-sm text-gray-600">Total Downloads</div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Search and Filters */}
        <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-center">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-gray-400" />
            <Input
              placeholder="Search documents by name or tags..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10"
            />
          </div>
          <div className="flex gap-2">
            {categories.map((category) => (
              <Button
                key={category.value}
                variant={selectedCategory === category.value ? 'default' : 'outline'}
                size="sm"
                onClick={() => setSelectedCategory(category.value)}
                className={cn(
                  selectedCategory === category.value && 'bg-whatsapp-green hover:bg-whatsapp-green/90'
                )}
              >
                {category.label}
                <span className="ml-1 rounded-full bg-white/20 px-1.5 py-0.5 text-xs">
                  {category.count}
                </span>
              </Button>
            ))}
          </div>
        </div>

        {/* View Controls */}
        <div className="mb-6 flex items-center justify-between">
          <div className="flex items-center space-x-4">
            <div className="flex rounded-lg border border-gray-300 bg-white">
              <Button
                variant={viewMode === 'grid' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('grid')}
                className={cn(
                  'rounded-none rounded-l-lg',
                  viewMode === 'grid' && 'bg-whatsapp-green hover:bg-whatsapp-green/90'
                )}
              >
                <Grid className="h-4 w-4" />
              </Button>
              <Button
                variant={viewMode === 'list' ? 'default' : 'ghost'}
                size="sm"
                onClick={() => setViewMode('list')}
                className={cn(
                  'rounded-none rounded-r-lg',
                  viewMode === 'list' && 'bg-whatsapp-green hover:bg-whatsapp-green/90'
                )}
              >
                <List className="h-4 w-4" />
              </Button>
            </div>
            <select
              className="rounded-md border border-gray-300 px-3 py-1.5 text-sm"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
            >
              <option value="date">Sort by Date</option>
              <option value="name">Sort by Name</option>
              <option value="size">Sort by Size</option>
              <option value="downloads">Sort by Downloads</option>
            </select>
          </div>
          
          {selectedDocuments.length > 0 && (
            <div className="flex items-center space-x-3">
              <span className="text-sm font-medium text-gray-700">
                {selectedDocuments.length} selected
              </span>
              <Button variant="outline" size="sm">
                <Download className="mr-2 h-4 w-4" />
                Download
              </Button>
              <Button variant="outline" size="sm">
                <Share className="mr-2 h-4 w-4" />
                Share
              </Button>
              <Button variant="outline" size="sm">
                <Trash2 className="mr-2 h-4 w-4" />
                Delete
              </Button>
              <Button variant="ghost" size="sm" onClick={clearSelection}>
                Clear
              </Button>
            </div>
          )}
        </div>

        {/* Documents Grid/List */}
        {viewMode === 'grid' ? (
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            {filteredDocuments.map((doc) => (
              <Card key={doc.id} className="group hover:shadow-md transition-shadow">
                <CardContent className="p-6">
                  <div className="flex items-start justify-between">
                    <input
                      type="checkbox"
                      checked={selectedDocuments.includes(doc.id)}
                      onChange={() => toggleDocumentSelection(doc.id)}
                      className="rounded border-gray-300 text-whatsapp-green focus:ring-whatsapp-green"
                    />
                    <Button variant="ghost" size="sm">
                      <MoreVertical className="h-4 w-4" />
                    </Button>
                  </div>

                  <div className="mt-4 text-center">
                    {getFileIcon(doc.type)}
                    <h3 className="mt-3 font-medium text-gray-900 line-clamp-2">{doc.name}</h3>
                    <p className="mt-1 text-sm text-gray-600">{doc.size}</p>
                  </div>

                  <div className="mt-4 space-y-2">
                    <div className="flex items-center justify-between text-xs text-gray-500">
                      <span>Status</span>
                      <div className="flex items-center space-x-1">
                        {getStatusIcon(doc.status)}
                        <span className={cn('capitalize', getStatusColor(doc.status))}>
                          {doc.status}
                        </span>
                      </div>
                    </div>
                    <div className="flex items-center justify-between text-xs text-gray-500">
                      <span>Downloads</span>
                      <span>{doc.downloads}</span>
                    </div>
                    <div className="flex items-center justify-between text-xs text-gray-500">
                      <span>Uploaded</span>
                      <span>{doc.uploadedAt}</span>
                    </div>
                  </div>

                  <div className="mt-3 flex flex-wrap gap-1">
                    {doc.tags.slice(0, 2).map((tag) => (
                      <span
                        key={tag}
                        className="rounded-full bg-gray-100 px-2 py-1 text-xs text-gray-600"
                      >
                        {tag}
                      </span>
                    ))}
                    {doc.tags.length > 2 && (
                      <span className="rounded-full bg-gray-100 px-2 py-1 text-xs text-gray-600">
                        +{doc.tags.length - 2}
                      </span>
                    )}
                  </div>

                  <div className="mt-4 flex gap-2">
                    <Button variant="outline" size="sm" className="flex-1">
                      <Eye className="mr-2 h-3 w-3" />
                      View
                    </Button>
                    <Button variant="outline" size="sm" className="flex-1">
                      <Download className="mr-2 h-3 w-3" />
                      Download
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        ) : (
          <Card>
            <CardContent className="p-0">
              <div className="overflow-x-auto">
                <table className="w-full">
                  <thead className="border-b border-gray-200 bg-gray-50">
                    <tr>
                      <th className="px-6 py-3 text-left">
                        <input
                          type="checkbox"
                          onChange={selectAllDocuments}
                          className="rounded border-gray-300 text-whatsapp-green focus:ring-whatsapp-green"
                        />
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                        Name
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                        Size
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                        Status
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                        Uploaded
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                        Downloads
                      </th>
                      <th className="px-6 py-3 text-left text-xs font-medium uppercase tracking-wider text-gray-500">
                        Actions
                      </th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-200 bg-white">
                    {filteredDocuments.map((doc) => (
                      <tr key={doc.id} className="hover:bg-gray-50">
                        <td className="px-6 py-4">
                          <input
                            type="checkbox"
                            checked={selectedDocuments.includes(doc.id)}
                            onChange={() => toggleDocumentSelection(doc.id)}
                            className="rounded border-gray-300 text-whatsapp-green focus:ring-whatsapp-green"
                          />
                        </td>
                        <td className="px-6 py-4">
                          <div className="flex items-center space-x-3">
                            {getFileIcon(doc.type)}
                            <div>
                              <div className="font-medium text-gray-900">{doc.name}</div>
                              <div className="text-sm text-gray-500">{doc.category}</div>
                            </div>
                          </div>
                        </td>
                        <td className="px-6 py-4 text-sm text-gray-900">{doc.size}</td>
                        <td className="px-6 py-4">
                          <div className="flex items-center space-x-1">
                            {getStatusIcon(doc.status)}
                            <span className={cn('text-sm capitalize', getStatusColor(doc.status))}>
                              {doc.status}
                            </span>
                          </div>
                        </td>
                        <td className="px-6 py-4 text-sm text-gray-900">{doc.uploadedAt}</td>
                        <td className="px-6 py-4 text-sm text-gray-900">{doc.downloads}</td>
                        <td className="px-6 py-4">
                          <div className="flex items-center space-x-2">
                            <Button variant="ghost" size="sm">
                              <Eye className="h-4 w-4" />
                            </Button>
                            <Button variant="ghost" size="sm">
                              <Download className="h-4 w-4" />
                            </Button>
                            <Button variant="ghost" size="sm">
                              <Share className="h-4 w-4" />
                            </Button>
                            <Button variant="ghost" size="sm">
                              <MoreVertical className="h-4 w-4" />
                            </Button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Empty State */}
        {filteredDocuments.length === 0 && (
          <div className="text-center py-12">
            <FileText className="mx-auto h-12 w-12 text-gray-400" />
            <h3 className="mt-4 text-lg font-medium text-gray-900">No documents found</h3>
            <p className="mt-2 text-gray-600">
              {searchQuery ? 'Try adjusting your search terms.' : 'Get started by uploading your first document.'}
            </p>
            <Button className="mt-4 bg-whatsapp-green hover:bg-whatsapp-green/90">
              <Upload className="mr-2 h-4 w-4" />
              Upload Document
            </Button>
          </div>
        )}
      </div>
    </div>
  );
}
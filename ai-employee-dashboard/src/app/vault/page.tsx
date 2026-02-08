'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import {
  FileText,
  Folder,
  Search,
  Mail,
  MessageSquare,
  DollarSign,
  ArrowLeft,
  AlertTriangle,
  Loader2,
  RefreshCw,
  ChevronRight,
  Home,
  Check,
  X,
  Eye,
  CheckCircle2,
  XCircle,
  Clock,
  Twitter,
  Linkedin,
  FileCheck,
  MoveRight
} from 'lucide-react';

interface VaultFolder {
  name: string;
  fileCount: number;
  lastModified: string;
  description?: string;
}

interface VaultFile {
  id: string;
  name: string;
  type: 'folder' | 'file';
  extension?: string;
  size: string;
  modified: string;
  category: string;
  folder: string;
  content?: string;
  frontmatter?: Record<string, string>;
}

export default function VaultBrowser() {
  const [folders, setFolders] = useState<VaultFolder[]>([]);
  const [currentFolder, setCurrentFolder] = useState<string | null>(null);
  const [files, setFiles] = useState<VaultFile[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [selectedFile, setSelectedFile] = useState<VaultFile | null>(null);
  const [fileContent, setFileContent] = useState<string | null>(null);
  const [actionLoading, setActionLoading] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<'grid' | 'list'>('grid');
  const [lastUpdated, setLastUpdated] = useState<number>(Date.now());

  // Fetch folders on mount
  useEffect(() => {
    fetchFolders();
  }, []);

  // Fetch files when folder changes
  useEffect(() => {
    if (currentFolder) {
      fetchFolderContents(currentFolder);
    }
  }, [currentFolder]);

  // Set up auto-refresh every 30 seconds when a folder is selected
  useEffect(() => {
    if (!currentFolder) return;

    const interval = setInterval(() => {
      fetchFolderContents(currentFolder);
    }, 30000); // 30 seconds

    return () => clearInterval(interval);
  }, [currentFolder]);

  // Clear messages
  const clearMessages = () => {
    setTimeout(() => {
      setError(null);
      setSuccess(null);
    }, 5000);
  };

  const fetchFolders = async () => {
    try {
      setLoading(true);
      const response = await fetch('/api/vault?action=folders');
      const data = await response.json();
      if (data.folders) {
        setFolders(data.folders);
      }
      setError(null);
    } catch (err) {
      console.error('Failed to fetch folders:', err);
      setError(err instanceof Error ? err.message : 'Failed to fetch folders');
    } finally {
      setLoading(false);
    }
  };

  const fetchFolderContents = async (folderName: string) => {
    try {
      setLoading(true);
      const response = await fetch(`/api/vault?action=folder&folder=${encodeURIComponent(folderName)}`);
      const data = await response.json();
      if (data.items) {
        setFiles(data.items);
      }
      setError(null);
    } catch (err) {
      console.error('Failed to fetch folder contents:', err);
      setError(err instanceof Error ? err.message : 'Failed to fetch folder contents');
    } finally {
      setLoading(false);
    }
  };

  // Fetch file content
  const fetchFileContent = async (file: VaultFile) => {
    try {
      const response = await fetch(`/api/vault?action=file&folder=${encodeURIComponent(file.folder)}&file=${encodeURIComponent(file.name)}`);
      const data = await response.json();
      if (data.content) {
        setFileContent(data.content);
      }
    } catch (err) {
      console.error('Failed to fetch file content:', err);
      setFileContent('Failed to load file content');
    }
  };

  // Handle file click
  const handleFileClick = async (file: VaultFile) => {
    setSelectedFile(file);
    setFileContent(null);
    await fetchFileContent(file);
  };

  // Approve a file
  const handleApprove = async (file: VaultFile) => {
    setActionLoading(file.id);
    try {
      const response = await fetch('/api/vault/move', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          filename: file.name,
          fromFolder: file.folder,
          toFolder: 'Approved',
          updateFrontmatter: true
        })
      });

      const data = await response.json();

      if (data.success) {
        setSuccess(`Approved: ${file.name}`);
        // Refresh folder contents
        if (currentFolder) {
          fetchFolderContents(currentFolder);
        }
        setSelectedFile(null);
        clearMessages();
      } else {
        setError(data.message || 'Failed to approve');
        clearMessages();
      }
    } catch {
      setError('Failed to approve file');
      clearMessages();
    } finally {
      setActionLoading(null);
    }
  };

  // Reject a file
  const handleReject = async (file: VaultFile) => {
    setActionLoading(file.id);
    try {
      const response = await fetch('/api/vault/move', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          filename: file.name,
          fromFolder: file.folder,
          toFolder: 'Rejected',
          updateFrontmatter: true
        })
      });

      const data = await response.json();

      if (data.success) {
        setSuccess(`Rejected: ${file.name}`);
        if (currentFolder) {
          fetchFolderContents(currentFolder);
        }
        setSelectedFile(null);
        clearMessages();
      } else {
        setError(data.message || 'Failed to reject');
        clearMessages();
      }
    } catch {
      setError('Failed to reject file');
      clearMessages();
    } finally {
      setActionLoading(null);
    }
  };

  // Move to Done
  const handleMarkDone = async (file: VaultFile) => {
    setActionLoading(file.id);
    try {
      const response = await fetch('/api/vault/move', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          filename: file.name,
          fromFolder: file.folder,
          toFolder: 'Done',
          updateFrontmatter: true
        })
      });

      const data = await response.json();

      if (data.success) {
        setSuccess(`Moved to Done: ${file.name}`);
        if (currentFolder) {
          fetchFolderContents(currentFolder);
        }
        setSelectedFile(null);
        clearMessages();
      } else {
        setError(data.message || 'Failed to move');
        clearMessages();
      }
    } catch {
      setError('Failed to move file');
      clearMessages();
    } finally {
      setActionLoading(null);
    }
  };

  const getCategoryColor = (category: string) => {
    const colors: Record<string, string> = {
      'inbox': 'bg-blue-500/10 text-blue-400 border-blue-500/20',
      'needs-action': 'bg-yellow-500/10 text-yellow-400 border-yellow-500/20',
      'needs_action': 'bg-yellow-500/10 text-yellow-400 border-yellow-500/20',
      'done': 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
      'plans': 'bg-purple-500/10 text-purple-400 border-purple-500/20',
      'logs': 'bg-gray-500/10 text-gray-400 border-gray-500/20',
      'pending-approval': 'bg-amber-500/10 text-amber-400 border-amber-500/20',
      'pending_approval': 'bg-amber-500/10 text-amber-400 border-amber-500/20',
      'approved': 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
      'rejected': 'bg-red-500/10 text-red-400 border-red-500/20',
      'briefings': 'bg-indigo-500/10 text-indigo-400 border-indigo-500/20',
      'accounting': 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
      'in-progress': 'bg-blue-500/10 text-blue-400 border-blue-500/20',
      'in_progress': 'bg-blue-500/10 text-blue-400 border-blue-500/20',
      'failed': 'bg-red-500/10 text-red-400 border-red-500/20',
    };
    return colors[category.toLowerCase()] || 'bg-gray-500/10 text-gray-400 border-gray-500/20';
  };

  const getFolderIcon = (name: string) => {
    const lowerName = name.toLowerCase();
    if (lowerName.includes('email') || lowerName === 'inbox') return <Mail className="h-5 w-5 text-blue-400" />;
    if (lowerName.includes('whatsapp')) return <MessageSquare className="h-5 w-5 text-green-400" />;
    if (lowerName.includes('accounting') || lowerName.includes('transaction')) return <DollarSign className="h-5 w-5 text-emerald-400" />;
    if (lowerName.includes('approved')) return <CheckCircle2 className="h-5 w-5 text-emerald-400" />;
    if (lowerName.includes('rejected') || lowerName.includes('failed')) return <XCircle className="h-5 w-5 text-red-400" />;
    if (lowerName.includes('pending')) return <Clock className="h-5 w-5 text-amber-400" />;
    if (lowerName.includes('done')) return <FileCheck className="h-5 w-5 text-emerald-400" />;
    if (lowerName.includes('needs_action') || lowerName.includes('needs-action')) return <AlertTriangle className="h-5 w-5 text-yellow-400" />;
    return <Folder className="h-5 w-5 text-[#d4a574]" />;
  };

  const getFileIcon = (file: VaultFile) => {
    const name = file.name.toLowerCase();
    if (name.includes('twitter') || name.includes('tweet')) return <Twitter className="h-5 w-5 text-[#1DA1F2]" />;
    if (name.includes('linkedin')) return <Linkedin className="h-5 w-5 text-[#0A66C2]" />;
    if (name.includes('email')) return <Mail className="h-5 w-5 text-blue-400" />;
    return <FileText className="h-5 w-5 text-gray-400" />;
  };

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);
    return date.toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const canApprove = (folder: string) => {
    const approvableFolders = ['Pending_Approval', 'Needs_Action', 'In_Progress'];
    return approvableFolders.includes(folder);
  };

  // Filter items based on search
  const filteredItems = currentFolder
    ? files.filter(file => file.name.toLowerCase().includes(searchTerm.toLowerCase()))
    : folders.filter(folder => folder.name.toLowerCase().includes(searchTerm.toLowerCase()));

  return (
    <div className="min-h-screen bg-[#0a0a0a] p-4 md:p-6">
      {/* Back to Dashboard - Mobile friendly */}
      <Link
        href="/"
        className="inline-flex items-center gap-2 text-[#a0a0a0] hover:text-[#d4a574] transition-colors mb-4 md:mb-6"
      >
        <ArrowLeft className="w-4 h-4" />
        <span className="text-sm md:text-base">Back to Dashboard</span>
      </Link>

      <div className="max-w-7xl mx-auto">
        {/* Header - Responsive */}
        <div className="mb-4 md:mb-6">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 md:w-12 md:h-12 rounded-xl md:rounded-2xl bg-gradient-to-br from-[#d4a574] to-[#b8956a] flex items-center justify-center shadow-lg shadow-[#d4a574]/20">
                <Folder className="w-5 h-5 md:w-7 md:h-7 text-black" />
              </div>
              <div>
                <h1 className="text-xl md:text-2xl font-bold text-white">Vault Browser</h1>
                <p className="text-xs md:text-sm text-[#a0a0a0]">Browse and manage your AI Employee&apos;s files</p>
              </div>
            </div>
            <div className="flex items-center gap-2">
              {/* View Mode Toggle */}
              <div className="flex rounded-lg bg-[#161616] border border-[#1f1f1f] overflow-hidden">
                <button
                  onClick={() => setViewMode('grid')}
                  className={`px-3 py-2 text-xs ${viewMode === 'grid' ? 'bg-[#d4a574] text-black' : 'text-[#a0a0a0]'}`}
                >
                  Grid
                </button>
                <button
                  onClick={() => setViewMode('list')}
                  className={`px-3 py-2 text-xs ${viewMode === 'list' ? 'bg-[#d4a574] text-black' : 'text-[#a0a0a0]'}`}
                >
                  List
                </button>
              </div>
              <button
                onClick={() => {
                  if (currentFolder) {
                    fetchFolderContents(currentFolder);
                  } else {
                    fetchFolders();
                  }
                  setLastUpdated(Date.now());
                }}
                disabled={loading}
                className="flex items-center gap-2 px-3 md:px-4 py-2 bg-[#161616] rounded-lg md:rounded-xl text-xs md:text-sm font-medium text-[#a0a0a0] hover:text-[#d4a574] hover:border-[#d4a574]/30 transition-colors border border-[#1f1f1f]"
              >
                <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                <span className="hidden sm:inline">Refresh</span>
              </button>
            </div>
          </div>
        </div>

        {/* Messages */}
        {success && (
          <div className="mb-4 p-3 bg-emerald-500/10 border border-emerald-500/30 rounded-xl flex items-center gap-2 animate-fade-in">
            <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
            <span className="text-sm text-emerald-400">{success}</span>
          </div>
        )}

        {error && (
          <div className="mb-4 p-3 bg-red-500/10 border border-red-500/30 rounded-xl flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-red-400 flex-shrink-0" />
            <span className="text-sm text-red-400">{error}</span>
          </div>
        )}

        {/* Breadcrumb - Responsive */}
        <div className="mb-4 flex items-center gap-2 text-xs md:text-sm overflow-x-auto">
          <button
            onClick={() => setCurrentFolder(null)}
            className={`flex items-center gap-1 whitespace-nowrap ${!currentFolder ? 'text-[#d4a574]' : 'text-[#a0a0a0] hover:text-white'} transition-colors`}
          >
            <Home className="w-4 h-4" />
            <span>Vault</span>
          </button>
          {currentFolder && (
            <>
              <ChevronRight className="w-4 h-4 text-[#666] flex-shrink-0" />
              <span className="text-[#d4a574] truncate">{currentFolder.replace(/_/g, ' ')}</span>
            </>
          )}
        </div>

        {/* Search - Responsive */}
        <div className="mb-4 md:mb-6 bg-[#111111] rounded-xl md:rounded-2xl border border-[#1f1f1f] p-4 md:p-6">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-[#666] h-4 w-4" />
            <input
              type="text"
              placeholder={currentFolder ? "Search files..." : "Search folders..."}
              className="w-full pl-10 pr-4 py-2.5 bg-[#161616] border border-[#1f1f1f] rounded-xl text-white text-sm md:text-base focus:outline-none focus:ring-2 focus:ring-[#d4a574]/50 focus:border-[#d4a574] transition-all"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
        </div>

        {/* Content */}
        <div className="bg-[#111111] rounded-xl md:rounded-2xl border border-[#1f1f1f] p-4 md:p-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4 md:mb-6">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-[#d4a574]/20 rounded-lg">
                {currentFolder ? getFolderIcon(currentFolder) : <Folder className="w-5 h-5 text-[#d4a574]" />}
              </div>
              <h2 className="text-base md:text-lg font-semibold text-white">
                {currentFolder ? currentFolder.replace(/_/g, ' ') : 'Vault Folders'}
              </h2>
            </div>
            <div className="flex flex-col sm:flex-row sm:items-center gap-2">
              <span className="px-3 py-1 bg-[#d4a574]/20 text-[#d4a574] rounded-full text-xs md:text-sm font-medium border border-[#d4a574]/30">
                {filteredItems.length} {currentFolder ? 'files' : 'folders'}
              </span>
              <span className="text-xs text-[#a0a0a0]">
                Updated: {new Date(lastUpdated).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
              </span>
            </div>
          </div>

          {loading ? (
            <div className="flex items-center justify-center h-48 md:h-64">
              <div className="flex flex-col items-center">
                <Loader2 className="w-10 h-10 md:w-12 md:h-12 animate-spin text-[#d4a574] mb-4" />
                <p className="text-[#a0a0a0] text-sm">Loading...</p>
              </div>
            </div>
          ) : filteredItems.length === 0 ? (
            <div className="text-center py-8 md:py-12 text-[#666]">
              <Folder className="w-12 h-12 md:w-16 md:h-16 mx-auto mb-4 opacity-50" />
              <p className="text-sm md:text-base">No {currentFolder ? 'files' : 'folders'} found</p>
            </div>
          ) : !currentFolder ? (
            // Folder Grid - Responsive
            <div className={`grid gap-3 md:gap-4 ${viewMode === 'grid' ? 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3' : 'grid-cols-1'}`}>
              {(filteredItems as VaultFolder[]).map((folder) => (
                <button
                  key={folder.name}
                  onClick={() => setCurrentFolder(folder.name)}
                  className={`flex items-center p-3 md:p-4 bg-[#161616] border border-[#1f1f1f] rounded-xl hover:border-[#d4a574]/30 transition-all text-left group ${viewMode === 'list' ? 'flex-row' : ''}`}
                >
                  <div className="mr-3 p-2 bg-[#d4a574]/10 rounded-lg group-hover:bg-[#d4a574]/20 transition-colors flex-shrink-0">
                    {getFolderIcon(folder.name)}
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="font-medium text-white text-sm md:text-base truncate">{folder.name.replace(/_/g, ' ')}</h3>
                    <div className="flex items-center gap-2 mt-1">
                      <span className="px-2 py-0.5 bg-[#2a2a2a] rounded text-xs text-[#d4a574] font-medium">
                        {folder.fileCount} files
                      </span>
                    </div>
                  </div>
                  <ChevronRight className="w-5 h-5 text-[#666] group-hover:text-[#d4a574] transition-colors flex-shrink-0" />
                </button>
              ))}
            </div>
          ) : (
            // Files Grid - Responsive with Actions
            <div className={`grid gap-3 md:gap-4 ${viewMode === 'grid' ? 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3' : 'grid-cols-1'}`}>
              {(filteredItems as VaultFile[]).map((file) => (
                <div
                  key={file.id}
                  className={`bg-[#161616] border border-[#1f1f1f] rounded-xl hover:border-[#d4a574]/30 transition-all overflow-hidden ${actionLoading === file.id ? 'opacity-60' : ''}`}
                >
                  {/* File Info */}
                  <div
                    className="flex items-center p-3 md:p-4 cursor-pointer"
                    onClick={() => handleFileClick(file)}
                  >
                    <div className="mr-3 flex-shrink-0">
                      {getFileIcon(file)}
                    </div>
                    <div className="flex-1 min-w-0">
                      <h3 className="font-medium text-white truncate text-xs md:text-sm" title={file.name}>
                        {file.name}
                      </h3>
                      <div className="flex items-center gap-2 mt-1 flex-wrap">
                        <span className={`px-2 py-0.5 rounded-full text-xs font-medium border ${getCategoryColor(file.category)}`}>
                          {file.category.replace(/[-_]/g, ' ')}
                        </span>
                      </div>
                      <p className="text-xs text-[#666] mt-1">{formatDate(file.modified)}</p>
                    </div>
                    <Eye className="w-4 h-4 text-[#666] hover:text-[#d4a574] flex-shrink-0" />
                  </div>

                  {/* Action Buttons - Show for approvable folders */}
                  {canApprove(currentFolder) && (
                    <div className="flex border-t border-[#1f1f1f]">
                      <button
                        onClick={(e) => { e.stopPropagation(); handleApprove(file); }}
                        disabled={actionLoading === file.id}
                        className="flex-1 flex items-center justify-center gap-1.5 py-2.5 text-xs font-medium text-emerald-400 hover:bg-emerald-500/10 transition-colors disabled:opacity-50"
                      >
                        {actionLoading === file.id ? (
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                        ) : (
                          <Check className="w-3.5 h-3.5" />
                        )}
                        <span>Approve</span>
                      </button>
                      <div className="w-px bg-[#1f1f1f]" />
                      <button
                        onClick={(e) => { e.stopPropagation(); handleReject(file); }}
                        disabled={actionLoading === file.id}
                        className="flex-1 flex items-center justify-center gap-1.5 py-2.5 text-xs font-medium text-red-400 hover:bg-red-500/10 transition-colors disabled:opacity-50"
                      >
                        <X className="w-3.5 h-3.5" />
                        <span>Reject</span>
                      </button>
                    </div>
                  )}

                  {/* Mark Done for Approved folder */}
                  {currentFolder === 'Approved' && (
                    <div className="flex border-t border-[#1f1f1f]">
                      <button
                        onClick={(e) => { e.stopPropagation(); handleMarkDone(file); }}
                        disabled={actionLoading === file.id}
                        className="flex-1 flex items-center justify-center gap-1.5 py-2.5 text-xs font-medium text-blue-400 hover:bg-blue-500/10 transition-colors disabled:opacity-50"
                      >
                        {actionLoading === file.id ? (
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                        ) : (
                          <MoveRight className="w-3.5 h-3.5" />
                        )}
                        <span>Move to Done</span>
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* File Preview Modal */}
      {selectedFile && (
        <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4" onClick={() => setSelectedFile(null)}>
          <div
            className="bg-[#111111] rounded-2xl border border-[#1f1f1f] w-full max-w-2xl max-h-[90vh] overflow-hidden flex flex-col"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Modal Header */}
            <div className="flex items-center justify-between p-4 border-b border-[#1f1f1f]">
              <div className="flex items-center gap-3 min-w-0">
                {getFileIcon(selectedFile)}
                <div className="min-w-0">
                  <h3 className="font-semibold text-white truncate text-sm md:text-base">{selectedFile.name}</h3>
                  <p className="text-xs text-[#666]">{selectedFile.folder} • {formatDate(selectedFile.modified)}</p>
                </div>
              </div>
              <button
                onClick={() => setSelectedFile(null)}
                className="p-2 hover:bg-[#1f1f1f] rounded-lg transition-colors flex-shrink-0"
              >
                <X className="w-5 h-5 text-[#666]" />
              </button>
            </div>

            {/* Modal Content */}
            <div className="flex-1 overflow-y-auto p-4">
              {fileContent ? (
                <pre className="whitespace-pre-wrap text-xs md:text-sm text-[#e0e0e0] font-mono bg-[#0a0a0a] rounded-xl p-4 border border-[#1f1f1f]">
                  {fileContent}
                </pre>
              ) : (
                <div className="flex items-center justify-center h-32">
                  <Loader2 className="w-8 h-8 animate-spin text-[#d4a574]" />
                </div>
              )}
            </div>

            {/* Modal Actions */}
            {canApprove(selectedFile.folder) && (
              <div className="flex gap-3 p-4 border-t border-[#1f1f1f]">
                <button
                  onClick={() => handleReject(selectedFile)}
                  disabled={actionLoading === selectedFile.id}
                  className="flex-1 flex items-center justify-center gap-2 py-3 rounded-xl bg-red-500/10 border border-red-500/30 text-red-400 font-medium hover:bg-red-500/20 transition-colors disabled:opacity-50"
                >
                  {actionLoading === selectedFile.id ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <X className="w-4 h-4" />
                  )}
                  Reject
                </button>
                <button
                  onClick={() => handleApprove(selectedFile)}
                  disabled={actionLoading === selectedFile.id}
                  className="flex-1 flex items-center justify-center gap-2 py-3 rounded-xl bg-emerald-500 text-white font-medium hover:bg-emerald-600 transition-colors disabled:opacity-50"
                >
                  {actionLoading === selectedFile.id ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <Check className="w-4 h-4" />
                  )}
                  Approve
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import {
  Users,
  Bot,
  Mail,
  Calendar,
  Clock,
  CheckCircle,
  AlertTriangle,
  Settings,
  ArrowLeft,
  RefreshCw,
  Loader2,
  Activity,
  FolderOpen,
  Linkedin,
  DollarSign
} from 'lucide-react';
import type { VaultStats, WatcherStatus, WatchersResponse } from '@/types/vault';

interface AIEmployee {
  id: string;
  name: string;
  role: string;
  status: 'online' | 'offline' | 'busy';
  tasksCompleted: number;
  tasksPending: number;
  tasksInProgress: number;
  lastActive: string;
  watchersActive: number;
  watchersTotal: number;
  capabilities: string[];
}

export default function TeamPage() {
  const [aiEmployee, setAiEmployee] = useState<AIEmployee | null>(null);
  const [watchers, setWatchers] = useState<WatcherStatus[]>([]);
  const [stats, setStats] = useState<VaultStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchData = async () => {
    try {
      setLoading(true);

      // Fetch vault stats
      const statsRes = await fetch('/api/vault?action=stats');
      const statsData = await statsRes.json();
      if (statsData.stats) {
        setStats(statsData.stats);
      }

      // Fetch watchers
      const watchersRes = await fetch('/api/watchers');
      const watchersData: WatchersResponse = await watchersRes.json();
      if (watchersData.watchers) {
        setWatchers(watchersData.watchers);
      }

      // Build AI Employee profile from real data
      const activeWatchers = watchersData.watchers?.filter(w => w.status === 'active').length || 0;
      const totalWatchers = watchersData.watchers?.length || 0;

      const aiStatus: 'online' | 'offline' | 'busy' =
        activeWatchers > 0 ? 'online' :
        watchersData.systemStatus?.pythonAvailable ? 'busy' : 'offline';

      setAiEmployee({
        id: 'ai-employee',
        name: 'AI Employee',
        role: 'Personal Assistant',
        status: aiStatus,
        tasksCompleted: statsData.stats?.Done || 0,
        tasksPending: (statsData.stats?.Needs_Action || 0) + (statsData.stats?.Pending_Approval || 0),
        tasksInProgress: statsData.stats?.In_Progress || 0,
        lastActive: activeWatchers > 0 ? 'Active now' : 'Inactive',
        watchersActive: activeWatchers,
        watchersTotal: totalWatchers,
        capabilities: watchersData.watchers?.map(w => w.name) || []
      });

      setError(null);
    } catch (err) {
      console.error('Failed to fetch team data:', err);
      setError(err instanceof Error ? err.message : 'An unknown error occurred');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'online': case 'active': return 'bg-emerald-500';
      case 'busy': return 'bg-yellow-500';
      case 'offline': case 'inactive': return 'bg-gray-500';
      case 'error': return 'bg-red-500';
      default: return 'bg-gray-500';
    }
  };

  const getWatcherIcon = (type: string) => {
    switch (type) {
      case 'gmail': return <Mail className="w-4 h-4" />;
      case 'filesystem': return <FolderOpen className="w-4 h-4" />;
      case 'linkedin': return <Linkedin className="w-4 h-4" />;
      case 'xero': return <DollarSign className="w-4 h-4" />;
      case 'social_media': return <Activity className="w-4 h-4" />;
      default: return <Activity className="w-4 h-4" />;
    }
  };

  return (
    <div className="min-h-screen bg-[#0a0a0a] p-6">
      {/* Back to Dashboard */}
      <Link
        href="/"
        className="inline-flex items-center gap-2 text-[#a0a0a0] hover:text-[#d4a574] transition-colors mb-6"
      >
        <ArrowLeft className="w-4 h-4" />
        Back to Dashboard
      </Link>

      {/* Header */}
      <div className="mb-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-[#d4a574] to-[#b8956a] flex items-center justify-center shadow-lg shadow-[#d4a574]/20">
              <Users className="w-7 h-7 text-black" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white">Team</h1>
              <p className="text-[#a0a0a0]">Your AI Employee status and capabilities</p>
            </div>
          </div>

          <button
            onClick={fetchData}
            disabled={loading}
            className="flex items-center gap-2 px-4 py-2 bg-[#161616] rounded-xl text-sm font-medium text-[#a0a0a0] hover:text-[#d4a574] hover:border-[#d4a574]/30 transition-colors border border-[#1f1f1f]"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>

      {/* Error State */}
      {error && (
        <div className="mb-6 p-4 bg-red-500/10 border border-red-500/30 rounded-xl">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-red-400" />
            <span className="text-red-400">Error: {error}</span>
          </div>
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center h-64">
          <div className="flex flex-col items-center">
            <Loader2 className="w-12 h-12 animate-spin text-[#d4a574] mb-4" />
            <p className="text-[#a0a0a0]">Loading team data...</p>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* AI Employee Card */}
          <div className="lg:col-span-2">
            <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-semibold text-white">AI Employee</h2>
                <span className={`px-3 py-1 rounded-full text-xs font-medium ${
                  aiEmployee?.status === 'online'
                    ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
                    : aiEmployee?.status === 'busy'
                    ? 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30'
                    : 'bg-gray-500/20 text-gray-400 border border-gray-500/30'
                }`}>
                  {aiEmployee?.status || 'unknown'}
                </span>
              </div>

              {aiEmployee && (
                <div className="p-5 bg-[#161616] rounded-xl border border-[#1f1f1f]">
                  <div className="flex items-start gap-4">
                    <div className="relative">
                      <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-[#d4a574] to-[#b8956a] flex items-center justify-center">
                        <Bot className="w-8 h-8 text-black" />
                      </div>
                      <div className={`absolute bottom-0 right-0 w-4 h-4 rounded-full border-2 border-[#161616] ${getStatusColor(aiEmployee.status)}`}></div>
                    </div>

                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <h3 className="text-xl font-semibold text-white">{aiEmployee.name}</h3>
                        <span className="px-2 py-0.5 bg-[#d4a574]/20 text-[#d4a574] rounded-full text-xs font-medium border border-[#d4a574]/30">
                          AI
                        </span>
                      </div>
                      <p className="text-[#a0a0a0] mb-3">{aiEmployee.role}</p>

                      <div className="flex items-center gap-4 text-sm">
                        <span className="text-[#666]">{aiEmployee.lastActive}</span>
                        <span className="text-[#666]">•</span>
                        <span className="text-[#d4a574]">{aiEmployee.watchersActive}/{aiEmployee.watchersTotal} watchers active</span>
                      </div>
                    </div>
                  </div>

                  {/* Task Stats */}
                  <div className="grid grid-cols-3 gap-4 mt-6">
                    <div className="bg-[#0a0a0a] p-4 rounded-xl border border-[#1f1f1f]">
                      <div className="flex items-center gap-2 mb-2">
                        <CheckCircle className="w-4 h-4 text-emerald-400" />
                        <span className="text-sm text-[#a0a0a0]">Completed</span>
                      </div>
                      <div className="text-2xl font-bold text-emerald-400">{aiEmployee.tasksCompleted}</div>
                    </div>
                    <div className="bg-[#0a0a0a] p-4 rounded-xl border border-[#1f1f1f]">
                      <div className="flex items-center gap-2 mb-2">
                        <Clock className="w-4 h-4 text-amber-400" />
                        <span className="text-sm text-[#a0a0a0]">Pending</span>
                      </div>
                      <div className="text-2xl font-bold text-amber-400">{aiEmployee.tasksPending}</div>
                    </div>
                    <div className="bg-[#0a0a0a] p-4 rounded-xl border border-[#1f1f1f]">
                      <div className="flex items-center gap-2 mb-2">
                        <Activity className="w-4 h-4 text-blue-400" />
                        <span className="text-sm text-[#a0a0a0]">In Progress</span>
                      </div>
                      <div className="text-2xl font-bold text-blue-400">{aiEmployee.tasksInProgress}</div>
                    </div>
                  </div>
                </div>
              )}

              {/* Watchers Section */}
              <div className="mt-6">
                <h3 className="text-md font-semibold text-white mb-4">Active Watchers</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {watchers.map((watcher) => (
                    <div
                      key={watcher.name}
                      className="flex items-center gap-3 p-4 bg-[#161616] rounded-xl border border-[#1f1f1f]"
                    >
                      <div className={`p-2 rounded-lg ${watcher.status === 'active' ? 'bg-emerald-500/20' : 'bg-gray-500/20'}`}>
                        {getWatcherIcon(watcher.type)}
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center justify-between">
                          <span className="font-medium text-white text-sm">{watcher.name}</span>
                          <span className={`text-xs ${
                            watcher.status === 'active' ? 'text-emerald-400' :
                            watcher.status === 'error' ? 'text-red-400' : 'text-gray-400'
                          }`}>
                            {watcher.status}
                          </span>
                        </div>
                        <p className="text-xs text-[#666] mt-1">{watcher.description}</p>
                        {watcher.itemsProcessed > 0 && (
                          <p className="text-xs text-[#d4a574] mt-1">{watcher.itemsProcessed} items processed</p>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Stats & Quick Actions */}
          <div className="space-y-6">
            {/* Vault Stats */}
            <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-[#d4a574]/20 rounded-lg">
                  <Activity className="w-5 h-5 text-[#d4a574]" />
                </div>
                <h2 className="text-lg font-semibold text-white">Vault Stats</h2>
              </div>

              <div className="space-y-3">
                <div className="flex items-center justify-between p-3 bg-[#161616] rounded-xl border border-[#1f1f1f]">
                  <span className="text-sm text-[#a0a0a0]">Needs Action</span>
                  <span className="font-bold text-[#d4a574]">{stats?.Needs_Action || 0}</span>
                </div>
                <div className="flex items-center justify-between p-3 bg-[#161616] rounded-xl border border-[#1f1f1f]">
                  <span className="text-sm text-[#a0a0a0]">Pending Approval</span>
                  <span className="font-bold text-amber-400">{stats?.Pending_Approval || 0}</span>
                </div>
                <div className="flex items-center justify-between p-3 bg-[#161616] rounded-xl border border-[#1f1f1f]">
                  <span className="text-sm text-[#a0a0a0]">Completed</span>
                  <span className="font-bold text-emerald-400">{stats?.Done || 0}</span>
                </div>
                <div className="flex items-center justify-between p-3 bg-[#161616] rounded-xl border border-[#1f1f1f]">
                  <span className="text-sm text-[#a0a0a0]">Approved</span>
                  <span className="font-bold text-emerald-400">{stats?.Approved || 0}</span>
                </div>
                <div className="flex items-center justify-between p-3 bg-[#161616] rounded-xl border border-[#1f1f1f]">
                  <span className="text-sm text-[#a0a0a0]">Failed</span>
                  <span className="font-bold text-red-400">{stats?.Failed || 0}</span>
                </div>
              </div>
            </div>

            {/* Quick Actions */}
            <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-emerald-500/20 rounded-lg">
                  <Settings className="w-5 h-5 text-emerald-400" />
                </div>
                <h2 className="text-lg font-semibold text-white">Quick Actions</h2>
              </div>

              <div className="space-y-3">
                <Link
                  href="/approvals"
                  className="w-full flex items-center gap-3 p-3 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors"
                >
                  <CheckCircle className="w-5 h-5 text-[#d4a574]" />
                  <span className="text-sm font-medium text-white">Review Approvals</span>
                </Link>

                <Link
                  href="/briefings"
                  className="w-full flex items-center gap-3 p-3 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors"
                >
                  <Calendar className="w-5 h-5 text-[#d4a574]" />
                  <span className="text-sm font-medium text-white">Generate Briefing</span>
                </Link>

                <Link
                  href="/vault"
                  className="w-full flex items-center gap-3 p-3 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors"
                >
                  <FolderOpen className="w-5 h-5 text-[#d4a574]" />
                  <span className="text-sm font-medium text-white">Browse Vault</span>
                </Link>

                <Link
                  href="/reports"
                  className="w-full flex items-center gap-3 p-3 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors"
                >
                  <Activity className="w-5 h-5 text-[#d4a574]" />
                  <span className="text-sm font-medium text-white">View Reports</span>
                </Link>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

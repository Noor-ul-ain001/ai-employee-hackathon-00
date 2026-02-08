'use client';

import { useState, useEffect, useCallback } from 'react';
import Link from 'next/link';
import {
  BarChart3,
  TrendingUp,
  TrendingDown,
  PieChart,
  Activity,
  Calendar,
  ArrowLeft,
  Sparkles,
  FileText,
  CheckCircle,
  XCircle,
  Clock,
  AlertTriangle,
  Loader2,
  RefreshCw
} from 'lucide-react';
import type { VaultStats, Briefing, AuditLog } from '@/types/vault';

export default function ReportsPage() {
  const [stats, setStats] = useState<VaultStats | null>(null);
  const [briefings, setBriefings] = useState<Briefing[]>([]);
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [totalLogEntries, setTotalLogEntries] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedPeriod, setSelectedPeriod] = useState<'7d' | '30d' | '90d'>('7d');

  const fetchData = useCallback(async () => {
    try {
      setLoading(true);

      // Fetch vault stats
      const statsRes = await fetch('/api/vault?action=stats');
      const statsData = await statsRes.json();
      if (statsData.stats) {
        setStats(statsData.stats);
      }

      // Fetch briefings
      const briefingsRes = await fetch('/api/vault?action=briefings');
      const briefingsData = await briefingsRes.json();
      if (briefingsData.briefings) {
        setBriefings(briefingsData.briefings);
      }

      // Fetch logs
      const daysMap = { '7d': 7, '30d': 30, '90d': 90 } as const;
      const logsRes = await fetch(`/api/logs?days=${daysMap[selectedPeriod]}`);
      const logsData = await logsRes.json();
      if (logsData.logs) {
        setLogs(logsData.logs);
        setTotalLogEntries(logsData.totalEntries || 0);
      }

      setError(null);
    } catch (err) {
      console.error('Failed to fetch reports data:', err);
      setError(err instanceof Error ? err.message : 'An unknown error occurred');
    } finally {
      setLoading(false);
    }
  }, [selectedPeriod]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Calculate derived metrics with NaN protection
  const totalProcessed = stats ? ((stats.Done || 0) + (stats.Approved || 0) + (stats.Rejected || 0) + (stats.Failed || 0)) : 0;
  const successRate = totalProcessed > 0 ? Math.round(((stats?.Done || 0) + (stats?.Approved || 0)) / totalProcessed * 100) : 0;
  const pendingItems = stats ? ((stats.Needs_Action || 0) + (stats.Pending_Approval || 0) + (stats.In_Progress || 0)) : 0;

  const MetricCard = ({
    title,
    value,
    change,
    trend,
    icon: Icon,
    color
  }: {
    title: string;
    value: string | number;
    change?: string;
    trend?: 'up' | 'down' | 'neutral';
    icon: React.ComponentType<{ className?: string }>;
    color: string;
  }) => (
    <div className="bg-[#161616] rounded-xl p-5 border border-[#1f1f1f]">
      <div className="flex items-start justify-between mb-3">
        <div className={`p-2 rounded-lg ${color}`}>
          <Icon className="w-5 h-5" />
        </div>
        {trend && change && (
          <div className={`flex items-center gap-1 text-xs font-medium ${
            trend === 'up' ? 'text-emerald-400' : trend === 'down' ? 'text-red-400' : 'text-[#666]'
          }`}>
            {trend === 'up' ? <TrendingUp className="w-3 h-3" /> : trend === 'down' ? <TrendingDown className="w-3 h-3" /> : null}
            {change}
          </div>
        )}
      </div>
      <div className="text-2xl font-bold text-white mb-1">{typeof value === 'number' && isNaN(value) ? 0 : value}</div>
      <div className="text-sm text-[#666]">{title}</div>
    </div>
  );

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
              <BarChart3 className="w-7 h-7 text-black" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white flex items-center gap-2">
                Reports & Analytics
                <Sparkles className="w-5 h-5 text-[#d4a574]" />
              </h1>
              <p className="text-[#a0a0a0]">Performance metrics and vault statistics</p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {/* Period Selector */}
            <div className="flex bg-[#161616] rounded-xl border border-[#1f1f1f] p-1">
              {(['7d', '30d', '90d'] as const).map(period => (
                <button
                  key={period}
                  onClick={() => setSelectedPeriod(period)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                    selectedPeriod === period
                      ? 'bg-[#d4a574] text-black'
                      : 'text-[#a0a0a0] hover:text-white'
                  }`}
                >
                  {period === '7d' ? '7 Days' : period === '30d' ? '30 Days' : '90 Days'}
                </button>
              ))}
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
            <p className="text-[#a0a0a0]">Loading reports...</p>
          </div>
        </div>
      ) : (
        <>
          {/* Key Metrics */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
            <MetricCard
              title="Total Processed"
              value={totalProcessed}
              icon={Activity}
              color="bg-[#d4a574]/20 text-[#d4a574]"
            />
            <MetricCard
              title="Success Rate"
              value={`${successRate}%`}
              trend={successRate >= 80 ? 'up' : successRate >= 50 ? 'neutral' : 'down'}
              change={successRate >= 80 ? 'Good' : successRate >= 50 ? 'Average' : 'Needs Attention'}
              icon={TrendingUp}
              color="bg-emerald-500/20 text-emerald-400"
            />
            <MetricCard
              title="Pending Items"
              value={pendingItems}
              icon={Clock}
              color="bg-amber-500/20 text-amber-400"
            />
            <MetricCard
              title="Log Entries"
              value={totalLogEntries}
              icon={FileText}
              color="bg-blue-500/20 text-blue-400"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Vault Distribution */}
            <div className="lg:col-span-2 bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6">
              <div className="flex items-center gap-3 mb-6">
                <div className="p-2 bg-[#d4a574]/20 rounded-lg">
                  <PieChart className="w-5 h-5 text-[#d4a574]" />
                </div>
                <h2 className="text-lg font-semibold text-white">Vault Distribution</h2>
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="bg-[#161616] p-4 rounded-xl border border-[#1f1f1f]">
                  <div className="flex items-center gap-2 mb-2">
                    <AlertTriangle className="w-4 h-4 text-[#d4a574]" />
                    <span className="text-sm text-[#a0a0a0]">Needs Action</span>
                  </div>
                  <div className="text-2xl font-bold text-[#d4a574]">{stats?.Needs_Action || 0}</div>
                </div>
                <div className="bg-[#161616] p-4 rounded-xl border border-[#1f1f1f]">
                  <div className="flex items-center gap-2 mb-2">
                    <Clock className="w-4 h-4 text-amber-400" />
                    <span className="text-sm text-[#a0a0a0]">Pending</span>
                  </div>
                  <div className="text-2xl font-bold text-amber-400">{stats?.Pending_Approval || 0}</div>
                </div>
                <div className="bg-[#161616] p-4 rounded-xl border border-[#1f1f1f]">
                  <div className="flex items-center gap-2 mb-2">
                    <CheckCircle className="w-4 h-4 text-emerald-400" />
                    <span className="text-sm text-[#a0a0a0]">Done</span>
                  </div>
                  <div className="text-2xl font-bold text-emerald-400">{stats?.Done || 0}</div>
                </div>
                <div className="bg-[#161616] p-4 rounded-xl border border-[#1f1f1f]">
                  <div className="flex items-center gap-2 mb-2">
                    <XCircle className="w-4 h-4 text-red-400" />
                    <span className="text-sm text-[#a0a0a0]">Failed</span>
                  </div>
                  <div className="text-2xl font-bold text-red-400">{stats?.Failed || 0}</div>
                </div>
              </div>

              {/* Additional Stats */}
              <div className="mt-6 grid grid-cols-3 gap-4">
                <div className="bg-[#161616] p-4 rounded-xl border border-[#1f1f1f]">
                  <div className="text-sm text-[#a0a0a0] mb-1">In Progress</div>
                  <div className="text-xl font-bold text-blue-400">{stats?.In_Progress || 0}</div>
                </div>
                <div className="bg-[#161616] p-4 rounded-xl border border-[#1f1f1f]">
                  <div className="text-sm text-[#a0a0a0] mb-1">Approved</div>
                  <div className="text-xl font-bold text-emerald-400">{stats?.Approved || 0}</div>
                </div>
                <div className="bg-[#161616] p-4 rounded-xl border border-[#1f1f1f]">
                  <div className="text-sm text-[#a0a0a0] mb-1">Rejected</div>
                  <div className="text-xl font-bold text-red-400">{stats?.Rejected || 0}</div>
                </div>
              </div>
            </div>

            {/* Recent Briefings */}
            <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6">
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-indigo-500/20 rounded-lg">
                    <FileText className="w-5 h-5 text-indigo-400" />
                  </div>
                  <h2 className="text-lg font-semibold text-white">Recent Briefings</h2>
                </div>
                <Link
                  href="/briefings"
                  className="text-xs text-[#d4a574] hover:underline"
                >
                  View all
                </Link>
              </div>

              {briefings.length === 0 ? (
                <div className="text-center py-8 text-[#666]">
                  <FileText className="w-12 h-12 mx-auto mb-2 opacity-50" />
                  <p>No briefings generated yet</p>
                </div>
              ) : (
                <div className="space-y-3">
                  {briefings.slice(0, 5).map((briefing) => (
                    <div
                      key={briefing.filename}
                      className="flex items-center gap-3 p-4 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors"
                    >
                      <div className="p-2 bg-indigo-500/20 rounded-lg">
                        <Calendar className="w-4 h-4 text-indigo-400" />
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium text-white text-sm">{briefing.date || 'Unknown'}</p>
                        <p className="text-xs text-[#666] truncate">{briefing.filename}</p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>

          {/* Activity Log */}
          <div className="mt-6 bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6">
            <div className="flex items-center justify-between mb-4">
              <div className="flex items-center gap-3">
                <div className="p-2 bg-[#1f1f1f] rounded-lg">
                  <Activity className="w-5 h-5 text-[#a0a0a0]" />
                </div>
                <h2 className="text-lg font-semibold text-white">Recent Activity</h2>
              </div>
              <span className="px-3 py-1 bg-[#1f1f1f] text-[#a0a0a0] rounded-full text-xs font-medium">
                {totalLogEntries} entries
              </span>
            </div>

            {logs.length === 0 ? (
              <div className="text-center py-8 text-[#666]">
                <Activity className="w-12 h-12 mx-auto mb-2 opacity-50" />
                <p>No activity logs found</p>
              </div>
            ) : (
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {logs.slice(0, 3).flatMap((log, logIdx) =>
                  log.entries.slice(0, 5).map((entry, entryIdx) => (
                    <div
                      key={`${log.date}-${logIdx}-${entryIdx}-${entry.timestamp}`}
                      className="flex items-center gap-3 p-3 bg-[#161616] rounded-xl border border-[#1f1f1f]"
                    >
                      <div className="w-2 h-2 rounded-full bg-[#d4a574]" />
                      <div className="flex-1 min-w-0">
                        <p className="text-sm text-white truncate">{entry.details || 'No details'}</p>
                        <p className="text-xs text-[#666]">
                          {entry.action || 'action'} • {entry.timestamp ? new Date(entry.timestamp).toLocaleString() : 'Unknown time'}
                        </p>
                      </div>
                      <span className="px-2 py-1 bg-[#1f1f1f] text-[#666] rounded text-xs">
                        {entry.type || 'unknown'}
                      </span>
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}

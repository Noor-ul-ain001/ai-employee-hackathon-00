'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import {
  Settings,
  Mail,
  MessageSquare,
  DollarSign,
  Globe,
  Bot,
  Calendar,
  Bell,
  Lock,
  ArrowLeft,
  AlertTriangle
} from 'lucide-react';

interface WatcherConfig {
  id: string;
  name: string;
  description: string;
  enabled: boolean;
  icon: React.ReactNode;
}

interface NotificationSetting {
  id: string;
  name: string;
  description: string;
  enabled: boolean;
}

export default function SettingsPage() {
  const [watchers, setWatchers] = useState<WatcherConfig[]>([]);
  const [notifications, setNotifications] = useState<NotificationSetting[]>([]);
  const [autoApproveThreshold, setAutoApproveThreshold] = useState<number>(50);
  const [devMode, setDevMode] = useState<boolean>(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Fetch settings data
  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        // In a real app, this would fetch from an API
        // const response = await fetch('/api/settings');
        // const data = await response.json();

        // For now, using mock data
        const mockWatchers: WatcherConfig[] = [
          {
            id: 'gmail',
            name: 'Gmail Watcher',
            description: 'Monitor Gmail for important emails and notifications',
            enabled: true,
            icon: <Mail className="h-5 w-5 text-red-400" />
          },
          {
            id: 'whatsapp',
            name: 'WhatsApp Watcher',
            description: 'Monitor WhatsApp for messages and notifications',
            enabled: true,
            icon: <MessageSquare className="h-5 w-5 text-green-400" />
          },
          {
            id: 'finance',
            name: 'Finance Watcher',
            description: 'Track financial transactions and banking activities',
            enabled: false,
            icon: <DollarSign className="h-5 w-5 text-purple-400" />
          },
          {
            id: 'linkedin',
            name: 'LinkedIn Poster',
            description: 'Automatically post updates and engage with connections',
            enabled: true,
            icon: <Globe className="h-5 w-5 text-blue-400" />
          },
          {
            id: 'scheduler',
            name: 'Scheduler',
            description: 'Run automated tasks at scheduled intervals',
            enabled: true,
            icon: <Calendar className="h-5 w-5 text-indigo-400" />
          },
          {
            id: 'auditor',
            name: 'Auditor',
            description: 'Generate weekly CEO briefings and reports',
            enabled: true,
            icon: <Bot className="h-5 w-5 text-teal-400" />
          }
        ];

        const mockNotifications: NotificationSetting[] = [
          {
            id: 'email_notifications',
            name: 'Email Notifications',
            description: 'Receive email alerts for important events',
            enabled: true
          },
          {
            id: 'push_notifications',
            name: 'Push Notifications',
            description: 'Receive push notifications on your device',
            enabled: true
          },
          {
            id: 'approval_required',
            name: 'Approval Required',
            description: 'Get notified when human approval is needed',
            enabled: true
          },
          {
            id: 'system_alerts',
            name: 'System Alerts',
            description: 'Receive alerts about system status and errors',
            enabled: true
          }
        ];

        setWatchers(mockWatchers);
        setNotifications(mockNotifications);
        setError(null);
      } catch (err) {
        console.error('Failed to fetch settings data:', err);
        setError(err instanceof Error ? err.message : 'An unknown error occurred');
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  // Refresh data periodically
  useEffect(() => {
    const interval = setInterval(async () => {
      try {
        // In a real app, this would fetch from an API
        // const response = await fetch('/api/settings');
        // const data = await response.json();

        // For now, just update with new mock data
        const mockWatchers: WatcherConfig[] = [
          {
            id: 'gmail',
            name: 'Gmail Watcher',
            description: 'Monitor Gmail for important emails and notifications',
            enabled: Math.random() > 0.3,
            icon: <Mail className="h-5 w-5 text-red-400" />
          },
          {
            id: 'whatsapp',
            name: 'WhatsApp Watcher',
            description: 'Monitor WhatsApp for messages and notifications',
            enabled: Math.random() > 0.3,
            icon: <MessageSquare className="h-5 w-5 text-green-400" />
          },
          {
            id: 'finance',
            name: 'Finance Watcher',
            description: 'Track financial transactions and banking activities',
            enabled: Math.random() > 0.5,
            icon: <DollarSign className="h-5 w-5 text-purple-400" />
          },
          {
            id: 'linkedin',
            name: 'LinkedIn Poster',
            description: 'Automatically post updates and engage with connections',
            enabled: Math.random() > 0.3,
            icon: <Globe className="h-5 w-5 text-blue-400" />
          },
          {
            id: 'scheduler',
            name: 'Scheduler',
            description: 'Run automated tasks at scheduled intervals',
            enabled: Math.random() > 0.3,
            icon: <Calendar className="h-5 w-5 text-indigo-400" />
          },
          {
            id: 'auditor',
            name: 'Auditor',
            description: 'Generate weekly CEO briefings and reports',
            enabled: Math.random() > 0.3,
            icon: <Bot className="h-5 w-5 text-teal-400" />
          }
        ];

        setWatchers(mockWatchers);
        setError(null);
      } catch (err) {
        console.error('Failed to refresh settings data:', err);
      }
    }, 60000); // Refresh every minute

    return () => clearInterval(interval);
  }, []);

  const toggleWatcher = (id: string) => {
    setWatchers(watchers.map(watcher =>
      watcher.id === id ? { ...watcher, enabled: !watcher.enabled } : watcher
    ));
  };

  const toggleNotification = (id: string) => {
    setNotifications(notifications.map(notification =>
      notification.id === id ? { ...notification, enabled: !notification.enabled } : notification
    ));
  };

  const handleThresholdChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = parseInt(e.target.value);
    if (!isNaN(value)) {
      setAutoApproveThreshold(Math.max(0, Math.min(10000, value)));
    }
  };

  const saveSettings = async () => {
    try {
      // In a real app, this would send to an API
      // const response = await fetch('/api/settings', {
      //   method: 'PUT',
      //   headers: { 'Content-Type': 'application/json' },
      //   body: JSON.stringify({ watchers, notifications, autoApproveThreshold, devMode })
      // });

      // For now, just show a success message
      alert('Settings saved successfully!');
    } catch (err) {
      console.error('Failed to save settings:', err);
      alert('Failed to save settings');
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

      <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="mb-6 animate-fade-in-up">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-[#d4a574] to-[#b8956a] flex items-center justify-center shadow-lg shadow-[#d4a574]/20">
              <Settings className="w-7 h-7 text-black" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white">Settings</h1>
              <p className="text-[#a0a0a0]">Configure your AI Employee preferences and watchers</p>
            </div>
          </div>
        </div>

        {/* Loading and Error States */}
        {loading && (
          <div className="mb-6 p-6 bg-[#111111] rounded-2xl border border-[#1f1f1f] animate-fade-in-up">
            <div className="flex items-center justify-center h-64">
              <div className="flex flex-col items-center">
                <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-[#d4a574] mb-4"></div>
                <p className="text-[#a0a0a0]">Loading settings...</p>
              </div>
            </div>
          </div>
        )}

        {error && (
          <div className="mb-6 p-4 bg-red-500/10 border border-red-500/30 rounded-xl animate-fade-in-up">
            <div className="flex items-center gap-2">
              <AlertTriangle className="w-5 h-5 text-red-400" />
              <span className="text-red-400">Error: {error}</span>
            </div>
          </div>
        )}

        {!loading && (
          <div className="space-y-6">
            {/* Watchers Configuration */}
            <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6 animate-fade-in-up delay-100">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-[#d4a574]/20 rounded-lg">
                  <Bot className="h-5 w-5 text-[#d4a574]" />
                </div>
                <h2 className="text-lg font-semibold text-white">Watchers Configuration</h2>
              </div>
              <div className="space-y-4">
                {watchers.map((watcher, index) => (
                  <div
                    key={watcher.id}
                    className="flex items-center justify-between p-4 bg-[#161616] rounded-xl border border-[#1f1f1f] animate-fade-in-up"
                    style={{ animationDelay: `${index * 100}ms` }}
                  >
                    <div className="flex items-center">
                      <div className="mr-3 p-2 bg-[#1f1f1f] rounded-lg">
                        {watcher.icon}
                      </div>
                      <div>
                        <h3 className="font-medium text-white">{watcher.name}</h3>
                        <p className="text-sm text-[#a0a0a0]">{watcher.description}</p>
                      </div>
                    </div>
                    <div className="relative inline-block w-12 h-6">
                      <input
                        type="checkbox"
                        checked={watcher.enabled}
                        onChange={() => toggleWatcher(watcher.id)}
                        className="sr-only"
                      />
                      <div
                        className={`block w-12 h-6 rounded-full transition-colors ${
                          watcher.enabled ? 'bg-[#d4a574]' : 'bg-[#333]'
                        }`}
                      ></div>
                      <div
                        className={`absolute left-1 top-1 bg-white w-4 h-4 rounded-full transition-transform ${
                          watcher.enabled ? 'transform translate-x-6' : ''
                        }`}
                      ></div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Notification Settings */}
            <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6 animate-fade-in-up delay-200">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-emerald-500/20 rounded-lg">
                  <Bell className="h-5 w-5 text-emerald-400" />
                </div>
                <h2 className="text-lg font-semibold text-white">Notification Settings</h2>
              </div>
              <div className="space-y-4">
                {notifications.map((notification, index) => (
                  <div
                    key={notification.id}
                    className="flex items-center justify-between p-4 bg-[#161616] rounded-xl border border-[#1f1f1f] animate-fade-in-up"
                    style={{ animationDelay: `${index * 100}ms` }}
                  >
                    <div>
                      <h3 className="font-medium text-white">{notification.name}</h3>
                      <p className="text-sm text-[#a0a0a0]">{notification.description}</p>
                    </div>
                    <div className="relative inline-block w-12 h-6">
                      <input
                        type="checkbox"
                        checked={notification.enabled}
                        onChange={() => toggleNotification(notification.id)}
                        className="sr-only"
                      />
                      <div
                        className={`block w-12 h-6 rounded-full transition-colors ${
                          notification.enabled ? 'bg-[#d4a574]' : 'bg-[#333]'
                        }`}
                      ></div>
                      <div
                        className={`absolute left-1 top-1 bg-white w-4 h-4 rounded-full transition-transform ${
                          notification.enabled ? 'transform translate-x-6' : ''
                        }`}
                      ></div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Security & Permissions */}
            <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6 animate-fade-in-up delay-300">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-rose-500/20 rounded-lg">
                  <Lock className="h-5 w-5 text-rose-400" />
                </div>
                <h2 className="text-lg font-semibold text-white">Security & Permissions</h2>
              </div>
              <div className="space-y-6">
                <div>
                  <h3 className="font-medium text-white mb-2">Auto-Approval Threshold</h3>
                  <p className="text-sm text-[#a0a0a0] mb-3">
                    Set the maximum amount that can be approved automatically without human intervention
                  </p>
                  <div className="flex items-center gap-3">
                    <span className="text-[#a0a0a0]">$</span>
                    <input
                      type="number"
                      value={autoApproveThreshold}
                      onChange={handleThresholdChange}
                      className="w-32 bg-[#161616] border border-[#1f1f1f] rounded-xl px-3 py-2 text-white focus:outline-none focus:ring-2 focus:ring-[#d4a574]/50 focus:border-[#d4a574]"
                      min="0"
                      max="10000"
                    />
                    <span className="text-sm text-[#a0a0a0]">USD</span>
                  </div>
                  <p className="text-xs text-[#666] mt-2">
                    Current setting: Amounts under ${autoApproveThreshold} will be auto-approved
                  </p>
                </div>

                <div className="flex items-center justify-between p-4 bg-[#161616] rounded-xl border border-[#1f1f1f]">
                  <div>
                    <h3 className="font-medium text-white">Development Mode</h3>
                    <p className="text-sm text-[#a0a0a0]">Enable development features and disable production safeguards</p>
                  </div>
                  <div className="relative inline-block w-12 h-6">
                    <input
                      type="checkbox"
                      checked={devMode}
                      onChange={(e) => setDevMode(e.target.checked)}
                      className="sr-only"
                    />
                    <div
                      className={`block w-12 h-6 rounded-full transition-colors ${
                        devMode ? 'bg-[#d4a574]' : 'bg-[#333]'
                      }`}
                    ></div>
                    <div
                      className={`absolute left-1 top-1 bg-white w-4 h-4 rounded-full transition-transform ${
                        devMode ? 'transform translate-x-6' : ''
                      }`}
                    ></div>
                  </div>
                </div>
              </div>
            </div>

            {/* Save Button */}
            <div className="flex justify-end animate-fade-in-up delay-400">
              <button
                onClick={saveSettings}
                className="px-6 py-3 bg-gradient-to-r from-[#d4a574] to-[#b8956a] text-black rounded-xl font-medium hover:shadow-lg hover:shadow-[#d4a574]/25 transition-all"
              >
                Save Settings
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
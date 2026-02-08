'use client';

import { useState, useEffect } from 'react';
import Link from 'next/link';
import {
  HelpCircle,
  BookOpen,
  MessageSquare,
  LifeBuoy,
  Search,
  ExternalLink,
  ChevronRight,
  Star,
  Clock,
  User,
  Mail,
  Phone,
  FileText,
  Bot,
  ArrowLeft
} from 'lucide-react';

interface HelpArticle {
  id: string;
  title: string;
  description: string;
  category: string;
  readTime: string;
  likes: number;
}

interface SupportTicket {
  id: string;
  title: string;
  status: 'open' | 'in-progress' | 'resolved';
  priority: 'low' | 'medium' | 'high';
  date: string;
}

export default function HelpPage() {
  const [activeTab, setActiveTab] = useState<'articles' | 'support' | 'contact'>('articles');
  const [helpArticles, setHelpArticles] = useState<HelpArticle[]>([]);
  const [supportTickets, setSupportTickets] = useState<SupportTicket[]>([]);
  const [, setLoading] = useState(true);
  const [, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchData = async () => {
      try {
        setLoading(true);
        // In a real app, this would fetch from an API
        // const [articlesRes, ticketsRes] = await Promise.all([
        //   fetch('/api/help/articles'),
        //   fetch('/api/help/tickets')
        // ]);
        //
        // const articlesData = await articlesRes.json();
        // const ticketsData = await ticketsRes.json();

        // For now, using mock data
        const mockArticles: HelpArticle[] = [
          {
            id: '1',
            title: 'Getting Started with AI Employee',
            description: 'Learn how to set up and configure your AI Employee for optimal performance',
            category: 'Setup',
            readTime: '5 min',
            likes: 24
          },
          {
            id: '2',
            title: 'Understanding Approval Workflows',
            description: 'How to manage and customize approval processes for your AI Employee',
            category: 'Workflows',
            readTime: '8 min',
            likes: 18
          },
          {
            id: '3',
            title: 'Setting Up Email Integration',
            description: 'Step-by-step guide to connect your Gmail account with AI Employee',
            category: 'Integration',
            readTime: '10 min',
            likes: 32
          },
          {
            id: '4',
            title: 'Creating Custom Watchers',
            description: 'Build custom watchers to monitor specific events or conditions',
            category: 'Advanced',
            readTime: '12 min',
            likes: 15
          },
          {
            id: '5',
            title: 'Troubleshooting Common Issues',
            description: 'Solutions to frequently encountered problems',
            category: 'Troubleshooting',
            readTime: '6 min',
            likes: 42
          },
          {
            id: '6',
            title: 'Security Best Practices',
            description: 'Keep your AI Employee and data secure with these guidelines',
            category: 'Security',
            readTime: '7 min',
            likes: 28
          }
        ];

        const mockTickets: SupportTicket[] = [
          {
            id: '1',
            title: 'Issue with email processing',
            status: 'in-progress',
            priority: 'high',
            date: new Date().toISOString().split('T')[0]
          },
          {
            id: '2',
            title: 'Feature request: Calendar integration',
            status: 'open',
            priority: 'medium',
            date: new Date(Date.now() - 86400000).toISOString().split('T')[0] // Yesterday
          },
          {
            id: '3',
            title: 'Question about billing',
            status: 'resolved',
            priority: 'low',
            date: new Date(Date.now() - 172800000).toISOString().split('T')[0] // Two days ago
          }
        ];

        setHelpArticles(mockArticles);
        setSupportTickets(mockTickets);
        setError(null);
      } catch (err) {
        console.error('Failed to fetch help data:', err);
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
        // const [articlesRes, ticketsRes] = await Promise.all([
        //   fetch('/api/help/articles'),
        //   fetch('/api/help/tickets')
        // ]);
        //
        // const articlesData = await articlesRes.json();
        // const ticketsData = await ticketsRes.json();

        // For now, just update with new mock data
        const mockArticles: HelpArticle[] = [
          {
            id: '1',
            title: 'Getting Started with AI Employee',
            description: 'Learn how to set up and configure your AI Employee for optimal performance',
            category: 'Setup',
            readTime: '5 min',
            likes: Math.floor(Math.random() * 50) + 10
          },
          {
            id: '2',
            title: 'Understanding Approval Workflows',
            description: 'How to manage and customize approval processes for your AI Employee',
            category: 'Workflows',
            readTime: '8 min',
            likes: Math.floor(Math.random() * 50) + 10
          },
          {
            id: '3',
            title: 'Setting Up Email Integration',
            description: 'Step-by-step guide to connect your Gmail account with AI Employee',
            category: 'Integration',
            readTime: '10 min',
            likes: Math.floor(Math.random() * 50) + 10
          },
          {
            id: '4',
            title: 'Creating Custom Watchers',
            description: 'Build custom watchers to monitor specific events or conditions',
            category: 'Advanced',
            readTime: '12 min',
            likes: Math.floor(Math.random() * 50) + 10
          },
          {
            id: '5',
            title: 'Troubleshooting Common Issues',
            description: 'Solutions to frequently encountered problems',
            category: 'Troubleshooting',
            readTime: '6 min',
            likes: Math.floor(Math.random() * 50) + 10
          },
          {
            id: '6',
            title: 'Security Best Practices',
            description: 'Keep your AI Employee and data secure with these guidelines',
            category: 'Security',
            readTime: '7 min',
            likes: Math.floor(Math.random() * 50) + 10
          }
        ];

        const mockTickets: SupportTicket[] = [
          {
            id: '1',
            title: 'Issue with email processing',
            status: Math.random() > 0.5 ? 'in-progress' : 'open',
            priority: Math.random() > 0.5 ? 'high' : 'medium',
            date: new Date().toISOString().split('T')[0]
          },
          {
            id: '2',
            title: 'Feature request: Calendar integration',
            status: Math.random() > 0.5 ? 'open' : 'resolved',
            priority: Math.random() > 0.5 ? 'medium' : 'low',
            date: new Date().toISOString().split('T')[0]
          },
          {
            id: '3',
            title: 'Question about billing',
            status: 'resolved',
            priority: 'low',
            date: new Date(Date.now() - 86400000).toISOString().split('T')[0]
          }
        ];

        setHelpArticles(mockArticles);
        setSupportTickets(mockTickets);
        setError(null);
      } catch (err) {
        console.error('Failed to refresh help data:', err);
      }
    }, 60000); // Refresh every minute

    return () => clearInterval(interval);
  }, []);

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'open': return 'bg-blue-500/20 text-blue-400 border border-blue-500/30';
      case 'in-progress': return 'bg-amber-500/20 text-amber-400 border border-amber-500/30';
      case 'resolved': return 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30';
      default: return 'bg-gray-500/20 text-gray-400 border border-gray-500/30';
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'high': return 'bg-red-500/20 text-red-400 border border-red-500/30';
      case 'medium': return 'bg-amber-500/20 text-amber-400 border border-amber-500/30';
      case 'low': return 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30';
      default: return 'bg-gray-500/20 text-gray-400 border border-gray-500/30';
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
      <div className="mb-6 animate-fade-in-up">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-[#d4a574] to-[#b8956a] flex items-center justify-center shadow-lg shadow-[#d4a574]/20">
              <HelpCircle className="w-7 h-7 text-black" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white">Help Center</h1>
              <p className="text-[#a0a0a0]">Find answers, get support, and learn more about AI Employee</p>
            </div>
          </div>
        </div>
      </div>

      {/* Search Bar */}
      <div className="mb-6 animate-fade-in-up delay-100">
        <div className="relative">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-[#666]" />
          <input
            type="text"
            placeholder="Search help articles..."
            className="w-full bg-[#161616] border border-[#1f1f1f] rounded-xl px-12 py-3 text-white focus:outline-none focus:ring-2 focus:ring-[#d4a574]/50 focus:border-[#d4a574] transition-all"
          />
        </div>
      </div>

      {/* Tabs */}
      <div className="flex gap-1 mb-6 bg-[#111111] p-1 rounded-xl border border-[#1f1f1f] animate-fade-in-up delay-200">
        <button
          className={`flex-1 flex items-center justify-center gap-2 py-3 px-4 rounded-lg text-sm font-medium transition-colors ${
            activeTab === 'articles'
              ? 'bg-[#d4a574] text-black'
              : 'text-[#a0a0a0] hover:text-white'
          }`}
          onClick={() => setActiveTab('articles')}
        >
          <BookOpen className="w-4 h-4" />
          Knowledge Base
        </button>
        <button
          className={`flex-1 flex items-center justify-center gap-2 py-3 px-4 rounded-lg text-sm font-medium transition-colors ${
            activeTab === 'support'
              ? 'bg-[#d4a574] text-black'
              : 'text-[#a0a0a0] hover:text-white'
          }`}
          onClick={() => setActiveTab('support')}
        >
          <LifeBuoy className="w-4 h-4" />
          Support Tickets
        </button>
        <button
          className={`flex-1 flex items-center justify-center gap-2 py-3 px-4 rounded-lg text-sm font-medium transition-colors ${
            activeTab === 'contact'
              ? 'bg-[#d4a574] text-black'
              : 'text-[#a0a0a0] hover:text-white'
          }`}
          onClick={() => setActiveTab('contact')}
        >
          <MessageSquare className="w-4 h-4" />
          Contact Us
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main Content */}
        <div className="lg:col-span-2">
          {activeTab === 'articles' && (
            <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6 animate-fade-in-up delay-300">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-semibold text-white">Knowledge Base</h2>
                <div className="flex gap-2">
                  <button className="px-4 py-2 bg-[#161616] text-[#a0a0a0] rounded-xl text-sm hover:text-white hover:border-[#d4a574]/30 transition-colors border border-[#1f1f1f]">
                    Setup
                  </button>
                  <button className="px-4 py-2 bg-[#161616] text-[#a0a0a0] rounded-xl text-sm hover:text-white hover:border-[#d4a574]/30 transition-colors border border-[#1f1f1f]">
                    Workflows
                  </button>
                  <button className="px-4 py-2 bg-[#161616] text-[#a0a0a0] rounded-xl text-sm hover:text-white hover:border-[#d4a574]/30 transition-colors border border-[#1f1f1f]">
                    Advanced
                  </button>
                </div>
              </div>

              <div className="space-y-4">
                {helpArticles.map(article => (
                  <div 
                    key={article.id} 
                    className="p-5 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors cursor-pointer"
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <div className="flex items-center gap-2 mb-2">
                          <h3 className="font-semibold text-white">{article.title}</h3>
                          <ChevronRight className="w-4 h-4 text-[#666]" />
                        </div>
                        <p className="text-sm text-[#a0a0a0] mb-3">{article.description}</p>
                        <div className="flex items-center gap-4">
                          <span className="text-xs px-2 py-1 bg-[#1f1f1f] text-[#666] rounded-full">
                            {article.category}
                          </span>
                          <span className="text-xs text-[#666] flex items-center gap-1">
                            <Clock className="w-3 h-3" />
                            {article.readTime}
                          </span>
                        </div>
                      </div>
                      <div className="flex items-center gap-2 text-[#666]">
                        <Star className="w-4 h-4" />
                        <span className="text-xs">{article.likes}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === 'support' && (
            <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6 animate-fade-in-up delay-300">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-semibold text-white">Support Tickets</h2>
                <button className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-[#d4a574] to-[#b8956a] text-black rounded-xl font-medium hover:shadow-lg hover:shadow-[#d4a574]/25 transition-all">
                  <MessageSquare className="w-4 h-4" />
                  New Ticket
                </button>
              </div>

              <div className="space-y-4">
                {supportTickets.map(ticket => (
                  <div 
                    key={ticket.id} 
                    className="p-5 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors"
                  >
                    <div className="flex items-start justify-between">
                      <div>
                        <div className="flex items-center gap-2 mb-2">
                          <h3 className="font-semibold text-white">{ticket.title}</h3>
                        </div>
                        <div className="flex items-center gap-3 mt-3">
                          <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${getStatusColor(ticket.status)}`}>
                            {ticket.status}
                          </span>
                          <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium ${getPriorityColor(ticket.priority)}`}>
                            {ticket.priority}
                          </span>
                          <span className="text-xs text-[#666]">{ticket.date}</span>
                        </div>
                      </div>
                      <button className="p-2 rounded-lg hover:bg-[#1f1f1f] transition-colors">
                        <ChevronRight className="w-4 h-4 text-[#666]" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === 'contact' && (
            <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6 animate-fade-in-up delay-300">
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-lg font-semibold text-white">Contact Support</h2>
              </div>

              <div className="space-y-6">
                <div className="p-5 bg-[#161616] rounded-xl border border-[#1f1f1f]">
                  <div className="flex items-center gap-4">
                    <div className="p-3 bg-[#d4a574]/10 rounded-xl">
                      <Mail className="w-6 h-6 text-[#d4a574]" />
                    </div>
                    <div>
                      <h3 className="font-semibold text-white">Email Support</h3>
                      <p className="text-sm text-[#a0a0a0]">Get help via email with detailed responses</p>
                      <button className="mt-2 text-sm text-[#d4a574] hover:underline flex items-center gap-1">
                        Contact us <ExternalLink className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                </div>

                <div className="p-5 bg-[#161616] rounded-xl border border-[#1f1f1f]">
                  <div className="flex items-center gap-4">
                    <div className="p-3 bg-[#d4a574]/10 rounded-xl">
                      <Phone className="w-6 h-6 text-[#d4a574]" />
                    </div>
                    <div>
                      <h3 className="font-semibold text-white">Phone Support</h3>
                      <p className="text-sm text-[#a0a0a0]">Speak directly with our support team</p>
                      <button className="mt-2 text-sm text-[#d4a574] hover:underline flex items-center gap-1">
                        Call now <ExternalLink className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                </div>

                <div className="p-5 bg-[#161616] rounded-xl border border-[#1f1f1f]">
                  <div className="flex items-center gap-4">
                    <div className="p-3 bg-[#d4a574]/10 rounded-xl">
                      <Bot className="w-6 h-6 text-[#d4a574]" />
                    </div>
                    <div>
                      <h3 className="font-semibold text-white">AI Assistant</h3>
                      <p className="text-sm text-[#a0a0a0]">Get instant answers from our AI-powered assistant</p>
                      <button className="mt-2 text-sm text-[#d4a574] hover:underline flex items-center gap-1">
                        Chat now <ExternalLink className="w-3 h-3" />
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Sidebar */}
        <div className="space-y-6">
          {/* Quick Links */}
          <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6 animate-fade-in-up delay-400">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-[#d4a574]/20 rounded-lg">
                <BookOpen className="w-5 h-5 text-[#d4a574]" />
              </div>
              <h2 className="text-lg font-semibold text-white">Quick Links</h2>
            </div>

            <div className="space-y-3">
              <a href="#" className="flex items-center gap-3 p-3 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors">
                <FileText className="w-5 h-5 text-[#d4a574]" />
                <span className="text-sm font-medium text-white">Documentation</span>
              </a>
              <a href="#" className="flex items-center gap-3 p-3 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors">
                <LifeBuoy className="w-5 h-5 text-[#d4a574]" />
                <span className="text-sm font-medium text-white">Support Portal</span>
              </a>
              <a href="#" className="flex items-center gap-3 p-3 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors">
                <ExternalLink className="w-5 h-5 text-[#d4a574]" />
                <span className="text-sm font-medium text-white">API Reference</span>
              </a>
              <a href="#" className="flex items-center gap-3 p-3 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors">
                <User className="w-5 h-5 text-[#d4a574]" />
                <span className="text-sm font-medium text-white">Community Forum</span>
              </a>
            </div>
          </div>

          {/* Popular Articles */}
          <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6 animate-fade-in-up delay-500">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-emerald-500/20 rounded-lg">
                <Star className="w-5 h-5 text-emerald-400" />
              </div>
              <h2 className="text-lg font-semibold text-white">Popular Articles</h2>
            </div>

            <div className="space-y-3">
              {helpArticles
                .sort((a, b) => b.likes - a.likes)
                .slice(0, 3)
                .map(article => (
                  <div 
                    key={article.id} 
                    className="p-3 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors cursor-pointer"
                  >
                    <h3 className="font-medium text-white text-sm">{article.title}</h3>
                    <div className="flex items-center gap-2 mt-2">
                      <span className="text-xs text-[#666]">{article.readTime}</span>
                      <div className="flex items-center gap-1 text-[#666]">
                        <Star className="w-3 h-3" />
                        <span className="text-xs">{article.likes}</span>
                      </div>
                    </div>
                  </div>
                ))}
            </div>
          </div>

          {/* Need More Help? */}
          <div className="bg-gradient-to-br from-[#d4a574] to-[#b8956a] rounded-2xl p-6 animate-fade-in-up delay-600">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-2 bg-black/20 rounded-lg">
                <HelpCircle className="w-5 h-5 text-black" />
              </div>
              <h2 className="text-lg font-semibold text-black">Need More Help?</h2>
            </div>
            <p className="text-sm text-black/80 mb-4">
              Our support team is available 24/7 to assist you with any questions or issues.
            </p>
            <button className="w-full py-3 bg-black/20 rounded-xl text-sm font-medium text-center text-black hover:bg-black/30 transition-colors">
              Contact Support
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
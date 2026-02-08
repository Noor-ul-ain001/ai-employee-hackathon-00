'use client';

import { useState, useEffect, useCallback } from 'react';
import Link from 'next/link';
import {
  Calendar,
  Clock,
  Plus,
  AlertTriangle,
  CheckCircle,
  Users,
  FileText,
  DollarSign,
  ChevronLeft,
  ChevronRight,
  ArrowLeft,
  Mail,
  RefreshCw,
  X,
  Loader2
} from 'lucide-react';

interface CalendarEvent {
  id: string;
  title: string;
  date: string;
  time: string;
  type: 'meeting' | 'task' | 'deadline' | 'review' | 'briefing' | 'email';
  status: 'upcoming' | 'completed' | 'missed' | 'pending';
  attendees?: string[];
  description?: string;
  priority?: 'low' | 'medium' | 'high';
  source?: string;
  filename?: string;
}

interface CalendarSummary {
  total: number;
  today: number;
  upcoming: number;
  pending: number;
}

export default function CalendarPage() {
  const [currentDate, setCurrentDate] = useState(new Date());
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [summary, setSummary] = useState<CalendarSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showAddEventModal, setShowAddEventModal] = useState(false);
  const [creating, setCreating] = useState(false);
  const [selectedEvent, setSelectedEvent] = useState<CalendarEvent | null>(null);
  const [newEvent, setNewEvent] = useState({
    title: '',
    date: new Date().toISOString().split('T')[0],
    time: '09:00',
    type: 'task' as const,
    description: '',
    priority: 'medium' as const
  });

  // Fetch events from the API
  const fetchEvents = useCallback(async (showRefreshing = false) => {
    try {
      if (showRefreshing) setRefreshing(true);
      else setLoading(true);

      const response = await fetch('/api/calendar', {
        cache: 'no-store',
        headers: {
          'Cache-Control': 'no-cache'
        }
      });

      if (!response.ok) {
        throw new Error(`Failed to fetch: ${response.status}`);
      }

      const data = await response.json();
      setEvents(data.events || []);
      setSummary(data.summary || null);
      setError(null);
    } catch (err) {
      console.error('Failed to fetch calendar data:', err);
      setError(err instanceof Error ? err.message : 'Failed to fetch events');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  // Initial fetch
  useEffect(() => {
    fetchEvents();
  }, [fetchEvents]);

  // Auto-refresh every 30 seconds
  useEffect(() => {
    const interval = setInterval(() => {
      fetchEvents(true);
    }, 30000);

    return () => clearInterval(interval);
  }, [fetchEvents]);

  // Handle form input changes
  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
    const { name, value } = e.target;
    setNewEvent(prev => ({
      ...prev,
      [name]: value
    }));
  };

  // Handle form submission
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!newEvent.title.trim()) {
      alert('Please enter a title');
      return;
    }

    setCreating(true);
    try {
      const response = await fetch('/api/calendar', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          action: 'create',
          ...newEvent
        })
      });

      const data = await response.json();

      if (data.success) {
        // Reset form and close modal
        setNewEvent({
          title: '',
          date: new Date().toISOString().split('T')[0],
          time: '09:00',
          type: 'task',
          description: '',
          priority: 'medium'
        });
        setShowAddEventModal(false);

        // Refresh events
        fetchEvents(true);
      } else {
        alert(data.error || 'Failed to create event');
      }
    } catch (err) {
      console.error('Error creating event:', err);
      alert('Failed to create event. Please try again.');
    } finally {
      setCreating(false);
    }
  };

  const getEventTypeIcon = (type: string) => {
    switch (type) {
      case 'meeting': return <Users className="w-4 h-4" />;
      case 'task': return <CheckCircle className="w-4 h-4" />;
      case 'deadline': return <AlertTriangle className="w-4 h-4" />;
      case 'review': return <FileText className="w-4 h-4" />;
      case 'briefing': return <DollarSign className="w-4 h-4" />;
      case 'email': return <Mail className="w-4 h-4" />;
      default: return <Clock className="w-4 h-4" />;
    }
  };

  const getEventTypeColor = (type: string) => {
    switch (type) {
      case 'meeting': return 'bg-blue-500/10 text-blue-400 border-blue-500/20';
      case 'task': return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20';
      case 'deadline': return 'bg-red-500/10 text-red-400 border-red-500/20';
      case 'review': return 'bg-purple-500/10 text-purple-400 border-purple-500/20';
      case 'briefing': return 'bg-[#d4a574]/10 text-[#d4a574] border-[#d4a574]/20';
      case 'email': return 'bg-cyan-500/10 text-cyan-400 border-cyan-500/20';
      default: return 'bg-gray-500/10 text-gray-400 border-gray-500/20';
    }
  };

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'completed':
        return <span className="px-2 py-0.5 bg-emerald-500/20 text-emerald-400 rounded-full text-xs">Done</span>;
      case 'missed':
        return <span className="px-2 py-0.5 bg-red-500/20 text-red-400 rounded-full text-xs">Missed</span>;
      case 'pending':
        return <span className="px-2 py-0.5 bg-amber-500/20 text-amber-400 rounded-full text-xs">Pending</span>;
      default:
        return null;
    }
  };

  const navigateMonth = (direction: number) => {
    const newDate = new Date(currentDate);
    newDate.setMonth(currentDate.getMonth() + direction);
    setCurrentDate(newDate);
  };

  const getDaysInMonth = (date: Date) => {
    const year = date.getFullYear();
    const month = date.getMonth();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const firstDayOfMonth = new Date(year, month, 1).getDay();

    const days = [];

    // Add empty slots for days before the first day of the month
    for (let i = 0; i < firstDayOfMonth; i++) {
      days.push(null);
    }

    for (let i = 1; i <= daysInMonth; i++) {
      days.push(new Date(year, month, i));
    }

    return days;
  };

  const formatDate = (date: Date) => {
    return date.toLocaleDateString('en-US', { month: 'long', year: 'numeric' });
  };

  const getEventsForDay = (date: Date) => {
    const dateString = date.toISOString().split('T')[0];
    return events.filter(event => event.date === dateString);
  };

  const days = getDaysInMonth(currentDate);
  const today = new Date().toISOString().split('T')[0];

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
              <Calendar className="w-7 h-7 text-black" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-white">Calendar</h1>
              <p className="text-[#a0a0a0]">
                {summary ? `${summary.total} events · ${summary.pending} pending` : 'Loading...'}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <button
              onClick={() => fetchEvents(true)}
              disabled={refreshing}
              className="p-2 rounded-xl bg-[#161616] text-[#a0a0a0] hover:text-[#d4a574] transition-colors border border-[#1f1f1f] disabled:opacity-50"
              title="Refresh"
            >
              <RefreshCw className={`w-5 h-5 ${refreshing ? 'animate-spin' : ''}`} />
            </button>
            <button
              onClick={() => navigateMonth(-1)}
              className="p-2 rounded-xl bg-[#161616] text-[#a0a0a0] hover:text-[#d4a574] transition-colors border border-[#1f1f1f]"
            >
              <ChevronLeft className="w-5 h-5" />
            </button>
            <h2 className="text-xl font-semibold text-white min-w-[200px] text-center">
              {formatDate(currentDate)}
            </h2>
            <button
              onClick={() => navigateMonth(1)}
              className="p-2 rounded-xl bg-[#161616] text-[#a0a0a0] hover:text-[#d4a574] transition-colors border border-[#1f1f1f]"
            >
              <ChevronRight className="w-5 h-5" />
            </button>

            <button
              onClick={() => setShowAddEventModal(true)}
              className="flex items-center gap-2 px-4 py-2 bg-[#d4a574] rounded-xl text-sm font-medium text-black hover:bg-[#c49664] transition-colors"
            >
              <Plus className="w-4 h-4" />
              Add Event
            </button>
          </div>
        </div>
      </div>

      {/* Loading and Error States */}
      {loading && (
        <div className="mb-6 p-6 bg-[#111111] rounded-2xl border border-[#1f1f1f] animate-fade-in-up">
          <div className="flex items-center justify-center h-64">
            <div className="flex flex-col items-center">
              <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-[#d4a574] mb-4"></div>
              <p className="text-[#a0a0a0]">Loading calendar events from vault...</p>
            </div>
          </div>
        </div>
      )}

      {error && (
        <div className="mb-6 p-4 bg-red-500/10 border border-red-500/30 rounded-xl animate-fade-in-up">
          <div className="flex items-center gap-2">
            <AlertTriangle className="w-5 h-5 text-red-400" />
            <span className="text-red-400">Error: {error}</span>
            <button
              onClick={() => fetchEvents()}
              className="ml-auto px-3 py-1 bg-red-500/20 text-red-400 rounded-lg text-sm hover:bg-red-500/30"
            >
              Retry
            </button>
          </div>
        </div>
      )}

      {!loading && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Calendar Grid */}
          <div className="lg:col-span-2">
            <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6 animate-fade-in-up delay-100">
              <div className="grid grid-cols-7 gap-1 mb-4">
                {['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map(day => (
                  <div key={day} className="text-center text-sm font-medium text-[#666] py-2">
                    {day}
                  </div>
                ))}
              </div>

              <div className="grid grid-cols-7 gap-1">
                {days.map((day, index) => {
                  if (!day) {
                    return <div key={`empty-${index}`} className="min-h-24 p-2" />;
                  }

                  const dayEvents = getEventsForDay(day);
                  const dateStr = day.toISOString().split('T')[0];
                  const isToday = dateStr === today;

                  return (
                    <div
                      key={index}
                      className={`min-h-24 p-2 border border-[#1f1f1f] rounded-lg cursor-pointer hover:border-[#d4a574]/30 transition-colors ${
                        isToday ? 'bg-[#d4a574]/5 border-[#d4a574]/30' : 'bg-[#161616]'
                      }`}
                      onClick={() => {
                        setNewEvent(prev => ({ ...prev, date: dateStr }));
                        setShowAddEventModal(true);
                      }}
                    >
                      <div className={`text-sm font-medium mb-1 ${
                        isToday ? 'text-[#d4a574]' : 'text-[#a0a0a0]'
                      }`}>
                        {day.getDate()}
                      </div>
                      <div className="space-y-1">
                        {dayEvents.slice(0, 2).map(event => (
                          <div
                            key={event.id}
                            className={`text-xs p-1 rounded truncate cursor-pointer hover:opacity-80 ${getEventTypeColor(event.type)}`}
                            onClick={(e) => {
                              e.stopPropagation();
                              setSelectedEvent(event);
                            }}
                          >
                            {event.title}
                          </div>
                        ))}
                        {dayEvents.length > 2 && (
                          <div className="text-xs text-[#666]">+{dayEvents.length - 2} more</div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Events List */}
          <div className="space-y-6">
            {/* Today's Events */}
            <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6 animate-fade-in-up delay-200">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-[#d4a574]/20 rounded-lg">
                  <Clock className="w-5 h-5 text-[#d4a574]" />
                </div>
                <div>
                  <h2 className="text-lg font-semibold text-white">Today&apos;s Schedule</h2>
                  <p className="text-sm text-[#666]">{new Date().toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric' })}</p>
                </div>
              </div>

              <div className="space-y-3 max-h-[300px] overflow-y-auto">
                {events
                  .filter(event => event.date === today)
                  .map((event, index) => (
                    <div
                      key={event.id}
                      className="p-3 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors cursor-pointer animate-fade-in-up"
                      style={{ animationDelay: `${index * 50}ms` }}
                      onClick={() => setSelectedEvent(event)}
                    >
                      <div className="flex items-start justify-between">
                        <div className="flex items-start gap-3">
                          <div className={`p-1.5 rounded-lg ${getEventTypeColor(event.type).split(' ')[0]}`}>
                            {getEventTypeIcon(event.type)}
                          </div>
                          <div>
                            <h3 className="font-medium text-white text-sm">{event.title}</h3>
                            <p className="text-xs text-[#666]">{event.time}</p>
                            {event.source && (
                              <p className="text-xs text-[#555] mt-1">{event.source}</p>
                            )}
                          </div>
                        </div>
                        <div className="flex items-center gap-2">
                          {event.priority === 'high' && (
                            <span className="px-2 py-0.5 bg-red-500/20 text-red-400 rounded-full text-xs font-medium">
                              High
                            </span>
                          )}
                          {getStatusBadge(event.status)}
                        </div>
                      </div>
                    </div>
                  ))}

                {events.filter(event => event.date === today).length === 0 && (
                  <div className="text-center py-8 text-[#666]">
                    <Calendar className="w-12 h-12 mx-auto mb-2 opacity-30" />
                    <p>No events scheduled for today</p>
                    <button
                      onClick={() => {
                        setNewEvent(prev => ({ ...prev, date: today }));
                        setShowAddEventModal(true);
                      }}
                      className="mt-2 text-[#d4a574] text-sm hover:underline"
                    >
                      Add an event
                    </button>
                  </div>
                )}
              </div>
            </div>

            {/* Upcoming Events */}
            <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] p-6 animate-fade-in-up delay-300">
              <div className="flex items-center gap-3 mb-4">
                <div className="p-2 bg-emerald-500/20 rounded-lg">
                  <AlertTriangle className="w-5 h-5 text-emerald-400" />
                </div>
                <div>
                  <h2 className="text-lg font-semibold text-white">Upcoming Events</h2>
                  <p className="text-sm text-[#666]">Next 7 days</p>
                </div>
              </div>

              <div className="space-y-3 max-h-[300px] overflow-y-auto">
                {events
                  .filter(event => {
                    const eventDate = new Date(event.date);
                    const now = new Date();
                    const weekFromNow = new Date();
                    weekFromNow.setDate(now.getDate() + 7);
                    return eventDate > now && eventDate <= weekFromNow && (event.status === 'upcoming' || event.status === 'pending');
                  })
                  .sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime())
                  .slice(0, 8)
                  .map((event, index) => (
                    <div
                      key={event.id}
                      className="p-3 bg-[#161616] rounded-xl border border-[#1f1f1f] hover:border-[#d4a574]/30 transition-colors cursor-pointer animate-fade-in-up"
                      style={{ animationDelay: `${index * 50}ms` }}
                      onClick={() => setSelectedEvent(event)}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <div className={`p-1.5 rounded-lg ${getEventTypeColor(event.type).split(' ')[0]}`}>
                            {getEventTypeIcon(event.type)}
                          </div>
                          <div>
                            <h3 className="font-medium text-white text-sm">{event.title}</h3>
                            <p className="text-xs text-[#666]">
                              {new Date(event.date).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric' })} · {event.time}
                            </p>
                          </div>
                        </div>
                        {event.priority === 'high' && (
                          <span className="px-2 py-0.5 bg-red-500/20 text-red-400 rounded-full text-xs font-medium">
                            High
                          </span>
                        )}
                      </div>
                    </div>
                  ))}

                {events.filter(event => new Date(event.date) > new Date() && (event.status === 'upcoming' || event.status === 'pending')).length === 0 && (
                  <div className="text-center py-8 text-[#666]">
                    <CheckCircle className="w-12 h-12 mx-auto mb-2 opacity-30" />
                    <p>No upcoming events</p>
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Add Event Modal */}
      {showAddEventModal && (
        <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4">
          <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] max-w-md w-full animate-fade-in-up">
            <div className="flex items-center justify-between p-4 border-b border-[#1f1f1f]">
              <div className="flex items-center gap-3">
                <Plus className="w-5 h-5 text-[#d4a574]" />
                <h3 className="font-semibold text-white">Add New Event</h3>
              </div>
              <button
                onClick={() => setShowAddEventModal(false)}
                className="p-1.5 rounded-lg hover:bg-[#1f1f1f] transition-colors"
              >
                <X className="w-5 h-5 text-[#666]" />
              </button>
            </div>

            <form onSubmit={handleSubmit} className="p-4 space-y-4">
              <div>
                <label className="block text-sm font-medium text-[#a0a0a0] mb-1">Title *</label>
                <input
                  type="text"
                  name="title"
                  value={newEvent.title}
                  onChange={handleInputChange}
                  placeholder="Event title"
                  className="w-full px-3 py-2 bg-[#161616] border border-[#1f1f1f] rounded-lg text-white placeholder-[#666] focus:outline-none focus:border-[#d4a574]/50"
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-[#a0a0a0] mb-1">Date</label>
                  <input
                    type="date"
                    name="date"
                    value={newEvent.date}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 bg-[#161616] border border-[#1f1f1f] rounded-lg text-white focus:outline-none focus:border-[#d4a574]/50"
                  />
                </div>
                <div>
                  <label className="block text-sm font-medium text-[#a0a0a0] mb-1">Time</label>
                  <input
                    type="time"
                    name="time"
                    value={newEvent.time}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 bg-[#161616] border border-[#1f1f1f] rounded-lg text-white focus:outline-none focus:border-[#d4a574]/50"
                  />
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-[#a0a0a0] mb-1">Type</label>
                  <select
                    name="type"
                    value={newEvent.type}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 bg-[#161616] border border-[#1f1f1f] rounded-lg text-white focus:outline-none focus:border-[#d4a574]/50"
                  >
                    <option value="task">Task</option>
                    <option value="meeting">Meeting</option>
                    <option value="deadline">Deadline</option>
                    <option value="review">Review</option>
                    <option value="briefing">Briefing</option>
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-[#a0a0a0] mb-1">Priority</label>
                  <select
                    name="priority"
                    value={newEvent.priority}
                    onChange={handleInputChange}
                    className="w-full px-3 py-2 bg-[#161616] border border-[#1f1f1f] rounded-lg text-white focus:outline-none focus:border-[#d4a574]/50"
                  >
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-[#a0a0a0] mb-1">Description</label>
                <textarea
                  name="description"
                  value={newEvent.description}
                  onChange={handleInputChange}
                  placeholder="Optional description"
                  rows={3}
                  className="w-full px-3 py-2 bg-[#161616] border border-[#1f1f1f] rounded-lg text-white placeholder-[#666] focus:outline-none focus:border-[#d4a574]/50 resize-none"
                />
              </div>

              <div className="flex gap-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAddEventModal(false)}
                  className="flex-1 px-4 py-2 bg-[#161616] border border-[#1f1f1f] rounded-lg text-[#a0a0a0] hover:text-white transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={creating}
                  className="flex-1 px-4 py-2 bg-[#d4a574] rounded-lg text-black font-medium hover:bg-[#c49664] transition-colors disabled:opacity-50 flex items-center justify-center gap-2"
                >
                  {creating ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      Creating...
                    </>
                  ) : (
                    <>
                      <Plus className="w-4 h-4" />
                      Create Event
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Event Detail Modal */}
      {selectedEvent && (
        <div className="fixed inset-0 bg-black/80 flex items-center justify-center z-50 p-4" onClick={() => setSelectedEvent(null)}>
          <div className="bg-[#111111] rounded-2xl border border-[#1f1f1f] max-w-md w-full animate-fade-in-up" onClick={e => e.stopPropagation()}>
            <div className="flex items-center justify-between p-4 border-b border-[#1f1f1f]">
              <div className="flex items-center gap-3">
                <div className={`p-2 rounded-lg ${getEventTypeColor(selectedEvent.type).split(' ')[0]}`}>
                  {getEventTypeIcon(selectedEvent.type)}
                </div>
                <div>
                  <h3 className="font-semibold text-white">{selectedEvent.title}</h3>
                  <p className="text-sm text-[#666]">{selectedEvent.type}</p>
                </div>
              </div>
              <button
                onClick={() => setSelectedEvent(null)}
                className="p-1.5 rounded-lg hover:bg-[#1f1f1f] transition-colors"
              >
                <X className="w-5 h-5 text-[#666]" />
              </button>
            </div>

            <div className="p-4 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-medium text-[#666] mb-1">Date</label>
                  <p className="text-white">{new Date(selectedEvent.date).toLocaleDateString('en-US', { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' })}</p>
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#666] mb-1">Time</label>
                  <p className="text-white">{selectedEvent.time}</p>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-medium text-[#666] mb-1">Priority</label>
                  <span className={`inline-block px-2 py-0.5 rounded-full text-xs ${
                    selectedEvent.priority === 'high' ? 'bg-red-500/20 text-red-400' :
                    selectedEvent.priority === 'low' ? 'bg-gray-500/20 text-gray-400' :
                    'bg-amber-500/20 text-amber-400'
                  }`}>
                    {selectedEvent.priority || 'medium'}
                  </span>
                </div>
                <div>
                  <label className="block text-xs font-medium text-[#666] mb-1">Status</label>
                  {getStatusBadge(selectedEvent.status) || <span className="text-white">{selectedEvent.status}</span>}
                </div>
              </div>

              {selectedEvent.description && (
                <div>
                  <label className="block text-xs font-medium text-[#666] mb-1">Description</label>
                  <p className="text-[#a0a0a0] text-sm">{selectedEvent.description}</p>
                </div>
              )}

              {selectedEvent.source && (
                <div>
                  <label className="block text-xs font-medium text-[#666] mb-1">Source</label>
                  <p className="text-[#a0a0a0] text-sm">{selectedEvent.source}</p>
                </div>
              )}

              {selectedEvent.filename && (
                <div>
                  <label className="block text-xs font-medium text-[#666] mb-1">File</label>
                  <p className="text-[#a0a0a0] text-sm font-mono">{selectedEvent.filename}</p>
                </div>
              )}
            </div>

            <div className="p-4 border-t border-[#1f1f1f]">
              <button
                onClick={() => setSelectedEvent(null)}
                className="w-full px-4 py-2 bg-[#161616] border border-[#1f1f1f] rounded-lg text-[#a0a0a0] hover:text-white transition-colors"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

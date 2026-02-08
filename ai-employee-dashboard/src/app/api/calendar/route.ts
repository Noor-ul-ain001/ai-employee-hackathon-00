// src/app/api/calendar/route.ts
import { NextRequest } from 'next/server';
import { promises as fs } from 'fs';
import path from 'path';

// Define the event type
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

interface FrontMatter {
  type?: string;
  title?: string;
  status?: string;
  priority?: string;
  created?: string;
  due_date?: string;
  source?: string;
  [key: string]: string | undefined;
}

// Parse YAML frontmatter from markdown content
function parseFrontMatter(content: string): { frontMatter: FrontMatter; body: string } {
  const frontMatterRegex = /^---\s*\n([\s\S]*?)\n---\s*\n([\s\S]*)$/;
  const match = content.match(frontMatterRegex);

  if (!match) {
    return { frontMatter: {}, body: content };
  }

  const frontMatterStr = match[1];
  const body = match[2];
  const frontMatter: FrontMatter = {};

  // Parse YAML-like frontmatter
  const lines = frontMatterStr.split('\n');
  for (const line of lines) {
    const colonIndex = line.indexOf(':');
    if (colonIndex > 0) {
      const key = line.substring(0, colonIndex).trim();
      const value = line.substring(colonIndex + 1).trim();
      frontMatter[key] = value;
    }
  }

  return { frontMatter, body };
}

// Format time from ISO date string
function formatTime(dateStr: string): string {
  try {
    const date = new Date(dateStr);
    return date.toLocaleTimeString('en-US', {
      hour: '2-digit',
      minute: '2-digit',
      hour12: true
    });
  } catch {
    return '09:00 AM';
  }
}

// Get date string from ISO date
function getDateString(dateStr: string): string {
  try {
    const date = new Date(dateStr);
    return date.toISOString().split('T')[0];
  } catch {
    return new Date().toISOString().split('T')[0];
  }
}

// Determine event type from filename or frontmatter
function determineEventType(filename: string, frontMatter: FrontMatter): CalendarEvent['type'] {
  const fm = frontMatter.type?.toLowerCase() || '';
  const fn = filename.toLowerCase();

  if (fm === 'task' || fn.includes('task')) return 'task';
  if (fm === 'email' || fn.includes('email')) return 'email';
  if (fm === 'briefing' || fn.includes('briefing')) return 'briefing';
  if (fm === 'meeting' || fn.includes('meeting')) return 'meeting';
  if (fm === 'deadline' || fn.includes('deadline') || fn.includes('due')) return 'deadline';
  if (fm === 'review' || fn.includes('review') || fn.includes('approve')) return 'review';

  return 'task';
}

// Determine priority from frontmatter or content
function determinePriority(frontMatter: FrontMatter, filename: string): CalendarEvent['priority'] {
  const priority = frontMatter.priority?.toLowerCase();
  if (priority === 'high' || priority === 'urgent') return 'high';
  if (priority === 'low') return 'low';
  if (filename.toLowerCase().includes('urgent')) return 'high';
  return 'medium';
}

// Determine status from frontmatter
function determineStatus(frontMatter: FrontMatter, folder: string): CalendarEvent['status'] {
  const status = frontMatter.status?.toLowerCase();
  if (status === 'completed' || status === 'done') return 'completed';
  if (status === 'missed' || status === 'failed') return 'missed';
  if (folder.toLowerCase().includes('done')) return 'completed';
  if (folder.toLowerCase().includes('failed')) return 'missed';
  return 'upcoming';
}

// Extract title from filename or frontmatter
function extractTitle(filename: string, frontMatter: FrontMatter): string {
  if (frontMatter.title) return frontMatter.title;

  // Clean up filename
  let title = filename.replace('.md', '');

  // Remove common prefixes and timestamps
  title = title.replace(/^\d{8}_\d{6}_/, ''); // Remove YYYYMMDD_HHMMSS_
  title = title.replace(/^(EMAIL|TASK|BRIEFING|APPROVE)_/i, '');
  title = title.replace(/_/g, ' ');

  // Truncate if too long
  if (title.length > 50) {
    title = title.substring(0, 47) + '...';
  }

  return title || 'Untitled';
}

// Vault path configuration
const VAULT_PATH = process.env.VAULT_PATH || 'C:/Users/E/Desktop/hackathons-projects/AI_Employee/AI_Employee_Vault';

// Function to scan vault for calendar-worthy events
async function getEventsFromVault(): Promise<CalendarEvent[]> {
  const events: CalendarEvent[] = [];

  // Directories to scan for events
  const dirsToScan = [
    { path: 'Needs_Action', defaultStatus: 'upcoming' as const },
    { path: 'Pending_Approval', defaultStatus: 'upcoming' as const },
    { path: 'In_Progress', defaultStatus: 'upcoming' as const },
    { path: 'Tasks/Pending', defaultStatus: 'upcoming' as const },
    { path: 'Tasks/In_Progress', defaultStatus: 'upcoming' as const },
    { path: 'Done', defaultStatus: 'completed' as const },
    { path: 'Tasks/Done', defaultStatus: 'completed' as const },
    { path: 'Briefings', defaultStatus: 'completed' as const },
  ];

  for (const dir of dirsToScan) {
    const dirPath = path.join(VAULT_PATH, dir.path);

    try {
      await fs.access(dirPath);
      const files = await fs.readdir(dirPath);

      for (const file of files) {
        if (!file.endsWith('.md')) continue;

        try {
          const filePath = path.join(dirPath, file);
          const content = await fs.readFile(filePath, 'utf-8');
          const { frontMatter, body } = parseFrontMatter(content);

          // Get date from frontmatter or filename
          let eventDate = new Date().toISOString().split('T')[0];
          let eventTime = '09:00 AM';

          if (frontMatter.created) {
            eventDate = getDateString(frontMatter.created);
            eventTime = formatTime(frontMatter.created);
          } else if (frontMatter.due_date) {
            eventDate = getDateString(frontMatter.due_date);
          } else {
            // Try to extract date from filename (YYYYMMDD pattern)
            const dateMatch = file.match(/(\d{4})(\d{2})(\d{2})/);
            if (dateMatch) {
              eventDate = `${dateMatch[1]}-${dateMatch[2]}-${dateMatch[3]}`;
            }
            // Try ISO date pattern in filename
            const isoMatch = file.match(/(\d{4}-\d{2}-\d{2})/);
            if (isoMatch) {
              eventDate = isoMatch[1];
            }
          }

          // Extract description from body (first paragraph)
          const descriptionMatch = body.match(/## Description\s*\n\n([^\n]+)/);
          const description = descriptionMatch
            ? descriptionMatch[1].substring(0, 200)
            : body.split('\n').find(line => line.trim() && !line.startsWith('#'))?.substring(0, 200) || '';

          const event: CalendarEvent = {
            id: `vault_${file.replace('.md', '').replace(/[^a-zA-Z0-9]/g, '_')}`,
            title: extractTitle(file, frontMatter),
            date: eventDate,
            time: eventTime,
            type: determineEventType(file, frontMatter),
            status: determineStatus(frontMatter, dir.path),
            priority: determinePriority(frontMatter, file),
            description: description,
            source: dir.path,
            filename: file
          };

          events.push(event);
        } catch (err) {
          console.error(`Error reading file ${file}:`, err);
        }
      }
    } catch {
      // Directory doesn't exist, skip silently
    }
  }

  // Sort events by date (newest first for today, then upcoming)
  return events.sort((a, b) => {
    const dateA = new Date(a.date);
    const dateB = new Date(b.date);
    return dateA.getTime() - dateB.getTime();
  });
}

// Create a new event in the vault
async function createEventInVault(eventData: {
  title: string;
  date: string;
  time: string;
  type: string;
  description?: string;
  priority?: string;
}): Promise<{ success: boolean; filename?: string; error?: string }> {
  try {
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const sanitizedTitle = eventData.title.replace(/[^a-zA-Z0-9\s]/g, '').replace(/\s+/g, '_').substring(0, 30);
    const filename = `TASK_${timestamp}_${sanitizedTitle}.md`;

    const content = `---
type: ${eventData.type || 'task'}
title: ${eventData.title}
status: pending
priority: ${eventData.priority || 'medium'}
created: ${new Date().toISOString()}
due_date: ${eventData.date}T${eventData.time}:00
source: calendar
---

# ${eventData.title}

## Description

${eventData.description || 'No description provided.'}

## Scheduled

- **Date:** ${eventData.date}
- **Time:** ${eventData.time}
- **Type:** ${eventData.type}
- **Priority:** ${eventData.priority || 'medium'}

## Checklist

- [ ] Review task
- [ ] Execute required actions
- [ ] Mark as complete

---

*Created via AI Employee Calendar*
`;

    const filePath = path.join(VAULT_PATH, 'Needs_Action', filename);
    await fs.writeFile(filePath, content, 'utf-8');

    return { success: true, filename };
  } catch (error) {
    console.error('Error creating event:', error);
    return {
      success: false,
      error: error instanceof Error ? error.message : 'Failed to create event'
    };
  }
}

export async function GET(_request: NextRequest) {
  try {
    const events = await getEventsFromVault();

    // Group events for summary
    const today = new Date().toISOString().split('T')[0];
    const todayEvents = events.filter(e => e.date === today);
    const upcomingEvents = events.filter(e => e.date > today && e.status === 'upcoming');
    const pendingCount = events.filter(e => e.status === 'upcoming' || e.status === 'pending').length;

    return new Response(
      JSON.stringify({
        events,
        summary: {
          total: events.length,
          today: todayEvents.length,
          upcoming: upcomingEvents.length,
          pending: pendingCount
        },
        lastUpdated: new Date().toISOString()
      }),
      {
        status: 200,
        headers: {
          'Content-Type': 'application/json',
          'Cache-Control': 'no-cache, no-store, must-revalidate'
        }
      }
    );
  } catch (error) {
    console.error('Error in calendar API:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to fetch calendar events',
        message: error instanceof Error ? error.message : 'Unknown error'
      }),
      {
        status: 500,
        headers: {
          'Content-Type': 'application/json'
        }
      }
    );
  }
}

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { action } = body;

    if (action === 'create') {
      const result = await createEventInVault({
        title: body.title,
        date: body.date,
        time: body.time,
        type: body.type || 'task',
        description: body.description,
        priority: body.priority
      });

      return new Response(
        JSON.stringify(result),
        {
          status: result.success ? 200 : 500,
          headers: { 'Content-Type': 'application/json' }
        }
      );
    }

    return new Response(
      JSON.stringify({ error: 'Unknown action' }),
      { status: 400, headers: { 'Content-Type': 'application/json' } }
    );
  } catch (error) {
    console.error('Error in calendar POST:', error);
    return new Response(
      JSON.stringify({
        error: 'Failed to process request',
        message: error instanceof Error ? error.message : 'Unknown error'
      }),
      { status: 500, headers: { 'Content-Type': 'application/json' } }
    );
  }
}

// Export a config to ensure this route is treated as dynamic
export const dynamic = 'force-dynamic';

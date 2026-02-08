import { NextRequest } from 'next/server';
import { promises as fs } from 'fs';
import path from 'path';

// Define the event type
interface CalendarEvent {
  id: string;
  title: string;
  date: string;
  time: string;
  type: 'meeting' | 'task' | 'deadline' | 'review' | 'briefing';
  status: 'upcoming' | 'completed' | 'missed';
  attendees?: string[];
  description?: string;
  priority?: 'low' | 'medium' | 'high';
}

// Function to scan vault for calendar-worthy events
async function getEventsFromVault(): Promise<CalendarEvent[]> {
  try {
    // This would normally connect to the MCP server to get real events
    // For now, we'll simulate by reading from the vault directories

    // In a real implementation, this would call the calendar MCP server
    // const mcpResult = await callMcpTool('calendar', 'read_calendar_events', { maxResults: 20 });

    // For demonstration, we'll create events based on common AI Employee tasks
    const events: CalendarEvent[] = [];

    // Add some example events based on common AI Employee tasks
    events.push({
      id: 'ceo_briefing_1',
      title: 'Weekly CEO Briefing',
      date: new Date().toISOString().split('T')[0],
      time: '08:00 AM',
      type: 'briefing',
      status: 'upcoming',
      description: 'Generate weekly CEO report with financial metrics',
      priority: 'high'
    });

    events.push({
      id: 'invoice_processing_1',
      title: 'Process Client Invoices',
      date: new Date(Date.now() + 86400000).toISOString().split('T')[0], // Tomorrow
      time: '09:00 AM',
      type: 'task',
      status: 'upcoming',
      description: 'Process new invoices in Odoo system',
      priority: 'medium'
    });

    events.push({
      id: 'social_post_1',
      title: 'Social Media Post',
      date: new Date(Date.now() + 172800000).toISOString().split('T')[0], // Day after tomorrow
      time: '10:00 AM',
      type: 'task',
      status: 'upcoming',
      description: 'Post weekly industry insights on X/Twitter',
      priority: 'medium'
    });

    // Simulate reading from vault files to extract scheduled tasks
    try {
      // Get the vault path from environment or default
      const vaultPath = process.env.VAULT_PATH || '../../../../../AI_Employee_Vault';
      const tasksPath = path.join(process.cwd(), vaultPath, 'Tasks');

      // Check if tasks directory exists
      await fs.access(tasksPath);

      // Read files in the tasks directory to find scheduled events
      const taskFiles = await fs.readdir(tasksPath);

      for (const file of taskFiles) {
        if (file.endsWith('.md')) {
          const filePath = path.join(tasksPath, file);
          const content = await fs.readFile(filePath, 'utf-8');

          // Look for dates in the file that might indicate scheduled tasks
          const dateRegex = /(\d{4}-\d{2}-\d{2})/g;
          const matches = [...content.matchAll(dateRegex)];

          for (const match of matches) {
            const eventDate = match[0];
            const now = new Date();
            const event = new Date(eventDate);

            // Only include future events
            if (event > now) {
              events.push({
                id: `task_${file}_${eventDate}`,
                title: `Task: ${file.replace('.md', '')}`,
                date: eventDate,
                time: '09:00 AM',
                type: 'task',
                status: 'upcoming',
                description: `Task extracted from ${file}`,
                priority: 'medium'
              });
            }
          }
        }
      }
    } catch {
      // Tasks directory might not exist, which is fine
      console.log('Tasks directory not found, skipping task-based events');
    }

    // Sort events by date
    return events.sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime());
  } catch (error) {
    console.error('Error reading events from vault:', error);
    // Return empty array if there's an error
    return [];
  }
}

export async function GET(_request: NextRequest) {
  try {
    const events = await getEventsFromVault();

    return new Response(
      JSON.stringify({
        events,
        count: events.length,
        lastUpdated: new Date().toISOString()
      }),
      {
        status: 200,
        headers: {
          'Content-Type': 'application/json'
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

// Export a config to ensure this route is treated as dynamic
export const dynamic = 'force-dynamic';
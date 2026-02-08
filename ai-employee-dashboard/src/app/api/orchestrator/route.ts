import { NextResponse } from 'next/server';
import { exec, spawn } from 'child_process';
import { promisify } from 'util';
import fs from 'fs';
import path from 'path';

const execAsync = promisify(exec);

const PROJECT_ROOT = process.env.PROJECT_ROOT || path.join(process.cwd(), '..');
const STATUS_FILE = path.join(PROJECT_ROOT, '.orchestrator_status.json');
const PID_FILE = path.join(PROJECT_ROOT, '.orchestrator.pid');

interface OrchestratorStatus {
  running: boolean;
  start_time: string | null;
  uptime_seconds: number;
  watchers: Record<string, { running: boolean }>;
  webhook_server: boolean;
  pending_approvals: number;
  last_update: string;
}

function readStatusFile(): OrchestratorStatus | null {
  try {
    if (fs.existsSync(STATUS_FILE)) {
      const content = fs.readFileSync(STATUS_FILE, 'utf-8');
      return JSON.parse(content);
    }
  } catch (error) {
    console.error('Failed to read status file:', error);
  }
  return null;
}

function savePid(pid: number): void {
  try {
    fs.writeFileSync(PID_FILE, pid.toString());
  } catch (error) {
    console.error('Failed to save PID:', error);
  }
}

function readPid(): number | null {
  try {
    if (fs.existsSync(PID_FILE)) {
      return parseInt(fs.readFileSync(PID_FILE, 'utf-8').trim());
    }
  } catch (error) {
    console.error('Failed to read PID:', error);
  }
  return null;
}

function deletePidFile(): void {
  try {
    if (fs.existsSync(PID_FILE)) {
      fs.unlinkSync(PID_FILE);
    }
  } catch (error) {
    console.error('Failed to delete PID file:', error);
  }
}

async function isProcessRunning(pid: number): Promise<boolean> {
  try {
    const { stdout } = await execAsync(`tasklist /FI "PID eq ${pid}" 2>NUL`);
    return stdout.includes(pid.toString());
  } catch {
    return false;
  }
}

async function findOrchestratorProcess(): Promise<number | null> {
  try {
    // Check for python processes running dynamic_orchestrator.py
    const { stdout } = await execAsync(
      `wmic process where "name='python.exe' or name='python3.exe'" get processid,commandline 2>NUL`
    );

    const lines = stdout.split('\n');
    for (const line of lines) {
      if (line.includes('dynamic_orchestrator.py')) {
        const match = line.match(/(\d+)\s*$/);
        if (match) {
          return parseInt(match[1]);
        }
      }
    }
  } catch (error) {
    console.error('Failed to find orchestrator process:', error);
  }
  return null;
}

export async function GET() {
  // Read the status file
  const status = readStatusFile();

  // Check if process is actually running
  let isActuallyRunning = false;
  let pid: number | null = null;

  // First check saved PID
  const savedPid = readPid();
  if (savedPid) {
    isActuallyRunning = await isProcessRunning(savedPid);
    if (isActuallyRunning) {
      pid = savedPid;
    } else {
      deletePidFile();
    }
  }

  // If not found via PID, search for process
  if (!isActuallyRunning) {
    pid = await findOrchestratorProcess();
    isActuallyRunning = pid !== null;
    if (pid) {
      savePid(pid);
    }
  }

  // Calculate uptime
  let uptime = '0s';
  if (status?.start_time) {
    const startTime = new Date(status.start_time);
    const now = new Date();
    const seconds = Math.floor((now.getTime() - startTime.getTime()) / 1000);

    if (seconds < 60) {
      uptime = `${seconds}s`;
    } else if (seconds < 3600) {
      const mins = Math.floor(seconds / 60);
      uptime = `${mins}m ${seconds % 60}s`;
    } else if (seconds < 86400) {
      const hours = Math.floor(seconds / 3600);
      const mins = Math.floor((seconds % 3600) / 60);
      uptime = `${hours}h ${mins}m`;
    } else {
      const days = Math.floor(seconds / 86400);
      const hours = Math.floor((seconds % 86400) / 3600);
      uptime = `${days}d ${hours}h`;
    }
  }

  // Count active watchers
  let activeWatchers = 0;
  let totalWatchers = 0;
  if (status?.watchers) {
    totalWatchers = Object.keys(status.watchers).length;
    activeWatchers = Object.values(status.watchers).filter(w => w.running).length;
  }

  return NextResponse.json({
    running: isActuallyRunning && (status?.running ?? false),
    pid,
    startTime: status?.start_time || null,
    uptime,
    uptimeSeconds: status?.uptime_seconds || 0,
    watchers: {
      active: activeWatchers,
      total: totalWatchers,
      details: status?.watchers || {}
    },
    webhookServer: status?.webhook_server || false,
    pendingApprovals: status?.pending_approvals || 0,
    lastUpdate: status?.last_update || null,
    statusFileExists: fs.existsSync(STATUS_FILE)
  });
}

export async function POST(request: Request) {
  const body = await request.json();
  const { action } = body;

  if (action === 'start') {
    // Check if already running
    const existingPid = await findOrchestratorProcess();
    if (existingPid) {
      return NextResponse.json({
        success: false,
        message: 'AI Employee is already running',
        pid: existingPid
      }, { status: 400 });
    }

    try {
      // Start the orchestrator as a detached process
      const orchestratorScript = path.join(PROJECT_ROOT, 'dynamic_orchestrator.py');

      if (!fs.existsSync(orchestratorScript)) {
        return NextResponse.json({
          success: false,
          message: 'Orchestrator script not found'
        }, { status: 404 });
      }

      // Use start command to run in new window (Windows)
      const logFile = path.join(PROJECT_ROOT, 'AI_Employee_Vault', 'Logs', `orchestrator_${new Date().toISOString().split('T')[0]}.log`);

      // Ensure logs directory exists
      const logsDir = path.dirname(logFile);
      if (!fs.existsSync(logsDir)) {
        fs.mkdirSync(logsDir, { recursive: true });
      }

      // Start process with start command to run independently
      const child = spawn('cmd', ['/c', 'start', '/B', 'python', orchestratorScript], {
        cwd: PROJECT_ROOT,
        detached: true,
        stdio: 'ignore',
        windowsHide: true
      });

      child.unref();

      // Wait a moment for the process to start
      await new Promise(resolve => setTimeout(resolve, 2000));

      // Find the newly started process
      const newPid = await findOrchestratorProcess();

      if (newPid) {
        savePid(newPid);
        return NextResponse.json({
          success: true,
          message: 'AI Employee started successfully',
          pid: newPid
        });
      } else {
        return NextResponse.json({
          success: true,
          message: 'AI Employee start command issued. Please refresh to check status.'
        });
      }

    } catch (error) {
      console.error('Failed to start orchestrator:', error);
      return NextResponse.json({
        success: false,
        message: `Failed to start: ${error instanceof Error ? error.message : 'Unknown error'}`
      }, { status: 500 });
    }

  } else if (action === 'stop') {
    try {
      // Find and kill the process
      let pid = readPid();

      if (!pid) {
        pid = await findOrchestratorProcess();
      }

      if (!pid) {
        deletePidFile();
        return NextResponse.json({
          success: false,
          message: 'AI Employee is not running'
        }, { status: 400 });
      }

      // Kill the process
      await execAsync(`taskkill /PID ${pid} /T /F`);

      deletePidFile();

      // Update status file
      if (fs.existsSync(STATUS_FILE)) {
        const status = readStatusFile();
        if (status) {
          status.running = false;
          fs.writeFileSync(STATUS_FILE, JSON.stringify(status, null, 2));
        }
      }

      return NextResponse.json({
        success: true,
        message: 'AI Employee stopped successfully'
      });

    } catch (error) {
      console.error('Failed to stop orchestrator:', error);
      return NextResponse.json({
        success: false,
        message: `Failed to stop: ${error instanceof Error ? error.message : 'Unknown error'}`
      }, { status: 500 });
    }

  } else if (action === 'restart') {
    try {
      // Stop first
      const pid = await findOrchestratorProcess();
      if (pid) {
        await execAsync(`taskkill /PID ${pid} /T /F`);
        deletePidFile();
        await new Promise(resolve => setTimeout(resolve, 2000));
      }

      // Then start
      const orchestratorScript = path.join(PROJECT_ROOT, 'dynamic_orchestrator.py');

      const child = spawn('cmd', ['/c', 'start', '/B', 'python', orchestratorScript], {
        cwd: PROJECT_ROOT,
        detached: true,
        stdio: 'ignore',
        windowsHide: true
      });

      child.unref();

      await new Promise(resolve => setTimeout(resolve, 2000));

      const newPid = await findOrchestratorProcess();
      if (newPid) {
        savePid(newPid);
      }

      return NextResponse.json({
        success: true,
        message: 'AI Employee restarted successfully',
        pid: newPid
      });

    } catch (error) {
      console.error('Failed to restart orchestrator:', error);
      return NextResponse.json({
        success: false,
        message: `Failed to restart: ${error instanceof Error ? error.message : 'Unknown error'}`
      }, { status: 500 });
    }

  } else {
    return NextResponse.json({
      success: false,
      message: 'Invalid action. Use: start, stop, or restart'
    }, { status: 400 });
  }
}

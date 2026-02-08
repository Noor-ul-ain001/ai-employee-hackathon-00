#!/usr/bin/env python3
"""
Process Manager - Production Process Management
-----------------------------------------------
PM2-like process manager for the AI Employee system.

Per Hackathon Document:
"Process Management solves this by wrapping your scripts in a supervisor
that ensures state persistence."

Features:
- Auto-restart on crash
- Startup persistence (run on boot)
- Process health monitoring
- Log management
- Graceful shutdown
- PID file tracking

This replaces the simple "python script.py" approach with robust
production-ready process management.
"""

import os
import sys
import json
import signal
import time
import subprocess
import logging
import threading
import atexit
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / '.env')
except ImportError:
    pass

# Setup logging
LOG_DIR = Path(__file__).parent / 'logs'
LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_DIR / f'process_manager_{datetime.now().strftime("%Y%m%d")}.log')
    ]
)
logger = logging.getLogger('ProcessManager')

# Configuration
PID_DIR = Path(__file__).parent / '.pids'
STATUS_FILE = Path(__file__).parent / '.process_status.json'
PID_DIR.mkdir(exist_ok=True)


@dataclass
class ProcessConfig:
    """Configuration for a managed process."""
    name: str
    script: str
    args: List[str] = None
    cwd: str = None
    env: Dict[str, str] = None
    auto_restart: bool = True
    max_restarts: int = 10
    restart_delay: int = 5
    enabled: bool = True


@dataclass
class ProcessState:
    """Runtime state of a managed process."""
    name: str
    pid: Optional[int] = None
    status: str = 'stopped'  # running, stopped, crashed, disabled
    started_at: Optional[str] = None
    restart_count: int = 0
    last_error: Optional[str] = None
    uptime_seconds: float = 0


class ManagedProcess:
    """
    Wrapper for a managed subprocess.

    Handles:
    - Starting/stopping the process
    - Auto-restart on crash
    - Log capture
    - Health monitoring
    """

    def __init__(self, config: ProcessConfig):
        self.config = config
        self.process: Optional[subprocess.Popen] = None
        self.state = ProcessState(name=config.name)
        self._stop_flag = threading.Event()
        self._log_file = LOG_DIR / f'{config.name}.log'

    def start(self) -> bool:
        """Start the managed process."""
        if not self.config.enabled:
            self.state.status = 'disabled'
            logger.info(f'{self.config.name}: Disabled, not starting')
            return False

        if self.process and self.process.poll() is None:
            logger.warning(f'{self.config.name}: Already running (PID {self.process.pid})')
            return True

        try:
            # Build command
            cmd = [sys.executable, self.config.script]
            if self.config.args:
                cmd.extend(self.config.args)

            # Build environment
            env = os.environ.copy()
            if self.config.env:
                env.update(self.config.env)

            # Open log file
            log_handle = open(self._log_file, 'a')

            # Start process
            self.process = subprocess.Popen(
                cmd,
                stdout=log_handle,
                stderr=subprocess.STDOUT,
                env=env,
                cwd=self.config.cwd or str(Path(__file__).parent)
            )

            # Update state
            self.state.pid = self.process.pid
            self.state.status = 'running'
            self.state.started_at = datetime.now().isoformat()

            # Write PID file
            pid_file = PID_DIR / f'{self.config.name}.pid'
            pid_file.write_text(str(self.process.pid))

            logger.info(f'{self.config.name}: Started (PID {self.process.pid})')
            return True

        except Exception as e:
            self.state.status = 'crashed'
            self.state.last_error = str(e)
            logger.error(f'{self.config.name}: Failed to start: {e}')
            return False

    def stop(self, timeout: int = 10) -> bool:
        """Stop the managed process gracefully."""
        self._stop_flag.set()

        if not self.process:
            return True

        if self.process.poll() is not None:
            # Already stopped
            self.state.status = 'stopped'
            return True

        try:
            # Try graceful shutdown
            logger.info(f'{self.config.name}: Stopping (PID {self.process.pid})...')
            self.process.terminate()

            try:
                self.process.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                logger.warning(f'{self.config.name}: Force killing...')
                self.process.kill()
                self.process.wait(timeout=5)

            # Update state
            self.state.status = 'stopped'
            self.state.pid = None

            # Remove PID file
            pid_file = PID_DIR / f'{self.config.name}.pid'
            if pid_file.exists():
                pid_file.unlink()

            logger.info(f'{self.config.name}: Stopped')
            return True

        except Exception as e:
            self.state.last_error = str(e)
            logger.error(f'{self.config.name}: Failed to stop: {e}')
            return False

    def is_running(self) -> bool:
        """Check if process is currently running."""
        if not self.process:
            return False
        return self.process.poll() is None

    def check_health(self) -> bool:
        """Check process health and restart if needed."""
        if not self.config.enabled:
            return True

        if self._stop_flag.is_set():
            return True

        if self.is_running():
            # Update uptime
            if self.state.started_at:
                started = datetime.fromisoformat(self.state.started_at)
                self.state.uptime_seconds = (datetime.now() - started).total_seconds()
            return True

        # Process has stopped
        exit_code = self.process.returncode if self.process else None
        logger.warning(f'{self.config.name}: Crashed (exit code: {exit_code})')

        self.state.status = 'crashed'

        # Check if we should restart
        if not self.config.auto_restart:
            return False

        if self.state.restart_count >= self.config.max_restarts:
            logger.error(f'{self.config.name}: Max restarts ({self.config.max_restarts}) reached')
            self.state.status = 'stopped'
            return False

        # Restart with delay
        self.state.restart_count += 1
        logger.info(f'{self.config.name}: Restarting in {self.config.restart_delay}s (attempt {self.state.restart_count})')
        time.sleep(self.config.restart_delay)

        return self.start()

    def get_state(self) -> dict:
        """Get current process state as dict."""
        return asdict(self.state)


class ProcessManager:
    """
    Manages multiple processes with health monitoring and auto-restart.

    Per hackathon doc:
    - "A PM acts as a watchdog"
    - "Auto-Restart: If the process exits with a non-zero code, the PM immediately restarts it"
    - "Startup Persistence: It hooks into the OS init system"
    - "Logging: It captures stdout/stderr to log files"
    """

    # Default processes to manage (AI Employee components)
    DEFAULT_PROCESSES = [
        ProcessConfig(
            name='orchestrator',
            script='dynamic_orchestrator.py',
            auto_restart=True,
            max_restarts=10
        ),
        ProcessConfig(
            name='gmail_watcher',
            script='gmail_watcher.py',
            auto_restart=True
        ),
        ProcessConfig(
            name='linkedin_watcher',
            script='linkedin_watcher.py',
            auto_restart=True
        ),
        ProcessConfig(
            name='social_media_watcher',
            script='social_media_watcher.py',
            auto_restart=True
        ),
        ProcessConfig(
            name='odoo_watcher',
            script='odoo_watcher.py',
            auto_restart=True
        ),
        ProcessConfig(
            name='whatsapp_webhook',
            script='whatsapp_webhook_server.py',
            auto_restart=True
        ),
        ProcessConfig(
            name='web_dashboard',
            script='web_dashboard.py',
            auto_restart=True
        ),
    ]

    def __init__(self, processes: List[ProcessConfig] = None):
        """Initialize process manager."""
        self.processes: Dict[str, ManagedProcess] = {}
        self._running = False
        self._monitor_thread: Optional[threading.Thread] = None

        # Load process configurations
        configs = processes or self.DEFAULT_PROCESSES
        for config in configs:
            self.processes[config.name] = ManagedProcess(config)

        # Register cleanup
        atexit.register(self.stop_all)
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        logger.info('Received shutdown signal')
        self.stop_all()
        sys.exit(0)

    def start(self, name: str) -> bool:
        """Start a specific process."""
        if name not in self.processes:
            logger.error(f'Unknown process: {name}')
            return False
        return self.processes[name].start()

    def stop(self, name: str) -> bool:
        """Stop a specific process."""
        if name not in self.processes:
            logger.error(f'Unknown process: {name}')
            return False
        return self.processes[name].stop()

    def restart(self, name: str) -> bool:
        """Restart a specific process."""
        self.stop(name)
        time.sleep(1)
        return self.start(name)

    def start_all(self):
        """Start all enabled processes."""
        logger.info('Starting all processes...')

        for name, process in self.processes.items():
            if process.config.enabled:
                process.start()
                time.sleep(0.5)  # Stagger starts

        # Start monitoring
        self._running = True
        self._monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self._monitor_thread.start()

        self._save_status()
        logger.info('All processes started')

    def stop_all(self):
        """Stop all processes gracefully."""
        logger.info('Stopping all processes...')
        self._running = False

        for name, process in self.processes.items():
            process.stop()

        self._save_status()
        logger.info('All processes stopped')

    def _monitor_loop(self):
        """Monitor process health continuously."""
        while self._running:
            for name, process in self.processes.items():
                if process.config.enabled:
                    process.check_health()

            self._save_status()
            time.sleep(10)  # Check every 10 seconds

    def _save_status(self):
        """Save current status to file."""
        status = {
            'timestamp': datetime.now().isoformat(),
            'manager_running': self._running,
            'processes': {
                name: proc.get_state()
                for name, proc in self.processes.items()
            }
        }
        STATUS_FILE.write_text(json.dumps(status, indent=2))

    def get_status(self) -> dict:
        """Get status of all processes."""
        return {
            name: proc.get_state()
            for name, proc in self.processes.items()
        }

    def list_processes(self) -> List[str]:
        """List all managed process names."""
        return list(self.processes.keys())


def main():
    """Run the process manager."""
    import argparse

    parser = argparse.ArgumentParser(description='AI Employee Process Manager')
    parser.add_argument('command', nargs='?', default='run',
                       choices=['run', 'start', 'stop', 'restart', 'status', 'list'],
                       help='Command to execute')
    parser.add_argument('--name', '-n', help='Process name for start/stop/restart')
    parser.add_argument('--all', '-a', action='store_true', help='Apply to all processes')

    args = parser.parse_args()

    pm = ProcessManager()

    if args.command == 'list':
        print("Managed processes:")
        for name in pm.list_processes():
            proc = pm.processes[name]
            status = 'enabled' if proc.config.enabled else 'disabled'
            print(f"  - {name}: {status}")

    elif args.command == 'status':
        if STATUS_FILE.exists():
            status = json.loads(STATUS_FILE.read_text())
            print(json.dumps(status, indent=2))
        else:
            print("No status file found. Manager may not be running.")

    elif args.command == 'start':
        if args.all:
            pm.start_all()
        elif args.name:
            pm.start(args.name)
        else:
            print("Specify --name or --all")

    elif args.command == 'stop':
        if args.all:
            pm.stop_all()
        elif args.name:
            pm.stop(args.name)
        else:
            print("Specify --name or --all")

    elif args.command == 'restart':
        if args.name:
            pm.restart(args.name)
        else:
            print("Specify --name to restart")

    elif args.command == 'run':
        print("=" * 60)
        print("AI Employee Process Manager")
        print("=" * 60)
        print(f"Managing {len(pm.processes)} processes")
        print("Press Ctrl+C to stop all processes")
        print("=" * 60)

        pm.start_all()

        # Keep running
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            pm.stop_all()


if __name__ == '__main__':
    main()

"""
Watchdog Process Manager
------------------------
Monitors and auto-restarts critical AI Employee processes.
Ensures system resilience and continuous operation.

Gold Tier Feature: Error recovery and graceful degradation.
"""

import os
import sys
import time
import json
import signal
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, List
import logging


class ProcessConfig:
    """Configuration for a managed process."""

    def __init__(
        self,
        name: str,
        command: str,
        args: Optional[List[str]] = None,
        max_restarts: int = 5,
        restart_window: int = 300,  # seconds
        health_check_interval: int = 60,
        enabled: bool = True
    ):
        self.name = name
        self.command = command
        self.args = args or []
        self.max_restarts = max_restarts
        self.restart_window = restart_window
        self.health_check_interval = health_check_interval
        self.enabled = enabled


class ManagedProcess:
    """Represents a process being managed by the watchdog."""

    def __init__(self, config: ProcessConfig):
        self.config = config
        self.process: Optional[subprocess.Popen] = None
        self.restart_times: List[datetime] = []
        self.last_health_check: Optional[datetime] = None
        self.status = 'stopped'
        self.pid: Optional[int] = None

    def start(self) -> bool:
        """Start the process."""
        if self.process and self.process.poll() is None:
            return True  # Already running

        try:
            cmd = [self.config.command] + self.config.args
            self.process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                start_new_session=True
            )
            self.pid = self.process.pid
            self.status = 'running'
            self.restart_times.append(datetime.now())
            return True
        except Exception as e:
            self.status = 'error'
            return False

    def stop(self):
        """Stop the process gracefully."""
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
            self.process = None
            self.pid = None
            self.status = 'stopped'

    def is_running(self) -> bool:
        """Check if the process is running."""
        if not self.process:
            return False
        return self.process.poll() is None

    def can_restart(self) -> bool:
        """Check if we can restart (not exceeded max restarts in window)."""
        cutoff = datetime.now() - timedelta(seconds=self.config.restart_window)
        recent_restarts = [t for t in self.restart_times if t > cutoff]
        return len(recent_restarts) < self.config.max_restarts

    def get_status(self) -> Dict:
        """Get current process status."""
        return {
            'name': self.config.name,
            'status': self.status,
            'pid': self.pid,
            'is_running': self.is_running(),
            'restart_count': len(self.restart_times),
            'can_restart': self.can_restart(),
            'last_health_check': self.last_health_check.isoformat() if self.last_health_check else None
        }


class WatchdogManager:
    """
    Manages multiple processes, monitoring and restarting them as needed.
    """

    def __init__(self, vault_path: str):
        """
        Initialize the watchdog manager.

        Args:
            vault_path: Path to Obsidian vault for logging
        """
        self.vault_path = Path(vault_path)
        self.logs_folder = self.vault_path / 'Logs'
        self.logs_folder.mkdir(parents=True, exist_ok=True)

        self.processes: Dict[str, ManagedProcess] = {}
        self.running = False

        self.logger = logging.getLogger('WatchdogManager')
        if not self.logger.handlers:
            handler = logging.StreamHandler()
            handler.setFormatter(logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            ))
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)

        # Setup signal handlers
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals gracefully."""
        self.logger.info(f'Received signal {signum}, shutting down...')
        self.stop_all()
        sys.exit(0)

    def register_process(self, config: ProcessConfig):
        """Register a process to be managed."""
        self.processes[config.name] = ManagedProcess(config)
        self.logger.info(f'Registered process: {config.name}')

    def register_default_processes(self):
        """Register the default AI Employee processes."""
        python_cmd = sys.executable

        default_configs = [
            ProcessConfig(
                name='gmail_watcher',
                command=python_cmd,
                args=['gmail_watcher.py', '--vault', str(self.vault_path)],
                max_restarts=5,
                restart_window=300
            ),
            ProcessConfig(
                name='filesystem_watcher',
                command=python_cmd,
                args=['filesystem_watcher.py', '--vault', str(self.vault_path)],
                max_restarts=5,
                restart_window=300
            ),
            ProcessConfig(
                name='linkedin_watcher',
                command=python_cmd,
                args=['linkedin_watcher.py', '--vault', str(self.vault_path)],
                max_restarts=3,
                restart_window=600
            ),
            ProcessConfig(
                name='xero_watcher',
                command=python_cmd,
                args=['xero_watcher.py', '--vault', str(self.vault_path)],
                max_restarts=3,
                restart_window=600
            ),
            ProcessConfig(
                name='social_media_watcher',
                command=python_cmd,
                args=['social_media_watcher.py', '--vault', str(self.vault_path)],
                max_restarts=3,
                restart_window=600
            ),
        ]

        for config in default_configs:
            self.register_process(config)

    def start_all(self):
        """Start all enabled processes."""
        for name, proc in self.processes.items():
            if proc.config.enabled:
                self.logger.info(f'Starting {name}...')
                if proc.start():
                    self.logger.info(f'{name} started (PID: {proc.pid})')
                else:
                    self.logger.error(f'Failed to start {name}')

    def stop_all(self):
        """Stop all managed processes."""
        self.running = False
        for name, proc in self.processes.items():
            self.logger.info(f'Stopping {name}...')
            proc.stop()
            self.logger.info(f'{name} stopped')

    def check_and_restart(self):
        """Check all processes and restart any that have stopped."""
        for name, proc in self.processes.items():
            if not proc.config.enabled:
                continue

            if not proc.is_running():
                proc.status = 'crashed'
                self.logger.warning(f'{name} is not running')

                if proc.can_restart():
                    self.logger.info(f'Attempting to restart {name}...')
                    if proc.start():
                        self.logger.info(f'{name} restarted (PID: {proc.pid})')
                        self._notify_restart(name)
                    else:
                        self.logger.error(f'Failed to restart {name}')
                        self._notify_failure(name)
                else:
                    self.logger.error(
                        f'{name} exceeded max restarts ({proc.config.max_restarts}) '
                        f'in {proc.config.restart_window} seconds'
                    )
                    self._notify_max_restarts(name)

            proc.last_health_check = datetime.now()

    def _notify_restart(self, process_name: str):
        """Create notification for process restart."""
        notification_file = self.vault_path / 'Needs_Action' / f'WATCHDOG_{datetime.now().strftime("%Y%m%d_%H%M%S")}.md'
        content = f"""---
type: watchdog_notification
process: {process_name}
event: restart
priority: low
created: {datetime.now().isoformat()}
---

# Process Restarted

The **{process_name}** process was automatically restarted.

This is a normal recovery operation. No action required unless restarts become frequent.
"""
        notification_file.write_text(content, encoding='utf-8')

    def _notify_failure(self, process_name: str):
        """Create notification for process failure."""
        notification_file = self.vault_path / 'Needs_Action' / f'WATCHDOG_FAIL_{datetime.now().strftime("%Y%m%d_%H%M%S")}.md'
        content = f"""---
type: watchdog_notification
process: {process_name}
event: restart_failed
priority: high
created: {datetime.now().isoformat()}
---

# Process Restart Failed

The **{process_name}** process failed to restart.

## Action Required
1. Check the process logs
2. Verify configuration
3. Manually restart if needed
"""
        notification_file.write_text(content, encoding='utf-8')

    def _notify_max_restarts(self, process_name: str):
        """Create notification for max restarts exceeded."""
        notification_file = self.vault_path / 'Needs_Action' / f'WATCHDOG_MAX_{datetime.now().strftime("%Y%m%d_%H%M%S")}.md'
        content = f"""---
type: watchdog_notification
process: {process_name}
event: max_restarts_exceeded
priority: high
created: {datetime.now().isoformat()}
---

# Maximum Restarts Exceeded

The **{process_name}** process has exceeded the maximum restart limit.

This usually indicates a persistent problem that requires manual intervention.

## Action Required
1. Check process logs for recurring errors
2. Fix the underlying issue
3. Reset the restart counter by restarting the watchdog
"""
        notification_file.write_text(content, encoding='utf-8')

    def get_status(self) -> Dict:
        """Get status of all managed processes."""
        return {
            'timestamp': datetime.now().isoformat(),
            'running': self.running,
            'processes': {
                name: proc.get_status()
                for name, proc in self.processes.items()
            }
        }

    def write_status_file(self):
        """Write current status to file."""
        status_file = self.vault_path / '.watchdog_status.json'
        status_file.write_text(json.dumps(self.get_status(), indent=2))

    def run(self, check_interval: int = 60):
        """
        Run the watchdog loop.

        Args:
            check_interval: Seconds between health checks
        """
        self.running = True
        self.logger.info('Watchdog manager starting...')

        # Start all processes
        self.start_all()

        self.logger.info(f'Monitoring {len(self.processes)} processes...')

        while self.running:
            try:
                self.check_and_restart()
                self.write_status_file()
            except Exception as e:
                self.logger.error(f'Error in watchdog loop: {e}')

            time.sleep(check_interval)

        self.logger.info('Watchdog manager stopped')


def create_systemd_service(install_path: str, vault_path: str) -> str:
    """
    Generate a systemd service file for Linux deployment.

    Args:
        install_path: Path to AI Employee installation
        vault_path: Path to Obsidian vault

    Returns:
        Service file content
    """
    return f"""[Unit]
Description=AI Employee Watchdog Manager
After=network.target

[Service]
Type=simple
User={os.getenv('USER', 'root')}
WorkingDirectory={install_path}
ExecStart={sys.executable} watchdog_manager.py --vault {vault_path}
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""


def create_windows_task_xml(install_path: str, vault_path: str) -> str:
    """
    Generate Windows Task Scheduler XML for Windows deployment.

    Args:
        install_path: Path to AI Employee installation
        vault_path: Path to Obsidian vault

    Returns:
        Task XML content
    """
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <Triggers>
    <BootTrigger>
      <Enabled>true</Enabled>
    </BootTrigger>
  </Triggers>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>true</AllowHardTerminate>
    <StartWhenAvailable>true</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>false</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>false</WakeToRun>
    <ExecutionTimeLimit>PT0S</ExecutionTimeLimit>
    <Priority>7</Priority>
    <RestartOnFailure>
      <Interval>PT1M</Interval>
      <Count>3</Count>
    </RestartOnFailure>
  </Settings>
  <Actions Context="Author">
    <Exec>
      <Command>{sys.executable}</Command>
      <Arguments>watchdog_manager.py --vault "{vault_path}"</Arguments>
      <WorkingDirectory>{install_path}</WorkingDirectory>
    </Exec>
  </Actions>
</Task>
"""


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='AI Employee Watchdog Manager')
    parser.add_argument('--vault', default='./AI_Employee_Vault', help='Path to vault')
    parser.add_argument('--interval', type=int, default=60, help='Check interval in seconds')
    parser.add_argument('--status', action='store_true', help='Show status and exit')
    parser.add_argument('--generate-systemd', action='store_true', help='Generate systemd service file')
    parser.add_argument('--generate-windows-task', action='store_true', help='Generate Windows task XML')

    args = parser.parse_args()

    if args.generate_systemd:
        print(create_systemd_service(os.getcwd(), args.vault))
        sys.exit(0)

    if args.generate_windows_task:
        print(create_windows_task_xml(os.getcwd(), args.vault))
        sys.exit(0)

    manager = WatchdogManager(args.vault)
    manager.register_default_processes()

    if args.status:
        print(json.dumps(manager.get_status(), indent=2))
        sys.exit(0)

    manager.run(args.interval)

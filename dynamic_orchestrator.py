#!/usr/bin/env python3
"""
Dynamic Orchestrator - Gold Tier Implementation
-----------------------------------------------
Main entry point for running the AI Employee system dynamically.
Manages all watchers, notification services, and the webhook server
without requiring manual Claude Code invocation.

Per Hackathon Document Requirements:
- Runs 24/7 as a Digital FTE (Full-Time Equivalent)
- Autonomous task execution with human-in-the-loop approval
- Scheduled CEO Briefings (Sunday 8PM)
- Process management with auto-restart
- WhatsApp keyword monitoring

Features:
- Starts all watchers automatically
- Runs WhatsApp webhook server for approvals
- Processes approved items automatically
- Handles graceful shutdown
- Auto-restarts failed components
- Scheduled tasks (CEO Briefing on Sunday 8PM)
- WhatsApp keyword watcher for urgent messages
"""

import os
import sys
import signal
import time
import json
import threading
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Callable
import logging

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / '.env')
except ImportError:
    pass

# Import local modules
from approval_processor import ApprovalProcessor, ApprovalWatcher
from notification_hub import NotificationHub, ApprovalNotificationService
from action_executor import ActionExecutor

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger('DynamicOrchestrator')

# Configuration
VAULT_DIR = Path(__file__).parent / "AI_Employee_Vault"
LOGS_DIR = VAULT_DIR / "Logs"
STATUS_FILE = Path(__file__).parent / ".orchestrator_status.json"

# Execution mode - set via environment or default to production
# Per hackathon doc: "DRY_RUN=false" for production
EXECUTION_MODE = os.getenv('EXECUTION_MODE', 'production')  # 'production' or 'development'
DRY_RUN = os.getenv('DRY_RUN', 'false').lower() == 'true'

# CEO Briefing Schedule (per hackathon doc: Sunday 8PM)
CEO_BRIEFING_DAY = int(os.getenv('CEO_BRIEFING_DAY', '6'))  # 6 = Sunday
CEO_BRIEFING_HOUR = int(os.getenv('CEO_BRIEFING_HOUR', '20'))  # 20 = 8PM
CEO_BRIEFING_MINUTE = int(os.getenv('CEO_BRIEFING_MINUTE', '0'))

# Watchers to run
# 'type' can be 'class' (uses BaseWatcher subclass) or 'script' (runs main function)
# Per hackathon doc: All watchers should run continuously
WATCHERS = {
    'gmail': {
        'module': 'gmail_watcher',
        'type': 'script',
        'enabled': True,
        'description': 'Monitors Gmail for new messages, creates action files'
    },
    'linkedin': {
        'module': 'linkedin_watcher',
        'class': 'LinkedInWatcher',
        'type': 'class',
        'args': {'check_interval': 3600},
        'enabled': True,
        'description': 'LinkedIn connection and posting automation'
    },
    'social_media': {
        'module': 'social_media_watcher',
        'class': 'SocialMediaWatcher',
        'type': 'class',
        'args': {'check_interval': 1800},
        'enabled': True,
        'description': 'Twitter/X and multi-platform social media'
    },
    'filesystem': {
        'module': 'filesystem_watcher',
        'class': 'FileSystemWatcher',
        'type': 'class',
        'args': {'drop_folder': './AI_Employee_Vault/Dropped_Files'},
        'enabled': True,
        'description': 'Watches drop folder for new files'
    },
    # Gold Tier: Odoo Accounting Watcher
    'odoo': {
        'module': 'odoo_watcher',
        'class': 'OdooWatcher',
        'type': 'class',
        'args': {'check_interval': 3600},
        'enabled': os.getenv('USE_ODOO_MCP', 'false').lower() == 'true',
        'description': 'Odoo ERP integration for accounting'
    },
    # Gold Tier: Ralph Wiggum Autonomous Task Loop
    # Per hackathon doc: "Ralph Wiggum loop for autonomous multi-step task completion"
    'ralph_wiggum': {
        'module': 'ralph_wiggum_loop',
        'class': 'RalphWiggumLoop',
        'type': 'class',
        'args': {
            'check_interval': 30,
            'auto_execute': True,  # ENABLED per hackathon doc
            'dry_run': DRY_RUN     # Controlled by environment
        },
        'enabled': True,
        'description': 'Autonomous multi-step task execution with approval gates'
    },
    # Gold Tier: WhatsApp Keyword Watcher
    'whatsapp_keywords': {
        'module': 'whatsapp_keyword_watcher',
        'class': 'WhatsAppKeywordWatcher',
        'type': 'class',
        'args': {'check_interval': 30},
        'enabled': True,
        'description': 'Monitors WhatsApp for urgent keywords'
    },
    # Deprecated: Xero watcher (replaced by Odoo)
    'xero': {
        'module': 'xero_watcher',
        'class': 'XeroWatcher',
        'type': 'class',
        'args': {'check_interval': 3600},
        'enabled': False  # Disabled - use Odoo instead
    }
}

# Scheduled tasks per hackathon document
SCHEDULED_TASKS = {
    'ceo_briefing': {
        'description': 'Weekly CEO Briefing - Sunday 8PM',
        'day': CEO_BRIEFING_DAY,
        'hour': CEO_BRIEFING_HOUR,
        'minute': CEO_BRIEFING_MINUTE,
        'enabled': True
    },
    'daily_summary': {
        'description': 'Daily activity summary - 8AM',
        'hour': 8,
        'minute': 0,
        'enabled': True
    },
    'subscription_audit': {
        'description': 'Monthly subscription audit - 1st of month',
        'day_of_month': 1,
        'hour': 9,
        'minute': 0,
        'enabled': True
    }
}


class ScriptWatcher:
    """Wrapper for script-based watchers that runs them as subprocesses."""

    def __init__(self, name: str, module_name: str):
        self.name = name
        self.module_name = module_name
        self.process = None
        self.is_running = False

    def run(self):
        """Run the script as a subprocess."""
        script_path = Path(__file__).parent / f"{self.module_name}.py"

        if not script_path.exists():
            print(f"  Warning: Script not found: {script_path}")
            return

        self.is_running = True
        try:
            self.process = subprocess.Popen(
                [sys.executable, str(script_path)],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True
            )

            # Stream output
            if self.process.stdout:
                for line in self.process.stdout:
                    print(f"  [{self.name}] {line.strip()}")

        except Exception as e:
            print(f"  [{self.name}] Error: {e}")
        finally:
            self.is_running = False

    def stop(self):
        """Stop the subprocess."""
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except:
                self.process.kill()
        self.is_running = False


class ScheduledTaskRunner:
    """
    Runs scheduled tasks at specified times.
    Per hackathon doc: "CEO Briefing runs every Sunday night"
    """

    def __init__(self, vault_path: str):
        self.vault_path = Path(vault_path)
        self.last_run: Dict[str, datetime] = {}
        self.logger = logging.getLogger('ScheduledTaskRunner')

    def should_run(self, task_name: str, task_config: Dict) -> bool:
        """Check if a scheduled task should run now."""
        now = datetime.now()

        # Check if already run today/this week
        last = self.last_run.get(task_name)
        if last:
            # For weekly tasks, check if same week
            if 'day' in task_config:
                if last.isocalendar()[1] == now.isocalendar()[1]:
                    return False
            # For daily tasks, check if same day
            elif last.date() == now.date():
                return False

        # Check day of week for weekly tasks
        if 'day' in task_config:
            if now.weekday() != task_config['day']:
                return False

        # Check day of month for monthly tasks
        if 'day_of_month' in task_config:
            if now.day != task_config['day_of_month']:
                return False

        # Check time window (within 5 minutes of scheduled time)
        target_hour = task_config.get('hour', 0)
        target_minute = task_config.get('minute', 0)

        current_minutes = now.hour * 60 + now.minute
        target_minutes = target_hour * 60 + target_minute

        if abs(current_minutes - target_minutes) <= 5:
            return True

        return False

    def mark_run(self, task_name: str):
        """Mark a task as run."""
        self.last_run[task_name] = datetime.now()

    def run_ceo_briefing(self) -> bool:
        """
        Generate CEO Briefing.
        Per hackathon doc: "Monday Morning CEO Briefing"
        """
        try:
            from ceo_briefing_generator import CEOBriefingGenerator
            generator = CEOBriefingGenerator(str(self.vault_path))
            filepath = generator.generate_briefing(lookback_days=7)
            self.logger.info(f'CEO Briefing generated: {filepath}')

            # Send notification
            try:
                from notification_hub import NotificationHub
                hub = NotificationHub(str(self.vault_path))
                hub.notify(
                    "CEO Briefing Ready",
                    f"Weekly briefing has been generated: {filepath.name}",
                    priority='high'
                )
            except Exception as e:
                self.logger.warning(f'Failed to send briefing notification: {e}')

            return True
        except Exception as e:
            self.logger.error(f'CEO Briefing generation failed: {e}')
            return False

    def run_daily_summary(self) -> bool:
        """Generate daily activity summary."""
        try:
            from audit_logger import AuditLogger
            audit = AuditLogger(str(self.vault_path))
            report = audit.generate_audit_report(
                start_date=datetime.now() - timedelta(days=1),
                end_date=datetime.now()
            )

            # Save to Briefings folder
            summary_path = self.vault_path / 'Briefings' / f'{datetime.now().strftime("%Y-%m-%d")}_Daily_Summary.md'
            summary_path.parent.mkdir(parents=True, exist_ok=True)
            summary_path.write_text(report, encoding='utf-8')

            self.logger.info(f'Daily summary generated: {summary_path}')
            return True
        except Exception as e:
            self.logger.error(f'Daily summary failed: {e}')
            return False

    def run_subscription_audit(self) -> bool:
        """Run monthly subscription audit."""
        try:
            # Create audit task file for Ralph Wiggum
            task_file = self.vault_path / 'Tasks' / 'Pending' / f'AUDIT_subscriptions_{datetime.now().strftime("%Y%m")}.json'
            task_file.parent.mkdir(parents=True, exist_ok=True)

            import json
            task = {
                'id': f'AUDIT_{datetime.now().strftime("%Y%m%d_%H%M%S")}',
                'title': 'Monthly Subscription Audit',
                'description': 'Review all active subscriptions and identify cost optimization opportunities',
                'source': 'scheduled',
                'priority': 'normal',
                'status': 'pending',
                'context': {
                    'audit_type': 'subscription',
                    'period': datetime.now().strftime('%Y-%m')
                }
            }
            task_file.write_text(json.dumps(task, indent=2))

            self.logger.info(f'Subscription audit task created: {task_file}')
            return True
        except Exception as e:
            self.logger.error(f'Subscription audit task creation failed: {e}')
            return False


class DynamicOrchestrator:
    """
    Main orchestrator that manages all AI Employee components.

    Per Hackathon Document:
    - Acts as the "Automation Glue" (master Python Orchestrator.py)
    - Handles timing and folder watching
    - Manages all watchers and scheduled tasks
    - Implements "always-on" behavior for Digital FTE
    """

    def __init__(self, vault_path: str = None):
        """Initialize the orchestrator."""
        self.vault_path = Path(vault_path) if vault_path else VAULT_DIR
        self.logs_dir = self.vault_path / 'Logs'
        self.logs_dir.mkdir(parents=True, exist_ok=True)

        # Components
        self.approval_processor = ApprovalProcessor(str(self.vault_path))
        self.notification_hub = NotificationHub(str(self.vault_path))
        self.notification_service = ApprovalNotificationService(str(self.vault_path))
        self.action_executor = ActionExecutor(str(self.vault_path))

        # Scheduled task runner (Gold Tier)
        self.scheduler = ScheduledTaskRunner(str(self.vault_path))

        # Watcher processes
        self.watcher_threads: Dict[str, threading.Thread] = {}
        self.watcher_instances: Dict[str, object] = {}

        # State
        self.is_running = False
        self.webhook_process = None
        self.start_time = None
        self.execution_mode = EXECUTION_MODE
        self.dry_run = DRY_RUN

        # Shutdown handling
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        logger.info(f'Orchestrator initialized - Mode: {self.execution_mode}, DryRun: {self.dry_run}')

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals."""
        print("\n\nReceived shutdown signal...")
        self.stop()

    def _load_watcher(self, name: str, config: Dict):
        """Dynamically load and instantiate a watcher."""
        watcher_type = config.get('type', 'class')

        try:
            module = __import__(config['module'])

            if watcher_type == 'script':
                return ScriptWatcher(name, config['module'])
            else:
                watcher_class = getattr(module, config['class'])
                args = config.get('args', {})
                instance = watcher_class(str(self.vault_path), **args)
                return instance

        except ImportError as e:
            print(f"  Warning: Could not import {config['module']}: {e}")
            return None
        except AttributeError as e:
            print(f"  Warning: Class {config.get('class', 'unknown')} not found: {e}")
            return None
        except Exception as e:
            print(f"  Warning: Failed to create {name} watcher: {e}")
            return None

    def _run_watcher(self, name: str, instance):
        """Run a watcher in a thread."""
        try:
            print(f"  Starting {name} watcher...")
            instance.run()
        except Exception as e:
            print(f"  {name} watcher error: {e}")
            self._log_event('watcher_error', name, str(e))

    def _run_notification_service(self):
        """Run the notification service in a thread."""
        try:
            while self.is_running:
                new_items = self.notification_service.check_and_notify()
                if new_items:
                    self._log_event('notifications_sent', 'notification_service',
                                   f'{len(new_items)} items')
                time.sleep(10)
        except Exception as e:
            print(f"Notification service error: {e}")

    def _run_approval_executor(self):
        """Run the approval executor in a thread."""
        try:
            while self.is_running:
                results = self.action_executor.process_approved_items()
                for result in results:
                    self._log_event('action_executed', result['type'],
                                   result.get('message', ''))
                time.sleep(5)
        except Exception as e:
            print(f"Approval executor error: {e}")

    def _run_webhook_server(self):
        """Run the webhook server in a subprocess."""
        try:
            webhook_script = Path(__file__).parent / 'whatsapp_webhook_server.py'
            port = os.getenv('WEBHOOK_PORT', '5000')

            self.webhook_process = subprocess.Popen(
                [sys.executable, str(webhook_script), '--port', port],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT
            )

            print(f"  Webhook server started on port {port}")

        except Exception as e:
            print(f"  Failed to start webhook server: {e}")

    def _log_event(self, event_type: str, source: str, details: str = ''):
        """Log an orchestrator event."""
        log_file = self.logs_dir / f'orchestrator_{datetime.now().strftime("%Y-%m-%d")}.json'

        entry = {
            'timestamp': datetime.now().isoformat(),
            'event': event_type,
            'source': source,
            'details': details
        }

        try:
            logs = []
            if log_file.exists():
                logs = json.loads(log_file.read_text())
            logs.append(entry)
            log_file.write_text(json.dumps(logs, indent=2))
        except:
            pass

    def _update_status(self):
        """Update the status file."""
        status = {
            'running': self.is_running,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'uptime_seconds': (datetime.now() - self.start_time).total_seconds() if self.start_time else 0,
            'watchers': {
                name: {
                    'running': thread.is_alive() if thread else False
                }
                for name, thread in self.watcher_threads.items()
            },
            'webhook_server': self.webhook_process.poll() is None if self.webhook_process else False,
            'pending_approvals': len(self.approval_processor.get_pending_approvals()),
            'last_update': datetime.now().isoformat()
        }

        try:
            STATUS_FILE.write_text(json.dumps(status, indent=2))
        except:
            pass

    def start(self, enable_webhook: bool = True, enable_watchers: bool = True):
        """
        Start the orchestrator and all components.

        Args:
            enable_webhook: Whether to start the webhook server
            enable_watchers: Whether to start watcher threads
        """
        print("=" * 60)
        print("Dynamic Orchestrator - AI Employee System")
        print("=" * 60)
        print(f"Vault: {self.vault_path}")
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)

        self.is_running = True
        self.start_time = datetime.now()

        # Start watchers
        if enable_watchers:
            print("\nStarting watchers...")
            for name, config in WATCHERS.items():
                if not config.get('enabled', True):
                    print(f"  {name}: disabled")
                    continue

                instance = self._load_watcher(name, config)
                if instance:
                    self.watcher_instances[name] = instance
                    thread = threading.Thread(
                        target=self._run_watcher,
                        args=(name, instance),
                        daemon=True
                    )
                    thread.start()
                    self.watcher_threads[name] = thread
                    print(f"  {name}: started")

        # Start notification service
        print("\nStarting notification service...")
        notification_thread = threading.Thread(
            target=self._run_notification_service,
            daemon=True
        )
        notification_thread.start()
        self.watcher_threads['notification_service'] = notification_thread
        print("  notification_service: started")

        # Start approval executor
        print("\nStarting approval executor...")
        executor_thread = threading.Thread(
            target=self._run_approval_executor,
            daemon=True
        )
        executor_thread.start()
        self.watcher_threads['approval_executor'] = executor_thread
        print("  approval_executor: started")

        # Start webhook server
        if enable_webhook:
            print("\nStarting webhook server...")
            self._run_webhook_server()

        # Start scheduled task runner (Gold Tier: CEO Briefing etc.)
        print("\nStarting scheduled task runner...")
        scheduler_thread = threading.Thread(
            target=self._run_scheduler,
            daemon=True
        )
        scheduler_thread.start()
        self.watcher_threads['scheduler'] = scheduler_thread
        print("  scheduler: started")
        print(f"    - CEO Briefing: Sunday {CEO_BRIEFING_HOUR}:{CEO_BRIEFING_MINUTE:02d}")
        print("    - Daily Summary: 08:00")
        print("    - Subscription Audit: 1st of month")

        # Log start
        self._log_event('orchestrator_start', 'orchestrator',
                       f'Started with {len(self.watcher_threads)} components')

        # Send startup notification
        try:
            self.notification_hub.send_test_notification()
        except:
            pass

        print("\n" + "=" * 60)
        print("AI Employee is now running!")
        print("=" * 60)
        print(f"\nExecution Mode: {self.execution_mode}")
        print(f"Dry Run: {self.dry_run}")
        print("\nWhatsApp Commands:")
        print("  - Send 'list' to see pending approvals")
        print("  - Send 'approve <code>' to approve")
        print("  - Send 'reject <code>' to reject")
        print("  - Send 'status' for system status")
        print("  - Send 'briefing' to generate CEO briefing now")
        print("  - Send 'help' for all commands")
        print("\nPress Ctrl+C to stop")
        print("=" * 60)

        # Main loop
        try:
            while self.is_running:
                self._update_status()
                self._check_component_health()
                time.sleep(30)
        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

    def _run_scheduler(self):
        """
        Run scheduled tasks.
        Per hackathon doc: Sunday night CEO Briefing, daily summaries.
        """
        logger.info('Scheduler started')

        while self.is_running:
            try:
                for task_name, task_config in SCHEDULED_TASKS.items():
                    if not task_config.get('enabled', True):
                        continue

                    if self.scheduler.should_run(task_name, task_config):
                        logger.info(f'Running scheduled task: {task_name}')

                        if task_name == 'ceo_briefing':
                            success = self.scheduler.run_ceo_briefing()
                        elif task_name == 'daily_summary':
                            success = self.scheduler.run_daily_summary()
                        elif task_name == 'subscription_audit':
                            success = self.scheduler.run_subscription_audit()
                        else:
                            success = False

                        if success:
                            self.scheduler.mark_run(task_name)
                            self._log_event('scheduled_task', task_name, 'completed')
                        else:
                            self._log_event('scheduled_task_failed', task_name, 'failed')

                # Check every minute
                time.sleep(60)

            except Exception as e:
                logger.error(f'Scheduler error: {e}')
                time.sleep(60)

    def trigger_ceo_briefing(self) -> Dict:
        """Manually trigger CEO Briefing generation."""
        logger.info('Manual CEO Briefing triggered')
        success = self.scheduler.run_ceo_briefing()
        return {
            'success': success,
            'message': 'CEO Briefing generated' if success else 'Generation failed'
        }

    def _check_component_health(self):
        """Check health of all components and restart if needed."""
        for name, thread in self.watcher_threads.items():
            if not thread.is_alive() and name in self.watcher_instances:
                print(f"\nRestarting {name}...")
                instance = self.watcher_instances[name]

                new_thread = threading.Thread(
                    target=self._run_watcher,
                    args=(name, instance),
                    daemon=True
                )
                new_thread.start()
                self.watcher_threads[name] = new_thread

                self._log_event('watcher_restart', name, 'Auto-restarted')

        # Check webhook server
        if self.webhook_process and self.webhook_process.poll() is not None:
            print("\nRestarting webhook server...")
            self._run_webhook_server()
            self._log_event('webhook_restart', 'webhook_server', 'Auto-restarted')

    def stop(self):
        """Stop all components gracefully."""
        print("\nStopping AI Employee...")
        self.is_running = False

        # Stop watchers
        for name, instance in self.watcher_instances.items():
            try:
                if hasattr(instance, 'stop'):
                    instance.stop()
            except:
                pass

        # Stop webhook server
        if self.webhook_process:
            try:
                self.webhook_process.terminate()
                self.webhook_process.wait(timeout=5)
            except:
                self.webhook_process.kill()

        # Update status
        self._update_status()
        self._log_event('orchestrator_stop', 'orchestrator', 'Graceful shutdown')

        print("AI Employee stopped.")

    def get_status(self) -> Dict:
        """Get current orchestrator status."""
        return {
            'running': self.is_running,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'watchers': {
                name: thread.is_alive() if thread else False
                for name, thread in self.watcher_threads.items()
            },
            'pending_approvals': len(self.approval_processor.get_pending_approvals()),
            'webhook_running': self.webhook_process.poll() is None if self.webhook_process else False
        }


def run_minimal():
    """Run minimal orchestrator (notification + approval only)."""
    print("=" * 60)
    print("Minimal Mode - Notifications + Approvals Only")
    print("=" * 60)

    vault_path = str(VAULT_DIR)
    notification_service = ApprovalNotificationService(vault_path)
    action_executor = ActionExecutor(vault_path)

    print("Running notification service and approval executor...")
    print("Press Ctrl+C to stop\n")

    try:
        while True:
            # Check for new pending items
            new_items = notification_service.check_and_notify()
            if new_items:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Notified: {len(new_items)} items")

            # Process approved items
            results = action_executor.process_approved_items()
            for result in results:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Executed: {result['type']}")

            time.sleep(5)

    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Dynamic Orchestrator')
    parser.add_argument('--vault', default=str(VAULT_DIR), help='Vault path')
    parser.add_argument('--no-webhook', action='store_true', help='Disable webhook server')
    parser.add_argument('--no-watchers', action='store_true', help='Disable watchers')
    parser.add_argument('--minimal', action='store_true', help='Run minimal mode')
    parser.add_argument('--status', action='store_true', help='Show status and exit')

    args = parser.parse_args()

    if args.status:
        if STATUS_FILE.exists():
            status = json.loads(STATUS_FILE.read_text())
            print(json.dumps(status, indent=2))
        else:
            print("Orchestrator not running or status file not found")
        sys.exit(0)

    if args.minimal:
        run_minimal()
    else:
        orchestrator = DynamicOrchestrator(args.vault)
        orchestrator.start(
            enable_webhook=not args.no_webhook,
            enable_watchers=not args.no_watchers
        )

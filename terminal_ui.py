"""
AI Employee Terminal UI
-----------------------
Rich terminal interface for monitoring and controlling the AI Employee system.
Provides real-time status, task management, and approval workflows in the terminal.

Gold Tier Feature: Interactive UI (Terminal)
"""

import os
import sys
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Optional

try:
    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.layout import Layout
    from rich.live import Live
    from rich.text import Text
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from rich import box
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False
    print("Please install 'rich' library: pip install rich")

# Configuration
VAULT_PATH = Path(os.getenv('VAULT_PATH', './AI_Employee_Vault'))

console = Console()


def get_stats() -> dict:
    """Get current system statistics."""
    stats = {
        'tasks_completed': 0,
        'pending_approval': 0,
        'needs_action': 0,
        'emails_processed': 0,
        'social_posts': 0
    }

    # Count completed tasks
    done_folder = VAULT_PATH / 'Done'
    if done_folder.exists():
        today = datetime.now().date()
        for f in done_folder.glob('*.md'):
            try:
                if datetime.fromtimestamp(f.stat().st_mtime).date() == today:
                    stats['tasks_completed'] += 1
                    if 'EMAIL' in f.name:
                        stats['emails_processed'] += 1
                    if 'SOCIAL' in f.name or 'LINKEDIN' in f.name:
                        stats['social_posts'] += 1
            except:
                pass

    # Count pending items
    pending_folder = VAULT_PATH / 'Pending_Approval'
    if pending_folder.exists():
        stats['pending_approval'] = len(list(pending_folder.glob('*.md')))

    needs_action_folder = VAULT_PATH / 'Needs_Action'
    if needs_action_folder.exists():
        stats['needs_action'] = len(list(needs_action_folder.glob('*.md')))

    return stats


def get_watcher_status() -> list:
    """Get watcher status from status file."""
    status_file = VAULT_PATH / '.watchdog_status.json'
    watchers = []

    if status_file.exists():
        try:
            status = json.loads(status_file.read_text())
            for name, data in status.get('processes', {}).items():
                watchers.append({
                    'name': name,
                    'running': data.get('is_running', False),
                    'pid': data.get('pid'),
                    'restarts': data.get('restart_count', 0)
                })
        except:
            pass

    if not watchers:
        watchers = [
            {'name': 'gmail_watcher', 'running': False, 'pid': None, 'restarts': 0},
            {'name': 'linkedin_watcher', 'running': False, 'pid': None, 'restarts': 0},
            {'name': 'filesystem_watcher', 'running': False, 'pid': None, 'restarts': 0},
            {'name': 'xero_watcher', 'running': False, 'pid': None, 'restarts': 0},
            {'name': 'social_media_watcher', 'running': False, 'pid': None, 'restarts': 0},
        ]

    return watchers


def get_pending_items() -> list:
    """Get list of pending approval items."""
    items = []
    pending_folder = VAULT_PATH / 'Pending_Approval'

    if pending_folder.exists():
        for f in sorted(pending_folder.glob('*.md'), key=lambda x: x.stat().st_mtime, reverse=True)[:10]:
            try:
                content = f.read_text(encoding='utf-8')
                priority = 'normal'
                if 'priority: high' in content.lower():
                    priority = 'high'
                elif 'priority: low' in content.lower():
                    priority = 'low'

                items.append({
                    'name': f.stem[:40],
                    'priority': priority,
                    'created': datetime.fromtimestamp(f.stat().st_mtime).strftime('%H:%M')
                })
            except:
                pass

    return items


def get_recent_activity() -> list:
    """Get recent activity from dashboard."""
    activities = []
    dashboard_path = VAULT_PATH / 'Dashboard.md'

    if dashboard_path.exists():
        try:
            content = dashboard_path.read_text(encoding='utf-8')
            if '## Recent Activity' in content:
                section = content.split('## Recent Activity')[1]
                if '##' in section:
                    section = section.split('##')[0]

                for line in section.split('\n')[:10]:
                    if line.strip().startswith('- ['):
                        try:
                            time_part = line.split(']')[0].replace('- [', '').split(' ')[-1]
                            message = line.split(']')[1].strip()[:50]
                            activities.append({'time': time_part, 'message': message})
                        except:
                            pass
        except:
            pass

    return activities


def create_header() -> Panel:
    """Create header panel."""
    title = Text()
    title.append("AI Employee", style="bold cyan")
    title.append(" Dashboard", style="white")
    title.append(" | ", style="dim")
    title.append(datetime.now().strftime("%Y-%m-%d %H:%M:%S"), style="green")

    return Panel(title, box=box.DOUBLE, style="cyan")


def create_stats_table() -> Table:
    """Create statistics table."""
    stats = get_stats()

    table = Table(title="Today's Statistics", box=box.ROUNDED, style="cyan")
    table.add_column("Metric", style="white")
    table.add_column("Value", style="bold green", justify="right")

    table.add_row("Tasks Completed", str(stats['tasks_completed']))
    table.add_row("Pending Approval", str(stats['pending_approval']))
    table.add_row("Needs Action", str(stats['needs_action']))
    table.add_row("Emails Processed", str(stats['emails_processed']))
    table.add_row("Social Posts", str(stats['social_posts']))

    return table


def create_watchers_table() -> Table:
    """Create watchers status table."""
    watchers = get_watcher_status()

    table = Table(title="Watcher Status", box=box.ROUNDED, style="cyan")
    table.add_column("Watcher", style="white")
    table.add_column("Status", justify="center")
    table.add_column("PID", justify="right")
    table.add_column("Restarts", justify="right")

    for w in watchers:
        status = "[green]Running[/green]" if w['running'] else "[red]Stopped[/red]"
        pid = str(w['pid']) if w['pid'] else "-"
        table.add_row(
            w['name'].replace('_', ' ').title(),
            status,
            pid,
            str(w['restarts'])
        )

    return table


def create_pending_table() -> Table:
    """Create pending approvals table."""
    items = get_pending_items()

    table = Table(title="Pending Approvals", box=box.ROUNDED, style="cyan")
    table.add_column("#", style="dim", width=3)
    table.add_column("Item", style="white")
    table.add_column("Priority", justify="center")
    table.add_column("Time", justify="right")

    for i, item in enumerate(items, 1):
        priority_style = {
            'high': '[red]HIGH[/red]',
            'normal': '[yellow]NORMAL[/yellow]',
            'low': '[green]LOW[/green]'
        }
        table.add_row(
            str(i),
            item['name'],
            priority_style.get(item['priority'], item['priority']),
            item['created']
        )

    if not items:
        table.add_row("-", "No pending items", "-", "-")

    return table


def create_activity_table() -> Table:
    """Create recent activity table."""
    activities = get_recent_activity()

    table = Table(title="Recent Activity", box=box.ROUNDED, style="cyan")
    table.add_column("Time", style="dim", width=8)
    table.add_column("Activity", style="white")

    for act in activities:
        table.add_row(act['time'], act['message'])

    if not activities:
        table.add_row("-", "No recent activity")

    return table


def show_dashboard():
    """Display the main dashboard."""
    if not RICH_AVAILABLE:
        print("Rich library not available. Please install it: pip install rich")
        return

    console.clear()
    console.print(create_header())
    console.print()

    # Create layout
    from rich.columns import Columns

    # Top row: Stats and Watchers
    top_row = Columns([create_stats_table(), create_watchers_table()], equal=True)
    console.print(top_row)
    console.print()

    # Bottom row: Pending and Activity
    bottom_row = Columns([create_pending_table(), create_activity_table()], equal=True)
    console.print(bottom_row)

    console.print()
    console.print("[dim]Press Ctrl+C to exit | Commands: approve <#>, reject <#>, refresh[/dim]")


def approve_item(index: int) -> bool:
    """Approve a pending item by index."""
    pending_folder = VAULT_PATH / 'Pending_Approval'
    approved_folder = VAULT_PATH / 'Approved'
    approved_folder.mkdir(exist_ok=True)

    items = sorted(pending_folder.glob('*.md'), key=lambda x: x.stat().st_mtime, reverse=True)

    if 1 <= index <= len(items):
        source = items[index - 1]
        dest = approved_folder / source.name
        source.rename(dest)
        console.print(f"[green]Approved: {source.stem}[/green]")
        return True

    console.print(f"[red]Invalid item number: {index}[/red]")
    return False


def reject_item(index: int) -> bool:
    """Reject a pending item by index."""
    pending_folder = VAULT_PATH / 'Pending_Approval'
    rejected_folder = VAULT_PATH / 'Rejected'
    rejected_folder.mkdir(exist_ok=True)

    items = sorted(pending_folder.glob('*.md'), key=lambda x: x.stat().st_mtime, reverse=True)

    if 1 <= index <= len(items):
        source = items[index - 1]
        dest = rejected_folder / source.name
        source.rename(dest)
        console.print(f"[yellow]Rejected: {source.stem}[/yellow]")
        return True

    console.print(f"[red]Invalid item number: {index}[/red]")
    return False


def run_live_dashboard():
    """Run a live-updating dashboard."""
    if not RICH_AVAILABLE:
        print("Rich library not available")
        return

    def generate_display():
        layout = Layout()

        layout.split_column(
            Layout(name="header", size=3),
            Layout(name="main"),
            Layout(name="footer", size=3)
        )

        layout["main"].split_row(
            Layout(name="left"),
            Layout(name="right")
        )

        layout["left"].split_column(
            Layout(name="stats"),
            Layout(name="pending")
        )

        layout["right"].split_column(
            Layout(name="watchers"),
            Layout(name="activity")
        )

        layout["header"].update(create_header())
        layout["stats"].update(create_stats_table())
        layout["watchers"].update(create_watchers_table())
        layout["pending"].update(create_pending_table())
        layout["activity"].update(create_activity_table())

        footer = Text()
        footer.append("Press ", style="dim")
        footer.append("Ctrl+C", style="bold yellow")
        footer.append(" to exit | Updates every 5 seconds", style="dim")
        layout["footer"].update(Panel(footer))

        return layout

    try:
        with Live(generate_display(), refresh_per_second=0.2, screen=True) as live:
            while True:
                time.sleep(5)
                live.update(generate_display())
    except KeyboardInterrupt:
        console.print("\n[yellow]Dashboard closed[/yellow]")


def interactive_mode():
    """Run interactive command mode."""
    console.print("[bold cyan]AI Employee Terminal UI[/bold cyan]")
    console.print("[dim]Commands: show, approve <#>, reject <#>, live, quit[/dim]\n")

    while True:
        try:
            cmd = console.input("[bold cyan]> [/bold cyan]").strip().lower()

            if not cmd:
                continue
            elif cmd == 'quit' or cmd == 'exit' or cmd == 'q':
                break
            elif cmd == 'show' or cmd == 'refresh' or cmd == 's':
                show_dashboard()
            elif cmd == 'live' or cmd == 'l':
                run_live_dashboard()
            elif cmd.startswith('approve ') or cmd.startswith('a '):
                try:
                    num = int(cmd.split()[1])
                    approve_item(num)
                except (ValueError, IndexError):
                    console.print("[red]Usage: approve <number>[/red]")
            elif cmd.startswith('reject ') or cmd.startswith('r '):
                try:
                    num = int(cmd.split()[1])
                    reject_item(num)
                except (ValueError, IndexError):
                    console.print("[red]Usage: reject <number>[/red]")
            elif cmd == 'help' or cmd == 'h':
                console.print("""
[bold]Available Commands:[/bold]
  show, s          Show dashboard
  live, l          Live updating dashboard
  approve <#>, a   Approve pending item by number
  reject <#>, r    Reject pending item by number
  quit, q          Exit
  help, h          Show this help
                """)
            else:
                console.print(f"[red]Unknown command: {cmd}[/red]")

        except KeyboardInterrupt:
            console.print()
            break
        except EOFError:
            break

    console.print("[yellow]Goodbye![/yellow]")


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='AI Employee Terminal UI')
    parser.add_argument('--vault', default='./AI_Employee_Vault', help='Path to vault')
    parser.add_argument('--live', action='store_true', help='Start in live mode')
    parser.add_argument('--once', action='store_true', help='Show dashboard once and exit')

    args = parser.parse_args()
    VAULT_PATH = Path(args.vault)

    if args.live:
        run_live_dashboard()
    elif args.once:
        show_dashboard()
    else:
        interactive_mode()

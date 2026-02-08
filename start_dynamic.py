#!/usr/bin/env python3
"""
Start Dynamic AI Employee System
---------------------------------
Main entry point to start the AI Employee with WhatsApp-based
approval workflow. This script ensures all dependencies are available
and starts the dynamic orchestrator.

Usage:
    python start_dynamic.py                    # Full system
    python start_dynamic.py --minimal          # Notifications + approvals only
    python start_dynamic.py --webhook-only     # Just webhook server
    python start_dynamic.py --status           # Show status
"""

import os
import sys
import argparse
from pathlib import Path

# Ensure we're in the right directory
os.chdir(Path(__file__).parent)

# Check Python version
if sys.version_info < (3, 10):
    print("ERROR: Python 3.10 or higher is required")
    print(f"Current version: {sys.version}")
    sys.exit(1)


def check_dependencies():
    """Check if required dependencies are installed."""
    missing = []

    # Core dependencies
    try:
        import dotenv
    except ImportError:
        missing.append('python-dotenv')

    try:
        from flask import Flask
    except ImportError:
        missing.append('flask')

    try:
        from twilio.rest import Client
    except ImportError:
        missing.append('twilio')

    try:
        from google.oauth2.credentials import Credentials
    except ImportError:
        missing.append('google-auth-oauthlib google-api-python-client')

    if missing:
        print("Missing dependencies:")
        for dep in missing:
            print(f"  - {dep}")
        print("\nInstall with:")
        print("  pip install -r requirements.txt")
        return False

    return True


def check_env_variables():
    """Check if required environment variables are set."""
    from dotenv import load_dotenv
    load_dotenv()

    warnings = []

    # Twilio (required for WhatsApp)
    if not os.getenv('TWILIO_ACCOUNT_SID'):
        warnings.append('TWILIO_ACCOUNT_SID not set - WhatsApp notifications disabled')
    if not os.getenv('TWILIO_AUTH_TOKEN'):
        warnings.append('TWILIO_AUTH_TOKEN not set - WhatsApp notifications disabled')
    if not os.getenv('WHATSAPP_TO'):
        warnings.append('WHATSAPP_TO not set - No recipient for notifications')

    # Gmail (optional but recommended)
    if not Path('credentials.json').exists():
        warnings.append('Gmail credentials.json not found - Gmail features disabled')

    if warnings:
        print("\nConfiguration warnings:")
        for w in warnings:
            print(f"  - {w}")
        print()

    return True  # Warnings don't prevent startup


def print_banner():
    """Print startup banner."""
    banner = """
================================================================================
     _    ___   _____                 _
    / \\  |_ _| | ____|_ __ ___  _ __ | | ___  _   _  ___  ___
   / _ \\  | |  |  _| | '_ ` _ \\| '_ \\| |/ _ \\| | | |/ _ \\/ _ \\
  / ___ \\ | |  | |___| | | | | | |_) | | (_) | |_| |  __/  __/
 /_/   \\_\\___| |_____|_| |_| |_| .__/|_|\\___/ \\__, |\\___|\\___|
                               |_|            |___/

              Dynamic WhatsApp Approval System
================================================================================
"""
    print(banner)


def main():
    parser = argparse.ArgumentParser(
        description='Start the AI Employee Dynamic System'
    )
    parser.add_argument(
        '--minimal', action='store_true',
        help='Run minimal mode (notifications + approvals only)'
    )
    parser.add_argument(
        '--webhook-only', action='store_true',
        help='Run only the webhook server'
    )
    parser.add_argument(
        '--no-webhook', action='store_true',
        help='Run without webhook server'
    )
    parser.add_argument(
        '--no-watchers', action='store_true',
        help='Run without watchers'
    )
    parser.add_argument(
        '--status', action='store_true',
        help='Show system status and exit'
    )
    parser.add_argument(
        '--test-notification', action='store_true',
        help='Send a test WhatsApp notification'
    )
    parser.add_argument(
        '--port', type=int, default=5000,
        help='Webhook server port (default: 5000)'
    )
    parser.add_argument(
        '--vault', type=str, default='./AI_Employee_Vault',
        help='Path to vault directory'
    )

    args = parser.parse_args()

    print_banner()

    # Check dependencies
    if not check_dependencies():
        sys.exit(1)

    # Check environment
    check_env_variables()

    # Handle different modes
    if args.status:
        from dynamic_orchestrator import STATUS_FILE
        import json
        if STATUS_FILE.exists():
            status = json.loads(STATUS_FILE.read_text())
            print("System Status:")
            print(json.dumps(status, indent=2))
        else:
            print("Orchestrator not running or status file not found")
        return

    if args.test_notification:
        from notification_hub import NotificationHub
        hub = NotificationHub(args.vault)
        print("Sending test notification...")
        result = hub.send_test_notification()
        print(f"Result: {'Success' if result else 'Failed'}")
        return

    if args.webhook_only:
        os.environ['WEBHOOK_PORT'] = str(args.port)
        from whatsapp_webhook_server import run_server
        run_server(port=args.port)
        return

    if args.minimal:
        from dynamic_orchestrator import run_minimal
        run_minimal()
        return

    # Full system
    from dynamic_orchestrator import DynamicOrchestrator

    orchestrator = DynamicOrchestrator(args.vault)
    orchestrator.start(
        enable_webhook=not args.no_webhook,
        enable_watchers=not args.no_watchers
    )


if __name__ == '__main__':
    main()

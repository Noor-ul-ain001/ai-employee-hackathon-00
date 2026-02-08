#!/usr/bin/env python3
"""
AI Employee - Main Startup Script
=================================
This is the main entry point for running the AI Employee system.
It provides an interactive menu to start different components.

Usage:
    python start_ai_employee.py          # Interactive menu
    python start_ai_employee.py --full   # Start full system
    python start_ai_employee.py --test   # Run system test
"""

import os
import sys
import time
import subprocess
from pathlib import Path
from datetime import datetime

# Add current directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Try to load environment
try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / '.env')
except ImportError:
    print("Note: python-dotenv not installed. Using system environment.")

# Configuration
PROJECT_DIR = Path(__file__).parent
VAULT_DIR = PROJECT_DIR / "AI_Employee_Vault"
PYTHON = sys.executable


def print_banner():
    """Print welcome banner."""
    print()
    print("=" * 60)
    print("     AI EMPLOYEE - Personal AI Assistant System")
    print("=" * 60)
    print(f"  Project: {PROJECT_DIR}")
    print(f"  Vault:   {VAULT_DIR}")
    print(f"  Python:  {PYTHON}")
    print(f"  Time:    {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)
    print()


def check_dependencies():
    """Check if required packages are installed."""
    print("Checking dependencies...")

    required = [
        ('python-dotenv', 'dotenv'),
        ('google-api-python-client', 'googleapiclient'),
        ('watchdog', 'watchdog'),
        ('requests', 'requests'),
        ('flask', 'flask'),
    ]

    missing = []
    for package, import_name in required:
        try:
            __import__(import_name)
            print(f"  [OK] {package}")
        except ImportError:
            print(f"  [MISSING] {package}")
            missing.append(package)

    if missing:
        print(f"\nMissing packages: {', '.join(missing)}")
        print("Install with: pip install " + " ".join(missing))
        return False

    print("\nAll dependencies OK!")
    return True


def check_configuration():
    """Check if configuration files exist."""
    print("\nChecking configuration...")

    checks = [
        ('.env', 'Environment configuration'),
        ('credentials.json', 'Gmail API credentials'),
        ('AI_Employee_Vault/Dashboard.md', 'Vault Dashboard'),
        ('AI_Employee_Vault/Company_Handbook.md', 'Company Handbook'),
    ]

    all_ok = True
    for file, desc in checks:
        path = PROJECT_DIR / file
        if path.exists():
            print(f"  [OK] {desc}")
        else:
            print(f"  [MISSING] {desc} ({file})")
            all_ok = False

    return all_ok


def ensure_folders():
    """Ensure all required folders exist."""
    folders = [
        'Needs_Action',
        'Pending_Approval',
        'Approved',
        'Rejected',
        'Done',
        'Failed',
        'Logs',
        'Briefings',
        'Tasks/Pending',
        'Tasks/In_Progress',
        'Dropped_Files',
    ]

    for folder in folders:
        path = VAULT_DIR / folder
        path.mkdir(parents=True, exist_ok=True)

    print("Vault folders verified.")


def run_test():
    """Run system tests."""
    print("\n" + "=" * 60)
    print("Running System Tests")
    print("=" * 60)

    # Test 1: Vault structure
    print("\n1. Testing vault structure...")
    ensure_folders()
    print("   [OK] Vault structure verified")

    # Test 2: WhatsApp
    print("\n2. Testing WhatsApp sender...")
    try:
        from whatsapp_sender import WhatsAppSender
        sender = WhatsAppSender()
        print(f"   API: {sender.api}")
        result = sender.send_test()
        if result:
            print("   [OK] WhatsApp test sent!")
        else:
            print(f"   [INFO] WhatsApp not configured: {sender.last_error}")
    except Exception as e:
        print(f"   [SKIP] WhatsApp test: {e}")

    # Test 3: Gmail
    print("\n3. Testing Gmail connection...")
    try:
        from gmail_watcher import authenticate_gmail
        creds = authenticate_gmail()
        if creds:
            print("   [OK] Gmail authenticated")
        else:
            print("   [INFO] Gmail not configured")
    except Exception as e:
        print(f"   [SKIP] Gmail test: {e}")

    # Test 4: Approval processor
    print("\n4. Testing approval processor...")
    try:
        from approval_processor import ApprovalProcessor
        processor = ApprovalProcessor(str(VAULT_DIR))
        pending = processor.get_pending_approvals()
        print(f"   [OK] {len(pending)} pending approvals found")
    except Exception as e:
        print(f"   [ERROR] Approval processor: {e}")

    print("\n" + "=" * 60)
    print("Test complete!")
    print("=" * 60)


def start_gmail_watcher():
    """Start Gmail watcher."""
    print("Starting Gmail Watcher...")
    script = PROJECT_DIR / 'gmail_watcher.py'
    subprocess.Popen([PYTHON, str(script)], cwd=str(PROJECT_DIR))
    print("Gmail Watcher started in background.")


def start_orchestrator():
    """Start the dynamic orchestrator (all components)."""
    print("\nStarting Dynamic Orchestrator...")
    print("This will start all watchers and services.\n")

    script = PROJECT_DIR / 'dynamic_orchestrator.py'

    try:
        # Run orchestrator in foreground
        subprocess.run([PYTHON, str(script)], cwd=str(PROJECT_DIR))
    except KeyboardInterrupt:
        print("\nOrchestrator stopped.")


def start_minimal():
    """Start minimal mode (notifications + approvals only)."""
    print("\nStarting Minimal Mode...")
    print("This runs notification service and approval executor only.\n")

    script = PROJECT_DIR / 'dynamic_orchestrator.py'
    subprocess.run([PYTHON, str(script), '--minimal'], cwd=str(PROJECT_DIR))


def start_web_dashboard():
    """Start the web dashboard."""
    print("\nStarting Web Dashboard...")

    dashboard_dir = PROJECT_DIR / 'ai-employee-dashboard'

    if dashboard_dir.exists():
        print(f"Dashboard directory: {dashboard_dir}")
        print("Run: npm run dev")
        print("Then open: http://localhost:3000")
    else:
        # Use simple Flask dashboard
        script = PROJECT_DIR / 'web_dashboard.py'
        if script.exists():
            subprocess.Popen([PYTHON, str(script)], cwd=str(PROJECT_DIR))
            print("Flask dashboard started at http://localhost:5000")
        else:
            print("No web dashboard found.")


def show_menu():
    """Show interactive menu."""
    while True:
        print("\n" + "-" * 40)
        print("AI Employee - Main Menu")
        print("-" * 40)
        print("1. Start Full System (Orchestrator)")
        print("2. Start Minimal Mode (Notifications only)")
        print("3. Start Gmail Watcher only")
        print("4. Start Web Dashboard")
        print("5. Run System Test")
        print("6. Check Dependencies")
        print("7. Check Configuration")
        print("8. Show WhatsApp Setup Instructions")
        print("9. Exit")
        print("-" * 40)

        try:
            choice = input("Enter choice (1-9): ").strip()
        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break

        if choice == '1':
            start_orchestrator()
        elif choice == '2':
            start_minimal()
        elif choice == '3':
            start_gmail_watcher()
            input("Press Enter to continue...")
        elif choice == '4':
            start_web_dashboard()
            input("Press Enter to continue...")
        elif choice == '5':
            run_test()
            input("Press Enter to continue...")
        elif choice == '6':
            check_dependencies()
            input("Press Enter to continue...")
        elif choice == '7':
            check_configuration()
            input("Press Enter to continue...")
        elif choice == '8':
            try:
                from whatsapp_sender import WhatsAppSender
                sender = WhatsAppSender()
                print(sender.get_setup_instructions())
            except:
                print("WhatsApp sender module not found.")
            input("Press Enter to continue...")
        elif choice == '9':
            print("\nGoodbye!")
            break
        else:
            print("Invalid choice. Please try again.")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='AI Employee Startup Script')
    parser.add_argument('--full', action='store_true',
                       help='Start full system (orchestrator)')
    parser.add_argument('--minimal', action='store_true',
                       help='Start minimal mode')
    parser.add_argument('--gmail', action='store_true',
                       help='Start Gmail watcher only')
    parser.add_argument('--test', action='store_true',
                       help='Run system tests')
    parser.add_argument('--check', action='store_true',
                       help='Check dependencies and configuration')
    parser.add_argument('--dashboard', action='store_true',
                       help='Start web dashboard')

    args = parser.parse_args()

    print_banner()
    ensure_folders()

    if args.full:
        start_orchestrator()
    elif args.minimal:
        start_minimal()
    elif args.gmail:
        start_gmail_watcher()
        print("Gmail watcher running. Press Ctrl+C to stop.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\nStopped.")
    elif args.test:
        run_test()
    elif args.check:
        check_dependencies()
        check_configuration()
    elif args.dashboard:
        start_web_dashboard()
    else:
        show_menu()


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""
AI Employee Orchestrator - Autonomous Email Processing

This script watches /Needs_Action and automatically triggers Claude Code
to process emails and draft responses. No manual intervention required.

Flow:
1. Watches /Needs_Action for new email files
2. Triggers Claude Code to read email and draft response
3. Claude saves response to /Pending_Approval
4. Sends WhatsApp notification
5. Moves processed email to /In_Progress
6. Human approves via dashboard (moves to /Approved)
7. Email Sender sends and moves to /Done
"""

import os
import sys
import time
import subprocess
import json
import requests
from pathlib import Path
from datetime import datetime
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / '.env')
except ImportError:
    pass

# Configuration
VAULT_PATH = Path(__file__).parent / "AI_Employee_Vault"
NEEDS_ACTION = VAULT_PATH / "Needs_Action"
IN_PROGRESS = VAULT_PATH / "In_Progress"
PENDING_APPROVAL = VAULT_PATH / "Pending_Approval"
DONE = VAULT_PATH / "Done"
LOGS_PATH = VAULT_PATH / "Logs"

# WhatsApp Configuration
ULTRAMSG_INSTANCE = os.getenv('ULTRAMSG_INSTANCE')
ULTRAMSG_TOKEN = os.getenv('ULTRAMSG_TOKEN')
ULTRAMSG_TO = os.getenv('ULTRAMSG_TO')

# Track processed files to avoid duplicates
processed_files = set()
processing_queue = []


def send_whatsapp(message: str) -> bool:
    """Send WhatsApp notification via UltraMsg"""
    if not all([ULTRAMSG_INSTANCE, ULTRAMSG_TOKEN, ULTRAMSG_TO]):
        log_activity("WARNING", "WhatsApp not configured")
        return False

    try:
        url = f"https://api.ultramsg.com/{ULTRAMSG_INSTANCE}/messages/chat"
        payload = {
            "token": ULTRAMSG_TOKEN,
            "to": ULTRAMSG_TO,
            "body": message
        }
        response = requests.post(url, data=payload)
        if response.status_code == 200:
            result = response.json()
            if result.get('sent') == 'true' or result.get('sent') == True:
                return True
        return False
    except Exception as e:
        log_activity("ERROR", f"WhatsApp send failed: {e}")
        return False

def log_activity(action: str, details: str):
    """Log activity to vault logs"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log_entry = f"[{timestamp}] {action}: {details}"
    print(log_entry)

    # Also write to log file
    log_file = LOGS_PATH / f"orchestrator_{datetime.now().strftime('%Y%m%d')}.log"
    LOGS_PATH.mkdir(parents=True, exist_ok=True)
    with open(log_file, 'a', encoding='utf-8') as f:
        f.write(log_entry + "\n")


def read_company_handbook():
    """Read company handbook for response guidelines"""
    handbook_path = VAULT_PATH / "Company_Handbook.md"
    if handbook_path.exists():
        return handbook_path.read_text(encoding='utf-8')
    return ""


def draft_response_with_claude(email_file: Path) -> bool:
    """
    Trigger Claude Code to read email and draft a response.
    Returns True if successful.
    """
    try:
        email_content = email_file.read_text(encoding='utf-8')

        # Extract email details from the file
        lines = email_content.split('\n')
        from_addr = ""
        subject = ""
        body_start = False
        body_lines = []

        for line in lines:
            if line.startswith("**From**:"):
                from_addr = line.replace("**From**:", "").strip()
            elif line.startswith("**Subject**:"):
                subject = line.replace("**Subject**:", "").strip()
            elif "## Email Body" in line:
                body_start = True
            elif body_start and line.startswith("```"):
                continue
            elif body_start:
                body_lines.append(line)

        email_body = "\n".join(body_lines).strip()

        # Extract email_id from frontmatter
        email_id = ""
        for line in lines:
            if line.startswith("email_id:"):
                email_id = line.replace("email_id:", "").strip()
                break

        # Create the prompt for Claude
        prompt = f"""You are an AI Employee assistant. Read this email and draft a professional response.

EMAIL DETAILS:
From: {from_addr}
Subject: {subject}
Body: {email_body}

INSTRUCTIONS:
1. Analyze the email content and intent
2. Draft a helpful, professional response
3. Keep the response concise but complete
4. Be friendly and professional

Create the response file at: {PENDING_APPROVAL}/RESPONSE_{email_file.stem}.md

Use this exact format:
---
email_id: {email_id}
reply_to: {from_addr}
original_subject: {subject}
created_at: {datetime.now().isoformat()}
status: pending_approval
---

# Email Response Draft

## To
{from_addr}

## Subject
Re: {subject if subject else 'Your Message'}

## Body
[Write your professional response here]

## Notes
[Brief note about the response]

---
To approve: Move this file to /Approved
"""

        log_activity("PROCESSING", f"Triggering Claude for: {email_file.name}")

        # Call Claude Code with the prompt
        result = subprocess.run(
            ["claude", "-p", prompt, "--no-input"],
            cwd=str(VAULT_PATH.parent),
            capture_output=True,
            text=True,
            timeout=120  # 2 minute timeout
        )

        if result.returncode == 0:
            log_activity("SUCCESS", f"Claude drafted response for: {email_file.name}")
            # Send WhatsApp notification
            notify_draft_ready(from_addr, subject)
            return True
        else:
            log_activity("ERROR", f"Claude failed: {result.stderr[:200]}")
            # Fallback: Create a simple response manually
            return create_fallback_response(email_file, from_addr, subject, email_body, email_id)

    except subprocess.TimeoutExpired:
        log_activity("TIMEOUT", f"Claude timed out for: {email_file.name}")
        return False
    except Exception as e:
        log_activity("ERROR", f"Failed to process {email_file.name}: {str(e)}")
        return False


def create_fallback_response(email_file: Path, from_addr: str, subject: str, body: str, email_id: str) -> bool:
    """Create a fallback response if Claude fails"""
    try:
        response_file = PENDING_APPROVAL / f"RESPONSE_{email_file.stem}.md"

        # Simple auto-response
        response_content = f"""---
email_id: {email_id}
reply_to: {from_addr}
original_subject: {subject}
created_at: {datetime.now().isoformat()}
status: pending_approval
auto_generated: true
---

# Email Response Draft

## To
{from_addr}

## Subject
Re: {subject if subject else 'Your Message'}

## Body
Hello,

Thank you for your email. I have received your message and will review it shortly.

If this is urgent, please let me know and I will prioritize your request.

Best regards,
AI Employee

## Notes
- Auto-generated response (Claude was unavailable)
- Original message: "{body[:100]}..."
- Please review and customize before approving

---
To approve: Move this file to /Approved
To reject: Delete this file or move to /Done
"""

        PENDING_APPROVAL.mkdir(parents=True, exist_ok=True)
        response_file.write_text(response_content, encoding='utf-8')
        log_activity("FALLBACK", f"Created fallback response: {response_file.name}")

        # Send WhatsApp notification
        notify_draft_ready(from_addr, subject)

        return True

    except Exception as e:
        log_activity("ERROR", f"Fallback failed: {str(e)}")
        return False


def notify_draft_ready(sender: str, subject: str):
    """Send WhatsApp notification that a draft is ready"""
    message = f"""📧 *New Email Draft Ready*

From: {sender}
Subject: {subject if subject else '(No Subject)'}

A response has been drafted and needs your approval.

*Actions:*
- Open Dashboard: http://localhost:3000/approvals
- Click Approve or Reject

Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"""

    if send_whatsapp(message):
        log_activity("NOTIFIED", "WhatsApp notification sent")
    else:
        log_activity("WARNING", "WhatsApp notification failed")


def process_email_file(file_path: Path):
    """Process a single email file"""
    if file_path.name in processed_files:
        return

    if not file_path.name.endswith('.md'):
        return

    if not ('EMAIL' in file_path.name.upper() or 'email' in file_path.read_text(encoding='utf-8').lower()):
        return

    log_activity("DETECTED", f"New email file: {file_path.name}")
    processed_files.add(file_path.name)

    # Draft response with Claude
    success = draft_response_with_claude(file_path)

    if success:
        # Move to In_Progress
        IN_PROGRESS.mkdir(parents=True, exist_ok=True)
        dest = IN_PROGRESS / file_path.name
        try:
            file_path.rename(dest)
            log_activity("MOVED", f"{file_path.name} -> In_Progress/")
        except Exception as e:
            log_activity("WARNING", f"Could not move file: {e}")

    # Update dashboard
    update_dashboard(file_path.name, success)


def update_dashboard(filename: str, success: bool):
    """Update Dashboard.md with activity"""
    dashboard_path = VAULT_PATH / "Dashboard.md"

    try:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        status = "Response drafted" if success else "Processing failed"

        if dashboard_path.exists():
            content = dashboard_path.read_text(encoding='utf-8')
        else:
            content = "# AI Employee Dashboard\n\n## Recent Activity\n"

        # Add activity entry
        activity_line = f"- [{timestamp}] {status}: {filename}\n"

        if "## Recent Activity" in content:
            content = content.replace(
                "## Recent Activity\n",
                f"## Recent Activity\n{activity_line}"
            )
        else:
            content += f"\n## Recent Activity\n{activity_line}"

        dashboard_path.write_text(content, encoding='utf-8')

    except Exception as e:
        log_activity("WARNING", f"Could not update dashboard: {e}")


class EmailFileHandler(FileSystemEventHandler):
    """Watch for new files in Needs_Action"""

    def on_created(self, event):
        if event.is_directory:
            return
        file_path = Path(event.src_path)
        if file_path.suffix == '.md':
            # Small delay to ensure file is fully written
            time.sleep(1)
            process_email_file(file_path)

    def on_modified(self, event):
        if event.is_directory:
            return
        file_path = Path(event.src_path)
        if file_path.suffix == '.md' and file_path.name not in processed_files:
            time.sleep(1)
            process_email_file(file_path)


def scan_existing_emails():
    """Process any existing unprocessed emails on startup"""
    log_activity("STARTUP", "Scanning for existing emails...")

    if not NEEDS_ACTION.exists():
        NEEDS_ACTION.mkdir(parents=True, exist_ok=True)
        return

    for file_path in NEEDS_ACTION.glob("*.md"):
        if 'EMAIL' in file_path.name.upper():
            process_email_file(file_path)


def main():
    print("=" * 70)
    print("AI Employee Orchestrator - Autonomous Email Processing")
    print("=" * 70)
    print(f"Watching: {NEEDS_ACTION}")
    print(f"Responses: {PENDING_APPROVAL}")
    print("=" * 70)
    print()

    # Ensure directories exist
    for folder in [NEEDS_ACTION, IN_PROGRESS, PENDING_APPROVAL, DONE, LOGS_PATH]:
        folder.mkdir(parents=True, exist_ok=True)

    # Process existing emails first
    scan_existing_emails()

    # Set up file watcher
    event_handler = EmailFileHandler()
    observer = Observer()
    observer.schedule(event_handler, str(NEEDS_ACTION), recursive=False)
    observer.start()

    log_activity("READY", "Orchestrator is running. Waiting for new emails...")
    print("\nPress Ctrl+C to stop\n")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n")
        log_activity("SHUTDOWN", "Orchestrator stopped by user")
        observer.stop()
        observer.join()
        print("\nOrchestrator stopped.")


if __name__ == "__main__":
    main()

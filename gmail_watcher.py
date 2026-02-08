#!/usr/bin/env python3
"""
Gmail Watcher - Email Monitoring System

Monitors Gmail inbox for new emails and creates structured markdown files
in Needs_Action/ to trigger Claude processing.

Features:
- Monitors Gmail inbox continuously
- KEYWORD FILTERING: Only processes emails containing trigger keywords
- Extracts email content (subject, sender, body)
- Creates structured markdown files for Claude
- Tracks processed emails to avoid duplicates
"""

import os
import time
import base64
import re
from datetime import datetime
from pathlib import Path

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
except ImportError:
    print("ERROR: Required packages not installed")
    print("Install with: pip install google-auth-oauthlib google-auth-httplib2 google-api-python-client")
    exit(1)

# Configuration
SCOPES = [
    'https://www.googleapis.com/auth/gmail.readonly',
    'https://www.googleapis.com/auth/gmail.modify'
]
CREDENTIALS_PATH = './credentials.json'
TOKEN_PATH = './token.json'
VAULT_DIR = Path(__file__).parent / "AI_Employee_Vault"
NEEDS_ACTION_DIR = VAULT_DIR / "Needs_Action"
CHECK_INTERVAL = 10  # seconds (faster detection)

# Track processed emails
processed_emails = set()

# ============================================
# KEYWORD FILTERING - Only process emails containing these keywords
# Add or remove keywords based on your business needs
# ============================================
TRIGGER_KEYWORDS = [
    # Urgent/Priority
    'urgent', 'asap', 'immediately', 'priority', 'important', 'critical',
    # Business/Finance
    'invoice', 'payment', 'quote', 'proposal', 'contract', 'agreement',
    'pricing', 'budget', 'order', 'purchase',
    # Client/Project
    'project', 'deadline', 'meeting', 'schedule', 'consultation',
    # Support
    'help', 'support', 'issue', 'problem', 'question', 'inquiry',
    # Action required
    'action required', 'response needed', 'please reply', 'follow up',
]

def contains_trigger_keywords(email_data):
    """Check if email contains any trigger keywords"""
    # Combine subject and body for keyword search
    text = f"{email_data.get('subject', '')} {email_data.get('body', '')}".lower()

    for keyword in TRIGGER_KEYWORDS:
        if keyword.lower() in text:
            return True, keyword

    return False, None


def authenticate_gmail():
    """Authenticate with Gmail API"""
    creds = None

    if os.path.exists(TOKEN_PATH):
        try:
            creds = Credentials.from_authorized_user_file(TOKEN_PATH, SCOPES)
        except Exception as e:
            print(f"Error loading token: {e}")

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as e:
                print(f"Error refreshing token: {e}")
                return None
        else:
            try:
                flow = InstalledAppFlow.from_client_secrets_file(CREDENTIALS_PATH, SCOPES)
                creds = flow.run_local_server(port=0)
            except Exception as e:
                print(f"Error during OAuth flow: {e}")
                return None

        # Save credentials
        Path(TOKEN_PATH).write_text(creds.to_json())

    return creds


def get_email_content(service, msg_id):
    """Fetch full email content"""
    try:
        message = service.users().messages().get(
            userId='me',
            id=msg_id,
            format='full'
        ).execute()

        headers = message['payload']['headers']

        # Extract headers
        subject = next((h['value'] for h in headers if h['name'].lower() == 'subject'), 'No Subject')
        sender = next((h['value'] for h in headers if h['name'].lower() == 'from'), 'Unknown')
        date = next((h['value'] for h in headers if h['name'].lower() == 'date'), 'Unknown')
        to = next((h['value'] for h in headers if h['name'].lower() == 'to'), 'Unknown')

        # Extract body
        body = ""
        if 'parts' in message['payload']:
            for part in message['payload']['parts']:
                if part['mimeType'] == 'text/plain':
                    if 'data' in part['body']:
                        body = base64.urlsafe_b64decode(part['body']['data']).decode('utf-8')
                        break
        else:
            if 'body' in message['payload'] and 'data' in message['payload']['body']:
                body = base64.urlsafe_b64decode(message['payload']['body']['data']).decode('utf-8')

        if not body:
            body = "[No plain text content available]"

        return {
            'id': msg_id,
            'subject': subject,
            'sender': sender,
            'date': date,
            'to': to,
            'body': body
        }

    except Exception as e:
        print(f"Error fetching email {msg_id}: {e}")
        return None


def create_needs_action_file(email_data):
    """Create markdown file in Needs_Action/"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # Clean subject for filename
    clean_subject = "".join(c for c in email_data['subject'][:50] if c.isalnum() or c in (' ', '-', '_')).strip()
    clean_subject = clean_subject.replace(' ', '_')

    output_filename = f"{timestamp}_EMAIL_{clean_subject}.md"
    output_path = NEEDS_ACTION_DIR / output_filename

    # Get matched keyword if available
    matched_keyword = email_data.get('matched_keyword', 'general')

    # Create structured markdown
    markdown_content = f"""# 📧 New Email Received

---
received_at: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
email_id: {email_data['id']}
source: Gmail
type: email
status: needs_review
trigger_keyword: {matched_keyword}
---

## 📨 Email Details

| Field | Value |
|-------|-------|
| **From** | `{email_data['sender']}` |
| **To** | `{email_data['to']}` |
| **Subject** | `{email_data['subject']}` |
| **Date** | `{email_data['date']}` |
| **Trigger Keyword** | `{matched_keyword}` |

---

## 📝 Email Body

> **Original Message:**
>
> {chr(10).join(['> ' + line for line in email_data['body'].split(chr(10))])}

---

## 🤖 Instructions for Claude

This email requires processing. Please:

1. **Analyze** the email content and determine intent
2. **Extract** key information (sender details, request type, urgency)
3. **Draft** an appropriate response following company tone and style
4. **Create** a response file in `/Pending_Approval` with:
   - Subject line for reply
   - Full response text
   - Recipient email address
   - Any context/notes
5. **Update** Dashboard.md with this activity
6. **Notify** via WhatsApp that approval is needed

---

## 📩 Draft Response Preview

Below is a template for the response that will be sent after approval:

```markdown
---
email_id: {email_data['id']}
reply_to: {email_data['sender']}
original_subject: {email_data['subject']}
created_at: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
status: pending_approval
---

# Email Response Draft

## To
{email_data['sender']}

## Subject
Re: {email_data['subject']}

## Body
[Your drafted response will appear here after Claude creates it]

## Notes
[Any context or considerations for human reviewer]

---
To approve: Move this file to /Approved
To reject: Delete this file or move to /Done
```

---

**💡 Tip:** Review the original email body above and create an appropriate response in the Pending_Approval folder for human review.

---
*Created by Gmail Watcher at {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}*
"""

    # Ensure directory exists
    NEEDS_ACTION_DIR.mkdir(parents=True, exist_ok=True)

    # Write file
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(markdown_content)

    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Created: {output_filename}")
    return output_path


def check_new_emails(service):
    """Check for new unread emails that contain trigger keywords"""
    try:
        # Query for unread emails
        results = service.users().messages().list(
            userId='me',
            q='is:unread',
            maxResults=10
        ).execute()

        messages = results.get('messages', [])

        new_emails = []
        for msg in messages:
            msg_id = msg['id']

            # Skip if already processed
            if msg_id in processed_emails:
                continue

            # Fetch full email
            email_data = get_email_content(service, msg_id)
            if email_data:
                # Mark as processed (so we don't check it again)
                processed_emails.add(msg_id)

                # KEYWORD FILTER: Only process emails with trigger keywords
                has_keyword, matched_keyword = contains_trigger_keywords(email_data)

                if has_keyword:
                    email_data['matched_keyword'] = matched_keyword
                    new_emails.append(email_data)
                    # Sanitize subject for console output to avoid Unicode issues
                    safe_subject = email_data['subject'][:50].encode('ascii', errors='replace').decode('ascii')
                    print(f"  [MATCH] '{matched_keyword}' found in: {safe_subject}")
                else:
                    # Sanitize subject for console output to avoid Unicode issues
                    safe_subject = email_data['subject'][:50].encode('ascii', errors='replace').decode('ascii')
                    print(f"  [SKIP] No keywords in: {safe_subject}")

        return new_emails

    except HttpError as error:
        print(f"Error checking emails: {error}")
        return []


def main():
    """Main watcher loop"""
    print("=" * 60)
    print("Gmail Watcher - Email Monitoring System")
    print("=" * 60)
    print(f"Output to: {NEEDS_ACTION_DIR}")
    print(f"Check interval: {CHECK_INTERVAL} seconds")
    print("=" * 60)

    # Authenticate
    print("\nAuthenticating with Gmail...")
    creds = authenticate_gmail()
    if not creds:
        print("Failed to authenticate. Exiting.")
        return

    service = build('gmail', 'v1', credentials=creds)

    # Get user profile
    try:
        profile = service.users().getProfile(userId='me').execute()
        email_address = profile.get('emailAddress', 'Unknown')
        print(f"Authenticated as: {email_address}")
    except Exception as e:
        print(f"Error getting profile: {e}")
        return

    # Initial scan
    print("\nPerforming initial scan...")
    initial_emails = check_new_emails(service)
    if initial_emails:
        print(f"Found {len(initial_emails)} unread email(s) - marking as already processed")
    else:
        print("No unread emails found")

    print(f"\nMonitoring inbox for new emails...\n")

    try:
        while True:
            # Check for new emails
            new_emails = check_new_emails(service)

            # Process each new email
            for email_data in new_emails:
                try:
                    create_needs_action_file(email_data)
                except Exception as e:
                    print(f"Error processing email: {e}")

            # Wait before next check
            time.sleep(CHECK_INTERVAL)

    except KeyboardInterrupt:
        print("\n\n" + "=" * 60)
        print("Gmail Watcher stopped by user")
        print(f"Total emails processed: {len(processed_emails)}")
        print("=" * 60)


if __name__ == "__main__":
    main()

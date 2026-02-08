#!/usr/bin/env python3
"""
WhatsApp Keyword Watcher
------------------------
Monitors WhatsApp messages for urgent keywords and creates action files.

Per Hackathon Document:
"Comms Watcher: Monitors Gmail and WhatsApp (via local web-automation or APIs)
and saves new urgent messages as .md files in a /Needs_Action folder."

Keywords to monitor: 'urgent', 'asap', 'invoice', 'payment', 'help', 'pricing'

Gold Tier Feature: WhatsApp integration for business communication monitoring.
"""

import os
import json
import time
import logging
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from abc import ABC, abstractmethod

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / '.env')
except ImportError:
    pass

from base_watcher import BaseWatcher

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('WhatsAppKeywordWatcher')


class WhatsAppKeywordWatcher(BaseWatcher):
    """
    Watches WhatsApp for messages containing urgent keywords.

    Per hackathon document, monitors for keywords like:
    - urgent, asap (urgency indicators)
    - invoice, payment (business transactions)
    - help, pricing (customer inquiries)

    Implementation options:
    1. WhatsApp Cloud API (production - requires Meta Business account)
    2. Playwright automation (development - uses WhatsApp Web)
    3. Webhook receiver (receives messages forwarded by webhook server)
    """

    # Keywords that trigger action file creation
    URGENT_KEYWORDS = [
        'urgent', 'asap', 'emergency', 'critical', 'important',
        'invoice', 'payment', 'pay', 'money', 'transfer',
        'help', 'support', 'issue', 'problem', 'error',
        'pricing', 'quote', 'cost', 'price', 'rate',
        'deadline', 'due', 'overdue', 'late',
        'meeting', 'call', 'discuss', 'talk'
    ]

    # Priority mapping based on keywords
    PRIORITY_MAP = {
        'urgent': 'high',
        'asap': 'high',
        'emergency': 'critical',
        'critical': 'critical',
        'invoice': 'high',
        'payment': 'high',
        'overdue': 'high',
        'deadline': 'high',
        'help': 'normal',
        'pricing': 'normal',
        'quote': 'normal'
    }

    def __init__(self, vault_path: str, check_interval: int = 30):
        """
        Initialize the WhatsApp keyword watcher.

        Args:
            vault_path: Path to Obsidian vault
            check_interval: Seconds between checks (default 30 for responsiveness)
        """
        super().__init__(vault_path, check_interval)

        # Message tracking
        self.processed_messages: set = set()
        self.message_queue: List[Dict] = []
        self.message_file = self.vault_path / '.whatsapp_processed.json'

        # Load previously processed messages
        self._load_processed()

        # Mode detection
        self.use_webhook = os.getenv('WHATSAPP_USE_WEBHOOK', 'true').lower() == 'true'
        self.use_playwright = os.getenv('WHATSAPP_USE_PLAYWRIGHT', 'false').lower() == 'true'
        self.session_path = os.getenv('WHATSAPP_SESSION_PATH', str(self.vault_path.parent / '.whatsapp_session'))

        # Webhook message inbox (populated by webhook server)
        self.inbox_path = self.vault_path / '.whatsapp_inbox.json'

        logger.info(f'WhatsApp Keyword Watcher initialized')
        logger.info(f'  Keywords: {len(self.URGENT_KEYWORDS)} configured')
        logger.info(f'  Mode: {"webhook" if self.use_webhook else "playwright" if self.use_playwright else "manual"}')

    def _load_processed(self):
        """Load previously processed message IDs."""
        if self.message_file.exists():
            try:
                data = json.loads(self.message_file.read_text())
                self.processed_messages = set(data.get('processed', []))
            except Exception as e:
                logger.warning(f'Failed to load processed messages: {e}')
                self.processed_messages = set()

    def _save_processed(self):
        """Save processed message IDs."""
        try:
            # Keep only last 1000 messages to prevent file bloat
            recent = list(self.processed_messages)[-1000:]
            self.message_file.write_text(json.dumps({
                'processed': recent,
                'last_updated': datetime.now().isoformat()
            }, indent=2))
        except Exception as e:
            logger.warning(f'Failed to save processed messages: {e}')

    def _generate_message_id(self, sender: str, text: str, timestamp: str) -> str:
        """Generate unique ID for a message."""
        content = f"{sender}:{text}:{timestamp}"
        return hashlib.md5(content.encode()).hexdigest()[:12]

    def _detect_keywords(self, text: str) -> List[str]:
        """Detect which keywords are present in the message."""
        text_lower = text.lower()
        found = []
        for keyword in self.URGENT_KEYWORDS:
            if keyword in text_lower:
                found.append(keyword)
        return found

    def _determine_priority(self, keywords: List[str]) -> str:
        """Determine priority based on detected keywords."""
        priorities = ['low', 'normal', 'high', 'critical']
        max_priority = 'normal'

        for keyword in keywords:
            priority = self.PRIORITY_MAP.get(keyword, 'normal')
            if priorities.index(priority) > priorities.index(max_priority):
                max_priority = priority

        return max_priority

    def check_for_updates(self) -> List[Dict]:
        """
        Check for new WhatsApp messages with keywords.

        Returns list of messages that need action.
        """
        messages = []

        # Method 1: Check webhook inbox
        if self.use_webhook:
            messages.extend(self._check_webhook_inbox())

        # Method 2: Check via Playwright (WhatsApp Web automation)
        if self.use_playwright:
            messages.extend(self._check_playwright())

        # Filter out already processed
        new_messages = []
        for msg in messages:
            msg_id = self._generate_message_id(
                msg.get('sender', 'unknown'),
                msg.get('text', ''),
                msg.get('timestamp', '')
            )

            if msg_id not in self.processed_messages:
                msg['id'] = msg_id
                new_messages.append(msg)
                self.processed_messages.add(msg_id)

        if new_messages:
            self._save_processed()

        return new_messages

    def _check_webhook_inbox(self) -> List[Dict]:
        """Check the webhook inbox for new messages."""
        if not self.inbox_path.exists():
            return []

        try:
            data = json.loads(self.inbox_path.read_text())
            messages = data.get('messages', [])

            # Filter messages with keywords
            keyword_messages = []
            for msg in messages:
                text = msg.get('text', '') or msg.get('body', '')
                keywords = self._detect_keywords(text)

                if keywords:
                    msg['detected_keywords'] = keywords
                    msg['text'] = text
                    keyword_messages.append(msg)

            # Clear inbox after processing
            if messages:
                self.inbox_path.write_text(json.dumps({
                    'messages': [],
                    'last_cleared': datetime.now().isoformat()
                }))

            return keyword_messages

        except Exception as e:
            logger.warning(f'Failed to read webhook inbox: {e}')
            return []

    def _check_playwright(self) -> List[Dict]:
        """
        Check WhatsApp Web via Playwright automation.

        Per hackathon doc:
        "WhatsApp Watcher (Playwright-based) - Be aware of WhatsApp's terms of service."
        """
        messages = []

        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            logger.warning('Playwright not installed. Run: pip install playwright')
            return []

        try:
            with sync_playwright() as p:
                # Use persistent context to maintain session
                browser = p.chromium.launch_persistent_context(
                    self.session_path,
                    headless=True
                )

                page = browser.pages[0] if browser.pages else browser.new_page()

                # Navigate to WhatsApp Web
                page.goto('https://web.whatsapp.com')

                # Wait for chat list to load (indicates logged in)
                try:
                    page.wait_for_selector('[data-testid="chat-list"]', timeout=30000)
                except:
                    logger.warning('WhatsApp Web not logged in or timed out')
                    browser.close()
                    return []

                # Find unread chats
                unread_chats = page.query_selector_all('[aria-label*="unread"]')

                for chat in unread_chats:
                    try:
                        # Get chat text preview
                        text_elem = chat.query_selector('[data-testid="last-msg-status"]')
                        if text_elem:
                            text = text_elem.inner_text()

                            # Check for keywords
                            keywords = self._detect_keywords(text)
                            if keywords:
                                # Get sender name
                                name_elem = chat.query_selector('[data-testid="cell-frame-title"]')
                                sender = name_elem.inner_text() if name_elem else 'Unknown'

                                messages.append({
                                    'sender': sender,
                                    'text': text,
                                    'timestamp': datetime.now().isoformat(),
                                    'detected_keywords': keywords,
                                    'source': 'playwright'
                                })
                    except Exception as e:
                        logger.warning(f'Error processing chat: {e}')

                browser.close()

        except Exception as e:
            logger.error(f'Playwright WhatsApp check failed: {e}')

        return messages

    def create_action_file(self, message: Dict) -> Path:
        """
        Create an action file for a WhatsApp message with keywords.

        Per hackathon doc:
        "saves new urgent messages as .md files in a /Needs_Action folder"
        """
        msg_id = message.get('id', datetime.now().strftime('%Y%m%d_%H%M%S'))
        sender = message.get('sender', 'Unknown')
        text = message.get('text', '')
        keywords = message.get('detected_keywords', [])
        priority = self._determine_priority(keywords)
        timestamp = message.get('timestamp', datetime.now().isoformat())

        # Sanitize sender name for filename
        safe_sender = ''.join(c for c in sender if c.isalnum() or c in '._-')[:20]

        filename = f'WHATSAPP_{datetime.now().strftime("%Y%m%d_%H%M%S")}_{safe_sender}.md'
        filepath = self.needs_action / filename

        # Create action file content
        content = f"""---
type: whatsapp_message
message_id: {msg_id}
sender: {sender}
detected_keywords: {', '.join(keywords)}
priority: {priority}
received: {timestamp}
status: pending
requires_action: true
---

# WhatsApp Message - Action Required

## Message Details
- **From:** {sender}
- **Received:** {timestamp}
- **Priority:** {priority.upper()}
- **Keywords Detected:** {', '.join(keywords)}

## Message Content
{text}

## Suggested Actions
"""

        # Add contextual suggestions based on keywords
        if any(kw in keywords for kw in ['invoice', 'payment', 'pay']):
            content += """- [ ] Check if invoice exists in Odoo
- [ ] Verify payment status
- [ ] Send invoice/payment confirmation
"""

        if any(kw in keywords for kw in ['urgent', 'asap', 'emergency']):
            content += """- [ ] Respond immediately
- [ ] Escalate if needed
- [ ] Set reminder for follow-up
"""

        if any(kw in keywords for kw in ['pricing', 'quote', 'cost']):
            content += """- [ ] Prepare pricing information
- [ ] Send quote/proposal
- [ ] Schedule call if complex
"""

        if any(kw in keywords for kw in ['help', 'support', 'issue', 'problem']):
            content += """- [ ] Understand the issue
- [ ] Provide solution/workaround
- [ ] Follow up to confirm resolution
"""

        if any(kw in keywords for kw in ['meeting', 'call', 'discuss']):
            content += """- [ ] Check calendar availability
- [ ] Propose meeting times
- [ ] Send calendar invite
"""

        content += """
---
*Auto-generated by WhatsApp Keyword Watcher*
*Review and respond appropriately*
"""

        # Write file
        filepath.write_text(content, encoding='utf-8')

        logger.info(f'Created action file: {filepath.name}')
        logger.info(f'  Sender: {sender}')
        logger.info(f'  Keywords: {keywords}')
        logger.info(f'  Priority: {priority}')

        # Update dashboard
        self.update_dashboard(f'WhatsApp: {priority.upper()} message from {sender} ({", ".join(keywords[:3])})')

        return filepath

    def add_message_to_inbox(self, message: Dict):
        """
        Add a message to the inbox (called by webhook server).

        This allows the webhook server to queue messages for processing.
        """
        try:
            # Load existing inbox
            if self.inbox_path.exists():
                data = json.loads(self.inbox_path.read_text())
            else:
                data = {'messages': []}

            # Add message
            data['messages'].append({
                **message,
                'queued_at': datetime.now().isoformat()
            })

            # Save inbox
            self.inbox_path.write_text(json.dumps(data, indent=2))

            logger.info(f'Message queued from {message.get("sender", "unknown")}')

        except Exception as e:
            logger.error(f'Failed to queue message: {e}')


# Standalone runner
def main():
    """Run the WhatsApp keyword watcher standalone."""
    vault_path = os.getenv('VAULT_PATH', './AI_Employee_Vault')
    check_interval = int(os.getenv('WHATSAPP_CHECK_INTERVAL', '30'))

    print("=" * 60)
    print("WhatsApp Keyword Watcher")
    print("=" * 60)
    print(f"Vault: {vault_path}")
    print(f"Check Interval: {check_interval}s")
    print(f"Keywords: {len(WhatsAppKeywordWatcher.URGENT_KEYWORDS)}")
    print("=" * 60)
    print("\nMonitoring for keywords:")
    for i, kw in enumerate(WhatsAppKeywordWatcher.URGENT_KEYWORDS[:10], 1):
        print(f"  {i}. {kw}")
    print(f"  ... and {len(WhatsAppKeywordWatcher.URGENT_KEYWORDS) - 10} more")
    print("\nPress Ctrl+C to stop")
    print("=" * 60)

    watcher = WhatsAppKeywordWatcher(vault_path, check_interval)

    try:
        watcher.run()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == '__main__':
    main()

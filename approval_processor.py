#!/usr/bin/env python3
"""
Approval Processor
------------------
Handles the approval/rejection workflow for the AI Employee system.
Manages pending approvals, generates unique codes, and moves files
between folders based on approval status.

This enables WhatsApp-based approval without manual file management.
"""

import os
import re
import json
import hashlib
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
import threading

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent / '.env')
except ImportError:
    pass


class ApprovalProcessor:
    """
    Processes approval requests and manages the approval workflow.

    Approval codes are generated from file names and are used to
    identify items in WhatsApp commands.
    """

    def __init__(self, vault_path: str):
        """Initialize the approval processor."""
        self.vault_path = Path(vault_path)
        self.pending_dir = self.vault_path / 'Pending_Approval'
        self.approved_dir = self.vault_path / 'Approved'
        self.rejected_dir = self.vault_path / 'Rejected'
        self.done_dir = self.vault_path / 'Done'
        self.logs_dir = self.vault_path / 'Logs'

        # Ensure directories exist
        for dir_path in [self.pending_dir, self.approved_dir,
                        self.rejected_dir, self.done_dir, self.logs_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

        # Code to file mapping cache
        self._code_cache = {}
        self._cache_lock = threading.Lock()
        self._refresh_cache()

    def _generate_code(self, filename: str) -> str:
        """
        Generate a short, unique code for a file.
        Uses first 4 characters of MD5 hash for brevity.
        """
        hash_input = f"{filename}_{datetime.now().strftime('%Y%m%d')}"
        hash_obj = hashlib.md5(hash_input.encode())
        return hash_obj.hexdigest()[:4].upper()

    def _refresh_cache(self):
        """Refresh the code-to-file mapping cache."""
        with self._cache_lock:
            self._code_cache = {}

            if not self.pending_dir.exists():
                return

            for file_path in self.pending_dir.glob('*.md'):
                code = self._generate_code(file_path.name)
                self._code_cache[code] = file_path

    def _get_file_by_code(self, code: str) -> Optional[Path]:
        """Get file path by approval code."""
        with self._cache_lock:
            # Try direct lookup
            if code in self._code_cache:
                return self._code_cache[code]

            # Refresh and try again
            self._refresh_cache()
            return self._code_cache.get(code)

    def _parse_file_metadata(self, file_path: Path) -> Dict:
        """Parse metadata from a markdown file."""
        try:
            content = file_path.read_text(encoding='utf-8')

            # Extract YAML frontmatter
            yaml_match = re.search(r'^---\s*\n(.*?)\n---', content, re.DOTALL | re.MULTILINE)
            metadata = {}

            if yaml_match:
                yaml_content = yaml_match.group(1)
                for line in yaml_content.split('\n'):
                    if ':' in line:
                        key, value = line.split(':', 1)
                        metadata[key.strip()] = value.strip()

            # Add file info
            metadata['filename'] = file_path.name
            metadata['file_path'] = str(file_path)

            return metadata

        except Exception as e:
            return {'filename': file_path.name, 'error': str(e)}

    def _create_summary(self, metadata: Dict) -> str:
        """Create a short summary for display."""
        file_type = metadata.get('type', 'unknown')
        filename = metadata.get('filename', 'unknown')

        if 'email' in file_type.lower() or 'response' in filename.lower():
            to = metadata.get('reply_to', metadata.get('to', 'unknown'))
            subject = metadata.get('original_subject', metadata.get('subject', 'No subject'))
            return f"Email to {to[:20]}... - {subject[:30]}"

        elif 'social' in file_type.lower() or 'post' in filename.lower():
            platform = metadata.get('platform', 'social')
            return f"{platform.title()} post"

        elif 'payment' in file_type.lower():
            amount = metadata.get('amount', '?')
            recipient = metadata.get('recipient', 'unknown')
            return f"Payment ${amount} to {recipient}"

        elif 'linkedin' in filename.lower():
            return "LinkedIn post"

        else:
            # Generic summary
            return filename[:40]

    def _determine_type(self, metadata: Dict) -> str:
        """Determine the type of approval request."""
        file_type = metadata.get('type', '').lower()
        filename = metadata.get('filename', '').lower()

        if 'email' in file_type or 'response' in filename or 'email' in filename:
            return 'EMAIL'
        elif 'social' in file_type or 'post' in filename:
            return 'SOCIAL'
        elif 'linkedin' in filename:
            return 'LINKEDIN'
        elif 'payment' in file_type or 'payment' in filename:
            return 'PAYMENT'
        elif 'invoice' in filename:
            return 'INVOICE'
        else:
            return 'ACTION'

    def get_pending_approvals(self) -> List[Dict]:
        """Get all pending approval items with their codes."""
        self._refresh_cache()
        pending_items = []

        for code, file_path in self._code_cache.items():
            metadata = self._parse_file_metadata(file_path)
            stat = file_path.stat()

            pending_items.append({
                'code': code,
                'filename': file_path.name,
                'type': self._determine_type(metadata),
                'summary': self._create_summary(metadata),
                'created': datetime.fromtimestamp(stat.st_ctime).strftime('%Y-%m-%d %H:%M'),
                'metadata': metadata
            })

        # Sort by creation time (newest first)
        pending_items.sort(key=lambda x: x['created'], reverse=True)
        return pending_items

    def approve(self, code: str, approved_by: str = 'whatsapp') -> Dict:
        """
        Approve an item by its code.

        Args:
            code: The approval code
            approved_by: Who/what approved this (for audit)

        Returns:
            Dict with success status and message
        """
        file_path = self._get_file_by_code(code)

        if not file_path or not file_path.exists():
            return {
                'success': False,
                'message': f'No pending approval found for code: {code}'
            }

        try:
            # Read and update file content
            content = file_path.read_text(encoding='utf-8')

            # Add approval metadata
            approval_note = f"\n\n---\n*Approved via {approved_by} at {datetime.now().isoformat()}*\n"
            updated_content = content + approval_note

            # Move to Approved folder
            new_path = self.approved_dir / file_path.name
            new_path.write_text(updated_content, encoding='utf-8')
            file_path.unlink()  # Delete original

            # Log the approval
            self._log_action('approve', code, file_path.name, approved_by)

            # Refresh cache
            self._refresh_cache()

            return {
                'success': True,
                'message': f'Approved: {file_path.name}',
                'file': str(new_path)
            }

        except Exception as e:
            return {
                'success': False,
                'message': f'Error approving: {str(e)}'
            }

    def reject(self, code: str, reason: str = '', rejected_by: str = 'whatsapp') -> Dict:
        """
        Reject an item by its code.

        Args:
            code: The approval code
            reason: Reason for rejection
            rejected_by: Who/what rejected this (for audit)

        Returns:
            Dict with success status and message
        """
        file_path = self._get_file_by_code(code)

        if not file_path or not file_path.exists():
            return {
                'success': False,
                'message': f'No pending approval found for code: {code}'
            }

        try:
            # Read and update file content
            content = file_path.read_text(encoding='utf-8')

            # Add rejection metadata
            rejection_note = f"\n\n---\n*Rejected via {rejected_by} at {datetime.now().isoformat()}*\n"
            if reason:
                rejection_note += f"*Reason: {reason}*\n"
            updated_content = content + rejection_note

            # Move to Rejected folder
            new_path = self.rejected_dir / file_path.name
            new_path.write_text(updated_content, encoding='utf-8')
            file_path.unlink()  # Delete original

            # Log the rejection
            self._log_action('reject', code, file_path.name, rejected_by, reason)

            # Refresh cache
            self._refresh_cache()

            return {
                'success': True,
                'message': f'Rejected: {file_path.name}',
                'file': str(new_path)
            }

        except Exception as e:
            return {
                'success': False,
                'message': f'Error rejecting: {str(e)}'
            }

    def _log_action(self, action: str, code: str, filename: str,
                    actor: str, reason: str = ''):
        """Log an approval action."""
        log_file = self.logs_dir / f'approvals_{datetime.now().strftime("%Y-%m-%d")}.json'

        entry = {
            'timestamp': datetime.now().isoformat(),
            'action': action,
            'code': code,
            'filename': filename,
            'actor': actor,
            'reason': reason
        }

        try:
            if log_file.exists():
                logs = json.loads(log_file.read_text())
            else:
                logs = []

            logs.append(entry)
            log_file.write_text(json.dumps(logs, indent=2))

        except Exception as e:
            print(f"Failed to log action: {e}")

    def get_system_status(self) -> Dict:
        """Get overall system status."""
        today = datetime.now().strftime('%Y-%m-%d')
        log_file = self.logs_dir / f'approvals_{today}.json'

        approved_today = 0
        rejected_today = 0
        recent_actions = []

        if log_file.exists():
            try:
                logs = json.loads(log_file.read_text())
                for entry in logs:
                    if entry['action'] == 'approve':
                        approved_today += 1
                    elif entry['action'] == 'reject':
                        rejected_today += 1

                # Get last 5 actions
                for entry in reversed(logs[-5:]):
                    action = entry['action'].upper()
                    filename = entry['filename'][:20]
                    time = entry['timestamp'].split('T')[1][:5]
                    recent_actions.append(f"{time} {action}: {filename}")

            except:
                pass

        # Count active watchers (check for .pid files or status file)
        watchdog_status = self.vault_path.parent / '.watchdog_status.json'
        active_watchers = 0
        if watchdog_status.exists():
            try:
                status = json.loads(watchdog_status.read_text())
                active_watchers = sum(1 for p in status.get('processes', {}).values()
                                     if p.get('status') == 'running')
            except:
                pass

        return {
            'pending_count': len(self._code_cache),
            'approved_today': approved_today,
            'rejected_today': rejected_today,
            'active_watchers': active_watchers,
            'recent_actions': recent_actions
        }

    def get_approval_details(self, code: str) -> Optional[Dict]:
        """Get detailed information about a pending approval."""
        file_path = self._get_file_by_code(code)

        if not file_path or not file_path.exists():
            return None

        metadata = self._parse_file_metadata(file_path)
        content = file_path.read_text(encoding='utf-8')

        # Remove frontmatter for preview
        content_parts = content.split('---')
        body = '---'.join(content_parts[2:]) if len(content_parts) > 2 else content

        return {
            'code': code,
            'filename': file_path.name,
            'type': self._determine_type(metadata),
            'summary': self._create_summary(metadata),
            'metadata': metadata,
            'preview': body[:500] if body else ''
        }


class ApprovalWatcher:
    """
    Watches the Approved folder and triggers actions when
    items are approved. Works with the orchestrator to execute
    approved actions.
    """

    def __init__(self, vault_path: str, action_handlers: Dict = None):
        """
        Initialize the approval watcher.

        Args:
            vault_path: Path to the vault
            action_handlers: Dict mapping action types to handler functions
        """
        self.vault_path = Path(vault_path)
        self.approved_dir = self.vault_path / 'Approved'
        self.done_dir = self.vault_path / 'Done'
        self.failed_dir = self.vault_path / 'Failed'
        self.action_handlers = action_handlers or {}
        self.processed_files = set()

        for dir_path in [self.approved_dir, self.done_dir, self.failed_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)

    def check_approved_items(self) -> List[Dict]:
        """Check for newly approved items."""
        items = []

        for file_path in self.approved_dir.glob('*.md'):
            if str(file_path) not in self.processed_files:
                self.processed_files.add(str(file_path))
                items.append({
                    'file_path': file_path,
                    'filename': file_path.name
                })

        return items

    def process_approved_item(self, file_path: Path) -> Dict:
        """Process a single approved item."""
        try:
            content = file_path.read_text(encoding='utf-8')

            # Parse to determine type
            filename = file_path.name.lower()

            if 'email' in filename or 'response' in filename:
                action_type = 'email'
            elif 'social' in filename or 'post' in filename:
                action_type = 'social'
            elif 'linkedin' in filename:
                action_type = 'linkedin'
            elif 'payment' in filename:
                action_type = 'payment'
            else:
                action_type = 'generic'

            # Execute handler if available
            handler = self.action_handlers.get(action_type)
            if handler:
                result = handler(file_path, content)
            else:
                # Default: just mark as done
                result = {'success': True, 'message': 'No handler, marked complete'}

            # Move to appropriate folder
            if result.get('success'):
                dest = self.done_dir / file_path.name
            else:
                dest = self.failed_dir / file_path.name

            shutil.move(str(file_path), str(dest))

            return {
                'success': result.get('success', False),
                'action_type': action_type,
                'message': result.get('message', ''),
                'destination': str(dest)
            }

        except Exception as e:
            return {
                'success': False,
                'message': str(e)
            }


if __name__ == '__main__':
    # Test the approval processor
    vault_path = Path(__file__).parent / 'AI_Employee_Vault'
    processor = ApprovalProcessor(str(vault_path))

    print("=" * 60)
    print("Approval Processor Test")
    print("=" * 60)

    pending = processor.get_pending_approvals()
    print(f"\nPending Approvals: {len(pending)}")

    for item in pending:
        print(f"\n  Code: {item['code']}")
        print(f"  Type: {item['type']}")
        print(f"  Summary: {item['summary']}")
        print(f"  Created: {item['created']}")

    print("\n" + "=" * 60)
    status = processor.get_system_status()
    print(f"System Status:")
    print(f"  Pending: {status['pending_count']}")
    print(f"  Approved Today: {status['approved_today']}")
    print(f"  Rejected Today: {status['rejected_today']}")
    print("=" * 60)

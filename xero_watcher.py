"""
Xero Accounting Watcher
-----------------------
Monitors Xero accounting data and creates action files for financial audits,
expense tracking, and weekly CEO briefings.

Gold Tier Feature: Xero integration for comprehensive business accounting.
"""

import os
import json
from datetime import datetime, timedelta
from pathlib import Path
from base_watcher import BaseWatcher, WatcherConnectionError

# Xero OAuth2 - uses xero-python SDK
try:
    from xero_python.api_client import ApiClient
    from xero_python.api_client.configuration import Configuration
    from xero_python.api_client.oauth2 import OAuth2Token
    from xero_python.accounting import AccountingApi
    XERO_AVAILABLE = True
except ImportError:
    XERO_AVAILABLE = False


class XeroWatcher(BaseWatcher):
    """
    Watches Xero accounting for new transactions, invoices, and financial events.
    Creates weekly financial summaries for CEO briefings.
    """

    def __init__(self, vault_path: str, check_interval: int = 3600):
        """
        Initialize Xero watcher.

        Args:
            vault_path: Path to Obsidian vault
            check_interval: Check every hour by default
        """
        super().__init__(vault_path, check_interval)

        self.accounting_folder = self.vault_path / 'Accounting'
        self.accounting_folder.mkdir(parents=True, exist_ok=True)

        self.briefings_folder = self.vault_path / 'Briefings'
        self.briefings_folder.mkdir(parents=True, exist_ok=True)

        # Load Xero credentials from environment
        self.client_id = os.getenv('XERO_CLIENT_ID')
        self.client_secret = os.getenv('XERO_CLIENT_SECRET')
        self.tenant_id = os.getenv('XERO_TENANT_ID')

        self.api_client = None
        self.accounting_api = None

        # Track processed transactions
        self.last_sync_date = None
        self._load_sync_state()

    def _load_sync_state(self):
        """Load last sync state from file."""
        state_file = self.vault_path / '.xero_sync_state.json'
        if state_file.exists():
            try:
                state = json.loads(state_file.read_text())
                self.last_sync_date = datetime.fromisoformat(state.get('last_sync'))
                self.processed_ids = set(state.get('processed_ids', []))
            except Exception as e:
                self.logger.warning(f'Could not load sync state: {e}')
                self.last_sync_date = datetime.now() - timedelta(days=7)
        else:
            self.last_sync_date = datetime.now() - timedelta(days=7)

    def _save_sync_state(self):
        """Save sync state to file."""
        state_file = self.vault_path / '.xero_sync_state.json'
        state = {
            'last_sync': datetime.now().isoformat(),
            'processed_ids': list(self.processed_ids)[-1000]  # Keep last 1000
        }
        state_file.write_text(json.dumps(state, indent=2))

    def _connect_xero(self):
        """Initialize Xero API connection."""
        if not XERO_AVAILABLE:
            self.logger.warning('xero-python SDK not installed. Running in simulation mode.')
            return False

        if not all([self.client_id, self.client_secret, self.tenant_id]):
            self.logger.warning('Xero credentials not configured. Running in simulation mode.')
            return False

        try:
            config = Configuration(
                oauth2_token=OAuth2Token(
                    client_id=self.client_id,
                    client_secret=self.client_secret
                )
            )
            self.api_client = ApiClient(config)
            self.accounting_api = AccountingApi(self.api_client)
            return True
        except Exception as e:
            self.logger.error(f'Failed to connect to Xero: {e}')
            return False

    def check_for_updates(self) -> list:
        """Check Xero for new transactions and invoices."""
        items = []

        # Try to connect or use simulation mode
        connected = self._connect_xero()

        if connected and self.accounting_api:
            items.extend(self._fetch_real_transactions())
        else:
            # Simulation mode for development
            items.extend(self._get_simulated_data())

        # Check if weekly briefing is due
        if self._is_briefing_due():
            items.append({
                'type': 'weekly_briefing',
                'period_start': (datetime.now() - timedelta(days=7)).isoformat(),
                'period_end': datetime.now().isoformat()
            })

        return items

    def _fetch_real_transactions(self) -> list:
        """Fetch actual transactions from Xero API."""
        items = []

        try:
            # Get bank transactions since last sync
            transactions = self.accounting_api.get_bank_transactions(
                self.tenant_id,
                if_modified_since=self.last_sync_date
            )

            for txn in transactions.bank_transactions:
                if txn.bank_transaction_id not in self.processed_ids:
                    items.append({
                        'type': 'transaction',
                        'id': txn.bank_transaction_id,
                        'date': txn.date.isoformat(),
                        'amount': float(txn.total),
                        'description': txn.reference or 'No description',
                        'contact': txn.contact.name if txn.contact else 'Unknown',
                        'status': txn.status
                    })

            # Get invoices
            invoices = self.accounting_api.get_invoices(
                self.tenant_id,
                if_modified_since=self.last_sync_date
            )

            for inv in invoices.invoices:
                if inv.invoice_id not in self.processed_ids:
                    # Flag overdue invoices
                    is_overdue = inv.due_date < datetime.now() and inv.amount_due > 0

                    items.append({
                        'type': 'invoice',
                        'id': inv.invoice_id,
                        'invoice_number': inv.invoice_number,
                        'contact': inv.contact.name if inv.contact else 'Unknown',
                        'amount_due': float(inv.amount_due),
                        'total': float(inv.total),
                        'due_date': inv.due_date.isoformat(),
                        'status': inv.status,
                        'is_overdue': is_overdue,
                        'priority': 'high' if is_overdue else 'normal'
                    })

        except Exception as e:
            self.logger.error(f'Error fetching Xero data: {e}')

        return items

    def _get_simulated_data(self) -> list:
        """Generate simulated data for development/demo."""
        # Only return simulated data occasionally (10% chance)
        import random
        if random.random() > 0.1:
            return []

        items = []
        sim_id = f'SIM_{datetime.now().strftime("%Y%m%d%H%M%S")}'

        if sim_id not in self.processed_ids:
            items.append({
                'type': 'transaction',
                'id': sim_id,
                'date': datetime.now().isoformat(),
                'amount': round(random.uniform(-500, 2000), 2),
                'description': random.choice([
                    'Client Payment - Invoice #1234',
                    'Software Subscription - Adobe',
                    'Office Supplies',
                    'Consulting Revenue',
                    'Cloud Hosting - AWS'
                ]),
                'contact': random.choice(['Client A', 'Client B', 'Vendor X', 'AWS']),
                'status': 'AUTHORISED',
                'simulated': True
            })

        return items

    def _is_briefing_due(self) -> bool:
        """Check if weekly CEO briefing is due (Sunday night)."""
        now = datetime.now()

        # Check if it's Sunday and after 8 PM
        if now.weekday() == 6 and now.hour >= 20:
            # Check if we already generated one today
            today_briefing = self.briefings_folder / f'{now.strftime("%Y-%m-%d")}_Monday_Briefing.md'
            return not today_briefing.exists()

        return False

    def create_action_file(self, item) -> Path:
        """Create action file based on item type."""
        item_type = item.get('type')

        if item_type == 'transaction':
            return self._create_transaction_file(item)
        elif item_type == 'invoice':
            return self._create_invoice_file(item)
        elif item_type == 'weekly_briefing':
            return self._create_briefing_request(item)

        return None

    def _create_transaction_file(self, item: dict) -> Path:
        """Create action file for a transaction."""
        # Record to accounting log
        self._log_transaction(item)

        # Only create action file for significant transactions
        amount = item.get('amount', 0)
        if abs(amount) < 100:
            self.processed_ids.add(item['id'])
            return None

        metadata = {
            'type': 'accounting_transaction',
            'source': 'xero',
            'transaction_id': item['id'],
            'date': item['date'],
            'amount': item['amount'],
            'contact': item['contact'],
            'status': 'pending_review',
            'priority': 'high' if abs(amount) > 500 else 'normal'
        }

        content = self.format_frontmatter(metadata)
        content += f"""
## Transaction Details

**Amount:** ${item['amount']:,.2f}
**Date:** {item['date']}
**Description:** {item['description']}
**Contact:** {item['contact']}

## Suggested Actions
- [ ] Review transaction categorization
- [ ] Verify against invoice/receipt
- [ ] Update budget tracking
"""

        if item.get('simulated'):
            content += '\n> **Note:** This is simulated data for development.\n'

        filename = f'TXN_{item["id"]}.md'
        filepath = self.needs_action / filename
        self.create_file_safely(filepath, content)
        self.processed_ids.add(item['id'])
        self._save_sync_state()

        return filepath

    def _create_invoice_file(self, item: dict) -> Path:
        """Create action file for an invoice."""
        priority = 'high' if item.get('is_overdue') else 'normal'

        metadata = {
            'type': 'invoice_review',
            'source': 'xero',
            'invoice_id': item['id'],
            'invoice_number': item['invoice_number'],
            'amount_due': item['amount_due'],
            'due_date': item['due_date'],
            'status': 'pending_action' if item.get('is_overdue') else 'pending_review',
            'priority': priority
        }

        content = self.format_frontmatter(metadata)
        content += f"""
## Invoice Details

**Invoice #:** {item['invoice_number']}
**Contact:** {item['contact']}
**Total:** ${item['total']:,.2f}
**Amount Due:** ${item['amount_due']:,.2f}
**Due Date:** {item['due_date']}
**Status:** {item['status']}
"""

        if item.get('is_overdue'):
            content += """
## !! OVERDUE INVOICE !!

This invoice is past due. Immediate action required.

## Suggested Actions
- [ ] Send payment reminder to {contact}
- [ ] Follow up via phone call
- [ ] Escalate if no response in 48 hours
""".format(contact=item['contact'])
        else:
            content += """
## Suggested Actions
- [ ] Verify invoice accuracy
- [ ] Schedule follow-up if approaching due date
"""

        filename = f'INV_{item["invoice_number"]}_{item["id"][:8]}.md'
        filepath = self.needs_action / filename
        self.create_file_safely(filepath, content)
        self.processed_ids.add(item['id'])
        self._save_sync_state()

        return filepath

    def _create_briefing_request(self, item: dict) -> Path:
        """Create request for weekly CEO briefing generation."""
        metadata = {
            'type': 'ceo_briefing_request',
            'period_start': item['period_start'],
            'period_end': item['period_end'],
            'status': 'pending',
            'priority': 'high',
            'auto_generate': True
        }

        content = self.format_frontmatter(metadata)
        content += f"""
## Weekly CEO Briefing Request

A weekly CEO briefing should be generated for the period:
- **Start:** {item['period_start']}
- **End:** {item['period_end']}

## Instructions for Claude

Use the `ceo-briefing.skill.md` to generate a comprehensive Monday Morning CEO Briefing.

Include:
1. Revenue summary from Accounting folder
2. Completed tasks from Done folder
3. Bottlenecks and delayed items
4. Proactive suggestions for cost optimization
5. Upcoming deadlines from Business_Goals.md

## Output Location
Save the briefing to: `/Briefings/{datetime.now().strftime('%Y-%m-%d')}_Monday_Briefing.md`
"""

        filename = f'BRIEFING_REQUEST_{datetime.now().strftime("%Y%m%d")}.md'
        filepath = self.needs_action / filename
        self.create_file_safely(filepath, content)

        return filepath

    def _log_transaction(self, item: dict):
        """Log transaction to monthly accounting file."""
        month_file = self.accounting_folder / f'{datetime.now().strftime("%Y-%m")}_Transactions.md'

        # Create or append to monthly file
        if not month_file.exists():
            header = f"""---
type: monthly_transactions
month: {datetime.now().strftime('%Y-%m')}
---

# Transactions - {datetime.now().strftime('%B %Y')}

| Date | Description | Amount | Contact |
|------|-------------|--------|---------|
"""
            month_file.write_text(header)

        # Append transaction
        content = month_file.read_text()
        new_row = f"| {item['date'][:10]} | {item['description'][:30]} | ${item['amount']:,.2f} | {item['contact']} |\n"
        content += new_row
        month_file.write_text(content)


if __name__ == '__main__':
    import argparse

    parser = argparse.ArgumentParser(description='Xero Accounting Watcher')
    parser.add_argument('--vault', default='./AI_Employee_Vault', help='Path to vault')
    parser.add_argument('--interval', type=int, default=3600, help='Check interval in seconds')
    parser.add_argument('--once', action='store_true', help='Run once and exit')

    args = parser.parse_args()

    watcher = XeroWatcher(args.vault, args.interval)

    if args.once:
        items = watcher.check_for_updates()
        for item in items:
            watcher.create_action_file(item)
        print(f'Processed {len(items)} items')
    else:
        watcher.run()
